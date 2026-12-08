---
retro: knowledge-split
fecha: 2026-12-08
---

# Retro — knowledge-split (un fichero por entrada en gotchas y lecciones)

Retro escrita a posteriori (2026-12-08). **Causas derivadas del ledger; sin entrevista (decisión del usuario, 2026-12-08).** Fuentes: [tasks.md](tasks.md) (vía rápida, sin spec, evaluación ni plan) y `git log` de la carpeta.

| Magnitud | Estimado | Real | Desviación |
|---|---|---|---|
| Horas humanas | 3,7 h | 3,7 h, marcado «(estimado)» | 0 % declarado; no cronometrado, no calculable |
| Horas IA | 0,15 h (+0,05 h supervisión) | 0,15 h (+0,05 h), marcado «(estimado)» | 0 % declarado; no medido |
| Tokens y coste | 70k tokens · ≈175 € | 56k, sin medición (`generacion: fuente: estimado`, meter no disponible en el sandbox) | −20 % declarado; no medido |
| Tokens/hora | — | Sin `generacion:` medido | No calibra |

## Qué pasó (del ledger)

- 5 tareas en una fase: migrar 3 gotchas y 9 lecciones a un fichero por entrada, índice como puerta de entrada con lectura selectiva, rutas en escritores y lectores, ADR de la decisión y fixture del espejo.
- T-05 fue una extensión decidida por el usuario tras la revisión: renombrado con IDs `GOT-NNN`/`LES-NNN` mediante `git mv`.
- La revisión de dos lentes dejó dos enmiendas: un sufijo de desambiguación en tres lecciones con el mismo título, y un glob muerto (`lessons/evaluator-*`) más dos menciones desactualizadas tras el renombrado (intento 2).
- Verificación: 9 suites verdes (`confluence_scope` 25/25, `qa_gate` 13/13, `worklog` 13/13, entre otras), `lint_plugin` 0 errores, `ledger-lint` 0 incoherencias.

## Causas derivadas

1. **Los criterios del renombrado no cubrían referencias derivadas** (globs en la documentación): la búsqueda por nombre antiguo no detectaba un patrón que dejaba de casar.
2. **Alcance ampliado en marcha** (T-05) sin reestimar; el ledger lo absorbe en las mismas cifras.
3. **Real no medido**: las horas «reales» son la propia estimación.

## Ajuste sugerido

En renombrados masivos, añadir al criterio una comprobación de que cada glob documentado sigue casando con al menos un fichero.

## Conocimiento

Estado: sin cambios. La decisión de estructura ya quedó registrada en su momento.
