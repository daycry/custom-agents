import {spawn} from 'node:child_process'
import {once} from 'node:events'
import {mkdtemp,rm,writeFile} from 'node:fs/promises'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import {createInterface} from 'node:readline'
import {fileURLToPath} from 'node:url'
import {test as base} from '@playwright/test'

const repo=process.env.QA_REPO_ROOT||fileURLToPath(new URL('../../../../..',import.meta.url))
const script=fileURLToPath(new URL('./memory-fixture.py',import.meta.url))

export const test=base.extend({
 memoryVariant:['complete',{option:true}],
 memory:async({page,memoryVariant},use)=>{
  const root=await mkdtemp(join(tmpdir(),'console-memory-e2e-'))
  const server=spawn(process.env.QA_PYTHON||'python',['-B',script,root,memoryVariant],{
   cwd:repo,stdio:['pipe','pipe','pipe'],windowsHide:true,
  })
  const closed=once(server,'close').catch(()=>[])
  const lines=createInterface({input:server.stdout})
  let stderr=''
  server.stderr.setEncoding('utf8').on('data',chunk=>{stderr=(stderr+chunk).slice(-4096)})
  try{
   const [line]=await Promise.race([once(lines,'line'),closed.then(()=>{throw new Error(`Memory fixture stopped: ${stderr}`)})])
   const {port,token}=JSON.parse(line)
   const origin=`http://127.0.0.1:${port}`
   await page.context().route('**/*',route=>new URL(route.request().url()).origin===origin?route.continue():route.abort())
   await page.clock.setFixedTime(new Date('2026-12-11T10:00:30Z'))
   const view=page.locator('#memory-content')
   const endpoint=`${origin}/api/workspaces/fixture/memory`
   const nextRead=predicate=>page.waitForResponse(async response=>response.url()===endpoint&&predicate(await response.json()))
   const open=()=>page.goto(`${origin}/#${new URLSearchParams({token,workspace:'fixture',view:'memory'})}`)
   const failRefresh=()=>writeFile(join(root,'fail-refresh'),'')
   await use({root,view,endpoint,nextRead,open,failRefresh})
  }finally{
   lines.close()
   server.stdin.end()
   const stop=setTimeout(()=>server.kill(),2000)
   await closed
   clearTimeout(stop)
   await rm(root,{recursive:true,force:true})
  }
 },
})
