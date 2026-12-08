---
retro: memory-health
fecha: 2026-12-08
---

# Retro — memory-health (journal de sesión, code-health y dependency-upgrade)

Retro escrita a posteriori (2026-12-08). **Causas derivadas del ledger; sin entrevista (decisión del usuario, 2026-12-08).** Fuentes: [tasks.md](tasks.md) (vía rápida: sin spec, evaluación ni plan).

| Magnitud | Estimado | Real | Desviación |
|---|---|---|---|
| Horas humanas | 10,0 h | 9,5 h, anotado «(estimado)» | No calculable: el real no es una medida |
| Horas IA | 0,50 h + 0,13 h de supervisión | 0,48 h + 0,13 h, anotado «(estimado)» | No calculable |
| Tokens y coste | 240k · ≈520 € | 235k, anotado como estimado | No calculable (sin `usage-meter`) |
| Tokens/hora | — | `generacion: fuente: estimado`, sin ventana ni tokens reales | No calibra |

## Qué pasó (del ledger)

- 4 tareas completadas: T-01 journal de sesión (`journal.py` + hook `SessionEnd`), T-02 skill `code-health`, T-03 skill `dependency-upgrade`, T-04 integración y cierre.
- Verificación de cierre: 365 passed, 22 suites-script OK, `lint_plugin` 0 errores, `evals/check` 0 errores, `scope-check` 0 fuera.
- Revisión intento 1 hecha por el orquestador con fixtures, porque el revisor externo cayó por un 429: 0 Critical · 1 Important · 3 Minor (uno es una decisión), corregidos en `T-fix1` (369 passed).
- Revisión intento 2: sin gaps.
- El resumen por IA del journal no se implementó: la doc oficial dice que la salida de `SessionEnd` se ignora.

## Causas derivadas

1. **Hook global sin comprobar el contexto**: `SessionEnd` creaba `docs/knowledge/journal/` en cualquier repo con el plugin instalado (Important I1).
2. **Parser de requirements incompleto**: perdía `-e .` y `git+…` y arrastraba marcadores de entorno (Minor M3).
3. **Revisión sin contexto fresco**: el intento 1 lo hizo el orquestador por el 429, no un revisor independiente.

## Ajuste sugerido

Todo hook global comprueba primero que el proyecto usa el plugin, antes de escribir. Si el revisor externo falla, reintentar la lente fresca antes de cerrar.

## Conocimiento

Estado: sin cambios. La decisión del journal ya quedó registrada al cerrar y esta retro no añade doctrina nueva.
