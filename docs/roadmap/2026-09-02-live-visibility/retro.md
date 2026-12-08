---
retro: live-visibility
fecha: 2026-12-08
---

# Retro — live-visibility (progreso en vivo, contexto de sesión y statusline)

Retro escrita a posteriori (2026-12-08). **Causas derivadas del ledger; sin entrevista (decisión del usuario, 2026-12-08).** Fuentes: [tasks.md](tasks.md) (vía rápida, sin spec, evaluación ni plan) y `git log` de la carpeta.

| Magnitud | Estimado | Real | Desviación |
|---|---|---|---|
| Horas humanas | 4,0 h | 3,8 h, marcado «(estimado)» | −5 % declarado; no cronometrado |
| Horas IA | 0,20 h (+0,05 h supervisión) | 0,20 h (+0,05 h), marcado «(estimado)» | 0 % declarado; no medido |
| Tokens y coste | 90k tokens · ≈210 € | 78k, sin medición (`generacion: fuente: estimado`, meter no disponible en el sandbox) | −13 % declarado; no medido |
| Tokens/hora | — | Sin `generacion:` medido | No calibra |

## Qué pasó (del ledger)

- 4 tareas en una fase: `progress-report.py` (18 tests), tres hooks (PostToolUse, SubagentStop, SessionStart), statusline opt-in con paso 5-bis en `/setup`, y doc con linter de `hooks.json` (TDD: RED en el caso 10, GREEN 11/11).
- Contratos oficiales de hooks y statusline verificados antes de diseñar; la ruta de la statusline se escribe absoluta porque la variable del plugin no está documentada ahí.
- Un defecto se cazó en la prueba de la statusline: comillas escapadas dentro de una cadena bash dejaban vacío el tramo del roadmap.
- Revisión intento 1: 8 gaps reales corregidos (BOM UTF-8, `HOME` sin definir con `set -u`, horas estimadas rotuladas como reales, rutas Windows, entre otros); 3 aceptados como deuda y saldados en `debt-cleanup`. 104 passed al cierre.

## Causas derivadas

1. **Los hooks y scripts nuevos no cubrían entornos degradados** (BOM, variables sin definir, rutas Windows, `core.fileMode=false`): la lente B encontró cinco de los ocho gaps ahí.
2. **Mezcla de horas medidas y estimadas en la misma métrica**: la línea sumaba como «real» valores marcados `(estimado)`.
3. **Sin suite de shell** en el repo: la evidencia de los hooks fue simulación manual hasta `debt-cleanup`.

## Ajuste sugerido

En hooks y statusline, probar desde el primer intento con `HOME` sin definir, BOM y rutas Windows. Distinguir siempre lo medido de lo estimado en cualquier cifra que se muestre.

## Conocimiento

Estado: sin cambios. Las correcciones ya están en los tests y en CONVENTIONS.
