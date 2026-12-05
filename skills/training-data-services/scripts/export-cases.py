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
  - `trayectoria`: PASOS y HERRAMIENTAS de la ventana medida de la tarea (`usage-state.json`,
    `<slug>/T-XX` y sus `-fixN`), leídos de la transcripción local del runtime de esa ventana. Nunca
    el texto de la conversación ni el razonamiento (`thinking`, `reasoning`): solo `rol`, `tipo` y el
    nombre de la herramienta. Sin ventana o sin fuente legible: `null` y `trayectoria_motivo`
    (degrada, nunca para el export).

Lectores por runtime (rutas de `usage-meter.py`, que es quien las conoce; no se duplican):
  - Claude Code: `~/.claude/projects/<cwd codificado>/**/*.jsonl`;
  - Codex: `$CODEX_HOME/sessions/AAAA/MM/DD/rollout-*.jsonl` cuyo `session_meta.cwd` es el proyecto;
  - OpenCode: `$XDG_DATA_HOME/opencode/opencode.db` (sqlite3 de la stdlib, SOLO lectura).
Nunca se sigue un enlace simbólico ni la `transcriptDir` que guarde el estado (ruta de un tercero).

Gold (opcional): `--gold gold.jsonl`, una línea `{case_id, content_hash, approved_by, approved_at}`
por caso aprobado. La escribe una PERSONA: este script nunca aprueba ni escribe ese fichero. Un caso
es `approved` solo si su `content_hash` ACTUAL coincide; si no (o sin entrada), `pending`.
`content_hash` = sha256 del caso canónico sin `content_hash` ni `validation`.

Determinista: dos ejecuciones sobre el mismo estado dan los mismos bytes (orden estable, claves
ordenadas, sin fecha de ejecución). Todo texto pasa por `agent-kits/shared/redact.py` (`redactar` y
`anonimizar`); sin él, exit 2 (fallo cerrado). El destino se crea en exclusiva: si existe, exit 1 y
no se toca.

Uso (exit 0 exportado · 1 el destino ya existe · 2 uso, sin `docs/roadmap/`, Gold ilegible o sin
`redact.py`):
  export-cases.py --out <casos.jsonl> [--project-root <dir>] [--gold <gold.jsonl>] [--iniciativa <slug>]
"""
import argparse
import getpass
import hashlib
import importlib.util
import json
import os
import re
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
_CARPETA_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}-([a-z0-9]+(?:-[a-z0-9]+)*)$")
_ARCHIVOS_RE = re.compile(r"^\s*-\s*\*\*Archivos\*\*\s*:\s*(.*)$", re.M)
_ASUNTO_RE = re.compile(r"^[^:()]*\((?P<slug>[a-z0-9]+(?:-[a-z0-9]+)*)\)!?\s*:")
_TAREA_RE = re.compile(r"\bT-([0-9]+)(?:\.\.T-([0-9]+))?\b")
_STAT_RE = re.compile(r"(\d+) (file|insertion|deletion)")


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


def _limpio(texto, root):
    """Redacta secretos y anonimiza rutas/usuario (fuente única: `redact.py`)."""
    red = _mod("redact.py")
    if red is None:
        raise SinRedaccion("no se encuentra agent-kits/shared/redact.py: no se exporta nada sin redactar")
    home = os.path.expanduser("~")
    try:
        usuario = getpass.getuser()
    except Exception:  # noqa: BLE001 — sin cuenta resoluble, se anonimizan raíz y home igualmente
        usuario = ""
    return red.anonimizar(red.redactar(texto), root, home, usuario)


def _es_enlace(ruta):
    try:
        return os.path.islink(ruta) or Path(ruta).is_junction()
    except (OSError, AttributeError):
        return os.path.islink(ruta)


# ------------------------------------------------------------------ ledger

def _iniciativas(root, solo=None):
    base = os.path.join(root, "docs", "roadmap")
    if not os.path.isdir(base):
        raise FileNotFoundError(f"no hay docs/roadmap/ en {base!r}")
    lint = _mod("ledger-lint.py")
    for nombre in sorted(os.listdir(base)):
        m = _CARPETA_RE.match(nombre)
        carpeta = os.path.join(base, nombre)
        ruta = os.path.join(carpeta, "tasks.md")
        if not m or (solo and m.group(1) != solo) or _es_enlace(carpeta) or _es_enlace(ruta) \
                or not os.path.isfile(ruta):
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
            gaps.append({"grado": fila["grado"].strip("*_` "), "gap": _limpio(fila["gap"], root)[:MAX_GAP],
                         "estado": estado})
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


# ------------------------------------------------------------------ trayectoria por runtime

def _ventanas(root, slug, tarea):
    """[(clave, runtime, inicio, fin)] de `usage-state.json` para la tarea y sus `-fixN`, por inicio."""
    meter = _mod("usage-meter.py")
    ruta = os.path.join(root, ".claude", "usage-state.json")
    if meter is None or _es_enlace(ruta) or not os.path.isfile(ruta):
        return []
    try:
        with open(ruta, encoding="utf-8") as f:
            estado = json.load(f)
    except (OSError, ValueError):
        return []
    patron = re.compile(rf"^{re.escape(slug)}/({re.escape(tarea)}(?:-fix[0-9]+)?)$")
    out = []
    for clave, marca in (estado.items() if isinstance(estado, dict) else ()):
        m = patron.match(clave)
        if not m or not isinstance(marca, dict):
            continue
        inicio, fin = meter._parse_iso(marca.get("inicio")), meter._parse_iso(marca.get("ultimoCierre"))
        if inicio and fin:
            out.append((m.group(1), marca.get("runtime") or "claude", inicio, fin))
    return sorted(out, key=lambda v: (v[2], v[0]))


_PASOS_FICHERO = {}


def _jsonl(ruta):
    with open(ruta, "rb") as f:
        for n, linea in enumerate(f):
            try:
                yield n, json.loads(linea)
            except ValueError:
                continue


def _pasos_de_fichero(ruta, rel, inicio, extraer):
    """[(ts, rel, n, k, paso)] de UN fichero JSONL, leído una sola vez por ejecución (memoizado por
    ruta). Un fichero cuya última escritura es anterior a `inicio` no puede tener pasos de la ventana
    y no se abre (las transcripciones de una máquina pesan gigas)."""
    try:
        if os.stat(ruta).st_mtime < inicio.timestamp():
            return []
    except OSError:
        return []
    clave = str(ruta)
    if clave not in _PASOS_FICHERO:
        meter = _mod("usage-meter.py")
        filas = []
        for n, reg in _jsonl(ruta):
            ts = meter._parse_iso(reg.get("timestamp")) if isinstance(reg, dict) \
                and isinstance(reg.get("timestamp"), str) else None
            if ts is not None:
                filas.extend((ts, rel, n, k, paso) for k, paso in enumerate(extraer(reg)))
        _PASOS_FICHERO[clave] = filas
    return _PASOS_FICHERO[clave]


def _en_ventana(filas, inicio, fin):
    return [f for f in filas if inicio <= f[0] <= fin]


def _paso(rol, tipo, herramienta=None):
    p = {"rol": rol, "tipo": tipo}
    if herramienta:
        p["herramienta"] = str(herramienta)[:80]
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


def leer_claude(root, inicio, fin):
    """Pasos de Claude Code en [inicio, fin], o None si la carpeta del proyecto no existe."""
    meter = _mod("usage-meter.py")
    home = meter._user_home()
    if home is None:
        return None
    base = home / ".claude" / "projects" / meter._encode_cwd(os.path.abspath(root))
    if _es_enlace(base) or not base.is_dir():
        return None
    filas = []
    for dirpath, dirnames, ficheros in os.walk(base, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if not _es_enlace(os.path.join(dirpath, d)))
        for nombre in sorted(ficheros):
            ruta = os.path.join(dirpath, nombre)
            if not nombre.endswith(".jsonl") or _es_enlace(ruta):
                continue
            rel = os.path.relpath(ruta, base).replace("\\", "/")
            filas.extend(_en_ventana(_pasos_de_fichero(ruta, rel, inicio, _pasos_claude), inicio, fin))
    return [f[-1] for f in sorted(filas, key=lambda f: f[:4])]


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


def _de_proyecto_codex(meter, ruta, proyecto):
    try:
        with open(ruta, "rb") as f:
            primero = json.loads(f.readline())
    except (OSError, ValueError):
        return False
    return isinstance(primero, dict) and primero.get("type") == "session_meta" \
        and meter._project_path((primero.get("payload") or {}).get("cwd")) == proyecto


def leer_codex(root, inicio, fin):
    meter = _mod("usage-meter.py")
    store = meter._native_store("codex")
    if store is None or _es_enlace(store) or not store.is_dir():
        return None
    proyecto = meter._project_path(os.path.abspath(root))
    filas = []
    for dia in meter._codex_days(store):
        if _es_enlace(dia):
            continue
        for ruta in sorted(dia.iterdir()):
            if ruta.suffix != ".jsonl" or _es_enlace(ruta) or not ruta.is_file() \
                    or not _de_proyecto_codex(meter, ruta, proyecto):
                continue
            rel = ruta.relative_to(store).as_posix()
            filas.extend(_en_ventana(_pasos_de_fichero(ruta, rel, inicio, _pasos_codex), inicio, fin))
    return [f[-1] for f in sorted(filas, key=lambda f: f[:4])]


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


def leer_opencode(root, inicio, fin):
    meter = _mod("usage-meter.py")
    store = meter._native_store("opencode")
    db = None if store is None else store / "opencode.db"
    if db is None or _es_enlace(store) or _es_enlace(db) or not db.is_file():
        return None
    pasos = []
    try:
        with closing(sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True, timeout=0.25)) as con:
            con.create_function("project_path", 1, meter._project_path)
            filas = con.execute("""
                SELECT m.type, m.data FROM session_v2 AS s JOIN session_message AS m ON m.session_id = s.id
                WHERE project_path(s.directory) = ?
                    AND json_extract(m.data, '$.time.created') BETWEEN ? AND ?
                ORDER BY json_extract(m.data, '$.time.created'), m.rowid
            """, (meter._project_path(os.path.abspath(root)), round(inicio.timestamp() * 1000),
                  round(fin.timestamp() * 1000))).fetchall()
    except sqlite3.Error:
        return None
    for tipo, data in filas:
        try:
            data = json.loads(data)
        except (TypeError, ValueError):
            continue
        pasos.extend(_pasos_opencode(tipo, data if isinstance(data, dict) else {}))
    return pasos


LECTORES = {"claude": leer_claude, "codex": leer_codex, "opencode": leer_opencode}


def _trayectoria(root, slug, tarea):
    ventanas = _ventanas(root, slug, tarea)
    if not ventanas:
        return None, "sin ventana medida en .claude/usage-state.json"
    out, ausentes = [], []
    for clave, runtime, inicio, fin in ventanas:
        lector = LECTORES.get(runtime)
        pasos = lector(root, inicio, fin) if lector else None
        if pasos is None:
            ausentes.append(runtime)
            continue
        out.append({"ventana": clave, "runtime": runtime, "pasos": pasos})
    if not out:
        return None, "transcripción no disponible en esta máquina (" + ", ".join(sorted(set(ausentes))) + ")"
    return out, None


# ------------------------------------------------------------------ casos

def _hash(caso):
    sin = {k: v for k, v in caso.items() if k not in ("content_hash", "validation")}
    return hashlib.sha256(json.dumps(sin, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def leer_gold(ruta):
    """{case_id: entrada} de `gold.jsonl`; las líneas mal formadas se ignoran (no aprueban nada)."""
    gold = {}
    with open(ruta, encoding="utf-8") as f:
        for linea in f:
            try:
                e = json.loads(linea)
            except ValueError:
                continue
            if isinstance(e, dict) and all(isinstance(e.get(k), str) and e.get(k)
                                           for k in ("case_id", "content_hash", "approved_by", "approved_at")):
                gold[e["case_id"]] = e
    return gold


def casos(root, gold=None, iniciativa=None):
    root = os.path.abspath(root)
    lint = _mod("ledger-lint.py")
    if lint is None or _mod("usage-meter.py") is None:
        raise FileNotFoundError("faltan ledger-lint.py o usage-meter.py en agent-kits/shared/")
    aprobados = leer_gold(gold) if gold else {}
    commits, diff_motivo = _commits_git(root)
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
            caso["trayectoria"], caso["trayectoria_motivo"] = _trayectoria(root, slug, t["id"])
            caso["content_hash"] = _hash(caso)
            e = aprobados.get(caso["case_id"])
            caso["validation"] = ({"status": "approved", "approved_by": _limpio(e["approved_by"], root),
                                   "approved_at": e["approved_at"]}
                                  if e and e["content_hash"] == caso["content_hash"] else {"status": "pending"})
            out.append(caso)
    return out


def exportar(root, out, gold=None, iniciativa=None):
    """Escribe el JSONL en `out` creado en EXCLUSIVA (FileExistsError si existe). Devuelve el resumen."""
    lista = casos(root, gold=gold, iniciativa=iniciativa)
    datos = "".join(json.dumps(c, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n"
                    for c in lista).encode("utf-8")
    with open(out, "xb") as f:
        f.write(datos)
    return {"casos": len(lista), "gold": sum(c["validation"]["status"] == "approved" for c in lista),
            "sin_trayectoria": sum(c["trayectoria"] is None for c in lista)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--out", required=True, help="fichero JSONL de salida (se crea; nunca se sobrescribe)")
    ap.add_argument("--project-root", default=".", help="raíz del proyecto (default: cwd)")
    ap.add_argument("--gold", help="gold.jsonl con las aprobaciones humanas (opcional)")
    ap.add_argument("--iniciativa", help="solo esta iniciativa (slug)")
    args = ap.parse_args(argv)
    if os.path.lexists(args.out):
        print(f"export-cases: el destino ya existe y no se sobrescribe: {ascii(args.out)}", file=sys.stderr)
        return 1
    if args.gold and not os.path.isfile(args.gold):
        print(f"export-cases: no se puede leer el fichero gold {ascii(args.gold)}", file=sys.stderr)
        return 2
    try:
        resumen = exportar(args.project_root, args.out, gold=args.gold, iniciativa=args.iniciativa)
    except FileExistsError:
        print(f"export-cases: el destino ya existe y no se sobrescribe: {ascii(args.out)}", file=sys.stderr)
        return 1
    except (SinRedaccion, FileNotFoundError, OSError, UnicodeDecodeError) as e:
        print(f"export-cases: {e}", file=sys.stderr)
        return 2
    print(json.dumps(dict(resumen, destino=os.path.basename(args.out)), ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
