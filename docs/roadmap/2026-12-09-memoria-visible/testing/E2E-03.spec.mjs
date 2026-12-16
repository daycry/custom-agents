import {execFileSync} from 'node:child_process'
import {join} from 'node:path'
import {fileURLToPath} from 'node:url'
import {expect,test} from '@playwright/test'

const repo=process.env.QA_REPO_ROOT||fileURLToPath(new URL('../../../..',import.meta.url))
const assets=join(repo,'skills/plugin-panel/assets')
const origin='http://127.0.0.1'
const labels=['Iniciada','Completada','Falló','Operación observada · resultado sin comunicar']
const session={id:'fixture-session',title:'Sesión de prueba',runtime:'codex',status:'running'}
const observed_at=Date.UTC(2026,11,11)/1000
const outcomes={status:'ok',recientes:[
 {tool:'Read',resultado:'ok',observed_at:observed_at-1},
 {tool:'Write',resultado:'error',observed_at:observed_at-2},
 {tool:'Glob',observed_at:observed_at-3},
]}

test.use({serviceWorkers:'block'})

async function openActivity(page,activity){
 const responses={
  '/api/workspaces':{workspaces:[{id:'fixture',name:'Proyecto de prueba'}]},
  '/api/workspaces/fixture/activity':activity,
  '/api/workspaces/fixture/sessions':{sessions:[session]},
  '/api/workspaces/fixture/sessions/fixture-session':{
   ...session,events:[{name:'Bash',state:'started',at:observed_at}],
  },
 }
 await page.context().route('**/*',route=>{
  const url=new URL(route.request().url())
  if(url.origin!==origin)return route.abort()
  if(Object.hasOwn(responses,url.pathname))return route.fulfill({json:responses[url.pathname]})
  if(url.pathname==='/')return route.fulfill({path:join(assets,'control-center.html')})
  if(/^\/assets\/(?:control-center\.(?:css|js)|console-(?:context|dom|plans|sessions)\.js)$/.test(url.pathname))
   return route.fulfill({path:join(assets,url.pathname.slice('/assets/'.length))})
  return route.abort()
 })
 await page.goto(origin+'/#workspace=fixture&view=activity')
 const feed=page.getByRole('region',{name:'Actividad de agentes'})
 await expect(feed.getByRole('heading',{name:'Línea de actividad'})).toBeVisible()
 return feed
}

function rowFor(feed,tool){
 return feed.locator('.timeline-item').filter({hasText:'Herramienta: '+tool})
}

test('E2E-03 · CA-08 · señales y nota única de consumo por ficha',async ({page})=>{
 await openActivity(page,{...outcomes,runs:[{scope:'subagent',role:'implementer',runtime:'codex',estado:'en_curso'}]})
 await expect(page.getByText('Subagentes con señal en el último minuto',{exact:true})).toBeVisible()
 await expect(page.getByText('Sin señal reciente',{exact:true}).first()).toBeVisible()
 const card=page.locator('.agent-node').filter({hasText:'implementer'})
 await expect(card.getByText(/Tokens y coste: no medidos.*no equivale a consumo cero/)).toHaveCount(1)
 await page.screenshot({path:test.info().outputPath('E2E-03-actividad.png'),fullPage:true})
})

test('E2E-03 · T-03 · las filas muestran y anuncian los cuatro resultados',async ({page})=>{
 const feed=await openActivity(page,outcomes)
 const rows=['Bash','Read','Write','Glob'].map(tool=>rowFor(feed,tool))
 const icons=rows.map(row=>row.locator('svg use'))
 await expect(icons[3]).not.toHaveAttribute('href',await icons[1].getAttribute('href'))
 for(const [index,row] of rows.entries()){
  await expect(row).toContainText(labels[index])
  await expect(row).toHaveAccessibleName(new RegExp(labels[index]))
  await expect(row.locator('svg')).toHaveAttribute('aria-hidden','true')
 }
})

test('E2E-03 · T-03 · Tab, Enter y Escape controlan la leyenda',async ({page})=>{
 const feed=await openActivity(page,outcomes)
 const legend=feed.getByRole('button',{name:'Leyenda',exact:true})
 await expect(legend).toHaveAttribute('aria-expanded','false')
 for(let tab=0;tab<40;tab++){
  await page.keyboard.press('Tab')
  if(await legend.evaluate(button=>button===document.activeElement))break
 }
 await expect(legend).toBeFocused()
 await page.keyboard.press('Enter')
 await expect(legend).toHaveAttribute('aria-expanded','true')
 for(const label of labels){
  await expect(feed.getByText(label).and(page.locator(':not(.activity-feed *)'))).toBeVisible()
 }
 await page.keyboard.press('Escape')
 await expect(legend).toHaveAttribute('aria-expanded','false')
 await expect(legend).toBeFocused()
})

test('E2E-03 · T-03 · un segundo Enter pliega la leyenda y conserva el foco',async ({page})=>{
 const feed=await openActivity(page,outcomes)
 const legend=feed.getByRole('button',{name:'Leyenda',exact:true})
 const content=feed.locator('#activity-outcome-legend')
 await legend.focus()
 await page.keyboard.press('Enter')
 await expect(legend).toHaveAttribute('aria-expanded','true')
 await expect(content).toBeVisible()
 await page.keyboard.press('Enter')
 await expect(legend).toHaveAttribute('aria-expanded','false')
 await expect(content).toBeHidden()
 await expect(legend).toBeFocused()
})

function activityFromStore(){
 const seed=String.raw`
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, "skills/plugin-panel/scripts")
import control_center as console

with TemporaryDirectory(prefix="console-activity-e2e-") as directory:
    root = Path(directory).resolve()
    (root / ".claude").mkdir()
    (root / ".claude/dev.json").write_text('{"sesion":{"actividad":true}}', encoding="utf-8")
    store = console.C.bundled("agent-activity-store.py")
    for runtime, event, tool in (
        ("claude", "PostToolUse", "Read"),
        ("claude", "PostToolUseFailure", "Write"),
        ("codex", "PostToolUse", "Glob"),
    ):
        response = store.capture(root, runtime=runtime, payload={
            "hook_event_name": event, "cwd": str(root), "session_id": "fixture",
            "tool_name": tool, "tool_input": {},
        })
        assert response["status"] == "ok", response
    workspace = console.REGISTRY.Workspace("fixture", "Proyecto de prueba", root, console.C.RUNTIMES)
    service = console.USE_CASES.Service({"fixture": workspace})
    print(json.dumps(service.activity("fixture")))
`
 return JSON.parse(execFileSync(process.env.QA_PYTHON||'python',['-B','-c',seed],{cwd:repo,encoding:'utf8'}))
}

test('E2E-03 · T-04 · los resultados de hooks llegan del almacén a la línea de actividad',async ({page})=>{
 const feed=await openActivity(page,activityFromStore())
 for(const [index,tool] of ['Read','Write','Glob'].entries()){
  const row=rowFor(feed,tool)
  await expect(row).toBeVisible()
  await expect(row).toContainText(labels[index+1])
 }
})
