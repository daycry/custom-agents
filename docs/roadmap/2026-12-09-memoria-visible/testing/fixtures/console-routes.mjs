import {join} from 'node:path'
import {fileURLToPath} from 'node:url'

// The console under test is served from the repository assets on a fixed loopback origin; every other origin is aborted.
export const repo=process.env.QA_REPO_ROOT||fileURLToPath(new URL('../../../../..',import.meta.url))
export const assets=join(repo,'skills/plugin-panel/assets')
export const origin='http://127.0.0.1'

export const baseResponses=()=>({
 '/api/workspaces':{workspaces:[{id:'fixture',name:'Proyecto de prueba'}]},
 plans:{status:'ok',complete:true,iniciativas:[],observed_at:'2026-12-11T09:17:23Z'},
 sessions:{sessions:[]},runtimes:{runtimes:[]},
 'native-sessions':{status:'ok',complete:true,sessions:[],providers:[]},
 'native-sessions/cached':{status:'ok',complete:true,sessions:[]},
 integrations:{},catalog:{status:'ok',agents:[],skills:[],commands:[]},activity:{status:'ok'},
 memory:{status:'ok',complete:true,entradas:[],issues:[],observed_at:'2026-12-11T09:17:23Z',freshness:{state:'current',age_seconds:1}},
})

/** `responses` maps `/api/workspaces` or a scope under `/api/workspaces/fixture/` to JSON, or to `{status,json}` through `statuses`. */
export async function openConsole(page,{view='overview',responses={},statuses={},seen=[]}={}){
 const table={...baseResponses(),...responses}
 await page.context().route('**/*',async route=>{
  const url=new URL(route.request().url())
  if(url.origin!==origin)return route.abort()
  seen.push(route.request().method()+' '+url.pathname)
  const scope=url.pathname==='/api/workspaces'?url.pathname:url.pathname.match(/^\/api\/workspaces\/fixture\/(.+)$/)?.[1]
  if(scope&&Object.hasOwn(table,scope)){
   const body=typeof table[scope]==='function'?await table[scope]():table[scope]
   return route.fulfill({status:statuses[scope]??200,json:body})
  }
  if(url.pathname==='/')return route.fulfill({path:join(assets,'control-center.html')})
  if(/^\/assets\/(?:control-center\.(?:css|js)|console-[a-z]+\.js)$/.test(url.pathname))
   return route.fulfill({path:join(assets,url.pathname.slice('/assets/'.length))})
  return route.fulfill({status:404,json:{error:'route_not_found'}})
 })
 await page.goto(origin+'/#workspace=fixture&view='+view)
 return table
}
