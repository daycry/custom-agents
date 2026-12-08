# Copias literales fijas de ledgers y planes reales

Los tests que necesitan el texto de un ledger, un plan o un historial reales leen estas copias, no
`docs/roadmap/`. El plugin cambia el `estado` de la iniciativa viva (`roadmap-sync`), archiva sus
revisiones (`ledger-archive`) y el usuario renombra o archiva la carpeta: un test que leyera el
original se pondría en rojo sin que hubiera un defecto (auditoria-astra T-12).

Cada fichero es **byte a byte** el de `docs/roadmap/<fecha>-<nombre>/` en el commit `b22dcba`: git
guarda el mismo blob, así que la copia no ocupa espacio en el repositorio. No se editan; si un test
necesita otro estado, que lo construya sobre una copia en un temporal.

| Copia | Original (en `b22dcba`) |
|---|---|
| `activation-reliability/tasks.md` | `2026-09-03-activation-reliability/tasks.md` |
| `adversarial-review/tasks.md` | `2026-09-02-adversarial-review/tasks.md` |
| `auditoria-astra/improvement-plan.md` | `2026-11-24-auditoria-astra/improvement-plan.md` (en `borrador`) |
| `catalog-capabilities/execution-history.md` | `2026-10-07-catalog-capabilities/execution-history.md` |
| `debt-cleanup/tasks.md` | `2026-09-02-debt-cleanup/tasks.md` |
| `deterministic-guardrails/tasks.md` | `2026-09-02-deterministic-guardrails/tasks.md` |
| `dev-cycle-dataset/tasks.md` | `2026-09-16-dev-cycle-dataset/tasks.md` |
| `distribution/tasks.md` | `2026-09-03-distribution/tasks.md` |
| `knowledge-services/tasks.md` | `2026-09-15-knowledge-services/tasks.md` |
| `knowledge-split/tasks.md` | `2026-08-20-knowledge-split/tasks.md` |
| `live-visibility/tasks.md` | `2026-09-02-live-visibility/tasks.md` |
| `memory-health/tasks.md` | `2026-09-03-memory-health/tasks.md` |
| `panel-redesign/tasks.md` | `2026-10-15-panel-redesign/tasks.md` |
| `parity-core/tasks.md` | `2026-09-03-parity-core/tasks.md` |
| `plan-and-diet/tasks.md` | `2026-09-03-plan-and-diet/tasks.md` |
| `plugin-audit-2/tasks.md`, `plugin-audit-2/improvement-plan.md` | `2026-11-10-plugin-audit-2/` |
| `plugin-audit-remediation/tasks.md` | `2026-11-09-plugin-audit-remediation/tasks.md` |
| `roles-and-jira-flow/tasks.md` | `2026-09-03-roles-and-jira-flow/tasks.md` |
| `superiority/tasks.md` | `2026-09-03-superiority/tasks.md` |
| `training-data-services/tasks.md` | `2026-09-16-training-data-services/tasks.md` |
| `windows-console/tasks.md` | `2026-09-03-windows-console/tasks.md` |

Las 13 copias del corpus base de `changelog-sync` (los ledgers cerrados antes del `2026-09-04`:
`knowledge-split`, `adversarial-review`, `debt-cleanup`, `deterministic-guardrails`, `live-visibility`,
`activation-reliability`, `distribution`, `memory-health`, `parity-core`, `plan-and-diet`,
`roles-and-jira-flow`, `superiority` y `windows-console`) son el árbol sobre el que
`tests/test_cifras_medidas.py` mide las cifras `base_*` de la doc; su fecha está en `CORPUS_BASE`.

La guardia `tests/test_no_real_ledger_coupling.py` falla si un test nuevo vuelve a leer una iniciativa
real fuera de su lista blanca.
