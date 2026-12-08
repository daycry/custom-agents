"""Los desplazamientos `inicio`/`fin` de `secciones_revision()` valen en el texto ORIGINAL.

`sin_vallas()` vacía las líneas dentro de una valla de código: conserva el número de líneas, no
su longitud. Un desplazamiento calculado sobre el texto sin vallas y usado para cortar el texto
real cae antes de la cabecera, tantos caracteres como contenía la valla. Aquí cada consumidor que
corta, mueve o cuenta con esos desplazamientos se prueba con una valla con contenido ANTES de las
secciones de revisión."""
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys

import pytest

KIT = Path(__file__).resolve().parent
JIRA_FLOW = KIT.parents[1] / "skills" / "jira-sync" / "scripts" / "jira-flow.py"
SLUG = "2026-11-24-fixture"
CABECERA = "## Revisión de dos lentes"
PENDIENTE = "Pendiente de revisión; sin veredicto."

# Una valla larga (varios cientos de caracteres) con una cabecera de revisión CITADA dentro: el
# parser no debe contarla como sección y el desplazamiento que introduce supera de sobra a la
# sección anterior, así que una ventana mal traducida cae dentro de ella.
VALLA = ("```text\n"
         + "".join(f"línea de ejemplo {n} dentro de la valla, que sin_vallas vacía entera\n"
                   for n in range(6))
         + "## Revisión de dos lentes — intento 7: (T-01) — citada, no es sección\n"
         + "```\n")

BASE = f"""# Fixture

> Ledger canónico.

## Resumen de progreso

| Fase | Completadas | Total | Progreso |
|---|---|---|---|
| Fase 1 — Fixture | 2 | 2 | 100.0% |
| **TOTAL** | **2** | **2** | **100.0%** |

## Fase 1 — Fixture

**Estado**: completado · **Est.**: 1h

### T-01 — First

- **Estado**: completado
- **Cerrada**: 2026-11-24

{VALLA}
**Criterios de aceptación**
- [x] Verified.

### T-02 — Second

- **Estado**: completado
- **Cerrada**: 2026-11-24

**Criterios de aceptación**
- [x] Verified.
"""

PREVIA = ("\n## Revisión de dos lentes — intento 1: (T-01) — 0 Critical, 0 Important\n"
          "\n**Veredicto del plugin**: limpio\n")
TABLA = ("\n| # | Grado | Gap | Tarea | Corrección | Evidencia |\n"
         "|---|---|---|---|---|---|\n"
         "| 1 | Minor | Texto mejorable | T-02 | aceptado como deuda | — |\n")


# T-02 (auditoria-astra): `verdict limpio` exige el registro estructurado de las lentes (T-14); es
# además otra valla con contenido DENTRO de la sección que el veredicto tiene que respetar.
REGISTRO = ("\n```revision-registro\n" + json.dumps({
    "registro": "revision", "version": 1, "id": "R2:T-01,T-02", "intento": 2, "alcance": ["T-01", "T-02"],
    "lentes": {"A": "sin-hallazgos", "B": "hallazgos", "C": "no-aplica", "D": "no-aplica"},
    "hallazgos": [{"id": "H1", "grado": "Minor", "reclasificado_desde": None, "origen": ["B"],
                   "tareas": ["T-02"], "estado": "deuda", "gap": "Texto mejorable", "correccion": "",
                   "evidencia": "a.py:1"}],
    "resultado": {"T-01": "limpia", "T-02": "limpia"},
    "seleccion": {"rango": "b22dcba..HEAD", "C": {"marcada": False, "motivo": "sin motivos"},
                  "D": {"marcada": False, "motivo": "sin motivos"}}}, ensure_ascii=False) + "\n```\n")


def objetivo(con_pendiente):
    cuerpo = "\n## Revisión de dos lentes — intento 2: (T-01..T-02) — 0 Critical, 0 Important, 1 Minor\n"
    cuerpo += REGISTRO + TABLA
    if con_pendiente:
        cuerpo += "\n" + PENDIENTE + "\n"
    return cuerpo


def cargar(path):
    spec = importlib.util.spec_from_file_location(path.stem.replace("-", "_") + "_offsets", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def lint():
    return cargar(KIT / "ledger-lint.py")


@pytest.fixture(scope="module")
def jira():
    return cargar(JIRA_FLOW)


def fin_real(texto, inicio):
    """Siguiente `## ` a inicio de línea FUERA de valla, o EOF (sobre el texto real)."""
    dentro, pos = False, 0
    for ln in texto.splitlines(keepends=True):
        if ln.startswith("```"):
            dentro = not dentro
        elif pos > inicio and not dentro and ln.startswith("## "):
            return pos
        pos += len(ln)
    return len(texto)


@pytest.mark.parametrize("parser", ["canonico", "respaldo_jira"])
@pytest.mark.parametrize("despues", ["", "\n## Fase 2 — Siguiente\n\n**Estado**: borrador\n"],
                         ids=["al_final", "con_fase_detras"])
def test_inicio_y_fin_apuntan_a_las_cabeceras_reales(lint, jira, parser, despues):
    texto = BASE + PREVIA + objetivo(True) + despues
    secciones = (lint.secciones_revision if parser == "canonico" else jira.secciones_revision)(texto)
    assert [s["intento"] for s in secciones] == [1, 2]
    for s in secciones:
        assert texto[s["inicio"]:].startswith(CABECERA), texto[s["inicio"]:s["inicio"] + 60]
        assert s["fin"] == fin_real(texto, s["inicio"])
    assert secciones[0]["fin"] == secciones[1]["inicio"]


def ejecutar_verdict(tmp_path, texto):
    path = tmp_path / "docs" / "roadmap" / SLUG / "tasks.md"
    path.parent.mkdir(parents=True)
    path.write_bytes(texto.encode("utf-8"))
    res = subprocess.run([sys.executable, str(KIT / "ledger-write.py"), "verdict", str(path),
                          "--tasks", "T-01,T-02", "--attempt", "2", "--result", "limpio", "--json"],
                         cwd=tmp_path, capture_output=True, encoding="utf-8", timeout=30)
    return res, path.read_bytes().decode("utf-8")


@pytest.mark.parametrize("con_previa", [False, True], ids=["sola", "con_previa_con_veredicto"])
@pytest.mark.parametrize("con_pendiente", [True, False], ids=["con_marcador", "sin_marcador"])
def test_verdict_escribe_en_la_seccion_correcta(tmp_path, con_previa, con_pendiente):
    previa = PREVIA if con_previa else ""
    seccion = objetivo(con_pendiente)
    texto = BASE + previa + seccion
    marca = "**Veredicto del plugin**: limpio"
    if con_pendiente:
        esperado_seccion = seccion.replace(PENDIENTE, marca)
    else:
        esperado_seccion = seccion.rstrip("\n") + "\n\n" + marca + "\n\n"
    res, nuevo = ejecutar_verdict(tmp_path, texto)
    assert res.returncode == 0, res.stdout + res.stderr
    assert json.loads(res.stdout)["changed"] is True
    assert nuevo == BASE + previa + esperado_seccion
    # ninguna fila de tabla partida: toda línea que empieza por `|` termina en `|`
    assert all(ln.rstrip().endswith("|") for ln in nuevo.splitlines() if ln.startswith("|"))
    # idempotente: la segunda ejecución no toca nada
    res2 = subprocess.run([sys.executable, str(KIT / "ledger-write.py"), "verdict",
                           str(tmp_path / "docs" / "roadmap" / SLUG / "tasks.md"),
                           "--tasks", "T-01,T-02", "--attempt", "2", "--result", "limpio", "--json"],
                          cwd=tmp_path, capture_output=True, encoding="utf-8", timeout=30)
    assert res2.returncode == 0 and json.loads(res2.stdout)["changed"] is False, res2.stdout


def test_aviso_de_recuento_cita_la_linea_real(lint, tmp_path):
    texto = BASE + PREVIA + "\n## Revisión de dos lentes — intento 2: (T-01..T-02) — 2 Important\n"
    linea = len(texto.splitlines())
    avisos = lint.lint(tmp_path / "tasks.md", text=texto)[1]
    assert f"línea {linea}: recuento de gaps sin filas legibles suficientes" in avisos, avisos


def test_ledger_archive_bloques_empiezan_en_su_cabecera():
    archive = cargar(KIT / "ledger-archive.py")
    texto = BASE + PREVIA + objetivo(False)
    for s in archive.bloques_revision(texto):
        bloque = texto[s["a"]:s["b"]]
        assert bloque.startswith(CABECERA), bloque[:60]
        assert s["b"] == fin_real(texto, s["a"])


def test_fila_de_revision_partida_avisa_con_su_linea(lint, tmp_path):
    """Una fila `| N | …` sin `|` final y con menos de seis celdas no la lee el parser (se pierde
    en silencio): `ledger-lint` lo avisa con la línea real, también tras una valla."""
    sana = BASE + PREVIA + objetivo(False)
    assert not [a for a in lint.lint(tmp_path / "tasks.md", text=sana)[1] if "partida" in a]
    fila = "| 1 | Minor | Texto mejorable | T-02 | aceptado como deuda | — |"
    rota = sana.replace(fila, "| 1 | Minor | Texto mej\n\n**Veredicto del plugin**: limpio\n\norable | T-02 | aceptado como deuda | — |")
    linea = rota.split("\n").index("| 1 | Minor | Texto mej") + 1
    avisos = lint.lint(tmp_path / "tasks.md", text=rota)[1]
    assert f"línea {linea}: fila de tabla de revisión partida (sin `|` final; el parser no la lee)" in avisos, avisos
