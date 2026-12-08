---
retro: parity-core
fecha: 2026-12-08
---

# Retro — parity-core (tiering, architect, tdd y reviewer)

Retro escrita a posteriori (2026-12-08). **Causas derivadas del ledger; sin entrevista (decisión del usuario, 2026-12-08).** Fuentes: [tasks.md](tasks.md) (vía rápida: sin spec, evaluación ni plan).

| Magnitud | Estimado | Real | Desviación |
|---|---|---|---|
| Horas humanas | 11,0 h | 10,1 h, anotado «(estimado)» | No calculable: el real no es una medida |
| Horas IA | 0,55 h + 0,14 h de supervisión | 0,50 h + 0,14 h, anotado «(estimado)» | No calculable |
| Tokens y coste | 260k · ≈575 € | 250k, anotado como estimado | No calculable (sin `usage-meter`) |
| Tokens/hora | — | `generacion: fuente: estimado`, sin ventana ni tokens reales | No calibra |

## Qué pasó (del ledger)

- 6 tareas completadas: tiering configurable (`model-tier.py`), agente `architect`, skill `tdd`, agente `reviewer`, referencias `docs-style` y `claude-code-contracts`, integración y cierre.
- Verificación de cierre: 308 passed, 17 suites-script OK, `lint_plugin` 0 errores, `scope-check` 0 fuera.
- Revisión intento 1: 0 Critical · 2 Important · 6 Minor + 2 decisiones, corregidos en `T-fix1` (321 passed).
- Revisión intento 2: sin gaps.
- Quedaron registradas cinco contradicciones o dudas con la doc oficial; por ejemplo, el Agent tool no acepta `effort`.

## Causas derivadas

1. **Contrato imposible para un subagente**: la «validación por trozos» del `architect` suponía diálogo, y un subagente devuelve un solo mensaje. Se rehízo en dos pasadas (Important I1).
2. **Pieza nueva sin cablear en la cadena**: `design:` faltaba en las plantillas y el dashboard ignoraba `design.md` (Important I2).
3. **Decisiones de seguridad descubiertas en la revisión**: la guardia del `architect` y la política Confluence de `design.md` salieron como decisiones del intento 1 (D1, D2).

## Ajuste sugerido

Al crear un agente, comprobar antes qué puede hacer como subagente (un solo mensaje, sin diálogo). Listar los consumidores del artefacto nuevo (plantillas, dashboard, brief, guardia).

## Conocimiento

Estado: sin cambios. El ADR de la iniciativa ya quedó aceptado al cerrar y esta retro no añade doctrina nueva.
