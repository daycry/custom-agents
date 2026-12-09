---
tasks: orders-csv
estado: en-progreso
verificacion: obligatoria
---

# Orders CSV export

> Ledger canónico for the sample initiative.

## Resumen de progreso

| Fase | Completadas | Total |
|---|---:|---:|
| Fase 1 — Export and verify | 1 | 2 |

## Fase 1 — Export and verify

**Estado**: en-progreso

### T-01 — Export orders as CSV

- **Estado**: completado
- **Tipo**: feature
- **Verificación**: `python check_csv.py`

**Criterios de aceptación**
- [x] A field containing commas and quotes round-trips correctly.

### T-02 — Review the export

- **Estado**: en-revision
- **Tipo**: tests
- **Verificación**: `python check_csv.py`

**Criterios de aceptación**
- [ ] Record the review verdict in the project ledger.
