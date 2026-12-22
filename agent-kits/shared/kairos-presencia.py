"""Identifica al responsable de la captura en el perfil activo."""

import json
import os
import re
import stat

# Sin pathlib: los hooks de turno y cierre no lo cargan, e importarlo cuesta más que toda la comprobación.
LIMITE = 65536
_unir = os.path.join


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


def _perfil(variable, nombre):
    return os.environ[variable] if variable in os.environ else _unir(os.path.expanduser("~"), nombre)


def _misma(una, otra):
    return os.path.normcase(os.path.normpath(una)) == os.path.normcase(os.path.normpath(otra))


def _kairos(nombre):
    return re.fullmatch(r"kairos-mem@[\w.-]+", nombre) is not None


def _claude(root):
    perfil = _perfil("CLAUDE_CONFIG_DIR", ".claude")
    local = _unir(root, ".claude")
    activos = {}
    for ruta in (_unir(perfil, "settings.json"), _unir(local, "settings.json"), _unir(local, "settings.local.json")):
        plugins = _json(ruta).get("enabledPlugins", {})
        if not isinstance(plugins, dict):
            return False
        activos.update(plugins)
    nombres = [k for k, v in activos.items() if _kairos(k) and v is True]
    if not nombres:
        return False
    instalados = _json(_unir(perfil, "plugins", "installed_plugins.json")).get("plugins")
    if not isinstance(instalados, dict):
        return False
    for nombre in nombres:
        entradas = instalados.get(nombre)
        if isinstance(entradas, list):
            for entrada in entradas:
                if not isinstance(entrada, dict):
                    continue
                scope = entrada.get("scope")
                if scope in ("user", "managed") or (
                    scope in ("project", "local") and entrada.get("projectPath")
                    and _misma(entrada["projectPath"], root)
                ):
                    return True
    return False


def _codex():
    texto = _leer(_unir(_perfil("CODEX_HOME", ".codex"), "config.toml"))
    if texto is None:
        return False
    # Only the standard parser can reliably distinguish tables from multiline strings here.
    try:
        import tomllib
    except ImportError:
        return False
    plugins = tomllib.loads(texto).get("plugins")
    return isinstance(plugins, dict) and any(
        _kairos(k) and isinstance(v, dict) and v.get("enabled") is True
        for k, v in plugins.items()
    )


def _opencode(root):
    activo = False
    # El instalador de custom-agents escribe plugins y el de kairos-mem escribe plugin.
    for base in (_unir(_perfil("XDG_CONFIG_HOME", ".config"), "opencode"), root):
        for nombre in ("opencode.json", "opencode.jsonc"):
            config = _json(_unir(base, nombre))
            for clave in ("plugins", "plugin"):
                plugins = config.get(clave, [])
                if not isinstance(plugins, list):
                    return False
                if any(isinstance(p, str) and re.fullmatch(r"@daycry/kairos-mem(?:@[\w.+~-]+)?", p)
                       for p in plugins):
                    activo = True
    return activo


def captura_en(root):
    """kairos-mem solo captura dentro de un repositorio git o con su enlace en la raíz (misma regla que su `gitRoot`)."""
    raiz = carpeta = os.path.abspath(root)
    # `.git` es una carpeta o, en un worktree, un fichero.
    while not os.path.exists(_unir(carpeta, ".git")):
        superior = os.path.dirname(carpeta)
        if superior == carpeta:
            return os.path.exists(_unir(raiz, ".kairos", "project.json"))
        carpeta = superior
    return True


def delegada(root, runtime=None):
    """Solo se omite la captura propia si el perfil confirma que el plugin se carga y captura en este proyecto.

    Con la captura apagada en kairos-mem se delega igual: es una decisión del usuario y no captura nadie."""
    try:
        return habilitado(root, runtime) and captura_en(root)
    except (OSError, TypeError, ValueError):
        return False


def habilitado(root, runtime=None):
    """El plugin está habilitado e instalado en el perfil y runtime actuales."""
    try:
        if runtime is None:
            runtime = os.environ.get("CUSTOM_AGENTS_RUNTIME")
        if runtime == "codex":
            return _codex()
        if runtime == "claude":
            return _claude(os.fspath(root))
        if runtime == "opencode":
            return _opencode(os.fspath(root))
    except (OSError, RuntimeError, TypeError, ValueError, OverflowError):
        pass
    return False
