import {expect,test} from '@playwright/test'
import {openConsole} from './fixtures/console-routes.mjs'

const bound={id:'tracker',purpose:'task-tracking',adapter:{kind:'skill',name:'jira-sync',origin:'bundle'},events:['task.started'],capabilities:['task.read']}
const reply=(estado,archivo,valida,extra={})=>({integrations:{status:'declared',bindings:[],diagnostics:[]},memory_services:[],source:'project_declarations',execution:'not_run',
 estado:{estado,archivo,archivos:archivo?[archivo]:[],valida,conexion:'sin_comprobar'},...extra})

test.use({serviceWorkers:'block'})

test('E2E-06 · CA-12 · sin servicios declarados',async ({page})=>{
 await openConsole(page,{view:'integrations',responses:{integrations:reply('sin_servicios',null,null)}})
 await expect(page.getByRole('heading',{name:'Sin servicios declarados'})).toBeVisible()
})

test('E2E-06 · CA-12 · servicios desactivados',async ({page})=>{
 await openConsole(page,{view:'integrations',responses:{integrations:reply('desactivados','.claude/integrations.json',true)}})
 await expect(page.getByRole('heading',{name:'Servicios desactivados'})).toBeVisible()
})

test('E2E-06 · CA-12 · configuración ilegible con Reintentar lectura y sin invitación a conectar',async ({page})=>{
 await openConsole(page,{view:'integrations',responses:{integrations:reply('ilegible','.claude/integrations.json',false,{integrations:{status:'invalid',bindings:[],diagnostics:[{code:'invalid_json'}]}})}})
 await expect(page.getByText('Configuración ilegible · revisa .claude/integrations.json')).toBeVisible()
 await expect(page.getByRole('button',{name:'Reintentar lectura'})).toBeVisible()
 await expect(page.getByRole('button',{name:'Preparar configuración en una conversación'})).toHaveCount(0)
 await expect(page.getByText(/Puedes conectar/)).toHaveCount(0)
})

test('E2E-06 · CA-13 · la tarjeta task.read, la ayuda y el borrador sin envío',async ({page})=>{
 const seen=[]
 await openConsole(page,{view:'integrations',seen,responses:{integrations:reply('configurados','.claude/integrations.json',true,{integrations:{status:'declared',bindings:[bound],diagnostics:[]}})}})
 const body=page.locator('#integrations-content')
 await expect(body.getByRole('heading',{name:'Entornos y servicios configurados'})).toBeVisible()
 await expect(body.getByText('Declarado en el proyecto · conexión sin comprobar')).toBeVisible()
 await expect(body.getByText('Permite solicitar lectura de tareas')).toBeVisible()
 expect(await body.innerText()).not.toMatch(/puerto común|\bcore\b/i)
 await body.getByRole('button',{name:'¿Qué se ha comprobado?'}).click()
 await expect(body.getByText(/Archivo leído: \.claude\/integrations\.json/)).toBeVisible()
 await expect(body.getByText(/No se ha probado la conexión/)).toBeVisible()
 await body.getByRole('button',{name:'Preparar configuración en una conversación'}).click()
 await expect(page.getByRole('dialog').locator('#session-name')).toHaveValue('Preparar configuración')
 expect(seen.filter(entry=>entry.startsWith('POST'))).toEqual([])
 await page.screenshot({path:test.info().outputPath('E2E-06-ayuda-y-borrador.png'),fullPage:true})
})
