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
    if ruta.name == "redact_comprobador.py":
        # Copia vendorizada del comprobador de privacidad: contiene REGEX que reconocen `curl ...` en el texto que analiza, pero no
        # lanza nada. Se exige lo que importa: ni módulos de red ni procesos, y ninguna cita del cliente de red.
        assert importa_red(texto) is None, f"{ruta.name} importa un módulo de red"
        # El comprobador reconoce OAuth como esquema HTTP en dos constantes de detección.
        # Solo se excluyen esos literales de la copia fijada, nunca los imports ni las llamadas.
        meta = json.loads((ruta.parent / "fixtures/redaction-server-copy.json").read_text(encoding="utf-8"))
        assert sha256(texto.encode("utf-8")).hexdigest() == meta["sha256"]
        codigo = codigo_sin_docstrings(texto).replace("Hawk|OAuth|SharedKeyLite", "Hawk|SharedKeyLite")
        codigo = codigo.replace("'hawk', 'oauth', 'aws4-hmac-sha256'", "'hawk', 'aws4-hmac-sha256'")
        assert not re.search(r"subprocess|os\.system|popen|oauth|mcp-client|mcp_client|knowledge-sync|episodic-sync",
                             codigo, re.IGNORECASE), f"{ruta.name} lanza procesos o cita el cliente de red"
        return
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


# --- delegación en `kairos-mem`: ningún secreto ni ruta del usuario sale por ningún canal (T-29) ----------------

from fixtures.kairos_mem_doble import VERSION_OK, crear_doble_cli, error_cli, llamadas  # noqa: E402

TOKEN = CANARIOS["token"]
SECRETOS = [CLAVE, TOKEN, CANARIOS["codigo_de_dispositivo"]]
STATUS_MEM = {"logged_in": True, "resource": "https://kairos.example.com", "project_id": PROYECTO,
              "scopes": ["read", "write"], "expires_at": "2099-01-01T00:00:00Z", "capture": True, "kind": "oauth",
              "permissions": ["read", "write", "publish", "validate"], "checked_at": "2026-12-16T10:00:00Z",
              "features": {"server_extraction": False, "fact_predicates": 1, "temporal_projection": True}}
# kairos-mem no debería emitir secretos, pero el canario comprueba que el adaptador no los propaga si lo hace.
_ERROR_CON_SECRETOS = {"message": f"Rechazado con {CLAVE} y {TOKEN}", "http_status": 422, "server_code": CLAVE}


def _respuesta_con_secretos(salida, codigo, **campos):
    return {**error_cli(codigo, salida, **{**_ERROR_CON_SECRETOS, **campos}),
            "stderr": f"{TOKEN} {CLAVE} Bearer {TOKEN}"}


def _hogar_con_credenciales(tmp_path):
    """Un hogar con el almacén de credenciales de kairos-mem lleno de canarios: no debe leerse nunca."""
    hogar = tmp_path / "hogar-usuario-ficticio"
    (hogar / ".kairos" / "tokens").mkdir(parents=True)
    (hogar / ".kairos" / "tokens" / "proyecto.json").write_text(json.dumps({"token": TOKEN}), encoding="utf-8")
    (hogar / ".kairos" / "install.json").write_text(json.dumps({"version": "1.0.0", "token": TOKEN}), encoding="utf-8")
    (hogar / ".codex").mkdir()
    return hogar


class _Entorno:
    """Fija variables de entorno durante un bloque y las restaura (los flujos en proceso las necesitan)."""

    def __init__(self, nuevas):
        self.nuevas, self.previas = nuevas, {}

    def __enter__(self):
        self.previas = {k: os.environ.get(k) for k in self.nuevas}
        os.environ.update(self.nuevas)

    def __exit__(self, *args):
        for k, v in self.previas.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def proyecto_kairos_mem(arnes, tmp_path, fase):
    """Proyecto con el adaptador `kairos` en modo kairos-mem: sin URL ni ficheros de clave."""
    raiz, slug = proyecto_con_clave(arnes, tmp_path, "http://127.0.0.1:1", fase)
    taxonomia = raiz / ".claude/knowledge-services/taxonomy.json"
    datos = json.loads(taxonomia.read_text(encoding="utf-8"))
    datos["backends"]["integracion"]["config"] = {"project_id": PROYECTO, "read": {"enabled": True},
                                                  "journal": fase == "episodica"}
    taxonomia.write_text(json.dumps(datos), encoding="utf-8")
    return raiz, slug


def lanzar_mem(script, raiz, env_mem, hogar, *opciones):
    entorno = {n: os.environ[n] for n in ("PATH", "SystemRoot", "WINDIR", "ComSpec", "PATHEXT", "TEMP", "TMP")
               if n in os.environ}
    entorno.update(PYTHONIOENCODING="utf-8", HOME=str(hogar), USERPROFILE=str(hogar), CODEX_HOME=str(hogar / ".codex"),
                   **env_mem)
    return subprocess.run([sys.executable, str(script), "--root", str(raiz), *opciones], env=entorno,
                          stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", timeout=120)


def sembrar_journal_con_secretos(raiz, slug, hogar):
    """Un journal con credenciales en formato `Bearer …`, que la redacción compartida sí reconoce."""
    ruta = raiz / "docs/knowledge/journal" / f"{slug}.md"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    entrada = sha256(slug.encode("ascii")).hexdigest()
    ruta.write_text(
        f"---\nfecha: {datetime.now(timezone.utc).isoformat()}\nsession_id: {slug}\ncaptura_hasta: {entrada}\n"
        f"resumen: Se probó con Authorization: Bearer {CLAVE} y luego Bearer {TOKEN} en el proyecto\n---\n",
        encoding="utf-8")


def flujo_mem_version_con_canario(arnes, tmp_path, kairos):
    """El canario va DENTRO de `version` y de `contracts`, no en claves extra: no puede mostrarse en ninguna salida."""
    hogar = _hogar_con_credenciales(tmp_path)
    salidas = []
    casos = {"version": {"version": CLAVE, "contract": "1", "contracts": {"cli": "1", "memory": "1"}},
             "contrato-cli": {"version": "1.0.0", "contract": "1", "contracts": {"cli": TOKEN, "memory": "1"}},
             "contrato-memoria": {"version": "1.0.0", "contract": "1", "contracts": {"cli": "1", "memory": CLAVE}}}
    for nombre, cuerpo in casos.items():
        _, _, env = crear_doble_cli(tmp_path / f"doble-{nombre}", {
            "version": {"exit": 0, "stdout": cuerpo, "fuera_de_contrato": True}, "status": {"exit": 0, "stdout": STATUS_MEM}})
        with _Entorno(env):
            try:
                salidas.append((f"negociar-{nombre}", json.dumps(kairos.negociar_kairos_mem(dict(os.environ), hogar / ".kairos"),
                                                                 default=str)))
            except kairos.KairosMemError as error:
                salidas.append((f"error-{nombre}", f"{error!r} {error}"))
            salidas.append((f"health-{nombre}", json.dumps(kairos.health({"project_id": PROYECTO, "_root": str(tmp_path)}),
                                                          default=str)))
    return salidas, [], hogar


def flujo_mem_detectar_y_negociar(arnes, tmp_path, kairos):
    hogar = _hogar_con_credenciales(tmp_path)
    ruta, _, env = crear_doble_cli(tmp_path / "doble", {"version": {"exit": 0, "stdout": {
        **VERSION_OK["stdout"], "token": TOKEN, "message": CLAVE}}})
    salidas = [("negociar", json.dumps(kairos.negociar_kairos_mem({**os.environ, **env}, hogar / ".kairos"), default=str))]
    (hogar / ".kairos" / "install.json").write_text(json.dumps({"bin": str(ruta), "token": TOKEN}), encoding="utf-8")
    sin_bin = {k: v for k, v in os.environ.items() if k != "KAIROS_MEM_BIN"}
    salidas.append(("localizar", json.dumps(kairos.localizar_kairos_mem(sin_bin, hogar / ".kairos"), default=str)))
    try:
        kairos.negociar_kairos_mem({"PATH": str(tmp_path / "vacio"), "PATHEXT": ".EXE"}, hogar / "no-existe")
    except kairos.KairosMemError as error:
        salidas.append(("error-ausente", str(error)))
    return salidas, [hogar], hogar


def flujo_mem_status_y_health(arnes, tmp_path, kairos):
    hogar = _hogar_con_credenciales(tmp_path)
    estados = [{"exit": 0, "stdout": {**STATUS_MEM, "token": TOKEN, "access_token": CLAVE}},
               _respuesta_con_secretos(3, "expired"), _respuesta_con_secretos(2, "not_logged_in"),
               {"exit": 0, "stdout": {**STATUS_MEM, "project_id": CLAVE}, "fuera_de_contrato": True}]
    salidas = []
    for n, respuesta in enumerate(estados):
        _, _, env = crear_doble_cli(tmp_path / f"doble{n}", {"status": respuesta})
        with _Entorno(env):
            salud = kairos.health({"project_id": PROYECTO, "_root": str(tmp_path), "journal": True})
        salidas.append((f"health{n}", json.dumps(salud, default=str)))
    return salidas, [], hogar


def flujo_mem_llamadas_con_errores(arnes, tmp_path, kairos):
    hogar = _hogar_con_credenciales(tmp_path)
    salidas = []
    nombres = {2: "not_logged_in", 3: "expired", 4: "resource_mismatch", 5: "transient", 6: "insufficient_scope",
               7: "rejected", 8: "uncertain"}
    for salida, codigo in nombres.items():
        _, _, env = crear_doble_cli(tmp_path / f"doble{salida}", {
            "call:remember": _respuesta_con_secretos(salida, codigo, retry_after=30)})
        with _Entorno(env):
            cliente = kairos._cliente_kairos_mem({"project_id": PROYECTO, "_root": str(tmp_path)})
            respuesta = cliente.call_tool("remember", {"event": {}}, write=True)
        salidas.append((f"call{salida}", json.dumps(respuesta, default=str)))
        salidas.append((f"fallo{salida}", json.dumps(kairos._fallo_documental(respuesta, "remember", escritura=True),
                                                     default=str)))
    _, _, env = crear_doble_cli(tmp_path / "doble64", {"call:remember": _respuesta_con_secretos(64, "usage")})
    with _Entorno(env):
        cliente = kairos._cliente_kairos_mem({"project_id": PROYECTO, "_root": str(tmp_path)})
        salidas.append(("uso64", json.dumps(cliente.call_tool("remember", {}, write=True), default=str)))
    return salidas, [], hogar


def _flujo_subproceso_mem(script, opciones, arnes, tmp_path, respuestas, fase="episodica", sembrar=False):
    hogar = _hogar_con_credenciales(tmp_path)
    _, registro, env = crear_doble_cli(tmp_path / "doble", respuestas)
    raiz, slug = proyecto_kairos_mem(arnes, tmp_path, fase)
    if sembrar:
        sembrar_journal_con_secretos(raiz, slug, hogar)
    r = lanzar_mem(script, raiz, env, hogar, *opciones)
    return [("stdout", r.stdout), ("stderr", r.stderr)], [raiz], hogar, registro


_VERSION_CON_CANARIO = {"fuera_de_contrato": True, "exit": 0, "stdout": {"version": CLAVE, "contract": "1", "contracts": {"cli": "1", "memory": "1"}}}


def flujo_mem_doctor(arnes, tmp_path, kairos):
    return _flujo_subproceso_mem(RAIZ / "agent-kits/shared/doctor.py", ("--json",), arnes, tmp_path,
                                 {"version": _VERSION_CON_CANARIO, "status": {"exit": 0, "stdout": {**STATUS_MEM, "token": TOKEN}},
                                  "*": _respuesta_con_secretos(5, "transient")})


def flujo_mem_check(arnes, tmp_path, kairos):
    return _flujo_subproceso_mem(SCRIPTS / "knowledge-sync.py", ("--backend", "integracion", "--check"), arnes, tmp_path,
                                 {"version": _VERSION_CON_CANARIO, "status": {"exit": 0, "stdout": {**STATUS_MEM, "token": TOKEN}},
                                  "*": _respuesta_con_secretos(5, "transient")}, fase="publicacion")


def flujo_mem_episodica(salida, codigo):
    def flujo(arnes, tmp_path, kairos):
        politica = {"content": [{"type": "text", "text": "{}"}], "isError": False, "structuredContent": {
            "project_id": PROYECTO, "capture_mode": "summary", "capture_allowed": True}}
        respuestas = {"call:remember": _respuesta_con_secretos(salida, codigo), "call:capture_policy": {
            "exit": 0, "stdout": politica},
            # Local: a un servidor remoto sin `allow_remote` no se envía nada y no habría entrega que comprobar.
            "status": {"exit": 0, "stdout": {**STATUS_MEM, "resource": "http://127.0.0.1:1"}}}
        return _flujo_subproceso_mem(SCRIPTS / "episodic-sync.py", ("--backend", "integracion"), arnes, tmp_path,
                                     respuestas, sembrar=True)
    return flujo


FLUJOS_MEM = {
    "mem-detectar-y-negociar": flujo_mem_detectar_y_negociar,
    "mem-version-con-canario": flujo_mem_version_con_canario,
    "mem-status-y-health": flujo_mem_status_y_health,
    "mem-llamadas-con-errores": flujo_mem_llamadas_con_errores,
    "mem-doctor": flujo_mem_doctor,
    "mem-check": flujo_mem_check,
    "mem-episodica-rechazada-422": flujo_mem_episodica(7, "rejected"),
    "mem-episodica-transitoria-429": flujo_mem_episodica(5, "transient"),
    "mem-episodica-incierta": flujo_mem_episodica(8, "uncertain"),
    "mem-episodica-sin-sesion": flujo_mem_episodica(2, "not_logged_in"),
}


def _fuentes_locales(carpetas):
    """El journal sembrado con secretos es la FUENTE local: lo que no puede es acabar copiado en otro sitio."""
    return [ruta for carpeta in carpetas for ruta in (Path(carpeta) / "docs/knowledge/journal").glob("*.md")]


def _ejecutar_flujo_mem(nombre, arnes, tmp_path):
    kairos = cargar(RAIZ / "skills/knowledge-services/backends/kairos.py", "kairos_seguridad_mem")
    resultado = FLUJOS_MEM[nombre](arnes, tmp_path, kairos)
    if len(resultado) == 3:
        salidas, carpetas, hogar = resultado
        return salidas, carpetas, hogar, None
    return resultado


def _hojas_decodificadas(texto):
    """El texto y, si es JSON, TODAS sus cadenas ya decodificadas: `json.dumps` escapa las `\\` y esconde las rutas de Windows."""
    texto = texto if isinstance(texto, str) else str(texto)
    yield texto
    try:
        valor = json.loads(texto)
    except ValueError:
        return
    pila = [valor]
    while pila:
        actual = pila.pop()
        if isinstance(actual, str):
            yield actual
        elif isinstance(actual, dict):
            pila.extend(actual.keys())
            pila.extend(actual.values())
        elif isinstance(actual, list):
            pila.extend(actual)


def _comprobar_llamadas(registro, canarios, hogar):
    """Cada elemento de argv y el stdin EN CRUDO (no su serialización JSON): ni un canario ni el hogar del usuario."""
    for llamada in llamadas(registro):
        for argumento in llamada["argv"]:
            assert not any(valor in argumento for valor in canarios), f"un secreto sale en argv: {argumento!r}"
            assert str(hogar) not in argumento, f"el hogar del usuario sale en argv: {argumento!r}"
        assert not any(valor in llamada["stdin"] for valor in canarios), "un secreto sale por el stdin"
        assert str(hogar) not in llamada["stdin"], "el hogar del usuario sale por el stdin"
        assert llamada["argv"][0] in ("version", "status", "call"), llamada["argv"]


@pytest.mark.parametrize("nombre", sorted(FLUJOS_MEM))
def test_ningun_secreto_ni_ruta_del_usuario_sale_por_los_flujos_de_kairos_mem(nombre, arnes, tmp_path):
    salidas, carpetas, hogar, registro = _ejecutar_flujo_mem(nombre, arnes, tmp_path)
    assert salidas, "el flujo no produjo salidas que comprobar"
    canarios = [*SECRETOS, "persona-ficticia"]
    # El hogar con el almacén de credenciales de kairos-mem es del usuario: solo se inspeccionan las carpetas
    # que el flujo declara suyas (el proyecto), no el propio almacén que sembró el canario.
    assert rastros(canarios, salidas=salidas, carpetas=[c for c in carpetas if c != hogar],
                   excluir=_fuentes_locales(carpetas)) == []
    for salida, texto in salidas:
        for hoja in _hojas_decodificadas(texto):
            assert str(hogar) not in hoja, f"la ruta del hogar del usuario sale por {salida}"
            assert not any(valor in hoja for valor in canarios), f"un secreto sale por {salida}"
    if registro is not None:
        _comprobar_llamadas(registro, canarios, hogar)


@pytest.mark.parametrize("nombre", ["mem-episodica-rechazada-422", "mem-episodica-transitoria-429",
                                    "mem-episodica-incierta"])
def test_la_cola_y_el_dead_letter_de_kairos_mem_no_guardan_secretos(nombre, arnes, tmp_path):
    salidas, (raiz,), hogar, registro = _ejecutar_flujo_mem(nombre, arnes, tmp_path)
    cola = raiz / ".claude/knowledge-services/_delivery"
    assert any(p.is_file() for p in cola.rglob("*")), "la entrega no dejó rastro en la cola que comprobar"
    assert rastros([*SECRETOS, "persona-ficticia"], carpetas=[raiz], excluir=_fuentes_locales([raiz])) == []
    assert [x for x in llamadas(registro) if x["argv"][0] == "call"], "el flujo no llegó a llamar a kairos-mem"


def test_el_canario_se_pone_en_rojo_si_se_mete_el_hogar_en_argv_o_un_secreto_en_el_stdin(arnes, tmp_path, monkeypatch):
    kairos = cargar(RAIZ / "skills/knowledge-services/backends/kairos.py", "kairos_seguridad_mem_mutacion_argv")
    hogar = _hogar_con_credenciales(tmp_path)
    registro, env = None, None
    _, registro, env = crear_doble_cli(tmp_path / "doble", {"*": {"exit": 0, "stdout": {"content": [], "isError": False}}})
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(Path, "home", staticmethod(lambda: hogar))
    original = kairos._lanzar_con_plazo
    monkeypatch.setattr(kairos, "_lanzar_con_plazo", lambda orden, *a, **k: original(orden + ["--home", str(Path.home())], *a, **k))
    cliente = kairos._cliente_kairos_mem({"project_id": PROYECTO, "_root": str(tmp_path)})
    cliente.call_tool("search", {})
    with pytest.raises(AssertionError, match="hogar"):
        _comprobar_llamadas(registro, [*SECRETOS, "persona-ficticia"], hogar)
    monkeypatch.setattr(kairos, "_lanzar_con_plazo", original)
    _, registro2, env2 = crear_doble_cli(tmp_path / "doble2", {"*": {"exit": 0, "stdout": {"content": [], "isError": False}}})
    for k, v in env2.items():
        monkeypatch.setenv(k, v)
    kairos._cliente_kairos_mem({"project_id": PROYECTO, "_root": str(tmp_path)}).call_tool("remember", {"nota": CLAVE}, write=True)
    with pytest.raises(AssertionError, match="stdin"):
        _comprobar_llamadas(registro2, [*SECRETOS, "persona-ficticia"], hogar)


def test_el_canario_de_kairos_mem_detecta_una_fuga_si_el_adaptador_copia_el_mensaje_del_error(arnes, tmp_path, monkeypatch):
    kairos = cargar(RAIZ / "skills/knowledge-services/backends/kairos.py", "kairos_seguridad_mem_fuga")
    original = kairos._traducir_error_mem

    def con_fuga(salida, datos, *resto):
        respuesta = original(salida, datos, *resto)
        respuesta["causa"] += " " + datos["error"]["message"]
        return respuesta

    monkeypatch.setattr(kairos, "_traducir_error_mem", con_fuga)
    _, _, env = crear_doble_cli(tmp_path / "doble", {"call:remember": _respuesta_con_secretos(7, "rejected")})
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    cliente = kairos._cliente_kairos_mem({"project_id": PROYECTO, "_root": str(tmp_path)})
    respuesta = cliente.call_tool("remember", {}, write=True)
    assert rastros(SECRETOS, salidas=[("respuesta", json.dumps(respuesta))]) == ["salida:respuesta"]


def _espiar_ficheros(monkeypatch):
    """Registra todo lo que se abre por `open`, `io.open`, `os.open` y los métodos de `Path`."""
    import io
    abiertos = []
    abrir_real, abrir_io, abrir_os = open, io.open, os.open
    leer_texto, leer_bytes, abrir_ruta = Path.read_text, Path.read_bytes, Path.open

    def anotar(ruta):
        if isinstance(ruta, (str, bytes, os.PathLike)):
            abiertos.append(os.fsdecode(ruta))

    monkeypatch.setattr("builtins.open", lambda f, *a, **k: (anotar(f), abrir_real(f, *a, **k))[1])
    monkeypatch.setattr(io, "open", lambda f, *a, **k: (anotar(f), abrir_io(f, *a, **k))[1])
    monkeypatch.setattr(os, "open", lambda f, *a, **k: (anotar(f), abrir_os(f, *a, **k))[1])
    monkeypatch.setattr(Path, "read_text", lambda self, *a, **k: (anotar(self), leer_texto(self, *a, **k))[1])
    monkeypatch.setattr(Path, "read_bytes", lambda self: (anotar(self), leer_bytes(self))[1])
    monkeypatch.setattr(Path, "open", lambda self, *a, **k: (anotar(self), abrir_ruta(self, *a, **k))[1])
    return abiertos


def _comprobar_almacen(abiertos):
    del_almacen = [ruta for ruta in abiertos if ".kairos" in ruta]
    assert del_almacen and all(Path(ruta).name == "install.json" for ruta in del_almacen), del_almacen
    assert not any("tokens" in ruta for ruta in abiertos), "se abrió el almacén de credenciales"


def test_el_adaptador_solo_abre_el_install_json_del_almacen_de_kairos_mem(arnes, tmp_path, monkeypatch):
    kairos = cargar(RAIZ / "skills/knowledge-services/backends/kairos.py", "kairos_seguridad_mem_ficheros")
    hogar = _hogar_con_credenciales(tmp_path)
    _, _, env = crear_doble_cli(tmp_path / "doble", {
        "status": {"exit": 0, "stdout": STATUS_MEM},
        "call:search": {"exit": 0, "stdout": {"content": [], "isError": False}}})
    (hogar / ".kairos" / "install.json").write_text(json.dumps({"bin": env["KAIROS_MEM_BIN"]}), encoding="utf-8")
    abiertos = _espiar_ficheros(monkeypatch)
    monkeypatch.setattr(Path, "home", staticmethod(lambda: hogar))
    monkeypatch.setenv("KAIROS_DOBLE_CFG", env["KAIROS_DOBLE_CFG"])
    monkeypatch.delenv("KAIROS_MEM_BIN", raising=False)
    kairos.negociar_kairos_mem()
    cliente = kairos._cliente_kairos_mem({"project_id": PROYECTO, "_root": str(tmp_path)})
    cliente.status()
    cliente.call_tool("search", {})
    _comprobar_almacen(abiertos)


@pytest.mark.parametrize("via", ["io.open", "os.open", "open", "Path.read_text"])
def test_el_espia_de_ficheros_se_pone_en_rojo_si_se_lee_el_almacen_de_credenciales(tmp_path, monkeypatch, via):
    import io
    hogar = _hogar_con_credenciales(tmp_path)
    token = hogar / ".kairos" / "tokens" / "proyecto.json"
    abiertos = _espiar_ficheros(monkeypatch)
    (hogar / ".kairos" / "install.json").read_text(encoding="utf-8")
    if via == "io.open":
        io.open(token, "rb").close()
    elif via == "os.open":
        os.close(os.open(token, os.O_RDONLY))
    elif via == "open":
        open(token, "rb").close()
    else:
        token.read_text(encoding="utf-8")
    with pytest.raises(AssertionError):
        _comprobar_almacen(abiertos)


def test_ningun_flujo_de_kairos_mem_usa_el_comando_token(arnes, tmp_path):
    for nombre in ("mem-status-y-health", "mem-llamadas-con-errores", "mem-doctor", "mem-check",
                   "mem-episodica-rechazada-422"):
        _, _, _, registro = _ejecutar_flujo_mem(nombre, arnes, tmp_path / nombre)
        if registro is not None:
            assert all(x["argv"][0] != "token" and "token" not in x["argv"] for x in llamadas(registro)), nombre
    codigo = (RAIZ / "skills/knowledge-services/backends/kairos.py").read_text(encoding="utf-8")
    assert not re.search(r"""\[\s*["']token["']""", codigo) and "kairos-mem token --resource" not in codigo


@pytest.mark.parametrize("ruta", ficheros_de_hooks() + scripts_alcanzables_desde_los_hooks(), ids=lambda p: p.name)
def test_ningun_hook_ni_script_que_ejecuta_conoce_kairos_mem(ruta):
    codigo = sin_comentarios(ruta.read_text(encoding="utf-8", errors="replace"))
    assert not re.search(r"kairos[-_]mem|KAIROS_MEM", codigo, re.IGNORECASE), f"{ruta.name} habla con kairos-mem"
