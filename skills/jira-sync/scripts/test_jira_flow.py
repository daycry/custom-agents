#!/usr/bin/env python3
"""Tests de `jira-flow.py` (roles-and-jira-flow T-02). Sin red, sin modelo: ledger fixture en
tmp_path; el script solo LEE el ledger y rellena plantillas fijas — nunca llama al conector.

Ejecutar: python3 -m pytest -q skills/jira-sync/scripts/test_jira_flow.py
"""
import codecs
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "jira-flow.py")


def _mod():
    spec = importlib.util.spec_from_file_location("jira_flow", SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


jf = _mod()

LEDGER = """---
tasks: demo
descripcion: Iniciativa de prueba para jira-flow.
estado: en-progreso
creado: 2026-09-03
actualizado: 2026-09-03
via: rapida
verificacion: obligatoria
generacion:
  fuente: estimado
---

# Checklist de Tareas — demo (vía rápida)

## Resumen de progreso

| Fase | Completadas | Total | Progreso |
|------|------------|-------|----------|
| Fase única | 2 | 2 | 100% |

## Fase única

### T-01 — Endpoint de health-check

- **Descripción**: Añade `GET /health` que devuelve 200 con el estado de la base de datos. Cubre el criterio CA-01.
- **Estado**: completado
- **Tiempo humano**: est. 1,0h · real 1,0h (estimado)
- **Tiempo IA (ejec.)**: est. 0,20h · real 0,25h (medido)
- **Supervisión**: est. 0,05h · real 0,06h (medido)
- **Archivos**: `app/health.py` (nuevo), `tests/test_health.py` (nuevo), `app/routes.py`
- **Verificación** (ejecutada 2026-09-03 — salida: `3 passed`): `python3 -m pytest -q tests/test_health.py` → 3 passed.

**Criterios de aceptación**
- [x] `GET /health` devuelve 200 con `{"status":"ok"}`.

### T-02 — Actualizar el README con el nuevo endpoint

- **Descripción**: Documenta `GET /health` en el README del proyecto, sin código.
- **Estado**: completado
- **Tiempo humano**: est. 0,3h · real 0,3h (estimado)
- **Archivos**: `README.md`
- **Verificación**: `grep -c health README.md` → 1.

**Criterios de aceptación**
- [x] El README menciona `/health`.

## Revisión de dos lentes — intento 1: 3 gaps corregidos (0 Critical, 2 Important, 1 Minor)

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | Falta validar que la DB responde antes de devolver 200 | T-01 | Añadido `db.ping()` con timeout | `test_health_falla_si_db_cae` |
| 2 | Minor | Regex de rutas con alternancia sin anclar: `` `(?:health|ready|live)` `` colisiona con `/healthcheck` | T-01 | Ancla con `$` al final del patrón | `test_ruta_no_colisiona_con_healthcheck` |
| 3 | Important | El README no explica el código 503 | T-02 | Añadido párrafo sobre 503 | `grep -c 503 README.md` |

## Revisión de dos lentes — intento 2: sin gaps

Todo corregido y reverificado; 3 ejecuciones de la suite en verde.
"""


@pytest.fixture
def ledger(tmp_path):
    """Ledger fixture + `.claude/jira.json` con `enabled: true` al lado: el script solo publica con
    el opt-in puesto (T-fix1), así que sin esta config todo evento daría `ops: []`."""
    (tmp_path / ".claude").mkdir(exist_ok=True)
    (tmp_path / ".claude" / "jira.json").write_text('{"enabled": true}', encoding="utf-8")
    p = tmp_path / "tasks.md"
    p.write_text(LEDGER, encoding="utf-8")
    return str(p)


def _run(*args, cwd=None):
    """El script resuelve `.claude/jira.json` desde cwd hacia arriba (misma resolución que
    `worklog.py`). Los tests corren con cwd = carpeta del ledger, donde la fixture deja el opt-in;
    `cwd=` explícito para los casos que prueban otra resolución."""
    if cwd is None:
        for i, a in enumerate(args):
            if a == "--ledger" and i + 1 < len(args):
                cwd = os.path.dirname(os.path.abspath(args[i + 1]))
    r = subprocess.run([sys.executable, SCRIPT, "plan", *args], capture_output=True, text=True, encoding="utf-8", errors="replace",
                       cwd=cwd)
    return r.returncode, r.stdout, r.stderr


def _state_con_claves(ledger, **claves):
    """Manifiesto `jira-state.json` junto al ledger con `T-XX → issueKey` (en `--batch` el issue no
    se pasa por `--issue`: sale del manifiesto, como en el volcado real)."""
    claves = claves or {"T-01": "PROJ-59", "T-02": "PROJ-60"}
    p = os.path.join(os.path.dirname(os.path.abspath(ledger)), "jira-state.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"tasks": {k: {"issueKey": v} for k, v in claves.items()}}, f)
    return p


def _plan_json(*args, cwd=None):
    code, out, err = _run(*args, "--json", cwd=cwd)
    assert code == 0, f"exit {code}\n{out}\n{err}"
    return json.loads(out)


# ---------------------------------------------------------------- implementado

def test_implementado_comentario_firmado_con_datos_del_ledger(ledger):
    plan = _plan_json("--ledger", ledger, "--event", "implementado", "--actor", "implementer",
                      "--task", "T-01", "--fecha", "2026-09-03")
    assert plan["evento"] == "implementado" and plan["tareas"] == ["T-01"]
    cuerpo = next(o for o in plan["ops"] if o["tipo"] == "comentario")["cuerpo"]
    assert "> 🤖 **[custom-agents · implementer]** · implementador · 2026-09-03" in cuerpo
    assert "GET /health" in cuerpo and "app/health.py" in cuerpo and "3 passed" in cuerpo
    assert "pendiente de revisión de dos lentes y `qa`" in cuerpo


def test_implementado_worklog_usa_horas_medidas_del_ledger(ledger):
    plan = _plan_json("--ledger", ledger, "--event", "implementado", "--actor", "implementer",
                      "--task", "T-01", "--issue", "PROJ-59")
    wl = next(o for o in plan["ops"] if o["tipo"] == "worklog")
    cmd = wl["comando"]
    assert "--ia-real" in cmd and cmd[cmd.index("--ia-real") + 1] == "0.25"
    assert "--sup-real" in cmd and cmd[cmd.index("--sup-real") + 1] == "0.06"
    assert "--apply" not in cmd, "el plan es una previsualización; --apply lo añade el orquestador tras confirmar"


def test_implementado_tarea_sin_tiempo_ia_usa_fallback_humano(ledger):
    """T-02 no declara «Tiempo IA (ejec.)»: el worklog cae al tiempo humano (real→est)."""
    plan = _plan_json("--ledger", ledger, "--event", "implementado", "--actor", "implementer",
                      "--task", "T-02", "--issue", "PROJ-60")
    wl = next(o for o in plan["ops"] if o["tipo"] == "worklog")
    cmd = wl["comando"]
    assert "--human-real" in cmd and cmd[cmd.index("--human-real") + 1] == "0.3"
    assert "--ia-real" not in cmd and "--ia-est" not in cmd


def test_implementado_etiqueta_por_agente(ledger):
    plan = _plan_json("--ledger", ledger, "--event", "implementado", "--actor", "implementer",
                      "--task", "T-01")
    et = next(o for o in plan["ops"] if o["tipo"] == "etiqueta")
    assert et["add"] == ["ca-implementer"]


def test_implementado_batch_agrupa_un_comentario_y_dos_worklogs(ledger):
    plan = _plan_json("--ledger", ledger, "--event", "implementado", "--actor", "implementer",
                      "--task", "T-01,T-02", "--batch")
    comentarios = [o for o in plan["ops"] if o["tipo"] == "comentario"]
    worklogs = [o for o in plan["ops"] if o["tipo"] == "worklog"]
    assert len(comentarios) == 1, "UNA llamada agrupada por evento, no un comentario por tarea"
    assert len(worklogs) == 2
    assert "T-01" in comentarios[0]["cuerpo"] and "T-02" in comentarios[0]["cuerpo"]


# ---------------------------------------------------------------- arrancar / aprobado

def test_arrancar_transiciona_a_en_curso_sin_comentario(ledger):
    plan = _plan_json("--ledger", ledger, "--event", "arrancar", "--actor", "implementer", "--task", "T-01")
    assert not any(o["tipo"] == "comentario" for o in plan["ops"])
    trans = next(o for o in plan["ops"] if o["tipo"] == "transicion")
    assert trans["objetivo_statuscategory"] == "indeterminate"


def test_aprobado_lo_dispara_el_orquestador_con_evidencia_y_cierra_firmando(ledger):
    """`aprobado` es del ORQUESTADOR (no de `qa`) y exige evidencia: revisión limpia + `--qa-verde`.
    Orden fijo etiqueta → transición → comentario, y el cierre firmado `ca-orquestador` (T-fix1)."""
    plan = _plan_json("--ledger", ledger, "--event", "aprobado", "--actor", "orquestador",
                      "--task", "T-01", "--qa-verde", "--fecha", "2026-09-03")
    assert [o["tipo"] for o in plan["ops"]] == ["etiqueta", "transicion", "comentario"]
    assert plan["ops"][0]["add"] == ["ca-orquestador"]
    assert plan["ops"][1]["objetivo_statuscategory"] == "done"
    assert plan["ops"][1]["objetivo_logico"] == "done"
    assert "statusCategory" in plan["ops"][1]["regla"]  # GOT-004: nunca por nombre/id
    cuerpo = plan["ops"][2]["cuerpo"]
    assert "> 🤖 **[custom-agents · orquestador]**" in cuerpo
    assert "intento 2" in cuerpo   # el ÚLTIMO intento del ledger, el que está limpio


def test_aprobado_con_actor_qa_es_rechazado_diciendo_que_actor_espera(ledger):
    code, out, err = _run("--ledger", ledger, "--event", "aprobado", "--actor", "qa",
                          "--task", "T-01", "--qa-verde")
    assert code == 2
    assert "lo dispara `orquestador`" in err and "actor esperado para `aprobado`" in err


def test_aprobado_sin_qa_verde_no_emite_nada(ledger):
    """Antes `aprobado` emitía la transición a Done SIEMPRE, sin comprobar nada."""
    code, out, err = _run("--ledger", ledger, "--event", "aprobado", "--actor", "orquestador",
                          "--task", "T-01", "--json")
    assert code == 2
    payload = json.loads(out)
    assert payload["ops"] == []
    assert "qa-gate.py" in payload["error"][0] and "--qa-verde" in payload["error"][0]


def test_aprobado_bloqueado_si_el_ultimo_intento_deja_gaps_pendientes(ledger, tmp_path):
    """Último intento con una fila de gap sin corrección → nada de Done; con `descartado
    (rebatido)` sí se puede cerrar (es una decisión tomada, no un gap abierto)."""
    texto = LEDGER.replace(
        "## Revisión de dos lentes — intento 2: sin gaps\n\n"
        "Todo corregido y reverificado; 3 ejecuciones de la suite en verde.\n",
        "## Revisión de dos lentes — intento 2: 2 gaps\n\n"
        "| # | Grado | Gap | Tarea | Corrección | Evidencia |\n|---|---|---|---|---|---|\n"
        "| 1 | Critical | Sigue sin validar el timeout | T-01 | pendiente | — |\n"
        "| 2 | Minor | Nombre poco claro | T-02 | descartado (rebatido) | `app/health.py:12` |\n")
    p = tmp_path / "tasks.md"
    p.write_text(texto, encoding="utf-8")
    code, out, err = _run("--ledger", str(p), "--event", "aprobado", "--actor", "orquestador",
                          "--task", "T-01", "--qa-verde", "--json")
    assert code == 2
    payload = json.loads(out)
    assert payload["ops"] == [] and "sin corrección registrada" in payload["error"][0]
    assert "Critical" in payload["error"][0]
    # La palabra que manda escribir es la que admite `ledger-write.py record`, aquí y en la guía.
    guia = (Path(__file__).resolve().parents[1] / "references" / "progress-sync.md").read_text(encoding="utf-8")
    for texto_visible in (payload["error"][0], guia):
        assert "`rebatido`" in texto_visible and "descartado" not in texto_visible
    plan = _plan_json("--ledger", str(p), "--event", "aprobado", "--actor", "orquestador",
                      "--task", "T-02", "--qa-verde")
    assert [o["tipo"] for o in plan["ops"]] == ["etiqueta", "transicion", "comentario"]


def test_aprobado_sin_seccion_de_revision_en_el_ledger_es_rechazado(ledger, tmp_path):
    p = tmp_path / "tasks.md"
    p.write_text(LEDGER.split("## Revisión de dos lentes")[0], encoding="utf-8")
    code, out, err = _run("--ledger", str(p), "--event", "aprobado", "--actor", "orquestador",
                          "--task", "T-01", "--qa-verde")
    assert code == 2 and "ninguna sección" in err


# ---------------------------------------------------------------- revision / gaps

def test_revision_sin_gaps_usa_el_resumen_del_ledger(ledger):
    plan = _plan_json("--ledger", ledger, "--event", "revision", "--actor", "reviewer",
                      "--task", "T-01", "--intento", "2", "--fecha", "2026-09-03")
    cuerpo = next(o for o in plan["ops"] if o["tipo"] == "comentario")["cuerpo"]
    assert "intento 2: sin gaps" in cuerpo
    assert "3 ejecuciones de la suite en verde" in cuerpo  # resumen real del ledger, no inventado


def test_gaps_filtra_solo_las_filas_de_la_tarea_pedida(ledger):
    plan = _plan_json("--ledger", ledger, "--event", "gaps", "--actor", "reviewer",
                      "--task", "T-01", "--intento", "1")
    cuerpo = next(o for o in plan["ops"] if o["tipo"] == "comentario")["cuerpo"]
    assert "db.ping()" in cuerpo and "healthcheck" in cuerpo   # gaps 1 y 2, de T-01
    assert "El README no explica el código 503" not in cuerpo  # gap 3 es de T-02, no debe salir
    assert "2 gap(s)" in cuerpo


def test_gaps_tabla_no_se_trocea_por_pipes_dentro_de_backticks(ledger):
    """Regresión: una celda `` `(?:health|ready|live)` `` con `|` internos no debe fragmentar la fila."""
    plan = _plan_json("--ledger", ledger, "--event", "gaps", "--actor", "reviewer",
                      "--task", "T-01", "--intento", "1")
    cuerpo = next(o for o in plan["ops"] if o["tipo"] == "comentario")["cuerpo"]
    assert "`(?:health|ready|live)`" in cuerpo
    assert "test_ruta_no_colisiona_con_healthcheck" in cuerpo   # celda Evidencia de esa misma fila, intacta


def test_gaps_worklog_horas_de_revision_se_imputan_si_se_pasan(ledger):
    plan = _plan_json("--ledger", ledger, "--event", "gaps", "--actor", "reviewer", "--task", "T-01",
                      "--intento", "1", "--ia-real", "0.4", "--sup-real", "0.1", "--issue", "PROJ-59")
    worklogs = [o for o in plan["ops"] if o["tipo"] == "worklog"]
    assert len(worklogs) == 1
    cmd = worklogs[0]["comando"]
    assert cmd[cmd.index("--task") + 1] == "T-01"
    assert "--ia-real" in cmd and "0.4" in cmd
    assert "--attempt" in cmd and "1" in cmd
    assert not any("solo el comentario" in a for a in plan["avisos"])  # sí se imputa: no es el fallback


def test_gaps_batch_agrupa_las_horas_en_una_clave_sintetica_sin_duplicar(ledger):
    """Regresión: una sola pasada de revisión cubre T-01 y T-02 a la vez (--batch) — las horas NO se
    deben duplicar en dos entradas de worklog (doblaría el tiempo real de esa pasada)."""
    plan = _plan_json("--ledger", ledger, "--event", "gaps", "--actor", "reviewer",
                      "--task", "T-01,T-02", "--batch", "--intento", "1", "--ia-real", "0.4",
                      "--state", str(_state_con_claves(ledger)))
    worklogs = [o for o in plan["ops"] if o["tipo"] == "worklog"]
    assert len(worklogs) == 1, "una pasada de revisión = UNA entrada de worklog, no una por tarea"
    cmd = worklogs[0]["comando"]
    clave = cmd[cmd.index("--task") + 1]
    assert clave == "rev-T-01-T-02"
    assert any("clave sintética" in a for a in plan["avisos"])
    # la clave SINTÉTICA del worklog no debe pisar la de idempotencia del evento (T-fix1)
    assert plan["claveIdempotencia"].endswith("|gaps|T-01,T-02|1")
    assert "rev-T-01-T-02" not in plan["claveIdempotencia"]


def test_gaps_reabre_el_issue_a_en_curso(ledger):
    """Un intento CON gaps devuelve la tarea a `en-progreso`: el issue tiene que reabrirse o Jira
    miente (antes el script no emitía ninguna transición aquí, T-fix1)."""
    plan = _plan_json("--ledger", ledger, "--event", "gaps", "--actor", "reviewer",
                      "--task", "T-01", "--intento", "1")
    assert [o["tipo"] for o in plan["ops"]] == ["etiqueta", "transicion", "comentario"]
    trans = plan["ops"][1]
    assert trans["objetivo_logico"] == "reabrir"
    assert trans["objetivo_statuscategory"] == "indeterminate"
    assert "statusCategory" in trans["regla"]   # GOT-004, igual que las demás


def test_revision_sin_gaps_no_transiciona(ledger):
    plan = _plan_json("--ledger", ledger, "--event", "revision", "--actor", "reviewer",
                      "--task", "T-01", "--intento", "2")
    assert not any(o["tipo"] == "transicion" for o in plan["ops"])


def test_intento_obligatorio_en_revision_y_gaps(ledger):
    """Antes caía a 1 en silencio: con dos intentos en el ledger publicaba los gaps del 1 con el pie
    «intento 2 de 3» mientras el brief del implementer inyectaba los del 2."""
    for evento in ("gaps", "revision"):
        code, out, err = _run("--ledger", ledger, "--event", evento, "--actor", "reviewer",
                              "--task", "T-01")
        assert code == 2, f"{evento} sin --intento debería fallar\n{out}{err}"
        assert "--intento" in err and "no se adivina" in err


def test_cada_intento_publica_su_propia_seccion(ledger):
    """La contradicción resuelta: `--intento 1` trae los gaps del 1 (y el pie «intento 2 de 3»);
    `--intento 2`, la sección limpia del 2 — nunca una mezcla."""
    uno = _plan_json("--ledger", ledger, "--event", "gaps", "--actor", "reviewer",
                     "--task", "T-01", "--intento", "1")
    cuerpo_uno = next(o for o in uno["ops"] if o["tipo"] == "comentario")["cuerpo"]
    assert "intento 1: 2 gap(s)" in cuerpo_uno and "intento 2 de 3" in cuerpo_uno
    dos = _plan_json("--ledger", ledger, "--event", "revision", "--actor", "reviewer",
                     "--task", "T-01", "--intento", "2")
    cuerpo_dos = next(o for o in dos["ops"] if o["tipo"] == "comentario")["cuerpo"]
    assert "intento 2: sin gaps" in cuerpo_dos and "db.ping()" not in cuerpo_dos


def test_cabecera_de_intento_sin_dos_puntos_se_parsea_igual(ledger, tmp_path):
    """Criterio ÚNICO con `task-brief.py`: antes esta regex exigía `:` tras el número y la del brief
    no, así que la misma cabecera daba brief CON gaps y Jira exit 2 (T-fix1)."""
    p = tmp_path / "tasks.md"
    p.write_text(LEDGER.replace("— intento 1: 3 gaps corregidos (0 Critical, 2 Important, 1 Minor)",
                                "— intento 1"), encoding="utf-8")
    plan = _plan_json("--ledger", str(p), "--event", "gaps", "--actor", "reviewer",
                      "--task", "T-01", "--intento", "1")
    cuerpo = next(o for o in plan["ops"] if o["tipo"] == "comentario")["cuerpo"]
    assert "2 gap(s)" in cuerpo and "db.ping()" in cuerpo


def test_la_regex_de_cabecera_es_la_canonica_del_kit():
    """El fallback local debe ser copia LITERAL de `REVISION_HDR_PATTERN` de ledger-lint.py: si
    alguien toca una de las dos, este test lo caza."""
    ll = jf._cargar_ledger_lint()
    assert ll is not None and hasattr(ll, "REVISION_HDR_PATTERN")
    assert jf._REVISION_HDR_FALLBACK == ll.REVISION_HDR_PATTERN


def test_evento_revision_con_gaps_reales_es_rechazado(ledger):
    code, out, err = _run("--ledger", ledger, "--event", "revision", "--actor", "reviewer",
                          "--task", "T-01", "--intento", "1")
    assert code == 2 and "usa `--event gaps`" in err


def test_evento_gaps_sin_gaps_reales_es_rechazado(ledger):
    code, out, err = _run("--ledger", ledger, "--event", "gaps", "--actor", "reviewer",
                          "--task", "T-01", "--intento", "2")
    assert code == 2 and "usa `--event revision`" in err


def test_gaps_intento_inexistente_exit_2(ledger):
    code, out, err = _run("--ledger", ledger, "--event", "gaps", "--actor", "reviewer",
                          "--task", "T-01", "--intento", "9")
    assert code == 2 and "intento 9" in err


# ------------------------------------------- revision / gaps: varias fases, mismo número de intento

LEDGER_MULTIFASE = """---
tasks: demo-multifase
descripcion: Iniciativa de prueba con dos fases, cada una con su propio "intento 1".
estado: en-progreso
creado: 2026-09-19
actualizado: 2026-09-19
via: rapida
verificacion: obligatoria
generacion:
  fuente: estimado
---

# Checklist de Tareas — demo-multifase (vía rápida)

## Resumen de progreso

| Fase | Completadas | Total | Progreso |
|------|------------|-------|----------|
| Fase 1 | 2 | 2 | 100% |
| Fase 2 | 2 | 2 | 100% |

## Fase 1 — Endpoint de health-check

### T-01 — Endpoint de health-check

- **Descripción**: Añade `GET /health`.
- **Estado**: completado
- **Archivos**: `app/health.py`
- **Verificación**: `python3 -m pytest -q tests/test_health.py` → 3 passed.

**Criterios de aceptación**
- [x] `GET /health` devuelve 200.

### T-02 — Documentar el endpoint

- **Descripción**: Documenta `GET /health` en el README, sin código.
- **Estado**: completado
- **Archivos**: `README.md`
- **Verificación**: `grep -c health README.md` → 1.

**Criterios de aceptación**
- [x] El README menciona `/health`.

## Revisión de dos lentes — intento 1: 1 gap corregido (0 Critical, 1 Important, 0 Minor)

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | Falta validar que la DB responde antes de devolver 200 | T-01 | Añadido `db.ping()` con timeout | `test_health_falla_si_db_cae` |

## Fase 2 — Panel de administración

### T-04 — Listado paginado

- **Descripción**: Endpoint `GET /admin/items` paginado.
- **Estado**: completado
- **Archivos**: `app/admin.py`
- **Verificación**: `python3 -m pytest -q tests/test_admin.py` → 2 passed.

**Criterios de aceptación**
- [x] `GET /admin/items` pagina por `?page=`.

### T-05 — Autorización del panel

- **Descripción**: Solo usuarios `admin` acceden al panel.
- **Estado**: completado
- **Archivos**: `app/auth.py`
- **Verificación**: `python3 -m pytest -q tests/test_auth.py` → 2 passed.

**Criterios de aceptación**
- [x] Un usuario no-admin recibe 403.

## Revisión de dos lentes — intento 1: 1 gap corregido para T-04; T-05 sin gaps (0 Critical, 1 Important, 0 Minor)

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | La paginación no valida `page<=0` | T-04 | Añadida validación con 400 | `test_admin_page_invalida` |
"""


@pytest.fixture
def ledger_multifase(tmp_path):
    """Como `ledger`, pero con DOS fases que comparten el mismo número de intento (1): reproduce el
    ledger real de `knowledge-services`, donde cada fase arranca su propio bucle de revisión."""
    (tmp_path / ".claude").mkdir(exist_ok=True)
    (tmp_path / ".claude" / "jira.json").write_text('{"enabled": true}', encoding="utf-8")
    p = tmp_path / "tasks.md"
    p.write_text(LEDGER_MULTIFASE, encoding="utf-8")
    return str(p)


def test_gaps_intento_repetido_elige_la_seccion_que_menciona_la_tarea_pedida(ledger_multifase):
    """(a) Dos secciones «intento 1» (una por fase): `--task T-04` trae la tabla de la Fase 2, NUNCA
    la de la Fase 1 (T-01)."""
    plan = _plan_json("--ledger", ledger_multifase, "--event", "gaps", "--actor", "reviewer",
                      "--task", "T-04", "--intento", "1",
                      "--state", str(_state_con_claves(ledger_multifase, **{"T-04": "PROJ-4"})))
    cuerpo = next(o for o in plan["ops"] if o["tipo"] == "comentario")["cuerpo"]
    assert "La paginación no valida" in cuerpo
    assert "db.ping()" not in cuerpo   # gap de la Fase 1 (T-01) — no debe colarse
    assert not any("ninguna menciona" in a for a in plan["avisos"])   # match directo, sin fallback


def test_gaps_intento_repetido_tarea_de_la_otra_fase(ledger_multifase):
    """(a bis) `--task T-01` sigue trayendo la tabla de la Fase 1, no la de la Fase 2."""
    plan = _plan_json("--ledger", ledger_multifase, "--event", "gaps", "--actor", "reviewer",
                      "--task", "T-01", "--intento", "1",
                      "--state", str(_state_con_claves(ledger_multifase, **{"T-01": "PROJ-1"})))
    cuerpo = next(o for o in plan["ops"] if o["tipo"] == "comentario")["cuerpo"]
    assert "db.ping()" in cuerpo
    assert "La paginación no valida" not in cuerpo


def test_revision_intento_repetido_usa_la_seccion_de_la_tarea_pedida(ledger_multifase):
    """(b) `--task T-05 --intento 1`: la Fase 2 dice «sin gaps» para T-05 (solo T-04 tiene fila), pero
    la Fase 1 SÍ tenía gaps (de T-01) con el mismo número de intento. Debe ganar la Fase 2 (la que
    menciona T-05) y aceptar el evento `revision` (exit 0), no fallar con «SÍ tiene gaps»."""
    plan = _plan_json("--ledger", ledger_multifase, "--event", "revision", "--actor", "reviewer",
                      "--task", "T-05", "--intento", "1",
                      "--state", str(_state_con_claves(ledger_multifase, **{"T-05": "PROJ-5"})))
    cuerpo = next(o for o in plan["ops"] if o["tipo"] == "comentario")["cuerpo"]
    assert "T-05" in cuerpo
    assert not any(o["tipo"] == "transicion" for o in plan["ops"])   # revisión limpia: sin reabrir


def test_gaps_intento_repetido_tarea_sin_mencion_cae_en_la_ultima_con_aviso(ledger_multifase):
    """(c) Una tarea que ninguna de las secciones «intento 1» menciona (ni cabecera ni columna
    Tarea): cae en la ÚLTIMA sección (la de la Fase 2) y avisa del porqué, en vez de fallar en
    silencio con la sección arbitraria de la Fase 1."""
    plan = _plan_json("--ledger", ledger_multifase, "--event", "revision", "--actor", "reviewer",
                      "--task", "T-02", "--intento", "1",
                      "--state", str(_state_con_claves(ledger_multifase, **{"T-02": "PROJ-2"})))
    assert any("ninguna menciona" in a and "T-02" in a for a in plan["avisos"])
    cuerpo = next(o for o in plan["ops"] if o["tipo"] == "comentario")["cuerpo"]
    assert "db.ping()" not in cuerpo   # NO la sección de la Fase 1 elegida a ciegas


def test_seccion_unica_de_ese_intento_no_cambia_de_comportamiento(ledger):
    """(d) Con una sola sección para ese `intento` (el ledger clásico de un intento por fase), el
    resultado es idéntico al de antes de este cambio: sigue funcionando la suite existente arriba
    (`test_revision_sin_gaps_usa_el_resumen_del_ledger`, etc.) — este test solo documenta el caso."""
    plan = _plan_json("--ledger", ledger, "--event", "revision", "--actor", "reviewer",
                      "--task", "T-01", "--intento", "2", "--fecha", "2026-09-03")
    cuerpo = next(o for o in plan["ops"] if o["tipo"] == "comentario")["cuerpo"]
    assert "intento 2: sin gaps" in cuerpo


def test_mencion_no_se_cuela_desde_correccion_ni_evidencia(ledger_multifase):
    """(mutante M3) La celda `Corrección` del gap de la Fase 1 cita `db.ping()`, no un `T-XX`, pero
    si `menciones()` escaneara `Corrección`/`Evidencia` en vez de solo cabecera+columna `Tarea`,
    una tarea que solo aparece citada ahí (nunca en su propia columna `Tarea`) podría colar la
    sección equivocada. Aquí `T-02` (existe en el ledger, pero solo en la Fase 1 y nunca en NINGUNA
    celda `Tarea` ni cabecera de revisión) debe caer en el aviso de «ninguna menciona», nunca en un
    falso positivo."""
    plan = _plan_json("--ledger", ledger_multifase, "--event", "revision", "--actor", "reviewer",
                      "--task", "T-02", "--intento", "1",
                      "--state", str(_state_con_claves(ledger_multifase, **{"T-02": "PROJ-2"})))
    assert any("ninguna menciona" in a and "T-02" in a for a in plan["avisos"])


LEDGER_MENCION_VENENOSA = """---
tasks: demo-mencion-venenosa
descripcion: Ledger con una celda `Corrección` que cita literalmente un `T-XX` que NO es la tarea
  de esa fila (veneno real para el mutante M3, jira-review-comments fix2 gap #17).
estado: en-progreso
creado: 2026-09-19
actualizado: 2026-09-19
via: rapida
verificacion: obligatoria
generacion:
  fuente: estimado
---

# Checklist de Tareas — demo-mencion-venenosa (vía rápida)

## Fase única

### T-01 — Endpoint de health-check

- **Descripción**: Añade `GET /health`.
- **Estado**: completado
- **Archivos**: `app/health.py`
- **Verificación**: `python3 -m pytest -q tests/test_health.py` → 3 passed.

**Criterios de aceptación**
- [x] `GET /health` devuelve 200.

### T-04 — Listado paginado

- **Descripción**: tarea real del ledger, pero NUNCA mencionada en ninguna cabecera ni columna
  `Tarea` de ninguna sección de revisión — solo aparece citada dentro de `Corrección`/`Evidencia`
  de una fila de T-01.
- **Estado**: completado
- **Archivos**: `app/admin.py`
- **Verificación**: `python3 -m pytest -q tests/test_admin.py` → 2 passed.

**Criterios de aceptación**
- [x] `GET /admin/items` pagina por `?page=`.

## Revisión de dos lentes — intento 1: Fase única, parte A (T-01) — 1 gap corregido

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | Falta validar la DB | T-01 | Coordinado con T-04: ver su endpoint paginado | Ref. cruzada a T-04 en `test_health_falla_si_db_cae` |

### T-05 — Autorización del panel

- **Descripción**: una segunda sección de revisión con el MISMO número de intento (1), para
  forzar la ambigüedad que resuelve `seleccionar_seccion` — sin ella, con una única candidata por
  intento, el aviso «ninguna menciona» nunca se dispara (no hay nada que desambiguar).
- **Estado**: completado
- **Archivos**: `app/auth.py`
- **Verificación**: `python3 -m pytest -q tests/test_auth.py` → 2 passed.

**Criterios de aceptación**
- [x] hecho

## Revisión de dos lentes — intento 1: Fase única, parte B (T-05) — sin gaps

Bucle cerrado, 0 gaps.
"""


@pytest.fixture
def ledger_mencion_venenosa(tmp_path):
    (tmp_path / ".claude").mkdir(exist_ok=True)
    (tmp_path / ".claude" / "jira.json").write_text('{"enabled": true}', encoding="utf-8")
    p = tmp_path / "tasks.md"
    p.write_text(LEDGER_MENCION_VENENOSA, encoding="utf-8")
    return str(p)


def test_mencion_venenosa_en_correccion_y_evidencia_no_cuenta_como_mencion_de_esa_tarea(
        ledger_mencion_venenosa):
    """(mutante M3, veneno real) La celda `Corrección`/`Evidencia` de la ÚNICA fila del ledger cita
    literalmente `T-04` dos veces, pero esa fila es de `T-01` (columna Tarea) y `T-04` no existe
    como tarea real del ledger, ni en ninguna cabecera de revisión. Si `menciones()` escaneara
    `Corrección`/`Evidencia` (en vez de solo cabecera + columna `Tarea`), un `--task T-04` colaría
    esta sección como si la mencionara de verdad — con `intento` resuelto y SIN el aviso de
    «ninguna sección menciona»."""
    plan = _plan_json("--ledger", ledger_mencion_venenosa, "--event", "revision",
                      "--actor", "reviewer", "--task", "T-04", "--intento", "1",
                      "--state", str(_state_con_claves(ledger_mencion_venenosa, **{"T-04": "PROJ-4"})))
    assert any("ninguna menciona" in a and "T-04" in a for a in plan["avisos"])


def test_mencion_venenosa_no_permite_aprobar_una_tarea_nunca_revisada(ledger_mencion_venenosa):
    """(mutante M3, veneno real — cara `aprobado`) Sin la mención efectiva correcta, `ultimo_intento_
    para` devolvería un intento para `T-04` solo porque su nombre aparece citado en `Corrección`/
    `Evidencia` de una fila de `T-01` — y como esa fila filtra por columna `Tarea` (T-01, no T-04),
    `evidencia_aprobado` no encontraría gaps PENDIENTES para T-04 y lo aprobaría sin que NINGUNA
    sección de revisión haya mencionado nunca a `T-04` en su cabecera o columna Tarea. Debe
    rechazarse por falta de evidencia, no aprobarse a ciegas."""
    code, out, err = _run("--ledger", ledger_mencion_venenosa, "--event", "aprobado",
                          "--actor", "orquestador", "--task", "T-04", "--qa-verde")
    assert code == 2
    assert "sin evidencia" in err and "T-04" in err


# ---------------------------------------------------------------- FX2: fila combinada `T-02/T-04`

LEDGER_FX2 = """---
tasks: demo-fx2
descripcion: Ledger con una fila de gap combinada `T-02/T-04` (jira-review-comments fix2, gaps
  #14/#15) — debe contar para LAS DOS tareas, nunca solo para el texto exacto de la celda.
estado: en-progreso
creado: 2026-09-19
actualizado: 2026-09-19
via: rapida
verificacion: obligatoria
generacion:
  fuente: estimado
---

# Checklist de Tareas — demo-fx2 (vía rápida)

## Fase 1

### T-01 — algo

- **Descripción**: hacer la cosa A.
- **Estado**: completado
- **Archivos**: `app/a.py`
- **Verificación**: `python3 -m pytest -q tests/test_a.py` → 1 passed.

**Criterios de aceptación**
- [x] hecho

## Revisión de dos lentes — intento 1: Fase 1 (T-01) — 1 gap

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | **Critical** | rompe todo | T-01 | corregido: x | `test_a` -> passed |

## Revisión de dos lentes — intento 2: Fase 1 (T-01) — sin gaps

Bucle cerrado, 0 gaps.

## Fase 2

### T-02 — Documentar

- **Descripción**: documentar la cosa combinada.
- **Estado**: completado
- **Archivos**: `README.md`
- **Verificación**: `grep -c combinado README.md` → 1.

**Criterios de aceptación**
- [x] hecho

### T-04 — otra cosa

- **Descripción**: hacer la cosa combinada.
- **Estado**: completado
- **Archivos**: `app/b.py`
- **Verificación**: `python3 -m pytest -q tests/test_b.py` → 2 passed.

**Criterios de aceptación**
- [x] hecho

### T-05 — un detalle

- **Descripción**: un detalle menor de UI.
- **Estado**: completado
- **Archivos**: `app/ui.py`
- **Verificación**: `python3 -m pytest -q tests/test_ui.py` → 1 passed.

**Criterios de aceptación**
- [x] hecho

## Revisión de dos lentes — intento 1: Fase 2 (T-02/T-04) — 2 gaps

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | **Critical** | corrupción de datos al combinar T-02 y T-04 | T-02/T-04 | — | — |
| 2 | Minor | detalle de UI | T-05 | corregido: y | `test_ui` -> passed |
"""


@pytest.fixture
def ledger_fx2(tmp_path):
    (tmp_path / ".claude").mkdir(exist_ok=True)
    (tmp_path / ".claude" / "jira.json").write_text('{"enabled": true}', encoding="utf-8")
    p = tmp_path / "tasks.md"
    p.write_text(LEDGER_FX2, encoding="utf-8")
    return str(p)


def test_gaps_fila_combinada_aparece_en_el_brief_de_la_segunda_tarea_de_la_celda(ledger_fx2):
    """(FX2) El evento `gaps` para T-04 debe mostrar la fila combinada `T-02/T-04`, aunque el texto
    exacto de la celda `Tarea` nunca sea `T-04` a solas (gap #14)."""
    plan = _plan_json("--ledger", ledger_fx2, "--event", "gaps", "--actor", "reviewer",
                      "--task", "T-04", "--intento", "1",
                      "--state", str(_state_con_claves(ledger_fx2, **{"T-04": "PROJ-4"})))
    cuerpo = next(o for o in plan["ops"] if o["tipo"] == "comentario")["cuerpo"]
    assert "corrupción de datos" in cuerpo


def test_gaps_fila_combinada_aparece_tambien_en_el_brief_de_la_primera_tarea_de_la_celda(ledger_fx2):
    """(FX2) La misma fila combinada, para T-02: no solo T-04 se beneficia del `ids_de_tarea` por
    regex — las dos mitades de la celda cuentan (gap #14)."""
    plan = _plan_json("--ledger", ledger_fx2, "--event", "gaps", "--actor", "reviewer",
                      "--task", "T-02", "--intento", "1",
                      "--state", str(_state_con_claves(ledger_fx2, **{"T-02": "PROJ-2"})))
    cuerpo = next(o for o in plan["ops"] if o["tipo"] == "comentario")["cuerpo"]
    assert "corrupción de datos" in cuerpo


def test_aprobado_rechaza_por_la_fila_combinada_pendiente(ledger_fx2):
    """(FX2, gap #15) `aprobado --task T-04` debe RECHAZAR: la fila `T-02/T-04` Critical no tiene
    corrección registrada (`—`/`—`). Si `evidencia_aprobado` comparase la celda `Tarea` con `==`
    en vez de por `ids_de_tarea`, esta fila jamás filtraría para `T-04` y `aprobado` la aprobaría
    a ciegas con un Critical sin corregir."""
    code, out, err = _run("--ledger", ledger_fx2, "--event", "aprobado", "--actor", "orquestador",
                          "--task", "T-04", "--qa-verde")
    assert code == 2
    assert "bloqueado" in err and "corrupción de datos" in err


def test_aprobado_de_la_otra_tarea_de_la_celda_rechaza_por_la_misma_fila_combinada(ledger_fx2):
    """(FX2, gap #15) Simétrico: `aprobado --task T-02` también debe rechazar por la misma fila
    combinada, aunque T-02 ya esté "completado" como tarea documental."""
    code, out, err = _run("--ledger", ledger_fx2, "--event", "aprobado", "--actor", "orquestador",
                          "--task", "T-02", "--qa-verde")
    assert code == 2
    assert "bloqueado" in err and "corrupción de datos" in err


def test_aprobado_no_se_bloquea_por_el_critical_de_otras_tareas(ledger_fx2):
    """(FX2) Control: T-05 SÍ tiene su propio gap, pero está corregido — su `aprobado` no debe
    bloquearse por el Critical combinado de T-02/T-04, que no lo menciona."""
    code, out, err = _run("--ledger", ledger_fx2, "--event", "aprobado", "--actor", "orquestador",
                          "--task", "T-05", "--qa-verde")
    assert code == 0


# ------------------------------------------------------- FX3: numeración continua entre fases

LEDGER_FX3 = """---
tasks: demo-fx3
descripcion: Ledger con numeración de intento CONTINUA entre fases (jira-review-comments fix2,
  gap #16) — Fase 1 se queda en su intento 1 (con un Critical pendiente) mientras la Fase 2 ya
  va por su intento 2 ("sin gaps"). El máximo GLOBAL (2) no debe usarse para T-01.
estado: en-progreso
creado: 2026-09-19
actualizado: 2026-09-19
via: rapida
verificacion: obligatoria
generacion:
  fuente: estimado
---

# Checklist de Tareas — demo-fx3 (vía rápida)

## Fase 1

### T-01 — algo

- **Descripción**: hacer la cosa A.
- **Estado**: completado
- **Archivos**: `app/a.py`
- **Verificación**: `python3 -m pytest -q tests/test_a.py` → 1 passed.

**Criterios de aceptación**
- [x] hecho

## Revisión de dos lentes — intento 1: Fase 1 (T-01) — 1 gap

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | **Critical** | rompe todo | T-01 | — | — |

## Fase 2

### T-04 — otra cosa

- **Descripción**: hacer la cosa B.
- **Estado**: completado
- **Archivos**: `app/b.py`
- **Verificación**: `python3 -m pytest -q tests/test_b.py` → 2 passed.

**Criterios de aceptación**
- [x] hecho

## Revisión de dos lentes — intento 2: Fase 2 (T-04) — sin gaps

Bucle cerrado.
"""


@pytest.fixture
def ledger_fx3(tmp_path):
    (tmp_path / ".claude").mkdir(exist_ok=True)
    (tmp_path / ".claude" / "jira.json").write_text('{"enabled": true}', encoding="utf-8")
    p = tmp_path / "tasks.md"
    p.write_text(LEDGER_FX3, encoding="utf-8")
    return str(p)


def test_aprobado_mira_el_intento_mas_alto_de_las_secciones_que_citan_la_tarea_y_no_el_global(ledger_fx3):
    """(FX3, gap #16) `aprobado --task T-01` debe mirar el intento MÁS ALTO ENTRE LAS SECCIONES QUE
    MENCIONAN T-01 (solo el 1, la Fase 1) — NUNCA el máximo GLOBAL del ledger (2, de la Fase 2, que
    no menciona T-01 en absoluto). El atajo antiguo (`len(intentos) == len(set(intentos))` →
    devolver el máximo global) habría cogido el intento 2 de la Fase 2 y, o bien fallado con
    «ninguna sección de intento 2 menciona T-01», o peor: dejado sin detectar el Critical
    pendiente real de la Fase 1."""
    code, out, err = _run("--ledger", ledger_fx3, "--event", "aprobado", "--actor", "orquestador",
                          "--task", "T-01", "--qa-verde")
    assert code == 2
    assert "bloqueado" in err and "rompe todo" in err


def test_aprobado_usa_su_propio_intento_sin_gaps_aunque_otra_fase_tenga_un_critical(ledger_fx3):
    """(FX3) Control: T-04 SÍ debe resolver limpio con su propio intento 2 («sin gaps»), sin que el
    Critical pendiente de la Fase 1 (T-01, intento 1) lo bloquee — el bloqueo es por tarea."""
    plan = _plan_json("--ledger", ledger_fx3, "--event", "aprobado", "--actor", "orquestador",
                      "--task", "T-04", "--qa-verde")
    assert [o["tipo"] for o in plan["ops"]] == ["etiqueta", "transicion", "comentario"]


# ------------------------------------------------------- FXP: gap cruzado en OTRA sección DEL MISMO intento

LEDGER_FXP = """---
tasks: demo-fxp
descripcion: Ledger con DOS secciones del MISMO intento (jira-review-comments fix3, gap #20) —
  "Fase 2 (T-04, T-05) — sin gaps" está limpia, pero OTRA sección del mismo intento 1 (la de la
  Fase 1, que revisa T-07) tiene una fila cruzada Critical `T-04/T-07` sin corregir. Con el
  criterio antiguo (UNA sección por intento, cabecera-primero) `aprobado T-04` elegía la limpia y
  concedía Done sin ver el Critical.
estado: en-progreso
creado: 2026-09-19
actualizado: 2026-09-19
via: rapida
verificacion: obligatoria
generacion:
  fuente: estimado
---

# Checklist de Tareas — demo-fxp (vía rápida)

## Fase 1

### T-07 — algo de la fase 1

- **Descripción**: hacer la cosa C.
- **Estado**: completado
- **Archivos**: `app/c.py`
- **Verificación**: `python3 -m pytest -q tests/test_c.py` → 1 passed.

**Criterios de aceptación**
- [x] hecho

## Revisión de dos lentes — intento 1: Fase 1 (T-07) — 1 gap

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | **Critical** | inconsistencia cruzada entre el listado paginado y el cierre de sesión | T-04/T-07 | — | — |

## Fase 2

### T-04 — otra cosa

- **Descripción**: hacer la cosa B.
- **Estado**: completado
- **Archivos**: `app/b.py`
- **Verificación**: `python3 -m pytest -q tests/test_b.py` → 2 passed.

**Criterios de aceptación**
- [x] hecho

### T-05 — otra cosa mas

- **Descripción**: hacer la cosa D.
- **Estado**: completado
- **Archivos**: `app/d.py`
- **Verificación**: `python3 -m pytest -q tests/test_d.py` → 1 passed.

**Criterios de aceptación**
- [x] hecho

## Revisión de dos lentes — intento 1: Fase 2 (T-04, T-05) — sin gaps

Bucle cerrado.
"""


@pytest.fixture
def ledger_fxp(tmp_path):
    (tmp_path / ".claude").mkdir(exist_ok=True)
    (tmp_path / ".claude" / "jira.json").write_text('{"enabled": true}', encoding="utf-8")
    p = tmp_path / "tasks.md"
    p.write_text(LEDGER_FXP, encoding="utf-8")
    return str(p)


def test_aprobado_rechaza_por_el_critical_cruzado_de_otra_seccion_del_mismo_intento(ledger_fxp):
    """(FXP, gap #20) La sección PROPIA de T-04 («Fase 2 … — sin gaps») está limpia, pero OTRA
    sección del MISMO intento (la de la Fase 1, T-07) tiene una fila `T-04/T-07` Critical sin
    corregir. `aprobado --task T-04` debe rechazar citando ese Critical — no basta con mirar la
    sección "dueña" cabecera-primero."""
    code, out, err = _run("--ledger", ledger_fxp, "--event", "aprobado", "--actor", "orquestador",
                          "--task", "T-04", "--qa-verde")
    assert code == 2
    assert "bloqueado" in err and "inconsistencia cruzada" in err


def test_aprobado_de_la_tarea_duena_de_la_seccion_rechaza_por_el_mismo_critical_cruzado(ledger_fxp):
    """(FXP) Control simétrico: T-07 (la tarea "propietaria" de la sección con el gap) también
    debe rechazar por la misma fila — el bloqueo es por tarea mencionada, no por sección dueña."""
    code, out, err = _run("--ledger", ledger_fxp, "--event", "aprobado", "--actor", "orquestador",
                          "--task", "T-07", "--qa-verde")
    assert code == 2
    assert "bloqueado" in err and "inconsistencia cruzada" in err


def test_aprobado_no_se_bloquea_por_el_critical_cruzado_de_otra_tarea(ledger_fxp):
    """(FXP) Control negativo: T-05 no aparece en la fila cruzada `T-04/T-07`, así que su
    `aprobado` debe seguir aceptándose."""
    plan = _plan_json("--ledger", ledger_fxp, "--event", "aprobado", "--actor", "orquestador",
                      "--task", "T-05", "--qa-verde")
    assert [o["tipo"] for o in plan["ops"]] == ["etiqueta", "transicion", "comentario"]


LEDGER_FASE_REABIERTA = LEDGER_MULTIFASE + """
## Fase 3 — Reapertura

### T-06 — Ajuste tardío sobre el panel

- **Descripción**: Un hallazgo tardío obliga a retocar T-04.
- **Estado**: completado
- **Archivos**: `app/admin.py`
- **Verificación**: `python3 -m pytest -q tests/test_admin.py` → 3 passed.

**Criterios de aceptación**
- [x] El ajuste tardío queda cubierto.

## Revisión de dos lentes — intento 1: Fase 3 reabre T-04 (1 Minor)

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | Falta un `assert` adicional en el ajuste tardío | T-04 | pendiente | — |
"""


@pytest.fixture
def ledger_fase_reabierta(tmp_path):
    """Como `ledger_multifase`, pero con una TERCERA sección «intento 1» (Fase 3) que REABRE T-04
    (una tarea de la Fase 2) — el caso real de `knowledge-services`, donde una fase posterior cita
    en su tabla de gaps una tarea de una fase ya cerrada."""
    (tmp_path / ".claude").mkdir(exist_ok=True)
    (tmp_path / ".claude" / "jira.json").write_text('{"enabled": true}', encoding="utf-8")
    p = tmp_path / "tasks.md"
    p.write_text(LEDGER_FASE_REABIERTA, encoding="utf-8")
    return str(p)


def test_gaps_fase_reabierta_la_mas_reciente_gana_sobre_la_original(ledger_fase_reabierta):
    """(mutante M2, «fase reabierta») T-04 aparece en la sección de la Fase 2 (ya cerrada, un gap
    corregido) Y en la de la Fase 3 (la reapertura, con un gap nuevo). Con `coincide[-1]` (la
    ÚLTIMA que menciona, no `coincide[0]`) gana la Fase 3 — el estado ACTUAL de T-04."""
    plan = _plan_json("--ledger", ledger_fase_reabierta, "--event", "gaps", "--actor", "reviewer",
                      "--task", "T-04", "--intento", "1",
                      "--state", str(_state_con_claves(ledger_fase_reabierta, **{"T-04": "PROJ-4"})))
    cuerpo = next(o for o in plan["ops"] if o["tipo"] == "comentario")["cuerpo"]
    assert "assert" in cuerpo and "ajuste tardío" in cuerpo
    assert "La paginación no valida" not in cuerpo   # el gap ORIGINAL de la Fase 2, ya cerrado


def test_aprobado_rechaza_si_la_fase_de_la_tarea_no_llega_al_intento_mas_alto_global(
        ledger_fase_reabierta):
    """`aprobado` para T-04 debe mirar el intento MÁS ALTO ENTRE LAS SECCIONES QUE MENCIONAN T-04
    (Fase 2 intento 1 + Fase 3 intento 1, ambas «intento 1»): la Fase 3 reabrió T-04 con un gap
    `pendiente`, así que debe bloquear — nunca aceptar solo porque la Fase 2 ya estaba cerrada."""
    code, out, err = _run("--ledger", ledger_fase_reabierta, "--event", "aprobado",
                          "--actor", "orquestador", "--task", "T-04", "--qa-verde")
    assert code == 2
    assert "bloqueado" in err


def test_aprobado_de_una_tarea_limpia_no_lo_bloquea_el_gap_pendiente_de_otra_fase(
        ledger_fase_reabierta):
    """T-05 (Fase 2) no aparece mencionada en la reapertura de la Fase 3: su `aprobado` debe seguir
    aceptándose aunque OTRA fase (la de T-04) tenga un gap `pendiente` — el bloqueo es por tarea,
    no un cerrojo global del ledger."""
    plan = _plan_json("--ledger", ledger_fase_reabierta, "--event", "aprobado",
                      "--actor", "orquestador", "--task", "T-05", "--qa-verde")
    assert [o["tipo"] for o in plan["ops"]] == ["etiqueta", "transicion", "comentario"]


# ---------------------------------------------------------------- qa-verde / qa-rojo

def test_qa_verde_incluye_resumen_y_evidencia_derivada_del_slug(ledger):
    plan = _plan_json("--ledger", ledger, "--event", "qa-verde", "--actor", "qa", "--task", "T-01",
                      "--resumen", "6/6 escenarios E2E verdes")
    cuerpo = next(o for o in plan["ops"] if o["tipo"] == "comentario")["cuerpo"]
    assert "6/6 escenarios E2E verdes" in cuerpo
    slug = os.path.basename(os.path.dirname(ledger))
    assert f"docs/roadmap/{slug}/testing/" in cuerpo


def test_qa_rojo_sin_worklog_ni_transicion(ledger):
    plan = _plan_json("--ledger", ledger, "--event", "qa-rojo", "--actor", "qa", "--task", "T-01",
                      "--resumen", "2/6 fallos")
    tipos = {o["tipo"] for o in plan["ops"]}
    assert tipos == {"etiqueta", "comentario"}


# ---------------------------------------------------------------- validaciones de uso

def test_actor_no_coincide_con_el_evento_exit_2(ledger):
    code, out, err = _run("--ledger", ledger, "--event", "implementado", "--actor", "reviewer", "--task", "T-01")
    assert code == 2 and "lo dispara `implementer`" in err


def test_tarea_inexistente_exit_2(ledger):
    code, out, err = _run("--ledger", ledger, "--event", "implementado", "--actor", "implementer", "--task", "T-99")
    assert code == 2 and "T-99" in err


def test_varias_tareas_sin_batch_exit_2(ledger):
    code, out, err = _run("--ledger", ledger, "--event", "implementado", "--actor", "implementer",
                          "--task", "T-01,T-02")
    assert code == 2 and "--batch" in err


def test_ledger_inexistente_exit_2(tmp_path):
    code, out, err = _run("--ledger", str(tmp_path / "no-existe.md"), "--event", "arrancar",
                          "--actor", "implementer", "--task", "T-01")
    assert code == 2


# ---------------------------------------------------------------- issueKey e idempotencia de estado

def test_issue_key_se_resuelve_del_state_y_viaja_al_worklog(ledger, tmp_path):
    state = tmp_path / "jira-state.json"
    state.write_text(json.dumps({"tasks": {"T-01": {"issueKey": "PROJ-59"}}}), encoding="utf-8")
    plan = _plan_json("--ledger", ledger, "--event", "implementado", "--actor", "implementer",
                      "--task", "T-01", "--state", str(state))
    assert plan["issueKey"] == "PROJ-59"
    assert plan["avisos"] == []
    wl = next(o for o in plan["ops"] if o["tipo"] == "worklog")
    assert "PROJ-59" in wl["comando"]


def test_sin_issue_mapeado_degrada_con_aviso_sin_bloquear(ledger, tmp_path):
    plan = _plan_json("--ledger", ledger, "--event", "implementado", "--actor", "implementer",
                      "--task", "T-01", "--state", str(tmp_path / "no-existe.json"))
    assert plan["issueKey"] is None
    assert any("vuelca el plan a Jira" in a for a in plan["avisos"])


def test_worklog_sin_issue_no_emite_comando_ejecutable(ledger, tmp_path):
    """`worklog.py` acepta `--issue "<issueKey>"` y devuelve exit 0, así que un comando con el
    placeholder PARECÍA listo y grababa estado bajo una clave inventada (T-fix1)."""
    plan = _plan_json("--ledger", ledger, "--event", "implementado", "--actor", "implementer",
                      "--task", "T-01", "--state", str(tmp_path / "no-existe.json"))
    wl = next(o for o in plan["ops"] if o["tipo"] == "worklog")
    assert "comando" not in wl, "sin issueKey no se emite comando"
    assert wl["requiereIssue"] is True and wl["pendiente"] == "issueKey"
    assert "jira-sync Paso 5" in wl["instruccion"]
    assert "<issueKey>" not in json.dumps(plan)


# ---------------------------------------------------------------- idempotencia del evento

def test_repetir_el_mismo_evento_no_publica_dos_veces(ledger):
    primero = _plan_json("--ledger", ledger, "--event", "implementado", "--actor", "implementer",
                         "--task", "T-01", "--issue", "PROJ-59")
    assert len(primero["ops"]) == 3 and primero["yaRealizado"] is False
    assert _confirmar(ledger, primero["claveIdempotencia"])[0] == 0
    segundo = _plan_json("--ledger", ledger, "--event", "implementado", "--actor", "implementer",
                         "--task", "T-01", "--issue", "PROJ-59")
    assert segundo["ops"] == [] and segundo["yaRealizado"] is True
    assert any("ya publicado" in a and "--force" in a for a in segundo["avisos"])
    # otro evento sobre la misma tarea NO está bloqueado: la clave incluye el evento
    otro = _plan_json("--ledger", ledger, "--event", "arrancar", "--actor", "implementer",
                      "--task", "T-01", "--issue", "PROJ-59")
    assert len(otro["ops"]) == 2


def test_force_repite_el_evento_a_proposito(ledger):
    _plan_json("--ledger", ledger, "--event", "implementado", "--actor", "implementer",
               "--task", "T-01", "--issue", "PROJ-59")
    forzado = _plan_json("--ledger", ledger, "--event", "implementado", "--actor", "implementer",
                         "--task", "T-01", "--issue", "PROJ-59", "--force")
    assert len(forzado["ops"]) == 3 and forzado["yaRealizado"] is False


def test_force_sobre_un_pendiente_conserva_el_aviso_de_reconciliar(ledger):
    """Un plan `pendiente` pudo llegar a Jira aunque nadie lo confirmara. `--force` salta la
    idempotencia, pero NO la duda: sin el aviso de buscar la referencia en el issue, forzar un
    pendiente cuyo comentario sí llegó publica un duplicado a ciegas."""
    primero = _plan_json("--ledger", ledger, "--event", "implementado", "--actor", "implementer",
                         "--task", "T-01", "--issue", "PROJ-59")
    clave = primero["claveIdempotencia"]
    forzado = _plan_json("--ledger", ledger, "--event", "implementado", "--actor", "implementer",
                         "--task", "T-01", "--issue", "PROJ-59", "--force")
    assert len(forzado["ops"]) == 3
    assert forzado["reintento"] is True
    assert any("no se confirmó" in a and clave in a for a in forzado["avisos"])


def test_force_sobre_un_publicado_avisa_de_que_sera_un_segundo_comentario(ledger):
    """`--force` sobre un evento con recibo es una decisión explícita de publicar OTRA vez; el plan
    lo dice con la fecha y el id del comentario ya publicado, para que no se confunda con un
    reintento de un envío fallido."""
    plan = _plan_json("--ledger", ledger, "--event", "implementado", "--actor", "implementer",
                      "--task", "T-01", "--issue", "PROJ-59")
    assert _confirmar(ledger, plan["claveIdempotencia"], "--comentario-id", "10042")[0] == 0
    forzado = _plan_json("--ledger", ledger, "--event", "implementado", "--actor", "implementer",
                         "--task", "T-01", "--issue", "PROJ-59", "--force")
    assert len(forzado["ops"]) == 3 and forzado["reintento"] is False
    assert any("ya publicado" in a and "10042" in a and "segundo comentario" in a
               for a in forzado["avisos"]), forzado["avisos"]


def test_pendiente_que_si_llego_se_reconcilia_con_confirmar_sin_republicar(ledger):
    """Camino de reconciliación completo: el reintento trae la referencia; si el comentario ya está
    en el issue, solo se confirma, y el evento queda publicado sin un segundo envío."""
    primero = _plan_json("--ledger", ledger, "--event", "implementado", "--actor", "implementer",
                         "--task", "T-01", "--issue", "PROJ-59")
    clave = primero["claveIdempotencia"]
    reintento = _plan_json("--ledger", ledger, "--event", "implementado", "--actor", "implementer",
                           "--task", "T-01", "--issue", "PROJ-59")
    assert reintento["reintento"] is True and reintento["confirmar"][reintento["confirmar"].index("--clave")+1] == clave
    assert _confirmar(ledger, clave, "--comentario-id", "10077")[0] == 0
    despues = _plan_json("--ledger", ledger, "--event", "implementado", "--actor", "implementer",
                         "--task", "T-01", "--issue", "PROJ-59")
    assert despues["ops"] == [] and despues["yaRealizado"] is True


def test_confirmar_con_estado_corrupto_es_error_y_no_lo_sobrescribe(ledger, tmp_path):
    """Confirmar sobre un estado ilegible no puede reescribirlo desde cero: se perderían el
    manifiesto (`T-XX → issueKey`) y los demás recibos."""
    state = tmp_path / "jira-state.json"
    state.write_text("{esto no es json", encoding="utf-8")
    code, out, err = _confirmar(ledger, "PROJ-59|implementado|T-01|-", "--state", str(state))
    assert code == 2
    assert "corrupto" in out + err
    assert state.read_text(encoding="utf-8") == "{esto no es json"


def _confirmar(ledger, clave, *extra):
    cwd = os.path.dirname(os.path.abspath(ledger))
    r = subprocess.run([sys.executable, SCRIPT, "confirmar", "--ledger", ledger, "--clave", clave,
                        "--json", *extra], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", cwd=cwd)
    return r.returncode, r.stdout, r.stderr


def test_un_plan_sin_confirmar_no_se_da_por_publicado(ledger):
    """El plan se anotaba como publicado AL GENERARSE: si la llamada a Jira fallaba, el evento
    quedaba como hecho y solo `--force` lo reintentaba (y `--force` duplica si sí había llegado).
    Ahora el plan queda `pendiente` y el reintento vuelve a traer las ops con la referencia que
    permite comprobar en Jira si el comentario ya está."""
    primero = _plan_json("--ledger", ledger, "--event", "implementado", "--actor", "implementer",
                         "--task", "T-01", "--issue", "PROJ-59")
    clave = primero["claveIdempotencia"]
    comentario = next(o for o in primero["ops"] if o["tipo"] == "comentario")
    assert clave in comentario["cuerpo"], "el comentario lleva su referencia para poder buscarlo"
    reintento = _plan_json("--ledger", ledger, "--event", "implementado", "--actor", "implementer",
                           "--task", "T-01", "--issue", "PROJ-59")
    assert len(reintento["ops"]) == 3 and reintento["yaRealizado"] is False
    assert reintento["reintento"] is True
    assert any("no se confirmó" in a and clave in a for a in reintento["avisos"])


def test_confirmar_cierra_el_evento_con_recibo(ledger):
    plan = _plan_json("--ledger", ledger, "--event", "implementado", "--actor", "implementer",
                      "--task", "T-01", "--issue", "PROJ-59")
    code, out, err = _confirmar(ledger, plan["claveIdempotencia"], "--comentario-id", "10042")
    assert code == 0, err
    recibo = json.loads(out)
    assert recibo["estado"] == "publicado" and recibo["comentarioId"] == "10042"
    state = json.load(open(os.path.join(os.path.dirname(ledger), ".claude", "jira-state.json"),
                           encoding="utf-8"))
    assert state["flow"][plan["claveIdempotencia"]]["comentarioId"] == "10042"
    segundo = _plan_json("--ledger", ledger, "--event", "implementado", "--actor", "implementer",
                         "--task", "T-01", "--issue", "PROJ-59")
    assert segundo["ops"] == [] and segundo["yaRealizado"] is True


def test_confirmar_una_clave_que_no_se_planifico_es_error_de_uso(ledger):
    code, out, err = _confirmar(ledger, "PROJ-59|implementado|T-01|-")
    assert code == 2
    assert "no hay ningún plan" in out + err


def test_estado_antiguo_sin_campo_estado_sigue_contando_como_publicado(ledger):
    """Compatibilidad: las entradas `flow` escritas antes del recibo solo tienen `fecha`."""
    p = os.path.join(os.path.dirname(ledger), ".claude", "jira-state.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"flow": {"PROJ-59|implementado|T-01|-": {"fecha": "2026-09-01"}}}, f)
    plan = _plan_json("--ledger", ledger, "--event", "implementado", "--actor", "implementer",
                      "--task", "T-01", "--issue", "PROJ-59")
    assert plan["ops"] == [] and plan["yaRealizado"] is True


def test_estado_corrupto_no_genera_ops_ni_lo_sobrescribe(ledger, tmp_path):
    """Antes degradaba con aviso y `_anotar_flujo` reescribía el estado desde `{}`, borrando el
    manifiesto (T-04 fix1, fila 5): ahora exit 2 con diagnóstico. El ciclo del ledger sigue; solo
    no se publica en Jira hasta reparar el manifiesto."""
    state = tmp_path / "jira-state.json"
    state.write_text("{esto no es json", encoding="utf-8")
    code, out, err = _run("--ledger", ledger, "--event", "implementado", "--actor", "implementer",
                          "--task", "T-01", "--issue", "PROJ-59", "--state", str(state), "--json")
    assert code == 2 and "corrupto" in out + err
    assert state.read_text(encoding="utf-8") == "{esto no es json"


def test_estado_con_bom_se_lee_igual_que_en_la_transaccion(ledger, tmp_path):
    """T-04, revisión intento 2, gap B1: un manifiesto con BOM es válido (PowerShell 5.1 lo añade al
    repararlo a mano, como pide el exit 2). `plan` y `confirmar` lo leen igual que la transacción
    (`utf-8-sig`): no es «ilegible o corrupto»."""
    state = tmp_path / "jira-state.json"
    state.write_bytes(codecs.BOM_UTF8 + json.dumps({"tasks": {}}).encode("utf-8"))
    code, out, err = _run("--ledger", ledger, "--event", "implementado", "--actor", "implementer",
                          "--task", "T-01", "--issue", "PROJ-59", "--state", str(state), "--json")
    assert code == 0, out + err
    assert "corrupto" not in out + err


def test_la_clave_de_idempotencia_distingue_intento_y_tareas(ledger):
    uno = _plan_json("--ledger", ledger, "--event", "gaps", "--actor", "reviewer", "--task", "T-01",
                     "--intento", "1", "--issue", "PROJ-59")
    assert uno["claveIdempotencia"] == "PROJ-59|gaps|T-01|1"
    lote = _plan_json("--ledger", ledger, "--event", "gaps", "--actor", "reviewer",
                      "--task", "T-01,T-02", "--batch", "--intento", "1")
    assert lote["claveIdempotencia"].endswith("|gaps|T-01,T-02|1")


# ---------------------------------------------------------------- opt-in: Jira apagado

def test_jira_desactivado_no_devuelve_ninguna_op(ledger, tmp_path):
    """Con `{"enabled": false}` el ciclo es idéntico pero no publica nada: antes devolvía 3 ops y el
    agente las ejecutaba en el Jira del equipo (T-fix1)."""
    (tmp_path / ".claude" / "jira.json").write_text('{"enabled": false}', encoding="utf-8")
    plan = _plan_json("--ledger", ledger, "--event", "implementado", "--actor", "implementer",
                      "--task", "T-01")
    assert plan["ops"] == [] and plan["jira"] == "desactivado"
    assert any("enabled" in a for a in plan["avisos"])


def test_sin_config_de_jira_tampoco_publica(ledger, tmp_path):
    """Opt-in que falla CERRADO: sin `.claude/jira.json` no hay nada que publicar."""
    os.remove(str(tmp_path / ".claude" / "jira.json"))
    plan = _plan_json("--ledger", ledger, "--event", "implementado", "--actor", "implementer",
                      "--task", "T-01")
    assert plan["ops"] == [] and plan["jira"] == "desactivado"


def test_root_resuelve_la_config_desde_otra_carpeta(ledger, tmp_path):
    """`--root` es la misma resolución que `worklog.py` (hacia arriba buscando `.claude/`), solo con
    el punto de partida explícito: desde un cwd ajeno, sin `--root` no hay opt-in y con él sí."""
    with tempfile.TemporaryDirectory() as ajeno:
        apagado = _plan_json("--ledger", ledger, "--event", "arrancar", "--actor", "implementer",
                             "--task", "T-01", cwd=ajeno)
        assert apagado["ops"] == [] and apagado["jira"] == "desactivado"
        plan = _plan_json("--ledger", ledger, "--event", "arrancar", "--actor", "implementer",
                          "--task", "T-01", "--root", str(tmp_path), cwd=ajeno)
        assert len(plan["ops"]) == 2 and plan["jira"] == "activado"


# ---------------------------------------------- M2b: dos secciones AJENAS del mismo intento (fix3, gap #21)

LEDGER_M2B = """---
tasks: demo-m2b
descripcion: Ninguna cabecera del intento 1 nombra T-04 (ninguna es su seccion PROPIA); DOS
  secciones lo citan solo como fila cruzada. `seleccionar_seccion` debe elegir la ULTIMA de esas
  ajenas (rama del gap #21 -- antes sin test dedicado, el docstring citaba FX2 por error: su
  cabecera SI lleva T-02/T-04).
estado: en-progreso
creado: 2026-09-19
actualizado: 2026-09-19
via: rapida
verificacion: obligatoria
generacion:
  fuente: estimado
---

# Checklist de Tareas — demo-m2b (via rapida)

## Fase 1

### T-01 — algo

- **Descripcion**: hacer la cosa A.
- **Estado**: completado
- **Archivos**: `app/a.py`
- **Verificacion**: `python3 -m pytest -q tests/test_a.py` -> 1 passed.

**Criterios de aceptacion**
- [x] hecho

## Revision de dos lentes — intento 1: Fase 1 (T-01) — 1 gap (primera ajena, mas antigua)

| # | Grado | Gap | Tarea | Correccion | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | gap cruzado antiguo | T-01/T-04 | corregido: ya resuelto | `test_a.py` |

## Fase 2

### T-02 — otra cosa

- **Descripcion**: hacer la cosa B.
- **Estado**: completado
- **Archivos**: `app/b.py`
- **Verificacion**: `python3 -m pytest -q tests/test_b.py` -> 1 passed.

**Criterios de aceptacion**
- [x] hecho

## Revision de dos lentes — intento 1: Fase 2 (T-02) — 1 gap (segunda ajena, la mas reciente)

| # | Grado | Gap | Tarea | Correccion | Evidencia |
|---|---|---|---|---|---|
| 1 | **Critical** | gap cruzado reciente | T-02/T-04 | pendiente | `test_b.py` |

## Fase 3

### T-04 — la tarea en cuestion

- **Descripcion**: hacer la cosa E.
- **Estado**: completado
- **Archivos**: `app/e.py`
- **Verificacion**: `python3 -m pytest -q tests/test_e.py` -> 1 passed.

**Criterios de aceptacion**
- [x] hecho
"""


@pytest.fixture
def ledger_m2b(tmp_path):
    (tmp_path / ".claude").mkdir(exist_ok=True)
    (tmp_path / ".claude" / "jira.json").write_text('{"enabled": true}', encoding="utf-8")
    p = tmp_path / "tasks.md"
    p.write_text(LEDGER_M2B, encoding="utf-8")
    return str(p)


def test_gaps_sin_seccion_propia_elige_la_ultima_seccion_ajena_no_la_primera(ledger_m2b):
    """(fix3, gap #21) Ninguna cabecera del intento 1 nombra T-04: dos secciones AJENAS la citan
    solo por fila. `seleccionar_seccion` debe traer la ULTIMA (Fase 2, gap Critical reciente), no
    la PRIMERA (Fase 1, gap Minor ya corregido) -- mata el mutante `ajenas[-1] -> ajenas[0]`."""
    plan = _plan_json("--ledger", ledger_m2b, "--event", "gaps", "--actor", "reviewer",
                      "--task", "T-04", "--intento", "1", "--json")
    comentario = next(o for o in plan["ops"] if o["tipo"] == "comentario")
    assert "gap cruzado reciente" in comentario["cuerpo"]
    assert "gap cruzado antiguo" not in comentario["cuerpo"]



# ------------------------------------- aceptacion sobre el ledger REAL (fix3, gap #22) ----------

# Copia literal fija del ledger real de knowledge-services (b22dcba): el vivo puede archivarse o renombrarse.
LEDGER_REAL_KNOWLEDGE_SERVICES = (
    Path(__file__).resolve().parents[3] / "tests" / "fixtures" / "ledger-copies" /
    "knowledge-services" / "tasks.md")


def test_aprobado_sobre_el_ledger_real_de_knowledge_services_concede_done(tmp_path):
    """(fix3, gap #22 -- arbitraje fix2 (4) exigia un test de aceptacion sobre el ledger REAL en
    ESTE fichero y no habia ninguno; solo docstrings). La iniciativa `knowledge-services` esta
    CERRADA (todos sus gaps `corregido:`): con la union de TODAS las secciones que citan la tarea
    (arbitraje fix3), ni T-04 (Fase 2) ni T-10 (Fase 4) tienen ninguna fila pendiente -- `aprobado`
    debe conceder Done con `--qa-verde` para las dos, sin que el intento mas alto de OTRA fase (u
    otra seccion del mismo intento) las bloquee."""
    d = tmp_path / "2026-09-15-knowledge-services"
    d.mkdir()
    ledger = d / "tasks.md"
    shutil.copyfile(LEDGER_REAL_KNOWLEDGE_SERVICES, ledger)
    (d / ".claude").mkdir()
    (d / ".claude" / "jira.json").write_text('{"enabled": true}', encoding="utf-8")

    for tarea in ("T-05", "T-08"):
        plan = _plan_json("--ledger", str(ledger), "--event", "aprobado", "--actor", "orquestador",
                          "--task", tarea, "--qa-verde", "--json")
        tipos = [o["tipo"] for o in plan["ops"]]
        assert "transicion" in tipos, f"{tarea}: {plan}"
        transicion = next(o for o in plan["ops"] if o["tipo"] == "transicion")
        assert transicion["objetivo_logico"] == "done"
    # auditoria-astra T-14: T-04 y T-10 cierran su último intento con un Important «corregido …
    # (T-NN-fixN)» que ninguna revisión posterior verificó. El writer (`reconcile`) ya no las
    # cerraba; con el lector único, Jira tampoco concede un Done nuevo (traza indeterminada).
    for tarea in ("T-04", "T-10"):
        code, out, err = _run("--ledger", str(ledger), "--event", "aprobado", "--actor", "orquestador",
                              "--task", tarea, "--qa-verde")
        assert code == 2 and "correccion en un fix sin revision posterior" in err, (tarea, err)


def test_gaps_sobre_el_ledger_real_de_knowledge_services_por_intento(tmp_path):
    """(fix3, gap #22) `--event gaps --task T-04` sobre las tres cabeceras reales de su Fase 2 --
    ninguna revienta ni devuelve `None`, y cada intento trae SU PROPIA tabla (no la de otra fase ni
    la de otro intento)."""
    d = tmp_path / "2026-09-15-knowledge-services"
    d.mkdir()
    ledger = d / "tasks.md"
    shutil.copyfile(LEDGER_REAL_KNOWLEDGE_SERVICES, ledger)
    (d / ".claude").mkdir()
    (d / ".claude" / "jira.json").write_text('{"enabled": true}', encoding="utf-8")

    for intento in ("1", "2", "3"):
        plan = _plan_json("--ledger", str(ledger), "--event", "gaps", "--actor", "reviewer",
                          "--task", "T-04", "--intento", intento, "--json")
        comentario = next(o for o in plan["ops"] if o["tipo"] == "comentario")
        assert f"intento {intento}" in comentario["cuerpo"]

    plan = _plan_json("--ledger", str(ledger), "--event", "gaps", "--actor", "reviewer",
                      "--task", "T-10", "--intento", "3", "--json")
    comentario = next(o for o in plan["ops"] if o["tipo"] == "comentario")
    assert "intento 3" in comentario["cuerpo"] and "T-10" in comentario["cuerpo"]



# ---------------------------------------------------------------- unidad: split de fila Markdown

def test_split_fila_md_respeta_pipes_dentro_de_backticks():
    fila = "| 6 | Minor | texto | T-02 | `a|b|c` regla | `evidencia:1` |"
    celdas = jf.split_fila_md(fila)
    assert celdas == ["6", "Minor", "texto", "T-02", "`a|b|c` regla", "`evidencia:1`"]


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))


# ---------------------------------------------------------------- T-14 (auditoria-astra)
# Registro estructurado de revisión y lector único: `aprobado` decide igual con y sin el kit.

def _ledger_lint_del_kit():
    ruta = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "agent-kits", "shared",
                        "ledger-lint.py")
    spec = importlib.util.spec_from_file_location("ledger_lint_t14", ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    assert hasattr(m, "render_registro"), "falta render_registro (T-14)"
    return m


def _ledger_con_registro(cabecera_prosa):
    ll = _ledger_lint_del_kit()
    registro = {"registro": "revision", "version": 1, "id": "R1:T-01,T-02", "intento": 1,
                "alcance": ["T-01", "T-02"],
                "lentes": {"A": "sin-hallazgos", "B": "hallazgos", "C": "no-aplica", "D": "no-aplica"},
                "hallazgos": [{"id": "H1", "grado": "Important", "reclasificado_desde": None, "origen": ["B"],
                               "tareas": ["T-02"], "estado": "pendiente", "gap": "El README no explica el 503",
                               "correccion": "", "evidencia": "README.md:4"}],
                "resultado": {"T-01": "limpia", "T-02": "con-hallazgos"},
                "seleccion": {"rango": "abc1234..HEAD", "C": {"marcada": False, "motivo": "sin motivos"},
                              "D": {"marcada": False, "motivo": "sin motivos"}}}
    return (LEDGER.split("## Revisión de dos lentes")[0]
            + f"## Revisión de dos lentes — intento 1: {cabecera_prosa} (T-01, T-02)\n\n"
            + "**Veredicto del plugin**: gaps (T-02)\n\n" + ll.render_registro(registro))


@pytest.mark.parametrize("cabecera_prosa", ["sin gaps", "0 Critical, 0 Important", "dos Critical"])
def test_aprobado_registro_estructurado_decide_por_el_json_con_y_sin_kit(tmp_path, monkeypatch, cabecera_prosa):
    texto = _ledger_con_registro(cabecera_prosa)
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude" / "jira.json").write_text('{"enabled": true}', encoding="utf-8")
    p = tmp_path / "tasks.md"
    p.write_text(texto, encoding="utf-8")
    base = ("--ledger", str(p), "--event", "aprobado", "--actor", "orquestador", "--qa-verde")
    assert [o["tipo"] for o in _plan_json(*base, "--task", "T-01")["ops"]] == ["etiqueta", "transicion", "comentario"]
    code, out, err = _run(*base, "--task", "T-02", "--json")
    assert code == 2 and "El README no explica el 503" in json.loads(out)["error"][0]
    sin_kit = _mod()
    monkeypatch.setattr(sin_kit, "_cargar_ledger_lint", lambda: None)
    assert sin_kit.evidencia_aprobado(texto, ["T-01"], qa_verde=True)[0] is not None
    assert sin_kit.evidencia_aprobado(texto, ["T-02"], qa_verde=True)[0] is None


@pytest.mark.parametrize("cabecera", ["tres Important", "3 Important", "Important: 3", "varios Important"])
def test_aprobado_indeterminada_por_recuento_en_palabras_y_se_despeja(ledger, tmp_path, monkeypatch, cabecera):
    incompleto = LEDGER.replace("(0 Critical, 2 Important, 1 Minor)", f"(0 Critical, {cabecera}, 1 Minor)")
    sin_cierre = incompleto.split("## Revisión de dos lentes — intento 2")[0]
    p = tmp_path / "tasks.md"
    p.write_text(sin_cierre, encoding="utf-8")
    code, out, err = _run("--ledger", str(p), "--event", "aprobado", "--actor", "orquestador",
                          "--task", "T-01", "--qa-verde")
    assert code == 2 and "la traza de revisión no permite aprobar" in err and "indeterminada" in err
    sin_kit = _mod()
    monkeypatch.setattr(sin_kit, "_cargar_ledger_lint", lambda: None)
    assert sin_kit.evidencia_aprobado(sin_cierre, ["T-01"], qa_verde=True)[0] is None
    p.write_text(incompleto, encoding="utf-8")            # la revisión posterior completa la despeja
    plan = _plan_json("--ledger", str(p), "--event", "aprobado", "--actor", "orquestador", "--task", "T-01",
                      "--qa-verde")
    assert [o["tipo"] for o in plan["ops"]] == ["etiqueta", "transicion", "comentario"]
    assert sin_kit.evidencia_aprobado(incompleto, ["T-01"], qa_verde=True)[0] is not None


# ---------------------------------------------------------------- alta idempotente (auditoria-astra T-04)
# Si Jira crea el issue pero la respuesta se pierde antes de guardar `issueKey`, reanudar el
# Paso 5 volvía a crearlo. Ahora la intención se anota ANTES del alta con una identidad buscable
# (label `ca-alta-…` + resumen) y una intención pendiente sin clave se reconcilia por JQL antes de
# repetir el alta. Sin red: el «Jira» de estos tests es el propio manifiesto y lo que se le pasa.

def _alta(ledger, *args, sub="alta"):
    cwd = os.path.dirname(os.path.abspath(ledger))
    r = subprocess.run([sys.executable, SCRIPT, sub, "--ledger", ledger, "--json", *args],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=cwd)
    return r.returncode, r.stdout, r.stderr


def _alta_json(ledger, *args, sub="alta"):
    code, out, err = _alta(ledger, *args, sub=sub)
    assert code == 0, f"exit {code}\n{out}\n{err}"
    return json.loads(out)


def _estado_alta(ledger):
    p = os.path.join(os.path.dirname(os.path.abspath(ledger)), ".claude", "jira-state.json")
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def _ops(plan, tipo):
    return [o for o in plan["ops"] if o["tipo"] == tipo]


def test_alta_registra_la_intencion_pendiente_antes_de_crear(ledger):
    plan = _alta_json(ledger, "--unidad", "T-01", "--fecha", "2026-12-08")
    assert plan["accion"] == "crear"
    [crear] = _ops(plan, "crear")
    intencion = _estado_alta(ledger)["tasks"]["T-01"]["alta"]
    assert intencion["estado"] == "pendiente" and intencion["fecha"] == "2026-12-08"
    assert intencion["etiqueta"].startswith("ca-alta-")
    assert intencion["resumen"] == crear["summary"] == "T-01 · Endpoint de health-check"
    slug = os.path.basename(os.path.dirname(os.path.abspath(ledger)))
    assert crear["labels"] == ["roadmap", slug, intencion["etiqueta"]]
    assert "issueKey" not in _estado_alta(ledger)["tasks"]["T-01"]


def test_intencion_pendiente_sin_clave_reconcilia_por_jql_y_no_crea(ledger):
    primero = _alta_json(ledger, "--unidad", "T-01")
    etiqueta = primero["etiquetaIdempotencia"]
    # Jira creó el issue pero la respuesta se perdió: no hay `alta-confirmar`.
    segundo = _alta_json(ledger, "--unidad", "T-01")
    assert segundo["accion"] == "reconciliar" and _ops(segundo, "crear") == []
    [buscar] = _ops(segundo, "buscar")
    assert f'labels = "{etiqueta}"' in buscar["jql"]
    assert buscar["resumen"] == "T-01 · Endpoint de health-check"
    assert segundo["etiquetaIdempotencia"] == etiqueta, "la identidad es estable entre ejecuciones"


def test_reconciliar_alta_adopta_la_clave_unica(ledger):
    _alta_json(ledger, "--unidad", "T-01")
    plan = _alta_json(ledger, "--unidad", "T-01", "--encontrados", "PROJ-77")
    assert plan["accion"] == "adoptada" and plan["issueKey"] == "PROJ-77" and plan["ops"] == []
    tarea = _estado_alta(ledger)["tasks"]["T-01"]
    assert tarea["issueKey"] == "PROJ-77" and "alta" not in tarea
    evento = _plan_json("--ledger", ledger, "--event", "arrancar", "--actor", "implementer", "--task", "T-01")
    assert evento["issueKey"] == "PROJ-77", "el ciclo de eventos resuelve la clave adoptada"


def test_reconciliar_alta_con_varias_coincidencias_pide_decision(ledger):
    _alta_json(ledger, "--unidad", "T-01")
    plan = _alta_json(ledger, "--unidad", "T-01", "--encontrados", "PROJ-77,PROJ-78")
    assert plan["accion"] == "decidir" and plan["requiereDecision"] is True
    assert plan["candidatos"] == ["PROJ-77", "PROJ-78"] and plan["ops"] == []
    tarea = _estado_alta(ledger)["tasks"]["T-01"]
    assert "issueKey" not in tarea and tarea["alta"]["estado"] == "pendiente"


def test_reconciliar_alta_sin_coincidencias_vuelve_a_crear_con_la_misma_identidad(ledger):
    primero = _alta_json(ledger, "--unidad", "T-01")
    assert _alta_json(ledger, "--unidad", "T-01", "--sin-coincidencias")["accion"] == "reconfirmar"
    p = os.path.join(os.path.dirname(ledger), ".claude", "jira-state.json")
    estado = _estado_alta(ledger)   # la segunda búsqueda llega tras la espera de indexación
    estado["tasks"]["T-01"]["alta"]["primeraBusquedaVacia"] = "2026-01-01T00:00:00Z"
    with open(p, "w", encoding="utf-8") as f:
        json.dump(estado, f)
    plan = _alta_json(ledger, "--unidad", "T-01", "--sin-coincidencias")
    assert plan["accion"] == "crear" and plan["reintento"] is True
    [crear] = _ops(plan, "crear")
    assert primero["etiquetaIdempotencia"] in crear["labels"]
    assert _estado_alta(ledger)["tasks"]["T-01"]["alta"]["intentos"] == 2


def test_reconciliar_alta_respuesta_perdida_no_duplica(ledger):
    """Recorrido completo: alta → respuesta perdida → reanudar → JQL encuentra el issue → se adopta.
    En todo el recorrido solo hay UN `crear`."""
    creados = 0
    for _ in range(3):
        plan = _alta_json(ledger, "--unidad", "T-01")
        creados += len(_ops(plan, "crear"))
        if plan["accion"] == "reconciliar":
            _alta_json(ledger, "--unidad", "T-01", "--encontrados", "PROJ-90")
    assert creados == 1
    assert plan["accion"] == "existe" and plan["issueKey"] == "PROJ-90"


def test_alta_confirmar_registra_la_clave_y_la_siguiente_alta_no_crea(ledger):
    _alta_json(ledger, "--unidad", "T-01")
    recibo = _alta_json(ledger, "--unidad", "T-01", "--issue", "PROJ-59", sub="alta-confirmar")
    assert recibo["issueKey"] == "PROJ-59"
    tarea = _estado_alta(ledger)["tasks"]["T-01"]
    assert tarea["issueKey"] == "PROJ-59" and "alta" not in tarea
    otra = _alta_json(ledger, "--unidad", "T-01")
    assert otra["accion"] == "existe" and otra["ops"] == []
    again = _alta_json(ledger, "--unidad", "T-01", "--issue", "PROJ-59", sub="alta-confirmar")
    assert again["issueKey"] == "PROJ-59", "confirmar dos veces la misma clave es idempotente"
    code, out, err = _alta(ledger, "--unidad", "T-01", "--issue", "PROJ-60", sub="alta-confirmar")
    assert code == 2 and "PROJ-59" in out + err


def test_alta_de_fase_usa_el_resumen_de_la_fase(tmp_path):
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude" / "jira.json").write_text('{"enabled": true}', encoding="utf-8")
    p = tmp_path / "tasks.md"
    p.write_text(LEDGER.replace("## Fase única", "## Fase 1 — Salud del servicio"), encoding="utf-8")
    plan = _alta_json(str(p), "--unidad", "fase-1")
    [crear] = _ops(plan, "crear")
    assert crear["summary"] == "Fase 1 · Salud del servicio"
    assert _estado_alta(str(p))["tasks"]["fase-1"]["alta"]["estado"] == "pendiente"
    code, out, err = _alta(str(p), "--unidad", "fase-9")
    assert code == 2 and "fase-9" in out + err


def test_alta_sin_poder_registrar_la_intencion_no_crea(ledger, tmp_path):
    estado_dir = tmp_path / "estado-es-un-directorio"
    estado_dir.mkdir()
    code, out, err = _alta(ledger, "--unidad", "T-01", "--state", str(estado_dir))
    assert code == 2, f"exit {code}\n{out}\n{err}"
    assert '"crear"' not in out and "intención" in out + err


def test_alta_con_estado_corrupto_no_crea_ni_lo_sobrescribe(ledger):
    p = os.path.join(os.path.dirname(ledger), ".claude", "jira-state.json")
    with open(p, "w", encoding="utf-8") as f:
        f.write("{roto")
    code, out, err = _alta(ledger, "--unidad", "T-01")
    assert code == 2 and "corrupto" in out + err and '"crear"' not in out
    with open(p, encoding="utf-8") as f:
        assert f.read() == "{roto"


def test_reconciliar_alta_sin_intencion_pendiente_es_error_de_uso(ledger):
    code, out, err = _alta(ledger, "--unidad", "T-01", "--encontrados", "PROJ-1")
    assert code == 2 and "intención" in out + err
    code, out, err = _alta(ledger, "--unidad", "T-01", "--issue", "PROJ-1", sub="alta-confirmar")
    assert code == 2 and "intención" in out + err


def test_alta_con_jira_desactivado_no_anota_intencion(ledger, tmp_path):
    (tmp_path / ".claude" / "jira.json").write_text('{"enabled": false}', encoding="utf-8")
    plan = _alta_json(ledger, "--unidad", "T-01")
    assert plan["jira"] == "desactivado" and plan["ops"] == []
    assert not (tmp_path / ".claude" / "jira-state.json").exists()


def test_alta_de_tarea_inexistente_es_error_de_uso(ledger):
    code, out, err = _alta(ledger, "--unidad", "T-99")
    assert code == 2 and "T-99" in out + err


# ------------------------------------------- alta: revisión de dos lentes, intento 1 (T-04 fix1)

def test_alta_redacta_el_resumen_enviado_y_guardado(tmp_path):
    """Fila 1: el título de la tarea viaja a Jira (`summary`) y al manifiesto (`resumen`); un secreto
    en él no puede salir en claro (constitución §4), igual que los comentarios de `plan`."""
    token = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude" / "jira.json").write_text('{"enabled": true}', encoding="utf-8")
    p = tmp_path / "tasks.md"
    p.write_text(LEDGER.replace("Endpoint de health-check", f"Rotar el token {token}"), encoding="utf-8")
    plan = _alta_json(str(p), "--unidad", "T-01")
    [crear] = _ops(plan, "crear")
    assert token not in crear["summary"] and crear["summary"].startswith("T-01 · Rotar el token")
    assert token not in plan["resumen"]
    estado = (tmp_path / ".claude" / "jira-state.json").read_text(encoding="utf-8")
    assert token not in estado
    reconciliar = _alta_json(str(p), "--unidad", "T-01")
    assert token not in json.dumps(reconciliar, ensure_ascii=False)


def _ledger_de_ocho(base):
    (base / ".claude").mkdir(exist_ok=True)
    (base / ".claude" / "jira.json").write_text('{"enabled": true}', encoding="utf-8")
    extra = "".join(f"### T-{n:02d} — Tarea {n}\n\n- **Estado**: borrador\n\n" for n in range(3, 9))
    marca = "## Revisión de dos lentes — intento 1"
    p = base / "tasks.md"
    p.write_text(LEDGER.replace(marca, extra + marca, 1), encoding="utf-8")
    return str(p)


def test_altas_en_paralelo_no_pierden_intenciones_ni_duplican(tmp_path):
    """Fila 2 (sonda `probe2.py`): la lectura-modificación-escritura del manifiesto iba sin cerrojo y
    dos `alta` simultáneas perdían una intención; luego la unidad volvía a dar `crear` (duplicado)."""
    import concurrent.futures as cf
    ids = [f"T-{n:02d}" for n in range(1, 9)]
    for ronda in range(4):
        base = tmp_path / f"r{ronda}"
        base.mkdir()
        ledger = _ledger_de_ocho(base)
        with cf.ThreadPoolExecutor(len(ids)) as ex:
            res = list(ex.map(lambda t: _alta(ledger, "--unidad", t), ids))
        assert all(c == 0 for c, _o, _e in res), res
        tareas = _estado_alta(ledger)["tasks"]
        perdidas = [t for t in ids if (tareas.get(t) or {}).get("alta", {}).get("estado") != "pendiente"]
        assert perdidas == [], f"ronda {ronda}: intenciones perdidas {perdidas}"
        # la misma unidad en paralelo, ya con intención: nadie vuelve a crear, todos reconcilian
        with cf.ThreadPoolExecutor(6) as ex:
            misma = list(ex.map(lambda _: _alta(ledger, "--unidad", "T-01"), range(6)))
        acciones = [json.loads(o)["accion"] for c, o, _e in misma if c == 0]
        assert acciones == ["reconciliar"] * 6, misma


def test_altas_simultaneas_de_una_unidad_nueva_dan_un_solo_crear(tmp_path):
    """Fila 2: sin cerrojo, varias `alta` simultáneas de la MISMA unidad sin intención podían leer
    todas «sin intención» y devolver varios `crear` (un issue por proceso)."""
    import concurrent.futures as cf
    for ronda in range(3):
        base = tmp_path / f"u{ronda}"
        base.mkdir()
        ledger = _ledger_de_ocho(base)
        with cf.ThreadPoolExecutor(6) as ex:
            res = list(ex.map(lambda _: _alta(ledger, "--unidad", "T-05"), range(6)))
        acciones = [json.loads(o)["accion"] for c, o, _e in res if c == 0]
        assert len(acciones) == 6 and acciones.count("crear") == 1, res


def test_reconciliar_la_label_manda_y_el_resumen_solo_informa(ledger):
    """Fila 3: la op pedía pasar solo las claves «cuyo resumen casa»; si el issue se renombró en
    Jira, el agente lo descartaba y duplicaba. Manda la label: se pasan TODAS las claves."""
    _alta_json(ledger, "--unidad", "T-01")
    [buscar] = _ops(_alta_json(ledger, "--unidad", "T-01"), "buscar")
    assert "casa" not in buscar["instruccion"]
    assert "todas" in buscar["instruccion"] and "informativo" in buscar["instruccion"]
    ref = Path(HERE).parent / "references" / "create-and-writeback.md"
    texto = ref.read_text(encoding="utf-8")
    assert "manda la label" in texto and "solo informativo" in texto


def test_sin_coincidencias_exige_una_segunda_busqueda_tras_la_espera_de_indexacion(ledger):
    """Fila 4: justo tras un timeout, la búsqueda de Jira puede no ver aún el issue recién creado.
    Una búsqueda vacía no basta: hace falta otra tras la espera de indexación antes de recrear."""
    _alta_json(ledger, "--unidad", "T-01")
    primera = _alta_json(ledger, "--unidad", "T-01", "--sin-coincidencias")
    assert primera["accion"] == "reconfirmar" and _ops(primera, "crear") == []
    [buscar] = _ops(primera, "buscar")
    assert 0 < buscar["esperarSegundos"] <= 120 and "indexa" in buscar["instruccion"]
    intencion = _estado_alta(ledger)["tasks"]["T-01"]["alta"]
    assert intencion["estado"] == "pendiente" and intencion.get("primeraBusquedaVacia")
    pronto = _alta_json(ledger, "--unidad", "T-01", "--sin-coincidencias")
    assert pronto["accion"] == "reconfirmar" and _ops(pronto, "crear") == [], "antes de la espera no se recrea"
    p = os.path.join(os.path.dirname(ledger), ".claude", "jira-state.json")
    estado = _estado_alta(ledger)
    estado["tasks"]["T-01"]["alta"]["primeraBusquedaVacia"] = "2026-01-01T00:00:00Z"
    with open(p, "w", encoding="utf-8") as f:
        json.dump(estado, f)
    tras = _alta_json(ledger, "--unidad", "T-01", "--sin-coincidencias")
    assert tras["accion"] == "crear" and tras["reintento"] is True
    assert "primeraBusquedaVacia" not in _estado_alta(ledger)["tasks"]["T-01"]["alta"]
    ref = Path(HERE).parent / "references" / "create-and-writeback.md"
    assert "indexa" in ref.read_text(encoding="utf-8")


def test_encontrados_tras_una_busqueda_vacia_adopta_la_clave(ledger):
    """Fila 4: la segunda búsqueda (tras la espera) SÍ encuentra el issue: se adopta, no se crea."""
    _alta_json(ledger, "--unidad", "T-01")
    _alta_json(ledger, "--unidad", "T-01", "--sin-coincidencias")
    plan = _alta_json(ledger, "--unidad", "T-01", "--encontrados", "PROJ-7")
    assert plan["accion"] == "adoptada" and _estado_alta(ledger)["tasks"]["T-01"]["issueKey"] == "PROJ-7"


def test_plan_con_estado_corrupto_es_error_y_no_lo_reescribe(ledger):
    """Fila 5: `plan` leía un estado corrupto como `{}` y lo reescribía, borrando intenciones e
    `issueKey`. Ahora lo rechaza con diagnóstico (exit 2) y no lo toca."""
    p = os.path.join(os.path.dirname(ledger), ".claude", "jira-state.json")
    roto = '{"tasks": {"T-01": {"issueKey": "PROJ-1"'
    with open(p, "w", encoding="utf-8") as f:
        f.write(roto)
    code, out, err = _run("--ledger", ledger, "--event", "implementado", "--actor", "implementer",
                          "--task", "T-01", "--json")
    assert code == 2, f"exit {code}\n{out}\n{err}"
    assert "corrupto" in out + err and '"comentario"' not in out
    with open(p, encoding="utf-8") as f:
        assert f.read() == roto


def test_anotar_flujo_escribe_de_forma_atomica(tmp_path, monkeypatch):
    """Fila 5: un fallo al publicar la escritura deja el estado anterior intacto y sin temporales."""
    state = tmp_path / "jira-state.json"
    previo = '{"tasks": {"T-01": {"issueKey": "PROJ-1"}}}'
    state.write_text(previo, encoding="utf-8")

    def falla(*_a, **_k):
        raise OSError("disco lleno a mitad")
    monkeypatch.setattr(os, "replace", falla)
    aviso = jf._anotar_flujo(str(state), "PROJ-1|implementado|T-01|-", {"estado": "pendiente"})
    assert aviso
    assert state.read_text(encoding="utf-8") == previo
    assert sorted(x.name for x in tmp_path.iterdir() if x.is_file()) == ["jira-state.json"]


def test_etiqueta_del_manifiesto_invalida_no_entra_en_la_jql_ni_en_las_labels(ledger):
    """Fila 6: la `etiqueta` guardada se usaba sin validar en la JQL y en las labels."""
    _alta_json(ledger, "--unidad", "T-01")
    p = os.path.join(os.path.dirname(ledger), ".claude", "jira-state.json")
    estado = _estado_alta(ledger)
    estado["tasks"]["T-01"]["alta"]["etiqueta"] = 'x" OR project = OTRO OR labels = "y'
    with open(p, "w", encoding="utf-8") as f:
        json.dump(estado, f)
    for extra in ((), ("--sin-coincidencias",)):
        code, out, err = _alta(ledger, "--unidad", "T-01", *extra)
        assert code == 2, f"exit {code}\n{out}\n{err}"
        assert "etiqueta" in out + err and '"jql"' not in out and '"labels"' not in out


def test_una_fase_con_cero_a_la_izquierda_es_la_misma_unidad(tmp_path):
    """Fila 7: `fase-1` y `fase-01` daban dos labels y dos issues para la misma fase."""
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude" / "jira.json").write_text('{"enabled": true}', encoding="utf-8")
    p = tmp_path / "tasks.md"
    p.write_text(LEDGER.replace("## Fase única", "## Fase 1 — Salud"), encoding="utf-8")
    uno = _alta_json(str(p), "--unidad", "fase-1")
    otro = _alta_json(str(p), "--unidad", "fase-01")
    assert uno["accion"] == "crear" and otro["accion"] == "reconciliar"
    assert otro["unidad"] == "fase-1" and otro["etiquetaIdempotencia"] == uno["etiquetaIdempotencia"]
    assert list(_estado_alta(str(p))["tasks"]) == ["fase-1"]


def test_issue_borrado_en_jira_se_recrea_de_forma_explicita(ledger):
    """Fila 8: si el issue mapeado se borró en Jira no había salida (`existe` sin rama «no existe»
    y `--sin-coincidencias` rechazado). `--no-existe KEY` lo declara y vuelve a `crear`."""
    primero = _alta_json(ledger, "--unidad", "T-01")
    _alta_json(ledger, "--unidad", "T-01", "--issue", "PROJ-1", sub="alta-confirmar")
    existe = _alta_json(ledger, "--unidad", "T-01")
    assert existe["accion"] == "existe" and any("--no-existe" in a for a in existe["avisos"])
    code, out, err = _alta(ledger, "--unidad", "T-01", "--no-existe", "PROJ-2")
    assert code == 2 and "PROJ-1" in out + err, "solo se retira la clave que de verdad está mapeada"
    plan = _alta_json(ledger, "--unidad", "T-01", "--no-existe", "PROJ-1")
    assert plan["accion"] == "crear"
    [crear] = _ops(plan, "crear")
    assert primero["etiquetaIdempotencia"] in crear["labels"]
    tarea = _estado_alta(ledger)["tasks"]["T-01"]
    assert "issueKey" not in tarea and tarea["alta"]["estado"] == "pendiente"
    assert tarea["borrados"] == ["PROJ-1"]
    code, out, err = _alta(ledger, "--unidad", "T-02", "--no-existe", "PROJ-9")
    assert code == 2, "sin clave mapeada no hay nada que declarar borrado"


def test_la_referencia_documenta_los_campos_del_alta_y_el_404_sin_permiso():
    """T-04, revisión intento 2, gaps A1 y B2: el esquema del manifiesto nombra `primeraBusquedaVacia`
    y `borrados` (quien lo repara a mano sabe qué controla la espera), y la referencia avisa de que un
    404 también puede ser falta de permiso: antes de `--no-existe` hay que confirmarlo."""
    refs = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "references")
    with open(os.path.join(refs, "config.md"), encoding="utf-8") as f:
        config = f.read()
    assert "primeraBusquedaVacia" in config and "borrados" in config
    with open(os.path.join(refs, "create-and-writeback.md"), encoding="utf-8") as f:
        alta = " ".join(f.read().split())
    assert "sin permiso" in alta and "--no-existe" in alta
