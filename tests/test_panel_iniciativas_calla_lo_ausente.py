"""panel-para-decidir T-02: Iniciativas enseña solo lo que hay. Lo ausente se cuenta una vez (nunca es un cero), las
cerradas salen plegadas y buscar o filtrar las encuentra; la tarjeta del Plan nombra la ronda que dejó el hallazgo.

Un roadmap sintético pasa por la proyección real y su respuesta por el JS real de la página, en Node.
Ejecutar: python -m pytest -q tests/test_panel_iniciativas_calla_lo_ausente.py
"""
import json
from pathlib import Path
import random
import subprocess
import sys

import pytest

from test_panel_cuenta_solo_el_trabajo_pendiente import DATOS, PLAN, SPEC, _consola, _ledger, _rondas
from test_panel_iniciativas_ui import SERVIDO, _correr as _correr_iniciativas, _exportado, _html
from test_panel_live_ui import inventory, panel  # noqa: F401
from test_panel_plan_ui import LIBRES as LIBRES_PLAN, _correr as _correr_plan, _exportado_con, _tarea_js, _env, id16

EVALUACION = '---\nestado: completado\n---\n\n| Coste | {} |\n|---|---|\n| Esfuerzo humano | {} |\n'
INICIATIVAS = {
    '2026-05-01-abierta-sin-datos': {'spec.md': SPEC.format('aprobada')},
    '2026-05-02-abierta-estimada': {'spec.md': SPEC.format('aprobada'), 'improvement-plan.md': PLAN,
                                    'evaluation.md': EVALUACION.format('1.300 €', '26 h'),
                                    'tasks.md': _ledger('en-progreso', 'completado', 'borrador')},
    '2026-05-03-cerrada-sin-datos': {'spec.md': SPEC.format('implementada'), 'tasks.md': _ledger('completado', 'completado')},
    '2026-05-04-cancelada-sin-datos': {'spec.md': SPEC.format('obsoleta'), 'tasks.md': _ledger('cancelado', 'cancelado')},
    '2026-05-05-cerrada-sin-spec': {'tasks.md': _ledger('completado', 'completado')},
}
CERRADAS = ('2026-05-03-cerrada-sin-datos', '2026-05-04-cancelada-sin-datos', '2026-05-05-cerrada-sin-spec')
ABIERTAS = tuple(sorted(set(INICIATIVAS) - set(CERRADAS)))


@pytest.fixture(scope='module')
def cartera(tmp_path_factory):
    raiz = tmp_path_factory.mktemp('vacios')
    for carpeta, ficheros in INICIATIVAS.items():
        destino = raiz / 'docs/roadmap' / carpeta
        destino.mkdir(parents=True)
        for nombre, texto in ficheros.items():
            (destino / nombre).write_text(texto, encoding='utf8', newline='\n')
    return DATOS.cartera(raiz)


# Lo que ve una persona: ni lo oculto ni el contenido de un desplegable cerrado (salvo su resumen).
VER = r'''
ids['iniciativas-cerradas'].tagName='details';ids['iniciativas-cerradas-titulo'].tagName='summary';
const visible=n=>n.hidden?'':n.tagName==='details'&&!n.open
  ?n.children.filter(c=>c.tagName==='summary').map(visible).join(' '):n._text+' '+n.children.map(visible).join(' ');
const PIEZAS=['iniciativas-controles','iniciativas-ausentes','kanban-iniciativas','iniciativas-cerradas','grafico-horas'];
const pagina=()=>PIEZAS.map(id=>visible(ids[id])).join('\n');
const articulos=raiz=>walk(raiz,n=>n.tagName==='article');
const tarjeta=slug=>[...articulos(ids['kanban-iniciativas']),...articulos(ids['iniciativas-cerradas'])].find(n=>n.textContent.includes(slug));
const seVe=slug=>visible(ids['kanban-iniciativas']).includes(slug)||visible(ids['iniciativas-cerradas']).includes(slug);
const lanzar=(n,t)=>(n.events[t]||[]).forEach(f=>f({target:n}));
const buscar=t=>{ids['iniciativas-buscar'].value=t;lanzar(ids['iniciativas-buscar'],'input');};
const filtrar=t=>{ids['iniciativas-filtro'].value=t;lanzar(ids['iniciativas-filtro'],'change');};
'''
VACIO = '/sin datos|no disponible|sin estimaci|no medido|sin medir|sin coste|desconocido/gi'


def correr(tmp_path, cuerpo, *, datos):
    _correr_iniciativas(tmp_path, VER + cuerpo, datos=datos)


def test_lo_ausente_no_sale_en_las_tarjetas_ni_se_convierte_en_cero(tmp_path, cartera):
    correr(tmp_path, r'''
for(const slug of SLUGS){
  const texto=tarjeta(slug).textContent;
  assert.doesNotMatch(texto.replace(/Sin estimación[^.]*/,''),VACIO,slug+': '+texto);assert.doesNotMatch(texto,/\b0(?:,0+)? (?:h|€)|null|undefined|NaN/,slug);
}
assert.match(tarjeta('abierta-estimada').textContent,/Coste estimado del trabajo: 1\.300 €/);
assert.match(tarjeta('abierta-estimada').textContent,/1\/2 tareas \(50 %\)/);
assert.doesNotMatch(tarjeta('abierta-sin-datos').textContent,/Horas|Coste|documentos|Tareas:/);
assert.ok((pagina().match(VACIO)||[]).length<10,pagina());
'''.replace('SLUGS', json.dumps(list(INICIATIVAS))).replace('VACIO', VACIO), datos=_exportado(cartera))


def test_un_solo_resumen_cuenta_cuantas_iniciativas_no_tienen_cada_dato(tmp_path, cartera):
    filas = cartera['iniciativas']
    faltan = {'tareas': sum(f['tareas'] is None for f in filas), 'horas reales': sum(f['horas']['real'] is None for f in filas),
              'horas estimadas': sum(f['horas']['est'] is None for f in filas),
              'coste estimado del trabajo': sum(f['coste']['est_eur'] is None for f in filas),
              'coste de los documentos': sum(f['coste']['real_eur'] is None for f in filas)}
    assert faltan == {'tareas': 1, 'horas reales': 5, 'horas estimadas': 5, 'coste estimado del trabajo': 4, 'coste de los documentos': 5}
    correr(tmp_path, r'''
const texto=ids['iniciativas-ausentes'].textContent;
assert.match(texto,/de 5 iniciativas/);assert.match(texto,/no es un cero/);
for(const [dato,n] of Object.entries(FALTAN))assert.ok(texto.includes(dato+' ('+n+')'),dato+' '+n+': '+texto);
'''.replace('FALTAN', json.dumps(faltan)), datos=_exportado(cartera))
    completa = json.loads(json.dumps(cartera))
    for fila in completa['iniciativas']:
        fila.update(tareas={'total': 2, 'completadas': 0, 'pct': 0}, tiene_plan=True)
        fila['horas'].update(real=0.0, est=2.0)
        fila['coste'].update(est_eur=10.0, est_texto='10 €', real_eur=0.0)
    correr(tmp_path, r'''
assert.ok(ids['iniciativas-ausentes'].hidden,'nada que resumir');
assert.match(tarjeta('abierta-sin-datos').textContent,/real 0,00 h/,'un cero medido sí se enseña');
''', datos=_exportado(completa))


def test_sin_estimacion_solo_avisa_en_las_abiertas(tmp_path, cartera):
    con = {f['slug'] for f in cartera['iniciativas'] if any(a['codigo'] == 'sin_estimacion' for a in f['alertas'])}
    assert con == {'2026-05-01-abierta-sin-datos'}
    correr(tmp_path, r'''
assert.match(tarjeta('abierta-sin-datos').textContent,/Sin estimación/);
assert.doesNotMatch(ids['iniciativas-cerradas'].textContent,/Sin estimación/);
''', datos=_exportado(cartera))


def test_las_cerradas_salen_plegadas_en_un_desplegable_nativo_que_dice_cuantas_son(tmp_path, cartera, panel, inventory):
    html = _html(panel, inventory, cartera)
    assert '<details id="iniciativas-cerradas"' in html and '<summary id="iniciativas-cerradas-titulo">' in html
    assert '<label for="iniciativas-buscar">' in html and '<label for="iniciativas-filtro">' in html
    correr(tmp_path, r'''
const cerradas=ids['iniciativas-cerradas'];
assert.ok(!cerradas.open);assert.match(ids['iniciativas-cerradas-titulo'].textContent,/\(3\)/);
for(const slug of CERRADAS){assert.ok(!seVe(slug),slug);assert.ok(articulos(cerradas).some(n=>n.textContent.includes(slug)),slug);}
for(const slug of ABIERTAS){assert.ok(seVe(slug),slug);assert.ok(!cerradas.textContent.includes(slug));}
cerradas.open=true;for(const slug of CERRADAS)assert.ok(seVe(slug));
'''.replace('CERRADAS', json.dumps(CERRADAS)).replace('ABIERTAS', json.dumps(ABIERTAS)), datos=_exportado(cartera))


def test_buscar_y_filtrar_encuentran_las_cerradas_aunque_esten_plegadas(tmp_path, cartera):
    correr(tmp_path, r'''
const estado=()=>ids['iniciativas-resultado'].textContent;
buscar('CERRADA-SIN-SPEC');
assert.ok(seVe('cerrada-sin-spec'),'se despliega sola');assert.ok(!seVe('cerrada-sin-datos'));assert.ok(!seVe('abierta-estimada'));
assert.match(estado(),/^1 de 5/);
buscar('no existe');assert.match(estado(),/^Ninguna de 5/);assert.ok(!SLUGS.some(seVe));
buscar('');assert.ok(!ids['iniciativas-cerradas'].open,'vuelve a plegarse');assert.ok(seVe('abierta-estimada'));
filtrar('cancelada');assert.ok(seVe('cancelada-sin-datos'));assert.ok(!seVe('cerrada-sin-datos'));assert.ok(!seVe('abierta-estimada'));
filtrar('activa');assert.ok(seVe('abierta-estimada'));assert.ok(!SLUGS.some(s=>/cerrada|cancelada/.test(s)&&seVe(s)));
filtrar('todas');assert.ok(!seVe('cancelada-sin-datos'));
ids['iniciativas-cerradas'].open=true;lanzar(ids['iniciativas-cerradas'],'toggle');
buscar('estimada');buscar('');assert.ok(ids['iniciativas-cerradas'].open,'la que abrió la persona sigue abierta');
'''.replace('SLUGS', json.dumps(list(INICIATIVAS))), datos=_exportado(cartera))


def test_un_refresco_conserva_la_busqueda_lo_desplegado_y_el_foco(tmp_path, cartera):
    cambiada = json.loads(json.dumps(cartera))
    for fila in cambiada['iniciativas']:
        fila['titulo'] += ' (cambiado)'
    correr(tmp_path, r'''
await respond(ANTES);
buscar('estimada');const enlace=()=>tag(tarjeta('abierta-estimada'),'a')[0];enlace().focus();
fire(10000);await respond(DESPUES);
assert.match(tarjeta('abierta-estimada').textContent,/cambiado/);
assert.ok(!seVe('abierta-sin-datos'),'la búsqueda sigue');assert.equal(document.activeElement,enlace(),'el foco sigue en su tarjeta');
buscar('');ids['iniciativas-cerradas'].open=true;lanzar(ids['iniciativas-cerradas'],'toggle');
fire(10000);await respond(ANTES);
assert.ok(ids['iniciativas-cerradas'].open,'lo desplegado sigue desplegado');
'''.replace('ANTES', json.dumps(cartera)).replace('DESPUES', json.dumps(cambiada)), datos=SERVIDO)


# --- La ronda que dejó abierto el hallazgo -----------------------------------------------------------------------

def _con_hallazgo(tmp_path, *rondas):
    destino = tmp_path / 'docs/roadmap/2026-05-10-rondas'
    destino.mkdir(parents=True)
    (destino / 'tasks.md').write_text(_ledger('en-progreso', 'en-progreso', extra=_rondas(*rondas)), encoding='utf8')
    ident = id16(destino.name)
    return DATOS.plan(tmp_path, ident), DATOS.tarea(tmp_path, ident, 'T-01')


def test_la_ronda_es_la_ultima_del_ledger_y_no_la_de_numero_mas_alto(tmp_path):
    # Un ciclo cerrado en el intento 2 y otro posterior que vuelve a empezar en el 1 y deja un hallazgo.
    plan, detalle = _con_hallazgo(tmp_path, ((1, 'T-01', 'gaps'), {}), ((2, 'T-01', 'limpio'), {}), ((1, 'T-01', 'gaps'), {}))
    revision, fila = detalle['tarea']['revision'], plan['tareas'][0]
    assert (revision['intento'], revision['abiertos'], fila['gaps'], fila['ronda']) == (1, 1, 1, 1)
    assert 'intento 1' in revision['cabecera'] and [g['intento'] for g in detalle['tarea']['gaps']] == [1]
    limpio, detalle = _con_hallazgo(tmp_path / 'b', ((3, 'T-01', 'gaps'), {}), ((1, 'T-01', 'limpio'), {}))
    assert detalle['tarea']['revision']['intento'] == 1 and limpio['tareas'][0]['ronda'] is None


def test_con_un_hallazgo_abierto_se_nombra_la_ronda_que_lo_dejo_y_no_otra_posterior(tmp_path):
    # La última ronda corrige T-01 a medias: cita la tarea pero no es completa, así que el hallazgo sigue siendo del 1.
    tabla = '\n## Revisión de dos lentes — intento 2: (T-01) — sin gaps nuevos\n'
    destino = tmp_path / 'docs/roadmap/2026-05-10-rondas'
    destino.mkdir(parents=True)
    (destino / 'tasks.md').write_text(_ledger('en-progreso', 'en-progreso', extra=_rondas(((1, 'T-01', 'gaps'), {})) + tabla), encoding='utf8')
    detalle = DATOS.tarea(tmp_path, id16(destino.name), 'T-01')['tarea']
    assert detalle['revision']['abiertos'] == 1 and detalle['revision']['intento'] == 1


def test_las_tarjetas_del_plan_y_de_la_consola_nombran_la_ronda(tmp_path):
    plan, detalle = _con_hallazgo(tmp_path, ((1, 'T-01', 'gaps'), {}), ((2, 'T-01', 'limpio'), {}), ((1, 'T-01', 'gaps'), {}))
    _correr_plan(tmp_path, LIBRES_PLAN + r'''
assert.match(tarjetaDe('T-01').textContent,/Gaps de revisión abiertos: 1 \(intento 1\)/);
''', datos_pagina=_exportado_con(plan, detalles={'T-01': detalle}))
    _consola(tmp_path, r'''
state.view='plan';state.plan=IDENT
await app.plans.detail()
assert.match(clase(ids['plan-detail'],'task-card')[0].textContent,/1 hallazgo pendiente \(intento 1\)/)
'''.replace('IDENT', json.dumps(plan['id'])), {'iniciativas': [], 'totales': {}}, {'plans/' + plan['id']: plan})


def test_la_ficha_dice_de_que_ronda_es_cada_hallazgo(tmp_path):
    plan, _ = _con_hallazgo(tmp_path, ((1, 'T-01', 'gaps'), {}))
    tarea = _tarea_js('T-01', gaps=[{'intento': n, 'num': '1', 'grado': 'Minor', 'gap': f'gap {n}', 'correccion': ''} for n in (1, 3)])
    _correr_plan(tmp_path, LIBRES_PLAN + r'''
tag(tarjetaDe('T-01'),'button')[0].events.click[0]();await settle();
const texto=ids['plan-detalle-contenido'].textContent;
assert.match(texto,/Minor \(intento 1\) · gap 1/);assert.match(texto,/Minor \(intento 3\) · gap 3/);assert.doesNotMatch(texto,/Corrección: sin datos/);
''', datos_pagina=_exportado_con(plan, detalles={'T-01': _env(plan, 'T-01', tarea=tarea)}))


# --- Coste: el desglose entre paréntesis tiene que cuadrar con el total ---------------------------------------------

def _numero_de(texto, unidad):
    return (DATOS._dashboard().estimacion_unica(texto, unidad) or (None, None))[1]


@pytest.mark.parametrize('texto, unidad, numero', [
    ('12 h (10 h base +20 %)', 'h', '12'), ('56h (46.7h base +20%) — antes 48h', 'h', '56'), ('26h (22h base +20%)', 'h', '26'),
    ('39.5h (33h base +20%) — antes 41h', 'h', '39.5'), ('116,4 h (97 h base +20 %; antes 104,4 h)', 'h', '116,4'),
    ('6.118 € (antes ≈ 5.486 €)', 'eur', '6.118'), ('4.540 € (3.785 € base; 4.500 € horas + ~40 € tokens con margen)', 'eur', '4.540'),
    ('1.340 € (1.116,60 € base; 1.320 € horas + ~20 € tokens con margen)', 'eur', '1.340'),
    ('2.729 € (referencia humana 2.640 € + tokens 89 €)', 'eur', '2.729'), ('2,800 EUR — antes 2,400 EUR', 'eur', '2,800'),
    ('300 €', 'eur', '300'), ('90 h (75 h base + 15 h de margen)', 'h', '90'), ('40 h (30 h IA + 10 h supervisión)', 'h', '40'),
    ('40 h (30 h de desarrollo, 10 h de pruebas)', 'h', '40'), ('40 h (IA: 30 h; supervisión: 10 h)', 'h', '40'),
    ('48 h (30 h IA + 10 h supervisión +20 %)', 'h', '48'), ('10 h (3,3 h + 3,3 h + 3,3 h)', 'h', '10'),
])
def test_un_desglose_que_cuadra_conserva_la_cifra(texto, unidad, numero):
    assert _numero_de(texto, unidad) == numero


@pytest.mark.parametrize('texto, unidad', [
    ('40 h (60 horas)', 'h'), ('40 h (30 horas; 60 horas)', 'h'), ('1.200 € (1.400 € con margen)', 'eur'),
    ('1.200 € (900 € base; 1.500 € base)', 'eur'), ('120 h (97 h base +20 %)', 'h'), ('40 h (40 h; 60 h)', 'h'),
    ('40 h (60)', 'h'), ('40 h (sesenta horas)', 'h'), ('40 h ()', 'h'), ('1.200 € (1,4 k€)', 'eur'), ('40 h (40 h × 2)', 'h'),
    ('40 h (40 h - 60)', 'h'), ('40 h (30 h +20 % + 10 h)', 'h'), ('40 h (30 h + 10 hombres)', 'h'), ('40 h (50 h -20 %)', 'h'),
])
def test_una_alternativa_o_un_calculo_no_pasan_por_desglose(texto, unidad):
    assert _numero_de(texto, unidad) is None


def _euros(centimos):
    entero, resto = divmod(centimos, 100)
    return f'{entero:,}'.replace(',', '.') + (f',{resto:02d}' if resto else '') + ' €'


def test_decide_la_suma_y_no_la_redaccion():
    azar = random.Random(20261224)
    roles = ('', ' IA', ' con margen', ' de supervisión', ' opcionales', ' horas', ' tokens', ' si hace falta')
    for _ in range(600):
        partes = [azar.randrange(10_000, 900_000) for _ in range(azar.randrange(1, 6))]
        total = sum(partes)
        dentro = azar.choice((' + ', ', ', '; ')).join(_euros(p) + azar.choice(roles) for p in partes)
        assert _numero_de(f'{_euros(total)} ({dentro})', 'eur'), (total, dentro)
        margen = azar.randrange(1, 60)
        assert _numero_de(f'{_euros(round(total * (100 + margen) / 100))} ({_euros(total)} base +{margen} %)', 'eur')
        # A un 4 % o más del total, y sin ser el total antes del margen, ninguna redacción la hace pasar por desglose.
        otro = round(total * azar.choice((0.4, 0.7, 0.96, 1.04, 1.3, 2)))
        dentro = azar.choice(('', 'o ', 'quizá ', 'máximo ')) + _euros(total) + azar.choice(roles + (' base',))
        for texto in (dentro, f'{_euros(otro)}; {dentro}', f'{dentro}; {_euros(otro)}'):
            assert _numero_de(f'{_euros(otro)} ({texto})', 'eur') is None, (otro, texto)


HOSTILES = r"""
import importlib.util, sys
spec = importlib.util.spec_from_file_location('dashboard', sys.argv[1])
modulo = importlib.util.module_from_spec(spec); spec.loader.exec_module(modulo)
for pieza in ('2 h humanas + ', '2 h + ', 'base 2 h con margen + ', 'antes 2 h ', '1.111', '1.111,1', '+ 1 %', '+ ', ' ', '~', '; ', ';2 h',
              'h', 'h humanas', '— antes ', '— antes 2 h', '1 h (', ')', 'a'):
    for cabeza in ('40 h (', '40 h', ''):
        for cola in ('1 h QA)', ')', '', '!'):
            texto = cabeza + (pieza * 400)[:400 - len(cabeza) - len(cola)] + cola
            modulo.estimacion_unica(texto, 'h')
            modulo.estimacion_unica(texto.replace('h', '€'), 'eur')
"""


def test_ningun_texto_dentro_del_tope_cuelga_la_lectura():
    guion = Path(__file__).resolve().parents[1] / 'skills/roadmap-dashboard/scripts/build_dashboard.py'
    subprocess.run([sys.executable, '-B', '-c', HOSTILES, str(guion)], check=True, timeout=30)


@pytest.mark.parametrize('dentro', [
    '1.000 €', '1.000 € a 1.400 €', 'entre 1.000 € y 1.400 €', '1.000 €, 1.400 €', '1.000 € / 1.400 €', '60 × 50 €',
    '60 h x 50 €', '1.200 € * 2', '3.000 € : 2', '2.400 € menos 1.200 €', '900 € si se quita lo opcional', 'máximo 1.400 €',
    'o bien 700 €', '700 € u 800 €', '700 € sin opcionales', '= 24 h a 50 €', '1.400 € con IVA', '1.000 € base ± 20 %',
    '1.000 € base; quizá 1.400 €', 'antes 900 € o 1.000 €', '100 € al mes', 'hasta 1.400 € tokens', '1.000 € → 1.200 €',
])
def test_cualquier_otro_parentesis_no_da_cifra(dentro):
    assert DATOS._dashboard().estimacion_unica(f'1.200 € ({dentro})', 'eur') is None


# --- La línea de progreso ------------------------------------------------------------------------------------------

PROGRESO = DATOS._load_shared('progress-report.py')


def _resumen(texto):
    return PROGRESO.resumir('docs/roadmap/2026-05-11-linea/tasks.md', text=texto)


def test_la_linea_de_progreso_no_cuenta_las_canceladas():
    r = _resumen(_ledger('en-progreso', 'completado', 'cancelado', 'borrador', 'cancelado'))
    assert (r['completadas'], r['total'], r['pct']) == (1, 2, 50) and '/2 completadas (50%)' in PROGRESO.linea(r)
    fases = _ledger('en-progreso', 'cancelado') + '## Fase 2 — Viva\n\n### T-02 — Otra\n\n- **Estado**: borrador\n'
    assert _resumen(fases)['fase'] == {'indice': 2, 'total': 2, 'nombre': 'Viva'}


def test_una_fase_sin_tareas_no_hace_retroceder_la_linea():
    fase_vacia = _ledger('en-progreso', 'completado') + '## Fase 2 — Por concretar\n\nTodavía sin tareas.\n'
    assert _resumen(fase_vacia)['fase'] == {'indice': 2, 'total': 2, 'nombre': 'Por concretar'}


def test_en_los_ledgers_reales_sin_canceladas_la_fase_es_la_primera_abierta_o_la_ultima():
    comparados = 0
    for ruta in sorted((Path(__file__).resolve().parents[1] / 'docs/roadmap').glob('*/tasks.md')):
        parsed = PROGRESO.parse_ledger(ruta.read_text(encoding='utf-8-sig'))
        fases, estados = [f['tareas'] for f in parsed['fases']], {t['estado'] for t in parsed['tareas']}
        if not fases or not estados or estados & {'cancelado', 'en-progreso'}:
            continue
        esperada = next((i for i, f in enumerate(fases) if any(t['estado'] != 'completado' for t in f)), len(fases) - 1)
        assert PROGRESO.resumir(str(ruta), text='', parsed=parsed)['fase']['indice'] == esperada + 1, ruta.parent.name
        comparados += 1
    assert comparados


def test_con_todas_canceladas_la_linea_lo_dice_y_no_inventa_un_porcentaje():
    r = _resumen(_ledger('en-progreso', 'cancelado', 'cancelado'))
    assert (r['completadas'], r['total'], r['pct'], r['fase']) == (0, 0, 0, None)
    assert 'todas sus tareas están canceladas' in PROGRESO.linea(r) and '%' not in PROGRESO.linea(r)
