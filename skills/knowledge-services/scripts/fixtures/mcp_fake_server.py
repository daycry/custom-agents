"""Servidor MCP HTTP local para pruebas, con respuestas programables."""

import json
import sys
from collections import deque
from contextlib import contextmanager
from dataclasses import dataclass
from functools import partial
from http.client import HTTPMessage
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Condition, Thread
from time import monotonic
from time import sleep as default_sleep
from typing import Optional


_LOOPBACK = "127.0.0.1"
_LIMIT = 262_144
_DRAIN_LIMIT = 1024 * 1024
_DRAIN_TIMEOUT = 1.0
_TRUNCATION = "\n[Output truncated.]"
_MCP_MEDIA_TYPES = {"application/json", "text/event-stream"}


def _json_bytes(value, *, indent=None):
    return json.dumps(value, ensure_ascii=False, indent=indent).encode("utf-8")


def _tool_result(value, *, truncation_marker, is_error=False):
    text = value if isinstance(value, str) else _json_bytes(value, indent=2).decode("utf-8")
    encoded = text.encode("utf-8")
    truncated = len(encoded) > _LIMIT
    if truncated:
        budget = _LIMIT - len(truncation_marker.encode("utf-8"))
        text = encoded[:budget].decode("utf-8", errors="ignore") + truncation_marker
    result = {"content": [{"type": "text", "text": text}], "isError": is_error}
    if isinstance(value, dict) and not truncated and not is_error:
        result["structuredContent"] = value
    return result


def _render_response(template, values):
    """Resuelve referencias del perfil como $record.version y $query.id."""
    if isinstance(template, dict):
        return {key: _render_response(value, values) for key, value in template.items()}
    if isinstance(template, list):
        return [_render_response(value, values) for value in template]
    if isinstance(template, str) and template.startswith("$"):
        value = values
        for field in template[1:].split("."):
            value = value.get(field) if isinstance(value, dict) else None
        return value
    return template


@dataclass(frozen=True)
class RecordedRequest:
    path: str
    headers: HTTPMessage
    body: Optional[bytes]


class _VersionedStore:
    """Un almacén por pareja de herramientas definida en el perfil de prueba."""

    def __init__(self, schema, profile, tool_result):
        self.payload_field = schema["payload"]
        self.record_field = schema["recordId"]
        self.event_field = schema.get("eventId")
        self.conflict = profile["conflict"]
        self.not_found = profile["notFound"]
        self.responses = schema["responses"]
        self.tool_result = tool_result
        self.records = {}
        self.events = {}

    def write(self, name, args):
        if self.payload_field in args:
            payload = args[self.payload_field]
            if not isinstance(payload, dict):
                return self.tool_result(f"Input validation error: {name}", is_error=True)
            args = {**payload, "project_id": args.get("project_id", payload.get("project_id"))}
        project = args.get("project_id")
        record = args.get(self.record_field)
        event = args.get(self.event_field) if self.event_field else None
        version = args.get("version")
        if (not isinstance(project, str) or not isinstance(record, str)
                or (self.event_field and not isinstance(event, str)) or type(version) is not int):
            return self.tool_result(f"Input validation error: {name}", is_error=True)

        key = (project, record)
        previous = self.events.get(event) if self.event_field else self.records.get(key)
        if previous == args:
            return self.tool_result(self._receipt(previous))
        current_version = self.records.get(key, {}).get("version", 0)
        if (self.event_field and previous is not None) or version != current_version + 1:
            return self.tool_result(f"Error executing tool {name}: {self.conflict}", is_error=True)

        self.records[key] = args
        if self.event_field:
            self.events[event] = args
        return self.tool_result(self._receipt(args))

    def _receipt(self, args):
        return _render_response(self.responses["receipt"], {"record": args})

    def read(self, name, args):
        project = args.get("project_id")
        field = self.event_field or self.record_field
        identity = args.get(field)
        if not isinstance(project, str) or not isinstance(identity, str):
            return self.tool_result(f"Input validation error: {name}", is_error=True)
        if self.event_field:
            record = self.events.get(identity)
        else:
            record = self.records.get((project, identity))
        if record and record["project_id"] == project:
            values = {"record": record, "query": args, "receipt": self._receipt(record)}
            return self.tool_result(_render_response(self.responses["present"], values))
        if "absent" in self.responses:
            return self.tool_result(_render_response(self.responses["absent"], {"query": args}))
        return self.tool_result(f"Error executing tool {name}: {self.not_found}", is_error=True)


class _FixtureServer(ThreadingHTTPServer):
    # server_close() espera a los handlers, incluidas las confirmaciones diferidas.
    daemon_threads = False

    def handle_error(self, request, client_address):
        # Un cliente que aborta por plazo cierra el socket antes de leer la respuesta: es lo esperado.
        if isinstance(sys.exc_info()[1], (ConnectionResetError, ConnectionAbortedError, BrokenPipeError)):
            return
        super().handle_error(request, client_address)

    def __init__(self, bearer, tools, script, sleep, profile, blocked_agent=None):
        self.blocked_agent = blocked_agent
        self.bearer = f"Bearer {bearer}"
        self.tools = list(tools)
        self.script = {name: deque(actions) for name, actions in (script or {}).items()}
        self.sleep = sleep
        self._changed = Condition()
        self._requests = []
        self._pending = 0
        self.writes = {}
        self.reads = {}
        marker = profile.get("truncationMarker", _TRUNCATION)
        if len(marker.encode("utf-8")) > _LIMIT:
            raise ValueError("La marca de recorte supera el presupuesto de bytes")
        self.format_tool_result = partial(_tool_result, truncation_marker=marker)
        for schema in profile["stores"]:
            store = _VersionedStore(schema, profile, self.format_tool_result)
            self.writes[schema["write"]] = store.write
            self.reads[schema["read"]] = store.read
        for name, actions in self.script.items():
            for action in actions:
                if action.get("commit_after_response") and (
                    name not in self.writes or not {"status", "error", "result"}.intersection(action)
                ):
                    raise ValueError(f"{name}: commit_after_response requiere una escritura y una respuesta")
        super().__init__((_LOOPBACK, 0), _Handler)
        self.host, self.port = self.server_address
        self.thread = Thread(target=self.serve_forever, kwargs={"poll_interval": 0.02})

    @property
    def requests(self):
        with self._changed:
            return list(self._requests)

    def record(self, request):
        with self._changed:
            self._requests.append(request)

    def next_action(self, name):
        with self._changed:
            actions = self.script.get(name)
            action = actions.popleft() if actions else {}
            if action.get("commit_after_response"):
                self._pending += 1
            return action

    def tool_result(self, name, args):
        with self._changed:
            handler = self.writes.get(name) or self.reads.get(name)
            if handler:
                return handler(name, args)
            return self.format_tool_result(f"Error executing tool {name}: Unknown tool: {name}", is_error=True)

    def confirm_after_response(self, name, args, delay):
        try:
            if delay:
                self.sleep(delay)
            with self._changed:
                self.writes[name](name, args)
        finally:
            with self._changed:
                self._pending -= 1
                self._changed.notify_all()

    def wait_for_pending(self, timeout=None):
        """Espera las escrituras diferidas o falla al agotar el plazo."""
        with self._changed:
            if not self._changed.wait_for(lambda: self._pending == 0, timeout):
                raise TimeoutError("Quedan escrituras pendientes en el servidor MCP falso")


class _Handler(BaseHTTPRequestHandler):
    timeout = 5

    def log_message(self, format, *args):
        pass

    def _respond(self, status, body=b"", headers=None, *, content_type=None, close=False):
        headers = headers or {}
        self.send_response(status)
        if content_type and not any(name.lower() == "content-type" for name in headers):
            self.send_header("Content-Type", content_type)
        for name, value in headers.items():
            self.send_header(name, str(value))
        if close:
            self.send_header("Connection", "close")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
        self.wfile.flush()

    def _rpc_response(self, message, *, result=None, error=None, headers=None):
        payload = {"jsonrpc": "2.0", "id": message.get("id")}
        if error is None:
            payload["result"] = result
        else:
            payload["error"] = {"code": error[0], "message": error[1]}
        self._respond(200, _json_bytes(payload), headers, content_type="application/json")

    def _check_transport(self):
        path = self.path.partition("?")[0]
        if path == "/mcp":
            return 307
        if path != "/mcp/":
            return 404
        if self.headers.get("Authorization") != self.server.bearer:
            return 401
        # La guarda del SDK comprueba el prefijo del tipo antes de Host y Origin.
        if not self.headers.get("Content-Type", "").lower().startswith("application/json"):
            return 400
        host = self.headers.get("Host", "").lower()
        allowed = (_LOOPBACK, "localhost", f"{_LOOPBACK}:{self.server.port}", f"localhost:{self.server.port}")
        if host not in allowed:
            return 421
        if "Origin" in self.headers:
            return 403
        if self.headers.get_content_type() != "application/json":
            return 415
        accepted = {value.partition(";")[0].strip().lower() for value in self.headers.get("Accept", "").split(",")}
        if not _MCP_MEDIA_TYPES.issubset(accepted):
            return 406
        return None

    def _content_length(self):
        try:
            return int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return -1

    def _read_body(self, length, *, discard=False):
        body = bytearray()
        remaining = min(length, _DRAIN_LIMIT) if discard else length
        if remaining <= 0:
            return b""

        deadline = monotonic() + (_DRAIN_TIMEOUT if discard else self.timeout)
        previous_timeout = self.connection.gettimeout()
        try:
            while remaining:
                time_left = deadline - monotonic()
                if time_left <= 0:
                    break
                self.connection.settimeout(time_left)
                # read1 hace como máximo una lectura del socket por vuelta.
                chunk = self.rfile.read1(min(remaining, 64 * 1024))
                if not chunk:
                    break
                remaining -= len(chunk)
                if not discard:
                    body.extend(chunk)
        except TimeoutError:
            pass
        finally:
            self.connection.settimeout(previous_timeout)
        return bytes(body)

    def send_error(self, code, message=None, explain=None):
        # Los errores del parser y los métodos no admitidos pasan por aquí.
        if getattr(self, "headers", None) is not None:
            self._read_body(self._content_length(), discard=True)
        super().send_error(code, message, explain)

    def do_POST(self):
        length = self._content_length()
        if length > _LIMIT:
            self._read_body(length, discard=True)
            self.server.record(RecordedRequest(self.path, self.headers, None))
            self._respond(413, b"<html><body>Payload Too Large</body></html>",
                          content_type="text/html", close=True)
            return
        body = self._read_body(length) if length >= 0 else None
        self.server.record(RecordedRequest(self.path, self.headers, body))
        if length < 0 or len(body) != length:
            self._respond(400, close=True)
            return

        blocked = self.server.blocked_agent
        if blocked and self.headers.get("User-Agent", "").startswith(blocked):
            # Un proxy delante del servicio rechaza al agente por defecto de la biblioteca estándar.
            self._respond(403, b"error code: 1010", {"Server": "cloudflare"},
                          content_type="text/plain; charset=UTF-8", close=True)
            return
        status = self._check_transport()
        if status == 401:
            body = _json_bytes({
                "error": {"code": "unauthorized", "message": "Authentication required"},
                "request_id": "",
            })
            self._respond(401, body, content_type="application/json", close=True)
        elif status == 307:
            self._respond(307, headers={"Location": "/mcp/"}, close=True)
        elif status:
            self._respond(status, close=True)
        else:
            self._dispatch(body)

    def _dispatch(self, body):
        try:
            message = json.loads(body)
        except ValueError:
            self._rpc_response({}, error=(-32700, "Parse error"))
            return
        if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
            self._rpc_response({}, error=(-32600, "Invalid Request"))
            return

        method = message.get("method")
        params = message.get("params", {})
        if not isinstance(params, dict):
            self._rpc_response(message, error=(-32602, "Invalid params"))
        elif method == "initialize":
            self._rpc_response(message, result={
                "protocolVersion": params.get("protocolVersion", "2025-03-26"),
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "mcp-fixture", "version": "1.0"},
            })
        elif method == "notifications/initialized":
            self._respond(202)
        elif method == "tools/list":
            self._rpc_response(message, result={"tools": self.server.tools})
        elif method == "tools/call":
            self._call(message, params.get("name"), params.get("arguments", {}))
        else:
            self._rpc_response(message, error=(-32601, "Method not found"))

    def _call(self, message, name, args):
        if not isinstance(name, str) or not isinstance(args, dict):
            self._rpc_response(message, error=(-32602, "Invalid params"))
            return
        action = self.server.next_action(name)
        delay = action.get("delay", 0)
        if action.get("commit_after_response"):
            try:
                self._tool_response(message, name, args, action)
            finally:
                self.server.confirm_after_response(name, args, delay)
        else:
            if delay:
                self.server.sleep(delay)
            self._tool_response(message, name, args, action)

    def _tool_response(self, message, name, args, action):
        headers = action.get("headers")
        if "status" in action:
            body = action.get("body", b"")
            if isinstance(body, str):
                body = body.encode("utf-8")
            self._respond(action["status"], body, headers)
            return
        if "error" in action:
            result = self.server.format_tool_result(action["error"], is_error=True)
        elif "result" in action:
            result = self.server.format_tool_result(action["result"])
        else:
            result = self.server.tool_result(name, args)
        self._rpc_response(message, result=result, headers=headers)


@contextmanager
def mcp_fake_server(*, bearer, tools=(), script=None, sleep=default_sleep, profile=None, bloquea_user_agent=None):
    """Sirve en loopback hasta salir del contexto.

    Cada herramienta consume su propia secuencia de acciones. Una acción puede
    fijar un resultado, un error literal o un estado HTTP con cuerpo opcional.
    También admite cabeceras, retraso y confirmación de escritura tras responder.
    Con `bloquea_user_agent` responde 403 de proxy (código 1010) a ese prefijo de User-Agent.
    El perfil del adaptador asigna los nombres de herramientas al almacén de prueba.
    Sin perfil explícito se usa el único disponible o el marcado como default.
    Si no hay ninguno con prioridad, el servidor arranca sin almacenes.
    """
    if profile is None:
        assets = Path(__file__).resolve().parents[2] / "backends"
        profiles = [json.loads(path.read_text(encoding="utf-8")) for path in assets.glob("*/mcp-fixture.json")]
        defaults = [candidate for candidate in profiles if candidate.get("default")]
        if len(defaults) > 1:
            raise ValueError("Hay más de un perfil MCP predeterminado")
        candidates = defaults or profiles
        profile = candidates[0] if len(candidates) == 1 else {"stores": []}
    with _FixtureServer(bearer, tools, script, sleep, profile, bloquea_user_agent) as server:
        server.thread.start()
        try:
            yield server
        finally:
            server.shutdown()
            server.thread.join()
