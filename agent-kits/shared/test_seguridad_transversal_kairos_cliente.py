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
from datetime import datetime, timezone
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
SCRIPTS = RAIZ / "skills/knowledge-services/scripts"
sys.path.insert(0, str(SCRIPTS))

from fixtures.servidor_kairos_cooperante import herramientas_llamadas, servidor_cooperante  # noqa: E402
from fixtures.secretos_canario import CANARIOS, rastros  # noqa: E402

CLAVE = CANARIOS["clave"]
PROYECTO = "proyecto-ficticio-seguridad"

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


def codigo_sin_docstrings(codigo_python):
    arbol = ast.parse(codigo_python)
    for nodo in ast.walk(arbol):
        cuerpo = getattr(nodo, "body", None)
        if isinstance(cuerpo, list) and cuerpo and isinstance(cuerpo[0], ast.Expr) \
                and isinstance(getattr(cuerpo[0], "value", None), ast.Constant) \
                and isinstance(cuerpo[0].value.value, str):
            cuerpo[0].value.value = ""
    return ast.unparse(arbol)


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


def scripts_alcanzables_desde_los_hooks():
    """Cierre transitivo de lo que ejecutan los hooks, con el recorrido que ya usa la suite de egreso."""
    egreso = cargar(RAIZ / "tests/test_hook_network_egress.py", "egreso_hooks_seguridad")
    alcanzables, _ = egreso._recorrido_hooks()
    propios = {p.relative_to(RAIZ).as_posix() for p in ficheros_de_hooks()}
    return sorted(RAIZ / ruta for ruta in alcanzables
                  if ruta not in propios and ruta.endswith((".py", ".sh")) and (RAIZ / ruta).is_file())


def test_los_hooks_ejecutan_scripts_de_otras_carpetas_que_tambien_se_analizan():
    nombres = {p.name for p in scripts_alcanzables_desde_los_hooks()}
    assert {"journal.py", "knowledge-find.py", "progress-report.py"} <= nombres


@pytest.mark.parametrize("ruta", scripts_alcanzables_desde_los_hooks(), ids=lambda p: p.name)
def test_ningun_script_que_ejecutan_los_hooks_abre_red_ni_usa_oauth_ni_el_cliente_mcp(ruta):
    texto = ruta.read_text(encoding="utf-8", errors="replace")
    codigo = sin_comentarios(texto)
    if ruta.suffix == ".py":
        assert importa_red(texto) is None, f"{ruta.name} importa un módulo de red"
        codigo = codigo_sin_docstrings(texto)
    assert not re.search(r"oauth|mcp-client|mcp_client|knowledge-sync|episodic-sync",
                         codigo, re.IGNORECASE), f"{ruta.name} cita el cliente de red"
    assert not _ORDEN_DE_RED.search(codigo), f"{ruta.name} invoca un binario de red"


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

ECO = f"Error executing tool: credencial rechazada {CLAVE}"
ERROR_DE_HERRAMIENTA = {"error": ECO}
ERROR_HTTP_500 = {"status": 500, "body": ECO}


def proyecto_con_clave(arnes, tmp_path, url, fase):
    raiz = tmp_path / "proyecto"
    claves = tmp_path / "claves"
    _, slug = arnes.prepare_project(raiz, claves, url, PROYECTO, (CLAVE, CLAVE), "seg", fase)
    return raiz, slug


def lanzar(script, raiz, *opciones, hogar=None):
    entorno = {n: os.environ[n] for n in ("PATH", "SystemRoot", "WINDIR", "ComSpec", "PATHEXT", "TEMP", "TMP")
               if n in os.environ}
    entorno["PYTHONIOENCODING"] = "utf-8"
    if hogar is not None:
        # Sin el hogar real, /doctor no encuentra ~/.codex ni lanza el helper de Node que lo consulta.
        entorno.update(HOME=str(hogar), USERPROFILE=str(hogar), CODEX_HOME=str(hogar / ".codex"))
    return subprocess.run([sys.executable, str(script), "--root", str(raiz), *opciones], env=entorno,
                          stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", timeout=60)


def sembrar_sesion_de_journal(raiz, slug):
    entrada = sha256(slug.encode("ascii")).hexdigest()
    ruta = raiz / "docs/knowledge/journal" / f"{slug}.md"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(f"---\nfecha: {datetime.now(timezone.utc).isoformat()}\nsession_id: {slug}\n"
                    f"captura_hasta: {entrada}\nresumen: Resumen de la sesión ficticia.\n---\n", encoding="utf-8")


def flujo_cliente_mcp(arnes, cliente, tmp_path, servidor):
    mcp = cliente.McpClient(f"http://127.0.0.1:{servidor.port}", bearer=CLAVE)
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
    raiz, slug = proyecto_con_clave(arnes, tmp_path, f"http://127.0.0.1:{servidor.port}", "episodica")
    sembrar_sesion_de_journal(raiz, slug)
    salidas = []
    for modo in (("--dry-run",), ()):
        r = lanzar(SCRIPTS / "episodic-sync.py", raiz, "--backend", "integracion", *modo)
        salidas += [("episodic-stdout", r.stdout), ("episodic-stderr", r.stderr)]
    return salidas, [raiz]


def flujo_doctor(arnes, cliente, tmp_path, servidor):
    raiz, _ = proyecto_con_clave(arnes, tmp_path, f"http://127.0.0.1:{servidor.port}", "episodica")
    hogar = tmp_path / "hogar"
    hogar.mkdir()
    r = lanzar(RAIZ / "agent-kits/shared/doctor.py", raiz, "--json", hogar=hogar)
    return [("doctor-stdout", r.stdout), ("doctor-stderr", r.stderr)], [raiz]


# Un flujo OAuth posterior se enchufa aquí con su propia función `(arnes, cliente, tmp_path, servidor)`.
FLUJOS = {
    "cliente-mcp": flujo_cliente_mcp,
    "knowledge-sync-check": flujo_sync_check,
    "knowledge-sync-publicacion": flujo_sync_publicacion,
    "episodic-sync": flujo_episodic_sync,
    "doctor": flujo_doctor,
}

# (flujo, fallo inyectado, operaciones que el servidor tiene que haber recibido)
CASOS = [
    pytest.param("cliente-mcp", {}, ("search", "remember"), id="cliente-mcp-todo-bien"),
    pytest.param("cliente-mcp", {"search": ERROR_DE_HERRAMIENTA}, ("search", "remember"),
                 id="cliente-mcp-fuga-solo-en-lectura"),
    pytest.param("cliente-mcp", {"search": ERROR_DE_HERRAMIENTA, "remember": ERROR_HTTP_500},
                 ("search", "remember"), id="cliente-mcp-fallan-lectura-y-escritura"),
    pytest.param("knowledge-sync-check", {}, ("capture_policy",), id="sync-check-todo-bien"),
    pytest.param("knowledge-sync-check", {"capture_policy": ERROR_DE_HERRAMIENTA}, ("capture_policy",),
                 id="sync-check-falla-la-politica"),
    pytest.param("knowledge-sync-publicacion", {}, ("publish_document",), id="publicacion-todo-bien"),
    pytest.param("knowledge-sync-publicacion", {"publish_document": ERROR_DE_HERRAMIENTA},
                 ("publish_document",), id="publicacion-falla-con-error-de-herramienta"),
    pytest.param("knowledge-sync-publicacion", {"publish_document": ERROR_HTTP_500},
                 ("publish_document",), id="publicacion-falla-con-http-500"),
    pytest.param("episodic-sync", {}, ("remember",), id="episodica-todo-bien"),
    pytest.param("episodic-sync", {"remember": ERROR_DE_HERRAMIENTA}, ("remember",),
                 id="episodica-falla-con-error-de-herramienta"),
    pytest.param("episodic-sync", {"remember": ERROR_HTTP_500}, ("remember",), id="episodica-falla-con-http-500"),
    pytest.param("doctor", {}, (), id="doctor-todo-bien"),
    pytest.param("doctor", {"capture_policy": ERROR_DE_HERRAMIENTA}, ("capture_policy",),
                 id="doctor-falla-la-politica"),
]


@pytest.mark.parametrize("flujo,fallos,operaciones", CASOS)
def test_la_credencial_no_aparece_en_salidas_ni_en_ficheros_aunque_falle_la_operacion(
        flujo, fallos, operaciones, arnes, cliente, tmp_path):
    with servidor_cooperante(credencial=CLAVE, proyecto=PROYECTO, fallos=fallos) as servidor:
        salidas, carpetas = FLUJOS[flujo](arnes, cliente, tmp_path, servidor)
        usadas = [r.headers.get("Authorization") for r in servidor.requests]
        recibidas = herramientas_llamadas(servidor)
    assert salidas, "el flujo no produjo salidas que comprobar"
    assert f"Bearer {CLAVE}" in usadas, "el flujo no llegó a usar la credencial contra el servidor"
    assert servidor.rechazadas == [], f"peticiones a una ruta o credencial inesperadas: {servidor.rechazadas}"
    for operacion in operaciones:
        assert operacion in recibidas, f"el flujo no llegó a {operacion}: {recibidas}"
    # Los ficheros de claves viven fuera del proyecto: dentro (outbox, journal, logs) no puede quedar rastro.
    assert rastros(CANARIOS.values(), salidas=salidas, carpetas=carpetas) == []


@pytest.mark.parametrize("fallos,rastro_de_la_cola", [
    pytest.param({"remember": ERROR_DE_HERRAMIENTA}, "dead-letter/*.causa.json", id="error-de-herramienta-va-a-dead-letter"),
    pytest.param({"remember": ERROR_HTTP_500}, "outbox/*.intentos", id="http-500-se-reintenta-con-su-contador"),
])
def test_una_entrega_fallida_deja_su_rastro_en_la_cola_sin_la_credencial(
        fallos, rastro_de_la_cola, arnes, cliente, tmp_path):
    with servidor_cooperante(credencial=CLAVE, proyecto=PROYECTO, fallos=fallos) as servidor:
        salidas, (raiz,) = flujo_episodic_sync(arnes, cliente, tmp_path, servidor)
    ficheros = list((raiz / ".claude/knowledge-services/_delivery").rglob(rastro_de_la_cola))
    assert ficheros, f"la entrega fallida no dejó {rastro_de_la_cola} que comprobar"
    assert rastros(CANARIOS.values(), salidas=salidas, carpetas=[raiz]) == []


def test_la_sesion_sembrada_llega_al_servidor_y_queda_en_el_journal(arnes, cliente, tmp_path):
    with servidor_cooperante(credencial=CLAVE, proyecto=PROYECTO) as servidor:
        salidas, (raiz,) = flujo_episodic_sync(arnes, cliente, tmp_path, servidor)
        assert herramientas_llamadas(servidor).count("remember") == 1
    assert list((raiz / "docs/knowledge/journal").glob("*.md"))
    assert any("1 episodios preparados" in texto for _, texto in salidas)


def test_el_buscador_de_rastros_encuentra_el_valor_y_sus_codificaciones(tmp_path):
    (tmp_path / "log.txt").write_text(json.dumps({"a": CLAVE}), encoding="utf-8")
    assert rastros([CLAVE], salidas=[("x", f"Bearer {CLAVE}")], carpetas=[tmp_path]) == ["salida:x", "fichero:log.txt"]
    assert rastros([CLAVE], salidas=[("x", "limpio")], carpetas=[]) == []


def test_el_servidor_cooperante_cuenta_solo_las_llamadas_a_herramientas_de_la_ruta_correcta(cliente):
    with servidor_cooperante(credencial=CLAVE, proyecto=PROYECTO) as servidor:
        mcp = cliente.McpClient(f"http://127.0.0.1:{servidor.port}", bearer=CLAVE)
        mcp.initialize()
        mcp.call_tool("search", {"query": "x"})
        assert herramientas_llamadas(servidor) == ["search"]
        assert servidor.rechazadas == []


def test_una_url_base_que_repite_mcp_llega_a_una_ruta_inesperada_y_no_cuenta_como_llamada(cliente):
    with servidor_cooperante(credencial=CLAVE, proyecto=PROYECTO) as servidor:
        mal = cliente.McpClient(f"http://127.0.0.1:{servidor.port}/mcp/", bearer=CLAVE)
        mal.call_tool("search", {"query": "x"})
        assert herramientas_llamadas(servidor) == []
        assert servidor.rechazadas == [("/mcp/mcp/", 404)]


def test_sin_la_redaccion_del_cliente_el_caso_de_fuga_en_lectura_encuentra_la_credencial(
        arnes, cliente, tmp_path, monkeypatch):
    monkeypatch.setattr(cliente, "_without_bearer", lambda valor, patron: valor)
    with servidor_cooperante(credencial=CLAVE, proyecto=PROYECTO, fallos={"search": ERROR_DE_HERRAMIENTA}) as servidor:
        salidas, carpetas = flujo_cliente_mcp(arnes, cliente, tmp_path, servidor)

    assert rastros(CANARIOS.values(), salidas=salidas, carpetas=carpetas) == ["salida:search"]


def test_el_doctor_del_canario_no_depende_del_hogar_real_ni_consulta_el_estado_nativo_de_codex(
        arnes, cliente, tmp_path):
    with servidor_cooperante(credencial=CLAVE, proyecto=PROYECTO) as servidor:
        salidas, _ = flujo_doctor(arnes, cliente, tmp_path, servidor)

    assert "Codex no está en esta máquina" in dict(salidas)["doctor-stdout"]
