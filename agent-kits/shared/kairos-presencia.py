"""Identifica al responsable de la captura en el perfil activo."""

import json
import os
import re
import stat
from pathlib import Path

LIMITE = 65536


def _leer(ruta):
    if not ruta.is_absolute() or str(ruta).replace("\\", "/").startswith("//"):
        raise ValueError
    try:
        info = ruta.lstat()
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(info.st_mode) or info.st_size > LIMITE:
        raise ValueError
    with ruta.open("rb") as archivo:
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
    if ruta.suffix == ".jsonc":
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
    return Path(os.environ[variable]) if variable in os.environ else Path.home() / nombre


def _kairos(nombre):
    return re.fullmatch(r"kairos-mem@[\w.-]+", nombre) is not None


def _claude(root):
    perfil = _perfil("CLAUDE_CONFIG_DIR", ".claude")
    local = root / ".claude"
    activos = {}
    for ruta in (perfil / "settings.json", local / "settings.json", local / "settings.local.json"):
        plugins = _json(ruta).get("enabledPlugins", {})
        if not isinstance(plugins, dict):
            return False
        activos.update(plugins)
    nombres = [k for k, v in activos.items() if _kairos(k) and v is True]
    if not nombres:
        return False
    instalados = _json(perfil / "plugins/installed_plugins.json").get("plugins")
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
                    and Path(entrada["projectPath"]) == root
                ):
                    return True
    return False


def _codex():
    texto = _leer(_perfil("CODEX_HOME", ".codex") / "config.toml")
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
    for base in (_perfil("XDG_CONFIG_HOME", ".config") / "opencode", root):
        for nombre in ("opencode.json", "opencode.jsonc"):
            config = _json(base / nombre)
            for clave in ("plugins", "plugin"):
                plugins = config.get(clave, [])
                if not isinstance(plugins, list):
                    return False
                if any(isinstance(p, str) and re.fullmatch(r"@daycry/kairos-mem(?:@[\w.+~-]+)?", p)
                       for p in plugins):
                    activo = True
    return activo


def delegada(root, runtime=None):
    """Solo se omite la captura propia si el perfil confirma que el plugin se carga."""
    try:
        if runtime is None:
            runtime = os.environ.get("CUSTOM_AGENTS_RUNTIME")
        if runtime == "codex":
            return _codex()
        if runtime == "claude":
            return _claude(Path(root))
        if runtime == "opencode":
            return _opencode(Path(root))
    except (OSError, RuntimeError, TypeError, ValueError, OverflowError):
        pass
    return False
