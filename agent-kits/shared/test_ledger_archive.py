#!/usr/bin/env python3
"""Tests de ledger-archive.py (archivado determinista de la historia cerrada del ledger). Ejecuta: pytest -q."""
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # también cuando otra suite carga este fichero
from test_ledger_lint import ronda_con_registro  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "ledger-archive.py")
SLUG_DIR = "2026-01-01-demo"
FECHA = "2026-10-15"

CABECERA = """---
tasks: demo
estado: en-progreso
verificacion: obligatoria
---
# Checklist — demo

> **⚠️ Ledger canónico de progreso.** Fuente única de verdad.

## Resumen de progreso

| Fase | Completadas | Total | Progreso |
|---|---|---|---|
| Fase 1 — Uno | 1 | {total} | x% |

## Fase 1 — Uno

### T-01 — Tarea uno

- **Estado**: en-progreso
- **Verificación**: {verif_t01}

**Criterios de aceptación**
- [ ] c1

### T-02 — Tarea dos

- **Estado**: completado
- **Verificación**: `pytest -q` → verde

**Criterios de aceptación**
- [x] c1
"""

TABLA = ("| # | Grado | Gap | Tarea | Corrección | Evidencia |\n"
         "|---|---|---|---|---|---|\n")

R1 = ("## Revisión de dos lentes — intento 1: Fase 1 (T-01) — un Important\n\n" +
      "Lentes A+B de contexto fresco sobre el diff de la fase; narrativa ya cerrada. " * 8 + "\n\n" +
      TABLA +
      "| 1 | Important | gap uno | T-01 | corregido en abc123 | test verde |\n\n")
R2 = ("## Revisión de dos lentes — intento 2: Fase 1 (T-01) — un gap pendiente\n\n" + TABLA +
      "| 1 | Important | gap dos | T-01 | pendiente | — |\n\n")
R3 = "## Revisión de dos lentes — intento 3: Fase 1 (T-01) — sin gaps\n\nSin gaps nuevos.\n\n"
RT2 = "## Revisión de dos lentes — intento 1: Fase 1 (T-02) — sin gaps\n\nLimpio.\n"


def ledger(verif_t01="`pytest -q` → verde"):
    return CABECERA.format(total=2, verif_t01=verif_t01) + "\n" + R1 + R2 + R3 + RT2


# Ledger con una ronda ANÓNIMA «sin gaps» que hereda las menciones de la sección anterior: si se
# quitara la anterior, la anónima heredaría de otra (o de nada) y la tarea perdería su cierre.
T03 = """
### T-03 — Tarea tres

- **Estado**: completado
- **Verificación**: `pytest -q` → verde

**Criterios de aceptación**
- [x] c1
"""
ANON_PREV = ("## Revisión de dos lentes — intento 1: Fase 1 — dos Minor\n\n" + TABLA +
             "| 1 | Minor | gap a | T-03 | corregido en def456 | test verde |\n\n")
ANON = "## Revisión de dos lentes — intento 2: sin gaps\n\n"


def ledger_anonimo():
    base = CABECERA.format(total=3, verif_t01="`pytest -q` → verde") + T03
    return base + "\n## Notas\n\nTexto.\n\n" + ANON_PREV + ANON + RT2


def _carpeta(tmp, texto, newline="\n"):
    carpeta = os.path.join(tmp, "docs", "roadmap", SLUG_DIR)
    os.makedirs(carpeta, exist_ok=True)
    with open(os.path.join(carpeta, "tasks.md"), "wb") as fh:
        fh.write(texto.replace("\n", newline).encode("utf-8"))
    return carpeta


def run(carpeta, *extra):
    r = subprocess.run([sys.executable, SCRIPT, carpeta, "--fecha", FECHA, *extra],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout, r.stderr


def run_json(carpeta, *extra):
    code, out, err = run(carpeta, "--json", *extra)
    assert code == 0, (out, err)
    return json.loads(out)


def leer(path):
    with open(path, "rb") as fh:
        return fh.read()


def _lint_mod():
    spec = importlib.util.spec_from_file_location("ledger_lint_test_archive",
                                                  os.path.join(HERE, "ledger-lint.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def invariantes(mod, texto):
    secs = mod.secciones_revision(texto)
    tareas = {t["id"] for t in mod.parse_ledger(texto)["tareas"]}
    for s in secs:
        tareas |= mod.menciones(s)
    out = {}
    for t in sorted(tareas):
        intento, filas = mod.filas_pendientes_de_tarea(secs, t)
        out[t] = (intento, [(f["gap"], f["tarea"], f["grado"]) for f in filas],
                  mod.ultimo_intento_para(secs, [t]))
    out["__max__"] = max((s["intento"] for s in secs), default=None)
    return out


def test_en_seco_no_escribe_nada_y_propone_solo_el_primer_intento():
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = _carpeta(tmp, ledger())
        antes = leer(os.path.join(carpeta, "tasks.md"))
        d = run_json(carpeta)
        assert d["aplicado"] is False
        assert [s["cabecera"] for s in d["secciones"]] == [R1.splitlines()[0][3:]]
        assert leer(os.path.join(carpeta, "tasks.md")) == antes
        assert not os.path.exists(os.path.join(carpeta, "execution-history.md"))
        assert d["bytes_despues"] < d["bytes_antes"] == len(antes)


def test_apply_archiva_solo_la_superada_y_deja_el_resto_con_motivo():
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = _carpeta(tmp, ledger())
        d = run_json(carpeta, "--apply")
        assert d["aplicado"] is True
        nuevo = leer(os.path.join(carpeta, "tasks.md")).decode("utf-8")
        assert "intento 1: Fase 1 (T-01)" not in nuevo.split("## Historial archivado")[0]
        for r in (R2, R3, RT2):
            assert r.splitlines()[0] in nuevo
        sha = hashlib.sha256(R1.encode("utf-8")).hexdigest()
        assert d["secciones"][0]["sha256"] == sha
        linea = (f"- {FECHA} · «Revisión de dos lentes — intento 1: Fase 1 (T-01) — un Important» → "
                 f"[execution-history.md](execution-history.md) · SHA-256 `{sha}`")
        # Debajo del puntero, su `cuenta`: el sitio que ocupaba, a quién suma ronda y el sello.
        puntero, cuenta = nuevo.rstrip("\n").rsplit("\n", 1)
        assert puntero.endswith("## Historial archivado\n\n" + linea), nuevo[-600:]
        assert re.fullmatch(r"  - cuenta 0 · rondas T-01 · `[0-9a-f]{12}`", cuenta), cuenta
        motivos = {o["cabecera"][:45]: o["motivo"] for o in d["omitidas"]}
        assert len(d["omitidas"]) == 3, d["omitidas"]
        assert "pendiente" in motivos["Revisión de dos lentes — intento 2: Fase 1 (T"]
        assert "última" in motivos["Revisión de dos lentes — intento 1: Fase 1 (T"]
        assert "supera" in motivos["Revisión de dos lentes — intento 3: Fase 1 (T"]


def test_invariantes_y_ledger_lint_identicos_antes_y_despues():
    mod = _lint_mod()
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = _carpeta(tmp, ledger())
        path = os.path.join(carpeta, "tasks.md")
        antes = leer(path).decode("utf-8")
        err_antes, _ = mod.lint(path)
        run_json(carpeta, "--apply")
        despues = leer(path).decode("utf-8")
        assert despues != antes
        assert invariantes(mod, despues) == invariantes(mod, antes)
        err_despues, avisos = mod.lint(path)
        assert len(err_despues) <= len(err_antes) == 0, err_despues
        assert not any("no casa con REVISION_HDR_PATTERN" in a for a in avisos), avisos


def test_historico_conserva_el_bloque_byte_a_byte_con_su_sha():
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = _carpeta(tmp, ledger())
        run_json(carpeta, "--apply")
        hist = leer(os.path.join(carpeta, "execution-history.md")).decode("utf-8")
        sha = hashlib.sha256(R1.encode("utf-8")).hexdigest()
        assert hist.startswith("# Historial de ejecución — demo\n")
        assert (f"## Archivado {FECHA} — Revisión de dos lentes — intento 1: Fase 1 (T-01) — un "
                f"Important (bytes sin cambios)") in hist
        assert f"SHA-256 del bloque: `{sha}`." in hist
        assert R1 in hist


def test_segunda_ejecucion_no_hace_nada_ni_duplica():
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = _carpeta(tmp, ledger())
        run_json(carpeta, "--apply")
        t1 = leer(os.path.join(carpeta, "tasks.md"))
        h1 = leer(os.path.join(carpeta, "execution-history.md"))
        d = run_json(carpeta, "--apply")
        assert d["secciones"] == [] and d["verificaciones"] == []
        assert leer(os.path.join(carpeta, "tasks.md")) == t1
        assert leer(os.path.join(carpeta, "execution-history.md")) == h1
        assert t1.decode("utf-8").count("## Historial archivado") == 1


def test_historico_que_ya_tiene_el_sha_no_se_duplica():
    """Corte entre las dos escrituras: el histórico ya se escribió y el ledger no."""
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = _carpeta(tmp, ledger())
        sha = hashlib.sha256(R1.encode("utf-8")).hexdigest()
        previo = f"# Historial de ejecución — demo\n\n## Archivado previo\n\nSHA-256 del bloque: `{sha}`.\n\n{R1}"
        with open(os.path.join(carpeta, "execution-history.md"), "wb") as fh:
            fh.write(previo.encode("utf-8"))
        run_json(carpeta, "--apply")
        hist = leer(os.path.join(carpeta, "execution-history.md")).decode("utf-8")
        assert hist == previo
        nuevo = leer(os.path.join(carpeta, "tasks.md")).decode("utf-8")
        assert R1.splitlines()[0] not in nuevo and f"SHA-256 `{sha}`" in nuevo


def test_anonima_que_hereda_de_la_anterior_bloquea_su_archivado():
    mod = _lint_mod()
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = _carpeta(tmp, ledger_anonimo())
        path = os.path.join(carpeta, "tasks.md")
        antes = leer(path).decode("utf-8")
        # precondición: la anónima es el cierre de T-03 POR HERENCIA
        assert mod.ultimo_intento_para(mod.secciones_revision(antes), ["T-03"]) == 2
        d = run_json(carpeta, "--apply")
        assert d["secciones"] == []
        motivos = {o["cabecera"]: o["motivo"] for o in d["omitidas"]}
        assert "invariante" in motivos[ANON_PREV.splitlines()[0][3:]], motivos
        assert leer(path).decode("utf-8") == antes


def test_cambio_de_herencia_sin_efecto_en_las_tareas_tambien_bloquea_y_es_idempotente():
    """Caso del ledger real (Bloque21 · ciclo correctivo): la ronda anónima hereda de la sección
    INMEDIATAMENTE anterior (T-02 intento 2); al quitarla heredaría de la de T-01 intento 5, y como
    T-01 y T-02 ya tienen intentos más altos y ninguna fila pendiente, ningún resultado POR TAREA
    cambia — pero la ronda pasaría a «cerrar» otra tarea, y en la siguiente ejecución aparecerían
    candidatas nuevas (no idempotente). No se archiva, y una segunda pasada no encuentra nada."""
    texto = (CABECERA.format(total=2, verif_t01="`pytest -q` → verde") + "\n"
             "## Revisión de dos lentes — intento 9: Fase 1 (T-02)\n\nCerrada.\n\n"
             "## Revisión de dos lentes — intento 5: Fase 1 (T-01)\n\nCerrada.\n\n"
             "## Revisión de dos lentes — intento 2: Fase 1 (T-02)\n\nCerrada.\n\n"
             "## Revisión de dos lentes — intento 3: sin gaps\n\n"
             "## Revisión de dos lentes — intento 1: Fase 1 (T-01) — cierre\n\nCerrada.\n")
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = _carpeta(tmp, texto)
        d = run_json(carpeta, "--apply")
        motivos = {o["cabecera"]: o["motivo"] for o in d["omitidas"]}
        assert "herencia" in motivos["Revisión de dos lentes — intento 2: Fase 1 (T-02)"], motivos
        t1 = leer(os.path.join(carpeta, "tasks.md"))
        assert run_json(carpeta, "--apply")["secciones"] == []
        assert leer(os.path.join(carpeta, "tasks.md")) == t1


def test_historico_con_finales_mezclados_no_se_reescribe():
    """El histórico real mezcla CRLF y LF: solo se AÑADE al final; lo previo queda byte a byte."""
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = _carpeta(tmp, ledger())
        previo = "# Historial\r\n\r\nviejo CRLF\r\n\nviejo LF\nmás LF\n".encode("utf-8")
        with open(os.path.join(carpeta, "execution-history.md"), "wb") as fh:
            fh.write(previo)
        run_json(carpeta, "--apply")
        hist = leer(os.path.join(carpeta, "execution-history.md"))
        assert hist.startswith(previo)
        assert R1.encode("utf-8") in hist[len(previo):]       # LF dominante en lo añadido


def test_verificacion_posterior_que_empeora_no_escribe_y_sale_con_1(monkeypatch, capsys):
    spec = importlib.util.spec_from_file_location("ledger_archive_mut", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = _carpeta(tmp, ledger())
        antes = leer(os.path.join(carpeta, "tasks.md"))
        reales = mod.errores_lint
        monkeypatch.setattr(mod, "errores_lint",
                            lambda data: reales(data) + ([] if data == antes else ["colada"]))
        assert mod.main([carpeta, "--apply", "--fecha", FECHA]) == 1
        assert "ledger-lint empeoraría" in capsys.readouterr().err
        assert leer(os.path.join(carpeta, "tasks.md")) == antes
        assert not os.path.exists(os.path.join(carpeta, "execution-history.md"))


def test_verificacion_larga_se_recorta_a_la_primera_frase_y_el_original_va_al_historico():
    mod = _lint_mod()
    larga = "Primera frase corta. " + "palabra " * 300
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = _carpeta(tmp, ledger(verif_t01=larga.strip()))
        d = run_json(carpeta, "--apply")
        original = f"- **Verificación**: {larga.strip()}\n"
        sha = hashlib.sha256(original.encode("utf-8")).hexdigest()
        assert d["verificaciones"] == [{"tarea": "T-01", "sha256": sha,
                                        "bytes": len(original.encode("utf-8"))}]
        nuevo = leer(os.path.join(carpeta, "tasks.md")).decode("utf-8")
        esperado = ("- **Verificación**: Primera frase corta. Detalle archivado: "
                    f"[execution-history.md](execution-history.md) · SHA-256 `{sha[:12]}`.")
        assert esperado + "\n" in nuevo
        assert "- **Verificación**: `pytest -q` → verde" in nuevo     # la corta (T-02) no se toca
        hist = leer(os.path.join(carpeta, "execution-history.md")).decode("utf-8")
        assert original in hist and f"## Archivado {FECHA} — T-01 · Verificación (bytes sin cambios)" in hist
        errores, _ = mod.lint(os.path.join(carpeta, "tasks.md"))
        assert errores == []                                           # verificacion: obligatoria


def test_verificacion_sin_punto_se_corta_en_frontera_de_palabra_y_respeta_el_umbral():
    larga = ("abcdefghi " * 250).strip()
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = _carpeta(tmp, ledger(verif_t01=larga))
        assert run_json(carpeta, "--verificacion-max", "5000")["verificaciones"] == []
        run_json(carpeta, "--apply")
        nuevo = leer(os.path.join(carpeta, "tasks.md")).decode("utf-8")
        campo = next(ln for ln in nuevo.splitlines() if ln.startswith("- **Verificación**: abc"))
        frase = campo[len("- **Verificación**: "):campo.index(" Detalle archivado:")]
        assert len(frase) <= 401 and re.fullmatch(r"(abcdefghi )*abcdefghi…?", frase), frase


def test_crlf_se_conserva():
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = _carpeta(tmp, ledger(), newline="\r\n")
        run_json(carpeta, "--apply")
        for nombre in ("tasks.md", "execution-history.md"):
            datos = leer(os.path.join(carpeta, nombre))
            assert b"\r\n" in datos and datos.count(b"\n") == datos.count(b"\r\n"), nombre
        hist = leer(os.path.join(carpeta, "execution-history.md"))
        assert R1.replace("\n", "\r\n").encode("utf-8") in hist


def test_carpeta_sin_tasks_md_es_error_de_uso():
    with tempfile.TemporaryDirectory() as tmp:
        code, out, err = run(tmp)
        assert code == 2, (out, err)
        assert "tasks.md" in err


def test_salida_legible_resume_bytes():
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = _carpeta(tmp, ledger())
        code, out, _ = run(carpeta)
        assert code == 0
        assert "en seco" in out and "bytes" in out and "intento 1: Fase 1 (T-01)" in out


# ----------------------------------------------------------------- (D) Notas largas ----

NOTA_LARGA = "Primera frase de la nota. " + "detalle largo " * 80
NOTA_CORTA = "nota corta que se queda tal cual."


def ledger_notas(estado_t01="completado", nota_t01=NOTA_LARGA, nota_t02=NOTA_CORTA):
    hechas = 2 if estado_t01 == "completado" else 1
    return f"""---
tasks: demo
estado: en-progreso
---
# Checklist — demo

## Resumen de progreso

| Fase | Completadas | Total | Progreso |
|---|---|---|---|
| Fase 1 — Uno | {hechas} | 2 | x% |

## Fase 1 — Uno

### T-01 — Tarea uno

- **Estado**: {estado_t01}
- **Verificación**: `pytest -q` → verde

**Criterios de aceptación**
- [{'x' if estado_t01 == 'completado' else ' '}] c1

**Notas**: {nota_t01}

### T-02 — Tarea dos

- **Estado**: completado
- **Verificación**: `pytest -q` → verde

**Criterios de aceptación**
- [x] c1

**Notas**: {nota_t02}

## Notas finales

Texto libre del ledger que no es una Nota de tarea.
"""


def test_nota_larga_de_tarea_completada_se_recorta_con_puntero_y_sha():
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = _carpeta(tmp, ledger_notas())
        d = run_json(carpeta, "--apply")
        original = f"**Notas**: {NOTA_LARGA}\n"
        sha = hashlib.sha256(original.encode("utf-8")).hexdigest()
        assert d["notas"] == [{"tarea": "T-01", "sha256": sha,
                               "bytes": len(original.encode("utf-8"))}]
        nuevo = leer(os.path.join(carpeta, "tasks.md")).decode("utf-8")
        esperado = ("**Notas**: Primera frase de la nota. Detalle archivado: "
                    f"[execution-history.md](execution-history.md) · SHA-256 `{sha[:12]}`.")
        assert esperado + "\n" in nuevo
        assert f"**Notas**: {NOTA_CORTA}\n" in nuevo                 # la corta no se toca
        assert "Texto libre del ledger que no es una Nota de tarea." in nuevo
        hist = leer(os.path.join(carpeta, "execution-history.md")).decode("utf-8")
        assert original in hist and f"## Archivado {FECHA} — T-01 · Notas (bytes sin cambios)" in hist
        assert f"SHA-256 del bloque: `{sha}`." in hist
        errores, _ = _lint_mod().lint(os.path.join(carpeta, "tasks.md"))
        assert errores == []


def test_nota_de_tarea_no_completada_queda_intacta():
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = _carpeta(tmp, ledger_notas(estado_t01="en-progreso"))
        antes = leer(os.path.join(carpeta, "tasks.md"))
        assert run_json(carpeta, "--apply")["notas"] == []
        assert leer(os.path.join(carpeta, "tasks.md")) == antes
        assert not os.path.exists(os.path.join(carpeta, "execution-history.md"))


def test_notas_segunda_ejecucion_no_archiva_nada_ni_duplica():
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = _carpeta(tmp, ledger_notas())
        run_json(carpeta, "--apply")
        t1 = leer(os.path.join(carpeta, "tasks.md"))
        h1 = leer(os.path.join(carpeta, "execution-history.md"))
        d = run_json(carpeta, "--apply")
        assert d["notas"] == [] and d["aplicado"] is False
        assert leer(os.path.join(carpeta, "tasks.md")) == t1
        assert leer(os.path.join(carpeta, "execution-history.md")) == h1


def test_notas_max_es_configurable():
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = _carpeta(tmp, ledger_notas())
        assert run_json(carpeta, "--notas-max", "5000")["notas"] == []
        assert [n["tarea"] for n in run_json(carpeta, "--notas-max", "20")["notas"]] == ["T-01", "T-02"]


def test_notas_crlf_se_conserva():
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = _carpeta(tmp, ledger_notas(), newline="\r\n")
        run_json(carpeta, "--apply")
        for nombre in ("tasks.md", "execution-history.md"):
            datos = leer(os.path.join(carpeta, nombre))
            assert datos.count(b"\n") == datos.count(b"\r\n") > 0, nombre
        hist = leer(os.path.join(carpeta, "execution-history.md"))
        assert f"**Notas**: {NOTA_LARGA}\r\n".encode("utf-8") in hist


def test_notas_con_verificacion_posterior_que_falla_no_escribe_y_sale_con_1(monkeypatch, capsys):
    spec = importlib.util.spec_from_file_location("ledger_archive_mut2", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = _carpeta(tmp, ledger_notas())
        antes = leer(os.path.join(carpeta, "tasks.md"))
        reales = mod.errores_lint
        monkeypatch.setattr(mod, "errores_lint",
                            lambda data: reales(data) + ([] if data == antes else ["colada"]))
        assert mod.main([carpeta, "--apply", "--fecha", FECHA]) == 1
        assert "ledger-lint empeoraría" in capsys.readouterr().err
        assert leer(os.path.join(carpeta, "tasks.md")) == antes
        assert not os.path.exists(os.path.join(carpeta, "execution-history.md"))


def test_nota_dentro_de_valla_de_codigo_no_se_toca():
    nota = "corta.\n\n```\n**Notas**: " + NOTA_LARGA + "\n```"
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = _carpeta(tmp, ledger_notas(nota_t01="ejemplo corto", nota_t02=nota))
        assert run_json(carpeta, "--apply")["notas"] == []


# ------------------------------------------------- H-36 (auditoría 2026-11-09, T-16): sin bucles por carácter

def _la_mod(nombre="ledger_archive_h36"):
    spec = importlib.util.spec_from_file_location(nombre, SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _ledgers_del_repo():
    raiz = os.path.join(os.path.dirname(os.path.dirname(HERE)), "docs", "roadmap")
    for carpeta in sorted(os.listdir(raiz)):
        ruta = os.path.join(raiz, carpeta, "tasks.md")
        if os.path.isfile(ruta):
            with open(ruta, encoding="utf-8", errors="replace") as fh:
                yield carpeta, fh.read()


def _split_fila_md_referencia(ln):
    """La implementación anterior, carácter a carácter: el oráculo de la equivalencia."""
    celdas, actual, en_codigo = [], [], False
    for ch in ln.strip().strip("|"):
        if ch == "`":
            en_codigo = not en_codigo
            actual.append(ch)
        elif ch == "|" and not en_codigo:
            celdas.append("".join(actual).strip())
            actual = []
        else:
            actual.append(ch)
    celdas.append("".join(actual).strip())
    return celdas


def test_bloques_revision_no_recorre_el_ledger_caracter_a_caracter(monkeypatch):
    """H-36: `bloques_revision` enumeraba cada carácter del ledger dos veces por llamada (5,6 s con un
    ledger de 507 KB entre archive y lint); ahora indexa los saltos de línea con una búsqueda."""
    mod = _la_mod()
    texto = "".join(f"## Revisión de dos lentes — intento {n}: Fase {n}\n\n| # | Grado | Gap | Tarea | Corrección | Evidencia |\n"
                    f"|---|---|---|---|---|---|\n| 1 | Minor | gap `a|b` {n} | T-0{n % 9 + 1} | corregido | e |\n\n" + "x" * 2000 + "\n"
                    for n in range(1, 30))
    vistos = [0]
    original = enumerate
    def contado(iterable, *a, **k):
        for par in original(iterable, *a, **k):
            vistos[0] += 1
            yield par
    monkeypatch.setattr(mod, "enumerate", contado, raising=False)
    secs = mod.bloques_revision(texto)
    assert len(secs) == 29 and secs[0]["a"] == 0
    assert vistos[0] < len(texto) // 10, vistos[0]


def test_split_fila_md_trocea_sin_recorrer_cada_caracter():
    """H-36: `split_fila_md` añadía cada carácter a una lista (3.112 llamadas, 2,3 s en el ledger de
    507 KB); ahora trocea por `` ` `` y por `|`. Se cuentan las llamadas a funciones nativas."""
    mod = _la_mod("ledger_archive_h36_split")
    fila = "| 1 | Important | " + "una celda larga con `regex|alternancia` y texto " * 40 + " | T-07 | corregido | `a|b` |"
    llamadas = [0]
    def perfil(frame, evento, arg):
        if evento == "c_call":
            llamadas[0] += 1
    sys.setprofile(perfil)
    try:
        celdas = mod.LL.split_fila_md(fila)
    finally:
        sys.setprofile(None)
    assert celdas == _split_fila_md_referencia(fila) and len(celdas) == 6
    assert llamadas[0] < len(fila) // 4, (llamadas[0], len(fila))   # antes: una llamada por carácter


def test_mismas_secciones_y_bloques_en_todos_los_ledgers_del_repo():
    """La versión rápida devuelve exactamente lo mismo que la anterior en los ledgers reales."""
    mod = _la_mod("ledger_archive_h36_repo")
    vistos = 0
    for carpeta, texto in _ledgers_del_repo():
        for ln in texto.splitlines():
            if ln.strip().startswith("|"):
                assert mod.LL.split_fila_md(ln) == _split_fila_md_referencia(ln), (carpeta, ln[:80])
        secs = mod.bloques_revision(texto)
        # T-40: `inicio`/`fin` ya son desplazamientos del texto ORIGINAL; `a`/`b`, sus alias. Cada
        # bloque empieza en SU cabecera real y acaba en un inicio de línea (o en el EOF).
        for s in secs:
            assert (s["a"], s["b"]) == (s["inicio"], s["fin"]), carpeta
            assert texto[s["a"]:].startswith(s["cabecera"]), (carpeta, s["cabecera"][:60])
            assert s["b"] == len(texto) or texto[s["b"] - 1] == "\n", (carpeta, s["cabecera"][:60])
        vistos += 1
    assert vistos >= 10


# ------------------------------------------------- T-44: `--fases-cerradas` (fase con todo cerrado) ----

FC_CABECERA = """---
tasks: demo
estado: en-progreso
verificacion: obligatoria
creado: 2026-01-01
---
# Checklist — demo

> **⚠️ Ledger canónico de progreso.** Fuente única de verdad.

## Resumen de progreso

| Fase | Completadas | Total | Progreso |
|---|---|---|---|
| Fase 1 — Uno | {f1} | 2 | x% |
| Fase 2 — Dos | 0 | 1 | 0% |

## Fase 1 — Uno

### T-01 — Tarea uno

- **Estado**: {e01}
- **Verificación**: `pytest -q` → verde
{c01}
**Criterios de aceptación**
- [{x01}] c1

### T-02 — Tarea dos

- **Estado**: completado
- **Verificación**: `pytest -q` → verde
- **Cerrada**: 2026-01-03

**Criterios de aceptación**
- [x] c1

## Fase 2 — Dos

### T-03 — Tarea tres

- **Estado**: en-progreso
- **Verificación**: `pytest -q` → verde

**Criterios de aceptación**
- [ ] c1
"""

FC_RA = ("## Revisión de dos lentes — intento 1: Fase 1 (T-01, T-02) — 1 Important\n\n" + TABLA +
         "| 1 | Important | gap a | T-01 | corregido en abc123 | test verde |\n\n")
FC_RB = ("## Revisión de dos lentes — intento 2: Fase 1 (T-01) — verificación del fix1\n\n"
         "**Veredicto del plugin**: limpio\n\n")
FC_RC = ("## Revisión de dos lentes — intento 1: Fase 2 (T-03) — 1 Important\n\n" + TABLA +
         "| 1 | Important | gap c | T-03 | pendiente | — |\n")


def ledger_fc(t01_abierta=False, cerrada_t01=True, extra=""):
    e01, x01 = ("en-progreso", " ") if t01_abierta else ("completado", "x")
    c01 = "- **Cerrada**: 2026-01-02\n" if cerrada_t01 and not t01_abierta else ""
    f1 = 1 if t01_abierta else 2
    base = FC_CABECERA.format(e01=e01, x01=x01, c01=c01, f1=f1)
    return base + "\n" + FC_RA + FC_RB + extra + FC_RC


def _mod_ruta(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _jira_flow():
    raiz = os.path.dirname(os.path.dirname(HERE))
    return _mod_ruta("jira_flow_fase_cerrada",
                     os.path.join(raiz, "skills", "jira-sync", "scripts", "jira-flow.py"))


def _cli(script, *args):
    r = subprocess.run([sys.executable, os.path.join(HERE, script), *args],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout, r.stderr


def test_fase_cerrada_archiva_sus_revisiones_literales_con_sha_y_veredicto_final():
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = _carpeta(tmp, ledger_fc())
        d = run_json(carpeta, "--fases-cerradas", "--apply")
        assert d["aplicado"] is True
        nuevo = leer(os.path.join(carpeta, "tasks.md")).decode("utf-8")
        vivo, historial = nuevo.split("## Historial archivado")
        assert FC_RA.splitlines()[0] not in vivo and FC_RB.splitlines()[0] not in vivo
        assert FC_RC in vivo                                     # la fase abierta no se toca
        hist = leer(os.path.join(carpeta, "execution-history.md")).decode("utf-8")
        sha_a = hashlib.sha256(FC_RA.encode("utf-8")).hexdigest()
        sha_b = hashlib.sha256(FC_RB.encode("utf-8")).hexdigest()
        assert FC_RA in hist and FC_RB in hist
        assert f"SHA-256 del bloque: `{sha_a}`." in hist and f"SHA-256 del bloque: `{sha_b}`." in hist
        lineas = [ln for ln in historial.splitlines() if ln.startswith("- ")]
        assert lineas == [
            f"- {FECHA} · «{FC_RA.splitlines()[0][3:]}» → [execution-history.md](execution-history.md) · "
            f"SHA-256 `{sha_a}` · veredicto final: T-02 aprobado (intento 1)",
            f"- {FECHA} · «{FC_RB.splitlines()[0][3:]}» → [execution-history.md](execution-history.md) · "
            f"SHA-256 `{sha_b}` · veredicto final: T-01 aprobado (intento 2)",
        ], lineas
        assert [f["fase"][:6] for f in d["fases_cerradas"]["archivadas"]] == ["Fase 1"]
        assert d["fases_cerradas"]["veredictos"] == {"T-01": "aprobado (intento 2)",
                                                     "T-02": "aprobado (intento 1)"}


def test_fase_cerrada_ninguna_herramienta_rebaja_ni_avisa():
    mod = _lint_mod()
    jf = _jira_flow()
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = _carpeta(tmp, ledger_fc())
        path = os.path.join(carpeta, "tasks.md")
        antes = leer(path).decode("utf-8")
        err_a, avisos_a = mod.lint(path)
        rs_antes = _cli("roadmap-sync.py", carpeta, "--check", "--json")
        run_json(carpeta, "--fases-cerradas", "--apply")
        despues = leer(path).decode("utf-8")
        assert despues != antes
        # ledger-lint: ni más incoherencias ni avisos nuevos
        err_d, avisos_d = mod.lint(path)
        assert err_d == err_a == [] and set(avisos_d) <= set(avisos_a), (avisos_a, avisos_d)
        # parser: el veredicto archivado se lee (con el histórico de la carpeta, T-44-fix1)
        assert mod.veredictos_archivados(despues, mod.leer_historial(path)) == {
            "T-01": {"veredicto": "aprobado", "intento": 2},
            "T-02": {"veredicto": "aprobado", "intento": 1}}
        # jira-flow `aprobado`: misma evidencia (intento) antes y después, sin rechazo
        for t, n in (("T-01", 2), ("T-02", 1)):
            info_a, razon_a = jf.evidencia_aprobado(antes, [t], True, jf.leer_historial(path))
            info_d, razon_d = jf.evidencia_aprobado(despues, [t], True, jf.leer_historial(path))
            assert razon_a is None and razon_d is None, (razon_a, razon_d)
            assert info_a["intento"] == info_d["intento"] == n and info_d["gaps"] == 0
        jf._cargar_ledger_lint = lambda: None           # respaldo local (skill sin el kit)
        assert jf.evidencia_aprobado(despues, ["T-01", "T-02"], True,
                                     jf.leer_historial(path))[0]["intento"] == 2
        # task-brief: sin gaps pendientes para la tarea cerrada
        tb = _mod_ruta("task_brief_fase_cerrada", os.path.join(HERE, "task-brief.py"))
        assert tb._gaps_pendientes_de_tarea(despues, "T-01") is None
        # reconcile: no cambia ningún estado
        code, out, err = _cli("ledger-write.py", "reconcile", path, "--tasks", "T-01,T-02,T-03",
                              "--dry-run", "--json")
        assert code == 0, (out, err)
        assert json.loads(out)["changed"] is False, out
        # una revisión nueva de la tarea sigue la numeración archivada (intento 3, no 1)
        code, out, _ = _cli("ledger-write.py", "review", path, "--tasks", "T-01", "--attempt", "1",
                            "--summary", "Fase 1", "--dry-run", "--json")
        assert code == 1 and "review_sequence" in out, out
        code, out, _ = _cli("ledger-write.py", "review", path, "--tasks", "T-01", "--attempt", "3",
                            "--summary", "Fase 1", "--dry-run", "--json")
        assert code == 0, out
        # roadmap-sync: mismo diagnóstico
        rs_despues = _cli("roadmap-sync.py", carpeta, "--check", "--json")
        assert rs_despues[:2] == rs_antes[:2], (rs_antes, rs_despues)


def test_fase_cerrada_fase_con_tarea_abierta_no_se_toca():
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = _carpeta(tmp, ledger_fc(t01_abierta=True))
        antes = leer(os.path.join(carpeta, "tasks.md"))
        d = run_json(carpeta, "--fases-cerradas", "--apply")
        assert d["secciones"] == [] and d["aplicado"] is False
        assert leer(os.path.join(carpeta, "tasks.md")) == antes
        motivos = {f["fase"][:6]: f["motivo"] for f in d["fases_cerradas"]["omitidas"]}
        assert "T-01" in motivos["Fase 1"] and "T-03" in motivos["Fase 2"], motivos


def test_fase_cerrada_tarea_sin_campo_cerrada_no_se_toca():
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = _carpeta(tmp, ledger_fc(cerrada_t01=False))
        d = run_json(carpeta, "--fases-cerradas")
        assert d["secciones"] == []
        motivos = {f["fase"][:6]: f["motivo"] for f in d["fases_cerradas"]["omitidas"]}
        assert "Cerrada" in motivos["Fase 1"], motivos


def test_fase_cerrada_seccion_que_cita_una_tarea_abierta_se_queda_con_su_historia():
    cruzada = ("## Revisión de dos lentes — intento 3: Fase 1 y Fase 2 (T-01, T-03) — cruce\n\n"
               "**Veredicto del plugin**: limpio\n\n")
    with tempfile.TemporaryDirectory() as tmp:
        normal = run_json(_carpeta(os.path.join(tmp, "n"), ledger_fc(extra=cruzada)), "--apply")
        carpeta = _carpeta(tmp, ledger_fc(extra=cruzada))
        d = run_json(carpeta, "--fases-cerradas", "--apply")
        nuevo = leer(os.path.join(carpeta, "tasks.md")).decode("utf-8")
        # T-01 sigue citada en vivo: el modo de fases no archiva nada más que el normal (que solo
        # quita la sección de T-01 superada por la cruzada); la de T-01 y T-02 se queda.
        assert cruzada in nuevo and FC_RA in nuevo
        assert d["secciones"] == normal["secciones"]
        assert d["fases_cerradas"]["veredictos"] == {} and "veredicto final" not in nuevo


def test_fase_cerrada_gap_pendiente_en_fase_cerrada_no_se_archiva():
    pendiente = ("## Revisión de dos lentes — intento 3: Fase 1 (T-02) — un Minor\n\n" + TABLA +
                 "| 1 | Minor | gap m | T-02 | pendiente | — |\n\n")
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = _carpeta(tmp, ledger_fc(extra=pendiente))
        antes = leer(os.path.join(carpeta, "tasks.md"))
        d = run_json(carpeta, "--fases-cerradas", "--apply")
        assert d["secciones"] == [] and leer(os.path.join(carpeta, "tasks.md")) == antes
        motivos = {f["fase"][:6]: f["motivo"] for f in d["fases_cerradas"]["omitidas"]}
        assert "pendiente" in motivos["Fase 1"], motivos


@pytest.mark.parametrize(("tarea", "veredicto", "archivable"), [
    pytest.param("T-01", "limpio", True, id="registro-limpio-de-la-misma-tarea"),
    pytest.param("T-01", "gaps", False, id="registro-con-gaps-de-la-misma-tarea"),
    pytest.param("T-02", "limpio", False, id="registro-limpio-de-otra-tarea"),
    pytest.param(None, "limpio", False, id="cierre-manual-con-veredicto"),
    pytest.param(None, None, False, id="cierre-manual-sin-veredicto"),
])
def test_fase_cerrada_respeta_el_alcance_del_registro_que_supera_la_tabla_manual(
        tmp_path, tarea, veredicto, archivable):
    if tarea is not None:
        posterior = ronda_con_registro(_lint_mod(), 2, tarea, veredicto)
    else:
        posterior = FC_RB if veredicto else FC_RB.replace("**Veredicto del plugin**: limpio", "Sin gaps.")
    anterior = FC_RA.replace("corregido en abc123", "pendiente: fix1")
    carpeta = _carpeta(tmp_path, ledger_fc().replace(FC_RA + FC_RB, anterior + posterior))

    informe = run_json(carpeta, "--fases-cerradas")

    assert bool(informe["secciones"]) is archivable, informe["fases_cerradas"]


def test_fase_cerrada_dry_run_no_escribe_y_segunda_ejecucion_no_hace_nada():
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = _carpeta(tmp, ledger_fc(), newline="\r\n")
        path = os.path.join(carpeta, "tasks.md")
        antes = leer(path)
        seco = run_json(carpeta, "--fases-cerradas")
        assert seco["aplicado"] is False and len(seco["secciones"]) == 2
        assert leer(path) == antes and not os.path.exists(os.path.join(carpeta, "execution-history.md"))
        run_json(carpeta, "--fases-cerradas", "--apply")
        t1 = leer(path)
        h1 = leer(os.path.join(carpeta, "execution-history.md"))
        assert b"\r\n" in t1 and t1.count(b"\n") == t1.count(b"\r\n")   # CRLF conservado
        assert seco["bytes_despues"] == len(t1)
        d = run_json(carpeta, "--fases-cerradas", "--apply")
        assert d["secciones"] == [] and d["aplicado"] is False
        assert leer(path) == t1 and leer(os.path.join(carpeta, "execution-history.md")) == h1
        # el modo normal posterior tampoco toca nada ni pierde los veredictos
        assert run_json(carpeta, "--apply")["aplicado"] is False and leer(path) == t1


def test_fase_cerrada_sin_la_opcion_el_modo_normal_no_archiva_las_finales():
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = _carpeta(tmp, ledger_fc())
        d = run_json(carpeta)
        assert d["secciones"] == [] and "fases_cerradas" not in d



# ------------------------------------- T-44-fix1: veredicto de la última revisión y punteros ----

FC_GAPS_T02 = ("## Revisión de dos lentes — intento 3: Fase 1 (T-02) — verificación del fix2\n\n"
               "**Veredicto del plugin**: gaps (T-02)\n\n")


def test_fase_cerrada_ultima_revision_con_gaps_no_se_archiva_y_el_lint_sigue_avisando():
    """Caso T-23: última revisión con `Veredicto del plugin: gaps (T-02)` y la tarea `completado`
    con `Cerrada` a mano. La fase no se considera cerrada, el motivo sale en el informe y el aviso
    del lint sigue vivo (antes se archivaba como «aprobado» y el aviso desaparecía)."""
    mod = _lint_mod()
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = _carpeta(tmp, ledger_fc(extra=FC_GAPS_T02))
        path = os.path.join(carpeta, "tasks.md")
        antes = leer(path)
        aviso = "T-02: completado con gap Critical/Important pendiente en su última revisión"
        assert aviso in mod.lint(path)[1]
        d = run_json(carpeta, "--fases-cerradas", "--apply")
        assert d["secciones"] == [] and d["aplicado"] is False and leer(path) == antes
        assert d["fases_cerradas"]["veredictos"] == {}
        motivos = {f["fase"][:6]: f["motivo"] for f in d["fases_cerradas"]["omitidas"]}
        assert "gaps" in motivos["Fase 1"] and "T-02" in motivos["Fase 1"], motivos
        assert aviso in mod.lint(path)[1]


def test_fase_cerrada_veredicto_del_puntero_sale_de_la_seccion_no_del_estado():
    """El puntero dice lo que dijo la última revisión (`limpio`/sin filas bloqueantes → aprobado),
    no lo que dice el campo Estado: una tarea `cancelado` con revisión limpia no cambia el texto."""
    with tempfile.TemporaryDirectory() as tmp:
        texto = ledger_fc().replace("- **Estado**: completado\n- **Verificación**: `pytest -q` → verde\n"
                                    "- **Cerrada**: 2026-01-03", "- **Estado**: cancelado\n"
                                    "- **Verificación**: `pytest -q` → verde\n- **Cerrada**: 2026-01-03")
        assert texto != ledger_fc()
        carpeta = _carpeta(tmp, texto)
        d = run_json(carpeta, "--fases-cerradas")
        assert d["fases_cerradas"]["veredictos"] == {"T-01": "aprobado (intento 2)",
                                                     "T-02": "aprobado (intento 1)"}


def _ledger_con_puntero(tmp, sha, historial, linea=None):
    sin_revisiones = FC_CABECERA.format(e01="en-progreso", x01=" ", c01="", f1=1)
    carpeta = _carpeta(tmp, sin_revisiones + "\n## Historial archivado\n\n" + (
        linea or f"- 2026-01-05 · «Revisión de dos lentes — intento 7: Fase 9 (T-02)» → "
                  f"[execution-history.md](execution-history.md) · SHA-256 `{sha}` · "
                  f"veredicto final: T-02 aprobado (intento 7)") + "\n")
    if historial is not None:
        with open(os.path.join(carpeta, "execution-history.md"), "w", encoding="utf-8") as fh:
            fh.write(historial)
    return carpeta, os.path.join(carpeta, "tasks.md")


def test_fase_cerrada_puntero_inventado_no_cuenta_como_veredicto():
    mod = _lint_mod()
    jf = _jira_flow()
    # plugin-audit-2 T-26: task-brief ya no lleva copia del parser; usa el de ledger-lint.py (mismo kit).
    tb = _mod_ruta("task_brief_fix1", os.path.join(HERE, "task-brief.py"))._ledger_lint_mod()
    real = "a" * 64
    hist = (f"# Historial de ejecución — demo\n\n## Archivado 2026-01-05 — x (bytes sin cambios)\n\n"
            f"SHA-256 del bloque: `{real}`.\n\nbloque\n")
    esperado = {"T-02": {"veredicto": "aprobado", "intento": 7}}
    with tempfile.TemporaryDirectory() as tmp:
        # SHA presente en el histórico de la carpeta y formato exacto → cuenta (las tres copias)
        _, path = _ledger_con_puntero(os.path.join(tmp, "ok"), real, hist)
        texto = leer(path).decode("utf-8")
        for m in (mod, jf, tb):
            assert m.veredictos_archivados(texto, m.leer_historial(path)) == esperado, m
        assert jf.evidencia_aprobado(texto, ["T-02"], True, jf.leer_historial(path))[0]["intento"] == 7
        # SHA inventado (no está en el histórico) → no cuenta
        _, path = _ledger_con_puntero(os.path.join(tmp, "inv"), "b" * 64, hist)
        texto = leer(path).decode("utf-8")
        for m in (mod, jf, tb):
            assert m.veredictos_archivados(texto, m.leer_historial(path)) == {}, m
        info, razon = jf.evidencia_aprobado(texto, ["T-02"], True, jf.leer_historial(path))
        assert info is None and "sin evidencia" in razon, razon
        # La numeración sí lo respeta: no aprueba nada y no vuelve a un intento ya citado.
        for intento, salida in (("1", 1), ("8", 0)):
            code, out, _ = _cli("ledger-write.py", "review", path, "--tasks", "T-02", "--attempt", intento,
                                "--summary", "Fase 1", "--dry-run", "--json")
            assert code == salida and ("review_sequence" in out) == bool(salida), out
        # sin acceso al histórico → no cuenta
        _, path = _ledger_con_puntero(os.path.join(tmp, "sin"), real, None)
        texto = leer(path).decode("utf-8")
        assert mod.leer_historial(path) is None
        assert mod.veredictos_archivados(texto, None) == {}
        # formato distinto del que escribe el archivo (sin enlace) → no cuenta
        _, path = _ledger_con_puntero(os.path.join(tmp, "fmt"), real, hist,
                                      linea=f"- nota libre `{real}` · veredicto final: T-02 aprobado (intento 7)")
        texto = leer(path).decode("utf-8")
        assert mod.veredictos_archivados(texto, mod.leer_historial(path)) == {}


@pytest.mark.parametrize("correccion, cabecera", [
    ("corregido en fix1 (abc123)", "1 Important"),     # fix sin revisión posterior
    ("corregido", "dos Important"),                    # la cabecera declara más gaps que filas
])
def test_fase_cerrada_tarea_indeterminada_no_se_archiva_como_aprobada(correccion, cabecera):
    """T-14 fix1 (fila 2): el veredicto final sale del lector único `decision_revision`. Una tarea
    `indeterminada` (traza incompleta) no se archiva como aprobada: la fase no se archiva, el
    motivo lo dice y ninguna herramienta pasa a aprobarla tras la ejecución."""
    mod = _lint_mod()
    jf = _jira_flow()
    ra = (f"## Revisión de dos lentes — intento 1: Fase 1 (T-01, T-02) — {cabecera}\n\n" + TABLA +
          f"| 1 | Important | gap a | T-01 | {correccion} | test verde |\n\n")
    texto = FC_CABECERA.format(e01="completado", x01="x", c01="- **Cerrada**: 2026-01-02\n", f1=2)
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = _carpeta(tmp, texto + "\n" + ra + FC_RC)
        path = os.path.join(carpeta, "tasks.md")
        antes = leer(path)
        decision = mod.decision_revision(mod.secciones_revision(antes.decode("utf-8")), "T-01")
        assert decision["resultado"] == "indeterminada"
        d = run_json(carpeta, "--fases-cerradas", "--apply")
        assert d["fases_cerradas"]["veredictos"] == {} and leer(path) == antes, d
        motivos = {f["fase"][:6]: f["motivo"] for f in d["fases_cerradas"]["omitidas"]}
        assert "indeterminada" in motivos["Fase 1"] and "T-01" in motivos["Fase 1"], motivos
        assert "veredicto final" not in leer(path).decode("utf-8")
        info, _ = jf.evidencia_aprobado(leer(path).decode("utf-8"), ["T-01"], True, jf.leer_historial(path))
        assert info is None


def _bloque_evidencia(cabecera, resultado):
    return (f"{cabecera}\n\n- Resultado: {resultado} → síntesis.  \n\n"
            f"```text\n  línea de salida: {resultado}\n**Evidencia interna**\n```\n")


def _carpeta_con_evidencia(tmp_path, evidencia, segunda="", revisiones="",
                          despues="---\n\n**Subtareas**\n- [x] Conservar el paso.\n\n"):
    texto = FC_CABECERA.format(e01="completado", x01="x", c01="- **Cerrada**: 2026-01-02\n", f1=2)
    texto = texto.replace("### T-02", evidencia + despues + "### T-02", 1)
    texto = texto.replace("## Fase 2", segunda + "## Fase 2", 1)
    _carpeta(tmp_path, texto + revisiones)
    return tmp_path / "docs" / "roadmap" / SLUG_DIR


@pytest.mark.parametrize("cabecera", [
    "**Evidencia**",
    "**Evidencia fix1 (2026-01-02, pasada RED)**",
    "**Evidencia (2026-01-02, GREEN abc1234)**:",
], ids=["simple", "con-calificador", "con-dos-puntos"])
def test_archiva_evidencia_completa_con_su_sha(cabecera, tmp_path):
    bloque = _bloque_evidencia(cabecera, "cierre de la tarea")
    carpeta = _carpeta_con_evidencia(tmp_path, bloque)
    run_json(carpeta, "--fases-cerradas", "--apply")

    original = bloque.encode("utf-8")
    nuevo = (carpeta / "tasks.md").read_bytes()
    assert "línea de salida: cierre de la tarea".encode("utf-8") not in nuevo, "La evidencia sigue en la tarea"
    historico = (carpeta / "execution-history.md").read_bytes()
    sha = hashlib.sha256(original).hexdigest()
    assert f"SHA-256 del bloque: `{sha}`.\n\n".encode() + original in historico


def test_cada_tarea_con_evidencia_archivada_conserva_su_puntero(tmp_path):
    primer = _bloque_evidencia("**Evidencia**", "salida de la primera tarea")
    adicional = _bloque_evidencia("**Evidencia adicional**", "otra salida de la primera tarea")
    segundo = _bloque_evidencia("**Evidencia**", "salida de la segunda tarea")
    carpeta = _carpeta_con_evidencia(tmp_path, primer + adicional, segunda=segundo)
    run_json(carpeta, "--fases-cerradas", "--apply")

    texto = (carpeta / "tasks.md").read_text(encoding="utf-8")
    enlace = "[execution-history.md](execution-history.md)"
    for tarea, bloques in (("T-01", (primer, adicional)), ("T-02", (segundo,))):
        assert all(bloque not in texto for bloque in bloques), f"La evidencia sigue en {tarea}"
        cuerpo = re.split(r"^#{2,3} ", texto.split(f"### {tarea} ", 1)[1], maxsplit=1, flags=re.M)[0]
        resumen = texto.partition("## Historial archivado")[2]
        punteros = cuerpo.count(enlace) + sum(enlace in linea and tarea in linea for linea in resumen.splitlines())
        assert punteros == 1, (tarea, punteros)
    historico = (carpeta / "execution-history.md").read_text(encoding="utf-8")
    assert all(bloque in historico for bloque in (primer, adicional, segundo))


def test_archivar_evidencia_requiere_la_opcion_de_fases_cerradas(tmp_path):
    bloque = _bloque_evidencia("**Evidencia**", "cierre")
    carpeta = _carpeta_con_evidencia(tmp_path, bloque)
    tasks = carpeta / "tasks.md"
    antes = tasks.read_bytes(), tasks.stat().st_mtime_ns

    assert run_json(carpeta, "--apply")["aplicado"] is False
    assert (tasks.read_bytes(), tasks.stat().st_mtime_ns) == antes
    assert not (carpeta / "execution-history.md").exists()
    assert run_json(carpeta, "--fases-cerradas", "--apply")["aplicado"] is True
    assert bloque.encode("utf-8") not in tasks.read_bytes()


def test_archivar_evidencia_respeta_tareas_fases_y_secciones_protegidas(tmp_path):
    elegible = _bloque_evidencia("**Evidencia**", "tarea de fase cerrada")
    abierta = _bloque_evidencia("**Evidencia**", "tarea abierta")
    completada = _bloque_evidencia("**Evidencia**", "tarea completada de fase abierta")
    carpeta = _carpeta_con_evidencia(tmp_path, elegible)
    tasks = carpeta / "tasks.md"
    antes = tasks.read_text(encoding="utf-8").replace("| Fase 2 — Dos | 0 | 1 | 0% |",
                                                      "| Fase 2 — Dos | 1 | 2 | 50% |")
    antes = antes.replace("- [x] c1\n\n" + elegible,
                          "- [x] **Evidencia del criterio** de la tarea.\n\n" + elegible, 1)
    fase_abierta = (abierta + "\n### T-04 — Terminada dentro de la fase abierta\n\n"
                   "- **Estado**: completado\n- **Cerrada**: 2026-01-03\n"
                   "- **Verificación**: `pytest -q` → verde\n\n"
                   "**Criterios de aceptación**\n- [x] c1\n\n" + completada)
    tasks.write_bytes((antes + "\n" + fase_abierta).encode("utf-8"))
    campos = antes.split("### T-01 — Tarea uno\n\n", 1)[1].split(elegible, 1)[0].encode("utf-8")
    subtareas = b"**Subtareas**\n- [x] Conservar el paso.\n"

    run_json(carpeta, "--fases-cerradas", "--apply")
    nuevo = tasks.read_bytes()
    assert campos in nuevo and subtareas in nuevo
    assert fase_abierta.encode("utf-8") in nuevo
    assert elegible.encode("utf-8") not in nuevo, "La evidencia elegible sigue en el ledger"
    historico = (carpeta / "execution-history.md").read_bytes()
    for protegido in (campos, subtareas, abierta.encode("utf-8"), completada.encode("utf-8")):
        assert protegido not in historico


def test_archivar_evidencia_conserva_veredictos_y_alcance(tmp_path):
    lint = _lint_mod()
    scope = _mod_ruta("scope_check_evidencia", os.path.join(HERE, "scope-check.py"))
    bloque = _bloque_evidencia("**Evidencia**", "verificación reproducible")
    carpeta = _carpeta_con_evidencia(tmp_path, bloque, revisiones="\n" + FC_RA + FC_RB + FC_RC)
    tasks = carpeta / "tasks.md"
    antes = tasks.read_text(encoding="utf-8").replace(
        "- **Estado**: completado", "- **Estado**: completado\n- **Archivos**: `src/demo.py`", 1,
    )
    tasks.write_bytes(antes.encode("utf-8"))
    diagnostico = lint.lint(tasks)
    assert diagnostico[0] == []

    def veredictos(texto):
        archivados = lint.veredictos_archivados(texto, lint.leer_historial(tasks))
        revisiones = lint.secciones_revision(texto)
        decisiones = {}
        for tarea in ("T-01", "T-02", "T-03"):
            decision = lint.decision_revision(revisiones, tarea, archivados)
            decisiones[tarea] = decision["resultado"], decision["intento"]
        return decisiones

    decisiones = veredictos(antes)
    assert decisiones == {"T-01": ("limpia", 2), "T-02": ("limpia", 1), "T-03": ("con-hallazgos", 1)}
    alcance = scope.patrones_del_ledger(antes, lint.parse_ledger)
    assert alcance == [("src/demo.py", "T-01")]

    run_json(carpeta, "--fases-cerradas", "--apply")
    despues = tasks.read_text(encoding="utf-8")
    assert lint.lint(tasks) == diagnostico
    assert veredictos(despues) == decisiones
    assert scope.patrones_del_ledger(despues, lint.parse_ledger) == alcance
    assert scope.criterios_alterados(antes, despues, lint.parse_ledger) == []
    assert bloque not in despues, "El veredicto debe conservarse al mover también la evidencia"


def test_repetir_el_archivado_de_evidencia_no_reescribe_ficheros(tmp_path):
    carpeta = _carpeta_con_evidencia(tmp_path, _bloque_evidencia("**Evidencia**", "cierre"))
    opciones = ("--fases-cerradas", "--apply")
    assert run_json(carpeta, *opciones)["aplicado"] is True
    rutas = (carpeta / "tasks.md", carpeta / "execution-history.md")
    antes = [(ruta.read_bytes(), ruta.stat().st_mtime_ns) for ruta in rutas]

    assert run_json(carpeta, *opciones)["aplicado"] is False
    assert [(ruta.read_bytes(), ruta.stat().st_mtime_ns) for ruta in rutas] == antes


@pytest.mark.parametrize("ilegible", ["execution-history.md", "tasks.md"], ids=["historico", "ledger"])
def test_archivar_evidencia_con_una_lectura_incompleta_no_escribe(tmp_path, ilegible):
    carpeta = _carpeta_con_evidencia(tmp_path, _bloque_evidencia("**Evidencia**", "cierre"))
    rutas = (carpeta / "tasks.md", carpeta / "execution-history.md")
    rutas[1].write_bytes(b"# Historial previo\n")
    fallo = carpeta / ilegible
    fallo.write_bytes(fallo.read_bytes() + b"\xff")
    antes = [(ruta.read_bytes(), ruta.stat().st_mtime_ns) for ruta in rutas]

    code, out, err = run(carpeta, "--fases-cerradas", "--apply")
    assert [(ruta.read_bytes(), ruta.stat().st_mtime_ns) for ruta in rutas] == antes
    assert code == 2, (out, err)


def test_una_valla_sin_cerrar_conserva_el_bloque_entero_y_avisa(tmp_path):
    incompleta = "**Evidencia posterior**\n\n```text\nsalida truncada\n\n"
    carpeta = _carpeta_con_evidencia(tmp_path, incompleta)
    tasks = carpeta / "tasks.md"
    historico = carpeta / "execution-history.md"
    historico.write_bytes(b"# Historial previo\n")
    antes = tasks.read_bytes(), historico.read_bytes()

    informe = run_json(carpeta, "--fases-cerradas", "--apply")
    assert (tasks.read_bytes(), historico.read_bytes()) == antes
    assert informe["evidencias"] == [] and informe["aplicado"] is False
    omitida, = informe.get("evidencias_omitidas", [])
    assert omitida["tarea"] == "T-01" and "valla sin cerrar" in omitida["motivo"]


def test_una_valla_sin_cerrar_no_impide_archivar_un_bloque_previo_delimitado(tmp_path):
    anterior = _bloque_evidencia("**Evidencia**", "salida anterior válida")
    incompleta = "**Evidencia posterior**\n\n```text\nsalida truncada\n\n"
    carpeta = _carpeta_con_evidencia(tmp_path, anterior + "\n" + incompleta)
    informe = run_json(carpeta, "--fases-cerradas", "--apply")

    assert len(informe["evidencias"]) == len(informe.get("evidencias_omitidas", [])) == 1
    assert anterior.encode() in (carpeta / "execution-history.md").read_bytes()
    assert incompleta.encode() in (carpeta / "tasks.md").read_bytes()


@pytest.mark.parametrize(("contenido", "motivo"), [
    ("**Subtareas** (fix1)\n- [ ] Ejecutar el paso pendiente.", "Subtareas"),
    ("- **Commits**: abc123", "Commits"),
    ("- **Deuda**: Revisar el ejemplo.", "Deuda"),
    ("- **Responsable**: Equipo de pruebas.", "Responsable"),
    ("- [ ] Revisar el resultado.", "casilla"),
    ("  - [x] Paso completado.", "casilla"),
    ("**Criterios adicionales**", "Criterios"),
    ("**Notas**", "Notas"),
    ("**Notas**: " + "Texto de la nota. " * 41, "Notas"),
], ids=["subtareas-calificadas", "commits", "deuda", "otro-campo", "casilla", "casilla-marcada",
        "criterios", "notas", "notas-largas"])
def test_archivar_evidencia_ambigua_avisa_y_deja_intacto_el_bloque(tmp_path, contenido, motivo):
    evidencia = _bloque_evidencia("**Evidencia**", "salida confirmada")
    carpeta = _carpeta_con_evidencia(tmp_path, evidencia + contenido + "\n\n")
    ledger = carpeta / "tasks.md"
    antes = ledger.read_bytes(), ledger.stat().st_mtime_ns

    for opciones in ((), ("--apply",)):
        informe = run_json(carpeta, "--fases-cerradas", *opciones)
        assert informe["aplicado"] is False and informe["evidencias"] == []
        omitida, = informe.get("evidencias_omitidas", [])
        assert omitida["tarea"] == "T-01" and motivo in omitida["motivo"]
        assert (ledger.read_bytes(), ledger.stat().st_mtime_ns) == antes
        assert not (carpeta / "execution-history.md").exists()


def test_el_aviso_legible_identifica_el_bloque_ambiguo_y_el_motivo(tmp_path):
    carpeta = _carpeta_con_evidencia(tmp_path, "**Evidencia de pruebas**\n- [x] Paso completado.\n\n")
    code, stdout, stderr = run(carpeta, "--fases-cerradas")

    assert code == 0, (stdout, stderr)
    assert all(texto in stdout for texto in ("T-01", "Evidencia de pruebas", "casilla"))


def test_archivar_evidencia_deja_intacta_la_prosa_despues_del_delimitador(tmp_path):
    evidencia = _bloque_evidencia("**Evidencia**", "salida confirmada")
    protegido = "Decisión del equipo: conservar el procedimiento.\n\n- Aplicar el procedimiento acordado."
    carpeta = _carpeta_con_evidencia(tmp_path, evidencia, despues=f"\n---\n\n{protegido}\n\n")
    run_json(carpeta, "--fases-cerradas", "--apply")
    ledger = (carpeta / "tasks.md").read_bytes()
    historico = (carpeta / "execution-history.md").read_bytes()
    assert protegido.encode("utf-8") in ledger and protegido.encode("utf-8") not in historico
    assert evidencia.encode("utf-8") in historico and evidencia.encode("utf-8") not in ledger


@pytest.mark.parametrize("nivel", ["###", "####"], ids=["h3", "h4"])
def test_archivar_evidencia_no_atribuye_otra_seccion_a_la_tarea_anterior(tmp_path, nivel):
    propia = _bloque_evidencia("**Evidencia**", "salida de la tarea")
    ajena = _bloque_evidencia("**Evidencia**", "salida de las notas de fase")
    seccion = f"{nivel} Notas de la fase\n\n{ajena}"
    carpeta = _carpeta_con_evidencia(tmp_path, propia + "\n" + seccion)

    run_json(carpeta, "--fases-cerradas", "--apply")
    ledger = (carpeta / "tasks.md").read_bytes()
    historico = (carpeta / "execution-history.md").read_bytes()
    assert seccion.encode("utf-8") in ledger and ajena.encode("utf-8") not in historico
    assert propia.encode("utf-8") in historico and propia.encode("utf-8") not in ledger


def test_verificar_rechaza_un_plan_que_pierde_contenido_ajeno_a_la_evidencia(tmp_path):
    archivo = _mod_ruta("ledger_archive_verificacion", SCRIPT)
    evidencia = _bloque_evidencia("**Evidencia**", "salida confirmada")
    carpeta = _carpeta_con_evidencia(tmp_path, evidencia)
    plan = archivo.planificar(carpeta, 400, FECHA, fases=True)
    assert plan["evidencias"] and archivo.verificar(plan) is None

    paso = "- [x] Conservar el paso.\n"
    adulterado = dict(plan, final=plan["final"].replace(paso, "", 1),
                      despues=plan["despues"].replace(paso.encode("utf-8"), b"", 1))
    assert archivo.verificar(adulterado), "El plan perdió una subtarea del ledger"


@pytest.mark.parametrize("cabecera", [
    "**Evidencia**",
    "**Evidencia GREEN** · 2026-12-09",
    "**Evidencia** (GREEN · 2026-12-10)",
    "**Evidencia fix2 (2026-12-09, pasada RED)**",
    "**Evidencia fix2 (2026-12-09, pasada RED)**:",
], ids=["simple", "fecha-detras", "parentesis-detras", "calificador", "calificador-con-dos-puntos"])
@pytest.mark.parametrize("cuerpo", [
    "- Resultado reproducible.\n- Comprobación adicional.\n",
    "Resultado reproducible.\nComprobación adicional.\n",
    "```text\nResultado reproducible.\nComprobación adicional.\n```\n",
], ids=["lista", "prosa", "valla"])
def test_archiva_el_cuerpo_completo_despues_de_una_cabecera_de_evidencia(tmp_path, cabecera, cuerpo):
    archivo = _mod_ruta("ledger_archive_cabeceras", SCRIPT)
    bloque = f"{cabecera}\n\n{cuerpo}"
    carpeta = _carpeta_con_evidencia(tmp_path, bloque + "\n")
    plan = archivo.planificar(carpeta, 400, FECHA, fases=True)

    assert [entrada["bloque"] for entrada in plan["evidencias"]] == [bloque]
    assert bloque in plan["historial"]
    assert cuerpo not in plan["final"]
    assert archivo.PUNTERO_EVIDENCIA in plan["final"]
    assert archivo.verificar(plan) is None


@pytest.mark.parametrize("cabecera", ["**Evidencia** (GREEN · 2026-12-10)", "**Evidencia**: GREEN 2026-12-10"])
@pytest.mark.parametrize("salto", ["\n", "\r\n"], ids=["lf", "crlf"])
def test_archiva_la_lista_pegada_a_una_cabecera_con_texto(tmp_path, cabecera, salto):
    bloque = f"{cabecera}\n- Resultado reproducible.\n- Comprobación adicional.\n"
    carpeta = _carpeta_con_evidencia(tmp_path, bloque + "\n", despues="")
    tasks = carpeta / "tasks.md"
    tasks.write_bytes(tasks.read_text(encoding="utf-8").replace("\n", salto).encode("utf-8"))
    informe = run_json(carpeta, "--fases-cerradas", "--apply")

    assert informe["evidencias"][0]["sha256"] == hashlib.sha256(bloque.encode()).hexdigest()
    assert bloque.replace("\n", salto).encode() in (carpeta / "execution-history.md").read_bytes()
    assert b"- Resultado reproducible." not in tasks.read_bytes()


@pytest.mark.parametrize("fragmento", ["Decisión del equipo: conservar el procedimiento.", "- Paso pendiente."],
                         ids=["prosa", "lista"])
@pytest.mark.parametrize("delimitador", ["RED: pytest", "TDD n/a: motivo", "---", "# Encabezado", ""],
                         ids=["red", "tdd-na", "regla", "encabezado", "siguiente-tarea"])
def test_archiva_hasta_el_delimitador_tras_una_cabecera_en_una_linea(tmp_path, fragmento, delimitador):
    archivo = _mod_ruta("ledger_archive_bloque_delimitado", SCRIPT)
    bloque = f"**Evidencia**: pytest 5 passed.\n\n{fragmento}\n"
    despues = f"{delimitador}\n\n" if delimitador else ""
    carpeta = _carpeta_con_evidencia(tmp_path, bloque + "\n", despues=despues)
    plan = archivo.planificar(carpeta, 400, FECHA, fases=True)

    assert [entrada["bloque"] for entrada in plan["evidencias"]] == [bloque]
    assert fragmento not in plan["final"]
    assert archivo.PUNTERO_EVIDENCIA + "\n\n" + despues + "### T-02" in plan["final"]
    assert archivo.verificar(plan) is None


@pytest.mark.parametrize("error", ["deja-cuerpo", "incluye-campo", "cruza-delimitador"])
def test_verificar_detecta_una_frontera_erronea_aunque_el_plan_sea_coherente(tmp_path, error):
    archivo = _mod_ruta("ledger_archive_frontera", SCRIPT)
    cabecera = "**Evidencia GREEN** · 2026-12-09\n"
    cuerpo = "\n- Resultado reproducible.\n"
    sobrante = {"deja-cuerpo": "", "incluye-campo": "- **Deuda**: conservar el paso.\n",
                "cruza-delimitador": "RED: pytest\n"}[error]
    carpeta = _carpeta_con_evidencia(tmp_path, cabecera + cuerpo + sobrante + "\n")
    plan = archivo.planificar(carpeta, 400, FECHA, fases=True)
    assert archivo.verificar(plan) is None

    bloque = cabecera if error == "deja-cuerpo" else cabecera + cuerpo + sobrante
    fuente = plan["base_evidencia"]
    inicio = fuente[:fuente.index(cabecera)].count("\n")
    entrada = {"tarea": "T-01", "titulo": "T-01 · Evidencia", "inicio": inicio,
               "bloque": bloque, "sha": hashlib.sha256(bloque.encode()).hexdigest()}
    final = fuente.replace(bloque, archivo.PUNTERO_EVIDENCIA + "\n", 1)
    plan.update(evidencias=[entrada], entradas=[entrada], final=final, despues=final.encode(),
                historial=archivo.componer_historico(None, "demo", [entrada], FECHA)[0])
    assert archivo.verificar(plan) is not None, error


def test_archiva_hasta_el_fin_del_ledger_sin_inventar_un_salto_de_linea(tmp_path):
    archivo = _mod_ruta("ledger_archive_fin_de_ledger", SCRIPT)
    texto = FC_CABECERA.format(e01="completado", x01="x", c01="- **Cerrada**: 2026-01-02\n", f1=2)
    bloque = "**Evidencia**: primera comprobación.\n\n- Última comprobación."
    carpeta = _carpeta(tmp_path, texto.partition("## Fase 2")[0] + bloque)
    plan = archivo.planificar(carpeta, 400, FECHA, fases=True)

    assert [entrada["bloque"] for entrada in plan["evidencias"]] == [bloque]
    assert plan["final"].endswith(archivo.PUNTERO_EVIDENCIA)
    assert archivo.verificar(plan) is None


# ------------------------------------------------ revisión sin veredicto ya superada ----

PENDIENTE = "Pendiente de revisión; sin veredicto."


def _ledger_con_revision_abierta(alcance, *posteriores):
    """Fase 1 cerrada (T-01 y T-02) con una revisión registrada, con un hallazgo pendiente, que
    nadie llegó a cerrar, y sus posteriores. Devuelve (ledger, sección abierta)."""
    ronda = ronda_con_registro(_lint_mod(), 1, alcance[0], "gaps", alcance=alcance)
    abierta = re.sub(r"\*\*Veredicto del plugin\*\*: [^\n]*", PENDIENTE, ronda, count=1)
    assert PENDIENTE in abierta
    base = FC_CABECERA.format(e01="completado", x01="x", c01="- **Cerrada**: 2026-01-02\n", f1=2)
    return base + "\n" + abierta + "".join(posteriores) + FC_RC, abierta


def _limpia(intento, tarea):
    return ronda_con_registro(_lint_mod(), intento, tarea, "limpio")


@pytest.mark.parametrize("alcance, tareas, veredictos", [
    pytest.param(["T-01"], ["T-01"], {"T-01": "aprobado (intento 2)"}, id="una-tarea"),
    pytest.param(["T-01", "T-02"], ["T-01", "T-02"],
                 {"T-01": "aprobado (intento 2)", "T-02": "aprobado (intento 3)"}, id="dos-tareas"),
])
def test_una_revision_abierta_superada_en_todas_sus_tareas_se_archiva_entera(
        tmp_path, alcance, tareas, veredictos):
    cierres = [_limpia(n, t) for n, t in enumerate(tareas, 2)]
    texto, abierta = _ledger_con_revision_abierta(alcance, *cierres)
    carpeta = _carpeta(tmp_path, texto)

    informe = run_json(carpeta, "--fases-cerradas", "--apply")

    vivo = leer(os.path.join(carpeta, "tasks.md")).decode("utf-8")
    historico = leer(os.path.join(carpeta, "execution-history.md")).decode("utf-8")
    assert len(informe["secciones"]) == 1 + len(cierres), informe["fases_cerradas"]
    assert PENDIENTE not in vivo and FC_RC in vivo
    assert all(bloque in historico for bloque in (abierta, *cierres))
    assert informe["fases_cerradas"]["veredictos"] == veredictos
    assert all(f"{t} {v}" in vivo for t, v in veredictos.items())


@pytest.mark.parametrize("alcance, posteriores", [
    pytest.param(["T-01"], [], id="es-la-ultima"),
    pytest.param(["T-01", "T-02"], [(2, "T-01")], id="solo-una-de-sus-tareas-superada"),
])
def test_una_revision_abierta_sin_superar_en_todas_sus_tareas_se_queda(tmp_path, alcance, posteriores):
    texto, abierta = _ledger_con_revision_abierta(alcance, *(_limpia(n, t) for n, t in posteriores))
    carpeta = _carpeta(tmp_path, texto)

    informe = run_json(carpeta, "--fases-cerradas", "--apply")

    assert abierta in leer(os.path.join(carpeta, "tasks.md")).decode("utf-8")
    motivos = " ".join(f["motivo"] for f in informe["fases_cerradas"]["omitidas"] if "Fase 1" in f["fase"])
    assert alcance[-1] in motivos and informe["fases_cerradas"]["veredictos"] == {}


def test_una_revision_abierta_cuya_posterior_no_tiene_veredicto_se_queda_y_el_informe_lo_dice(tmp_path):
    # T-02 no tiene hallazgos en la abierta y su revisión posterior es una sección a mano sin
    # veredicto del plugin: la decisión es limpia, pero nadie cerró la revisión abierta.
    a_mano = "## Revisión de dos lentes — intento 3: Fase 1 (T-02) — sin gaps\n\nSin gaps.\n\n"
    texto, abierta = _ledger_con_revision_abierta(["T-01", "T-02"], _limpia(2, "T-01"), a_mano)
    carpeta = _carpeta(tmp_path, texto)

    informe = run_json(carpeta, "--fases-cerradas", "--apply")

    assert abierta in leer(os.path.join(carpeta, "tasks.md")).decode("utf-8")
    motivos = [f["motivo"] for f in informe["fases_cerradas"]["omitidas"] if "Fase 1" in f["fase"]]
    assert [m for m in motivos if "intento 1" in m and "sin veredicto" in m and "T-02" in m], motivos
