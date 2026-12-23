# Instalación y despliegue

[English](en/INSTALL.md) · **Español**

## Arquitectura modular e integraciones por proyecto

El núcleo funciona con `tasks.md` y `docs/` locales. Las integraciones se eligen por función en `.claude/integrations.json`; Jira y Confluence son adaptadores opcionales, y un proyecto puede añadir Redmine, una wiki u otro proveedor sin modificar el core. Declarar una integración no conecta cuentas ni autoriza efectos externos.

El catálogo `agent-kits/shared/modules.json` resuelve perfiles y dependencias. El export portable y la copia Claude con perfil filtran archivos; los plugins nativos siguen siendo bundles completos. No se personaliza una caché compartida para simular selección por proyecto.

El [manual completo](CUSTOMIZATION.md) detalla workflows, agentes, comandos, skills, herramientas, configuración, artefactos, gates, ejemplos Atlassian/Redmine y recuperación. Las secciones históricas de proveedor de este documento describen adaptadores opcionales, no requisitos del core. Esta actualización contiene cambios de contrato para la próxima versión mayor; [migración y límites](guides/operations.md).

> **Cómo se teclean los comandos.** En Claude Code instalado como plugin, el nombre real lleva el
> espacio de nombres: **`/custom-agents:setup`**, `/custom-agents:dev-cycle`, `/custom-agents:doctor`…
> En Codex usa el adaptador nativo **`$custom-agents:custom-agents-setup`**, seguido de sus
> argumentos, o selecciónalo en `/skills`. En OpenCode la forma es corta: **`/setup`**.
> En este documento usamos la forma corta (`/setup`) por brevedad.

Bundle de agentes custom para Claude Code que cubren el ciclo de una iniciativa (requisitos → presupuesto → plan → implementación → pruebas → documentación) con contabilidad de tiempo/coste y trazabilidad opcional en Jira/Confluence. Agentes: **analyst** (toma de requerimientos), **evaluator** (evalúa/presupuesta), **planner** (planes), **implementer** (implementa), **qa** (E2E Playwright), **documenter** (documentación) y **nemesis** (auditoría SAST+DAST). Skills compartidas: **cybersecurity**, **to-pdf**, **confluence-publish** (con su modo pull), **roadmap-dashboard** y **jira-sync**. Comandos: **/setup**, **/pm-cycle**, **/dev-cycle**, **/pm-backlog**, **/roadmap-status**, **/roadmap-brief**, **/roadmap-live**, **/retro**; el modo pull de **confluence-publish** se pide en lenguaje natural («actualiza mis docs desde Confluence»).

Contenido (todo cuelga de la raíz del bundle, que se despliega como `.claude/`):
- `agents/*.md` — definiciones de los agentes.
- `skills/<skill>/` — skills compartidas (algunas con `scripts/` y `assets/`).
- `commands/*.md` — comandos orquestadores (`/…`).
- `agent-kits/<agente>/` — toolkits/plantillas privadas de cada agente.
- `.claude-plugin/` — manifiesto de plugin y marketplace (para la vía 3).
- `docs/` — documentación (no se carga como código; el loader la ignora). Ver [`README.md`](README.md) (índice), [`FLOWS.md`](FLOWS.md) (diagramas), [`CONVENTIONS.md`](CONVENTIONS.md) y [`atlassian-connector-notes.md`](atlassian-connector-notes.md).
- `.github/workflows/ci.yml` — CI (tests + sintaxis + coherencia de versión).

Las rutas de los kits se resuelven en tiempo de ejecución con un `find` sobre `$PWD/.claude` y `$HOME/.claude`, así que **los agentes funcionan igual en las tres vías** siguientes.

> ⚠️ **No clones el repositorio dentro de una carpeta sincronizada en la nube** (OneDrive, Dropbox, Google Drive, iCloud…). El sincronizador y git se pisan: bloquea los ficheros `.lock` y objetos de `.git` mientras sube, lo que provoca errores tipo `Unable to create '.git/HEAD.lock'`, "index file corrupt" o ficheros que se leen a medias. Clónalo en una ruta local **fuera** del área sincronizada (p. ej. `C:\dev\custom-agents` o `~/code/custom-agents`). Si ya lo tienes en una carpeta sincronizada y ves esos errores: pausa la sincronización, borra los `.git/*.lock`, ejecuta `git status` para reconstruir el índice, y considera mover el repo fuera.

> ℹ️ **Windows — símbolos en la consola.** Los scripts del plugin imprimen `✅ ⚠️ ❌`. Desde la
> versión que arregla `GOT-005` reconfiguran su salida a UTF-8 al arrancar, así que **no** revientan
> con `UnicodeEncodeError` aunque el locale sea `cp1252` (Windows español) o la salida vaya a un
> pipe — que es como `release.py` lanza sus checks. En una consola moderna (Windows Terminal,
> PowerShell 7) los símbolos se ven bien; en una **consola legacy** (`cmd.exe` con codepage antiguo o
> `PYTHONLEGACYWINDOWSSTDIO=1`) se ven como caracteres raros (`âœ…`), no como `?` (medido): es **esperado**
> y solo afecta a cómo se dibuja el símbolo — el veredicto, el texto y el exit code son correctos. Si
> te molesta, `chcp 65001` antes de ejecutar, o usa Windows Terminal.

---

## Vía 0 — Instalador `npx` (Claude Code, Codex y OpenCode)

Si vas a usar el plugin en **Codex** u **OpenCode** —o en varios a la vez— la vía corta es el
instalador. Detecta los runtimes que tienes y te deja elegir:

```bash
npx @daycry/custom-agents                                  # menú interactivo
npx @daycry/custom-agents install                          # elige el runtime
npx @daycry/custom-agents install -p codex
npx @daycry/custom-agents install -p opencode
npx @daycry/custom-agents install -p claude-code,codex,opencode
npx @daycry/custom-agents install --all --scope user       # instalación global de cada runtime
npx @daycry/custom-agents install -p codex --dry-run       # el plan, sin escribir nada
npx @daycry/custom-agents status                           # qué hay instalado y dónde
npx @daycry/custom-agents uninstall -p opencode            # borra lo que instaló, y solo eso
```

**Si npm va por detrás.** El registro de npm puede tardar en recibir una versión: compruébalo con
`npm view @daycry/custom-agents version`. La [release de GitHub](https://github.com/daycry/custom-agents/releases)
trae el mismo paquete, y el instalador funciona igual desde ella:

```bash
npx --yes https://github.com/daycry/custom-agents/releases/download/v5.0.0/daycry-custom-agents-5.0.0.tgz install -p codex
npx --yes https://github.com/daycry/custom-agents/releases/download/v5.0.0/daycry-custom-agents-5.0.0.tgz install -p opencode
```

Para otra versión, cambia el número en las dos partes de la dirección.

Es idempotente, **fusiona** tu configuración JSON en vez de pisarla y deja un manifiesto con la
lista exacta de ficheros escritos, para que `uninstall` no toque nada más. Hay uno por modo, porque
en `project` los dos escriben en `<proyecto>/.claude`: `.custom-agents-install.plugin.json` (modo
plugin, el de por defecto) y `.custom-agents-install.json` (`--mode copy`). Requiere Node 18+ y no instala dependencias.

Al **actualizar** (volver a instalar con un bundle nuevo), lo que el manifiesto anterior registró como
propio y el bundle nuevo ya no trae —una skill o un comando retirados— se borra del disco y del
manifiesto, también en OpenCode y Codex. Solo se borra si conserva los bytes registrados: un fichero
que modificaste se conserva con un aviso (y sigue en el manifiesto) y lo que no está en el manifiesto
no se toca. Es el mismo criterio de `uninstall`.

Límites de seguridad: las CLI (`claude`, `codex`) se buscan solo en las entradas **absolutas** del
PATH, nunca en el directorio actual. Un JSON ilegible que el instalador tenga que fusionar detiene
ese proveedor sin reescribir el fichero. Toda escritura es atómica (temporal `0600` en el mismo
directorio, `fsync` y `rename`, con los permisos del original): si otro programa tiene el fichero
abierto y el reemplazo sigue bloqueado tras unos reintentos, el instalador **no lo toca** y se
detiene con un error que lo nombra; cierra ese programa y vuelve a ejecutarlo. En Windows, un
fichero con el atributo de solo lectura tampoco se toca: el error lo dice y da el remedio
(`attrib -R`). Antes de publicar
se comprueba que el fichero sigue siendo el que leyó: si lo editaste mientras tanto, la fusión se
repite sobre tu versión o se detiene sin pisarla; en `uninstall`, lo que no se pudo deshacer por esa
edición queda apuntado en el manifiesto y repetir `uninstall` lo termina (el manifiesto se borra
cuando no queda nada pendiente). `uninstall` aísla cada proveedor: un manifiesto no
verificable de uno no impide desinstalar los demás (el exit es 1). Los enlaces de tu disposición
(HOME, dotfiles como `~/.claude`, la propia `--dir`) se aceptan; un enlace en lo que crea o borra
el instalador se rechaza con `linked path segment not created by the installer`. Desde un clon se
copian los mismos ficheros que el paquete npm (sin `test_*.py` ni cachés). Si se escribe una ruta
absoluta en configuración de proyecto que se puede compartir (`--source` local sin CLI, Codex en
scope `project`), el resumen lo avisa.

**En Claude Code instala el plugin de verdad**, no copia el bundle: usa `claude plugin marketplace
add` + `claude plugin install` si tienes la CLI en el PATH y, si no, escribe el mismo registro que
ella (`plugins/installed_plugins.json` y `enabledPlugins`). Eso es lo que hace que haya hooks,
statusline y namespace `/custom-agents:`. En Codex habilita el plugin en tu `config.toml`, y en
OpenCode registra el adaptador de hooks en `opencode.json`. `uninstall -p opencode` retira esa
entrada de `plugins` si sigue intacta y conserva las tuyas (una entrada que cambiaste ya no es la
del instalador y se queda). Si actualizas desde una versión que escribía esa entrada sin apuntarla
y `plugins` solo contenía la nuestra, la lista se considera del instalador y desinstalar la retira
entera, como en una instalación limpia.

```bash
npx @daycry/custom-agents install -p claude-code --mode copy     # la instalación "de siempre": bundle en .claude/
npx @daycry/custom-agents install -p claude-code --source ./mi-clon   # marketplace desde una ruta local (desarrollo)
npx @daycry/custom-agents status                                 # ¿registrado de verdad? sí/no por runtime
```

`--mode copy` equivale a las **Vías 1 y 2** de abajo: te deja las piezas para leerlas, pero Claude
Code no lee `hooks/hooks.json` fuera de un plugin instalado, así que no hay hooks, ni statusline, ni
namespace. `CLAUDE_CONFIG_DIR` se respeta si lo tienes puesto.

**Qué funciona igual en cada runtime y qué degrada** (comandos, hooks, guardrails, statusline) está
en [`INTEROP.md`](INTEROP.md) — la tabla de degradación es de lectura obligatoria antes de dar por
supuesto que un hook o un guardrail está activo fuera de Claude Code.

---

## Vía 1 — Probar en un proyecto (rápido)

> **Esto equivale a `--mode copy`: no instala el plugin.** Copiar el bundle a un `.claude/` deja las
> piezas donde se leen (agentes, skills, kits), pero Claude Code solo lee `hooks/hooks.json` dentro
> de un plugin instalado: **sin hooks, sin statusline y sin namespace `/custom-agents:`**. Vale para
> desarrollar el propio bundle; para uso real, Vía 0 o Vía 3. `/doctor` lo marca ⚠️ en la fila «hooks
> registrados» y te da el comando.

Enlaza (o copia) el bundle como `.claude/` del proyecto a probar:

```bash
# symlink (recomendado para probar; refleja cambios del repo al instante)
ln -s "/ruta/al/repo/custom-agents" "/ruta/al/proyecto/.claude"

# o copia
cp -r "/ruta/al/repo/custom-agents/." "/ruta/al/proyecto/.claude/"
```

En Claude Code, dentro del proyecto: `/agents` para verlos e invócalos con `@analyst`, `@evaluator`, `@planner`, `@implementer`, `@qa`, `@nemesis` (o "usa el agente …"). Para el flujo completo, usa los comandos (`/setup`, `/pm-cycle`, `/dev-cycle`…).

---

## Vía 2 — Reuso personal en todos tus proyectos (`~/.claude/`)

> Misma advertencia que la Vía 1: es un `--mode copy` en tu carpeta de usuario, **sin hooks, sin
> statusline y sin namespace**. Si lo que quieres es tenerlo en todos tus proyectos con todo
> funcionando, `npx @daycry/custom-agents install -p claude-code --scope user` (Vía 0) o la Vía 3.

Copia el contenido a tu carpeta de usuario; queda disponible en **todos tus proyectos** (precedencia: si un proyecto define un agente con el mismo nombre, gana el del proyecto):

```bash
cp -r "/ruta/al/repo/custom-agents/agents/."      "$HOME/.claude/agents/"
cp -r "/ruta/al/repo/custom-agents/skills/."      "$HOME/.claude/skills/"
cp -r "/ruta/al/repo/custom-agents/agent-kits/."  "$HOME/.claude/agent-kits/"
```

El resolvedor de ruta encuentra los kits en `~/.claude/agent-kits/…` automáticamente.

---

## Vía 3 — Plugin + marketplace (recomendado, escalable y para el equipo)

El bundle ya incluye `.claude-plugin/plugin.json` y `.claude-plugin/marketplace.json`. Publica el repo en git (GitHub) y añádelo como marketplace. Dos formas según dónde trabajes:

**a) CLI de Claude Code (terminal).** Abre una terminal, lanza `claude` y, dentro de la sesión:

```
/plugin marketplace add daycry/custom-agents
/plugin install custom-agents@daycry
```

**b) Claude Desktop / Cowork (interfaz).** Menú **Customize** (barra lateral) → pestaña **Plugins**. En Cowork, abre antes la pestaña **Cowork**. En **Personal plugins**, botón **"+"** → **Add marketplace** → **Add from a repository** → pega la URL del repo (`https://github.com/daycry/custom-agents.git`). Después **Install** en el plugin `custom-agents`.

Tras instalar, los agentes quedan disponibles en **todos los proyectos** de la máquina.

> **Namespacing (por qué la Vía 3 es la preferente).** Instalado como plugin, Claude Code **prefija** automáticamente todo con el nombre del plugin: los agentes y commands se invocan como `custom-agents:evaluator`, `/custom-agents:dev-cycle`, etc. — como cualquier plugin bien empaquetado. Así **nunca chocan** con agentes/commands de otro plugin, aunque compartan nombre. En cambio, en las **Vías 1 y 2** (copiar el bundle a un `.claude/`) los nombres van "pelados" (`evaluator`, `/dev-cycle`) y **pueden colisionar** con otro `.claude/` que use el mismo nombre. El linter avisa de los nombres más genéricos (`setup`, `retro`, …) precisamente por esto. Regla práctica: para uso real y en equipo, **instala como plugin** (Vía 3); reserva las Vías 1/2 para desarrollo del propio bundle.

> **Dónde corre cada cosa.** Los **comandos `/plugin …` solo funcionan en una sesión de Claude Code** (terminal con `claude`), **no** en la caja de chat normal. Los **sub-agentes se ejecutan solo en Cowork** (en el chat normal aparecen en gris); las **skills** funcionan en chat web, Chat de Desktop y Cowork.

> **Caveat de rutas.** En Claude Code, `${CLAUDE_PLUGIN_ROOT}` no se expande dentro del markdown de agentes/skills. Por eso los agentes NO usan rutas fijas: resuelven su kit con `find` sobre `$PWD/.claude` y `$HOME/.claude` (el segundo cubre tanto `~/.claude/` como el caché de plugins `~/.claude/plugins/…`). Es la razón de que las tres vías funcionen sin tocar nada.

---

## Actualizar el plugin tras cambios en el repo

**Regla de oro:** Claude Code detecta actualizaciones **por número de versión**, no por commit. Si publicas cambios sin subir la versión, `update` no verá nada.

### Al publicar (autor del repo)
1. Escribe las notas del release en `CHANGELOG.md` (`## [Unreleased]`) y `CHANGELOG.es.md` (`## [Sin publicar]`) — **el script no inventa notas**: si están vacías, aborta.
2. Lanza el **release mecánico completo** (recomendado). En un solo paso, y sin tocar nada si algo falla antes de escribir:

   ```bash
   python scripts/release.py 1.5.1 --dry-run   # muestra el plan completo sin tocar nada
   python scripts/release.py 1.5.1             # release: changelog + checks + bump + chmod + commit + tag v1.5.1
   python scripts/release.py --check           # versiones coherentes Y sección [X.Y.Z] en ambos CHANGELOG
   ```

   Qué hace: (a) mueve el contenido de `[Unreleased]`/`[Sin publicar]` a `## [1.5.1] - <hoy>` en los **dos** CHANGELOG y añade el enlace `[1.5.1]: …/releases/tag/v1.5.1` (aborta si están vacíos, salvo `--allow-empty-notes`); (b) corre `scripts/lint_plugin.py` y `evals/check.py` y comprueba que cada `*.MANUAL-COPY` coincide con su copia en `.github/` (aborta si fallan; `--skip-checks` los salta); (c) sube la versión en los **tres** sitios donde vive (`plugin.json`, y en `marketplace.json` tanto `metadata.version` como la entrada del plugin); (d) corrige con `git update-index --chmod=+x` los `.sh` versionados que hayan llegado en modo `100644` (trampa habitual desde Windows) avisando; (e) `commit` `chore: release v1.5.1` + `tag v1.5.1`. `--no-git` deja solo los ficheros. Tests: `tests/test_release.py` (repo git temporal).

   Si prefieres a mano: edita esos **tres** campos al **mismo** número y mueve las notas en los dos CHANGELOG. Si las versiones no coinciden o no suben, el cliente no detecta la actualización (es el fallo más común).
3. `git push origin HEAD && git push origin vX.Y.Z`. El workflow `release.yml` crea la GitHub Release con las notas de esa sección del CHANGELOG y adjunta los ZIP del plugin y de skills portables, el tarball npm y el manual.

> Confirma antes de publicar con `python scripts/release.py --check` (versiones coherentes en ambos manifiestos y sección de la versión en ambos CHANGELOG).

### Publicar también el instalador en npm

En tags `v*`, `release.yml` empaqueta `@daycry/custom-agents` y adjunta el `.tgz` a la GitHub Release. El job de npm comprueba la versión del tarball contra el tag y envía esos mismos bytes a staging con `npm stage publish --access public --provenance`. Usa el secret `NPM_TOKEN` con permisos de staging. Si falta, el job avisa y omite npm. Si la versión ya está publicada, la comprobación de `dist.integrity` confirma que coincide con el tarball.

La versión queda disponible cuando un mantenedor revisa el artefacto en npm y lo aprueba con 2FA desde la pestaña **Staged Packages** o ejecutando `npm stage approve <stage-id>`. Requiere Node 22.14 o superior y npm 11.15 o superior para los comandos de staging. [Guía de staging de npm](https://docs.npmjs.com/staged-publishing/)

**Recuperar una release que omitió npm.** Configura `NPM_TOKEN` y abre **Actions → Release → Run workflow** en la rama por defecto del repositorio. Indica el `tag` de la GitHub Release publicada. La ejecución manual descarga su `.tgz` adjunto y verifica la atestación que emitió el workflow de release al construir ese tag. Si falta la atestación o no coincide con el tarball, la ejecución se detiene antes del staging. [Verificación de atestaciones con GitHub CLI](https://cli.github.com/manual/gh_attestation_verify)

Tras verificar la atestación, el paso de staging comprueba el paquete, la versión y la integridad. La procedencia de npm registra la ejecución manual y el artefacto queda pendiente de la aprobación habitual con 2FA.

**Respaldo manual.** Usa el tarball adjunto a la GitHub Release y verifica su integridad antes de publicarlo con una sesión interactiva y 2FA. Si la release todavía no trae un tarball, constrúyelo desde un checkout limpio del tag. Si ya lo descargaste, guarda el artefacto en `dist/` y omite la línea `npm pack`:

```bash
npm whoami --registry=https://registry.npmjs.org
node -e "require('node:fs').mkdirSync('dist',{recursive:true})"
npm pack --ignore-scripts --json --pack-destination ./dist
npm publish ./dist/daycry-custom-agents-X.Y.Z.tgz --access public --tag latest --registry=https://registry.npmjs.org
npm view @daycry/custom-agents@X.Y.Z version dist.integrity --json --registry=https://registry.npmjs.org
```

Este paquete declara contenido dual-use: la publicación directa exige sesión interactiva con 2FA. Automatización y OIDC requieren staging y promoción con 2FA. Consulta la [política específica de npm](https://docs.npmjs.com/policies/dual-use/).

Sustituye `X.Y.Z` por la versión exacta de `package.json`. Antes de publicar, ejecuta `python -m pytest tests/test_npm_payload.py -q`: prueba el tgz extraído, la proyección de modelos y los PDF enlazados. Compara `dist.integrity` con el valor del `npm pack` y verifica que `npm view @daycry/custom-agents dist-tags --json` anuncia la versión deseada como `latest`. `--version` o `--help` sobre ese tgz permiten una comprobación adicional sin instalar el plugin en perfiles reales.

Si `whoami` devuelve E401, renueva la sesión con `npm login --registry=https://registry.npmjs.org`. Completa la autenticación y cualquier comprobación de 2FA en npm; no guardes credenciales ni códigos en el repositorio. Un pack o dry-run correcto no acredita publicación. Si una versión ya existe, comprueba su integridad; no intentes sobrescribirla. Referencias: [npm publish](https://docs.npmjs.com/cli/v11/commands/npm-publish/) y [publicación de paquetes públicos con scope](https://docs.npmjs.com/creating-and-publishing-scoped-public-packages/).

### Al actualizar — CLI de Claude Code
En una sesión `claude`:

```
/plugin marketplace update daycry
/plugin update custom-agents@daycry
/reload-plugins
```

### Al actualizar — Claude Desktop / Cowork (interfaz)
**Customize → Plugins**, localiza el marketplace `daycry` y abre su menú (**⋯**).

- Si el botón **Update / Actualizar** está activo, úsalo.
- **Si el botón de actualizar aparece deshabilitado** (caso conocido): **quita el marketplace y vuelve a añadirlo** — menú **⋯ → Remove**, luego **"+" → Add marketplace → Add from a repository** con la URL del repo. Eso re-sincroniza la última versión. Reinstala el plugin si hiciera falta.

### Si sigue mostrando la versión antigua (caché)
El caché vive en `~/.claude/plugins/cache/` (una carpeta por versión). Reinstala:

```
/plugin uninstall custom-agents@daycry
/plugin install custom-agents@daycry
```

o, opción nuclear, borra el caché y reinstala:

```
rm -rf ~/.claude/plugins/cache/
```

---

## Usar las skills fuera de Claude Code (paquete portable)

Las **skills** son markdown + Python y no dependen del runtime de Claude Code; los agentes, comandos, hooks y la statusline sí. Por eso el repo exporta un **paquete portable «solo skills»** (multi-entorno, sin runtime propio) que puedes usar en **Codex, GitHub Copilot, Cursor, Jules** o cualquier herramienta que lea [`AGENTS.md`](https://agents.md) o reglas de Cursor:

```bash
python3 scripts/export-skills.py --out dist/portable --format all   # claude | agents-md | cursor | all
python3 scripts/export-skills.py --check dist/portable              # valida el paquete (referencias, hash, sin `find` colgando)
```

Cada Release de GitHub adjunta el mismo paquete como `custom-agents-skills-portable-<versión>.zip` (junto al zip del plugin), así que no necesitas clonar el repo.

| Formato | Qué genera | Cómo se usa |
|---|---|---|
| `claude` | `skills/` + `agent-kits/shared/` (solo los fragmentos citados) + `README.md` | copia `skills/*` a `.claude/skills/` y `agent-kits/shared/` a `.claude/agent-kits/shared/` de un proyecto sin el plugin |
| `agents-md` | + `AGENTS.md` raíz con el índice compacto de skills («lee `skills/<n>/SKILL.md` cuando aplique») | Codex, Copilot, Jules… leen `AGENTS.md` de la raíz del repo (markdown plano, sin frontmatter) |
| `cursor` | + `.cursor/rules/custom-agents-skills.mdc` (frontmatter `description` + `alwaysApply: false` → regla *Agent-Selected*) | Cursor la adjunta cuando la petición casa con la descripción |

**Qué viaja y qué no** lo documenta el `README.md` del paquete (ES+EN, tabla «qué viaja / qué no / por qué», hash sha256 del contenido). No viajan: `agents/`, `commands/`, `hooks/`, `statusline/`, los kits privados y las skills que son punteros a piezas que no viajan (`quick-implement`). **Rutas:** en la copia, el `find` sobre `$PWD/.claude` y `$HOME/.claude` se reescribe a `find "${PORTABLE_ROOT:-.}"` — ejecuta desde la carpeta que contiene `skills/` y `agent-kits/shared/` o exporta `PORTABLE_ROOT`; una skill que cite algo que no viajó degrada con aviso, nunca bloquea. El paquete es determinista (misma entrada → mismo árbol y mismo hash) y `tests/test_export_skills.py` lo cubre.

---

## Conector de Atlassian (Jira & Confluence) — para `confluence-publish` (y su modo pull) y `jira-sync`

El mismo **conector oficial de Atlassian (Rovo MCP)** da servicio a tres integraciones, **todas
opt-in** e independientes: **Confluence** (`confluence-publish` sube `docs/` y, en su modo pull, los
baja) y **Jira** (`jira-sync` vuelca el plan a issues, imputa horas y marca *Done*; `/roadmap-live`
lee el estado en vivo). Un alta única del conector cubre las tres. Comportamientos verificados del
conector en [`atlassian-connector-notes.md`](atlassian-connector-notes.md).

La skill `confluence-publish` publica/espeja la documentación de `docs/` en Confluence, y los
agentes `planner`, `evaluator`, `qa` y `documenter` la invocan al escribir en `docs/` (paso "Sincronizar con
Confluence"). Es **opcional (opt-in)**: la primera vez la skill pregunta si quieres sincronizar
con Confluence; si dices que **no**, lo recuerda (`"enabled": false` en `.claude/confluence.json`)
y no vuelve a preguntar ni sincroniza. Si dices que **sí**, se conecta y se ejecuta el asistente.
Todo va por el **conector oficial de Atlassian (Rovo MCP)** — no hay integración propia. Si vas a
usar la sincronización, da de alta el conector **una vez** por entorno:

- **Claude Desktop / Cowork (UI):** menú **Customize → Connectors** (o **Conectores**) → añade
  **Atlassian (Jira & Confluence)** y completa el login OAuth. Es lo que se usa en la app.
- **Claude Code CLI (terminal):** registra el MCP remoto y autentícate:
  ```bash
  claude mcp add --transport http atlassian https://mcp.atlassian.com/v1/mcp
  # luego, dentro de una sesión `claude`, sigue el flujo OAuth que aparezca
  ```
- **Extensión de VS Code:** usa la misma configuración MCP de Claude Code (el `claude mcp add`
  anterior sirve; la extensión comparte los servidores MCP del CLI).

Comportamiento por entorno:

- **Cowork / escritorio:** el paso de "elegir dónde publicar" abre un **navegador de árbol
  interactivo** (artefacto) que expande páginas en vivo.
- **CLI / VS Code:** no hay host de artefactos, así que ese paso es **conversacional**
  (la skill lista espacios y páginas por texto y eliges por número). El resto —crear/actualizar
  páginas y la sincronización de los agentes— es **idéntico** en los tres entornos.

Notas:

- La primera vez, la skill te guía para elegir espacio y anclaje (raíz o bajo una página) y
  guarda la decisión en `.claude/confluence.json` del proyecto; después es automático.
- **Detección de cambios sin git:** la skill mantiene un manifiesto `.claude/confluence-state.json`
  (hash de contenido + `pageId` por documento) y publica solo lo que cambió (crear/actualizar/
  marcar obsoleto). Es idempotente e independiente de commits o fechas.
- **Hook opcional (disparador):** el plugin incluye un hook `PostToolUse` (`hooks/hooks.json`) que,
  al editar ficheros bajo `docs/`, deja una marca `.claude/.confluence-pending`; no publica nada.
  La sincronización real la hace la skill (respetando el opt-in). Los hooks de un plugin se activan
  al instalarlo; tras cambios en `hooks/` hace falta `/reload-plugins`.
- **Nunca** se sincroniza `docs/security-scan/**` (datos sensibles de `nemesis`).
- El conector Atlassian **no** permite borrar páginas: al eliminar un `.md`, la página se marca
  como obsoleta y se lista para borrado manual.

---

## Notas específicas de `nemesis`

- El pentest activo SOLO opera contra hosts locales/privados (guardrail `lib-guardrail.sh`). No apunta a terceros.
- La primera vez comprueba su toolkit y PIDE PERMISO antes de instalar lo que falte (binarios en `~/.claude/security-tools/`, fuera del repo).
- Informes en `docs/security-scan/<fecha>/index.html` del proyecto auditado. Esa subruta va en el `.gitignore` del proyecto (los hallazgos son sensibles); el resto de `docs/` sí se versiona.
- Requisitos por máquina: git, curl y python o php. El instalador resuelve el resto.

---

## Memoria técnica del proyecto (`docs/knowledge/`)

En un proyecto recién instalado, `docs/knowledge/` **todavía no existe** — nace vacía y se puebla
con el tiempo, a medida que `planner`/`implementer` cruzan el umbral de una decisión de diseño,
`debug-root-cause`/`qa` registran una trampa comprobada, y `/retro` cierra iniciativas con
aprendizajes técnicos. No hay que crearla a mano ni esperar contenido desde el primer día: ver
regla 10 de [`CONVENTIONS.md`](CONVENTIONS.md). Las carpetas `gotchas/` y `lessons/` (una entrada
por fichero, igual que `adr/`) nacen **directas** en el primer registro — sin los ficheros stub
`gotchas.md`/`LESSONS.md` que sí existen en este repo (arrastrados desde antes del split
`docs/knowledge/adr/ADR-006-*`, porque la escritura remota no puede borrarlos del disco de quien
ya los tenía).

**Lo que el plugin captura de cada sesión — y cómo apagarlo (`memory-retrieval`).** Con el plugin cargado
y rastro suyo en el proyecto (`docs/roadmap/`, `docs/knowledge/` o `.claude/dev.json`), el hook
`UserPromptSubmit` **no guarda el texto de tus turnos**: lo redacta (claves con prefijo conocido, JWT, PEM,
`token=…`), extrae en memoria sus `decisiones`/`pendientes` y en `.claude/session-prompts-<session_id>.log`
deja solo eso, el contador de turnos y la marca de actividad: no versionado (el propio hook siembra
`.claude/.gitignore`), `0600` y purga a 30 días. La entrada del journal (`docs/knowledge/journal/`, que **sí
se versiona**) se escribe con ese estado y, una vez escrita, lo retira; su resumen es determinista (la
iniciativa y lo extraído), nunca un turno tuyo. Los logs de versiones anteriores, que sí guardaban el texto, se
convierten (con identificadores aleatorios, nunca derivados del texto) al arrancar la siguiente sesión, o antes
de escribir la entrada de esa sesión. Controles: `<private>` en cualquier parte de un turno
lo deja fuera de todo; `.claude/dev.json` `{"sesion": {"captura": false}}` apaga la captura (los logs se siguen
convirtiendo y purgando); `"journal": false` (o `{"activo": false}`) apaga todo el journal y **borra** los logs
de captura, heredados incluidos, en el siguiente turno o arranque (apagarlo no es una pausa: las sesiones que aún no tienen entrada pierden su estado); `{"sesion": {"resumen": true}}` activa el resumen por IA
(`claude -p --bare`, requiere `ANTHROPIC_API_KEY`; apagado por defecto). **Doctrina del plugin:** el
`evaluator` estima desde el primer día con las 9 lecciones de calibración que viajan en
`agent-kits/evaluator/assets/doctrina/` (`knowledge-find.py --doctrina`); nada se copia a tu
`docs/knowledge/`. **Cierre de iniciativa:** `/dev-cycle` no declara una iniciativa cerrada sin su `/retro`
(`retro-gate.py`: `retro.md` + fila en `CALIBRATION.md`). Regla 10 de [`CONVENTIONS.md`](CONVENTIONS.md).

---

## Observabilidad y monitores de sesión

El plugin mide el **coste** (tokens/€/horas por artefacto y tarea — `usage-meter`); para ver la
**actividad de sesión en vivo** (herramientas, subagentes, kanban) puedes instalar al lado un
monitor externo como Claude-Code-Agent-Monitor: los hooks de ambos conviven sin interferirse.
Detalle y chuleta de "dónde mirar cada cosa": [`observability.md`](observability.md).


### Propiedad, recuperación y revisión npm

Consulta la [guía de seguridad y recuperación](guides/audit-remediation.md): inventarios firmados, conciliación de instalaciones antiguas, declaración de doble uso, publicación con 2FA y apelaciones de npm. Empaquetar no acredita aprobación del registro.
