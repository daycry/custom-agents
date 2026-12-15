import {expect} from '@playwright/test'
import {test} from './fixtures/memory-fixture.mjs'

test.use({serviceWorkers:'block',timezoneId:'Asia/Kolkata',locale:'es-ES'})
const readingTime=/lectura obtenida.*15:30.*hace \d+ (?:s\b|segundos)/i

test('E2E-01 · CA-01 · muestra la hora de lectura local y su edad',async({page,memory},info)=>{
 const ready=memory.nextRead(value=>value.status==='ok')
 await memory.open()
 await ready
 await expect(memory.view.getByText(readingTime)).toBeVisible()
 await expect(memory.view).not.toContainText(/último cambio|01\/01\/2000/i)
 await expect(page.locator('footer')).not.toContainText(/cartera leída/i)
 await memory.view.screenshot({path:info.outputPath('memoria-completa.png')})
})

test('E2E-01 · CA-04 · cada fila identifica su fuente con una ruta relativa',async({page,memory})=>{
 const ready=memory.nextRead(value=>value.status==='ok')
 await memory.open()
 const response=await ready
 const paths=[
  ['Caché vigente',/\baprobada\b/i,'docs/knowledge/approved/adr/fixture.DECISION.b.md'],
  ['Déjà vu heredado',/\bheredada\b/i,'docs/knowledge/adr/ADR-082.md'],
  ['Propuesta de caché',/\bpropuesta\b/i,'docs/knowledge/candidates/pending/candidata.md'],
  ['Lectura con cita exacta',/\bjournal\b/i,'docs/knowledge/journal/2026-12-10-cita-exacta.md'],
 ]
 const json=await response.text()
 for(const [title,origin,path] of paths){
  const row=memory.view.getByRole('article').filter({hasText:title})
  await expect(row).toContainText(path)
  await expect(row).toContainText(origin)
  expect(json).toContain(path)
 }
 const html=await page.content()
 for(const path of [memory.root,memory.root.replaceAll('\\','/'),memory.root.replaceAll('\\','\\\\')]){
  expect(json).not.toContain(path)
  expect(html).not.toContain(path)
 }
})

test('E2E-01 · CA-03 · un refresco fallido conserva la lectura anterior',async({memory},info)=>{
 const ready=memory.nextRead(value=>value.status==='ok')
 await memory.open()
 const initial=await (await ready).json()
 await expect(memory.view.getByText('Caché vigente',{exact:true})).toBeVisible()
 const refresh=memory.nextRead(value=>value.freshness?.state==='refresh_failed')
 await memory.failRefresh()
 const retained=await (await refresh).json()
 expect(retained.observed_at).toBe(initial.observed_at)
 await expect(memory.view.getByText(/no se acredita su vigencia/i)).toBeVisible()
 await expect(memory.view.getByText(readingTime)).toBeVisible()
 await expect(memory.view.getByText('Caché vigente',{exact:true})).toBeVisible()
 await memory.view.screenshot({path:info.outputPath('memoria-refresco-fallido.png')})
})

test.describe('Corpus por encima del presupuesto de lectura',()=>{
 test.use({memoryVariant:'partial'})
 test('E2E-01 · CA-02 · identifica el recorte con su código',async({memory},info)=>{
  const ready=memory.nextRead(value=>value.status==='partial')
  await memory.open()
  const result=await (await ready).json()
  expect(result.complete).toBe(false)
  expect(result.entradas).toEqual([])
  expect(result.issues.map(issue=>issue.status??issue)).toContain('read_too_large')
  await expect(memory.view.getByText(/read_too_large/)).toBeVisible()
  await expect(memory.view).toContainText(/parcial/i)
  await expect(memory.view).not.toContainText(/no hay conocimiento|lo que vale la pena recordar/i)
  await memory.view.screenshot({path:info.outputPath('memoria-parcial.png')})
 })
})
