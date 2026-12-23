---
tasks: limite-de-hosts-privados
descripcion: >
  El límite que impide a nemesis y qa enviar tráfico a servidores ajenos compara texto en lugar de direcciones:
  admite `10.example.com` y `http://example.com/@localhost`, y las herramientas externas reciben el objetivo
  interpolado en una cadena de `bash -c`. Pasa a ser una lista blanca que falla cerrado, y lo comprobado es lo que
  usa cada herramienta.
estado: completado      # borrador | en-progreso | completado | cancelado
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
| **Estado** | completado |
| **Fecha** | 2026-12-23 |
| **Plan** | n/a — **vía rápida** (sin spec, evaluación ni plan; ledger ligero, verificación y revisión de dos lentes) |

> **⚠️ Ledger canónico de progreso.** Este fichero es la **fuente única de verdad** del avance del cambio.

- **Retro**: exenta (vía rápida)

## Fase 1 — lista blanca de objetivos

**Estado**: completado · **Estimado**: 3h IA · **Real**: — · **Lentes**: A + B + **C** (límite de seguridad)

### T-01 — Los escáneres y las pruebas E2E solo aceptan hosts locales o privados

- **Descripción**: `lib-guardrail.sh` decide por lista blanca (forma de la URL, IPv4 completa en los rangos privados, `::1` y nombres locales bien formados) y devuelve la URL reconstruida con lo comprobado, que es la que reciben las herramientas como un único argumento. Los escáneres no siguen redirecciones a otros hosts.
- **Changelog**: Los escaneos activos y las pruebas de extremo a extremo ya no aceptan direcciones públicas que solo parecen locales y admiten `http://[::1]`; los escaneos no siguen redirecciones a otros hosts.
- **Estado**: completado
- **Cerrada**: 2026-12-23
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 3h · real —
- **Dependencias**: —
- **Archivos**: `agent-kits/nemesis/tools/lib-guardrail.sh`, `agent-kits/qa/lib-guardrail.sh`, `agent-kits/nemesis/tools/run-external.sh`, `agent-kits/nemesis/tools/active-scan.sh`, `tests/test_active_tools_reach_only_local_hosts.py`, `agents/nemesis.md`, `agents/qa.md`, `docs/agents/nemesis.md`, `docs/agents/qa.md`, `agent-kits/qa/README.md`, `interop/` (generado), `docs/roadmap/README.md` (fila de la iniciativa), `CHANGELOG.md`, `CHANGELOG.es.md`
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
- Tras quitar el bloqueo del navegador (`bbc626a`) y mezclar master (`d0ec08f`), en Windows: `13 passed in 101.23s` (se retira la prueba del navegador) y suites afectadas `442 passed, 1 skipped`.
- bash 3.2.57 en contenedor sin red: `lib-guardrail.sh` decide igual y sale con 3 al rechazar.
- Pruebas afectadas en Windows, por tandas: instalador de nemesis, skills por agente, interop, nombres de pruebas y huella de contexto → `325 passed, 1 skipped`; índice del roadmap, vía rápida, racionalización, tamaño de los agentes, desacople y cobertura → `132 passed`. `tests/test_console_encoding.py` no se ejecutó completa: superó el plazo con la máquina cargada.
- `python scripts/lint_plugin.py` → `11 agentes · 0 errores · 0 avisos`; `python scripts/export-interop.py --check` → `86 ficheros al día`.
- **fix1** (revisión intento 1; los 6 hallazgos se comprobaron y son correctos). RED `e3fe14c` → `5 failed, 1 passed`: nombres con guion bajo rechazados, mensaje que llama no local a un rechazo por carácter y herramientas sin `NO_PROXY`. GREEN `4c5b457`.
  1. Guion bajo admitido en cualquier posición de una etiqueta: urllib, curl, Go y los lectores de nikto, sqlmap y testssl lo tratan como un carácter más. El sufijo sigue decidiendo (`mi_app.evil.com` se rechaza).
  2. El rechazo por carácter dice cuál es y su código (`%2C`, `%24`), y que el host no se ha evaluado. Mismo código 3.
  3. `run-external.sh` exporta `NO_PROXY='*'` y `no_proxy='*'`. Con requests 2.34.2, urllib y un proxy de sistema simulado en loopback, la petición pasaba por el proxy y ahora va directa. Según su código, Go (httpx, nuclei) lee `*` como «ningún proxy», sqlmap ya lleva `--ignore-proxy`, y nikto y testssl solo usan un proxy si se les pide por opción.
  4. `agents/qa.md` y `agents/nemesis.md`: un objetivo con comilla simple se rechaza sin ejecutar la orden.
  5. Las docs de nemesis y qa y los dos CHANGELOG dicen que la coma se rechaza también en la consulta y qué URL locales hay que codificar.
  6. `QA_BASE_URL` recibe lo que devuelve `guardrail_canonical`; una prueba ejecuta la orden de `agents/qa.md` con `npx` doblado.
- Verificación tras el fix1, en Windows: `468 passed, 1 skipped` (pruebas del límite y suites afectadas), `lint_plugin` sin errores e interop al día.
- **fix2** (revisión intento 2; los 3 Minor se comprobaron y son correctos). RED `4867b01` → `5 failed`: la orden de `agents/qa.md` salía con 0 si no podía comprobar la URL, el rechazo de un tabulador nombraba `?` y U+009B llegaba a la terminal. GREEN en el commit siguiente:
  1. Si no se puede calcular la URL base (objetivo rechazado o kit ausente), la orden sale con 3, lo dice y no llama a Playwright. Un fallo de los tests sigue sin cortarla.
  2. Para los códigos menores que 32 y el 127, el mensaje dice «un carácter de control» y conserva el `%XX`.
  3. El objetivo rechazado se imprime solo con ASCII imprimible.
- Verificación tras el fix2: `458 passed, 1 skipped` en Windows (pruebas del límite y suites afectadas), `lint_plugin` sin errores e interop al día; en bash 3.2 sin red, los mensajes nuevos de las dos copias son correctos y salen con 3.

**Redirecciones por herramienta** (opciones contrastadas con el código o la ayuda de cada herramienta; en httpx y testssl, con copias que pueden no ser la versión fijada)

| Herramienta | Antes | Ahora |
|---|---|---|
| `active-scan.sh` (curl) | No las seguía, salvo que lo pidiera `~/.curlrc` | `-q`, `--noproxy '*'` y `--globoff` |
| httpx | No las sigue sin `-fr` | Igual, y sin consulta de versión (`-duc`) |
| wafw00f | Las seguía | `--noredirect` |
| testssl | No las sigue | Igual; recibe `host[:puerto]` en lugar del host sin puerto |
| nuclei | Las seguía si la plantilla lo pedía | `-disable-redirects`, y `-no-interactsh` para no usar servidores públicos de rebote |
| nikto | Las pide siempre al mismo host | Igual, y sin consulta de versión (`-nocheck`) |
| sqlmap | Las seguía por `--batch` | `--ignore-redirects`, y `--answers "refresh intent=N"` para las que hace la página |
| Playwright | Sigue cualquiera | Igual (ver la decisión del usuario) |

**Decisión del usuario** (2026-12-23): el bloqueo de hosts externos en el navegador de qa, que incluía `624ebca`, se quita de esta corrección. Una app que usa una CDN, mapas o un inicio de sesión externo fallaría en las pruebas. qa sigue comprobando la URL de partida con el límite nuevo.

**Decisiones fuera del encargo literal**

- También se rechazan `metadata.google.internal` e `instance-data.ec2.internal`: son nombres en `.internal` del mismo servicio de metadatos que `169.254.169.254`.
- La coma se rechaza en todo el objetivo: nuclei y nikto la leen como separador de lista.
- Un host suelto se convierte en URL (`http`, o `https` con el puerto 443); con ruta se rechaza, porque httpx y nuclei leen `10.0.0.0/1` como un rango.

**Límites declarados**

- No se resuelve el DNS: un nombre local que apunte a una dirección pública pasa.
- `169.254.170.2` (credenciales de contenedor de AWS) sigue admitida, como el resto de 169.254/16.
- Una plantilla de nuclei puede llevar escrito un host propio, y nuclei consulta a su proveedor si hay versiones nuevas. La configuración de httpx o nuclei en la carpeta del usuario puede cambiar sus opciones.
- nikto puede enviar al objetivo, como parámetro, una URL pública de prueba de inclusión remota; el objetivo podría pedirla.
- Durante una prueba E2E, la app puede cargar recursos o redirigir a hosts externos, como en un navegador normal: qa solo comprueba la URL de partida.

## Revisión de dos lentes — intento 1: ningun destino externo alcanzable en la revision; 3 Important (guion bajo, mensaje enganoso, proxy del sistema) y 3 Minor al fix1 (T-01)

**Veredicto del plugin**: gaps (T-01)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01"],"hallazgos":[{"correccion":"fix1: admitir el guion bajo en las etiquetas; el sufijo sigue decidiendo","estado":"pendiente","evidencia":"agent-kits/nemesis/tools/lib-guardrail.sh:44 y la copia de qa","gap":"se rechazan nombres locales con guion bajo que en master funcionaban, como mi_app.test de Laragon","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"fix1: mensaje propio que dice la causa y cómo codificar el carácter; mismo código 3","estado":"pendiente","evidencia":"agent-kits/nemesis/tools/lib-guardrail.sh:58,120 (http://localhost/api?ids=1,2,3)","gap":"un rechazo por un carácter no admitido se comunica como objetivo no local","grado":"Important","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"fix1: exportar NO_PROXY y no_proxy con * tras el unset, con prueba en los dobles","estado":"pendiente","evidencia":"agent-kits/nemesis/tools/run-external.sh:31,55; reproducido con requests 2.34.2 y un proxy de sistema simulado","gap":"unset de las variables de proxy no evita el proxy del sistema en wafw00f: el tráfico del escaneo puede salir por él (CWE-441)","grado":"Important","id":"H3","origen":["C"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"fix1: los dos agentes rechazan un objetivo con comilla simple sin ejecutar nada","estado":"pendiente","evidencia":"agents/qa.md:55 y agents/nemesis.md:151-154","gap":"el objetivo se escribe entre comillas simples antes de que lo vea el límite; una comilla en la URL ejecuta una orden (CWE-78)","grado":"Minor","id":"H4","origen":["C"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"fix1: decirlo en la tabla y en los dos CHANGELOG","estado":"pendiente","evidencia":"docs/agents/nemesis.md (objetivos aceptados), CHANGELOG.md y CHANGELOG.es.md","gap":"la documentación no dice que una coma en la consulta se rechaza ni que URL locales antes válidas dejan de pasar","grado":"Minor","id":"H5","origen":["A"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"fix1: usar la URL que devuelve guardrail_canonical","estado":"pendiente","evidencia":"agents/qa.md:85","gap":"qa acepta localhost:3000 sin esquema pero pasa a Playwright la dirección original, que no sirve como base","grado":"Minor","id":"H6","origen":["C"],"reclasificado_desde":null,"tareas":["T-01"]}],"id":"R1:T-01","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-01":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"el diff es el límite de seguridad de los escáneres; el selector no la marcó y se lanzó a mano"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"origin/master...3e14239"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | se rechazan nombres locales con guion bajo que en master funcionaban, como mi_app.test de Laragon (B) | T-01 | pendiente: fix1: admitir el guion bajo en las etiquetas; el sufijo sigue decidiendo | agent-kits/nemesis/tools/lib-guardrail.sh:44 y la copia de qa |
| 2 | Important | un rechazo por un carácter no admitido se comunica como objetivo no local (B) | T-01 | pendiente: fix1: mensaje propio que dice la causa y cómo codificar el carácter; mismo código 3 | agent-kits/nemesis/tools/lib-guardrail.sh:58,120 (http://localhost/api?ids=1,2,3) |
| 3 | Important | unset de las variables de proxy no evita el proxy del sistema en wafw00f: el tráfico del escaneo puede salir por él (CWE-441) (C) | T-01 | pendiente: fix1: exportar NO_PROXY y no_proxy con * tras el unset, con prueba en los dobles | agent-kits/nemesis/tools/run-external.sh:31,55; reproducido con requests 2.34.2 y un proxy de sistema simulado |
| 4 | Minor | el objetivo se escribe entre comillas simples antes de que lo vea el límite; una comilla en la URL ejecuta una orden (CWE-78) (C) | T-01 | pendiente: fix1: los dos agentes rechazan un objetivo con comilla simple sin ejecutar nada | agents/qa.md:55 y agents/nemesis.md:151-154 |
| 5 | Minor | la documentación no dice que una coma en la consulta se rechaza ni que URL locales antes válidas dejan de pasar (A) | T-01 | pendiente: fix1: decirlo en la tabla y en los dos CHANGELOG | docs/agents/nemesis.md (objetivos aceptados), CHANGELOG.md y CHANGELOG.es.md |
| 6 | Minor | qa acepta localhost:3000 sin esquema pero pasa a Playwright la dirección original, que no sirve como base (C) | T-01 | pendiente: fix1: usar la URL que devuelve guardrail_canonical | agents/qa.md:85 |

Selección (`review-lens-select`, `origin/master...3e14239`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 3 Important, 3 Minor. Por tarea: T-01 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 2: H1-H6 cerrados, 0 Critical y 0 Important; 3 Minor corregidos en el fix2 y comprobados por el mismo revisor (T-01)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01"],"hallazgos":[{"correccion":"fix2 0f6d771: sale con 3, avisa y no lanza Playwright","estado":"corregido","evidencia":"agents/qa.md:84; comprobado por el revisor en 0f6d771","gap":"si qa no puede calcular la URL base, la orden sale con 0 sin avisar y un resultado antiguo podría dar verde","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"fix2 0f6d771: dice que es un carácter de control y da su código","estado":"corregido","evidencia":"guardrail_assert en las dos copias de lib-guardrail.sh; comprobado en 0f6d771","gap":"con un carácter de control el mensaje dice que no se admite el signo de interrogación, que sí se admite","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"fix2 0f6d771: solo imprime ASCII visible","estado":"corregido","evidencia":"_guardrail_visible en las dos copias de lib-guardrail.sh; comprobado en 0f6d771","gap":"el objetivo rechazado se imprime con controles que no son ASCII, como U+009B (CWE-150)","grado":"Minor","id":"H3","origen":["C"],"reclasificado_desde":null,"tareas":["T-01"]}],"id":"R2:T-01","intento":2,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-01":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"el diff es el límite de seguridad de los escáneres"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"2a42114..0f6d771"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | si qa no puede calcular la URL base, la orden sale con 0 sin avisar y un resultado antiguo podría dar verde (B) | T-01 | corregido: fix2 0f6d771: sale con 3, avisa y no lanza Playwright | agents/qa.md:84; comprobado por el revisor en 0f6d771 |
| 2 | Minor | con un carácter de control el mensaje dice que no se admite el signo de interrogación, que sí se admite (B) | T-01 | corregido: fix2 0f6d771: dice que es un carácter de control y da su código | guardrail_assert en las dos copias de lib-guardrail.sh; comprobado en 0f6d771 |
| 3 | Minor | el objetivo rechazado se imprime con controles que no son ASCII, como U+009B (CWE-150) (C) | T-01 | corregido: fix2 0f6d771: solo imprime ASCII visible | _guardrail_visible en las dos copias de lib-guardrail.sh; comprobado en 0f6d771 |

Selección (`review-lens-select`, `2a42114..0f6d771`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 3 Minor. Por tarea: T-01 limpia.
<!-- fin del registro de revisión -->
