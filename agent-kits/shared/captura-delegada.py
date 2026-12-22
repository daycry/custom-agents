"""Decide si otro plugin habilitado en el perfil activo captura la sesión en lugar de custom-agents.

Los plugins que capturan por su cuenta se declaran en la capa de adaptadores (`DECLARACION`); este módulo solo
aplica la regla. Sin red ni procesos y, ante cualquier duda, sin delegar: perder una sesión es peor que duplicarla."""

import json
import os
import re
import stat
import sys

for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001 — sin reconfigure, ya leído o None (capsys, pythonw)

# Sin pathlib: los hooks de turno y cierre no lo cargan, e importarlo cuesta más que toda la comprobación.
LIMITE = 65536
_unir = os.path.join
DECLARACION = _unir(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                    "skills", "knowledge-services", "backends", "proveedores-sesion.json")
_TEXTOS = ("id", "plugin", "paquete", "aviso")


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


def _json(ruta):
    texto = _leer(ruta)
    if texto is None:
        return {}
    if ruta.endswith(".jsonc"):
        # Preservar cadenas (incluidas URLs) y separar tokens alrededor de comentarios.
        cadena = r'"(?:[^"\\]|\\.)*"'
        texto = re.sub(cadena + r'|//[^\r\n]*|/\*.*?\*/',
                       lambda m: m[0] if m[0].startswith('"') else " ", texto, flags=re.S)
        texto = re.sub(cadena + r'|,(?=\s*[\]}])',
                       lambda m: m[0] if m[0].startswith('"') else "", texto)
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
