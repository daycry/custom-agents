---
retro: session-visibility
fecha: 2026-12-07
---

# Retro — session-visibility (sesiones Codex externas y captura de actividad)

Retro escrita a posteriori en plugin-audit-2 T-36. **Causas derivadas del ledger; sin entrevista (objetivo del usuario, 2026-12-07).** Fuentes: [tasks.md](tasks.md), [improvement-plan.md](improvement-plan.md), [testing/report.md](testing/report.md) y el PR #23 (`c1d8b20`, release v3.0.1).

| Magnitud | Estimado | Real | Desviación |
|---|---|---|---|
| Horas humanas | Sin presupuesto (corrección pedida por el usuario) | No registradas | No calculable |
| Horas IA | Sin presupuesto | No medidas: el ledger dice «Tiempo/tokens de generación completos: no medidos» | No calculable |
| Tokens y coste | Sin estimación | No medidos | No calculable |
| Tokens/hora | — | Sin medida independiente | No calibra |

## Qué pasó (del ledger)

- 3 tareas en 2 fases. La Fase 2 (T-03, ficha de ejecución con métricas y procedencia) **no estaba en el alcance inicial**: la añadió el usuario tras ver la primera entrega, junto con el renombrado de la vista «Actividad».
- 3 intentos de revisión de dos lentes: el 1 sin gaps (A+B+C), el 2 sobre el diff ampliado con 1 Minor (foco perdido tras errores repetidos), corregido con RED de navegador y revalidado en el 3.
- QA verde (18 pasan, 0 fallos, 0 flaky); cobertura del Python cambiado 92,58 % (mínimo 90).
- M-01 (navegador personal) quedó pendiente y declarado en QA.

## Causas derivadas

1. **Alcance ampliado durante la ejecución** (T-03 y aclaración de `apply_patch`): explica dos de los tres intentos de revisión.
2. **Defectos de UI que solo aparecen con el navegador real**: cuatro RED de navegador (vista inexistente, contador a 0, foco perdido, etiqueta de herramienta) que los tests de servicio no veían.

## Ajuste sugerido

En cambios de consola, presupuestar una iteración de UI tras la primera demo al usuario y empezar por los E2E de navegador (foco, contadores, estados vacíos) antes del servicio.

## Conocimiento

Estado: sin cambios. Nada cruza el umbral de `knowledge-write.md` (sin ciclo de depuración ni garantía rota).
