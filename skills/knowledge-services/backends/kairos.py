"""Adaptador Kairos para el contrato de knowledge-services."""

import importlib.util
import ipaddress
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from hashlib import sha256
from itertools import count
from pathlib import Path
from threading import Lock
from time import monotonic
from types import SimpleNamespace
from urllib.parse import urlsplit
from uuid import NAMESPACE_URL, UUID, uuid4, uuid5


# Consolas y tuberías de Windows pueden arrancar con una codificación local.
for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001 — stream sin reconfigure, ya leído o None

_CAPACIDADES = (
    ("lectura", ("capture_policy", "search", "details", "context")),
    ("publicaci\u00f3n", ("publish_document", "document_status")),
    ("revocaci\u00f3n", ("revoke_document",)),
    ("reconciliaci\u00f3n", ("document_manifest", "event_status")),
    ("captura", ("capture_policy", "remember", "event_status")),
)
_MAX_CLAVE_BYTES = 4096
_TIPOS = {"DECISION": "adr", "GOTCHA": "gotcha", "PATTERN": "gotcha", "LESSON": "leccion"}
_MARCADOR = "[REDACTADO]"
_APROBADO = "docs/knowledge/approved/"
_RECIBOS = "docs/knowledge/candidates/.curation/receipts"
_SHA256 = re.compile(r"[0-9a-f]{64}")
_MAX_APROBADO = 1024 * 1024
_MAX_RECIBO = 16 * 1024
_MAX_RECIBOS = 16_384
_MAX_CACHE_DOCUMENTAL = 12 * 1024 * 1024
_LECTURAS_VERIFICACION = 8
_PLAZO_DRENAJE_DOCUMENTAL_MS = 40_000
_MAX_REGISTROS_DOCUMENTALES = 50
_REAPROBAR = "Vuelve a aprobar la entrada con knowledge-curator"
_SIN_RECIBO = ("La entrada sigue en local sin recibo válido. Si es anterior a los recibos, recertifícala con "
               "`knowledge-curation.py recertify {id}`; si se editó tras aprobarla, " + _REAPROBAR[0].lower() + _REAPROBAR[1:])
_RECONSTRUIR = "Ejecuta knowledge-sync.py --backend <id> --rebuild"
_IGUALDAD_PARCIAL = "Igualdad parcial por source_sha256 (solo content)"
_ADOPCION = "revocar_sin_atribucion"
_SEMANTICA_OFF = ("embeddings_disabled", "no_vectors")
_SEMANTICA_NO_DISPONIBLE = ("timeout", "provider_error", "store_error")
_RESUMEN_SESION = "session-summary.v1"
_OBSERVACION = "observation.v1"
_HITOS = {"tarea": ("note", "change"), "veredicto": ("note", "decision"),
          "decision": ("note", "decision"), "retro": ("learning", "discovery")}
_LIMITES_HECHO = {"subject": 300, "predicate": 200, "object": 2000, "evidence_quote": 4000}
_FECHAS_HECHO = ("valid_from", "valid_until")
# Predicados cerrados y versionados de las relaciones de los hitos (CA-70 de Kairos); sin negociacion de version.
_VERSION_PREDICADOS = 1
_PREDICADOS_HECHO = ("tiene_tarea", "toca", "pertenece_a", "tiene_artefacto", "se_apoya_en", "afecta_a")
_MAX_HECHOS = 30
_ENCABEZADO_RELACIONES = "\n\nRelaciones:\n"
_RUTA_ABSOLUTA = re.compile(r"^[ \t]*(?:[A-Za-z]:[\\/]|[\\/]|~)")   # absoluta, de red o del home: nunca sale del repo
# Perfil RFC 3339 del servidor: también admite minutos sin segundos, coma y offset compacto.
_FECHA_RFC3339 = re.compile(
    r"(?P<dia>[0-9]{4}-[0-9]{2}-[0-9]{2})[Tt ](?P<hora>[0-9]{2}:[0-9]{2})"
    r"(?::(?P<segundos>[0-9]{2})(?:[.,](?P<fraccion>[0-9]+))?)?"
    r"(?P<zona>[Zz]|[+-](?:[01][0-9]|2[0-3]):?[0-5][0-9])"
)


class _PlazoDocumental(TimeoutError):
    pass


def _comprobar_plazo(fin):
    if monotonic() >= fin:
        raise _PlazoDocumental("Plazo agotado. Vuelve a ejecutar la comprobación")


@contextmanager
def _informar_plazo_documental(resultado, *, campo="detalle"):
    """Informa del vencimiento después de devolver a la cola cualquier sobre reclamado."""
    try:
        yield
    except _PlazoDocumental as error:
        resultado["estado"] = "incompleto"
        resultado[campo] = (str(error) if campo == "no_verificado"
                            else "Plazo documental agotado. Vuelve a ejecutar la operación para reanudarla")


# --- kairos-mem: detección y negociación del contrato (CLI v1 de kairos-mem) ---
# Sin ficheros de clave en la configuración, todo lo que va a Kairos lo hace kairos-mem y el adaptador no lee
# credenciales: del install.json solo toma la ruta del binario. Con `read_key_file` o `write_key_file` sigue el
# modo con claves `mp_` (ver `_modo_mem`).
_RE_VERSION = re.compile(r"[0-9]{1,4}(?:\.[0-9]{1,4}){0,3}(?:[-+][0-9A-Za-z.-]{1,32})?")
_RE_CONTRATO = re.compile(r"[0-9]{1,3}")
_MEM_CLI = "1"
_MEM_MEMORIA = "1"
_MEM_PLAZO_S = 10
_MEM_INSTALAR = ("instala kairos-mem: /plugin marketplace add daycry/kairos-mem y /plugin install kairos-mem "
                 "(en Codex u OpenCode, instala el plugin kairos-mem); también puedes fijar KAIROS_MEM_BIN")


_MEM_REPARAR = ("Actualiza kairos-mem o reinstálalo; si ya lo está, configura KAIROS_MEM_BIN con la ruta absoluta de su .mjs "
                "y comprueba que `node --version` responde")


class KairosMemError(RuntimeError):
    """kairos-mem falta o su contrato no es compatible. `remedio` es lo que se propone hacer, sin datos ajenos."""

    def __init__(self, mensaje, remedio=_MEM_REPARAR):
        super().__init__(mensaje)
        self.remedio = remedio


class _EntregaFrenada(ValueError):
    """No se puede entregar con la configuración actual; `codigo` es una clave de `_CAUSAS_ENTREGA`."""

    def __init__(self, codigo, mensaje):
        super().__init__(mensaje)
        self.codigo = codigo


def _frenada(error):
    """El resultado para el motor de entrega de un error de configuración."""
    return {"status": "configuracion", "causa": str(error), "codigo": getattr(error, "codigo", "configuracion")}


def _cargar_detector():
    ruta = Path(__file__).resolve().parents[3] / "agent-kits" / "shared" / "captura-delegada.py"
    spec = importlib.util.spec_from_file_location("captura_delegada", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


_detector = _cargar_detector()


def _delegada(cfg):
    """El aviso del plugin que captura la sesión en este proyecto según la configuración: solo para mostrarlo."""
    proveedor = _detector.delegada(cfg.get("_root"), cfg.get("_runtime"))
    return proveedor and proveedor["aviso"]


_PLAZO_CONSULTA_S = 5


@lru_cache(maxsize=4)
def _consultas(raiz):
    return _detector.Consultas(raiz)


def _capturada_fuera(session_id, fecha, cfg):
    """Por qué no se envía la sesión (la tiene otro plugin), o None. Pregunta una vez por sesión y ejecución."""
    plazo_s = min(_PLAZO_CONSULTA_S, cfg.get("_deadline_at", float("inf")) - monotonic())
    return _consultas(str(Path(cfg.get("_root", ".")).resolve())).motivo(session_id, fecha, plazo_s)


def _clase_nombre(nombre, recortar):
    """Clase de un NOMBRE de fichero: "node" (.mjs/.cjs/.js), "directo" (.exe o sin extensión), "shim" (.cmd/.bat) o None.

    Con `recortar` se quitan antes los espacios y puntos finales, que Windows ignora."""
    if recortar:
        nombre = nombre.rstrip(" .")
    extension = os.path.splitext(nombre)[1].lower()
    if extension in (".mjs", ".cjs", ".js"):
        return "node"
    if extension in (".cmd", ".bat"):
        return "shim"
    return "directo" if extension in ("", ".exe") else None


def _clase_ejecutable(ruta):
    return _clase_nombre(str(ruta).replace("\\", "/").rsplit("/", 1)[-1], True)


def _abreviar_hogar(texto):
    """Sustituye el directorio personal por `~` en lo que se muestra (CWE-200): salud, `/doctor`, `--check` y la causa de
    un dead-letter. Misma función que la del `/doctor` (`redact.anonimizar`): separador o fin tras el hogar, barra final
    normalizada, mayúsculas en Windows y forma corta 8.3."""
    hogares = sorted({h for h in (os.environ.get("USERPROFILE"), os.environ.get("HOME"), str(Path.home()))
                      if h and len(h.strip(" /\\")) > 3})
    if not hogares:
        return str(texto)
    modulo = _motor_entrega()._cargar_compartido("redact")
    return modulo.anonimizar(str(texto), None, modulo.hogares_con_alias(hogares), "")


_ORIGENES = {"env": "KAIROS_MEM_BIN", "path": "PATH", "install": "install.json"}
_MOTIVOS = {
    "dotdot": "la ruta original contiene componentes `..` (se rechazan antes de normalizar)",
    "no_existe": "no existe",
    "no_resoluble": "ruta no resoluble (enlace roto, bucle de enlaces o sin acceso)",
    "no_fichero": "no es un fichero",
    "extension": "su extensión no está permitida (solo `.mjs`, `.cjs`, `.js`, `.exe` o sin extensión)",
    "nombre": ("su nombre no se puede lanzar tal cual (acaba en punto, espacio o separador, o su extensión cambia "
               "al resolverse el enlace)"),
}


def _inspeccionar(ruta):
    """(lanzar, real, clase, motivo): clasifica sobre la ruta RESUELTA y lanza la ORIGINAL normalizada.

    Se resuelve de forma estricta y se clasifica el nombre final resuelto; la ruta que se lanza es la original (así
    los lanzadores que eligen el programa por su nombre de invocación, como Volta o snap, siguen funcionando), pero
    solo si su propio nombre, sin quitarle nada, clasifica igual y no acaba en punto, espacio o separador:
    `kairos-mem.cmd\\.` se rechaza. `motivo` es None si se puede lanzar."""
    original = str(ruta)
    if ".." in re.split(r"[\\/]", original):
        return None, None, None, "dotdot"
    # Windows ignora un separador, punto o espacio final, pero que `lexists` lo acepte depende del volumen.
    existente = original.rstrip(" ./\\") if os.name == "nt" else original
    if not os.path.lexists(existente):
        return None, None, None, "no_existe"
    try:
        real = Path(existente).resolve(strict=True)
        if not real.is_file():
            return None, str(real), None, "no_fichero"
    except (OSError, RuntimeError, ValueError):
        return None, None, None, "no_resoluble"
    clase = _clase_nombre(real.name, True)
    if clase is None:
        return None, str(real), None, "extension"
    propio = original.replace("\\", "/").rsplit("/", 1)[-1]
    if original[-1:] in (" ", ".", "/", "\\") or _clase_nombre(propio, False) != clase:
        return None, str(real), clase, "nombre"
    return os.path.normpath(original), str(real), clase, None


def _nodo_resuelto(nodo):
    """Ruta (la original normalizada) de un `node` absoluto y lanzable de forma directa; None si no sirve."""
    if not isinstance(nodo, str) or not Path(nodo).is_absolute():
        return None
    lanzar, _, clase, motivo = _inspeccionar(nodo)
    return lanzar if motivo is None and clase == "directo" else None


_REMEDIO_MJS = "configura KAIROS_MEM_BIN con la ruta absoluta del .mjs de kairos-mem"


def _mjs_del_shim(ruta):
    """El `.mjs` real de un shim `.cmd`/`.bat` de npm, sin ejecutar el shim; None si no se puede resolver.

    Busca `node_modules/@daycry/kairos-mem` junto al shim, lee su `bin` y exige que quede dentro del paquete."""
    try:
        paquete = (Path(ruta).parent / "node_modules" / "@daycry" / "kairos-mem").resolve(strict=True)
        try:
            bin_ = json.loads((paquete / "package.json").read_text(encoding="utf-8")).get("bin")
        except (OSError, ValueError, AttributeError):
            bin_ = None
        if isinstance(bin_, dict):
            bin_ = bin_.get("kairos-mem")
        if bin_ is not None and not isinstance(bin_, str):
            return None
        candidato = (paquete / (bin_ or "bin/kairos-mem.mjs")).resolve(strict=True)
        candidato.relative_to(paquete)
    except (OSError, ValueError, RuntimeError):
        return None
    return str(candidato) if candidato.is_file() and _clase_nombre(candidato.name, True) == "node" else None


def _mjs_del_enlace(ruta, real):
    """El `.mjs` al que apunta el enlace sin extensión que `npm i -g` deja en Linux y macOS; None si no es ese caso.

    Solo vale si el enlace se llama `kairos-mem` y su destino está dentro de un paquete `@daycry/kairos-mem`."""
    if Path(ruta).name != "kairos-mem" or _clase_nombre(Path(real).name, True) != "node":
        return None
    try:
        paquete = json.loads((Path(real).parent.parent / "package.json").read_text(encoding="utf-8"))
        return real if paquete["name"] == "@daycry/kairos-mem" else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _candidato_mem(ruta, origen, nodo=None):
    """((hallado | None), (motivo | None)): un `.cmd`/`.bat` nunca se lanza, se sustituye por su `.mjs`.

    Sin motivo y sin hallado es que la ruta no existe (lo normal al recorrer el PATH)."""
    lanzar, real, clase, motivo = _inspeccionar(ruta)
    if motivo == "no_existe":
        return None, None
    nombre = f"el candidato de {_ORIGENES.get(origen, origen)} ({_abreviar_hogar(ruta)})"
    if motivo == "nombre" and (del_enlace := _mjs_del_enlace(ruta, real)):
        lanzar, motivo = del_enlace, None
    if motivo is not None:
        return None, f"{nombre}: {_MOTIVOS[motivo]}"
    if clase == "shim":
        lanzar = _mjs_del_shim(real)
        if lanzar is None:
            return None, f"{nombre}: shim `.cmd` o `.bat` sin el `.mjs` de kairos-mem resoluble junto a él"
    hallado = {"ruta": lanzar, "origen": origen}
    if nodo:
        hallado["nodo"] = nodo
    return hallado, None


def localizar_kairos_mem(env=None, home=None, diagnostico=None):
    """`KAIROS_MEM_BIN` → PATH → `bin` de `~/.kairos/install.json`; devuelve {ruta, origen[, nodo]} o None.

    `KAIROS_MEM_BIN` no cae al resto (si no sirve, error con el remedio); un candidato del PATH o de `install.json`
    que existe pero no se puede usar se descarta y se pasa al siguiente, y el motivo queda en `diagnostico`."""
    diagnostico = [] if diagnostico is None else diagnostico
    env = os.environ if env is None else env
    explicita = env.get("KAIROS_MEM_BIN")
    if explicita:
        if not Path(explicita).is_absolute():
            raise KairosMemError("KAIROS_MEM_BIN debe ser una ruta absoluta; " + _REMEDIO_MJS)
        hallado, motivo = _candidato_mem(explicita, "env")
        if hallado:
            return hallado
        if motivo is None:
            diagnostico.append(f"KAIROS_MEM_BIN apunta a {_abreviar_hogar(explicita)}, que no existe")
            return None
        raise KairosMemError(f"KAIROS_MEM_BIN no se puede usar: {motivo}; {_REMEDIO_MJS}")
    if os.name == "nt":
        extensiones = [e.lower() for e in (env.get("PATHEXT") or ".COM;.EXE;.BAT;.CMD").split(";") if e]
        nombres = ["kairos-mem" + e for e in extensiones]
    else:
        nombres = ["kairos-mem"]
    for carpeta in (env.get("PATH") or env.get("Path") or "").split(os.pathsep):
        # Una entrada vacía o relativa del PATH es el directorio actual: nunca se ejecuta nada desde ahí.
        for nombre in nombres if carpeta and Path(carpeta).is_absolute() else ():
            hallado, motivo = _candidato_mem(Path(carpeta) / nombre, "path")
            if hallado:
                return hallado
            if motivo:
                diagnostico.append(f"se descartó {motivo}")
    try:
        base = Path(home) if home is not None else Path.home() / ".kairos"
        registro = json.loads((base / "install.json").read_text(encoding="utf-8"))
        binario, nodo = registro.get("bin"), registro.get("node")
    except (OSError, ValueError, AttributeError):
        return None
    if isinstance(binario, str) and Path(binario).is_absolute():
        hallado, motivo = _candidato_mem(binario, "install", _nodo_resuelto(nodo))
        if hallado:
            return hallado
        if motivo:
            diagnostico.append(f"se descartó {motivo}")
    return None


def _resolver_node(env):
    """Busca `node` solo en directorios absolutos del PATH (nunca en el directorio actual, CWE-427) y lo devuelve
    por su ruta original normalizada, la misma que se lanza."""
    path = env.get("PATH") or env.get("Path") or os.environ.get("PATH") or ""
    nombres = ["node.exe"] if os.name == "nt" else ["node"]
    for carpeta in path.split(os.pathsep):
        if not carpeta or not Path(carpeta).is_absolute():
            continue
        for nombre in nombres:
            lanzar, real, clase, motivo = _inspeccionar(Path(carpeta) / nombre)
            if motivo is None and clase == "directo" and os.access(real, os.X_OK):
                return lanzar
    return None


def _ruta_taskkill():
    """`taskkill.exe` por su ruta absoluta de System32: nunca se resuelve desde el directorio actual (CWE-427)."""
    ruta = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "taskkill.exe")
    return ruta if os.path.isabs(ruta) and os.path.isfile(ruta) else None


def _matar_arbol(proceso):
    """Mata el proceso y sus descendientes: un `node` nieto mantiene las tuberías heredadas."""
    try:
        if os.name == "nt":
            taskkill = _ruta_taskkill()
            if taskkill:
                subprocess.run([taskkill, "/T", "/F", "/PID", str(proceso.pid)], capture_output=True,
                               stdin=subprocess.DEVNULL, timeout=10)
        else:
            import signal
            os.killpg(proceso.pid, signal.SIGKILL)
    except (OSError, subprocess.SubprocessError):
        pass
    try:
        proceso.kill()
    except OSError:
        pass


def _entorno_del_hijo(env):
    """Copia de `env` (None: el del proceso) cuyo PATH solo tiene carpetas absolutas, para el proceso que se lanza.

    Es la regla que otros scripts del plugin aplican a su propio entorno al arrancar; cargar un adaptador no puede
    tocarlo. En Windows las variables no distinguen mayúsculas, pero las claves de un dict sí: queda una sola."""
    hijo = dict(os.environ if env is None else env)
    marca, en_windows = "NoDefaultCurrentDirectoryInExePath", os.name == "nt"
    propias = {n: [hijo.pop(k) for k in sorted(hijo) if (k.upper() == n.upper() if en_windows else k == n)]
               for n in ("PATH", marca)}
    path = next(filter(None, propias["PATH"]), "" if propias["PATH"] else os.defpath)
    entradas = (e.strip('"') if en_windows else e for e in path.split(os.pathsep))
    hijo.update({marca: "1", "PATH": os.pathsep.join(d for d in entradas if os.path.isabs(d)) or os.sep})
    return hijo


def _lanzar_con_plazo(orden, entrada, env, plazo_s):
    """ÚNICO lanzador de kairos-mem: sin shell, por ruta absoluta, grupo propio y plazo duro que mata el árbol entero.

    Devuelve (código, stdout) o None si venció el plazo; OSError si no se pudo arrancar."""
    if not os.path.isabs(orden[0]):
        raise OSError("el programa no es una ruta absoluta")
    opciones = {"stdin": subprocess.PIPE if entrada is not None else subprocess.DEVNULL,
                "stdout": subprocess.PIPE, "stderr": subprocess.PIPE, "env": _entorno_del_hijo(env)}
    if os.name == "nt":
        opciones["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
    else:
        opciones["start_new_session"] = True
    proceso = subprocess.Popen(orden, **opciones)
    try:
        salida, _ = proceso.communicate(entrada, timeout=max(plazo_s, 0.001))
    except subprocess.TimeoutExpired:
        _matar_arbol(proceso)
        try:
            proceso.communicate(timeout=2)
        except (subprocess.TimeoutExpired, OSError, ValueError):
            # No se cierran las tuberías a mano: en Windows `close()` espera al hilo lector, que sigue bloqueado hasta
            # el EOF, y se colgaría. Muerto el árbol, el EOF llega solo y el recolector las libera.
            pass
        return None
    return proceso.returncode, salida


def _lanzador_kairos_mem(ruta, env, nodo=None):
    """Un `.mjs`, `.cjs` o `.js` se lanza con Node; un `.exe` o un fichero sin extensión, tal cual. Nunca un `.cmd`/`.bat`.

    Se lanza la ruta original normalizada, no el destino de un enlace (véase `_inspeccionar`)."""
    lanzar, _, clase, motivo = _inspeccionar(ruta)
    if motivo is not None or clase not in ("node", "directo"):
        causa = _MOTIVOS.get(motivo, "es un shim `.cmd` o `.bat`, que no se ejecuta")
        raise KairosMemError(f"kairos-mem no se lanza: {_abreviar_hogar(ruta)}: {causa}; {_REMEDIO_MJS}")
    if clase == "node":
        nodo = _nodo_resuelto(nodo) or _resolver_node(env)
        if not nodo:
            raise KairosMemError("kairos-mem es un script de Node y no se encontró `node` en el PATH; "
                                 "instala Node.js 18 o superior")
        return [nodo, lanzar]
    return [lanzar]


_NADA = type(None)
_CAMPOS_STATUS = {"logged_in": bool, "resource": (str, _NADA), "project_id": (str, _NADA), "scopes": list,
                  "expires_at": (str, _NADA), "capture": bool, "kind": (str, _NADA), "permissions": (list, _NADA),
                  "features": (dict, _NADA), "checked_at": (str, _NADA)}   # obligatorios en status.schema.json


def estado_de_sesion(raiz, session_id, instante=None, *, plazo_s):
    """`{"capturada": True | False | None, "captura": bool}` según `kairos-mem status`, sin red (nunca `--online`).

    None si no hay CLI, no contesta a tiempo, sale con error (64 en una versión anterior) o su respuesta no cumple el
    contrato CLI v1."""
    fin, env = monotonic() + plazo_s, dict(os.environ)
    try:
        hallado = localizar_kairos_mem(env)
        if hallado is None:
            return None
        orden = _lanzador_kairos_mem(hallado["ruta"], env, hallado.get("nodo"))
        orden += ["status", "--json", "--root", str(raiz), "--session-id", session_id]
        orden += ["--session-at", instante] if instante else []
        plazo = fin - monotonic()
        hecho = _lanzar_con_plazo(orden, None, env, plazo) if plazo > 0 else None
        if hecho is None or hecho[0] != 0:
            return None
        datos = json.loads(hecho[1].decode("utf-8"))
    except (KairosMemError, OSError, ValueError, RecursionError):
        return None
    if not isinstance(datos, dict) or not all(isinstance(datos.get(campo, ...), tipo)
                                              for campo, tipo in _CAMPOS_STATUS.items()):
        return None
    capturada = datos.get("session_captured")
    return {"capturada": capturada, "captura": datos["capture"]} if isinstance(capturada, (bool, _NADA)) else None


def negociar_kairos_mem(env=None, home=None, *, deadline_at=None):
    """Localiza kairos-mem y negocia `version --json`; lanza KairosMemError con el remedio si no sirve.

    Sin `contracts.memory` compatible la memoria de sesión queda no disponible con un aviso (no bloquea)."""
    env = dict(os.environ if env is None else env)
    diagnostico = []
    hallado = localizar_kairos_mem(env, home, diagnostico)
    if hallado is None:
        raise KairosMemError("kairos-mem no está disponible: " + _MEM_INSTALAR
                             + ("; " + "; ".join(diagnostico) if diagnostico else ""), _MEM_INSTALAR)
    plazo = _MEM_PLAZO_S if deadline_at is None else min(_MEM_PLAZO_S, deadline_at - time.monotonic())
    sin_respuesta = "kairos-mem no respondió a `version --json` ({}); reinstálalo o actualiza kairos-mem"
    if plazo <= 0:
        raise KairosMemError(sin_respuesta.format("plazo agotado"))
    try:
        lanzador = _lanzador_kairos_mem(hallado["ruta"], env, hallado.get("nodo"))
        hecho = _lanzar_con_plazo(lanzador + ["version", "--json"], None, env, plazo)
        if hecho is None:
            raise KairosMemError(sin_respuesta.format("plazo agotado"))
        codigo, salida = hecho
        datos = json.loads(salida.decode("utf-8", errors="replace"))
    except (OSError, ValueError) as exc:
        raise KairosMemError(sin_respuesta.format(type(exc).__name__)) from None
    if codigo != 0 or not isinstance(datos, dict):
        raise KairosMemError(f"`kairos-mem version --json` salió con código {codigo}; "
                             "reinstálalo o actualiza kairos-mem")
    contratos = datos.get("contracts") if isinstance(datos.get("contracts"), dict) else {}
    cli = contratos.get("cli", datos.get("contract"))
    if not isinstance(cli, str) or not _RE_CONTRATO.fullmatch(cli):
        raise KairosMemError("kairos-mem declara un contrato de CLI no válido: actualiza kairos-mem")
    if cli != _MEM_CLI:
        raise KairosMemError(f"kairos-mem usa el contrato de CLI {cli!r} y este plugin entiende {_MEM_CLI!r}: "
                             "actualiza kairos-mem (o este plugin)")
    memoria = contratos.get("memory")
    memoria_invalida = memoria is not None and not (isinstance(memoria, str) and _RE_CONTRATO.fullmatch(memoria))
    memoria = None if memoria_invalida else memoria
    version = datos.get("version")
    version_no_valida = version is not None and not (isinstance(version, str) and _RE_VERSION.fullmatch(version))
    version = None if version_no_valida else version
    avisos = []
    if memoria != _MEM_MEMORIA:
        avisos.append("La memoria de sesión no está disponible: kairos-mem no declara un contracts.memory "
                      f"{'válido y ' if memoria_invalida else ''}compatible ({_MEM_MEMORIA!r}); actualiza kairos-mem. "
                      "El resto del adaptador sigue funcionando")
    return {"ruta": lanzador[-1], "nodo": lanzador[0] if len(lanzador) == 2 else None,
            "origen": hallado["origen"], "version": version, "version_no_valida": version_no_valida,
            "cli": cli, "memory": memoria, "contratos": {"cli": cli, "memory": memoria} if memoria else {"cli": cli},
            "memoria_sesion": memoria == _MEM_MEMORIA, "avisos": avisos}


# --- Llamadas con `kairos-mem call` y traducción de sus códigos de salida (CLI v1) ---
# El token nunca entra en este proceso: no se usa `kairos-mem token`, no se leen ficheros de credenciales
# y no se importa el cliente MCP propio. Lo que no se puede enviar se queda en la cola con su remedio.
_LIMITE_CUERPO = 262_144
_PLAZO_LECTURA_MS = 5_000
_PLAZO_ESCRITURA_MS = 40_000
_LOGIN = "Ejecuta `kairos-mem login`"
_LOGIN_ESCRITURA = "Ejecuta `kairos-mem login --scope write`"
_CODIGOS_MEM = {2: "not_logged_in", 3: "expired", 4: "resource_mismatch", 5: "transient",
                6: "insufficient_scope", 7: "rejected", 8: "uncertain", 64: "usage"}
# Lo que se propone ejecutar lleva marcadores, nunca valores: la configuración y el enlace vienen con el repositorio, y el
# resto lo dicen el servidor o kairos-mem. Los valores van aparte, como dato (`_datos_enlace`).
_SETUP = "`kairos-mem setup --url <URL de Kairos> --project <proyecto>`"
_ENLAZAR = f"Ejecuta {_SETUP}, revisa la vista previa y repite con `--yes`"
_REVISAR_ENLACE = f"Revisa el enlace en `.kairos/project.json`. Si no es el tuyo, ejecuta {_SETUP} y repite con `--yes`"
_DESPUES_LOGIN = ". Después, `kairos-mem login`"
_DEFINITIVOS_MEM = {"not_logged_in": (_LOGIN, "No hay sesión de Kairos para este proyecto"),
                    "expired": (_LOGIN, "La sesión de Kairos caducó o fue revocada"),
                    "insufficient_scope": (_LOGIN_ESCRITURA, "El acceso de kairos-mem no permite esta operación"),
                    "resource_mismatch": (_REVISAR_ENLACE,
                                          "El proyecto o la instancia no coinciden con el enlace de kairos-mem; no se "
                                          "envió nada"),
                    "usage": ("Comprueba que `.kairos/project.json` es válido y que KAIROS_MEM_TOKEN y KAIROS_MEM_RESOURCE "
                              "están las dos o ninguna; `kairos-mem status --json` da el motivo",
                              "kairos-mem no aceptó la petición (salida 64)")}
_LLAMADA_RECHAZADA = ("Actualiza kairos-mem y custom-agents: sus versiones no se entienden",
                      "kairos-mem no aceptó esta llamada (salida 64), aunque el enlace y la credencial son válidos")
# código guardado en la cola → (motivo, remedio). Un código que no está aquí es una causa no reconocida.
_CAUSAS_ENTREGA = {
    **{codigo: (motivo, remedio) for codigo, (remedio, motivo) in _DEFINITIVOS_MEM.items()},
    "call_rejected": (_LLAMADA_RECHAZADA[1], _LLAMADA_RECHAZADA[0]),
    "instancia_distinta": ("kairos-mem está enlazado a otra instancia de la configurada en `base_url`; no se envió nada",
                           _REVISAR_ENLACE),
    "instancia_no_autorizada": ("La configuración no autoriza la instancia enlazada; no se envió nada",
                                "Si confías en ella, usa HTTPS y activa `allow_remote` en `taxonomy.json`"),
    "kairos_mem": ("kairos-mem no está listo", _MEM_REPARAR),
    "acceso": ("Kairos no aceptó el acceso al proyecto",
               "Comprueba con `/doctor` el proyecto, la clave de escritura y `base_url`"),
    "configuracion": ("La configuración de la entrega no es válida", "Comprueba con `/doctor` la configuración del backend"),
}
_CAUSA_DESCONOCIDA = ("Causa no reconocida", "Vuelve a sincronizar para conocer la causa actual")
_URL_LITERAL = re.compile(r"https?://[A-Za-z0-9.:\[\]_/-]+")
_SERVER_CODE = re.compile(r"[a-z]+(?:_[a-z]+){0,5}")                 # forbidden, not_found, validation_error...


def _instancia(url):
    """La URL sin `/mcp`, barra final, mayúsculas ni puerto por defecto, y con un solo nombre para el equipo local.

    Solo sirve para comparar: no decide a dónde se puede salir (`_validar_url`). None si no es HTTP(S)."""
    try:
        partes = urlsplit(url)
        puerto, host = partes.port, partes.hostname
    except (AttributeError, TypeError, ValueError):
        return None
    if partes.scheme not in ("http", "https") or not host:
        return None
    puerto = "" if puerto in (None, 80 if partes.scheme == "http" else 443) else f":{puerto}"
    host = "localhost" if host in ("127.0.0.1", "::1") else f"[{host}]" if ":" in host else host
    return f"{partes.scheme}://{host}{puerto}{partes.path.rstrip('/').removesuffix('/mcp').rstrip('/')}"


# Tramo largo que parece una clave y no un nombre: 12 caracteres con alguna cifra o 24 seguidos.
_OPACO = re.compile(r"(?=[A-Za-z]*[0-9])[A-Za-z0-9]{12,}|[A-Za-z0-9]{24,}")


def _mostrable(texto):
    """True si lo que dijo otro programa puede repetirse en un mensaje: ni parece una clave ni la redacción lo toca."""
    return not _OPACO.search(texto) and _motor_entrega()._cargar_compartido("redact").redactar(texto) == texto


_OCULTO = "otro, que no se muestra (consúltalo con `kairos-mem status --json`)"


def _como_dato(url, proyecto=None):
    """Un servidor, con su proyecto si se da, para enseñarlo; `_OCULTO` si no se puede repetir tal cual."""
    try:
        if not isinstance(url, str) or len(url) > 200 or not _URL_LITERAL.fullmatch(url):
            raise ValueError
        if proyecto is not None:
            _validar_proyecto(proyecto)
    except ValueError:
        return _OCULTO
    texto = url.rstrip("/").removesuffix("/mcp") + (f" (proyecto {proyecto})" if proyecto is not None else "")
    return texto if _mostrable(texto) else _OCULTO


def _datos_enlace(cfg, datos=None):
    """Los servidores que no coinciden: el del enlace, el configurado y el de la credencial del entorno, si la hay."""
    datos, partes = datos or {}, []
    if datos.get("resource") or datos.get("project_id"):
        partes.append(f"Enlace: {_como_dato(datos.get('resource'), datos.get('project_id'))}")
    pedido = (_como_dato(cfg["base_url"], cfg["project_id"]) if cfg.get("base_url")
              else f"proyecto {cfg['project_id']}")
    partes.append(f"configuración: {pedido}")
    if os.environ.get("KAIROS_MEM_TOKEN") and os.environ.get("KAIROS_MEM_RESOURCE"):
        partes.append(f"credencial del entorno: {_como_dato(os.environ['KAIROS_MEM_RESOURCE'])}")
    texto = "; ".join(partes)
    return texto[0].upper() + texto[1:]


def _puede_escribir(cfg):
    """Con kairos-mem escribe la propia CLI (no hay clave de escritura local); con claves, solo si hay `write_key_file`."""
    return _modo_mem(cfg) or bool(cfg.get("write_key_file"))


def _modo_mem(cfg):
    """Sin ficheros de clave en la configuración, todo va por kairos-mem (no hay modo heredado nuevo)."""
    return isinstance(cfg, dict) and "read_key_file" not in cfg and "write_key_file" not in cfg


@lru_cache(maxsize=1)
def _reglas_errores_herramienta():
    ruta = Path(__file__).resolve().parent / "kairos_assets" / "errores.json"
    return tuple(json.loads(ruta.read_text(encoding="utf-8"))["rules"])


def _fallo_mem(error, estado, causa, **extra):
    return {"untrusted": True, "error": error, "status": estado, "causa": causa, **extra}


def _entero_o_none(valor, minimo, maximo):
    return valor if type(valor) is int and minimo <= valor <= maximo else None


def _codigo_servidor(detalle):
    """`server_code` del error si es un código simple; uno que parece un secreto no sale."""
    codigo = detalle.get("server_code")
    if not isinstance(codigo, str) or not _SERVER_CODE.fullmatch(codigo):
        return None
    return codigo if _motor_entrega()._cargar_compartido("redact").redactar(codigo) == codigo else None


def _traducir_error_mem(salida, datos, escritura):
    codigo = _CODIGOS_MEM.get(salida)
    detalle = datos.get("error") if isinstance(datos, dict) and isinstance(datos.get("error"), dict) else {}
    if codigo is None or detalle.get("code") not in (None, codigo):
        codigo = detalle.get("code") if detalle.get("code") in _CODIGOS_MEM.values() else None
    if codigo is None and salida == 64:
        codigo = "usage"
    if codigo in _DEFINITIVOS_MEM:
        remedio, motivo = _DEFINITIVOS_MEM[codigo]
        return _fallo_mem(codigo, "configuracion", f"{motivo}. {remedio}", remedio=remedio)
    http = _entero_o_none(detalle.get("http_status"), 100, 599)
    servidor = _codigo_servidor(detalle)
    extra = {**({"http_status": http} if http else {}), **({"server_code": servidor} if servidor else {})}
    if codigo == "transient":
        espera = detalle.get("retry_after")
        if type(espera) in (int, float) and 0 <= espera < float("inf"):
            extra["retry_after"] = min(86_400, max(1, int(-(-espera // 1))))
        return _fallo_mem(codigo, "transitorio", "Kairos no está disponible ahora; se reintentará", **extra)
    if codigo == "rejected":
        partes = ", ".join(x for x in ((f"HTTP {http}" if http else None), servidor) if x)
        return _fallo_mem(codigo, "permanente",
                          f"Kairos rechazó la entrada ({partes or 'sin detalle'}). Corrige el contenido o comprueba que el "
                          "acceso llega al proyecto", **extra)
    if codigo == "uncertain":
        return _fallo_mem(codigo, "incierto", "La escritura se cortó tras enviarse; se concilia con event_status")
    # Salida desconocida o sin JSON: una escritura nunca se descarta; una lectura se puede repetir.
    return _fallo_mem("transport_error", "incierto" if escritura else "transitorio",
                      f"kairos-mem terminó con un código inesperado ({salida})")


def _traducir_resultado_mem(resultado):
    if not isinstance(resultado, dict) or type(resultado.get("isError", False)) is not bool:
        return _fallo_mem("invalid_response", "transitorio", "Respuesta de kairos-mem no válida")
    if not resultado.get("isError"):
        return {"untrusted": True, "result": resultado, "http_status": 200}
    fallo = _fallo_mem("tool_error", "permanente", "La herramienta de Kairos devolvió un error", http_status=200)
    contenido = resultado.get("content")
    if isinstance(contenido, list) and len(contenido) == 1 and isinstance(contenido[0], dict) \
            and isinstance(contenido[0].get("text"), str) and len(contenido[0]["text"]) <= 4096:
        texto = contenido[0]["text"]
        fallo["message"] = texto
        for regla in _reglas_errores_herramienta():
            coincide = re.fullmatch(regla["pattern"], texto)
            if coincide:
                fallo["status"] = regla["status"]
                espera = coincide.groupdict().get("retry_after")
                if espera:
                    fallo["retry_after"] = int(espera)
                break
    return fallo


class ClienteKairosMem:
    """Misma interfaz que el cliente MCP (`call_tool`), pero ejecutando `kairos-mem call` sin shell."""

    # El plazo lo impone kairos-mem con --timeout-ms; esto solo protege de un proceso que no responde.
    holgura_s = 10

    def __init__(self, raiz, proyecto, *, plazo_lectura_ms=_PLAZO_LECTURA_MS, plazo_escritura_ms=_PLAZO_ESCRITURA_MS,
                 deadline_at=None, binario=None, base_url=None):
        self._pedido = {"project_id": proyecto, "base_url": base_url}   # solo para nombrarlo al explicar un fallo
        self._binario = binario  # {ruta, nodo} ya resueltos y negociados: no se vuelve a localizar sin renegociar
        self._raiz, self._proyecto = str(raiz), proyecto
        self._plazos = (plazo_lectura_ms, plazo_escritura_ms)
        self._deadline_at = deadline_at

    def _plazo_ms(self, ms):
        """El plazo de la llamada, recortado al plazo total de la lectura; None si ya venció."""
        if self._deadline_at is None:
            return ms
        restante = (self._deadline_at - time.monotonic()) * 1000
        return None if restante < 1 else int(min(ms, restante))

    def _ejecutar(self, argumentos, entrada, ms, escritura, *, plazo_propio=True, sin_credencial=False):
        """`plazo_propio`: la orden recibe --timeout-ms. Si no, el proceso no puede pasar del plazo total.

        `sin_credencial`: sin la del entorno, que hace fallar a `status` si es de otro servidor."""
        env = dict(os.environ)
        if sin_credencial:
            env.pop("KAIROS_MEM_TOKEN", None)
            env.pop("KAIROS_MEM_RESOURCE", None)
        hallado = self._binario or localizar_kairos_mem(env)
        if hallado is None:
            raise KairosMemError("kairos-mem no está disponible: " + _MEM_INSTALAR, _MEM_INSTALAR)
        ms = self._plazo_ms(ms)
        if ms is None:
            return _fallo_mem("timeout", "incierto" if escritura else "transitorio", "El plazo total ya venció")
        orden = _lanzador_kairos_mem(hallado["ruta"], env, hallado.get("nodo")) + argumentos(ms)
        plazo_s = ms / 1000 + self.holgura_s
        if not plazo_propio and self._deadline_at is not None:
            plazo_s = min(plazo_s, self._deadline_at - time.monotonic())
        try:
            hecho = _lanzar_con_plazo(orden, entrada, env, plazo_s)
        except OSError:
            raise KairosMemError("No se pudo ejecutar kairos-mem; reinstálalo o comprueba KAIROS_MEM_BIN") from None
        if hecho is None:
            return _fallo_mem("timeout", "incierto" if escritura else "transitorio", "kairos-mem excedió el plazo")
        codigo, salida = hecho
        try:
            datos = json.loads(salida.decode("utf-8", errors="replace"))
        except (ValueError, RecursionError):
            datos = None
        return codigo, datos

    def call_tool(self, nombre, argumentos, *, write=False):
        ms = self._plazos[1 if write else 0]
        try:
            cuerpo = json.dumps(argumentos, ensure_ascii=False, allow_nan=False).encode("utf-8")
        except (TypeError, ValueError, RecursionError):
            return _fallo_mem("invalid_request", "permanente", "La solicitud no es JSON válido")
        resultado = self._ejecutar(lambda plazo: ["call", nombre, "--json", "--root", self._raiz, "--project",
                                                  self._proyecto, "--timeout-ms", str(plazo)], cuerpo, ms, write)
        if isinstance(resultado, dict):
            return resultado
        salida, datos = resultado
        if salida == 0:
            return _traducir_resultado_mem(datos)
        return self._precisar(_traducir_error_mem(salida, datos, write))

    def _precisar(self, fallo):
        """Las salidas 4 y 64 no dicen la causa: `status`, sin red, da el enlace actual o descarta que sea el entorno."""
        if fallo["error"] not in ("resource_mismatch", "usage"):
            return fallo
        estado = self.status(online=False)
        if fallo["error"] == "resource_mismatch":
            return estado if estado.get("error") == "resource_mismatch" else self._con_enlace(estado.get("datos"))
        if "datos" not in estado:
            return fallo
        remedio, motivo = _LLAMADA_RECHAZADA
        return _fallo_mem("usage", "configuracion", f"{motivo}. {remedio}", remedio=remedio, solo_registro=True)

    def _con_enlace(self, datos):
        """La salida 4 con los servidores que no coinciden, como dato: nunca dice de cambiar la credencial de destino."""
        fallo, quienes = _traducir_error_mem(4, None, False), _datos_enlace(self._pedido, datos)
        return {**fallo, "detalle": quienes, "causa": f"{fallo['causa']}. {quienes}"}

    def initialize(self):
        """Sin sesión MCP que abrir: el primer error real llega con la llamada."""
        return {"untrusted": True, "result": {}}

    def status(self, *, online=True):
        """`kairos-mem status --json [--online]`: {"datos": {...}} o el mismo error traducido.

        Sin `online` no usa la red: los permisos son los de la última consulta, o null si nunca la hubo."""
        respuesta = self._status(online)
        if respuesta.get("error") == "resource_mismatch":
            return self._con_enlace(self._status(False, sin_credencial=True).get("datos"))
        return respuesta

    def _status(self, online, **opciones):
        orden = ["status", "--json", *(["--online"] if online else []), "--root", self._raiz]
        resultado = self._ejecutar(lambda plazo: orden, None, self._plazos[0], False, plazo_propio=False, **opciones)
        if isinstance(resultado, dict):
            return resultado
        salida, datos = resultado
        if salida == 0 and isinstance(datos, dict):
            return {"datos": datos}
        return _traducir_error_mem(salida, datos, False) if salida else _fallo_mem(
            "invalid_response", "transitorio", "Respuesta de status no válida")


_NEGOCIADOS = {}


def _negociado_en_arranque(deadline_at=None):
    """Negocia el contrato una vez por binario; sin kairos-mem o con otro contrato, lanza KairosMemError."""
    hallado = localizar_kairos_mem()
    if hallado is None:
        raise KairosMemError("kairos-mem no está disponible: " + _MEM_INSTALAR, _MEM_INSTALAR)
    try:
        firma = (hallado["ruta"], Path(hallado["ruta"]).stat().st_mtime_ns)
    except OSError:
        firma = (hallado["ruta"], None)
    if firma not in _NEGOCIADOS:
        _NEGOCIADOS[firma] = negociar_kairos_mem(deadline_at=deadline_at)
    return _NEGOCIADOS[firma]


def _cliente_kairos_mem(cfg, *, negociar=True, deadline_at=None, binario=None):
    proyecto = cfg.get("project_id")
    _validar_proyecto(proyecto)
    limite = deadline_at if deadline_at is not None else cfg.get("_deadline_at")
    if negociar:
        negociado = _negociado_en_arranque(limite)
        binario = {"ruta": negociado["ruta"], "nodo": negociado.get("nodo")}
    lectura = cfg.get("timeout_ms", _PLAZO_LECTURA_MS)
    escritura = cfg.get("write_timeout_ms", _PLAZO_ESCRITURA_MS)
    if any(type(ms) not in (int, float) or not 0 < ms < float("inf") for ms in (lectura, escritura)):
        raise ValueError("`timeout_ms` y `write_timeout_ms` deben ser plazos positivos")
    return ClienteKairosMem(Path(cfg.get("_root", ".")).resolve(), proyecto,
                            plazo_lectura_ms=int(min(lectura, _PLAZO_LECTURA_MS)),
                            plazo_escritura_ms=int(min(escritura, _PLAZO_ESCRITURA_MS)),
                            deadline_at=limite, binario=binario,
                            base_url=cfg.get("base_url"))


@lru_cache(maxsize=1)
def _recursos_mcp():
    directorio = Path(__file__).resolve().parent
    cliente = directorio.parents[2] / "agent-kits" / "shared" / "mcp-client.py"
    spec = importlib.util.spec_from_file_location("knowledge_services_mcp_client", cliente)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    with (directorio / "kairos_assets" / "errores.json").open(encoding="utf-8") as archivo:
        reglas = json.load(archivo)["rules"]
    return modulo, reglas


@lru_cache(maxsize=1)
def _motor_entrega():
    ruta = Path(__file__).resolve().with_name("_delivery.py")
    spec = importlib.util.spec_from_file_location("knowledge_services_delivery", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _cola_documental(raiz, cfg):
    return _cola_destino(raiz, cfg, "documental")


def _cola_episodica(raiz, cfg):
    return _cola_destino(raiz, cfg, "episodica")


def _cola_destino(raiz, cfg, canal):
    base = cfg.get("base_url", "").rstrip("/")
    destino = sha256(base.encode("utf-8")).hexdigest()[:20]
    nombre = f"proyecto-{cfg['project_id']}-{destino}"
    return raiz / ".claude" / "knowledge-services" / "_delivery" / "kairos" / canal / nombre


def _mensaje_mcp(clave, herramienta, argumentos):
    # Fuera del rango de IDs secuenciales del cliente y estable tras un reintento.
    rpc_id = 2 ** 48 + int(_motor_entrega()._hash(clave)[:12], 16)
    return {"jsonrpc": "2.0", "id": rpc_id, "method": "tools/call",
            "params": {"name": herramienta, "arguments": argumentos}}


@lru_cache(maxsize=1)
def _tabla_documental():
    ruta = Path(__file__).with_name("kairos_assets") / "document-status.json"
    return json.loads(ruta.read_text(encoding="utf-8"))


def _acl_windows_privada(ruta):
    import ctypes as c
    from ctypes import wintypes as w

    class Acl(c.Structure):
        _fields_ = [("revision", w.BYTE), ("reservado", w.BYTE), ("tamano", w.WORD),
                    ("entradas", w.WORD), ("reservado2", w.WORD)]

    class Ace(c.Structure):
        _fields_ = [("tipo", w.BYTE), ("flags", w.BYTE), ("tamano", w.WORD), ("mascara", w.DWORD)]

    api = c.WinDLL("advapi32", use_last_error=True)
    puntero = c.POINTER(c.c_void_p)
    descriptor_de = api.GetNamedSecurityInfoW
    descriptor_de.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, puntero, puntero, puntero, puntero, puntero]
    descriptor_de.restype = w.DWORD
    entrada_de = api.GetAce
    entrada_de.argtypes = [c.c_void_p, w.DWORD, puntero]
    entrada_de.restype = w.BOOL
    sid_conocido = api.IsWellKnownSid
    sid_conocido.argtypes = [c.c_void_p, c.c_int]
    sid_conocido.restype = w.BOOL
    mismo_sid = api.EqualSid
    mismo_sid.argtypes = [c.c_void_p, c.c_void_p]
    mismo_sid.restype = w.BOOL
    liberar = c.WinDLL("kernel32").LocalFree
    liberar.argtypes = [c.c_void_p]
    liberar.restype = c.c_void_p

    propietario, acl, descriptor = c.c_void_p(), c.c_void_p(), c.c_void_p()
    # SE_FILE_OBJECT, OWNER_SECURITY_INFORMATION | DACL_SECURITY_INFORMATION.
    error = descriptor_de(str(ruta), 1, 5, c.byref(propietario), None, c.byref(acl), None, c.byref(descriptor))
    if error:
        raise c.WinError(error)
    try:
        if not propietario or not acl:  # DACL nula: cualquiera tiene acceso.
            return False
        permisos_privados = (
            0x80000000 | 0x40000000 | 0x10000000  # GENERIC_READ, GENERIC_WRITE, GENERIC_ALL
            | 0x0001 | 0x0002 | 0x0004  # FILE_READ_DATA, FILE_WRITE_DATA, FILE_APPEND_DATA
            | 0x0010 | 0x0100  # FILE_WRITE_EA, FILE_WRITE_ATTRIBUTES
            | 0x00010000 | 0x00040000 | 0x00080000  # DELETE, WRITE_DAC, WRITE_OWNER
        )
        # WinLocalSystemSid, WinBuiltinAdministratorsSid y WinCreatorOwnerRightsSid.
        sids_privados = (22, 26, 71)
        for indice in range(Acl.from_address(acl.value).entradas):
            entrada = c.c_void_p()
            if not entrada_de(acl, indice, c.byref(entrada)):
                raise c.WinError(c.get_last_error())
            ace = Ace.from_address(entrada.value)
            # ACCESS_ALLOWED ordinaria, de objeto o callback. Ignora INHERIT_ONLY.
            if ace.tipo not in (0, 5, 9, 11) or ace.flags & 0x08:
                continue
            if not ace.mascara & permisos_privados:
                continue
            sid = entrada.value + c.sizeof(Ace)
            if ace.tipo in (5, 11):
                flags = w.DWORD.from_address(sid).value
                sid += c.sizeof(w.DWORD) + 16 * (flags & 3).bit_count()
            if not (mismo_sid(sid, propietario) or any(sid_conocido(sid, tipo) for tipo in sids_privados)):
                return False
        return True
    finally:
        liberar(descriptor)


def _ruta_clave(cfg, campo, raiz):
    valor = cfg.get(campo)
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"`{campo}` debe indicar un fichero de clave")
    try:
        ruta = raiz / Path(valor).expanduser()
        if ".." in ruta.parts or ruta.is_relative_to(raiz) or ruta.drive.startswith("\\\\"):
            raise ValueError
        ruta = ruta.resolve(strict=True)
        if ruta.is_relative_to(raiz):
            raise ValueError
        datos = ruta.stat()
        if not stat.S_ISREG(datos.st_mode) or datos.st_nlink > 1:
            raise ValueError
        if os.name == "posix" and datos.st_mode & 0o077:
            raise ValueError
        if os.name == "nt" and not _acl_windows_privada(ruta):
            raise ValueError
    except (OSError, RuntimeError, ValueError):
        raise ValueError(f"`{campo}` debe ser un fichero privado con una clave, fuera del proyecto") from None
    return ruta


def _leer_clave(cfg, campo, raiz):
    ruta = _ruta_clave(cfg, campo, raiz)
    try:
        with ruta.open("rb") as archivo:
            datos = archivo.read(_MAX_CLAVE_BYTES + 1)
        clave = datos.strip()
        if len(datos) > _MAX_CLAVE_BYTES or not re.fullmatch(rb"[!-~]+", clave):
            raise ValueError
        return clave.decode("ascii")
    except (OSError, RuntimeError, ValueError):
        raise ValueError(f"`{campo}` debe ser un fichero privado con una clave, fuera del proyecto") from None


def campos_config():
    """Campos que se pueden solicitar sin leer claves ni conectar al servidor."""
    return [
        {"nombre": "base_url", "tipo": "string", "secreto": False, "requerido": False,
         "ayuda": "Instancia de Kairos. Con kairos-mem es opcional: si est\u00e1, solo se env\u00eda a esa instancia, "
                  "identifica la cola local y ha de coincidir con la del enlace. Con claves propias es obligatoria: URL base del servicio o URL del endpoint MCP con base_url_is_endpoint=true. "
                  "En modo base, un sufijo /mcp o /mcp/ se normaliza a /mcp/. "
                  "Usa una IP privada o localhost para un destino local."},
        {"nombre": "base_url_is_endpoint", "tipo": "boolean", "secreto": False, "predeterminado": False,
         "ayuda": "Con false se construye <base>/mcp/ y se normaliza un sufijo /mcp o /mcp/. "
                  "Con true se usa la ruta exacta de base_url, incluida la barra final si existe."},
        {"nombre": "allow_remote", "tipo": "boolean", "secreto": False, "predeterminado": False,
         "ayuda": "Autoriza un destino remoto, que requiere HTTPS."},
        {"nombre": "project_id", "tipo": "string", "secreto": False, "requerido": True,
         "ayuda": "ID del proyecto, hasta 64 letras min\u00fasculas, d\u00edgitos, guiones o guiones bajos."},
        {"nombre": "read_key_file", "tipo": "string", "secreto": True, "requerido": False,
         "ayuda": "Solo para el modo con claves propias (sin kairos-mem). Ruta al fichero privado de la clave de lectura, fuera del proyecto."},
        {"nombre": "write_key_file", "tipo": "string", "secreto": True, "requerido": False,
         "ayuda": "Ruta al fichero privado de la clave de escritura, fuera del proyecto. Opcional para solo lectura. "
                  "Un token de CI necesita lectura y escritura, tambi\u00e9n si solo capturas."},
        {"nombre": "journal", "tipo": "boolean", "secreto": False, "predeterminado": False,
         "ayuda": "Activa el env\u00edo de res\u00famenes de sesi\u00f3n cuando el proyecto permite la captura."},
        {"nombre": "hitos", "tipo": "boolean", "secreto": False, "predeterminado": False,
         "ayuda": "Activa el env\u00edo de hitos del ledger cuando el proyecto permite la captura."},
    ]


def _validar_proyecto(proyecto):
    if not isinstance(proyecto, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", proyecto):
        raise ValueError("`project_id` no tiene el formato esperado")


def _validar_url(url, remota):
    mcp, _ = _recursos_mcp()
    if not mcp.McpClient(url, bearer=None).valid_base_url:
        raise ValueError("`base_url` debe ser una URL HTTP(S) sin credenciales, consulta ni fragmento")
    partes = urlsplit(url)
    host = partes.hostname
    if host == "localhost":
        return
    try:
        direccion = ipaddress.ip_address(host)
    except ValueError:
        etiquetas = host.split(".")
        if (len(host) > 253 or not all(mcp._DNS_LABEL.fullmatch(etiqueta) for etiqueta in etiquetas)
                or mcp._LEGACY_IP_LABEL.fullmatch(etiquetas[-1])):
            raise ValueError("`base_url` contiene un nombre de host inv\u00e1lido") from None
    else:
        if mcp._address_allowed(direccion, remote=False):
            return
        if not mcp._address_allowed(direccion, remote=True):
            raise ValueError("`base_url` contiene una direcci\u00f3n no permitida")
    if not remota or partes.scheme != "https":
        raise ValueError("`base_url` para un destino remoto o un nombre sin resolver requiere HTTPS y `allow_remote`")


def validar_config(cfg, raiz):
    """Devuelve errores por campo. Solo comprueba sintaxis y metadatos locales."""
    if not isinstance(cfg, dict):
        return ["`config` debe ser un objeto"]
    errores = []
    for campo in ("allow_remote", "base_url_is_endpoint", "journal", "hitos"):
        if type(cfg.get(campo, False)) is not bool:
            errores.append(f"`{campo}` debe ser booleano")
    if _modo_mem(cfg):
        try:
            _validar_proyecto(cfg.get("project_id"))
        except ValueError as error:
            errores.append(str(error))
        try:
            if "base_url" in cfg:
                _validar_url(cfg["base_url"], cfg.get("allow_remote") is True)
        except ValueError as error:
            errores.append(str(error))
        return errores
    tiene_escritura = "write_key_file" in cfg
    try:
        _identidades_adoptadas(cfg)
    except ValueError as error:
        errores.append(str(error))
    if not tiene_escritura and (cfg.get("journal") is True or cfg.get("hitos") is True):
        errores.append("`write_key_file` es necesario para activar `journal` o `hitos`")
    try:
        _validar_proyecto(cfg.get("project_id"))
    except ValueError as error:
        errores.append(str(error))
    try:
        _validar_url(cfg.get("base_url"), cfg.get("allow_remote") is True)
    except ValueError as error:
        errores.append(str(error))
    try:
        raiz = Path(raiz).resolve(strict=True)
        if not raiz.is_dir():
            raise ValueError
    except (OSError, RuntimeError, ValueError):
        return [*errores, "`root` debe ser un directorio de proyecto existente"]
    campos_clave = ("read_key_file", "write_key_file") if tiene_escritura else ("read_key_file",)
    for campo in campos_clave:
        try:
            _ruta_clave(cfg, campo, raiz)
        except ValueError as error:
            errores.append(str(error))
    return errores


def _plazo(cfg, capacidad):
    timeout = cfg.get("timeout_ms", 5000)
    opciones = cfg.get(capacidad, {})
    if not isinstance(opciones, dict):
        raise ValueError(f"`{capacidad}` debe ser un objeto")
    plazos = (timeout, opciones.get("timeout_ms", timeout))
    if any(type(ms) not in (int, float) or not 0 < ms < float("inf") for ms in plazos):
        raise ValueError("`timeout_ms` debe ser un plazo positivo")
    return min(*plazos, 5000) / 1000


def _vencimiento_lectura(cfg, inicio):
    vencimiento = inicio + _plazo(cfg, "read")
    return min(vencimiento, cfg.get("_deadline_at", vencimiento))


def _base_mcp(cfg, mcp):
    url = cfg.get("base_url")
    if cfg.get("base_url_is_endpoint") is True:
        return url, True
    try:
        partes = mcp._url_parts(url)
    except ValueError:
        return url, False
    # Conserva las consultas para que el cliente rechace la URL, incluso si termina en ?.
    if "?" not in url:
        url = partes._replace(path=partes.path.rstrip("/").removesuffix("/mcp")).geturl()
    return url, False


def _clientes(cfg, inicio, *, solo_lectura=False):
    if not isinstance(cfg, dict):
        raise ValueError("La configuraci\u00f3n debe ser un objeto")
    if _modo_mem(cfg):
        limite = (_vencimiento_lectura(cfg, inicio) if solo_lectura
                  else min(inicio + _plazo(cfg, "health"), cfg.get("_deadline_at", float("inf"))))
        cliente = _cliente_kairos_mem(cfg, deadline_at=limite)
        return cliente, (None if solo_lectura else cliente)
    proyecto = cfg.get("project_id")
    _validar_proyecto(proyecto)
    remota = cfg.get("allow_remote", False)
    if type(remota) is not bool:
        raise ValueError("`allow_remote` debe ser booleano")
    vencimiento = (_vencimiento_lectura(cfg, inicio) if solo_lectura
                   else min(inicio + _plazo(cfg, "health"), cfg.get("_deadline_at", float("inf"))))
    mcp, reglas = _recursos_mcp()
    raiz = Path(cfg.get("_root", ".")).resolve()
    url, endpoint_exacto = _base_mcp(cfg, mcp)
    opciones = {"allow_remote": remota, "deadline_at": vencimiento, "error_rules": reglas,
                "exact_endpoint": endpoint_exacto}
    lectura = mcp.McpClient(url, bearer=_leer_clave(cfg, "read_key_file", raiz), **opciones)
    if not lectura.valid_base_url:
        raise ValueError("`base_url` debe ser una URL HTTP(S) sin credenciales, consulta ni fragmento")
    escritura = None
    if not solo_lectura and "write_key_file" in cfg:
        escritura = mcp.McpClient(url, bearer=_leer_clave(cfg, "write_key_file", raiz), **opciones)
    return lectura, escritura


def _herramientas(respuesta):
    herramientas = respuesta.get("result", {}).get("tools")
    if not isinstance(herramientas, list):
        return {}
    return {item["name"]: item for item in herramientas
            if isinstance(item, dict) and isinstance(item.get("name"), str)}


def _fila(nombre, detalle="Sonda de solo lectura correcta", remedio=None):
    return {"nombre": nombre, "estado": "degradado" if remedio else "sano",
            "detalle": detalle, "remedio": remedio}


def _fila_no_aplica(nombre):
    """Capacidad opcional desactivada por configuración: no se sondea y no cuenta como fallo."""
    return {"nombre": nombre, "estado": "no_aplica",
            "detalle": "Desactivada: ni `journal` ni `hitos` est\u00e1n activados", "remedio": None}


def _remedio_sonda(sonda):
    if sonda.get("http_status") in (403, 421):
        return ("A\u00f1ade el origen exacto a MEMORY_ALLOWED_ORIGINS del .env "
                "(Compose \u2192 KAIROS_ALLOWED_ORIGINS), recrea el servicio MCP "
                "y configura el proxy para conservar el Host original")
    if sonda["error"] == "tool_error":
        mensaje = sonda.get("message", "").partition(": ")[2]
        if mensaje == "Resource not found":
            return ("Proyecto no visible para esta clave: no existe, su propietario perdi\u00f3 "
                    "el acceso o no est\u00e1 en los `project_ids` de la clave")
        if mensaje.startswith("Operation not permitted"):        # Kairos 0.7.0 añade qué permiso falta
            # Las dos herramientas que usa la sonda requieren read, incluida la
            # consulta de politica que se hace con la clave de escritura.
            return ("El permiso efectivo es la intersecci\u00f3n de los scopes de la clave "
                    "con los permisos actuales de su propietario; falta `read`")
    return sonda.get("remedy") or "Comprueba el servicio y el acceso de la clave al proyecto"


def _fila_con_aviso_mcp(fila, *respuestas):
    if not any("Deprecation: true" in respuesta.get("warnings", ()) for respuesta in respuestas):
        return fila
    aviso = "Cambia `base_url` a la entrada `/mcp/` de kairos-mcp"
    detalle = f"{fila['detalle']} \u00b7 Deprecation: true"
    if fila["remedio"]:
        # Conserva el remedio primario si la URL heredada devuelve un error.
        return _fila(fila["nombre"], f"{detalle}. {aviso}", fila["remedio"])
    return _fila(fila["nombre"], detalle, aviso)


def _fila_sondeada(nombre, requisitos, herramientas, sonda):
    if "error" in sonda:
        return _fila(nombre, f"Fall\u00f3 la sonda de {nombre} ({sonda['error']})",
                     _remedio_sonda(sonda))
    faltan = [herramienta for herramienta in requisitos if herramienta not in herramientas]
    if faltan:
        return _fila(nombre, f"Falta en tools/list: {', '.join(faltan)}", "Revisa las herramientas del servidor MCP")
    if nombre == "reconciliaci\u00f3n":
        esquema = herramientas["event_status"].get("inputSchema")
        propiedades = esquema.get("properties") if isinstance(esquema, dict) else None
        if not isinstance(propiedades, dict) or "project_id" not in propiedades:
            return _fila(nombre, "event_status no anuncia project_id", "Revisa el esquema MCP de event_status")
    if nombre == "captura":
        detalle, remedio = _restriccion_captura(_resultado_estructurado(sonda))
        if detalle:
            return _fila(nombre, detalle, remedio)
    if nombre in {"publicaci\u00f3n", "revocaci\u00f3n"}:
        return _fila(nombre, "Acceso al proyecto confirmado. Permiso no verificable sin publicar")
    return _fila(nombre)


def _restriccion_captura(politica):
    modo = politica.get("capture_mode")
    if type(politica.get("capture_allowed")) is not bool or modo not in ("off", "summary", "full"):
        return "capture_policy devolvió una política inválida", "Revisa la respuesta del servidor MCP"
    if modo == "off":
        return "La captura del proyecto está apagada", "Un admin debe activarla en Kairos"
    if not politica["capture_allowed"]:
        return ("A la clave de escritura, o a su usuario en el proyecto, le falta `write`",
                "Concede `write` en la clave y a su propietario en el proyecto")
    return None, None


def estado_episodico(cfg, *, deadline_at=float("inf")):
    """Estado local, sin consultar credenciales ni servidor."""
    _validar_proyecto(cfg.get("project_id"))
    cola = _cola_episodica(Path(cfg.get("_root", ".")), cfg)
    estado = _motor_entrega().estado(cola, deadline_at=deadline_at)
    return {**estado, "causa": _causa_entrega(estado)[0] if estado.get("rechazadas") else None}


def _causa_entrega(estado):
    """(motivo, remedio) del código que guarda la cola: su texto nunca se copia."""
    return _CAUSAS_ENTREGA.get(estado["codigo"], _CAUSA_DESCONOCIDA)


def _entrega_sin_comprobar():
    """No terminar la inspección no es un fallo de la cola: avisa sin degradar el veredicto."""
    return _fila_aviso("entrega", "Entrega local sin comprobar: no dio tiempo a inspeccionar la cola entera",
                       "Repite el diagnóstico; si sigue igual, revisa el estado de la cola local")


def _fila_entrega(cfg, vencimiento):
    if monotonic() >= vencimiento:
        return _entrega_sin_comprobar()
    raiz = Path(cfg.get("_root", "."))
    try:
        estados = (_motor_entrega().estado(_cola_documental(raiz, cfg), deadline_at=vencimiento),
                   estado_episodico(cfg, deadline_at=vencimiento))
    except (OSError, ValueError):
        return _fila("entrega", "No se pudo leer el estado local de entrega",
                     "Revisa los permisos y el estado de la cola local")
    rechazadas = sum(estado.get("rechazadas", 0) for estado in estados)
    if rechazadas:
        motivo, remedio = _causa_entrega(next(estado for estado in estados if estado.get("rechazadas")))
        return _fila("entrega", f"Entregas que no se aceptan y siguen en la cola: {rechazadas}. {motivo}", remedio)
    edad = max((estado["pendiente_mas_antiguo_s"] for estado in estados
                if estado["pendiente_mas_antiguo_s"] is not None), default=None)
    if edad is not None:
        return _fila("entrega", f"Hay una entrega pendiente desde hace al menos {int(edad // 3600)} h",
                     "El worker de Kairos puede estar parado. Comprueba su estado")
    if any(estado["marcas_ilegibles"] for estado in estados):
        return _fila("entrega", "Hay marcas locales de entrega ilegibles", "Revisa el estado de la cola local")
    if any(estado["parcial"] for estado in estados):
        return _entrega_sin_comprobar()
    return None


_PERMISOS_CAPACIDAD = {"lectura": "read", "publicaci\u00f3n": "publish", "revocaci\u00f3n": "publish",
                       "reconciliaci\u00f3n": "read", "captura": "write"}


def _explicar_consulta_fallida(respuesta):
    """Detalle y remedio cuando el servidor no contesta a `status --online` o la rechaza."""
    http = respuesta.get("http_status")
    if respuesta["error"] != "rejected":
        return respuesta["causa"], "Comprueba que Kairos responde y repite el diagnóstico"
    if http and 300 <= http < 400:
        return (f"Un proxy con acceso previo contestó en lugar de Kairos (HTTP {http})",
                "Inicia sesión en el proxy o pide que deje pasar las rutas de Kairos")
    if http == 403:
        return "Kairos ya no da acceso a esta credencial (HTTP 403)", f"Pide acceso al proyecto en Kairos. {_LOGIN}"
    if http == 404:
        return ("El servidor no ofrece la consulta de permisos (HTTP 404)",
                "Actualiza Kairos a una versión compatible o corrige la URL del enlace")
    return (f"Kairos rechazó la consulta de permisos (HTTP {http})" if http else "Kairos rechazó la consulta de permisos",
            "Revisa el estado del servidor y repite el diagnóstico")


def _health_kairos_mem(cfg):
    """Salud desde `kairos-mem status`: enlace, sesión, permisos del proyecto y `temporal_projection`.

    Lee primero lo guardado, sin red, y solo consulta al servidor si es la instancia configurada y `_validar_url` la
    admite. Si no se puede consultar, lo dice y sigue con lo último que kairos-mem supo."""
    try:
        negociado = negociar_kairos_mem(deadline_at=cfg.get("_deadline_at"))
        cliente = _cliente_kairos_mem(cfg, negociar=False,
                                      binario={"ruta": negociado["ruta"], "nodo": negociado.get("nodo")})
        respuesta = cliente.status(online=False)
    except (KairosMemError, ValueError) as error:
        fila = _fila("kairos-mem", str(error), getattr(error, "remedio", _CAUSAS_ENTREGA["configuracion"][1]))
        return {"estado": "degradado", "detalle": "kairos-mem no est\u00e1 listo", "capacidades": [fila]}
    contratos = " \u00b7 ".join(f"{clave} {valor}" for clave, valor in negociado["contratos"].items())
    version = (f" (kairos-mem {negociado['version']})" if negociado.get("version")
               else " (versión no válida)" if negociado.get("version_no_valida") else "")
    estado_mem = _fila("kairos-mem", f"Contratos {contratos}{version}")
    avisos = [estado_mem] + [_fila_aviso("memoria de sesi\u00f3n", texto) for texto in negociado["avisos"]]

    def degradada(detalle, fila):
        return {"estado": "degradado", "detalle": detalle, "capacidades": [fila, *avisos]}

    def sin_sesion(respuesta):
        remedio = respuesta.get("remedio") or "Repite el diagnóstico; si sigue igual, ejecuta `kairos-mem status --json`"
        return degradada(respuesta["causa"], _fila("sesi\u00f3n", respuesta.get("detalle") or respuesta["causa"], remedio))

    if "error" in respuesta:
        return sin_sesion(respuesta)
    datos = respuesta["datos"]
    proyecto_status = datos.get("project_id") if "project_id" in datos else cfg["project_id"]
    login = _DESPUES_LOGIN if datos.get("logged_in") is False else ""
    if proyecto_status != cfg["project_id"]:
        otro = isinstance(proyecto_status, str)
        enlace = ("el enlace de kairos-mem apunta a otro proyecto" if otro
                  else "este directorio no tiene enlace de kairos-mem")
        return degradada(f"El `project_id` configurado no coincide: {enlace}",
                         _fila("proyecto", f"{enlace}. {_datos_enlace(cfg, datos)}",
                               (_REVISAR_ENLACE if otro else _ENLAZAR) + login))
    enlazada, configurada = _instancia(datos.get("resource")), _instancia(cfg.get("base_url"))
    if enlazada and configurada and enlazada != configurada:
        return degradada("kairos-mem está enlazado a otra instancia de Kairos",
                         _fila("instancia", _datos_enlace(cfg, datos), _REVISAR_ENLACE + login))
    if datos.get("logged_in") is False:
        return degradada("Sin sesión de Kairos", _fila("sesión", "Sin sesión de Kairos", _LOGIN))
    sin_consultar = None
    try:
        _validar_url(datos.get("resource"), cfg.get("allow_remote") is True)
    except ValueError:
        sin_consultar = _fila_aviso("conexión", "No se consultó al servidor: la configuración no autoriza la instancia "
                                    "enlazada", "Si confías en ella, usa HTTPS y activa `allow_remote`")
    else:
        respuesta = cliente.status()
        if "datos" in respuesta:
            datos = respuesta["datos"]
            if datos.get("logged_in") is False:
                return degradada("Sin sesión de Kairos", _fila("sesión", "Sin sesión de Kairos", _LOGIN))
        elif respuesta["status"] == "configuracion":
            return sin_sesion(respuesta)
        else:
            sin_consultar = _fila("conexión", *_explicar_consulta_fallida(respuesta))
    if sin_consultar:
        avisos.append(sin_consultar)
    permisos = datos.get("permissions")
    caducidad = _fila_caducidad(datos)
    captura_activa = bool(cfg.get("journal") or cfg.get("hitos"))
    filas = []
    for nombre, necesario in _PERMISOS_CAPACIDAD.items():
        if nombre == "captura" and not captura_activa:
            filas.append(_fila_no_aplica(nombre))
        elif not isinstance(permisos, list):
            filas.append(_fila_aviso(nombre, "Permiso sin comprobar: kairos-mem no lo ha consultado al servidor",
                                     "Repite el diagnóstico cuando Kairos responda"))
        elif necesario in permisos:  # `capture` solo dice si kairos-mem captura sesiones: los hitos van aparte
            filas.append(_fila(nombre, "Último permiso que conoce kairos-mem, sin confirmar ahora" if sin_consultar
                               else "Permiso confirmado por kairos-mem status"))
        else:
            filas.append(_fila(nombre, "El acceso actual no cubre esta capacidad",
                               _LOGIN_ESCRITURA if necesario == "write" else "Pide acceso al proyecto en Kairos"))
    caracteristicas = datos.get("features")
    if (isinstance(caracteristicas, dict) and caracteristicas.get("temporal_projection", False) is not None
            and not caracteristicas.get("temporal_projection")):
        filas.append(_fila_aviso("hechos", "El proyecto no proyecta hechos (sin temporal_projection)"))
    filas.extend(avisos)
    if caducidad is not None:
        filas.append(caducidad)
    entrega = _fila_entrega(cfg, monotonic() + 5)
    if entrega is not None:
        filas.append(entrega)
    aplicables = [f for f in filas if f["estado"] not in ("no_aplica", "aviso")]
    sanas = sum(f["estado"] == "sano" for f in aplicables)
    detalle = f"{sanas} de {len(aplicables)} capacidades sanas"
    return {"estado": "sano" if sanas == len(aplicables) else "degradado", "detalle": detalle, "capacidades": filas}


_AVISO_CADUCIDAD_DIAS = 14


def _ahora():
    return datetime.now(timezone.utc)


def _fila_caducidad(datos, nombre="credencial", sujeto="La sesi\u00f3n de Kairos", remedio=_LOGIN):
    """`expires_at` de `kairos-mem status` o de `/v1/auth/me`: aviso a 14 días o menos y error al caducar; sin dato, nada."""
    caduca = datos.get("expires_at")
    if not isinstance(caduca, str):
        return None
    try:
        fin = datetime.fromisoformat(caduca.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if fin.tzinfo is None:
        return None
    restante = fin - _ahora()
    if restante.total_seconds() <= 0:
        return {"nombre": nombre, "estado": "degradado", "detalle": f"{sujeto} caduc\u00f3", "remedio": remedio}
    if restante <= timedelta(days=_AVISO_CADUCIDAD_DIAS):
        return {"nombre": nombre, "estado": "aviso", "remedio": remedio,
                "detalle": f"{sujeto} caduca en {restante.days} d\u00edas"}
    return None


_TOPE_CADUCIDAD_S = 1.0


def _filas_caducidad_claves(cfg, clientes, vencimiento):
    """Caducidad de los ficheros de clave según `GET /v1/auth/me`: un token de CI caduca siempre y no se renueva solo.

    `clientes` va por campo de configuración. Es un aviso añadido: si el servidor no da la fecha, no hay fila ni error."""
    mcp, _ = _recursos_mcp()
    url, exacta = _base_mcp(cfg, mcp)
    if exacta:
        if not url.rstrip("/").endswith("/mcp"):
            return []
        url = url.rstrip("/").removesuffix("/mcp")
    campos = {}
    for campo, cliente in clientes.items():
        campos.setdefault(cliente._bearer, []).append(campo)
    filas = []
    for clave, usados in campos.items():
        respuesta = mcp.http_request(
            f"{url}/v1/auth/me", method="GET", headers={"Authorization": f"Bearer {clave}", "Accept": "application/json"},
            allow_remote=cfg.get("allow_remote", False), deadline_at=vencimiento)
        if respuesta.get("status") != 200:
            continue
        try:
            identidad = json.loads(respuesta["body"])
        except (KeyError, TypeError, ValueError, RecursionError):
            continue
        datos = identidad.get("key") if isinstance(identidad, dict) else None
        if not isinstance(datos, dict):
            continue
        nombre = "credencial de " + " y ".join({"read_key_file": "lectura", "write_key_file": "escritura"}[campo] for campo in usados)
        ficheros = " y ".join(f"`{campo}`" for campo in usados)
        fila = _fila_caducidad(datos, nombre, f"El token de {ficheros}",
                               f"Crea otro token en el portal de Kairos y sustituye el fichero de {ficheros}")
        if fila is not None:
            filas.append(fila)
    return filas


def _fila_aviso(nombre, detalle, remedio=None):
    return {"nombre": nombre, "estado": "aviso", "detalle": detalle, "remedio": remedio}


def health(cfg):
    """Sondea las capacidades con sus propias credenciales y un plazo total."""
    if _modo_mem(cfg):
        delegada = _delegada(cfg)
        salud = _health_kairos_mem(cfg)
        if delegada:
            salud["capacidades"].append(_fila("captura de sesión", delegada))
        elif any(p["id"] == "kairos-mem" for p in _detector.habilitados(cfg.get("_root"), cfg.get("_runtime"))):
            salud["capacidades"].append(_fila(
                "captura de sesión", "kairos-mem no captura fuera de un repositorio git: "
                "custom-agents sigue capturando"))
        elif localizar_kairos_mem():
            salud["capacidades"].append(_fila(
                "captura de sesión", "kairos-mem está instalado, pero no habilitado en este perfil: "
                "custom-agents sigue capturando"))
        return salud
    try:
        inicio_salud = monotonic()
        lectura, escritura = _clientes(cfg, inicio_salud)
        vencimiento = min(inicio_salud + _plazo(cfg, "health"), cfg.get("_deadline_at", float("inf")))
    except (OSError, TypeError, RuntimeError):
        return {"estado": "error", "detalle": "No se pudo cargar la configuraci\u00f3n del adaptador"}
    except ValueError as error:
        return {"estado": "error", "detalle": str(error)}

    args = {"project_id": cfg["project_id"]}
    captura_activa = bool(cfg.get("journal") or cfg.get("hitos"))
    inicio_lectura = lectura.initialize()
    listado = inicio_lectura if "error" in inicio_lectura else lectura.list_tools()
    politica_lectura = listado if "error" in listado else lectura.call_tool("capture_policy", args)
    fila_lectura = _fila_sondeada("lectura", _CAPACIDADES[0][1], _herramientas(listado), politica_lectura)
    filas = [_fila_con_aviso_mcp(fila_lectura, inicio_lectura, listado, politica_lectura)]
    aceptadas = {} if "error" in inicio_lectura else {"read_key_file": lectura}
    if escritura is None:
        filas.extend(_fila_no_aplica(nombre) if nombre == "captura" and not captura_activa
                     else _fila(nombre, "Sin clave de escritura", "Configura write_key_file con un token de lectura y escritura")
                     for nombre, _ in _CAPACIDADES[1:])
    else:
        inicio = escritura.initialize()
        if "error" not in inicio:
            aceptadas["write_key_file"] = escritura
        listado = inicio if "error" in inicio else escritura.list_tools()
        herramientas = _herramientas(listado)
        politica = listado if "error" in listado else escritura.call_tool("capture_policy", args)
        manifiesto = politica
        if "error" not in listado and politica.get("http_status") != 401:
            manifiesto = escritura.call_tool("document_manifest", {**args, "limit": 1})
        for nombre, requisitos in _CAPACIDADES[1:]:
            if nombre == "captura" and not captura_activa:
                filas.append(_fila_no_aplica(nombre))
                continue
            sonda = manifiesto if nombre == "reconciliaci\u00f3n" else politica
            fila = _fila_sondeada(nombre, requisitos, herramientas, sonda)
            filas.append(_fila_con_aviso_mcp(fila, inicio, listado, politica, sonda))

    entrega = _fila_entrega(cfg, vencimiento)
    if entrega is not None:
        filas.append(entrega)
    # Lo opcional va al final y con su propio tope: colgado, no quita tiempo ni a la cola ni a los demás backends.
    filas.extend(_filas_caducidad_claves(cfg, aceptadas, min(vencimiento, monotonic() + _TOPE_CADUCIDAD_S)))
    aplicables = [fila for fila in filas if fila["estado"] not in ("no_aplica", "aviso")]
    sanas = sum(fila["estado"] == "sano" for fila in aplicables)
    no_aplican = sum(fila["estado"] == "no_aplica" for fila in filas)
    # El aviso de CA-71 (`temporal_projection` ausente de `features`) lo dara el estado de `kairos-mem` (T-35, T-37);
    # `features` no es una clave de configuracion local y aqui no se lee. El estado `aviso` de las filas ya existe.
    detalle = f"{sanas} de {len(aplicables)} capacidades sanas" + (f" \u00b7 {no_aplican} no aplica" if no_aplican else "")
    return {"estado": "sano" if sanas == len(aplicables) else "degradado", "detalle": detalle, "capacidades": filas}


def puede_leer(cfg):
    lectura = cfg.get("read") if isinstance(cfg, dict) else None
    habilitada = isinstance(lectura, dict) and lectura.get("enabled") is True
    return {"puede": habilitada, "razon": "" if habilitada else "Habilita `read.enabled`"}


def _fallo_lectura(motivo):
    return {"aciertos": [], "descartados": 0, "motivo": motivo}


def _motivo_mcp(respuesta):
    if respuesta.get("causa"):
        return respuesta["causa"]
    codigo = respuesta.get("http_status")
    if respuesta.get("remedy"):
        return f"HTTP {codigo}: {respuesta['remedy']}"
    if codigo == 403 or (respuesta["error"] == "tool_error" and respuesta["status"] == "configuracion"):
        return ("Comprueba que el proyecto existe, que figura en `project_ids` de la clave "
                "y que su propietario conserva acceso de lectura")
    if respuesta["error"] == "transport_error":
        return "Error de transporte: comprueba la conexi\u00f3n al servidor MCP"
    if respuesta["error"] == "timeout":
        return "El servidor MCP excedi\u00f3 el plazo de lectura"
    if codigo is not None and codigo >= 400:
        return f"La consulta MCP fall\u00f3 con HTTP {codigo} ({respuesta['status']})"
    return f"La consulta MCP fall\u00f3 ({respuesta['error']}, {respuesta['status']})"


def _acierto(item, proyecto):
    if not isinstance(item, dict) or item.get("project_id") != proyecto:
        return None
    ref, version = item.get("ref"), item.get("version")
    estado = item.get("validation_status")
    if (not isinstance(ref, str) or not re.fullmatch(r"[A-Za-z0-9_:/=.-]{1,4000}", ref)
            or type(version) is not int or version < 1
            or estado not in ("observed", "unverified", "validated", "unknown")):
        return None
    source = item.get("source")
    uri = source.get("uri") if isinstance(source, dict) else None
    huella = source.get("sha256") if isinstance(source, dict) else None
    publicada = None
    if item.get("layer") == "documental" and isinstance(uri, str):
        publicada = re.fullmatch(rf"custom-agents:{re.escape(proyecto)}/([\w.-]+)#g[1-9][0-9]*", uri)
    categoria = item.get("category")
    tags = item.get("tags") if isinstance(item.get("tags"), list) else []
    areas = [tag[5:] for tag in tags if isinstance(tag, str) and tag.startswith("area:")]
    titular = item.get("title") or item.get("excerpt")
    return {"id": publicada[1] if publicada else ref, "ruta": uri if publicada else ref,
            "estado": "aprobado" if publicada and estado == "validated" else estado,
            "evidencia": huella if isinstance(huella, str) and re.fullmatch(r"[a-f0-9]{64}", huella) else estado,
            "version": version, "tipo": _TIPOS.get(categoria, categoria) if isinstance(categoria, str) else "",
            "area": " ".join(areas), "titular": titular if isinstance(titular, str) else "", "untrusted": True}


def consultar(cfg, consulta):
    """Recupera aciertos con la clave de lectura y un plazo compartido por las llamadas MCP."""
    permiso = puede_leer(cfg)
    if not permiso["puede"]:
        return _fallo_lectura(permiso["razon"])
    ahora = monotonic()
    try:
        lectura, _ = _clientes(cfg, ahora, solo_lectura=True)
    except (ValueError, KairosMemError) as error:
        return _fallo_lectura(str(error))
    except (OSError, TypeError, RuntimeError):
        return _fallo_lectura("No se pudo cargar la configuraci\u00f3n de lectura")

    inicio = lectura.initialize()
    if "error" in inicio:
        return _fallo_lectura(_motivo_mcp(inicio))
    proyecto = cfg["project_id"]
    # Reserva margen para los aciertos lexicos y la lectura de la respuesta tras initialize.
    disponible_ms = int((_vencimiento_lectura(cfg, ahora) - monotonic()) * 1000)
    args = {"project_ids": [proyecto], "q": consulta["texto"],
            "limit": min(consulta["limit"] or 100, 100),
            "semantic_budget_ms": min(3000, max(1, disponible_ms - 500))}
    herramienta = "context" if consulta.get("claves") else "search"
    respuesta = lectura.call_tool(herramienta, args)
    if "error" in respuesta:
        return _fallo_lectura(_motivo_mcp(respuesta))
    cuerpo = respuesta["result"].get("structuredContent")
    items = cuerpo.get("items") if isinstance(cuerpo, dict) else None
    if not isinstance(items, list):
        return _fallo_lectura("Respuesta de lectura MCP inv\u00e1lida")
    aciertos = [acierto for item in items if (acierto := _acierto(item, proyecto)) is not None]
    descartados = len(items) - len(aciertos)
    capas = cuerpo.get("backends")
    semantica = capas.get("semantic") if isinstance(capas, dict) else None
    estado_semantico = semantica.get("status") if isinstance(semantica, dict) else None
    degradacion = cuerpo.get("degraded")
    razon = degradacion.get("reason") if isinstance(degradacion, dict) else None
    motivo = ""
    semantica_off = estado_semantico == "off" and razon in _SEMANTICA_OFF
    detalle_semantico = {}
    if isinstance(degradacion, dict) and degradacion.get("layer") == "semantic":
        motivo_semantico = razon if semantica_off or razon in _SEMANTICA_NO_DISPONIBLE else "otro"
        detalle_semantico = {"motivo_semantico": motivo_semantico}
        if not semantica_off:
            motivo = f"Lectura parcial: capa semántica degradada ({motivo_semantico})"
    if not motivo and estado_semantico in ("partial", "unavailable"):
        motivo = "Lectura parcial: capa semántica degradada"
    if not motivo and cuerpo.get("partial") is True:
        motivo = "Lectura parcial: alguna capa no pudo completar la consulta"
    if not motivo and descartados:
        motivo = f"Respuesta de lectura MCP: {descartados} acierto(s) inv\u00e1lido(s)"
    return {"aciertos": aciertos, "descartados": descartados, "motivo": motivo, **detalle_semantico}


def _aviso_documental(entrada, causa):
    redactor = _motor_entrega()._cargar_compartido("redact")
    try:
        nombre = redactor.redactar_para(str(entrada.get("id", "")), _MARCADOR)
    except redactor.RedaccionInvalida:
        nombre = _MARCADOR
    print(f"Publicación documental · {nombre}: {causa.replace('{id}', nombre)}", file=sys.stderr)


def _huella_lf(texto):
    """Huella de un aprobado que ignora el final de línea y el BOM, como la de su recibo."""
    return sha256(texto.replace("\r\n", "\n").encode("utf-8")).hexdigest()


def _aprobado(raiz, ruta):
    lector = _motor_entrega()._cargar_compartido("local-read")
    if isinstance(ruta, str) and ruta.startswith(_APROBADO):
        lectura = lector.read_text(raiz, ruta, max_bytes=_MAX_APROBADO, include_digest=True)
        if lectura.get("status") == "ok":
            lectura["sha256"] = _huella_lf(lectura["text"])
        return lectura
    return {"status": "invalid_path"}


def _leer_recibo_documental(raiz, operacion, *, carpeta=None, info=None, identidad=None):
    lector = _motor_entrega()._cargar_compartido("local-read")
    if not isinstance(operacion, str) or not _SHA256.fullmatch(operacion):
        return None
    lectura = lector.read_text(raiz, f"{_RECIBOS}/{operacion}.json", max_bytes=_MAX_RECIBO,
                               include_identity=info is not None, _checked_parent=carpeta, _checked_identity=identidad)
    if lectura["status"] != "ok":
        return None
    if info is not None:
        generacion = lector._generation(info)
        if os.name == "nt":
            # Windows puede devolver distinto ctime para el descriptor y para la entrada del directorio.
            if lectura["generation"][:2] != generacion[:2] or lectura["identity"] != identidad:
                return None
        elif lectura["generation"] != generacion or lectura["identity"] != lector._identity(info):
            return None
    return _parsear_recibo_documental(lectura["text"], operacion)


def _recibo_canonico(raiz, recibo):
    """Un recibo con la huella de los bytes exactos del aprobado (aprobación normal) se lee con la huella LF.

    Como el curador, el adaptador acepta las dos: la normalizada y la cruda de la entrada vigente."""
    if recibo is None:
        return None
    ruta, huella = recibo
    if not isinstance(ruta, str) or not ruta.startswith(_APROBADO):
        return recibo
    lectura = _motor_entrega()._cargar_compartido("local-read").read_text(
        raiz, ruta, max_bytes=_MAX_APROBADO, include_digest=True)
    if lectura.get("status") == "ok" and lectura.get("sha256") == huella:
        return ruta, _huella_lf(lectura["text"])
    return recibo


def _parsear_recibo_documental(datos, operacion):
    try:
        recibo = json.loads(datos)
    except (ValueError, RecursionError):
        return None
    if not isinstance(recibo, dict) or recibo.get("operation_id") != operacion or recibo.get("status") != "complete":
        return None
    ruta, huella = recibo.get("target"), recibo.get("target_sha256")
    if isinstance(ruta, str) and isinstance(huella, str) and _SHA256.fullmatch(huella):
        return ruta, huella
    return None


@lru_cache(maxsize=4)
def _cache_recibos(raiz):
    return {}


def _firma_documental(identidad, generacion):
    return repr((identidad, generacion))


def _recibo_con_cache(lector, raiz, operacion, cache, carpeta, info, identidad_carpeta, sello):
    if info is None or lector._redirected(info) or not stat.S_ISREG(info.st_mode):
        cache.pop(operacion, None)
        return None
    lectura = None
    if os.name != "nt":
        firma = _firma_documental(lector._identity(info), lector._generation(info))
    elif sello and sello[1:3] == lector._generation(info)[:2]:
        # FileId y ChangeTime proceden del inventario nativo. st_ctime indica creación.
        firma = _firma_documental((identidad_carpeta[0], sello[0]), sello[1:])
    else:
        # En volúmenes sin ChangeTime se firma por los mismos bytes que se parsean.
        lectura = lector.read_bytes(raiz, f"{_RECIBOS}/{operacion}.json", max_bytes=_MAX_RECIBO,
                                    include_identity=True, include_digest=True, _checked_parent=carpeta)
        if lectura["status"] != "ok":
            cache.pop(operacion, None)
            return None
        firma = _firma_documental(lectura["identity"], (*lectura["generation"], lectura["sha256"]))
    clave = f"{identidad_carpeta!r}:{firma}"
    anterior = cache.get(operacion)
    if (isinstance(anterior, (list, tuple)) and len(anterior) == 2 and anterior[0] == clave
            and isinstance(anterior[1], (list, tuple)) and len(anterior[1]) == 2):
        return anterior[1]
    cache.pop(operacion, None)
    if lectura is None:
        identidad = (identidad_carpeta[0], sello[0], stat.S_IFREG) if sello else None
        recibo = _leer_recibo_documental(raiz, operacion, carpeta=carpeta, info=info, identidad=identidad)
    else:
        try:
            datos = lectura["data"].decode("utf-8-sig")
        except UnicodeDecodeError:
            return None
        recibo = _parsear_recibo_documental(datos, operacion)
    if recibo is not None:
        cache[operacion] = (clave, recibo)
    return recibo


def _recibos_documentales(raiz, aprobados, fin=float("inf"), cache=None):
    lector = _motor_entrega()._cargar_compartido("local-read")
    _comprobar_plazo(fin)
    if fin != float("inf") and cache is None:
        cache = _cache_recibos(raiz)
    listado = lector.list_names(raiz, _RECIBOS, max_entries=_MAX_RECIBOS, include_metadata=fin != float("inf"))
    if listado["status"] == "not_found":
        if cache is not None:
            cache.clear()
        return {}
    if listado["status"] != "ok":
        if fin != float("inf"):
            raise OSError("No se pudo completar la lectura de recibos del curator")
        print("Publicación documental: lectura incompleta de recibos del curator", file=sys.stderr)
        return {}
    sellos = {}

    def comprobar():
        _comprobar_plazo(fin)

    if fin != float("inf"):
        carpeta = raiz / _RECIBOS
        try:
            info, ancestros = lector._checked(raiz, carpeta)
        except (OSError, ValueError) as error:
            raise OSError("La carpeta de recibos cambió") from error
        identidad_carpeta = lector._identity(info)
        if identidad_carpeta != listado["directory_identity"]:
            raise OSError("La carpeta de recibos cambió")
        ancestros.append((carpeta, identidad_carpeta))
        if len(cache) > _MAX_RECIBOS:
            cache.clear()
        if os.name == "nt":
            sellos = lector.windows_change_stamps(carpeta, _MAX_RECIBOS, comprobar)
    recibos = {}
    crudas = {}

    def cruda(ruta):
        """Huella de los bytes exactos del aprobado: la que guarda el recibo de una aprobación normal."""
        if ruta not in crudas:
            lectura = lector.read_text(raiz, ruta, max_bytes=_MAX_APROBADO, include_digest=True)
            crudas[ruta] = lectura.get("sha256") if lectura.get("status") == "ok" else None
        return crudas[ruta]

    operaciones = [nombre[:-5] for nombre in listado["names"]
                   if nombre.endswith(".json") and _SHA256.fullmatch(nombre[:-5])]
    if cache is not None:
        presentes = {operacion for operacion in operaciones
                     if f"{operacion}.json" in listado["metadata"]}
        for operacion in cache.keys() - presentes:
            del cache[operacion]

    def leer(operacion):
        if cache is None:
            return _leer_recibo_documental(raiz, operacion)
        nombre = f"{operacion}.json"
        return _recibo_con_cache(lector, raiz, operacion, cache, carpeta, listado["metadata"].get(nombre),
                                 identidad_carpeta, sellos.get(nombre))

    local = _motor_entrega()._cargar_compartido("knowledge-local")
    completos = (cache is not None and len(cache) >= len(operaciones)
                 and (os.name != "nt" or len(sellos) >= len(operaciones)))
    workers = _LECTURAS_VERIFICACION if aprobados is None and not completos else 1
    try:
        for operacion, lectura in local.lecturas_acotadas(operaciones, leer, comprobar, workers):
            recibo = lectura()
            if recibo:
                ruta, huella = recibo
                # Como el curador, acepta la huella normalizada (LF, sin BOM) o la de los bytes exactos.
                if aprobados is None or aprobados.get(ruta) == huella or (ruta in aprobados and cruda(ruta) == huella):
                    recibos.setdefault((ruta, huella if aprobados is None else aprobados[ruta]), operacion)
                    if aprobados is not None and len(recibos) == len(aprobados):
                        break
        if sellos and sellos != lector.windows_change_stamps(carpeta, _MAX_RECIBOS, comprobar):
            cache.clear()
            raise OSError("Los recibos cambiaron durante la comprobación")
    finally:
        if cache is not None and not lector._unchanged(ancestros):
            cache.clear()
            raise OSError("La carpeta de recibos cambió")
    return recibos


def _serializar_cache_documental(cache, revision):
    """Prioriza recibos y hashes, y en cada sección conserva las entradas más recientes que caben."""
    encoder = json.JSONEncoder(separators=(",", ":"))
    envoltura = encoder.encode({**dict.fromkeys(cache, {}), "revision": revision})
    disponible = _MAX_CACHE_DOCUMENTAL - len(envoltura)
    partes = ["{"]
    expulsadas = 0
    for seccion, entradas in cache.items():
        partes.extend((encoder.encode(seccion), ":{"))
        guardadas = 0
        fragmentos = []
        for clave, valor in reversed(entradas.items()):
            if guardadas == _MAX_RECIBOS:
                break
            entrada = f"{encoder.encode(clave)}:{encoder.encode(valor)}"
            coste = len(entrada) + bool(guardadas)
            if coste <= disponible:
                if guardadas:
                    fragmentos.append(",")
                fragmentos.append(entrada)
                guardadas += 1
                disponible -= coste
        # Al recargar el JSON se recupera el orden de antigua a reciente.
        partes.extend(reversed(fragmentos))
        expulsadas += len(entradas) - guardadas
        partes.append("},")
    partes.append(f'"revision":{encoder.encode(revision)}}}')
    return "".join(partes).encode("ascii"), expulsadas


@contextmanager
def _cache_verificacion(cola, fin, *, solo_lectura):
    motor = _motor_entrega()
    ruta = cola / ".versiones" / ".check-v1.json"
    io = _io_indice_documental()
    # Una actualización del código de proyección o del redactor invalida los hashes guardados.
    redactor = motor._cargar_compartido("redact")
    revision = sha256(Path(__file__).read_bytes() + Path(redactor.__file__).read_bytes()).hexdigest()
    secciones = ("recibos", "contenido", "aprobados")
    cache = {seccion: {} for seccion in secciones}
    firma = original = None
    versiones = ruta.parent
    if not solo_lectura:
        try:
            versiones = _directorio_versiones(cola)
        except OSError:
            solo_lectura = True
    try:
        original, firma = io.read(ruta, _MAX_CACHE_DOCUMENTAL)
        datos = json.loads(original)
        if isinstance(datos, dict) and datos.get("revision") == revision:
            cache.update({seccion: datos[seccion] for seccion in secciones
                          if isinstance(datos.get(seccion), dict) and len(datos[seccion]) <= _MAX_RECIBOS})
    except (OSError, ValueError, RecursionError):
        pass
    tenia_entradas = any(cache.values())
    try:
        yield cache
    finally:
        if not solo_lectura and monotonic() < fin and (tenia_entradas or any(cache.values())):
            raw, expulsadas = _serializar_cache_documental(cache, revision)
            if expulsadas:
                print(f"Verificación documental: {expulsadas} entradas fuera de la caché por su límite de capacidad",
                      file=sys.stderr)
            if raw != original and len(raw) <= _MAX_CACHE_DOCUMENTAL:
                try:
                    with io.locked(versiones, fin, initialize=True, wait=0):
                        io.write(ruta, raw, fin, expected=firma, retry=False, mode=0o600)
                except OSError:
                    pass  # Una caché ausente o actualizada por otro proceso se puede reconstruir.


def _coincide_entrada(entrada, ruta, texto):
    """Coteja la instantánea del índice con los mismos bytes que ampara el recibo."""
    local = _motor_entrega()._cargar_compartido("knowledge-local")
    texto = texto.replace("\r\n", "\n").replace("\r", "\n")
    categoria = {"key": entrada["category"]}
    indice, errores = local.index_snapshot([(ruta, entrada["folder"], texto)], {"categories": [categoria]})
    actual = indice.get(entrada["id"])
    # Los enlaces entre entradas se validaron al construir el índice completo.
    campos = ("version", "category", "title", "evidencia", "fuentes", "tags", "cuerpo", "resumen")
    return (actual is not None and not any(error["campo"] != "enlaces" for error in errores)
            and all(entrada.get(campo) == actual.get(campo) for campo in campos))


def _texto_documental(entrada):
    cuerpo = entrada["cuerpo"]
    if entrada["modo"] == "resumen":
        return entrada["resumen"] or re.split(r"\n[ \t]*\n", cuerpo, maxsplit=1)[0]
    return cuerpo


def _evidencia_valida(evidencia):
    return 1 <= len(evidencia) <= 20 and all(
        isinstance(item, str) and 1 <= len(item) <= 4000 for item in evidencia
    )


def _documento(entrada, operacion, uri, identificador):
    redactor = _motor_entrega()._cargar_compartido("redact")
    nivel = entrada["evidencia"]
    evidencia = [f"curator:operation:{operacion}", *entrada["fuentes"], nivel]
    if not _evidencia_valida(evidencia):
        raise ValueError(f"Evidencia fuera del contrato. {_REAPROBAR}")

    documento = redactor.redactar_estructura_para({
        "document_id": identificador,
        "title": entrada.get("title") or entrada["id"],
        "content": _texto_documental(entrada),
        "category": entrada["category"],
        "tags": entrada["tags"],
        "source": {"uri": uri},
        "validation": {"status": "validated", "evidence": evidencia, "validated_by": "knowledge-curator"},
    }, _MARCADOR)
    if not _evidencia_valida(documento["validation"]["evidence"]):
        raise ValueError(f"Evidencia redactada fuera del contrato. {_REAPROBAR}")
    if documento["source"]["uri"] != uri or len(uri) > 2000:
        raise ValueError("Fallo permanente: URI de origen no publicable")
    if len(documento["content"]) > 200_000:
        raise ValueError("Fallo permanente: el contenido redactado supera el tope de 200.000 caracteres")
    if (not isinstance(documento["title"], str) or len(documento["title"]) > 500
            or len(documento["category"]) > 200 or len(documento["tags"]) > 64
            or any(not isinstance(tag, str) or len(tag) > 300 for tag in documento["tags"])):
        raise ValueError("Fallo permanente: campos del documento fuera del contrato")
    documento["source"]["sha256"] = sha256(documento["content"].encode("utf-8")).hexdigest()
    return documento


@lru_cache(maxsize=1)
def _io_versiones():
    motor = _motor_entrega()
    estado = motor._cargar_compartido("local-state")
    lector = motor._cargar_compartido("local-read")
    return estado.StateIO(lector, motor._validar_estado, _comprobar_plazo, maximum=_MAX_RECIBO)


@lru_cache(maxsize=1)
def _io_indice_documental():
    motor = _motor_entrega()
    estado = motor._cargar_compartido("local-state")
    return estado.StateIO(motor._cargar_compartido("local-read"), motor._validar_estado,
                          _comprobar_plazo, maximum=_MAX_CACHE_DOCUMENTAL)


@lru_cache(maxsize=4)
def _leer_observadas(ruta, firma):
    raw, actual = _io_indice_documental().read(ruta, _MAX_CACHE_DOCUMENTAL)
    if firma != actual:
        raise OSError("Cambió el índice de versiones documentales")
    datos = json.loads(raw)
    if not isinstance(datos, dict):
        raise ValueError("Índice de versiones documentales inválido")
    return datos


def _versiones_observadas(cola):
    ruta = cola / ".versiones" / ".observadas.json"
    try:
        firma = _io_indice_documental().file(ruta)
        return _leer_observadas(ruta, firma), firma
    except FileNotFoundError:
        return {}, None


def _guardar_observadas(cola, observadas, fin):
    if not observadas:
        return
    versiones = _directorio_versiones(cola)
    io = _io_indice_documental()
    with io.locked(versiones, fin, initialize=True, wait=0.1):
        anteriores, firma = _versiones_observadas(cola)
        nuevos = observadas | anteriores
        if nuevos != anteriores:
            io.write(versiones / ".observadas.json", json.dumps(nuevos).encode("ascii"), fin, expected=firma)


def _clave_entrega(identificador, version, operacion):
    return f"{identificador}@v{version}#{operacion}"


def _clave_publicacion(identificador, version, intento=None):
    base = _clave_entrega(identificador, version, "publish")
    return f"{base}:{intento}" if intento else base


def _reintento_publicacion(cola, identificador):
    ruta = cola / ".versiones" / f"{identificador}.retry"
    try:
        ruta.lstat()
        raw, firma = _io_versiones().read(ruta, 128)
    except FileNotFoundError:
        return ruta, None, float("inf"), None
    version, intento = json.loads(raw)
    if type(version) is not int or version < 1 or str(UUID(intento)) != intento:
        raise ValueError("Reintento documental inválido")
    return ruta, firma, version, intento


def _intento_publicacion(cola, identificador, version):
    _, _, desde, intento = _reintento_publicacion(cola, identificador)
    return intento if version >= desde else None


def _cerrar_publicacion_obsoleta(cola, registro, fin):
    """Reabre la versión ausente con otra clave, conservando el sobre anterior como evidencia."""
    identificador, version = registro["grupo"], registro["orden"]
    versiones = _directorio_versiones(cola)
    io = _io_versiones()
    with io.locked(versiones, fin, initialize=True, wait=0.1):
        ruta, firma, desde, intento = _reintento_publicacion(cola, identificador)
        vigente = intento if version >= desde else None
        if registro.get("intento") == vigente:
            io.write(ruta, json.dumps([version, str(uuid4())]).encode("ascii"), fin, expected=firma)


def _revision_del_sobre(ruta, identificador, version):
    raw, _ = _io_versiones().read(Path(ruta), _MAX_APROBADO)
    sobre = json.loads(raw)
    if isinstance(sobre, dict):
        revision = sobre.get("revision")
        if (sobre.get("grupo") == identificador and sobre.get("orden") == version
                and isinstance(revision, str) and _SHA256.fullmatch(revision)):
            return revision
    raise OSError("Sobre documental incoherente con su versión")


def _ultima_publicacion(cola, identificador, *, observadas=None, buscar_sobres=True, archivos=None):
    """Lee el cursor y recupera los sobres publicados antes de avanzar el cursor."""
    motor = _motor_entrega()
    cursor = cola / ".versiones" / f"{identificador}.json"
    firma = None
    orden, revision = 0, None
    desde, intento = float("inf"), None
    if archivos is None or f"{identificador}.retry" in archivos:
        _, _, desde, intento = _reintento_publicacion(cola, identificador)
    try:
        if archivos is not None and cursor.name not in archivos:
            raise FileNotFoundError
        cursor.lstat()
        raw, firma = _io_versiones().read(cursor, 256)
        orden, revision, *intentos = json.loads(raw)
        if type(orden) is not int or orden < 1 or not isinstance(revision, str) or not _SHA256.fullmatch(revision):
            raise ValueError("Cursor documental inválido")
        if orden >= desde and intentos != [intento]:
            orden, revision = desde - 1, None
    except FileNotFoundError:
        if intento is None:
            if observadas is None:
                observadas, _ = _versiones_observadas(cola)
            fila = observadas.get(identificador)
            if fila is not None:
                orden, revision = fila
                if type(orden) is not int or orden < 1 or not isinstance(revision, str) or not _SHA256.fullmatch(revision):
                    raise ValueError("Versión documental observada inválida")
    if not buscar_sobres:
        return cursor, firma, orden, revision

    # Si encolar terminó y falló el avance del cursor, el sobre sigue siendo la
    # autoridad para esa versión. La siguiente aplicación completa el cursor.
    while True:
        clave = motor._hash(_clave_publicacion(identificador, orden + 1, intento if orden + 1 >= desde else None))
        ruta = motor.outbox._localizar(str(cola), clave)
        if ruta is None:
            return cursor, firma, orden, revision
        orden += 1
        revision = _revision_del_sobre(ruta, identificador, orden)


def _tiene_lapida(cola, identificador):
    marca = cola / ".versiones" / f"{identificador}.deleted"
    try:
        marca.lstat()
        raw, _ = _io_versiones().read(marca, 1)
    except FileNotFoundError:
        return False
    if raw != b"1":
        raise OSError("Marca de lápida documental inválida")
    return True


def _recordar_lapida(cola, registro, cfg):
    identificador, version = _id_del_sobre(registro), registro["orden"]
    motor = _motor_entrega()
    clave = (_clave_publicacion(identificador, version, registro.get("intento"))
             if registro["operacion"] == "publish" else _clave_entrega(identificador, version, "revoke"))
    clave = motor._hash(clave)
    if motor.outbox._localizar(str(cola), clave) is None:
        return
    _guardar_lapida(cola, identificador, cfg.get("_deadline_at", float("inf")))


def _guardar_lapida(cola, identificador, vencimiento):
    versiones = _directorio_versiones(cola)
    io = _io_versiones()
    with io.locked(versiones, vencimiento, initialize=True, wait=0.1):
        if not _tiene_lapida(cola, identificador):
            io.write(versiones / f"{identificador}.deleted", b"1", vencimiento)


def _generacion_documental(cola, proyecto, id_local, *, archivos=None):
    inicio = 1
    ruta = _cursor_generacion(cola, proyecto, id_local)
    try:
        if archivos is None or ruta.name in archivos:
            ruta.lstat()
            raw, _ = _io_versiones().read(ruta, 20)
            inicio = int(raw)
            if inicio < 1:
                raise ValueError("Generación documental inválida")
    except FileNotFoundError:
        pass
    for generacion in count(inicio):
        uri, identificador = _identidad_documental(proyecto, id_local, generacion)
        if (archivos is not None and f"{identificador}.deleted" not in archivos
                or not _tiene_lapida(cola, identificador)):
            return generacion, uri, identificador


def _identidad_documental(proyecto, id_local, generacion):
    uri = f"custom-agents:{proyecto}/{id_local}#g{generacion}"
    return uri, str(uuid5(NAMESPACE_URL, uri))


def _cursor_generacion(cola, proyecto, id_local):
    _, identificador = _identidad_documental(proyecto, id_local, 1)
    return cola / ".versiones" / f"{identificador}.generation"


def _revision_documental(entrada, huella):
    return sha256(f"{huella}:{entrada['modo']}".encode("utf-8")).hexdigest()


def _guardar_publicacion(cola, identificador, id_local, ruta, fin, *, prueba=None, rebuild=False):
    versiones = _directorio_versiones(cola)
    io = _io_versiones()
    with io.locked(versiones, fin, initialize=True, wait=0.1):
        return _escribir_publicacion(io, versiones, identificador, id_local, ruta, fin,
                                     prueba=prueba, rebuild=rebuild)


def _escribir_publicacion(io, versiones, identificador, id_local, ruta, fin, *, prueba=None, rebuild=False):
    marca = versiones / f"{identificador}.publication"
    campos = [id_local, ruta, prueba] if prueba else [id_local, ruta]
    try:
        anterior, firma = io.read(marca, _MAX_RECIBO)
    except FileNotFoundError:
        anterior, firma = None, None
    if prueba and anterior is not None:
        if not rebuild:
            return None
        vigente = json.loads(anterior)
        if vigente == campos:
            return None
        # La atribución existente sigue vigente hasta confirmar la nueva versión.
        campos = [*vigente[:2], vigente[2] if len(vigente) > 2 else None, campos]
    datos = json.dumps(campos, ensure_ascii=True).encode("ascii")
    if anterior != datos:
        io.write(marca, datos, fin, expected=firma)
        return datos, anterior
    return None


def _descartar_prueba_publicacion(cola, identificador, testigo, fin):
    versiones = cola / ".versiones"
    marca = versiones / f"{identificador}.publication"
    io = _io_versiones()
    with io.locked(versiones, fin, initialize=False, wait=0.1):
        try:
            actual, firma = io.read(marca, _MAX_RECIBO)
        except FileNotFoundError:
            return
        prueba, anterior = testigo
        if actual == prueba:
            if anterior is None:
                marca.unlink()
            else:
                io.write(marca, anterior, fin, expected=firma)


def _retiradas(cola, raiz, entradas, fin=float("inf")):
    """Las publicaciones observadas en el manifiesto no acreditan autoría local."""
    presentes = {entrada["id"] for entrada in entradas}
    try:
        marcas = (cola / ".versiones").iterdir()
        for marca in marcas:
            _comprobar_plazo(fin)
            if marca.suffix != ".publication":
                continue
            identificador = marca.stem
            try:
                if str(UUID(identificador)) != identificador:
                    continue
                raw, _ = _io_versiones().read(marca, _MAX_RECIBO)
                id_local, ruta, *pruebas = json.loads(raw)
            except (FileNotFoundError, TypeError, ValueError):
                continue
            if id_local in presentes or _tiene_lapida(cola, identificador):
                continue
            if _aprobado(raiz, ruta)["status"] == "not_found":
                yield {"accion": "revoke", "id": id_local, "ruta": ruta, "document_id": identificador,
                       "destino": cola.name, "prueba": pruebas[0] if pruebas else None}
    except FileNotFoundError:
        return


def _identidades_adoptadas(cfg):
    identidades = cfg.get(_ADOPCION, [])
    try:
        if isinstance(identidades, list) and all(str(UUID(valor)) == valor for valor in identidades):
            return frozenset(identidades)
    except (ValueError, AttributeError, TypeError):
        pass
    raise ValueError(f"`{_ADOPCION}` debe ser una lista de UUID documentales canónicos")


def _aprobados_locales(raiz, fin):
    local = _motor_entrega()._cargar_compartido("knowledge-local")
    indice, errores = local.build_index(str(raiz), checkpoint=lambda: _comprobar_plazo(fin))
    if errores:
        raise ValueError("Corrige el índice de entradas aprobadas antes de revocar")
    return indice


def _revocaciones_adoptadas(cliente, cfg, cola, raiz, identidades, remotos, *, avisar=None):
    candidatas = [(identificador, remoto) for identificador, remoto in remotos.items()
                  if identificador in identidades and not remoto["deleted"]]
    if not candidatas:
        return []
    try:
        aprobadas = _aprobados_locales(raiz, cfg["_deadline_at"])
    except ValueError as error:
        if avisar is None:
            raise
        for identificador, _ in candidatas:
            avisar(identificador, str(error))
        return []
    programadas = []
    for identificador, remoto in candidatas:
        if remoto["id"] in aprobadas:
            continue
        try:
            resultado = _encolar_revocacion(cliente, cfg, cola, identificador, adopcion=remoto["id"],
                                            prueba=[remoto["version"], remoto["source_sha256"]])
            if not resultado["ok"]:
                raise ValueError(resultado["detalle"])
        except ValueError as error:
            if avisar is None:
                raise ValueError(f"{identificador}: {error}") from error
            avisar(identificador, str(error))
        else:
            programadas.append(identificador)
    return programadas


def _preparar_documento(entrada, operacion, uri, identificador):
    redactor = _motor_entrega()._cargar_compartido("redact")
    try:
        documento = _documento(entrada, operacion, uri, identificador)
    except (redactor.RedaccionInvalida, UnicodeError):
        _aviso_documental(entrada, "Fallo permanente: no se pudo redactar el documento")
        return None
    except ValueError as error:
        _aviso_documental(entrada, str(error))
        return None
    return documento


def _plan_documental(entrada, cola, proyecto, ruta, huella, operacion):
    generacion, uri, identificador = _generacion_documental(cola, proyecto, entrada["id"])
    revision = _revision_documental(entrada, huella)
    _, _, orden, anterior = _ultima_publicacion(cola, identificador)
    if revision == anterior:
        return None
    documento = _preparar_documento(entrada, operacion, uri, identificador)
    if documento is None:
        return None
    documento["version"] = orden + 1
    intento = _intento_publicacion(cola, identificador, documento["version"])
    clave = _clave_publicacion(identificador, documento["version"], intento)
    mensaje = _mensaje_mcp(clave, "publish_document", {"project_id": proyecto, "document": documento})
    try:
        cuerpo = json.dumps(mensaje, ensure_ascii=False, allow_nan=False).encode("utf-8")
    except UnicodeError:
        _aviso_documental(entrada, "Fallo permanente: el cuerpo HTTP no es UTF-8 válido")
        return None
    if len(cuerpo) > _LIMITE_CUERPO:
        _aviso_documental(entrada, "Fallo permanente: el cuerpo HTTP supera 262.144 bytes")
        return None
    return {
        "accion": "publish", "id": entrada["id"], "destino": cola.name,
        "ruta": ruta, "huella": huella, "recibo": operacion, "generacion": generacion,
        "sobre": {"grupo": identificador, "orden": orden + 1, "operacion": "publish",
                  "revision": revision, "cuerpo": cuerpo.decode("utf-8"), "intento": intento,
                  "aprobacion": {"id": entrada["id"], "ruta": ruta, "huella": huella,
                                 "recibo": operacion, "modo": entrada["modo"]}},
    }


def _aprobaciones_documentales(entries, raiz_declarada):
    raiz = raiz_declarada.resolve()
    aprobadas = []
    for entrada in entries:
        try:
            ruta = Path(os.path.abspath(entrada["ruta"])).relative_to(raiz_declarada).as_posix()
        except ValueError:
            ruta = ""
        aprobado = _aprobado(raiz, ruta)
        if aprobado["status"] == "too_large":
            _aviso_documental(entrada, "Fallo permanente: el archivo aprobado supera el límite local")
        elif aprobado["status"] != "ok" or not _coincide_entrada(entrada, ruta, aprobado["text"]):
            _aviso_documental(entrada, f"La entrada aprobada falta o cambió. {_REAPROBAR}")
        else:
            aprobadas.append((entrada, ruta, aprobado["sha256"]))
    if not aprobadas:
        return
    recibos = _recibos_documentales(raiz, {ruta: huella for _, ruta, huella in aprobadas})
    for entrada, ruta, huella in aprobadas:
        operacion = recibos.get((ruta, huella))
        if operacion is None:
            _aviso_documental(entrada, _SIN_RECIBO)
        else:
            yield entrada, ruta, huella, operacion


def plan(entries, cfg):
    """Prepara los cuerpos inmutables de entradas ya enrutadas, con sus recibos."""
    if not _puede_escribir(cfg):
        return []
    raiz = Path(os.path.abspath(cfg.get("_root", ".")))
    proyecto = cfg["project_id"]
    _validar_proyecto(proyecto)
    cola = _cola_documental(raiz.resolve(), cfg)
    ops = []
    for entrada, ruta, huella, operacion in _aprobaciones_documentales(entries, raiz):
        if op := _plan_documental(entrada, cola, proyecto, ruta, huella, operacion):
            ops.append(op)
    ops.extend(_retiradas(cola, raiz.resolve(), entries))
    retiradas = {op["document_id"] for op in ops if op["accion"] == "revoke"}
    for identificador in sorted(_identidades_adoptadas(cfg) - retiradas):
        ops.append({"accion": "revoke", "id": identificador, "ruta": None,
                    "document_id": identificador, "destino": cola.name})
    return ops


def apply(ops, cfg):
    if any(not isinstance(op, dict) or (
        op.get("accion") != "publish"
        and (op.get("accion") != "revoke" or not {"ruta", "document_id", "destino"} <= op.keys())
    ) for op in ops):
        return {"ok": False, "aplicados": [], "estado": "no_implementado",
                "detalle": "Operaci\u00f3n no implementada todav\u00eda"}
    if not ops and not _puede_escribir(cfg):
        return {"ok": True, "aplicados": [], "estado": "sin_cambios"}
    if not _puede_escribir(cfg):
        return {"ok": False, "aplicados": [], "estado": "configuracion", "detalle": "Falta la clave de escritura"}
    raiz = Path(cfg.get("_root", ".")).resolve()
    proyecto = cfg["project_id"]
    _validar_proyecto(proyecto)
    cola = _cola_documental(raiz, cfg)
    if not ops and not cola.is_dir():
        return {"ok": True, "aplicados": [], "estado": "sin_cambios"}
    aplicado = _encolar_publicaciones([op for op in ops if op["accion"] == "publish"], raiz, cola) if any(
        op["accion"] == "publish" for op in ops) else []
    retiradas = [op for op in ops if op["accion"] == "revoke" and op["destino"] == cola.name]
    informe = {"ok": True, "aplicados": aplicado}
    with _informar_plazo_documental(informe):
        if retiradas:
            cfg = _config_documental(cfg, escritura=True)
            try:
                cliente, _ = _cliente_escritura(cfg)
            except ValueError as error:
                return {"ok": False, "aplicados": aplicado, "estado": "configuracion", "detalle": str(error)}
            solicitadas = {op["document_id"] for op in retiradas if op["ruta"] is None}
            if solicitadas:
                def avisar(identificador, detalle):
                    _aviso_documental({"id": identificador}, detalle)

                try:
                    adoptadas = _identidades_adoptadas(cfg) & solicitadas
                    if adoptadas:
                        remotos = _manifiesto_documental(cliente, proyecto)
                        aplicado.extend(_revocaciones_adoptadas(cliente, cfg, cola, raiz, adoptadas, remotos,
                                                                avisar=avisar))
                except ValueError as error:
                    for identificador in sorted(solicitadas):
                        avisar(identificador, str(error))
            for op in retiradas:
                if op["ruta"] is None:
                    continue
                if _aprobado(raiz, op["ruta"])["status"] != "not_found":
                    continue
                resultado = _encolar_revocacion(cliente, cfg, cola, op["document_id"], ruta=op["ruta"],
                                                prueba=op.get("prueba"))
                if resultado["ok"]:
                    aplicado.append(op["id"])
                else:
                    _aviso_documental(op, resultado["detalle"])
        informe["entrega"] = _drenar_documental(cola, cfg)
        informe["estado"] = "encolado" if aplicado else "sin_cambios"
    return informe


class _EpisodioInvalido(ValueError):
    def __init__(self, ruta, motivo):
        super().__init__(f"{ruta}: {motivo}")


@lru_cache(maxsize=2)
def _esquema_episodico(version):
    validador = _motor_entrega()._cargar_compartido("schema-subset")
    ruta = Path(__file__).with_name("kairos_assets") / f"{version}.schema.json"
    return validador, validador.load_schema(ruta)


def _texto_episodico(valor, ruta, minimo, maximo):
    if not isinstance(valor, str) or not minimo <= len(valor) <= maximo:
        raise _EpisodioInvalido(ruta, f"Se esperaba texto de {minimo} a {maximo} caracteres")
    return valor


def _fecha_episodica(valor, ruta):
    campos = _FECHA_RFC3339.fullmatch(valor) if isinstance(valor, str) else None
    if campos is None:
        raise _EpisodioInvalido(ruta, "Se esperaba una fecha RFC 3339 con zona horaria")

    zona = campos["zona"]
    if zona in ("Z", "z"):
        zona = "+00:00"
    elif len(zona) == 5:
        zona = zona[:3] + ":" + zona[3:]
    iso = f"{campos['dia']}T{campos['hora']}:{campos['segundos'] or '00'}"
    if campos["fraccion"]:
        # fromisoformat de Python 3.9 y 3.10 requiere 3 o 6 cifras.
        iso += "." + campos["fraccion"][:6].ljust(6, "0")
    try:
        return datetime.fromisoformat(iso + zona)
    except ValueError:
        raise _EpisodioInvalido(ruta, "Se esperaba una fecha RFC 3339 con zona horaria") from None


def _redactar_episodio(valor, ruta):
    redactor = _motor_entrega()._cargar_compartido("redact")
    try:
        return redactor.redactar_estructura_para(valor, _MARCADOR)
    except (redactor.RedaccionInvalida, UnicodeError):
        raise _EpisodioInvalido(ruta, "No se pudo redactar el contenido") from None


def _identificador_episodico(valor, ruta, maximo=200):
    valido = _texto_episodico(valor, ruta, 1, maximo)
    if _redactar_episodio(valido, ruta) != valido or _MARCADOR in valido:
        raise _EpisodioInvalido(ruta, "El identificador parece contener un secreto")
    return valido


def _campos_identidad_episodica(episodio, sesion):
    if sesion:
        return "session_id", "id_entrada"
    return "slug", "tarea" if episodio["origen"] == "tarea" else "artefacto"


def _identidades_episodicas(episodio, proyecto, sesion):
    primero, segundo = (_texto_episodico(episodio.get(campo), f"/{campo}", 1, 200)
                        for campo in _campos_identidad_episodica(episodio, sesion))
    if sesion:
        origen = ("sesion", primero, segundo)
    else:
        clase = episodio["origen"]
        slug, referencia = primero, segundo
        ocurrencia = episodio.get("ocurrencia")
        if type(ocurrencia) is not int or ocurrencia < 1:
            raise _EpisodioInvalido("/ocurrencia", "Se esperaba un entero positivo")
        if clase == "tarea":
            origen = ("hito", slug, clase, referencia, episodio["estado"], ocurrencia)
        else:
            if clase == "retro" and referencia != "retro.md":
                raise _EpisodioInvalido("/artefacto", "Se esperaba retro.md")
            if clase in {"decision", "retro"} and ocurrencia != 1:
                raise _EpisodioInvalido("/ocurrencia", "Se esperaba la ocurrencia 1 del artefacto")
            origen = ("hito", slug, clase, referencia, ocurrencia)
    nombre = json.dumps((proyecto, *origen), ensure_ascii=True, separators=(",", ":"))
    prefijo = "custom-agents:kairos:episodio"
    return (str(uuid5(NAMESPACE_URL, f"{prefijo}:event:{nombre}")),
            str(uuid5(NAMESPACE_URL, f"{prefijo}:item:{nombre}")))


def _contenido_hito(episodio):
    contenido = episodio.get("content")
    if not isinstance(contenido, str):
        raise _EpisodioInvalido("/payload/content", "Se esperaba texto")
    if episodio["origen"] != "decision":
        return contenido
    if episodio.get("artefacto") == "evaluation.md":
        fila = re.search(r"^\|[ \t]*(?:\*\*)?Decisión(?:\*\*)?[ \t]*\|([^\r\n]+)\|[ \t]*$", contenido, re.M)
        return (fila[1].strip() or None) if fila else None
    if episodio.get("artefacto") == "design.md":
        partes = re.split(r"^---[ \t]*\r?$", contenido, maxsplit=2, flags=re.M)
        if len(partes) == 3 and not partes[0] and re.search(
            r"^estado:[ \t]*aprobado[ \t]*(?:#[^\r\n]*)?\r?$", partes[1], re.M
        ):
            return partes[2].strip() or "Diseño aprobado."
        return None
    raise _EpisodioInvalido("/artefacto", "Origen de decisión desconocido")


def _extracto_episodico(texto, limite):
    if len(texto) <= limite:
        return texto
    # El corte puede partir una asignación o su marcador de redacción.
    redactor = _motor_entrega()._cargar_compartido("redact")
    try:
        extracto = redactor.redactar_para(texto[:limite - len(_MARCADOR)], _MARCADOR)
    except redactor.RedaccionInvalida:
        return _MARCADOR
    return extracto if len(extracto) <= limite else _MARCADOR


def _resumen_estructurado(continuidad, contenido):
    if not isinstance(continuidad, dict):
        raise _EpisodioInvalido("/continuidad", "Se esperaba un objeto")
    campos = {
        "request": continuidad.get("peticion") or continuidad.get("objetivo"),
        "investigated": continuidad.get("investigado"),
        "learned": continuidad.get("aprendido"),
        "completed": continuidad.get("completado") or continuidad.get("punto_actual") or contenido,
        "next_steps": continuidad.get("siguientes_pasos"),
    }
    pasos = campos["next_steps"]
    if isinstance(pasos, list) and all(isinstance(paso, str) for paso in pasos):
        campos["next_steps"] = "\n".join(pasos)
    return {"schema_version": _RESUMEN_SESION,
            **{campo: _extracto_episodico(valor, 4000) if isinstance(valor, str) and valor
               else valor or "Sin datos registrados."
               for campo, valor in campos.items()}}


def _validar_estructura_episodica(estructura, version):
    prefijo = "/payload/structured"
    validador, esquema = _esquema_episodico(version)
    error = validador.validate(estructura, esquema)
    if error is not None:
        ruta, regla = error
        raise _EpisodioInvalido(prefijo + ruta, f"Esquema {version} ({regla})")
    if version == _OBSERVACION:
        for i, hecho in enumerate(estructura["facts"]):
            if hecho["evidence_quote"] not in estructura["narrative"]:
                raise _EpisodioInvalido(f"{prefijo}/facts/{i}/evidence_quote", "Cita ausente de narrative")


def _validar_hechos_episodicos(payload):
    if "facts" not in payload:
        return
    hechos = payload["facts"]
    if not isinstance(hechos, list) or len(hechos) > 30:
        raise _EpisodioInvalido("/payload/facts", "Se esperaba una lista de hasta 30 hechos")
    fuente = "\n".join(payload.get(campo, "") for campo in ("content", "problem", "correction"))
    for i, hecho in enumerate(hechos):
        ruta = f"/payload/facts/{i}"
        if not isinstance(hecho, dict) or hecho.keys() - _LIMITES_HECHO.keys() - set(_FECHAS_HECHO):
            raise _EpisodioInvalido(ruta, "Campos de hecho inválidos")
        for campo, limite in _LIMITES_HECHO.items():
            _texto_episodico(hecho.get(campo), f"{ruta}/{campo}", 1, limite)
        if hecho["evidence_quote"] not in fuente:
            raise _EpisodioInvalido(f"{ruta}/evidence_quote", "Cita ausente del contenido, problema y corrección")
        fechas = [_fecha_episodica(hecho[campo], f"{ruta}/{campo}")
                  for campo in _FECHAS_HECHO if hecho.get(campo) is not None]
        if len(fechas) == 2 and fechas[1] < fechas[0]:
            raise _EpisodioInvalido(ruta, "Intervalo de validez invertido")


_ROTULOS_HITO = {"design.md": "Diseño", "evaluation.md": "Evaluación", "retro.md": "Retro"}
_CATEGORIAS_HITO = {"tarea": "tarea", "veredicto": "revision", "decision": "decision", "retro": "leccion"}


def _iniciativa_del_hito(episodio):
    slug = episodio.get("slug")
    return re.sub(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}-", "", slug) if isinstance(slug, str) else None


def _titulo_de_documento(contenido):
    for linea in contenido.splitlines() if isinstance(contenido, str) else ():
        if linea.startswith("# ") and linea[2:].strip():
            return linea[2:].strip()
    return None


def _titulo_del_hito(episodio, contenido):
    """«<iniciativa> · <Diseño|Evaluación|Retro>: <título>» para los hitos de un documento; los demás conservan el suyo."""
    iniciativa, artefacto = _iniciativa_del_hito(episodio), episodio.get("artefacto")
    rotulo = _ROTULOS_HITO.get(artefacto)
    if not iniciativa or not rotulo or episodio.get("origen") not in ("decision", "retro"):
        return None
    return f"{iniciativa} · {rotulo}: {_titulo_de_documento(contenido) or artefacto}"


def _etiquetas_del_hito(episodio):
    iniciativa = _iniciativa_del_hito(episodio)
    artefacto = episodio.get("artefacto") or ("tasks.md" if episodio.get("origen") == "tarea" else None)
    categoria = _CATEGORIAS_HITO.get(episodio.get("origen"))
    if not iniciativa or not artefacto or not categoria:
        return [], None
    return [f"iniciativa:{iniciativa}"[:100], f"artefacto:{artefacto}"[:100], f"categoria:{categoria}"], categoria


_SEGMENTO_CITA = r"[\w .,@+\-\[\]()$*]+"
_RUTA_REPO_CITA = re.compile(rf"{_SEGMENTO_CITA}(?:/{_SEGMENTO_CITA})*")
_SEPARADORES_CITA = re.compile(r"[\s`'\",;]+")


def _cita_segura(cita):
    """Defensa en profundidad: ninguna secuencia con forma de ruta que no sea una ruta del repo admitida (fail-closed)."""
    for token in _SEPARADORES_CITA.split(cita):
        token = token.strip("([{<)]}>.:!?")
        if not token or not token.strip("/\\"):
            continue
        con_forma = ("/" in token or "\\" in token or "file:" in token.lower() or re.match(r"~.", token)
                     or re.match(r"[A-Za-z]:", token))
        if not con_forma:
            continue
        if (token[0] in "/~$" or re.match(r"[A-Za-z]:", token) or "${" in token or re.search(r"%[^%/\s]+%", token)
                or ":" in token or "\\" in token or not _RUTA_REPO_CITA.fullmatch(token)
                or any(not parte.strip(" .") or parte in (".", "..") for parte in token.split("/"))):
            return False
    return True


_INVISIBLES_INICIALES = re.compile(r"^[\s\x00-\x1f\x7f\u200b-\u200f\u2028-\u202f\u2060-\u206f\ufeff]+")


def _sin_invisibles(texto):
    """Quita lo que `strip()` no ve (BOM, marcas de dirección, controles) antes de mirar si la ruta es absoluta."""
    return _INVISIBLES_INICIALES.sub("", texto)


def _hechos_de_relaciones(episodio, existentes, espacio):
    """(hechos, lineas) de las `relaciones` del hito que caben en `espacio` caracteres del `content`: hasta 30 en total, las de la iniciativa primero y las de fichero
    (`toca`) al final. Cada cita es una linea redactada que se anade al `content`, asi que figura literal en el."""
    relaciones = episodio.get("relaciones")
    if not isinstance(relaciones, list) or not relaciones:
        return [], []
    iniciativa = _iniciativa_del_hito(episodio)
    candidatas = []
    for r in relaciones:
        if not isinstance(r, dict) or r.get("predicado") not in _PREDICADOS_HECHO:
            continue
        valores = [r.get("sujeto"), r.get("objeto"), r.get("evidencia")]
        if not all(isinstance(v, str) and v.strip() for v in valores) or "\n" in valores[2] or "\r" in valores[2]:
            continue
        if not _cita_segura(valores[2]):
            continue                                                        # CWE-200: la cita no lleva rutas personales
        if _RUTA_ABSOLUTA.match(_sin_invisibles(r["sujeto"])) or _RUTA_ABSOLUTA.match(_sin_invisibles(r["objeto"])):
            continue                                                        # CWE-200: ni rutas absolutas ni del home
        rango = 2 if r["predicado"] == "toca" else 0 if iniciativa in (r["sujeto"], r["objeto"]) else 1
        candidatas.append((rango, r))
    candidatas.sort(key=lambda par: par[0])
    hechos, lineas, vistos = [], [], set()
    for _, r in candidatas:
        if len(existentes) + len(hechos) >= _MAX_HECHOS:
            break
        sujeto, objeto, cita = (_redactar_episodio(r[campo], f"/relaciones/{campo}").strip()
                                for campo in ("sujeto", "objeto", "evidencia"))
        hecho = {"subject": sujeto[:_LIMITES_HECHO["subject"]], "predicate": r["predicado"],
                 "object": objeto[:_LIMITES_HECHO["object"]], "evidence_quote": cita[:_LIMITES_HECHO["evidence_quote"]]}
        clave = tuple(hecho.values())
        if not all(hecho.values()) or clave in vistos:
            continue
        nueva = hecho["evidence_quote"] not in lineas
        coste = (len(hecho["evidence_quote"]) + 1 if nueva else 0) + (0 if lineas else len(_ENCABEZADO_RELACIONES))
        if coste > espacio:
            continue                                                        # no cabe: el hito sale con menos relaciones
        espacio -= coste
        vistos.add(clave)
        hechos.append(hecho)
        if nueva:
            lineas.append(hecho["evidence_quote"])
    return hechos, lineas


def _payload_episodico(episodio, sesion, contenido):
    titulo = f"Sesión {episodio['fecha']}" if sesion else episodio.get("artefacto", episodio.get("tarea"))
    titulo_hito = None if sesion else _titulo_del_hito(episodio, contenido)
    base = {"title": titulo_hito or episodio.get("title", titulo), "content": contenido,
            **{campo: episodio[campo] for campo in ("problem", "correction") if campo in episodio}}
    limites = {"title": 500, "content": 100_000, "problem": 10_000, "correction": 10_000}
    for campo, valor in base.items():
        ruta = f"/payload/{campo}"
        base[campo] = _texto_episodico(_redactar_episodio(valor, ruta), ruta, 0, limites[campo])
    if "facts" in episodio:
        base["facts"] = _redactar_episodio(episodio["facts"], "/payload/facts")
    if not sesion:
        previos = base.get("facts") if isinstance(base.get("facts"), list) else []
        hechos, lineas = _hechos_de_relaciones(episodio, previos, 100_000 - len(base["content"]))
        if hechos:
            base["content"] = _texto_episodico(base["content"] + _ENCABEZADO_RELACIONES + "\n".join(lineas),
                                               "/payload/content", 0, 100_000)
            base["facts"] = previos + hechos
    _validar_hechos_episodicos(base)

    version = _RESUMEN_SESION if sesion else _OBSERVACION
    if "structured" in episodio:
        estructura = _redactar_episodio(episodio["structured"], "/payload/structured")
    elif sesion:
        continuidad = _redactar_episodio(episodio.get("continuidad", {}), "/continuidad")
        estructura = _resumen_estructurado(continuidad, base["content"])
    else:
        estructura = {"schema_version": version, "type": _HITOS[episodio["origen"]][1],
                      "title": _extracto_episodico(base["title"], 200),
                      "narrative": _extracto_episodico(base["content"], 20_000),
                      "facts": [], "concepts": [], "files_read": [], "files_modified": []}
    _validar_estructura_episodica(estructura, version)
    payload = {**base, "validation_status": "observed", "structured": estructura}
    etiquetas, categoria = ([], None) if sesion else _etiquetas_del_hito(episodio)
    if etiquetas:
        payload["tags"] = [_texto_episodico(_redactar_episodio(e, "/payload/tags"), "/payload/tags", 1, 100)
                           for e in etiquetas]
        payload["category"] = categoria   # `payload.category` (cadena de hasta 200), confirmado por Kairos; sin condicion
    return payload


def _sobre_episodico(episodio, proyecto, sesion, event_id, item_id, contenido, clave):
    if "fields" in episodio:
        raise _EpisodioInvalido("/fields", "Campo ajeno a un evento episódico")
    fecha = episodio.get("fecha")
    _fecha_episodica(fecha, "/occurred_at")
    evento = {"event_id": event_id, "item_id": item_id, "version": 1, "project_id": proyecto,
              "session_id": _identificador_episodico(episodio.get("session_id", item_id), "/session_id"),
              "agent_id": _identificador_episodico(episodio.get("agent_id", "custom-agents"), "/agent_id"),
              "event_type": "summary" if sesion else _HITOS[episodio["origen"]][0],
              "occurred_at": fecha, "generate": False,
              "payload": _payload_episodico(episodio, sesion, contenido)}
    try:
        cuerpo = json.dumps(_mensaje_mcp(clave, "remember", {"event": evento}), ensure_ascii=False,
                            sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (TypeError, ValueError):
        raise _EpisodioInvalido("/payload", "El evento no se pudo serializar como JSON UTF-8") from None
    if len(cuerpo) > _LIMITE_CUERPO:
        raise _EpisodioInvalido("/payload", f"El cuerpo HTTP supera {_LIMITE_CUERPO} bytes")
    return {"grupo": item_id, "event_id": event_id, "orden": 1, "operacion": "remember",
                   "revision": sha256(cuerpo).hexdigest(), "cuerpo": cuerpo.decode("utf-8")}


def _fallo_episodico(cola, event_id, posicion, error):
    motor = _motor_entrega()
    causa = motor._causa_segura(str(error))
    clave = motor._hash(f"validacion:{event_id or posicion}:{causa}")
    carpeta = cola / "dead-letter"
    motor.outbox._mkdir_privado(str(carpeta), dir_raiz=str(cola))
    # Solo se conserva la causa. Así no hay un sobre inválido que reencolar.
    registro = {"status": "permanente", "causa": causa, "event_id": event_id, "intentos": 0}
    motor.outbox._escribir_atomico(str(carpeta / f"{clave}.causa.json"), json.dumps(registro, ensure_ascii=False),
                                   dir_raiz=str(cola))
    return registro


def capturar(episodios, cfg):
    """Prepara y encola episodios locales mediante la función opcional del adaptador."""
    proyecto = cfg.get("project_id")
    _validar_proyecto(proyecto)
    cola = _cola_episodica(Path(cfg.get("_root", ".")).resolve(), cfg)
    encolados, fallos, lote, sin_enviar = [], [], {}, {}
    preparada = False
    motor = _motor_entrega()
    for posicion, episodio in enumerate(episodios):
        event_id = None
        fallo = None
        try:
            if not isinstance(episodio, dict) or episodio.get("tipo") not in ("sesion", "hito"):
                raise _EpisodioInvalido("/tipo", "Se esperaba una sesión o un hito")
            sesion = episodio["tipo"] == "sesion"
            if not cfg.get("journal" if sesion else "hitos", False):
                continue
            if not sesion:
                origen = episodio.get("origen")
                if not isinstance(origen, str) or origen not in _HITOS:
                    raise _EpisodioInvalido("/origen", "Clase de hito desconocida")
                if origen == "tarea" and episodio.get("estado") != "completado":
                    continue
            identidad, item_id = _identidades_episodicas(episodio, proyecto, sesion)
            clave = _clave_entrega(identidad, 1, "remember")
            if clave in lote or motor.contiene(cola, clave):
                continue
            for campo in _campos_identidad_episodica(episodio, sesion):
                _identificador_episodico(episodio[campo], f"/{campo}")
            if sesion and (motivo := _capturada_fuera(episodio.get("session_id"), episodio.get("fecha"), cfg)):
                sin_enviar[motivo] = sin_enviar.get(motivo, 0) + 1
                continue
            event_id = identidad
            contenido = episodio.get("resumen") if sesion else _contenido_hito(episodio)
            if not sesion and contenido is None:
                continue
            sobre = _sobre_episodico(episodio, proyecto, sesion, event_id, item_id, contenido, clave)
        except _EpisodioInvalido as error:
            fallo = error
        if not preparada:
            _inicializar_cola(cola)
            preparada = True
        if fallo is None:
            lote[clave] = sobre
            encolados.append(event_id)
        else:
            fallos.append(_fallo_episodico(cola, event_id, posicion, fallo))
    if lote:
        motor.encolar_lote(cola, lote.items())
    return {"ok": not fallos, "encolados": encolados, "fallos": fallos, "sin_enviar": sin_enviar}


def motivo_episodio(episodio, cfg):
    """Qu\u00e9 har\u00eda `capturar` con el episodio, sin escribir ni conectar: `{accion, motivo}`.

    `accion` es `enviar` o `descartar`. Replica el orden de decisi\u00f3n de `capturar` y solo lee la cola
    (`contiene` no lista ni lee sobres)."""
    if not isinstance(episodio, dict) or episodio.get("tipo") not in ("sesion", "hito"):
        return {"accion": "descartar", "motivo": "episodio inv\u00e1lido: se esperaba una sesi\u00f3n o un hito"}
    sesion = episodio["tipo"] == "sesion"
    if not cfg.get("journal" if sesion else "hitos", False):
        return {"accion": "descartar", "motivo": "journal desactivado" if sesion else "hitos desactivados"}
    if not sesion:
        origen = episodio.get("origen")
        if not isinstance(origen, str) or origen not in _HITOS:
            return {"accion": "descartar", "motivo": "clase de hito desconocida"}
        if origen == "tarea" and episodio.get("estado") != "completado":
            return {"accion": "descartar", "motivo": "tarea no completada"}
    try:
        _validar_proyecto(cfg.get("project_id"))
        identidad, _ = _identidades_episodicas(episodio, cfg["project_id"], sesion)
        for campo in _campos_identidad_episodica(episodio, sesion):
            _identificador_episodico(episodio[campo], f"/{campo}")
    except (_EpisodioInvalido, ValueError, KeyError) as error:
        return {"accion": "descartar", "motivo": f"episodio inv\u00e1lido: {error}"}
    cola = _cola_episodica(Path(cfg.get("_root", ".")).resolve(), cfg)
    if _motor_entrega().contiene(cola, _clave_entrega(identidad, 1, "remember")):
        return {"accion": "descartar", "motivo": "ya est\u00e1 en la cola"}
    if sesion and (motivo := _capturada_fuera(episodio.get("session_id"), episodio.get("fecha"), cfg)):
        return {"accion": "descartar", "motivo": motivo}
    if not sesion and _contenido_hito(episodio) is None:
        return {"accion": "descartar", "motivo": "sin contenido"}
    return {"accion": "enviar", "motivo": "nuevo en la cola"}


def politica_captura(cfg):
    """Sondea con la clave de escritura y distingue denegación de fallo de la sonda."""
    if not _puede_escribir(cfg):
        return {"permitida": False, "detalle": "Sin clave de escritura"}
    try:
        cliente, _ = _cliente_escritura(_config_documental(cfg, escritura=True))
    except ValueError as error:
        # Con código, la causa es de la entrega: se concilia para que lo que espera en la cola quede contado.
        return {"permitida": False, "detalle": str(error), "conciliar": isinstance(error, _EntregaFrenada)}
    respuesta = cliente.call_tool("capture_policy", {"project_id": cfg["project_id"]})
    if "error" in respuesta:
        # Un fallo de configuración también frena lo que ya esperaba: se concilia para que quede contado.
        return {"permitida": False, "detalle": _motivo_mcp(respuesta),
                "conciliar": respuesta.get("status") == "configuracion"}
    politica = _resultado_estructurado(respuesta)
    if politica.get("project_id") != cfg["project_id"]:
        return {"permitida": False, "detalle": "Política de un proyecto distinto o no identificado"}
    detalle, _ = _restriccion_captura(politica)
    return {"permitida": detalle is None, "detalle": detalle, "modo": politica.get("capture_mode"),
            "conciliar": politica.get("capture_mode") in ("off", "summary", "full")
            and type(politica.get("capture_allowed")) is bool}


def drenar_episodios(cfg, *, solo_conciliar=False):
    """Procesa la cola episódica, incluso tras apagar la captura."""
    cola = _cola_episodica(Path(cfg.get("_root", ".")).resolve(), cfg)
    return _drenar_cola(cola, cfg, solo_conciliar=solo_conciliar)



def _encolar_publicaciones(ops, raiz, cola):
    motor = _motor_entrega()
    versiones = _directorio_versiones(cola)
    io = _io_versiones()
    aplicado = []
    for op in ops:
        if op["destino"] != cola.name:
            _aviso_documental(op, "Cambió el destino. Vuelve a planificar la publicación")
            continue
        sobre = op["sobre"]
        with io.locked(versiones, float("inf"), initialize=True, wait=1):
            lectura = _aprobado(raiz, op["ruta"])
            if (lectura.get("sha256") != op["huella"]
                    or _recibo_canonico(raiz, _leer_recibo_documental(raiz, op["recibo"])) != (op["ruta"], op["huella"])):
                _aviso_documental(op, f"La entrada o su recibo cambió. {_REAPROBAR}")
                continue
            if _tiene_lapida(cola, sobre["grupo"]):
                _aviso_documental(op, "El documento tiene una lápida. Vuelve a planificar su nueva generación")
                continue
            cursor, firma, orden, revision = _ultima_publicacion(cola, sobre["grupo"])
            if revision != sobre["revision"]:
                if sobre["orden"] != orden + 1:
                    raise OSError("Cambió la versión documental. Vuelve a planificar la publicación")
                orden = sobre["orden"]
                intento = _intento_publicacion(cola, sobre["grupo"], orden)
                if intento != sobre.get("intento"):
                    raise OSError("Cambió el intento documental. Vuelve a planificar la publicación")
                ruta = motor.encolar(cola, _clave_publicacion(sobre["grupo"], orden, intento), sobre)
                revision = _revision_del_sobre(ruta, sobre["grupo"], orden)
                if revision != sobre["revision"]:
                    raise OSError("Otra revisión ocupa la versión documental. Vuelve a planificar la publicación")
                if op.get("generacion", 1) > 1 and orden == 1:
                    _aviso_documental(op, f"Lápida confirmada. Publicación en la generación {op['generacion']}")
            intento = _intento_publicacion(cola, sobre["grupo"], orden)
            raw = json.dumps([orden, revision, intento] if intento else [orden, revision]).encode("ascii")
            io.write(cursor, raw, float("inf"), expected=firma)
        aplicado.append(op["id"])
    return aplicado


def _inicializar_cola(cola):
    cola.mkdir(parents=True, exist_ok=True)
    _io_versiones().dirs(cola)
    try:
        with (cola / ".gitignore").open("x", encoding="utf-8") as archivo:
            archivo.write("*\n")
    except FileExistsError:
        pass


def _directorio_versiones(cola):
    _inicializar_cola(cola)
    versiones = cola / ".versiones"
    _motor_entrega()._ruta_estado_privada(versiones)
    return versiones


def _drenar_documental(cola, cfg):
    return _drenar_cola(cola, cfg, sonda=probar_acceso)


def _drenar_cola(cola, cfg, *, sonda=None, solo_conciliar=False):
    try:
        opciones = _config_documental(cfg, escritura=True)
        opciones["_enlace"] = _EnlaceDelDrenaje()   # si no está autorizado, lo dice el primer registro y queda contado
        _, huella = _cliente_escritura(opciones, comprobar=False)
    except ValueError as error:
        return {"motivo": "configuracion", "detalle": str(error)}
    consumidor = SimpleNamespace(probar_acceso=sonda, estado_remoto=estado_remoto, enviar=enviar)
    opciones["huella_credencial"] = huella
    return _motor_entrega().drenar(cola, consumidor, opciones, time, max_registros=_MAX_REGISTROS_DOCUMENTALES,
                                  max_segundos=opciones["_deadline_at"] - monotonic(),
                                  solo_conciliar=solo_conciliar)


class _EnlaceDelDrenaje:
    """La comprobación del enlace, una por drenaje. Es un objeto y no un booleano: la configuración no puede traerlo."""
    fallo = comprobado = None


def _comprobar_enlace(cliente, cfg):
    """Lanza `_EntregaFrenada` si kairos-mem no está enlazado a la instancia configurada o no se permite salir a ella.

    Usa lo que `status` sabe sin red. El repositorio trae la configuración y puede traer el enlace: si no coinciden, o el
    servidor es remoto y no se autorizó, no sale nada."""
    respuesta = cliente.status(online=False)
    if "error" in respuesta:
        codigo = respuesta["error"] if respuesta["error"] in _CAUSAS_ENTREGA else "kairos_mem"
        raise _EntregaFrenada(codigo, respuesta["causa"])
    datos, codigo = respuesta["datos"], None
    if not datos.get("resource"):
        codigo = "resource_mismatch"
    elif cfg.get("base_url") and _instancia(datos["resource"]) != _instancia(cfg["base_url"]):
        codigo = "instancia_distinta"
    else:
        try:
            _validar_url(datos["resource"], cfg.get("allow_remote") is True)
        except ValueError:
            codigo = "instancia_no_autorizada"
    if codigo:
        motivo, remedio = _CAUSAS_ENTREGA[codigo]
        raise _EntregaFrenada(codigo, f"{motivo}. {remedio}. {_datos_enlace(cfg, datos)}")


def _cliente_escritura(cfg, *, comprobar=True):
    """(cliente, huella de la credencial). Con kairos-mem comprueba antes el enlace, una sola vez por drenaje."""
    proyecto = cfg.get("project_id")
    _validar_proyecto(proyecto)
    if _modo_mem(cfg):
        try:
            cliente = _cliente_kairos_mem(cfg)
        except KairosMemError as error:
            raise _EntregaFrenada("kairos_mem", str(error)) from None
        memo = cfg.get("_enlace")
        memo = memo if isinstance(memo, _EnlaceDelDrenaje) else _EnlaceDelDrenaje()
        if comprobar and not memo.comprobado:
            try:
                _comprobar_enlace(cliente, cfg)
            except _EntregaFrenada as error:
                memo.fallo = error
            except KairosMemError as error:
                memo.fallo = _EntregaFrenada("kairos_mem", str(error))
            memo.comprobado = True
        if comprobar and memo.fallo:
            raise memo.fallo
        return cliente, sha256(f"kairos-mem:{proyecto}".encode("ascii")).hexdigest()
    remota = cfg.get("allow_remote", False)
    if type(remota) is not bool:
        raise ValueError("`allow_remote` debe ser booleano")
    _validar_url(cfg.get("base_url"), remota)
    clave = _leer_clave(cfg, "write_key_file", Path(cfg.get("_root", ".")).resolve())
    huella = sha256(clave.encode("ascii")).hexdigest()
    if cfg.get("huella_credencial", huella) != huella:
        raise ValueError("Cambió la clave de escritura. Inicia otro drenaje con su huella actual")
    mcp, reglas = _recursos_mcp()
    url, endpoint_exacto = _base_mcp(cfg, mcp)
    cliente = mcp.McpClient(url, bearer=clave, allow_remote=remota, exact_endpoint=endpoint_exacto,
                            deadline_at=cfg.get("_deadline_at"), error_rules=reglas)
    return cliente, huella


def _fallo_documental(respuesta, herramienta, *, escritura=False):
    estado = respuesta["status"]
    http = respuesta.get("http_status")
    error = respuesta["error"]
    mensaje = respuesta.get("message", "")
    prefijo = f"Error executing tool {herramienta}: "
    resultado = {campo: respuesta[campo] for campo in ("http_status", "retry_after", "solo_registro") if campo in respuesta}
    if estado == "configuracion":
        resultado["codigo"] = ("call_rejected" if respuesta.get("solo_registro") else
                               error if error in _DEFINITIVOS_MEM else "acceso")
    codigo = re.search(r"\[code=(rate_limited|quota_exceeded) retry_after=[1-9][0-9]*\]\Z", mensaje)
    if codigo and "retry_after" in resultado:
        resultado["error_code"] = codigo[1]
    elif error == "transient" and respuesta.get("server_code") in ("rate_limited", "quota_exceeded"):
        resultado["error_code"] = respuesta["server_code"]
    if error in ("destination_rejected", "redirect"):
        estado = "configuracion"
    if escritura:
        if error == "rejected" and http == 409 and respuesta.get("server_code") == "conflict":
            # Igual que el conflicto de la vía MCP: el motor concilia con `estado_remoto` en vez de descartar.
            return {"status": "incierto", "error_code": "conflict"}
        if http == 422 and error == "http_error":
            # El servidor rechaza la entrada antes de persistirla. No repetir los mismos bytes.
            return {**resultado, "status": "permanente",
                    "causa": "Kairos rechazó la entrada (HTTP 422). Corrige el contenido y revisa la política de privacidad."}
        if mensaje == prefijo + "Conflicting event or version":
            return {"status": "incierto", "error_code": "conflict"}
        if (http in (502, 503, 504) or mensaje == prefijo + "Memory service temporarily unavailable"
                or estado == "fallo" and error != "tool_error"):
            estado = "incierto"
    if estado == "fallo":
        estado = "permanente" if error == "tool_error" else "transitorio"
    return {**resultado, "status": estado, "causa": _motivo_mcp(respuesta)}


def _resultado_estructurado(respuesta):
    contenido = respuesta["result"].get("structuredContent")
    return contenido if isinstance(contenido, dict) else {}


def _id_del_sobre(registro):
    return registro.get("document_id", registro["grupo"])


def _leer_sobre_mcp(registro, herramienta):
    cuerpo = registro["cuerpo"].encode("utf-8")
    if len(cuerpo) > _LIMITE_CUERPO:
        raise ValueError
    mensaje = json.loads(cuerpo)
    if (mensaje["jsonrpc"] != "2.0" or type(mensaje["id"]) is not int or mensaje["method"] != "tools/call"
            or mensaje["params"]["name"] != herramienta):
        raise ValueError
    return cuerpo, mensaje


def _cuerpo_documental(registro, proyecto):
    try:
        identificador, version, operacion = _id_del_sobre(registro), registro["orden"], registro["operacion"]
        if (operacion not in ("publish", "revoke") or str(UUID(identificador)) != identificador
                or type(version) is not int or version < 1):
            raise ValueError
        cuerpo, mensaje = _leer_sobre_mcp(registro, f"{operacion}_document")
        argumentos = mensaje["params"]["arguments"]
        documento = argumentos["document"] if operacion == "publish" else argumentos
        if (argumentos["project_id"] != proyecto or documento["document_id"] != identificador
                or type(documento["version"]) is not int
                or documento["version"] != version):
            raise ValueError
        huella = None
        if operacion == "publish":
            huella = documento["source"]["sha256"]
            if huella != sha256(documento["content"].encode("utf-8")).hexdigest():
                raise ValueError
        return cuerpo, mensaje, huella
    except (AttributeError, KeyError, TypeError, ValueError, RecursionError):
        raise ValueError("Sobre documental incoherente con su proyecto, identidad o versión") from None


def _aprobacion_persistida(registro, documento, raiz):
    """Revalida con los bytes actuales y el recibo, también para sobres anteriores al formato."""
    aprobacion = registro.get("aprobacion")
    prefijo = "curator:operation:"
    evidencia = documento.get("validation", {}).get("evidence", [])
    operacion = next((item[len(prefijo):] for item in evidencia
                      if isinstance(item, str) and item.startswith(prefijo)), None)
    if operacion is None and aprobacion is None:
        return None
    recibo = _recibo_canonico(raiz, _leer_recibo_documental(raiz, operacion))
    if recibo is None:
        return False
    ruta, huella = recibo
    uri = documento["source"]["uri"]
    id_local = uri.partition("/")[2].rpartition("#g")[0]
    modos = ("resumen", "completo")
    if aprobacion is not None:
        if not isinstance(aprobacion, dict):
            return False
        if (aprobacion.get("id"), aprobacion.get("ruta"), aprobacion.get("huella"),
                aprobacion.get("recibo")) != (id_local, ruta, huella, operacion):
            return False
        modos = (aprobacion.get("modo"),)
    if not any(registro["revision"] == _revision_documental({"modo": modo}, huella) for modo in modos):
        return False
    if _aprobado(raiz, ruta).get("sha256") != huella:
        return False
    return id_local, ruta


def _hueco_documental(cola, identificador, version):
    motor = _motor_entrega()
    anterior = version - 1
    clave = motor._hash(_clave_publicacion(identificador, anterior, _intento_publicacion(cola, identificador, anterior)))
    ruta = motor.outbox._localizar(str(cola), clave)
    if ruta is not None and Path(ruta).parent.name in ("outbox", "processing"):
        return {"status": _tabla_documental()["gap_in_queue"]}
    causa = ("La versión documental predecesora está en dead-letter"
             if ruta is not None and Path(ruta).parent.name == "dead-letter"
             else "El servidor tiene un hueco de versión sin una predecesora en cola")
    return {"status": _tabla_documental()["gap_without_predecessor"], "causa": causa}


def _estado_jobs(jobs, recibo, *, canal="documental"):
    tabla = _tabla_documental()
    estados = tabla["job_states"]
    if not isinstance(jobs, list) or any(
        not isinstance(job, dict) or not isinstance(job.get("state"), str) for job in jobs
    ):
        return {"status": "permanente", "causa": f"Lista de jobs inválida ({canal})"}
    for job in jobs:
        if estados.get(job["state"]) == "terminal":
            codigo = job.get("error_code")
            if not isinstance(codigo, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", codigo):
                codigo = "job_failed"
            return {"status": "terminal", "recibo": recibo, "error_code": codigo}
    resultados = {estados.get(job["state"]) for job in jobs}
    if None in resultados:
        return {"status": "permanente", "causa": f"Estado de job desconocido ({canal})"}
    if "pendiente" in resultados:
        return {"status": "pendiente"}
    return {"status": tabla["all_jobs_done"], "recibo": recibo}


def probar_acceso(cfg):
    """Prueba acceso de lectura al proyecto con la clave de escritura."""
    try:
        cliente, _ = _cliente_escritura(cfg)
    except ValueError as error:
        return _frenada(error)
    respuesta = cliente.call_tool("capture_policy", {"project_id": cfg["project_id"]})
    if "error" in respuesta:
        return _fallo_documental(respuesta, "capture_policy")
    politica = _resultado_estructurado(respuesta)
    if politica.get("project_id") != cfg["project_id"] or type(politica.get("capture_allowed")) is not bool:
        return {"status": "transitorio", "causa": "Política de acceso al proyecto inválida"}
    return {"status": "completo"}


def _evento_del_sobre(registro, proyecto):
    try:
        cuerpo, mensaje = _leer_sobre_mcp(registro, "remember")
        evento = mensaje["params"]["arguments"]["event"]
        if (evento["project_id"] != proyecto or type(evento["version"]) is not int
                or type(registro["orden"]) is not int or evento["version"] != registro["orden"]
                or evento["version"] != 1
                or evento["event_id"] != registro["event_id"] or evento["item_id"] != registro["grupo"]
                or str(UUID(evento["event_id"])) != evento["event_id"]
                or str(UUID(evento["item_id"])) != evento["item_id"]
                or sha256(cuerpo).hexdigest() != registro["revision"]):
            raise ValueError
        return cuerpo, mensaje, evento
    except (AttributeError, KeyError, TypeError, ValueError, RecursionError):
        raise ValueError("Sobre episódico incoherente con su proyecto, identidad o versión") from None


def _coincide_recibo_episodico(recibo, evento):
    return (isinstance(recibo, dict) and type(recibo.get("version")) is int
            and all(recibo.get(campo) == evento[campo] for campo in ("event_id", "item_id", "version")))


def _estado_episodico(cliente, proyecto, evento):
    respuesta = cliente.call_tool("event_status", {"project_id": proyecto, "event_id": evento["event_id"]})
    if "error" in respuesta:
        return _fallo_documental(respuesta, "event_status")
    remoto = _resultado_estructurado(respuesta)
    if "receipt" not in remoto and remoto.get("found") is False:
        return {"status": "ausente"}
    recibo = remoto.get("receipt")
    if not _coincide_recibo_episodico(recibo, evento):
        return {"status": "permanente", "causa": "Recibo episódico inválido"}
    estado = recibo.get("status")
    if estado in ("duplicate", "superseded"):
        codigo = recibo.get("error_code")
        if not isinstance(codigo, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", codigo):
            codigo = estado
        return {"status": "terminal", "recibo": recibo, "error_code": codigo}
    if estado != "accepted":
        return {"status": "permanente", "causa": "Estado de recibo episódico desconocido"}
    return _estado_jobs(remoto.get("jobs"), recibo, canal="episódico")


def estado_remoto(registro, cfg):
    """Concilia con el estado remoto que corresponde al sobre persistido."""
    try:
        cliente, huella = _cliente_escritura(cfg)
    except ValueError as error:
        return _frenada(error)
    proyecto = cfg["project_id"]
    episodico = registro.get("operacion") == "remember"
    try:
        if episodico:
            _, _, evento = _evento_del_sobre(registro, proyecto)
        else:
            _, _, hash_local = _cuerpo_documental(registro, proyecto)
    except ValueError as error:
        return {"status": "permanente", "causa": str(error)}
    if episodico:
        return _estado_episodico(cliente, proyecto, evento)
    identificador, version, operacion = _id_del_sobre(registro), registro["orden"], registro["operacion"]
    tabla = _tabla_documental()
    cola = _cola_documental(Path(cfg.get("_root", ".")).resolve(), cfg)
    if operacion == "publish" and registro.get("intento") != _intento_publicacion(cola, identificador, version):
        return {"status": "terminal", "error_code": "approval_obsolete"}
    respuesta = cliente.call_tool("document_status", {"project_id": proyecto, "document_id": identificador})
    if "error" in respuesta:
        if respuesta.get("message") == "Error executing tool document_status: Resource not found":
            acceso = cfg.get("acceso_probado")
            if callable(acceso) and acceso(huella, proyecto):
                if version == 1:
                    return {"status": tabla["previous_version"]}
                return _hueco_documental(cola, identificador, version)
        return _fallo_documental(respuesta, "document_status")
    remoto = _resultado_estructurado(respuesta)
    version_remota, borrado = remoto.get("version"), remoto.get("deleted")
    if (remoto.get("project_id") != proyecto or remoto.get("document_id") != identificador
            or type(version_remota) is not int or version_remota < 1 or type(borrado) is not bool):
        return {"status": "permanente", "causa": "Estado remoto documental inválido"}
    recibo = {"document_id": identificador, "version": version_remota, "deleted": borrado}
    if borrado:
        _recordar_lapida(cola, registro, cfg)
        return {"status": tabla["deleted"][operacion], "recibo": recibo}
    if version_remota > version:
        return {"status": tabla["superseded"], "recibo": recibo}
    if version_remota == version - 1:
        return {"status": tabla["previous_version"]}
    if version_remota < version - 1:
        return _hueco_documental(cola, identificador, version)
    if operacion == "revoke" or remoto.get("source_sha256") != hash_local:
        return {"status": tabla["same_version_conflict"], "causa": "Conflicto de contenido en la versión remota"}
    recibo["coincidencia"] = "parcial (solo content)"
    return _estado_jobs(remoto.get("jobs"), recibo)


def enviar(registro, cfg):
    """Envía los bytes del sobre con la clave de escritura y conserva su ID MCP."""
    try:
        cliente, _ = _cliente_escritura(cfg)
    except ValueError as error:
        return _frenada(error)
    episodico = registro.get("operacion") == "remember"
    try:
        if episodico:
            cuerpo, mensaje, evento = _evento_del_sobre(registro, cfg["project_id"])
        else:
            cuerpo, mensaje, hash_local = _cuerpo_documental(registro, cfg["project_id"])
    except ValueError as error:
        return {"status": "permanente", "causa": str(error)}
    if episodico:
        motivo = (_capturada_fuera(evento.get("session_id"), evento.get("occurred_at"), cfg)
                  if evento.get("event_type") == "summary" else None)
        if motivo:
            return {"status": "terminal", "error_code": "session_captured_elsewhere", "sin_enviar": motivo}
        resultado = _enviar_sobre(cliente, cfg, cuerpo, mensaje)
        if "error" in resultado:
            return _fallo_documental(resultado, "remember", escritura=True)
        recibo = _resultado_estructurado(resultado)
        if not _coincide_recibo_episodico(recibo, evento) or recibo.get("status") != "accepted":
            return {"status": "incierto", "causa": "Recibo de escritura episódica inválido"}
        return {"status": "pendiente"}
    raiz = Path(cfg.get("_root", ".")).resolve()
    cola = _cola_documental(raiz, cfg)
    argumentos = mensaje["params"]["arguments"]
    identificador = _id_del_sobre(registro)
    fin = cfg.get("_deadline_at", float("inf"))
    aprobacion = None
    testigo = None
    if registro["operacion"] == "publish":
        aprobacion = _aprobacion_persistida(registro, argumentos["document"], raiz)
        if aprobacion is False:
            _cerrar_publicacion_obsoleta(cola, registro, fin)
            return {"status": "terminal", "error_code": "approval_obsolete"}
        if aprobacion:
            testigo = _guardar_publicacion(cola, identificador, *aprobacion, fin,
                                           prueba=[registro["orden"], hash_local])
    elif "retirada" in registro and _aprobado(raiz, registro["retirada"])["status"] != "not_found":
        return {"status": "terminal", "error_code": "approval_restored"}
    elif "adopcion" in registro:
        if identificador not in _identidades_adoptadas(cfg):
            return {"status": "terminal", "error_code": "adoption_removed"}
        if registro["adopcion"] in _aprobados_locales(raiz, fin):
            return {"status": "terminal", "error_code": "approval_restored"}
    resultado = _enviar_sobre(cliente, cfg, cuerpo, mensaje)
    recibo = _recibo_escritura(resultado, mensaje["params"]["name"], identificador, registro["orden"])
    if recibo["status"] == "pendiente":
        if registro["operacion"] == "revoke":
            _guardar_lapida(cola, identificador, fin)
        elif aprobacion:
            _guardar_publicacion(cola, identificador, *aprobacion, fin)
    elif testigo is not None and recibo["status"] != "incierto":
        _descartar_prueba_publicacion(cola, identificador, testigo, fin)
    return recibo


def _enviar_sobre(cliente, cfg, cuerpo, mensaje):
    if isinstance(cliente, ClienteKairosMem):
        parametros = mensaje["params"]
        return cliente.call_tool(parametros["name"], parametros["arguments"], write=True)
    mcp, _ = _recursos_mcp()
    # La capa HTTP pública permite enviar el mismo JSON-RPC sin serializarlo otra vez.
    respuesta = mcp.http_request(
        cliente._url, method="POST", body=cuerpo,
        headers={"Authorization": f"Bearer {cliente._bearer}", "Content-Type": "application/json",
                 "Accept": "application/json, text/event-stream"},
        allow_remote=cfg.get("allow_remote", False), write=True, deadline_at=cfg.get("_deadline_at"),
    )
    return cliente._rpc_outcome(respuesta, respuesta.get("headers", {}), mensaje, write=True, notification=False)


def _recibo_escritura(resultado, herramienta, identificador, version):
    if "error" in resultado:
        return _fallo_documental(resultado, herramienta, escritura=True)
    recibo = _resultado_estructurado(resultado)
    if (recibo.get("status") != "accepted" or recibo.get("item_id") != identificador
            or type(recibo.get("version")) is not int or recibo["version"] != version):
        return {"status": "incierto", "causa": "Recibo de escritura documental inválido"}
    # «accepted» solo confirma la recepción. El siguiente drenaje comprueba los jobs.
    return {"status": "pendiente"}


def _config_documental(cfg, *, escritura=False):
    inicio = monotonic()
    if escritura:
        ms = cfg.get("write_timeout_ms", _PLAZO_DRENAJE_DOCUMENTAL_MS)
        if type(ms) not in (int, float) or not 0 < ms < float("inf"):
            raise ValueError("`write_timeout_ms` debe ser un plazo positivo")
        fin = inicio + min(ms, _PLAZO_DRENAJE_DOCUMENTAL_MS) / 1000
    else:
        fin = _vencimiento_lectura(cfg, inicio)
    return dict(cfg, _deadline_at=min(fin, cfg.get("_deadline_at", fin)))


def _manifiesto_documental(cliente, proyecto):
    """Devuelve exclusivamente identidades de esta proyección y del proyecto pedido."""
    prefijo = f"custom-agents:{proyecto}/"
    documentos = {}
    cursores = set()
    args = {"project_id": proyecto, "limit": 50}
    while True:
        respuesta = cliente.call_tool("document_manifest", args)
        if "error" in respuesta:
            _comprobar_plazo(cliente._deadline_at)
            raise ValueError(f"Manifiesto no disponible. {_remedio_sonda(respuesta)}")
        pagina = _resultado_estructurado(respuesta)
        filas, siguiente = pagina.get("items"), pagina.get("next_cursor")
        if (not isinstance(filas, list) or len(filas) > args["limit"]
                or pagina.get("has_more") is not (siguiente is not None)
                or siguiente is not None and (not isinstance(siguiente, str) or not siguiente
                                               or not filas or siguiente in cursores)):
            raise ValueError("Paginación del manifiesto documental inválida")
        for fila in filas:
            if not isinstance(fila, dict):
                raise ValueError("Fila del manifiesto documental inválida")
            fuente = fila.get("source")
            uri = fuente.get("uri") if isinstance(fuente, dict) else None
            if not isinstance(uri, str) or not uri.startswith(prefijo):
                continue
            id_local, separador, generacion = uri[len(prefijo):].rpartition("#g")
            if not id_local or not separador or not re.fullmatch(r"[1-9][0-9]{0,17}", generacion):
                continue
            identificador = str(uuid5(NAMESPACE_URL, uri))
            if fila.get("document_id") != identificador:
                continue
            version, lapida, huella = fila.get("version"), fila.get("deleted"), fila.get("source_sha256")
            if (identificador in documentos or type(version) is not int or version < 1
                    or type(lapida) is not bool
                    or not lapida and (not isinstance(huella, str) or not _SHA256.fullmatch(huella))):
                raise ValueError("Versión, lápida o source_sha256 del manifiesto inválidos")
            documentos[identificador] = {"id": id_local, "generation": int(generacion), "version": version,
                                         "deleted": lapida, "source_sha256": huella}
        if siguiente is None:
            return documentos
        cursores.add(siguiente)
        args["cursor"] = siguiente


def _entradas_verificables(raiz, cfg, *, con_huellas=False, cache=None):
    motor = _motor_entrega()
    esquema = motor._cargar_compartido("knowledge-schema")
    taxonomia, _, _, errores = esquema.cargar_taxonomia(str(raiz))
    if errores:
        raise ValueError("Revisa la taxonomía del proyecto antes de verificar")
    cola = _cola_documental(raiz.resolve(), cfg)
    destinos = [nombre for nombre, declaracion in (taxonomia.get("backends") or {}).items()
                if declaracion.get("enabled") and declaracion.get("type") == "kairos"
                and {"base_url", "project_id"} <= (declaracion.get("config") or {}).keys()
                and _cola_documental(raiz.resolve(), declaracion["config"]) == cola]
    if len(destinos) != 1:
        raise ValueError("Declara un único backend habilitado para este destino en taxonomy.json")
    fin = cfg.get("_deadline_at", float("inf"))
    if cache is None:
        cache = {}
    lector = motor._cargar_compartido("local-read")
    fisica = raiz.resolve()
    carpetas, huellas = {}, {}
    cerrojo_carpetas = Lock()

    def comprobar():
        _comprobar_plazo(fin)

    def leer(ruta):
        relativa = Path(ruta).relative_to(raiz).as_posix()
        archivo = fisica / relativa
        carpeta = archivo.parent
        if carpeta not in carpetas:
            with cerrojo_carpetas:
                if carpeta not in carpetas:
                    try:
                        _, ancestros = lector._checked(fisica, archivo)
                    except ValueError as error:
                        raise OSError("Ruta de aprobado no verificable") from error
                    sellos = lector.windows_change_stamps(carpeta, _MAX_RECIBOS, comprobar) if os.name == "nt" else {}
                    carpetas[carpeta] = ancestros, sellos
        ancestros, sellos = carpetas[carpeta]
        sello = sellos.get(archivo.name)
        if sello:
            inodo, tamano, mtime, cambio = sello
            identidad = (ancestros[-1][1][0], inodo, stat.S_IFREG)
            generacion = (tamano, mtime)
            firma = _firma_documental(identidad, (*generacion, cambio))
        else:
            info = os.lstat(archivo)
            if lector._redirected(info) or not stat.S_ISREG(info.st_mode):
                raise OSError("Ruta de aprobado no verificable")
            identidad = lector._identity(info)
            generacion = lector._generation(info)
            if os.name == "nt":
                generacion = generacion[:2]
            firma = None if os.name == "nt" else _firma_documental(identidad, generacion)
        anterior = cache.get(relativa)
        if (firma is not None and isinstance(anterior, (list, tuple)) and len(anterior) == 3 and anterior[0] == firma
                and isinstance(anterior[1], str) and _SHA256.fullmatch(anterior[1])
                and isinstance(anterior[2], str)):
            _, huella, texto = anterior
        else:
            resultado = lector.read_text(fisica, relativa, max_bytes=_MAX_APROBADO, include_digest=True,
                                         include_identity=True, _checked_parent=carpeta,
                                         _checked_identity=identidad if sello else None)
            if (resultado["status"] != "ok" or resultado["identity"] != identidad
                    or resultado["generation"][:len(generacion)] != generacion):
                raise OSError("No se pudo leer el aprobado completo")
            huella = _huella_lf(resultado["text"])
            if firma is None:
                # Sin ChangeTime, solo los bytes de esta lectura validan la instantánea.
                firma = _firma_documental(identidad, (*resultado["generation"], huella))
            texto = resultado["text"].replace("\r\n", "\n").replace("\r", "\n")
            cache.pop(relativa, None)
            cache[relativa] = (firma, huella, texto)
        huellas[ruta] = (relativa, huella)
        return texto

    indice, errores = motor._cargar_compartido("knowledge-local").build_index(
        str(raiz), config=taxonomia, checkpoint=comprobar, read_source=leer if con_huellas else None,
        read_workers=_LECTURAS_VERIFICACION if con_huellas and not cfg.get("_read_only") else 1)
    if any(not lector._unchanged(ancestros) for ancestros, _ in carpetas.values()):
        cache.clear()
        raise OSError("La carpeta de aprobados cambió")
    for carpeta, (_, sellos) in carpetas.items():
        if sellos and sellos != lector.windows_change_stamps(carpeta, _MAX_RECIBOS, comprobar):
            cache.clear()
            raise OSError("Los aprobados cambiaron durante la comprobación")
    if errores:
        raise ValueError("Corrige el índice de entradas aprobadas antes de verificar")
    entradas, errores, _ = esquema.entradas_enrutadas(taxonomia, destinos[0], indice)
    if errores:
        raise ValueError("Corrige el routing del destino antes de verificar")
    presentes = {ruta for ruta, _ in huellas.values()}
    for ruta in cache.keys() - presentes:
        del cache[ruta]
    return (entradas, huellas, indice.keys()) if con_huellas else entradas


def _generaciones_remotas(remotos):
    generaciones = {}
    for remoto in remotos.values():
        id_local = remoto["id"]
        generaciones[id_local] = max(generaciones.get(id_local, 1), remoto["generation"])
    return generaciones


def _proyeccion_documental(entries, huellas, recibos, cola, proyecto, remotos, fin, cache, archivos):
    generaciones = _generaciones_remotas(remotos)
    proyeccion = {}
    hashes = cache["contenido"]
    presentes = set()
    for entrada in entries:
        _comprobar_plazo(fin)
        ruta, huella = huellas[entrada["ruta"]]
        operacion = recibos.get((ruta, huella))
        if operacion is None:
            _aviso_documental(entrada, _SIN_RECIBO)
            continue
        id_local = entrada["id"]
        local, _, _ = _generacion_documental(cola, proyecto, id_local, archivos=archivos)
        generacion = max(local, generaciones.get(id_local, 1))
        uri, identificador = _identidad_documental(proyecto, id_local, generacion)
        clave = f"{identificador}:{_revision_documental(entrada, huella)}:{operacion}"
        contenido = hashes.get(clave)
        if not isinstance(contenido, str) or not _SHA256.fullmatch(contenido):
            documento = _preparar_documento(entrada, operacion, uri, identificador)
            if documento is None:
                continue
            contenido = documento["source"]["sha256"]
            hashes[clave] = contenido
        presentes.add(clave)
        proyeccion[identificador] = (entrada, huella, generacion, contenido)
    for clave in hashes.keys() - presentes:
        del hashes[clave]
    return proyeccion


def _guardar_version_observada(cola, proyecto, id_local, generacion, identificador, version, revision, fin,
                               *, estado_previo=None, versiones=None, publicacion=None):
    versiones = versiones or _directorio_versiones(cola)
    io = _io_versiones()
    with io.locked(versiones, fin, initialize=True, wait=0.1):
        _comprobar_plazo(fin)
        cursor, firma, orden, anterior = _ultima_publicacion(cola, identificador)
        if estado_previo is not None and (firma, orden, anterior) != estado_previo:
            raise OSError("Cambió el cursor documental durante la reconstrucción. Vuelve a conciliar")
        if version and (not orden or estado_previo is not None and (orden, anterior) != (version, revision)):
            intento = _intento_publicacion(cola, identificador, version)
            datos = [version, revision, intento] if intento else [version, revision]
            io.write(cursor, json.dumps(datos).encode("ascii"), fin, expected=firma)
        if publicacion is not None:
            _escribir_publicacion(io, versiones, identificador, id_local, publicacion, fin)
        if generacion > 1:
            marca = _cursor_generacion(cola, proyecto, id_local)
            try:
                raw, firma = io.read(marca, 20)
                anterior = int(raw)
            except FileNotFoundError:
                firma, anterior = None, 1
            if generacion > anterior:
                io.write(marca, str(generacion).encode("ascii"), fin, expected=firma)


def _desfase_documental(identificador, motivo):
    return {"id": identificador, "motivo": f"{identificador}: {motivo}", "remedio": _RECONSTRUIR}


def _publicacion_en_cola(cola, identificador, version):
    if not version:
        return False
    motor = _motor_entrega()
    intento = _intento_publicacion(cola, identificador, version)
    clave = motor._hash(_clave_publicacion(identificador, version, intento))
    ruta = motor.outbox._localizar(str(cola), clave)
    return ruta is not None and Path(ruta).parent.name in ("outbox", "processing")


def verify(cfg):
    """Contrasta el manifiesto con las entradas aprobadas y recupera cursores perdidos."""
    desfases, pendientes = [], []
    incompleto = {"ok": False, "desfase": desfases, "aviso": _IGUALDAD_PARCIAL}
    try:
        with _informar_plazo_documental(incompleto, campo="no_verificado"):
            _verificar_documental(cfg, desfases, pendientes)
    except ValueError as error:
        return {"ok": False, "estado": "no_verificable", "desfase": [], "razon": str(error), "aviso": str(error)}
    except OSError:
        aviso = "No se pudo reconstruir el estado documental local. Revisa sus permisos y vuelve a comprobar"
        return {"ok": False, "estado": "incompleto", "desfase": [], "razon": aviso, "aviso": aviso}
    if "no_verificado" in incompleto:
        return incompleto
    resultado = {"ok": not desfases and not pendientes,
                 "estado": "desfase" if desfases else "incompleto" if pendientes else "ok",
                 "desfase": desfases, "aviso": _IGUALDAD_PARCIAL}
    if pendientes:
        resultado["no_verificado"] = "Pendiente de entrega: " + ", ".join(pendientes)
    return resultado


def _verificar_documental(cfg, desfases, pendientes):
    cfg = _config_documental(cfg)
    fin = cfg["_deadline_at"]
    cliente, _ = _cliente_escritura(cfg)
    raiz = Path(os.path.abspath(cfg.get("_root", ".")))
    proyecto = cfg["project_id"]
    cola = _cola_documental(raiz.resolve(), cfg)
    versiones = cola / ".versiones"
    try:
        _io_versiones().dirs(versiones)
        archivos = frozenset(os.listdir(versiones))
    except FileNotFoundError:
        archivos = frozenset()
    solo_lectura = cfg.get("_read_only", False)
    with _cache_verificacion(cola, fin, solo_lectura=solo_lectura) as cache:
        trabajo = fin if solo_lectura else fin - 0.25
        cfg_lectura = dict(cfg, _deadline_at=trabajo)
        # Carga el lector común antes de abrir inventarios en paralelo.
        _motor_entrega()._cargar_compartido("knowledge-local")
        with ThreadPoolExecutor(max_workers=2) as lecturas:
            manifiesto = lecturas.submit(_manifiesto_documental, cliente, proyecto)
            inventario = None
            if not solo_lectura:
                inventario = lecturas.submit(_recibos_documentales, raiz.resolve(), None, trabajo, cache["recibos"])
            entradas, huellas, ids_locales = _entradas_verificables(
                raiz, cfg_lectura, con_huellas=True, cache=cache["aprobados"])
            if inventario is None:
                aprobadas = dict(huellas[entrada["ruta"]] for entrada in entradas)
                recibos = (_recibos_documentales(raiz.resolve(), aprobadas, trabajo, cache["recibos"] or None)
                           if aprobadas else {})
            else:
                recibos = inventario.result()
            remotos = manifiesto.result()
        proyeccion = _proyeccion_documental(entradas, huellas, recibos, cola, proyecto, remotos, trabajo, cache,
                                            archivos)
    ids_proyectados = {datos[0]["id"] for datos in proyeccion.values()}
    observadas, _ = _versiones_observadas(cola)
    nuevas = {}
    buscar_sobres = any((cola / carpeta).is_dir() for carpeta in ("outbox", "processing", "done", "dead-letter"))
    desfases.extend(_desfase_documental(entrada["id"], _REAPROBAR) for entrada in entradas
                    if entrada["id"] not in ids_proyectados)
    for identificador, (entrada, huella, generacion, contenido) in proyeccion.items():
        _comprobar_plazo(fin)
        remoto = remotos.get(identificador)
        _, _, version, revision_local = _ultima_publicacion(cola, identificador, observadas=observadas,
                                                            buscar_sobres=buscar_sobres, archivos=archivos)
        sin_confirmar = remoto is None and f"{identificador}.publication" not in archivos
        if ((sin_confirmar or remoto is not None and not remoto["deleted"] and version > remoto["version"])
                and revision_local == _revision_documental(entrada, huella)
                and _publicacion_en_cola(cola, identificador, version)):
            pendientes.append(identificador)
            continue
        if remoto is None:
            desfases.append(_desfase_documental(identificador, "Documento ausente"))
            continue
        coincide = remoto["source_sha256"] == contenido
        if remoto["deleted"]:
            desfases.append(_desfase_documental(identificador, "Lápida inesperada"))
            if not cfg.get("_read_only"):
                _guardar_lapida(cola, identificador, cfg["_deadline_at"])
                _guardar_version_observada(cola, proyecto, entrada["id"], generacion, identificador,
                                           0, None, cfg["_deadline_at"])
            continue
        if version and version != remoto["version"]:
            desfases.append(_desfase_documental(identificador, "Versión documental distinta"))
        if not coincide:
            desfases.append(_desfase_documental(identificador, "source_sha256 distinto"))
        if not cfg.get("_read_only") and (not version or generacion > 1):
            revision = (_revision_documental(entrada, huella) if coincide
                        else sha256(f"manifest:{identificador}:{remoto['version']}".encode()).hexdigest())
            if generacion == 1:
                nuevas[identificador] = [remoto["version"], revision]
            else:
                _guardar_version_observada(cola, proyecto, entrada["id"], generacion, identificador,
                                           remoto["version"], revision, cfg["_deadline_at"])
    _guardar_observadas(cola, nuevas, fin)
    for identificador, remoto in remotos.items():
        _comprobar_plazo(fin)
        if identificador not in proyeccion and not remoto["deleted"]:
            desfase = _desfase_documental(identificador, "Documento vigente fuera de la proyección aprobada")
            if remoto["id"] not in ids_locales and f"{identificador}.publication" not in archivos:
                desfase["remedio"] = (f'Si confirmas la retirada, añade "{identificador}" a la lista '
                                     f'`config.{_ADOPCION}` del backend en taxonomy.json y vuelve a sincronizar')
            desfases.append(desfase)


def _cambios_rebuild(entries, raiz, cola, proyecto, remotos, fin):
    """Emite cada diferencia al encontrar su recibo, sin esperar a leerlos todos."""
    generaciones = _generaciones_remotas(remotos)
    por_ruta = {}
    redactor = _motor_entrega()._cargar_compartido("redact")
    for entrada in entries:
        _comprobar_plazo(fin)
        id_local = entrada["id"]
        local, _, _ = _generacion_documental(cola, proyecto, id_local)
        generacion = max(local, generaciones.get(id_local, 1))
        uri, identificador = _identidad_documental(proyecto, id_local, generacion)
        remoto = remotos.get(identificador, {})
        if remoto.get("deleted"):
            _guardar_lapida(cola, identificador, fin)
            generacion += 1
            uri, identificador = _identidad_documental(proyecto, id_local, generacion)
            remoto = {}
        ruta = Path(os.path.abspath(entrada["ruta"])).relative_to(raiz).as_posix()
        confirmada = False
        version = remoto.get("version", 0) + 1
        if remoto:
            contenido = redactor.redactar_para(_texto_documental(entrada), _MARCADOR)
            huella = remoto["source_sha256"]
            if sha256(contenido.encode("utf-8")).hexdigest() == huella:
                version = remoto["version"]
                marca = cola / ".versiones" / f"{identificador}.publication"
                try:
                    raw, _ = _io_versiones().read(marca, _MAX_RECIBO)
                except FileNotFoundError:
                    continue
                publicacion = json.loads(raw)
                prueba = [id_local, ruta, [version, huella]]
                if publicacion != prueba and publicacion[3:] != [prueba]:
                    continue
                confirmada = True
        por_ruta[ruta] = (entrada, generacion, uri, identificador, version, confirmada)
    if not por_ruta:
        return
    lector = _motor_entrega()._cargar_compartido("local-read")
    fisica = raiz.resolve()
    listado = lector.list_names(fisica, _RECIBOS, max_entries=_MAX_RECIBOS)
    for nombre in listado["names"]:
        _comprobar_plazo(fin)
        operacion, extension = os.path.splitext(nombre)
        if extension != ".json":
            continue
        recibo = _leer_recibo_documental(fisica, operacion)
        if recibo is None or recibo[0] not in por_ruta:
            continue
        ruta, huella = _recibo_canonico(fisica, recibo)
        entrada, generacion, uri, identificador, version, confirmada = por_ruta[ruta]
        aprobado = _aprobado(fisica, ruta)
        if aprobado.get("sha256") != huella or not _coincide_entrada(entrada, ruta, aprobado["text"]):
            continue
        documento = _preparar_documento(entrada, operacion, uri, identificador)
        if documento is None:
            raise ValueError(f"{identificador}: documento no publicable. {_REAPROBAR}")
        documento["version"] = version
        yield entrada, ruta, generacion, documento, _revision_documental(entrada, huella), confirmada
        del por_ruta[ruta]
        if not por_ruta:
            return
    raise ValueError(f"Proyección local incompleta. {_REAPROBAR}")


def rebuild(entries, cfg):
    """Reconcilia las diferencias de una instantánea completa del manifiesto."""
    aplicados, revocados = [], []
    informe = {"ok": True, "estado": "ok", "aplicados": aplicados, "revocados": revocados}
    with _informar_plazo_documental(informe):
        _reconstruir_documental(entries, cfg, aplicados, revocados)
    return informe


def _reconstruir_documental(entries, cfg, aplicados, revocados):
    cfg = _config_documental(cfg, escritura=True)
    adoptadas = set(_identidades_adoptadas(cfg))
    cliente, _ = _cliente_escritura(cfg)
    raiz = Path(os.path.abspath(cfg.get("_root", ".")))
    proyecto, fin = cfg["project_id"], cfg["_deadline_at"]
    cola = _cola_documental(raiz.resolve(), cfg)
    remotos = _manifiesto_documental(cliente, proyecto)
    versiones = None
    cambios = _cambios_rebuild(entries, raiz, cola, proyecto, remotos, fin)
    for entrada, ruta, generacion, documento, revision, confirmada in cambios:
        identificador, version = documento["document_id"], documento["version"]
        local = _ultima_publicacion(cola, identificador)
        if not confirmada:
            # El manifiesto permite recuperar la confirmación local si el plazo vence tras el POST.
            prueba = [version, documento["source"]["sha256"]]
            testigo = _guardar_publicacion(cola, identificador, entrada["id"], ruta, fin, prueba=prueba,
                                           rebuild=True)
            _comprobar_plazo(fin)
            respuesta = cliente.call_tool("publish_document", {"project_id": proyecto, "document": documento},
                                          write=True)
            recibo = _recibo_escritura(respuesta, "publish_document", identificador, version)
            if recibo["status"] != "pendiente":
                if testigo is not None and recibo["status"] != "incierto":
                    _descartar_prueba_publicacion(cola, identificador, testigo, fin)
                raise ValueError(f"{identificador}: " + recibo.get("causa", "Escritura incierta. Vuelve a conciliar"))
        versiones = versiones or _directorio_versiones(cola)
        _guardar_version_observada(cola, proyecto, entrada["id"], generacion, identificador,
                                   version, revision, fin, estado_previo=local[1:],
                                   versiones=versiones, publicacion=ruta)
        if not confirmada:
            aplicados.append(entrada["id"])
    programadas = []
    for op in _retiradas(cola, raiz.resolve(), entries, fin):
        identificador = op["document_id"]
        adoptadas.discard(identificador)
        if identificador not in remotos or remotos[identificador]["deleted"]:
            continue
        resultado = _encolar_revocacion(cliente, cfg, cola, identificador, ruta=op["ruta"],
                                        prueba=op.get("prueba"))
        if not resultado["ok"]:
            raise ValueError(f"{identificador}: {resultado['detalle']}")
        programadas.append(identificador)
    programadas.extend(_revocaciones_adoptadas(cliente, cfg, cola, raiz.resolve(), adoptadas, remotos))
    if programadas:
        _drenar_documental(cola, cfg)
        revocados.extend(identificador for identificador in programadas if _tiene_lapida(cola, identificador))


def _encolar_revocacion(cliente, cfg, cola, identificador, *, ruta=None, prueba=None, adopcion=None):
    args = {"project_id": cfg["project_id"], "document_id": identificador}
    fin = cfg["_deadline_at"]
    _comprobar_plazo(fin)
    respuesta = cliente.call_tool("document_status", args)
    if "error" in respuesta:
        _comprobar_plazo(fin)
        if respuesta.get("message") == "Error executing tool document_status: Resource not found":
            # La consulta posterior usa la misma sesión, credencial y proyecto.
            acceso = cliente.call_tool("capture_policy", {"project_id": cfg["project_id"]})
            politica = _resultado_estructurado(acceso) if "error" not in acceso else {}
            if politica.get("project_id") == cfg["project_id"] and type(politica.get("capture_allowed")) is bool:
                return {"ok": True, "revocado": False, "estado": "ausente"}
            _comprobar_plazo(fin)
            return {"ok": False, "revocado": False, "estado": "configuracion", "detalle": _remedio_sonda(respuesta)}
        fallo = _fallo_documental(respuesta, "document_status")
        return {"ok": False, "revocado": False, "estado": fallo["status"], "detalle": fallo["causa"]}
    remoto = _resultado_estructurado(respuesta)
    version, borrado = remoto.get("version"), remoto.get("deleted")
    if (remoto.get("project_id") != cfg["project_id"] or remoto.get("document_id") != identificador
            or type(version) is not int or version < 1 or type(borrado) is not bool):
        return {"ok": False, "revocado": False, "estado": "permanente", "detalle": "Estado documental inválido"}
    if borrado:
        _guardar_lapida(cola, identificador, fin)
        return {"ok": True, "revocado": False, "estado": "lapida"}
    if prueba is not None and prueba != [version, remoto.get("source_sha256")]:
        detalle = ("El documento cambió desde el manifiesto. Vuelve a sincronizar" if adopcion is not None
                   else "No se pudo atribuir al clon la publicación incierta")
        return {"ok": False, "revocado": False, "estado": "configuracion",
                "detalle": detalle}
    version += 1
    clave = _clave_entrega(identificador, version, "revoke")
    motor = _motor_entrega()
    mensaje = _mensaje_mcp(clave, "revoke_document", {**args, "version": version})
    # Una publicación en backoff no puede bloquear la retirada del mismo documento.
    grupo = str(uuid5(NAMESPACE_URL, f"{identificador}#revoke"))
    sobre = {"grupo": grupo, "document_id": identificador, "orden": version, "operacion": "revoke",
             "cuerpo": json.dumps(mensaje, ensure_ascii=False)}
    if ruta is not None:
        sobre["retirada"] = ruta
    if adopcion is not None:
        sobre["adopcion"] = adopcion
    motor.encolar(cola, clave, sobre)
    return {"ok": True, "revocado": False, "estado": "encolada"}


def revoke(knowledge_id, cfg):
    """Revoca la generación vigente consultando su estado con la clave de escritura."""
    diferida = {"ok": True, "revocado": False}
    try:
        with _informar_plazo_documental(diferida):
            cfg = _config_documental(cfg, escritura=True)
            cliente, _ = _cliente_escritura(cfg)
            cola = _cola_documental(Path(cfg.get("_root", ".")).resolve(), cfg)
            proyecto = cfg["project_id"]
            _, _, identificador = _generacion_documental(cola, proyecto, knowledge_id)
            if not _ultima_publicacion(cola, identificador)[2] and not (
                cola / ".versiones" / f"{identificador}.publication"
            ).is_file():
                remotos = _manifiesto_documental(cliente, proyecto)
                vigentes = [(doc["generation"], uuid) for uuid, doc in remotos.items()
                            if doc["id"] == knowledge_id and not doc["deleted"]]
                if vigentes:
                    _, identificador = max(vigentes)
            resultado = _encolar_revocacion(cliente, cfg, cola, identificador)
            if resultado["estado"] == "encolada":
                entrega = _drenar_documental(cola, cfg)
                if _tiene_lapida(cola, identificador):
                    return {"ok": True, "revocado": True, "estado": "revocada"}
                return {**resultado, "entrega": entrega}
            return resultado
    except (OSError, ValueError):
        return {"ok": False, "revocado": False, "estado": "configuracion",
                "detalle": "Revisa la configuración y los permisos del estado documental local"}
    return diferida
