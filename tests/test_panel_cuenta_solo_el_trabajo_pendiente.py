"""cifras-del-panel T-01: panel exportado, panel servido y consola cuentan lo mismo, y solo el trabajo vivo.

Un roadmap sintético pasa por las proyecciones reales (`cartera`, `plan`, `progress_snapshot`) y sus respuestas por
el JS real de las tres superficies en Node: si una vuelve a contar por su cuenta, la comparación falla.
Ejecutar: python -m pytest -q tests/test_panel_cuenta_solo_el_trabajo_pendiente.py
"""
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess

import pytest

from test_panel_iniciativas_ui import LIBRES, _correr, _exportado
from test_panel_inicio_ui import _correr as _correr_inicio, _exportado as _exportado_inicio

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'skills/plugin-panel/assets'


def _modulo(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ROOT / ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


LINT = _modulo('cifras_ledger_lint', 'agent-kits/shared/ledger-lint.py')
RONDAS = _modulo('cifras_rondas', 'agent-kits/shared/test_ledger_lint.py')
DATOS = _modulo('cifras_panel_data', 'skills/plugin-panel/scripts/panel_data.py')

SPEC = '---\nestado: {}\n---\n\n# Iniciativa\n'
PLAN = '---\nestado: aprobado\n---\n\n# Plan\n'


def _ledger(estado, *estados, extra=''):
    tareas = ''.join(f'### T-{i:02d} — Tarea {i}\n\n- **Estado**: {e}\n\n' for i, e in enumerate(estados, 1))
    return f'---\nestado: {estado}\n---\n\n# Ledger\n\n## Fase 1 — Única\n\n{tareas}{extra}'


def _rondas(*rondas):
    return ''.join(RONDAS.ronda_con_registro(LINT, *args, **kwargs) for args, kwargs in rondas)


GRANDE = '\n<!-- ' + 'relleno ' * 40000 + '-->\n'       # > 256 KiB: el lector acotado no abre el ledger
ENORME = '\n<!-- ' + 'relleno ' * 140000 + '-->\n'      # > 1 MiB: tampoco lo abre el índice del roadmap

INICIATIVAS = {
    '2026-03-01-con-canceladas': {'spec.md': SPEC.format('implementada'), 'improvement-plan.md': PLAN,
                                  'tasks.md': _ledger('completado', 'completado', 'completado', 'cancelado')},
    '2026-03-02-en-curso': {'spec.md': SPEC.format('aprobada'), 'improvement-plan.md': PLAN,
                            'tasks.md': _ledger('en-progreso', 'completado', 'borrador', 'cancelado', extra=_rondas(
                                ((1, 'T-01', 'gaps'), {}), ((2, 'T-01', 'limpio'), {}),
                                ((1, 'T-02', 'gaps'), {'tareas_hallazgo': ['T-02', 'T-03'], 'alcance': ['T-02', 'T-03']})))},
    '2026-03-03-resuelta': {'spec.md': SPEC.format('implementada'), 'improvement-plan.md': PLAN,
                            'tasks.md': _ledger('completado', 'completado', extra=_rondas(
                                ((1, 'T-01', 'gaps'), {}), ((2, 'T-01', 'limpio'), {})))},
    '2026-03-04-grande': {'spec.md': SPEC.format('implementada'), 'improvement-plan.md': PLAN,
                          'tasks.md': _ledger('completado', 'completado') + GRANDE},
    '2026-03-05-enorme': {'spec.md': SPEC.format('implementada'), 'improvement-plan.md': PLAN,
                          'tasks.md': _ledger('completado', 'completado') + ENORME},
    '2026-03-06-sin-empezar': {'spec.md': SPEC.format('borrador')},
    '2026-03-07-abandonada': {'spec.md': SPEC.format('obsoleta'), 'improvement-plan.md': PLAN,
                              'tasks.md': _ledger('cancelado', 'cancelado', 'cancelado')},
}
SITUACIONES = {'2026-03-01-con-canceladas': 'cerrada', '2026-03-02-en-curso': 'activa', '2026-03-03-resuelta': 'cerrada',
               '2026-03-04-grande': 'cerrada', '2026-03-05-enorme': 'sin_datos', '2026-03-06-sin-empezar': 'por_preparar',
               '2026-03-07-abandonada': 'cancelada'}


@pytest.fixture(scope='module')
def proyecto(tmp_path_factory):
    raiz = tmp_path_factory.mktemp('cifras')
    for carpeta, ficheros in INICIATIVAS.items():
        destino = raiz / 'docs/roadmap' / carpeta
        destino.mkdir(parents=True)
        for nombre, texto in ficheros.items():
            (destino / nombre).write_text(texto, encoding='utf8', newline='\n')
    return raiz


@pytest.fixture(scope='module')
def cartera(proyecto):
    return DATOS.cartera(proyecto)


@pytest.fixture(scope='module')
def filas(cartera):
    return {f['slug']: f for f in cartera['iniciativas']}


def _gaps(fila):
    return sum(a['n'] for a in fila['alertas'] if a['codigo'] == 'gaps_abiertos')


def test_las_canceladas_no_cuentan_como_pendientes_ni_en_el_avance(cartera, filas):
    assert filas['2026-03-01-con-canceladas']['tareas'] == {'total': 2, 'completadas': 2, 'pct': 100}
    assert filas['2026-03-02-en-curso']['tareas'] == {'total': 2, 'completadas': 1, 'pct': 50}
    assert filas['2026-03-07-abandonada']['tareas'] == {'total': 0, 'completadas': 0, 'pct': 0}
    totales = cartera['totales']['tareas']
    assert (totales['total'] - totales['completadas'], totales['total']) == (1, 5)


def test_un_hallazgo_resuelto_por_la_ultima_revision_no_cuenta_y_uno_abierto_cuenta_una_vez(filas):
    assert _gaps(filas['2026-03-03-resuelta']) == 0
    assert _gaps(filas['2026-03-02-en-curso']) == 1          # el de T-02 y T-03 es un solo hallazgo


def test_la_situacion_sale_de_la_fase_del_roadmap_tambien_con_un_ledger_grande(filas):
    assert {slug: f['situacion'] for slug, f in filas.items()} == SITUACIONES
    assert filas['2026-03-04-grande']['ledger'] == 'fuera_de_tope' and filas['2026-03-04-grande']['tareas'] is None


def test_cartera_plan_y_progreso_dan_las_mismas_cifras(proyecto, filas):
    vivo = {r['id']: r for r in DATOS.progress_snapshot(proyecto)['initiatives']}
    comparadas = 0
    for fila in filas.values():
        if fila['tareas'] is None:
            continue
        plan = DATOS.plan(proyecto, fila['id'])
        assert plan['resumen'] == fila['tareas'], fila['slug']
        assert {k: vivo[fila['id']][k] for k in ('total', 'completadas', 'pct')} == fila['tareas'], fila['slug']
        comparadas += 1
    assert comparadas == 4


def test_la_fase_en_curso_no_se_queda_en_una_fase_cancelada(tmp_path):
    destino = tmp_path / 'docs/roadmap/2026-03-01-fases'
    destino.mkdir(parents=True)
    texto = _ledger('en-progreso', 'cancelado') + '## Fase 2 — Viva\n\n### T-02 — Otra\n\n- **Estado**: borrador\n'
    (destino / 'tasks.md').write_text(texto, encoding='utf8')
    fila = DATOS.progress_snapshot(tmp_path)['initiatives'][0]
    assert fila['fase'] == {'indice': 2, 'total': 2, 'nombre': 'Viva'}


# --- Las tres superficies, con su JS real -----------------------------------------------------------------------

CONSOLA = r'''
import assert from 'node:assert/strict'
class Nodo{
 constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.dataset={};this.style={};this.attrs={};this.value='';this._t='';this.events={}}
 set textContent(v){this._t=String(v);this.children=[]} get textContent(){return this._t+this.children.map(c=>c.textContent).join('')}
 append(...n){this.children.push(...n)} prepend(n){this.children.unshift(n)} replaceChildren(...n){this._t='';this.children=n}
 setAttribute(k,v){this.attrs[k]=String(v)} getAttribute(k){return this.attrs[k]??null} removeAttribute(k){delete this.attrs[k]}
 addEventListener(t,f){this.events[t]=f} querySelector(){return null} querySelectorAll(){return []}
 get childElementCount(){return this.children.length} contains(){return false} focus(){}
}
const ids={}
globalThis.document={getElementById:id=>ids[id]??=new Nodo('div'),createElement:t=>new Nodo(t),createElementNS:(_,t)=>new Nodo(t),
 createTextNode:t=>Object.assign(new Nodo('#text'),{_t:t}),createComment:()=>new Nodo('#comment'),documentElement:new Nodo('html'),addEventListener(){}}
const todos=(n,f,o=[])=>{if(f(n))o.push(n);for(const c of n.children)todos(c,f,o);return o}
const clase=(n,c)=>todos(n,x=>(x.className||'').split(' ').includes(c))
const cartera=CARTERA,respuestas=RESPUESTAS
const state={epoch:0,view:'plans',portfolio:cartera,sessions:[],runtimes:[]}
const app={state,safe:f=>f,navigate(){},observed(){},notice(){},openDialog(){},api:async ruta=>respuestas[ruta]}
const {createPlans}=await import(BASE+'console-plans.js')
const {createContext}=await import(BASE+'console-context.js')
document.getElementById('plan-filter').value='all'
app.plans=createPlans(app);app.plans.portfolio=async()=>cartera
document.getElementById('plans-board-toggle').events.click()
const tablero={}
for(const columna of clase(ids['plans-content'],'kanban-column')){
 const titulo=columna.children[0]
 tablero[titulo._t]=clase(columna,'plan-title-button').map(n=>n.textContent)
}
CUERPO
'''


def _consola(tmp_path, cuerpo, cartera, respuestas=None):
    node = shutil.which('node')
    if not node:
        pytest.skip('Node no disponible para la consola')
    base = {'sessions': {'sessions': []}, 'runtimes': {'runtimes': []}, 'native-sessions/cached': {'status': 'ok', 'sessions': []}}
    texto = CONSOLA.replace('CUERPO', cuerpo)
    for marca, valor in (('CARTERA', cartera), ('RESPUESTAS', {**base, **(respuestas or {})}), ('BASE', ASSETS.as_uri() + '/')):
        texto = re.sub(rf'\b{marca}\b', lambda _m, v=valor: json.dumps(v), texto)
    fuente = tmp_path / 'consola.mjs'
    fuente.write_text(texto, encoding='utf8')
    r = subprocess.run([node, str(fuente)], capture_output=True, text=True, encoding='utf8', errors='replace', timeout=30)
    assert r.returncode == 0, r.stdout + r.stderr


def _con_titulo_de_slug(cartera):
    return {**cartera, 'iniciativas': [{**f, 'titulo': f['slug']} for f in cartera['iniciativas']]}


def test_la_consola_coloca_cada_plan_segun_su_situacion(tmp_path, cartera):
    grupo = {'cerrada': 'Completados', 'activa': 'Trabajo pendiente', 'por_preparar': 'Por preparar',
             'cancelada': 'Cancelados', 'sin_datos': 'Sin lectura'}
    esperado = {}
    for fila in cartera['iniciativas']:
        esperado.setdefault(grupo[SITUACIONES[fila['slug']]], []).append(fila['slug'])
    _consola(tmp_path, f'assert.deepEqual(tablero,{{...tablero,...{json.dumps(esperado)}}})\n'
             f'assert.deepEqual(Object.keys(tablero).sort(),{json.dumps(sorted(esperado))})', _con_titulo_de_slug(cartera))


def test_el_resumen_de_la_consola_solo_cuenta_lo_pendiente_y_no_llama_por_preparar_a_lo_cerrado(tmp_path, cartera):
    _consola(tmp_path, '''
state.view='overview'
await createContext(app).overview()
const cifras=Object.fromEntries(clase(ids['overview-content'],'metric-card').map(n=>[n.children[0]._t,clase(n,'metric-value')[0].textContent]))
assert.equal(cifras['Tareas pendientes'].replace('≥ ',''),'1');assert.equal(cifras['Entrega completada'],'80%')
const fila=slug=>clase(ids['overview-content'],'compact-row').find(n=>n.textContent.includes(slug)).textContent
assert.ok(/Completado/.test(fila('2026-03-04-grande'))&&!/Por preparar/.test(fila('2026-03-04-grande')),fila('2026-03-04-grande'))
assert.ok(/No se pudo leer/.test(fila('2026-03-05-enorme')),fila('2026-03-05-enorme'))
''', _con_titulo_de_slug(cartera))


def test_el_detalle_del_plan_en_la_consola_descuenta_las_canceladas(tmp_path, proyecto, cartera, filas):
    ident = filas['2026-03-01-con-canceladas']['id']
    _consola(tmp_path, '''
state.view='plan';state.plan=IDENT
await app.plans.detail()
assert.equal(clase(ids['plan-detail'],'metric-value')[0].textContent,'100%')
'''.replace('IDENT', json.dumps(ident)), cartera, {'plans/' + ident: DATOS.plan(proyecto, ident)})


@pytest.mark.parametrize('modo', ['exportado', 'servido'])
def test_iniciativas_dice_la_situacion_y_las_cifras_en_el_panel_exportado_y_servido(tmp_path, cartera, modo):
    datos = _exportado(cartera) if modo == 'exportado' else {'pagina': 'iniciativas', 'modo': 'servido', 'chartjs_disponible': True}
    textos = {'cerrada': 'Cerrada', 'activa': 'Con trabajo pendiente', 'por_preparar': 'Por preparar',
              'cancelada': 'Cancelada', 'sin_datos': 'No se pudo leer'}
    _correr(tmp_path, LIBRES + ('await respond(' + json.dumps(cartera) + ');' if modo == 'servido' else '') + '''
for(const [slug,texto] of Object.entries(ESPERADO))
  assert.ok(tag(tarjetaDe(slug),'p').some(p=>p.textContent==='Situación: '+texto),slug+': '+tarjetaDe(slug).textContent);
assert.match(tarjetaDe('2026-03-01-con-canceladas').textContent,/2\\/2 tareas \\(100 %\\)/);
assert.match(tarjetaDe('2026-03-07-abandonada').textContent,/Tareas: todas canceladas/);
'''.replace('ESPERADO', json.dumps({s: textos[v] for s, v in SITUACIONES.items()})), datos=datos)


def test_inicio_suma_las_mismas_tareas_que_la_consola(tmp_path, cartera):
    _correr_inicio(tmp_path, '''
assert.ok(ids['avance-global'].textContent.startsWith('4 de 5 tareas completadas (80 %)'),ids['avance-global'].textContent);
''', datos=_exportado_inicio(cartera))
