import {expect,test} from '@playwright/test'
import {openConsole} from './fixtures/console-routes.mjs'

const alpha='a'.repeat(16),beta='b'.repeat(16)
const at=Date.parse('2026-12-11T12:50:00Z')/1000
const row=(extra,age)=>({task:'T-03',from:'borrador',to:'en-progreso',role:'implementer',runtime:'codex',source:'usage-meter',observed_at:at-age,...extra})
const resolved=(slug,id,title,age)=>row({plan:id,plan_estado:'resuelto',plan_id:id,iniciativa:slug,titulo:title},age)
const plan=(id,slug,title)=>({[`plans/${id}`]:{status:'ok',complete:true,id,slug,vocabulario:[],issues:[],tareas:[],observed_at:'2026-12-11T12:50:00Z'},
 [`plans/${id}/tasks/T-03`]:{status:'ok',complete:true,tarea:{id:'T-03',titulo:title,estado_tarea:'borrador',criterios:[],gaps:[]}},
 [`plans/${id}/tasks/T-03/comments`]:{comments:[],revision:0}})

test.use({serviceWorkers:'block'})

for(const [slug,title] of [['2026-12-02-beta','Otra tarea'],['2026-12-01-alpha','Primera tarea']]){
test('E2E-04 · CA-09 · abre la T-03 de '+slug,async ({page})=>{
 await openConsole(page,{view:'activity',responses:{
  activity:{status:'ok',task_transitions_status:'ok',task_transitions:[resolved('2026-12-02-beta',beta,'Otra tarea',1),resolved('2026-12-01-alpha',alpha,'Primera tarea',2)]},
  ...plan(alpha,'2026-12-01-alpha','Primera tarea'),...plan(beta,'2026-12-02-beta','Otra tarea')}})
 const block=page.locator('[data-task-transitions]')
 await expect(block.getByText('2026-12-01-alpha · T-03 · Primera tarea')).toBeVisible()
 await expect(block.getByText('2026-12-02-beta · T-03 · Otra tarea')).toBeVisible()
 await block.locator('.timeline-item').filter({hasText:slug}).getByRole('button',{name:'Ver tarea'}).click()
 await expect(page.getByRole('dialog').getByRole('heading',{name:title})).toBeVisible()
 expect(page.url()).not.toMatch(/Otra|Primera|T-03|token/)
})
}

test('E2E-04 · CA-10 · un plan sin identificar no ofrece Ver tarea',async ({page})=>{
 await openConsole(page,{view:'activity',responses:{activity:{status:'ok',task_transitions_status:'ok',
  task_transitions:[row({plan:'f'.repeat(16),plan_estado:'sin_identificar',plan_id:null,iniciativa:null,titulo:null},1)]}}})
 const block=page.locator('[data-task-transitions]')
 await expect(block.getByText('Plan sin identificar')).toBeVisible()
 await expect(block.getByRole('button',{name:'Ver tarea'})).toHaveCount(0)
})

test('E2E-04 · CA-11 · un fichero ilegible avisa sin mostrar bloque',async ({page})=>{
 await openConsole(page,{view:'activity',responses:{activity:{status:'ok',task_transitions_status:'unreadable',task_transitions:[]}}})
 await expect(page.getByText('No se pudieron leer los cambios de estado de tareas')).toBeVisible()
 await expect(page.locator('[data-task-transitions]')).toHaveCount(0)
})

test('E2E-04 · CA-11 · un fichero ausente o vacío no muestra bloque ni aviso',async ({page})=>{
 await openConsole(page,{view:'activity',responses:{activity:{status:'ok',task_transitions_status:'ok',task_transitions:[]}}})
 await expect(page.getByRole('heading',{name:'Sesiones y agentes observados'})).toBeVisible()
 await expect(page.locator('[data-task-transitions]')).toHaveCount(0)
 await expect(page.getByText('No se pudieron leer los cambios de estado de tareas')).toHaveCount(0)
})
