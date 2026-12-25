import {$,el,icon,button,badge,provider,providers,busy,relative,time,empty,markdown,panel,externalSessions,sessionCountLabel,reconcileChildren,newMessageAnnouncements,focusById} from './console-dom.js'

// The size of a text and a way to scroll it with the keyboard, when it may not fit in its box.
function measure(text){
 const lines=text.split('\n').length,length=[...text].length
 return {long:lines>1||length>200,said:lines+(lines===1?' línea, ':' líneas, ')+length+' caracteres'}
}
function scrollable(text,name){
 const node=el('pre',text)
 if(measure(text).long){node.setAttribute('tabindex','0');node.setAttribute('role','region');node.setAttribute('aria-label',name)}
 return node
}
let nodeNumber=0
const nodeId=prefix=>prefix+'-'+(++nodeNumber)
// What the agent says about a request, a question or an option: always the whole text, with its line breaks.
function noteList(notes){
 const list=el('div',undefined,'request-notes')
 for(const note of notes||[])list.append(el('strong',note.name),el('pre',note.text,'request-text'))
 return list
}

export function createSessions(app){
 const state=app.state,drafts=new Map()
 let activeKey=null,current=null,seenMessages=null,truncatedNote=null,messageSignature='',requestSignature='',listSignature='',inventorySignature='',nativeInventory=null,observedNodes=[],refreshSequence=0,pendingSend=null
 function saveDraft(){if(activeKey)drafts.set(activeKey,$('chat-input').value)}
 function clear(){
  saveDraft();activeKey=null;current=null;seenMessages=null;$('chat-live').textContent='';messageSignature='';requestSignature='';listSignature='';pendingSend=null;refreshSequence++
  inventorySignature='';nativeInventory=null;$('native-session-inventory').replaceChildren()
  $('chat-input').value='';$('chat-messages').replaceChildren();$('chat-requests').replaceChildren();$('session-context').replaceChildren();$('session-tools').replaceChildren();$('session-list').replaceChildren()
  $('chat-title').textContent='Tu próxima conversación';$('chat-state').textContent='Elige una sesión de este proyecto.';$('chat-provider').textContent='SESIÓN'
  $('send-button').disabled=true;$('interrupt-button').disabled=true;$('resume-session').hidden=true
 }
 // The original of a request lives only in its card: whoever leaves the conversation leaves no copy of it on the page.
 function forget(){$('chat-requests').replaceChildren();requestSignature='';refreshSequence++}
 async function select(id){
  if(state.selectedSession!==id){saveDraft();state.selectedSession=id;current=null;seenMessages=null;$('chat-live').textContent='';messageSignature='';requestSignature='';pendingSend=null}
  const selected=state.workspace+':'+id
  if(activeKey!==selected){activeKey=selected;$('chat-input').value=drafts.get(selected)||'';$('chat-messages').replaceChildren();$('chat-requests').replaceChildren()}
  renderList(true);await snapshot()
 }
 function draft(text){$('chat-input').value=text||'';saveDraft();updateComposer()}
 function parentTitle(value,id){return (value.sessions||[]).find(s=>s.id===id)?.title}
 function activityOpen(root){return [...root.querySelectorAll('details')].filter(node=>node.open).map(node=>node.id)}
 function renderInventory(value){
  nativeInventory=value
  const query=$('session-search').value.trim().toLowerCase()
  const rows=externalSessions(value,state.sessions).filter(s=>s.title.toLowerCase().includes(query))
  // The providers renew their observation time on every query; only a real change rebuilds the block.
  const signature=JSON.stringify([rows,value.status,value.complete,(value.providers||[]).map(({observed_at,...rest})=>rest),value.freshness?.state,query])
  if(signature===inventorySignature){for(const [node,runtime] of observedNodes){const now=(value.providers||[]).find(p=>p.runtime===runtime);if(now?.observed_at)node.textContent='Leído: '+time(now.observed_at)}return}
  inventorySignature=signature;observedNodes=[]
  const root=$('native-session-inventory'),focusedId=root.contains(document.activeElement)?document.activeElement.id:null
  const openRows=new Set(activityOpen(root)),box=panel('Encontradas en otras aplicaciones · solo consulta','Conversaciones encontradas fuera de esta consola · Solo lectura')
  const body=el('div',undefined,'panel-body')
  body.append(el('p','Encontrada no significa conectada ni en ejecución. Para conversar o interrumpir estas sesiones, usa su aplicación nativa.','small-muted'))
  if(value.status==='calculating')body.append(el('p','Consultando el inventario nativo del proyecto…','small-muted'))
  else if(value.status==='unavailable'||value.freshness?.state==='refresh_failed')body.append(el('p','No se pudo actualizar el inventario. Una lectura fallida no significa que no existan sesiones.','notice warning'))
  const sources=el('div',undefined,'native-inventory-sources')
  for(const source of value.providers||[]){
   const name=providers[source.runtime]||source.runtime
   const label=source.status==='unsupported'?'sin descubrimiento externo':source.status==='ok'?'inventario leído':source.status==='partial'?'lectura parcial':'inventario no disponible'
   sources.append(el('span',name+' · '+label,'pill'))
   if(source.scope==='native_active_exact_cwd')sources.append(el('small','Claude: sesiones activas expuestas por su CLI; no es todo el histórico.','small-muted'))
   if(source.observed_at){const read=el('small','Leído: '+time(source.observed_at),'small-muted');observedNodes.push([read,source.runtime]);sources.append(read)}
   if(source.reason==='native_inventory_limit')sources.append(el('p','Se ha alcanzado el límite de 200 sesiones; el listado es parcial.','small-muted'))
  }
  body.append(sources)
  const grid=el('div',undefined,'native-session-grid')
  for(const row of rows){
   const card=el('article',undefined,'native-session-card')
   card.append(provider(row.runtime),el('h3',row.title),el('span','Estado no confirmado','pill'),
    el('p',row.updated_at?'Última actualización: '+time(row.updated_at):'Inicio: '+time(row.created_at),'small-muted'))
   if(row.role)card.append(el('p','Rol informado: '+row.role,'small-muted'))
   if(row.parent_id)card.append(el('p','Subagente de '+(parentTitle(value,row.parent_id)||'otra conversación'),'small-muted'))
   const technical=el('details',undefined,'native-technical');technical.id='native-details-'+row.id;technical.open=openRows.has(technical.id)
   const summary=el('summary','Datos técnicos');summary.id='native-technical-'+row.id   // the focusable node carries the stable id
   technical.append(summary,el('code',row.id))
   if(row.parent_id)technical.append(el('code','Conversación padre: '+row.parent_id))
   card.append(technical)
   grid.append(card)
  }
  if(rows.length)body.append(grid)
  else if(value.status!=='calculating'){
   const read=(value.providers||[]).some(p=>['ok','partial'].includes(p.status))&&value.status!=='unavailable'
   body.append(el('p',read?(query?'Ninguna sesión externa coincide con la búsqueda.':'No hay sesiones externas en esta lectura. Tus conversaciones siguen arriba.'):'No se dispone de un inventario externo confirmado. Revisa el estado de cada proveedor.','small-muted'))
  }
  const activityLink=button('Ver actividad capturada del proyecto',app.safe(()=>app.navigate('activity')),'quiet','activity');activityLink.id='native-activity-link'
  body.append(el('p','Codex: metadatos indexados, no archivados y del directorio exacto del proyecto. La consulta no carga turnos. Los subagentes solo aparecen si su runtime informa su identidad.','native-limits'),
   activityLink)
  box.append(body);root.replaceChildren(box)
  if(focusedId&&!focusById(focusedId))focusById('native-activity-link')
 }
 function renderList(force=false){
  const query=$('session-search').value.trim().toLowerCase()
  const sessions=state.sessions.filter(s=>s.title.toLowerCase().includes(query))
  const signature=JSON.stringify([sessions,state.selectedSession,query])
  if(!force&&signature===listSignature)return
  listSignature=signature;const root=$('session-list')
  const focused=document.activeElement?.id,keep=typeof focused==='string'&&focused.startsWith('session-row-')?focused:null   // focus is state: restored by id
  const restore=()=>{if(keep&&!focusById(keep))focusById('session-search')}
  if(!sessions.length&&query&&state.sessions.length){
   empty(root,'No hay conversaciones con ese título','Prueba con otra palabra o quita el filtro para ver todas.','search',
    [button('Quitar filtro',app.safe(()=>{$('session-search').value='';renderList(true);if(nativeInventory)renderInventory(nativeInventory);focusById('session-search',{preventScroll:false})}),'quiet','close')],true)
   restore();return
  }
  if(!sessions.length){empty(root,'Un hilo para cada objetivo.','Abre una sesión para conversar y ejecutar trabajo en este proyecto.','chat',[],true);restore();return}
  root.replaceChildren()
  for(const session of sessions){
   const row=el('button',undefined,'session-row'+(state.selectedSession===session.id?' selected':''))
   row.type='button';row.id='session-row-'+session.id;row.dataset.session=session.id
   if(state.selectedSession===session.id)row.setAttribute('aria-current','true')
   row.setAttribute('aria-label',[session.title,providers[session.runtime]||session.runtime,badge(session.status).textContent,relative(session.updated_at)].join(' · '))
   const top=el('span',undefined,'session-row-top');top.append(provider(session.runtime),el('strong',session.title))
   row.append(top,el('small',(badge(session.status).textContent)+' · '+relative(session.updated_at)))
   row.addEventListener('click',app.safe(()=>select(session.id)));root.append(row)
  }
  restore()
 }
 function updateComposer(){
  const available=current&&['idle','interrupted'].includes(current.status)
  $('send-button').disabled=!available||!$('chat-input').value.trim()
  $('interrupt-button').disabled=!current||!busy.has(current.status)||['connecting','disconnecting'].includes(current.status)
  $('resume-session').hidden=!current||current.can_resume!==true
  $('disconnect-session').disabled=!current||current.can_disconnect!==true
  if(current?.status==='uncertain')$('composer-hint').textContent='Resultado por confirmar · revisa el estado antes de reenviar'
  else if(current?.status==='waiting')$('composer-hint').textContent='Atiende la solicitud de la sesión para continuar'
  else if(current&&busy.has(current.status))$('composer-hint').textContent='Puedes preparar el siguiente mensaje mientras esperas'
  else $('composer-hint').textContent='Enter para enviar · Mayús + Enter para otra línea'
 }
 function inspector(session){
  const root=$('session-context');root.replaceChildren()
  const available=session.capabilities||{}
  for(const [key,label] of [['agents','Agentes disponibles'],['skills','Skills disponibles'],['tools','Herramientas disponibles'],['mcp','Servidores MCP declarados']]){
   const section=el('div',undefined,'context-section');section.append(el('h4',label))
   const values=Array.isArray(available[key])?available[key]:[]
   if(values.length){const list=el('div',undefined,'pill-list');for(const value of values.slice(0,30))list.append(el('span',value,'pill'));section.append(list)
    if(values.length>30)section.append(el('p','Y '+(values.length-30)+' más declaradas.','small-muted'))}
   else section.append(el('p','Sin declaración recibida.','small-muted'))
   root.append(section)
  }
  const operations=$('session-tools');operations.replaceChildren()
  const latest=new Map()
  for(const event of session.events||[])latest.set(event.id,event)
  for(const event of [...latest.values()].slice(-12).reverse()){
   const row=el('div',undefined,'tool-row '+event.state),copy=el('div')
   row.append(icon(event.state==='failed'?'close':event.state==='started'?'clock':'check'))
   copy.append(el('strong',event.name),el('small',(event.actor||'Rol no informado')+' · '+time(event.at)))
   row.append(copy);operations.append(row)
  }
  if(!latest.size)operations.append(el('p','Todavía no hay operaciones observadas.','small-muted'))
 }
 function renderMessages(session){
  const signature=JSON.stringify([session.messages,session.truncated,session.status])
  if(signature===messageSignature)return
  messageSignature=signature;const root=$('chat-messages')
  const bottom=root.scrollHeight-root.scrollTop-root.clientHeight<100||!root.querySelector('.chat-message')
  if(!session.messages?.length){ seenMessages=seenMessages||new Map()
   empty(root,session.status==='connecting'?'Preparando tu entorno…':'¿Por dónde empezamos?',
    session.status==='connecting'?'La conexión está en preparación. Puedes escribir tu objetivo mientras esperas.':'Explica tu objetivo, pide un plan o continúa una tarea. Los permisos del entorno siguen vigentes.','chat')
   return
  }
  const existing=new Map([...root.querySelectorAll('.chat-message')].map(n=>[n.dataset.message,n]))
  const desired=[]
  for(const message of session.messages){
   let row=existing.get(message.id)
   if(!row){
    row=el('article',undefined,'chat-message '+(message.role==='user'?'user':'assistant'));row.dataset.message=message.id
    const avatar=el('span',message.role==='user'?'TÚ':'AI','chat-message-avatar')
    const header=el('header',undefined,'chat-message-header');header.append(el('span',message.role==='user'?'Tú':providers[session.runtime]||'Asistente'),el('time',time(message.created_at)))
    row.append(avatar,header,el('div',undefined,'message-body'))
   }
   if(row._text!==message.text){row.querySelector('.message-body').replaceChildren(markdown(message.text));row._text=message.text}
   desired.push(row)
  }
  if(session.truncated){truncatedNote=truncatedNote||el('p','Vista acotada de mensajes y operaciones. La historia nativa se conserva en su entorno.','small-muted');desired.unshift(truncatedNote)}
  reconcileChildren(root,desired)
  // The log is not a live region (it is rebuilt on every poll); only what is new is announced, in a region of its own.
  if(seenMessages===null){seenMessages=new Map();newMessageAnnouncements(seenMessages,session.messages)}
  else{const fresh=newMessageAnnouncements(seenMessages,session.messages);if(fresh.length)$('chat-live').textContent=fresh.join(' ')}
  if(bottom)root.scrollTop=root.scrollHeight
 }
 function renderRequests(session){
  const signature=JSON.stringify(session.pending||[])
  const root=$('chat-requests')
  if(signature===requestSignature&&![...root.children].some(node=>node._needsReconcile))return
  requestSignature=signature
  const existing=new Map([...root.querySelectorAll('.request-card')].map(node=>[node.dataset.request,node])),desired=[]
  for(const request of session.pending||[]){
   const requestJSON=JSON.stringify(request),previous=existing.get(request.id)
   if(previous?._requestJSON===requestJSON){
    if(previous._needsReconcile){for(const node of previous.querySelectorAll('button'))node.disabled=false;previous._needsReconcile=false}
    desired.push(previous);continue
   }
   const box=el('form',undefined,'request-card');box.dataset.request=request.id
   box._requestJSON=requestJSON
   const heading=el('h3',request.title||'La sesión necesita tu respuesta'),view=el('div');box.append(heading,view)
   if(request.notes?.length)view.append(noteList(request.notes))
   if(request.preview){
    const size=measure(request.preview)
    if(size.long)view.append(el('p',size.said+'. Si no cabe, desplázate para leerlo entero.','small-muted'))
    view.append(scrollable(request.preview,'Solicitud'))
   }
   // The proof that goes with the decision: the version of an exact request, or the receipt that came with its original.
   let receipt=request.truncated?null:request.version
   const why=el('p',request.truncated?(request.reason||'La vista previa no es el texto exacto')+(request.original
     ?'. Para poder permitirla, pulsa «Mostrar completa» y lee el texto exacto.':'. Aquí no se puede permitir: recházala o decide en el entorno nativo.'):undefined,'small-muted')
   why.id='request-why-'+Math.random().toString(36).slice(2);why.setAttribute('role','status');box.append(why)
   const inputs=new Map(),form=el('div')
   function paintFields(fields,disabled){
    inputs.clear();form.replaceChildren()
    for(const field of fields||[]){
     // A list or a button would cut a long text and join its lines: they only choose, and point at the text painted next to them.
     const group=el('div',undefined,'request-field'),label=el('pre',field.label,'request-text request-label');label.id=nodeId('question')
     group.append(label);if(field.notes?.length)group.append(noteList(field.notes))
     const nodes=[]
     if(field.options?.length){
      group.setAttribute('role','group');group.setAttribute('aria-labelledby',label.id)
      const name=nodeId('answer')
      if(field.multi)group.append(el('p','Puedes elegir varias.','small-muted'))
      field.options.forEach((option,index)=>{
       const row=el('div',undefined,'request-option'),pick=el('label'),input=el('input'),about=el('div'),text=el('pre',option,'request-text')
       input.type=field.multi?'checkbox':'radio';input.name=name;input.value=String(index);input.required=!field.multi;input.disabled=disabled
       input.id=nodeId('option');pick.htmlFor=input.id;about.id=nodeId('about');input.setAttribute('aria-describedby',about.id)
       pick.append(input,el('span','Opción '+(index+1)));about.append(text)
       if(field.option_notes?.[index]?.length)about.append(noteList(field.option_notes[index]))
       row.append(pick,about);group.append(row);nodes.push(input)
      })
     }else{
      const input=el('input');input.type='text';input.required=true;input.maxLength=2000;input.disabled=disabled
      input.id=nodeId('field');input.setAttribute('aria-labelledby',label.id);group.append(input);nodes.push(input)
     }
     inputs.set(field.id,{field,nodes});form.append(group)
    }
   }
   paintFields(request.fields,!!request.truncated);box.append(form)
   const error=el('p',undefined,'form-error');error.setAttribute('role','status')
   const actions=el('div',undefined,'request-actions')
   async function answer(payload){
    if(box._submitting)return
    box._submitting=true
    const id=session.id,workspace=state.workspace
    for(const node of box.querySelectorAll('button'))node.disabled=true
    try{
     await app.api('sessions/'+id+'/answer',{method:'POST',body:{request_id:request.id,response:payload,...(receipt?{receipt}:{})}})
    }catch(reason){
     if(reason instanceof app.Stale)return
     if(workspace!==state.workspace||state.selectedSession!==id)return
     box._needsReconcile=true;box._submitting=false
     error.textContent=app.explain(reason);app.toast(app.explain(reason),true)
     // Only a fresh server snapshot can re-enable an unconsumed request. Without one, nobody knows whether it is still pending.
     try{await snapshot()}catch{if(original)withdraw()}
     return
    }
    // Accepted: the text goes now, whatever happens to the reading that follows.
    box.remove();requestSignature=''
    if(workspace!==state.workspace||state.selectedSession!==id)return
    try{await snapshot()}
    catch(reason){if(!(reason instanceof app.Stale))app.toast('Tu decisión se ha enviado, pero no se ha podido leer el estado de la sesión. '+app.explain(reason),true)}
   }
   let original=null
   // The original leaves the page and the card stops deciding; the next reading paints the request again from the start.
   function withdraw(){original.remove();original=null;receipt=null;form.replaceChildren();inputs.clear();actions.replaceChildren();why.textContent='';box._requestJSON=null}
   function paintChoices(choices){
    actions.replaceChildren()
    for(const choice of choices||[]){
     if(choice==='submit'){
      const submit=button('Enviar respuesta',null,'primary');submit.type='submit';actions.append(submit)
     }else{
      const label={allow:'Permitir una vez',deny:'Rechazar',cancel:'Cancelar solicitud'}[choice]||choice
      const action=button(label,app.safe(()=>answer({decision:choice})),choice==='allow'?'primary':'secondary')
      action.dataset.decision=choice;actions.append(action)
     }
    }
   }
   paintChoices(request.choices)
   if(request.original){
    const show=button('Mostrar completa',app.safe(async()=>{
     if(box._submitting||show.disabled)return
     const id=session.id,workspace=state.workspace
     const here=()=>box.isConnected&&workspace===state.workspace&&state.selectedSession===id
     show.disabled=true;error.textContent=''
     let value
     try{value=await app.api('sessions/'+id+'/original',{method:'POST',body:{request_id:request.id,version:request.version}})}
     catch(reason){
      if(reason instanceof app.Stale||!here())return
      show.disabled=false;error.textContent=app.explain(reason)
      try{await snapshot()}catch{}
      return
     }
     // It is painted only on the card it was asked from, and only while that card is on the page.
     if(!here()||value.version!==request.version)return
     const region=original=el('div',undefined,'request-original')
     region.setAttribute('role','region');region.setAttribute('tabindex','-1');region.setAttribute('aria-label','Texto exacto de la solicitud');region.setAttribute('aria-live','off')
     region.append(el('p','Puede contener contraseñas, tokens o datos personales: comprueba quién ve tu pantalla. No se guarda y se quita al decidir o al salir. Los caracteres invisibles se escriben como ⟨U+202E⟩.','request-warning'))
     for(const row of value.rows||[]){
      const size=measure(row.text)
      region.append(el('h4',row.name+(row.json?' (valor JSON)':'')+(size.long?' · '+size.said:'')),scrollable(row.text,row.name))
     }
     heading.textContent='Solicitud completa';view.remove();show.remove();form.before(region)
     receipt=value.receipt;why.textContent='Texto completo a la vista. Lo que decidas se aplica exactamente a este texto.'
     if(value.fields)paintFields(value.fields,false)
     paintChoices(value.choices);region.focus()
    }),'primary','search')
    show.setAttribute('aria-describedby',why.id);box._show=show
   }
   box.addEventListener('submit',app.safe(async event=>{
    event.preventDefault()
    if(!box.reportValidity())return
    const answers={}
    for(const [id,{field,nodes}] of inputs){
     const chosen=nodes.filter(node=>node.checked).map(node=>Number(node.value))   // the place of the option: two may say the same
     if(field.options?.length&&!chosen.length){error.textContent=field.multi?'Elige al menos una opción en cada pregunta.':'Elige una opción en cada pregunta.';nodes[0].focus();return}
     answers[id]=!field.options?.length?nodes[0].value:field.multi?chosen:chosen[0]
    }
    await answer({answers})
   }))
   box.append(error);if(box._show)box.append(box._show);box.append(actions);desired.push(box)
  }
  reconcileChildren(root,desired)
 }
 async function snapshot(){
  const id=state.selectedSession;if(!id)return
  const sequence=++refreshSequence
  const result=await app.api('sessions/'+id)
  if(sequence!==refreshSequence||state.selectedSession!==id||state.view!=='sessions')return
  current=result;$('chat-title').textContent=result.title;$('chat-provider').textContent=providers[result.runtime]||result.runtime
  $('chat-state').replaceChildren(badge(result.status))
  if(result.error)$('chat-state').append(document.createTextNode(' · '+(app.explain({code:result.error}))))
  renderMessages(result);renderRequests(result);inspector(result);updateComposer()
  await app.sessionReady(result)
 }
 async function refresh(){
  const epoch=state.epoch
  const [managed,native]=await Promise.allSettled([app.api('sessions'),app.api('native-sessions')])
  if(epoch!==state.epoch||state.view!=='sessions')return
  if(managed.status==='rejected')throw managed.reason
  const result=managed.value;state.sessions=Array.isArray(result.sessions)?result.sessions:[]
  const inventory=native.status==='fulfilled'?native.value:{status:'unavailable',sessions:[],providers:[]}
  renderInventory(inventory)
  $('nav-sessions-count').textContent=sessionCountLabel(inventory,state.sessions)??(inventory.status==='calculating'?'…':'—')
  renderList()
  if(!state.selectedSession&&state.sessions.length)await select(state.sessions[0].id)
  else if(state.selectedSession&&activeKey!==state.workspace+':'+state.selectedSession)await select(state.selectedSession)
  else if(state.selectedSession)await snapshot()
  else{
   empty($('chat-messages'),'Cada iniciativa tiene su conversación.','Abre una sesión para preparar trabajo, atender preguntas y consultar resultados.','chat',
    [button('Abrir una sesión',app.safe(()=>app.newSession()),'primary','plus')])
   updateComposer()
  }
 }
 $('session-search').addEventListener('input',()=>{renderList(true);if(nativeInventory)renderInventory(nativeInventory)})
 $('chat-input').addEventListener('input',()=>{saveDraft();updateComposer()})
 $('chat-input').addEventListener('keydown',event=>{
  if(event.key==='Enter'&&!event.shiftKey&&!event.isComposing){event.preventDefault();if(!$('send-button').disabled)$('chat-form').requestSubmit()}
 })
 $('chat-form').addEventListener('submit',app.safe(async event=>{
  event.preventDefault()
  if(!current||!['idle','interrupted'].includes(current.status))return
  const id=current.id,text=$('chat-input').value
  if(!text.trim())return
  if(!pendingSend||pendingSend.text!==text||pendingSend.id!==id)pendingSend={id,text,key:crypto.randomUUID().replaceAll('-','')}
  const request=pendingSend;$('send-button').disabled=true
  try{
   await app.api('sessions/'+id+'/messages',{method:'POST',body:{text,request_id:request.key}})
   if(state.selectedSession!==id)return
   if($('chat-input').value===text)$('chat-input').value=''
   saveDraft();pendingSend=null;await refresh()
  }catch(error){
   if(error instanceof app.Stale)return
   app.toast(app.explain(error),true);await refresh()
  }
 }))
 $('interrupt-button').addEventListener('click',app.safe(async()=>{
  if(!current)return
  await app.api('sessions/'+current.id+'/interrupt',{method:'POST',body:{}});await snapshot()
 }))
 $('resume-session').addEventListener('click',app.safe(async()=>{
  if(!current)return
  await app.api('sessions/'+current.id+'/resume',{method:'POST',body:{}});await refresh()
 }))
 $('disconnect-session').addEventListener('click',app.safe(async()=>{
  if(!current||!current.can_disconnect)return
  await app.api('sessions/'+current.id+'/disconnect',{method:'POST',body:{}});await refresh()
 }))
 $('chat-inspector-toggle').addEventListener('click',()=>{
  $('session-inspector').hidden=!$('session-inspector').hidden
  $('chat-inspector-toggle').setAttribute('aria-expanded',String(!$('session-inspector').hidden))
 })
 return {clear,forget,refresh,select,draft,renderList}
}

