"""panel-para-decidir T-04: la copia exportada lleva solo lo que se puede compartir y nunca enlaza a una página vacía.

Exporta proyectos sintéticos con la orden real y mira la carpeta que sale: menú, enlaces, ficheros y lo que se borra al
exportar de nuevo. El panel servido se levanta de verdad para comprobar que conserva sus páginas.
Ejecutar: python -m pytest -q tests/test_panel_exporta_solo_lo_compartible.py
"""
import contextlib
import hashlib
import json
import re
import threading

import pytest

from test_panel_cuenta_solo_el_trabajo_pendiente import PLAN, SPEC, _ledger
from test_panel_iniciativas_ui import _correr as _correr_iniciativas, _exportado as _exportado_iniciativas
from test_panel_plan_ui import BUNDLE, _correr as _correr_plan, _datos_pagina, id16
from test_panel_portada_dice_que_necesita_tu_atencion import BUILD, DATOS, proyecto
from test_panel_server import request

SIN_PLAN, CON_PLAN, SOLO_SPEC = '2026-07-01-rapida', '2026-07-02-planificada', '2026-07-03-idea'
INICIATIVAS = {
    SIN_PLAN: {'tasks.md': _ledger('en-progreso', 'completado', 'en-progreso')},
    CON_PLAN: {'spec.md': SPEC.format('aprobada'), 'improvement-plan.md': PLAN, 'tasks.md': _ledger('en-progreso', 'borrador')},
    SOLO_SPEC: {'spec.md': SPEC.format('aprobada')},
}
ADR = '---\nestado: aceptada\nfecha: 2026-07-01\n---\n\n# ADR-001 — Una decisión\n\nTexto.\n'


@pytest.fixture
def con_iniciativas(tmp_path):
    return proyecto(tmp_path / 'p', INICIATIVAS)


@contextlib.contextmanager
def servido(raiz):
    serve = BUILD._load_server()
    server = serve.create_server(raiz, BUILD.build_inventory(BUNDLE, project=None))
    hilo = threading.Thread(target=server.serve_forever, daemon=True); hilo.start()
    try:
        yield server
    finally:
        server.shutdown(); server.server_close(); hilo.join(timeout=5)


def exportar(destino, raiz=None, *extra):
    argumentos = ['--project', str(raiz)] if raiz else []
    assert BUILD.main(['--root', str(BUNDLE), *argumentos, '--export', str(destino), *extra]) == 0
    return destino


def paginas(sitio):
    return {p.name: p.read_text(encoding='utf8') for p in sitio.glob('*.html')}


def menu(html):
    return re.findall(r'<a href="([^"]+)"', re.search(r'<nav id="panel-nav".*?</nav>', html, re.S).group(0))


def enlaces_rotos(sitio):
    rotos = set()
    for nombre, html in paginas(sitio).items():
        for destino in re.findall(r'(?:href|src)="([^"#:,]+)(?:#[^"]*)?"', html):
            if not (sitio / destino).is_file():
                rotos.add((nombre, destino))
    return rotos


def con_memoria(raiz):
    (raiz / 'docs/knowledge/adr').mkdir(parents=True)
    (raiz / 'docs/knowledge/adr/ADR-001-decision.md').write_text(ADR, encoding='utf8')
    return raiz


# --- El menú ----------------------------------------------------------------------------------------------------------

def test_el_menu_tiene_tres_entradas_y_memoria_solo_si_la_hay(tmp_path, con_iniciativas):
    sin = exportar(tmp_path / 'sin', con_iniciativas)
    esperado = ['index.html', 'iniciativas.html', 'plan.html']
    for nombre, html in paginas(sin).items():
        assert menu(html) == esperado, nombre
    assert set(paginas(sin)) == {*esperado, f'plan-{id16(SIN_PLAN)}.html', f'plan-{id16(CON_PLAN)}.html'}
    con = exportar(tmp_path / 'con', con_memoria(con_iniciativas))
    assert menu(paginas(con)['index.html']) == [*esperado, 'memoria.html']
    assert not enlaces_rotos(sin) and not enlaces_rotos(con)


def test_una_pagina_que_no_puede_tener_datos_no_sale_ni_se_enlaza(tmp_path):
    vacio = exportar(tmp_path / 'vacio', proyecto(tmp_path / 'p', {}))
    solo_spec = exportar(tmp_path / 'spec', proyecto(tmp_path / 'q', {SOLO_SPEC: INICIATIVAS[SOLO_SPEC]}))
    sin_proyecto = exportar(tmp_path / 'nada')
    assert set(paginas(vacio)) == set(paginas(sin_proyecto)) == {'index.html'}
    assert menu(paginas(solo_spec)['index.html']) == ['index.html', 'iniciativas.html']
    for sitio in (vacio, solo_spec, sin_proyecto):
        assert not enlaces_rotos(sitio)


def test_el_catalogo_y_el_diagnostico_salen_solo_si_se_piden_y_el_menu_no_crece(tmp_path, con_iniciativas):
    informe = tmp_path / 'informe.json'
    informe.write_text('{}', encoding='utf8')
    sitio = exportar(tmp_path / 's', con_memoria(con_iniciativas), '--with-catalog', '--diagnostics-report', str(informe))
    hechas = paginas(sitio)
    assert {'catalogo.html', 'diagnostico.html'} <= set(hechas) and 'agentes.html' not in hechas
    for html in hechas.values():
        assert menu(html) == ['index.html', 'iniciativas.html', 'plan.html', 'memoria.html']
    assert 'href="catalogo.html"' in hechas['index.html'] and 'href="diagnostico.html"' in hechas['index.html']
    assert not enlaces_rotos(sitio)
    assert 'inventario' in _datos_pagina(hechas['catalogo.html'])


# --- Las iniciativas sin plan --------------------------------------------------------------------------------------------

def test_una_iniciativa_con_tareas_y_sin_plan_se_abre_y_ensena_sus_tareas(tmp_path, con_iniciativas):
    sitio = exportar(tmp_path / 's', con_iniciativas)
    ident = id16(SIN_PLAN)
    html = paginas(sitio)[f'plan-{ident}.html']
    datos = _datos_pagina(html)
    assert [t['id'] for t in datos['plan']['tareas']] == ['T-01', 'T-02'] and set(datos['detalles']) == {'T-01', 'T-02'}
    assert 'evisión del plan' not in html, 'sin plan no hay plan que revisar'
    assert f'href="plan-{ident}.html"' in paginas(sitio)['plan.html']
    _correr_plan(tmp_path, '''
assert.equal(walk(ids['kanban-plan'],n=>n.tagName==='article').length,2);
''', datos_pagina=datos)
    _correr_iniciativas(tmp_path, f'''
const enlaces=walk(ids['kanban-iniciativas'],n=>n.tagName==='a').map(n=>n.attrs.href).sort();
assert.deepEqual(enlaces,{json.dumps(sorted([f'plan-{ident}.html', f'plan-{id16(CON_PLAN)}.html']))});
''', datos=_exportado_iniciativas(DATOS.cartera(con_iniciativas)))


def test_el_panel_servido_abre_las_iniciativas_sin_plan_y_conserva_sus_siete_paginas(con_iniciativas):
    nuevas = '2026-07-04-posterior'
    with servido(con_iniciativas) as server:
        for nombre in ('index', 'iniciativas', 'plan', 'agentes', 'memoria', 'catalogo', 'diagnostico'):
            estado, _, cuerpo = request(server, nombre + '.html')
            assert estado == 200 and len(menu(cuerpo.decode('utf8'))) == 7, nombre
        assert request(server, f'plan-{id16(SIN_PLAN)}.html')[0] == 200
        assert json.loads(request(server, f'api/plan-{id16(SIN_PLAN)}')[2])['resumen']['total'] == 2
        assert request(server, f'plan-{id16(SOLO_SPEC)}.html')[0] == 404
        (con_iniciativas / 'docs/roadmap' / nuevas).mkdir()
        (con_iniciativas / 'docs/roadmap' / nuevas / 'tasks.md').write_text(_ledger('en-progreso', 'borrador'), encoding='utf8')
        assert request(server, f'plan-{id16(nuevas)}.html')[0] == 200, 'también la que se crea después de arrancar'


# --- La biblioteca de gráficos -------------------------------------------------------------------------------------------

def test_la_biblioteca_de_graficos_va_solo_donde_hay_un_grafico(tmp_path, con_iniciativas):
    sitio = exportar(tmp_path / 's', con_memoria(con_iniciativas), '--with-catalog')
    con = {n for n, html in paginas(sitio).items() if 'chart.umd.min.js' in html}
    con_grafico = {n for n, html in paginas(sitio).items() if re.search(r'id="grafico-', html)}
    assert con == con_grafico and {'index.html', 'plan.html'}.isdisjoint(con) and 'iniciativas.html' in con
    vacio = exportar(tmp_path / 'vacio', proyecto(tmp_path / 'q', {}))
    assert not (vacio / 'vendor').exists(), 'sin ningún gráfico no se copia'


def test_no_se_copia_ningun_script_que_ninguna_pagina_use(tmp_path, con_iniciativas):
    sitio = exportar(tmp_path / 's', con_iniciativas)
    usados = {s for html in paginas(sitio).values() for s in re.findall(r'src="([^"]+)"', html)}
    copiados = {p.relative_to(sitio).as_posix() for p in sitio.rglob('*.js') if p.is_file()}
    assert copiados == usados


# --- Exportar otra vez --------------------------------------------------------------------------------------------------

def test_exportar_sobre_una_copia_antigua_retira_lo_suyo_y_conserva_lo_ajeno(tmp_path, con_iniciativas, capsys):
    sitio = exportar(tmp_path / 's', con_memoria(con_iniciativas), '--with-catalog')
    (sitio / 'notas.html').write_text('<p>mías</p>', encoding='utf8')
    (sitio / 'assets/mio.js').write_text('// mío', encoding='utf8')
    editada = (sitio / 'memoria.html').read_text(encoding='utf8') + '<!-- anotación -->'
    (sitio / 'memoria.html').write_text(editada, encoding='utf8')
    (con_iniciativas / 'docs/knowledge/adr/ADR-001-decision.md').unlink()
    capsys.readouterr()
    exportar(sitio, con_iniciativas)
    aviso = capsys.readouterr().err
    assert not (sitio / 'catalogo.html').exists() and not (sitio / 'assets/page-catalogo.js').exists()
    assert (sitio / 'notas.html').exists() and (sitio / 'assets/mio.js').exists()
    assert (sitio / 'memoria.html').read_text(encoding='utf8') == editada, 'cambiada a mano: no se borra'
    assert 'memoria.html' in aviso and 'notas.html' not in aviso
    for nombre, html in paginas(sitio).items():
        if nombre not in ('notas.html', 'memoria.html'):
            assert not {'catalogo.html', 'memoria.html', 'notas.html'} & set(re.findall(r'href="([^"#]+)', html)), nombre
    capsys.readouterr()
    exportar(sitio, con_iniciativas)
    assert (sitio / 'memoria.html').exists() and (sitio / 'notas.html').exists()


def test_una_iniciativa_retirada_se_lleva_su_pagina(tmp_path, con_iniciativas):
    sitio = exportar(tmp_path / 's', con_iniciativas)
    assert f'plan-{id16(SIN_PLAN)}.html' in paginas(sitio)
    (con_iniciativas / 'docs/roadmap' / SIN_PLAN / 'tasks.md').unlink()
    exportar(sitio, con_iniciativas)
    assert f'plan-{id16(SIN_PLAN)}.html' not in paginas(sitio) and f'plan-{id16(CON_PLAN)}.html' in paginas(sitio)
    assert not enlaces_rotos(sitio)


def test_una_copia_de_la_version_de_siete_paginas_se_queda_solo_con_las_de_ahora(tmp_path, con_iniciativas):
    """La carpeta que dejó una versión anterior: páginas y ficheros que hoy no se generan, listados en su manifiesto."""
    sitio = exportar(tmp_path / 's', con_iniciativas)
    manifiesto = json.loads((sitio / 'export-manifest.json').read_text(encoding='utf8'))
    antiguas = {'agentes.html', 'diagnostico.html', 'catalogo.html', 'assets/page-antigua.js'}
    for rel in antiguas:
        contenido = f'<!doctype html><!-- {rel} -->'.encode()
        (sitio / rel).write_bytes(contenido)
        manifiesto['ficheros'].append({'ruta': rel, 'sha256': hashlib.sha256(contenido).hexdigest(), 'bytes': len(contenido)})
    (sitio / 'export-manifest.json').write_text(json.dumps(manifiesto), encoding='utf8')
    exportar(sitio, con_iniciativas)
    assert not [rel for rel in antiguas if (sitio / rel).exists()]
    assert not enlaces_rotos(sitio)
    assert {f['ruta'] for f in json.loads((sitio / 'export-manifest.json').read_text(encoding='utf8'))['ficheros']} == {
        p.relative_to(sitio).as_posix() for p in sitio.rglob('*') if p.is_file() and p.name != 'export-manifest.json'}
