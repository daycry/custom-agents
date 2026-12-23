"""cifras-del-panel T-02: lo que nadie midió es un dato ausente, no 0 horas.

La fila TOTAL de la plantilla del ledger nace como «0 / X». Un 0 de verdad se anota con su procedencia, como el resto
de medidas («0 (medido) / 3h»). Ejecutar: python -m pytest -q tests/test_dashboard_sin_medir_no_es_cero.py
"""
import importlib.util
from pathlib import Path
import re

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _modulo(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ROOT / ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


BD = _modulo('sin_medir_dashboard', 'skills/roadmap-dashboard/scripts/build_dashboard.py')
DATOS = _modulo('sin_medir_panel_data', 'skills/plugin-panel/scripts/panel_data.py')

TABLA = ('| Fase | Completadas | Total | Progreso | Humanas (real / est.) | IA (real / est.) | Supervisión (real / est.) '
         '| Tokens (real / est.) |\n|---|---|---|---|---|---|---|---|\n'
         '| **TOTAL** | **1** | **1** | **100%** | **{}** | **{}** | **{}** | **{}** |\n')


def _iniciativa(raiz, nombre, *celdas):
    carpeta = raiz / 'docs/roadmap' / nombre
    carpeta.mkdir(parents=True)
    (carpeta / 'tasks.md').write_text(
        '---\nestado: completado\n---\n\n# ' + nombre[11:] + '\n\n## Resumen de progreso\n\n' + TABLA.format(*celdas)
        + '\n## Fase 1 — Única\n\n### T-01 — Hecha\n\n- **Estado**: completado\n', encoding='utf8')


@pytest.mark.parametrize(('celda', 'real'), [
    ('0 / 10h', None), ('0h / 10h', None), ('0,0 / 10h', None), ('0 / 48,96', None), ('— / 10h', None),
    ('0 (sin medir) / 10h', None), ('0 (pendiente) / 10h', None), ('0min / 10h', None), ('0 (no medido) / 10h', None),
    ('0 (estimado) / 10h', None), ('3-5 / 10h', None), ('2 + 1 / 10h', None), ('4 h aprox. / 10h', None),
    ('0 (medido) / 10h', 0.0), ('0 h (medido) / 10h', 0.0), ('0,5 / 10h', 0.5), ('~3h (estimado) / 10h', 3.0), ('0,07 (medido, iniciativa) / 10h', 0.07),
])
def test_un_cero_sin_procedencia_es_la_plantilla_y_uno_anotado_es_un_dato(celda, real):
    leido = BD.parse_progress_totals(TABLA.format(celda, celda, celda, '— / 1k'))
    assert {k: v[0] for k, v in leido.items()} == dict(dict.fromkeys(('humanas', 'ia', 'supervision'), real), tokens=None)
    assert all(v[1] for v in leido.values())                       # la estimación se conserva


@pytest.mark.parametrize(('celda', 'tokens'), [
    ('80k / 1.248.000', (80000.0, 1248000.0)), ('2.073k / 4M', (2073000.0, 4000000.0)), ('1,5M / 70k', (1500000.0, 70000.0)),
    ('0 / 24.7M in + 2470k out', (None, None)), ('~81M+ / 545k', (None, 545000.0)),
    ('0,70 / 32,01 M', (None, 32010000.0)), ('5h / 545k', (None, 545000.0)),
    ('0 / 48,96M', (None, 48960000.0)), ('0k (medido) / 1k', (0.0, 1000.0)),
])
def test_los_tokens_solo_se_leen_si_son_una_cifra_unica(celda, tokens):
    assert BD.parse_progress_totals(TABLA.format('0 / 1h', '0 / 1h', '0 / 1h', celda))['tokens'] == tokens


def test_el_total_es_la_fila_total_del_resumen_y_no_otra_que_la_mencione():
    texto = TABLA.format('0 / 47h', '1,30 (est.) / 4h', '0 / 1h', '0 / 1k') + (
        '\n| 3 | Important | el **total** no cuadra | 3 días | 7 |\n'
        '| 4 | Minor | Resumen de progreso: humanas e IA de la Fase 3 | tokens |\n| **Total** | 9 | 9 | 9 |\n')
    assert BD.parse_progress_totals(texto)['ia'] == (1.3, 4.0)


def test_la_desviacion_sale_de_las_horas_que_ensena_la_fila_o_no_sale(tmp_path):
    _iniciativa(tmp_path, '2026-04-01-sin-estimar', '5 / 8h', '3 / —', '1 / 1h', '1k / 2k')
    _, filas = _informe(tmp_path)
    assert filas['sin-estimar'][:2] == ['4 / —h', '—'] and filas['TOTAL'][:2] == ['—/—h', '—']


def _informe(raiz):
    texto = BD.render_metrics_md(BD.scan(str(raiz / 'docs/roadmap')), 'docs/roadmap')
    filas = {}
    for linea in texto.splitlines():
        celdas = [re.sub(r'\*', '', c).strip() for c in linea.strip('|').split('|')]
        if linea.startswith('|') and len(celdas) == 5:
            filas[celdas[0]] = celdas[1:]
    return texto, filas


def test_lo_que_no_se_midio_sale_sin_medida_y_fuera_de_totales_y_desviaciones(tmp_path):
    _iniciativa(tmp_path, '2026-04-01-sin-medir', '0 / 40h', '0 / 10h', '0 / 2h', '0 / 300k')
    _iniciativa(tmp_path, '2026-04-02-medida', '5 / 8h', '3 / 2h', '1 / 1h', '80k / 100k')
    _, filas = _informe(tmp_path)
    assert filas['sin-medir'] == ['— / 12h', '—', '— / 40h', '— / 300000']
    assert filas['medida'] == ['4 / 3h', '+33%', '5 / 8h', '80000 / 100000']
    assert filas['TOTAL'] == ['4/3h', '+33%', '5/8h', '80000/100000']


def test_la_desviacion_solo_compara_las_categorias_medidas(tmp_path):
    _iniciativa(tmp_path, '2026-04-01-a-medias', '0 / 40h', '3 (medido) / 2h', '0 / 10h', '— / 300k')
    texto, filas = _informe(tmp_path)
    assert filas['a-medias'][:2] == ['3 / 2h', '+50%'] and filas['TOTAL'][:2] == ['3/2h', '+50%']
    assert 'sin medida' in texto                                   # el informe dice qué deja fuera


def test_un_cero_anotado_por_una_persona_si_entra_en_la_desviacion(tmp_path):
    _iniciativa(tmp_path, '2026-04-01-cero', '0 (medido) / 4h', '0 (medido) / 2h', '— / 1h', '— / 1k')
    _, filas = _informe(tmp_path)
    assert filas['cero'][:3] == ['0 / 2h', '-100%', '0 / 4h'] and filas['TOTAL'][:2] == ['0/2h', '-100%']


def test_el_panel_dice_sin_datos_en_las_horas_que_nadie_midio(tmp_path):
    _iniciativa(tmp_path, '2026-04-01-sin-medir', '0 / 40h', '0 / 10h', '0 / 2h', '0 / 300k')
    fila = DATOS.cartera(tmp_path)['iniciativas'][0]
    assert fila['horas'] == {'real': None, 'est': 12.0, 'humanas': {'real': None, 'est': 40.0}}


def test_el_panel_y_el_informe_comparan_las_mismas_horas_si_falta_una_medida(tmp_path):
    _iniciativa(tmp_path, '2026-04-01-a-medias', '— / 40h', '3 (medido) / 2h', '0 / 10h', '— / 300k')
    horas = DATOS.cartera(tmp_path)['iniciativas'][0]['horas']
    assert (horas['real'], horas['est']) == (3.0, 2.0)
    assert _informe(tmp_path)[1]['a-medias'][0] == '3 / 2h'
