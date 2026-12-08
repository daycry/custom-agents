---
retro: roles-and-jira-flow
fecha: 2026-12-08
---

# Retro — roles-and-jira-flow (un rol, un dueño y ciclo Jira determinista)

Retro escrita a posteriori (2026-12-08). **Causas derivadas del ledger; sin entrevista (decisión del usuario, 2026-12-08).** Fuentes: [tasks.md](tasks.md) (vía rápida: sin spec, evaluación ni plan).

| Magnitud | Estimado | Real | Desviación |
|---|---|---|---|
| Horas humanas | 9,0 h | 9,0 h, anotado «(estimado)» | No calculable: el real copia el estimado |
| Horas IA | 0,52 h + 0,13 h de supervisión | 0,52 h + 0,13 h, anotado «(estimado)» | No calculable |
| Tokens y coste | 210k · ≈470 € | 210k, anotado como estimado | No calculable (sin `usage-meter`) |
| Tokens/hora | — | `generacion: fuente: estimado`, sin ventana ni tokens reales | No calibra |

## Qué pasó (del ledger)

- 5 tareas completadas: mapa de roles, `jira-flow.py`, cableado del ciclo, coste del ciclo medido, integración y cierre. Se retiraron `pdfy` y la skill `discovery`.
- Revisión intento 1: 12 gaps (1 Critical · 7 Important · 4 Minor) más 1 Minor hallado al verificar, todos reproducidos y corregidos en `T-fix1`. El resumen recibido decía 6 Important y la lista traía 7.
- Tras la corrección: 530 passed (510 antes + 20 tests nuevos) y salida real de los 7 eventos y 5 caminos de rechazo de `jira-flow.py`.
- Revisión intento 2: sin gaps, re-verificada con Jira activado en un proyecto temporal.
- Pendiente según el ledger: el ciclo completo contra un Jira real no se ejecutó en la sesión.

## Causas derivadas

1. **Criterios marcados sin implementación**: la idempotencia estaba marcada `[x]` y `grep -c idempot jira-flow.py` daba 0. Tampoco se leía `.claude/jira.json` (Important 3 y 4).
2. **Puerta de Done mal asignada**: `aprobado` lo disparaba `qa` y transicionaba a Done sin comprobar nada (Critical 1).
3. **Prosa desincronizada con el repo**: los README decían diez agentes con nueve reales, y FLOWS no tenía el ciclo prometido (Important 8, Minor 12).

## Ajuste sugerido

No marcar un criterio `[x]` sin un comando de Verificación que lo demuestre. En scripts que publican en sistemas externos, probar primero el camino «desactivado».

## Conocimiento

Estado: sin cambios. La regla de un rol, un dueño ya quedó como ADR al cerrar y esta retro no añade doctrina nueva.
