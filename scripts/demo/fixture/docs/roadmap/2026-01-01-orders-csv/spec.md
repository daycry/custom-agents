---
spec: orders-csv
descripcion: Add a CSV export for orders.
estado: implementada
creado: 2026-01-01
actualizado: 2026-01-01
evaluacion: evaluation.md
plan: improvement-plan.md
---

# Orders CSV export

The export gives operators a predictable file to open in a spreadsheet.
See the [evaluation](evaluation.md) and [approved plan](improvement-plan.md).

## Scope

Export the order ID and note using Python's standard CSV writer. The caller
supplies the orders. Filtering and file downloads are outside this change.

## Acceptance criteria

- [x] Keep the header order: order_id, note.
- [x] Preserve commas and quotes in order notes.

## Verification

Run `python check_csv.py` from the fixture root to check the header and the
round-trip through the CSV reader.
