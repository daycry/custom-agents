#!/usr/bin/env python3
"""usage-meter.py — coste real de generación de artefactos y tareas (iniciativa coste-generacion).

Mide los TOKENS REALES consumidos por una ventana de trabajo (generar una spec, una
evaluación, un plan, una tarea T-XX) leyendo el uso local de Claude Code, Codex u OpenCode,
y los convierte a € (rates.json) y horas-IA (ratio tokens→hora, CALIBRATION > default).

Modelo confirmado con el usuario (2026-08-11):
  fechas = contexto · tokens = medida · horas = tokens × ratio calibrado (NUNCA reloj de pared).

Formato de la transcripción (verificado empíricamente, T-01 · 2026-08-11; codificación de la
carpeta corregida en 2026-09-10, ver T-01 de usage-meter-transcripts):
  - Carpeta: ~/.claude/projects/<cwd con todo carácter no alfanumérico → '-'>/*.jsonl
    (una por sesión; sidechains aparte)
  - Registros type=="assistant" llevan message.usage con:
      input_tokens, output_tokens, cache_creation_input_tokens, cache_read_input_tokens
    (más campos extra que se ignoran de forma tolerante).
  - ⚠️ Una misma respuesta del modelo puede aparecer en VARIOS registros (hasta 6 observados)
    con message.id idéntico y usage idéntico → hay que DEDUPLICAR por message.id
    (sin dedupe se sobrecontaría ~2,5×).
  - Los subagentes escriben su propio transcript en <sesión>/subagents/**/*.jsonl (a veces
    varios niveles de profundidad, p. ej. subagents/workflows/<id>/agent-*.jsonl); NO
    aparecen intercalados en el .jsonl principal de la sesión. Se buscan de forma
    RECURSIVA bajo la carpeta del proyecto (T-03 de usage-meter-transcripts, 2026-09-10;
    antes el glob era plano y perdía el 43,6 % de los tokens facturables sin avisar,
    publicándolo como `fuente: medido`). `isSidechain` puede acompañar esos registros
    pero NO es el mecanismo de localización ni hace falta leerlo: basta con recorrer
    todos los .jsonl de la carpeta (incluidas subcarpetas) dentro de la ventana. El
    dedupe por message.id es GLOBAL entre fichero principal y subagentes (un id
    repetido entre ambos cuenta una sola vez; medido en esta máquina: 0 intersecciones,
    pero el código no lo asume).

El formato JSONL es interno de Claude Code (no API pública): ante cualquier problema de
lectura este script DEGRADA a fuente="estimado" y NUNCA bloquea (exit 0 salvo error de uso).
Excepción: un `usage-state.json` ilegible o con raíz no objeto NO se trata como vacío al escribir
(se perderían los marcadores ajenos): `start`/`close` no escriben y salen con exit 3 y JSON
`{"ok": false, "fuente": "estimado", ...}`; quien llama degrada a estimación y sigue.

Uso:
  usage-meter.py start  --artefacto <clave> [--state FICHERO] [--transcript-dir DIR]
  usage-meter.py close  --artefacto <clave> [--state FICHERO] [--transcript-dir DIR]
                        [--rates FICHERO] [--calibration FICHERO] [--ratio N]
  usage-meter.py status [--state FICHERO]
  usage-meter.py fmt <horas>          # 0,53 → "32m" · 1,53 → "1h 32m" · 18 → "18h"

La clave --artefacto es una ruta o identificador estable (p. ej. docs/roadmap/<slug>/spec.md
o <slug>/T-03). `close` emite JSON por stdout; quien llama lo vuelca al bloque
`generacion:` del frontmatter (re-cerrar ACTUALIZA, no acumula).

Contrato de procedencia y cobertura de `close` (D-086; claves PLANAS y aditivas, siempre presentes):
  tokens_procedencia    transcript | sin_medida   (de dónde salen los tokens; sin_medida ≠ 0 tokens)
  tokens_cobertura      completa | parcial | sin_medida  (parcial: fichero ilegible, usage no numérico o
                        atribución ambigua: varias sesiones sin identidad, identidad no localizada,
                        subagentes simultáneos de una sesión contada entera, relevo entre sesiones o,
                        en Codex, otros hilos sin thread_spawn que distinga a los subagentes)
  tokens_atribucion     agente | sesion | proyecto, o null sin medida (T-11: de quién son los tokens;
                        identidad = CLAUDE_CODE_SESSION_ID / CODEX_THREAD_ID guardada en el `start` y, en
                        Claude, el transcript que lanzó `start --artefacto <clave>`)
  transcripts_leidos · transcripts_subagente · transcripts_con_error   enteros, o null sin medida
  coste_procedencia     estimado_tarifa | sin_coste  (`eur` es tokens × precioTokens: NUNCA una factura)
  coste_cobertura       completa | incompleta | sin_coste  (incompleta: alguna clase de token sin precio)
  coste_sin_precio      clases de token con tokens > 0 valoradas a 0 € (lista)
  tarifa_verificada_el  `precioTokens.verificadoEl` usado, o null
"""

import argparse
import json
import hashlib
import importlib.util
import os
import re
import stat
import sys
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Consola Windows (cp1252) o tuberías: reconfigurar ANTES de leer o imprimir nada (GOT-005).
for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001 — sin reconfigure, ya leído o None (capsys, pythonw)

DEFAULT_STATE = ".claude/usage-state.json"
# Ratio tokens→hora por defecto (NO calibrado; ver agent-kits/shared/estimation-defaults.md).
# Se calibra con /retro → docs/roadmap/CALIBRATION.md (mediana). Convención de facturables:
# input + creación de caché + output (la LECTURA de caché se informa pero no computa para
# horas: depende de la longitud de sesión, no del trabajo del artefacto).
DEFAULT_RATIO = 300_000
RATES_MAX_AGE_DAYS = 90
_STATE_WINDOWS = os.name == "nt"


# ---------------------------------------------------------------- utilidades

def _now_iso(*, native=False):
    precision = "milliseconds" if native else "seconds"
    return datetime.now(timezone.utc).isoformat(timespec=precision).replace("+00:00", "Z")


# tolerancia del filtro por timestamp (T-04): relojes de fichero vs. reloj del `start`
# pueden desfasar unos segundos; 60s evita descartar por error el primer registro real.
TIMESTAMP_TOLERANCIA_SEG = 60


def _parse_iso(texto):
    """Parsea un timestamp ISO-8601 (con o sin 'Z') a datetime AWARE en UTC; None si no es
    parseable — el filtro de ventana NUNCA descarta un registro por un timestamp raro.

    Un ISO sin zona (ni `Z` ni offset) se ASUME UTC (revisión R1, B-1): los transcripts de
    Claude Code siempre llevan `Z`; un marcador de `usage-state.json` editado a mano puede no
    llevarlo. Antes se devolvía *naive*, y comparar/restar ese valor contra un datetime aware
    (p. ej. `fin = _now_iso()`) lanzaba `TypeError` sin capturar en `cmd_close` (moría el
    proceso) o se perdía toda la ventana en `_sum_usage_window` (capturado por el `except
    Exception` de `cmd_close`, pero silenciosamente)."""
    if not texto or not isinstance(texto, str):
        return None
    try:
        dt = datetime.fromisoformat(texto.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def fmt_horas(horas):
    """Horas decimales → estilo Jira compacto 'XhYm' (formato fijado por el usuario).

    0,53 → '32m' · 1,25 → '1h 15m' · 18,0 → '18h' · 0 → '0m'. Redondeo al minuto.
    Acepta coma o punto decimal si llega como texto.
    """
    if isinstance(horas, str):
        horas = float(horas.replace(",", "."))
    if horas < 0:
        raise ValueError("horas negativas")
    total_min = round(horas * 60)
    h, m = divmod(total_min, 60)
    if h and m:
        return f"{h}h {m}m"
    if h:
        return f"{h}h"
    return f"{m}m"


def _encode_cwd(cwd):
    """Codifica un `cwd` como lo hace Claude Code al nombrar su carpeta de transcripciones.

    Claude Code convierte TODO carácter no alfanumérico en `-` (verificado contra las
    carpetas reales de `~/.claude/projects/` en esta máquina, T-01 de
    usage-meter-transcripts, 2026-09-10). Esto incluye espacios, `.`, `:`, `/`, `\\` y también
    `_` (ninguna de las carpetas reales de esta máquina lo tenía, pero la regla
    `[^A-Za-z0-9]` lo cubre igual: no es un caso especial).

    Supuesto NO verificado: los caracteres no-ASCII (`ñ`, `é`, CJK, …) también encajan en
    `[^A-Za-z0-9]` y se mapearían a `-` (p. ej. `C:\\Users\\Muñoz\\repo` →
    `C--Users-Mu-oz-repo`); ninguna de las 14 carpetas reales de esta máquina tiene un
    carácter así, así que no está confirmado que Claude Code haga lo mismo. Si Claude Code
    tratara el no-ASCII de otra forma, la clave no coincidiría y `close` degradaría en
    silencio a `fuente: estimado` — el mismo síntoma que motivó T-01, con otra clase de
    carácter.
    """
    return re.sub(r"[^A-Za-z0-9]", "-", cwd)


def _user_home():
    try:
        return Path.home()
    except (RuntimeError, OSError, KeyError):
        return None


def _project_transcript_dir():
    """Carpeta de transcripciones del proyecto actual (~/.claude/projects/<cwd codificado>)."""
    encoded = _encode_cwd(os.getcwd())
    home = _user_home()
    bases = [Path("/root/.claude/projects")]
    if home is not None:
        bases.insert(0, home / ".claude" / "projects")
    for base in bases:
        cand = base / encoded
        try:
            if cand.is_dir():
                return cand
        except OSError:
            # El respaldo `/root` no es legible para un usuario normal (CI, contenedores):
            # localizar la carpeta es best-effort y NUNCA debe tumbar la medicion.
            continue
    return None


def _load_json(path):
    try:
        with open(path, encoding="utf-8-sig") as f:   # -sig: BOM de Windows
            return json.load(f)
    except Exception:
        return None


class StateIlegible(Exception):
    """`usage-state.json` existe pero no es un objeto JSON legible (revisión intento 1, gap 3)."""


def _load_state(path, avisos=None, estricto=False):
    """Estado de marcadores, SIEMPRE un dict de dicts. Ausente → vacío. Ilegible o raíz no
    objeto: con `estricto` (quien va a ESCRIBIR) lanza StateIlegible para no sobrescribir los
    marcadores ajenos; sin él (lectura) degrada a vacío con aviso. Un marcador corrupto dentro
    de un objeto legible se descarta con aviso, como siempre."""
    raw = _load_json(path)
    if raw is None:
        if Path(path).is_file():
            if estricto:
                raise StateIlegible(f"state ilegible ({path}); no se escribe nada")
            if avisos is not None:
                avisos.append(f"state ilegible ({path}); se trata como vacío")
        return {}
    if not isinstance(raw, dict):
        if estricto:
            raise StateIlegible(f"state ilegible ({path}): la raíz es {type(raw).__name__}, no un objeto; "
                                "no se escribe nada")
        if avisos is not None:
            avisos.append(f"state con forma inesperada ({type(raw).__name__}); se trata como vacío")
        return {}
    limpio = {}
    for k, v in raw.items():
        if isinstance(v, dict):
            limpio[k] = v
        elif avisos is not None:
            avisos.append(f"marcador corrupto descartado: {k}")
    return limpio


def _replace_state_file(source, target):
    """Bound replacement attempts for Windows access/sharing errors only."""
    for attempt in range(4):
        try:
            os.replace(source, target)
            return
        except OSError as error:
            if (not _STATE_WINDOWS or getattr(error, "winerror", None) not in (5, 32, 33)
                    or attempt == 3):
                raise
            time.sleep(.02 * (2 ** attempt))


def _save_state(path, state, avisos=None):
    """Publish the snapshot using a unique owned temporary under the caller's lock.

    Failure preserves the previous state and remains visible without blocking.
    """
    temporary_owned = False
    tmp = None
    try:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_name(f"{p.name}.{os.getpid()}.{uuid.uuid4().hex}.tmp")
        with open(tmp, "x", encoding="utf-8") as f:
            temporary_owned = True
            json.dump(state, f, ensure_ascii=False, indent=2)
        _replace_state_file(tmp, p)
        temporary_owned = False
        return True
    except OSError as e:
        if avisos is not None:
            avisos.append(f"no se pudo guardar el state: {e}")
        return False
    finally:
        if temporary_owned:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                if avisos is not None:
                    avisos.append("no se pudo retirar el temporal propio del state")


def _load_sibling(name):
    spec = importlib.util.spec_from_file_location("usage_" + name, Path(__file__).with_name(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@contextmanager
def _locked_state(path, avisos):
    def need(condition, status):
        if not condition:
            raise OSError(status)

    deadline = time.monotonic() + 3
    reader, state_io = _load_sibling("local-read"), _load_sibling("local-state")
    io = state_io.StateIO(reader, need, lambda limit: need(time.monotonic() < limit, "state_timeout"), maximum=0)
    target = Path(path).absolute()
    lock = target.with_name(target.name + ".lock.d")
    lock.mkdir(parents=True, exist_ok=True)
    with io.locked(lock, deadline, True, wait=2):
        try:
            with (lock / ".gitignore").open("x", encoding="utf-8") as handle:
                handle.write("*\n")
        except FileExistsError:
            pass
        yield _load_state(path, avisos, estricto=True)


def _rel_key(f, tdir):
    """Clave estable de un transcript dentro de la carpeta del proyecto: ruta relativa
    en POSIX (no solo el nombre — los subagentes viven en subcarpetas y podrían, en
    teoría, repetir nombre de fichero entre sesiones distintas)."""
    return f.relative_to(tdir).as_posix()


def _snapshot_offsets(tdir):
    """Tamaño en bytes de cada .jsonl de la carpeta del proyecto, RECURSIVO (posición del
    marcador). Incluye <sesión>/subagents/**/*.jsonl (T-03 de usage-meter-transcripts,
    2026-09-10): antes solo miraba el nivel superior."""
    offsets = {}
    if tdir and Path(tdir).is_dir():
        tdir = Path(tdir)
        for f in tdir.rglob("*.jsonl"):
            try:
                offsets[_rel_key(f, tdir)] = f.stat().st_size
            except OSError:
                pass
    return offsets


# ------------------------------------------------------------------ medición

def _ventana_descarta(ts_dt, inicio_dt):
    """True si `ts_dt` cae antes de la ventana (`inicio_dt - TIMESTAMP_TOLERANCIA_SEG`);
    NUNCA descarta por una comparación imposible (defensivo: `_parse_iso` ya normaliza a
    aware UTC, así que esto no debería ocurrir en la práctica — B-1, revisión R1). Devuelve
    `(descarta, no_comparable)`. Extraída aparte para no anidar el `try` dentro del bucle
    de `_sum_usage_window` (regresión de anidamiento detectada por `code-health --baseline`,
    mismo patrón que la de T-04)."""
    try:
        return ts_dt < inicio_dt - timedelta(seconds=TIMESTAMP_TOLERANCIA_SEG), False
    except TypeError:
        return False, True


PODA_INTENTOS = 3   # intentos de poda de un marcador con transcripts ilegibles (revisión intento 3)
_COLAS_BYTES = (4 * 1024, 64 * 1024)   # una línea mayor no se lee: se conserva su offset


def _ts_de_cola(cola, desde):
    """(timestamp | None, decidido) del último registro de `cola`. Solo decide con la línea ENTERA
    (hay un salto de línea antes o la cola empieza en el byte 0): por su `timestamp` de la RAÍZ, o None
    si no lo tiene o no es JSON (un `timestamp` anidado, como el de `file-history-snapshot`, no es la
    fecha del registro; revisión intento 1 y 2, B1). Con un trozo de línea no decide: quien llama
    prueba una cola mayor y, si ni así cabe, conserva el offset."""
    lineas = cola.rstrip(b"\n").split(b"\n")
    if len(lineas) == 1 and desde > 0:
        return None, False
    try:
        rec = json.loads(lineas[-1])
    except ValueError:
        return None, True
    ts = rec.get("timestamp") if isinstance(rec, dict) else None
    return (_parse_iso(ts) if isinstance(ts, str) and ts else None), True


def _ts_previo(path, offset, fh=None):
    """Timestamp del ÚLTIMO registro antes de `offset` (los transcripts se escriben en orden: es el
    más reciente de lo que había en el `start`). Lee una cola de 4 KiB y, si no basta, de 64 KiB (en la copia del repo, una cola de
    1 MiB no cambiaba ningún offset y costaba 15 s de migración).
    None si no se puede saber (quien llama conserva entonces el offset). Un error de E/S se PROPAGA
    (OSError): quien poda no debe dar por podado un marcador que no pudo leer (D2)."""
    for tam in _COLAS_BYTES:
        desde = max(0, int(offset) - tam)
        if fh is None:
            with open(path, "rb") as propio:
                propio.seek(desde)
                cola = propio.read(int(offset) - desde)
        else:
            fh.seek(desde)
            cola = fh.read(int(offset) - desde)
        ts, decidido = _ts_de_cola(cola, desde)
        if decidido:
            return ts
    return None


def _candidatos_de_poda(marcador, tdir, mtimes=None):
    """(corte_dt, {clave: offset} que se conservan sin mirar, [(clave, ruta, offset)] que necesitan la
    fecha de su último registro previo) o None si el marcador no se puede podar. `mtimes` (dict) evita
    repetir el `stat` de un transcript que comparten muchos marcadores (la migración)."""
    offsets = marcador.get("offsets")
    if marcador.get("offsets_podados") or not isinstance(offsets, dict):
        return None
    inicio_dt = _parse_iso(marcador.get("inicio")) if marcador.get("inicio") else None
    if inicio_dt is None or not tdir or not Path(tdir).is_dir():
        return None
    corte_dt = inicio_dt - timedelta(seconds=TIMESTAMP_TOLERANCIA_SEG)
    corte = corte_dt.timestamp()
    pendientes = []
    for clave, offset in offsets.items():
        ruta = Path(tdir) / clave
        mtime = mtimes.get(ruta) if mtimes is not None else None
        if mtime is None:
            try:
                mtime = ruta.stat().st_mtime
            except (OSError, ValueError):
                mtime = False
            if mtimes is not None:
                mtimes[ruta] = mtime
        if mtime is False:
            continue   # ya no existe: si reaparece se lee como fichero nuevo, con el filtro por timestamp
        if mtime < corte or not isinstance(offset, (int, float)) or offset <= 0:
            continue   # nada escrito desde antes del corte, o nada antes del offset
        pendientes.append((clave, ruta, offset))
    return corte_dt, pendientes


def _podar_offsets(marcador, tdir, ts_previo=None, plan=None):
    """H-40 (T-13): un marcador CERRADO conserva solo los offsets que cambian la medida. Antes
    guardaba el tamaño de todos los `.jsonl` del proyecto en cada marcador y `usage-state.json`
    crecía sin límite (3,9 MB con ~225 marcadores), y cada arranque lo cargaba entero.

    Sin offset, un transcript se lee desde 0 y el filtro por `timestamp` de T-04 descarta lo anterior
    a `inicio - tolerancia`. El offset solo afina si en el `start` el fichero ya tenía registros
    dentro de esa tolerancia: se conserva entonces, o si no se puede saber. Además, un transcript sin
    offset que no se ha escrito desde antes del corte se salta sin leerlo (`podados` en
    `_sum_usage_window`). Así re-cerrar mide exactamente lo mismo. Sin carpeta de transcripciones, sin
    `inicio` legible o con un error de E/S al leer una cola no se poda nada (se reintentará).
    Idempotente: `offsets_podados` marca el marcador podado."""
    plan = plan or _candidatos_de_poda(marcador, tdir)
    if plan is None:
        return False
    corte_dt, pendientes = plan
    leer = ts_previo or _ts_previo
    conservar, fallidos = {}, []
    for clave, ruta, offset in pendientes:
        try:
            previo = leer(ruta, offset)
        except (OSError, ValueError, OverflowError):
            try:
                fallidos.append([clave, ruta.stat().st_mtime, offset])
            except OSError:
                pass   # intento 3 (5): ya no existe; se descarta su offset, como en el camino normal
            continue
        if previo is None or previo >= corte_dt:
            conservar[clave] = offset
    if fallidos:
        # revisión intento 2 (D): no se poda ni se marca, y solo se reintenta cuando cambie el mtime de
        # alguno de esos transcripts. Intento 3 (5): como mucho PODA_INTENTOS veces; después se poda
        # conservando el offset de los ilegibles (un error pasajero en un transcript viejo no deja el
        # marcador sin podar para siempre).
        intentos = marcador.get("poda_intentos", 0)
        intentos = (intentos if isinstance(intentos, int) and not isinstance(intentos, bool) else 0) + 1
        if intentos < PODA_INTENTOS:
            marcador["poda_fallida"] = [f[:2] for f in fallidos]
            marcador["poda_intentos"] = intentos
            return False
        for clave, _mtime, offset in fallidos:
            conservar[clave] = offset
    marcador.pop("poda_fallida", None)
    marcador.pop("poda_intentos", None)
    marcador["offsets"] = conservar
    marcador["offsets_podados"] = True
    return True


def _fallida_sin_cambios(marcador):
    """¿El último intento de poda falló y sus transcripts ilegibles siguen igual (mismo mtime)?"""
    fallidos = marcador.get("poda_fallida")
    tdir = marcador.get("transcriptDir")
    if not isinstance(fallidos, list) or not fallidos or not tdir:
        return False
    for item in fallidos:
        if not (isinstance(item, list) and len(item) == 2 and isinstance(item[0], str)):
            return False
        try:
            actual = (Path(tdir) / item[0]).stat().st_mtime
        except (OSError, ValueError):
            actual = None
        if actual != item[1]:
            return False
    return True


def _migrar_cerrados(state):
    """Poda los marcadores que cerró una versión anterior (H-40), con la misma regla y sin cambiar
    su medida. Agrupa las colas por transcript: cada fichero se abre UNA vez, se leen todas sus colas
    y se cierra antes de abrir el siguiente (D2: antes quedaban todos abiertos a la vez)."""
    marcadores = [m for m in state.values()
                  if isinstance(m, dict) and "ultimoCierre" in m and not m.get("offsets_podados")
                  and not _fallida_sin_cambios(m)]
    por_fichero, planes, mtimes = {}, [], {}
    for m in marcadores:
        plan = _candidatos_de_poda(m, m.get("transcriptDir"), mtimes)
        planes.append((m, plan))
        for _clave, ruta, offset in (plan[1] if plan else ()):
            por_fichero.setdefault(ruta, set()).add(offset)
    leidos = {}
    for ruta, offsets in por_fichero.items():
        try:
            with open(ruta, "rb") as fh:
                for offset in offsets:
                    try:
                        leidos[(ruta, offset)] = _ts_previo(ruta, offset, fh)
                    except (OSError, ValueError, OverflowError) as e:
                        leidos[(ruta, offset)] = e
        except OSError as e:
            for offset in offsets:
                leidos[(ruta, offset)] = e

    def ts_previo(ruta, offset):
        valor = leidos.get((ruta, offset))
        if isinstance(valor, Exception):
            raise OSError("cola ilegible") from valor
        return valor
    for m, plan in planes:
        if plan is not None:
            _podar_offsets(m, m.get("transcriptDir"), ts_previo, plan)


# ------------------------------------------------ atribución por sesión (T-11)
# Dos tareas simultáneas en el mismo checkout comparten la carpeta (o el almacén) de uso: sin una
# identidad, cada ventana se imputaría los eventos de la otra. La identidad la da el runtime
# (`CLAUDE_CODE_SESSION_ID`, `CODEX_THREAD_ID`; se guarda en el marcador al `start`) y, en Claude, el
# transcript que contiene la llamada `usage-meter … start --artefacto <clave>` (el agente dueño). Sin
# identidad se atribuye por proyecto y, si hay más de una sesión, la cobertura se declara parcial.

_SESION_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}")
_SESION_ENV = {"claude": "CLAUDE_CODE_SESSION_ID", "codex": "CODEX_THREAD_ID"}
_COLA_DUENO_BYTES = 256 * 1024   # la llamada a `start` precede al tamaño anotado en el marcador


def _sesion_valida(valor):
    return valor if isinstance(valor, str) and _SESION_RE.fullmatch(valor) else None


def _sesion_entorno(runtime):
    """Identidad de la sesión que ejecuta esta orden (variable del runtime); None si no es válida."""
    return _sesion_valida(os.environ.get(_SESION_ENV.get(runtime, ""), ""))


def _sesion_marcador(marcador):
    """Identidad vista en el `start`. Un marcador anterior a T-11 no la tiene y NUNCA adopta la de quien
    cierra: sin ella la ventana se atribuye por su dueño o por proyecto."""
    return _sesion_valida((marcador or {}).get("sesion"))


def _desciende(nodo, ancestro, padres):
    vistos = set()
    while nodo is not None and nodo not in vistos:
        if nodo == ancestro:
            return True
        vistos.add(nodo)
        nodo = padres.get(nodo)
    return False


def _raiz(nodo, padres):
    vistos = set()
    while padres.get(nodo) is not None and nodo not in vistos:
        vistos.add(nodo)
        nodo = padres[nodo]
    return nodo


def _ambigua(cobertura, avisos, motivo):
    cobertura["atribucion_ambigua"] = True
    avisos.append(motivo + "; cobertura parcial")


# La sesión que cierra no es la que abrió la ventana: cuenta la que la abrió, pero lo hecho en la otra
# no entra y la medida no puede declararse completa.
_RELEVO = ("relevo entre sesiones (cierra una sesión distinta de la que abrió la ventana; solo cuenta "
           "la que la abrió)")


def _relevo(propia, entorno):
    return bool(propia and entorno and propia != entorno)


def _atribuir_sesiones(runtime, contribuyen, padres, identidad, cobertura, avisos, linaje=True):
    """Sesiones que cuentan: con identidad localizada, ella y sus subagentes (`padres`: sesión → padre),
    avisando de las que excluye; sin ella, todas, y más de un árbol de sesiones en la ventana declara la
    atribución ambigua. `linaje=False`: ninguna sesión declara a su padre, así que un subagente de la
    identidad no se distingue de una sesión ajena y excluirlo no deja la medida completa."""
    if identidad is not None:
        if identidad in padres:
            cobertura["atribucion"] = "sesion"
            incluidas = {s for s in contribuyen if _desciende(s, identidad, padres)}
            if ajenas := len(contribuyen - incluidas):
                avisos.append(f"{runtime}: {ajenas} sesión(es) con uso en la ventana excluida(s) por "
                              "identidad de sesión")
                if not linaje:
                    _ambigua(cobertura, avisos, f"{runtime}: ningún rollout declara thread_spawn; un "
                                                "subagente del hilo no se distingue de otra sesión")
            return incluidas
        _ambigua(cobertura, avisos, f"{runtime}: identidad de sesión no localizada; atribución por proyecto")
    cobertura["atribucion"] = "proyecto"
    raices = {_raiz(s, padres) for s in contribuyen}
    if len(raices) > 1:
        _ambigua(cobertura, avisos, f"{runtime}: {len(raices)} sesiones simultáneas sin identidad de sesión; "
                                    "atribución por proyecto")
    return set(contribuyen)


def _patron_start(artefacto):
    """(prefiltro, regex) de la orden `usage-meter … start … --artefacto <clave>` en un tool_use."""
    if not artefacto:
        return None
    clave = re.escape(artefacto)
    # `start` y `--artefacto <clave>` en la MISMA orden: `_ordenes` parte el comando en órdenes (fuera de
    # comillas, por `;`, `&&`, `||`, `|`, `&` y saltos de línea sin continuación), así que el `start` de otra
    # clave seguido de otra orden con `--artefacto <clave>` no es este arranque.
    regex = re.compile(r"usage-meter(?:[.]py)?[\"']?\s+start\b.*?--artefacto(?:=|\s+)[\"']?"
                       + clave + r"(?=[\"'\s;&|)]|$)", re.S)
    return json.dumps(artefacto, ensure_ascii=False)[1:-1], regex


def _ordenes(comando):
    """Órdenes de un comando de shell, fuera de comillas. Separan `;`, `&&`, `||`, `|`, un `&` que no es parte
    de una redirección (`2>&1`, `&>`) y un salto de línea; la continuación de bash (`\\` + salto) y la de
    PowerShell (backtick + salto) unen la línea siguiente a la misma orden."""
    ordenes, actual, comilla, i, n = [], [], None, 0, len(comando)
    while i < n:
        c = comando[i]
        if comilla:
            actual.append(c)
            if c == comilla:
                comilla = None
            i += 1
            continue
        if c in "\"'":
            comilla = c
            actual.append(c)
            i += 1
            continue
        if c in "\\`" and comando[i + 1:i + 2] in ("\n", "\r"):
            i += 3 if comando[i + 1:i + 3] == "\r\n" else 2      # continuación: misma orden
            actual.append(" ")
            continue
        redireccion = c == "&" and ((i > 0 and comando[i - 1] in "<>") or comando[i + 1:i + 2] == ">")
        if c in ";|\r\n" or (c == "&" and not redireccion):
            ordenes.append("".join(actual))
            actual = []
            i += 2 if comando[i:i + 2] in ("&&", "||") else 1
            continue
        actual.append(c)
        i += 1
    ordenes.append("".join(actual))
    return [o for o in ordenes if o.strip()]


def _es_start(rec, patron):
    """¿El registro es una llamada de herramienta de shell que abrió ESTA ventana? Un `prompt` (Agent) que
    cite la orden no cuenta: solo `input.command` de un tool_use del asistente."""
    contenido = (rec.get("message") or {}).get("content") if isinstance(rec.get("message"), dict) else None
    if rec.get("type") != "assistant" or not isinstance(contenido, list):
        return False
    for item in contenido:
        entrada = item.get("input") if isinstance(item, dict) and item.get("type") == "tool_use" else None
        orden = entrada.get("command") if isinstance(entrada, dict) else None
        if isinstance(orden, str) and any(patron[1].search(una) for una in _ordenes(orden)):
            return True
    return False


def _starts_en_cola(path, offset, patron):
    """Timestamps de las llamadas a `start` en los últimos bytes previos a `offset` (no forman parte de
    la ventana: solo identifican al transcript dueño)."""
    desde = max(0, int(offset) - _COLA_DUENO_BYTES)
    with open(path, "rb") as fh:
        fh.seek(desde)
        cola = fh.read(int(offset) - desde)
    encontrados = []
    for linea in cola.decode("utf-8", errors="replace").splitlines():
        if "usage-meter" not in linea or patron[0] not in linea:
            continue
        try:
            rec = json.loads(linea)
        except ValueError:
            continue
        if isinstance(rec, dict) and _es_start(rec, patron):
            encontrados.append(_parse_iso(rec.get("timestamp")))
    return encontrados


def _raiz_claude(clave):
    """Sesión de un transcript: `<sesión>.jsonl` o `<sesión>/subagents/**`."""
    partes = clave.split("/")
    return partes[0] if len(partes) > 1 else clave[:-len(".jsonl")]


def _solapados(intervalos):
    """Cuántos intervalos [ini, fin] se solapan con algún otro."""
    orden = sorted(intervalos)
    solapan = set()
    for i, (ini, fin) in enumerate(orden):
        for j in range(i + 1, len(orden)):
            if orden[j][0] > fin:
                break
            solapan.update((i, j))
    return len(solapan)


def _sesion_entera(raiz, contribuyen, intervalos, cobertura, avisos):
    """Carpeta entera de una sesión. Dos subagentes suyos que se solapan pueden ser tareas distintas
    (un orquestador que despacha en paralelo) y nada en su transcript los ata a la clave: parcial."""
    cobertura["atribucion"] = "sesion"
    hijos = [intervalos[c] for c in contribuyen if "/" in c and _raiz_claude(c) == raiz and c in intervalos]
    if n := _solapados(hijos):
        _ambigua(cobertura, avisos, f"claude: {n} subagentes simultáneos sin identidad de agente "
                                    "(lanza `start` desde el agente que mide)")
    return lambda clave: _raiz_claude(clave) == raiz


def _atribuir_claude(tdir, candidatos, contribuyen, intervalos, inicio_dt, sesion, cobertura, avisos,
                     entorno=None):
    """Transcripts que cuentan en Claude Code. El dueño es el que lanzó `start` (el más cercano antes del
    inicio): un subagente cuenta solo su transcript; la sesión principal, su carpeta entera (parcial si
    tiene subagentes simultáneos). Sin dueño, la sesión declarada y, sin ella, el proyecto, con cobertura
    parcial si se mezclan trabajos. `entorno` es la sesión que cierra: si no es la que abrió, relevo."""
    localizada = sesion is not None and ((tdir / f"{sesion}.jsonl").is_file() or (tdir / sesion).is_dir())
    if sesion is not None and not localizada:
        _ambigua(cobertura, avisos, "claude: identidad de sesión no localizada; atribución por proyecto")
    limite = inicio_dt + timedelta(seconds=TIMESTAMP_TOLERANCIA_SEG) if inicio_dt else None
    validos = [(ts, clave) for ts, clave in candidatos
               if limite is not None and ts is not None and ts <= limite
               and (not localizada or _raiz_claude(clave) == sesion)]
    if validos:
        dueno = max(validos)[1]
        if _relevo(sesion or _raiz_claude(dueno), entorno):
            _ambigua(cobertura, avisos, "claude: " + _RELEVO)
        if "/" in dueno:
            cobertura["atribucion"] = "agente"
            return lambda clave: clave == dueno
        return _sesion_entera(_raiz_claude(dueno), contribuyen, intervalos, cobertura, avisos)
    if localizada:
        if _relevo(sesion, entorno):
            _ambigua(cobertura, avisos, "claude: " + _RELEVO)
        return _sesion_entera(sesion, contribuyen, intervalos, cobertura, avisos)
    cobertura["atribucion"] = "proyecto"
    raices = {_raiz_claude(c) for c in contribuyen}
    if len(raices) > 1:
        _ambigua(cobertura, avisos, f"claude: {len(raices)} sesiones simultáneas sin identidad de sesión; "
                                    "atribución por proyecto")
    return lambda clave: True


def _sum_usage_window(tdir, offsets, inicio=None, cobertura=None, podados=False, artefacto=None, sesion=None,
                     entorno=None):
    """Suma el usage de los registros NUEVOS (más allá del offset por fichero), con
    dedupe GLOBAL por message.id (registros repetidos de una misma respuesta, incluso
    entre el fichero principal y un subagente) y búsqueda RECURSIVA bajo la carpeta del
    proyecto: incluye <sesión>/subagents/**/*.jsonl (T-03 de usage-meter-transcripts,
    2026-09-10), también los creados tras el marcador (offset 0 para ficheros no vistos
    en el `start`, sean de la sesión principal o de un subagente lanzado en la ventana).

    `inicio` (str ISO-8601, opcional, T-04): si se da, descarta registros con
    `timestamp < inicio - TIMESTAMP_TOLERANCIA_SEG` — un marcador con offset 0 (fichero
    no visto en el `start`) ya NO cuenta enteros los transcripts previos a la ventana.
    Registros sin timestamp parseable NUNCA se descartan por este filtro (degradación
    honesta: se cuentan, como antes de T-04).

    Devuelve (tokens_dict, avisos:list). Lanza excepción solo ante fallo total de lectura.
    `cobertura` (dict opcional, D-086): se rellena con `leidos` (ficheros con bytes nuevos en la
    ventana), `subagente` (de esos, bajo `subagents/`), `errores` (ficheros que no se pudieron leer)
    y `campos_malos` (campos de usage no numéricos contados como 0).

    `podados` (H-40): los offsets son los de un marcador cerrado y podado (`_podar_offsets`); un
    fichero sin offset cuyo mtime es anterior a `inicio - tolerancia` no tiene nada de la ventana.

    `artefacto`/`sesion`/`entorno` (T-11): atribución por sesión (`_atribuir_claude`; `entorno` es la
    sesión que cierra, para detectar un relevo); `leidos` y `subagente`
    cuentan solo los transcripts atribuidos y `cobertura["atribucion"]` dice el ámbito.
    """
    seen = {}
    avisos = []
    tdir = Path(tdir)
    campos_malos = 0
    inicio_dt = _parse_iso(inicio) if inicio else None
    descartados_por_ventana = 0
    timestamps_no_comparables = 0
    errores = 0
    leidas, candidatos, intervalos = [], [], {}
    patron = _patron_start(artefacto)
    corte = None
    if podados and inicio_dt is not None:
        corte = (inicio_dt - timedelta(seconds=TIMESTAMP_TOLERANCIA_SEG)).timestamp()
    for f in sorted(tdir.rglob("*.jsonl"), key=lambda p: _rel_key(p, tdir)):
        clave = _rel_key(f, tdir)
        if corte is not None and clave not in offsets:
            try:
                if f.stat().st_mtime < corte:
                    continue   # sin escribir desde antes de la ventana (H-40)
            except OSError:
                pass
        start = offsets.get(clave, 0)
        if not isinstance(start, (int, float)) or start < 0:
            avisos.append(f"offset corrupto para {clave}; se relee completo")
            start = 0
        try:
            size = f.stat().st_size
            if size < start:
                # fichero truncado/rotado desde el marcador: releer completo con aviso
                avisos.append(f"{clave} truncado/rotado tras el marcador; se relee completo")
                start = 0
            if size <= start:
                continue
            if patron and start:
                candidatos += [(ts, clave) for ts in _starts_en_cola(f, start, patron)]
            with open(f, encoding="utf-8", errors="replace") as fh:
                leidas.append(clave)
                if start:
                    # el marcador normalmente cae en frontera de línea (snapshot = tamaño
                    # del fichero tras una escritura completa); solo hay que descartar
                    # fragmento si el byte anterior NO es un salto de línea
                    fh.seek(int(start) - 1)
                    if fh.read(1) != "\n":
                        fh.readline()
                for i, line in enumerate(fh):
                    try:
                        rec = json.loads(line)
                    except Exception:
                        continue  # línea corrupta/incompleta: tolerante
                    if not isinstance(rec, dict) or rec.get("type") != "assistant":
                        continue
                    if patron and patron[0] in line and _es_start(rec, patron):
                        candidatos.append((_parse_iso(rec.get("timestamp")), clave))
                    ts_dt = _parse_iso(rec.get("timestamp")) if inicio_dt is not None else None
                    descarta, no_comparable = _ventana_descarta(ts_dt, inicio_dt) \
                        if ts_dt is not None else (False, False)
                    if no_comparable:
                        timestamps_no_comparables += 1
                    if descarta:
                        descartados_por_ventana += 1
                        continue
                    msg = rec.get("message") or {}
                    usage = msg.get("usage") if isinstance(msg, dict) else None
                    if not isinstance(usage, dict):
                        continue
                    # dedupe por id de respuesta (una respuesta = hasta 6 registros idénticos);
                    # sin ningún id, clave única por posición para no colapsar respuestas distintas
                    mid = (msg.get("id") or rec.get("requestId") or rec.get("uuid")
                           or f"{clave}#{i}")
                    seen[mid] = (usage, clave)  # la última repetición gana (son idénticas)
                    if ts_dt is not None:
                        ini, fin = intervalos.get(clave, (ts_dt, ts_dt))
                        intervalos[clave] = (min(ini, ts_dt), max(fin, ts_dt))
        except OSError as e:
            errores += 1
            avisos.append(f"no se pudo leer {clave}: {e}")

    def _int(u, campo):
        nonlocal campos_malos
        v = u.get(campo) or 0
        try:
            return int(v)
        except (TypeError, ValueError):
            campos_malos += 1
            return 0
    atribucion = cobertura if cobertura is not None else {}
    contribuyen = {clave for _u, clave in seen.values()}
    incluida = _atribuir_claude(tdir, candidatos, contribuyen, intervalos, inicio_dt, sesion, atribucion, avisos,
                                entorno)
    contadas = [u for u, clave in seen.values() if incluida(clave)]
    tokens = {"entrada": 0, "salida": 0, "cache_creacion": 0, "cache_lectura": 0}
    for u in contadas:
        tokens["entrada"] += _int(u, "input_tokens")
        tokens["salida"] += _int(u, "output_tokens")
        tokens["cache_creacion"] += _int(u, "cache_creation_input_tokens")
        tokens["cache_lectura"] += _int(u, "cache_read_input_tokens")
    if campos_malos:
        avisos.append(f"{campos_malos} campo(s) de usage no numéricos ignorados (contados como 0)")
    if descartados_por_ventana:
        avisos.append(f"{descartados_por_ventana} registro(s) anteriores al inicio de la ventana "
                       f"descartados (timestamp < inicio - {TIMESTAMP_TOLERANCIA_SEG}s)")
    if timestamps_no_comparables:
        avisos.append(f"{timestamps_no_comparables} registro(s) con timestamp no comparable "
                       f"contados igualmente (nunca se descarta por un timestamp raro)")
    tokens["respuestas"] = len(contadas)
    leidas = [clave for clave in leidas if incluida(clave)]
    atribucion.update(leidos=len(leidas), subagente=sum("subagents" in Path(c).parts for c in leidas),
                      errores=errores, campos_malos=campos_malos)
    return tokens, avisos


# --------------------------------------------------- sesiones nativas no Claude

_NATIVE_RUNTIME = {"codex", "opencode"}
_TOKEN_FIELDS = ("entrada", "salida", "cache_creacion", "cache_lectura")


def _runtime(args, marker=None):
    return (getattr(args, "runtime", None) or (marker or {}).get("runtime")
            or os.environ.get("CUSTOM_AGENTS_RUNTIME") or "claude")


def _native_store(runtime):
    override, default, name = (("CODEX_HOME", ".codex", "sessions") if runtime == "codex"
                               else ("XDG_DATA_HOME", ".local/share", "opencode"))
    if value := os.environ.get(override):
        return Path(value) / name
    home = _user_home()
    return None if home is None else home / default / name


def _project_path(path):
    if not isinstance(path, str) or not Path(path).is_absolute():
        return None
    if os.name == "nt":
        if path.upper().startswith("\\\\?\\UNC\\"):
            path = "\\\\" + path[8:]
        elif path.startswith("\\\\?\\"):
            path = path[4:]
    return os.path.normcase(os.path.normpath(path))


def _project_id(cwd):
    return hashlib.sha256(cwd.encode("utf-8")).hexdigest()


def _native_add(tokens, counts, coverage):
    if any(type(value) is not int or value < 0 for value in counts):
        coverage["campos_malos"] += 1
    elif any(counts):
        for field, value in zip(_TOKEN_FIELDS, counts):
            tokens[field] += value
        tokens["respuestas"] += 1


def _codex_counts(usage):
    values = tuple(usage.get(key, 0) for key in
                   ("input_tokens", "output_tokens", "cache_write_input_tokens", "cached_input_tokens"))
    if any(type(value) is not int or value < 0 for value in values):
        return values
    entrada, salida, creacion, lectura = values
    return entrada - creacion - lectura, salida, creacion, lectura


_CODEX_UUID_RE = re.compile(r"-([0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12})\.jsonl$")


def _codex_ident(payload, name):
    """(sesión, padre) de un rollout: el `id` de `session_meta` (o el UUID del nombre) y el hilo que lo
    lanzó si es un subagente (`source.subagent.thread_spawn.parent_thread_id`)."""
    sesion = payload.get("id")
    if not isinstance(sesion, str) or not sesion:
        match = _CODEX_UUID_RE.search(name)
        sesion = match.group(1) if match else "fichero:" + name
    origen = payload.get("source")
    spawn = origen.get("subagent") if isinstance(origen, dict) else None
    spawn = spawn.get("thread_spawn") if isinstance(spawn, dict) else None
    padre = spawn.get("parent_thread_id") if isinstance(spawn, dict) else None
    return sesion, padre if isinstance(padre, str) and padre else None


def _read_codex_session(stream, cwd, start, end, tokens, coverage, cursor, ident):
    meta = json.loads(stream.readline())
    if meta.get("type") != "session_meta":
        raise ValueError("missing session metadata")
    if _project_path(meta["payload"].get("cwd")) != cwd:
        return None
    ident["sesion"], ident["padre"] = _codex_ident(meta["payload"], Path(getattr(stream, "name", "")).name)
    if cursor:
        stream.seek(cursor["offset"])
    last_total = cursor["last_total"] if cursor else None
    cacheable = True
    for line in stream:
        if not line.endswith(b"\n"):
            cacheable = False
        try:
            record = json.loads(line)
            if record.get("type") != "event_msg":
                continue
            payload = record["payload"]
            if payload.get("type") != "token_count" or not (info := payload.get("info")):
                continue
            total = info["total_token_usage"]
            total = hashlib.sha256(json.dumps(total, sort_keys=True).encode()).hexdigest()
            if total == last_total:
                continue
            last_total = total
            stamp = _parse_iso(record.get("timestamp"))
            if stamp is None:
                coverage["campos_malos"] += 1
            elif stamp > end:
                cacheable = False
            elif start <= stamp:
                _native_add(tokens, _codex_counts(info["last_token_usage"]), coverage)
        except (AttributeError, KeyError, TypeError, ValueError):
            coverage["campos_malos"] += 1

    if cacheable and not coverage["campos_malos"]:
        return {"offset": stream.tell(), "last_total": last_total, "tokens": tokens, **ident}
    return {}


def _codex_days(store):
    # Enumerate directory names only. Historical day contents are listed again
    # only if their directory changed; file growth need not change directory mtime.
    for year in store.iterdir():
        if re.fullmatch(r"[0-9]{4}", year.name) and year.is_dir():
            for month in year.iterdir():
                if re.fullmatch(r"[0-9]{2}", month.name) and month.is_dir():
                    for day in month.iterdir():
                        if re.fullmatch(r"[0-9]{2}", day.name) and day.is_dir():
                            yield day


def _codex_signature(stat):
    return [stat.st_ino, stat.st_size, stat.st_mtime_ns]


def _codex_inventory(store):
    days = {}
    if store.exists():
        for day in _codex_days(store):
            stamp = day.stat().st_mtime_ns
            files = {path.name: _codex_signature(path.stat()) for path in day.iterdir()
                     if path.suffix == ".jsonl"}
            days[day.relative_to(store).as_posix()] = {"stamp": stamp, "files": files}
    return days


_CODEX_INDEX_RETENTION = timedelta(days=30)  # From creation (open) or last close (closed).
_CODEX_WINDOW_RE = re.compile(r"win-[0-9a-f]{32}")
_CODEX_INDEX_RE = re.compile(r"win-[0-9a-f]{32}(?:\.closed)?\.codex-index\.json")
_CODEX_PRIVATE_CACHE_WARNING = "codex: caché privada del índice no disponible; cobertura parcial"


def _legacy_codex_index_path(args, cwd):
    key = _project_id(cwd + "\0" + args.artefacto)
    state = Path(args.state)
    return state.with_name(f"{state.name}.{key}.codex-index.json")


def _codex_index_path(args, cwd, window):
    if not isinstance(window, str) or not _CODEX_WINDOW_RE.fullmatch(window):
        return None
    home = _user_home()
    if home is None:
        return None
    try:
        root = (home / ".cache" / "custom-agents" / "codex-usage-index").resolve()
        if root.is_relative_to(Path(cwd).resolve()):
            return None
        key = _project_id(cwd + "\0" + _project_path(str(Path(args.state).resolve())))
    except (RuntimeError, OSError):
        return None
    return root / key / f"{window}.codex-index.json"


def _closed_codex_index(path):
    return path.with_name(path.name.replace(".codex-index.json", ".closed.codex-index.json"))


def _prune_codex_indexes(directory, now):
    cutoff = (now - _CODEX_INDEX_RETENTION).timestamp()
    for path in directory.glob("*.codex-index.json"):
        if not _CODEX_INDEX_RE.fullmatch(path.name):
            continue
        try:
            info = path.lstat()
            if stat.S_ISREG(info.st_mode) and info.st_mtime < cutoff:
                path.unlink(missing_ok=True)
        except FileNotFoundError:
            continue  # Another process closed or pruned this window.


def _mark_codex_index_closed(args, marker, end, avisos):
    try:
        path = _codex_index_path(args, _project_path(os.getcwd()), marker.get("ventana_id"))
        if path is None:
            return
        closed = _closed_codex_index(path)
        if path.is_file():
            os.utime(path, (end.timestamp(), end.timestamp()))
            _replace_state_file(path, closed)
        elif closed.is_file() and closed.stat().st_mtime < end.timestamp():
            os.utime(closed, (end.timestamp(), end.timestamp()))
    except OSError:
        avisos.append("codex: no se pudo actualizar la caducidad del índice")


def _read_codex(store, cwd, start, end, tokens, coverage, marker, index_path, avisos):
    if store is None or not store.is_dir():
        return False
    index = (_load_json(index_path) or {}) if index_path is not None else {}
    store_id = _project_id(_project_path(str(store.absolute())))
    indexed = (isinstance(index, dict) and index.get("window") == marker.get("ventana_id")
               and index.get("store") == store_id and isinstance(index.get("days"), dict))
    baseline = index["days"] if indexed else {}
    cache = marker.get("codex_cache", {})
    previous_end = _parse_iso(marker.get("ultimoCierre"))
    cursors = cache.get("files", {}) if cache.get("store") == store_id and previous_end and previous_end <= end else {}
    updated = {}
    first = (start.astimezone(timezone.utc).date() - timedelta(days=1)).strftime("%Y/%m/%d")
    last = (end.astimezone(timezone.utc).date() + timedelta(days=1)).strftime("%Y/%m/%d")
    # T-11 fix1: attribution uses only the identity seen at start (a pre-T-11 marker never adopts the
    # closing thread); the closing thread still locates the active rollout, as before T-11.
    thread, closing = _sesion_marcador(marker), _sesion_entorno("codex")
    if _relevo(thread, closing):
        _ambigua(coverage, avisos, "codex: " + _RELEVO)
    active_thread = thread or closing
    # The active thread can first appear after start in a historical directory.
    # Locate it by name even when that directory retained an older timestamp.
    thread_indexed = not active_thread or any(name.endswith(f"-{active_thread}.jsonl")
                                       for entry in baseline.values() for name in entry["files"])
    seen, por_sesion, padres, ficheros = set(), {}, {}, {}
    for day in _codex_days(store):
        key = day.relative_to(store).as_posix()
        nearby = first <= key <= last
        prior = baseline.get(key, {})
        files = prior.get("files", {})
        # Names from a persisted inventory must stay inside this day.
        if thread_indexed and not nearby and day.stat().st_mtime_ns == prior.get("stamp"):
            names = (name for name in files if Path(name).name == name and name.endswith(".jsonl"))
        else:
            names = (p.name for p in day.iterdir() if p.suffix == ".jsonl")
        for name in names:
            path = day / name
            relative = key + "/" + name
            seen.add(relative)
            try:
                signature = _codex_signature(path.stat())
                active = active_thread and name.endswith(f"-{active_thread}.jsonl")
                if not nearby and not active and relative not in cursors:
                    if indexed and files.get(name) == signature:
                        continue
                    if not indexed and signature[2] < start.timestamp() * 1e9:
                        coverage["historico_sin_indice"] = True
                        continue
                old = cursors.get(relative)
                counts = dict.fromkeys(tokens, 0)
                ident = {}
                if old and old["signature"] == signature and "sesion" in old:
                    current = old
                    ident = {"sesion": old["sesion"], "padre": old.get("padre")}
                else:
                    resume = old and old["signature"][0] == signature[0] and old["signature"][1] < signature[1]
                    if resume:
                        counts.update(old["tokens"])
                    with path.open("rb") as stream:
                        current = _read_codex_session(stream, cwd, start, end, counts, coverage,
                                                      old if resume else None, ident)
                    if current is None:  # another project
                        continue
                    if current:
                        current["signature"] = signature
                if current:
                    updated[relative] = current
                    counts = current["tokens"]
                padres.setdefault(ident["sesion"], ident["padre"])
                ficheros[ident["sesion"]] = ficheros.get(ident["sesion"], 0) + 1
                suma = por_sesion.setdefault(ident["sesion"], dict.fromkeys(tokens, 0))
                for field, value in counts.items():
                    suma[field] += value
            except (OSError, AttributeError, KeyError, TypeError, ValueError):
                coverage["errores"] += 1
    if set(cursors) - seen:
        coverage["errores"] += 1
    marker["codex_cache"] = {"store": store_id, "files": updated}
    contribuyen = {sesion for sesion, suma in por_sesion.items() if suma["respuestas"]}
    linaje = any(padre is not None for padre in padres.values())
    for sesion in _atribuir_sesiones("codex", contribuyen, padres, thread, coverage, avisos, linaje):
        coverage["leidos"] += ficheros[sesion]   # T-11 fix1: only the rollouts that count
        for field, value in por_sesion[sesion].items():
            tokens[field] += value
    return True


def _opencode_parents(db, cwd):
    """sesión → sesión padre (subagentes de la herramienta `task`) del proyecto; sin columna de padre,
    cada sesión es su propio árbol."""
    columnas = {fila[1] for fila in db.execute("PRAGMA table_info(session_v2)")}
    columna = next((c for c in ("parent_id", "parentID") if c in columnas), None)
    if columna is None:
        return {}
    consulta = f'SELECT id, "{columna}" FROM session_v2 WHERE project_path(directory) = ?'
    return dict(db.execute(consulta, (cwd,)))


def _read_opencode(store, cwd, start, end, tokens, coverage, avisos):
    import sqlite3
    from contextlib import closing

    path = store / "opencode.db"
    if not path.is_file():
        return False
    try:
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=0.25)) as db:
            db.create_function("project_path", 1, _project_path)
            # Prepare the query even with no matching sessions to detect an incompatible schema.
            rows = db.execute("""
                SELECT m.session_id, json_extract(m.data, '$.tokens.input'),
                    json_extract(m.data, '$.tokens.output'), json_extract(m.data, '$.tokens.reasoning'),
                    json_extract(m.data, '$.tokens.cache.write'), json_extract(m.data, '$.tokens.cache.read')
                FROM session_v2 AS s
                JOIN session_message AS m ON m.session_id = s.id
                WHERE project_path(s.directory) = ? AND m.type = 'assistant'
                    AND json_extract(m.data, '$.time.completed') BETWEEN ? AND ?
                    AND json_type(m.data, '$.tokens') = 'object'
            """, (cwd, round(start.timestamp() * 1000), round(end.timestamp() * 1000)))
            por_sesion = {}
            for session, entrada, salida, razonamiento, creacion, lectura in rows:
                # OpenCode stores reasoning separately. Codex includes it in output_tokens.
                if type(salida) is int and type(razonamiento) is int and razonamiento >= 0:
                    salida += razonamiento
                elif razonamiento is not None:
                    salida = None
                suma = por_sesion.setdefault(session, dict.fromkeys(tokens, 0))
                _native_add(suma, (entrada, salida, 0 if creacion is None else creacion,
                                   0 if lectura is None else lectura), coverage)
            contribuyen = {session for session, suma in por_sesion.items() if suma["respuestas"]}
            incluidas = _atribuir_sesiones("opencode", contribuyen, _opencode_parents(db, cwd), None,
                                           coverage, avisos)
            for session in incluidas:
                for field, value in por_sesion[session].items():
                    tokens[field] += value
            coverage["leidos"] = len(incluidas)
    except sqlite3.Error:
        return False
    return True


def _native_window(runtime, store, marker, end, coverage, avisos, args):
    cwd = _project_path(os.getcwd())
    if marker.get("proyecto_id") not in (None, _project_id(cwd)):
        avisos.append(f"{runtime}: el proyecto actual no coincide con el marcador")
        return None, "estimado"
    start, end = _parse_iso(marker["inicio"]), _parse_iso(end)
    if not start or not end or end < start:
        avisos.append(f"{runtime}: ventana de medición inválida")
        return None, "estimado"
    tokens = dict.fromkeys((*_TOKEN_FIELDS, "respuestas"), 0)
    coverage.update(leidos=0, errores=0, campos_malos=0)
    try:
        if runtime == "codex":
            index = _codex_index_path(args, cwd, marker.get("ventana_id"))
            if index is None:
                coverage["cache_privada_no_disponible"] = True
                avisos.append(_CODEX_PRIVATE_CACHE_WARNING)
            elif not index.is_file():
                index = _closed_codex_index(index)
                if not index.is_file():
                    index = _legacy_codex_index_path(args, cwd)
            available = _read_codex(store, cwd, start, end, tokens, coverage, marker, index, avisos)
        else:
            available = store is not None and _read_opencode(store, cwd, start, end, tokens, coverage,
                                                             avisos)
    except (ImportError, OSError, AttributeError, KeyError, TypeError, ValueError):
        available = False
    if not available:
        avisos.append(f"{runtime}: almacenamiento local no disponible o formato no reconocido")
        return None, "no-disponible" if runtime == "opencode" else "estimado"
    if coverage.get("historico_sin_indice"):
        avisos.append("codex: sesiones históricas sin índice inicial; cobertura parcial")
    if coverage["errores"] or coverage["campos_malos"]:
        avisos.append(f"{runtime}: sesiones o eventos de uso ilegibles; cobertura parcial")
    if not tokens["respuestas"]:
        avisos.append(f"{runtime}: sin contadores de uso del proyecto dentro de la ventana")
        return None, "estimado"
    return tokens, "estimado"


# ----------------------------------------------------------- conversión €/h

def _find_rates(explicit):
    if explicit:
        return _load_json(explicit)
    bases = [Path.cwd() / ".claude"]
    home = _user_home()
    if home is not None:
        bases.append(home / ".claude")
    for base in bases:
        cand = base / "rates.json"
        if cand.is_file():
            return _load_json(cand)
    return None


def _precios_fiables(rates):
    """Regla vigente (estimation-defaults): input/output > 0 y verificadoEl < 90 días."""
    if not rates:
        return False
    pt = rates.get("precioTokens") or {}
    if not (pt.get("input") and pt.get("output")):
        return False
    verificado = pt.get("verificadoEl")
    if not verificado:
        return False
    try:
        edad = (datetime.now(timezone.utc)
                - datetime.fromisoformat(str(verificado)).replace(tzinfo=timezone.utc)).days
    except ValueError:
        return False
    return edad < RATES_MAX_AGE_DAYS


def _eur(tokens, rates, avisos, sin_precio=None):
    """€ de la ventana. Caché: solo se valora si rates.json trae precios de caché
    (precioTokens.cacheCreacion / cacheLectura); si no, se informa en tokens y se
    valora a 0 con aviso (regla de la spec: no inventar precios). `sin_precio` (lista
    opcional, D-086) recibe las clases de token con tokens > 0 valoradas a 0."""
    if not _precios_fiables(rates):
        avisos.append("precioTokens no fiable (0/ausente/viejo) → eur=null; ejecuta la skill rates-verify")
        return None
    pt = rates["precioTokens"]
    if pt.get("moneda", "USD") == "USD":
        fx = rates.get("tipoCambioUsdEur")
        if not fx:
            avisos.append("precioTokens en USD sin tipoCambioUsdEur → eur=null (no se asume paridad)")
            return None
    else:
        fx = 1
    eur = (tokens["entrada"] * pt["input"] + tokens["salida"] * pt["output"]) / 1e6 * fx
    for campo, clave in (("cache_creacion", "cacheCreacion"), ("cache_lectura", "cacheLectura")):
        if pt.get(clave):
            eur += tokens[campo] * pt[clave] / 1e6 * fx
        elif tokens[campo]:
            avisos.append(f"{campo} sin precio en rates.json → valorada a 0 €")
            if sin_precio is not None:
                sin_precio.append(campo)
    return round(eur, 2)


# rango de cordura del ratio tokens→hora: fuera de esto es casi seguro un error de
# formato/parseo, no un dato real (≈ entre 10k y 10M tokens facturables por hora-IA)
RATIO_MIN, RATIO_MAX = 10_000, 10_000_000


def _parse_ratio_cell(cell):
    """Número de una celda de CALIBRATION.md, tolerando notación humana:
    '300000' · '300.000' / '300,000' (miles) · '300k' · '0.3M' · '~250000'."""
    m = re.search(r"([\d]+(?:[.,]\d+)*)\s*([kKmM]?)", cell.replace("~", ""))
    if not m:
        return None
    num, suf = m.group(1), m.group(2).lower()
    # separadores de miles (europeo o US): grupos de 3 → quitar; si no, coma = decimal
    if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", num):
        num = re.sub(r"[.,]", "", num)
    else:
        num = num.replace(",", ".")
    try:
        v = float(num)
    except ValueError:
        return None
    return v * 1000 if suf == "k" else v * 1_000_000 if suf == "m" else v


# Marca de fila estimada en `CALIBRATION.md`. Se acepta con o sin acento, en cualquier caja, y con
# el motivo pegado detrás («(estimado: sin transcripciones)»).
MARCA_ESTIMADO_RE = re.compile(r"\(\s*estimad[oa]\b", re.IGNORECASE)


def _ratio_calibrado(calibration_path, avisos=None):
    """Mediana de la columna 'tokens/hora' de CALIBRATION.md (si existe). Devuelve
    (ratio, n_muestras) o (None, 0). Parser tolerante de tabla markdown: SOLO lee la
    tabla cuyo encabezado contiene 'tokens/hora' (se detiene al acabar esa tabla) y
    descarta con aviso los valores fuera del rango de cordura [10k, 10M].

    Además descarta las celdas marcadas `(estimado)` (T-17, arista E7): una fila cuyo
    `tokens/hora` no se midió sino que se heredó del propio ratio vigente haría el cálculo
    CIRCULAR —la mediana se alimentaría de su propia salida—, que es justo lo que advierte la
    cabecera de `CALIBRATION.md` («usar `horas_ia` como denominador sería circular»). La marca es
    texto en la celda, no una columna nueva: el encabezado literal `tokens/hora` y el parseo de
    enteros no cambian."""
    try:
        text = Path(calibration_path).read_text(encoding="utf-8")
    except OSError:
        return None, 0
    filas, col, en_tabla = [], None, False
    for line in text.splitlines():
        if "|" not in line:
            if en_tabla:
                break  # fin de LA tabla del encabezado; no leer tablas posteriores
            continue
        celdas = [c.strip() for c in line.strip().strip("|").split("|")]
        if col is None:
            for i, c in enumerate(celdas):
                if "tokens/hora" in c.lower():
                    col, en_tabla = i, True
                    break
            continue
        if set("".join(celdas)) <= set("-: "):
            continue  # separador |---|---|
        if col < len(celdas):
            # La marca se busca en la FILA entera y sin distinguir mayúsculas (gap B-11): quien la
            # escribe la pone donde le cabe —muchas veces en la celda de notas, no en la de
            # `tokens/hora`— y escribe «(Estimado)» tan a menudo como «(estimado)». Mirar solo una
            # columna y solo en minúsculas dejaba entrar en la mediana justo las filas que la marca
            # quería sacar, que es la circularidad que T-17 vino a cerrar.
            if MARCA_ESTIMADO_RE.search(" | ".join(celdas)):
                if avisos is not None:
                    avisos.append("CALIBRATION: fila marcada (estimado); fuera de la mediana")
                continue
            v = _parse_ratio_cell(celdas[col])
            if v is None:
                continue
            if RATIO_MIN <= v <= RATIO_MAX:
                filas.append(v)
            elif avisos is not None:
                avisos.append(f"CALIBRATION: ratio {v:g} fuera de rango [10k,10M]; descartado")
    if not filas:
        return None, 0
    filas.sort()
    n = len(filas)
    mediana = filas[n // 2] if n % 2 else (filas[n // 2 - 1] + filas[n // 2]) / 2
    return mediana, n


def _procedencia(medido, cobertura, eur, sin_precio, rates):
    """Contrato de procedencia y cobertura (D-086), en claves PLANAS aditivas para que el bloque
    `generacion:` las pueda copiar tal cual: tokens medidos, coste estimado y coste incompleto van
    separados. `eur` es SIEMPRE una estimación (tokens × precioTokens de rates.json), nunca una factura."""
    indice_incompleto = cobertura.get("historico_sin_indice") or cobertura.get("cache_privada_no_disponible")
    if medido:
        parcial = (cobertura.get("errores") or cobertura.get("campos_malos") or indice_incompleto
                   or cobertura.get("atribucion_ambigua"))
        tokens = {"tokens_procedencia": "transcript",
                  "tokens_cobertura": "parcial" if parcial else "completa",
                  "tokens_atribucion": cobertura.get("atribucion"),
                  "transcripts_leidos": cobertura.get("leidos", 0),
                  "transcripts_subagente": cobertura.get("subagente", 0),
                  "transcripts_con_error": cobertura.get("errores", 0)}
    else:
        tokens = {"tokens_procedencia": "sin_medida", "tokens_cobertura": "parcial" if indice_incompleto else "sin_medida",
                  "tokens_atribucion": None, "transcripts_leidos": None, "transcripts_subagente": None, "transcripts_con_error": None}
    if eur is None:
        coste = {"coste_procedencia": "sin_coste", "coste_cobertura": "sin_coste", "coste_sin_precio": [],
                 "tarifa_verificada_el": None}
    else:
        pt = (rates or {}).get("precioTokens") or {}
        coste = {"coste_procedencia": "estimado_tarifa",
                 "coste_cobertura": "incompleta" if sin_precio else "completa",
                 "coste_sin_precio": list(sin_precio),
                 "tarifa_verificada_el": str(pt.get("verificadoEl")) if pt.get("verificadoEl") else None}
    return {**tokens, **coste}


def _horas(tokens, ratio):
    """horas_ia = facturables ÷ ratio. Facturables = entrada + creación de caché + salida
    (la lectura de caché queda fuera: mide longitud de sesión, no trabajo del artefacto)."""
    facturables = tokens["entrada"] + tokens["cache_creacion"] + tokens["salida"]
    return round(facturables / ratio, 2) if ratio else None


# ------------------------------------------------------------------ comandos

def _task_handoff(args, target, avisos):
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*/T-[0-9]+(?:-fix[1-9][0-9]*)?", args.artefacto):
        return False
    try:
        writer = _load_sibling("ledger-write")
        moved, warning = writer.measurement_handoff(args.artefacto, target, getattr(args, "runtime", None))
    except Exception:  # The optional writer cannot stop measurement, including on partial installs.
        moved, warning = False, "ledger: transición pendiente (writer no disponible)"
    if warning:
        avisos.append(warning)
    return moved


def cmd_start(args):
    avisos = []
    runtime = _runtime(args)
    native = runtime in _NATIVE_RUNTIME
    tdir = args.transcript_dir or (_native_store(runtime) if native else _project_transcript_dir())
    inventory = None
    if runtime == "codex" and tdir:
        try:
            inventory = _codex_inventory(Path(tdir))
        except OSError:
            avisos.append("codex: inventario inicial no disponible")
    inicio = _now_iso(native=True) if native else _now_iso()
    marcador = {"version": 2, "inicio": inicio, "transcriptDir": str(tdir) if tdir else None,
                "offsets": {} if native else _snapshot_offsets(tdir), "ventana_id": "win-" + uuid.uuid4().hex,
                "revision_medicion": 0}
    if native:
        marcador.update(runtime=runtime, proyecto_id=_project_id(_project_path(os.getcwd())),
                        transcriptDir=str(Path(tdir).absolute()) if tdir else None)
    elif runtime == "claude" and (getattr(args, "runtime", None) or os.environ.get("CUSTOM_AGENTS_RUNTIME")):
        marcador["runtime"] = runtime
    if sesion := _sesion_entorno(runtime):
        marcador["sesion"] = sesion   # T-11: la ventana se atribuye a la sesión que la abrió
    if not tdir:
        marcador["aviso"] = "transcripciones no localizadas; close degradará a fuente=estimado"
    saved = False
    try:
        with _locked_state(args.state, avisos) as state:
            if runtime == "codex":
                path = _codex_index_path(args, _project_path(os.getcwd()), marcador["ventana_id"])
                if path is None:
                    avisos.append(_CODEX_PRIVATE_CACHE_WARNING)
                elif inventory is not None:
                    index = {"window": marcador["ventana_id"], "days": inventory,
                             "store": _project_id(_project_path(marcador["transcriptDir"]))}
                    try:
                        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                    except OSError:
                        avisos.append(_CODEX_PRIVATE_CACHE_WARNING)
                    else:
                        try:
                            _prune_codex_indexes(path.parent, _parse_iso(inicio))
                        except OSError:
                            avisos.append("codex: no se pudo podar la caché privada del índice")
                        _save_state(path, index, avisos)
            state[args.artefacto] = marcador
            _migrar_cerrados(state)
            saved = _save_state(args.state, state, avisos)
    except (OSError, ImportError) as error:
        avisos.append(f"no se pudo guardar el marcador start: {error}")
    if not saved:
        avisos.append("marcador start no persistido; reintenta si necesitas medir esta ventana")
    _task_handoff(args, "en-progreso", avisos)
    salida = {"ok": True, "marker_saved": saved, "artefacto": args.artefacto,
              "inicio": marcador["inicio"], "ficheros": len(marcador["offsets"])}
    if avisos:
        salida["avisos"] = avisos
    print(json.dumps(salida, ensure_ascii=False))
    return 0


def _identidad_medicion(marcador, tdir, avisos):
    """Opaque source and window identity; revision orders whole cumulative snapshots.

    These identifiers are local provenance, not authentication or proof of complete
    transcripts. Old markers receive an identity on their first measured close.
    """
    ventana = marcador.get("ventana_id")
    revision = marcador.get("revision_medicion", 0)
    valida = (isinstance(ventana, str) and re.fullmatch(r"win-[0-9a-f]{32}", ventana)
              and type(revision) is int and 0 <= revision < 2**63 - 1)
    if not valida:
        if ventana is not None or "revision_medicion" in marcador:
            avisos.append("identidad de medición inválida o agotada; se inicia otra identidad local")
        ventana, revision = "win-" + uuid.uuid4().hex, 0
    source = os.path.normcase(str(Path(tdir).resolve()))
    fuente = hashlib.sha256(("custom-agents:usage-meter:transcripts:v1\0" + source).encode("utf-8")).hexdigest()
    return {"fuente_id": "src-" + fuente, "ventana_id": ventana,
            "revision_medicion": revision + 1}


def _persist_close(args, marker, end, moved, measured, transcript_dir, avisos, runtime=None):
    try:
        with _locked_state(args.state, avisos) as state:
            current = state.get(args.artefacto)
            window = marker.get("ventana_id")
            if (not current or current.get("inicio") != marker.get("inicio")
                    or (window is not None and current.get("ventana_id") != window)):
                avisos.append("el marcador cambió durante el cierre; se conserva la ventana actual")
                return None, False
            previous_end = _parse_iso(current.get("ultimoCierre"))
            if previous_end is None or previous_end <= _parse_iso(end):
                current["ultimoCierre"] = end
                if runtime == "codex" and "codex_cache" in marker:
                    current["codex_cache"] = marker["codex_cache"]
            if moved:
                current["ledgerClose"] = True
            if measured and runtime in _NATIVE_RUNTIME and not current.get("runtime"):
                current.update(runtime=runtime, proyecto_id=_project_id(_project_path(os.getcwd())),
                               transcriptDir=str(transcript_dir.absolute()), offsets={})
            if current.get("runtime") not in _NATIVE_RUNTIME:
                _podar_offsets(current, args.transcript_dir or current.get("transcriptDir"))   # H-40
            _migrar_cerrados(state)
            identity = _identidad_medicion(current, transcript_dir, avisos) if measured else None
            if identity:
                current.update(identity)
            saved = _save_state(args.state, state, avisos)
            if saved and runtime == "codex":
                _mark_codex_index_closed(args, current, _parse_iso(end), avisos)
            return identity, saved
    except (OSError, ImportError) as error:
        avisos.append(f"no se pudo guardar el state: {error}")
        return None, False


def cmd_close(args):
    avisos = []
    marcador = _load_state(args.state, avisos, estricto=True).get(args.artefacto)
    runtime = _runtime(args, marcador)
    fin = _now_iso(native=True) if runtime in _NATIVE_RUNTIME else _now_iso()
    resultado = {"artefacto": args.artefacto,
                 "inicio": marcador.get("inicio") if marcador else None, "fin": fin}
    tokens = tdir = None
    sin_medida = "estimado"
    cobertura, sin_precio = {}, []
    if not marcador:
        avisos.append("sin marcador start para este artefacto")
    elif "offsets" not in marcador:
        # marcador sin offsets (escrito a mano o de otra versión): medir sería contar
        # TODO el histórico como ventana → degradar con aviso, no mentir
        avisos.append("marcador sin offsets (¿corrupto o de otra versión?); degradado a estimado")
    elif marcador.get("version") != 2:
        # marcador abierto ANTES del arreglo T-04 (sin filtro por timestamp): medir su
        # ventana podría contar enteros transcripts previos al `start` → degradar, no mentir
        avisos.append("marcador anterior al arreglo (sin version); degradado a estimado")
    elif not marcador.get("inicio"):
        # marcador version=2 pero sin `inicio` (editado a mano o corrupto): sin `inicio` el
        # filtro por timestamp de `_sum_usage_window` queda desactivado en silencio y se vuelve
        # al bug exacto que T-04 arregla → degradar igual que "sin offsets"/"anterior al arreglo"
        # (B-5, revisión R1: `offsets` sí tenía esta defensa, `inicio` no)
        avisos.append("marcador sin `inicio` (¿corrupto o editado a mano?); degradado a estimado")
    elif marcador.get("runtime") and marcador["runtime"] != runtime:
        avisos.append(f"{runtime}: el runtime no coincide con el marcador")
    elif runtime in _NATIVE_RUNTIME:
        # Marcadores anteriores a fix3 podían apuntar a Claude aunque start recibiera --runtime.
        saved_store = marcador.get("transcriptDir") if marcador.get("runtime") == runtime else None
        store = args.transcript_dir or saved_store or _native_store(runtime)
        tdir = Path(store) if store else None
        tokens, sin_medida = _native_window(runtime, tdir, marcador, fin, cobertura, avisos, args)
    else:
        tdir = args.transcript_dir or marcador.get("transcriptDir")
        if tdir and Path(tdir).is_dir():
            try:
                tokens, avs = _sum_usage_window(tdir, marcador.get("offsets") or {},
                                                 inicio=marcador.get("inicio"), cobertura=cobertura,
                                                 podados=bool(marcador.get("offsets_podados")),
                                                 artefacto=args.artefacto,
                                                 sesion=_sesion_marcador(marcador),
                                                 entorno=_sesion_entorno(runtime))
                avisos += avs
            except Exception as e:  # degradación total: nunca bloquear
                avisos.append(f"lectura de transcripciones falló: {e}")
        else:
            avisos.append("carpeta de transcripciones no disponible")

    rates = _find_rates(args.rates)
    if args.ratio is not None:
        ratio, ratio_info = args.ratio, f"explícito ({args.ratio:g})"
    else:
        ratio, n = _ratio_calibrado(args.calibration or "docs/roadmap/CALIBRATION.md", avisos)
        ratio_info = (f"CALIBRATION.md (mediana de {n})" if ratio
                      else f"default no calibrado ({DEFAULT_RATIO})")
        ratio = ratio or DEFAULT_RATIO

    # duracion_reloj (T-04, aditiva): fin - inicio real, formato fmt_horas; siempre que haya
    # marcador (independiente de si se pudo medir tokens) — NO sustituye a `duracion` (tokens
    # ÷ ratio, solo en fuente=medido); ambas conviven, `duracion` sigue siendo la que
    # consumen dashboards y plantillas existentes.
    dur_reloj = None
    inicio_dt = _parse_iso(resultado.get("inicio"))
    fin_dt = _parse_iso(fin)
    if inicio_dt is not None and fin_dt is not None:
        try:
            dur_reloj = fmt_horas(max((fin_dt - inicio_dt).total_seconds(), 0) / 3600)
        except (ValueError, OverflowError, TypeError):
            # TypeError defensivo (B-1, revisión R1): `_parse_iso` ya normaliza a aware UTC, pero
            # `close` NUNCA debe morir por una resta de fechas — degradación total, nunca bloquear
            dur_reloj = None

    if tokens and tokens["respuestas"] > 0:
        horas = _horas(tokens, ratio)
        try:
            dur = fmt_horas(horas) if horas is not None else None
        except (ValueError, OverflowError):
            dur = None
        resultado.update({"fuente": "medido", "tokens_reales": tokens,
                          "eur": _eur(tokens, rates, avisos, sin_precio),
                          "horas_ia": horas, "duracion": dur, "duracion_reloj": dur_reloj,
                          "ratio_usado": ratio, "ratio_origen": ratio_info})
    else:
        if tokens is not None and tokens["respuestas"] == 0:
            avisos.append("ventana sin respuestas del modelo (¿start y close seguidos?)")
        resultado.update({"fuente": sin_medida, "tokens_reales": None, "eur": None,
                          "horas_ia": None, "duracion": None, "duracion_reloj": dur_reloj,
                          "ratio_usado": ratio, "ratio_origen": ratio_info,
                          "nota": "estima tokens/horas a juicio y márcalo como estimado"})
    resultado.update(_procedencia(resultado["fuente"] == "medido", cobertura, resultado["eur"], sin_precio, rates))
    moved = bool(marcador and marcador.get("ledgerClose"))
    if not moved:
        if runtime in _NATIVE_RUNTIME and not getattr(args, "runtime", None):
            args.runtime = runtime
        moved = _task_handoff(args, "en-revision", avisos)
    if marcador:
        measured = resultado["fuente"] == "medido"
        identidad, persisted = _persist_close(args, marcador, fin, moved, measured, tdir, avisos, runtime)
        if measured:
            resultado["medicion_persistida"] = persisted
        if identidad and persisted:
            resultado.update(identidad)
        elif measured:
            avisos.append("medición sin identidad persistida; no acredita deduplicación entre snapshots")
    if avisos:
        resultado["avisos"] = avisos
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    return 0


def status(path, avisos=None):
    """Return the same read-only status used by the CLI without another interpreter."""
    state = _load_state(path, avisos)
    ahora = datetime.now(timezone.utc)
    out = []
    for clave, m in state.items():
        edad_h = None
        try:
            edad_h = round((ahora - datetime.fromisoformat(
                m["inicio"].replace("Z", "+00:00"))).total_seconds() / 3600, 1)
        except (KeyError, ValueError):
            pass
        out.append({"artefacto": clave, "inicio": m.get("inicio"),
                    "cerrado": "ultimoCierre" in m, "horas_desde_inicio": edad_h})
    return {"marcadores": out}


def cmd_status(args):
    avisos = []
    salida = status(args.state, avisos)
    if avisos:
        salida["avisos"] = avisos
    raw = _load_json(args.state)
    if Path(args.state).is_file() and not isinstance(raw, dict):
        # Fatal (revisión intento 3): con este estado start/close salen con exit 3. Un marcador
        # corrupto dentro de un objeto legible NO lo es: el fichero sigue siendo escribible.
        salida["estado_ilegible"] = True
    print(json.dumps(salida, ensure_ascii=False, indent=2))
    return 0


def cmd_fmt(args):
    try:
        print(fmt_horas(args.horas))
        return 0
    except (ValueError, OverflowError) as e:
        print(json.dumps({"error": str(e) or "valor no representable"}))
        return 2


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)

    def comunes(sp):
        sp.add_argument("--artefacto", required=True,
                        help="clave estable del artefacto/tarea (ruta o <slug>/T-XX)")
        sp.add_argument("--state", default=DEFAULT_STATE)
        sp.add_argument("--runtime", choices=sorted({"claude", "codex", "opencode", "unknown"}),
                        help="runtime de medición y traspaso; prevalece sobre CUSTOM_AGENTS_RUNTIME")
        sp.add_argument("--transcript-dir", default=None,
                        help="carpeta de transcripciones (tests/entornos raros)")

    sp = sub.add_parser("start", help="marca el inicio de la ventana")
    comunes(sp)
    sp.set_defaults(fn=cmd_start)

    sp = sub.add_parser("close", help="cierra la ventana y emite el JSON de generacion:")
    comunes(sp)
    sp.add_argument("--rates", default=None, help="ruta a rates.json (default: autodetección)")
    sp.add_argument("--calibration", default=None, help="ruta a CALIBRATION.md")
    def _ratio_pos(v):
        f = float(v)
        if not f > 0:
            raise argparse.ArgumentTypeError("el ratio debe ser > 0")
        return f
    sp.add_argument("--ratio", type=_ratio_pos, default=None,
                    help="ratio tokens→hora explícito (> 0)")
    sp.set_defaults(fn=cmd_close)

    sp = sub.add_parser("status", help="lista marcadores (huérfanos incluidos)")
    sp.add_argument("--state", default=DEFAULT_STATE)
    sp.set_defaults(fn=cmd_status)

    sp = sub.add_parser("fmt", help="horas decimales → formato humano XhYm")
    sp.add_argument("horas")
    sp.set_defaults(fn=cmd_fmt)

    args = p.parse_args(argv)
    try:
        return args.fn(args)
    except StateIlegible as e:
        # Exit 3 (no es error de uso ni bloquea el ciclo): la medición degrada a estimación y
        # el estado ajeno queda intacto para que el usuario lo repare.
        print(json.dumps({"ok": False, "artefacto": getattr(args, "artefacto", None),
                          "fuente": "estimado", "error": str(e)}, ensure_ascii=False))
        return 3


if __name__ == "__main__":
    sys.exit(main())
