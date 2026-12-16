"""Exercise the console measurement CLI and its server through an in-process transport."""

import builtins
from datetime import datetime, timezone
import errno
import http.client
from http.server import HTTPServer
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
from socketserver import BaseServer
import subprocess
import tempfile
import threading
import time
from types import SimpleNamespace

import pytest


REAL_SOCKET = socket.socket  # the bench replaces socket.socket; a test needs the real one
SCRIPT = Path(__file__).resolve().parents[1] / "skills/plugin-panel/scripts/console_measure.py"
PORT = 18769


class Clock:
    now = 0.0

    def __init__(self):
        self.waits = []

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        assert seconds >= 0
        self.waits.append(seconds)
        self.now += seconds
        assert self.now < 3600, "the pass must finish within its virtual time budget"


class ConsoleTransport:
    """Deliver HTTP to the current handler in process and record binds and responses."""

    def __init__(self):
        self.server = None
        self.binds = []
        self.connects = []
        self.requests = []
        self.versions = {"tasks.md": set(), "journal": set()}
        self.occupied = False
        self.wildcard_port = None
        self.unavailable_path = None
        self.closed = []

    def socket(self, family, kind, *_args, **_kwargs):
        assert (family, kind) == (socket.AF_INET, socket.SOCK_STREAM)
        transport = self

        class Listener:
            exclusive = False

            def bind(self, address):
                transport.binds.append(address)
                assert address[0] == "127.0.0.1"
                # Winsock can permit a specific bind over a default wildcard listener.
                if transport.occupied or (self.exclusive and address[1] == transport.wildcard_port):
                    raise OSError(errno.EADDRINUSE, "port already in use")
                self.address = (address[0], address[1] or PORT)

            def settimeout(self, _seconds):
                pass

            def connect_ex(self, address):
                # A wildcard listener answers a loopback connection; nothing else listens in the bench.
                return 0 if address[1] == transport.wildcard_port else errno.ECONNREFUSED

            def getsockname(self):
                return self.address

            def setsockopt(self, level, option, value):
                if level == socket.SOL_SOCKET and option == getattr(socket, "SO_EXCLUSIVEADDRUSE", None):
                    self.exclusive = bool(value)

            def listen(self, _backlog):
                pass

            def close(self):
                transport.closed.append(self)

        return Listener()

    def connect(self, connection):
        address = (connection.host, connection.port)
        self.connects.append(address)
        assert self.server is not None and address == self.server.server_address
        transport = self
        request = io.BytesIO()
        response = io.BytesIO()

        class HandlerSocket:
            def makefile(self, _mode, *_args):
                return io.BytesIO(request.getvalue())

            def sendall(self, data):
                response.write(data)

            def settimeout(self, _timeout):
                pass

        class ClientSocket:
            def sendall(self, data):
                request.write(data)

            def makefile(self, _mode):
                assert len(transport.requests) < 3000, "the pass must bound its requests"
                method, path, _version = request.getvalue().split(b"\r\n", 1)[0].decode("ascii").split()
                transport.observe_fixture()
                if path.endswith(transport.unavailable_path or "\0"):
                    response.write(b"HTTP/1.1 503 Service Unavailable\r\nContent-Length: 0\r\n\r\n")
                else:
                    transport.server.finish_request(HandlerSocket(), ("127.0.0.1", 1))
                raw = response.getvalue()
                transport.requests.append((method, path, raw.partition(b"\r\n\r\n")[2]))
                return io.BytesIO(raw)

            def close(self):
                pass

        connection.sock = ClientSocket()

    def observe_fixture(self):
        for workspace in self.server.workspaces.values():
            ledgers = sorted(workspace.root.glob("docs/roadmap/*/tasks.md"))
            journal = sorted(workspace.root.glob("docs/knowledge/journal/*.md"))
            for kind, paths in (("tasks.md", ledgers), ("journal", journal)):
                if paths:
                    self.versions[kind].add(tuple(path.read_bytes() for path in paths))


@pytest.fixture
def bench(tmp_path, monkeypatch):
    temp = tmp_path / "temp"
    temp.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(temp))
    clock = Clock()
    transport = ConsoleTransport()
    bind = HTTPServer.server_bind

    def server_bind(server):
        bind(server)
        transport.server = server
        snapshots = server.service.reads
        snapshots.clock = clock
        get = snapshots.get
        real_thread = threading.Thread

        class InlineRefresh(real_thread):
            def start(self):
                try:
                    self.run()
                finally:
                    snapshots.threads.discard(self)

        def inline_get(*args, **kwargs):
            with pytest.MonkeyPatch.context() as patch:
                patch.setattr(threading, "Thread", InlineRefresh)
                return get(*args, **kwargs)

        snapshots.get = inline_get

    monkeypatch.setattr(socket, "socket", transport.socket)
    monkeypatch.setattr(socket, "getfqdn", lambda host: host)
    monkeypatch.setattr(http.client.HTTPConnection, "connect", lambda connection: transport.connect(connection))
    monkeypatch.setattr(HTTPServer, "server_bind", server_bind)
    monkeypatch.setattr(BaseServer, "serve_forever", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(BaseServer, "shutdown", lambda _server: None)

    spec = importlib.util.spec_from_file_location("console_measure", SCRIPT)
    measure = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(measure)

    def run(*args, runs=3, sample=None):
        def unexpected_sleep(_seconds):
            pytest.fail("the pass must use the injected clock and sleep")

        with monkeypatch.context() as patch:
            # Keep the assertion local to the benchmark. subprocess.wait uses
            # time.sleep internally when a Git query is slow on POSIX.
            patch.setattr(measure, "time", SimpleNamespace(sleep=unexpected_sleep, monotonic=time.monotonic))
            if sample is not None:
                patch.setattr(measure.Measurement, "sample", sample)
            try:
                return measure.main(
                    ["--runs", str(runs), "--json", *args], clock=clock, sleep=clock.sleep
                )
            except SystemExit as error:
                return error.code

    return run, transport, clock, temp


def read_report(capsys):
    output = capsys.readouterr().out
    return json.loads(output) if output.strip() else {}


def test_pasada_completa_emite_metricas_por_vista(bench, capsys):
    run, transport, _, _ = bench
    status = run()
    captured = capsys.readouterr()
    assert status == 0, captured.err
    result = json.loads(captured.out)
    assert result.get("fuente") == "medido"
    assert result["intervalo_sondeo_s"] == 2
    views = result["vistas"]
    assert set(views) == {"inicio", "plan", "actividad", "memoria"}
    sizes = {}
    for method, path, body in transport.requests:
        if method == "GET" and path.startswith("/api/workspaces/"):
            route = path.split("/", 4)[-1]
            sizes.setdefault(route, []).append(len(body))
    plan_route = next((route for route in sizes if route.startswith("plans/")), None)
    assert plan_route is not None, "measure the open Plan view via its detail route"
    for metric, routes in (
        (views["inicio"], ("plans", "sessions", "runtimes", "native-sessions/cached")),
        (views["plan"], (plan_route,)),
        (views["actividad"], ("activity", "sessions")),
        (views["memoria"]["con_cache"], ("memory",)),
        (views["memoria"]["sin_cache"], ("memory",)),
    ):
        assert 0 <= metric["mediana_ms"] <= metric["p95_ms"] <= metric["maximo_ms"]
        cadence = [2, 4, 8, 8] if metric is views["inicio"] else [2] * len(routes)
        rates = dict(zip(routes, (60 / n for n in cadence)))
        assert metric["intervalo_sondeo_s"] == 2
        assert metric["intervalos_por_ruta_s"] == dict(zip(routes, cadence))
        assert metric["peticiones_por_minuto"] == pytest.approx(sum(rates.values()))
        assert 0 < sum(rates[r] * min(sizes[r]) for r in routes) <= metric["bytes_por_minuto"]
        assert metric["bytes_por_minuto"] <= sum(rates[r] * max(sizes[r]) for r in routes)


def test_muta_ledger_y_journal_y_reproduce_sondeo_de_dos_segundos(bench):
    run, transport, clock, _ = bench
    status = run(runs=4)
    assert len(transport.versions["tasks.md"]) >= 4
    assert len(transport.versions["journal"]) >= 4
    assert clock.waits.count(2) >= 4
    assert 4 not in clock.waits
    routes = {route.split("/", 4)[-1] for method, route, _ in transport.requests
              if method == "GET" and route.startswith("/api/workspaces/")}
    assert {"plans", "activity", "memory", "sessions", "runtimes", "native-sessions/cached"} <= routes
    assert any(route.startswith("plans/") for route in routes)
    assert status == 0


def test_actualiza_el_ledger_tras_un_bloqueo_transitorio_de_windows(bench, monkeypatch):
    run, transport, _, _ = bench
    replace = Path.replace
    was_blocked = False

    def replace_with_one_conflict(source, target):
        nonlocal was_blocked
        if target.name == "tasks.md" and target.exists() and not was_blocked:
            was_blocked = True
            error = PermissionError(errno.EACCES, "temporary sharing conflict")
            error.winerror = 5
            raise error
        return replace(source, target)

    monkeypatch.setattr(Path, "replace", replace_with_one_conflict)
    assert run(runs=1) == 0
    assert was_blocked and len(transport.versions["tasks.md"]) > 1


def test_informe_identifica_commit_y_fecha_de_la_medicion(bench, capsys):
    run, _, _, _ = bench
    commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=SCRIPT.parent, encoding="utf-8", errors="replace"
    ).strip()
    before = datetime.now(timezone.utc).date().isoformat()
    assert run(runs=1) == 0
    result = read_report(capsys)
    assert result.get("commit") == commit
    assert result.get("fecha") in {before, datetime.now(timezone.utc).date().isoformat()}


def test_dispersion_usa_las_medianas_de_las_pasadas_intercaladas(bench, capsys):
    run, _, _, _ = bench
    views = ("inicio", "plan", "actividad", "con_cache", "sin_cache")
    samples = {view: iter([1, 9, 10, 20, 3, 11]) for view in views}
    order = []

    system_sleep = time.sleep

    def sample(_client, view):
        assert time.sleep is system_sleep
        order.append(view)
        return next(samples[view]), 100

    assert run(runs=3, sample=sample) == 0
    result = read_report(capsys)
    assert result.get("dispersion"), "el informe debe declarar la dispersión entre medianas"
    assert result["repeticiones"] == 3
    assert result["muestras_por_pasada"] == 2
    assert order == [*views * 2, *(views[:3] + views[3:][::-1]) * 2, *views * 2]
    dispersion = result["dispersion"]
    for view in ("inicio", "plan", "actividad", "memoria_con_cache", "memoria_sin_cache"):
        assert dispersion["medianas_por_pasada_ms"][view] == [5, 15, 7]
        assert dispersion["rango_ms"][view] == 10
    assert result["vistas"]["inicio"]["p95_ms"] - result["vistas"]["inicio"]["mediana_ms"] == 10.5


def test_memoria_mide_cache_caliente_de_diez_segundos_y_sin_cache(bench, capsys):
    run, _, _, _ = bench
    status = run()
    memory = read_report(capsys).get("vistas", {}).get("memoria", {})
    assert {"con_cache", "sin_cache"} <= memory.keys()
    cached = memory["con_cache"]
    uncached = memory["sin_cache"]
    assert 8000 <= cached["mediana_ms"] <= 12000
    assert 0 <= uncached["maximo_ms"] <= 2000
    assert cached["p95_ms"] > uncached["p95_ms"]
    assert status == 0


def test_solo_escucha_en_loopback_y_escribe_en_el_temporal(bench, monkeypatch):
    run, transport, _, temp = bench
    writes = []
    opened = {}

    def resolve(path, dir_fd=None):
        base = opened[dir_fd] if dir_fd is not None else Path.cwd()
        return (base / os.fsdecode(path)).resolve()

    def check(destination):
        writes.append(destination)
        assert destination.is_relative_to(temp)

    def guard_open(open_file):
        def wrapped(path, mode="r", *args, **kwargs):
            if not isinstance(path, int) and any(flag in mode for flag in "wax+"):
                check(resolve(path))
            return open_file(path, mode, *args, **kwargs)
        return wrapped

    def guard_os_open(path, flags, *args, **kwargs):
        destination = resolve(path, kwargs.get("dir_fd"))
        if flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND):
            check(destination)
        fd = original_os_open(path, flags, *args, **kwargs)
        opened[fd] = destination
        return fd

    def guard_change(operation):
        def wrapped(path, *args, **kwargs):
            check(resolve(path, kwargs.get("dir_fd")))
            return operation(path, *args, **kwargs)
        return wrapped

    def guard_rename(operation):
        def wrapped(src, dst, **kwargs):
            check(resolve(src, kwargs.get("src_dir_fd")))
            check(resolve(dst, kwargs.get("dst_dir_fd")))
            return operation(src, dst, **kwargs)
        return wrapped

    original_os_open = os.open
    with monkeypatch.context() as patch:
        patch.setattr(builtins, "open", guard_open(builtins.open))
        patch.setattr(io, "open", guard_open(io.open))
        patch.setattr(os, "open", guard_os_open)
        for operation in ("mkdir", "unlink", "remove", "rmdir"):
            patch.setattr(os, operation, guard_change(getattr(os, operation)))
        for operation in ("rename", "replace"):
            patch.setattr(os, operation, guard_rename(getattr(os, operation)))
        status = run("--port", str(PORT), runs=1)

    assert transport.binds and all(address == ("127.0.0.1", PORT) for address in transport.binds)
    assert transport.connects and set(transport.connects) == {("127.0.0.1", PORT)}
    assert transport.closed
    assert any(path.name == "tasks.md" for path in writes)
    assert any(path.parent.name == "journal" and path.suffix == ".md" for path in writes)
    assert status == 0


def test_rechaza_workspace_fuera_del_temporal_antes_de_arrancar(bench):
    run, transport, _, temp = bench
    workspace = temp.with_name("workspace")
    workspace.mkdir()
    sentinel = workspace / "existing.txt"
    sentinel.write_bytes(b"keep")

    assert run("--workspace", str(workspace), runs=1) == 2
    assert transport.binds == transport.connects == []
    assert list(workspace.iterdir()) == [sentinel]
    assert sentinel.read_bytes() == b"keep"


def test_rechaza_puerto_ocupado_sin_elegir_otro(bench):
    run, transport, _, _ = bench
    transport.occupied = True

    assert run("--port", str(PORT), runs=1) == 2
    assert transport.binds == [("127.0.0.1", PORT)]
    assert transport.connects == []


def test_rechaza_puerto_con_listener_comodin_en_windows(bench, monkeypatch):
    run, transport, _, _ = bench
    monkeypatch.setattr(socket, "SO_EXCLUSIVEADDRUSE", -5, raising=False)
    transport.wildcard_port = PORT

    assert run("--port", str(PORT), runs=1) == 2
    assert transport.binds == []          # the probe refuses the port before any bind is attempted
    assert transport.connects == []
    assert transport.closed


def test_pasada_incompleta_sale_con_uno(bench):
    run, transport, _, _ = bench
    transport.unavailable_path = "/memory"

    assert run(runs=1) == 1
    assert any(path.endswith("/memory") for _, path, _ in transport.requests)


def test_un_listener_comodin_real_en_el_puerto_elegido_sale_con_dos_sin_medir():
    import sys
    listener = REAL_SOCKET(socket.AF_INET, socket.SOCK_STREAM)
    try:
        listener.bind(("0.0.0.0", 0))
        listener.listen(1)
        port = listener.getsockname()[1]
        result = subprocess.run([sys.executable, str(SCRIPT), "--port", str(port), "--runs", "1", "--json"],
                                capture_output=True, encoding="utf-8", timeout=30)
    finally:
        listener.close()
    assert result.returncode == 2, result.stdout + result.stderr
    assert result.stdout.strip() == ""


def test_el_informe_declara_si_el_arbol_tenia_cambios_sin_comitear(bench, capsys, monkeypatch):
    run, _, _, _ = bench
    real = subprocess.run

    def with_status(command, *args, **kwargs):
        if command[:2] == ["git", "status"]:
            return subprocess.CompletedProcess(command, 0, stdout=" M skills/plugin-panel/scripts/console_service.py\n", stderr="")
        return real(command, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", with_status)
    assert run(runs=1) == 0
    assert read_report(capsys).get("arbol_con_cambios") is True


def test_el_informe_declara_un_arbol_limpio_y_lo_deja_sin_declarar_si_git_falla(bench, capsys, monkeypatch):
    run, _, _, _ = bench
    real = subprocess.run
    outcome = {"stdout": ""}

    def with_status(command, *args, **kwargs):
        if command[:2] == ["git", "status"]:
            if outcome.get("fails"):
                raise OSError("git unavailable")
            return subprocess.CompletedProcess(command, 0, stdout=outcome["stdout"], stderr="")
        return real(command, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", with_status)
    assert run(runs=1) == 0
    assert read_report(capsys).get("arbol_con_cambios") is False
    outcome["fails"] = True
    assert run(runs=1) == 0
    assert read_report(capsys).get("arbol_con_cambios", "missing") is None

def test_home_period_includes_request_time_and_never_catches_up_in_bursts():
    spec = importlib.util.spec_from_file_location('cadence_measure', SCRIPT)
    measure = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(measure)
    for duration, expected in ((0.75, 2), (2.5, 4), (4.5, 6)):
        clock = Clock()
        starts = []

        def get(route):
            if route == 'plans':
                starts.append(clock())
                clock.now += duration
            return len(starts), 100, clock()

        client = SimpleNamespace(clock=clock, sleep=clock.sleep, get=get, warm=lambda *_: None,
                                 fixture=SimpleNamespace(change=lambda *_: None, visible=lambda view, n: n == 2))
        measure.Measurement.sample(client, 'inicio')
        assert starts[:2] == [0, expected]


def test_home_comparison_preserves_polling_and_isolates_the_portfolio_ttl(bench, capsys):
    run, _, _, _ = bench
    assert run('--compare-home', runs=2) == 0
    report = read_report(capsys)
    warm = report['vistas']['inicio']
    fresh = report['vistas']['inicio_sin_cache']
    assert warm['p95_ms'] >= 2000
    assert fresh['p95_ms'] < warm['p95_ms']
    assert fresh['intervalos_por_ruta_s'] == warm['intervalos_por_ruta_s']
    assert fresh['peticiones_por_minuto'] == warm['peticiones_por_minuto'] == 60
    assert report['vistas']['memoria']['con_cache']['mediana_ms'] >= 8000
