#!/usr/bin/env python3
"""Captura ligera del turno del usuario (hook UserPromptSubmit): estado mínimo de su sesión, sin el texto.

H-31 (T-14): el hook importaba `journal.py` entero (~3.000 líneas, ~1 s en Windows) para añadir una
línea. Este módulo es la fuente ÚNICA de la captura y de sus cerrojos; `journal.py` reexporta estos
nombres (`capture`, `_rotar`, `_cerrojo`, `_transcript_seguro`…) para replay, recover y sus tests.
Solo carga la biblioteca estándar, `journal-io.py`, `journal-capture.py` (política de la sesión) y
`redact.py`. Nunca stdout ni stderr, nunca exit distinto de 0: en UserPromptSubmit el stdout es
contexto y el exit 2 borra el prompt.

auditoria-astra T-13 (decisión del 2026-11-24): el texto del turno NUNCA llega al disco. Se redacta y se
acota en memoria, se extraen sus decisiones y pendientes (marcadores léxicos, sin modelo) y en
`.claude/session-prompts-<sesión>.log` solo queda un registro por turno con `ts` (marca de actividad), `id`
(aleatorio, nunca derivado del texto), `decisiones`, `pendientes` y, si es seguro, `transcript` (señal de
inactividad). Con el journal apagado, la captura borra los logs de captura en vez de escribir.
El número de registros es el contador de turnos. Los logs anteriores (con `prompt`) los convierte
`journal.py` (`registro_heredado`) y los retira tras confirmar la entrada del journal.
"""
import argparse
import contextlib
import datetime as _dt
import importlib.util
import json
import os
import re
import sys
import time

for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001

HERE = os.path.dirname(os.path.abspath(__file__))


def _load_module(name, filename):
    path = os.path.join(HERE, filename)
    if not os.path.isfile(path):
        return None
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except Exception:  # noqa: BLE001 — degradación: sin el módulo, sin captura
        return None


JIO = _load_module('journal_prompt_io', 'journal-io.py')
_politica = _load_module('journal_prompt_policy', 'journal-capture.py')
try:
    proyecto_con_plugin = _politica.proyecto_con_plugin
    _dev_sesion = _politica._dev_sesion
    _journal_activo = _politica._journal_activo
    log_path = _politica.log_path
    LOG_DIR_REL = _politica.LOG_DIR_REL
    LOG_PREFIX = _politica.LOG_PREFIX
    ENVELOPE_STR_MAX = _politica.ENVELOPE_STR_MAX
except AttributeError:   # paquete incompleto: sin la política de la sesión no se captura nada
    _politica = None
_redact = _load_module('journal_prompt_redact', 'redact.py')


_PEM_INICIO_RE = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")
_PEM_FIN_RE = re.compile(r"-----END [A-Z ]*PRIVATE KEY-----")


def _sin_pem_abierto(texto):
    """Intento 3 (1, verificación del orquestador): `redactar` deja intacto un BEGIN sin su END, y un
    PEM de más de ~17 KB tiene el END fuera de la ventana. Desde un BEGIN sin cerrar hasta el final se
    sustituye por el marcador de redacción: en lo guardado nunca queda la cabecera ni el cuerpo."""
    for inicio in _PEM_INICIO_RE.finditer(texto):
        if _PEM_FIN_RE.search(texto, inicio.end()) is None:
            marca = getattr(_redact, "REDACTADO", "[secreto redactado]") if _redact is not None else "[secreto redactado]"
            return texto[:inicio.start()] + marca
    return texto


def redactar(texto):
    """`redact.py` es la fuente única; sin él (paquete parcial) se usa el respaldo de journal.py."""
    if _redact is not None:
        return _redact.redactar(texto)
    return _load_module('journal_prompt_respaldo', 'journal.py').redactar(texto)


# --- extracción DETERMINISTA de decisiones/pendientes (T-12 de memory-retrieval; sin modelo) ---
# Fuente única desde auditoria-astra T-13: la usa la captura en cada turno y `journal.py` la reexporta.
# Una FRASE del usuario cuenta si contiene un marcador léxico (ES/EN). Deliberadamente estrecho: mejor
# `[]` honesto que ruido. «luego»/«later» a secas NO son marcadores (secuencian, no aplazan).
MAX_ITEMS = 8                      # por lista
ITEM_MAX_CHARS = 200               # por elemento
_FRASE_RE = re.compile(r"(?<=[.!?])\s+|\n+")
DECISION_RE = re.compile(
    r"(?<!\w)(?:decid(?:o|imos|ido|ida)|decisi[oó]n|acord(?:amos|ado)|opt(?:amos|o) por|vamos a usar|usaremos|"
    r"nos quedamos con|eleg(?:imos|ido)|elijo|descart(?:amos|ado)|se descarta|"
    r"we decided|decided to|decision:|let'?s use|we'?ll (?:use|go with)|go(?:ing)? with|we chose)(?!\w)", re.I)
PENDIENTE_RE = re.compile(
    r"(?<!\w)(?:pendientes?|queda(?:n)? por|falta(?:n)? por|m[aá]s tarde|en otra sesi[oó]n|para (?:la )?pr[oó]xima|"
    r"no (?:te )?olvides|no olvidar|recu[eé]rdame|todo:|dej(?:amos|a|ar) para|aparc(?:amos|ado)|pospon(?:emos|er|go)|"
    r"pending|next session|don'?t forget|remind me|to-?do:)(?!\w)", re.I)


def _frases(turnos):
    for t in turnos:
        if not isinstance(t, str):
            continue
        for f in _FRASE_RE.split(t):
            f = " ".join(f.split())
            f = re.sub(r"^[-*•]\s+", "", f)
            if f and not f.startswith("<"):
                yield f


def _acotar(items):
    """Deduplica (sin distinguir mayúsculas/espacios/puntuación final), recorta cada elemento a
    ITEM_MAX_CHARS y la lista a MAX_ITEMS, conservando el orden de aparición."""
    vistos, out = set(), []
    for x in items:
        x = " ".join(str(x).split())
        if not x:
            continue
        k = x.lower().rstrip(".!?;:, ")
        if k in vistos:
            continue
        vistos.add(k)
        if len(x) > ITEM_MAX_CHARS:
            x = x[:ITEM_MAX_CHARS - 1].rstrip() + "…"
        out.append(x)
        if len(out) >= MAX_ITEMS:
            break
    return out


def _extraer(turnos, patron):
    return _acotar(f for f in _frases(turnos) if patron.search(f))


def decisiones_de(turnos):
    """Frases del usuario con marcador de DECISIÓN (DECISION_RE); [] si no hay ninguna."""
    return _extraer(turnos, DECISION_RE)


def pendientes_de(turnos):
    """Frases del usuario con marcador de PENDIENTE (PENDIENTE_RE); [] si no hay ninguna."""
    return _extraer(turnos, PENDIENTE_RE)


# --- estado mínimo del turno (hook UserPromptSubmit → `capture`; memory-retrieval T-11, auditoria-astra T-13) ---
PRIVATE_TAG = "<private>"          # en cualquier parte del turno, sin distinguir mayúsculas → el log NO se toca
CAPTURA_MAX_CHARS = 4000           # tope por turno (un turno gigantesco no llena el disco)
LOG_MAX_BYTES = 256 * 1024         # tope por fichero: al superarlo se conservan los ÚLTIMOS turnos (½ del tope)
LOG_RETENCION_DIAS = 30            # purga de `session-prompts-*.log` más viejos (mtime) al capturar
PAYLOAD_MAX_BYTES = 32 * 1024 * 1024   # 32 MiB: un turno mayor no es texto de una persona
REDACCION_TOPE = 1024 * 1024      # caracteres como mucho en la ventana que se redacta (tiempo acotado)
REDACCION_MARGEN = 16 * 1024    # más que cualquier secreto de una pieza (una clave PEM RSA 4096 ronda 3,3 KiB)
LOG_GITIGNORE = "session-prompts-*"       # log y su `.lock`; se siembra en `.claude/.gitignore` del consumidor (revisión F4, Lente C gap 2)
CLAVES_REGISTRO = ("ts", "id", "decisiones", "pendientes", "transcript", "runtime")   # lo ÚNICO que un registro lleva al disco (T-13)


def _transcripts_permitidos_root():
    """Directorio bajo el que Claude Code guarda las transcripciones reales: `$CLAUDE_CONFIG_DIR/projects`
    si la variable está definida, si no `~/.claude/projects` (gap 38 de la revisión intento 2: el
    basename-match por sí solo no bastaba)."""
    base = os.environ.get("CLAUDE_CONFIG_DIR")
    if base:
        return os.path.join(base, "projects")
    return os.path.join(os.path.expanduser("~"), ".claude", "projects")


def _transcript_seguro(path, session_id):
    """`transcript_path` solo se usa si es ruta absoluta, NO es un symlink, existe, termina en
    `.jsonl`, su `basename` es `<session_id>.jsonl` (así nombra Claude Code las transcripciones) Y
    cae (tras resolver symlinks) bajo el directorio de transcripciones permitido — gap 15/38 de la
    revisión (C2/K-1 · CWE-59/73/22/200): el basename-match por sí solo compara dos campos del
    MISMO envelope no confiable (un atacante controla ambos) y `os.path.isfile` sigue symlinks, así
    que un envelope plantado podía hacer que `replay` leyera (y volcara en un fichero versionado)
    el transcript de OTRO proyecto con solo nombrar el symlink como `<session_id>.jsonl`."""
    if not path or not session_id or not os.path.isabs(path) or not path.endswith(".jsonl"):
        return None
    if os.path.basename(path) != f"{session_id}.jsonl":
        return None
    try:
        if os.path.islink(path):        # gap 38: un symlink con el nombre correcto no debe colarse
            return None
    except OSError:
        return None
    permitido = _transcripts_permitidos_root()
    try:
        real, real_permitido = os.path.realpath(path), os.path.realpath(permitido)
        if os.path.commonpath([real, real_permitido]) != real_permitido:
            return None
    except (OSError, ValueError):
        return None
    return path if os.path.isfile(path) else None


def _asegurar_gitignore(dirpath):
    path = os.path.join(dirpath, '.gitignore')
    def add_rule(raw):
        actual = raw.decode('utf8', errors='replace')
        if LOG_GITIGNORE in actual.splitlines():return raw
        suffix = ('\n' if actual and not actual.endswith('\n') else '')
        suffix += '# custom-agents: raw session log, never commit\n' + LOG_GITIGNORE + '\n'
        return raw + suffix.encode('utf8')
    JIO.update(path, add_rule)


def _bloquear(fd):
    """Cerrojo exclusivo sobre el fd: `fcntl.flock` (POSIX) o `msvcrt.locking` no bloqueante en bucle corto
    (Windows). False si no se consigue: entonces se escribe sin cerrojo (degradación, no bloqueo)."""
    try:
        if os.name == "nt":
            import msvcrt
            for _ in range(150):                                # ≤ 3 s; el hook tiene 5
                try:
                    msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                    return True
                except OSError:
                    time.sleep(0.02)
            return False
        import fcntl
        fcntl.flock(fd, fcntl.LOCK_EX)
        return True
    except (OSError, ImportError):
        return False


def _desbloquear(fd):
    try:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_UN)
    except (OSError, ImportError):
        pass


@contextlib.contextmanager
def _cerrojo(path):
    """Serializa los `capture` de una misma sesión (dos turnos encolados solapan sus hooks; el append sin cerrojo
    y la rotación leer-reescribir perdían un turno en silencio — Lente B gap 5) con `<log>.lock`. Nunca lanza."""
    fd = None
    try:
        lockpath = path + '.lock'
        JIO.directory(os.path.dirname(os.path.abspath(lockpath)))
        if os.path.lexists(lockpath):JIO.IO.file(lockpath)
        fd = os.open(lockpath, os.O_RDWR | os.O_CREAT | getattr(os, 'O_NOFOLLOW', 0), 0o600)
        info = os.fstat(fd)
        JIO.need(info.st_nlink == 1 and JIO.IO.file(lockpath)[:2] == (info.st_dev, info.st_ino), 'unsafe_journal_lock')
        _bloquear(fd)
    except OSError:
        pass
    try:
        yield
    finally:
        if fd is not None:
            _desbloquear(fd)
            try:
                os.close(fd)
            except OSError:
                pass


def _abrir_log(path):
    return JIO.append(path)


def _rotar(path):
    """Rotate only a guarded regular snapshot; preserve concurrent modifications."""
    try:
        JIO.IO.dirs(os.path.dirname(os.path.abspath(path)))
        if JIO.IO.file(path)[2] <= LOG_MAX_BYTES:return
        tail, identity = JIO.tail(path, LOG_MAX_BYTES // 2)
        newline = tail.find(b'\n')
        if newline == -1:return
        JIO.IO.write(path, tail[newline+1:], time.monotonic()+5, expected=identity,
                     mode=__import__('stat').S_IMODE(os.stat(path).st_mode))
    except (OSError, ValueError):
        pass


def _con_turnos(path):
    """¿Guarda el log algún turno, propio o de una versión anterior? Si no se puede leer, se supone que sí."""
    try:
        data = JIO.read(path)
    except (OSError, ValueError):
        return True
    return data is not None and (b'"id":' in data or b'"prompt":' in data)


def _purgar_logs(dirpath, excepto=None, ahora=None, todos=False, resueltos=()):
    """Borra los `session-prompts-*.log`/`.lock` con más de LOG_RETENCION_DIAS (mtime), salvo `excepto`. Un log con
    turnos solo se borra si está en `resueltos` (nombres de fichero, o una función que los da, llamada solo si hace
    falta): puede ser lo único que queda de una sesión que espera su entrada, y solo `replay` sabe cuáles la tienen.
    `resueltos=None` no lo mira: con `sesion.captura: false` manda la retención. Con `todos` se borran también los recientes: sin
    journal (`sesion.journal: false`) nadie consume el estado de la captura y el opt-out no puede dejar en disco el
    texto de un log heredado (fix1 de T-13, CWE-359). Nunca lanza."""
    ahora = ahora or time.time()
    try:
        if not JIO.directory(dirpath):return
        nombres = os.listdir(dirpath)
    except (OSError, ValueError):
        return
    for fn in nombres:
        if not (fn.startswith(LOG_PREFIX) and fn.endswith((".log", ".lock"))):
            continue
        p = os.path.join(dirpath, fn)
        if excepto and os.path.abspath(p) in (os.path.abspath(excepto), os.path.abspath(excepto) + ".lock"):
            continue
        try:
            JIO.IO.dirs(os.path.dirname(os.path.abspath(p)))
            JIO.IO.file(p)
            if todos or ahora - os.stat(p).st_mtime > LOG_RETENCION_DIAS * 86400:
                registro = p.removesuffix(".lock")
                if not todos and resueltos is not None and os.path.lexists(registro) and _con_turnos(registro):
                    resueltos = resueltos() if callable(resueltos) else resueltos
                    if os.path.basename(registro) not in resueltos:
                        continue
                os.remove(p)
        except (OSError, ValueError):
            pass


def _ahora_iso():
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _texto_capturable(prompt):
    """El turno redactado y acotado a CAPTURA_MAX_CHARS, SOLO en memoria: de él se extraen decisiones y
    pendientes y luego se descarta (T-13). Es exactamente lo que antes se escribía en el log."""
    # Revisión fase 3 intento 2 (6): se redacta una VENTANA algo mayor que lo que se guarda, no el turno
    # entero (2 MiB costaban segundos y un turno de varios MiB superaba el `timeout: 5` del hook). Con
    # REDACCION_MARGEN caracteres de más, un secreto que cruza el corte de CAPTURA_MAX_CHARS queda
    # entero dentro de la ventana y se redacta antes de cortar; `<private>` ya se miró en el texto
    # completo.
    # Intento 3 (1, CWE-532): la ventana ENCOGE al redactar (un PEM de ~3,3 KiB queda en 19 caracteres)
    # y un secreto cortado en su borde podía acabar dentro de los 4.000 guardados. Se amplía la ventana
    # hasta que lo redactado llegue a CAPTURA_MAX_CHARS + REDACCION_MARGEN (así el borde queda fuera de
    # lo guardado), se agote el texto o se llegue a REDACCION_TOPE; en ese último caso se descartan los
    # últimos REDACCION_MARGEN caracteres redactados, donde podría quedar el trozo de un secreto.
    bruto = prompt.strip()
    largo = CAPTURA_MAX_CHARS + REDACCION_MARGEN
    while True:
        ventana = bruto[:largo]
        texto = redactar(ventana)
        if len(ventana) == len(bruto) or len(texto) >= CAPTURA_MAX_CHARS + REDACCION_MARGEN:
            break
        if largo >= REDACCION_TOPE:
            texto = texto[:max(0, len(texto) - REDACCION_MARGEN)]
            break
        largo = min(largo * 2, REDACCION_TOPE)
    texto = _sin_pem_abierto(texto)
    if len(bruto) > len(ventana) or len(texto) > CAPTURA_MAX_CHARS:
        texto = texto[:CAPTURA_MAX_CHARS].rstrip() + " …[recortado]"
    return texto


def registro_de_turno(texto, transcript=None, ts=None, ident=None):
    """Registro mínimo de un turno YA redactado (`_texto_capturable`): `ts`, `id`, `decisiones`, `pendientes`
    y `transcript` si se da. El texto no forma parte del registro."""
    rec = {"ts": ts or _ahora_iso(), "id": ident or os.urandom(8).hex(),
           "decisiones": decisiones_de([texto]), "pendientes": pendientes_de([texto])}
    if transcript:
        rec["transcript"] = transcript
    return rec


def registro_heredado(rec):
    """Convierte un registro anterior a T-13 (`{"ts", "prompt"[, "transcript"]}`) en uno mínimo, o None si no es
    un registro de turno. El texto heredado ya se redactó al capturarlo; las frases extraídas se redactan otra vez
    por defensa en profundidad.

    El `id` es aleatorio, como el de un turno nuevo (fix1 de T-13, CWE-759): uno derivado del contenido (un hash
    sin sal de la línea, que lleva `ts` y el turno) acababa en `captura_hasta` de la entrada versionada y dejaba
    recuperar un turno corto por diccionario × segundos del día. La identidad estable la da la conversión, que es
    atómica y escribe los ids en el log (`journal.py`, `_migrar_log_heredado`): repetirla no duplica, y un id que
    solo existe en memoria nunca se consume (`journal.capturas`)."""
    if not isinstance(rec, dict) or not isinstance(rec.get("prompt"), str) or not rec["prompt"].strip():
        return None
    nuevo = registro_de_turno(rec["prompt"], ts=rec.get("ts") if isinstance(rec.get("ts"), str) else None)
    nuevo["decisiones"] = [redactar(x) for x in nuevo["decisiones"]]
    nuevo["pendientes"] = [redactar(x) for x in nuevo["pendientes"]]
    if isinstance(rec.get("transcript"), str):
        nuevo["transcript"] = rec["transcript"]
    return nuevo


def capture(root, payload):
    """Añade el registro mínimo del turno del payload de UserPromptSubmit al log de su sesión (T-13: nunca el
    texto). Devuelve la ruta escrita o None si no se escribió (payload inválido, `<private>`, sin rastro del
    plugin, opt-out). Nunca lanza más allá de errores de disco que el CLI traga en silencio."""
    if not isinstance(payload, dict) or _politica is None or _politica.es_de_subagente(payload):
        return None                                     # un turno dentro de un subagente no es un turno del usuario
    sid, prompt = payload.get("session_id"), payload.get("prompt")
    if not isinstance(sid, str) or not sid.strip() or not isinstance(prompt, str) or not prompt.strip():
        return None
    if PRIVATE_TAG in prompt.lower():
        return None                                     # opt-out por turno: ni se crea, ni mtime, ni tamaño
    if not proyecto_con_plugin(root):
        return None
    d = os.path.join(root, LOG_DIR_REL)
    if not _journal_activo(root):
        _purgar_logs(d, todos=True)                     # sin journal no hay consumidor: ni estado ni texto heredado
        return None
    if _dev_sesion(root).get("captura") is False:
        _purgar_logs(d, resueltos=None)                 # el journal sigue (`recover` convierte); aquí, la retención
        return None
    JIO.directory(d, create=True)
    _asegurar_gitignore(d)
    path = log_path(root, sid)
    # Señal de inactividad para `recover` (huérfanas de Windows antes de 24 h): la ruta del transcript
    # SOLO si pasa `_transcript_seguro`. Vive en este log local no versionado; nunca llega a la entrada.
    tp = payload.get("transcript_path")
    seguro = tp if isinstance(tp, str) and len(tp) <= ENVELOPE_STR_MAX and _transcript_seguro(tp, sid) else None
    rec = registro_de_turno(_texto_capturable(prompt), transcript=seguro)
    if runtime := _politica.runtime_actual():
        rec["runtime"] = runtime
    with _cerrojo(path):
        with _abrir_log(path) as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        _rotar(path)
    _purgar_logs(d, excepto=path)
    return path


def main(argv=None):
    """Nunca stdout ni stderr, nunca exit ≠ 0 (mismo contrato que `journal.py capture`)."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root")
    try:
        args = parser.parse_args(argv)
        if _politica is None or JIO is None:
            return 0
        # Como `journal.py capture`: el payload entero, UTF-8 con reemplazo; `capture` recorta el turno a
        # CAPTURA_MAX_CHARS (revisión intento 1, B4). Tope de lectura PAYLOAD_MAX_BYTES (intento 2): por
        # encima no se captura (un JSON cortado no se puede leer) y el hook no se cuelga.
        raw = sys.stdin.buffer.read(PAYLOAD_MAX_BYTES + 1)
        if len(raw) > PAYLOAD_MAX_BYTES:
            return 0
        payload = json.loads(raw.decode("utf-8", "replace"))
        root = args.root or os.environ.get("CLAUDE_PROJECT_DIR") or (payload.get("cwd") if isinstance(payload, dict) else None) or "."
        if os.path.isdir(str(root)):
            capture(str(root), payload)
    except BaseException:  # noqa: BLE001 — el turno del usuario no se toca por nada de lo que pase aquí
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
