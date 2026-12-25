#!/usr/bin/env python3
"""
export-cases.py — exportación A POSTERIORI de casos cerrados del ciclo a JSONL (plugin-audit-2 T-32).

Sustituye a la captura en vivo (grabador, esquema, ensamblador, dedup y puente, retirados en T-32):
todo lo que el caso necesita ya está en el ledger, en git y en la transcripción local del runtime.

Un caso por tarea `completado` de cada iniciativa cerrada (`docs/roadmap/<fecha>-<slug>/tasks.md`
con `estado: completado`), en el orden de las carpetas y de las tareas:
  - `request`: la Descripción de la tarea; `brief`: los campos del ledger que inyecta `task-brief.py`
    (criterios, `Archivos`, `Verificación`), no el brief renderizado (depende de la máquina);
  - `diff`: REFERENCIA acotada, nunca el parche: los commits de la tarea (asunto `T-XX (<slug>): …`
    o `tipo(<slug>): … (T-XX..T-YY)`), con sha, asunto y tamaño (`--shortstat`), en orden
    cronológico y hasta 50, con opciones de `git log` FIJAS (sin renombres, myers, sin diff externo:
    no heredan la configuración de quien exporta); sin git, con git anterior a 2.40, en un
    repositorio de otro propietario sin `safe.directory` o en un clon superficial o parcial, `null`
    y un `diff_motivo` distinto para cada caso;
  - `veredictos`: las secciones «Revisión de dos lentes — intento N» que mencionan la tarea
    (parser de `ledger-lint.py`), con grado, gap y si quedó corregido, rebatido o pendiente;
  - `trayectoria`: PASOS y HERRAMIENTAS de cada ventana medida de la tarea (`usage-state.json`,
    `<slug>/T-XX` y sus `-fixN`), leídos de la transcripción local del runtime de esa ventana. Nunca
    el texto de la conversación ni el razonamiento (`thinking`, `reasoning`): solo `rol`, `tipo` y el
    nombre de la herramienta (redactado; uno que no es texto sale como `<desconocida>`). Una ventana
    sin fuente legible sale con `pasos: null` y su `motivo`; una cuya transcripción no tiene ninguna
    entrada en la ventana (borrada o recortada), con `pasos: []` y su `motivo`; una transcripción
    ilegible (permiso, marcador de nube) o un runtime sin lector también dejan su `motivo`; si falta
    alguna, `trayectoria_motivo` dice cuántas. Sin ventanas, con `usage-state.json` ilegible (aviso
    por stderr) o sin ninguna fuente: `null` y el motivo (degrada, nunca para el export).

Lectores por runtime (rutas de `usage-meter.py`, que es quien las conoce; no se duplican):
  - Claude Code: `~/.claude/projects/<cwd codificado>/**/*.jsonl`;
  - Codex: `$CODEX_HOME/sessions/AAAA/MM/DD/rollout-*.jsonl` cuyo `session_meta.cwd` es el proyecto;
  - OpenCode: `$XDG_DATA_HOME/opencode/opencode.db` (sqlite3 de la stdlib, SOLO lectura).
Cada fuente se lista y se abre UNA vez por ejecución (no una por ventana): `usage-state.json`, el
directorio de Claude, la cabecera de cada rollout (tras podar por fecha de modificación) y una sola
conexión y consulta a OpenCode (se itera el cursor y solo se decodifica lo que cae en una ventana).
Nunca se sigue un enlace simbólico ni una junction (ni en `docs/`,
`docs/roadmap/` y `.claude/` del proyecto ni en las carpetas del runtime), ni la `transcriptDir`
que guarde el estado (ruta de un tercero). Una línea JSON ilegible o demasiado anidada se salta
(con aviso por stderr si es por anidamiento).

Gold (opcional): `--gold gold.jsonl`, una línea `{case_id, content_hash, approved_by, approved_at}`
(y, opcional, `trayectoria_hash`) por caso aprobado. La escribe una PERSONA: este script nunca aprueba
ni escribe ese fichero. Un caso es `approved` solo si su `content_hash` ACTUAL coincide; si no (o sin
entrada), `pending`. `content_hash` = sha256 del caso canónico sin `content_hash`, `validation`,
`trayectoria`, `trayectoria_motivo` ni `trayectoria_hash`: cubre lo VERSIONADO (petición, brief,
diff, veredictos). La trayectoria, local a cada máquina, lleva su propio `trayectoria_hash`; si no
coincide con el aprobado (o falta), el caso sigue `approved` con `validation.trayectoria: "no
revisada"` (decisión del usuario, 2026-12-05).

Determinista e independiente de quién y dónde exporta: dos ejecuciones sobre el mismo estado dan los
mismos bytes (orden estable, claves ordenadas, sin fecha de ejecución), y el `content_hash` no
depende de la raíz, el home ni la cuenta. Todo texto exportado pasa por `agent-kits/shared/redact.py`
(`redactar` y los correos de `anonimizar`); las rutas de home, de cualquier máquina, se anonimizan
por su forma (`C:\\Users\\<x>`, `/home/<x>`, `/Users/<x>`, `/root` → `~`), nunca sustituyendo un
literal de quien exporta; sin `redact.py`, exit 2 (fallo cerrado). El destino
se escribe en un temporal del mismo directorio y se crea en exclusiva al final: si existe, exit 1 y
no se toca; un fallo a mitad no deja ni el destino ni el temporal.

Uso (exit 0 exportado · 1 el destino ya existe · 2 uso o error de entrada: sin `docs/roadmap/`,
Gold ilegible, sin `redact.py`, fichero que no se puede leer o escribir; nunca un traceback):
  export-cases.py --out <casos.jsonl> [--project-root <dir>] [--gold <gold.jsonl>] [--iniciativa <slug>]
"""
import argparse
import bisect
import hashlib
import importlib.util
import json
import os
import re
import secrets
import shutil
import sqlite3
import stat
import subprocess
import sys
import tempfile
from contextlib import closing
from pathlib import Path

# Consola no UTF-8 (Windows cp1252) o tuberias: reconfigurar ANTES de leer/imprimir (GOT-005).
for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001 — sin reconfigure, ya leido o None (capsys, pythonw)

# Los programas externos se buscan solo en las carpetas absolutas del PATH.
vars(os).setdefault("_entorno_del_usuario", {
    k: os.environ.get(k) for k in ("PATH", "NoDefaultCurrentDirectoryInExePath")})
os.environ.update(NoDefaultCurrentDirectoryInExePath="1", PATH=os.pathsep.join(d for d in (
    e.strip('"') if os.name == "nt" else e for e in os.environ.get("PATH", os.defpath).split(os.pathsep))
    if os.path.isabs(d)) or os.sep)

HERE = os.path.dirname(os.path.abspath(__file__))
MAX_COMMITS = 50
MAX_GAP = 300
MAX_HERRAMIENTA = 80
DESCONOCIDA = "<desconocida>"
SIN_ENTRADAS = "ninguna entrada de la transcripción local cae en la ventana (borrada, recortada o de otra máquina)"
SIN_FUENTE = "transcripción no disponible en esta máquina"
_CARPETA_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}-([a-z0-9]+(?:-[a-z0-9]+)*)$")
_ARCHIVOS_RE = re.compile(r"^\s*-\s*\*\*Archivos\*\*\s*:\s*(.*)$", re.M)
_ASUNTO_RE = re.compile(r"^[^:()]*\((?P<slug>[a-z0-9]+(?:-[a-z0-9]+)*)\)!?\s*:")
_TAREA_RE = re.compile(r"\bT-([0-9]+)(?:\.\.T-([0-9]+))?\b")
_STAT_RE = re.compile(r"(\d+) (file|insertion|deletion)")
_VENTANA_RE = re.compile(r"^(?P<slug>[a-z0-9]+(?:-[a-z0-9]+)*)/(?P<tarea>T-[0-9]+)(?P<fix>-fix[0-9]+)?$")
_FUERA_DEL_HASH = ("content_hash", "validation", "trayectoria", "trayectoria_motivo", "trayectoria_hash")


def _which(nombre):
    """`shutil.which` que solo devuelve rutas absolutas."""
    ruta = shutil.which(nombre)
    if ruta and not os.path.isabs(ruta):
        ruta = shutil.which(nombre, path=os.environ["PATH"] + os.pathsep + os.curdir)
    return ruta if ruta and os.path.isabs(ruta) else None


class SinRedaccion(Exception):
    """`agent-kits/shared/redact.py` no se encuentra: no se exporta nada sin redactar."""


def _dirs_shared():
    dirs = [os.path.normpath(os.path.join(HERE, "..", "..", "..", "agent-kits", "shared"))]
    if raiz := os.environ.get("CLAUDE_PLUGIN_ROOT"):
        dirs.append(os.path.join(raiz, "agent-kits", "shared"))
    return dirs


def _cargar_shared(nombre):
    """Un script de `agent-kits/shared/` por RUTA, sin dejar bytecode; None si no viaja."""
    for d in _dirs_shared():
        ruta = os.path.join(d, nombre)
        if os.path.isfile(ruta):
            previo = sys.dont_write_bytecode
            sys.dont_write_bytecode = True
            try:
                spec = importlib.util.spec_from_file_location("tds_export_" + nombre.replace("-", "_")[:-3], ruta)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                return mod
            finally:
                sys.dont_write_bytecode = previo
    return None


_MODS = {}


def _mod(nombre):
    if nombre not in _MODS:
        _MODS[nombre] = _cargar_shared(nombre)
    return _MODS[nombre]


def _aviso(texto):
    print(f"export-cases: aviso: {texto}", file=sys.stderr)


# Ruta de un home CUALQUIERA, de la máquina que sea, por su forma (nunca por el home de quien exporta):
# `C:\Users\<x>`, `C:/Users/<x>`, `/c/Users/<x>`, WSL `/mnt/c/Users/<x>`, UNC `\\<srv>\c$\Users\<x>`,
# `/Users/<x>` (incluidos los nombres cortos 8.3 `XXXXXX~1`), `/home/<x>` y `/root`, también con las barras
# dobles o cuádruples del escape JSON (`C:\\Users\\<x>`): cada tramo admite 1 o MÁS separadores
# seguidos (`C:///Users///<x>`). Puede ir tras `/`, `\`, `:` o `=` (`file:///…`, `\\?\C:\…`,
# `PATH=/opt:/home/<x>`), nunca en mitad de un nombre: `docs/home/x`, `http://w/x` o `\w` no casan. La
# forma MSYS `/c/Users/<x>` admite 1 o más barras delante de la unidad (`//c/Users/<x>`, que MSYS también
# lee como UNC del servidor `c`: ante la duda, privacidad) al empezar una racha que no sigue a `:`; tras
# `:`, una sola barra (`PATH=/opt:/c/Users/<x>`) o tres o más (`file:///c/…`, `file:////c/…`: host vacío,
# ruta local); exactamente dos tras `:` es una URL con host (`http://c/Users/x`) y no casa, como tras un
# host (`http://w/c/Users/x`). La cuenta llega hasta el siguiente separador de ruta y admite espacios,
# puntos, guiones, apóstrofos, `+` y `=` (`John Smith`, `O'Brien`, `bob+alice`); si no hay separador
# detrás, hasta el siguiente delimitador (comilla, coma, punto y coma, paréntesis, fin de línea…): ante
# la duda se tapa de más antes que dejar el nombre. Tiempo lineal también con entradas hostiles: una
# racha abierta de separadores solo sigue a un prefijo (unidad, `/mnt/c`, MSYS, UNC) o a `Users`/`home`,
# que se prueban una vez por racha; sin prefijo, la racha inicial va acotada ({1,2}) y la coincidencia
# empieza en sus últimos separadores, así que cualquier número de ellos delante queda cubierto.
_NO_CUENTA = r"\\/\"`<>|:*?;,()\[\]{}\t\n\r\f\v"
_COMPONENTE = rf"(?:[^{_NO_CUENTA}']|'(?=[^{_NO_CUENTA}'\s]))+"
_SEP_HOME = r"[\\/]+"
_HOME_RE = re.compile(
    r"(?<![\w.\-~])(?:"
    r"(?:(?:[A-Za-z]:|/mnt/[A-Za-z]|(?:(?<![/:])/+|(?<=:)/(?!/)|(?<=://)/+)[A-Za-z]"
    r"|[\\/]{2}[^\\/\s]+[\\/][A-Za-z]\$)" + _SEP_HOME
    + r"|[\\/]{1,2})(?:Users|Documents and Settings)" + _SEP_HOME + _COMPONENTE +
    r"|/home" + _SEP_HOME + _COMPONENTE +
    r"|/root(?![\w.\-~])"
    r")", re.I)


def _limpio(texto, raiz=None):
    """Redacta secretos (`redact.redactar`), anonimiza las rutas de home por su FORMA (`_HOME_RE` → `~`)
    y los correos (`redact.anonimizar` sin raíz, home ni usuario). El resultado depende solo del texto:
    ni la raíz del proyecto (`raiz` se acepta y no se usa: sustituir su literal haría que `/w`
    corrompiera `\\w` o `http://w/x`) ni el home o la cuenta de quien exporta."""
    red = _mod("redact.py")
    if red is None:
        raise SinRedaccion("no se encuentra agent-kits/shared/redact.py: no se exporta nada sin redactar")
    limpio, _, mensaje = red.revisar(texto)
    if mensaje:
        print(f"aviso: un texto se exporta recortado. {mensaje}", file=sys.stderr)
    return red.anonimizar(_HOME_RE.sub(red.ANON_HOME, limpio), None, None, "")


# Etiquetas de reparse que son un ENLACE (junction y enlace simbólico); un marcador de OneDrive u otra
# nube también es un reparse point y no es un enlace. `os.lstat().st_reparse_tag` existe en Windows
# desde Python 3.8 (`Path.is_junction` es 3.12+); fuera de Windows vale 0. Las constantes de `stat`
# solo existen en Windows: fuera, sus valores documentados (no se usan, porque la etiqueta vale 0).
_REPARSE_ENLACE = (getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003),
                   getattr(stat, "IO_REPARSE_TAG_SYMLINK", 0xA000000C))


def _es_enlace(ruta):
    if os.path.islink(ruta):
        return True
    try:
        return getattr(os.lstat(ruta), "st_reparse_tag", 0) in _REPARSE_ENLACE
    except (OSError, ValueError):
        return False


def _sin_enlaces(desde, *partes):
    """`desde/partes…` si NINGÚN componente bajo `desde` es un enlace o una junction; None si alguno lo es."""
    ruta = Path(desde)
    for parte in partes:
        ruta = ruta / parte
        if _es_enlace(ruta):
            return None
    return ruta


def _json(texto, donde):
    """`json.loads` que nunca lanza: None si la línea es ilegible; aviso si es por anidamiento."""
    try:
        return json.loads(texto)
    except RecursionError:
        _aviso(f"{donde}: JSON demasiado anidado, se salta")
    except (TypeError, ValueError):
        pass
    return None


# ------------------------------------------------------------------ ledger

def _iniciativas(root, solo=None):
    base = _sin_enlaces(root, "docs", "roadmap")
    if base is None:
        raise FileNotFoundError("docs/ o docs/roadmap/ es un enlace y no se sigue")
    if not base.is_dir():
        raise FileNotFoundError(f"no hay docs/roadmap/ en {str(base)!r}")
    lint = _mod("ledger-lint.py")
    for nombre in sorted(os.listdir(base)):
        m = _CARPETA_RE.match(nombre)
        if not m or (solo and m.group(1) != solo):
            continue
        ruta = _sin_enlaces(base, nombre, "tasks.md")
        if ruta is None or not ruta.is_file():
            continue
        with open(ruta, encoding="utf-8") as f:
            texto = f.read()
        if lint.estado_ledger(texto) == "completado":
            yield m.group(1), texto


def _veredictos(lint, secciones, tarea, root):
    out = []
    for s in secciones:
        if tarea not in lint.menciones(s):
            continue
        gaps = []
        for fila in s["filas"]:
            if tarea not in lint.tareas_de_fila(fila):
                continue
            estado = ("pendiente" if lint.gap_pendiente(fila)
                      else "rebatido" if lint.GAP_REBATIDO_RE.search(fila["correccion"]) else "corregido")
            gaps.append({"grado": _limpio(fila["grado"].strip("*_` "), root),
                         "gap": _limpio(fila["gap"], root)[:MAX_GAP], "estado": estado})
        out.append({"intento": s["intento"], "estado": lint.review_status(s), "gaps": gaps})
    return out


# ------------------------------------------------------------------ diff (referencia acotada)

def _tareas_del_asunto(asunto):
    """T-XX citadas en el asunto, con rangos `T-08..T-11` expandidos (formatos `T-XX (<slug>): …` y
    `feat(<slug>): … (T-41..T-44)`); el ancho de la primera fija el de las demás."""
    ids = set()
    for a, b in _TAREA_RE.findall(asunto):
        fin = int(b) if b and 0 <= int(b) - int(a) <= 50 else int(a)
        ids.update(f"T-{n:0{len(a)}d}" for n in range(int(a), fin + 1))
    return sorted(ids)


# Lista blanca: las cifras no dependen de NINGUNA configuración local. Del repositorio solo se leen sus
# OBJETOS: `git log` corre sobre una vista temporal (repositorio vacío propio con `GIT_OBJECT_DIRECTORY`
# apuntando a los objetos), así que ni su config (`core.bigFileThreshold`, `diff.ignoreSubmodules`,
# `color.ui`…), ni `.git/info/attributes`, ni refs `replace` ni injertos entran. Los atributos salen
# del árbol de HEAD (`--attr-source`, git 2.40+: lo versionado, no la copia de trabajo). El entorno no
# hereda ninguna variable `GIT_*` (`GIT_DIR`, `GIT_CONFIG_*`…), ni el idioma (`--shortstat` se traduce)
# ni `XDG_CONFIG_HOME`; sin config de sistema ni global, ni atributos de sistema o de usuario. Y opciones
# fijas: sin renombres (un renombre cuenta como borrado + alta), myers, sin diff ni textconv externos,
# submódulos siempre contados, sin color ni firmas, el umbral de binarios por defecto, sin
# `diff.relative`, con el commit raíz y la salida en UTF-8.
# Sin red ni comandos de la config local, tampoco en las llamadas sobre la raíz (que sí la leen): ninguna
# pela ni lee objetos (`rev-parse --verify HEAD` solo lee la ref; `^{commit}` se pela en la vista, que no
# tiene remoto); `GIT_NO_LAZY_FETCH=1` (2.45+) corta la descarga diferida de un clon parcial y
# `GIT_ALLOW_PROTOCOL=none` (existe desde mucho antes de 2.40) no permite ningún transporte, por encima de cualquier
# `protocol.*.allow` del repo, antes de lanzar `core.sshCommand`, `ext::` o un remote-helper;
# `core.fsmonitor=false` por línea de órdenes manda sobre la config del repo. Las llamadas sobre la raíz
# (`rev-parse --git-dir`, `--verify HEAD`, `--git-path objects`, `--show-object-format`,
# `--is-shallow-repository`) no leen el índice ni lanzan hooks, pager, editor ni credenciales.
_GIT_FIJO = ("--no-replace-objects", "-c", "core.quotepath=false", "-c", "i18n.logOutputEncoding=UTF-8",
             "-c", "log.showRoot=true", "-c", "diff.relative=false", "-c", f"core.attributesFile={os.devnull}",
             "-c", "core.bigFileThreshold=512m", "-c", "color.ui=never", "-c", "core.fsmonitor=false")
_LOG_FIJO = ("--no-merges", "--reverse", "--no-renames", "--diff-algorithm=myers", "--no-ext-diff",
             "--no-textconv", "--ignore-submodules=none", "--no-color", "--no-show-signature",
             "--format=%x1e%H%x1f%s", "--shortstat")
_ENV_GIT = {"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_ATTR_NOSYSTEM": "1",
            "GIT_NO_REPLACE_OBJECTS": "1", "GIT_TERMINAL_PROMPT": "0", "GIT_OPTIONAL_LOCKS": "0", "LC_ALL": "C",
            "GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": "none"}
SUPERFICIAL = "clon superficial: la historia está recortada y el diff saldría incompleto (git fetch --unshallow)"
OTRO_PROPIETARIO = ("repositorio de otro propietario (safe.directory): git no lo abre si no lo declaras seguro "
                    "(git config --global --add safe.directory <ruta>)")
PARCIAL = "clon parcial: faltan objetos y no se descargan (un clon completo o git fetch --refetch los trae)"
ANTIGUO = "git demasiado antiguo (requiere 2.40+)"
NO_RECONOCIBLE = "versión de git no reconocible (`git version` no dice mayor.menor)"
SIN_REPO = "sin repositorio git o sin commits"


def _entorno_git(**extra):
    fuera = ("GIT_", "LC_", "LANG")
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith(fuera) and k.upper() not in ("XDG_CONFIG_HOME", "LANGUAGE")}
    env.update(_ENV_GIT, **extra)
    return env


def _git(root, *args, env=None):
    return subprocess.run(["git", "-C", root, *_GIT_FIJO, *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=120, env=env or _entorno_git())


def _version_git():
    """(mayor, menor) de `git version`, o None si no se reconoce."""
    r = subprocess.run(["git", "version"], capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=120, env=_entorno_git())
    m = re.match(r"git version (\d+)\.(\d+)", r.stdout.strip())
    return (int(m[1]), int(m[2])) if m else None


def _verdadero(valor):
    """Booleano de git (`git_env_bool`): `true`/`yes`/`on` o un entero distinto de 0; ausente o vacío, falso."""
    v = (valor or "").strip().lower()
    if v in ("true", "yes", "on"):
        return True
    try:
        return int(v, 0) != 0
    except ValueError:
        return False


def _safe_directory():
    """Valores de `safe.directory` de la config de sistema y global del USUARIO (los ámbitos en que git la
    respeta; la de sistema no, si `GIT_CONFIG_NOSYSTEM` es verdadero), en ese orden. Es la ÚNICA clave que
    se lee de su config y solo decide si se abre un repositorio de otro propietario: el resto de su config
    sigue fuera de las cifras."""
    env = {k: v for k, v in os.environ.items() if k.upper() not in ("GIT_DIR", "GIT_WORK_TREE")}
    env["LC_ALL"] = "C"
    valores = []
    # con `GIT_CONFIG_NOSYSTEM` verdadero su git no lee la config de sistema: tampoco se lee aquí
    for ambito in ("--global",) if _verdadero(os.environ.get("GIT_CONFIG_NOSYSTEM")) else ("--system", "--global"):
        r = subprocess.run(["git", "config", "-z", "--includes", ambito, "--get-all", "safe.directory"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120, env=env)
        if r.returncode == 0:
            valores += r.stdout.split("\0")[:-1]
    return valores


def _seguro(root):
    """Opciones `-c safe.directory=…` para abrir `root`: ninguna si git lo abre (es de quien exporta);
    las del usuario si es de otro propietario y él lo declaró seguro; si no, el motivo."""
    if "dubious ownership" not in _git(root, "rev-parse", "--git-dir").stderr:
        return ()
    seguro = tuple(x for v in _safe_directory() for x in ("-c", f"safe.directory={v}"))
    if not seguro or "dubious ownership" in _git(root, *seguro, "rev-parse", "--git-dir").stderr:
        return OTRO_PROPIETARIO
    return seguro


def _log_en_vista(root, seguro=()):
    """`git log` de HEAD leyendo del repositorio solo sus objetos (ver la lista blanca de arriba).
    Devuelve el `CompletedProcess` del log, o el motivo VERDADERO si no se puede: sin repositorio o
    commits, git sin `--attr-source`, clon parcial (faltan objetos: la vista no tiene
    remoto, así que nada se descarga) u otro fallo del log."""
    head = _git(root, *seguro, "rev-parse", "--verify", "-q", "HEAD")     # solo la ref: no lee el objeto
    objetos = _git(root, *seguro, "rev-parse", "--path-format=absolute", "--git-path", "objects")
    formato = _git(root, *seguro, "rev-parse", "--show-object-format")
    if head.returncode or objetos.returncode or formato.returncode:
        return SIN_REPO
    ruta_objetos = objetos.stdout.strip()
    parcial = any(Path(ruta_objetos, "pack").glob("*.promisor"))
    vista = tempfile.mkdtemp(prefix="export-cases-git-")
    try:
        # `--template=` vacío: ni la plantilla compilada en git (p. ej. un `info/attributes`) entra en la vista
        if _git(vista, "init", "-q", "--bare", "--template=", f"--object-format={formato.stdout.strip()}",
                ".").returncode:
            return "no se pudo preparar la vista de git"
        env = _entorno_git(GIT_DIR=vista, GIT_OBJECT_DIRECTORY=ruta_objetos)
        pelado = _git(vista, "rev-parse", "--verify", "-q", head.stdout.strip() + "^{commit}", env=env)
        if pelado.returncode:
            return PARCIAL if parcial else SIN_REPO
        sha = pelado.stdout.strip()
        r = _git(vista, f"--attr-source={sha}", "log", *_LOG_FIJO, sha, env=env)
    finally:
        shutil.rmtree(vista, ignore_errors=True)
    if r.returncode == 0:
        return r
    if "attr-source" in r.stderr or "unknown option" in r.stderr:
        return ANTIGUO
    if parcial:
        return PARCIAL
    return "git log no pudo leer la historia de HEAD"


def _commits_git(root):
    """{(slug, T-XX): [commit, …]} en orden cronológico, o (None, motivo): sin git, git anterior a 2.40,
    repositorio de otro propietario sin `safe.directory`, clon superficial o parcial."""
    if _which("git") is None:
        return None, "sin git en esta máquina"
    try:
        version = _version_git()
        if version is None:
            return None, NO_RECONOCIBLE
        if version < (2, 40):
            return None, ANTIGUO
        seguro = _seguro(root)
        if isinstance(seguro, str):
            return None, seguro
        if _git(root, *seguro, "rev-parse", "--is-shallow-repository").stdout.strip() == "true":
            return None, SUPERFICIAL
        r = _log_en_vista(root, seguro)
    except (OSError, subprocess.SubprocessError) as e:
        return None, f"git no disponible ({type(e).__name__})"
    if isinstance(r, str):
        return None, r
    por_tarea = {}
    for trozo in r.stdout.split("\x1e")[1:]:
        cabeza, _sep, resto = trozo.partition("\n")
        sha, _sep, asunto = cabeza.partition("\x1f")
        m = _ASUNTO_RE.match(asunto)
        if not m:
            continue
        stat = {k: int(n) for n, k in _STAT_RE.findall(resto)}
        commit = {"sha": sha, "asunto": asunto, "ficheros": stat.get("file", 0),
                  "inserciones": stat.get("insertion", 0), "borrados": stat.get("deletion", 0)}
        for tarea in _tareas_del_asunto(asunto):
            por_tarea.setdefault((m.group("slug"), tarea), []).append(commit)
    return por_tarea, None


# ------------------------------------------------------------------ pasos (sin texto ni razonamiento)

def _paso(rol, tipo, herramienta=None):
    p = {"rol": rol, "tipo": tipo}
    if isinstance(herramienta, str):
        if herramienta:
            p["herramienta"] = herramienta
    elif herramienta is not None:
        p["herramienta"] = DESCONOCIDA      # un dict/lista lleva la entrada cruda: nunca se vuelca
    return p


def _pasos_claude(registro):
    msg = registro.get("message") if isinstance(registro.get("message"), dict) else {}
    tipo = registro.get("type")
    contenido = msg.get("content")
    if tipo not in ("user", "assistant"):
        return []
    if isinstance(contenido, str):
        return [_paso(tipo, "texto")]
    pasos = []
    for parte in contenido if isinstance(contenido, list) else ():
        t = parte.get("type") if isinstance(parte, dict) else None
        if t == "text":
            pasos.append(_paso(tipo, "texto"))
        elif t == "tool_use":
            pasos.append(_paso("assistant", "herramienta", parte.get("name")))
        elif t == "tool_result":
            pasos.append(_paso("tool", "resultado"))
        # thinking / redacted_thinking: razonamiento, nunca se exporta
    return pasos


_CODEX = {"function_call": "herramienta", "custom_tool_call": "herramienta",
          "function_call_output": "resultado", "custom_tool_call_output": "resultado"}


def _pasos_codex(registro):
    payload = registro.get("payload") if isinstance(registro.get("payload"), dict) else {}
    if registro.get("type") != "response_item":
        return []
    t = payload.get("type")
    if t == "message" and payload.get("role") in ("user", "assistant"):
        return [_paso(payload["role"], "texto")]
    if _CODEX.get(t) == "herramienta":
        return [_paso("assistant", "herramienta", payload.get("name"))]
    if _CODEX.get(t) == "resultado":
        return [_paso("tool", "resultado")]
    return []   # reasoning (razonamiento), developer/system (instrucciones) y eventos: fuera


def _pasos_opencode(tipo, data):
    if tipo == "user":
        return [_paso("user", "texto")]
    if tipo != "assistant":
        return []
    partes = data.get("content") if isinstance(data.get("content"), list) else None
    if partes is None:
        return [_paso("assistant", "texto")]
    pasos = []
    for parte in partes:
        t = parte.get("type") if isinstance(parte, dict) else None
        if t == "text":
            pasos.append(_paso("assistant", "texto"))
        elif t == "tool":
            pasos.append(_paso("assistant", "herramienta", parte.get("tool") or parte.get("name")))
        # reasoning: razonamiento, nunca se exporta
    return pasos


# ------------------------------------------------------------------ fuentes, una vez por ejecución

class _Ejecucion:
    """Estado de UNA ejecución: cada fuente se lista, se abre y se consulta una sola vez, y cada
    ventana solo filtra en memoria lo ya leído (el trabajo crece con ventanas + ficheros, no con
    su producto)."""

    def __init__(self, root):
        self.root = root
        self.meter = _mod("usage-meter.py")
        self.home = self.meter._user_home()
        self.proyecto = self.meter._project_path(root)
        self._ventanas = None
        self.estado_motivo = None          # por qué no hay ventanas cuando el estado existe y no se lee
        self._indices = {}
        self._filas = {}
        self._de_proyecto = {}

    # ---- ventanas medidas (`usage-state.json`, leído una vez)
    def ventanas(self, slug, tarea):
        if self._ventanas is None:
            self._ventanas = self._leer_ventanas()
        return self._ventanas.get((slug, tarea), [])

    def intervalos(self, runtime):
        """Ventanas de `runtime` fusionadas: ([inicios], [fines]) en ms, para filtrar con `bisect`."""
        fusion = []
        for ini, fin in sorted((round(w[2].timestamp() * 1000), round(w[3].timestamp() * 1000))
                               for v in (self._ventanas or {}).values() for w in v if w[1] == runtime):
            if fusion and ini <= fusion[-1][1]:
                fusion[-1][1] = max(fusion[-1][1], fin)
            else:
                fusion.append([ini, fin])
        return [a for a, _b in fusion], [b for _a, b in fusion]

    def _ilegible(self, motivo):
        self.estado_motivo = f".claude/usage-state.json ilegible ({motivo}): ninguna ventana medida se puede leer"
        _aviso(self.estado_motivo)
        return {}

    def _leer_ventanas(self):
        ruta = _sin_enlaces(self.root, ".claude", "usage-state.json")
        if ruta is None or not ruta.is_file():
            return {}
        try:
            with open(ruta, "rb") as f:
                estado = _json(f.read(), ".claude/usage-state.json")
        except OSError as e:
            return self._ilegible(type(e).__name__)
        if not isinstance(estado, dict):
            return self._ilegible("no es un objeto JSON legible")
        por_tarea = {}
        for clave, marca in sorted(estado.items()):
            m = _VENTANA_RE.match(clave) if isinstance(clave, str) else None
            if not m or not isinstance(marca, dict):
                continue
            inicio, fin = self.meter._parse_iso(marca.get("inicio")), self.meter._parse_iso(marca.get("ultimoCierre"))
            if inicio and fin:
                runtime = marca.get("runtime") if isinstance(marca.get("runtime"), str) else "claude"
                por_tarea.setdefault((m.group("slug"), m.group("tarea")), []).append(
                    (m.group("tarea") + (m.group("fix") or ""), runtime or "claude", inicio, fin))
        return {k: sorted(v, key=lambda w: (w[2], w[0])) for k, v in por_tarea.items()}

    def _indice(self, runtime, construir):
        if runtime not in self._indices:
            self._indices[runtime] = construir()
        return self._indices[runtime]

    # ---- filas de un fichero JSONL (memoizadas por ruta, ordenadas por instante)
    def filas(self, ruta, rel, extraer):
        """(tiempos, filas) del fichero, o el nombre del error si no se pudo leer (permiso, marcador de
        OneDrive sin descargar…): el fallo también se memoiza, una vez por ejecución."""
        if ruta not in self._filas:
            filas = []
            try:
                with open(ruta, "rb") as f:
                    for n, linea in enumerate(f):
                        reg = _json(linea, f"{rel}:{n + 1}")
                        ts = self.meter._parse_iso(reg.get("timestamp")) if isinstance(reg, dict) \
                            and isinstance(reg.get("timestamp"), str) else None
                        if ts is not None:
                            filas.extend((ts, rel, n, k, paso) for k, paso in enumerate(extraer(reg)))
            except OSError as e:
                self._filas[ruta] = type(e).__name__
            else:
                filas.sort(key=lambda f: f[:4])
                self._filas[ruta] = ([f[0] for f in filas], filas)
        return self._filas[ruta]

    def pasos_en(self, ficheros, inicio, fin, extraer, errores=()):
        """(pasos en [inicio, fin], errores de lectura) de los ficheros cuya última escritura no es
        anterior a `inicio` (los demás no pueden tener pasos de la ventana y no se abren)."""
        filas, errores = [], list(errores)
        for ruta, rel, mtime in ficheros:
            if mtime < inicio.timestamp():
                continue
            leido = self.filas(ruta, rel, extraer)
            if isinstance(leido, str):
                errores.append(leido)
                continue
            tiempos, todas = leido
            filas.extend(todas[bisect.bisect_left(tiempos, inicio):bisect.bisect_right(tiempos, fin)])
        return [f[-1] for f in sorted(filas, key=lambda f: f[:4])], errores

    def de_proyecto_codex(self, ruta, rel):
        """True/False si la cabecera del rollout es (o no) del proyecto; el nombre del error si no se lee."""
        if ruta not in self._de_proyecto:
            try:
                with open(ruta, "rb") as f:
                    primero = _json(f.readline(), rel)
            except OSError as e:
                self._de_proyecto[ruta] = type(e).__name__
            else:
                self._de_proyecto[ruta] = isinstance(primero, dict) and primero.get("type") == "session_meta" \
                    and isinstance(primero.get("payload"), dict) \
                    and self.meter._project_path(primero["payload"].get("cwd")) == self.proyecto
        return self._de_proyecto[ruta]


def _ficheros(base, filtro):
    """[(ruta, rel, mtime)] de los ficheros bajo `base` (un solo recorrido), sin enlaces, por `rel`."""
    out = []
    for dirpath, dirnames, nombres in os.walk(base, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if not _es_enlace(os.path.join(dirpath, d)))
        for nombre in nombres:
            ruta = os.path.join(dirpath, nombre)
            if filtro(nombre, ruta) and not _es_enlace(ruta):
                try:
                    out.append((ruta, os.path.relpath(ruta, base).replace("\\", "/"), os.stat(ruta).st_mtime))
                except OSError:
                    continue
    return sorted(out, key=lambda f: f[1])


def _store(ej, runtime, *final):
    """Carpeta del runtime sin enlaces desde el home (o desde la variable que la sustituye)."""
    store = ej.meter._native_store(runtime)
    if store is None:
        return None
    desde = ej.home if ej.home is not None and store.is_relative_to(ej.home) else store.parent
    return _sin_enlaces(desde, *store.relative_to(desde).parts, *final)


def leer_claude(ej, inicio, fin):
    """Pasos de Claude Code en [inicio, fin], o None si la carpeta del proyecto no existe."""
    def construir():
        if ej.home is None:
            return None
        base = _sin_enlaces(ej.home, ".claude", "projects", ej.meter._encode_cwd(ej.root))
        if base is None or not base.is_dir():
            return None
        return _ficheros(base, lambda nombre, _ruta: nombre.endswith(".jsonl"))
    ficheros = ej._indice("claude", construir)
    return None if ficheros is None else ej.pasos_en(ficheros, inicio, fin, _pasos_claude)


def leer_codex(ej, inicio, fin):
    def construir():
        store = _store(ej, "codex")
        if store is None or not store.is_dir():
            return None
        out = []
        for dia in ej.meter._codex_days(store):
            if any(_es_enlace(d) for d in (dia, dia.parent, dia.parent.parent)):
                continue
            for ruta in sorted(dia.iterdir()):
                if ruta.suffix == ".jsonl" and not _es_enlace(ruta) and ruta.is_file():
                    try:
                        out.append((str(ruta), ruta.relative_to(store).as_posix(), ruta.stat().st_mtime))
                    except OSError:
                        continue
        return out
    ficheros = ej._indice("codex", construir)
    if ficheros is None:
        return None
    # poda por fecha ANTES de abrir la cabecera; la cabecera de cada rollout se lee una vez por ejecución
    propios, errores = [], []
    for f in ficheros:
        if f[2] < inicio.timestamp():
            continue
        es = ej.de_proyecto_codex(f[0], f[1])
        if isinstance(es, str):
            errores.append(es)          # cabecera ilegible: no se sabe de qué proyecto es
        elif es:
            propios.append(f)
    return ej.pasos_en(propios, inicio, fin, _pasos_codex, errores)


def leer_opencode(ej, inicio, fin):
    def construir():
        db = _store(ej, "opencode", "opencode.db")
        if db is None or not db.is_file():
            return None
        inicios, fines = ej.intervalos("opencode")
        mensajes = []
        try:
            with closing(sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True, timeout=0.25)) as con:
                con.create_function("project_path", 1, ej.meter._project_path)
                cursor = con.execute("""
                    SELECT json_extract(m.data, '$.time.created') AS t, m.type, m.data
                    FROM session_v2 AS s JOIN session_message AS m ON m.session_id = s.id
                    WHERE project_path(s.directory) = ?
                    ORDER BY t, m.rowid
                """, (ej.proyecto,))
                # se itera el cursor (nunca `fetchall` del proyecto entero) y solo se decodifica lo que
                # cae en alguna ventana medida de OpenCode: la memoria crece con las ventanas, no con la base
                for n, (t, tipo, data) in enumerate(cursor):
                    if not isinstance(t, (int, float)) or isinstance(t, bool):
                        continue
                    i = bisect.bisect_right(inicios, t) - 1
                    if i < 0 or t > fines[i]:
                        continue
                    data = _json(data, f"opencode.db mensaje {n + 1}")
                    mensajes.append((t, _pasos_opencode(tipo, data if isinstance(data, dict) else {})))
        except sqlite3.Error:
            return None
        return [m[0] for m in mensajes], mensajes
    indice = ej._indice("opencode", construir)
    if indice is None:
        return None
    tiempos, mensajes = indice
    desde = bisect.bisect_left(tiempos, round(inicio.timestamp() * 1000))
    hasta = bisect.bisect_right(tiempos, round(fin.timestamp() * 1000))
    return [p for _t, pasos in mensajes[desde:hasta] for p in pasos], []


LECTORES = {"claude": leer_claude, "codex": leer_codex, "opencode": leer_opencode}


def _ilegibles(errores):
    n = len(errores)
    return (f"{n} {'transcripción ilegible' if n == 1 else 'transcripciones ilegibles'} "
            f"({', '.join(sorted(set(errores)))}: permiso o marcador de nube sin descargar)")


def _trayectoria(ej, slug, tarea, limpio):
    ventanas = ej.ventanas(slug, tarea)
    if not ventanas:
        return None, ej.estado_motivo or "sin ventana medida en .claude/usage-state.json"
    out = []
    for clave, runtime, inicio, fin in ventanas:
        entrada = {"ventana": limpio(clave), "runtime": limpio(runtime)}
        lector = LECTORES.get(runtime)
        try:
            leido = lector(ej, inicio, fin) if lector else None
        except OSError as e:        # carpeta del runtime sin permiso (otra cuenta, HOME ajeno): degrada
            leido = ([], [type(e).__name__])
        if lector is None:
            entrada["pasos"], entrada["motivo"] = None, f"runtime sin lector ({entrada['runtime']})"
        elif leido is None:
            entrada["pasos"], entrada["motivo"] = None, f"{SIN_FUENTE} ({entrada['runtime']})"
        else:
            pasos, errores = leido
            entrada["pasos"] = [dict(p, herramienta=limpio(p["herramienta"])[:MAX_HERRAMIENTA])
                                if p.get("herramienta", DESCONOCIDA) != DESCONOCIDA else p for p in pasos]
            if errores:
                entrada["motivo"] = _ilegibles(errores)
                if not pasos:
                    entrada["pasos"] = None
            elif not pasos:
                entrada["motivo"] = SIN_ENTRADAS
        out.append(entrada)
    if all(e["pasos"] is None for e in out):
        return None, "; ".join(sorted({e["motivo"] for e in out}))
    faltan = sum("motivo" in e for e in out)
    return out, (f"{faltan} de {len(out)} ventanas incompletas o sin pasos (ver el `motivo` de cada una)"
                 if faltan else None)


# ------------------------------------------------------------------ casos

def _sha(valor):
    return hashlib.sha256(json.dumps(valor, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def _hash(caso):
    return _sha({k: v for k, v in caso.items() if k not in _FUERA_DEL_HASH})


def _validacion(caso, e, limpio):
    """Gold vigente mientras lo VERSIONADO no cambie (`content_hash`). La trayectoria va aparte: si su
    hash no coincide con el `trayectoria_hash` aprobado (o falta alguno de los dos), el caso sigue
    `approved` y lo dice con `trayectoria: "no revisada"` (decisión del usuario, 2026-12-05)."""
    if not e or e["content_hash"] != caso["content_hash"]:
        return {"status": "pending"}
    v = {"status": "approved", "approved_by": limpio(e["approved_by"]), "approved_at": limpio(e["approved_at"])}
    if caso["trayectoria_hash"] is None or e.get("trayectoria_hash") != caso["trayectoria_hash"]:
        v["trayectoria"] = "no revisada"
    return v


def leer_gold(ruta):
    """{case_id: entrada} de `gold.jsonl`; las líneas mal formadas se ignoran (no aprueban nada).
    `trayectoria_hash` es opcional: uno que no es texto cuenta como ausente."""
    gold = {}
    with open(ruta, "rb") as f:
        for n, linea in enumerate(f):
            e = _json(linea, f"gold.jsonl:{n + 1}")
            if isinstance(e, dict) and all(isinstance(e.get(k), str) and e.get(k)
                                           for k in ("case_id", "content_hash", "approved_by", "approved_at")):
                if not isinstance(e.get("trayectoria_hash"), str):
                    e.pop("trayectoria_hash", None)
                gold[e["case_id"]] = e
    return gold


def casos(root, gold=None, iniciativa=None):
    root = os.path.abspath(root)
    lint = _mod("ledger-lint.py")
    if lint is None or _mod("usage-meter.py") is None:
        raise FileNotFoundError("faltan ledger-lint.py o usage-meter.py en agent-kits/shared/")
    _limpio("", root)                       # fallo cerrado antes de leer nada si falta redact.py
    cache = {}

    def limpio(texto):
        if texto not in cache:
            cache[texto] = _limpio(texto, root)
        return cache[texto]
    aprobados = leer_gold(gold) if gold else {}
    commits, diff_motivo = _commits_git(root)
    ej = _Ejecucion(root)
    out = []
    for slug, texto in _iniciativas(root, iniciativa):
        parsed = lint.parse_ledger(texto)
        bloques = lint.bloques_de_tarea(texto)
        secciones = lint.secciones_revision(texto)
        for t in parsed["tareas"]:
            if t["estado"] != "completado":
                continue
            m = _ARCHIVOS_RE.search(bloques.get(t["id"], ""))
            caso = {
                "case_id": f"{slug}/{t['id']}", "iniciativa": slug, "tarea": t["id"],
                "titulo": _limpio(t["titulo"], root),
                "request": _limpio(t["descripcion"] or "", root),
                "brief": {"criterios": [_limpio(c, root) for c in t["criterios"]],
                          "archivos": _limpio(m.group(1).strip(), root) if m else None,
                          "verificacion": [_limpio(v, root) for v in t["verificacion_items"]]},
                "veredictos": _veredictos(lint, secciones, t["id"], root),
            }
            if commits is None:
                caso["diff"], caso["diff_motivo"] = None, diff_motivo
            else:
                lista = commits.get((slug, t["id"]), [])
                caso["diff"] = {"commits": [dict(c, asunto=_limpio(c["asunto"], root)) for c in lista[:MAX_COMMITS]]}
                if len(lista) > MAX_COMMITS:
                    caso["diff"]["commits_omitidos"] = len(lista) - MAX_COMMITS
            caso["trayectoria"], caso["trayectoria_motivo"] = _trayectoria(ej, slug, t["id"], limpio)
            caso["trayectoria_hash"] = None if caso["trayectoria"] is None else _sha(caso["trayectoria"])
            caso["content_hash"] = _hash(caso)
            caso["validation"] = _validacion(caso, aprobados.get(caso["case_id"]), limpio)
            out.append(caso)
    return out


def _escribir_exclusivo(out, datos):
    """Escribe `datos` en un temporal del MISMO directorio y crea `out` en exclusiva al final
    (`os.link`, atómico: FileExistsError si alguien lo creó entretanto). Sin enlaces duros, copia en
    creación exclusiva. Solo borra lo que creó: el temporal siempre y, en la copia, el destino a medias."""
    out = os.path.abspath(out)
    tmp = os.path.join(os.path.dirname(out), f".{os.path.basename(out)}.{secrets.token_hex(6)}.tmp")
    creado = False
    try:
        with open(tmp, "xb") as f:
            creado = True
            f.write(datos)
        try:
            os.link(tmp, out)
        except FileExistsError:
            raise
        except (OSError, NotImplementedError, AttributeError):      # sistema de ficheros sin enlaces duros
            propio = False
            try:
                with open(out, "xb") as f:
                    propio = True
                    f.write(datos)
            except BaseException:
                if propio:
                    os.unlink(out)
                raise
    finally:
        if creado:
            try:
                os.unlink(tmp)
            except FileNotFoundError:
                pass


def exportar(root, out, gold=None, iniciativa=None):
    """Escribe el JSONL en `out` creado en EXCLUSIVA (FileExistsError si existe). Devuelve el resumen."""
    lista = casos(root, gold=gold, iniciativa=iniciativa)
    datos = "".join(json.dumps(c, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n"
                    for c in lista).encode("utf-8")
    _escribir_exclusivo(out, datos)
    return {"casos": len(lista), "gold": sum(c["validation"]["status"] == "approved" for c in lista),
            "sin_trayectoria": sum(c["trayectoria"] is None for c in lista)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--out", required=True, help="fichero JSONL de salida (se crea; nunca se sobrescribe)")
    ap.add_argument("--project-root", default=".", help="raíz del proyecto (default: cwd)")
    ap.add_argument("--gold", help="gold.jsonl con las aprobaciones humanas (opcional)")
    ap.add_argument("--iniciativa", help="solo esta iniciativa (slug)")
    args = ap.parse_args(argv)
    existe = f"export-cases: el destino ya existe y no se sobrescribe: {ascii(args.out)}"
    if os.path.lexists(args.out):
        print(existe, file=sys.stderr)
        return 1
    if args.gold and not os.path.isfile(args.gold):
        print(f"export-cases: no se puede leer el fichero gold {ascii(args.gold)}", file=sys.stderr)
        return 2
    try:
        resumen = exportar(args.project_root, args.out, gold=args.gold, iniciativa=args.iniciativa)
    except FileExistsError:
        print(existe, file=sys.stderr)
        return 1
    except (SinRedaccion, FileNotFoundError, OSError, UnicodeDecodeError) as e:
        print(f"export-cases: {e}", file=sys.stderr)
        return 2
    except Exception as e:  # noqa: BLE001 — exit 1 es SOLO «el destino ya existe»: cualquier otro fallo es de entrada (2), sin traceback
        print(f"export-cases: error de entrada ({type(e).__name__}): {e}", file=sys.stderr)
        return 2
    print(json.dumps(dict(resumen, destino=os.path.basename(args.out)), ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
