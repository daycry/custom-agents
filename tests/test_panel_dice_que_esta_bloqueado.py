"""panel-para-decidir T-01: una tarea abierta con `- **Bloqueada**: <fecha> · <motivo> · <quién la desbloquea>` sale
bloqueada en el plan exportado, en la consola y en la línea de progreso; ni una cerrada ni un ledger sin el campo cambian.

El ledger de prueba pasa por el linter, la proyección, la exportación y el JS reales.
Ejecutar: python -m pytest -q tests/test_panel_dice_que_esta_bloqueado.py
"""
import importlib.util
import json
from pathlib import Path
import re

import pytest

from test_panel_cuenta_solo_el_trabajo_pendiente import DATOS, _consola
from test_panel_plan_ui import BUNDLE, IDS, SCRIPTS, _correr, _datos_pagina, _exportado_con, id16  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]
CARPETA = '2026-04-01-portal'
CORREO = 'persona@example.org'
SECRETO = 'password=Sup3rSecreta99'
HTML = '<img src=x onerror=alert(1)>'
CAMPO = '- **Bloqueada**: 2026-04-02 · falta la clave de pruebas · el equipo de sistemas\n'


def _modulo(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ROOT / ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


LINT = _modulo('bloqueo_lint', 'agent-kits/shared/ledger-lint.py')
PROGRESO = _modulo('bloqueo_progreso', 'agent-kits/shared/progress-report.py')
BUILD = _modulo('bloqueo_build', 'skills/plugin-panel/scripts/build_panel.py')


def ledger(*tareas):
    """Cada tarea: (estado, líneas de campos extra, texto tras los criterios)."""
    bloques = ''.join(f'### T-{i:02d} — Tarea {i}\n\n- **Descripción**: d\n- **Estado**: {estado}\n{campos}\n'
                      f'**Criterios de aceptación**\n\n- [{"x" if estado == "completado" else " "}] c\n\n{cola}\n'
                      for i, (estado, campos, cola) in enumerate(tareas, 1))
    return f'---\nestado: en-progreso\ncreado: 2026-04-01\n---\n\n# Ledger canónico\n\n## Fase 1 — Única\n\n{bloques}'


def proyecto(tmp_path, texto):
    destino = tmp_path / 'docs/roadmap' / CARPETA
    destino.mkdir(parents=True)
    (destino / 'improvement-plan.md').write_text('# Plan\n', encoding='utf8')
    (destino / 'tasks.md').write_text(texto, encoding='utf8', newline='\n')
    return tmp_path


def exportar(tmp_path, texto):
    destino = tmp_path / 'sitio'
    assert BUILD.main(['--root', str(BUNDLE), '--project', str(proyecto(tmp_path / 'p', texto)), '--export', str(destino)]) == 0
    html = (destino / f'plan-{id16(CARPETA)}.html').read_text(encoding='utf8')
    return html, _datos_pagina(html)


ABRIR = '''
const tarjeta=id=>walk(ids['kanban-plan'],n=>n.tagName==='article'&&n.dataset.id===id)[0].textContent;
const ficha=async id=>{walk(ids['kanban-plan'],n=>n.tagName==='button'&&n.dataset.tarea===id)[0].events.click[0]();await settle();
 return ids['plan-detalle-contenido'].textContent;};
'''


def test_el_plan_exportado_dice_desde_cuando_por_que_y_quien_la_desbloquea(tmp_path):
    _, datos = exportar(tmp_path, ledger(('en-progreso', CAMPO, ''), ('completado', CAMPO, ''), ('cancelado', CAMPO, ''),
                                         ('borrador', '', '')))
    _correr(tmp_path, ABRIR + r'''
for(const texto of [tarjeta('T-01'),await ficha('T-01')]){
  assert.match(texto,/Bloqueada desde 2026-04-02/);assert.match(texto,/falta la clave de pruebas/);assert.match(texto,/el equipo de sistemas/);
}
for(const id of ['T-02','T-03','T-04'])assert.doesNotMatch(tarjeta(id)+await ficha(id),/Bloqueada|sistemas/,id);
''', datos_pagina=datos)


def test_la_consola_dice_lo_mismo_en_la_tarjeta_y_en_la_ficha(tmp_path):
    raiz = proyecto(tmp_path / 'p', ledger(('en-progreso', CAMPO, ''), ('completado', CAMPO, '')))
    ident = id16(CARPETA)
    rutas = {f'plans/{ident}': DATOS.plan(raiz, ident)}
    for tarea in ('T-01', 'T-02'):
        rutas[f'plans/{ident}/tasks/{tarea}'] = DATOS.tarea(raiz, ident, tarea)
        rutas[f'plans/{ident}/tasks/{tarea}/comments'] = {'revision': 0, 'comments': []}
    _consola(tmp_path, r'''
state.view='plan';state.plan=IDENT
app.closeDialog=()=>{};app.Stale=class extends Error{}
await app.plans.detail()
const tarjeta=id=>clase(ids['plan-detail'],'task-card').find(n=>n.dataset.task===id).textContent
const ficha=async id=>{await app.plans.openTask(id);return ids['task-content'].textContent}
for(const texto of [tarjeta('T-01'),await ficha('T-01')])
 for(const parte of [/Bloqueada desde 2026-04-02/,/falta la clave de pruebas/,/el equipo de sistemas/])assert.match(texto,parte)
assert.doesNotMatch(tarjeta('T-02')+await ficha('T-02'),/Bloqueada|sistemas/)
'''.replace('IDENT', json.dumps(ident)), {'iniciativas': [], 'totales': {}}, rutas)


def test_la_linea_de_progreso_nombra_la_tarea_bloqueada_y_no_las_cerradas():
    def linea(*tareas):
        return PROGRESO.linea(PROGRESO.resumir('x/tasks.md', text=ledger(*tareas)))
    dicho = linea(('en-progreso', CAMPO, ''), ('completado', CAMPO, ''))
    for parte in ('bloqueada: T-01', '2026-04-02', 'falta la clave de pruebas', 'el equipo de sistemas'):
        assert parte in dicho
    assert 'T-02' not in dicho and '\n' not in dicho
    assert 'bloqueada' not in linea(('en-progreso', '', ''), ('completado', CAMPO, ''), ('cancelado', CAMPO, ''))
    assert 'y 1 más' in linea(('en-progreso', CAMPO, ''), ('borrador', CAMPO, ''))


def test_el_motivo_no_lleva_datos_sensibles_ni_se_interpreta_como_html(tmp_path):
    hostil = f'- **Bloqueada**: 2026-04-02 · {HTML} pregunta a {CORREO} con {SECRETO} · {CORREO}\n'
    html, datos = exportar(tmp_path, ledger(('en-progreso', hostil, f'**Notas**: {HTML} {CORREO} {SECRETO}')))
    for sensible in (CORREO, 'Sup3rSecreta99', HTML):
        assert sensible not in html
    _correr(tmp_path, ABRIR + r'''
assert.ok(tarjeta('T-01').includes('<img src=x'),'el marcado llega como texto');
assert.ok((await ficha('T-01')).includes('<img src=x'));
for(const raiz of Object.values(ids))assert.equal(walk(raiz,n=>n.tagName==='img').length,0);
''', datos_pagina=datos)


def _alrededor_del_corte(tope, sensible):
    """Un texto por cada forma en que un corte en `tope` parte `sensible`."""
    return ['x' * (tope - n - 1) + ' ' + sensible + ' fin' for n in range(1, len(sensible))]


def test_ningun_corte_deja_a_la_vista_un_trozo_de_un_dato_sensible(tmp_path):
    tareas = [('en-progreso', campo.format(texto), notas.format(texto))
              for tope, campo, notas in ((300, '- **Bloqueada**: 2026-04-02 · {} · quién\n', ''),
                                         (120, '- **Bloqueada**: 2026-04-02 · motivo · {}\n', ''), (1500, '', '**Notas**: {}\n'))
              for sensible in (SECRETO, CORREO) for texto in _alrededor_del_corte(tope, sensible)]
    html, _ = exportar(tmp_path, ledger(*tareas))
    assert sorted(set(re.findall(r'x (?:password=S|pers)[\w@.]*', html))) == []


def test_la_linea_de_progreso_oculta_los_secretos_antes_de_recortar():
    for texto in _alrededor_del_corte(120, SECRETO) + [f'usa {SECRETO} y avisa']:
        for campo in (f'{texto} · quién', f'motivo · {texto}'):
            dicho = PROGRESO.linea(PROGRESO.resumir('x/tasks.md', text=ledger(
                ('en-progreso', f'- **Bloqueada**: 2026-04-02 · {campo}\n', ''))))
            assert 'password=S' not in dicho and 'bloqueada: T-01 desde 2026-04-02' in dicho and len(dicho) < 420


def test_un_motivo_largo_dice_que_sigue_y_uno_corto_sale_entero():
    def dicho(motivo):
        campo = f'- **Bloqueada**: 2026-04-02 · {motivo} · quién\n'
        return PROGRESO.linea(PROGRESO.resumir('x/tasks.md', text=ledger(('en-progreso', campo, ''))))
    assert '…»' in dicho('la clave ' * 40) and '(«la cláve», la desbloquea quién)' in dicho('la cláve')


def test_la_retoma_cuenta_las_mismas_bloqueadas_que_la_linea(tmp_path, capsys):
    raiz = proyecto(tmp_path, ledger(*[('en-progreso', CAMPO, '')] * 6))
    roadmap = raiz / 'docs/roadmap'
    for orden in (['line', str(roadmap / CARPETA / 'tasks.md')], ['active', '--root', str(roadmap)], ['session', '--root', str(raiz)],
                  ['resume', '--root', str(raiz), '--initiative', CARPETA]):
        PROGRESO.main(orden)
        assert 'y 5 más' in capsys.readouterr().out, orden[0]


def test_leer_unas_notas_no_recorre_el_resto_del_ledger():
    class Contadas(list):
        leidas = 0

        def __getitem__(self, i):
            valor = super().__getitem__(i)
            self.leidas += len(valor) if isinstance(i, slice) else 1
            return valor
    lineas = Contadas(['**Notas**: una', 'y dos', ''] + ['relleno'] * 10_000)
    assert LINT._notas_de(lineas, 0) == 'una y dos' and lineas.leidas < 10


def test_la_ficha_ensena_las_notas_y_las_dependencias_solo_si_existen(tmp_path):
    tareas = (('en-progreso', '- **Dependencias**: T-02\n', '**Notas**: la cuenta caduca en mayo\ny hay que pedir otra.\n'),
              ('borrador', '', ''), ('borrador', '- **Notas**: en viñeta\n', ''), ('borrador', '', '**Notas**: —\n'))
    _, datos = exportar(tmp_path / 'e', ledger(*tareas))
    _correr(tmp_path, ABRIR + r'''
const una=await ficha('T-01');
assert.match(una,/la cuenta caduca en mayo y hay que pedir otra\./);assert.match(una,/Dependencias: T-02/);
assert.doesNotMatch(await ficha('T-02'),/Notas/);assert.match(await ficha('T-03'),/Notasen viñeta/);assert.doesNotMatch(await ficha('T-04'),/Notas/);
''', datos_pagina=datos)
    raiz, ident = tmp_path / 'e/p', id16(CARPETA)
    rutas = {}
    for tarea in ('T-01', 'T-02'):
        rutas[f'plans/{ident}/tasks/{tarea}'] = DATOS.tarea(raiz, ident, tarea)
        rutas[f'plans/{ident}/tasks/{tarea}/comments'] = {'revision': 0, 'comments': []}
    _consola(tmp_path, r'''
state.plan=IDENT;app.closeDialog=()=>{};app.Stale=class extends Error{}
await app.plans.openTask('T-01')
assert.match(ids['task-content'].textContent,/la cuenta caduca en mayo/);assert.match(ids['task-content'].textContent,/Depende de.*T-02/)
await app.plans.openTask('T-02')
assert.doesNotMatch(ids['task-content'].textContent,/Notas|Depende de/)
'''.replace('IDENT', json.dumps(ident)), {'iniciativas': [], 'totales': {}}, rutas)


MAL_ESCRITOS = ['', 'esperando la clave', '2026-04-02 · sin responsable', '2026-02-31 · motivo · quién', 'ayer · motivo · quién',
                '2026-04-02 ·  · quién', '{{fecha · motivo · quién}}']


@pytest.mark.parametrize('texto', MAL_ESCRITOS)
def test_un_campo_mal_escrito_avisa_de_como_escribirlo_y_no_bloquea_la_puerta(tmp_path, texto):
    ruta = tmp_path / 'tasks.md'
    ruta.write_text(ledger(('en-progreso', f'- **Bloqueada**: {texto}\n', '')), encoding='utf8')
    errores, avisos = LINT.lint(str(ruta))
    propios = [a for a in avisos if 'Bloqueada' in a]
    assert not errores and len(propios) == 1
    assert 'T-01' in propios[0] and '<fecha AAAA-MM-DD> · <motivo> · <quién la desbloquea>' in propios[0]
    assert re.search(r'tasks\.md:\d+', propios[0])


def test_un_bloqueo_mal_escrito_se_ensena_como_esta_y_uno_vacio_no_se_inventa(tmp_path):
    raiz = proyecto(tmp_path, ledger(('en-progreso', '- **Bloqueada**: esperando la clave\n', ''),
                                     ('en-progreso', '- **Bloqueada**: —\n', ''), ('en-progreso', '- **Bloqueada**:\n', '')))
    uno, dos, tres = DATOS.plan(raiz, id16(CARPETA))['tareas']
    assert uno['bloqueo'] == {'desde': None, 'motivo_bloqueo': 'esperando la clave', 'desbloquea': None}
    assert dos['bloqueo'] is None and tres['bloqueo'] is None


def test_un_ledger_sin_el_campo_se_valida_y_se_resume_igual(tmp_path):
    ruta = tmp_path / 'tasks.md'
    ruta.write_text(ledger(('en-progreso', '', ''), ('completado', '', '')), encoding='utf8')
    errores, avisos = LINT.lint(str(ruta))
    assert not errores and not any('Bloqueada' in a for a in avisos)
    assert PROGRESO.linea(PROGRESO.resumir(str(ruta))).endswith('fase 1/1 «Única» · en curso: T-01 Tarea 1')


def test_el_motivo_admite_el_separador_y_una_linea_de_continuacion():
    texto = ledger(('en-revision', '- **Bloqueada**: 2026-04-02 · la clave · y el alta,\n  que tarda · sistemas\n', ''))
    tarea = LINT.parse_ledger(texto)['tareas'][0]
    assert LINT.bloqueo(tarea) == {'desde': '2026-04-02', 'motivo': 'la clave · y el alta, que tarda', 'desbloquea': 'sistemas'}
    assert tarea['estado'] == 'en-revision' and tarea['unchecked'] == 1
