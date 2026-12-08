---
retro: agent-best-practices
fecha: 2026-12-08
---

# Retro — agent-best-practices (prácticas de colecciones top aplicadas a los agentes)

Retro escrita a posteriori (2026-12-08). **Causas derivadas del ledger; sin entrevista (decisión del usuario, 2026-12-08).** Fuentes: [tasks.md](tasks.md), [evaluation.md](evaluation.md), [improvement-plan.md](improvement-plan.md), [analysis.md](analysis.md) y `git log` de la carpeta.

| Magnitud | Estimado | Real | Desviación |
|---|---|---|---|
| Horas humanas | 19,8 h (16,5 h base +20 %); plan 17,25 h base | No registradas («no cronometradas por tarea») | No calculable |
| Horas IA | 5,5 h (+1,4 h supervisión); plan 4,85 h | No medidas (sin `generacion:`) | No calculable |
| Tokens y coste | ~1,70 M tokens · ~1.023 € (plan ~1.069 €) | No medidos | No calculable |
| Tokens/hora | — | Sin medida | No calibra |

## Qué pasó (del ledger)

- 11 tareas en 4 fases: model tiering, arreglos puntuales, descriptions de enrutado, plantillas truncadas, tools mínimos, DoD por agente, `agent-kits/shared/`, revisión adversarial en `/dev-cycle` y linter con tests y CI.
- Dos tareas añadidas en planificación (T-04 plantillas truncadas, T-11 release): +0,75 h base sobre la evaluación.
- Revisión adversarial de dogfooding (C-07): GAP-1 descartado (espejo `.claude/` inexistente en el repo); GAP-2 corregido (evaluator y planner sí necesitan `Edit` para back-links).
- Verificación: parseo de frontmatter y linter en verde; los smoke-tests de carga de agente no eran ejecutables en el entorno.

## Causas derivadas

1. **Un supuesto de la spec era falso**: «quitar `Edit` a evaluator y planner» chocaba con los back-links que ambos escriben. Solo lo destapó la revisión con contexto fresco.
2. **Sin medición**: horas reales en «—» y sin marcadores del meter; la iniciativa no puede compararse con su presupuesto.

## Ajuste sugerido

Antes de recortar permisos de un agente, levantar la matriz agente × uso real de cada tool. Medir cada fase con el meter para que las iniciativas de prompts calibren.

## Conocimiento

Estado: sin cambios. La regla de tools mínimos ya quedó reflejada en la spec y en los frontmatter.
