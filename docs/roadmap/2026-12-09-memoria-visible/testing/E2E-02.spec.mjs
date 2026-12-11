import {expect} from '@playwright/test'
import {test} from './fixtures/memory-fixture.mjs'

test.use({serviceWorkers:'block'})

function entry(view,title){
 return view.getByRole('article').filter({hasText:title}).getByRole('button',{name:'Leer la entrada'})
}

function trackDetailRequests(page,endpoint){
 const requests=[]
 const workspaceApi=new URL('.',endpoint).href
 const capture=request=>{
  if(request.url().startsWith(workspaceApi)&&(request.method()!=='GET'||request.url()!==endpoint))requests.push(request)
 }
 page.on('request',capture)
 return async()=>{
  page.off('request',capture)
  expect(requests.length).toBeGreaterThan(0)
  expect(requests.length).toBeLessThanOrEqual(2)
  let bytes=0
  for(const request of requests){
   const response=await request.response()
   expect(response?.ok()).toBe(true)
   bytes+=(await response.body()).length
  }
  expect(bytes).toBeLessThanOrEqual(64*1024)
 }
}

test('E2E-02 · CA-05..CA-08 · abre la vigente desde la sucesión y muestra las citas exactas',async({page,memory},info)=>{
 await memory.open()
 const openEntry=entry(memory.view,'Caché anterior')
 await expect(openEntry).toBeVisible()
 const checkFirst=trackDetailRequests(page,memory.endpoint)
 await openEntry.click()
 const successor=memory.view.getByRole('link',{name:/fixture\.DECISION\.b/i})
 await expect(successor).toBeVisible()
 const text=await memory.view.innerText()
 expect(text).toMatch(/^\s*Sustituida por fixture\.DECISION\.b \(vigente\)/i)
 expect(text).toContain('Conserva el resultado anterior.')
 await expect(memory.view).toContainText('Lectura con cita exacta')
 await expect(memory.view).not.toContainText('Lectura por palabras del titular')
 await checkFirst()
 await memory.view.screenshot({path:info.outputPath('detalle-a.png')})

 const checkSuccessor=trackDetailRequests(page,memory.endpoint)
 await successor.click()
 await expect(memory.view).toContainText('Comprueba la generación de la caché.')
 await expect(memory.view).toContainText(/versión\s*2/i)
 await expect(memory.view).toContainText('knowledge-curator')
 await expect(memory.view).toContainText('2026-10-13')
 await expect(memory.view).toContainText(/sin sesiones que la citen/i)
 await checkSuccessor()
 await memory.view.screenshot({path:info.outputPath('detalle-b.png')})
})

test('E2E-02 · CA-05 y CA-07 · declara la ausencia de curación y citas en legacy',async({memory})=>{
 await memory.open()
 await entry(memory.view,'Déjà vu heredado').click()
 await expect(memory.view.getByRole('button',{name:'Volver a memoria'})).toBeVisible()
 await expect(memory.view).toContainText(/curación[^\p{L}]*sin datos/iu)
 await expect(memory.view).not.toContainText(/knowledge-curator|aprobaci[oó]n[^\d]*2026-10-12/i)
 await expect(memory.view).toContainText(/sin sesiones que la citen/i)
})

test('E2E-02 · CA-08 · el detalle extenso respeta el tope y anuncia el recorte',async({page,memory})=>{
 await memory.open()
 const openEntry=entry(memory.view,'Caché extensa')
 await expect(openEntry).toBeVisible()
 const check=trackDetailRequests(page,memory.endpoint)
 await openEntry.click()
 await expect(memory.view.getByRole('button',{name:'Volver a memoria'})).toBeVisible()
 await check()
 await expect(memory.view).toContainText(/recortad[oa]/i)
})
