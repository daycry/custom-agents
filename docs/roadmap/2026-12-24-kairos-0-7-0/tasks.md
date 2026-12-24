---
tasks: kairos-0-7-0
descripcion: >
  Kairos 0.7.0 emite tokens `mpo_`, que la redacción del plugin deja pasar, y acepta ya `kairos-mem login`, que la guía
  de migración da por roto. Se ocultan los tokens nuevos y las claves privadas sin cierre en todos los destinos, se
  corrige la documentación y se comprueban los contratos copiados.
estado: en-progreso     # borrador | en-progreso | completado | cancelado
creado: 2026-12-24
actualizado: 2026-12-24
flujo: rapido             # vía rápida de /dev-cycle: sin spec/evaluación/plan; conserva verificación + revisión de dos lentes
changelog: Security
verificacion: obligatoria # cada `### T-XX` lleva `- **Verificación**:`; ledger-lint lo exige
test-plan: n/a (sin UI)   # bibliotecas y documentación, con pruebas de comportamiento
---

# Checklist de Tareas — kairos-0-7-0 (vía rápida)

| | |
|---|---|
| **Estado** | en-progreso |
| **Fecha** | 2026-12-24 |
| **Plan** | n/a — **vía rápida** (sin spec, evaluación ni plan; ledger ligero, verificación y revisión de dos lentes) |

> **⚠️ Ledger canónico de progreso.** Este fichero es la **fuente única de verdad** del avance del cambio.

- **Retro**: exenta (vía rápida)

## Fase 1 — al día con Kairos 0.7.0

**Estado**: en-revision · **Estimado**: 5h IA · **Real**: — · **Lentes**: A + B + **C** (redacción de secretos)

### T-01 — Los tokens de Kairos 0.7.0 y las claves privadas sin cierre se ocultan en todos los destinos

- **Descripción**: Se vendorizan el comprobador, su equivalente del cliente y el contrato de casos de v0.7.0. `redactar_para`, `redactar_estructura_para` y `redactar` ocultan `mpo_` con 43 o más caracteres. Una clave privada sin su línea END se busca antes que los tokens: el envío la rechaza y la redacción local la oculta hasta el final. La regla vive solo en `redact.py`.
- **Changelog**: Los tokens que emite Kairos 0.7.0 se ocultan en el journal, en el panel y en todo lo que se envía a un servidor de memoria. Una clave privada incompleta se oculta también, aunque lleve otra clave pegada delante.
- **Estado**: en-revision
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 2h · real —
- **Dependencias**: —
- **Archivos**: `agent-kits/shared/redact.py`, `agent-kits/shared/redact_comprobador.py`, `agent-kits/shared/journal-prompt.py`, `agent-kits/shared/agent-activity-store.py`, `agent-kits/shared/fixtures/privacy-oracle-copy.py`, `agent-kits/shared/fixtures/privacy-client-copy.mjs`, `agent-kits/shared/fixtures/redaction-cases-copy.json`, `agent-kits/shared/fixtures/redaction-server-copy.json`, `agent-kits/shared/fixtures/oraculo_privacidad.py`, `agent-kits/shared/test_redact.py`, `agent-kits/shared/test_redact_para.py`, `agent-kits/shared/test_redact_propiedad.py`, `agent-kits/shared/test_redact_local_no_deja_colas.py`, `agent-kits/shared/test_tokens_y_claves_privadas_ocultos_en_cada_destino.py`, `skills/knowledge-services/scripts/test_kairos_episodios.py`, `tests/test_hook_network_egress.py` (huella revisada), `docs/roadmap/README.md` (fila de la iniciativa), `CHANGELOG.md`, `CHANGELOG.es.md`
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_redact.py agent-kits/shared/test_redact_para.py agent-kits/shared/test_redact_propiedad.py agent-kits/shared/test_redact_local_no_deja_colas.py agent-kits/shared/test_tokens_y_claves_privadas_ocultos_en_cada_destino.py` → verde.
  - `python scripts/lint_plugin.py` → sin errores.

**Criterios de aceptación**

- [x] Las cuatro copias coinciden con v0.7.0 (salvo finales de línea), el contrato da el SHA-256 pactado y la procedencia guarda números medidos.
- [x] Los casos nuevos del contrato salen como pide `expect` en el envío, y ninguna lista cerrada de excepciones crece.
- [x] Un token `mpo_` y una clave privada sin cierre, sola o pegada a un token, no llegan a ningún destino, y ningún otro fichero del plugin guarda su propia lista de formatos.
- [x] La redacción no oculta menos que la de `2703777` en el contrato ni en los textos generados.
- [x] Las dos deudas menores de la iniciativa del 2026-12-23 quedan cerradas o declaradas.

RED: `agent-kits/shared/test_redact.py,test_redact_para.py,test_redact_propiedad.py,test_tokens_y_claves_privadas_ocultos_en_cada_destino.py` falló con 127 failed, 381 passed (seleccion de pruebas con -n 3): los tokens mpo de Kairos pasan sueltos en todos los destinos y un token pegado a una clave privada sin cierre deja ver su cuerpo · 2026-12-24.

**Evidencia** · 2026-12-24

- Las cuatro copias son iguales a las de v0.7.0 (`6227b5a`) sin contar los finales de línea. El contrato de casos da `5fcc733e08acd7b03b23f685e8225dabc9e5ca23de06b4a28f1846b275f9b008`.
- Contrato medido en el envío: 1275 casos, de ellos 1194 conformes, 15 errores previstos, 14 cierres por bloque privado abierto y 52 sobre-redacciones. Con 0.6.0 eran 1251, 1180, 5, 14 y 52: las dos listas de excepciones no crecen. En los 21 `payload_cases`: 4 conformes, 2 rechazos y 15 cierres.
- GREEN: las siete suites `test_redact*.py`, `2688 passed` (163 + 39 + 7 + 50 + 69 + 2341 + 19), y `44 passed` en las `serie` de redacción y journal (coste lineal incluido).
- Dos de las 127 pruebas en rojo fallaban además por un error propio (el orden de las claves esperadas y una carpeta llamada `chart.js`), corregido en el commit del arreglo.
- Contra `2703777`: 25 296 textos (contrato, `payload_cases`, 12 000 del generador de propiedad con cuatro semillas y 12 000 mezclas de tokens, claves privadas y contextos), ninguno redacta menos. Con el generador de `test_redact_local_no_deja_colas.py`, 24 000 textos y una diferencia: el envío conserva la `n` de un `\n` escapado delante de un `mpo_`, que antes se tragaba. No es parte de un secreto.
- La captura del turno y la actividad tenían su propia búsqueda de claves privadas sin cierre, después de `redactar`: con un token pegado delante, el cuerpo de la clave quedaba a la vista. Se retiran y la regla queda en `redact.py`.
- Límite: la redacción local oculta desde una línea BEGIN sin END hasta el final del texto. También pierde el resto un texto que solo cite esa línea, y un JSON cortado así deja de ser válido.
- Deudas menores de la iniciativa del 2026-12-23: el contrato nuevo no cubre ninguna de las dos (la comilla de cierre tras una contraseña de `curl -u` o `mysql -p` al final de una cadena JSON, y las mezclas raras del envío con un programa pegado a una clave de AWS). Siguen abiertas.

### T-02 — La guía de migración dice que el inicio de sesión funciona y desde qué versión

- **Descripción**: La guía de la 5.0.0 y su espejo retiran el aviso de que `kairos-mem login` no funciona, fijan Kairos 0.7.0 y kairos-mem 1.4.3 y explican los tokens de CI. `/doctor` avisa de la caducidad de un token usado como fichero de clave.
- **Changelog**: La guía de migración explica cómo iniciar sesión en Kairos 0.7.0 y cómo crear un token para CI, y `/doctor` avisa cuando el token de un fichero de clave está a punto de caducar.
- **Estado**: en-revision
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 2h · real —
- **Dependencias**: —
- **Archivos**: `docs/guides/migration-5.0.md`, `docs/en/guides/migration-5.0.md`, `skills/knowledge-services/references/kairos.md`, `skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/scripts/test_caducidad_credencial_aviso.py`, `skills/knowledge-services/scripts/test_kairos_doctor.py`, `skills/knowledge-services/scripts/test_kairos_salud.py`, `CHANGELOG.md`, `CHANGELOG.es.md`
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_caducidad_credencial_aviso.py skills/knowledge-services/scripts/test_kairos_doctor.py skills/knowledge-services/scripts/test_kairos_salud.py` → verde.
  - `python -m pytest -q tests/test_docs_have_an_english_mirror.py` → verde.

**Criterios de aceptación**

- [x] Las dos guías dicen lo mismo, no conservan el aviso, piden Kairos 0.7.0 y enlazan su guía de conexión.
- [x] Cada orden de la guía existe en `lib/cli.mjs` de kairos-mem 1.4.3.
- [x] La documentación que explica cómo conseguir una clave habla de tokens de CI que caducan.
- [x] Un fichero de clave con un token `mpo_` se acepta, y `/doctor` avisa de su caducidad a 14 días o menos.

RED: `skills/knowledge-services/scripts/test_caducidad_credencial_aviso.py` falló con 4 failed, 20 passed: /doctor no pregunta la caducidad del token de un fichero de clave · 2026-12-24.

**Evidencia** · 2026-12-24

- GREEN: `110 passed` en `test_caducidad_credencial_aviso.py`, `test_kairos_doctor.py` y `test_kairos_salud.py`; `303 passed` en los espejos en inglés, la documentación frente al código y los manuales.
- Las órdenes de la guía (`login --url`, `--device`, `setup --url --project --yes --client opencode`, `status --json`) se han leído en `lib/cli.mjs` de kairos-mem 1.4.3. Sin `--scope`, `login` pide ya lectura y escritura.
- El ancla `connect-by-signing-in-without-a-key` existe en `docs/install.md` de v0.7.0 y tiene edición en español; cada guía enlaza la suya.
- El código no comprobaba el prefijo de las claves: `mpo_` ya se aceptaba y ahora lo fija una prueba. `/doctor` pregunta la fecha a `GET /v1/auth/me` con cada credencial que el servidor ha aceptado; sin fecha no hay aviso ni error.
- Los manuales en PDF no incluyen estas páginas: `check-handbook.py` los da por vigentes.

### T-03 — Los contratos copiados de Kairos y kairos-mem corresponden a las versiones publicadas

- **Descripción**: Los esquemas, los ejemplos y el contrato de línea de comandos se comparan con v0.7.0 y con kairos-mem 1.4.3. El contrato de identidad y errores se pone al día con las respuestas de v0.7.0, que traen `kind`, `client_name` y la cabecera `WWW-Authenticate`.
- **Changelog**: Cuando a tu credencial de Kairos le falta un permiso, `/doctor` vuelve a decir qué revisar también con Kairos 0.7.0.
- **Estado**: en-revision
- **Tipo**: chore
- **Tiempo IA (ejec.)**: est. 1h · real —
- **Dependencias**: —
- **Archivos**: `skills/knowledge-services/backends/kairos_assets/schema-provenance.json`, `skills/knowledge-services/backends/kairos_assets/errores.json`, `skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/scripts/test_kairos_salud.py`, `skills/knowledge-services/scripts/test_kairos_doctor.py`, `CHANGELOG.md`, `CHANGELOG.es.md`, `skills/knowledge-services/scripts/fixtures/kairos_contract/` (contrato y respuestas), `skills/knowledge-services/scripts/fixtures/kairos_mem_cli_v1/PROCEDENCIA.json`, `skills/knowledge-services/scripts/test_kairos_contrato_fixtures.py`, `agent-kits/shared/test_mcp_client_clasificacion_errores.py`
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_kairos_contrato_fixtures.py skills/knowledge-services/scripts/test_kairos_mem_contrato_cli.py agent-kits/shared/test_mcp_client_clasificacion_errores.py` → verde.

**Criterios de aceptación**

- [x] Los ficheros copiados coinciden con las etiquetas publicadas y su procedencia lo dice.
- [x] La respuesta de identidad del contrato de Kairos 0.7.0 y sus 401 pasan el validador, y un campo desconocido se sigue detectando.
- [x] El adaptador trata igual un 401 con `WWW-Authenticate`.
- [x] El rechazo que dice qué permiso falta, nuevo en el MCP de 0.7.0, conserva la clase `configuracion` y su remedio.

RED: `skills/knowledge-services/scripts/test_kairos_contrato_fixtures.py` falló con 44 failed, 93 passed: el validador rechaza las respuestas de identidad y de error de Kairos 0.7.0 · 2026-12-24.

RED: `skills/knowledge-services/scripts/test_kairos_salud.py,test_kairos_doctor.py` falló con 6 failed, 55 passed: el texto de Kairos 0.7.0 que dice que permiso falta no se reconoce y pierde su clase y su remedio · 2026-12-24.

**Evidencia** · 2026-12-24

- Comparados con v0.7.0: los 2 esquemas y 30 ejemplos de `kairos_assets`, sin diferencias. Con kairos-mem 1.4.3 (`883ff37`): los 21 ficheros del contrato de línea de comandos, sin diferencias. Solo cambia su procedencia.
- `kairos_contract` se escribió a mano y sí estaba atrasado: pasa a la forma de v0.7.0. Una clase de credencial o una acción nuevas se aceptan, porque Kairos las declara abiertas.
- El MCP de 0.7.0 alarga el rechazo por permisos con el que falta. El adaptador comparaba el texto entero: una publicación pendiente habría pasado a fallo permanente en vez de quedar como problema de configuración. Corregido con una regla cerrada.
- GREEN: `193 passed` en el contrato, la línea de comandos y la clasificación de errores; `957 passed, 6 skipped` en las suites de Kairos tras la regla nueva; `1303 passed, 8 skipped` en knowledge-services completas antes de ella.
- Transversales: `1757 passed, 17 skipped, 6 failed` en la primera pasada; cuatro fallos eran la huella revisada de `agent-activity-store.py`, renovada tras comprobar que carga los mismos módulos, y dos fueron por carga de la máquina. Repetidas con la documentación, el diagnóstico y el paquete npm: `806 passed, 1 skipped` en journal, captura, actividad, curación, salida a red y línea roja de la cola.
- `lint_plugin.py`: 0 errores, 0 avisos. `evals/check.py`: 0 errores. `export-interop.py --check`: 86 ficheros al día. `scope-check.py`: 0 fuera de alcance.
- Sin comprobar: un servidor de Kairos 0.7.0 real, el inicio de sesión de kairos-mem y las pruebas en Linux.
