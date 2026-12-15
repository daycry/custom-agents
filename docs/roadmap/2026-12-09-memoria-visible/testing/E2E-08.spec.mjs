import {join} from 'node:path'
import {fileURLToPath} from 'node:url'
import {expect,test} from '@playwright/test'

const repo=process.env.QA_REPO_ROOT||fileURLToPath(new URL('../../../..',import.meta.url))
const assets=join(repo,'skills/plugin-panel/assets')
const origin='http://127.0.0.1'
const observed_at='2026-12-11T09:17:23Z'
const reading=/^Cartera leída a las 09:17(?::23)?$/

test.use({serviceWorkers:'block',timezoneId:'UTC'})

async function openConsole(page,view){
 const scopes={
  plans:{status:'ok',complete:true,iniciativas:[],observed_at},
  activity:{status:'ok'},sessions:{sessions:[]},runtimes:{runtimes:[]},
  'native-sessions/cached':{status:'ok',complete:true,sessions:[]},
  integrations:{},catalog:{status:'ok'},
 }
 await page.clock.setFixedTime(new Date('2026-12-11T12:53:40Z'))
 await page.context().route('**/*',route=>{
  const url=new URL(route.request().url())
  if(url.origin!==origin)return route.abort()
  if(url.pathname==='/api/workspaces')return route.fulfill({json:{workspaces:[{id:'fixture',name:'Proyecto de prueba'}]}})
  const scope=url.pathname.match(/^\/api\/workspaces\/fixture\/(.+)$/)?.[1]
  if(Object.hasOwn(scopes,scope))return route.fulfill({json:scopes[scope]})
  if(url.pathname==='/')return route.fulfill({path:join(assets,'control-center.html')})
  if(/^\/assets\/(?:control-center\.(?:css|js)|console-(?:context|dom|plans|sessions)\.js)$/.test(url.pathname))
   return route.fulfill({path:join(assets,url.pathname.slice('/assets/'.length))})
  return route.abort()
 })
 await page.goto(origin+'/#workspace=fixture&view='+view)
}

test('E2E-08 · CA-24 · ayuda por teclado, Escape y navegación',async ({page})=>{
 await openConsole(page,'overview')
 const help=page.getByRole('button',{name:'Cómo empezar'})
 await help.focus()
 await page.keyboard.press('Enter')
 const dialog=page.locator('#help-dialog')
 const goals=dialog.getByRole('listitem')
 await expect(goals).toHaveCount(5)
 await expect(goals.locator('strong')).toHaveText(['Continuar una conversación','Comprobar una operación',
  'Buscar una decisión','Ver servicios configurados','Encontrar un procedimiento'])
 await expect(goals.getByRole('button',{name:'Ir a la sección'})).toHaveCount(5)
 for(const goal of await goals.all())await expect(goal.locator('p')).not.toBeEmpty()
 await page.screenshot({path:test.info().outputPath('E2E-08-ayuda.png'),fullPage:true})
 await page.keyboard.press('Escape')
 await expect(help).toBeFocused()
 await expect(page).toHaveURL(/view=overview/)
 await page.keyboard.press('Enter')
 await goals.nth(1).getByRole('button').press('Enter')
 await expect(dialog).not.toBeVisible()
 await expect(page).toHaveURL(/view=activity/)
})

for(const view of ['overview','plans']){
 test('E2E-08 · T-07 · '+view+' muestra la hora de cartera',async ({page})=>{
  await openConsole(page,view)
  await expect(page.getByRole('contentinfo').locator('#last-observed')).toHaveText(reading)
  await expect(page).toHaveURL(origin+'/#workspace=fixture&view='+view)
 })
}

for(const [view,label] of [['activity','Actividad'],['integrations','Integraciones'],['catalog','Capacidades']]){
 test('E2E-08 · T-07 · '+label+' deja de mostrar la hora de Planes',async ({page})=>{
  await openConsole(page,'plans')
  const footer=page.getByRole('contentinfo')
  await expect(footer).toContainText('09:17')
  const response=page.waitForResponse(reply=>new URL(reply.url()).pathname==='/api/workspaces/fixture/'+view)
  const nav=page.getByRole('navigation',{name:'Centro de trabajo'}).getByRole('button',{name:label,exact:true})
  await nav.click()
  await response
  await expect(nav).toHaveAttribute('aria-current','page')
  await expect(footer).not.toContainText(/Cartera leída|09:17/)
  await expect(page).toHaveURL(origin+'/#workspace=fixture&view='+view)
 })
}
