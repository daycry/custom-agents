---
retro: kwipu-metadata
fecha: 2026-12-07
---

# Retro — kwipu-metadata (title y tags aprobados en la exportación CA-17)

Retro escrita a posteriori en plugin-audit-2 T-36. **Causas derivadas del ledger; sin entrevista (objetivo del usuario, 2026-12-07).** Fuentes: [tasks.md](tasks.md), el PR #24 (`bf069a8`, release v3.0.1) y la retirada posterior del backend en plugin-audit-2 T-08.

| Magnitud | Estimado | Real | Desviación |
|---|---|---|---|
| Horas humanas | Sin presupuesto (corrección pedida por el usuario) | No registradas | No calculable |
| Horas IA | Sin presupuesto | No medidas (sin `generacion:` ni marcadores del meter) | No calculable |
| Tokens y coste | Sin estimación | No medidos | No calculable |
| Tokens/hora | — | Sin medida independiente | No calibra |

## Qué pasó (del ledger)

- 1 tarea (T-01), 5 criterios cumplidos. RED observado: `KeyError title` en adaptador y sincronización, y un RED adicional de tags JSON inline que perdían comas y escapes.
- Verificación: Linux aislado 1.233 pasados / 0 fallos; cobertura de los tres ficheros cambiados 91,61 % (mínimo 90 %). La primera selección medía 85,89 % y se amplió con regresiones existentes, sin bajar el umbral.
- Windows: un fallo intermitente ajeno al diff (doctor y CLI nativa de Codex); el ledger no lo presenta como verde.
- Autorrevisión, sin revisión de dos lentes independiente.

## Causas derivadas

1. **La cobertura de la primera selección de tests no alcanzaba el gate**: hubo que ampliar la selección, no el código. Coste extra pequeño pero recurrente en correcciones de adaptadores.
2. **Dependencia de un stack externo**: dos ajustes de Kwipu (listas aplanadas, `name` de los chunks) quedaron fuera del alcance del plugin y se entregaron como petición al usuario.
3. **Vida corta del entregable**: el backend Kwipu se retiró después (plugin-audit-2 T-08, versión mayor pendiente de publicar); el código de esta corrección se recupera del historial (v3.3.0).

## Journal

Hay 3 entradas con `iniciativa: kwipu-metadata`, pero sus resúmenes y ficheros son de otras sesiones (una revisión de las ramas y la revisión de plugin-audit-2 T-40): la atribución de la iniciativa en el journal no es fiable para esta carpeta. No se usan como causa. `journal.py candidatas --iniciativa kwipu-metadata` → vacío.

## Ajuste sugerido

Antes de corregir un adaptador de un backend externo, comprobar si el backend sigue en el plan de producto; y elegir la selección de tests contra el gate de cobertura desde el principio (regresiones de recuperación y portabilidad incluidas).

## Conocimiento

Estado: sin cambios. Nada cruza el umbral de `knowledge-write.md`: el backend ya está retirado y la lección de cobertura es local a esta corrección.
