---
tasks: limite-de-hosts-privados
descripcion: >
  El límite que impide a nemesis y qa enviar tráfico a servidores ajenos compara texto en lugar de direcciones:
  admite `10.example.com` y `http://example.com/@localhost`, y las herramientas externas reciben el objetivo
  interpolado en una cadena de `bash -c`. Pasa a ser una lista blanca que falla cerrado, y lo comprobado es lo que
  usa cada herramienta.
estado: en-progreso      # borrador | en-progreso | completado | cancelado
creado: 2026-12-23
actualizado: 2026-12-23
flujo: rapido             # vía rápida de /dev-cycle: sin spec/evaluación/plan; conserva verificación + revisión de dos lentes
changelog: Security
verificacion: obligatoria # cada `### T-XX` lleva `- **Verificación**:`; ledger-lint lo exige
test-plan: n/a (sin UI)   # scripts de shell y configuración, con pruebas de comportamiento
---

# Checklist de Tareas — limite-de-hosts-privados (vía rápida)

| | |
|---|---|
| **Estado** | en-progreso |
| **Fecha** | 2026-12-23 |
| **Plan** | n/a — **vía rápida** (sin spec, evaluación ni plan; ledger ligero, verificación y revisión de dos lentes) |

> **⚠️ Ledger canónico de progreso.** Este fichero es la **fuente única de verdad** del avance del cambio.

- **Retro**: exenta (vía rápida)

## Fase 1 — lista blanca de objetivos

**Estado**: en-revision · **Estimado**: 3h IA · **Real**: — · **Lentes**: A + B + **C** (límite de seguridad)

### T-01 — Los escáneres y el navegador solo alcanzan hosts locales o privados

- **Descripción**: `lib-guardrail.sh` decide por lista blanca (forma de la URL, IPv4 completa en los rangos privados, `::1` y nombres locales bien formados) y devuelve la URL reconstruida con lo comprobado, que es la que reciben las herramientas como un único argumento. Los escáneres no siguen redirecciones y el navegador de qa no conecta con hosts externos.
- **Changelog**: Los escaneos activos y las pruebas de extremo a extremo ya no aceptan direcciones públicas que solo parecen locales, no siguen redirecciones a otros hosts y admiten `http://[::1]`.
- **Estado**: en-revision
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 3h · real —
- **Dependencias**: —
- **Archivos**: `agent-kits/nemesis/tools/lib-guardrail.sh`, `agent-kits/qa/lib-guardrail.sh`, `agent-kits/nemesis/tools/run-external.sh`, `agent-kits/nemesis/tools/active-scan.sh`, `agent-kits/qa/runner/playwright.config.mjs`, `tests/test_active_tools_reach_only_local_hosts.py`, `agents/nemesis.md`, `agents/qa.md`, `docs/agents/nemesis.md`, `docs/agents/qa.md`, `agent-kits/qa/README.md`, `agent-kits/qa/references/e2e-evidence.md`, `interop/` (generado), `docs/roadmap/README.md` (fila de la iniciativa), `CHANGELOG.md`, `CHANGELOG.es.md`
- **Verificación**:
  - `python -m pytest -q tests/test_active_tools_reach_only_local_hosts.py` → verde.
  - `python scripts/lint_plugin.py` → sin errores.
  - `python scripts/export-interop.py --check` → al día.

**Criterios de aceptación**

- [x] Solo se admite `http(s)://host[:puerto][…]` o `host[:puerto]`, sin credenciales ni caracteres fuera del juego seguro de una URL; una `@` en la ruta o la consulta de un host local vale.
- [x] Solo pasan las IPv4 completas en los rangos privados, `0.0.0.0`, `::1`, `localhost`, `host.docker.internal` y los nombres bien formados en `.test`, `.local`, `.localhost` o `.internal`; los metadatos de nube se rechazan.
- [x] Con semilla fija, toda URL generada que se admite conecta con un host local según `urllib.parse` e `ipaddress`.
- [x] Las herramientas reciben la URL comprobada como un argumento, sin `bash -c`.
- [x] Los escáneres no siguen redirecciones a otros hosts, y lo que no se puede limitar está declarado.
- [x] Las dos copias deciden igual y conservan el código de salida 3.

RED: `tests/test_active_tools_reach_only_local_hosts.py` falló con 14 failed: 10.example.com, http://example.com/@localhost y http://10.0.0.999/ admitidos, http://[::1]:8080/ rechazado, y las herramientas reciben la URL dentro de bash -c · 2026-12-23.

**Evidencia** · 2026-12-23

- RED `ba940de`: `python -m pytest -q tests/test_active_tools_reach_only_local_hosts.py` → `14 failed in 159.18s` (Linux, Python 3.11, contenedor sin red).
- GREEN: la misma orden → `14 passed in 12.75s` en Linux. En Windows, `13 passed` y un rojo de la prueba (una comilla suelta en el nombre de la carpeta de salida, que Git para Windows parte al leer los argumentos); con la carpeta «sal ida», `14 passed in 123.05s`.
- bash 3.2.57 en contenedor sin red: `lib-guardrail.sh` decide igual y sale con 3 al rechazar.
- Chromium real con la configuración de qa y un servidor local: la página y la petición directa funcionan; la redirección externa, la imagen externa y `169.254.169.254` dan `ERR_PROXY_CONNECTION_FAILED`.
- Pruebas afectadas en Windows, por tandas: instalador de nemesis, skills por agente, interop, nombres de pruebas y huella de contexto → `325 passed, 1 skipped`; índice del roadmap, vía rápida, racionalización, tamaño de los agentes, desacople y cobertura → `132 passed`. `tests/test_console_encoding.py` no se ejecutó completa: superó el plazo con la máquina cargada.
- `python scripts/lint_plugin.py` → `11 agentes · 0 errores · 0 avisos`; `python scripts/export-interop.py --check` → `86 ficheros al día`.

**Redirecciones por herramienta** (opciones contrastadas con el código de la versión fijada en `tools-lock.json`)

| Herramienta | Antes | Ahora |
|---|---|---|
| `active-scan.sh` (curl) | No las seguía, salvo que lo pidiera `~/.curlrc` | `-q`, `--noproxy '*'` y `--globoff` |
| httpx | No las sigue sin `-fr` | Igual, y sin consulta de versión (`-duc`) |
| wafw00f | Las seguía | `--noredirect` |
| testssl | No las sigue | Igual; recibe `host[:puerto]` en lugar del host sin puerto |
| nuclei | Las seguía si la plantilla lo pedía | `-disable-redirects`, y `-no-interactsh` para no usar servidores públicos de rebote |
| nikto | Las pide siempre al mismo host | Igual, y sin consulta de versión (`-nocheck`) |
| sqlmap | Las seguía por `--batch` | `--ignore-redirects`, y `--answers "refresh intent=N"` para las que hace la página |
| Playwright | Seguía cualquiera | Lo que no es local sale por un proxy inexistente (`use.proxy`) |

**Decisiones fuera del encargo literal**

- También se rechazan `metadata.google.internal` e `instance-data.ec2.internal`: son nombres en `.internal` del mismo servicio de metadatos que `169.254.169.254`.
- La coma se rechaza en todo el objetivo: nuclei y nikto la leen como separador de lista.
- Un host suelto se convierte en URL (`http`, o `https` con el puerto 443); con ruta se rechaza, porque httpx y nuclei leen `10.0.0.0/1` como un rango.

**Límites declarados**

- No se resuelve el DNS: un nombre local que apunte a una dirección pública pasa.
- `169.254.170.2` (credenciales de contenedor de AWS) sigue admitida, como el resto de 169.254/16.
- Una plantilla de nuclei puede llevar escrito un host propio, y nuclei consulta a su proveedor si hay versiones nuevas. La configuración de httpx o nuclei en la carpeta del usuario puede cambiar sus opciones.
- nikto puede enviar al objetivo, como parámetro, una URL pública de prueba de inclusión remota; el objetivo podría pedirla.
- La petición directa `request` de Playwright sigue redirecciones sin pasar por el límite: el agente usa `maxRedirects: 0`. WebRTC tampoco pasa por el proxy.
- Una app que carga recursos de una CDN los verá fallar en las pruebas de qa. No hay excepción configurable.
