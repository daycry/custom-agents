---
tasks: redaccion-kairos-0-6
descripcion: >
  Kairos 0.6.0 reconoce dos secretos nuevos, la invitación de un solo uso (`kinv_`) y el secreto de cliente de Google
  (`GOCSPX-`), que la redacción del plugin deja pasar al journal y a un servidor de memoria. Se traen las copias del
  comprobador y del contrato de v0.6.0 y se cubren los dos prefijos en la redacción local y en la de envío.
estado: en-progreso     # borrador | en-progreso | completado | cancelado
creado: 2026-12-23
actualizado: 2026-12-23
flujo: rapido             # vía rápida de /dev-cycle: sin spec/evaluación/plan; conserva verificación + revisión de dos lentes
changelog: Security
verificacion: obligatoria # cada `### T-XX` lleva `- **Verificación**:`; ledger-lint lo exige
test-plan: n/a (sin UI)   # biblioteca de redacción, con pruebas de comportamiento
---

# Checklist de Tareas — redaccion-kairos-0-6 (vía rápida)

| | |
|---|---|
| **Estado** | en-progreso |
| **Fecha** | 2026-12-23 |
| **Plan** | n/a — **vía rápida** (sin spec, evaluación ni plan; ledger ligero, verificación y revisión de dos lentes) |

> **⚠️ Ledger canónico de progreso.** Este fichero es la **fuente única de verdad** del avance del cambio.

- **Retro**: exenta (vía rápida)

## Fase 1 — redacción al día con Kairos 0.6.0

**Estado**: en-progreso · **Estimado**: 2h IA · **Real**: — · **Lentes**: A + B + **C** (redacción de secretos)

### T-01 — Las invitaciones de Kairos y los secretos de cliente de Google se ocultan en toda la redacción

- **Descripción**: Se vendorizan el comprobador, su equivalente del cliente y el contrato de casos de v0.6.0. `redactar_para`, `redactar_estructura_para` y `redactar` ocultan `kinv_` con 43 o más caracteres y `GOCSPX-` con 20 o más, con los límites de token del contrato.
- **Changelog**: Los enlaces de invitación de Kairos y los secretos de cliente de Google se ocultan antes de escribir en el journal o de enviar algo a un servidor de memoria.
- **Estado**: en-progreso
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 2h · real —
- **Dependencias**: —
- **Archivos**: `agent-kits/shared/redact.py`, `agent-kits/shared/redact_comprobador.py`, `agent-kits/shared/fixtures/privacy-oracle-copy.py`, `agent-kits/shared/fixtures/privacy-client-copy.mjs`, `agent-kits/shared/fixtures/redaction-cases-copy.json`, `agent-kits/shared/fixtures/redaction-server-copy.json`, `agent-kits/shared/fixtures/oraculo_privacidad.py`, `agent-kits/shared/test_redact.py`, `agent-kits/shared/test_redact_para.py`, `agent-kits/shared/test_redact_propiedad.py`, `skills/cybersecurity/references/semgrep-patterns.md`, `docs/roadmap/README.md` (fila de la iniciativa), `CHANGELOG.md`, `CHANGELOG.es.md`
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_redact.py agent-kits/shared/test_redact_para.py agent-kits/shared/test_redact_propiedad.py` → verde.
  - `python scripts/lint_plugin.py` → sin errores.
  - `python scripts/export-interop.py --check` → al día.

**Criterios de aceptación**

- [ ] Las cuatro copias coinciden con v0.6.0 (salvo finales de línea) y su procedencia guarda commit y SHA-256.
- [ ] Los 10 casos nuevos del contrato salen exactamente como pide `expect` en `redactar_para` y en `redactar`, incluidos los que no hay que redactar.
- [ ] `redactar_estructura_para` oculta los dos secretos en valores y en claves.
- [ ] Los recuentos fijados por las pruebas son los medidos y ninguna lista cerrada de excepciones crece.


RED: `agent-kits/shared/test_redact.py,test_redact_para.py,test_redact_propiedad.py` falló con 32 failed, 9 passed, 2347 deselected: redactar, redactar_para y redactar_estructura_para dejan pasar los dos prefijos y las copias son las de deb9f62 (1241 casos en lugar de 1251) · 2026-12-23.

