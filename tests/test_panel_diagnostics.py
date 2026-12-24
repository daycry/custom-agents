"""Opt-in doctor snapshots never become live hook execution evidence."""
import datetime as dt
import hashlib
import importlib.util
import json
from pathlib import Path
import re

import pytest

from panel_render import pagina

ROOT = Path(__file__).resolve().parents[1]


def test_plugin_catalog_index_retains_optional_diagnostic_flag():
    index = load('diagnostic_hint_index', 'agent-kits/shared/skill-index.py')
    command = (ROOT/'commands/plugin-catalog.md').read_text(encoding='utf8')
    hint = re.search(r'^argument-hint: (.*)$', command, re.M).group(1)
    assert index.hint_corto(hint) == ('[--serve] [--workspaces registro.json | --project raíz] '
                                    '[--port PUERTO] [--export carpeta | --json] [--with-catalog] '
                                    '[--diagnostics-report informe.json]')


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT/relative)
    result = importlib.util.module_from_spec(spec); spec.loader.exec_module(result)
    return result


@pytest.fixture
def panel():
    return load('panel_diagnostics', 'skills/plugin-panel/scripts/build_panel.py')


@pytest.fixture
def report(tmp_path):
    project = tmp_path/'project'; project.mkdir()
    helper = load('panel_report_fixture', 'agent-kits/shared/diagnostic-report.py')
    source = {'proyecto': str(project), 'bloques': [{'clave': 'plugin', 'titulo': 'PRIVATE', 'lineas': [
        {'estado': 'error', 'que': 'registro en Codex', 'detalle': 'SECRET', 'arreglo': 'PRIVATE COMMAND'},
        {'estado': 'info', 'que': 'PRIVATE', 'detalle': 'SECRET', 'arreglo': ''}]}],
        'acciones_prioritarias': {'acciones': [{'bloque': 'plugin', 'linea': 1}]}}
    value = helper.project(source, checked_at=dt.datetime.now(dt.timezone.utc)-dt.timedelta(seconds=2))
    path = tmp_path/'report.json'; path.write_text(json.dumps(value), encoding='utf8')
    return project, path, value


def inventory(panel, root, project=None, path=None):
    root.mkdir(parents=True, exist_ok=True)
    return panel.build_inventory(root, project=project, include_user=False, diagnostics_report=path)


def test_no_report_means_unknown_without_importing_checker(panel, tmp_path, monkeypatch):
    monkeypatch.setattr(panel, '_load_shared', lambda name: pytest.fail('Implicit diagnostics import'))
    data = inventory(panel, tmp_path)
    assert data['diagnostics'] == {'status': 'not_provided'}
    assert 'Sin informe' in pagina(panel, data, 'diagnostico')


def test_explicit_file_is_bound_hashed_and_never_runs_doctor(panel, tmp_path, report, monkeypatch):
    project, path, value = report
    import subprocess
    monkeypatch.setattr(subprocess, 'run', lambda *a, **k: pytest.fail('Diagnostics executed a subprocess'))
    before = {p.relative_to(tmp_path): p.read_bytes() for p in tmp_path.rglob('*') if p.is_file()}
    data = inventory(panel, tmp_path/'empty-bundle', project, path)
    assert data['diagnostics']['status'] == 'accepted'
    assert data['diagnostics']['report'] == value
    assert data['diagnostics']['source_sha256'] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert {p.relative_to(tmp_path): p.read_bytes() for p in tmp_path.rglob('*') if p.is_file()} == before


@pytest.mark.parametrize('project,status', [(None, 'scope_unbound'), ('another-project', 'scope_mismatch')])
def test_scope_failure_does_not_adopt_report(panel, tmp_path, report, project, status):
    _, path, _ = report
    if project is not None:
        project = tmp_path/project
    result = inventory(panel, tmp_path, project, path)['diagnostics']
    assert result['status'] == status and 'report' not in result


@pytest.mark.parametrize('text,status', [('not-json', 'incompatible'), ('{}', 'incompatible'),
                                      ('{"version":1,"version":1}', 'incompatible'),
                                      ('[NaN]', 'incompatible'), ('x'*65537, 'too_large')],
                         ids=['not-json', 'empty', 'duplicate-key', 'nan', 'oversized'])
def test_rejected_input_retains_catalog_without_echoing_payload(panel, tmp_path, text, status):
    path = tmp_path/'report.json'; path.write_text(text, encoding='utf8')
    result = inventory(panel, tmp_path, path=path)
    assert result['diagnostics']['status'] == status
    assert 'report' not in result['diagnostics'] and text not in result['warnings']


def test_absent_file_is_distinct(panel, tmp_path):
    assert inventory(panel, tmp_path, path=tmp_path/'absent.json')['diagnostics']['status'] == 'not_found'


def test_unknown_reader_is_explicit(panel, tmp_path, monkeypatch):
    monkeypatch.setattr(panel, '_load_shared', lambda name: (_ for _ in ()).throw(FileNotFoundError('PRIVATE')))
    result = inventory(panel, tmp_path, path=tmp_path/'report.json')
    assert result['diagnostics']['status'] == 'reader_unavailable'
    assert 'PRIVATE' not in json.dumps(result)


def test_invalid_encoding_is_not_absence(panel, tmp_path):
    path = tmp_path/'report.json'; path.write_bytes(b'\xff')
    assert inventory(panel, tmp_path, path=path)['diagnostics']['status'] == 'invalid_encoding'


def test_bom_digest_identifies_decoded_text(panel, tmp_path, report):
    project, path, value = report
    text = json.dumps(value, ensure_ascii=False)
    path.write_bytes(b'\xef\xbb\xbf' + text.encode('utf8'))
    result = inventory(panel, tmp_path/'bundle', project, path)['diagnostics']
    assert result['status'] == 'accepted'
    assert result['digest_method'] == 'decoded-utf8-text'
    assert result['source_sha256'] == hashlib.sha256(text.encode('utf8')).hexdigest()
    assert result['source_sha256'] != hashlib.sha256(path.read_bytes()).hexdigest()


def test_deep_json_is_rejected_without_recursion_error(panel, tmp_path):
    path = tmp_path/'report.json'
    path.write_text('[' * 2000 + '0' + ']' * 2000, encoding='utf8')
    result = inventory(panel, tmp_path/'bundle', path=path)
    assert result['diagnostics']['status'] == 'incompatible'
    assert 'report' not in result['diagnostics']


def test_report_directory_is_not_read_as_data(panel, tmp_path):
    path = tmp_path/'report.json'; path.mkdir()
    result = inventory(panel, tmp_path/'bundle', path=path)['diagnostics']
    assert result['status'] == 'not_regular' and 'report' not in result


def test_future_report_has_no_results_or_recommendations(panel, tmp_path, report):
    project, path, value = report
    value['checked_at'] = '9999-01-01T00:00:00Z'
    path.write_text(json.dumps(value), encoding='utf8')
    data = inventory(panel, tmp_path/'bundle', project, path)
    assert data['diagnostics']['status'] == 'future_timestamp'
    page = pagina(panel, data, 'diagnostico')
    assert 'id="diagnostic-plugin-1"' not in page
    assert 'id="diagnostic-state"' not in page


def test_partial_report_keeps_prefix_counts_without_priorities(panel, tmp_path, report):
    project, path, value = report
    value['complete'] = False; value['priorities'] = []
    path.write_text(json.dumps(value), encoding='utf8')
    data = inventory(panel, tmp_path/'bundle', project, path)
    assert data['diagnostics']['status'] == 'incomplete'
    assert data['diagnostics']['report']['summary'] == {'ok': 0, 'aviso': 0, 'error': 1, 'info': 1}
    page = pagina(panel, data, 'diagnostico')
    assert 'id="diagnostic-plugin-1"' in page
    assert 'href="#diagnostic-plugin-1"' not in page


def test_old_snapshot_and_current_hook_unknown_states_remain_separate(panel, tmp_path, report):
    project, path, value = report
    value['checked_at'] = '2026-01-01T00:00:00Z'; path.write_text(json.dumps(value), encoding='utf8')
    hooks = tmp_path/'bundle/hooks'; hooks.mkdir(parents=True)
    (hooks/'hooks.json').write_text(json.dumps({'hooks': {'SessionEnd': [{'hooks': [
        {'type': 'command', 'command': 'unrecognized', 'timeout': 3}]}]}}), encoding='utf8')
    data = inventory(panel, tmp_path/'bundle', project, path)
    assert data['diagnostics']['age_status'] == 'old_snapshot'
    assert data['hooks'][0]['load_status'] == data['hooks'][0]['execution_status'] == 'unknown'


def test_render_shows_source_scope_and_safe_recommendation(panel, tmp_path, report):
    project, path, _ = report
    data = inventory(panel, tmp_path, project, path)
    page = pagina(panel, data, 'diagnostico')
    for expected in ('id="diagnostics"', 'id="diagnostic-state"',
                     'id="diagnostic-plugin-1"', 'registro en Codex', '/doctor',
                     'no acredita carga ni ejecución', data['diagnostics']['source_sha256']):
        assert expected in page
    assert 'PRIVATE' not in page and 'SECRET' not in page and str(project) not in page


MENSAJES = {'not_provided': 'Sin informe', 'scope_unbound': 'Falta un proyecto explícito',
            'scope_mismatch': 'pertenece a otra ruta de proyecto', 'future_timestamp': 'en el futuro',
            'incompatible': 'no cumple el contrato portable', 'not_found': 'no existe',
            'too_large': 'supera el límite de lectura', 'invalid_encoding': 'UTF-8 válida'}


@pytest.mark.parametrize('estado', sorted(MENSAJES))
def test_la_pagina_diagnostico_conserva_cada_rechazo_con_su_mensaje(panel, tmp_path, estado):
    """T-10: mismos rechazos que antes («sin informe», otro proyecto, otro formato) en `diagnostico.html`."""
    data = inventory(panel, tmp_path)
    data['diagnostics'] = {'status': estado}
    page = pagina(panel, data, 'diagnostico')
    assert MENSAJES[estado] in page and 'id="diagnostic-state"' not in page
    assert '<h1>Diagnóstico</h1>' in page and 'id="diagnostics"' in page
    assert 'Los datos del catálogo permanecen independientes' in page


def test_el_catalogo_ya_no_lleva_el_diagnostico(panel, tmp_path):
    data = inventory(panel, tmp_path)
    assert 'id="diagnostics"' not in pagina(panel, data, 'catalogo')


def test_renderizar_la_pagina_no_ejecuta_doctor_ni_busca_informes(panel, tmp_path, report, monkeypatch):
    project, path, _ = report
    data = inventory(panel, tmp_path / 'bundle', project, path)
    import subprocess
    monkeypatch.setattr(subprocess, 'run', lambda *a, **k: pytest.fail('el panel ejecutó un subproceso'))
    monkeypatch.setattr(subprocess, 'Popen', lambda *a, **k: pytest.fail('el panel lanzó un proceso'))
    monkeypatch.setattr(panel, '_diagnostics', lambda *a, **k: pytest.fail('el panel buscó un informe por su cuenta'))
    page = pagina(panel, data, 'diagnostico')
    assert 'Instantánea' in page and 'registro en Codex' in page


def test_la_pagina_carga_su_script_de_filtros_como_fichero(panel, tmp_path, report):
    project, path, _ = report
    page = pagina(panel, inventory(panel, tmp_path, project, path), 'diagnostico')
    assert re.findall(r'<script src="([^"]+)"', page)[-1] == 'assets/page-diagnostico.js'
    assert '<script>' not in page


def test_los_filtros_de_diagnostico_ocultan_filas_y_bloques(tmp_path):
    import shutil, subprocess
    node = shutil.which('node')
    if not node:
        pytest.skip('Node no disponible para el arnés de page-diagnostico.js')
    js = ROOT / 'skills/plugin-panel/assets/page-diagnostico.js'
    programa = r"""
const assert = require('node:assert/strict');
global.window = global;
const fila = (estado, texto) => ({ dataset: { state: estado }, textContent: texto, hidden: false });
const f1 = fila('error', 'registro en Codex'), f2 = fila('info', 'otra cosa');
const bloque = (filas) => ({ hidden: false, querySelectorAll() { return filas; }, closest() { return null; } });
const b1 = bloque([f1]), b2 = bloque([f2]);
const ctl = { value: 'all', handlers: {}, addEventListener(t, f) { this.handlers[t] = f; } };
const buscar = { value: '', handlers: {}, addEventListener(t, f) { this.handlers[t] = f; } };
const resultado = { textContent: '' };
const ids = { 'diagnostic-state': ctl, 'diagnostic-search': buscar, 'diagnostic-results': resultado };
global.document = { getElementById: (id) => ids[id] || null, querySelectorAll: () => [b1, b2], addEventListener() {} };
global.addEventListener = () => {};
require(JS);
global.PanelDiagnostico.iniciar();
assert.equal(resultado.textContent, '2 comprobaciones coincidentes');
ctl.value = 'error'; ctl.handlers.change();
assert.equal(f2.hidden, true); assert.equal(b2.hidden, true); assert.equal(b1.hidden, false);
assert.equal(resultado.textContent, '1 comprobaciones coincidentes');
ctl.value = 'all'; buscar.value = 'codex'; buscar.handlers.input();
assert.equal(f1.hidden, false); assert.equal(f2.hidden, true);
""".replace('JS', json.dumps(str(js)))
    fuente = tmp_path / 'diag.cjs'
    fuente.write_text(programa, encoding='utf8')
    r = subprocess.run([node, str(fuente)], capture_output=True, text=True, encoding='utf8', errors='replace', timeout=15)
    assert r.returncode == 0, r.stdout + r.stderr


# --- T-37: veredicto en texto, fecha, alcance y resumen (CA-30, CA-31) --------------------------------------

COMANDO = 'python3 "$DOC" --panel-json --root <proyecto> > informe.json'


def _filas(page):
    return re.findall(r'<li class="diagnostic-row"[^>]*>.*?</li>', page, re.S)


def test_cada_fila_lleva_veredicto_en_texto_con_su_icono_fecha_y_alcance(panel, tmp_path, report):
    project, path, value = report
    page = pagina(panel, inventory(panel, tmp_path, project, path), 'diagnostico')
    filas = _filas(page)
    assert len(filas) == 2
    error = filas[0]
    assert 'data-state="error"' in error and '<span aria-hidden="true">❌</span> error' in error
    assert 'diagnostic-verdict' in error
    assert value['checked_at'] in error and 'Alcance: proyecto indicado' in error
    info = filas[1]
    assert 'data-state="info"' in info and '<span aria-hidden="true">ℹ️</span> info</span>' in info


@pytest.mark.parametrize('estado,icono,texto', [('ok', '✅', 'OK'), ('aviso', '⚠️', 'aviso'), ('error', '❌', 'error')])
def test_los_tres_veredictos_llevan_icono_y_palabra(panel, tmp_path, report, estado, icono, texto):
    project, path, value = report
    value['blocks'] = [{'id': 'plugin', 'rows': [{'state': estado, 'label': 'registro en Codex'}]}]
    value['summary'] = {'ok': 0, 'aviso': 0, 'error': 0, 'info': 0}; value['summary'][estado] = 1
    value['priorities'] = []
    path.write_text(json.dumps(value), encoding='utf8')
    page = pagina(panel, inventory(panel, tmp_path, project, path), 'diagnostico')
    assert '<span aria-hidden="true">%s</span> %s</span>' % (icono, texto) in _filas(page)[0]


def test_el_resumen_muestra_los_tres_contadores_con_texto(panel, tmp_path, report):
    project, path, value = report
    value['blocks'] = [{'id': 'plugin', 'rows': [{'state': 'ok', 'label': ''}, {'state': 'ok', 'label': ''},
                                                 {'state': 'aviso', 'label': ''}, {'state': 'error', 'label': ''}]}]
    value['summary'] = {'ok': 2, 'aviso': 1, 'error': 1, 'info': 0}; value['priorities'] = []
    path.write_text(json.dumps(value), encoding='utf8')
    page = pagina(panel, inventory(panel, tmp_path, project, path), 'diagnostico')
    resumen = re.search(r'<ul id="diagnostic-summary".*?</ul>', page, re.S).group(0)
    assert 'aria-label="Resumen de veredictos"' in resumen
    for esperado in ('OK: 2', 'aviso: 1', 'error: 1'):
        assert esperado in re.sub(r'<[^>]+>', '', resumen)


@pytest.mark.parametrize('estado,motivo', [('not_provided', 'Sin informe'), ('scope_mismatch', 'otra ruta de proyecto'),
                                           ('incompatible', 'contrato portable'), ('not_found', 'no existe'),
                                           ('scope_unbound', 'proyecto explícito')])
def test_sin_informe_o_rechazado_da_el_motivo_y_el_comando_exacto(panel, tmp_path, estado, motivo):
    data = inventory(panel, tmp_path)
    data['diagnostics'] = {'status': estado}
    page = pagina(panel, data, 'diagnostico')
    assert motivo in page and 'id="diagnostic-command"' in page
    assert html_escape(COMANDO) in page and '--diagnostics-report informe.json --project &lt;proyecto&gt;' in page
    assert 'id="diagnostic-summary"' not in page and not _filas(page)


def html_escape(texto):
    import html
    return html.escape(texto, quote=False)


def test_el_comando_no_filtra_la_ruta_real_del_proyecto(panel, tmp_path, report):
    project, path, _ = report
    data = inventory(panel, tmp_path, tmp_path/'otro', path)
    page = pagina(panel, data, 'diagnostico')
    assert data['diagnostics']['status'] == 'scope_mismatch' and str(tmp_path) not in page


def test_el_js_de_diagnostico_no_toca_la_red_ni_inserta_html():
    fuente = (ROOT/'skills/plugin-panel/assets/page-diagnostico.js').read_text(encoding='utf8')
    assert not re.search(r'innerHTML|outerHTML|insertAdjacentHTML|eval\(|fetch\(|XMLHttpRequest|WebSocket', fuente)
