"""Otros plugins que capturan la sesión: cuál está habilitado aquí y si capturó una sesión concreta.

Se declaran en la capa de adaptadores (`DECLARACION`); este módulo solo aplica la regla. `delegada()` lee la
configuración, sin procesos, y solo sirve para presentar: un plugin habilitado puede no haberse ejecutado. Lo que
decide si una sesión se guarda o se envía es `Consultas`, que pregunta al plugin por ella y, ante cualquier duda, la
conserva: duplicar es mejor que perder."""

import importlib.util
import json
import os
import re
import stat
import sys
from time import monotonic

for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001 — sin reconfigure, ya leído o None (capsys, pythonw)

# Sin pathlib: los hooks de turno y cierre no lo cargan, e importarlo cuesta más que toda la comprobación.
LIMITE = 65536
_unir = os.path.join
DECLARACION = _unir(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                    "skills", "knowledge-services", "backends", "proveedores-sesion.json")
_TEXTOS = ("id", "plugin", "paquete", "aviso")
INSTANTE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})")
_SESION = re.compile(r"[^-\x00][^\x00]{0,199}")   # con un guion inicial sería otra opción de la orden
# Una cadena o un comentario sin cerrar llega hasta el final: reintentar desde cada comilla sería cuadrático.
_CADENA = r'"[^"\\]*(?:\\.[^"\\]*)*(?:"|\\?\Z)'
_COMENTARIOS = re.compile(_CADENA + r"|//[^\r\n]*|/\*.*?(?:\*/|\Z)", re.S)
_COMA_SOBRANTE = re.compile(_CADENA + r"|,(?=\s*[\]}])", re.S)


def _leer(ruta):
    if (not os.path.isabs(ruta) or (os.name == "nt" and not os.path.splitdrive(ruta)[0])
            or ruta.replace("\\", "/").startswith("//")):
        raise ValueError
    try:
        info = os.lstat(ruta)
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(info.st_mode) or info.st_size > LIMITE:
        raise ValueError
    with open(ruta, "rb") as archivo:
        datos = archivo.read(LIMITE + 1)
    if len(datos) > LIMITE:
        raise ValueError
    return datos.decode("utf-8-sig")


def _constante_invalida(valor):
    raise ValueError


def _objeto(pares):
    objeto = dict(pares)
    if len(objeto) != len(pares):
        raise ValueError
    return objeto


def _sin_comentario(token):
    if token[0].startswith('"'):
        return token[0]
    if token[0].startswith("/*") and (len(token[0]) < 4 or not token[0].endswith("*/")):
        raise ValueError
    return " "


def _json(ruta):
    texto = _leer(ruta)
    if texto is None:
        return {}
    if ruta.endswith(".jsonc"):
        # Preservar cadenas (incluidas URLs) y separar tokens alrededor de comentarios.
        texto = _COMENTARIOS.sub(_sin_comentario, texto)
        texto = _COMA_SOBRANTE.sub(lambda m: m[0] if m[0].startswith('"') else "", texto)
    datos = json.loads(texto, object_pairs_hook=_objeto, parse_constant=_constante_invalida)
    if not isinstance(datos, dict):
        raise ValueError
    return datos


def _proveedores():
    datos = _json(DECLARACION)
    lista = datos.get("proveedores")
    if datos.get("version") != 1 or not isinstance(lista, list):
        raise ValueError
    for proveedor in lista:
        if (not isinstance(proveedor, dict)
                or not all(isinstance(proveedor.get(campo), str) and proveedor[campo] for campo in _TEXTOS)
                or type(proveedor.get("solo_en_repositorio_git")) is not bool):
            raise ValueError
        enlace = proveedor.get("enlace")
        if enlace is not None and (not isinstance(enlace, str)
                                   or not re.fullmatch(r"(?!.*\.\.)[\w.-]+(?:/[\w.-]+)*", enlace)):
            raise ValueError
        consulta = proveedor.get("consulta")
        if consulta is not None and (not isinstance(consulta, str) or not re.fullmatch(r"[a-z]\w*", consulta)):
            raise ValueError
    return lista


def _perfil(variable, nombre):
    return os.environ[variable] if variable in os.environ else _unir(os.path.expanduser("~"), nombre)


def _misma(una, otra):
    return os.path.normcase(os.path.normpath(una)) == os.path.normcase(os.path.normpath(otra))


def _plugin(clave):
    """El `<plugin>` de `<plugin>@<marketplace>`; None si la clave no tiene esa forma."""
    partes = re.fullmatch(r"([\w.-]+)@[\w.-]+", clave)
    return partes and partes[1]


def _claude(root, declarados):
    perfil = _perfil("CLAUDE_CONFIG_DIR", ".claude")
    local = _unir(root, ".claude")
    activos = {}
    for ruta in (_unir(perfil, "settings.json"), _unir(local, "settings.json"), _unir(local, "settings.local.json")):
        plugins = _json(ruta).get("enabledPlugins", {})
        if not isinstance(plugins, dict):
            raise ValueError
        activos.update(plugins)
    claves = [clave for clave, activo in activos.items() if activo is True and _plugin(clave) in declarados]
    if not claves:
        return set()
    instalados = _json(_unir(perfil, "plugins", "installed_plugins.json")).get("plugins")
    if not isinstance(instalados, dict):
        raise ValueError
    return {_plugin(clave) for clave in claves if _instalado(instalados.get(clave), root)}


def _instalado(entradas, root):
    for entrada in entradas if isinstance(entradas, list) else ():
        if not isinstance(entrada, dict):
            continue
        carpeta = entrada.get("installPath")
        if carpeta is not None and not os.path.isdir(carpeta):
            continue
        scope = entrada.get("scope")
        if scope in ("user", "managed") or (scope in ("project", "local") and entrada.get("projectPath")
                                            and _misma(entrada["projectPath"], root)):
            return True
    return False


def _codex():
    texto = _leer(_unir(_perfil("CODEX_HOME", ".codex"), "config.toml"))
    if texto is None:
        return set()
    # Only the standard parser can reliably distinguish tables from multiline strings here.
    try:
        import tomllib
    except ImportError:
        return set()
    plugins = tomllib.loads(texto).get("plugins")
    if not isinstance(plugins, dict):
        return set()
    return {_plugin(clave) for clave, valor in plugins.items()
            if isinstance(valor, dict) and valor.get("enabled") is True}


def _opencode(root):
    paquetes = set()
    # Según el instalador, la lista se llama `plugins` o `plugin`.
    for base in (_unir(_perfil("XDG_CONFIG_HOME", ".config"), "opencode"), root):
        for nombre in ("opencode.json", "opencode.jsonc"):
            config = _json(_unir(base, nombre))
            for clave in ("plugins", "plugin"):
                plugins = config.get(clave, [])
                if not isinstance(plugins, list):
                    raise ValueError
                for plugin in plugins:
                    partes = re.fullmatch(r"((?:@[\w.-]+/)?[\w.-]+)(?:@[\w.+~-]+)?", plugin) if isinstance(plugin, str) else None
                    if partes:
                        paquetes.add(partes[1])
    return paquetes


def _captura_en(root, proveedor):
    if not proveedor["solo_en_repositorio_git"]:
        return True
    raiz = carpeta = os.path.abspath(root)
    # `.git` es una carpeta o, en un worktree, un fichero.
    while not os.path.exists(_unir(carpeta, ".git")):
        superior = os.path.dirname(carpeta)
        if superior == carpeta:
            # Sin repositorio, solo vale el fichero de enlace del proveedor en la propia raíz.
            enlace = proveedor.get("enlace")
            return enlace is not None and os.path.exists(_unir(raiz, *enlace.split("/")))
        carpeta = superior
    return True


def habilitados(root, runtime=None):
    """Proveedores declarados cuyo plugin carga el runtime en el perfil actual, en el orden de la declaración."""
    try:
        runtime = os.environ.get("CUSTOM_AGENTS_RUNTIME") if runtime is None else runtime
        if runtime not in ("claude", "codex", "opencode"):
            return []
        root, proveedores = os.fspath(root), _proveedores()
        if runtime == "opencode":
            activos, campo = _opencode(root), "paquete"
        else:
            campo = "plugin"
            activos = _codex() if runtime == "codex" else _claude(root, {p["plugin"] for p in proveedores})
        return [proveedor for proveedor in proveedores if proveedor[campo] in activos]
    except (OSError, RuntimeError, TypeError, ValueError, OverflowError):
        return []


def delegada(root, runtime=None):
    """El proveedor que captura la sesión en este proyecto, o None si la captura custom-agents.

    No mira si el proveedor tiene la captura apagada: apagarla es decisión del usuario y entonces no captura nadie."""
    try:
        return next((p for p in habilitados(root, runtime) if _captura_en(root, p)), None)
    except (OSError, TypeError, ValueError):
        return None


class Consultas:
    """Pregunta a los plugins declarados si capturaron una sesión: una vez por sesión mientras viva el objeto.

    No depende del runtime ni de qué plugin esté habilitado: basta con que su módulo de consulta encuentre a quién
    preguntar. Si un plugin no responde, no se le vuelve a preguntar."""

    def __init__(self, root):
        self._root = os.path.abspath(root)
        self._respuestas, self._mudos, self._declarados = {}, set(), None

    def motivo(self, session_id, instante, plazo_s, runtime=None):
        """Por qué se descarta la sesión, o None si se conserva.

        `instante` es un momento suyo en RFC 3339 y `runtime`, el que la ejecutó (None si no se sabe)."""
        if not isinstance(session_id, str) or not _SESION.fullmatch(session_id):
            return None
        if session_id not in self._respuestas:
            instante = instante if isinstance(instante, str) and INSTANTE.fullmatch(instante) else None
            fin = monotonic() + plazo_s
            self._respuestas[session_id] = [(proveedor, self._preguntar(proveedor, session_id, instante, fin))
                                            for proveedor in self._con_consulta()]
        return next(filter(None, (self._descarte(proveedor, estado, runtime)
                                  for proveedor, estado in self._respuestas[session_id])), None)

    def queda_a_quien_preguntar(self):
        """False si no hay ningún plugin declarado o ninguno ha respondido."""
        return any(proveedor["id"] not in self._mudos for proveedor in self._con_consulta())

    def _con_consulta(self):
        if self._declarados is None:
            try:
                self._declarados = [proveedor for proveedor in _proveedores() if proveedor.get("consulta")]
            except (OSError, ValueError, RecursionError):
                self._declarados = []
        return self._declarados

    def _preguntar(self, proveedor, session_id, instante, fin):
        nombre, plazo_s = proveedor["id"], fin - monotonic()
        if nombre in self._mudos or plazo_s <= 0:
            return None
        try:
            estado = _modulo_de_consulta(proveedor["consulta"]).estado_de_sesion(
                self._root, session_id, instante, plazo_s=plazo_s)
        except Exception:  # noqa: BLE001 — la consulta es de otra capa: si falla, la sesión se conserva
            estado = None
        if not isinstance(estado, dict) or not {"capturada", "captura"} <= estado.keys():
            self._mudos.add(nombre)   # una respuesta incompleta es no saberlo
            return None
        return estado

    def _descarte(self, proveedor, estado, runtime):
        if estado is None:
            return None
        if estado["capturada"] is True:
            return f"sesión capturada por {proveedor['id']}"
        # Con la captura apagada en el otro plugin no captura nadie, pero solo donde él podría capturar: su fichero
        # de enlace puede venir con el repositorio aunque aquí nadie lo tenga instalado.
        if (estado["captura"] is False and runtime and _captura_en(self._root, proveedor)
                and proveedor in habilitados(self._root, runtime)):
            return f"captura de sesión apagada en {proveedor['id']}"
        return None


def _modulo_de_consulta(nombre):
    clave = "consulta_de_sesion" + nombre
    if clave not in sys.modules:
        spec = importlib.util.spec_from_file_location(clave, _unir(os.path.dirname(DECLARACION), f"{nombre}.py"))
        modulo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modulo)
        sys.modules[clave] = modulo
    return sys.modules[clave]
