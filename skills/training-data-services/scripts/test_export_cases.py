#!/usr/bin/env python3
"""Tests de `export-cases.py`: exportación a posteriori de casos cerrados (plugin-audit-2 T-32).

Fixtures sintéticas en `fixtures/` (un ledger cerrado, uno abierto, una transcripción por runtime y
un `usage-state.json` con las ventanas medidas). Ningún dato real ni ruta de usuario.
"""
import contextlib
import datetime
import importlib.util
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "export-cases.py")
FIX = os.path.join(HERE, "fixtures")


def _load():
    spec = importlib.util.spec_from_file_location("tds_export_cases", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def ec():
    return _load()


def _ms(iso):
    return round(datetime.datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp() * 1000)


def _proyecto(tmp_path, monkeypatch, runtimes=("claude", "codex", "opencode")):
    """Proyecto con `docs/roadmap/2026-10-01-demo` cerrado, una iniciativa abierta y, por cada runtime
    pedido, su fuente local en un HOME sintético."""
    root = tmp_path / "proj"
    for carpeta, fichero in (("2026-10-01-demo", "ledger-closed.md"), ("2026-10-02-abierta", "ledger-open.md")):
        d = root / "docs" / "roadmap" / carpeta
        d.mkdir(parents=True)
        shutil.copyfile(os.path.join(FIX, fichero), d / "tasks.md")
    (root / ".claude").mkdir()
    shutil.copyfile(os.path.join(FIX, "usage-state.json"), root / ".claude" / "usage-state.json")
    home = tmp_path / "home"
    home.mkdir()
    for var in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(var, str(home))
    monkeypatch.setenv("CODEX_HOME", str(home / ".codex"))
    monkeypatch.setenv("XDG_DATA_HOME", str(home / ".local" / "share"))
    proyecto = os.path.abspath(str(root))
    if "claude" in runtimes:
        d = home / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", proyecto)
        d.mkdir(parents=True)
        shutil.copyfile(os.path.join(FIX, "claude-session.jsonl"), d / "sesion.jsonl")
    if "codex" in runtimes:
        d = home / ".codex" / "sessions" / "2026" / "10" / "01"
        d.mkdir(parents=True)
        with open(os.path.join(FIX, "codex-rollout.jsonl"), encoding="utf-8") as f:
            texto = f.read().replace("{{PROJECT}}", json.dumps(proyecto)[1:-1])
        (d / "rollout-2026-10-01T10-00-00-s1.jsonl").write_text(texto, encoding="utf-8")
    if "opencode" in runtimes:
        d = home / ".local" / "share" / "opencode"
        d.mkdir(parents=True)
        with open(os.path.join(FIX, "opencode-messages.json"), encoding="utf-8") as f:
            datos = json.load(f)
        with sqlite3.connect(d / "opencode.db") as db:
            db.execute("CREATE TABLE session_v2 (id TEXT PRIMARY KEY, directory TEXT)")
            db.execute("CREATE TABLE session_message (id INTEGER PRIMARY KEY, session_id TEXT, type TEXT, data TEXT)")
            for s in datos["sessions"]:
                directorio = s["directory"].replace("{{PROJECT}}", proyecto).replace("{{OTHER}}", str(tmp_path / "otro"))
                db.execute("INSERT INTO session_v2 VALUES (?, ?)", (s["id"], directorio))
            for m in datos["messages"]:
                data = dict(m["data"], time={"created": _ms(m["data"]["time"]["created"])})
                db.execute("INSERT INTO session_message (session_id, type, data) VALUES (?, ?, ?)",
                           (m["session_id"], m["type"], json.dumps(data)))
        db.close()
    return root, home


def _run(*args, env=None):
    return subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True,
                          encoding="utf-8", env=env)


def _casos(ruta):
    with open(ruta, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def _por_tarea(casos):
    return {c["tarea"]: c for c in casos}


# ------------------------------------------------------------------ determinismo y destino

def test_two_exports_of_the_same_project_are_byte_identical(tmp_path, monkeypatch):
    root, _home = _proyecto(tmp_path, monkeypatch)
    a, b = tmp_path / "a.jsonl", tmp_path / "b.jsonl"
    for destino in (a, b):
        r = _run("--project-root", str(root), "--out", str(destino), env=dict(os.environ))
        assert r.returncode == 0, r.stderr
    assert a.read_bytes() == b.read_bytes()
    assert a.read_bytes().count(b"\n") == 4


def test_an_existing_destination_is_never_overwritten(tmp_path, monkeypatch):
    root, _home = _proyecto(tmp_path, monkeypatch)
    destino = tmp_path / "casos.jsonl"
    destino.write_bytes(b"ajeno\n")
    r = _run("--project-root", str(root), "--out", str(destino), env=dict(os.environ))
    assert r.returncode == 1
    assert "existe" in r.stderr
    assert destino.read_bytes() == b"ajeno\n"


def test_only_closed_tasks_of_closed_initiatives_are_exported(tmp_path, monkeypatch, ec):
    root, _home = _proyecto(tmp_path, monkeypatch)
    casos = ec.casos(str(root))
    assert [c["case_id"] for c in casos] == ["demo/T-01", "demo/T-02", "demo/T-03", "demo/T-04"]
    t1 = casos[0]
    assert t1["titulo"] == "Parser de fechas"
    assert t1["brief"]["criterios"] == ["Una fecha con zona se normaliza a UTC.",
                                        "Una fecha inválida da error con el texto recibido."]
    assert "src/fechas.py" in t1["brief"]["archivos"]
    assert t1["brief"]["verificacion"] == ["`pytest -q -k fechas` → verde"]


def test_secrets_in_the_ledger_are_redacted_in_the_export(tmp_path, monkeypatch, ec):
    root, _home = _proyecto(tmp_path, monkeypatch)
    destino = tmp_path / "casos.jsonl"
    ec.exportar(str(root), str(destino))
    texto = destino.read_text(encoding="utf-8")
    assert "abc123def456ghi789" not in texto
    assert "[secreto redactado]" in texto


def test_review_verdicts_of_the_task_are_exported(tmp_path, monkeypatch, ec):
    root, _home = _proyecto(tmp_path, monkeypatch)
    casos = _por_tarea(ec.casos(str(root)))
    [v1] = casos["T-01"]["veredictos"]
    assert v1["intento"] == 1
    assert v1["gaps"] == [{"grado": "Important", "gap": "La zona horaria negativa se pierde", "estado": "corregido"}]
    [v2] = casos["T-02"]["veredictos"]
    assert v2["gaps"][0]["estado"] == "rebatido"
    assert casos["T-03"]["veredictos"] == []


# ------------------------------------------------------------------ Gold

def test_a_gold_entry_with_the_current_hash_marks_the_case_approved(tmp_path, monkeypatch, ec):
    root, _home = _proyecto(tmp_path, monkeypatch)
    t1 = ec.casos(str(root))[0]
    gold = tmp_path / "gold.jsonl"
    gold.write_text(json.dumps({"case_id": "demo/T-01", "content_hash": t1["content_hash"],
                                "trayectoria_hash": t1["trayectoria_hash"],
                                "approved_by": "revisora", "approved_at": "2026-10-03"}) + "\n", encoding="utf-8")
    destino = tmp_path / "casos.jsonl"
    ec.exportar(str(root), str(destino), gold=str(gold))
    casos = _por_tarea(_casos(destino))
    assert casos["T-01"]["validation"] == {"status": "approved", "approved_by": "revisora", "approved_at": "2026-10-03"}
    assert casos["T-02"]["validation"] == {"status": "pending"}


def test_a_gold_entry_with_a_stale_hash_leaves_the_case_pending(tmp_path, monkeypatch, ec):
    root, _home = _proyecto(tmp_path, monkeypatch)
    gold = tmp_path / "gold.jsonl"
    gold.write_text(json.dumps({"case_id": "demo/T-01", "content_hash": "0" * 64,
                                "approved_by": "revisora", "approved_at": "2026-10-03"}) + "\n", encoding="utf-8")
    destino = tmp_path / "casos.jsonl"
    ec.exportar(str(root), str(destino), gold=str(gold))
    assert _por_tarea(_casos(destino))["T-01"]["validation"] == {"status": "pending"}


def test_the_content_hash_does_not_depend_on_the_gold_file(tmp_path, monkeypatch, ec):
    root, _home = _proyecto(tmp_path, monkeypatch)
    sin = ec.casos(str(root))[0]["content_hash"]
    gold = tmp_path / "gold.jsonl"
    gold.write_text(json.dumps({"case_id": "demo/T-01", "content_hash": sin, "approved_by": "x",
                                "approved_at": "2026-10-03"}) + "\n", encoding="utf-8")
    assert ec.casos(str(root), gold=str(gold))[0]["content_hash"] == sin


# ------------------------------------------------------------------ trayectoria por runtime

def _sin_conversacion(caso):
    texto = json.dumps(caso, ensure_ascii=False)
    assert "SECRET-REASONING" not in texto and "RAW-CONVERSATION" not in texto, texto


def test_claude_trajectory_keeps_steps_and_tools_without_reasoning_or_text(tmp_path, monkeypatch, ec):
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=("claude",))
    t1 = _por_tarea(ec.casos(str(root)))["T-01"]
    _sin_conversacion(t1)
    [ventana] = t1["trayectoria"]
    assert ventana["runtime"] == "claude" and ventana["ventana"] == "T-01"
    assert ventana["pasos"] == [
        {"rol": "user", "tipo": "texto"},
        {"rol": "assistant", "tipo": "texto"},
        {"rol": "assistant", "tipo": "herramienta", "herramienta": "Read"},
        {"rol": "tool", "tipo": "resultado"},
        {"rol": "assistant", "tipo": "herramienta", "herramienta": "Edit"},
    ]


def test_codex_trajectory_reads_its_rollout_without_reasoning(tmp_path, monkeypatch, ec):
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=("codex",))
    t2 = _por_tarea(ec.casos(str(root)))["T-02"]
    _sin_conversacion(t2)
    [ventana] = t2["trayectoria"]
    assert ventana["runtime"] == "codex"
    assert ventana["pasos"] == [
        {"rol": "user", "tipo": "texto"},
        {"rol": "assistant", "tipo": "herramienta", "herramienta": "shell"},
        {"rol": "tool", "tipo": "resultado"},
        {"rol": "assistant", "tipo": "herramienta", "herramienta": "apply_patch"},
        {"rol": "tool", "tipo": "resultado"},
        {"rol": "assistant", "tipo": "texto"},
    ]


def test_opencode_trajectory_reads_its_database_without_reasoning(tmp_path, monkeypatch, ec):
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=("opencode",))
    t3 = _por_tarea(ec.casos(str(root)))["T-03"]
    _sin_conversacion(t3)
    [ventana] = t3["trayectoria"]
    assert ventana["runtime"] == "opencode"
    assert ventana["pasos"] == [
        {"rol": "user", "tipo": "texto"},
        {"rol": "assistant", "tipo": "herramienta", "herramienta": "read"},
        {"rol": "assistant", "tipo": "texto"},
    ]


def test_a_case_without_a_readable_source_has_no_trajectory_and_a_reason(tmp_path, monkeypatch):
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=())
    destino = tmp_path / "casos.jsonl"
    r = _run("--project-root", str(root), "--out", str(destino), env=dict(os.environ))
    assert r.returncode == 0, r.stderr
    casos = _por_tarea(_casos(destino))
    for tarea in ("T-01", "T-02", "T-03"):
        assert casos[tarea]["trayectoria"] is None
        assert "no disponible" in casos[tarea]["trayectoria_motivo"], casos[tarea]
    assert casos["T-04"]["trayectoria"] is None
    assert "sin ventana medida" in casos["T-04"]["trayectoria_motivo"]


def test_the_transcript_dir_recorded_in_the_state_is_not_followed(tmp_path, monkeypatch, ec):
    root, home = _proyecto(tmp_path, monkeypatch, runtimes=())
    ajeno = tmp_path / "ajeno"
    ajeno.mkdir()
    shutil.copyfile(os.path.join(FIX, "claude-session.jsonl"), ajeno / "sesion.jsonl")
    estado = json.loads((root / ".claude" / "usage-state.json").read_text(encoding="utf-8"))
    estado["demo/T-01"]["transcriptDir"] = str(ajeno)
    (root / ".claude" / "usage-state.json").write_text(json.dumps(estado), encoding="utf-8")
    assert _por_tarea(ec.casos(str(root)))["T-01"]["trayectoria"] is None


def test_a_symlinked_transcript_is_not_followed(tmp_path, monkeypatch, ec):
    root, home = _proyecto(tmp_path, monkeypatch, runtimes=())
    d = home / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", os.path.abspath(str(root)))
    d.mkdir(parents=True)
    fuera = tmp_path / "fuera.jsonl"
    shutil.copyfile(os.path.join(FIX, "claude-session.jsonl"), fuera)
    try:
        os.symlink(fuera, d / "sesion.jsonl")
    except (OSError, NotImplementedError):
        pytest.skip("sin permiso para crear enlaces simbólicos")
    [ventana] = _por_tarea(ec.casos(str(root)))["T-01"]["trayectoria"]
    assert ventana["pasos"] == [] and ventana["motivo"]


# ------------------------------------------------------------------ diff (referencia acotada)

def _git(root, *args):
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


def _version_git():
    try:
        salida = subprocess.run(["git", "version"], capture_output=True, text=True).stdout
    except OSError:
        return None
    m = re.search(r"(\d+)\.(\d+)", salida)
    return (int(m[1]), int(m[2])) if m else None


def _exige_git():
    """Salta (con motivo) sin git o con git < 2.40: ahí el exportador da `diff: null` por diseño."""
    if shutil.which("git") is None:
        pytest.skip("sin git")
    version = _version_git()
    if version is None or version < (2, 40):
        pytest.skip(f"git {version} < 2.40: el exportador no cuenta cifras (requiere --attr-source)")


def test_the_diff_references_the_task_commits_with_their_size(tmp_path, monkeypatch, ec):
    _exige_git()
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=())
    _git(root, "init", "-q")
    for k, v in (("user.name", "t"), ("user.email", "t@example.invalid"), ("commit.gpgsign", "false")):
        _git(root, "config", k, v)
    (root / "fechas.py").write_text("a = 1\nb = 2\n", encoding="utf-8")
    _git(root, "add", "fechas.py")
    _git(root, "commit", "-q", "-m", "T-01 (demo): parser de fechas")
    (root / "config.py").write_text("c = 3\n", encoding="utf-8")
    _git(root, "add", "config.py")
    _git(root, "commit", "-q", "-m", "T-01, T-02 (otra): no es de esta iniciativa")
    (root / "informe.py").write_text("d = 4\n", encoding="utf-8")
    _git(root, "add", "informe.py")
    _git(root, "commit", "-q", "-m", "feat(demo): lector e informe (T-02..T-03)")
    casos = _por_tarea(ec.casos(str(root)))
    [commit] = casos["T-01"]["diff"]["commits"]
    assert commit["asunto"] == "T-01 (demo): parser de fechas"
    assert (commit["ficheros"], commit["inserciones"], commit["borrados"]) == (1, 2, 0)
    assert re.fullmatch(r"[0-9a-f]{40}", commit["sha"])
    for tarea in ("T-02", "T-03"):
        assert [c["asunto"] for c in casos[tarea]["diff"]["commits"]] == ["feat(demo): lector e informe (T-02..T-03)"]
    assert casos["T-04"]["diff"] == {"commits": []}


def test_without_git_the_case_keeps_no_diff_and_says_why(tmp_path, monkeypatch, ec):
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=())
    monkeypatch.setattr(ec.shutil, "which", lambda _nombre: None)
    t1 = ec.casos(str(root))[0]
    assert t1["diff"] is None and "git" in t1["diff_motivo"]


def test_a_missing_gold_file_is_a_usage_error(tmp_path, monkeypatch):
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=())
    r = _run("--project-root", str(root), "--out", str(tmp_path / "x.jsonl"),
             "--gold", str(tmp_path / "no-existe.jsonl"), env=dict(os.environ))
    assert r.returncode == 2
    assert "gold" in r.stderr and "no-existe.jsonl" in r.stderr
    assert not (tmp_path / "x.jsonl").exists()


# ------------------------------------------------------------------ independencia de quién y dónde exporta

def _env(home, usuario):
    env = dict(os.environ)
    for var in ("HOME", "USERPROFILE"):
        env[var] = str(home)
    for var in ("USER", "USERNAME", "LOGNAME", "LNAME"):
        env[var] = usuario
    env["CODEX_HOME"] = str(home / ".codex")
    env["XDG_DATA_HOME"] = str(home / ".local" / "share")
    return env


def test_the_export_does_not_depend_on_the_account_or_home_of_whoever_runs_it(tmp_path, monkeypatch):
    root, home = _proyecto(tmp_path, monkeypatch)
    otro_home = tmp_path / "otro-home"
    shutil.copytree(home, otro_home)
    a, b = tmp_path / "a.jsonl", tmp_path / "b.jsonl"
    # «fechas» y «config» son palabras del ledger: el nombre de la cuenta nunca se sustituye en el texto
    for destino, h, usuario in ((a, home, "fechas"), (b, otro_home, "config")):
        r = _run("--project-root", str(root), "--out", str(destino), env=_env(h, usuario))
        assert r.returncode == 0, r.stderr
    assert a.read_bytes() == b.read_bytes()
    assert _por_tarea(_casos(a))["T-01"]["titulo"] == "Parser de fechas"
    assert "<usuario>" not in a.read_text(encoding="utf-8")


def test_the_trajectory_is_outside_the_content_hash_so_gold_survives_another_machine(tmp_path, monkeypatch, ec):
    root, home = _proyecto(tmp_path, monkeypatch, runtimes=("claude",))
    con = _por_tarea(ec.casos(str(root)))["T-01"]
    assert con["trayectoria"]
    gold = tmp_path / "gold.jsonl"
    gold.write_text(json.dumps({"case_id": "demo/T-01", "content_hash": con["content_hash"],
                                "approved_by": "revisora", "approved_at": "2026-10-03"}) + "\n", encoding="utf-8")
    shutil.rmtree(home / ".claude")      # otra máquina: la transcripción local no existe
    sin = _por_tarea(ec.casos(str(root), gold=str(gold)))["T-01"]
    assert sin["trayectoria"] is None
    assert sin["content_hash"] == con["content_hash"]
    assert sin["validation"]["status"] == "approved"


# ------------------------------------------------------------------ trayectoria perdida o parcial

def _estado(root, cambios):
    ruta = root / ".claude" / "usage-state.json"
    estado = json.loads(ruta.read_text(encoding="utf-8"))
    estado.update(cambios)
    ruta.write_text(json.dumps(estado), encoding="utf-8")


def test_an_unreadable_window_keeps_its_reason_when_another_window_is_read(tmp_path, monkeypatch, ec):
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=("claude",))
    _estado(root, {"demo/T-01-fix1": {"version": 2, "inicio": "2026-10-01T10:11:00Z",
                                      "ultimoCierre": "2026-10-01T10:12:00Z", "runtime": "codex"}})
    t1 = _por_tarea(ec.casos(str(root)))["T-01"]
    leida, perdida = t1["trayectoria"]
    assert leida["ventana"] == "T-01" and len(leida["pasos"]) == 5 and "motivo" not in leida
    assert perdida["ventana"] == "T-01-fix1" and perdida["runtime"] == "codex"
    assert perdida["pasos"] is None and perdida["motivo"]
    assert "1 de 2" in t1["trayectoria_motivo"]


def test_a_deleted_transcript_with_its_folder_present_is_not_an_empty_valid_trajectory(tmp_path, monkeypatch, ec):
    root, home = _proyecto(tmp_path, monkeypatch, runtimes=())
    (home / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", os.path.abspath(str(root)))).mkdir(parents=True)
    t1 = _por_tarea(ec.casos(str(root)))["T-01"]
    [ventana] = t1["trayectoria"]
    assert ventana["pasos"] == [] and ventana["motivo"]
    assert t1["trayectoria_motivo"]


# ------------------------------------------------------------------ redacción de todo lo exportado

SECRETO = "sk-ant-api03-" + "A" * 40
TOKEN = "ghp_" + "a" * 36


def _db(ruta):
    @contextlib.contextmanager
    def _cm():
        con = sqlite3.connect(ruta)
        try:
            yield con
            con.commit()
        finally:
            con.close()
    return _cm()


def test_tool_names_are_redacted_and_non_string_names_are_not_dumped(tmp_path, monkeypatch, ec):
    root, home = _proyecto(tmp_path, monkeypatch, runtimes=("claude", "opencode"))
    [sesion] = (home / ".claude" / "projects").glob("*/sesion.jsonl")
    with open(sesion, "a", encoding="utf-8") as f:
        for i, nombre in enumerate((SECRETO, {"input": {"cmd": "RAW-CONVERSATION " + SECRETO}})):
            f.write(json.dumps({"type": "assistant", "timestamp": f"2026-10-01T10:08:0{i}Z", "message": {
                "role": "assistant", "content": [{"type": "tool_use", "id": f"x{i}", "name": nombre}]}}) + "\n")
    with _db(home / ".local" / "share" / "opencode" / "opencode.db") as con:
        con.execute("INSERT INTO session_message (session_id, type, data) VALUES (?, ?, ?)", (
            "ses_1", "assistant", json.dumps({"time": {"created": _ms("2026-10-01T10:41:00Z")}, "content": [
                {"type": "tool", "tool": {"input": {"x": "RAW-CONVERSATION " + SECRETO}}}]})))
    casos = _por_tarea(ec.casos(str(root)))
    texto = json.dumps(casos, ensure_ascii=False)
    assert SECRETO not in texto and "sk-ant-api03" not in texto
    assert "RAW-CONVERSATION" not in texto
    desconocida = {"rol": "assistant", "tipo": "herramienta", "herramienta": "<desconocida>"}
    assert desconocida in casos["T-01"]["trayectoria"][0]["pasos"]
    assert desconocida in casos["T-03"]["trayectoria"][0]["pasos"]


def test_grade_gold_approval_and_runtime_pass_through_redaction(tmp_path, monkeypatch, ec):
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=())
    ledger = root / "docs" / "roadmap" / "2026-10-01-demo" / "tasks.md"
    ledger.write_text(ledger.read_text(encoding="utf-8").replace("| 1 | Important |", f"| 1 | Important {TOKEN} |"),
                      encoding="utf-8")
    _estado(root, {"demo/T-04": {"version": 2, "inicio": "2026-10-01T11:00:00Z",
                                 "ultimoCierre": "2026-10-01T11:10:00Z", "runtime": SECRETO}})
    t1 = ec.casos(str(root))[0]
    gold = tmp_path / "gold.jsonl"
    gold.write_text(json.dumps({"case_id": "demo/T-01", "content_hash": t1["content_hash"],
                                "approved_by": TOKEN, "approved_at": "2026-10-03 " + SECRETO}) + "\n", encoding="utf-8")
    casos = ec.casos(str(root), gold=str(gold))
    texto = json.dumps(casos, ensure_ascii=False)
    assert TOKEN not in texto and SECRETO not in texto
    assert _por_tarea(casos)["T-01"]["validation"]["status"] == "approved"


# ------------------------------------------------------------------ trabajo por ejecución, no por ventana

def test_sources_are_opened_once_per_run_not_once_per_window(tmp_path, monkeypatch, ec):
    root, home = _proyecto(tmp_path, monkeypatch)
    ventanas = {}
    for tarea, runtime, minuto in (("T-01", "claude", 0), ("T-02", "codex", 15), ("T-03", "opencode", 35)):
        for k in range(1, 6):                     # 5 ventanas -fixN más por runtime
            ventanas[f"demo/{tarea}-fix{k}"] = {"version": 2, "runtime": runtime,
                                                "inicio": f"2026-10-01T{10 + k}:{minuto:02d}:00Z",
                                                "ultimoCierre": f"2026-10-01T{10 + k}:{minuto + 5:02d}:00Z"}
    _estado(root, ventanas)
    [sesion] = (home / ".claude" / "projects").glob("*/sesion.jsonl")
    for k in range(2):                             # 2 transcripciones de Claude más: M = 3
        shutil.copyfile(sesion, sesion.parent / f"sesion-{k}.jsonl")
    dia = home / ".codex" / "sessions" / "2026" / "10" / "01"
    [plantilla] = dia.glob("rollout-*.jsonl")
    texto = plantilla.read_text(encoding="utf-8")
    for k in range(8):                             # 8 rollouts más: 4 del proyecto y 4 de otro
        destino = dia / f"rollout-2026-10-01T10-00-0{k}-x{k}.jsonl"
        if k % 2:
            destino.write_text(texto.replace(json.dumps(os.path.abspath(str(root)))[1:-1],
                                             json.dumps(str(tmp_path / "otro"))[1:-1]), encoding="utf-8")
        else:
            destino.write_text(texto, encoding="utf-8")
    aperturas = {}
    real_open = open

    def contar(ruta, *a, **k):
        aperturas[str(ruta)] = aperturas.get(str(ruta), 0) + 1
        return real_open(ruta, *a, **k)
    monkeypatch.setattr(ec, "open", contar, raising=False)
    conexiones, consultas = [], []
    real_connect = sqlite3.connect

    def conectar(*a, **k):
        con = real_connect(*a, **k)
        conexiones.append(1)
        con.set_trace_callback(lambda sql: consultas.append(sql) if sql.lstrip().upper().startswith("SELECT") else None)
        return con
    monkeypatch.setattr(ec.sqlite3, "connect", conectar)
    recorridos = []
    real_walk = os.walk
    monkeypatch.setattr(ec.os, "walk", lambda *a, **k: recorridos.append(1) or real_walk(*a, **k))
    casos = _por_tarea(ec.casos(str(root)))
    assert len(casos["T-02"]["trayectoria"]) == 6
    claude = {r: n for r, n in aperturas.items() if os.sep + "projects" + os.sep in r}
    assert len(claude) == 3 and set(claude.values()) == {1}, claude   # 6 ventanas × 3 ficheros: 3 aperturas, no 18
    rollouts = {r: n for r, n in aperturas.items() if "rollout-" in r}
    assert len(rollouts) == 9
    assert max(rollouts.values()) <= 2, rollouts           # cabecera + lectura: crece con M, no con N × M
    assert sum(n for r, n in aperturas.items() if r.endswith("usage-state.json")) == 1
    assert len(conexiones) == 1
    assert len(consultas) == 1, consultas                                # una consulta para las 6 ventanas de OpenCode
    assert len(recorridos) <= 1


# ------------------------------------------------------------------ enlaces dentro del proyecto y del runtime

def _enlace_dir(enlace, objetivo):
    try:
        os.symlink(objetivo, enlace, target_is_directory=True)
        return
    except (OSError, NotImplementedError):
        pass
    if os.name == "nt":
        r = subprocess.run(["cmd", "/c", "mklink", "/J", str(enlace), str(objetivo)], capture_output=True)
        if r.returncode == 0:
            return
    pytest.skip("sin permiso para crear enlaces ni junctions (la prueba corre en Linux)")


def _arbol_ajeno(tmp_path):
    ajeno = tmp_path / "ajeno"
    d = ajeno / "docs" / "roadmap" / "2026-10-05-ajena"
    d.mkdir(parents=True)
    shutil.copyfile(os.path.join(FIX, "ledger-closed.md"), d / "tasks.md")
    (ajeno / ".claude").mkdir()
    shutil.copyfile(os.path.join(FIX, "usage-state.json"), ajeno / ".claude" / "usage-state.json")
    return ajeno


@pytest.mark.parametrize("enlazado", ["docs", "docs/roadmap"])
def test_a_linked_docs_or_roadmap_folder_is_not_followed(tmp_path, monkeypatch, ec, enlazado):
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=())
    ajeno = _arbol_ajeno(tmp_path)
    shutil.rmtree(root / "docs")
    if enlazado == "docs/roadmap":
        (root / "docs").mkdir()
    _enlace_dir(root / enlazado, ajeno / enlazado)
    with pytest.raises(FileNotFoundError):
        ec.casos(str(root))


def test_a_linked_claude_state_folder_is_not_followed(tmp_path, monkeypatch, ec):
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=())
    ajeno = _arbol_ajeno(tmp_path)
    shutil.rmtree(root / ".claude")
    _enlace_dir(root / ".claude", ajeno / ".claude")
    t1 = _por_tarea(ec.casos(str(root)))["T-01"]
    assert t1["trayectoria"] is None and "sin ventana" in t1["trayectoria_motivo"]


def test_a_linked_runtime_projects_folder_is_not_followed(tmp_path, monkeypatch, ec):
    root, home = _proyecto(tmp_path, monkeypatch, runtimes=())
    fuera = tmp_path / "fuera-projects"
    d = fuera / re.sub(r"[^A-Za-z0-9]", "-", os.path.abspath(str(root)))
    d.mkdir(parents=True)
    shutil.copyfile(os.path.join(FIX, "claude-session.jsonl"), d / "sesion.jsonl")
    (home / ".claude").mkdir()
    _enlace_dir(home / ".claude" / "projects", fuera)
    t1 = _por_tarea(ec.casos(str(root)))["T-01"]
    assert t1["trayectoria"] is None


# ------------------------------------------------------------------ entrada hostil y códigos de salida

PROFUNDO = "[" * 200000 + "]" * 200000


def test_a_deeply_nested_json_line_is_skipped_with_a_warning_not_a_traceback(tmp_path, monkeypatch):
    root, home = _proyecto(tmp_path, monkeypatch, runtimes=("claude",))
    [sesion] = (home / ".claude" / "projects").glob("*/sesion.jsonl")
    with open(sesion, "a", encoding="utf-8") as f:
        f.write(PROFUNDO + "\n")
    gold = tmp_path / "gold.jsonl"
    gold.write_text(PROFUNDO + "\n", encoding="utf-8")
    destino = tmp_path / "casos.jsonl"
    r = _run("--project-root", str(root), "--out", str(destino), "--gold", str(gold), env=dict(os.environ))
    assert r.returncode == 0, r.stderr
    assert "Traceback" not in r.stderr and "aviso" in r.stderr
    assert len(_por_tarea(_casos(destino))["T-01"]["trayectoria"][0]["pasos"]) == 5


def test_a_deeply_nested_state_file_degrades_to_no_trajectory(tmp_path, monkeypatch):
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=())
    (root / ".claude" / "usage-state.json").write_text(PROFUNDO, encoding="utf-8")
    destino = tmp_path / "casos.jsonl"
    r = _run("--project-root", str(root), "--out", str(destino), env=dict(os.environ))
    assert r.returncode == 0, r.stderr
    assert "Traceback" not in r.stderr
    assert all(c["trayectoria"] is None for c in _casos(destino))


def test_an_unexpected_input_failure_exits_2_not_the_existing_destination_code(tmp_path, monkeypatch, ec, capsys):
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=())

    def rompe(*_a, **_k):
        raise RecursionError("maximum recursion depth exceeded")
    monkeypatch.setattr(ec, "casos", rompe)
    assert ec.main(["--project-root", str(root), "--out", str(tmp_path / "x.jsonl")]) == 2
    assert "RecursionError" in capsys.readouterr().err
    assert not (tmp_path / "x.jsonl").exists()


# ------------------------------------------------------------------ escritura atómica sin sobrescribir

class _Disco:
    """Fichero que escribe la mitad y falla: simula un disco lleno a mitad del export."""

    def __init__(self, f):
        self.f = f

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.f.close()
        return False

    def write(self, datos):
        self.f.write(datos[:len(datos) // 2])
        self.f.flush()
        raise OSError(28, "No space left on device")


def test_a_failed_write_leaves_neither_a_partial_export_nor_a_temporary(tmp_path, monkeypatch, ec):
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=())
    salida = tmp_path / "salida"
    salida.mkdir()
    real_open = open

    def abrir(ruta, modo="r", *a, **k):
        f = real_open(ruta, modo, *a, **k)
        return _Disco(f) if "x" in modo or "w" in modo else f
    monkeypatch.setattr(ec, "open", abrir, raising=False)
    assert ec.main(["--project-root", str(root), "--out", str(salida / "casos.jsonl")]) == 2
    assert os.listdir(salida) == []


def test_a_destination_created_by_someone_else_mid_export_is_kept(tmp_path, monkeypatch, ec):
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=())
    salida = tmp_path / "salida"
    salida.mkdir()
    destino = salida / "casos.jsonl"
    real_link = os.link

    def carrera(origen, enlace, *a, **k):
        with open(enlace, "wb") as f:
            f.write(b"ajeno\n")
        return real_link(origen, enlace, *a, **k)
    monkeypatch.setattr(ec.os, "link", carrera)
    assert ec.main(["--project-root", str(root), "--out", str(destino)]) == 1
    assert destino.read_bytes() == b"ajeno\n"
    assert os.listdir(salida) == ["casos.jsonl"]


# ------------------------------------------------------------------ CLI en proceso y degradaciones

def test_the_cli_exports_in_process_and_prints_a_summary_without_paths(tmp_path, monkeypatch, ec, capsys):
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=("claude",))
    destino = tmp_path / "casos.jsonl"
    assert ec.main(["--project-root", str(root), "--out", str(destino), "--iniciativa", "demo"]) == 0
    resumen = json.loads(capsys.readouterr().out)
    assert resumen == {"casos": 4, "destino": "casos.jsonl", "gold": 0, "sin_trayectoria": 3}
    assert ec.main(["--project-root", str(root), "--out", str(destino)]) == 1
    assert ec.main(["--project-root", str(root), "--out", str(tmp_path / "y.jsonl"),
                    "--gold", str(tmp_path / "no-existe.jsonl")]) == 2
    assert not (tmp_path / "y.jsonl").exists()


def test_without_redact_nothing_is_exported_and_the_exit_is_2(tmp_path, monkeypatch, ec, capsys):
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=())
    monkeypatch.setitem(ec._MODS, "redact.py", None)
    assert ec.main(["--project-root", str(root), "--out", str(tmp_path / "x.jsonl")]) == 2
    assert "redact.py" in capsys.readouterr().err
    assert not (tmp_path / "x.jsonl").exists()


def test_without_the_shared_ledger_parser_the_export_refuses(tmp_path, monkeypatch, ec):
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=())
    monkeypatch.setitem(ec._MODS, "ledger-lint.py", None)
    with pytest.raises(FileNotFoundError):
        ec.casos(str(root))


def test_a_project_without_a_roadmap_is_an_input_error(tmp_path, ec):
    with pytest.raises(FileNotFoundError):
        ec.casos(str(tmp_path))


def test_only_dated_initiative_folders_with_a_ledger_are_read(tmp_path, monkeypatch, ec):
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=())
    (root / "docs" / "roadmap" / "notas").mkdir()
    (root / "docs" / "roadmap" / "2026-10-09-sin-ledger").mkdir()
    assert {c["iniciativa"] for c in ec.casos(str(root))} == {"demo"}
    assert ec.casos(str(root), iniciativa="abierta") == []


def test_a_task_with_more_commits_than_the_cap_says_how_many_were_left_out(tmp_path, monkeypatch, ec):
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=())
    commits = [{"sha": f"{i:040d}", "asunto": f"T-01 (demo): paso {i}", "ficheros": 1, "inserciones": 1,
                "borrados": 0} for i in range(3)]
    monkeypatch.setattr(ec, "_commits_git", lambda _root: ({("demo", "T-01"): commits}, None))
    monkeypatch.setattr(ec, "MAX_COMMITS", 2)
    t1 = ec.casos(str(root))[0]
    assert len(t1["diff"]["commits"]) == 2 and t1["diff"]["commits_omitidos"] == 1


def test_commits_outside_the_cycle_subject_format_are_ignored(tmp_path, monkeypatch, ec):
    _exige_git()
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=())
    _git(root, "init", "-q")
    for k, v in (("user.name", "t"), ("user.email", "t@example.invalid"), ("commit.gpgsign", "false")):
        _git(root, "config", k, v)
    (root / "a.py").write_text("a = 1\n", encoding="utf-8")
    _git(root, "add", "a.py")
    _git(root, "commit", "-q", "-m", "arreglo suelto de T-01 sin formato")
    assert ec.casos(str(root))[0]["diff"] == {"commits": []}


def test_a_git_that_cannot_run_leaves_no_diff_and_says_why(tmp_path, monkeypatch, ec):
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=())

    def falla(*_a, **_k):
        raise OSError("git roto")
    monkeypatch.setattr(ec.subprocess, "run", falla)
    t1 = ec.casos(str(root))[0]
    assert t1["diff"] is None and "OSError" in t1["diff_motivo"]


def test_an_unreadable_opencode_database_degrades_to_a_reason(tmp_path, monkeypatch, ec):
    root, home = _proyecto(tmp_path, monkeypatch, runtimes=())
    d = home / ".local" / "share" / "opencode"
    d.mkdir(parents=True)
    (d / "opencode.db").write_bytes(b"esto no es una base sqlite" * 10)
    t3 = _por_tarea(ec.casos(str(root)))["T-03"]
    assert t3["trayectoria"] is None and "opencode" in t3["trayectoria_motivo"]


def test_opencode_messages_without_parts_or_a_time_are_handled(tmp_path, monkeypatch, ec):
    root, home = _proyecto(tmp_path, monkeypatch, runtimes=("opencode",))
    with _db(home / ".local" / "share" / "opencode" / "opencode.db") as con:
        for tipo, data in (("assistant", {"time": {"created": _ms("2026-10-01T10:42:00Z")}, "content": "texto"}),
                           ("system", {"time": {"created": _ms("2026-10-01T10:42:01Z")}}),
                           ("assistant", {"time": {"created": "ayer"}}),
                           ("assistant", {"time": {"created": _ms("2026-10-01T10:42:02Z")}, "content": [
                               {"type": "reasoning", "text": "SECRET-REASONING"}, "no-es-dict"]})):
            con.execute("INSERT INTO session_message (session_id, type, data) VALUES (?, ?, ?)",
                        ("ses_1", tipo, json.dumps(data)))
    t3 = _por_tarea(ec.casos(str(root)))["T-03"]
    _sin_conversacion(t3)
    assert t3["trayectoria"][0]["pasos"][-1] == {"rol": "assistant", "tipo": "texto"}
    assert len(t3["trayectoria"][0]["pasos"]) == 4


def test_non_conversation_records_and_foreign_rollouts_add_no_steps(tmp_path, monkeypatch, ec):
    root, home = _proyecto(tmp_path, monkeypatch, runtimes=("claude", "codex"))
    [sesion] = (home / ".claude" / "projects").glob("*/sesion.jsonl")
    with open(sesion, "a", encoding="utf-8") as f:
        f.write(json.dumps({"type": "system", "timestamp": "2026-10-01T10:09:00Z", "content": "RAW-CONVERSATION"}) + "\n")
        f.write("{no es json\n")
    (sesion.parent / "notas.txt").write_text("no es una transcripción", encoding="utf-8")
    dia = home / ".codex" / "sessions" / "2026" / "10" / "01"
    (dia / "rollout-vacio.jsonl").write_text("", encoding="utf-8")
    (dia / "leeme.txt").write_text("x", encoding="utf-8")
    (home / ".codex" / "sessions" / "notas").mkdir()
    casos = _por_tarea(ec.casos(str(root)))
    assert len(casos["T-01"]["trayectoria"][0]["pasos"]) == 5
    assert len(casos["T-02"]["trayectoria"][0]["pasos"]) == 6


def test_a_transcript_older_than_the_window_is_not_opened(tmp_path, monkeypatch, ec):
    root, home = _proyecto(tmp_path, monkeypatch, runtimes=("claude",))
    [sesion] = (home / ".claude" / "projects").glob("*/sesion.jsonl")
    viejo = datetime.datetime(2026, 9, 1, tzinfo=datetime.timezone.utc).timestamp()
    os.utime(sesion, (viejo, viejo))
    [ventana] = _por_tarea(ec.casos(str(root)))["T-01"]["trayectoria"]
    assert ventana["pasos"] == [] and ventana["motivo"]


def test_without_hard_links_the_export_is_copied_in_exclusive_mode(tmp_path, monkeypatch, ec):
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=())
    normal = tmp_path / "normal.jsonl"
    ec.exportar(str(root), str(normal))
    salida = tmp_path / "salida"
    salida.mkdir()

    def sin_enlaces(*_a, **_k):
        raise OSError(1, "Operation not permitted")
    monkeypatch.setattr(ec.os, "link", sin_enlaces)
    ec.exportar(str(root), str(salida / "casos.jsonl"))
    assert os.listdir(salida) == ["casos.jsonl"]
    assert (salida / "casos.jsonl").read_bytes() == normal.read_bytes()


def test_a_failed_copy_without_hard_links_removes_only_its_own_partial_export(tmp_path, monkeypatch, ec):
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=())
    salida = tmp_path / "salida"
    salida.mkdir()
    real_open = open
    vistas = []

    def abrir(ruta, modo="r", *a, **k):
        f = real_open(ruta, modo, *a, **k)
        if "x" in modo:
            vistas.append(str(ruta))
            if len(vistas) == 2:                 # el temporal se escribe bien; la copia falla a mitad
                return _Disco(f)
        return f

    def sin_enlaces(*_a, **_k):
        raise OSError(1, "Operation not permitted")
    monkeypatch.setattr(ec, "open", abrir, raising=False)
    monkeypatch.setattr(ec.os, "link", sin_enlaces)
    with pytest.raises(OSError):
        ec.exportar(str(root), str(salida / "casos.jsonl"))
    assert os.listdir(salida) == []


# ------------------------------------------------------------------ fix2: el hash no depende de la máquina

AJENAS = ("/home/ajeno/notas.md", "C:\\Users\\ajena\\a.txt", "C:/Users/ajena/b.txt", "C:\\Users\\AJENA~1\\c.txt",
          "/Users/otra/d.txt", "/root/e.txt", "/c/Users/ajena/f.txt")
INTACTAS = ("la regex \\w+ casa palabras", "ver http://w/x y docs/home/x", "el modo /w de la CLI")


def _ledger_con(root, texto):
    ledger = root / "docs" / "roadmap" / "2026-10-01-demo" / "tasks.md"
    ledger.write_text(ledger.read_text(encoding="utf-8").replace(
        "Añadir un parser de fechas ISO con zona.", "Añadir un parser de fechas ISO con zona. " + texto), encoding="utf-8")


@pytest.mark.parametrize("raiz, home", [("/w", "/root"), ("C:\\Users\\larga\\OneDrive - Empresa\\repos\\proyecto",
                                                          "C:\\Users\\larga")])
def test_text_anonymization_depends_on_the_text_not_on_the_root_or_home_of_whoever_exports(
        monkeypatch, ec, raiz, home):
    for var in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(var, home)
    texto = " · ".join(INTACTAS + AJENAS)
    limpio = ec._limpio(texto, raiz)
    for intacta in INTACTAS:
        assert intacta in limpio, limpio
    for nombre in ("ajeno", "ajena", "AJENA~1", "otra", "/root/"):
        assert nombre not in limpio, limpio
    assert "~/notas.md" in limpio and "~\\a.txt" in limpio and "~/e.txt" in limpio and "~\\c.txt" in limpio
    assert limpio == ec._limpio(texto, "/otra/raiz")


def test_the_content_hash_is_the_same_from_another_root_and_another_home(tmp_path, monkeypatch, ec):
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=())
    _ledger_con(root, " · ".join(INTACTAS + AJENAS))
    otra = tmp_path / "otra" / "copia-mas-larga-del-proyecto"
    shutil.copytree(root, otra)
    hashes = []
    for raiz, home in ((root, "/root"), (otra, "C:\\Users\\ajena")):
        for var in ("HOME", "USERPROFILE"):
            monkeypatch.setenv(var, home)
        casos = ec.casos(str(raiz))
        hashes.append([c["content_hash"] for c in casos])
        request = casos[0]["request"]
        assert "\\w+" in request and "http://w/x" in request and "ajena" not in request and "/root/" not in request
    assert hashes[0] == hashes[1]


# ------------------------------------------------------------------ fix2: git con opciones fijas y clon superficial

def _repo(root):
    _git(root, "init", "-q")
    for k, v in (("user.name", "t"), ("user.email", "t@example.invalid"), ("commit.gpgsign", "false"),
                 ("core.autocrlf", "false")):
        _git(root, "config", k, v)


def test_git_log_figures_ignore_the_users_rename_and_diff_algorithm_settings(tmp_path, monkeypatch, ec):
    _exige_git()
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=())
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    vacia, propia = tmp_path / "vacia.gitconfig", tmp_path / "propia.gitconfig"
    vacia.write_text("", encoding="utf-8")
    propia.write_text("[diff]\n\trenames = false\n\talgorithm = patience\n[log]\n\tshowRoot = false\n", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(vacia))
    _repo(root)
    (root / "a.txt").write_text("".join(f"linea {i}\n" for i in range(20)), encoding="utf-8")
    (root / "f.txt").write_text("b\ne\na\nc\na\nd\nd\nd\nd\nb\n", encoding="utf-8")
    _git(root, "add", "a.txt", "f.txt")
    _git(root, "commit", "-q", "-m", "T-01 (demo): base")
    _git(root, "mv", "a.txt", "b.txt")
    _git(root, "commit", "-q", "-m", "T-01 (demo): renombra")
    (root / "f.txt").write_text("a\nd\na\nd\nd\ne\na\nd\nc\nb\n", encoding="utf-8")
    _git(root, "add", "f.txt")
    _git(root, "commit", "-q", "-m", "T-01 (demo): reordena")
    cifras = []
    for config in (vacia, propia):
        monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
        commits = ec.casos(str(root))[0]["diff"]["commits"]
        cifras.append([(c["ficheros"], c["inserciones"], c["borrados"]) for c in commits])
    assert cifras[0] == cifras[1]
    assert cifras[0] == [(2, 30, 0), (2, 20, 20), (1, 4, 4)]   # sin renombres (borrado + alta) y con myers


def test_a_shallow_clone_says_its_diff_is_incomplete(tmp_path, monkeypatch, ec):
    _exige_git()
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=())
    _repo(root)
    _git(root, "add", "docs")
    _git(root, "commit", "-q", "-m", "T-01 (demo): ledger")
    (root / "x.py").write_text("x = 1\n", encoding="utf-8")
    _git(root, "add", "x.py")
    _git(root, "commit", "-q", "-m", "T-02 (demo): x")
    clon = tmp_path / "clon"
    subprocess.run(["git", "clone", "-q", "--depth", "1", root.as_uri(), str(clon)], check=True, capture_output=True)
    t1 = ec.casos(str(clon))[0]
    assert t1["diff"] is None
    assert "superficial" in t1["diff_motivo"]
    assert _por_tarea(ec.casos(str(root)))["T-01"]["diff"]["commits"]


# ------------------------------------------------------------------ fix2: Gold y trayectoria (decisión del usuario 2026-12-05)

def _gold(tmp_path, caso, **extra):
    gold = tmp_path / "gold.jsonl"
    gold.write_text(json.dumps(dict({"case_id": caso["case_id"], "content_hash": caso["content_hash"],
                                     "approved_by": "revisora", "approved_at": "2026-10-03"}, **extra)) + "\n",
                    encoding="utf-8")
    return str(gold)


def test_a_gold_approved_with_the_same_trajectory_has_no_unreviewed_mark(tmp_path, monkeypatch, ec):
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=("claude",))
    t1 = ec.casos(str(root))[0]
    assert re.fullmatch(r"[0-9a-f]{64}", t1["trayectoria_hash"])
    gold = _gold(tmp_path, t1, trayectoria_hash=t1["trayectoria_hash"])
    assert ec.casos(str(root), gold=gold)[0]["validation"] == {
        "status": "approved", "approved_by": "revisora", "approved_at": "2026-10-03"}


@pytest.mark.parametrize("cambio", ["otra trayectoria", "sin hash en gold", "sin trayectoria"])
def test_a_gold_with_another_or_missing_trajectory_stays_approved_but_marks_it_unreviewed(
        tmp_path, monkeypatch, ec, cambio):
    root, home = _proyecto(tmp_path, monkeypatch, runtimes=("claude",))
    t1 = ec.casos(str(root))[0]
    extra = {} if cambio == "sin hash en gold" else {"trayectoria_hash": t1["trayectoria_hash"]}
    gold = _gold(tmp_path, t1, **extra)
    if cambio == "otra trayectoria":
        [sesion] = (home / ".claude" / "projects").glob("*/sesion.jsonl")
        with open(sesion, "a", encoding="utf-8") as f:
            f.write(json.dumps({"type": "assistant", "timestamp": "2026-10-01T10:09:00Z", "message": {
                "role": "assistant", "content": [{"type": "tool_use", "id": "z", "name": "Grep"}]}}) + "\n")
    elif cambio == "sin trayectoria":
        shutil.rmtree(home / ".claude")
    ahora = ec.casos(str(root), gold=gold)[0]
    assert ahora["content_hash"] == t1["content_hash"]
    assert ahora["validation"]["status"] == "approved"
    assert ahora["validation"]["trayectoria"] == "no revisada"


def test_a_change_in_the_versioned_content_sends_a_gold_case_back_to_pending(tmp_path, monkeypatch, ec):
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=("claude",))
    t1 = ec.casos(str(root))[0]
    gold = _gold(tmp_path, t1, trayectoria_hash=t1["trayectoria_hash"])
    _ledger_con(root, "Con un criterio más.")
    assert ec.casos(str(root), gold=gold)[0]["validation"] == {"status": "pending"}


# ------------------------------------------------------------------ fix2: junctions sin `Path.is_junction` (3.9-3.11)

class _Lstat:
    st_mode = 0o040755
    st_reparse_tag = 0xA0000003          # IO_REPARSE_TAG_MOUNT_POINT: una junction de Windows
    st_file_attributes = 0x410           # DIRECTORY | REPARSE_POINT


def test_a_junction_is_detected_without_path_is_junction(monkeypatch, ec):
    import pathlib
    monkeypatch.setattr(ec, "Path", pathlib.PurePath)        # Python 3.9-3.11: Path sin is_junction
    monkeypatch.setattr(ec.os.path, "islink", lambda _r: False)
    monkeypatch.setattr(ec.os, "lstat", lambda _r: _Lstat())
    assert ec._es_enlace("C:\\proyecto\\docs") is True


def test_a_cloud_placeholder_is_not_mistaken_for_a_link(monkeypatch, ec):
    import pathlib

    class _Nube(_Lstat):
        st_mode = 0o100644
        st_reparse_tag = 0x9000001A      # IO_REPARSE_TAG_CLOUD_6: un fichero de OneDrive, no un enlace
        st_file_attributes = 0x400
    monkeypatch.setattr(ec, "Path", pathlib.PurePath)
    monkeypatch.setattr(ec.os.path, "islink", lambda _r: False)
    monkeypatch.setattr(ec.os, "lstat", lambda _r: _Nube())
    assert ec._es_enlace("C:\\proyecto\\docs\\tasks.md") is False


# ------------------------------------------------------------------ fix2: lecturas fallidas y runtime sin lector

def _ilegible(monkeypatch, ec, *trozos):
    real_open = open

    def abrir(ruta, *a, **k):
        if any(t in str(ruta) for t in trozos):
            raise PermissionError(13, "Permission denied")
        return real_open(ruta, *a, **k)
    monkeypatch.setattr(ec, "open", abrir, raising=False)


def test_an_unreadable_transcript_leaves_a_reason_not_a_silent_gap(tmp_path, monkeypatch, ec):
    root, home = _proyecto(tmp_path, monkeypatch, runtimes=("claude", "codex"))
    [sesion] = (home / ".claude" / "projects").glob("*/sesion.jsonl")
    shutil.copyfile(sesion, sesion.parent / "otra.jsonl")
    _ilegible(monkeypatch, ec, "sesion.jsonl", "rollout-")
    casos = _por_tarea(ec.casos(str(root)))
    [claude] = casos["T-01"]["trayectoria"]
    assert len(claude["pasos"]) == 5                         # se lee la otra transcripción…
    assert "ilegible" in claude["motivo"] and "PermissionError" in claude["motivo"]   # …y se dice que falta una
    [codex] = casos["T-02"]["trayectoria"] or [None]
    assert casos["T-02"]["trayectoria"] is None or codex["pasos"] is None
    assert "ilegible" in casos["T-02"]["trayectoria_motivo"]


def test_an_unreadable_usage_state_warns_and_says_why(tmp_path, monkeypatch, ec, capsys):
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=("claude",))
    _ilegible(monkeypatch, ec, "usage-state.json")
    t1 = ec.casos(str(root))[0]
    assert t1["trayectoria"] is None
    assert "usage-state.json ilegible" in t1["trayectoria_motivo"] and "sin ventana" not in t1["trayectoria_motivo"]
    assert "usage-state.json" in capsys.readouterr().err


def test_a_runtime_without_a_reader_says_so_not_that_the_transcript_is_missing(tmp_path, monkeypatch, ec):
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=())
    _estado(root, {"demo/T-04": {"version": 2, "inicio": "2026-10-01T11:00:00Z",
                                 "ultimoCierre": "2026-10-01T11:10:00Z", "runtime": "gemini"}})
    t4 = _por_tarea(ec.casos(str(root)))["T-04"]
    assert t4["trayectoria"] is None
    assert t4["trayectoria_motivo"] == "runtime sin lector (gemini)"


# ------------------------------------------------------------------ fix2: OpenCode sin cargar el proyecto entero

def test_opencode_only_decodes_the_messages_inside_a_window(tmp_path, monkeypatch, ec):
    root, home = _proyecto(tmp_path, monkeypatch, runtimes=("opencode",))
    with _db(home / ".local" / "share" / "opencode" / "opencode.db") as con:
        for i in range(40):                                  # fuera de toda ventana medida
            con.execute("INSERT INTO session_message (session_id, type, data) VALUES (?, ?, ?)", (
                "ses_1", "assistant", json.dumps({"time": {"created": _ms("2026-10-02T08:00:00Z") + i},
                                                  "content": [{"type": "text", "text": "x" * 100}]})))
    decodificados = []
    real_json = ec._json

    def contar(texto, donde):
        if donde.startswith("opencode.db"):
            decodificados.append(donde)
        return real_json(texto, donde)
    monkeypatch.setattr(ec, "_json", contar)
    t3 = _por_tarea(ec.casos(str(root)))["T-03"]
    assert len(t3["trayectoria"][0]["pasos"]) == 3
    assert len(decodificados) <= 3, decodificados


def test_the_exporter_loads_where_stat_has_no_windows_reparse_tags(tmp_path, monkeypatch):
    import stat
    for nombre in ("IO_REPARSE_TAG_MOUNT_POINT", "IO_REPARSE_TAG_SYMLINK"):
        monkeypatch.delattr(stat, nombre, raising=False)      # Linux y macOS: solo existen en Windows
    try:
        mod = _load()
    except AttributeError as e:
        pytest.fail(f"el exportador no carga fuera de Windows: {e}")
    assert mod._es_enlace(str(tmp_path)) is False


def test_an_unreadable_runtime_folder_degrades_to_a_reason_not_an_error(tmp_path, monkeypatch, ec):
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=("claude",))

    def sin_permiso(*_a, **_k):
        raise PermissionError(13, "Permission denied")        # p. ej. HOME=/root para otra cuenta
    monkeypatch.setattr(ec, "_ficheros", sin_permiso)
    t1 = _por_tarea(ec.casos(str(root)))["T-01"]
    assert t1["trayectoria"] is None
    assert "ilegible" in t1["trayectoria_motivo"] and "PermissionError" in t1["trayectoria_motivo"]


# ------------------------------------------------------------------ fix3: homes por forma, con cualquier prefijo

# (forma con la cuenta, lo que debe quedar): la cuenta desaparece y el resto queda igual.
FORMAS_HOME = (
    (r"file:///C:/Users/ajena/notas.md", r"file:///~/notas.md"),
    (r"file:///home/ajena/notas.md", r"file://~/notas.md"),
    (r"\\?\C:\Users\ajena\a.txt", r"\\?\~\a.txt"),
    (r"PATH=/opt:/home/ajena/lib", r"PATH=/opt:~/lib"),
    (r"ruta:C:\Users\ajena\x", r"ruta:~\x"),
    (r"/mnt/c/Users/ajena/p", r"~/p"),
    (r"\\srv\c$\Users\ajena\p", r"~\p"),
    (r"C:\\Users\\ajena\\p", r"~\\p"),
    (r"C:\Users\John Smith\Documents", r"~\Documents"),
    (r"C:\Users\O'Brien\p", r"~\p"),
    (r"/home/ana-maria.lopez/x", r"~/x"),
    (r"C:\Users\AJENA~1\c.txt", r"~\c.txt"),
)
SIN_HOME = (r"la regex \w+ casa", "ver http://w/x", "https://api.github.com/users/x", "docs/home/x", "/rooted",
            "el directorio /home a secas", r"'C:\Users' sin cuenta")


@pytest.mark.parametrize("forma, queda", FORMAS_HOME)
def test_a_home_path_is_anonymized_whatever_precedes_it_or_the_account_contains(ec, forma, queda):
    assert ec._limpio(f"antes {forma} después") == f"antes {queda} después"


@pytest.mark.parametrize("texto", SIN_HOME)
def test_text_that_is_not_a_home_path_is_left_intact(ec, texto):
    assert ec._limpio(texto) == texto


def test_an_account_at_the_end_of_a_sentence_is_covered_up_to_the_next_delimiter(ec):
    limpio = ec._limpio(r"el home es C:\Users\John Smith, y sigue `/home/O'Brien`.")
    assert limpio == "el home es ~, y sigue `~`."


HOSTILES = {"barras": ("", "/"), "invertidas": ("", "\\"), "unidad": ("C:", "\\"), "wsl": ("", "/mnt/"),
            "unc": ("\\\\", "a"), "users": ("", "/Users"), "apostrofos": ("/home/", "a'"), "unc-repetido": ("", "\\\\s\\c$"),
            "dobles": ("", "C:\\\\Users\\\\")}


@pytest.mark.parametrize("hostil", sorted(HOSTILES))
def test_hostile_two_megabyte_inputs_are_anonymized_in_linear_time(ec, hostil):
    import time
    cabeza, trozo = HOSTILES[hostil]
    hostil = cabeza + trozo * (2_000_000 // len(trozo))
    inicio = time.perf_counter()
    ec._HOME_RE.sub("~", hostil)
    assert time.perf_counter() - inicio < 5


# ------------------------------------------------------------------ fix3: cifras de git sin configuración local

def _commit_gitlink(root, sha, mensaje):
    _git(root, "update-index", "--add", "--cacheinfo", f"160000,{sha},sub")
    _git(root, "commit", "-q", "-m", mensaje)


def test_git_figures_ignore_attributes_thresholds_submodule_and_environment_settings(tmp_path, monkeypatch, ec):
    _exige_git()
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=())
    for var in [v for v in os.environ if v.upper().startswith("GIT_")]:
        monkeypatch.delenv(var)
    vacia = tmp_path / "vacia.gitconfig"
    vacia.write_text("", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(vacia))
    _repo(root)
    (root / "n.txt").write_text("a\nb\nc\n", encoding="utf-8")
    (root / "d.dat").write_text("x\ny\n", encoding="utf-8")
    _git(root, "add", "n.txt", "d.dat")
    _git(root, "commit", "-q", "-m", "T-01 (demo): base")
    base = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    _commit_gitlink(root, base, "T-01 (demo): submódulo")
    (root / "n.txt").write_text("a\nB\nc\n", encoding="utf-8")
    (root / "d.dat").write_text("x\ny\nz\n", encoding="utf-8")
    _git(root, "add", "n.txt", "d.dat")
    _commit_gitlink(root, "1" * 40, "T-01 (demo): cambia")

    def cifras():
        return [(c["ficheros"], c["inserciones"], c["borrados"]) for c in ec.casos(str(root))[0]["diff"]["commits"]]
    limpias = cifras()
    assert limpias == [(2, 5, 0), (1, 1, 0), (3, 3, 2)]

    atributos = tmp_path / "atributos"
    atributos.write_text("*.txt -diff\n", encoding="utf-8")
    (tmp_path / "global.gitconfig").write_text(
        "[core]\n\tattributesFile = " + atributos.as_posix() + "\n[diff]\n\tignoreSubmodules = all\n", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "global.gitconfig"))
    (root / ".git" / "info").mkdir(exist_ok=True)
    (root / ".git" / "info" / "attributes").write_text("*.dat -diff\n", encoding="utf-8")
    for k, v in (("core.bigFileThreshold", "1"), ("diff.ignoreSubmodules", "all"), ("color.ui", "always")):
        _git(root, "config", k, v)
    otro = tmp_path / "otro"
    otro.mkdir()
    _repo(otro)
    (otro / "o.txt").write_text("o\n", encoding="utf-8")
    _git(otro, "add", "o.txt")
    _git(otro, "commit", "-q", "-m", "T-01 (demo): de otro repositorio")
    monkeypatch.setenv("GIT_DIR", str(otro / ".git"))
    monkeypatch.setenv("GIT_WORK_TREE", str(otro))
    assert cifras() == limpias


def test_versioned_attributes_count_and_an_uncommitted_edit_of_them_does_not(tmp_path, monkeypatch, ec):
    _exige_git()
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=())
    _repo(root)
    (root / ".gitattributes").write_text("*.bin binary\n", encoding="utf-8")
    (root / "x.bin").write_text("uno\ndos\n", encoding="utf-8")
    _git(root, "add", ".gitattributes", "x.bin")
    _git(root, "commit", "-q", "-m", "T-01 (demo): binario declarado")
    esperado = [(2, 1, 0)]                    # x.bin es binario por lo versionado: cuenta el fichero, no líneas
    assert [(c["ficheros"], c["inserciones"], c["borrados"]) for c in ec.casos(str(root))[0]["diff"]["commits"]] == esperado
    (root / ".gitattributes").write_text("", encoding="utf-8")    # cambio local sin commit
    assert [(c["ficheros"], c["inserciones"], c["borrados"]) for c in ec.casos(str(root))[0]["diff"]["commits"]] == esperado


# ------------------------------------------------------------------ fix4: separadores repetidos, MSYS tras `/`, `+` y `=`

def _formas_con_separadores(sep):
    return (f"C:{sep}Users{sep}zuriana{sep}x", f"D:{sep}Documents and Settings{sep}zuriana{sep}x",
            f"{sep}Users{sep}zuriana{sep}x", f"/mnt/c{sep}Users{sep}zuriana{sep}x",
            f"{sep}home{sep}zuriana{sep}x" if sep[0] == "/" else f"/home{sep}zuriana{sep}x")


@pytest.mark.parametrize("n", [1, 2, 3, 4])
@pytest.mark.parametrize("barra", ["\\", "/"])
def test_a_home_path_with_one_or_more_separators_in_a_row_loses_the_account(ec, barra, n):
    sep = barra * n
    for forma in _formas_con_separadores(sep):
        limpio = ec._limpio(f"antes {forma} después")
        assert "zuriana" not in limpio, forma
        assert limpio.startswith("antes ") and limpio.endswith(f"{sep}x después"), (forma, limpio)


@pytest.mark.parametrize("forma, queda", [
    (json.dumps(json.dumps(r"C:\Users\zuriana\x")), json.dumps(json.dumps("~\\x"))),
    (r"file:///c/Users/zuriana/x", r"file://~/x"),
    (r"C:\Users\bob+zuriana\x", r"~\x"),
    (r"C:\Users\bob=zuriana\x", r"~\x"),
])
def test_escaped_twice_msys_after_a_slash_and_plus_or_equals_in_the_account_are_anonymized(ec, forma, queda):
    limpio = ec._limpio(f"antes {forma} después")
    assert "zuriana" not in limpio and "bob" not in limpio
    assert limpio == f"antes {queda} después"


@pytest.mark.parametrize("texto", ["ver http://w/Users/x", "https://host/c/Users/x", "http://w/c/Users/x",
                                   "docs/Users/x", "a=b+c"])
def test_urls_with_a_host_and_relative_users_folders_stay_intact(ec, texto):
    assert ec._limpio(texto) == texto


HOSTILES_FIX4 = {"unidad-barras": ("C:", "/"), "users-tras-unidad": ("C:\\Users", "\\"),
                 "home-barras": ("/home", "/"), "mezcla": ("C:", "\\/"), "msys": (":///", "c/"),
                 "home-repetido": ("", "/home/"), "users-repetido": ("", "C:\\Users\\")}


@pytest.mark.parametrize("hostil", sorted(HOSTILES_FIX4))
def test_runs_of_separators_two_megabytes_long_are_anonymized_in_linear_time(ec, hostil):
    import time
    cabeza, trozo = HOSTILES_FIX4[hostil]
    texto = cabeza + trozo * (2_000_000 // len(trozo))
    inicio = time.perf_counter()
    ec._HOME_RE.sub("~", texto)
    assert time.perf_counter() - inicio < 5


# ------------------------------------------------------------------ fix4: motivos verdaderos cuando git no da cifras

def _repo_sin_config_del_usuario(tmp_path, monkeypatch):
    root, _home = _proyecto(tmp_path, monkeypatch, runtimes=())
    for var in [v for v in os.environ if v.upper().startswith("GIT_")]:
        monkeypatch.delenv(var)
    vacia = tmp_path / "vacia.gitconfig"
    vacia.write_text("", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(vacia))
    _repo(root)
    _git(root, "add", "docs")
    _git(root, "commit", "-q", "-m", "T-01 (demo): ledger")
    (root / "n.txt").write_text("a\nb\nc\n", encoding="utf-8")
    _git(root, "add", "n.txt")
    _git(root, "commit", "-q", "-m", "T-01 (demo): base")
    (root / "n.txt").write_text("a\nB\nc\nd\n", encoding="utf-8")
    _git(root, "add", "n.txt")
    _git(root, "commit", "-q", "-m", "T-01 (demo): cambia")
    return root


def _cifras(ec, root):
    commits = _por_tarea(ec.casos(str(root)))["T-01"]["diff"]["commits"]
    return [(c["ficheros"], c["inserciones"], c["borrados"]) for c in commits]


def test_a_repository_of_another_owner_says_so_and_honours_only_the_users_safe_directory(tmp_path, monkeypatch, ec):
    _exige_git()
    root = _repo_sin_config_del_usuario(tmp_path, monkeypatch)
    limpias = _cifras(ec, root)
    monkeypatch.setitem(ec._ENV_GIT, "GIT_TEST_ASSUME_DIFFERENT_OWNER", "1")
    t1 = _por_tarea(ec.casos(str(root)))["T-01"]
    assert t1["diff"] is None
    assert "otro propietario" in t1["diff_motivo"] and "safe.directory" in t1["diff_motivo"]
    confianza = tmp_path / "confianza.gitconfig"     # safe.directory y, además, config que NO debe entrar
    confianza.write_text("[safe]\n\tdirectory = " + root.resolve().as_posix() + "\n[core]\n\tbigFileThreshold = 1\n"
                         "[diff]\n\trenames = copies\n\talgorithm = patience\n", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(confianza))
    assert _cifras(ec, root) == limpias


def test_a_partial_clone_says_objects_are_missing_and_fetches_nothing(tmp_path, monkeypatch, ec):
    _exige_git()
    root = _repo_sin_config_del_usuario(tmp_path, monkeypatch)
    _git(root, "config", "uploadpack.allowFilter", "true")
    clon = tmp_path / "clon"
    subprocess.run(["git", "clone", "-q", "--filter=blob:none", root.as_uri(), str(clon)], check=True,
                   capture_output=True)
    packs = sorted(p.name for p in (clon / ".git" / "objects" / "pack").iterdir())
    t1 = _por_tarea(ec.casos(str(clon)))["T-01"]
    assert t1["diff"] is None and "clon parcial" in t1["diff_motivo"]
    assert sorted(p.name for p in (clon / ".git" / "objects" / "pack").iterdir()) == packs


def test_an_old_git_says_it_is_too_old_not_that_there_is_no_repository(tmp_path, monkeypatch, ec):
    _exige_git()
    root = _repo_sin_config_del_usuario(tmp_path, monkeypatch)
    real = ec.subprocess.run

    def git_2_30(args, **k):
        if list(args[1:]) == ["version"]:
            return subprocess.CompletedProcess(args, 0, "git version 2.30.2\n", "")
        if "--path-format=absolute" in args:       # git < 2.31 devuelve la opción tal cual
            return subprocess.CompletedProcess(args, 0, "--path-format=absolute\n.git/objects\n", "")
        return real(args, **k)
    monkeypatch.setattr(ec.subprocess, "run", git_2_30)
    t1 = _por_tarea(ec.casos(str(root)))["T-01"]
    assert t1["diff"] is None and "demasiado antiguo (requiere 2.40+)" in t1["diff_motivo"]

    def opcion_desconocida(args, **k):
        if "log" in args:
            return subprocess.CompletedProcess(args, 129, "", "error: unknown option `attr-source=abc'\n")
        return real(args, **k)
    monkeypatch.setattr(ec.subprocess, "run", opcion_desconocida)
    assert "demasiado antiguo (requiere 2.40+)" in _por_tarea(ec.casos(str(root)))["T-01"]["diff_motivo"]


def test_the_git_view_does_not_inherit_the_init_template(tmp_path, monkeypatch, ec):
    _exige_git()
    root = _repo_sin_config_del_usuario(tmp_path, monkeypatch)
    limpias = _cifras(ec, root)
    plantilla = tmp_path / "plantilla"
    (plantilla / "info").mkdir(parents=True)
    (plantilla / "info" / "attributes").write_text("*.txt -diff\n", encoding="utf-8")
    monkeypatch.setitem(ec._ENV_GIT, "GIT_TEMPLATE_DIR", str(plantilla))   # como una plantilla compilada en git
    assert _cifras(ec, root) == limpias


# ------------------------------------------------------------------ ninguna llamada a git descarga ni ejecuta la config local

def _clon_parcial_con_head_ausente(tmp_path, monkeypatch):
    """Clon `--filter=blob:none` cuyo remoto es `ssh://example.invalid/x`, con `core.sshCommand` apuntando a
    un marcador inocuo (solo escribe un fichero y sale con error) y `HEAD` en un commit que no tiene."""
    root = _repo_sin_config_del_usuario(tmp_path, monkeypatch)
    _git(root, "config", "uploadpack.allowFilter", "true")
    clon = tmp_path / "clon"
    subprocess.run(["git", "clone", "-q", "--filter=blob:none", root.as_uri(), str(clon)], check=True,
                   capture_output=True)
    marca = tmp_path / "ejecutado.txt"
    marcador = tmp_path / "marcador.sh"
    marcador.write_text(f"#!/bin/sh\necho ejecutado > '{marca.as_posix()}'\nexit 1\n", encoding="utf-8")
    marcador.chmod(0o755)
    _git(clon, "config", "remote.origin.url", "ssh://example.invalid/x")
    _git(clon, "config", "core.sshCommand", f"sh '{marcador.as_posix()}'")
    _git(clon, "config", "extensions.partialClone", "origin")      # el clon ya trae remote.origin.promisor=true
    _git(clon, "config", "remote.origin.promisor", "true")
    (clon / ".git" / "HEAD").write_text("1" * 40 + "\n", encoding="ascii")
    return clon, marca


@pytest.mark.parametrize("propietario", ["propio", "otro con safe.directory"])
def test_a_partial_clone_with_head_missing_runs_no_command_of_its_config_and_says_why(
        tmp_path, monkeypatch, ec, propietario):
    _exige_git()
    clon, marca = _clon_parcial_con_head_ausente(tmp_path, monkeypatch)
    if propietario != "propio":
        monkeypatch.setitem(ec._ENV_GIT, "GIT_TEST_ASSUME_DIFFERENT_OWNER", "1")
        confianza = tmp_path / "confianza.gitconfig"
        confianza.write_text("[safe]\n\tdirectory = " + clon.resolve().as_posix() + "\n", encoding="utf-8")
        monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(confianza))
    t1 = _por_tarea(ec.casos(str(clon)))["T-01"]
    assert not marca.exists(), "una llamada a git ejecutó core.sshCommand del repositorio"
    assert t1["diff"] is None and "clon parcial" in t1["diff_motivo"], t1["diff_motivo"]


def test_a_system_safe_directory_is_ignored_when_the_user_disables_the_system_config(tmp_path, monkeypatch, ec):
    _exige_git()
    root = _repo_sin_config_del_usuario(tmp_path, monkeypatch)       # ya con GIT_CONFIG_NOSYSTEM=1
    sistema = tmp_path / "sistema.gitconfig"
    sistema.write_text("[safe]\n\tdirectory = *\n", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_SYSTEM", str(sistema))
    monkeypatch.setitem(ec._ENV_GIT, "GIT_TEST_ASSUME_DIFFERENT_OWNER", "1")
    t1 = _por_tarea(ec.casos(str(root)))["T-01"]
    assert t1["diff"] is None and "otro propietario" in t1["diff_motivo"]
    assert "safe.directory" in t1["diff_motivo"]


@pytest.mark.parametrize("forma, queda", [
    ("//c/Users/zuriana/x", "~/x"),
    ("///c/Users/zuriana/x", "~/x"),
    ("file:////c/Users/zuriana/x", "file://~/x"),
    ("file://///c/Users/zuriana/x", "file://~/x"),
    ("PATH=/opt:/c/Users/zuriana/bin", "PATH=/opt:~/bin"),
])
def test_an_msys_home_with_one_or_more_slashes_before_the_drive_loses_the_account(ec, forma, queda):
    assert ec._limpio(f"antes {forma} después") == f"antes {queda} después"


@pytest.mark.parametrize("texto", ["http://c/Users/x", "https://c/Users/x/y", "ver x//c/Users/x"])
def test_a_url_whose_host_is_a_single_letter_stays_intact(ec, texto):
    assert ec._limpio(texto) == texto


def test_an_unrecognised_git_version_string_is_not_reported_as_too_old(tmp_path, monkeypatch, ec):
    _exige_git()
    root = _repo_sin_config_del_usuario(tmp_path, monkeypatch)
    real = ec.subprocess.run

    def version_rara(args, **k):
        if list(args[1:]) == ["version"]:
            return subprocess.CompletedProcess(args, 0, "git version de-compilacion-propia\n", "")
        return real(args, **k)
    monkeypatch.setattr(ec.subprocess, "run", version_rara)
    motivo = _por_tarea(ec.casos(str(root)))["T-01"]["diff_motivo"]
    assert "versión de git no reconocible" in motivo and "demasiado antiguo" not in motivo
