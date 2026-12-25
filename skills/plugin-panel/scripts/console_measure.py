#!/usr/bin/env python3
"""Measure the local console on a temporary fixture."""

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import errno
import hashlib
from http.client import HTTPConnection, HTTPException
import importlib.util
import json
import math
import os
from pathlib import Path
import platform
import socket
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory, gettempdir
import threading
import time

# Los programas externos se buscan solo en las carpetas absolutas del PATH.
vars(os).setdefault("_entorno_del_usuario", {
    k: os.environ.get(k) for k in ("PATH", "NoDefaultCurrentDirectoryInExePath")})
os.environ.update(NoDefaultCurrentDirectoryInExePath="1", PATH=os.pathsep.join(d for d in (
    e.strip('"') if os.name == "nt" else e for e in os.environ.get("PATH", os.defpath).split(os.pathsep))
    if os.path.isabs(d)) or os.sep)

HOST = "127.0.0.1"
WORKSPACE = "fixture"
INITIATIVE = "2026-01-01-console-measure"
PLAN_ID = hashlib.sha256(INITIATIVE.encode()).hexdigest()[:16]
POLL_SECONDS = 2
HOME_INTERVALS = {"plans": 2, "sessions": 4, "runtimes": 8, "native-sessions/cached": 8}


def intervals(view):
    return HOME_INTERVALS if view in ("inicio", "inicio_sin_cache") else dict.fromkeys(ROUTES[view], POLL_SECONDS)


MAX_RESPONSE_BYTES = 256 * 1024
MAX_POLLS = 16
SAMPLES_PER_PASS = 2
MEMORY_MODES = ("con_cache", "sin_cache")
ROUTES = {
    "inicio": ("plans", "sessions", "runtimes", "native-sessions/cached"),
    "plan": (f"plans/{PLAN_ID}",),
    "actividad": ("activity", "sessions"),
    "con_cache": ("memory",),
    "sin_cache": ("memory",),
}


class IncompletePass(Exception):
    """The HTTP client could not observe a complete pass."""


class Fixture:
    def __init__(self, root, activity, sleep):
        self.root = root
        self.activity = activity
        self.sleep = sleep
        self.ledger = root / "docs" / "roadmap" / INITIATIVE / "tasks.md"
        self.journal = root / "docs" / "knowledge" / "journal" / "2026-01-01-console-measure.md"
        for path in (self.ledger, self.journal):
            path.parent.mkdir(parents=True)
        self.state = "en-progreso"
        self.ledger_revision = 0
        self.revision = 0
        self.write_ledger()
        self.write_journal()

    def write_ledger(self):
        checked = "x" if self.state == "completado" else " "
        self.replace(self.ledger, f"# Console measurement\n\n## Fase 1: Fixture\n\n"
                     f"### T-01: Fixture task {self.ledger_revision}\n\n- **Estado**: {self.state}\n\n"
                     f"**Fixture checks**\n- [{checked}] Fixture ready\n")

    @property
    def summary(self):
        return f"Console measurement fixture revision {self.revision}"

    def write_journal(self):
        self.replace(self.journal, f"---\nfecha: 2026-01-01\nsession_id: console-measure\n"
                     f"iniciativa: {INITIATIVE}\nresumen: {self.summary}\n---\n"
                     f"\n# Session journal\n\n{self.summary}\n")

    def replace(self, path, text):
        staging = path.with_suffix(".tmp")
        staging.write_text(text, encoding="utf-8")
        # A concurrent snapshot reader on Windows can briefly prevent replacement.
        for attempt in range(1, 6):
            try:
                staging.replace(path)
                return
            except PermissionError as error:
                if getattr(error, "winerror", None) not in (5, 32):
                    raise
                self.sleep(0.05 * attempt)
        staging.replace(path)

    def change(self, view):
        if view in ("con_cache", "sin_cache"):
            self.revision += 1
            self.write_journal()
            return
        before = self.state
        self.state = "completado" if before == "en-progreso" else "en-progreso"
        self.ledger_revision += 1
        self.write_ledger()
        if view == "actividad" and not self.activity.record_task_transitions(
            self.root, INITIATIVE, [("T-01", before, self.state)],
            runtime="unknown", role="implementer", source="ledger-write",
        ):
            raise IncompletePass("could not record the fixture's task transition")

    def visible(self, view, response):
        if view == "inicio":
            return any(row.get("id") == PLAN_ID and (row.get("tareas") or {}).get("completadas")
                       == int(self.state == "completado") for row in response.get("iniciativas", ()))
        if view == "plan":
            return any(row.get("id") == "T-01" and row.get("estado_tarea") == self.state
                       for row in response.get("tareas") or ())
        if view == "actividad":
            events = response.get("task_transitions") or ()
            return bool(events and events[-1].get("plan") == PLAN_ID and events[-1].get("task") == "T-01"
                        and events[-1].get("to") == self.state)
        return any(row.get("resumen") == self.summary
                   for row in response.get("journal", {}).get("sesiones", ()))


class Measurement:
    def __init__(self, server, fixture, clock, sleep):
        self.server = server
        self.fixture = fixture
        self.clock = clock
        self.sleep = sleep
        self.headers = {
            "Authorization": "Bearer " + server.token,
            "Cookie": f"{server.cookie_name}={server.cookie_nonce}",
        }
        self.uncached = None
        # Keep the real snapshot reader and asynchronous refresh in both modes.
        # Override the TTL of one fixture route only. Keep the production service intact.
        snapshot = server.service.snapshot

        def snapshot_with_mode(workspace, kind, compute, pending, max_age):
            age = 0 if kind == self.uncached else max_age
            return snapshot(workspace, kind, compute, pending, age)

        server.service.snapshot = snapshot_with_mode

    def get(self, route):
        connection = HTTPConnection(HOST, self.server.server_port, timeout=5)
        try:
            connection.request("GET", f"/api/workspaces/{WORKSPACE}/{route}", headers=self.headers)
            with connection.getresponse() as response:
                if response.status != 200:
                    raise IncompletePass(f"{route} returned HTTP {response.status}")
                raw = response.read(MAX_RESPONSE_BYTES + 1)
            received = self.clock()
            if len(raw) > MAX_RESPONSE_BYTES:
                raise IncompletePass(f"{route} exceeded the response size limit")
            value = json.loads(raw)
            if not isinstance(value, dict):
                raise IncompletePass(f"{route} did not return a JSON object")
            return value, len(raw), received
        except (HTTPException, OSError, ValueError):
            raise IncompletePass(f"could not read {route}") from None
        finally:
            connection.close()

    def warm(self, view, route):
        self.uncached = None
        # Warm the pre-change value to start each trial at the same TTL phase.
        reads = self.server.service.reads
        with reads.lock:
            reads.rows.pop((WORKSPACE, route), None)
        deadline = self.clock() + 5
        while True:
            response, _, _ = self.get(route)
            if self.fixture.visible(view, response):
                return
            if self.clock() >= deadline:
                raise IncompletePass(f"{view} did not load the initial fixture")
            self.sleep(0.05)

    def sample(self, view):
        compare = view == 'inicio_sin_cache'
        if compare:
            view = 'inicio'
        routes = ROUTES[view]
        primary = routes[0]
        if primary in ("plans", "memory"):
            self.warm(view, primary)
        self.uncached = "plans" if compare else "memory" if view == "sin_cache" else None
        self.fixture.change(view)
        changed = self.clock()
        cadence = intervals(view)
        next_read = {}
        for _ in range(MAX_POLLS):
            started = self.clock()
            value, _, received = self.get(primary)
            for route in routes[1:]:
                if started >= next_read.get(route, started):
                    self.get(route)
                    next_read[route] = started + cadence[route]
            if self.fixture.visible(view, value):
                latency = (received - changed) * 1000
                self.sleep(POLL_SECONDS)
                # Take one idle size per route, weighted by its steady-state rate.
                idle_bytes = sum(self.get(route)[1] * 60 / cadence[route] for route in routes)
                return latency, idle_bytes
            elapsed = self.clock() - started
            self.sleep(POLL_SECONDS - elapsed % POLL_SECONDS if view == "inicio" else POLL_SECONDS)
        raise IncompletePass(f"{view} did not show the fixture change after {MAX_POLLS} polls")


def metrics(samples, cadence):
    latencies = sorted(latency for latency, _ in samples)
    return {
        "intervalo_sondeo_s": min(cadence.values()),
        "intervalos_por_ruta_s": cadence,
        "mediana_ms": round(median(latencies), 3),
        "p95_ms": round(latencies[math.ceil(0.95 * len(latencies)) - 1], 3),
        "maximo_ms": round(latencies[-1], 3),
        "peticiones_por_minuto": sum(60 / n for n in cadence.values()),
        "bytes_por_minuto": round(sum(size for _, size in samples) / len(samples), 3),
    }


def measure(server, fixture, runs, clock, sleep, *, compare_home=False):
    client = Measurement(server, fixture, clock, sleep)
    home = ("inicio", "inicio_sin_cache") if compare_home else ("inicio",)
    views = (*home, "plan", "actividad", *MEMORY_MODES)
    samples = {view: [] for view in views}
    medians = {view: [] for view in views}
    for run in range(runs):
        memory = MEMORY_MODES if run % 2 == 0 else MEMORY_MODES[::-1]
        order = (*(home if run % 2 == 0 else home[::-1]), "plan", "actividad", *memory)
        current = {view: [] for view in order}
        for _ in range(SAMPLES_PER_PASS):
            for view in order:
                current[view].append(client.sample(view))
        for view, readings in current.items():
            samples[view].extend(readings)
            medians[view].append(median(latency for latency, _ in readings))

    results = {view: metrics(values, intervals(view)) for view, values in samples.items()}
    results["memoria"] = {mode: results.pop(mode) for mode in MEMORY_MODES}
    for mode in MEMORY_MODES:
        medians[f"memoria_{mode}"] = medians.pop(mode)
    return {
        "fuente": "medido",
        "repeticiones": runs,
        "muestras_por_pasada": SAMPLES_PER_PASS,
        "intervalo_sondeo_s": POLL_SECONDS,
        "vistas": results,
        "intercalado": ("Se alterna el orden de Inicio con y sin TTL de cartera. " if compare_home else "")
                       + "Cada ronda recorre Inicio, Plan, Actividad y ambos modos de Memoria. "
                      "El orden de Memoria se invierte entre pasadas consecutivas.",
        "dispersion": {
            "metodo": "M\u00e1ximo menos m\u00ednimo de las medianas de cada pasada, por vista o modo.",
            "medianas_por_pasada_ms": {view: [round(value, 3) for value in values] for view, values in medians.items()},
            "rango_ms": {view: round(max(values) - min(values), 3) for view, values in medians.items()},
        },
    }


def measurement_source():
    root = Path(__file__).resolve().parents[3]
    try:
        output = subprocess.run(
            ["git", "rev-parse", "--show-prefix", "HEAD"], cwd=root,
            capture_output=True, check=True, encoding="utf-8", errors="replace", timeout=3,
        ).stdout.splitlines()
        commit = output[1] if len(output) == 2 and output[0] == "" else None
    except (OSError, subprocess.SubprocessError):
        commit = None
    try:
        status = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=no"], cwd=root,
            capture_output=True, check=True, encoding="utf-8", errors="replace", timeout=10,
        ).stdout
        dirty = bool(status.strip())
    except (OSError, subprocess.SubprocessError):
        dirty = None
    return {
        "commit": commit,
        "arbol_con_cambios": dirty,
        "fecha": datetime.now(timezone.utc).date().isoformat(),
        "entorno": {
            "sistema": f"{platform.system()} {platform.version()}",
            "python": platform.python_version(),
            "fixture": "directorio temporal del sistema",
            "servidor": HOST,
        },
    }


@contextmanager
def console_bundle():
    """Suppress bytecode writes for bundled modules, including lazy HTTP readers."""
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location("control_center", Path(__file__).with_name("control_center.py"))
        console = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(console)
        yield console
    finally:
        sys.dont_write_bytecode = previous


def ensure_port_is_free(port):
    """Winsock lets a loopback bind succeed over a wildcard listener, so a connection attempt decides before binding."""
    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        probe.settimeout(0.5)
        if probe.connect_ex((HOST, port)) == 0:
            raise OSError(errno.EADDRINUSE, "port already in use")
    finally:
        probe.close()


def measurement_server(console, workspace, port):
    class MeasurementServer(console.ConsoleServer):
        allow_reuse_address = False
        allow_reuse_port = False

        def server_bind(self):
            # Winsock otherwise permits a loopback bind over some wildcard listeners.
            option = getattr(socket, "SO_EXCLUSIVEADDRUSE", None)
            if option is not None:
                self.socket.setsockopt(socket.SOL_SOCKET, option, 1)
            super().server_bind()

    return MeasurementServer({WORKSPACE: workspace}, port)


@contextmanager
def serving(server):
    with server:
        worker = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.1}, daemon=True)
        worker.start()
        try:
            yield
        finally:
            server.shutdown()
            worker.join()


def main(argv=None, *, clock=None, sleep=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=3, help="interleaved passes across views and Memory modes")
    parser.add_argument("--port", type=int, default=0, help="loopback port (0 selects a free port)")
    parser.add_argument("--workspace", type=Path, help="existing temporary directory to hold a fresh fixture")
    parser.add_argument("--compare-home", action="store_true",
                        help="also measure Home with the portfolio TTL set to zero on the fixture server")
    parser.add_argument("--json", action="store_true", help="print a JSON report")
    args = parser.parse_args(argv)
    if args.runs < 1:
        parser.error("--runs must be at least 1")
    if not 0 <= args.port <= 65535:
        parser.error("--port must be between 0 and 65535")
    sleep = sleep or time.sleep

    try:
        with console_bundle() as console:
            temp_root = Path(gettempdir()).resolve(strict=True)
            parent = console.C.safe_root(str(args.workspace.absolute())) if args.workspace else temp_root
            if not parent.is_relative_to(temp_root):
                raise ValueError("workspace is outside the temporary directory")
            with TemporaryDirectory(prefix="console-measure-", dir=parent) as directory:
                root = Path(directory)
                workspace = console.REGISTRY.Workspace(WORKSPACE, "Measurement fixture", root, console.C.RUNTIMES)
                if args.port:
                    ensure_port_is_free(args.port)
                server = measurement_server(console, workspace, args.port)
                with serving(server):
                    try:
                        fixture = Fixture(root, console.C.bundled("agent-activity-store.py"), sleep)
                        report = measure(server, fixture, args.runs, clock or time.monotonic, sleep,
                                         compare_home=args.compare_home)
                    except (OSError, ValueError):
                        raise IncompletePass("could not prepare or update the fixture") from None
    except (OSError, ValueError):
        print("console_measure: check the temporary workspace and loopback port", file=sys.stderr)
        return 2
    except (IncompletePass, KeyboardInterrupt) as error:
        print(f"console_measure: incomplete pass{': ' + str(error) if str(error) else ''}", file=sys.stderr)
        return 1

    report = {**measurement_source(), **report}
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Measured {args.runs} passes with {SAMPLES_PER_PASS} samples per view per pass, "
              f"polling every {POLL_SECONDS} s (Home companions every 4 or 8 s).")
        for view, row in report["vistas"].items():
            rows = row.items() if view == "memoria" else [(view, row)]
            for label, item in rows:
                print(f"{label}: median {item['mediana_ms']} ms, p95 {item['p95_ms']} ms, "
                      f"max {item['maximo_ms']} ms, {item['peticiones_por_minuto']:g} requests/min, "
                      f"{item['bytes_por_minuto']:g} body bytes/min")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
