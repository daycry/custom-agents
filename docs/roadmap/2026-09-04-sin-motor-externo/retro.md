---
retro: sin-motor-externo
fecha: 2026-12-08
---

# Retro — sin-motor-externo (la cadena nativa como único motor)

Retro escrita a posteriori (2026-12-08). **Causas derivadas del ledger; sin entrevista (decisión del usuario, 2026-12-08).** Fuentes: [tasks.md](tasks.md) (vía rápida: sin spec, evaluación ni plan).

| Magnitud | Estimado | Real | Desviación |
|---|---|---|---|
| Horas humanas | 3,9 h | 3,9 h, anotado «(estimado)» | No calculable: el real copia el estimado |
| Horas IA | 0,21 h + 0,06 h de supervisión | 0,21 h + 0,06 h, anotado «(estimado)» | No calculable |
| Tokens y coste | 102k · ≈205 € | 102k, anotado como estimado | No calculable (sin `usage-meter`) |
| Tokens/hora | — | `generacion: fuente: estimado`, sin ventana ni tokens reales | No calibra |

## Qué pasó (del ledger)

- 5 tareas completadas: README sin comparación, `/dev-cycle` sin Modo A (218→198 líneas), notas de atribución por patrón, fixture de `skill-index` y re-medición de cifras vivas.
- Reparto previo: 130 aciertos en 43 ficheros clasificados en piezas vivas (retiradas), registros fechados (intactos) y casos dudosos (decisión propia).
- Verificación global: 1178 passed (también con cp1252), `lint_plugin` 0 errores, `evals/check` 0 errores, `export-skills --check` sin problemas.
- Revisión intento 1 (2026-09-07): 10 gaps (3 Important · 7 Minor), todos corregidos. Casi todos de registro o de fuerza de test. El ledger no trae un intento 2.

## Causas derivadas

1. **Cifras del ledger que no reproducen**: la Verificación global se contradecía con las Notas de cierre (101/31 frente a 116/32), y varias salidas pegadas no coincidían al re-medir (Important 1, Minor 4-6).
2. **Commit intermedio en rojo**: T-05 dejaba la suite roja hasta el commit siguiente, porque las cifras vivas dependían del ledger aún no registrado (Important 2).
3. **Test que no discriminaba**: el mutante del recorte del hint sobrevivía (Important 3).

## Ajuste sugerido

Pegar las salidas después del último cambio del ledger, no antes. Cada commit deja la suite en verde por sí solo.

## Conocimiento

Estado: sin cambios. Los gaps son de registro y fuerza de test, ya corregidos, y esta retro no añade doctrina nueva.
