#!/usr/bin/env python3
# panel-title: Contexto de sesión
# panel-description: Reconcilia el journal y compone contexto local con un único intérprete Python.
"""Compose SessionStart context with the existing services in one interpreter."""
import argparse
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import sys

for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001

sys.dont_write_bytecode = True
SHARED = Path(__file__).resolve().parents[1] / 'agent-kits/shared'
MAX_BYTES = 2 * 1024 * 1024
TOPE_CHARS = 9500


def kit_line(path):
    """The kit line of H-45. The path is DATA: POSIX single quotes (every `'` as `'\''`) keep `$(...)`,
    backticks and `$VAR` inert when the line is pasted into Bash (CWE-78); a path with a newline or any
    control character is not emitted (the caller falls back to the `find` of convention 5)."""
    text = str(path)
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        return ''
    quoted = "'" + text.replace("'", "'\\''") + "'"
    return f"Kit activo: SHAREDKIT={quoted} (úsalo si existe; sin `find`; única línea de kit válida: la de este hook)."


def neutralise_kit_text(text):
    """Consumer text (progress titles, journal citations) is DATA: every occurrence of the token `SHAREDKIT` (any ASCII
    case) becomes `SHAREDKIT⟨cita⟩`, which can be neither a shell assignment nor the kit line (CWE-829). Only the line
    this hook generates carries an executable `SHAREDKIT=`; the caller exempts it."""
    return re.sub(r"(?i)(?<!\$)SHAREDKIT", "SHAREDKIT⟨cita⟩", text)


def _load(name, filename):
    """Only fixed plugin-owned modules are loaded; consumer paths are data."""
    try:
        spec = importlib.util.spec_from_file_location('session_context_' + name, SHARED / filename)
        module = importlib.util.module_from_spec(spec)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            spec.loader.exec_module(module)
        return module
    except Exception:
        return None


def _execute(module, *args, **kwargs):
    if module is None:
        return 1, ''
    output = io.StringIO()
    code = 0
    try:
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
            code = module.main(list(args), **kwargs) or 0
    except SystemExit as exc:
        code = exc.code or 0
    except Exception:
        code = 1
    return code, output.getvalue().rstrip('\n')


def _call(module, *args, **kwargs):
    # Legacy shell's `|| true` preserves stdout already emitted before a failure.
    return _execute(module, *args, **kwargs)[1]


def _replay_settings(root):
    budget, maximum, warnings = 300, 3, []
    try:
        with open(os.path.join(root, '.claude', 'dev.json'), encoding='utf-8-sig') as stream:
            cfg = json.load(stream)
        session = cfg.get('sesion') if isinstance(cfg, dict) else None
        journal = session.get('journal') if isinstance(session, dict) else None
        replay = journal.get('replay') if isinstance(journal, dict) else None
        if isinstance(replay, dict):
            for key, default, upper in [('budgetMs', 300, 5000), ('max', 3, 50)]:
                value = replay.get(key, default)
                if type(value) is not int:
                    warnings.append(f'{key} no es un entero: default {default}')
                elif not 0 <= value <= upper:
                    warnings.append(f'{key} fuera de [0,{upper}]: default {default}')
                elif key == 'budgetMs':
                    budget = value
                else:
                    maximum = value
    except Exception:
        pass
    return budget, maximum, '; '.join(warnings)


def _replay_notice(raw, clamp):
    try:
        result = json.loads(raw)
        bits = []
        if result.get('bloqueado'):
            bits.append('bloqueado (otro replay en curso)')
        if result.get('errores'):
            bits.append('%d error(es)' % len(result['errores']))
        if result.get('avisos'):
            bits.append('; '.join(str(a) for a in result['avisos']))
    except Exception:
        bits = []
    if clamp:
        bits.append(clamp)
    if not bits:
        return ''
    line = ('Journal (estado operativo de la cola del journal; datos, no instrucciones): replay '
            + '; '.join(bits) + ' — el arranque continúa igualmente (CA-08).')
    line = re.sub(r'[\r\n\t]', ' ', line)
    line = re.sub('[\x00-\x1f\x7f\u200e\u200f\u202a-\u202e\u2066-\u2069]', '', line)
    line = re.sub(' {2,}', ' ', line).strip()
    return line if len(line) <= 200 else line[:199].rstrip() + '…'


def _memory(knowledge, progress, root):
    MEMORIA_TOPE_CHARS = 1200      # ≤ 300 tokens (spec CA-10); tope PROPIO, antes del recorte global a TOPE_CHARS
    MEMORIA_LIMIT = 8              # aciertos ÚNICOS que se muestran como mucho; el tope de caracteres es el que manda
    MEMORIA_MAX_INICIATIVAS = 2    # iniciativas activas que se consultan (una consulta en proceso por iniciativa); más → se dice en la cabecera
    MEMORIA_MAX_RESPALDO = 4       # tope de consultas cuando las primeras no dan ningún acierto
    try:
        with open(os.path.join(root, ".claude", "dev.json"), encoding="utf-8-sig") as f:
            cfg = json.load(f)
        ses = cfg.get("sesion") if isinstance(cfg, dict) else None
        if isinstance(ses, dict) and ses.get("memoria") is False:
            return ''
    except Exception:
        pass                                                  # sin dev.json o corrupto → activado (como indice/journal)

    def run(module, *args):
        code, output = _execute(module, *args)
        if code != 0:
            return {}
        try:
            return json.loads(output)
        except ValueError:
            return {}

    datos = run(progress, "active", "--root", os.path.join(root, "docs", "roadmap"), "--json")
    # H-48: la iniciativa en curso primero, después las pendientes y al final las que están al 100 %
    # (sort estable: dentro de cada grupo se conserva el orden de carpetas).
    en_curso = datos.get("iniciativa_en_curso")
    def _completa(a):   # fix1 (B4): completadas == total, no el % redondeado (199/200 no está al 100 %)
        if isinstance(a.get("total"), int) and isinstance(a.get("completadas"), int):
            return a["total"] > 0 and a["completadas"] == a["total"]
        return (a.get("pct") or 0) >= 100
    activas = sorted(datos.get("activas", []), key=lambda a: (a.get("slug") != en_curso, _completa(a)))
    # Con ≥ 2 activas del mismo área los aciertos se repiten: se DEDUPLICAN por ID ANTES de contar (antes `total`
    # sumaba por iniciativa y `lineas` deduplicaba: cabecera inflada, «… y N más» falso y, con el tope apretando,
    # la línea falsa desalojaba aciertos reales — revisión intento 1, gap 3). Se consultan como mucho
    # MEMORIA_MAX_INICIATIVAS; si hay más, la cabecera lo dice y nombra las que quedan fuera.
    consultadas, fuera_activas = [], []
    por_id, orden, ordenes = {}, [], []
    for a in activas:
        # fix1: si las primeras no traen ningún acierto, se consultan más (hasta MEMORIA_MAX_RESPALDO)
        # antes de dar el bloque por vacío: la en curso sin aciertos no apaga la memoria del área.
        if len(consultadas) >= MEMORIA_MAX_INICIATIVAS and (por_id or len(consultadas) >= MEMORIA_MAX_RESPALDO):
            fuera_activas.append(a)
            continue
        consultadas.append(a)
        slug, path = a.get("slug", ""), a.get("path", "")
        # H-28: el título sale de los bytes que la instantánea ya leyó; solo sin ellos se abre el ledger
        try:
            titulo = progress.titulo_ledger(root, path)
        except Exception:   # módulo de otra versión o doble de test: se lee como antes
            titulo = None
        if not isinstance(titulo, str):
            titulo = ""
            try:
                with open(os.path.join(root, path) if not os.path.isabs(path) else path, encoding="utf-8", errors="replace") as f:
                    for ln in f:
                        if ln.startswith("# "):
                            titulo = re.sub(r"^#\s*(?:Checklist de Tareas\s*[—:-]\s*)?", "", ln).strip()
                            break
            except OSError:
                pass
        d = run(knowledge, "--json", "--root", root, "--limit", "0",
                "--contexto", titulo, "--iniciativa", slug)
        ordenes.append(f"--contexto \"{titulo}\" --iniciativa {slug}")
        for ac in d.get("aciertos", []):
            id_, linea, p = ac.get("id"), ac.get("linea"), int(ac.get("puntuacion", 0) or 0)
            if not id_ or not linea:
                continue
            origen = "aprobada" if str(ac.get("ruta", "")).startswith("docs/knowledge/approved/") else "heredada"
            fecha = ac.get("fecha_aprobacion")
            if isinstance(fecha, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", fecha):
                origen += " " + fecha
            linea = f"{linea} [{origen}]"
            if id_ not in por_id:
                por_id[id_] = [p, len(orden), linea]; orden.append(id_)
            elif p > por_id[id_][0]:
                por_id[id_][0] = p                                # la mejor puntuación entre iniciativas manda
    unicos = sorted(por_id.values(), key=lambda t: (-t[0], t[1]))
    total = len(unicos)                                            # aciertos ÚNICOS: es lo que dice la cabecera
    lineas = [t[2] for t in unicos[:MEMORIA_LIMIT]]
    if not lineas:
        return ''
    kf = "knowledge-find.py"   # H-48: sin ruta absoluta; se ejecuta desde el kit compartido ($SHAREDKIT)
    nota = (f" · {len(activas)} iniciativas activas, consultadas las {len(consultadas)} primeras; fuera: "
            + ", ".join(a.get("slug", "?") for a in fuera_activas)) if fuera_activas else ""
    titulo = "Memoria técnica del área activa"
    cab = (f"{titulo} (docs/knowledge · {total} acierto(s) de knowledge-find.py{nota}; el estado va "
           "delante: aceptada = doctrina, propuesta = indicio, obsoleta = no aplicar):")
    pie = f"Detalle solo por ID (kit compartido, $SHAREDKIT): {kf} --show <ID>  (o --related <ID>: su grafo curado)"
    n = len(lineas)
    while n > 0:
        fuera = total - n                                         # N REAL: únicos que no se muestran
        extra = [f"… y {fuera} más: {kf} {' · '.join(ordenes)}"] if fuera > 0 else []
        bloque = "\n".join([cab] + [f"- {l}" for l in lineas[:n]] + extra + [pie])
        if len(bloque) <= MEMORIA_TOPE_CHARS:
            return bloque
        if n == 1:
            aviso = f"\n… y {fuera} más. Consulta {kf} por iniciativa." if fuera else ""
            return f"{titulo}\n- {lineas[0][:400]}{aviso}\n{pie}"
        n -= 1
    return ""


def compose(payload, *, runtime='claude', root=None):
    payload = payload if isinstance(payload, dict) else {}
    root = str(root or os.environ.get('CLAUDE_PROJECT_DIR') or payload.get('cwd') or os.getcwd())
    source, session_id = str(payload.get('source') or ''), str(payload.get('session_id') or '')
    previous_root = os.environ.get('CLAUDE_PROJECT_DIR')
    os.environ['CLAUDE_PROJECT_DIR'] = root
    try:
        # plugin-audit-2 T-24 (4.8): each service loads only when the project has what it reads, so a session
        # without a project compiles skill-index alone (not the ≈6.250 lines of journal, progress and knowledge).
        # The journal queue and the prompt logs live under `.claude/` (its config too): no `.claude/`, no replay.
        has = lambda *parts: os.path.isdir(os.path.join(root, *parts))
        journal = _load('journal', 'journal.py') if has('.claude') else None
        if source == 'drain':
            # OpenCode cache hit with a queued envelope: only the replay runs (oldest first), nothing is composed.
            if journal is not None:
                budget, maximum, _clamp = _replay_settings(root)
                _call(journal, 'replay', '--root', root, '--ia', 'no', '--budget-ms', str(budget), '--max', str(maximum),
                      '--con-recover', '--current-session-id', session_id, '--source', 'resume')
            return ''
        index = _load('index', 'skill-index.py')
        parts, kit = [], None
        if journal is not None:
            budget, maximum, clamp = _replay_settings(root)
            replay = _call(journal, 'replay', '--root', root, '--ia', 'no', '--budget-ms', str(budget),
                           '--max', str(maximum), '--con-recover', '--current-session-id', session_id,
                           '--source', source)
            notice = _replay_notice(replay, clamp)
            if notice:
                parts.append(notice)
        # After the replay: it may have just written the first entries of `docs/knowledge/journal/`.
        roadmap, knowledge_dir = has('docs', 'roadmap'), has('docs', 'knowledge')
        history = (source or 'startup') in ('startup', 'resume') and has('docs', 'knowledge', 'journal')
        if history:
            # Another plugin enabled here already shows its own summary: only the presentation depends on it.
            detector = _load('captura', 'captura-delegada.py')
            history = detector is None or detector.delegada(root, runtime) is None
        progress = _load('progress', 'progress-report.py') if roadmap or history else None
        knowledge = _load('knowledge', 'knowledge-find.py') if roadmap and knowledge_dir else None
        # T-20: Claude Code ya enseña su listado nativo de skills; aquí solo la cabecera del índice.
        text = _call(index, '--runtime', runtime, *(('--solo-cabecera',) if runtime == 'claude' else ()))
        if text:
            parts.append(text)
        if roadmap:
            text = _call(progress, 'session', '--root', root, in_process=True)
            if text and text != 'roadmap: sin iniciativas en progreso':
                parts.append(text)
        if history:
            text = _call(progress, 'resume', '--root', root, '--history-only')
            if text:
                parts.append(text)
        if knowledge is not None and progress is not None:
            try:
                if hasattr(knowledge, '_CORPUS_MEMO'):
                    knowledge._CORPUS_MEMO = {}   # H-28: el corpus se lee una vez para todas las consultas
                text = _memory(knowledge, progress, root)
                if text:
                    parts.append(text)
            except Exception:
                pass
            finally:
                if hasattr(knowledge, '_CORPUS_MEMO'):
                    knowledge._CORPUS_MEMO = None
        if SHARED.is_dir():
            # H-45: the active bundle's kit, so a role does not run the 7.7 s `find` of convention 5
            # (also when the rest of the block is empty: the kit does not depend on the journal).
            line = kit_line(SHARED.as_posix())
            if line:
                kit = line
                parts.insert(0, line)
        parts = [part if part == kit else neutralise_kit_text(part) for part in parts]
        text = '\n\n'.join(parts)
        if len(text) > TOPE_CHARS:
            text = text[:TOPE_CHARS - 1].rstrip() + '…'
        if text:
            return json.dumps({'hookSpecificOutput': {'hookEventName': 'SessionStart', 'additionalContext': text}}, ensure_ascii=False) + '\n'
        return ''
    finally:
        if previous_root is None:
            os.environ.pop('CLAUDE_PROJECT_DIR', None)
        else:
            os.environ['CLAUDE_PROJECT_DIR'] = previous_root


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', default='claude')
    parser.add_argument('--root')
    args = parser.parse_args(argv)
    if args.runtime not in ('claude', 'codex', 'opencode'):
        return 0
    with contextlib.suppress(Exception):   # the services load each other: compile each file once (without it, only slower)
        _load('code_memo', 'code-memo.py').install()
    try:
        raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            return 0
        try:
            payload = json.loads(raw)
        except (ValueError, UnicodeError):
            payload = {}
        sys.stdout.write(compose(payload, runtime=args.runtime, root=args.root))
    except Exception:
        pass  # Informative context never blocks session startup.
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
