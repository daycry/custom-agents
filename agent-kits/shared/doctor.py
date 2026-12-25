#!/usr/bin/env python3
"""
doctor.py — diagnóstico DETERMINISTA y SIN EFECTOS de la instalación del plugin en un proyecto
(agent-kits/shared: lo invocan el comando `/doctor` y el paso 0 de `/setup`).

Ocho bloques, un veredicto por línea (✅ ok · ⚠️ aviso · ❌ error · ℹ️ informativo) y, en TODA
línea ⚠️/❌, el **arreglo sugerido** en llano:

  a) herramientas  `python3` (≥ 3.9), `git`, `bash`, `jq` (opcional: la statusline lo usa con
                   fallback a `python3`), `node`/`npm` (opcional: skill `to-pdf`), Playwright
                   (opcional: agente `qa`; `~/.claude/tool-cache/qa/node_modules/@playwright`).
  b) plugin        raíz resuelta (`--plugin-root` → `CLAUDE_PLUGIN_ROOT` → padre de
                   `agent-kits/shared` → `find` sobre `$PWD/.claude` y `$HOME/.claude`); **cómo está
                   instalado** (`modo_instalacion`: `plugin` si la raíz cuelga de
                   `<CLAUDE_CONFIG_DIR>/plugins/cache/` o está en el registro, `copia` si la raíz es
                   un `.claude/` sin registro, `desconocido` en un checkout de desarrollo) y
                   **registro del plugin** (`installed_plugins.json` / `enabledPlugins` del scope:
                   dónde está dado de alta, ❌ si `enabledPlugins` lo tiene en `false`); hooks de
                   `hooks/hooks.json` (JSON válido; cada script existe → ❌ si no, y es ejecutable
                   → ⚠️ si no; reutiliza `lint_hook_commands` de `scripts/lint_plugin.py` si está,
                   comprobación local equivalente si no) — **en modo copia esa fila es ⚠️ pase lo que
                   pase**: Claude Code no lee `hooks/hooks.json` fuera de un plugin instalado, así que
                   el ✅ de antes era un falso positivo; statusline configurada o no (informativo).
  c) configs       `.claude/rates.json` (JSON válido; `precioTokens` a 0 o sin `verificado…` →
                   ⚠️ «a verificar» con la skill `rates-verify`), `.claude/dev.json` (JSON válido;
                   clave desconocida → ⚠️; valor fuera de vocabulario → ❌ con el valor esperado;
                   `modelos` resueltos con `model-tier.py --all --json` y sus avisos),
                   `.claude/jira.json` y `.claude/confluence.json` (si `enabled: true`, campos
                   obligatorios presentes; fichero ausente → «no configurado» informativo).
  d) estado        marcadores huérfanos de `usage-state.json` (`usage-meter.py status`), iniciativas
                   `en-progreso` (`progress-report.py active`) y último informe de `evals/reports/`.
  h) capacidades   (registro opcional, `agent-kits/shared/capabilities.py`, T-09/T-13, CA-14): una
                   fila por cada capacidad registrada — SIN código específico por capacidad aquí;
                   todo llega por el contrato `{id, config_path, enabled, health, doctor, setup_step}`
                   (id que da nombre a la fila, sea cual sea). Config
                   inválida (p. ej. `taxonomy.json` roto) → ❌ con fichero+detalle+arreglo;
                   desactivada → ℹ️ (y OMITIDA si su `config_path` no existe en el proyecto: opt-in
                   sin configurar = cero impacto, salvo `--verbose`/`--all`); activa con backend
                   declarado → comprobación de red EN VIVO vía
                   el adaptador de esa capacidad (`health()`/`verify()`, cargado genéricamente por
                   `type` como hace `knowledge-sync.py`): ✅ sano sin desfase, ⚠️ export atrasado
                   (con el remedio que nombra `verify()`, nunca lo ejecuta) o degradado/error, ℹ️
                   sin conexión o timeout (normal con el stack externo apagado); activa sin backend
                   declarado → el texto genérico `doctor` de la capacidad, sin red.
  e) memoria       salud de la memoria técnica (memory-retrieval T-10 — hasta entonces `/doctor` daba
                   «Instalación sana» con 0 entradas de journal, sin contar las curadas ni validar nada):
                   entradas CURADAS de `docs/knowledge/{adr,gotchas,lessons}` por familia y por `estado`
                   (✅; carpeta vacía → ℹ️; sin carpeta → ℹ️ «un proyecto recién instalado nace sin
                   memoria»); índice `README.md` (biyección ficheros ↔ filas, enlaces y «Área» con
                   `lint_knowledge_index`, copia LITERAL —bloque `--8<--`, identidad con test— del criterio
                   de `scripts/lint_plugin.py`: el MISMO que el linter y `tests/test_knowledge_index.py`,
                   también si `plugin_root` resuelve a una copia instalada anterior) → ❌ nombrando fichero/ID (sin índice
                   FTS5 que comprobar desde plugin-audit-2 T-28: `knowledge-find.py` recorre los ficheros);
                   journal (`docs/knowledge/journal/`): ⚠️ a 0 entradas CON memoria curada presente
                   (la episódica no se está escribiendo), ℹ️ en cualquier otro caso; y
                   `docs/roadmap/CALIBRATION.md`: ⚠️ si lleva > CALIBRACION_DIAS_MAX días sin fila y hay
                   iniciativas cerradas (`estado: completado`) después, diciendo cuántas y cuáles.
                   Solo ❌ el índice inválido; el resto son ⚠️ con su arreglo: si todo es rojo, la
                   gente lo ignora.
  f) versión       `version` de `plugin.json` frente a `.claude/.plugin-version-seen` si existe.
                   **SIN RED**: no consulta marketplace, GitHub ni npm, así que solo dice «versión X;
                   la última vez que se vio este proyecto era Y» (o «sin registro»). NUNCA afirma
                   que haya una actualización disponible — no tiene forma de saberlo.
  g) Journal       (session-end-durable-capture T-06) LEE `journal.py status --json` (nunca
                   reimplementa la cola, CA-10): contadores outbox/processing/done/dead-letter,
                   degradaciones (`durabilidad`/`permisos`/`reclamacion`) y backoff pendiente
                   (⚠️ con el remedio nombrado: `replay --reintentar-dead-letter`,
                   `replay --reintentar-ahora`); huérfanas (⚠️ con `journal.py recover`); triage
                   del «Hook cancelled»: envelope/entrada pendiente de la sesión → aviso del
                   runtime SIN pérdida (ℹ️), ni envelope ni huérfana conocida → sugiere `recover`
                   para descartar pérdida (ℹ️), huérfana confirmada → PÉRDIDA POSIBLE (⚠️). Sin
                   `.claude/journal/` → informativo (normal en un proyecto recién instalado).

  i) automatizaciones  (D-087) clave aparte `automatizaciones` del `--json` y sección propia del MD, FUERA de
                   los ocho bloques (no suma ✅/⚠️/❌ ni cambia el exit): una fila por hook de `hooks/hooks.json`,
                   por `statusLine` (ajustes de proyecto, locales y de usuario) y por workflow de
                   `.github/workflows/`, con `fuente`, `alcance`, `fecha_fuente` (mtime de la config, NO de una
                   ejecución), `estado` (`configurado` · `no_configurado` · `no_cargado` · `roto`) y `firma_fallo`.
                   `ejecucion` es siempre `no_verificada`: doctor no observa despachos ni consulta CI remoto, así
                   que nunca afirma que algo esté «vivo» por estar configurado.

**No escribe nada en el proyecto** (ni configs, ni estado, ni caché): es un diagnóstico de solo
lectura, así que se puede lanzar sin miedo tantas veces como haga falta.

Uso:
  doctor.py [--root DIR] [--plugin-root DIR] [--json|--panel-json] [--verbose|--all] [--hoy AAAA-MM-DD]
  --panel-json: proyección portable acotada para el panel, con fecha y alcance; omite datos libres.
  --runtime codex|opencode: contexto declarado del proyecto; sin red adicional por defecto.
  --probe-ollama URL: opt-in local HTTP /api/ps (2 s, sin proxies/redirects), sin inferencia.
  (`--hoy` fija la fecha de referencia de la antigüedad de CALIBRATION.md; default: hoy. Para tests.)
Exit:
  0  sin ❌ (los ⚠️/ℹ️ no bloquean: el plugin degrada, no rompe)
  1  al menos un ❌
  2  error de USO: `--root`/`--plugin-root` que no existen como directorio
"""
import argparse
import datetime
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time

# Consola Windows (cp1252) o tuberías: reconfigurar ANTES de leer o imprimir nada (GOT-005).
for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001 — sin reconfigure, ya leído o None (capsys, pythonw)

# Los programas externos se buscan solo en las carpetas absolutas del PATH.
vars(os).setdefault("_entorno_del_usuario", {
    k: os.environ.get(k) for k in ("PATH", "NoDefaultCurrentDirectoryInExePath")})
os.environ.update(NoDefaultCurrentDirectoryInExePath="1", PATH=os.pathsep.join(d for d in (
    e.strip('"') if os.name == "nt" else e for e in os.environ.get("PATH", os.defpath).split(os.pathsep))
    if os.path.isabs(d)) or os.sep)

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True

OK, AVISO, ERROR, INFO = "ok", "aviso", "error", "info"
ICONO = {OK: "✅", AVISO: "⚠️", ERROR: "❌", INFO: "ℹ️"}
ORDEN = (OK, AVISO, ERROR, INFO)

TIMEOUT = 20                     # los scripts hermanos son locales y deterministas
HOOK_PATH_RE = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/([^\s\"']+)")
BACKTICK_RE = re.compile(r"`([^`]+)`")

# --- vocabulario de .claude/dev.json (regla 9 de docs/CONVENTIONS.md) -------------------
DEV_BOOLES = ("tdd", "worktree", "subagentes", "constitucion", "statusline", "paralelismo")
DEV_LENTES = ("auto", "siempre", "nunca")
DEV_GUARDRAIL_REGLAS = ("alcance", "ramaPrincipal", "git")
DEV_SESION_CLAVES = ("indice", "journal", "memoria", "captura", "resumen", "actividad", "contextoFichero")
                                                                              # captura/resumen: log crudo del turno y resumen por IA opt-in (memory-retrieval T-11/T-13)
DEV_CLAVES = set(DEV_BOOLES) | {"guardrails", "revision", "sesion", "modelos", "tests", "perfil",
                                "alcance"}   # alcance.excluir: globs aditivos de scope-check.py (regla 9)

JIRA_OBLIGATORIOS = ("cloudId", "granularidad", "assignee", "alCubrirJornada")
CONFLUENCE_OBLIGATORIOS = ("cloudId", "spaceKey", "anchor", "home")

PLAYWRIGHT_REL = os.path.join(".claude", "tool-cache", "qa", "node_modules", "@playwright")

# --- registro real del plugin en Claude Code (installer-registro-real T-05) ---------------
# Claude Code solo carga hooks, statusline y el namespace `/custom-agents:` de un plugin
# INSTALADO (registrado en `plugins/installed_plugins.json` + `enabledPlugins`). Un bundle
# copiado a `.claude/` tiene los mismos ficheros y ninguna de esas tres cosas: mirar solo que
# `hooks/hooks.json` exista daba un ✅ que no se correspondía con nada.
PLUGIN_NOMBRE = "custom-agents"
PLUGIN_PREFIJO = PLUGIN_NOMBRE + "@"
MARKETPLACE = "daycry"           # el marketplace que publica ESTE plugin
ADAPTADOR_OPENCODE = "custom-agents"   # paquete V2 registrado en `plugins` de `opencode.json`
ARREGLO_INSTALAR = ("npx @daycry/custom-agents install -p claude-code  (o, dentro de Claude Code, "
                    "`/plugin marketplace add daycry/custom-agents` + `/plugin install custom-agents`)")

# --- nombre REAL de los comandos (plugin-refactor T-12, hueco E5) -------------------------
# Instalado como plugin, Claude Code antepone el espacio de nombres del plugin al nombre del
# comando: `/custom-agents:dev-cycle`. La forma corta `/dev-cycle` solo funciona con el bundle
# copiado en `.claude/commands/`, y en una instalación de marketplace da «Unknown command».
# La doc VIVA (la que se lee para usar el plugin hoy) tiene que citar la forma que funciona; los
# registros fechados (roadmap, knowledge, CHANGELOG) NO se reescriben (S-5).
COMANDO_NAMESPACE = PLUGIN_NOMBRE + ":"
DOC_VIVA = ("README.md", "README.es.md", "docs/INSTALL.md", "docs/en/INSTALL.md",
            "docs/README.md", "docs/en/README.md", "CLAUDE.md")

# Scopes de plugin que Claude Code documenta (`claude plugin install|enable|disable --scope`) y
# el orden en que MANDAN. `enabledPlugins` se puede escribir en cualquier fichero de ajustes
# (`settings-reference#enabledplugins`: «Scope: Any file») y la pila de precedencia es la de
# `settings#settings-precedence`: «Managed > command line > Project local > Shared project > User».
# La línea de comandos no deja rastro en disco, así que no se puede diagnosticar; los otros cuatro
# niveles sí, y son los que se leen aquí.
SCOPES = ("user", "project", "local")
ORDEN_SCOPES = ("managed", "local", "project", "user")   # de más a menos mandón

# --- memoria técnica (memory-retrieval T-10) ---------------------------------------------
KNOWLEDGE_CARPETAS = (("adr", "ADR"), ("gotchas", "gotcha"), ("lessons", "lección"))
CALIBRACION_DIAS_MAX = 14        # días sin fila en CALIBRATION.md que, con iniciativas cerradas después, son ⚠️
FECHA_RE = re.compile(r"(\d{4}-\d{2}-\d{2})")


# ------------------------------------------------------------------ utilidades

def _which(nombre):
    """`shutil.which` que solo devuelve rutas absolutas."""
    ruta = shutil.which(nombre)
    if ruta and not os.path.isabs(ruta):
        ruta = shutil.which(nombre, path=os.environ["PATH"] + os.pathsep + os.curdir)
    return ruta if ruta and os.path.isabs(ruta) else None


def linea(estado, que, detalle="", arreglo=""):
    """Una fila del informe. `arreglo` es OBLIGATORIO en ⚠️/❌ (lo comprueban los tests)."""
    return {"estado": estado, "que": que, "detalle": detalle, "arreglo": arreglo}


def _leer_json(path):
    """(datos, error_legible). Fichero ausente → (None, None)."""
    if not os.path.isfile(path):
        return None, None
    try:
        with open(path, encoding="utf-8-sig") as fh:
            return json.load(fh), None
    except (ValueError, UnicodeDecodeError) as e:
        return None, f"no es JSON válido ({e.__class__.__name__}: {e})"
    except OSError as e:
        return None, f"no se puede leer ({e.__class__.__name__})"


def _correr(cmd, cwd=None):
    """(stdout, ok). Nunca lanza: un script hermano ausente o roto degrada a (\"\", False)."""
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=TIMEOUT)
        return r.stdout, r.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return "", False


def _json_de(salida):
    try:
        return json.loads(salida)
    except (ValueError, TypeError):
        return None


def es_plugin(root):
    """Una raíz de plugin tiene, al menos, `agents/` o `skills/` (instalaciones parciales incluidas)."""
    return bool(root) and os.path.isdir(root) and (
        os.path.isdir(os.path.join(root, "agents")) or os.path.isdir(os.path.join(root, "skills")))


def localizar_plugin(explicito=None):
    """`--plugin-root` → `CLAUDE_PLUGIN_ROOT` → padre de agent-kits/shared → `find` en
    `$PWD/.claude` y `$HOME/.claude` (misma precedencia que model-tier.py, regla 5)."""
    if explicito:
        return explicito if es_plugin(explicito) else None
    for cand in (os.environ.get("CLAUDE_PLUGIN_ROOT"), os.path.dirname(os.path.dirname(HERE))):
        if es_plugin(cand):
            return cand
    for base in (os.path.join(os.getcwd(), ".claude"), os.path.join(os.path.expanduser("~"), ".claude")):
        if not os.path.isdir(base):
            continue
        salida, _ok = _correr(["find", base, "-type", "d", "-path", "*agent-kits/shared"])
        for ln in salida.splitlines():
            cand = os.path.dirname(os.path.dirname(ln.strip()))
            if es_plugin(cand):
                return cand
    return None


def _cargar_linter(plugin_root):
    """`scripts/lint_plugin.py` del plugin como módulo (sin efectos) o None: reutilizamos su
    `lint_hook_commands` para no tener dos criterios de «hook roto» en el repo."""
    if not plugin_root:
        return None
    path = os.path.join(plugin_root, "scripts", "lint_plugin.py")
    if not os.path.isfile(path):
        return None
    previo = sys.dont_write_bytecode
    sys.dont_write_bytecode = True          # importar no debe dejar `__pycache__` (solo lectura)
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("lint_plugin_doctor", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod if hasattr(mod, "lint_hook_commands") else None
    except Exception:            # noqa: BLE001 — el doctor degrada a su comprobación local
        return None
    finally:
        sys.dont_write_bytecode = previo


def _hooks_local(plugin_root, cmds, origen):
    """Comprobación equivalente a `lint_hook_commands` cuando el linter no está disponible."""
    errs, warns = [], []
    for cmd in cmds:
        for rel in HOOK_PATH_RE.findall(cmd):
            fp = os.path.join(plugin_root, rel)
            if not os.path.isfile(fp):
                errs.append(f"{origen}: el command referencia `{rel}`, que no existe")
            elif not os.access(fp, os.X_OK):
                warns.append(f"{origen}: `{rel}` no es ejecutable (chmod +x recomendado; se lanza con `bash`)")
    return errs, warns


def _rel_de(msg):
    m = BACKTICK_RE.search(msg)
    return m.group(1) if m else ""


# ------------------------------------------------------------------ a) herramientas

def _herramientas_basicas():
    """python3/git/bash: obligatorias (o casi) para que el plugin funcione."""
    ls = []
    v = sys.version_info
    ver = f"{v.major}.{v.minor}.{v.micro}"
    if v >= (3, 9):
        ls.append(linea(OK, "python3", f"{ver} (≥ 3.9)"))
    else:
        ls.append(linea(ERROR, "python3", f"{ver} — el plugin necesita 3.9+",
                        "instala Python 3.9 o superior; sin él los scripts deterministas no corren"))

    if _which("git"):
        ls.append(linea(OK, "git", "en PATH"))
    else:
        ls.append(linea(AVISO, "git", "no está en PATH",
                        "instala git: sin él no hay ramas, `scope-check.py`, hotspots de "
                        "`code-health` ni ficheros tocados en el journal (el resto sigue funcionando)"))

    if _which("bash"):
        ls.append(linea(OK, "bash", "en PATH"))
    else:
        ls.append(linea(AVISO, "bash", "no está en PATH",
                        "instala bash: los hooks de `hooks/` se lanzan con `bash` y sin él no informan"))
    return ls


def _herramientas_opcionales():
    """jq/node-npm/Playwright: opcionales, solo informan si faltan."""
    ls = []
    if _which("jq"):
        ls.append(linea(OK, "jq", "en PATH (opcional)"))
    else:
        ls.append(linea(INFO, "jq", "no está (opcional)",
                        "no hace falta: la statusline usa `python3` como alternativa"))

    node, npm = _which("node"), _which("npm")
    if node and npm:
        ls.append(linea(OK, "node/npm", "en PATH (opcional)"))
    elif not node:
        # Los hooks del plugin se lanzan con `node hooks/run-hook.mjs`: sin node ninguno arranca y cada
        # uno da «command not found» (exit 127). El ciclo local no se bloquea, pero se pierden journal,
        # índice de sesión, progreso en vivo y las guardias (auditoría 2026-11-09, menores).
        ls.append(linea(AVISO, "node/npm", "falta node: los hooks del plugin no arrancan (cada uno da "
                        "«command not found»; no bloquea el trabajo, pero no hay journal, índice de "
                        "sesión, progreso en vivo ni guardias)",
                        "instala node (v18 o superior) y reinicia la sesión; npm solo lo necesita la skill `to-pdf`"))
    else:
        falta = " y ".join(x for x, p in (("node", node), ("npm", npm)) if not p)
        ls.append(linea(INFO, "node/npm", f"falta {falta} (opcional)",
                        "solo lo necesita la skill `to-pdf` (Chromium headless); instálalo si vas a "
                        "exportar PDF"))

    pw = os.path.join(os.path.expanduser("~"), PLAYWRIGHT_REL)
    if os.path.isdir(pw):
        ls.append(linea(OK, "Playwright", "caché de herramientas presente (opcional)"))
    else:
        ls.append(linea(INFO, "Playwright", "no instalado (opcional)",
                        "solo lo necesita el agente `qa` para E2E en local; lo instala él la primera vez"))
    return ls


def bloque_herramientas():
    ls = _herramientas_basicas() + _herramientas_opcionales()
    return {"clave": "herramientas", "titulo": "Herramientas", "lineas": ls}


# ------------------------------------------------------------------ b) plugin

def _bloque_plugin_raiz(plugin_root, modo=None):
    """Línea OK con el recuento de agentes/skills/comandos de la raíz del plugin."""
    n = {}
    for k, sub, pred in (("agentes", "agents", lambda p: p.endswith(".md")),
                         ("comandos", "commands", lambda p: p.endswith(".md")),
                         ("skills", "skills", None)):
        d = os.path.join(plugin_root, sub)
        try:
            entradas = os.listdir(d)
        except OSError:
            n[k] = 0
            continue
        n[k] = len([e for e in entradas if pred(e)]) if pred else \
            len([e for e in entradas if os.path.isdir(os.path.join(d, e))])
    return [linea(OK, "raíz del plugin", f"{plugin_root} · {n['agentes']} agentes · "
                                         f"{n['skills']} skills · {n['comandos']} comandos"
                                         + (f" · instalación: {modo}" if modo else ""))]


def _handlers_de_grupo(g):
    """Handlers de un grupo de `hooks/hooks.json`, o None si el grupo no es válido.

    Mismo criterio que `scripts/lint_plugin.py` (T-09): un grupo vale solo si es un objeto cuyo `hooks`
    es una lista no vacía de objetos; `hooks: null` ya no lanza `TypeError` (T-09 fix1)."""
    handlers = g.get("hooks") if isinstance(g, dict) else None
    if isinstance(handlers, list) and handlers and all(isinstance(h, dict) for h in handlers):
        return handlers
    return None


def _grupo_invalido(evento, n):
    return (f"hooks/hooks.json [{evento}] grupo {n}: `hooks` debe ser una lista no vacía "
            f"de handlers (objetos)")


def _bloque_plugin_hooks_recorrer(plugin_root, datos):
    """Recorre `hooks.hooks` y devuelve (eventos, errs, warns, fuente, invalidos).

    `invalidos` son los errores de forma del registro (evento que no es lista, grupo sin handlers); `errs`
    y `warns`, los de los scripts que citan los handlers válidos."""
    linter = _cargar_linter(plugin_root)
    eventos, errs, warns, invalidos = [], [], [], []
    for evento, grupos in datos["hooks"].items():
        if not isinstance(grupos, list):
            invalidos.append(f"hooks/hooks.json [{evento}]: `{evento}` debe ser una lista de grupos")
            continue
        cmds = []
        for n, g in enumerate(grupos, 1):
            handlers = _handlers_de_grupo(g)
            if handlers is None:
                invalidos.append(_grupo_invalido(evento, n))
                continue
            for h in handlers:
                if h.get("type") == "command":
                    # --8<-- hook_cmd_con_args (cmds desde command+args) — REPLICADO LITERAL en scripts/lint_plugin.py y en agent-kits/shared/doctor.py
                    args = h.get("args") if isinstance(h.get("args"), list) else []
                    cmds.append(" ".join([str(h.get("command", ""))] + [str(a) for a in args]))
                    # --8<-- fin hook_cmd_con_args
        eventos.append(f"{evento} ({len(cmds)})")
        fn = linter.lint_hook_commands if linter else _hooks_local
        e, w = fn(plugin_root, cmds, f"hooks/hooks.json [{evento}]")
        errs.extend(e)
        warns.extend(w)
    fuente = "criterio de `lint_plugin.py`" if linter else "comprobación local (linter no disponible)"
    return eventos, errs, warns, fuente, invalidos


def _avisos_hooks_lineas(errs, warns):
    ls = []
    for msg in errs:
        rel = _rel_de(msg)
        ls.append(linea(ERROR, "hook sin script", msg,
                        f"falta `{rel}`: reinstala o actualiza el plugin (`claude plugin update "
                        f"custom-agents`); un hook roto es una pieza muerta"))
    for msg in warns:
        rel = _rel_de(msg)
        ls.append(linea(AVISO, "hook no ejecutable", msg,
                        f"`chmod +x {rel}` (y `git update-index --chmod=+x {rel}` si lo versionas)"))
    return ls


def _bloque_plugin_hooks_lineas(eventos, errs, warns, fuente, modo="plugin", invalidos=()):
    """Traduce el recuento de eventos/errores/avisos a líneas del informe.

    `modo` es el de `modo_instalacion()`: **en modo copia el ✅ no se puede dar**, por muy bien que
    esté `hooks/hooks.json`, porque Claude Code no lo lee fuera de un plugin instalado. Lo mismo
    en modo `inactivo`: registrado pero apagado (o caché sin alta) tampoco carga hooks.
    """
    ls = []
    if modo == "copia":
        ls.append(linea(AVISO, "hooks registrados",
                        f"{' · '.join(eventos) or 'ninguno'} declarados en `hooks/hooks.json`, pero el "
                        f"bundle está copiado a `.claude/`: Claude Code NO lee `hooks/hooks.json` fuera "
                        f"de un plugin — hooks, statusline y namespace no disponibles ({fuente})",
                        ARREGLO_INSTALAR))
    elif modo == "inactivo":
        ls.append(linea(AVISO, "hooks registrados",
                        f"{' · '.join(eventos) or 'ninguno'} declarados en `hooks/hooks.json`, pero el "
                        f"plugin NO está activo en el registro (ver «registro del plugin»): Claude Code "
                        f"no carga sus hooks ({fuente})",
                        "activa el plugin (`/plugin enable custom-agents@daycry` o `true` en "
                        "`enabledPlugins`); si no llegó a instalarse, " + ARREGLO_INSTALAR))
    elif not errs and not warns and not invalidos:
        ls.append(linea(OK, "hooks registrados", f"{' · '.join(eventos) or 'ninguno'} — todos "
                                                 f"existen y son ejecutables ({fuente})"))
    else:
        ls.append(linea(INFO, "hooks registrados", f"{' · '.join(eventos) or 'ninguno'} ({fuente})"))
    ls.extend(linea(ERROR, "registro de hooks inválido", msg,
                    "restaura `hooks/hooks.json` del plugin (`claude plugin update custom-agents`): ese "
                    "evento o grupo no dispara ningún hook") for msg in invalidos)
    ls.extend(_avisos_hooks_lineas(errs, warns))
    return ls


def _bloque_plugin_hooks(plugin_root, modo="plugin"):
    """Líneas de `hooks/hooks.json`: registro global y sus scripts/permisos."""
    hpath = os.path.join(plugin_root, "hooks", "hooks.json")
    datos, err = _leer_json(hpath)
    if err:
        return [linea(ERROR, "hooks/hooks.json", err,
                      "restaura el fichero del plugin (`claude plugin update`) o corrige el JSON: "
                      "con él roto ningún hook informativo se registra")]
    if datos is None:
        return [linea(AVISO, "hooks/hooks.json", "no existe",
                      "instalación parcial: reinstala el plugin si esperabas los hooks de progreso "
                      "y de bitácora (el ciclo funciona sin ellos, sin avisos en vivo)")]
    if not isinstance(datos.get("hooks"), dict):
        return [linea(ERROR, "hooks/hooks.json", "falta la raíz `hooks` (objeto evento → grupos)",
                      "restaura el fichero del plugin: el registro de hooks es inválido tal cual está")]
    eventos, errs, warns, fuente, invalidos = _bloque_plugin_hooks_recorrer(plugin_root, datos)
    return _bloque_plugin_hooks_lineas(eventos, errs, warns, fuente, modo, invalidos)


def claude_config_dir():
    """Config de Claude Code: `CLAUDE_CONFIG_DIR` si está, `~/.claude` si no (igual que el
    instalador, `install/providers.mjs`)."""
    return os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")


def _entradas_plugin(datos, *claves):
    """Claves `custom-agents@<marketplace>` dentro de `datos[clave1][clave2]…`, con su valor."""
    cur = datos
    for k in claves:
        if not isinstance(cur, dict):
            return {}
        cur = cur.get(k)
    if not isinstance(cur, dict):
        return {}
    return {k: v for k, v in cur.items() if str(k).startswith(PLUGIN_PREFIJO)}


def clave_plugin(plugin_root=None, cfg=None):
    """Clave EXACTA del plugin diagnosticado (`custom-agents@<marketplace>`).

    Se deduce del caché cuando la raíz cuelga de `<cfg>/plugins/cache/<marketplace>/custom-agents/…`
    y, si no, es la del marketplace que publica este plugin. Importa porque un
    `custom-agents@<otro>` en el registro **no dice nada** de este: mirarlo era el falso positivo
    (y el falso negativo) de la primera versión.
    """
    cfg = cfg or claude_config_dir()
    if plugin_root:
        cache = os.path.abspath(os.path.join(cfg, "plugins", "cache"))
        raiz = os.path.abspath(plugin_root)
        if os.path.normcase(raiz).startswith(os.path.normcase(cache) + os.sep):
            partes = raiz[len(cache) + 1:].split(os.sep)
            if len(partes) >= 2 and partes[1] == PLUGIN_NOMBRE:
                return PLUGIN_NOMBRE + "@" + partes[0]
    return PLUGIN_PREFIJO + MARKETPLACE


def _ruta_real(p):
    """Ruta absoluta con los enlaces RESUELTOS (junction, `subst`, symlink), o la absoluta si no
    se puede resolver: la misma carpeta vista por dos nombres tiene que casar."""
    try:
        return os.path.realpath(os.path.abspath(p))
    except (OSError, ValueError):
        try:
            return os.path.abspath(p)
        except (OSError, ValueError):
            return ""


def _clave_ruta(p):
    """Identidad comparable de una ruta (para casar y para deduplicar)."""
    return os.path.normcase(_ruta_real(p)) if isinstance(p, str) and p else ""


def _misma_ruta(a, b):
    """¿Son la misma carpeta? Un valor que NO sea cadena (un `projectPath` con un número, una
    lista, `null`) no casa con nada y **no lanza**: un fichero del usuario mal formado no puede
    tumbar `/doctor` entero, que es justo cuando se usa. Igual que `mismaRuta` en `install.mjs`."""
    if not isinstance(a, str) or not isinstance(b, str) or not a or not b:
        return False
    return _clave_ruta(a) == _clave_ruta(b)


def _fuentes_de_entradas(entradas, path, clave, project):
    fuentes = []
    for e in entradas:
        e = e if isinstance(e, dict) else {}
        bruto = e.get("scope")
        scope = bruto if bruto in SCOPES else None
        ruta_proj = e.get("projectPath")
        if scope is None:
            aplica, motivo = False, f"scope desconocido (`{bruto!r}`): no cuenta como alta"
        elif scope == "user":
            aplica, motivo = True, ""
        elif not isinstance(ruta_proj, str):
            # `projectPath` con un número, una lista o ausente: la entrada no se puede atribuir a
            # NINGUNA carpeta. Se descarta con aviso; antes `os.path.abspath()` lanzaba y el
            # informe entero se quedaba sin salir (exit 1 con stdout vacío).
            aplica = False
            motivo = (f"`projectPath` no es una cadena ({json.dumps(ruta_proj, default=str)}): "
                      f"la entrada no se puede atribuir a esta raíz")
        else:
            aplica = _misma_ruta(ruta_proj, project)
            motivo = "" if aplica else f"alta de otro proyecto ({ruta_proj})"
        fuentes.append({"fichero": path, "scope": scope or "desconocido", "scope_bruto": bruto,
                        "scope_desconocido": scope is None, "clave": clave,
                        "fuente": "installed_plugins.json", "habilitado": None, "valor": None,
                        "invalido": False, "aplica": aplica, "motivo": motivo})
    return fuentes


def _fuentes_instalados(path, clave, project):
    """Entradas de `installed_plugins.json` para `clave`, con el scope que ellas mismas declaran.

    Una entrada de scope `project` **o `local`** vale para SU proyecto (`projectPath`), no para
    cualquiera: un alta hecha desde otro repo no dice nada de esta raíz. Un `scope` que no sea
    ninguno de los tres documentados NO cuenta (antes caía a `user`, el lado permisivo: una
    entrada ajena valía para todos) y se avisa.
    """
    datos, _err = _leer_json(path)
    if not isinstance(datos, dict):
        return []
    nodo = datos.get("plugins")
    if not isinstance(nodo, dict) or clave not in nodo:
        return []
    entradas = nodo[clave]
    if isinstance(entradas, dict):
        entradas = [entradas]
    if not isinstance(entradas, list):
        return []
    return _fuentes_de_entradas(entradas, path, clave, project)


def _fuentes_enabled(path, scope, clave):
    """`enabledPlugins[clave]` de un `settings.json`.

    Solo `true` es alta; `false` es apagado explícito; **cualquier otro valor** (`0`, `null`,
    `"false"`) es un valor inválido: se avisa y no cuenta como alta.
    """
    datos, _err = _leer_json(path)
    if not isinstance(datos, dict):
        return []
    nodo = datos.get("enabledPlugins")
    if not isinstance(nodo, dict) or clave not in nodo:
        return []
    v = nodo[clave]
    valor = v if isinstance(v, bool) else None
    return [{"fichero": path, "scope": scope, "clave": clave, "fuente": "enabledPlugins",
             "habilitado": valor, "valor": valor, "invalido": not isinstance(v, bool),
             "bruto": v, "aplica": True, "motivo": ""}]


def managed_settings_path():
    """`managed-settings.json` de la plataforma (ajustes impuestos por la organización), o `""`.

    Rutas de `settings#settings-files`: `/Library/Application Support/ClaudeCode/` en macOS,
    `/etc/claude-code/` en Linux y WSL, `C:\\ProgramData\\ClaudeCode\\` en Windows. Está POR ENCIMA
    de todo lo demás en la pila de precedencia, así que si existe se lee; si el sistema no es
    ninguno de los tres (o la ruta no se puede resolver) se devuelve `""` y el diagnóstico sigue
    con los tres niveles de usuario, que es lo que hay.
    """
    if sys.platform == "darwin":
        cand = "/Library/Application Support/ClaudeCode/managed-settings.json"
    elif os.name == "nt":
        base = os.environ.get("PROGRAMDATA") or "C:\\ProgramData"
        cand = os.path.join(base, "ClaudeCode", "managed-settings.json")
    else:
        cand = "/etc/claude-code/managed-settings.json"
    try:
        return cand if os.path.isfile(cand) else ""
    except OSError:
        return ""


def _niveles_settings(project, cfg):
    """Los ficheros de ajustes que se leen, **de menos a más mandón**, ya deduplicados.

    `user` (`<cfg>/settings.json`) · `project` (`<proyecto>/.claude/settings.json`) · `local`
    (`<proyecto>/.claude/settings.local.json`, donde escribe `claude plugin disable --scope local`)
    · `managed` (el de la plataforma, si existe).

    Con `CLAUDE_CONFIG_DIR` apuntando al `.claude/` del proyecto, `user` y `project` son el MISMO
    fichero: se cuenta una vez, con el scope más específico (el informe listaba el mismo fichero
    dos veces, con dos scopes, como si fueran dos altas).
    """
    candidatos = [("user", os.path.join(cfg, "settings.json")),
                  ("project", os.path.join(project, ".claude", "settings.json")),
                  ("local", os.path.join(project, ".claude", "settings.local.json"))]
    gestionado = managed_settings_path()
    if gestionado:
        candidatos.append(("managed", gestionado))
    vistos = {}
    for scope, path in candidatos:
        clave = _clave_ruta(path) or path
        # El último gana el nombre: los candidatos van de menos a más específico, así que un
        # fichero compartido entre dos niveles se queda con el que más manda.
        vistos[clave] = (scope, path)
    return list(vistos.values())


def _estado_de_fuentes(clave, fuentes):
    aplican = [f for f in fuentes if f["aplica"]]
    explicitas = [f for f in aplican if isinstance(f["valor"], bool)]
    mandan = []
    for nivel in ORDEN_SCOPES:
        mandan = [f for f in explicitas if f["scope"] == nivel]
        if mandan:
            break
    altas = [f for f in aplican if not f["invalido"] and f["valor"] is not False]
    habilitado = all(f["valor"] is True for f in mandan) if mandan else bool(altas)
    return {"clave": clave, "habilitado": habilitado, "fuentes": fuentes, "aplican": aplican,
            "mandan": mandan, "apagadas": [f for f in mandan if f["valor"] is False],
            "invalidas": [f for f in aplican if f["invalido"]],
            "ignoradas": [f for f in fuentes if not f["aplica"]],
            "desconocidas": [f for f in fuentes if f.get("scope_desconocido")]}


def estado_plugin(plugin_root, project, cfg=None):
    """**Estado EFECTIVO** del plugin para ESTA raíz: la única definición de «está activo».

    Recorre TODAS las fuentes que Claude Code lee (no se para en la primera que acierta), se queda
    con las que aplican a esta raíz y resuelve con estas reglas:

    · solo cuenta la clave exacta del plugin diagnosticado (`clave_plugin`);
    · una entrada de `installed_plugins.json` cuenta si su scope es `user`, o si es `project` /
      `local` y su `projectPath` es esta raíz (un scope desconocido no cuenta);
    · `enabledPlugins` se lee en los CUATRO ficheros de la pila documentada
      (`settings-reference#enabledplugins`: «Scope: Any file») y manda el nivel más alto que se
      pronuncia, según `settings#settings-precedence` («Managed > command line > Project local >
      Shared project > User»): `managed` > `local` > `project` > `user`. Dentro de ese nivel, un
      `false` explícito gana a cualquier alta;
    · sin pronunciamiento explícito, un alta (entrada instalada) basta para estar activo.

    `settings.local.json` importa especialmente: es donde escribe `claude plugin disable --scope
    local` y no leerlo daba `modo: plugin` + hooks ✅ con el plugin apagado.

    Devuelve `{clave, habilitado, fuentes, aplican, mandan, apagadas, invalidas, ignoradas}`.
    `install.mjs status` resuelve lo mismo con las mismas reglas (`leerRegistro`): las dos
    herramientas tienen que dar el MISMO veredicto sobre el mismo estado.
    """
    cfg = cfg or claude_config_dir()
    clave = clave_plugin(plugin_root, cfg)
    fuentes = []
    fuentes += _fuentes_instalados(os.path.join(cfg, "plugins", "installed_plugins.json"), clave, project)
    for scope, path in _niveles_settings(project, cfg):
        fuentes += _fuentes_enabled(path, scope, clave)

    return _estado_de_fuentes(clave, fuentes)


def registro_plugin(project, cfg=None, plugin_root=None):
    """Dónde está REGISTRADO el plugin, leyendo los ficheros que Claude Code lee de verdad.

    Devuelve la lista de fuentes que APLICAN a esta raíz — `{fichero, scope, clave, fuente,
    habilitado}` (`habilitado` es `None` cuando el fichero no expresa habilitación, como
    `installed_plugins.json`) — con el scope que declara cada entrada, no uno supuesto. Lista
    vacía = no está registrado para esta raíz, que es justo el caso que el ✅ de antes tapaba.
    """
    est = estado_plugin(plugin_root, project, cfg)
    return [{k: f[k] for k in ("fichero", "scope", "clave", "fuente", "habilitado")}
            for f in est["aplican"]]


def _raiz_y_cache_plugin(plugin_root, cfg):
    raiz = os.path.normcase(os.path.abspath(plugin_root)) if plugin_root else ""
    cache = os.path.normcase(os.path.abspath(os.path.join(cfg, "plugins", "cache")))
    en_cache = bool(raiz) and (raiz == cache or raiz.startswith(cache + os.sep))
    return raiz, en_cache


def modo_instalacion(plugin_root, project, cfg=None):
    """`plugin` · `copia` · `inactivo` · `desconocido`, con la razón en llano.

    · `plugin`      — el **estado efectivo** está activo (`estado_plugin`): el runtime lo carga.
    · `copia`       — la raíz ES un `.claude/` (del proyecto o del usuario) y NO está activo:
                      el bundle está copiado y Claude Code no se entera (hooks, statusline y
                      namespace `/custom-agents:` no existen).
    · `inactivo`    — está instalado como plugin (la raíz cuelga de `plugins/cache/…`) o hay un
                      apagado explícito, pero el estado efectivo NO está activo: los hooks **no**
                      se cargan, así que la fila de hooks no puede salir en ✅.
    · `desconocido` — ni una cosa ni la otra (checkout de desarrollo, `--plugin-root` a mano).
    """
    cfg = cfg or claude_config_dir()
    est = estado_plugin(plugin_root, project, cfg)
    hits = [{k: f[k] for k in ("fichero", "scope", "clave", "fuente", "habilitado")}
            for f in est["aplican"]]
    raiz, en_cache = _raiz_y_cache_plugin(plugin_root, cfg)
    base = {"registro": hits, "estado": est}
    if est["habilitado"]:
        razon = ("la raíz cuelga de `plugins/cache/` y el registro lo da por activo" if en_cache
                 else "el plugin está activo en el registro de Claude Code")
        return dict(base, modo="plugin", razon=razon)
    copias = {os.path.normcase(os.path.abspath(os.path.join(project, ".claude"))),
              os.path.normcase(os.path.abspath(cfg))}
    if raiz in copias or os.path.basename(raiz) == ".claude":
        return dict(base, modo="copia", razon="la raíz es un `.claude/` sin registro activo")
    if en_cache or est["apagadas"]:
        return dict(base, modo="inactivo",
                    razon=("el plugin está en el registro pero APAGADO" if est["apagadas"]
                           else "la raíz cuelga de `plugins/cache/` sin entrada que lo active"))
    return dict(base, modo="desconocido",
                razon="la raíz no es ni una copia en `.claude/` ni el caché de plugins")


def _bloque_plugin_registro(info, cfg):
    """Fila «registro del plugin»: dónde está dado de alta PARA ESTA RAÍZ, o por qué no carga."""
    est = info["estado"]
    ls = []
    if est["apagadas"]:
        h = est["apagadas"][0]
        ls.append(linea(ERROR, "registro del plugin",
                        f"manda `{h['fichero']}` (scope {h['scope']}, el de mayor precedencia que se "
                        f"pronuncia): ahí `{h['clave']}` está en `enabledPlugins` como `false`, así que "
                        f"Claude Code lo ignora entero",
                        f"ponlo a `true` en {h['fichero']} o `claude plugin enable {h['clave']} "
                        f"--scope {h['scope']}`"))
    elif est["habilitado"]:
        donde = " · ".join(f"{h['clave']} en {h['fichero']} ({h['fuente']}, scope {h['scope']})"
                           for h in est["aplican"] if h["valor"] is not False)
        # Cuál de todos MANDA, no solo el veredicto: con cuatro niveles de ajustes
        # (`managed` > `local` > `project` > `user`), saber dónde tocar es media respuesta.
        if est["mandan"]:
            m = est["mandan"][0]
            donde += f" — manda `{m['fichero']}` (scope {m['scope']})"
        ls.append(linea(OK, "registro del plugin", donde))
    elif info["modo"] == "inactivo":
        ls.append(linea(AVISO, "registro del plugin",
                        f"sin entrada de `{est['clave']}` que lo active en `installed_plugins.json` ni en "
                        f"`enabledPlugins` de {cfg}, con la raíz colgando de "
                        f"`{os.path.join(cfg, 'plugins', 'cache')}`: caché de una instalación a medias",
                        ARREGLO_INSTALAR))
    elif info["modo"] == "copia":
        ls.append(linea(AVISO, "registro del plugin",
                        f"sin entrada de `{est['clave']}` en {cfg} — el bundle está copiado, no instalado",
                        ARREGLO_INSTALAR))
    else:
        ls.append(linea(INFO, "registro del plugin",
                        f"sin entrada de `{est['clave']}` en {cfg}; {info['razon']} (checkout de desarrollo "
                        f"o `--plugin-root`): aquí el registro no dice nada"))
    for h in est["invalidas"]:
        ls.append(linea(AVISO, "registro con valor inválido",
                        f"`{h['clave']}` vale `{json.dumps(h.get('bruto'))}` en `enabledPlugins` de "
                        f"{h['fichero']} (scope {h['scope']}): solo `true` habilita, así que no cuenta "
                        f"como alta",
                        f"pon `true` (o quita la clave) en `enabledPlugins` de {h['fichero']}"))
    # Entradas de `installed_plugins.json` que NO se pueden atribuir: se dicen en vez de caer al
    # lado permisivo (un `scope` raro contando como `user` valía para todos los proyectos).
    raras = [h for h in est.get("desconocidas", [])]
    if raras:
        ls.append(linea(AVISO, "registro con scope desconocido",
                        " · ".join(f"`{est['clave']}` en {h['fichero']} declara "
                                   f"`scope: {json.dumps(h.get('scope_bruto'), default=str)}`, que no es "
                                   f"`user`, `project` ni `local`: no cuenta como alta"
                                   for h in raras),
                        f"reinstala con `npx @daycry/custom-agents install -p claude-code` o corrige el "
                        f"`scope` de esa entrada en `installed_plugins.json`"))
    sin_ruta = [h for h in est["ignoradas"] if "no es una cadena" in h["motivo"]]
    if sin_ruta:
        ls.append(linea(AVISO, "registro sin proyecto atribuible",
                        " · ".join(f"{h['fichero']}: {h['motivo']}" for h in sin_ruta),
                        "reinstala con `npx @daycry/custom-agents install -p claude-code` (reescribe la "
                        "entrada con el `projectPath` de esta carpeta)"))
    return ls

def _codex_home():
    """`CODEX_HOME` si está, `~/.codex` si no (lo mismo que lee el instalador)."""
    return os.environ.get("CODEX_HOME") or os.path.join(os.path.expanduser("~"), ".codex")


def _opencode_home():
    """Config global de OpenCode: `~/.config/opencode` (no `~/.opencode`), igual que el instalador."""
    return os.path.join(os.path.expanduser("~"), ".config", "opencode")


def _toml_habilitado(path, clave):
    """¿`plugins."<clave>".enabled` es `true` en ese `config.toml`?

    Devuelve `(valor, error)`: `valor` es `True`/`False`/`None` (sin entrada) y `error` explica por
    qué no se pudo mirar. Se parsea con `tomllib` (3.11+), que acepta las cinco formas de escribir
    la tabla; sin él se dice y no se adivina.
    """
    if not os.path.isfile(path):
        return None, ""
    try:
        import tomllib
    except ImportError:
        return None, "sin `tomllib` (Python < 3.11): no puedo leer `config.toml`"
    try:
        with open(path, "rb") as fh:
            datos = tomllib.load(fh)
    except (OSError, ValueError) as e:
        return None, f"`config.toml` ilegible ({type(e).__name__})"
    nodo = datos.get("plugins")
    if not isinstance(nodo, dict) or not isinstance(nodo.get(clave), dict):
        return None, ""
    v = nodo[clave].get("enabled")
    return (v if isinstance(v, bool) else None), ("" if isinstance(v, bool) or v is None
                                                  else f"`enabled` vale `{v!r}`, que no es un booleano")


def _registro_codex_explicito(activos, apagados, errores, claves):
    if activos:
        return [linea(OK, "registro en Codex",
                      "Declaración: " + " · ".join(f"`{c}` con `enabled = true` en {p} (scope {s})"
                                 for p, s, c in activos))]
    if apagados:
        p, s, c = apagados[0]
        return [linea(AVISO, "registro en Codex",
                      f"`{c}` está en {p} (scope {s}) con `enabled = false` en esa configuración",
                      f"pon `enabled = true` en `[plugins.\"{c}\"]` de {p} o reinstala con "
                      f"`npx @daycry/custom-agents install -p codex`")]
    if errores:
        return [linea(AVISO, "registro en Codex", " · ".join(dict.fromkeys(errores)),
                      "usa Python 3.11+ para este diagnóstico, o mira a mano `[plugins."
                      f"\"{claves[0]}\"] enabled` en tu `config.toml`")]
    return None


def _clasificar_claves_codex(fuentes, claves, activos, apagados, errores):
    for path, scope, _base in fuentes:
        for clave in claves:
            valor, err = _toml_habilitado(path, clave)
            if err:
                errores.append(f"{path}: {err}")
            if valor is True:
                activos.append((path, scope, clave))
            elif valor is False:
                apagados.append((path, scope, clave))


def _bloque_config_codex(project, clave_cc):
    """Configuración declarada por scope; no demuestra instalación, confianza ni ejecución.

    Se miran DOS claves: la que escribe siempre el instalador (`PLUGIN_ID` de
    `install/providers.mjs`, `custom-agents@daycry`) y la que se dedujo de la raíz de Claude Code,
    que con un fork es otra. Mirar solo la segunda hacía buscar en el `config.toml` una clave que
    el instalador nunca escribe; la fila dice cuál encontró.
    """
    claves = list(dict.fromkeys([PLUGIN_PREFIJO + MARKETPLACE, clave_cc]))
    fuentes = [(os.path.join(_codex_home(), "config.toml"), "user", _codex_home()),
               (os.path.join(project, ".codex", "config.toml"), "project", os.path.join(project, ".codex"))]
    detectados = [base for _p, _s, base in fuentes if os.path.isdir(base)]
    activos, apagados, errores = [], [], []
    copiado = [base for _p, _s, base in fuentes
               if os.path.isdir(os.path.join(base, "plugins", PLUGIN_NOMBRE))]
    _clasificar_claves_codex(fuentes, claves, activos, apagados, errores)
    explicito = _registro_codex_explicito(activos, apagados, errores, claves)
    if explicito is not None:
        return explicito
    if copiado:
        return [linea(AVISO, "registro en Codex",
                      f"los ficheros del plugin están en {os.path.join(copiado[0], 'plugins', PLUGIN_NOMBRE)} "
                      f"pero `{claves[0]}` no está habilitado en ningún `config.toml`: Codex no lo carga",
                      "npx @daycry/custom-agents install -p codex  (escribe `enabled = true` en tu `config.toml`)")]
    if detectados:
        # Lo DETECTADO, no `CODEX_HOME` a secas: lo que hay puede ser solo el `.codex` del proyecto
        # (y el `~/.codex` que se nombraba antes, no existir).
        return [linea(INFO, "registro en Codex",
                      f"Codex está en esta máquina ({' · '.join(detectados)}) y el plugin no está "
                      f"instalado ahí — opcional: `npx @daycry/custom-agents install -p codex`")]
    return [linea(INFO, "registro en Codex", "Codex no está en esta máquina: nada que comprobar")]


def _estado_codex_nativo(project):
    """Consulta el helper compartido; nunca expone stdout/stderr del runtime ni repara configs."""
    project = os.path.abspath(project)
    unknown = {"state": "unknown", "enabled": None, "version": None, "reason": "query-unavailable"}
    node = _which("node")
    if not node:
        return dict(unknown, reason="node-unavailable")
    try:
        result = subprocess.run(
            [node, os.path.join(HERE, "codex-plugin-state.mjs"), "--project", project],
            cwd=project, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10)
        if result.returncode or len(result.stdout) > 4096:
            return unknown
        native = json.loads(result.stdout)
        if not isinstance(native, dict) or native.get("state") not in ("installed", "absent", "unknown"):
            return unknown
        enabled, version = native.get("enabled"), native.get("version")
        if native["state"] == "installed":
            if not isinstance(enabled, bool) or not isinstance(version, str) or not re.fullmatch(r"[A-Za-z0-9.+-]{1,64}", version):
                return unknown
        elif enabled is not None or version is not None:
            return unknown
        reasons = {"cli-unavailable", "cli-timeout", "cli-failed", "invalid-json", "unsupported-schema"}
        reason = native.get("reason")
        return {"state": native["state"], "enabled": enabled, "version": version,
                "reason": reason if isinstance(reason, str) and reason in reasons else ""}
    except (OSError, subprocess.SubprocessError, ValueError):
        return unknown


def _bloque_registro_codex(project, clave_cc):
    rows = _bloque_config_codex(project, clave_cc)
    if not (os.path.isdir(_codex_home()) or os.path.isdir(os.path.join(project, ".codex"))):
        return rows
    native = _estado_codex_nativo(project)
    if native["state"] == "unknown":
        reasons = {"node-unavailable": "Node no está disponible", "cli-unavailable": "la CLI de Codex no está disponible",
                   "cli-timeout": "la consulta nativa agotó su tiempo", "cli-failed": "la CLI no completó la consulta",
                   "invalid-json": "la CLI devolvió JSON ilegible", "unsupported-schema": "la respuesta usa un esquema no compatible"}
        reason = reasons.get(native.get("reason"), "no se pudo consultar la instalación nativa en este proyecto")
        rows.append(linea(INFO, "estado nativo en Codex",
                          f"Estado desconocido: {reason}. "
                          "La declaración de config no acredita carga ni ejecución.",
                          "codex plugin list --marketplace daycry --available --json"))
    elif native["state"] == "absent":
        rows.append(linea(AVISO, "estado nativo en Codex",
                          "El plugin no figura en el listado local de la CLI en este proyecto; "
                          "este resultado no prueba ausencia de archivos ni ejecución de hooks.",
                          "npx @daycry/custom-agents install -p codex"))
    elif not native["enabled"]:
        rows.append(linea(AVISO, "estado nativo en Codex",
                          f"El runtime reconoce la versión {native['version']}, desactivado en este proyecto.",
                          "revisa la configuración de plugins del proyecto y del usuario"))
    else:
        rows.append(linea(OK, "estado nativo en Codex",
                          f"El runtime reconoce la versión {native['version']} habilitada en este proyecto; "
                          "la confianza de los hooks y su ejecución requieren evidencia de una sesión."))
    return rows


def _resolver_spec_opencode(spec, cfg_path):
    """Ruta a la que apunta un spec de `plugins`. **Un spec con forma de ruta se resuelve contra la
    carpeta del fichero de config que lo declara** (`config/plugin.ts`, `resolvePluginSpec`), que
    es justo lo que escribe el instalador (`rutaPluginOpencode`)."""
    if not isinstance(spec, str) or not spec:
        return ""
    ruta = spec.replace("\\", "/")
    if os.path.isabs(ruta):
        return ruta
    return os.path.join(os.path.dirname(cfg_path), ruta)


def _bloque_registro_opencode(project):
    """Fila «registro en OpenCode»: el adaptador de hooks dado de alta en `plugins` de
    `opencode.json` (OpenCode también autodescubre paquetes locales; el alta es lo comprobable).

    Se compara la RUTA RESUELTA contra la que escribe el instalador, no el nombre del fichero:
    casar por basename daba ✅ a cualquier `custom-agents` de cualquier sitio, y `status`
    —que compara la ruta exacta— decía lo contrario sobre el MISMO `opencode.json`.
    """
    fuentes = [(os.path.join(_opencode_home(), "opencode.json"), "user", _opencode_home()),
               (os.path.join(project, "opencode.json"), "project", os.path.join(project, ".opencode"))]
    detectados = [base for _p, _s, base in fuentes if os.path.isdir(base)]
    altas, ajenas, copiado, errores = [], [], [], []
    for path, scope, base in fuentes:
        esperado = os.path.join(base, "plugins", ADAPTADOR_OPENCODE)
        if os.path.isfile(os.path.join(esperado, "index.js")):
            copiado.append(base)
        datos, err = _leer_json(path)
        if err:
            # Ilegible no es ausente: «reinstala» no arregla un JSON roto del usuario (el gemelo
            # de Codex ya lo distinguía).
            errores.append(f"{path} {err}")
            continue
        if not isinstance(datos, dict):
            continue
        nodo = datos.get("plugins")
        if nodo is not None and not isinstance(nodo, list):
            # `status` solo cuenta una lista (descriptor `json-array`): un escalar no es el alta.
            errores.append(f"{path}: `plugins` no es una lista, así que el alta no se puede comprobar")
            continue
        for e in (nodo or []):
            if _misma_ruta(_resolver_spec_opencode(e, path), esperado):
                altas.append((path, scope, e))
            elif isinstance(e, str) and os.path.basename(e.replace("\\", "/")) == ADAPTADOR_OPENCODE:
                ajenas.append((path, scope, e, esperado))
    if altas:
        return [linea(OK, "registro en OpenCode",
                      " · ".join(f"`{e}` en `plugins` de {p} (scope {s})" for p, s, e in altas))]
    if errores:
        return [linea(AVISO, "registro en OpenCode", " · ".join(errores),
                      "corrige tu `opencode.json` (es tuyo, no del plugin): tiene que ser JSON válido "
                      "y `plugins`, una lista de specs")]
    if ajenas:
        p, s, e, esperado = ajenas[0]
        return [linea(AVISO, "registro en OpenCode",
                      f"`plugins` de {p} (scope {s}) declara `{e}`, que resuelve a "
                      f"{_resolver_spec_opencode(e, p)} y NO es el adaptador instalado ({esperado}): "
                      f"OpenCode declara otro paquete, o ninguno",
                      "npx @daycry/custom-agents install -p opencode  (deja en `plugins` la ruta del "
                      "adaptador que instala)")]
    if copiado:
        return [linea(AVISO, "registro en OpenCode",
                      f"el adaptador está en {os.path.join(copiado[0], 'plugins', ADAPTADOR_OPENCODE)} pero "
                      f"no aparece en `plugins` de ningún `opencode.json`: el alta comprobable no está",
                      "npx @daycry/custom-agents install -p opencode  (añade el adaptador a `plugins` "
                      "de tu `opencode.json`)")]
    if detectados:
        return [linea(INFO, "registro en OpenCode",
                      f"OpenCode está en esta máquina ({' · '.join(detectados)}) y el plugin no está "
                      f"instalado ahí — opcional: `npx @daycry/custom-agents install -p opencode`")]
    return [linea(INFO, "registro en OpenCode", "OpenCode no está en esta máquina: nada que comprobar")]


def _bloque_plugin_statusline(project):
    """Líneas informativas de la statusline configurada en `.claude/settings.json`."""
    spath = os.path.join(project, ".claude", "settings.json")
    datos, err = _leer_json(spath)
    if err:
        return [linea(AVISO, "statusline", f".claude/settings.json {err}",
                      "corrige el JSON de `.claude/settings.json` (es tu fichero, no del plugin) o "
                      "relanza `/setup` paso 5-bis")]
    if datos is None:
        return [linea(INFO, "statusline", "sin `.claude/settings.json` — no configurada",
                      "opcional: `/setup` paso 5-bis la activa (progreso del roadmap + coste de sesión)")]
    sl = datos.get("statusLine") if isinstance(datos, dict) else None
    cmd = sl.get("command", "") if isinstance(sl, dict) else ""
    if not cmd:
        return [linea(INFO, "statusline", "no configurada en `.claude/settings.json`",
                      "opcional: `/setup` paso 5-bis la activa")]
    if "roadmap-statusline.sh" in cmd and not os.path.isfile(cmd.strip('"\' ')):
        return [linea(AVISO, "statusline", f"apunta a `{cmd}`, que no existe",
                      "relanza `/setup` paso 5-bis: la ruta se escribe ABSOLUTA en el momento "
                      "del setup y se rompe al mover o reinstalar el plugin")]
    return [linea(OK, "statusline", f"configurada (`{cmd}`)")]


def _comandos_del_plugin(plugin_root):
    """Nombres de `commands/<x>.md` (sin extensión), ordenados. Sin carpeta → lista vacía."""
    d = os.path.join(plugin_root, "commands")
    if not os.path.isdir(d):
        return []
    return sorted(f[:-3] for f in os.listdir(d) if f.endswith(".md"))


def _doc_viva_sin_namespace(plugin_root, cmds):
    """Ficheros de `DOC_VIVA` cuya PRIMERA mención de un comando va en forma corta.

    No basta con que el espacio de nombres aparezca en alguna parte del fichero (gap R4a-3): una
    nota al pie 67 líneas por debajo del primer comando tecleable no evita que el lector teclee
    `/dev-cycle` y se coma un «Unknown command». La regla es: la primera vez que el fichero nombra
    un comando, o lleva ya el espacio de nombres, o lo menciona antes (misma línea incluida).
    Solo mira la doc VIVA: los registros fechados quedan como se escribieron (S-5)."""
    if not cmds:
        return []
    alt = "|".join(re.escape(c) for c in cmds)
    # `*`, `.` y `~` fuera del contexto previo: una ruta —con glob (`commands/*/dev-cycle.md`),
    # relativa (`./dev-cycle`) o desde el home (`~/dev-cycle`)— NO es un comando tecleable, y
    # contarla daba un ⚠️ falso (gaps R4a-25 y R4a-37: misma familia, un solo lookbehind).
    corto = re.compile(r"(?<![\w:/*.~])/(" + alt + r")\b")
    largo = re.compile(r"/" + re.escape(COMANDO_NAMESPACE))
    malos = []
    for rel in DOC_VIVA:
        path = os.path.join(plugin_root, rel)
        if not os.path.isfile(path):
            continue
        try:
            with open(path, encoding="utf-8-sig", errors="replace") as fh:
                texto = fh.read()
        except OSError:
            continue
        texto = _sin_negritas(texto)
        mc = corto.search(texto)
        if not mc:
            continue                      # no cita comandos: nada que comprobar
        ml = largo.search(texto)
        # la forma corta gana la carrera → la primera instrucción tecleable del fichero es la
        # que NO funciona instalado como plugin
        if ml is None or mc.start() < _inicio_de_linea(texto, ml.start()):
            malos.append(rel)
    return malos


# `**` de negrita markdown: dos asteriscos que NO van pegados a una barra (`docs/**/*.md` es un
# glob de ruta, no una negrita) ni forman parte de una tirada más larga de asteriscos. Se sustituyen
# por DOS espacios, no por nada: el reemplazo conserva los offsets, y de ellos depende la carrera
# entre la forma corta y el espacio de nombres unas líneas más abajo.
_NEGRITA_MD = re.compile(r"(?<!/)\*\*(?!\*)")


def _sin_negritas(texto):
    """El texto con los `**` de negrita markdown convertidos en espacio.

    El lookbehind de `corto` saca del recuento cualquier `/comando` precedido de `*`, porque un
    `commands/*/dev-cycle.md` es una ruta con glob y no un comando tecleable (R4a-25/R4a-37). Pero
    eso se llevaba por delante la MENCIÓN EN NEGRITA —`**/dev-cycle**`, la forma que usan
    `docs/INSTALL.md` y su espejo en inglés—, que sí es tecleable: el `**` ahí es marcado de
    markdown, no parte de la ruta. Tratarlo como delimitador recupera esas menciones sin devolver
    los falsos positivos de la ruta con glob (gap B4-5)."""
    return _NEGRITA_MD.sub("  ", texto)


def _inicio_de_linea(texto, pos):
    """Offset del principio de la línea que contiene `pos` (para tolerar que el espacio de nombres
    aparezca en la MISMA línea que la forma corta: «`/custom-agents:x` (o `/x` en bundle local»)."""
    return texto.rfind("\n", 0, pos) + 1


def comprobar_nombre_comandos(plugin_root, modo):
    """Fila «nombre de los comandos» (E5) + ⚠️ si la doc viva solo cita la forma corta.

    La primera línea es INFORMATIVA en los tres modos (no hay nada roto que arreglar: hay que
    saber qué se teclea), así que no añade ruido al bundle local; la ⚠️ solo salta cuando la
    PRIMERA mención de un comando en un fichero de doc viva va en forma corta.

    El espacio de nombres es de **Claude Code**: es su picker el que antepone `<plugin>:` a los
    comandos instalados desde el marketplace. En Codex el mismo comando es un prompt que se invoca
    `/<cmd>` sin prefijo, y en OpenCode un comando sin prefijo (gap R4a-18); este script solo
    diagnostica la instalación de Claude Code, y la fila lo dice."""
    ls = []
    cmds = _comandos_del_plugin(plugin_root)
    if not cmds:
        # instalación truncada (o raíz que no es la del plugin): no se puede afirmar ningún
        # nombre, y decir `/custom-agents:dev-cycle` aquí sería inventarlo (gap R4a-10)
        ls.append(linea(INFO, "nombre de los comandos",
                        f"no hay carpeta `commands/` en `{plugin_root}`: no puedo confirmar el "
                        f"nombre de ningún comando. En Claude Code, instalado como plugin el "
                        f"nombre lleva el espacio de nombres (`/{COMANDO_NAMESPACE}<comando>`) y "
                        f"copiado en `.claude/` va en forma corta (`/<comando>`)"))
        return ls
    ej = "dev-cycle" if "dev-cycle" in cmds else cmds[0]
    if modo == "plugin":
        ls.append(linea(INFO, "nombre de los comandos",
                        f"instalado como plugin: en Claude Code el nombre real lleva el espacio de "
                        f"nombres, `/{COMANDO_NAMESPACE}{ej}` — `/{ej}` a secas da «Unknown "
                        f"command» (en Codex/OpenCode no hay prefijo: `/{ej}`)"))
    elif modo == "copia":
        ls.append(linea(INFO, "nombre de los comandos",
                        f"bundle copiado en `.claude/`: los comandos se invocan en forma corta "
                        f"(`/{ej}`); `/{COMANDO_NAMESPACE}{ej}` solo existe instalado como plugin "
                        f"en Claude Code"))
    else:
        ls.append(linea(INFO, "nombre de los comandos",
                        f"según cómo cargue en Claude Code: instalado como plugin "
                        f"`/{COMANDO_NAMESPACE}{ej}`, bundle copiado en `.claude/` `/{ej}` "
                        f"(en Codex/OpenCode, siempre `/{ej}`)"))
    malos = _doc_viva_sin_namespace(plugin_root, cmds)
    if malos:
        ls.append(linea(AVISO, "doc viva sin el espacio de nombres",
                        " · ".join(malos) + f": su PRIMERA mención de un comando va en forma corta "
                        f"`/<comando>`, así que quien instale el plugin desde el marketplace teclea "
                        f"un comando que no existe antes de llegar a cualquier nota posterior",
                        f"pon la forma con espacio de nombres (`/{COMANDO_NAMESPACE}<comando>`) EN "
                        f"o ANTES de la primera instrucción tecleable de cada uno de esos ficheros, "
                        f"no en una nota al pie"))
    return ls


def bloque_plugin(plugin_root, project, explicito=None):
    ls = []
    if not plugin_root:
        que = "raíz del plugin"
        det = (f"`--plugin-root {explicito}` no contiene el plugin (falta `agents/` y `skills/`)"
               if explicito else "no localizada")
        ls.append(linea(ERROR, que, det,
                        "instálalo como plugin (`/plugin marketplace add …` + `/plugin install custom-agents`) "
                        "o pásame la ruta con `--plugin-root <dir>`"))
        # La forma del bloque es la MISMA con y sin raíz: quien lea `--json` no tiene que adivinar
        # si las claves están (gap B-6). Sin raíz no hay nada que resolver: `desconocido` y sin fuentes.
        return {"clave": "plugin", "titulo": "Plugin", "lineas": ls,
                "modo": "desconocido", "registro": []}

    cfg = claude_config_dir()
    info = modo_instalacion(plugin_root, project, cfg)
    ls.extend(_bloque_plugin_raiz(plugin_root, info["modo"]))
    ls.extend(_bloque_plugin_registro(info, cfg))
    ls.extend(_bloque_registro_codex(project, info["estado"]["clave"]))
    ls.extend(_bloque_registro_opencode(project))
    ls.extend(_bloque_plugin_hooks(plugin_root, info["modo"]))
    ls.extend(_bloque_plugin_statusline(project))
    ls.extend(comprobar_nombre_comandos(plugin_root, info["modo"]))
    return {"clave": "plugin", "titulo": "Plugin", "lineas": ls, "modo": info["modo"],
            "registro": info["registro"]}


# ------------------------------------------------------------------ c) configs del proyecto

def _rates(project):
    path = os.path.join(project, ".claude", "rates.json")
    datos, err = _leer_json(path)
    if err:
        return [linea(ERROR, "rates.json", err,
                      "recréalo desde `agent-kits/evaluator/templates/rates.example.json` o con "
                      "`/setup` paso 1 (sin él, evaluator y planner no pueden presupuestar)")]
    if datos is None:
        return [linea(INFO, "rates.json", "no configurado",
                      "`/setup` paso 1 lo crea (tarifa, jornada, ratio de supervisión, precio de tokens)")]
    if not isinstance(datos, dict):
        return [linea(ERROR, "rates.json", "la raíz no es un objeto JSON",
                      "recréalo con `/setup` paso 1")]
    pt = datos.get("precioTokens")
    if not isinstance(pt, dict):
        return [linea(AVISO, "rates.json", "válido, pero sin bloque `precioTokens`",
                      "ejecuta la skill `rates-verify`: sin precio, el coste en € de las evaluaciones "
                      "es incompleto")]
    verificado = any(k.startswith("verificado") and pt.get(k) for k in pt)
    a_cero = not pt.get("input") or not pt.get("output")
    if a_cero or not verificado:
        motivo = "precio a 0" if a_cero else "sin fecha de verificación"
        return [linea(AVISO, "rates.json", f"`precioTokens` a verificar ({motivo})",
                      "ejecuta la skill `rates-verify`: lee la doc oficial de precios y lo escribe con fecha")]
    fecha = next((pt[k] for k in pt if k.startswith("verificado") and pt.get(k)), "")
    return [linea(OK, "rates.json", f"válido · precio de tokens verificado el {fecha}")]


def _dev_valida_guardrails(g):
    """Líneas de `guardrails` (booleano global u objeto de reglas)."""
    ls = []
    if g is None or isinstance(g, bool):
        return ls
    if not isinstance(g, dict):
        ls.append(linea(ERROR, "dev.json `guardrails`", f"{g!r} no es booleano ni objeto de reglas",
                        "pon `true`/`false` o `{\"alcance\": true, \"ramaPrincipal\": true, "
                        "\"git\": true}` (relanza `/setup` paso 5)"))
        return ls
    for sk, sv in sorted(g.items()):
        if sk not in DEV_GUARDRAIL_REGLAS:
            ls.append(linea(AVISO, f"dev.json `guardrails.{sk}`", "regla desconocida (se ignora)",
                            f"reglas válidas: {', '.join(DEV_GUARDRAIL_REGLAS)}"))
        elif not isinstance(sv, bool):
            ls.append(linea(ERROR, f"dev.json `guardrails.{sk}`", f"{sv!r} no es booleano",
                            f"pon `\"{sk}\": true` o `false`"))
    return ls


def _dev_valida_revision(rev):
    """Líneas de `revision` (lentes de la revisión adversarial y exclusiones)."""
    ls = []
    if rev is None:
        return ls
    if not isinstance(rev, dict):
        ls.append(linea(ERROR, "dev.json `revision`", f"{rev!r} no es un objeto",
                        "usa `{\"lenteSeguridad\": \"auto\", \"lenteRendimiento\": \"auto\"}` "
                        "(relanza `/setup` paso 5-ter)"))
        return ls
    for sk in sorted(rev):
        sv = rev[sk]
        if sk in ("lenteSeguridad", "lenteRendimiento"):
            if sv not in DEV_LENTES:
                ls.append(linea(ERROR, f"dev.json `revision.{sk}`", f"{sv!r} fuera de vocabulario",
                                f"valores esperados: {' · '.join(DEV_LENTES)} "
                                f"(relanza `/setup` paso 5-ter)"))
        elif sk == "excluir":
            if not isinstance(sv, list) or not all(isinstance(x, str) and x for x in sv):
                ls.append(linea(ERROR, "dev.json `revision.excluir`", f"{sv!r} no es una lista de globs",
                                "usa `[\"hooks/**\"]`: globs que se sacan de la heurística de RUTA "
                                "de la lente (no del escaneo de contenido)"))
        else:
            ls.append(linea(AVISO, f"dev.json `revision.{sk}`", "clave desconocida (se ignora)",
                            "claves válidas: lenteSeguridad, lenteRendimiento, excluir"))
    return ls


def _dev_valida_sesion(ses):
    """Líneas de `sesion` (índice, journal, memoria, captura, resumen, actividad)."""
    ls = []
    if ses is None:
        return ls
    if not isinstance(ses, dict):
        ls.append(linea(ERROR, "dev.json `sesion`", f"{ses!r} no es un objeto",
                        "usa `{\"indice\": true, \"journal\": true, \"memoria\": true, \"captura\": true, \"resumen\": false, \"actividad\": false}`"))
        return ls
    for sk in sorted(ses):
        if sk not in DEV_SESION_CLAVES:
            ls.append(linea(AVISO, f"dev.json `sesion.{sk}`", "clave desconocida (se ignora)",
                            f"claves válidas: {', '.join(DEV_SESION_CLAVES)}"))
        elif not isinstance(ses[sk], bool):
            ls.append(linea(ERROR, f"dev.json `sesion.{sk}`", f"{ses[sk]!r} no es booleano",
                            f"pon `\"{sk}\": true` o `false`"))
    return ls


def _dev_valida_alcance(alc):
    """Líneas de `alcance` (exclusiones aditivas de `scope-check.py`), con su mismo criterio de forma."""
    ls = []
    if alc is None:
        return ls
    if not isinstance(alc, dict):
        ls.append(linea(ERROR, "dev.json `alcance`", f"{alc!r} no es un objeto",
                        "usa `{\"excluir\": [\"dist/**\"]}`: scope-check lo ignora y aplica solo sus "
                        "exclusiones por defecto"))
        return ls
    for sk in sorted(alc):
        sv = alc[sk]
        if sk != "excluir":
            ls.append(linea(AVISO, f"dev.json `alcance.{sk}`", "clave desconocida (se ignora)",
                            "clave válida: excluir"))
        elif not isinstance(sv, list) or not all(isinstance(x, str) for x in sv):
            ls.append(linea(ERROR, "dev.json `alcance.excluir`", f"{sv!r} no es una lista de globs",
                            "usa `[\"dist/**\"]`: globs que se suman a las exclusiones por defecto "
                            "de scope-check (mal formado, se ignora)"))
    return ls


def _dev_valida_tests(tests):
    """Líneas de `tests` (gate de cobertura)."""
    ls = []
    if tests is None:
        return ls
    if not isinstance(tests, dict):
        ls.append(linea(ERROR, "dev.json `tests`", f"{tests!r} no es un objeto",
                        "usa `{\"coberturaMinima\": 80}` (o quita la clave: sin ella no hay gate)"))
        return ls
    for sk in sorted(tests):
        sv = tests[sk]
        if sk != "coberturaMinima":
            ls.append(linea(AVISO, f"dev.json `tests.{sk}`", "clave desconocida (se ignora)",
                            "clave válida: coberturaMinima"))
        elif not isinstance(sv, int) or isinstance(sv, bool) or not 0 <= sv <= 100:
            ls.append(linea(ERROR, "dev.json `tests.coberturaMinima`", f"{sv!r} no es un entero 0-100",
                            "pon un entero entre 0 y 100 (p. ej. `80`) o quita la clave para no "
                            "aplicar gate de cobertura"))
    return ls


def _dev_valida(datos):
    """Líneas de vocabulario de dev.json: clave desconocida → ⚠️, valor inválido → ❌."""
    ls = []
    for k in sorted(datos):
        if k.startswith("_"):
            continue
        if k not in DEV_CLAVES:
            ls.append(linea(AVISO, f"dev.json `{k}`", "clave desconocida (se ignora)",
                            f"quítala o revísala: las claves válidas son {', '.join(sorted(DEV_CLAVES))} "
                            f"(regla 9 de `docs/CONVENTIONS.md`)"))
    for k in DEV_BOOLES:
        if k in datos and not isinstance(datos[k], bool):
            ls.append(linea(ERROR, f"dev.json `{k}`", f"{datos[k]!r} no es booleano",
                            f"pon `\"{k}\": true` o `\"{k}\": false` (o relanza `/setup` paso 5)"))
    if "perfil" in datos and (not isinstance(datos["perfil"], str) or datos["perfil"] not in ("normal", "lite")):
        ls.append(linea(ERROR, "dev.json `perfil`", "perfil no válido", "elige normal o lite con `/setup`"))
    ls.extend(_dev_valida_guardrails(datos.get("guardrails")))
    ls.extend(_dev_valida_revision(datos.get("revision")))
    ls.extend(_dev_valida_sesion(datos.get("sesion")))
    sesion = datos.get("sesion")
    activo = isinstance(sesion, dict) and sesion.get("contextoFichero") is True
    ls.append(linea(INFO, "dev.json `sesion.contextoFichero`", "activo" if activo else "apagado"))
    ls.extend(_dev_valida_tests(datos.get("tests")))
    ls.extend(_dev_valida_alcance(datos.get("alcance")))
    return ls


def _modelos_localizar_script(plugin_root):
    """Ruta a `model-tier.py` (junto al plugin o junto a este propio doctor.py), o None."""
    script = os.path.join(plugin_root or HERE, "agent-kits", "shared", "model-tier.py")
    if not os.path.isfile(script):
        script = os.path.join(HERE, "model-tier.py")
    return script if os.path.isfile(script) else None


def _modelos_lineas_de_json(d, mods, runtime="claude"):
    """Líneas a partir del JSON de `model-tier.py --all --json` ya parseado."""
    ls = []
    for a in d.get("avisos", []):
        ls.append(linea(AVISO, "dev.json `modelos`", a,
                        ("corrige el valor en `.claude/dev.json` (model ∈ haiku|sonnet|opus|inherit|"
                         "claude-… · effort ∈ low|medium|high|xhigh|max) o relanza `/setup` paso 5-quater"
                         if runtime == "claude" else f"Valida el override con model-tier.py --runtime {runtime}; ids locales ollama/<modelo>.")))
    aplicados = [f["agente"] for f in d.get("agentes", []) if f.get("fuente", {}).get("model") == "dev.json"]
    if not ls:
        ls.append(linea(OK, "dev.json `modelos`",
                        f"{len(mods)} override(s) · aplicados: {', '.join(aplicados) or 'ninguno'}"))
    return ls


def _modelos(datos, plugin_root, project, runtime="claude"):
    """`modelos` resuelto con el script determinista: sus avisos son los del doctor."""
    mods = datos.get("modelos")
    if mods is None:
        return []
    if not isinstance(mods, dict):
        return [linea(ERROR, "dev.json `modelos`", f"{mods!r} no es un objeto {{agente: {{model, effort}}}}",
                      "usa `{\"implementer\": {\"model\": \"opus\"}}` o quita la clave (ausente = "
                      "tiering del frontmatter)")]
    script = _modelos_localizar_script(plugin_root)
    if script is None:
        return [linea(INFO, "dev.json `modelos`", f"{len(mods)} override(s) declarado(s); "
                                                  f"`model-tier.py` no está para resolverlos",
                      "instalación parcial: reinstala el plugin si quieres la tabla efectiva")]
    salida, _ok = _correr([sys.executable, script, "--all", "--json",
                           "--project", project] + (["--root", plugin_root] if plugin_root else [])
                          + (["--runtime", runtime] if runtime != "claude" else []))
    d = _json_de(salida)
    if d is None:
        return [linea(AVISO, "dev.json `modelos`", "`model-tier.py --all --json` no devolvió JSON",
                      "ejecútalo a mano para ver el error: "
                      "`python3 agent-kits/shared/model-tier.py --all`")]
    return _modelos_lineas_de_json(d, mods, runtime=runtime)


def _dev(plugin_root, project, runtime="claude"):
    path = os.path.join(project, ".claude", "dev.json")
    datos, err = _leer_json(path)
    if err:
        return [linea(ERROR, "dev.json", err,
                      "recréalo con `/setup` (paso 5): mientras esté corrupto, la disciplina de "
                      "`/dev-cycle` (tdd, worktree, subagentes, lentes, modelos) se ignora entera")]
    if datos is None:
        return [linea(INFO, "dev.json", "no configurado",
                      "`/setup` paso 5 lo crea; sin él valen los defaults: sin TDD/worktree/subagentes, "
                      "guardrails activos, lente de seguridad `auto`, índice, journal y memoria de sesión activos")]
    if not isinstance(datos, dict):
        return [linea(ERROR, "dev.json", "la raíz no es un objeto JSON",
                      "recréalo con `/setup` (paso 5)")]
    ls = _dev_valida(datos)
    if "perfil" in datos:
        try:
            spec = importlib.util.spec_from_file_location("doctor_execution_profile", os.path.join(HERE, "execution-profile.py"))
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            profile = module.resolve(project)
            row = linea(AVISO if profile["blocked"] or profile["warnings"] else OK,
                        "dev.json `perfil`", f"{profile['perfil']}: brief <= {profile['brief_max_chars']}; "
                        f"revisores {profile['reviewers']}; revisión y qa-gate obligatorios",
                        "; ".join(profile["warnings"]) or "cambia el perfil con `/setup`; conserva las puertas")
            row.update(profile)
            ls.append(row)
        except (OSError, ValueError, ImportError, RecursionError):
            ls.append(linea(AVISO, "dev.json `perfil`", "perfil efectivo no verificable",
                            "restaura execution-profile.py del mismo bundle antes de usar lite"))
    ls.extend(_modelos(datos, plugin_root, project, **({"runtime": runtime} if runtime != "claude" else {})))
    if not any(x["estado"] in (AVISO, ERROR) for x in ls):
        claves = [k for k in sorted(datos) if not k.startswith("_")]
        ls.insert(0, linea(OK, "dev.json", f"válido · {len(claves)} clave(s): {', '.join(claves) or '—'}"))
    return ls


def _optin(project, fichero, etiqueta, obligatorios, arreglo_alta):
    path = os.path.join(project, ".claude", fichero)
    datos, err = _leer_json(path)
    if err:
        return [linea(ERROR, fichero, err, f"recréalo o bórralo: {arreglo_alta}")]
    if datos is None:
        return [linea(INFO, fichero, f"no configurado — {etiqueta} desactivado",
                      f"opcional: {arreglo_alta}")]
    if not isinstance(datos, dict):
        return [linea(ERROR, fichero, "la raíz no es un objeto JSON", f"recréalo: {arreglo_alta}")]
    if datos.get("enabled") is not True:
        return [linea(INFO, fichero, f"`enabled: {datos.get('enabled')!r}` — {etiqueta} desactivado "
                                     f"a propósito", f"opcional: {arreglo_alta}")]
    faltan = [c for c in obligatorios if not datos.get(c)]
    if faltan:
        return [linea(AVISO, fichero, f"`enabled: true` pero faltan campos: {', '.join(faltan)}",
                      f"{arreglo_alta} (los rellena y persiste; hasta entonces la skill preguntará "
                      f"en cada uso)")]
    return [linea(OK, fichero, f"`enabled: true` · campos obligatorios presentes")]


def bloque_configs(plugin_root, project, runtime="claude"):
    ls = _rates(project) + _dev(plugin_root, project, **({"runtime": runtime} if runtime != "claude" else {}))
    try:
        spec = importlib.util.spec_from_file_location('doctor_integration_route', os.path.join(HERE, 'integration-route.py'))
        router = importlib.util.module_from_spec(spec)
        previous_bytecode = sys.dont_write_bytecode
        try:
            sys.dont_write_bytecode = True
            spec.loader.exec_module(router)
            integration = router.route(project)
        finally:
            sys.dont_write_bytecode = previous_bytecode
        state = integration['status']
        severity = AVISO if state in ('invalid', 'partial', 'unavailable') else INFO
        ls.append(linea(severity, 'integrations.json',
                        f"{state} · {len(integration['bindings'])} binding(s) · conexión y permisos sin verificar",
                        'revisa /setup y project-integrations.md; no se han ejecutado operaciones externas' if severity == AVISO else ''))
        if integration['source'] == '.claude/integrations.json':
            return {"clave": "configs", "titulo": "Configs del proyecto (`.claude/`)", "lineas": ls}
    except Exception:  # noqa: BLE001 — optional diagnosis never exposes private exception data
        ls.append(linea(AVISO, 'integrations.json', 'diagnóstico no disponible; conexión sin verificar',
                        'restaura integration-route.py y sus dependencias del mismo bundle'))
        return {"clave": "configs", "titulo": "Configs del proyecto (`.claude/`)", "lineas": ls}
    ls += _optin(project, "jira.json", "volcado a Jira", JIRA_OBLIGATORIOS,
                 "`/setup` paso 3 o la skill `jira-sync`")
    ls += _optin(project, "confluence.json", "espejo en Confluence", CONFLUENCE_OBLIGATORIOS,
                 "`/setup` paso 2 o el alta guiada de la skill `confluence-publish`")
    return {"clave": "configs", "titulo": "Configs del proyecto (`.claude/`)", "lineas": ls}


# ------------------------------------------------------------------ d) estado

def _marcadores(plugin_root, project):
    state = os.path.join(project, ".claude", "usage-state.json")
    script = os.path.join(plugin_root or HERE, "agent-kits", "shared", "usage-meter.py")
    if not os.path.isfile(script):
        script = os.path.join(HERE, "usage-meter.py")
    d = None
    if os.path.isfile(script):
        d = _json_de(_correr([sys.executable, script, "status", "--state", state])[0])
    previas = []
    if d is not None and d.get("estado_ilegible"):
        # Fatal (revisión intento 2-3): start/close salen con exit 3 sin medir.
        return [linea(AVISO, "marcadores de medición",
                      f"`usage-state.json` ilegible ({'; '.join(map(str, d.get('avisos') or []))[:200]}): "
                      "`usage-meter.py start/close` no escriben y la medición degrada a estimada",
                      f"respáldalo (`{state}.bak`) y repáralo a mano; solo si no se puede recuperar, "
                      "bórralo (es ESTADO, no config: los siguientes `usage-meter.py start` lo recrean)")]
    if d is not None and d.get("avisos"):
        # No fatal: marcadores corruptos descartados; el resto del estado es válido y escribible.
        previas.append(linea(AVISO, "marcadores de medición",
                             f"marcador corrupto en `usage-state.json`: {'; '.join(map(str, d['avisos']))[:200]}",
                             f"respáldalo (`{state}.bak`) y repara o quita solo esa entrada; "
                             "conserva los demás marcadores (no borres el fichero)"))
    if d is None:                       # degradación: leer el estado directamente
        crudo, err = _leer_json(state)
        if err:
            return [linea(AVISO, "marcadores de medición", f"`usage-state.json` {err}",
                          "bórralo: es ESTADO, no config — los siguientes `usage-meter.py start` lo recrean")]
        d = {"marcadores": [{"artefacto": k, "cerrado": "ultimoCierre" in (v or {}), "horas_desde_inicio": None}
                            for k, v in (crudo or {}).items()]}
    abiertos = [m for m in d.get("marcadores", []) if not m.get("cerrado")]
    if not d.get("marcadores"):
        return previas or [linea(INFO, "marcadores de medición", "sin marcadores abiertos ni cerrados")]
    if not abiertos:
        return previas or [linea(OK, "marcadores de medición", f"{len(d['marcadores'])} marcador(es), todos cerrados")]
    out = list(previas)
    for m in abiertos:
        edad = m.get("horas_desde_inicio")
        det = f"«{_dato(m.get('artefacto'))}» abierto" + (f" desde hace {edad} h" if edad is not None else "")
        out.append(linea(AVISO, "marcador huérfano", det,
                         "ciérralo: `python3 agent-kits/shared/usage-meter.py close --artefacto <artefacto>` "
                         "(una ventana abierta reparte mal el coste del artefacto)"))
    return out


def _iniciativas(plugin_root, project):
    roadmap = os.path.join(project, "docs", "roadmap")
    if not os.path.isdir(roadmap):
        return [linea(INFO, "iniciativas", "sin `docs/roadmap/` en este proyecto",
                      "normal en un proyecto nuevo: `/pm-cycle <idea>` o `/dev-cycle <objetivo>` crea la primera")]
    script = os.path.join(plugin_root or HERE, "agent-kits", "shared", "progress-report.py")
    if not os.path.isfile(script):
        script = os.path.join(HERE, "progress-report.py")
    if not os.path.isfile(script):
        return [linea(INFO, "iniciativas", "`progress-report.py` no está para resumirlas",
                      "instalación parcial: reinstala el plugin")]
    d = _json_de(_correr([sys.executable, script, "active", "--root", roadmap, "--json"])[0])
    if d is None:
        return [linea(AVISO, "iniciativas", "`progress-report.py active` no devolvió JSON",
                      "ejecútalo a mano para ver el error: "
                      "`python3 agent-kits/shared/progress-report.py active --root docs/roadmap`")]
    activas = d.get("activas", [])
    # fix3 (B4/B5, revisión fase 2): recorte del listado y ledgers ilegibles, nunca «ninguna» sin más
    avisos = [linea(AVISO, "iniciativas", str(a), "revisa ese `tasks.md` o abre la iniciativa con `/work-resume`; "
                    "el bloque de sesión mira las 128 carpetas más recientes") for a in d.get("avisos", []) if isinstance(a, str)]
    if not activas:
        return avisos + [linea(INFO, "iniciativas", "ninguna `en-progreso`" + (" entre las revisadas" if avisos else ""))]
    return avisos + [linea(INFO, "iniciativa en progreso", a.get("linea") or a.get("slug", "")) for a in activas]


def _captura_de_sesion(project, runtime):
    """Filas sobre otro plugin que captura la sesión, según la configuración: no afirman que se haya ejecutado."""
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("doctor_captura_delegada", os.path.join(HERE, "captura-delegada.py"))
        detector = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(detector)
    except (OSError, ImportError, SyntaxError):
        return []
    proveedor = detector.delegada(project, runtime)
    if proveedor:
        return [linea(INFO, "captura de sesión",
                      f"{proveedor['aviso']}; el cierre también se guarda aquí y pasa a ser una entrada salvo que "
                      "ese plugin capturara la sesión o tenga su captura apagada")]
    return [linea(INFO, "captura de sesión", f"{habilitado['id']} no captura en esta carpeta (no está en un repositorio "
                  "git): la captura custom-agents") for habilitado in detector.habilitados(project, runtime)]


def _journal(project, n_curadas=0, runtime="claude"):
    """Journal (memoria EPISÓDICA). A 0 entradas CON memoria curada presente es ⚠️: la bitácora que
    prometía `memory-health` no se está escribiendo (medido en el análisis de `memory-retrieval`: 0
    entradas desde que se construyó). Sin memoria curada, ℹ️: un proyecto nuevo no está roto."""
    d = os.path.join(project, "docs", "knowledge", "journal")
    entradas = sorted(f for f in os.listdir(d) if f.endswith(".md") and f != "README.md") if os.path.isdir(d) else []
    if entradas:
        return [linea(INFO, "journal de sesión", f"{len(entradas)} entrada(s) · última `{entradas[-1]}`")]
    externa = _captura_de_sesion(project, runtime)
    if externa:
        return [dict(externa[0], que="journal de sesión", detalle="sin entradas propias; " + externa[0]["detalle"])]
    if n_curadas:
        return [linea(AVISO, "journal de sesión",
                      f"0 entradas con {n_curadas} entrada(s) curada(s): la memoria episódica no se está escribiendo"
                      + ("" if os.path.isdir(d) else " (ni existe `docs/knowledge/journal/`)"),
                      "comprueba que el hook `SessionEnd` está registrado (bloque Plugin de este informe) y que "
                      "`dev.json` no trae `sesion.journal: false`; la primera sesión cerrada con el plugin cargado "
                      "escribe la entrada (`hooks/run-hook.mjs session-journal.sh` → `journal.py write`)")]
    if not os.path.isdir(d):
        return [linea(INFO, "journal de sesión", "sin `docs/knowledge/journal/`",
                      "lo crea el hook `SessionEnd` al cerrar la primera sesión (opt-out: "
                      "`dev.json` `sesion.journal: false`)")]
    return [linea(INFO, "journal de sesión", "carpeta sin entradas todavía",
                  "la escribe el hook `SessionEnd` al cerrar la sesión")]


def _informes(project):
    d = os.path.join(project, "evals", "reports")
    if not os.path.isdir(d):
        return [linea(INFO, "informes de evals", "sin `evals/reports/`",
                      "opcional: `python3 evals/run.py` los escribe (cuesta tokens reales)")]
    informes = sorted(f for f in os.listdir(d) if f.endswith(".json"))
    if not informes:
        return [linea(INFO, "informes de evals", "sin informes",
                      "opcional: `python3 evals/run.py --target <pieza>` escribe `evals/reports/<fecha>.json`")]
    ultimo = informes[-1]
    m = re.match(r"(\d{4}-\d{2}-\d{2})", ultimo)
    fecha = m.group(1) if m else "fecha no legible en el nombre"
    return [linea(INFO, "informes de evals", f"{len(informes)} informe(s) · último `{ultimo}` ({fecha})")]


def bloque_estado(plugin_root, project):
    ls = _marcadores(plugin_root, project) + _iniciativas(plugin_root, project) + _informes(project)
    return {"clave": "estado", "titulo": "Estado del trabajo", "lineas": ls}


# ------------------------------------------------------------------ capacidades opcionales (`capabilities.py`, T-09)
# Este bloque NUNCA nombra una capacidad concreta en el código: todo lo que sabe viene del
# contrato `{id, config_path, enabled, health, doctor, setup_step}` de `capabilities.py`
# (CA-14 — añadir una capacidad nueva no toca este fichero). La comprobación de red EN VIVO de una
# capacidad con backend declarado la hace SU PROPIO adaptador (`skills/knowledge-services/backends/`,
# cargado de forma genérica por `type`, igual que hace `knowledge-sync.py`) — este bloque solo
# interpreta el enum `off · sano · degradado · error` y el resultado de `verify()` que ese
# adaptador devuelve, sin conocer su identidad.

def _cargar_capabilities(plugin_root):
    """`capabilities.py` (T-13) como módulo, sin efectos. None si no está (instalación parcial)."""
    for base in ((os.path.join(plugin_root, "agent-kits", "shared") if plugin_root else None), HERE):
        path = os.path.join(base, "capabilities.py") if base else None
        if path and os.path.isfile(path):
            previo = sys.dont_write_bytecode
            sys.dont_write_bytecode = True
            try:
                import importlib.util
                spec = importlib.util.spec_from_file_location("capabilities_doctor", path)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                return mod
            except Exception:        # noqa: BLE001 — degradación: sin bloque de capacidades
                return None
            finally:
                sys.dont_write_bytecode = previo
    return None


def _cargar_backends_loader(plugin_root):
    """(módulo `backends/__init__.py`, directorio) del cargador GENÉRICO de adaptadores de
    `knowledge-services` (`cargar_adaptador(tipo, directorios)`) — este fichero no importa ningún
    adaptador concreto, solo el cargador que resuelve `type -> módulo` en tiempo de consulta.
    `(None, None)` si la skill no está instalada (instalación parcial): las capacidades sin
    backend declarado no la necesitan."""
    candidatos = []
    if plugin_root:
        candidatos.append(os.path.join(plugin_root, "skills", "knowledge-services", "backends"))
    candidatos.append(os.path.join(HERE, "..", "..", "skills", "knowledge-services", "backends"))
    for d in candidatos:
        path = os.path.join(d, "__init__.py")
        if os.path.isfile(path):
            previo = sys.dont_write_bytecode
            sys.dont_write_bytecode = True
            try:
                import importlib.util
                spec = importlib.util.spec_from_file_location("backends_init_doctor", path)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                return mod, d
            except Exception:        # noqa: BLE001 — degradación: sin comprobación de red en vivo
                return None, None
            finally:
                sys.dont_write_bytecode = previo
    return None, None


def _ids_backend_declarados(cap):
    """Ids de backend que declara la propia capacidad en su `health` (`backends` — varios — o
    `backend` — uno —); si no declara ninguno, su propio `id`.

    gap 99 (iniciativa de memoria de grafo, fix1 Fase 3): `/doctor` buscaba `backends.<cap_id>` en el
    `config_path`, es decir, asumía que la clave del backend en la config es el id de la
    capacidad. Con el backend declarado bajo otra clave (lo normal: la plantilla de fábrica ocupa
    la clave literal), no había fila `(backend)` ni comprobación de red en vivo aunque la
    capacidad estuviera activa. Sigue siendo genérico: es la capacidad quien dice su id, no
    `/doctor` quien lo adivina."""
    salud = cap.get("health")
    if isinstance(salud, dict):
        varios = salud.get("backends")
        if isinstance(varios, list) and varios:
            return [str(b) for b in varios]
        uno = salud.get("backend")
        if isinstance(uno, str) and uno:
            return [uno]
    return [cap["id"]]


class _EntradaInvalida:
    """#179: la entrada `backends.<id>` de la config de una capacidad no se puede usar (`backends` o
    `backends.<id>` no son objetos): error de CONFIGURACIÓN de esa capacidad, nunca un traceback."""

    def __init__(self, detalle):
        self.detalle = detalle

    def get(self, _clave, defecto=None):
        return defecto


def _leer_backend_entry(project, cap, backend_id=None):
    """Entrada cruda `backends.<id>` (`{"type", "enabled", "config": {...}}`) del `config_path`
    que la propia capacidad declara — genérico: busca el id que la capacidad declara (o, sin
    declaración, su propio `cap['id']`) dentro de su propio fichero, nunca asume cuál es. `{}` si
    no hay; `_EntradaInvalida` (#179) si `backends` o `backends.<id>` existen y no son objetos."""
    bid = backend_id or cap["id"]
    path = cap.get("config_path")
    if not path:
        return {}
    ruta = path if os.path.isabs(path) else os.path.join(project, path)
    datos, _err = _leer_json(ruta)
    if not isinstance(datos, dict):
        return {}
    backends = datos.get("backends")
    if backends is None:
        return {}
    if not isinstance(backends, dict):
        return _EntradaInvalida(f"{path}: `backends` debe ser un objeto")
    entrada = backends.get(bid)
    if entrada is None:
        return {}
    if not isinstance(entrada, dict):
        return _EntradaInvalida(f"{path}: `backends.{bid}` debe ser un objeto")
    return entrada


def _leer_backend_entries(project, cap):
    """M7 + gap 99: `{backend_id: entrada}` de TODOS los backends que declara la capacidad
    (`_ids_backend_declarados`), leídos UNA vez por capacidad y reutilizados por `_requiere_red` y
    `_linea_capacidad`."""
    return {bid: _leer_backend_entry(project, cap, bid) for bid in _ids_backend_declarados(cap)}


def _requiere_red(cap, entrada, backends_mod):
    """#167/M7 (regla GENÉRICA): la capacidad se comprueba EN VIVO (red) en `_linea_capacidad` —
    activa, sin `health` en `error`, con backend declarado (`type`) y con el cargador de backends
    disponible—; las demás tienen su fila ya calculada (coste cero)."""
    salud = cap.get("health")
    estado = salud.get("estado") if isinstance(salud, dict) else salud
    return (bool(cap.get("enabled")) and estado != "error" and backends_mod is not None
            and isinstance(entrada, dict) and bool(entrada.get("type")))


# --8<-- sanear_detalle (funcion) — REPLICADO LITERAL en las DOS copias declaradas del bloque `sanear_detalle` de agent-kits/shared/copias.json
# Gap #93 (Minor, fix5): la clase [\x00-\x1f\x7f] dejaba pasar tres familias que TAMBIEN
# falsifican una linea de log o invierten visualmente el texto de un mensaje/`causa`: los
# controles C1 (\x80-\x9f, entre ellos CSI \x9b), los separadores Unicode de linea/parrafo
# ( / , que muchos visores rompen como salto de linea) y los controles bidi
# (‪-‮ RLO/LRO..., ⁦-⁩ isolates), con los que un texto hostil del servidor
# puede reordenar lo que el humano lee sin cambiar un solo byte del resto.
_CONTROL_O_ANSI_RE = re.compile(
    r"\x1b\[[0-9;]*[A-Za-z]|[\x00-\x1f\x7f-\x9f  ‪-‮⁦-⁩]")
_SANEADO_TOPE_CHARS = 200


def _sanear_detalle(texto):
    """Recorta a 200 caracteres y sustituye caracteres de control (incluidas las secuencias ANSI
    `ESC[...`, los C1, los separadores Unicode y los controles bidi) por un espacio; ver
    comentario arriba para el porque de cada regla."""
    saneado = _CONTROL_O_ANSI_RE.sub(" ", str(texto))
    return saneado[:_SANEADO_TOPE_CHARS]
# --8<-- fin sanear_detalle (funcion)


def _sanear_remedio(texto):
    """Como `_sanear_detalle`, pero si no cabe corta antes de la orden que quedaría a medias."""
    remedio = _sanear_detalle(texto)
    if remedio != str(texto) and remedio.count("`") % 2:
        remedio = remedio[:remedio.rindex("`")].rstrip() + "…"
    return remedio


def _dato(texto):
    """Texto de un fichero del proyecto para enseñarlo como dato: en una línea y sin nada que parezca una orden."""
    return _sanear_detalle(texto).replace("`", "'")


def _config_error_parts(fichero, detalle):
    """Keep the file's tail and validation field under separate bounded budgets."""
    try:
        path = os.path.join(HERE, "redact.py")
        spec = importlib.util.spec_from_file_location("doctor_config_redact", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        name = _CONTROL_O_ANSI_RE.sub(" ", module.redactar(str(fichero)))
        message = _CONTROL_O_ANSI_RE.sub(" ", module.redactar(str(detalle)))
    except (OSError, ImportError, AttributeError, SyntaxError, TypeError, ValueError):
        return "configuración", "detalle no disponible: redactor ausente"
    compact = name if len(name) <= _SANEADO_TOPE_CHARS else "…" + name[-(_SANEADO_TOPE_CHARS - 1):]
    # Backend validation may include the same absolute path before the field.
    # It is displayed separately, so it must not consume the field's budget.
    if name and message.startswith(name + ":"):
        message = message[len(name) + 1:].lstrip()
    elif name:
        message = message.replace(name, compact)
    return _sanear_detalle(compact), _sanear_detalle(message)


CAPACIDAD_TIMEOUT_MS_TOPE = 2000  # gap 94: ninguna comprobación de red individual pasa de esto
CAPACIDADES_PRESUPUESTO_S = 5.0  # gap 94: tope TOTAL del bloque completo, no solo por capacidad
_CAPACIDAD_TOPE_MS_MINIMO = 300  # gap 133 (fix3, knowledge-services): nunca recortar `tope_ms`
                                 # por debajo de esto — un timeout de pocos ms sobre una red local
                                 # normal declara «apagado»/«error» un backend SANO (falso
                                 # negativo), y encima con un remedio inútil («enciende el stack»,
                                 # cuando el problema es el propio recorte). Si el presupuesto
                                 # restante del bloque no llega a este mínimo, la capacidad se
                                 # marca «recortada: sin comprobar» en vez de comprobarse con un
                                 # timeout que ya sabemos que va a dar un falso apagado.


CAPACIDAD_MARGEN_MS = 500        # C-09a (tope estricto): margen FIJO sobre `tope_ms`. Medido con un
                                 # blackhole TCP: `health()` y `verify()` respetan cada uno su
                                 # timeout, pero se ejecutan uno tras otro (2 x tope_ms = 4,02 s con
                                 # tope_ms=2000). La sonda corre en un hilo `daemon` y /doctor deja
                                 # de esperar a `tope_ms` + este margen; el hilo abandonado no
                                 # escribe nada (health/verify son solo lectura).


CAPACIDAD_VENTANA_TOPE = 200     # gap #119 (fix2 de la Fase 3 del ciclo en curso): /doctor es un
                                 # DIAGNOSTICO, no una verificacion exhaustiva. Un adaptador que
                                 # declare `max_episodes` (la ventana de lectura que barre su
                                 # `verify()`) la recibe recortada a esto: con la ventana entera,
                                 # el escenario de referencia de knowledge-services transferia
                                 # ~15 MiB POR BACKEND en cada pasada de /doctor. Es una clave del
                                 # vocabulario COMPARTIDO de config de backends, no de ninguna
                                 # capacidad concreta (CA-14: /doctor no nombra ningun backend).


def _cfg_con_timeout_topado(cfg_adaptador, tope_ms=CAPACIDAD_TIMEOUT_MS_TOPE):
    """gap 94: copia `cfg_adaptador` con `health.timeout_ms` recortado a `tope_ms`
    (`CAPACIDAD_TIMEOUT_MS_TOPE` por defecto) — `/doctor` es un diagnóstico rápido, nunca debería
    quedarse colgado minutos por un `timeout_ms` generoso pensado para una publicación real.
    gap 124: `tope_ms` puede ser MENOR que la constante estática cuando ya queda poco presupuesto
    del bloque (`bloque_capacidades`), para que la suma de capacidades nunca lo rebase.

    gap 133 (fix3): `tope_ms` se protege con un suelo (`_CAPACIDAD_TOPE_MS_MINIMO`) ANTES de
    aplicarlo — antes, un `tope_ms=0` (posible si `bloque_capacidades` llegaba a pasarlo, o si un
    llamador directo lo hacía) se escribía tal cual en `health_cfg["timeout_ms"]`, y
    un adaptador que normaliza el timeout trata `valor <= 0` como "no configurado" y cae SILENCIOSAMENTE
    al default de 800 ms — el recorte de `/doctor` desaparecía sin aviso justo en el caso límite."""
    cfg = dict(cfg_adaptador or {})
    health_cfg = dict(cfg.get("health") or {})
    tope_ms = max(int(tope_ms), _CAPACIDAD_TOPE_MS_MINIMO) if tope_ms else _CAPACIDAD_TOPE_MS_MINIMO
    actual = health_cfg.get("timeout_ms")
    if not isinstance(actual, (int, float)) or actual > tope_ms:
        health_cfg["timeout_ms"] = tope_ms
    cfg["health"] = health_cfg
    # gap #119 (fix2 de la Fase 3 del ciclo en curso): el tope se quedaba en `health.timeout_ms` y el
    # `timeout_ms` de NIVEL SUPERIOR -el de las llamadas que hace `verify()`- se colaba entero,
    # asi que `CAPACIDAD_TIMEOUT_MS_TOPE` no aplicaba a la mitad cara del diagnostico.
    actual_superior = cfg.get("timeout_ms")
    if not isinstance(actual_superior, (int, float)) or actual_superior > tope_ms:
        cfg["timeout_ms"] = tope_ms
    # gap #119: y la VENTANA de lectura se acota siempre (declarada o no) para que `verify()` en
    # /doctor no barra el grafo entero.
    ventana = cfg.get("max_episodes")
    if not isinstance(ventana, int) or isinstance(ventana, bool) or ventana > CAPACIDAD_VENTANA_TOPE:
        cfg["max_episodes"] = CAPACIDAD_VENTANA_TOPE
    return cfg


def _verificacion_incompleta(cap_id, verificacion, cfg_adaptador, aviso_verify):
    sin_confirmar = verificacion.get("no_verificado") or "?"
    # gap #148 (Important, fix4 de la Fase 3 del ciclo en curso): esa rama se combinaba con
    # el recorte de ventana de #119 (`CAPACIDAD_VENTANA_TOPE`) y convertia TODA instalacion
    # con mas entradas que la ventana en un ⚠️ permanente, con un remedio («sube
    # `max_respuesta_kb`/`max_episodes`») que el propio /doctor pisa al recortar. Si el
    # backend declara un `total` (entradas a verificar) MAYOR que la ventana que /doctor le
    # paso, el limite es NUESTRO, no suyo: la fila lo dice (informativa) y manda a la
    # verificacion completa, que no la hace un diagnostico rapido.
    ventana = cfg_adaptador.get("max_episodes")
    total = verificacion.get("total")
    if (isinstance(total, int) and not isinstance(total, bool)
            and isinstance(ventana, int) and total > ventana):
        return linea(INFO, f"{cap_id} (backend)",
                     f"verificación acotada a {ventana} de {total} entrada(s) por /doctor "
                     f"(diagnóstico rápido): {sin_confirmar} sin confirmar; un desfase "
                     f"fuera de esa ventana no se ve desde aquí",
                     "verificación completa: `python skills/knowledge-services/scripts/"
                     "knowledge-sync.py --backend <id> --check`")
    # El conteo se dice UNA vez: el `aviso` del adaptador ya lo trae (#148), asi que ese
    # fragmento no se repite detras del nuestro.
    extra = " · ".join(t for t in aviso_verify.split(" · ")
                       if f"{sin_confirmar} entrada(s) sin confirmar" not in t)
    return linea(AVISO, f"{cap_id} (backend)",
                 f"verificación incompleta: {sin_confirmar} entrada(s) sin confirmar"
                 + (f" · {extra}" if extra else ""),
                 _sanear_remedio(verificacion.get("remedio") or "")
                 or "sube los topes de lectura del backend (`max_respuesta_kb`/"
                    "`max_episodes`) en `taxonomy.json` y vuelve a pasar /doctor")


def _linea_verificacion_backend(cap_id, verificacion, aviso_verify):
    if verificacion.get("estado") == "no_verificable":
        # gap #152 (Minor, fix4 de la Fase 3 del ciclo en curso): el CUARTO veredicto («no he
        # podido verificar»: backend en `mode: off`, sin endpoint, respuesta ilegible) caia en
        # la rama de desfase y salia como «export atrasado (0 desfase(s)): sin motivo
        # detallado» — un atraso inventado sobre una verificacion que no llego a hacerse.
        return linea(INFO, f"{cap_id} (backend)",
                     "verificación no disponible: "
                     + (_sanear_detalle(verificacion.get("razon") or "") or "sin motivo detallado"),
                     _sanear_remedio(verificacion.get("remedio") or "")
                     or "normal si el backend no está en modo verificable; revisa su `config` "
                        "en `taxonomy.json` si esperabas verificación")
    if verificacion.get("ok", True):
        if aviso_verify:
            # gap #133/#147: el `aviso` de un `verify` SIN desfase (p. ej. el remedio de
            # migracion `--rebuild` del gap #126) se tiraba: ningun consumidor lo mostraba.
            return linea(AVISO, f"{cap_id} (backend)", f"sano, sin desfase, con aviso: {aviso_verify}",
                         _sanear_remedio(verificacion.get("remedio") or "")
                         or "sigue el remedio que nombra el aviso del backend")
        return linea(OK, f"{cap_id} (backend)", "sano, sin desfase")
    if verificacion.get("razon") == "nunca_sincronizado":
        # gap 119: distinto de un desfase real (gap 87) — todavía no hay ninguna publicación
        # previa, así que "export atrasado (0 desfase(s))" sería engañoso (no hay nada atrasado,
        # simplemente no se ha sincronizado nunca).
        return linea(AVISO, f"{cap_id} (backend)", "nunca sincronizado (sin publicación previa)",
                     "publica por primera vez: `python skills/knowledge-services/scripts/knowledge-sync.py --rebuild`")
    desfases = verificacion.get("desfase") or []
    primero = desfases[0] if desfases else {}
    extra = f" · … y {len(desfases) - 1} más" if len(desfases) > 1 else ""
    return linea(AVISO, f"{cap_id} (backend)",
                 f"export atrasado ({len(desfases)} desfase(s)): {_sanear_detalle(primero.get('motivo') or 'sin motivo detallado')}{extra}",
                 _sanear_remedio(primero.get("remedio") or "reindexa el backend externo"))


def _verificacion_backend(cap_id, adaptador, cfg_adaptador):
    try:
        verificacion = adaptador.verify(cfg_adaptador) or {}
    except Exception as e:       # noqa: BLE001
        return linea(AVISO, f"{cap_id} (backend)", f"`verify()` lanzó {type(e).__name__}: {_sanear_detalle(e)}",
                     "revisa la configuración de red del backend en `taxonomy.json`")
    # gap #133 (Important, fix3 de la Fase 3 del ciclo en curso): `verify()` tiene TRES
    # veredictos, no dos. Con la ventana de lectura cortada (`estado: incompleto`), «sin
    # desfase» es mentira: el adaptador no ha podido mirar. Y como /doctor recorta la ventana
    # a `CAPACIDAD_VENTANA_TOPE`, esa rama es la NORMAL en cuanto el grupo crece — pintarla
    # como OK dejaba a /doctor estructuralmente incapaz de avisar de un desfase real.
    aviso_verify = _sanear_detalle(verificacion.get("aviso") or "")
    if verificacion.get("estado") == "incompleto" or verificacion.get("no_verificado"):
        return _verificacion_incompleta(cap_id, verificacion, cfg_adaptador, aviso_verify)
    return _linea_verificacion_backend(cap_id, verificacion, aviso_verify)


def _linea_backend_no_sano(cap_id, estado, detalle):
    if estado == "off":
        if "timeout" in detalle.lower():
            return linea(INFO, f"{cap_id} (backend)", f"timeout comprobando la salud ({detalle})",
                         "normal si el stack externo está apagado o es lento; enciéndelo/ajusta el timeout y vuelve a pasar /doctor")
        return linea(INFO, f"{cap_id} (backend)", detalle or "sin conexión",
                     "normal si el stack externo está apagado; enciéndelo y vuelve a pasar /doctor")
    if estado == "degradado":
        return linea(AVISO, f"{cap_id} (backend)", detalle or "degradado", "revisa el estado del stack externo")
    if estado == "error":
        # gap 100: el ❌ de /doctor se reserva para un error de CONFIG de la propia capacidad
        # (taxonomy.json inválido, ver `_linea_capacidad`); un backend externo en error es un
        # AVISO — /doctor no debe salir con exit 1 solo porque el stack externo esté caído/mal.
        return linea(AVISO, f"{cap_id} (backend)", detalle or "error", "revisa el stack externo y `taxonomy.json`")
    return linea(INFO, f"{cap_id} (backend)", f"estado desconocido: {estado!r}", "revisa el adaptador de este backend")


def _lineas_capacidades_backend(cap_id, capacidades):
    """Convierte las capacidades declaradas por health() en filas del informe."""
    estados = {"off": INFO, "sano": OK, "degradado": AVISO, "error": AVISO, "no_aplica": INFO, "aviso": AVISO}
    if not isinstance(capacidades, list):
        return []
    filas = []
    for capacidad in capacidades:
        if not isinstance(capacidad, dict):
            continue
        nombre = capacidad.get("nombre")
        if not isinstance(nombre, str) or not nombre.strip():
            continue
        etiqueta = f"{cap_id} (backend) · {_sanear_detalle(nombre)}"
        estado = capacidad.get("estado")
        if not isinstance(estado, str) or estado not in estados:
            filas.append(linea(AVISO, etiqueta, f"estado desconocido: {_sanear_detalle(estado)}",
                               "revisa el adaptador de este backend"))
            continue
        detalle = _sanear_detalle(capacidad.get("detalle") or estado)
        remedio = _sanear_remedio(capacidad.get("remedio") or "")
        if estados[estado] == AVISO and not remedio:
            remedio = "revisa el estado del stack externo"
        filas.append(linea(estados[estado], etiqueta, detalle, remedio))
    return filas


def _linea_capacidad_backend(cap_id, tipo, cfg_adaptador, backends_mod, backends_dir,
                             project=None, tope_ms=CAPACIDAD_TIMEOUT_MS_TOPE):
    """Envoltorio con TOPE DURO (C-09a, CA-16): ejecuta `_linea_capacidad_backend_sonda` en un hilo
    `daemon` y espera como mucho `tope_ms` + `CAPACIDAD_MARGEN_MS`; si no termina, lo abandona y
    devuelve un aviso «no comprobado». Sin tipo declarado devuelve None (sin hilo). Nunca lanza."""
    if not tipo:
        return None
    caja = {}

    def _correr():
        try:
            caja["linea"] = _linea_capacidad_backend_sonda(cap_id, tipo, cfg_adaptador, backends_mod,
                                                           backends_dir, project=project, tope_ms=tope_ms)
        except Exception as e:  # noqa: BLE001 — una sonda rota no tumba /doctor
            caja["linea"] = linea(AVISO, f"{cap_id} (backend)", f"la comprobación lanzó {type(e).__name__}: {e}",
                                  "revisa la configuración del backend en `taxonomy.json`")

    hilo = threading.Thread(target=_correr, name=f"doctor-sonda-{cap_id}", daemon=True)
    hilo.start()
    tope_s = (max(int(tope_ms or 0), _CAPACIDAD_TOPE_MS_MINIMO) + CAPACIDAD_MARGEN_MS) / 1000.0
    hilo.join(timeout=tope_s)
    if hilo.is_alive():
        return linea(AVISO, f"{cap_id} (backend)",
                     f"no comprobado: el backend no respondió dentro del tope de {tope_s:.1f}s de /doctor",
                     "revisa que el servicio esté encendido y responda, y vuelve a pasar /doctor")
    return caja.get("linea")


def _linea_capacidad_backend_sonda(cap_id, tipo, cfg_adaptador, backends_mod, backends_dir,
                                   project=None, tope_ms=CAPACIDAD_TIMEOUT_MS_TOPE):
    """Comprobación de red EN VIVO de una capacidad con backend declarado (`type` + su
    `config` propia), vía el contrato de adaptador (`health`/`verify`) — `cfg_adaptador` es
    EXACTAMENTE lo que `knowledge-sync.py` le pasaría (`decl.get("config")`, nunca la entrada
    entera), MÁS `_root` (gap 111: la raíz real del proyecto diagnosticado, para que un backend
    que resuelva rutas relativas — p. ej. un `dir` de salida, gap 88 — no caiga
    al CWD del proceso de `/doctor`). `None` si no aplica (sin `type` declarado) — el llamador
    cae entonces al texto genérico `doctor` de la propia capacidad. Nunca lanza."""
    if not tipo:
        return None
    cfg_adaptador = dict(cfg_adaptador or {})
    if project is not None:
        cfg_adaptador["_root"] = os.path.abspath(project)  # gap 111
    cfg_adaptador = _cfg_con_timeout_topado(cfg_adaptador, tope_ms)  # gap 94 / gap 124
    tope_s = max(int(tope_ms or 0), _CAPACIDAD_TOPE_MS_MINIMO) / 1000
    cfg_adaptador.update(_deadline_at=time.monotonic() + tope_s, _read_only=True)
    try:
        adaptador = backends_mod.cargar_adaptador(tipo, [backends_dir])
    except backends_mod.AdaptadorNoDisponible as e:
        # intento 2 (gap 4): el `type` y el mensaje del cargador llevan texto de `taxonomy.json` (del
        # proyecto): se sanean como el resto de /doctor (controles C0/C1, ESC/OSC, bidi). Gap 5: /doctor
        # solo carga `backends/` del plugin; un adaptador de carpeta propia se comprueba con el sincronizador.
        return linea(AVISO, f"{cap_id} (backend)",
                     f"adaptador `{_sanear_detalle(tipo)}` no disponible: {_sanear_detalle(e)}",
                     "revisa el campo `type` en `taxonomy.json`, o añade el adaptador del backend "
                     "(guía: `skills/knowledge-services/references/add-backend.md`); /doctor solo mira "
                     "`backends/` del plugin: si tu adaptador está fuera, compruébalo con "
                     "`knowledge-sync.py --backends-dir … --check`")
    try:
        salud = adaptador.health(cfg_adaptador) or {}
    except Exception as e:           # noqa: BLE001 — una capacidad opcional rota no tumba /doctor
        return linea(AVISO, f"{cap_id} (backend)", f"`health()` lanzó {type(e).__name__}: {_sanear_detalle(e)}",
                     "revisa la configuración de red del backend en `taxonomy.json`")
    filas = _lineas_capacidades_backend(cap_id, salud.get("capacidades"))
    estado = salud.get("estado")
    detalle = salud.get("detalle", "") or ""
    if estado == "sano":
        verificacion = _verificacion_backend(cap_id, adaptador, cfg_adaptador)
        if not filas:
            return verificacion
        if verificacion["estado"] != OK:
            filas.append(verificacion)
        return filas
    return filas or _linea_backend_no_sano(cap_id, estado, detalle)


def _linea_capacidad(project, cap, backends_mod, backends_dir, tope_ms=CAPACIDAD_TIMEOUT_MS_TOPE,
                     deadline=None, entradas=None):
    """Una fila por capacidad registrada (`capabilities.enumerar()`): error de configuración
    primero (p. ej. `taxonomy.json` inválido, con fichero+detalle+arreglo; #179: `backends` o
    `backends.<id>` que no son objetos), desactivada después, y si está activa con backend declarado,
    la comprobación EN VIVO de `_linea_capacidad_backend` (si no aplica, el texto genérico `doctor` de
    la propia capacidad, sin red). `tope_ms` (gap 124) es el presupuesto de red RESTANTE del bloque,
    no siempre `CAPACIDAD_TIMEOUT_MS_TOPE`. `entradas` (M7): las de `_leer_backend_entries`
    (`{backend_id: entrada}`), si el llamador ya las leyó (una sola lectura por capacidad).

    gap #119 (fix2 de la Fase 3 del ciclo en curso): `deadline` (un instante de `time.monotonic()`) es el
    presupuesto COMPARTIDO del bloque, y se re-evalúa DENTRO del bucle por backend — antes solo se
    miraba una vez por CAPACIDAD, así que una capacidad con N backends declarados (situación
    nominal del gap 99) multiplicaba por N el coste de red sin ningún aviso de recorte. Al
    agotarse, los backends que faltan salen como «no comprobado: presupuesto», nunca en silencio
    y nunca esperando."""
    salud = cap.get("health")
    estado = salud.get("estado") if isinstance(salud, dict) else salud
    if estado == "error":
        # gap #137 (Minor, CWE-117, fix3 de la Fase 3 del ciclo en curso): #122 saneó la etiqueta
        # multi-backend pero no ESTA rama, que interpola crudos el `detalle` de validación de
        # `taxonomy.json` y su `fichero` — los dos vienen del proyecto, no del plugin (probe: 711
        # caracteres con ESC/RLO/C1 en la línea de /doctor).
        fichero, detalle = _config_error_parts(
            (salud.get("fichero") if isinstance(salud, dict) else None) or cap.get("config_path") or "?",
            salud.get("detalle", "") if isinstance(salud, dict) else "")
        return linea(ERROR, cap["id"], f"{fichero}: {detalle}", f"corrige `{fichero}`")
    if entradas is None:
        entradas = _leer_backend_entries(project, cap)
    for entrada in entradas.values():
        if isinstance(entrada, _EntradaInvalida):                               # #179
            fichero, detalle = _config_error_parts(cap.get("config_path") or "?", entrada.detalle)
            return linea(ERROR, cap["id"], f"{fichero}: {detalle}", f"corrige `{fichero}`")
    if estado == "retirada":
        # Regla GENÉRICA: una capacidad retirada cuya config antigua sigue en el proyecto avisa (nunca ❌)
        # con su propio texto y el arreglo que declara su `health` (p. ej. el exportador que la sustituye).
        return linea(AVISO, cap["id"], _sanear_detalle(cap.get("doctor") or "capacidad retirada"),
                     _sanear_remedio(salud.get("arreglo", "")))
    if not cap.get("enabled"):
        return linea(INFO, cap["id"], "desactivado", "opcional: sigue el `setup_step` del registro si quieres activarla")
    if backends_mod is not None:
        # gap 99: UNA fila por backend declarado por la capacidad (normalmente uno); con varios,
        # la etiqueta lleva la clave para que se distingan.
        ids = _ids_backend_declarados(cap)
        lineas = []
        for i, bid in enumerate(ids):
            # gap #122 (CWE-117/1007, fix2 de la Fase 3 del ciclo en curso): la clave del backend viene de `taxonomy.json` y con UN solo
            # backend la etiqueta era `cap["id"]` (ya saneado en origen); con varios se interpolaba
            # CRUDA en el markdown de /doctor. Se sanea SOLO la etiqueta: la clave cruda sigue
            # siendo la que busca `_leer_backend_entry` en el fichero.
            etiqueta = cap["id"] if len(ids) == 1 else f"{cap['id']}:{_sanear_detalle(bid)}"
            # gap #119: presupuesto compartido, re-evaluado por BACKEND (no una vez por capacidad).
            restante_ms = None if deadline is None else (deadline - time.monotonic()) * 1000
            if restante_ms is not None and restante_ms < _CAPACIDAD_TOPE_MS_MINIMO:
                for pendiente in ids[i:]:
                    etiqueta_p = (cap["id"] if len(ids) == 1
                                  else f"{cap['id']}:{_sanear_detalle(pendiente)}")
                    lineas.append(linea(AVISO, f"{etiqueta_p} (backend)",
                                        "no comprobado: presupuesto de red del bloque agotado",
                                        "vuelve a pasar /doctor, o revisa la red del backend más lento"))
                break
            tope_backend = tope_ms if restante_ms is None else min(tope_ms, int(restante_ms))
            entrada = entradas.get(bid)
            if entrada is None:
                entrada = _leer_backend_entry(project, cap, bid)
            l = _linea_capacidad_backend(etiqueta, entrada.get("type"), entrada.get("config") or {},
                                         backends_mod, backends_dir, project=project,
                                         tope_ms=tope_backend)
            if l is not None:
                lineas.extend(l if isinstance(l, list) else [l])
        if len(lineas) == 1:
            return lineas[0]
        if lineas:
            return lineas
    return linea(INFO, cap["id"], cap.get("doctor") or "activa")


def _optin_sin_configurar(project, cap):
    """Regla GENÉRICA del contrato de capacidades (fix1 de la Fase 1, gap #9): una
    capacidad DESACTIVADA, sin error, cuyo `config_path` declarado no existe en el proyecto es un
    opt-in que el proyecto no ha tocado — cero impacto: no pinta fila salvo `--verbose`. Sin
    `config_path` declarado no se puede saber, así que se muestra (conservador)."""
    salud = cap.get("health")
    estado = salud.get("estado") if isinstance(salud, dict) else salud
    ruta = cap.get("config_path")
    if cap.get("enabled") or estado == "error" or not ruta:
        return False
    return not os.path.exists(ruta if os.path.isabs(ruta) else os.path.join(project, ruta))


def _acepta_plazo(fn):
    """#164: `enumerar` admite `plazo_s` (registros anteriores no: se les llama sin el)."""
    import inspect
    try:
        params = inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return False
    return "plazo_s" in params or any(p.kind is inspect.Parameter.VAR_KEYWORD for p in params.values())


def bloque_capacidades(plugin_root, project, verbose=False, runtime="claude"):
    cap_mod = _cargar_capabilities(plugin_root)
    if cap_mod is None:
        return {"clave": "capacidades", "titulo": "Capacidades opcionales",
                "lineas": [linea(INFO, "capacidades opcionales", "`capabilities.py` no disponible",
                                 "instalación parcial: reinstala el plugin o comprueba `agent-kits/shared/`")]}
    backends_mod, backends_dir = _cargar_backends_loader(plugin_root)
    # #164 (regla GENERICA del contrato): el reloj del presupuesto TOTAL arranca ANTES de `enumerar()`
    # —una capacidad puede tardar al evaluarse (un recuento acotado)— y, si el registro lo acepta,
    # `enumerar()` recibe como `plazo_s` el presupuesto del bloque; lo que gaste cuenta para el resto.
    inicio = time.monotonic()
    if _acepta_plazo(cap_mod.enumerar):
        capacidades = cap_mod.enumerar(project, plazo_s=CAPACIDADES_PRESUPUESTO_S)
    else:
        capacidades = cap_mod.enumerar(project)
    if not capacidades:
        return {"clave": "capacidades", "titulo": "Capacidades opcionales",
                "lineas": [linea(INFO, "capacidades opcionales", "sin capacidades registradas")]}
    if not verbose:
        capacidades = [c for c in capacidades if not _optin_sin_configurar(project, c)]
        if not capacidades:
            return {"clave": "capacidades", "titulo": "Capacidades opcionales",
                    "lineas": [linea(INFO, "capacidades opcionales", "ninguna configurada en este proyecto",
                                     "`--verbose` lista también los opt-in sin configurar")]}
    # gap 94: tope TOTAL del bloque (no solo por capacidad) — con muchas capacidades opcionales
    # activas y una red lenta, /doctor no debe convertirse en un diagnóstico de minutos.
    # gap 124: el tope POR CAPACIDAD (`tope_ms`) se recorta al presupuesto RESTANTE del bloque
    # (no siempre `CAPACIDAD_TIMEOUT_MS_TOPE` completo), para que la suma de varias capacidades
    # activas nunca rebase `CAPACIDADES_PRESUPUESTO_S`; y el aviso de recorte cita el tiempo
    # transcurrido REAL, no el tope nominal configurado (pueden diferir si una sola capacidad
    # lenta ya lo rebasó por sí sola).
    # #167 (regla GENÉRICA): el presupuesto solo acota la comprobación DE RED; una capacidad que no la
    # requiere (`_requiere_red`: sin backend declarado, desactivada o con su config en error) pinta SIEMPRE
    # su fila —ya calculada por `enumerar()`: coste cero—, así que un error de config nunca se pierde.
    ls = []
    sin_comprobar = []
    for cap in capacidades:
        entradas = _leer_backend_entries(project, cap)  # M7: una vez por capacidad
        for entrada in entradas.values():
            # `_runtime` llega a todos los adaptadores, como `_root`; quien no lo usa lo ignora.
            if isinstance(entrada, dict) and isinstance(entrada.get("config") or {}, dict):
                entrada["config"] = dict(entrada.get("config") or {}, _runtime=runtime)
        if not any(_requiere_red(cap, e, backends_mod) for e in entradas.values()):
            resultado = _linea_capacidad(project, cap, backends_mod, backends_dir, entradas=entradas)
            ls.extend(resultado) if isinstance(resultado, list) else ls.append(resultado)
            continue
        transcurrido_s = time.monotonic() - inicio
        restante_s = CAPACIDADES_PRESUPUESTO_S - transcurrido_s
        # gap 133 (fix3): si lo que queda de presupuesto no llega ni al SUELO
        # (`_CAPACIDAD_TOPE_MS_MINIMO`), no tiene sentido comprobar con un timeout que ya sabemos
        # que va a declarar «apagado»/«error» un backend sano — se trata igual que presupuesto
        # agotado (se cuenta como recortada, no como comprobada con un dato falso).
        if sin_comprobar or restante_s * 1000 < _CAPACIDAD_TOPE_MS_MINIMO:
            sin_comprobar.append(cap["id"])
            continue
        tope_ms = min(CAPACIDAD_TIMEOUT_MS_TOPE, int(restante_s * 1000))
        # gap #119: el mismo presupuesto, como DEADLINE, entra en el bucle por backend.
        resultado = _linea_capacidad(project, cap, backends_mod, backends_dir, tope_ms=tope_ms,
                                     deadline=inicio + CAPACIDADES_PRESUPUESTO_S, entradas=entradas)
        # gap 99: una capacidad puede rendir VARIAS filas (un backend declarado por cada id).
        ls.extend(resultado) if isinstance(resultado, list) else ls.append(resultado)
    if sin_comprobar:
        transcurrido_final_s = time.monotonic() - inicio
        ls.append(linea(AVISO, "capacidades opcionales",
                         f"comprobación de red recortada: {len(sin_comprobar)} capacidad(es) sin comprobar "
                         f"({', '.join(sin_comprobar)}; tope de {CAPACIDADES_PRESUPUESTO_S:.0f}s del bloque, "
                         f"{transcurrido_final_s:.1f}s transcurridos)",
                         "vuelve a pasar /doctor, o revisa la red del backend más lento"))
    return {"clave": "capacidades", "titulo": "Capacidades opcionales", "lineas": ls}


# ------------------------------------------------------------------ e) memoria técnica (memory-retrieval T-10)

# --8<-- celdas de tabla Markdown COMPARTIDAS — REPLICADO LITERAL en scripts/lint_plugin.py,
# agent-kits/shared/knowledge-find.py y agent-kits/shared/doctor.py (los scripts son standalone: el paquete
# portable los copia sueltos, sin import común); tests/test_knowledge_index.py compara las copias byte a byte.
def celdas_md(fila):
    """Celdas de una fila `| a | b |` respetando `|` dentro de acentos graves."""
    out, actual, en_codigo = [], [], False
    for ch in fila.strip():
        if ch == "`":
            en_codigo = not en_codigo
        if ch == "|" and not en_codigo:
            out.append("".join(actual).strip())
            actual = []
        else:
            actual.append(ch)
    out.append("".join(actual).strip())
    if out and out[0] == "":
        out = out[1:]
    if out and out[-1] == "":
        out = out[:-1]
    return out
# --8<-- fin de celdas de tabla Markdown COMPARTIDAS


# --8<-- criterio del índice de knowledge COMPARTIDO (memory-retrieval T-04) — REPLICADO LITERAL en
# agent-kits/shared/doctor.py (la comprobación de /doctor es ESTE criterio, no una aproximación: antes tenía
# una local «equivalente» que dejaba pasar una fila hacia un fichero inexistente — revisión intento 1, gap 6);
# tests/test_knowledge_index.py compara las dos copias byte a byte. Necesita `celdas_md` (bloque de arriba).
KNOWLEDGE_INDICE_CARPETAS = ("adr", "gotchas", "lessons")


def filas_knowledge_index(texto):
    """(filas DENTRO de la tabla del índice, líneas con forma de fila que quedaron FUERA).

    La tabla es el bloque CONTIGUO de líneas `|` desde la cabecera `| Entrada |`; una línea en blanco la
    cierra (mismo criterio que `tabla_y_cola` en tests/test_roadmap_index.py). Cada fila →
    {linea (1-based), ruta (relativa a docs/knowledge, del enlace), id, area, celdas}.
    """
    lineas = texto.split("\n")
    ini = next((i for i, l in enumerate(lineas) if l.startswith("| Entrada |")), None)
    if ini is None:
        return [], []
    fin = ini
    while fin < len(lineas) and lineas[fin].startswith("|"):
        fin += 1

    def fila(n):
        c = celdas_md(lineas[n])
        entrada = re.sub(r"<!--.*?-->", "", c[0] if c else "")
        m = re.search(r"\]\(([^)\s]+)\)", entrada)
        return {"linea": n + 1, "ruta": m.group(1) if m else "", "id": c[1] if len(c) > 1 else "",
                "area": c[3] if len(c) > 3 else "", "celdas": c}

    dentro = [fila(n) for n in range(ini + 2, fin)]
    fuera = [fila(n) for n in range(fin, len(lineas)) if lineas[n].startswith("|") and len(celdas_md(lineas[n])) >= 3]
    return dentro, fuera


def lint_knowledge_index(root):
    """ERRORES del índice `docs/knowledge/README.md` (regla 10). [] si el proyecto no tiene `docs/knowledge/`."""
    base = os.path.join(root, "docs", "knowledge")
    if not os.path.isdir(base):
        return []
    ficheros = []
    for c in KNOWLEDGE_INDICE_CARPETAS:
        d = os.path.join(base, c)
        if os.path.isdir(d):
            ficheros += [f"{c}/{f}" for f in sorted(os.listdir(d)) if f.endswith(".md") and f.lower() != "readme.md"]
    indice = os.path.join(base, "README.md")
    if not os.path.isfile(indice):
        return [f"docs/knowledge/README.md: no existe y hay {len(ficheros)} entrada(s) en adr/, gotchas/, lessons/ — "
                f"sin índice ninguna es alcanzable (es el único camino de lectura)"] if ficheros else []
    try:
        texto = open(indice, encoding="utf-8-sig").read()
    except (OSError, UnicodeDecodeError) as e:
        return [f"docs/knowledge/README.md: no se puede leer ({e})"]
    dentro, fuera = filas_knowledge_index(texto)
    errs = []
    if not dentro and not fuera:
        return [f"docs/knowledge/README.md: no encuentro la tabla del índice (cabecera `| Entrada | ID | Tipo | Área | …`) "
                f"y hay {len(ficheros)} entrada(s)"] if ficheros else []
    for f in fuera:
        errs.append(f"docs/knowledge/README.md:{f['linea']}: fila «{f['id'] or f['ruta']}» fuera de la tabla (una línea en "
                    f"blanco la cierra en Markdown: se renderiza como texto con las barras) — muévela dentro")
    vistos_id, vistas_ruta = {}, {}
    for f in dentro:
        etiqueta = f"docs/knowledge/README.md:{f['linea']} ({f['id'] or 'sin ID'})"
        if not f["id"]:
            errs.append(f"{etiqueta}: fila sin ID")
        elif f["id"] in vistos_id:
            errs.append(f"{etiqueta}: ID repetido `{f['id']}` (ya en la línea {vistos_id[f['id']]})")
        else:
            vistos_id[f["id"]] = f["linea"]
        if not f["ruta"]:
            errs.append(f"{etiqueta}: la columna Entrada no enlaza a ningún fichero (`[`ruta`](ruta)`)")
        elif not os.path.isfile(os.path.join(base, f["ruta"])):
            errs.append(f"{etiqueta}: enlaza a `{f['ruta']}`, que no existe — biyección rota (fila sin fichero)")
        elif f["ruta"] in vistas_ruta:
            errs.append(f"{etiqueta}: ruta repetida `{f['ruta']}` (ya en la línea {vistas_ruta[f['ruta']]})")
        else:
            vistas_ruta[f["ruta"]] = f["linea"]
        if not f["area"]:
            errs.append(f"{etiqueta}: fila sin «Área» — para los ADR el área SOLO vive aquí; sin ella la entrada no se "
                        f"enruta (knowledge-find.py --area) ni se puede reconstruir")
    con_fila = {f["ruta"] for f in dentro}
    for rel in ficheros:
        if rel not in con_fila:
            errs.append(f"docs/knowledge/{rel}: entrada sin fila en docs/knowledge/README.md — invisible para el único "
                        f"camino de lectura; añade su fila (con «Área») en la tabla del índice")
    return errs
# --8<-- fin del criterio del índice de knowledge COMPARTIDO


def _cargar_knowledge_find(plugin_root):
    """`knowledge-find.py` como módulo (sin efectos): su parser del corpus y su lector del índice en
    modo `ro`. None si no está (instalación parcial) → recuento local mínimo."""
    for base in ((os.path.join(plugin_root, "agent-kits", "shared") if plugin_root else None), HERE):
        path = os.path.join(base, "knowledge-find.py") if base else None
        if path and os.path.isfile(path):
            previo = sys.dont_write_bytecode
            sys.dont_write_bytecode = True
            try:
                import importlib.util
                spec = importlib.util.spec_from_file_location("knowledge_find_doctor", path)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                return mod
            except Exception:        # noqa: BLE001 — degradación: recuento local
                return None
            finally:
                sys.dont_write_bytecode = previo
    return None


def _frontmatter_estado(path):
    try:
        with open(path, encoding="utf-8-sig", errors="replace") as fh:
            texto = fh.read(4000)
    except OSError:
        return ""
    m = re.search(r"^estado:\s*([a-záéíóú-]+)", texto, re.M | re.I)
    return m.group(1).lower() if m else ""


def _curadas(project, kf):
    """[(tipo, estado)] de las entradas curadas, con el parser del script si está, o local si no."""
    base = os.path.join(project, "docs", "knowledge")
    if kf is not None:
        try:
            return [(e["tipo"], e["estado"]) for e in kf.cargar_corpus(project)]
        except Exception:            # noqa: BLE001
            pass
    out = []
    for carpeta, _etq in KNOWLEDGE_CARPETAS:
        d = os.path.join(base, carpeta)
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            if fn.endswith(".md") and fn.lower() != "readme.md":
                tipo = {"adr": "adr", "gotchas": "gotcha", "lessons": "leccion"}[carpeta]
                out.append((tipo, _frontmatter_estado(os.path.join(d, fn)) or "?"))
    return out


def _indice_readme(project, n_curadas):
    """Biyección ficheros ↔ filas + «Área»: `lint_knowledge_index`, la copia LITERAL del criterio de
    `scripts/lint_plugin.py` (bloque `--8<--` de arriba, identidad afirmada por tests/test_knowledge_index.py).
    Así /doctor juzga con el mismo criterio que el linter y la suite aunque `plugin_root` resuelva a una copia
    instalada anterior: antes delegaba en ella y, si no traía `lint_knowledge_index`, caía a una comprobación
    local que solo veía «fichero sin fila» y «fila sin Área» — una fila hacia un fichero inexistente pasaba ✅."""
    try:
        errs = list(lint_knowledge_index(project))
    except Exception as e:           # noqa: BLE001 — nunca bloquea: se dice y se sigue
        errs = [f"docs/knowledge/README.md: no se pudo comprobar ({e.__class__.__name__}: {e})"]
    if not errs:
        return [linea(OK, "índice de memoria (README)",
                      f"biyección ficheros ↔ filas, enlaces y «Área» en las {n_curadas} entrada(s) (criterio de `lint_plugin.py`, copia literal con test de identidad)")]
    resto = f" · … y {len(errs) - 3} más" if len(errs) > 3 else ""
    return [linea(ERROR, "índice de memoria (README)", " · ".join(errs[:3]) + resto,
                  "añade la fila (con «Área») o corrige el enlace en `docs/knowledge/README.md`: una entrada sin "
                  "fila es INVISIBLE para el único camino de lectura y para los ADR el área solo vive ahí; "
                  "`python3 scripts/lint_plugin.py` y `tests/test_knowledge_index.py` lo comprueban")]


def _ledgers_cerrados(roadmap):
    """[(slug sin fecha, fecha de cierre)] de los `tasks.md` con `estado: completado`; la fecha es
    `actualizado:` del frontmatter (o la del nombre de la carpeta si falta)."""
    out = []
    for d in sorted(os.listdir(roadmap)) if os.path.isdir(roadmap) else []:
        t = os.path.join(roadmap, d, "tasks.md")
        if not os.path.isfile(t):
            continue
        try:
            cab = open(t, encoding="utf-8-sig", errors="replace").read(3000)
        except OSError:
            continue
        if not re.search(r"^estado:\s*completado\b", cab, re.M):
            continue
        m = re.search(r"^actualizado:\s*(\d{4}-\d{2}-\d{2})", cab, re.M) or FECHA_RE.match(d)
        try:
            fecha = datetime.date.fromisoformat(m.group(1)) if m else None
        except ValueError:
            fecha = None
        out.append((re.sub(r"^\d{4}-\d{2}-\d{2}-", "", d), fecha))
    return out


def _calibracion_leer(cal):
    """Última fecha y conjunto de slugs con fila en CALIBRATION.md. `None, None` si no se puede leer."""
    ultima, con_fila = None, set()
    if not os.path.isfile(cal):
        return ultima, con_fila
    try:
        for ln in open(cal, encoding="utf-8-sig", errors="replace"):
            m = re.match(r"^\|\s*(\d{4}-\d{2}-\d{2})\s*\|\s*([^|]+?)\s*\|", ln)
            if m:
                try:
                    f = datetime.date.fromisoformat(m.group(1))
                except ValueError:
                    continue
                ultima = max(ultima, f) if ultima else f
                con_fila.add(m.group(2).strip().strip("`"))
    except OSError:
        return "error", con_fila
    return ultima, con_fila


def _calibracion(project, hoy=None):
    roadmap = os.path.join(project, "docs", "roadmap")
    if not os.path.isdir(roadmap):
        return []
    hoy = hoy or datetime.date.today()
    cal = os.path.join(roadmap, "CALIBRATION.md")
    ultima, con_fila = _calibracion_leer(cal)
    if ultima == "error":
        return [linea(AVISO, "calibración (CALIBRATION.md)", "no se puede leer", "revisa permisos del fichero")]
    cerrados = _ledgers_cerrados(roadmap)
    pendientes = [s for s, f in cerrados if s not in con_fila and (ultima is None or (f is not None and f > ultima))]
    que = "calibración (CALIBRATION.md)"
    arreglo = ("`/retro docs/roadmap/<fecha>-<slug>` de cada una: escribe su fila en CALIBRATION.md y recalibra el "
               "ratio tokens→hora que usan `evaluator` y `usage-meter.py` (la memoria episódica solo se vuelve "
               "lección pasando por ahí); el cierre de `/dev-cycle` (Fase 6, paso 8: `retro-gate.py`) no se declara "
               "completo sin ella")
    if ultima is None:
        if pendientes:
            return [linea(AVISO, que, f"sin fila (o sin fichero) y {len(pendientes)} iniciativa(s) cerrada(s) sin retro: "
                                      f"{', '.join(pendientes[:6])}{' …' if len(pendientes) > 6 else ''}", arreglo)]
        return [linea(INFO, que, "sin filas todavía", "`/retro` la crea al cerrar la primera iniciativa")]
    dias = (hoy - ultima).days
    if dias > CALIBRACION_DIAS_MAX and pendientes:
        return [linea(AVISO, que, f"última fila {ultima.isoformat()}: {dias} días sin fila y {len(pendientes)} "
                                  f"iniciativa(s) cerrada(s) después sin retro: {', '.join(pendientes[:6])}"
                                  f"{' …' if len(pendientes) > 6 else ''}", arreglo)]
    if pendientes:
        return [linea(INFO, que, f"última fila {ultima.isoformat()} ({dias} días) · {len(pendientes)} cerrada(s) después "
                                 f"sin retro todavía: {', '.join(pendientes[:6])}", arreglo)]
    return [linea(OK, que, f"última fila {ultima.isoformat()} ({dias} días) · ninguna iniciativa cerrada sin retro")]


def bloque_memoria(plugin_root, project, hoy=None, runtime="claude"):
    base = os.path.join(project, "docs", "knowledge")
    if not os.path.isdir(base):
        ls = [linea(INFO, "memoria técnica", "sin `docs/knowledge/` — un proyecto recién instalado nace sin memoria, y es correcto",
                    "la crea el primer registro: un ADR/gotcha/lección de una puerta de decisión, o `/retro` al cerrar una iniciativa")]
        ls += _journal(project, 0, runtime) + _calibracion(project, hoy)
        return {"clave": "memoria", "titulo": "Memoria técnica (`docs/knowledge/`)", "lineas": ls}
    kf = _cargar_knowledge_find(plugin_root)
    curadas = _curadas(project, kf)
    n = len(curadas)
    if not n:
        ls = [linea(INFO, "memoria curada", "`docs/knowledge/` sin entradas todavía (adr/, gotchas/, lessons/)",
                    "se pobla con las puertas de decisión y con `/retro`; nada que arreglar")]
    else:
        por_tipo = {t: sum(1 for x, _ in curadas if x == t) for t in ("adr", "gotcha", "leccion")}
        estados = {}
        for _t, e in curadas:
            estados[e or "?"] = estados.get(e or "?", 0) + 1
        det_estados = " · ".join(f"{v} {k}" for k, v in sorted(estados.items(), key=lambda kv: (-kv[1], kv[0])))
        ls = [linea(OK, "memoria curada", f"{n} entrada(s): {por_tipo['adr']} ADR · {por_tipo['gotcha']} gotcha(s) · "
                                          f"{por_tipo['leccion']} lección(es) · estados: {det_estados}")]
    ls += _indice_readme(project, n)
    ls += _journal(project, n, runtime) + _calibracion(project, hoy)
    return {"clave": "memoria", "titulo": "Memoria técnica (`docs/knowledge/`)", "lineas": ls}


# ------------------------------------------------------------------ f) versión

AVISO_SIN_RED = ("sin red por diseño: `/doctor` NO consulta el marketplace, así que no puede "
                 "decirte si hay una versión más nueva")


def _avisos_version_sin_manifiestos(errores, ls):
    if errores:
        ls.append(linea(ERROR, "plugin.json", " · ".join(errores),
                        "restaura el manifiesto: reinstálalo "
                        "(`npx @daycry/custom-agents install -p <runtime>`)"))
    else:
        ls.append(linea(AVISO, "versión del plugin",
                        "sin manifiesto del plugin: no hay `.claude-plugin/plugin.json` ni "
                        "`.codex-plugin/plugin.json` en la raíz detectada",
                        "actualiza la instalación (`npx @daycry/custom-agents install -p <runtime>`) "
                        "para que viaje el manifiesto"))


def _version_plugin_localizado(plugin_root):
    ls = []
    version = None
    manifiestos = [(".claude-plugin", "plugin.json"), (".codex-plugin", "plugin.json")]
    errores = []
    for carpeta, nombre in manifiestos:
        rel = f"{carpeta}/{nombre}"
        datos, err = _leer_json(os.path.join(plugin_root, carpeta, nombre))
        if err:
            # No se reporta aún: si OTRO manifiesto trae la versión, esa manda (son la misma) y un
            # `.claude-plugin` roto no tapa un `.codex-plugin` sano.
            errores.append(f"`{rel}`: {err}")
            continue
        if datos is None:
            continue                                  # este manifiesto no está: siguiente candidato
        if not isinstance(datos, dict) or not datos.get("version"):
            ls.append(linea(AVISO, "versión del plugin",
                            f"`{rel}` existe pero sin campo `version`",
                            f"añade `\"version\": \"X.Y.Z\"` a {rel} (o restaura el manifiesto)"))
            return ls, None
        version = datos["version"]
        origen = "" if carpeta == ".claude-plugin" else f" (leído de `{rel}`)"
        ls.append(linea(INFO, "versión del plugin", f"{version}{origen} — {AVISO_SIN_RED}"))
        return ls, version

    _avisos_version_sin_manifiestos(errores, ls)
    return ls, version


def _bloque_version_plugin(plugin_root):
    """Líneas + versión detectada del manifiesto del plugin (o None si no se pudo leer).

    Dos manifiestos posibles: `.claude-plugin/plugin.json` (el de la fuente; viaja a Claude Code y
    a la instalación de OpenCode) y `.codex-plugin/plugin.json` (Codex). Se prueban en ese orden y
    la versión es la misma en los dos (la garantiza `tests/test_export_interop.py`).

    El DETALLE de un fichero AUSENTE no es «falta el campo `version`»: `_leer_json` devuelve
    `(None, None)` cuando el path no existe (solo da error si el fichero existe y está roto), y el
    `else` de antes interpretaba ese `None` como «manifiesto sin versión» — decía «añade el campo»
    para un fichero que no estaba, y el remedio no arreglaba nada. Hoy se distinguen los tres
    casos: ausente (instalación que no copia el manifiesto), presente sin campo, y presente roto.
    """
    ls = []
    version = None
    if not plugin_root:
        ls.append(linea(INFO, "versión del plugin", "no legible: el plugin no está localizado",
                        "ver la línea ❌ del bloque Plugin; "
                        + AVISO_SIN_RED))
        return ls, None

    return _version_plugin_localizado(plugin_root)


def _bloque_version_vista(project, version):
    """Línea informativa comparando la versión vista la última vez con la actual."""
    seen_path = os.path.join(project, ".claude", ".plugin-version-seen")
    seen = ""
    if os.path.isfile(seen_path):
        try:
            seen = open(seen_path, encoding="utf-8-sig").read().strip()
        except OSError:
            seen = ""
    if not seen:
        return linea(INFO, "versión vista en este proyecto", "sin registro previo",
                     "opcional: `echo <version> > .claude/.plugin-version-seen` deja constancia de "
                     "con qué versión trabajaste (nadie lo escribe automáticamente hoy)")
    if version and seen != version:
        return linea(INFO, "versión vista en este proyecto",
                     f"la última vez que se vio este proyecto era {seen}; ahora hay {version}",
                     "solo es un registro local: revisa el CHANGELOG del plugin si te interesa qué "
                     "cambió entre esas dos versiones")
    return linea(INFO, "versión vista en este proyecto", f"{seen} — igual que la actual")


def bloque_version(plugin_root, project):
    ls, version = _bloque_version_plugin(plugin_root)
    ls.append(_bloque_version_vista(project, version))
    return {"clave": "version", "titulo": "Versión", "lineas": ls}


# ------------------------------------------------------------------ g) Journal (session-end-durable-capture T-06)

def _bloque_journal_lineas(plugin_root, project):
    """LEE `journal.py status --json` (no reimplementa la cola, CA-10): contadores por carpeta,
    degradaciones, huérfanas y dead-letter con su remedio nombrado; triage del «Hook cancelled»
    (envelope/entrada de la sesión → aviso del runtime, sin pérdida; ni envelope ni huérfana
    conocida → sugiere `recover` para descartar pérdida)."""
    script = os.path.join(plugin_root or HERE, "agent-kits", "shared", "journal.py")
    if not os.path.isfile(script):
        script = os.path.join(HERE, "journal.py")
    if not os.path.isfile(script):
        return [linea(INFO, "cola del journal", "`journal.py` no está para diagnosticarla",
                      "instalación parcial: reinstala el plugin")]
    st = _json_de(_correr([sys.executable, script, "status", "--json", "--root", project])[0])
    if st is None:
        return [linea(AVISO, "cola del journal", "`journal.py status --json` no devolvió JSON",
                      "ejecútalo a mano: `python3 agent-kits/shared/journal.py status --root .`")]
    out = [linea(INFO, "cola del journal",
                 f"outbox {st.get('outbox', 0)} · processing {st.get('processing', 0)} · "
                 f"done {st.get('done', 0)} · dead-letter {st.get('dead-letter', 0)}")]
    if st.get("dead-letter"):
        u = st.get("ultimo_dead_letter") or {}
        detalle = f"{st['dead-letter']} envelope(s) descartado(s) — pérdida posible"
        if u.get("causa"):
            detalle += f"; último, según el fichero: «{_dato(u['causa'])}»"
        out.append(linea(AVISO, "sesiones en dead-letter", detalle,
                         "recupera del log: `journal.py recover`, o reintenta el envelope: "
                         "`journal.py replay --reintentar-dead-letter`"))
    if st.get("en_backoff"):
        proxima = st.get("proxima_backoff")
        out.append(linea(AVISO, "items en backoff",
                         f"{st['en_backoff']} item(s) esperando su próximo intento" +
                         (f" (próximo: {proxima})" if proxima else ""),
                         "fuerza el reintento ya: `journal.py replay --reintentar-ahora`"))
    # Triage del «Hook cancelled» (CA-10, gap 77 de la revisión tramo 2): UN solo bloque, sin
    # repetir el mismo mensaje dos veces, y sin hablar «de esta sesión» — los contadores de
    # `status` son GLOBALES a la cola del proyecto, no de la sesión que está corriendo `/doctor`.
    if st.get("huerfanas"):
        out.append(linea(AVISO, "Hook cancelled (triage)",
                         f"{st['huerfanas']} sesión(es) huérfana(s), con log de prompts sin envelope "
                         "ni entrada, pasada la ventana configurada — PÉRDIDA POSIBLE",
                         "recupera lo que se pueda: `journal.py recover` "
                         "(materializa `recuperado_sin_cierre`)"))
    elif st.get("processing") or st.get("outbox"):
        out.append(linea(INFO, "Hook cancelled (triage)",
                         "hay envelope/entrada pendiente en la cola: aviso del runtime, SIN pérdida "
                         "(la materializa el próximo `SessionStart` o `journal.py replay`)"))
    else:
        out.append(linea(INFO, "Hook cancelled (triage)",
                         "sin envelope pendiente ni huérfanas conocidas: si vuelve a aparecer, ejecuta "
                         "`journal.py recover` para descartar pérdida"))
    for campo, etiqueta in (("durabilidad", "fsync"), ("permisos", "chmod"), ("reclamacion", "os.utime al reclamar")):
        if st.get(campo) not in (None, "ok"):
            out.append(linea(AVISO, f"{etiqueta} degradado", f"`{campo}`: {st.get(campo)}",
                             "revisa permisos/disco de `.claude/journal/`; la cola sigue funcionando degradada"))
    return out


def _presupuesto_session_end():
    """SessionEnd tiene 1,5 s globales por defecto y el `timeout` de un hook de plugin no los eleva
    (code.claude.com/docs/en/hooks, «SessionEnd», 2026-10-14). Se lee la variable que ve este proceso;
    no se escribe nada. En Windows, arrancar node + Python suele pasar de 1,5 s y la captura queda para
    `recover` (medido en tests/session-end-budget.test.mjs)."""
    raw = os.environ.get("CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS")
    if raw and re.fullmatch(r"[0-9]{1,7}", raw) and int(raw) > 1500:
        segundos = int(raw) / 1000
        return linea(INFO, "presupuesto de SessionEnd",
                     f"elevado a {segundos:g} s por `CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS` "
                     "(la captura del journal usa hasta 5 s, su `timeout` declarado)")
    detalle = "1,5 s por defecto"
    if raw:
        detalle += f" (`CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS={raw[:20]}` no es un número de ms mayor que 1500)"
    if os.name == "nt":
        detalle += "; en Windows arrancar node + Python suele superarlo y la sesión se recupera más tarde con `recover`"
    return linea(INFO, "presupuesto de SessionEnd", detalle,
                 "opcional, decisión tuya: `\"env\": {\"CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS\": \"5000\"}` en "
                 "`~/.claude/settings.json` (o lanzar `claude` con esa variable); retrasa el cierre de la sesión "
                 "hasta 5 s como máximo")


def bloque_journal(plugin_root, project, runtime="claude"):
    return {"clave": "journal", "titulo": "Journal",
            "lineas": _bloque_journal_lineas(plugin_root, project) + _captura_de_sesion(project, runtime)
            + [_presupuesto_session_end()]}


# ------------------------------------------------------------------ informe

# ------------------------------------------------------------------ i) inventario de automatizaciones (D-087)

AUTOMATIZACION_ESTADOS = ("configurado", "no_configurado", "no_cargado", "roto")
AUTOMATIZACION_MAX_JOBS = 20
AUTOMATIZACION_NOTA = ("Inventario de la configuración leída en disco, no de la ejecución: doctor no observa "
                       "despachos de hooks ni consulta CI remoto, así que `ejecucion` es siempre `no_verificada` "
                       "y ninguna fila afirma que la automatización esté viva.")


def _fecha_fuente(path):
    """mtime UTC del fichero de configuración (cuándo cambió la config, NO cuándo se ejecutó); None si no se lee."""
    try:
        return datetime.datetime.fromtimestamp(os.path.getmtime(path), datetime.timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ")
    except (OSError, ValueError, OverflowError):
        return None


def _automatizacion(tipo, ident, fuente, alcance, fecha, estado, firma=None):
    return {"tipo": tipo, "id": ident, "fuente": fuente, "alcance": alcance, "fecha_fuente": fecha,
            "estado": estado, "ejecucion": "no_verificada", "firma_fallo": firma}


def _automatizaciones_hooks(plugin_root, modo):
    """Una fila por command de `hooks/hooks.json`: roto (script ausente) > no_cargado (copia/inactivo) > configurado."""
    if not plugin_root:
        return []
    hpath = os.path.join(plugin_root, "hooks", "hooks.json")
    datos, err = _leer_json(hpath)
    if datos is None and not err:
        return []
    fecha, alcance = _fecha_fuente(hpath), f"plugin ({modo})"
    if err or not isinstance(datos.get("hooks"), dict):
        return [_automatizacion("hook", "hooks/hooks.json", "hooks/hooks.json", alcance, fecha, "roto",
                                "hooks/hooks.json: " + (err or "falta la raíz `hooks`"))]
    out = []
    for evento, grupos in datos["hooks"].items():
        if not isinstance(grupos, list):
            out.append(_automatizacion("hook", evento, "hooks/hooks.json", alcance, fecha, "roto",
                                       f"hooks/hooks.json [{evento}]: `{evento}` debe ser una lista de grupos"))
            continue
        for n, g in enumerate(grupos, 1):
            handlers = _handlers_de_grupo(g)
            if handlers is None:
                out.append(_automatizacion("hook", f"{evento}:grupo {n}", "hooks/hooks.json", alcance, fecha,
                                           "roto", _grupo_invalido(evento, n)))
                continue
            for h in handlers:
                if h.get("type") != "command":
                    continue
                args = h.get("args") if isinstance(h.get("args"), list) else []
                cmd = " ".join([str(h.get("command", ""))] + [str(a) for a in args])
                rels = HOOK_PATH_RE.findall(cmd)
                ausentes = [r for r in rels if not os.path.isfile(os.path.join(plugin_root, r))]
                if ausentes:
                    estado, firma = "roto", "script ausente: " + ", ".join(ausentes)
                elif modo in ("copia", "inactivo"):
                    estado, firma = "no_cargado", f"instalación {modo}: Claude Code no carga `hooks/hooks.json`"
                else:
                    estado, firma = "configurado", None
                out.append(_automatizacion("hook", f"{evento}:{rels[0] if rels else 'command'}", "hooks/hooks.json",
                                           alcance, fecha, estado, firma))
    return out


def _automatizaciones_statusline(project):
    """`statusLine` en los ajustes del proyecto, locales y de usuario; sin ninguna → una fila `no_configurado`."""
    out = []
    for fuente, alcance, path in ((".claude/settings.json", "proyecto", os.path.join(project, ".claude", "settings.json")),
                                  (".claude/settings.local.json", "local",
                                   os.path.join(project, ".claude", "settings.local.json")),
                                  ("<CLAUDE_CONFIG_DIR>/settings.json", "usuario",
                                   os.path.join(claude_config_dir(), "settings.json"))):
        datos, err = _leer_json(path)
        if err:
            out.append(_automatizacion("statusline", "statusLine", fuente, alcance, _fecha_fuente(path), "roto",
                                       f"{fuente}: {err}"))
            continue
        sl = datos.get("statusLine") if isinstance(datos, dict) else None
        cmd = sl.get("command", "") if isinstance(sl, dict) else ""
        if not cmd:
            continue
        roto = "roadmap-statusline.sh" in cmd and not os.path.isfile(cmd.strip('"\' '))
        out.append(_automatizacion("statusline", "statusLine", fuente, alcance, _fecha_fuente(path),
                                   "roto" if roto else "configurado",
                                   "el script de la statusline no existe en la ruta configurada" if roto else None))
    return out or [_automatizacion("statusline", "statusLine", None, None, None, "no_configurado")]


def _automatizaciones_jobs(project):
    """Workflows de GitHub Actions del proyecto (configurados; su ejecución vive en el CI remoto, que no se consulta)."""
    d = os.path.join(project, ".github", "workflows")
    try:
        nombres = sorted(n for n in os.listdir(d) if n.endswith((".yml", ".yaml")))
    except OSError:
        return [], False
    return ([_automatizacion("job", n, f".github/workflows/{n}", "repositorio (CI remoto)",
                             _fecha_fuente(os.path.join(d, n)), "configurado")
             for n in nombres[:AUTOMATIZACION_MAX_JOBS]], len(nombres) > AUTOMATIZACION_MAX_JOBS)


def inventario_automatizaciones(plugin_root, project, modo):
    jobs, truncado = _automatizaciones_jobs(project)
    return {"nota": AUTOMATIZACION_NOTA, "truncado": truncado,
            "elementos": _automatizaciones_hooks(plugin_root, modo) + _automatizaciones_statusline(project) + jobs}


def _acciones_prioritarias(bloques):
    """Recomienda hasta tres arreglos existentes: errores antes de avisos, orden estable."""
    acciones = []
    for estado in (ERROR, AVISO):
        for bloque in bloques:
            for ordinal, fila in enumerate(bloque["lineas"], 1):
                arreglo = fila["arreglo"]
                if fila["estado"] == estado and isinstance(arreglo, str) and arreglo.strip():
                    acciones.append({"bloque": bloque["clave"], "linea": ordinal,
                                     "estado": fila["estado"], "que": fila["que"],
                                     "detalle": fila["detalle"], "arreglo": arreglo})
    return {"total": len(acciones), "limite": 3, "acciones": acciones[:3]}


def _model_local_reader():
    spec = importlib.util.spec_from_file_location("doctor_model_local_read", os.path.join(HERE, "local-read.py"))
    reader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reader)
    return reader


def _modelo_local_leer(project, relative_path):
    """Read consumer data through the bounded, read-only owner; never import it."""
    path = os.path.join(project, relative_path)
    try:
        initial = os.lstat(path)
    except FileNotFoundError:
        return None
    if initial.st_nlink != 1:
        raise ValueError("shared native config")
    reader = _model_local_reader()
    row = reader.read_bytes(project, relative_path, max_bytes=256 * 1024)
    if row["status"] == "not_found":
        return None
    if row["status"] != "ok":
        raise ValueError("native config unavailable")
    current = os.lstat(path)
    if ((initial.st_dev, initial.st_ino, initial.st_size, initial.st_mtime_ns, initial.st_ctime_ns, initial.st_nlink)
            != (current.st_dev, current.st_ino, current.st_size, current.st_mtime_ns, current.st_ctime_ns, current.st_nlink)):
        raise ValueError("native config changed")
    return row["data"].decode("utf-8-sig")


def _ollama_running(endpoint):
    """Explicit GET to a numeric loopback only; no proxy, DNS, redirects or auth.

    Raw bounded reads share one deadline, including HTTP headers. This avoids a
    per-read timeout being extended indefinitely by a slow response.
    """
    import ipaddress
    import socket
    from urllib.parse import urlsplit
    if not isinstance(endpoint, str) or len(endpoint) > 256 or any(not 33 <= ord(c) <= 126 for c in endpoint):
        raise ValueError("invalid loopback endpoint")
    url = urlsplit(endpoint)
    if (url.scheme != "http" or url.username is not None or url.password is not None
            or url.query or url.fragment or url.path not in ("", "/", "/v1", "/v1/") or "%" in endpoint):
        raise ValueError("invalid loopback endpoint")
    host = "127.0.0.1" if url.hostname == "localhost" else url.hostname
    address = ipaddress.ip_address(host or "")
    if not address.is_loopback:
        raise ValueError("nonlocal endpoint")
    port = url.port if url.port is not None else 11434
    if not 0 < port < 65536:
        raise ValueError("invalid port")
    deadline = time.monotonic() + 2
    def remaining():
        value = deadline - time.monotonic()
        if value <= 0:
            raise TimeoutError("probe deadline")
        return value
    with socket.socket(socket.AF_INET6 if address.version == 6 else socket.AF_INET, socket.SOCK_STREAM) as connection:
        connection.settimeout(remaining())
        connection.connect((str(address), port))
        header_host = f"[{address}]" if address.version == 6 else str(address)
        request = (f"GET /api/ps HTTP/1.1\r\nHost: {header_host}:{port}\r\n"
                   "Accept: application/json\r\nConnection: close\r\n\r\n").encode("ascii")
        connection.settimeout(remaining())
        connection.sendall(request)
        raw = b""
        while b"\r\n\r\n" not in raw:
            connection.settimeout(remaining())
            chunk = connection.recv(4096)
            if not chunk:
                raise ValueError("incomplete headers")
            raw += chunk
            if len(raw) > 16384:
                raise ValueError("headers budget")
        header, body = raw.split(b"\r\n\r\n", 1)
        rows = header.decode("ascii").split("\r\n")
        if not re.fullmatch(r"HTTP/1\.[01] 200(?: .*)?", rows[0]):
            raise ValueError("probe status")
        headers = {}
        for row in rows[1:]:
            key, separator, value = row.partition(":")
            if not separator or key.lower() in headers:
                raise ValueError("ambiguous headers")
            headers[key.lower()] = value.strip()
        if "transfer-encoding" in headers or "content-encoding" in headers:
            raise ValueError("unsupported response encoding")
        size = headers.get("content-length")
        if size is not None and (not re.fullmatch(r"[0-9]{1,6}", size) or int(size) > 256 * 1024):
            raise ValueError("body budget")
        size = int(size) if size is not None else None
        while size is None or len(body) < size:
            connection.settimeout(remaining())
            chunk = connection.recv(min(4096, 256 * 1024 + 1 - len(body)))
            if not chunk:
                break
            body += chunk
            if len(body) > 256 * 1024:
                raise ValueError("body budget")
        if size is not None and len(body) != size:
            raise ValueError("incomplete body")
    try:
        data = json.loads(body.decode("utf-8"))
        _model_local_reader().check_json_depth(data)
    except RecursionError:
        raise ValueError("JSON nesting budget") from None
    if not isinstance(data, dict) or not isinstance(data.get("models"), list) or len(data["models"]) > 256:
        raise ValueError("invalid running models")
    return data["models"]


def _modelos_contexto_targets(project, runtime, data):
    def context_for(model, own=None):
        if runtime == "codex":
            # CLI 0.166 does not apply this role field; child startup can also
            # reset the parent's window. A server observation is separate.
            return data.get("model_context_window") if own is None and data.get("model_provider") == "ollama" else None
        if not isinstance(model, str) or not model.startswith("ollama/"):
            return None
        providers = data.get("providers", data.get("provider", {}))
        return providers.get("ollama", {}).get("models", {}).get(model.split("/", 1)[1], {}).get("limit", {}).get("context")
    parent = data.get("model")
    targets = [{"agente": None, "model": parent, "context": context_for(parent)}]
    with open(os.path.join(HERE, "native-roles.json"), encoding="utf-8") as handle:
        mapping = json.load(handle)["runtimes"][runtime]
    for ident in sorted(mapping.values()):
        try:
            if runtime == "codex":
                binding = data.get("agents", {}).get(ident, {}).get("config_file")
                path = ".codex/agents/" + ident + ".toml"
                if binding is not None:
                    if (not isinstance(binding, str) or os.path.isabs(binding) or ":" in binding
                            or ".." in re.split(r"[\\/]", binding)):
                        raise ValueError("unverifiable native binding")
                    path = ".codex/" + binding.replace("\\", "/")
                raw = _modelo_local_leer(project, path)
                if raw is None:
                    if binding is not None:
                        raise ValueError("missing bound agent")
                    continue
                import tomllib
                own = tomllib.loads(raw)
                if own.get("name") != ident:
                    raise ValueError("unverifiable native identity")
                model = own.get("model")
                if model is not None:
                    targets.append({"agente": ident, "model": model, "context": context_for(model, own)})
            else:
                models = []
                for key in ("agent", "agents"):
                    model = data.get(key, {}).get(ident, {}).get("model")
                    if model is not None:
                        models.append(model)
                for folder in ("agent", "agents"):
                    raw = _modelo_local_leer(project, f".opencode/{folder}/{ident}.md")
                    if raw is None:
                        continue
                    normalized = raw.replace("\r\n", "\n")
                    if not normalized.startswith("---\n") or "\n---\n" not in normalized:
                        raise ValueError("unverifiable native header")
                    header = normalized.split("\n---\n", 1)[0]
                    values = re.findall(r"^model:[ \t]*(.+)$", header, re.M)
                    if re.search(r"^model[ \t]*:", header, re.M):
                        if len(values) != 1:
                            raise ValueError("unverifiable native model")
                        models.append(json.loads(values[0]))
                if models:
                    if any(not isinstance(value, str) for value in models) or len(set(models)) != 1:
                        raise ValueError("ambiguous native models")
                    targets.append({"agente": ident, "model": models[0], "context": context_for(models[0])})
        except (OSError, ValueError, TypeError, AttributeError, ImportError):
            targets.append({"agente": ident, "model": None, "context": None})
    for target in targets:
        model = target["model"]
        target["wire_model"] = model if runtime == "codex" and isinstance(model, str) else None
        if runtime == "opencode" and isinstance(model, str) and model.startswith("ollama/"):
            native_id = model.split("/", 1)[1]
            providers = data.get("providers", data.get("provider", {}))
            entry = providers.get("ollama", {}).get("models", {}).get(native_id, {})
            target["wire_model"] = entry.get("modelID", native_id)
    return targets


def bloque_modelos_locales(project, runtime, probe_ollama=None):
    """Static declarations are not evidence of the server's effective context."""
    lines = []
    try:
        relative_path = ".codex/config.toml" if runtime == "codex" else "opencode.json"
        raw = _modelo_local_leer(project, relative_path)
        if raw is None:
            data = {}
        elif runtime == "codex":
            import tomllib
            data = tomllib.loads(raw)
        else:
            data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("native config is not an object")
        _model_local_reader().check_json_depth(data)
        # Consumer strings are never echoed without the canonical redactor.
        spec = importlib.util.spec_from_file_location("doctor_model_redact", os.path.join(HERE, "redact.py"))
        redactor = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(redactor)
        targets = _modelos_contexto_targets(project, runtime, data)
        probe = "no_solicitado"
        running = None
        if probe_ollama is not None:
            try:
                running = _ollama_running(probe_ollama)
                probe = "ok"
            except (OSError, ValueError, TypeError, UnicodeError):
                probe = "error"
        for target in targets:
            model, context = target["model"], target["context"]
            if type(context) is not int or not 0 < context <= 10_000_000:
                context = None
            safe_model = model if isinstance(model, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,255}", model) else "modelo no determinado"
            safe_model = redactor.redactar(safe_model)
            source = "declarado" if context else "desconocido"
            if running is not None:
                wanted = target.get("wire_model")
                if not isinstance(wanted, str):
                    wanted = None
                matches = [row for row in running if wanted is not None and isinstance(row, dict)
                           and wanted in (row.get("name"), row.get("model"))]
                observed = matches[0].get("context_length") if len(matches) == 1 else None
                if type(observed) is int and 0 < observed <= 10_000_000:
                    context, source = observed, "observado"
                else:
                    context, source = None, "desconocido"
            state = OK if context is not None and context >= 65536 and probe != "error" else AVISO
            detail = (f"{safe_model}: contexto {source} {context}; efectivo de la sesión no verificado"
                      if context else "Contexto local desconocido; configuración de usuario/sesión y servidor no verificados")
            if runtime == "codex" and target["agente"] is not None:
                detail += "; la ventana del subagente no se deduce del padre ni del TOML del rol"
            row = linea(state, "contexto de modelos locales", detail,
                    "Para la vía rápida, mínimo orientativo 65536 tokens; comprueba el contexto cargado con ollama ps. "
                    "Ajusta la configuración nativa y reinicia la sesión; el tamaño del modelo no prueba calidad.")
            if probe == "error":
                row["detalle"] += "; sondeo no disponible o rechazado"
                row["arreglo"] = "Comprueba Ollama y la URL HTTP loopback, sin credenciales ni redirects; respuestas simples JSON y plazo total de 2 segundos."
            row.update(contexto=context, fuente_contexto=source, minimo_orientativo=65536, sondeo=probe, agente=target["agente"])
            lines.append(row)
    except (OSError, ValueError, TypeError, AttributeError, ImportError, RecursionError):
        row = linea(AVISO, "contexto de modelos locales", "Configuración nativa no verificable; contexto desconocido",
                    "Valida el JSON/TOML del proyecto (TOML requiere Python3.11) y comprueba ollama ps; no hay contexto efectivo verificado.")
        row.update(contexto=None, fuente_contexto="desconocido", minimo_orientativo=65536)
        lines.append(row)
    return {"clave": "modelos_locales", "titulo": "Modelos locales: contexto orientativo", "lineas": lines}


def diagnostico(project, plugin_root_explicito=None, hoy=None, verbose=False, runtime="claude", probe_ollama=None):
    plugin_root = localizar_plugin(plugin_root_explicito)
    bloques = [bloque_herramientas(),
               bloque_plugin(plugin_root, project, plugin_root_explicito),
               bloque_configs(plugin_root, project, **({"runtime": runtime} if runtime != "claude" else {})),
               bloque_estado(plugin_root, project),
               bloque_capacidades(plugin_root, project, verbose=verbose, runtime=runtime),
               bloque_memoria(plugin_root, project, hoy, runtime=runtime),
               bloque_journal(plugin_root, project, runtime=runtime),
               bloque_version(plugin_root, project)]
    if runtime != "claude":
        bloques.append(bloque_modelos_locales(project, runtime, probe_ollama=probe_ollama))
    resumen = {e: 0 for e in ORDEN}
    for b in bloques:
        for l in b["lineas"]:
            resumen[l["estado"]] = resumen.get(l["estado"], 0) + 1
    return {"proyecto": os.path.abspath(project),
            "plugin_root": plugin_root,
            "bloques": bloques,
            "resumen": resumen,
            "acciones_prioritarias": _acciones_prioritarias(bloques),
            "automatizaciones": inventario_automatizaciones(plugin_root, project, bloques[1].get("modo", "desconocido")),
            "exit": 1 if resumen[ERROR] else 0}


def _celda(texto):
    return (texto or "—").replace("|", "\\|").replace("\n", " ").strip() or "—"


_REDACT = {}


def _modulo_redact():
    if "m" not in _REDACT:
        spec = importlib.util.spec_from_file_location("doctor_redact_anonimizar", os.path.join(HERE, "redact.py"))
        modulo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modulo)
        _REDACT["m"] = modulo
    return _REDACT["m"]


def abreviar_hogar(inf, hogares=None):
    """ÚNICA frontera de salida de `/doctor` (CWE-200): copia del informe COMPLETO con el hogar del usuario sustituido
    por `~` en TODAS las cadenas (filas, acciones prioritarias, proyecto, raíz del plugin, títulos...), antes de
    serializar `--json`, el Markdown o el texto. Usa `redact.anonimizar`: exige separador o fin tras el hogar (`anabel`
    no es `ana`), normaliza la barra final, ignora mayúsculas en Windows y cubre la forma corta 8.3."""
    if hogares is None:
        hogares = [os.path.expanduser("~"), os.environ.get("USERPROFILE"), os.environ.get("HOME")]
    hogares = sorted({h for h in hogares if h and len(h.strip(" /\\")) > 3})
    modulo = _modulo_redact()
    anonimizar = modulo.anonimizar
    hogares = modulo.hogares_con_alias(hogares) if hogares else hogares

    def recorrer(valor):
        if isinstance(valor, str):
            return anonimizar(valor, None, hogares, "") if hogares else valor
        if isinstance(valor, dict):
            return {recorrer(k): recorrer(v) for k, v in valor.items()}
        if isinstance(valor, (list, tuple)):
            return [recorrer(v) for v in valor]
        return valor

    return recorrer(inf)


def render_md(inf):
    plug = f"`{inf['plugin_root']}`" if inf["plugin_root"] else "no localizado"
    out = ["# `/doctor` — diagnóstico de la instalación", "",
           f"**Proyecto**: `{inf['proyecto']}` · **Plugin**: {plug}", ""]
    prioridades = inf["acciones_prioritarias"]
    out += ["## Acciones prioritarias", "",
            f"**{len(prioridades['acciones'])} de {prioridades['total']} hallazgo(s) con arreglo** "
            f"(máximo {prioridades['limite']}; errores antes de avisos).", ""]
    for ordinal, accion in enumerate(prioridades["acciones"], 1):
        out.append(f"{ordinal}. [{_celda(accion['bloque'])} · fila {accion['linea']}] "
                   f"{ICONO[accion['estado']]} {_celda(accion['que'])}: {_celda(accion['detalle'])}. "
                   f"Arreglo sugerido: {_celda(accion['arreglo'])}")
    if not prioridades["acciones"]:
        out.append("No hay recomendaciones con arreglo en las comprobaciones realizadas.")
    out += ["", "Los arreglos son recomendaciones; este diagnóstico no los ejecuta.", ""]
    for b in inf["bloques"]:
        out += [f"## {b['titulo']}", "", "| | Comprobación | Detalle | Arreglo sugerido |", "|---|---|---|---|"]
        for l in b["lineas"]:
            out.append(f"| {ICONO[l['estado']]} | {_celda(l['que'])} | {_celda(l['detalle'])} "
                       f"| {_celda(l['arreglo'])} |")
        out.append("")
    autos = inf.get("automatizaciones")
    if autos:
        out += ["## Automatizaciones (configuración leída, no ejecución)", "", autos["nota"], "",
                "| Tipo | Automatización | Estado | Fuente · alcance · fecha | Firma de fallo |", "|---|---|---|---|---|"]
        for a in autos["elementos"]:
            origen = " · ".join(x for x in (a["fuente"], a["alcance"], a["fecha_fuente"]) if x) or "—"
            out.append(f"| {a['tipo']} | {_celda(a['id'])} | {a['estado']} | {_celda(origen)} "
                       f"| {_celda(a['firma_fallo'])} |")
        if autos.get("truncado"):
            out.append(f"\nSolo se listan los primeros {AUTOMATIZACION_MAX_JOBS} workflows.")
        out.append("")
    r = inf["resumen"]
    out += ["## Resumen", "",
            f"**{r[OK]} ✅ · {r[AVISO]} ⚠️ · {r[ERROR]} ❌ · {r[INFO]} ℹ️**", ""]
    if r[ERROR]:
        out.append(f"Las comprobaciones realizadas detectan {r[ERROR]} error(es): aplica el arreglo de "
                   f"cada línea ❌ y vuelve a pasar `/doctor` (exit 1).")
    elif r[AVISO]:
        out.append(f"Sin errores en las comprobaciones realizadas: {r[AVISO]} aviso(s) que **degradan sin bloquear** "
                   f"(exit 0).")
    else:
        out.append("Sin errores ni avisos en las comprobaciones realizadas (exit 0).")
    out.append("")
    out.append("Las líneas ℹ️ son informativas (opcional no instalado, opt-in apagado, estado del "
               "trabajo): no hay nada que arreglar en ellas.")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="diagnóstico determinista de la instalación del plugin")
    ap.add_argument("--root", default=".", help="proyecto a diagnosticar (default: cwd)")
    ap.add_argument("--plugin-root", default=None, help="raíz del plugin (default: autodetección)")
    output = ap.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true")
    output.add_argument("--panel-json", action="store_true", help="proyección portable sin detalles privados para el panel")
    ap.add_argument("--verbose", "--all", dest="verbose", action="store_true",
                    help="incluye las capacidades opcionales desactivadas sin su fichero de config")
    ap.add_argument("--hoy", default=None, help="fecha de referencia AAAA-MM-DD para la antigüedad de CALIBRATION.md (tests)")
    ap.add_argument("--runtime", choices=("claude", "codex", "opencode"), default="claude",
                    help="diagnóstico de contexto local para el runtime explícito; default Claude")
    ap.add_argument("--probe-ollama", metavar="URL", help="opt-in: GET /api/ps de un endpoint HTTP loopback, sin redirects")
    args = ap.parse_args(argv)

    hoy = None
    if args.hoy:
        try:
            hoy = datetime.date.fromisoformat(args.hoy)
        except ValueError:
            print(f"❌ uso: --hoy `{args.hoy}` no es una fecha AAAA-MM-DD", file=sys.stderr)
            return 2
    if not os.path.isdir(args.root):
        print(f"❌ uso: --root `{args.root}` no es un directorio", file=sys.stderr)
        return 2
    if args.plugin_root is not None and not os.path.isdir(args.plugin_root):
        print(f"❌ uso: --plugin-root `{args.plugin_root}` no es un directorio", file=sys.stderr)
        return 2

    native = {"runtime": args.runtime} if args.runtime != "claude" else {}
    if args.probe_ollama is not None:
        if args.runtime == "claude":
            ap.error("--probe-ollama requires --runtime codex or opencode")
        native["probe_ollama"] = args.probe_ollama
    inf = diagnostico(args.root, args.plugin_root, hoy, verbose=args.verbose, **native)
    crudo = inf                     # la proyección del panel sale de aquí: su `scope_key` es un hash de la raíz REAL
    inf = abreviar_hogar(inf)      # la única frontera de salida: ningún campo del informe se salta la anonimización
    if args.panel_json:
        try:
            path = os.path.join(HERE, 'diagnostic-report.py')
            spec = importlib.util.spec_from_file_location('doctor_diagnostic_report', path)
            projection = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(projection)
            redact_spec = importlib.util.spec_from_file_location('doctor_panel_redact', os.path.join(HERE, 'redact.py'))
            redactor = importlib.util.module_from_spec(redact_spec)
            redact_spec.loader.exec_module(redactor)
            print(json.dumps(redactor.redactar_valores(projection.project(crudo)), ensure_ascii=False, indent=2))
        except (OSError, ValueError, TypeError, KeyError, ImportError, AttributeError, SyntaxError):
            print('doctor: portable panel report unavailable', file=sys.stderr)
            return 2
        return inf["exit"]
    print(json.dumps(inf, ensure_ascii=False, indent=2) if args.json else render_md(inf))
    return inf["exit"]


if __name__ == "__main__":
    # #159 (regla GENERICA): `/doctor` solo lee; ninguna carga por ruta que haga durante el diagnostico
    # (capacidades, journal y lo que estos carguen despues, perezosamente) deja un `__pycache__` en el plugin,
    # tampoco los scripts que lanza como subproceso (heredan `PYTHONDONTWRITEBYTECODE`).
    sys.dont_write_bytecode = True
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    sys.exit(main())
