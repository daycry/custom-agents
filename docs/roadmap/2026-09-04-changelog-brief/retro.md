---
retro: changelog-brief
fecha: 2026-12-08
---

# Retro — changelog-brief (bullet legible del CHANGELOG)

Retro escrita a posteriori (2026-12-08). **Causas derivadas del ledger; sin entrevista (decisión del usuario, 2026-12-08).** Fuentes: [tasks.md](tasks.md) (vía rápida: sin spec, evaluación ni plan).

| Magnitud | Estimado | Real | Desviación |
|---|---|---|---|
| Horas humanas | 17,1 h | 17,1 h, anotado «(estimado)» | No calculable: el real copia el estimado |
| Horas IA | 1,05 h + 0,27 h de supervisión | 1,05 h + 0,27 h, anotado «(estimado)» | No calculable |
| Tokens y coste | 470k · ≈890 € | 470k, anotado como estimado | No calculable (sin `usage-meter`) |
| Tokens/hora | — | `generacion: fuente: estimado`, sin ventana ni tokens reales | No calibra |

## Qué pasó (del ledger)

- 5 tareas iniciales (6,7 h): escalera del resumen, ficheros clave, empuje con `--check` y `ledger-lint`, campo en `implementer` y plantilla, doc. Después, 2 tareas de corrección: T-06 4,5 h y T-07 5,8 h, el 60 % del total.
- Hallazgo de las notas de cierre: la información «qué cambia para quien lo usa» no estaba en el ledger. El corte por delimitador rescataba 9 de 63 tareas.
- Revisión intento 1: 12 gaps (8 Important · 4 Minor), corregidos en T-06. Intento 2: 7 Important · 6 Minor, corregidos en T-07.
- El tercer intento lo verificó la orquestación; la última ronda no pasó por una lente de contexto fresco.

## Causas derivadas

1. **Cifras escritas a mano en la prosa**: tres de los cuatro Important del intento 2 eran números que no reproducían. T-07 atacó la clase con marcadores `m@` y `test_cifras_medidas.py`.
2. **Parsers y tests que no comparaban lo mismo**: los dos parsers del campo seguían sin coincidir, y el test comparaba regex sueltas. Además había mutantes vivos y una suite sin `def test_*` fuera de pytest (gaps 16, 18 y 19).
3. **Correcciones que abren defectos**: la guarda de abreviaturas rompía en silencio el tope de frases (gap 13, regresión).

## Ajuste sugerido

Toda cifra de la prosa la imprime un script o lleva marcador verificable desde la primera tarea. Presupuestar las rondas de corrección aparte: aquí costaron más que la implementación.

## Conocimiento

Estado: sin cambios. El patrón de cifras medidas ya quedó en el repo como test y esta retro no añade doctrina nueva.
