import {$,el,icon,button,badge,provider,providers,busy,relative,time,empty,loading,panel,progress,markdown,observedSessionCount,sessionCountLabel,focusById,situation,portfolioNotice} from './console-dom.js'

const taskStates={'borrador':'Borrador','en-progreso':'En marcha','en-revision':'En revisión','completado':'Completada','cancelado':'Cancelada'}
const activityOutcomes={
 started:['Iniciada','clock'],
 completed:['Completada','check'],
 failed:['Falló','close'],
 unknown:['Operación observada · resultado sin comunicar','activity'],
}
const memoryOrigins={approved:'Aprobada',legacy:'Heredada',candidate:'Propuesta',journal:'Journal'}

export function createContext(app){
 const state=app.state
 let overviewSignature='',activitySignature='',transitionSignature='',memorySignature='',integrationSignature='',catalogSignature='',catalogData=null,catalogUi=null,memoryResult=null
 let memorySearch=null,memoryDetail=false,memoryPending=false,memoryRequest=0,memoryNavigation
 let detailHost=null,selectedRun=null,detailSequence=0,detailSignature='',activityLegend=null
 let overviewReads=new Map(),overviewRequest=0,home=null
 function clear(){
  overviewReads.clear();overviewRequest++;home=null
  detailHost=null;selectedRun=null;detailSignature='';detailSequence++;activityLegend=null
  overviewSignature='';activitySignature='';transitionSignature='';memorySignature='';integrationSignature='';catalogSignature='';catalogData=null;catalogUi=null;memoryResult=null;catalogFilters.scope=catalogFilters.runtime=catalogFilters.kind='all'
  memorySearch=null;memoryDetail=false;memoryPending=false;memoryRequest++
  for(const id of ['overview-content','activity-content','memory-content','integrations-content','catalog-content'])$(id).replaceChildren()
  $('memory-search').value='';$('catalog-search').value=''
 }
 function metric(label,value,detail,symbol){
  const card=el('div',undefined,'metric-card'),header=el('div',label,'metric-label');header.append(icon(symbol))
  card.append(header,el('div',value??'—','metric-value'),el('small',detail));return card
 }
 // The rules and their order live in panel_attention.py: this only paints the rows and turns a closed set of ids into a
 // navigation. A row whose target is not one of those ids gets no button.
 function visit(target){
  const plan=/^[a-f0-9]{16}$/.test(target?.plan||'')?target.plan:null
  if(target?.lugar==='sesion'&&/^[a-f0-9]{32}$/.test(target.sesion||''))return()=>app.navigate('sessions',{session:target.sesion})
  if(plan&&target.lugar==='tarea'&&/^T-[0-9]{1,4}$/.test(target.tarea||''))return async()=>{
   const workspace=state.workspace,going=app.navigate('plan',{plan}),navigation=state.navigation
   await going   // the person may have gone elsewhere meanwhile: then this task is no longer what they asked for
   if(navigation===state.navigation&&workspace===state.workspace&&state.view==='plan'&&state.plan===plan)await app.plans.openTask(target.tarea)
  }
  if(plan&&target.lugar==='documento'&&['spec','evaluation'].includes(target.documento))return()=>app.navigate('plan',{plan,document:target.documento})
  return plan&&target.lugar==='plan'?()=>app.navigate('plan',{plan}):null
 }
 function attentionPanel(){
  const box=panel('Necesita tu atención'),title=box.children[0].children[0].children[0]
  title.tabIndex=-1
  const phrase=el('p',undefined,'attention-phrase'),list=el('ol',undefined,'attention-list'),sources=el('p',undefined,'small-muted attention-sources')
  phrase.setAttribute('role','status');box.append(phrase,list,sources)
  return {box,title,phrase,list,sources,rows:[],signature:'[]',read:false}
 }
 function say(node,text){if(node.textContent!==text)node.textContent=text}   // an unchanged sentence is not announced again
 function paintAttention(value){
  const host=home.attention
  if(!value){   // a failed poll keeps the rows and the focus: only the sentence changes
   say(host.phrase,host.read?'No se pudo actualizar: la lista puede haber cambiado desde la última lectura.':
    'No se puede decir si hay algo pendiente de ti: no se pudo leer el proyecto.')
   return
  }
  host.read=true;say(host.phrase,value.frase);say(host.sources,value.fuentes.map(source=>source.detalle).join(' '))
  const signature=JSON.stringify(value.filas)
  if(signature===host.signature)return
  host.signature=signature
  const at=host.rows.findIndex(row=>row.action&&row.action===document.activeElement),held=host.rows[at]?.key
  host.rows=value.filas.map(item=>{
   const node=el('li',undefined,'attention-row'),copy=el('div',undefined,'row-copy'),go=visit(item.destino)
   const subject=(item.destino.tarea?item.destino.tarea+' · '+item.tarea_titulo+' · ':'')+item.titulo
   copy.append(el('span',item.asunto,'attention-kind'),el('strong',subject),el('p',item.motivo_atencion))
   node.append(copy)
   const action=go&&button(item.accion,app.safe(go),'secondary','arrow')
   if(action){action.setAttribute('aria-label',item.accion+': '+subject);node.append(action)}
   return {key:JSON.stringify([item.caso,item.destino]),node,action}
  })
  host.list.replaceChildren(...host.rows.map(row=>row.node))
  // The focused row may be gone: its place in the list, then the heading, keep the keyboard position.
  if(at>=0)(host.rows.find(row=>row.key===held)?.action||host.rows[Math.min(at,host.rows.length-1)]?.action||host.title).focus({preventScroll:true})
 }
 async function overview(automatic=false){
  const epoch=state.epoch,request=++overviewRequest,now=Date.now()
  function read(route,interval){
   const prior=overviewReads.get(route)
   if(automatic&&prior&&prior.epoch===epoch&&now>=prior.start&&now-prior.start<interval)return prior.promise
   const promise=app.api(route)
   overviewReads.set(route,{epoch,start:now,promise})
   return promise
  }
  const results=await Promise.allSettled([app.plans.portfolio(),read('sessions',4000),read('runtimes',8000),read('native-sessions/cached',8000)])
  if(epoch!==state.epoch||request!==overviewRequest||state.view!=='overview')return
  const portfolio=results[0].status==='fulfilled'?results[0].value:null
  const sessions=results[1].status==='fulfilled'?results[1].value.sessions:null
  const runtimes=results[2].status==='fulfilled'?results[2].value.runtimes:[]
  const inventory=results[3].status==='fulfilled'?results[3].value:null
  const sessionCount=sessionCountLabel(inventory,sessions)
  if(sessions)state.sessions=sessions;if(runtimes)state.runtimes=runtimes
  $('nav-sessions-count').textContent=sessionCount??'—'
  app.notice(results.some(r=>r.status==='rejected')?'Algunas fuentes no se han podido actualizar. Los datos ausentes se muestran sin cifra.':portfolioNotice(portfolio),'warning')
  const root=$('overview-content')
  if(!home){
   home={attention:attentionPanel(),rest:el('div',undefined,'overview-grid')}
   root.replaceChildren(home.attention.box,home.rest)
  }
  paintAttention(portfolio?.atencion)
  // A failed reading is not an empty list: the panel keeps the last plans read and says so.
  const reading=portfolio?.status==='calculating',known=portfolio&&!reading&&portfolio.status!=='unavailable'
  if(known)home.portfolio=portfolio
  const shown=home.portfolio,stale=!known&&!!shown
  const signature=JSON.stringify([shown?.iniciativas,shown?.recorte,stale,reading,sessions?.map(s=>[s.id,s.title,s.status]),runtimes])
  if(signature===overviewSignature)return;overviewSignature=signature
  const rows=shown?.iniciativas||[],held=home.rest.contains(document.activeElement)?document.activeElement.dataset?.focusKey:null
  const actions=new Map(),keep=(id,node)=>{node.dataset.focusKey=id;actions.set(id,node);return node}
  const left=el('div'),right=el('div')
  const work=panel('Continúa donde lo dejaste.','Conversaciones de este proyecto',keep('sessions',button('Ver sesiones',app.safe(()=>app.navigate('sessions')),'quiet','arrow')))
  if(sessions?.length){
   for(const session of sessions.slice(0,4)){
    const row=el('div',undefined,'compact-row'),copy=el('div',undefined,'row-copy')
    copy.append(el('strong',session.title),el('small',(providers[session.runtime]||session.runtime)+' · '+relative(session.updated_at)))
    row.append(provider(session.runtime),copy,badge(session.status),keep('session '+session.id,button('Abrir',app.safe(()=>app.navigate('sessions',{session:session.id})),'quiet','arrow')));work.append(row)
   }
  }else{
   const start=el('div',undefined,'quick-start'),copy=el('div'),mark=el('div',undefined,'illustration-icon');mark.append(icon('chat'))
   copy.append(el('h3',sessions?'Tu equipo empieza con una conversación.':'Sesiones sin confirmar.'),
    el('p',sessions?'Concreta una idea, retoma un plan o pide una revisión. Elige el entorno que mejor encaje con el trabajo.':'Actualiza para comprobar las sesiones; no se interpreta una lectura fallida como una lista vacía.'))
   const actionsRow=el('div',undefined,'quick-start-actions');actionsRow.append(keep('new-session',button('Abrir una sesión',app.safe(()=>app.newSession()),'primary','plus')),keep('idea',button('Preparar un plan',()=>app.openDialog('idea-dialog'),'secondary','board')));copy.append(actionsRow);start.append(mark,copy);work.append(start)
  }
  const strip=el('div',undefined,'runtime-strip')
  for(const runtime of runtimes||[]){
   const chip=el('span',undefined,'runtime-chip')
   chip.append(provider(runtime.id),document.createTextNode((providers[runtime.id]||runtime.id)+' · '+(runtime.enabled&&runtime.installed?'detectado':runtime.enabled?'sin instalar':'no habilitado')))
   strip.append(chip)
  }
  if(!strip.childElementCount)strip.append(el('span','Entornos sin comprobar.','small-muted'))
  work.append(strip);left.append(work)
  const plans=panel('Planes del proyecto',stale?'No se pudo actualizar: estos son los últimos planes leídos.':shown?shown.recorte?.frase||rows.length+' iniciativas observadas':reading?'Preparando la cartera':'No se pudo leer la cartera',keep('plans',button('Ver cartera',app.safe(()=>app.navigate('plans')),'quiet','arrow')))
  if(rows.length){
   for(const plan of rows.slice(0,5)){
    const row=el('div',undefined,'compact-row'),copy=el('div',undefined,'row-copy')
    const open=keep('plan '+plan.id,button(plan.titulo||plan.slug,app.safe(()=>app.navigate('plan',{plan:plan.id})),'quiet'));open.className='plan-title-button'
    const status=situation(plan),counted=plan.tareas?.total>0
    copy.append(open,el('small',counted?plan.tareas.completadas+' de '+plan.tareas.total+' tareas':plan.tareas?'Tareas canceladas':'Sin recuento de tareas'))
    const value=el('div',undefined,'compact-progress')
    if(counted)value.append(progress(plan.tareas.pct),el('small',plan.tareas.pct+'%'));else value.append(badge(status.badge,status.label))
    row.append(copy,value);plans.append(row)
   }
  }else{
   const container=el('div'),[title,text]=shown?['Una idea puede convertirse en un plan.','Explica el objetivo y acuerda pasos que el equipo pueda comprobar.']:
    reading?['Se están leyendo los planes.','Aparecerán aquí en cuanto termine la lectura.']:
    ['No se pudieron leer los planes.','No se interpreta una lectura fallida como una lista vacía. Se vuelve a intentar sola.']
   empty(container,title,text,'board',[],true);plans.append(container)
  }
  right.append(plans);home.rest.replaceChildren(left,right)
  if(held)(actions.get(held)||home.attention.title).focus({preventScroll:true})
 }
 function timeline(root,events){
  root.replaceChildren()
  for(const event of events.slice(0,50)){
   const outcome=event.resultado==='ok'?'completed':event.resultado==='error'?'failed':event.state
   const [label,symbol]=Object.hasOwn(activityOutcomes,outcome)?activityOutcomes[outcome]:activityOutcomes.unknown
   const title='Herramienta: '+(event.name||event.tool||'Operación sin nombre')
   const item=el('div',undefined,'timeline-item'),mark=el('div',undefined,'timeline-mark outcome-'+symbol),copy=el('div',undefined,'timeline-copy')
   item.setAttribute('role','group');item.setAttribute('aria-label',title+' · '+label)
   mark.append(icon(symbol))
   const actor=event.actor||event.role
   copy.append(el('strong',title),el('span',label,'activity-outcome'),
    el('small',(actor?'Agente: '+actor:'Agente no identificado por el runtime')+(event.session?' · Origen: '+event.session:'')))
   item.append(mark,copy,el('time',time(event.at??event.observed_at)));root.append(item)
  }
 }
 function activityFeed(){
  const expanded=activityLegend?.getAttribute('aria-expanded')==='true'
  const legend=el('ul',undefined,'activity-legend');legend.id='activity-outcome-legend'
  for(const [label,symbol] of Object.values(activityOutcomes)){
   const row=el('li'),mark=el('span',undefined,'timeline-mark outcome-'+symbol)
   mark.append(icon(symbol));row.append(mark,el('span',label));legend.append(row)
  }
  const trigger=button('Leyenda',()=>setExpanded(legend.hidden),'quiet')
  function setExpanded(open){
   legend.hidden=!open;trigger.setAttribute('aria-expanded',String(open))
  }
  setExpanded(expanded)
  trigger.setAttribute('aria-controls',legend.id)
  trigger.addEventListener('keydown',event=>{
   if(event.key==='Escape'&&!legend.hidden){event.stopPropagation();setExpanded(false)}
  })
  activityLegend=trigger
  const feed=panel('Línea de actividad','Operaciones informadas por las conexiones y la captura local',trigger)
  feed.append(legend);return feed
 }
 function duration(value){
  if(!Number.isFinite(value)||value<0)return 'No disponible'
  const seconds=Math.round(value)
  return seconds<60?seconds+' s':Math.floor(seconds/60)+' min '+seconds%60+' s'
 }
 function fullTime(value){
  if(value===null||value===undefined)return 'No comunicado'
  const date=new Date(typeof value==='number'&&value<1e12?value*1000:value)
  return Number.isNaN(date.getTime())?'No comunicado':new Intl.DateTimeFormat('es',{dateStyle:'medium',timeStyle:'medium'}).format(date)
 }
 function runState(run){
  if(run.estado==='respuesta_terminada')return badge('completado','Terminado')
  if(run.estado==='en_curso')return badge('running',run.scope==='subagent'?'En curso':'Actividad reciente')
  return badge('uncertain','Sin actualizar')
 }
 function executionHost(){
  if(!detailHost){
   detailHost=el('div');detailHost.id='activity-run-detail';detailHost.tabIndex=-1;detailHost.hidden=true
   detailHost.addEventListener('keydown',event=>{
    if(event.key!=='Escape')return
    event.preventDefault();event.stopPropagation();closeRun()
   })
  }
  return detailHost
 }
 function closeRun(){
  const opener='activity-open-run-'+selectedRun
  selectedRun=null;detailSequence++;detailHost.hidden=true
  if(!focusById(opener,{preventScroll:false}))focusById('activity-runs-heading',{preventScroll:false})
 }
 function openRun(key){
  selectedRun=key;detailSignature=''
  const host=executionHost();host.hidden=false
  loading(host,'Leyendo el detalle de la ejecución…')
  focusById(host.id)
  return refreshRun()
 }
 function renderRun(host,box){
  const focused=document.activeElement,restore=host.contains(focused)?focused.id:null
  const heading=box.querySelector('h2')
  heading.id='activity-run-heading';heading.tabIndex=-1
  host.replaceChildren(box)
  if(restore===host.id)focusById(heading.id,{preventScroll:false})
  else if(restore&&!focusById(restore))focusById(heading.id)
 }
 async function refreshRun(){
  if(!selectedRun)return
  const key=selectedRun,epoch=state.epoch,sequence=++detailSequence,host=executionHost()
  const close=button('Cerrar detalle',closeRun,'quiet','close');close.id='activity-close-run'
  try{
   const value=await app.api('activity/runs/'+key)
   if(epoch!==state.epoch||sequence!==detailSequence||selectedRun!==key||state.view!=='activity')return
   const signature=JSON.stringify(value)
   if(signature===detailSignature)return;detailSignature=signature
   const run=value.run||{},metrics=value.metrics||{},box=panel('Detalle de ejecución',
    (run.role?'Agente '+run.role:'Actividad de sesión')+' · '+(providers[run.runtime]||run.runtime||'Runtime'),
    close)
   const body=el('div',undefined,'panel-body'),numbers=el('div',undefined,'execution-metrics')
   numbers.append(metric('Tiempo observado',duration(metrics.duration_seconds),'Desde el inicio comunicado; puede incluir esperas','clock'),
    metric('Tokens',Number.isSafeInteger(metrics.tokens)&&metrics.tokens>=0?metrics.tokens.toLocaleString('es'):'No disponible','Sólo consumo comunicado por el runtime','code'),
    metric('Coste',metrics.cost&&Number.isFinite(metrics.cost.amount)&&/^[A-Z]{3}$/.test(metrics.cost.currency)?new Intl.NumberFormat('es',{style:'currency',currency:metrics.cost.currency}).format(metrics.cost.amount):'No disponible','Moneda y origen de la medición; sin conversión','board'))
   body.append(runState(run),numbers,el('p','Inicio: '+fullTime(run.iniciado_at)+' · Última señal: '+fullTime(run.ultima_senal_at),'small-muted'),
    el('p','Identificador local: '+key+' · Origen: hooks del proyecto','small-muted'))
   if(metrics.usage_reason==='not_reported_by_hook')body.append(el('p','Los hooks de esta ejecución no proporcionan tokens ni coste. No disponible significa que falta la medición; no equivale a consumo cero.','notice'))
   body.append(el('p','Último estado comunicado. La ventana de captura es parcial y no certifica que el proceso siga vivo.','small-muted'))
   const operations=el('div',undefined,'execution-operations')
   for(const event of value.eventos||[]){
    const row=el('article',undefined,'execution-operation')
    row.append(el('strong','Herramienta: '+event.tool),el('p',event.resumen||'Sin resumen comunicado'),
     el('small',fullTime(event.observed_at)+' · '+(event.resultado==='ok'?'Correcto':event.resultado==='error'?'Error':'Resultado no comunicado')+' · '+(Number.isFinite(event.duracion_ms)?event.duracion_ms+' ms':'Duración no comunicada'),'small-muted'))
    if(event.tarea)row.append(el('p','Tarea: '+event.tarea,'small-muted'));operations.append(row)
   }
   if(!operations.childElementCount)operations.append(el('p','No hay operaciones capturadas para esta ejecución.','small-muted'))
   body.append(el('h3','Operaciones de esta ejecución'),operations)
   if(value.recortado||value.recortado_historial)body.append(el('p','Hay operaciones anteriores fuera de esta ventana de lectura.','notice warning'))
   box.append(body);renderRun(host,box)
  }catch(error){
   if(error instanceof app.Stale||epoch!==state.epoch||sequence!==detailSequence||selectedRun!==key||state.view!=='activity')return
   detailSignature=''
   const box=panel('No se pudo leer esta ejecución','La captura puede estar desactivada, haber caducado o no estar disponible.')
   const body=el('div',undefined,'panel-body')
   const retry=button('Reintentar',app.safe(refreshRun),'secondary');retry.id='activity-retry-run'
   body.append(retry,close);box.append(body);renderRun(host,box)
  }
 }
 function renderTransitions(transitions,root){
  const host=root.querySelector('[data-task-transitions]')
  const visible=transitions.slice(-20).reverse().map(event=>[event,relative(event.observed_at)])
  const signature=JSON.stringify(visible)
  if(signature===transitionSignature)return host
  transitionSignature=signature
  host?.remove()
  if(!visible.length)return null
  const transitionList=panel('Cambios de estado de tareas','Eventos registrados por el plugin')
  transitionList.dataset.taskTransitions=''
  const transitionBody=el('div',undefined,'activity-feed')
  for(const [event,age] of visible){
   const row=el('article',undefined,'timeline-item'),copy=el('div',undefined,'timeline-copy')
   const runtime=providers[event.runtime==='claude'?'claude-code':event.runtime]||'Runtime desconocido'
   const change=(taskStates[event.from]||'Sin estado')+' → '+taskStates[event.to]
   if(event.plan_estado==='resuelto'&&event.plan_id){
    copy.append(el('strong',[event.iniciativa,event.task,event.titulo].filter(Boolean).join(' · ')),
     el('small',change+' · '+event.role+' · '+runtime+' · '+event.source))
    if(event.titulo)copy.append(button('Ver tarea',app.safe(async()=>{await app.navigate('plan',{plan:event.plan_id});await app.plans.openTask(event.task)}),'quiet','arrow'))
   }else if(event.plan_estado==='sin_identificar'){
    copy.append(el('strong','Plan sin identificar · '+event.task),el('small',change+' · '+event.role+' · '+runtime+' · '+event.source))
   }else copy.append(el('strong',event.task+' · '+change),el('small',event.role+' · '+runtime+' · '+event.source))
   const when=el('time',fullTime(event.observed_at)+' · '+age)
   when.dateTime=new Date(event.observed_at*1000).toISOString()
   row.append(copy,when);transitionBody.append(row)
  }
  transitionList.append(transitionBody)
  root.prepend(transitionList)
  return transitionList
 }
 async function activity(){
  const epoch=state.epoch
  const [history,sessions]=await Promise.all([app.api('activity'),app.api('sessions')])
  if(epoch!==state.epoch||state.view!=='activity')return
  const root=$('activity-content')
  const transitionHost=renderTransitions(history.task_transitions||[],root)
  state.sessions=sessions.sessions||[]
  const connected=state.sessions.filter(s=>!['disconnected','failed'].includes(s.status)).slice(0,8)
  const snapshots=await Promise.allSettled(connected.map(s=>app.api('sessions/'+s.id)))
  if(epoch!==state.epoch||state.view!=='activity')return
  const live=snapshots.filter(r=>r.status==='fulfilled').map(r=>r.value)
  const events=live.flatMap(s=>(s.events||[]).map(e=>({...e,session:s.title})))
  const old=history.recientes||[]
  events.push(...old.map(e=>({...e,name:e.tool,actor:e.role,at:e.observed_at,session:'Captura de hooks'})))
  const stamp=value=>new Date(typeof value==='number'&&value<1e12?value*1000:value).getTime()
  events.sort((a,b)=>stamp(b.at)-stamp(a.at))
  const failed=snapshots.filter(r=>r.status==='rejected').length
  const bounded=live.some(s=>s.truncated)
  const warnings=[]
  if(history.task_transitions_status==='unreadable')warnings.push('No se pudieron leer los cambios de estado de tareas.')
  if(history.status==='unavailable'&&history.reason!=='disabled')warnings.push('El historial de actividad no está disponible; revisa su captura y diagnóstico.')
  else if(history.status==='partial')warnings.push('El historial de actividad es parcial.')
  if(failed)warnings.push('No se pudo leer la actividad de '+failed+' conexión'+(failed===1?'':'es')+'; su estado no se interpreta como vacío.')
  if(warnings.length)app.notice(warnings.join(' '),'warning')
  else if(history.reason==='disabled')app.notice('La captura de hooks está desactivada. Para observar sesiones externas, añade sesion.actividad: true al objeto existente de .claude/dev.json y verifica que sus hooks estén cargados. La captura comienza con los siguientes eventos reales.')
  else if(bounded||history.collection_complete===false)app.notice('Ventana de actividad acotada; no representa todo el historial ni todas las operaciones.')
  else app.notice('')
  const signature=JSON.stringify([live.map(s=>[s.id,s.status,s.events]),history.runs,history.recientes,
   history.status,history.reason,history.collection_complete,failed,bounded])
  if(signature===activitySignature){await refreshRun();return}activitySignature=signature
  const previousFocus=document.activeElement,restoreDetail=detailHost?.contains(previousFocus)
  const restoreRun=previousFocus?.dataset?.run||previousFocus?.id==='activity-runs-heading'
  const restoreLegend=activityLegend&&previousFocus===activityLegend
  root.replaceChildren(...(transitionHost?[transitionHost]:[]))
  const stage=el('div',undefined,'agent-stage'),head=el('div',undefined,'agent-stage-title')
  const heading=el('h2','Sesiones y agentes observados');heading.id='activity-runs-heading';heading.tabIndex=-1
  head.append(heading,el('span','Señales recibidas · no certifican procesos vivos','small-muted'));stage.append(head)
  const nodes=el('div',undefined,'agent-nodes')
  for(const session of live){
   const node=el('article',undefined,'agent-node'+(busy.has(session.status)?' observed-active':''))
   node.append(provider(session.runtime),el('h3',session.title),el('p',providers[session.runtime]+' · sesión de esta consola'),badge(session.status))
   node.append(button('Abrir conversación',app.safe(()=>app.navigate('sessions',{session:session.id})),'quiet','arrow'));nodes.append(node)
  }
  const hookRuns=history.runs||[],counts=el('div',undefined,'metric-grid')
  const agents=hookRuns.filter(r=>r.scope==='subagent'),measured=['ok','partial'].includes(history.status)
  counts.append(metric('Subagentes con señal en el último minuto',measured?agents.filter(r=>r.estado==='en_curso').length:null,measured?'Último estado comunicado':'Sin medir: la captura no está disponible','activity'),
   metric('Agentes terminados',measured?agents.filter(r=>r.estado==='respuesta_terminada').length:null,measured?'Final recibido por hook':'Sin medir: la captura no está disponible','check'),
   metric('Sin señal reciente',measured?agents.filter(r=>r.estado==='sin_senal_reciente').length:null,measured?'Requieren comprobar su última señal':'Sin medir: la captura no está disponible','clock'),
   metric('Sesiones sin atribución',measured?hookRuns.filter(r=>r.scope!=='subagent').length:null,measured?'Operaciones sin identidad de agente':'Sin medir: la captura no está disponible','chat'))
  stage.append(counts)
  for(const run of hookRuns){
   const node=el('article',undefined,'agent-node'),avatar=el('span',(run.role||'SE').slice(0,2).toUpperCase(),'agent-avatar')
   node.append(avatar,el('h3',run.role||(run.scope==='subagent'?'Subagente sin rol informado':'Actividad de sesión')),el('p',(run.runtime||'Entorno')+' · '+(run.scope==='subagent'?'subagente':'señales de sesión')+' · captura de hooks'),
    runState(run))
   if(run.ultima_senal_at)node.append(el('p','Última señal: '+time(run.ultima_senal_at),'small-muted'))
   if(run.ultima_herramienta)node.append(el('p','Última herramienta: '+run.ultima_herramienta,'small-muted'))
   node.append(el('p','Tiempo observado: '+duration(run.duracion_s),'small-muted'),el('p','Tokens y coste: no medidos por los hooks de esta captura; «—» no equivale a consumo cero.','small-muted'))
   if(run.key16){
    const open=button('Ver ejecución',app.safe(()=>openRun(run.key16)),'quiet','arrow')
    open.id='activity-open-run-'+run.key16;open.dataset.run=run.key16;node.append(open)
   }
   nodes.append(node)
  }
  if(!nodes.childElementCount)empty(nodes,'La actividad aparecerá aquí.','Abre una sesión para observar sus operaciones. La captura de hooks es una opción adicional del proyecto.','activity',
   [button('Abrir sesión',app.safe(()=>app.newSession()),'primary','plus')])
  stage.append(nodes);root.append(stage,executionHost())
  if((restoreDetail||restoreRun)&&!focusById(previousFocus.id))focusById('activity-runs-heading')
  const feed=activityFeed()
  const body=el('div',undefined,'activity-feed')
  if(events.length)timeline(body,events);else empty(body,'Todavía no hay operaciones.','Una señal ausente no demuestra que todo esté parado. Solo se muestran operaciones recibidas.','clock',[],true)
  feed.append(body);feed.style.marginTop='20px';root.append(feed)
  root.append(el('p','Las conexiones pueden omitir subagentes, skills o herramientas. La actividad es informativa y puede tener huecos; el estado del plan se consulta por separado.','native-limits'))
  if(restoreLegend)activityLegend.focus({preventScroll:true})
  await refreshRun()
 }
 async function memory(){
  if(memoryNavigation!==state.navigation){
   memoryNavigation=state.navigation;memorySearch=null;memoryDetail=false;memoryPending=false;memorySignature=''
  }
  if(memoryDetail||memorySearch||memoryPending)return
  const current=memoryGuard()
  let value
  try{value=await app.api('memory')}
  catch{
   const retained=memoryResult?.observed_at?memoryResult:null
   value=retained?{...retained,status:'partial',complete:false,freshness:{state:'refresh_failed'}}:{status:'unavailable'}
  }
  if(!current())return
  memoryResult=value
  const signature=JSON.stringify([value.entradas,value.bandeja,value.journal,value.status,value.issues,
   value.observed_at,value.freshness?.state==='refresh_failed'||value.freshness?.after_failure===true])
  if(signature===memorySignature){updateMemoryTime(value);return}
  memorySignature=signature
  const root=$('memory-content'),active=document.activeElement
  const opener=root.contains(active)&&active?.id
  renderMemory(value)
  if(opener&&!focusById(opener))focusById('memory-search')
 }
 function memoryGuard(){
  const {epoch,navigation}=state,request=++memoryRequest
  return ()=>state.view==='memory'&&state.epoch===epoch&&state.navigation===navigation&&memoryRequest===request
 }
 function updateMemoryTime(value){
  const node=$('memory-reading-time'),date=new Date(value.observed_at??NaN)
  if(!node||!Number.isFinite(date.getTime()))return
  const age=Math.max(0,Math.floor((Date.now()-date.getTime())/1000))
  const label='Lectura obtenida a las '+time(date)+' · hace '+age+' s'
  if(node.textContent!==label)node.textContent=label
  node.dateTime=date.toISOString()
 }
 function memoryHeader(root,value){
  const reading=el('time',undefined,'small-muted')
  reading.id='memory-reading-time'
  reading.hidden=value.status==='unavailable'||!Number.isFinite(Date.parse(value.observed_at))
  root.prepend(reading)
  const codes=(value.issues||[]).map(issue=>issue?.status??issue).join(', ')
  let message=''
  if((value.freshness?.state==='refresh_failed'||value.freshness?.after_failure===true)&&value.observed_at)
   message='El refresco falló. Se conserva la lectura anterior y no se acredita su vigencia.'
  else if(value.status==='partial')message='Lectura parcial'+(codes?' · '+codes:'')+'.'
  else if(value.status==='unavailable')message='Memoria no disponible.'
  else if(value.status==='calculating')message='Leyendo la memoria local del proyecto…'
  if(message){
   const note=el('p',message,value.status==='calculating'?'loading':'notice warning')
   note.setAttribute('role','status');root.prepend(note)
  }
 }
 function restoreMemory(opener){
  memoryRequest++;memoryDetail=false;memoryPending=false;memorySignature=''
  if(memorySearch)renderMemorySearch(memorySearch)
  else if(memoryResult)renderMemory(memoryResult)
  else return app.safe(memory)()
  if(!focusById(opener,{preventScroll:false}))focusById('memory-search',{preventScroll:false})
 }
 async function queryMemory(body){
  const current=memoryGuard()
  memoryPending=true
  try{
   const result=await app.api('memory/query',{method:'POST',body:{...body,limit:10}})
   if(current())return result
  }
  catch(error){if(current())throw error}
  finally{if(current())memoryPending=false}
 }
 async function openMemoryEntry(id,opener){
  const result=await queryMemory({operation:'show',id})
  if(!result)return
  memoryDetail=true
  const source=result.selected,box=el('section',undefined,'document-view')
  box.id='memory-entry-detail';box.tabIndex=-1
  box.setAttribute('aria-labelledby','memory-entry-title')
  for(const row of result.related?.sucesion||[]){
   const predecessor=row.relation==='sustituye a'
   const label=(predecessor?'Sustituye a ':'Sustituida por ')+row.id+
    (row.entry?(row.entry.vigente&&!predecessor?' (vigente)':''):' (no encontrada)')
   if(!row.entry){box.append(el('p',label,'notice warning'));continue}
   const link=el('a',label)
   link.href='#memory-entry-detail'
   link.addEventListener('click',app.safe(async event=>{
    event.preventDefault?.()
    await openMemoryEntry(row.entry.id,opener)
   }))
   const line=el('p',undefined,'notice');line.append(link);box.append(line)
  }
  const heading=el('h2',source?.titular||id)
  heading.id='memory-entry-title'
  box.append(heading)
  if(source){
   if(source.ruta)box.append(el('p',source.ruta,'small-muted'))
   box.append(el('p',source.version?'Versión '+source.version:'Versión sin datos','small-muted'))
   const curator=source.curador,date=source.fecha_aprobacion
   const approval=curator||date?'Curador: '+(curator||'sin datos')+' · Fecha de aprobación: '+(date||'sin datos'):'Curación: sin datos'
   box.append(el('p',approval,'small-muted'))
   if(source.proposed_by)box.append(el('p','Propuesta por '+source.proposed_by,'small-muted'))
   if((result.issues||[]).some(issue=>['text_budget','output_budget','result_budget'].includes(issue)))
    box.append(el('p','El detalle se ha recortado al límite de lectura.','notice warning'))
   box.append(markdown(source.texto||'La entrada no contiene texto.'))
   const citations=result.citations
   box.append(el('h3','Sesiones que citan la entrada'))
   if(citations?.sessions.length){
    const list=el('ul'),journal=memoryResult?.journal?.sesiones||[]
    for(const session of citations.sessions){
     const known=journal.find(row=>row.session_id===session.session_id&&row.fecha===session.fecha)
     list.append(el('li',[known?.resumen||session.resumen,session.fecha,session.session_id].filter(Boolean).join(' · ')))
    }
    box.append(list)
   }
   if(!citations)box.append(el('p','Citas del journal no disponibles.','small-muted'))
   else if(citations.status==='incomplete')box.append(el('p','Lectura parcial del journal. Puede haber más sesiones.','notice warning'))
   else if(!citations?.sessions.length)box.append(el('p','Sin sesiones que la citen.','small-muted'))
  }else{
   box.append(el('p',result.status==='ambiguous'?'Hay varias entradas con ese ID.':'El detalle de la entrada no está disponible.','notice warning'))
  }
  box.append(button('Volver a memoria',()=>restoreMemory(opener),'quiet','arrow'))
  box.addEventListener('keydown',event=>{
   if(event.key==='Escape'){event.preventDefault();restoreMemory(opener)}
  })
  $('memory-content').replaceChildren(box)
  app.observed?.('memory',result.status==='unavailable'?undefined:result.observed_at)
  focusById(box.id,{preventScroll:false})
 }
 function entry(row){
  const item=el('article',undefined,'knowledge-item'),mark=el('div',undefined,'illustration-icon'),copy=el('div')
  mark.append(icon('file'));copy.append(el('h3',row.titular||row.resumen||row.candidato||row.id||'Entrada de conocimiento'))
  const text=row.texto||row.evidencia
  if(text)copy.append(el('p',String(text).slice(0,450)))
  const meta=el('div',undefined,'knowledge-meta')
  for(const label of [row.tipo||row.category,row.estado,row.version?'Versión '+row.version:row.fecha])
   if(label)meta.append(el('span',label))
  copy.append(meta)
  const origin=memoryOrigins[row.origen]
  if(origin||row.ruta)copy.append(el('p',['Procedencia',origin,row.ruta].filter(Boolean).join(' · '),'small-muted'))
  if(row.id){
   const opener='memory-entry-'+encodeURIComponent(row.id)
   const read=button('Leer la entrada',app.safe(()=>openMemoryEntry(row.id,opener)),'quiet','arrow')
   read.id=opener;copy.append(read)
  }
  item.append(mark,copy);return item
 }
 function renderMemory(value){
  const root=$('memory-content'),grid=el('div',undefined,'memory-grid')
  root.replaceChildren()
  app.observed?.('memory',value.observed_at)
  memoryHeader(root,value);updateMemoryTime(value)
  if(value.status==='calculating'||value.status==='unavailable')return
  const corpus=panel('Memoria local','Fuentes del proyecto, separadas por estado')
  const rows=value.entradas||[]
  if(rows.length){
   for(const row of rows)corpus.append(entry(row))
   grid.append(corpus)
  }else if(value.status==='ok'||value.status==='not_found'){
   const body=el('div');empty(body,'Lo que vale la pena recordar.','Cuando haya decisiones o aprendizajes guardados, podrás consultarlos aquí con sus fuentes.','memory',
    [button('Preparar una propuesta',app.safe(()=>app.newSession('Propuesta de memoria','Ayúdame a proponer conocimiento reutilizable del proyecto con evidencia. Usa el proceso de knowledge-curator; no lo apruebes ni publiques por tu cuenta.')),'secondary')])
   corpus.append(body);grid.append(corpus)
  }
  const sources=el('div')
  for(const [title,entries] of [['Propuestas pendientes',value.bandeja?.estados?.pending?.items],
   ['Sesiones recientes del journal',value.journal?.sesiones]]){
   if(!entries?.length)continue
   const section=panel(title)
   for(const row of entries)section.append(entry(row))
   sources.append(section)
  }
  sources.append(button('Ver integraciones',app.safe(()=>app.navigate('integrations')),'quiet','plug'))
  grid.append(sources)
  if(grid.children.length)root.append(grid)
 }
 function renderMemorySearch(result){
  const root=$('memory-content'),box=panel('Resultados locales','La búsqueda no activa servicios externos')
  if(result.entries?.length)for(const row of result.entries)box.append(entry(row))
  else if(result.status==='not_found')box.append(el('p','No hay resultados en esta consulta.'))
  root.replaceChildren(box)
  app.observed?.('memory',result.status==='unavailable'?undefined:result.observed_at)
  memoryHeader(root,result);updateMemoryTime(result)
 }
 $('memory-search-form').addEventListener('submit',app.safe(async event=>{
  event.preventDefault();const text=$('memory-search').value.trim()
  if(!text){
   memoryRequest++;memorySearch=null;memoryDetail=false;memoryPending=false;memorySignature=''
   await memory();return
  }
  const result=await queryMemory({operation:'search',text})
  if(!result)return
  memorySearch=result;memoryDetail=false;renderMemorySearch(result)
  const heading=$('memory-content').querySelector('h2')
  heading.id='memory-search-results';heading.tabIndex=-1
  focusById(heading.id,{preventScroll:false})
 }))
 async function integrations(){
  const [data,runtimeData]=await Promise.all([app.api('integrations'),app.api('runtimes')])
  if(state.view!=='integrations')return
  state.runtimes=runtimeData.runtimes||[]
  const invalidRoute=data.integrations&&!['declared','absent','no_match','disabled'].includes(data.integrations.status)
  const invalidMemory=(data.memory_services||[]).some(row=>row.status==='invalid_configuration')
  if(invalidRoute||invalidMemory)app.notice('No se ha podido leer toda la configuración de integraciones. Revisa los archivos del proyecto; la ausencia de filas no demuestra que no haya integraciones.','warning')
  else app.notice('')
  const signature=JSON.stringify([data,runtimeData]);if(signature===integrationSignature)return;integrationSignature=signature
  const root=$('integrations-content');root.replaceChildren()
  const runtimeGrid=el('div',undefined,'integration-grid')
  for(const runtime of state.runtimes){
   const card=el('article',undefined,'integration-card'),top=el('div',undefined,'integration-card-top')
   top.append(provider(runtime.id),badge(runtime.enabled&&runtime.installed?'idle':'disconnected',runtime.enabled&&runtime.installed?'Ejecutable detectado':runtime.enabled?'Sin instalar':'No habilitado'))
   card.append(top,el('h3',providers[runtime.id]||runtime.id),el('p','Sesiones y chat mediante la interfaz nativa. Conserva su configuración y permisos.'))
   const open=button('Abrir sesión',app.safe(()=>app.newSession('','',runtime.id)),'secondary','chat');open.disabled=!runtime.enabled||!runtime.installed;card.append(open)
   card.append(el('p','La detección no acredita conexión. No se controlan ventanas Desktop ni se presupone paridad de funciones.','native-limits'));runtimeGrid.append(card)
  }
  root.append(el('h2','Entornos de trabajo'),runtimeGrid)
  const estado=data.estado||{estado:(data.integrations?.bindings?.length||(data.memory_services||[]).some(row=>row.id))?'configurados':'sin_servicios',archivo:null,valida:null}
  const readable=estado.estado!=='ilegible'
  const heading=el('div',undefined,'section-heading');heading.append(el('h2','Entornos y servicios configurados'))
  if(readable)heading.append(button('Preparar configuración en una conversación',app.safe(()=>app.newSession('Preparar configuración','Ayúdame a configurar una integración opcional de este proyecto. Concreta necesidad, permisos y destino; presenta una propuesta y pruebas antes de publicar nada.')),'secondary','plus'))
  const help=button('¿Qué se ha comprobado?',()=>{
   const open=root.querySelector('#integrations-help')
   if(open){open.remove();return}
   const next={ilegible:'corrige el archivo y pulsa Reintentar lectura.',sin_servicios:'prepara la configuración en una conversación si quieres conectar alguno.',
    desactivados:'activa el servicio en su archivo o prepara el cambio en una conversación.',configurados:'comprueba la conexión desde la herramienta del servicio antes de usarla.'}[estado.estado]
   const box=el('div',undefined,'notice');box.id='integrations-help'
   box.append(el('p','Archivo leído: '+(estado.archivo||'ninguno; el proyecto no declara servicios')+'. '+(estado.valida===true?'La declaración es válida.':estado.valida===false?'La declaración no es válida.':'No hay declaración que validar.')),
    el('p','Siguiente paso: '+next),el('p','No se ha probado la conexión: esta vista solo lee la configuración del proyecto.'))
   if(heading.after)heading.after(box);else root.append(box)
  },'quiet','search')
  heading.append(help);root.append(heading)
  if(!readable){
   const notice=el('div',undefined,'notice warning');notice.append(el('p','Configuración ilegible · revisa '+(estado.archivo||'la configuración del proyecto')),
    button('Reintentar lectura',app.safe(async()=>{integrationSignature='';await integrations()}),'secondary','arrow'));root.append(notice)
  }
  const operations={'plan.export':'Permite exportar el plan','task.progress':'Permite registrar el avance de tareas','task.read':'Permite solicitar lectura de tareas',
   'task.comment':'Permite comentar tareas','worklog.write':'Permite registrar el tiempo trabajado','docs.publish':'Permite publicar documentación','docs.pull':'Permite traer documentación'}
  const grid=el('div',undefined,'integration-grid'),bindings=data.integrations?.bindings||[]
  for(const binding of bindings){
   const card=el('article',undefined,'integration-card')
   card.append(badge('uncertain','Declarado en el proyecto · conexión sin comprobar'),el('h3',binding.id),el('p',binding.purpose+' · '+binding.adapter?.name))
   const list=el('ul',undefined,'plain-operations');for(const operation of binding.capabilities||[])list.append(el('li',operations[operation]||'Operación «'+operation+'»'));card.append(list)
   card.append(el('p','Las escrituras conservan autorización, vista previa y recibos. Esta vista no ejecuta comprobaciones de red.','native-limits'));grid.append(card)
  }
  for(const backend of data.memory_services||[]){
   if(!backend.id)continue
   const card=el('article',undefined,'integration-card')
   card.append(badge(backend.enabled?'uncertain':'disconnected',backend.enabled?'Configurada · sin comprobar':'Desactivada'),
    el('h3',backend.id),el('p','Servicio opcional de memoria · '+backend.type+(backend.mode?' · '+backend.mode:'')),
    el('p','Aprobar memoria y publicarla son operaciones separadas. La lectura externa requiere su propia autorización.','small-muted'));grid.append(card)
  }
  if(!grid.childElementCount&&readable){
   if(estado.estado==='desactivados')empty(grid,'Servicios desactivados','Hay servicios declarados, pero ninguno está activo. Actívalos en su archivo cuando quieras usarlos.','plug',[],true)
   else empty(grid,'Sin servicios declarados','Puedes conectar seguimiento, documentación o memoria desde la configuración del proyecto. El plugin funciona sin ellas.','plug',[],true)
  }
  root.append(grid,el('p','El proyecto puede usar otros proveedores: una integración propia no necesita añadirse al catálogo del plugin. Graphify es un extractor de contexto de código opcional, distinto de los servicios de memoria externos.','native-limits'))
 }
 const catalogLabels={agent:'Agente',skill:'Skill',command:'Comando',persona:'Persona de dominio',mcp:'MCP declarado','tool-source':'Fuente de herramientas',tool:'Herramienta declarada',hook:'Hook declarado'}
 const catalogGroups=[['Especialistas',['agent','persona']],['Procedimientos y comandos',['skill','command']],['Herramientas y automatizaciones',['mcp','tool-source','tool','hook']]]
 const catalogFilters={scope:'all',runtime:'all',kind:'all'}   // per context: clear() resets it when the project changes
 function catalogPieces(){
  const pieces=[]
  for(const [kind,singular] of [['agents','agent'],['skills','skill'],['commands','command']]){
   pieces.push(...(catalogData?.[kind]||[]).map(piece=>({...piece,kind:singular,scope:'bundle'})))
  }
  pieces.push(...(catalogData?.extensions?.pieces||[]))
  pieces.push(...(catalogData?.tools||[]).map(name=>({name,kind:'tool',scope:'bundle',description:'Declarada por agentes del bundle; disponibilidad de sesión sin comprobar.'})))
  pieces.push(...(catalogData?.hooks||[]).map(row=>({name:row.handler||row.event,kind:'hook',scope:'bundle',runtime:row.runtime,source:row.source,
   description:(row.event||'Evento')+' · '+(row.function||row.description||'Ejecución sin comprobar.')})))
  return pieces
 }
 function filterSelect(id,label,options,current,onChange){
  const wrap=el('label',undefined,'catalog-filter');wrap.append(el('span',label))
  const select=el('select');select.id=id
  for(const [value,text] of options){const option=el('option',text);option.value=value;select.append(option)}
  select.value=current;select.addEventListener('change',()=>{onChange(select.value);renderCatalog()})
  wrap.append(select);return wrap
 }
 function resetCatalogFilters(){catalogFilters.scope=catalogFilters.runtime=catalogFilters.kind='all';$('catalog-search').value=''}
 function renderCatalogBar(root,pieces){
  const runtimes=[...new Set(pieces.map(piece=>piece.runtime).filter(Boolean))].sort()
  const kinds=[...new Set(pieces.map(piece=>piece.kind))]
  if(catalogFilters.runtime!=='all'&&!runtimes.includes(catalogFilters.runtime))catalogFilters.runtime='all'   // a value with no option would hide everything
  if(catalogFilters.kind!=='all'&&!kinds.includes(catalogFilters.kind))catalogFilters.kind='all'
  const bar=el('div',undefined,'catalog-filters');bar.id='catalog-filters'
  bar.append(filterSelect('catalog-filter-scope','Ámbito',[['all','Todos'],['bundle','Bundle'],['project','Proyecto']],catalogFilters.scope,v=>{catalogFilters.scope=v}),
   filterSelect('catalog-filter-runtime','Entorno',[['all','Todos'],...runtimes.map(r=>[r,providers[r]||r])],catalogFilters.runtime,v=>{catalogFilters.runtime=v}),
   filterSelect('catalog-filter-kind','Tipo',[['all','Todos'],...kinds.map(k=>[k,catalogLabels[k]||k])],catalogFilters.kind,v=>{catalogFilters.kind=v}))
  return bar
 }
 function conflictNote(piece){
  const names=new Set([piece.name,...(piece.invocation_names||[])])
  const rows=(catalogData?.extensions?.conflicts||[]).filter(conflict=>names.has(conflict.name)&&Array.isArray(conflict.procedencias)&&conflict.procedencias.length)
  if(!rows.length)return null
  const seen=new Set(),origins=[]
  for(const origin of rows.flatMap(conflict=>conflict.procedencias)){const key=[origin.ambito,origin.entorno,origin.fuente].join('|');if(!seen.has(key)){seen.add(key);origins.push(origin)}}
  const note=el('div',undefined,'notice warning');note.append(el('strong','Mismo nombre en más de un origen'))
  const list=el('ul');for(const origin of origins)list.append(el('li',(origin.ambito==='bundle'?'Bundle':'Proyecto')+' · '+origin.entorno+' · '+origin.fuente))
  note.append(list);return note
 }
 function renderCatalog(){
  const root=$('catalog-content')
  if(catalogData?.status==='unavailable'){
   catalogUi=null
   const box=el('div',undefined,'empty-state compact');box.append(el('h2','No se pudo leer el catálogo'),el('p','Una lectura fallida no significa que no haya capacidades.'),
    button('Volver a consultar',app.safe(async()=>{catalogSignature='';catalogData=null;await catalog(true)}),'secondary','arrow'))
   root.replaceChildren(box);return
  }
  const pieces=catalogPieces(),query=$('catalog-search').value.trim().toLowerCase()
  if(!catalogUi||!root.contains(catalogUi.bar)||catalogUi.signature!==catalogSignature){
   const heading=el('h2','Qué puedes usar en este proyecto'),bar=renderCatalogBar(root,pieces),results=el('div')
   root.replaceChildren(heading,bar,results);catalogUi={bar,results,signature:catalogSignature}
  }
  const matches=pieces.filter(piece=>{
   if(catalogFilters.scope!=='all'&&piece.scope!==catalogFilters.scope)return false
   if(catalogFilters.runtime!=='all'&&piece.runtime!==catalogFilters.runtime)return false
   if(catalogFilters.kind!=='all'&&piece.kind!==catalogFilters.kind)return false
   const name=piece.name||piece.id||piece.title||'Pieza',description=piece.description||piece.summary||''
   return (name+' '+description+' '+piece.kind+' '+piece.scope+' '+(piece.runtime||'')).toLowerCase().includes(query)
  })
  const results=catalogUi.results
  if(!matches.length){
   empty(results,'Ninguna coincidencia','Prueba otro término o quita los filtros.','search',
    [button('Quitar filtros',app.safe(()=>{resetCatalogFilters();catalogUi=null;renderCatalog();focusById('catalog-search',{preventScroll:false})}),'quiet','close')],true)
   return
  }
  const sections=[]
  for(const [title,kinds] of catalogGroups){
   const inGroup=matches.filter(piece=>kinds.includes(piece.kind));if(!inGroup.length)continue
   const section=el('section',undefined,'catalog-group');section.append(el('h2',title))
   const grid=el('div',undefined,'catalog-grid')
   for(const piece of inGroup){
    const name=piece.name||piece.id||piece.title||'Pieza',description=piece.description||piece.summary||''
    const card=el('article',undefined,'integration-card')
    card.append(el('span',catalogLabels[piece.kind]||piece.kind,'kind-pill'),el('h3',name),el('p',description))
    const conflict=conflictNote(piece);if(conflict)card.append(conflict)
    card.append(el('p',(piece.scope==='bundle'?'Bundle':'Proyecto')+(piece.runtime?' · '+(providers[piece.runtime]||piece.runtime):'')+(piece.source?' · '+piece.source:''),'small-muted'))
    if(piece.kind==='skill')card.append(button('Preparar mensaje para usar este procedimiento',app.safe(()=>app.newSession('Usar '+String(name).slice(0,85),'Quiero utilizar la skill '+name+' en este proyecto. Revisa primero su disponibilidad, alcance, origen y posibles conflictos de nombre; después propón los pasos sin ejecutar nada todavía.')),'secondary','chat'))
    grid.append(card)
   }
   section.append(grid);sections.push(section)
  }
  results.replaceChildren(...sections)
 }
 async function catalog(force=false){
  if(!catalogData)loading($('catalog-content'),'Leyendo las capacidades del proyecto…')
  const value=await app.api(force===true?'catalog/refresh':'catalog')
  if(state.view!=='catalog')return
  if(value.status==='calculating'){loading($('catalog-content'),'Leyendo las capacidades del proyecto…');return}
  if(value.status==='unavailable'&&value.freshness?.state==='refreshing'){catalogSignature='';catalogData=null;catalogUi=null;loading($('catalog-content'),'Volviendo a consultar el catálogo…');return}   // the forced recompute is running: show the wait, not the old failure
  catalogData=value
  const signature=JSON.stringify([value.status,value.agents,value.skills,value.commands,value.tools,value.hooks,value.extensions])
  if(signature!==catalogSignature){catalogSignature=signature;catalogUi=null;renderCatalog()}
  const conflicts=value.extensions?.conflicts?.length||0
  if(value.status==='unavailable')app.notice('No se ha podido leer el inventario. Actualiza o revisa la instalación.','warning')
  else if(value.freshness?.state==='refresh_failed')app.notice('La actualización del catálogo falló. Se muestra la última lectura disponible.','warning')
  else if(conflicts||value.extensions?.partial)app.notice('Inventario parcial o con conflictos de nombres. Contrasta el origen y la disponibilidad antes de usar una pieza.','warning')
  else app.notice('Inventario de declaraciones. Una pieza encontrada no acredita que el entorno la haya cargado ni que tenga permiso para ejecutarla.')
 }
 $('catalog-search').addEventListener('input',renderCatalog)
 return {clear,overview,activity,memory,integrations,catalog}
}

