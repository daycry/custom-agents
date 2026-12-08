---
retro: superiority
fecha: 2026-12-08
---

# Retro — superiority (doctor, changelog-sync, unit-tests, lente D y api-contract)

Retro escrita a posteriori (2026-12-08). **Causas derivadas del ledger; sin entrevista (decisión del usuario, 2026-12-08).** Fuentes: [tasks.md](tasks.md) (vía rápida: sin spec, evaluación ni plan).

| Magnitud | Estimado | Real | Desviación |
|---|---|---|---|
| Horas humanas | 14,0 h | 14,0 h, anotado «(estimado — `usage-meter` no disponible)» | No calculable: el real copia el estimado |
| Horas IA | 0,70 h + 0,18 h de supervisión | 0,70 h + 0,18 h, anotado «(estimado)» | No calculable |
| Tokens y coste | 340k · ≈730 € | «—» en el ledger | No calculable |
| Tokens/hora | — | `generacion: fuente: estimado`, sin ventana ni tokens reales | No calibra |

## Qué pasó (del ledger)

- 6 tareas completadas: `/doctor` + `doctor.py`, skill `changelog-sync`, skill `unit-tests`, lente D de rendimiento, skill `api-contract`, integración y cierre.
- Verificación de T-06: 530 passed, `lint_plugin` 0 errores · 3 avisos previos, `evals/check` 38 piezas sin errores, `scope-check` exit 0.
- Varios criterios de T-06 se cerraron con notas: las cifras cambiaron (18→17 skills, 10→9 agentes, base del diff) porque `roles-and-jira-flow` se comiteó entre medias.
- El ledger no trae sección de revisión de dos lentes. Solo una nota de T-06 afirma que la revisión pasó sin gaps.

## Causas derivadas

1. **Ledger escrito antes que otra iniciativa en paralelo**: los conteos y la base del diff de los criterios quedaron viejos y se corrigieron con notas en el cierre.
2. **Revisión sin traza**: no hay tabla de gaps ni cabecera `intento N`, así que la revisión no se puede verificar desde el ledger.

## Ajuste sugerido

Si dos iniciativas avanzan a la vez sobre los mismos conteos, fijar los criterios contra el estado real al empezar cada tarea. Dejar siempre la sección de revisión en el ledger, aunque salga sin gaps.

## Conocimiento

Estado: sin cambios. La lección de la iniciativa ya quedó registrada al cerrar y esta retro no añade doctrina nueva.
