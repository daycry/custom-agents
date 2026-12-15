import {expect,test} from '@playwright/test'
import {openConsole,origin} from './fixtures/console-routes.mjs'

const own=['Portal','Facturas','Informes'].map((title,index)=>({id:'s'+(index+1),title,runtime:'codex',status:'idle',updated_at:'2026-12-11T12:50:00Z',native_id:'n'+index}))
const detail=session=>({...session,messages:[],events:[],pending:[],capabilities:{},can_resume:false,can_disconnect:false})
const outside=Array.from({length:30},(_,index)=>({id:'ext-'+index,runtime:'claude-code',title:'Externa '+index,updated_at:1700000000+index,created_at:1700000000,source:'native',read_only:true,status:'unconfirmed'}))
const inventory=complete=>({status:complete?'ok':'partial',complete,sessions:outside,providers:[{runtime:'claude-code',status:complete?'ok':'partial',complete,observed_at:1700000000}],freshness:{state:'current'}})
const replies=complete=>({sessions:{sessions:own},'native-sessions':inventory(complete),'native-sessions/cached':inventory(complete),
 ...Object.fromEntries(own.map(session=>['sessions/'+session.id,detail(session)]))})

test.use({serviceWorkers:'block'})

test('E2E-05 · CA-05 · Inicio y Sesiones muestran el mismo recuento con su mínimo',async ({page})=>{
 await openConsole(page,{view:'overview',responses:replies(false)})
 const count=page.locator('#nav-sessions-count')
 await expect(count).toHaveText('≥ 33')
 await page.getByRole('navigation',{name:'Centro de trabajo'}).getByRole('button',{name:/^Sesiones/}).click()
 await expect(page.getByRole('heading',{name:'Conversaciones que puedes continuar aquí'})).toBeVisible()
 await expect(count).toHaveText('≥ 33')
})

test('E2E-05 · CA-06 · los dos bloques llevan sus títulos llanos',async ({page})=>{
 await openConsole(page,{view:'sessions',responses:replies(true)})
 await expect(page.getByRole('heading',{name:'Conversaciones que puedes continuar aquí'})).toBeVisible()
 await expect(page.locator('#native-session-inventory').getByText('Encontradas en otras aplicaciones · solo consulta')).toBeVisible()
})

test('E2E-05 · CA-07 · el vacío por filtro no invita a abrir sesión y Quitar filtro devuelve el foco',async ({page})=>{
 await openConsole(page,{view:'sessions',responses:replies(true)})
 const search=page.getByRole('searchbox',{name:'Buscar sesión'})
 await search.fill('zzz')
 const list=page.locator('#session-list')
 await expect(list.getByText('No hay conversaciones con ese título')).toBeVisible()
 await expect(list.getByText(/Abre una sesión/)).toHaveCount(0)
 await list.getByRole('button',{name:'Quitar filtro'}).click()
 await expect(search).toHaveValue('')
 await expect(search).toBeFocused()
 await expect(list.getByRole('button',{name:/^Portal/})).toBeVisible()
 await expect(list.getByRole('button',{name:/^Informes/})).toBeVisible()
})

test('E2E-05 · CA-25 · con 30 externas el primer bloque es el propio y los ID van plegados',async ({page})=>{
 await openConsole(page,{view:'sessions',responses:replies(true)})
 const order=await page.evaluate(()=>{
  const own=document.querySelector('#session-list'),outside=document.querySelector('#native-session-inventory')
  return Boolean(own.compareDocumentPosition(outside)&Node.DOCUMENT_POSITION_FOLLOWING)
 })
 expect(order).toBe(true)
 const first=page.locator('#session-list button').first()
 await first.focus()
 await page.keyboard.press('Tab')
 await expect(page.locator('#session-list button').nth(1)).toBeFocused()
 const folded=page.locator('#native-session-inventory details')
 await expect(folded).toHaveCount(30)
 await expect(folded.first().locator('summary')).toHaveText('Datos técnicos')
 await expect(page.locator('#native-session-inventory code:visible')).toHaveCount(0)
 await page.screenshot({path:test.info().outputPath('E2E-05-30-externas.png'),fullPage:true})
})
