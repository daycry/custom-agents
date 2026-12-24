"""panel-para-decidir T-03 y T-04 (revisión 1): lo que no se sabe se dice y una iniciativa no tapa a las demás.

Propiedades sobre las respuestas reales del panel exportado, el servido y la consola: con cualquier fuente caída,
recortada o no reconocida, un asunto pendiente sale o la portada no dice «Nada pendiente de ti».
Ejecutar: python -m pytest -q tests/test_panel_portada_no_calla_lo_que_no_sabe.py
"""
import decimal
import itertools
import json
import os
import random
import re
import sys
import threading
from types import SimpleNamespace

import pytest

from test_panel_cuenta_solo_el_trabajo_pendiente import DATOS, PLAN, _consola
from test_panel_exporta_solo_lo_compartible import enlaces_rotos, exportar, paginas, servido
from test_panel_inicio_ui import _correr as _correr_en_inicio, _exportado
from test_panel_iniciativas_ui import _correr as _correr_iniciativas, _exportado as _exportado_iniciativas
from test_panel_plan_ui import _datos_pagina, id16
from test_panel_portada_dice_que_necesita_tu_atencion import (
    BLOQUEADA, CONSOLA, EXTRA, SERVICIO, SESION, TRES_RONDAS, de_la_consola, evaluacion, ledger, leer, proyecto, servicio_de, spec)
from test_panel_server import request

NADA = 'Nada pendiente de ti'
BLOQUEO = {'spec.md': spec('aprobada', 'Antigua'), 'tasks.md': ledger('en-progreso', ('en-progreso', BLOQUEADA.format('2026-01-02')))}
CERRADA = {'spec.md': spec('implementada', 'Cerrada'), 'tasks.md': ledger('completado', ('completado', ''))}
ANTIGUA = '2025-01-01-antigua'


def fecha(n):
    return f'2026-{1 + n // 28:02d}-{1 + n % 28:02d}-n{n:03d}'


def cerradas(cuantas):
    return {fecha(n): CERRADA for n in range(cuantas)}


def servida(raiz):
    """La cartera tal como la publica el panel servido: oculta, recortada y dentro de su presupuesto."""
    with servido(raiz) as server:
        return json.loads(server.cartera())


def iniciativas(datos):
    return next(f for f in datos['fuentes'] if f['id'] == 'iniciativas')


# --- Las reglas -----------------------------------------------------------------------------------------------------

def test_ninguna_combinacion_de_fuentes_a_medias_dice_que_no_hay_nada():
    reglas = DATOS.ATENCION
    vistas = 0
    for leido, sin_leer, omitidas, completo in itertools.product((True, False), (0, 2), (0, 3), (True, False)):
        base = reglas.del_roadmap([], leido=leido, sin_leer=sin_leer, omitidas=omitidas, completo=completo)
        entera = leido and not sin_leer and not omitidas and completo
        assert (NADA in base['frase']) == base['completa'] == entera
        for atencion, sesiones, vigente in itertools.product((base, None), ([], None), (True, False)):
            datos = reglas.con_sesiones(atencion, sesiones, vigente=vigente)
            sabe = entera and atencion is not None and sesiones is not None and vigente
            assert (NADA in datos['frase']) == datos['completa'] == sabe
            vistas += sabe
    assert vistas == 1


# --- Un asunto pendiente sale o se dice que falta algo por leer -----------------------------------------------------------

def _ayudantes():
    return DATOS._portfolio_helpers(DATOS._load_shared, DATOS._load_dashboard)


def _lector(monkeypatch, funcion, falla):
    lector = _ayudantes()[0]
    real = getattr(lector, funcion)
    monkeypatch.setattr(lector, funcion, lambda raiz, rel, **k: falla(rel) or real(raiz, rel, **k))


def _rompe(monkeypatch, indice, funcion, error):
    def rota(*_, **__):
        raise error
    monkeypatch.setattr(_ayudantes()[indice], funcion, rota)


def _ilegible(estado):
    return lambda rel: {'status': estado, 'text': '', 'bytes': 0} if rel.endswith('antigua/tasks.md') else None


FALLOS = {
    'escaneo-corto': lambda m: m.setattr(DATOS, 'MAX_SCAN', 2),
    'pocos-nombres': lambda m: m.setattr(DATOS, 'MAX_NOMBRES', 2),
    'lista-corta': lambda m: m.setattr(DATOS, 'MAX_INITIATIVES', 1),
    'sin-presupuesto-de-ledgers': lambda m: m.setattr(DATOS, 'MAX_LEDGER_BYTES', 10),
    'sin-presupuesto-de-escaneo': lambda m: m.setattr(DATOS, 'MAX_SCAN_BYTES', 10),
    'artefacto-grande': lambda m: m.setattr(DATOS, 'MAX_ARTIFACT_BYTES', 10),
    'ledger-grande': lambda m: m.setattr(DATOS, 'MAX_FILE_BYTES', 10),
    'ledger-cambiante': lambda m: _lector(m, 'read_text', _ilegible('changed_path')),
    'ledger-sin-permiso': lambda m: _lector(m, 'read_text', _ilegible('unreadable')),
    'carpeta-sin-permiso': lambda m: _lector(m, 'list_names', lambda rel: {'status': 'unreadable', 'names': [], 'complete': False}
                                             if rel.endswith('antigua') else None),
    'proyeccion-rota': lambda m: _rompe(m, 2, 'proyectar', decimal.InvalidOperation()),
    'rondas-rotas': lambda m: _rompe(m, 2, 'rondas_graves', ZeroDivisionError()),
    'cifras-rotas': lambda m: _rompe(m, 3, 'vista_json', ArithmeticError()),
    'escaneo-roto': lambda m: _rompe(m, 3, '_scan_una', ArithmeticError()),
}


@pytest.fixture(scope='module')
def con_pendiente(tmp_path_factory):
    return proyecto(tmp_path_factory.mktemp('pendiente'), {**cerradas(3), ANTIGUA: BLOQUEO})


@pytest.mark.parametrize('fallos', [c for n in (0, 1, 2) for c in itertools.combinations(FALLOS, n)], ids='+'.join)
def test_un_asunto_pendiente_sale_o_se_dice_que_falta_algo_por_leer(monkeypatch, con_pendiente, fallos):
    for nombre in fallos:
        FALLOS[nombre](monkeypatch)
    datos = DATOS.cartera(con_pendiente)
    assert datos['status'] in ('ok', 'partial') and datos['iniciativas'], 'un fallo parcial no deja la cartera vacía'
    atencion = datos['atencion']
    sale = [f['destino'] for f in atencion['filas']] == [{'lugar': 'tarea', 'plan': id16(ANTIGUA), 'tarea': 'T-01'}]
    assert sale or (not atencion['completa'] and iniciativas(atencion)['lectura'] != 'leida')
    assert NADA not in atencion['frase']
    if not fallos:
        assert sale and atencion['completa']


@pytest.mark.parametrize('ficheros', [
    {'spec.md': spec('aprobada', 'A'), 'evaluation.md': evaluacion('en revisión')},
    {'spec.md': spec('aprobada', 'A'), 'evaluation.md': evaluacion('pendiente')},
    {'spec.md': spec('rara', 'A')},
    {'tasks.md': ledger('en-progreso', ('en-progreso', BLOQUEADA.format('2026-01-02'))).replace('T-01', 'T-12345')},
    {'tasks.md': ledger('en-progreso', ('en-revision', ''), extra=TRES_RONDAS).replace('T-01', 'T-12345')},
    {'tasks.md': ledger('en-progreso', ('casi lista', ''))},
], ids=['evaluacion-con-tilde', 'evaluacion-inventada', 'spec-inventada', 'bloqueo-en-id-largo', 'revision-en-id-largo', 'tarea-inventada'])
def test_lo_que_no_se_reconoce_cuenta_como_sin_leer(tmp_path, ficheros):
    datos = DATOS.cartera(proyecto(tmp_path, {'2026-06-01-a': ficheros}))['atencion']
    assert not datos['completa'] and NADA not in datos['frase'] and '1 abierta' in iniciativas(datos)['detalle']


def test_lo_que_no_se_reconoce_no_oculta_las_demas_filas_de_su_iniciativa(tmp_path):
    texto = ledger('en-progreso', ('en-progreso', BLOQUEADA.format('2026-01-02')), ('casi lista', ''))
    datos = DATOS.cartera(proyecto(tmp_path, {'2026-06-01-a': {'tasks.md': texto}}))['atencion']
    assert [f['caso'] for f in datos['filas']] == ['bloqueo'] and not datos['completa']


def test_cancelar_una_tarea_no_es_empezar(tmp_path):
    datos = DATOS.cartera(proyecto(tmp_path, {'2026-06-01-a': {
        'spec.md': spec('aprobada', 'A'), 'evaluation.md': evaluacion('en-revision'),
        'tasks.md': ledger('borrador', ('cancelado', ''), ('borrador', ''))}}))['atencion']
    assert [f['destino'].get('documento') for f in datos['filas']] == ['evaluation']


# --- La última lectura --------------------------------------------------------------------------------------------------

def test_un_recalculo_fallido_en_el_panel_servido_deja_de_decir_que_no_hay_nada(tmp_path, monkeypatch):
    raiz = proyecto(tmp_path, {'2026-06-01-a': CERRADA, '2026-06-02-b': {'tasks.md': ledger('en-progreso', ('en-progreso', ''))}})
    with servido(raiz) as server:
        antes = json.loads(server.cartera())
        assert NADA in antes['atencion']['frase']
        monkeypatch.setattr(server, '_datos', lambda: SimpleNamespace(cartera=lambda _: 1 / 0, cartera_firma=lambda _: object()))
        for _ in range(2):
            server._cartera_at -= 30
            server.cartera()
            server._cartera_hilo.join(10)
            datos = json.loads(server.cartera())
            assert datos['iniciativas'] == antes['iniciativas'] and datos['atencion']['filas'] == antes['atencion']['filas']
            assert not datos['atencion']['completa'] and NADA not in datos['atencion']['frase']
            assert iniciativas(datos['atencion'])['lectura'] == 'no_leida' and 'falló' in iniciativas(datos['atencion'])['detalle']


def test_una_lectura_vieja_que_se_esta_repitiendo_no_vale_como_actual_en_el_servido(tmp_path, monkeypatch):
    puerta = threading.Event()
    with servido(proyecto(tmp_path, {'2026-06-01-a': CERRADA})) as server:
        assert NADA in json.loads(server.cartera())['atencion']['frase']
        monkeypatch.setattr(server, '_datos', lambda: SimpleNamespace(cartera=lambda _: puerta.wait(5), cartera_firma=lambda _: ('otra',)))
        server._cartera_at -= 90
        server._cartera_built -= 90
        datos = json.loads(server.cartera())['atencion']
        puerta.set()
        server._cartera_hilo.join(10)
    assert not datos['completa'] and NADA not in datos['frase']


def test_una_lectura_vieja_que_se_esta_repitiendo_no_vale_como_actual_en_la_consola(tmp_path, monkeypatch):
    puerta = threading.Event()
    servicio = servicio_de(proyecto(tmp_path, {'2026-06-01-a': CERRADA}))
    try:
        assert NADA in leer(servicio)['atencion']['frase']
        monkeypatch.setattr(SERVICIO.DATA, 'cartera', lambda _: puerta.wait(5))
        fila = servicio.reads.rows[('demo', 'plans')]
        fila['built'] -= 90
        fila['attempted'] -= 90
        datos = servicio.plans('demo')['atencion']
    finally:
        puerta.set()
        servicio.close()
    assert not datos['completa'] and NADA not in datos['frase']


def test_la_consola_distingue_calculando_de_fallo_en_la_primera_lectura(tmp_path, monkeypatch):
    raiz = proyecto(tmp_path, {'2026-06-01-a': CERRADA})
    calculando = iniciativas(de_la_consola(raiz, esperar=False)['atencion'])['detalle']
    monkeypatch.setattr(SERVICIO.DATA, 'cartera', lambda _: 1 / 0)
    fallida = de_la_consola(raiz)
    assert 'todavía' in calculando and 'todavía' not in iniciativas(fallida['atencion'])['detalle']
    assert 'No se pudieron leer' in iniciativas(fallida['atencion'])['detalle'] and not fallida['atencion']['completa']
    _consola(tmp_path, '''
const avisos=[];app.notice=(...a)=>avisos.push(a[0]);state.view='overview'
await createContext(app).overview()
state.view='plans';app.api=async()=>cartera;const planes=createPlans(app);await planes.load()
assert.ok(avisos.filter(Boolean).length>=1);for(const a of avisos)assert.doesNotMatch(a,/lectura anterior/)
assert.doesNotMatch(ids['plans-content'].textContent,/Tu próxima entrega/)
''', fallida)


def test_la_firma_de_la_cartera_mira_las_mismas_carpetas_que_la_cartera(tmp_path, monkeypatch):
    """Con más carpetas que el escaneo, un cambio en una de las que se leen cambia la firma."""
    monkeypatch.setattr(DATOS, 'MAX_SCAN', 3)
    raiz = proyecto(tmp_path, cerradas(6))
    antes = DATOS.cartera_firma(raiz)
    assert antes == DATOS.cartera_firma(raiz)
    (raiz / 'docs/roadmap' / fecha(5) / 'tasks.md').write_text(BLOQUEO['tasks.md'], encoding='utf8')
    assert DATOS.cartera_firma(raiz) != antes


# --- Una iniciativa no tapa a las demás ------------------------------------------------------------------------------------

HOSTILES = {
    'horas-desmesuradas': {'tasks.md': ledger('en-progreso', ('en-progreso', ''), horas='99999999999999999999999999999 / 1h')},
    'horas-infinitas': {'tasks.md': ledger('en-progreso', ('en-progreso', ''), horas='9' * 400 + ' / 1h')},
    'coste-infinito': {'spec.md': spec('aprobada', 'X'),
                       'evaluation.md': '| **Estado** | en-progreso |\n| **Coste** | ' + '9' * 400 + ' EUR |\n'},
    'coste-negativo': {'spec.md': '---\nestado: aprobada\ngeneracion:\n  fuente: medido\n  eur: -5\n---\n# X\n'},
}


@pytest.mark.parametrize('caso', HOSTILES)
def test_ningun_contenido_de_una_iniciativa_impide_mostrar_las_demas(tmp_path, caso):
    sana = '2026-06-02-sana'
    raiz = proyecto(tmp_path / 'p', {'2026-06-01-hostil': HOSTILES[caso], sana: BLOQUEO})
    sitio = exportar(tmp_path / 's', raiz)
    copia = _datos_pagina(paginas(sitio)['index.html'])['cartera']
    for datos in (servida(raiz), copia, de_la_consola(raiz)):
        assert sana in {f['slug'] for f in datos['iniciativas']}
        assert id16(sana) in {f['destino'].get('plan') for f in datos['atencion']['filas']}
        assert NADA not in datos['atencion']['frase']
    assert f'plan-{id16(sana)}.html' in paginas(sitio)
    _correr_en_inicio(tmp_path, "assert.ok(ids['atencion-lista'].children.length>=1);", datos=_exportado(copia), extra=EXTRA)


def test_dos_costes_enormes_no_tumban_los_totales(tmp_path):
    evaluada = {'spec.md': spec('aprobada', 'X'), 'evaluation.md': '| **Estado** | completado |\n| **Coste** | 1' + '0' * 308 + ' EUR |\n'}
    datos = servida(proyecto(tmp_path, {'2026-06-01-a': evaluada, '2026-06-02-b': evaluada}))
    assert datos['status'] == 'ok' and len(datos['iniciativas']) == 2


# --- Más iniciativas que las que caben en la lista ---------------------------------------------------------------------------

def test_con_mas_cerradas_que_el_tope_y_nada_abierto_dice_que_no_hay_nada(tmp_path):
    raiz = proyecto(tmp_path, cerradas(DATOS.MAX_INITIATIVES + 6))
    (raiz / 'docs/roadmap/2025-02-02-solo-notas').mkdir()
    datos = DATOS.cartera(raiz)
    assert len(datos['iniciativas']) == DATOS.MAX_INITIATIVES
    assert datos['atencion']['completa'] and NADA in datos['atencion']['frase']


@pytest.fixture(scope='module')
def muchas(tmp_path_factory):
    return proyecto(tmp_path_factory.mktemp('muchas'), {**cerradas(DATOS.MAX_INITIATIVES + 6), ANTIGUA: BLOQUEO})


def test_una_abierta_antigua_genera_su_fila_y_se_elige_antes_que_una_cerrada(muchas):
    datos = DATOS.cartera(muchas)
    assert [f['destino']['plan'] for f in datos['atencion']['filas']] == [id16(ANTIGUA)] and datos['atencion']['completa']
    slugs = [f['slug'] for f in datos['iniciativas']]
    assert len(slugs) == DATOS.MAX_INITIATIVES and ANTIGUA in slugs and slugs == sorted(slugs, reverse=True)
    assert datos['recorte']['cerradas'] == datos['recorte']['omitidas'] == 7


def test_cada_sitio_que_lista_planes_dice_cuantas_cerradas_quedan_fuera(tmp_path, muchas):
    sitio = exportar(tmp_path / 's', muchas)
    hechas = paginas(sitio)
    assert f'plan-{id16(ANTIGUA)}.html' in hechas and not enlaces_rotos(sitio)
    texto = re.compile(r'7 cerradas o canceladas')
    assert texto.search(hechas['plan.html'])
    with servido(muchas) as server:
        assert texto.search(request(server, 'plan.html')[2].decode('utf8'))
    _correr_iniciativas(tmp_path, "assert.match(ids['cartera-estado'].textContent,/7 cerradas o canceladas/);",
                        datos=_exportado_iniciativas(_datos_pagina(hechas['iniciativas.html'])['cartera']))
    _consola(tmp_path, '''
app.api=async ruta=>ruta==='plans'?cartera:respuestas[ruta]
const avisos=[];app.notice=(...a)=>avisos.push(a[0]);const planes=createPlans(app);await planes.load()
assert.match(ids['plans-content'].textContent+avisos.join(' '),/7 cerradas o canceladas/)
state.view='overview';await createContext(app).overview()
assert.match(ids['overview-content'].textContent,/7 cerradas o canceladas/)
''', de_la_consola(muchas))


def test_ninguna_abierta_con_tareas_se_queda_sin_pagina(tmp_path):
    cuantas = DATOS.MAX_INITIATIVES + 6
    abierta = {'tasks.md': ledger('en-progreso', ('en-progreso', ''))}
    raiz = proyecto(tmp_path / 'p', {**{fecha(n): abierta for n in range(cuantas)}, ANTIGUA: BLOQUEO})
    sitio = exportar(tmp_path / 's', raiz)
    esperadas = {f'plan-{id16(c)}.html' for c in [*map(fecha, range(cuantas)), ANTIGUA]}
    assert esperadas <= set(paginas(sitio)) and not enlaces_rotos(sitio)
    assert all(p in paginas(sitio)['plan.html'] for p in esperadas)
    copia = _datos_pagina(paginas(sitio)['index.html'])['cartera']
    assert len(copia['iniciativas']) == DATOS.MAX_INITIATIVES and ANTIGUA in {f['slug'] for f in copia['iniciativas']}, \
        'lo que tiene una fila en la portada también sale en la lista'
    with servido(raiz) as server:
        for pagina in esperadas:
            assert request(server, pagina)[0] == 200
        assert request(server, 'api/' + sorted(esperadas)[0][:-5])[0] == 200


# --- Ocultar, recortar y medir ------------------------------------------------------------------------------------------------

def test_los_textos_largos_no_vacian_la_lista(tmp_path):
    larga = ledger('en-progreso', ('en-progreso', BLOQUEADA.format('2026-01-02').replace('clave', 'clave ' * 900)))
    datos = servida(proyecto(tmp_path, {fecha(n): {'spec.md': spec('aprobada', 'Título ' * 800), 'tasks.md': larga} for n in range(30)}))
    assert len(datos['iniciativas']) == 30 and datos['status'] == 'ok' and len(datos['atencion']['filas']) == 20
    assert all(len(f['motivo_atencion']) <= 480 and len(f['titulo']) <= 160 for f in datos['atencion']['filas'])


def test_la_respuesta_cabe_siempre_y_dice_lo_que_deja_fuera(tmp_path):
    emoji = ledger('en-progreso', ('en-progreso', BLOQUEADA.format('2026-01-02').replace('clave', '🙂' * 900))).replace('Tarea 1', '🙂' * 200)
    raiz = proyecto(tmp_path, {fecha(n): {'spec.md': spec('aprobada', '🙂' * 300), 'tasks.md': emoji} for n in range(40)})
    with servido(raiz) as server:
        cuerpo = server.cartera()
    datos = json.loads(cuerpo)
    assert len(cuerpo) <= DATOS.MAX_RESPONSE_BYTES and datos['status'] == 'partial' and datos['atencion']['filas']
    assert datos['recorte']['omitidas'] == 40 - len(datos['iniciativas']) > 0
    assert datos['atencion']['omitidas'] == 40 - len(datos['atencion']['filas']) and '40 asuntos' in datos['atencion']['frase']


@pytest.mark.parametrize('corte', range(150, 162, 2))
def test_el_titulo_se_oculta_antes_de_recortarlo_en_todas_las_vistas(tmp_path, corte):
    titulo = 'x' * (corte - 10) + ' persona@example.org y password=Sup3rSecreta99 fin'
    raiz = proyecto(tmp_path / 'p', {'2026-06-01-a': {
        'spec.md': spec('borrador', titulo), 'improvement-plan.md': PLAN,
        'tasks.md': ledger('borrador', ('borrador', BLOQUEADA.format('2026-01-02'))).replace('Tarea 1', titulo)}})
    consola = json.dumps(de_la_consola(raiz), ensure_ascii=False)
    for html in (*paginas(exportar(tmp_path / 's', raiz)).values(), consola):
        for trozo in ('persona', 'Sup3r', '@exam'):
            assert trozo not in html


# --- La consola conserva lo que enseñaba ------------------------------------------------------------------------------------------

def test_un_sondeo_fallido_de_la_consola_conserva_filas_y_foco_y_cambia_la_frase(tmp_path):
    raiz = proyecto(tmp_path / 'p', {'2026-06-01-a': BLOQUEO})
    _consola(tmp_path, '''
Object.assign(Object.getPrototypeOf(document.getElementById('x')),
 {focus(){document.activeElement=this},contains(n){return todos(this,x=>x===n).length>0}})
''' + CONSOLA + '''
const frase=()=>clase(raiz(),'attention-phrase')[0].textContent,antes=filas(),primera=frase()
boton(filas()[1]).focus();const foco=document.activeElement
for(let i=0;i<2;i++){
 actual=Object.assign(new Error(),{code:'service_unavailable'});await contexto.overview(true)
 assert.equal(filas().length,2);assert.ok(filas().every((f,n)=>f===antes[n]));assert.equal(document.activeElement,foco)
 assert.match(frase(),/No se pudo actualizar/)
}
actual=cartera;await contexto.overview(true)
assert.equal(frase(),primera);assert.equal(document.activeElement,boton(filas()[1]))
''', de_la_consola(raiz, SESION))


def test_pulsar_una_fila_y_cambiar_de_sitio_durante_la_carga_no_abre_otra_ficha(tmp_path):
    raiz = proyecto(tmp_path / 'p', {'2026-06-01-a': BLOQUEO})
    _consola(tmp_path, CONSOLA + '''
const cambios={plan:()=>{state.plan='f'.repeat(16)},vista:()=>{state.view='memory'},proyecto:()=>{state.workspace='otro'}}
for(const [nombre,cambiar] of [...Object.entries(cambios),['ninguno',()=>{}]]){
 visitas.length=0;state.view='overview';state.workspace='uno'
 app.navigate=async(vista,{plan}={})=>{state.view=vista;state.plan=plan;await null;cambiar()}
 await boton(filas()[0]).events.click()
 assert.deepEqual(visitas,nombre==='ninguno'?[['tarea','T-01']]:[],nombre)
}
''', de_la_consola(raiz))


# --- Lo que ya no se exporta ----------------------------------------------------------------------------------------------------

@pytest.fixture
def retirada(tmp_path):
    """Una copia con dos planes y, después, el proyecto sin las tareas del primero."""
    raiz = proyecto(tmp_path / 'p', {'2026-06-01-a': BLOQUEO, '2026-06-02-b': BLOQUEO})
    sitio = exportar(tmp_path / 's', raiz)
    (raiz / 'docs/roadmap/2026-06-01-a/tasks.md').unlink()
    (raiz / 'docs/roadmap/2026-06-01-a/spec.md').write_text(spec('aprobada', 'A'), encoding='utf8')
    return raiz, sitio, f'plan-{id16("2026-06-01-a")}.html'


def listadas(sitio):
    return {f['ruta'] for f in json.loads((sitio / 'export-manifest.json').read_text(encoding='utf8'))['ficheros']}


def test_una_pagina_retirada_que_no_se_pudo_borrar_sigue_en_el_manifiesto_y_se_reintenta(retirada, monkeypatch, capsys):
    raiz, sitio, pagina = retirada
    borrar = type(sitio).unlink

    def ocupada(ruta, *a, **k):
        if ruta.name == pagina:
            raise PermissionError(13, 'en uso')
        return borrar(ruta, *a, **k)
    for _ in range(2):
        capsys.readouterr()
        with monkeypatch.context() as m:
            m.setattr(type(sitio), 'unlink', ocupada)
            exportar(sitio, raiz)
        aviso = next(linea for linea in capsys.readouterr().err.splitlines() if pagina in linea)
        assert 'ha cambiado' not in aviso and 'no se ha podido borrar' in aviso
        assert (sitio / pagina).exists() and pagina in listadas(sitio) and pagina not in paginas(sitio)['plan.html']
    exportar(sitio, raiz)
    assert not (sitio / pagina).exists() and pagina not in listadas(sitio) and pagina not in capsys.readouterr().err


def test_una_pagina_retirada_y_editada_sigue_listada_y_solo_se_borra_si_vuelve_a_ser_la_generada(retirada, capsys):
    raiz, sitio, pagina = retirada
    original = (sitio / pagina).read_bytes()
    (sitio / pagina).write_bytes(original + b'<!-- nota -->')
    for _ in range(2):
        capsys.readouterr()
        exportar(sitio, raiz)
        assert 'ha cambiado' in capsys.readouterr().err and (sitio / pagina).read_bytes().endswith(b'<!-- nota -->')
        assert pagina in listadas(sitio)
    (sitio / pagina).write_bytes(original)
    exportar(sitio, raiz)
    assert not (sitio / pagina).exists() and pagina not in listadas(sitio)


# --- Revisión 2: escaneado, fichero o sin mirar; no hay un cuarto caso ----------------------------------------------------------

NOMBRES = ['2025-01-01-kairos-5.0.0', '2025-01-01-con espacio', '2025-01-01-acentó.ñ', '.oculta', 'sin-fecha', 'v1.2', 'a.md', 'ÑU',
           '2025-01-01-punto.', '2025-01-01-blanco ', '2025-01-01-🙂', '~temporal', '2025-01-01_guion.bajo']


def _crear(ruta, ficheros):
    """Carpeta con ese nombre exacto; el prefijo evita que Windows quite el punto o el espacio del final."""
    base = ('\\\\?\\' if sys.platform == 'win32' else '') + str(ruta)
    os.mkdir(base)
    for nombre, texto in ficheros.items():
        with open(os.path.join(base, nombre), 'w', encoding='utf8', newline='\n') as f:
            f.write(texto)


def _enlazar(ruta, destino):
    if sys.platform == 'win32':
        import _winapi
        _winapi.CreateJunction(str(destino), str(ruta))
    else:
        os.symlink(destino, ruta, target_is_directory=True)


@pytest.mark.parametrize('tope', [1, 128], ids=['fuera-del-escaneo', 'dentro'])
@pytest.mark.parametrize('nombre', NOMBRES)
def test_una_carpeta_con_cualquier_nombre_da_su_fila_o_se_dice_que_falta(tmp_path, monkeypatch, nombre, tope):
    monkeypatch.setattr(DATOS, 'MAX_SCAN', tope)
    raiz = proyecto(tmp_path, {'2026-06-01-a': CERRADA})
    _crear(raiz / 'docs/roadmap' / nombre, BLOQUEO)
    atencion = DATOS.cartera(raiz)['atencion']
    assert NADA not in atencion['frase'] and (atencion['filas'] or iniciativas(atencion)['lectura'] == 'parcial')


@pytest.mark.parametrize('tope', [1, 128], ids=['fuera-del-escaneo', 'dentro'])
def test_una_union_o_un_enlace_a_una_carpeta_cuenta_como_sin_mirar(tmp_path, monkeypatch, tope):
    monkeypatch.setattr(DATOS, 'MAX_SCAN', tope)
    raiz = proyecto(tmp_path / 'p', {'2026-06-01-a': CERRADA})
    _crear(tmp_path / 'fuera', BLOQUEO)
    _enlazar(raiz / 'docs/roadmap/2025-01-01-v.1', tmp_path / 'fuera')
    assert not DATOS.cartera(raiz)['atencion']['completa']


def test_un_fichero_con_cualquier_nombre_no_cuenta_ni_gasta_escaneo(tmp_path, monkeypatch):
    monkeypatch.setattr(DATOS, 'MAX_SCAN', 1)
    raiz = proyecto(tmp_path, {'2026-06-01-a': CERRADA})
    for nombre in ('README', 'zz.md', '2026-07-01-acta', '2025-01-01-v.1', '.oculto', 'con espacio'):
        (raiz / 'docs/roadmap' / nombre).write_text('x', encoding='utf8')
    datos = DATOS.cartera(raiz)
    assert NADA in datos['atencion']['frase'] and datos['status'] == 'ok' and datos['recorte'] is None


def test_todo_lo_listado_es_un_fichero_o_una_carpeta_que_cuenta():
    azar = random.Random(7)
    for _ in range(300):
        nombres = list({''.join(azar.choices('ab0-_. ñ~🙂\u202e', k=azar.randint(1, 9))) for _ in range(azar.randint(0, 25))})
        ficheros = [n for n in nombres if azar.random() < .4]
        lector = SimpleNamespace(list_names=lambda *_, **__: {'status': 'ok', 'complete': True, 'names': nombres, 'files': ficheros})
        _, carpetas = DATOS._carpetas_roadmap('.', lector)
        assert sorted(carpetas + ficheros) == sorted(nombres) and carpetas == sorted(carpetas, reverse=True)


def test_con_mas_de_128_carpetas_ninguna_superficie_calla_la_que_lleva_un_punto(tmp_path):
    raiz = proyecto(tmp_path / 'p', {**cerradas(DATOS.MAX_SCAN), '2025-01-01-kairos-5.0.0': BLOQUEO})
    exportada = _datos_pagina(paginas(exportar(tmp_path / 's', raiz))['iniciativas.html'])['cartera']
    for datos in (exportada, servida(raiz), de_la_consola(raiz)):
        assert NADA not in datos['atencion']['frase'] and '1 carpeta no se ha mirado' in iniciativas(datos['atencion'])['detalle']
        assert datos['recorte']['sin_mirar'] == 1 and '1 carpeta sin mirar' in datos['recorte']['frase']


def test_el_progreso_servido_no_descarta_una_carpeta_por_su_nombre(tmp_path):
    raiz = proyecto(tmp_path, {'2026-06-01-kairos-5.0.0': BLOQUEO})
    antes = DATOS._progress_firma(raiz)
    datos = DATOS.progress_snapshot(raiz)
    assert [f['id'] for f in datos['initiatives']] == [id16('2026-06-01-kairos-5.0.0')]
    (raiz / 'docs/roadmap/2026-06-01-kairos-5.0.0/tasks.md').write_text(CERRADA['tasks.md'] + 'x', encoding='utf8')
    assert DATOS._progress_firma(raiz) != antes


# --- Revisión 2: nada se añade después de medir ----------------------------------------------------------------------------------

def _al_tope(cartera, sobra):
    """La misma cartera, de `MAX_RESPONSE_BYTES - sobra` bytes exactos."""
    cartera = {**cartera, 'relleno': ''}
    return {**cartera, 'relleno': 'x' * (DATOS.MAX_RESPONSE_BYTES - sobra - len(DATOS._encoded(cartera)))}


@pytest.mark.parametrize('sobra', [0, 1, 40, 120, 400])
def test_una_respuesta_caducada_tampoco_pasa_del_tope(tmp_path, monkeypatch, sobra):
    puerta = threading.Event()
    with servido(proyecto(tmp_path, {**cerradas(8), '2026-07-01-b': BLOQUEO})) as server:
        server._cartera = DATOS._encoded(_al_tope(json.loads(server.cartera()), sobra))
        assert len(server._cartera) == DATOS.MAX_RESPONSE_BYTES - sobra
        monkeypatch.setattr(server, '_datos', lambda: SimpleNamespace(cartera=lambda _: puerta.wait(5) and 1 / 0, cartera_firma=lambda _: ('otra',)))
        server._cartera_at -= 90
        server._cartera_built -= 90
        repitiendo = server.cartera()
        puerta.set()
        server._cartera_hilo.join(10)
        fallida = server.cartera()
    for cuerpo in (repitiendo, fallida):
        datos = json.loads(cuerpo)
        assert len(cuerpo) <= DATOS.MAX_RESPONSE_BYTES and datos['atencion']['filas'] and not datos['atencion']['completa']
        assert len(datos['iniciativas']) + (datos['recorte'] or {'omitidas': 0})['omitidas'] == 9
    assert {'status': 'recalculo_fallido'} in json.loads(fallida)['issues']


def test_la_respuesta_de_la_consola_se_mide_con_sus_sesiones(tmp_path, monkeypatch):
    raiz = proyecto(tmp_path, {**cerradas(40), '2026-07-01-b': BLOQUEO})
    real = SERVICIO.DATA.cartera
    monkeypatch.setattr(SERVICIO.DATA, 'cartera', lambda r: _al_tope({k: v for k, v in real(r).items() if k != 'paginas'}, 0))
    datos = de_la_consola(raiz, *({**SESION, 'id': f'{n:032x}', 'title': 'Sesión ' * 14} for n in range(20)))
    assert len(DATOS._encoded(datos)) <= DATOS.MAX_RESPONSE_BYTES and '21 asuntos' in datos['atencion']['frase']


# --- Revisión 2: un solo punto de limpieza ---------------------------------------------------------------------------------------

SUCIO = 'cla\u202eve\x07 \u2066de\u2069 pass\u202eword=Sup3rSecreta99'


def _textos(valor):
    if isinstance(valor, (dict, list)):
        for v in valor.values() if isinstance(valor, dict) else valor:
            yield from _textos(v)
    elif isinstance(valor, str):
        yield valor


def test_ningun_texto_de_la_portada_lleva_controles_ni_inversion(tmp_path):
    tareas = ledger('en-progreso', ('en-progreso', BLOQUEADA.format('2026-01-02').replace('clave', SUCIO).replace('equipo', SUCIO)))
    raiz = proyecto(tmp_path / 'p', {'2026-06-01-a': {'spec.md': spec('aprobada', SUCIO), 'tasks.md': tareas.replace('Tarea 1', SUCIO)},
                               '2026-06-02-b': {'spec.md': spec('borrador', SUCIO)}})
    for datos in (DATOS.cartera(raiz), servida(raiz), de_la_consola(raiz, {**SESION, 'title': SUCIO})):
        filas = datos['atencion']['filas']
        assert {'bloqueo', 'decision'} <= {f['caso'] for f in filas} and any('clave' in t for t in _textos(filas))
        assert [t for t in _textos(datos) if DATOS._CONTROLES.search(t)] == []
    assert not any('Sup3r' in html for html in paginas(exportar(tmp_path / 's', raiz)).values())


# --- Revisión 2: el recuadro de planes de la consola ------------------------------------------------------------------------------

def test_un_sondeo_fallido_de_la_consola_conserva_los_planes_y_dice_que_fallo(tmp_path):
    raiz = proyecto(tmp_path / 'p', {'2026-06-01-a': BLOQUEO})
    _consola(tmp_path, CONSOLA + '''
const texto=()=>ids['overview-content'].textContent,primero=texto()
assert.match(primero,/1 iniciativas observadas/);assert.match(primero,/0 de 1 tareas/)
for(const caida of [Object.assign(new Error(),{code:'service_unavailable'}),{status:'unavailable',complete:false,iniciativas:[],totales:{},atencion:cartera.atencion}]){
 actual=caida;await contexto.overview(true)
 assert.match(texto(),/0 de 1 tareas/);assert.match(texto(),/No se pudo actualizar: estos son los últimos planes leídos/)
 assert.doesNotMatch(texto(),/Una idea puede convertirse/)
}
actual=cartera;await contexto.overview(true);assert.equal(texto(),primero)
''', de_la_consola(raiz))


@pytest.mark.parametrize('estado, dice', [('unavailable', 'No se pudieron leer los planes'), ('calculating', 'Se están leyendo los planes')])
def test_sin_ninguna_lectura_la_consola_no_presenta_los_planes_como_vacios(tmp_path, estado, dice):
    datos = de_la_consola(proyecto(tmp_path / 'p', {'2026-06-01-a': BLOQUEO}), esperar=False)
    _consola(tmp_path, CONSOLA + f"""
assert.match(ids['overview-content'].textContent,/{dice}/)
assert.doesNotMatch(ids['overview-content'].textContent,/Una idea puede convertirse/)
""", {**datos, 'status': estado})
