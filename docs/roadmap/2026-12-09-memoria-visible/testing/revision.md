# Revisión de código y decisiones · 15 de diciembre de 2026

Se integró el trabajo de memoria visible y consola con la rama que contiene la entrega de Kairos 4.1.0 y el arreglo del guardrail de worktrees. La base conjunta es `10c0bda`. El registro conjunto distingue entre pruebas automáticas, revisión y validaciones humanas.

## Hallazgos corregidos y evidencia

| Área | Hallazgo | Comprobación |
|---|---|---|
| Consulta local | Al combinar fichero y área podían reaparecer entradas sustituidas o perderse entradas heredadas de un corpus parcial. | Casos de corpus mixto en `tests/test_knowledge_approved_retrieval.py`. |
| Brief | La separación por comas rompía rutas delimitadas y había que evitar consultas por cada fichero. | Una invocación por tarea y rutas con anotaciones en `test_task_brief.py`. |
| SessionStart | Un título largo podía consumir el espacio de procedencia. | Tope y fuente en `tests/test_session_context.py`. |
| Hook opcional | Faltaba un límite compartido entre eventos concurrentes. El supervisor de Windows interpretaba mal la posición del argumento de Python. | Estado local atómico y lanzamientos de ambos clientes en `tests/test_file_context.py`. |
| Actividad | Cada título solicitado volvía a enumerar las carpetas del roadmap. | Una enumeración por sondeo, proyección bajo demanda en `tests/test_console_service.py`. |
| Kairos | La entrega documental dejaba un HTTP 422 en estado incierto. | Respuesta permanente según el contrato confirmado con Kairos. Prueba local en `test_kairos_entrega_documental.py`. |
| Consola | Faltaban comprobaciones sobre métricas, cambio entre proyectos, tabulación y objetivos de la ayuda. | Escenarios E2E-03 a E2E-05, E2E-08 y E2E-09. |

## Decisiones y límites

- ADR-016 y ADR-029 explican parte de las copias entre piezas distribuibles. Antes de integrar se examinaron 151 archivos y 65.766 líneas. La estimación de duplicación del 7,2 % es una señal de mantenimiento. Consolidar copias sin comprobar cómo se distribuyen las piezas podría romper su autonomía.
- ADR-018 mantiene Git como registro canónico. La consulta por ruta usa fuentes declaradas del corpus aprobado y vigente. El brief puede conservar memoria de área. El hook ignora entradas heredadas, candidatos y journal.
- ADR-025, ADR-028 y ADR-030 orientan la separación del núcleo y la entrega. Se conserva el contrato de Kairos. El [plan de adaptadores opcionales](../../2026-12-09-memoria-adaptadores/improvement-plan.md) es un trabajo independiente. La decisión posterior sobre adaptadores exige pruebas propias antes de incorporar cada uno.
- Se contrastaron corrección, rendimiento y conformidad. Los documentos históricos conservan las mediciones de su revisión. La [evaluación experimental](ab/informe.md) no acredita el comportamiento de instalaciones ajenas ni la fiabilidad de servicios reales.
- No se ha ejecutado una pasada humana con NVDA y Edge ni se ha probado un despliegue de Kairos. La evaluación automática de reflujo no acredita el zoom nativo. Los resultados parciales no cierran T-48.

## Comprobaciones automáticas

- Windows. La primera batería de 432 casos encontró dos errores. La segunda, de 521 casos parcialmente solapados, encontró tres. Las repeticiones de las cinco comprobaciones afectadas pasaron tras corregir el análisis de rutas y la cabecera y actualizar la referencia revisada del hook. Un fallo de plazo de SessionStart pasó al repetirlo sin ampliar el tiempo de espera. Conviene vigilarlo bajo carga.
- Linux. La primera selección dio 639 aciertos y un fallo por la cabecera duplicada. La selección posterior de 204 comprobaciones pasó en el contenedor sin red. La ejecución completa sobre la copia inicial ya desactualizada detectó errores de codificación. Se añadieron modos de arranque sin consumo de sesiones para tres scripts y se corrigió la lectura de la salida de mountvol en su prueba de Windows.
- Interfaz. Las 79 pruebas de Node pasaron en Windows y Linux. [Playwright](qa-consola.md) recoge 47 casos distintos con último resultado correcto. Las pruebas de medición por vista pasaron en Windows y se validó aparte la renovación de cartera con reloj simulado.
- El inventario de 84 exportaciones coincide. La evaluación funcional cubrió 229 casos. El linter del plugin informó de 0 errores y 16 avisos de documentación. No se suman baterías que comparten casos.
- Registro T-48 abierto. No se dispone de una pasada completa en verde de la revisión final en los dos sistemas.

## Última verificación local

La ejecución completa sobre la primera copia Linux se detuvo al 15 % tras detectar fallos y quedar desactualizada. La selección final ejecutó las comprobaciones afectadas sobre una copia nueva. Pasaron 28 pruebas de codificación, 107 de regresión y 79 de Node. Además pasaron 63 de contenido distribuido y hooks en Linux, incluido el caso de registro privado que había fallado una vez en la ejecución larga. Se conserva la incertidumbre sobre la causa de ese fallo aislado. En Windows hubo 61 aciertos y una omisión en las pruebas de contenido y copias. Las series se solapan con selecciones anteriores.

Se comprobó la presencia de los 24 archivos XML del manifiesto en el índice de Git y se revisaron las líneas añadidas en busca de referencias a las rutas locales y datos personales del entorno. El fichero de configuración local de Claude queda fuera de los cambios.

## Continuación del 15 de diciembre

Se completó T-31 con la verificación de consola en Windows y Linux. El [estudio de Inicio](p01.md) incluye las nuevas series y la comparación de contexto por fichero. La [validación de adaptadores](../../2026-12-09-memoria-adaptadores/testing/validacion.md) recoge los casos de CLI y los límites de los servicios simulados. La [matriz de T-48](suites.md) recoge las pasadas completas de las dos plataformas, las omisiones y las repeticiones. La [revisión del sistema](revision-sistema.md) enlaza las nuevas capacidades y sus pruebas.
