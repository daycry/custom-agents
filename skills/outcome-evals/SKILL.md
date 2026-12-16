---
name: outcome-evals
description: >
  Evaluación de resultados de tareas con corpus versionado, checks deterministas,
  ejecuciones comparables y mediciones compatibles. Separa éxito de activación.
  Úsala cuando el usuario diga "evalúa resultados", "compara dos workflows"
  o "mide si las nuevas skills mejoran las tareas".
---

# Resultados medidos del workflow

Lee [protocolo](references/protocol.md) **solo** al preparar una comparación.
Define corpus/fixtures y checks antes de ejecutar; usa herramientas del proyecto
en copias aisladas autorizadas. qa conserva el veredicto de pruebas. El checker
de activación y el inventario no miden resolución de tareas.

## Antes del veredicto

Formato: `agent-kits/shared/rationalization-table.md`.

| Excusa que el modelo se da | Por qué no vale | Qué hacer en su lugar |
|---|---|---|
| «Activó la skill» | La activación no demuestra resolver la tarea. | Compruebo el resultado contra checks del caso. |
| «El modelo dice que funciona» | Su juicio no sustituye una prueba disponible. | Ejecuto el check o registro juicio humano separado. |
| «El corpus es fácil» | Casos triviales no validan límites relevantes. | Incluyo errores, límites y negativos pertinentes. |
| «La media mejoró» | La media oculta fallos y condiciones distintas. | Publico casos, repeticiones, fallos y condiciones. |
| «No hay tokens disponibles» | Una cifra inventada no es una medición real. | Dejo la métrica ausente y registro ese límite. |
| «Todos los casos son Gold» | El plugin no tiene autoridad para aprobarlos. | Mantengo la aprobación humana del case store. |

## Salida y evidencia

Salida: informe con corpus/revisiones, resultados por caso, faltantes y límites.
No aprueba memoria, no entrena, no instala runners ni lanza sesiones que generen
coste externo sin autorización vigente. Los casos cerrados del ciclo los exporta
training-data-services a posteriori (Gold solo humano); no dupliques ese export.

| Referencia | Cuándo leerla |
|---|---|
| [Protocolo](references/protocol.md) | Corpus, comprobaciones y comparación de resultados |
| [Comparar agentes](references/agent-comparisons.md) | Solo si se enfrentan ejecuciones de agentes, workflows o runtimes: aislamiento, repeticiones y condiciones por runtime |
| [Calidad de una entrega](references/delivery-quality.md) | Solo al valorar si una respuesta, informe o explicación sirve a lo pedido (rúbrica auxiliar, no QA) |
| [Baselines de rendimiento](references/performance-baselines.md) | Solo al medir latencia, Web Vitals, build o frescura antes y después |
| [Optimización medida](references/measured-optimization.md) | Solo al probar variantes de una operación contra un baseline dentro de un presupuesto |
| `scripts/report_outcomes.py` | Agregar JUnit existente. Con `--stability`, separar los casos que pasan alguna vez de los que pasan siempre, por número real de repeticiones. |
