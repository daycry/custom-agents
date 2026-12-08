---
retro: deterministic-guardrails
fecha: 2026-12-08
---

# Retro — deterministic-guardrails (guardrails del implementer por script y hook)

Retro escrita a posteriori (2026-12-08). **Causas derivadas del ledger; sin entrevista (decisión del usuario, 2026-12-08).** Fuentes: [tasks.md](tasks.md) (vía rápida, sin spec, evaluación ni plan) y `git log` de la carpeta.

| Magnitud | Estimado | Real | Desviación |
|---|---|---|---|
| Horas humanas | 5,0 h | 4,2 h, marcado «(estimado)» | −16 % declarado; no cronometrado |
| Horas IA | 0,25 h (+0,06 h supervisión) | 0,23 h (+0,06 h), marcado «(estimado)» | −8 % declarado; no medido |
| Tokens y coste | 110k tokens · ≈260 € | 88k, sin medición (`generacion: fuente: estimado`, meter no disponible en el sandbox) | −20 % declarado; no medido |
| Tokens/hora | — | Sin `generacion:` medido | No calibra |

## Qué pasó (del ledger)

- 5 tareas en una fase: `guardrail-check.py` (20 tests), hook de guardia en el frontmatter del implementer, `scope-check.py` (9 tests) como puerta previa a la revisión, linter de `hooks`/`skills` nativos con ADR, y «Fase única» en `ledger-lint`.
- Contratos de hooks y subagentes verificados contra la documentación oficial antes de diseñar; `${CLAUDE_PLUGIN_ROOT}` en el frontmatter llevó fallback `find`.
- Revisión intento 1: 4 gaps (2 Important, 2 Minor). Important: la precarga `skills:` costaba unos 15k tokens por arranque, y había evasiones de git (`+main`, `sh -c`, `rm -rf .`).
- Intento 2: la corrección de las evasiones introdujo una regresión (un mensaje de commit con `rm -rf .` daba deny); se acotó a `-c` de shells y `eval`. 136 passed al cierre.
- Dos gaps aceptados como deuda (rutas case-sensitive, índice del roadmap bloqueado), saldados después en `debt-cleanup`.

## Causas derivadas

1. **Las reglas de denegación sobre comandos de shell tienen muchas formas de evasión**: la primera versión cubría las formas directas; la lente B encontró tres indirectas.
2. **Corregir por ampliación generó un falso positivo**: la recursión sobre cualquier token con `git`/`rm` bloqueaba texto inocuo.
3. **El hook no estaba activo en la propia sesión**: las reglas se cumplieron a mano.

## Ajuste sugerido

En guardrails sobre comandos, escribir desde el inicio tests negativos (texto inocuo que menciona el comando) junto a las evasiones.

## Conocimiento

Estado: sin cambios. La decisión del alcance del deny ya quedó registrada en su momento.
