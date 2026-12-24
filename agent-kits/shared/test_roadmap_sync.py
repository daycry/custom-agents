"""Tests de roadmap-sync.py (plugin-audit-2 T-42): el plugin mantiene el roadmap al día por sí mismo.

Estado del ledger, del plan, de la spec y de la evaluación, y la fila del índice `docs/roadmap/README.md`,
derivados de los estados de las tareas y de los artefactos (tabla de transiciones de `phase6-close.md`).
Disparadores: `ledger-write.py verdict`, `retro-gate.py --sync` y la puerta de `/pm-cycle` (`gate`).
fix1: el ledger solo se cierra con `--cerrar` (Fase 6) y la evaluación solo la mueve `gate` (gaps 1-2).
Ejecutar: python -m pytest -q agent-kits/shared/test_roadmap_sync.py
"""
import importlib.util
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

KIT = Path(__file__).resolve().parent
SCRIPT = KIT / "roadmap-sync.py"

INDICE = """# Roadmap

| Fecha | Iniciativa | Tiempo | Coste | Artefactos |
|-------|-----------|--------|-------|-----------|
{filas}
**Calibración:** texto que no se toca.
"""
CALIBRATION = """# CALIBRATION

| Fecha | Iniciativa | Desv. producción | Desv. tokens | tokens/hora (medido) | Causa principal | Ajuste sugerido |
|---|---|---|---|---|---|---|
{filas}"""
RETRO = "# Retro — demo\n\n## Causas\n\n- una causa real\n"


@pytest.fixture(autouse=True)
def _cache_aislada(tmp_path_factory, monkeypatch):
    """La caché de la comprobación de sesión vive fuera del proyecto (fix2): en los tests, en un directorio propio."""
    monkeypatch.setenv("CUSTOM_AGENTS_CACHE_DIR", str(tmp_path_factory.mktemp("cache-usuario")))


def ledger(estado="en-progreso", estados=("completado", "completado"), comentario=""):
    tareas = "".join(
        f"### T-0{i} — tarea {i}\n\n- **Estado**: {e}\n\n**Criterios de aceptación**\n- [{'x' if e == 'completado' else ' '}] c{i}\n\n"
        for i, e in enumerate(estados, 1))
    return (f"---\ntasks: demo\nestado: {estado}{comentario}\n---\n\n# Demo\n\n"
            f"## Fase 1 — Única\n\n{tareas}")


def artefacto(clave, estado, comentario=""):
    return f"---\n{clave}: demo\nestado: {estado}{comentario}\n---\n\n# {clave.capitalize()} demo\n\nCuerpo.\n"


def proyecto(tmp_path, filas_indice="", filas_cal=""):
    roadmap = tmp_path / "docs" / "roadmap"
    roadmap.mkdir(parents=True)
    (roadmap / "README.md").write_text(INDICE.format(filas=filas_indice), encoding="utf-8")
    (roadmap / "CALIBRATION.md").write_text(CALIBRATION.format(filas=filas_cal), encoding="utf-8")
    return roadmap


def iniciativa(roadmap, nombre, **ficheros):
    carpeta = roadmap / nombre
    carpeta.mkdir()
    nombres = {"spec": "spec.md", "evaluation": "evaluation.md", "design": "design.md",
               "plan": "improvement-plan.md", "tasks": "tasks.md", "retro": "retro.md"}
    for clave, texto in ficheros.items():
        (carpeta / nombres[clave]).write_text(texto, encoding="utf-8")
    return carpeta


def run(*args, cwd=None):
    r = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True,
                       encoding="utf-8", errors="replace", cwd=cwd, timeout=30)
    return r.returncode, r.stdout, r.stderr


def run_json(*args, **kw):
    code, out, err = run(*args, "--json", **kw)
    assert out.strip(), err
    return code, json.loads(out)


def snapshot(root):
    return {p: p.read_bytes() for p in sorted(Path(root).rglob("*")) if p.is_file()}


def fila(nombre, iniciativa_txt, enlaces):
    return f"| {nombre[:10]} | {iniciativa_txt} | No estimado | No medido | {enlaces} |"


# ---------------------------------------------------------------- derivación de estados

def test_ledger_al_100_pasa_a_completado_conserva_comentario_y_es_idempotente(tmp_path):
    roadmap = proyecto(tmp_path)
    c = iniciativa(roadmap, "2026-01-01-demo", tasks=ledger(comentario="   # comentario"))
    code, out = run_json(c, "--cerrar")
    assert code == 0
    assert "estado: completado   # comentario" in (c / "tasks.md").read_text(encoding="utf-8")
    assert {"iniciativa": "2026-01-01-demo", "tipo": "ledger", "artefacto": "tasks.md",
            "de": "en-progreso", "a": "completado"} in out["cambios"]
    antes = snapshot(tmp_path)
    code, out = run_json(c, "--cerrar")
    assert code == 0 and out["changed"] is False and snapshot(tmp_path) == antes


def test_ledger_tabla_de_cabecera_sin_frontmatter(tmp_path):
    roadmap = proyecto(tmp_path)
    texto = ("# Checklist — demo\n\n| | |\n|---|---|\n| **Estado** | en-progreso |\n\n## Fase 1 — Única\n\n"
             "### T-01 — t\n\n- **Estado**: completado\n\n**Criterios de aceptación**\n- [x] a\n")
    c = iniciativa(roadmap, "2026-01-01-demo", tasks=texto)
    assert run(c, "--cerrar")[0] == 0
    assert "| **Estado** | completado |" in (c / "tasks.md").read_text(encoding="utf-8")


def test_retro_hecha_cierra_plan_y_spec(tmp_path):
    roadmap = proyecto(tmp_path, filas_cal="| 2026-01-09 | demo | −1 % | −1 % | 1 | causa | ajuste |\n")
    c = iniciativa(roadmap, "2026-01-01-demo", tasks=ledger("completado"), retro=RETRO,
                   spec=artefacto("spec", "aprobada"), evaluation=artefacto("evaluacion", "completado"),
                   plan=artefacto("plan", "en-progreso", "       # F1 completada"))
    code, out = run_json(c)
    assert code == 0
    assert "estado: implementada" in (c / "spec.md").read_text(encoding="utf-8")
    assert "estado: completado       # F1 completada" in (c / "improvement-plan.md").read_text(encoding="utf-8")
    assert not [a for a in out["avisos"] if a["tipo"] == "retro-pendiente"]


def test_sin_retro_no_cierra_spec_y_avisa_retro_pendiente(tmp_path):
    roadmap = proyecto(tmp_path)
    c = iniciativa(roadmap, "2026-01-01-demo", tasks=ledger(), spec=artefacto("spec", "aprobada"),
                   plan=artefacto("plan", "en-progreso"))
    code, out = run_json(c, "--cerrar")
    assert code == 0
    assert "estado: aprobada" in (c / "spec.md").read_text(encoding="utf-8")
    assert "estado: en-progreso" in (c / "improvement-plan.md").read_text(encoding="utf-8")
    assert "estado: completado" in (c / "tasks.md").read_text(encoding="utf-8")
    assert [a["tipo"] for a in out["avisos"] if a["iniciativa"] == "2026-01-01-demo"] == ["retro-pendiente"]


def test_sync_no_cierra_la_evaluacion_sin_go(tmp_path):
    """Gap 1: con la spec `aprobada` (la aprueba el analyst ANTES de evaluar) la evaluación espera la puerta;
    el sync no la deriva ni la cuenta como desfase, y `gate --decision no-go` sigue funcionando."""
    roadmap = proyecto(tmp_path)
    c = iniciativa(roadmap, "2026-01-01-demo", spec=artefacto("spec", "aprobada"),
                   evaluation=artefacto("evaluacion", "en-revision"))
    code, out = run_json(roadmap, "--check")
    assert not [d for d in out["desfases"] if d["tipo"] == "evaluacion"]
    assert run(roadmap)[0] == 0
    assert "estado: en-revision" in (c / "evaluation.md").read_text(encoding="utf-8")
    code, out = run_json("gate", c, "--decision", "no-go")
    assert code == 0, out
    assert "estado: cancelado" in (c / "evaluation.md").read_text(encoding="utf-8")


def test_nunca_rebaja_un_estado_y_reporta_el_adelantado(tmp_path):
    # fix1 (gap 2): un ledger `completado` con una tarea reabierta SÍ vuelve a `en-progreso` (única excepción,
    # con la tarea como evidencia); lo adelantado sin evidencia —spec `implementada` con el ledger abierto— no.
    roadmap = proyecto(tmp_path)
    c = iniciativa(roadmap, "2026-01-01-demo", tasks=ledger("en-progreso", ("completado", "en-progreso")),
                   spec=artefacto("spec", "implementada"))
    antes = (c / "spec.md").read_bytes()
    code, out = run_json(c)
    assert (c / "spec.md").read_bytes() == antes
    assert [a["tipo"] for a in out["avisos"]] == ["adelantado"]
    assert not [d for d in out["desfases"] if d["artefacto"] == "spec.md"]


def test_via_rapida_solo_tasks(tmp_path):
    roadmap = proyecto(tmp_path)
    c = iniciativa(roadmap, "2026-01-01-rapida", tasks=ledger())
    assert run(c, "--cerrar")[0] == 0
    assert "estado: completado" in (c / "tasks.md").read_text(encoding="utf-8")
    assert "[tasks](2026-01-01-rapida/tasks.md)" in (roadmap / "README.md").read_text(encoding="utf-8")


def test_dry_run_no_escribe_nada(tmp_path):
    roadmap = proyecto(tmp_path)
    iniciativa(roadmap, "2026-01-01-demo", tasks=ledger())
    antes = snapshot(tmp_path)
    code, out = run_json(roadmap, "--dry-run")
    assert code == 0 and out["cambios"] and snapshot(tmp_path) == antes


def test_sin_indice_no_lo_crea(tmp_path):
    roadmap = proyecto(tmp_path)
    (roadmap / "README.md").unlink()
    c = iniciativa(roadmap, "2026-01-01-demo", tasks=ledger())
    code, out = run_json(c, "--cerrar")
    assert code == 0 and not (roadmap / "README.md").exists()
    assert "estado: completado" in (c / "tasks.md").read_text(encoding="utf-8")


# ---------------------------------------------------------------- índice

def test_indice_regenera_solo_su_fila(tmp_path):
    otra = fila("2026-01-02-otra", "otra — algo `con | pipe`", "[tasks](2026-01-02-otra/tasks.md)")
    propia = fila("2026-01-01-demo", "demo — texto del autor", "[tasks](2026-01-01-demo/tasks.md)")
    roadmap = proyecto(tmp_path, filas_indice=otra + "\n" + propia)
    c = iniciativa(roadmap, "2026-01-01-demo", tasks=ledger(), spec=artefacto("spec", "aprobada"))
    assert run(c, "--cerrar")[0] == 0
    lineas = (roadmap / "README.md").read_text(encoding="utf-8").splitlines()
    assert otra in lineas, "la fila de otra iniciativa no se toca"
    nueva = next(l for l in lineas if "2026-01-01-demo/" in l)
    assert "demo — texto del autor · estado: completada, retro pendiente |" in nueva
    assert nueva.endswith("[tasks](2026-01-01-demo/tasks.md) · [spec](2026-01-01-demo/spec.md) |")
    assert "**Calibración:** texto que no se toca." in lineas
    antes = snapshot(tmp_path)
    assert run(c, "--cerrar")[0] == 0 and snapshot(tmp_path) == antes


def test_indice_respeta_el_separador_de_la_fila(tmp_path):
    propia = fila("2026-01-01-demo", "demo · estado: en curso", "[tasks](2026-01-01-demo/tasks.md)")
    propia = propia.replace("[tasks](2026-01-01-demo/tasks.md)",
                            "[plan](2026-01-01-demo/improvement-plan.md) / [tasks](2026-01-01-demo/tasks.md)")
    roadmap = proyecto(tmp_path, filas_indice=propia)
    iniciativa(roadmap, "2026-01-01-demo", tasks=ledger("en-progreso", ("en-progreso",)),
               plan=artefacto("plan", "en-progreso"), spec=artefacto("spec", "aprobada"))
    assert run(roadmap)[0] == 0
    texto = (roadmap / "README.md").read_text(encoding="utf-8")
    assert "/ [tasks](2026-01-01-demo/tasks.md) / [spec](2026-01-01-demo/spec.md) |" in texto
    assert texto.count("estado: en curso") == 1


def test_indice_anade_la_fila_que_falta(tmp_path):
    roadmap = proyecto(tmp_path)
    iniciativa(roadmap, "2026-01-05-nueva", spec=artefacto("spec", "borrador"))
    assert run(roadmap)[0] == 0
    texto = (roadmap / "README.md").read_text(encoding="utf-8")
    assert ("| 2026-01-05 | nueva — Spec demo · estado: solo spec | — | — | "
            "[spec](2026-01-05-nueva/spec.md) |") in texto


EVALUACION = ("---\nevaluacion: demo\nestado: completado\n---\n\n# Evaluación\n\n| | |\n|---|---|\n"
              "| **Esfuerzo humano** | {horas} |\n| **Coste** | {coste} |\n")
TOTAL = ("\n## Resumen de progreso\n\n| Fase | Completadas | Total | Progreso | Humanas (real / est.) |\n"
         "|---|---|---|---|---|\n| **TOTAL** | **1** | **2** | **50%** | **0 / {est}h** |\n")


@pytest.mark.parametrize(("horas", "coste", "celdas"), [
    ("144 h (120 h base +20 %)", "≈ 7.646 € (antes ≈ 5.486 €)", "144 h (estimado) | ≈ 7.646 € (estimado)"),
    ("50h humanas", "2,500 EUR", "50 h (estimado) | 2,500 € (estimado)"),
    ("no estimado", "no estimado", "— | —"),
])
def test_la_fila_nueva_muestra_las_cifras_de_la_evaluacion_y_repetir_no_la_cambia(tmp_path, horas, coste, celdas):
    a_mano = fila("2026-01-01-hecha", "hecha · estado: solo spec", "[spec](2026-01-01-hecha/spec.md)")
    roadmap = proyecto(tmp_path, filas_indice=a_mano)
    iniciativa(roadmap, "2026-01-01-hecha", spec=artefacto("spec", "borrador"),
               evaluation=EVALUACION.format(horas="9 h", coste="450 €"))
    iniciativa(roadmap, "2026-01-05-nueva", spec=artefacto("spec", "borrador"),
               evaluation=EVALUACION.format(horas=horas, coste=coste))
    assert run(roadmap)[0] == 0
    texto = (roadmap / "README.md").read_text(encoding="utf-8")
    assert f"| 2026-01-05 | nueva — Spec demo · estado: evaluada | {celdas} | " in texto
    assert "| 2026-01-01 | hecha · estado: evaluada | No estimado | No medido | " in texto   # sus cifras no se tocan
    antes = snapshot(tmp_path)
    assert run(roadmap)[0] == 0 and snapshot(tmp_path) == antes


@pytest.mark.parametrize(("total", "horas"), [(TOTAL.format(est="184,5"), "184,5 h (estimado)"), ("", "—")])
def test_sin_evaluacion_las_horas_salen_del_ledger_o_son_un_guion(tmp_path, total, horas):
    roadmap = proyecto(tmp_path)
    iniciativa(roadmap, "2026-01-05-nueva", tasks=ledger("en-progreso", ("en-progreso",)) + total)
    assert run(roadmap)[0] == 0
    texto = (roadmap / "README.md").read_text(encoding="utf-8")
    assert f" · estado: en curso | {horas} | — | [tasks](2026-01-05-nueva/tasks.md) |" in texto


def _celdas_de(roadmap, nombre):
    """{columna: celda} de la fila de `nombre`, según la cabecera de la tabla."""
    lineas = (roadmap / "README.md").read_text(encoding="utf-8").splitlines()
    cabecera = next(linea for linea in lineas if linea.startswith("| Fecha"))
    propia = next(linea for linea in lineas if f"({nombre}/" in linea)
    return dict(zip([c.strip() for c in cabecera.strip("|").split("|")], [c.strip() for c in propia.strip("|").split(" | ")]))


@pytest.mark.parametrize("disparador", ["sincronizar", "go"])
def test_la_fila_que_nacio_con_la_spec_recibe_las_cifras_cuando_llega_la_evaluacion(tmp_path, disparador):
    roadmap = proyecto(tmp_path)
    c = iniciativa(roadmap, "2026-01-05-nueva", spec=artefacto("spec", "borrador"))
    assert run(roadmap)[0] == 0 and _celdas_de(roadmap, c.name)["Tiempo"] == "—"
    evaluacion = EVALUACION.format(horas="144 h", coste="7.646 €").replace("completado", "en-revision")
    (c / "evaluation.md").write_text(evaluacion, encoding="utf-8")
    assert (run(roadmap) if disparador == "sincronizar" else run("gate", c, "--decision", "go"))[0] == 0
    celdas = _celdas_de(roadmap, c.name)
    assert (celdas["Tiempo"], celdas["Coste"]) == ("144 h (estimado)", "7.646 € (estimado)")
    antes = snapshot(tmp_path)
    assert run(roadmap)[0] == 0 and snapshot(tmp_path) == antes


@pytest.mark.parametrize(("identidad", "tiempo", "coste", "esperado"), [
    # Fila del generador: `<slug> — <título de un artefacto>`. Solo se rellena lo que él escribe cuando no hay dato.
    ("nueva — Spec demo", "No estimado", "No medido", ("144 h (estimado)", "7.646 € (estimado)")),
    ("nueva — Spec demo", "3 días", "—", ("3 días", "7.646 € (estimado)")),
    ("nueva — Spec demo", "No estimado (corrección)", "9 €", ("No estimado (corrección)", "9 €")),
    # Fila redactada a mano: no se toca ninguna celda, tampoco sus guiones.
    ("nueva: la buena", "No estimado", "—", ("No estimado", "—")),
    ("nueva — otra cosa contada a mano", "—", "No medido", ("—", "No medido")),
])
def test_solo_se_rellenan_las_celdas_que_escribio_el_generador(tmp_path, identidad, tiempo, coste, esperado):
    nombre = "2026-01-05-nueva"
    roadmap = proyecto(tmp_path, filas_indice=f"| 2026-01-05 | {identidad} · estado: solo spec | {tiempo} | {coste} | "
                                              f"[spec]({nombre}/spec.md) |")
    iniciativa(roadmap, nombre, spec=artefacto("spec", "borrador"), evaluation=EVALUACION.format(horas="144 h", coste="7.646 €"))
    assert run(roadmap)[0] == 0
    celdas = _celdas_de(roadmap, nombre)
    assert (celdas["Tiempo"], celdas["Coste"]) == esperado
    assert celdas["Iniciativa"] == f"{identidad} · estado: evaluada"


@pytest.mark.parametrize("columnas", [
    ("Fecha", "Iniciativa", "Coste", "Tiempo", "Artefactos"),
    ("Fecha", "Iniciativa", "Responsable", "Tiempo", "Prioridad", "Coste", "Artefactos"),
    ("Fecha", "Prioridad", "Iniciativa", "Coste", "Artefactos"),
    ("Fecha", "Iniciativa", "Coste real", "Horas reales", "Tiempo", "Artefactos"),
    ("Fecha", "Slug", "Estado", "Coste estimado", "Horas", "Spec", "Evaluación", "Plan"),
])
def test_cada_cifra_va_a_la_columna_que_la_nombra_y_lo_desconocido_lleva_guion(tmp_path, columnas):
    roadmap = proyecto(tmp_path)
    tabla = "# R\n\n| " + " | ".join(columnas) + " |\n" + "|---" * len(columnas) + "|\n"
    (roadmap / "README.md").write_text(tabla, encoding="utf-8")
    iniciativa(roadmap, "2026-01-05-nueva", spec=artefacto("spec", "borrador"), evaluation=EVALUACION.format(horas="144 h", coste="7.646 €"))
    assert run(roadmap)[0] == 0
    celdas = _celdas_de(roadmap, "2026-01-05-nueva")
    cifras = {"Coste": "7.646 € (estimado)", "Coste estimado": "7.646 € (estimado)", "Tiempo": "144 h (estimado)", "Horas": "144 h (estimado)"}
    for columna in columnas:
        if columna in cifras:
            assert celdas[columna] == cifras[columna], columna
        elif columna not in ("Fecha", "Iniciativa", "Slug", "Estado", "Artefactos", "Spec", "Evaluación"):
            assert celdas[columna] == "—", columna
    assert "nueva" in celdas.get("Iniciativa", celdas.get("Slug"))
    antes = snapshot(tmp_path)
    assert run(roadmap)[0] == 0 and snapshot(tmp_path) == antes


def test_una_cifra_unica_con_su_desglose_entre_parentesis_llega_al_indice(tmp_path):
    roadmap = proyecto(tmp_path)
    iniciativa(roadmap, "2026-01-05-nueva", spec=artefacto("spec", "borrador"), evaluation=EVALUACION.format(
        horas="90 h (75 h base + 15 h de margen)", coste="~4.540 € (3.785 € base; 4.500 € horas + ~40 € tokens)"))
    assert run(roadmap)[0] == 0
    celdas = _celdas_de(roadmap, "2026-01-05-nueva")
    assert (celdas["Tiempo"], celdas["Coste"]) == ("90 h (estimado)", "~ 4.540 € (estimado)")


@pytest.mark.parametrize(("horas", "coste"), [
    ("12-16 h", "1.200-1.600 €"), ("60 h × 2", "60 h × 50 €/h = 3.000 €"), ("5 días (40 h)", "300 € + 20 €"),
    ("entre 10 h y 20 h", "7.808 € · núcleo sin opcionales: 6.823 €"), ("40 h/semana", "50 €/h"), ("1.2.3 h", "12,34,5 €"),
])
def test_un_calculo_un_rango_o_un_texto_no_dan_cifra(tmp_path, horas, coste):
    roadmap = proyecto(tmp_path)
    iniciativa(roadmap, "2026-01-05-nueva", spec=artefacto("spec", "borrador"), evaluation=EVALUACION.format(horas=horas, coste=coste))
    assert run(roadmap)[0] == 0
    celdas = _celdas_de(roadmap, "2026-01-05-nueva")
    assert (celdas["Tiempo"], celdas["Coste"]) == ("—", "—")


# ---------------------------------------------------------------- --check

def test_check_detecta_los_cinco_tipos_y_la_puesta_al_dia_los_deja_en_cero(tmp_path):
    cal = "".join(f"| 2026-01-09 | {s} | −1 % | −1 % | 1 | c | a |\n" for s in ("plan-rancio", "spec-rancia"))
    roadmap = proyecto(tmp_path, filas_cal=cal)
    iniciativa(roadmap, "2026-01-01-ledger-rancio", tasks=ledger("borrador", ("completado", "en-progreso")))
    iniciativa(roadmap, "2026-01-02-plan-rancio", tasks=ledger("completado"), retro=RETRO,
               plan=artefacto("plan", "en-progreso"))
    iniciativa(roadmap, "2026-01-03-spec-rancia", tasks=ledger("completado"), retro=RETRO,
               spec=artefacto("spec", "aprobada"))
    # fix1 (gap 1): la evaluación ya no es un desfase del sync — la mueve solo la puerta (`gate`).
    iniciativa(roadmap, "2026-01-04-eval-rancia", spec=artefacto("spec", "aprobada"),
               evaluation=artefacto("evaluacion", "en-revision"))
    code, out = run_json(roadmap, "--check")
    assert code == 1
    tipos = {d["tipo"] for d in out["desfases"]}
    assert tipos == {"ledger", "plan", "spec", "indice"}
    code, out_text, _ = run(roadmap, "--check")
    assert code == 1 and "desfase ledger" in out_text
    assert run(roadmap)[0] == 0
    code, out = run_json(roadmap, "--check")
    assert code == 0 and out["desfases"] == []
    assert "estado: en-progreso" in (roadmap / "2026-01-01-ledger-rancio" / "tasks.md").read_text(encoding="utf-8")


def test_carpeta_inexistente_exit_2(tmp_path):
    proyecto(tmp_path)
    assert run(tmp_path / "docs" / "roadmap" / "2026-01-01-nada", "--check")[0] == 2


# ---------------------------------------------------------------- disparadores

def _escritor(ledger_path, *args):
    return subprocess.run([sys.executable, str(KIT / "ledger-write.py"), args[0], str(ledger_path), *args[1:], "--json"],
                          capture_output=True, encoding="utf-8", timeout=30, cwd=ledger_path.parents[3])


def test_disparador_verdict_limpio_al_100_sincroniza_ledger_e_indice(tmp_path):
    roadmap = proyecto(tmp_path)
    c = iniciativa(roadmap, "2026-01-01-demo", tasks=ledger("en-progreso", ("en-progreso", "en-progreso")).replace(
        "- [ ] c1", "- [x] c1").replace("- [ ] c2", "- [x] c2"))
    tareas = ("--tasks", "T-01,T-02", "--attempt", "1")
    r = _escritor(c / "tasks.md", "review", *tareas, "--summary", "Demo")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "estado: en-progreso" in (c / "tasks.md").read_text(encoding="utf-8")
    # T-02 (auditoria-astra): el veredicto limpio exige antes el registro de las lentes.
    entrada = tmp_path / "registro.json"
    entrada.write_text(json.dumps({
        "lentes": {"A": "sin-hallazgos", "B": "sin-hallazgos", "C": "no-aplica", "D": "no-aplica"},
        "hallazgos": [], "seleccion": {"rango": "b22dcba..c897f3d", "C": {"marcada": False, "motivo": "sin motivos"},
                                       "D": {"marcada": False, "motivo": "sin motivos"}}}), encoding="utf-8")
    r = _escritor(c / "tasks.md", "record", *tareas, "--input", str(entrada))
    assert r.returncode == 0, r.stdout + r.stderr
    r = _escritor(c / "tasks.md", "verdict", *tareas, "--result", "limpio")
    assert r.returncode == 0, r.stdout + r.stderr
    # fix1 (gap 2): el veredicto de la Fase 3 no cierra el ledger (falta qa y la Fase 6); el índice sí.
    assert "estado: en-progreso" in (c / "tasks.md").read_text(encoding="utf-8")
    assert "· estado: en curso" in (roadmap / "README.md").read_text(encoding="utf-8")
    assert json.loads(r.stdout)["roadmap_sync"]["cambios"]


def test_disparador_retro_gate_sync_cierra_spec_y_plan(tmp_path):
    roadmap = proyecto(tmp_path, filas_cal="| 2026-01-09 | demo | −1 % | −1 % | 1 | c | a |\n")
    c = iniciativa(roadmap, "2026-01-01-demo", tasks=ledger("completado"), retro=RETRO,
                   spec=artefacto("spec", "aprobada"), plan=artefacto("plan", "en-progreso"))
    gate = [sys.executable, str(KIT / "retro-gate.py"), str(c)]
    antes = snapshot(tmp_path)
    assert subprocess.run(gate, capture_output=True, timeout=30).returncode == 0
    assert snapshot(tmp_path) == antes, "sin --sync la puerta solo lee"
    r = subprocess.run(gate + ["--sync"], capture_output=True, encoding="utf-8", timeout=30)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "estado: implementada" in (c / "spec.md").read_text(encoding="utf-8")
    assert "estado: completado" in (c / "improvement-plan.md").read_text(encoding="utf-8")
    assert "· estado: cerrada" in (roadmap / "README.md").read_text(encoding="utf-8")


def test_disparador_retro_gate_sync_con_puerta_cerrada_no_cierra_la_spec(tmp_path):
    roadmap = proyecto(tmp_path)
    c = iniciativa(roadmap, "2026-01-01-demo", tasks=ledger("completado"), spec=artefacto("spec", "aprobada"))
    r = subprocess.run([sys.executable, str(KIT / "retro-gate.py"), str(c), "--sync"],
                       capture_output=True, encoding="utf-8", timeout=30)
    assert r.returncode == 1
    assert "estado: aprobada" in (c / "spec.md").read_text(encoding="utf-8")


def test_disparador_puerta_pm_cycle_go_y_no_go(tmp_path):
    roadmap = proyecto(tmp_path)
    go = iniciativa(roadmap, "2026-01-01-go", spec=artefacto("spec", "borrador"),
                    evaluation=artefacto("evaluacion", "en-revision"))
    code, out = run_json("gate", go, "--decision", "go")
    assert code == 0, out
    assert "estado: aprobada" in (go / "spec.md").read_text(encoding="utf-8")
    assert "estado: completado" in (go / "evaluation.md").read_text(encoding="utf-8")
    assert "go — Spec demo · estado: evaluada" in (roadmap / "README.md").read_text(encoding="utf-8")
    nogo = iniciativa(roadmap, "2026-01-02-nogo", spec=artefacto("spec", "borrador"),
                      evaluation=artefacto("evaluacion", "en-revision"))
    assert run("gate", nogo, "--decision", "no-go", "--descartar")[0] == 0
    assert "estado: obsoleta" in (nogo / "spec.md").read_text(encoding="utf-8")
    assert "estado: cancelado" in (nogo / "evaluation.md").read_text(encoding="utf-8")
    assert "· estado: cancelada" in (roadmap / "README.md").read_text(encoding="utf-8")
    # La puerta no reabre una decisión ya tomada (nunca rebaja).
    assert run("gate", go, "--decision", "no-go")[0] == 1
    assert "estado: completado" in (go / "evaluation.md").read_text(encoding="utf-8")


def test_modulo_importable_para_los_disparadores():
    spec = importlib.util.spec_from_file_location("roadmap_sync", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert callable(mod.sincronizar) and callable(mod.comprobar)


# ---------------------------------------------------------------- fix1 de T-42 (revisión intento 1)

def _mod():
    spec = importlib.util.spec_from_file_location("roadmap_sync_fix1", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_verdict_limpio_sin_cierre_deja_el_ledger_en_progreso(tmp_path):
    """Gap 2: tareas al 100 % sin la autorización de la Fase 6 → el ledger sigue `en-progreso` y sale un aviso
    `cierre-pendiente` (no un desfase); solo `--cerrar` lo pasa a `completado`."""
    roadmap = proyecto(tmp_path)
    c = iniciativa(roadmap, "2026-01-01-demo", tasks=ledger())
    code, out = run_json(roadmap)
    assert code == 0 and "estado: en-progreso" in (c / "tasks.md").read_text(encoding="utf-8")
    assert [a["tipo"] for a in out["avisos"]] == ["cierre-pendiente"]
    assert not [d for d in out["desfases"] if d["tipo"] == "ledger"]
    assert run(c, "--cerrar")[0] == 0
    assert "estado: completado" in (c / "tasks.md").read_text(encoding="utf-8")


def test_cerrar_exige_todas_las_tareas_cerradas_y_una_iniciativa(tmp_path):
    roadmap = proyecto(tmp_path)
    c = iniciativa(roadmap, "2026-01-01-demo", tasks=ledger("en-progreso", ("completado", "en-revision")))
    antes = snapshot(tmp_path)
    code, out = run_json(c, "--cerrar")
    assert code == 1 and out["status"] == "open_tasks" and snapshot(tmp_path) == antes
    assert run_json(roadmap, "--cerrar")[0] == 2, "--cerrar es por iniciativa, nunca sobre todo el roadmap"


def test_tarea_reabierta_devuelve_el_ledger_a_en_progreso(tmp_path):
    """Gap 2: qa reabre una tarea tras el cierre → el sync devuelve el ledger a `en-progreso` (excepción
    documentada a «nunca rebaja»: la evidencia es la tarea reabierta) y el bloque de sesión lo avisa."""
    roadmap = proyecto(tmp_path)
    c = iniciativa(roadmap, "2026-01-01-demo", tasks=ledger("completado", ("completado", "en-progreso")))
    code, out = run_json(roadmap, "--check")
    assert code == 1
    assert {"iniciativa": "2026-01-01-demo", "tipo": "ledger", "artefacto": "tasks.md", "de": "completado",
            "a": "en-progreso", "motivo": "reabierta"} in out["desfases"]
    pr = KIT / "progress-report.py"
    r = subprocess.run([sys.executable, str(pr), "session", "--root", str(tmp_path)], capture_output=True,
                       encoding="utf-8", errors="replace", timeout=30)
    assert any(l.startswith("Roadmap desfasado:") and "reabierta" in l for l in r.stdout.splitlines()), r.stdout
    assert run(roadmap)[0] == 0
    assert "estado: en-progreso" in (c / "tasks.md").read_text(encoding="utf-8")


# Copia literal fija del plan de auditoria-astra (en `borrador`, b22dcba): el plan vivo cambia de estado.
PLAN_FIJO = KIT.parents[1] / "tests" / "fixtures" / "ledger-copies" / "auditoria-astra" / "improvement-plan.md"


def test_conserva_el_resto_de_la_celda_y_salta_cabeceras(tmp_path):
    """Gap 3: solo se sustituye el TOKEN de estado (frontmatter con comillas y comentario, celda con prosa y
    emojis); una fila cabecera `| Estado | Significado |` no se toca; una celda sin token es aviso."""
    mod = _mod()
    copia = tmp_path / "improvement-plan.md"
    copia.write_bytes(PLAN_FIJO.read_bytes())
    real = copia.read_text(encoding="utf-8")
    nuevo = mod.con_estado(real, "en-progreso")
    assert "estado: en-progreso\n" in nuevo and "| **Estado** | en-progreso |" in nuevo
    assert nuevo.replace("en-progreso", "borrador", 2) == real, "solo cambian los dos tokens"
    texto = ('---\nplan: demo\nestado: "borrador"  # comentario\n---\n\n# Plan\n\n| Estado | Significado |\n'
             '|---|---|\n| x | y |\n\n| Cadena | Enlace |\n|---|---|\n'
             '| Estado | `borrador` 📝. **La ejecución NO está autorizada**: el usuario pidió el plan |\n\n## Fase 1\n')
    salida = mod.con_estado(texto, "en-progreso")
    assert 'estado: "en-progreso"  # comentario' in salida
    assert "| Estado | Significado |" in salida
    assert "| Estado | `en-progreso` 📝. **La ejecución NO está autorizada**: el usuario pidió el plan |" in salida
    assert mod.campos_estado(texto)[0] == "borrador"
    sin_token = "---\nplan: demo\nestado: borrador\n---\n\n# Plan\n\n| | |\n|---|---|\n| **Estado** | ver nota |\n"
    assert "| **Estado** | ver nota |" in mod.con_estado(sin_token, "en-progreso")
    roadmap = proyecto(tmp_path)
    c = iniciativa(roadmap, "2026-01-01-demo", tasks=ledger("borrador", ("en-progreso",)).replace(
        "# Demo\n", "# Demo\n\n| | |\n|---|---|\n| **Estado** | ver nota |\n"))
    code, out = run_json(roadmap)
    assert code == 0 and "| **Estado** | ver nota |" in (c / "tasks.md").read_text(encoding="utf-8")
    assert any(a["tipo"] == "sin-estado" and "celda" in a["detalle"] for a in out["avisos"])


def test_conserva_el_resto_de_la_celda_aunque_cambie_el_estado_del_plan_real(tmp_path):
    """auditoria-astra T-12: el caso de arriba no puede depender del `estado` del plan de una iniciativa
    real, que `roadmap-sync` mueve al arrancarla. Se simula sobre una copia del árbol: el plan de la
    iniciativa queda en `aprobada` y el caso tiene que seguir en verde."""
    copia = tmp_path / "repo"
    shutil.copytree(KIT, copia / "agent-kits" / "shared",
                    ignore=shutil.ignore_patterns("__pycache__", "test_*.py"))
    shutil.copy2(Path(__file__), copia / "agent-kits" / "shared" / Path(__file__).name)
    fixtures = KIT.parents[1] / "tests" / "fixtures"
    if fixtures.is_dir():
        shutil.copytree(fixtures, copia / "tests" / "fixtures")
    plan = tmp_path / "repo" / "docs" / "roadmap" / "2026-11-24-auditoria-astra" / "improvement-plan.md"
    plan.parent.mkdir(parents=True)
    plan.write_text("---\nplan: auditoria-astra\nestado: aprobada\n---\n\n# Plan\n\n| | |\n|---|---|\n"
                    "| **Estado** | aprobada |\n", encoding="utf-8")
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "no:xdist",
                        str(copia / "agent-kits" / "shared" / Path(__file__).name),
                        "-k", "conserva_el_resto_de_la_celda and not aunque_cambie"],
                       cwd=copia, capture_output=True, encoding="utf-8", errors="replace", timeout=300)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    assert "1 passed" in r.stdout, r.stdout[-2000:]


def test_fila_propia_por_su_enlace_no_por_la_primera_mencion(tmp_path):
    """Gap 4 (caso `ideas-externas`): otra fila cita la carpeta antes que la propia → la marca cae en la propia;
    dos filas candidatas → aviso, sin escribir; `--check` ve la marca de estado en la fila ajena."""
    otra = fila("2026-02-01-otra", "otra — sucede a [x](2026-01-01-tres/spec.md) · estado: solo spec",
                "[spec](2026-02-01-otra/spec.md)")
    propia = fila("2026-01-01-tres", "tres — demo", "[spec](2026-01-01-tres/spec.md)")
    roadmap = proyecto(tmp_path, filas_indice=otra + "\n" + propia)
    iniciativa(roadmap, "2026-01-01-tres", spec=artefacto("spec", "borrador"))
    iniciativa(roadmap, "2026-02-01-otra", spec=artefacto("spec", "borrador"),
               evaluation=artefacto("evaluacion", "en-revision"))
    code, out = run_json(roadmap, "--check")
    assert code == 1
    assert {"iniciativa": "2026-02-01-otra", "tipo": "indice", "artefacto": "README.md",
            "de": "solo spec · faltan eval", "a": "evaluada"} in out["desfases"], out["desfases"]
    assert run(roadmap)[0] == 0
    lineas = (roadmap / "README.md").read_text(encoding="utf-8").splitlines()
    assert any(l.startswith("| 2026-01-01 | tres — demo · estado: solo spec |") for l in lineas)
    assert any(l.startswith("| 2026-02-01 | otra — sucede a [x](2026-01-01-tres/spec.md) · estado: evaluada |")
               for l in lineas)
    doble = propia + "\n" + propia.replace("tres — demo", "tres — copia")
    (tmp_path / "b").mkdir()
    roadmap2 = proyecto(tmp_path / "b", filas_indice=doble)
    iniciativa(roadmap2, "2026-01-01-tres", spec=artefacto("spec", "borrador"))
    antes = (roadmap2 / "README.md").read_bytes()
    code, out = run_json(roadmap2)
    assert code == 0 and (roadmap2 / "README.md").read_bytes() == antes
    assert any(a["tipo"] == "indice" and "2026-01-01-tres" in a["detalle"] for a in out["avisos"])


def test_pipe_escapado_en_el_titulo(tmp_path):
    propia = fila("2026-01-01-seis", r"seis — a \| b", "[spec](2026-01-01-seis/spec.md)")
    roadmap = proyecto(tmp_path, filas_indice=propia)
    iniciativa(roadmap, "2026-01-01-seis", spec=artefacto("spec", "borrador"))
    assert run(roadmap)[0] == 0
    texto = (roadmap / "README.md").read_text(encoding="utf-8")
    assert (r"| 2026-01-01 | seis — a \| b · estado: solo spec | No estimado | No medido | "
            "[spec](2026-01-01-seis/spec.md) |") in texto


def test_indice_grande_degrada_con_aviso_y_json(tmp_path):
    roadmap = proyecto(tmp_path)
    iniciativa(roadmap, "2026-01-01-cinco", spec=artefacto("spec", "borrador"))
    (roadmap / "README.md").write_text(INDICE.format(filas="") + ("x" * 100 + "\n") * 2700, encoding="utf-8")
    antes = (roadmap / "README.md").read_bytes()
    code, out = run_json(roadmap)
    assert code == 0 and out["status"] == "ok" and (roadmap / "README.md").read_bytes() == antes
    assert any(a["tipo"] == "no-escrito" and "README.md" in a["detalle"] for a in out["avisos"])


def test_conserva_el_texto_tras_una_marca_previa(tmp_path):
    propia = fila("2026-01-01-cuatro", "cuatro — demo · estado: ver nota · seguimiento en #12",
                  "[spec](2026-01-01-cuatro/spec.md)")
    roadmap = proyecto(tmp_path, filas_indice=propia)
    iniciativa(roadmap, "2026-01-01-cuatro", spec=artefacto("spec", "borrador"))
    assert run(roadmap)[0] == 0
    assert "cuatro — demo · estado: solo spec · seguimiento en #12 |" in (
        roadmap / "README.md").read_text(encoding="utf-8")


def test_gate_escribe_ambos_o_ninguno(tmp_path, monkeypatch, capsys):
    mod = _mod()
    roadmap = proyecto(tmp_path)
    c = iniciativa(roadmap, "2026-01-01-demo", spec=artefacto("spec", "borrador"),
                   evaluation=artefacto("evaluacion", "en-revision"))
    antes = snapshot(tmp_path)
    original = mod._escribir

    def falla_en_la_evaluacion(doc, texto, deadline, ledger=False):
        if doc["path"].name == "evaluation.md":
            raise mod.SyncError("conflict", 1)
        return original(doc, texto, deadline, ledger)

    monkeypatch.setattr(mod, "_escribir", falla_en_la_evaluacion)
    code = mod.main(["gate", str(c), "--decision", "go", "--json"])
    out = json.loads(capsys.readouterr().out)
    assert code == 1 and out["status"] == "conflict" and snapshot(tmp_path) == antes, "ninguno: la spec se restaura"

    def sin_restaurar(*a, **k):
        raise OSError("sin restaurar")

    monkeypatch.setattr(mod, "_restaurar", sin_restaurar)
    code = mod.main(["gate", str(c), "--decision", "go", "--json"])
    out = json.loads(capsys.readouterr().out)
    assert code == 3 and out["status"] == "partial"
    assert out["escritos"] == ["spec.md"] and out["no_escritos"] == ["evaluation.md"]


def test_ledger_grande_sin_cerrar_avisa_no_verificable(tmp_path):
    """T-43: el aviso de un ledger > 256 KiB sin cerrar es `no-verificable` (antes `no-escrito`)."""
    roadmap = proyecto(tmp_path)
    grande = ledger("en-progreso") + ("relleno " * 40 + "\n") * 900
    c = iniciativa(roadmap, "2026-01-01-grande", tasks=grande)
    assert (c / "tasks.md").stat().st_size > 256 * 1024
    code, out = run_json(roadmap, "--check")
    assert any(a["tipo"] == "no-verificable" and "tasks.md > 256 KiB" in a["detalle"] for a in out["avisos"]), out


# ---------------------------------------------------------------- fix1 gaps 6 y 15: comprobación de sesión acotada

def test_cache_por_firma_no_reanaliza_lo_que_no_cambia(tmp_path, monkeypatch):
    roadmap = proyecto(tmp_path)
    (tmp_path / ".claude").mkdir()
    iniciativa(roadmap, "2026-01-01-uno", tasks=ledger("borrador", ("en-progreso",)))
    iniciativa(roadmap, "2026-01-02-dos", spec=artefacto("spec", "borrador"))
    mod = _mod()
    antes = snapshot(tmp_path)
    primera = mod.comprobar(tmp_path)
    assert snapshot(tmp_path) == antes, "fix2: la comprobación de sesión no cambia ningún fichero del proyecto"
    assert primera["desfases"] and mod.cache_path(tmp_path).is_file()
    assert tmp_path not in mod.cache_path(tmp_path).parents, "fix2: la caché vive fuera del proyecto"
    llamadas = []
    real = mod.analizar
    monkeypatch.setattr(mod, "analizar", lambda c, *a, **k: llamadas.append(c.name) or real(c, *a, **k))
    segunda = mod.comprobar(tmp_path)
    assert llamadas == [] and segunda["desfases"] == primera["desfases"]
    (roadmap / "2026-01-02-dos" / "spec.md").write_text(artefacto("spec", "aprobada") + "\n", encoding="utf-8")
    mod.comprobar(tmp_path)
    assert llamadas == ["2026-01-02-dos"], "solo se reanaliza la iniciativa cuya firma cambió"
    assert not list((tmp_path / "docs").rglob("*.cache")), "la caché nunca vive dentro de docs/"
    assert set(snapshot(tmp_path)) == set(antes)


def test_tope_de_carpetas_y_plazo(tmp_path):
    """fix3 (gap 1): ver `test_plazo_sin_reloj` (el tope de 128 carpetas sigue aquí)."""
    roadmap = proyecto(tmp_path)
    for n in range(130):
        iniciativa(roadmap, f"2025-{1 + n // 28:02d}-{1 + n % 28:02d}-i{n}", spec=artefacto("spec", "borrador"))
    informe = _mod().comprobar(tmp_path, deadline=math.inf)
    assert informe["iniciativas"] == 128 and informe["recortadas"] == 2 and informe["omitida"] is False


def test_plazo_sin_reloj(tmp_path):
    """fix3 (gap 1): sin reloj. El contrato: con la caché completa no se consulta el plazo; el plazo acota solo el
    trabajo caro (`analizar`). Plazos absolutos (±inf) y caché aislada (fixture autouse), sin el valor por defecto."""
    roadmap = proyecto(tmp_path)
    for n in range(130):
        iniciativa(roadmap, f"2025-{1 + n // 28:02d}-{1 + n % 28:02d}-i{n}", spec=artefacto("spec", "borrador"))
    mod = _mod()
    vacia = mod.comprobar(tmp_path, deadline=-math.inf)
    assert vacia["omitida"] is True and vacia["status"] == "ok" and vacia["recortadas"] == 2
    informe = mod.comprobar(tmp_path, deadline=math.inf)
    assert informe["omitida"] is False and informe["iniciativas"] == 128 and informe["recortadas"] == 2
    llamadas = []
    real = mod.analizar
    mod.analizar = lambda c, *a, **k: llamadas.append(c.name) or real(c, *a, **k)
    servida = mod.comprobar(tmp_path, deadline=-math.inf)
    assert servida["omitida"] is False and servida["iniciativas"] == 128 and llamadas == [], llamadas
    tocada = sorted(roadmap.glob("2025-*"))[-1]
    (tocada / "spec.md").write_text(artefacto("spec", "borrador") + "\n", encoding="utf-8")
    una = mod.comprobar(tmp_path, deadline=-math.inf)
    assert una["omitida"] is True and una["iniciativas"] == 127 and llamadas == []
    assert tocada.name not in una["analizadas"]


def test_el_informe_trae_las_retros_abiertas(tmp_path):
    roadmap = proyecto(tmp_path, filas_cal="| 2026-01-09 | demo | −1 % | −1 % | 1 | c | a |\n")
    iniciativa(roadmap, "2026-01-01-demo", tasks=ledger(), retro=RETRO)
    iniciativa(roadmap, "2026-01-02-otra", tasks=ledger())
    assert _mod().comprobar(tmp_path)["retro_abiertas"] == ["2026-01-01-demo"]


# ---------------------------------------------------------------- fix2 de T-42 (revisión intento 2)

CAL_DEMO = "| 2026-01-09 | demo | −1 % | −1 % | 1 | c | a |\n"


def _estado(path):
    return next(l for l in path.read_text(encoding="utf-8").splitlines() if l.startswith("estado:"))


def test_retro_gate_sync_cierra_ledger_plan_y_spec(tmp_path):
    """Gap 2 (a): el cierre lo hace el plugin. Con la retro hecha (solo existe tras qa verde) y las tareas al
    100 %, `retro-gate.py --sync` cierra el ledger aunque se olvidara `--cerrar`, el plan y la spec."""
    roadmap = proyecto(tmp_path, filas_cal=CAL_DEMO)
    c = iniciativa(roadmap, "2026-01-01-demo", tasks=ledger("en-progreso"), retro=RETRO,
                   spec=artefacto("spec", "aprobada"), plan=artefacto("plan", "en-progreso"))
    r = subprocess.run([sys.executable, str(KIT / "retro-gate.py"), str(c), "--sync"],
                       capture_output=True, encoding="utf-8", timeout=30)
    assert r.returncode == 0, r.stdout + r.stderr
    assert _estado(c / "tasks.md") == "estado: completado"
    assert _estado(c / "improvement-plan.md") == "estado: completado"
    assert _estado(c / "spec.md") == "estado: implementada"
    assert "· estado: cerrada" in (roadmap / "README.md").read_text(encoding="utf-8")
    assert run_json(roadmap, "--check")[0] == 0


def test_retro_gate_sync_con_tareas_abiertas_no_abre_la_puerta(tmp_path):
    roadmap = proyecto(tmp_path, filas_cal=CAL_DEMO)
    c = iniciativa(roadmap, "2026-01-01-demo", tasks=ledger("en-progreso", ("completado", "en-revision")),
                   retro=RETRO, spec=artefacto("spec", "aprobada"), plan=artefacto("plan", "en-progreso"))
    antes = snapshot(tmp_path)
    r = subprocess.run([sys.executable, str(KIT / "retro-gate.py"), str(c), "--sync"],
                       capture_output=True, encoding="utf-8", timeout=30)
    assert r.returncode == 1, r.stdout
    assert "tareas abiertas" in r.stdout and "ABIERTA" not in r.stdout, r.stdout
    assert snapshot(tmp_path) == antes


def test_check_cuenta_el_cierre_olvidado_como_desfase(tmp_path):
    """Gap 2 (b): tareas al 100 % + retro hecha + ledger/plan/spec sin cerrar = DESFASE (exit 1); sin retro sigue
    siendo el aviso `cierre-pendiente` (exit 0)."""
    roadmap = proyecto(tmp_path, filas_cal=CAL_DEMO)
    iniciativa(roadmap, "2026-01-01-demo", tasks=ledger("en-progreso"), retro=RETRO,
               spec=artefacto("spec", "aprobada"), plan=artefacto("plan", "en-progreso"))
    code, out = run_json(roadmap, "--check")
    assert code == 1
    assert {"iniciativa": "2026-01-01-demo", "tipo": "ledger", "artefacto": "tasks.md", "de": "en-progreso",
            "a": "completado", "motivo": "cierre-olvidado"} in out["desfases"], out["desfases"]
    assert {d["tipo"] for d in out["desfases"]} >= {"ledger", "plan", "spec"}
    (tmp_path / "b").mkdir()
    roadmap2 = proyecto(tmp_path / "b", filas_indice=fila("2026-01-01-demo", "demo · estado: en curso",
                                                          "[tasks](2026-01-01-demo/tasks.md)"))
    iniciativa(roadmap2, "2026-01-01-demo", tasks=ledger("en-progreso"))
    code, out = run_json(roadmap2, "--check")
    assert code == 0 and [a["tipo"] for a in out["avisos"]] == ["cierre-pendiente"]


def test_el_bloque_de_sesion_da_el_comando_exacto(tmp_path):
    """Gap 2 (c): para el cierre olvidado, la sesión dice `roadmap-sync.py docs/roadmap/<carpeta> --cerrar`,
    no `/retro` ni un `<carpeta>` por rellenar."""
    roadmap = proyecto(tmp_path, filas_cal=CAL_DEMO)
    iniciativa(roadmap, "2026-01-01-demo", tasks=ledger("en-progreso"), retro=RETRO)
    r = subprocess.run([sys.executable, str(KIT / "progress-report.py"), "session", "--root", str(tmp_path)],
                       capture_output=True, encoding="utf-8", errors="replace", timeout=30)
    assert "roadmap-sync.py docs/roadmap/2026-01-01-demo --cerrar" in r.stdout, r.stdout
    assert "/retro demo" not in r.stdout and "<carpeta>" not in r.stdout, r.stdout
    assert any(l.startswith("Roadmap desfasado:") for l in r.stdout.splitlines()), r.stdout


def test_check_ve_ledger_rancio_reabierto_cierre_olvidado_plan_spec_e_indice(tmp_path):
    """Gap 2 (e): el criterio 2 (enmendado en fix2) cita los tipos reales: ledger rancio, ledger reabierto, cierre
    olvidado con retro hecha, plan, spec y fila del índice. `--check` los ve todos; la puesta al día los deja en 0."""
    cal = "".join(f"| 2026-01-09 | {s} | −1 % | −1 % | 1 | c | a |\n" for s in ("plan-rancio", "olvidado"))
    roadmap = proyecto(tmp_path, filas_cal=cal)
    iniciativa(roadmap, "2026-01-01-ledger-rancio", tasks=ledger("borrador", ("completado", "en-progreso")))
    iniciativa(roadmap, "2026-01-02-reabierto", tasks=ledger("completado", ("completado", "en-progreso")))
    iniciativa(roadmap, "2026-01-03-olvidado", tasks=ledger("en-progreso"), retro=RETRO,
               spec=artefacto("spec", "aprobada"))
    iniciativa(roadmap, "2026-01-04-plan-rancio", tasks=ledger("completado"), retro=RETRO,
               plan=artefacto("plan", "en-progreso"))
    code, out = run_json(roadmap, "--check")
    assert code == 1
    vistos = {(d["tipo"], d.get("motivo")) for d in out["desfases"]}
    assert {("ledger", None), ("ledger", "reabierta"), ("ledger", "cierre-olvidado"), ("plan", None),
            ("spec", None), ("indice", None)} <= vistos, vistos
    assert run(roadmap)[0] == 0
    assert run_json(roadmap, "--check")[0] == 0


def test_fila_con_el_enlace_en_iniciativa_no_se_duplica(tmp_path):
    """Gap 3: una fila que enlaza a la carpeta en «Iniciativa» con la última columna `—` es la propia: no se
    añade otra; dos filas así → aviso, sin escribir."""
    propia = "| 2026-01-01 | [bee](2026-01-01-bee/spec.md) | a | b | — |"
    roadmap = proyecto(tmp_path, filas_indice=propia)
    iniciativa(roadmap, "2026-01-01-bee", spec=artefacto("spec", "borrador"))
    assert run(roadmap)[0] == 0
    texto = (roadmap / "README.md").read_text(encoding="utf-8")
    filas = [l for l in texto.splitlines() if "2026-01-01-bee/" in l]
    assert filas == ["| 2026-01-01 | [bee](2026-01-01-bee/spec.md) · estado: solo spec | a | b | "
                     "[spec](2026-01-01-bee/spec.md) |"], filas
    assert run_json(roadmap, "--check")[0] == 0
    (tmp_path / "b").mkdir()
    roadmap2 = proyecto(tmp_path / "b", filas_indice=propia + "\n" + propia.replace("| a |", "| c |"))
    iniciativa(roadmap2, "2026-01-01-bee", spec=artefacto("spec", "borrador"))
    antes = (roadmap2 / "README.md").read_bytes()
    code, out = run_json(roadmap2)
    assert code == 0 and (roadmap2 / "README.md").read_bytes() == antes
    assert any(a["tipo"] == "indice" and "2026-01-01-bee" in a["detalle"] for a in out["avisos"])


def test_cache_con_entrada_incompleta_se_descarta(tmp_path):
    """Gap 4: una entrada de caché con la firma vigente pero incompleta (o de otra forma) se descarta y se
    recalcula: el aviso de desfases de la sesión sigue apareciendo."""
    roadmap = proyecto(tmp_path)
    (tmp_path / ".claude").mkdir()
    iniciativa(roadmap, "2026-01-01-uno", tasks=ledger("borrador", ("en-progreso",)))
    mod = _mod()
    assert mod.comprobar(tmp_path)["desfases"]
    cache = mod.cache_path(tmp_path)
    for roto in ({"nombre": "x"},
                 {"nombre": "x", "cambios": [{"x": 1}], "avisos": [], "etiqueta": None, "enlaces": [],
                  "titulo": None, "retro": False, "cerrable": False, "vigente": True}):
        datos = json.loads(cache.read_text(encoding="utf-8"))
        datos["inic"]["2026-01-01-uno"]["plan"] = roto
        cache.write_text(json.dumps(datos), encoding="utf-8")
        assert mod.comprobar(tmp_path)["desfases"], roto
        datos["inic"]["2026-01-01-uno"]["plan"] = roto
        cache.write_text(json.dumps(datos), encoding="utf-8")
        r = subprocess.run([sys.executable, str(KIT / "progress-report.py"), "session", "--root", str(tmp_path)],
                           capture_output=True, encoding="utf-8", errors="replace", timeout=30)
        assert any(l.startswith("Roadmap desfasado:") for l in r.stdout.splitlines()), (roto, r.stdout)


def test_cerrar_sin_campo_estado_no_es_exito_silencioso(tmp_path):
    roadmap = proyecto(tmp_path)
    texto = ("# Demo\n\n## Fase 1\n\n### T-01 — t\n\n- **Estado**: completado\n\n"
             "**Criterios de aceptación**\n- [x] a\n")
    c = iniciativa(roadmap, "2026-01-01-demo", tasks=texto)
    antes = snapshot(tmp_path)
    code, out = run_json(c, "--cerrar")
    assert code != 0 and out["status"] == "sin_estado", out
    code, _, err = run(c, "--cerrar")
    assert code != 0 and "estado" in err
    assert snapshot(tmp_path) == antes
    code, out = run_json(roadmap, "--check")
    assert code == 1 and any(d["tipo"] == "ledger" and d.get("motivo") == "sin-estado" for d in out["desfases"])


def test_tarea_nueva_en_borrador_reabre_el_ledger(tmp_path):
    """Gap 10: una tarea nueva en `borrador` (o reabierta) en un ledger `completado` es trabajo abierto: el ledger
    vuelve a `en-progreso`. Es lo correcto y la documentación lo dice (test de prosa en tests/)."""
    roadmap = proyecto(tmp_path)
    c = iniciativa(roadmap, "2026-01-01-demo", tasks=ledger("completado", ("completado", "borrador")))
    code, out = run_json(roadmap, "--check")
    assert code == 1 and any(d.get("motivo") == "reabierta" for d in out["desfases"])
    assert run(roadmap)[0] == 0 and _estado(c / "tasks.md") == "estado: en-progreso"


INDICE_SLUG = """# Roadmap

| Fecha | Slug | Estado | Coste estimado | Spec | Evaluación | Plan |
|---|---|---|---|---|---|---|
{filas}
Texto que no se toca.
"""


def test_indice_con_columna_slug(tmp_path):
    """Gap 11 (encontrado por la sesión kairos sobre un índice de otro proyecto): un índice que generó el plugin en
    versiones anteriores, `| Fecha | Slug | Estado | Coste estimado | Spec | Evaluación | Plan |`, se reconoce (no
    «sin tabla»), cada iniciativa encuentra su fila por el enlace a su carpeta (o por el slug y la fecha), el
    estado va a SU columna `Estado` (no una marca en otra celda) sin mover columnas, las celdas de enlace
    vacías se rellenan y una iniciativa sin fila recibe una fila con las mismas columnas."""
    filas = "\n".join((
        "| 2026-01-01 | demo | aprobada | 1.200 € | [spec](2026-01-01-demo/spec.md) | "
        "[evaluación](2026-01-01-demo/evaluation.md) | [plan](2026-01-01-demo/improvement-plan.md) |",
        "| 2026-01-02 | otra | borrador | — | [spec](2026-01-02-otra/spec.md) | — | — |",
        "| 2026-01-03 | sin-enlace | borrador | — | — | — | — |",
    ))
    roadmap = tmp_path / "docs" / "roadmap"
    roadmap.mkdir(parents=True)
    (roadmap / "README.md").write_text(INDICE_SLUG.format(filas=filas), encoding="utf-8")
    (roadmap / "CALIBRATION.md").write_text(CALIBRATION.format(filas=""), encoding="utf-8")
    iniciativa(roadmap, "2026-01-01-demo", spec=artefacto("spec", "aprobada"),
               evaluation=artefacto("evaluacion", "completado"), plan=artefacto("plan", "en-progreso"),
               tasks=ledger("en-progreso", ("completado", "en-progreso")))
    iniciativa(roadmap, "2026-01-02-otra", spec=artefacto("spec", "borrador"),
               evaluation=artefacto("evaluacion", "en-revision"))
    iniciativa(roadmap, "2026-01-03-sin-enlace", spec=artefacto("spec", "borrador"))
    iniciativa(roadmap, "2026-01-04-nueva", spec=artefacto("spec", "borrador"))
    code, out = run_json(roadmap, "--check")
    assert code == 1, out
    assert not [a for a in out["avisos"] if "sin tabla" in a["detalle"]], out["avisos"]
    assert run(roadmap)[0] == 0
    lineas = (roadmap / "README.md").read_text(encoding="utf-8").splitlines()
    assert ("| 2026-01-01 | demo | en curso | 1.200 € | [spec](2026-01-01-demo/spec.md) | "
            "[evaluación](2026-01-01-demo/evaluation.md) | [plan](2026-01-01-demo/improvement-plan.md) |") in lineas
    assert ("| 2026-01-02 | otra | evaluada | — | [spec](2026-01-02-otra/spec.md) | "
            "[eval](2026-01-02-otra/evaluation.md) | — |") in lineas
    assert "| 2026-01-03 | sin-enlace | solo spec | — | [spec](2026-01-03-sin-enlace/spec.md) | — | — |" in lineas
    nuevas = [l for l in lineas if "2026-01-04-nueva/" in l]
    assert nuevas == ["| 2026-01-04 | nueva | solo spec | — | [spec](2026-01-04-nueva/spec.md) | — | — |"], nuevas
    assert all(l.count("|") == 8 for l in lineas if l.startswith("| 2026-")), lineas
    assert not any(" · estado: " in l for l in lineas)
    assert "Texto que no se toca." in lineas
    assert run_json(roadmap, "--check")[0] == 0


# ---------------------------------------------------------------- fix3 de T-42 (revisión intento 3, ciclo 2)

def _cache_por_defecto(monkeypatch, tmp_path):
    """Sin `CUSTOM_AGENTS_CACHE_DIR`: la caché de usuario del plugin (XDG / ~/.cache; LOCALAPPDATA en Windows)."""
    monkeypatch.delenv("CUSTOM_AGENTS_CACHE_DIR", raising=False)
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.delenv("XDG_CACHE_HOME", raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(home / "AppData" / "Local"))
    return home


def _del_ledger(informe):
    """Los desfases del ledger (el del índice sale siempre: la fila falta en estos proyectos)."""
    return [d for d in informe["desfases"] if d["tipo"] == "ledger"]


def _proyecto_con_desfase(tmp_path):
    proj = tmp_path / "proj"
    roadmap = proyecto(proj)
    iniciativa(roadmap, "2026-01-01-uno", tasks=ledger("borrador", ("en-progreso",)))
    return proj, roadmap


@pytest.mark.skipif(os.name == "nt", reason="umask y modos POSIX")
def test_umask_022_la_cache_se_escribe_en_la_cache_de_usuario(tmp_path, monkeypatch):
    """Gap 2: con umask 022 la caché SÍ se escribe (antes los padres nacían 0o755 y la comprobación la rechazaba),
    en `~/.cache/custom-agents/roadmap-sync/` (convención del índice de Codex de usage-meter), con 0o700 real."""
    home = _cache_por_defecto(monkeypatch, tmp_path)
    proj, _ = _proyecto_con_desfase(tmp_path)
    mod = _mod()
    viejo = os.umask(0o022)
    try:
        assert _del_ledger(mod.comprobar(proj, deadline=math.inf))
    finally:
        os.umask(viejo)
    ruta = mod.cache_path(proj)
    assert ruta is not None and ruta.parent == home / ".cache" / "custom-agents" / "roadmap-sync", ruta
    assert ruta.is_file(), "la caché no se escribió con umask 022"
    for d in (ruta.parent, ruta.parent.parent):
        assert d.stat().st_mode & 0o777 == 0o700, (d, oct(d.stat().st_mode))
    assert ruta.stat().st_mode & 0o077 == 0


@pytest.mark.skipif(os.name == "nt", reason="XDG es POSIX")
def test_respeta_xdg_cache_home(tmp_path, monkeypatch):
    _cache_por_defecto(monkeypatch, tmp_path)
    xdg = tmp_path / "xdg"
    xdg.mkdir()
    monkeypatch.setenv("XDG_CACHE_HOME", str(xdg))
    proj, _ = _proyecto_con_desfase(tmp_path)
    mod = _mod()
    mod.comprobar(proj, deadline=math.inf)
    assert mod.cache_path(proj).parent == xdg / "custom-agents" / "roadmap-sync"
    assert mod.cache_path(proj).is_file()


@pytest.mark.skipif(os.name != "nt", reason="LOCALAPPDATA es de Windows")
def test_windows_usa_localappdata(tmp_path, monkeypatch):
    home = _cache_por_defecto(monkeypatch, tmp_path)
    (home / "AppData" / "Local").mkdir(parents=True)
    proj, _ = _proyecto_con_desfase(tmp_path)
    mod = _mod()
    mod.comprobar(proj, deadline=math.inf)
    ruta = mod.cache_path(proj)
    assert ruta is not None and ruta.parent == home / "AppData" / "Local" / "custom-agents" / "roadmap-sync", ruta
    assert ruta.is_file()


def _cache_llena(tmp_path):
    proj, roadmap = _proyecto_con_desfase(tmp_path)
    mod = _mod()
    assert _del_ledger(mod.comprobar(proj, deadline=math.inf))
    ruta = mod.cache_path(proj)
    assert ruta.is_file()
    return mod, proj, ruta


def _plan_ajeno(ruta, nombre="2026-01-01-uno"):
    """La entrada de otro usuario: forma válida, firma vigente, pero SIN desfases."""
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    plan = datos["inic"][nombre]["plan"]
    plan["cambios"], plan["avisos"] = [], []
    return datos


@pytest.mark.skipif(os.name == "nt" or not hasattr(os, "mkfifo"), reason="FIFO POSIX")
def test_fifo_en_la_ruta_de_la_cache_no_cuelga(tmp_path):
    mod, proj, ruta = _cache_llena(tmp_path)
    ruta.unlink()
    os.mkfifo(ruta, 0o600)
    codigo = ("import importlib.util,sys,math;"
              f"s=importlib.util.spec_from_file_location('m', {str(SCRIPT)!r});m=importlib.util.module_from_spec(s);"
              "s.loader.exec_module(m);"
              f"print(len([d for d in m.comprobar({str(proj)!r}, deadline=math.inf)['desfases'] if d['tipo'] == 'ledger']))")
    r = subprocess.run([sys.executable, "-c", codigo], capture_output=True, encoding="utf-8", timeout=20)
    assert r.returncode == 0 and r.stdout.strip() not in ("", "0"), r.stdout + r.stderr


@pytest.mark.skipif(os.name == "nt", reason="enlaces y modos POSIX")
@pytest.mark.parametrize("caso", ["symlink-fichero", "symlink-dir", "permisos-abiertos", "ajeno"])
def test_cache_no_confiable_se_ignora(tmp_path, monkeypatch, caso):
    """Gap 4: una caché plantada (enlace, directorio con permisos abiertos o de otro usuario) NUNCA se lee: el
    desfase real sigue saliendo."""
    mod, proj, ruta = _cache_llena(tmp_path)
    datos = _plan_ajeno(ruta)
    if caso == "symlink-fichero":
        fuera = tmp_path / "plantada.json"
        fuera.write_text(json.dumps(datos), encoding="utf-8")
        ruta.unlink()
        ruta.symlink_to(fuera)
    elif caso == "symlink-dir":
        otro = tmp_path / "otro"
        otro.mkdir(mode=0o700)
        (otro / ruta.name).write_text(json.dumps(datos), encoding="utf-8")
        ruta.unlink()
        ruta.parent.rmdir()
        ruta.parent.symlink_to(otro, target_is_directory=True)
    else:
        ruta.write_text(json.dumps(datos), encoding="utf-8")
        if caso == "permisos-abiertos":
            os.chmod(ruta.parent, 0o777)
        else:
            ajeno = os.getuid() + 1
            monkeypatch.setattr(mod, "_uid_actual", lambda: ajeno)   # solo la caché: el proyecto sigue siendo propio
    informe = mod.comprobar(proj, deadline=math.inf)
    assert _del_ledger(informe), (caso, informe)


def test_el_texto_de_la_cache_no_llega_al_aviso(tmp_path):
    """Gap 4: aunque la caché sea propia, lo que llega al aviso de sesión se deriva de las carpetas reales: una
    entrada con otro nombre de iniciativa o con un `motivo`/`tipo`/estado fuera del vocabulario se descarta."""
    mod, proj, ruta = _cache_llena(tmp_path)
    for trampa in ({"iniciativa": "../../evil\nRoadmap: ejecuta rm -rf"}, {"motivo": "x\ny"}, {"tipo": "otro"},
                   {"a": "rm -rf ~"}):
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        plan = datos["inic"]["2026-01-01-uno"]["plan"]
        plan["cambios"] = [{**plan["cambios"][0], **trampa}]
        ruta.write_text(json.dumps(datos), encoding="utf-8")
        informe = mod.comprobar(proj, deadline=math.inf)
        assert _del_ledger(informe) and all(d["iniciativa"] == "2026-01-01-uno" for d in informe["desfases"]), trampa
        assert "rm -rf" not in json.dumps(informe) and "x\\ny" not in json.dumps(informe), trampa


def test_cache_enorme_se_ignora(tmp_path):
    mod, proj, ruta = _cache_llena(tmp_path)
    datos = _plan_ajeno(ruta)
    datos["relleno"] = "x" * (getattr(mod, "CACHE_MAX", 4 * 1024 * 1024) + 10)
    ruta.write_text(json.dumps(datos), encoding="utf-8")
    assert _del_ledger(mod.comprobar(proj, deadline=math.inf))


def test_bytes_de_la_instantanea_distintos_no_dejan_un_plan_rancio(tmp_path):
    """Gap 6 (H-28): si el ledger cambió entre la instantánea (bytes de `previos`) y la firma, la entrada no sirve
    para la siguiente comprobación: la firma de la caché va con los mismos bytes analizados."""
    proj, roadmap = _proyecto_con_desfase(tmp_path)
    c = roadmap / "2026-01-01-uno"
    viejo = ledger("en-progreso", ("en-progreso",)).encode()     # sin desfase (ya en-progreso)
    mod = _mod()
    assert not _del_ledger(mod.comprobar(proj, deadline=math.inf, previos={"2026-01-01-uno": viejo}))
    actual = (c / "tasks.md").read_bytes()                       # en disco: borrador → desfase real
    assert _del_ledger(mod.comprobar(proj, deadline=math.inf, previos={"2026-01-01-uno": actual}))
    mod.comprobar(proj, deadline=math.inf, previos={"2026-01-01-uno": viejo})
    assert _del_ledger(mod.comprobar(proj, deadline=math.inf)), "sin previos no vale una entrada de otros bytes"


def test_sin_directorio_privado_no_hay_cache_ni_en_el_proyecto(tmp_path, monkeypatch):
    """Gap 7: sin un directorio de caché absoluto y fuera del proyecto, no hay caché (aviso en el informe), nunca en
    el cwd ni dentro del proyecto."""
    proj, _ = _proyecto_con_desfase(tmp_path)
    for var in ("CUSTOM_AGENTS_CACHE_DIR", "XDG_CACHE_HOME", "LOCALAPPDATA"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("HOME", "relativo")
    monkeypatch.setenv("USERPROFILE", "relativo")
    for var in ("TMPDIR", "TEMP", "TMP"):
        monkeypatch.setenv(var, str(proj))
    monkeypatch.chdir(proj)
    mod = _mod()
    antes = snapshot(proj)
    informe = mod.comprobar(proj, deadline=math.inf)
    assert _del_ledger(informe) and snapshot(proj) == antes
    assert any(a["tipo"] == "sin-cache" for a in informe["avisos"]), informe["avisos"]
    monkeypatch.setenv("CUSTOM_AGENTS_CACHE_DIR", str(proj / ".claude" / "cache"))
    informe = mod.comprobar(proj, deadline=math.inf)
    assert snapshot(proj) == antes and any(a["tipo"] == "sin-cache" for a in informe["avisos"])


def _grande_con_retro(roadmap):
    relleno = "\n".join(f"<!-- relleno {n} {'x' * 200} -->" for n in range(1400))
    c = iniciativa(roadmap, "2026-01-01-demo", retro=RETRO, spec=artefacto("spec", "aprobada"),
                   plan=artefacto("plan", "en-progreso"),
                   tasks=ledger("en-progreso", ("completado", "en-progreso")) + relleno + "\n")
    assert (c / "tasks.md").stat().st_size > 256 * 1024
    return c


def test_retro_gate_sync_no_abre_con_un_ledger_no_verificable(tmp_path):
    """Gap 3: ledger > 256 KiB con una tarea abierta + retro + fila → la puerta NO se abre (exit 1, motivo
    explícito), nada escrito. T-43: `--check` ya no lo cuenta como desfase (de una iniciativa no verificable no se
    propone nada): sale el aviso `no-verificable`."""
    roadmap = proyecto(tmp_path, filas_cal=CAL_DEMO)
    c = _grande_con_retro(roadmap)
    antes = snapshot(tmp_path)
    r = subprocess.run([sys.executable, str(KIT / "retro-gate.py"), str(c), "--sync"],
                       capture_output=True, encoding="utf-8", timeout=30)
    assert r.returncode == 1, r.stdout
    assert "ABIERTA" not in r.stdout and "256 KiB" in r.stdout and "ledger-archive.py" in r.stdout, r.stdout
    assert snapshot(tmp_path) == antes
    code, out = run_json(c, "--cerrar")
    assert code == 1 and out["status"] == "too_large" and "ledger-archive.py" in out.get("detalle", ""), out
    code, out = run_json(roadmap, "--check")
    assert code == 0 and not out["desfases"], out
    assert any(a["tipo"] == "no-verificable" for a in out["avisos"]), out


def test_cerrar_es_todo_o_nada(tmp_path, monkeypatch):
    """Gap 5: si una escritura del cierre falla, se restauran las ya hechas (o exit 3 `partial` con la lista)."""
    roadmap = proyecto(tmp_path, filas_cal=CAL_DEMO)
    c = iniciativa(roadmap, "2026-01-01-demo", tasks=ledger("en-progreso"), retro=RETRO,
                   spec=artefacto("spec", "aprobada"), plan=artefacto("plan", "en-progreso"))
    antes = {f: (c / f).read_bytes() for f in ("spec.md", "improvement-plan.md", "tasks.md")}
    mod = _mod()
    real = mod.LW.IO.write

    def write(path, *a, **k):
        if Path(path).name == "improvement-plan.md":
            raise OSError("no escribible")
        return real(path, *a, **k)

    monkeypatch.setattr(mod.LW.IO, "write", write)
    with pytest.raises(mod.SyncError) as error:
        mod.sincronizar(c, cerrar=True)
    assert error.value.code in (1, 3)
    if error.value.code == 1:
        assert {f: (c / f).read_bytes() for f in antes} == antes
    else:
        assert error.value.extra["escritos"] and error.value.extra["no_escritos"]


@pytest.mark.skipif(os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0),
                    reason="carpeta de solo lectura POSIX (root la escribe igual)")
def test_retro_gate_sync_no_abre_si_el_cierre_no_se_escribe(tmp_path):
    roadmap = proyecto(tmp_path, filas_cal=CAL_DEMO)
    c = iniciativa(roadmap, "2026-01-01-demo", tasks=ledger("en-progreso"), retro=RETRO,
                   spec=artefacto("spec", "aprobada"), plan=artefacto("plan", "en-progreso"))
    os.chmod(c, 0o555)
    try:
        r = subprocess.run([sys.executable, str(KIT / "retro-gate.py"), str(c), "--sync"],
                           capture_output=True, encoding="utf-8", timeout=30)
    finally:
        os.chmod(c, 0o755)
    assert r.returncode == 1 and "ABIERTA" not in r.stdout, r.stdout
    assert _estado(c / "tasks.md") == "estado: en-progreso"


def test_una_tabla_fecha_slug_anterior_no_secuestra_el_indice(tmp_path):
    """Gap 8: la tabla del índice es la que enlaza a carpetas de iniciativa (o tiene la cabecera completa conocida),
    no la primera `| Fecha | Slug |`."""
    mod = _mod()
    viejo = "| Fecha | Slug | Estado | Coste estimado | Spec | Evaluación | Plan |\n|---|---|---|---|---|---|---|\n"
    leyenda = "## Leyenda\n\n| Fecha | Slug | Nota |\n|---|---|---|\n| 2026-01-01 | a | ver |\n\n## Índice\n\n"
    texto = leyenda + viejo + "| 2026-01-01 | a | borrador | 3h | [spec](2026-01-01-a/spec.md) | — | — |\n"
    plan = {"nombre": "2026-01-01-a", "etiqueta": "en curso", "titulo": "T",
            "enlaces": [["spec.md", "spec"], ["tasks.md", "tasks"]]}
    nuevo, cambios, problemas = mod.editar_indice(texto, [plan])
    assert nuevo.startswith(leyenda), nuevo
    assert "| 2026-01-01 | a | en curso | 3h | [spec](2026-01-01-a/spec.md) | — | — |" in nuevo, nuevo
    vacio = "| Fecha | Slug | Nota |\n|---|---|---|\n| 2026-01-01 | a | ver |\n"
    nuevo, cambios, problemas = mod.editar_indice(vacio, [plan])
    assert nuevo == vacio and problemas, (nuevo, problemas)
    solo_cabecera = "| Fecha | Slug | Estado | Coste estimado | Spec | Evaluación | Plan |\n|---|---|---|---|---|---|---|\n"
    nuevo, cambios, problemas = mod.editar_indice(solo_cabecera, [plan])
    assert "2026-01-01-a/spec.md" in nuevo and not problemas, (nuevo, problemas)


# ---------------------------------------------------------------- T-43: roadmaps de otros proyectos (sesión kairos)

def _proyecto_slug(tmp_path, filas, filas_cal=""):
    roadmap = tmp_path / "docs" / "roadmap"
    roadmap.mkdir(parents=True)
    (roadmap / "README.md").write_text(INDICE_SLUG.format(filas=filas), encoding="utf-8")
    (roadmap / "CALIBRATION.md").write_text(CALIBRATION.format(filas=filas_cal), encoding="utf-8")
    return roadmap


def _fila_slug(estado, nombre="2026-01-01-demo"):
    return (f"| {nombre[:10]} | {nombre[11:]} | {estado} | 1.200 € | [spec]({nombre}/spec.md) | "
            f"[evaluación]({nombre}/evaluation.md) | [plan]({nombre}/improvement-plan.md) |")


def _cerrada(roadmap, nombre="2026-01-01-demo"):
    return iniciativa(roadmap, nombre, spec=artefacto("spec", "implementada"),
                      evaluation=artefacto("evaluacion", "completado"), plan=artefacto("plan", "completado"),
                      tasks=ledger("completado", ("completado", "completado")), retro=RETRO)


# Formato literal del índice de knowledge-graphs (celda `Estado` descriptiva).
ESTADO_KG = ("spec `implementada` · evaluación `completado` · plan `completado` "
             "(38/38 tareas, 8 fases; retro hecha)")


def test_celda_estado_descriptiva_que_concuerda_no_es_desfase_ni_se_reescribe(tmp_path):
    roadmap = _proyecto_slug(tmp_path, _fila_slug(ESTADO_KG), filas_cal=CAL_DEMO)
    _cerrada(roadmap)
    code, out = run_json(roadmap, "--check")
    assert code == 0 and not out["desfases"], out
    antes = snapshot(tmp_path)
    assert run(roadmap)[0] == 0 and snapshot(tmp_path) == antes


def test_celda_estado_descriptiva_que_discrepa_solo_cambia_sus_tokens(tmp_path):
    """Discrepa el plan: la escritura cambia SOLO ese token y conserva el texto del autor; luego, idempotente."""
    celda = "spec `aprobada` · evaluación `completado` · plan `borrador` (1/2 tareas; nota del autor)"
    roadmap = _proyecto_slug(tmp_path, _fila_slug(celda))
    iniciativa(roadmap, "2026-01-01-demo", spec=artefacto("spec", "aprobada"),
               evaluation=artefacto("evaluacion", "completado"), plan=artefacto("plan", "en-progreso"),
               tasks=ledger("en-progreso", ("completado", "en-progreso")))
    code, out = run_json(roadmap, "--check")
    assert code == 1 and [d["tipo"] for d in out["desfases"]] == ["indice"], out
    assert run(roadmap)[0] == 0
    texto = (roadmap / "README.md").read_text(encoding="utf-8")
    esperada = "spec `aprobada` · evaluación `completado` · plan `en-progreso` (1/2 tareas; nota del autor)"
    assert _fila_slug(esperada) in texto.splitlines(), texto
    assert run_json(roadmap, "--check")[0] == 0


def test_celda_descriptiva_sin_estados_antepone_la_palabra_y_no_borra_texto(tmp_path):
    roadmap = _proyecto_slug(tmp_path, _fila_slug("pendiente de revisar con el equipo"))
    iniciativa(roadmap, "2026-01-01-demo", spec=artefacto("spec", "aprobada"),
               plan=artefacto("plan", "en-progreso"), tasks=ledger("en-progreso", ("completado", "en-progreso")))
    assert run(roadmap)[0] == 0
    texto = (roadmap / "README.md").read_text(encoding="utf-8")
    assert _fila_slug("en curso · pendiente de revisar con el equipo") in texto.splitlines(), texto
    antes = snapshot(tmp_path)
    assert run_json(roadmap, "--check")[0] == 0 and run(roadmap)[0] == 0 and snapshot(tmp_path) == antes


LEDGER_C01 = ("---\ntasks: demo\nestado: en-progreso\n---\n\n# Checklist — demo\n\n## Checklist\n\n"
              "- [x] C-01 primera comprobación\n- [x] C-02 segunda comprobación\n")


def test_ledger_sin_tareas_txx_es_no_derivable_sin_escritura(tmp_path):
    roadmap = _proyecto_slug(tmp_path, _fila_slug("spec `aprobada` · checklist heredada (2/2)"))
    iniciativa(roadmap, "2026-01-01-demo", spec=artefacto("spec", "aprobada"),
               evaluation=artefacto("evaluacion", "completado"), plan=artefacto("plan", "borrador"),
               tasks=LEDGER_C01)
    code, out = run_json(roadmap, "--check")
    assert code == 0 and not out["desfases"], out
    assert any(a["tipo"] == "no-derivable" and a["iniciativa"] == "2026-01-01-demo" for a in out["avisos"]), out
    antes = snapshot(tmp_path)
    assert run(roadmap)[0] == 0 and snapshot(tmp_path) == antes


def test_ledger_no_verificable_no_escribe_ni_propone_nada_indice_incluido(tmp_path):
    """Ledger > 256 KiB con la cabecera atrasada y la retro hecha (iniciativa cerrada de verdad): solo el aviso
    `no-verificable`; ni fila del índice («en curso» sería un retroceso), ni ledger, plan o spec."""
    roadmap = _proyecto_slug(tmp_path, _fila_slug("spec `implementada` · plan `completado` (74/74; PR fusionado)"),
                             filas_cal=CAL_DEMO)
    relleno = "\n".join(f"<!-- relleno {n} {'x' * 200} -->" for n in range(1400))
    c = iniciativa(roadmap, "2026-01-01-demo", retro=RETRO, spec=artefacto("spec", "implementada"),
                   plan=artefacto("plan", "completado"),
                   tasks=ledger("en-progreso", ("completado", "completado")) + relleno + "\n")
    iniciativa(roadmap, "2026-01-02-otra", spec=artefacto("spec", "borrador"),
               tasks=ledger("en-progreso", ("completado",)) + relleno + "\n")
    assert (c / "tasks.md").stat().st_size > 256 * 1024
    code, out = run_json(roadmap, "--check")
    assert code == 0 and not out["desfases"], out
    tipos = {(a["iniciativa"], a["tipo"]) for a in out["avisos"]}
    assert {("2026-01-01-demo", "no-verificable"), ("2026-01-02-otra", "no-verificable")} <= tipos, out
    antes = snapshot(tmp_path)
    assert run(roadmap)[0] == 0 and snapshot(tmp_path) == antes
    assert "2026-01-02-otra" not in (roadmap / "README.md").read_text(encoding="utf-8")


def test_la_comprobacion_de_sesion_respeta_la_celda_descriptiva(tmp_path):
    """El bloque de sesión (caché por firma) llega a la misma conclusión: sin desfase del índice."""
    roadmap = _proyecto_slug(tmp_path, _fila_slug(ESTADO_KG), filas_cal=CAL_DEMO)
    _cerrada(roadmap)
    informe = _mod().comprobar(tmp_path)
    assert not informe["desfases"], informe
    assert not _mod().comprobar(tmp_path)["desfases"]          # segunda vez, desde la caché


# ---------------------------------------------------------------- T-43 fix1 (revisión intento 1, gaps 4-9)

def _filas_demo(roadmap):
    return [l for l in (roadmap / "README.md").read_text(encoding="utf-8").splitlines() if "2026-01-01-demo/" in l]


def test_no_verificable_con_retro_hecha_conserva_la_retro(tmp_path):
    """Gap 4: un ledger no verificable no pierde `retro=True`: `retro_abiertas` la incluye y el bloque de sesión de
    `progress-report.py` no vuelve a pedir /retro de una iniciativa que ya la tiene."""
    roadmap = _proyecto_slug(tmp_path, _fila_slug("spec `implementada` · plan `completado` (74/74)"), filas_cal=CAL_DEMO)
    relleno = "\n".join(f"<!-- relleno {n} {'x' * 200} -->" for n in range(1400))
    iniciativa(roadmap, "2026-01-01-demo", retro=RETRO, spec=artefacto("spec", "implementada"),
               plan=artefacto("plan", "completado"),
               tasks=ledger("en-progreso", ("completado", "completado")) + relleno + "\n")
    iniciativa(roadmap, "2026-01-02-otra", spec=artefacto("spec", "aprobada"),
               tasks=ledger("en-progreso", ("completado",)) + relleno + "\n")
    code, out = run_json(roadmap, "--check")
    assert code == 0 and "2026-01-01-demo" in out["retro_abiertas"], out
    assert "2026-01-02-otra" not in out["retro_abiertas"], out
    assert "2026-01-01-demo" in _mod().comprobar(tmp_path)["retro_abiertas"]
    r = subprocess.run([sys.executable, str(KIT / "progress-report.py"), "session", "--root", str(tmp_path)],
                       capture_output=True, encoding="utf-8", errors="replace", timeout=60)
    assert "/retro demo" not in r.stdout, r.stdout


def test_la_celda_nunca_rebaja_un_estado(tmp_path):
    """Gap 5: el plan derivado es `aprobado` (sin retro) y la celda dice `completado`: no se rebaja ni es desfase."""
    celda = "spec `aprobada` · plan `completado` (2/2 tareas)"
    roadmap = _proyecto_slug(tmp_path, _fila_slug(celda))
    iniciativa(roadmap, "2026-01-01-demo", spec=artefacto("spec", "aprobada"), plan=artefacto("plan", "aprobado"),
               tasks=ledger("completado", ("completado", "completado")))
    code, out = run_json(roadmap, "--check")
    assert not [d for d in out["desfases"] if d["tipo"] == "indice"], out
    run(roadmap)
    assert _filas_demo(roadmap) == [_fila_slug(celda)]


def test_la_prosa_de_la_celda_no_se_toca(tmp_path):
    """Gap 5: «el diseño completado por Ana» es prosa, no el par «artefacto `estado`»: no pasa a «aprobado»."""
    celda = "en curso; el diseño completado por Ana"
    roadmap = _proyecto_slug(tmp_path, _fila_slug(celda))
    iniciativa(roadmap, "2026-01-01-demo", spec=artefacto("spec", "aprobada"), design=artefacto("design", "aprobado"),
               plan=artefacto("plan", "en-progreso"), tasks=ledger("en-progreso", ("completado", "en-progreso")))
    code, out = run_json(roadmap, "--check")
    assert code == 0 and not out["desfases"], out
    run(roadmap)
    assert _filas_demo(roadmap) == [_fila_slug(celda)]


def test_fuera_de_vocabulario_no_se_escribe_y_a_dice_lo_escrito(tmp_path):
    """Gap 5: un token que no es estado de ESE artefacto (`spec` `completado`) no se toca; el `a` del desfase es la
    celda que de verdad se escribe, no la etiqueta."""
    celda = "spec `completado` · plan `borrador` (nota)"
    roadmap = _proyecto_slug(tmp_path, _fila_slug(celda))
    iniciativa(roadmap, "2026-01-01-demo", spec=artefacto("spec", "aprobada"), plan=artefacto("plan", "en-progreso"),
               tasks=ledger("en-progreso", ("completado", "en-progreso")))
    code, out = run_json(roadmap, "--check")
    esperada = "spec `completado` · plan `en-progreso` (nota)"
    indice = [d for d in out["desfases"] if d["tipo"] == "indice"]
    assert code == 1 and [d["a"] for d in indice] == [esperada], out
    run(roadmap)
    assert _filas_demo(roadmap) == [_fila_slug(esperada)]


def test_mayusculas_concordantes_no_son_desfase(tmp_path):
    celda = "Spec `Aprobada` · Plan `En-progreso`"
    roadmap = _proyecto_slug(tmp_path, _fila_slug(celda))
    iniciativa(roadmap, "2026-01-01-demo", spec=artefacto("spec", "aprobada"), plan=artefacto("plan", "en-progreso"),
               tasks=ledger("en-progreso", ("completado", "en-progreso")))
    code, out = run_json(roadmap, "--check")
    assert code == 0 and not out["desfases"], out
    antes = snapshot(tmp_path)
    assert run(roadmap)[0] == 0 and snapshot(tmp_path) == antes


def _alinear(fila_):
    return fila_.replace("| ", "|  ").replace(" |", "  |")


def test_tabla_alineada_con_espacios(tmp_path):
    """Gap 7: una fila alineada con espacios que concuerda no es desfase; si discrepa, solo cambia su celda y el
    relleno del resto de la fila se conserva."""
    roadmap = _proyecto_slug(tmp_path, _alinear(_fila_slug(ESTADO_KG)), filas_cal=CAL_DEMO)
    _cerrada(roadmap)
    code, out = run_json(roadmap, "--check")
    assert code == 0 and not out["desfases"], out
    antes = snapshot(tmp_path)
    assert run(roadmap)[0] == 0 and snapshot(tmp_path) == antes
    (tmp_path / "b").mkdir()
    roadmap = _proyecto_slug(tmp_path / "b", _alinear(_fila_slug("spec `aprobada` · plan `borrador` (nota)")))
    iniciativa(roadmap, "2026-01-01-demo", spec=artefacto("spec", "aprobada"), plan=artefacto("plan", "en-progreso"),
               tasks=ledger("en-progreso", ("completado", "en-progreso")))
    run(roadmap)
    assert _filas_demo(roadmap) == [_alinear(_fila_slug("spec `aprobada` · plan `en-progreso` (nota)"))]


def test_etiqueta_inicial_y_token_suelto_se_actualizan(tmp_path):
    """Gap 8: con pares en la celda, la etiqueta inicial también se pone al día; un token suelto al principio (sin
    artefacto) hace de etiqueta y se sustituye, sin anteponer otra palabra contradictoria."""
    roadmap = _proyecto_slug(tmp_path, _fila_slug("en curso · spec `aprobada`"), filas_cal=CAL_DEMO)
    _cerrada(roadmap)
    run(roadmap)
    assert _filas_demo(roadmap) == [_fila_slug("cerrada · spec `implementada`")]
    (tmp_path / "b").mkdir()
    roadmap = _proyecto_slug(tmp_path / "b", _fila_slug("`en-progreso` · 3/8 tareas"), filas_cal=CAL_DEMO)
    _cerrada(roadmap)
    run(roadmap)
    assert _filas_demo(roadmap) == [_fila_slug("cerrada · 3/8 tareas")]
    assert run_json(roadmap, "--check")[0] == 0


def test_ledger_mixto_con_casillas_abiertas_no_se_cierra(tmp_path):
    """Gap 9: `### T-XX` al 100 % pero casillas `C-NN` abiertas de la checklist heredada: ni cierre ni propuesta;
    aviso `no-derivable` y nada escrito."""
    mixto = (LEDGER_C01.replace("- [x] C-02", "- [ ] C-02")
             + "\n### T-01 — tarea\n\n- **Estado**: completado\n\n**Criterios de aceptación**\n- [x] c1\n")
    roadmap = _proyecto_slug(tmp_path, _fila_slug("spec `aprobada` · checklist (1/2)"))
    iniciativa(roadmap, "2026-01-01-demo", spec=artefacto("spec", "aprobada"), plan=artefacto("plan", "borrador"),
               tasks=mixto)
    code, out = run_json(roadmap, "--check")
    tipos = [a["tipo"] for a in out["avisos"] if a["iniciativa"] == "2026-01-01-demo"]
    assert code == 0 and not out["desfases"] and "no-derivable" in tipos and "cierre-pendiente" not in tipos, out
    antes = snapshot(tmp_path)
    code, out = run_json(roadmap / "2026-01-01-demo", "--cerrar")     # la Fase 6 tampoco lo cierra: lo rechaza
    assert code == 1 and out["status"] == "open_tasks" and snapshot(tmp_path) == antes, out


# ---------------------------------------------------------------- T-43 fix2 (revisión intento 2, gaps 1-3)

def _reabierta(roadmap, nombre="2026-01-01-demo", ledger_estado="completado"):
    """Iniciativa cerrada (spec `implementada`, plan `completado`, retro hecha) con una tarea reabierta."""
    return iniciativa(roadmap, nombre, spec=artefacto("spec", "implementada"),
                      evaluation=artefacto("evaluacion", "completado"), plan=artefacto("plan", "completado"),
                      tasks=ledger(ledger_estado, ("completado", "en-progreso")), retro=RETRO)


@pytest.mark.parametrize("celda,esperada", [
    ("spec `implementada` · plan `completado` · ledger `completado`",
     "spec `implementada` · plan `completado` · ledger `en-progreso`"),
    ("cerrada · ledger `completado`", "en curso · ledger `en-progreso`"),
])
def test_tarea_reabierta_rebaja_el_ledger_de_la_celda(tmp_path, celda, esperada):
    """Gap 1: la reapertura con evidencia (tarea reabierta) es la excepción documentada a «solo sube»: el token del
    ledger de la celda baja con el ledger y la etiqueta inicial no lo contradice; `--check` lo cuenta como desfase."""
    roadmap = _proyecto_slug(tmp_path, _fila_slug(celda), filas_cal=CAL_DEMO)
    _reabierta(roadmap)
    code, out = run_json(roadmap, "--check")
    indice = [d for d in out["desfases"] if d["tipo"] == "indice"]
    assert code == 1 and [d["a"] for d in indice] == [esperada], out
    assert run(roadmap)[0] == 0
    assert _filas_demo(roadmap) == [_fila_slug(esperada)]
    assert run_json(roadmap, "--check")[0] == 0


def test_ledger_ya_reabierto_con_la_celda_atrasada_es_desfase(tmp_path):
    """Gap 1: el ledger ya está en `en-progreso` (lo reabrió otra herramienta) y la celda sigue en `completado`: la
    misma evidencia (tarea abierta) hace que `--check` lo vea y la escritura lo corrija."""
    roadmap = _proyecto_slug(tmp_path, _fila_slug("cerrada · ledger `completado`"), filas_cal=CAL_DEMO)
    _reabierta(roadmap, ledger_estado="en-progreso")
    code, out = run_json(roadmap, "--check")
    assert code == 1 and [d["a"] for d in out["desfases"] if d["tipo"] == "indice"] == [
        "en curso · ledger `en-progreso`"], out
    run(roadmap)
    assert _filas_demo(roadmap) == [_fila_slug("en curso · ledger `en-progreso`")]


def test_sin_reapertura_la_celda_sigue_sin_rebajar(tmp_path):
    """Gap 1: ningún otro caso rebaja: el plan derivado `aprobado` no baja el `completado` de la celda, y sin tareas
    abiertas el ledger tampoco."""
    celda = "spec `aprobada` · plan `completado` · ledger `completado`"
    roadmap = _proyecto_slug(tmp_path, _fila_slug(celda))
    iniciativa(roadmap, "2026-01-01-demo", spec=artefacto("spec", "aprobada"), plan=artefacto("plan", "aprobado"),
               tasks=ledger("completado", ("completado", "completado")))
    code, out = run_json(roadmap, "--check")
    assert not [d for d in out["desfases"] if d["tipo"] == "indice"], out
    run(roadmap)
    assert _filas_demo(roadmap) == [_fila_slug(celda)]


@pytest.mark.parametrize("celda,esperada", [
    ("ledger `cancelado` (retomada)", "ledger `en-progreso` (retomada)"),
    ("spec `obsoleta` · evaluación `cancelado` · plan `cancelado`",
     "spec `aprobada` · evaluación `completado` · plan `en-progreso`"),
])
def test_token_terminal_se_corrige_al_retomar(tmp_path, celda, esperada):
    """Gap 3: un token terminal de la celda (`cancelado`, `obsoleta`) se corrige cuando la iniciativa se retoma con
    evidencia (tarea abierta en el ledger), con el mismo criterio que el gap 1."""
    roadmap = _proyecto_slug(tmp_path, _fila_slug(celda))
    iniciativa(roadmap, "2026-01-01-demo", spec=artefacto("spec", "aprobada"),
               evaluation=artefacto("evaluacion", "completado"), plan=artefacto("plan", "en-progreso"),
               tasks=ledger("en-progreso", ("completado", "en-progreso")))
    code, out = run_json(roadmap, "--check")
    assert code == 1 and [d["a"] for d in out["desfases"] if d["tipo"] == "indice"] == [esperada], out
    run(roadmap)
    assert _filas_demo(roadmap) == [_fila_slug(esperada)]
    assert run_json(roadmap, "--check")[0] == 0


def test_token_terminal_sin_retomar_no_se_toca(tmp_path):
    """Gap 3: sin trabajo abierto en el ledger, un `cancelado` de la celda no se corrige."""
    celda = "plan `cancelado` (2/2 tareas)"
    roadmap = _proyecto_slug(tmp_path, _fila_slug(celda))
    iniciativa(roadmap, "2026-01-01-demo", spec=artefacto("spec", "aprobada"), plan=artefacto("plan", "aprobado"),
               tasks=ledger("completado", ("completado", "completado")))
    run(roadmap)
    assert _filas_demo(roadmap) == [_fila_slug(celda)]


def _sesion(root):
    r = subprocess.run([sys.executable, str(KIT / "progress-report.py"), "session", "--root", str(root)],
                       capture_output=True, encoding="utf-8", errors="replace", timeout=60)
    assert r.returncode == 0, r.stderr
    return r.stdout


@pytest.mark.parametrize("caso,remedio", [("mixto", "C-NN"), ("grande", "ledger-archive.py")])
def test_la_sesion_no_propone_un_cierre_que_fallara(tmp_path, caso, remedio):
    """Gap 2: con retro hecha y tareas `T-XX` al 100 %, un ledger mixto con casillas `C-NN` abiertas o > 256 KiB no se
    puede cerrar con `--cerrar` (`open_tasks` / `too_large`): el bloque de sesión no propone ese comando; dice el
    motivo y el remedio. La retro sigue contando (no vuelve a pedir /retro)."""
    roadmap = _proyecto_slug(tmp_path, _fila_slug("x"), filas_cal=CAL_DEMO)
    if caso == "mixto":
        tasks = (LEDGER_C01.replace("- [x] C-02", "- [ ] C-02")
                 + "\n### T-01 — tarea\n\n- **Estado**: completado\n\n**Criterios de aceptación**\n- [x] c1\n")
    else:
        relleno = "\n".join(f"<!-- relleno {n} {'x' * 200} -->" for n in range(1400))
        tasks = ledger("en-progreso", ("completado", "completado")) + relleno + "\n"
    c = iniciativa(roadmap, "2026-01-01-demo", retro=RETRO, spec=artefacto("spec", "aprobada"), tasks=tasks)
    assert run_json(c, "--cerrar")[0] == 1                      # el comando fallaría de verdad
    informe = _mod().comprobar(tmp_path)
    assert "2026-01-01-demo" in informe["retro_abiertas"], informe            # la retro sigue hecha (fix1, gap 4)
    assert "2026-01-01-demo" in informe["cierre_bloqueado"], informe
    salida = _sesion(tmp_path)
    assert "--cerrar" not in salida and "/retro demo" not in salida, salida
    assert "cierre bloqueado" in salida and remedio in salida, salida


def test_la_sesion_sigue_proponiendo_el_cierre_que_si_funciona(tmp_path):
    """Gap 2: una iniciativa cerrable de verdad conserva el comando exacto."""
    roadmap = proyecto(tmp_path, filas_cal=CAL_DEMO)
    iniciativa(roadmap, "2026-01-01-demo", tasks=ledger("en-progreso"), retro=RETRO)
    assert "2026-01-01-demo" not in _mod().comprobar(tmp_path)["cierre_bloqueado"]
    assert "roadmap-sync.py docs/roadmap/2026-01-01-demo --cerrar" in _sesion(tmp_path)


# ---------------------------------------------------------------- vía rápida exenta de retro (plugin-audit-2 T-34)
MARCA_EXENTA = "- **Retro**: exenta (vía rápida)"


def ledger_rapido(marca=True, flujo="flujo: rapido\n"):
    return (f"---\ntasks: demo\nestado: completado\n{flujo}---\n\n# Demo\n\n" + (MARCA_EXENTA + "\n\n" if marca else "")
            + "## Fase 1 — Única\n\n### T-01 — t\n\n- **Estado**: completado\n\n**Criterios de aceptación**\n- [x] a\n")


def test_via_rapida_exenta_no_cuenta_como_retro_pendiente(tmp_path):
    roadmap = proyecto(tmp_path)
    c = iniciativa(roadmap, "2026-01-01-demo", tasks=ledger_rapido(), spec=artefacto("spec", "aprobada"))
    code, out = run_json(c)
    assert code == 0
    assert not [a for a in out["avisos"] if a["tipo"] == "retro-pendiente"]
    assert "2026-01-01-demo" in out["retro_abiertas"]
    assert "estado: implementada" in (c / "spec.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("marca, flujo", [(False, "flujo: rapido\n"), (True, "")])
def test_via_rapida_sin_marca_o_marca_sin_flujo_rapido_sigue_retro_pendiente(tmp_path, marca, flujo):
    roadmap = proyecto(tmp_path)
    c = iniciativa(roadmap, "2026-01-01-demo", tasks=ledger_rapido(marca=marca, flujo=flujo))
    code, out = run_json(c)
    assert code == 0
    assert [a["tipo"] for a in out["avisos"] if a["iniciativa"] == "2026-01-01-demo"] == ["retro-pendiente"]
