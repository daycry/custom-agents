---
retro: knowledge-verification
fecha: 2026-12-07
---

# Retro — knowledge-verification (diagnóstico por contenido y publicación confirmada)

Retro escrita a posteriori en plugin-audit-2 T-36. **Causas derivadas del ledger; sin entrevista (objetivo del usuario, 2026-12-07).** Fuentes: [tasks.md](tasks.md), el PR #25 (`2ccd0db`, release v3.0.1) y la retirada posterior de los backends en plugin-audit-2 T-08.

| Magnitud | Estimado | Real | Desviación |
|---|---|---|---|
| Horas humanas | Sin presupuesto (corrección) | No registradas | No calculable |
| Horas IA | Sin presupuesto | No medidas (sin `generacion:` ni marcadores del meter) | No calculable |
| Tokens y coste | Sin estimación | No medidos | No calculable |
| Tokens/hora | — | Sin medida independiente | No calibra |

## Qué pasó (del ledger)

- 1 tarea (T-01), 5 criterios cumplidos. RED inicial: 13 fallos de 14 casos y 4 más de metadatos inconsistentes (verde por nombre con `fm.hash` antiguo, chunks discrepantes ocultos, remedio sin regenerar el índice).
- Una primera propuesta (Graphiti «incompleto» sin manifiesto) se descartó porque rompía CA-04 (lectura de grupos poblados por otros clientes).
- La primera suite Linux amplia tuvo 37 fallos aunque su gate de cobertura pasaba: se contrastó con JUnit y no se dio por verde. Final: 1.271 pasados, 0 fallos; cobertura de los adaptadores 93,75 %.
- La comprobación real de solo lectura pasó de «ok por nombre» a detectar hashes desfasados en las 18 entradas publicadas.

## Causas derivadas

1. **Un gate de cobertura verde no es una suite verde**: la medición pasaba con 37 fallos. Es el aprendizaje principal.
2. **Contrato previo no visible al diseñar** (CA-04): costó una propuesta descartada.
3. Dependía del PR de metadatos de Kwipu (kwipu-metadata) y los dos backends se retiraron después (plugin-audit-2 T-08).

## Ajuste sugerido

Cada gate de cobertura se lee junto al resultado de la suite (JUnit o exit code), nunca solo. Antes de cambiar el veredicto de un adaptador, listar los contratos CA vigentes que lo leen.

## Conocimiento

Estado: sin cambios. La propuesta de memoria de esta iniciativa (`native-snapshot-hash-verification`) ya está en `docs/knowledge/candidates/pending/` y la resuelve plugin-audit-2 T-37; esta retro no crea otra.
