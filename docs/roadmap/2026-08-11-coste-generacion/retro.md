---
retro: coste-generacion
fecha: 2026-12-08
---

# Retro — coste-generacion (usage-meter y calibración tokens→horas)

Retro escrita a posteriori (2026-12-08). **Causas derivadas del ledger; sin entrevista (decisión del usuario, 2026-12-08).** Fuentes: [tasks.md](tasks.md), [evaluation.md](evaluation.md), [improvement-plan.md](improvement-plan.md), [spec.md](spec.md) y `git log` de la carpeta.

| Magnitud | Estimado | Real | Desviación |
|---|---|---|---|
| Horas humanas | 19,2 h (16,0 h base +20 %); plan 16,75 h base (20,1 h con margen) | No registradas (columna «real» a 0 y «—» por tarea) | No calculable |
| Horas IA | 6,1 h (+1,5 h supervisión); plan 5,35 h | No medidas | No calculable |
| Tokens y coste | ~1,69 M tokens · ~995 € (plan ~1.044 €) | No medidos | No calculable |
| Tokens/hora | Default 300.000 (no calibrado) | Bloques `generacion:` con `fuente: estimado` y `tokens_reales: null` | No calibra |

## Qué pasó (del ledger)

- 10 tareas en 4 fases: verificación del formato JSONL, `usage-meter.py` con start/close/status y `fmt`, bloque `generacion:` en plantillas, meter en el ciclo, coste de proceso en `/roadmap-metrics`, ratio en `/retro`, medición por tarea.
- T-01 (verificación empírica del formato de transcripción) fue la condición del go y se hizo primero.
- E2E de juguete (T-10, delta del plan +0,75 h): `close` devolvió `fuente: medido` con 705 tokens facturables y `/roadmap-metrics` mostró la fila.
- Los artefactos de esta iniciativa llevan `fuente: estimado` retroactivo: se generaron antes de existir el meter.

## Causas derivadas

1. **La iniciativa que crea la medición no pudo medirse a sí misma**: sus propios bloques `generacion:` son estimados a juicio, con `tokens_reales: null`.
2. **Riesgo principal acotado pronto**: depender de un formato interno de transcripción se resolvió con una verificación empírica antes de construir.

## Ajuste sugerido

Desplegar el meter antes de abrir el siguiente artefacto, para que las iniciativas posteriores calibren el ratio con `fuente: medido`.

## Conocimiento

Estado: sin cambios. El contrato del dato ya está documentado en las plantillas y en CONVENTIONS.
