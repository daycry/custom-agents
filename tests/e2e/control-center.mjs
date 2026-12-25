import {test} from 'node:test'
import assert from 'node:assert/strict'
import {mkdir,writeFile} from 'node:fs/promises'
import {pathToFileURL} from 'node:url'
import {resolve} from 'node:path'

test('hook activity explains opt-in and distinguishes recent signals from completed agents',
 {skip:!process.env.CONSOLE_TEST_URL || !process.env.CONSOLE_BROWSER_MODULE,timeout:45000},async()=>{
  const {default:puppeteer}=await import(pathToFileURL(resolve(process.env.CONSOLE_BROWSER_MODULE)))
  const browser=await puppeteer.launch({executablePath:process.env.CONSOLE_BROWSER_EXECUTABLE,headless:true})
  const page=await browser.newPage();let enabled=false,detailFailed=false,historyRevision=0
  try{
   await page.setRequestInterception(true)
   page.on('request',request=>{
    if(new URL(request.url()).pathname.endsWith('/activity'))request.respond({status:200,contentType:'application/json',body:JSON.stringify({
     status:enabled?'ok':'unavailable',reason:enabled?null:'disabled',collection_complete:false,
     recientes:enabled?[{tool:historyRevision?'Read':'apply_patch',role:null,observed_at:1700000000+historyRevision}]:[],
     runs:enabled?[{key16:'aaaaaaaaaaaaaaaa',role:'reviewer',scope:'subagent',runtime:'codex',estado:'respuesta_terminada',ultima_senal_at:1700000000,duracion_s:4,eventos:1}]:[]})})
    else if(new URL(request.url()).pathname.endsWith('/activity/runs/aaaaaaaaaaaaaaaa'))request.respond({status:detailFailed?503:200,contentType:'application/json',body:JSON.stringify(detailFailed?{error:'fixture_detail_failure'}:{status:'ok',collection_complete:false,
     run:{key16:'aaaaaaaaaaaaaaaa',role:'reviewer',scope:'subagent',runtime:'codex',estado:'respuesta_terminada',iniciado_at:1699999996,ultima_senal_at:1700000000,duracion_s:4,eventos:1},
     metrics:{duration_seconds:4,tokens:null,cost:null,source:'project_hooks',usage_reason:'not_reported_by_hook'},
     eventos:[{tool:'apply_patch',resumen:'Editar documento del proyecto',resultado:null,duracion_ms:null,observed_at:1700000000}]})})
    else request.continue()
   })
   await page.goto(process.env.CONSOLE_TEST_URL,{waitUntil:'networkidle0'})
   await page.waitForFunction(()=>document.querySelector('#workspace-select')?.options.length===2)
   await page.click('[data-view="activity"]')
   await page.waitForFunction(()=>document.body.textContent.includes('sesion.actividad'))
   enabled=true
   await page.waitForFunction(()=>document.querySelector('#activity-content')?.textContent.includes('Terminado'))
   const node=await page.$eval('#activity-content .agent-node',e=>e.textContent)
   assert.match(node,/Última señal:/);assert.ok(!node.includes('Señal reciente'))
   const feed=await page.$eval('#activity-content .activity-feed',e=>e.textContent)
   assert.match(feed,/Herramienta: apply_patch/);assert.match(feed,/Agente no identificado por el runtime/)
   assert.equal(await page.$eval('[data-view="activity"]',e=>e.textContent.trim()),'Actividad')
   await page.focus('button[data-run="aaaaaaaaaaaaaaaa"]');historyRevision++
   await page.waitForFunction(()=>document.querySelector('#activity-content .timeline-item')?.textContent.includes('Herramienta: Read'))
   assert.equal(await page.evaluate(()=>document.activeElement?.dataset.run),'aaaaaaaaaaaaaaaa')
   await page.click('button[data-run="aaaaaaaaaaaaaaaa"]')
   await page.waitForFunction(()=>document.querySelector('#activity-run-detail')?.textContent.includes('Editar documento del proyecto'))
   const detail=await page.$eval('#activity-run-detail',e=>e.textContent)
   assert.match(detail,/4 s/);assert.match(detail,/Tokens/);assert.match(detail,/Coste/);assert.match(detail,/No disponible/)
   detailFailed=true
   await page.waitForFunction(()=>document.querySelector('#activity-run-detail')?.textContent.includes('No se pudo leer'))
   await page.focus('#activity-run-detail button')
   for(let index=0;index<2;index++)await page.waitForResponse(response=>new URL(response.url()).pathname.endsWith('/activity/runs/aaaaaaaaaaaaaaaa')&&response.status()===503)
   assert.equal(await page.evaluate(()=>document.activeElement?.textContent),'Reintentar')
   detailFailed=false
   await page.waitForFunction(()=>document.querySelector('#activity-run-detail')?.textContent.includes('Editar documento del proyecto'))
  }finally{await browser.close()}
 })

test('external project sessions: metadata, honest status and workspace isolation',
 {skip:!process.env.CONSOLE_TEST_URL || !process.env.CONSOLE_BROWSER_MODULE,timeout:45000},async()=>{
  const {default:puppeteer}=await import(pathToFileURL(resolve(process.env.CONSOLE_BROWSER_MODULE)))
  const browser=await puppeteer.launch({executablePath:process.env.CONSOLE_BROWSER_EXECUTABLE,headless:true})
  const page=await browser.newPage();const requests=[]
  try{
   await page.setRequestInterception(true)
   page.on('request',request=>{
    const path=new URL(request.url()).pathname;requests.push(path)
    if(path.endsWith('/native-sessions')||path.endsWith('/native-sessions/cached')){
     const portal=path.includes('/portal/')
     request.respond({status:200,contentType:'application/json',body:JSON.stringify({status:'partial',complete:false,
      sessions:portal?[{id:'native-fixture',runtime:'codex',title:'Sesión externa <img src=x onerror="window.__nativeXss=1">',
       updated_at:1700000000,source:'native',read_only:true,status:'unconfirmed',role:null,parent_id:null}]:[],
      providers:[{runtime:'codex',status:portal?'ok':'unavailable',complete:portal,observed_at:1700000000},{runtime:'claude-code',status:'unsupported'}]})})
    }else request.continue()
   })
   await page.goto(process.env.CONSOLE_TEST_URL,{waitUntil:'networkidle0'})
   await page.waitForFunction(()=>document.querySelector('#workspace-select')?.options.length===2)
   await page.click('[data-view="sessions"]')
   await page.waitForSelector('#native-session-inventory .native-session-card',{timeout:7000})
   const text=await page.$eval('#native-session-inventory',e=>e.textContent)
   assert.match(text,/Sesión externa/);assert.match(text,/Estado no confirmado/);assert.match(text,/Solo lectura/)
   assert.match(text,/Claude Code.*sin descubrimiento/i)
   assert.equal(await page.$$eval('#native-session-inventory img',nodes=>nodes.length),0)
   assert.equal(await page.evaluate(()=>window.__nativeXss),undefined)
   assert.ok(!requests.some(p=>p.endsWith('/sessions/native-fixture')))
   assert.equal(await page.$eval('#send-button',e=>e.disabled),true)
   assert.equal(await page.$eval('#nav-sessions-count',e=>e.textContent),'≥ 1')
   if(process.env.CONSOLE_SCREENSHOTS){
    await mkdir(process.env.CONSOLE_SCREENSHOTS,{recursive:true})
    await page.screenshot({path:resolve(process.env.CONSOLE_SCREENSHOTS,'external-sessions.png'),fullPage:true})
   }
   await page.select('#workspace-select','billing')
   await page.click('[data-view="sessions"]')
   await page.waitForFunction(()=>document.querySelector('#native-session-inventory')?.textContent.includes('No se dispone de un inventario'))
   assert.equal(await page.$eval('#nav-sessions-count',e=>e.textContent),'—')
   assert.ok(!(await page.$eval('#native-session-inventory',e=>e.textContent)).includes('Sesión externa <img'))
  }finally{await browser.close()}
 })

test('shared console: session, chat, task notes, permissions and workspace isolation',
 {skip:!process.env.CONSOLE_TEST_URL || !process.env.CONSOLE_BROWSER_MODULE,timeout:120000},async()=>{
  const {default:puppeteer}=await import(pathToFileURL(resolve(process.env.CONSOLE_BROWSER_MODULE)))
  const browser=await puppeteer.launch({executablePath:process.env.CONSOLE_BROWSER_EXECUTABLE,headless:true})
  const page=await browser.newPage()
  try {
    await page.setViewport({width:1540,height:1050,deviceScaleFactor:1})
    const errors=[]
    page.on('pageerror',error=>errors.push(error.message))
    await page.goto(process.env.CONSOLE_TEST_URL,{waitUntil:'networkidle0'})
    await page.waitForFunction(()=>document.querySelector('#workspace-select')?.options.length===2,{timeout:7000})
    assert.equal(await page.$eval('#breadcrumb-project',e=>e.textContent),'Portal · datos de prueba')
    await page.click('#new-session-button')
    await page.waitForSelector('#session-dialog[open]',{timeout:7000})
    await page.type('#session-name','Portal piloto')
    await page.click('#session-create-submit')
    await page.waitForFunction(()=>document.querySelector('#chat-state')?.textContent.includes('Disponible'))
    const input='Hola <img src=x onerror="window.__consoleXss=1">'
    await page.type('#chat-input',input)
    await page.click('#send-button')
    await page.waitForFunction(()=>document.querySelector('#chat-messages')?.textContent.includes('Respuesta de prueba:'))
    assert.equal(await page.evaluate(()=>window.__consoleXss),undefined)
    assert.equal(await page.$$eval('#chat-messages img',e=>e.length),0)
    await page.type('#chat-input','ask-permission')
    await page.click('#send-button')
    await page.waitForSelector('.request-card')
    const allow=await page.$('.request-card button[data-decision="allow"]')
    assert.ok(allow)
    await allow.click()
    await page.waitForFunction(()=>document.querySelector('#chat-messages')?.textContent.includes('Decisión de prueba recibida.'))
    await page.click('[data-view="plans"]')
    await page.waitForSelector('#plans-content .plan-title-button',{visible:true})
    await page.click('#plans-content .plan-title-button')
    await page.waitForSelector('.kanban .task-card')
    const cards=await page.$$('.kanban .task-card')
    assert.equal(cards.length,4)
    const task=await page.$('.task-card[data-task="T-02"]')
    assert.ok(task);await task.click()
    await page.waitForSelector('#task-dialog[open]')
    await page.type('#comment-input','Nota privada del portal')
    await page.waitForFunction(()=>document.querySelector('#comment-submit')?.disabled===false&&document.querySelector('#task-title')?.textContent==='Aprobar o rechazar con motivo')
    await page.click('#comment-submit')
    await page.waitForFunction(()=>document.querySelector('#task-comments')?.textContent.includes('Nota privada del portal'))
    await page.keyboard.press('Escape')
    const out=process.env.CONSOLE_SCREENSHOTS
    if(out){await mkdir(out,{recursive:true});await page.screenshot({path:resolve(out,'plans-dark.png'),fullPage:true})}
    await page.select('#workspace-select','billing')
    await page.waitForFunction(()=>document.querySelector('#breadcrumb-project')?.textContent==='Facturación · datos de prueba')
    assert.ok(!(await page.$eval('#main',e=>e.textContent)).includes('Nota privada del portal'))
    await page.click('[data-view="sessions"]')
    assert.ok(!(await page.$eval('#chat-messages',e=>e.textContent)).includes('Respuesta de prueba:'))
    await page.select('#workspace-select','portal')
    await page.waitForFunction(()=>document.querySelector('#breadcrumb-project')?.textContent==='Portal · datos de prueba')
    await page.click('[data-view="sessions"]')
    await page.waitForSelector('.session-row')
    await page.click('.session-row')
    await page.waitForFunction(()=>document.querySelector('#chat-title')?.textContent==='Portal piloto')
    if(out)await page.screenshot({path:resolve(out,'session-dark.png'),fullPage:true})
    await page.click('#theme-button')
    assert.equal(await page.$eval('html',e=>e.dataset.theme),'light')
    await new Promise(resolve=>setTimeout(resolve,250))
    if(out)await page.screenshot({path:resolve(out,'session-light.png'),fullPage:true})
    await page.keyboard.down('Control');await page.keyboard.press('k');await page.keyboard.up('Control')
    await page.waitForSelector('#palette-dialog[open]')
    await page.keyboard.press('Escape')
    assert.equal(await page.$eval('#palette-dialog',e=>e.open),false)
    await page.setViewport({width:375,height:844,deviceScaleFactor:1})
    await page.click('#mobile-menu')
    await page.waitForSelector('.mobile-navigation[open]')
    await page.keyboard.press('Escape')
    const overflow=await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1)
    assert.equal(overflow,false)
    if(out)await page.screenshot({path:resolve(out,'session-mobile.png'),fullPage:true})
    assert.deepEqual(errors,[])
  } catch(error) {
    const diagnostic=await page.evaluate(()=>({toast:document.querySelector('#toast')?.textContent,auth:document.querySelector('#auth-message')?.textContent,title:document.title,dialogs:[...document.querySelectorAll('dialog')].map(d=>({id:d.id,open:d.open})),text:document.querySelector('#main')?.textContent.slice(-1200)})).catch(()=>({}))
    if(process.env.CONSOLE_SCREENSHOTS){await mkdir(process.env.CONSOLE_SCREENSHOTS,{recursive:true});await page.screenshot({path:resolve(process.env.CONSOLE_SCREENSHOTS,'failure.png'),fullPage:true});await writeFile(resolve(process.env.CONSOLE_SCREENSHOTS,'failure.json'),JSON.stringify(diagnostic,null,2))}
    console.log(JSON.stringify(diagnostic));throw error
  } finally {await browser.close()}
 })

test('shared console: local knowledge and project extensions are usable without external services',
 {skip:!process.env.CONSOLE_TEST_URL || !process.env.CONSOLE_BROWSER_MODULE,timeout:60000},async()=>{
  const {default:puppeteer}=await import(pathToFileURL(resolve(process.env.CONSOLE_BROWSER_MODULE)))
  const browser=await puppeteer.launch({executablePath:process.env.CONSOLE_BROWSER_EXECUTABLE,headless:true})
  const page=await browser.newPage()
  try{
    await page.goto(process.env.CONSOLE_TEST_URL,{waitUntil:'networkidle0'})
    await page.waitForFunction(()=>document.querySelector('#workspace-select')?.options.length===2)
    await page.click('[data-view="memory"]')
    await page.waitForFunction(()=>document.querySelector('#memory-content')?.textContent.includes('Motivo obligatorio del portal'),{timeout:12000})
    await page.click('.knowledge-item button')
    await page.waitForFunction(()=>document.querySelector('#memory-content')?.textContent.includes('El rechazo conserva un motivo verificable.'))
    await page.click('[data-view="integrations"]')
    await page.waitForFunction(()=>document.querySelector('#integrations-content')?.textContent.includes('portal-wiki'))
    assert.equal(await page.$eval('#view-banner',node=>!node.hidden&&node.textContent.includes('configuración')),false)
    await page.click('[data-view="catalog"]')
    await page.waitForFunction(()=>document.querySelector('#catalog-content')?.textContent.includes('portal-policy'),{timeout:12000})
    assert.equal(await page.$eval('#catalog-content',node=>node.textContent.includes('Private fixture instructions.')),false)
    await page.select('#workspace-select','billing')
    await page.waitForFunction(()=>document.querySelector('#breadcrumb-project')?.textContent==='Facturación · datos de prueba')
    await page.waitForFunction(()=>!document.querySelector('#catalog-content .loading'))
    assert.equal(await page.$eval('#catalog-content',node=>node.textContent.includes('portal-policy')),false)
    await page.click('[data-view="memory"]')
    await page.waitForFunction(()=>!document.querySelector('#memory-content .loading'))
    assert.equal(await page.$eval('#memory-content',node=>node.textContent.includes('Motivo obligatorio del portal')),false)
  }finally{await browser.close()}
 })

test('shared console: deep links, delayed responses and project selection remain scoped',
 {skip:!process.env.CONSOLE_TEST_URL || !process.env.CONSOLE_BROWSER_MODULE,timeout:60000},async()=>{
  const {default:puppeteer}=await import(pathToFileURL(resolve(process.env.CONSOLE_BROWSER_MODULE)))
  const browser=await puppeteer.launch({executablePath:process.env.CONSOLE_BROWSER_EXECUTABLE,headless:true})
  const page=await browser.newPage()
  try{
    await page.setViewport({width:1540,height:1050})
    await page.goto(process.env.CONSOLE_TEST_URL,{waitUntil:'networkidle0'})
    await page.waitForFunction(()=>document.querySelector('#workspace-select')?.options.length===2)
    assert.equal(await page.$eval('.mobile-navigation-close',node=>node.hidden),true)
    await page.click('[data-view="plans"]')
    await page.waitForSelector('#plans-content .plan-title-button',{visible:true})
    await page.click('#plans-content .plan-title-button')
    await page.waitForSelector('.kanban .task-card')
    const deepLink=page.url()
    await page.reload({waitUntil:'networkidle0'})
    await page.waitForSelector('.kanban .task-card',{visible:true,timeout:7000})
    assert.equal(page.url(),deepLink)
    await page.evaluate(()=>{
      const original=window.fetch.bind(window)
      window.fetch=async(input,options)=>{
        if(String(input).endsWith('/portal/plans')){
          const response=await original(input,{...options,signal:undefined})
          const data=await response.json()
          for(const row of data.iniciativas||[])row.titulo='PRIVATE LATE PORTAL RESPONSE'
          window.__latePortalStarted=true
          await new Promise(resolve=>setTimeout(resolve,1200))
          window.__latePortalReturned=true
          return new Response(JSON.stringify(data),{status:200})
        }
        return original(input,options)
      }
    })
    await page.click('[data-view="plans"]')
    await page.waitForFunction(()=>window.__latePortalStarted===true)
    await page.select('#workspace-select','billing')
    await page.waitForFunction(()=>document.querySelector('#breadcrumb-project')?.textContent==='Facturación · datos de prueba')
    await page.waitForFunction(()=>window.__latePortalReturned===true)
    assert.equal(await page.$eval('#main',node=>node.textContent.includes('PRIVATE LATE PORTAL RESPONSE')),false)
    assert.ok(page.url().includes('workspace=billing'))
    await page.select('#workspace-select','portal')
    await page.waitForFunction(()=>document.querySelector('#workspace-select')?.value==='portal')
    await page.click('#new-plan-button')
    await page.type('#idea-name','PRIVATE PORTAL IDEA')
    await page.keyboard.press('Escape')
    await page.select('#workspace-select','billing')
    await page.waitForFunction(()=>document.querySelector('#breadcrumb-project')?.textContent==='Facturación · datos de prueba')
    await page.click('#new-plan-button')
    assert.equal(await page.$eval('#idea-name',node=>node.value),'')
    await page.keyboard.press('Escape')
    await page.select('#workspace-select','portal')
    await page.waitForFunction(()=>document.querySelector('#breadcrumb-project')?.textContent==='Portal · datos de prueba')
    await page.click('#new-plan-button')
    assert.equal(await page.$eval('#idea-name',node=>node.value),'PRIVATE PORTAL IDEA')
  }finally{await browser.close()}
 })

test('shared console: delayed saved notes cannot replace another task comments',
 {skip:!process.env.CONSOLE_TEST_URL || !process.env.CONSOLE_BROWSER_MODULE,timeout:60000},async()=>{
  const {default:puppeteer}=await import(pathToFileURL(resolve(process.env.CONSOLE_BROWSER_MODULE)))
  const browser=await puppeteer.launch({executablePath:process.env.CONSOLE_BROWSER_EXECUTABLE,headless:true})
  const page=await browser.newPage()
  try{
    await page.goto(process.env.CONSOLE_TEST_URL,{waitUntil:'networkidle0'})
    await page.waitForFunction(()=>document.querySelector('#workspace-select')?.options.length===2)
    await page.click('[data-view="plans"]')
    await page.waitForSelector('#plans-content .plan-title-button',{visible:true})
    await page.click('#plans-content .plan-title-button')
    await page.waitForSelector('.task-card[data-task="T-02"]');await page.click('.task-card[data-task="T-02"]')
    await page.waitForFunction(()=>document.querySelector('#task-title')?.textContent==='Aprobar o rechazar con motivo')
    await page.evaluate(()=>{
      const original=window.fetch.bind(window);let written=false
      window.fetch=async(input,options)=>{
        const response=await original(input,options)
        if(String(input).endsWith('/tasks/T-02/comments')){
          if(options?.method==='POST')written=true
          else if(written){window.__notesRefreshStarted=true;await new Promise(resolve=>setTimeout(resolve,2200));window.__notesRefreshReturned=true}
        }
        return response
      }
    })
    await page.type('#comment-input','NOTE ONLY FOR T-02')
    await page.click('#comment-submit')
    await page.waitForFunction(()=>window.__notesRefreshStarted)
    await page.keyboard.press('Escape');await page.click('.task-card[data-task="T-03"]')
    await page.waitForFunction(()=>document.querySelector('#task-title')?.textContent==='Revisar la experiencia del equipo')
    await page.waitForFunction(()=>window.__notesRefreshReturned)
    assert.equal(await page.$eval('#task-comments',node=>node.textContent.includes('NOTE ONLY FOR T-02')),false)
  }finally{await browser.close()}
 })

test('shared console: a permission response lost before consumption can be recovered',
 {skip:!process.env.CONSOLE_TEST_URL || !process.env.CONSOLE_BROWSER_MODULE,timeout:60000},async()=>{
  const {default:puppeteer}=await import(pathToFileURL(resolve(process.env.CONSOLE_BROWSER_MODULE)))
  const browser=await puppeteer.launch({executablePath:process.env.CONSOLE_BROWSER_EXECUTABLE,headless:true})
  const page=await browser.newPage()
  try{
    await page.goto(process.env.CONSOLE_TEST_URL,{waitUntil:'networkidle0'})
    await page.waitForFunction(()=>document.querySelector('#workspace-select')?.options.length===2)
    await page.click('#new-session-button');await page.waitForSelector('#session-dialog[open]')
    await page.type('#session-name','Recover permission');await page.click('#session-create-submit')
    await page.waitForFunction(()=>document.querySelector('#chat-state')?.textContent.includes('Disponible'))
    await page.type('#chat-input','ask-permission');await page.click('#send-button')
    await page.waitForSelector('.request-card button[data-decision="allow"]')
    await page.evaluate(()=>{
      const original=window.fetch.bind(window)
      window.fetch=async(input,options)=>{
        if(String(input).endsWith('/answer')&&!window.__permissionLost){window.__permissionLost=true;return new Response(JSON.stringify({error:'service_unavailable'}),{status:503})}
        return original(input,options)
      }
    })
    await page.click('.request-card button[data-decision="allow"]')
    await page.waitForFunction(()=>window.__permissionLost)
    await page.click('#refresh-button')
    await page.waitForFunction(()=>[...document.querySelectorAll('.request-card button')].some(node=>!node.disabled),{timeout:8000})
    await page.click('.request-card button[data-decision="allow"]')
    await page.waitForFunction(()=>document.querySelector('#chat-messages')?.textContent.includes('Decisión de prueba recibida.'))
  }finally{await browser.close()}
 })

test('shared console: a request with a secret is allowed only after reading its exact text',
 {skip:!process.env.CONSOLE_TEST_URL || !process.env.CONSOLE_BROWSER_MODULE,timeout:300000},async()=>{
  const {default:puppeteer}=await import(pathToFileURL(resolve(process.env.CONSOLE_BROWSER_MODULE)))
  const browser=await puppeteer.launch({executablePath:process.env.CONSOLE_BROWSER_EXECUTABLE,headless:true})
  const page=await browser.newPage(),errors=[];page.on('pageerror',error=>errors.push(error.message))
  const secret='gh'+'p_'+'Ab1cD2eF3gH4iJ5kL6mN7oP8qR9sT0uV1wX2'
  const exact='deploy --key '+secret+'\nscp informe.pdf ana@h.example.com:/srv ⟨U+202E⟩'
  // Everything the page keeps: its markup, the text of its fields, its address and its storage.
  const kept=()=>page.evaluate(value=>[document.documentElement.outerHTML,...[...document.querySelectorAll('input,textarea,select')].map(node=>node.value),
   location.href,document.title,JSON.stringify(history.state),JSON.stringify({...localStorage}),JSON.stringify({...sessionStorage})].some(text=>String(text).includes(value)),secret)
  const create=async name=>{
    await page.click('#new-session-button');await page.waitForSelector('#session-dialog[open]')
    await page.type('#session-name',name);await page.click('#session-create-submit')
    await page.waitForFunction(title=>document.querySelector('#chat-title')?.textContent===title&&document.querySelector('#chat-state')?.textContent.includes('Disponible'),{},name)
  }
  const ask=async text=>{await page.type('#chat-input',text);await page.click('#send-button');await page.waitForSelector('.request-card')}
  const labels=()=>page.$$eval('.request-card button',nodes=>nodes.map(node=>node.textContent.trim()))
  const tabTo=async label=>{
    for(let step=0;step<80;step++){
      if(await page.evaluate(text=>document.activeElement?.closest('.request-card')&&document.activeElement.textContent.trim()===text,label))return
      await page.keyboard.press('Tab')
    }
    assert.fail('not reachable with the keyboard: '+label)
  }
  const idle=()=>page.waitForFunction(()=>!document.querySelector('.request-card')&&document.querySelector('#chat-state')?.textContent.includes('Disponible'))
  try{
    await page.goto(process.env.CONSOLE_TEST_URL,{waitUntil:'networkidle0'})
    await page.waitForFunction(()=>document.querySelector('#workspace-select')?.options.length===2)
    await create('Otra sesion');await create('Texto exacto')

    await ask('ask-home')
    assert.deepEqual(await labels(),['Permitir una vez','Rechazar'])
    assert.match(await page.$eval('.request-card pre',node=>node.textContent),/ana@h\.example\.com/)
    await page.click('.request-card button[data-decision="allow"]');await idle()

    await ask('ask-secret')
    assert.deepEqual(await labels(),['Mostrar completa','Rechazar'])
    assert.match(await page.$eval('.request-card [role="status"]',node=>node.textContent),/secreto.*Mostrar completa/)
    assert.equal(await kept(),false)
    await tabTo('Mostrar completa');await page.keyboard.press('Enter')
    await page.waitForSelector('.request-original')
    assert.equal(await page.evaluate(()=>document.activeElement?.classList.contains('request-original')),true)
    assert.ok((await page.$$eval('.request-original pre',nodes=>nodes.map(node=>node.innerText))).includes(exact))
    assert.match(await page.$eval('.request-original',node=>node.textContent),/Puede contener contraseñas/)
    assert.deepEqual(await labels(),['Permitir una vez','Rechazar'])
    if(process.env.CONSOLE_SCREENSHOTS)await(await page.$('.request-card')).screenshot({path:resolve(process.env.CONSOLE_SCREENSHOTS,'exact-request.png')})
    await tabTo('Permitir una vez');await page.keyboard.press('Enter')
    await idle()
    assert.equal(await kept(),false,'the exact text leaves the page when deciding')

    await ask('ask-secret');await page.click('.request-card button.primary');await page.waitForSelector('.request-original')
    assert.equal(await kept(),true)
    const open=async title=>{
      await page.evaluate(text=>[...document.querySelectorAll('#session-list button')].find(node=>node.textContent.includes(text)).click(),title)
      await page.waitForFunction(text=>document.querySelector('#chat-title')?.textContent===text,{},title)
    }
    await open('Otra sesion')
    assert.equal(await kept(),false,'the exact text leaves the page when changing session')
    await open('Texto exacto');await page.waitForSelector('.request-card')
    assert.deepEqual(await labels(),['Mostrar completa','Rechazar'])
    assert.equal(await kept(),false)
    await page.click('.request-card button[data-decision="deny"]');await idle()

    // Long options: whole on the page, answered directly and with the keyboard.
    const long='Copiar  la carpeta de datos\n'.repeat(60)+'y borrar la original'
    await ask('ask-options')
    assert.deepEqual(await labels(),['Enviar respuesta','Cancelar solicitud'])
    assert.equal(await page.$('.request-card select'),null)
    const painted=await page.$$eval('.request-card .request-text',nodes=>nodes.map(node=>({text:node.innerText,cut:node.scrollHeight>node.clientHeight+1||node.scrollWidth>node.clientWidth+1})))
    for(const text of ['¿Qué hago con los datos?','Datos','No tocar nada','Se queda como está',long,'No se puede deshacer'])
      assert.ok(painted.some(row=>row.text===text&&!row.cut),'whole on the page: '+text.slice(0,30))
    if(process.env.CONSOLE_SCREENSHOTS)await(await page.$('.request-card')).screenshot({path:resolve(process.env.CONSOLE_SCREENSHOTS,'options.png')})
    await page.evaluate(()=>{const original=window.fetch.bind(window);window.__fetch=original
      window.fetch=async(input,options)=>{if(String(input).endsWith('/answer'))window.__answer=JSON.parse(options.body);return original(input,options)}})
    await page.focus('.request-card input[type="radio"]');await page.keyboard.press('ArrowDown')
    assert.equal(await page.evaluate(()=>document.getElementById(document.activeElement.getAttribute('aria-describedby')).textContent.includes('No se puede deshacer')),true)
    await tabTo('Enviar respuesta');await page.keyboard.press('Enter');await idle()
    assert.deepEqual(await page.evaluate(()=>window.__answer.response),{answers:{'q-0':long}})

    // The decision is accepted and the reading that follows fails: the exact text is not on the page any more.
    await ask('ask-secret');await page.click('.request-card button.primary');await page.waitForSelector('.request-original')
    assert.equal(await kept(),true)
    await page.evaluate(()=>{const original=window.__fetch;let decided=false
      window.fetch=async(input,options)=>{
        if(decided)return new Response(JSON.stringify({error:'service_unavailable'}),{status:503})
        const response=await original(input,options);if(String(input).endsWith('/answer')){decided=true;window.__decided=response.status}
        return response}})
    await page.click('.request-card button[data-decision="deny"]')
    await page.waitForFunction(()=>window.__decided===200&&!document.querySelector('.request-original'))
    assert.equal(await kept(),false,'the exact text leaves the page even if the state cannot be read')
    await page.evaluate(()=>{window.fetch=window.__fetch});await page.click('#refresh-button');await idle()
    assert.deepEqual(errors,[])
  }finally{await browser.close()}
 })

test('shared console: optional source failures and preserved stale figures are visible',
 {skip:!process.env.CONSOLE_TEST_URL || !process.env.CONSOLE_BROWSER_MODULE,timeout:60000},async()=>{
  const {default:puppeteer}=await import(pathToFileURL(resolve(process.env.CONSOLE_BROWSER_MODULE)))
  const browser=await puppeteer.launch({executablePath:process.env.CONSOLE_BROWSER_EXECUTABLE,headless:true})
  const page=await browser.newPage()
  try{
    await page.goto(process.env.CONSOLE_TEST_URL,{waitUntil:'networkidle0'})
    await page.waitForFunction(()=>document.querySelector('#overview-content .attention-phrase')?.textContent==='Nada pendiente de ti.')
    await page.evaluate(()=>{
      const original=window.fetch.bind(window)
      window.fetch=async(input,options)=>{
        const response=await original(input,options),path=String(input)
        if(!response.ok)return response
        if(path.endsWith('/portal/plans')){
          const value=await response.json();value.status='partial';value.complete=false;value.freshness={state:'refresh_failed',age_seconds:30}
          value.atencion={...value.atencion,completa:false,frase:'No se puede decir si hay algo pendiente de ti: falta algo por leer.'}
          return new Response(JSON.stringify(value),{status:200})
        }
        if(path.endsWith('/portal/integrations')){
          const value=await response.json();value.integrations={status:'invalid',bindings:[],diagnostics:['invalid_configuration']};value.memory_services=[{status:'invalid_configuration'}]
          return new Response(JSON.stringify(value),{status:200})
        }
        if(path.endsWith('/portal/activity')){
          const value=await response.json();value.status='unavailable';value.reason='invalid_history';return new Response(JSON.stringify(value),{status:200})
        }
        return response
      }
    })
    await page.click('#refresh-button')
    await page.waitForFunction(()=>document.querySelector('#view-banner')?.hidden===false&&document.querySelector('#view-banner')?.textContent.includes('anterior'),{timeout:7000})
    assert.ok((await page.$eval('#overview-content .attention-phrase',node=>node.textContent)).includes('No se puede decir'))
    await page.click('[data-view="integrations"]')
    await page.waitForFunction(()=>document.querySelector('#view-banner')?.hidden===false&&document.querySelector('#view-banner')?.textContent.includes('configuración'),{timeout:7000})
    await page.click('[data-view="activity"]')
    await page.waitForFunction(()=>document.querySelector('#view-banner')?.hidden===false&&document.querySelector('#view-banner')?.textContent.includes('historial'),{timeout:7000})
    await page.click('[data-view="integrations"]')
    await page.waitForFunction(()=>document.querySelector('#view-banner')?.hidden===false&&document.querySelector('#view-banner')?.textContent.includes('configuración'),{timeout:7000})
    await page.click('[data-view="overview"]')
    await page.waitForFunction(()=>document.querySelector('#view-banner')?.hidden===false&&document.querySelector('#view-banner')?.textContent.includes('anterior'),{timeout:7000})
    await page.click('[data-view="activity"]')
    await page.waitForFunction(()=>document.querySelector('#view-banner')?.hidden===false&&document.querySelector('#view-banner')?.textContent.includes('historial'),{timeout:7000})
  }finally{await browser.close()}
 })

test('shared console: invalid optional configuration and activity are distinguished from empty data',
 {skip:!process.env.CONSOLE_TEST_URL || !process.env.CONSOLE_BROWSER_MODULE,timeout:60000},async()=>{
  const {default:puppeteer}=await import(pathToFileURL(resolve(process.env.CONSOLE_BROWSER_MODULE)))
  const browser=await puppeteer.launch({executablePath:process.env.CONSOLE_BROWSER_EXECUTABLE,headless:true})
  const page=await browser.newPage()
  try{
    await page.goto(process.env.CONSOLE_TEST_URL,{waitUntil:'networkidle0'})
    await page.waitForFunction(()=>document.querySelector('#workspace-select')?.options.length===2)
    await page.evaluate(()=>{
      const original=window.fetch.bind(window)
      window.fetch=async(input,options)=>{
        const response=await original(input,options),path=String(input)
        if(path.endsWith('/portal/integrations')){
          const value=await response.json();value.integrations={status:'invalid',bindings:[]};value.memory_services=[{status:'invalid_configuration'}]
          return new Response(JSON.stringify(value),{status:200})
        }
        if(path.endsWith('/portal/activity')){
          const value=await response.json();value.status='unavailable';value.reason='invalid_history';return new Response(JSON.stringify(value),{status:200})
        }
        return response
      }
    })
    await page.click('[data-view="integrations"]')
    await page.waitForFunction(()=>document.querySelector('#view-banner')?.hidden===false&&document.querySelector('#view-banner')?.textContent.includes('configuración'),{timeout:7000})
    await page.click('[data-view="activity"]')
    await page.waitForFunction(()=>document.querySelector('#view-banner')?.hidden===false&&document.querySelector('#view-banner')?.textContent.includes('historial'),{timeout:7000})
  }finally{await browser.close()}
 })

