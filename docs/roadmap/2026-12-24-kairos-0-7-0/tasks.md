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

**Estado**: en-progreso · **Estimado**: 5h IA · **Real**: — · **Lentes**: A + B + **C** (redacción de secretos)

### T-01 — Los tokens de Kairos 0.7.0 y las claves privadas sin cierre se ocultan en todos los destinos

- **Descripción**: Se vendorizan el comprobador, su equivalente del cliente y el contrato de casos de v0.7.0. `redactar_para`, `redactar_estructura_para` y `redactar` ocultan `mpo_` con 43 o más caracteres. Una clave privada sin su línea END se busca antes que los tokens: el envío la rechaza y la redacción local la oculta hasta el final. La regla vive solo en `redact.py`.
- **Changelog**: Los tokens que emite Kairos 0.7.0 se ocultan en el journal, en el panel y en todo lo que se envía a un servidor de memoria. Una clave privada incompleta se oculta también, aunque lleve otra clave pegada delante.
- **Estado**: en-progreso
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 2h · real —
- **Dependencias**: —
- **Archivos**: `agent-kits/shared/redact.py`, `agent-kits/shared/redact_comprobador.py`, `agent-kits/shared/journal-prompt.py`, `agent-kits/shared/agent-activity-store.py`, `agent-kits/shared/fixtures/privacy-oracle-copy.py`, `agent-kits/shared/fixtures/privacy-client-copy.mjs`, `agent-kits/shared/fixtures/redaction-cases-copy.json`, `agent-kits/shared/fixtures/redaction-server-copy.json`, `agent-kits/shared/fixtures/oraculo_privacidad.py`, `agent-kits/shared/test_redact.py`, `agent-kits/shared/test_redact_para.py`, `agent-kits/shared/test_redact_propiedad.py`, `agent-kits/shared/test_redact_local_no_deja_colas.py`, `agent-kits/shared/test_tokens_y_claves_privadas_ocultos_en_cada_destino.py`, `skills/knowledge-services/scripts/test_kairos_episodios.py`, `docs/roadmap/README.md` (fila de la iniciativa), `CHANGELOG.md`, `CHANGELOG.es.md`
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_redact.py agent-kits/shared/test_redact_para.py agent-kits/shared/test_redact_propiedad.py agent-kits/shared/test_redact_local_no_deja_colas.py agent-kits/shared/test_tokens_y_claves_privadas_ocultos_en_cada_destino.py` → verde.
  - `python scripts/lint_plugin.py` → sin errores.

**Criterios de aceptación**

- [ ] Las cuatro copias coinciden con v0.7.0 (salvo finales de línea), el contrato da el SHA-256 pactado y la procedencia guarda números medidos.
- [ ] Los casos nuevos del contrato salen como pide `expect` en el envío, y ninguna lista cerrada de excepciones crece.
- [ ] Un token `mpo_` y una clave privada sin cierre, sola o pegada a un token, no llegan a ningún destino, y ningún otro fichero del plugin guarda su propia lista de formatos.
- [ ] La redacción no oculta menos que la de `2703777` en el contrato ni en los textos generados.
- [ ] Las dos deudas menores de la iniciativa del 2026-12-23 quedan cerradas o declaradas.


RED: `agent-kits/shared/test_redact.py,test_redact_para.py,test_redact_propiedad.py,test_tokens_y_claves_privadas_ocultos_en_cada_destino.py` falló con 127 failed, 381 passed (seleccion de pruebas con -n 3): los tokens mpo de Kairos pasan sueltos en todos los destinos y un token pegado a una clave privada sin cierre deja ver su cuerpo · 2026-12-24.

### T-02 — La guía de migración dice que el inicio de sesión funciona y desde qué versión

- **Descripción**: La guía de la 5.0.0 y su espejo retiran el aviso de que `kairos-mem login` no funciona, fijan Kairos 0.7.0 y kairos-mem 1.4.3 y explican los tokens de CI. `/doctor` avisa de la caducidad de un token usado como fichero de clave.
- **Changelog**: La guía de migración explica cómo iniciar sesión en Kairos 0.7.0 y cómo crear un token para CI, y `/doctor` avisa cuando el token de un fichero de clave está a punto de caducar.
- **Estado**: en-progreso
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 2h · real —
- **Dependencias**: —
- **Archivos**: `docs/guides/migration-5.0.md`, `docs/en/guides/migration-5.0.md`, `skills/knowledge-services/references/kairos.md`, `skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/scripts/test_caducidad_credencial_aviso.py`, `skills/knowledge-services/scripts/test_kairos_doctor.py`, `skills/knowledge-services/scripts/test_kairos_salud.py`, `CHANGELOG.md`, `CHANGELOG.es.md`
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_caducidad_credencial_aviso.py skills/knowledge-services/scripts/test_kairos_doctor.py skills/knowledge-services/scripts/test_kairos_salud.py` → verde.
  - `python -m pytest -q tests/test_docs_have_an_english_mirror.py` → verde.

**Criterios de aceptación**

- [ ] Las dos guías dicen lo mismo, no conservan el aviso, piden Kairos 0.7.0 y enlazan su guía de conexión.
- [ ] Cada orden de la guía existe en `lib/cli.mjs` de kairos-mem 1.4.3.
- [ ] La documentación que explica cómo conseguir una clave habla de tokens de CI que caducan.
- [ ] Un fichero de clave con un token `mpo_` se acepta, y `/doctor` avisa de su caducidad a 14 días o menos.


RED: `skills/knowledge-services/scripts/test_caducidad_credencial_aviso.py` falló con 4 failed, 20 passed: /doctor no pregunta la caducidad del token de un fichero de clave · 2026-12-24.

### T-03 — Los contratos copiados de Kairos y kairos-mem corresponden a las versiones publicadas

- **Descripción**: Los esquemas, los ejemplos y el contrato de línea de comandos se comparan con v0.7.0 y con kairos-mem 1.4.3. El contrato de identidad y errores se pone al día con las respuestas de v0.7.0, que traen `kind`, `client_name` y la cabecera `WWW-Authenticate`.
- **Changelog**: Cuando a tu credencial de Kairos le falta un permiso, `/doctor` vuelve a decir qué revisar también con Kairos 0.7.0.
- **Estado**: en-progreso
- **Tipo**: chore
- **Tiempo IA (ejec.)**: est. 1h · real —
- **Dependencias**: —
- **Archivos**: `skills/knowledge-services/backends/kairos_assets/schema-provenance.json`, `skills/knowledge-services/backends/kairos_assets/errores.json`, `skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/scripts/test_kairos_salud.py`, `skills/knowledge-services/scripts/test_kairos_doctor.py`, `CHANGELOG.md`, `CHANGELOG.es.md`, `skills/knowledge-services/scripts/fixtures/kairos_contract/` (contrato y respuestas), `skills/knowledge-services/scripts/fixtures/kairos_mem_cli_v1/PROCEDENCIA.json`, `skills/knowledge-services/scripts/test_kairos_contrato_fixtures.py`, `agent-kits/shared/test_mcp_client_clasificacion_errores.py`
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_kairos_contrato_fixtures.py skills/knowledge-services/scripts/test_kairos_mem_contrato_cli.py agent-kits/shared/test_mcp_client_clasificacion_errores.py` → verde.

**Criterios de aceptación**

- [ ] Los ficheros copiados coinciden con las etiquetas publicadas y su procedencia lo dice.
- [ ] La respuesta de identidad del contrato de Kairos 0.7.0 y sus 401 pasan el validador, y un campo desconocido se sigue detectando.
- [ ] El adaptador trata igual un 401 con `WWW-Authenticate`.
- [ ] El rechazo que dice qué permiso falta, nuevo en el MCP de 0.7.0, conserva la clase `configuracion` y su remedio.

RED: `skills/knowledge-services/scripts/test_kairos_contrato_fixtures.py` falló con 44 failed, 93 passed: el validador rechaza las respuestas de identidad y de error de Kairos 0.7.0 · 2026-12-24.


RED: `skills/knowledge-services/scripts/test_kairos_salud.py,test_kairos_doctor.py` falló con 6 failed, 55 passed: el texto de Kairos 0.7.0 que dice que permiso falta no se reconoce y pierde su clase y su remedio · 2026-12-24.

