"""cifras-del-panel fix1: para cualquier ledger, cartera, plan y progreso dan la misma cifra, o el progreso dice que no lo leyó.

Ejecutar: python -m pytest -q tests/test_panel_misma_cifra_o_sin_cifra.py
"""
import importlib.util
from pathlib import Path
import random

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _modulo(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ROOT / ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


LINT = _modulo('misma_ledger_lint', 'agent-kits/shared/ledger-lint.py')
RONDAS = _modulo('misma_rondas', 'agent-kits/shared/test_ledger_lint.py')
DATOS = _modulo('misma_panel_data', 'skills/plugin-panel/scripts/panel_data.py')

ESTADOS = ('borrador', 'en-progreso', 'en-revision', 'completado', 'cancelado')
RELLENO = 'relleno ' * 127 + '\n'                       # 1 KiB


def _ledger(estado, estados, extra='', kib=0):
    """Ledger cuya tabla de cabecera cuenta las canceladas en el total, como la escriben las personas."""
    hechas = list(estados).count('completado')
    tabla = ('## Resumen de progreso\n\n| Fase | Completadas | Total | Progreso |\n|---|---|---|---|\n'
             f'| Fase 1 — Única | {hechas} | {len(estados)} | 0% |\n| **TOTAL** | **{hechas}** | **{len(estados)}** | **0%** |\n\n')
    tareas = ''.join(f'### T-{i:02d} — Tarea {i}\n\n- **Estado**: {e}\n\n' for i, e in enumerate(estados, 1))
    return f'---\nestado: {estado}\n---\n\n# Ledger\n\n{tabla}## Fase 1 — Única\n\n{tareas}{extra}' + RELLENO * kib


def _iniciativa(raiz, nombre, **ficheros):
    carpeta = raiz / 'docs/roadmap' / nombre
    carpeta.mkdir(parents=True)
    for clave, texto in ficheros.items():
        (carpeta / {'spec': 'spec.md', 'evaluacion': 'evaluation.md', 'plan': 'improvement-plan.md',
                    'ledger': 'tasks.md'}[clave]).write_text(texto, encoding='utf8', newline='\n')
    return carpeta


@pytest.fixture(scope='module')
def variado(tmp_path_factory):
    """36 iniciativas al azar (semilla fija): todas las mezclas de estados, 1,3 MiB de ledgers y tres por encima de 256 KiB."""
    raiz, azar = tmp_path_factory.mktemp('variado'), random.Random(20261223)
    for n in range(36):
        ficheros = {'ledger': _ledger(azar.choice(ESTADOS), [azar.choice(ESTADOS) for _ in range(azar.randint(1, 6))],
                                      kib=300 if n in (5, 17, 30) else 36)}
        if azar.random() < .7:
            ficheros['spec'] = f'---\nestado: {azar.choice(("borrador", "aprobada", "implementada", "obsoleta"))}\n---\n# S\n'
        if azar.random() < .5:
            ficheros['evaluacion'] = f'---\nestado: {azar.choice(("en-progreso", "completado", "cancelado"))}\n---\n# E\n'
        if azar.random() < .5:
            ficheros['plan'] = '# Plan\n'
        _iniciativa(raiz, f'2026-01-{n % 28 + 1:02d}-caso-{n:02d}', **ficheros)
    return raiz


@pytest.mark.parametrize('presupuesto', [None, 100 * 1024])
def test_cualquier_ledger_da_la_misma_cifra_en_las_tres_superficies_o_ninguna(variado, monkeypatch, presupuesto):
    if presupuesto:
        monkeypatch.setattr(DATOS, 'MAX_READ_BYTES', presupuesto)
    vivo = {r['id']: r for r in DATOS.progress_snapshot(variado)['initiatives']}
    filas = DATOS.cartera(variado)['iniciativas']
    assert len(filas) == 36 and set(vivo) == {f['id'] for f in filas}      # ninguna fila se salta en silencio
    sin_cifra = 0
    for fila in filas:
        progreso, plan = vivo[fila['id']], DATOS.plan(variado, fila['id'])
        assert plan['resumen'] == fila['tareas'], fila['slug']
        cifras = {k: progreso[k] for k in ('total', 'completadas', 'pct')}
        if progreso['fuente'] == 'sin_lectura':
            sin_cifra += 1
            assert set(cifras.values()) == {None} and progreso['fase'] is None and progreso['situacion'] is None
        else:
            assert cifras == fila['tareas'] and progreso['situacion'] == fila['situacion'], fila['slug']
    assert sin_cifra == 3 if presupuesto is None else sin_cifra > 20       # sin apuros solo faltan los > 256 KiB


def test_sin_tareas_por_hacer_ninguna_iniciativa_tiene_trabajo_pendiente(variado):
    sin_pendientes = [f for f in DATOS.cartera(variado)['iniciativas']
                      if f['tareas'] and f['tareas']['total'] == f['tareas']['completadas']]
    assert sin_pendientes and not [f['slug'] for f in sin_pendientes if f['situacion'] == 'activa']


@pytest.mark.parametrize('estado', ['borrador', 'en-progreso', 'en-revision', 'cancelado'])
def test_todas_las_tareas_canceladas_es_una_iniciativa_cancelada(tmp_path, estado):
    _iniciativa(tmp_path, '2026-01-01-abandonada', ledger=_ledger(estado, ['cancelado', 'cancelado']), plan='# P\n')
    assert DATOS.cartera(tmp_path)['iniciativas'][0]['situacion'] == 'cancelada'
    assert DATOS.progress_snapshot(tmp_path)['initiatives'][0]['fase'] is None


@pytest.mark.parametrize('estados, situacion', [(['completado', 'completado'], 'cerrada'), (['completado', 'borrador'], 'activa')])
def test_la_situacion_no_depende_de_otro_artefacto_que_no_se_puede_leer(tmp_path, estados, situacion):
    _iniciativa(tmp_path, '2026-01-01-evaluacion-enorme', ledger=_ledger('en-progreso', estados),
                evaluacion='---\nestado: completado\n---\n' + RELLENO * 1030)
    carpeta = _iniciativa(tmp_path, '2026-01-02-spec-carpeta', ledger=_ledger('en-progreso', estados))
    (carpeta / 'spec.md').mkdir()
    assert [f['situacion'] for f in DATOS.cartera(tmp_path)['iniciativas']] == [situacion] * 2
    assert [f['situacion'] for f in DATOS.progress_snapshot(tmp_path)['initiatives']] == [situacion] * 2


def test_el_progreso_se_recalcula_si_cambia_la_spec(tmp_path):
    carpeta = _iniciativa(tmp_path, '2026-01-01-viva', ledger=_ledger('en-progreso', ['borrador']), spec='---\nestado: aprobada\n---\n')
    antes = DATOS._progress_firma(tmp_path)
    (carpeta / 'spec.md').write_text('---\nestado: obsoleta\n---\n# Retirada\n', encoding='utf8')
    assert DATOS._progress_firma(tmp_path) != antes


# --- Hallazgos abiertos: la última ronda registrada de cada tarea --------------------------------------------------

def _ronda(intento, tarea, veredicto, texto=None, **alcance):
    ronda = RONDAS.ronda_con_registro(LINT, intento, tarea, veredicto, **alcance)
    return ronda.replace(f'Validación del intento {intento}', texto) if texto else ronda


def _manual(intento, tarea, gap):
    return (f'## Revisión de dos lentes — intento {intento}: ({tarea})\n\n| # | Grado | Gap | Tarea | Corrección | Evidencia |\n'
            f'|---|---|---|---|---|---|\n| 1 | Important | {gap} | {tarea} | pendiente | x.py:1 |\n\n')


def _abiertos(raiz, rondas, estados=('completado', 'en-progreso')):
    _iniciativa(raiz, '2026-01-01-rondas', ledger=_ledger('en-progreso', estados, extra=rondas))
    fila = DATOS.cartera(raiz)['iniciativas'][0]
    tarjetas = {t['id']: t['gaps'] for t in DATOS.plan(raiz, fila['id'])['tareas']}
    return sum(a['n'] for a in fila['alertas'] if a['codigo'] == 'gaps_abiertos'), tarjetas


@pytest.mark.parametrize('rondas, total, tarjetas', [
    pytest.param(_ronda(1, 'T-01', 'gaps') + _ronda(2, 'T-01', 'gaps', 'Otro defecto'), 1, {'T-01': 1, 'T-02': 0},
                 id='lo-que-la-ultima-ronda-no-repite-esta-cerrado'),
    pytest.param(_ronda(1, 'T-01', 'gaps') + _ronda(2, 'T-01', 'limpio'), 0, {'T-01': 0, 'T-02': 0}, id='limpia'),
    pytest.param(_ronda(1, 'T-01', 'gaps') + _ronda(2, 'T-02', 'gaps'), 2, {'T-01': 1, 'T-02': 1}, id='la-de-otra-tarea-no-cierra'),
    pytest.param(_ronda(1, 'T-01', 'gaps', tareas_hallazgo=['T-01', 'T-02'], alcance=['T-01', 'T-02'])
                 + _ronda(2, 'T-01', 'limpio'), 1, {'T-01': 0, 'T-02': 1}, id='compartido-cerrado-solo-en-una'),
    pytest.param(_ronda(1, 'T-01', 'gaps') + _manual(2, 'T-01', 'Otro'), 2, {'T-01': 2, 'T-02': 0}, id='una-tabla-a-mano-no-cierra'),
    pytest.param(_manual(1, 'T-01', 'Uno') + _ronda(2, 'T-01', 'gaps'), 1, {'T-01': 1, 'T-02': 0}, id='una-registrada-cierra-la-tabla'),
    pytest.param(_manual(1, 'T-99', 'Sin dueño'), 1, {'T-01': 0, 'T-02': 0}, id='tarea-que-no-existe'),
    pytest.param(_ronda(1, 'T-01', 'gaps') + _ronda(2, 'T-01', 'limpio').replace('"B":"sin-hallazgos"', '"B":"fallida"')
                 .replace('"T-01":"limpia"', '"T-01":"indeterminada"').replace('**Veredicto del plugin**: limpio\n\n', ''),
                 1, {'T-01': 1, 'T-02': 0}, id='una-ronda-a-medias-no-cierra'),
])
def test_cuenta_como_abierto_lo_que_dejo_la_ultima_ronda_registrada_de_cada_tarea(tmp_path, rondas, total, tarjetas):
    assert _abiertos(tmp_path, rondas) == (total, tarjetas)


def _ledger_al_azar(azar):
    """(rondas en Markdown, hechos). Cada hecho dice, sin pasar por el lector, qué dejó pendiente la sección y qué tareas
    cubre si está registrada y completa. Los intentos se sortean: ni crecen ni son únicos, como en varios ciclos."""
    texto, hechos, todas = '', [], ('T-01', 'T-02', 'T-03')
    for n in range(azar.randint(2, 7)):
        intento, clase = azar.randint(1, 4), azar.choice(('registrada', 'registrada', 'a-mano', 'sin-veredicto', 'lente-fallida'))
        gaps = [(azar.choice((f'gap {n}-{i}', 'gap repetido')), sorted(azar.sample(todas, azar.randint(1, 2))))
                for i in range(azar.randint(0, 2))]
        if clase == 'a-mano':
            gaps = [(g, azar.choice((t, ['T-99']))) for g, t in gaps] or [('a mano', ['T-01'])]
            filas = ''.join(f'| {i} | Minor | {g} | {", ".join(t)} | pendiente | x.py:1 |\n' for i, (g, t) in enumerate(gaps, 1))
            texto += (f'## Revisión de dos lentes — intento {intento}: a mano\n\n| # | Grado | Gap | Tarea | Corrección | Evidencia |\n'
                      f'|---|---|---|---|---|---|\n{filas}\n')
            hechos.append((gaps, ()))
            continue
        alcance = sorted(azar.sample(todas, azar.randint(1, 3)))           # los hallazgos pueden salirse de él
        registro = {
            'registro': 'revision', 'version': 1, 'id': f'R{intento}:{",".join(alcance)}', 'intento': intento, 'alcance': alcance,
            'hallazgos': [{'id': f'H{i}', 'grado': 'Important', 'reclasificado_desde': None, 'origen': ['A'], 'tareas': t,
                           'estado': 'pendiente', 'gap': g, 'correccion': 'fix', 'evidencia': 'x.py:1'}
                          for i, (g, t) in enumerate(gaps, 1)],
            'lentes': {'A': 'hallazgos' if gaps else 'sin-hallazgos', 'B': 'fallida' if clase == 'lente-fallida' else 'sin-hallazgos',
                       'C': 'no-aplica', 'D': 'no-aplica'},
            'seleccion': {'rango': 'abc1234..HEAD', **{x: {'marcada': False, 'motivo': 'nada'} for x in 'CD'}}, 'resultado': {}}
        registro['resultado'] = {t: LINT.resultado_de_registro(registro, t) for t in alcance}
        if clase == 'sin-veredicto' or (clase == 'lente-fallida' and not gaps):
            veredicto = 'Pendiente de revisión; sin veredicto.'
        else:
            veredicto = '**Veredicto del plugin**: ' + (f'gaps ({", ".join(alcance)})' if gaps else 'limpio')
        texto += (f'## Revisión de dos lentes — intento {intento}: ({", ".join(alcance)})\n\n{veredicto}\n\n'
                  + LINT.render_registro(registro) + '\n')
        hechos.append((gaps, alcance if clase == 'registrada' else ()))
    return texto, hechos


def test_un_hallazgo_solo_se_oculta_si_una_ronda_completa_posterior_cubre_su_tarea():
    azar, vista, ocultos, no_crecientes = random.Random(20261224), DATOS._load_ledger_view(), 0, 0
    for caso in range(400):
        rondas, hechos = _ledger_al_azar(azar)
        texto = _ledger('en-progreso', ['en-progreso'] * 3, extra=rondas)
        secciones = LINT.secciones_revision(texto)
        assert len(secciones) == len(hechos) and not [s for s in secciones if s.get('registro_error')], (caso, rondas)
        intentos = [s['intento'] for s in secciones]
        no_crecientes += intentos != sorted(set(intentos))
        abiertos = [(gap, [t for t in tareas if not any(t in cubre for _, cubre in hechos[n + 1:])])
                    for n, (gaps, _) in enumerate(hechos) for gap, tareas in gaps]
        ocultos += sum(not tareas for _, tareas in abiertos)
        tarjetas = {t['id']: [g['gap'] for g in t['gaps']] for t in vista.proyectar(texto)['tareas']}
        assert tarjetas == {t: [gap for gap, tareas in abiertos if t in tareas] for t in ('T-01', 'T-02', 'T-03')}, (caso, rondas)
        assert vista.hallazgos_abiertos(texto) == sum(bool(tareas) for _, tareas in abiertos), (caso, rondas)
    assert ocultos > 100 and no_crecientes > 200                            # el sorteo ejercita de verdad la regla


def test_la_puerta_de_cierre_sigue_exigiendo_un_veredicto_limpio():
    secciones = LINT.secciones_revision(_ledger('en-progreso', ['en-progreso'], extra=_ronda(1, 'T-01', 'gaps')
                                                + _ronda(2, 'T-01', 'gaps', 'Otro defecto')))
    assert len(LINT.filas_pendientes_de_tarea(secciones, 'T-01')[1]) == 2


# --- Coste estimado: una cifra única o ninguna ----------------------------------------------------------------------

@pytest.mark.parametrize('texto, eur', [
    ('7.646 €', 7646.0), ('~605 €', 605.0), ('1,300 EUR', 1300.0), ('≈ 6.118 € (antes ≈ 5.486 €)', 6118.0),
    ('~1.340 € (1.116,60 € base; 1.320 € horas + ~20 € tokens con margen)', 1340.0),
    ('≈ 2.729 € (referencia humana 2.640 € + tokens 89 €)', 2729.0), ('1.200 € (1.000-1.400 €)', None), ('300 € (+ 20 €)', None),
    ('900 € (o 700 € sin opcionales)', None), ('7.808 € · núcleo sin opcionales: 6.823 €', None), ('300 € (al mes)', None),
    ('60 h × 50 €/h = 3.000 €', None), ('1.200-1.600 €', None), ('300 € + 20 €', None), ('no estimado', None),
])
def test_el_panel_solo_suma_un_coste_estimado_que_es_una_cifra_unica(tmp_path, texto, eur):
    _iniciativa(tmp_path, '2026-01-01-coste', evaluacion=f'---\nestado: completado\n---\n# E\n\n| | |\n|---|---|\n| **Coste** | {texto} |\n')
    coste = DATOS.cartera(tmp_path)['iniciativas'][0]['coste']
    assert (coste['est_eur'], coste['est_texto']) == (eur, texto)
