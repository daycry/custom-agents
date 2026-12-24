"""panel-para-decidir T-03: la portada es una lista única y ordenada de lo que espera algo de la persona.

Un roadmap sintético con los cinco casos pasa por la proyección real, el servicio real de la consola (con sesiones de
mentira) y el JS real de las dos portadas en Node: las dos enseñan las mismas filas porque las reglas son las mismas.
Ejecutar: python -m pytest -q tests/test_panel_portada_dice_que_necesita_tu_atencion.py
"""
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from test_panel_cuenta_solo_el_trabajo_pendiente import DATOS, GRANDE, PLAN, _consola, _rondas
from test_panel_inicio_ui import _correr as _correr_en_inicio, _exportado
from test_panel_iniciativas_ui import _correr as _correr_iniciativas, _exportado as _exportado_iniciativas
from test_panel_plan_ui import BUNDLE, _correr as _correr_plan, _datos_pagina, _exportado_con, id16

ROOT = Path(__file__).resolve().parents[1]
CORREO, SECRETO, HTML = 'persona@example.org', 'password=Sup3rSecreta99', '<img src=x onerror=alert(1)>'
BLOQUEADA = '- **Bloqueada**: {} · falta la clave de pruebas · el equipo de sistemas\n'


def _modulo(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ROOT / ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


BUILD = _modulo('portada_build', 'skills/plugin-panel/scripts/build_panel.py')
SERVICIO = _modulo('portada_servicio', 'skills/plugin-panel/scripts/console_service.py')
ESPACIOS = _modulo('portada_espacios', 'skills/plugin-panel/scripts/console_workspaces.py')


def ledger(estado, *tareas, horas=None, extra=''):
    """Cada tarea: (estado, líneas de campos extra)."""
    total = ('| Fase | Completadas | Total | Progreso | H. IA ejec. (real/est) |\n|---|---|---|---|---|\n'
             f'| **TOTAL** | **0** | **1** | **0%** | **{horas}** |\n\n') if horas else ''
    cuerpo = ''.join(f'### T-{i:02d} — Tarea {i}\n\n- **Estado**: {e}\n{campos}\n' for i, (e, campos) in enumerate(tareas, 1))
    return f'---\nestado: {estado}\n---\n\n# Ledger\n\n{total}## Fase 1 — Única\n\n{cuerpo}{extra}'


def spec(estado, titulo):
    return f'---\nestado: {estado}\n---\n\n# {titulo}\n'


def evaluacion(estado):
    return f'---\nestado: {estado}\n---\n\n| **Estado** | {estado} |\n'


TRES_RONDAS = _rondas(*(((n, 'T-01', 'gaps'), {}) for n in (1, 2, 3)))
DOS_RONDAS = _rondas(*(((n, 'T-01', 'gaps'), {}) for n in (1, 2)))
CINCO = {
    '2026-06-01-bloqueo': {'spec.md': spec('aprobada', 'Portal de solicitudes'), 'improvement-plan.md': PLAN,
                           'tasks.md': ledger('en-progreso', ('en-progreso', BLOQUEADA.format('2026-06-09')))},
    '2026-06-02-atascada': {'spec.md': spec('aprobada', 'Buscador'), 'improvement-plan.md': PLAN,
                            'tasks.md': ledger('en-progreso', ('en-revision', ''), extra=TRES_RONDAS)},
    '2026-06-03-desviada': {'spec.md': spec('aprobada', 'Pagos'), 'improvement-plan.md': PLAN,
                            'tasks.md': ledger('en-progreso', ('en-progreso', ''), horas='16 / 10h')},
    '2026-06-04-por-decidir': {'spec.md': spec('aprobada', 'Avisos'), 'evaluation.md': evaluacion('en-revision')},
}
# Los mismos hechos en iniciativas que ya no esperan nada, y cifras que no dicen que haya un desvío.
CALLADAS = {
    '2026-06-10-cerrada': {'spec.md': spec('implementada', 'Cerrada'), 'tasks.md': ledger(
        'completado', ('completado', BLOQUEADA.format('2026-06-01')), horas='90 / 10h', extra=TRES_RONDAS)},
    '2026-06-11-cancelada': {'spec.md': spec('obsoleta', 'Cancelada'), 'evaluation.md': evaluacion('en-revision'),
                             'tasks.md': ledger('en-progreso', ('en-progreso', BLOQUEADA.format('2026-06-01')),
                                                horas='90 / 10h', extra=TRES_RONDAS)},
    '2026-06-12-sin-medir': {'tasks.md': ledger('en-progreso', ('en-progreso', ''), horas='— / 10h')},
    '2026-06-13-sin-estimar': {'tasks.md': ledger('en-progreso', ('en-progreso', ''), horas='90 / —')},
    '2026-06-14-justo-la-mitad': {'tasks.md': ledger('en-progreso', ('en-progreso', ''), horas='0.45 / 0.3h')},
    '2026-06-15-dos-rondas': {'tasks.md': ledger('en-progreso', ('en-revision', ''), extra=DOS_RONDAS)},
    '2026-06-16-ronda-limpia': {'tasks.md': ledger('en-progreso', ('en-progreso', ''),
                                                   extra=TRES_RONDAS + _rondas(((4, 'T-01', 'limpio'), {})))},
    '2026-06-17-empezada': {'spec.md': spec('aprobada', 'Empezada'), 'evaluation.md': evaluacion('en-revision'),
                            'tasks.md': ledger('en-progreso', ('en-progreso', ''))},
    '2026-06-18-decidida': {'spec.md': spec('aprobada', 'Decidida'), 'evaluation.md': evaluacion('completado')},
}


def proyecto(raiz, iniciativas):
    (raiz / 'docs/roadmap').mkdir(parents=True)
    for carpeta, ficheros in iniciativas.items():
        (raiz / 'docs/roadmap' / carpeta).mkdir()
        for nombre, texto in ficheros.items():
            (raiz / 'docs/roadmap' / carpeta / nombre).write_text(texto, encoding='utf8', newline='\n')
    return raiz


def atencion(raiz):
    return DATOS.cartera(raiz)['atencion']


def fuentes(datos):
    return {f['id']: f['lectura'] for f in datos['fuentes']}


SESION = {'id': 'a' * 32, 'runtime': 'codex', 'title': 'Portal: entrar', 'status': 'waiting', 'updated_at': '2026-06-20T10:00:00Z'}


def servicio_de(raiz, *sesiones, errores=None, lista=None):
    espacio = ESPACIOS.Workspace('demo', 'Demo', raiz, ('codex',))
    gestor = SimpleNamespace(close=lambda: None, errors=errores or {}, list=lista or (lambda _: [dict(s) for s in sesiones]))
    return SERVICIO.Service({'demo': espacio}, sessions=gestor)


def leer(servicio):
    servicio.plans('demo')
    for hilo in tuple(servicio.reads.threads):
        hilo.join(timeout=10)
    return servicio.plans('demo')


def de_la_consola(raiz, *sesiones, esperar=True, **opciones):
    """Respuesta `plans` del servicio real de la consola, con las sesiones que se le pasan."""
    servicio = servicio_de(raiz, *sesiones, **opciones)
    try:
        return leer(servicio) if esperar else servicio.plans('demo')
    finally:
        servicio.close()


@pytest.fixture(scope='module')
def cinco(tmp_path_factory):
    return proyecto(tmp_path_factory.mktemp('cinco'), {**CINCO, **CALLADAS})


# --- Las reglas -----------------------------------------------------------------------------------------------------

def test_los_cinco_casos_salen_en_su_orden_con_motivo_y_destino(cinco):
    filas = de_la_consola(cinco, SESION, {**SESION, 'id': 'b' * 32, 'status': 'idle'})['atencion']['filas']
    assert [(f['caso'], f['destino']) for f in filas] == [
        ('sesion', {'lugar': 'sesion', 'sesion': 'a' * 32}),
        ('bloqueo', {'lugar': 'tarea', 'plan': id16('2026-06-01-bloqueo'), 'tarea': 'T-01'}),
        ('revision', {'lugar': 'tarea', 'plan': id16('2026-06-02-atascada'), 'tarea': 'T-01'}),
        ('desvio', {'lugar': 'plan', 'plan': id16('2026-06-03-desviada')}),
        ('decision', {'lugar': 'documento', 'plan': id16('2026-06-04-por-decidir'), 'documento': 'evaluation'})]
    motivos = {f['caso']: f['motivo_atencion'] for f in filas}
    for parte in ('2026-06-09', 'falta la clave de pruebas', 'el equipo de sistemas'):
        assert parte in motivos['bloqueo']
    assert '3 rondas' in motivos['revision']
    for parte in ('16 h', '10 h', '60 %'):
        assert parte in motivos['desvio']
    assert 'Portal: entrar' in filas[0]['titulo'] and 'Portal de solicitudes' in filas[1]['titulo']


def test_el_panel_exportado_y_la_consola_dan_las_mismas_filas_del_roadmap(cinco):
    consola = de_la_consola(cinco, SESION)['atencion']['filas']
    assert [f for f in consola if f['caso'] != 'sesion'] == atencion(cinco)['filas'] and len(consola) == 5


def test_lo_cerrado_lo_cancelado_y_lo_no_medido_no_generan_filas(tmp_path):
    datos = atencion(proyecto(tmp_path, CALLADAS))
    assert datos['filas'] == [] and datos['completa'] and datos['frase'] == 'Nada pendiente de ti.'


def test_las_bloqueadas_van_de_la_mas_antigua_a_la_mas_reciente_y_la_sin_fecha_al_final(tmp_path):
    campos = [BLOQUEADA.format('2026-06-20'), '- **Bloqueada**: esperando respuesta\n', BLOQUEADA.format('2026-05-02')]
    raiz = proyecto(tmp_path, {'2026-06-01-a': {'tasks.md': ledger('en-progreso', *(('en-progreso', c) for c in campos))}})
    filas = atencion(raiz)['filas']
    assert [f['destino']['tarea'] for f in filas] == ['T-03', 'T-01', 'T-02'] and 'esperando respuesta' in filas[-1]['motivo_atencion']


def test_las_sesiones_van_de_la_que_mas_espera_a_la_que_menos(tmp_path):
    reciente = {**SESION, 'id': 'c' * 32, 'updated_at': '2026-06-21T10:00:00Z'}
    filas = de_la_consola(proyecto(tmp_path, {}), reciente, SESION)['atencion']['filas']
    assert [f['destino']['sesion'][0] for f in filas] == ['a', 'c']


def test_una_spec_en_borrador_espera_decision_y_lleva_a_la_spec(tmp_path):
    fila, = atencion(proyecto(tmp_path, {'2026-06-01-a': {'spec.md': spec('borrador', 'Idea')}}))['filas']
    assert fila['caso'] == 'decision' and fila['destino']['documento'] == 'spec' and 'borrador' in fila['motivo_atencion']


def test_un_hallazgo_grave_que_solo_nombra_la_cabecera_tambien_cuenta(tmp_path):
    seccion = ('## Revisión de dos lentes — intento {0}: Fase 1; 1 Important (T-01)\n\n'
               '| # | Grado | Gap | Tarea | Corrección | Evidencia |\n|---|---|---|---|---|---|\n'
               '| 1 | Important | falla {0} | — | pendiente | x:1 |\n\n')
    raiz = proyecto(tmp_path, {'2026-06-01-a': {'tasks.md': ledger('en-progreso', ('en-revision', ''),
                                                                   extra=''.join(seccion.format(n) for n in (1, 2, 3)))}})
    assert [f['caso'] for f in atencion(raiz)['filas']] == ['revision']


# --- Lo que no se ha leído --------------------------------------------------------------------------------------------

def test_una_iniciativa_abierta_que_no_se_pudo_leer_impide_decir_que_no_hay_nada(tmp_path):
    abierta = proyecto(tmp_path / 'a', {'2026-06-01-a': {'tasks.md': ledger('en-progreso', ('en-progreso', '')) + GRANDE}})
    datos = atencion(abierta)
    assert datos['filas'] == [] and not datos['completa'] and 'Nada pendiente' not in datos['frase']
    fuente = next(f for f in datos['fuentes'] if f['id'] == 'iniciativas')
    assert fuente['lectura'] == 'parcial' and '1' in fuente['detalle']
    cerrada = proyecto(tmp_path / 'c', {'2026-06-01-a': {'tasks.md': ledger('completado', ('completado', '')) + GRANDE}})
    assert atencion(cerrada)['completa'], 'lo que no se leyó está cerrado: no puede esperar nada'


def test_las_iniciativas_que_no_se_miran_impiden_decir_que_no_hay_nada(tmp_path, monkeypatch):
    monkeypatch.setattr(DATOS, 'MAX_SCAN', 5)
    muchas = {f'2026-01-{i + 1:02d}-n{i:03d}': {'spec.md': spec('implementada', 'x')} for i in range(DATOS.MAX_SCAN + 3)}
    datos = atencion(proyecto(tmp_path, muchas))
    assert not datos['completa'] and '3' in next(f['detalle'] for f in datos['fuentes'] if f['id'] == 'iniciativas')


def test_cada_superficie_dice_que_fuentes_ha_leido_y_cuales_no_aplican(tmp_path):
    raiz = proyecto(tmp_path, {})
    assert fuentes(atencion(raiz)) == {'iniciativas': 'leida', 'sesiones': 'no_aplica'}
    en_consola = de_la_consola(raiz)['atencion']
    assert fuentes(en_consola) == {'iniciativas': 'leida', 'sesiones': 'leida', 'sesiones_externas': 'no_aplica'}
    assert en_consola['completa'] and en_consola['frase'] == 'Nada pendiente de ti.'


def _sin_sesiones(_):
    raise SERVICIO.C.ConsoleError('session_state_unavailable', 503)


@pytest.mark.parametrize('caso', [{'errores': {'demo': 'session_state_unavailable'}}, {'lista': _sin_sesiones}, {'esperar': False}],
                         ids=['estado-ilegible', 'lista-falla', 'cartera-calculandose'])
def test_la_consola_no_dice_que_no_hay_nada_si_le_falta_una_fuente(tmp_path, caso):
    datos = de_la_consola(proyecto(tmp_path, {}), **caso)['atencion']
    assert datos['filas'] == [] and not datos['completa'] and 'Nada pendiente' not in datos['frase']


def test_una_actualizacion_fallida_de_la_cartera_no_vale_como_lectura(tmp_path):
    servicio = servicio_de(proyecto(tmp_path, {}))
    try:
        assert leer(servicio)['atencion']['completa']
        servicio.reads.rows[('demo', 'plans')]['failed'] = True
        datos = servicio.plans('demo')['atencion']
        assert not datos['completa'] and 'Nada pendiente' not in datos['frase']
    finally:
        servicio.close()


# --- La portada exportada y la servida ---------------------------------------------------------------------------------

EXTRA = "for(const id of ['atencion-titulo','atencion-frase','atencion-lista','atencion-fuentes'])ids[id]=new El('div');\n"
FILAS = "const filas=()=>ids['atencion-lista'].children;const enlace=n=>walk(n,x=>x.tagName==='a')[0];\n"


def en_inicio(tmp_path, cuerpo, datos):
    _correr_en_inicio(tmp_path, FILAS + cuerpo, datos=datos, extra=EXTRA)


def test_la_portada_exportada_pinta_las_filas_con_su_enlace_sin_ningun_clic(tmp_path, cinco):
    a, b, c, d = (id16(k) for k in CINCO)
    en_inicio(tmp_path, f'''
assert.deepEqual(filas().map(f=>enlace(f).attrs.href),
 ['plan-{a}.html#T-01','plan-{b}.html#T-01','plan-{c}.html','iniciativas.html#ini-{d}']);
assert.match(filas()[0].textContent,/Tarea bloqueada/);assert.match(filas()[0].textContent,/Portal de solicitudes/);
assert.match(filas()[0].textContent,/falta la clave de pruebas/);
assert.match(ids['atencion-frase'].textContent,/^4 asuntos/);assert.match(ids['atencion-fuentes'].textContent,/solo se ven en la consola/);
assert.equal(new Set(filas().map(f=>enlace(f).attrs['aria-label']||enlace(f).textContent)).size,4,'cada enlace dice a dónde lleva');
assert.ok(filas().map(f=>enlace(f).textContent).includes('Ver la iniciativa'),'la spec no se lee aquí: el enlace no promete enseñarla');
''', _exportado(DATOS.cartera(cinco)))


def test_la_portada_dice_nada_pendiente_solo_con_todo_leido(tmp_path):
    vacia = DATOS.cartera(proyecto(tmp_path / 'v', {}))
    a_medias = DATOS.cartera(proyecto(tmp_path / 'm', {'2026-06-01-a': {
        'tasks.md': ledger('en-progreso', ('en-progreso', '')) + GRANDE}}))
    alterada = {**vacia, 'atencion': {**vacia['atencion'], 'filas': [{'caso': 'otro'}]}}
    for datos, espera in ((_exportado(vacia), True), (_exportado(a_medias), False), (_exportado(alterada), False),
                          ({'pagina': 'inicio', 'modo': 'exportado'}, False)):
        en_inicio(tmp_path, f'''
assert.equal(filas().length,0);assert.ok(ids['atencion-frase'].textContent.length>10);
assert.equal(/Nada pendiente de ti/.test(ids['atencion-frase'].textContent),{json.dumps(espera)});
''', datos)


def test_un_destino_mal_formado_no_crea_un_enlace(tmp_path, cinco):
    buena = DATOS.cartera(cinco)
    for destino in ({'lugar': 'tarea', 'plan': '../x', 'tarea': 'T-01'}, {'lugar': 'tarea', 'plan': 'a' * 16, 'tarea': '"><b>'},
                    {'lugar': 'url', 'plan': 'javascript:alert(1)'}, {'lugar': 'documento', 'plan': 'a' * 16, 'documento': '../../etc'}):
        mala = json.loads(json.dumps(buena))
        mala['atencion']['filas'][0]['destino'] = destino
        en_inicio(tmp_path, "assert.equal(walk(ids['atencion-lista'],n=>n.tagName==='a').length,0);", _exportado(mala))


def test_un_refresco_conserva_el_foco_y_un_fallo_deja_de_decir_que_no_hay_nada(tmp_path, cinco):
    una = DATOS.cartera(cinco)
    dos = json.loads(json.dumps(una))
    dos['atencion']['filas'][1]['motivo_atencion'] = 'otro motivo'
    tres = json.loads(json.dumps(dos))
    del tres['atencion']['filas'][1]
    vacia = json.loads(json.dumps(una))
    vacia['atencion'].update(filas=[], completa=True, frase='Nada pendiente de ti.')
    datos = ''.join(f'const {n}={json.dumps(v)};\n' for n, v in (('UNA', una), ('DOS', dos), ('TRES', tres), ('VACIA', vacia)))
    en_inicio(tmp_path, datos + '''
const cartera=()=>requests.map((r,i)=>[r,i]).filter(([r])=>r.url==='api/cartera').at(-1)[1];
await respond(UNA,cartera());const primera=filas()[0];enlace(filas()[1]).focus();
fire(10000);await respond(DOS,cartera());
assert.equal(document.activeElement,enlace(filas()[1]));assert.match(filas()[1].textContent,/otro motivo/);
assert.equal(filas()[0],primera,'la fila que no cambia conserva su nodo');
fire(10000);await respond(TRES,cartera());
assert.equal(document.activeElement,enlace(filas()[1]),'si su fila desaparece, el foco pasa a la que ocupa su sitio');
fire(10000);await respond(VACIA,cartera());
assert.equal(document.activeElement,ids['atencion-titulo'],'sin filas, el foco va al título');
assert.match(ids['atencion-frase'].textContent,/Nada pendiente/);
fire(10000);requests[cartera()].reject(Error('x'));await settle();
assert.doesNotMatch(ids['atencion-frase'].textContent,/Nada pendiente/);
''', {'pagina': 'inicio', 'modo': 'servido', 'chartjs_disponible': True})


def test_el_texto_ajeno_sale_saneado_y_nunca_como_html(tmp_path):
    hostil = f'- **Bloqueada**: 2026-06-01 · {HTML} pregunta a {CORREO} con {SECRETO} · {CORREO}\n'
    raiz = proyecto(tmp_path / 'p', {'2026-06-01-a': {'spec.md': spec('aprobada', f'{HTML} {CORREO}'),
                                                      'tasks.md': ledger('en-progreso', ('en-progreso', hostil))}})
    assert BUILD.main(['--root', str(BUNDLE), '--project', str(raiz), '--export', str(tmp_path / 'sitio')]) == 0
    html = (tmp_path / 'sitio/index.html').read_text(encoding='utf8')
    consola = json.dumps(de_la_consola(raiz), ensure_ascii=False)
    for sensible in (CORREO, 'Sup3rSecreta99'):
        assert sensible not in html and sensible not in consola
    assert HTML not in html
    en_inicio(tmp_path, '''
assert.ok(filas()[0].textContent.includes('<img src=x'),'llega como texto');
assert.equal(walk(ids['atencion-lista'],n=>n.tagName==='img').length,0);
''', _datos_pagina(html))


# --- Los destinos ---------------------------------------------------------------------------------------------------

def test_el_enlace_a_una_tarea_abre_su_ficha_al_llegar(tmp_path, cinco):
    plan, detalles = DATOS.plan_y_detalles(cinco, id16('2026-06-01-bloqueo'))
    datos = {**_exportado_con(plan), 'detalles': detalles}
    for ancla, abierta in (('#T-01', True), ('#T-99', False), ('#plan-graficos', False), ('', False)):
        _correr_plan(tmp_path, f'''
assert.equal(ids['plan-detalle'].hidden,{json.dumps(not abierta)},{json.dumps(ancla)});
if({json.dumps(abierta)}){{assert.match(ids['plan-detalle-contenido'].textContent,/falta la clave de pruebas/);
 assert.equal(document.activeElement,ids['plan-detalle']);}}
''', datos_pagina=datos, extra=f"ids['plan-detalle'].hidden=true;global.location={{hash:{json.dumps(ancla)}}};")


def test_el_enlace_a_una_iniciativa_lleva_el_foco_a_su_tarjeta(tmp_path, cinco):
    ident = id16('2026-06-04-por-decidir')
    _correr_iniciativas(tmp_path, f'''
assert.equal(document.activeElement&&document.activeElement.attrs.id,'ini-{ident}');
''', datos=_exportado_iniciativas(DATOS.cartera(cinco)), extra=f"global.location={{hash:'#ini-{ident}'}};")


# --- La portada de la consola -----------------------------------------------------------------------------------------

CONSOLA = r'''
state.view='overview';const visitas=[]
app.navigate=async(vista,opciones={})=>{visitas.push([vista,opciones]);state.view=vista;state.plan=opciones.plan}
app.plans.openTask=async id=>{visitas.push(['tarea',id])}
let actual=cartera;app.plans.portfolio=async()=>{if(actual instanceof Error)throw actual;return actual}
const contexto=createContext(app),raiz=()=>ids['overview-content']
const filas=()=>clase(raiz(),'attention-row'),boton=fila=>todos(fila,n=>n.tagName==='BUTTON')[0]
await contexto.overview()
'''


def test_la_consola_pinta_las_cinco_filas_y_cada_boton_lleva_a_su_sitio(tmp_path, cinco):
    a, b, c, d = (id16(k) for k in CINCO)
    visitas = [['sessions', {'session': 'a' * 32}], ['plan', {'plan': a}], ['tarea', 'T-01'], ['plan', {'plan': b}], ['tarea', 'T-01'],
               ['plan', {'plan': c}], ['plan', {'plan': d, 'document': 'evaluation'}]]
    _consola(tmp_path, CONSOLA + '''
assert.equal(filas().length,5);assert.match(filas()[1].textContent,/Tarea bloqueada[^]*falta la clave de pruebas/)
for(const fila of filas())await boton(fila).events.click()
assert.deepEqual(visitas,VISITAS)
assert.equal(clase(raiz(),'metric-card').length,0,'sin contadores')
'''.replace('VISITAS', json.dumps(visitas)), de_la_consola(cinco, SESION))


def test_la_consola_conserva_el_foco_al_refrescar_y_no_afirma_nada_si_no_lee(tmp_path, cinco):
    primera, vacia = de_la_consola(cinco, SESION), de_la_consola(proyecto(tmp_path / 'v', {}))
    _consola(tmp_path, '''
Object.assign(Object.getPrototypeOf(document.getElementById('x')),
 {focus(){document.activeElement=this},contains(n){return todos(this,x=>x===n).length>0}})
''' + CONSOLA + '''
boton(filas()[2]).focus()
actual=JSON.parse(JSON.stringify(cartera));actual.atencion.filas[2].motivo_atencion='otro motivo'
await contexto.overview(true)
assert.match(filas()[2].textContent,/otro motivo/);assert.equal(document.activeElement,boton(filas()[2]))
actual=VACIA;await contexto.overview(true)
assert.equal(filas().length,0);assert.match(raiz().textContent,/Nada pendiente de ti/)
actual=Object.assign(new Error(),{code:'service_unavailable'});await contexto.overview(true)
assert.doesNotMatch(raiz().textContent,/Nada pendiente de ti/)
'''.replace('VACIA', json.dumps(vacia)), primera)


def test_la_consola_abre_el_documento_por_decidir_aunque_no_haya_tareas(tmp_path, cinco):
    ident = id16('2026-06-04-por-decidir')
    _consola(tmp_path, f'''
state.view='plan';state.plan='{ident}';app.Stale=class extends Error{{}}
app.plans.show('evaluation');await app.plans.detail()
await new Promise(r=>setTimeout(r,5))
assert.match(ids['plan-detail'].textContent+ids['plan-detail-body'].textContent,/Falta decidir/)
''', de_la_consola(cinco), {f'plans/{ident}': DATOS.plan(cinco, ident), f'plans/{ident}/documents/evaluation': {
        'text': 'Falta decidir', 'source': 'evaluation.md', 'truncated': False}})
