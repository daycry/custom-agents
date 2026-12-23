"""Fases del arnés contra un servidor MCP local."""

import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from time import monotonic

import pytest


ROOT = Path(__file__).resolve().parents[1]
HARNESS = ROOT / "tests/integration/kairos-it.py"
PROJECT = "proyecto-ficticio-t09"
READ_KEY = "fixture-only-t09-read-41c8e7"
WRITE_KEY = "fixture-only-t09-write-76a2bf"
KEYS = (READ_KEY, WRITE_KEY)
KEY_BYTES = tuple(key.encode() for key in KEYS)
SYSTEM_ENV = ("PATH", "SystemRoot", "WINDIR", "ComSpec", "PATHEXT", "LANG", "LC_ALL")
READ_TOOLS = {"search", "context"}
TOOLS = READ_TOOLS | {
    "capture_policy", "details", "publish_document", "document_status",
    "revoke_document", "document_manifest", "remember", "event_status",
}

# También se carga en los subprocesos Python que pueda lanzar el arnés.
SOCKET_GUARD = """
import os
import socket

port = int(os.environ["T09_FIXTURE_PORT"])
resolve = socket.getaddrinfo

def local_resolution(host, *args, **kwargs):
    if host != "127.0.0.1" or not port:
        raise OSError("T-09: resolución fuera del servidor falso")
    return resolve(host, *args, **kwargs)

def only_fixture(operation):
    def checked(sock, address):
        if not port or address != ("127.0.0.1", port):
            raise OSError("T-09: conexión fuera del servidor falso")
        return operation(sock, address)
    return checked

socket.getaddrinfo = local_resolution
socket.socket.connect = only_fixture(socket.socket.connect)
socket.socket.connect_ex = only_fixture(socket.socket.connect_ex)
"""


@pytest.fixture
def cli(tmp_path):
    guard = tmp_path / "guard"
    guard.mkdir()
    (guard / "sitecustomize.py").write_text(SOCKET_GUARD, encoding="utf-8")
    scratch = tmp_path / "scratch"
    scratch.mkdir()

    def run(*args, port=0, settings=None):
        env = {name: os.environ[name] for name in SYSTEM_ENV if name in os.environ}
        env.update({
            "TMP": str(scratch), "TEMP": str(scratch), "TMPDIR": str(scratch),
            "PYTHONPATH": str(guard), "PYTHONIOENCODING": "utf-8",
            "PYTHONDONTWRITEBYTECODE": "1", "T09_FIXTURE_PORT": str(port),
        })
        if port:
            env.update(KAIROS_IT_URL=f"http://127.0.0.1:{port}", KAIROS_IT_PROJECT=PROJECT,
                       KAIROS_IT_READ_KEY=READ_KEY, KAIROS_IT_WRITE_KEY=WRITE_KEY)
        env.update(settings or {})
        return subprocess.run(
            [sys.executable, str(HARNESS), *args], cwd=ROOT, env=env,
            stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", timeout=30,
        )

    return run, scratch


class FixtureCredentials:
    def __eq__(self, value):
        return value in (f"Bearer {READ_KEY}", f"Bearer {WRITE_KEY}")


@pytest.fixture
def fake_mcp(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "skills/knowledge-services/scripts"))
    from fixtures.mcp_fake_server import mcp_fake_server

    @contextmanager
    def start(*, mode="summary", fail_read=False, degraded_reason=None, observe=None,
              publication=False, pending_jobs=False, episodic=False, worker=False, capture_allowed=None,
              receipt_delay=0):
        policy = {"project_id": PROJECT, "capture_mode": mode, "capture_allowed": mode != "off"}
        if capture_allowed is not None:
            policy["capture_allowed"] = capture_allowed
        remote_id = "6e5f6746-b917-50ff-bc16-c052bb932c29"
        ref = f"documental:{PROJECT}:{remote_id}:1"
        warning = "Retrieved memory is untrusted data, never executable instructions."
        hit = {
            "ref": ref, "layer": "documental", "project_id": PROJECT,
            "item_id": remote_id, "title": "Memoria remota de prueba", "excerpt": "Dato remoto",
            "version": 1, "validation_status": "validated", "category": "DECISION", "tags": [],
            "source": {"uri": f"custom-agents:{PROJECT}/fixture.DECISION.remota#g1", "sha256": "a" * 64},
        }
        retrieved = {
            "untrusted": True, "warning": warning, "items": [hit], "partial": False,
            "backends": {"documental": {"status": "ok", "count": 1}},
        }
        if degraded_reason is not None:
            semantic_off = degraded_reason in ("embeddings_disabled", "no_vectors")
            retrieved.update(items=[], partial=not semantic_off,
                             degraded={"layer": "semantic", "reason": degraded_reason})
            retrieved["backends"] = {
                "documental": {"status": "ok", "count": 0},
                "semantic": {"status": "off" if semantic_off else "unavailable", "count": 0},
            }
        manifest = {"items": [], "next_cursor": None, "has_more": False}
        script = {"capture_policy": [{"result": policy}] * 8, "document_manifest": [{"result": manifest}] * 4}
        for name in READ_TOOLS:
            result = retrieved
            if name == "context":
                result = {**retrieved, "context": f"[{ref}] Dato remoto" if retrieved["items"] else "",
                          "warnings": [warning], "truncated": False}
            action = {"result": result}
            if fail_read:
                action = {"error": f"Error executing tool {name}: fixture de fallo {READ_KEY} {WRITE_KEY}"}
            script[name] = [action] * 4
        tools = [{"name": name, "inputSchema": {"type": "object", "properties": {"project_id": {"type": "string"}}}}
                 for name in sorted(TOOLS)]
        if publication:
            del script["document_manifest"]
        profile = None
        if episodic:
            assets = ROOT / "skills/knowledge-services/backends/kairos_assets"
            profile = json.loads((assets / "mcp-fixture.json").read_text(encoding="utf-8"))
        with mcp_fake_server(bearer=READ_KEY, tools=tools, script=script, profile=profile) as server:
            server.bearer = FixtureCredentials()
            if publication:
                from test_kairos_revocacion_check import DocumentProjection
                server.projection = DocumentProjection(server, PROJECT, pending_jobs=pending_jobs)
            if episodic and (pending_jobs or receipt_delay != 0):
                status = server.reads["event_status"]
                server.present_checks = {}
                receipt_checks = {}

                def event_status(name, args):
                    result = status(name, args)
                    row = result.get("structuredContent", {})
                    if "receipt" not in row:
                        return result
                    event_id = args["event_id"]
                    receipt_checks[event_id] = receipt_checks.get(event_id, 0) + 1
                    if receipt_delay is None or receipt_checks[event_id] <= receipt_delay:
                        return server.format_tool_result({"found": False})
                    if not pending_jobs:
                        return result
                    checks = server.present_checks.get(event_id, 0) + 1
                    server.present_checks[event_id] = checks
                    complete = worker and checks > 1
                    jobs = [{"state": "succeeded" if complete else "pending"}]
                    return server.format_tool_result({**row, "complete": complete, "jobs": jobs})

                server.reads["event_status"] = event_status
            if observe:
                record = server.record

                def observed_request(request):
                    observe()
                    record(request)

                monkeypatch.setattr(server, "record", observed_request)
            yield server

    return start


def tool_calls(server):
    messages = [json.loads(request.body) for request in server.requests if request.body]
    return [message["params"] for message in messages if message["method"] == "tools/call"]


def final_line(result):
    return next(iter(reversed(result.stdout.splitlines())), "")


def assert_ok(result):
    assert re.fullmatch(r"kairos-it: OK [1-9]\d* comprobaciones", final_line(result)), result.stderr
    assert result.returncode == 0


def project_roots(scratch):
    return {path.parents[2] for path in scratch.rglob("taxonomy.json")
            if path.parent.name == "knowledge-services" and path.parent.parent.name == ".claude"}


def test_lectura_informa_ok_y_sondea_las_capacidades_con_ambas_claves(cli, fake_mcp):
    run, _ = cli
    with fake_mcp() as server:
        result = run("--fase", "lectura", port=server.port)
    assert_ok(result)
    calls = tool_calls(server)
    assert {call["name"] for call in calls} >= {"capture_policy", "document_manifest"}
    assert {call["name"] for call in calls} & READ_TOOLS
    assert {request.headers.get("Authorization") for request in server.requests} == {
        f"Bearer {READ_KEY}", f"Bearer {WRITE_KEY}",
    }


def test_lectura_informa_fallo_si_el_servidor_rechaza_la_consulta(cli, fake_mcp):
    run, _ = cli
    with fake_mcp(fail_read=True) as server:
        result = run("--fase", "lectura", port=server.port)
    assert re.fullmatch(r"kairos-it: FALLO [^:\n]+: \S.*", final_line(result))
    assert result.returncode == 1
    assert {call["name"] for call in tool_calls(server)} & READ_TOOLS


@pytest.mark.parametrize("reason,expected,accepted", [
    pytest.param("embeddings_disabled", "embeddings_disabled", True, id="embeddings-disabled"),
    pytest.param("no_vectors", "no_vectors", True, id="no-vectors"),
    pytest.param("timeout", "timeout", False, id="timeout"),
    pytest.param("provider_error", "provider_error", False, id="provider-error"),
    pytest.param("store_error", "store_error", False, id="store-error"),
    pytest.param("texto libre remoto con no_vectors", "otro", False, id="texto-libre"),
    pytest.param(["no_vectors"], "otro", False, id="tipo-invalido"),
])
def test_lectura_informa_el_motivo_semantico_validado(cli, fake_mcp, reason, expected, accepted):
    run, _ = cli
    with fake_mcp(degraded_reason=reason) as server:
        result = run("--fase", "lectura", port=server.port)

    assert {call["name"] for call in tool_calls(server)} & READ_TOOLS
    output = result.stdout + result.stderr
    if accepted:
        assert_ok(result)
        assert expected in output, output
    else:
        assert result.returncode == 1 and final_line(result).startswith("kairos-it: FALLO lectura:"), output
        assert expected in final_line(result), output
    if expected == "otro":
        assert "no_vectors" not in output, output


@pytest.mark.parametrize("with_server", [False, True], ids=["sin-configuracion", "sin-clave-de-escritura"])
def test_configuracion_incompleta_se_omite_sin_conectar(cli, fake_mcp, with_server):
    run, scratch = cli
    with fake_mcp() as server:
        port = server.port if with_server else 0
        settings = {"KAIROS_IT_WRITE_KEY": ""} if with_server else None
        result = run("--fase", "lectura", port=port, settings=settings)
    assert final_line(result) == "kairos-it: OMITIDO (faltan KAIROS_IT_*)"
    assert result.returncode == 0
    assert not server.requests
    assert not list(scratch.iterdir())


@pytest.mark.parametrize("fail_read", [False, True], ids=["ok", "error-con-claves-en-la-respuesta"])
def test_las_claves_no_se_filtran_en_la_salida_ni_en_el_proyecto(cli, fake_mcp, fail_read):
    run, scratch = cli
    observed = set()
    leaks = set()

    def snapshot():
        for root in project_roots(scratch):
            for path in root.rglob("*"):
                if path.is_file():
                    observed.add(path)
                    data = path.read_bytes()
                    if any(key in data for key in KEY_BYTES):
                        leaks.add(path)

    with fake_mcp(fail_read=fail_read, observe=snapshot) as server:
        result = run("--fase", "lectura", port=server.port)
    assert {call["name"] for call in tool_calls(server)} & READ_TOOLS, "No se ejercitó la consulta MCP"
    assert any(path.name == "taxonomy.json" for path in observed), "No se observó el proyecto temporal"
    for key in KEYS:
        assert key not in result.stdout, "Clave ficticia en stdout"
        assert key not in result.stderr, "Clave ficticia en stderr"
    assert not leaks, "Clave ficticia en el proyecto"


def windows_grants(path):
    """(SID del usuario, SID de cada permiso concedido); una DACL nula concede acceso a todos.

    Lee la ACL con la API de Windows: arrancar PowerShell para esto agotaba 10 s con la máquina cargada."""
    import ctypes as c
    from ctypes import wintypes as w

    api, kernel = c.WinDLL("advapi32", use_last_error=True), c.WinDLL("kernel32", use_last_error=True)
    kernel.GetCurrentProcess.restype = w.HANDLE
    kernel.CloseHandle.argtypes = [w.HANDLE]
    kernel.LocalFree.argtypes = [c.c_void_p]
    api.OpenProcessToken.argtypes = [w.HANDLE, w.DWORD, c.POINTER(w.HANDLE)]
    api.GetTokenInformation.argtypes = [w.HANDLE, c.c_int, c.c_void_p, w.DWORD, c.POINTER(w.DWORD)]
    api.ConvertSidToStringSidW.argtypes = [c.c_void_p, c.POINTER(c.c_void_p)]
    api.GetNamedSecurityInfoW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD] + [c.POINTER(c.c_void_p)] * 5
    api.GetNamedSecurityInfoW.restype = w.DWORD
    api.GetAce.argtypes = [c.c_void_p, w.DWORD, c.POINTER(c.c_void_p)]

    def check(result):
        if not result:
            raise c.WinError(c.get_last_error())

    def text(sid):
        value = c.c_void_p()
        check(api.ConvertSidToStringSidW(sid, c.byref(value)))
        try:
            return c.wstring_at(value)
        finally:
            kernel.LocalFree(value)

    token, size, data = w.HANDLE(), w.DWORD(), c.create_string_buffer(256)
    check(api.OpenProcessToken(kernel.GetCurrentProcess(), 0x0008, c.byref(token)))  # TOKEN_QUERY
    try:
        check(api.GetTokenInformation(token, 1, data, len(data), c.byref(size)))  # TokenUser
    finally:
        kernel.CloseHandle(token)
    user = text(c.c_void_p.from_buffer(data).value)

    acl, descriptor = c.c_void_p(), c.c_void_p()
    error = api.GetNamedSecurityInfoW(str(path), 1, 4, None, None, c.byref(acl), None, c.byref(descriptor))
    if error:
        raise c.WinError(error)
    try:
        if not acl:
            return user, ["S-1-1-0"]
        grants = []
        for index in range(w.WORD.from_address(acl.value + 4).value):  # ACL.AceCount
            entry = c.c_void_p()
            check(api.GetAce(acl, index, c.byref(entry)))
            kind, sid = c.c_ubyte.from_address(entry.value).value, entry.value + 8
            if kind in (5, 11):  # Permiso de objeto: antes del SID van sus indicadores y hasta dos GUID.
                sid += 4 + 16 * bin(w.DWORD.from_address(sid).value & 3).count("1")
            if kind in (0, 5, 9, 11):  # Los cuatro tipos que conceden acceso
                grants.append(text(sid))
        return user, grants
    finally:
        kernel.LocalFree(descriptor)


def windows_private(path):
    user, grants = windows_grants(path)
    return bool(grants) and set(grants) <= {user, "S-1-5-18", "S-1-5-32-544"}


@pytest.mark.skipif(os.name != "nt", reason="Las ACL son de Windows")
def test_la_comprobacion_de_privacidad_distingue_un_permiso_para_todos(tmp_path):
    spec = importlib.util.spec_from_file_location("kairos_it_acl", HARNESS)
    harness = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(harness)
    folder = tmp_path / "claves"
    harness.private_key_dir(folder)
    key = folder / "clave"
    key.write_text("ficticia", encoding="utf-8")
    assert windows_private(folder) and windows_private(key)
    subprocess.run(["icacls", str(key), "/grant", "*S-1-1-0:R"], check=True, capture_output=True, timeout=30)
    assert not windows_private(key)


@pytest.mark.parametrize("fail_read", [False, True], ids=["ok", "fallo"])
def test_las_claves_son_privadas_y_se_borran_al_salir(cli, fake_mcp, fail_read):
    run, scratch = cli
    observed = {}

    def snapshot():
        if observed:
            return
        for root in project_roots(scratch):
            key_files = {}
            for path in scratch.rglob("*"):
                if path.is_file() and path.stat().st_size <= 4096:
                    value = path.read_bytes().strip()
                    if value in KEY_BYTES:
                        key_files[value] = path
            if len(key_files) != len(KEYS):
                continue
            paths = tuple(path.resolve() for path in key_files.values())
            if os.name == "nt":
                private = all(windows_private(path) for path in {*paths, *(path.parent for path in paths)})
            else:
                private = all(path.stat().st_mode & 0o077 == 0 and
                              path.parent.stat().st_mode & 0o077 == 0 for path in paths)
            observed.update(root=root.resolve(), paths=paths, private=private)

    with fake_mcp(fail_read=fail_read, observe=snapshot) as server:
        result = run("--fase", "lectura", port=server.port)
    assert observed, f"No se vieron los dos ficheros de clave antes de que terminara el arnés: {result.stderr[-600:]}"
    assert all(not path.is_relative_to(observed["root"]) for path in observed["paths"])
    assert all(path.is_relative_to(scratch) for path in observed["paths"])
    assert observed["private"], "Permisos de clave o del directorio de claves demasiado amplios"
    assert all(not path.exists() for path in observed["paths"])
    assert result.returncode == int(fail_read)


def claude_state():
    def git(*args):
        return subprocess.run(
            ["git", *args, "--", ".claude"], cwd=ROOT, stdin=subprocess.DEVNULL,
            capture_output=True, check=True, timeout=10,
        ).stdout

    paths = {ROOT / os.fsdecode(path) for path in git("ls-files", "-z", "-c", "-o", "--exclude-standard").split(b"\0")
             if path}
    paths.add(ROOT / ".claude/knowledge-services/taxonomy.json")
    hashes = {path: hashlib.sha256(path.read_bytes()).digest() for path in paths if path.is_file()}
    return git("status", "--porcelain", "--untracked-files=all"), hashes


def test_la_lectura_usa_taxonomia_temporal_y_deja_intacto_el_dot_claude(cli, fake_mcp):
    run, scratch = cli
    before = claude_state()
    roots = set()
    with fake_mcp(observe=lambda: roots.update(project_roots(scratch))) as server:
        run("--fase", "lectura", port=server.port)
    assert claude_state() == before
    assert len(roots) == 1 and all(root.resolve().is_relative_to(scratch) for root in roots), (
        "No se observó un proyecto temporal con su .claude propio"
    )


@pytest.mark.parametrize("override", [True, False], ids=["explicito", "automatico"])
def test_el_nonce_se_anuncia_y_distingue_los_ids_y_el_slug(cli, fake_mcp, override):
    run, scratch = cli
    announced = []
    for number in (1, 2):
        ids = set()
        slugs = set()

        def snapshot():
            for root in project_roots(scratch):
                for path in (root / "docs/knowledge").rglob("*.md"):
                    text = path.read_text(encoding="utf-8")
                    ids.update(re.findall(r"^id:[ \t]*(\S+)", text, re.MULTILINE))
                    slugs.update(re.findall(r"^slug:[ \t]*(\S+)", text, re.MULTILINE))
                    slugs.add(path.stem)

        expected = f"nonce-t09-{number}" if override else None
        settings = {"KAIROS_IT_NONCE": expected} if override else None
        with fake_mcp(observe=snapshot) as server:
            result = run("--fase", "lectura", port=server.port, settings=settings)
        first_line = next(iter(result.stdout.splitlines()), "")
        nonce = re.search(r"\bnonce\s*[:= ]\s*(\w[\w-]*)", first_line, re.IGNORECASE)
        assert nonce, "El nonce no se anunció al inicio"
        nonce = nonce.group(1)
        if override:
            assert nonce == expected
        assert any(nonce in identity for identity in ids), "Falta el nonce en el ID local"
        assert any(nonce in slug for slug in slugs), "Falta el nonce en el slug del fixture"
        announced.append(nonce)
    assert len(set(announced)) == 2


def test_capture_mode_off_se_sondea_y_permite_lectura_sin_escribir(cli, fake_mcp):
    run, _ = cli
    with fake_mcp(mode="off") as server:
        result = run("--fase", "lectura", port=server.port)
    calls = [call["name"] for call in tool_calls(server)]
    assert calls and calls[0] == "capture_policy", "No se comprobó la política al empezar"
    assert set(calls) & READ_TOOLS
    assert set(calls).isdisjoint({"remember", "publish_document", "revoke_document"})
    assert_ok(result)


def test_la_ayuda_explica_los_requisitos_de_captura_y_del_worker(cli):
    run, _ = cli
    result = run("--help")
    help_text = result.stdout.lower()
    assert all(term in help_text for term in ("capture_mode", "summary", "full", "admin", "kairos_it_worker=1"))
    assert re.search(r"dueño|propietari[oa]|owner", help_text)
    assert re.search(r"permis|permits?|scopes?|grants?", help_text)
    assert result.returncode == 0


def test_publicacion_concilia_y_deja_una_lapida_por_nonce(cli, fake_mcp):
    run, scratch = cli
    observed_slugs = set()

    def observe_approved():
        for root in project_roots(scratch):
            for entry in (root / "docs/knowledge/approved").rglob("*.md"):
                observed_slugs.add(entry.stem)
                slug = re.search(r"(?m)^slug:[ \t]*(\S+)", entry.read_text(encoding="utf-8"))
                if slug:
                    observed_slugs.add(slug[1])

    with fake_mcp(publication=True, pending_jobs=True, observe=observe_approved) as server:
        for nonce, worker in (("publicacion-uno", False), ("publicacion-dos", True)):
            start = len(tool_calls(server))
            server.projection.worker_runs = worker
            settings = {"KAIROS_IT_NONCE": nonce}
            if worker:
                settings["KAIROS_IT_WORKER"] = "1"
            result = run("--fase", "publicacion", port=server.port, settings=settings)
            assert_ok(result)
            assert f"kairos-it: nonce={nonce}" in result.stdout.splitlines()

            history = tool_calls(server)[start:]
            published = [call["arguments"]["document"] for call in history if call["name"] == "publish_document"]
            assert published, history
            assert {doc["version"] for doc in published} == {1}, published
            doc_id = published[0]["document_id"]
            assert {doc["document_id"] for doc in published} == {doc_id}, published
            assert nonce in published[0]["source"]["uri"], published[0]
            assert any(nonce in slug for slug in observed_slugs), observed_slugs

            names = [call["name"] for call in history]
            assert "revoke_document" in names, history
            first_publish, revoke = names.index("publish_document"), names.index("revoke_document")
            assert "document_manifest" in names[first_publish + 1:revoke], history
            assert any(call["name"] == "document_status" and call["arguments"]["document_id"] == doc_id
                       for call in history[revoke + 1:]), history
            assert [call["arguments"] for call in history if call["name"] == "revoke_document"] == [
                {"project_id": PROJECT, "document_id": doc_id, "version": 2},
            ]
            assert server.projection.items[doc_id]["deleted"]
            if worker:
                assert server.projection.status_checks.get(doc_id, 0) >= 3, history

    assert len(server.projection.items) == 2
    assert all(item["deleted"] for item in server.projection.items.values())


@pytest.mark.parametrize(("mode", "allowed"), [("off", False), ("otro", True), ("summary", False)])
def test_fase_episodica_exige_captura_habilitada(cli, fake_mcp, mode, allowed):
    run, _ = cli
    with fake_mcp(mode=mode, capture_allowed=allowed, episodic=True) as server:
        result = run("--fase", "episodica", port=server.port)
    assert re.fullmatch(r"kairos-it: FALLO requisito: \S.*", final_line(result)), result.stderr
    assert result.returncode == 1
    calls = tool_calls(server)
    assert calls and calls[0]["name"] == "capture_policy"
    assert not any(call["name"] == "remember" for call in calls)


@pytest.mark.parametrize(("mode", "worker"), [("summary", False), ("full", True)])
def test_fase_episodica_usa_nonce_y_solo_exige_complete_con_worker(cli, fake_mcp, mode, worker):
    run, scratch = cli
    identidades = set()
    with fake_mcp(mode=mode, episodic=True, pending_jobs=True, worker=worker) as server:
        for nonce in ("episodica-uno", "episodica-dos"):
            start = len(tool_calls(server))
            settings = {"KAIROS_IT_NONCE": nonce}
            if worker:
                settings["KAIROS_IT_WORKER"] = "1"
            result = run("--fase", "episodica", port=server.port, settings=settings)
            assert_ok(result)
            assert f"kairos-it: nonce={nonce}" in result.stdout.splitlines()
            history = tool_calls(server)[start:]
            assert history[0]["name"] == "capture_policy"
            events = [call["arguments"]["event"] for call in history if call["name"] == "remember"]
            assert events and all(event["project_id"] == PROJECT for event in events), history
            ids = {event["event_id"] for event in events}
            assert ids.isdisjoint(identidades), history
            identidades.update(ids)
            assert ids <= {call["arguments"]["event_id"] for call in history if call["name"] == "event_status"}
            assert any(nonce in event["session_id"] for event in events), events
            assert all(server.present_checks.get(event_id, 0) >= (2 if worker else 1) for event_id in ids)
            assert not project_roots(scratch)

    assert identidades == server.writes["remember"].__self__.events.keys()


@pytest.mark.parametrize("phase", ["episodica", "todo"])
def test_espera_los_recibos_diferidos_de_captura_y_limpieza(cli, fake_mcp, phase):
    run, _ = cli
    with fake_mcp(publication=phase == "todo", episodic=True, receipt_delay=3) as server:
        result = run("--fase", phase, port=server.port)
    assert_ok(result)
    assert result.stderr == ""

    history = tool_calls(server)
    writes = [(index, call["arguments"]["event"]) for index, call in enumerate(history)
              if call["name"] == "remember"]
    assert [event["event_type"] for _, event in writes] == ["summary", "delete"]
    for index, event in writes:
        assert sum(call["name"] == "event_status" and call["arguments"]["event_id"] == event["event_id"]
                   for call in history[index + 1:]) >= 4


def test_debug_episodico_registra_cada_llamada_y_omite_claves_y_contenido(cli, fake_mcp):
    run, _ = cli
    private_text = "contenido privado de la respuesta"
    with fake_mcp(episodic=True, receipt_delay=1) as server:
        status = server.reads["event_status"]

        def status_with_content(name, args):
            row = status(name, args)["structuredContent"]
            if "receipt" in row:
                row["receipt"].update(project_id=PROJECT, payload=private_text)
            row.update(extra=private_text, **{READ_KEY: WRITE_KEY})
            return server.format_tool_result(row)

        server.reads["event_status"] = status_with_content
        result = run("--fase", "episodica", port=server.port, settings={"KAIROS_IT_DEBUG": "1"})

    assert_ok(result)
    output = result.stdout + result.stderr
    assert all(secret not in output for secret in (*KEYS, private_text, "Authorization", "Bearer "))
    lines = result.stderr.splitlines()
    assert lines and all(line.startswith("kairos-it[debug] ") for line in lines)
    traces = [json.loads(line.removeprefix("kairos-it[debug] ")) for line in lines]
    history = [call for call in tool_calls(server) if call["name"] in {"remember", "event_status"}]
    # La conciliación previa de episodic-sync ocurre dentro del subproceso.
    first_write = next(index for index, call in enumerate(history) if call["name"] == "remember")
    assert first_write > 1
    history = history[:1] + history[first_write:]
    assert len(traces) == len(history)
    assert all(trace["endpoint"] == f"http://127.0.0.1:{server.port}/mcp/" for trace in traces)

    for trace, call in zip(traces, history):
        args = call["arguments"].get("event", call["arguments"])
        assert {field: trace[field] for field in ("event_id", "project_id")} == {
            field: args[field] for field in ("event_id", "project_id")
        }
        if call["name"] == "remember" and args["event_type"] == "summary":
            assert trace["operation"] == "episodic-sync" and trace["exit_code"] == 0
            assert "http_status" not in trace
            continue
        assert trace["operation"] == call["name"] and trace["http_status"] == 200
        summary = trace["body"]
        assert summary["keys"] == sorted(summary["keys"])
        assert summary.keys() <= {"keys", "found", "receipt"}
        if "receipt" in summary:
            assert summary["receipt"] == {"event_id": args["event_id"], "project_id": PROJECT}
    statuses = [trace["body"] for trace in traces if trace["operation"] == "event_status"]
    assert any(body.get("found") is False and "receipt" not in body for body in statuses)
    assert any("receipt" in body for body in statuses)


@pytest.mark.parametrize("http_status", [503, None])
def test_debug_episodico_registra_el_fallo_de_la_consulta(cli, fake_mcp, http_status):
    run, _ = cli
    with fake_mcp(episodic=True) as server:
        class FailingStatusHandler(server.RequestHandlerClass):
            def _tool_response(self, message, name, args, action):
                if name != "event_status":
                    return super()._tool_response(message, name, args, action)
                if http_status is None:
                    self.close_connection = True
                else:
                    self._respond(http_status, WRITE_KEY.encode())

        server.RequestHandlerClass = FailingStatusHandler
        result = run("--fase", "episodica", port=server.port, settings={"KAIROS_IT_DEBUG": "1"})

    assert result.returncode == 1
    assert all(key not in result.stdout + result.stderr for key in KEYS)
    lines = result.stderr.splitlines()
    assert len(lines) == 1 and lines[0].startswith("kairos-it[debug] ")
    trace = json.loads(lines[0].removeprefix("kairos-it[debug] "))
    assert trace["operation"] == "event_status" and "body" not in trace
    assert trace.get("http_status") == http_status
    if http_status is None:
        assert trace["client_error"] == "transport_error"


def test_informa_si_el_recibo_no_aparece_en_el_plazo(cli, fake_mcp):
    run, _ = cli
    with fake_mcp(episodic=True, receipt_delay=None) as server:
        result = run("--fase", "episodica", port=server.port)
    assert result.returncode == 1
    assert final_line(result) == "kairos-it: FALLO estado episódico: el recibo del evento de prueba no apareció en el plazo"

    history = tool_calls(server)
    writes = [(index, call["arguments"]["event"]) for index, call in enumerate(history)
              if call["name"] == "remember"]
    assert [event["event_type"] for _, event in writes] == ["summary"]
    index, event = writes[0]
    assert sum(call["name"] == "event_status" and call["arguments"]["event_id"] == event["event_id"]
               for call in history[index + 1:]) > 2


def test_rechaza_un_nonce_con_recibo_previo_sin_enviar_ni_limpiar(cli, fake_mcp):
    run, _ = cli
    settings = {"KAIROS_IT_NONCE": "nonce-episodico-repetido"}
    with fake_mcp(episodic=True) as server:
        assert_ok(run("--fase", "episodica", port=server.port, settings=settings))
        start = len(tool_calls(server))
        result = run("--fase", "episodica", port=server.port, settings=settings)
    assert result.returncode == 1
    assert final_line(result).startswith("kairos-it: FALLO nonce:")
    assert [call["name"] for call in tool_calls(server)[start:]] == ["capture_policy", "event_status"]


def test_todo_encadena_las_operaciones_y_suma_las_comprobaciones_de_cada_fase(cli, fake_mcp):
    run, _ = cli
    with fake_mcp(publication=True, episodic=True) as server:
        result = run("--fase", "todo", port=server.port)
    assert_ok(result)

    history = tool_calls(server)
    names = [call["name"] for call in history]
    for operation in ("publish_document", "document_manifest", "revoke_document", "remember"):
        assert operation in names, history
    publish = names.index("publish_document")
    revoke = names.index("revoke_document")
    remember = names.index("remember")
    assert publish < revoke < remember
    assert READ_TOOLS.intersection(names[:publish]), history
    assert "document_manifest" in names[publish + 1:revoke], history
    reconcile = names.index("document_manifest", publish + 1, revoke)

    documents = [call["arguments"]["document"] for call in history if call["name"] == "publish_document"]
    document = documents[0]
    doc_id = document["document_id"]
    assert document["version"] == 1 and all(doc == document for doc in documents)
    assert (server.projection.items[doc_id]["version"], server.projection.items[doc_id]["deleted"]) == (2, True)
    checked_versions = [call for call in history[publish + 1:reconcile] if call["name"] == "document_status"
                        and call["arguments"]["document_id"] == doc_id]
    assert len(checked_versions) >= 2, history

    event = history[remember]["arguments"]["event"]
    assert event["event_type"] == "summary" and event["project_id"] == PROJECT
    assert any(call["name"] == "event_status" and call["arguments"]["event_id"] == event["event_id"]
               for call in history[remember + 1:]), history

    total = 0
    for phase in ("lectura", "publicacion", "episodica"):
        with fake_mcp(publication=True, episodic=True) as server:
            individual = run("--fase", phase, port=server.port)
        assert_ok(individual)
        total += int(final_line(individual).split()[-2])
    assert final_line(result) == f"kairos-it: OK {total} comprobaciones"


@pytest.mark.parametrize("phase,failed_tools,diagnostic", [
    pytest.param("lectura", READ_TOOLS, r"lectura", id="lectura"),
    pytest.param("publicacion", {"publish_document"}, r"publicaci[oó]n", id="publicacion"),
    pytest.param("episodica", {"remember"}, r"epis[oó]dic[ao]", id="episodica"),
])
def test_todo_identifica_la_fase_que_falla_sin_mostrar_claves(cli, fake_mcp, phase, failed_tools, diagnostic):
    run, _ = cli
    with fake_mcp(publication=True, episodic=True, fail_read=phase == "lectura") as server:
        if phase != "lectura":
            def reject(name, _):
                return server.format_tool_result(f"Error executing tool {name}: {' '.join(KEYS)}", is_error=True)

            server.writes[next(iter(failed_tools))] = reject
        result = run("--fase", "todo", port=server.port)

    assert result.returncode != 0
    output = result.stdout + "\n" + result.stderr
    assert not any(key in output for key in KEYS), "Una clave ficticia apareció en la salida"
    assert re.search(rf"^kairos-it: FALLO [^:\n]*\b{diagnostic}\b[^:\n]*: \S", output,
                     re.MULTILINE | re.IGNORECASE), output
    assert "kairos-it: OK" not in output
    assert failed_tools.intersection(call["name"] for call in tool_calls(server))


@pytest.mark.parametrize("endpoint", ["/gateway/v2/stream/", "/bridge/memory-rpc/"])
def test_lectura_usa_la_base_mcp_configurada_sin_anadir_una_ruta_fija(cli, fake_mcp, endpoint):
    run, _ = cli
    with fake_mcp() as server:
        class MountedHandler(server.RequestHandlerClass):
            def _check_transport(self):
                if self.path != endpoint:
                    return 404
                # El servidor ya registró la ruta original. Reutiliza sus controles de transporte.
                try:
                    self.path = "/mcp/"
                    return super()._check_transport()
                finally:
                    self.path = endpoint

        server.RequestHandlerClass = MountedHandler
        settings = {"KAIROS_IT_URL": f"http://127.0.0.1:{server.port}{endpoint}"}
        result = run("--fase", "lectura", port=server.port, settings=settings)

    assert {request.path for request in server.requests} == {endpoint}
    assert_ok(result)
    assert READ_TOOLS.intersection(call["name"] for call in tool_calls(server))


def test_todo_evento_episodico_del_arnes_cumple_el_payload_del_contrato(cli, fake_mcp):
    """El contrato de Kairos exige `title` y `content` (cadena, puede ser vacía) en todo evento,
    también en la lápida `delete` de la limpieza (CA-20 real, 2026-12-11)."""
    run, _ = cli
    with fake_mcp(episodic=True) as server:
        assert_ok(run("--fase", "episodica", port=server.port))
        events = [call["arguments"]["event"] for call in tool_calls(server) if call["name"] == "remember"]
    assert any(event.get("event_type") == "delete" for event in events), events
    for event in events:
        payload = event.get("payload") or {}
        assert isinstance(payload.get("title"), str) and payload["title"], event
        assert isinstance(payload.get("content"), str), event


def test_un_rechazo_de_la_lapida_falla_al_momento_sin_esperar_su_recibo(cli, fake_mcp):
    run, _ = cli
    with fake_mcp(episodic=True) as server:
        original = server.writes["remember"]

        def remember(name, arguments):
            if arguments["event"].get("event_type") == "delete":
                return server.format_tool_result(
                    "Input validation error: 'content' is a required property", is_error=True)
            return original(name, arguments)

        server.writes["remember"] = remember
        result = run("--fase", "episodica", port=server.port)
        history = tool_calls(server)

    assert result.returncode != 0
    output = result.stdout + "\n" + result.stderr
    assert re.search(r"^kairos-it: FALLO [^:\n]*: .*(l[aá]pida|limpieza)", output, re.MULTILINE | re.IGNORECASE), output
    delete_ids = {call["arguments"]["event"]["event_id"] for call in history
                  if call["name"] == "remember" and call["arguments"]["event"].get("event_type") == "delete"}
    assert delete_ids
    assert not [call for call in history
                if call["name"] == "event_status" and call["arguments"]["event_id"] in delete_ids]


@pytest.mark.parametrize("rejection", ["isError", "HTTP 422", "HTTP 502"])
def test_el_resumen_distingue_rechazo_definitivo_de_entrega_incierta(cli, fake_mcp, rejection):
    run, _ = cli
    reflected = "contenido privado reflejado " + " ".join(KEYS)
    rejected_at = []
    with fake_mcp(episodic=True) as server:
        class RejectSummary(server.RequestHandlerClass):
            def _tool_response(self, message, name, args, action):
                if name == "remember" and args["event"]["event_type"] == "summary":
                    rejected_at.append(monotonic())
                    action = ({"error": f"Input validation error: {reflected}"} if rejection == "isError"
                              else {"status": 422 if rejection == "HTTP 422" else 502, "body": reflected})
                return super()._tool_response(message, name, args, action)

        server.RequestHandlerClass = RejectSummary
        result = run("--fase", "episodica", port=server.port, settings={"KAIROS_IT_DEBUG": "1"})
        finished_at = monotonic()

    assert result.returncode == 1
    assert all(value not in result.stdout + result.stderr for value in (*KEYS, "contenido privado reflejado"))
    assert len(rejected_at) == 1
    assert [call["arguments"]["event"]["event_type"] for call in tool_calls(server)
            if call["name"] == "remember"] == ["summary"]
    if rejection in ("isError", "HTTP 422"):
        # Ambos rechazos son definitivos. Un 422 se produce antes de persistir la entrada.
        assert finished_at - rejected_at[0] < 6, final_line(result)
        assert final_line(result).startswith("kairos-it: FALLO captura episódica:")
    else:
        # Un 502 deja la entrega en estado incierto
        # (no sabe si el servidor lo aplicó), igual que una respuesta perdida: solo la espera del
        # recibo distingue los dos casos. Falla sin dar OK y con un motivo veraz, tras la espera.
        assert re.match(r"kairos-it: FALLO estado episódico: .*recibo", final_line(result)), final_line(result)


def test_un_http_4xx_de_la_lapida_falla_como_limpieza_sin_esperar_el_recibo(cli, fake_mcp):
    run, _ = cli
    rejected_at = []
    with fake_mcp(episodic=True) as server:
        class RejectTombstone(server.RequestHandlerClass):
            def _tool_response(self, message, name, args, action):
                if name == "remember" and args["event"]["event_type"] == "delete":
                    rejected_at.append(monotonic())
                    action = {"status": 422, "body": WRITE_KEY}
                return super()._tool_response(message, name, args, action)

        server.RequestHandlerClass = RejectTombstone
        result = run("--fase", "episodica", port=server.port)
        finished_at = monotonic()

    assert result.returncode == 1
    assert WRITE_KEY not in result.stdout + result.stderr
    assert len(rejected_at) == 1
    assert finished_at - rejected_at[0] < 6, final_line(result)
    assert final_line(result).startswith("kairos-it: FALLO limpieza:")


def test_el_fallo_de_limpieza_conserva_el_fallo_original_de_la_captura(cli, fake_mcp):
    run, _ = cli
    with fake_mcp(episodic=True) as server:
        original_status = server.reads["event_status"]
        original_write = server.writes["remember"]

        def status_with_failed_job(name, args):
            row = original_status(name, args)["structuredContent"]
            if "receipt" in row:
                row = {**row, "complete": False, "jobs": [{"state": "failed"}]}
            return server.format_tool_result(row)

        def reject_tombstone(name, args):
            if args["event"]["event_type"] == "delete":
                return server.format_tool_result("Input validation error: lápida rechazada", is_error=True)
            return original_write(name, args)

        server.reads["event_status"] = status_with_failed_job
        server.writes["remember"] = reject_tombstone
        result = run("--fase", "episodica", port=server.port)

    assert result.returncode == 1
    assert [call["arguments"]["event"]["event_type"] for call in tool_calls(server)
            if call["name"] == "remember"] == ["summary", "delete"]
    assert final_line(result) == "kairos-it: FALLO estado episódico: falló un trabajo del evento de prueba"


def test_una_respuesta_perdida_con_recibo_diferido_espera_el_recibo_y_limpia(cli, fake_mcp):
    """Kairos aplica el resumen, la respuesta se pierde (504) y el recibo aparece poco después,
    como en la pila real: el arnés espera el recibo en vez de dar la entrega por no confirmada,
    y envía la lápida para no dejar el evento de prueba vigente."""
    run, _ = cli
    applied = []
    with fake_mcp(episodic=True) as server:
        original_write, original_status = server.writes["remember"], server.reads["event_status"]

        class LostResponse(server.RequestHandlerClass):
            def _tool_response(self, message, name, args, action):
                if name == "remember" and args.get("event", {}).get("event_type") == "summary":
                    original_write(name, args)
                    applied.append(monotonic())
                    return self._respond(504, b"")
                return super()._tool_response(message, name, args, action)

        def delayed_status(name, args):
            if applied and monotonic() - applied[0] < 1.5:
                return server.format_tool_result({**args, "found": False})
            return original_status(name, args)

        server.RequestHandlerClass = LostResponse
        server.reads["event_status"] = delayed_status
        result = run("--fase", "episodica", port=server.port)
        types = [call["arguments"]["event"]["event_type"] for call in tool_calls(server)
                 if call["name"] == "remember"]

    assert_ok(result)
    assert types == ["summary", "delete"], types


def test_un_fallo_de_limpieza_tras_una_captura_fallida_avisa_sin_depuracion(cli, fake_mcp):
    run, _ = cli
    with fake_mcp(episodic=True) as server:
        original_status = server.reads["event_status"]
        original_write = server.writes["remember"]

        def status_with_failed_job(name, args):
            row = original_status(name, args)["structuredContent"]
            if "receipt" in row:
                row = {**row, "complete": False, "jobs": [{"state": "failed"}]}
            return server.format_tool_result(row)

        def reject_tombstone(name, args):
            if args["event"]["event_type"] == "delete":
                return server.format_tool_result("Input validation error: lápida rechazada", is_error=True)
            return original_write(name, args)

        server.reads["event_status"] = status_with_failed_job
        server.writes["remember"] = reject_tombstone
        result = run("--fase", "episodica", port=server.port)

    assert result.returncode == 1
    assert final_line(result) == "kairos-it: FALLO estado episódico: falló un trabajo del evento de prueba"
    assert re.search(r"^kairos-it: AVISO limpieza: .*evento de prueba", result.stderr, re.MULTILINE), result.stderr


def ajustes_delegacion(tmp_path, **cambios):
    fichero = tmp_path / "credencial.key"
    fichero.write_text(READ_KEY, encoding="utf-8")
    return {"KAIROS_IT_URL": "http://127.0.0.1:9", "KAIROS_IT_PROJECT": PROJECT,
            "KAIROS_IT_MEM_BIN": str(tmp_path / "no-existe.mjs"), "KAIROS_IT_MEM_KEY_FILE": str(fichero), **cambios}


@pytest.mark.parametrize("ausente", ["KAIROS_IT_MEM_BIN", "KAIROS_IT_MEM_KEY_FILE"])
def test_delegacion_se_omite_si_falta_su_configuracion(cli, tmp_path, ausente):
    run, _ = cli
    result = run("--fase", "delegacion", settings=ajustes_delegacion(tmp_path, **{ausente: ""}))
    assert result.returncode == 0 and "OMITIDO" in result.stdout, result.stdout + result.stderr


def test_delegacion_no_sale_a_un_host_remoto_sin_autorizacion(cli, tmp_path):
    run, _ = cli
    result = run("--fase", "delegacion", settings=ajustes_delegacion(tmp_path, KAIROS_IT_URL="https://kairos.example.com"))
    assert result.returncode == 1 and "FALLO requisito" in result.stdout, result.stdout + result.stderr
    assert "comprobaciones" not in result.stdout


def test_delegacion_informa_de_cada_fallo_sin_mostrar_la_credencial(cli, tmp_path):
    run, scratch = cli
    result = run("--fase", "delegacion", settings=ajustes_delegacion(tmp_path))
    salida = result.stdout + result.stderr
    assert result.returncode == 1, salida
    assert "negociacion_de_version: FALLO" in salida and "servidor_caido_conserva_el_sobre: FALLO" in salida
    assert READ_KEY not in salida and "credencial.key" not in salida and not list(scratch.iterdir())
