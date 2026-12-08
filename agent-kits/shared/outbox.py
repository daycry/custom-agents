#!/usr/bin/env python3
"""
outbox.py — cola atómica de staging con claim, done y dead-letter (agent-kits/shared).

Nace en la iniciativa `session-end-durable-capture` (C-05, `design.md` O1) para que la captura de
`SessionEnd` (`journal.py capture-end`) sea instantánea: escribe un *envelope* aquí y la
materialización (con git, IA opt-in, verificación) corre después, de forma recuperable
(`journal.py replay`). El mismo contrato lo reutilizan otros exportadores de memoria
(`knowledge-services` T-07): una sola implementación de cola/staging
atómico para toda la cadena, con la MISMA idempotencia y el MISMO dead-letter.

Solo stdlib; sin red; nunca ejecuta git ni IA (eso es responsabilidad del llamador, no de la cola).

Estructura en disco, bajo `<dir>/` (directorios 0700, ficheros 0600 — la cola puede llevar rutas
de disco y `session_id`, no es información pública, Lente C gap 9 de la revisión intento 1):
  outbox/       envelopes pendientes de reclamar (`<clave>.json`)
  processing/   reclamados, en curso de materialización
  done/         materializados con éxito (`<clave>.json` + `<clave>.json.manifest.json`)
  dead-letter/  descartados con causa (`<clave>.json` + `<clave>.json.causa.json`, con `intentos`)

Contrato (todas las funciones son deterministas, no lanzan por errores de disco esperables):
  escribir(dir, clave, payload) -> ruta
      Serializa `payload` a JSON y lo escribe en `outbox/<clave>.json` con temporal + `os.replace`
      (atómico: nunca hay un `.json` a medias). IDEMPOTENTE por `clave`: si ya existe un envelope
      con esa clave en outbox/, processing/, done/ o dead-letter/, no se reescribe — se devuelve la
      ruta ya existente (el primer envelope de una clave manda; capturar el mismo evento varias
      veces produce una única entrada lógica, CA-03 de la spec). `clave` debe casar
      `^[A-Za-z0-9._-]{1,64}$` (ValueError si no: evita escapar de la cola con `../`, CWE-22).
      La publicación es exclusiva (temporal + `os.link`): aunque dos productores comprueben la
      clave a la vez, el segundo nunca pisa el sobre del primero.
  crear(dir, clave, payload) -> ruta
      Como `escribir`, pero para productores que necesitan saber que el sobre es SUYO (un lote de
      `knowledge-sync`): con el mismo contenido es idempotente (devuelve la ruta existente); con
      OTRO contenido lanza `ClaveOcupada` (subclase de `FileExistsError`) y no toca nada. En un FS
      sin enlaces duros (vfat, exFAT, FUSE, SMB) la exclusividad la da `O_CREAT|O_EXCL` del destino,
      que queda vacío hasta que `os.replace` pone el contenido completo (Windows: `os.rename`, que
      no sobrescribe). Con E/S delegada (`with_io`) falla con `OSError` explícito, nunca degrada a
      sobrescribir.
  reclamar(dir, processing_ttl_s=PROCESSING_TTL_S, clave=None, motivo=None) -> item | None
      Con `clave`, solo puede entregar ESE sobre (el productor reclama su propio lote sin tocar ni
      ceder el paso a los demás pendientes). Con `motivo` (lista), cuando no entrega nada añade
      `{"motivo": ...}`: `cerrojo_ocupado`, `cerrojo_inutilizable`, `backoff` (con `intentos` y
      `no_antes_de` ISO) o `sin_pendientes`. Un sobre vacío y reciente es una publicación a medio
      escribir y no se reclama; pasado `claiming_ttl_s` se entrega como ilegible.
      Antes de nada, barre `processing/` (protegido con `try/except OSError`: un dead-letter/
      inutilizable no debe abortar el barrido ni el resto de la reclamación, gap 31 de la revisión
      intento 2): un item reclamado hace más de `processing_ttl_s` (un proceso murió entre el
      claim y `completar`/`dead_letter`) se re-encola a `outbox/` SIN backoff (es recuperación de un
      worker muerto, no un fallo repetido) con un contador de intentos (sidecar
      `<clave>.json.intentos`), o va a `dead-letter/` con causa «reintentos agotados» al superar
      MAX_INTENTOS (revisión intento 1, gaps 1/22). Después mueve UN envelope pendiente de
      `outbox/` a `processing/` con `os.replace` (mismo nombre de fichero en origen y destino): la
      exclusividad la da un cerrojo de SO no bloqueante sobre `.claim.lock`; sin adquirirlo no
      se entrega ningún item. Los renames por sí solos no garantizan exclusividad en todos los
      filesystems. Al mover, el mtime del destino se refresca a "ahora"
      (gap 25 Critical de la revisión intento 2): el TTL de huérfanos se mide desde la RECLAMACIÓN,
      no desde la creación del envelope — sin esto, un envelope que esperó > `processing_ttl_s` en
      `outbox/` (el caso normal: `replay` corre horas después) se entregaba a DOS trabajadores a la
      vez, porque su mtime heredado de `outbox/` ya superaba la TTL nada más reclamarlo. Los
      candidatos con `no_antes_de` en el futuro (backoff tras un fallo TRANSITORIO, gap 26) se
      saltan. `item` es {"clave", "path", "payload"}; `payload` es `None` si el JSON no es legible
      (envelope venenoso: lo decide el llamador, normalmente `dead_letter` inmediato). Sin
      pendientes -> `None`.
      Entrega AL MENOS UNA VEZ: el re-encolado tras la TTL vuelve a entregar un item cuyo efecto
      pudo haberse producido ya (el proceso murió después del efecto y antes de `completar`). Solo
      es seguro con materializadores IDEMPOTENTES EN DESTINO (el journal reescribe la entrada de un
      `session_id`; un export sustituye el mismo fichero). Un efecto no idempotente (comentario,
      mensaje o issue en un sistema externo) con desenlace incierto no se reintenta solo: el
      llamador comprueba en destino si ya ocurrió o lo manda a `dead_letter` para reconciliarlo.
  completar(item, manifiesto=None) -> ruta
      Mueve el item de `processing/` a `done/` y escribe `<ruta>.manifest.json` con el
      `manifiesto` dado más `hash` (sha256 del contenido) y `completado_en` (si no vienen ya) —
      `completado_en` es la fecha real de materialización, la que usa `purgar_antiguos` (gap 33 de
      la revisión: purgar por mtime del envelope de creación borraba una sesión que esperó semanas
      en la outbox en la MISMA pasada en que se materializaba, sin barrera de idempotencia).
      Limpia el sidecar `.intentos` si lo hubiera.
  dead_letter(item, causa, intentos=None) -> ruta
      Mueve el item de `processing/` a `dead-letter/` y escribe `<ruta>.causa.json` con `causa`,
      `intentos` (el valor real del sidecar `.intentos` si se pasa —gap 43 de la revisión: antes
      `causa.json` declaraba `intentos: 1` tras 3 reintentos porque no leía el sidecar— o
      incrementado desde una causa previa si no) y `en`. Un dead-letter nunca bloquea el resto de
      la cola: es un fichero más, movido y ya.
  reencolar_o_dead_letter(item, causa, intentos_max=MAX_INTENTOS, backoff=True) -> str
      Tras un fallo materializando (item ya en `processing/`): reencola a `outbox/` con el contador
      de intentos incrementado, o dead-letter si ya alcanzó `intentos_max`. Devuelve uno de
      `REENCOLADO`/`DEAD_LETTER`/`ERROR` (gap 45 de la revisión: antes devolvía `bool`, y el
      llamador contaba «dead-letter» también cuando en realidad ni se pudo MOVER el item — el JSON
      de `replay` mentía). Con `backoff=True` (fallo TRANSITORIO real: disco lleno, permisos), el
      reencolado lleva `no_antes_de = ahora + BACKOFF_S × intentos` (creciente): sin esto, un fallo
      permanente agotaba los 3 intentos en milisegundos dentro de la MISMA pasada de `replay` (el
      bucle lo reclamaba al instante) y la sesión acababa en dead-letter sin haber esperado nada
      entre reintentos (gap 26 Critical). Con `backoff=False` (recuperación de huérfanos de
      `processing/`: no es un fallo del código, es un worker muerto) el reencolado es inmediato.
  reintentar_dead_letter(dir) -> int
      Mueve TODO `dead-letter/` de vuelta a `outbox/` con el contador de intentos a 0 (remedio
      nombrado, gap 26: sin esto una sesión en dead-letter se perdía para siempre — `journal.py
      replay --reintentar-dead-letter`, que `/doctor` nombrará en T-06). Devuelve cuántos se
      movieron.
  estado(dir) -> {"outbox", "processing", "done", "dead-letter", "durabilidad", "permisos"}
      Contadores de envelopes (`.json` que no sean `.manifest.json`/`.causa.json`/`.intentos`) por
      carpeta, más `durabilidad` ("ok"/"degradada" si algún `fsync` de esta cola falló alguna vez,
      best-effort, gap 21) y `permisos` ("ok"/"degradados" si algún `chmod 0700/0600` de esta cola
      falló alguna vez, gap 46). Sin `dir` -> todo a 0.
  purgar_antiguos(dir, sub, dias) -> int
      Borra ficheros de `<dir>/<sub>/` (con sus sidecars) cuyo `completado_en` (del
      `.manifest.json`, NO el mtime del envelope) supera `dias` días; sin ese campo, NO se purga
      (gap 33). Usado por `journal.py replay` para no dejar crecer `done/` para siempre (gap 22);
      `dead-letter/` se conserva a propósito (nunca lo llama el replay).
  limpiar_tmp_huerfanos(dir, ttl_s=PROCESSING_TTL_S) -> int
      Borra temporales huérfanos (un corte a mitad de escritura, o un fichero plantado) cuyo
      nombre EMPIEZA por `.tmp-` (gap 35 de la revisión: decidir por subcadena `".tmp-"` borraba en
      silencio una clave legítima como `export.tmp-2026` que la contuviera) con más de `ttl_s` en
      `outbox/`/`processing/`.
  purgar(dir, confirmar=True) -> bool
      Borra el árbol completo de `dir`. Sin `confirmar=True` no hace nada (devuelve `False`): es el
      único borrado TOTAL de la cola (CA-12 de la spec: uninstall/upgrade del plugin nunca la toca).
"""
import calendar
import contextlib
import errno
import hashlib
import json
import math
import os
import re
import shutil
import stat
import sys
import tempfile
import time

import builtins
import contextvars
import io

# Consola Windows (cp1252) o tuberías: reconfigurar ANTES de leer o imprimir nada (GOT-005).
for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001 — sin reconfigure, ya leído o None (capsys, pythonw)

_IO = contextvars.ContextVar('outbox_local_io', default=None)


@contextlib.contextmanager
def with_io(owner):
    """Optional bounded I/O supplied by the local producer, never persisted as authority."""
    token = _IO.set(owner)
    try:
        yield
    finally:
        _IO.reset(token)


def _guard_path(path, directory=False):
    owner = _IO.get()
    if owner is None:return
    try:
        if directory:
            owner.IO.dirs(path)
        else:
            if not owner.directory(os.path.dirname(os.path.abspath(path))):return
            if os.path.lexists(path):owner.IO.file(path)
    except (ValueError, OSError) as error:
        raise OSError('unsafe outbox path') from error


def _open(path, mode='r', *args, **kwargs):
    owner = _IO.get()
    if owner is None:return builtins.open(path, mode, *args, **kwargs)
    try:
        if mode in ('r', 'rb'):
            raw = owner.read(path)
            if raw is None:raise FileNotFoundError(path)
            return io.BytesIO(raw) if mode == 'rb' else io.StringIO(raw.decode(kwargs.get('encoding') or 'utf8'))
        if mode == 'a':return owner.append(path)
        if mode == 'w':
            _guard_path(path)
            class AtomicText(io.StringIO):
                def close(self):
                    if not self.closed:
                        try:
                            owner.write(path, self.getvalue().encode('utf8'))
                        except ValueError as error:
                            raise OSError('unsafe outbox publication') from error
                        finally:
                            super().close()
                def __exit__(self, kind, value, traceback):
                    if kind is None:self.close()
                    else:super().close()
            return AtomicText()
        raise ValueError('unsupported outbox I/O mode')
    except ValueError as error:
        raise OSError('unsafe outbox file') from error


def _replace(source, target):
    _guard_path(source);_guard_path(target)
    return os.replace(source, target)


def _remove(path):
    _guard_path(path)
    return os.remove(path)


def _utime(path, times):
    _guard_path(path)
    return os.utime(path, times)


SUBDIRS = ("outbox", "processing", "done", "dead-letter")
_CLAVE_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
INTENTOS_SUFFIX = ".intentos"
CLAIMED_AT_SUFFIX = ".claimed_at"   # sidecar de respaldo con el instante REAL de reclamación (gap 50)
CLAIMING_SUFFIX = ".claiming"       # nombre temporal en processing/ mientras se refresca el mtime (gap 50)
PROCESSING_TTL_S = 600              # un item reclamado más de esto sin completar/dead-letter se re-encola (gap 1)
MAX_INTENTOS = 3                    # tras esto, dead-letter con causa «reintentos agotados» (gap 1/22)
BACKOFF_S = 60                      # backoff base tras un fallo TRANSITORIO; crece × nº de intento (gap 26)
BACKOFF_MAX_S = 3600                # tope de `no_antes_de` (gap 51): un salto de reloj o un sidecar
                                     # corrupto no debe dejar un item inalcanzable para siempre
CLAIMING_TTL_S = 30                 # un `.claiming` en processing/ (reclamación a medias, N-1) con más de
                                     # esto sin llegar al rename final es un proceso muerto entre pasos —
                                     # se devuelve a outbox/, NUNCA queda huérfano para siempre
_DEGRADADO_MARKER = ".durabilidad-degradada"    # sentinela en <dir>/: algún fsync de esta cola falló alguna vez
_PERMISOS_MARKER = ".permisos-degradados"       # sentinela en <dir>/: algún chmod de esta cola falló alguna vez
_RECLAMACION_MARKER = ".reclamacion-degradada"  # sentinela en <dir>/: `os.utime` al reclamar falló alguna vez (gap 50)
_RECUPERADOS_CLAIMING_MARKER = ".claiming-recuperados"  # contador best-effort de `.claiming` huérfanos recuperados (N-1)

REENCOLADO = "reencolado"
DEAD_LETTER = "dead_letter"
ERROR = "error"


def _iso_now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _iso_a_epoch(s):
    """`AAAA-MM-DDTHH:MM:SSZ` (UTC) -> epoch, o `None` si no parsea (gap 33: sin `completado_en`
    legible, `purgar_antiguos` no debe purgar por defecto a mtime)."""
    try:
        return calendar.timegm(time.strptime(str(s), "%Y-%m-%dT%H:%M:%SZ"))
    except (ValueError, TypeError):
        return None


def _marcar_degradado(dir_):
    """Sentinela best-effort: `estado()` lo lee para avisar «durabilidad: degradada» (gap 21)."""
    try:
        os.makedirs(dir_, exist_ok=True)
        _open(os.path.join(dir_, _DEGRADADO_MARKER), "a", encoding="utf-8").close()
    except OSError:
        pass


def _marcar_permisos_degradados(dir_):
    """Sentinela best-effort: `estado()` lo lee para avisar «permisos: degradados» (gap 46: un
    `chmod` que falla hoy se traga en silencio sin ninguna señal)."""
    try:
        os.makedirs(dir_, exist_ok=True)
        _open(os.path.join(dir_, _PERMISOS_MARKER), "a", encoding="utf-8").close()
    except OSError:
        pass


def _marcar_reclamacion_degradada(dir_):
    """Sentinela best-effort: `estado()` lo lee para avisar «reclamacion: degradada» (gap 50: si
    `os.utime` falla al reclamar, el item vuelve a `outbox/` en vez de arriesgar doble entrega, pero
    eso no debe quedar en silencio)."""
    try:
        os.makedirs(dir_, exist_ok=True)
        _open(os.path.join(dir_, _RECLAMACION_MARKER), "a", encoding="utf-8").close()
    except OSError:
        pass


def _incrementar_recuperados_claiming(dir_):
    """Contador best-effort (fichero de texto plano en `<dir_>/`) de cuántos `.claiming` huérfanos ha
    recuperado `_reclamar_huerfanos` a lo largo de la vida de esta cola: `estado()` lo expone en
    `recuperados_claiming` (N-1). Nunca lanza; si no se puede leer/escribir, se degrada en silencio
    (igual que el resto de sentinelas de esta cola)."""
    path = os.path.join(dir_, _RECUPERADOS_CLAIMING_MARKER)
    n = 0
    with contextlib.suppress(OSError, ValueError):
        with _open(path, encoding="utf-8") as fh:
            n = int((fh.read() or "0").strip())
    with contextlib.suppress(OSError):
        os.makedirs(dir_, exist_ok=True)
        with _open(path, "w", encoding="utf-8") as fh:
            fh.write(str(n + 1))


def _leer_recuperados_claiming(dir_):
    try:
        with _open(os.path.join(dir_, _RECUPERADOS_CLAIMING_MARKER), encoding="utf-8") as fh:
            return int((fh.read() or "0").strip())
    except (OSError, ValueError):
        return 0


def _mkdir_privado(path, dir_raiz=None):
    """`makedirs` + `chmod 0700`: la cola puede llevar rutas de disco y `session_id` (gap 9). Si el
    `chmod` falla, se marca `permisos: degradados` en `dir_raiz` (o `path` si no se da) en vez de
    tragarse el fallo en silencio (gap 46)."""
    owner = _IO.get()
    if owner is not None:owner.directory(path, create=True)
    else:os.makedirs(path, exist_ok=True)
    try:
        _guard_path(path, directory=True)
        os.chmod(path, 0o700)
    except OSError:
        _marcar_permisos_degradados(dir_raiz or path)


def _fsync_dir(dirpath):
    """`fsync` del directorio tras un `os.replace` (POSIX; no aplica en Windows, se ignora ahí):
    sin esto, la entrada del directorio puede no sobrevivir a un corte aunque el fichero sí
    (gap 21). Devuelve True si se pudo, False si se degrada (no bloquea)."""
    if os.name == "nt":
        return True
    try:
        fd = os.open(dirpath, os.O_RDONLY)
    except OSError:
        return False
    try:
        os.fsync(fd)
        return True
    except OSError:
        return False
    finally:
        try:
            os.close(fd)
        except OSError:
            pass


def _escribir_atomico(destino, contenido, dir_raiz=None):
    """Temporal en la misma carpeta con prefijo `.tmp-` AL INICIO del nombre (gap 35: un prefijo a
    mitad de camino, `<clave>.tmp-<n>`, es indistinguible por subcadena de una clave legítima que
    contenga `.tmp-`) + `os.replace`: nunca deja el destino a medias aunque el proceso muera a
    mitad de la escritura (CA-04 de la spec). `fsync` del fichero y del directorio; si cualquiera
    de los dos degrada, se marca en `dir_raiz` (o en el padre de `destino` si no se da) para que
    `estado()` lo reporte."""
    owner = _IO.get()
    if owner is not None:
        try:
            owner.write(destino, contenido.encode('utf8'), allow_degraded_sync=True)
        except ValueError as error:
            if str(error) != 'durability_degraded':raise OSError('unsafe outbox publication') from error
            _marcar_degradado(dir_raiz or os.path.dirname(destino))
        return
    carpeta = os.path.dirname(destino) or "."
    fd, tmp = tempfile.mkstemp(dir=carpeta, prefix=".tmp-", suffix=".json")
    ok = True
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(contenido)
            fh.flush()
            try:
                os.fsync(fh.fileno())
            except OSError:
                ok = False           # fsync no disponible (algunos FS de red): degradación, no bloqueo
        _replace(tmp, destino)
    except BaseException:
        with contextlib.suppress(OSError):
            _remove(tmp)
        raise
    if not _fsync_dir(carpeta):
        ok = False
    if not ok:
        _marcar_degradado(dir_raiz or os.path.dirname(carpeta) or carpeta)


def _localizar(dir_, clave):
    """Ruta del envelope `clave` en cualquiera de las cuatro carpetas, o `None` si no existe en
    ninguna (usado por `escribir` para la idempotencia más allá de `outbox/`). Un `.claiming` en
    `processing/` (reclamación a medias o huérfana, N-1) TAMBIÉN cuenta como "existe": sin esto,
    `escribir()` con la misma clave de un envelope que se está reclamando (o que quedó huérfano tras
    un corte) crea un segundo envelope en `outbox/`, rompiendo CA-03."""
    for sub in SUBDIRS:
        p = os.path.join(dir_, sub, f"{clave}.json")
        _guard_path(p)
        if os.path.isfile(p):
            return p
    p_claiming = os.path.join(dir_, "processing", f"{clave}.json{CLAIMING_SUFFIX}")
    _guard_path(p_claiming)
    if os.path.isfile(p_claiming):
        return p_claiming
    return None


class ClaveOcupada(FileExistsError):
    """La clave ya existe en la cola con OTRO contenido: `crear` no la sobrescribe ni la reutiliza."""


# errno con el que un sistema de ficheros dice «no admito enlaces duros» (FAT, algunos SMB/FUSE).
# EACCES: SMB/CIFS lo devuelve para `link`; como el temporal ya se creó en la misma carpeta, no es
# falta de permiso de escritura (y si lo fuera, la reserva con O_EXCL falla con el error real).
_SIN_ENLACES_ERRNOS = frozenset(getattr(errno, n) for n in ("EPERM", "EACCES", "EOPNOTSUPP", "ENOTSUP", "ENOSYS",
                                                            "EXDEV", "EINVAL", "EMLINK")
                                if hasattr(errno, n))
# Windows: `os.rename` falla si el destino existe, así que publica sin pisar en un solo paso.
_RENAME_NO_PISA = os.name == "nt"


class _SinCreacionExclusiva(OSError):
    """No hay creación exclusiva disponible (E/S delegada con `with_io`)."""


def _reservar_y_reemplazar(tmp, destino):
    """Publicación exclusiva sin enlaces duros: `O_CREAT|O_EXCL` reserva el destino (vacío) y
    `os.replace` pone encima el temporal completo, que es nuestro. Los lectores ignoran un sobre
    vacío reciente (`_reclamar`). Devuelve False si el destino ya existía."""
    try:
        fd = os.open(destino, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return False
    os.close(fd)
    try:
        os.replace(tmp, destino)
    except BaseException:
        with contextlib.suppress(OSError):
            if os.stat(destino).st_size == 0:
                os.remove(destino)          # la reserva vacía era nuestra: no dejarla huérfana
        raise
    return True


def _publicar_sin_pisar(destino, contenido, dir_raiz):
    """Publica `contenido` en `destino` SOLO si no existe todavía; devuelve False si ya existía.

    Temporal completo y sincronizado en la misma carpeta y después `os.link`, que es atómico y
    falla con `FileExistsError` si el destino ya está (POSIX y NTFS): nunca hay un `.json` a
    medias ni un sobre ajeno pisado, a diferencia de `os.replace`. Sin enlaces duros, Windows usa
    `os.rename`, que tampoco sobrescribe; en otro sistema, `_reservar_y_reemplazar`."""
    carpeta = os.path.dirname(destino) or "."
    fd, tmp = tempfile.mkstemp(dir=carpeta, prefix=".tmp-", suffix=".json")
    sincronizado = True
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(contenido)
            fh.flush()
            try:
                os.fsync(fh.fileno())
            except OSError:
                sincronizado = False
        try:
            os.link(tmp, destino)
        except FileExistsError:
            return False
        except OSError as error:
            if error.errno not in _SIN_ENLACES_ERRNOS:
                raise                   # disco lleno, E/S...: fallo real, no falta de soporte
            if _RENAME_NO_PISA:
                try:
                    os.rename(tmp, destino)
                except FileExistsError:
                    return False
            elif not _reservar_y_reemplazar(tmp, destino):
                return False
            tmp = None
    finally:
        if tmp is not None:
            with contextlib.suppress(OSError):
                os.remove(tmp)
    if not (_fsync_dir(carpeta) and sincronizado):
        _marcar_degradado(dir_raiz)
    return True


def _validar_clave(clave):
    if not isinstance(clave, str) or not _CLAVE_RE.match(clave):
        raise ValueError(f"clave de outbox inválida: {clave!r}")


def escribir(dir_, clave, payload):
    """Escribe `payload` en `outbox/<clave>.json` sin dejarlo nunca a medias. Idempotente por clave:
    si ya hay un envelope con esa clave en cualquier carpeta de la cola, no se reescribe — y la
    publicación es exclusiva, así que tampoco lo pisa otro productor que comprobó la clave a la
    vez (T-05 auditoria-astra). `ValueError` si `clave` no casa `^[A-Za-z0-9._-]{1,64}$` (gap 23:
    sin esto, `../../ESCAPE` crea fuera de la cola)."""
    _validar_clave(clave)
    existente = _localizar(dir_, clave)
    if existente is not None:
        return existente
    outbox_dir = os.path.join(dir_, "outbox")
    _mkdir_privado(outbox_dir, dir_raiz=dir_)
    destino = os.path.join(outbox_dir, f"{clave}.json")
    contenido = json.dumps(payload, ensure_ascii=False, indent=2)
    if _IO.get() is None:
        _publicar_sin_pisar(destino, contenido, dir_)
        return destino
    _escribir_atomico(destino, contenido, dir_raiz=dir_)
    return destino


def _mismo_contenido(path, payload):
    try:
        with _open(path, encoding="utf-8") as fh:
            return json.load(fh) == json.loads(json.dumps(payload, ensure_ascii=False))
    except (OSError, ValueError):
        return False


def crear(dir_, clave, payload):
    """Crea el sobre `clave` con creación EXCLUSIVA y devuelve su ruta.

    Mismo contenido ya en la cola (en cualquier carpeta) -> idempotente, devuelve esa ruta.
    Otro contenido -> `ClaveOcupada`; nunca sobrescribe ni deja que el llamador procese un lote
    ajeno como propio. Sin creación exclusiva disponible -> `OSError` explícito."""
    _validar_clave(clave)
    if _IO.get() is not None:
        raise _SinCreacionExclusiva("crear: la creación exclusiva no admite E/S delegada (with_io)")
    contenido = json.dumps(payload, ensure_ascii=False, indent=2)
    existente = _localizar(dir_, clave)
    if existente is None:
        outbox_dir = os.path.join(dir_, "outbox")
        _mkdir_privado(outbox_dir, dir_raiz=dir_)
        destino = os.path.join(outbox_dir, f"{clave}.json")
        if _publicar_sin_pisar(destino, contenido, dir_):
            return destino
        existente = _localizar(dir_, clave) or destino
    if _mismo_contenido(existente, payload):
        return existente
    raise ClaveOcupada(f"la clave `{clave}` ya existe en la cola con otro contenido")


def _leer_sidecar(path):
    """`{"intentos": int, "no_antes_de": float}` del sidecar `.intentos` (gap 26: pasa de un
    entero plano a JSON para llevar también el backoff); defaults a ceros si no existe o no
    parsea."""
    try:
        with _open(path, encoding="utf-8") as fh:
            data = json.loads(fh.read() or "{}")
        if isinstance(data, dict):
            return {"intentos": int(data.get("intentos", 0)), "no_antes_de": float(data.get("no_antes_de", 0) or 0)}
    except (OSError, ValueError, TypeError):
        pass
    return {"intentos": 0, "no_antes_de": 0.0}


def _escribir_sidecar(path, intentos, no_antes_de, dir_raiz=None):
    with contextlib.suppress(OSError):
        _escribir_atomico(path, json.dumps({"intentos": intentos, "no_antes_de": no_antes_de}), dir_raiz=dir_raiz)


def _no_antes_de_valido(no_antes_de, ahora):
    """Normaliza `no_antes_de` (gap 51 de la revisión intento 3): un salto de reloj hacia delante o
    un sidecar corrupto podían dejar un valor no finito o absurdamente lejano — sin tope, el item
    quedaba inalcanzable PARA SIEMPRE (`reintentar_dead_letter` no mira `outbox/`). Un valor que no
    parsea a `float`, no es finito, o supera `ahora + BACKOFF_MAX_S` se trata como 0.0 (reclamable
    de inmediato) en vez de respetarlo tal cual."""
    try:
        nad = float(no_antes_de)
    except (TypeError, ValueError):
        return 0.0
    if not math.isfinite(nad) or nad - ahora > BACKOFF_MAX_S:
        return 0.0
    return nad


def _leer_claimed_at(path):
    """Instante (epoch, `float`) del sidecar `<clave>.json.claimed_at`, o `None` si no existe o no
    parsea (gap 50: respaldo del mtime para medir el TTL de huérfanos si `os.utime` degradara)."""
    try:
        with _open(path, encoding="utf-8") as fh:
            return float(fh.read().strip())
    except (OSError, ValueError):
        return None


def en_backoff(dir_):
    """`(n, proxima_iso)`: cuántos items de `outbox/` tienen `no_antes_de` válido en el futuro, y la
    fecha ISO del más próximo a liberarse (`None` si ninguno). Gap 51: antes `replay` no distinguía
    «outbox vacío» de «outbox con backoff pendiente» — devolvía `restantes: 1, avisos: []` sin
    explicar por qué no avanzaba."""
    outbox_dir = os.path.join(dir_, "outbox")
    try:
        nombres = [f for f in os.listdir(outbox_dir) if f.endswith(".json") and not f.startswith(".tmp-")]
    except OSError:
        return 0, None
    ahora = time.time()
    pendientes = []
    for nombre in nombres:
        sidecar = _leer_sidecar(os.path.join(outbox_dir, nombre) + INTENTOS_SUFFIX)
        nad = _no_antes_de_valido(sidecar["no_antes_de"], ahora)
        if nad > ahora:
            pendientes.append(nad)
    if not pendientes:
        return 0, None
    return len(pendientes), time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(min(pendientes)))


def reintentar_ahora(dir_):
    """Pone `no_antes_de` a 0 en TODOS los sidecars de `outbox/` (gap 51): complementario a
    `reintentar_dead_letter` (que opera sobre `dead-letter/`) — `journal.py replay
    --reintentar-ahora` para un salto de reloj o un skew que dejó items en backoff que ya deberían
    ser reclamables. Devuelve cuántos tenían backoff pendiente y se liberaron."""
    outbox_dir = os.path.join(dir_, "outbox")
    try:
        nombres = [f for f in os.listdir(outbox_dir) if f.endswith(".json") and not f.startswith(".tmp-")]
    except OSError:
        return 0
    ahora = time.time()
    liberados = 0
    for nombre in nombres:
        sidecar_path = os.path.join(outbox_dir, nombre) + INTENTOS_SUFFIX
        if not os.path.isfile(sidecar_path):
            continue
        sc = _leer_sidecar(sidecar_path)
        if _no_antes_de_valido(sc["no_antes_de"], ahora) > ahora:
            liberados += 1
        _escribir_sidecar(sidecar_path, sc["intentos"], 0.0, dir_raiz=dir_)
    return liberados


def _mover_a_outbox_con_intentos(src, intentos, no_antes_de=0.0):
    """`processing/<clave>.json` -> `outbox/<clave>.json`, dejando `.intentos` al día (con
    `no_antes_de` para el backoff, gap 26). Devuelve `True` si se movió."""
    dir_ = os.path.dirname(os.path.dirname(src))
    outbox_dir = os.path.join(dir_, "outbox")
    _mkdir_privado(outbox_dir, dir_raiz=dir_)
    dst = os.path.join(outbox_dir, os.path.basename(src))
    try:
        _replace(src, dst)
    except OSError:
        return False
    _escribir_sidecar(dst + INTENTOS_SUFFIX, intentos, no_antes_de, dir_raiz=dir_)
    with contextlib.suppress(OSError):
        _remove(src + INTENTOS_SUFFIX)
    with contextlib.suppress(OSError):
        _remove(src + CLAIMED_AT_SUFFIX)     # gap 50: reencolado a outbox/ ya no está "reclamado"
    return True


def dead_letter(item, causa, intentos=None):
    """`processing/` -> `dead-letter/`; escribe `<ruta>.causa.json` con `causa`, `intentos` (el
    valor REAL pasado por el llamador —del sidecar `.intentos`, gap 43— o incrementado desde una
    causa previa si no se da) y `en`. Nunca bloquea el resto de la cola: es un fichero más, movido
    y ya (CA-06 de la spec)."""
    dst = _mover_desde_processing(item, "dead-letter")
    causa_path = dst + ".causa.json"
    if intentos is None:
        intentos = 1
        try:
            with _open(causa_path, encoding="utf-8") as fh:      # cerrado explícitamente (gap 23: fugaba el fd)
                prev = json.load(fh)
            intentos = int(prev.get("intentos", 0)) + 1
        except (OSError, ValueError, TypeError):
            pass
    _escribir_atomico(causa_path, json.dumps({"causa": str(causa), "intentos": int(intentos), "en": _iso_now()},
                                              ensure_ascii=False, indent=2))
    return dst


def reencolar_o_dead_letter(item, causa, intentos_max=MAX_INTENTOS, backoff=True):
    """Tras un fallo materializando (item ya en `processing/`): reencola a `outbox/` con el
    contador de intentos incrementado (con backoff creciente si `backoff=True`: fallo TRANSITORIO
    real), o dead-letter si ya alcanzó `intentos_max` (con el contador REAL, gap 43). Devuelve
    `REENCOLADO`/`DEAD_LETTER`/`ERROR` (gap 45: nunca un `bool` que el llamador podía malinterpretar
    como «se movió a dead-letter» cuando en realidad ni se pudo mover)."""
    src = item["path"] if isinstance(item, dict) else str(item)
    intentos = _leer_sidecar(src + INTENTOS_SUFFIX)["intentos"] + 1
    if intentos >= intentos_max:
        try:
            dead_letter(item, f"{causa} (reintentos agotados)", intentos=intentos)
        except OSError:
            # el sidecar `.intentos` se conserva TAL CUAL en el fallo (no se toca aquí): si se
            # borrara también en el camino de error, el próximo intento perdería la cuenta de
            # escaladas y volvería a reencolar en vez de seguir camino a dead-letter (gap 31/43).
            return ERROR
        return DEAD_LETTER
    # gap 51: tope también al ESCRIBIR (además de al leer en `reclamar`/`en_backoff`) — nunca se
    # persiste un `no_antes_de` más allá de `BACKOFF_MAX_S`, aunque `BACKOFF_S × intentos` fuera a más.
    no_antes_de = min(time.time() + BACKOFF_S * intentos, time.time() + BACKOFF_MAX_S) if backoff else 0.0
    try:
        ok = _mover_a_outbox_con_intentos(src, intentos, no_antes_de)
    except OSError:
        return ERROR
    return REENCOLADO if ok else ERROR


def ceder_paso(item, cortesia_s=5.0):
    """`processing/` -> `outbox/` SIN tocar el contador `.intentos` (gap 128/139, `knowledge-
    services` T-07-fix3): para un envelope AJENO (de otro backend/productor) que `reclamar()`
    entregó por delante del que nos interesa — no es un fallo SUYO, es una colisión de orden
    alfabético; `reencolar_o_dead_letter` incrementaría su contador de reintentos por algo que
    nunca falló. Preserva el `intentos` YA guardado (lo lee del sidecar `.intentos` actual, lo
    reescribe TAL CUAL) y fija `no_antes_de = ahora + cortesia_s` (tope por `_no_antes_de_valido`
    en la lectura) para que el MISMO proceso no lo vuelva a reclamar en la siguiente vuelta de su
    propio bucle de drenaje/reclamo, dejando paso al envelope que sí le interesa. Antes esta lógica
    vivía duplicada en `knowledge-sync.py` (`_devolver_envelope_ajeno`), reescribiendo a mano el
    formato de los sidecars — única fuente de verdad del formato: aquí. Devuelve `True` si se
    movió, `False` si la ruta ya no existía (recogida por otro proceso entre medias — no es un
    error)."""
    src = item["path"] if isinstance(item, dict) else str(item)
    if not os.path.isfile(src):
        return False
    intentos = _leer_sidecar(src + INTENTOS_SUFFIX)["intentos"]
    no_antes_de = time.time() + cortesia_s
    try:
        return _mover_a_outbox_con_intentos(src, intentos, no_antes_de)
    except OSError:
        return False


def reintentar_dead_letter(dir_):
    """Mueve TODO `dead-letter/` de vuelta a `outbox/` con el contador de intentos a 0: remedio
    nombrado para una sesión que se creía perdida para siempre (gap 26; `/doctor`, T-06, lo
    nombrará). Borra los sidecars `.causa.json`/`.intentos`. Devuelve cuántos se movieron."""
    dl_dir = os.path.join(dir_, "dead-letter")
    try:
        nombres = [f for f in os.listdir(dl_dir)
                   if f.endswith(".json") and not f.endswith((".causa.json", ".manifest.json"))]
    except OSError:
        return 0
    outbox_dir = os.path.join(dir_, "outbox")
    _mkdir_privado(outbox_dir, dir_raiz=dir_)
    movidos = 0
    for nombre in nombres:
        src = os.path.join(dl_dir, nombre)
        dst = os.path.join(outbox_dir, nombre)
        try:
            _replace(src, dst)
        except OSError:
            continue
        with contextlib.suppress(OSError):
            _remove(src + ".causa.json")
        with contextlib.suppress(OSError):
            _remove(src + INTENTOS_SUFFIX)
        movidos += 1
    return movidos


def _recuperar_claiming_huerfanos(dir_, proc_dir, nombres_todos, claiming_ttl_s, errores):
    """Devuelve a `outbox/` los `.claiming` de `processing/` con más de `claiming_ttl_s` sin llegar
    al rename final de `reclamar()` (N-1 Critical): un proceso muerto ENTRE el `os.replace` a
    `.claiming` y el rename final (o entre `.claiming` y `os.utime`) dejaba antes un huérfano que
    NINGÚN barrido veía (`endswith('.json')` no casa con `.claiming`). Si ya hay un envelope con esa
    clave en `outbox/` (otro proceso lo repuso primero), el `.claiming` sobrante se borra en vez de
    pisar el existente. Cuenta cada recuperación en el sentinela `recuperados_claiming` de `estado()`."""
    claimings = [f for f in nombres_todos if f.endswith(CLAIMING_SUFFIX)]
    if not claimings:
        return
    outbox_dir = os.path.join(dir_, "outbox")
    ahora = time.time()
    for nombre in claimings:
        src = os.path.join(proc_dir, nombre)
        try:
            _guard_path(src)
            edad = ahora - os.stat(src).st_mtime
        except OSError:
            continue
        if edad <= claiming_ttl_s:
            continue                # reclamación en curso legítima (otro `reclamar()` a mitad de camino)
        clave_json = nombre[:-len(CLAIMING_SUFFIX)]           # "<clave>.json"
        dst = os.path.join(outbox_dir, clave_json)
        try:
            _mkdir_privado(outbox_dir, dir_raiz=dir_)
            if os.path.exists(dst):
                _remove(src)                                 # ya hay uno en outbox/: el claiming sobra
            else:
                _replace(src, dst)
            _incrementar_recuperados_claiming(dir_)
        except OSError as e:
            errores.append({"clave": clave_json[:-len(".json")], "causa": f"claiming huérfano: {e}"})


def _reclamar_huerfanos(dir_, ttl_s, claiming_ttl_s=CLAIMING_TTL_S):
    """Barre `processing/`: los items reclamados hace más de `ttl_s` (un proceso murió entre el
    claim y `completar`/`dead_letter`, gap 1 Critical de la revisión) se re-encolan SIN backoff
    (`backoff=False`: no es un fallo repetido del código, es un worker muerto) con contador de
    intentos, o van a `dead-letter/` al superar MAX_INTENTOS. Protegido con `try/except OSError`
    (gap 31 de la revisión intento 2): un `dead-letter/` inutilizable (p.ej. un fichero en vez de
    carpeta) no debe abortar el barrido — se cuenta en `errores` y el resto de la reclamación
    sigue. Además (N-1 Critical), recupera los `.claiming` huérfanos con más de `claiming_ttl_s`
    (reclamación de `reclamar()` interrumpida a medias, ver `_recuperar_claiming_huerfanos`)."""
    proc_dir = os.path.join(dir_, "processing")
    errores = []
    try:
        _guard_path(proc_dir, directory=True)
        nombres_todos = os.listdir(proc_dir)
    except OSError:
        return errores
    _recuperar_claiming_huerfanos(dir_, proc_dir, nombres_todos, claiming_ttl_s, errores)
    nombres = [f for f in nombres_todos if f.endswith(".json") and not f.startswith(".tmp-")
               and not f.endswith((".manifest.json", ".causa.json"))]
    ahora = time.time()
    for nombre in nombres:
        src = os.path.join(proc_dir, nombre)
        claimed = _leer_claimed_at(src + CLAIMED_AT_SUFFIX)   # gap 50: respaldo si `os.utime` degradó
        if claimed is not None:
            edad = ahora - claimed
        else:
            try:
                _guard_path(src)
                edad = ahora - os.stat(src).st_mtime
            except OSError:
                continue
        if edad <= ttl_s:
            continue
        item = {"clave": nombre[:-len(".json")], "path": src, "payload": None}
        try:
            resultado = reencolar_o_dead_letter(item, "envelope huérfano en processing/ (proceso interrumpido)",
                                                backoff=False)
        except Exception as e:  # noqa: BLE001 — defensa extra: nada de esto debe abortar el barrido
            errores.append({"clave": item["clave"], "causa": str(e)})
            continue
        if resultado == ERROR:
            errores.append({"clave": item["clave"], "causa": "no se pudo reencolar ni mandar a dead-letter"})
    return errores


def _mtime_ns(path):
    try:
        return os.stat(path).st_mtime_ns
    except OSError:
        return 0


# errno de un cerrojo no bloqueante que otro proceso ya tiene (flock: EWOULDBLOCK/EAGAIN;
# msvcrt.locking: EACCES/EDEADLOCK).
_CERROJO_OCUPADO_ERRNOS = frozenset(getattr(errno, n) for n in ("EWOULDBLOCK", "EAGAIN", "EACCES", "EDEADLK",
                                                                "EDEADLOCK")
                                    if hasattr(errno, n))


def _anotar(motivo, causa, **datos):
    if motivo is not None:
        motivo.append({"motivo": causa, **datos})


def reclamar(dir_, processing_ttl_s=PROCESSING_TTL_S, errores=None, claiming_ttl_s=CLAIMING_TTL_S,
             clave=None, motivo=None):
    """Serializa el barrido y claim con un cerrojo de SO no bloqueante; sin él, no entrega items.
    Con `clave`, solo puede entregar ese sobre. Con `motivo` (lista), anota por qué no entregó
    nada: `cerrojo_ocupado`, `cerrojo_inutilizable`, `backoff` o `sin_pendientes`."""
    if clave is not None:
        _validar_clave(clave)
    if not os.path.isdir(dir_):
        _anotar(motivo, "sin_pendientes")
        return None
    fd, unlock = None, None
    try:
        try:
            path = os.path.join(dir_, ".claim.lock")
            try:
                previo = os.lstat(path)
            except FileNotFoundError:
                previo = None
            if previo is not None and (not stat.S_ISREG(previo.st_mode) or previo.st_nlink != 1):
                _anotar(motivo, "cerrojo_inutilizable", detalle="no es un fichero regular con un solo enlace")
                return None
            fd = os.open(path, os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
            abierto, actual = os.fstat(fd), os.lstat(path)
            # Windows no ofrece O_NOFOLLOW: comprobar identidad antes de bloquear el descriptor.
            if (not stat.S_ISREG(actual.st_mode) or actual.st_nlink != 1
                    or (abierto.st_dev, abierto.st_ino) != (actual.st_dev, actual.st_ino)):
                _anotar(motivo, "cerrojo_inutilizable", detalle="sustituido al abrirlo")
                return None
        except OSError as error:
            _anotar(motivo, "cerrojo_inutilizable", detalle=f"{type(error).__name__}: {error}")
            return None
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                unlock = lambda: msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                unlock = lambda: fcntl.flock(fd, fcntl.LOCK_UN)
        except (OSError, ImportError) as error:
            if isinstance(error, OSError) and error.errno in _CERROJO_OCUPADO_ERRNOS:
                _anotar(motivo, "cerrojo_ocupado")
            else:
                _anotar(motivo, "cerrojo_inutilizable", detalle=f"{type(error).__name__}: {error}")
            return None
        return _reclamar(dir_, processing_ttl_s, errores, claiming_ttl_s, clave=clave, motivo=motivo)
    finally:
        if unlock:
            with contextlib.suppress(OSError):
                unlock()
        if fd is not None:
            with contextlib.suppress(OSError):
                os.close(fd)


def _reclamar(dir_, processing_ttl_s=PROCESSING_TTL_S, errores=None, claiming_ttl_s=CLAIMING_TTL_S,
              clave=None, motivo=None):
    """Reclama UN envelope pendiente: primero re-encola/dead-letter los huérfanos de `processing/`
    (gap 1; si se pasa una lista en `errores`, se le añaden los errores del barrido — gap 52 de la
    revisión intento 3: antes `_reclamar_huerfanos` los calculaba y `reclamar` los descartaba, así
    que un envelope atascado en `processing/` era invisible en el JSON de `replay`), luego mueve
    `outbox/<clave>.json` a `processing/` EN DOS PASOS (gap 50 de la revisión intento 3):

      1. `os.replace` a un nombre TEMPORAL `<clave>.json.claiming` dentro de `processing/`.
      2. `os.utime` sobre ese temporal para refrescar el mtime a "ahora" (gap 25 Critical: el TTL de
         huérfanos se mide desde la RECLAMACIÓN, no desde la creación del envelope).
      3. `os.replace` del temporal al nombre FINAL `<clave>.json` — visible como reclamado solo
         ENTONCES, nunca antes de que el mtime esté al día.

    Si el `os.utime` del paso 2 falla (SMB/FUSE/FS sin `utime`, o un `owner` distinto), el item
    vuelve a `outbox/` SIN reclamarse (nunca queda a medias en `processing/` con un mtime heredado
    de `outbox/` que arriesgaría doble entrega): se marca `estado()["reclamacion"] = "degradada"`
    con un sentinela y se sigue con el siguiente candidato. Como respaldo adicional para el TTL de
    huérfanos (por si `os.utime` degradara de forma silenciosa en algún FS), la reclamación exitosa
    también escribe un sidecar `<clave>.json.claimed_at` con el instante real (`_reclamar_huerfanos`
    lo lee ANTES que el mtime). Los candidatos con backoff pendiente (`no_antes_de` en el futuro,
    validado y con tope por `_no_antes_de_valido`, gap 26/51) se saltan.

    `reclamar` mantiene un cerrojo de SO durante esta transacción; los renames por sí solos
    no garantizan exclusividad en todos los filesystems. Devuelve `None` si no hay nada pendiente,
    si todos los candidatos listados ya fueron
    reclamados por otro proceso entre el `listdir` y el `replace`, si tienen backoff pendiente, o si
    ninguno pudo refrescar su mtime al reclamarlo. `claiming_ttl_s` (N-1 Critical) es el tope para
    recuperar un `.claiming` huérfano de una reclamación interrumpida a medias (ver
    `_recuperar_claiming_huerfanos`)."""
    barrido_errores = _reclamar_huerfanos(dir_, processing_ttl_s, claiming_ttl_s=claiming_ttl_s)
    if errores is not None:
        errores.extend(barrido_errores)
    outbox_dir = os.path.join(dir_, "outbox")
    proc_dir = os.path.join(dir_, "processing")
    try:
        _guard_path(outbox_dir, directory=True)
        nombres = sorted((f for f in os.listdir(outbox_dir) if f.endswith(".json") and not f.startswith(".tmp-")
                          and not f.endswith((".manifest.json", ".causa.json"))
                          and (clave is None or f == f"{clave}.json")),
                         key=lambda f: (_mtime_ns(os.path.join(outbox_dir, f)), f))   # cronológico (fix2 gap 6), no por hash
    except OSError:
        _anotar(motivo, "sin_pendientes")
        return None
    if not nombres:
        _anotar(motivo, "sin_pendientes")
        return None
    ahora = time.time()
    _mkdir_privado(proc_dir, dir_raiz=dir_)
    con_backoff = []
    for nombre in nombres:
        src = os.path.join(outbox_dir, nombre)
        sidecar = _leer_sidecar(src + INTENTOS_SUFFIX)
        no_antes_de = _no_antes_de_valido(sidecar["no_antes_de"], ahora)
        if no_antes_de > ahora:
            con_backoff.append((no_antes_de, sidecar["intentos"]))
            continue                # backoff pendiente (gap 26/51): no se reclama todavía
        try:
            _guard_path(src)
            st = os.stat(src)
        except OSError:
            continue                # ya reclamado por otro proceso: siguiente candidato
        if st.st_size == 0 and ahora - st.st_mtime <= claiming_ttl_s:
            continue                # reservado con O_EXCL y aún sin contenido (FS sin enlaces duros)
        claiming = os.path.join(proc_dir, nombre + CLAIMING_SUFFIX)
        dst = os.path.join(proc_dir, nombre)
        try:
            _replace(src, claiming)
        except OSError:
            continue                # ya reclamado por otro proceso: siguiente candidato
        try:
            _utime(claiming, None)   # gap 25: TTL de huérfanos medido desde AHORA, no desde la creación
        except OSError:
            # gap 50: sin mtime fiable, el item NO se reclama — vuelve a outbox/ tal cual estaba,
            # en vez de quedar visible en processing/ con un mtime que arriesgaría doble entrega.
            with contextlib.suppress(OSError):
                _replace(claiming, src)
            _marcar_reclamacion_degradada(dir_)
            continue
        try:
            _replace(claiming, dst)
        except OSError:
            # N-1 (d): deshacer el paso en vez de un `continue` a secas — sin esto, el `.claiming`
            # queda varado en `processing/` donde NINGÚN barrido lo veía antes de esta corrección.
            # Si mientras tanto ya hay un envelope con ese nombre en outbox/ (carrera con otro
            # proceso que lo repuso), el `.claiming` sobrante se descarta en vez de pisarlo.
            with contextlib.suppress(OSError):
                if os.path.exists(src):
                    _remove(claiming)
                else:
                    _replace(claiming, src)
            continue
        with contextlib.suppress(OSError):
            _escribir_atomico(dst + CLAIMED_AT_SUFFIX, str(time.time()), dir_raiz=dir_)
        intentos_src = src + INTENTOS_SUFFIX
        if os.path.isfile(intentos_src):
            with contextlib.suppress(OSError):
                _replace(intentos_src, dst + INTENTOS_SUFFIX)
        try:
            with _open(dst, encoding="utf-8") as fh:
                payload = json.load(fh)
        except (OSError, ValueError):
            payload = None          # envelope venenoso: el llamador decide (normalmente dead_letter)
        return {"clave": nombre[:-len(".json")], "path": dst, "payload": payload}
    if con_backoff:
        no_antes_de, intentos = min(con_backoff)
        _anotar(motivo, "backoff", intentos=intentos,
                no_antes_de=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(no_antes_de)))
    else:
        _anotar(motivo, "sin_pendientes")
    return None


def _mover_desde_processing(item, subdir_destino):
    src = item["path"] if isinstance(item, dict) else str(item)
    dir_ = os.path.dirname(os.path.dirname(src))     # .../processing/<clave>.json -> dir_
    dst_dir = os.path.join(dir_, subdir_destino)
    _mkdir_privado(dst_dir, dir_raiz=dir_)
    dst = os.path.join(dst_dir, os.path.basename(src))
    _replace(src, dst)
    with contextlib.suppress(OSError):
        _remove(src + INTENTOS_SUFFIX)
    with contextlib.suppress(OSError):
        _remove(src + CLAIMED_AT_SUFFIX)
    return dst


def completar(item, manifiesto=None):
    """`processing/` -> `done/`; escribe `<ruta>.manifest.json` con `hash` (sha256 del contenido)
    y `completado_en` además de lo que traiga `manifiesto` — `completado_en` es la fecha REAL de
    materialización que usa `purgar_antiguos` (gap 33).

    El manifiesto se escribe ANTES de mover el envelope a `done/` (gap 59 de la revisión intento 3):
    si escribirlo falla (ENOSPC, permisos), la excepción se propaga con el item TODAVÍA en
    `processing/` — el llamador (`journal.py replay`) lo reencola o lo manda a dead-letter con
    normalidad. Antes, el manifiesto se escribía DESPUÉS de mover a `done/`: un fallo ahí dejaba la
    sesión YA materializada pero con `replay` reportando `materializados: 0` y el envelope varado en
    `done/` sin `completado_en` (nunca lo purga `purgar_antiguos`, que exige ese campo) — una pérdida
    de visibilidad silenciosa, no de datos.

    El manifiesto se escribe DIRECTAMENTE en su destino final `done/<clave>.json.manifest.json`
    (N-2: el fix del gap 59 lo escribía en `processing/<clave>.json.manifest.json`, un nombre que
    también casa `endswith('.json')` — un manifiesto huérfano ahí se reencolaba como un envelope más
    y `reclamar` lo devolvía con clave `<clave>.json.manifest`, una dead-letter falsa). Escribirlo
    directo en `done/` ANTES de mover el envelope elimina esa ventana: si el corte ocurre justo
    DESPUÉS del manifiesto y ANTES del `os.replace` a `done/`, el envelope simplemente sigue en
    `processing/` (nunca a medias en ninguna carpeta) y el manifiesto huérfano en `done/` es
    inofensivo — `purgar_antiguos` lo purga por su propio `completado_en` (ver más abajo), y ni
    `reclamar` ni `estado()` lo confunden con un envelope porque no viven en `outbox/`/`processing/`."""
    src = item["path"] if isinstance(item, dict) else str(item)
    dir_ = os.path.dirname(os.path.dirname(src))          # .../processing/<clave>.json -> dir_
    try:
        with _open(src, "rb") as fh:
            contenido = fh.read()
    except OSError:
        contenido = b""
    man = dict(manifiesto or {})
    man.setdefault("hash", hashlib.sha256(contenido).hexdigest())
    man.setdefault("completado_en", _iso_now())
    done_dir = os.path.join(dir_, "done")
    _mkdir_privado(done_dir, dir_raiz=dir_)
    manifest_dst = os.path.join(done_dir, os.path.basename(src) + ".manifest.json")
    _escribir_atomico(manifest_dst, json.dumps(man, ensure_ascii=False, indent=2),
                       dir_raiz=dir_)                     # puede lanzar: item sigue en processing/
    return _mover_desde_processing(item, "done")


def estado(dir_):
    """Contadores de envelopes (excluye `.manifest.json`/`.causa.json`/`.intentos`) por carpeta,
    más `durabilidad` («ok» / «degradada» si algún `fsync` de esta cola falló alguna vez),
    `permisos` («ok» / «degradados» si algún `chmod` de esta cola falló alguna vez, gap 46),
    `reclamacion` («ok» / «degradada» si algún `os.utime` al reclamar falló alguna vez, gap 50),
    `en_backoff` (cuántos items de `outbox/` tienen `no_antes_de` pendiente ahora mismo, gap 51) y
    `recuperados_claiming` (cuántos `.claiming` huérfanos de `processing/` ha recuperado
    `_reclamar_huerfanos` a lo largo de la vida de esta cola, N-1 Critical)."""
    out = {}
    for sub in SUBDIRS:
        p = os.path.join(dir_, sub)
        try:
            out[sub] = len([f for f in os.listdir(p)
                            if f.endswith(".json") and not f.startswith(".tmp-")
                            and not f.endswith((".manifest.json", ".causa.json"))])
        except OSError:
            out[sub] = 0
    out["durabilidad"] = "degradada" if os.path.isfile(os.path.join(dir_, _DEGRADADO_MARKER)) else "ok"
    out["permisos"] = "degradados" if os.path.isfile(os.path.join(dir_, _PERMISOS_MARKER)) else "ok"
    out["reclamacion"] = "degradada" if os.path.isfile(os.path.join(dir_, _RECLAMACION_MARKER)) else "ok"
    out["en_backoff"], _ = en_backoff(dir_)
    out["recuperados_claiming"] = _leer_recuperados_claiming(dir_)
    return out


def _leer_completado_en(manifest_path):
    try:
        with _open(manifest_path, encoding="utf-8") as fh:
            return json.load(fh).get("completado_en")
    except (OSError, ValueError):
        return None


def purgar_antiguos(dir_, sub, dias):
    """Borra ficheros de `<dir_>/<sub>/` (con sus sidecars `.manifest.json`/`.causa.json`) cuyo
    `completado_en` (del manifiesto, gap 33 de la revisión intento 2 — NO el mtime del envelope de
    creación) supera `dias` días; sin ese campo, NO se purga (mejor conservar de más que borrar una
    entrada recién materializada porque su envelope esperó semanas en la outbox). Devuelve cuántos
    se borraron. Pensado para `done/` (gap 22); nunca se llama sobre `dead-letter/` (se conserva a
    propósito) ni sobre `outbox/`/`processing/`.

    N-2: un manifiesto HUÉRFANO (sin su envelope — p.ej. un corte entre `completar()` escribiendo el
    manifiesto en `done/` y moviendo el envelope ahí) también se purga por su propio `completado_en`,
    en vez de crecer para siempre porque el bucle principal solo enumera envelopes existentes."""
    p = os.path.join(dir_, sub)
    try:
        todos = os.listdir(p)
    except OSError:
        return 0
    limite = time.time() - dias * 86400
    borrados = 0
    procesados = set()
    nombres = [f for f in todos if f.endswith(".json") and not f.startswith(".tmp-")
               and not f.endswith((".manifest.json", ".causa.json"))]
    for fn in nombres:
        procesados.add(fn)
        fp = os.path.join(p, fn)
        manifest_path = fp + ".manifest.json"
        epoch = _iso_a_epoch(_leer_completado_en(manifest_path))
        if epoch is None or epoch >= limite:
            continue                # sin `completado_en` legible, o aún dentro de la retención
        for cand in (fp, manifest_path, fp + ".causa.json"):
            with contextlib.suppress(OSError):
                _remove(cand)
        borrados += 1
    huerfanos = [f for f in todos if f.endswith(".manifest.json")
                 and f[:-len(".manifest.json")] not in procesados]
    for fn in huerfanos:
        manifest_path = os.path.join(p, fn)
        epoch = _iso_a_epoch(_leer_completado_en(manifest_path))
        if epoch is None or epoch >= limite:
            continue
        with contextlib.suppress(OSError):
            _remove(manifest_path)
        borrados += 1
    return borrados


def limpiar_tmp_huerfanos(dir_, ttl_s=PROCESSING_TTL_S):
    """Borra temporales huérfanos (un corte a mitad de escritura, o un fichero plantado por fuera)
    cuyo nombre EMPIEZA por `.tmp-` (gap 35: decidir por subcadena `".tmp-"` borraba en silencio
    una clave legítima como `export.tmp-2026` que la contuviera) con más de `ttl_s` en
    `outbox/`/`processing/`. Devuelve cuántos se borraron."""
    borrados = 0
    limite = time.time() - ttl_s
    for sub in ("outbox", "processing"):
        p = os.path.join(dir_, sub)
        try:
            nombres = os.listdir(p)
        except OSError:
            continue
        for fn in nombres:
            if not fn.startswith(".tmp-"):
                continue
            fp = os.path.join(p, fn)
            try:
                if os.stat(fp).st_mtime < limite:
                    _remove(fp)
                    borrados += 1
            except OSError:
                continue
    return borrados


def purgar(dir_, confirmar=True):
    """Borra el árbol completo de `dir_`. Sin `confirmar=True`, no hace nada (`False`)."""
    if not confirmar:
        return False
    shutil.rmtree(dir_, ignore_errors=True)
    return True
