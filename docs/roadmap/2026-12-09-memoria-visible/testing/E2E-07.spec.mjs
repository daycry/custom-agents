import {expect,test} from '@playwright/test'
import {openConsole} from './fixtures/console-routes.mjs'

const catalog=(extra={})=>({status:'ok',complete:true,
 agents:[{name:'analyst',description:'Toma requisitos'}],skills:[{name:'tdd',description:'Rojo y verde'}],commands:[{name:'dev-cycle',description:'Ciclo'}],
 tools:['Read'],hooks:[{handler:'guard',event:'PostToolUse',runtime:'claude-code'}],
 extensions:{pieces:[
  {id:'p1',name:'my-agent',kind:'agent',scope:'project',runtime:'claude-code',source:'project/.claude/agents/my-agent.md',description:'Propio'},
  {id:'p2',name:'srv',kind:'mcp',scope:'project',runtime:'opencode',source:'project/opencode.json',description:'Servidor'},
  {id:'p3',name:'tdd',kind:'skill',scope:'project',runtime:'claude-code',source:'project/.claude/skills/tdd/SKILL.md',description:'Mi tdd'}],
  conflicts:[{runtime:'claude-code',kind:'invocable',name:'tdd',ids:['p3'],bundled_source:'skills/tdd/SKILL.md',
   procedencias:[{ambito:'bundle',entorno:'claude-code',fuente:'skills/tdd/SKILL.md'},{ambito:'project',entorno:'claude-code',fuente:'project/.claude/skills/tdd/SKILL.md'}]}]},...extra})

test.use({serviceWorkers:'block'})

test('E2E-07 · CA-15 · título y tres grupos con sus nombres exactos',async ({page})=>{
 await openConsole(page,{view:'catalog',responses:{catalog:catalog()}})
 const body=page.locator('#catalog-content')
 await expect(body.getByRole('heading',{name:'Qué puedes usar en este proyecto'})).toBeVisible()
 for(const name of ['Especialistas','Procedimientos y comandos','Herramientas y automatizaciones'])
  await expect(body.getByRole('heading',{name,exact:true})).toBeVisible()
 await expect(body.locator('.kind-pill').first()).not.toHaveClass(/badge|disconnected/)
 await page.screenshot({path:test.info().outputPath('E2E-07-grupos.png'),fullPage:true})
})

test('E2E-07 · CA-16 · ámbito, entorno, tipo y buscador se combinan y Quitar filtros restablece',async ({page})=>{
 await openConsole(page,{view:'catalog',responses:{catalog:catalog()}})
 const body=page.locator('#catalog-content')
 await page.locator('#catalog-filter-scope').selectOption('project')
 await page.locator('#catalog-filter-runtime').selectOption('claude-code')
 await page.locator('#catalog-filter-kind').selectOption('agent')
 await expect(body.getByRole('heading',{name:'my-agent',exact:true})).toBeVisible()
 await expect(body.getByRole('heading',{name:'srv',exact:true})).toHaveCount(0)
 await page.getByRole('searchbox',{name:'Buscar capacidades'}).fill('zzz-no-existe')
 await expect(body.getByText('Ninguna coincidencia')).toBeVisible()
 await body.getByRole('button',{name:'Quitar filtros'}).click()
 await expect(page.getByRole('searchbox',{name:'Buscar capacidades'})).toBeFocused()
 await expect(body.getByRole('heading',{name:'srv',exact:true})).toBeVisible()
 await expect(body.getByRole('heading',{name:'analyst',exact:true})).toBeVisible()
})

test('E2E-07 · CA-17 · el conflicto muestra las dos procedencias junto al nombre',async ({page})=>{
 await openConsole(page,{view:'catalog',responses:{catalog:catalog()}})
 const body=page.locator('#catalog-content')
 await expect(body.getByText('Bundle · claude-code · skills/tdd/SKILL.md').first()).toBeVisible()
 await expect(body.getByText('Proyecto · claude-code · project/.claude/skills/tdd/SKILL.md').first()).toBeVisible()
})

test('E2E-07 · CA-18 · un catálogo ilegible no se confunde con un filtro vacío y se vuelve a consultar',async ({page})=>{
 const seen=[]
 const table=await openConsole(page,{view:'catalog',seen,responses:{catalog:{status:'unavailable',agents:[],skills:[],commands:[]}}})
 const body=page.locator('#catalog-content')
 await expect(body.getByText('No se pudo leer el catálogo')).toBeVisible()
 await expect(body.getByText('Ninguna coincidencia')).toHaveCount(0)
 table['catalog/refresh']=catalog()
 await body.getByRole('button',{name:'Volver a consultar'}).click()
 await expect(body.getByRole('heading',{name:'Qué puedes usar en este proyecto'})).toBeVisible()
 expect(seen).toContain('GET /api/workspaces/fixture/catalog/refresh')
})
