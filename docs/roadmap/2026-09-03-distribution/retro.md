---
retro: distribution
fecha: 2026-12-08
---

# Retro — distribution (exportación portable y release.py completo)

Retro escrita a posteriori (2026-12-08). **Causas derivadas del ledger; sin entrevista (decisión del usuario, 2026-12-08).** Fuentes: [tasks.md](tasks.md) (vía rápida: sin spec, evaluación ni plan).

| Magnitud | Estimado | Real | Desviación |
|---|---|---|---|
| Horas humanas | 9,0 h | 8,6 h, anotado «(estimado)» | No calculable: el real no es una medida |
| Horas IA | 0,47 h + 0,10 h de supervisión | 0,45 h + 0,10 h, anotado «(estimado)» | No calculable |
| Tokens y coste | 190k · ≈470 € | 185k, anotado como estimado | No calculable (sin `usage-meter`) |
| Tokens/hora | — | `generacion: fuente: estimado`, sin ventana ni tokens reales | No calibra |

## Qué pasó (del ledger)

- 4 tareas completadas: T-01 `export-skills.py` portable, T-02 `release.py` completo, T-03 pulido de distribución, T-04 doc y cierre.
- Verificación de cierre: 285 passed, `lint_plugin` 0 errores, `evals/check` 0 errores, `export-skills --check` 73 ficheros sin problemas, `release.py 9.9.9 --dry-run` sin tocar el árbol.
- Revisión intento 1: 0 Critical · 3 Important · 5 Minor, los 8 reproducidos y corregidos en `T-fix1` (290 passed). Ninguno rebatido.
- Revisión intento 2: sin gaps.

## Causas derivadas

1. **Precondiciones de `release.py` ausentes en la primera versión**: un árbol sucio se arrastraba al commit de release y una versión menor o igual no abortaba (Important 1 y 2, ambos reproducidos).
2. **Test unidireccional**: `test_manifests.py` no detectaba una skill listada pero inexistente (Important 3).
3. **Afirmación del ledger sin respaldo**: T-01 decía que la Release fijaba las mtimes del zip y `release.yml` no lo hacía (Minor 8).

## Ajuste sugerido

En scripts que escriben y comitean, poner las precondiciones (árbol limpio, versión creciente, tag libre) como criterios desde el principio. Los tests de sincronización comparan conjuntos en ambos sentidos.

## Conocimiento

Estado: sin cambios. La iniciativa ya dejó su lección al cerrar y esta retro no añade doctrina nueva.
