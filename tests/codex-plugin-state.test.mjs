import {test} from 'node:test'
import assert from 'node:assert/strict'
import {mkdtempSync,mkdirSync,writeFileSync,readFileSync,existsSync,rmSync,chmodSync,copyFileSync,linkSync,symlinkSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {join,resolve,delimiter,dirname,isAbsolute} from 'node:path'
import {execFileSync,spawn} from 'node:child_process'
import {fileURLToPath} from 'node:url'
import {queryCodexPlugin,runCodexQuery,terminateProcessTree} from '../agent-kits/shared/codex-plugin-state.mjs'

function nativeProcessIsLive(pid) {
  try {process.kill(pid,0)}
  catch(error) {if(error.code==='ESRCH')return false;throw error}
  if(process.platform!=='linux')return true
  try {
    const raw=readFileSync(`/proc/${pid}/stat`,'utf8')
    const state=raw.slice(raw.lastIndexOf(')')+2).split(' ')[0]
    // A terminal PID can remain visible until its parent reaps it; it cannot run.
    // Keep stopped, sleeping, running and unknown states observable as survivors.
    return state!=='Z' && state!=='X'
  } catch(error) {if(error.code==='ENOENT' || error.code==='ESRCH')return false;throw error}
}

test('Codex state liveness oracle rejects a surviving process, including a stopped one',()=>{
  const child=spawn(process.execPath,['-e','setInterval(()=>{},1000)'],{stdio:'ignore'})
  try {
    assert.ok(Number.isInteger(child.pid),'fixture must own a real child')
    assert.equal(nativeProcessIsLive(child.pid),true)
    if(process.platform==='linux') {
      process.kill(child.pid,'SIGSTOP')
      assert.equal(nativeProcessIsLive(child.pid),true,'a stopped child is not terminated')
    }
  } finally {try {child.kill('SIGKILL')} catch {}}
})

test('Codex state liveness oracle recognizes an exited child before it is reaped',{skip:process.platform!=='linux'},()=>{
  const child=spawn(process.execPath,['-e','setInterval(()=>{},1000)'],{stdio:'ignore'})
  try {
    assert.ok(Number.isInteger(child.pid),'fixture must own a real child')
    process.kill(child.pid,'SIGKILL')
    const until=Date.now()+5000,wait=new Int32Array(new SharedArrayBuffer(4))
    let state
    do {
      const raw=readFileSync(`/proc/${child.pid}/stat`,'utf8')
      state=raw.slice(raw.lastIndexOf(')')+2).split(' ')[0]
      if(state==='Z')break
      Atomics.wait(wait,0,0,5)
    } while(Date.now()<until)
    assert.equal(state,'Z','fixture must create a terminal child while its owner cannot reap yet')
    assert.doesNotThrow(()=>process.kill(child.pid,0),'terminal PID must still exist for this regression')
    assert.equal(nativeProcessIsLive(child.pid),false,'an unreaped terminal child cannot survive cleanup')
  } finally {try {child.kill('SIGKILL')} catch {}}
})

// fix16 (gap 20): `rmSync` con `maxRetries` no reintenta EPERM en node 23.8, y en Windows el `codex.exe` copiado sigue mapeado de 37 a 386 ms tras matarlo: borrado con
// reintento PROPIO de EPERM/EBUSY/ENOTEMPTY, acotado (15 s), y relanzando el error si agota (sin residuos silenciosos en %TEMP%).
function removeTree(root) {
  const wait=new Int32Array(new SharedArrayBuffer(4))
  for(let attempt=0;;attempt++) {
    try {rmSync(root,{recursive:true,force:true});return}
    catch(error) {
      if(!['EPERM','EBUSY','ENOTEMPTY','EACCES'].includes(error.code) || attempt>=150) throw error
      Atomics.wait(wait,0,0,100)
    }
  }
}

function fixture() {
  const root=mkdtempSync(join(tmpdir(),'ca-state-owned-')),bin=join(root,'bin')
  mkdirSync(bin)
  const env={}
  for(const key of ['SystemRoot','WINDIR','COMSPEC','PATHEXT','NODE_V8_COVERAGE','CUSTOM_AGENTS_CODEX_QUERY_TIMEOUT_MS']) if(process.env[key])env[key]=process.env[key]
  Object.assign(env,{HOME:root,USERPROFILE:root,CODEX_HOME:join(root,'.codex'),PATH:[bin,process.platform==='win32' ? join(process.env.SystemRoot,'System32') : '/usr/bin:/bin'].join(delimiter)})
  const script=join(root,'native-owned.mjs')
  const shim=join(bin,process.platform==='win32' ? 'codex.cmd' : 'codex')
  const create=body=>{
    writeFileSync(script,body)
    writeFileSync(shim,process.platform==='win32' ? `@echo off\r\n"${process.execPath}" "${script}" %*\r\n`
      : `#!/bin/sh\nexec '${process.execPath.replace(/'/g,"'\\''")}' '${script.replace(/'/g,"'\\''")}' "$@"\n`)
    if(process.platform!=='win32')chmodSync(shim,0o755)
  }
  const createDirectNode=body=>{
    const binary=join(bin,process.platform==='win32' ? 'codex.exe' : 'codex')
    if(!existsSync(binary)) {
      if(process.platform==='win32') {
        // Hard link (0,9-1,0 s al primer arranque; la copia tarda 4,1-15,7 s con Defender): copia solo de reserva (otro volumen).
        try {linkSync(process.execPath,binary)} catch {copyFileSync(process.execPath,binary)}
        // Prepare the fixture before measuring its query deadline.
        assert.equal(execFileSync(binary,['--version'],{cwd:root,env,encoding:'utf8',timeout:60000}).trim(),process.version)
      } else symlinkSync(process.execPath,binary)
    }
    writeFileSync(join(root,'package.json'),'{"type":"module"}')
    writeFileSync(join(root,'plugin'),body)
  }
  return {root,bin,env,create,createDirectNode,close:()=>removeTree(root)}
}

test('Codex state: real standalone native query is bounded and emits only sanitized local state',()=>{
  const owned=fixture()
  try {
    const marker=join(owned.root,'argv.json')
    owned.createDirectNode(`import fs from 'node:fs';fs.writeFileSync(${JSON.stringify(marker)},JSON.stringify(['plugin',...process.argv.slice(2)]));console.log(JSON.stringify({installed:[{pluginId:'custom-agents@daycry',installed:true,enabled:true,version:'1.22.0',source:'PRIVATE_SOURCE'}],available:[]}));`)
    const helper=resolve(fileURLToPath(new URL('../agent-kits/shared/codex-plugin-state.mjs',import.meta.url)))
    const state=JSON.parse(execFileSync(process.execPath,[helper,'--project',owned.root],{cwd:owned.root,env:owned.env,encoding:'utf8',timeout:60000}))
    assert.deepEqual(state,{state:'installed',enabled:true,version:'1.22.0',reason:null})
    assert.deepEqual(JSON.parse(readFileSync(marker,'utf8')),['plugin','list','--marketplace','daycry','--available','--json'])
    assert.equal(JSON.parse(execFileSync(process.execPath,[helper,'--invalid'],{cwd:owned.root,env:owned.env,encoding:'utf8'})).reason,'invalid-arguments')
    owned.createDirectNode('setInterval(()=>{},1000)')
    const began=Date.now()
    const timeout=queryCodexPlugin({cwd:owned.root,timeout:1000,runner:(args,options)=>runCodexQuery(args,{...options,env:owned.env})})
    assert.equal(timeout.reason,'cli-timeout')
    assert.ok(Date.now()-began<9000,'native query timeout and cleanup must remain bounded')
  } finally {owned.close()}
})

test('Codex state: real runner missing binary and schema variants do not invent state',()=>{
  const owned=fixture()
  try {
    assert.throws(()=>runCodexQuery([],{cwd:owned.root,env:{...owned.env,PATH:owned.bin}}),{code:'ENOENT'})
    const query=value=>queryCodexPlugin({runner:()=>JSON.stringify(value)})
    assert.equal(query({installed:[],available:[{pluginId:'custom-agents@daycry',installed:false,enabled:false,version:null}]}).state,'absent')
    assert.equal(query({installed:[],available:[{pluginId:'custom-agents@daycry',installed:false,enabled:false,version:123}]}).state,'unknown')
    const target={pluginId:'custom-agents@daycry',installed:true,enabled:true,version:'1.22.0'}
    assert.equal(query({installed:[target,target],available:[]}).state,'unknown')
    terminateProcessTree(null)
    terminateProcessTree(-1)
  } finally {owned.close()}
})

test('Codex state: timeout kills non-cooperative native process and descendants before returning',async()=>{
  const owned=fixture(),pidFile=join(owned.root,'descendant.pid'),parentFile=join(owned.root,'parent.pid')
  try {
    const child=`import fs from 'node:fs';fs.writeFileSync(${JSON.stringify(pidFile)},String(process.pid));process.on('SIGTERM',()=>{});setTimeout(()=>process.exit(0),120000)`
    owned.createDirectNode(`import fs from 'node:fs';import {spawn} from 'node:child_process';fs.writeFileSync(${JSON.stringify(parentFile)},String(process.pid));process.on('SIGTERM',()=>{});const child=spawn(process.execPath,['--input-type=module','-e',${JSON.stringify(child)}],{stdio:'inherit'});child.on('exit',()=>process.exit(0));`)
    const began=Date.now()
    const query=Number(process.env.CUSTOM_AGENTS_CODEX_QUERY_TIMEOUT_MS)||6000      // el arnes con la maquina saturada sube el tope (como CUSTOM_AGENTS_EXEC_TIMEOUT_MS)
    const state=queryCodexPlugin({cwd:owned.root,timeout:query,runner:(args,options)=>runCodexQuery(args,{...options,env:owned.env})})
    assert.equal(state.reason,'cli-timeout')
    // Ceiling = 6 s deadline + runCodexQuery's 3 s outer SIGKILL, plus spawn/teardown margin
    // (Windows taskkill + CIM sweep under a loaded runner). Far below the 120 s (fix16: was 12 s) the
    // non-cooperative descendant would live if the query waited for it; its death is probed below.
    assert.ok(Date.now()-began<query+14000,'query waited for non-cooperative process after its deadline')
    assert.ok(existsSync(pidFile),'fixture must start its descendant before the deadline')
    const pid=Number(readFileSync(pidFile,'utf8'))
    const limit=Date.now()+(Number(process.env.CUSTOM_AGENTS_CODEX_QUERY_TIMEOUT_MS)||5000)
    while(nativeProcessIsLive(pid) && Date.now()<limit) await new Promise(r=>setTimeout(r,50))
    assert.equal(nativeProcessIsLive(pid),false,'native descendant survived query timeout cleanup')
  } finally {
    for(const file of [pidFile,parentFile]) if(existsSync(file)) {
      try {process.kill(Number(readFileSync(file,'utf8')),'SIGKILL')} catch {}
    }
    // Windows may retain a copied executable/CWD handle briefly after termination.
    removeTree(owned.root)
  }
})

test('Codex state: native installed schema accepts only the exact plugin and boolean enablement',async()=>{
  const {queryCodexPlugin}=await import('../agent-kits/shared/codex-plugin-state.mjs')
  const query=payload=>queryCodexPlugin({cwd:process.cwd(),runner:()=>JSON.stringify(payload)})
  assert.deepEqual(query({installed:[{pluginId:'other@daycry',installed:true,enabled:true,version:'1.0.0'}],available:[]}),{state:'absent',enabled:null,version:null,reason:'not-installed'})
  assert.deepEqual(query({installed:[{pluginId:'custom-agents@daycry',installed:true,enabled:false,version:'1.22.0'}],available:[]}),{state:'installed',enabled:false,version:'1.22.0',reason:null})
  assert.equal(query({installed:[{pluginId:'custom-agents@daycry',installed:true,enabled:'true',version:'1.22.0'}],available:[]}).state,'unknown')
  assert.equal(query({installed:[{pluginId:'custom-agents@daycry',installed:true,enabled:true,version:'private\nraw text'}],available:[]}).state,'unknown')
})

test('Codex state: missing CLI, failure, malformed and unsupported JSON remain unknown',async()=>{
  const {queryCodexPlugin}=await import('../agent-kits/shared/codex-plugin-state.mjs')
  for(const payload of ['not JSON','{}','[]','{"installed":[],"available":{}}']) assert.equal(queryCodexPlugin({runner:()=>payload}).state,'unknown')
  assert.deepEqual(queryCodexPlugin({runner:()=>{const e=new Error('private raw failure');e.code='ENOENT';throw e}}),{state:'unknown',enabled:null,version:null,reason:'cli-unavailable'})
  assert.equal(queryCodexPlugin({runner:()=>{throw new Error('private raw failure')}}).reason,'cli-failed')
})

// Revisión intento 1 (gap 10): el resolvedor de `codex` ignora entradas vacías o relativas del
// PATH (`.`, `bin`): un `codex.cmd` plantado en el directorio actual no se ejecuta.
test('relative PATH entries never resolve a codex planted in the current directory',()=>{
  const dir=mkdtempSync(join(tmpdir(),'ca-codex-planted-')),previous=process.cwd()
  const win=process.platform==='win32',marker=join(dir,'executed.txt')
  const system=win ? join(process.env.SystemRoot || 'C:\\Windows','System32') : '/usr/bin:/bin'
  try {
    const exe=join(dir,win?'codex.cmd':'codex')
    writeFileSync(exe,win?`@echo off\r\necho x> "${marker}"\r\n`:`#!/bin/sh\necho x > "${marker}"\n`)
    if(!win)chmodSync(exe,0o755)
    process.chdir(dir)
    for(const PATH of ['.'+delimiter+system,''+delimiter+system,'rel'+delimiter+system]) {
      assert.throws(()=>runCodexQuery(['--version'],{cwd:dir,env:{...process.env,PATH,Path:PATH},timeout:2000}),
        error=>error.code==='ENOENT',PATH)
    }
    assert.equal(existsSync(marker),false,'the planted launcher must not run')
  } finally {process.chdir(previous);rmSync(dir,{recursive:true,force:true})}
})

// Revisión intento 2 (C8): la consulta nativa lanza el shim con NoDefaultCurrentDirectoryInExePath=1,
// así un `node.bat` plantado en el proyecto (cwd) no sustituye al `node` real del shim de npm.
test('native query children never resolve node from the project directory',()=>{
  const owned=fixture()
  try {
    const marker=join(owned.root,'planted.txt')
    owned.create(`console.log(JSON.stringify({ndcd:process.env.NoDefaultCurrentDirectoryInExePath||null}))`)
    const raw=runCodexQuery(['plugin','list','--marketplace','daycry','--available','--json'],{cwd:owned.root,env:owned.env})
    assert.equal(JSON.parse(raw).ndcd,'1')
    if(process.platform==='win32') {
      writeFileSync(join(owned.root,'node.bat'),`@echo off\r\necho planted> "${marker}"\r\n`)
      writeFileSync(join(owned.bin,'codex.cmd'),`@echo off\r\nnode "${join(owned.root,'native-owned.mjs')}" %*\r\n`)
      const env={...owned.env,PATH:[owned.bin,dirname(process.execPath),join(process.env.SystemRoot,'System32')].join(delimiter)}
      const out=runCodexQuery(['plugin','list','--marketplace','daycry','--available','--json'],{cwd:owned.root,env})
      assert.equal(JSON.parse(out).ndcd,'1')
      assert.equal(existsSync(marker),false,'the planted node.bat must not run')
    }
  } finally {owned.close()}
})

test('run-hook launches hook children with NoDefaultCurrentDirectoryInExePath set',()=>{
  const source=readFileSync(fileURLToPath(new URL('../hooks/run-hook.mjs',import.meta.url)),'utf8')
  assert.match(source,/NoDefaultCurrentDirectoryInExePath:\s*'1'/)
})

// Revisión intento 3 (C6): `candidates()` de run-hook descarta entradas vacías o relativas del PATH.
test('run-hook candidates ignore relative PATH entries',()=>{
  const source=readFileSync(fileURLToPath(new URL('../hooks/run-hook.mjs',import.meta.url)),'utf8')
  const helper=source.match(/function pathEntries\([\s\S]*?\r?\n}\r?\n/)
  const fn=source.match(/function\*? candidates\(names(?:, deadline = Infinity(?:, everywhere = false)?)?\) \{[\s\S]*?\r?\n}\r?\n/)   // T-09 (auditoria-astra): lazy generator; fix2: optional deadline
  assert.ok(helper && fn,'candidates() must use pathEntries()')
  const make=new Function('env','windows','startable','join','delimiter','isAbsolute',
    `${helper[0]}\n${fn[0]}\nreturn candidates`)
  const win=process.platform==='win32',abs=win?'C:\\py':'/py'
  const PATH=['.','',' rel ','bin',abs].join(delimiter)
  const found=[...make({PATH},win,()=>true,join,delimiter,isAbsolute)(['python3'])]
  assert.deepEqual(found,[join(abs,'python3')])
})

// fix16 (gap 10): el arbol de procesos se mata de verdad. Sin el job de libuv que lo enmascara: el lanzador real (`codex.cmd` -> node -> descendiente)
// se arranca `detached` desde ESTE proceso (con `detached` el hijo sale del job del que depende el worker) y se llama a `terminateProcessTree` directamente.
test('Codex state: terminateProcessTree mata el arbol del lanzador real (cmd -> node -> descendiente) sin job que lo enmascare',async()=>{
  const owned=fixture(),pidFile=join(owned.root,'descendant.pid'),parentFile=join(owned.root,'parent.pid')
  let launcher
  try {
    const child=`import fs from 'node:fs';fs.writeFileSync(${JSON.stringify(pidFile)},String(process.pid));setInterval(()=>{},1000)`
    owned.create(`import fs from 'node:fs';import {spawn} from 'node:child_process';fs.writeFileSync(${JSON.stringify(parentFile)},String(process.pid));spawn(process.execPath,['--input-type=module','-e',${JSON.stringify(child)}],{stdio:'ignore'});setInterval(()=>{},1000)`)
    const shim=join(owned.bin,process.platform==='win32' ? 'codex.cmd' : 'codex')
    launcher=process.platform==='win32'
      ? spawn(process.env.COMSPEC || 'cmd.exe',['/d','/s','/c',`"${shim}"`],{detached:true,stdio:'ignore',env:owned.env,windowsVerbatimArguments:true})
      : spawn(shim,[],{detached:true,stdio:'ignore',env:owned.env})
    launcher.unref()
    const until=Date.now()+60000
    while((!existsSync(pidFile) || !existsSync(parentFile)) && Date.now()<until) await new Promise(r=>setTimeout(r,50))
    assert.ok(existsSync(pidFile) && existsSync(parentFile),'el lanzador debe arrancar su descendiente')
    const descendant=Number(readFileSync(pidFile,'utf8')),parent=Number(readFileSync(parentFile,'utf8'))
    assert.equal(nativeProcessIsLive(descendant),true)
    const began=Date.now()
    terminateProcessTree(launcher.pid)
    assert.ok(Date.now()-began<9000,'la limpieza del arbol debe estar acotada (tope total de 8 s)')
    const limit=Date.now()+3000
    while((nativeProcessIsLive(descendant) || nativeProcessIsLive(parent)) && Date.now()<limit) await new Promise(r=>setTimeout(r,50))
    assert.equal(nativeProcessIsLive(parent),false,'el node del lanzador sobrevivio a terminateProcessTree')
    assert.equal(nativeProcessIsLive(descendant),false,'el descendiente del lanzador quedo huerfano tras terminateProcessTree')
  } finally {
    for(const file of [pidFile,parentFile]) if(existsSync(file)) {try {process.kill(Number(readFileSync(file,'utf8')),'SIGKILL')} catch {}}
    try {if(launcher?.pid)process.kill(launcher.pid,'SIGKILL')} catch {}
    removeTree(owned.root)
  }
})
