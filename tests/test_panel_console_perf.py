"""Panel servido y consola sin bloqueos ni sondeos caros (auditoría 2026-11-09, T-15: H-32, H-33, H-34).

Servidores efímeros en el puerto 0 y dobles en proceso: nada sobrevive al test ni se lanza un CLI real.
Los topes de tiempo son holgados (el doble lento tarda 4 s; se exige < 2 s) y solo distinguen
«espera al cálculo» de «no espera»; lo que se comprueba de verdad son los recuentos.
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import threading
import time
from types import SimpleNamespace

import pytest

from test_panel_server import ledger, request

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills/plugin-panel/scripts'


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def service():
    return _load(SCRIPTS / 'serve_panel.py', 'perf_panel_service')


def _servidor(service, project):
    inventory = service._load_builder().build_inventory(project, project=None)
    server = service.create_server(project, inventory)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread


def _parar(server, thread):
    server.shutdown(); server.server_close(); thread.join(timeout=5)


# ------------------------------------------------------------------ H-32: progreso del panel servido

def test_el_progreso_sin_cambios_no_se_recalcula_en_cada_sondeo(service, tmp_path, monkeypatch):
    """H-32: el progreso (~0,5-0,7 s con el roadmap real) se recalculaba cada 2 s de sondeo aunque
    ningún ledger hubiera cambiado. Con la firma igual se sirve la misma versión."""
    ledger(tmp_path)
    server, thread = _servidor(service, tmp_path)
    try:
        primera = json.loads(server.snapshot())
        llamadas = []
        real = service.D.progress_snapshot
        monkeypatch.setattr(service.D, 'progress_snapshot', lambda *a, **k: (llamadas.append(1), real(*a, **k))[1])
        for _ in range(3):
            server._snapshot_at -= 30          # caduca el intervalo de sondeo
            assert json.loads(server.snapshot())['initiatives'] == primera['initiatives']
        assert llamadas == [], 'sin cambios en los ledgers no hay que recalcular'
    finally:
        _parar(server, thread)


def test_un_progreso_lento_no_bloquea_el_resto_de_rutas(service, tmp_path, monkeypatch):
    """H-32: el servidor era de un solo hilo y el cálculo del progreso bloqueaba todas las rutas
    (también el envío de una revisión). El recálculo va en segundo plano y se sirve la última versión."""
    path, text = ledger(tmp_path)
    server, thread = _servidor(service, tmp_path)
    try:
        assert request(server, 'api/progress')[0] == 200
        real = service.D.progress_snapshot
        empezado = threading.Event()
        def lento(*a, **k):
            empezado.set(); time.sleep(4); return real(*a, **k)
        monkeypatch.setattr(service.D, 'progress_snapshot', lento)
        path.write_text(text.replace('### T-02 — Build feature\n- **Estado**: en-progreso',
                                     '### T-02 — Build feature\n- **Estado**: completado'), encoding='utf8', newline='\n')
        server._snapshot_at -= 30
        resultados = {}
        def pedir(nombre, ruta):
            inicio = time.monotonic(); estado = request(server, ruta)[0]
            resultados[nombre] = (estado, time.monotonic() - inicio)
        hilos = [threading.Thread(target=pedir, args=('progreso', 'api/progress'))]
        hilos[0].start()
        time.sleep(.2)
        hilos.append(threading.Thread(target=pedir, args=('inicio', '')))
        hilos[1].start()
        for hilo in hilos:
            hilo.join(timeout=10)
        assert resultados['progreso'][0] == 200 and resultados['progreso'][1] < 2, resultados
        assert resultados['inicio'][0] == 200 and resultados['inicio'][1] < 2, resultados
        assert empezado.wait(timeout=5), 'el cambio del ledger debe lanzar el recálculo'
    finally:
        _parar(server, thread)


# ------------------------------------------------------------------ H-33 / H-34: consola

@pytest.fixture
def consola(tmp_path):
    registry = _load(SCRIPTS / 'console_workspaces.py', 'perf_console_workspaces')
    module = _load(SCRIPTS / 'console_service.py', 'perf_console_service')
    workspace = registry.Workspace('one', 'One', tmp_path, ('codex', 'claude-code', 'opencode'))
    service = module.Service({'one': workspace}, sessions=SimpleNamespace(close=lambda: None, errors={}))
    yield module, service
    service.close()


def _discover_contado(module, monkeypatch, llamadas, filas=None):
    original = module.C.sibling
    def discover(workspace, **kwargs):
        llamadas.append(1)
        return {'status': 'ok', 'complete': True, 'sessions': list(filas or [{'id': 'x', 'title': 'Una'}])}
    monkeypatch.setattr(module.C, 'sibling', lambda name: SimpleNamespace(discover=discover)
                        if name in ('console_codex.py', 'console_claude.py', 'console_opencode.py') else original(name))


def _esperar(funcion):
    limite = time.monotonic() + 3
    while time.monotonic() < limite:
        valor = funcion()
        if valor['freshness']['state'] != 'refreshing' and valor['status'] != 'calculating':
            return valor
        time.sleep(.01)
    return valor


def test_el_resumen_no_relanza_los_cli_de_sesiones_nativas(consola, monkeypatch):
    """H-33: Inicio pedía `native-sessions` cada 2 s y cada 15 s relanzaba hasta 3 CLIs (codex
    app-server, claude agents, opencode serve). Fuera de la vista Sesiones solo se lee lo ya observado."""
    module, service = consola
    llamadas = []
    _discover_contado(module, monkeypatch, llamadas)
    valor = service.native_sessions('one', discover=False)
    assert llamadas == [] and valor['sessions'] == [] and valor['complete'] is False
    _esperar(lambda: service.native_sessions('one'))
    assert len(llamadas) == 3                     # la vista Sesiones sí descubre (un CLI por runtime)
    assert service.native_sessions('one', discover=False)['sessions'][0]['title'] == 'Una'
    assert len(llamadas) == 3


def test_sin_cambios_el_descubrimiento_espacia_los_relanzamientos(consola, monkeypatch):
    """H-33: con el mismo resultado, cada nuevo descubrimiento espera el doble (15 → 30 → 60 s, tope
    120 s); un cambio vuelve a 15 s."""
    module, service = consola
    llamadas = []
    _discover_contado(module, monkeypatch, llamadas)
    ahora = [1000.0]
    service.discovery_reads = module.SNAPSHOTS.Snapshots(clock=lambda: ahora[0])
    momentos = []
    for segundo in range(0, 200, 5):
        ahora[0] = 1000.0 + segundo
        antes = len(llamadas)
        _esperar(lambda: service.native_sessions('one'))
        if len(llamadas) > antes:
            momentos.append(segundo)
    assert momentos == [0, 15, 45, 105], momentos


def test_runtimes_cacheado_y_modulos_hermanos_cargados_una_vez(consola, monkeypatch):
    """H-34: `runtimes` buscaba los ejecutables (~600 ms en vivo) en cada sondeo de 2 s y cargaba de
    nuevo `console_transport.py` en cada llamada."""
    module, service = consola
    assert module.C.sibling('console_transport.py') is module.C.sibling('console_transport.py')
    transport = module.C.sibling('console_transport.py')
    buscados = []
    monkeypatch.setattr(transport, 'executable', lambda runtime, root: buscados.append(runtime) or 'bin')
    primera = service.runtimes('one')
    segunda = service.runtimes('one')
    assert primera == segunda and len(buscados) == 3
    assert {r['id']: r['installed'] for r in segunda['runtimes']} == {'claude-code': True, 'codex': True, 'opencode': True}


def test_el_catalogo_sigue_cargando_su_constructor_de_nuevo(consola):
    """El constructor del catálogo guarda su saneador en el módulo: cada catálogo necesita uno propio."""
    module, _ = consola
    assert module.C.sibling('build_panel.py') is not module.C.sibling('build_panel.py')


# ------------------------------------------------------------------ menores: plazo en leerResumen

def test_leer_resumen_tiene_plazo_y_aborta_la_peticion():
    """`PanelReview.leerResumen` (tarjetas de Iniciativas) no tenía plazo: una petición colgada dejaba
    la tarjeta en «cargando» para siempre. Ahora aborta a los 4 s, como el resto de lecturas del panel."""
    node = shutil.which('node')
    if node is None:
        pytest.skip('node no disponible')
    script = r"""
const fs = require('fs'), vm = require('vm');
const code = fs.readFileSync(process.argv[1], 'utf8');
const timers = []; let signal = null, aborted = false;
class AC { constructor() { this.signal = {aborted: false}; } abort() { aborted = true; this.signal.aborted = true; } }
const ctx = { AbortController: AC, setTimeout: (f, ms) => { timers.push([f, ms]); return timers.length; }, clearTimeout: () => {},
  fetch: (url, init) => { signal = init && init.signal; return new Promise(() => {}); },
  document: { getElementById: () => null }, console };
ctx.globalThis = ctx; vm.createContext(ctx); vm.runInContext(code, ctx);
let result = 'pendiente';
ctx.PanelReview.leerResumen((rows, motivo) => { result = motivo; });
const plazo = timers.find(t => t[1] > 0 && t[1] <= 10000);
if (plazo) plazo[0]();
console.log(JSON.stringify({signal: !!signal, plazo: plazo ? plazo[1] : null, aborted}));
"""
    salida = subprocess.run([node, '-e', script, str(ROOT / 'skills/plugin-panel/assets/panel-review.js')],
                            capture_output=True, text=True, encoding='utf-8', timeout=30)
    assert salida.returncode == 0, salida.stderr
    datos = json.loads(salida.stdout.strip().splitlines()[-1])
    assert datos == {'signal': True, 'plazo': 4000, 'aborted': True}, datos


# ------------------------------------------------- revisión intento 1 (fase 3): T-15

def test_sin_consultar_sesiones_el_recuento_de_inicio_es_parcial():
    """B3: Inicio lee `native-sessions/cached`; sin visitar Sesiones (`not_requested`) mostraba solo
    las sesiones gestionadas como si fueran el total «incluidas externas». Ahora dice «≥ N»."""
    node = shutil.which('node')
    if node is None:
        pytest.skip('node no disponible')
    modulo = (ROOT / 'skills/plugin-panel/assets/console-dom.js').as_uri()
    script = ("import {sessionCountLabel} from %r;\n"
              "const managed=[{runtime:'codex',native_id:'a'},{runtime:'codex',native_id:'b'}];\n"
              "console.log(JSON.stringify([\n"
              " sessionCountLabel({status:'not_requested',complete:false,sessions:[]},managed),\n"
              " sessionCountLabel({status:'ok',complete:true,sessions:[{runtime:'codex',id:'c'}],freshness:{state:'current'}},managed),\n"
              " sessionCountLabel({status:'partial',complete:false,sessions:[{runtime:'codex',id:'c'}]},managed),\n"
              " sessionCountLabel({status:'not_requested',complete:false,sessions:[]},[]),\n"
              " sessionCountLabel({status:'ok',complete:true,sessions:[],freshness:{state:'current'}},[])]))\n") % modulo
    salida = subprocess.run([node, '--input-type=module', '-e', script], capture_output=True, text=True,
                            encoding='utf-8', timeout=30)
    assert salida.returncode == 0, salida.stderr
    assert json.loads(salida.stdout) == ['≥ 2', 3, '≥ 3', None, 0]
    contexto = (ROOT / 'skills/plugin-panel/assets/console-context.js').read_text(encoding='utf-8')
    assert 'sessionCountLabel(' in contexto


def test_una_ruta_lenta_no_bloquea_la_portada(service, tmp_path, monkeypatch):
    """A4: el servidor era de un solo hilo: además del progreso, un plan grande o la primera
    instantánea serializaban el resto. Ahora atiende con hilos acotados."""
    ledger(tmp_path)
    server, thread = _servidor(service, tmp_path)
    try:
        lento = threading.Event()
        def plan_lento(ident):
            lento.set(); time.sleep(4); return None
        server.plan_ids = {'a' * 16}
        monkeypatch.setattr(server, 'plan', plan_lento)
        resultado = {}
        hilo = threading.Thread(target=lambda: resultado.setdefault('plan', request(server, 'api/plan-' + 'a' * 16)[0]))
        hilo.start()
        assert lento.wait(timeout=5)
        inicio = time.monotonic(); estado = request(server, '')[0]
        assert estado == 200 and time.monotonic() - inicio < 2
        hilo.join(timeout=10)
        assert server.snapshot_inicial is True
    finally:
        _parar(server, thread)


# ------------------------------------------------- revisión intento 2 (fase 3): T-15

def test_dos_planes_nuevos_a_la_vez_conservan_su_id(service, tmp_path, monkeypatch):
    """7: con los hilos de A4, `plan_page` actualizaba `plan_ids` sin cerrojo: con dos planes nuevos a
    la vez uno perdía su id y `api/plan-<id>` daba 404 hasta reiniciar."""
    ledger(tmp_path)
    server, thread = _servidor(service, tmp_path)
    try:
        class Lento(frozenset):
            def __or__(self, otro):
                time.sleep(.2)
                return Lento(frozenset.__or__(self, otro))
        server.plan_ids = Lento(server.plan_ids)
        monkeypatch.setattr(service.D, 'plan_page_path', lambda project, ident: 'carpeta')
        monkeypatch.setattr(server, 'render_plan_page', lambda ident: 'pagina ' + ident)
        ids = ['a' * 16, 'b' * 16]
        hilos = [threading.Thread(target=server.plan_page, args=(f'plan-{i}.html',)) for i in ids]
        for h in hilos:
            h.start()
        for h in hilos:
            h.join(timeout=5)
        assert set(ids) <= set(server.plan_ids), server.plan_ids
    finally:
        _parar(server, thread)


def test_la_deuda_del_e2e_de_la_consola_queda_en_su_ledger():
    """4: la deuda A5 (e2e de `control-center.mjs`) se vigila como las demás deudas de T-21."""
    ledger = ' '.join((ROOT / 'tests/fixtures/ledger-copies/plugin-audit-remediation/tasks.md').read_text(encoding='utf-8').split())
    t21 = ledger[ledger.index('### T-21'):]
    t21 = t21[:t21.index('## Revisión de dos lentes')] if '## Revisión de dos lentes' in t21 else t21
    assert 'tests/e2e/control-center.mjs' in t21 and 'puppeteer' in t21


# ------------------------------------------------------------------ T-08 (auditoria-astra, hallazgo 15): plan y tarea

def _ledger_grande(project, tareas=40, titulo='Build feature'):
    """Ledger de ~100 KiB: la vista de detalle lo sondea cada 2 s."""
    folder = '2026-10-09-example'
    path = project / 'docs/roadmap' / folder / 'tasks.md'
    path.parent.mkdir(parents=True, exist_ok=True)
    partes = ['---\nestado: en-progreso\n---\n# Work\n## Fase 1 — Build\n']
    for n in range(1, tareas + 1):
        partes.append(f'### T-{n:02d} — {titulo} {n:02d}\n- **Estado**: en-progreso\n'
                      f'- **Descripción**: {"relleno de la descripción " * 90}\n'
                      '**Criterios de aceptación**\n\n- [ ] uno\n- [ ] dos\n\n')
    path.write_text(''.join(partes), encoding='utf8', newline='\n')
    return path, hashlib.sha256(folder.encode()).hexdigest()[:16]


def _contar(module, monkeypatch, nombre):
    llamadas = []
    real = getattr(module.DATA, nombre)
    monkeypatch.setattr(module.DATA, nombre, lambda *a, **k: (llamadas.append(1), real(*a, **k))[1])
    return llamadas


def test_cache_por_firma_sondeo_sin_cambios_no_relee_ni_reproyecta(consola, tmp_path, monkeypatch):
    """Hallazgo 15: cada sondeo de 2 s de `plan`/`task` leía y proyectaba el ledger entero (~250 ms con 250 KB).
    Con el ledger igual, el segundo sondeo solo valida la firma y responde lo mismo."""
    module, service = consola
    _, ident = _ledger_grande(tmp_path)
    proyecciones = _contar(module, monkeypatch, '_vista')
    firmas = _contar(module, monkeypatch, 'firma_ledger')
    primero = service.plan('one', ident)
    segundo = service.plan('one', ident)
    assert len(proyecciones) == 1, 'el segundo sondeo sin cambios no debe releer ni proyectar el ledger'
    assert segundo == primero
    # un fallo de caché firma antes y después de proyectar (fix1, gap B-2); un acierto, una vez
    assert len(firmas) == 3, 'cada sondeo se valida por la firma del ledger'
    tarea = service.task('one', ident, 'T-03')
    assert service.task('one', ident, 'T-03') == tarea
    assert len(proyecciones) == 2


def test_cache_por_firma_un_cambio_invalida_aunque_conserve_tamano_y_mtime(consola, tmp_path, monkeypatch):
    """Escritura atómica por rename (fichero nuevo) con el MISMO tamaño y el mtime restaurado: la firma lleva el hash
    del contenido, así que el sondeo siguiente trae el contenido nuevo, nunca uno rancio."""
    module, service = consola
    path, ident = _ledger_grande(tmp_path)
    proyecciones = _contar(module, monkeypatch, '_vista')
    antes = service.plan('one', ident)
    assert service.task('one', ident, 'T-02')['tarea']['titulo'].startswith('Build feature')
    info = path.stat()
    texto = path.read_text(encoding='utf8')
    nuevo = path.with_name('tasks.md.tmp')
    nuevo.write_text(texto.replace('Build feature', 'Built feature'), encoding='utf8', newline='\n')
    os.replace(nuevo, path)
    os.utime(path, ns=(info.st_atime_ns, info.st_mtime_ns))
    assert path.stat().st_size == info.st_size and path.stat().st_mtime_ns == info.st_mtime_ns
    despues = service.plan('one', ident)
    assert despues['tareas'][0]['titulo'].startswith('Built feature') and despues != antes
    assert service.task('one', ident, 'T-02')['tarea']['titulo'].startswith('Built feature')
    assert len(proyecciones) == 4


def test_cache_por_firma_sin_firma_no_cachea(consola, tmp_path, monkeypatch):
    """Si la firma no se puede calcular (`()` o excepción), no hay validación posible: se proyecta cada vez."""
    module, service = consola
    _, ident = _ledger_grande(tmp_path, tareas=3)
    proyecciones = _contar(module, monkeypatch, '_vista')
    monkeypatch.setattr(module.DATA, 'firma_ledger', lambda *a, **k: ())
    service.plan('one', ident); service.plan('one', ident)
    def rota(*a, **k):
        raise OSError('sin firma')
    monkeypatch.setattr(module.DATA, 'firma_ledger', rota)
    service.plan('one', ident); service.plan('one', ident)
    assert len(proyecciones) == 4


def test_cache_por_firma_acotada_y_sin_rutas_ni_secretos(consola, tmp_path, monkeypatch):
    """La caché tiene tope de entradas y de bytes, y guarda SOLO la respuesta ya saneada (sin rutas absolutas del
    proyecto ni secretos sin redactar)."""
    module, service = consola
    secreto = 'ghp_' + 'A' * 32
    _, ident = _ledger_grande(tmp_path, tareas=12, titulo=secreto + ' ' + str(tmp_path))
    cache = getattr(service, 'ledger_cache', None)
    assert cache is not None, 'la consola necesita una caché de plan/tarea por firma'
    cache.max_entries = 3
    for n in range(1, 9):
        service.task('one', ident, f'T-{n:02d}')
    service.plan('one', ident)
    assert len(cache) <= 3 and cache.bytes <= cache.max_bytes
    guardado = repr(cache.snapshot())
    assert secreto not in guardado and str(tmp_path) not in guardado
    assert tmp_path.as_posix() not in guardado
    cache.max_bytes = 512                 # una respuesta mayor que el tope no se guarda (ni expulsa a las demás)
    cache.clear()
    service.plan('one', ident)
    assert len(cache) == 0 and cache.bytes == 0


def test_cache_por_firma_no_guarda_un_error_transitorio_de_lectura(consola, tmp_path, monkeypatch):
    """Revisión intento 1 de T-08, gap B-1: si la proyección no puede leer el ledger (bloqueo de un antivirus o de
    OneDrive) pero la firma sí, esa respuesta no se guarda; el sondeo siguiente vuelve a proyectar y se recupera."""
    module, service = consola
    _, ident = _ledger_grande(tmp_path, tareas=3)
    real = module.DATA.plan
    fallos = iter([True])
    def plan(*a, **k):
        if next(fallos, False):
            return {'version': 1, 'source': 'ledger_plan', 'status': 'sin_lectura', 'complete': False,
                    'issues': [{'status': 'sin_lectura'}], 'tareas': None}
        return real(*a, **k)
    monkeypatch.setattr(module.DATA, 'plan', plan)
    assert service.plan('one', ident)['status'] == 'sin_lectura'
    assert service.plan('one', ident)['status'] == 'ok', 'un error transitorio no puede quedar en la caché'


def test_cache_por_firma_no_guarda_una_proyeccion_si_la_firma_cambio_mientras(consola, tmp_path, monkeypatch):
    """Revisión intento 1 de T-08, gap B-2: el fichero pasa de A a B y vuelve a A durante la proyección; la
    proyección de B no puede quedar guardada con la firma de A. Se guarda solo si la firma sigue igual al terminar."""
    module, service = consola
    _, ident = _ledger_grande(tmp_path, tareas=3)
    firmas = iter([('A',), ('B',)])
    monkeypatch.setattr(module.DATA, 'firma_ledger', lambda *a, **k: next(firmas, ('A',)))
    proyecciones = _contar(module, monkeypatch, '_vista')
    service.plan('one', ident)            # firma A antes, B después: no se guarda
    service.plan('one', ident)            # A y A: se guarda
    service.plan('one', ident)            # acierto
    assert len(proyecciones) == 2, 'la proyección con la firma cambiada a mitad no se reutiliza'
