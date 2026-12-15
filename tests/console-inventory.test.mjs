import {test} from 'node:test'
import assert from 'node:assert/strict'
import {observedSessionCount,externalSessions} from '../skills/plugin-panel/assets/console-dom.js'

test('unknown provider plus empty known provider is not a confirmed zero',()=>{
 assert.equal(observedSessionCount({status:'partial',complete:false,sessions:[],providers:[{runtime:'codex',status:'ok'},{runtime:'claude-code',status:'unavailable'}]},[]),null)
})
test('complete empty inventory is zero and observed metadata is a lower bound',()=>{
 assert.equal(observedSessionCount({status:'ok',complete:true,sessions:[]},[]),0)
 assert.equal(observedSessionCount({status:'partial',complete:false,sessions:[{id:'one',runtime:'claude-code'}]},[]),1)
})
test('managed and external entries deduplicate by runtime and native identity',()=>{
 const managed=[{runtime:'codex',native_id:'one'}]
 const inventory={status:'ok',complete:true,sessions:[{runtime:'codex',id:'one'},{runtime:'claude-code',id:'one'}]}
 assert.equal(externalSessions(inventory,managed).length,1)
 assert.equal(observedSessionCount(inventory,managed),2)
})

test('a failed refresh cannot turn a stale empty inventory into confirmed zero',()=>{
 assert.equal(observedSessionCount({status:'ok',complete:true,sessions:[],freshness:{state:'refresh_failed'}},[]),null)
})

// --- Capacidades: tres grupos, filtros combinados, conflictos y catálogo ilegible -------------------------
import {createContext} from '../skills/plugin-panel/assets/console-context.js'
import {FakeNodeList} from './fake-nodelist.mjs'

function catalogFixture(t,value){
 class Element {
  children=[];dataset={};style={};textContent='';parentNode=null;attributes=new Map();listeners=new Map();value='';className=''
  constructor(tag){this.tagName=tag.toUpperCase()}
  append(...kids){for(const kid of kids){if(kid.parentNode)kid.parentNode.children.splice(kid.parentNode.children.indexOf(kid),1);kid.parentNode=this;this.children.push(kid)}}
  replaceChildren(...kids){for(const kid of this.children)kid.parentNode=null;this.children=[];this.append(...kids)}
  remove(){const parent=this.parentNode;if(parent)parent.children.splice(parent.children.indexOf(this),1);this.parentNode=null}
  contains(node){return this===node||this.children.some(kid=>kid.contains?.(node))}
  querySelectorAll(selector){return new FakeNodeList(all(this).slice(1).filter(node=>selector.startsWith('#')?node.id===selector.slice(1):node.tagName===selector.toUpperCase()))}
  querySelector(selector){return this.querySelectorAll(selector)[0]??null}
  setAttribute(name,v){this.attributes.set(name,String(v))}
  getAttribute(name){return this.attributes.get(name)??null}
  addEventListener(type,listener){if(!this.listeners.has(type))this.listeners.set(type,[]);this.listeners.get(type).push(listener)}
  async fire(type){for(const listener of this.listeners.get(type)||[])await listener({currentTarget:this})}
  click(){return this.fire('click')}
  focus(){doc.activeElement=this}
 }
 const all=node=>[node,...(node.children||[]).flatMap(all)]
 const doc={body:new Element('body'),createElement:tag=>new Element(tag),createElementNS:(_,tag)=>new Element(tag),
  createTextNode:text=>({textContent:text,children:[]}),getElementById:id=>doc.body.querySelector('#'+id)}
 doc.activeElement=doc.body
 for(const id of ['overview-content','activity-content','memory-content','integrations-content','catalog-content','catalog-search','memory-search','memory-search-form']){const node=new Element(id==='catalog-search'?'input':'div');node.id=id;doc.body.append(node)}
 const previous=globalThis.document;globalThis.document=doc;t.after(()=>{globalThis.document=previous})
 let reads=0,current=value;const paths=[]
 const context=createContext({state:{epoch:1,view:'catalog'},notice(){},safe:fn=>fn,navigate(){},
  newSession:async(...args)=>{drafts.push(args)},api:async path=>{reads++;paths.push(path);return typeof current==='function'?current():current}})
 const drafts=[]
 const text=node=>all(node).map(kid=>kid.textContent).filter(Boolean).join(' ')
 const content=doc.getElementById('catalog-content')
 return {doc,context,drafts,content,paths,setValue:v=>{current=v},reads:()=>reads,all,text:()=>text(content),
  control:id=>doc.getElementById(id),
  async choose(id,v){const node=doc.getElementById(id);node.value=v;await node.fire('change')},
  async search(v){const node=doc.getElementById('catalog-search');node.value=v;await node.fire('input')},
  button:label=>all(content).find(node=>node.tagName==='BUTTON'&&text(node)===label),
  names:()=>all(content).filter(node=>node.tagName==='H3').map(node=>node.textContent)}
}

const inventory=()=>({status:'ok',complete:true,
 agents:[{name:'analyst',description:'Toma requisitos'}],skills:[{name:'tdd',description:'Rojo y verde'}],commands:[{name:'dev-cycle',description:'Ciclo'}],
 tools:['Read'],hooks:[{handler:'guard',event:'PostToolUse',runtime:'claude-code'}],
 extensions:{pieces:[
  {id:'p1',name:'my-agent',kind:'agent',scope:'project',runtime:'claude-code',source:'project/.claude/agents/my-agent.md',description:'Propio'},
  {id:'p2',name:'srv',kind:'mcp',scope:'project',runtime:'opencode',source:'project/opencode.json',description:'Servidor'}],
  conflicts:[]}})

test('Capacidades has its plain title and three groups with exact headings, and type labels do not use the connection style',async t=>{
 const view=catalogFixture(t,inventory())
 await view.context.catalog()
 const headings=view.all(view.content).filter(node=>node.tagName==='H2').map(node=>node.textContent)
 assert.deepEqual(headings.filter(text=>['Especialistas','Procedimientos y comandos','Herramientas y automatizaciones'].includes(text)),
  ['Especialistas','Procedimientos y comandos','Herramientas y automatizaciones'])
 assert.ok(headings.includes('Qué puedes usar en este proyecto'))
 const labels=view.all(view.content).filter(node=>['Agente','Skill','Comando','Hook declarado'].includes(node.textContent))
 assert.ok(labels.length>=4)
 assert.ok(labels.every(node=>!/badge|disconnected/.test(node.className)),'a type label reuses the connection badge')
})

const combos=[
 {scope:'project',runtime:'all',kind:'all',query:'',expect:['my-agent','srv']},
 {scope:'bundle',runtime:'all',kind:'agent',query:'',expect:['analyst']},
 {scope:'all',runtime:'opencode',kind:'all',query:'',expect:['srv']},
 {scope:'project',runtime:'claude-code',kind:'all',query:'my',expect:['my-agent']},
 {scope:'project',runtime:'opencode',kind:'agent',query:'',expect:[]},
]
for(const row of combos){
 test('filters scope='+row.scope+' runtime='+row.runtime+' kind='+row.kind+' query="'+row.query+'" keep only what meets all three',async t=>{
  const view=catalogFixture(t,inventory())
  await view.context.catalog()
  await view.choose('catalog-filter-scope',row.scope);await view.choose('catalog-filter-runtime',row.runtime);await view.choose('catalog-filter-kind',row.kind)
  await view.search(row.query)
  assert.deepEqual(view.names().filter(name=>['analyst','tdd','dev-cycle','Read','guard','my-agent','srv'].includes(name)).sort(),[...row.expect].sort())
 })
}

test('without matches Ninguna coincidencia appears and Quitar filtros restores everything',async t=>{
 const view=catalogFixture(t,inventory())
 await view.context.catalog()
 await view.search('zzz-no-existe')
 assert.ok(view.text().includes('Ninguna coincidencia'))
 assert.ok(!view.text().includes('No se pudo leer el catálogo'))
 await view.button('Quitar filtros').click()
 assert.equal(view.control('catalog-search').value,'')
 assert.ok(view.names().includes('analyst')&&view.names().includes('srv'))
})

test('a name conflict shows both origins with scope, environment and relative source next to the name',async t=>{
 const value=inventory()
 value.extensions.pieces.push({id:'p3',name:'tdd',kind:'skill',scope:'project',runtime:'claude-code',source:'project/.claude/skills/tdd/SKILL.md',description:'Mi tdd'})
 value.extensions.conflicts=[{runtime:'claude-code',kind:'invocable',name:'tdd',ids:['p3'],bundled_source:'skills/tdd/SKILL.md',
  procedencias:[{ambito:'bundle',entorno:'claude-code',fuente:'skills/tdd/SKILL.md'},{ambito:'project',entorno:'claude-code',fuente:'project/.claude/skills/tdd/SKILL.md'}]}]
 const view=catalogFixture(t,value)
 await view.context.catalog()
 const text=view.text()
 assert.ok(text.includes('Bundle · claude-code · skills/tdd/SKILL.md'))
 assert.ok(text.includes('Proyecto · claude-code · project/.claude/skills/tdd/SKILL.md'))
})

test('an unavailable catalog says it could not be read and offers Volver a consultar, unlike an empty filter',async t=>{
 const view=catalogFixture(t,{status:'unavailable',agents:[],skills:[],commands:[]})
 await view.context.catalog()
 assert.ok(view.text().includes('No se pudo leer el catálogo'))
 assert.ok(!view.text().includes('Ninguna coincidencia'))
 const before=view.reads()
 await view.button('Volver a consultar').click()
 assert.equal(view.reads(),before+1)
})

test('the skill action is named for preparing a message to use the procedure and only drafts it',async t=>{
 const view=catalogFixture(t,inventory())
 await view.context.catalog()
 const action=view.button('Preparar mensaje para usar este procedimiento')
 assert.ok(action)
 await action.click()
 assert.equal(view.drafts.length,1)
})

test('Volver a consultar asks the server to recompute instead of repeating the ordinary read',async t=>{
 const view=catalogFixture(t,{status:'unavailable',agents:[],skills:[],commands:[]})
 await view.context.catalog()
 assert.equal(view.paths.at(-1),'catalog')
 await view.button('Volver a consultar').click()
 assert.equal(view.paths.at(-1),'catalog/refresh')
})

test('every origin of the conflicts of a piece is shown, not only those of the first entry',async t=>{
 const value=inventory()
 value.extensions.pieces.push({id:'p3',name:'tdd',kind:'skill',scope:'project',runtime:'claude-code',source:'project/.claude/skills/tdd/SKILL.md',description:'Mi tdd'},
  {id:'p4',name:'tdd',kind:'command',scope:'project',runtime:'claude-code',source:'project/.claude/commands/tdd.md',description:'Mi comando'})
 const mine=[{ambito:'project',entorno:'claude-code',fuente:'project/.claude/skills/tdd/SKILL.md'},{ambito:'project',entorno:'claude-code',fuente:'project/.claude/commands/tdd.md'}]
 value.extensions.conflicts=[{name:'tdd',kind:'invocable',ids:['p3','p4'],procedencias:mine},
  {name:'tdd',kind:'invocable',ids:['p3','p4'],bundled_source:'skills/tdd/SKILL.md',procedencias:[{ambito:'bundle',entorno:'claude-code',fuente:'skills/tdd/SKILL.md'},...mine]}]
 const view=catalogFixture(t,value)
 await view.context.catalog()
 const text=view.text()
 assert.ok(text.includes('Bundle · claude-code · skills/tdd/SKILL.md'))
 assert.ok(text.includes('Proyecto · claude-code · project/.claude/commands/tdd.md'))
 assert.ok(text.includes('Proyecto · claude-code · project/.claude/skills/tdd/SKILL.md'))
})

test('a filter chosen in one project does not survive into the next one',async t=>{
 const view=catalogFixture(t,inventory())
 await view.context.catalog()
 await view.choose('catalog-filter-runtime','opencode')
 view.context.clear()
 const other=inventory();other.extensions.pieces=other.extensions.pieces.filter(piece=>piece.runtime!=='opencode')
 view.setValue(other)
 await view.context.catalog()
 assert.ok(view.names().includes('analyst'),'the new project shows its pieces, not an empty list')
 assert.equal(view.control('catalog-filter-runtime').value,'all')
})

test('Quitar filtros leaves the focus on the search field',async t=>{
 const view=catalogFixture(t,inventory())
 await view.context.catalog()
 await view.search('zzz-no-existe')
 await view.button('Quitar filtros').click()
 assert.equal(view.doc.activeElement,view.control('catalog-search'))
})

test('while a forced recompute runs after a failure the console shows loading, not the failure again',async t=>{
 const view=catalogFixture(t,{status:'unavailable',freshness:{state:'refreshing',after_failure:true},agents:[],skills:[],commands:[]})
 await view.context.catalog()
 assert.ok(view.text().includes('Volviendo a consultar'))
 assert.ok(!view.text().includes('No se pudo leer el catálogo'))
 assert.ok(!view.button('Volver a consultar'),'no second click while the read is running')
})
