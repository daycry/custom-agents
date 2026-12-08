---
retro: plan-and-diet
fecha: 2026-12-08
---

# Retro — plan-and-diet (skills cortas, Verificación por tarea y CI headless)

Retro escrita a posteriori (2026-12-08). **Causas derivadas del ledger; sin entrevista (decisión del usuario, 2026-12-08).** Fuentes: [tasks.md](tasks.md) (vía rápida: sin spec, evaluación ni plan).

| Magnitud | Estimado | Real | Desviación |
|---|---|---|---|
| Horas humanas | 8,0 h | 7,8 h, anotado «(estimado)» | No calculable: el real no es una medida |
| Horas IA | 0,42 h + 0,09 h de supervisión | 0,41 h + 0,09 h, anotado «(estimado)» | No calculable |
| Tokens y coste | 170k · ≈415 € | 165k, anotado como estimado | No calculable (sin `usage-meter`) |
| Tokens/hora | — | `generacion: fuente: estimado`, sin ventana ni tokens reales | No calibra |

## Qué pasó (del ledger)

- 4 tareas completadas: token-diet de 3 skills (289→149, 432→196 y 976→167 líneas, 0 párrafos perdidos), campo `Verificación` obligatorio, CI headless opcional, doc y cierre.
- Verificación de cierre: 248 passed, `lint_plugin` 0 errores, `ledger-lint` sin cambios en los 20 ledgers previos.
- Revisión intento 1: 0 Critical · 2 Important · 3 Minor, todos reproducidos y corregidos en `T-fix1` (249 passed). Ninguno rebatido.
- Revisión intento 2: sin gaps.

## Causas derivadas

1. **Dos parsers del mismo campo**: `ledger-lint.py` y `task-brief.py` leían `Verificación` de forma distinta (sub-lista y paréntesis con `:`). Se unificó en `parse_verificacion()` (Important 1 y 2).
2. **Criterio del ledger falso**: T-01 decía que el resto de SKILL.md no cambiaba de tamaño, y dos sí cambiaron (Minor 4).
3. **Workflow frágil**: en `headless.yml`, un paso nuevo sin `if:` correría sin secret (Minor 5).

## Ajuste sugerido

Si dos scripts leen el mismo campo del ledger, un solo parser importable desde el primer commit. Probarlo con el ledger real, no solo con fixtures.

## Conocimiento

Estado: sin cambios. El ADR de la iniciativa ya quedó aceptado al cerrar y esta retro no añade doctrina nueva.
