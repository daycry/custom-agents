---
retro: adversarial-review
fecha: 2026-12-08
---

# Retro — adversarial-review (la revisión de dos lentes pasa a skill compartida)

Retro escrita a posteriori (2026-12-08). **Causas derivadas del ledger; sin entrevista (decisión del usuario, 2026-12-08).** Fuentes: [tasks.md](tasks.md) (vía rápida, sin spec, evaluación ni plan) y `git log` de la carpeta.

| Magnitud | Estimado | Real | Desviación |
|---|---|---|---|
| Horas humanas | 4,5 h | 4,1 h, marcado «(estimado)» | −9 % declarado; no cronometrado |
| Horas IA | 0,22 h (+0,05 h supervisión) | 0,21 h (+0,05 h), marcado «(estimado)» | −5 % declarado; no medido |
| Tokens y coste | 95k tokens · ≈235 € | 90k, sin medición (`generacion: fuente: estimado`, meter no disponible en el sandbox) | −5 % declarado; no medido |
| Tokens/hora | — | Sin `generacion:` medido | No calibra |

## Qué pasó (del ledger)

- 4 tareas en una fase: `skills/adversarial-review/SKILL.md` como fuente única, `review-lens-select.py` con tests (lente C condicional), cableado en `/dev-cycle` sin duplicar (181 → 156 líneas) y documentación con espejos EN.
- TDD en el script: RED 13 failed, GREEN 14 passed.
- Revisión intento 1: 7 gaps reales (0 Critical, 2 Important, 5 Minor), ninguno rebatido. Los Important: `lstrip("./")` borraba caracteres y las rutas no-ASCII con `core.quotepath` no casaban. Intento 2 sin gaps.
- Verificación final: 156 passed tras la corrección, `lint_plugin` 0 errores, `scope-check` 0 fuera de alcance.
- Flakiness anotada: 2 fallos sueltos justo tras editar los tests; 50+ ejecuciones posteriores en verde.

## Causas derivadas

1. **Los casos límite de rutas y diffs se escaparon a los tests iniciales**: prefijo `./`, rutas no-ASCII, líneas que empiezan por `++`. Los cazó la lente B.
2. **La heurística por ruta daba falsos positivos** (`author.md`, `oracle.py`); se acotó con stems anclados y quedó deuda que saldó `debt-cleanup`.

## Ajuste sugerido

En scripts que parsean salida de git, incluir desde el RED rutas con punto inicial, no-ASCII y repos sin commits.

## Conocimiento

Estado: sin cambios. La lección de la extracción ya se registró y aceptó en su momento.
