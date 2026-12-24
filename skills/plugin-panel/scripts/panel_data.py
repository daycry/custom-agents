"""Proyecciones de solo lectura del panel multi-página: la cartera de iniciativas y el plan de una iniciativa.

`roadmap-dashboard` es el dueño de los datos de cartera (`scan` + `vista_json`, el contrato de `--json`) y
`progress-report.py` el de «N de M tareas»; este módulo solo los proyecta para Inicio e Iniciativas y NO
recalcula ninguna cifra que ellos ya den. Los recuentos de tareas (`_recuento`, sin las canceladas) y la
`situacion` de cada iniciativa salen de `build_dashboard.py` en `cartera`, `plan` y `progress_snapshot`. Un dato
ausente es `None` (JSON `null`), nunca 0.

`plan` y `tarea` proyectan el ledger de UNA iniciativa con `agent-kits/shared/ledger-view.py` (dueño único de
«qué dice el ledger»): `plan` solo trae lo del kanban (id, título, fase, estado, horas IA y nº de gaps abiertos) y
`tarea` el detalle de una tarea; el contenido de `execution-history.md` nunca se lee ni se mezcla.

El texto libre del repo (títulos, slug, literal de un estado, coste estimado, fase, criterios, verificación, gaps)
sale SIN anonimizar de `cartera`/`plan`/`tarea`/`memoria`: lo sanea `_scrubbed` (lista blanca `_DISPLAY_KEYS`, al
final de este módulo) en el servidor, el exportador y la consola, con el mismo saneador que el resto de APIs.
"""
import datetime
from functools import lru_cache
import hashlib
import importlib.util
import ipaddress
import json
import math
import os
from pathlib import Path
import re
import stat
import sys
import threading
import time
import urllib.parse

for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
MAX_SCAN = 128                      # carpetas de docs/roadmap que se listan
MAX_NOMBRES = 4096                  # nombres que se leen para ordenar ANTES de cortar (fix1, B2: baratos)
MAX_INITIATIVES = 64                # filas de la respuesta
MAX_FILE_BYTES = 256 * 1024         # tope de lectura de un ledger (local-read.py)
MAX_ARTIFACT_BYTES = 1024 * 1024    # un artefacto mayor no se abre
MAX_SCAN_BYTES = 16 * 1024 * 1024   # tope total de lo que lee el escaneo de una petición
MAX_LEDGER_BYTES = 8 * 1024 * 1024  # tope total de lectura de ledgers para N/M
MAX_RESPONSE_BYTES = 65536
ESTADOS_SPEC = ('borrador', 'aprobada', 'implementada', 'obsoleta')
CATEGORIAS = ESTADOS_SPEC + ('ilegible', 'sin_spec', 'no_reconocido')
ARTEFACTOS = ('spec.md', 'evaluation.md', 'design.md', 'improvement-plan.md', 'tasks.md')
_FECHA = re.compile(r'\d{4}-\d{2}-\d{2}', re.ASCII)   # `\d` de str casa dígitos Unicode; el validador de JS, no


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError('bundled helper unavailable')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_shared(filename):
    return _load('panel_data_' + filename.replace('-', '_').replace('.py', ''), REPO / 'agent-kits/shared' / filename)


_LEDGER_VIEW = None


def _load_ledger_view():
    """One load per process: re-executing the module on every `plan` cost ~0.1 s each (E3a, measured)."""
    global _LEDGER_VIEW
    if _LEDGER_VIEW is None:
        _LEDGER_VIEW = _load_shared('ledger-view.py')
    return _LEDGER_VIEW


ATENCION = _load('panel_data_attention', Path(__file__).with_name('panel_attention.py'))   # reglas de la portada
_CONTROLES, _limpio = ATENCION.CONTROLES, ATENCION.limpio      # un solo limpiador para la portada, el plan y la memoria


def _load_dashboard():
    return _load('panel_data_build_dashboard', REPO / 'skills/roadmap-dashboard/scripts/build_dashboard.py')


MAX_TAREAS = 400                    # tarjetas de la respuesta de `plan`; el servidor recorta más si pesa > 64 KiB
MAX_CRITERIOS = 40                  # criterios y gaps de la respuesta de `tarea`; el servidor recorta más si pesa > 64 KiB
MAX_GAPS = 20
TAREA_RE = re.compile(r'T-\d{1,4}')
ID16_RE = re.compile(r'[a-f0-9]{16}')
# Vocabulario de estados del ledger (`ledger-lint.ESTADOS`, en el orden de las columnas). Solo se repite aquí para
# poder contestar «no disponible» cuando `ledger-view.py` no carga; un test lo compara con el de `ledger-view`.
ESTADOS_LEDGER = ('borrador', 'en-progreso', 'en-revision', 'completado', 'cancelado')


def _eur(dashboard, texto):
    """El coste de `evaluation.md` como número si es una cifra única («1.300 EUR», «~605 €»), con la lista cerrada de
    `estimacion_unica`. Un cálculo, un rango o un texto → `None`: se enseña tal cual y no se suma."""
    cifra = dashboard.estimacion_unica(texto, 'eur')
    return None if cifra is None else dashboard.importe(cifra[1])


def _suma(valores):
    presentes = [v for v in valores if v is not None]
    return round(sum(presentes), 6) if presentes else None


def _horas(dashboard, progreso):
    """{real, est, humanas:{real,est}}: producción = IA + supervisión (lo que se imputa); `—` → None.
    Si falta una de las dos medidas, solo se compara la otra: la misma regla que el informe real vs estimado."""
    progreso = progreso or {}
    ia, su, hu = (progreso.get(k) or (None, None) for k in ('ia', 'supervision', 'humanas'))
    real, est = dashboard.agregar([ia, su])
    return {'real': _suma([real]), 'est': _suma([est]),
            'humanas': {'real': hu[0], 'est': hu[1]}}


def _coste(dashboard, rec):
    cos = (rec.get('procedencia') or {}).get('coste') or {}
    texto = _limpio(rec.get('coste'))
    return {'real_eur': _suma([v.get('eur') for v in cos.values()]),
            'real_parcial': bool((cos.get('estimado_incompleto') or {}).get('artefactos')),
            'est_eur': _eur(dashboard, texto and texto[:_CAPS['est_texto'][0]]), 'est_texto': texto}


def _categoria(rec):
    if not rec.get('has_spec'):
        return 'sin_spec', None, None
    estado = rec.get('spec_estado')
    if estado is None:
        return 'ilegible', None, 'sin_estado'
    if estado in ESTADOS_SPEC:
        return estado, None, None
    return 'no_reconocido', _limpio(estado), None


def _fecha(carpeta, rec):
    for candidata in (rec.get('creado'), carpeta[:10]):
        if isinstance(candidata, str) and _FECHA.fullmatch(candidata.strip()):
            return candidata.strip()
    return None


def _tamano_artefactos(ruta):
    """Suma de bytes de los artefactos de una carpeta; `None` si alguno es un enlace, no es regular o pasa del tope."""
    total = 0
    for nombre in ARTEFACTOS:
        try:
            info = os.lstat(os.path.join(ruta, nombre))
        except FileNotFoundError:
            continue
        except OSError:
            return None
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_ARTIFACT_BYTES:
            return None
        total += info.st_size
    return total


def _id16(carpeta):
    return hashlib.sha256(carpeta.encode('utf8', 'surrogatepass')).hexdigest()[:16]


def _fila_base(carpeta, rec):
    categoria, literal, motivo = _categoria(rec) if rec else ('ilegible', None, 'sin_lectura')
    fila = {'id': _id16(carpeta), 'slug': _limpio(carpeta), 'titulo': _limpio((rec or {}).get('titulo') or carpeta),
            'fecha': _fecha(carpeta, rec or {}), 'categoria': categoria, 'tiene_plan': bool((rec or {}).get('has_plan')),
            'ledger': 'sin_ledger', 'tareas': None, 'situacion': 'sin_datos'}
    # Tiene página propia (`plan-<id16>.html`) quien tiene algo que abrir: un registro de tareas o un plan.
    fila['tiene_pagina'] = fila['tiene_plan'] or bool((rec or {}).get('has_tasks'))
    if literal is not None:
        fila['literal'] = literal
    if motivo is not None:
        fila['motivo'] = motivo
    return fila


# Retain counters only. Always read and charge the file before looking up its digest.
_LEDGER_COUNTS = {}
_COUNTS_LOCK = threading.Lock()


def _dashboard():
    """El dueño de los recuentos y de la fase, cargado una vez por proceso."""
    return _portfolio_helpers(_load_shared, _load_dashboard)[3]


def _recuento(dashboard, estados):
    """`{total, completadas, pct}` de las tareas vivas: las canceladas no cuentan. Es el único recuento de las tres
    superficies (panel exportado, panel servido y consola)."""
    c = dashboard._count_states([e or 'borrador' for e in estados])
    return {'total': c['total'], 'completadas': c['completadas'],
            'pct': round(100 * c['completadas'] / c['total']) if c['total'] else 0}


def _situacion(project, carpeta, texto, dashboard):
    """La situación de una iniciativa cuyo ledger se ha leído (`texto`), para la cartera y el progreso: la decide el
    ledger. De la spec y la evaluación solo se toma su estado; la que no se puede leer no cambia el resultado."""
    ruta = os.path.join(str(project), 'docs', 'roadmap', carpeta)
    rutas = dashboard._scan_rutas(ruta)
    rec = dashboard._scan_rec_base(carpeta, ruta, rutas)
    for clave, leer in (('spec', dashboard._scan_leer_spec), ('eval', dashboard._scan_leer_eval)):
        try:
            info = os.lstat(rutas[clave])
            if stat.S_ISREG(info.st_mode) and info.st_size <= MAX_ARTIFACT_BYTES:
                with open(rutas[clave], encoding='utf-8', errors='replace') as origen:
                    leer(rec, origen.read())
        except (OSError, ValueError, RecursionError):
            continue
    dashboard._scan_leer_tasks(rec, texto)
    return dashboard.situacion(dict(rec, fase=dashboard._scan_fase(rec)))


def _ledger_counts(project, rel, text, progress, view, dashboard):
    key = (str(project), rel, progress.parse_ledger, view.hallazgos_abiertos,
           hashlib.sha256(text.encode('utf-8')).digest())
    with _COUNTS_LOCK:
        cached = _LEDGER_COUNTS.get(key)
    if cached is not None:
        return cached
    analizado = progress.parse_ledger(text)      # un solo parseo: N/M, completado_sin_marcar y gaps
    if not analizado['tareas']:
        raise ValueError('sin tareas `### T-XX` reconocibles')  # el mismo rechazo que `progress.resumir`
    tareas = _recuento(dashboard, [t['estado'] for t in analizado['tareas']])
    abiertos = view.hallazgos_abiertos(text)
    sucias = sum(1 for t in analizado['tareas'] if t.get('estado') == 'completado' and t.get('unchecked', 0) > 0)
    counts = tareas['total'], tareas['completadas'], tareas['pct'], abiertos, sucias
    with _COUNTS_LOCK:
        if len(_LEDGER_COUNTS) >= 256 and key not in _LEDGER_COUNTS:
            del _LEDGER_COUNTS[next(iter(_LEDGER_COUNTS))]
        _LEDGER_COUNTS[key] = counts
    return counts


def _leer_ledger(fila, project, carpeta, reader, progress, view, dashboard, presupuesto):
    """Rellena `ledger`, `tareas`, `situacion` y las alertas que salen del ledger; devuelve (alertas, problema, texto
    leído o `None`). `presupuesto[0]` = bytes que quedan."""
    alertas = []
    rel = f'docs/roadmap/{carpeta}/tasks.md'
    limite = min(MAX_FILE_BYTES, presupuesto[0])
    if limite <= 0:
        fila['ledger'] = 'sin_lectura'
        return alertas, 'scan_budget', None
    lectura = reader.read_text(project, rel, max_bytes=limite)
    presupuesto[0] -= lectura['bytes']
    estado = lectura['status']
    if estado == 'not_found':
        return alertas, None, None
    if estado == 'too_large':
        if limite < MAX_FILE_BYTES:                              # falta presupuesto, no es el tope del ledger
            fila['ledger'] = 'sin_lectura'
            return alertas, 'scan_budget', None
        fila['ledger'] = 'fuera_de_tope'                         # se lista aparte y no suma en N ni en M
        alertas.append({'codigo': 'fuera_de_tope', 'n': 1})
        return alertas, None, None
    if estado != 'ok':
        fila['ledger'] = 'ilegible' if estado in ('invalid_encoding', 'not_regular') else 'sin_lectura'
        return alertas, estado, None
    try:
        total, completadas, pct, abiertos, sucias = _ledger_counts(project, rel, lectura['text'], progress, view, dashboard)
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError):
        fila['ledger'] = 'ilegible'
        return alertas, 'malformed', None
    fila['ledger'] = 'ok'
    fila['tareas'] = {'total': total, 'completadas': completadas, 'pct': pct}
    fila['situacion'] = _situacion(project, carpeta, lectura['text'], dashboard)
    if abiertos:
        alertas.append({'codigo': 'gaps_abiertos', 'n': abiertos})
    # Mutable alerts belong to this response only.
    if sucias:
        alertas.append({'codigo': 'completado_sin_marcar', 'n': sucias})
    return alertas, None, lectura['text']


def _finita(valor):
    """La suma de muchas cifras válidas puede no caber en un número: entonces no hay total."""
    return valor if valor is None or math.isfinite(valor) else None


def _totales(filas):
    por_estado = dict.fromkeys(CATEGORIAS, 0)
    for fila in filas:
        por_estado[fila['categoria']] += 1
    con_tareas = [f['tareas'] for f in filas if f['tareas']]
    n, m = sum(t['completadas'] for t in con_tareas), sum(t['total'] for t in con_tareas)
    reales = [f['coste']['real_eur'] for f in filas if f['coste']['real_eur'] is not None]
    estimados = [f['coste']['est_eur'] for f in filas if f['coste']['est_eur'] is not None]
    return {'iniciativas': len(filas), 'por_estado': por_estado,
            'tareas': {'completadas': n, 'total': m, 'pct': round(100 * n / m) if m else 0, 'ledgers': len(con_tareas)}
            if con_tareas else None,
            'fuera_de_tope': [{'id': f['id'], 'slug': f['slug']} for f in filas if f['ledger'] == 'fuera_de_tope'],
            'coste': {'real_eur': _finita(_suma(reales)), 'real_n': len(reales), 'est_eur': _finita(_suma(estimados)), 'est_n': len(estimados)},
            'procedencia': {k: sum(f['procedencia'][k] for f in filas) for k in ('medidos', 'estimados', 'desconocidos')}}


def _vacia(status, issue=None):
    resultado = {'version': 1, 'source': 'roadmap_cartera',
                 'observed_at': datetime.datetime.now(datetime.timezone.utc).isoformat().replace('+00:00', 'Z'),
                 'status': status, 'complete': status == 'ok', 'issues': [], 'iniciativas': [], 'recorte': None,
                 'totales': {'iniciativas': 0, 'por_estado': dict.fromkeys(CATEGORIAS, 0), 'tareas': None,
                             'fuera_de_tope': [], 'coste': {'real_eur': None, 'real_n': 0, 'est_eur': None, 'est_n': 0},
                             'procedencia': {'medidos': 0, 'estimados': 0, 'desconocidos': 0}},
                 'atencion': ATENCION.del_roadmap([], leido=status == 'ok', existe=status != 'not_found')}
    if issue:
        resultado['issues'].append({'status': issue})
    return resultado


FIRMA_FALLOS = {'oserror': 0}   # rastro de diagnóstico (solo un contador: ningún texto del usuario ni rutas)


class _SinFirma(OSError):
    """La lectura protegida del contenido falló o rebasó el tope: no hay firma fiable (el llamador no cachea)."""


class _LecturaFirma:
    """Lectura del contenido para las firmas: `local-read.py` (fichero regular, sin redirecciones en ningún ancestro,
    `nlink`, sin bloquear en FIFOs, `MAX_FILE_BYTES`), la MISMA protección que el cálculo normal, más un tope
    agregado de bytes hasheados por petición (`MAX_SCAN_BYTES`)."""
    def __init__(self, project, reader):
        self.project, self.reader, self.gastado = str(project), reader, 0

    def huella(self, ruta):
        relativa = os.path.relpath(str(ruta), self.project).replace(os.sep, '/')
        lectura = self.reader.read_bytes(self.project, relativa, max_bytes=MAX_FILE_BYTES, include_digest=True)
        self.gastado += lectura['bytes']
        if self.gastado > MAX_SCAN_BYTES:
            raise _SinFirma('scan_budget')
        if lectura['status'] == 'too_large':
            return 'fuera_de_tope'                      # el cálculo lo reporta como `fuera_de_tope`; basta (mtime, tamaño)
        if lectura['status'] != 'ok':
            raise _SinFirma(lectura['status'])          # not_regular, redirected_path, changed_path, unreadable...
        return lectura['sha256'][:16]


def _estado_fichero(ruta, lectura=None):
    """`(mtime, tamaño)` de un fichero, más un hash de su contenido con `lectura` (una `_LecturaFirma`): el mtime de
    FAT/exFAT/red es grueso y marcar `[ ]` -> `[x]` no cambia el tamaño. `None` si no existe; `_SinFirma` si el
    contenido no se puede leer con la protección de `local-read.py`."""
    try:
        info = os.stat(ruta)
    except OSError:
        return None
    if lectura is None:
        return (info.st_mtime_ns, info.st_size)
    return (info.st_mtime_ns, info.st_size, lectura.huella(ruta))


CON_CONTENIDO = ('tasks.md', 'retro.md')   # los dos ficheros que cambian a mano dentro de la misma ventana de mtime


def _carpetas_roadmap(project, reader):
    """`(listado, carpetas)` de `docs/roadmap`, de la más nueva a la más antigua. Parte lo listado en dos y no hay un tercer
    caso: lo que el propio listado da como fichero (los índices del roadmap) y todo lo demás, que es carpeta y hay que
    mirarla o contarla. El nombre no decide nada; un enlace o una entrada de tipo desconocido van con las carpetas."""
    listado = reader.list_names(project, 'docs/roadmap', max_entries=MAX_NOMBRES, newest_first=True, include_files=True)
    ficheros = set(listado.get('files', ()))
    return listado, sorted((n for n in listado['names'] if n not in ficheros), reverse=True)


def cartera_firma(project):
    """Firma barata de todo lo que lee `cartera`: `docs/roadmap` y, por iniciativa, sus artefactos, `retro.md` y
    `testing/` (nombre, mtime, tamaño; `tasks.md` y `retro.md` también con un hash de su contenido). Dos firmas
    iguales = la cartera no ha cambiado y no hay que recalcularla (ni leer ni parsear ningún ledger). Si no se puede
    leer, la firma es única cada vez: nunca sirve una copia vieja."""
    raiz = os.path.join(str(project), 'docs', 'roadmap')
    try:
        reader = _load_shared('local-read.py')
        lectura = _LecturaFirma(project, reader)
        firma = [_estado_fichero(raiz)]
        listado, carpetas = _carpetas_roadmap(project, reader)        # las mismas carpetas que recorre `cartera`
        if listado['status'] not in ('ok', 'incomplete'):
            return object()
        for nombre in carpetas[:MAX_SCAN]:
            ruta = os.path.join(raiz, nombre)
            firma.append((nombre, _estado_fichero(ruta), tuple(
                _estado_fichero(os.path.join(ruta, a), lectura if a in CON_CONTENIDO else None) for a in ARTEFACTOS + ('retro.md', 'testing'))))
        return tuple(firma)
    except Exception:  # noqa: BLE001 - OSError, `_SinFirma` o un ayudante ausente: sin firma fiable no se cachea
        return object()


@lru_cache(maxsize=1)
def _portfolio_helpers(shared_loader, dashboard_loader):
    """Reuse the bundled modules while their loaders are unchanged, never project data."""
    return (shared_loader('local-read.py'), shared_loader('progress-report.py'),
            _load_ledger_view(), dashboard_loader())


CERRADAS = ('cerrada', 'cancelada')


def _asuntos(view, fila, rec, texto):
    """`(asuntos, entera)`: lo que la iniciativa espera de la persona y si se sabe todo lo que hace falta."""
    if fila['situacion'] in CERRADAS:
        return [], True
    try:
        vista = view.proyectar(texto) if texto else {'status': 'ok', 'tareas': []}
        filas, entera = ATENCION.de_iniciativa(fila, rec, vista['tareas'] or [], view.rondas_graves(texto) if texto else {})
        return filas, entera and vista['status'] == 'ok' and not vista.get('avisos')
    except Exception:  # noqa: BLE001 - ningún contenido de una iniciativa impide mostrar las demás
        return [], False


def _comprobar_cifras(valor):
    """`ValueError` u `OverflowError` si una cifra de la fila no es un número finito y no negativo: el validador de la
    página rechazaría la respuesta ENTERA."""
    if isinstance(valor, dict):
        for v in valor.values():
            _comprobar_cifras(v)
    elif isinstance(valor, (int, float)) and not (math.isfinite(valor) and valor >= 0):
        raise ValueError('cifra fuera de rango')


def _fila(project, vista, ayudantes, presupuesto, issue):
    """`(fila, texto del ledger)` de una carpeta ya escaneada; `presupuesto[0]` = bytes de ledger que quedan."""
    reader, progress, view, dashboard = ayudantes
    carpeta, rec = vista['carpeta'], vista['rec']
    fila = _fila_base(carpeta, rec)
    fila['situacion'] = vista['situacion']
    if vista['fuera_de_tope']:
        fila['motivo'] = 'fuera_de_tope'
    alertas, problema, texto = _leer_ledger(fila, project, carpeta, reader, progress, view, dashboard, presupuesto)
    if problema:
        issue(problema if problema in ('malformed', 'scan_budget') else 'ledger_' + problema)
    if rec is None:
        fila.update(_sin_cifras())
        if fila['ledger'] == 'sin_ledger' and fila.get('motivo') == 'fuera_de_tope':
            fila['ledger'] = 'fuera_de_tope'
            alertas.append({'codigo': 'fuera_de_tope', 'n': 1})
    else:
        dashboard.vista_json([rec])                         # cifras de cartera: las de `--json`, en sitio
        fila['horas'] = _horas(dashboard, rec.get('progreso'))
        fila['coste'] = _coste(dashboard, rec)
        fila['procedencia'] = {'medidos': rec['medidos'], 'estimados': rec['estimados'],
                               'desconocidos': rec['generacion_otros']}
    if fila['situacion'] in ('activa', 'por_preparar') and fila['horas']['est'] is None and fila['horas']['humanas']['est'] is None \
            and not re.search(r'\d', fila['coste']['est_texto'] or ''):
        alertas.append({'codigo': 'sin_estimacion', 'n': 1})
    fila['alertas'] = alertas
    _comprobar_cifras(fila)
    return fila, texto


def _sin_cifras():
    return {'horas': {'real': None, 'est': None, 'humanas': {'real': None, 'est': None}},
            'coste': {'real_eur': None, 'real_parcial': False, 'est_eur': None, 'est_texto': None},
            'procedencia': {'medidos': 0, 'estimados': 0, 'desconocidos': 0}}


def _presentar(project, vista, ayudantes, presupuesto, issue):
    """Añade a `vista` su `fila`, sus `asuntos` y si se sabe `entera`. Lo que falle con el contenido de una iniciativa se
    queda en ella: su fila dice que no se pudo leer y cuenta como sin leer, salvo que ya conste cerrada."""
    try:
        vista['fila'], texto = _fila(project, vista, ayudantes, presupuesto, issue)
    except Exception:  # noqa: BLE001 - ningún contenido de una iniciativa impide mostrar las demás
        issue('malformed')
        rec, cerrada = vista['rec'] or {}, vista['situacion'] in CERRADAS
        vista['fila'] = {**_fila_base(vista['carpeta'], None), **_sin_cifras(), 'ledger': 'sin_lectura', 'alertas': [],
                         'tiene_plan': bool(rec.get('has_plan')), 'tiene_pagina': bool(rec.get('has_plan') or rec.get('has_tasks')),
                         'situacion': vista['situacion'] if cerrada else 'sin_datos'}
        texto = None
    vista['asuntos'], vista['entera'] = _asuntos(ayudantes[2], vista['fila'], vista['rec'], texto)


def _escanear(project, carpetas, ayudantes, issue):
    """`(vistas, carpetas sin leer)`: lo que se sabe de cada carpeta de iniciativa sin leer todavía su ledger entero. Una
    carpeta cuyo listado no tiene spec, evaluación ni tareas no es una iniciativa y no cuenta; una que no se puede listar,
    sí (el sistema no abre un nombre acabado en punto o espacio, ni se sigue un enlace)."""
    reader, _, _, dashboard = ayudantes
    vistas, sin_leer, escaneado = [], 0, 0
    for carpeta in carpetas:
        directorio = reader.list_names(project, 'docs/roadmap/' + carpeta, max_entries=MAX_SCAN)
        if directorio['status'] not in ('ok', 'incomplete'):
            issue(directorio['status']); sin_leer += 1; continue
        ruta = os.path.join(str(project), 'docs', 'roadmap', carpeta)
        rec, situacion, tamano, escaneada = None, 'sin_datos', _tamano_artefactos(ruta), False
        if tamano is not None and escaneado + tamano > MAX_SCAN_BYTES:
            issue('scan_budget'); tamano = None
        if tamano is not None:
            escaneado += tamano
            try:
                rec = dashboard._scan_una(ruta)
                situacion, escaneada = dashboard.situacion(rec), True
            except Exception:  # noqa: BLE001 - ningún contenido de una iniciativa impide mostrar las demás
                rec = None; issue('unreadable')
        if rec is None and not {n.lower() for n in directorio['names']} & {'spec.md', 'evaluation.md', 'tasks.md'} \
                and (escaneada or directorio['status'] == 'ok'):
            continue
        vistas.append({'carpeta': carpeta, 'rec': rec, 'situacion': situacion, 'fuera_de_tope': tamano is None, 'asuntos': [], 'entera': True})
    return vistas, sin_leer


def _fuera(cerradas, abiertas, sin_mirar):
    """Qué queda fuera de una lista de iniciativas, en una frase; `None` si no falta nada. De una carpeta sin mirar no se
    sabe si es una iniciativa: se cuenta como carpeta."""
    partes = [f'{n} {uno if n == 1 else varios}' for n, uno, varios in (
        (abiertas, 'abierta', 'abiertas'), (cerradas, 'cerrada o cancelada', 'cerradas o canceladas'),
        (sin_mirar, 'carpeta sin mirar', 'carpetas sin mirar')) if n]
    return 'Fuera de la lista: ' + ', '.join(partes) + '.' if partes else None


def _recorte(mostradas, cerradas, abiertas, sin_mirar):
    """Lo que la lista deja fuera, con la frase que enseñan todas las pantallas que listan iniciativas."""
    omitidas, vistas = cerradas + abiertas + sin_mirar, mostradas + cerradas + abiertas
    return {'mostradas': mostradas, 'omitidas': omitidas, 'cerradas': cerradas, 'abiertas': abiertas, 'sin_mirar': sin_mirar,
            'criterio': 'abiertas_primero',
            'frase': f'Se muestran {mostradas} de {vistas} iniciativas. ' + _fuera(cerradas, abiertas, sin_mirar)} \
        if omitidas else None


def _preferencia(situacion, ident, con_asunto):
    """Orden en que entran en la lista: las que enlaza la portada, las demás abiertas y las cerradas; a igualdad, la más
    nueva. Al recortar por tamaño salen en el orden contrario."""
    return situacion in CERRADAS, ident not in con_asunto


def _enlazadas(atencion):
    return {f['destino'].get('plan') for f in (atencion or {}).get('filas', ())}


def cartera(project):
    """Cartera del roadmap de `project`: una fila por iniciativa, los totales y lo que espera de la persona. Solo lectura.

    La situación se conoce de TODAS las iniciativas del escaneo (`MAX_SCAN`): las abiertas dan sus asuntos y su página
    aunque no quepan en la lista, y las cerradas solo se listan. Los textos van enteros y sin ocultar: quien la enseña la
    pasa por `publicar_cartera`, que además separa `paginas` (las iniciativas que se pueden abrir)."""
    try:
        ayudantes = _portfolio_helpers(_load_shared, _load_dashboard)
    except Exception:  # noqa: BLE001 - un ayudante ausente o roto no revela su ruta ni su error
        return _vacia('unavailable', 'reader_unavailable')
    resultado = _vacia('ok')
    issues = resultado['issues']

    def issue(status):
        resultado['complete'] = False
        if len(issues) < 16 and {'status': status} not in issues:
            issues.append({'status': status})

    listado, carpetas = _carpetas_roadmap(project, ayudantes[0])
    if listado['status'] not in ('ok', 'incomplete'):
        resultado = _vacia('not_found' if listado['status'] == 'not_found' else 'unavailable', listado['status'])
        resultado['complete'] = False
        return resultado
    if not listado['complete']:
        issue('incomplete_scan')
    # H-17: de la más nueva a la más antigua (las carpetas empiezan por su fecha): los topes de lectura recortan siempre
    # las más ANTIGUAS. fix2 (D-1, C-1): se recorren como mucho MAX_SCAN carpetas; TODAS las demás cuentan como sin mirar,
    # sin tocar el disco.
    sin_mirar = max(0, len(carpetas) - MAX_SCAN)
    if sin_mirar:
        issue('scan_budget')
    vistas, sin_leer = _escanear(project, carpetas[:MAX_SCAN], ayudantes, issue)
    presupuesto = [MAX_LEDGER_BYTES]

    def atencion():
        return ATENCION.del_roadmap([a for v in vistas for a in v['asuntos']], leido=True,
                                    sin_leer=sin_leer + sum(not v['entera'] for v in vistas), omitidas=sin_mirar,
                                    completo=listado['complete'])
    for vista in vistas:                                        # las abiertas, antes: el presupuesto de lectura es suyo
        if vista['situacion'] not in CERRADAS:
            _presentar(project, vista, ayudantes, presupuesto, issue)
    con_asunto = _enlazadas(atencion())
    elegidas = sorted(vistas, key=lambda v: _preferencia(v['situacion'], _id16(v['carpeta']), con_asunto))[:MAX_INITIATIVES]
    for vista in elegidas:
        if 'fila' not in vista:
            _presentar(project, vista, ayudantes, presupuesto, issue)
    dentro = {v['carpeta'] for v in elegidas}
    fuera = [v for v in vistas if v['carpeta'] not in dentro]
    if fuera:
        issue('row_budget')
    cerradas = sum(v['situacion'] in CERRADAS for v in fuera)
    resultado['iniciativas'] = filas = [v['fila'] for v in vistas if v['carpeta'] in dentro]
    resultado['totales'] = _totales(filas)
    resultado['atencion'] = atencion()
    resultado['recorte'] = _recorte(len(filas), cerradas, len(fuera) - cerradas, sin_mirar)
    resultado['paginas'] = {'planes': [{k: v['fila'][k] for k in ('id', 'slug', 'titulo', 'tiene_plan')} for v in vistas
                                       if 'fila' in v and v['fila']['tiene_pagina']], 'fuera': _fuera(cerradas, 0, sin_mirar)}
    if not resultado['complete']:
        resultado['status'] = 'partial'
    return resultado


def publicar_cartera(datos, scrub):
    """`(cartera, paginas)` tal como se enseñan. Es el único camino de `cartera()` a una pantalla, y siempre en este orden:
    ocultar los datos sensibles, recortar cada texto a su tope y medir la respuesta (`ajustar_cartera`).
    `paginas` = `{'planes': [{id, slug, titulo, tiene_plan}], 'fuera': frase o None}`."""
    publica = _scrubbed(datos, scrub)
    paginas = publica.pop('paginas', None) or {'planes': [], 'fuera': None}
    return ajustar_cartera(publica), paginas


def ajustar_cartera(cartera):
    """La misma cartera en `MAX_RESPONSE_BYTES`, sin tocar la recibida. Es SIEMPRE el último paso: quien añade algo a una
    cartera ya publicada (`cartera_caducada`, la consola con sus sesiones) termina aquí y después solo codifica. Si no
    cabe, salen iniciativas de la lista (la última en preferencia primero) y, sin ninguna, asuntos: lo que sale se cuenta."""
    filas, con_asunto = list(cartera.get('iniciativas') or []), _enlazadas(cartera.get('atencion'))
    publica = {**cartera, 'iniciativas': filas} if 'iniciativas' in cartera else dict(cartera)
    while len(_encoded(publica)) > MAX_RESPONSE_BYTES:
        if filas:
            i = max(range(len(filas)), key=lambda n: (_preferencia(filas[n]['situacion'], filas[n]['id'], con_asunto), n))
            cerrada = filas.pop(i)['situacion'] in CERRADAS
            r = publica.get('recorte') or {'cerradas': 0, 'abiertas': 0, 'sin_mirar': 0}
            publica['recorte'] = _recorte(len(filas), r['cerradas'] + cerrada, r['abiertas'] + (not cerrada), r['sin_mirar'])
            publica['totales'] = _totales(filas)
        elif (publica.get('atencion') or {}).get('filas'):
            publica['atencion'] = ATENCION.con_una_menos(publica['atencion'])
        else:
            raise ValueError('response budget')
        publica['complete'], publica['status'] = False, 'partial'
        avisos = publica.get('issues') or []
        if {'status': 'output_budget'} not in avisos:
            publica['issues'] = avisos[:15] + [{'status': 'output_budget'}]
    return publica


def cartera_caducada(cartera, *, fallo=True):
    """Una cartera ya publicada que no viene de la última lectura: conserva sus datos y su `observed_at`, lo avisa si fue
    un fallo (`recalculo_fallido`) y su portada deja de darse por completa."""
    avisos = cartera['issues']
    if fallo and {'status': 'recalculo_fallido'} not in avisos:
        avisos = avisos[:15] + [{'status': 'recalculo_fallido'}]
    return ajustar_cartera({**cartera, 'issues': avisos, 'atencion': ATENCION.caducada(cartera['atencion'], fallo=fallo)})


# --- Plan de una iniciativa (T-23/T-24) -----------------------------------------------------------------------

def _carpeta(project, ident, reader):
    """Carpeta de `docs/roadmap` cuyo `sha256(carpeta)[:16]` es `ident`, o `None` (id mal formado, sin roadmap o
    carpeta que no es un directorio). Solo se resuelve el id contra los nombres que lista `local-read.py`."""
    if not isinstance(ident, str) or not ID16_RE.fullmatch(ident):
        return None
    listado = reader.list_names(project, 'docs/roadmap', max_entries=MAX_NOMBRES)
    if listado['status'] not in ('ok', 'incomplete'):
        return None
    for nombre in listado['names']:
        if _id16(nombre) == ident:
            directorio = reader.list_names(project, 'docs/roadmap/' + nombre, max_entries=1)
            return nombre if directorio['status'] in ('ok', 'incomplete') else None
    return None


def _ahora():
    return datetime.datetime.now(datetime.timezone.utc).isoformat().replace('+00:00', 'Z')


def _vista(project, ident):
    """(carpeta, proyección de `ledger-view`) de la iniciativa `ident`; `None` si el id no se resuelve; `ImportError`
    y compañía si falta un ayudante (el llamador lo traduce a «no disponible»)."""
    reader = _load_shared('local-read.py')
    carpeta = _carpeta(project, ident, reader)
    if carpeta is None:
        return None
    return carpeta, _load_ledger_view().leer(Path(str(project)) / 'docs' / 'roadmap' / carpeta)


def _con_avisos(respuesta, vista):
    """Los `avisos` de la proyección (vocabulario cerrado, p. ej. `rangos_sin_expandir`) viajan en la respuesta solo
    cuando los hay: sin ellos, «Sin revisión registrada» pasaría por un dato completo (I3-4)."""
    if vista.get('avisos'):
        respuesta['avisos'] = list(vista['avisos'])
    return respuesta


def firma_ledger(project, ident):
    """`(mtime, tamaño, hash)` del `tasks.md` de la iniciativa `ident`: cambia cuando cambia lo que `plan`/`tarea`
    proyectan (el hash cubre el mtime grueso). `None` si el id no se resuelve; `()` si no se puede leer (cuenta en
    `FIRMA_FALLOS`). Solo sirve para invalidar cachés; cualquier otra excepción sube al llamador."""
    reader = _load_shared('local-read.py')             # una carga por firma: la consola la pide en cada sondeo (T-08)
    carpeta = _carpeta(project, ident, reader)
    if carpeta is None:
        return None
    try:
        firma = _estado_fichero(os.path.join(str(project), 'docs', 'roadmap', carpeta, 'tasks.md'),
                                _LecturaFirma(project, reader))
    except _SinFirma:
        FIRMA_FALLOS['oserror'] += 1
        return None                                     # redirigido, no regular o ilegible: el cálculo normal lo reporta
    if firma is None:
        FIRMA_FALLOS['oserror'] += 1
        return ()
    return firma


def _bloqueo(t):
    """El bloqueo vigente de la tarea. El motivo viaja como `motivo_bloqueo`: `motivo` es vocabulario cerrado aquí.
    Sale entero, como las notas: solo lo recorta `_scrubbed` (`_CAPS`), después de ocultar los datos sensibles."""
    b = t['bloqueo']
    return b and {'desde': b['desde'], 'motivo_bloqueo': _limpio(b['motivo']), 'desbloquea': _limpio(b['desbloquea'])}


def _fila_plan(t):
    return {'id': t['id'], 'titulo': _limpio(t['titulo']), 'fase_nombre': _limpio(t['fase']),
            'estado_tarea': t['estado'], 'literal': _limpio(t['literal']),
            'horas': {'real': t['horas']['ia']['real'], 'est': t['horas']['ia']['est'],
                      'fuente': t['horas']['ia']['fuente']},
            'gaps': len(t['gaps']), 'ronda': t['revision']['intento'] if t['gaps'] else None, 'cerrada': t['cerrada'], 'bloqueo': _bloqueo(t)}


def plan(project, ident):
    """Kanban de la iniciativa `ident` (id16): solo lo que pinta una tarjeta. `None` si el id no se resuelve.

    Un ledger que no se puede mostrar (`fuera_de_tope`, `ilegible`, `sin_ledger`, `sin_tareas`, `sin_lectura`) lleva
    su estado y NINGUNA cifra (`tareas: null`, nunca una lista vacía que parezca «sin tareas»). Las tareas con un
    estado fuera del vocabulario llevan `estado_tarea: null` y el literal; la página las pone en su franja."""
    try:
        resuelto = _vista(project, ident)
        return None if resuelto is None else _plan_de(ident, *resuelto)
    except Exception:  # noqa: BLE001 - un ayudante ausente o roto no revela su ruta ni su error
        return _plan_vacio(ident, None, 'unavailable', 'reader_unavailable')


def _plan_de(ident, carpeta, vista):
    estado = vista['status']
    respuesta = _plan_vacio(ident, carpeta, 'ok' if estado == 'ok' else estado, None if estado == 'ok' else estado)
    if estado != 'ok':
        return respuesta
    _con_avisos(respuesta, vista)
    respuesta['resumen'] = _recuento(_dashboard(), [t['estado'] for t in vista['tareas']])   # antes de recortar
    filas = [_fila_plan(t) for t in vista['tareas']]
    if len(filas) > MAX_TAREAS:
        respuesta['omitidas'] = len(filas) - MAX_TAREAS
        respuesta['complete'] = False
        respuesta['status'] = 'partial'
        respuesta['issues'].append({'status': 'task_budget'})
        filas = filas[:MAX_TAREAS]
    respuesta['tareas'] = filas
    return respuesta


def _env_tarea(ident, tarea_id, status, issue=None):
    return {'version': 1, 'source': 'ledger_tarea', 'status': status, 'complete': status == 'ok',
            'observed_at': _ahora(), 'id': ident, 'tarea_id': tarea_id,
            'issues': [{'status': issue}] if issue else [], 'omitidos': {'criterios': 0, 'gaps': 0}, 'tarea': None}


def tarea(project, ident, tarea_id):
    """Detalle de la tarea `tarea_id` de la iniciativa `ident` (id16). `None` si el id o la tarea no se resuelven.

    Trae descripción, criterios con su casilla, `Verificación` (≤ 2.000 caracteres) y su salida, dependencias, la
    última revisión con sus gaps abiertos y la marca `archivado` (solo el enlace: `execution-history.md` no se lee).
    Criterios y gaps se topan (`MAX_CRITERIOS`, `MAX_GAPS`) y lo omitido se cuenta en `omitidos`: nunca se inventa."""
    if not isinstance(tarea_id, str) or not TAREA_RE.fullmatch(tarea_id):
        return None
    try:
        resuelto = _vista(project, ident)
    except Exception:  # noqa: BLE001 - un ayudante ausente o roto no revela su ruta ni su error
        return _env_tarea(ident, tarea_id, 'unavailable', 'reader_unavailable')
    if resuelto is None:
        return None
    _, vista = resuelto
    if vista['status'] != 'ok':
        return _env_tarea(ident, tarea_id, vista['status'], vista['status'])
    t = next((x for x in vista['tareas'] if x['id'] == tarea_id), None)
    return None if t is None else _con_avisos(_detalle(ident, tarea_id, t), vista)


def plan_y_detalles(project, ident):
    """`(plan, {T-XX: detalle})` de la iniciativa `ident` con UNA lectura y UNA proyección del ledger (el exportado
    pedía `tarea()` por tarea y reproyectaba el ledger entero cada vez). Cada valor es lo que devuelven `plan()` y
    `tarea()`. `None` si el id no se resuelve; con un ledger no mostrable, sin detalles."""
    try:
        resuelto = _vista(project, ident)
        respuesta = None if resuelto is None else _plan_de(ident, *resuelto)
    except Exception:  # noqa: BLE001 - un ayudante ausente o roto no revela su ruta ni su error
        return _plan_vacio(ident, None, 'unavailable', 'reader_unavailable'), {}
    if resuelto is None:
        return None
    if resuelto[1]['status'] != 'ok':
        return respuesta, {}
    return respuesta, {t['id']: _con_avisos(_detalle(ident, t['id'], t), resuelto[1]) for t in resuelto[1]['tareas']}


def _detalle(ident, tarea_id, t):
    """Respuesta `api/plan-<id16>-<T-XX>` de la tarea `t` de una proyección ya leída."""
    v, r = t['verificacion'], t['revision']
    respuesta = _env_tarea(ident, tarea_id, 'ok')
    respuesta['omitidos'] = {'criterios': max(0, len(t['criterios']) - MAX_CRITERIOS),
                             'gaps': max(0, len(t['gaps']) - MAX_GAPS)}
    if any(respuesta['omitidos'].values()):
        respuesta['status'], respuesta['complete'] = 'partial', False
        respuesta['issues'].append({'status': 'task_budget'})
    respuesta['tarea'] = {
        'id': t['id'], 'titulo': _limpio(t['titulo']), 'fase_nombre': _limpio(t['fase']),
        'estado_tarea': t['estado'], 'literal': _limpio(t['literal']),
        'descripcion': _limpio(t['descripcion']),
        'criterios': [{'criterio': _limpio(c['texto']), 'marcado': c['marcado']}
                      for c in t['criterios'][:MAX_CRITERIOS]],
        'verificacion': _limpio(v['texto']) if v else None,
        'verificacion_recortada': bool(v and v['recortada']),
        'ejecutada': _limpio(v['ejecutada']) if v else None,
        'salida': _limpio(v['salida']) if v else None,
        'dependencias': t['dependencias'][:40], 'archivado': t['archivado'], 'cerrada': t['cerrada'],
        'horas': t['horas'], 'bloqueo': _bloqueo(t), 'notas': _limpio(t['notas']),
        'revision': {'intento': r['intento'], 'cabecera': _limpio(r['cabecera']),
                     'abiertos': r['abiertos']} if r else None,
        'gaps': [{'intento': g['intento'], 'num': g['num'], 'grado': g['grado'], 'gap': _limpio(g['gap']),
                  'correccion': _limpio(g['correccion'])} for g in t['gaps'][:MAX_GAPS]]}
    return respuesta


def _plan_vacio(ident, carpeta, status, issue):
    return {'version': 1, 'source': 'ledger_plan', 'status': status, 'complete': status == 'ok',
            'observed_at': _ahora(), 'id': ident, 'slug': _limpio(carpeta),
            'issues': [{'status': issue}] if issue else [], 'vocabulario': list(ESTADOS_LEDGER),
            'omitidas': 0, 'resumen': None, 'tareas': None}


# --- Memoria (T-30..T-35) -------------------------------------------------------------------------------------------

MEM_MAX_ITEMS = 20                  # candidatos y entradas aprobadas que lista la bandeja por estado
MEM_MAX_RELACIONES = 20             # igual que `knowledge-view.MAX_RESULTS`: un salto, nunca el grafo entero
MEM_MAX_SESIONES = 2                # lo que devuelve `journal.select_entries` (su contrato; no se amplía)
MEM_MAX_BACKENDS = 8
MEM_OUTBOX_LEIDOS = 64              # manifiestos de `done/` que se leen para la última publicación
KS = '.claude/knowledge-services'
CANDIDATOS = ('pending', 'needs_changes', 'rejected')
_BACKEND_RE = re.compile(r'[a-z][a-z0-9_-]{0,31}', re.ASCII)
_ISO_Z = re.compile(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z', re.ASCII)
_URL_UI = re.compile(r'https?://[^\s?#@\\\x00-\x1f]{1,190}')
_MARCA_REDACTOR = '[secreto redactado]'
# Redes que el guardrail de nemesis (`lib-guardrail.sh`) admite como locales/privadas. Aqui se comparan como REDES y no
# por prefijo de texto: `127.0.0.1.example.com` no es loopback.
_REDES_LOCALES = tuple(ipaddress.ip_network(n) for n in (
    '127.0.0.0/8', '10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16', '169.254.0.0/16', '::1/128', 'fc00::/7', 'fe80::/10'))
_SUFIJOS_LOCALES = ('.test', '.local', '.localhost', '.internal')


def _host_local(url):
    """`True` si el host de `url` es loopback o privado (mismo criterio que `lib-guardrail.sh`); nunca resuelve nombres."""
    try:
        host = urllib.parse.urlsplit(url).hostname
    except ValueError:
        return False
    if not host:
        return False
    host = host.lower().rstrip('.')
    if host in ('localhost', 'host.docker.internal') or host.endswith(_SUFIJOS_LOCALES):
        return True
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False
    return any(ip.version == red.version and ip in red for red in _REDES_LOCALES)


def _fecha_ok(valor):
    """`AAAA-MM-DD` real (ASCII y existente en el calendario); si no, `None`."""
    if not isinstance(valor, str) or not _FECHA.fullmatch(valor):
        return None
    try:
        datetime.date.fromisoformat(valor)
    except ValueError:
        return None
    return valor


def _iso_z_ok(valor):
    """Instante `AAAA-MM-DDTHH:MM:SSZ` real: el validador de la pagina (`Date.parse`) rechaza uno imposible."""
    if not isinstance(valor, str) or not _ISO_Z.fullmatch(valor):
        return False
    try:
        datetime.datetime.fromisoformat(valor[:-1])
    except ValueError:
        return False
    return True


def _corta(texto, tope):
    """Corta a `tope` code points sin partir la marca del redactor."""
    if len(texto) <= tope:
        return texto
    inicio = texto.find(_MARCA_REDACTOR)
    while inicio != -1:
        if inicio < tope < inicio + len(_MARCA_REDACTOR):
            return texto[:inicio]
        inicio = texto.find(_MARCA_REDACTOR, inicio + 1)
    return texto[:tope]


def _redactado(redact, valor, tope):
    """redactar -> quitar controles -> recortar (el orden de `redact.py`: el secreto se reconoce entero antes de cortar)."""
    if valor is None:
        return None
    return _corta(_CONTROLES.sub(' ', redact.redactar(str(valor))), tope)


def _lista_redactada(redact, valores, tope, maximo=3):
    return [_redactado(redact, v, tope) for v in (valores if isinstance(valores, list) else [])[:maximo] if isinstance(v, str)]


def _issue_memoria(datos):
    def issue(codigo):
        datos['complete'] = False
        if len(datos['issues']) < 16 and {'status': codigo} not in datos['issues']:
            datos['issues'].append({'status': codigo})
        if datos['status'] in ('ok', 'not_found'):
            datos['status'] = 'partial'
    return issue


def _memoria_vacia(status, issue=None):
    estados = {e: {'situacion': 'no_disponible', 'n': None, 'items': []} for e in CANDIDATOS}
    datos = {'version': 1, 'source': 'memoria_panel', 'observed_at': _ahora(), 'status': status,
             'complete': status == 'ok', 'issues': [], 'total': 0, 'recortado': 0, 'conteos': {}, 'entradas': [],
             'bandeja': {'estados': estados, 'aprobadas': {'n': None, 'items': []}}, 'backends': [],
             'journal': {'status': 'unavailable', 'sesiones': []}}
    if issue:
        datos['issues'].append({'status': issue})
    return datos


def _recortar_bandeja(datos, limite, tope=None):
    """Quita elementos del FINAL de la lista mas larga de la bandeja hasta que ocupe `limite` bytes (o, con `tope`, hasta
    que la respuesta entera quepa). Los conteos `n` no cambian: son los de la carpeta, no los listados."""
    bandeja = datos.get('bandeja')
    if not isinstance(bandeja, dict):
        return

    def listas():
        yield from (e['items'] for e in bandeja['estados'].values() if e.get('items'))
        if bandeja['aprobadas'].get('items'):
            yield bandeja['aprobadas']['items']

    def pesa(valor):
        return len(json.dumps(valor, ensure_ascii=False).encode('utf8'))
    while (pesa(datos) > tope) if tope is not None else (pesa(bandeja) > limite):
        mayor = max(listas(), key=len, default=None)
        if not mayor:
            break
        mayor.pop()


def ajustar_memoria(datos, tope=MAX_RESPONSE_BYTES):
    """Recorta `entradas` por el final hasta que la respuesta quepa en `tope` bytes (los conteos siguen siendo los del
    corpus entero) y lo declara (`recortado`, `status: partial`). Lo usan `memoria` y el servidor, que vuelve a medir
    DESPUÉS de anonimizar (anonimizar alarga el texto)."""
    def tamano():
        return len(json.dumps(datos, ensure_ascii=False).encode('utf8'))
    exceso = tamano() - tope
    if exceso <= 0:
        return datos
    # La bandeja nunca agota el presupuesto entera: se recorta primero a la mitad (sus `n` siguen siendo los reales y la
    # pagina dice «se listan X de n»); despues las entradas por el final; y solo si aun asi no cabe, mas bandeja.
    _recortar_bandeja(datos, tope // 2)
    exceso = tamano() - tope
    filas = datos['entradas']
    while filas and exceso > 0:
        exceso -= len(json.dumps(filas.pop(), ensure_ascii=False).encode('utf8')) + 1
        datos['recortado'] += 1
    while filas and tamano() > tope:
        filas.pop()
        datos['recortado'] += 1
    if tamano() > tope:
        _recortar_bandeja(datos, 0, tope=tope)
    datos['complete'], datos['status'] = False, 'partial'
    if {'status': 'output_budget'} not in datos['issues'] and len(datos['issues']) < 16:
        datos['issues'].append({'status': 'output_budget'})
    return datos


def _fila_entrada(e, redact, sucesion):
    sustituida = [i for r, _x, i in sucesion if r == 'sustituida por']
    fecha = _fecha_ok((e.get('fecha') or '').strip())
    return {'id': e['id'], 'tipo': _redactado(redact, e['tipo'], 160) or '', 'estado': _redactado(redact, e['estado'], 160) or '',
            'area': _redactado(redact, e['area'], 160) or '', 'titular': _redactado(redact, e['titular'], 160) or '',
            'fecha': fecha, 'ruta': e['ruta'],
            'iniciativa': _redactado(redact, e.get('iniciativa') or '', 80),
            'origen': 'approved' if str(e['ruta']).startswith('docs/knowledge/approved/') else 'proyecto',
            'vigente': e['estado'] != 'obsoleta' and not sustituida,
            'sustituida_por': _etiquetas(redact, sustituida),
            'sustituye_a': _etiquetas(redact, [i for r, _x, i in sucesion if r == 'sustituye a'])}


def _etiqueta(redact, valor):
    """Id de un sucesor (que puede NO estar en el corpus): redactado, sin controles y de <= 256 puntos de codigo, como
    pide la pagina; nunca vacio."""
    return _redactado(redact, valor, 256).strip() or '(sin id)'


def _etiquetas(redact, valores, maximo=16):
    """Hasta `maximo` etiquetas distintas (la pagina rechaza mas de 16)."""
    salida = []
    for valor in valores:
        etiqueta = _etiqueta(redact, valor)
        if etiqueta not in salida and len(salida) < maximo:
            salida.append(etiqueta)
    return salida


def _relaciones_de(find, unicos, e, redact):
    rel = find.relaciones(unicos, e)
    # Claves propias (`por_iniciativa`, `por_area`): `area` es una clave de texto mostrado del saneador y no puede contener ids.
    salida = {'sucesion': [], 'por_iniciativa': [], 'por_area': [], 'enlaces': []}
    origen = {'sucesion': 'sucesion', 'por_iniciativa': 'iniciativa', 'por_area': 'area', 'enlaces': 'enlaces'}
    filas = {grupo: rel.get(origen[grupo], []) for grupo in salida}
    total = sum(len(f) for f in filas.values())
    # Reparto por turnos: el cupo de 20 se comparte y ningun grupo con relaciones se queda sin ninguna en silencio.
    cupo = dict.fromkeys(salida, 0)
    quedan = MEM_MAX_RELACIONES
    while quedan and any(cupo[g] < len(filas[g]) for g in salida):
        for grupo in salida:
            if quedan and cupo[grupo] < len(filas[grupo]):
                cupo[grupo] += 1
                quedan -= 1
    for grupo in salida:
        for fila in filas[grupo][:cupo[grupo]]:
            if grupo == 'sucesion':
                relacion, destino, ident = fila
                salida[grupo].append({'relacion': relacion, 'id': _etiqueta(redact, ident), 'ausente': destino is None})
            else:
                salida[grupo].append(fila['id'])
    salida['recortado'] = total > MEM_MAX_RELACIONES
    salida['total'] = total
    return salida


def _entradas_memoria(project, datos, redact, relaciones):
    """Proyecta el corpus de `knowledge-view.snapshot` + `knowledge-find.parsear_corpus`: la misma lectura acotada que
    `api/memory`; aquí solo se resumen metadatos (el cuerpo de una entrada no viaja)."""
    issue = _issue_memoria(datos)
    view, find = _load_shared('knowledge-view.py'), _load_shared('knowledge-find.py')
    snap = view.snapshot(project)
    for codigo in snap['corpus_read']['issues']:
        issue(codigo)
    try:
        corpus = find.parsear_corpus(snap['files'])
    except Exception:  # noqa: BLE001 - un corpus que no parsea se dice, sin su causa
        issue('corpus_ilegible')
        corpus = []
    validas = []
    for e in corpus:
        ident = e.get('id')
        if (not isinstance(ident, str) or not 0 < len(ident) <= 256 or redact.redactar(ident) != ident
                or _CONTROLES.search(ident)):
            issue('identidad_invalida')
            continue
        validas.append(e)
    cuentas = {}
    for e in validas:
        cuentas[e['id'].casefold()] = cuentas.get(e['id'].casefold(), 0) + 1
    if any(n > 1 for n in cuentas.values()):
        issue('identidad_duplicada')
    unicos = [e for e in validas if cuentas[e['id'].casefold()] == 1]
    sucesion = getattr(find, '_relaciones_sucesion', None)
    filas, conteos, rel, vistos = [], {}, {}, set()
    for e in sorted(validas, key=find.clave_orden):
        if e['id'] in vistos:      # el mismo id dos veces: una sola fila (la pagina rechaza ids repetidos); el aviso ya esta dado
            continue
        vistos.add(e['id'])
        unico = cuentas[e['id'].casefold()] == 1
        suc = (sucesion(unicos, e) if sucesion else find.relaciones(unicos, e)['sucesion']) if unico else []
        fila = _fila_entrada(e, redact, suc)
        filas.append(fila)
        conteos.setdefault(fila['tipo'], {}).setdefault(fila['estado'], 0)
        conteos[fila['tipo']][fila['estado']] += 1
        if relaciones and unico:
            rel[e['id']] = _relaciones_de(find, unicos, e, redact)
    datos['entradas'], datos['conteos'], datos['total'] = filas, conteos, len(filas)
    if relaciones:
        datos['relaciones'] = rel
    if not filas and datos['complete']:
        datos['status'] = 'not_found'
    return filas


def _titular_candidato(texto):
    for linea in texto.splitlines():
        if linea.startswith('# '):
            return linea[2:].strip()
    return ''


def _bandeja(project, reader, find, redact, aprobadas):
    """Candidatos del curador por estado (carpetas de `docs/knowledge/candidates/`) y lo aprobado. Solo lectura: el panel
    no ofrece ninguna decisión; es de `knowledge-curator` (ADR-018)."""
    estados = {}
    for estado in CANDIDATOS:
        ruta = 'docs/knowledge/candidates/' + estado
        listado = reader.list_names(project, ruta, max_entries=128)
        if listado['status'] == 'not_found':
            estados[estado] = {'situacion': 'ausente', 'n': 0, 'items': []}
            continue
        if listado['status'] not in ('ok', 'incomplete'):
            estados[estado] = {'situacion': 'no_disponible', 'n': None, 'items': []}
            continue
        nombres = [n for n in listado['names'] if n.lower().endswith('.md') and n.lower() != 'readme.md']
        items = []
        for nombre in nombres[:MEM_MAX_ITEMS]:
            lectura = reader.read_text(project, ruta + '/' + nombre, max_bytes=16 * 1024)
            fm, cuerpo = find.frontmatter(lectura['text']) if lectura['status'] == 'ok' else ({}, '')
            items.append({'candidato': _redactado(redact, nombre, 160),
                          'origen': 'candidate', 'ruta': ruta + '/' + nombre,
                          'titular': _redactado(redact, _titular_candidato(cuerpo) or None, 160),
                          'category': _redactado(redact, fm.get('category') or None, 40)})
        estados[estado] = {'situacion': 'ok' if listado['complete'] else 'incompleto', 'n': len(nombres), 'items': items}
    lista = [{'id': f['id'], 'titular': f['titular'], 'area': f['area']} for f in aprobadas]
    return {'estados': estados, 'aprobadas': {'n': len(lista), 'items': lista[:MEM_MAX_ITEMS]}}


def _json_acotado(reader, project, ruta, tope=256 * 1024):
    lectura = reader.read_text(project, ruta, max_bytes=tope)
    if lectura['status'] != 'ok':
        return None
    try:
        return json.loads(lectura['text'])
    except (ValueError, RecursionError):
        return None


def _existe(reader, project, ruta):
    return reader.read_bytes(project, ruta, max_bytes=1)['status'] in ('ok', 'too_large')


def _ruta_del_proyecto(project, valor):
    """Ruta relativa y segura dentro del proyecto (acepta una absoluta que caiga dentro); si no, `None`."""
    if not isinstance(valor, str) or not valor or '\x00' in valor:
        return None
    try:
        if os.path.isabs(valor):
            valor = Path(valor).resolve().relative_to(Path(str(project)).resolve()).as_posix()
        partes = valor.replace('\\', '/').split('/')
    except (OSError, ValueError):
        return None
    if any(p in ('', '.', '..') or ':' in p for p in partes):
        return None
    return '/'.join(partes)


def _ultima_publicacion(reader, project, backend):
    """`(fecha, parcial)`: el `completado_en` MAS RECIENTE de `done/*.manifest.json` de la outbox del backend (la fecha
    real de materializacion que escribe `outbox.completar`; nunca el `mtime`) y si el listado o la lectura se quedaron cortos."""
    ruta = f'{KS}/_sync-outbox/{backend}/done'
    listado = reader.list_names(project, ruta, max_entries=256)
    if listado['status'] not in ('ok', 'incomplete'):
        return None, False
    todos = sorted((n for n in listado['names'] if n.endswith('.manifest.json')), reverse=True)
    mejor = None
    for nombre in todos[:MEM_OUTBOX_LEIDOS]:
        dato = _json_acotado(reader, project, ruta + '/' + nombre, 16 * 1024)
        fecha = dato.get('completado_en') if isinstance(dato, dict) else None
        if _iso_z_ok(fecha) and (mejor is None or fecha > mejor):
            mejor = fecha
    # `list_names` devuelve un prefijo del directorio si hay mas de 256 ficheros, y solo se leen `MEM_OUTBOX_LEIDOS`:
    # en ambos casos puede haber una publicacion mas reciente que no se vio («al menos»).
    return mejor, (not listado['complete']) or len(todos) > MEM_OUTBOX_LEIDOS


_TIPO_ADAPTADOR = re.compile(r'[a-z][a-z0-9-]{0,39}', re.ASCII)   # la forma que acepta el cargador de knowledge-services


def _sin_adaptador_en_el_plugin(tipo):
    """T-41 fix1 (gap 10): ¿el plugin NO trae adaptador para `tipo`? Mismo nombre de fichero que busca el cargador
    (`<type>.py` o `backend_<type>.py`, `-` por `_`) en `skills/knowledge-services/backends/`; solo se comprueba que el
    fichero exista, nunca se carga. Un adaptador del proyecto (`--backends-dir`) no se ve desde aqui: la pagina lo
    dice como «sin adaptador en el plugin» y `/doctor` o `knowledge-sync.py --check` dan el diagnostico."""
    if not _TIPO_ADAPTADOR.fullmatch(tipo or ''):
        return True
    base = tipo.replace('-', '_')
    carpeta = HERE.parent.parent / 'knowledge-services' / 'backends'
    return not any((carpeta / nombre).is_file() for nombre in (f'{base}.py', f'backend_{base}.py'))


def _fila_backend(project, reader, ident, cfg):
    tipo = cfg.get('type') if isinstance(cfg.get('type'), str) else ''
    conf = cfg.get('config') if isinstance(cfg.get('config'), dict) else {}
    situacion = 'configurado'
    if cfg.get('enabled') is False:
        situacion = 'deshabilitado'
    fila = {'backend': ident, 'tipo': tipo[:40], 'situacion': situacion,
            'entradas': None, 'ultima': None, 'ultima_parcial': False, 'interrumpida': False, 'ui_url': None,
            'ui_url_no_local': False,
            'sin_adaptador': situacion == 'configurado' and _sin_adaptador_en_el_plugin(tipo)}
    fila['ultima'], fila['ultima_parcial'] = _ultima_publicacion(reader, project, ident)
    url = conf.get('ui_url')
    if isinstance(url, str) and _URL_UI.fullmatch(url):
        # Un repo clonado no puede apuntar el enlace «abrir» a un host externo: solo loopback/privado (guardrail de nemesis).
        if _host_local(url):
            fila['ui_url'] = url
        else:
            fila['ui_url_no_local'] = True
    return fila


def _backends(project, reader, issue):
    """Qué se publicó en cada backend de `taxonomy.json`, leyendo SOLO ficheros locales: ninguna conexión, ninguna
    llamada a `health`, ninguna fecha de `mtime`. Lo que la fuente no trae es `None` («sin datos» en la página)."""
    configurados = {}
    leida = reader.read_text(project, KS + '/taxonomy.json', max_bytes=64 * 1024)
    if leida['status'] == 'ok':
        try:
            declarados = json.loads(leida['text']).get('backends')
            configurados = declarados if isinstance(declarados, dict) else {}
        except (ValueError, AttributeError, RecursionError):
            issue('taxonomia_invalida')
    elif leida['status'] != 'not_found':
        issue('taxonomia_' + leida['status'])
    filas = [_fila_backend(project, reader, ident, cfg) for ident, cfg in list(configurados.items())[:MEM_MAX_BACKENDS]
             if isinstance(ident, str) and _BACKEND_RE.fullmatch(ident) and isinstance(cfg, dict)]
    return sorted(filas, key=lambda f: f['backend'])


def _journal(project, redact):
    """Sesiones recientes del journal con su continuidad, por la selección pública y acotada de `journal.py`
    (`select_entries`: ya redacta y recorta). Son CITAS del historial, no instrucciones."""
    try:
        resultado = _load_shared('journal.py').select_entries(str(project))
    except Exception:  # noqa: BLE001 - sin el lector, «no disponible», sin su causa
        return {'status': 'unavailable', 'sesiones': []}
    estado = resultado.get('status') if isinstance(resultado, dict) else None
    if estado not in ('ok', 'empty', 'not_found', 'incomplete'):
        return {'status': 'unavailable', 'sesiones': []}
    sesiones = []
    # Con una lectura incompleta (frontmatter roto, mas de 128 ficheros) `journal.py` no promueve nada a `entries`, pero
    # ofrece las `candidates` legibles: se muestran, con la lista marcada como incompleta (no acredita ausencia ni «las ultimas»).
    lista = resultado.get('candidates') if estado == 'incomplete' else resultado.get('entries')
    for e in (lista or [])[:MEM_MAX_SESIONES]:
        if not isinstance(e, dict):
            continue
        c = e.get('continuidad') if isinstance(e.get('continuidad'), dict) else {}
        sesiones.append({'fecha': _fecha_ok(str(e.get('fecha') or '')), 'origen': 'journal',
                         'ruta': 'docs/knowledge/journal/' + e['entry'],
                         'session_id': e['session_id'] if e.get('identity_resolvable') else None,
                         'iniciativa': _redactado(redact, e.get('iniciativa') or '', 80),
                         'resumen': _redactado(redact, e.get('resumen') or '', 240),
                         'objetivo': _redactado(redact, c.get('objetivo'), 240),
                         'punto_actual': _redactado(redact, c.get('punto_actual'), 240),
                         'siguientes_pasos': _lista_redactada(redact, c.get('siguientes_pasos'), 240),
                         'bloqueos': _lista_redactada(redact, c.get('bloqueos'), 240),
                         'descartados': _lista_redactada(redact, c.get('descartados'), 240),
                         'decisiones': _lista_redactada(redact, e.get('decisiones'), 240),
                         'pendientes': _lista_redactada(redact, e.get('pendientes'), 240)})
    return {'status': estado, 'sesiones': sesiones}


def memoria(project, relaciones=False):
    """Proyección de Memoria para `api/memoria` y la copia exportada: entradas por tipo y estado con su sucesión y su
    «vigente», bandeja del curador, backends y journal. Solo lectura y sin red. `relaciones=True` (copia exportada, que
    no puede preguntar a `api/memory`) añade las de cada entrada: ids de un salto, como `knowledge-find --related`.
    Un dato que una fuente no trae es `None`; nunca se inventa ni se pinta como 0."""
    try:
        redact = _load_shared('redact.py')
        reader = _load_shared('local-read.py')
        find = _load_shared('knowledge-find.py')
    except Exception:  # noqa: BLE001 - un ayudante ausente o roto no revela su ruta ni su error
        return _memoria_vacia('unavailable', 'reader_unavailable')
    datos = _memoria_vacia('ok')
    datos['bandeja'] = None
    datos['journal'] = {'status': 'unavailable', 'sesiones': []}
    try:
        filas = _entradas_memoria(project, datos, redact, relaciones)
        datos['bandeja'] = _bandeja(project, reader, find, redact, [f for f in filas if f['origen'] == 'approved'])
        datos['backends'] = _backends(project, reader, _issue_memoria(datos))
        datos['journal'] = _journal(project, redact)
    except Exception:  # noqa: BLE001 - una lectura que falla no deja la página a medias: vacía y dicho
        return _memoria_vacia('unavailable', 'read_failed')
    return datos if relaciones else ajustar_memoria(datos)


# --- Agentes en vivo (panel-redesign T-48): proyección del historial de actividad ---------------------------------
# Dueño de los datos: `agent-activity-store.history` (lectura sin bloqueo ni reparación) y las reglas puras de
# `agent-activity.py` (`project_runs`). Aquí solo se da forma a las dos respuestas de la API (design I-04); el
# servidor valida el historial, sanea el texto mostrado y aplica el tope de 64 KiB.
ACTIVIDAD_MAX_EVENTOS_RUN = 150     # línea de tiempo de un run: los últimos N, con `recortado`
ACTIVIDAD_MAX_RECIENTES = 10        # «actividad reciente» de Inicio (T-50)
ACTIVIDAD_ACTIVAR = 'Para activarla, define "sesion": {"actividad": true} en .claude/dev.json.'
KEY16_RE = re.compile(r'[a-f0-9]{16}', re.ASCII)


def _actividad_proyeccion():
    return _load_shared('agent-activity.py')


def _fila_run(run, eventos):
    return {'key16': run['run_key'][:16], 'runtime': run['runtime'], 'scope': run['scope'], 'role': run['role'],
            'estado': run['estado'], 'iniciado_at': run['started_at'], 'ultima_senal_at': run['last_seen'],
            'edad_s': run['age_seconds'], 'duracion_s': run['duration_seconds'],
            'ultima_herramienta': run['last_tool'], 'eventos': eventos}


def _runs_proyectados(historia, now):
    proyeccion = _actividad_proyeccion().project_runs(historia['runs'], now=now, events=historia['events'])
    if proyeccion['status'] != 'ok':
        raise ValueError('invalid_runs')
    cuenta = {}
    for evento in historia['events']:
        cuenta[evento['run_key']] = cuenta.get(evento['run_key'], 0) + 1
    return [(run, _fila_run(run, cuenta.get(run['run_key'], 0))) for run in proyeccion['runs']]


def actividad_runs(historia, *, now):
    """`api/actividad-runs`: una fila por run (más reciente primero) y los últimos eventos de todos los runs.
    `historia` es la salida `ok` de `agent-activity-store.history`, ya validada por el servidor."""
    filas = [fila for _, fila in _runs_proyectados(historia, now)]
    filas.sort(key=lambda fila: (-fila['ultima_senal_at'], fila['key16']))
    runs = {run['run_key']: run for run in historia['runs']}
    recientes = []
    for evento in sorted(historia['events'], key=lambda e: -e['revision'])[:ACTIVIDAD_MAX_RECIENTES]:
        edad = now - evento['observed_at']
        recientes.append({'key16': evento['run_key'][:16], 'runtime': evento['runtime'], 'role': evento['role'],
                          'scope': runs[evento['run_key']]['scope'] if evento['run_key'] in runs else None,
                          'tool': evento['tool'], 'tarea': evento['tarea'], 'resultado': evento['resultado'],
                          'observed_at': evento['observed_at'],
                          'edad_s': edad if edad >= 0 else None})
    return {'schema_version': 1, 'status': 'ok', 'reason': None, 'collection_complete': False,
            'recortado': historia['recortado'], 'descartados_por_tamano': historia['descartados_por_tamano'],
            'eventos': len(historia['events']), 'runs': filas, 'recientes': recientes}


def actividad_run(historia, key16, *, now):
    """`api/actividad-run-<key16>`: la línea de tiempo de UN run (los últimos 150 eventos, orden de recepción).
    `None` si ningún run, o más de uno, empieza por `key16` (nunca se adivina)."""
    if type(key16) is not str or not KEY16_RE.fullmatch(key16):
        return None
    candidatos = [(run, fila) for run, fila in _runs_proyectados(historia, now) if run['run_key'][:16] == key16]
    if len(candidatos) != 1:
        return None
    run, fila = candidatos[0]
    eventos = _actividad_proyeccion().project_events(historia['events'], now=now, run_key=run['run_key'])
    recortado = max(0, len(eventos) - ACTIVIDAD_MAX_EVENTOS_RUN)
    eventos = eventos[recortado:]
    return {'schema_version': 1, 'status': 'ok', 'reason': None, 'collection_complete': False, 'key16': key16,
            'run': fila, 'recortado': recortado, 'recortado_historial': historia['recortado'],
            'descartados_por_tamano': historia['descartados_por_tamano'],
            'eventos': [{'tool': e['tool'], 'resumen': e['resumen'], 'tarea': e['tarea'], 'duracion_ms': e['duracion_ms'],
                         'resultado': e['resultado'], 'observed_at': e['observed_at'], 'revision': e['revision']}
                        for e in eventos]}


# --- Proyección pública servida (T-29, antes en `serve_panel.py`) -----------------------------------------------
# El saneador único del panel (`_scrubbed`, `_scrub_memoria`, `_scrub_history`), los cuerpos acotados a 64 KiB, el
# progreso del ledger y la actividad: los usan el servidor del panel (`build_panel --serve`), la copia exportada y
# la consola (`console_service.py`). `RutasDatos` son las rutas de datos del panel servido (caché por firma y
# recálculo en segundo plano); el transporte HTTP y la revisión de plan quedan en `serve_panel.py`.
MAX_READ_BYTES = MAX_LEDGER_BYTES  # presupuesto de lectura de `progress_snapshot`: el mismo que la cartera
HEAD_BYTES = 16 * 1024             # H-18: cabecera (solo su `estado`) de un ledger que no cabe en el presupuesto
MAX_WALK = 1024                    # carpetas de iniciativa que recorre una petición de progreso (fix3)
CACHE_MAX_AGE = 60                 # una firma sin cambios se da por buena este tiempo (mantiene honesto `observed_at`)
MEMORIA_MAX_AGE = 10               # `api/memoria` lee corpus, candidatos, manifiestos y journal: caché corta
CARTERA_MAX_AGE = 60               # la firma cubre contenidos (tasks.md, retro.md): la frescura no depende de un tope corto
STATES = {'borrador', 'en-progreso', 'en-revision', 'completado', 'cancelado'}
# Misma forma que plan-review.py INITIATIVE (el dueño la valida otra vez antes de escribir).


def _memoria_no_disponible(motivo='reader_unavailable'):
    return {'version': 1, 'source': 'memoria_panel', 'status': 'unavailable', 'complete': False,
            'observed_at': _ahora(),
            'issues': [{'status': motivo}], 'total': 0, 'recortado': 0, 'conteos': {}, 'entradas': [],
            'bandeja': {'estados': {e: {'situacion': 'no_disponible', 'n': None, 'items': []}
                                    for e in ('pending', 'needs_changes', 'rejected')},
                        'aprobadas': {'n': None, 'items': []}},
            'backends': [], 'journal': {'status': 'unavailable', 'sesiones': []}}


def _unavailable_cartera():
    return {'version': 1, 'source': 'roadmap_cartera', 'status': 'unavailable', 'complete': False,
            'observed_at': _ahora(),
            'issues': [{'status': 'reader_unavailable'}], 'iniciativas': [],
            'totales': {'iniciativas': 0, 'por_estado': {}, 'tareas': None, 'fuera_de_tope': [],
                        'coste': {'real_eur': None, 'real_n': 0, 'est_eur': None, 'est_n': 0},
                        'procedencia': {'medidos': 0, 'estimados': 0, 'desconocidos': 0}},
            'atencion': ATENCION.del_roadmap([], leido=False)}


def _encoded(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False).encode('utf8')


def _unavailable_plan(ident):
    """`api/plan-<id16>` cuando el ledger no se puede proyectar: la misma forma que la respuesta normal, sin cifras."""
    return {'version': 1, 'source': 'ledger_plan', 'status': 'unavailable', 'complete': False,
            'observed_at': _ahora(), 'id': ident, 'slug': None,
            'issues': [{'status': 'reader_unavailable'}],
            'vocabulario': ['borrador', 'en-progreso', 'en-revision', 'completado', 'cancelado'],
            'omitidas': 0, 'resumen': None, 'tareas': None}


def _unavailable_tarea(ident, tarea_id):
    return {'version': 1, 'source': 'ledger_tarea', 'status': 'unavailable', 'complete': False,
            'observed_at': _ahora(), 'id': ident,
            'tarea_id': tarea_id, 'issues': [{'status': 'reader_unavailable'}],
            'omitidos': {'criterios': 0, 'gaps': 0}, 'tarea': None}


def _tarea_body(data, scrub):
    """Cuerpo de `api/plan-<id16>-<T-XX>`: saneado y, si pasa de 64 KiB, recortado con indicador (primero los gaps y
    luego los criterios, del final) y contado en `omitidos`: nunca se inventa lo que falta."""
    limpio = _scrubbed(data, scrub)
    body = _encoded(limpio)
    tarea = limpio.get('tarea')
    if len(body) > MAX_RESPONSE_BYTES and tarea:
        limpio['status'] = 'partial'; limpio['complete'] = False
        if {'status': 'output_budget'} not in limpio['issues']:
            limpio['issues'].append({'status': 'output_budget'})
        for campo, contador in (('gaps', 'gaps'), ('criterios', 'criterios')):
            while len(body) > MAX_RESPONSE_BYTES and tarea[campo]:
                tarea[campo].pop()
                limpio['omitidos'][contador] += 1
                body = _encoded(limpio)
    if len(body) > MAX_RESPONSE_BYTES:
        raise ValueError('response budget')
    return body


def _plan_body(data, scrub):
    """Cuerpo de `api/plan-<id16>`: saneado con el saneador unico y recortado (con indicador, nunca inventando datos)
    hasta que cabe en 64 KiB. El recorte quita tarjetas del final y lo dice en `omitidas`, `status` e `issues`."""
    limpio = _scrubbed(data, scrub)
    body = _encoded(limpio)
    if len(body) > MAX_RESPONSE_BYTES and limpio.get('tareas'):
        limpio['status'] = 'partial'; limpio['complete'] = False
        if {'status': 'output_budget'} not in limpio['issues']:
            limpio['issues'].append({'status': 'output_budget'})
        while len(body) > MAX_RESPONSE_BYTES and limpio['tareas']:
            media = max(1, len(body) // len(limpio['tareas']))
            quitar = min(len(limpio['tareas']), max(1, (len(body) - MAX_RESPONSE_BYTES) // media))
            del limpio['tareas'][-quitar:]
            limpio['omitidas'] += quitar
            body = _encoded(limpio)
    if len(body) > MAX_RESPONSE_BYTES:
        raise ValueError('response budget')
    return body


# `initiative` is deliberately NOT here: it is a regex-bounded slug (plan-review.py INITIATIVE) that the
# anonymizer cannot match anyway (a user joined by hyphens is not a whole word) and it identifies the plan.
# Allow-list of free-text fields that are only DISPLAYED and never travel back to the server.
# Everything else (ids, hashes, versions, runtime/state/disposition/caller_id vocabularies and, above all,
# the user's own comments and drafts: `draft_comments`, `decision.comments[].text`) is left verbatim:
# the user wrote them in this very session and they return in Save/Decide, so anonymizing them would
# corrupt what the panel delivers to the agent.
# `api/cartera` (panel_data.cartera): `slug`, `titulo`, `literal` (estado de spec no reconocido) y `est_texto`
# (coste estimado tal como lo escribe `evaluation.md`) son texto del repo que solo se muestra. Todo lo demas de
# esa respuesta (`id`, `categoria`, `ledger`, `motivo`, `codigo`, `fecha`, `status`, `issues`...) es vocabulario
# cerrado o numeros y queda intacto: un usuario llamado `ilegible` no puede romper los filtros de las paginas.
# `api/plan-<id16>` (panel_data.plan): ademas `fase_nombre` (nombre de la fase del ledger). El estado de la tarea
# va en `estado_tarea` (NO en `estado`, clave mostrada de la memoria): es vocabulario cerrado y queda intacto.
# `api/plan-<id16>-<T-XX>` (panel_data.tarea): ademas `descripcion`, `criterio`, `verificacion`, `ejecutada`, `salida`,
# `cabecera` (de la revision), `gap`, `correccion`, `notas` y, en las dos, `motivo_bloqueo` y `desbloquea`. `grado` (Critical/Important/Minor/otro), `num`, `intento`,
# `dependencias`, `enlace` (execution-history.md) y las fechas son vocabulario o forma y quedan intactos.
# `api/memoria` (panel_data.memoria): ademas `candidato` (nombre del fichero del candidato), `ui_url` (enlace declarado
# de un backend) y los textos del journal (`resumen`, `objetivo`, `punto_actual`, `siguientes_pasos`, `bloqueos`,
# `descartados`, `decisiones`, `pendientes`: citas, no instrucciones). `id`, `fecha`, `iniciativa`, `backend`, `situacion`,
# `ultima` y los numeros son vocabulario, identidad o forma y quedan intactos.
_DISPLAY_KEYS = frozenset(('titular', 'texto', 'evidencia', 'estado_detalle', 'ruta',
                           'tipo', 'estado', 'area', 'category', 'relation',
                           'curador', 'fecha_aprobacion', 'proposed_by',
                           'response_text', 'note', 'slug', 'titulo', 'literal', 'est_texto', 'fase_nombre',
                           'descripcion', 'criterio', 'verificacion', 'ejecutada', 'salida', 'cabecera', 'gap',
                           'correccion', 'candidato', 'ui_url', 'resumen', 'objetivo', 'punto_actual',
                           'siguientes_pasos', 'bloqueos', 'descartados', 'decisiones', 'pendientes',
                           'motivo_bloqueo', 'desbloquea', 'notas', 'tarea_titulo', 'motivo_atencion'))
_SECTION_KEYS = frozenset(('title', 'text'))
# Ceilings the browser validators enforce on each displayed field, as (code points, UTF-8 bytes or None):
# `panel-memory.js` (`string(...,160|1000|12000)`) and `panel-review.js` (`noteValid`: 1000/2048 for an
# agent answer, 500/1024 for a verification note). Anonymizing lengthens the text (`<usuario>` is longer than
# a short account name), so the cut happens HERE, after scrubbing, never before.
_CAPS = {'titular': (160, None), 'estado_detalle': (160, None), 'area': (160, None), 'tipo': (160, None),
         'estado': (160, None), 'category': (160, None), 'relation': (160, None),
         'curador': (160, None), 'fecha_aprobacion': (160, None), 'proposed_by': (160, None),
         'evidencia': (1000, None), 'ruta': (1000, None), 'texto': (12000, None),
         'response_text': (1000, 2048), 'note': (500, 1024),
         'slug': (80, None), 'titulo': (160, None), 'literal': (48, None), 'est_texto': (120, None),
         'fase_nombre': (160, None), 'descripcion': (1500, None), 'criterio': (400, None),
         'verificacion': (2000, None), 'ejecutada': (1000, None), 'salida': (1000, None), 'cabecera': (160, None),
         'gap': (400, None), 'correccion': (400, None), 'candidato': (160, None), 'ui_url': (200, None),
         'resumen': (240, None), 'objetivo': (240, None), 'punto_actual': (240, None), 'siguientes_pasos': (240, None),
         'bloqueos': (240, None), 'descartados': (240, None), 'decisiones': (240, None), 'pendientes': (240, None),
         'motivo_bloqueo': (300, None), 'desbloquea': (120, None), 'notas': (1500, None),
         'tarea_titulo': (160, None), 'motivo_atencion': (480, None)}
# Marcas del anonimizador y del redactor (`redact.REDACTADO`) que un recorte no puede partir.
_MARKS = re.compile(r'<(?:usuario|correo)>|\[secreto redactado\]')


def _clip(text, chars, nbytes=None):
    """Cut `text` to `chars` code points (and `nbytes` UTF-8 bytes) without splitting an anonymizer mark."""
    cut = min(len(text), chars)
    while nbytes is not None and len(text[:cut].encode('utf8')) > nbytes:
        cut -= 1
    if cut >= len(text):
        return text
    for mark in _MARKS.finditer(text):
        if mark.start() < cut < mark.end():
            cut = mark.start()
            break
    return text[:cut]


def _scrubbed(value, scrub, key=None, in_section=False):
    """Apply the panel's single scrubber (redact -> anonymize) to the displayed free text of a JSON
    answer coming from another owner (memory notes; review plan sections and agent answers), then cut it
    to the ceiling of the browser validator."""
    if scrub is None:                       # sin nada que ocultar, los topes se aplican igual
        return _scrubbed(value, str, key, in_section)
    if isinstance(value, str):
        if key in _DISPLAY_KEYS or (in_section and key in _SECTION_KEYS):
            value = scrub(value)
            if key in _CAPS:
                value = _clip(value, *_CAPS[key])
        return value
    if isinstance(value, list):
        return [_scrubbed(item, scrub, key, in_section) for item in value]
    if isinstance(value, dict):
        return {k: _scrubbed(item, scrub, k, in_section or key == 'sections') for k, item in value.items()}
    return value


# Ids de vocabulario cerrado de la memoria (`ADR-011`, `GOT-005`, `LES-012-implementer-x`): salen intactos. Lo demas que
# viaja como identidad (`iniciativa`, el id de un sucesor ausente, un id con forma libre) es texto del repo y pasa por el
# MISMO saneador que el resto del panel. Si anonimizar altera un id de la tabla, se usa el mismo valor en todas partes.
_ID_CERRADO = re.compile(r'(?:ADR|GOT|LES)-\d{3,6}(?:-[A-Za-z0-9._-]{1,200})?', re.ASCII)


def _identidad_saneada(valor, scrub, tope):
    if not isinstance(valor, str) or not valor or _ID_CERRADO.fullmatch(valor):
        return valor
    return _clip(scrub(valor), tope) or '(sin id)'


def _scrub_memoria(datos, scrub):
    """Saneado unico de `api/memoria` y de la copia exportada: `_scrubbed` para el texto mostrado y, ademas, lo que viaja
    como identidad (`id`, `iniciativa`, `sustituida_por`/`sustituye_a`, el id de un sucesor ausente, las claves de
    `conteos`/`relaciones`) por el mismo `scrub`, y los topes que el validador de la pagina impone DESPUES de anonimizar
    (que alarga el texto). Un enlace de interfaz que anonimizar altere o que ya no valide se descarta (`None`)."""
    if scrub is None or not isinstance(datos, dict):
        return _scrubbed(datos, scrub)

    def ident(valor):
        return _identidad_saneada(valor, scrub, 256)

    def idents(lista):
        return [ident(v) for v in lista] if isinstance(lista, list) else lista

    def iniciativa(valor):
        return _clip(scrub(valor), 80) if isinstance(valor, str) and valor else valor
    vistos, filas = set(), []
    for fila in datos.get('entradas') or []:
        if not isinstance(fila, dict):
            continue
        fila['id'] = ident(fila.get('id'))
        if fila['id'] in vistos:      # dos ids distintos que saneados coinciden: una sola fila, dicho
            datos['complete'], datos['status'] = False, ('partial' if datos.get('status') == 'ok' else datos.get('status'))
            if {'status': 'identidad_duplicada'} not in datos.get('issues', []) and len(datos.get('issues', [])) < 16:
                datos.setdefault('issues', []).append({'status': 'identidad_duplicada'})
            continue
        vistos.add(fila['id'])
        fila['iniciativa'] = iniciativa(fila.get('iniciativa'))
        fila['sustituida_por'] = idents(fila.get('sustituida_por'))
        fila['sustituye_a'] = idents(fila.get('sustituye_a'))
        filas.append(fila)
    if 'entradas' in datos:
        datos['entradas'] = filas
    if isinstance(datos.get('relaciones'), dict):
        nuevas = {}
        for clave, rel in datos['relaciones'].items():
            if isinstance(rel, dict):
                rel['sucesion'] = [dict(r, id=ident(r.get('id'))) if isinstance(r, dict) else r for r in rel.get('sucesion') or []]
                for grupo in ('por_iniciativa', 'por_area', 'enlaces'):
                    rel[grupo] = idents(rel.get(grupo))
            nuevas.setdefault(ident(clave), rel)
        datos['relaciones'] = nuevas
    if isinstance(datos.get('conteos'), dict):
        cuentas = {}
        for tipo, por_estado in datos['conteos'].items():
            if isinstance(por_estado, dict):
                destino = cuentas.setdefault(_clip(scrub(str(tipo)), 160), {})
                for estado, n in por_estado.items():
                    clave = _clip(scrub(str(estado)), 160)
                    destino[clave] = destino.get(clave, 0) + n
        datos['conteos'] = cuentas
    bandeja = datos.get('bandeja')
    if isinstance(bandeja, dict) and isinstance(bandeja.get('aprobadas'), dict):
        for item in bandeja['aprobadas'].get('items') or []:
            if isinstance(item, dict):
                item['id'] = ident(item.get('id'))
    for fila in datos.get('backends') or []:
        if isinstance(fila, dict) and isinstance(fila.get('ui_url'), str) and scrub(fila['ui_url']) != fila['ui_url']:
            fila['ui_url'] = None         # el saneador la altera (usuario, ruta, correo): no se ofrece un enlace modificado
    journal = datos.get('journal')
    for sesion in (journal.get('sesiones') if isinstance(journal, dict) else None) or []:
        if isinstance(sesion, dict):
            sesion['iniciativa'] = iniciativa(sesion.get('iniciativa'))
            if sesion.get('session_id') and scrub(sesion['session_id']) != sesion['session_id']:
                sesion['session_id'] = None
    datos = _scrubbed(datos, scrub)
    # Topes de la pagina tras anonimizar: `category` y el `tipo` de un backend (40), la `iniciativa` ya se acoto a 80.
    for estado in ((bandeja or {}).get('estados') or {}).values() if isinstance(bandeja, dict) else ():
        for item in estado.get('items') or []:
            if isinstance(item, dict) and isinstance(item.get('category'), str):
                item['category'] = _clip(item['category'], 40)
    for fila in datos.get('backends') or []:
        if isinstance(fila, dict) and isinstance(fila.get('tipo'), str):
            fila['tipo'] = _clip(fila['tipo'], 40)
    return datos


def _progress_firma(project):
    """Cheap signature of what `progress_snapshot` reads (H-32, T-15): the roadmap listing and, per initiative
    folder (newest first, up to `MAX_WALK`), the `lstat` of its `tasks.md` and of the spec and evaluation that
    also decide its situation. Links are not followed. `None` when the roadmap cannot be listed: then nothing is
    trusted from the cache."""
    roadmap = os.path.join(str(project), 'docs', 'roadmap')
    try:
        reader = _load_shared('local-read.py')
        redirected = reader._redirected
        listing, names = _carpetas_roadmap(project, reader)
    except (OSError, ValueError, ImportError, AttributeError, SyntaxError):
        return None
    if listing['status'] not in ('ok', 'incomplete'):
        return None
    firma = [len(names)]
    for name in names[:MAX_WALK]:
        folder = os.path.join(roadmap, name)
        try:
            info = os.lstat(folder)
            if redirected(info) or not stat.S_ISDIR(info.st_mode):
                firma.append((name, 'redirected'))   # a linked folder is not looked into (CWE-59)
                continue
        except OSError:
            firma.append((name, None))
            continue
        for artifact in ('tasks.md', 'spec.md', 'evaluation.md'):
            try:
                info = os.lstat(os.path.join(folder, artifact))
                firma.append((name, artifact, info.st_mtime_ns, info.st_size, info.st_ino))
            except OSError:
                firma.append((name, artifact, None))
    return tuple(firma)


def progress_snapshot(project, scrub=None):
    """Bounded public ledger projection, independent of network and live-agent state.

    `scrub` (redact -> anonymize, the same one the builder applies to the inventory) replaces the bare
    redactor, so served titles lose paths, user and e-mails like the exported pages do."""
    result = {'version': 1, 'source': 'canonical_ledger',
              'observed_at': _ahora(),
              'status': 'ok', 'complete': True, 'initiatives': [], 'issues': []}

    def issue(status):
        result['complete'] = False
        if len(result['issues']) < 16 and {'status': status} not in result['issues']:
            result['issues'].append({'status': status})

    try:
        reader = _load_shared('local-read.py')
        progress = _load_shared('progress-report.py')
        redactor = _load_shared('redact.py')
        dashboard = _dashboard()
    except (OSError, ValueError, ImportError, AttributeError, SyntaxError):
        issue('reader_unavailable'); result['status'] = 'unavailable'
        return result

    def clean(value, limit=160):
        value = (scrub or redactor.redactar)(str(value))
        value = re.sub(r'[\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]', '', value)
        if len(value) > limit:
            issue('text_budget')
        return value[:limit]

    listing, names = _carpetas_roadmap(project, reader)     # the same folders as the portfolio, whatever their name
    if listing['status'] not in ('ok', 'incomplete'):
        issue(listing['status']); result['status'] = 'not_found' if listing['status'] == 'not_found' else 'unavailable'
        return result
    if not listing['complete']:
        issue('incomplete_scan')
    remaining = MAX_READ_BYTES
    head_remaining = MAX_SCAN * HEAD_BYTES
    # H-17/H-18: from the newest to the oldest folder (they start with their date), so every
    # budget cuts the OLDEST ledgers. A ledger that does not fit in the remaining budget (or
    # exceeds MAX_FILE_BYTES) keeps its row and declared state but carries NO figures
    # (`fuente: sin_lectura`): its summary table counts cancelled tasks and may be stale.
    # fix3: walk at most MAX_WALK folders, newest first (stopping at MAX_INITIATIVES rows), so newer
    # folders without a ledger cannot hide the older ledgers.
    if len(names) > MAX_WALK:
        issue('scan_budget')
    for folder in names[:MAX_WALK]:
        directory = reader.list_names(project, 'docs/roadmap/' + folder, max_entries=1)
        if directory['status'] not in ('ok', 'incomplete'):
            issue(directory['status']); continue
        relative = 'docs/roadmap/' + folder + '/tasks.md'
        full = remaining > HEAD_BYTES
        limit = min(MAX_FILE_BYTES, remaining) if full else HEAD_BYTES
        if not full and head_remaining < limit:
            issue('scan_budget'); break
        read = reader.read_text(project, relative, max_bytes=limit, prefix=True)
        if full:
            remaining -= read['bytes']
        else:
            head_remaining -= read['bytes']
        if read['status'] == 'not_found':
            continue
        if read['status'] != 'ok':
            issue(read['status']); continue
        truncated = read.get('truncated', False)
        try:
            if truncated:
                summary, parsed = _sin_lectura(relative, read['text'], progress, dashboard), {'tareas': []}
            else:
                parsed = progress.parse_ledger(read['text'])
                summary = progress.resumir(relative, text=read['text'], parsed=parsed)
                summary['situacion'] = _situacion(project, folder, read['text'], dashboard)
        except (ValueError, TypeError, KeyError, OverflowError, RecursionError):
            issue('malformed'); continue
        if truncated and limit < MAX_FILE_BYTES:
            issue('scan_budget')           # the budget ran out: not the per-ledger cap
        if len(result['initiatives']) == MAX_INITIATIVES:
            issue('row_budget'); break
        state = summary['estado'] if summary['estado'] in STATES else 'unknown'
        if state == 'unknown':
            issue('unknown_state')
        if any(task.get('estado') not in STATES for task in parsed['tareas']):
            issue('unknown_task_state')
        active = summary['en_progreso']
        if len(active) > 8:
            issue('task_budget')
        phase = summary['fase']
        row = {'id': _id16(folder),
               'title': clean(summary['slug']), 'estado': state,
               'total': summary['total'], 'completadas': summary['completadas'], 'pct': summary['pct'],
               'fase': {'indice': phase['indice'], 'total': phase['total'], 'nombre': clean(phase['nombre'])} if phase else None,
               'en_progreso': [{'id': clean(task['id'], 20), 'titulo': clean(task['titulo'])} for task in active[:8]],
               'source_sha256': hashlib.sha256(read['text'].encode('utf8')).hexdigest(),
               'situacion': summary['situacion'], 'fuente': 'sin_lectura' if truncated else 'ledger'}
        result['initiatives'].append(row)
    if not result['complete']:
        result['status'] = 'partial'
    # Retain only a bounded prefix and mark it; counts belong to individual ledgers.
    while len(_encoded(result)) > MAX_RESPONSE_BYTES and result['initiatives']:
        result['initiatives'].pop(); issue('output_budget'); result['status'] = 'partial'
    return result


def _sin_lectura(relative, text, progress, dashboard):
    """Row of a ledger whose tasks were not read whole (H-18): its declared state and no figure at all. What its
    "Resumen de progreso" table says is not used: people count cancelled tasks there and it can lag behind."""
    declared = dashboard.parse_frontmatter(text).get('estado')
    return {'slug': progress.slug_de(relative, {}), 'estado': progress.norm_estado(declared) if declared else 'unknown',
            'total': None, 'completadas': None, 'pct': None, 'fase': None, 'en_progreso': [], 'situacion': None}


ACTIVITY_REASONS = frozenset(('disabled', 'invalid_config', 'state_missing',
    'unowned_state', 'invalid_state', 'unsafe_state', 'state_busy',
    'deadline_exceeded', 'state_budget', 'durability_degraded', 'invalid_input',
    'input_budget', 'project_mismatch', 'unsupported_event', 'invalid_identity',
    'role_map_unavailable', 'quota_exceeded', 'revision_exhausted', 'invalid_clock'))


def _unavailable_activity(reason='reader_unavailable', status='unavailable'):
    return {'schema_version': 1, 'status': status, 'reason': reason,
        'complete': False, 'collection_complete': False, 'observations': []}


def activity_snapshot(project):
    """Read the opt-in owner's snapshot, without interpreting absence as coverage."""
    try:
        snapshot = _load_shared('agent-activity-store.py').snapshot(project)
        if (type(snapshot) is not dict or set(snapshot) !=
                {'status', 'reason', 'records', 'collection_complete'}
                or snapshot['collection_complete'] is not False):
            return _unavailable_activity('invalid_snapshot', 'invalid_snapshot')
        if snapshot['status'] == 'unavailable':
            reason = snapshot['reason']
            if type(reason) is not str or reason not in ACTIVITY_REASONS or snapshot['records'] != []:
                return _unavailable_activity('invalid_snapshot', 'invalid_snapshot')
            return _unavailable_activity(reason)
        if snapshot['status'] != 'ok' or snapshot['reason'] is not None:
            return _unavailable_activity('invalid_snapshot', 'invalid_snapshot')
        result = _load_shared('agent-activity.py').project_activity(snapshot['records'], now=time.time())
        return {**result, 'reason': None if result['status'] == 'ok' else 'invalid_snapshot',
            'collection_complete': False}
    except Exception:
        return _unavailable_activity()


# --- Agentes en vivo (panel-redesign T-48): api/actividad-runs y api/actividad-run-<key16> -------------------------
# Reads `agent-activity-store.history` (no lock, no initialization, no repair); the projection lives in
# `panel_data.actividad_runs`/`actividad_run`. `api/activity` (the live snapshot) does not change.
_HISTORY_KEYS = frozenset(('status', 'reason', 'runs', 'ventanas', 'events', 'recortado', 'descartados_por_tamano',
                           'collection_complete'))
_HISTORY_EVENT_KEYS = frozenset(('schema_version', 'runtime', 'run_key', 'role', 'tool', 'resumen', 'tarea',
                                 'duracion_ms', 'resultado', 'observed_at', 'revision'))
_HEX64 = re.compile(r'[a-f0-9]{64}', re.ASCII)
_HISTORY_TEXT_CAPS = {'tool': 64, 'ultima_herramienta': 64, 'resumen': 160, 'tarea': 200}


def _count(value):
    return type(value) is int and 0 <= value <= 2**53 - 1


def _unavailable_history(reason, key16=None):
    body = {'schema_version': 1, 'status': 'unavailable', 'reason': reason, 'collection_complete': False,
            'recortado': 0, 'descartados_por_tamano': 0, 'eventos': 0, 'runs': [], 'recientes': []}
    if key16 is not None:
        body = {'schema_version': 1, 'status': 'unavailable', 'reason': reason, 'collection_complete': False,
                'key16': key16, 'run': None, 'recortado': 0, 'recortado_historial': 0, 'descartados_por_tamano': 0,
                'eventos': []}
    if reason in ('disabled', 'invalid_config'):
        body['activar'] = ACTIVIDAD_ACTIVAR
    return body


def _valid_history_event(row, roles):
    """`roles` is loaded once per request by the caller (T-48 fix1, D1): never one module load per event."""
    return (type(row) is dict and set(row) == _HISTORY_EVENT_KEYS and row['runtime'] in ('claude', 'codex', 'opencode')
            and type(row['run_key']) is str and _HEX64.fullmatch(row['run_key']) is not None
            and (row['role'] is None or row['role'] in roles)
            and type(row['tool']) is str and len(row['tool']) <= 64 and type(row['resumen']) is str and len(row['resumen']) <= 160
            and (row['tarea'] is None or (type(row['tarea']) is str and len(row['tarea']) <= 200))
            and (row['duracion_ms'] is None or _count(row['duracion_ms'])) and row['resultado'] in (None, 'ok', 'error')
            and type(row['observed_at']) in (int, float) and math.isfinite(row['observed_at'])
            and _count(row['revision']))


def activity_history(project):
    """(history, None) when the owner's read is `ok` and well formed; (None, reason) otherwise. A reason outside the
    closed set, an extra key or a malformed row is `invalid_history`: nothing partial is ever projected."""
    try:
        value = _load_shared('agent-activity-store.py').history(project)
    except Exception:
        return None, 'reader_unavailable'
    if type(value) is not dict or set(value) != _HISTORY_KEYS or value['collection_complete'] is not False:
        return None, 'invalid_history'
    if value['status'] == 'unavailable':
        empty = value['runs'] == [] and value['events'] == []
        return None, value['reason'] if type(value['reason']) is str and value['reason'] in ACTIVITY_REASONS and empty \
            else 'invalid_history'
    if (value['status'] != 'ok' or value['reason'] is not None or type(value['runs']) is not list
            or type(value['events']) is not list or len(value['events']) > 500 or len(value['runs']) > 64
            or not _count(value['recortado']) or not _count(value['descartados_por_tamano'])):
        return None, 'invalid_history'
    try:
        roles = _load_shared('agent-activity.py').ROLES
    except Exception:
        return None, 'reader_unavailable'
    if not all(_valid_history_event(row, roles) for row in value['events']):
        return None, 'invalid_history'
    return value, None


def _scrub_history(body, scrub):
    """The panel's single scrubber on every displayed text, then the browser validator's ceilings."""
    def clean(row):
        for key, cap in _HISTORY_TEXT_CAPS.items():
            if type(row.get(key)) is str:
                row[key] = _clip(scrub(row[key]) if scrub is not None else row[key], cap)
        return row
    for name in ('runs', 'recientes', 'eventos'):
        if type(body.get(name)) is list:  # `eventos` is a count in api/actividad-runs and a list in a timeline
            for row in body[name]:
                clean(row)
    if type(body.get('run')) is dict:
        clean(body['run'])
    return body


def _history_body(body, trim):
    """Encode within MAX_RESPONSE_BYTES, dropping the oldest timeline events (counted in `recortado`)."""
    encoded = _encoded(body)
    while len(encoded) > MAX_RESPONSE_BYTES and trim(body):
        encoded = _encoded(body)
    if len(encoded) > MAX_RESPONSE_BYTES:
        return _encoded(_unavailable_history('response_budget', body.get('key16')))
    return encoded


def _trim_runs(body):
    if body['recientes']:
        body['recientes'].pop()
    elif body['runs']:
        body['runs'].pop()
    else:
        return False
    return True


def _trim_timeline(body):
    if not body['eventos']:
        return False
    body['eventos'].pop(0)
    body['recortado'] += 1
    return True


def _load_memory():
    return _load_shared('knowledge-view.py')


def _unavailable_memory(operation):
    return {'version': 1, 'source': 'canonical_knowledge',
            'observed_at': _ahora(),
            'operation': operation if operation in ('search', 'show', 'related') else '',
            'status': 'unavailable', 'complete': False,
            'issues': ['reader_unavailable'], 'entries': [], 'selected': None,
            'related': None, 'budget': {'files': 0, 'bytes': 0, 'entries': 0}}


def plan_page_path(project, ident, names=('tasks.md', 'improvement-plan.md')):
    """Roadmap folder of the plan `ident` (id16) when it resolves NOW to a folder with `tasks.md` or
    `improvement-plan.md` (the same rule as `tiene_pagina`), else `None`. Only ids listed by the bounded reader
    resolve: never a path."""
    if not isinstance(ident, str) or not re.fullmatch(r'[a-f0-9]{16}', ident):
        return None
    try:
        reader = _load_shared('local-read.py')
        folder = _carpeta(project, ident, reader)
        if folder is None:
            return None
        found = any(reader.read_bytes(project, f'docs/roadmap/{folder}/{name}', max_bytes=1)['status'] in ('ok', 'too_large')
                    for name in names)
    except Exception:  # noqa: BLE001 - a missing helper is a 404, never a page with a guessed plan
        return None
    return folder if found else None


class RutasDatos:
    """Rutas de datos de `serve_panel.PanelServer` (api/progress, api/cartera, api/plan-*, api/memoria, actividad).
    El servidor aporta `project`, `scrub`, sus cachés y cerrojos (`create_server`) y `_datos()`, el módulo de
    proyección que leen las rutas (este mismo, cargado por el servidor)."""

    def snapshot(self):
        """`api/progress` (H-32, T-15). Every 2 s of polling the ledgers' signature is checked (one `lstat`
        of `tasks.md`, `spec.md` and `evaluation.md` per folder); unchanged, the same version is served (for up to `CACHE_MAX_AGE`, which keeps
        `observed_at` honest). A change is recomputed on ONE background thread while the previous version
        keeps being served, like the portfolio: a slow projection never holds this or another request. Only
        the very first version is computed in the request. `tiene_pagina` is applied when serving: the plan
        inventory can grow after the projection."""
        now = time.monotonic()
        with self._snapshot_lock:
            if self._snapshot is None or now - self._snapshot_at >= 2:
                firma = _progress_firma(self.project)
                self._snapshot_at = now
                if self._snapshot is None:
                    self._snapshot, self._snapshot_firma, self._snapshot_built = self._progress(), firma, now
                elif firma is None or firma != self._snapshot_firma or now - self._snapshot_built >= CACHE_MAX_AGE:
                    if self._snapshot_hilo is None or not self._snapshot_hilo.is_alive():
                        self._snapshot_hilo = threading.Thread(target=self._recalcular_progreso, args=(firma,), daemon=True)
                        self._snapshot_hilo.start()
            datos = self._snapshot
        datos = dict(datos, initiatives=[dict(fila, tiene_pagina=fila.get('id') in self.plan_ids)
                                         for fila in datos['initiatives']])
        return _encoded(datos)

    def _progress(self):
        try:
            return progress_snapshot(self.project, scrub=self.scrub)
        except (OSError, ValueError, TypeError, KeyError, RecursionError):
            return {'version': 1, 'source': 'canonical_ledger',
                    'observed_at': _ahora(),
                    'status': 'unavailable', 'complete': False, 'initiatives': [],
                    'issues': [{'status': 'read_failed'}]}

    def _recalcular_progreso(self, firma):
        datos = self._progress()
        with self._snapshot_lock:
            self._snapshot, self._snapshot_firma, self._snapshot_built = datos, firma, time.monotonic()

    def cartera(self):
        """Roadmap portfolio for Inicio and Iniciativas. No HTTP request computes it: the first one is computed at
        startup (`create_server`) and a changed signature is recomputed on ONE background thread while the last complete
        version (with its own `observed_at`) keeps being served. Without any version yet, the answer is `calculando`.
        panel_data owns the projection and the single scrubber cleans the displayed text after it."""
        now = time.monotonic()
        with self._cartera_lock:
            if self._cartera is not None and now - self._cartera_at < 2:
                return self._cartera
            try:
                firma = self._datos().cartera_firma(self.project)   # cheap (mtime, size, bounded contents)
            except Exception:
                firma = None
            if (self._cartera is not None and firma is not None and firma == self._cartera_firma
                    and now - self._cartera_built < CARTERA_MAX_AGE):
                self._cartera_at = now
                return self._cartera
            if self._cartera_hilo is None or not self._cartera_hilo.is_alive():   # a single calculation at a time
                self._cartera_hilo = threading.Thread(target=self._recalcular_cartera, args=(firma,), daemon=True)
                self._cartera_hilo.start()
            if self._cartera is None:
                return _encoded({**_unavailable_cartera(), 'issues': [{'status': 'calculando'}]})
            if now - self._cartera_built > CARTERA_MAX_AGE and (firma is None or firma != self._cartera_firma):
                # Older than a minute and the roadmap is not known to be the same: it no longer counts as the last reading.
                return _encoded(cartera_caducada(json.loads(self._cartera), fallo=False))
            return self._cartera

    def _recalcular_cartera(self, firma):
        """Background thread: on failure the last good version stays and says so (`recalculo_fallido`), never why."""
        try:
            body = _encoded(publicar_cartera(self._datos().cartera(self.project), self.scrub)[0])
        except Exception:
            body, firma = None, None
        built = time.monotonic()   # taken when the calculation ENDS: the client polls 10 s after receiving the response
        with self._cartera_lock:
            if body is None:
                try:
                    previa = json.loads(self._cartera) if self._cartera is not None and self._cartera_firma is not None else None
                except ValueError:
                    previa = None
                if previa is not None and previa.get('status') != 'unavailable':
                    self._cartera, self._cartera_at = _encoded(cartera_caducada(previa)), built   # same `observed_at`, same signature: retried later
                    return
                body = _encoded(_unavailable_cartera())
            self._cartera, self._cartera_at, self._cartera_built, self._cartera_firma = body, built, built, firma

    def plan(self, ident):
        """`api/plan-<id16>`: kanban de una iniciativa DEL INVENTARIO de planes (no de cualquier id); `None` -> 404.
        `panel_data` proyecta con `ledger-view.py`, el saneador unico limpia el texto mostrado y una cache corta
        evita releer el ledger en cada pestana."""
        if ident not in self.plan_ids:
            return None
        now = time.monotonic()
        firma = self._ledger_firma(ident)
        hit = self._plans.get(ident)
        if hit is not None and firma is not None and hit[2] == firma and now - hit[0] < CACHE_MAX_AGE:
            return hit[1]
        try:
            data = self._datos().plan(self.project, ident)
            body = _plan_body(data, self.scrub) if data is not None else _encoded(_unavailable_plan(ident))
        except Exception:
            body = _encoded(_unavailable_plan(ident))
        if len(self._plans) >= MAX_INITIATIVES:
            self._plans.clear()
        self._plans[ident] = (now, body, firma)
        return body

    def _ledger_firma(self, ident):
        """Signature of the initiative `tasks.md` (any edit of the ledger changes it); `None` = do not cache."""
        try:
            return self._datos().firma_ledger(self.project, ident)
        except Exception:
            self.firma_fallos += 1   # a diagnostic count (no text of the failure): the cache is off for this request
            return None

    def tarea(self, ident, tarea_id):
        """`api/plan-<id16>-<T-XX>`: detalle de una tarea de una iniciativa DEL INVENTARIO de planes; `None` -> 404
        (id fuera del inventario o tarea que el ledger no tiene)."""
        if ident not in self.plan_ids:
            return None
        now = time.monotonic()
        clave = (ident, tarea_id)
        firma = self._ledger_firma(ident)
        hit = self._plans.get(clave)
        if hit is not None and firma is not None and hit[2] == firma and now - hit[0] < CACHE_MAX_AGE:
            return hit[1]
        try:
            data = self._datos().tarea(self.project, ident, tarea_id)
            if data is None:
                return None
            body = _tarea_body(data, self.scrub)
        except Exception:
            body = _encoded(_unavailable_tarea(ident, tarea_id))
        if len(self._plans) >= MAX_INITIATIVES * 4:
            self._plans.clear()
        self._plans[clave] = (now, body, firma)
        return body

    def activity(self):
        try:
            body = _encoded(activity_snapshot(self.project))
            if len(body) > MAX_RESPONSE_BYTES:
                return _encoded(_unavailable_activity('response_budget'))
            return body
        except Exception:
            return _encoded(_unavailable_activity())

    def actividad_runs(self):
        """`api/actividad-runs` (T-48): runs and recent events of the history; disabled capture says how to enable it."""
        try:
            history, reason = activity_history(self.project)
            if history is None:
                return _encoded(_unavailable_history(reason))
            body = _scrub_history(self._datos().actividad_runs(history, now=time.time()), self.scrub)
            return _history_body(body, _trim_runs)
        except Exception:
            return _encoded(_unavailable_history('reader_unavailable'))

    def actividad_run(self, key16):
        """`api/actividad-run-<key16>` (T-48): one run's timeline; `None` (404) for an unknown or ambiguous key."""
        try:
            history, reason = activity_history(self.project)
            if history is None:
                return _encoded(_unavailable_history(reason, key16))
            body = self._datos().actividad_run(history, key16, now=time.time())
            if body is None:
                return None
            return _history_body(_scrub_history(body, self.scrub), _trim_timeline)
        except Exception:
            return _encoded(_unavailable_history('reader_unavailable', key16))

    def memoria_panel(self):
        """`api/memoria` (GET, <= 64 KiB): la proyeccion de Memoria. `panel_data` la calcula leyendo solo ficheros
        locales (corpus acotado, candidatos, manifiestos de backend, journal); el saneador unico limpia el texto mostrado
        y DESPUES se recorta a 64 KiB (anonimizar alarga el texto). Distinta de `api/memory`, que no cambia."""
        now = time.monotonic()
        with self._memoria_lock:
            if self._memoria is not None and now - self._memoria_at < MEMORIA_MAX_AGE:
                return self._memoria
            if self._memoria_hilo is None or not self._memoria_hilo.is_alive():   # a single calculation at a time
                self._memoria_hilo = threading.Thread(target=self._recalcular_memoria, daemon=True)
                self._memoria_hilo.start()
            if self._memoria is None:
                return _encoded(_memoria_no_disponible('calculando'))
            return self._memoria

    def _recalcular_memoria(self):
        """Background thread (same pattern as `_recalcular_cartera`): on failure the last good version stays and says so
        (`recalculo_fallido`), never why."""
        try:
            datos = _scrub_memoria(self._datos().memoria(self.project), self.scrub)
            datos = ajustar_memoria(datos, MAX_RESPONSE_BYTES)
            body = _encoded(datos)
            if len(body) > MAX_RESPONSE_BYTES:
                body = _encoded(_memoria_no_disponible('response_budget'))
        except Exception:
            body = None
        built = time.monotonic()
        with self._memoria_lock:
            if body is None:
                try:
                    previa = json.loads(self._memoria) if self._memoria is not None else None
                except ValueError:
                    previa = None
                if previa is not None and previa.get('status') != 'unavailable':
                    if {'status': 'recalculo_fallido'} not in previa['issues']:
                        previa['issues'] = (previa['issues'] + [{'status': 'recalculo_fallido'}])[:16]
                    self._memoria, self._memoria_at = _encoded(previa), built
                    return
                body = _encoded(_memoria_no_disponible())
            self._memoria, self._memoria_at = body, built

    def memory(self, payload):
        try:
            helper = _load_memory()
            if not helper.valid_request(**payload):
                return 400, b'Panel request unavailable.'
            options = {'include_detail': False} if payload.get('operation') == 'show' else {}
            body = _encoded(_scrubbed(helper.query(self.project, **payload, **options), self.scrub))
            if len(body) > MAX_RESPONSE_BYTES:
                raise ValueError('response budget')
            return 200, body
        except Exception:
            return 200, _encoded(_unavailable_memory(payload.get('operation', 'search')))
