"""Garantías transversales de seguridad: sin secretos, hooks sin red y host fijo.

Los flujos nuevos (OAuth) se enchufan añadiendo un caso a `FLUJOS`.
"""

import ast
import importlib.util
import json
import os
import re
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
SCRIPTS = RAIZ / "skills/knowledge-services/scripts"
sys.path.insert(0, str(SCRIPTS))

from fixtures.mcp_fake_server import mcp_fake_server  # noqa: E402
from fixtures.secretos_canario import CANARIOS, rastros  # noqa: E402

CLAVE = CANARIOS["clave"]
PROYECTO = "proyecto-ficticio-seguridad"
HERRAMIENTAS = ("search", "context", "capture_policy", "document_manifest", "remember", "event_status",
                "publish_document", "document_status", "revoke_document", "details")


def cargar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


@pytest.fixture(scope="module")
def cliente():
    return cargar(RAIZ / "agent-kits/shared/mcp-client.py", "mcp_client_seguridad")


@pytest.fixture(scope="module")
def arnes():
    return cargar(RAIZ / "tests/integration/kairos-it.py", "kairos_it_seguridad")


# --- hooks sin red ni OAuth -----------------------------------------------------------

_MODULOS_RED = {"urllib", "http", "socket", "ssl", "requests", "httpx", "aiohttp", "ftplib", "smtplib",
                "xmlrpc", "asyncio"}
_REFERENCIAS_PROHIBIDAS = re.compile(
    r"oauth|mcp-client|mcp_client|knowledge-sync|episodic-sync|capabilities\.py|"
    r"net\.connect|fetch\(|XMLHttpRequest|WebSocket|\bnode:(?:net|http|https|tls|dgram)\b|"
    r"require\(['\"](?:net|http|https|tls|dgram)['\"]\)|from ['\"](?:net|http|https|tls|dgram)['\"]",
    re.IGNORECASE)
_ORDEN_DE_RED = re.compile(r"(?:^|[|;&`(]\s*|\bexec\s+|^\s+)(?:curl|wget|nc|ncat|telnet|ssh|scp)\s", re.MULTILINE)


def sin_comentarios(texto):
    return re.sub(r"^\s*(#|//).*$", "", texto, flags=re.MULTILINE)


def importa_red(codigo_python):
    for nodo in ast.walk(ast.parse(codigo_python)):
        nombres = ([a.name for a in nodo.names] if isinstance(nodo, ast.Import)
                   else [nodo.module or ""] if isinstance(nodo, ast.ImportFrom) else [])
        for nombre in nombres:
            if nombre.split(".")[0] in _MODULOS_RED:
                return nombre
    return None


def ficheros_de_hooks():
    return sorted(p for p in (RAIZ / "hooks").rglob("*")
                  if p.is_file() and p.suffix in {".py", ".sh", ".js", ".mjs"})


def test_hay_hooks_que_analizar():
    assert len(ficheros_de_hooks()) >= 8


@pytest.mark.parametrize("ruta", ficheros_de_hooks(), ids=lambda p: p.name)
def test_ningun_hook_importa_red_ni_el_modulo_oauth(ruta):
    texto = ruta.read_text(encoding="utf-8", errors="replace")
    if ruta.suffix == ".py":
        assert importa_red(texto) is None, f"{ruta.name} importa un módulo de red"
    codigo = sin_comentarios(texto)
    coincidencia = _REFERENCIAS_PROHIBIDAS.search(codigo)
    assert not coincidencia, f"{ruta.name} cita {coincidencia.group(0)!r}"
    assert not _ORDEN_DE_RED.search(codigo), f"{ruta.name} invoca un binario de red"


@pytest.mark.parametrize("codigo,detecta", [
    ("import urllib.request\n", True),
    ("from http import client\n", True),
    ("import json\n", False),
])
def test_el_analisis_de_hooks_detecta_los_imports_de_red(codigo, detecta):
    assert (importa_red(codigo) is not None) is detecta


@pytest.mark.parametrize("texto", ["from oauth_client import login", "node:net", "x | ssh host "])
def test_el_analisis_de_hooks_detecta_oauth_y_conexiones_en_otros_lenguajes(texto):
    assert _REFERENCIAS_PROHIBIDAS.search(texto) or _ORDEN_DE_RED.search(texto)


def test_hooks_json_no_declara_ordenes_de_red_ni_del_modulo_oauth():
    texto = (RAIZ / "hooks/hooks.json").read_text(encoding="utf-8")
    assert not re.search(r"oauth|mcp-client|knowledge-sync|episodic-sync", texto, re.IGNORECASE)
    for orden in re.findall(r'"command":\s*"([^"]*)"', texto):
        assert not _ORDEN_DE_RED.search(orden)


# --- el token no sale a otro host -----------------------------------------------------

class Registro(ThreadingHTTPServer):
    def __init__(self, respuesta):
        super().__init__(("127.0.0.1", 0), self.Manejador)
        self.respuesta, self.vistas = respuesta, []

    class Manejador(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def atender(self):
            self.rfile.read(int(self.headers.get("Content-Length") or 0))
            self.server.vistas.append(dict(self.headers))
            estado, cabeceras = self.server.respuesta(self.server)
            self.send_response(estado)
            for nombre, valor in cabeceras.items():
                self.send_header(nombre, valor)
            self.send_header("Content-Length", "0")
            self.end_headers()

        do_POST = do_GET = atender


class Servidores:
    def __enter__(self):
        self.destino = Registro(lambda s: (200, {}))
        self.origen = Registro(lambda s: (307, {"Location": f"http://127.0.0.1:{self.destino.server_port}/mcp/"}))
        self.hilos = [threading.Thread(target=s.serve_forever, daemon=True) for s in (self.destino, self.origen)]
        for hilo in self.hilos:
            hilo.start()
        return self

    def __exit__(self, *args):
        for servidor, hilo in zip((self.destino, self.origen), self.hilos):
            servidor.shutdown()
            hilo.join()
            servidor.server_close()


@pytest.mark.parametrize("metodo", ["POST", "GET"])
def test_el_cliente_rechaza_la_redireccion_a_otro_host_antes_de_enviar_el_token(cliente, metodo):
    with Servidores() as s:
        resultado = cliente.http_request(
            f"http://127.0.0.1:{s.origen.server_port}/mcp/", method=metodo,
            body=b"{}" if metodo == "POST" else None, headers={"Authorization": f"Bearer {CLAVE}"})
        assert resultado["error"] == "redirect"
        assert len(s.origen.vistas) == 1 and s.origen.vistas[0]["Authorization"] == f"Bearer {CLAVE}"
        assert s.destino.vistas == [], "el token llegó al destino de la redirección"
    assert CLAVE not in json.dumps({k: str(v) for k, v in resultado.items()})


def test_el_cliente_mcp_no_publica_el_token_al_fallar_por_redireccion(cliente):
    with Servidores() as s:
        mcp = cliente.McpClient(f"http://127.0.0.1:{s.origen.server_port}/mcp/", bearer=CLAVE)
        resultado = mcp.initialize()
        assert s.destino.vistas == []
    assert CLAVE not in json.dumps(resultado, default=str)


# --- sin secretos tras cada flujo -----------------------------------------------------

def servidor_que_devuelve_el_secreto():
    """Todos los fallos del servidor falso repiten la credencial, como haría un proxy mal configurado."""
    eco = f"Error executing tool: credencial rechazada {CLAVE}"
    script = {nombre: [{"error": eco}] * 16 for nombre in HERRAMIENTAS}
    tools = [{"name": n, "inputSchema": {"type": "object", "properties": {"project_id": {"type": "string"}}}}
             for n in HERRAMIENTAS]
    return mcp_fake_server(bearer=CLAVE, tools=tools, script=script)


def proyecto_con_clave(arnes, tmp_path, url, fase):
    raiz = tmp_path / "proyecto"
    claves = tmp_path / "claves"
    _, slug = arnes.prepare_project(raiz, claves, url, PROYECTO, (CLAVE, CLAVE), "seg", fase)
    return raiz, slug


def lanzar(script, raiz, *opciones):
    entorno = {n: os.environ[n] for n in ("PATH", "SystemRoot", "WINDIR", "ComSpec", "PATHEXT", "TEMP", "TMP")
               if n in os.environ}
    entorno["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run([sys.executable, str(script), "--root", str(raiz), *opciones], env=entorno,
                          stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", timeout=60)


def flujo_cliente_mcp(arnes, cliente, tmp_path, servidor):
    mcp = cliente.McpClient(f"http://127.0.0.1:{servidor.port}/mcp/", bearer=CLAVE)
    salidas = [("initialize", json.dumps(mcp.initialize(), default=str)),
               ("search", json.dumps(mcp.call_tool("search", {"query": "x"}), default=str)),
               ("remember", json.dumps(mcp.call_tool("remember", {"event": {}}, write=True), default=str))]
    return salidas, []


def flujo_sync_check(arnes, cliente, tmp_path, servidor):
    raiz, _ = proyecto_con_clave(arnes, tmp_path, f"http://127.0.0.1:{servidor.port}", "publicacion")
    r = lanzar(SCRIPTS / "knowledge-sync.py", raiz, "--backend", "integracion", "--check")
    return [("sync-stdout", r.stdout), ("sync-stderr", r.stderr)], [raiz]


def flujo_sync_publicacion(arnes, cliente, tmp_path, servidor):
    raiz, slug = proyecto_con_clave(arnes, tmp_path, f"http://127.0.0.1:{servidor.port}", "publicacion")
    arnes.prepare_approved(raiz, f"ADR-002-{slug}")
    r = lanzar(SCRIPTS / "knowledge-sync.py", raiz, "--backend", "integracion")
    return [("sync-stdout", r.stdout), ("sync-stderr", r.stderr)], [raiz]


def flujo_episodic_sync(arnes, cliente, tmp_path, servidor):
    raiz, _ = proyecto_con_clave(arnes, tmp_path, f"http://127.0.0.1:{servidor.port}", "episodica")
    salidas = []
    for modo in (("--dry-run",), ()):
        r = lanzar(SCRIPTS / "episodic-sync.py", raiz, "--backend", "integracion", *modo)
        salidas += [("episodic-stdout", r.stdout), ("episodic-stderr", r.stderr)]
    return salidas, [raiz]


def flujo_doctor(arnes, cliente, tmp_path, servidor):
    raiz, _ = proyecto_con_clave(arnes, tmp_path, f"http://127.0.0.1:{servidor.port}", "episodica")
    r = lanzar(RAIZ / "agent-kits/shared/doctor.py", raiz, "--json")
    return [("doctor-stdout", r.stdout), ("doctor-stderr", r.stderr)], [raiz]


# Un flujo OAuth posterior se enchufa aquí con su propia función `(arnes, cliente, tmp_path, servidor)`.
FLUJOS = {
    "cliente-mcp": flujo_cliente_mcp,
    "knowledge-sync-check": flujo_sync_check,
    "knowledge-sync-publicacion": flujo_sync_publicacion,
    "episodic-sync": flujo_episodic_sync,
    "doctor": flujo_doctor,
}


@pytest.mark.parametrize("flujo", FLUJOS)
def test_la_credencial_no_aparece_en_salidas_ni_en_ficheros_tras_el_flujo(flujo, arnes, cliente, tmp_path):
    with servidor_que_devuelve_el_secreto() as servidor:
        salidas, carpetas = FLUJOS[flujo](arnes, cliente, tmp_path, servidor)
        usadas = [r.headers.get("Authorization") for r in servidor.requests]
    assert salidas, "el flujo no produjo salidas que comprobar"
    if flujo != "doctor":
        assert f"Bearer {CLAVE}" in usadas, "el flujo no llegó a usar la credencial contra el servidor"
    # Los ficheros de claves viven fuera del proyecto: dentro no puede quedar rastro alguno.
    assert rastros(CANARIOS.values(), salidas=salidas, carpetas=carpetas) == []


def test_el_buscador_de_rastros_encuentra_el_valor_y_sus_codificaciones(tmp_path):
    (tmp_path / "log.txt").write_text(json.dumps({"a": CLAVE}), encoding="utf-8")
    assert rastros([CLAVE], salidas=[("x", f"Bearer {CLAVE}")], carpetas=[tmp_path]) == ["salida:x", "fichero:log.txt"]
    assert rastros([CLAVE], salidas=[("x", "limpio")], carpetas=[]) == []
