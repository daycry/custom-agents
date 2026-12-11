// A project inventory is not proof of ownership. Authenticate the entire inventory
// with a private user key and a destination-bound context before using any claim.
import {createHmac,randomBytes,timingSafeEqual} from 'node:crypto'
import {constants,lstatSync,fstatSync,openSync,closeSync,readFileSync,realpathSync} from 'node:fs'
import {mkdirP,writeFileExclusive} from './mkdir-p.mjs'
import {homedir} from 'node:os'
import {resolve,join,dirname,basename,relative,isAbsolute,sep,posix} from 'node:path'

const MAX_BYTES=4*1024*1024
const fail=()=>{const error=new Error('unverified installation manifest: no automatic cleanup; back up and reconcile the legacy or modified installation before reinstalling');error.code='UNVERIFIED_MANIFEST';throw error}
export function physicalSystemPath(path,platform=process.platform,resolveLink=realpathSync) {
  if(platform!=='darwin')return resolve(path)
  const absolute=posix.resolve(path)
  for(const alias of ['/tmp','/var','/etc']) {
    if(absolute!==alias && !absolute.startsWith(alias+'/'))continue
    let target
    try {target=resolveLink(alias)} catch {return absolute}
    if(target===alias)return absolute
    if(target!=='/private'+alias)fail()
    return target+absolute.slice(alias.length)
  }
  return absolute
}
const canonical=value=>JSON.stringify(value,(_key,row)=>row && typeof row==='object' && !Array.isArray(row)
  ? Object.fromEntries(Object.keys(row).sort().map(key=>[key,row[key]])) : row)
// Bind a new manifest to the same physical path used to verify it once it exists.
const normalized=path=>{
  let current=physicalSystemPath(path)
  const pending=[]
  while(true) {
    try {
      const result=join(realpathSync(current),...pending)
      return process.platform==='win32' ? result.toLowerCase() : result
    } catch(error) {
      const parent=dirname(current)
      if(error.code!=='ENOENT' || parent===current)throw error
      pending.unshift(basename(current))
      current=parent
    }
  }
}
export function manifestContext(provider,scope,dir,path) {
  return {provider,scope,project:scope==='project'?normalized(dir):null,manifest:normalized(path)}
}
// Trust anchors (audit H-11): directories the user chose or owns as layout -- HOME, the runtime
// config roots (often dotfile links) and the project --dir. Links at an anchor or above it are
// the user's own layout and are resolved by the OS; only segments BELOW the deepest anchor (the
// ones the installer creates, writes or deletes) must be real directories/files.
let extraAnchors=[]
export function setTrustAnchors(paths) {
  extraAnchors=(paths||[]).filter(path=>typeof path==='string' && path).map(path=>physicalSystemPath(path))
}
const comparable=path=>{
  const trimmed=path.length>1 ? path.replace(/[\\/]+$/,'') : path
  return process.platform==='win32' ? trimmed.toLowerCase() : trimmed
}
function deepestAnchor(path) {
  const target=comparable(path)
  let best=null
  for(const anchor of [physicalSystemPath(homedir()),...extraAnchors]) {
    const base=comparable(anchor)
    if(target!==base && !target.startsWith(base.endsWith(sep) ? base : base+sep))continue
    if(best===null || base.length>best.length)best=base
  }
  return best
}
const linked=segment=>{
  const error=new Error(`linked path segment not created by the installer: ${segment} -- replace the link with a real directory (or choose a --dir outside it); nothing was written through it`)
  error.code='LINKED_PATH';throw error
}
export function regularPath(path,{file=false}={}) {
  let current=physicalSystemPath(path),leaf=true
  const anchor=deepestAnchor(current)
  while(true) {
    if(anchor!==null && comparable(current)===anchor)break
    let state
    try {state=lstatSync(current)} catch(error) {if(error.code!=='ENOENT')throw error}
    if(state && !leaf && state.isSymbolicLink())linked(current)
    if(state && (state.isSymbolicLink() || (leaf && file ? !state.isFile() || state.nlink!==1 : !state.isDirectory())))fail()
    const parent=dirname(current)
    if(parent===current)break
    current=parent;leaf=false
  }
}
function key(context,create) {
  const path=join(homedir(),'.custom-agents','installer-auth-v1','key')
  if(context.project) {
    const rel=relative(context.project,physicalSystemPath(path))
    if(!isAbsolute(rel) && rel!=='..' && !rel.startsWith('..'+sep))fail()
  }
  regularPath(dirname(path));regularPath(path,{file:true})
  if(create) {
    mkdirP(dirname(path),{mode:0o700});regularPath(dirname(path))
    try {writeFileExclusive(path,randomBytes(32),{mode:0o600})}
    catch(error) {if(error.code!=='EEXIST')throw error}
  }
  regularPath(path,{file:true})
  let fd
  try {
    fd=openSync(path,constants.O_RDONLY|(constants.O_NOFOLLOW||0))
    const info=fstatSync(fd)
    if(!info.isFile() || info.nlink!==1 || info.size!==32 || (process.platform!=='win32' && (info.mode&0o077)))fail()
    const bytes=readFileSync(fd)
    if(bytes.length!==32)fail()
    return bytes
  } finally {if(fd!==undefined)closeSync(fd)}
}
function payload(manifest) {
  const {ownership,...body}=manifest
  return body
}
export function signManifest(manifest,context) {
  const body=payload(manifest),text=canonical({context,manifest:body})
  if(Buffer.byteLength(text)>MAX_BYTES)fail()
  return {...body,ownership:{version:1,mac:createHmac('sha256',key(context,true)).update(text).digest('hex')}}
}
export function readManifest(path,context) {
  regularPath(path,{file:true})
  let info
  try {info=lstatSync(path)} catch(error) {if(error.code==='ENOENT')return null;throw error}
  if(info.size>MAX_BYTES)fail()
  let manifest
  try {manifest=JSON.parse(readFileSync(path,'utf8').replace(/^\uFEFF/,''))} catch {fail()}
  if(!manifest || Array.isArray(manifest) || manifest.plugin!=='custom-agents' || manifest.provider!==context.provider
      || manifest.scope!==context.scope || manifest.ownership?.version!==1 || !/^[a-f0-9]{64}$/.test(manifest.ownership.mac||''))fail()
  try {
    const expected=createHmac('sha256',key(context,false)).update(canonical({context,manifest:payload(manifest)})).digest()
    if(!timingSafeEqual(expected,Buffer.from(manifest.ownership.mac,'hex')))fail()
  } catch {fail()}
  return manifest
}
