---
retro: debt-cleanup
fecha: 2026-12-08
---

# Retro — debt-cleanup (saldar la deuda de las tres iniciativas del 2026-09-02)

Retro escrita a posteriori (2026-12-08). **Causas derivadas del ledger; sin entrevista (decisión del usuario, 2026-12-08).** Fuentes: [tasks.md](tasks.md) (vía rápida, sin spec, evaluación ni plan) y `git log` de la carpeta.

| Magnitud | Estimado | Real | Desviación |
|---|---|---|---|
| Horas humanas | 5,5 h | 5,2 h, marcado «(estimado)» | −5 % declarado; no cronometrado |
| Horas IA | 0,28 h (+0,06 h supervisión) | 0,26 h (+0,06 h), marcado «(estimado)» | −7 % declarado; no medido |
| Tokens y coste | 115k tokens · ≈285 € | 105k, sin medición (`generacion: fuente: estimado`, meter no disponible en el sandbox) | −9 % declarado; no medido |
| Tokens/hora | — | Sin `generacion:` medido | No calibra |

## Qué pasó (del ledger)

- 6 tareas en una fase: debounce atómico y título sin negrita (live-visibility), rutas case-insensitive e índice del roadmap permitido (deterministic-guardrails), stems con límite, `revision.excluir` y paso 5-ter de `/setup` (adversarial-review), copia de la CI vigilada, linter de nombres genéricos y suite de shell de los hooks (20 casos).
- Verificación final: 184 passed (+28), `lint_plugin` 0 errores y 3 avisos, `ledger-lint` byte-idéntico en los ledgers previos.
- Revisión intento 1: 0 Critical, 0 Important, 3 Minor (corregidos o aceptados como diseño).
- Tras volcar al disco del usuario, el aviso «hooks.json ejecutable» saltaba en falso por el montaje sincronizado; el linter pasó a leer el modo del índice de git.
- Sin `flock`, el debounce garantiza integridad pero no unicidad (1 a 4 emisiones de 6); el ledger lo declara en vez de fingir la garantía.

## Causas derivadas

1. **Deuda anotada con precisión en las tres iniciativas previas**: cada tarea partía de un hallazgo concreto, de ahí una revisión sin gaps de corrección.
2. **El entorno de implementación difería del disco del usuario** (permisos de fichero): el falso aviso solo apareció tras el volcado.
3. **Real no medido**: horas y tokens «reales» son estimaciones.

## Ajuste sugerido

Verificar en el disco del usuario (o en Linux limpio) los checks que dependen de permisos o del sistema de ficheros antes de cerrar.

## Conocimiento

Estado: sin cambios. Las decisiones ya quedaron documentadas en CONVENTIONS y en los tests.
