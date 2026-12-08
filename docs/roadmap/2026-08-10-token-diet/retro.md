---
retro: token-diet
fecha: 2026-12-08
---

# Retro — token-diet (dieta de tokens del plugin)

Retro escrita a posteriori (2026-12-08). **Causas derivadas del ledger; sin entrevista (decisión del usuario, 2026-12-08).** Fuentes: [tasks.md](tasks.md), [evaluation.md](evaluation.md), [improvement-plan.md](improvement-plan.md) y `git log` de la carpeta.

| Magnitud | Estimado | Real | Desviación |
|---|---|---|---|
| Horas humanas | 12,9 h (10,75 h base +20 %) | No registradas («no cronometradas») | No calculable |
| Horas IA | 3,6 h (+0,9 h supervisión); ledger 3,0 h | No medidas (sin `generacion:`) | No calculable |
| Tokens y coste | ~1,24 M tokens · ~669 € | No medidos | No calculable |
| Tokens/hora | — | Sin medida | No calibra |

## Qué pasó (del ledger)

- 8 tareas en 3 fases: fragmentos `read-discipline.md` y `output-discipline.md`, filtrado de payloads Atlassian, progressive disclosure de documenter y nemesis, skill `rates-verify` e integración.
- Hallazgo de implementación: el ahorro de la progressive disclosure fue modesto, porque documenter y nemesis ya externalizaban casi todo a sus kits.
- Revisión de dos lentes: el ledger declaraba un test de `rates-verify` en CI que no existía y una adopción en `qa` que no era cierta; a `rates-verify` le faltaba validar el rango del precio. Los tres se corrigieron.
- El ahorro real de tokens no se midió (el filtrado Atlassian depende del volumen de issues).

## Causas derivadas

1. **El ledger se marcó por encima de lo hecho**: criterios con script y test que una skill de prosa con `WebFetch` no puede tener. Lo destapó la lente A.
2. **La estimación del ahorro partió de un estado viejo de los prompts**: parte de la disclosure ya estaba hecha.
3. **Sin medición** de horas ni de tokens, ni del ahorro que era el objetivo.

## Ajuste sugerido

En iniciativas de ahorro, medir el tamaño de los prompts antes y después para que el objetivo sea verificable. No marcar criterios de test en piezas que solo usan herramientas de agente.

## Conocimiento

Estado: sin cambios. Las correcciones ya están en la skill y en el ledger.
