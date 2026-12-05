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
    cronológico y hasta 50; sin git, `null` y `diff_motivo`;
  - `veredictos`: las secciones «Revisión de dos lentes — intento N» que mencionan la tarea
    (parser de `ledger-lint.py`), con grado, gap y si quedó corregido, rebatido o pendiente;
  - `trayectoria`: PASOS y HERRAMIENTAS de cada ventana medida de la tarea (`usage-state.json`,
    `<slug>/T-XX` y sus `-fixN`), leídos de la transcripción local del runtime de esa ventana. Nunca
    el texto de la conversación ni el razonamiento (`thinking`, `reasoning`): solo `rol`, `tipo` y el
    nombre de la herramienta (redactado; uno que no es texto sale como `<desconocida>`). Una ventana
    sin fuente legible sale con `pasos: null` y su `motivo`; una cuya transcripción no tiene ninguna
    entrada en la ventana (borrada o recortada), con `pasos: []` y su `motivo`; si falta alguna,
    `trayectoria_motivo` dice cuántas. Sin ventanas o sin ninguna fuente: `null` y el motivo
    (degrada, nunca para el export).

Lectores por runtime (rutas de `usage-meter.py`, que es quien las conoce; no se duplican):
  - Claude Code: `~/.claude/projects/<cwd codificado>/**/*.jsonl`;
  - Codex: `$CODEX_HOME/sessions/AAAA/MM/DD/rollout-*.jsonl` cuyo `session_meta.cwd` es el proyecto;
  - OpenCode: `$XDG_DATA_HOME/opencode/opencode.db` (sqlite3 de la stdlib, SOLO lectura).
Cada fuente se lista y se abre UNA vez por ejecución (no una por ventana): `usage-state.json`, el
directorio de Claude, la cabecera de cada rollout (tras podar por fecha de modificación) y una sola
conexión y consulta a OpenCode. Nunca se sigue un enlace simbólico ni una junction (ni en `docs/`,
`docs/roadmap/` y `.claude/` del proyecto ni en las carpetas del runtime), ni la `transcriptDir`
que guarde el estado (ruta de un tercero). Una línea JSON ilegible o demasiado anidada se salta
(con aviso por stderr si es por anidamiento).

Gold (opcional): `--gold gold.jsonl`, una línea `{case_id, content_hash, approved_by, approved_at}`
por caso aprobado. La escribe una PERSONA: este script nunca aprueba ni escribe ese fichero. Un caso
es `approved` solo si su `content_hash` ACTUAL coincide; si no (o sin entrada), `pending`.
`content_hash` = sha256 del caso canónico sin `content_hash`, `validation`, `trayectoria` ni
`trayectoria_motivo`: la trayectoria es local a cada máquina y Gold NO la cubre (un caso aprobado en
una máquina sigue aprobado en otra que no tenga la transcripción).

Determinista e independiente de quién exporta: dos ejecuciones sobre el mismo estado dan los mismos
bytes (orden estable, claves ordenadas, sin fecha de ejecución) y el nombre de la cuenta no se toca
en el texto. Todo texto exportado pasa por `agent-kits/shared/redact.py` (`redactar`, y `anonimizar`
SOLO para las rutas de la raíz del proyecto y del home); sin él, exit 2 (fallo cerrado). El destino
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
import subprocess
import sys
from contextlib import closing
from pathlib import Path

# Consola no UTF-8 (Windows cp1252) o tuberias: reconfigurar ANTES de leer/imprimir (GOT-005).
for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001 — sin reconfigure, ya leido o None (capsys, pythonw)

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
_FUERA_DEL_HASH = ("content_hash", "validation", "trayectoria", "trayectoria_motivo")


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


def _limpio(texto, root):
    """Redacta secretos y anonimiza SOLO las rutas de la raíz y del home (fuente única: `redact.py`).
    El nombre de la cuenta no se sustituye: casaría con palabras corrientes del texto («root», «test»)
    y haría que el export dependiera de quién lo ejecuta."""
    red = _mod("redact.py")
    if red is None:
        raise SinRedaccion("no se encuentra agent-kits/shared/redact.py: no se exporta nada sin redactar")
    return red.anonimizar(red.redactar(texto), root, os.path.expanduser("~"), "")


def _es_enlace(ruta):
    try:
        return os.path.islink(ruta) or Path(ruta).is_junction()
    except (OSError, AttributeError):
        return os.path.islink(ruta)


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


def _commits_git(root):
    """{(slug, T-XX): [commit, …]} en orden cronológico, o (None, motivo) sin git."""
    if shutil.which("git") is None:
        return None, "sin git en esta máquina"
    try:
        r = subprocess.run(["git", "-C", root, "-c", "core.quotepath=false", "log", "--no-merges", "--reverse",
                            "--format=%x1e%H%x1f%s", "--shortstat", "HEAD"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    except (OSError, subprocess.SubprocessError) as e:
        return None, f"git no disponible ({type(e).__name__})"
    if r.returncode != 0:
        return None, "sin repositorio git o sin commits"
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
        self._indices = {}
        self._filas = {}
        self._de_proyecto = {}

    # ---- ventanas medidas (`usage-state.json`, leído una vez)
    def ventanas(self, slug, tarea):
        if self._ventanas is None:
            self._ventanas = self._leer_ventanas()
        return self._ventanas.get((slug, tarea), [])

    def _leer_ventanas(self):
        ruta = _sin_enlaces(self.root, ".claude", "usage-state.json")
        if ruta is None or not ruta.is_file():
            return {}
        try:
            with open(ruta, "rb") as f:
                estado = _json(f.read(), ".claude/usage-state.json")
        except OSError:
            return {}
        por_tarea = {}
        for clave, marca in sorted(estado.items()) if isinstance(estado, dict) else ():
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
        if ruta not in self._filas:
            filas = []
            with open(ruta, "rb") as f:
                for n, linea in enumerate(f):
                    reg = _json(linea, f"{rel}:{n + 1}")
                    ts = self.meter._parse_iso(reg.get("timestamp")) if isinstance(reg, dict) \
                        and isinstance(reg.get("timestamp"), str) else None
                    if ts is not None:
                        filas.extend((ts, rel, n, k, paso) for k, paso in enumerate(extraer(reg)))
            filas.sort(key=lambda f: f[:4])
            self._filas[ruta] = ([f[0] for f in filas], filas)
        return self._filas[ruta]

    def pasos_en(self, ficheros, inicio, fin, extraer):
        """Pasos en [inicio, fin] de los ficheros cuya última escritura no es anterior a `inicio`
        (los demás no pueden tener pasos de la ventana y no se abren)."""
        filas = []
        for ruta, rel, mtime in ficheros:
            if mtime < inicio.timestamp():
                continue
            try:
                tiempos, todas = self.filas(ruta, rel, extraer)
            except OSError:
                continue
            filas.extend(todas[bisect.bisect_left(tiempos, inicio):bisect.bisect_right(tiempos, fin)])
        return [f[-1] for f in sorted(filas, key=lambda f: f[:4])]

    def de_proyecto_codex(self, ruta, rel):
        if ruta not in self._de_proyecto:
            try:
                with open(ruta, "rb") as f:
                    primero = _json(f.readline(), rel)
            except OSError:
                primero = None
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
    propios = [f for f in ficheros if f[2] >= inicio.timestamp() and ej.de_proyecto_codex(f[0], f[1])]
    return ej.pasos_en(propios, inicio, fin, _pasos_codex)


def leer_opencode(ej, inicio, fin):
    def construir():
        db = _store(ej, "opencode", "opencode.db")
        if db is None or not db.is_file():
            return None
        try:
            with closing(sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True, timeout=0.25)) as con:
                con.create_function("project_path", 1, ej.meter._project_path)
                filas = con.execute("""
                    SELECT json_extract(m.data, '$.time.created') AS t, m.type, m.data
                    FROM session_v2 AS s JOIN session_message AS m ON m.session_id = s.id
                    WHERE project_path(s.directory) = ?
                    ORDER BY t, m.rowid
                """, (ej.proyecto,)).fetchall()
        except sqlite3.Error:
            return None
        mensajes = []
        for n, (t, tipo, data) in enumerate(filas):
            if not isinstance(t, (int, float)) or isinstance(t, bool):
                continue
            data = _json(data, f"opencode.db mensaje {n + 1}")
            mensajes.append((t, _pasos_opencode(tipo, data if isinstance(data, dict) else {})))
        return [m[0] for m in mensajes], mensajes
    indice = ej._indice("opencode", construir)
    if indice is None:
        return None
    tiempos, mensajes = indice
    desde = bisect.bisect_left(tiempos, round(inicio.timestamp() * 1000))
    hasta = bisect.bisect_right(tiempos, round(fin.timestamp() * 1000))
    return [p for _t, pasos in mensajes[desde:hasta] for p in pasos]


LECTORES = {"claude": leer_claude, "codex": leer_codex, "opencode": leer_opencode}


def _trayectoria(ej, slug, tarea, limpio):
    ventanas = ej.ventanas(slug, tarea)
    if not ventanas:
        return None, "sin ventana medida en .claude/usage-state.json"
    out = []
    for clave, runtime, inicio, fin in ventanas:
        entrada = {"ventana": limpio(clave), "runtime": limpio(runtime)}
        lector = LECTORES.get(runtime)
        pasos = lector(ej, inicio, fin) if lector else None
        if pasos is None:
            entrada["pasos"], entrada["motivo"] = None, (SIN_FUENTE if lector else "runtime sin lector")
        else:
            entrada["pasos"] = [dict(p, herramienta=limpio(p["herramienta"])[:MAX_HERRAMIENTA])
                                if p.get("herramienta", DESCONOCIDA) != DESCONOCIDA else p for p in pasos]
            if not pasos:
                entrada["motivo"] = SIN_ENTRADAS
        out.append(entrada)
    if all(e["pasos"] is None for e in out):
        return None, f"{SIN_FUENTE} (" + ", ".join(sorted({e['runtime'] for e in out})) + ")"
    faltan = sum("motivo" in e for e in out)
    return out, (f"{faltan} de {len(out)} ventanas sin pasos legibles (ver el `motivo` de cada una)"
                 if faltan else None)


# ------------------------------------------------------------------ casos

def _hash(caso):
    sin = {k: v for k, v in caso.items() if k not in _FUERA_DEL_HASH}
    return hashlib.sha256(json.dumps(sin, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def leer_gold(ruta):
    """{case_id: entrada} de `gold.jsonl`; las líneas mal formadas se ignoran (no aprueban nada)."""
    gold = {}
    with open(ruta, "rb") as f:
        for n, linea in enumerate(f):
            e = _json(linea, f"gold.jsonl:{n + 1}")
            if isinstance(e, dict) and all(isinstance(e.get(k), str) and e.get(k)
                                           for k in ("case_id", "content_hash", "approved_by", "approved_at")):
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
            caso["content_hash"] = _hash(caso)
            e = aprobados.get(caso["case_id"])
            caso["validation"] = ({"status": "approved", "approved_by": _limpio(e["approved_by"], root),
                                   "approved_at": _limpio(e["approved_at"], root)}
                                  if e and e["content_hash"] == caso["content_hash"] else {"status": "pending"})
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
