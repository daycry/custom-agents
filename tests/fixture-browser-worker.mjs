// Optional Windows runner for the local HTML fixtures. A managed browser
// closes its own temporary profile before control returns to the test.
import {createRequire} from 'node:module'

const {chromium}=createRequire(import.meta.url)('playwright')
const [executablePath,url]=process.argv.slice(2)
if(new URL(url).protocol!=='file:')throw new Error('Expected a local fixture')
const browser=await chromium.launch({executablePath,headless:true,timeout:15000})
try {
 const page=await browser.newPage({offline:true})
 await page.goto(url,{timeout:5000})
 await page.locator('#fixture-result').waitFor({state:'attached',timeout:5000})
 process.stdout.write(await page.content())
} finally {
 await browser.close()
}
