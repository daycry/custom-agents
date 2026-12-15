"""Synthetic native Codex and OpenCode usage windows for T-40 fix3 gap 4."""

import importlib.util
import json
from datetime import datetime, timedelta
import os
from pathlib import Path
import sqlite3
import subprocess

import pytest


START = "2026-11-24T12:00:00Z"
END = "2026-11-24T12:10:00Z"
STAMP = "2026-11-24T12:05:00Z"


@pytest.fixture
def private_cache(tmp_path_factory, monkeypatch):
    home = tmp_path_factory.mktemp("meter-home")
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: home))
    return home


@pytest.fixture
def meter(tmp_path, monkeypatch, capsys, private_cache):
    monkeypatch.chdir(tmp_path)
    path = Path(__file__).with_name("usage-meter.py")
    spec = importlib.util.spec_from_file_location("runtime_meter", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.delenv("CUSTOM_AGENTS_RUNTIME", raising=False)
    monkeypatch.delenv("CODEX_THREAD_ID", raising=False)
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)

    def run(command, runtime, *, at=START, source=None, artifact="fixture"):
        monkeypatch.setattr(mod, "_now_iso", lambda **_: at)
        args = [command, "--artefacto", artifact, "--state", str(tmp_path / "state.json")]
        if runtime:
            args.extend(["--runtime", runtime])
        if source:
            args.extend(["--transcript-dir", str(source)])
        if command == "close":
            args.extend(["--ratio", "1000"])
        assert mod.main(args) == 0
        return json.loads(capsys.readouterr().out)

    return run


def codex_usage(time, input_tokens, cached, written, output, total):
    return {"timestamp": time, "type": "event_msg", "payload": {
        "type": "token_count", "info": {"total_token_usage": {"total_tokens": total},
        "last_token_usage": {"input_tokens": input_tokens, "cached_input_tokens": cached,
                             "cache_write_input_tokens": written, "output_tokens": output,
                             "reasoning_output_tokens": 30, "total_tokens": input_tokens + output}}}}


def codex_log(root, date, name, cwd, events, *, mtime="2026-11-20T10:00:00Z", meta=None):
    path = root.joinpath(*date.split("-"), name + ".jsonl")
    path.parent.mkdir(parents=True, exist_ok=True)
    meta = {"type": "session_meta", "payload": {"cwd": str(cwd), **(meta or {})}}
    path.write_text("".join(json.dumps(row) + "\n" for row in [meta, *events]), encoding="utf-8")
    timestamp = datetime.fromisoformat(mtime).timestamp()
    os.utime(path, (timestamp, timestamp))
    return path


THREAD = "00000000-0000-0000-0000-00000000000a"
CHILD = "00000000-0000-0000-0000-00000000000b"
GRANDCHILD = "00000000-0000-0000-0000-00000000000c"
FOREIGN = "00000000-0000-0000-0000-00000000000f"


def spawned(session, parent):
    """Codex session_meta of a thread spawned by `parent` (synthetic, T-11)."""
    return {"id": session, "source": {"subagent": {"thread_spawn": {"parent_thread_id": parent, "depth": 1}}}}


def test_codex_measures_window_and_project_without_duplicate_tokens(tmp_path, meter):
    sessions = tmp_path / "sessions"
    meter("start", "codex", source=sessions)
    event = codex_usage(STAMP, 1100, 300, 100, 90, 1500)
    codex_log(sessions, "2026-11-23", "resumed", tmp_path, [
        codex_usage("2026-11-24T11:59:59Z", 300, 0, 0, 10, 310), event, event,
        codex_usage("2026-11-24T12:10:01Z", 1000, 0, 0, 300, 2800)])
    codex_log(sessions, "2026-11-24", "subagent", tmp_path, [
        codex_usage(STAMP, 800, 200, 0, 20, 820)])
    codex_log(sessions, "2026-11-24", "other", tmp_path / "other", [event])
    receipt = meter("close", None, at=END)
    assert receipt["fuente"] == "medido"
    assert receipt["tokens_reales"] == {
        "entrada": 1300, "salida": 110, "cache_creacion": 100, "cache_lectura": 500, "respuestas": 2}
    assert receipt["horas_ia"] == 1.51
    assert receipt["transcripts_leidos"] == 2
    assert receipt["medicion_persistida"]


def test_codex_explicit_close_recovers_pre_fix_marker(tmp_path, meter, monkeypatch):
    codex_home = tmp_path / "codex"
    monkeypatch.setenv("CODEX_HOME", str(codex_home))
    meter("start", None, source=tmp_path / "claude")
    codex_log(codex_home / "sessions", "2026-11-24", "current", tmp_path, [
        codex_usage(STAMP, 300, 200, 0, 50, 350)])
    receipt = meter("close", "codex", at=END)
    assert receipt["fuente"] == "medido"
    assert receipt["tokens_reales"]["respuestas"] == 1
    repeated = meter("close", None, at=END)
    assert repeated["tokens_reales"] == receipt["tokens_reales"]
    assert repeated["fuente_id"] == receipt["fuente_id"]


@pytest.mark.parametrize("thread_env", [False, True])
def test_resumed_sessions(tmp_path, meter, monkeypatch, thread_env):
    sessions = tmp_path / "sessions"
    thread = "00000000-0000-0000-0000-000000000001"
    if thread_env:
        monkeypatch.setenv("CODEX_THREAD_ID", thread)
    day = datetime.fromisoformat(START).date()
    before = codex_usage("2026-11-20T09:00:00Z", 50, 0, 0, 10, 60)
    event = codex_usage(STAMP, 300, 200, 0, 50, 410)
    for age in range(4, 65):
        codex_log(sessions, str(day - timedelta(days=age)), "history", tmp_path, [before])
    old = codex_log(sessions, str(day - timedelta(days=3)), f"rollout-{thread}", tmp_path, [before])
    original = Path.open
    opened = []

    def counted(path, *args, **kwargs):
        if path.suffix == ".jsonl" and "r" in (args[0] if args else kwargs.get("mode", "r")):
            opened.append(path)
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", counted)
    meter("start", "codex", source=sessions)
    old_stat = old.stat()
    with old.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(event) + "\n")
    os.utime(old, ns=(old_stat.st_atime_ns, old_stat.st_mtime_ns))
    # T-11: a subagent spawned by the thread belongs to its session, with or without identity.
    current = codex_log(sessions, str(day), "sibling", tmp_path, [event], meta=spawned(CHILD, thread))
    first = meter("close", None, at=END)
    assert first["tokens_reales"] == dict(entrada=200, salida=100, cache_creacion=0,
                                          cache_lectura=400, respuestas=2)
    assert first["tokens_cobertura"] == "completa"
    again = meter("close", None, at=END)
    assert again["tokens_reales"] == first["tokens_reales"]
    assert opened.count(old) == opened.count(current) == 1 and len(opened) == 2
    # Appending the previous cumulative sample then one new sample crosses the cursor.
    with old.open("a", encoding="utf-8") as stream:
        for record in (event, codex_usage(END, 80, 0, 0, 5, 495)):
            stream.write(json.dumps(record) + "\n")
    extended = meter("close", None, at=END)
    assert extended["tokens_reales"] == dict(entrada=280, salida=105, cache_creacion=0,
                                             cache_lectura=400, respuestas=3)
    assert opened.count(old) == 2 and opened.count(current) == 1


def test_index_is_private_and_legacy_index_is_ignored(tmp_path, meter, private_cache):
    meter("start", "codex", source=tmp_path / "sessions")
    assert not list(tmp_path.rglob("*.codex-index.json"))
    assert len(list(private_cache.rglob("*.codex-index.json"))) == 1
    repo = Path(__file__).resolve().parents[2]
    result = subprocess.run(
        ["git", "check-ignore", "nested/.claude/usage-state.json.legacy.codex-index.json"],
        cwd=repo, capture_output=True, check=False,
    )
    assert result.returncode == 0, result.stderr


def test_prunes_expired_closed_index_and_preserves_repeat(tmp_path, meter, private_cache):
    sessions = tmp_path / "sessions"
    cache = private_cache
    old = codex_log(sessions, "2026-11-20", "resumed", tmp_path,
                    [codex_usage("2026-11-20T09:00:00Z", 1, 0, 0, 1, 2)])
    meter("start", "codex", source=sessions)
    stat = old.stat()
    with old.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(codex_usage(STAMP, 100, 0, 0, 10, 112)) + "\n")
    os.utime(old, ns=(stat.st_atime_ns, stat.st_mtime_ns))
    first = meter("close", None, at=END)
    assert first["tokens_reales"]["respuestas"] == 1
    meter("start", "codex", source=sessions, artifact="open", at="2026-12-01T12:00:00Z")
    opened, = (path for path in cache.rglob("*.codex-index.json") if ".closed." not in path.name)
    recent = datetime.fromisoformat("2026-12-01T12:00:00Z").timestamp()
    os.utime(opened, (recent, recent))
    meter("start", "codex", source=sessions, artifact="different", at="2026-12-25T12:00:00Z")
    assert len(list(cache.rglob("*.closed.codex-index.json"))) == 0
    assert len(list(cache.rglob("*.codex-index.json"))) == 2  # still open + newest
    repeat = meter("close", None, at=END)
    assert repeat["tokens_reales"] == first["tokens_reales"]
    assert repeat["ventana_id"] == first["ventana_id"]


@pytest.mark.parametrize("error", [RuntimeError, OSError, KeyError])
@pytest.mark.parametrize("with_store", [True, False])
def test_no_home_keeps_start_and_close_markers(tmp_path, meter, monkeypatch, error, with_store):
    def no_home(cls):
        raise error("home unavailable")

    monkeypatch.setattr(Path, "home", classmethod(no_home))
    monkeypatch.delenv("CODEX_HOME", raising=False)
    sessions = tmp_path / "sessions" if with_store else None
    if sessions:
        codex_log(sessions, "2026-11-24", "current", tmp_path, [codex_usage(STAMP, 10, 0, 0, 5, 15)])
    started = meter("start", "codex", source=sessions)
    assert started["marker_saved"]
    assert any("caché privada" in warning for warning in started["avisos"])
    receipt = meter("close", "codex", at=END)
    assert receipt["tokens_cobertura"] == "parcial"
    assert any("caché privada" in warning for warning in receipt["avisos"])
    if with_store:
        assert receipt["tokens_reales"]["respuestas"] == 1
    marker = json.loads((tmp_path / "state.json").read_text(encoding="utf-8"))["fixture"]
    assert marker["ultimoCierre"] == END


def test_prune_race_does_not_discard_new_index(tmp_path, meter, private_cache, monkeypatch):
    sessions = tmp_path / "sessions"
    meter("start", "codex", source=sessions)
    meter("close", "codex", at=END)
    stale, = private_cache.rglob("*.closed.codex-index.json")
    original = Path.lstat

    def concurrent_unlink(path):
        if path == stale:
            path.unlink()
        return original(path)

    monkeypatch.setattr(Path, "lstat", concurrent_unlink)
    started = meter("start", "codex", source=sessions, at="2026-12-26T12:00:00Z")
    marker = json.loads((tmp_path / "state.json").read_text(encoding="utf-8"))["fixture"]
    assert started["marker_saved"]
    assert [path.name for path in private_cache.rglob("*.codex-index.json")] == [
        f'{marker["ventana_id"]}.codex-index.json']


def test_prunes_abandoned_open_index(tmp_path, meter, private_cache):
    sessions = tmp_path / "sessions"
    meter("start", "codex", source=sessions, artifact="abandoned")
    stale, = private_cache.rglob("*.codex-index.json")
    old = datetime.fromisoformat(START).timestamp()
    os.utime(stale, (old, old))
    meter("start", "codex", source=sessions, artifact="recent", at="2026-12-24T12:00:00Z")
    recent, = set(private_cache.rglob("*.codex-index.json")) - {stale}
    boundary = datetime.fromisoformat("2026-11-25T12:00:00Z").timestamp()
    os.utime(recent, (boundary, boundary))
    meter("start", "codex", source=sessions, at="2026-12-25T12:00:00Z")
    assert not stale.exists()
    assert recent.is_file()


def test_codex_limits_days_and_skips_stale_files(tmp_path, meter, monkeypatch):
    sessions = tmp_path / "sessions"
    day = datetime.fromisoformat(START).date()
    stale = codex_usage("2026-11-20T09:00:00Z", 30, 0, 0, 5, 35)
    for age in range(3, 65):
        codex_log(sessions, str(day - timedelta(days=age)), "history", tmp_path, [stale])
    meter("start", "codex", source=sessions)
    # A new path outside the measurement dates can appear after start, even with old mtime.
    active = codex_log(sessions, str(day - timedelta(days=7)), "resumed", tmp_path,
                       [codex_usage(STAMP, 100, 0, 0, 10, 110)])
    opened = []
    original = Path.open

    def counted(path, *args, **kwargs):
        if path.suffix == ".jsonl":
            opened.append(path)
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", counted)
    receipt = meter("close", None, at=END)
    assert opened == [active]
    assert receipt["tokens_reales"]["respuestas"] == 1


def test_cold_history_warns_and_includes_thread(tmp_path, meter, monkeypatch):
    sessions = tmp_path / "sessions"
    thread = "00000000-0000-0000-0000-000000000001"
    monkeypatch.setenv("CODEX_THREAD_ID", thread)
    event = codex_usage(STAMP, 300, 200, 0, 50, 350)
    for day, name in [("2026-11-20", "unindexed"), ("2026-11-21", f"rollout-{thread}"),
                      ("2026-11-24", "today")]:
        codex_log(sessions, day, name, tmp_path, [event], mtime=STAMP if name == "today" else "2026-11-20T09:00:00Z")
    # Existing v2 marker predating the Codex inventory.
    marker = {"version": 2, "inicio": START, "runtime": "codex", "offsets": {},
              "transcriptDir": str(sessions)}
    (tmp_path / "state.json").write_text(json.dumps({"fixture": marker}), encoding="utf-8")
    receipt = meter("close", None, at=END)
    # T-11 fix1: the marker predates T-11 (no `sesion`), so the closing CODEX_THREAD_ID only locates the
    # active rollout in a cold directory, as before T-11; it never becomes the attribution identity.
    assert receipt["tokens_reales"]["respuestas"] == 2
    assert receipt.get("tokens_atribucion") == "proyecto"
    assert receipt["tokens_cobertura"] == "parcial"
    assert any("parcial" in warning for warning in receipt["avisos"])


def test_explicit_claude_runtime_overrides_global_codex(tmp_path, meter, monkeypatch):
    monkeypatch.setenv("CUSTOM_AGENTS_RUNTIME", "codex")
    source = tmp_path / "claude"
    source.mkdir()
    meter("start", "claude", source=source)
    log = source / "session.jsonl"
    log.write_text(json.dumps({"timestamp": STAMP, "type": "assistant", "message": {
        "id": "fixture", "usage": {"input_tokens": 12, "output_tokens": 8},
    }}) + "\n", encoding="utf-8")
    receipt = meter("close", "claude", at=END)
    assert receipt["fuente"] == "medido"
    assert receipt["tokens_reales"]["entrada"] == 12


def opencode_fixture(path, project):
    with sqlite3.connect(path) as db:
        db.executescript("""
            CREATE TABLE session_v2 (id TEXT PRIMARY KEY, directory TEXT);
            CREATE TABLE session_message (
                id TEXT PRIMARY KEY, session_id TEXT, type TEXT, time_created INTEGER,
                time_updated INTEGER, data TEXT);
        """)
        db.executemany("INSERT INTO session_v2 VALUES (?, ?)", [
            ("target", str(project)), ("foreign", str(project / "other"))])
        tokens = {"input": 400, "output": 60, "reasoning": 40, "cache": {"read": 200, "write": 10}}
        for index, (session, kind, time, usage) in enumerate([
            ("target", "assistant", "2026-11-24T11:59:59Z", tokens),
            ("target", "assistant", STAMP, tokens),
            ("target", "assistant", END, tokens),
            ("target", "assistant", "2026-11-24T12:10:01Z", tokens),
            ("target", "assistant", None, tokens),
            ("target", "assistant", STAMP, None),
            ("foreign", "assistant", STAMP, tokens),
            ("target", "user", STAMP, tokens),
        ]):
            completed = int(datetime.fromisoformat(time.replace("Z", "+00:00")).timestamp() * 1000) if time else None
            data = {"time": {"completed": completed}, "tokens": usage, "text": "synthetic text"}
            db.execute("INSERT INTO session_message VALUES (?, ?, ?, ?, ?, ?)",
                       (str(index), session, kind, 1, 2, json.dumps(data)))


def test_opencode_measures_completed_messages_for_project_and_window(tmp_path, meter):
    store = tmp_path / "opencode"
    meter("start", "opencode", source=store)
    store.mkdir()
    opencode_fixture(store / "opencode.db", tmp_path)
    receipt = meter("close", "opencode", at=END)
    assert receipt["fuente"] == "medido"
    assert receipt["tokens_reales"] == {
        "entrada": 800, "salida": 200, "cache_creacion": 20, "cache_lectura": 400, "respuestas": 2}
    assert receipt["horas_ia"] == 1.02
    assert "synthetic text" not in json.dumps(receipt)


@pytest.mark.parametrize("runtime,expected", [
    ("codex", "estimado"), ("opencode", "no-disponible"),
])
def test_missing_native_source_never_reports_measured_zero(tmp_path, meter, runtime, expected):
    missing = tmp_path / "missing"
    meter("start", runtime, source=missing)
    receipt = meter("close", runtime, at=END)
    assert receipt["fuente"] == expected
    assert receipt["tokens_reales"] is None and receipt["horas_ia"] is None
    assert any(runtime.lower() in warning.lower() for warning in receipt["avisos"])


# ------------------------------------------- T-11: overlapping sessions in the same project


def codex_tree(sessions, cwd):
    """Thread, its subagent, a nested subagent and a foreign session of the same cwd, all overlapping."""
    codex_log(sessions, "2026-11-24", f"rollout-2026-11-24T11-00-00-{THREAD}", cwd,
              [codex_usage(STAMP, 100, 0, 0, 10, 110)], mtime=STAMP)
    codex_log(sessions, "2026-11-24", "rollout-child", cwd, [codex_usage(STAMP, 20, 0, 0, 2, 22)],
              mtime=STAMP, meta=spawned(CHILD, THREAD))
    codex_log(sessions, "2026-11-24", "rollout-grandchild", cwd, [codex_usage(STAMP, 3, 0, 0, 1, 4)],
              mtime=STAMP, meta=spawned(GRANDCHILD, CHILD))
    codex_log(sessions, "2026-11-24", f"rollout-2026-11-24T11-30-00-{FOREIGN}", cwd,
              [codex_usage(STAMP, 5000, 0, 0, 500, 5500)], mtime=STAMP)


def test_codex_sesiones_simultaneas_thread_counts_only_its_tree(tmp_path, meter, monkeypatch):
    sessions = tmp_path / "sessions"
    monkeypatch.setenv("CODEX_THREAD_ID", THREAD)
    meter("start", "codex", source=sessions)
    codex_tree(sessions, tmp_path)
    receipt = meter("close", None, at=END)
    assert receipt["fuente"] == "medido"
    assert receipt["tokens_reales"] == dict(entrada=123, salida=13, cache_creacion=0,
                                            cache_lectura=0, respuestas=3)
    assert receipt.get("tokens_atribucion") == "sesion"
    assert receipt["tokens_cobertura"] == "completa"


def test_codex_sesiones_simultaneas_without_identity_is_partial(tmp_path, meter):
    sessions = tmp_path / "sessions"
    meter("start", "codex", source=sessions)
    codex_tree(sessions, tmp_path)
    receipt = meter("close", None, at=END)
    assert receipt["fuente"] == "medido"
    assert receipt["tokens_reales"]["respuestas"] == 4
    assert receipt.get("tokens_atribucion") == "proyecto"
    assert receipt["tokens_cobertura"] == "parcial"
    assert any("2 sesiones" in warning and "proyecto" in warning for warning in receipt["avisos"])


def test_codex_sesiones_simultaneas_one_tree_without_identity_is_complete(tmp_path, meter):
    sessions = tmp_path / "sessions"
    meter("start", "codex", source=sessions)
    codex_tree(sessions, tmp_path)
    next(sessions.rglob(f"*-{FOREIGN}.jsonl")).unlink()
    receipt = meter("close", None, at=END)
    assert receipt["tokens_reales"]["respuestas"] == 3
    assert receipt.get("tokens_atribucion") == "proyecto"
    assert receipt["tokens_cobertura"] == "completa"


def test_codex_sesiones_simultaneas_thread_not_found_degrades(tmp_path, meter, monkeypatch):
    sessions = tmp_path / "sessions"
    monkeypatch.setenv("CODEX_THREAD_ID", "00000000-0000-0000-0000-0000000000ee")
    meter("start", "codex", source=sessions)
    codex_tree(sessions, tmp_path)
    receipt = meter("close", None, at=END)
    assert receipt["tokens_cobertura"] == "parcial"
    assert receipt.get("tokens_atribucion") == "proyecto"
    assert any("no localizada" in warning for warning in receipt["avisos"])


def opencode_sessions(path, project, parent_column=True):
    with sqlite3.connect(path) as db:
        columns = "id TEXT PRIMARY KEY, directory TEXT" + (", parent_id TEXT" if parent_column else "")
        db.executescript(f"""
            CREATE TABLE session_v2 ({columns});
            CREATE TABLE session_message (
                id TEXT PRIMARY KEY, session_id TEXT, type TEXT, time_created INTEGER,
                time_updated INTEGER, data TEXT);
        """)
        for session, parent in (("main", None), ("task", "main"), ("other", None)):
            values = (session, str(project), parent) if parent_column else (session, str(project))
            db.execute(f"INSERT INTO session_v2 VALUES ({', '.join('?' * len(values))})", values)
        completed = int(datetime.fromisoformat(STAMP.replace("Z", "+00:00")).timestamp() * 1000)
        for index, session in enumerate(("main", "task", "other")):
            data = {"time": {"completed": completed}, "tokens": {
                "input": 10 ** (index + 1), "output": 1, "reasoning": 0, "cache": {"read": 0, "write": 0}}}
            db.execute("INSERT INTO session_message VALUES (?, ?, ?, ?, ?, ?)",
                       (str(index), session, "assistant", 1, 2, json.dumps(data)))


@pytest.mark.parametrize("parent_column", [True, False])
def test_opencode_sesiones_simultaneas_without_identity_is_partial(tmp_path, meter, parent_column):
    store = tmp_path / "opencode"
    meter("start", "opencode", source=store)
    store.mkdir()
    opencode_sessions(store / "opencode.db", tmp_path, parent_column)
    receipt = meter("close", "opencode", at=END)
    assert receipt["fuente"] == "medido"
    assert receipt["tokens_reales"]["entrada"] == 1110
    assert receipt.get("tokens_atribucion") == "proyecto"
    assert receipt["tokens_cobertura"] == "parcial"
    expected = "2 sesiones" if parent_column else "3 sesiones"
    assert any(expected in warning and "proyecto" in warning for warning in receipt["avisos"])


def test_opencode_sesiones_simultaneas_child_session_is_same_tree(tmp_path, meter):
    store = tmp_path / "opencode"
    meter("start", "opencode", source=store)
    store.mkdir()
    opencode_sessions(store / "opencode.db", tmp_path)
    with sqlite3.connect(store / "opencode.db") as db:
        db.execute("DELETE FROM session_message WHERE session_id = 'other'")
    receipt = meter("close", "opencode", at=END)
    assert receipt["tokens_reales"]["entrada"] == 110
    assert receipt.get("tokens_atribucion") == "proyecto"
    assert receipt["tokens_cobertura"] == "completa"


def claude_record(message, stamp=STAMP, tokens=10, command=None, prompt=None):
    content = []
    if command is not None:
        content.append({"type": "tool_use", "name": "Bash", "input": {"command": command}})
    if prompt is not None:
        content.append({"type": "tool_use", "name": "Agent", "input": {"prompt": prompt}})
    return json.dumps({"type": "assistant", "timestamp": stamp, "message": {
        "id": message, "content": content, "usage": {"input_tokens": tokens, "output_tokens": 1}}}) + "\n"


def append(path, *lines):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as stream:
        stream.writelines(lines)


SESSION = "11111111-1111-1111-1111-111111111111"
OTHER = "22222222-2222-2222-2222-222222222222"
START_CMD = 'python3 "$SHAREDKIT/usage-meter.py" start --runtime claude --artefacto "fixture"'
BEFORE = "2026-11-24T11:59:58Z"


def test_claude_sesiones_simultaneas_parallel_subagent_counts_only_its_transcript(tmp_path, meter):
    """Session S dispatches subagents A (measures `fixture`) and B (another task) in parallel while a
    second session X works on the same checkout. Only A's transcript belongs to the window."""
    source = tmp_path / "claude"
    main = source / f"{SESSION}.jsonl"
    agent_a = source / SESSION / "subagents" / "agent-a.jsonl"
    agent_b = source / SESSION / "subagents" / "agent-b.jsonl"
    append(main, claude_record("s0", BEFORE, prompt=f"Run: {START_CMD}"))
    append(agent_a, claude_record("a0", BEFORE, command=START_CMD))
    append(agent_b, claude_record("b0", BEFORE, command=START_CMD.replace('"fixture"', '"fixture-2"')))
    meter("start", "claude", source=source)
    append(agent_a, claude_record("a1", tokens=100))
    append(agent_b, claude_record("b1", tokens=1000))
    append(main, claude_record("s1", tokens=10000))
    append(source / f"{OTHER}.jsonl", claude_record("x1", tokens=50000))
    receipt = meter("close", "claude", at=END)
    assert receipt["fuente"] == "medido"
    assert receipt["tokens_reales"]["entrada"] == 100
    assert receipt.get("tokens_atribucion") == "agente"
    assert receipt["tokens_cobertura"] == "completa"
    assert receipt["transcripts_leidos"] == 1


def test_claude_sesiones_simultaneas_owner_written_after_start(tmp_path, meter):
    """Without eager flush the start call may reach the transcript after the snapshot."""
    source = tmp_path / "claude"
    agent_a = source / SESSION / "subagents" / "agent-a.jsonl"
    meter("start", "claude", source=source)
    append(agent_a, claude_record("a0", "2026-11-24T12:00:01Z", command=START_CMD),
           claude_record("a1", tokens=100))
    append(source / SESSION / "subagents" / "agent-b.jsonl", claude_record("b1", tokens=1000))
    receipt = meter("close", "claude", at=END)
    assert receipt["tokens_reales"]["entrada"] == 110
    assert receipt.get("tokens_atribucion") == "agente"


def test_claude_sesiones_simultaneas_session_identity_excludes_other_session(tmp_path, meter, monkeypatch):
    source = tmp_path / "claude"
    main = source / f"{SESSION}.jsonl"
    append(main, claude_record("s0", BEFORE))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", SESSION)
    meter("start", "claude", source=source)
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID")   # the marker keeps the identity seen at start
    append(main, claude_record("s1", tokens=100))
    append(source / SESSION / "subagents" / "agent-a.jsonl", claude_record("a1", tokens=20))
    append(source / f"{OTHER}.jsonl", claude_record("x1", tokens=50000))
    receipt = meter("close", "claude", at=END)
    assert receipt["tokens_reales"]["entrada"] == 120
    assert receipt.get("tokens_atribucion") == "sesion"
    assert receipt["tokens_cobertura"] == "completa"


def test_claude_sesiones_simultaneas_without_identity_is_partial(tmp_path, meter):
    source = tmp_path / "claude"
    meter("start", "claude", source=source)
    append(source / f"{SESSION}.jsonl", claude_record("s1", tokens=100))
    append(source / f"{OTHER}.jsonl", claude_record("x1", tokens=50000))
    receipt = meter("close", "claude", at=END)
    assert receipt["fuente"] == "medido"
    assert receipt["tokens_reales"]["entrada"] == 50100
    assert receipt.get("tokens_atribucion") == "proyecto"
    assert receipt["tokens_cobertura"] == "parcial"
    assert any("2 sesiones" in warning and "proyecto" in warning for warning in receipt["avisos"])


def subagents(source, plan):
    for name, stamps in plan:
        append(source / SESSION / "subagents" / f"agent-{name}.jsonl",
               *(claude_record(f"{name}{i}", stamp) for i, stamp in enumerate(stamps)))


def test_claude_sesiones_simultaneas_overlapping_subagents_without_owner_is_partial(tmp_path, meter,
                                                                                     monkeypatch):
    source = tmp_path / "claude"
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", SESSION)
    meter("start", "claude", source=source)
    append(source / f"{SESSION}.jsonl", claude_record("s1", tokens=1))
    subagents(source, [("a", ("2026-11-24T12:01:00Z", "2026-11-24T12:06:00Z")),
                       ("b", ("2026-11-24T12:02:00Z", "2026-11-24T12:07:00Z"))])
    receipt = meter("close", "claude", at=END)
    assert receipt.get("tokens_atribucion") == "sesion"
    assert receipt["tokens_cobertura"] == "parcial"
    assert any("simultáneos" in warning for warning in receipt["avisos"])


def test_claude_sesiones_simultaneas_sequential_subagents_stay_complete(tmp_path, meter, monkeypatch):
    source = tmp_path / "claude"
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", SESSION)
    meter("start", "claude", source=source)
    subagents(source, [("a", ("2026-11-24T12:01:00Z", "2026-11-24T12:02:00Z")),
                       ("b", ("2026-11-24T12:03:00Z", "2026-11-24T12:04:00Z"))])
    receipt = meter("close", "claude", at=END)
    assert receipt["tokens_reales"]["respuestas"] == 4
    assert receipt.get("tokens_atribucion") == "sesion"
    assert receipt["tokens_cobertura"] == "completa"


def test_claude_sesiones_simultaneas_unknown_identity_is_partial(tmp_path, meter, monkeypatch):
    source = tmp_path / "claude"
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "33333333-3333-3333-3333-333333333333")
    meter("start", "claude", source=source)
    append(source / f"{SESSION}.jsonl", claude_record("s1", tokens=100))
    receipt = meter("close", "claude", at=END)
    assert receipt["fuente"] == "medido"
    assert receipt.get("tokens_atribucion") == "proyecto"
    assert receipt["tokens_cobertura"] == "parcial"
    assert any("no localizada" in warning for warning in receipt["avisos"])


def test_codex_sesiones_simultaneas_idle_thread_degrades_to_estimate(tmp_path, meter, monkeypatch):
    """The thread is located but did not use the model in the window: the foreign session's usage is
    not borrowed; the close degrades to an estimate with a warning and never blocks."""
    sessions = tmp_path / "sessions"
    monkeypatch.setenv("CODEX_THREAD_ID", THREAD)
    meter("start", "codex", source=sessions)
    codex_log(sessions, "2026-11-24", f"rollout-2026-11-24T11-00-00-{THREAD}", tmp_path,
              [codex_usage("2026-11-24T11:00:00Z", 100, 0, 0, 10, 110)], mtime=STAMP)
    codex_log(sessions, "2026-11-24", f"rollout-2026-11-24T11-30-00-{FOREIGN}", tmp_path,
              [codex_usage(STAMP, 5000, 0, 0, 500, 5500)], mtime=STAMP)
    receipt = meter("close", None, at=END)
    assert receipt["fuente"] == "estimado"
    assert receipt["tokens_reales"] is None and receipt["horas_ia"] is None
    assert any("sin contadores" in warning for warning in receipt["avisos"])


# ------------------------------------------- T-11 fix1: gaps 1 and 3-7 of review attempt 1


def test_claude_sesiones_simultaneas_main_owner_with_overlapping_subagents_is_partial(tmp_path, meter,
                                                                                     monkeypatch):
    """Gap 1: the main session runs `start` and dispatches two implementers in parallel. Nothing ties
    a subagent transcript to the task key, so the window cannot claim a complete measurement."""
    source = tmp_path / "claude"
    main = source / f"{SESSION}.jsonl"
    append(main, claude_record("s0", BEFORE, command=START_CMD))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", SESSION)
    meter("start", "claude", source=source)
    append(main, claude_record("s1", "2026-11-24T12:00:30Z", 10))
    append(source / SESSION / "subagents" / "agent-a.jsonl",
           claude_record("a1", "2026-11-24T12:01:00Z", 100), claude_record("a2", "2026-11-24T12:06:00Z", 100))
    append(source / SESSION / "subagents" / "agent-b.jsonl",
           claude_record("b1", "2026-11-24T12:02:00Z", 5000), claude_record("b2", "2026-11-24T12:07:00Z", 5000))
    receipt = meter("close", "claude", at=END)
    assert receipt["tokens_reales"]["entrada"] == 10210
    assert receipt.get("tokens_atribucion") == "sesion"
    assert receipt["tokens_cobertura"] == "parcial"
    assert any("simultáneos" in warning for warning in receipt["avisos"])


def test_claude_sesiones_simultaneas_main_owner_with_one_subagent_stays_complete(tmp_path, meter):
    """The orchestrator plus ONE implementer at a time is the normal case: the session is the task."""
    source = tmp_path / "claude"
    main = source / f"{SESSION}.jsonl"
    append(main, claude_record("s0", BEFORE, command=START_CMD))
    meter("start", "claude", source=source)
    append(main, claude_record("s1", "2026-11-24T12:00:30Z", 10))
    append(source / SESSION / "subagents" / "agent-a.jsonl",
           claude_record("a1", "2026-11-24T12:01:00Z", 100), claude_record("a2", "2026-11-24T12:06:00Z", 100))
    receipt = meter("close", "claude", at=END)
    assert receipt["tokens_reales"]["entrada"] == 210
    assert receipt.get("tokens_atribucion") == "sesion"
    assert receipt["tokens_cobertura"] == "completa"


def test_claude_sesiones_simultaneas_old_marker_ignores_closing_identity(tmp_path, meter, monkeypatch):
    """Gap 4: a marker without `sesion` never adopts the identity of whoever closes it. The `start`
    found in session S still owns the window, and closing from another session is a handover."""
    source = tmp_path / "claude"
    main = source / f"{SESSION}.jsonl"
    append(main, claude_record("s0", BEFORE, command=START_CMD))
    append(source / f"{OTHER}.jsonl", claude_record("o0", "2026-11-20T10:00:00Z"))
    meter("start", "claude", source=source)
    assert "sesion" not in json.loads((tmp_path / "state.json").read_text("utf-8"))["fixture"]
    append(main, claude_record("s1", tokens=700))
    append(source / f"{OTHER}.jsonl", claude_record("o1", "2026-11-24T12:08:00Z", 30))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", OTHER)
    receipt = meter("close", "claude", at=END)
    assert receipt["tokens_reales"]["entrada"] == 700
    assert receipt["tokens_cobertura"] == "parcial"
    assert any("relevo" in warning for warning in receipt["avisos"])


def test_claude_sesiones_simultaneas_old_marker_without_owner_is_project(tmp_path, meter, monkeypatch):
    """Gap 4: without an owner, an old marker is attributed by project, as before T-11."""
    source = tmp_path / "claude"
    meter("start", "claude", source=source)
    append(source / f"{SESSION}.jsonl", claude_record("s1", tokens=700))
    append(source / f"{OTHER}.jsonl", claude_record("o1", "2026-11-24T12:08:00Z", 30))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", OTHER)
    receipt = meter("close", "claude", at=END)
    assert receipt["tokens_reales"]["entrada"] == 730
    assert receipt.get("tokens_atribucion") == "proyecto"
    assert receipt["tokens_cobertura"] == "parcial"


def test_claude_sesiones_simultaneas_handover_to_other_session_is_partial(tmp_path, meter, monkeypatch):
    """Gap 5: the window opened in S is closed from O. Only S counts, and the handover is declared."""
    source = tmp_path / "claude"
    main = source / f"{SESSION}.jsonl"
    append(main, claude_record("s0", BEFORE, command=START_CMD))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", SESSION)
    meter("start", "claude", source=source)
    append(main, claude_record("s1", "2026-11-24T12:01:00Z", 200))
    append(source / f"{OTHER}.jsonl", claude_record("o1", "2026-11-24T12:08:00Z", 800))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", OTHER)
    receipt = meter("close", "claude", at=END)
    assert receipt["tokens_reales"]["entrada"] == 200
    assert receipt.get("tokens_atribucion") == "sesion"
    assert receipt["tokens_cobertura"] == "parcial"
    assert any("relevo" in warning for warning in receipt["avisos"])


@pytest.mark.parametrize("separator", [" && ", "; ", "\n", " | "])
def test_claude_sesiones_simultaneas_start_pattern_stays_in_one_command(tmp_path, meter, separator):
    """Gap 6: `start` of another key followed by `--artefacto <key>` in a later command is not the start."""
    source = tmp_path / "claude"
    agent_a = source / SESSION / "subagents" / "agent-a.jsonl"
    agent_b = source / SESSION / "subagents" / "agent-b.jsonl"
    append(agent_a, claude_record("a0", BEFORE, command=START_CMD))
    append(agent_b, claude_record("b0", "2026-11-24T11:59:59Z", command=(
        "python3 usage-meter.py start --artefacto other" + separator
        + "python3 task-brief.py --artefacto fixture")))
    meter("start", "claude", source=source)
    append(agent_a, claude_record("a1", tokens=100))
    append(agent_b, claude_record("b1", tokens=1000))
    receipt = meter("close", "claude", at=END)
    assert receipt["tokens_reales"]["entrada"] == 100
    assert receipt.get("tokens_atribucion") == "agente"


def test_codex_sesiones_simultaneas_counts_and_warns_only_included_sessions(tmp_path, meter, monkeypatch):
    """Gap 7: `transcripts_leidos` counts the thread tree only and the excluded session is announced."""
    sessions = tmp_path / "sessions"
    monkeypatch.setenv("CODEX_THREAD_ID", THREAD)
    meter("start", "codex", source=sessions)
    codex_tree(sessions, tmp_path)
    receipt = meter("close", None, at=END)
    assert receipt["tokens_reales"]["respuestas"] == 3
    assert receipt["transcripts_leidos"] == 3
    assert receipt["tokens_cobertura"] == "completa"
    assert any("excluida" in warning and "1 sesión" in warning for warning in receipt["avisos"])


def test_codex_sesiones_simultaneas_without_thread_spawn_is_partial(tmp_path, meter, monkeypatch):
    """Gap 7: no rollout carries `thread_spawn`, so a subagent of the thread is indistinguishable from
    a foreign session; with identity and more than one thread the coverage is partial."""
    sessions = tmp_path / "sessions"
    monkeypatch.setenv("CODEX_THREAD_ID", THREAD)
    meter("start", "codex", source=sessions)
    codex_log(sessions, "2026-11-24", f"rollout-2026-11-24T11-00-00-{THREAD}", tmp_path,
              [codex_usage(STAMP, 100, 0, 0, 10, 110)], mtime=STAMP)
    codex_log(sessions, "2026-11-24", "rollout-child", tmp_path, [codex_usage(STAMP, 20, 0, 0, 2, 22)],
              mtime=STAMP, meta={"id": CHILD})
    receipt = meter("close", None, at=END)
    assert receipt["tokens_reales"]["entrada"] == 100
    assert receipt["transcripts_leidos"] == 1
    assert receipt["tokens_cobertura"] == "parcial"
    assert any("thread_spawn" in warning for warning in receipt["avisos"])


def _modulo_meter():
    spec = importlib.util.spec_from_file_location("runtime_meter_ordenes", Path(__file__).with_name("usage-meter.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _registro_shell(orden):
    return {"type": "assistant", "message": {"content": [
        {"type": "tool_use", "name": "Bash", "input": {"command": orden}}]}}


@pytest.mark.parametrize("orden", [
    'python3 "$K/usage-meter.py" start --runtime claude ' + chr(92) + '\n  --artefacto "fixture"',
    'python "$K' + chr(92) + 'usage-meter.py" start --runtime claude `\r\n  --artefacto fixture',
    'python3 usage-meter.py start --runtime claude 2>&1 --artefacto fixture',
    'python3 usage-meter.py start --state "C:/R&D/estado.json" --artefacto fixture',
])
def test_sesiones_simultaneas_un_start_en_una_sola_orden_con_continuacion_o_redireccion_es_el_dueno(orden):
    r"""Revisión intento 2 de T-11, gap B1: la orden `start … --artefacto <clave>` partida con la continuación de
    bash (`\`) o de PowerShell (backtick), con `2>&1` o con un `&` entre comillas sigue siendo UNA orden: su
    transcript es el dueño de la ventana (antes del arreglo, el cierre sumaba la sesión principal como completa)."""
    mod = _modulo_meter()
    assert mod._es_start(_registro_shell(orden), mod._patron_start("fixture")), orden


@pytest.mark.parametrize("orden", [
    'python3 usage-meter.py start --artefacto otra && python3 task-brief.py --artefacto fixture',
    'python3 usage-meter.py start --artefacto otra; echo --artefacto fixture',
    'python3 usage-meter.py start --artefacto otra | grep --artefacto fixture',
    'python3 usage-meter.py start --artefacto otra\npython3 x.py --artefacto fixture',
])
def test_sesiones_simultaneas_un_start_de_otra_clave_seguido_de_otra_orden_no_es_el_dueno(orden):
    mod = _modulo_meter()
    assert not mod._es_start(_registro_shell(orden), mod._patron_start("fixture")), orden
