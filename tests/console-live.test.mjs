import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import * as consoleDom from '../skills/plugin-panel/assets/console-dom.js'
import {reconcileChildren,newMessageAnnouncements} from '../skills/plugin-panel/assets/console-dom.js'
import {createContext} from '../skills/plugin-panel/assets/console-context.js'
import {FakeNodeList} from './fake-nodelist.mjs'

// A minimal parent: it records every insertion and removal, which is what a screen reader reacts to.
function parent(children){
 const log=[]
 const node={children:[...children],log,
  removeChild(child){log.push(['remove',child]);this.children.splice(this.children.indexOf(child),1)},
  insertBefore(child,before){
   log.push(['insert',child]);const at=this.children.indexOf(child);if(at>=0)this.children.splice(at,1)
   const to=before?this.children.indexOf(before):this.children.length;this.children.splice(to,0,child)}}
 return node
}

test('a poll with a new message only inserts that message',()=>{
 const [a,b,c]=['a','b','c'].map(name=>({name}))
 const root=parent([a,b])
 reconcileChildren(root,[a,b,c])
 assert.deepEqual(root.log,[['insert',c]])
 assert.deepEqual(root.children,[a,b,c])
})

test('an unchanged list is not touched and a dropped node is the only removal',()=>{
 const [a,b,c]=['a','b','c'].map(name=>({name}))
 const root=parent([a,b,c])
 reconcileChildren(root,[a,b,c])
 assert.deepEqual(root.log,[])
 reconcileChildren(root,[a,c])
 assert.deepEqual(root.log,[['remove',b]])
 assert.deepEqual(root.children,[a,c])
})

test('only the new assistant messages are announced, once',()=>{
 const seen=new Map()
 const history=[{id:'1',role:'user',text:'hola'},{id:'2',role:'assistant',text:'respuesta uno'}]
 assert.deepEqual(newMessageAnnouncements(seen,history),['respuesta uno'])      // the first call reads history
 assert.deepEqual(newMessageAnnouncements(seen,history),[])                    // the next poll repeats nothing
 const next=[...history,{id:'3',role:'user',text:'otra'},{id:'4',role:'assistant',text:'x'.repeat(500)}]
 const fresh=newMessageAnnouncements(seen,next)
 assert.equal(fresh.length,1)
 assert.equal(fresh[0].length,280)
})

test('the log is not a live region and a separate one carries the news',()=>{
 const html=readFileSync(new URL('../skills/plugin-panel/assets/control-center.html',import.meta.url),'utf8')
 const log=html.match(/<div id="chat-messages"[^>]*>/)[0]
 assert.ok(!log.includes('aria-live="polite"'))
 assert.ok(log.includes('aria-live="off"'))
 const live=html.match(/<div id="chat-live"[^>]*>/)[0]
 assert.ok(live.includes('aria-live="polite"')&&live.includes('sr-only'))
 const sessions=readFileSync(new URL('../skills/plugin-panel/assets/console-sessions.js',import.meta.url),'utf8')
 assert.ok(!/root\.replaceChildren\(\.\.\.desired\)/.test(sessions))
})

test('a streamed answer is announced as it grows, never only its first fragment',()=>{
 const seen=new Map()
 const turn=text=>[{id:'u',role:'user',text:'hola'},{id:'a',role:'assistant',text}]
 assert.deepEqual(newMessageAnnouncements(seen,turn('Primera parte.')),['Primera parte.'])
 assert.deepEqual(newMessageAnnouncements(seen,turn('Primera parte.')),[])                       // same poll twice: silence
 assert.deepEqual(newMessageAnnouncements(seen,turn('Primera parte. Segunda parte.')),['Segunda parte.'])
 assert.deepEqual(newMessageAnnouncements(seen,turn('Primera parte. Segunda parte. Final.')),['Final.'])
})

test('an empty first fragment does not hide the answer',()=>{
 const seen=new Map()
 const turn=text=>[{id:'a',role:'assistant',text}]
 assert.deepEqual(newMessageAnnouncements(seen,turn('')),[])
 assert.deepEqual(newMessageAnnouncements(seen,turn('   ')),[])
 assert.deepEqual(newMessageAnnouncements(seen,turn('Ya hay respuesta.')),['Ya hay respuesta.'])
 assert.deepEqual(newMessageAnnouncements(seen,turn('Otra versión distinta.')),['Otra versión distinta.'])   // rewritten text: announce it whole
})

function activityFixture(t){
 class Element {
  children=[];dataset={};style={};textContent='';parentNode=null;attributes=new Map();listeners=new Map();value=''
  constructor(tag){this.tagName=tag.toUpperCase()}
  append(...children){for(const child of children){child.parentNode=this;this.children.push(child)}}
  before(){}
  prepend(child){child.parentNode=this;this.children.unshift(child)}
  replaceChildren(...children){for(const child of this.children)child.parentNode=null;this.children=[];this.append(...children)}
  remove(){const parent=this.parentNode;parent.children.splice(parent.children.indexOf(this),1);this.parentNode=null}
  replaceWith(node){const parent=this.parentNode;parent.children[parent.children.indexOf(this)]=node;node.parentNode=parent;this.parentNode=null}
  get childElementCount(){return this.children.length}
  get options(){return this.children}
  get isConnected(){return doc.body.contains(this)}
  contains(node){return this===node||this.children.some(child=>child.contains?.(node))}
  querySelectorAll(selector){
   const run=selector.match(/^button\[data-run="([^"]+)"\]$/)
   return new FakeNodeList(activityNodes(this).slice(1).filter(node=>{
    if(selector==='[data-task-transitions]')return Object.hasOwn(node.dataset||{},'taskTransitions')
    if(run)return node.tagName==='BUTTON'&&node.dataset.run===run[1]
    if(selector.startsWith('#'))return node.id===selector.slice(1)
    return node.tagName===selector.toUpperCase()
   }))
  }
  querySelector(selector){return this.querySelectorAll(selector)[0]??null}
  setAttribute(name,value){this.attributes.set(name,String(value))}
  getAttribute(name){return this.attributes.get(name)??null}
  removeAttribute(name){this.attributes.delete(name)}
  addEventListener(type,listener){
   if(!this.listeners.has(type))this.listeners.set(type,[])
   this.listeners.get(type).push(listener)
  }
  async click(){for(const listener of this.listeners.get('click')||[])await listener({currentTarget:this})}
  focus(options){doc.activeElement=this;this.focusOptions=options}
  scrollIntoView(){}
  showModal(){this.open=true}
  close(){this.open=false;queueMicrotask(()=>{for(const listener of this.listeners.get('close')||[])listener({currentTarget:this})})}   // the close event is asynchronous in a browser
  closest(){return null}
 }
 const root=new Element('main')
 root.id='activity-content'
 const doc={body:new Element('body'),documentElement:new Element('html'),
  querySelector:selector=>doc.body.querySelector(selector),
  getElementById:id=>doc.body.querySelector('#'+id),createElement:tag=>new Element(tag),
  createElementNS:(_,tag)=>new Element(tag),createTextNode:text=>({textContent:text}),createComment:()=>new Element('comment')}
 doc.activeElement=doc.body
 const element=(id,tag='div')=>{
  const node=new Element(tag);node.id=id;doc.body.append(node);return node
 }
 doc.body.append(root)
 element('memory-search-form','form')
 element('catalog-search','input')
 const previous=globalThis.document
 globalThis.document=doc
 t.after(()=>{globalThis.document=previous})
 const now=Date.UTC(2026,10,24,10,0,0)
 t.mock.method(Date,'now',()=>now)
 return {root,now,doc,element}
}

test('Activity renders a transition and keeps its row on an unchanged poll',async t=>{
 const {root,now}=activityFixture(t)
 const observed_at=now/1000-120
 const history={status:'ok',task_transitions:[{task:'T-40',from:'en-progreso',to:'en-revision',
  role:'implementer',runtime:'codex',source:'usage-meter',observed_at}]}
 const context=createContext({state:{epoch:1,view:'activity'},notice(){},safe:fn=>fn,
  api:async key=>key==='activity'?history:{sessions:[]}})
 await context.activity()
 const row=()=>root.querySelector('[data-task-transitions]').children[1].children[0]
 const initial=row(),[copy,when]=initial.children
 assert.equal(copy.children[0].textContent,'T-40 · En marcha → En revisión')
 assert.equal(copy.children[1].textContent,'implementer · Codex · usage-meter')
 assert.equal(when.dateTime,new Date(observed_at*1000).toISOString())
 assert.match(when.textContent,/hace 2 min$/)
 await context.activity()
 assert.ok(row()===initial,'an unchanged transition row was replaced')
})

function transitionsFixture(t,rows,{status='ok',notices=[]}={}){
 const {root,now,doc}=activityFixture(t)
 const calls=[]
 const history={status:'ok',task_transitions:rows.map((row,index)=>({task:'T-03',from:'borrador',to:'en-progreso',
  role:'implementer',runtime:'codex',source:'usage-meter',observed_at:now/1000-60-index,...row})),task_transitions_status:status}
 const context=createContext({state:{epoch:1,view:'activity'},notice:(text,kind)=>notices.push([text,kind]),safe:fn=>fn,
  navigate:async(view,options)=>{calls.push(['navigate',view,options])},
  plans:{openTask:async id=>{calls.push(['openTask',id])}},
  api:async key=>key==='activity'?history:{sessions:[]}})
 return {root,doc,calls,notices,context}
}

const resolved=(iniciativa,plan_id,titulo)=>({plan_estado:'resuelto',iniciativa,plan_id,titulo})
const unidentified={plan_estado:'sin_identificar',iniciativa:null,plan_id:null,titulo:null}

test('two transitions with the same task id from two initiatives each name their own plan and open its own task',async t=>{
 const {root,calls,context}=transitionsFixture(t,[
  resolved('2026-12-02-beta','b'.repeat(16),'Otra tarea'),resolved('2026-12-01-alpha','a'.repeat(16),'Primera tarea')])
 await context.activity()
 const rows=activityNodes(root.querySelector('[data-task-transitions]')).filter(node=>node.className==='timeline-item')
 assert.equal(rows.length,2)
 assert.ok(activityText(rows[0]).includes('2026-12-01-alpha · T-03 · Primera tarea'))
 assert.ok(activityText(rows[1]).includes('2026-12-02-beta · T-03 · Otra tarea'))   // newest first
 const open=row=>activityNodes(row).find(node=>node.tagName==='BUTTON'&&activityText(node)==='Ver tarea')
 await open(rows[1]).click()
 await open(rows[0]).click()
 assert.deepEqual(calls,[['navigate','plan',{plan:'b'.repeat(16)}],['openTask','T-03'],
  ['navigate','plan',{plan:'a'.repeat(16)}],['openTask','T-03']])
})

test('a transition whose plan is not identified says so and offers no way to open a task',async t=>{
 const {root,context}=transitionsFixture(t,[unidentified])
 await context.activity()
 const text=activityText(root.querySelector('[data-task-transitions]'))
 assert.ok(text.includes('Plan sin identificar'))
 assert.ok(!activityNodes(root.querySelector('[data-task-transitions]')).some(node=>node.tagName==='BUTTON'))
})

test('opening a task from a transition never writes task data to the address',async t=>{
 const written=[]
 const previousHistory=Object.getOwnPropertyDescriptor(globalThis,'history')
 Object.defineProperty(globalThis,'history',{value:{replaceState:(...args)=>written.push(args),pushState:(...args)=>written.push(args)},configurable:true})
 t.after(()=>previousHistory?Object.defineProperty(globalThis,'history',previousHistory):delete globalThis.history)
 const {root,calls,context}=transitionsFixture(t,[resolved('2026-12-01-alpha','a'.repeat(16),'Primera tarea')])
 await context.activity()
 const button=activityNodes(root.querySelector('[data-task-transitions]')).find(node=>node.tagName==='BUTTON')
 assert.equal(button.tagName,'BUTTON')
 assert.equal(button.getAttribute('href'),null)
 await button.click()
 assert.deepEqual(written,[])
 assert.ok(!JSON.stringify(calls).includes('Primera tarea'))
})

test('an unreadable transitions file shows its own warning and an empty one shows nothing',async t=>{
 const notices=[]
 const failed=transitionsFixture(t,[],{status:'unreadable',notices})
 await failed.context.activity()
 assert.ok(notices.some(([text])=>text.includes('No se pudieron leer los cambios de estado de tareas')))
 assert.equal(failed.root.querySelector('[data-task-transitions]'),null)
})

test('an absent or empty transitions file leaves neither a block nor a warning',async t=>{
 const notices=[]
 const empty=transitionsFixture(t,[],{notices})
 await empty.context.activity()
 assert.equal(empty.root.querySelector('[data-task-transitions]'),null)
 assert.ok(!notices.some(([text])=>/cambios de estado/.test(text)))
})

test('a transition from a server that predates plan resolution keeps its earlier line without Ver tarea',async t=>{
 const {root,context}=transitionsFixture(t,[{task:'T-40'}])
 await context.activity()
 const text=activityText(root.querySelector('[data-task-transitions]'))
 assert.ok(text.includes('T-40 · Borrador → En marcha'))
 assert.ok(!text.includes('Ver tarea')&&!text.includes('Plan sin identificar'))
})

test('transition-only polling replaces one leading panel with the newest 20 rows',async t=>{
 const {root,now}=activityFixture(t)
 const transition=id=>({task:`T-${id}`,from:'en-progreso',to:'en-revision',role:'implementer',
  runtime:'codex',source:'usage-meter',observed_at:now/1000-120+id})
 const history={status:'ok',task_transitions:[transition(1)]}
 const context=createContext({state:{epoch:1,view:'activity'},notice(){},safe:fn=>fn,
  api:async key=>key==='activity'?history:{sessions:[]}})
 const panels=()=>root.children.filter(child=>Object.hasOwn(child.dataset,'taskTransitions'))
 await context.activity()
 const [previous,...activity]=root.children
 history.task_transitions=Array.from({length:22},(_,index)=>transition(index+1))
 await context.activity()
 assert.equal(panels().length,1,'the superseded panel is still present')
 const [panel]=panels()
 assert.equal(root.children[0],panel,'the transitions panel must precede existing activity')
 assert.notEqual(panel,previous)
 assert.equal(root.children.length,1+activity.length)
 assert.ok(root.children.slice(1).every((node,index)=>node===activity[index]),'unchanged activity was rebuilt')
 const labels=panel.children[1].children.map(row=>row.children[0].children[0].textContent.split(' · ')[0])
 assert.deepEqual(labels,Array.from({length:20},(_,index)=>`T-${22-index}`))
 history.task_transitions=[]
 await context.activity()
 assert.equal(panels().length,0)
 assert.deepEqual(root.children,activity)
})

test('new activity keeps the unchanged transitions panel',async t=>{
 const {root,now}=activityFixture(t)
 const history={status:'ok',task_transitions:[{task:'T-40',from:'en-progreso',to:'en-revision',
  role:'implementer',runtime:'codex',source:'usage-meter',observed_at:now/1000-120}]}
 const context=createContext({state:{epoch:1,view:'activity'},notice(){},safe:fn=>fn,
  api:async key=>key==='activity'?history:{sessions:[]}})
 const panel=()=>root.querySelector('[data-task-transitions]')
 await context.activity()
 const initialPanel=panel(),initialStage=root.children[1]
 assert.ok(initialPanel)
 history.recientes=[{tool:'Read',role:'implementer',observed_at:now/1000}]
 await context.activity()
 assert.notEqual(root.children[1],initialStage,'new activity must refresh the activity stage')
 assert.ok(panel()===initialPanel,'the activity refresh dropped the unchanged transitions panel')
 assert.ok(root.children[0]===initialPanel,'the transitions panel must remain first')
})

function activityNodes(node){
 return [node,...(node.children||[]).flatMap(activityNodes)]
}

function activityText(node){
 return activityNodes(node).map(child=>child.textContent).filter(Boolean).join(' ')
}

function memoryFixture(t){
 const {doc,element,now}=activityFixture(t)
 const root=element('memory-content')
 const state={epoch:1,view:'memory'}
 const observed_at=new Date(now-30000).toISOString()
 const entry={id:'ADR-081',titular:'Caché revisada',origen:'legacy',ruta:'docs/knowledge/adr/ADR-081.md'}
 const snapshot={status:'ok',observed_at,complete:true,issues:[],
  freshness:{state:'current',age_seconds:30},entradas:[entry]}
 const context=createContext({state,safe:fn=>fn,api:(...args)=>fixture.api(...args)})
 const fixture={doc,root,state,entry,snapshot,context,api:async()=>snapshot,text:()=>activityText(root)}
 return fixture
}

test('Memoria muestra la hora de lectura local y su edad en segundos',async t=>{
 const {context,snapshot,text}=memoryFixture(t)
 const time=new Date(snapshot.observed_at)
 const localTime=[time.getHours(),time.getMinutes()].map(value=>String(value).padStart(2,'0')).join(':')
 await context.memory()
 assert.match(text(),/lectura obtenida/i)
 assert.ok(text().includes(localTime),`Falta la hora local ${localTime}`)
 assert.match(text(),/hace 30 (?:s\b|segundos)/i)
 assert.doesNotMatch(text(),/último cambio|cartera leída/i)
})

for(const [status,label] of [['calculating',/leyendo|calculando/i],['unavailable',/no disponible/i],['partial',/result_budget/]]){
 test(`Memoria distingue el estado ${status}`,async t=>{
  const {context,snapshot,text}=memoryFixture(t)
  Object.assign(snapshot,{status,complete:false,entradas:[],issues:status==='partial'?['result_budget']:[]})
  await context.memory()
  assert.match(text(),label)
  assert.doesNotMatch(text(),/no hay conocimiento|lo que vale la pena recordar/i)
  if(status==='partial')assert.match(text(),/parcial/i)
 })
}

test('Memoria conserva la hora original tras un refresco fallido',async t=>{
 const {context,snapshot,text}=memoryFixture(t)
 await context.memory()
 const originalTime=text().match(/lectura obtenida[^\d]*(\d{1,2}:\d{2})/i)?.[1]
 snapshot.status='partial'
 snapshot.freshness={state:'refresh_failed',age_seconds:90}
 await context.memory()
 assert.match(text(),/no se acredita su vigencia/i)
 assert.ok(originalTime && text().includes(originalTime))
 assert.match(text(),/Caché revisada/)
})

test('Memoria no cambia el aviso del fallo a lectura parcial durante el reintento',async t=>{
 const {context,snapshot,text}=memoryFixture(t)
 await context.memory()
 Object.assign(snapshot,{status:'partial',complete:false,freshness:{state:'refreshing',age_seconds:30,after_failure:true},
  issues:[{status:'refresh_failed'}]})
 await context.memory()
 assert.match(text(),/no se acredita su vigencia/i)
 assert.doesNotMatch(text(),/lectura parcial/i)
})

test('Memoria no aplica una lectura cuando la persona cambia de vista',async t=>{
 const fixture=memoryFixture(t)
 let resolve
 const promise=new Promise(done=>{resolve=done})
 fixture.api=()=>promise
 const pending=fixture.context.memory()
 fixture.state.view='activity'
 resolve(fixture.snapshot)
 await pending
 assert.deepEqual(fixture.root.children,[])
})

test('El detalle de Memoria presenta primero la sucesión del servidor y enlaza la vigente',async t=>{
 const fixture=memoryFixture(t)
 const {context,entry,root,text}=fixture
 const calls=[]
 const successor={id:'fixture.DECISION.b',titular:'Caché vigente',vigente:true}
 entry.sustituida_por=['ADR-099']
 const selected={...entry,texto:'Texto de caché',version:2,curador:'knowledge-curator',fecha_aprobacion:'2026-10-13'}
 fixture.api=async(key,options)=>{
  if(key==='memory')return fixture.snapshot
  calls.push(options.body.id)
  if(options.body.id===successor.id)return {status:'ok',selected:{...successor,texto:'Texto vigente'}}
  return {status:'ok',selected,related:{sucesion:[{relation:'sustituida por',id:successor.id,entry:successor}]},
   citations:{status:'ok',sessions:[{session_id:'cita-exacta',resumen:'Sesión con cita exacta'}]}}
 }
 await context.memory()
 await activityNodes(root).find(node=>node.tagName==='BUTTON'&&activityText(node)==='Leer la entrada').click()
 const content=text()
 assert.match(content,/Sustituida por fixture\.DECISION\.b \(vigente\)/i)
 assert.ok(content.indexOf('Sustituida por')<content.indexOf('Texto de caché'))
 assert.doesNotMatch(content,/ADR-099/)
 for(const label of [/versión\s*2/i,/knowledge-curator/,/2026-10-13/,/Sesión con cita exacta/])assert.match(content,label)
 assert.ok(calls.length>0&&calls.length<=2)
 const link=activityNodes(root).find(node=>['A','BUTTON'].includes(node.tagName)&&activityText(node).includes(successor.id))
 assert.ok(link,'Falta el enlace al sucesor que devolvió el servidor')
 await link.click()
 assert.equal(calls.at(-1),successor.id)
 assert.match(text(),/Texto vigente/)
})

for(const [status,message] of [['ok',/sin sesiones que la citen/i],['incomplete',/puede haber más sesiones/i]]){
 test(`El detalle de Memoria distingue las citas con estado ${status}`,async t=>{
  const fixture=memoryFixture(t)
  fixture.api=async key=>key==='memory'?fixture.snapshot:{status:'ok',selected:{...fixture.entry,texto:'Caché',
   curador:null,fecha_aprobacion:null},citations:{status,sessions:[]},
   related:{sucesion:[{relation:'sustituida por',id:'ADR-099',entry:null}]}}
  await fixture.context.memory()
  await activityNodes(fixture.root).find(node=>node.tagName==='BUTTON'&&activityText(node)==='Leer la entrada').click()
  assert.match(fixture.text(),message)
  assert.match(fixture.text(),/sin datos/i)
  assert.match(fixture.text(),/Sustituida por ADR-099 \(no encontrada\)/i)
  if(status==='incomplete')assert.doesNotMatch(fixture.text(),/sin sesiones que la citen/i)
 })
}

async function activityOutcomes(t){
 const {root,now}=activityFixture(t)
 const observed_at=now/1000
 const history={status:'ok',recientes:[
  {tool:'Read',resultado:'ok',observed_at:observed_at-1},
  {tool:'Write',resultado:'error',observed_at:observed_at-2},
  {tool:'Glob',observed_at:observed_at-3},
 ]}
 const replies={activity:history,sessions:{sessions:[{id:'fixture',status:'running'}]},
  'sessions/fixture':{id:'fixture',title:'Sesión de prueba',runtime:'codex',status:'running',
   events:[{name:'Bash',state:'started',at:observed_at}]}}
 const context=createContext({state:{epoch:1,view:'activity'},notice(){},safe:fn=>fn,
  api:async key=>replies[key]})
 await context.activity()
 const nodes=activityNodes(root)
 const rows=nodes.filter(node=>node.className?.split(/\s+/).includes('timeline-item'))
 return {nodes,rows}
}

test('an unreported outcome has a neutral symbol',async t=>{
 const {rows}=await activityOutcomes(t)
 assert.equal(rows.length,4)
 const symbol=row=>activityNodes(row).find(node=>node.tagName==='USE')?.getAttribute('href')
 const symbols=rows.map(symbol)
 assert.ok(symbols[3],'the unreported outcome must have a symbol')
 assert.ok(!symbols.slice(0,3).includes(symbols[3]),'the unreported outcome must have a distinct neutral symbol')
})

test('each activity row includes its outcome and hides its icon from assistive technology',async t=>{
 const {rows}=await activityOutcomes(t)
 const labels=['Iniciada','Completada','Falló','Operación observada · resultado sin comunicar']
 assert.equal(rows.length,labels.length)
 for(const [index,row] of rows.entries()){
  assert.ok(activityText(row).includes(labels[index]),`Missing outcome: ${labels[index]}`)
  assert.equal(activityNodes(row).find(node=>node.tagName==='SVG')?.getAttribute('aria-hidden'),'true')
 }
})

test('Leyenda starts as a collapsed native button',async t=>{
 const {nodes}=await activityOutcomes(t)
 const legend=nodes.find(node=>node.tagName==='BUTTON'&&activityText(node)==='Leyenda')
 assert.ok(legend,'missing native Leyenda button')
 assert.equal(legend.getAttribute('aria-expanded'),'false')
})

async function summaryFixture(t,runs){
 const {root}=activityFixture(t)
 const context=createContext({state:{epoch:1,view:'activity'},notice(){},safe:fn=>fn,
  api:async key=>key==='activity'?{status:'ok',runs}:{sessions:[]}})
 await context.activity()
 return root
}

test('the summary counters say which subagents have a signal in the last minute and which have none',async t=>{
 const root=await summaryFixture(t,[{key16:'0123456789abcdef',runtime:'codex',role:'implementer',scope:'subagent',estado:'en_curso'}])
 const text=activityText(root)
 assert.ok(text.includes('Subagentes con señal en el último minuto'))
 assert.ok(text.includes('Sin señal reciente'))
 assert.ok(!text.includes('Agentes en curso'))
 assert.ok(!text.includes('Sin actualizar'))
})

test('a run card carries one single note for missing tokens and cost',async t=>{
 const root=await summaryFixture(t,[{key16:'0123456789abcdef',runtime:'codex',role:'implementer',scope:'subagent',estado:'en_curso'}])
 const cards=activityNodes(root).filter(node=>node.className==='agent-node'&&activityText(node).includes('implementer'))
 assert.equal(cards.length,1)
 const notes=activityNodes(cards[0]).filter(node=>node.tagName==='P'&&/tokens|coste/i.test(node.textContent||''))
 assert.equal(notes.length,1)
 assert.match(notes[0].textContent,/Tokens y coste/)
 assert.match(notes[0].textContent,/no equivale a consumo cero/)
})

test('a counter that cannot be measured shows a dash with its explanation',async t=>{
 const {root}=activityFixture(t)
 const context=createContext({state:{epoch:1,view:'activity'},notice(){},safe:fn=>fn,
  api:async key=>key==='activity'?{status:'unavailable',reason:'disabled'}:{sessions:[]}})
 await context.activity()
 const cards=activityNodes(root).filter(node=>node.className==='metric-card')
 assert.ok(cards.length>=4)
 for(const card of cards){
  const text=activityText(card)
  assert.ok(text.includes('—'))
  assert.match(text,/sin medir|no medido|no se mide/i)
 }
})

async function executionFixture(t,{fails=false}={}){
 const {root,doc}=activityFixture(t)
 const run={key16:'0123456789abcdef',runtime:'codex',role:'implementer',scope:'subagent',estado:'en_curso'}
 const history={status:'ok',runs:[run]}
 let attempts=0
 const context=createContext({
  state:{epoch:1,view:'activity'},Stale:class extends Error{},notice(){},safe:fn=>fn,
  async api(key){
   if(key==='activity')return history
   if(key==='sessions')return {sessions:[]}
   assert.equal(key,'activity/runs/'+run.key16)
   attempts++
   if(fails)throw new Error('Activity detail unavailable')
   return {run}
  },
 })
 await context.activity()
 const opener=root.querySelector('button[data-run="'+run.key16+'"]')
 assert.ok(opener,'Missing execution opener')
 opener.focus()
 await opener.click()
 const detail=doc.getElementById('activity-run-detail')
 assert.equal(detail.hidden,false)
 const close=()=>[...detail.querySelectorAll('button')].find(node=>activityText(node)==='Cerrar detalle')
 return {root,doc,opener,detail,close,attempts:()=>attempts,async removeOpener(){
  history.runs=[]
  await context.activity()
  assert.equal(opener.isConnected,false)
 }}
}

test('focusById focuses the current node for a stable ID without scrolling',t=>{
 const {element,doc}=activityFixture(t)
 assert.equal(typeof consoleDom.focusById,'function','Missing reusable focus helper')
 const original=element('session:three','button')
 original.focus()
 original.remove()
 const replacement=element('session:three','button')
 consoleDom.focusById(original.id)
 assert.equal(doc.activeElement===replacement,true,'The replacement did not receive focus')
 assert.equal(replacement.focusOptions?.preventScroll,true)
})

test('opening an execution focuses its detail heading',async t=>{
 const {doc,detail}=await executionFixture(t)
 const heading=detail.querySelector('h2')
 assert.equal(heading?.textContent,'Detalle de ejecución')
 assert.equal(doc.activeElement===heading,true,'The detail heading did not receive focus')
})

for(const fails of [false,true]){
 test('closing '+(fails?'after retry fails':'a successful detail')+' restores the opener',async t=>{
  const {doc,detail,opener,close,attempts}=await executionFixture(t,{fails})
  if(fails){
   const retry=[...detail.querySelectorAll('button')].find(node=>activityText(node)==='Reintentar')
   assert.ok(retry,'The failed detail has no retry button')
   await retry.click()
   assert.equal(attempts(),2)
  }
  const button=close()
  assert.ok(button,'The detail has no close button')
  button.focus()
  await button.click()
  assert.equal(detail.hidden,true)
  assert.equal(doc.activeElement===opener,true,'Closing the detail did not return focus to Ver ejecución')
 })
}

test('closing falls back to the section heading if the opener was removed',async t=>{
 const {root,doc,close,removeOpener}=await executionFixture(t)
 await removeOpener()
 const button=close()
 button.focus()
 await button.click()
 assert.equal(doc.activeElement===root.querySelector('h2'),true,'The activity heading did not receive focus')
})

const portfolioRead='2026-12-11T09:17:23Z'

async function footerFixture(t,{responses:extra={},statuses={}}={}){
 const written=[]
 const {doc,element}=activityFixture(t)
 const html=readFileSync(new URL('../skills/plugin-panel/assets/control-center.html',import.meta.url),'utf8')
 for(const [,id] of html.matchAll(/\sid="([^"]+)"/g)){
  if(!doc.getElementById(id))element(id)
 }
 const links=new Map(['overview','plans','activity','integrations','catalog','sessions'].map(view=>{
  const link=doc.createElement('button');link.dataset.view=view;doc.body.append(link);return [view,link]
 }))
 doc.querySelectorAll=selector=>new FakeNodeList(selector==='[data-view]'?[...links.values()]:selector==='dialog.dialog'?[...html.matchAll(/<dialog id="([^"]+)" class="dialog/g)].map(([,id])=>doc.getElementById(id)):[])
 const brand=doc.createElement('a')
 doc.querySelector=selector=>selector==='.brand'?brand:null
 const globals={matchMedia:()=>({matches:false}),addEventListener(){},
  location:{pathname:'/',hash:'#workspace=fixture&view=overview'},history:{replaceState:(...args)=>written.push(args)}}
 for(const [name,value] of Object.entries(globals)){
  const previous=Object.getOwnPropertyDescriptor(globalThis,name)
  Object.defineProperty(globalThis,name,{value,configurable:true})
  t.after(()=>previous?Object.defineProperty(globalThis,name,previous):delete globalThis[name])
 }
 t.mock.timers.enable({apis:['setTimeout','Date'],now:Date.parse('2026-12-11T12:53:40Z')})
 const portfolio={status:'ok',complete:true,iniciativas:[],observed_at:portfolioRead}
 const responses={plans:portfolio,sessions:{sessions:[]},runtimes:{runtimes:[]},
  'native-sessions/cached':{status:'ok',complete:true,sessions:[]},
  integrations:{},catalog:{status:'ok'},activity:{status:'ok'},...extra}
 const unexpected=[]
 t.mock.method(globalThis,'fetch',async path=>{
  if(path==='/api/workspaces')return new Response(JSON.stringify({workspaces:[{id:'fixture',name:'Proyecto de prueba'}]}))
  const source=path.match(/^\/api\/workspaces\/fixture\/(.+)$/)?.[1]
  if(!Object.hasOwn(responses,source))unexpected.push(path)
  return new Response(JSON.stringify(responses[source]??{error:'unexpected_fixture_request'}),
   {status:statuses[source]??(Object.hasOwn(responses,source)?200:500)})
 })
 t.after(()=>assert.deepEqual(unexpected,[],'Unexpected fixture request'))
 await import('../skills/plugin-panel/assets/control-center.js?footer='+encodeURIComponent(t.name))
 assert.equal(doc.getElementById('auth-gate').hidden,true,'The console did not boot')
 const footer=()=>doc.getElementById('last-observed').textContent
 return {footer,doc,written,links,async navigate(view){
  await links.get(view).click()
  assert.equal(links.get(view).getAttribute('aria-current'),'page')
  assert.equal(doc.getElementById('toast').hidden!==false,true,'A fixture navigation failed')
 }}
}

function portfolioTime(){
 return new Intl.DateTimeFormat('es',{hour:'2-digit',minute:'2-digit'}).format(new Date(portfolioRead))
}

for(const view of ['overview','plans']){
 test(view+' labels the time of the portfolio read',async t=>{
  const {footer,navigate}=await footerFixture(t)
  if(view==='plans')await navigate(view)
  assert.match(footer(),new RegExp('^Cartera leída a las '+portfolioTime()+'(?::23)?$'))
 })
}

for(const view of ['activity','integrations','catalog']){
 test(view+' does not keep the time from Plans',async t=>{
  const {footer,navigate}=await footerFixture(t)
  await navigate('plans')
  const before=footer()
  assert.ok(before.includes(portfolioTime()),'Plans did not show the fixture portfolio time')
  await navigate(view)
  assert.ok(!footer().includes(portfolioTime())&&!footer().includes('Cartera leída'),footer())
 })
}

const planId='a'.repeat(16)
const resolvedRow={task:'T-03',from:'borrador',to:'en-progreso',role:'implementer',runtime:'codex',source:'usage-meter',
 observed_at:Date.parse('2026-12-11T12:53:00Z')/1000,plan:planId,plan_estado:'resuelto',plan_id:planId,
 iniciativa:'2026-12-01-alpha',titulo:'Primera tarea'}
const planReplies=(task={status:'ok',complete:true,tarea:{id:'T-03',titulo:'Primera tarea',estado_tarea:'borrador',criterios:[],gaps:[]}})=>({
 activity:{status:'ok',task_transitions_status:'ok',task_transitions:[resolvedRow]},
 ['plans/'+planId]:{status:'ok',complete:true,id:planId,slug:'2026-12-01-alpha',vocabulario:[],issues:[],tareas:[],observed_at:'2026-12-11T12:53:00Z'},
 ['plans/'+planId+'/tasks/T-03']:task,
 ['plans/'+planId+'/tasks/T-03/comments']:{comments:[],revision:0}})

async function openFromTransition(t,options){
 const fixture=await footerFixture(t,options)
 await fixture.navigate('activity')
 const body=fixture.doc.getElementById('activity-content')
 const open=activityNodes(body).find(node=>node.tagName==='BUTTON'&&activityText(node)==='Ver tarea')
 return {...fixture,open,body}
}

test('the real navigation from Ver tarea writes only the workspace, the view and a 16-hex plan to the address',async t=>{
 const {open,written}=await openFromTransition(t,{responses:planReplies()})
 assert.ok(open,'the transition offers Ver tarea')
 written.length=0
 await open.click()
 assert.ok(written.length>0,'the real navigation updates the address')
 for(const [,,address] of written){
  const fragment=new URLSearchParams(address.slice(address.indexOf('#')+1))
  assert.deepEqual([...fragment.keys()].sort(),['plan','view','workspace'])
  assert.match(fragment.get('plan'),/^[a-f0-9]{16}$/)
  assert.ok(!/Primera|alpha|T-03|token/i.test(address),address)
 }
})

test('a transition whose task title is gone does not offer Ver tarea',async t=>{
 const notices=[]
 const {root,context}=transitionsFixture(t,[{...resolvedRow,titulo:null}],{notices})
 await context.activity()
 const text=activityText(root.querySelector('[data-task-transitions]'))
 assert.ok(text.includes('2026-12-01-alpha'))
 assert.ok(!text.includes('Ver tarea'))
})

test('a task that no longer exists shows an error in the dialog instead of staying on loading',async t=>{
 const replies=planReplies()
 const {open,doc}=await openFromTransition(t,{responses:replies,statuses:{['plans/'+planId+'/tasks/T-03']:404}})
 await open.click()
 const title=doc.getElementById('task-title').textContent
 assert.ok(!/Leyendo la tarea/.test(title),title)
 assert.ok(!activityText(doc.getElementById('task-content')).includes('Leyendo la tarea'))
 assert.ok(activityText(doc.getElementById('task-content')).length>0,'the dialog explains the failure')
})

const managed=(id,title,status='idle',updated='2026-12-11T12:50:00Z')=>({id,title,runtime:'codex',status,updated_at:updated,native_id:'native-'+id})
const detail=session=>({...session,messages:[],events:[],pending:[],capabilities:{},can_resume:false,can_disconnect:false})
const external=count=>Array.from({length:count},(_,index)=>({id:'ext-'+index,runtime:'claude-code',title:'Externa '+index,
 updated_at:1700000000+index,created_at:1700000000,source:'native',read_only:true,status:'unconfirmed'}))

async function sessionsFixture(t,{own=[managed('s1','Portal'),managed('s2','Facturas'),managed('s3','Informes')],outside=external(0),complete=true}={}){
 const inventory={status:complete?'ok':'partial',complete,sessions:outside,providers:[{runtime:'codex',status:'ok',complete,observed_at:1700000000}],freshness:{state:'current'}}
 const responses={sessions:{sessions:own},'native-sessions':inventory,'native-sessions/cached':inventory,
  ...Object.fromEntries(own.map(session=>['sessions/'+session.id,detail(session)]))}
 const fixture=await footerFixture(t,{responses})
 return {...fixture,own,inventory,text:id=>activityText(fixture.doc.getElementById(id)),
  count:()=>fixture.doc.getElementById('nav-sessions-count').textContent}
}

test('Sessions shows the same lower-bound count as Home when the inventory is partial',async t=>{
 const fixture=await sessionsFixture(t,{outside:external(0),complete:false})
 const home=fixture.count()
 await fixture.navigate('sessions')
 assert.equal(home,'≥ 3')
 assert.equal(fixture.count(),home)
})

test('the Sessions navigation takes its count from the shared label function',()=>{
 const source=readFileSync(new URL('../skills/plugin-panel/assets/console-sessions.js',import.meta.url),'utf8')
 assert.match(source,/sessionCountLabel\(/)
 assert.ok(!/observedSessionCount\(/.test(source.replace(/import[^\n]*\n/,'')),'Sessions computes its own count')
})

test('the two Sessions blocks carry the plain titles',async t=>{
 const html=readFileSync(new URL('../skills/plugin-panel/assets/control-center.html',import.meta.url),'utf8')
 assert.ok(html.includes('Conversaciones que puedes continuar aquí'))
 assert.ok(!html.includes('<h2>Conversaciones</h2>'))
 const fixture=await sessionsFixture(t,{outside:external(1)})
 await fixture.navigate('sessions')
 assert.ok(fixture.text('native-session-inventory').includes('Encontradas en otras aplicaciones · solo consulta'))
 assert.ok(!fixture.text('native-session-inventory').includes('Sesiones externas del proyecto'))
})

async function filterSessions(fixture,text){
 const search=fixture.doc.getElementById('session-search')
 search.value=text
 for(const listener of search.listeners.get('input')||[])await listener({currentTarget:search})
 return search
}

test('a filter that matches nothing says so, offers Quitar filtro and does not invite a new session',async t=>{
 const fixture=await sessionsFixture(t)
 await fixture.navigate('sessions')
 await filterSessions(fixture,'zzz')
 const list=fixture.text('session-list')
 assert.ok(list.includes('No hay conversaciones con ese título'))
 assert.ok(!/Abre una sesión|Un hilo para cada objetivo/.test(list))
 assert.ok(activityNodes(fixture.doc.getElementById('session-list')).some(node=>node.tagName==='BUTTON'&&activityText(node)==='Quitar filtro'))
})

test('Quitar filtro empties the search, brings the conversations back and focuses the search field',async t=>{
 const fixture=await sessionsFixture(t)
 await fixture.navigate('sessions')
 const search=await filterSessions(fixture,'zzz')
 const clear=activityNodes(fixture.doc.getElementById('session-list')).find(node=>node.tagName==='BUTTON'&&activityText(node)==='Quitar filtro')
 await clear.click()
 assert.equal(search.value,'')
 const list=fixture.text('session-list')
 assert.ok(['Portal','Facturas','Informes'].every(title=>list.includes(title)))
 assert.equal(fixture.doc.activeElement,search)
})

test('the own conversations come before the external ones in the page and in the tab order',()=>{
 const html=readFileSync(new URL('../skills/plugin-panel/assets/control-center.html',import.meta.url),'utf8')
 const own=html.indexOf('id="session-list"'),outside=html.indexOf('id="native-session-inventory"')
 assert.ok(own>0&&outside>0&&own<outside,'the external inventory still precedes the own conversations')
 assert.ok(!/tabindex="[1-9]/.test(html),'a positive tabindex would override the document order')
})

test('with thirty external sessions their identifiers are folded under Datos técnicos',async t=>{
 const fixture=await sessionsFixture(t,{outside:external(30)})
 await fixture.navigate('sessions')
 const root=fixture.doc.getElementById('native-session-inventory')
 const folded=activityNodes(root).filter(node=>node.tagName==='DETAILS')
 assert.equal(folded.length,30)
 assert.ok(folded.every(node=>activityNodes(node).some(child=>child.tagName==='SUMMARY'&&child.textContent==='Datos técnicos')))
 const outside=(node,inside=false)=>node.tagName==='CODE'&&!inside
  ||(node.children||[]).some(child=>outside(child,inside||node.tagName==='DETAILS'))
 assert.equal(outside(root),false,'an identifier is visible outside Datos técnicos')
 assert.ok(folded.every(node=>/ext-\d+/.test(activityText(node))))
})

const rowOf=(fixture,id)=>fixture.doc.getElementById('session-row-'+id)

async function pollOnce(t,fixture){
 t.mock.timers.tick(2000)
 for(let turn=0;turn<20;turn++)await new Promise(done=>setImmediate(done))
}

test('the chosen conversation is the only one marked current and every row has a full accessible name',async t=>{
 const fixture=await sessionsFixture(t)
 await fixture.navigate('sessions')
 const rows=fixture.own.map(session=>rowOf(fixture,session.id))
 assert.ok(rows.every(Boolean),'every conversation row has a stable id')
 assert.deepEqual(rows.map(row=>row.getAttribute('aria-current')),['true',null,null])
 assert.match(rows[1].getAttribute('aria-label'),/^Facturas · Codex · Disponible · hace /)
})

test('a poll that keeps the same conversations leaves the focus on the third one without scrolling',async t=>{
 const fixture=await sessionsFixture(t)
 await fixture.navigate('sessions')
 rowOf(fixture,'s3').focus({preventScroll:true})
 for(const session of fixture.own)session.updated_at='2026-12-11T12:52:00Z'
 await pollOnce(t,fixture)
 const third=rowOf(fixture,'s3')
 assert.ok(third,'the third conversation is still rendered')
 assert.equal(fixture.doc.activeElement,third)
 assert.equal(third.focusOptions?.preventScroll,true)
})

test('the focus follows the conversation by id when the poll reorders the list',async t=>{
 const fixture=await sessionsFixture(t)
 await fixture.navigate('sessions')
 rowOf(fixture,'s3').focus({preventScroll:true})
 fixture.own.reverse()
 await pollOnce(t,fixture)
 assert.equal(fixture.doc.activeElement,rowOf(fixture,'s3'))
})

test('the focus falls back to the activity heading when the focused run disappears',async t=>{
 const {root,doc}=activityFixture(t)
 const run={key16:'0123456789abcdef',runtime:'codex',role:'implementer',scope:'subagent',estado:'en_curso'}
 const history={status:'ok',runs:[run]}
 const context=createContext({state:{epoch:1,view:'activity'},Stale:class extends Error{},notice(){},safe:fn=>fn,
  api:async key=>key==='activity'?history:{sessions:[]}})
 await context.activity()
 root.querySelector('button[data-run="'+run.key16+'"]').focus()
 history.runs=[]
 await context.activity()
 assert.equal(doc.activeElement,doc.getElementById('activity-runs-heading'))
})

const detailsOf=fixture=>activityNodes(fixture.doc.getElementById('native-session-inventory')).filter(node=>node.tagName==='DETAILS')
const activityLink=fixture=>fixture.doc.getElementById('native-activity-link')

test('a poll that only renews the provider observation time leaves the external block, its open details and the focus alone',async t=>{
 const fixture=await sessionsFixture(t,{outside:external(2)})
 await fixture.navigate('sessions')
 const [first]=detailsOf(fixture);first.open=true
 const link=activityLink(fixture);assert.ok(link,'the link to captured activity has a stable id')
 link.focus()
 fixture.inventory.providers[0].observed_at+=60
 await pollOnce(t,fixture)
 assert.equal(detailsOf(fixture)[0],first,'the block was rebuilt for a renewed observation time')
 assert.equal(first.open,true)
 assert.equal(fixture.doc.activeElement,link)
})

test('when the external block really changes the open details and the focus survive by id',async t=>{
 const fixture=await sessionsFixture(t,{outside:external(2)})
 await fixture.navigate('sessions')
 detailsOf(fixture)[0].open=true
 activityLink(fixture).focus()
 fixture.inventory.sessions.push({...external(3)[2]})
 await pollOnce(t,fixture)
 const folded=detailsOf(fixture)
 assert.equal(folded.length,3)
 assert.deepEqual(folded.map(node=>node.open===true),[true,false,false])
 assert.equal(fixture.doc.activeElement,activityLink(fixture))
})

test('the focus returns to the search field when the focused conversation disappears with an empty list',async t=>{
 const fixture=await sessionsFixture(t)
 await fixture.navigate('sessions')
 rowOf(fixture,'s3').focus({preventScroll:true})
 fixture.own.length=0
 await pollOnce(t,fixture)
 assert.equal(fixture.doc.activeElement,fixture.doc.getElementById('session-search'))
})

test('the focus returns to the search field when a filter hides the focused conversation',async t=>{
 const fixture=await sessionsFixture(t)
 await fixture.navigate('sessions')
 rowOf(fixture,'s3').focus({preventScroll:true})
 const search=await filterSessions(fixture,'zzz')
 assert.equal(fixture.doc.activeElement,search)
})

test('an external subagent names its parent in plain words and keeps the native id under Datos técnicos',async t=>{
 const child={...external(1)[0],id:'ext-child',title:'Hija',parent_id:'native-parent-77'}
 const fixture=await sessionsFixture(t,{outside:[child]})
 await fixture.navigate('sessions')
 const card=activityNodes(fixture.doc.getElementById('native-session-inventory')).find(node=>node.className==='native-session-card')
 const visible=node=>node.tagName==='DETAILS'?'':[node.textContent||'',...(node.children||[]).map(visible)].join(' ')
 assert.ok(visible(card).includes('Subagente de otra conversación'))
 assert.ok(!visible(card).includes('native-parent-77'))
 assert.ok(activityText(detailsOf(fixture)[0]).includes('native-parent-77'))
})

test('an external subagent whose parent is listed shows the parent title',async t=>{
 const parent={...external(1)[0],id:'native-parent-77',title:'Madre del trabajo'}
 const child={...external(2)[1],id:'ext-child',title:'Hija',parent_id:'native-parent-77'}
 const fixture=await sessionsFixture(t,{outside:[parent,child]})
 await fixture.navigate('sessions')
 assert.ok(fixture.text('native-session-inventory').includes('Subagente de Madre del trabajo'))
})

test('the external block label matches its title and its empty text points up, not down',()=>{
 const html=readFileSync(new URL('../skills/plugin-panel/assets/control-center.html',import.meta.url),'utf8')
 assert.match(html,/<div id="native-session-inventory" aria-label="Encontradas en otras aplicaciones · solo consulta">/)
 const source=readFileSync(new URL('../skills/plugin-panel/assets/console-sessions.js',import.meta.url),'utf8')
 assert.ok(!source.includes('siguen debajo'))
})

const bound={id:'tracker',purpose:'task-tracking',adapter:{kind:'skill',name:'jira-sync',origin:'bundle'},events:['task.started'],capabilities:['task.read']}
const integrationReply=(estado,extra={})=>({integrations:{status:'declared',bindings:[],diagnostics:[]},memory_services:[],source:'project_declarations',
 execution:'not_run',estado:{estado,archivo:'.claude/integrations.json',valida:estado!=='ilegible',conexion:'sin_comprobar'},...extra})

async function integrationsFixture(t,reply){
 const fixture=await footerFixture(t,{responses:{integrations:reply,runtimes:{runtimes:[]}}})
 await fixture.navigate('integrations')
 const root=fixture.doc.getElementById('integrations-content')
 const buttons=()=>activityNodes(root).filter(node=>node.tagName==='BUTTON')
 return {...fixture,root,text:()=>activityText(root),buttons,
  find:label=>buttons().find(node=>activityText(node)===label)}
}

for(const [estado,label] of [['sin_servicios','Sin servicios declarados'],['desactivados','Servicios desactivados']]){
 test('Integrations says «'+label+'» when the state is '+estado+'',async t=>{
  const view=await integrationsFixture(t,integrationReply(estado,{estado:{estado,archivo:null,valida:null,conexion:'sin_comprobar'}}))
  assert.ok(view.text().includes(label))
  assert.ok(!view.text().includes('Configuración ilegible'))
 })
}

test('an unreadable configuration names its relative file, offers Reintentar lectura and no invitation to connect',async t=>{
 const view=await integrationsFixture(t,integrationReply('ilegible',{integrations:{status:'invalid',bindings:[],diagnostics:[{code:'invalid_json'}]}}))
 assert.ok(view.text().includes('Configuración ilegible · revisa .claude/integrations.json'))
 assert.ok(view.find('Reintentar lectura'))
 assert.ok(!view.find('Preparar configuración en una conversación'))
 assert.ok(!/Puedes conectar|Elige las herramientas/.test(view.text()))
})

test('Reintentar lectura asks the server again',async t=>{
 const view=await integrationsFixture(t,integrationReply('ilegible',{integrations:{status:'invalid',bindings:[],diagnostics:[]}}))
 let reads=0
 const real=globalThis.fetch
 globalThis.fetch=async(path,...rest)=>{if(String(path).endsWith('/integrations'))reads++;return real(path,...rest)}
 t.after(()=>{globalThis.fetch=real})
 await view.find('Reintentar lectura').click()
 assert.equal(reads,1)
})

test('a task.read binding is described in plain words, titled and offers a reviewable draft',async t=>{
 const view=await integrationsFixture(t,integrationReply('configurados',{integrations:{status:'declared',bindings:[bound],diagnostics:[]}}))
 const text=view.text()
 assert.ok(text.includes('Entornos y servicios configurados'))
 assert.ok(text.includes('Declarado en el proyecto · conexión sin comprobar'))
 assert.ok(text.includes('Permite solicitar lectura de tareas'))
 assert.ok(view.find('Preparar configuración en una conversación'))
 assert.ok(!/puerto común|\bcore\b/i.test(text))
})

test('the help «¿Qué se ha comprobado?» names the file, the validity, the next step and that no connection was tried',async t=>{
 const view=await integrationsFixture(t,integrationReply('configurados',{integrations:{status:'declared',bindings:[bound],diagnostics:[]}}))
 await view.find('¿Qué se ha comprobado?').click()
 const text=view.text()
 assert.ok(text.includes('.claude/integrations.json'))
 assert.match(text,/declaración es válida/i)
 assert.match(text,/Siguiente paso/)
 assert.match(text,/No se ha probado la conexión/)
 assert.ok(!/[A-Za-z]:\\|\/Users\//.test(text))
})

const readLabels=fixture=>activityNodes(fixture.doc.getElementById('native-session-inventory')).filter(node=>/^Leído: /.test(node.textContent||'')).map(node=>node.textContent)

test('with the same block the Leído time follows the provider of the current poll and does not freeze',async t=>{
 const fixture=await sessionsFixture(t,{outside:external(1)})
 await fixture.navigate('sessions')
 const before=readLabels(fixture)
 assert.equal(before.length,1)
 fixture.inventory.providers[0].observed_at+=3600
 await pollOnce(t,fixture)
 const after=readLabels(fixture)
 assert.equal(after.length,1)
 assert.notEqual(after[0],before[0])
 fixture.inventory.providers[0].observed_at+=3600
 await pollOnce(t,fixture)
 assert.notEqual(readLabels(fixture)[0],after[0])
})

test('the Datos técnicos summary carries the stable id and keeps the focus when the block really changes',async t=>{
 const fixture=await sessionsFixture(t,{outside:external(2)})
 await fixture.navigate('sessions')
 const summary=activityNodes(fixture.doc.getElementById('native-session-inventory')).find(node=>node.tagName==='SUMMARY')
 assert.ok(summary.id,'the focusable summary has an id')
 summary.focus()
 const focusedId=summary.id
 fixture.inventory.sessions.push({...external(3)[2]})
 await pollOnce(t,fixture)
 const active=fixture.doc.activeElement
 assert.equal(active.id,focusedId)
 assert.equal(active.tagName,'SUMMARY')
 assert.ok(fixture.doc.getElementById('native-session-inventory').contains(active),'the focus is on a node that is still in the page')
})

test('the fake DOM returns a NodeList without array methods, as a browser does',async t=>{
 const {root}=activityFixture(t)
 const list=root.querySelectorAll('button')
 assert.equal(typeof list.forEach,'function')
 assert.equal(typeof list.item,'function')
 assert.equal(list.filter,undefined)
 assert.equal(list.map,undefined)
 assert.deepEqual([...list],[])
})

const settleEvents=()=>new Promise(done=>setImmediate(done))
const startGoals=[['Continuar una conversación','sessions'],['Comprobar una operación','activity'],['Buscar una decisión','memory'],
 ['Ver servicios configurados','integrations'],['Encontrar un procedimiento','catalog']]
const memoryReply={status:'ok',complete:true,entradas:[],issues:[],bandeja:{},journal:{},observed_at:'2026-12-11T12:53:00Z',freshness:{state:'current',age_seconds:1}}

async function helpFixture(t){
 const fixture=await footerFixture(t,{responses:{memory:memoryReply,'native-sessions':{status:'ok',complete:true,sessions:[],providers:[]}}})
 const helpButton=fixture.doc.getElementById('help-button')
 helpButton.focus()
 await helpButton.click()
 const dialog=fixture.doc.getElementById('help-dialog')
 const goals=()=>activityNodes(fixture.doc.getElementById('help-goals')).filter(node=>node.tagName==='LI')
 return {...fixture,helpButton,dialog,goals}
}

test('Cómo empezar offers the five goals in order, each with an example and Ir a la sección',async t=>{
 const {dialog,goals}=await helpFixture(t)
 assert.equal(dialog.open,true)
 const items=goals()
 assert.equal(items.length,5)
 for(const [index,[title]] of startGoals.entries()){
  const text=activityText(items[index])
  assert.ok(text.startsWith(title),text)
  assert.ok(text.replace(title,'').replace('Ir a la sección','').trim().length>10,'the goal has an example')
  assert.ok(activityNodes(items[index]).some(node=>node.tagName==='BUTTON'&&activityText(node)==='Ir a la sección'))
 }
})

test('Ir a la sección navigates, closes the dialog and writes only the workspace and the view to the address',async t=>{
 const {dialog,goals,written,doc}=await helpFixture(t)
 written.length=0
 const go=activityNodes(goals()[2]).find(node=>node.tagName==='BUTTON')
 await go.click()
 assert.equal(dialog.open,false)
 const address=written.at(-1)[2]
 const fragment=new URLSearchParams(address.slice(address.indexOf('#')+1))
 assert.equal(fragment.get('view'),'memory')
 assert.deepEqual([...fragment.keys()].sort(),['view','workspace'])
 assert.equal(doc.getElementById('view-memory').hidden,false)
})

test('Escape closes Cómo empezar without navigating and returns the focus to the help button',async t=>{
 const {dialog,written,doc,helpButton}=await helpFixture(t)
 written.length=0
 dialog.close()
 await settleEvents()
 assert.equal(dialog.open,false)
 assert.deepEqual(written,[])
 assert.equal(doc.activeElement,helpButton)
})

test('the help dialog is titled Cómo empezar',()=>{
 const html=readFileSync(new URL('../skills/plugin-panel/assets/control-center.html',import.meta.url),'utf8')
 assert.match(html,/<dialog id="help-dialog"[^>]*>.*<h2[^>]*>Cómo empezar<\/h2>/s)
})

test('after Ir a la sección the focus stays on the page and the late close event does not pull it back to the help button',async t=>{
 const {goals,doc,helpButton}=await helpFixture(t)
 await activityNodes(goals()[2]).find(node=>node.tagName==='BUTTON').click()
 await settleEvents()
 assert.notEqual(doc.activeElement,helpButton)
 assert.equal(doc.activeElement,doc.getElementById('main'))
})

test('choosing a section in the command palette leaves the focus on the page, not on the palette button',async t=>{
 const fixture=await footerFixture(t)
 const trigger=fixture.doc.getElementById('palette-trigger')
 trigger.focus()
 await trigger.click()
 const item=activityNodes(fixture.doc.getElementById('palette-results')).find(node=>node.tagName==='BUTTON'&&activityText(node)==='Planes y tareas')
 assert.ok(item,'the palette offers the section')
 await item.click()
 await settleEvents()
 assert.notEqual(fixture.doc.activeElement,trigger)
 assert.equal(fixture.doc.activeElement,fixture.doc.getElementById('main'))
})

test('Preparar configuración opens a reviewable draft in the session dialog and sends nothing',async t=>{
 const view=await integrationsFixture(t,integrationReply('configurados',{integrations:{status:'declared',bindings:[bound],diagnostics:[]}}))
 const sent=[]
 const real=globalThis.fetch
 globalThis.fetch=async(path,options={})=>{if((options.method||'GET')!=='GET')sent.push([options.method,String(path)]);return real(path,options)}
 t.after(()=>{globalThis.fetch=real})
 await view.find('Preparar configuración en una conversación').click()
 assert.equal(view.doc.getElementById('session-dialog').open,true)
 assert.equal(view.doc.getElementById('session-name').value,'Preparar configuración')
 assert.deepEqual(sent,[])
})

test('the shell owns the observation footer DOM access',()=>{
 const entries=['control-center.js','console-plans.js','console-context.js']
 const owners=entries.flatMap(file=>{
  const source=readFileSync(new URL('../skills/plugin-panel/assets/'+file,import.meta.url),'utf8')
  return Array.from(source.matchAll(/['"`]#?last-observed['"`]/g),()=>file)
 })
 assert.deepEqual(owners,['control-center.js'],'All views must publish through the same footer writer')
})
