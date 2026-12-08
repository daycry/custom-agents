---
retro: qa-strict
fecha: 2026-12-08
---

# Retro — qa-strict (qa estricto y puertas deterministas en /dev-cycle)

Retro escrita a posteriori (2026-12-08). **Causas derivadas del ledger; sin entrevista (decisión del usuario, 2026-12-08).** Fuentes: [tasks.md](tasks.md), [evaluation.md](evaluation.md), [improvement-plan.md](improvement-plan.md) y `git log` de la carpeta.

| Magnitud | Estimado | Real | Desviación |
|---|---|---|---|
| Horas humanas | 22,8 h (19,0 h base +20 %); plan 19,5 h base | No registradas («no cronometradas por tarea») | No calculable |
| Horas IA | 6,7 h (+1,7 h supervisión); plan 5,8 h | No medidas (sin `generacion:`) | No calculable |
| Tokens y coste | ~1,69 M tokens · ~1.174 € (plan ~1,73 M) | No medidos | No calculable |
| Tokens/hora | — | Sin medida | No calibra |

## Qué pasó (del ledger)

- 8 tareas en 4 fases: `qa-gate.py`, `ledger-lint.py`, Playwright estricto, hook de aviso sobre `tasks.md`, cobertura criterios↔tests, bucle acotado a 3 y doble lente en `/dev-cycle`, bloques opt-in API/A11Y.
- Primera revisión de dos lentes (dogfooding de C-06): `qa-gate.py` tenía 3 falsos verdes de severidad alta; `ledger-lint.py`, 2 falsos negativos, 3 falsos rojos y 1 crash; `coverage-check.py` y la config de Playwright, un falso verde cada uno.
- Todo corregido con tests de regresión (`qa-gate` 13/13, `ledger-lint` 8/8). El hook salió sin defectos.
- Dos afirmaciones infladas del ledger se corrigieron tras la revisión. La release quedó a cargo del usuario.

## Causas derivadas

1. **Los scripts de puerta salieron con falsos verdes**: la primera versión solo cubría el camino feliz; los inputs adversariales de la lente B destaparon los casos límite del formato de Playwright y del ledger.
2. **La revisión con contexto fresco pagó su coste en la misma iniciativa** que la introdujo.
3. **Sin medición**: horas reales en 0/«—»; la iniciativa no calibra.

## Ajuste sugerido

Al escribir una puerta determinista, incluir desde el inicio casos adversariales (vacío, interrumpido, formatos alternativos) en sus tests. Medir cada fase con el meter.

## Conocimiento

Estado: sin cambios. Los casos límite ya viven como tests de regresión de cada script.
