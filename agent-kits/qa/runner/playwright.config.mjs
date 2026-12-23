// Config Playwright del agente qa.
// Variables de entorno (las fija el agente al ejecutar):
//   QA_BASE_URL  URL local de la app (ya validada por el guardrail)
//   QA_TESTS     carpeta con los *.spec.mjs que el agente genera desde los E2E-xx
//   QA_OUT       carpeta de salida (docs/roadmap/<slug>/testing)
import { defineConfig } from '@playwright/test';

const OUT = process.env.QA_OUT || 'testing';

// El navegador solo conecta en directo con hosts locales. Lo demás (una redirección, un recurso
// de una CDN) sale por un proxy que no existe y falla con ERR_PROXY_CONNECTION_FAILED. Mismo
// criterio que lib-guardrail.sh. `<-loopback>` va primero: sin él, Chromium exceptúa 169.254/16,
// donde están los metadatos de nube.
const LOCALES = ['<-loopback>', 'localhost', '.localhost', '.test', '.local', '.internal', '[::1]',
  '127.0.0.0/8', '10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16'];
function proxyDeLimite() {
  let host = '';
  try { host = new URL(process.env.QA_BASE_URL).hostname; } catch { /* sin URL válida: solo la lista */ }
  // La IPv4 de la app se añade literal: la petición directa (`request`) no entiende rangos.
  const local = /^(127|10|192\.168|169\.254|172\.(1[6-9]|2\d|3[01]))(\.\d+)+$/.test(host)
    && host !== '169.254.169.254';
  const bypass = local || host === '0.0.0.0' ? [...LOCALES, host] : LOCALES;
  return { server: 'http://127.0.0.1:9', bypass: bypass.join(',') };
}

export default defineConfig({
  testDir: process.env.QA_TESTS || './tests',
  outputDir: `${OUT}/raw/artifacts`,
  // Modo estricto (iniciativa qa-strict): timeouts explícitos, sin test.only
  // accidental, y 2 reintentos para que el reporter marque los flaky — el
  // veredicto lo decide qa-gate.py sobre results.json, no el LLM.
  timeout: (() => {                       // QA_TIMEOUT_MS no numérico o ≤0 → default seguro
    const t = Number(process.env.QA_TIMEOUT_MS);
    return Number.isFinite(t) && t > 0 ? t : 30_000;
  })(),
  expect: { timeout: 5_000 },
  retries: 2,                 // flaky = falla y pasa al reintento → lo evalúa qa-gate
  forbidOnly: true,           // un test.only olvidado rompe la ejecución, no la esconde
  fullyParallel: false,
  reporter: [
    ['list'],
    ['json', { outputFile: `${OUT}/raw/results.json` }],  // evidencia para qa-gate.py
  ],
  use: {
    baseURL: process.env.QA_BASE_URL,
    proxy: proxyDeLimite(),
    headless: true,
    screenshot: 'on',            // captura al final de cada test
    trace: 'retain-on-failure',  // traza cuando falla
    video: 'off',
    viewport: { width: 1280, height: 800 },
    ignoreHTTPSErrors: true,     // entornos locales con TLS autofirmado
  },
  // Solo Chromium en esta iteración (ver spec/plan qa-agent).
  projects: [{ name: 'chromium', use: { browserName: 'chromium' } }],
});
