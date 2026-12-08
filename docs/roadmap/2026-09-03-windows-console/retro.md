---
retro: windows-console
fecha: 2026-12-08
---

# Retro — windows-console (salida UTF-8 segura en consolas cp1252)

Retro escrita a posteriori (2026-12-08). **Causas derivadas del ledger; sin entrevista (decisión del usuario, 2026-12-08).** Fuentes: [tasks.md](tasks.md) (vía rápida: sin spec, evaluación ni plan).

| Magnitud | Estimado | Real | Desviación |
|---|---|---|---|
| Horas humanas | 11,6 h en el resumen; 10,4 h en la cabecera de fase | 11,6 h, anotado «(estimado)» | No calculable: el real copia el estimado |
| Horas IA | 0,67 h + 0,17 h de supervisión | 0,67 h + 0,17 h, anotado «(estimado)» | No calculable |
| Tokens y coste | 320k en el resumen; 285k · ≈545 € en la fase | 320k, anotado como estimado | No calculable (sin `usage-meter`) |
| Tokens/hora | — | `generacion: fuente: estimado`, sin ventana ni tokens reales | No calibra |

## Qué pasó (del ledger)

- Bug del usuario: `lint_plugin.py` reventaba con `UnicodeEncodeError` bajo `release.py` en Windows, y `release.py` lo daba por «PENDIENTE».
- 3 tareas iniciales (4,3 h): UTF-8 seguro en 27 scripts, que el fallo no se disfrace en `release.py`, y doc. Después, 3 tareas de corrección (T-04 3,5 h, T-05 2,6 h, T-06 1,2 h).
- Revisión intento 1: 1 Critical · 6 Important · 5 Minor (T-04). Intento 2: 5 Important · 2 Minor (T-05). Intento 3: 1 Important · 1 Minor (T-06).
- La última corrección no pasó por una lente de contexto fresco. La respaldan 265 tests de `test_console_encoding.py` y mutaciones.

## Causas derivadas

1. **Diagnóstico incompleto del primer arreglo**: el crash venía del pipe (hijo con `capture_output`), no de la consola. Había además un lado stdin del mismo bug (T-04).
2. **Correcciones que abren defectos nuevos**: el detector `lee_stdin` se apagaba a sí mismo, y el guardarraíl de los `.sh` solo reconocía una forma (intento 3).
3. **Estimado reescrito con las correcciones**: cada tarea de corrección entró con est = real, así que la desviación es 0 por construcción. La cabecera de fase se quedó en 10,4 h / 285k.

## Ajuste sugerido

En bugs de codificación, reproducir los dos lados (pipe y stdin) antes del primer arreglo. Presupuestar las rondas de corrección por separado, sin sumarlas al estimado original.

## Conocimiento

Estado: sin cambios. La causa raíz ya quedó documentada al cerrar y esta retro no añade doctrina nueva.
