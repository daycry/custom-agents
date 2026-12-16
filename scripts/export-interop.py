#!/usr/bin/env python3
"""
export-interop.py — genera los ficheros de INTEROPERABILIDAD que hacen este plugin importable
en **Codex** (OpenAI) y **OpenCode** (SST), derivándolos de las piezas nativas del repo.

Principio: `agents/*.md`, `commands/*.md`, `skills/*/SKILL.md` y `hooks/` siguen siendo la ÚNICA
fuente de verdad. Este script no reescribe una pieza: la TRADUCE al formato que cada runtime
sabe leer, y `--check` falla si la traducción se ha quedado atrás (mismo patrón que las copias
`.MANUAL-COPY` que vigila `tests/test_ci_manual_copy.py`). Los ficheros generados llevan cabecera
«GENERADO» y no se editan a mano.

Qué se genera (y por qué ese formato, verificado en la doc oficial de cada herramienta):

  Codex — plugin nativo (developers.openai.com/codex, learn.chatgpt.com/docs, 2026-09-08)
    .codex-plugin/plugin.json          manifiesto del plugin (`skills`, `hooks`, `interface`).
                                       `codex plugin marketplace add <repo>` lo instala.
    .agents/plugins/marketplace.json   marketplace local/remoto que lista este plugin.
    interop/codex/hooks.json           hooks con los eventos y matchers que Codex SÍ dispara.
    interop/codex/agents/<n>.toml      agentes custom (`name`/`description`/`developer_instructions`).
    interop/codex/command-skills/      transporte nativo generado de `commands/*.md`.
  Las `skills/` canónicas NO se duplican: son la primera raíz del manifiesto. La segunda
  raíz contiene sólo mapas/referencias de comandos generados, con invocación explícita.

  OpenCode V2 (opencode.ai/v2/docs/build/plugins, 2026-10-08)
    interop/opencode/opencode.json     `plugins` con un paquete local; preserva permisos del consumidor.
    interop/opencode/agents/<n>.md     agentes (`mode`, `permissions`); modelo y parámetros heredados.
    interop/opencode/commands/<n>.md   comandos (`$ARGUMENTS` funciona igual).
    interop/opencode/plugins/custom-agents/   paquete V2 de `hooks/opencode-plugin.js`.
    interop/opencode/custom-agents-index.md   snapshot consultable del índice de piezas.
                                       El hook nativo `session.context` inyecta el contexto actual.
  Las `skills/` NO se traducen: su `SKILL.md` ya vale para los dos runtimes (`name` + `description`
  es exactamente lo que ambos exigen). Quien las pone en su sitio es el instalador
  (`install/install.mjs`: `.opencode/skills/` u `.codex/plugins/…/skills/`), no este script.

Traducción del prompt: a cada cuerpo se le antepone un PREÁMBULO corto que traduce las tres cosas
que cambian de runtime — cómo se invoca una skill, cómo se delega en otro agente y qué guardrail
NO está impuesto aquí. El cuerpo original no se toca (una sola fuente de verdad).

Determinista: misma entrada → mismo árbol (orden fijo, `\n`, sin fechas ni mtimes en el contenido).

Uso:
  python3 scripts/export-interop.py [--root DIR] [--quiet]      # escribe los ficheros
  python3 scripts/export-interop.py --check [--root DIR]        # ¿están al día? (CI / release)
  python3 scripts/export-interop.py --list                      # qué ficheros genera
Exit 0 si todo va bien; 1 si `--check` encuentra un fichero ausente o desincronizado.
Solo stdlib.
"""
import argparse
import hashlib
import importlib.util
import json
import os
import re
import stat
import sys
import unicodedata
from functools import lru_cache

# Consola Windows (cp1252) o tuberías: reconfigurar ANTES de leer o imprimir nada (GOT-005).
for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001 — sin reconfigure, ya leído o None (capsys, pythonw)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT_DEFAULT = os.path.dirname(HERE)

MARCA = "GENERADO por scripts/export-interop.py"
DOC = "docs/INTEROP.md"

# --- Tablas de equivalencia -------------------------------------------------------------------
# `effort` del plugin → `model_reasoning_effort` de Codex: mismos nombres (Codex añade `ultra`,
# que no usamos). El `model` NO se traduce: los identificadores de OpenAI no tienen equivalente
# para haiku/sonnet/opus, así que el agente HEREDA el modelo de la sesión padre (comportamiento
# documentado) y el tiering se declara solo como esfuerzo de razonamiento.
EFFORT_CODEX = {"low": "low", "medium": "medium", "high": "high", "xhigh": "xhigh", "max": "max"}
HERR_ESCRITURA = {"Write", "Edit", "MultiEdit", "NotebookEdit"}

# --- Preámbulos de adaptación ------------------------------------------------------------------
# Lo ÚNICO que se añade al cuerpo de una pieza. Tres traducciones y una honestidad.
PRE_AGENTE_CODEX = """> **Adaptación a Codex** (fichero generado; la fuente es `agents/{nombre}.md`).
> - **Skills:** donde el cuerpo diga «invoca la skill `X` con la herramienta Skill», en Codex se
>   menciona `$custom-agents:X` (o se deja que Codex la active por su `description`). Las skills del plugin se
>   cargan desde el propio plugin.
{delegar}> - **Guardrail:** {guardrail}
> - **Rutas:** los kits se resuelven con el `find` de la regla 5 de CONVENTIONS, que ya busca en
>   `$PWD/.codex` y `$HOME/.codex` (donde el instalador deja el plugin en Codex).
"""

PRE_AGENTE_OPENCODE = """> **Adaptación a OpenCode** (fichero generado; la fuente es `agents/{nombre}.md`).
> - **Skills:** donde el cuerpo diga «invoca la skill `X` con la herramienta Skill», en OpenCode se
>   usa la herramienta `skill` (`skill({{ id: "X" }})`). OpenCode las descubre en
>   `.opencode/skills/<nombre>/SKILL.md` (y también en `.claude/skills/`, por compatibilidad).
{delegar}> - **Guardrail:** {guardrail}
> - **Rutas:** los kits se resuelven con el `find` de la regla 5 de CONVENTIONS, que ya busca en
>   `$PWD/.opencode` y `$HOME/.config/opencode` (el global de OpenCode no es `~/.opencode`).
"""

# Solo los agentes con `Agent` en `tools` pueden delegar (auditoría H-47): al resto no se les dice,
# porque en OpenCode su permiso `subagent` es `deny` y la instrucción se contradice con él.
DELEGAR_CODEX = """> - **Delegar en otro agente:** usa `spawn_agent` con `agent_type` igual al ID nativo del rol
>   (por ejemplo `custom-agents-reviewer`) si la sesión ofrece esta herramienta.
>   {delegaciones}
"""
DELEGAR_OPENCODE = """> - **Delegar en otro agente:** herramienta `subagent` con `agent: "custom-agents-reviewer"`.
>   {delegaciones}
"""

PRE_COMANDO = """> **Adaptación a {runtime}** (fichero generado; la fuente es `commands/{nombre}.md`).
> Este comando ORQUESTA agentes. En {runtime} no hay herramienta Agent: {delegar}
> {delegaciones}
> Las skills se invocan {skills}. Todo lo demás (puertas, artefactos, ledger) no cambia.
"""
# plugin-audit-2 T-21: un comando que no despacha ningún rol no carga la cabecera de orquestación
# ni el mapa de roles (≈600 caracteres por invocación en Codex y OpenCode).
PRE_COMANDO_SIN_AGENTES = """> **Adaptación a {runtime}** (fichero generado; la fuente es `commands/{nombre}.md`).
> Las skills se invocan {skills}. Todo lo demás (puertas, artefactos, ledger) no cambia.
"""
# Un verbo y su destino deben aparecer en la misma cláusula.
_RAIZ_DESPACHO = r"(?:despach|lanz|invoc|deleg|entreg|llam)"
_FORMA_DESPACHO = r"(?:a|ad(?:[oa]s?)?|an|ar|e|en|o|ando)"
_VERBO_DESPACHO = rf"{_RAIZ_DESPACHO}{_FORMA_DESPACHO}|handoff"
_HASTA_DESTINO = r"[^.,;:\n`]{0,60}?"
_CORTE_CLAUSULA = re.compile(r"[.,;!?\n]+|\b(?:pero|sino(?:\s+que)?)\b", re.I)
# «Nunca bloquea:» niega el bloqueo, no el despacho introducido tras los dos puntos.
_NEGACION_DESPACHO = re.compile(
    r"\b(?:no\b(?!\s+s[oó]lo\b)|sin\b(?!\s+embargo\b)|ni\b|nunca\b(?!\s+bloquea\s*:)|jamás\b)", re.I)


@lru_cache(maxsize=1)
def _sin_vallas():
    ruta = os.path.join(ROOT_DEFAULT, "agent-kits", "shared", "ledger-lint.py")
    spec = importlib.util.spec_from_file_location("ledger_lint_export", ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.sin_vallas


def despacha_agentes(cuerpo, mapping=None):
    roles = (mapping or native_roles(ROOT_DEFAULT))["runtimes"]["codex"]
    rol = r"\*{0,2}`(?:%s)`" % "|".join(re.escape(r) for r in sorted(roles))
    destino = r"\b(?:al?|en)\s+(?:(?:el|los|cada)\s+)?(?:agentes?\s+)?"
    objetivo = (rf"(?!\s+a\s+la\s+fase\b)"
                rf"(?:\s+(?:(?:el|los)\s+agentes?\s+)?{rol}|{_HASTA_DESTINO}{destino}{rol})")
    patrones = (
        rf"\b(?:usa|ejecuta)\s+(?:el|los|un|unos)\s+(?:sub)?agentes?\s+{rol}",
        rf"\b(?:{_VERBO_DESPACHO})\b(?!\s+(?:un|el)\s+aviso\b){objetivo}",
        rf"\bpas{_FORMA_DESPACHO}\b{objetivo}(?!\*{{0,2}}\s+verde\b)",
        rf"\b(?:{_RAIZ_DESPACHO}{_FORMA_DESPACHO}|ejecuta|crea|usa)\b"
        rf"{_HASTA_DESTINO}\bsubagentes?\b",
        rf"\b(?:verifica|revisa)\b{_HASTA_DESTINO}\bcon\s+un\s+subagente\b",
        rf"\b{_RAIZ_DESPACHO}[áa]ndo(?:lo|la|los|las|le|les)\b",
        r"\bsubagent_type\s*:",
    )
    deteccion = re.compile("|".join(patrones), re.I)
    for clausula in _CORTE_CLAUSULA.split(_sin_vallas()(cuerpo)):
        despacho = deteccion.search(clausula)
        if despacho and not _NEGACION_DESPACHO.search(clausula, 0, despacho.end()):
            return True
    return False


def pre_comando(runtime, nombre, cuerpo, mapping=None):
    if not despacha_agentes(cuerpo, mapping):
        return PRE_COMANDO_SIN_AGENTES.format(runtime=runtime, nombre=nombre, skills=SKILLS_EN[runtime])
    return PRE_COMANDO.format(runtime=runtime, nombre=nombre, delegar=DELEGAR[runtime],
                              skills=SKILLS_EN[runtime],
                              delegaciones=delegaciones(runtime.lower(), mapping))

# El control declarado depende de carga/confianza y herramientas soportadas.
GUARDRAIL_CON_HOOK = {
    "implementer": ("la distribución registra control previo para el ID exacto "
                    "`{native_id}`: limita cambios en `docs/roadmap/` a `tasks.md`, "
                    "la rama de trabajo y operaciones Git destructivas reconocidas. Requiere "
                    "plugin cargado, hooks confiados y Python disponible. Solo cubre herramientas "
                    "y payloads soportados; entradas desconocidas o errores degradan con diagnóstico. "
                    "Conserva el opt-out de proyecto y no impone un sandbox universal. "
                    "La política canónica es `guardrail-check.py pre-tool --agent implementer`."),
    "architect": ("la distribución registra control previo para el ID exacto "
                  "`{native_id}`: restringe edición a `design.md` "
                  "y enlaces `design:` en spec/plan; la memoria se propone mediante knowledge-curation. Requiere plugin cargado, hooks confiados y Python. "
                  "Solo cubre herramientas y payloads soportados; entradas desconocidas o errores "
                  "degradan con diagnóstico. Conserva el opt-out y no impone un sandbox universal. "
                  "La política canónica es `guardrail-check.py pre-tool --agent architect`."),
}
GUARDRAIL_SOLO_LECTURA = {
    "Codex": ("tu responsabilidad es revisar sin modificar archivos. El subagente usa los permisos "
              "heredados del padre: su TOML no impone un sandbox de solo lectura independiente. "
              "Una sesión padre con permisos de escritura también permite escribir al subagente. "
              "Si hace falta cambiar algo, devuelve el gap al implementador."),
    "OpenCode": ("tu responsabilidad es revisar sin modificar archivos; el agente declara "
                 "una regla en `permissions` con `action: edit` y `effect: deny`. Esto restringe las herramientas de edición sujetas a "
                 "ese permiso, no toda posible escritura desde una shell. Si hace falta cambiar "
                 "algo, devuelve el gap al implementador."),
}
GUARDRAIL_NINGUNO = "este agente no tiene hook de guardia propio; se aplican los guardrails del proyecto."

DELEGAR = {
    "Codex": "usa `spawn_agent` con `agent_type` igual al ID nativo del rol, si está disponible; "
             "las definiciones se copian a `.codex/agents/`.",
    "OpenCode": "usa `subagent` con el campo `agent` igual al ID nativo, definido en `.opencode/agents/`.",
}
SKILLS_EN = {
    "Codex": "mencionándolas con `$custom-agents:nombre` para las skills de este plugin; "
             "conserva el nombre nativo de las skills del consumidor",
    "OpenCode": 'con la herramienta `skill` (`skill({ id: "nombre" })`)',
}


# --- Lectura de las piezas nativas -------------------------------------------------------------

def leer(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def partir_frontmatter(texto):
    """(bloque_frontmatter, cuerpo). Sin frontmatter → ("", texto)."""
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?", texto, re.S)
    return (m.group(1), texto[m.end():]) if m else ("", texto)


def campo(bloque, clave):
    """Escalar de PRIMER NIVEL del frontmatter (`clave: valor` en columna 0).

    Soporta los escalares de bloque de YAML (`>`, `>-`, `|`, `|-`), que es como escriben su
    `description` 12 de las 17 skills: las líneas indentadas siguientes se PLIEGAN en una sola
    (los saltos pasan a espacios), que es lo que consumen los dos runtimes de destino. Los
    bloques anidados (`dependencies:`, `hooks:`) no se traducen y por tanto no se leen.
    """
    m = re.search(r"^%s:[ \t]*(.*)$" % re.escape(clave), bloque, re.M)
    if not m:
        return ""
    v = m.group(1).strip()
    if v in (">", ">-", ">+", "|", "|-", "|+"):
        cont = []
        for linea in bloque[m.end():].splitlines():
            if linea.strip() and not linea[:1].isspace():
                break            # otra clave de primer nivel → fin del bloque
            cont.append(linea.strip())
        return re.sub(r"\s+", " ", " ".join(cont)).strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        v = v[1:-1]
    return v


def piezas(root, carpeta):
    """[(nombre, bloque_frontmatter, cuerpo)] de `carpeta/*.md`, en orden alfabético."""
    base = os.path.join(root, carpeta)
    out = []
    for fn in sorted(os.listdir(base)):
        if fn.endswith(".md"):
            bloque, cuerpo = partir_frontmatter(leer(os.path.join(base, fn)))
            out.append((fn[:-3], bloque, cuerpo))
    return out


def tools_de(bloque):
    return [t.strip() for t in campo(bloque, "tools").split(",") if t.strip()]


def native_roles(root):
    """Mapa generado de los roles propios; nunca enumera agentes del consumidor."""
    roles = [n for n, _, _ in piezas(root, "agents")]
    return {"schema_version": 1, "runtimes": {
        runtime: {n: ("custom-agents:" if runtime == "claude" else "custom-agents-") + n
                  for n in roles} for runtime in ("claude", "codex", "opencode")}}


def delegaciones(runtime, mapping=None):
    roles = (mapping or native_roles(ROOT_DEFAULT))["runtimes"][runtime]
    return ("En el cuerpo, los roles propios se resuelven con este mapa: "
            + "; ".join(f"{role} → `{native}`" for role, native in roles.items())
            + ". Conserva nombres y rutas de agentes del consumidor.")


def guardrail_de(nombre, tools, runtime, mapping=None):
    if nombre in GUARDRAIL_CON_HOOK:
        mapping = mapping or native_roles(ROOT_DEFAULT)
        return GUARDRAIL_CON_HOOK[nombre].format(native_id=mapping["runtimes"][runtime.lower()][nombre])
    if nombre == 'knowledge-curator':
        shared = ('decide la curación y persiste exclusivamente mediante el servicio compartido '
                  '`knowledge-curation.py apply` o `recover` desde Bash, tras validar propuesta, '
                  'evidencia y conflictos. No edita candidatos ni approved directamente. ')
        if runtime == 'Codex':
            return shared + ('Hereda los permisos del padre; su TOML no impone un sandbox independiente. '
                             'El servicio valida la persistencia, no autentica el rol nativo.')
        return shared + ('Declara una regla `edit` con efecto `deny` en `permissions` y conserva el permiso de shell. '
                         'Ese permiso de edición no confina toda escritura desde shell; '
                         'el servicio no autentica el rol nativo.')
    return GUARDRAIL_NINGUNO if (set(tools) & HERR_ESCRITURA) else GUARDRAIL_SOLO_LECTURA[runtime]


# --- Serialización ------------------------------------------------------------------------------

def json_txt(obj):
    """JSON estable: claves en el orden en que se construyen, 2 espacios, UTF-8 legible."""
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def toml_str(s):
    """Cadena TOML básica de una línea."""
    return '"%s"' % s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ")


def toml_multi(s):
    """Cadena TOML multilínea. Literal (`'''`) salvo que el texto la contenga."""
    if "'''" not in s:
        return "'''\n%s'''" % (s if s.endswith("\n") else s + "\n")
    esc = s.replace("\\", "\\\\").replace('"""', '\\"\\"\\"')
    return '"""\n%s"""' % (esc if esc.endswith("\n") else esc + "\n")


def cabecera(estilo, fuente):
    """Cabecera «GENERADO» en el comentario que admita el formato."""
    linea1 = "%s desde %s — no lo edites a mano." % (MARCA, fuente)
    linea2 = "Regenera con `python3 scripts/export-interop.py`; el porqué está en `%s`." % DOC
    if estilo == "toml":
        return "# %s\n# %s\n" % (linea1, linea2)
    if estilo == "html":
        return "<!-- %s\n     %s -->\n" % (linea1, linea2)
    return "// %s\n// %s\n" % (linea1, linea2)


def fm_yaml(pares):
    """Frontmatter YAML a partir de [(clave, valor)]; dict → bloque anidado de un nivel."""
    out = ["---"]
    for k, v in pares:
        if isinstance(v, dict):
            out.append("%s:" % k)
            out += ["  %s: %s" % (sk, sv) for sk, sv in v.items()]
        elif isinstance(v, float):
            out.append("%s: %s" % (k, v))
        else:
            out.append("%s: %s" % (k, v))
    out.append("---")
    return "\n".join(out) + "\n"


# --- Codex --------------------------------------------------------------------------------------

def codex_plugin_json(root):
    """`.codex-plugin/plugin.json` — mismos datos que el manifiesto de Claude Code (versión
    incluida: `release.py` los bumpea juntos) más el bloque `interface` propio de Codex y los
    punteros a los componentes que Codex sabe leer tal cual."""
    src = json.loads(leer(os.path.join(root, ".claude-plugin", "plugin.json")))
    return json_txt({
        "name": src["name"],
        "version": src["version"],
        "description": src["description"],
        "author": src["author"],
        "homepage": src["homepage"],
        "repository": src["repository"],
        "license": src["license"],
        "keywords": src["keywords"],
        # Punteros relativos a la raíz del plugin. `skills/` se lee TAL CUAL (el frontmatter
        # `name` + `description` del plugin ya es el que Codex exige). `hooks` apunta al fichero
        # adaptado, no al global: Codex no dispara los mismos eventos que Claude Code.
        "skills": ["./skills/", "./interop/codex/command-skills/"],
        "hooks": "./interop/codex/hooks.json",
        "interface": {
            "displayName": src["displayName"],
            "shortDescription": "Ciclo SDD presupuestado: requisitos → presupuesto → plan → "
                                "implementación → pruebas → documentación, con coste medido.",
            "developerName": src["author"]["name"],
            "category": "Productivity",
            "websiteURL": src["homepage"],
        },
    })


def codex_marketplace_json(root):
    """`.agents/plugins/marketplace.json` — ubicación que Codex reconoce en la raíz del repo, con
    los campos que su formato exige y el de Claude Code no tiene (`policy`, `category`)."""
    src = json.loads(leer(os.path.join(root, ".claude-plugin", "plugin.json")))
    mkt = json.loads(leer(os.path.join(root, ".claude-plugin", "marketplace.json")))
    return json_txt({
        "name": mkt["name"],
        "interface": {"displayName": "Agentes custom de daycry"},
        "plugins": [{
            "name": src["name"],
            "version": src["version"],
            "description": src["description"],
            "source": {"source": "local", "path": "./"},
            # Codex (≥ 0.155, esquema serde) ya no admite `NONE` en `authentication`:
            # solo `ON_INSTALL` o `ON_USE` (lo que usa su marketplace oficial para plugins
            # locales sin auth real). Un `NONE` invalida el manifiesto ENTERO y rompe
            # `codex plugin marketplace list` para todos los marketplaces.
            "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
            "category": "Productivity",
            "keywords": src["keywords"],
        }],
    })


_ARG_SEGURO_RE = re.compile(r"^[A-Za-z0-9_${}/.\-]+$")
_COMANDOS_SHELL_TRADUCIBLES = ("bash", "sh")
_HOOK_RUNTIME_TARGETS = {
    "native-guardrail": "Check agent guardrails",
    "agent-activity": "Record agent activity",
    "file-context": "Load approved file context",
    "session-context.sh": "Load session context",
    "session-journal.sh": "Queue session journal",
    "user-prompt-capture.sh": "Capture user prompt",
    "subagent-progress.sh": "Report roadmap progress",
    "mark-docs-pending.sh": "Mark documentation for review",
    "ledger-lint-warn.sh": "Check ledger consistency",
    "progress-line.sh": "Report task progress",
    "ledger-post.py": "Check ledger and report progress",
    "post-edit": "Mark documentation and check ledger",
}


def _hook_a_shell_form(h, evento="?"):
    """Codex no tiene el contrato de `args` (exec form) VERIFICADO como Claude Code (gap 16 de la
    revisión intento 1 de `session-end-durable-capture`, C5 · CWE-78): un hook en exec form
    (`command: bash`, `args: ["<ruta>"]`) se traduce a SHELL FORM (`command: 'bash "<ruta>"'`), más
    portable, y sin depender de que el runtime destino soporte `args` sueltos. También admite
    el launcher Node del plugin con el argumento literal session-journal.sh. El resto de campos
    se conserva aquí; codex_hooks_json aplica el máximo SessionEnd de 3 segundos.

    Un hook SIN `args` (ya en shell form: la mayoría) pasa TAL CUAL, sin tocar — no es de la
    incumbencia de esta función. Un hook CON `args` (exec form) traduce a shell form SOLO si
    `command` es literalmente `bash` o `sh` (gap 53 de la revisión intento 3, B-52 · CWE-78 latente:
    antes solo se interceptaba `command == "bash"` exacto — `/bin/bash`, `sh`, `python3 -c ...` en
    exec form se exportaban a Codex con `args` INTACTOS, exit 0, sin ningún aviso, pese a que el
    docstring prometía traducir todo exec form) Y tiene exactamente UN argumento que case el patrón
    seguro `^[A-Za-z0-9_${}/.\\-]+$`. En cualquier otro caso (≠ 1 arg, `command` que no sea
    `bash`/`sh`, o un argumento con metacaracteres) hace FALLAR el export (`ValueError`, nombrando
    el evento, el `command` y los `args`) en vez de exportar la exec form tal cual sin aviso (gap 36
    de la revisión intento 2).

    El `command` resultante se construye por INTERPOLACIÓN DIRECTA entre comillas DOBLES
    (`'%s "%s"' % (cmd, arg)`), IGUAL que el resto de hooks de `interop/codex/hooks.json` (gap 49 de
    la revisión intento 3, A-49: antes se usaba `shlex.quote`, que sobre un valor con `$`/`{`/`}`
    —como `${CLAUDE_PLUGIN_ROOT}/...`— produce comillas SIMPLES, distinto formato que los otros
    cuatro hooks del mismo fichero; no hay fuente que confirme si Codex, al expandir
    `${CLAUDE_PLUGIN_ROOT}` en `command`, lo hace igual dentro de comillas simples que dentro de
    dobles — ver `docs/INTEROP.md`, checklist M-01). La seguridad NO depende de las comillas: la da
    el patrón seguro, que EXCLUYE `(` `)` `` ` `` `"` `'` `;` `|` `&` `$(` `\\` y espacios — no hay
    nada que un atacante pueda inyectar en el argumento para romper las comillas dobles ni para que
    la shell interprete algo más que una ruta literal."""
    if not (isinstance(h, dict) and "args" in h):
        return dict(h)               # no es exec form: nada que traducir (la mayoría de los hooks)
    cmd = h.get("command")
    args = h.get("args")
    if (cmd == "node" and isinstance(args, list) and len(args) == 2
            and args[0] == "${CLAUDE_PLUGIN_ROOT}/hooks/run-hook.mjs"
            and args[1] in ("session-journal.sh",)):
        nh = dict(h)
        nh["command"] = 'node "%s" "%s"' % tuple(args)
        if evento == "SessionEnd":
            nh["command"] += " --runtime=codex"
        nh.pop("args")
        return nh
    if not (cmd in _COMANDOS_SHELL_TRADUCIBLES and isinstance(args, list) and len(args) == 1
            and isinstance(args[0], str) and _ARG_SEGURO_RE.match(args[0])):
        raise ValueError(f"_hook_a_shell_form: el hook de {evento!r} (command={cmd!r}) tiene args "
                          f"que no se pueden traducir a shell form de forma segura ({args!r}); export abortado")
    nh = dict(h)
    nh["command"] = '%s "%s"' % (cmd, args[0])
    nh.pop("args", None)
    return nh


_LAUNCHER_ACTIVIDAD = 'node "${CLAUDE_PLUGIN_ROOT}/hooks/run-hook.mjs" agent-activity'


def _grupo_de_actividad(g):
    """True si TODOS los hooks del grupo son el launcher de `agent-activity` (con o sin
    `--runtime=claude`). Un grupo mixto no lo es y sigue la regla general del evento."""
    hooks = g.get("hooks") if isinstance(g, dict) else None
    return bool(hooks) and all(isinstance(h, dict) and h.get("command") in
                               (_LAUNCHER_ACTIVIDAD, _LAUNCHER_ACTIVIDAD + " --runtime=claude")
                               for h in hooks)


def codex_hooks_json(root):
    """`interop/codex/hooks.json` — los hooks del plugin filtrados y corregidos para Codex:

    - `SessionStart`: matcher `startup|resume|clear|compact`.
    - `SessionEnd`: exec form a shell form y timeout máximo 3 s (contrato Codex).
    - `UserPromptSubmit`: captura del turno con launcher compartido. Sin `async` (plugin-audit-2 T-24): ninguna
      suite demuestra que Codex lo honre en este evento; solo el grupo de actividad lo conserva (pendiente de M-D).
    - `SubagentStop`: existe en Codex; se mantiene.
    - `PostToolUse`: apply_patch; run-hook.mjs convierte tool_input.command a edits[].file_path.
      Excepción: un grupo SOLO de `agent-activity` (panel-redesign T-45) conserva su matcher (sin
      matcher = toda herramienta) y su `async`; es la captura de herramientas de Agentes en vivo.
    - `PostToolUseFailure`: no existe en Codex (su `PostToolUse` también salta con salida ≠ 0); se omite.
    """
    src = json.loads(leer(os.path.join(root, "hooks", "hooks.json")))["hooks"]
    out = {}
    for evento in ("SessionStart", "UserPromptSubmit", "SubagentStart", "SubagentStop", "SessionEnd", "PreToolUse", "PostToolUse"):
        grupos = []
        for g in src.get(evento, []):
            ng = {}
            if evento == "SessionStart":
                ng["matcher"] = "startup|resume|clear|compact"
            elif evento == "PostToolUse" and _grupo_de_actividad(g):
                if "matcher" in g:
                    ng["matcher"] = g["matcher"]
            elif evento == "PostToolUse":
                ng["matcher"] = "^apply_patch$"
            elif evento == "PreToolUse":
                files = any(" file-context " in h.get("command", "") for h in g.get("hooks", []))
                ng["matcher"] = "^apply_patch$" if files else "^(Bash|apply_patch|PowerShell)$"
            elif "matcher" in g:
                ng["matcher"] = g["matcher"]
            ng["hooks"] = [_hook_a_shell_form(h, evento) for h in g.get("hooks", [])]
            if not (evento == "PostToolUse" and _grupo_de_actividad(g)):
                for hook in ng["hooks"]:
                    hook.pop("async", None)
            launcher = 'node "${CLAUDE_PLUGIN_ROOT}/hooks/run-hook.mjs" '
            for hook in ng["hooks"]:
                command = hook.get("command", "")
                if command.startswith(launcher):
                    # Solo los comandos conocidos del launcher propio; no mutar scripts arbitrarios.
                    suffix = command[len(launcher):]
                    for target, label in _HOOK_RUNTIME_TARGETS.items():
                        for quote in ("", '"'):
                            literal = quote + target + quote
                            if suffix in (literal, literal + " --runtime=claude", literal + " --runtime=codex"):
                                hook["command"] = launcher + literal + " --runtime=codex"
                                hook.setdefault("statusMessage", label)
            if evento == "SessionEnd":
                for hook in ng["hooks"]:
                    if hook.get("timeout", 1) > 3:
                        hook["timeout"] = 3
            grupos.append(ng)
        if grupos:
            out[evento] = grupos
    return json_txt({"hooks": out})


# Resolución de la raíz del plugin (regla 5 de docs/CONVENTIONS.md): fuera de Claude Code
# `${CLAUDE_PLUGIN_ROOT}` no se sustituye y decide el `find` de respaldo, cuyo ORDEN de raíces manda.
# Las piezas canónicas llevan el orden de Claude Code; la copia de cada runtime antepone sus raíces
# para ejecutar SU instalación (y no la de otro runtime) cuando conviven varias.
# Raíces del respaldo, en el orden canónico (Claude Code) y en el de cada runtime: bash con llaves
# (`for r in …; do find …`) y la lista de la receta PowerShell de /dev-cycle.
_RAICES = {
    "claude": ('"$PWD"/.{claude,codex,opencode} ~/.{claude,codex}/plugins/cache/daycry ~/.{claude,codex,config/opencode}',
               '"$PWD/.claude", "$PWD/.codex", "$PWD/.opencode", "$HOME/.claude/plugins/cache/daycry", "$HOME/.codex/plugins/cache/daycry", '
               '"$HOME/.claude", "$HOME/.codex", "$HOME/.config/opencode"'),
    "codex": ('"$PWD"/.{codex,claude,opencode} ~/.{codex,claude}/plugins/cache/daycry ~/.{codex,claude,config/opencode}',
              '"$PWD/.codex", "$PWD/.claude", "$PWD/.opencode", "$HOME/.codex/plugins/cache/daycry", "$HOME/.claude/plugins/cache/daycry", '
              '"$HOME/.codex", "$HOME/.claude", "$HOME/.config/opencode"'),
    "opencode": ('"$PWD"/.{opencode,claude,codex} ~/.config/opencode ~/.{claude,codex}/plugins/cache/daycry ~/.{claude,codex}',
                 '"$PWD/.opencode", "$PWD/.claude", "$PWD/.codex", "$HOME/.config/opencode", "$HOME/.claude/plugins/cache/daycry", '
                 '"$HOME/.codex/plugins/cache/daycry", "$HOME/.claude", "$HOME/.codex"'),
}


def raices_de_runtime(cuerpo, runtime):
    """El cuerpo con las raíces de respaldo en la prioridad de `runtime` (solo las formas exactas)."""
    for canon, propio in zip(_RAICES["claude"], _RAICES[runtime]):
        cuerpo = cuerpo.replace(canon, propio)
    return cuerpo


def codex_agente(nombre, bloque, cuerpo, mapping=None, model_override=None):
    cuerpo = raices_de_runtime(cuerpo, "codex")
    tools = tools_de(bloque)
    mapping = mapping or native_roles(ROOT_DEFAULT)
    delegar = DELEGAR_CODEX.format(delegaciones=delegaciones("codex", mapping)) if "Agent" in tools else ""
    pre = PRE_AGENTE_CODEX.format(nombre=nombre, guardrail=guardrail_de(nombre, tools, "Codex", mapping),
                                 delegar=delegar)
    lineas = [cabecera("toml", "agents/%s.md" % nombre),
              "# Copia este fichero a `.codex/agents/` (proyecto) o `~/.codex/agents/` (usuario).\n",
              "name = %s" % toml_str(mapping["runtimes"]["codex"][nombre]),
              "description = %s" % toml_str(campo(bloque, "description"))]
    efecto = EFFORT_CODEX.get(campo(bloque, "effort"))
    if model_override is not None:
        lineas.append("model = %s" % toml_str(model_override["model"]))
        efecto = EFFORT_CODEX.get(model_override["effort"])
    if efecto:
        lineas.append("model_reasoning_effort = %s" % toml_str(efecto))
    # Codex 0.161.0 no proyecta sandbox_mode desde el TOML del rol; hereda permisos del padre.
    lineas.append("developer_instructions = %s" % toml_multi(pre + "\n" + cuerpo.lstrip("\n")))
    return "\n".join(lineas) + "\n"


def codex_command_skill(nombre, bloque, cuerpo, mapping=None):
    """Explicit native map and canonical entry; phase references remain lazy."""
    cuerpo = raices_de_runtime(cuerpo, "codex")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", nombre) or len(nombre) > 50:
        raise ValueError("invalid command name: %r" % nombre)
    name = "custom-agents-" + nombre
    description = campo(bloque, "description")
    if not description.strip() or not cuerpo.strip():
        raise ValueError("command %s requires description and body" % nombre)
    pre = pre_comando("Codex", nombre, cuerpo, mapping)
    hint = campo(bloque, "argument-hint")
    header = cabecera("html", "commands/%s.md" % nombre)
    label = "Núcleo y mapa de fases" if nombre == "dev-cycle" else "Comando completo"
    lazy = ("\n`references/command.md` contiene el núcleo. Lee las referencias de fase sólo\n"
            "cuando lo indique; resuélvelas en `agent-kits/dev-cycle/references/` del mismo\n"
            "bundle canónico, siguiendo su búsqueda. No precargues el kit entero.\n"
            if nombre == "dev-cycle" else "")
    wrapper = (fm_yaml([("name", name),
                       ("description", json.dumps(description, ensure_ascii=False))])
               + header + "\n# Comando /" + nombre + "\n\n"
               + "Invocación explícita: `$custom-agents:" + name + " <argumentos>`.\n"
               + ("Argumentos esperados: `" + hint + "`.\n" if hint else "")
               + "\n1. Lee íntegramente `references/command.md`, relativa a esta skill, antes de actuar.\n"
               + "   Si no puedes leerla completa, comunica la limitación y no improvises el workflow.\n"
               + "2. Sigue su adaptación Codex y el comando canónico con sus dueños, puertas y ledger.\n"
               + "3. En su prosa, `$ARGUMENTS` representa los argumentos del mensaje invocante.\n"
               + "   No hay sustitución del compositor de prompts; conserva literalmente los dólares\n"
               + "   de las recetas y resuelve sus variables sólo al ejecutar la shell correspondiente.\n"
               + lazy
               + "\n| Referencia | Cuándo leerla |\n|---|---|\n"
               + "| [" + label + "](references/command.md) | Siempre, antes de ejecutar el comando |\n")
    policy = (cabecera("toml", "commands/%s.md" % nombre)
              + "interface:\n  display_name: " + json.dumps("/" + nombre, ensure_ascii=False)
              + "\n  short_description: \"Comando explícito de custom-agents\"\n"
              + "policy:\n  allow_implicit_invocation: false\n")
    return {"SKILL.md": wrapper, "agents/openai.yaml": policy,
            "references/command.md": header + "\n" + pre + "\n" + cuerpo}


def _command_skill_names(root, commands):
    """Validate the single native skill namespace before generating any outputs."""
    names = set()
    for directory in sorted(os.listdir(os.path.join(root, "skills"))):
        path = os.path.join(root, "skills", directory, "SKILL.md")
        if os.path.isfile(path):
            name = campo(partir_frontmatter(leer(path))[0], "name")
            if not name or name in names:
                raise ValueError("missing or duplicate canonical skill name: %s" % directory)
            names.add(name)
    for nombre, _, _ in commands:
        name = "custom-agents-" + nombre
        if name in names:
            raise ValueError("native command skill collision: %s" % name)
        names.add(name)


# --- OpenCode -----------------------------------------------------------------------------------

def permisos_opencode(tools):
    """`tools` de Claude Code → acciones y efectos de `permissions` de OpenCode. Traducción de lo DECLARADO:
    sin Write/Edit se declara `edit: deny`; la shell conserva su permiso independiente."""
    t = set(tools)
    return {
        "read": "allow", "grep": "allow", "glob": "allow", "list": "allow",
        "edit": "allow" if (t & HERR_ESCRITURA) else "deny",
        "shell": "allow" if "Bash" in t else "deny",
        "webfetch": "allow" if "WebFetch" in t else "deny",
        "websearch": "allow" if "WebSearch" in t else "deny",
        "subagent": "allow" if "Agent" in t else "deny",
        "skill": "allow",
    }


def opencode_agente(nombre, bloque, cuerpo, mapping=None, model_override=None):
    cuerpo = raices_de_runtime(cuerpo, "opencode")
    tools = tools_de(bloque)
    delegar = DELEGAR_OPENCODE.format(delegaciones=delegaciones("opencode", mapping)) if "Agent" in tools else ""
    pre = PRE_AGENTE_OPENCODE.format(nombre=nombre, guardrail=guardrail_de(nombre, tools, "OpenCode", mapping),
                                    delegar=delegar)
    pares = [
        ("description", json.dumps(campo(bloque, "description"), ensure_ascii=False)),
        # Todas las piezas del plugin son subagentes: las despacha un orquestador por nombre.
        ("mode", "subagent"),
        ("permissions", json.dumps([{"action": action, "resource": "*", "effect": effect}
                                   for action, effect in permisos_opencode(tools).items()], ensure_ascii=False)),
    ]
    if model_override is not None:
        pares.append(("model", json.dumps(model_override["model"], ensure_ascii=False)))
    return (fm_yaml(pares) + cabecera("html", "agents/%s.md" % nombre)
            + "\n" + pre + "\n" + cuerpo.lstrip("\n"))


def opencode_comando(nombre, bloque, cuerpo, mapping=None):
    cuerpo = raices_de_runtime(cuerpo, "opencode")
    pre = pre_comando("OpenCode", nombre, cuerpo, mapping)
    if nombre == "dev-cycle":
        pre += ("\nEste comando contiene el núcleo y mapa de fases. Lee los detalles sólo\n"
                "cuando lo indique; `agent-kits/dev-cycle/references/` pertenece al mismo\n"
                "bundle canónico. Resuélvelo con la búsqueda del núcleo, sin precargar el kit.\n")
    pares = [("description", json.dumps(campo(bloque, "description"), ensure_ascii=False))]
    return (fm_yaml(pares) + cabecera("html", "commands/%s.md" % nombre)
            + "\n" + pre + "\n" + cuerpo.lstrip("\n"))


def opencode_config():
    """Registro V2 del paquete local; el contexto llega por hook sin grants globales."""
    return json_txt({
        "$schema": "https://opencode.ai/config.json",
        "plugins": ["./.opencode/plugins/custom-agents"],
    })


def opencode_indice(root):
    """Snapshot consultable del índice de piezas (`skill-index.py`).

    `--check` mantiene este fichero estático al día como referencia consultable.
    El adaptador V2 inyecta el índice y las fuentes dinámicas (roadmap, journal,
    memoria) mediante session.context, reutilizando hooks/session-context.sh.
    """
    texto = ""
    try:
        mod = _cargar_skill_index(root)
        # `construir` devuelve el dict con métricas del índice; lo que viaja es su `texto`. Sin
        # caché: aquí el fichero ES el artefacto, y `--check` es quien detecta que ha caducado.
        texto = (mod.construir(mod.piezas(root), runtime="opencode", mapping=native_roles(root)) or {}).get("texto") or ""
    except Exception:  # noqa: BLE001 — si `skill-index.py` cambia de API, índice propio (degrada)
        texto = ""
    if not texto.strip():
        texto = _indice_fallback(root)
    return ("<!-- %s desde las piezas del repo — no lo edites a mano. -->\n\n" % MARCA
            + "# custom-agents — índice de piezas\n\n"
            + "Snapshot consultable del catálogo. OpenCode V2 recibe el contexto mediante el hook\n"
              "nativo de sesión, no mediante `instructions`. Comprueba si aplica una de estas piezas: las\n"
              "skills se invocan con la herramienta `skill`, los agentes con `subagent` y su ID nativo.\n\n"
            + texto.rstrip("\n") + "\n")


def _cargar_skill_index(root):
    import importlib.util
    p = os.path.join(root, "agent-kits", "shared", "skill-index.py")
    spec = importlib.util.spec_from_file_location("skill_index_interop", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _indice_fallback(root):
    """Índice mínimo propio si `skill-index.py` cambia de API: una línea por pieza."""
    trozos = []
    roles = native_roles(root)["runtimes"]["opencode"]
    for titulo, carpeta, sufijo in (("Comandos", "commands", ""), ("Agentes", "agents", "")):
        filas = ["- `%s%s` — %s" % (roles[n] if carpeta == "agents" else n,
                                    sufijo, campo(b, "description").split(".")[0])
                 for n, b, _ in piezas(root, carpeta)]
        trozos.append("**%s**\n%s" % (titulo, "\n".join(filas)))
    filas = []
    for d in sorted(os.listdir(os.path.join(root, "skills"))):
        sk = os.path.join(root, "skills", d, "SKILL.md")
        if os.path.isfile(sk):
            bloque, _ = partir_frontmatter(leer(sk))
            filas.append("- `%s` — %s" % (d, campo(bloque, "description").split(".")[0]))
    trozos.append("**Skills**\n%s" % "\n".join(filas))
    return "\n\n".join(trozos)


# --- Plan de generación --------------------------------------------------------------------------

def generar_proyeccion(root, config_file, runtime):
    """Explicit consumer data produces JSON; the canonical tree is never written."""
    if runtime not in ("codex", "opencode"):
        raise ValueError("consumer projection requires codex or opencode")
    owner = os.path.join(ROOT_DEFAULT, "agent-kits", "shared", "model-tier.py")
    spec = importlib.util.spec_from_file_location("custom_agents_projection_model_tier", owner)
    tier = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tier)
    reader_path = os.path.join(ROOT_DEFAULT, "agent-kits", "shared", "local-read.py")
    reader_spec = importlib.util.spec_from_file_location("custom_agents_projection_local_read", reader_path)
    reader = importlib.util.module_from_spec(reader_spec)
    reader_spec.loader.exec_module(reader)
    config_file = os.path.abspath(config_file)
    initial = os.lstat(config_file)
    if not stat.S_ISREG(initial.st_mode) or initial.st_nlink != 1:
        raise ValueError("model config must be a private regular file")
    snapshot = reader.read_bytes(os.path.dirname(config_file), os.path.basename(config_file),
                                 max_bytes=256 * 1024, include_digest=True, include_identity=True)
    if snapshot["status"] != "ok":
        raise ValueError("model config unavailable: " + snapshot["status"])
    current = os.lstat(config_file)
    identity = (current.st_dev, current.st_ino, stat.S_IFMT(current.st_mode))
    if current.st_nlink != 1 or tuple(snapshot["identity"]) != identity:
        raise ValueError("model config changed while reading")
    raw = snapshot["data"]
    data = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(data, dict) or not isinstance(data.get("modelos", {}), dict):
        raise ValueError("model config and modelos must be JSON objects")
    modelos = data.get("modelos", {})
    mapping = native_roles(root)
    known = set(mapping["runtimes"][runtime])
    for name, override in modelos.items():
        if name not in known:
            raise ValueError("model config contains an unknown agent")
        if not isinstance(override, dict) or set(override) - {"model", "effort"}:
            raise ValueError("model config contains invalid override fields")
        if "model" in override and not tier.model_valido(override["model"], runtime=runtime):
            raise ValueError("model config contains an invalid model id")
        if "effort" in override and not tier.effort_valido(override["effort"]):
            raise ValueError("model config contains an invalid effort")
    agents, warnings = [], []
    for nombre, bloque, cuerpo in piezas(root, "agents"):
        result = tier.resolver(nombre, root=root, _modelos=modelos, runtime=runtime)
        warnings.extend(result["avisos"])
        if result.get("provider") is None:
            continue
        if runtime == "opencode" and "effort" in modelos.get(nombre, {}):
            warnings.append("OpenCode: effort for %s is not projected; configure a native model variant" % nombre)
        render = codex_agente if runtime == "codex" else opencode_agente
        content = render(nombre, bloque, cuerpo, mapping, model_override=result)
        agents.append({"role": nombre, "id": mapping["runtimes"][runtime][nombre],
                       "model": result["model"], "provider": result["provider"],
                       "content": content, "sha256": hashlib.sha256(content.encode("utf-8")).hexdigest()})
    return {"version": 1, "runtime": runtime, "input_sha256": hashlib.sha256(raw).hexdigest(),
            "agents": sorted(agents, key=lambda row: row["role"]), "warnings": sorted(set(warnings))}


def generar(root):
    """{ruta relativa: contenido} de TODO lo que este script produce. Orden fijo."""
    out = {}
    commands = piezas(root, "commands")
    _command_skill_names(root, commands)
    mapping = native_roles(root)
    out["agent-kits/shared/native-roles.json"] = json_txt(mapping)
    out[".codex-plugin/plugin.json"] = codex_plugin_json(root)
    out[".agents/plugins/marketplace.json"] = codex_marketplace_json(root)
    out["interop/codex/hooks.json"] = codex_hooks_json(root)
    for nombre, bloque, cuerpo in piezas(root, "agents"):
        out["interop/codex/agents/%s.toml" % mapping["runtimes"]["codex"][nombre]] = codex_agente(nombre, bloque, cuerpo, mapping)
        out["interop/opencode/agents/%s.md" % mapping["runtimes"]["opencode"][nombre]] = opencode_agente(nombre, bloque, cuerpo, mapping)
    for nombre, bloque, cuerpo in commands:
        for relative, content in codex_command_skill(nombre, bloque, cuerpo, mapping).items():
            out["interop/codex/command-skills/custom-agents-%s/%s" % (nombre, relative)] = content
        out["interop/opencode/commands/%s.md" % nombre] = opencode_comando(nombre, bloque, cuerpo, mapping)
    out["interop/opencode/opencode.json"] = opencode_config()
    out["interop/opencode/custom-agents-index.md"] = opencode_indice(root)
    # El adaptador de hooks de OpenCode es CÓDIGO fuente (vive en hooks/, con el resto de hooks);
    # aquí solo viaja su copia, para que el árbol de interop sea completo y copiable de una vez.
    out["interop/opencode/plugins/custom-agents/index.js"] = leer(
        os.path.join(root, "hooks", "opencode-plugin.js"))
    out["interop/opencode/plugins/custom-agents/package.json"] = json_txt({
        "name": "custom-agents-hooks", "type": "module", "main": "index.js",
    })
    return dict(sorted(out.items()))


def obsoletos(root, plan):
    """Exports propios retirados: nombre y cabecera exactos, sin barrer otros árboles."""
    out = []
    for runtime, extension, estilo in (("codex", ".toml", "toml"), ("opencode", ".md", "html")):
        folder = os.path.join(root, "interop", runtime, "agents")
        if not _regular_export_path(root, folder, directory=True):
            continue
        for filename in sorted(os.listdir(folder)):
            relative = f"interop/{runtime}/agents/{filename}"
            if relative in plan or not filename.endswith(extension):
                continue
            path = os.path.join(folder, filename)
            if not _regular_export_path(root, path):
                continue
            text = leer(path)
            if estilo == "html":
                _, text = partir_frontmatter(text)
            pattern = (r"^# " if estilo == "toml" else r"^<!-- ") + re.escape(MARCA) + r" desde agents/([a-z0-9-]+)\.md — no lo edites a mano\."
            match = re.match(pattern, text)
            if not match:
                continue
            role = match.group(1)
            if filename in (role + extension, "custom-agents-" + role + extension):
                out.append(relative)
    for directory in ("interop/codex/prompts", "interop/opencode/commands"):
        folder = os.path.join(root, directory)
        if not _regular_export_path(root, folder, directory=True):
            continue
        for filename in sorted(os.listdir(folder)):
            relative = f"{directory}/{filename}"
            path = os.path.join(folder, filename)
            if relative in plan or not filename.endswith(".md") or not _regular_export_path(root, path):
                continue
            _, text = partir_frontmatter(leer(path))
            if text.lstrip("\n").startswith(cabecera("html", "commands/%s" % filename)):
                out.append(relative)
    adapters = os.path.join(root, "interop", "codex", "command-skills")
    if _regular_export_path(root, adapters, directory=True):
        for directory in sorted(os.listdir(adapters)):
            if not re.fullmatch(r"custom-agents-[a-z0-9]+(?:-[a-z0-9]+)*", directory):
                continue
            name = directory[len("custom-agents-"):]
            for filename, style in (("SKILL.md", "html"), ("agents/openai.yaml", "toml"),
                                    ("references/command.md", "html")):
                relative = "interop/codex/command-skills/%s/%s" % (directory, filename)
                path = os.path.join(root, relative)
                if relative in plan or not _regular_export_path(root, path):
                    continue
                _, text = partir_frontmatter(leer(path))
                if text.startswith(cabecera(style, "commands/%s.md" % name)):
                    out.append(relative)
    return sorted(out)


def _redirected_entry(info):
    """Same rule as the writer (`agent-kits/shared/local-read.py::_redirected`): a symlink or a reparse point that
    redirects (junction, symlink) is irregular; a cloud placeholder (tag 0x9000001A, OneDrive) only describes where
    the bytes live and is a regular file."""
    if stat.S_ISLNK(info.st_mode):
        return True
    if not getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400):
        return False
    return (getattr(info, "st_reparse_tag", 0) & 0xFFFF0FFF) != 0x9000001A


def _export_path_state(root, path, directory=False):
    """`regular`, `ausente` or `irregular` (outside root, linked parent, link, shared hardlink)."""
    base = os.path.abspath(root)
    absolute = os.path.abspath(path)
    if os.path.commonpath((base, absolute)) != base:
        return "irregular"
    current = base
    parts = os.path.relpath(absolute, base).split(os.sep)
    for index, part in enumerate(parts):
        current = os.path.join(current, part)
        try:
            info = os.lstat(current)
        except FileNotFoundError:
            return "ausente"
        except OSError:                    # ENOTDIR, EACCES…: the writer refuses it too (`unsafe_state`)
            return "irregular"
        if _redirected_entry(info):
            return "irregular"
        if index < len(parts) - 1 and not stat.S_ISDIR(info.st_mode):
            return "irregular"             # an intermediate component that is a file (Windows reports ENOENT)
    regular = stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode) and info.st_nlink == 1
    return "regular" if regular else "irregular"


def _regular_export_path(root, path, directory=False):
    """Do not read or retire exports through linked parents or shared hardlinks."""
    return _export_path_state(root, path, directory) == "regular"


def escribir(root, plan, quiet=False):
    # Preflight every destination before writing any output. The owning helpers
    # come from this script's checkout, never from a consumer-supplied --root.
    from pathlib import Path
    import time
    def need(ok, reason):
        if not ok:
            raise ValueError(reason)
    def guard(deadline):
        need(time.monotonic() < deadline, 'export_deadline')
    def helper(name):
        path = os.path.join(ROOT_DEFAULT, 'agent-kits', 'shared', name + '.py')
        spec = importlib.util.spec_from_file_location('interop_' + name.replace('-', '_'), path)
        module = importlib.util.module_from_spec(spec)
        previous = sys.dont_write_bytecode
        try:
            sys.dont_write_bytecode = True
            spec.loader.exec_module(module)
        finally:
            sys.dont_write_bytecode = previous
        return module
    io = helper('local-state').StateIO(helper('local-read'), need, guard, maximum=2*1024*1024)
    base = Path(root).absolute();io.dirs(base)
    prepared = []
    for rel, content in plan.items():
        need(type(rel) is str and rel and not rel.startswith('/') and '\\' not in rel
             and all(p not in ('', '.', '..') for p in rel.split('/')), 'unsafe_export_path')
        path = base / rel
        need(path.is_relative_to(base), 'unsafe_export_path')
        raw = content.encode('utf8')
        need(len(raw) <= 2*1024*1024, 'export_budget')
        identity = mode = previous = None
        if os.path.lexists(path):
            # StateIO.read already validates the entire parent chain.
            previous, identity = io.read(path, 2*1024*1024)
            mode = stat.S_IMODE(path.stat().st_mode)
        else:
            parent = path.parent
            while parent != base and not os.path.lexists(parent):
                parent = parent.parent
            io.dirs(parent)
        prepared.append((path, raw, identity, mode, previous == raw))
    written = 0
    for path, raw, identity, mode, unchanged in prepared:
        if unchanged:
            # Recheck after preflight, including the case of a concurrent edit.
            io.dirs(path.parent)
            need(io.file(path) == identity, 'unsafe_state')
            continue
        missing = [];parent = path.parent
        while not os.path.lexists(parent):
            missing.append(parent);parent = parent.parent
        io.dirs(parent)
        for directory in reversed(missing):
            directory.mkdir(exist_ok=True);io.dirs(directory)
        io.write(path, raw, time.monotonic()+10, expected=identity, mode=mode)
        written += 1
    for relative in obsoletos(root, plan):
        path = os.path.join(root, relative.replace('/', os.sep))
        need(_regular_export_path(root, path), 'unsafe_obsolete_export')
        os.unlink(path)
    if not quiet:
        print('export-interop: %d ficheros escritos, %d sin cambios (codex + opencode)' % (written, len(plan) - written))
    return 0


# Ruta de home ABSOLUTA (`/home/<u>`, `/Users/<u>`, `C:\Users\<u>`): lo generado viaja a otras
# máquinas, así que filtra un usuario y no resuelve en el destino. `~` y `$HOME` no casan.
RUTA_HOME_ABSOLUTA = re.compile(r"(?<![\w.$~/\\])(?:/home/|/Users/|[A-Za-z]:[\\/]Users[\\/])[A-Za-z0-9._-]+")


def rutas_absolutas(plan):
    """[(rel, línea)] de lo generado que lleva una ruta de home absoluta."""
    return [(rel, n) for rel, contenido in sorted(plan.items())
            for n, linea in enumerate(contenido.splitlines(), 1) if RUTA_HOME_ABSOLUTA.search(linea)]


def _ruta_para_consola(ruta):
    """Escapa controles y separadores de línea sin ocultar el nombre del fichero."""
    return "".join(ascii(c)[1:-1] if unicodedata.category(c) in {"Cc", "Cf", "Zl", "Zp", "Cs"} else c
                   for c in ruta)


def comprobar(root, plan):
    # Misma regla que la escritura (`_regular_export_path`): un destino enlazado —él, un ancestro o
    # un hardlink compartido— no está al día aunque su contenido coincida (auditoria-astra T-07).
    faltan, distintos, irregulares = [], [], []
    retirados = obsoletos(root, plan)
    absolutas = rutas_absolutas(plan)
    for rel, contenido in plan.items():
        p = os.path.join(root, rel.replace("/", os.sep))
        estado = _export_path_state(root, p)
        if estado == "ausente":
            faltan.append(rel)
        elif estado == "irregular":
            irregulares.append(rel)
        elif leer(p) != contenido:
            distintos.append(rel)
    if not faltan and not distintos and not irregulares and not retirados and not absolutas:
        print("export-interop --check: %d ficheros al día" % len(plan))
        return 0
    for rel in faltan:
        print("FALTA         %s" % _ruta_para_consola(rel))
    for rel in distintos:
        print("DESINCRONIZADO %s" % _ruta_para_consola(rel))
    for rel in irregulares:
        print("NO REGULAR    %s" % _ruta_para_consola(rel))
    for rel in retirados:
        print("OBSOLETO      %s" % _ruta_para_consola(rel))
    for rel, n in absolutas:
        print("RUTA ABSOLUTA %s:%d" % (_ruta_para_consola(rel), n))
    if faltan or distintos or retirados:
        print("\nERROR: la interop de Codex/OpenCode no refleja las piezas del repo.\n"
              "       Arréglalo con: python3 scripts/export-interop.py")
    if irregulares:
        print("\nERROR: un destino NO REGULAR (enlace simbólico, junction, hardlink compartido o bajo "
              "un directorio enlazado) no se lee ni se escribe; sustitúyelo por un fichero normal "
              "dentro del repo y regenera.")
    if absolutas:
        print("\nERROR: lo generado lleva rutas de usuario absolutas; corrige la pieza de origen "
              "(rutas relativas, `~` o variables) y regenera.")
    return 1


def main():
    ap = argparse.ArgumentParser(description="Genera la interop de Codex y OpenCode desde las piezas del repo.")
    ap.add_argument("--root", default=ROOT_DEFAULT, help="raíz del plugin (por defecto, este repo)")
    ap.add_argument("--check", action="store_true", help="no escribe: falla si algo está desincronizado")
    ap.add_argument("--list", action="store_true", help="lista los ficheros que genera y sale")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--model-config", help="explicit consumer JSON; never selected from HOME or cwd")
    ap.add_argument("--runtime", choices=("codex", "opencode"))
    ap.add_argument("--projection-json", action="store_true", help="return consumer agent plan without writing files")
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    if a.model_config or a.projection_json or a.runtime:
        if not (a.model_config and a.projection_json and a.runtime) or a.check or a.list:
            ap.error("consumer projection requires --model-config --runtime --projection-json, without --check/--list")
        try:
            result = generar_proyeccion(root, a.model_config, a.runtime)
        except (OSError, ValueError, KeyError, RecursionError) as error:
            print("ERROR: consumer model projection failed (%s)" % error, file=sys.stderr)
            return 1
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        return 0
    try:
        plan = generar(root)
    except (OSError, KeyError, ValueError) as e:
        print("ERROR: no pude leer las piezas del plugin en %s (%s)" % (root, e), file=sys.stderr)
        return 1
    if a.list:
        for rel in plan:
            print(rel)
        return 0
    return comprobar(root, plan) if a.check else escribir(root, plan, a.quiet)


if __name__ == "__main__":
    sys.exit(main())
