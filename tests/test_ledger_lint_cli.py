#!/usr/bin/env python3
"""Tests de ledger-lint.py (validación de tasks.md). Ejecuta: python tests/test_ledger_lint_cli.py"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "agent-kits", "shared", "ledger-lint.py")

BASE = """# Checklist de Tareas — demo

> **⚠️ Ledger canónico de progreso.** Fuente única de verdad.

## Resumen de progreso

| Fase | Completadas | Total | Progreso |
|------|------------|-------|----------|
| Fase 1 — Uno | {f1done} | {f1total} | x% |

## Fase 1 — Uno

### T-01 — Tarea uno

- **Estado**: {t1estado}

**Criterios de aceptación**
- [{t1c1}] criterio uno
- [{t1c2}] criterio dos

### T-02 — Tarea dos

- **Estado**: {t2estado}

**Criterios de aceptación**
- [{t2c1}] criterio uno
"""


def run(text, warn_only=False):
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "tasks.md")
        open(p, "w", encoding="utf-8").write(text)
        cmd = [sys.executable, SCRIPT, p] + (["--warn-only"] if warn_only else [])
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        return r.returncode, r.stdout


def doc(**kw):
    d = dict(f1done=1, f1total=2, t1estado="completado", t1c1="x", t1c2="x",
             t2estado="en-progreso", t2c1=" ")
    d.update(kw)
    return BASE.format(**d)


def test_incoherencia_estado_gap_and_open_review():
    raw = doc() + """
## Revisión de dos lentes — intento 1: Fase 1 (T-01)

| # | Grado | Gap | Tarea | Corrección | Evidencia |
| 1 | Important | Missing check | T-01 | pendiente | — |

## Revisión de dos lentes — intento 1: Fase 1 (T-02)

Pendiente de revisión; sin veredicto.
"""
    code, out = run(raw)
    assert code == 0
    assert "T-01: completado con gap" in out
    assert "T-02: en-progreso con revisión abierta" in out


def test_incoherencia_estado_closed_measurement(tmp_path):
    folder = tmp_path / "docs/roadmap/2026-11-24-fixture"
    folder.mkdir(parents=True)
    path = folder / "tasks.md"
    path.write_text(doc(), encoding="utf-8")
    config = tmp_path / ".claude"
    config.mkdir()
    (config / "usage-state.json").write_text(
        '{"fixture/T-02-fix2":{"ultimoCierre":"2026-11-24T12:00:00Z"}}', encoding="utf-8")
    result = subprocess.run([sys.executable, SCRIPT, str(path)], capture_output=True, encoding="utf-8")
    assert result.returncode == 0
    assert "T-02: en-progreso con medición cerrada" in result.stdout


def main():
    # 1) coherente → exit 0
    code, out = run(doc())
    assert code == 0, out

    # 2) estado inválido → exit 1
    code, out = run(doc(t2estado="haciendose"))
    assert code == 1 and "estado inválido" in out, out

    # 3) completado con criterios sin marcar → exit 1
    code, out = run(doc(t1c2=" "))
    assert code == 1 and "incoherencia dura" in out, out

    # 4) resumen descuadrado → exit 1
    code, out = run(doc(f1done=2))
    assert code == 1 and "descuadrado" in out, out

    # 5) ID duplicado → exit 1
    dup = doc().replace("### T-02 — Tarea dos", "### T-01 — Tarea dos")
    code, out = run(dup)
    assert code == 1 and "duplicado" in out, out

    # 6) legacy sin resumen ni banner → solo avisos, exit 0
    legacy = "## Fase 1 — Uno\n\n### T-01 — t\n\n- **Estado**: borrador\n\n**Criterios de aceptación**\n- [ ] c\n"
    code, out = run(legacy)
    assert code == 0 and "⚠️" in out, out

    # 7) --warn-only: incoherencia dura NO rompe (modo hook) → exit 0
    code, out = run(doc(t1c2=" "), warn_only=True)
    assert code == 0 and "incoherencia dura" in out, out

    # 8) estados con emoji/decoración se normalizan → exit 0
    code, out = run(doc(t2estado="en-progreso 🚧"))
    assert code == 0, out

    # 9) «Fase 3» y «Fase 3-bis» NO colisionan en el resumen (regresión sdd-hardening)
    bis = """# Tareas

| | |
|---|---|
| **Estado** | en-progreso |

## Resumen de progreso

| Fase | Completadas | Total | Progreso |
|------|------------|-------|----------|
| Fase 3 — Nucleo | 2 | 2 | 100% |
| Fase 3-bis — Extra | 1 | 1 | 100% |
| **TOTAL** | **3** | **3** | **100%** |

## Fase 3 — Nucleo

### T-01 — a

- **Estado**: completado

**Criterios de aceptación**
- [x] ok

### T-02 — b

- **Estado**: completado

**Criterios de aceptación**
- [x] ok

## Fase 3-bis — Extra

### T-03 — c

- **Estado**: completado

**Criterios de aceptación**
- [x] ok
"""
    code, out = run(bis)
    assert code == 0 and "descuadrado" not in out, f"colisión Fase 3 / 3-bis: {out}"

    # 10) numeración multinivel: «Fase 3.2» y «Fase 3.2.1» tampoco colisionan
    multi = bis.replace("Fase 3 —", "Fase 3.2 —").replace("Fase 3-bis —", "Fase 3.2.1 —")
    code, out = run(multi)
    assert code == 0 and "descuadrado" not in out, f"colisión Fase 3.2 / 3.2.1: {out}"

    # 11) «Fase única — …» (vía rápida) se reconoce en el resumen: sin aviso legacy, y su descuadre
    #     es ERROR (antes la fila no casaba con `Fase\s+\d+` y disparaba el aviso falso)
    unica = bis.replace("Fase 3 — Nucleo | 2 | 2", "Fase única — Todo | 3 | 3") \
               .replace("| Fase 3-bis — Extra | 1 | 1 | 100% |\n", "") \
               .replace("## Fase 3 — Nucleo", "## Fase única — Todo") \
               .replace("## Fase 3-bis — Extra\n", "")
    code, out = run(unica)
    assert code == 0 and "Resumen de progreso" not in out, f"aviso legacy falso con Fase única: {out}"
    code, out = run(unica.replace("Fase única — Todo | 3 | 3", "Fase única — Todo | 2 | 3"))
    assert code == 1 and "descuadrado" in out, f"descuadre en Fase única debe ser error: {out}"

    # 12) [plan-and-diet T-02] frontmatter `verificacion: obligatoria` + tarea sin `Verificación` → ERROR (exit 1)
    fm_obl = "---\ntasks: demo\nverificacion: obligatoria   # comentario\n---\n"
    con_verif_t1 = doc().replace("- **Estado**: completado\n",
                                 "- **Estado**: completado\n- **Verificación**: `pytest -q` → passed\n", 1)
    code, out = run(fm_obl + con_verif_t1)
    assert code == 1 and "T-02: sin campo **Verificación** (el ledger declara verificacion: obligatoria)" in out, out
    assert "T-01: sin campo" not in out, out
    # la variante `- **Verificación** (ejecutada …): …` también cuenta como campo presente
    ejecutada = con_verif_t1.replace("- **Verificación**: `pytest -q` → passed",
                                     "- **Verificación** (ejecutada 2026-09-03 — passed): `pytest -q` → passed")
    code, out = run(fm_obl + ejecutada)
    assert code == 1 and "T-01: sin campo" not in out and "T-02: sin campo" in out, out

    # 13) mismo ledger SIN la clave → adopción parcial: solo AVISO (exit 0); y sin la clave y sin ningún
    #     `Verificación` (los 20 ledgers previos) → NI aviso: salida idéntica a la versión anterior
    code, out = run(con_verif_t1)
    assert code == 0 and "⚠️  T-02: sin campo **Verificación** (otras tareas lo declaran)" in out, out
    code, out = run(doc())
    assert code == 0 and "Verificación" not in out, out
    code, out = run("---\nverificacion: recomendada\n---\n" + doc())     # clave con otro valor → aviso sin «otras»
    assert code == 0 and "⚠️  T-01: sin campo **Verificación**\n" in out and "otras tareas" not in out, out

    # 14) con la clave y TODAS las tareas con el campo → exit 0 sin aviso de Verificación
    todas = con_verif_t1.replace("- **Estado**: en-progreso\n",
                                 "- **Estado**: en-progreso\n- **Verificación**: lectura: la doc dice X\n", 1)
    code, out = run(fm_obl + todas)
    assert code == 0 and "Verificación" not in out, out

    # 15) [T-fix1, gap Important #1] sub-lista bajo el campo → cuenta como Verificación (los ítems indentados
    #     se consumen y NO se confunden con criterios); campo VACÍO (sin texto ni sub-lista) → error distinto
    #     de «sin campo»; variante `(ejecutada … — salida: …): cmd` → el paréntesis no rompe el parseo
    sublista = doc().replace("- **Estado**: completado\n",
                             "- **Estado**: completado\n- **Verificación**:\n  - `pytest -q` → passed\n  - `lint` → 0 errores\n", 1)
    sublista = sublista.replace("- **Estado**: en-progreso\n",
                                "- **Estado**: en-progreso\n- **Verificación** (ejecutada 2026-09-03 — salida: `ok: 3`): `make check` → `ok: 3`\n", 1)
    code, out = run(fm_obl + sublista)
    assert code == 0 and "Verificación" not in out, out
    vacio = doc().replace("- **Estado**: completado\n", "- **Estado**: completado\n- **Verificación**:\n", 1) \
                 .replace("- **Estado**: en-progreso\n", "- **Estado**: en-progreso\n- **Verificación**: `x` → y\n", 1)
    code, out = run(fm_obl + vacio)
    assert code == 1 and "T-01: campo **Verificación** VACÍO" in out and "T-01: sin campo" not in out, out
    # el parser importable expone ítems y paréntesis por separado
    import importlib.util
    spec = importlib.util.spec_from_file_location("ledger_lint", SCRIPT)
    ll = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ll)
    tareas = {x["id"]: x for x in ll.parse_ledger(fm_obl + sublista)["tareas"]}
    assert tareas["T-01"]["verificacion_items"] == ["`pytest -q` → passed", "`lint` → 0 errores"], tareas["T-01"]
    assert tareas["T-01"]["checked"] == 2, "la sub-lista no se come los criterios"
    assert tareas["T-02"]["verificacion_items"] == ["`make check` → `ok: 3`"], tareas["T-02"]
    assert tareas["T-02"]["verificacion_ejecutada"] == "ejecutada 2026-09-03 — salida: `ok: 3`"
    inline = ll.parse_verificacion(["- **Verificación**: `a` → 1 · `b` → 2"], 0)[0]
    assert inline["items"] == ["`a` → 1", "`b` → 2"] and inline["ejecutada"] is None

    # 16) campo `Changelog:` — OPCIONAL por diseño: nunca es incoherencia, y un ledger que no lo
    #     usa en NINGUNA tarea no recibe aviso (los 13 ledgers cerrados previos —63 tareas—
    #     validan idéntico).
    code, out = run(doc())
    assert code == 0 and "Changelog" not in out, out
    #     adopción PARCIAL (una tarea lo trae y la otra no) → AVISO, exit 0
    parcial = doc().replace("- **Estado**: completado\n",
                            "- **Estado**: completado\n- **Changelog**: Arregla el arranque sin config.\n", 1)
    code, out = run(parcial)
    assert code == 0, out
    assert "⚠️" in out and "T-02: sin campo **Changelog**" in out, out
    assert "T-01" not in out.split("ledger-lint:")[0], out
    #     campo presente pero VACÍO → aviso, nunca error
    vacio_cl = doc().replace("- **Estado**: completado\n",
                             "- **Estado**: completado\n- **Changelog**:\n", 1)
    code, out = run(vacio_cl)
    assert code == 0 and "T-01: campo **Changelog** VACÍO" in out, out
    #     el parser lo expone
    tareas = {x["id"]: x for x in ll.parse_ledger(parcial)["tareas"]}
    assert tareas["T-01"]["changelog"] == "Arregla el arranque sin config."
    assert tareas["T-02"]["changelog"] is None

    # 17) `--warn-only` (modo hook) con el campo: exit 0 y el aviso sigue saliendo. Faltaba el
    #     caso, y el criterio T-03#3 promete «ni con --warn-only ni sin él».
    code, out = run(parcial, warn_only=True)
    assert code == 0 and "T-02: sin campo **Changelog**" in out, out
    assert "❌" not in out, out
    code, out = run(vacio_cl, warn_only=True)
    assert code == 0 and "T-01: campo **Changelog** VACÍO" in out and "❌" not in out, out

    # 18) placeholder `{{…}}` de plantilla sin sustituir: no es un resumen escrito (changelog-sync
    #     lo IGNORA y degrada al título), así que se avisa en vez de darlo por bueno.
    ph = doc().replace(
        "- **Estado**: completado\n",
        "- **Estado**: completado\n- **Changelog**: {{qué cambia para quien USA el proyecto}}\n", 1)
    code, out = run(ph)
    assert code == 0 and "T-01: campo **Changelog** sin sustituir" in out, out
    assert "T-02: sin campo **Changelog**" not in out, "con placeholder no hay adopción parcial"
    code, out = run(ph, warn_only=True)
    assert code == 0 and "placeholder" in out and "❌" not in out, out

    # 18-bis) …pero un `{{…}}` CITADO es texto humano: el criterio es «el campo ES el placeholder»,
    #     no «lo menciona». Antes se descartaban los dos casos de abajo (pérdida silenciosa de
    #     texto escrito a mano) y el aviso diagnosticaba «placeholder sin sustituir».
    for escrito in ("Ahora la plantilla del planner trae `{{qué cambia para quien USA el "
                    "proyecto}}` en vez del párrafo largo.",
                    "El generador acepta {{slug}} y {{fecha}} en el nombre de la sección."):
        cita = doc().replace("- **Estado**: completado\n",
                             f"- **Estado**: completado\n- **Changelog**: {escrito}\n", 1)
        code, out = run(cita)
        assert code == 0 and "sin sustituir" not in out, (escrito, out)
        tareas = {x["id"]: x for x in ll.parse_ledger(cita)["tareas"]}
        assert tareas["T-01"]["changelog"] == escrito, tareas["T-01"]
        assert not ll.es_placeholder(escrito), escrito
    for plantilla in ("{{qué cambia para quien USA el proyecto, en una frase}}",
                      "{{OPCIONAL, lo rellena quien CIERRA la tarea: una frase}}",
                      "  {{sin sustituir}}  "):
        assert ll.es_placeholder(plantilla), plantilla

    # 19) continuación INDENTADA del campo: una persona parte la frase en dos líneas y el Markdown
    #     la lee como un párrafo. Se absorbe (no se pierde en silencio) y no se come los criterios.
    multi = doc().replace(
        "- **Estado**: completado\n",
        "- **Estado**: completado\n- **Changelog**: El script deja de reventar sin config\n"
        "  y aplica los defaults documentados.\n", 1)
    code, out = run(multi)
    assert code == 0, out
    tareas = {x["id"]: x for x in ll.parse_ledger(multi)["tareas"]}
    assert tareas["T-01"]["changelog"] == \
        "El script deja de reventar sin config y aplica los defaults documentados.", tareas["T-01"]
    assert tareas["T-01"]["checked"] == 2, "la continuación no se come los criterios"

    # 20) el patrón del campo es la FUENTE ÚNICA que replica `changelog-sync.py`. `[^\\S\\n]*` y no
    #     `\\s*`: con `re.M` sobre un bloque, `\\s*` se come el salto de línea y un campo VACÍO
    #     captura la línea siguiente entera (se publicaba `- **Estado**: completado` como resumen).
    import importlib.util as _iu
    _spec = _iu.spec_from_file_location(
        "changelog_sync_t", os.path.join(ROOT, "skills", "changelog-sync", "scripts",
                                         "changelog-sync.py"))
    _cs = _iu.module_from_spec(_spec)
    _spec.loader.exec_module(_cs)
    assert ll.CHANGELOG_FIELD_PATTERN == _cs.CHANGELOG_FIELD_PATTERN, "los dos criterios divergen"
    assert "[^\\S\\n]*" in ll.CHANGELOG_FIELD_PATTERN and "\\s*" not in ll.CHANGELOG_FIELD_PATTERN
    _b = "### T-01 — x\n\n- **Changelog**:\n- **Estado**: completado\n"
    assert _cs.RE_CAMPO_CHANGELOG.search(_b).group("txt") == "", "el campo vacío es VACÍO"

    # 21) un encabezado en NEGRITA a columna 0 (`**Subtareas**`, `**Checklist manual…**`, sin
    #     espacio tras el segundo `*`) entre los criterios y la siguiente tarea CONTINÚA el bloque
    #     de criterios sin contar como criterio EN SÍ (gap 70 de la revisión tramo 2: vuelto al
    #     comportamiento de `bcf564c` — la variante intermedia, `^[-*]\s`, exigía espacio tras el
    #     marcador y por eso cerraba el bloque en cuanto veía la negrita, cambiando el conteo de
    #     criterios en 177 tareas de 24 ledgers del repo). Sin texto adicional bajo la negrita, el
    #     conteo de la tarea de arriba no cambia.
    con_subtareas = doc(t1c2="x").replace(
        "- [x] criterio dos\n\n### T-02",
        "- [x] criterio dos\n\n**Subtareas**\n- hecha la parte A\n- hecha la parte B\n\n### T-02", 1)
    assert con_subtareas != doc(t1c2="x"), "el replace no encontró el punto de inserción"
    code, out = run(con_subtareas)
    assert code == 0, out
    tareas = {x["id"]: x for x in ll.parse_ledger(con_subtareas)["tareas"]}
    assert tareas["T-01"]["checked"] == 2 and tareas["T-01"]["unchecked"] == 0, \
        "**Subtareas** no debe alterar el conteo de criterios de T-01"

    # 21-bis) lo que SÍ sigue bloqueando `completado` es un `- [ ]` REAL bajo esa negrita (no
    # automatizable ≠ invisible para el gate): un checklist manual con un ítem de verdad sin marcar
    # cuenta como criterio pendiente, tal y como cuenta cualquier otro `- [ ]` de la tarea.
    con_checklist_pendiente_real = doc(t1c2="x").replace(
        "- [x] criterio dos\n\n### T-02",
        "- [x] criterio dos\n\n**Checklist manual (pendiente del usuario):**\n"
        "- [ ] **M-01** — verificar a mano\n\n### T-02", 1)
    code, out = run(con_checklist_pendiente_real)
    assert code == 1, "un `- [ ]` real bajo la negrita debe seguir bloqueando `completado`"
    tareas = {x["id"]: x for x in ll.parse_ledger(con_checklist_pendiente_real)["tareas"]}
    assert tareas["T-01"]["checked"] == 2 and tareas["T-01"]["unchecked"] == 1, \
        "el checklist manual con un ítem real sin marcar debe contar como criterio pendiente"

    # 22) [T-04, jira-review-comments] cabecera de revisión con paréntesis TRAS el número de
    #     intento («intento 1 (Fase 2: T-04): …») no casa con REVISION_HDR_PATTERN — ni
    #     `jira-flow.py` ni `task-brief.py` la ven — así que es un AVISO (no error: el ledger
    #     sigue siendo válido, solo esa sección queda invisible para los dos scripts).
    con_paren = doc() + ("\n## Revisión de dos lentes — intento 1 (Fase 2: T-04): 3 gaps\n\n"
                         "| # | Grado | Gap | Tarea | Corrección | Evidencia |\n"
                         "|---|---|---|---|---|---|\n"
                         "| 1 | Minor | gap | T-04 | corregido | test |\n")
    code, out = run(con_paren)
    assert code == 0, out
    assert "cabecera de revisión no casa con REVISION_HDR_PATTERN" in out, out
    assert "usa `## Revisión de dos lentes — intento N: <resumen>`" in out, out

    # 23) …pero la forma recomendada, resumen de la fase DENTRO del `: <resumen>` en vez de un
    #     paréntesis tras el número («intento 1: Fase 2 (T-04) — …»), sí casa: sin aviso.
    sin_paren = doc() + ("\n## Revisión de dos lentes — intento 1: Fase 2 (T-04) — 3 gaps\n\n"
                         "| # | Grado | Gap | Tarea | Corrección | Evidencia |\n"
                         "|---|---|---|---|---|---|\n"
                         "| 1 | Minor | gap | T-04 | corregido | test |\n")
    code, out = run(sin_paren)
    assert code == 0, out
    assert "cabecera de revisión no casa" not in out, out

    # 24) [gap #12, jira-review-comments T-03-fix1] una cabecera con paréntesis CITADA dentro de
    #     una valla de código (ejemplo de la propia doc del ledger, no una sección real) no debe
    #     avisar: `sin_vallas()` la vacía antes de mirarla.
    con_paren_en_valla = doc() + (
        "\n```\n## Revisión de dos lentes — intento 1 (Fase 2: T-04): 3 gaps\n```\n")
    code, out = run(con_paren_en_valla)
    assert code == 0, out
    assert "cabecera de revisión no casa" not in out, out

    # 25) [gap #13, jira-review-comments T-03-fix1] una cabecera con `###` (tres almohadillas) SÍ
    #     debe avisar: `REVISION_HDR_PATTERN` exige `##` exacto, así que ni `jira-flow.py` ni
    #     `task-brief.py` la ven — antes el propio aviso solo miraba `## Revisi` (dos almohadillas)
    #     y no la detectaba.
    con_h3 = doc() + ("\n### Revisión de dos lentes — intento 1: 3 gaps\n\n"
                       "| # | Grado | Gap | Tarea | Corrección | Evidencia |\n"
                       "|---|---|---|---|---|---|\n"
                       "| 1 | Minor | gap | T-04 | corregido | test |\n")
    code, out = run(con_h3)
    assert code == 0, out
    assert "cabecera de revisión no casa con REVISION_HDR_PATTERN" in out, out

    # 26) [ledger-archive] aviso (no error) de TAMAÑO por encima del 70 % del tope de lectura
    #     acotada (256 KiB, `local-read.py` MAX_BYTES): el ledger se acerca a no poder retomarse.
    #     Por debajo, ninguno.
    relleno = "\n## Notas\n\n" + ("Texto de relleno del ledger para medir el tamaño.\n" * 3700)
    grande = doc() + relleno
    assert len(grande.encode("utf-8")) > 183_500
    code, out = run(grande)
    assert code == 0, out
    assert "tope de lectura 262144 bytes" in out and "ledger-archive.py" in out, out
    assert "archivar no lo reduce ahora" in out and "--apply" not in out, out     # one open phase: nothing to archive
    code, out = run(doc() + "\n## Notas\n\n" + ("x\n" * 1000))
    assert "tope de lectura" not in out, out

    # 27) [ledger-archive] aviso por `Verificación` de más de 2.000 caracteres: la narrativa va a
    #     comparisons/ o al histórico; en el ledger, comando → resultado vigente. Hasta 2.000, nada.
    larga = doc().replace("- **Estado**: {}".format("en-progreso"),
                          "- **Estado**: en-progreso\n- **Verificación**: " + "a" * 2001, 1)
    code, out = run(larga)
    assert code == 0, out
    assert "T-02" in out and "la narrativa va a comparisons/ o al histórico" in out, out
    justa = doc().replace("- **Estado**: {}".format("en-progreso"),
                          "- **Estado**: en-progreso\n- **Verificación**: " + "a" * 2000, 1)
    code, out = run(justa)
    assert "la narrativa va a comparisons/" not in out, out

    print("test_ledger_lint: 29/29 OK")



# --- panel-redesign T-22: campo opcional `- **Cerrada**: AAAA-MM-DD` ------------------------------------------

import re as _re


def _con_cerrada(valor, *, creado=None, fecha=None, tarea="T-01"):
    """`doc()` con `- **Cerrada**: <valor>` en la tarea; `creado` (frontmatter) o `fecha` (tabla de cabecera)."""
    titulo = "Tarea uno" if tarea == "T-01" else "Tarea dos"
    texto = doc().replace(f"### {tarea} — {titulo}\n", f"### {tarea} — {titulo}\n\n- **Cerrada**: {valor}\n", 1)
    if creado:
        texto = f"---\ncreado: {creado}\n---\n" + texto
    if fecha:
        texto = texto.replace("## Resumen de progreso",
                              f"| | |\n|---|---|\n| **Fecha** | {fecha} |\n\n## Resumen de progreso", 1)
    return texto


def test_un_ledger_sin_cerrada_valida_igual_y_sin_avisos_nuevos():
    code, out = run(doc())
    assert code == 0 and "Cerrada" not in out, out


def test_cerrada_valida_no_da_incoherencias_ni_avisos():
    code, out = run(_con_cerrada("2026-10-15", creado="2026-10-01"))
    assert code == 0 and "Cerrada" not in out, out
    code, out = run(_con_cerrada("2026-10-01", creado="2026-10-01"))      # el mismo día: válido (>=)
    assert code == 0, out


def test_cerrada_con_formato_invalido_es_incoherencia_con_fichero_y_linea():
    for malo in ("ayer", "15/10/2026", "2026-1-5", "2026-02-30", "2026-10-15T10:00"):
        code, out = run(_con_cerrada(malo))
        assert code == 1, (malo, out)
        assert _re.search(r"tasks\.md:\d+: T-01: campo \*\*Cerrada\*\*", out), (malo, out)


def test_cerrada_vacia_es_incoherencia():
    code, out = run(_con_cerrada(""))
    assert code == 1 and "T-01: campo **Cerrada**" in out, out


def test_cerrada_anterior_a_la_creacion_es_incoherencia_con_la_fecha_del_frontmatter_o_de_la_tabla():
    code, out = run(_con_cerrada("2026-09-30", creado="2026-10-01"))
    assert code == 1 and "anterior a la creación (2026-10-01)" in out, out
    code, out = run(_con_cerrada("2026-09-30", fecha="2026-10-01"))
    assert code == 1 and "anterior a la creación (2026-10-01)" in out, out
    code, out = run(_con_cerrada("2026-09-30"))                           # sin fecha de creación: no se compara
    assert code == 0, out


def test_cerrada_en_una_tarea_no_completada_no_es_incoherencia():
    code, out = run(_con_cerrada("2026-10-15", tarea="T-02"))
    assert code == 0, out


def test_el_parser_expone_cerrada_y_su_linea_y_una_cerrada_indentada_no_se_la_come_la_verificacion():
    import importlib.util
    spec = importlib.util.spec_from_file_location("ledger_lint_cerrada", SCRIPT)
    ll = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ll)
    texto = ("# L\n\n## Fase 1\n\n### T-01 — a\n\n- **Estado**: completado\n- **Verificación**:\n  - `a` → 1\n"
             "  - **Cerrada**: 2026-10-15\n\n**Criterios de aceptación**\n- [x] a\n\n### T-02 — b\n\n- **Estado**: borrador\n")
    t = {x["id"]: x for x in ll.parse_ledger(texto)["tareas"]}
    assert t["T-01"]["cerrada"] == "2026-10-15" and t["T-01"]["cerrada_linea"] == 10
    assert t["T-01"]["verificacion_items"] == ["`a` → 1"] and t["T-02"]["cerrada"] is None
    assert ll.parse_ledger(texto)["creado"] is None
    assert ll.parse_ledger("---\ncreado: 2026-10-01 # día\n---\n# L\n")["creado"] == "2026-10-01"
    assert ll.parse_ledger("# L\n\n| **Fecha** | 2026-10-02 |\n")["creado"] == "2026-10-02"
    assert ll.parse_ledger("# L\n\n| **Fecha** | pronto |\n")["creado"] is None


def test_los_ledgers_del_repo_no_tienen_incoherencias_por_cerrada():
    raiz = os.path.join(ROOT, "docs", "roadmap")
    if not os.path.isdir(raiz):
        return
    for carpeta in sorted(os.listdir(raiz)):
        ruta = os.path.join(raiz, carpeta, "tasks.md")
        if os.path.isfile(ruta):
            code, out = run(open(ruta, encoding="utf-8").read())
            assert "**Cerrada**" not in out, (carpeta, out)


if __name__ == "__main__":
    main()
def test_las_filas_estado_y_fecha_de_la_cabecera_no_tienen_backtracking_cuadratico():
    """F2-9 (CWE-1333): 40.000 espacios tras la celda no pueden bloquear el parser (< 1 s)."""
    import importlib.util, time
    spec = importlib.util.spec_from_file_location("ledger_lint_redos", SCRIPT)
    ll = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ll)
    espacios = " " * 40000
    texto = (f"| **Estado** |{espacios}\n| **Fecha** |{espacios}\n\n## Fase 1\n\n### T-01 — x\n\n"
             "- **Estado**: borrador\n")
    t0 = time.monotonic()
    parsed = ll.parse_ledger(texto)
    assert time.monotonic() - t0 < 1.0
    assert parsed["creado"] is None
    ok = ll.parse_ledger("| **Estado** | en-progreso |\n| **Fecha** | 2026-10-01 |\n\n### T-01 — x\n")
    assert ok["creado"] == "2026-10-01" and ok["estado_tabla"] == "en-progreso"


# --- T-21 (deuda de T-08): con `tdd: true` una tarea completada trae `RED:` o `TDD n/a` ----------------

def _ledger_tdd(tmp, tdd, cuerpo):
    carpeta = os.path.join(tmp, "docs", "roadmap", "2026-11-01-demo")
    os.makedirs(carpeta)
    os.makedirs(os.path.join(tmp, ".claude"))
    if tdd is not None:
        with open(os.path.join(tmp, ".claude", "dev.json"), "w", encoding="utf-8") as f:
            f.write('{"tdd": %s}' % ("true" if tdd else "false"))
    ruta = os.path.join(carpeta, "tasks.md")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(doc(t1estado="completado") .replace("- **Estado**: completado\n", "- **Estado**: completado\n" + cuerpo, 1))
    r = subprocess.run([sys.executable, SCRIPT, ruta], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.stdout


def test_tdd_true_avisa_de_la_tarea_completada_sin_red_ni_tdd_na():
    with tempfile.TemporaryDirectory() as tmp:
        out = _ledger_tdd(tmp, True, "")
    assert "T-01" in out and "RED:" in out and "TDD n/a" in out, out
    assert "incoherencias" in out and "0 incoherencias" in out      # es un aviso, nunca un error


def test_la_evidencia_del_rojo_o_tdd_na_silencia_el_aviso():
    for cuerpo in ("\nRED: `pytest` falló con 1 failed · 2026-11-10.\n", "\nRED fix1: `pytest` falló · 2026-11-10.\n",
                   "\nTDD n/a: solo prosa.\n"):
        with tempfile.TemporaryDirectory() as tmp:
            out = _ledger_tdd(tmp, True, cuerpo)
        assert "sin evidencia" not in out, (cuerpo, out)


def test_sin_tdd_true_no_hay_aviso():
    for tdd in (False, None):
        with tempfile.TemporaryDirectory() as tmp:
            out = _ledger_tdd(tmp, tdd, "")
        assert "sin evidencia" not in out, (tdd, out)


def test_suite_legada_main():
    """T-23 fix1 (gap 1): los casos de `main()` solo colgaban de `__main__`; la CI ya no ejecuta scripts,
    así que pytest los recoge por aquí (`test_ningun_caso_de_la_ci_queda_solo_en_main`)."""
    main()


# --- plugin-audit-2 T-14: freno de tokens del ledger (umbral 40-60 KB, configurable) ---
def _run_args(text, *extra):
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "tasks.md")
        open(p, "w", encoding="utf-8").write(text)
        r = subprocess.run([sys.executable, SCRIPT, p, *extra], capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        return r.returncode, r.stdout


def _ledger_de(kb):
    linea = "Texto de relleno del ledger para medir el tamaño.\n"
    texto = doc() + "\n## Notas\n\n"
    return texto + linea * ((kb * 1024 - len(texto.encode("utf-8"))) // len(linea.encode("utf-8")))


def test_umbral_tokens_un_ledger_de_70_kb_avisa_y_nombra_ledger_archive():
    texto = _ledger_de(70)
    assert 65_000 < len(texto.encode("utf-8")) < 75_000
    code, out = _run_args(texto)
    assert code == 0, out
    assert "ledger-archive.py" in out, out
    assert "archivar no lo reduce ahora" in out and "--apply" not in out, out     # one open phase: nothing to archive


def test_umbral_tokens_por_defecto_a_60_kb_como_mucho_y_configurable():
    import importlib.util
    spec = importlib.util.spec_from_file_location("ll_t14", SCRIPT)
    ll = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ll)
    assert 40_000 <= ll.UMBRAL_TAMANO_BYTES <= 60_000
    texto = _ledger_de(70)
    code, out = _run_args(texto, "--umbral-bytes", "100000")
    assert code == 0 and "ledger-archive.py" not in out, out
    code, out = _run_args(_ledger_de(30), "--umbral-bytes", "20000")
    assert code == 0 and "ledger-archive.py" in out, out


def test_umbral_tokens_un_ledger_pequeno_no_avisa():
    code, out = _run_args(_ledger_de(20))
    assert code == 0 and "ledger-archive.py" not in out, out


def test_umbral_tokens_mide_en_bytes_sin_redondear():
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "tasks.md")
        raw = _ledger_de(59).encode("utf-8")
        with open(p, "wb") as f:
            f.write(raw)
        r = subprocess.run([sys.executable, SCRIPT, p, "--umbral-bytes", "60000"],
                           capture_output=True, text=True, encoding="utf-8")
    assert len(raw) > 60_000 and r.returncode == 0
    assert f"ledger de {len(raw)} bytes (aviso a 60000 bytes" in r.stdout


def test_umbral_tokens_rechaza_valores_no_positivos():
    for valor in ("0", "-1"):
        code, out = _run_args(doc(), "--umbral-bytes", valor)
        assert code == 2 and not out


# ---------------------------------------------------------------------------------------------
# T-14 (auditoria-astra): registro estructurado de revisión, recuentos en palabras, decisiones y
# migración en seco. Las copias fijas de `tests/fixtures/ledger-copies/` sustituyen a los ledgers
# reales (T-12): la migración se prueba sobre ellas, nunca sobre `docs/roadmap/`.
COPIES = os.path.join(ROOT, "tests", "fixtures", "ledger-copies")


def _run_cli(*args):
    r = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.returncode, r.stdout


def test_recuento_en_palabras_avisa_y_deja_la_tarea_indeterminada():
    for cabecera in ("dos Important", "Important: 2", "2 Importantes", "varios Critical", "tres Critical"):
        raw = doc() + f"""
## Revisión de dos lentes — intento 1: Fase 1 (T-01) — {cabecera}

| # | Grado | Gap | Tarea | Corrección | Evidencia |
| 1 | Important | Missing check | T-01 | corregido | — |
"""
        code, out = run(raw)
        assert code == 0 and "recuento de gaps sin filas legibles suficientes" in out, (cabecera, out)
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "tasks.md")
            open(p, "w", encoding="utf-8").write(raw)
            code, out = _run_cli(p, "--decisiones")
        decision = {d["tarea"]: d for d in json.loads(out)}["T-01"]
        assert code == 0 and decision["resultado"] == "indeterminada", (cabecera, decision)
        assert any("declara mas gaps" in m for m in decision["motivos"])


def test_recuento_en_palabras_que_cuadra_no_avisa():
    raw = doc() + """
## Revisión de dos lentes — intento 1: Fase 1 (T-01) — un Important, cero Critical

| # | Grado | Gap | Tarea | Corrección | Evidencia |
| 1 | Important | Missing check | T-01 | corregido | — |
"""
    code, out = run(raw)
    assert code == 0 and "recuento" not in out, out


def test_registro_estructurado_invalido_avisa_con_su_linea():
    raw = doc() + """
## Revisión de dos lentes — intento 1: Fase 1 (T-01)

**Veredicto del plugin**: limpio

```revision-registro
{"registro": "revision", "version": 2}
```
"""
    code, out = run(raw)
    linea = raw.splitlines().index("```revision-registro") + 1
    assert code == 0 and f"línea {linea}: registro de revisión no válido" in out, out
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "tasks.md")
        open(p, "w", encoding="utf-8").write(raw)
        code, out = _run_cli(p, "--decisiones")
    decision = {d["tarea"]: d for d in json.loads(out)}["T-01"]
    assert decision["resultado"] == "indeterminada" and "registro invalido" in decision["motivos"][0]


def test_migracion_revisiones_en_seco_no_aprueba_sin_evidencia():
    paths = sorted(os.path.join(COPIES, slug, "tasks.md") for slug in os.listdir(COPIES)
                   if os.path.isfile(os.path.join(COPIES, slug, "tasks.md")))
    before = {p: open(p, "rb").read() for p in paths}
    code, out = _run_cli("--migracion-revisiones", *paths)
    assert code == 0, out
    assert "pasan a aprobadas sin evidencia: 0" in out
    assert "indeterminada" in out          # hay trazas históricas incompletas, y quedan a la vista
    assert all(open(p, "rb").read() == raw for p, raw in before.items())   # en seco: nada escrito


def test_migracion_revisiones_cuenta_una_aprobacion_recuperada():
    spec = importlib.util.spec_from_file_location("ll_t14", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    raw = doc() + """
## Revisión de dos lentes — intento 1: Fase 1 (T-01) — sin gaps
"""
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "tasks.md")
        open(p, "w", encoding="utf-8").write(raw)
        mod.decision_revision = lambda *a, **k: {"resultado": "limpia", "pendientes": [], "motivos": [],
                                                 "fuente": "prosa", "intento": 1}
        mod.filas_pendientes_de_tarea = lambda secciones, tarea: (None, [])
        assert hasattr(mod, "migracion_revisiones"), "falta migracion_revisiones (T-14)"
        rows, gained = mod.migracion_revisiones([p])
    assert {row["tarea"] for row in gained} == {"T-01", "T-02"}
