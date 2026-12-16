"""Observe the plugin's state changes over the authenticated console API."""
import hashlib
import json
import subprocess
import sys
import time

import pytest

from test_control_center_http import ROOT, login, request, server


@pytest.mark.parametrize("runtime", ["claude", "codex", "opencode"])
def test_task_transition_on_board_and_activity_within_seven_seconds(server, runtime):
    assert server.server_port != 8769
    root = server.workspaces["one"].root
    slug = "2026-10-31-pilot"
    plan = hashlib.sha256(slug.encode()).hexdigest()[:16]
    prefix = "/api/workspaces/one/"
    cookie = login(server)

    def get(route):
        status, _, raw = request(server, prefix + route, cookie=cookie)
        assert status == 200
        return json.loads(raw)

    assert "borrador" in json.dumps(get("plans/" + plan))
    assert get("activity").get("task_transitions", []) == []
    first = time.monotonic()
    result = subprocess.run([sys.executable, str(ROOT / "agent-kits/shared/usage-meter.py"),
        "start", "--artefacto", slug + "/T-01", "--runtime", runtime, "--state", "usage.json"],
        cwd=root, capture_output=True, encoding="utf-8", timeout=7)
    assert result.returncode == 0, result.stderr
    board_at = activity_at = None
    while time.monotonic() - first < 7 and (board_at is None or activity_at is None):
        if board_at is None and "en-progreso" in json.dumps(get("plans/" + plan)):
            board_at = time.monotonic() - first
        if activity_at is None:
            view = get("activity")
            for event in view.get("task_transitions", []):
                if event["task"] == "T-01" and event["to"] == "en-progreso":
                    assert event["runtime"] == runtime and event["from"] == "borrador"
                    assert first and view["runs"] == []
                    activity_at = time.monotonic() - first
        if board_at is None or activity_at is None:
            time.sleep(min(2, max(0, 7 - (time.monotonic() - first))))
    assert board_at is not None and board_at <= 7
    assert activity_at is not None and activity_at <= 7
    print(f"{runtime}: tablero {board_at:.3f} s, actividad {activity_at:.3f} s")


# --- índice lateral hash -> slug (P-05) --------------------------------------------------------

import importlib.util
from pathlib import Path

KIT = ROOT / "agent-kits" / "shared"
STATE_DIR = ".ledger-write"


def store():
    spec = importlib.util.spec_from_file_location("activity_store_under_test", KIT / "agent-activity-store.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def record(module, project, slug, task="T-01", before="borrador", after="en-progreso"):
    return module.record_task_transitions(project, slug, [(task, before, after)],
                                          runtime="claude", role="implementer", source="usage-meter")


def plan_hash(slug):
    return hashlib.sha256(slug.encode()).hexdigest()[:16]


def rows(project):
    return json.loads((Path(project) / STATE_DIR / "task-transitions.json").read_text(encoding="utf-8"))


def test_the_writer_keeps_a_side_index_from_plan_hash_to_initiative_slug(tmp_path):
    module = store()
    assert record(module, tmp_path, "2026-12-01-alpha")
    index = json.loads((tmp_path / STATE_DIR / "task-plans.json").read_text(encoding="utf-8"))
    assert index == {plan_hash("2026-12-01-alpha"): "2026-12-01-alpha"}


def test_the_transition_row_keeps_exactly_its_version_one_fields(tmp_path):
    module = store()
    assert record(module, tmp_path, "2026-12-01-alpha")
    for row in rows(tmp_path):
        assert row["schema_version"] == 1
        assert module._projection.valid_task_transition(row)
        assert "2026-12-01-alpha" not in json.dumps(row)


def test_an_earlier_writer_and_the_indexed_writer_lose_no_rows_over_each_other(tmp_path):
    module = store()
    assert record(module, tmp_path, "2026-12-01-alpha")
    path = tmp_path / STATE_DIR / "task-transitions.json"
    # An earlier writer knows only the transitions file: it appends a v1 row and never touches the index.
    old = json.loads(path.read_text(encoding="utf-8"))
    older = dict(old[0], plan=plan_hash("2026-12-02-beta"), task="T-02", observed_at=old[0]["observed_at"] - 1)
    path.write_text(json.dumps([older] + old, sort_keys=True, separators=(",", ":")), encoding="utf-8")
    assert record(module, tmp_path, "2026-12-03-gamma", task="T-03")
    assert [row["task"] for row in rows(tmp_path)] == ["T-02", "T-01", "T-03"]
    index = json.loads((tmp_path / STATE_DIR / "task-plans.json").read_text(encoding="utf-8"))
    assert index[plan_hash("2026-12-03-gamma")] == "2026-12-03-gamma"
    assert index[plan_hash("2026-12-01-alpha")] == "2026-12-01-alpha"
    assert plan_hash("2026-12-02-beta") not in index  # an old row without index entry stays resolvable only by hashing folders


def test_an_unreadable_index_never_blocks_a_transition_and_is_rebuilt(tmp_path):
    module = store()
    (tmp_path / STATE_DIR).mkdir()
    (tmp_path / STATE_DIR / "task-plans.json").write_text("{not json", encoding="utf-8")
    assert record(module, tmp_path, "2026-12-01-alpha")
    assert len(rows(tmp_path)) == 1
    assert json.loads((tmp_path / STATE_DIR / "task-plans.json").read_text(encoding="utf-8")) == {
        plan_hash("2026-12-01-alpha"): "2026-12-01-alpha"}


def test_the_index_only_keeps_plans_that_still_have_transitions(tmp_path):
    module = store()
    assert record(module, tmp_path, "2026-12-01-alpha")
    path = tmp_path / STATE_DIR / "task-transitions.json"
    stale = rows(tmp_path)
    stale[0]["observed_at"] = 1.0  # outside the retention window
    path.write_text(json.dumps(stale), encoding="utf-8")
    assert record(module, tmp_path, "2026-12-02-beta", task="T-02")
    index = json.loads((tmp_path / STATE_DIR / "task-plans.json").read_text(encoding="utf-8"))
    assert index == {plan_hash("2026-12-02-beta"): "2026-12-02-beta"}


def test_the_ledger_writer_creates_the_index_through_the_public_command(tmp_path):
    slug = "2026-12-04-fixture"
    ledger = tmp_path / "docs" / "roadmap" / slug / "tasks.md"
    ledger.parent.mkdir(parents=True)
    ledger.write_text("# Fixture\n\n> Ledger canónico.\n\n## Resumen de progreso\n\n"
                      "| Fase | Completadas | Total | Progreso |\n|---|---|---|---|\n"
                      "| Fase 1 — Fixture | 0 | 1 | 0.0% |\n| **TOTAL** | **0** | **1** | **0.0%** |\n\n"
                      "## Fase 1 — Fixture\n\n**Estado**: borrador · **Est.**: 1h\n\n"
                      "### T-01 — First\n\n- **Estado**: borrador\n\n**Criterios de aceptación**\n- [x] Verified.\n",
                      encoding="utf-8")
    result = subprocess.run([sys.executable, str(KIT / "ledger-write.py"), "state", str(ledger),
                             "--task", "T-01", "--state", "en-progreso", "--json"],
                            cwd=tmp_path, capture_output=True, encoding="utf-8", timeout=20)
    assert result.returncode == 0, result.stderr
    index = json.loads((tmp_path / STATE_DIR / "task-plans.json").read_text(encoding="utf-8"))
    assert index == {plan_hash(slug): slug}


# --- estado de lectura de las transiciones (CA-11) -----------------------------------------------------------

def test_reading_distinguishes_no_events_from_an_unreadable_file(tmp_path):
    module = store()
    absent = module.task_transitions_state(tmp_path)
    assert (absent["status"], absent["transitions"]) == ("ok", [])
    (tmp_path / STATE_DIR).mkdir()
    path = tmp_path / STATE_DIR / "task-transitions.json"
    path.write_text("[]", encoding="utf-8")
    empty = module.task_transitions_state(tmp_path)
    assert (empty["status"], empty["transitions"]) == ("ok", [])
    path.write_text("{broken", encoding="utf-8")
    broken = module.task_transitions_state(tmp_path)
    assert (broken["status"], broken["transitions"]) == ("unreadable", [])


def test_reading_returns_the_side_index_next_to_the_rows(tmp_path):
    module = store()
    assert record(module, tmp_path, "2026-12-01-alpha")
    state = module.task_transitions_state(tmp_path)
    assert state["status"] == "ok" and len(state["transitions"]) == 1
    assert state["plans"] == {plan_hash("2026-12-01-alpha"): "2026-12-01-alpha"}


def test_the_earlier_reader_still_lists_the_rows_of_a_file_that_has_a_side_index(tmp_path):
    module = store()
    assert record(module, tmp_path, "2026-12-01-alpha")
    assert record(module, tmp_path, "2026-12-02-beta", task="T-02")
    assert [row["task"] for row in module.task_transitions(tmp_path)] == ["T-01", "T-02"]
    assert all(set(row) == module._projection.TASK_EVENT_FIELDS for row in module.task_transitions(tmp_path))


# --- un indice ilegible nunca oculta las filas (fix1) -------------------------------------------------------

def index_path(project):
    return Path(project) / STATE_DIR / "task-plans.json"


def seed_rows(tmp_path):
    module = store()
    assert record(module, tmp_path, "2026-12-01-alpha")
    return module


@pytest.mark.parametrize("damage", ["oversize", "garbage"])
def test_an_oversize_or_garbled_index_is_read_as_empty_and_rebuilt_by_the_next_record(tmp_path, damage):
    module = seed_rows(tmp_path)
    index_path(tmp_path).write_text("{" + " " * 70000 + "}" if damage == "oversize" else "{x", encoding="utf-8")
    state = module.task_transitions_state(tmp_path)
    assert state["status"] == "ok" and len(state["transitions"]) == 1 and state["plans"] == {}
    assert record(module, tmp_path, "2026-12-02-beta", task="T-02")
    rebuilt = json.loads(index_path(tmp_path).read_text(encoding="utf-8"))
    assert rebuilt[plan_hash("2026-12-02-beta")] == "2026-12-02-beta"
    assert [row["task"] for row in rows(tmp_path)] == ["T-01", "T-02"]


def test_an_index_that_is_a_directory_keeps_the_rows_and_is_left_alone(tmp_path):
    module = seed_rows(tmp_path)
    index_path(tmp_path).unlink()
    index_path(tmp_path).mkdir()
    (index_path(tmp_path) / "keep.txt").write_text("ours", encoding="utf-8")
    state = module.task_transitions_state(tmp_path)
    assert state["status"] == "ok" and len(state["transitions"]) == 1
    assert record(module, tmp_path, "2026-12-02-beta", task="T-02")
    assert [row["task"] for row in rows(tmp_path)] == ["T-01", "T-02"]
    assert (index_path(tmp_path) / "keep.txt").read_text(encoding="utf-8") == "ours"


def test_a_busy_index_never_turns_the_rows_into_an_unreadable_file(tmp_path):
    module = seed_rows(tmp_path)
    real_io = module._io

    class Busy:
        def __init__(self, inner):
            self.inner = inner

        def __getattr__(self, name):
            return getattr(self.inner, name)

        def read(self, path, *args, **kwargs):
            if str(path).endswith("task-plans.json"):
                raise module._Failure("state_busy")
            return self.inner.read(path, *args, **kwargs)

    module._io = lambda *a, **k: Busy(real_io(*a, **k))
    state = module.task_transitions_state(tmp_path)
    assert state["status"] == "ok" and len(state["transitions"]) == 1
    assert record(module, tmp_path, "2026-12-02-beta", task="T-02")
    assert [row["task"] for row in rows(tmp_path)] == ["T-01", "T-02"]


@pytest.mark.parametrize("content", ["", "   ", "\n\r\n "])
def test_a_transitions_file_with_only_blanks_reads_as_empty_and_the_next_record_writes_it(tmp_path, content):
    module = store()
    (tmp_path / STATE_DIR).mkdir()
    (tmp_path / STATE_DIR / "task-transitions.json").write_text(content, encoding="utf-8")
    state = module.task_transitions_state(tmp_path)
    assert (state["status"], state["transitions"]) == ("ok", [])
    assert record(module, tmp_path, "2026-12-01-alpha")
    assert len(rows(tmp_path)) == 1


def test_a_momentary_busy_read_is_retried_before_the_file_is_called_unreadable(tmp_path):
    module = seed_rows(tmp_path)
    real_io = module._io
    attempts = {"busy": 2}

    class Flaky:
        def __init__(self, inner):
            self.inner = inner

        def __getattr__(self, name):
            return getattr(self.inner, name)

        def read(self, path, *args, **kwargs):
            if str(path).endswith("task-transitions.json") and attempts["busy"] > 0:
                attempts["busy"] -= 1
                raise module._Failure("state_busy")
            return self.inner.read(path, *args, **kwargs)

    module._io = lambda *a, **k: Flaky(real_io(*a, **k))
    state = module.task_transitions_state(tmp_path)
    assert state["status"] == "ok" and len(state["transitions"]) == 1


def test_a_read_that_stays_busy_still_ends_as_unreadable(tmp_path):
    module = seed_rows(tmp_path)
    real_io = module._io

    class Stuck:
        def __init__(self, inner):
            self.inner = inner

        def __getattr__(self, name):
            return getattr(self.inner, name)

        def read(self, path, *args, **kwargs):
            if str(path).endswith("task-transitions.json"):
                raise module._Failure("state_busy")
            return self.inner.read(path, *args, **kwargs)

    module._io = lambda *a, **k: Stuck(real_io(*a, **k))
    assert module.task_transitions_state(tmp_path)["status"] == "unreadable"


def test_existing_ignore_file_is_not_staged_and_synced_again(tmp_path, monkeypatch):
    module = store()
    io = module._io()
    original = io.write
    writes = []

    def traced(path, *args, **kwargs):
        writes.append(path.name)
        return original(path, *args, **kwargs)

    monkeypatch.setattr(io, "write", traced)
    monkeypatch.setattr(module, "_io", lambda: io)
    slug = "2026-12-01-alpha"
    assert record(module, tmp_path, slug)
    assert record(module, tmp_path, slug, task="T-02")
    assert writes.count(".gitignore") == 1
    assert writes.count("task-transitions.json") == 2
    assert writes.count("task-plans.json") == 2
    (tmp_path / STATE_DIR / ".gitignore").unlink()
    assert record(module, tmp_path, slug, task="T-03")
    assert writes.count(".gitignore") == 2
    assert len(rows(tmp_path)) == 3
