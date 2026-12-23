#!/usr/bin/env python3
"""Canonical durable SessionEnd capture, separate from deferred materialization.

Only stdlib and the shared atomic outbox are loaded at teardown. journal.py
reuses this policy and writer; replay/recover remain in the materializer.
"""
import time as _tiempo
import contextlib
import datetime as _dt
import hashlib
import importlib.util
import json
import ntpath
import os
import re
import stat
import sys

# Console streams and native payloads use UTF-8 on every platform (GOT-005).
for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

# fix15 (gap 9): marca MONOTONICA del arranque del proceso, tomada lo antes posible tras los imports de la libreria estandar y el snippet de
# consola (el linter exige que ninguna otra sentencia de modulo vaya antes): el plazo de la captura cuenta desde aqui.
_ARRANQUE = _tiempo.monotonic()
HERE = os.path.dirname(os.path.abspath(__file__))
LOG_DIR_REL = ".claude"
LOG_PREFIX = "session-prompts-"
_SID_RE = re.compile(r"[^A-Za-z0-9._-]")
_REASON_RE_SANEA = re.compile(r"[^a-z_]+")
SCHEMA_VERSION = 1
ENVELOPE_STR_MAX = 2000
SESSION_ID_MAX = 200
ENVELOPE_MAX_BYTES = 64 * 1024
PAYLOAD_MAX_CHARS = 64 * 1024
_OB = {"cargado": False, "mod": None}
_DIR_DEFAULT = os.path.join(".claude", "journal")
_QUEUE_MARKER = ".custom-agents-journal"
_CONTENIDO_DE_LA_COLA = frozenset(
    {"outbox", "processing", "done", "dead-letter", ".gitignore", ".replay.lock", ".claim.lock", _QUEUE_MARKER,
     ".durabilidad-degradada", ".permisos-degradados", ".reclamacion-degradada", ".claiming-recuperados"})

def _load_module(name, filename):
    path = os.path.join(HERE, filename)
    if not os.path.isfile(path):
        return None
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except Exception:  # noqa: BLE001 — degradación: sin el módulo, sin esa medida
        return None

# Imported by the materializer, or loaded on demand by the short-lived CLI.
JIO = None if __name__ == "__main__" else _load_module('journal_capture_io', 'journal-io.py')


def _session_id(payload):
    sid = payload.get("session_id") if isinstance(payload, dict) else None
    return sid[:SESSION_ID_MAX] if isinstance(sid, str) and sid.strip() else None


def es_de_subagente(payload):
    """`agent_id` (texto no vacío) marca un hook disparado DENTRO de un subagente (Claude Code y Codex). `agent_type`
    solo no vale: SessionStart también lo trae cuando la sesión se lanzó con `--agent`. Sin red ni git."""
    agente = payload.get("agent_id") if isinstance(payload, dict) else None
    return isinstance(agente, str) and bool(agente.strip())


def runtime_actual():
    """El runtime que ejecuta este hook (lo fija el lanzador), o None si no se sabe."""
    runtime = os.environ.get("CUSTOM_AGENTS_RUNTIME")
    return runtime if runtime in RUNTIMES else None


def proyecto_con_plugin(root):
    """¿Hay rastro del plugin en el proyecto? Solo entonces se escribe la bitácora (T-fix1)."""
    return any(os.path.exists(os.path.join(root, *p)) for p in
               (("docs", "roadmap"), ("docs", "knowledge"), (".claude", "dev.json")))

def _dev_sesion(root):
    """Bloque `sesion` de `.claude/dev.json` ({} si no hay fichero, está corrupto o no es un objeto)."""
    try:
        raw = JIO.read(os.path.join(root, '.claude', 'dev.json'), maximum=64*1024)
        d = json.loads(raw) if raw is not None else {}
    except (OSError, ValueError):
        return {}
    s = d.get("sesion") if isinstance(d, dict) else None
    return s if isinstance(s, dict) else {}

def _schema_aceptados(version):
    """{version, version - 1} ∩ ≥ 1: al subir `SCHEMA_VERSION` a 2, la 1 sigue aceptándose durante
    esa versión (gap 17 de la revisión: con `SCHEMA_VERSION == 1` la rama N-1 era código muerto sin
    test que la ejercitara)."""
    return frozenset(v for v in (version, version - 1) if v >= 1)

def _outbox_mod():
    """`agent-kits/shared/outbox.py` cargado una vez (o `None` si no viaja junto a journal.py:
    entonces capture-end/replay degradan en silencio, nunca bloquean SessionEnd/SessionStart)."""
    if not _OB["cargado"]:
        raw = _load_module("outbox", "outbox.py")
        guarded = JIO.GuardedOutbox(raw) if raw is not None else None
        _OB["mod"], _OB["cargado"] = guarded, True
    return _OB["mod"]

def _dir_es_de_la_cola_o_vacio(dirpath):
    """True si `dirpath` no existe todavía, existe pero está vacío, o YA lleva el marcador de la
    cola Y todo su contenido son piezas conocidas de la cola (`outbox/`, `processing/`, `done/`,
    `dead-letter/`, `.gitignore`, `.replay.lock`, los sentinelas de degradación y el propio
    marcador). Gap 34 de la revisión intento 2: `sesion.journal.dir` con contención solo LÉXICA
    dejaba pasar `"."` o `"docs"` (rutas realmente contenidas en la raíz del proyecto, así que
    ninguna comprobación de escape las rechaza) y `_asegurar_gitignore_local` plantaba
    `.gitignore`/`chmod 0700` en la raíz o en `docs/` del proyecto consumidor. Gap 62 de la revisión
    intento 3: el marcador SOLO no bastaba — un repo con `journal.dir: "docs"` y
    `docs/.custom-agents-journal` VERSIONADO (por el motivo que fuera) hacía que el hook tratara
    `docs/` entero como cola aunque llevara `README.md` y el resto de la documentación del proyecto;
    ahora, con marcador, se exige ADEMÁS que no haya NINGÚN fichero ajeno."""
    if not os.path.isdir(dirpath):
        return True
    try:
        contenido = os.listdir(dirpath)
    except OSError:
        return False
    if not contenido:
        return True
    if _QUEUE_MARKER not in contenido:
        return False        # tiene contenido y ni siquiera lleva el marcador: no es (ni puede ser) nuestro
    return all(nombre in _CONTENIDO_DE_LA_COLA for nombre in contenido)

def _safe_queue_default(root):
    candidate = os.path.join(root, _DIR_DEFAULT)
    JIO.queue(candidate)
    if os.path.isdir(candidate) and any(name not in _CONTENIDO_DE_LA_COLA and not name.startswith('.tmp-') for name in os.listdir(candidate)):
        raise ValueError('unowned_journal_queue')
    return candidate


def _journal_queue_dir(root):
    """Carpeta de la cola de outbox: `.claude/journal` por defecto; `dev.json` →
    `{"sesion": {"journal": {"dir": "..."}}}` la puede mover (el booleano `sesion.journal` sigue
    valiendo para el opt-out, ver `_journal_activo`). Se rechaza (con aviso, usando el default) si
    `dir`:
      - es absoluto, o relativo a una UNIDAD de Windows (`"C:evil"` — `ntpath.splitdrive` detecta
        esto en cualquier SO, gap 34: la contención léxica anterior solo miraba `..`/absolutos
        POSIX);
      - sale de la raíz del proyecto tras resolver symlinks (`os.path.realpath` +
        `os.path.commonpath`: un symlink versionado `esc -> /fuera` pasaba la comprobación léxica
        de antes);
      - ya existe con CONTENIDO ajeno a la cola (gap 34: `"."`/`"docs"` están léxicamente
        contenidos y no son symlinks, pero mutar la raíz del proyecto o `docs/` con `chmod 0700` y
        un `.gitignore` con `*` es peligroso — se usa el default en vez de tocar un directorio que
        no es nuestro)."""
    jr = _dev_sesion(root).get("journal")
    d = jr.get("dir") if isinstance(jr, dict) else None
    if not (isinstance(d, str) and d.strip()):
        return _safe_queue_default(root)
    d = d.strip()
    if os.path.isabs(d) or ntpath.splitdrive(d)[0]:
        print(f"journal: sesion.journal.dir {d!r} es absoluto o relativo a una unidad; se usa el "
              f"default {_DIR_DEFAULT}", file=sys.stderr)
        return _safe_queue_default(root)
    candidato = os.path.join(root, d)
    real_root, real_cand = os.path.realpath(root), os.path.realpath(candidato)
    try:
        contenido = os.path.commonpath([real_root, real_cand]) == real_root
    except ValueError:              # unidades distintas en Windows: nunca contenido
        contenido = False
    if not contenido:
        print(f"journal: sesion.journal.dir {d!r} sale de la raíz del proyecto (symlink u otra "
              f"ruta); se usa el default {_DIR_DEFAULT}", file=sys.stderr)
        return _safe_queue_default(root)
    try:
        JIO.queue(candidato)
    except (OSError, ValueError):
        return _safe_queue_default(root)
    if not _dir_es_de_la_cola_o_vacio(candidato):
        print(f"journal: sesion.journal.dir {d!r} ya existe con contenido ajeno a la cola; se usa "
              f"el default {_DIR_DEFAULT} (gap 34)", file=sys.stderr)
        return _safe_queue_default(root)
    return candidato

def _journal_activo(root):
    """`dev.json` → `{"sesion": {"journal": false}}` (o el objeto `{"activo": false}`) apaga
    captura y replay; cualquier otra cosa (ausente, `true`, objeto sin `activo: false`) los deja
    activos — el booleano sigue valiendo (compatibilidad; gap 12 de la revisión: el objeto también
    tiene que poder apagar la captura)."""
    v = _dev_sesion(root).get("journal")
    if isinstance(v, dict):
        return v.get("activo") is not False
    return v is not False

def _plugin_version():
    """Version from this bundle's manifest, independent of the consumer project."""
    root = os.path.dirname(os.path.dirname(HERE))
    for relative in ((".claude-plugin", "plugin.json"), (".codex-plugin", "plugin.json"), ("package.json",)):
        try:
            with open(os.path.join(root, *relative), encoding="utf-8") as fh:
                manifest = json.load(fh)
            version = manifest.get("version") if isinstance(manifest, dict) else None
            if isinstance(version, str) and version.strip():
                return version
        except (OSError, ValueError):
            pass
    return "0.0.0"

def _hash_log_prompts(root, session_id):
    """sha256 del CONTENIDO ÍNTEGRO del log crudo de la sesión (`sha256("")` si no existe): la base
    de `event_id` (gap 28 de la revisión intento 2, reemplaza a `sequence`). `sequence` (nº de
    líneas) NO es monótono cuando el log rota (`_rotar`, `LOG_MAX_BYTES`): puede volver a un valor
    YA USADO tras rotar, y entonces `event_id` colisionaba con uno ya en `done/` — el cierre
    legítimo nunca se encolaba. El HASH del contenido cambia con cualquier turno nuevo o rotación,
    y es estable si nada cambió (CA-03 se mantiene: repetir la captura sin turnos nuevos entre
    medias no cambia el hash)."""
    return _log_snapshot(root, session_id)[0]


def _log_snapshot(root, session_id):
    """One physical read supplies both identity and sequence for the same snapshot.

    JSONL records use LF; Unicode separators inside a prompt are not records.
    """
    try:
        data = JIO.read(log_path(root, session_id)) or b''
    except (OSError, ValueError):
        data = b""
    sequence = data.count(b"\n") + int(bool(data) and not data.endswith(b"\n"))
    return hashlib.sha256(data).hexdigest(), sequence

def _event_id(session_id, reason, schema_version, log_hash):
    """`sha256(session_id·reason·schema_version·hash_del_log)[:16]`: determinista, sin texto de
    conversación — la clave de idempotencia de `outbox.escribir` (CA-03: el mismo evento capturado
    varias veces produce un único envelope lógico). `log_hash` (gap 28 de la revisión intento 2)
    sustituye a `sequence` (nº de líneas, NO monótono si el log rota) como lo que distingue dos
    cierres legítimos de la misma sesión: un turno nuevo, o una rotación, cambian el contenido del
    log y por tanto el hash, aunque el nº de líneas coincida con uno ya usado."""
    clave = "|".join(str(x) for x in (session_id, reason, schema_version, log_hash))
    return hashlib.sha256(clave.encode("utf-8")).hexdigest()[:16]

def _contar_lineas_log(root, session_id):
    """Nº de turnos ya capturados de la sesión (líneas del log crudo `.claude/session-prompts-<sid>.log`)
    en el momento del cierre; 0 si el log no existe. Puramente INFORMATIVO en el envelope
    (`sequence`) desde el gap 28 de la revisión intento 2: la idempotencia (`event_id`) ya no
    depende de este número (ver `_hash_log_prompts`), porque no es monótono cuando el log rota."""
    return _log_snapshot(root, session_id)[1]

_SLUG_FECHA_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-")
_INICIATIVA_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,119}$")
_USAGE_STATE_MAX = 256 * 1024


def _marcador_abierto_al_capturar(root):
    """Slug de la iniciativa del marcador ABIERTO más reciente del usage-meter, o None. Es el paso (a) de la regla
    única (`progress-report.vigente_entre`) y lo único que se decide al cerrar: sin recorrer `docs/roadmap` ni abrir
    ledgers (la regla completa corre en `replay`, fuera del teardown). Un slug que no casa con `_INICIATIVA_RE`
    (tilde, espacio…) no se guarda: `replay` aplica entonces la regla única."""
    try:
        path = os.path.join(root, ".claude", "usage-state.json")
        if os.stat(path).st_size > _USAGE_STATE_MAX:
            return None
        with open(path, encoding="utf-8-sig") as fh:
            estado = json.load(fh)
        abiertos = []
        for clave, marca in (estado.items() if isinstance(estado, dict) else []):
            if isinstance(marca, dict) and "ultimoCierre" not in marca:
                partes = [x for x in str(clave).replace("\\", "/").split("/") if x]
                if partes[:2] == ["docs", "roadmap"]:
                    partes = partes[2:]
                if len(partes) >= 2:
                    abiertos.append((str(marca.get("inicio") or ""), _SLUG_FECHA_RE.sub("", partes[0])))
        slug = max(abiertos)[1] if abiertos else None
        return slug if slug and _INICIATIVA_RE.match(slug) else None
    except (OSError, ValueError, AttributeError, TypeError):
        return None


def _capture_end(root, payload, construido=None):
    """Lo que corre en el teardown de SessionEnd (CA-01 de la spec): escribe un envelope atómico en
    la outbox y NADA MÁS — no abre `transcript_path` (referencia no confiable), no ejecuta git, no
    llama a IA, no usa red. Devuelve la ruta escrita, o `None` si no se escribe (payload sin
    `session_id`, `sesion.journal: false`/`{"activo": false}`, sin rastro del plugin, o
    `outbox.py` no disponible): nunca lanza, nunca bloquea el cierre de la sesión."""
    sid = _session_id(payload)
    if sid is None or es_de_subagente(payload):
        return None
    if not proyecto_con_plugin(root) or not _journal_activo(root):
        return None
    ob = _outbox_mod()
    if ob is None:
        return None
    reason_crudo = str(payload.get("reason") or "manual")
    reason = _REASON_RE_SANEA.sub("_", reason_crudo.lower())[:40] or "other"
    log_hash, sequence = _log_snapshot(root, sid)
    envelope = {
        "schema_version": SCHEMA_VERSION,
        "event_id": _event_id(sid, reason, SCHEMA_VERSION, log_hash),
        "session_id": sid,
        "hook_event_name": str(payload.get("hook_event_name") or "SessionEnd")[:64],
        "reason": reason,
        "cwd": str(payload.get("cwd") or "")[:ENVELOPE_STR_MAX],
        "transcript_path": str(payload.get("transcript_path") or "")[:ENVELOPE_STR_MAX],
        "captured_at": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "plugin_version": _plugin_version(),
        "sequence": sequence,
    }
    if runtime := runtime_actual():
        envelope["runtime"] = runtime
    iniciativa = _marcador_abierto_al_capturar(root)
    if iniciativa:
        envelope["iniciativa"] = iniciativa
    # T-39 fix1: intencion escrita por adelantado (write-ahead). El lanzador mata al hijo de SessionEnd mucho antes del plazo de 5 s
    # (0,8 s en Claude Code, 2,2 s en Codex): el `except` de `capture_end` no llega a correr. El pendiente se crea ANTES de la E/S
    # lenta y se borra al publicar; si el proceso muere o falla, sobrevive y el `replay` del SessionStart siguiente lo adopta.
    try:
        pendiente = _guardar_pendiente(root, envelope)
    except (OSError, ValueError):
        pendiente = None                    # sin red de seguridad: la publicacion sigue siendo el camino normal
    if construido is not None:
        construido["pendiente"] = pendiente
    dir_ = _journal_queue_dir(root)
    _asegurar_gitignore_local(dir_)         # gap 9: nunca se cuela en `git status` del consumidor
    ruta = ob.escribir(dir_, envelope["event_id"], envelope)
    if pendiente:
        borrar_pendiente(pendiente)         # publicado: si el borrado falla, `replay` lo ve ya en la cola y lo borra sin avisar
    return ruta

def _asegurar_gitignore_local(dirpath):
    JIO.queue(dirpath)
    JIO.directory(dirpath, create=True)
    for name, raw in ((_QUEUE_MARKER, b''), ('.gitignore', b'# custom-agents: journal outbox, never commit\n*\n')):
        path = os.path.join(dirpath, name)
        if not os.path.lexists(path):
            try:
                JIO.write(path, raw)
            except FileExistsError:
                JIO.read_settled(path)  # Another cooperating initializer won; never overwrite (its two links settle first).
            except ValueError as error:
                if str(error) != 'unsafe_state' or not os.path.lexists(path):
                    raise
                JIO.read_settled(path)  # The winner linked between our check and `write`'s own: the same bounded wait (fix11, gap 8).
        else:
            JIO.read_settled(path)

PENDIENTE_PREFIX = LOG_PREFIX + "pendiente-"   # `.claude/session-prompts-pendiente-<event_id>.json`: lo cubre la regla `session-prompts-*` del .gitignore local
CAPTURA_PENDIENTE_RE = re.compile(r"^" + re.escape(PENDIENTE_PREFIX) + r"([0-9a-f]{16})\.json$")
CUARENTENA_SUFIJO = ".invalido"   # un pendiente invalido se renombra a `<nombre>.invalido[-N]`: ya no casa CAPTURA_PENDIENTE_RE
CAPTURA_CUARENTENA_RE = re.compile(r"^" + re.escape(PENDIENTE_PREFIX) + r"[0-9a-f]{16}\.json" + re.escape(CUARENTENA_SUFIJO) + r"(?:-\d+)?$")


def pendiente_path(root, event_id):
    return os.path.join(root, LOG_DIR_REL, f"{PENDIENTE_PREFIX}{event_id}.json")


def pendiente_propio(path, event_id):
    """Envelope del pendiente `path` si es un fichero regular de un solo enlace, sin redireccion, con un objeto JSON y el
    `event_id` de su nombre; `None` si no (vacio, truncado, directorio, enlace, JSON roto o ajeno). CWE-59/367: no se adopta."""
    try:
        raw = JIO.read(path, maximum=ENVELOPE_MAX_BYTES)
        env = json.loads(raw.decode("utf-8")) if raw is not None else None
    except (OSError, ValueError):
        return None
    return env if isinstance(env, dict) and env.get("event_id") == event_id else None


def borrar_pendiente(path):
    """Borra el nombre del pendiente; nunca lanza. `os.remove` no sigue enlaces (quita el enlace, no su destino) ni borra
    directorios, asi que no hace falta mas comprobacion en el camino feliz (un `lstat` menos en el cierre)."""
    with contextlib.suppress(OSError):
        os.remove(path)


def _guardar_pendiente(root, envelope):
    """Red de seguridad de la captura de SessionEnd (plugin-audit-2 T-39, decision del usuario del 2026-12-07: cola + aviso; fix1:
    write-ahead). El envelope queda en `.claude/` ANTES de publicarlo, para que el `replay` del SessionStart siguiente lo devuelva
    a la cola si el proceso muere o la publicacion falla. Creacion exclusiva SIN fsync (el atasco es el fsync) y sin seguir
    enlaces. Si ya existe, solo cuenta como guardado si es un pendiente valido del MISMO cierre (`event_id` y `session_id`); un
    fichero vacio, truncado, ajeno, un directorio o un enlace no se dan por buenos. Devuelve la ruta, o `None`."""
    raw = json.dumps(envelope, ensure_ascii=False).encode("utf-8")   # `event_id` de `_event_id` (16 hex) y campos ya acotados
    JIO.directory(os.path.join(root, LOG_DIR_REL), create=True)
    path = pendiente_path(root, envelope["event_id"])
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    try:
        fd = os.open(path, flags, 0o600)
    except FileExistsError:
        previo = pendiente_propio(path, envelope["event_id"])
        return path if previo is not None and previo.get("session_id") == envelope["session_id"] else None
    except PermissionError:
        # Windows reports an existing directory as access denied on exclusive create.
        # Check the entry itself and preserve unrelated permission errors.
        with contextlib.suppress(OSError):
            if stat.S_ISDIR(os.lstat(path).st_mode):
                return None
        raise
    try:
        view = memoryview(raw)
        while view:
            view = view[os.write(fd, view):]
    except OSError:
        os.close(fd)
        borrar_pendiente(path)              # a medias (disco lleno): no dejar un pendiente truncado que acabaria en cuarentena
        raise
    os.close(fd)
    return path


def _sid_seguro(session_id):
    """`session_id` como trozo de nombre de fichero: nunca sale de `.claude/` (sin separadores)."""
    return _SID_RE.sub("_", str(session_id))[:80]

def log_path(root, session_id):
    return os.path.join(root, LOG_DIR_REL, f"{LOG_PREFIX}{_sid_seguro(session_id)}.log")

RUNTIMES = frozenset({"claude", "codex", "opencode"})
SCHEMA_ACEPTADOS = _schema_aceptados(SCHEMA_VERSION)


def capture_end(root, payload, desde=None):
    JIO.begin_budget(desde=desde)  # fix14: UN plazo para todo el proceso de captura (esperas, reserva y recorrido de la cola); fix15: desde su arranque
    construido = {}
    try:
        return _capture_end(root, payload, construido)
    except (OSError, ValueError, AttributeError):
        if construido.get('pendiente'):
            # T-39: el plazo de 5 s NO cambia; cualquier fallo de la publicacion (atasco del fsync, `unsafe outbox publication`
            # con la cola ya inicializada, lo que sea) deja el pendiente escrito por adelantado y el SessionStart siguiente lo dice.
            print('journal: la captura no se pudo publicar al cerrar; queda pendiente para el próximo arranque', file=sys.stderr)
            return None
        print('journal: captura omitida por almacenamiento inseguro o no disponible', file=sys.stderr)
        return None
    finally:
        JIO.end_budget()


def main(argv=None):
    global JIO
    argv = sys.argv[1:] if argv is None else argv
    root_arg = None
    if argv:
        import argparse
        parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
        parser.add_argument("--root")
        root_arg = parser.parse_args(argv).root
    try:
        raw = sys.stdin.read(PAYLOAD_MAX_CHARS + 1)
        if len(raw) > PAYLOAD_MAX_CHARS:
            print("journal: payload exceeds capture limit; use journal recover", file=sys.stderr)
            return 0
        payload = json.loads(raw)
        if _session_id(payload) is None:
            return 0
        root = root_arg or os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or "."
        if os.path.isdir(str(root)):
            if JIO is None:
                JIO = _load_module('journal_capture_io', 'journal-io.py')
            capture_end(str(root), payload, desde=_ARRANQUE)
    except Exception:
        pass  # Informational: durable capture never blocks termination.
    return 0


if __name__ == "__main__":
    sys.exit(main())
