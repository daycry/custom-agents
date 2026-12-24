#!/usr/bin/env python3
"""Tests de la codificación de la consola en las dos direcciones (windows-console T-01/T-04/T-05).

Bug reportado por el usuario el 2026-09-03: `python scripts/release.py 1.16.0` en PowerShell reventaba
porque `lint_plugin.py`, lanzado por `release.py` con `capture_output=True` (stdout a un PIPE, sin la
API de consola de Windows), caía al ANSI codepage del locale — `cp1252` — y `print(f"⚠️  {w}")` lanzaba
`UnicodeEncodeError`. Reproducible en cualquier SO con `PYTHONIOENCODING=cp1252`.

Las DOS mitades de la regla (docs/CONVENTIONS.md regla 8, GOT-005):
  1. **Lado propio** — todo script del plugin que ESCRIBA símbolos o LEA de `sys.stdin` reconfigura
     `sys.stdin`/`stdout`/`stderr` a UTF-8 con `errors="replace"` **al arrancar**, con el snippet
     replicado LITERAL (son standalone: el paquete portable los copia sueltos y los agentes los
     invocan con `python3 <ruta>`, sin `PYTHONPATH`). `stdin` entra desde T-04: el guardrail del
     implementer leía el payload del hook con el codec del locale y su `except` convertía el
     `UnicodeDecodeError` en un ALLOW silencioso. Y desde T-05 el criterio MIRA quién lee: el lado
     que lee no depende del fuente sino del payload, así que un `.py` ASCII puro entra igual —
     `pick_asset.py` era la 28.ª pieza, hacía `json.load(sys.stdin)` y no la veía nadie.
  2. **Lado padre** — todo `.py` del plugin que capture un subproceso en modo TEXTO fija
     `encoding="utf-8", errors="replace"`: los hijos escriben UTF-8 siempre, así que decodificarlos
     con el codec del locale revienta al padre justo donde antes daba su veredicto.

El criterio de qué ficheros entran (`es_pieza`, `exige_snippet`) y las comprobaciones estructurales
(`snippet_al_arrancar`, `lee_stdin`, `subprocess_sin_encoding`) son el MISMO TEXTO que en
`scripts/lint_plugin.py`, y dos tests lo comprueban: uno compara los bloques byte a byte y otro
compara los VEREDICTOS del linter y de la suite sobre árboles reales. Única diferencia deliberada, y
está dicha en CONVENTIONS 8: el linter mira el DISCO (tiene que funcionar sobre un plugin
desempaquetado, sin git) y esta suite mira `git ls-files`. Por eso la comparación de veredictos solo
mira lo VERSIONADO (T-05): si no, un `.py` sin `git add` en el árbol de trabajo del desarrollador
ponía roja la suite acusando al criterio de haber divergido.

Ejecutar: python3 -m pytest -q tests/test_console_encoding.py
"""
import ast
import json
import os
import re
import shutil
import subprocess
import sys

import pytest

# T-23 fix5: el plazo de pared de 1,3 s del almacén de actividad lo inyecta la suite (los subprocesos lo heredan);
# el fichero corre en el paso paralelo, no entero en serie.
@pytest.fixture(autouse=True)
def _plazos_inyectados(monkeypatch):
    monkeypatch.setenv('CUSTOM_AGENTS_ACTIVITY_DEADLINE_SCALE', '20')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# --8<-- criterio de consola COMPARTIDO (windows-console T-04/T-05) — REPLICADO LITERAL en
# scripts/lint_plugin.py y en tests/test_console_encoding.py. No lo edites en uno solo:
# `test_linter_y_suite_replican_el_mismo_bloque` compara los dos textos byte a byte, y
# `test_linter_y_suite_dan_el_mismo_veredicto` compara sus veredictos sobre árboles reales.
# Se replica (en vez de importarse) por el mismo contrato que el snippet: los scripts del plugin
# son standalone y el paquete portable los copia sueltos, sin PYTHONPATH ni módulo común.
CONSOLE_MARK = 'reconfigure(encoding="utf-8", errors="replace")'


def es_pieza(rel, root=None):
    """¿`rel` es una pieza del plugin a la que aplican las reglas de consola (CONVENTIONS 8)?

    Fuera del criterio, y solo esto:
      - las suites: basename que empieza por `test_` (no imprimen a la consola de nadie);
      - cualquier ruta con un segmento de directorio `fixtures`: es código del proyecto CONSUMIDOR
        simulado (lo que ejecutan los evals), no una pieza nuestra, y su salida no es nuestra;
      - el comprobador vendorizado, solo si coincide con el SHA-256 LF de su ficha.
    """
    partes = rel.replace("\\", "/").split("/")
    if partes == ["agent-kits", "shared", "redact_comprobador.py"]:
        import hashlib
        from pathlib import Path

        base = Path(root) if root is not None else Path(__file__).resolve().parents[1]
        copia = base.joinpath(*partes)
        try:
            ficha = copia.parent / "fixtures" / "redaction-server-copy.json"
            esperado = json.loads(ficha.read_text(encoding="utf-8"))["sha256"]
            contenido = copia.read_bytes().replace(b"\r\n", b"\n")
        except (OSError, ValueError, KeyError, TypeError):
            return True
        return hashlib.sha256(contenido).hexdigest() != esperado
    return not partes[-1].startswith("test_") and "fixtures" not in partes[:-1]


def _es_reconfigure(nodo):
    """¿`nodo` es la llamada `<stream>.reconfigure(encoding="utf-8", errors="replace")` del snippet?

    Se mira el NODO, no el texto: así una mención en un docstring o en un comentario no cuenta.
    """
    if not (isinstance(nodo, ast.Call) and isinstance(nodo.func, ast.Attribute)
            and nodo.func.attr == "reconfigure"):
        return False
    kws = {k.arg: k.value for k in nodo.keywords}
    return all(isinstance(kws.get(a), ast.Constant) and kws[a].value == v
               for a, v in (("encoding", "utf-8"), ("errors", "replace")))


def _previo_admitido(nodo):
    """Sentencias de módulo que pueden ir ANTES del snippet: no leen ni escriben en los streams."""
    if isinstance(nodo, (ast.Import, ast.ImportFrom)):     # incluye `from __future__ import …`
        return True
    return (isinstance(nodo, ast.Expr) and isinstance(nodo.value, ast.Constant)
            and isinstance(nodo.value.value, str))        # docstring del módulo


def snippet_al_arrancar(src):
    """¿El snippet de CONVENTIONS 8 protege de verdad a este fichero? (True/False/None)

    ESTRUCTURAL con `ast`, no `grep` de subcadena: medido (T-04) que la marca dentro de `main()` con
    un `print` de símbolos a nivel de módulo antes, o citada solo en un docstring, daba 0 avisos y el
    script reventaba igual bajo cp1252. Exige las dos cosas:
      (a) la llamada a `reconfigure` está en una sentencia de NIVEL DE MÓDULO (no dentro de un `def`
          ni de una `class`: ahí no protege el arranque), y
      (b) esa sentencia va antes de cualquier otra sentencia de módulo que no sea el docstring o un
          `import`/`from … import` — es decir, antes del primer `print` o del primer `stdin.read()`.
    `None` = el fichero no es Python parseable: ni se afirma ni se niega (no se opina a ciegas).
    """
    try:
        arbol = ast.parse(src)
    except (SyntaxError, ValueError):
        return None
    for i, nodo in enumerate(arbol.body):
        if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        if any(_es_reconfigure(n) for n in ast.walk(nodo)):
            return all(_previo_admitido(p) for p in arbol.body[:i])
    return False


def _sys_alias(arbol):
    """Nombres con los que este módulo nombra a `sys` y a `sys.stdin` (`import sys as s`,
    `from sys import stdin as entrada`)."""
    alias, directos = {"sys"}, set()
    for n in ast.walk(arbol):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name == "sys":
                    alias.add(a.asname or "sys")
        elif isinstance(n, ast.ImportFrom) and n.module == "sys":
            for a in n.names:
                if a.name == "stdin":
                    directos.add(a.asname or "stdin")
    return alias, directos


def lee_stdin(src):
    """¿Este fichero USA `sys.stdin`? El lado que LEE no depende de su fuente, sino del PAYLOAD.

    Un `.py` 100 % ASCII revienta igual: `json.load(sys.stdin)` decodifica con el codec del locale, y
    el JSON de una release de GitHub trae emojis en `body` (🐛 = `F0 9F 90 9B`, con el byte `0x90`, y
    👍 con `0x8D`; ninguno existe en cp1252). Medido en `agent-kits/nemesis/tools/pick_asset.py`, que
    era la 28.ª pieza versionada y quedaba invisible para el criterio del lado que ESCRIBE.
    Con `ast`, no con `grep`: una mención en un comentario o dentro de una cadena no cuenta. El propio
    snippet nombra `sys.stdin`, así que queda fuera SOLO el `iter` de su `for` — si no, todo fichero
    con snippet «leería» stdin y el criterio se volvería circular. Excluir la sentencia entera sería
    peor que circular: apagaría la detección en todo el cuerpo de la función que alojase el snippet.
    """
    if isinstance(src, str) and src.isascii() and not any(s in src for s in ("stdin", "input", "FileInput")):
        return False
    try:
        arbol = ast.parse(src)
    except (SyntaxError, ValueError):
        return False
    alias, directos = _sys_alias(arbol)
    del_snippet = set()
    for n in ast.walk(arbol):
        # SOLO el `sys.stdin` que el propio snippet nombra en su `iter`: excluir la sentencia entera
        # (o peor, cualquier ancestro que la contenga) apagaba la detección en todo el cuerpo de la
        # función donde estuviera el snippet — justo el anti-patrón «snippet dentro de `main()`» que
        # el linter existe para cazar. Medido en la revisión, intento 3.
        if isinstance(n, ast.For) and any(_es_reconfigure(c) for c in ast.walk(n)):
            del_snippet.update(id(x) for x in ast.walk(n.iter))
    for n in ast.walk(arbol):
        if id(n) in del_snippet:
            continue
        if (isinstance(n, ast.Attribute) and n.attr == "stdin"
                and isinstance(n.value, ast.Name) and n.value.id in alias):
            return True
        if isinstance(n, ast.Name) and n.id in directos:
            return True
        # `input()` y `fileinput.input()` leen del mismo stdin y con el mismo codec del locale.
        if isinstance(n, ast.Call):
            f = n.func
            if isinstance(f, ast.Name) and f.id == "input":
                return True
            if (isinstance(f, ast.Attribute) and f.attr in ("input", "FileInput")
                    and isinstance(f.value, ast.Name) and f.value.id == "fileinput"):
                return True
    return False


def exige_snippet(data, src):
    """¿Esta pieza TIENE que llevar el snippet? Dos motivos independientes, no uno:

      (a) su FUENTE trae caracteres no ASCII — los imprime, y en cp1252 el primer `print` revienta
          con `UnicodeEncodeError`;
      (b) LEE de `sys.stdin` — el payload puede traerlos aunque el fuente sea ASCII puro, y entonces
          revienta con `UnicodeDecodeError`.
    `data` son los bytes del fichero y `src` su texto. El `or` corta a la izquierda: solo se parsea
    (b) cuando (a) no ha decidido ya.
    """
    return any(b > 127 for b in data) or lee_stdin(src)


def _kw(nodo, nombre):
    for k in nodo.keywords:
        if k.arg == nombre:
            return k
    return None


def _kw_verdadero(k):
    return k is not None and not (isinstance(k.value, ast.Constant) and k.value.value in (False, None))


SUBPROCESS_FUNCS = {"run", "Popen", "check_output", "check_call", "call", "getoutput", "getstatusoutput"}


def subprocess_sin_encoding(src):
    """Líneas con una llamada a `subprocess` en modo TEXTO y SIN `encoding=` (el lado PADRE, T-04).

    Desde T-01 los hijos escriben UTF-8 SIEMPRE; un padre que los decodifique con el codec del
    locale (`text=True` a secas) revienta con `UnicodeDecodeError` en una consola cp1252 — justo
    donde antes daba su veredicto. `capture_output=True` a solas NO entra: devuelve bytes y no
    decodifica nada. Lo que enciende el modo texto es `text=` / `universal_newlines=` / `errors=`.
    Se reconoce la llamada por el nombre (`subprocess.run`, alias de import, `from subprocess import
    run`) y también por llevar `capture_output=`, que solo existe en `subprocess.run` — así entra el
    invocador indirecto (`runner(cmd, capture_output=True, text=True, …)` de `evals/run.py`).
    `[]` si el fichero no es Python parseable.
    """
    # Python normaliza los identificadores. Mantener el análisis completo si
    # una grafía compatible podría convertirse en un nombre conocido.
    if isinstance(src, str) and "subprocess" not in src and "capture_output" not in src:
        import unicodedata
        if unicodedata.is_normalized("NFKC", src):
            return []
    try:
        arbol = ast.parse(src)
    except (SyntaxError, ValueError):
        return []
    alias = {"subprocess"}
    directos = set()
    llamadas = []
    for n in ast.walk(arbol):
        if isinstance(n, ast.Call):
            llamadas.append(n)
        elif isinstance(n, ast.Import):
            for a in n.names:
                if a.name == "subprocess":
                    alias.add(a.asname or "subprocess")
        elif isinstance(n, ast.ImportFrom) and n.module == "subprocess":
            for a in n.names:
                directos.add(a.asname or a.name)
    # Un alias puede importarse después de definir la función que lo usa.
    fuera = []
    for n in llamadas:
        f = n.func
        es = ((isinstance(f, ast.Attribute) and f.attr in SUBPROCESS_FUNCS
               and isinstance(f.value, ast.Name) and f.value.id in alias)
              or (isinstance(f, ast.Name) and f.id in directos)
              or _kw(n, "capture_output") is not None)
        if not es:
            continue
        texto = (_kw_verdadero(_kw(n, "text")) or _kw_verdadero(_kw(n, "universal_newlines"))
                 or _kw(n, "errors") is not None
                 or (isinstance(f, ast.Attribute) and f.attr in ("getoutput", "getstatusoutput")))
        if texto and _kw(n, "encoding") is None:
            fuera.append(n.lineno)
    return sorted(set(fuera))
# --8<-- fin del criterio de consola COMPARTIDO


# Codificaciones que reproducen el entorno del bug (cp1252 = Windows español; ascii = el caso extremo).
ENCODINGS = ("cp1252", "ascii")


# --------------------------------------------------------------- descubrimiento (mismo criterio)

def versionados(root):
    """Los `.py` VERSIONADOS que son piezas del plugin (`es_pieza`), o `None` si no hay git.

    `-c core.quotepath=false` + `-z`: con el default (`core.quotepath=true`) git CITA las rutas no
    ASCII (`"scripts/a\\303\\261o.py"`) y nunca escapa los espacios, así que el
    `sorted(salida.split())` de antes perdía ficheros EN SILENCIO — medido (T-04) en un repo de
    prueba con `scripts/año.py` y `scripts/mi script.py`: descubiertos `[]`, suite verde.
    """
    r = subprocess.run(["git", "-c", "core.quotepath=false", "ls-files", "-z", "*.py"],
                       cwd=root, capture_output=True)
    if r.returncode != 0:
        return None
    rels = [x for x in r.stdout.decode("utf-8", "replace").split("\0") if x]
    return sorted(rel for rel in rels if es_pieza(rel, root))


def _no_ascii(path):
    with open(path, "rb") as f:
        return any(b > 127 for b in f.read())


def descubrir():
    """Las piezas versionadas que TIENEN que llevar el snippet, según `exige_snippet`.

    Dos motivos, no uno (T-05): escribir símbolos **o** leer de `sys.stdin`. El segundo no se ve en el
    fuente —`agent-kits/nemesis/tools/pick_asset.py` es ASCII pura y hacía `json.load(sys.stdin)`—,
    así que con el criterio de T-04 (solo no-ASCII en el fuente) quedaba invisible para el linter y
    para esta suite: 27 de las 28 piezas llevaban el snippet y la que faltaba era justo un lector.
    """
    rels = versionados(ROOT)
    if rels is None:
        pytest.skip("no es un checkout git: no se puede descubrir la lista de scripts")
    out = []
    for rel in rels:
        p = os.path.join(ROOT, rel)
        if not os.path.isfile(p):
            continue
        with open(p, "rb") as f:
            data = f.read()
        if exige_snippet(data, data.decode("utf-8", "replace")):
            out.append(rel)
    return out


SCRIPTS = descubrir()

# Piezas que llevan el snippet por LEER `stdin` y cuyo veredicto es ASCII legítimo. Se NOMBRAN una a
# una, con su motivo, en vez de dejar que un `skip` genérico las tape: la ausencia de símbolos en la
# salida es justo la degradación que `test_la_salida_sigue_siendo_utf8_no_interrogantes` vigila, así
# que la excepción tiene que ser explícita y estar medida (T-05). Ojo: mirar el fuente NO sirve para
# decidir esto — el propio comentario del snippet trae `í` y `—`, así que toda pieza con snippet tiene
# no-ASCII en el fuente. `test_los_exentos_de_simbolos_lo_estan_por_medicion` comprueba que la
# exención sigue siendo cierta ejecutando el modo declarado.
SIN_SIMBOLOS_EN_LA_SALIDA = {
    'skills/plugin-panel/scripts/console_service.py':
        'module without CLI or stdout output; localized messages travel as explicitly UTF-8 HTTP JSON',
    'agent-kits/shared/integration-route.py':
        'project metadata CLI: JSON uses ensure_ascii=True; declared status never executes an adapter',
    'agent-kits/shared/agent-activity-store.py':
        'hook informativo: consume JSON UTF-8 y persiste metadatos, nunca emite contexto ni salida',
    'agent-kits/shared/commit-selection.py':
        'validate consume JSON UTF-8 y emite un veredicto JSON ASCII con ensure_ascii=True',
    'agent-kits/shared/plan-review-open.py':
        'lee el sobre UTF-8, devuelve sólo versión/hashes/estado ASCII y nunca concede aprobación',
    'agent-kits/shared/diagnostic-report.py': 'sin `__main__`: contrato puro de proyección, no imprime al arrancar',
    "agent-kits/shared/knowledge-local.py": "sin `__main__`: módulo de lectura local, no imprime al arrancar",
    "agent-kits/shared/knowledge-taxonomy-local.py": "sin `__main__`: módulo de taxonomía local, no imprime al arrancar",
    "agent-kits/shared/knowledge-curation-rules.py":
        "sin `__main__`: reglas puras compartidas, no imprimen al arrancar",
    "agent-kits/shared/journal-capture.py":
        "valid SessionEnd payloads persist an envelope without emitting context; limit warnings are ASCII",
    "agent-kits/shared/journal-prompt.py":
        "UserPromptSubmit (T-14): persists the turn and never prints (its stdout would become context)",
    "agent-kits/nemesis/tools/pick_asset.py":
        "su veredicto es una URL (ASCII) o un exit 2 mudo; entra en SCRIPTS por leer el JSON de stdin",
    # session-end-durable-capture T-01/T-02: módulos SIN `__main__` (los consume `journal.py` por
    # `importlib`, no tienen CLI propia) — arrancados sin argumentos no imprimen nada, ni ASCII ni
    # símbolos; entran en SCRIPTS porque su docstring/comentarios tienen no-ASCII (í, ó, «»).
    "agent-kits/shared/captura-delegada.py": "sin `__main__`: al arrancar no ejecuta nada ni imprime nada",
    "agent-kits/shared/outbox.py": "sin `__main__`: al arrancar no ejecuta nada ni imprime nada",
    "agent-kits/shared/redact.py": "sin `__main__`: al arrancar no ejecuta nada ni imprime nada",
    # session-end-durable-capture T-07: mide `journal.py capture-end` e imprime percentiles
    # (`p50`/`p95`/`p99`/`iterations`/`mean_ms`/`max_ms`, todo ASCII); entra en SCRIPTS porque su
    # docstring/comentarios en español tienen no-ASCII (í, ó).
    "scripts/bench-session-end.py":
        "su salida (texto y --json) es un informe de percentiles con claves/etiquetas en ingles, ASCII puro",
    # knowledge-services T-02 (gap 28): sin `docs/knowledge/approved/` en el workspace de prueba,
    # `build_index` no encuentra carpetas ni entradas -> "knowledge-index: 0 entrada(s), sin
    # errores" es ASCII puro; entra en SCRIPTS por su docstring/comentarios con acentos (ídice,
    # canónica). Los mensajes de error SI llevan acentos (p. ej. "no es válido"), pero forzarlos
    # exigiría montar un fixture de `approved/` con una entrada invalida solo para este test.
    "agent-kits/shared/knowledge-index.py":
        "sin `approved/` en el workspace de prueba, el veredicto por defecto es ASCII puro",
    # knowledge-services T-07: sin `__main__` (lo carga `knowledge-sync.py` por `importlib`, no
    # tiene CLI propia); arrancado sin argumentos no imprime nada.
    "skills/knowledge-services/backends/__init__.py": "sin `__main__`: al arrancar no ejecuta nada ni imprime nada",
    # panel-redesign T-17/T-23: proyecciones puras del panel (`cartera`, `plan`, `tarea`), sin `__main__`
    # (las carga `serve_panel.py` / `build_panel.py` por `importlib`); arrancado no imprime nada.
    "skills/plugin-panel/scripts/panel_attention.py": "sin `__main__`: reglas puras que importa panel_data, no imprime nada",
    "skills/plugin-panel/scripts/panel_data.py": "sin `__main__`: al arrancar no ejecuta nada ni imprime nada",
}
SCRIPTS_CON_SIMBOLOS = [rel for rel in SCRIPTS if rel not in SIN_SIMBOLOS_EN_LA_SALIDA]

# Todas las piezas versionadas (con símbolos o sin ellos): el lado PADRE aplica a todas.
PIEZAS = versionados(ROOT) or []


# --------------------------------------------------------------- modos de arranque (los que SÍ imprimen)

# rel -> lista de modos. Cada modo: (etiqueta, args(taller) -> lista, exits permitidos, stdin|None).
# `--help` no sirve como modo salvo que imprima no-ASCII: lo que se prueba es la RUTA REAL de impresión.
# Los exits permitidos son los VEREDICTOS legítimos del script; un traceback se caza aparte (stderr).
def _sin_debounce(w, carpeta):
    """SubagentStop no repite el último estado mostrado: cada arranque del modo parte sin `.progress-last`."""
    marca = os.path.join(w, carpeta, '.claude', '.progress-last-subagent')
    if os.path.exists(marca):
        os.remove(marca)
    return ['--root', os.path.join(w, carpeta)]


def _modos():
    L = "tests/fixtures/ledger-copies/windows-console/tasks.md"   # copia literal fija del ledger de la consola
    INI = "tests/fixtures/ledger-copies/windows-console"
    # retro-gate y roadmap-sync exigen la carpeta bajo `docs/roadmap/` de un proyecto: la copia, en el taller.
    EN_PROYECTO = lambda w: os.path.join(w, "consola", "docs", "roadmap", "2026-01-03-consola")
    # Con emoji EN EL PAYLOAD a propósito: bajo cp1252 el `sys.stdin.read()` reventaba y el
    # `except` del guardrail convertía el UnicodeDecodeError en «se permite» (T-04, CRITICAL 1).
    deny = ('{"tool_name":"Write","tool_input":'
            '{"file_path":"docs/roadmap/2026-09-03-x/spec.md","content":"👍 ok"}}')
    # El JSON REAL de una release de GitHub: `body` trae las notas con emojis (🐛 = `F0 9F 90 9B`,
    # con el byte `0x90`; 👍 lleva `0x8D`) — ninguno existe en cp1252. `pick_asset.py` es ASCII pura
    # en el fuente, así que el criterio de T-04 no lo miraba: entra por LEER stdin (T-05).
    release = ('{"tag_name":"v1.0.0","body":"Arreglos 🐛 y mejoras 👍","assets":'
               '[{"name":"tool_linux_amd64.tar.gz","browser_download_url":"https://x/y"}]}')
    curation = '---\ncategory: GOTCHA\n---\n\n# Depuración 🐛\n\nVerificación 👍 — señal íntegra.\n'
    opening_version = {'raw_sha256': 'b' * 64, 'view_sha256': 'c' * 64, 'view_version': 'plan-text-v1'}
    opening = json.dumps({'schema_version': 1, 'status': 'ok', 'note': 'Plan 🐛 👍', 'review': {
        'initiative': 'docs/roadmap/2026-10-09-consola', 'artifact': 'improvement-plan.md',
        'gate_key': 'plan-ok', 'complete': True, 'validity': 'current', 'review_id': 'a' * 64,
        'version': opening_version, 'current_version': opening_version}}, ensure_ascii=False)
    # Hook real y opt-in en el taller. El cwd sólo existe al crear el fixture;
    # stdin callable recibe los args ya resueltos y devuelve el JSON UTF-8 exacto.
    activity = lambda args: json.dumps({
        'cwd': args[-1], 'hook_event_name': 'SubagentStart',
        'session_id': 'consola-🐛', 'agent_id': 'agente-👍',
        'agent_type': 'custom-agents:implementer'}, ensure_ascii=False)
    return {
        "scripts/demo/capture.py":
            [("capture the demo transcript to a pipe", lambda w: ["-c", (
                "import json, runpy, sys; "
                "capture = runpy.run_path(sys.argv[1])['capture']; "
                "print(json.dumps(capture(), ensure_ascii=False))"
            )], (0,), None)],
        "skills/knowledge-services/backends/kairos.py":
            [("describe the adapter fields without credentials", lambda w: ["-c", (
                "import json, runpy, sys; "
                "fields = runpy.run_path(sys.argv[1])['campos_config']; "
                "print(json.dumps(fields(), ensure_ascii=False))"
            )], (0,), None)],
        "skills/knowledge-services/scripts/backend-config.py":
            [("configuration help", lambda w: ["--help"], (0,), None)],
        "tests/integration/kairos_delegacion.py":
            [("report an unreadable credential file", lambda w: ["-c", (
                "import os, runpy, sys; phase = runpy.run_path(sys.argv[1]); "
                "os.environ.update(dict.fromkeys(phase['ENV_DELEGACION'], 'missing')); "
                "sys.exit(phase['fase_delegacion'](None, 'nonce'))"
            )], (1,), None)],
        "tests/integration/kairos-it.py":
            [("integration prerequisites", lambda w: ["--help"], (0,), None)],
        "tests/integration/privacy-oracle-drift.py":
            [("report missing local checkout", lambda w: ["-c", (
                "import os, runpy, sys; os.environ.pop('KAIROS_REPO_DIR', None); "
                "runpy.run_path(sys.argv[1], run_name='__main__')"
            )], (0,), None)],
        'skills/plugin-panel/scripts/console_service.py':
            [('import module without CLI', lambda w: [], (0,), None)],
        'tests/console_fixture_server.py':
            [('describe real fixture labels without starting a server', lambda w: ['--describe'], (0,), None)],
        'agent-kits/shared/file-context.py':
            [('ayuda de edición', lambda w: ['--help'], (0,), None)],
        'skills/suite-evidence/scripts/suite_evidence.py':
            [('ayuda de conciliación', lambda w: ['--help'], (0,), None)],
        'skills/outcome-evals/scripts/pilot_extract.py':
            [('ayuda de revisión', lambda w: ['--help'], (0,), None)],
        'docs/roadmap/2026-12-09-memoria-visible/testing/ab/pilot.py':
            [('ayuda sin abrir sesiones', lambda w: ['--help'], (0,), None)],
        'hooks/session-context.py':
            [('contexto UTF-8', lambda w: ['--root', os.path.join(w, 'session-context')], (0,),
              '{"source":"startup","session_id":"console-context"}')],
        'hooks/subagent-progress.py':
            [('estado de las activas UTF-8', lambda w: _sin_debounce(w, 'subagent-progress'), (0,),
              '{"hook_event_name":"SubagentStop","agent_type":"implementer"}')],
        'agent-kits/shared/journal-prompt.py':
            [('captura UTF-8 sin salida', lambda w: ['--root', os.path.join(w, 'native-capture')], (0,),
              '{"session_id":"consola-🐍","prompt":"Revisión 🐛 del turno"}')],
        'hooks/ledger-post.py':
            [('ledger UTF-8', lambda w: ['--root', os.path.join(w, 'ledger-post')], (0,),
              json.dumps({'tool_name': 'Edit', 'tool_input': {
                  'file_path': 'docs/roadmap/2026-01-03-consola/tasks.md'}}))],
        'agent-kits/shared/agent-activity-store.py':
            [('hook UTF-8 opt-in', lambda w: ['--runtime', 'claude', '--root',
                os.path.join(w, 'console-activity')], (0,), activity)],
        'agent-kits/shared/commit-selection.py':
            [('snapshot UTF-8 invalido', lambda w: ['validate', '--root', w], (1,),
                '{"note":"Revisión 🐛 👍"}')],
        'agent-kits/shared/plan-review-open.py':
            [('sobre UTF-8 válido', lambda w: ['--initiative', 'docs/roadmap/2026-10-09-consola'], (0,), opening)],
        'agent-kits/shared/diagnostic-report.py':
            [('importar sin CLI', lambda w: [], (0,), None)],
        "agent-kits/shared/knowledge-local.py":
            [("importar sin CLI", lambda w: [], (0,), None)],
        "agent-kits/shared/knowledge-taxonomy-local.py":
            [("importar sin CLI", lambda w: [], (0,), None)],
        "agent-kits/shared/knowledge-curation-rules.py":
            [("importar sin CLI", lambda w: [], (0,), None)],
        # Propose lee un payload UTF-8 real; la taxonomía inválida del taller produce
        # el diagnóstico no ASCII «vacía». El éxito se verifica aparte con raíz propia.
        "agent-kits/shared/knowledge-curation.py":
            [("propuesta con taxonomia invalida", lambda w: [
                "propose", "--filename", "console.md", "--producer", "documenter",
                "--root", os.path.join(w, "kc-taxonomia-invalida")], (2,), curation)],
        "agent-kits/shared/native-guardrail.py":
            [("deny nativo con emoji", lambda w: ["--runtime", "claude", "--project-dir", w], (0,),
              '{"agent_type":"custom-agents:implementer","tool_name":"Write","tool_input":'
              '{"file_path":"docs/roadmap/2026-09-03-x/spec.md","content":"👍 ok"}}')],
        "skills/outcome-evals/scripts/report_outcomes.py":
            [("resultados JSON", lambda w: [os.path.join(w, "outcomes.json")], (0,), None)],
        "agent-kits/shared/code-context.py":
            [("etiqueta UTF-8 del grafo", lambda w: ["--project", os.path.join(w, "code-context"),
                                                    "--graph", "graph.json", "--symbol", "procesar_pedido"], (0,), None),
             ("sin grafo", lambda w: ["--project", w, "--symbol", "missing"], (2,), None)],
        # `open` imprime las secciones UTF-8 del plan sintético; su ayuda y los errores son ASCII.
        # Tanto el plan como los recibos quedan en un subárbol propio del taller.
        "agent-kits/shared/plan-review.py":
            [("plan UTF-8", lambda w: ["open", "--project", os.path.join(w, "plan-review"),
                                     "--state-root", os.path.join(w, "plan-review", ".claude", "plan-review"),
                                     "--initiative", "docs/roadmap/2026-10-09-consola"], (0,), None)],
        "agent-kits/shared/capability-route.py":
            [("catalogo JSON", lambda w: ["--check", "--json"], (0,), None),
             ("seleccion local", lambda w: ["--project", w, "--stack", "python", "--json"], (0,), None)],
        "agent-kits/shared/project-pieces.py":
            [("extensiones JSON", lambda w: ["--project", os.path.join(w, "extensions"), "--project-only", "--runtime", "claude-code", "--json"], (0,), None),
             ("extensiones texto", lambda w: ["--project", os.path.join(w, "extensions"), "--project-only", "--runtime", "claude-code"], (0,), None)],
        "skills/plugin-panel/scripts/build_panel.py":
            [("catalogo JSON", lambda w: ["--json"], (0,), None)],
        "skills/plugin-panel/scripts/panel_pages.py":
            [("menu", lambda w: ["--list"], (0,), None)],
        "agent-kits/nemesis/tools/pick_asset.py":
            [("release con emoji", lambda w: ["linux", "amd64"], (0,), release)],
        "agent-kits/shared/render-artifact.py":
            [("HTML UTF-8 desde JSON stdin", lambda w: ["--template", "jira-live", "--config", "-"], (0,),
              json.dumps({"SERVER_SEARCH":"search", "CLOUD_ID":"cloud", "LABEL":"demo", "TITULO":"Revisión 🐛 👍"}, ensure_ascii=False))],
        "agent-kits/qa/coverage-check.py":
            [("sin test-plan", lambda w: [L, os.path.join(w, "no-hay-test-plan.md")], (0, 1), None)],
        "agent-kits/qa/qa-gate.py":
            [("veredicto", lambda w: [os.path.join(w, "results.json")], (0, 1), None)],
        "agent-kits/shared/integration-route.py":
            [("project declarations", lambda w: ["--project", w, "--check"], (0, 2), None)],
        "agent-kits/shared/doctor.py":
            [("informe", lambda w: ["--root", "."], (0, 1), None),
             ("json", lambda w: ["--root", ".", "--json"], (0, 1), None),
             ("portable JSON", lambda w: ["--root", w, "--panel-json"], (0, 1), None)],
        "agent-kits/shared/guardrail-check.py":
            [("deny", lambda w: ["pre-tool", "--project-dir", "."], (0,), deny)],
        "agent-kits/shared/statusline-render.py":
            [("campos de estado UTF-8", lambda w: ["--root", w], (0,),
              json.dumps({"model": {"display_name": "Modelo " + chr(0x1f41b)}}))],
        "scripts/bench-hooks.py":
            [("estimaciones de tokens", lambda w: ["--tokens-only", "--md"], (0,), None)],
        "agent-kits/shared/journal.py":
            [("draft", lambda w: ["draft", "--root", "."], (0,), None)],
        "agent-kits/shared/journal-capture.py":
            [("native durable capture", lambda w: ["--root", os.path.join(w, "native-capture")], (0,),
              '{"session_id":"console-🐍","reason":"other"}')],
        # knowledge-services T-01/T-02/T-13 (gap 28): modos mas baratos que emiten un veredicto real.
        "agent-kits/shared/knowledge-schema.py":
            [("default", lambda w: ["--default"], (0,), None)],
        "agent-kits/shared/knowledge-index.py":
            [("indice", lambda w: ["--root", w], (0, 1), None)],
        # knowledge-services T-07: reutiliza la misma taxonomia INVALIDA del taller (`kc-taxonomia-invalida`,
        # `evidence_levels: []`) para que `cargar_taxonomia()` reenvie el mensaje con tilde
        # ("no puede estar vacía") en vez de necesitar un fixture propio.
        "skills/knowledge-category-template/scripts/category-template.py":
            [("category preview", lambda w: ["configure", "--root", w], (0,),
              json.dumps({"category": {"key": "console-notes", "folder": "console-notes",
                  "min_evidence": "single_case", "template": "templates/console-notes.md"},
                  "template_text": "---\ncategory: console-notes\n---\n# Reuni\u00f3n\n"}, ensure_ascii=False))],
        "skills/knowledge-services/scripts/episodic-sync.py":
            [("--help", lambda w: ["--help"], (0,), None)],
        "skills/knowledge-services/scripts/knowledge-sync.py":
            [("taxonomia invalida", lambda w: [
                "--backend", "docs", "--root", os.path.join(w, "kc-taxonomia-invalida"), "--check"], (2,), None)],
        # gap 69: la taxonomia rota del `taller` (`evidence_levels: []`) hace que `evaluar()`
        # reenvie el error de `knowledge-schema.validar()` con tilde ("no puede estar vacía");
        # `--decision reject` no exime esa comprobacion (se hace ANTES de mirar la decision).
        "agent-kits/knowledge-curator/curator-gate.py":
            [("taxonomia invalida", lambda w: [
                os.path.join(w, "kc-taxonomia-invalida", "docs", "knowledge", "candidates", "pending", "c.md"),
                "--decision", "reject", "--root", os.path.join(w, "kc-taxonomia-invalida")], (2,), None)],
        "agent-kits/shared/capabilities.py":
            [("registro", lambda w: ["--root", w], (0,), None)],
        # Imprime `·` y áreas con acentos («Estimación / calibración») en cada acierto (memory-retrieval T-01).
        # Sobre la memoria SINTÉTICA del fixture de evals, no la de este repo (solo local, no versionada:
        # en CI no existe y la consulta salía vacía); `--no-index` para no escribir la caché en el fixture.
        "agent-kits/shared/knowledge-find.py":
            [("consulta", lambda w: ["--area", "estimacion", "--no-index",
                                     "--root", os.path.join(ROOT, "evals", "fixtures", "project")], (0,), None)],
        "agent-kits/shared/ledger-lint.py":
            [("ledger", lambda w: [L], (0, 1), None)],
        "agent-kits/shared/ledger-write.py":
            [("preview con aviso UTF-8", lambda w: ["state", os.path.join(w, "ledger-write", "tasks.md"),
                "--task", "T-01", "--state", "en-progreso", "--dry-run", "--json"], (0,), None)],
        # Texto: una línea por tarea con `·` y títulos con tildes del ledger real (panel-redesign T-21).
        "agent-kits/shared/ledger-view.py":
            [("ledger", lambda w: [L], (0,), None)],
        # Plan en seco (no escribe): imprime «→», «·» y cabeceras con tildes del ledger real.
        "agent-kits/shared/ledger-archive.py":
            [("plan en seco", lambda w: [os.path.dirname(L)], (0,), None)],
        "agent-kits/shared/captura-delegada.py":
            [("importar sin CLI", lambda w: [], (0,), None)],
        "agent-kits/shared/outbox.py":
            [("importar sin CLI", lambda w: [], (0,), None)],
        "skills/knowledge-services/backends/__init__.py":
            [("importar sin CLI", lambda w: [], (0,), None)],
        # plugin-audit-2 T-32: el exportador a posteriori imprime `—` y tildes en su `--help`.
        "skills/training-data-services/scripts/export-cases.py":
            [("--help", lambda w: ["--help"], (0,), None)],
        "agent-kits/shared/redact.py":
            [("importar sin CLI", lambda w: [], (0,), None)],
        "skills/plugin-panel/scripts/panel_attention.py":
            [("importar sin CLI", lambda w: [], (0,), None)],
        "skills/plugin-panel/scripts/panel_data.py":
            [("importar sin CLI", lambda w: [], (0,), None)],
        "agent-kits/shared/model-tier.py":
            [("--all", lambda w: ["--all"], (0,), None)],
        "agent-kits/shared/progress-report.py":
            [("line", lambda w: ["line", L], (0,), None)],
        # Imprime ✅/❌/ℹ️ y acentos graves; sobre la iniciativa de fixture la puerta sale 0 o 1 (memory-retrieval T-17).
        "agent-kits/shared/retro-gate.py":
            [("puerta", lambda w: [EN_PROYECTO(w)], (0, 1), None)],
        # plugin-audit-2 T-42 (fix2): `--check` sobre una iniciativa (solo lee) imprime «→» y «·»; 1 = desfase.
        "agent-kits/shared/roadmap-sync.py":
            [("--check", lambda w: [EN_PROYECTO(w), "--check"], (0, 1), None)],
        "agent-kits/shared/scope-check.py":
            [("alcance", lambda w: [INI, "--base", "HEAD"], (0, 1), None),
             ("sin marca", lambda w: [INI, "--desde-qa"], (3,), None)],
        "agent-kits/shared/skill-index.py":
            [("indice", lambda w: ["--no-cache"], (0,), None)],
        "agent-kits/shared/task-brief.py":
            [("brief", lambda w: [INI, "T-01"], (0,), None)],
        "agent-kits/shared/source-snapshot.py":
            [("snapshot UTF-8", lambda w: ["snapshot", "--project", w, "--file", "src/señal.py"], (0,), None)],
        "agent-kits/shared/context-footprint.py":
            [("huella UTF-8", lambda w: ["--project", w, "--file", "src/señal.py"], (0,), None)],
        "docs/roadmap/2026-11-04-token-efficiency/testing/audit-token-estimates.py":
            [("estimacion Markdown", lambda w: ["--generate", "--markdown"], (0,), None)],
        "agent-kits/shared/usage-meter.py":
            [("close", lambda w: ["close", "--artefacto", "x", "--state", os.path.join(w, "u.json")], (0,), None)],
        "scripts/bench-session-end.py":
            [("bench rapido", lambda w: ["--iterations", "1"], (0,), None)],
        "evals/check.py":
            [("cobertura", lambda w: [], (0, 1), None)],
        "evals/run.py":
            [("--dry-run", lambda w: ["--dry-run"], (0,), None)],
        # `--check` y no la generación: imprime «… ficheros al día» (con `í`) leyendo el árbol, sin
        # escribir nada; 1 es veredicto legítimo (interop desincronizada). `--list` no serviría para
        # el test de salida: sus rutas son ASCII pura.
        "scripts/export-interop.py":
            [("--check", lambda w: ["--check"], (0, 1), None)],
        "scripts/export-skills.py":
            [("paquete", lambda w: ["--out", os.path.join(w, "pkg")], (0, 1), None),
             ("--check", lambda w: ["--check", os.path.join(w, "pkg")], (0, 1), None)],
        "scripts/lint_plugin.py":
            [("linter", lambda w: [], (0, 1), None)],
        "scripts/release.py":
            [("--check", lambda w: ["--check"], (0, 1), None)],
        "skills/adversarial-review/scripts/review-lens-select.py":
            [("lentes", lambda w: ["--files", "x.py"], (0,), None)],
        "skills/api-contract/scripts/openapi-lint.py":
            [("spec", lambda w: [os.path.join(w, "api.json")], (0, 1), None)],
        "skills/changelog-sync/scripts/changelog-sync.py":
            [("--check", lambda w: ["--check"], (0, 1), None)],
        # `--list` y no la campaña: imprime la lista (con `«»`) en ~0,1 s, mientras que la campaña
        # completa lanza un pytest por mutante (~2 min).
        "skills/changelog-sync/scripts/mutantes.py":
            [("--list", lambda w: ["--list"], (0,), None)],
        "skills/code-health/scripts/code-health.py":
            [("informe", lambda w: [w], (0,), None)],
        "skills/confluence-publish/scripts/confluence-scope.py":
            [("--status", lambda w: ["--status", "--root", "."], (0, 1), None)],
        "skills/dependency-upgrade/scripts/deps-inventory.py":
            [("inventario", lambda w: [w, "--no-outdated"], (0,), None)],
        "skills/jira-sync/scripts/jira-flow.py":
            [("plan", lambda w: ["plan", "--task", "T-01", "--ledger", L,
                                 "--event", "implementado", "--actor", "implementer"], (0, 2), None)],
        "skills/jira-sync/scripts/worklog.py":
            [("plan sobre jornada", lambda w: ["plan", "--task", "T-01", "--issue", "CA-1",
                                               "--kind", "implementacion", "--ia-real", "9",
                                               "--state", os.path.join(w, "w.json")], (0,), None)],
        "skills/roadmap-dashboard/scripts/build_dashboard.py":
            [("json", lambda w: ["--root", "docs/roadmap", "--json"], (0,), None)],
        # plugin-audit-2 T-11 fix1: la plantilla de hook que `project-extensions` copia al proyecto del usuario
        # LEE stdin (con emoji en la ruta) e imprime `systemMessage` con `ó`: misma regla que las piezas propias.
        "skills/project-extensions/templates/hook-informativo.template.py":
            [("evento UTF-8", lambda w: [], (0,), '{"tool_input":{"file_path":"docs/año 🐛.md"}}')],
        "skills/unit-tests/scripts/coverage-gate.py":
            # exit 2 = "no se detectó ningún stack soportado": es su error de USO, no un traceback, y
            # es la ruta barata (montar un proyecto con pytest real ejecutaría la suite entera).
            [("sin stack", lambda w: [w], (0, 1, 2), None)],
    }


MODOS = _modos()


@pytest.fixture(scope="module")
def taller(tmp_path_factory):
    """Espacio de trabajo con los fixtures mínimos que piden algunos modos. Nada se escribe en el repo."""
    import json
    w = tmp_path_factory.mktemp("consola")
    writer = w / "ledger-write" / "tasks.md"
    writer.parent.mkdir()
    # The missing optional banner deliberately emits a real UTF-8 warning.
    # A dry-run must exercise the result without creating state or editing tasks.
    writer.write_text("## Resumen de progreso\n\n| Fase | Completadas | Total | Progreso |\n"
        "|---|---|---|---|\n| Fase 1 | 0 | 1 | 0% |\n\n## Fase 1\n\n### T-01 — Consola\n\n"
        "- **Estado**: borrador\n- **Changelog**: Fixture.\n- **Verificación**: check\n\n"
        "**Criterios de aceptación**\n- [x] Comprobado.\n", encoding="utf-8")
    (w / 'session-context').mkdir()
    consola = w / 'consola' / 'docs' / 'roadmap' / '2026-01-03-consola'
    consola.mkdir(parents=True)
    shutil.copyfile(os.path.join(ROOT, 'tests', 'fixtures', 'ledger-copies', 'windows-console', 'tasks.md'),
                    consola / 'tasks.md')
    ledger = w / 'ledger-post' / 'docs/roadmap/2026-01-03-consola/tasks.md'
    ledger.parent.mkdir(parents=True)
    ledger.write_text('# Ledger de revisión\n\n## T-01 — Comprobación\n\n- **Estado**: borrador\n', encoding='utf-8')
    activa = w / 'subagent-progress' / 'docs/roadmap/2026-01-03-consola/tasks.md'
    activa.parent.mkdir(parents=True)
    activa.write_text('---\nestado: en-progreso\n---\n# Consola\n\n## Fase 1 — Núcleo\n\n'
                      '### T-01 — Comprobación\n\n- **Estado**: en-progreso\n', encoding='utf-8')
    (w / "src").mkdir()
    (w / "native-capture" / "docs" / "roadmap").mkdir(parents=True)
    (w / "src" / "a.py").write_text("def f():\n    return 1\n" * 3, encoding="utf-8")
    (w / "src" / "señal.py").write_text("value = 1\n", encoding="utf-8")
    # El error sin grafo es ASCII legítimo. Ejercita el payload real que imprime ensure_ascii=False.
    code = w / "code-context"
    code.mkdir()
    (code / "worker.py").write_text("def procesar_pedido():\n    return 1\n", encoding="utf-8")
    (code / "graph.json").write_text(json.dumps({"nodes": [{
        "id": "pedido", "label": "procesar_pedido() — Facturación 🐛", "_origin": "ast",
        "file_type": "code", "source_file": "worker.py", "source_location": "L1",
    }], "links": []}, ensure_ascii=False), encoding="utf-8")
    plan = w / "plan-review" / "docs" / "roadmap" / "2026-10-09-consola" / "improvement-plan.md"
    plan.parent.mkdir(parents=True)
    plan.write_text("# Revisión del plan 🐛\n\nTexto mínimo de consola.\n", encoding="utf-8")
    (w / "requirements.txt").write_text("requests==2.0.0\n", encoding="utf-8")
    extensions = w / "extensions" / ".claude" / "agents"
    extensions.mkdir(parents=True)
    (extensions / "billing.md").write_text("---\nname: billing\ndescription: Facturación 🐛\n---\n", encoding="utf-8")
    (w / "outcomes.xml").write_text('<testsuite tests="1"><testcase name="contract"/></testsuite>', encoding="utf-8")
    (w / "outcomes.json").write_text(json.dumps({"version": 1, "runs": [{"id": "run-1", "case": "console", "variant": "baseline", "revision": "a" * 40, "fixture_sha256": "b" * 64, "conditions": "local", "result": "outcomes.xml", "measurements": None}]}), encoding="utf-8")
    (w / "api.json").write_text(json.dumps(
        {"openapi": "3.0.3", "info": {"title": "Demo", "version": "1.0.0"}, "paths": {}}), encoding="utf-8")
    (w / "results.json").write_text(json.dumps({"suites": [{"title": "s", "specs": [
        {"title": "E2E-01 algo", "ok": True, "tests": [{"results": [{"status": "passed"}]}]}]}],
        "stats": {"expected": 1, "unexpected": 0, "flaky": 0, "skipped": 0}}),
        encoding="utf-8")
    # knowledge-services (gap 69): un sub-arbol PROPIO (no `w` directo: `w` es el `--root` de otros
    # modos, p. ej. `knowledge-index.py`, y una `taxonomy.json` de proyecto ahi les cambiaria SU
    # veredicto) con un candidato real bajo `pending/` + una `taxonomy.json` INVALIDA
    # (`evidence_levels` vacio) para que `curator-gate.py` de verdad reenvie el error de
    # `knowledge-schema.validar()` que SI lleva tilde ("no puede estar vacía") — la ruta de la
    # guarda de contencion (candidato inexistente) nunca llega a cargar la taxonomia.
    kc = w / "kc-taxonomia-invalida"
    pending = kc / "docs" / "knowledge" / "candidates" / "pending"
    pending.mkdir(parents=True)
    (pending / "c.md").write_text("---\ncategory: GOTCHA\n---\n\n# candidato\n", encoding="utf-8")
    taxonomia_dir = kc / ".claude" / "knowledge-services"
    taxonomia_dir.mkdir(parents=True)
    (taxonomia_dir / "taxonomy.json").write_text(
        json.dumps({"version": 1, "evidence_levels": []}), encoding="utf-8")
    activity_config = w / 'console-activity' / '.claude' / 'dev.json'
    activity_config.parent.mkdir(parents=True)
    activity_config.write_text('{"sesion":{"actividad":true}}', encoding='utf-8')
    return str(w)


_EJECUCIONES = {}


def _ejecutar(rel, args, stdin, encoding):
    """Lanza `rel` y MEMOIZA el resultado por `(rel, args, stdin, encoding)` (T-04, lente D).

    Los tests de las secciones 2 y 3 piden repetidamente el MISMO arranque: medido, 114 subprocesos
    de los que 56 eran repeticiones (58 claves distintas), 2,9 s de los 6,1 s del fichero. La
    repetición no aporta señal: comprobado que las 58 claves devuelven lo mismo las dos veces, salvo
    `usage-meter.py close`, que solo cambia el `"fin"` (marca de tiempo) — nada de lo que estos tests
    afirman (exit code, ausencia de traceback, bytes UTF-8 válidos) depende de eso. La caché vive lo
    que dura el módulo, así que cada `pytest` sigue ejecutando de verdad las 28 piezas.
    """
    if callable(stdin):
        stdin = stdin(args)
    clave = (rel, tuple(args), stdin, encoding)
    if clave not in _EJECUCIONES:
        env = dict(os.environ, PYTHONIOENCODING=encoding)
        env.pop("PYTHONWARNINGS", None)
        script = os.path.join(ROOT, rel)
        # Importable modules use a subprocess driver and receive the script path as argv[1].
        command = [*args, script] if args[:1] == ["-c"] else [script, *args]
        _EJECUCIONES[clave] = subprocess.run(
            [sys.executable, *command], cwd=ROOT, env=env,
            input=(stdin or "").encode("utf-8"), capture_output=True, timeout=120)
    return _EJECUCIONES[clave]


# --------------------------------------------------------------- 1. el snippet está en todos

@pytest.mark.parametrize("rel", SCRIPTS)
def test_todo_script_no_ascii_lleva_el_snippet(rel):
    """Regla de CONVENTIONS 8 / GOT-005: si imprimes símbolos, reconfiguras stdout/stderr al arrancar.

    Esta comprobación ESTÁTICA no es redundante con la ejecución: un script puede quedar protegido de
    rebote porque importa por ruta a otro que sí lleva el snippet (medido: `lint_plugin.py` sin snippet
    seguía saliendo 0 bajo cp1252 porque `_cargar_evals_check` ejecuta `evals/check.py`; borrando
    `evals/` —instalación parcial— volvía el `UnicodeEncodeError`). Cada script responde de lo suyo.
    """
    src = open(os.path.join(ROOT, rel), encoding="utf-8").read()
    assert CONSOLE_MARK in src, (
        f"{rel} tiene caracteres no ASCII y NO reconfigura la salida: en una consola cp1252 (o con la "
        f"salida a un pipe en Windows) el primer print revienta con UnicodeEncodeError. Copia el snippet "
        f"de scripts/lint_plugin.py tras el bloque de imports (4 líneas, LITERAL — los scripts son "
        f"standalone, no hay módulo común que importar).")


@pytest.mark.parametrize("rel", SCRIPTS)
def test_el_snippet_esta_a_nivel_de_modulo_y_antes_de_imprimir(rel):
    """No vale dentro de `main()`: hay scripts que imprimen desde funciones sueltas o al importarse.

    Con la MISMA comprobación estructural que el linter (`snippet_al_arrancar`), no con un `grep` de
    subcadena: medido (T-04) que la marca dentro de `main()`, o citada solo en un docstring, dejaba
    el aviso del linter en 0 mientras el script reventaba igual bajo cp1252.
    """
    src = open(os.path.join(ROOT, rel), encoding="utf-8").read()
    assert snippet_al_arrancar(src) is True, (
        f"{rel}: el snippet no protege el arranque — o está dentro de una función/clase, o hay una "
        f"sentencia de módulo antes que no es el docstring ni un import (el primer `print` o el "
        f"primer `stdin.read()` ya habrían reventado). CONVENTIONS regla 8, GOT-005.")


@pytest.mark.parametrize("rel", SCRIPTS)
def test_el_snippet_conserva_su_forma_literal(rel):
    """Se replica LITERAL en las 28: la misma forma en todas, sin variantes que se desincronicen."""
    lineas = open(os.path.join(ROOT, rel), encoding="utf-8").read().split("\n")
    i = next((n for n, l in enumerate(lineas) if CONSOLE_MARK in l), -1)
    assert i >= 0, f"{rel}: sin snippet (lo dice también test_todo_script_no_ascii_lleva_el_snippet)"
    assert lineas[i].startswith("    try:"), f"{rel}: el snippet no conserva su forma ({lineas[i]!r})"
    assert lineas[i - 1] == "for _s in (sys.stdin, sys.stdout, sys.stderr):", (
        f"{rel}: falta el bucle del snippet, o no cubre los tres streams (stdin entra en T-04)")


# --------------------------------------------------------------- 2. ejecución real bajo cp1252 / ascii

@pytest.mark.parametrize("encoding", ENCODINGS)
@pytest.mark.parametrize("rel", SCRIPTS)
def test_arranca_sin_reventar_en_consola_no_utf8(rel, encoding, taller):
    modos = MODOS.get(rel)
    assert modos, (
        f"{rel} imprime símbolos no ASCII pero no declara su modo de arranque en MODOS de "
        f"tests/test_console_encoding.py. Añade el modo MÁS BARATO que de verdad imprima (no `--help` si "
        f"su ayuda es ASCII) con los exit codes que son veredicto legítimo.")
    for etiqueta, args, exits, stdin in modos:
        r = _ejecutar(rel, args(taller), stdin, encoding)
        err = r.stderr.decode("utf-8", "replace")
        ctx = f"{rel} [{etiqueta}] con PYTHONIOENCODING={encoding}"
        assert "UnicodeEncodeError" not in err, f"{ctx}: reventó al imprimir\n{err[-1500:]}"
        assert "Traceback" not in err, f"{ctx}: traceback\n{err[-1500:]}"
        assert r.returncode in exits, f"{ctx}: exit {r.returncode} fuera de {exits}\n{err[-1500:]}"


@pytest.mark.parametrize("encoding", ENCODINGS)
@pytest.mark.parametrize("rel", SCRIPTS_CON_SIMBOLOS)
def test_la_salida_sigue_siendo_utf8_no_interrogantes(rel, encoding, taller):
    """`errors="replace"` es la red de seguridad, no el modo normal: al reconfigurar a UTF-8 los símbolos
    salen ÍNTEGROS (no como `?`). Se comprueba sobre los bytes reales del pipe.

    La ausencia de no-ASCII es un FALLO, no un motivo para saltarse el caso (T-05): es exactamente la
    degradación que este test dice detectar. Antes había un `pytest.skip` ahí, o sea que el único caso
    interesante era el único que no se comprobaba. Medido: los 27 modos de `SCRIPTS_CON_SIMBOLOS`
    (× 2 codificaciones = 54 combinaciones) emiten no-ASCII de verdad, así que el skip nunca se
    disparaba y solo podía taparlo. Los scripts que entran en `SCRIPTS` por LEER stdin y cuyo
    veredicto es ASCII legítimo (`pick_asset.py` imprime una URL) no están en esta lista.
    """
    etiqueta, args, _exits, stdin = MODOS[rel][0]
    r = _ejecutar(rel, args(taller), stdin, encoding)
    salida = r.stdout + r.stderr
    assert any(b > 127 for b in salida), (
        f"{rel} [{etiqueta}] con PYTHONIOENCODING={encoding}: la salida no trae NINGÚN byte no ASCII. "
        f"Este script tiene símbolos en el fuente y su modo declarado los imprime — que hayan "
        f"desaparecido significa o que la salida degradó a `?`/ASCII (justo lo que este test vigila), "
        f"o que el modo declarado en MODOS ya no pasa por la ruta que imprime. Arregla lo primero, o "
        f"cambia el modo por uno que sí imprima.\nstdout={r.stdout[:300]!r}\nstderr={r.stderr[:300]!r}")
    salida.decode("utf-8")   # UTF-8 válido: si hubiera degradado a `?` o a cp1252, esto no cuadraría


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_code_context_preserva_etiqueta_utf8_del_payload(encoding, taller):
    """El JSON debe preservar la etiqueta no ASCII, además de ser UTF-8 válido."""
    import json
    _etiqueta, args, exits, stdin = MODOS['agent-kits/shared/code-context.py'][0]
    result = _ejecutar('agent-kits/shared/code-context.py', args(taller), stdin, encoding)
    assert result.returncode in exits
    payload = json.loads(result.stdout.decode('utf-8'))
    assert payload['status'] == 'matches'
    assert payload['nodes'][0]['label'] == 'procesar_pedido() — Facturación 🐛'


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_knowledge_curation_preserva_diagnostico_utf8_y_json(encoding, taller):
    """El modo real devuelve el error de taxonomía íntegro, sin volcar el payload."""
    import json
    rel = 'agent-kits/shared/knowledge-curation.py'
    _etiqueta, args, exits, stdin = MODOS[rel][0]
    result = _ejecutar(rel, args(taller), stdin, encoding)
    assert result.returncode in exits
    assert result.stderr == b''
    payload = json.loads(result.stdout.decode('utf-8'))
    assert payload['status'] == 'invalid_taxonomy'
    assert payload['avisos'] == []
    assert any('vacía' in error['mensaje'] for error in payload['errores'])
    assert 'Depuración 🐛' not in result.stdout.decode('utf-8')


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_knowledge_curation_preserva_payload_utf8_y_sha(encoding, tmp_path):
    """La respuesta de éxito es ASCII legítimo; los bytes persistidos conservan el emoji."""
    import hashlib
    import json
    rel = 'agent-kits/shared/knowledge-curation.py'
    project = tmp_path / 'curation-console'
    project.mkdir()
    stdin = MODOS[rel][0][3]
    assert '🐛' in stdin and '👍' in stdin
    result = _ejecutar(rel, [
        'propose', '--filename', 'console.md', '--producer', 'documenter',
        '--root', str(project)], stdin, encoding)
    assert result.returncode == 0, result.stderr
    assert result.stderr == b''
    payload = json.loads(result.stdout.decode('utf-8'))
    assert payload['status'] == 'proposed'
    assert payload['errores'] == [] and payload['avisos'] == []
    assert payload['ruta'] == 'docs/knowledge/candidates/pending/console.md'
    persisted = (project / payload['ruta']).read_bytes()
    expected = stdin.replace('---', '---\ncontent_origin: agent\nproposed_by: documenter', 1).encode('utf-8')
    assert persisted == expected
    assert payload['sha256'] == hashlib.sha256(persisted).hexdigest()
    assert not (project / 'docs' / 'knowledge' / 'approved').exists()


@pytest.mark.parametrize("encoding", ENCODINGS)
@pytest.mark.parametrize("rel", sorted(SIN_SIMBOLOS_EN_LA_SALIDA))
def test_los_exentos_de_simbolos_lo_estan_por_medicion(rel, encoding, taller):
    """La exención de `SIN_SIMBOLOS_EN_LA_SALIDA` se comprueba, no se cree.

    Si el script empieza a imprimir símbolos, este test se pone rojo y hay que sacarlo de la lista
    para que vuelva a vigilarlo el test de arriba. Así la excepción no puede pudrirse en silencio,
    que es justo lo que hacía el `pytest.skip` que sustituye.
    """
    assert rel in SCRIPTS, f"{rel} está exento pero ya no es una pieza que exija el snippet"
    _etiqueta, args, _exits, stdin = MODOS[rel][0]
    r = _ejecutar(rel, args(taller), stdin, encoding)
    salida = r.stdout + r.stderr
    assert not any(b > 127 for b in salida), (
        f"{rel} SÍ imprime no-ASCII con PYTHONIOENCODING={encoding}: sácalo de "
        f"SIN_SIMBOLOS_EN_LA_SALIDA para que se le exija salida UTF-8 íntegra\n{salida[:300]!r}")


@pytest.mark.parametrize('encoding', ENCODINGS)
@pytest.mark.parametrize('rel', [
    'agent-kits/shared/capability-route.py',
    'agent-kits/shared/project-pieces.py',
    'agent-kits/shared/code-context.py',
    'skills/outcome-evals/scripts/report_outcomes.py',
])
def test_native_context_clis_in_non_utf8_consoles(rel, encoding, taller):
    # ASCII source does not require a source-symbol exemption. Exercise CLI modes
    # explicitly because their bounded JSON data may contain Unicode at runtime.
    source = open(os.path.join(ROOT, rel), encoding='utf-8').read()
    assert snippet_al_arrancar(source)
    for label, args, exits, stdin in MODOS[rel]:
        result = _ejecutar(rel, args(taller), stdin, encoding)
        assert result.returncode in exits, (rel, label, result.stderr)
        output = (result.stdout + result.stderr).decode('utf-8')
        assert 'Traceback' not in output and 'UnicodeEncodeError' not in output
        if rel.endswith('project-pieces.py') and '--json' in args(taller):
            import json
            inventory = json.loads(result.stdout.decode('utf-8'))
            assert inventory['pieces'][0]['description'] == 'Facturación 🐛'


# --------------------------------------------------------------- 3. el lado STDIN del mismo bug

@pytest.mark.parametrize("encoding", ENCODINGS)
def test_el_payload_con_emoji_por_stdin_no_apaga_el_guardrail(encoding, taller):
    """CRITICAL 1 (T-04): el hook leía el payload con `sys.stdin.read()`, que usa el codec del locale.

    Bajo `cp1252` un payload con un emoji (o un `\u2014`) lanzaba `UnicodeDecodeError`, y el
    `except Exception` del guardrail —que existe para «un guardrail roto nunca bloquea»— lo
    convertía en un **allow silencioso**: exit 0, stdout vacío. Es decir, en el Windows español
    del bug original bastaba con que el contenido llevara un emoji para que el guardrail de
    alcance y el de rama dejaran de denegar. El snippet cubre `sys.stdin` por eso.
    """
    rel = "agent-kits/shared/guardrail-check.py"
    _etiqueta, args, _exits, stdin = MODOS[rel][0]
    assert "\U0001F44D" in stdin, "el payload del modo `deny` debe llevar el emoji del bug"
    r = _ejecutar(rel, tuple(args(taller)), stdin, encoding)
    out = r.stdout.decode("utf-8", "replace")
    err = r.stderr.decode("utf-8", "replace")
    assert "UnicodeDecodeError" not in err, f"stdin sin reconfigurar bajo {encoding}:\n{err[-800:]}"
    assert '"permissionDecision": "deny"' in out, (
        f"el guardrail NO denegó con PYTHONIOENCODING={encoding} y un payload con emoji "
        f"(allow silencioso — CRITICAL 1)\nstdout={out!r}\nstderr={err[-800:]}")


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_el_json_de_release_con_emoji_no_se_lee_como_falta_de_binario(encoding, taller):
    """T-05: la 28.ª pieza era ASCII pura y leía `stdin` — invisible para el criterio de T-04.

    `pick_asset.py` hace `json.load(sys.stdin)` sobre el JSON de una release de GitHub, cuyo `body`
    trae las notas con emojis. Sin el snippet, bajo cp1252 salía `bad json: 'charmap' codec can't
    decode byte 0x81 …` con exit 1 — y el síntoma es EL MISMO del bug original, un crash disfrazado
    de veredicto: `install-tools.sh` manda ese stderr al log, ve la URL vacía y anuncia
    `[!!] <tool>: no release asset for <os>/<arch>` con `record … failed no-asset`. O sea, un fallo
    de codificación presentado como «este proyecto no publica binario para tu plataforma».
    """
    rel = "agent-kits/nemesis/tools/pick_asset.py"
    _etiqueta, args, _exits, stdin = MODOS[rel][0]
    assert "\U0001F41B" in stdin, "el payload debe traer el emoji de las notas de release"
    r = _ejecutar(rel, tuple(args(taller)), stdin, encoding)
    out = r.stdout.decode("utf-8", "replace")
    err = r.stderr.decode("utf-8", "replace")
    assert "bad json" not in err, f"stdin sin reconfigurar bajo {encoding}:\n{err[-500:]}"
    assert r.returncode == 0, f"exit {r.returncode} (2 = «no hay asset», el falso veredicto)\n{err[-500:]}"
    assert out.strip() == "https://x/y", f"no eligió el asset: {out!r}"


def test_la_memoizacion_no_relanza_el_mismo_arranque(taller):
    """Lente D (T-04): las secciones 2 y 3 repetían 56 de 114 subprocesos, 2,9 s de los 6,1 s.

    Se afirma la identidad del objeto, no solo la igualdad: si vuelve el MISMO `CompletedProcess`,
    no ha habido segundo `subprocess.run`. Una clave distinta sí lanza de nuevo.
    """
    rel = "agent-kits/shared/ledger-lint.py"
    _e, args, _x, stdin = MODOS[rel][0]
    a = _ejecutar(rel, tuple(args(taller)), stdin, "cp1252")
    b = _ejecutar(rel, tuple(args(taller)), stdin, "cp1252")
    c = _ejecutar(rel, tuple(args(taller)), stdin, "ascii")
    assert a is b, "misma clave: debería servirse de la caché, no relanzar"
    assert a is not c, "otra codificación es otra clave: tiene que ejecutarse de verdad"


# El `-c` que envuelve a un script REAL para reproducir los tres `sys.stdin` que no admiten
# `reconfigure`. Es lo que hace un embebedor de verdad: `pythonw` deja `sys.stdin` en `None`, un
# arranque que ya ha consumido parte del stream lo deja «ya leído», y quien lo sustituye por un
# objeto propio (pytest con `capsys`, un runner) lo deja sin el método.
_ENVOLTORIO = """
import sys, runpy
caso = sys.argv[1]
if caso == "leido":
    sys.stdin.readline()          # lectura PARCIAL: `reconfigure` lanza UnsupportedOperation
elif caso == "none":
    sys.stdin = None              # pythonw
elif caso == "sin_metodo":
    class SinReconfigure:
        def read(self, *a): return ""
        def readline(self, *a): return ""
    sys.stdin = SinReconfigure()
sys.argv = sys.argv[2:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""
_CASOS_STREAM = ("leido", "none", "sin_metodo")
# El snippet tal cual viaja a las 28 piezas, y el mismo sin su `except` (el mutante).
_SNIPPET_CON_EXCEPT = ('for _s in (sys.stdin, sys.stdout, sys.stderr):\n'
                       '    try: _s.reconfigure(encoding="utf-8", errors="replace")\n'
                       '    except Exception: pass')
_SNIPPET_SIN_EXCEPT = ('for _s in (sys.stdin, sys.stdout, sys.stderr):\n'
                       '    _s.reconfigure(encoding="utf-8", errors="replace")  #')


def _arranque_envuelto(script, caso):
    """Arranca `script` con `sys.stdin` en el estado `caso`, con datos de verdad en el pipe."""
    return subprocess.run(
        [sys.executable, "-c", _ENVOLTORIO, caso, script,
         "tests/fixtures/ledger-copies/windows-console/tasks.md"],
        cwd=ROOT, input=b"x\ny\n", capture_output=True, timeout=120,
        env=dict(os.environ, PYTHONIOENCODING="cp1252"))


@pytest.mark.parametrize("caso", _CASOS_STREAM)
def test_el_except_del_snippet_aguanta_los_tres_streams_imposibles(caso):
    """El `except` del snippet, MEDIDO sobre un script REAL del repo — no sobre objetos de mentira.

    Antes este test no tenía una sola aserción: hacía `try: stream.reconfigure(...) except: pass`
    sobre tres dobles y no tocaba ningún script, así que pasaba igual si el snippet no tuviera
    `except` o directamente no existiera. Ahora arranca `ledger-lint.py` (standalone, solo stdlib)
    con `sys.stdin` en cada uno de los tres estados que NO admiten `reconfigure` y exige su veredicto
    de siempre: exit 0 y ni un traceback. `test_el_mismo_arranque_sin_except_revienta` es su mutación.
    """
    r = _arranque_envuelto(os.path.join(ROOT, "agent-kits/shared/ledger-lint.py"), caso)
    err = r.stderr.decode("utf-8", "replace")
    assert "Traceback" not in err, f"[{caso}] el arranque reventó:\n{err[-800:]}"
    assert r.returncode == 0, f"[{caso}] exit {r.returncode}, esperaba 0\n{err[-800:]}"
    assert "ledger-lint:" in r.stdout.decode("utf-8", "replace"), (
        f"[{caso}] el script no llegó a dar su veredicto\nstdout={r.stdout[:300]!r}")


@pytest.mark.parametrize("caso", _CASOS_STREAM)
def test_el_mismo_arranque_sin_except_revienta(caso, tmp_path):
    """La mutación que demuestra que el test de arriba PUEDE fallar: sin el `except`, los tres caen.

    Se muta una COPIA en `tmp_path`, nunca el repo. Si algún día el snippet dejara de necesitar el
    `except`, este test se pondría rojo y habría que volver a medir en vez de creerlo.
    """
    src = open(os.path.join(ROOT, "agent-kits/shared/ledger-lint.py"), encoding="utf-8").read()
    assert _SNIPPET_CON_EXCEPT in src, "el snippet ha cambiado de forma: re-mide antes de tocar esto"
    mutante = tmp_path / "ledger-lint-sin-except.py"
    mutante.write_text(src.replace(_SNIPPET_CON_EXCEPT, _SNIPPET_SIN_EXCEPT, 1), encoding="utf-8")

    r = _arranque_envuelto(str(mutante), caso)
    err = r.stderr.decode("utf-8", "replace")
    assert r.returncode != 0 and "Traceback" in err, (
        f"[{caso}] el mutante SIN except debería reventar y no lo hizo (exit {r.returncode}) — "
        f"si es así, el `except` ya no cubre este caso y el test de arriba no mide nada\n{err[-800:]}")
    esperado = {"leido": "UnsupportedOperation", "none": "AttributeError",
                "sin_metodo": "AttributeError"}[caso]
    assert esperado in err, f"[{caso}] esperaba {esperado} en el traceback\n{err[-800:]}"


# --------------------------------------------------------------- 3. el descubridor protege a futuro

def test_el_descubridor_encuentra_los_scripts_conocidos():
    assert len(SCRIPTS) >= 28, f"esperaba ≥ 28 piezas que exijan snippet, encontré {len(SCRIPTS)}: {SCRIPTS}"
    for esperado in ("scripts/lint_plugin.py", "scripts/release.py", "agent-kits/shared/doctor.py",
                     "skills/changelog-sync/scripts/changelog-sync.py",
                     # ASCII pura en el fuente: entra por LEER stdin, no por escribir símbolos (T-05).
                     "agent-kits/nemesis/tools/pick_asset.py"):
        assert esperado in SCRIPTS, f"{esperado} debería estar en la lista descubierta"
    # `pick_asset.py` entra por el SEGUNDO motivo: lee `stdin`. Su cuerpo es ASCII pura (los únicos
    # no-ASCII del fichero son los del comentario del propio snippet), así que con el criterio de
    # T-04 —solo no-ASCII en el fuente— era invisible: era la 28.ª pieza y la única sin snippet.
    lector = os.path.join(ROOT, "agent-kits/nemesis/tools/pick_asset.py")
    src = open(lector, encoding="utf-8").read()
    assert lee_stdin(src), "pick_asset.py debe seguir entrando por leer sys.stdin"
    cuerpo = "\n".join(l for l in src.split("\n") if CONSOLE_MARK not in l and "GOT-005" not in l
                       and not l.startswith("    except Exception: pass"))
    assert not any(ord(c) > 127 for c in cuerpo), (
        "el cuerpo de pick_asset.py debe seguir siendo ASCII puro: es lo que hace de este caso la "
        "prueba de que el criterio no puede depender del fuente")
    # Además de la copia fijada por SHA, `es_pieza` saca por FORMA (basename `test_*`, o
    # cualquier segmento `fixtures`), así que un fixture nuevo bajo otro `…/fixtures/` también queda
    # fuera — antes solo estaba fuera la ruta hardcodeada `evals/fixtures/project/src/app.py` (T-04).
    assert "evals/fixtures/project/src/app.py" not in SCRIPTS, "el fixture del proyecto ajeno queda fuera"
    assert not [s for s in SCRIPTS if not es_pieza(s)], "el descubridor y `es_pieza` no coinciden"
    assert not es_pieza("skills/x/fixtures/consumidor/app.py"), "cualquier `fixtures/` queda fuera"
    assert not es_pieza("tests/test_algo.py") and es_pieza("scripts/algo.py")


def test_el_descubridor_no_pierde_rutas_con_espacios_ni_no_ascii(tmp_path):
    """T-04: `git ls-files` CITA las rutas no ASCII y no escapa los espacios.

    Con el `sorted(salida.split())` de antes, `scripts/año.py` salía como
    `"scripts/a\\303\\261o.py"` (entre comillas y con los bytes escapados) y `scripts/mi script.py`
    se troceaba en `scripts/mi` + `script.py`: ninguno existía en disco, así que se caían del
    descubrimiento EN SILENCIO. El umbral `len(SCRIPTS) >= 27` no lo detectaba porque se seguía
    cumpliendo. El remedio es el que ya usaba `review-lens-select.py`: `-c core.quotepath=false`,
    más `-z` y partir por `\\0`.
    """
    if subprocess.run(["git", "--version"], capture_output=True).returncode != 0:
        pytest.skip("sin git")
    (tmp_path / "scripts").mkdir()
    for nombre in ("año.py", "mi script.py", "normal.py"):
        (tmp_path / "scripts" / nombre).write_text('print("✅")\n', encoding="utf-8")
    entorno = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
                   GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
    for args in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "x"]):
        subprocess.run(["git", *args], cwd=tmp_path, capture_output=True, env=entorno, check=True)

    hallados = versionados(str(tmp_path))
    assert hallados == ["scripts/año.py", "scripts/mi script.py", "scripts/normal.py"], hallados


# --------------------------------------------------------------- 5. el lado PADRE (T-04)

@pytest.mark.parametrize("rel", PIEZAS)
def test_ninguna_pieza_captura_un_subproceso_sin_encoding(rel):
    """La otra mitad de GOT-005: quien LEE a un hijo tiene que decodificarlo como UTF-8.

    Desde T-01 los hijos escriben UTF-8 siempre. Un padre con `text=True` a secas usa el codec del
    locale y revienta con `UnicodeDecodeError` en consola cp1252 — así reventó `task-brief.py` al
    leer a `ledger-lint.py`, justo en el despacho de tarea de `/dev-cycle` (T-04 CRITICAL 2).
    """
    src = open(os.path.join(ROOT, rel), encoding="utf-8").read()
    lineas = subprocess_sin_encoding(src)
    assert not lineas, (
        f"{rel}: captura un subproceso en modo texto SIN `encoding=` en la(s) línea(s) "
        f"{', '.join(str(n) for n in lineas)}. Añade `encoding=\"utf-8\", errors=\"replace\"` — los "
        f"scripts del plugin escriben UTF-8 siempre (CONVENTIONS regla 8, GOT-005 lado padre).")


def test_las_suites_tambien_decodifican_a_sus_hijos_como_utf8():
    """Las suites quedan FUERA de `es_pieza` (no imprimen a la consola de nadie), pero sí lanzan los
    scripts y leen su salida: un desarrollador en Windows que ejecute la suite se comería el mismo
    `UnicodeDecodeError`. El linter no las mira —no son piezas del plugin— así que las vigila este
    test, que solo vive en el repo y no viaja en el paquete portable."""
    rels = versionados(ROOT)
    if rels is None:
        pytest.skip("no es un checkout git")
    r = subprocess.run(["git", "-c", "core.quotepath=false", "ls-files", "-z", "*.py"],
                       cwd=ROOT, capture_output=True)
    suites = [x for x in r.stdout.decode("utf-8", "replace").split("\0")
              if x and not es_pieza(x) and os.path.basename(x).startswith("test_")]
    assert suites, "esperaba encontrar suites versionadas"
    malas = {rel: subprocess_sin_encoding(open(os.path.join(ROOT, rel), encoding="utf-8").read())
             for rel in suites}
    malas = {k: v for k, v in malas.items() if v}
    assert not malas, ("suites que capturan un subproceso en modo texto sin `encoding=`: "
                       + "; ".join(f"{k}:{v}" for k, v in sorted(malas.items())))


# --------------------------------------------------------------- 6. linter y suite, un solo criterio

def _linter():
    """`scripts/lint_plugin.py` importado POR RUTA (módulo sin efectos secundarios al importar)."""
    import importlib.util
    ruta = os.path.join(ROOT, "scripts", "lint_plugin.py")
    spec = importlib.util.spec_from_file_location("lint_plugin_para_tests", ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _bloque_compartido(ruta):
    """El texto entre los dos marcadores `--8<--` del fichero."""
    src = open(ruta, encoding="utf-8").read()
    ini = src.index("# --8<-- criterio de consola COMPARTIDO")
    fin = src.index("# --8<-- fin del criterio de consola COMPARTIDO")
    return src[ini:fin]


def test_subprocess_una_pasada_y_alias_posteriores(monkeypatch):
    visits = []
    walk = ast.walk

    def counted(tree):
        visits.append(tree)
        return walk(tree)

    monkeypatch.setattr(ast, "walk", counted)
    source = "def f():\n    return runner(['cmd'], text=True)\nfrom subprocess import run as runner"
    assert subprocess_sin_encoding(source) == [2]
    assert len(visits) == 1
    assert subprocess_sin_encoding("runner(cmd, capture_output=True, text=True)") == [1]
    assert subprocess_sin_encoding("ｓｕｂｐｒｏｃｅｓｓ.run(cmd, text=True)") == [1]
    assert subprocess_sin_encoding("runner(cmd, ｃａｐｔｕｒｅ_ｏｕｔｐｕｔ=True, text=True)") == [1]
    assert lee_stdin("x = fileinput.FileInput()")


def test_linter_y_suite_replican_el_mismo_bloque():
    """`docs/CONVENTIONS.md` regla 8 dice que el criterio es el MISMO: aquí se comprueba, no se cree.

    Se replica en vez de importarse por el mismo contrato que el snippet (los scripts son standalone
    y el paquete portable los copia sueltos), así que lo que garantiza la identidad es este test.
    """
    a = _bloque_compartido(os.path.join(ROOT, "scripts", "lint_plugin.py"))
    b = _bloque_compartido(os.path.abspath(__file__))
    assert a == b, ("el bloque compartido ha divergido entre scripts/lint_plugin.py y "
                    "tests/test_console_encoding.py — cópialo LITERAL de uno al otro")


def _veredicto_del_linter(lp, root):
    """Los ficheros que el linter señala en `root` (mira el DISCO, con `os.walk`)."""
    lineas = lp.lint_console_encoding(root) + lp.lint_subprocess_encoding(root)
    return {ln.split("`")[1] for ln in lineas}


def _veredicto_de_la_suite(root, rels):
    """Los ficheros que la suite señala de entre `rels` (los VERSIONADOS, con `git ls-files`)."""
    señalados = set()
    for rel in rels:
        with open(os.path.join(root, rel), "rb") as f:
            data = f.read()
        src = data.decode("utf-8", "replace")
        if exige_snippet(data, src) and snippet_al_arrancar(src) is not True:
            señalados.add(rel)
        if subprocess_sin_encoding(src):
            señalados.add(rel)
    return señalados


def test_linter_y_suite_dan_el_mismo_veredicto_sobre_el_arbol_actual():
    """Mismo criterio ⇒ mismos ficheros señalados. Sobre el repo de verdad: los dos, ninguno.

    Se compara SOLO sobre lo versionado (T-05). Las dos mitades no miran el mismo sitio a propósito
    —el linter el disco, la suite `git ls-files`—, así que sin este filtro cualquier `.py` que un
    desarrollador tuviera sin añadir en su árbol de trabajo rompía la igualdad y el mensaje («el
    criterio ha divergido») lo mandaba a buscar donde no había nada. Medido: un
    `scripts/borrador_local.py` con símbolos y sin `git add` daba
    `AssertionError: linter: ['scripts/borrador_local.py'] · suite: []`. En CI nunca se veía —el
    checkout es limpio—: se lo comía solo quien trabaja en local.
    """
    lp = _linter()
    del_linter = _veredicto_del_linter(lp, ROOT)
    sin_versionar = del_linter - set(PIEZAS)     # borradores del árbol de trabajo: no son del commit
    del_linter -= sin_versionar
    de_la_suite = _veredicto_de_la_suite(ROOT, PIEZAS)
    aviso = (f" · (fuera de la comparación por no estar versionados: {sorted(sin_versionar)})"
             if sin_versionar else "")
    assert del_linter == de_la_suite == set(), (
        f"linter: {sorted(del_linter)} · suite: {sorted(de_la_suite)}{aviso}")


def test_el_veredicto_compartido_ignora_lo_no_versionado_pero_no_una_divergencia(tmp_path):
    """Las dos mitades del arreglo de T-05, sobre un repo git de verdad montado aquí.

    (a) un `.py` SIN versionar con símbolos ya NO pone rojo la comparación —es lo que rompía el
        árbol de trabajo del desarrollador—, y (b) una divergencia REAL sí la pone: ni un infractor
        versionado ni un criterio que deje de coincidir pasan desapercibidos.
    """
    if subprocess.run(["git", "--version"], capture_output=True).returncode != 0:
        pytest.skip("sin git")
    lp = _linter()
    (tmp_path / "scripts").mkdir()
    bueno = ('import sys\nfor _s in (sys.stdin, sys.stdout, sys.stderr):\n'
             '    try: _s.reconfigure(encoding="utf-8", errors="replace")\n'
             '    except Exception: pass\nprint("✅")\n')
    (tmp_path / "scripts" / "bien.py").write_text(bueno, encoding="utf-8")
    entorno = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
                   GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
    for args in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "x"]):
        subprocess.run(["git", *args], cwd=tmp_path, capture_output=True, env=entorno, check=True)

    # (a) borrador SIN versionar, con símbolos y sin snippet: el linter lo ve en disco, la suite no.
    (tmp_path / "scripts" / "borrador_local.py").write_text('print("⚠️ borrador")\n', encoding="utf-8")
    versionadas = versionados(str(tmp_path))
    assert "scripts/borrador_local.py" not in versionadas, "el borrador no debe estar versionado"
    del_linter = _veredicto_del_linter(lp, str(tmp_path))
    assert del_linter == {"scripts/borrador_local.py"}, del_linter
    sin_versionar = del_linter - set(versionadas)
    assert del_linter - sin_versionar == _veredicto_de_la_suite(str(tmp_path), versionadas) == set(), (
        "un .py sin versionar no puede romper la igualdad: el linter mira el disco y la suite git")

    # (b) divergencia REAL: el mismo infractor, esta vez VERSIONADO. No se puede filtrar como
    # «no está en el commit», así que las dos mitades lo señalan y la igualdad con set() se rompe.
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, capture_output=True, env=entorno, check=True)
    subprocess.run(["git", "commit", "-qm", "y"], cwd=tmp_path, capture_output=True, env=entorno, check=True)
    versionadas = versionados(str(tmp_path))
    del_linter = _veredicto_del_linter(lp, str(tmp_path))
    de_la_suite = _veredicto_de_la_suite(str(tmp_path), versionadas)
    assert del_linter - (del_linter - set(versionadas)) == {"scripts/borrador_local.py"}
    assert de_la_suite == {"scripts/borrador_local.py"}, de_la_suite

    # (c) divergencia de CRITERIO: si una de las mitades dejara de mirar un fichero que la otra sí
    # mira, los conjuntos difieren — que es exactamente lo que este par de tests existe para cazar.
    assert _veredicto_de_la_suite(str(tmp_path), []) != del_linter


def test_linter_y_suite_dan_el_mismo_veredicto_sobre_un_arbol_con_infractores(tmp_path):
    """El acuerdo con el árbol limpio es trivial: aquí se comprueba con infractores de cada clase."""
    lp = _linter()
    casos = {
        # (ruta, contenido, ¿debería señalarse?)
        "scripts/dentro_de_main.py": ('import sys\nprint("⚠️  módulo")\n\n\ndef main():\n'
                                      '    for _s in (sys.stdin, sys.stdout, sys.stderr):\n'
                                      '        try: _s.reconfigure(encoding="utf-8", errors="replace")\n'
                                      '        except Exception: pass\n', True),
        "scripts/solo_docstring.py": ('"""Debería llamar a reconfigure(encoding="utf-8", '
                                      'errors="replace") y no lo hace."""\nprint("⚠️ ")\n', True),
        "scripts/padre_sin_encoding.py": ('import subprocess\nprint(subprocess.run(["ls"], '
                                          'capture_output=True, text=True).stdout)\n', True),
        # ASCII pura, pero LEE stdin: entra por el segundo motivo del criterio (T-05).
        "scripts/lector_ascii.py": ('import json, sys\nprint(json.load(sys.stdin)["x"])\n', True),
        "scripts/lector_ascii_bien.py": ('import json, sys\n'
                                         'for _s in (sys.stdin, sys.stdout, sys.stderr):\n'
                                         '    try: _s.reconfigure(encoding="utf-8", errors="replace")\n'
                                         '    except Exception: pass\n'
                                         'print(json.load(sys.stdin)["x"])\n', False),
        "scripts/bien.py": ('import sys\nfor _s in (sys.stdin, sys.stdout, sys.stderr):\n'
                            '    try: _s.reconfigure(encoding="utf-8", errors="replace")\n'
                            '    except Exception: pass\nprint("✅")\n', False),
        # ASCII pura y sin stdin: fuera del criterio — no se le avisa de nada.
        "scripts/solo_ascii.py": ('print("plain")\n', False),
        # `sys.stdin` solo citado en un comentario y en una cadena (fichero ASCII puro): `ast` no lo
        # cuenta como lectura, que es la diferencia entre el criterio de T-05 y un `grep`.
        "scripts/menciona_stdin.py": ('# algun dia leera de sys.stdin\nprint("sys.stdin")\n', False),
        "scripts/padre_bien.py": ('import subprocess\nprint(subprocess.run(["ls"], '
                                  'capture_output=True, text=True, encoding="utf-8", '
                                  'errors="replace").stdout)\n', False),
        # fuera del criterio: suite y fixture del consumidor, con las dos infracciones a la vez
        "scripts/test_infractor.py": ('import subprocess\nprint("⚠️ ", subprocess.run(["ls"], '
                                      'capture_output=True, text=True).stdout)\n', False),
        "evals/fixtures/proj/app.py": ('import subprocess\nprint("⚠️ ", subprocess.run(["ls"], '
                                       'capture_output=True, text=True).stdout)\n', False),
    }
    for rel, (contenido, _esperado) in casos.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(contenido, encoding="utf-8")

    esperado = {rel for rel, (_c, malo) in casos.items() if malo}
    del_linter = _veredicto_del_linter(lp, str(tmp_path))
    de_la_suite = _veredicto_de_la_suite(str(tmp_path), [r for r in casos if es_pieza(r)])
    assert del_linter == esperado, f"linter: {sorted(del_linter)} ≠ esperado {sorted(esperado)}"
    assert de_la_suite == esperado, f"suite: {sorted(de_la_suite)} ≠ esperado {sorted(esperado)}"


def test_un_script_nuevo_con_simbolos_y_sin_snippet_seria_cazado(tmp_path):
    """La regla en sí, sin depender de git: fichero con símbolos y sin la marca → no pasa el filtro."""
    nuevo = tmp_path / "nuevo.py"
    nuevo.write_text('print("✅ hola")\n', encoding="utf-8")
    assert _no_ascii(str(nuevo)) and CONSOLE_MARK not in nuevo.read_text(encoding="utf-8")
    nuevo.write_text('import sys\nfor _s in (sys.stdin, sys.stdout, sys.stderr):\n'
                     '    try: _s.reconfigure(encoding="utf-8", errors="replace")\n'
                     '    except Exception: pass\nprint("✅ hola")\n', encoding="utf-8")
    assert CONSOLE_MARK in nuevo.read_text(encoding="utf-8")
    r = subprocess.run([sys.executable, str(nuevo)], capture_output=True,
                       env=dict(os.environ, PYTHONIOENCODING="cp1252"))
    assert r.returncode == 0 and "✅" in r.stdout.decode("utf-8")


def test_pytest_capsys_no_rompe_el_snippet(capsys):
    """El `except` cubre los streams que pytest sustituye (o cualquiera sin `reconfigure`)."""
    class SinReconfigure:
        def write(self, s):
            return len(s)

    for stream in (sys.stdin, sys.stdout, sys.stderr, SinReconfigure(), None):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:   # noqa: BLE001 — exactamente lo que hace el snippet
            pass
    print("✅ el snippet no rompe bajo captura")
    assert "✅" in capsys.readouterr().out


# --------------------------------------------------------------- 7. los `python3 -c` de los .sh (T-05)

# Un python en línea dentro de un `.sh` (`-c` o heredoc) es un script del plugin sin fichero donde
# pegar el snippet, así que la regla se cumple con la variable de entorno equivalente, delante del
# comando. La regla es UNIFORME —todo python en línea la lleva—, no «el que lee stdin o imprime
# símbolos»: para decidir eso habría que parsear el programa, y el programa se escapa de cuatro
# formas triviales (comillas dobles, heredoc, `python` sin el `3`, e interpolación de shell que parte
# la cadena). Medido en la revisión, intento 3: las cuatro pasaban verdes sin señal. Poner la
# variable donde no hace falta cuesta cero; no ponerla donde hace falta es el bug de este gotcha.
PY_EN_LINEA = re.compile(
    r"(?P<env>(?:[A-Za-z_][A-Za-z0-9_]*=\S*[ \t]+)*)"      # asignaciones pegadas al comando
    r"(?P<py>python3|python|\"\$\{?\w*PY\w*\}?\"|\$\{?\w*PY\w*\}?)"   # python3 · python · "$PY"
    r"[ \t]+(?:-\S*[ \t]+)*(?P<modo>-c\b|<<)")           # -c '…' · -c "…" · <<'EOF'
ENV_ESPERADA = "PYTHONIOENCODING=utf-8:replace"


def _shell_versionados():
    r = subprocess.run(["git", "-c", "core.quotepath=false", "ls-files", "-z", "*.sh"],
                       cwd=ROOT, capture_output=True)
    if r.returncode != 0:
        return None
    return sorted(x for x in r.stdout.decode("utf-8", "replace").split("\0") if x)


def test_los_python_en_linea_de_los_hooks_tambien_reconfiguran():
    """La MISMA clase de bug, en shell: un `python3 -c` que lee stdin o imprime símbolos (T-05).

    `hooks/` y `statusline/` extraen el payload del hook y componen su JSON con `python3 -c` en
    línea. Ahí no hay fichero donde pegar el snippet, así que la regla se cumple con la variable
    equivalente delante del comando. Sin ella, bajo cp1252, el programa revienta con
    `UnicodeDecodeError` en cuanto el texto trae un byte que ese codec no define —`❌` (`E2 9D 8C`,
    `0x9D`), `⚠️` (con el selector de variación `EF B8 8F`, `0x8F`), `👍` (`0x8D`)— y el
    `2>/dev/null || true` con el que el hook degrada se lo traga: el usuario deja de ver la línea de
    progreso y nadie se entera. Medido antes/después en `progress-line.sh`: stdout vacío → el JSON
    con la línea íntegra. Ojo, NO es mojibake: los bytes que cp1252 sí define (`📋`, `·`) hacen
    ida y vuelta idénticos; el fallo es el crash silencioso, no una salida sucia.

    Este es un criterio de la SUITE, no del linter: el bloque compartido juzga `.py`, y meter un
    parser de shell en `lint_plugin.py` le haría opinar sobre los hooks de cualquier plugin
    consumidor. Aquí se vigilan los del repo, que son los que tienen síntoma medido.
    """
    shells = _shell_versionados()
    if shells is None:
        pytest.skip("no es un checkout git")
    assert shells, "esperaba encontrar .sh versionados"
    malos = []
    for rel in shells:
        texto = open(os.path.join(ROOT, rel), encoding="utf-8").read()
        for m in PY_EN_LINEA.finditer(texto):
            if ENV_ESPERADA not in (m.group("env") or ""):
                linea = texto[:m.start()].count("\n") + 1
                malos.append(f"{rel}:{linea}")
    assert not malos, (
        f"python en línea SIN `{ENV_ESPERADA}` delante: "
        f"{', '.join(malos)}. En cp1252 revienta con UnicodeDecodeError y el `2>/dev/null || true` "
        f"del hook lo tira en silencio (CONVENTIONS regla 8, GOT-005).")


# Las cuatro formas con las que un python en línea se escapaba del criterio anterior, más las que
# ya se vigilaban. Cada entrada es (fragmento de shell, ¿es una invocación de python en línea?).
FORMAS_DE_PYTHON_EN_LINEA = [
    ("""printf '%s' "$X" | python3 -c 'import sys; print(sys.stdin.read())'""", True),
    ("""printf '%s' "$X" | python3 -c "import sys; print(sys.stdin.read())" """, True),
    ("python3 <<'PYEOF'\nimport sys\nprint(sys.stdin.read())\nPYEOF", True),
    ("""printf '%s' "$X" | python -c 'import sys; print(sys.stdin.read())'""", True),
    ("""printf '%s' "$X" | "$PY" -c 'import sys; print(sys.stdin.read())'""", True),
    ("python3 - <<'PYEOF'\nimport sys\nPYEOF", True),
    ("command -v python3 >/dev/null 2>&1 || exit 0", False),
    ("for c in python3 python; do :; done", False),
    ("""out="$(python3 "$SHARED/progress-report.py" session)" """, False),
]


@pytest.mark.parametrize("fragmento,es_invocacion", FORMAS_DE_PYTHON_EN_LINEA)
def test_el_detector_de_python_en_linea_no_se_escapa_por_la_forma_de_citar(fragmento, es_invocacion):
    """Un criterio que solo reconoce `python3 -c '…'` deja pasar cuatro formas triviales (T-05).

    Medido en la revisión (intento 3): con comillas dobles, con heredoc, con `python` sin el `3` y a
    través de una variable (`"$PY"`, que es como elige intérprete `install-tools.sh`), el
    guardarraíl anterior daba verde sin señal alguna — el hook nuevo simplemente no se vigilaba.
    Este test fija la FORMA de la invocación, no el programa: por eso la regla pasó a ser uniforme.
    """
    hallazgos = list(PY_EN_LINEA.finditer(fragmento))
    assert bool(hallazgos) is es_invocacion, (
        f"{'esperaba detectar' if es_invocacion else 'NO esperaba detectar'} "
        f"un python en línea en: {fragmento!r}")
    if es_invocacion:      # y sin la variable delante, la regla lo marca
        assert ENV_ESPERADA not in (hallazgos[0].group("env") or "")


def test_todo_python_en_linea_del_repo_lleva_la_variable_incluido_el_que_no_la_necesitaba():
    """La regla es uniforme: cuesta cero llevar la variable incluso donde el programa no lee stdin
    — evita tener que decidir, por cada python en línea nuevo, si su programa lee stdin. Decidirlo
    exige parsear el programa, y el programa se escapa por la forma de citar (ver el test de arriba).

    session-end-durable-capture T-03: `session-journal.sh` YA NO tiene los dos python en línea que
    extraían `session_id`/`reason`/`cwd` y leían `dev.json` para el opt-out — el payload entero
    viaja tal cual a `journal.py capture-end` (que decide session_id/opt-out en Python de verdad,
    no en una línea de shell), así que el recuento baja de 8 a 6. T-05 añade DOS python en línea
    nuevos a `session-context.sh` (leer `sesion.journal.replay.{budgetMs,max}` de `dev.json` y
    resumir en una línea el `bloqueado`/`errores` de `replay`, antes de componer el contexto), así
    que sube de 6 a 8. plugin-optimization T-05 mueve los DOS fragmentos en linea
    de statusline a `statusline-render.py`, cuyo arranque real y snippet UTF-8 se prueban
    en esta suite: quedan 6 fragmentos shell, todos sujetos a la misma regla. plugin-audit-2 T-25 retira
    los cuatro alias shell que el launcher nunca ejecutaba (sus cinco fragmentos vivían en
    `session-context.sh`, 4, y `subagent-progress.sh`, 1): queda 1, el de `progress-line.sh`."""
    sitios = []
    for rel in _shell_versionados() or []:
        texto = open(os.path.join(ROOT, rel), encoding="utf-8").read()
        sitios += [(rel, ENV_ESPERADA in (m.group("env") or ""))
                   for m in PY_EN_LINEA.finditer(texto)]
    assert len(sitios) == 1, f"esperaba 1 python en línea versionado, hay {len(sitios)}"
    assert all(ok for _, ok in sitios), f"sin la variable: {[r for r, ok in sitios if not ok]}"


# El snippet nombra `sys.stdin` en su `iter`, así que hay que excluirlo para que el criterio no sea
# circular. Excluir de MÁS es peor: la revisión (intento 3) midió que excluir la sentencia entera
# —o cualquier ancestro— apagaba la detección en todo el cuerpo de la función que alojase el
# snippet, justo el anti-patrón «snippet dentro de `main()`» que el linter existe para cazar.
CASOS_LEE_STDIN = [
    ("solo el snippet, sin leer nada", False, '''import sys
for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
print("hola")
'''),
    ("snippet MAL colocado dentro de main(), y lee stdin ahí mismo", True, '''import json, sys
def main():
    d = json.load(sys.stdin)
    for _s in (sys.stdin, sys.stdout, sys.stderr):
        try: _s.reconfigure(encoding="utf-8", errors="replace")
        except Exception: pass
    print(d["url"])
main()
'''),
    ("snippet bien, y ademas lee stdin", True, '''import sys
for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
print(sys.stdin.read())
'''),
    ("import sys as s", True, "import sys as s\nprint(s.stdin.read())\n"),
    ("from sys import stdin", True, "from sys import stdin\nprint(stdin.read())\n"),
    ("input()", True, "print(input('dime: '))\n"),
    ("fileinput.input()", True, "import fileinput\nfor l in fileinput.input(): print(l)\n"),
    ("solo mencionado en un docstring", False, '"""usa sys.stdin algun dia"""\nprint(1)\n'),
    ("solo mencionado en un comentario", False, "# lee de sys.stdin\nprint(1)\n"),
    ("no lo usa", False, "import sys\nprint(sys.argv)\n"),
]


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_native_durable_capture_preserves_utf8_payload(encoding, tmp_path):
    import json
    project = tmp_path / "own-capture"
    (project / "docs" / "roadmap").mkdir(parents=True)
    payload = {"session_id": "console-🐍", "reason": "other", "cwd": "proyecto-á"}
    result = subprocess.run([sys.executable, os.path.join(ROOT, "agent-kits", "shared", "journal-capture.py"),
                             "--root", str(project)], input=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                            capture_output=True, env={**os.environ, "PYTHONIOENCODING": encoding}, timeout=10)
    assert result.returncode == 0
    assert result.stdout == b"" and result.stderr == b""
    envelopes = list((project / ".claude" / "journal" / "outbox").glob("*.json"))
    assert len(envelopes) == 1
    persisted = json.loads(envelopes[0].read_text(encoding="utf-8"))
    assert persisted["session_id"] == payload["session_id"]
    assert persisted["cwd"] == payload["cwd"]


@pytest.mark.parametrize("encoding", ["cp1252", "ascii", "utf-8"])
def test_supervised_native_capture_preserves_utf8_payload(encoding, tmp_path):
    import json
    import shutil
    node = shutil.which("node")
    if not node:
        pytest.skip("native Node launcher unavailable")
    project = tmp_path / "own-supervised-capture"
    (project / "docs" / "roadmap").mkdir(parents=True)
    payload = {"session_id": "console-\U0001f40d", "reason": "other", "cwd": "proyecto-\u00e1"}
    result = subprocess.run([node, os.path.join(ROOT, "hooks", "run-hook.mjs"),
                             "session-journal.sh", "--runtime=codex"],
                            input=json.dumps(payload, ensure_ascii=False).encode("utf-8"), capture_output=True,
                            env={**os.environ, "PYTHONIOENCODING": encoding,
                                 "CUSTOM_AGENTS_PYTHON": sys.executable, "CLAUDE_PROJECT_DIR": str(project)}, timeout=8)
    assert result.returncode == 0
    assert result.stdout == b""
    assert b"UnicodeEncodeError" not in result.stderr
    assert b"customAgentsJob" not in result.stderr
    assert payload["session_id"].encode("utf-8") not in result.stderr
    envelopes = list((project / ".claude" / "journal" / "outbox").glob("*.json"))
    assert len(envelopes) == 1
    persisted = json.loads(envelopes[0].read_text(encoding="utf-8"))
    assert persisted["session_id"] == payload["session_id"]
    assert persisted["cwd"] == payload["cwd"]


@pytest.mark.parametrize("nombre,esperado,src",
                         CASOS_LEE_STDIN, ids=[c[0] for c in CASOS_LEE_STDIN])
def test_lee_stdin_no_se_apaga_por_donde_este_el_snippet(nombre, esperado, src):
    assert lee_stdin(src) is esperado, nombre


@pytest.mark.parametrize('encoding', ENCODINGS)
def test_activity_hook_consume_utf8_sin_emitir_payload(encoding, taller):
    """El modo silencioso sí procesa los IDs UTF-8: sus HMAC persistidos los vinculan."""
    import hashlib
    import hmac
    from pathlib import Path
    rel = 'agent-kits/shared/agent-activity-store.py'
    _etiqueta, args, exits, stdin = MODOS[rel][0]
    resolved = args(taller)
    result = _ejecutar(rel, resolved, stdin, encoding)
    assert result.returncode in exits
    assert result.stdout == result.stderr == b''
    state = Path(resolved[-1]) / '.claude' / 'agent-activity'
    owner = json.loads((state / 'owner.json').read_bytes())
    snapshot = json.loads((state / 'snapshot.json').read_bytes())
    assert (state / '.gitignore').read_bytes() == b'*\n'
    assert len(snapshot['records']) == 1
    record = snapshot['records'][0]
    def expected(fields):
        raw = json.dumps(fields, ensure_ascii=True, sort_keys=True,
            separators=(',', ':'), allow_nan=False).encode('utf-8')
        return hmac.new(bytes.fromhex(owner['scope_id']), raw, hashlib.sha256).hexdigest()
    assert record['session_key'] == expected(['claude', 'session', 'consola-🐛'])
    assert record['agent_key'] == expected(['claude', 'subagent', 'consola-🐛', 'agente-👍'])
    assert record['runtime'] == 'claude' and record['scope'] == 'subagent'
    assert record['role'] == 'implementer' and record['event'] == 'response_started'
    assert record['source'] == 'native_hook'


@pytest.mark.parametrize('encoding', ENCODINGS)
def test_commit_selection_emite_veredicto_ascii_sin_payload(encoding, taller):
    """Un snapshot UTF-8 de forma inválida devuelve el veredicto cerrado, no el payload."""
    rel = 'agent-kits/shared/commit-selection.py'
    _etiqueta, args, exits, stdin = MODOS[rel][0]
    result = _ejecutar(rel, args(taller), stdin, encoding)
    assert result.returncode in exits
    assert result.stderr == b''
    assert result.stdout == b'{"valido":false,"motivos":[{"code":"invalid_snapshot"}]}\n'


def test_exencion_solo_para_el_comprobador_fijado_por_sha(tmp_path, monkeypatch):
    from pathlib import Path
    rel = "agent-kits/shared/redact_comprobador.py"
    copia = tmp_path / rel
    ficha = copia.parent / "fixtures/redaction-server-copy.json"
    ficha.parent.mkdir(parents=True)
    shutil.copyfile(Path(ROOT) / rel, copia)
    shutil.copyfile(Path(ROOT) / ficha.relative_to(tmp_path), ficha)
    otro = "scripts/redact_comprobador.py"
    (tmp_path / "scripts").mkdir()
    shutil.copyfile(copia, tmp_path / otro)
    listado = subprocess.CompletedProcess([], 0, (rel + "\0" + otro + "\0").encode())
    monkeypatch.setattr(subprocess, "run", lambda *args, **kwargs: listado)
    assert versionados(tmp_path) == [otro]
    copia.write_bytes(copia.read_bytes() + b"# mutante\n")
    assert versionados(tmp_path) == [rel, otro]
