// providers.mjs — QUÉ instala cada proveedor y DÓNDE. Datos y planes puros: ni una escritura,
// ni una lectura de disco fuera de `detect()` y de la detección de CLIs en el `PATH`. Así el plan
// se puede imprimir (`--dry-run`), comparar y testear sin tocar nada.
//
// Un plan es una lista de pasos:
//   { type: "copy",  from, to }      copia un fichero o un árbol (recursivo)
//   { type: "write", to, content }   escribe un fichero generado por el instalador
//   { type: "merge", to, merge }     fusiona claves en un JSON del usuario SIN pisar lo suyo
//   { type: "exec",  cmd, args }     ejecuta la CLI oficial del runtime (la vía que él bendice)
//   { type: "json-set", to, set }    pone EXACTAMENTE unas claves en un JSON del usuario
//                                    (a diferencia de `merge`, SÍ las sobrescribe; el manifiesto
//                                    apunta cuáles para poder quitarlas al desinstalar; con
//                                    `arrayEntry`, cada valor es UNA entrada que se añade a la
//                                    lista del usuario y desinstalar quita solo esa entrada)
//   { type: "toml-set", to, tabla, clave, valor }   pone una clave en una tabla de un TOML,
//                                    sin reescribir ninguna otra línea del fichero
//   { type: "retire", to, sha256, config } retira un artefacto conocido sin cambios locales
//
// Además, cada proveedor declara con `registro(scope, dir)` DÓNDE mira uno si quiere saber si el
// runtime tiene el plugin dado de alta de verdad. Son descriptores (fichero + qué buscar), no
// lecturas: quien lee es `install.mjs` (`status`). Copiar ficheros nunca bastó para estar
// «instalado» — mirar solo que existan es lo que daba el falso positivo de `/doctor`.
//
// El porqué de cada ruta está en `docs/INTEROP.md`; aquí solo vive la ruta.

import { existsSync, lstatSync, statSync, accessSync, readFileSync, constants as fsConstants } from "node:fs"
import { homedir } from "node:os"
import { join, resolve, win32, posix } from "node:path"

// El bundle de Claude Code es el repo entero salvo lo que solo sirve para desarrollarlo.
export const PAYLOAD_CLAUDE = [
  "agents", "commands", "skills", "agent-kits", "hooks", "statusline", ".claude-plugin",
]
// Lo que necesita un runtime que NO lee `agents/` ni `commands/` en markdown de Claude Code:
// las skills (formato común), los kits (los resuelve el `find`) y los hooks (scripts de shell).
export const PAYLOAD_COMUN = ["skills", "agent-kits", "hooks"]

/** Nombres fijados por `.claude-plugin/marketplace.json` y `.claude-plugin/plugin.json`. */
export const MKT = "daycry"
export const PLUGIN = "custom-agents"
export const PLUGIN_ID = `${PLUGIN}@${MKT}`
/** Fuente por defecto del marketplace: el repo público (la misma que la vía nativa). */
export const FUENTE_DEFECTO = "daycry/custom-agents"
/** Primera versión de Codex con `codex plugin marketplace add` (la que exige también claude-mem). */
export const CODEX_MIN = "0.128.0"
/** Native add/cache isolation contract verified against Codex 0.161.0. */
export const CODEX_NATIVE_MIN = "0.161.0"

// El HOME se lee EN CADA LLAMADA, nunca al importar: los tests inyectan uno temporal por `env` y
// el instalador tiene que verlo (antes se congelaba en una constante de módulo).
const home = () => homedir()

/** Config de Claude Code: `~/.claude` salvo que `CLAUDE_CONFIG_DIR` diga otra cosa (la respeta en todo). */
export const claudeConfigDir = () => process.env.CLAUDE_CONFIG_DIR || join(home(), ".claude")

/**
 * Niveles de ajustes de Claude Code, del que MÁS manda al que menos
 * (`settings#settings-precedence`: «Managed > command line > Project local > Shared project >
 * User»). `enabledPlugins` se puede escribir en cualquiera de ellos
 * (`settings-reference#enabledplugins`: «Scope: Any file»), así que `status` los lee todos y
 * resuelve por precedencia, igual que `estado_plugin()` en `agent-kits/shared/doctor.py`. La línea
 * de comandos no deja rastro en disco: no se puede diagnosticar y no está en la lista.
 */
export const PRECEDENCIA_SETTINGS = ["managed", "local", "project", "user"]

/**
 * `managed-settings.json` de la plataforma (ajustes impuestos por la organización), o `null` si el
 * sistema no es ninguno de los tres documentados. Rutas de `settings#settings-files`.
 */
export function managedSettings() {
  if (process.platform === "darwin") return "/Library/Application Support/ClaudeCode/managed-settings.json"
  if (process.platform === "win32") {
    return join(process.env.PROGRAMDATA || "C:\\ProgramData", "ClaudeCode", "managed-settings.json")
  }
  return "/etc/claude-code/managed-settings.json"
}

/** Config de Codex: `~/.codex` salvo que `CODEX_HOME` diga otra cosa (lo mismo que lee `/doctor`). */
export const codexHome = () => process.env.CODEX_HOME || join(home(), ".codex")

/** Directorio de configuración global de cada runtime (el de OpenCode NO es `~/.opencode`). */
export const GLOBAL_DIR = {
  get "claude-code"() { return claudeConfigDir() },
  get codex() { return codexHome() },
  get opencode() { return join(home(), ".config", "opencode") },
}

/** Nombre del fichero-manifiesto que deja el instalador para poder desinstalar con precisión. */
export const MANIFEST = ".custom-agents-install.json"
/**
 * Claude Code puede estar instalado de DOS maneras a la vez en el mismo scope (el bundle copiado
 * en `.claude/` de un instalador anterior y el plugin registrado), y en scope `project` las dos
 * escriben en la MISMA carpeta. Con un solo nombre de manifiesto la segunda instalación pisaba el
 * inventario de la primera y dejaba sus ficheros huérfanos: cada modo tiene el suyo.
 */
export const MANIFEST_PLUGIN = ".custom-agents-install.plugin.json"
/** Los dos nombres de manifiesto posibles (lo que `status`/`uninstall` tienen que mirar). */
export const MANIFIESTOS = [MANIFEST, MANIFEST_PLUGIN]

/**
 * Extensiones que este instalador sabe ARRANCAR de verdad: `.exe`/`.com` directas y `.cmd`/`.bat`
 * a través de `cmd.exe` (ver `correr()`). El PATHEXT de Windows 11 trae además `.VBS`, `.JS`,
 * `.WSF`, `.MSC`… que `correr()` NO lanza: darlas por buenas daba `spawnSync … EFTYPE` y abortaba
 * el proveedor en vez de caer al respaldo. Cualquier otra extensión es `no-ejecutable`.
 *
 * `npm i -g` deja en la misma carpeta dos ficheros con el mismo nombre: un shim POSIX SIN
 * extensión (para Git Bash) y un `.cmd` (para Windows). `where.exe` devuelve los dos y el shim
 * suele salir primero: coger ese daba `ENOENT` (o «versión desconocida») teniendo la CLI delante.
 */
const PATHEXT_DEFECTO = ".COM;.EXE;.BAT;.CMD"
const ARRANCABLES = [".EXE", ".COM", ".CMD", ".BAT"]

/**
 * Orden en el que se prueban las extensiones: el de PATHEXT, que es el que sigue el intérprete de
 * comandos (por defecto `.COM;.EXE;.BAT;.CMD`, así que un `claude.exe` gana a un `claude.cmd`).
 * Un orden fijo propio hacía que el instalador ejecutara un lanzador DISTINTO del que usa el
 * usuario cuando conviven el instalador nativo (`.exe`) y los shims de npm (`.cmd`).
 */
function preferencia() {
  const ext = (process.env.PATHEXT || PATHEXT_DEFECTO).split(";")
    .map((e) => e.trim().toUpperCase()).filter(Boolean)
  const orden = ext.filter((e) => ARRANCABLES.includes(e))
  return orden.length ? orden : PATHEXT_DEFECTO.split(";").filter((e) => ARRANCABLES.includes(e))
}

/**
 * De TODOS los resultados de `where.exe`, el que Node puede ejecutar de verdad. Pura, para poder
 * probar el layout de npm (shim sin extensión primero, `.cmd` después) sin un PATH de verdad.
 * `ejecutable: false` significa «lo hay, pero no lo puedo lanzar»: hay que degradar, no reventar.
 */
export function elegirEjecutable(candidatos, plataforma = process.platform) {
  const lista = (candidatos || []).map((s) => String(s).trim()).filter(Boolean)
  if (!lista.length) return { ruta: null, ejecutable: false }
  if (plataforma !== "win32") return { ruta: lista[0], ejecutable: true }
  for (const ext of preferencia()) {
    const hit = lista.find((c) => c.toUpperCase().endsWith(ext))
    if (hit) return { ruta: hit, ejecutable: true }
  }
  return { ruta: lista[0], ejecutable: false }
}

/**
 * Candidatos de `cmd` en el PATH, en orden, recorriéndolo A MANO (auditoría H-4). `where.exe`
 * busca primero en el directorio ACTUAL: un `claude.cmd` plantado en un repo no confiable se
 * ejecutaba al instalar o desinstalar desde él. Las entradas vacías o relativas (`.`, `bin`,
 * `C:bin`) también dependen del cwd y se ignoran, como hace `hooks/run-hook.mjs`.
 */
export function buscarEnPath(cmd, { ruta = process.env.PATH ?? process.env.Path ?? "",
  plataforma = process.platform, pathext = process.env.PATHEXT || PATHEXT_DEFECTO } = {}) {
  const win = plataforma === "win32"
  const exts = win ? ["", ...String(pathext).split(";").map((e) => e.trim()).filter(Boolean)] : [""]
  const out = []
  for (const entrada of String(ruta).split(win ? ";" : ":")) {
    // Solo Windows admite comillas y espacios alrededor de la entrada; fuera forman parte del nombre.
    const dir = win ? entrada.trim().replace(/^"(.*)"$/, "$1") : entrada
    const absoluta = win ? /^(?:[A-Za-z]:[\\/]|[\\/]{2})/.test(dir) && win32.isAbsolute(dir) : posix.isAbsolute(dir)
    if (!dir || !absoluta) continue
    for (const ext of exts) {
      const candidato = (win ? win32 : posix).join(dir, cmd + ext)
      try {
        if (!statSync(candidato).isFile()) continue
        if (!win) accessSync(candidato, fsConstants.X_OK)
        out.push(candidato)
      } catch { /* no existe o no es ejecutable */ }
    }
  }
  return out
}

function dondeEsta(cmd) {
  return buscarEnPath(cmd)
}

/**
 * Estado de una CLI del PATH: `"si"` (se puede ejecutar), `"no"` (no está) o `"no-ejecutable"`
 * (está, pero solo como shim que Node no arranca → se degrada al respaldo diciéndolo).
 */
export function estadoCli(cmd) {
  const { ruta, ejecutable } = elegirEjecutable(dondeEsta(cmd))
  return !ruta ? "no" : ejecutable ? "si" : "no-ejecutable"
}

/** Ruta REAL y ejecutable de un comando del PATH, o `null` (incluido el shim no lanzable). */
export function rutaDe(cmd) {
  const { ruta, ejecutable } = elegirEjecutable(dondeEsta(cmd))
  return ejecutable ? ruta : null
}

/**
 * El Python que se ha pedido: una ruta se usa tal cual y un nombre se busca en el PATH. El alias de la Microsoft
 * Store no admite `stat`, pero se puede ejecutar: vale si no hay otro.
 */
export function rutaDePython(nombre) {
  if (/[\\/]/.test(nombre)) return nombre
  const ruta = rutaDe(nombre)
  if (ruta || process.platform !== "win32" || !process.env.LOCALAPPDATA) return ruta
  const alias = join(process.env.LOCALAPPDATA, "Microsoft", "WindowsApps", `${nombre}.exe`)
  try { return lstatSync(alias) && alias } catch { return null }
}

/** ¿Está este comando en el PATH Y se puede ejecutar desde Node? */
export const enPath = (cmd) => Boolean(rutaDe(cmd))

/**
 * Cómo se declara la fuente de un marketplace en el registro de Claude Code. Las dos formas están
 * tomadas de un `~/.claude` real: `github` + `repo` para `owner/repo`, `directory` + `path` para
 * una ruta local (que es lo que escribe `claude plugin marketplace add <ruta>`).
 *
 * `owner/repo` SOLO si además de casar el patrón no puede ser una ruta: `./mi-clon` y `../x` casan
 * con `[\w.-]+/[\w.-]+` y se escribían como `repo: "./mi-clon"` — irresoluble, y es justo el
 * ejemplo del `--help`. Una ruta se resuelve a ABSOLUTA: el registro lo lee Claude Code desde
 * cualquier directorio, no desde aquel en el que se ejecutó el instalador.
 */
export function clasificarFuente(fuente) {
  const s = String(fuente || "")
  const pareceRuta = /^[.~]/.test(s) || /^[/\\]/.test(s) || /^[A-Za-z]:([/\\]|$)/.test(s)
  let existe = false
  try { existe = existsSync(s) && statSync(s).isDirectory() } catch { existe = false }
  const esRepo = /^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(s) && !pareceRuta && !existe
  return esRepo ? { source: "github", repo: s } : { source: "directory", path: resolve(s) }
}
const fuenteRegistro = clasificarFuente

// --------------------------------------------------------------------------- Claude Code

// Dos modos, y el bueno es el de por defecto:
//   · `plugin` (defecto) — Claude Code se entera de verdad: hooks, statusline, namespace
//     `/custom-agents:` y actualizaciones. Vía oficial (`claude plugin …`) si la CLI está en el
//     PATH; si no, se escribe el mismo registro que escribe ella.
//   · `copy` — el bundle copiado a `.claude/` (vías 1 y 2 de `docs/INSTALL.md`). Sirve para leer
//     las piezas, pero Claude Code NO lee `hooks/hooks.json` fuera de un plugin instalado.
function planClaude(o) {
  const { dir, dest, scope, version } = o
  const modo = o.modo || "plugin"

  if (modo === "copy") {
    const pasos = PAYLOAD_CLAUDE.map((p) => ({ type: "copy", from: p, to: join(dest, p) }))
    pasos[0].aviso = "bundle copiado: hooks y statusline NO se registran y no hay namespace "
      + "`/custom-agents:` (Claude Code solo lee `hooks/hooks.json` dentro de un plugin instalado) "
      + "— quita `--mode copy` para instalarlo como plugin"
    return pasos
  }

  const fuente = o.source || FUENTE_DEFECTO
  // Tres estados, no dos: `claude` puede estar en el PATH y aun así no ser lanzable desde Node
  // (shim de npm sin extensión en Windows). Ese caso NO es «hay CLI»: es respaldo, y se dice.
  const cli = o.cli?.claude === undefined
    ? estadoCli("claude")
    : (o.cli.claude === true ? "si" : o.cli.claude === false ? "no" : String(o.cli.claude))
  if (cli === "si") {
    return [
      {
        type: "exec",
        cmd: "claude",
        args: ["plugin", "marketplace", "add", fuente, "--scope", scope],
        // `cwd`: la CLI de Claude Code toma el proyecto del DIRECTORIO DE TRABAJO, no de ningun
        // argumento. Sin esto, `--scope project` daba de alta el cwd del instalador (el repo desde
        // el que se lanza `npx`) en vez de `--dir`: el instalador decia «2 pasos aplicados» y acto
        // seguido `status` decia «registrado: no», porque el `projectPath` grabado era otra carpeta.
        cwd: dir,
        // Si ya estaba declarado, `add` falla y da igual: se sigue con el marketplace existente.
        siFalla: "aviso",
      },
      {
        type: "exec",
        cmd: "claude",
        args: ["plugin", "install", PLUGIN_ID, "--scope", scope, "--yes"],
        cwd: dir,
        siFalla: "error",
        deshacer: ["claude", "plugin", "uninstall", PLUGIN_ID, "--scope", scope],
      },
    ]
  }

  // Respaldo sin CLI: escribir el registro que Claude Code lee al arrancar. El formato está
  // verificado contra un `~/.claude` real (y es el mismo que escribe claude-mem); al ser formato
  // interno, la vía preferida sigue siendo la CLI — ver `docs/INTEROP.md`.
  const cfg = claudeConfigDir()
  const mkt = join(cfg, "plugins", "marketplaces", MKT)
  const cache = join(cfg, "plugins", "cache", MKT, PLUGIN, version)
  const paquete = [...PAYLOAD_CLAUDE, "package.json"]
  const ahora = new Date().toISOString()
  const origen = fuenteRegistro(fuente)
  const ajustes = scope === "user" ? join(cfg, "settings.json") : join(dir, ".claude", "settings.json")
  const enSettings = { [`enabledPlugins.${PLUGIN_ID}`]: true }
  if (scope === "project") enSettings[`extraKnownMarketplaces.${MKT}`] = { source: origen }
  const avisoAjustes = scope === "project" && origen.source === "directory"
    ? `guarda la ruta absoluta del marketplace local (${origen.path}) en la config compartida del proyecto: `
      + "no la subas a git tal cual, o usa `--source owner/repo`"
    : undefined

  const copias = [
    ...paquete.map((p) => ({ type: "copy", from: p, to: join(mkt, p), sharedCacheRoot: mkt })),
    ...paquete.map((p) => ({ type: "copy", from: p, to: join(cache, p), sharedCacheRoot: cache })),
  ]
  copias[0].aviso = (cli === "no-ejecutable"
    ? "`claude` encontrado pero no ejecutable desde Node (shim de npm sin extensión, `.ps1`, `.vbs`…): "
      + "uso el registro directo, "
    : "sin `claude` en el PATH: registro ")
    + "escrito en " + join(cfg, "plugins") + " (formato interno de Claude Code)"

  return [
    ...copias,
    {
      type: "json-set",
      to: join(cfg, "plugins", "known_marketplaces.json"),
      set: { [MKT]: { source: origen, installLocation: mkt, lastUpdated: ahora, autoUpdate: true } },
      volatiles: ["lastUpdated"],
      sharedRegistration: true,  // Native marketplace registration is user-shared and retained.
    },
    {
      type: "json-set",
      scopedPlugin: true,
      to: join(cfg, "plugins", "installed_plugins.json"),
      set: {
        version: 2,
        // `projectPath` en scope `project`: sin él una entrada no se puede atribuir a NINGUNA
        // carpeta, y `status` / `/doctor` tendrían que darla por buena en todas (el falso positivo).
        [`plugins.${PLUGIN_ID}`]: [
          scope === "project"
            ? { scope, projectPath: resolve(dir), installPath: cache, version, installedAt: ahora, lastUpdated: ahora }
            : { scope, installPath: cache, version, installedAt: ahora, lastUpdated: ahora },
        ],
      },
      volatiles: ["installedAt", "lastUpdated"],
      // `version` es del fichero, no nuestra: se pone si falta, pero desinstalar no la quita.
      noQuitar: ["version"],
    },
    { type: "json-set", to: ajustes, set: enSettings, ...(avisoAjustes ? { aviso: avisoAjustes } : {}) },
  ]
}

const claudeCode = {
  id: "claude-code",
  label: "Claude Code",
  blurb: "plugin nativo — agentes, comandos, skills, hooks y statusline",
  detect: () => existsSync(GLOBAL_DIR["claude-code"]),
  hint: ({ modo }) => (modo === "copy"
    ? "Bundle copiado: sin hooks, sin statusline y sin namespace `/custom-agents:`. "
      + "Quita `--mode copy` para instalarlo como plugin."
    : "Compruébalo con `claude plugin list`: tiene que aparecer `" + PLUGIN_ID + "`."),
  plan: planClaude,
  destino: (scope, dir, modo = "plugin") => (modo === "copy"
    ? (scope === "user" ? GLOBAL_DIR["claude-code"] : join(dir, ".claude"))
    : (scope === "user" ? join(claudeConfigDir(), "plugins") : join(dir, ".claude"))),
  // En scope `project` los dos modos escriben en `<dir>/.claude`: sin un nombre por modo, instalar
  // como plugin encima de un `--mode copy` anterior (la ruta de actualización de todo el mundo)
  // pisaba el inventario del copy y dejaba sus 222 ficheros huérfanos.
  manifiesto: (modo = "plugin") => (modo === "copy" ? MANIFEST : MANIFEST_PLUGIN),
  // Los sitios que Claude Code lee para saber que el plugin existe. Con `--mode copy` no se
  // escribe ninguno: por eso `status` dirá «registrado: no» aunque haya 222 ficheros en su sitio.
  //
  // `installed_plugins.json` es común a los dos scopes —la CLI oficial también lo escribe cuando
  // instalas con `--scope project`—, así que se mira en los dos, filtrando por el `scope` y el
  // `projectPath` que trae cada entrada: un alta de OTRO proyecto no registra esta carpeta. Es el
  // mismo criterio que `estado_plugin()` en `agent-kits/shared/doctor.py`.
  //
  // `enabledPlugins` se mira en los CUATRO ficheros de la pila (`PRECEDENCIA_SETTINGS`), no solo
  // en el del scope: `.claude/settings.local.json` es donde escribe `claude plugin disable --scope
  // local` y manda sobre el compartido del proyecto, así que leer solo `settings.json` daba
  // «registrado: sí» con el plugin apagado. El `managed-settings.json` de la plataforma manda
  // sobre todo; si el sistema no lo tiene, el descriptor simplemente no encuentra fichero.
  registro: (scope, dir) => [
    scope === "user"
      ? { fichero: join(claudeConfigDir(), "plugins", "installed_plugins.json"),
          tipo: "json-instalados", ruta: "plugins", clave: PLUGIN_ID, scope: "user" }
      : { fichero: join(claudeConfigDir(), "plugins", "installed_plugins.json"),
          tipo: "json-instalados", ruta: "plugins", clave: PLUGIN_ID, scope: "project", proyecto: resolve(dir) },
    { fichero: join(claudeConfigDir(), "settings.json"),
      tipo: "json-prefijo", ruta: "enabledPlugins", clave: PLUGIN_ID, nivel: "user" },
    { fichero: join(dir, ".claude", "settings.json"),
      tipo: "json-prefijo", ruta: "enabledPlugins", clave: PLUGIN_ID, nivel: "project" },
    { fichero: join(dir, ".claude", "settings.local.json"),
      tipo: "json-prefijo", ruta: "enabledPlugins", clave: PLUGIN_ID, nivel: "local" },
    { fichero: managedSettings(),
      tipo: "json-prefijo", ruta: "enabledPlugins", clave: PLUGIN_ID, nivel: "managed" },
  ],
  restart: ({ modo }) => (modo === "copy"
    ? "Reinicia Claude Code (lee `.claude/` al arrancar)."
    : "Reinicia Claude Code (o `/reload-plugins`) para cargar el plugin."),
}

// --------------------------------------------------------------------------- Codex

const codex = {
  id: "codex",
  label: "Codex",
  blurb: "plugin + agentes `.toml` + adaptadores nativos de comandos",
  detect: () => existsSync(GLOBAL_DIR.codex),
  hint: "Comprueba la caché nativa con `codex plugin list --marketplace daycry --available --json`.",
  // En Codex el plugin vive en su propia carpeta y el marketplace lo declara. Los agentes son
  // TOML en `agents/`; los adaptadores de comandos viajan dentro del plugin como skills.
  plan({ root, dir, scope, version }) {
    const base = scope === "user" ? GLOBAL_DIR.codex : join(dir, ".codex")
    const plugin = join(base, "plugins", "custom-agents")
    const mktRoot = scope === "user" ? join(home(), ".agents") : join(dir, ".agents")
    const config = join(base, "config.toml")
    const pasos = [
      ...PAYLOAD_COMUN.map((p) => ({ type: "copy", from: p, to: join(plugin, p) })),
      { type: "copy", from: ".codex-plugin", to: join(plugin, ".codex-plugin") },
      { type: "copy", from: "interop/codex/hooks.json", to: join(plugin, "interop", "codex", "hooks.json") },
      { type: "copy", from: "interop/codex/command-skills", to: join(plugin, "interop", "codex", "command-skills") },
      { type: "copy", from: "interop/codex/agents", to: join(base, "agents"),
        nativeAgents: {runtime:"codex", scope, projectDir:dir, base, agentDirs:[join(GLOBAL_DIR.codex,'agents')], configs:[config, join(GLOBAL_DIR.codex,"config.toml")]} },
      {
        type: "merge",
        to: join(mktRoot, "plugins", "marketplace.json"),
        merge: marketplaceCodex(mktRoot, plugin, version),
        // Upsert por `name`: sin esto, «lo que ya existe MANDA» + el append por referencia de
        // `fusionar` congelaba la versión vieja y AÑADÍA una segunda entrada del plugin en cada
        // reinstalación (gap M-01, verificado con la CLI de Codex en 0.155.1).
        upsert: { plugins: "name" },
      },
      // Copying declares the payload. Native add must materialize the runtime cache before
      // activation. Project marketplace registration happens only in the isolated native home.
      ...(scope === "user" ? [{
        type: "exec",
        id: "codex-marketplace",
        cmd: "codex",
        // Codex espera la RAÍZ del marketplace (el padre de `.agents/`): busca el manifiesto en
        // `<raíz>/.agents/plugins/marketplace.json` y resuelve `source.path` contra la raíz (por
        // eso `marketplaceCodex` calcula la relativa desde `join(mktRoot, "..")`). Pasarle
        // `mktRoot` hacía que buscara `<mktRoot>/.agents/...` y fallaba SIEMPRE con la CLI en el
        // PATH («marketplace root does not contain a supported manifest»).
        args: ["plugin", "marketplace", "add", join(mktRoot, "..")],
        // `mktRoot` ya es absoluto, pero se lanza igualmente desde `--dir`: ninguna CLI del
        // instalador puede acabar operando sobre el directorio desde el que se invoco `npx`.
        cwd: dir,
        opcional: true,
        siFalla: "aviso",
        minVersion: CODEX_MIN,
        codexMarketplace: {config: join(GLOBAL_DIR.codex,"config.toml"), root: resolve(join(mktRoot,".."))},
        // Si el marketplace `daycry` ya existe apuntando a OTRA fuente, es del usuario: el
        // instalador NO lo borra por su cuenta (borrarlo y re-crearlo con la nuestra es pisarle la
        // configuración sin preguntar). Por defecto se avisa con el comando exacto; solo con
        // `--force-marketplace` se ejecuta el `remove` + `add`, y entonces queda en el manifiesto.
        siYaExiste: {
          patron: "already added from a different source",
          args: ["plugin", "marketplace", "remove", MKT],
          soloConForce: true,
        },
      }] : []),
      {
        type: "codex-native-add", id: "codex-cache", ...(scope === "user" ? {requires:"codex-marketplace"} : {}),
        cmd: "codex", args: ["plugin", "add", PLUGIN_ID, "--json"], cwd: dir,
        scope, version, minVersion: CODEX_NATIVE_MIN, marketplaceRoot: resolve(join(mktRoot,"..")),
        ...(scope === "project" ? {codexMarketplace:{config,root:resolve(dir)}} : {}),
      },
      ...(scope === "project" ? [
        {type:"toml-set",requires:"codex-cache",to:config,tabla:`marketplaces.${MKT}`,clave:"source_type",valor:"local",restaurar:true},
        {type:"toml-set",requires:"codex-cache",to:config,tabla:`marketplaces.${MKT}`,clave:"source",valor:resolve(dir),restaurar:true,
          aviso:`guarda la ruta absoluta del proyecto (${resolve(dir)}) en una config que se puede compartir: no la subas a git tal cual`},
      ] : []),
      { type: "toml-set", requires: "codex-cache", to: config, tabla: `plugins."${PLUGIN_ID}"`, clave: "enabled", valor: true },
      // `[features] hooks` es una preferencia global del usuario: se enciende (los hooks del plugin
      // no corren sin ella) pero desinstalar NO la apaga, porque puede haberla puesto él.
      { type: "toml-set", requires: "codex-cache", to: config, tabla: "features", clave: "hooks", valor: true, deshacer: false },
    ]
    return pasos
  },
  destino: (scope, dir) =>
    join(scope === "user" ? GLOBAL_DIR.codex : join(dir, ".codex"), "plugins", "custom-agents"),
  restart: "Reinicia Codex para cargar las skills y los adaptadores de comandos del plugin.",
  // This descriptor proves the explicit declaration in this scope. Native cache state is queried separately.
  registro: (scope, dir) => [
    { fichero: join(scope === "user" ? GLOBAL_DIR.codex : join(dir, ".codex"), "config.toml"),
      tipo: "toml-verdadero", ruta: `plugins."${PLUGIN_ID}".enabled` },
  ],
}

/** Entrada de marketplace de Codex apuntando a la copia instalada (ruta relativa a su raíz). */
function marketplaceCodex(mktRoot, plugin, version) {
  // `source.path` se resuelve contra la RAÍZ del marketplace (el padre de `plugins/`), no
  // contra la carpeta del fichero.
  const rel = "./" + relPosix(join(mktRoot, ".."), plugin)
  return {
    name: MKT,
    interface: { displayName: "Agentes custom de daycry" },
    plugins: [{
      name: PLUGIN,
      version,
      source: { source: "local", path: rel },
      // Codex (≥ 0.155) rechaza `authentication: "NONE"` — solo `ON_INSTALL` | `ON_USE` — y un
      // valor desconocido invalida el manifiesto completo (falla `marketplace list` entero).
      // Con `source: local` el valor no desencadena ninguna autenticación real.
      policy: { installation: "AVAILABLE", authentication: "ON_INSTALL" },
      category: "Productivity",
    }],
  }
}

// --------------------------------------------------------------------------- OpenCode

/** Paquete local del adaptador V2, registrado como directorio. */
export const ADAPTADOR_OPENCODE = "custom-agents"

/**
 * Cómo se declara el adaptador en `plugins` de `opencode.json`. Un spec con forma de ruta se
 * resuelve contra la carpeta del fichero de config que lo declara** (`config/plugin.ts`,
 * `resolvePluginSpec`), no contra el directorio de trabajo:
 *
 *   · scope `project` → el config vive en la RAÍZ del proyecto y el adaptador en
 *     `.opencode/plugins/`, así que la ruta es `./.opencode/plugins/…` (un `./plugins/…` apuntaría
 *     a `<proyecto>/plugins/…`, que no existe, y OpenCode publicaría un «Failed to load plugin»).
 *   · scope `user` → config y adaptador comparten carpeta (`~/.config/opencode/`); se escribe la
 *     ruta ABSOLUTA, siempre con `/` (un `\` en un JSON hay que escaparlo y confunde al leerlo).
 *
 * V2 exige un directorio para rutas configuradas y deduplica el entrypoint descubierto.
 * El registro es comprobable por status/doctor; su presencia no acredita despacho.
 */
export function rutaPluginOpencode(base, scope) {
  return scope === "user"
    ? join(base, "plugins", ADAPTADOR_OPENCODE).split(/[\\/]/).join("/")
    : `./.opencode/plugins/${ADAPTADOR_OPENCODE}`
}

const opencode = {
  id: "opencode",
  label: "OpenCode",
  blurb: "agentes + comandos + skills + adaptador de hooks en JS",
  detect: () => existsSync(GLOBAL_DIR.opencode) || existsSync(join(home(), ".opencode")),
  hint: "OpenCode también lee `.claude/skills/`: si ya tienes el bundle de Claude Code, las skills se comparten.",
  plan({ dir, scope, root }) {
    const base = scope === "user" ? GLOBAL_DIR.opencode : join(dir, ".opencode")
    // El config de proyecto de OpenCode vive en la RAÍZ del proyecto, no dentro de `.opencode/`.
    const cfg = scope === "user" ? join(base, "opencode.json") : join(dir, "opencode.json")
    // `instructions` es relativo a la raíz del proyecto (o del config global).
    const idxRel = scope === "user"
      ? join(base, "custom-agents-index.md").split(/[\\/]/).join("/")
      : ".opencode/custom-agents-index.md"
    const adaptador = rutaPluginOpencode(base, scope)
    const anterior = scope === "user"
      ? join(base, "plugins", "custom-agents-hooks.js").split(/[\\/]/).join("/")
      : "./.opencode/plugins/custom-agents-hooks.js"
    return [
      {
        type: "retire", to: join(base, "plugins", "custom-agents-hooks.js"),
        // SHA-256 del adaptador propio publicado, normalizado a LF. No se borra código editado.
        sha256: ["1092f3b894c5ee208d4eb9a46ed76361015180632207ec7edf630dcd4cb65bf9"],
        config: { to: cfg, remove: { plugin: [anterior], plugins: [anterior], instructions: [idxRel] } },
      },
      ...PAYLOAD_COMUN.map((p) => ({ type: "copy", from: p, to: join(base, p) })),
      { type: "copy", from: "interop/opencode/agents", to: join(base, "agents"),
        nativeAgents: {runtime:"opencode", scope, projectDir:dir, base, agentDirs:[join(GLOBAL_DIR.opencode,'agents')], configs:[cfg, cfg.replace(/\.json$/,'.jsonc'),
          join(GLOBAL_DIR.opencode,'opencode.json'),join(GLOBAL_DIR.opencode,'opencode.jsonc')]} },
      { type: "copy", from: "interop/opencode/commands", to: join(base, "commands") },
      // El manifiesto del plugin viaja también aquí: sin él `/doctor` no puede decir la versión
      // instalada (lee `<raíz>/.claude-plugin/plugin.json`) y OpenCode no tiene ningún otro origen
      // de versión. Solo es metadata (name/version/description…): OpenCode autodescubre
      // `plugins/*.js`, no esta carpeta, así que no cambia nada cómo carga.
      { type: "copy", from: ".claude-plugin", to: join(base, ".claude-plugin") },
      {
        type: "copy",
        from: `interop/opencode/plugins/${ADAPTADOR_OPENCODE}`,
        to: join(base, "plugins", ADAPTADOR_OPENCODE),
      },
      {
        type: "copy",
        from: "interop/opencode/custom-agents-index.md",
        to: join(base, "custom-agents-index.md"),
      },
      // El contexto V2 llega por hook; no se añaden instrucciones ni grants a la config ajena.
      { type: "merge", to: cfg, merge: { $schema: "https://opencode.ai/config.json" } },
      // La entrada del adaptador en `plugins` SÍ es nuestra: va por `json-set` con `arrayEntry`, que
      // apunta esa entrada exacta en el manifiesto. `uninstall` la retira si sigue intacta (el
      // adaptador al que apunta se borra con él) y conserva las demás entradas del usuario.
      { type: "json-set", to: cfg, arrayEntry: true, set: { plugins: adaptador } },
    ]
  },
  destino: (scope, dir) => (scope === "user" ? GLOBAL_DIR.opencode : join(dir, ".opencode")),
  restart: "Reinicia OpenCode (los plugins se cargan al arrancar).",
  registro: (scope, dir) => [
    { fichero: scope === "user" ? join(GLOBAL_DIR.opencode, "opencode.json") : join(dir, "opencode.json"),
      tipo: "json-array",
      ruta: "plugins",
      valor: rutaPluginOpencode(scope === "user" ? GLOBAL_DIR.opencode : join(dir, ".opencode"), scope) },
  ],
  // `uninstall` retira la entrada que apuntó el manifiesto. Si tras deshacerlo sigue ahí (un
  // manifiesto de una versión que no la apuntaba, o un conflicto que la conservó), se dice: un spec
  // de ruta que no existe hace que OpenCode publique un «Failed to load plugin» al arrancar.
  notaDesinstalar: (scope, dir) => {
    const base = scope === "user" ? GLOBAL_DIR.opencode : join(dir, ".opencode")
    const cfg = scope === "user" ? join(base, "opencode.json") : join(dir, "opencode.json")
    const entrada = rutaPluginOpencode(base, scope)
    let plugins
    try { plugins = JSON.parse(readFileSync(cfg, "utf8").replace(/^﻿/, "")).plugins } catch { return null }
    if (!Array.isArray(plugins) || !plugins.includes(entrada)) return null
    return `tu \`opencode.json\` aún tiene \`${entrada}\` en \`plugins\` y el adaptador ya no está — `
      + "quita esa entrada o OpenCode se quejará al arrancar de un plugin que no puede cargar"
  },
}

export const PROVIDERS = [claudeCode, codex, opencode]
export const IDS = PROVIDERS.map((p) => p.id)

export function getProvider(id) {
  return PROVIDERS.find((p) => p.id === id)
}

/** Nombre del manifiesto de un proveedor en un modo. Solo Claude Code tiene más de uno. */
export const manifiestoDe = (provider, modo) =>
  (typeof provider?.manifiesto === "function" ? provider.manifiesto(modo) : MANIFEST)

/**
 * Todos los sitios donde puede haber un manifiesto de este proveedor: `{ dest, file, modo }`.
 * `status` y `uninstall` los recorren TODOS (un mismo scope puede tener el copy y el plugin).
 */
export function sitiosManifiesto(provider, scope, dir) {
  const vistos = new Set()
  const out = []
  for (const modo of ["plugin", "copy"]) {
    const dest = provider.destino(scope, dir, modo)
    const file = manifiestoDe(provider, modo)
    const clave = dest + "|" + file
    if (vistos.has(clave)) continue
    vistos.add(clave)
    out.push({ dest, file, modo })
  }
  return out
}

/** Construye el plan de un proveedor. `dest` se deriva de su `destino()`. */
export function buildPlan(provider, { root, dir, scope, version, modo, source, cli }) {
  const dest = provider.destino(scope, dir, modo)
  return provider.plan({ root, dir, dest, scope, version, modo, source, cli })
}

function relPosix(from, to) {
  // `path.relative` sin importar `path` dos veces y siempre con `/` (los JSON no llevan `\`).
  const a = from.split(/[\\/]/).filter(Boolean)
  const b = to.split(/[\\/]/).filter(Boolean)
  let i = 0
  while (i < a.length && i < b.length && a[i] === b[i]) i++
  return [...Array(a.length - i).fill(".."), ...b.slice(i)].join("/")
}
