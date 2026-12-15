---
spec: spec.md
evaluation: evaluation.md
tasks: tasks.md
---

# Adaptadores de memoria opcionales

| Campo | Valor |
|---|---|
| **Estado** | en-progreso |
| **Fecha** | 2026-12-15 |
| **Spec** | [Criterios](spec.md) |
| **Evaluación** | [Presupuesto aprobado](evaluation.md) |
| **Tareas** | [Registro de ejecución](tasks.md) |

## Decisiones de integración

La base local incluye la publicación 4.1.0 de Kairos, sus nueve fases y T-25. Se aplica el acuerdo del 9 de diciembre, posterior al ADR-030. Kairos sigue siendo el recomendado. Los dos adaptadores son opcionales, se resuelven por tipo y no modifican el núcleo. El alta en servicios reales queda fuera de las pruebas automáticas.

La referencia del worker es `f8e3fb9` y la del bridge es `9fee13a`. El cliente común limita el cuerpo a 262.144 bytes y la respuesta a 2 MiB. La clave de tipo `claude-mem` se resuelve en `claude_mem.py`. El directorio del checkout solo se incluye en guardados por loopback. La cola usa el motor de entrega del ADR-028. Las pruebas deben simular la caída entre alta y revocación.

## Fases y presupuesto heredado

| Fase | Entrega | Horas humanas | Horas IA | Millones de tokens | EUR |
|---|---|---:|---:|---:|---:|
| 1 · C-01 | [Validar la configuración y leer el worker](tasks.md#fase-1) | 18,0 | 9,1 | 6,54 | 952 |
| 2 · C-02 | [Publicar y revocar entradas aprobadas](tasks.md#fase-2) | 28,8 | 13,0 | 9,29 | 1.514 |
| 3 · C-04 | [Validar el destino de exportación y vincular el snapshot](tasks.md#fase-3) | 15,6 | 7,2 | 5,16 | 821 |
| 4 · C-05 | [Exportar con manifiesto y recuperación](tasks.md#fase-4) | 18,0 | 8,4 | 6,02 | 948 |
| 5 · C-06 | [Validar coexistencia, errores y arneses](tasks.md#fase-5) | 14,4 | 6,0 | 4,30 | 754 |
| 6 · C-07 | [Actualizar documentación, compatibilidad y distribución](tasks.md#fase-6) | 7,8 | 2,6 | 1,89 | 405 |
| 7 · C-03 | [Emitir hitos con autorización explícita](tasks.md#fase-7) | 6,6 | 3,4 | 2,41 | 349 |
| 8 · C-08 | [Comprobar servicios externos opcionales](tasks.md#fase-8) | 7,2 | 1,9 | 1,38 | 371 |

La evaluación estima 116,4 h humanas, 51,6 h IA y 37,0 M de tokens. Los importes por fase suman 6.114 € antes del coste de proceso. Los costes son previsiones. Véase el [plan de pruebas](test-plan.md).
