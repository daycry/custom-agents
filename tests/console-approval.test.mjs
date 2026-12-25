// The card of a request: what is hidden is not allowed until its exact text is on the page, and it leaves the page with the request.
import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {FakeNodeList} from './fake-nodelist.mjs'

const asset=name=>readFileSync(new URL('../skills/plugin-panel/assets/'+name,import.meta.url),'utf8')
const TOKEN='gh'+'p_'+'Ab1cD2eF3gH4iJ5kL6mN7oP8qR9sT0uV1wX2'
const ORIGINAL='deploy --key '+TOKEN+'\n<img src=x onerror=alert(1)>'

function fixture(t){
 class Element{
  children=[];dataset={};attributes=new Map();listeners=new Map();value='';disabled=false;hidden=false;parentNode=null;text='';style={}
  constructor(tag){this.tagName=tag.toUpperCase()}
  get textContent(){return this.text+this.children.map(c=>c.textContent??'').join('')}
  set textContent(v){this.text=String(v);this.children=[]}
  set innerHTML(v){throw Error('HTML assignment')}
  append(...nodes){for(const n of nodes){n.parentNode=this;this.children.push(n)}}
  prepend(n){n.parentNode=this;this.children.unshift(n)}
  replaceChildren(...nodes){for(const c of this.children)c.parentNode=null;this.children=[];this.text='';this.append(...nodes)}
  removeChild(n){this.children.splice(this.children.indexOf(n),1);n.parentNode=null}
  insertBefore(n,before){const at=this.children.indexOf(n);if(at>=0)this.children.splice(at,1);const to=before?this.children.indexOf(before):this.children.length;this.children.splice(to,0,n);n.parentNode=this}
  before(n){this.parentNode.insertBefore(n,this)}
  remove(){this.parentNode?.removeChild(this)}
  get options(){return this.children}
  get isConnected(){let n=this;while(n.parentNode)n=n.parentNode;return n===body}
  contains(n){return this===n||this.children.some(c=>c.contains?.(n))}
  walk(){return this.children.flatMap(c=>c.walk?[c,...c.walk()]:[c])}
  querySelectorAll(selector){
   const wanted=selector.split(',').map(s=>s.trim())
   return new FakeNodeList(this.walk().filter(n=>n.tagName&&wanted.some(s=>s.startsWith('.')?(n.className||'').split(' ').includes(s.slice(1)):n.tagName===s.toUpperCase())))
  }
  querySelector(s){return this.querySelectorAll(s)[0]??null}
  setAttribute(k,v){this.attributes.set(k,String(v))}
  getAttribute(k){return this.attributes.get(k)??null}
  removeAttribute(k){this.attributes.delete(k)}
  addEventListener(type,fn){this.listeners.set(type,[...(this.listeners.get(type)||[]),fn])}
  async fire(type){for(const fn of this.listeners.get(type)||[])await fn({preventDefault(){},currentTarget:this})}
  reportValidity(){return true}
  focus(){document.activeElement=this}
 }
 const body=new Element('body'),ids=new Map()
 const previous=globalThis.document
 globalThis.document={body,activeElement:body,createElement:tag=>new Element(tag),createElementNS:(_,tag)=>new Element(tag),
  createTextNode:text=>({textContent:text}),querySelectorAll:s=>body.querySelectorAll(s),
  getElementById:id=>{if(!ids.has(id)){const n=new Element('div');n.id=id;ids.set(id,n);body.append(n)}return ids.get(id)}}
 t.after(()=>{globalThis.document=previous})
 return id=>document.getElementById(id)
}

async function open(t,overrides={},reply={}){
 const $=fixture(t),{createSessions}=await import('../skills/plugin-panel/assets/console-sessions.js')
 const request={id:'k',version:'v1',type:'approval',title:'Bash',preview:'{"command": "deploy --key [secreto redactado]"}',choices:['deny'],truncated:true,
  reason:'La vista previa no es el texto exacto',original:true,...overrides}
 const session={id:'s1',title:'Uno',runtime:'codex',status:'waiting',messages:[],events:[],capabilities:{},pending:[request]}
 const calls=[],app={state:{workspace:'one',view:'sessions',sessions:[session],epoch:1},Stale:class extends Error{},notice(){},navigate(){},toast(){},
  explain:e=>'ERR '+(e.code||e.message),safe:fn=>fn,sessionReady:async()=>{},newSession(){},
  api:async(path,options)=>{
   calls.push([path,options?.body])
   if(path.endsWith('/original'))return {request_id:'k',version:'v1',receipt:'r1',choices:['allow','deny'],rows:[{name:'Solicitud',text:'Bash',json:false},{name:'command',text:ORIGINAL,json:false}],...reply}
   if(path.endsWith('/answer'))session.pending=[]
   return structuredClone(session)}}
 const sessions=createSessions(app)
 await sessions.select('s1')
 const root=$('chat-requests')
 const button=text=>[...root.querySelectorAll('button')].find(b=>b.textContent===text)
 return {$,app,sessions,session,calls,root,button}
}

test('a request with something hidden cannot be allowed until its exact text is on the page',async t=>{
 const {root,button,calls}=await open(t)
 assert.equal(button('Permitir una vez'),undefined)
 assert.ok(button('Rechazar')&&!button('Rechazar').disabled)
 assert.match(root.textContent,/no es el texto exacto/)
 assert.ok(!root.textContent.includes(TOKEN))
 await button('Mostrar completa').fire('click')
 assert.deepEqual(calls.at(-1),['sessions/s1/original',{request_id:'k',version:'v1'}])
 const pre=[...root.querySelectorAll('pre')].find(n=>n.textContent===ORIGINAL)
 assert.ok(pre,'the exact text is painted as text')
 assert.match(root.textContent,/puede contener/i)
 const region=document.activeElement
 assert.equal(region.getAttribute('role'),'region');assert.equal(region.getAttribute('tabindex'),'-1');assert.ok(region.contains(pre))
 assert.equal(region.getAttribute('aria-live'),'off','the secret is not read aloud on its own')
 assert.ok(region.getAttribute('aria-label')||region.getAttribute('aria-labelledby'))
 assert.match([...root.querySelectorAll('p')].find(n=>n.getAttribute('role')==='status').textContent,/completo/)
 assert.equal(button('Mostrar completa'),undefined)
 await button('Permitir una vez').fire('click')
 assert.deepEqual(calls.find(c=>c[0].endsWith('/answer'))[1],{request_id:'k',response:{decision:'allow'},receipt:'r1'})
 assert.ok(!root.textContent.includes(TOKEN),'it leaves the page when the request is resolved')
})

test('a poll does not hide what was shown, and a replaced request starts again',async t=>{
 const {root,button,sessions,session}=await open(t)
 await button('Mostrar completa').fire('click')
 await sessions.select('s1')
 assert.ok(root.textContent.includes(TOKEN)&&button('Permitir una vez'))
 session.pending=[{...session.pending[0],version:'v2'}]
 await sessions.select('s1')
 assert.ok(!root.textContent.includes(TOKEN)&&!button('Permitir una vez')&&button('Mostrar completa'))
})

test('changing session, project or view removes the text from the page',async t=>{
 for(const leave of [s=>s.clear(),s=>s.forget(),(s,app)=>{app.state.selectedSession='s1';return s.select('s2')}]){
  const {root,button,sessions,app}=await open(t)
  await button('Mostrar completa').fire('click')
  assert.ok(root.textContent.includes(TOKEN))
  await leave(sessions,app)
  assert.ok(!root.textContent.includes(TOKEN))
 }
 assert.match(asset('control-center.js'),/sessions\.forget\(\)/)
})

test('an answer that arrives after leaving is not painted',async t=>{
 const {root,button,app,sessions}=await open(t)
 const api=app.api;let release
 app.api=(path,options)=>path.endsWith('/original')?new Promise(r=>{release=()=>r(api(path,options))}):api(path,options)
 const shown=button('Mostrar completa').fire('click')
 sessions.forget();release();await shown
 assert.ok(!root.textContent.includes(TOKEN))
})

test('a request that is too long to show says why and can only be denied',async t=>{
 const {root,button}=await open(t,{original:false,reason:'La solicitud es demasiado larga para mostrarla entera'})
 assert.equal(button('Mostrar completa'),undefined);assert.equal(button('Permitir una vez'),undefined)
 assert.match(root.textContent,/demasiado larga/);assert.ok(button('Rechazar'))
})

test('an exact request is allowed with its version and without another step',async t=>{
 const {button,calls}=await open(t,{choices:['allow','deny'],truncated:false,reason:null,original:false})
 assert.equal(button('Mostrar completa'),undefined)
 await button('Permitir una vez').fire('click')
 assert.deepEqual(calls.find(c=>c[0].endsWith('/answer'))[1],{request_id:'k',response:{decision:'allow'},receipt:'v1'})
})

test('a question with something hidden is answered on the fields that were shown',async t=>{
 const {root,button,calls}=await open(t,{type:'question',choices:['cancel'],fields:[{id:'q',label:'Cuál?',options:['a <correo>','a <correo>']}]},
  {choices:['submit','cancel'],fields:[{id:'q',label:'Cuál?',options:['a ana@h.example.com','a eva@h.example.com']}]})
 assert.equal(button('Enviar respuesta'),undefined)
 assert.ok([...root.querySelectorAll('input')].every(n=>n.disabled))
 await button('Mostrar completa').fire('click')
 const inputs=[...root.querySelectorAll('input')]
 assert.deepEqual(inputs.map(n=>n.type),['radio','radio']);inputs[1].checked=true
 assert.ok(button('Enviar respuesta'))
 await root.querySelector('.request-card').fire('submit')
 assert.deepEqual(calls.find(c=>c[0].endsWith('/answer'))[1],{request_id:'k',response:{answers:{q:1}},receipt:'r1'})
})

test('every option is painted whole as text, with what the agent says about it, and the control only points at it',async t=>{
 const long='borra  la copia\n'.repeat(200)+'final',field={id:'q',label:'Primera línea\n  segunda',notes:[{name:'Cabecera',text:'Copias'}],
  options:['no',long],option_notes:[[{name:'Descripción',text:'No toca nada'}],[{name:'Descripción',text:'Sin vuelta atrás'}]]}
 for(const exact of [true,false]){
  const {root,button,calls}=await open(t,exact?{type:'question',choices:['submit','cancel'],truncated:false,original:false,reason:null,fields:[field],notes:[{name:'Servidor que pregunta',text:'copias'}]}
   :{type:'question',choices:['cancel'],fields:[]},{choices:['submit','cancel'],fields:[field]})
  if(!exact)await button('Mostrar completa').fire('click')
  assert.equal(root.querySelectorAll('select').length,0,'a selector cuts the text and joins its lines')
  const painted=[...root.querySelectorAll('pre')].map(n=>n.textContent)
  for(const text of [field.label,'no',long])assert.ok(painted.includes(text),text.slice(0,20))
  for(const text of ['Copias','No toca nada','Sin vuelta atrás',...(exact?['Servidor que pregunta','copias']:[])])assert.ok(root.textContent.includes(text),text)
  const inputs=[...root.querySelectorAll('input')]
  assert.ok(inputs.every(n=>n.getAttribute('aria-describedby')&&n.required))
  assert.ok(![...root.querySelectorAll('label')].some(n=>n.textContent.includes(long)))
  inputs[1].checked=true
  await root.querySelector('.request-card').fire('submit')
  assert.deepEqual(calls.find(c=>c[0].endsWith('/answer'))[1].response,{answers:{q:1}})
 }
})

test('two options with the same words are told apart by their place',async t=>{
 const sent=text=>[{name:'Valor que se envía',text}]
 const {root,calls}=await open(t,{type:'question',choices:['submit','cancel'],truncated:false,original:false,reason:null,
  fields:[{id:'q',label:'Cuál?',options:['Igual','Igual'],option_notes:[sent('a'),sent('b')]},{id:'libre',label:'Nombre',options:[]}]})
 const inputs=[...root.querySelectorAll('input')];inputs[1].checked=true;inputs[2].value='1'
 await root.querySelector('.request-card').fire('submit')
 assert.deepEqual(calls.find(c=>c[0].endsWith('/answer'))[1].response,{answers:{q:1,libre:'1'}})
})

test('several options can be sent, and none is refused on the card',async t=>{
 const {root,calls}=await open(t,{type:'question',choices:['submit','cancel'],truncated:false,original:false,reason:null,fields:[{id:'q',label:'Cuáles?',multi:true,options:['a','b','c']}]})
 const inputs=[...root.querySelectorAll('input')]
 assert.deepEqual(inputs.map(n=>n.type),['checkbox','checkbox','checkbox'])
 await root.querySelector('.request-card').fire('submit')
 assert.equal(calls.some(c=>c[0].endsWith('/answer')),false);assert.match(root.textContent,/al menos una/)
 inputs[0].checked=true;inputs[2].checked=true
 await root.querySelector('.request-card').fire('submit')
 assert.deepEqual(calls.find(c=>c[0].endsWith('/answer'))[1].response,{answers:{q:[0,2]}})
})

test('an exact view that does not fit says how long it is and can be read with the keyboard',async t=>{
 const long='{"command": "'+'x '.repeat(400)+'"}'
 const {root}=await open(t,{choices:['allow','deny'],truncated:false,reason:null,original:false,preview:long})
 const pre=[...root.querySelectorAll('pre')].find(n=>n.textContent===long)
 assert.equal(pre.getAttribute('tabindex'),'0');assert.ok(pre.getAttribute('aria-label'))
 assert.match(root.textContent,new RegExp(long.length+' caracteres'));assert.match(root.textContent,/desplázate/i)
})

test('the exact text leaves the page as soon as the decision is accepted, even if the next reading fails',async t=>{
 const {root,button,app}=await open(t)
 await button('Mostrar completa').fire('click')
 const api=app.api;let failing=false
 app.api=async(path,options)=>{if(failing)throw Object.assign(Error('service_unavailable'),{code:'service_unavailable'});const value=await api(path,options);if(path.endsWith('/answer'))failing=true;return value}
 await button('Permitir una vez').fire('click')
 assert.ok(!root.textContent.includes(TOKEN));assert.equal(button('Permitir una vez'),undefined)
})

test('if the outcome is unknown and nothing can be read, the text goes and has to be asked for again',async t=>{
 const {root,button,app,sessions}=await open(t)
 await button('Mostrar completa').fire('click')
 const api=app.api;app.api=async()=>{throw Object.assign(Error('service_unavailable'),{code:'service_unavailable'})}
 await button('Permitir una vez').fire('click')
 assert.ok(!root.textContent.includes(TOKEN));assert.ok(!button('Permitir una vez')||button('Permitir una vez').disabled)
 app.api=api;await sessions.select('s1')
 assert.equal(button('Permitir una vez'),undefined);assert.ok(button('Mostrar completa')&&!button('Mostrar completa').disabled)
})

test('the text is written in the order of its characters and never stored',()=>{
 const css=asset('control-center.css')
 assert.match(css,/\.request-card pre[^{]*\{[^}]*unicode-bidi:\s*bidi-override/)
 const source=asset('console-sessions.js')
 assert.ok(!/localStorage|sessionStorage|console\.|innerHTML/.test(source))
})
