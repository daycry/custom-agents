"""Generic MCP client for HTTP endpoints that return JSON-RPC as JSON."""

import http.client
import io
import ipaddress
import json
import re
import socket
import ssl
import urllib.request
from base64 import b64encode, urlsafe_b64encode
from concurrent.futures import Future
from datetime import datetime, timezone
from functools import cache
from email.utils import parsedate_to_datetime
from itertools import count
from math import ceil
from pathlib import Path
from threading import BoundedSemaphore, Lock, Thread
from time import monotonic
from urllib.error import URLError
from urllib.parse import quote, quote_plus, urlsplit


_REQUEST_LIMIT = 262_144
_RESPONSE_LIMIT = 2 * 1024 * 1024
_TOOL_ERROR_MATCH_LIMIT = 8 * 1024
_LOCAL_NETWORKS = tuple(map(ipaddress.ip_network, (
    "127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "::1/128", "fc00::/7",
)))
_IPV6_METADATA = ipaddress.ip_address("fd00:ec2::254")
_AUTHORITY = re.compile(r"(?:[a-zA-Z0-9.-]+|\[[a-fA-F0-9:.]+\])(?::[0-9]{1,5})?")
_DNS_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
_LEGACY_IP_LABEL = re.compile(r"(?:[0-9]+|0x[0-9a-f]*)")
_HTTP_TOKEN = re.compile(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+")
_REDIRECT_CODES = {300, 301, 302, 303, 305, 307, 308}
_PROTOCOL_VERSION = "2025-03-26"
_DNS_SLOTS = BoundedSemaphore(4)
_MAX_RETRY_AFTER = 86_400
_HTTP_ERROR_CLASSES = {
    307: "configuracion",
    400: "permanente",
    401: "credencial_rechazada",
    403: "configuracion",
    404: "configuracion",
    406: "permanente",
    413: "permanente",
    415: "permanente",
    421: "configuracion",
    429: "transitorio",
    502: "transitorio",
    503: "transitorio",
    504: "transitorio",
}
_HTTP_REMEDIES = {
    307: "la base no termina en `/mcp/` o redirige",
    401: "clave caducada, revocada o rotada: crea o rota la clave y actualiza el fichero",
    404: "`base_url` incorrecta",
}


# Only the bundle's own manifests count, recognised by their `name`: a project can have its own package.json.
_OWN_MANIFESTS = (("package.json", "@daycry/custom-agents"), (".claude-plugin/plugin.json", "custom-agents"),
                  (".codex-plugin/plugin.json", "custom-agents"))


def _plugin_version(root):
    """Version of the bundle, read from its own manifest; `desconocida` without one."""
    for relative, name in _OWN_MANIFESTS:
        try:
            manifest = json.loads((Path(root) / relative).read_text(encoding="utf-8"))
        except (OSError, ValueError, RecursionError):
            continue
        if not isinstance(manifest, dict) or manifest.get("name") != name:
            continue
        version = manifest.get("version")
        if isinstance(version, str) and re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z.+-]{0,63}", version):
            return version
    return "desconocida"


@cache
def _user_agent():
    """`custom-agents/<version>`, resolved once per process on the first request, never at import."""
    return f"custom-agents/{_plugin_version(Path(__file__).resolve().parents[2])}"


_ERROR_CODE = re.compile(r"[a-z_]{1,40}")
_FRAGMENT = 6
_CLOUDFLARE_TEXT = re.compile(rb"error code:\s*(1[0-9]{3})\b", re.IGNORECASE)


def _url_parts(url):
    if not isinstance(url, str) or re.search(r"[^!-~]|[\\#]", url):
        raise ValueError
    parts = urlsplit(url)
    if parts.scheme not in {"http", "https"} or not _AUTHORITY.fullmatch(parts.netloc):
        raise ValueError
    if parts.port == 0:
        raise ValueError
    return parts


def _address_allowed(address, *, remote):
    if address.is_link_local or address == _IPV6_METADATA:
        return False
    if isinstance(address, ipaddress.IPv6Address) and (
        address.ipv4_mapped is not None or address.sixtofour is not None or address.teredo is not None
    ):
        return False
    return any(address in network for network in _LOCAL_NETWORKS) or (
        remote and address.is_global and not address.is_multicast and not address.is_reserved
    )


def _resolve_name(host, port, deadline):
    # getaddrinfo has no timeout. Reserve a bounded number of workers because a
    # timed-out caller cannot interrupt an in-flight system lookup.
    if not _DNS_SLOTS.acquire(timeout=deadline.remaining()):
        raise TimeoutError
    result = Future()

    def lookup():
        try:
            result.set_result(socket.getaddrinfo(host, port, type=socket.SOCK_STREAM))
        except Exception as error:
            result.set_exception(error)
        finally:
            _DNS_SLOTS.release()

    try:
        Thread(target=lookup, daemon=True).start()
    except RuntimeError:
        _DNS_SLOTS.release()
        raise OSError from None
    return result.result(timeout=deadline.remaining())


def _resolve(parts, allow_remote, deadline):
    host = parts.hostname
    port = parts.port or (443 if parts.scheme == "https" else 80)
    remote = allow_remote is True and parts.scheme == "https"
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        labels = host.split(".")
        # Reject alternate numeric IP spellings before passing names to the resolver.
        if (len(host) > 253 or not all(_DNS_LABEL.fullmatch(label) for label in labels)
                or _LEGACY_IP_LABEL.fullmatch(labels[-1])):
            raise
    else:
        if not _address_allowed(address, remote=remote):
            raise ValueError
        if address.version == 4:
            return [(socket.AF_INET, socket.SOCK_STREAM, 0, "", (str(address), port))]
        return [(socket.AF_INET6, socket.SOCK_STREAM, 0, "", (str(address), port, 0, 0))]

    addresses = _resolve_name(host, port, deadline)
    if not addresses:
        raise ValueError
    for _, _, _, _, sockaddr in addresses:
        address = ipaddress.ip_address(sockaddr[0])
        if not _address_allowed(address, remote=remote) or (host == "localhost" and not address.is_loopback):
            raise ValueError
    # Connect to these checked socket addresses directly. Keep the URL hostname for Host and TLS.
    return addresses


class _Deadline:
    def __init__(self, clock, write, deadline_at):
        self.clock = clock
        self.write = write
        self.end = clock() + (40 if write else 5)
        if deadline_at is not None:
            self.end = min(self.end, deadline_at)
        self.send_started = False

    @property
    def interruption_status(self):
        return "incierto" if self.write and self.send_started else "transitorio"

    def remaining(self):
        remaining = self.end - self.clock()
        if remaining <= 0:
            raise TimeoutError
        return remaining


class _DeadlineReader(io.RawIOBase):
    """Reapply the remaining budget before each socket read, including response headers."""

    def __init__(self, sock, deadline):
        super().__init__()
        self.sock = sock
        self.stream = sock.makefile("rb", buffering=0)
        self.deadline = deadline

    def makefile(self, mode):
        return io.BufferedReader(self)

    def readable(self):
        return True

    def readinto(self, buffer):
        self.sock.settimeout(self.deadline.remaining())
        return self.stream.readinto(buffer)

    def close(self):
        self.stream.close()
        super().close()


class _BoundedHTTPHandler(urllib.request.AbstractHTTPHandler):
    http_request = https_request = urllib.request.AbstractHTTPHandler.do_request_

    def __init__(self, addresses, deadline):
        super().__init__()
        self.addresses = addresses
        self.deadline = deadline

    def _connect(self, *_):
        last_error = None
        for family, kind, protocol, _, address in self.addresses:
            remaining = self.deadline.remaining()
            sock = socket.socket(family, kind, protocol)
            try:
                sock.settimeout(remaining)
                sock.connect(address)
                sock.settimeout(self.deadline.remaining())
                return sock
            except OSError as error:
                sock.close()
                last_error = error
        self.deadline.remaining()
        raise last_error

    def _open(self, connection_type, request):
        deadline = self.deadline

        class Connection(connection_type):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self._create_connection = connect

            def send(self, data):
                if self.sock is None:
                    self.connect()
                self.sock.settimeout(deadline.remaining())
                # sendall can fail after transmitting part of the request.
                deadline.send_started = True
                super().send(data)

            def response_class(self, sock, *args, **kwargs):
                return http.client.HTTPResponse(_DeadlineReader(sock, deadline), *args, **kwargs)

        connect = self._connect
        return self.do_open(Connection, request)

    def http_open(self, request):
        return self._open(http.client.HTTPConnection, request)

    def https_open(self, request):
        return self._open(http.client.HTTPSConnection, request)


def _failure(error, status="fallo", http_status=None):
    result = {"error": error, "status": status}
    if http_status is not None:
        result["http_status"] = http_status
    return result


def _request_headers(headers):
    safe = {}
    for name, value in (headers or {}).items():
        if (not _HTTP_TOKEN.fullmatch(name) or not re.fullmatch(r"[\t\x20-\x7e\x80-\xff]*", value)
                or name.lower() in {"host", "content-length", "transfer-encoding", "proxy-authorization"}):
            raise ValueError
        safe[name] = value
    return safe


def http_request(url, *, method, body=None, headers=None, allow_remote=False, write=False,
                 clock=None, deadline_at=None):
    """Send one HTTP request and return its integer status, headers and raw body bytes.

    Pass serialized bytes (at most 262,144), an optional header mapping and a
    monotonic clock in seconds. Use write=True for a 40 s budget instead of 5 s.
    An absolute deadline_at on the same clock can shorten that budget.
    Only loopback and private addresses are allowed by default. Remote addresses
    require allow_remote=True and HTTPS. Redirects and environment proxies are
    disabled. A rejected request or unreadable response returns an error code
    without a body, retaining the HTTP status and headers if received. The
    response byte limit is 2 MiB. Transport interruptions are transient until
    a write starts, at which point they signal uncertain delivery.
    """
    deadline = _Deadline(monotonic if clock is None else clock, write, deadline_at)
    if body is not None and not isinstance(body, bytes):
        return _failure("invalid_request", "permanente")
    if body is not None and len(body) > _REQUEST_LIMIT:
        return _failure("request_too_large", "permanente")
    try:
        if not _HTTP_TOKEN.fullmatch(method):
            raise ValueError
        headers = _request_headers(headers)
    except (AttributeError, TypeError, ValueError):
        return _failure("invalid_request", "permanente")

    try:
        deadline.remaining()
        addresses = _resolve(_url_parts(url), allow_remote, deadline)
    except TimeoutError:
        return _failure("timeout", "transitorio")
    except socket.gaierror as error:
        if error.errno == socket.EAI_AGAIN:
            return _failure("transport_error", "transitorio")
        return _failure("destination_rejected")
    except ValueError:
        return _failure("destination_rejected")
    except OSError:
        return _failure("transport_error", "transitorio")

    # Install only the HTTP(S) transport. No proxy or redirect handlers are registered.
    opener = urllib.request.OpenerDirector()
    opener.add_handler(_BoundedHTTPHandler(addresses, deadline))
    if not any(name.lower() == "user-agent" for name in headers):
        headers = {**headers, "User-Agent": _user_agent()}
    request = urllib.request.Request(url, data=body, headers=headers, method=method)
    received = {}
    try:
        with opener.open(request, timeout=deadline.remaining()) as response:
            received = {"http_status": response.status, "headers": response.headers}
            deadline.remaining()
            if response.status in _REDIRECT_CODES:
                return {**_failure("redirect"), **received}
            if response.length is not None and response.length > _RESPONSE_LIMIT:
                return {**_failure("response_too_large"), **received}
            data = response.read(_RESPONSE_LIMIT + 1)
            deadline.remaining()
            if len(data) > _RESPONSE_LIMIT:
                return {**_failure("response_too_large"), **received}
            if response.length:
                return {**_failure("invalid_response", deadline.interruption_status), **received}
            return {"status": response.status, "headers": response.headers, "body": data}
    except (OSError, http.client.HTTPException, ValueError) as error:
        cause = error.reason if isinstance(error, URLError) else error
        if isinstance(cause, (ValueError, ssl.SSLCertVerificationError)):
            return {**_failure("transport_error"), **received}
        code = "timeout" if isinstance(cause, TimeoutError) else "transport_error"
        return {**_failure(code, deadline.interruption_status), **received}


def _bearer_pattern(bearer):
    variants = {bearer, json.dumps(bearer)[1:-1], json.dumps(bearer, ensure_ascii=False)[1:-1]}
    for encode in (b64encode, urlsafe_b64encode):
        encoded = encode(bearer.encode("utf-8")).decode("ascii")
        variants.update((encoded, encoded.rstrip("=")))
    patterns = {re.escape(value) for value in variants}
    for encode in (quote, quote_plus):
        encoded = encode(bearer, safe="")
        # Percent escapes are case-insensitive, but the rest of the token is not.
        patterns.add(re.sub(r"%[0-9A-F]{2}", lambda match: f"(?i:{match[0]})", re.escape(encoded)))
    return re.compile("|".join(sorted(patterns, key=lambda pattern: (-len(pattern), pattern))))


def _without_bearer(value, pattern):
    if isinstance(value, dict):
        return {pattern.sub("[redacted]", key): _without_bearer(item, pattern) for key, item in value.items()}
    if isinstance(value, list):
        return [_without_bearer(item, pattern) for item in value]
    return pattern.sub("[redacted]", value) if isinstance(value, str) else value


def _retry_seconds(value):
    if value is None or not re.fullmatch(r"[0-9]+", value):
        return None
    digits = value.lstrip("0")
    if len(digits) > len(str(_MAX_RETRY_AFTER)):
        return _MAX_RETRY_AFTER
    return max(1, min(int(digits or "0"), _MAX_RETRY_AFTER))


def _http_retry_after(headers):
    value = headers.get("Retry-After", "").strip()
    seconds = _retry_seconds(value)
    if seconds is not None:
        return seconds
    try:
        retry_at = parsedate_to_datetime(value)
        if retry_at.tzinfo is None:
            retry_at = retry_at.replace(tzinfo=timezone.utc)
    except (ValueError, OverflowError):
        return 1
    seconds = ceil((retry_at - datetime.now(timezone.utc)).total_seconds())
    return max(1, min(seconds, _MAX_RETRY_AFTER))


def _shares_fragment(code, secret):
    """Whether `code` repeats a run of the credential, in any case."""
    if not secret:
        return False
    lowered, text = secret.lower(), code.lower()
    return any(lowered[i:i + _FRAGMENT] in text for i in range(max(len(lowered) - _FRAGMENT + 1, 0)))


def _error_details(body, mask, secret=None):
    """Return the service error code, the proxy error code and whether the body is a service error envelope.

    Only a short `[a-z_]` token is ever kept: the server text and anything
    that carries a piece of the credential are dropped.
    """
    if not isinstance(body, (bytes, bytearray)) or not body or len(body) > _TOOL_ERROR_MATCH_LIMIT:
        return None, None, False
    code = proxy = None
    envelope = False
    try:
        payload = json.loads(body)
    except (ValueError, RecursionError):
        payload = None
        found = _CLOUDFLARE_TEXT.search(bytes(body))
        proxy = int(found[1]) if found else None
    if isinstance(payload, dict):
        error = payload.get("error")
        envelope = isinstance(error, dict)
        if envelope and isinstance(error.get("code"), str):
            code = error["code"]
        number = payload.get("error_code")
        if type(number) is int and 1000 <= number < 2000:
            proxy = number
    if code is not None and not (_ERROR_CODE.fullmatch(code) and (mask is None or mask.search(code) is None)
                                 and not _shares_fragment(code, secret)):
        code = None
    return code, proxy, envelope


def _http_failure(status, headers, *, write, body=b"", mask=None, secret=None):
    error = "redirect" if status in _REDIRECT_CODES else "http_error"
    classification = _HTTP_ERROR_CLASSES.get(status, "configuracion" if error == "redirect" else "fallo")
    if status == 422 and write:
        # The server rejected an event before storing it: resending the same bytes cannot succeed.
        classification = "permanente"
    elif 500 <= status <= 599:
        classification = "incierto" if write else "transitorio"
    outcome = _failure(error, classification, http_status=status)
    if status in _HTTP_REMEDIES:
        outcome["remedy"] = _HTTP_REMEDIES[status]
    if status == 429:
        outcome["retry_after"] = _http_retry_after(headers)
    code, proxy, envelope = _error_details(body, mask, secret)
    if code is not None:
        outcome["error_code"] = code
    if status == 422 and write:
        outcome["cause"] = "rechazo_permanente"
    if status == 403:
        # A proxy error page has no service envelope: a `Server: cloudflare` header alone proves nothing,
        # because the proxy puts it on every response, including the service's own 403.
        if proxy is not None and not envelope:
            outcome["cause"] = "bloqueado_por_proxy"
            outcome["proxy_code"] = proxy
            outcome["remedy"] = (f"un proxy o CDN bloquea la petici\u00f3n (Cloudflare {proxy}): revisa sus reglas de "
                                 "acceso y el agente de usuario permitido; la credencial no es la causa")
        elif code == "forbidden":
            outcome["cause"] = "sin_permiso"
    return outcome


class McpClient:
    """Use ordered error rules with a regex `pattern`, a `status` and an
    optional named `retry_after` capture of seconds. A match covers the entire
    tool error message. A retry delay defers subsequent calls on this client.
    """

    def __init__(self, base_url, *, bearer, allow_remote=False, clock=None, error_rules=(), deadline_at=None,
                 exact_endpoint=False):
        try:
            parts = _url_parts(base_url)
            if "?" in base_url:
                raise ValueError
            path = parts.path if exact_endpoint else parts.path.rstrip("/") + "/mcp/"
            self._url = parts._replace(path=path).geturl()
        except ValueError:
            self._url = None
        self._bearer = bearer
        self._bearer_mask = _bearer_pattern(bearer) if bearer else None
        self._allow_remote = allow_remote
        self._clock = monotonic if clock is None else clock
        self._deadline_at = deadline_at
        self.error_rules = error_rules
        self._retry_at = float("-inf")
        self._retry_lock = Lock()
        self._ids = count(1)
        self._version = None

    @property
    def valid_base_url(self):
        """Whether the URL has a valid base form, without resolving or connecting to the host."""
        return self._url is not None

    def initialize(self):
        self._version = None
        outcome = self._rpc("initialize", {
            "protocolVersion": _PROTOCOL_VERSION,
            "capabilities": {},
            "clientInfo": {"name": "custom-agents", "version": "1.0"},
        })
        if "error" in outcome:
            return outcome
        version = outcome["result"].get("protocolVersion")
        if isinstance(version, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", version):
            self._version = version
        notification = self._rpc("notifications/initialized", notification=True)
        result = notification if "error" in notification else outcome
        warnings = outcome.get("warnings") or notification.get("warnings")
        if warnings:
            result["warnings"] = warnings
        return result

    def list_tools(self):
        return self._rpc("tools/list")

    def call_tool(self, name, arguments, *, write=False):
        return self._rpc("tools/call", {"name": name, "arguments": arguments}, write=write)

    def _rpc(self, method, params=None, *, write=False, notification=False):
        with self._retry_lock:
            remaining = self._retry_at - self._clock()
        if remaining > 0:
            return {"untrusted": True, **_failure("retry_pending", "transitorio"), "retry_after": ceil(remaining)}
        if not self._url:
            return {"untrusted": True, **_failure("destination_rejected")}
        message = {"jsonrpc": "2.0", "method": method}
        if not notification:
            message["id"] = next(self._ids)
        if params is not None:
            message["params"] = params
        try:
            body = json.dumps(message, ensure_ascii=False, allow_nan=False).encode("utf-8")
        except (TypeError, ValueError, RecursionError):
            return {"untrusted": True, **_failure("invalid_request", "permanente")}

        headers = {
            "User-Agent": _user_agent(),
            "Authorization": f"Bearer {self._bearer}",
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if self._version is not None:
            headers["MCP-Protocol-Version"] = self._version
        response = http_request(
            self._url, method="POST", body=body, headers=headers,
            allow_remote=self._allow_remote, write=write, clock=self._clock, deadline_at=self._deadline_at,
        )
        response_headers = response.get("headers", {})
        outcome = self._rpc_outcome(response, response_headers, message, write=write, notification=notification)
        if response_headers.get("Deprecation", "").strip().lower() == "true":
            outcome["warnings"] = ["Deprecation: true"]
        if "retry_after" in outcome:
            with self._retry_lock:
                self._retry_at = max(self._retry_at, self._clock() + outcome["retry_after"])
        return {"untrusted": True, **outcome}

    def _rpc_outcome(self, response, headers, message, *, write, notification):
        status = response.get("http_status", response["status"])
        if isinstance(status, int) and not 200 <= status < 300:
            return _http_failure(status, headers, write=write, body=response.get("body"), mask=self._bearer_mask,
                                  secret=self._bearer)
        if "error" in response:
            return _failure(response["error"], response["status"], response.get("http_status"))
        if notification and not response["body"]:
            return {"http_status": status}
        try:
            payload = json.loads(response["body"])
            if (not isinstance(payload, dict) or payload.get("jsonrpc") != "2.0"
                    or type(payload.get("id")) is not int or payload["id"] != message.get("id")):
                raise ValueError
            if "error" in payload:
                return _failure("rpc_error", http_status=status)
            result = payload.get("result")
            if not isinstance(result, dict):
                raise ValueError
            is_error = result.get("isError", False)
            if not isinstance(is_error, bool):
                raise ValueError
            if is_error:
                return self._tool_failure(result, status)
            if self._bearer_mask is not None:
                result = _without_bearer(result, self._bearer_mask)
        except (ValueError, RecursionError):
            return _failure("invalid_response", http_status=status)
        return {"result": result, "http_status": status}

    def _tool_failure(self, result, status):
        outcome = _failure("tool_error", http_status=status)
        content = result.get("content")
        if not isinstance(content, list) or len(content) != 1:
            return outcome
        block = content[0]
        if not isinstance(block, dict) or block.get("type") != "text" or not isinstance(block.get("text"), str):
            return outcome
        text = block["text"]
        outcome["message"] = _without_bearer(text, self._bearer_mask) if self._bearer_mask is not None else text
        # Skip oversized messages so a prefix can never match as a complete error.
        if len(text) > _TOOL_ERROR_MATCH_LIMIT:
            return outcome
        for rule in self.error_rules:
            match = re.fullmatch(rule["pattern"], text)
            if match:
                outcome["status"] = rule["status"]
                seconds = _retry_seconds(match.groupdict().get("retry_after"))
                if seconds is not None:
                    outcome["retry_after"] = seconds
                break
        return outcome
