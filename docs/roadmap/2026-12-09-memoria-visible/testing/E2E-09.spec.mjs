import {join} from 'node:path'
import {fileURLToPath} from 'node:url'
import {expect,test} from '@playwright/test'
import {openConsole as openFixture} from './fixtures/console-routes.mjs'

const repo=process.env.QA_REPO_ROOT||fileURLToPath(new URL('../../../..',import.meta.url))
const assets=join(repo,'skills/plugin-panel/assets')
const origin='http://127.0.0.1'
const run={key16:'0123456789abcdef',runtime:'codex',role:'implementer',scope:'subagent',estado:'en_curso'}
const detailPath='/api/workspaces/fixture/activity/runs/'+run.key16

test.use({serviceWorkers:'block'})

async function openExecution(page,{fails=false}={}){
 await page.clock.install({time:new Date('2026-12-11T12:53:00Z')})
 await page.clock.pauseAt(new Date('2026-12-11T12:54:00Z'))
 const responses={
  '/api/workspaces':{workspaces:[{id:'fixture',name:'Proyecto de prueba'}]},
  '/api/workspaces/fixture/activity':{status:'ok',runs:[run]},
  '/api/workspaces/fixture/sessions':{sessions:[]},
 }
 await page.context().route('**/*',route=>{
  const url=new URL(route.request().url())
  if(url.origin!==origin)return route.abort()
  if(url.pathname===detailPath)return fails
   ?route.fulfill({status:503,json:{error:'service_unavailable'}})
   :route.fulfill({json:{run}})
  if(Object.hasOwn(responses,url.pathname))return route.fulfill({json:responses[url.pathname]})
  if(url.pathname==='/')return route.fulfill({path:join(assets,'control-center.html')})
  if(/^\/assets\/(?:control-center\.(?:css|js)|console-(?:context|dom|plans|sessions)\.js)$/.test(url.pathname))
   return route.fulfill({path:join(assets,url.pathname.slice('/assets/'.length))})
  return route.abort()
 })
 await page.goto(origin+'/#workspace=fixture&view=activity')
 const opener=page.getByRole('button',{name:'Ver ejecución',exact:true})
 await expect(opener).toBeVisible()
 await opener.focus()
 await opener.press('Enter')
 const heading=page.getByRole('heading',{name:fails?'No se pudo leer esta ejecución':'Detalle de ejecución',exact:true})
 await expect(heading).toBeVisible()
 return {opener,heading}
}

test('E2E-09 · T-06 · abrir el detalle lleva el foco a su encabezado',async ({page})=>{
 const {heading}=await openExecution(page)
 await expect(heading).toBeFocused()
})

test('E2E-09 · T-06 · Escape cierra el detalle y devuelve el foco',async ({page})=>{
 const {opener,heading}=await openExecution(page)
 await page.keyboard.press('Escape')
 await expect(heading).toBeHidden()
 await expect(opener).toBeFocused()
})

test('E2E-09 · T-06 · Escape devuelve el foco tras un reintento fallido',async ({page})=>{
 const {opener,heading}=await openExecution(page,{fails:true})
 const retry=page.getByRole('button',{name:'Reintentar',exact:true})
 await expect(retry).toBeVisible()
 const retryResponse=page.waitForResponse(response=>new URL(response.url()).pathname===detailPath)
 await retry.focus()
 await retry.press('Enter')
 await (await retryResponse).finished()
 await expect(heading).toBeVisible()
 await page.keyboard.press('Escape')
 await expect(heading).toBeHidden()
 await expect(opener).toBeFocused()
})

const managed=(updated)=>['Portal','Facturas','Informes'].map((title,index)=>({id:'s'+(index+1),title,runtime:'codex',status:'idle',updated_at:updated,native_id:'n'+index}))
const detailOf=session=>({...session,messages:[],events:[],pending:[],capabilities:{},can_resume:false,can_disconnect:false})

async function openSessions(page,state){
 await page.clock.install({time:new Date('2026-12-11T12:53:00Z')})
 const responses={sessions:()=>({sessions:managed(state.updated)}),'native-sessions':{status:'ok',complete:true,sessions:[],providers:[]}}
 for(const id of ['s1','s2','s3'])responses['sessions/'+id]=()=>detailOf(managed(state.updated).find(session=>session.id===id))
 await openFixture(page,{view:'sessions',responses})
 await expect(page.locator('#session-list').getByRole('button',{name:/^Portal/})).toBeVisible()
}

test('E2E-09 · T-20 · la elegida lleva aria-current y cada nombre incluye título, entorno, estado y antigüedad',async ({page})=>{
 await openSessions(page,{updated:'2026-12-11T12:50:00Z'})
 const rows=page.locator('#session-list button.session-row')
 await expect(rows.first()).toHaveAttribute('aria-current','true')
 await expect(rows.nth(1)).not.toHaveAttribute('aria-current','true')
 await expect(rows.nth(1)).toHaveAccessibleName(/^Facturas · Codex · Disponible · hace /)
})

test('E2E-09 · T-20 · un sondeo que renueva la lista deja el foco en la tercera conversación sin desplazar la página',async ({page})=>{
 const state={updated:'2026-12-11T12:50:00Z'}
 await openSessions(page,state)
 const third=page.locator('#session-row-s3')
 await third.focus()
 const before=await page.evaluate(()=>window.scrollY)
 state.updated='2026-12-11T12:52:00Z'
 await page.clock.runFor(2500)
 await expect(third).toBeFocused()
 expect(await page.evaluate(()=>window.scrollY)).toBe(before)
})
