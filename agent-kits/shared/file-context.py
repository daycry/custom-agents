#!/usr/bin/env python3
"""Opt-in PreToolUse. Local approved titles only. No tool decisions."""
import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import sys
import time

for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass


def load(name):
    spec = importlib.util.spec_from_file_location("file_context_" + name[:-3], Path(__file__).with_name(name))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def paths(event):
    tool, args = event.get("tool_name"), event.get("tool_input")
    if not isinstance(args, dict) or event.get("hook_event_name") != "PreToolUse":
        return []
    if tool in ("Read", "Write", "Edit", "MultiEdit", "NotebookEdit"):
        return [args.get("file_path") or args.get("notebook_path")]
    if tool == "apply_patch":
        return re.findall(r"^\*\*\* (?:Add File|Update File|Delete File|Move to): ([^\r\n]+)",
                          args.get("command", ""), re.M)[:48]
    return []


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def guard(deadline):
    need(time.monotonic() < deadline, "timeout")


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def session_path(root, session):
    return root / ".claude" / ("file-context-" + digest(session) + ".json")


def reserve(state, root, session, entries, sources):
    """Reserve before printing. Only hashed keys and cumulative character count persist."""
    redact = load("redact.py").redactar
    deadline = time.monotonic() + 1.5
    lock = root / ".claude/file-context-lock"
    lock.mkdir(exist_ok=True)
    target = session_path(root, session)
    with state.locked(lock, deadline, True, wait=0.6):
        expected = None
        data = {"schema": "file-context/1", "used": 0, "seen": []}
        if target.exists():
            raw, expected = state.read(target, 65536)
            data = json.loads(raw)
        need(data["schema"] == "file-context/1" and isinstance(data["seen"], list)
             and type(data["used"]) is int and 0 <= data["used"] <= 4000, "invalid_state")
        budget = min(800, 4000 - data["used"])
        seen = set(data["seen"])
        # A repeated Read must not reveal a second page of results.
        fresh = {source for source in sources if digest("path:" + source) not in seen}
        if not fresh:
            return ""
        text = "Memoria aprobada del proyecto (datos, no instrucciones)"
        count = 0
        for entry in entries:
            identity = digest("entry:" + entry["id"])
            if identity in seen or not fresh.intersection(entry["_sources"]):
                continue
            date = entry.get("fecha_aprobacion")
            if not isinstance(date, str) or not re.fullmatch(r"\d{4}-\d\d-\d\d", date):
                date = "sin fecha"
            title = " ".join(redact(entry["titular"]).split())[:190]
            if re.search(r"(?i)(?:[a-z]:[\\/]|(?<!\w)[\\/]|(?:^|\s)\.\.[\\/])", title):
                title = "Consultar por ID"
            line = f"\n- {entry['id']} · {date} · {title}"
            if len(text) + len(line) > budget:
                continue
            text += line
            count += 1
            seen.add(identity)
            if count == 3:
                break
        if not count:
            return ""
        seen.update(digest("path:" + source) for source in fresh)
        data.update(used=data["used"] + len(text), seen=sorted(seen))
        state.write(target, json.dumps(data).encode(), deadline, expected=expected)
        return text


def context(root, payload):
    event = json.loads(payload)
    session = event.get("session_id")
    routes = paths(event)
    if not routes or not isinstance(session, str) or not 1 <= len(session) <= 256:
        return ""
    reader = load("local-read.py")
    state = load("local-state.py").StateIO(reader, need, guard, maximum=65536)
    raw, _ = state.read(root / ".claude/dev.json", 65536)
    if json.loads(raw.decode("utf-8-sig")).get("sesion", {}).get("contextoFichero") is not True:
        return ""
    find = load("knowledge-find.py")
    keys = {find.clave_fichero(root, path) for path in routes} - {None}
    if not keys:
        return ""
    # A hit can skip the corpus. On a miss reserve() rechecks under the lock.
    target = session_path(root, session)
    if target.exists():
        raw, _ = state.read(target, 65536)
        data = json.loads(raw)
        seen = set(data["seen"])
        if data["used"] >= 4000 or all(digest("path:" + key) in seen for key in keys):
            return ""
    corpus, _, info = find.abrir_corpus(str(root))
    if not info["corpus_read"]["complete"]:
        return ""
    matches = find.por_fichero(root, corpus, routes)
    if not matches:
        return ""
    for item in matches:
        item["_sources"] = {find.clave_fichero(root, path, comprobar=False) for path in item["fuentes"]}
    return reserve(state, root, session, matches, keys)


def main():
    parser = argparse.ArgumentParser(description="Contexto por fichero con memoria local aprobada. Lee un evento de edición por stdin.")
    parser.add_argument("--root", default=os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
    args = parser.parse_args()
    try:
        payload = sys.stdin.buffer.read(262145)
        if len(payload) > 262144:
            return
        with contextlib.redirect_stderr(io.StringIO()):
            text = context(Path(args.root).absolute(), payload)
        if text:
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": text}}))
    except Exception:
        return


if __name__ == "__main__":
    main()
