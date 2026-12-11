import {join} from 'node:path'
import {fileURLToPath} from 'node:url'
import {expect,test} from '@playwright/test'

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
