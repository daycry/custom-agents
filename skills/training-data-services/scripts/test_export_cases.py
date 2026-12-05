#!/usr/bin/env python3
"""Tests de `export-cases.py`: exportación a posteriori de casos cerrados (plugin-audit-2 T-32).

Fixtures sintéticas en `fixtures/` (un ledger cerrado, uno abierto, una transcripción por runtime y
un `usage-state.json` con las ventanas medidas). Ningún dato real ni ruta de usuario.
"""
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
    assert _por_tarea(ec.casos(str(root)))["T-01"]["trayectoria"] == [
        {"ventana": "T-01", "runtime": "claude", "pasos": []}]


# ------------------------------------------------------------------ diff (referencia acotada)

def _git(root, *args):
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


def test_the_diff_references_the_task_commits_with_their_size(tmp_path, monkeypatch, ec):
    if shutil.which("git") is None:
        pytest.skip("sin git")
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
