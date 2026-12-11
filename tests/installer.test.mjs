// installer.test.mjs — suite del instalador multi-proveedor (`install/install.mjs`).
// Runner nativo de Node, cero dependencias:  node --test tests/installer.test.mjs
//
// Lo que se prueba es lo que puede estropear el equipo de alguien:
//   · el PLAN de cada proveedor apunta donde dice la doc de ese runtime;
//   · la fusión de configuración NO pisa lo del usuario (ni le abre un permiso que había cerrado);
//   · instalar dos veces no duplica nada (idempotencia);
//   · desinstalar borra EXACTAMENTE lo que se instaló y ni un fichero ajeno.

import { test } from "node:test"
import assert from "node:assert/strict"
import { mkdtempSync, mkdirSync, writeFileSync, readFileSync, existsSync, rmSync, chmodSync, symlinkSync, linkSync, truncateSync, copyFileSync, renameSync, utimesSync, cpSync, lstatSync, realpathSync } from "node:fs"
import { mkdirP } from "../install/mkdir-p.mjs"
import { tmpdir, homedir } from "node:os"
import { join, dirname, resolve, delimiter } from "node:path"
import { fileURLToPath, pathToFileURL } from "node:url"
import { execFileSync, spawnSync } from "node:child_process"
import { connect } from "node:net"
import { createHash } from 'node:crypto'
import * as installerModule from '../install/install.mjs'
import {signManifest,manifestContext} from '../install/manifest-auth.mjs'

import {
  parseArgs, fusionar, ficherosDe, leerRegistro, mismaRuta,
  estadoInicial, reducirTecla, nombreTecla, ponerToml, versionSuficiente,
} from "../install/install.mjs"
import {
  PROVIDERS, IDS, getProvider, buildPlan, MANIFEST, GLOBAL_DIR, PAYLOAD_CLAUDE,
  ADAPTADOR_OPENCODE, rutaPluginOpencode, rutaDe, estadoCli,
} from "../install/providers.mjs"

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..")
const CLI = join(ROOT, "install", "install.mjs")

test('shared fallback cache supports two independent projects', () => {
  const fixture=mkdtempSync(join(tmpdir(),'ca-shared-cache-'))
  const bundle=join(fixture,'bundle'), home=join(fixture,'home')
  mkdirSync(join(bundle,'install'),{recursive:true})
  for(const name of ['install.mjs','providers.mjs','modules.mjs','manifest-auth.mjs','mkdir-p.mjs'])
    copyFileSync(join(ROOT,'install',name),join(bundle,'install',name))
  mkdirSync(join(bundle,'agent-kits','shared'),{recursive:true})
  for(const name of ['modules.json','codex-plugin-state.mjs'])copyFileSync(join(ROOT,'agent-kits','shared',name),join(bundle,'agent-kits','shared',name))
  mkdirSync(join(bundle,'.claude-plugin'));copyFileSync(join(ROOT,'.claude-plugin','plugin.json'),join(bundle,'.claude-plugin','plugin.json'))
  copyFileSync(join(ROOT,'package.json'),join(bundle,'package.json'))
  const env={...process.env,HOME:home,USERPROFILE:home,CLAUDE_CONFIG_DIR:join(home,'.claude'),PATH:process.platform==='win32'?join(process.env.SystemRoot,'System32'):'/usr/bin:/bin'}
  try {
    for(const name of ['one','two']) {
      const project=join(fixture,name);mkdirSync(project)
      execFileSync(process.execPath,[join(bundle,'install','install.mjs'),'install','-p','claude-code','--mode','plugin','--dir',project,'-y','-q'],{env,encoding:'utf8',timeout:30000})
    }
    const registry=join(home,'.claude','plugins','installed_plugins.json')
    assert.equal(JSON.parse(readFileSync(registry,'utf8')).plugins['custom-agents@daycry'].length,2)
    execFileSync(process.execPath,[join(bundle,'install','install.mjs'),'uninstall','-p','claude-code','--dir',join(fixture,'one'),'-q'],{env,encoding:'utf8',timeout:30000})
    const remaining=JSON.parse(readFileSync(registry,'utf8')).plugins['custom-agents@daycry']
    assert.equal(remaining.length,1);assert.equal(remaining[0].projectPath,join(fixture,'two'))
    assert.ok(existsSync(join(home,'.claude','plugins','known_marketplaces.json')))
    assert.ok(existsSync(join(remaining[0].installPath,'package.json')))
    const unsafeProject=join(fixture,'unsafe-home-project'),unsafeHome=join(unsafeProject,'home')
    mkdirSync(unsafeProject)
    const unsafeEnv={...env,HOME:unsafeHome,USERPROFILE:unsafeHome,CLAUDE_CONFIG_DIR:join(unsafeHome,'.claude')}
    assert.throws(()=>execFileSync(process.execPath,[join(bundle,'install','install.mjs'),'install','-p','claude-code','--dir',unsafeProject,'-y','-q'],{env:unsafeEnv,encoding:'utf8',timeout:30000}))
    assert.equal(existsSync(join(unsafeHome,'.custom-agents')),false,'An authenticated cache must not create its private key inside the consumer project.')
  } finally {assert.equal(dirname(resolve(fixture)),resolve(tmpdir()));rmSync(fixture,{recursive:true,force:true})}
})

const tmpProj = () => mkdtempSync(join(tmpdir(), "ca-install-"))
// Even old tests with no env override must never register marketplaces in a real Codex home.
const SUITE_HOME = tmpProj()
// Emulate an authenticated historical receipt using only this test's private home.
// This helper is not shipped and does not authorize unsigned inventories in production.
function fixtureManifest(path,body,{project,home=SUITE_HOME}) {
  const beforeHome=process.env.HOME,beforeProfile=process.env.USERPROFILE
  try {
    process.env.HOME=home;process.env.USERPROFILE=home
    const receipt=signManifest(body,manifestContext(body.provider,body.scope,project,path))
    writeFileSync(path,JSON.stringify(receipt))
    return receipt
  } finally {
    if(beforeHome===undefined)delete process.env.HOME;else process.env.HOME=beforeHome
    if(beforeProfile===undefined)delete process.env.USERPROFILE;else process.env.USERPROFILE=beforeProfile
  }
}
const SUITE_BIN=join(SUITE_HOME,'stub-bin')
mkdirSync(SUITE_BIN)
for(const name of ['codex','claude','opencode']) {
  const executable=join(SUITE_BIN,process.platform==='win32' ? `${name}.cmd` : name)
  writeFileSync(executable,process.platform==='win32'
    ? '@echo off\r\nif "%~1"=="--version" (echo fixture 0.0.0 & exit /b 0)\r\nexit /b 69\r\n'
    : '#!/bin/sh\nif [ "$1" = "--version" ]; then echo "fixture 0.0.0"; exit 0; fi\nexit 69\n')
  if(process.platform!=='win32') chmodSync(executable,0o755)
}
const SAFE_SYSTEM_PATH=process.platform==='win32' ? join(process.env.SystemRoot || 'C:\\Windows','System32') : '/usr/bin:/bin'
const cli = (args, opts = {}) => {
  const requested=opts.env || {}
  const ownedHome=requested.HOME && requested.HOME!==process.env.HOME ? requested.HOME : SUITE_HOME
  const ownedCodex=requested.CODEX_HOME && requested.CODEX_HOME!==process.env.CODEX_HOME ? requested.CODEX_HOME : join(ownedHome,".codex")
  const merged={...process.env,...requested}
  const requestedPath=Object.entries(requested).find(([key])=>/^path$/i.test(key))?.[1]
  const inheritedPath=process.env.PATH || process.env.Path
  const allowed=/^(?:SystemRoot|WINDIR|COMSPEC|PATHEXT|OS|PROCESSOR_ARCHITECTURE|NO_COLOR|CI|HOME|USERPROFILE|CODEX_HOME|APPDATA|LOCALAPPDATA|XDG_CONFIG_HOME|CLAUDE_CONFIG_DIR|CODEX_FAKE_LOG|CODEX_FAKE_FAIL_ADD|CUSTOM_AGENTS_EXEC_TIMEOUT_MS|CUSTOM_AGENTS_CODEX_QUERY_TIMEOUT_MS|CUSTOM_AGENTS_PYTHON|CODEX_FAKE_MODEL_RACE|MARCA|NODE_V8_COVERAGE)$/i
  const env=Object.fromEntries(Object.entries(merged).filter(([key])=>allowed.test(key)))
  const ownedTemp=join(ownedHome,'temp');mkdirP(ownedTemp)   // fix19: un HOME enlazado (junction) no admite mkdir a traves de el en Windows+KB5135385
  Object.assign(env,{NO_COLOR:"1",HOME:ownedHome,USERPROFILE:ownedHome,CODEX_HOME:ownedCodex,
    TEMP:ownedTemp,TMP:ownedTemp,PATH:requestedPath && requestedPath!==inheritedPath ? requestedPath : [SUITE_BIN,SAFE_SYSTEM_PATH].join(delimiter)})
  for(const [key,fallback] of [['APPDATA',join(ownedHome,'AppData/Roaming')],['LOCALAPPDATA',join(ownedHome,'AppData/Local')],
    ['XDG_CONFIG_HOME',join(ownedHome,'.config')],['CLAUDE_CONFIG_DIR',join(ownedHome,'.claude')]]) {
    if(!requested[key] || requested[key]===process.env[key]) env[key]=fallback
  }
  const {beforeImport,spawnAsync,cli:bundleCli=CLI,...execOpts}=opts   // `cli`: el instalador de una copia del bundle
  const runner=beforeImport ? ['--input-type=module','-e',beforeImport,bundleCli,...args] : [bundleCli,...args]
  if(spawnAsync) return spawn(process.execPath,runner,{env,stdio:['ignore','pipe','pipe']})   // fix15: para mandarle una señal al instalador
  return execFileSync(process.execPath,runner,{encoding:"utf8",...execOpts,env})
}

const VERSION = JSON.parse(readFileSync(join(ROOT, "package.json"), "utf8")).version

test('module profiles deliver a partial Claude copy and preserve modified files on uninstall',()=>{
  const proj=tmpProj()
  try {
    cli(['install','-p','claude-code','--mode','copy','--profile','core','--dir',proj,'-y','-q'])
    const base=join(proj,'.claude')
    assert.ok(existsSync(join(base,'skills/tdd/SKILL.md')))
    assert.equal(existsSync(join(base,'skills/jira-sync/SKILL.md')),false)
    const man=JSON.parse(readFileSync(join(base,MANIFEST),'utf8'))
    assert.deepEqual(man.moduleSelection.modules,['core'])
    const custom=join(base,'skills/tdd/SKILL.md');writeFileSync(custom,'consumer changes')
    assert.throws(()=>cli(['install','-p','claude-code','--mode','copy','--profile','full','--dir',proj,'-y','-q']))
    assert.equal(readFileSync(custom,'utf8'),'consumer changes')
    cli(['uninstall','-p','claude-code','--dir',proj,'-y','-q'])
    assert.equal(readFileSync(custom,'utf8'),'consumer changes')
  } finally {rmSync(proj,{recursive:true,force:true})}
})

test('module profile changes remove only owned unchanged files and keep selection on reinstall',()=>{
  const proj=tmpProj()
  try {
    const args=['install','-p','claude-code','--mode','copy','--dir',proj,'-y','-q']
    cli([...args,'--profile','core','--with','jira'])
    assert.ok(existsSync(join(proj,'.claude/skills/jira-sync/SKILL.md')))
    cli([...args,'--profile','core'])
    assert.equal(existsSync(join(proj,'.claude/skills/jira-sync/SKILL.md')),false)
    cli(args)
    assert.equal(existsSync(join(proj,'.claude/skills/jira-sync/SKILL.md')),false)
  } finally {rmSync(proj,{recursive:true,force:true})}
})

test('reinstall preserves exclusions of a named profile',()=>{
  const proj=tmpProj()
  try {
    const args=['install','-p','claude-code','--mode','copy','--dir',proj,'-y','-q']
    cli([...args,'--profile','developer','--without','security'])
    cli(args)
    assert.equal(existsSync(join(proj,'.claude/skills/cybersecurity/SKILL.md')),false)
  } finally {rmSync(proj,{recursive:true,force:true})}
})

test('unsupported native partial profile fails before registering or writing',()=>{
  const proj=tmpProj()
  try {
    assert.throws(()=>cli(['install','-p','codex','--profile','core','--dir',proj,'-y','-q']))
    assert.equal(existsSync(join(proj,'.codex')),false)
  } finally {rmSync(proj,{recursive:true,force:true})}
})

test('concurrent edits after the first profile checkpoint survive reinstall',()=>{
  const proj=tmpProj()
  try {
    const args=['install','-p','claude-code','--mode','copy','--profile','core','--dir',proj,'-y','-q']
    cli(args)
    const manifest=join(proj,'.claude',MANIFEST), victim=join(proj,'.claude/statusline/roadmap-statusline.sh')
    const wrapper=`import fs from 'node:fs';import {syncBuiltinESMExports} from 'node:module';import {pathToFileURL} from 'node:url';
      const original=fs.renameSync;let changed=false;
      fs.renameSync=(from,to)=>{const result=original(from,to);if(!changed && to===${JSON.stringify(manifest)}){changed=true;fs.writeFileSync(${JSON.stringify(victim)},'CONSUMER EDIT DURING REINSTALL');}return result;};
      syncBuiltinESMExports();await import(pathToFileURL(process.argv[1]).href);`
    assert.throws(()=>cli(args,{beforeImport:wrapper}),/changed|modified/)
    assert.equal(readFileSync(victim,'utf8'),'CONSUMER EDIT DURING REINSTALL')
  } finally {rmSync(proj,{recursive:true,force:true})}
})

test('a complete profile writes bounded manifest checkpoints',()=>{
  const proj=tmpProj()
  try {
    const manifest=join(proj,'.claude',MANIFEST), metrics=join(proj,'metrics.json')
    const wrapper=`import fs from 'node:fs';import {syncBuiltinESMExports} from 'node:module';import {pathToFileURL} from 'node:url';
      const original=fs.renameSync;let writes=0;let bytes=0;
      fs.renameSync=(from,to)=>{const result=original(from,to);if(to===${JSON.stringify(manifest)}){writes++;bytes+=fs.statSync(to).size;}return result;};
      process.on('exit',()=>fs.writeFileSync(${JSON.stringify(metrics)},JSON.stringify({writes,bytes})));
      syncBuiltinESMExports();await import(pathToFileURL(process.argv[1]).href);`
    cli(['install','-p','claude-code','--mode','copy','--profile','full','--dir',proj,'-y','-q'],{beforeImport:wrapper})
    const result=JSON.parse(readFileSync(metrics,'utf8'))
    const installed=JSON.parse(readFileSync(manifest,'utf8'))
    assert.ok(installed.files.length>400)
    assert.ok(result.writes<=PAYLOAD_CLAUDE.length+1,JSON.stringify(result))
  } finally {rmSync(proj,{recursive:true,force:true})}
})

test('an aborted upgrade can retry without adopting or orphaning unchanged old files',()=>{
  const proj=tmpProj()
  try {
    const args=['install','-p','claude-code','--mode','copy','--profile','core','--dir',proj,'-y','-q']
    cli(args)
    const manifest=join(proj,'.claude',MANIFEST), victim=join(proj,'.claude/agents/analyst.md')
    const pluginFile=join(proj,'.claude/.claude-plugin/plugin.json')
    const originalVictim=readFileSync(victim), originalPlugin=readFileSync(pluginFile)
    const patchSource=`import fs from 'node:fs';import {syncBuiltinESMExports} from 'node:module';import {pathToFileURL} from 'node:url';
      const originalRead=fs.readFileSync;
      fs.readFileSync=(path,...args)=>{const value=originalRead(path,...args);if(path===${JSON.stringify(join(ROOT,'.claude-plugin/plugin.json'))})return Buffer.isBuffer(value)?Buffer.concat([value,Buffer.from('\\n')]):value+'\\n';return value;};`
    const changeAfterCheckpoint=`const originalRename=fs.renameSync;let changed=false;
      fs.renameSync=(from,to)=>{const result=originalRename(from,to);if(!changed && to===${JSON.stringify(manifest)}){changed=true;fs.writeFileSync(${JSON.stringify(victim)},'CONSUMER EDIT DURING UPGRADE');}return result;};`
    const finish=`syncBuiltinESMExports();await import(pathToFileURL(process.argv[1]).href);`
    assert.throws(()=>cli(args,{beforeImport:patchSource+changeAfterCheckpoint+finish}),/changed|modified/)
    assert.equal(readFileSync(victim,'utf8'),'CONSUMER EDIT DURING UPGRADE')
    assert.deepEqual(readFileSync(pluginFile),originalPlugin)
    writeFileSync(victim,originalVictim)
    cli(args,{beforeImport:patchSource+finish})
    assert.deepEqual(readFileSync(pluginFile),Buffer.concat([originalPlugin,Buffer.from('\n')]))
    cli(['uninstall','-p','claude-code','--dir',proj,'-y','-q'])
    assert.equal(existsSync(pluginFile),false)
  } finally {rmSync(proj,{recursive:true,force:true})}
})

test('SIGTERM during module retirement keeps ownership and resumes the selected profile',()=>{
  const proj=tmpProj()
  try {
    const args=['install','-p','claude-code','--mode','copy','--dir',proj,'-y','-q']
    cli([...args,'--profile','core','--with','jira'])
    const jiraRoot=join(proj,'.claude/skills/jira-sync')
    const wrapper=`import fs from 'node:fs';import {syncBuiltinESMExports} from 'node:module';import {pathToFileURL} from 'node:url';import {resolve,sep} from 'node:path';
      const original=fs.unlinkSync;let stopped=false;
      fs.unlinkSync=(path)=>{const result=original(path);if(!stopped && resolve(path).startsWith(${JSON.stringify(jiraRoot)}+sep)){stopped=true;process.emit('SIGTERM');}return result;};
      syncBuiltinESMExports();await import(pathToFileURL(process.argv[1]).href);`
    assert.throws(()=>cli([...args,'--profile','core'],{beforeImport:wrapper}),error=>error.status===143)
    cli(args)
    assert.equal(existsSync(join(jiraRoot,'references/config.md')),false)
    const manifest=JSON.parse(readFileSync(join(proj,'.claude',MANIFEST),'utf8'))
    assert.deepEqual(manifest.moduleSelection.modules,['core'])
    assert.equal(manifest.profileBeforeHashes,undefined)
  } finally {rmSync(proj,{recursive:true,force:true})}
})

test("native role migration preserves consumer agents and explicit bindings", () => {
  const proj = tmpProj()
  try {
    const dir = join(proj, '.opencode', 'agents')
    mkdirSync(dir, {recursive:true})
    const bare = join(dir, 'reviewer.md'), native = join(dir, 'custom-agents-reviewer.md')
    writeFileSync(bare, 'consumer bare reviewer\n')
    writeFileSync(native, 'consumer named reviewer\n')
    const cfg = join(proj, 'opencode.json')
    writeFileSync(cfg, JSON.stringify({agent:{'custom-agents-architect':{prompt:'consumer inline role'}}}))
    const out = cli(['install','-p','opencode','--dir',proj,'-y'])
    assert.equal(readFileSync(bare,'utf8'), 'consumer bare reviewer\n')
    assert.equal(readFileSync(native,'utf8'), 'consumer named reviewer\n')
    assert.ok(!existsSync(join(dir,'custom-agents-architect.md')))
    assert.match(out, /conservad|conflict/i)
    const man = JSON.parse(readFileSync(join(proj,'.opencode',MANIFEST),'utf8'))
    assert.ok(!man.files.includes(native.split('\\').join('/')))
    assert.equal(man.estado,'incompleto','conflicted roles must not be declared fully installed')
  } finally { rmSync(proj,{recursive:true,force:true}) }
})

test("native role uninstall preserves edits made after installation", () => {
  const proj = tmpProj()
  try {
    const dest = join(proj,'.opencode'), role = join(dest,'agents','custom-agents-reviewer.md')
    mkdirSync(dirname(role),{recursive:true}); writeFileSync(role,'consumer edit\n')
    const path = role.split('\\').join('/')
    fixtureManifest(join(dest,MANIFEST),{plugin:'custom-agents',provider:'opencode',scope:'project',
      files:[path],nativeAgents:{[path]:createHash('sha256').update('owned original\n').digest('hex')}},{project:proj})
    cli(['uninstall','-p','opencode','--dir',proj])
    assert.equal(readFileSync(role,'utf8'),'consumer edit\n')
  } finally { rmSync(proj,{recursive:true,force:true}) }
})

const nativeMigrationFixture = (runtime = 'codex') => {
  const root = tmpProj(), project = join(root,'project'), out = join(project,`.${runtime}`,'agents')
  const source = join(root,'exports'), mapDir = join(root,'agent-kits','shared')
  mkdirSync(out,{recursive:true}); mkdirSync(source); mkdirSync(mapDir,{recursive:true}); mkdirSync(join(root,'install'))
  mkdirSync(join(project,'.git'))
  writeFileSync(join(mapDir,'native-roles.json'),JSON.stringify({runtimes:{[runtime]:{reviewer:'custom-agents-reviewer'}}}))
  const sha = text => createHash('sha256').update(text.replace(/\r\n/g,'\n')).digest('hex')
  writeFileSync(join(root,'install','native-agent-legacy.json'),JSON.stringify({runtimes:{[runtime]:{reviewer:sha('legacy own\n')}}}))
  const ext = runtime === 'codex' ? '.toml' : '.md'
  const bare = join(out,'reviewer'+ext), native = join(out,'custom-agents-reviewer'+ext)
  writeFileSync(join(source,'custom-agents-reviewer'+ext),'new own\n')
  const config = join(project,runtime === 'codex' ? 'config.toml' : 'opencode.json')
  const step = {from:'exports',to:out,nativeAgents:{runtime,scope:'project',projectDir:project,configs:[config]}}
  const norm = path => path.split('\\').join('/')
  const manifest = {plugin:'custom-agents',provider:runtime,files:[norm(bare)],nativeAgents:{}}
  return {root,project,out,bare,native,config,step,manifest,norm,sha}
}

test("native role migration recognizes only inventoried exact legacy bytes", () => {
  const f = nativeMigrationFixture()
  try {
    writeFileSync(f.bare,'legacy own\r\n')
    let plan = installerModule.planificarAgentesNativos(f.step,f.manifest,f.root)
    assert.deepEqual(plan.actions.map(a=>a.type),['copy','retire'])
    plan = installerModule.planificarAgentesNativos(f.step,{...f.manifest,files:[]},f.root)
    assert.deepEqual(plan.actions.map(a=>a.type),['copy'])
    writeFileSync(f.bare,'legacy own\nconsumer change\n')
    plan = installerModule.planificarAgentesNativos(f.step,f.manifest,f.root)
    assert.deepEqual(plan.actions.map(a=>a.type),['copy'])
  } finally {rmSync(f.root,{recursive:true,force:true})}
})

test("native role migration preserves legacy bindings, global copies and ambiguous roots", () => {
  const f = nativeMigrationFixture()
  try {
    writeFileSync(f.bare,'legacy own\n')
    writeFileSync(f.config,`[agents.consumer]\nconfig_file = ${JSON.stringify(f.bare.split('\\').join('/'))}\n`)
    assert.deepEqual(installerModule.planificarAgentesNativos(f.step,f.manifest,f.root).actions.map(a=>a.type),['copy'])
    writeFileSync(f.config,'')
    const globalStep={...f.step,nativeAgents:{...f.step.nativeAgents,scope:'user'}}
    assert.deepEqual(installerModule.planificarAgentesNativos(globalStep,f.manifest,f.root).actions.map(a=>a.type),['copy'])
    rmSync(join(f.project,'.git'),{recursive:true}); writeFileSync(join(f.project,'.git'),'gitdir: unknown\n')
    assert.deepEqual(installerModule.planificarAgentesNativos(f.step,f.manifest,f.root).actions.map(a=>a.type),['copy'])
  } finally {rmSync(f.root,{recursive:true,force:true})}
})

test("native role migration updates own hashes, preserves edits and detects quoted TOML bindings", () => {
  const f = nativeMigrationFixture()
  try {
    writeFileSync(f.native,'previous own\n')
    f.manifest.files.push(f.norm(f.native));f.manifest.nativeAgents[f.norm(f.native)]=f.sha('previous own\n')
    assert.equal(installerModule.planificarAgentesNativos(f.step,f.manifest,f.root).actions.length,1)
    writeFileSync(f.native,'consumer changed\n')
    assert.equal(installerModule.planificarAgentesNativos(f.step,f.manifest,f.root).actions.length,0)
    writeFileSync(f.native,'previous own\n')
    for (const text of [`[agents.'custom-agents-reviewer']\nconfig_file='consumer.toml'\n`,
      `agents = { "custom-agents-reviewer" = { config_file = 'consumer.toml' } }\n`]) {
      writeFileSync(f.config,text)
      assert.equal(installerModule.planificarAgentesNativos(f.step,f.manifest,f.root).actions.length,0)
    }
  } finally {rmSync(f.root,{recursive:true,force:true})}
})

test("native role migration never overwrites unverifiable JSONC or file-reference bindings", () => {
  const f = nativeMigrationFixture('opencode')
  try {
    writeFileSync(f.bare,'legacy own\n')
    writeFileSync(f.config,JSON.stringify({agent:{consumer:{prompt:`{file:${f.bare.split('\\').join('/')}}`}}}))
    assert.deepEqual(installerModule.planificarAgentesNativos(f.step,f.manifest,f.root).actions.map(a=>a.type),['copy'])
    writeFileSync(f.config,'{ // valid JSONC requiring a native parser\n "agent": {} }')
    const plan=installerModule.planificarAgentesNativos(f.step,f.manifest,f.root)
    assert.equal(plan.actions.length,0); assert.match(plan.warnings.join('\n'),/no verificable/)
  } finally {rmSync(f.root,{recursive:true,force:true})}
})

test("OpenCode V2 native role migration preserves agents IDs and file-reference bindings", () => {
  const f=nativeMigrationFixture('opencode')
  try {
    writeFileSync(f.bare,'legacy own\n')
    writeFileSync(f.config,JSON.stringify({agents:{consumer:{system:`{file:${f.bare.split('\\').join('/')}}`}}}))
    let plan=installerModule.planificarAgentesNativos(f.step,f.manifest,f.root)
    assert.deepEqual(plan.actions.map(a=>a.type),['copy'])
    writeFileSync(f.config,JSON.stringify({agents:{'custom-agents-reviewer':{system:'consumer own role'}}}))
    plan=installerModule.planificarAgentesNativos(f.step,f.manifest,f.root)
    assert.equal(plan.actions.length,0)
  } finally {rmSync(f.root,{recursive:true,force:true})}
})

test("OpenCode V2 native role migration preserves file references outside agent maps", () => {
  const f=nativeMigrationFixture('opencode')
  try {
    writeFileSync(f.bare,'legacy own\n')
    const relativeBare='.opencode/agents/reviewer.md'
    for (const config of [
      {commands:{review:{prompt:`{file:${relativeBare}}`}}},
      {instructions:[`{file:${relativeBare}}`]},
      {[`{file:${relativeBare}}`]:'consumer key reference'},
      {commands:{'custom-agents-reviewer':{prompt:'consumer command ID only'}}}
    ]) {
      writeFileSync(f.config,JSON.stringify(config))
      const plan=installerModule.planificarAgentesNativos(f.step,f.manifest,f.root)
      assert.deepEqual(plan.actions.map(a=>a.type),config.commands?.['custom-agents-reviewer'] ? ['copy','retire'] : ['copy'])
    }
  } finally {rmSync(f.root,{recursive:true,force:true})}
})

test("OpenCode V2 native role migration conserves unresolved home and environment file references", () => {
  const f=nativeMigrationFixture('opencode')
  try {
    writeFileSync(f.bare,'legacy own\n')
    for (const instructions of [['{file:~/repo/.opencode/agents/reviewer.md}'],['{file:{env:OWN_ROLE_PATH}}'],['{env:OWN_CONFIG_FRAGMENT}']]) {
      writeFileSync(f.config,JSON.stringify({instructions}))
      const plan=installerModule.planificarAgentesNativos(f.step,f.manifest,f.root)
      assert.equal(plan.actions.length,0)
      assert.match(plan.warnings.join('\n'),/referencia dinámica de configuración no verificable/)
    }
  } finally {rmSync(f.root,{recursive:true,force:true})}
})

test("OpenCode native role migration preserves explicit command agent bindings and legacy mode IDs", () => {
  const f=nativeMigrationFixture('opencode')
  try {
    writeFileSync(f.bare,'legacy own\n')
    for (const config of [
      {commands:{review:{template:'consumer command',agent:'reviewer'}}},
      {command:{review:{template:'consumer command',agent:'reviewer'}}},
      {mode:{reviewer:{prompt:'consumer mode'}}},
      {mode:{'custom-agents-reviewer':{prompt:'consumer mode'}}},
      {default_agent:'reviewer'}
    ]) {
      writeFileSync(f.config,JSON.stringify(config))
      const plan=installerModule.planificarAgentesNativos(f.step,f.manifest,f.root)
      assert.deepEqual(plan.actions.map(a=>a.type),config.mode?.['custom-agents-reviewer'] ? [] : ['copy'])
    }
  } finally {rmSync(f.root,{recursive:true,force:true})}
})

test("OpenCode native role migration preserves legacy files when Markdown command references cannot be verified", () => {
  const f=nativeMigrationFixture('opencode')
  try {
    writeFileSync(f.bare,'legacy own\n')
    for (const directory of ['command','commands']) {
      const folder=join(f.project,'.opencode',directory,'nested')
      mkdirSync(folder,{recursive:true})
      writeFileSync(join(folder,'consumer.md'),'---\nagent: reviewer\n---\nConsumer command\n')
      const plan=installerModule.planificarAgentesNativos(f.step,f.manifest,f.root)
      assert.deepEqual(plan.actions.map(a=>a.type),['copy'])
      assert.match(plan.warnings.join('\n'),/comandos Markdown.*no verificable/)
      rmSync(join(f.project,'.opencode',directory),{recursive:true})
    }
    assert.deepEqual(installerModule.planificarAgentesNativos(f.step,f.manifest,f.root).actions.map(a=>a.type),['copy','retire'])
  } finally {rmSync(f.root,{recursive:true,force:true})}
})

test("OpenCode native role migration has no legacy warning on a fresh namespaced install", () => {
  const f=nativeMigrationFixture('opencode')
  try {
    const folder=join(f.project,'.opencode','commands')
    mkdirSync(folder,{recursive:true})
    writeFileSync(join(folder,'consumer.md'),'---\nagent: reviewer\n---\nConsumer command\n')
    const plan=installerModule.planificarAgentesNativos(f.step,f.manifest,f.root)
    assert.deepEqual(plan.actions.map(a=>a.type),['copy'])
    assert.deepEqual(plan.warnings,[], 'no legacy file exists whose retirement needs verification')
  } finally {rmSync(f.root,{recursive:true,force:true})}
})

test("OpenCode native role migration bounds command discovery and conserves legacy files on unsafe layers", () => {
  for (const scenario of ['junction','depth','count','known-layer']) {
    const f=nativeMigrationFixture('opencode')
    try {
      writeFileSync(f.bare,'legacy own\n')
      const dir=join(f.project,'.opencode','commands')
      if (scenario==='junction') {
        const external=join(f.root,'owned-command-target');mkdirSync(external)
        writeFileSync(join(external,'consumer.md'),'---\nagent: reviewer\n---\n')
        symlinkSync(external,dir,process.platform==='win32'?'junction':'dir')
      } else if (scenario==='depth') {
        mkdirSync(join(dir,...Array(18).fill('nested')),{recursive:true})
      } else if (scenario==='count') {
        mkdirSync(dir)
        for (let index=0;index<4097;index++) writeFileSync(join(dir,index+'.txt'),'')
      } else {
        const layer=join(f.root,'own-known-runtime-layer')
        mkdirSync(join(layer,'command'),{recursive:true})
        writeFileSync(join(layer,'command','consumer.md'),'---\nagent: reviewer\n---\n')
        f.step.nativeAgents.agentDirs=[join(layer,'agents')]
      }
      const plan=installerModule.planificarAgentesNativos(f.step,f.manifest,f.root)
      assert.deepEqual(plan.actions.map(a=>a.type),['copy'])
      assert.match(plan.warnings.join('\n'),/comandos Markdown.*no verificable/)
    } finally {rmSync(f.root,{recursive:true,force:true})}
  }
})

test("native role migration rejects hardlinks and unsafe role map paths", () => {
  const f = nativeMigrationFixture()
  try {
    const consumer=join(f.root,'consumer');writeFileSync(consumer,'consumer\n');linkSync(consumer,f.native)
    const plan=installerModule.planificarAgentesNativos(f.step,f.manifest,f.root)
    assert.equal(plan.actions.length,0);assert.match(plan.warnings.join('\n'),/conflicto/)
    writeFileSync(join(f.root,'agent-kits','shared','native-roles.json'),JSON.stringify({runtimes:{codex:{reviewer:'../escape'}}}))
    assert.throws(()=>installerModule.planificarAgentesNativos(f.step,f.manifest,f.root),/invalid native role map/)
  } finally {rmSync(f.root,{recursive:true,force:true})}
})

test("native role migration refuses an agents directory junction outside its runtime base", () => {
  const f = nativeMigrationFixture()
  try {
    const outside=join(f.root,'outside');mkdirSync(outside)
    rmSync(f.out,{recursive:true});symlinkSync(outside,f.out,process.platform==='win32'?'junction':'dir')
    const plan=installerModule.planificarAgentesNativos(f.step,f.manifest,f.root)
    assert.equal(plan.actions.length,0)
    assert.match(plan.warnings.join('\n'),/outside runtime base/)
  } finally {rmSync(f.root,{recursive:true,force:true})}
})

test("Codex native role migration preserves an agent bound by its TOML name in another file", () => {
  const f=nativeMigrationFixture()
  try {
    const custom=join(f.out,'consumer-choice.toml')
    writeFileSync(custom,'name="custom-agents-reviewer"\ndeveloper_instructions="consumer prompt"\n')
    const plan=installerModule.planificarAgentesNativos(f.step,f.manifest,f.root)
    assert.equal(plan.actions.length,0)
    assert.equal(readFileSync(custom,'utf8'),'name="custom-agents-reviewer"\ndeveloper_instructions="consumer prompt"\n')
  } finally {rmSync(f.root,{recursive:true,force:true})}
})

test("Codex native role migration detects TOML name collisions in nested discovery", () => {
  const f=nativeMigrationFixture()
  try {
    const nested=join(f.out,'consumer','nested.toml');mkdirSync(dirname(nested))
    writeFileSync(nested,'name="custom-agents-reviewer"\ndeveloper_instructions="consumer prompt"\n')
    assert.equal(installerModule.planificarAgentesNativos(f.step,f.manifest,f.root).actions.length,0)
  } finally {rmSync(f.root,{recursive:true,force:true})}
})

test("Codex native role migration recognizes the declared name of an explicitly bound role file", () => {
  const f=nativeMigrationFixture()
  try {
    const custom=join(f.project,'consumer-role.toml')
    writeFileSync(custom,'name="custom-agents-reviewer"\ndeveloper_instructions="consumer prompt"\n')
    writeFileSync(f.config,'[agents.consumer_alias]\nconfig_file="consumer-role.toml"\n')
    assert.equal(installerModule.planificarAgentesNativos(f.step,f.manifest,f.root).actions.length,0)
  } finally {rmSync(f.root,{recursive:true,force:true})}
})

test("native role migration conserves oversized agent and configuration files", () => {
  const f=nativeMigrationFixture()
  try {
    writeFileSync(f.native,'');truncateSync(f.native,1024*1024+1)
    let plan=installerModule.planificarAgentesNativos(f.step,f.manifest,f.root)
    assert.equal(plan.actions.length,0);assert.match(plan.warnings.join('\n'),/size bound/)
    rmSync(f.native);writeFileSync(f.config,'');truncateSync(f.config,1024*1024+1)
    plan=installerModule.planificarAgentesNativos(f.step,f.manifest,f.root)
    assert.equal(plan.actions.length,0);assert.match(plan.warnings.join('\n'),/no verificable/)
  } finally {rmSync(f.root,{recursive:true,force:true})}
})

/** PATH sin ninguna CLI de runtime, pero con lo justo para que `where`/`which` sigan funcionando. */
const SIN_CLI = [tmpdir(), process.platform === "win32"
  ? join(process.env.SystemRoot || "C:\\Windows", "System32")
  : "/usr/bin"].join(delimiter)

/**
 * `env` del proceso hijo con un PATH controlado. En Windows la variable puede venir como `Path`:
 * se quita cualquier variante antes de poner la nuestra. Ningún test toca el HOME real.
 */
const conPath = (ruta, extra = {}) => ({
  ...Object.fromEntries(Object.entries(process.env).filter(([k]) => !/^path$/i.test(k))),
  NO_COLOR: "1",
  PATH: ruta,
  ...extra,
})

/** Un `codex` de mentira: contesta a `--version` y apunta en un log lo que le piden. */
function codexFalso(bin) {
  const script=join(bin,"codex-owned.mjs")
  writeFileSync(script,`
import {mkdirSync,writeFileSync,readFileSync,existsSync,appendFileSync,cpSync} from 'node:fs'
import {join,dirname} from 'node:path'
const args=process.argv.slice(2), home=process.env.CODEX_HOME, realHome=join(process.env.HOME,'.codex')
if(args[0]==='--version'){console.log('codex-cli 0.161.0');process.exit(0)}
if(process.env.CODEX_FAKE_LOG) appendFileSync(process.env.CODEX_FAKE_LOG,args.join(' ')+'\\n')
const marker=join(home,'.owned-marketplace-source')
if(args[1]==='marketplace'){
  mkdirSync(realHome,{recursive:true})
  if(args[2]==='add')writeFileSync(marker,args[3])
  console.log('marketplace added');process.exit(0)
}

if(args[1]==='add'){
  if(process.env.CODEX_FAKE_MODEL_RACE==='1') {
    const config=join(process.cwd(),'.codex/config.toml');mkdirSync(dirname(config),{recursive:true});
    writeFileSync(config,'[agents.custom-agents-reviewer]\\nconfig_file = "consumer-reviewer.toml"\\n')
  }
  if(process.env.CODEX_FAKE_FAIL_ADD==='1'){console.error('owned native add rejection');process.exit(5)}
  const root=readFileSync(marker,'utf8')
  const marketplace=JSON.parse(readFileSync(join(root,'.agents/plugins/marketplace.json'),'utf8'))
  const entry=marketplace.plugins.find(p=>p.name==='custom-agents')
  const source=join(root,entry.source.path), installed=join(home,'plugins/cache/daycry/custom-agents',entry.version)
  mkdirSync(dirname(installed),{recursive:true});cpSync(source,installed,{recursive:true,force:true})
  console.log(JSON.stringify({pluginId:'custom-agents@daycry',version:entry.version,installedPath:installed}));process.exit(0)
}
if(args[1]==='list'){
  const version=${JSON.stringify(VERSION)}, installed=join(home,'plugins/cache/daycry/custom-agents',version)
  const config=join(process.cwd(),'.codex/config.toml')
  const global=join(home,'config.toml')
  const text=existsSync(config)?readFileSync(config,'utf8'):existsSync(global)?readFileSync(global,'utf8'):''
  const declared=text.includes('custom-agents@daycry'), enabled=declared && !text.includes('enabled = false')
  console.log(JSON.stringify({installed:existsSync(installed)&&declared?[{pluginId:'custom-agents@daycry',version,installed:true,enabled}]:[],available:[]}));process.exit(0)
}
process.exit(1)
`)
  const executable=join(bin,process.platform==='win32'?'codex.cmd':'codex')
  writeFileSync(executable,process.platform==='win32'
    ? `@echo off\r\nif "%~2"=="list" goto ownList\r\n"${process.execPath}" "${script}" %*\r\nexit /b %errorlevel%\r\n:ownList\r\nsetlocal\r\nif defined CODEX_FAKE_LOG >>"%CODEX_FAKE_LOG%" echo %*\r\nset "own_config=%CD%\\.codex\\config.toml"\r\nif not exist "%own_config%" set "own_config=%CODEX_HOME%\\config.toml"\r\nset "own_enabled=true"\r\nset "own_declared=0"\r\nset "own_installed=[]"\r\n"%SystemRoot%\\System32\\findstr.exe" /C:"enabled = false" "%own_config%" >nul 2>&1\r\nif not errorlevel 1 set "own_enabled=false"\r\n"%SystemRoot%\\System32\\findstr.exe" /C:"custom-agents@daycry" "%own_config%" >nul 2>&1\r\nif not errorlevel 1 set "own_declared=1"\r\nif exist "%CODEX_HOME%\\plugins\\cache\\daycry\\custom-agents\\${VERSION}\\.codex-plugin\\plugin.json" if "%own_declared%"=="1" set "own_installed=[{\"pluginId\":\"custom-agents@daycry\",\"version\":\"${VERSION}\",\"installed\":true,\"enabled\":%own_enabled%}]"\r\necho {\"installed\":%own_installed%,\"available\":[]}\r\nexit /b 0\r\n`
    : `#!/bin/sh\nexec '${process.execPath.replace(/'/g,"'\\''")}' '${script.replace(/'/g,"'\\''")}' "$@"\n`)
  if(process.platform!=='win32') chmodSync(executable,0o755)
}

test('installer fixture: default CLI execution never inherits a runtime from host PATH',()=>{
  const temp=tmpProj(),previous=process.env.PATH,previousLog=process.env.CODEX_FAKE_LOG
  try {
    const bin=join(temp,'host-bin'),log=join(temp,'host-runtime.log');mkdirSync(bin);codexFalso(bin)
    process.env.PATH=[bin,SIN_CLI].join(delimiter);process.env.CODEX_FAKE_LOG=log
    cli(['status','-p','codex','--dir',temp])
    assert.ok(!existsSync(log),'default wrapper executed inherited host runtime')
  } finally {
    if(previous===undefined) delete process.env.PATH; else process.env.PATH=previous
    if(previousLog===undefined) delete process.env.CODEX_FAKE_LOG; else process.env.CODEX_FAKE_LOG=previousLog
    rmSync(temp,{recursive:true,force:true})
  }
})

test('Codex project native: A/B preserve global preferences and foreign source; uninstall restores own registry keys',()=>{
  const tmp=tmpProj()
  try {
    const hogar=join(tmp,'home'),codex=join(hogar,'.codex'),bin=join(tmp,'bin'),foreign=join(tmp,'foreign')
    for(const p of [codex,bin,foreign])mkdirSync(p,{recursive:true})
    codexFalso(bin)
    const global=join(codex,'config.toml'), before=`# unrelated user settings\n[plugins."custom-agents@daycry"]\nenabled = false\n[marketplaces.daycry]\nsource_type = "local"\nsource = ${JSON.stringify(foreign)}\n`
    writeFileSync(global,before)
    const env=conPath([bin,SIN_CLI].join(delimiter),{HOME:hogar,USERPROFILE:hogar,CODEX_HOME:codex})
    for(const name of ['A','B']) {
      const project=join(tmp,name);mkdirSync(project)
      cli(['install','-p','codex','--dir',project,'-y','-q'],{env})
      assert.equal(readFileSync(global,'utf8'),before)
      const config=join(project,'.codex/config.toml')
      assert.match(readFileSync(config,'utf8'),/enabled = true/)
      assert.match(cli(['status','--dir',project],{env}),/estado nativo en Codex: instalado; habilitado: sí/)
      // A user's additional setting in our table survives precise removal of our two keys.
      writeFileSync(config,readFileSync(config,'utf8').replace('source_type = "local"','source_type = "local"\nother = 42'))
      cli(['uninstall','-p','codex','--dir',project,'-q'],{env})
      const after=readFileSync(config,'utf8')
      assert.match(after,/other = 42/)
      assert.doesNotMatch(after,/source_type|source = /)
      assert.match(after,/enabled = false/)
      assert.equal(readFileSync(global,'utf8'),before)
    }
  } finally {rmSync(tmp,{recursive:true,force:true})}
})

test('Codex project native: failure preserves prior activation and a foreign project registry requires force',()=>{
  const tmp=tmpProj()
  try {
    const hogar=join(tmp,'home'),codex=join(hogar,'.codex'),bin=join(tmp,'bin'),project=join(tmp,'project'),foreign=join(tmp,'foreign')
    for(const p of [codex,bin,join(project,'.codex'),foreign])mkdirSync(p,{recursive:true})
    codexFalso(bin)
    const global=join(codex,'config.toml');writeFileSync(global,'# untouched\n')
    const config=join(project,'.codex/config.toml'),before=`[marketplaces.daycry]\nsource_type = "local"\nsource = ${JSON.stringify(foreign)}\nother = 42\n[plugins."custom-agents@daycry"]\nenabled = false\n`
    writeFileSync(config,before)
    const env=conPath([bin,SIN_CLI].join(delimiter),{HOME:hogar,USERPROFILE:hogar,CODEX_HOME:codex})
    cli(['install','-p','codex','--dir',project,'-y','-q'],{env})
    assert.equal(readFileSync(config,'utf8'),before)
    assert.ok(!existsSync(join(codex,'plugins/cache/daycry/custom-agents')))
    assert.throws(()=>cli(['install','-p','codex','--dir',project,'-y','--force-marketplace','-q'],{env:{...env,CODEX_FAKE_FAIL_ADD:'1'}}))
    assert.equal(readFileSync(config,'utf8'),before)
    assert.equal(readFileSync(global,'utf8'),'# untouched\n')
    cli(['install','-p','codex','--dir',project,'-y','--force-marketplace','-q'],{env})
    assert.match(readFileSync(config,'utf8'),/enabled = true/)
    cli(['uninstall','-p','codex','--dir',project,'-q'],{env})
    assert.equal(readFileSync(config,'utf8'),ponerToml(before,'features','hooks',true))
    assert.equal(readFileSync(global,'utf8'),'# untouched\n')
  } finally {rmSync(tmp,{recursive:true,force:true})}
})

test('Codex user native: foreign marketplace is protected before a CLI that would accept upsert',()=>{
  const tmp=tmpProj()
  try {
    const hogar=join(tmp,'home'),codex=join(hogar,'.codex'),bin=join(tmp,'bin'),foreign=join(tmp,'foreign'),log=join(tmp,'native.log')
    for(const p of [codex,bin,foreign])mkdirSync(p,{recursive:true})
    codexFalso(bin)
    const config=join(codex,'config.toml'),before=`[marketplaces.daycry]\nsource_type = "local"\nsource = ${JSON.stringify(foreign)}\n[plugins."custom-agents@daycry"]\nenabled = false\n`
    writeFileSync(config,before)
    const env=conPath([bin,SIN_CLI].join(delimiter),{HOME:hogar,USERPROFILE:hogar,CODEX_HOME:codex,CODEX_FAKE_LOG:log})
    cli(['install','-p','codex','--scope','user','-y','-q'],{env})
    assert.equal(readFileSync(config,'utf8'),before)
    assert.ok(!existsSync(log),'no registration or plugin add command should be invoked')
    assert.ok(!existsSync(join(codex,'plugins/cache/daycry/custom-agents')))
  } finally {rmSync(tmp,{recursive:true,force:true})}
})

/**
 * Un `claude` de mentira que hace lo que hace la CLI real con `plugin install --scope project`:
 * grabar en `installed_plugins.json` el proyecto que ve, que es **su directorio de trabajo** (la
 * CLI no recibe ninguna ruta). Sirve para afirmar que el instalador la lanza EN `--dir`.
 */
function claudeFalso(bin) {
  const NL = "\n"
  const js = join(bin, "claude-falso.mjs")
  writeFileSync(js, [
    'import { writeFileSync, mkdirSync } from "node:fs"',
    'import { join, resolve } from "node:path"',
    'const args = process.argv.slice(2)',
    'if (args[0] === "--version") { console.log("1.2.3 (Claude Code)"); process.exit(0) }',
    'if (args[1] === "install") {',
    '  const cfg = process.env.CLAUDE_CONFIG_DIR',
    '  mkdirSync(join(cfg, "plugins"), { recursive: true })',
    '  writeFileSync(join(cfg, "plugins", "installed_plugins.json"), JSON.stringify(',
    '    { version: 2, plugins: { "custom-agents@daycry": [',
    '      { scope: "project", projectPath: resolve(process.cwd()), version: "9.9.9" }] } }))',
    '}',
    'console.log("ok")',
    "",
  ].join(NL))
  if (process.platform === "win32") {
    writeFileSync(join(bin, "claude.cmd"),
      ["@echo off", `"${process.execPath}" "${js}" %*`, ""].join("\r\n"))
  } else {
    const p = join(bin, "claude")
    writeFileSync(p, ["#!/bin/sh", `exec "${process.execPath}" "${js}" "$@"`, ""].join(NL))
    chmodSync(p, 0o755)
  }
}

// ------------------------------------------------------------------ argumentos

test("parseArgs: proveedores por coma, alias --ide y --all", () => {
  assert.deepEqual(parseArgs(["install", "-p", "codex,opencode"]).providers, ["codex", "opencode"])
  assert.deepEqual(parseArgs(["install", "--ide", "codex"]).providers, ["codex"])
  assert.deepEqual(parseArgs(["install", "--all"]).providers, IDS)
  assert.equal(parseArgs([]).cmd, "install", "sin comando, instala")
  assert.equal(parseArgs(["status"]).cmd, "status")
})

test("parseArgs: defaults y opción desconocida", () => {
  const o = parseArgs(["install"])
  assert.equal(o.scope, "project")
  assert.equal(o.dryRun, false)
  assert.equal(parseArgs(["--nope"]).cmd, "unknown")
  assert.equal(parseArgs(["-h"]).cmd, "help")
})

// ------------------------------------------------------------------ fusión de config

test("fusionar: lo que ya existe MANDA", () => {
  const [out, add] = fusionar({ model: "mio", permission: { bash: "ask" } },
                              { model: "nuestro", permission: { bash: "allow", skill: "allow" } })
  assert.equal(out.model, "mio", "no pisa un escalar del usuario")
  assert.equal(out.permission.bash, "ask")
  assert.equal(out.permission.skill, "allow", "sí añade lo que falta")
  assert.ok(add.includes("permission.skill"))
})

test("fusionar: arrays se unen sin duplicar", () => {
  const [out] = fusionar({ instructions: ["A.md", "B.md"] }, { instructions: ["B.md", "C.md"] })
  assert.deepEqual(out.instructions, ["A.md", "B.md", "C.md"])
  const [out2, add2] = fusionar({ instructions: ["A.md"] }, { instructions: ["A.md"] })
  assert.deepEqual(out2.instructions, ["A.md"])
  assert.deepEqual(add2, [], "sin cambios → no reporta claves añadidas")
})

test("fusionar: upsert por identidad reemplaza en su sitio y colapsa duplicados", () => {
  // El `merge` del marketplace de Codex es un array de OBJETOS: sin upsert, `prev.includes(x)`
  // (referencia) añadía una segunda entrada en cada reinstalación (gap M-01).
  const [out, add] = fusionar(
    {
      plugins: [
        { name: "custom-agents", version: "1.20.0" },
        { name: "custom-agents", version: "1.20.0" },   // duplicado histórico: debe colapsar
        { name: "otro", version: "3.0.0" },
      ],
    },
    { plugins: [{ name: "custom-agents", version: "1.21.0" }] },
    { plugins: "name" },
  )
  assert.deepEqual(out.plugins.map((p) => `${p.name}@${p.version}`),
    ["custom-agents@1.21.0", "otro@3.0.0"],
    "la propia se actualiza EN SU SITIO, la ajena se conserva y el duplicado se colapsa")
  assert.ok(add.includes("plugins"), "cambió: hay que escribir")

  const [same, add2] = fusionar(
    { plugins: [{ name: "custom-agents", version: "1.21.0" }] },
    { plugins: [{ name: "custom-agents", version: "1.21.0" }] },
    { plugins: "name" },
  )
  assert.equal(same.plugins.length, 1)
  assert.deepEqual(add2, [], "idéntica → nada que escribir (reinstalación al día)")
})

test("fusionar: no muta la entrada", () => {
  const orig = { a: 1, sub: { b: 2 } }
  fusionar(orig, { c: 3, sub: { d: 4 } })
  assert.deepEqual(orig, { a: 1, sub: { b: 2 } })
})

// ------------------------------------------------------------------ planes

test("cada proveedor declara lo mínimo y produce un plan no vacío", () => {
  for (const p of PROVIDERS) {
    assert.ok(p.id && p.label && p.blurb && p.restart, `${p.id}: metadatos incompletos`)
    assert.equal(typeof p.detect, "function")
    const plan = buildPlan(p, { root: ROOT, dir: "/proy", scope: "project", version: "9.9.9" })
    assert.ok(plan.length, `${p.id}: plan vacío`)
    for (const paso of plan) {
      assert.ok(["copy", "merge", "write", "exec", "codex-native-add", "json-set", "toml-set", "retire"].includes(paso.type),
        `${p.id}: paso raro ${paso.type}`)
      if (paso.type === "exec" || paso.type === "codex-native-add") assert.ok(paso.cmd && Array.isArray(paso.args), `${p.id}: exec sin comando`)
      else assert.ok(paso.to, `${p.id}: paso sin destino`)
      if (paso.type === "copy") assert.ok(existsSync(join(ROOT, paso.from)), `${p.id}: falta ${paso.from}`)
    }
  }
})

test("Codex command adapters: project and user bundle contain native command skills without global prompts", () => {
  for (const scope of ['project','user']) {
    const provider = getProvider('codex')
    const dir = join('/proy')
    const plan = buildPlan(provider, {root:ROOT,dir,scope,version:'9.9.9'})
    const adapter = plan.find(step=>step.from==='interop/codex/command-skills')
    assert.ok(adapter,'native command adapter tree must be part of the copied plugin')
    assert.equal(adapter.to,join(provider.destino(scope,dir),'interop','codex','command-skills'))
    assert.ok(!plan.some(step=>step.from==='interop/codex/prompts'),'default install must not copy personal legacy prompts')
    assert.ok(plan.indexOf(adapter)<plan.findIndex(step=>step.type==='codex-native-add'),'adapter tree must exist before native cache staging')
  }
})

test("Codex command adapters: legacy ownership release is structural and limited to direct absolute prompt Markdown paths", () => {
  const home = join(tmpdir(),'owned-codex-home')
  const bundle = join(home,'plugins','custom-agents')
  const own = join(home,'prompts','dev-cycle.md').split('\\').join('/')
  const edited = join(home,'prompt','edited.md').split('\\').join('/')
  const others = [join(home,'prompts','nested','keep.md'),join(home,'prompts-other','keep.md'),join(home,'prompts','keep.txt'),join(home,'agents','keep.md'),
    'prompts/relative.md',home+'/prompts/../prompts/traversal.md',join(home,'prompts','stream:keep.md')]
  const previous = {plugin:'custom-agents',provider:'codex',files:[own,edited,...others]}
  assert.equal(typeof installerModule.liberarPromptsLegacyCodex,'function','legacy files need an explicit ownership migration')
  assert.deepEqual(installerModule.liberarPromptsLegacyCodex(previous,home,bundle),[own,edited])
  assert.deepEqual(installerModule.liberarPromptsLegacyCodex({...previous,plugin:'foreign'},home,bundle),[])
  assert.deepEqual(installerModule.liberarPromptsLegacyCodex({...previous,provider:'opencode'},home,bundle),[])
  assert.deepEqual(installerModule.liberarPromptsLegacyCodex({...previous,files:'not-an-array'},home,bundle),[])
  assert.deepEqual(installerModule.liberarPromptsLegacyCodex({...previous,files:[null,42,own]},home,bundle),[own])
  assert.deepEqual(installerModule.liberarPromptsLegacyCodex(previous,home),[],'bundle boundary must be explicit')
  assert.deepEqual(installerModule.liberarPromptsLegacyCodex(previous,home,'relative/bundle'),[])
  const historical = join(tmpdir(),'historical-codex-home','prompts','dev-cycle.md')
  const inside = join(bundle,'prompts','keep.md'), sibling = join(bundle+'-sibling','prompt','old.md')
  const boundary = { ...previous, files:[historical,inside,sibling] }
  assert.deepEqual(installerModule.liberarPromptsLegacyCodex(boundary,home,bundle),[historical,sibling],
    'external historical claims are released while separator-bound bundle ownership remains')
  if (process.platform==='win32') assert.deepEqual(installerModule.liberarPromptsLegacyCodex(
    {...previous,files:[inside.toUpperCase().replace(/\.MD$/,'.md')]},home,bundle),[],
    'Windows bundle containment is case-insensitive')
})

test("Codex command adapters: upgrade preserves legacy and personal bytes while uninstall releases only legacy prompt ownership", () => {
  const tmp = tmpProj()
  try {
    const home = join(tmp,'home'), codex = join(home,'.codex'), project = join(tmp,'project'), bin = join(tmp,'bin')
    for (const path of [home,codex,project,bin]) mkdirSync(path,{recursive:true})
    codexFalso(bin)
    const dest = getProvider('codex').destino('project',project)
    mkdirSync(dest,{recursive:true})
    const owned = join(codex,'prompts','dev-cycle.md'), edited = join(codex,'prompt','dev-cycle.md'), personal = join(codex,'prompts','personal.md'), otherOwned = join(dest,'legacy-owned.txt')
    const bytes = new Map([[owned,'legacy generated bytes\n'],[edited,'personal edits to legacy projection\n'],[personal,'untracked personal prompt\n'],[otherOwned,'other inventoried bundle file\n']])
    for (const [path,body] of bytes) {mkdirSync(dirname(path),{recursive:true});writeFileSync(path,body)}
    const norm = path=>path.split('\\').join('/')
    const manPath = join(dest,MANIFEST)
    fixtureManifest(manPath,{plugin:'custom-agents',provider:'codex',scope:'project',files:[owned,edited,otherOwned].map(norm),registro:[],
      artifactHashes:{[norm(otherOwned)]:createHash('sha256').update(bytes.get(otherOwned)).digest('hex')}},{project,home})
    const env = conPath([bin,SIN_CLI].join(delimiter),{HOME:home,USERPROFILE:home,CODEX_HOME:codex})
    const recipe = ['install','-p','codex','--dir',project,'-y']
    const output = cli(recipe,{env,cwd:project})
    assert.match(output,/legacy|legad/i,'upgrade must explain retained personal legacy projections')
    let man = JSON.parse(readFileSync(manPath,'utf8'))
    assert.ok(!man.files.includes(norm(owned)) && !man.files.includes(norm(edited)),'old global prompt claims must be released')
    // Un fichero propio con los bytes registrados que el bundle ya no trae se retira al actualizar
    // (antes seguía en el manifiesto hasta el `uninstall`); liberar los prompts legados no lo toca.
    assert.ok(!man.files.includes(norm(otherOwned)) && !existsSync(otherOwned),'an owned file the bundle no longer ships is retired on upgrade')
    for (const [path,body] of bytes) if (path!==otherOwned) assert.equal(readFileSync(path,'utf8'),body,'upgrade must preserve existing bytes')
    assert.ok(existsSync(join(dest,'interop','codex','command-skills','custom-agents-dev-cycle','SKILL.md')),'installed bundle is missing native adapters')
    for (const name of ['phase1-evaluation.md','phase2-planning.md','phase2-plan-review.md','phase3-subagents.md','phase3-jira.md','phase4-knowledge-gate.md','phase6-close.md']) {
      const relative = join('agent-kits','dev-cycle','references',name)
      assert.equal(readFileSync(join(dest,relative),'utf8'),readFileSync(join(ROOT,relative),'utf8'),
        `installed bundle must retain canonical deferred phase ${name}`)
    }
    cli(recipe,{env,cwd:project})
    const second = JSON.parse(readFileSync(manPath,'utf8'))
    assert.deepEqual(second.files,man.files,'ownership release must be idempotent')
    cli(['uninstall','-p','codex','--dir',project],{env,cwd:project})
    for (const path of [owned,edited,personal]) assert.equal(readFileSync(path,'utf8'),bytes.get(path),'later uninstall must preserve released and untracked personal prompts')
    assert.ok(!existsSync(otherOwned),'normal bundle ownership still participates in uninstall')
  } finally {rmSync(tmp,{recursive:true,force:true})}
})

test("Codex command adapters: home A to B upgrade and uninstall preserve historical prompts and bundle ownership", () => {
  const tmp = tmpProj()
  try {
    const home = join(tmp,'home'), homeA = join(tmp,'codex-home-A'), homeB = join(tmp,'codex-home-B')
    const project = join(tmp,'project'), bin = join(tmp,'bin')
    for (const path of [home,homeA,homeB,project,bin]) mkdirSync(path,{recursive:true})
    codexFalso(bin)
    const envFor = codexHome => conPath([bin,SIN_CLI].join(delimiter),{HOME:home,USERPROFILE:home,CODEX_HOME:codexHome})
    const recipe = ['install','-p','codex','--dir',project,'-y']
    cli(recipe,{env:envFor(homeA),cwd:project})
    const dest = getProvider('codex').destino('project',project), manPath = join(dest,MANIFEST)
    const oldGenerated = join(homeA,'prompts','dev-cycle.md'), oldEdited = join(homeA,'prompt','edited.md')
    const personal = join(homeB,'prompts','personal.md'), bundleOwned = join(dest,'prompts','bundle-owned.md')
    const bodies = new Map([[oldGenerated,'historical generated prompt\n'],[oldEdited,'historical prompt with personal edits\n'],
      [personal,'new home personal prompt\n'],[bundleOwned,'owned Markdown inside current plugin bundle\n']])
    for (const [path,body] of bodies) {mkdirSync(dirname(path),{recursive:true});writeFileSync(path,body)}
    const norm = path=>path.split('\\').join('/')
    const previous = JSON.parse(readFileSync(manPath,'utf8'))
    previous.files.push(...[oldGenerated,oldEdited,bundleOwned].map(norm))
    previous.artifactHashes[norm(bundleOwned)]=createHash('sha256').update(bodies.get(bundleOwned)).digest('hex')
    fixtureManifest(manPath,previous,{project,home})
    cli(recipe,{env:envFor(homeB),cwd:project})
    const upgraded = JSON.parse(readFileSync(manPath,'utf8'))
    for (const [path,body] of bodies) if (path!==bundleOwned) assert.equal(readFileSync(path,'utf8'),body,'home switch upgrade must preserve every existing byte')
    // El Markdown propio con los bytes registrados que el bundle ya no trae se retira al actualizar.
    assert.ok(!existsSync(bundleOwned),'an owned file the bundle no longer ships is retired on upgrade')
    cli(['uninstall','-p','codex','--dir',project],{env:envFor(homeB),cwd:project})
    for (const path of [oldGenerated,oldEdited,personal]) {
      assert.ok(existsSync(path),'B01: uninstall after home A to B upgrade must preserve historical and personal prompts')
      assert.equal(readFileSync(path,'utf8'),bodies.get(path))
    }
    assert.ok(!upgraded.files.includes(norm(oldGenerated)) && !upgraded.files.includes(norm(oldEdited)),
      'historical external prompt claims must be released even when CODEX_HOME changes')
    assert.ok(!upgraded.files.includes(norm(bundleOwned)),'the retired bundle Markdown leaves the manifest')
  } finally {rmSync(tmp,{recursive:true,force:true})}
})

test("Codex command adapters: direct legacy uninstall preserves external edited prompts and retires only bundle ownership", async (t) => {
  for (const scope of ['project','user']) await t.test(scope, () => {
    const tmp = tmpProj()
    try {
      const home = join(tmp,'home'), homeA = join(tmp,'historical-codex-home-A'), homeB = join(tmp,'current-codex-home-B')
      const project = join(tmp,'project'), bin = join(tmp,'bin')
      for (const path of [home,homeA,homeB,project,bin]) mkdirSync(path,{recursive:true})
      codexFalso(bin)
      const dest = scope==='user' ? join(homeB,'plugins','custom-agents') : getProvider('codex').destino('project',project)
      const manPath = join(dest,MANIFEST), internal = join(dest,'prompts','internal.md')
      const historical = [join(homeA,'prompts','dev-cycle.md'),join(homeA,'prompt','edited.md')]
      const current = [join(homeB,'prompts','edited.md'),join(homeB,'prompt','dev-cycle.md')]
      const personal = join(homeB,'prompts','personal.md')
      const bodies = new Map([...historical,...current,personal,internal].map((path,index)=>
        [path,Buffer.from(`consumer edits ${index}: ñ, literal $ARGUMENTS and $$\r\n`,'utf8')]))
      for (const [path,body] of bodies) {mkdirSync(dirname(path),{recursive:true});writeFileSync(path,body)}
      const norm = path=>path.split('\\').join('/')
      fixtureManifest(manPath,{plugin:'custom-agents',provider:'codex',scope,version:'0.0.legacy',
        files:[...historical,...current,internal].map(norm),registro:[],
        artifactHashes:{[norm(internal)]:createHash('sha256').update(bodies.get(internal)).digest('hex')}},{project,home})
      const manifestBytes=readFileSync(manPath)
      const env = conPath([bin,SIN_CLI].join(delimiter),{HOME:home,USERPROFILE:home,CODEX_HOME:homeB})
      const recipe = ['uninstall','-p','codex','--scope',scope,'--dir',project]
      const dryOutput = cli([...recipe,'--dry-run'],{env,cwd:project})
      for (const [path,body] of bodies) assert.deepEqual(readFileSync(path),body,'dry-run must preserve every byte')
      assert.deepEqual(readFileSync(manPath),manifestBytes,'dry-run must preserve legacy manifest bytes')
      const output = cli(recipe,{env,cwd:project})
      for (const path of [...historical,...current,personal]) {
        assert.ok(existsSync(path),'B22-2: direct legacy uninstall must preserve historical/current edited and untracked external prompts')
        assert.deepEqual(readFileSync(path),bodies.get(path),'external prompt bytes must remain exact')
      }
      assert.ok(!existsSync(internal),'owned prompt inside current bundle must uninstall normally')
      assert.ok(!existsSync(manPath),'legacy manifest must retire normally')
      assert.match(dryOutput,/borrar.a 1 fichero\(s\)/,'dry-run must not count external prompts as deletions')
      assert.match(output,/1 fichero\(s\) borrado\(s\)/,'only the internal bundle file may count as deleted')
    } finally {rmSync(tmp,{recursive:true,force:true})}
  })
})

test("Codex: agentes en .codex/agents y marketplace con policy", () => {
  const plan = buildPlan(getProvider("codex"), { root: ROOT, dir: join("/proy"), scope: "project", version: "9.9.9" })
  const agentes = plan.find((s) => s.from === "interop/codex/agents")
  assert.match(agentes.to, /[\\/]\.codex[\\/]agents$/)
  assert.ok(!plan.some((s) => s.from === "interop/codex/prompts"), "default project installation keeps command adapters inside the plugin")
  const mkt = plan.find((s) => s.type === "merge")
  assert.equal(mkt.merge.plugins[0].policy.installation, "AVAILABLE")
  assert.match(mkt.merge.plugins[0].source.path, /^\.\//, "source.path relativo a la raíz del marketplace")
})

test("OpenCode V2: config en raíz, directorio nativo y sin grants ni instructions añadidos", () => {
  const plan = buildPlan(getProvider("opencode"), { root: ROOT, dir: join("/proy"), scope: "project", version: "9.9.9" })
  const merge = plan.find((s) => s.type === "merge")
  assert.match(merge.to, /[\\/]opencode\.json$/)
  assert.ok(!merge.to.includes(".opencode"), "el config de proyecto va en la RAÍZ, no en .opencode/")
  assert.equal(merge.merge.plugins, undefined, "la entrada de `plugins` es nuestra: va por json-set, no por merge")
  const registro = plan.find((s) => s.type === "json-set")
  assert.equal(registro.to, merge.to)
  assert.equal(registro.arrayEntry, true)
  assert.equal(typeof registro.set.plugins, "string")
  assert.equal(merge.merge.permission, undefined)
  assert.equal(merge.merge.permissions, undefined)
  assert.equal(merge.merge.instructions, undefined)
})

test("OpenCode: el adaptador se REGISTRA en `plugin` con la ruta que resuelve al fichero copiado", () => {
  for (const scope of ["project", "user"]) {
    const plan = buildPlan(getProvider("opencode"), { root: ROOT, dir: "/proy", scope, version: "9.9.9" })
    const copia = plan.find((s) => s.type === "copy" && String(s.to).endsWith(ADAPTADOR_OPENCODE))
    const merge = plan.find((s) => s.type === "json-set" && s.arrayEntry)
    const spec = [merge.set.plugins]
    assert.deepEqual(Object.keys(merge.set), ["plugins"], `${scope}: una sola entrada`)
    assert.ok(!spec[0].includes("\\"), `${scope}: la ruta del JSON va con "/"`)
    // OpenCode resuelve un spec con forma de ruta contra la CARPETA DEL CONFIG que lo declara:
    // el destino de esa resolución tiene que ser justo el fichero que acabamos de copiar.
    const baseCfg = dirname(merge.to)
    assert.equal(resolve(baseCfg, spec[0]), resolve(copia.to),
      `${scope}: \`plugin\` apunta a un fichero que el instalador no deja ahí`)
  }
  // Y la forma exacta de cada scope, que es lo que se documenta
  assert.equal(rutaPluginOpencode("/proy/.opencode", "project"), "./.opencode/" + "plugins/" + ADAPTADOR_OPENCODE)
  assert.ok(rutaPluginOpencode(GLOBAL_DIR.opencode, "user").startsWith(GLOBAL_DIR.opencode.split(/[\\/]/).join("/")))
})

test("OpenCode: `plugin` se une sin duplicar y conserva el del usuario; desinstala plugins: retira solo su entrada", () => {
  const proj = tmpProj()
  try {
    writeFileSync(join(proj, "opencode.json"), JSON.stringify({ plugin: ["otro"], plugins: ["./suyo.js"] }))
    cli(["install", "-p", "opencode", "--dir", proj, "-q"])
    const esperada = rutaPluginOpencode(join(proj, ".opencode"), "project")
    const uno = JSON.parse(readFileSync(join(proj, "opencode.json"), "utf8"))
    assert.deepEqual(uno.plugin, ["otro"], "se conserva la configuración previa del usuario")
    assert.deepEqual(uno.plugins, ["./suyo.js", esperada])

    // reinstalar no duplica
    cli(["install", "-p", "opencode", "--dir", proj, "-q"])
    const dos = JSON.parse(readFileSync(join(proj, "opencode.json"), "utf8"))
    assert.deepEqual(dos.plugins, uno.plugins, "reinstalar duplicó la entrada")

    // el fichero registrado existe de verdad (si no, OpenCode falla al arrancar)
    assert.ok(existsSync(resolve(proj, esperada)), "`plugin` apunta a un fichero que no está")

    const out = cli(["uninstall", "-p", "opencode", "--dir", proj])
    assert.doesNotMatch(out, /aún tiene/, "retirada la entrada, no hay nada colgando de lo que avisar")
    const tras = JSON.parse(readFileSync(join(proj, "opencode.json"), "utf8"))
    assert.deepEqual(tras.plugins, ["./suyo.js"], "uninstall tiene que retirar SU entrada (el adaptador ya no existe) y conservar las del usuario")
    assert.deepEqual(tras.plugin, ["otro"], "uninstall tocó una config que es del usuario")
  } finally {
    rmSync(proj, { recursive: true, force: true })
  }
})

test("OpenCode: desinstala plugins — sin entradas del usuario la lista que creó desaparece y una editada se conserva", () => {
  const proj = tmpProj()
  try {
    writeFileSync(join(proj, "opencode.json"), JSON.stringify({ model: "x" }))
    cli(["install", "-p", "opencode", "--dir", proj, "-q"])
    cli(["install", "-p", "opencode", "--dir", proj, "-q"])   // la 2.ª pasada no adopta la lista como del usuario
    cli(["uninstall", "-p", "opencode", "--dir", proj, "-q"])
    const tras = JSON.parse(readFileSync(join(proj, "opencode.json"), "utf8"))
    assert.equal(tras.plugins, undefined, "la lista `plugins` la creó el instalador: vacía no se deja")
    assert.equal(tras.model, "x")

    // Una entrada que el usuario cambió ya no es la nuestra: se conserva tal cual.
    cli(["install", "-p", "opencode", "--dir", proj, "-q"])
    const esperada = rutaPluginOpencode(join(proj, ".opencode"), "project")
    const cfg = JSON.parse(readFileSync(join(proj, "opencode.json"), "utf8"))
    cfg.plugins = cfg.plugins.map((x) => (x === esperada ? `${esperada}?v=2` : x))
    writeFileSync(join(proj, "opencode.json"), JSON.stringify(cfg))
    cli(["uninstall", "-p", "opencode", "--dir", proj, "-q"])
    assert.deepEqual(JSON.parse(readFileSync(join(proj, "opencode.json"), "utf8")).plugins, [`${esperada}?v=2`])

    // Una entrada exacta que el manifiesto no apuntaba (instalación de una versión anterior) se avisa.
    const nota = getProvider("opencode").notaDesinstalar
    assert.equal(nota("project", proj), null, "una entrada que no es la nuestra no merece aviso")
    writeFileSync(join(proj, "opencode.json"), JSON.stringify({ plugins: [esperada] }))
    assert.match(nota("project", proj), /aún tiene/)
  } finally {
    rmSync(proj, { recursive: true, force: true })
  }
})

// Un instalador anterior a T-03 escribía `plugins` con un `merge` que el manifiesto no apuntaba. Para
// reproducirlo se instala y se re-firma el manifiesto sin el apunte `json-set` de `opencode.json`:
// queda lo que deja la versión antigua (la entrada en `plugins` y un registro que no la menciona).
function opencodeAnterior(proj, previo) {
  if (previo) writeFileSync(join(proj, "opencode.json"), JSON.stringify(previo))
  cli(["install", "-p", "opencode", "--dir", proj, "-q"])
  const manPath = join(proj, ".opencode", MANIFEST)
  const { ownership, ...man } = JSON.parse(readFileSync(manPath, "utf8"))
  man.registro = (man.registro || []).filter((e) => e["json-set"] !== join(proj, "opencode.json"))
  fixtureManifest(manPath, man, { project: proj })
}

test("OpenCode: desinstala plugins tras actualizar desde un instalador que no apuntaba la entrada, como una instalación limpia", () => {
  const proj = tmpProj()
  try {
    opencodeAnterior(proj, { model: "x" })
    const esperada = rutaPluginOpencode(join(proj, ".opencode"), "project")
    assert.deepEqual(JSON.parse(readFileSync(join(proj, "opencode.json"), "utf8")).plugins, [esperada])
    cli(["install", "-p", "opencode", "--dir", proj, "-q"])   // la actualización a T-03
    cli(["uninstall", "-p", "opencode", "--dir", proj, "-q"])
    const tras = JSON.parse(readFileSync(join(proj, "opencode.json"), "utf8"))
    assert.equal(tras.plugins, undefined,
      "la lista solo tenía nuestra entrada y la creó el instalador anterior: no se deja un `plugins: []`")
    assert.equal(tras.model, "x")

    // Con entradas del usuario la lista es suya: se retira solo la nuestra.
    const otro = tmpProj()
    try {
      opencodeAnterior(otro, { plugins: ["./suyo.js"] })
      cli(["install", "-p", "opencode", "--dir", otro, "-q"])
      cli(["uninstall", "-p", "opencode", "--dir", otro, "-q"])
      assert.deepEqual(JSON.parse(readFileSync(join(otro, "opencode.json"), "utf8")).plugins, ["./suyo.js"])
    } finally {
      rmSync(otro, { recursive: true, force: true })
    }
  } finally {
    rmSync(proj, { recursive: true, force: true })
  }
})

test("conflicto de edicion: uninstall conserva en el manifiesto lo pendiente y repetirlo lo termina", () => {
  const proj = tmpProj()
  try {
    const cfg = join(proj, "opencode.json")
    writeFileSync(cfg, JSON.stringify({ model: "x" }))
    cli(["install", "-p", "opencode", "--dir", proj, "-q"])
    const manPath = join(proj, ".opencode", MANIFEST)
    const esperada = rutaPluginOpencode(join(proj, ".opencode"), "project")
    // Una edición del usuario entre leer `opencode.json` y publicar el temporal: conflicto.
    const wrapper = `import fs from 'node:fs';import {syncBuiltinESMExports} from 'node:module';import {pathToFileURL} from 'node:url';
      const original=fs.openSync;let editado=false;
      fs.openSync=(path,...args)=>{if(!editado && String(path).startsWith(${JSON.stringify(cfg + ".tmp-")})){editado=true;
        const v=JSON.parse(fs.readFileSync(${JSON.stringify(cfg)},'utf8'));v.theme='suyo';fs.writeFileSync(${JSON.stringify(cfg)},JSON.stringify(v));}
        return original(path,...args);};
      syncBuiltinESMExports();await import(pathToFileURL(process.argv[1]).href);`
    const out = cli(["uninstall", "-p", "opencode", "--dir", proj], { beforeImport: wrapper })
    assert.match(out, /vuelve a ejecutar uninstall/)
    const conflicto = JSON.parse(readFileSync(cfg, "utf8"))
    assert.equal(conflicto.theme, "suyo", "la edición concurrente no se pisa")
    assert.deepEqual(conflicto.plugins, [esperada])
    assert.ok(existsSync(manPath), "sin manifiesto, «vuelve a ejecutar uninstall» ya no puede quitar la entrada")
    assert.equal(existsSync(join(proj, ".opencode", "plugins", ADAPTADOR_OPENCODE)), false, "lo ya deshecho se queda deshecho")

    cli(["uninstall", "-p", "opencode", "--dir", proj, "-q"])
    const tras = JSON.parse(readFileSync(cfg, "utf8"))
    assert.equal(tras.plugins, undefined, "el reintento termina lo pendiente")
    assert.equal(tras.theme, "suyo")
    assert.equal(tras.model, "x")
    assert.equal(existsSync(manPath), false, "todo deshecho: el manifiesto ya sobra")
  } finally {
    rmSync(proj, { recursive: true, force: true })
  }
})

test("scope user apunta al directorio global de cada runtime", () => {
  for (const p of PROVIDERS) {
    const dest = p.destino("user", "/proy")
    assert.ok(dest.startsWith(homedir()), `${p.id}: scope user debería vivir en $HOME`)
  }
  assert.ok(GLOBAL_DIR.opencode.includes(".config"), "el global de OpenCode es ~/.config/opencode")
})

test("ficherosDe enumera árboles y excluye caché de python", () => {
  const fs_ = ficherosDe("skills", "/dst")
  assert.ok(fs_.length > 50, "skills debería traer muchos ficheros")
  assert.ok(!fs_.some((f) => f.includes("__pycache__") || f.endsWith(".pyc")))
  assert.deepEqual(ficherosDe("no-existe-nada", "/dst"), [])
})

test("el panel viaja con sus assets y Chart.js vendorizado", () => {
  const dst = join("/dst", "skills", "plugin-panel", "assets")
  const fs_ = ficherosDe(join("skills", "plugin-panel", "assets"), dst).map((f) => f.replaceAll("\\", "/"))
  for (const rel of ["panel.css", "panel-core.js", "vendor/chart.js/chart.umd.min.js", "vendor/chart.js/PROVENANCE.json", "vendor/chart.js/LICENSE.md"]) {
    assert.ok(fs_.some((f) => f.endsWith("/assets/" + rel)), `falta assets/${rel} en lo que copia el instalador`)
  }
  const proj = tmpProj()
  try {
    cli(["install", "-p", "claude-code", "--mode", "copy", "-y", "--dir", proj, "-q"])
    for (const rel of ["panel.css", "vendor/chart.js/chart.umd.min.js", "vendor/chart.js/PROVENANCE.json"]) {
      assert.ok(existsSync(join(proj, ".claude", "skills", "plugin-panel", "assets", ...rel.split("/"))), `no se instaló assets/${rel}`)
    }
  } finally { rmSync(proj, { recursive: true, force: true }) }
})

// ------------------------------------------------------------------ end to end

test('retirar artefacto conocido conserva config ajena y es idempotente y dry-run seguro', () => {
  const dir = tmpProj()
  try {
    const old = join(dir, 'adapter.js'), config = join(dir, 'opencode.json')
    const body = 'known owned adapter\n'
    writeFileSync(old, body.replaceAll('\n', '\r\n'))
    writeFileSync(config, JSON.stringify({ plugin: ['old-owned', 'other'], instructions: ['own-index', 'AGENTS.md'], permissions: [{ effect: 'deny' }] }))
    const step = { to: old, sha256: [createHash('sha256').update(body).digest('hex')], config: { to: config, remove: { plugin: ['old-owned'], instructions: ['own-index'] } } }
    installerModule.retirarArtefacto(step, dir, true)
    assert.ok(existsSync(old))
    assert.equal(JSON.parse(readFileSync(config)).plugin.length, 2)
    assert.equal(installerModule.retirarArtefacto(step, dir, false), true)
    assert.equal(existsSync(old), false)
    assert.deepEqual(JSON.parse(readFileSync(config)), { plugin: ['other'], instructions: ['AGENTS.md'], permissions: [{ effect: 'deny' }] })
    assert.equal(installerModule.retirarArtefacto(step, dir, false), true)
  } finally { rmSync(dir, { recursive: true, force: true }) }
})

test('retirar preserva un artefacto modificado y rechaza rutas fuera del destino', () => {
  const dir = tmpProj()
  try {
    const old = join(dir, 'adapter.js')
    writeFileSync(old, 'local changes')
    const step = { to: old, sha256: ['not-the-hash'] }
    assert.equal(installerModule.retirarArtefacto(step, dir, false), false)
    assert.equal(readFileSync(old, 'utf8'), 'local changes')
    assert.throws(() => installerModule.retirarArtefacto({ ...step, to: resolve(dir, '..', 'outside') }, dir, false), /destino|scope|fuera/i)
  } finally { rmSync(dir, { recursive: true, force: true }) }
})

test('retirar rechaza junctions y enlaces duros y conserva copia ante config inválida', () => {
  const dir = tmpProj(), outside = tmpProj()
  try {
    const body = 'owned\n', hash = createHash('sha256').update(body).digest('hex')
    const target = join(outside, 'old.js'); writeFileSync(target, body)
    const junction = join(dir, 'linked')
    symlinkSync(outside, junction, process.platform === 'win32' ? 'junction' : 'dir')
    assert.throws(() => installerModule.retirarArtefacto({ to: join(junction, 'old.js'), sha256: [hash] }, dir), /destino real/)
    assert.equal(readFileSync(target, 'utf8'), body)
    const hard = join(dir, 'hard.js'); linkSync(target, hard)
    assert.throws(() => installerModule.retirarArtefacto({ to: hard, sha256: [hash] }, dir), /no regular/)
    const own = join(dir, 'old.js'); writeFileSync(own, body)
    const cfg = join(dir, 'opencode.json'); writeFileSync(cfg, '{broken')
    assert.throws(() => installerModule.retirarArtefacto({ to: own, sha256: [hash], config: { to: cfg, remove: { plugin: ['old'] } } }, dir), /JSON/)
    assert.equal(readFileSync(own, 'utf8'), body)
    assert.equal(readFileSync(cfg, 'utf8'), '{broken')
  } finally { rmSync(dir, { recursive: true, force: true }); rmSync(outside, { recursive: true, force: true }) }
})

test("install → idempotente → uninstall preciso", () => {
  const proj = tmpProj()
  try {
    // 1) instalar
    cli(["install", "-p", "opencode", "--dir", proj, "-q"])
    const man = JSON.parse(readFileSync(join(proj, ".opencode", MANIFEST), "utf8"))
    assert.equal(man.provider, "opencode")
    assert.ok(man.files.length > 100, "el manifiesto debe listar lo instalado")
    assert.ok(existsSync(join(proj, ".opencode", "agents", "custom-agents-reviewer.md")))
    assert.ok(existsSync(join(proj, ".opencode", "plugins", ADAPTADOR_OPENCODE, "index.js")))
    assert.ok(existsSync(join(proj, "opencode.json")))
    // El manifiesto viaja también: `/doctor` lee `<raíz>/.claude-plugin/plugin.json` para decir la
    // versión instalada y OpenCode no tiene otro origen (sin él salía «sin campo `version`» con el
    // remedio de añadir un campo a un fichero que no existía).
    const manif = JSON.parse(readFileSync(join(proj, ".opencode", ".claude-plugin", "plugin.json"), "utf8"))
    assert.equal(manif.version, VERSION, "el manifiesto no viaja a OpenCode o su versión diverge")

    // 2) idempotencia: reinstalar no cambia el recuento ni duplica instructions
    cli(["install", "-p", "opencode", "--dir", proj, "-q"])
    const man2 = JSON.parse(readFileSync(join(proj, ".opencode", MANIFEST), "utf8"))
    assert.deepEqual(man2.files, man.files, "reinstalar cambió la lista de ficheros")
    const cfg = JSON.parse(readFileSync(join(proj, "opencode.json"), "utf8"))
    assert.equal(cfg.instructions, undefined, "V2 no carga instructions: el contexto llega por hook")
    assert.equal(cfg.plugins.length, 1)

    // 3) un fichero ajeno en una carpeta nuestra debe sobrevivir
    const ajeno = join(proj, ".opencode", "plugins", "mi-plugin.js")
    writeFileSync(ajeno, "// mío\n")

    // 4) desinstalar
    cli(["uninstall", "-p", "opencode", "--dir", proj, "-q"])
    assert.ok(existsSync(ajeno), "uninstall borró un fichero que no era suyo")
    assert.ok(existsSync(join(proj, "opencode.json")), "uninstall borró la config del usuario")
    assert.ok(!existsSync(join(proj, ".opencode", "agents", "custom-agents-reviewer.md")))
    assert.ok(!existsSync(join(proj, ".opencode", ".claude-plugin", "plugin.json")),
      "uninstall dejó el manifiesto huérfano")
    assert.ok(!existsSync(join(proj, ".opencode", MANIFEST)))
  } finally {
    rmSync(proj, { recursive: true, force: true })
  }
})

test("--dry-run no escribe nada", () => {
  const proj = tmpProj()
  try {
    const out = cli(["install", "-p", "opencode", "--dir", proj, "--dry-run"])
    assert.match(out, /dry-run/)
    assert.ok(!existsSync(join(proj, ".opencode")), "dry-run creó ficheros")
    assert.ok(!existsSync(join(proj, "opencode.json")), "dry-run tocó la config")
  } finally {
    rmSync(proj, { recursive: true, force: true })
  }
})

test("no pisa el bloque permission del usuario y lo avisa", () => {
  const proj = tmpProj()
  try {
    const previo = { instructions: ["AGENTS.md"], permission: { skill: { "internal-*": "deny" } } }
    writeFileSync(join(proj, "opencode.json"), JSON.stringify(previo))
    const out = cli(["install", "-p", "opencode", "--dir", proj])
    const cfg = JSON.parse(readFileSync(join(proj, "opencode.json"), "utf8"))
    assert.deepEqual(cfg.permission, previo.permission, "se tocó la política de permisos del usuario")
    assert.ok(cfg.instructions.includes("AGENTS.md"), "se perdió una instruction del usuario")
    assert.equal(cfg.instructions.length, 1)
  } finally {
    rmSync(proj, { recursive: true, force: true })
  }
})

test("errores de uso: proveedor inválido y scope inválido salen con 2", () => {
  for (const args of [["install", "-p", "eclipse"], ["install", "-p", "codex", "--scope", "galaxia"]]) {
    assert.throws(() => cli([...args, "--dry-run"]), (e) => e.status === 2, `debería fallar: ${args}`)
  }
})

test("status y list funcionan sin nada instalado", () => {
  const proj = tmpProj()
  try {
    assert.match(cli(["status", "--dir", proj]), /sin instalar/)
    const l = cli(["list"])
    for (const id of IDS) assert.match(l, new RegExp(id))
  } finally {
    rmSync(proj, { recursive: true, force: true })
  }
})

// ================================================================== T-05 · `status` registrado
//
// Copiar ficheros no es instalar: `status` tiene que leer los MISMOS ficheros que el runtime lee
// al arrancar. Es el falso positivo de `/doctor` visto desde el instalador.

test("leerRegistro: lee los ficheros del runtime y un fichero ajeno roto no lo tumba", () => {
  const proj = tmpProj()
  try {
    const json = join(proj, "settings.json")
    assert.equal(leerRegistro([{ fichero: json, tipo: "json-prefijo", ruta: "enabledPlugins", prefijo: "custom-agents@" }]).registrado, false,
      "sin fichero no hay registro")
    writeFileSync(json, "{ esto no es json")
    assert.equal(leerRegistro([{ fichero: json, tipo: "json-prefijo", ruta: "enabledPlugins", prefijo: "custom-agents@" }]).registrado, false)
    writeFileSync(json, JSON.stringify({ enabledPlugins: { "custom-agents@daycry": false } }))
    assert.equal(leerRegistro([{ fichero: json, tipo: "json-prefijo", ruta: "enabledPlugins", prefijo: "custom-agents@" }]).registrado, false,
      "`false` es justo lo contrario de estar registrado")
    writeFileSync(json, JSON.stringify({ enabledPlugins: { "custom-agents@daycry": true } }))
    const hit = leerRegistro([{ fichero: json, tipo: "json-prefijo", ruta: "enabledPlugins", prefijo: "custom-agents@" }])
    assert.ok(hit.registrado && hit.donde === json)

    const toml = join(proj, "config.toml")
    const desc = [{ fichero: toml, tipo: "toml-verdadero", ruta: 'plugins."custom-agents@daycry".enabled' }]
    writeFileSync(toml, '[plugins."custom-agents@daycry"]\nenabled = false\n')
    assert.equal(leerRegistro(desc).registrado, false)
    writeFileSync(toml, '[plugins."custom-agents@daycry"]\nenabled = true\n')
    assert.equal(leerRegistro(desc).registrado, true)
  } finally {
    rmSync(proj, { recursive: true, force: true })
  }
})

test("status: `--mode copy` dice «registrado: no» y el plugin registrado dice «sí»", () => {
  const proj = tmpProj()
  const cfg = tmpProj()
  const env = { ...process.env, NO_COLOR: "1", CLAUDE_CONFIG_DIR: cfg }
  try {
    cli(["install", "-p", "claude-code", "--mode", "copy", "-y", "--dir", proj, "-q"], { env })
    const copia = cli(["status", "--dir", proj], { env })
    assert.match(copia, /project\/copy: v/, "el manifiesto del copy sigue saliendo")
    assert.match(copia, /project: registrado: no/, "un bundle copiado NO está registrado")

    // el registro que escribe el modo plugin (scope project): `.claude/settings.json`
    writeFileSync(join(proj, ".claude", "settings.json"),
      JSON.stringify({ enabledPlugins: { "custom-agents@daycry": true } }))
    assert.match(cli(["status", "--dir", proj], { env }), /project: registrado: sí/)
  } finally {
    for (const d of [proj, cfg]) rmSync(d, { recursive: true, force: true })
  }
})

test("status: Codex y OpenCode también dicen si el runtime los tiene dados de alta", () => {
  const proj = tmpProj()
  try {
    cli(["install", "-p", "opencode", "--dir", proj, "-q"])
    assert.match(cli(["status", "--dir", proj]), /project: registrado: sí/,
      "OpenCode: el adaptador queda en `plugin` de opencode.json")

    const proj2 = tmpProj()
    try {
      const bin=join(proj2,'bin');mkdirSync(bin);codexFalso(bin)
      const env=conPath([bin,SIN_CLI].join(delimiter),{HOME:SUITE_HOME,USERPROFILE:SUITE_HOME})
      cli(["install", "-p", "codex", "--dir", proj2, "-q"],{env})
      const s = cli(["status", "--dir", proj2],{env})
      assert.match(s, /project: registrado: sí/, "Codex: `enabled = true` en config.toml")
      // y si el usuario lo apaga, `status` lo dice: es la única fuente de verdad del runtime
      const toml = join(proj2, ".codex", "config.toml")
      writeFileSync(toml, readFileSync(toml, "utf8").replace("enabled = true", "enabled = false"))
      assert.match(cli(["status", "--dir", proj2],{env}), /project: registrado: no/)
    } finally {
      rmSync(proj2, { recursive: true, force: true })
    }
  } finally {
    rmSync(proj, { recursive: true, force: true })
  }
})

test("uninstall sin manifiesto avisa y sale con 1", () => {
  const proj = tmpProj()
  try {
    assert.throws(() => cli(["uninstall", "-p", "opencode", "--dir", proj]), (e) => e.status === 1)
  } finally {
    rmSync(proj, { recursive: true, force: true })
  }
})

test("la versión del paquete npm no diverge del manifiesto del plugin", () => {
  const pkg = JSON.parse(readFileSync(join(ROOT, "package.json"), "utf8"))
  const plug = JSON.parse(readFileSync(join(ROOT, ".claude-plugin", "plugin.json"), "utf8"))
  assert.equal(pkg.version, plug.version, "package.json y plugin.json con versiones distintas")
  assert.equal(pkg.bin["custom-agents"], "install/install.mjs")
  // Lo que se publica tiene que incluir lo que el instalador copia.
  for (const p of ["install/", "skills/", "agent-kits/", "hooks/", "interop/", ".codex-plugin/"]) {
    assert.ok(pkg.files.includes(p), `package.json files: falta ${p}`)
  }
})

// ================================================================== T-01 · menú interactivo
//
// El multiselect se prueba por su REDUCTOR (función pura): no hace falta una terminal para saber
// qué marca cada tecla, que es lo único que puede estropearse al elegir proveedores.

const ids3 = ["claude-code", "codex", "opencode"]

test("reducirTecla: mover y marcar con espacio", () => {
  let e = estadoInicial(ids3, [])
  e = reducirTecla(e, "down")
  e = reducirTecla(e, "space")
  assert.deepEqual(e.marcados, [false, true, false], "espacio marca la fila del cursor")
  e = reducirTecla(e, "space")
  assert.deepEqual(e.marcados, [false, false, false], "espacio desmarca")
  e = reducirTecla(e, "up")
  assert.equal(e.cursor, 0)
  e = reducirTecla(e, "up")
  assert.equal(e.cursor, 2, "el cursor da la vuelta")
  assert.equal(reducirTecla(e, "j").cursor, 0, "j = abajo")
  assert.equal(reducirTecla(e, "k").cursor, 1, "k = arriba")
})

test("reducirTecla: `a` marca todos, `i` invierte, Enter devuelve solo los marcados", () => {
  let e = estadoInicial(ids3, [])
  assert.deepEqual(reducirTecla(e, "a").marcados, [true, true, true])
  e = reducirTecla(e, "space")            // marca claude-code
  assert.deepEqual(reducirTecla(e, "i").marcados, [false, true, true], "i invierte")
  const fin = reducirTecla(e, "return")
  assert.deepEqual(fin.fin.sel, ["claude-code"], "Enter devuelve SOLO lo marcado")
  assert.equal(reducirTecla(estadoInicial(ids3, []), "return").fin.sel.length, 0)
})

test("reducirTecla: Esc, q y Ctrl-C cancelan; una tecla cualquiera no hace nada", () => {
  const e = estadoInicial(ids3, ["codex"])
  for (const t of ["escape", "q", "ctrl-c"]) {
    assert.deepEqual(reducirTecla(e, t).fin, { cancelado: true }, `${t} tiene que cancelar`)
  }
  assert.equal(reducirTecla(e, "z"), e, "una tecla desconocida devuelve el MISMO estado")
})

test("estadoInicial: preselección = lo que se le pase (detectados ∪ claude-code)", () => {
  const pre = [...new Set([...["codex"], "claude-code"])]
  const e = estadoInicial(ids3, pre)
  assert.deepEqual(e.marcados, [true, true, false], "claude-code va marcado aunque no se detecte")
  assert.equal(e.cursor, 0)
  assert.equal(e.fin, null)
})

test("nombreTecla traduce lo que da readline al vocabulario del reductor", () => {
  assert.equal(nombreTecla(" ", { name: "space" }), "space")
  assert.equal(nombreTecla(" ", undefined), "space")
  assert.equal(nombreTecla("\r", { name: "return" }), "return")
  assert.equal(nombreTecla("\u0003", { name: "c", ctrl: true }), "ctrl-c")
  assert.equal(nombreTecla("j", { name: "j" }), "j")
})

test("el banner no sale donde estorba: --help, --version, status, list y CI", () => {
  const trozo = "\\___/"   // una línea del wordmark
  for (const args of [["--help"], ["--version"], ["status"], ["list"]]) {
    assert.ok(!cli(args).includes(trozo), `${args[0]} no debe pintar el banner`)
  }
  const conCi = cli(["install", "--all", "--dry-run"], { env: conPath(process.env.PATH, { CI: "1" }) })
  assert.ok(!conCi.includes(trozo), "con CI=1 no se pinta el banner")
})

// ================================================================== T-02 · Claude Code como plugin

const planClaude = (extra = {}) =>
  buildPlan(getProvider("claude-code"), { root: ROOT, dir: "/proy", scope: "user", version: "9.9.9", ...extra })

test("Claude Code con CLI: el plan son los dos comandos oficiales", () => {
  const plan = planClaude({ cli: { claude: true } })
  assert.deepEqual(plan.map((p) => p.type), ["exec", "exec"])
  assert.deepEqual(plan[0].args, ["plugin", "marketplace", "add", "daycry/custom-agents", "--scope", "user"])
  assert.equal(plan[0].siFalla, "aviso", "si el marketplace ya estaba, se sigue")
  assert.deepEqual(plan[1].args, ["plugin", "install", "custom-agents@daycry", "--scope", "user", "--yes"])
  assert.deepEqual(plan[1].deshacer, ["claude", "plugin", "uninstall", "custom-agents@daycry", "--scope", "user"])
  // --source cambia la fuente del marketplace (desarrollo)
  assert.equal(planClaude({ cli: { claude: true }, source: "./mi-clon" })[0].args[3], "./mi-clon")
})

test("Claude Code sin CLI: copias + las tres claves del registro, bajo CLAUDE_CONFIG_DIR", () => {
  const cfg = join(tmpdir(), "ca-cfg-plan")
  const previo = process.env.CLAUDE_CONFIG_DIR
  process.env.CLAUDE_CONFIG_DIR = cfg
  try {
    const plan = planClaude({ cli: { claude: false } })
    const sets = plan.filter((p) => p.type === "json-set")
    assert.equal(sets.length, 3)
    assert.deepEqual(sets.map((s) => s.to), [
      join(cfg, "plugins", "known_marketplaces.json"),
      join(cfg, "plugins", "installed_plugins.json"),
      join(cfg, "settings.json"),
    ])
    assert.equal(sets[0].set.daycry.source.repo, "daycry/custom-agents")
    assert.equal(sets[1].set.version, 2)
    assert.equal(sets[1].set["plugins.custom-agents@daycry"][0].version, "9.9.9")
    assert.equal(sets[2].set["enabledPlugins.custom-agents@daycry"], true)
    const copias = plan.filter((p) => p.type === "copy")
    assert.ok(copias.some((c) => c.to === join(cfg, "plugins", "marketplaces", "daycry", "hooks")))
    assert.ok(copias.some((c) => c.to === join(cfg, "plugins", "cache", "daycry", "custom-agents", "9.9.9", "agents")))
    assert.ok(copias.some((c) => c.from === "package.json"), "el marketplace necesita el package.json")
    assert.ok(copias[0].aviso.includes("PATH"), "el respaldo sin CLI tiene que decirse")
    // scope project: los ajustes van al .claude del proyecto y declara el marketplace extra
    const proj = buildPlan(getProvider("claude-code"),
      { root: ROOT, dir: join("/proy"), scope: "project", version: "9.9.9", cli: { claude: false } })
    const ajustes = proj.filter((p) => p.type === "json-set").at(-1)
    assert.match(ajustes.to, /[\\/]proy[\\/]\.claude[\\/]settings\.json$/)
    assert.equal(ajustes.set["extraKnownMarketplaces.daycry"].source.repo, "daycry/custom-agents")
  } finally {
    if (previo === undefined) delete process.env.CLAUDE_CONFIG_DIR
    else process.env.CLAUDE_CONFIG_DIR = previo
  }
})

test("--mode copy reproduce el plan de siempre, con el aviso de lo que se pierde", () => {
  const plan = buildPlan(getProvider("claude-code"),
    { root: ROOT, dir: join("/proy"), scope: "project", version: "9.9.9", modo: "copy" })
  assert.deepEqual(plan.map((p) => p.from), PAYLOAD_CLAUDE)
  for (const paso of plan) {
    assert.equal(paso.type, "copy")
    assert.equal(paso.to, join("/proy", ".claude", paso.from))
  }
  assert.match(plan[0].aviso, /hooks y statusline NO se registran/)
  assert.equal(getProvider("claude-code").destino("project", "/proy", "copy"), join("/proy", ".claude"))
})

test("Claude Code sin CLI: registro real, idempotente y desinstalable sin tocar lo del usuario", () => {
  const tmp = tmpProj()
  try {
    const cfg = join(tmp, "claude"), hogar = join(tmp, "home")
    mkdirSync(cfg, { recursive: true })
    mkdirSync(hogar, { recursive: true })
    // Lo que el usuario ya tenía: ni una clave se puede perder.
    writeFileSync(join(cfg, "settings.json"),
      JSON.stringify({ model: "opus", enabledPlugins: { "otro@mkt": true } }, null, 2))
    const env = conPath(SIN_CLI, { CLAUDE_CONFIG_DIR: cfg, HOME: hogar, USERPROFILE: hogar })
    cli(["install", "-p", "claude-code", "--scope", "user", "-y", "-q"], { env })

    const km = JSON.parse(readFileSync(join(cfg, "plugins", "known_marketplaces.json"), "utf8"))
    assert.equal(km.daycry.source.repo, "daycry/custom-agents")
    assert.equal(km.daycry.installLocation, join(cfg, "plugins", "marketplaces", "daycry"))
    const ip = JSON.parse(readFileSync(join(cfg, "plugins", "installed_plugins.json"), "utf8"))
    assert.equal(ip.version, 2)
    assert.equal(ip.plugins["custom-agents@daycry"][0].scope, "user")
    assert.equal(ip.plugins["custom-agents@daycry"][0].version, VERSION)
    const st = JSON.parse(readFileSync(join(cfg, "settings.json"), "utf8"))
    assert.equal(st.enabledPlugins["custom-agents@daycry"], true)
    assert.equal(st.model, "opus", "json-set pisó una clave que no era suya")
    assert.equal(st.enabledPlugins["otro@mkt"], true, "json-set se cargó otro plugin del usuario")
    assert.ok(existsSync(join(cfg, "plugins", "cache", "daycry", "custom-agents", VERSION, "hooks", "hooks.json")),
      "el plugin tiene que quedar en la caché que Claude Code lee")

    // Idempotencia: segunda pasada, MISMOS bytes (las marcas de tiempo no cuentan como cambio).
    const leer = () => ["plugins/known_marketplaces.json", "plugins/installed_plugins.json", "settings.json"]
      .map((f) => readFileSync(join(cfg, ...f.split("/")), "utf8"))
    const antes = leer()
    cli(["install", "-p", "claude-code", "--scope", "user", "-y", "-q"], { env })
    assert.deepEqual(leer(), antes, "reinstalar reescribió el registro")

    // Desinstalar quita SOLO las claves que puso, y ni un fichero del usuario.
    cli(["uninstall", "-p", "claude-code", "--scope", "user", "-q"], { env })
    const st2 = JSON.parse(readFileSync(join(cfg, "settings.json"), "utf8"))
    assert.ok(!("custom-agents@daycry" in st2.enabledPlugins))
    assert.equal(st2.enabledPlugins["otro@mkt"], true)
    assert.equal(st2.model, "opus")
    // `installed_plugins.json` y `known_marketplaces.json` NO existían antes de instalar: el
    // manifiesto lo anota (`creado`) y, al quedarse sin nada nuestro, se van enteros en vez de
    // dejar un `{"version":2,"plugins":{}}` que el usuario nunca tuvo. Ver el test de `creado`
    // para el caso contrario (fichero preexistente → `version` se respeta).
    assert.ok(!existsSync(join(cfg, "plugins", "installed_plugins.json")),
      "el registro lo creó el instalador y se ha quedado vacío: no se deja")
    assert.ok(JSON.parse(readFileSync(join(cfg,'plugins','known_marketplaces.json'),'utf8')).daycry)
    assert.ok(existsSync(join(cfg, "plugins", "cache", "daycry", "custom-agents", VERSION, "hooks", "hooks.json")),
      'The authenticated user cache is shared and survives instance uninstall.')
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

// ================================================================== T-03 · Codex: TOML y CLI

test("ponerToml: crea la tabla si no está y respeta el resto del fichero", () => {
  assert.equal(ponerToml("", "features", "hooks", true), "[features]\nhooks = true\n")
  const previo = "# mi config\nmodel = \"gpt-5\"\n\n[tui]\ntheme = \"dark\"\n"
  const out = ponerToml(previo, 'plugins."custom-agents@daycry"', "enabled", true)
  assert.ok(out.startsWith(previo), "no se puede reescribir una sola línea de lo que ya había")
  assert.equal(out, previo + "\n[plugins.\"custom-agents@daycry\"]\nenabled = true\n")
})

test("ponerToml: cambia la clave que ya existe y deja el resto byte a byte", () => {
  const previo = "[features]\n# comentario del usuario\nweb_search = true\nhooks = false\n\n[tui]\ntheme = \"dark\"\n"
  const out = ponerToml(previo, "features", "hooks", true)
  assert.equal(out, previo.replace("hooks = false", "hooks = true"))
  assert.equal(ponerToml(out, "features", "hooks", true), out, "idempotente")
})

test("ponerToml: añade la clave al final de SU tabla, no del fichero", () => {
  const previo = "[features]\nweb_search = true\n\n[tui]\ntheme = \"dark\"\n"
  const out = ponerToml(previo, "features", "hooks", true)
  assert.equal(out, "[features]\nweb_search = true\nhooks = true\n\n[tui]\ntheme = \"dark\"\n")
  // CRLF y fichero sin salto final: tampoco se normaliza nada
  assert.equal(ponerToml("[features]\r\nweb_search = true", "features", "hooks", true),
    "[features]\r\nweb_search = true\r\nhooks = true\r\n")
})

test("versionSuficiente compara como un humano, no como una cadena", () => {
  assert.equal(versionSuficiente("0.130.0", "0.128.0"), true)
  assert.equal(versionSuficiente("0.9.0", "0.128.0"), false, "0.9 < 0.128 (no es texto)")
  assert.equal(versionSuficiente("0.128.0", "0.128.0"), true)
  assert.equal(versionSuficiente("1.0.0", "0.128.0"), true)
  assert.equal(versionSuficiente(null, "0.128.0"), false)
})

test("Codex: el plan user registra marketplace y habilita solo tras native add", () => {
  const plan = buildPlan(getProvider("codex"), { root: ROOT, dir: "/proy", scope: "user", version: "9.9.9" })
  const ex = plan.find((p) => p.type === "exec")
  assert.equal(ex.cmd, "codex")
  assert.deepEqual(ex.args.slice(0, 3), ["plugin", "marketplace", "add"])
  // Codex espera la RAÍZ del marketplace (el padre de `.agents/`): ahí busca el manifiesto
  // (`<raíz>/.agents/plugins/marketplace.json`) y contra ahí resuelve `source.path`. Pasarle
  // `mktRoot` hacía fallar SIEMPRE el alta con la CLI en el PATH (gap M-01, verificado con
  // codex-cli 0.155.1: «marketplace root does not contain a supported manifest»).
  const mkt = plan.find((p) => p.type === "merge")
  assert.equal(join(ex.args[3], ".agents", "plugins", "marketplace.json"), mkt.to,
    "el argumento del `add` es la raíz (el padre de .agents/) del manifiesto recién escrito")
  assert.equal(ex.opcional, true, "sin codex en el PATH no se puede bloquear la instalación")
  assert.equal(ex.minVersion, "0.128.0")
  assert.ok(ex.siYaExiste.args.includes("remove"), "si ya existía con otra fuente: remove + add")
  const tomls = plan.filter((p) => p.type === "toml-set")
  assert.deepEqual(tomls.map((t) => [t.tabla, t.clave, t.valor]), [
    ['plugins."custom-agents@daycry"', "enabled", true],
    ["features", "hooks", true],
  ])
  assert.equal(tomls[1].deshacer, false, "`[features] hooks` es del usuario: desinstalar no lo apaga")
  for (const t of tomls) assert.equal(t.to, join(GLOBAL_DIR.codex, 'config.toml'), 'user config follows the configured CODEX_HOME')
})

test("Codex: instala de verdad, llama a su CLI y deja el config.toml del usuario intacto", () => {
  const tmp = tmpProj()
  try {
    const hogar = join(tmp, "home")
    mkdirSync(join(hogar, ".codex"), { recursive: true })
    const bin = join(tmp, "bin")
    mkdirSync(bin)
    const log = join(tmp, "codex.log")
    codexFalso(bin)
    const previo = "# mi config\n[features]\nweb_search = true\n\n[tui]\ntheme = \"dark\"\n"
    const cfgToml = join(hogar, ".codex", "config.toml")
    writeFileSync(cfgToml, previo)
    const env = conPath([bin, SIN_CLI].join(delimiter), { HOME: hogar, USERPROFILE: hogar, CODEX_FAKE_LOG: log })

    cli(["install", "-p", "codex", "--scope", "user", "-y", "-q"], { env })
    const toml = readFileSync(cfgToml, "utf8")
    assert.match(toml, /\[plugins\."custom-agents@daycry"\]\nenabled = true/)
    assert.equal(toml.split("\n")[0], "# mi config", "se perdió el comentario del usuario")
    assert.match(toml, /\[features\]\nweb_search = true\nhooks = true/)
    assert.match(toml, /\[tui\]\ntheme = "dark"/)
    // El `codex` de mentira apunta lo que le piden (el `.cmd` de Windows reproduce las comillas).
    const llamada = readFileSync(log, "utf8").replace(/"/g, "")
    assert.match(llamada, /plugin marketplace add/, "no se llamó a la CLI de Codex")
    assert.ok(!/[\\/]\.agents\b/.test(llamada),
      "se da de alta la RAÍZ, no el .agents/ (Codex busca <raíz>/.agents/plugins/marketplace.json)")
    assert.ok(llamada.includes(hogar),
      `la raíz es el HOME del usuario, no su .agents/: ${llamada}`)

    // Desinstalar: `enabled = false` y ni una línea más del config.toml
    cli(["uninstall", "-p", "codex", "--scope", "user", "-q"], { env })
    const toml2 = readFileSync(cfgToml, "utf8")
    assert.equal(toml2, toml.replace("enabled = true", "enabled = false"))
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

test("sin la CLI del runtime, el comando pendiente se dice en vez de fallar", () => {
  const tmp = tmpProj()
  try {
    const hogar = join(tmp, "home")
    mkdirSync(join(hogar, ".codex"), { recursive: true })
    const out = cli(["install", "-p", "codex", "--scope", "user", "-y"],
      { env: conPath(SIN_CLI, { HOME: hogar, USERPROFILE: hogar }) })
    assert.match(out, /codex plugin marketplace add/, "hay que decir el comando que queda pendiente")
    assert.ok(!existsSync(join(hogar, ".codex", "config.toml")), "sin native add no se declara activación")
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

// ================================================================== Revisión de dos lentes · intento 1
//
// Un test (o varios) por gap. Cada uno reproduce el escenario que describió la lente ANTES de la
// corrección: si alguien deshace el arreglo, el test se pone rojo con el mismo síntoma.

import {
  leerJsonEstricto, ponerRutaEstricta, normalizarTabla, existeTabla,
  cortarAnsi, anchoVisible, argCmd, resultadoSeleccion,
} from "../install/install.mjs"
import {
  elegirEjecutable, clasificarFuente, MANIFEST_PLUGIN, sitiosManifiesto,
} from "../install/providers.mjs"

// ------------------------------------------------------------------ gap 1 (Critical): JSON ilegible

test("un JSON del registro que no parsea es un ERROR, no una excusa para sustituirlo", () => {
  const casos = {
    "BOM + coma final": "\uFEFF{\n  \"model\": \"opus\",\n}\n",
    "coma final": "{\n  \"model\": \"opus\",\n}\n",
    "JSONC": "{\n  // mi modelo\n  \"model\": \"opus\"\n}\n",
    "enabledPlugins no es un objeto": "{\n  \"model\": \"opus\",\n  \"enabledPlugins\": true\n}\n",
  }
  for (const [nombre, contenido] of Object.entries(casos)) {
    const tmp = tmpProj()
    try {
      const cfg = join(tmp, "claude"), hogar = join(tmp, "home")
      mkdirSync(cfg, { recursive: true })
      mkdirSync(hogar, { recursive: true })
      writeFileSync(join(cfg, "settings.json"), contenido, "utf8")
      const antes = readFileSync(join(cfg, "settings.json"))
      const env = conPath(SIN_CLI, { CLAUDE_CONFIG_DIR: cfg, HOME: hogar, USERPROFILE: hogar })
      let err = null
      try { cli(["install", "-p", "claude-code", "--scope", "user", "-y"], { env }) } catch (e) { err = e }
      assert.ok(err, `${nombre}: tenía que fallar en alto, no salir con 0`)
      assert.equal(err.status, 1, `${nombre}: exit 1`)
      const dicho = `${err.stdout || ""}${err.stderr || ""}`
      assert.match(dicho, /settings\.json/, `${nombre}: hay que decir QUÉ fichero`)
      assert.match(dicho, /no es JSON válido|no es un objeto/, `${nombre}: hay que decir POR QUÉ`)
      assert.deepEqual(readFileSync(join(cfg, "settings.json")), antes,
        `${nombre}: el fichero del usuario tiene que quedar byte a byte igual`)
    } finally {
      rmSync(tmp, { recursive: true, force: true })
    }
  }
})

test("el BOM se tolera al leer y se conserva al escribir", () => {
  const tmp = tmpProj()
  try {
    const cfg = join(tmp, "claude"), hogar = join(tmp, "home")
    mkdirSync(cfg, { recursive: true })
    mkdirSync(hogar, { recursive: true })
    writeFileSync(join(cfg, "settings.json"), "\uFEFF" + JSON.stringify({ model: "opus" }, null, 2), "utf8")
    const env = conPath(SIN_CLI, { CLAUDE_CONFIG_DIR: cfg, HOME: hogar, USERPROFILE: hogar })
    cli(["install", "-p", "claude-code", "--scope", "user", "-y", "-q"], { env })
    const crudo = readFileSync(join(cfg, "settings.json"), "utf8")
    assert.ok(crudo.startsWith("\uFEFF"), "el BOM del usuario no se le puede quitar")
    const st = JSON.parse(crudo.slice(1))
    assert.equal(st.model, "opus")
    assert.equal(st.enabledPlugins["custom-agents@daycry"], true)
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

test("leerJsonEstricto y ponerRutaEstricta fallan donde el `|| {}` tragaba", () => {
  const tmp = tmpProj()
  try {
    const f = join(tmp, "x.json")
    // `huella` (sha256 de los bytes leídos) es contrato: `json-set`, `merge` y `uninstall` la pasan a
    // `escribirJson` para no publicar sobre una edición posterior (auditoria-astra T-03, #10).
    assert.deepEqual(leerJsonEstricto(f), { existe: false, bom: false, valor: {}, huella: null })
    writeFileSync(f, "{,}")
    assert.throws(() => leerJsonEstricto(f), /no es JSON válido/)
    writeFileSync(f, "\uFEFF{\"a\":1}")
    assert.deepEqual(leerJsonEstricto(f), { existe: true, bom: true, valor: { a: 1 },
      huella: createHash("sha256").update(readFileSync(f)).digest("hex") })
    writeFileSync(f, "[1,2]")
    assert.throws(() => leerJsonEstricto(f), /no contiene un objeto JSON/)
    assert.throws(() => ponerRutaEstricta({ enabledPlugins: true }, "enabledPlugins.x", true, "settings.json"),
      /existe y no es un objeto/)
    assert.deepEqual(ponerRutaEstricta({}, "a.b", 1), { a: { b: 1 } })
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

// ------------------------------------------------------------------ gap 2 (Critical): el shim de npm

test("con el layout de npm (shim sin extensión + .cmd) se elige el .cmd, nunca el shim", () => {
  const npm = ["C:\\Users\\yo\\AppData\\Roaming\\npm\\claude", "C:\\Users\\yo\\AppData\\Roaming\\npm\\claude.cmd"]
  assert.deepEqual(elegirEjecutable(npm, "win32"), { ruta: npm[1], ejecutable: true },
    "el primer resultado de where.exe es el shim POSIX: cogerlo daba ENOENT")
  // Solo el shim: no se puede lanzar → se dice y se degrada (nunca un ENOENT a la cara)
  assert.deepEqual(elegirEjecutable([npm[0]], "win32"), { ruta: npm[0], ejecutable: false })
  assert.deepEqual(elegirEjecutable(["C:\\bin\\codex.exe"], "win32"), { ruta: "C:\\bin\\codex.exe", ejecutable: true })
  assert.deepEqual(elegirEjecutable([], "win32"), { ruta: null, ejecutable: false })
  // Fuera de Windows vale el primero, que es un ejecutable de verdad
  assert.deepEqual(elegirEjecutable(["/usr/local/bin/claude"], "linux"),
    { ruta: "/usr/local/bin/claude", ejecutable: true })
})

test("un `claude` que solo es shim degrada al respaldo diciéndolo, no revienta",
  { skip: process.platform !== "win32" ? "solo en Windows" : false }, () => {
    const tmp = tmpProj()
    try {
      const bin = join(tmp, "bin"), cfg = join(tmp, "claude"), hogar = join(tmp, "home")
      for (const d of [bin, cfg, hogar]) mkdirSync(d, { recursive: true })
      writeFileSync(join(bin, "claude"), "#!/bin/sh\nexit 0\n")   // shim POSIX, sin extensión
      const env = conPath([bin, SIN_CLI].join(delimiter),
        { CLAUDE_CONFIG_DIR: cfg, HOME: hogar, USERPROFILE: hogar })
      const out = cli(["install", "-p", "claude-code", "--scope", "user", "-y"], { env })
      assert.match(out, /no ejecutable desde Node/, "hay que decir por qué no se usa la CLI")
      assert.match(out, /uso el registro directo/)
      assert.ok(existsSync(join(cfg, "plugins", "installed_plugins.json")), "el respaldo tiene que entrar")
    } finally {
      rmSync(tmp, { recursive: true, force: true })
    }
  })

// ------------------------------------------------------------------ gap 3: clasificación de --source

test("`./mi-clon` es una ruta, no un repo de GitHub", () => {
  assert.deepEqual(clasificarFuente("daycry/custom-agents"),
    { source: "github", repo: "daycry/custom-agents" })
  for (const ruta of ["./mi-clon", "../otro/clon"]) {
    const r = clasificarFuente(ruta)
    assert.equal(r.source, "directory", `${ruta} no es owner/repo`)
    assert.equal(r.path, resolve(ruta), "la ruta se guarda ABSOLUTA: el registro no se lee desde aquí")
  }
  assert.equal(clasificarFuente("/opt/custom-agents").source, "directory")
  assert.equal(clasificarFuente("C:\\repos\\custom-agents").source, "directory")
  // Un directorio que EXISTE y se llama `a/b` también es una ruta
  const tmp = tmpProj()
  const previo = process.cwd()
  try {
    mkdirSync(join(tmp, "a", "b"), { recursive: true })
    process.chdir(tmp)
    assert.equal(clasificarFuente("a/b").source, "directory")
  } finally {
    process.chdir(previo)
    rmSync(tmp, { recursive: true, force: true })
  }
})

// ------------------------------------------------------------------ gap 4: un manifiesto por modo

test("instalar como plugin encima de un `--mode copy` no deja huérfanos", () => {
  const tmp = tmpProj()
  try {
    const proj = join(tmp, "proy"), cfg = join(tmp, "claude"), hogar = join(tmp, "home")
    for (const d of [proj, cfg, hogar]) mkdirSync(d, { recursive: true })
    const env = conPath(SIN_CLI, { CLAUDE_CONFIG_DIR: cfg, HOME: hogar, USERPROFILE: hogar })

    cli(["install", "-p", "claude-code", "--mode", "copy", "--dir", proj, "-y", "-q"], { env })
    const manCopy = JSON.parse(readFileSync(join(proj, ".claude", MANIFEST), "utf8"))
    assert.ok(manCopy.files.length > 100)
    assert.ok(existsSync(join(proj, ".claude", "agents", "reviewer.md")))

    // Ahora como plugin, en el MISMO scope y el MISMO directorio (la vía de actualización real)
    cli(["install", "-p", "claude-code", "--dir", proj, "-y", "-q"], { env })
    assert.ok(existsSync(join(proj, ".claude", MANIFEST_PLUGIN)), "el modo plugin tiene su propio manifiesto")
    assert.ok(!existsSync(join(proj, ".claude", "agents", "reviewer.md")),
      "el bundle copiado se limpia antes de instalar el plugin (con -y)")

    cli(["uninstall", "-p", "claude-code", "--dir", proj, "-q"], { env })
    assert.ok(!existsSync(join(proj, ".claude", "agents")), "0 huérfanos del copy")
    assert.ok(!existsSync(join(proj, ".claude", "skills")))
    assert.ok(!existsSync(join(proj, ".claude", MANIFEST)))
    assert.ok(!existsSync(join(proj, ".claude", MANIFEST_PLUGIN)))
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

test("sin `-y`, el bundle previo no se borra: se avisa con el comando", () => {
  const tmp = tmpProj()
  try {
    const proj = join(tmp, "proy"), cfg = join(tmp, "claude"), hogar = join(tmp, "home")
    for (const d of [proj, cfg, hogar]) mkdirSync(d, { recursive: true })
    const env = conPath(SIN_CLI, { CLAUDE_CONFIG_DIR: cfg, HOME: hogar, USERPROFILE: hogar })
    cli(["install", "-p", "claude-code", "--mode", "copy", "--dir", proj, "-y", "-q"], { env })
    const out = cli(["install", "-p", "claude-code", "--dir", proj], { env })
    assert.match(out, /ya hay un bundle copiado/)
    assert.match(out, /uninstall -p claude-code/)
    assert.ok(existsSync(join(proj, ".claude", "agents", "reviewer.md")), "sin -y no se borra nada")
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

test("`status`/`uninstall` miran los dos nombres de manifiesto", () => {
  const sitios = sitiosManifiesto(getProvider("claude-code"), "project", "/proy")
  assert.deepEqual(sitios.map((s) => s.file).sort(), [MANIFEST, MANIFEST_PLUGIN].sort())
  assert.deepEqual(sitiosManifiesto(getProvider("opencode"), "project", "/proy").map((s) => s.file),
    [MANIFEST], "los proveedores de un solo modo no cambian de nombre")
})

// ------------------------------------------------------------------ gap 5: manifiesto parcial

test("si un paso revienta, queda un manifiesto `incompleto` que uninstall acepta", () => {
  const tmp = tmpProj()
  try {
    const cfg = join(tmp, "claude"), hogar = join(tmp, "home")
    mkdirSync(cfg, { recursive: true })
    mkdirSync(hogar, { recursive: true })
    // `settings.json` ilegible: las copias y los dos primeros json-set SÍ se aplican; el tercero revienta.
    writeFileSync(join(cfg, "settings.json"), "{,}", "utf8")
    const env = conPath(SIN_CLI, { CLAUDE_CONFIG_DIR: cfg, HOME: hogar, USERPROFILE: hogar })
    assert.throws(() => cli(["install", "-p", "claude-code", "--scope", "user", "-y"], { env }),
      (e) => e.status === 1)

    const man = JSON.parse(readFileSync(join(cfg, "plugins", MANIFEST_PLUGIN), "utf8"))
    assert.equal(man.estado, "incompleto", "sin manifiesto, lo ya aplicado no se puede limpiar")
    assert.match(man.error, /settings\.json/)
    assert.deepEqual(man.files, [], 'Shared cache files must not acquire project/instance ownership.')
    const cacheRoot=join(cfg,'plugins','cache','daycry','custom-agents',VERSION)
    const cacheReceipt=JSON.parse(readFileSync(join(cacheRoot,'.custom-agents-cache.json'),'utf8'))
    assert.ok(Object.keys(cacheReceipt.artifactHashes).length > 100, 'Copied bytes retain a separate authenticated cache inventory.')
    assert.equal(cacheReceipt.scope,'user');assert.ok(cacheReceipt.ownership.mac)
    assert.match(cli(["status", "--dir", tmp], { env }), /incompleta/)

    cli(["uninstall", "-p", "claude-code", "--scope", "user", "-q"], { env })
    assert.ok(!existsSync(join(cfg,'plugins',MANIFEST_PLUGIN)), 'Uninstall must accept and retire the partial instance.')
    assert.ok(existsSync(join(cacheRoot,'hooks','hooks.json')), 'Shared cache survives partial instance uninstall.')
    assert.equal(readFileSync(join(cfg, "settings.json"), "utf8"), "{,}", "y no tocar el fichero roto")
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

// ------------------------------------------------------------------ gap 6: poda acotada

test("desinstalar no borra directorios vacíos que no son nuestros", () => {
  const tmp = tmpProj()
  try {
    const cfg = join(tmp, "claude"), hogar = join(tmp, "home")
    mkdirSync(cfg, { recursive: true })
    mkdirSync(hogar, { recursive: true })
    const env = conPath(SIN_CLI, { CLAUDE_CONFIG_DIR: cfg, HOME: hogar, USERPROFILE: hogar })
    cli(["install", "-p", "claude-code", "--scope", "user", "-y", "-q"], { env })
    // Directorios vacíos de OTRO marketplace del usuario, dentro de nuestra raíz de manifiesto
    const ajenos = [join(cfg, "plugins", "marketplaces", "otro-mkt"),
                    join(cfg, "plugins", "cache", "otro-mkt", "algo"),
                    join(cfg, "plugins", "repos")]
    for (const d of ajenos) mkdirSync(d, { recursive: true })

    cli(["uninstall", "-p", "claude-code", "--scope", "user", "-q"], { env })
    for (const d of ajenos) assert.ok(existsSync(d), `podarVacios borró un directorio ajeno: ${d}`)
    assert.ok(!existsSync(join(cfg,'plugins',MANIFEST_PLUGIN)), 'The instance is removed.')
    assert.ok(existsSync(join(cfg,'plugins','marketplaces','daycry','.custom-agents-cache.json')), 'Shared cache remains inventoried.')
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

// ------------------------------------------------------------------ gap 7: el marketplace del usuario

/** Un `codex` de mentira que dice que el marketplace ya existe apuntando a otra fuente. */
function codexOcupado(bin) {
  const p = join(bin, process.platform === "win32" ? "codex.cmd" : "codex")
  // Con estado: el `add` solo funciona DESPUÉS de un `remove` (como el Codex real).
  if (process.platform === "win32") {
    writeFileSync(p, [
      "@echo off",
      "if \"%~1\"==\"--version\" (echo codex-cli 0.130.0& exit /b 0)",
      "echo %* >> \"%CODEX_FAKE_LOG%\"",
      "if \"%~3\"==\"remove\" goto quitar",
      "if \"%~3\"==\"add\" goto anadir",
      "exit /b 0",
      ":quitar",
      "echo quitado > \"%CODEX_FAKE_LOG%.removed\"",
      "exit /b 0",
      ":anadir",
      "if exist \"%CODEX_FAKE_LOG%.removed\" (echo marketplace added& exit /b 0)",
      "echo daycry already added from a different source 1>&2",
      "exit /b 1",
      "",
    ].join("\r\n"))
  } else {
    writeFileSync(p, [
      "#!/bin/sh",
      "if [ \"$1\" = \"--version\" ]; then echo 'codex-cli 0.130.0'; exit 0; fi",
      "echo \"$@\" >> \"$CODEX_FAKE_LOG\"",
      "if [ \"$3\" = \"remove\" ]; then echo quitado > \"$CODEX_FAKE_LOG.removed\"; exit 0; fi",
      "if [ \"$3\" = \"add\" ]; then",
      "  if [ -f \"$CODEX_FAKE_LOG.removed\" ]; then echo 'marketplace added'; exit 0; fi",
      "  echo 'daycry already added from a different source' >&2; exit 1",
      "fi",
      "exit 0",
      "",
    ].join("\n"))
    chmodSync(p, 0o755)
  }
}

test("el marketplace del usuario NO se borra sin permiso; --force-marketplace lo permite", () => {
  const tmp = tmpProj()
  try {
    const hogar = join(tmp, "home"), bin = join(tmp, "bin"), log = join(tmp, "codex.log")
    mkdirSync(join(hogar, ".codex"), { recursive: true })
    mkdirSync(bin)
    codexOcupado(bin)
    const env = conPath([bin, SIN_CLI].join(delimiter), { HOME: hogar, USERPROFILE: hogar, CODEX_FAKE_LOG: log })

    const out = cli(["install", "-p", "codex", "--scope", "user", "-y"], { env })
    assert.match(out, /ya está dado de alta desde otra fuente y NO lo toco/)
    assert.match(out, /marketplace remove daycry/, "hay que dar el comando exacto")
    const llamadas = () => readFileSync(log, "utf8").replace(/"/g, "")
    assert.ok(!llamadas().includes("marketplace remove"),
      "sin --force-marketplace no se puede ejecutar un `remove` del marketplace del usuario")

    writeFileSync(log, "")
    const out2 = cli(["install", "-p", "codex", "--scope", "user", "-y", "--force-marketplace"], { env })
    assert.match(out2, /--force-marketplace/)
    assert.match(llamadas(), /marketplace remove daycry/, "con --force-marketplace sí")
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

// ------------------------------------------------------------------ gap 8: timeout y salida de la CLI

/** Segundos que el nieto de la CLI colgada seguiria vivo si nadie mata su ARBOL (fix14: ya no se busca por linea de ordenes). */
const MARCA_HUERFANO = "3719"

/** ¿Sigue vivo el nieto REGISTRADO `{pid, port}`? Windows reutiliza los PID enseguida (el último liberado es el primero que se
 *  asigna), así que «hay un proceso con ese PID» no prueba que sea el stub: el stub registra además el puerto de un servidor que
 *  mantiene abierto en 127.0.0.1 y solo él lo atiende (vivo = acepta la conexión). En Linux el PID se confirma por su línea de
 *  órdenes (`sleep 3719`) y un zombi cuenta como muerto. Así nunca se da por vivo —ni se mata— un proceso ajeno que heredó el PID. */
async function vivo({ pid, port }) {
  if (process.platform === "win32") {
    return await new Promise((resolve) => {
      const s = connect({ host: "127.0.0.1", port })
      const plazo = setTimeout(() => { s.destroy(); resolve(false) }, 1500)
      s.on("connect", () => { clearTimeout(plazo); s.destroy(); resolve(true) })
      s.on("error", () => { clearTimeout(plazo); resolve(false) })
    })
  }
  try {
    const args = readFileSync(`/proc/${pid}/cmdline`, "utf8").split("\0")
    if (!(args[0].endsWith("sleep") && args.includes(MARCA_HUERFANO))) return false
    return readFileSync(`/proc/${pid}/stat`, "utf8").split(") ")[1][0] !== "Z"
  } catch { return false }
}

/** Lo que el STUB registró en `pids.txt` (su nieto: el `sleep` de Linux, el propio nodo de Windows con su puerto), como
 *  `{pid, port}`. Fix14, gaps 5 y 6: ni se busca por línea de órdenes ni se mata nada que el stub no haya registrado. */
function registrados(bin) {
  const f = join(bin, "pids.txt")
  if (!existsSync(f)) return []
  return readFileSync(f, "utf8").split("\n").filter(Boolean).map((l) => {
    const [pid, port] = l.trim().split(/\s+/).map(Number)
    return { pid, port }
  })
}

async function vivosDe(bin) {
  const r = registrados(bin)
  return (await Promise.all(r.map(async (x) => ((await vivo(x)) ? x : null)))).filter(Boolean)
}

async function matarHuerfanos(bin) {
  for (const x of await vivosDe(bin)) {
    try { process.kill(x.pid, "SIGKILL") } catch { /* ya no esta */ }
  }
}

/** Un `codex` que no termina nunca (para el timeout), con un NIETO real en las dos plataformas (fix14, gap 5: con `exec sleep`
 *  en Linux no habia nieto y el test no discriminaba). Cada lanzamiento se APENDA a `lanzamientos.txt`; `inicio.flag` solo se crea
 *  la primera vez (el test mide desde el PRIMERO); el nieto escribe su PID en `pids.txt`. Windows: `cmd` -> nodo (el nieto);
 *  Linux: `sh` -> `sleep` en segundo plano. */
function codexColgado(bin) {
  const p = join(bin, process.platform === "win32" ? "codex.cmd" : "codex")
  if (process.platform === "win32") {
    writeFileSync(join(bin, "colgado.cjs"), [
      "const fs = require('fs'), path = require('path')",
      "if (process.argv[2] === '--version') { console.log('codex-cli 0.130.0'); process.exit(0) }",
      "fs.appendFileSync(path.join(__dirname, 'lanzamientos.txt'), 'x\\n')",
      "const flag = path.join(__dirname, 'inicio.flag')",
      "if (!fs.existsSync(flag)) fs.writeFileSync(flag, '')",
      "const srv = require('net').createServer(() => {})",
      "srv.listen(0, '127.0.0.1', () => {",
      "  fs.appendFileSync(path.join(__dirname, 'pids.txt'), process.pid + ' ' + srv.address().port + '\\n')",
      "  setTimeout(() => {}, " + MARCA_HUERFANO + "000)",
      "})",
      "",
    ].join("\n"))
    // fix15, gap 11: `--version` lo responde el propio `.cmd` SIN arrancar node (con carga node tarda una mediana de 3,7 s en arrancar y el
    // plazo del test es de 8 s o mas): la sonda de version ya no consume el plazo del instalador.
    writeFileSync(p, ["@echo off", "if \"%~1\"==\"--version\" (", "  echo codex-cli 0.130.0", "  exit /b 0", ")",
      "\"" + process.execPath + "\" \"%~dp0colgado.cjs\" %*", "exit /b %errorlevel%", ""].join("\r\n"))
  } else {
    writeFileSync(p, [
      "#!/bin/sh",
      "if [ \"$1\" = \"--version\" ]; then echo 'codex-cli 0.130.0'; exit 0; fi",
      "d=\"$(dirname \"$0\")\"",
      "echo x >> \"$d/lanzamientos.txt\"",
      "[ -e \"$d/inicio.flag\" ] || : > \"$d/inicio.flag\"",
      "sleep " + MARCA_HUERFANO + " &",
      "echo \"$! 0\" >> \"$d/pids.txt\"",
      "wait",
      "",
    ].join("\n"))
    chmodSync(p, 0o755)
  }
}

/** Plazo del `codex` colgado del test: 2 s en Linux; en Windows 10 s, porque arrancar node cuesta una mediana de 3,7 s con carga (medido) y
 *  el plazo corre desde el lanzamiento (fix15, gap 11: con 2 s la sonda y el arranque agotaban el plazo y no se creaba `inicio.flag`). La cota
 *  de 30 s desde que arranca la CLI colgada no se relaja. */
const PLAZO_CLI_TEST = process.platform === "win32" ? "10000" : "2000"

/** Espera (hasta `ms`) a que `cond()` sea verdadera; devuelve si lo fue. */
async function esperar(cond, ms) {
  const limite = Date.now() + ms
  while (Date.now() < limite) {
    if (await cond()) return true
    await new Promise((r) => setTimeout(r, 50))
  }
  return await cond()
}

// fix15, gap 5 (SOLO Linux/macOS: el `detached: true` de fix14 saca a la CLI del grupo de la terminal; en Windows no hay grupos). Una señal al
// instalador mientras la CLI cuelga debe terminar al instalador Y a todo el grupo de la CLI en menos de 3 s, sin dejar huerfano al nieto.
for (const senal of ["SIGINT", "SIGTERM", "SIGHUP"]) {
  test(`${senal} al instalador con una CLI colgada mata al instalador y a su grupo en menos de 3 s`,
    { skip: process.platform === "win32" ? "Windows no tiene grupos de procesos POSIX: el arbol se mata con taskkill (otro test)" : false },
    async () => {
      const tmp = tmpProj()
      let instalador
      try {
        const hogar = join(tmp, "home"), bin = join(tmp, "bin")
        mkdirSync(join(hogar, ".codex"), { recursive: true })
        mkdirSync(bin)
        codexColgado(bin)
        const env = conPath([bin, SIN_CLI].join(delimiter),
          { HOME: hogar, USERPROFILE: hogar, CUSTOM_AGENTS_EXEC_TIMEOUT_MS: "120000" })
        instalador = cli(["install", "-p", "codex", "--scope", "user", "-y"], { env, spawnAsync: true })
        const cerrado = new Promise((resolver) => instalador.on("close", (codigo, s) => resolver({ codigo, s })))
        assert.ok(await esperar(() => registrados(bin).length >= 1, 120_000), "la CLI colgada no llego a arrancar su nieto")
        const t0 = Date.now()
        instalador.kill(senal)
        const fin = await Promise.race([cerrado, new Promise((r) => setTimeout(() => r(null), 3000))])
        assert.ok(fin, `${senal}: el instalador sigue vivo 3 s despues (con el manejador activo y la CLI bloqueando, la señal no se atiende)`)
        const quedan = await esperar(async () => (await vivosDe(bin)).length === 0, Math.max(0, 3000 - (Date.now() - t0)))
        assert.ok(quedan, `${senal}: el grupo de la CLI sigue vivo (PIDs ${(await vivosDe(bin)).map((x) => x.pid).join(", ")}) 3 s despues: quedo huerfano`)
      } finally {
        try { instalador?.kill("SIGKILL") } catch { /* ya no esta */ }
        await matarHuerfanos(join(tmp, "bin"))
        rmSync(tmp, { recursive: true, force: true })
      }
    })
}

test("una CLI colgada no bloquea el instalador (timeout) y se dice qué se está ejecutando", async () => {
  const tmp = tmpProj()
  let vivos = []
  try {
    const hogar = join(tmp, "home"), bin = join(tmp, "bin")
    mkdirSync(join(hogar, ".codex"), { recursive: true })
    mkdirSync(bin)
    codexColgado(bin)
    const env = conPath([bin, SIN_CLI].join(delimiter),
      { HOME: hogar, USERPROFILE: hogar, CUSTOM_AGENTS_EXEC_TIMEOUT_MS: PLAZO_CLI_TEST })
    const out = cli(["install", "-p", "codex", "--scope", "user", "-y"], { env })
    const fin = Date.now()
    vivos = await vivosDe(bin)
    // Causa raiz (fix12, gap 2): el instalador entero tarda de 7 s (reposo) a 30 s (CPU saturada) o mas (antivirus) solo en
    // colocar los 495 ficheros, ANTES de lanzar la CLI colgada: la cota de 30 s no mide el timeout sino el disco. Se mide
    // desde que arranca el PRIMER `codex` colgado (el mtime de `inicio.flag`, que solo se crea una vez; `lanzamientos.txt` apenda
    // uno por lanzamiento): plazo de 2 s + matar el arbol, cota de 30 s intacta.
    const tardo = fin - statSync(join(bin, "inicio.flag")).mtimeMs
    assert.ok(tardo < 30_000, `el timeout no cortó: ${tardo} ms desde que arrancó la CLI colgada`)
    const lanzamientos = readFileSync(join(bin, "lanzamientos.txt"), "utf8").split("\n").filter(Boolean).length
    assert.equal(lanzamientos, 1, "la CLI colgada se lanza UNA vez: un relanzamiento tras el timeout sumaría plazos (fix14, gap 6)")
    assert.ok(registrados(bin).length >= 1, "el nieto de la CLI colgada se registró: sin él, el test no comprobaría el árbol")
    // fix13, gap 9: matar el ARBOL de la CLI colgada. Un `matarArbol` que no hace nada deja el `ping`/`sleep` huerfano vivo.
    assert.deepEqual(vivos, [], `la CLI colgada dejó procesos huérfanos vivos (PIDs ${vivos.map((x) => x.pid).join(", ")}): matarArbol no mató el árbol`)
    assert.match(out, /ejecutando/, "antes de lanzar hay que decir qué se lanza")
    assert.match(out, /codex plugin marketplace add/)
    assert.ok(!existsSync(join(hogar, ".codex", "config.toml")), "sin registro exitoso no se habilita")
  } finally {
    await matarHuerfanos(join(tmp, "bin"))
    rmSync(tmp, { recursive: true, force: true })
  }
})

test("el timeout por defecto son 120 s y se cambia por entorno", () => {
  const url = new URL("../install/install.mjs", import.meta.url).href
  const guion = `import { TIMEOUT_EXEC } from ${JSON.stringify(url)}; console.log(TIMEOUT_EXEC)`
  const leer = (extra) => execFileSync(process.execPath, ["--input-type=module", "-e", guion],
    { encoding: "utf8", env: { ...process.env, ...extra } }).trim()
  assert.equal(leer({ CUSTOM_AGENTS_EXEC_TIMEOUT_MS: "" }), "120000")
  assert.equal(leer({ CUSTOM_AGENTS_EXEC_TIMEOUT_MS: "5000" }), "5000")
})

// ------------------------------------------------------------------ gaps 9 y 20: el menú

test("las filas del menú se recortan al ancho de la terminal (una fila, una línea física)", () => {
  const larga = "x".repeat(200)
  assert.equal(anchoVisible(cortarAnsi(larga, 79)), 79, "en 80 columnas, 79 visibles y ni una más")
  assert.ok(cortarAnsi(larga, 79).endsWith("…"))
  assert.equal(cortarAnsi("corta", 79), "corta", "lo que cabe no se toca")
  // Los códigos ANSI no cuentan como columnas, pero el reset se conserva
  const coloreada = "\u001b[1mabcdefghij\u001b[0m"
  assert.equal(anchoVisible(coloreada), 10)
  const cortada = cortarAnsi(coloreada, 5)
  assert.equal(anchoVisible(cortada), 5)
  assert.ok(cortada.endsWith("\u001b[0m"), "no se puede dejar el color colgando")
  assert.equal(cortarAnsi("abc", 0), "abc", "sin ancho conocido, no se recorta")
})

test("Enter sin marcar nada no es «no he detectado ningún proveedor»", () => {
  assert.deepEqual(resultadoSeleccion({ sel: [] }), { vacio: true, ids: [] })
  assert.deepEqual(resultadoSeleccion({ sel: ["codex"] }), { ids: ["codex"] })
  assert.deepEqual(resultadoSeleccion({ cancelado: true }), { cancelado: true })
})

// ------------------------------------------------------------------ gap 10: la terminal siempre vuelve

test("si `stdout.write` revienta a media tecla, el modo raw y el cursor vuelven", () => {
  const url = new URL("../install/install.mjs", import.meta.url).href
  const guion = [
    `import { multiselect } from ${JSON.stringify(url)}`,
    `const orig = process.stdout.write.bind(process.stdout)`,
    `let romper = false, cursor = ""`,
    `process.stdout.write = (s) => {`,
    `  if (typeof s === "string" && s.includes("[?25")) cursor = s`,
    `  if (romper) throw new Error("EPIPE de mentira")`,
    `  return true`,
    `}`,
    `let raw = null`,
    `process.stdin.isTTY = true`,
    `process.stdin.setRawMode = (v) => { raw = v; return process.stdin }`,
    `let fallo = null`,
    `multiselect(["claude-code", "codex", "opencode"], ["claude-code"]).then(() => {}, (e) => { fallo = e.message })`,
    `romper = true`,
    `process.stdin.emit("keypress", " ", { name: "space" })`,
    `setTimeout(() => {`,
    `  process.stdout.write = orig`,
    `  console.log(JSON.stringify({ raw, fallo, cursor, oyentes: process.stdin.listenerCount("keypress") }))`,
    `  process.exit(0)`,
    `}, 60)`,
  ].join("\n")
  const salida = execFileSync(process.execPath, ["--input-type=module", "-e", guion],
    { encoding: "utf8", env: { ...process.env, NO_COLOR: "1" } })
  const r = JSON.parse(salida.trim().split("\n").at(-1))
  assert.match(r.fallo || "", /EPIPE de mentira/, "el fallo tiene que propagarse")
  assert.equal(r.raw, false, "la terminal se quedaba en modo raw")
  assert.equal(r.cursor, "\u001b[?25h", "y sin cursor")
  assert.equal(r.oyentes, 0, "el listener de teclas tiene que soltarse")
})

// ------------------------------------------------------------------ gaps 11, 16, 17, 18: el TOML

test("la cabecera de tabla se compara normalizada (comillas y espacios)", () => {
  for (const cabecera of ['[plugins."custom-agents@daycry"]', "[plugins.'custom-agents@daycry']",
                          '[ plugins . "custom-agents@daycry" ]']) {
    const previo = `${cabecera}\nenabled = false\n`
    const out = ponerToml(previo, 'plugins."custom-agents@daycry"', "enabled", true)
    assert.equal(out, previo.replace("false", "true"), `${cabecera}: se creó una tabla duplicada`)
    assert.equal((out.match(/enabled/g) || []).length, 1)
  }
  assert.equal(normalizarTabla(" plugins . 'x@y' "), 'plugins."x@y"')
  assert.equal(normalizarTabla('plugins."x@y"'), 'plugins."x@y"')
})

test("un `[[tabla]]` con ese nombre es un error, no algo que tocar a ciegas", () => {
  const previo = '[[plugins."custom-agents@daycry"]]\nenabled = false\n'
  assert.throws(() => ponerToml(previo, 'plugins."custom-agents@daycry"', "enabled", true),
    /array de tablas/)
  assert.equal(existeTabla(previo, 'plugins."custom-agents@daycry"'), false)
  assert.equal(existeTabla('[features]\n', "features"), true)
})

test("la clave no cae dentro de un array ni de una cadena multilínea", () => {
  const previo = [
    "[features]",
    "lista = [",
    '  "uno",',
    '  "[dos]",',
    "]",
    'texto = """',
    "[esto no es una tabla]",
    '"""',
    "",
    "[tui]",
    'theme = "dark"',
  ].join("\n") + "\n"
  const out = ponerToml(previo, "features", "hooks", true)
  const antesDeTui = out.split("[tui]")[0]
  assert.match(antesDeTui, /hooks = true/, "hooks tiene que quedar DENTRO de [features]")
  assert.ok(!out.includes('"""\n[esto no es una tabla]\nhooks'), "no se puede colar en el literal")
  assert.match(out, /lista = \[\n  "uno",\n  "\[dos\]",\n\]/, "el array del usuario, intacto")
  assert.match(out, /\[tui\]\ntheme = "dark"/, "y [tui] queda igual")
  assert.equal(ponerToml(out, "features", "hooks", true), out, "idempotente")
})

test("al cambiar el valor se conserva el comentario de la línea", () => {
  const previo = '[features]\nhooks = false  # lo apagué yo a propósito\n'
  assert.equal(ponerToml(previo, "features", "hooks", true),
    '[features]\nhooks = true  # lo apagué yo a propósito\n')
  // Un `#` dentro de una cadena no es un comentario
  assert.equal(ponerToml('[tui]\ntheme = "azul#oscuro"\n', "tui", "theme", "verde"),
    '[tui]\ntheme = "verde"\n')
})

test("desinstalar no RE-CREA la tabla que el usuario había borrado", () => {
  const tmp = tmpProj()
  try {
    const hogar = join(tmp, "home")
    mkdirSync(join(hogar, ".codex"), { recursive: true })
    const cfgToml = join(hogar, ".codex", "config.toml")
    const env = conPath(SIN_CLI, { HOME: hogar, USERPROFILE: hogar })
    cli(["install", "-p", "codex", "--scope", "user", "-y", "-q"], { env })
    // El usuario quita la tabla del plugin a mano
    const limpio = "# mi config\n[features]\nhooks = true\n"
    writeFileSync(cfgToml, limpio)
    cli(["uninstall", "-p", "codex", "--scope", "user", "-q"], { env })
    assert.equal(readFileSync(cfgToml, "utf8"), limpio,
      "uninstall volvió a crear la tabla del plugin (con enabled = false)")
    assert.equal(ponerToml(limpio, 'plugins."custom-agents@daycry"', "enabled", false, { soloSiExiste: true }),
      limpio)
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

// ------------------------------------------------------------------ gap 14: `%VAR%` en cmd.exe

test("un `%VAR%` en un argumento llega literal, no expandido", () => {
  assert.equal(argCmd("normal"), '"normal"')
  assert.ok(argCmd("%MISECRETO%").includes("^%"), "el % tiene que salir de las comillas y escaparse")
  if (process.platform !== "win32") return
  // Vuelta completa: lo que recibe el programa es exactamente lo que se le pasó
  const tmp = tmpProj()
  try {
    const eco = join(tmp, "eco.js")
    writeFileSync(eco, "console.log(JSON.stringify(process.argv.slice(2)))\n")
    const lanzador = join(tmp, "eco.cmd")
    writeFileSync(lanzador, `@echo off\r\n"${process.execPath}" "${eco}" %*\r\n`)
    const casos = ["%MISECRETO%", "C:\\con espacios\\x", "a%b"]
    const linea = [lanzador, ...casos].map(argCmd).join(" ")
    const out = execFileSync(process.env.COMSPEC || "cmd.exe", ["/d", "/s", "/c", `"${linea}"`],
      { encoding: "utf8", windowsVerbatimArguments: true, env: { ...process.env, MISECRETO: "FILTRADO" } })
    assert.deepEqual(JSON.parse(out.trim()), casos, "cmd.exe expandió una variable del entorno")
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

// ------------------------------------------------------------------ gap 15: los avisos no se pierden

test("los avisos acumulados se imprimen aunque el paso siguiente reviente", () => {
  const tmp = tmpProj()
  try {
    const cfg = join(tmp, "claude"), hogar = join(tmp, "home")
    mkdirSync(cfg, { recursive: true })
    mkdirSync(hogar, { recursive: true })
    writeFileSync(join(cfg, "settings.json"), "{,}", "utf8")
    const env = conPath(SIN_CLI, { CLAUDE_CONFIG_DIR: cfg, HOME: hogar, USERPROFILE: hogar })
    let err = null
    try { cli(["install", "-p", "claude-code", "--scope", "user", "-y"], { env }) } catch (e) { err = e }
    assert.ok(err)
    const dicho = `${err.stdout || ""}${err.stderr || ""}`
    assert.match(dicho, /registro escrito en/,
      "el aviso de «sin claude en el PATH» explica el contexto del fallo: no se puede tragar")
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

// ------------------------------------------------------------------ gap 19: nada de ficheros huecos

test("un fichero del registro que YA existía se conserva (con su `version`)", () => {
  const tmp = tmpProj()
  try {
    const cfg = join(tmp, "claude"), hogar = join(tmp, "home")
    mkdirSync(join(cfg, "plugins"), { recursive: true })
    mkdirSync(hogar, { recursive: true })
    // El usuario ya tenía registro (otro plugin): ni el fichero ni `version` son nuestros
    writeFileSync(join(cfg, "plugins", "installed_plugins.json"),
      JSON.stringify({ version: 2, plugins: { "otro@mkt": [{ scope: "user" }] } }, null, 2))
    writeFileSync(join(cfg, "plugins", "known_marketplaces.json"),
      JSON.stringify({ otro: { autoUpdate: true } }, null, 2))
    const env = conPath(SIN_CLI, { CLAUDE_CONFIG_DIR: cfg, HOME: hogar, USERPROFILE: hogar })
    cli(["install", "-p", "claude-code", "--scope", "user", "-y", "-q"], { env })
    cli(["uninstall", "-p", "claude-code", "--scope", "user", "-q"], { env })

    const ip = JSON.parse(readFileSync(join(cfg, "plugins", "installed_plugins.json"), "utf8"))
    assert.equal(ip.version, 2, "`version` es del fichero del usuario: no se quita")
    assert.deepEqual(Object.keys(ip.plugins), ["otro@mkt"], "y su plugin sigue ahí")
    const km = JSON.parse(readFileSync(join(cfg, "plugins", "known_marketplaces.json"), "utf8"))
    assert.deepEqual(km.otro,{autoUpdate:true})
    assert.deepEqual(Object.keys(km).sort(), ["daycry","otro"], 'Shared marketplace registration survives instance uninstall.')
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

// ================================================================== Revisión de dos lentes · intento 2
//
// Mismo contrato que el intento 1: un test (o varios) por gap, cada uno reproduciendo el escenario
// que describió la lente ANTES de la corrección.

import { spawn } from "node:child_process"
import { sep } from "node:path"
import { readdirSync } from "node:fs"
import {
  ponerEnTablaEnLinea, partirAsignacion, validarTimeout, fusionarRegistro, prefijoComun,
} from "../install/install.mjs"

const TABLA = 'plugins."custom-agents@daycry"'

/**
 * Valida un `config.toml` con el `tomllib` de Python (el mismo parser de referencia con el que se
 * reprodujo el gap B-1). Devuelve el valor de `plugins."custom-agents@daycry".enabled`, o `null` si
 * no hay Python: el test no puede exigir una herramienta que el contrato del instalador no pide.
 */
function tomllibEnabled(ruta) {
  const guion = "import tomllib,sys,json\n" +
    "d=tomllib.load(open(sys.argv[1],'rb'))\n" +
    "print(json.dumps(d.get('plugins',{}).get('custom-agents@daycry',{}).get('enabled')))\n"
  for (const py of ["python3", "python"]) {
    try {
      return JSON.parse(execFileSync(py, ["-c", guion, ruta],
        { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] }).trim())
    } catch (e) {
      if (e?.stderr && /tomllib|Traceback/.test(String(e.stderr))) {
        assert.fail(`el TOML resultante no parsea con tomllib:\n${e.stderr}`)
      }
    }
  }
  return null   // sin Python en esta máquina: la aserción de texto ya cubre la forma
}

/** Instala Codex en un HOME temporal partiendo de este `config.toml`. */
function instalarCodexCon(toml) {
  const tmp = tmpProj()
  const hogar = join(tmp, "home")
  mkdirSync(join(hogar, ".codex"), { recursive: true })
  const config = join(hogar, ".codex", "config.toml")
  writeFileSync(config, toml, "utf8")
  const bin=join(tmp,'bin');mkdirSync(bin);codexFalso(bin)
  const env = conPath([bin,SIN_CLI].join(delimiter), { HOME: hogar, USERPROFILE: hogar })
  let salida = "", error = null
  try { salida = cli(["install", "-p", "codex", "--scope", "user", "-y"], { env }) } catch (e) { error = e }
  return { tmp, config, env, salida, error, texto: () => readFileSync(config, "utf8") }
}

// ------------------------------------------------------------------ gap B-1 (Critical): las otras
// dos formas VÁLIDAS de declarar la misma tabla en TOML

test("una clave con punto se modifica DONDE está, no se duplica la tabla", () => {
  assert.equal(ponerToml('plugins."custom-agents@daycry".enabled = false\n', TABLA, "enabled", true),
    'plugins."custom-agents@daycry".enabled = true\n')
  // La misma ruta con comillas simples y con comentario: se respeta todo menos el valor
  assert.equal(ponerToml("plugins.'custom-agents@daycry'.enabled = false  # lo apagué yo\n", TABLA, "enabled", true),
    "plugins.'custom-agents@daycry'.enabled = true  # lo apagué yo\n")
  // Si la tabla está declarada implícitamente por OTRA clave, la nueva va a su lado
  assert.equal(ponerToml('plugins."custom-agents@daycry".otra = 1\n', TABLA, "enabled", true),
    'plugins."custom-agents@daycry".otra = 1\nplugins."custom-agents@daycry".enabled = true\n')
})

test("una tabla en línea se edita DENTRO de las llaves", () => {
  assert.equal(ponerToml('[plugins]\n"custom-agents@daycry" = { enabled = false }\n', TABLA, "enabled", true),
    '[plugins]\n"custom-agents@daycry" = { enabled = true }\n')
  assert.equal(ponerToml('[plugins]\n"custom-agents@daycry" = {}\n', TABLA, "enabled", true),
    '[plugins]\n"custom-agents@daycry" = { enabled = true }\n')
  assert.equal(ponerToml('[plugins]\n"custom-agents@daycry" = { version = "1" }\n', TABLA, "enabled", true),
    '[plugins]\n"custom-agents@daycry" = { version = "1", enabled = true }\n')
  assert.equal(ponerEnTablaEnLinea(" { a = 1 }", "b", "true"), " { a = 1, b = true }")
  assert.equal(ponerEnTablaEnLinea(" 3", "b", "true"), null, "esto no es una tabla en línea")
  assert.equal(ponerEnTablaEnLinea(" { a = 1", "b", "true"), null, "sin cerrar: no se toca")
})

test("instalar sobre una clave con punto deja un config.toml que PARSEA", () => {
  const caso = instalarCodexCon('# mi config\nplugins."custom-agents@daycry".enabled = false\n\n[tui]\ntheme = "dark"\n')
  try {
    assert.equal(caso.error, null, "esta forma se puede arreglar sola: el paso no puede fallar")
    const out = caso.texto()
    assert.match(out, /plugins\."custom-agents@daycry"\.enabled = true/)
    assert.equal((out.match(/custom-agents@daycry/g) || []).length, 1,
      "una segunda declaración es justo lo que dejaba el fichero sin parsear")
    assert.match(out, /theme = "dark"/, "el resto del fichero se conserva")
    const enabled = tomllibEnabled(caso.config)
    if (enabled !== null) assert.equal(enabled, true, "tomllib tiene que leer enabled = true")
  } finally {
    rmSync(caso.tmp, { recursive: true, force: true })
  }
})

test("instalar sobre una tabla en línea deja un config.toml que PARSEA", () => {
  const caso = instalarCodexCon('[plugins]\n"custom-agents@daycry" = { enabled = false }\n')
  try {
    assert.equal(caso.error, null)
    const out = caso.texto()
    assert.match(out, /"custom-agents@daycry" = \{ enabled = true \}/)
    assert.ok(!/\[plugins\."custom-agents@daycry"\]/.test(out),
      "apendizar la cabecera daba «Cannot declare … twice» con exit 0 y mensaje de éxito")
    const enabled = tomllibEnabled(caso.config)
    if (enabled !== null) assert.equal(enabled, true)
  } finally {
    rmSync(caso.tmp, { recursive: true, force: true })
  }
})

test("si la tabla NO está declarada, se crea la cabecera (comportamiento de siempre)", () => {
  const caso = instalarCodexCon('# mi config\n[tui]\ntheme = "dark"\n')
  try {
    assert.equal(caso.error, null)
    assert.match(caso.texto(), /\[plugins\."custom-agents@daycry"\]\r?\nenabled = true/)
    const enabled = tomllibEnabled(caso.config)
    if (enabled !== null) assert.equal(enabled, true)
  } finally {
    rmSync(caso.tmp, { recursive: true, force: true })
  }
})

test("lo que no se puede editar con seguridad es error del paso y NO toca el fichero", () => {
  const previo = 'plugins = { "custom-agents@daycry" = { enabled = false } }\n'
  const caso = instalarCodexCon(previo)
  try {
    assert.ok(caso.error, "esto tiene que fallar, no «arreglarse» a ciegas")
    const dicho = `${caso.error.stdout || ""}${caso.error.stderr || ""}`
    assert.match(dicho, /config\.toml/, "hay que nombrar el fichero")
    assert.match(dicho, /ponlo tú/, "y el cambio que tiene que hacer a mano")
    assert.equal(caso.texto(), previo, "el fichero se queda EXACTAMENTE como estaba")
  } finally {
    rmSync(caso.tmp, { recursive: true, force: true })
  }
})

test("partirAsignacion lee claves con `@`, puntos y comillas", () => {
  assert.deepEqual(partirAsignacion('  plugins."a@b".enabled = false # c'),
    { sangria: "  ", bruta: 'plugins."a@b".enabled', resto: " false # c" })
  assert.equal(partirAsignacion("# solo un comentario"), null)
  assert.equal(partirAsignacion("[tabla]"), null)
})

// ------------------------------------------------------------------ gaps B-2 y B-13: un manifiesto
// de copy roto no puede tumbar el run entero

test("un manifiesto autenticado de copy sin `files` avisa y NO impide instalar los demás", () => {
  const tmp = tmpProj()
  try {
    const proj = join(tmp, "proy"), cfg = join(tmp, "claude"), hogar = join(tmp, "home")
    for (const d of [join(proj, ".claude"), cfg, hogar]) mkdirSync(d, { recursive: true })
    // Authenticated unsupported schema: preserve unknown copied files, never trust an unsigned record.
    fixtureManifest(join(proj,'.claude',MANIFEST),{plugin:'custom-agents',provider:'claude-code',scope:'project',modo:'copy'},
      {project:proj,home:hogar})
    const env = conPath(SIN_CLI, { CLAUDE_CONFIG_DIR: cfg, HOME: hogar, USERPROFILE: hogar })
    const out = cli(["install", "-p", "claude-code,opencode", "--dir", proj, "-y"], { env })

    assert.match(out, /no puedo leerlo/, "hay que decir que ese manifiesto no sirve")
    assert.match(out, /límpialo a mano/)
    assert.ok(!/TypeError|at file:/.test(out), "un stack crudo en la cara del usuario, nunca")
    assert.ok(existsSync(join(proj, ".claude", MANIFEST_PLUGIN)), "claude-code sigue instalándose")
    assert.ok(existsSync(join(proj, ".opencode", "skills")),
      "y OpenCode se instala: un proveedor que falla no tumba a los demás")
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

test("un manifiesto de copy ILEGIBLE se avisa con su ruta, no se ignora en silencio", () => {
  const tmp = tmpProj()
  try {
    const proj = join(tmp, "proy"), cfg = join(tmp, "claude"), hogar = join(tmp, "home")
    for (const d of [join(proj, ".claude"), cfg, hogar]) mkdirSync(d, { recursive: true })
    writeFileSync(join(proj, ".claude", MANIFEST), "{ esto no es json", "utf8")
    const env = conPath(SIN_CLI, { CLAUDE_CONFIG_DIR: cfg, HOME: hogar, USERPROFILE: hogar })
    assert.throws(()=>cli(['install','-p','claude-code','--dir',proj,'-y'],{env}), error=>{
      assert.equal(error.status,1)
      assert.match(String(error.stderr),/unverified installation manifest/)
      return true
    })
    assert.equal(readFileSync(join(proj,'.claude',MANIFEST),'utf8'),'{ esto no es json')
    assert.equal(existsSync(join(proj,'.claude',MANIFEST_PLUGIN)),false)
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

// ------------------------------------------------------------------ gap B-3: el manifiesto parcial
// no se pierde con un segundo fallo

test("dos fallos seguidos no pierden el registro del primero (nada de plugin fantasma)", () => {
  const tmp = tmpProj()
  try {
    const cfg = join(tmp, "claude"), hogar = join(tmp, "home")
    mkdirSync(cfg, { recursive: true })
    mkdirSync(hogar, { recursive: true })
    const env = conPath(SIN_CLI, { CLAUDE_CONFIG_DIR: cfg, HOME: hogar, USERPROFILE: hogar })
    // 1.ª pasada: revienta en el ÚLTIMO json-set (settings.json) → registro con los dos primeros
    writeFileSync(join(cfg, "settings.json"), "{,}", "utf8")
    assert.throws(() => cli(["install", "-p", "claude-code", "--scope", "user", "-y"], { env }))
    const ip1 = JSON.parse(readFileSync(join(cfg, "plugins", "installed_plugins.json"), "utf8"))
    assert.ok(ip1.plugins["custom-agents@daycry"], "la 1.ª pasada sí llegó a registrar el plugin")

    // 2.ª pasada: revienta ANTES (known_marketplaces.json ilegible) → su registro va vacío
    writeFileSync(join(cfg, "plugins", "known_marketplaces.json"), "{,}", "utf8")
    assert.throws(() => cli(["install", "-p", "claude-code", "--scope", "user", "-y"], { env }))
    const man = JSON.parse(readFileSync(join(cfg, "plugins", MANIFEST_PLUGIN), "utf8"))
    assert.ok(man.registro.some((e) => String(e["json-set"] || "").endsWith("installed_plugins.json")),
      "reescribir el manifiesto perdía la única pista de lo que puso la pasada anterior")

    cli(["uninstall", "-p", "claude-code", "--scope", "user", "-q"], { env })
    assert.ok(!existsSync(join(cfg, "plugins", "installed_plugins.json")),
      "un `custom-agents@daycry` apuntando a un installPath borrado es un plugin FANTASMA")
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

test("fusionarRegistro une sin duplicar y conserva `creado`", () => {
  const previo = [{ "json-set": "a.json", claves: ["x"], creado: true }, { exec: "claude plugin install" }]
  const nuevo = [{ "json-set": "a.json", claves: ["y"] }]
  const out = fusionarRegistro(previo, nuevo)
  assert.equal(out.length, 2, "el mismo fichero es UN apunte, no dos")
  assert.deepEqual(out[0].claves, ["x", "y"])
  assert.equal(out[0].creado, true, "si lo creamos nosotros alguna vez, sigue siendo nuestro")
  assert.deepEqual(fusionarRegistro([], nuevo), nuevo)
})

// ------------------------------------------------------------------ gap B-4: señales y manifiesto

test("matar el instalador a mitad de la copia deja manifiesto; uninstall no deja huérfanos", async () => {
  const tmp = tmpProj()
  try {
    const proj = join(tmp, "proy"), cfg = join(tmp, "claude"), hogar = join(tmp, "home")
    for (const d of [proj, cfg, hogar]) mkdirSync(d, { recursive: true })
    const env = conPath(SIN_CLI, { CLAUDE_CONFIG_DIR: cfg, HOME: hogar, USERPROFILE: hogar })
    const hijo = spawn(process.execPath, [CLI, "install", "-p", "claude-code", "--mode", "copy",
      "--dir", proj, "-y", "-q"], { env, stdio: "ignore" })
    const manRuta = join(proj, ".claude", MANIFEST)
    const fin = new Promise((res) => hijo.on("exit", res))
    const t0 = Date.now()
    while (Date.now() - t0 < 30_000 && !existsSync(manRuta)) await new Promise((r) => setTimeout(r, 2))
    hijo.kill("SIGKILL")          // en Windows es un TerminateProcess: no hay manejador que valga
    await fin

    assert.ok(existsSync(manRuta), "sin manifiesto, lo copiado se queda huérfano para siempre")
    const man = JSON.parse(readFileSync(manRuta, "utf8"))
    const vivos = man.files.filter((f) => existsSync(f.split("/").join(sep))).length
    if (vivos < man.files.length) assert.equal(man.estado, "incompleto", "se apunta ANTES de copiar")
    cli(["uninstall", "-p", "claude-code", "--dir", proj, "-q"], { env })
    for (const d of ["agents", "skills", "commands", "hooks"]) {
      assert.ok(!existsSync(join(proj, ".claude", d)), `quedaron huérfanos en ${d}`)
    }
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})


for(const variant of ['complete','partial','foreign','hardlink','replaced'])
test(`${variant} hard kill at atomic profile publication preserves ownership`, async () => {
  const tmp=tmpProj()
  let child
  try {
    const project=join(tmp,'project'),home=join(tmp,'home'),barrier=join(tmp,'barrier.json'),preload=join(tmp,'pause.mjs')
    for(const dir of [project,home])mkdirSync(dir,{recursive:true})
    const agents=join(project,'.claude','agents')
    writeFileSync(preload,`
      import fs from 'node:fs'
      import {syncBuiltinESMExports} from 'node:module'
      import {dirname,basename} from 'node:path'
      const original=fs.renameSync,write=fs.writeFileSync,open=fs.openSync,opened=new Map()
      const signal=(from,to)=>{
        write(${JSON.stringify(barrier)}+'.ready',JSON.stringify({from,to}))
        original(${JSON.stringify(barrier)}+'.ready',${JSON.stringify(barrier)})
        Atomics.wait(new Int32Array(new SharedArrayBuffer(4)),0,0,30000)
      }
      fs.openSync=(path,...rest)=>{
        const fd=open(path,...rest);opened.set(fd,String(path));return fd
      }
      fs.writeFileSync=(path,content,...rest)=>{
        const target=typeof path==='number'?opened.get(path):String(path)
        if(${JSON.stringify(variant)}==='partial' && target &&
          (target.endsWith('payload.tmp') || basename(dirname(target))==='agents' && target.includes('.tmp-'))) {
          write(path,Buffer.from(content).subarray(0,3),...rest)
          signal(target,'partial payload')
        }
        return write(path,content,...rest)
      }
      fs.renameSync=(from,to,...rest)=>{
        if(basename(dirname(String(to)))==='agents' && String(to).endsWith('.md'))signal(from,to)
        return original(from,to,...rest)
      }
      syncBuiltinESMExports()
    `)
    const env=conPath(SIN_CLI,{HOME:home,USERPROFILE:home,CLAUDE_CONFIG_DIR:join(home,'.claude')})
    child=spawn(process.execPath,['--import',pathToFileURL(preload).href,CLI,'install','-p','claude-code','--mode','copy','--dir',project,'-y','-q'],{env,stdio:'ignore'})
    const exited=new Promise(resolve=>child.once('exit',resolve))
    const deadline=Date.now()+30000
    while(!existsSync(barrier) && Date.now()<deadline && child.exitCode===null)
      await new Promise(resolve=>setTimeout(resolve,5))
    assert.ok(existsSync(barrier),'child must reach the real atomic publication')
    const paused=JSON.parse(readFileSync(barrier,'utf8'))
    assert.ok(existsSync(paused.from),'a real temporary file is present')
    child.kill('SIGKILL');await exited
    const stage=dirname(paused.from),canary=join(tmp,'canary.txt')
    if(variant==='foreign')writeFileSync(join(stage,'consumer.txt'),'consumer data')
    if(variant==='hardlink') {
      writeFileSync(canary,'consumer data');rmSync(paused.from);linkSync(canary,paused.from)
    }
    if(variant==='replaced') {
      renameSync(stage,stage+'-saved');mkdirSync(stage)
      writeFileSync(paused.from,'consumer data')
    }
    cli(['uninstall','-p','claude-code','--dir',project,'-q'],{env})
    assert.equal(existsSync(agents),false,'temporary delivery must be cleaned with its authenticated interrupted installation')
    if(variant==='complete' || variant==='partial') {
      assert.equal(existsSync(paused.from),false,'the interrupted temporary itself must be removed')
      assert.equal(existsSync(stage),false,'its owned staging directory must also be removed')
    } else {
      assert.equal(existsSync(stage),true,'unverified staging must be preserved')
      const preserved=variant==='foreign'?join(stage,'consumer.txt'):paused.from
      assert.equal(readFileSync(preserved,'utf8'),'consumer data')
      if(variant==='hardlink')assert.equal(readFileSync(canary,'utf8'),'consumer data')
      if(variant==='replaced')assert.equal(existsSync(stage+'-saved'),true)
    }
  } finally {
    if(child && child.exitCode===null)child.kill('SIGKILL')
    assert.equal(dirname(resolve(tmp)),resolve(tmpdir()))
    rmSync(tmp,{recursive:true,force:true})
  }
})

test("los manejadores de señal se ponen al empezar y se sueltan al terminar", () => {
  const url = new URL("../install/install.mjs", import.meta.url).href
  const urlProv = new URL("../install/providers.mjs", import.meta.url).href
  const guion = `
    import { ejecutar } from ${JSON.stringify(url)}
    import { getProvider } from ${JSON.stringify(urlProv)}
    let dentro = 0
    const orig = process.stdout.write.bind(process.stdout)
    process.stdout.write = (...a) => { dentro = Math.max(dentro, process.listenerCount("SIGINT")); return orig(...a) }
    const antes = process.listenerCount("SIGINT")
    ejecutar(getProvider("opencode"), { dir: process.cwd(), scope: "project", modo: "plugin", dryRun: true })
    process.stdout.write = orig
    console.log(JSON.stringify({ antes, dentro, despues: process.listenerCount("SIGINT") }))
  `
  const out = execFileSync(process.execPath, ["--input-type=module", "-e", guion],
    { encoding: "utf8", env: { ...process.env, NO_COLOR: "1" } })
  const r = JSON.parse(out.trim().split("\n").pop())
  assert.equal(r.antes, 0)
  assert.ok(r.dentro >= 1, "durante la instalación TIENE que haber manejador de SIGINT")
  assert.equal(r.despues, 0, "y no se puede quedar puesto al acabar")
})

// ------------------------------------------------------------------ gaps B-5 y B-6: qué se sabe lanzar

test("una extensión que `correr()` no lanza es `no-ejecutable`, no `si`", () => {
  const previo = process.env.PATHEXT
  try {
    process.env.PATHEXT = ".COM;.EXE;.BAT;.CMD;.VBS;.JS;.WS;.WSF;.MSC;.PS1"
    for (const mala of ["C:\\bin\\claude.ps1", "C:\\bin\\claude.vbs", "C:\\bin\\claude.js",
      "C:\\bin\\claude.wsf", "C:\\bin\\claude.msc", "C:\\bin\\claude.cpl"]) {
      assert.deepEqual(elegirEjecutable([mala], "win32"), { ruta: mala, ejecutable: false },
        `${mala} no se puede lanzar desde Node: darlo por bueno era un EFTYPE`)
    }
    // Y si conviven, se coge la que sí se sabe lanzar
    assert.deepEqual(elegirEjecutable(["C:\\bin\\claude.ps1", "C:\\bin\\claude.cmd"], "win32"),
      { ruta: "C:\\bin\\claude.cmd", ejecutable: true })
  } finally {
    if (previo === undefined) delete process.env.PATHEXT
    else process.env.PATHEXT = previo
  }
})

test("con un `claude.ps1` en el PATH se usa el respaldo, no se intenta lanzar",
  { skip: process.platform !== "win32" ? "solo en Windows" : false }, () => {
    const tmp = tmpProj()
    try {
      const bin = join(tmp, "bin"), cfg = join(tmp, "claude"), hogar = join(tmp, "home")
      for (const d of [bin, cfg, hogar]) mkdirSync(d, { recursive: true })
      writeFileSync(join(bin, "claude.ps1"), "exit 0\n")
      const env = conPath([bin, SIN_CLI].join(delimiter), {
        CLAUDE_CONFIG_DIR: cfg, HOME: hogar, USERPROFILE: hogar,
        PATHEXT: ".COM;.EXE;.BAT;.CMD;.VBS;.PS1",
      })
      const out = cli(["install", "-p", "claude-code", "--scope", "user", "-y"], { env })
      assert.match(out, /no ejecutable desde Node/)
      assert.ok(existsSync(join(cfg, "plugins", "installed_plugins.json")), "el respaldo tiene que entrar")
    } finally {
      rmSync(tmp, { recursive: true, force: true })
    }
  })

test("se recorre en el ORDEN de PATHEXT, que es el del intérprete de comandos", () => {
  const previo = process.env.PATHEXT
  const candidatos = ["C:\\bin\\claude.cmd", "C:\\bin\\claude.exe"]
  try {
    process.env.PATHEXT = ".COM;.EXE;.BAT;.CMD"          // el defecto de Windows
    assert.deepEqual(elegirEjecutable(candidatos, "win32"), { ruta: "C:\\bin\\claude.exe", ejecutable: true },
      "con el instalador nativo (.exe) y los shims de npm (.cmd) conviviendo, manda el .exe")
    delete process.env.PATHEXT                            // sin la variable, el mismo defecto
    assert.deepEqual(elegirEjecutable(candidatos, "win32"), { ruta: "C:\\bin\\claude.exe", ejecutable: true })
    process.env.PATHEXT = ".CMD;.EXE"                     // y si el usuario la cambia, se le hace caso
    assert.deepEqual(elegirEjecutable(candidatos, "win32"), { ruta: "C:\\bin\\claude.cmd", ejecutable: true })
  } finally {
    if (previo === undefined) delete process.env.PATHEXT
    else process.env.PATHEXT = previo
  }
})

// ------------------------------------------------------------------ gap B-7: escritura atómica

test("un fichero del registro VACÍO que ya existía es un error, no un `{}`", () => {
  const tmp = tmpProj()
  try {
    const cfg = join(tmp, "claude"), hogar = join(tmp, "home")
    mkdirSync(cfg, { recursive: true })
    mkdirSync(hogar, { recursive: true })
    writeFileSync(join(cfg, "settings.json"), "   \n", "utf8")   // lo que deja una escritura cortada
    const env = conPath(SIN_CLI, { CLAUDE_CONFIG_DIR: cfg, HOME: hogar, USERPROFILE: hogar })
    let err = null
    try { cli(["install", "-p", "claude-code", "--scope", "user", "-y"], { env }) } catch (e) { err = e }
    assert.ok(err, "tratarlo como `{}` hacía invisible la pérdida del settings.json del usuario")
    assert.match(`${err.stdout || ""}${err.stderr || ""}`, /está vacío/)
    assert.equal(readFileSync(join(cfg, "settings.json"), "utf8"), "   \n", "y no se toca")
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

test("un fichero que NO existe se crea (y no quedan temporales de la escritura atómica)", () => {
  const tmp = tmpProj()
  try {
    const cfg = join(tmp, "claude"), hogar = join(tmp, "home")
    mkdirSync(cfg, { recursive: true })
    mkdirSync(hogar, { recursive: true })
    const env = conPath(SIN_CLI, { CLAUDE_CONFIG_DIR: cfg, HOME: hogar, USERPROFILE: hogar })
    cli(["install", "-p", "claude-code", "--scope", "user", "-y", "-q"], { env })
    const st = JSON.parse(readFileSync(join(cfg, "settings.json"), "utf8"))
    assert.equal(st.enabledPlugins["custom-agents@daycry"], true)
    const sueltos = [...readdirSync(cfg), ...readdirSync(join(cfg, "plugins"))].filter((f) => f.includes(".tmp-"))
    assert.deepEqual(sueltos, [], "el temporal de la escritura atómica se renombra, no se queda")
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

// ------------------------------------------------------------------ gap B-8: los cambios locales

test("al migrar de copy a plugin, un fichero EDITADO por el usuario no se borra", () => {
  const tmp = tmpProj()
  try {
    const proj = join(tmp, "proy"), cfg = join(tmp, "claude"), hogar = join(tmp, "home")
    for (const d of [proj, cfg, hogar]) mkdirSync(d, { recursive: true })
    const env = conPath(SIN_CLI, { CLAUDE_CONFIG_DIR: cfg, HOME: hogar, USERPROFILE: hogar })
    cli(["install", "-p", "claude-code", "--mode", "copy", "--dir", proj, "-y", "-q"], { env })
    const mio = join(proj, ".claude", "agents", "implementer.md")
    writeFileSync(mio, readFileSync(mio, "utf8") + "\n<!-- lo he tocado yo -->\n", "utf8")

    const out = cli(["install", "-p", "claude-code", "--dir", proj, "-y"], { env })
    assert.match(out, /cambios locales en 1 fichero/)
    assert.match(out, /implementer\.md/)
    assert.ok(existsSync(mio), "`-y` no es «bórrame lo que quieras»: el cambio del usuario se queda")
    assert.match(readFileSync(mio, "utf8"), /lo he tocado yo/)
    assert.ok(!existsSync(join(proj, ".claude", "agents", "reviewer.md")),
      "lo que NO tocó sí se limpia, como antes")
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

// ------------------------------------------------------------------ gap A-1/B-10: poda por raíz

test("uninstall retires the project instance and preserves populated shared caches", () => {
  const tmp = tmpProj()
  try {
    const proj = join(tmp, "proy"), cfg = join(tmp, "claude"), hogar = join(tmp, "home")
    for (const d of [proj, cfg, hogar]) mkdirSync(d, { recursive: true })
    const env = conPath(SIN_CLI, { CLAUDE_CONFIG_DIR: cfg, HOME: hogar, USERPROFILE: hogar })
    cli(["install", "-p", "claude-code", "--dir", proj, "-y", "-q"], { env })
    assert.ok(existsSync(join(cfg, "plugins", "cache", "daycry")), "los ficheros van a <cfg>/plugins…")
    const ajeno = join(cfg, "plugins", "marketplaces", "otro-mkt")
    mkdirSync(ajeno, { recursive: true })

    cli(["uninstall", "-p", "claude-code", "--dir", proj, "-q"], { env })
    assert.ok(!existsSync(join(proj,'.claude',MANIFEST_PLUGIN)), 'The project receipt is removed.')
    assert.ok(existsSync(join(cfg,'plugins','cache','daycry','custom-agents',VERSION,'hooks','hooks.json')))
    assert.ok(existsSync(join(cfg,'plugins','marketplaces','daycry','.custom-agents-cache.json')))
    assert.ok(existsSync(ajeno), "pero sin tocar un directorio ajeno")
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

test("prefijoComun no se sube por encima de lo razonable", () => {
  assert.equal(prefijoComun([join("C:", "a", "b", "c"), join("C:", "a", "b", "d")]), join("C:", "a", "b"))
  assert.equal(prefijoComun([join("C:", "a"), join("C:", "b")]), null, "dos segmentos es demasiado arriba")
  assert.equal(prefijoComun([]), null)
})

// ------------------------------------------------------------------ gap B-9: barras antes de comillas

test("una ruta acabada en barra invertida no se come el argumento siguiente", () => {
  assert.equal(argCmd("C:\\mi clon\\"), '"C:\\mi clon\\\\"',
    "regla MSVCRT: las barras que preceden a una comilla se duplican")
  assert.equal(argCmd("sin barras"), '"sin barras"')
  if (process.platform !== "win32") return
  const tmp = tmpProj()
  try {
    const eco = join(tmp, "eco.js")
    writeFileSync(eco, "console.log(JSON.stringify(process.argv.slice(2)))\n")
    const lanzador = join(tmp, "eco.cmd")
    writeFileSync(lanzador, `@echo off\r\n"${process.execPath}" "${eco}" %*\r\n`)
    const casos = ["--source", "C:\\mi clon\\", "--scope", "user"]
    const linea = [lanzador, ...casos].map(argCmd).join(" ")
    const out = execFileSync(process.env.COMSPEC || "cmd.exe", ["/d", "/s", "/c", `"${linea}"`],
      { encoding: "utf8", windowsVerbatimArguments: true })
    assert.deepEqual(JSON.parse(out.trim()), casos, "la barra final se comía el --scope")
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

// ------------------------------------------------------------------ gap B-11: timeout validado

test("un timeout que no es un entero > 0 avisa y cae al defecto", () => {
  assert.deepEqual(validarTimeout(undefined), { ms: 120_000, aviso: null })
  assert.deepEqual(validarTimeout(""), { ms: 120_000, aviso: null })
  assert.deepEqual(validarTimeout("5000"), { ms: 5000, aviso: null })
  for (const malo of ["-1", "0", "abc", "1.5"]) {
    const r = validarTimeout(malo)
    assert.equal(r.ms, 120_000, `${malo} tiene que caer al defecto, no hacer fallar todos los exec`)
    assert.match(r.aviso, /CUSTOM_AGENTS_EXEC_TIMEOUT_MS/)
  }
  const url = new URL("../install/install.mjs", import.meta.url).href
  const guion = `import { TIMEOUT_EXEC } from ${JSON.stringify(url)}; console.log(TIMEOUT_EXEC)`
  const leer = (v) => execFileSync(process.execPath, ["--input-type=module", "-e", guion],
    { encoding: "utf8", env: { ...process.env, CUSTOM_AGENTS_EXEC_TIMEOUT_MS: v } }).trim()
  assert.equal(leer("-1"), "120000", "`timeout out of range` hacía fallar hasta el respaldo")
  assert.equal(leer("0"), "120000")
})

// ------------------------------------------------------------------ gap B-12: matar el árbol

test("al expirar se mata el ÁRBOL y el mensaje dice cómo subir el timeout",
  { skip: process.platform !== "win32" ? "solo en Windows" : false }, () => {
    const tmp = tmpProj()
    try {
      const hogar = join(tmp, "home"), bin = join(tmp, "bin")
      mkdirSync(join(hogar, ".codex"), { recursive: true })
      mkdirSync(bin)
      const marca = join(tmp, "el-nieto-siguio-vivo.txt")
      // Identifica un nieto real y comprueba su vida cuando retorna la limpieza. Una marca
      // escrita durante WMIC/CIM no prueba que siga vivo después de matar el árbol.
      writeFileSync(join(bin, "codex.cmd"), [
        "@echo off",
        "if \"%~1\"==\"--version\" (echo codex-cli 0.130.0& exit /b 0)",
        `"${process.execPath}" -e "require('fs').writeFileSync(process.env.MARCA,JSON.stringify({pid:process.pid}));setInterval(()=>{},1000)"`,
        "exit /b 0",
        "",
      ].join("\r\n"))
      const env = conPath([bin, SIN_CLI].join(delimiter), {
        HOME: hogar, USERPROFILE: hogar, MARCA: marca, CUSTOM_AGENTS_EXEC_TIMEOUT_MS: "5000",
      })
      const out = cli(["install", "-p", "codex", "--scope", "user", "-y"], { env })
      assert.match(out, /expiró a los 5 s/, "un `ETIMEDOUT` pelado no dice nada al usuario")
      assert.match(out, /CUSTOM_AGENTS_EXEC_TIMEOUT_MS/)
      assert.ok(existsSync(marca), "la fixture debe iniciar un nieto real antes de comprobar su terminación")
      const { pid } = JSON.parse(readFileSync(marca, "utf8"))
      let vivo = true
      try { process.kill(pid, 0) } catch (e) {
        if (e.code !== "ESRCH") throw e
        vivo = false
      }
      assert.ok(!vivo, "el nieto sobrevivió a la limpieza del timeout: hay que matar el árbol")
    } finally {
      // Solo el PID creado por esta fixture; evita un huérfano incluso con la variante roja.
      if (existsSync(join(tmp, "el-nieto-siguio-vivo.txt"))) {
        const { pid } = JSON.parse(readFileSync(join(tmp, "el-nieto-siguio-vivo.txt"), "utf8"))
        try { execFileSync(join(process.env.SystemRoot, "System32", "taskkill.exe"), ["/T", "/F", "/PID", String(pid)], { stdio: "ignore" }) } catch { /* ya terminó */ }
      }
      rmSync(tmp, { recursive: true, force: true })
    }
  })

// ================================================================== Revisión de dos lentes · intento 3
//
// Un Critical de la MISMA familia que B-1 (la tabla declarada de una cuarta forma) y dos Minor de
// la capa de escritura. El Critical NO se cierra añadiendo una quinta rama al editor: se cierra con
// una POST-CONDICIÓN (`ponerToml` comprueba lo que va a escribir), así que los tests van contra el
// RESULTADO, no contra la forma de entrada, y el oráculo de la tabla de abajo está escrito A MANO
// (no sale del analizador que se está probando) y refrendado por `tomllib` cuando hay Python.

import { openSync, closeSync, statSync } from "node:fs"
import { escribirAtomico, drenarAvisosEscritura } from "../install/install.mjs"

const BASE_TOML = 'model = "gpt-5"\n\n[mcp_servers.atlassian]\ncommand = "npx"\n'

/** Parsea un TOML con `tomllib` y devuelve el dict como objeto, o `null` si no hay Python. */
function tomllibLee(ruta) {
  const guion = "import tomllib,sys,json\nprint(json.dumps(tomllib.load(open(sys.argv[1],'rb'))))\n"
  for (const py of ["python3", "python"]) {
    try {
      return JSON.parse(execFileSync(py, ["-c", guion, ruta],
        { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] }).trim())
    } catch (e) {
      if (e?.stderr && /tomllib|Traceback/.test(String(e.stderr))) {
        assert.fail(`el TOML resultante no parsea con tomllib:\n${readFileSync(ruta, "utf8")}\n${e.stderr}`)
      }
    }
  }
  return null   // sin Python: quedan la tabla escrita a mano y las aserciones de texto
}

/** Escribe el texto en un temporal y se lo da a `tomllib` (que valida Y devuelve el contenido). */
function conTomllib(texto, fn) {
  const tmp = tmpProj()
  try {
    const f = join(tmp, "config.toml")
    writeFileSync(f, texto, "utf8")
    const d = tomllibLee(f)
    if (d !== null) fn(d)
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
}

/**
 * Las CINCO formas en que un `config.toml` real puede tener (o no) declarada la tabla del plugin.
 * `espera` es el texto EXACTO que tiene que quedar tras la primera pasada, fijado a mano leyendo
 * la especificación de TOML — no generado con `ponerToml`.
 */
const FORMAS = [
  {
    nombre: "sin declarar",
    entrada: BASE_TOML,
    espera: BASE_TOML + '\n[plugins."custom-agents@daycry"]\nenabled = true\n',
  },
  {
    nombre: "cabecera",
    entrada: BASE_TOML + '\n[plugins."custom-agents@daycry"]\nenabled = false\n',
    espera: BASE_TOML + '\n[plugins."custom-agents@daycry"]\nenabled = true\n',
  },
  {
    nombre: "clave con punto",
    entrada: 'plugins."custom-agents@daycry".enabled = false\n' + BASE_TOML,
    espera: 'plugins."custom-agents@daycry".enabled = true\n' + BASE_TOML,
  },
  {
    nombre: "tabla en linea",
    entrada: BASE_TOML + '\n[plugins]\n"custom-agents@daycry" = { enabled = false }\n',
    espera: BASE_TOML + '\n[plugins]\n"custom-agents@daycry" = { enabled = true }\n',
  },
  {
    // La 4.ª forma de la familia (gap I3-1): la tabla existe SOLO porque hay una sub-tabla suya.
    // `enabled` NO puede caer dentro de `env`; la super-tabla se declara después, que TOML permite.
    nombre: "sub-tabla implicita",
    entrada: BASE_TOML + '\n[plugins."custom-agents@daycry".env]\nMI_VAR = "1"\n',
    espera: BASE_TOML + '\n[plugins."custom-agents@daycry".env]\nMI_VAR = "1"\n' +
      '\n[plugins."custom-agents@daycry"]\nenabled = true\n',
  },
]

for (const forma of FORMAS) {
  test(`forma «${forma.nombre}» — dos pasadas y uninstall dejan el TOML sano`, () => {
    const p1 = ponerToml(forma.entrada, TABLA, "enabled", true, { fichero: "config.toml" })
    assert.equal(p1, forma.espera, "la primera pasada no coincide con el resultado fijado a mano")

    const p2 = ponerToml(p1, TABLA, "enabled", true, { fichero: "config.toml" })
    assert.equal(p2, p1, "la segunda pasada (la ruta normal de actualizacion) tiene que ser idempotente")

    // `uninstall` no re-crea nada, pero sí apaga lo que dejó puesto la instalación.
    const un = ponerToml(p2, TABLA, "enabled", false, { soloSiExiste: true, fichero: "config.toml" })
    assert.match(un, /enabled = false/)

    for (const [pase, texto, valor] of [["1", p1, true], ["2", p2, true], ["uninstall", un, false]]) {
      conTomllib(texto, (d) => {
        assert.equal(d.plugins?.["custom-agents@daycry"]?.enabled, valor,
          `${forma.nombre} · pase ${pase}: tomllib no ve el valor donde Codex lo busca`)
        assert.equal(d.model, "gpt-5", "se ha perdido una clave del usuario")
        assert.equal(d.mcp_servers?.atlassian?.command, "npx", "se han perdido los mcp_servers")
        if (forma.nombre === "sub-tabla implicita") {
          assert.equal(d.plugins["custom-agents@daycry"].env?.MI_VAR, "1", "la sub-tabla del usuario se ha perdido")
        }
      })
    }
  })
}

test("`features.hooks` con [features.web] declarado cae en features, no en features.web", () => {
  const entrada = BASE_TOML + "\n[features.web]\nsearch = true\n"
  const p1 = ponerToml(entrada, "features", "hooks", true, { fichero: "config.toml" })
  assert.equal(p1, entrada + "\n[features]\nhooks = true\n")
  assert.equal(ponerToml(p1, "features", "hooks", true, {}), p1, "segunda pasada")
  conTomllib(p1, (d) => {
    assert.equal(d.features.hooks, true)
    assert.equal(d.features.web.search, true, "la sub-tabla del usuario se ha perdido")
  })
})

test("la post-condicion NO escribe si la clave no habria quedado unica", () => {
  // Un fichero con la clave declarada dos veces: el editor cambiaría UNA y el resultado seguiría
  // teniendo dos declaraciones. Antes se escribía igual; ahora el paso falla y no toca nada.
  const roto = '[plugins."custom-agents@daycry"]\nenabled = false\nenabled = false\n'
  assert.throws(() => ponerToml(roto, TABLA, "enabled", true, { fichero: "config.toml" }),
    (e) => /no toco el fichero/.test(e.message) && /2 veces/.test(e.message) &&
      /config\.toml/.test(e.message) && /plugins\."custom-agents@daycry"\.enabled/.test(e.message))
})

test("instalar de verdad sobre la sub-tabla implicita — dos pasadas y uninstall", () => {
  const caso = instalarCodexCon(BASE_TOML + '\n[plugins."custom-agents@daycry".env]\nMI_VAR = "1"\n')
  try {
    assert.equal(caso.error, null, "esta forma se arregla sola: el paso no puede fallar")
    const tras1 = tomllibLee(caso.config)
    if (tras1 !== null) {
      assert.equal(tras1.plugins["custom-agents@daycry"].enabled, true,
        "el instalador decia «223 pasos aplicados» con el enabled DENTRO de env")
      assert.equal(tras1.plugins["custom-agents@daycry"].env.MI_VAR, "1")
      assert.equal(tras1.model, "gpt-5")
    }
    cli(["install", "-p", "codex", "--scope", "user", "-y"], { env: caso.env })   // 2.ª pasada
    const tras2 = tomllibLee(caso.config)
    if (tras2 !== null) {
      assert.equal(tras2.plugins["custom-agents@daycry"].enabled, true)
      assert.equal(tras2.model, "gpt-5", "la 2.a pasada perdia `model` y `mcp_servers`")
      assert.equal(tras2.mcp_servers.atlassian.command, "npx")
    }
    cli(["uninstall", "-p", "codex", "--scope", "user", "-q"], { env: caso.env })
    const tras3 = tomllibLee(caso.config)
    if (tras3 !== null) {
      assert.equal(tras3.plugins["custom-agents@daycry"].enabled, false)
      assert.equal(tras3.model, "gpt-5")
    }
  } finally {
    rmSync(caso.tmp, { recursive: true, force: true })
  }
})

test("escrituraDirecta: con el destino abierto por otro proceso no se escribe in situ", () => {
  const tmp = tmpProj()
  try {
    const p = join(tmp, "settings.json")
    writeFileSync(p, "viejo\n", "utf8")
    drenarAvisosEscritura()
    const fd = openSync(p, "r")           // en Windows esto hace que el `rename` dé EPERM
    let error = null
    try {
      escribirAtomico(p, "nuevo\n")
    } catch (e) {
      error = e
    } finally {
      closeSync(fd)
    }
    if (process.platform === "win32" && error) {
      assert.equal(readFileSync(p, "utf8"), "viejo\n", "sin reemplazo atómico el original se conserva entero")
      assert.match(error.message, /no lo he tocado/)
      assert.ok(error.message.includes(p), "el error tiene que nombrar el fichero")
    } else {
      assert.equal(error, null, "sin bloqueo el rename con el fichero abierto funciona")
      assert.equal(readFileSync(p, "utf8"), "nuevo\n")
    }
    assert.deepEqual(drenarAvisosEscritura(), [], "no hay escritura directa de la que avisar")
    assert.equal(readdirSync(tmp).length, 1, "no puede quedar ningun temporal por el camino")
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

test("el rename no puede cambiarle los permisos al fichero del usuario", () => {
  const tmp = tmpProj()
  try {
    const p = join(tmp, "settings.json")
    writeFileSync(p, "{}\n", "utf8")
    chmodSync(p, 0o600)
    const antes = statSync(p).mode & 0o7777
    escribirAtomico(p, '{"a":1}\n')
    const despues = statSync(p).mode & 0o7777
    assert.equal(despues.toString(8), antes.toString(8),
      "el rename sustituye el inodo: un settings.json en 600 acababa en 644")
    // En Windows solo existe el bit de solo-lectura (0600 se lee como 0666), así que la igualdad
    // de arriba es lo único comprobable ahí; el valor exacto solo se puede exigir en POSIX.
    if (process.platform !== "win32") assert.equal(despues, 0o600)
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

// ============================================== auditoria-astra T-03 · escritura sin pérdida de datos
//
// #3: si el reemplazo atómico falla, NUNCA se escribe in situ. #10: una fusión no publica sobre una
// edición hecha entre leer y escribir. #11: el temporal nace 0600 y un `chmod` fallido avisa. El
// `rename` se inyecta (`ops`) para provocar el bloqueo y observar el temporal en cualquier sistema.

const bloqueoEPERM = () => { throw Object.assign(new Error("EPERM: operation not permitted, rename"), { code: "EPERM" }) }

test("escrituraDirecta: con el reemplazo atómico bloqueado se conserva el original y no queda nada a medias", () => {
  const tmp = tmpProj()
  try {
    const p = join(tmp, "settings.json")
    writeFileSync(p, '{"mio":1}\n', "utf8")
    drenarAvisosEscritura()
    let intentos = 0
    let error = null
    try {
      escribirAtomico(p, '{"nuestro":1}\n', { ops: { renameSync: () => { intentos++; bloqueoEPERM() } } })
    } catch (e) { error = e }
    assert.equal(readFileSync(p, "utf8"), '{"mio":1}\n', "el fichero del usuario se tiene que conservar intacto")
    assert.ok(error, "un reemplazo imposible es un error del paso, no una escritura directa")
    assert.equal(error.code, "EPERM")
    assert.match(error.message, /no lo he tocado/)
    assert.match(error.message, /vuelve a ejecutar el instalador/)
    assert.ok(intentos >= 3, `un bloqueo pasajero (antivirus, indexador) merece reintentos: hubo ${intentos}`)
    assert.deepEqual(readdirSync(tmp), ["settings.json"], "ni temporales ni copias a medias")
    assert.deepEqual(drenarAvisosEscritura(), [], "no hubo escritura directa de la que avisar")
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

test("escrituraDirecta: un error que no es de bloqueo no se reintenta y tampoco escribe", () => {
  const tmp = tmpProj()
  try {
    const p = join(tmp, "a.json")
    writeFileSync(p, "{}\n")
    let intentos = 0
    assert.throws(() => escribirAtomico(p, '{"b":1}\n', { ops: { renameSync: () => {
      intentos++
      throw Object.assign(new Error("ENOSPC: no space left on device"), { code: "ENOSPC" })
    } } }), /ENOSPC/)
    assert.equal(intentos, 1)
    assert.equal(readFileSync(p, "utf8"), "{}\n")
    assert.deepEqual(readdirSync(tmp), ["a.json"])
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

test("escrituraDirecta: en win32 un original de solo lectura se diagnostica como tal y no se toca", {
  skip: process.platform !== "win32" && "el atributo de solo lectura que bloquea el rename es de Windows; en POSIX el rename lo decide el directorio",
}, () => {
  const tmp = tmpProj()
  try {
    const p = join(tmp, "settings.json")
    writeFileSync(p, '{"mio":1}\n', "utf8")
    chmodSync(p, 0o444)
    let error = null
    const t0 = Date.now()
    try { escribirAtomico(p, '{"nuestro":1}\n') } catch (e) { error = e }
    const ms = Date.now() - t0
    chmodSync(p, 0o666)
    assert.ok(error, "un original de solo lectura no se reemplaza")
    assert.equal(error.code, "EPERM")
    assert.match(error.message, /solo lectura/, "la causa es el atributo, no otro proceso")
    assert.doesNotMatch(error.message, /otro proceso/)
    assert.match(error.message, /attrib -R/, "el remedio correcto: quitar el atributo")
    assert.match(error.message, /no lo he tocado/)
    assert.ok(ms < 400, `un atributo no se arregla esperando: no se reintenta (${ms} ms)`)
    assert.equal(readFileSync(p, "utf8"), '{"mio":1}\n')
    assert.deepEqual(readdirSync(tmp), ["settings.json"])
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

test("conflicto de edicion: una fusión se repite sobre la edición hecha entre leer y publicar", () => {
  const aplicarMerge = installerModule.aplicarMerge
  assert.equal(typeof aplicarMerge, "function", "falta la fusión que revalida la identidad del fichero antes de publicar")
  const tmp = tmpProj()
  try {
    const p = join(tmp, "opencode.json")
    const paso = { type: "merge", to: p, merge: { $schema: "https://opencode.ai/config.json" } }
    writeFileSync(p, JSON.stringify({ model: "a" }))
    let llamadas = 0
    const r = aplicarMerge(paso, { antesDePublicar: () => {
      if (llamadas++ === 0) writeFileSync(p, JSON.stringify({ model: "editado", theme: "x" }))
    } })
    assert.equal(llamadas, 2, "la fusión se tiene que repetir sobre lo que el usuario dejó")
    assert.equal(r.escrito, true)
    assert.deepEqual(JSON.parse(readFileSync(p, "utf8")),
      { model: "editado", theme: "x", $schema: "https://opencode.ai/config.json" }, "se pisó la edición del usuario")
    assert.deepEqual(readdirSync(tmp), ["opencode.json"])
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

test("conflicto de edicion: si el fichero no deja de cambiar se devuelve conflicto sin pisarlo", () => {
  const aplicarMerge = installerModule.aplicarMerge
  assert.equal(typeof aplicarMerge, "function", "falta la fusión que revalida la identidad del fichero antes de publicar")
  const tmp = tmpProj()
  try {
    const p = join(tmp, "opencode.json")
    writeFileSync(p, JSON.stringify({ model: "b" }))
    let n = 0
    assert.throws(() => aplicarMerge({ type: "merge", to: p, merge: { $schema: "S" } },
      { antesDePublicar: () => writeFileSync(p, JSON.stringify({ model: `ed${++n}` })) }),
    (e) => e.code === "ECONFLICTO" && /cambió mientras/.test(e.message) && e.message.includes(p))
    assert.deepEqual(JSON.parse(readFileSync(p, "utf8")), { model: `ed${n}` }, "la última edición del usuario manda")
    assert.deepEqual(readdirSync(tmp), ["opencode.json"])
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

test("conflicto de edicion: el guard de escribirAtomico se comprueba antes de cada reintento de rename", () => {
  const tmp = tmpProj()
  try {
    const p = join(tmp, "c.json")
    writeFileSync(p, "{}\n")
    let rename = 0, guard = 0
    assert.throws(() => escribirAtomico(p, "{}\n", {
      guard: () => { guard++; if (rename >= 1) throw Object.assign(new Error("cambió"), { code: "ECONFLICTO" }) },
      ops: { renameSync: () => { rename++; bloqueoEPERM() } },
    }), (e) => e.code === "ECONFLICTO")
    assert.equal(rename, 1)
    assert.equal(guard, 2)
    assert.deepEqual(readdirSync(tmp), ["c.json"])
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

test("temporal 0600: con umask 022 el fichero 0600 del usuario no pasa nunca por 0644",
  { skip: process.platform === "win32" ? "win32 no tiene bits de grupo/otros: el modo del temporal solo se comprueba en POSIX (Linux en CI)" : false }, () => {
  const tmp = tmpProj()
  const umaskPrevio = process.umask(0o022)
  try {
    const p = join(tmp, "settings.json")
    writeFileSync(p, "{}\n")
    chmodSync(p, 0o600)
    let visto = null
    escribirAtomico(p, '{"a":1}\n', { ops: { renameSync: (desde, hasta) => {
      visto = statSync(desde).mode & 0o7777
      renameSync(desde, hasta)
    } } })
    assert.notEqual(visto, null, "el rename inyectado no se usó")
    assert.equal(visto.toString(8), "600", "el temporal era legible por otros antes del rename")
    assert.equal((statSync(p).mode & 0o7777).toString(8), "600")
    // Un fichero nuevo recibe el modo por defecto (0666 & ~umask), no 0600.
    const nuevo = join(tmp, "nuevo.json")
    escribirAtomico(nuevo, "{}\n")
    assert.equal((statSync(nuevo).mode & 0o7777).toString(8), "644")
  } finally {
    process.umask(umaskPrevio)
    rmSync(tmp, { recursive: true, force: true })
  }
})

test("temporal 0600: un fallo al fijar los permisos avisa, no se silencia", () => {
  const tmp = tmpProj()
  try {
    const p = join(tmp, "settings.json")
    writeFileSync(p, "{}\n")
    if (process.platform !== "win32") chmodSync(p, 0o644)
    drenarAvisosEscritura()
    escribirAtomico(p, '{"a":1}\n', { ops: { fchmodSync: () => { throw Object.assign(new Error("EPERM fchmod"), { code: "EPERM" }) } } })
    assert.equal(readFileSync(p, "utf8"), '{"a":1}\n')
    const avisos = drenarAvisosEscritura()
    assert.equal(avisos.length, 1, "un chmod fallido se tiene que decir")
    assert.ok(avisos[0].includes(p))
    assert.match(avisos[0], /permisos/)
    // y el resultado nunca es más permisivo que el original (0644)
    if (process.platform !== "win32") assert.equal(statSync(p).mode & 0o7777 & ~0o644, 0)
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})

// ============================================== revisión I2 · estado EFECTIVO del registro
//
// El hilo de los gaps B-1/B-2/A-3/B-7: «hay un apunte en algún fichero» no es «este plugin está
// activo para esta carpeta». `leerRegistro` recorre TODOS los descriptores y resuelve con las
// mismas reglas que `estado_plugin()` de `agent-kits/shared/doctor.py`.

test("fusionar una lista sobre un valor del usuario no lo hace desaparecer", () => {
  drenarAvisosEscritura()
  // escalar: se conserva DELANTE (sigue siendo suyo) y se avisa
  const [out, add] = fusionar({ plugin: "mi-plugin.js" }, { plugin: ["./nuestro.js"] })
  assert.deepEqual(out.plugin, ["mi-plugin.js", "./nuestro.js"])
  assert.deepEqual(add, ["plugin"])
  let avisos = drenarAvisosEscritura()
  assert.equal(avisos.length, 1)
  assert.match(avisos[0], /plugin: tu valor "mi-plugin\.js" no era una lista/)

  // objeto: no se puede convertir sin cambiar lo que significa → no se toca, y se dice
  const [out2, add2] = fusionar({ plugin: { a: 1 } }, { plugin: ["./nuestro.js"] })
  assert.deepEqual(out2.plugin, { a: 1 }, "la clave del usuario se queda como estaba")
  assert.deepEqual(add2, [])
  avisos = drenarAvisosEscritura()
  assert.equal(avisos.length, 1)
  assert.match(avisos[0], /no es una lista y no puedo añadirle/)

  // y lo de siempre sigue igual: lista sobre lista, unión sin duplicar y sin avisos
  const [out3] = fusionar({ plugin: ["./nuestro.js"] }, { plugin: ["./nuestro.js"] })
  assert.deepEqual(out3.plugin, ["./nuestro.js"])
  assert.deepEqual(drenarAvisosEscritura(), [])
})

test("OpenCode V2: conserva config heredada escalar y registra el paquete en plugins", () => {
  const proj = tmpProj()
  try {
    writeFileSync(join(proj, "opencode.json"), JSON.stringify({ plugin: "mi-plugin.js" }))
    const salida = cli(["install", "-p", "opencode", "-y", "--dir", proj])
    const cfg = JSON.parse(readFileSync(join(proj, "opencode.json"), "utf8"))
    assert.equal(cfg.plugin, "mi-plugin.js",
      "el plugin del usuario no desaparece, y va el primero")
    assert.deepEqual(cfg.plugins, [rutaPluginOpencode(join(proj, ".opencode"), "project")])
  } finally {
    rmSync(proj, { recursive: true, force: true })
  }
})

test("leerRegistro mira TODOS los descriptores y un `false` explícito manda", () => {
  const proj = tmpProj()
  try {
    const instalados = join(proj, "installed_plugins.json")
    const ajustes = join(proj, "settings.json")
    writeFileSync(instalados, JSON.stringify(
      { version: 2, plugins: { "custom-agents@daycry": [{ scope: "user", version: "1.0.0" }] } }))
    const desc = [
      { fichero: instalados, tipo: "json-instalados", ruta: "plugins", clave: "custom-agents@daycry", scope: "user" },
      { fichero: ajustes, tipo: "json-prefijo", ruta: "enabledPlugins", clave: "custom-agents@daycry" },
    ]
    assert.equal(leerRegistro(desc).registrado, true, "alta sin `enabledPlugins`: cuenta")

    writeFileSync(ajustes, JSON.stringify({ enabledPlugins: { "custom-agents@daycry": false } }))
    const apagado = leerRegistro(desc)
    assert.equal(apagado.registrado, false, "el `false` del segundo descriptor manda sobre el alta del primero")
    assert.equal(apagado.apagadoEn, ajustes)

    // gap B-7: solo `true` habilita; cualquier otro valor es un valor inválido, no un alta
    for (const v of [0, null, "", "false", "true"]) {
      writeFileSync(ajustes, JSON.stringify({ enabledPlugins: { "custom-agents@daycry": v } }))
      const r = leerRegistro([desc[1]])
      assert.equal(r.registrado, false, `valor ${JSON.stringify(v)} no habilita`)
      assert.equal(r.invalidoEn, ajustes)
    }

    // gap B-3: otro marketplace no influye
    writeFileSync(ajustes, JSON.stringify({ enabledPlugins: { "custom-agents@otro": false } }))
    assert.equal(leerRegistro([desc[1]]).registrado, false)
    assert.equal(leerRegistro([desc[1]]).apagadoEn, null, "`custom-agents@otro` no apaga el nuestro")
  } finally {
    rmSync(proj, { recursive: true, force: true })
  }
})

test("una entrada de `installed_plugins.json` solo vale para SU scope y SU proyecto", () => {
  const proj = tmpProj()
  const otro = tmpProj()
  try {
    const instalados = join(proj, "installed_plugins.json")
    const desc = (scope, dir) => [{
      fichero: instalados, tipo: "json-instalados", ruta: "plugins",
      clave: "custom-agents@daycry", scope, proyecto: resolve(dir),
    }]
    const escribir = (e) => writeFileSync(instalados, JSON.stringify(
      { version: 2, plugins: { "custom-agents@daycry": [e] } }))

    escribir({ scope: "project", projectPath: otro, version: "1.0.0" })
    assert.equal(leerRegistro(desc("project", proj)).registrado, false,
      "un alta hecha desde OTRO proyecto no registra esta carpeta")
    assert.equal(leerRegistro(desc("user", proj)).registrado, false,
      "ni cuenta como alta de usuario")

    escribir({ scope: "project", projectPath: proj, version: "1.0.0" })
    assert.equal(leerRegistro(desc("project", proj)).registrado, true)

    escribir({ scope: "user", version: "1.0.0" })
    assert.equal(leerRegistro(desc("user", proj)).registrado, true)
    assert.equal(leerRegistro(desc("project", proj)).registrado, false,
      "una entrada de usuario no es el registro del scope `project`")
  } finally {
    for (const d of [proj, otro]) rmSync(d, { recursive: true, force: true })
  }
})

test("instalado por la vía sin CLI en scope project, `status` lo ve (y el de otro proyecto, no)", () => {
  const proj = tmpProj()
  const otro = tmpProj()
  const cfg = tmpProj()
  const hogar = join(cfg, "home")
  mkdirSync(hogar, { recursive: true })
  const env = conPath(SIN_CLI, { CLAUDE_CONFIG_DIR: cfg, HOME: hogar, USERPROFILE: hogar })
  try {
    cli(["install", "-p", "claude-code", "--scope", "project", "-y", "--dir", proj, "-q"], { env })
    const ip = JSON.parse(readFileSync(join(cfg, "plugins", "installed_plugins.json"), "utf8"))
    assert.equal(ip.plugins["custom-agents@daycry"][0].projectPath, resolve(proj),
      "la entrada dice a qué proyecto pertenece: sin eso no se puede atribuir")
    assert.match(cli(["status", "--dir", proj], { env }), /project: registrado: sí/)
    // el MISMO registro, desde otro proyecto: no es suyo
    const desdeOtro = cli(["status", "--dir", otro], { env })
    assert.doesNotMatch(desdeOtro, /project: registrado: sí/,
      "un alta de scope project de otra carpeta no puede dar por instalada esta")
  } finally {
    for (const d of [proj, otro, cfg]) rmSync(d, { recursive: true, force: true })
  }
})

test("`status` dice que está APAGADO en vez de un «no» a secas", () => {
  const proj = tmpProj()
  const cfg = tmpProj()
  const env = { ...process.env, NO_COLOR: "1", CLAUDE_CONFIG_DIR: cfg }
  try {
    mkdirSync(join(cfg, "plugins"), { recursive: true })
    writeFileSync(join(cfg, "plugins", "installed_plugins.json"), JSON.stringify(
      { version: 2, plugins: { "custom-agents@daycry": [{ scope: "user", version: VERSION }] } }))
    writeFileSync(join(cfg, "settings.json"), JSON.stringify(
      { enabledPlugins: { "custom-agents@daycry": false } }))
    const s = cli(["status", "--dir", proj], { env })
    assert.match(s, /user: registrado: no/)
    assert.match(s, /APAGADO/, "y dice por qué, que es lo que el usuario tiene que arreglar")
  } finally {
    for (const d of [proj, cfg]) rmSync(d, { recursive: true, force: true })
  }
})

// ====================================== revisión I2 · intento 3: la pila de precedencia entera
//
// `enabledPlugins` se puede escribir en CUALQUIER fichero de ajustes
// (`settings-reference#enabledplugins`: «Scope: Any file») y manda el de más arriba
// (`settings#settings-precedence`: «Managed > command line > Project local > Shared project >
// User»). `.claude/settings.local.json` es donde escribe `claude plugin disable --scope local`:
// leer solo `settings.json` daba «registrado: sí» con el plugin apagado.

test("un `false` en `local` manda sobre el `true` de `project` y de `user`", () => {
  const proj = tmpProj()
  try {
    const f = (n) => join(proj, n)
    const desc = [
      { fichero: f("user.json"), tipo: "json-prefijo", ruta: "enabledPlugins", clave: "custom-agents@daycry", nivel: "user" },
      { fichero: f("project.json"), tipo: "json-prefijo", ruta: "enabledPlugins", clave: "custom-agents@daycry", nivel: "project" },
      { fichero: f("local.json"), tipo: "json-prefijo", ruta: "enabledPlugins", clave: "custom-agents@daycry", nivel: "local" },
      { fichero: f("managed.json"), tipo: "json-prefijo", ruta: "enabledPlugins", clave: "custom-agents@daycry", nivel: "managed" },
    ]
    const poner = (n, v) => writeFileSync(f(n), JSON.stringify({ enabledPlugins: { "custom-agents@daycry": v } }))

    poner("user.json", true)
    poner("project.json", true)
    assert.equal(leerRegistro(desc).registrado, true, "sin `local` manda `project`")

    poner("local.json", false)
    const apagado = leerRegistro(desc)
    assert.equal(apagado.registrado, false, "`local` está por encima de `project` y de `user`")
    assert.equal(apagado.apagadoEn, f("local.json"), "y se dice EN QUÉ fichero está apagado")

    // y al revés: `local` también manda para activar
    poner("local.json", true)
    poner("project.json", false)
    const activo = leerRegistro(desc)
    assert.equal(activo.registrado, true)
    assert.equal(activo.donde, f("local.json"))

    // `managed` (la organización) manda sobre todos
    poner("managed.json", false)
    assert.equal(leerRegistro(desc).apagadoEn, f("managed.json"))
  } finally {
    rmSync(proj, { recursive: true, force: true })
  }
})

test("`status` ve el apagado de `.claude/settings.local.json`", () => {
  const proj = tmpProj()
  const cfg = tmpProj()
  const hogar = tmpProj()
  // HOME falso: los OTROS proveedores (Codex, OpenCode) leen su config en el HOME de la MÁQUINA
  // y su «registrado: sí» legítimo rompía la aserción global — ningún test toca el HOME real.
  const env = { ...process.env, NO_COLOR: "1", CLAUDE_CONFIG_DIR: cfg,
    HOME: hogar, USERPROFILE: hogar, CODEX_HOME: join(hogar, ".codex"),
    PROGRAMDATA: join(hogar, "ProgramData") }
  try {
    mkdirSync(join(cfg, "plugins"), { recursive: true })
    writeFileSync(join(cfg, "plugins", "installed_plugins.json"), JSON.stringify(
      { version: 2, plugins: { "custom-agents@daycry": [{ scope: "user", version: VERSION }] } }))
    writeFileSync(join(cfg, "settings.json"), JSON.stringify(
      { enabledPlugins: { "custom-agents@daycry": true } }))
    mkdirSync(join(proj, ".claude"), { recursive: true })
    writeFileSync(join(proj, ".claude", "settings.local.json"), JSON.stringify(
      { enabledPlugins: { "custom-agents@daycry": false } }))
    const s = cli(["status", "--dir", proj], { env })
    assert.doesNotMatch(s, /registrado: sí/, "apagado en `local`: no está activo para esta carpeta")
    assert.match(s, /APAGADO/)
    assert.match(s, /settings\.local\.json/, "y se nombra el fichero que manda")
  } finally {
    for (const d of [proj, cfg, hogar]) rmSync(d, { recursive: true, force: true })
  }
})

test("`local` es scope de proyecto (exige `projectPath`) y un scope raro no cuenta", () => {
  const proj = tmpProj()
  try {
    const instalados = join(proj, "installed_plugins.json")
    const desc = (scope) => [{
      fichero: instalados, tipo: "json-instalados", ruta: "plugins",
      clave: "custom-agents@daycry", scope, proyecto: resolve(proj),
    }]
    const escribir = (e) => writeFileSync(instalados, JSON.stringify(
      { version: 2, plugins: { "custom-agents@daycry": [e] } }))

    escribir({ scope: "local", version: "1.0.0" })
    assert.equal(leerRegistro(desc("project")).registrado, false, "`local` sin `projectPath` no se atribuye")
    escribir({ scope: "local", projectPath: proj, version: "1.0.0" })
    assert.equal(leerRegistro(desc("project")).registrado, true, "`local` con SU proyecto sí cuenta")
    assert.equal(leerRegistro(desc("user")).registrado, false, "y no es un alta de usuario")

    // un scope que no es ninguno de los tres documentados NO cae al lado permisivo
    for (const scope of ["raro", "", 7, undefined]) {
      escribir({ scope, projectPath: proj, version: "1.0.0" })
      assert.equal(leerRegistro(desc("project")).registrado, false, `scope ${JSON.stringify(scope)}`)
      assert.equal(leerRegistro(desc("user")).registrado, false, `scope ${JSON.stringify(scope)} como user`)
    }
  } finally {
    rmSync(proj, { recursive: true, force: true })
  }
})

test("`mismaRuta` no lanza con un valor que no es cadena y resuelve enlaces", () => {
  const proj = tmpProj()
  try {
    for (const v of [123, null, undefined, ["x"], { a: 1 }, true]) {
      assert.equal(mismaRuta(v, proj), false, `${JSON.stringify(v)} no casa con nada`)
      assert.equal(mismaRuta(proj, v), false)
    }
    assert.equal(mismaRuta(proj, proj), true)
    assert.equal(mismaRuta(proj + sep, proj), true, "una barra de más es la misma carpeta")
    // una ruta que todavía no existe no se puede resolver: se cae al valor original, no a `false`
    const futura = join(proj, "aun-no")
    assert.equal(mismaRuta(futura, futura), true)
  } finally {
    rmSync(proj, { recursive: true, force: true })
  }
})

test("los pasos `exec` se lanzan EN `--dir`, así que la CLI registra ese proyecto", () => {
  const proj = tmpProj()
  const cfg = tmpProj()
  const bin = mkdtempSync(join(tmpdir(), "ca-bin-"))
  const hogar = join(cfg, "home")
  mkdirSync(hogar, { recursive: true })
  claudeFalso(bin)
  const env = conPath([bin, SIN_CLI].join(delimiter),
    { CLAUDE_CONFIG_DIR: cfg, HOME: hogar, USERPROFILE: hogar })
  try {
    // el instalador se lanza desde OTRA carpeta (como un `npx` desde el repo de turno)
    const salida = cli(["install", "-p", "claude-code", "--scope", "project", "-y", "--dir", proj],
      { env, cwd: bin })
    assert.match(salida, /plugin install/, "se pasó por la CLI, no por el respaldo")
    const ip = JSON.parse(readFileSync(join(cfg, "plugins", "installed_plugins.json"), "utf8"))
    assert.equal(ip.plugins["custom-agents@daycry"][0].projectPath, resolve(proj),
      "la CLI toma el proyecto del cwd: sin `cwd: dir` grababa la carpeta desde la que se lanzó `npx`")
    assert.match(cli(["status", "--dir", proj], { env }), /project: registrado: sí/,
      "y por eso `status` lo ve: antes decía «2 pasos aplicados» y «registrado: no»")
  } finally {
    for (const d of [proj, cfg, bin]) rmSync(d, { recursive: true, force: true })
  }
})

test("ningún paso `exec` de ningún proveedor se queda sin `cwd`", () => {
  const dir = tmpProj()
  try {
    for (const p of PROVIDERS) {
      for (const scope of ["project", "user"]) {
        const plan = buildPlan(p, { dir, scope, root: ROOT, version: VERSION, cli: { claude: true, codex: true } })
        for (const paso of plan.filter((s) => s.type === "exec")) {
          assert.equal(paso.cwd, dir, `${p.id}/${scope}: ${[paso.cmd, ...paso.args].join(" ")} sin cwd`)
        }
      }
    }
  } finally {
    rmSync(dir, { recursive: true, force: true })
  }
})

// ------------------------------------------------------------------ CA-12 (session-end-durable-capture T-06)

test("uninstall (copy y plugin) nunca toca `.claude/journal/` — es estado, no payload del instalador", () => {
  const tmp = tmpProj()
  try {
    const proj = join(tmp, "proy"), cfg = join(tmp, "claude"), hogar = join(tmp, "home")
    for (const d of [proj, cfg, hogar]) mkdirSync(d, { recursive: true })
    const env = conPath(SIN_CLI, { CLAUDE_CONFIG_DIR: cfg, HOME: hogar, USERPROFILE: hogar })
    const outbox = join(proj, ".claude", "journal", "outbox")
    mkdirSync(outbox, { recursive: true })
    writeFileSync(join(outbox, "ev1.json"), JSON.stringify({ session_id: "s1" }))

    cli(["install", "-p", "claude-code", "--mode", "copy", "--dir", proj, "-y", "-q"], { env })
    assert.ok(existsSync(join(outbox, "ev1.json")), "install ya tocó la cola")
    cli(["uninstall", "-p", "claude-code", "--dir", proj, "-q"], { env })
    assert.ok(existsSync(join(outbox, "ev1.json")), "uninstall (copy) borró .claude/journal/")

    cli(["install", "-p", "claude-code", "--dir", proj, "-y", "-q"], { env })
    cli(["uninstall", "-p", "claude-code", "--dir", proj, "-q"], { env })
    assert.ok(existsSync(join(outbox, "ev1.json")), "uninstall (plugin) borró .claude/journal/")
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
})


test('installer parses an explicit consumer model config', () => {
  const options = parseArgs(['install','--models-config','.claude/dev.json','-p','codex'])
  assert.equal(options.cmd,'install')
  assert.equal(options.modelsConfig,'.claude/dev.json')
})

const modelProjectionFixture = () => {
  const f = nativeMigrationFixture('codex')
  f.baseContent = 'name = "custom-agents-reviewer"\ndescription = "Fixture reviewer"\ndeveloper_instructions = "Read only."\n'
  writeFileSync(join(f.root,'exports/custom-agents-reviewer.toml'),f.baseContent)
  const content = f.baseContent + 'model = "qwen3:32b"\n'
  f.step.nativeAgents.projection = {version:1,runtime:'codex',agents:[
    {role:'reviewer',id:'custom-agents-reviewer',model:'qwen3:32b',provider:'ollama',content,sha256:f.sha(content)}
  ],warnings:[]}
  return f
}

test('native plan uses the projected model content and an explicit owned binding', () => {
  const f = modelProjectionFixture()
  try {
    const plan = installerModule.planificarAgentesNativos(f.step,f.manifest,f.root)
    const action = plan.actions.find(row=>row.type==='copy' && row.to===f.native)
    assert.ok(action)
    assert.equal(action.content,f.step.nativeAgents.projection.agents[0].content)
    assert.equal(action.sha256,f.sha(action.content))
    assert.equal(action.binding.to, f.config)
    assert.equal(action.binding.tabla,'agents.custom-agents-reviewer')
    assert.equal(action.binding.clave,'config_file')
    assert.equal(resolve(dirname(f.config),action.binding.valor),resolve(f.native))
  } finally {rmSync(f.root,{recursive:true,force:true})}
})

test('a recorded unchanged model binding permits updating only the owned agent', () => {
  const f = modelProjectionFixture()
  try {
    const previous = f.baseContent + 'model = "old-fixture-model"\n'
    writeFileSync(f.native,previous)
    f.manifest.files.push(f.norm(f.native));f.manifest.nativeAgents[f.norm(f.native)]=f.sha(previous)
    const value = f.native.split('\\').join('/')
    writeFileSync(f.config,'[agents.custom-agents-reviewer]\nconfig_file = '+JSON.stringify(value)+'\n')
    f.manifest.registro=[{'toml-set':f.config,tabla:'agents.custom-agents-reviewer',clave:'config_file',restaurar:{escrito:JSON.stringify(value),previo:null,tablaCreada:true}}]
    const plan = installerModule.planificarAgentesNativos(f.step,f.manifest,f.root)
    assert.equal(plan.actions.length,1)
    assert.equal(plan.actions[0].content,f.step.nativeAgents.projection.agents[0].content)
    writeFileSync(f.config,'[agents.custom-agents-reviewer]\nconfig_file = "consumer-other.toml"\n')
    writeFileSync(join(dirname(f.config),'consumer-other.toml'),f.baseContent)
    const conflict = installerModule.planificarAgentesNativos(f.step,f.manifest,f.root)
    assert.equal(conflict.actions.length,0)
    assert.ok(conflict.warnings.length)
    assert.equal(readFileSync(f.native,'utf8'),previous)
  } finally {rmSync(f.root,{recursive:true,force:true})}
})


const projectionPython = () => execFileSync(process.platform==='win32'?'python':'python3',
  ['-c','import sys; print(sys.executable)'],{encoding:'utf8'}).trim()

test('explicit model config survives reinstall and clears through valid empty modelos', () => {
  const proj=tmpProj(), home=tmpProj(), python=projectionPython()
  const config=join(proj,'models.json'), env={HOME:home,CUSTOM_AGENTS_PYTHON:python}
  const args=['install','-p','opencode','--dir',proj,'-y']
  try {
    mkdirSync(join(proj,'.git'))
    writeFileSync(config,JSON.stringify({modelos:{reviewer:{model:'ollama/qwen3:32b'}}}))
    cli([...args,'--models-config','models.json'],{env})
    const role=join(proj,'.opencode/agents/custom-agents-reviewer.md')
    assert.match(readFileSync(role,'utf8'),/^model: "ollama\/qwen3:32b"$/m)
    const manifest=join(proj,'.opencode',MANIFEST)
    assert.equal(JSON.parse(readFileSync(manifest,'utf8')).modelsConfig,'models.json')
    writeFileSync(config,JSON.stringify({modelos:{reviewer:{model:'ollama/qwen3:8b'}}}))
    cli(args,{env})
    assert.match(readFileSync(role,'utf8'),/^model: "ollama\/qwen3:8b"$/m)
    const saved=readFileSync(manifest,'utf8'), before=readFileSync(role,'utf8')
    writeFileSync(config,'{bad')
    assert.throws(()=>cli(args,{env}), /model config|model projection/i)
    assert.equal(readFileSync(manifest,'utf8'),saved)
    assert.equal(readFileSync(role,'utf8'),before)
    writeFileSync(config,JSON.stringify({modelos:{}}))
    cli(args,{env})
    assert.doesNotMatch(readFileSync(role,'utf8'),/^model:/m)
    cli(['uninstall','-p','opencode','--dir',proj],{env})
    assert.ok(!existsSync(role))
    assert.ok(existsSync(config))
  } finally {rmSync(proj,{recursive:true,force:true});rmSync(home,{recursive:true,force:true})}
})

test('invalid explicit model input fails before any installation writes', () => {
  const proj=tmpProj(), home=tmpProj(), outside=tmpProj(), python=projectionPython()
  const env={HOME:home,CUSTOM_AGENTS_PYTHON:python}
  try {
    const external=join(outside,'external.json');writeFileSync(external,'{"modelos":{}}')
    for(const input of ['missing.json',external]) {
      assert.throws(()=>cli(['install','-p','opencode','--dir',proj,'--models-config',input,'-y'],{env}),/model config/i)
      assert.ok(!existsSync(join(proj,'.opencode')))
    }
    writeFileSync(join(proj,'hard.json'),'{"modelos":{}}');linkSync(join(proj,'hard.json'),join(proj,'alias.json'))
    assert.throws(()=>cli(['install','-p','opencode','--dir',proj,'--models-config','hard.json','-y'],{env}),/model config/i)
    assert.ok(!existsSync(join(proj,'.opencode')))
    assert.throws(()=>cli(['install','-p','opencode','--scope','user','--dir',proj,'--models-config','hard.json','-y'],{env}),/models-config.*project/i)
  } finally {rmSync(proj,{recursive:true,force:true});rmSync(home,{recursive:true,force:true});rmSync(outside,{recursive:true,force:true})}
})


test('Codex model binding lifecycle preserves global provider and consumer edits', () => {
  const temp=tmpProj(), project=join(temp,'project'), home=join(temp,'home'), bin=join(temp,'bin')
  for(const folder of [project,home,bin]) mkdirSync(folder,{recursive:true})
  codexFalso(bin)
  const codex=join(home,'.codex');mkdirSync(codex);mkdirSync(join(project,'.git'))
  const global=join(codex,'config.toml'), original='# consumer provider\nmodel_provider = "fixture-provider"\n'
  writeFileSync(global,original)
  const env=conPath([bin,SIN_CLI].join(delimiter),{HOME:home,CODEX_HOME:codex,CUSTOM_AGENTS_PYTHON:projectionPython()})
  const args=['install','-p','codex','--dir',project,'-y']
  const config=join(project,'.codex/config.toml'), role=join(project,'.codex/agents/custom-agents-reviewer.toml')
  try {
    writeFileSync(join(project,'models.json'),JSON.stringify({modelos:{reviewer:{model:'ollama/qwen3:32b'}}}))
    cli([...args,'--models-config','models.json'],{env})
    assert.match(readFileSync(role,'utf8'),/^model = "qwen3:32b"$/m)
    assert.match(readFileSync(config,'utf8'),/\[agents.custom-agents-reviewer\]\s+config_file = "agents\/custom-agents-reviewer.toml"/)
    assert.doesNotMatch(readFileSync(role,'utf8'),/^model_provider/m)
    assert.equal(readFileSync(global,'utf8'),original)
    cli(args,{env})
    assert.match(readFileSync(role,'utf8'),/^model = "qwen3:32b"$/m)
    const owned=readFileSync(role,'utf8')
    writeFileSync(config,readFileSync(config,'utf8').replace('config_file = "agents/custom-agents-reviewer.toml"','config_file = "consumer-reviewer.toml"'))
    writeFileSync(join(project,'.codex/consumer-reviewer.toml'),'name = "custom-agents-reviewer"\n')
    cli(args,{env})
    assert.equal(readFileSync(role,'utf8'),owned)
    assert.match(readFileSync(config,'utf8'),/config_file = "consumer-reviewer.toml"/)
    cli(['uninstall','-p','codex','--dir',project],{env})
    assert.match(readFileSync(config,'utf8'),/config_file = "consumer-reviewer.toml"/)
    assert.ok(existsSync(join(project,'.codex/consumer-reviewer.toml')))
    assert.equal(readFileSync(role,'utf8'),owned,'conflicted role ownership is released conservatively')
    assert.equal(readFileSync(global,'utf8'),original)
  } finally {rmSync(temp,{recursive:true,force:true})}
})


test('Codex refuses a binding edited while native registration was running', () => {
  const temp=tmpProj(), project=join(temp,'project'), home=join(temp,'home'), bin=join(temp,'bin')
  for(const folder of [project,home,bin]) mkdirSync(folder,{recursive:true})
  codexFalso(bin);mkdirSync(join(project,'.git'))
  const env=conPath([bin,SIN_CLI].join(delimiter),{HOME:home,CODEX_HOME:join(home,'.codex'),
    CUSTOM_AGENTS_PYTHON:projectionPython(),CODEX_FAKE_MODEL_RACE:'1'})
  try {
    writeFileSync(join(project,'models.json'),JSON.stringify({modelos:{reviewer:{model:'ollama/qwen3:32b'}}}))
    cli(['install','-p','codex','--dir',project,'--models-config','models.json','-y'],{env})
    assert.match(readFileSync(join(project,'.codex/config.toml'),'utf8'),/config_file = "consumer-reviewer.toml"/)
    const manifest=JSON.parse(readFileSync(join(project,'.codex/plugins/custom-agents',MANIFEST),'utf8'))
    assert.equal(manifest.estado,'incompleto')
    assert.ok(!manifest.registro.some(row=>row.tabla==='agents.custom-agents-reviewer'))
  } finally {rmSync(temp,{recursive:true,force:true})}
})


test('Codex clears local selection and uninstalls its unchanged explicit binding', () => {
  const temp=tmpProj(), project=join(temp,'project'), home=join(temp,'home'), bin=join(temp,'bin')
  for(const folder of [project,home,bin]) mkdirSync(folder,{recursive:true})
  codexFalso(bin);mkdirSync(join(project,'.git'))
  const env=conPath([bin,SIN_CLI].join(delimiter),{HOME:home,CODEX_HOME:join(home,'.codex'),CUSTOM_AGENTS_PYTHON:projectionPython()})
  const args=['install','-p','codex','--dir',project,'-y']
  try {
    const models=join(project,'models.json');writeFileSync(models,'{"modelos":{"reviewer":{"model":"ollama/qwen3:32b"}}}')
    cli([...args,'--models-config','models.json'],{env})
    writeFileSync(models,'{"modelos":{}}')
    cli(args,{env})
    const role=join(project,'.codex/agents/custom-agents-reviewer.toml')
    assert.doesNotMatch(readFileSync(role,'utf8'),/^model =/m)
    cli(['uninstall','-p','codex','--dir',project],{env})
    assert.ok(!existsSync(role))
    assert.doesNotMatch(readFileSync(join(project,'.codex/config.toml'),'utf8'),/agents.custom-agents-reviewer/)
    assert.ok(existsSync(models))
  } finally {rmSync(temp,{recursive:true,force:true})}
})

// Audit R1-R3: adversarial manifests are data, never authority to mutate the host.
test('unverified manifest cannot delete external files or execute inverse commands',()=>{
  const project=tmpProj(), outside=join(project,'external.txt'), executed=join(project,'executed.txt')
  mkdirSync(join(project,'.claude'));writeFileSync(outside,'consumer bytes')
  const path=join(project,'.claude',MANIFEST)
  writeFileSync(path,JSON.stringify({plugin:'custom-agents',provider:'claude-code',scope:'project',modo:'copy',version:VERSION,
    files:[outside],registro:[{deshacer:[process.execPath,'-e',`require('fs').writeFileSync(${JSON.stringify(executed)},'unsafe')`]}]}))
  assert.throws(()=>cli(['uninstall','-p','claude-code','--dir',project,'-q']),error=>{
    assert.match(String(error.stderr),/unverified installation manifest/)
    assert.doesNotMatch(String(error.stderr),/\n\s+at /)
    return true
  })
  assert.equal(readFileSync(outside,'utf8'),'consumer bytes');assert.equal(existsSync(executed),false)
  assert.ok(existsSync(path),'rejected inventory must remain available for reconciliation')
})
test('install rejects an unverified copy inventory before migration effects',()=>{
  const project=tmpProj(), outside=join(project,'external.txt');mkdirSync(join(project,'.claude'));writeFileSync(outside,'consumer bytes')
  writeFileSync(join(project,'.claude',MANIFEST),JSON.stringify({plugin:'custom-agents',provider:'claude-code',scope:'project',modo:'copy',version:VERSION,files:[outside],registro:[]}))
  assert.throws(()=>cli(['install','-p','claude-code','--dir',project,'-y','-q']))
  assert.equal(readFileSync(outside,'utf8'),'consumer bytes')
})
test('a modified authentic manifest is rejected before touching genuine installed files',()=>{
  const project=tmpProj();cli(['install','-p','claude-code','--mode','copy','--profile','core','--dir',project,'-q'])
  const path=join(project,'.claude',MANIFEST), man=JSON.parse(readFileSync(path,'utf8'))
  const genuine=join(project,'.claude','skills','tdd','SKILL.md');const original=readFileSync(genuine)
  const outside=join(project,'external.txt');writeFileSync(outside,'consumer bytes');man.files.push(outside)
  writeFileSync(path,JSON.stringify(man))
  assert.throws(()=>cli(['uninstall','-p','claude-code','--dir',project,'-q']))
  assert.deepEqual(readFileSync(genuine),original);assert.equal(readFileSync(outside,'utf8'),'consumer bytes')
})
test('authentic receipts cannot be replayed into a different project',()=>{
  const a=tmpProj(), b=tmpProj();cli(['install','-p','claude-code','--mode','copy','--profile','core','--dir',a,'-q'])
  mkdirSync(join(b,'.claude'));writeFileSync(join(b,'.claude',MANIFEST),readFileSync(join(a,'.claude',MANIFEST)))
  const owned=join(a,'.claude','skills','tdd','SKILL.md');assert.throws(()=>cli(['uninstall','-p','claude-code','--dir',b,'-q']))
  assert.ok(existsSync(owned))
})
test('default complete copy does not acquire or overwrite a consumer agent',()=>{
  const project=tmpProj(), target=join(project,'.claude','agents','planner.md');mkdirSync(dirname(target),{recursive:true});writeFileSync(target,'consumer planner')
  assert.throws(()=>cli(['install','-p','claude-code','--mode','copy','--dir',project,'-q']))
  assert.equal(readFileSync(target,'utf8'),'consumer planner')
})
test('default complete copy uninstall preserves edited installed files',()=>{
  const project=tmpProj();cli(['install','-p','claude-code','--mode','copy','--dir',project,'-q'])
  const target=join(project,'.claude','agents','planner.md');writeFileSync(target,'consumer edit')
  cli(['uninstall','-p','claude-code','--dir',project,'-q']);assert.equal(readFileSync(target,'utf8'),'consumer edit')
})
test('invalid uninstall scope fails before selecting any delivery',()=>{
  const project=tmpProj();cli(['install','-p','claude-code','--mode','copy','--profile','core','--dir',project,'-q'])
  const target=join(project,'.claude','skills','tdd','SKILL.md')
  assert.throws(()=>cli(['uninstall','-p','claude-code','--scope','uesr','--dir',project,'-q']),error=>error.status===2)
  assert.ok(existsSync(target))
})

// ---------------------------------------------------------------- auditoría 2026-11-09 (T-03)

test("una CLI plantada en el directorio actual no se resuelve ni se ejecuta", () => {
  const dir = tmpProj(), vacio = tmpProj(), nombre = "ca-audit-probe"
  const win = process.platform === "win32"
  const previoCwd = process.cwd(), previoPath = process.env.PATH
  try {
    const exe = join(dir, win ? `${nombre}.cmd` : nombre)
    writeFileSync(exe, win ? "@echo off\r\nexit /b 0\r\n" : "#!/bin/sh\nexit 0\n")
    if (!win) chmodSync(exe, 0o755)
    process.chdir(dir)
    for (const PATH of [[vacio, SAFE_SYSTEM_PATH], [".", vacio, SAFE_SYSTEM_PATH], ["", vacio, SAFE_SYSTEM_PATH],
                        ["ruta-relativa", vacio, SAFE_SYSTEM_PATH]].map((p) => p.join(delimiter))) {
      process.env.PATH = PATH
      assert.equal(rutaDe(nombre), null, `cwd plantado resuelto con PATH=${PATH}`)
      assert.equal(estadoCli(nombre), "no", PATH)
    }
    process.env.PATH = [dir, SAFE_SYSTEM_PATH].join(delimiter)   // control: en el PATH absoluto SÍ
    assert.equal(resolve(rutaDe(nombre)).toLowerCase(), resolve(exe).toLowerCase())
  } finally {
    process.chdir(previoCwd); process.env.PATH = previoPath
    rmSync(dir, { recursive: true, force: true }); rmSync(vacio, { recursive: true, force: true })
  }
})

test("un paso merge sobre JSON ilegible falla sin reescribir el fichero", () => {
  const proj = tmpProj()
  try {
    // El marketplace de Codex se fusiona con un paso `merge` (no `json-set`) antes de cualquier CLI.
    const cfg = join(proj, ".agents", "plugins", "marketplace.json")
    mkdirSync(dirname(cfg), { recursive: true }); writeFileSync(cfg, "{ roto", "utf8")
    assert.throws(() => cli(["install", "-p", "codex", "--dir", proj, "-y", "-q"]), (error) => {
      assert.equal(error.status, 1)
      assert.match(String(error.stderr), /marketplace\.json/)
      return true
    })
    assert.equal(readFileSync(cfg, "utf8"), "{ roto")
  } finally { rmSync(proj, { recursive: true, force: true }) }
})

test("un manifiesto no verificable no impide desinstalar los demás proveedores", () => {
  const proj = tmpProj()
  try {
    cli(["install", "-p", "opencode", "--dir", proj, "-y", "-q"])
    const manOpencode = join(proj, ".opencode", MANIFEST)
    assert.ok(existsSync(manOpencode))
    mkdirSync(join(proj, ".claude"), { recursive: true })
    writeFileSync(join(proj, ".claude", MANIFEST), "{ no verificable", "utf8")
    assert.throws(() => cli(["uninstall", "-p", "claude-code,opencode", "--dir", proj, "-q"]), (error) => {
      assert.equal(error.status, 1)
      assert.match(String(error.stderr), /unverified installation manifest/)
      assert.doesNotMatch(String(error.stderr), /\n\s+at /)
      return true
    })
    assert.equal(existsSync(manOpencode), false, "OpenCode debe desinstalarse aunque Claude Code falle")
    assert.equal(readFileSync(join(proj, ".claude", MANIFEST), "utf8"), "{ no verificable")
  } finally { rmSync(proj, { recursive: true, force: true }) }
})

function enlazarDirectorio(t, destino, enlace) {
  const tipo = process.platform === "win32" ? "junction" : "dir"
  try {
    symlinkSync(destino, enlace, tipo)
  } catch (error) {
    if (!["EACCES", "EPERM", "ENOSYS", "ENOTSUP", "EOPNOTSUPP", "EROFS"].includes(error.code)) throw error
    t.skip(`No se puede crear ${tipo === "junction" ? "una junction" : "un enlace simbólico"} en el temporal (${error.code})`)
    return false
  }
  assert.ok(lstatSync(enlace).isSymbolicLink())
  assert.equal(realpathSync(enlace), realpathSync(destino))
  return true
}

test("instalar, reinstalar y desinstalar con HOME y .claude enlazados", (t) => {
  const raiz = realpathSync(tmpProj())
  t.after(() => rmSync(raiz, { recursive: true, force: true }))
  const home = join(raiz, "home-real")
  const enlace = join(raiz, "home-enlazado")
  const dotfiles = join(raiz, "dotfiles")
  const proj = join(raiz, "proy")
  for (const dir of [home, dotfiles, proj]) mkdirSync(dir)
  if (!enlazarDirectorio(t, home, enlace) || !enlazarDirectorio(t, dotfiles, join(home, ".claude"))) return

  const settings = join(dotfiles, "settings.json")
  const previos = { enabledPlugins: { "otro@mkt": true } }
  writeFileSync(settings, JSON.stringify(previos))
  const registro = join(dotfiles, "plugins", "installed_plugins.json")
  const manifiesto = join(proj, ".claude", MANIFEST_PLUGIN)
  const env = conPath(SIN_CLI, { HOME: enlace, CLAUDE_CONFIG_DIR: join(enlace, ".claude") })
  const bundle = join(bundleCopy(raiz), "install", "install.mjs")
  const ejecutar = (accion, fase = accion) => assert.doesNotThrow(() => cli([
    accion, "-p", "claude-code", "--mode", "plugin", "--scope", "project", "--dir", proj, "-y", "-q",
  ], { env, cli: bundle, stdio: ["ignore", "pipe", "pipe"] }), `debe terminar bien: ${fase}`)

  ejecutar("install")
  assert.ok(existsSync(manifiesto))
  const instalado = readFileSync(registro, "utf8")
  const entradas = JSON.parse(instalado).plugins["custom-agents@daycry"]
  assert.equal(entradas.length, 1)
  assert.equal(entradas[0].scope, "project")
  assert.equal(entradas[0].version, VERSION)
  assert.equal(realpathSync(entradas[0].projectPath), proj)

  ejecutar("install", "reinstalar")
  assert.equal(readFileSync(registro, "utf8"), instalado, "reinstalar conserva el registro byte a byte")

  ejecutar("uninstall")
  assert.equal(existsSync(manifiesto), false)
  if (existsSync(registro)) assert.equal(JSON.parse(readFileSync(registro, "utf8")).plugins["custom-agents@daycry"], undefined)
  assert.deepEqual(JSON.parse(readFileSync(settings, "utf8")), previos)
  assert.equal(realpathSync(join(enlace, ".claude")), dotfiles)
})

for (const enlazado of [true, false]) {
  const ruta = enlazado ? "directorio enlazado" : "directorio sin enlaces"
  test(`T-31: escritura atómica y limpieza tras un fallo de rename en ${ruta}`, (t) => {
    const raiz = realpathSync(tmpProj())
    t.after(() => rmSync(raiz, { recursive: true, force: true }))
    const fisico = join(raiz, "config-real")
    const directorio = enlazado ? join(raiz, "config-enlazada") : fisico
    mkdirSync(fisico)
    if (enlazado && !enlazarDirectorio(t, fisico, directorio)) return

    const nombre = "settings.json"
    const destino = join(directorio, nombre)
    const destinoFisico = join(fisico, nombre)
    const original = '{"original":true}\n'
    const nuevo = '{"nuevo":true}\n'
    writeFileSync(destinoFisico, original)

    const fallo = Object.assign(new Error("fallo simulado al publicar"), { code: "ENOSPC" })
    let padreTemporal
    assert.throws(() => escribirAtomico(destino, nuevo, {
      ops: {
        renameSync(temporal, objetivo) {
          padreTemporal = dirname(temporal)
          assert.equal(realpathSync(dirname(objetivo)), fisico)
          assert.equal(readFileSync(temporal, "utf8"), nuevo)
          assert.equal(readFileSync(destinoFisico, "utf8"), original, "el original se conserva hasta el rename")
          throw fallo
        },
      },
    }), fallo, "debe llegar al rename y propagar el fallo simulado")
    assert.deepEqual(readdirSync(fisico), [nombre], "el fallo deja solo el original")
    assert.equal(readFileSync(destinoFisico, "utf8"), original)
    assert.equal(padreTemporal, fisico, "el temporal se abre por la ruta física del destino")

    for (let intento = 0; intento < 2; intento++) {
      assert.doesNotThrow(() => escribirAtomico(destino, nuevo))
      assert.equal(readFileSync(destinoFisico, "utf8"), nuevo)
      assert.deepEqual(readdirSync(fisico), [nombre])
    }
  })
}

test("un enlace DENTRO del proyecto sigue rechazado, con un error propio", () => {
  const raiz = tmpProj()
  try {
    const fuera = join(raiz, "fuera"), proj = join(raiz, "proy")
    mkdirSync(fuera); mkdirSync(proj)
    symlinkSync(fuera, join(proj, ".claude"), process.platform === "win32" ? "junction" : "dir")
    assert.throws(() => cli(["install", "-p", "claude-code", "--mode", "copy", "--dir", proj, "-y", "-q"]), (error) => {
      assert.equal(error.status, 1)
      assert.match(String(error.stderr), /linked path/i)
      assert.doesNotMatch(String(error.stderr), /unverified installation manifest/)
      return true
    })
    assert.deepEqual(readdirSync(fuera), [], "nada se escribe a través del enlace")
  } finally { rmSync(raiz, { recursive: true, force: true }) }
})

test("desde un clon no se copian tests ni cachés de pytest (misma exclusión que npm)", () => {
  const fs_ = ficherosDe("skills", "/dst").map((f) => f.replaceAll("\\", "/"))
  assert.ok(fs_.length > 50)
  const tests = fs_.filter((f) => /\/test_[^/]*\.py$/.test(f))
  assert.deepEqual(tests.slice(0, 3), [])
  const excluye = installerModule.excluidoDelPaquete
  assert.equal(typeof excluye, "function")
  for (const rel of ["skills/x/.pytest_cache/v/cache/nodeids", "skills/x/__pycache__/a.pyc", "a/b.pyc", "skills/x/scripts/test_y.py"])
    assert.equal(excluye(rel), true, rel)
  for (const rel of ["skills/x/scripts/y.py", "skills/x/scripts/_mcp_fake.py", "skills/x/SKILL.md", "agent-kits/shared/contest_x.py"])
    assert.equal(excluye(rel), false, rel)
})

test("avisa al escribir una ruta absoluta en configuración de proyecto compartida", () => {
  const codexPlan = buildPlan(getProvider("codex"), { root: ROOT, dir: join("/proy"), scope: "project", version: "9.9.9" })
  const fuente = codexPlan.find((p) => p.type === "toml-set" && p.clave === "source")
  assert.ok(fuente && /absolut/i.test(fuente.aviso || ""), JSON.stringify(fuente))
  const local = tmpProj()
  try {
    const claudePlan = buildPlan(getProvider("claude-code"), { root: ROOT, dir: join("/proy"), scope: "project",
      version: "9.9.9", source: local, cli: { claude: false } })
    const ajustes = claudePlan.find((p) => p.type === "json-set" && /settings\.json$/.test(p.to))
    assert.ok(ajustes && /absolut/i.test(ajustes.aviso || ""), JSON.stringify(ajustes))
    const repo = buildPlan(getProvider("claude-code"), { root: ROOT, dir: join("/proy"), scope: "project",
      version: "9.9.9", source: "owner/repo", cli: { claude: false } })
    assert.equal(repo.find((p) => p.type === "json-set" && /settings\.json$/.test(p.to)).aviso, undefined)
    const proj = tmpProj()
    try {
      const out = cli(["install", "-p", "claude-code", "--dir", proj, "--source", local, "-y"], { env: conPath(SIN_CLI) })
      assert.match(out, /absolut/i)
    } finally { rmSync(proj, { recursive: true, force: true }) }
  } finally { rmSync(local, { recursive: true, force: true }) }
})

// ---------------------------------------------------------------- revisión intento 1 (T-03 fix1)

test("un manifiesto plugin no verificable no impide desinstalar la copy del mismo proveedor", () => {
  const proj = tmpProj()
  try {
    cli(["install", "-p", "claude-code", "--mode", "copy", "--profile", "core", "--dir", proj, "-q"])
    const copia = join(proj, ".claude", MANIFEST), plugin = join(proj, ".claude", MANIFEST_PLUGIN)
    const owned = join(proj, ".claude", "skills", "tdd", "SKILL.md")
    assert.ok(existsSync(copia) && existsSync(owned))
    writeFileSync(plugin, "{ no verificable", "utf8")
    assert.throws(() => cli(["uninstall", "-p", "claude-code", "--dir", proj, "-q"]), (error) => {
      assert.equal(error.status, 1)
      assert.match(String(error.stderr), /unverified installation manifest/)
      return true
    })
    assert.equal(existsSync(copia), false, "la copy válida debe desinstalarse")
    assert.equal(existsSync(owned), false)
    assert.equal(readFileSync(plugin, "utf8"), "{ no verificable")
  } finally { rmSync(proj, { recursive: true, force: true }) }
})

test("correr no lanza el nombre pelado si la CLI no está en el PATH absoluto", () => {
  assert.equal(typeof installerModule.correr, "function")
  const previoPath = process.env.PATH
  try {
    process.env.PATH = SAFE_SYSTEM_PATH
    assert.throws(() => installerModule.correr("ca-audit-no-existe", ["--version"]), (error) => {
      assert.equal(error.code, "ENOENT")
      assert.match(error.message, /PATH/)
      return true
    })
  } finally { process.env.PATH = previoPath }
})

// ---------------------------------------------------------------- revisión intento 2 (T-03 fix2)

test("correr lanza las CLIs con NoDefaultCurrentDirectoryInExePath=1", () => {
  const win = process.platform === "win32"
  const proj = tmpProj(), bin = tmpProj(), previoPath = process.env.PATH
  const previoNdcd = process.env.NoDefaultCurrentDirectoryInExePath
  delete process.env.NoDefaultCurrentDirectoryInExePath   // el entorno del usuario no la trae
  try {
    const probe = join(bin, win ? "ca-ndcd-probe.cmd" : "ca-ndcd-probe")
    writeFileSync(probe, win ? "@echo off\r\necho NDCD=%NoDefaultCurrentDirectoryInExePath%\r\n"
      : "#!/bin/sh\necho \"NDCD=$NoDefaultCurrentDirectoryInExePath\"\n")
    if (!win) chmodSync(probe, 0o755)
    process.env.PATH = [bin, SAFE_SYSTEM_PATH].join(delimiter)
    assert.match(installerModule.correr("ca-ndcd-probe", [], proj), /NDCD=1/)
    if (win) {
      // Shim de npm que llama a `node` pelado: cmd.exe miraría primero el cwd (el proyecto).
      const marker = join(proj, "planted.txt")
      writeFileSync(join(proj, "node.bat"), `@echo off\r\necho planted> "${marker}"\r\n`)
      writeFileSync(join(bin, "ca-ndcd-shim.cmd"), "@echo off\r\nnode -e \"console.log('real-node')\"\r\n")
      process.env.PATH = [bin, dirname(process.execPath), SAFE_SYSTEM_PATH].join(delimiter)
      assert.match(installerModule.correr("ca-ndcd-shim", [], proj), /real-node/)
      assert.equal(existsSync(marker), false, "el node.bat plantado en el proyecto no debe ejecutarse")
    }
  } finally {
    process.env.PATH = previoPath
    if (previoNdcd !== undefined) process.env.NoDefaultCurrentDirectoryInExePath = previoNdcd
    rmSync(proj, { recursive: true, force: true }); rmSync(bin, { recursive: true, force: true })
  }
})

// ------------------------------------------------------------------ fix16, punto 5: registro previo del instalador
/** Un `codex` que acepta `--version` (0.200.0, sirve para la cache nativa) y cuelga en cualquier otra orden, con un nieto registrado. */
function codexQueCuelga(bin) {
  const p = join(bin, "codex")
  // fix17 (gap 10): `remove` termina al instante (y se anota): con el fake colgado en `marketplace remove`, `uninstall` esperaba el plazo entero y el test no podia comprobar lo que deshace.
  writeFileSync(p, ["#!/bin/sh", "if [ \"$1\" = \"--version\" ]; then echo 'codex-cli 0.200.0'; exit 0; fi", "d=\"$(dirname \"$0\")\"",
    "case \"$*\" in *remove*) echo \"$*\" >> \"$d/acciones.txt\"; exit 0;; esac",
    "echo x >> \"$d/lanzamientos.txt\"", "sleep " + MARCA_HUERFANO + " &", "echo \"$! 0\" >> \"$d/pids.txt\"", "wait", ""].join("\n"))
  chmodSync(p, 0o755)
}

test("Ctrl+C durante `codex plugin marketplace add` deja el manifiesto `incompleto` y uninstall lo encuentra",
  { skip: process.platform === "win32" ? "los manejadores de senal POSIX no existen en Windows" : false },
  async () => {
    const tmp = tmpProj()
    let instalador
    try {
      const hogar = join(tmp, "home"), bin = join(tmp, "bin")
      mkdirSync(join(hogar, ".codex"), { recursive: true })
      mkdirSync(bin)
      codexQueCuelga(bin)
      const env = conPath([bin, SIN_CLI].join(delimiter), { HOME: hogar, USERPROFILE: hogar, CUSTOM_AGENTS_EXEC_TIMEOUT_MS: "120000" })
      instalador = cli(["install", "-p", "codex", "--scope", "user", "-y"], { env, spawnAsync: true })
      const cerrado = new Promise((resolver) => instalador.on("close", (codigo, s) => resolver({ codigo, s })))
      assert.ok(await esperar(() => registrados(bin).length >= 1, 120_000), "la CLI colgada no llego a arrancar su nieto")
      instalador.kill("SIGINT")
      assert.ok(await Promise.race([cerrado, new Promise((r) => setTimeout(() => r(null), 5000))]), "el instalador sigue vivo tras SIGINT")
      await esperar(async () => (await vivosDe(bin)).length === 0, 4000)
      // el manifiesto `incompleto` YA estaba en disco ANTES de lanzar la CLI, con lo que iba a hacer (`registro`): una señal no deja ejecutar nada
      const manifiestos = readdirSync(hogar, { recursive: true }).filter((f) => /\.custom-agents-install(\.plugin)?\.json$/.test(String(f)))
      assert.ok(manifiestos.length >= 1, "no hay manifiesto tras la señal")
      const man = JSON.parse(readFileSync(join(hogar, String(manifiestos[0])), "utf8"))
      assert.equal(man.estado, "incompleto")
      assert.ok((man.registro || []).some((e) => /marketplace add/.test(String(e.exec))), `el registro no recoge el \`marketplace add\` que iba a hacer: ${JSON.stringify(man.registro)}`)
      const salida = cli(["uninstall", "-p", "codex", "--scope", "user", "-y"], { env })
      assert.doesNotMatch(String(salida), /no encuentro ningún manifiesto/, "uninstall no encuentra el manifiesto que la senal debia dejar")
      // fix17 (gap 10): no basta con encontrarlo: `uninstall` DESHACE lo registrado y retira el manifiesto `incompleto` (y los ficheros copiados antes de la señal)
      const restantes = readdirSync(hogar, { recursive: true }).filter((f) => /\.custom-agents-install(\.plugin)?\.json$/.test(String(f)))
      assert.deepEqual(restantes, [], "uninstall dejo el manifiesto `incompleto` tras deshacer lo registrado")
      // fix18 (gap 13, REBATIDO con evidencia en la replica Linux): `uninstall` NO ejecuta `marketplace remove`. El registro `daycry` del marketplace es compartido por las instancias y
      // sobrevive a la desinstalacion de una (install/providers.mjs:421-427: el `remove` solo existe como `siYaExiste` con `--force-marketplace`; test «Shared marketplace registration survives
      // instance uninstall»). Lo que uninstall deshace aqui es el manifiesto `incompleto` y la cache (arriba). El fake de codex anota los `remove` en acciones.txt: no debe haber ninguno.
      const acciones = existsSync(join(bin, "acciones.txt")) ? readFileSync(join(bin, "acciones.txt"), "utf8") : ""
      assert.doesNotMatch(acciones, /marketplace remove/, `uninstall ejecuto \`marketplace remove\` sobre un registro compartido: ${JSON.stringify(acciones)}`)
      assert.ok(!existsSync(join(hogar, ".codex", "plugins", "cache", "daycry")) || readdirSync(join(hogar, ".codex", "plugins", "cache", "daycry")).length === 0,
        "uninstall dejo lo que el instalador habia colocado en la cache de codex")
    } finally {
      try { instalador?.kill("SIGKILL") } catch { /* ya no esta */ }
      await matarHuerfanos(join(tmp, "bin"))
      rmSync(tmp, { recursive: true, force: true })
    }
  })

test("los restos `custom-agents-codex-*` de una ejecucion muerta se limpian al arrancar, sin seguir el enlace y sin tocar los de un instalador vivo",
  { skip: process.platform === "win32" ? "el enlace de la cache y los permisos POSIX se verifican en Linux/macOS" : false },
  () => {
    const tmp = tmpProj()
    try {
      const hogar = join(tmp, "home"), temp = join(hogar, "temp")
      mkdirSync(join(hogar, ".codex"), { recursive: true })
      mkdirSync(temp, { recursive: true })
      const decoy = join(tmp, "decoy"); mkdirSync(decoy); writeFileSync(join(decoy, "centinela.txt"), "x")
      const resto = join(temp, "custom-agents-codex-muerto")
      mkdirSync(join(resto, "plugins", "cache"), { recursive: true })
      writeFileSync(join(resto, "config.toml"), "model = 'x'\n")
      symlinkSync(decoy, join(resto, "plugins", "cache", "daycry"), "dir")
      const viejo = new Date(Date.now() - 3600_000); utimesSync(resto, viejo, viejo)
      const vivoDir = join(temp, "custom-agents-codex-vivo")
      mkdirSync(vivoDir); writeFileSync(join(vivoDir, ".installer-pid"), String(process.pid))
      utimesSync(vivoDir, viejo, viejo)
      const ajeno = join(temp, "otro-directorio"); mkdirSync(ajeno)
      // sin manifiesto `uninstall` sale con 1 («no encuentro ningún manifiesto»), pero la limpieza de restos ocurre ANTES de cualquier comando
      try { cli(["uninstall", "-p", "codex", "--scope", "user", "-y"], { env: { HOME: hogar, USERPROFILE: hogar } }) } catch { /* exit 1 esperado */ }
      assert.equal(existsSync(resto), false, "el resto de una ejecucion muerta debe limpiarse al arrancar")
      assert.equal(existsSync(join(decoy, "centinela.txt")), true, "la limpieza no debe seguir el enlace de la cache")
      assert.equal(existsSync(vivoDir), true, "un directorio cuyo instalador sigue vivo no se toca")
      assert.equal(existsSync(ajeno), true)
    } finally { rmSync(tmp, { recursive: true, force: true }) }
  })

test("la copia temporal del config.toml es solo del usuario (0600 en un directorio 0700) y lleva su marca de propietario",
  { skip: process.platform === "win32" ? "permisos POSIX" : false },
  () => {
    const tmp = tmpProj()
    try {
      const home = join(tmp, "codex"), tempRoot = join(tmp, "t"), proyecto = join(tmp, "p")
      mkdirSync(home, { recursive: true }); mkdirSync(tempRoot); mkdirSync(proyecto)
      writeFileSync(join(home, "config.toml"), "model = 'x'\n")
      let modos = null
      try {
        installerModule.instalarCodexNativo({ dir: proyecto, scope: "project", version: "1.0.0", marketplaceRoot: proyecto, home, tempRoot,
          runner: (args, o) => {
            const d = o.env.CODEX_HOME
            modos = { dir: statSync(d).mode & 0o777, conf: statSync(join(d, "config.toml")).mode & 0o777, pid: existsSync(join(d, ".installer-pid")) }
            throw new Error("parada")
          } })
      } catch { /* el runner corta la instalacion */ }
      assert.deepEqual(modos && { dir: modos.dir, conf: modos.conf }, { dir: 0o700, conf: 0o600 })
      assert.equal(modos.pid, true, "el directorio lleva su marca de propietario (`.installer-pid`)")
      assert.deepEqual(readdirSync(tempRoot), [], "el finally limpia el directorio temporal")
    } finally { rmSync(tmp, { recursive: true, force: true }) }
  })

// plugin-audit-2 T-27 (4.10): una sola función decide «dentro de la raíz»; las cinco copias del patrón
// `isAbsolute(r) || r === '..' || r.startsWith('..' + sep)` del instalador pasan a llamarla.
test('dentroDeRaiz es la unica comprobacion de raiz del instalador', () => {
  const { dentroDeRaiz } = installerModule
  assert.equal(typeof dentroDeRaiz, 'function', 'install.mjs debe exportar dentroDeRaiz')
  const raiz = resolve(tmpdir(), 'ca-raiz-t27')
  assert.equal(dentroDeRaiz(raiz, join(raiz, 'a', 'b.md')), true)
  assert.equal(dentroDeRaiz(raiz, join(raiz, '..foo', 'x')), true, 'un nombre que empieza por .. sigue dentro')
  assert.equal(dentroDeRaiz(raiz, raiz), true, 'la propia raiz cuenta por defecto')
  assert.equal(dentroDeRaiz(raiz, raiz, { propia: false }), false, 'salvo cuando el destino debe ser un fichero de dentro')
  assert.equal(dentroDeRaiz(raiz, dirname(raiz)), false)
  assert.equal(dentroDeRaiz(raiz, join(raiz, '..', 'hermano')), false)
  if (process.platform === 'win32') assert.equal(dentroDeRaiz(String.raw`C:\raiz`, String.raw`D:\raiz\x`), false, 'otra unidad queda fuera')
  const fuente = readFileSync(join(ROOT, 'install', 'install.mjs'), 'utf8')
  assert.equal((fuente.match(/\.\.\$\{sep\}/g) || []).length, 1, 'el patron de raiz vive solo en dentroDeRaiz')
})

// plugin-audit-2 T-27: instalador y desinstalador dan el mismo manifiesto. La instalación por copia de
// OpenCode (su única vía) registra en el manifiesto EXACTAMENTE los ficheros que crea bajo `.opencode/`, y
// la desinstalación retira ese mismo conjunto y nada más: el árbol del proyecto vuelve a como estaba.
test('OpenCode: el manifiesto de la instalacion es exactamente lo que crea y lo que retira la desinstalacion', () => {
  const proj = tmpProj()
  try {
    writeFileSync(join(proj, 'notas.txt'), 'del usuario\n')
    const arbol = () => readdirSync(proj, { recursive: true, withFileTypes: true })
      .filter(e => e.isFile()).map(e => resolve(e.parentPath ?? e.path, e.name)).sort()
    const antes = arbol()
    cli(['install', '-p', 'opencode', '--dir', proj, '-y', '-q'])
    const dest = join(proj, '.opencode'), manPath = join(dest, MANIFEST)
    const man = JSON.parse(readFileSync(manPath, 'utf8'))
    assert.ok(Array.isArray(man.files) && man.files.length > 0)
    const registrados = man.files.map(f => resolve(f)).sort()
    const creados = arbol().filter(f => !antes.includes(f) && f !== resolve(manPath))
    const bajoDestino = creados.filter(f => f.startsWith(resolve(dest) + (process.platform === 'win32' ? '\\' : '/')))
    assert.deepEqual(registrados.filter(f => !bajoDestino.includes(f)), [], 'el manifiesto no declara ficheros que no existan')
    assert.deepEqual(bajoDestino.filter(f => !registrados.includes(f)), [], 'todo lo creado bajo .opencode queda en el manifiesto')
    cli(['uninstall', '-p', 'opencode', '--dir', proj, '-y', '-q'])
    // La configuración de proyecto (`opencode.json`, fuera de `.opencode/` y del manifiesto de ficheros) se
    // fusiona y la desinstalación no la borra; fuera de ella, el árbol vuelve a como estaba.
    const config = resolve(proj, 'opencode.json')
    assert.deepEqual(arbol().filter(f => f !== config), antes, 'la desinstalacion retira exactamente lo instalado')
  } finally { rmSync(proj, { recursive: true, force: true }) }
})


// Una actualización retira lo que el bundle nuevo ya no trae: sin esto, una skill o un comando
// retirados seguían en disco y su disparador activaba dos piezas. Solo se borra lo que el manifiesto
// previo registró como propio y con los mismos bytes; lo modificado y lo ajeno se conservan.
function bundleCopy(base) {
  const bundle=join(base,'bundle')
  const skip=src=>!/[\/](__pycache__|node_modules)([\/]|$)/.test(src) && !src.endsWith('.pyc')
  for(const part of ['install','hooks','interop','.claude-plugin','.codex-plugin'])
    cpSync(join(ROOT,part),join(bundle,part),{recursive:true,filter:skip})
  for(const name of ['native-roles.json','modules.json','codex-plugin-state.mjs','capability-catalog.json'])
    if(existsSync(join(ROOT,'agent-kits','shared',name)))
      cpSync(join(ROOT,'agent-kits','shared',name),join(bundle,'agent-kits','shared',name))
  cpSync(join(ROOT,'skills','tdd'),join(bundle,'skills','tdd'),{recursive:true,filter:skip})
  copyFileSync(join(ROOT,'package.json'),join(bundle,'package.json'))
  return bundle
}

for(const provider of ['opencode','codex']) {
  test(`reinstalling ${provider} retires owned pieces the new bundle no longer ships and keeps foreign or edited files`,()=>{
    const tmp=tmpProj()
    try {
      const bundle=bundleCopy(tmp), project=join(tmp,'project'), hogar=join(tmp,'home'), codex=join(hogar,'.codex'), bin=join(tmp,'bin')
      for(const p of [project,codex,bin])mkdirSync(p,{recursive:true})
      codexFalso(bin)
      const env=conPath([bin,SIN_CLI].join(delimiter),{HOME:hogar,USERPROFILE:hogar,CODEX_HOME:codex})
      const command=provider==='opencode'
        ? ['interop/opencode/commands/retired-command.md','retired-command.md']
        : ['interop/codex/command-skills/custom-agents-retired-command/SKILL.md','custom-agents-retired-command/SKILL.md']
      const shipped={
        'skills/retired-skill/SKILL.md':'---\nname: retired-skill\ndescription: retired\n---\nbody\n',
        'skills/retired-skill/references/extra.md':'extra\n',
        'skills/edited-skill/SKILL.md':'---\nname: edited-skill\ndescription: edited\n---\nbody\n',
        [command[0]]:'---\ndescription: retired\n---\nbody\n',
      }
      for(const [path,text] of Object.entries(shipped)) {mkdirSync(dirname(join(bundle,path)),{recursive:true});writeFileSync(join(bundle,path),text)}
      const cliBundle=join(bundle,'install','install.mjs')
      const run=()=>cli(['install','-p',provider,'--dir',project,'-y','-q'],{env,cli:cliBundle})
      run()
      const dest=provider==='opencode' ? join(project,'.opencode') : join(project,'.codex','plugins','custom-agents')
      const commandDir=provider==='opencode' ? join(dest,'commands') : join(dest,'interop','codex','command-skills')
      const installed=[join(dest,'skills','retired-skill','SKILL.md'),join(dest,'skills','retired-skill','references','extra.md'),join(commandDir,command[1])]
      for(const path of installed) assert.ok(existsSync(path),`first install must deliver ${path}`)
      const edited=join(dest,'skills','edited-skill','SKILL.md')
      writeFileSync(edited,'consumer changes\n')
      const foreign=join(dest,'skills','consumer-skill','SKILL.md')
      mkdirSync(dirname(foreign),{recursive:true});writeFileSync(foreign,'consumer skill\n')
      for(const path of Object.keys(shipped)) rmSync(join(bundle,path))
      run()
      for(const path of installed) assert.equal(existsSync(path),false,`reinstall must retire ${path}`)
      assert.equal(existsSync(join(dest,'skills','retired-skill')),false,'the emptied skill folder is pruned')
      assert.equal(readFileSync(edited,'utf8'),'consumer changes\n','an edited owned file is preserved')
      assert.equal(readFileSync(foreign,'utf8'),'consumer skill\n','a file outside the manifest survives')
      assert.ok(existsSync(join(dest,'skills','tdd','SKILL.md')),'what the bundle still ships stays')
      const manifest=JSON.parse(readFileSync(join(dest,MANIFEST),'utf8'))
      // Rutas del manifiesto relativas al destino: en Windows `tmpdir()` puede dar la forma corta 8.3.
      const marker=provider==='opencode' ? '/.opencode/' : '/plugins/custom-agents/'
      const tail=path=>{const slashes=path.split(/[\\/]/).join('/');return slashes.slice(slashes.lastIndexOf(marker))}
      const files=manifest.files.map(tail), hashed=Object.keys(manifest.artifactHashes).map(tail)
      assert.ok(files.includes(tail(join(dest,'skills','tdd','SKILL.md'))),'manifest paths compare by their tail under the destination')
      for(const path of installed) {
        assert.equal(files.includes(tail(path)),false,`manifest files must drop ${path}`)
        assert.equal(hashed.includes(tail(path)),false,`manifest hashes must drop ${path}`)
      }
      assert.ok(files.includes(tail(edited)),'the preserved edited file stays owned so uninstall can report it')
    } finally {rmSync(tmp,{recursive:true,force:true})}
  })
}
