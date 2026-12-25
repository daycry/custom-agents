#!/usr/bin/env python3
"""Write canonical task states, RED evidence and review handoffs.

The canonical parser/linter owns interpretation; local-state owns cooperative
locking and atomic publication. This tool does not judge evidence or approve QA.
Exit 0 success, 1 invalid ledger, 2 input/I/O, 3 conflict, 4 busy/timeout.
"""
import argparse
import datetime
import functools
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001 — streams may not support reconfigure

# Los programas externos se buscan solo en las carpetas absolutas del PATH.
vars(os).setdefault("_entorno_del_usuario", {
    k: os.environ.get(k) for k in ("PATH", "NoDefaultCurrentDirectoryInExePath")})
os.environ.update(NoDefaultCurrentDirectoryInExePath="1", PATH=os.pathsep.join(d for d in (
    e.strip('"') if os.name == "nt" else e for e in os.environ.get("PATH", os.defpath).split(os.pathsep))
    if os.path.isabs(d)) or os.sep)

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
MAX_BYTES = 256 * 1024
MILESTONE_LINE_MAX = 512
MILESTONE_WARNING = "ledger: registro de hitos no disponible"
RUNTIMES = frozenset({"claude", "codex", "opencode", "unknown"})
TASK_STATE_FIELD = re.compile(r"^\s*-\s*\*\*Estado\*\*\s*:\s*(.*)$")
REOPENED = frozenset({"borrador", "en-progreso", "en-revision"})
ERROR_DETAILS = {
    "review_open": "La tarea tiene una revisión abierta sin veredicto.",
    "review_not_reopened": "La revisión de la tarea requiere un veredicto con gaps para reabrirla.",
    "summary_task_outside_tasks": "--summary solo admite IDs de tarea declarados en --tasks.",
    "review_indeterminate": "La traza de revisión de la tarea está incompleta (indeterminada): hace falta una revisión posterior completa.",
    "record_after_verdict": "El registro de una revisión con veredicto no se reescribe; abre el intento siguiente.",
    "summary_claims_cycle_ok": "El OK de un ciclo nuevo se cita con --new-cycle-ok, no en --summary.",
    "new_cycle_ok_unexpected": ("Ninguna tarea del grupo lleva tres rondas con hallazgos: abre el intento "
                                "sin --new-cycle-ok."),
    "review_record_missing": ("verdict limpio exige el registro estructurado de la revisión: ejecuta antes "
                              "`ledger-write.py record` con las lentes A y B, la selección de "
                              "review-lens-select y el resultado de las lentes C/D que marcó."),
}
RECORD_INPUT_MAX = 64 * 1024
# The next attempt starts at the end of the recorded range: both ends must be commits that do not move.
FIXED_RANGE = re.compile(r"[0-9a-f]{7,64}(?:[~^]\d*)*\.{2,3}[0-9a-f]{7,64}(?:[~^]\d*)*|sin-git\.\.sin-git")
# T-02 fix1: `state completado` is the explicit manual correction; the clean close of a review is
# `record` + `verdict limpio` (single rule: adversarial-review §6).
REVIEW_RULE = "`record` + `verdict` (`adversarial-review` §6)"
STATE_REVIEW_OPEN = (f"La tarea tiene una revisión abierta sin veredicto: ciérrala primero con {REVIEW_RULE}; "
                     "`state completado` es solo una corrección manual fuera de una revisión.")
STATE_MANUAL_CLOSE = ("`state completado` es una corrección manual: no sustituye el cierre por revisión, "
                      f"que exige {REVIEW_RULE}.")


def load(name):
    spec = importlib.util.spec_from_file_location("ledger_write_" + name, HERE / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


LINT, READER, STATE, REDACT = (load(name) for name in ("ledger-lint", "local-read", "local-state", "redact"))
CERRADA_FIELD = re.compile(LINT.CERRADA_FIELD_PATTERN, re.I)


class WriteError(Exception):
    def __init__(self, status, code=2, detail=None):
        self.status, self.code, self.detail = status, code, detail
        super().__init__(status)


def need(condition, status, code=2, detail=None):
    if not condition:
        raise WriteError(status, code, detail)


def guard(deadline):
    need(time.monotonic() < deadline, "timeout", 4)


IO = STATE.StateIO(READER, lambda condition, status: need(condition, status,
                   4 if status == "state_busy" else 3 if status == "conflict" else 2),
                   guard, maximum=MAX_BYTES)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def single_line(value, maximum, where):
    """`where` names the argument or field in the rejection, which never repeats the rejected text."""
    need(isinstance(value, str) and 0 < len(value) <= maximum
         and value.splitlines() == [value]
         and all(ord(char) >= 32 and ord(char) != 127 for char in value), "invalid_text", 2,
         f"{where}: hace falta una sola línea de 1 a {maximum} caracteres, sin caracteres de control.")
    need(REDACT.redactar(value) == value, "unsafe_evidence", 2,
         f"{where}: contiene algo con forma de secreto o de dato privado. Descríbelo sin copiar el valor "
         "(ni un ejemplo con esa forma) y repite.")
    return value


def _source_lines(text):
    # Markdown and the fence masker use LF, not Python's extra Unicode line separators.
    pieces = text.split("\n")
    return [line + "\n" for line in pieces[:-1]] + ([pieces[-1]] if pieces[-1] else [])


def task_range(text, task, clean=None):
    """Locate editable lines only; task identity/meaning is validated by LINT."""
    if clean is None:
        clean = LINT.sin_vallas(text).split("\n")
    heading = re.compile(r"^###\s+" + re.escape(task) + r"\b")
    starts = [i for i, line in enumerate(clean) if heading.match(line)]
    need(starts, "unknown_task")
    need(len(starts) == 1, "ambiguous_task", 1)
    start = starts[0]
    stop = next((i for i in range(start + 1, len(clean))
                 if re.match(r"^##\s|^###\s+(?:T-\d+\b|Fase\b)", clean[i])), len(clean))
    return start, stop, clean


def summarize(text, previous, changes):
    def phase_counts(document, overrides):
        return {LINT.norm_fase(phase["nombre"]):
                (completed(phase["tareas"], overrides), len(phase["tareas"]))
                for phase in document["fases"]}

    def completed(tasks, overrides):
        return sum(overrides.get(task["id"], task["estado"]) == "completado" for task in tasks)

    counts, prior_counts = phase_counts(previous, changes), phase_counts(previous, {})
    done = completed(previous["tareas"], changes)
    total = len(previous["tareas"])
    prior_total = (completed(previous["tareas"], {}), total)
    lines = _source_lines(text)
    clean = LINT.sin_vallas(text).split("\n")
    has_summary = any(line.strip() == "## Resumen de progreso" for line in clean)
    summary = not has_summary
    for i, line in enumerate(clean):
        if has_summary and line.startswith("## "):
            summary = line.strip() == "## Resumen de progreso"
        if not summary:
            continue
        match = re.match(r"^\|(?P<label>[^|]+)\|(?P<done>[^|]+)\|(?P<total>[^|]+)\|(?P<pct>[^|]+)\|", line)
        if not match:
            continue
        label = match["label"].strip().strip("*").strip()
        pair = (done, total) if label.upper() == "TOTAL" else counts.get(LINT.norm_fase(label))
        prior = prior_total if label.upper() == "TOTAL" else prior_counts.get(LINT.norm_fase(label))
        if pair is None or pair == prior:
            continue
        count, size = pair
        replacements = {"done": str(count), "total": str(size), "pct": f"{100 * count / size if size else 0:.1f}%"}
        for key in ("pct", "total", "done"):
            original = match[key]
            bold = "**" if original.strip().startswith("**") else ""
            start, end = match.span(key)
            lines[i] = lines[i][:start] + f" {bold}{replacements[key]}{bold} " + lines[i][end:]
    return "".join(lines)


def phase_state(tasks):
    states = {task["estado"] or "borrador" for task in tasks}
    if states == {"cancelado"}:
        return "cancelado"
    if states <= {"borrador", "cancelado"}:
        return "borrador"
    open_states = states - {"completado", "cancelado"}
    if not open_states:
        return "completado"
    if open_states == {"en-revision"}:
        return "en-revision"
    return "en-progreso"


def set_states(text, parsed, changes, *, close=False):
    known = {task["id"]: task for task in parsed["tareas"]}
    for task, state in changes.items():
        current = known[task]
        need(state != "completado" or (current["tiene_criterios"]
             and current["checked"] > 0 and current["unchecked"] == 0), "unchecked_criteria", 1)
    actual = {task: state for task, state in changes.items() if known[task]["estado"] != state}
    if not actual:
        return text
    lines = _source_lines(text)
    clean = LINT.sin_vallas(text).split("\n")
    for task, state in actual.items():
        start, stop, _ = task_range(text, task, clean)
        hits = [i for i in range(start, stop) if TASK_STATE_FIELD.match(clean[i])]
        need(len(hits) == 1, "ambiguous_state", 1)
        i = hits[0]
        lines[i] = re.sub(r"(:)[^\n]*", r"\1 " + state, lines[i], count=1)
        # T-02: `Cerrada` is the date of the CURRENT close. A close (verdict/reconcile) writes today's
        # date over any earlier one; reopening removes it. Earlier closes stay in the review sections.
        closed = [j for j in range(start, stop) if CERRADA_FIELD.match(clean[j])]
        if close and state in ("completado", "cancelado"):
            date = datetime.date.today().isoformat()
            if closed:
                lines[closed[0]] = re.sub(r"(:)[^\n]*", r"\1 " + date, lines[closed[0]], count=1)
            else:
                lines[i] = lines[i].rstrip("\n") + f"\n- **Cerrada**: {date}\n"
            closed = closed[1:]
        elif state not in REOPENED:
            closed = []
        for j in closed:
            lines[j] = ""
    phases = {phase["nombre"]: phase_state([dict(t, estado=actual.get(t["id"], t["estado"]))
              for t in phase["tareas"]]) for phase in parsed["fases"]
              if phase["estados"] and any(t["id"] in actual for t in phase["tareas"])}
    phase = None
    for i, line in enumerate(clean):
        if re.match(r"^#{2,3}\s", line):
            phase = phases.get(line[3:].strip()) if line.startswith("## ") else None
        if phase and re.match(r"^\s*\*\*Estado\*\*\s*:", line):
            lines[i] = re.sub(r"(^\s*\*\*Estado\*\*\s*:\s*)[^·\n]*?(?=\s*(?:·|$))",
                              lambda m: m[1] + phase, lines[i], count=1)
            phase = None
    return summarize("".join(lines), parsed, actual)


def verdict(text, parsed, known, tasks, args):
    sections = LINT.secciones_revision(text)
    latest = LINT.latest_reviews(sections)
    selected = [s for s in sections if s["intento"] == args.attempt
                and s["ids_cabecera"] == set(tasks)]
    need(len(selected) == 1, "review_not_found_or_ambiguous", 1)
    section = selected[0]
    need(all(latest.get(task) is section for task in tasks), "superseded_review", 1)
    blocked = LINT.blocking_tasks(section, tasks)
    need("registro_error" not in section, "invalid_record", 1, section.get("registro_error", (0, ""))[1])
    supplied = args.gap_tasks.split(",") if args.gap_tasks else []
    need(len(supplied) == len(set(supplied)) and set(supplied) <= set(tasks), "invalid_gap_tasks")
    record = section.get("registro")
    if record is not None:
        # T-14: with a structured record the gaps are the tasks it does not leave clean.
        blocked = {task for task in tasks if task not in record["alcance"]
                   or LINT.resultado_de_registro(record, task) != "limpia"} | blocked
    if args.result == "gaps":
        gaps = set(supplied) if supplied else blocked
        need(gaps and (not blocked or gaps == blocked), "invalid_gap_tasks", 1)
        need(record is None or gaps == blocked, "invalid_gap_tasks", 1)
    else:
        for task in tasks:
            if record is not None and LINT.resultado_de_registro(record, task) == "indeterminada":
                raise WriteError("review_indeterminate", 1, indeterminate_detail(task, record))
        need(not supplied and not blocked, "blocking_gaps", 1)
        gaps = set()
    marker = "**Veredicto del plugin**: " + args.result
    if gaps:
        marker += " (" + ", ".join(sorted(gaps)) + ")"
    body = text[section["inicio"]:section["fin"]]
    existing = LINT._PLUGIN_VERDICT.search(LINT.sin_vallas(body))
    if existing:
        need(existing[0] == marker, "verdict_conflict", 1)
        if all(known[task]["estado"] in ("completado", "cancelado") for task in tasks):
            # T-02 fix1: repeating the verdict that already closed these tasks is an idempotent
            # no-op, also for a section written before T-02 without a record. It never closes a
            # task that is not closed already: that one follows the rule below.
            return text
        written = text
    else:
        clean_lines = LINT.sin_vallas(body).split("\n")
        placeholder = next((i for i, line in enumerate(clean_lines) if line == LINT._OPEN_REVIEW), None)
        if placeholder is None:
            body = body.rstrip("\n") + "\n\n" + marker + "\n\n"
        else:
            body_lines = _source_lines(body)
            body_lines[placeholder] = marker + "\n"
            body = "".join(body_lines)
        written = text[:section["inicio"]] + body + text[section["fin"]:]
    changes = {task: "en-progreso" for task in gaps if known[task]["estado"] != "cancelado"}
    if args.result == "limpio":
        changes = {task: "completado" for task in tasks if known[task]["estado"] != "cancelado"}
        # T-14: the single reader decides on the ledger as it will be written (marker included):
        # a cross-phase blocking gap or an incomplete trace never closes a task.
        decided = decide(written, args.path)
        for task in changes:
            decision = decided(task)
            if decision["resultado"] == "indeterminada":
                raise WriteError("review_indeterminate", 1, indeterminate_detail(task, record, decision))
            need(decision["resultado"] == "limpia", "blocking_gaps", 1)
        # T-02: the lens evidence of a clean verdict IS the structured record (T-14): A and B with a
        # result, and C/D with one when review-lens-select marked them (`validar_registro`). A trace
        # in prose only, the boxes alone or an empty review never close a task.
        need(record is not None, "review_record_missing", 1)
    if existing:
        return text
    return set_states(written, parsed, changes, close=True)


def indeterminate_detail(task, record, decision=None):
    """Explicit reason for `review_indeterminate`: the lenses that did not run, or the reader's motives."""
    lenses = [lens for lens in LINT.LENTES if record is not None
              and record["lentes"][lens] in ("no-ejecutada", "fallida")]
    if lenses:
        reasons = [f"lente {lens} {record['lentes'][lens]}" for lens in lenses]
    else:
        reasons = (decision or {}).get("motivos") or []
    suffix = f" ({task}: {'; '.join(reasons)})" if reasons else f" ({task})"
    return ERROR_DETAILS["review_indeterminate"] + suffix


def decide(text, path):
    """Single-reader decision for each task of `text` (archived pointers verified by SHA)."""
    sections = LINT.secciones_revision(text)
    archived = LINT.veredictos_archivados(text, LINT.leer_historial(path))
    return lambda task: LINT.decision_revision(sections, task, archived)


def lens_evidence(section, task, decision):
    """T-02 fix1: what may close `task` — the structured record of its latest review (T-14) or an
    archived pointer verified by SHA. A clean decision read from prose is not lens evidence."""
    record = section.get("registro")
    return decision["fuente"] == "archivo" or (record is not None and task in record["alcance"])


def close_cancelled(text, known, tasks):
    """Añade `Cerrada` (hoy) a las tareas ya canceladas que no la tienen: los ledgers anteriores a que `state` la escribiera."""
    pending = [task for task in tasks if known[task]["estado"] == "cancelado"]
    if not pending:
        return text
    clean = LINT.sin_vallas(text).split("\n")
    lines = _source_lines(text)
    today = datetime.date.today().isoformat()
    for task in pending:
        start, stop, _ = task_range(text, task, clean)
        if any(CERRADA_FIELD.match(clean[j]) for j in range(start, stop)):
            continue
        hits = [i for i in range(start, stop) if TASK_STATE_FIELD.match(clean[i])]
        need(len(hits) == 1, "ambiguous_state", 1)
        lines[hits[0]] = lines[hits[0]].rstrip("\n") + f"\n- **Cerrada**: {today}\n"
    return "".join(lines)


def reconcile(text, parsed, known, tasks, path, notes):
    text = close_cancelled(text, known, tasks)
    latest = LINT.latest_reviews(LINT.secciones_revision(text))
    decided = decide(text, path)
    changes = {}
    for task in tasks:
        section = latest.get(task)
        status = LINT.review_status(section) if section else None
        if not status or known[task]["estado"] == "cancelado":
            continue
        if LINT.blocking_tasks(section, {task}):
            changes[task] = "en-progreso"
            continue
        if status in ("abierta", "gaps"):
            changes[task] = "en-revision"
            continue
        decision = decided(task)
        if decision["resultado"] != "limpia":
            continue  # T-14: an indeterminate trace or an earlier gap keeps the current state
        if not lens_evidence(section, task, decision):
            # A task closed before T-02 keeps its state; an open one is not closed from prose.
            if known[task]["estado"] != "completado":
                notes.append(f"{task}: no se cierra (review_record_missing): "
                             + ERROR_DETAILS["review_record_missing"])
            continue
        complete = known[task]["checked"] and not known[task]["unchecked"]
        changes[task] = "completado" if complete else "en-revision"
    return set_states(text, parsed, changes, close=True)


def load_record_input(source):
    """JSON body of `record --input <file|->`, bounded and decoded as UTF-8."""
    try:
        if source == "-":
            raw = sys.stdin.buffer.read(RECORD_INPUT_MAX + 1)
        else:
            with open(source, "rb") as handle:
                raw = handle.read(RECORD_INPUT_MAX + 1)
    except OSError:
        raise WriteError("invalid_record_input") from None
    need(len(raw) <= RECORD_INPUT_MAX, "record_budget")
    try:
        return json.loads(raw.decode("utf-8-sig"))
    except (UnicodeError, ValueError, RecursionError):
        raise WriteError("invalid_record_input") from None


def record(text, known, tasks, args):
    """T-14: write the structured review record and the table/totals generated from it in the
    open section of this attempt. Re-recording before the verdict replaces the generated region."""
    sections = LINT.secciones_revision(text)
    selected = [s for s in sections if s["intento"] == args.attempt and s["ids_cabecera"] == set(tasks)]
    need(len(selected) == 1, "review_not_found_or_ambiguous", 1)
    section = selected[0]
    need(not section.get("veredicto"), "record_after_verdict", 1)
    need(section.get("abierta"), "review_not_open", 1)
    if not hasattr(args, "record_data"):
        # Read once: the writer prepares again under the lock if the ledger changed (stdin is gone).
        args.record_data = load_record_input(args.input)
    data = args.record_data
    need(isinstance(data, dict) and {"lentes", "hallazgos", "seleccion"} <= set(data)
         <= {"lentes", "hallazgos", "seleccion", "resultado"} and isinstance(data["hallazgos"], list),
         "invalid_record", 1, "la entrada admite lentes, hallazgos, seleccion (la de review-lens-select) "
         "y, opcionalmente, resultado")
    findings = []
    for n, finding in enumerate(data["hallazgos"], 1):
        need(isinstance(finding, dict), "invalid_record", 1, f"hallazgo {n}: no es un objeto")
        for key, admitted in (("grado", LINT.GRADOS), ("estado", LINT.ESTADOS_HALLAZGO)):
            need(finding.get(key) in admitted, "invalid_record", 1,
                 f"hallazgo {n}: `{key}` admite {', '.join(admitted)}")
        findings.append({"id": f"H{n}", "reclasificado_desde": None, "correccion": "",
                         "evidencia": "", **finding})
    entry = {"registro": "revision", "version": LINT.REGISTRO_VERSION,
             "id": f"R{args.attempt}:{','.join(tasks)}", "intento": args.attempt,
             "alcance": list(tasks), "lentes": data["lentes"], "hallazgos": findings, "resultado": {},
             "seleccion": data["seleccion"]}
    try:
        entry["resultado"] = {task: LINT.resultado_de_registro(entry, task) for task in tasks}
    except (KeyError, TypeError, AttributeError):
        pass  # malformed lenses or findings: the validator names the problem
    reason = LINT.validar_registro(entry, args.attempt, set(known))
    need(reason is None, "invalid_record", 1, reason)
    need(FIXED_RANGE.fullmatch(entry["seleccion"]["rango"]), "invalid_record", 1,
         "seleccion: los dos extremos de rango son SHA (`git rev-parse HEAD`), no HEAD ni una rama; sin git, sin-git..sin-git")
    need(data.get("resultado", entry["resultado"]) == entry["resultado"], "invalid_record", 1,
         "resultado distinto del derivado de lentes y hallazgos")
    for finding in findings:
        for key in ("gap", "correccion", "evidencia"):
            if finding[key]:
                single_line(finding[key], LINT._REGISTRO_TEXTO_MAX, f"hallazgo {finding['id'][1:]}, campo `{key}`")
    for cells in LINT.registro_filas(entry):
        need(LINT.split_fila_md("| " + " | ".join(cells) + " |") == cells, "invalid_text", 2,
             "una celda contiene `|` fuera de código o comillas invertidas desparejadas")
    block = LINT.render_registro(entry)
    region = LINT.registro_region(text, section)
    if region is not None:
        return text[:region[0]] + block + text[region[1]:]
    body = text[section["inicio"]:section["fin"]]
    lines = _source_lines(body)
    clean = LINT.sin_vallas(body).split("\n")
    placeholder = next(i for i, line in enumerate(clean) if line == LINT._OPEN_REVIEW)
    lines[placeholder] = lines[placeholder].rstrip("\n") + "\n\n" + block
    body = "".join(lines)
    if section["fin"] < len(text) and not body.endswith("\n\n"):
        body += "\n"
    return text[:section["inicio"]] + body + text[section["fin"]:]


def header_line(text, line):
    """Put a one-line `- **Field**: value` in the ledger header, replacing the same field there."""
    field = single_line(line, 64 * 1024, "cabecera").split(":", 1)[0] + ":"
    lines, clean = text.split("\n"), LINT.sin_vallas(text).split("\n")
    end = next((i for i, row in enumerate(clean) if re.match(r"#{2,3} ", row)), len(lines))
    head = [row for row in lines[:end] if not row.startswith(field)]
    while head and not head[-1].strip():
        head.pop()
    gap = [] if head and head[-1].startswith("- **") else [""]
    return "\n".join(head + gap + [line, ""] + lines[end:])


def handoff_current(text, args):
    """Inspect the target without projecting or validating unrelated tasks."""
    start, stop, clean = task_range(text, args.task)
    matches = [m[1] for line in clean[start + 1:stop] if (m := TASK_STATE_FIELD.match(line))]
    need(len(matches) == 1, "ambiguous_state", 1)
    current = LINT.norm_estado(matches[0])
    need(current in LINT.ESTADOS, "invalid_ledger", 1)
    if current in (args.state, "completado", "cancelado"):
        return None
    if args.state == "en-progreso":
        section = next((section for section in reversed(LINT.secciones_revision(text))
                        if args.task in LINT.menciones(section)), None)
        status = LINT.review_status(section) if section else None
        need(status != "abierta", "review_open", 1)
        if current == "en-revision":
            need(status == "gaps" and LINT.blocking_tasks(section, {args.task}),
                 "review_not_reopened", 1)
        else:
            need(current == "borrador", "invalid_handoff_state", 1)
    return current


def transform(text, parsed, args):
    known = {task["id"]: task for task in parsed["tareas"]}
    if args.operation == "header":   # only from scope-check.py --marca-qa
        return header_line(text, args.line)
    if args.operation in ("state", "red"):
        need(args.task in known, "unknown_task", 2)
        if args.operation == "state":
            if args.state == "completado" and known[args.task]["estado"] != "completado":
                # Any open review whose HEADER names the task blocks the manual close: a later section of another
                # task that only cites it in a row must not hide its own open review.
                need(not any(args.task in section.get("ids_cabecera", ()) and LINT.review_status(section) == "abierta"
                             for section in LINT.secciones_revision(text)),
                     "review_open", 1, STATE_REVIEW_OPEN)
                args.notes.append(f"{args.task}: {STATE_MANUAL_CLOSE}")
            # `cancelado` cierra la tarea como `completado`: el archivador exige `Cerrada` en las dos.
            return set_states(text, parsed, {args.task: args.state}, close=args.state == "cancelado")
        start, stop, clean = task_range(text, args.task)
        lines = _source_lines(text)
        single_line(args.test, 512, "`--test`")
        single_line(args.error, 2048, "`--error`")
        need("`" not in args.test, "invalid_test")
        need(bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", args.date)), "invalid_date")
        try:
            datetime.date.fromisoformat(args.date)
        except ValueError:
            raise WriteError("invalid_date") from None
        entry = f"RED: `{args.test}` falló con {args.error} · {args.date}."
        if entry in [line.strip() for line in clean[start:stop]]:
            return text
        suffix = "".join(lines[stop:])
        prefix = "".join(lines[:stop])
        return prefix + ("\n" if prefix.endswith("\n") else "\n\n") + entry + "\n\n" + suffix
    tasks = args.tasks.split(",")
    need(tasks and len(set(tasks)) == len(tasks) and all(task in known for task in tasks), "unknown_task")
    if args.operation == "verdict":
        return verdict(text, parsed, known, tasks, args)
    if args.operation == "reconcile":
        return reconcile(text, parsed, known, tasks, args.path, args.notes)
    if args.operation == "record":
        return record(text, known, tasks, args)
    summary = single_line(args.summary, 512, "`--summary`")
    quote = None
    if args.new_cycle_ok is not None:
        quote = single_line(args.new_cycle_ok, 200, "`--new-cycle-ok`")
        need(bool(quote.strip()) and not any(c in quote for c in "«»()"), "invalid_new_cycle_ok")
        # B3: un `T-NN` citado no es una tarea de este intento; el guion se cambia por U+2011
        # (se lee igual y `ids_de_tarea` no lo cuenta).
        quote = re.sub(r"\bT-(\d+)", "T\u2011\\1", quote.strip())

    def header(cycle):
        full = summary if quote is None else LINT.resumen_con_ok(summary, cycle, quote)
        return f"## Revisión de dos lentes — intento {args.attempt}: {full} ({', '.join(tasks)})"
    # What counts is what the reader of the ledger gets from the header, whatever the summary says.
    *sections, opened = LINT.secciones_revision(text + "\n\n" + header(2) + "\n") or [None]
    need(opened is not None and opened["cabecera"] == header(2), "invalid_ledger", 1,
         "La cabecera quedaría dentro de una valla de código sin cerrar.")
    need(opened["ids_cabecera"] == set(tasks), "summary_task_outside_tasks")
    need(bool(LINT.OK_CICLO_RE.search(opened["cabecera"])) == (quote is not None), "summary_claims_cycle_ok")
    repeated = {header(cycle) for cycle in range(2, LINT.CICLOS_MAX + 1)}
    if any(section["cabecera"] in repeated for section in sections):
        return text
    counted = LINT.secciones_de_ciclo(text, LINT.leer_historial(args.path))
    # T-44: a task whose reviews were archived keeps its numbering, even if the history is lost.
    following = 1 + max([LINT.ultimo_intento_para(sections, tasks) or 0,
                         *(n for section in counted for task, n in section["citas"].items() if task in tasks)])
    need(args.attempt == following, "review_sequence", 1,
         f"El intento siguiente de {', '.join(tasks)} es el {following}.")
    # H-24 + gastar-menos T-01: three rounds with findings per task and cycle. «Seguir» opens the next
    # cycle only with the user's OK quoted in the header; an OK that no task needs is rejected.
    state = {task: LINT.ciclo_de_tarea(counted, task) for task in tasks}
    over = {task: row for task, row in state.items() if row["rondas"] >= LINT.RONDAS_POR_CICLO}
    cycles = max((row["ciclos"] for row in over.values()), default=0)
    named = ", ".join(f"{task} ({row['rondas']} rondas)" for task, row in over.items())
    if any(row["ilegibles"] for row in over.values()):
        named = "Hay revisiones archivadas que no se pueden leer (restaura execution-history.md). " + named
    need(not over or cycles + 1 < LINT.CICLOS_MAX, "review_cycle_limit", 1,
         f"{named}: {LINT.CICLOS_MAX} ciclos sin un veredicto limpio. Re-planifica o acepta la deuda.")
    need(not over or quote is not None, "new_cycle_ok_required", 1,
         f"{named} sin un veredicto limpio ni un OK citado posterior: pregunta al usuario y repite con "
         "--new-cycle-ok \"<su OK>\".")
    need(over or quote is None, "new_cycle_ok_unexpected")
    # The header identifies the milestones sent outside: attempts 4 and 7 keep the cycle number they
    # had when the cap came from the attempt.
    opening = header({4: 2, 7: 3}.get(args.attempt, cycles + 2))
    text = set_states(text, parsed, {task: "en-revision" for task in tasks
                                     if known[task]["estado"] != "cancelado"})
    return text + ("\n" if text.endswith("\n") else "\n\n") + opening + "\n\n" + LINT._OPEN_REVIEW + "\n"


def decode(raw):
    need(len(raw) <= MAX_BYTES, "ledger_budget")
    bom = b"\xef\xbb\xbf" if raw.startswith(b"\xef\xbb\xbf") else b""
    decoded = raw.decode("utf-8-sig")
    newline = "\r\n" if "\r\n" in decoded else "\n"
    text = decoded.replace("\r\n", "\n")
    need("\r" not in text and not (newline == "\r\n" and "\n" in decoded.replace("\r\n", "")), "mixed_newlines")
    return text, bom, newline


def prepare(raw, args):
    text, bom, newline = decode(raw)
    handoff = args.operation == "handoff"
    current = handoff_current(text, args) if handoff else None
    if handoff and current is None:
        return raw, [], None, None
    closed = functools.cache(lambda: LINT._closed_measurements(args.path))
    parsed = LINT.parse_ledger(text)
    errors, warnings = LINT.lint(args.path, text=text, parsed=parsed, closed_measurements=closed)
    need(not errors, "invalid_ledger", 1)
    if handoff:
        need(states_from(parsed).get(args.task) == current, "ambiguous_state", 1)
        updated = set_states(text, parsed, {args.task: args.state})
    else:
        args.notes = []   # writer notes for the receipt (reset: prepare may run again under the lock)
        updated = transform(text, parsed, args)
    updated_parsed = parsed
    if updated != text:
        updated_parsed = LINT.parse_ledger(updated)
        if handoff:
            # Handoffs only change nonterminal states. Their closing dates,
            # criteria and completed counts cannot change.
            need(states_from(updated_parsed).get(args.task) == args.state, "invalid_result", 1)
        else:
            errors, warnings = LINT.lint(args.path, text=updated, parsed=updated_parsed, closed_measurements=closed)
            need(not errors, "invalid_result", 1)
    output = bom + updated.replace("\n", newline).encode("utf-8")
    need(len(output) <= MAX_BYTES, "ledger_budget")
    return output, [*warnings, *getattr(args, "notes", ())], parsed, updated_parsed


def states_from(parsed):
    return {task["id"]: task["estado"] for task in parsed["tareas"]}


def _milestone_index(path, signature):
    """A cache hit requires the current log generation, including its size."""
    identity = None
    try:
        identity = IO.file(path)
        raw, _ = IO.read(path, MAX_BYTES)
        index = json.loads(raw)
        if isinstance(index, dict) and index.get("signature") == list(signature):
            counts = index.get("counts")
            if isinstance(counts, dict) and all(type(n) is int and n > 0 for n in counts.values()):
                return counts, identity
    except (OSError, ValueError, WriteError, RecursionError):
        pass
    return None, identity


def _recount_milestones(log, deadline):
    counts = {}
    offset = 0
    while line := log.readline(MILESTONE_LINE_MAX + 1):
        guard(deadline)
        need(len(line) <= MILESTONE_LINE_MAX, "invalid_milestone")
        if not line.endswith(b"\n"):
            # Only discard a torn tail. Complete, published records are immutable.
            os.ftruncate(log.fileno(), offset)
            break
        row = json.loads(line.decode("utf-8"))
        need(isinstance(row, dict) and isinstance(row.get("tarea"), str)
             and isinstance(row.get("estado"), str), "invalid_milestone")
        key = f"{row['tarea']}:{row['estado']}"
        counts[key] = counts.get(key, 0) + 1
        offset += len(line)
    return counts


def _append_milestones(directory, changed, runtime, deadline):
    """Called under the ledger lock, after the canonical ledger is published."""
    path = directory / "hitos.jsonl"
    index = directory / "hitos-index.json"
    try:
        previous = IO.file(path)
    except FileNotFoundError:
        previous = None
    flags = os.O_RDWR | os.O_CREAT | os.O_APPEND | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    with os.fdopen(os.open(path, flags, 0o600), "rb") as log:
        fd = log.fileno()
        info = os.fstat(fd)
        signature = IO.file(path)
        need(signature[:2] == (info.st_dev, info.st_ino)
             and (previous is None or signature == previous), "unsafe_state")
        counts, expected_index = _milestone_index(index, signature)
        if counts is None:
            counts = _recount_milestones(log, deadline)
        end = os.fstat(fd).st_size
        for task, _, state in changed:
            guard(deadline)
            key = f"{task}:{state}"
            occurrence = counts.get(key, 0) + 1
            row = {"tarea": task, "estado": state, "ocurrencia": occurrence, "runtime": runtime,
                   "fecha": datetime.datetime.now(datetime.timezone.utc).isoformat()}
            line = (json.dumps(row, separators=(",", ":")) + "\n").encode("utf-8")
            need(len(line) <= MILESTONE_LINE_MAX, "invalid_milestone")
            if os.write(fd, line) != len(line):
                os.ftruncate(fd, end)
                raise OSError("short milestone write")
            end += len(line)
            counts[key] = occurrence
        os.fsync(fd)
    # Windows may update the last-write timestamp only once the log handle closes.
    written = IO.file(path)
    need(written[:3] == (*signature[:2], end), "unsafe_state")
    if previous is None:
        STATE.sync_dir(directory)
    try:
        raw = json.dumps({"signature": written, "counts": counts}, separators=(",", ":")).encode("utf-8")
        IO.write(index, raw, deadline, expected=expected_index, retry=False)
    except (OSError, ValueError, WriteError):
        pass  # The JSONL is authoritative. The next transition can rebuild the cache.


def _emit(path, before, after, args, directory, deadline, warnings):
    project = LINT.ledger_project(path)
    if project is None or args.operation == "red":
        return
    old, new = states_from(before), states_from(after)
    changed = [(task, old[task], state) for task, state in new.items() if old[task] != state]
    if not changed:
        return
    runtime = args.runtime or os.environ.get("CUSTOM_AGENTS_RUNTIME")
    if runtime not in RUNTIMES:
        runtime = "unknown"
    try:
        _append_milestones(directory, changed, runtime, deadline)
    except (OSError, ValueError, WriteError, RecursionError):
        warnings.append(MILESTONE_WARNING)
    role = "reviewer" if args.operation in ("review", "record", "verdict") else (
        "implementer" if args.operation == "handoff" else "orchestrator")
    activity = load("agent-activity-store")
    return activity.record_task_transitions(project, path.parent.name, changed, runtime=runtime,
                                            role=role, source=args.source)


def write(args):
    path = Path(args.path).absolute()
    need(path.name == "tasks.md" and ".." not in Path(args.path).parts, "invalid_path")
    need(not path.is_file() or path.stat().st_size <= MAX_BYTES, "ledger_budget")
    try:
        raw, _ = IO.read(path, MAX_BYTES, changed_status="conflict")
    except WriteError as error:
        # A concurrent publication may overlap the optimistic read. No operation
        # has been prepared yet. Never retry a pinned read or a locked write.
        if error.status != "conflict" or args.expected_sha256:
            raise
        raw, _ = IO.read(path, MAX_BYTES, changed_status="conflict")
    if args.expected_sha256:
        need(digest(raw) == args.expected_sha256, "conflict", 3)
    if args.operation == "handoff" and not args.dry_run:
        # A no-op never takes the writer lock. A changing handoff validates
        # only the snapshot under that lock, even if another writer raced us.
        plan = None if handoff_current(decode(raw)[0], args) is not None else (raw, [], None, None)
    else:
        plan = prepare(raw, args)
    if not args.dry_run and (plan is None or plan[0] != raw):
        state = path.parent / ".ledger-write"
        state.mkdir(exist_ok=True)
        deadline = time.monotonic() + 5
        with IO.locked(state, deadline, True, wait=2):
            try:
                with (state / ".gitignore").open("xb") as handle:
                    handle.write(b"*\n")
            except FileExistsError:
                pass  # An existing consumer policy is never overwritten.
            locked_raw, identity = IO.read(path, MAX_BYTES, changed_status="conflict")
            if args.expected_sha256:
                need(digest(locked_raw) == args.expected_sha256, "conflict", 3)
            if locked_raw != raw or plan is None:
                raw = locked_raw
                plan = prepare(raw, args)
            output, warnings, before, after = plan
            if output != raw:
                mode = path.lstat().st_mode & 0o777 if os.name != "nt" else None
                IO.write(path, output, deadline, expected=identity, mode=mode)
                try:
                    if _emit(path, before, after, args, state, deadline, warnings) is False:
                        warnings.append("ledger: actividad de transición no disponible")
                except (OSError, ValueError, ImportError, RuntimeError):
                    warnings.append("ledger: actividad de transición no disponible")
    output, warnings, _, after = plan
    receipt = {"schema_version": 1, "status": "ok", "operation": args.operation,
               "changed": output != raw, "dry_run": args.dry_run,
               "input_sha256": digest(raw), "output_sha256": digest(output), "warnings": warnings}
    if args.operation == "reconcile":
        states = states_from(after)
        receipt["states"] = {task: states[task] for task in args.tasks.split(",")}
    if (args.operation == "verdict" and not args.dry_run and after is not None
            and after["tareas"] and all(t["estado"] in ("completado", "cancelado") for t in after["tareas"])):
        receipt["roadmap_sync"] = roadmap_sync(path, warnings)
    return receipt


def roadmap_sync(path, warnings):
    """T-42: a verdict that leaves every task closed brings its initiative up to date through roadmap-sync.py
    (index row; ledger `en-progreso` if it was behind). It never closes the ledger: that is Phase 6
    (`roadmap-sync.py <folder> --cerrar`, after QA) — fix1, gap 2. Degrades to a warning."""
    if not LINT.INITIATIVE_FOLDER.fullmatch(path.parent.name) or LINT.ledger_project(path) is None:
        return None
    try:
        report = load("roadmap-sync").sincronizar(path.parent)
    except Exception as error:  # noqa: BLE001 — the verdict is already written; the sync only degrades
        warnings.append(f"roadmap: sincronización pendiente ({getattr(error, 'status', 'unavailable')})")
        return None
    warnings.extend(f"roadmap: {item}" for item in report["pendientes"])
    return {"cambios": report["cambios"], "avisos": report["avisos"]}


def task_handoff(path, task, state, source, runtime=None):
    """Optional CLI bridge for callers: bounded, no raw errors or personal paths in warnings."""
    args = [sys.executable, str(HERE / "ledger-write.py"), "handoff", str(path),
            "--task", task, "--state", state, "--source", source, "--json"]
    if runtime in RUNTIMES:
        args += ["--runtime", runtime]
    try:
        result = subprocess.run(args, capture_output=True, encoding="utf-8", errors="replace", timeout=5)
        row = json.loads(result.stdout)
        if result.returncode:
            return False, f"ledger: transición pendiente ({row['status']})"
        warning = next((message for message in row["warnings"] if message.startswith("ledger:")), None)
        return True, warning
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired):
        return False, "ledger: transición pendiente (writer no disponible)"


def measurement_target(artifact):
    match = LINT.TASK_ARTIFACT.fullmatch(artifact)
    need(match, "invalid_artifact")
    slug, task = match.groups()
    root = Path.cwd()
    folder = slug
    if not LINT.INITIATIVE_FOLDER.fullmatch(slug):
        listing = READER.list_names(root, "docs/roadmap", max_entries=512)
        need(listing["status"] != "not_found", "roadmap_unavailable")
        names = [name for name in listing["names"] if LINT.INITIATIVE_FOLDER.fullmatch(name)
                 and name[11:] == slug]
        need(listing["complete"] and len(names) == 1, "initiative_missing_or_ambiguous")
        folder = names[0]
    return str(root / "docs" / "roadmap" / folder / "tasks.md"), task


def measurement_handoff(artifact, state, runtime):
    """Run a meter handoff without a second interpreter or the CLI JSON round-trip."""
    try:
        path, task = measurement_target(artifact)
        receipt = write(argparse.Namespace(operation="handoff", path=path, task=task, state=state,
                                           source="usage-meter", runtime=runtime, dry_run=False,
                                           expected_sha256=None))
    except WriteError as error:
        return False, f"ledger: transición pendiente ({error.status})"
    except (OSError, ValueError):
        return False, "ledger: transición pendiente (unavailable)"
    warning = next((message for message in receipt["warnings"] if message.startswith("ledger:")), None)
    return True, warning


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="operation", required=True)
    for name in ("state", "handoff", "red", "review", "record", "verdict", "reconcile"):
        sub = subs.add_parser(name)
        sub.add_argument("path", nargs="?" if name == "handoff" else None,
                         help="existing canonical tasks.md")
        sub.add_argument("--expected-sha256")
        sub.add_argument("--dry-run", action="store_true")
        sub.add_argument("--json", action="store_true")
        sub.add_argument("--runtime", choices=sorted(RUNTIMES))
        sub.set_defaults(source="ledger-write")
        if name in ("review", "record", "verdict", "reconcile"):
            sub.add_argument("--tasks", required=True, help="comma-separated task ids")
        else:
            sub.add_argument("--task", required=name != "handoff")
        if name in ("review", "record", "verdict"):
            sub.add_argument("--attempt", type=int, choices=range(1, 100), metavar="1-99", required=True)
        if name == "review":
            sub.add_argument("--new-cycle-ok", help="user's OK, quoted when a task already has three rounds with findings")
            sub.add_argument("--summary", required=True)
        if name == "state":
            sub.add_argument("--state", choices=sorted(LINT.ESTADOS), required=True)
        elif name == "handoff":
            sub.add_argument("--artifact", help="usage-meter artifact key in the current project")
            sub.add_argument("--state", choices=("en-progreso", "en-revision"), required=True)
            sub.add_argument("--source", choices=("usage-meter", "task-brief"), required=True)
        elif name == "record":
            sub.add_argument("--input", required=True,
                             help="JSON with lentes, hallazgos and seleccion (file, or - for stdin)")
        elif name == "verdict":
            sub.add_argument("--result", choices=("gaps", "limpio"), required=True)
            sub.add_argument("--gap-tasks", help="comma-separated affected task ids")
        elif name == "red":
            for flag in ("--test", "--error", "--date"):
                sub.add_argument(flag, required=True)
    args = parser.parse_args(argv)
    try:
        if args.operation == "handoff":
            if args.artifact is not None:
                need(not args.path and not args.task and args.source == "usage-meter", "invalid_handoff_target")
                args.path, args.task = measurement_target(args.artifact)
            else:
                need(args.path and args.task, "invalid_handoff_target")
        row, code = write(args), 0
    except WriteError as error:
        row, code = {"schema_version": 1, "status": error.status}, error.code
        if error.detail:
            row["message"] = error.detail
        elif error.status == "ledger_budget" and args.operation != "handoff":
            row["message"] = (f"El ledger, o el resultado de esta escritura, pasa del tope de {MAX_BYTES} bytes: "
                              + LINT.consejo_de_archivado(args.path) + ".")
        elif error.status in ERROR_DETAILS:
            row["message"] = ERROR_DETAILS[error.status]
    except (OSError, UnicodeError, ValueError):
        row, code = {"schema_version": 1, "status": "unavailable"}, 2
    if args.json:
        print(json.dumps(row, ensure_ascii=False, sort_keys=True))
    else:
        detail = row.get("message") or ("changed" if row.get("changed") else "")
        print(row["status"] + (f": {detail}" if detail else ""), file=sys.stdout if not code else sys.stderr)
        if MILESTONE_WARNING in row.get("warnings", ()):
            print(MILESTONE_WARNING, file=sys.stderr)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
