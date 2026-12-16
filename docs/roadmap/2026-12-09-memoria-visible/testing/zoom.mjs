// Run from the project root with Node and an installed full Playwright Chromium.
// A fresh, temporary browser profile hosts the test-only zoom control.
import {mkdirSync,writeFileSync,mkdtempSync,unlinkSync,rmdirSync} from 'node:fs'
import {join,resolve} from 'node:path'
import {createRequire} from 'node:module'
import {tmpdir} from 'node:os'
import assert from 'node:assert/strict'
import {openConsole} from './fixtures/console-routes.mjs'

const {chromium}=createRequire(resolve(process.argv[2]||'.','package.json'))('playwright')
const output=resolve(process.argv[3]||'.pytest_cache/t48-zoom')
mkdirSync(output,{recursive:true})
const ext=mkdtempSync(join(tmpdir(),'zoom-console-'))
writeFileSync(join(ext,'manifest.json'),JSON.stringify({
 name:'Console test zoom',version:'1.0',manifest_version:3,background:{service_worker:'zoom.js'}
}))
writeFileSync(join(ext,'zoom.js'),'chrome.runtime.onInstalled.addListener(()=>{})')
let stage='launch'
function step(label){stage=label;writeFileSync(join(output,'stage.txt'),label);console.error(label)}
const watchdog=setInterval(()=>console.error('Zoom check waiting for '+stage),30000)
watchdog.unref()
const ctx=await chromium.launchPersistentContext('',{
 channel:'chromium',headless:true,timeout:120000,viewport:null,
 args:['--disable-extensions-except='+ext,'--load-extension='+ext,'--force-device-scale-factor=1','--window-size=1280,950']
})
const rows=[]
async function tabTo(page,selector){
 for(let i=0;i<80;i++){
  if(await page.locator(selector+':focus').count())return
  await page.keyboard.press('Tab')
 }
 throw Error('Tab did not reach '+selector)
}
try{
 step('extension')

 const worker=ctx.serviceWorkers()[0]||await ctx.waitForEvent('serviceworker',{timeout:30000})
 const page=ctx.pages()[0]
 page.setDefaultTimeout(30000)
 page.setDefaultNavigationTimeout(120000)
 step('fixture')
 await page.bringToFront()
 await openConsole(page,{view:'memory'})
 step('window')
 const cdp=await ctx.newCDPSession(page)
 console.log((await cdp.send('Browser.getVersion')).product)
 const {windowId}=await cdp.send('Browser.getWindowForTarget')
 for(const [width,zoom] of [[1280,2],[1000,1],[760,1]]){
  await cdp.send('Browser.setContentsSize',{windowId,width,height:840})
  step('zoom '+zoom)
  const actual=await worker.evaluate(async factor=>{
   const [tab]=await chrome.tabs.query({active:true,currentWindow:true})
   await chrome.tabs.setZoom(tab.id,factor)
   return await chrome.tabs.getZoom(tab.id)
  },zoom)
  assert.equal(actual,zoom)
  step('viewport '+JSON.stringify(await page.evaluate(()=>[innerWidth,innerHeight,devicePixelRatio])))
  await page.waitForFunction(([w,z])=>Math.abs(innerWidth-w/z)<=1&&devicePixelRatio===z,[width,zoom])
  for(const theme of ['light','dark']){
   if(await page.locator('html').getAttribute('data-theme')!==theme){
    await tabTo(page,'#theme-button')
    await page.keyboard.press('Enter')
   }
   await page.locator('html[data-theme="'+theme+'"]').waitFor()
   for(const view of ['sessions','activity','integrations','catalog','memory','help']){
    step(theme+' '+width+' '+view)
    const mobile=await page.locator('#mobile-menu').isVisible()
    if(mobile){
     await tabTo(page,'#mobile-menu')
     await page.keyboard.press('Enter')
     await page.locator('.mobile-navigation[open]').waitFor()
    }
    const target=view==='help'?'#help-button':'[data-view="'+view+'"]'
    await tabTo(page,target)
    await page.keyboard.press('Enter')
    await page.locator(view==='help'?'#help-dialog[open]':'#view-'+view).waitFor()
    await page.locator(view==='help'?'#help-dialog':'#view-'+view).evaluate(node=>node.scrollIntoView({block:'start'}))
    const result=await page.evaluate(()=>{
     const visible=node=>node.getClientRects().length&&node.getBoundingClientRect().width
     const root=document.querySelector('#help-dialog[open]')||document
     const controls=Array.from(root.querySelectorAll('button,input,select,textarea')).filter(visible)
     const overlapOrClip=controls.filter(node=>{
      const r=node.getBoundingClientRect()
      return r.left< -1||r.right>innerWidth+1||[...controls].some(other=>{
       if(node===other||node.contains(other)||other.contains(node))return false
       const b=other.getBoundingClientRect()
       return Math.min(r.right,b.right)-Math.max(r.left,b.left)>1&&Math.min(r.bottom,b.bottom)-Math.max(r.top,b.top)>1
      })
     }).map(n=>n.id||n.className)
     return {width:innerWidth,height:innerHeight,dpr:devicePixelRatio,overflow:document.documentElement.scrollWidth-innerWidth,controls:controls.length,overlapOrClip}
    })
    const record={theme,zoom:actual,view,...result}
    rows.push(record)
    console.log(JSON.stringify(record))
    writeFileSync(join(output,'measurements.json'),JSON.stringify(rows,null,2)+'\n')
    // Capture the actual tab surface. CSS viewport clipping cuts off zoomed content.
    const {data}=await cdp.send('Page.captureScreenshot',{format:'png',fromSurface:true})
    const shot=Buffer.from(data,'base64')
    assert.equal(shot.readUInt32BE(16),width)
    writeFileSync(join(output,theme+'-'+result.width+'-'+view+'.png'),shot)
    if(view==='help'){
     await page.keyboard.press('Tab')
     assert.equal(await page.locator('#help-dialog :focus').count(),1)
     await page.keyboard.press('Escape')
     await page.locator('#help-button:focus').waitFor({state:'attached'})
     if(mobile)await page.keyboard.press('Escape')
    }
   }
  }
 }
 assert.equal(rows.length,36)
 assert.ok(rows.every(r=>r.overflow<=1&&r.overlapOrClip.length===0))
}catch(error){
 console.error(error)
 throw error
}finally{
 step('closing')
 await ctx.close()
 clearInterval(watchdog)
 unlinkSync(join(ext,'zoom.js'))
 unlinkSync(join(ext,'manifest.json'))
 rmdirSync(ext)
}
