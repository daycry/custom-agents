# Contrato de informes de pruebas

Recoge un XML por partición. Conserva junto a él la revisión, versión del runtime, sistema,
comando, código de salida y momento de la ejecución. El script no ejecuta pruebas ni puede
deducir estos datos de un XML. Si el proceso acabó con error de infraestructura, consígnalo
aunque el XML declare éxitos.

```text
python -m pytest tests --junitxml=primera.xml
python -m pytest tests --lf --junitxml=repeticion.xml
```

Usa el segundo comando solo para repetir fallos de la primera pasada en el mismo entorno
y con el mismo conjunto de fuentes. En Node, cuando el ejecutor instalado ofrezca JUnit,
comprueba primero la estructura del XML. El lector admite `testsuite` y `testsuites`,
incluidas suites anidadas. Los recuentos declarados de errores, fallos, omisiones y casos
deben cuadrar con los casos presentes. Se rechazan extensiones de resultado ambiguas.

El identificador combina los nombres de suites ascendentes, `classname` y `name`.
Usa nombres estables en las repeticiones. Un caso duplicado en un informe o nuevo en un
reintento impide conciliar. Un reintento parcial conserva los casos que no contiene.
Los reintentos se aplican por orden. Una omisión nunca resuelve un fallo. Un resultado
posterior fallido reabre el caso. Si una omisión intermedia da paso a otro éxito,
se conserva el antecedente de fallo. Las cifras de los informes de origen se conservan.

Cada `--expect` especifica un identificador breve sin datos personales y un total positivo,
obtenido de la colección independiente. Usa distintas etiquetas para fragmentos de una
misma plataforma. Los totales no demuestran por sí solos que el universo sea el correcto.
La herramienta limita la entrada a 32 destinos, 64 informes UTF-8, 16 MiB por XML y 32 MiB
en conjunto, 100.000 casos por informe y 50 identificadores abiertos por destino en la
salida. Las huellas de los informes incluyen los bytes originales. Usa solo archivos
locales explícitos del trabajo analizado.


## Diagnóstico opcional

`--diagnose` añade `diagnosis` a cada destino sin cambiar el código de salida.
Declara los reintentos en orden temporal. Se cuenta cada observación de un caso en un
informe de reintento, excepto las omisiones. Los casos ausentes conservan su estado.
No vuelvas a pasar el mismo informe para representar otra ejecución.

| Acción por orden de prioridad | Interpretación |
|---|---|
| `inspect_regression` | `regressions` cuenta casos distintos que volvieron a fallar después de pasar, incluso si se recuperaron. |
| `stop_retrying` | `exhausted` cuenta casos abiertos con al menos dos reintentos efectivos. Detén esos reintentos también cuando se priorice una regresión. |
| `change_hypothesis` | `repeated` cuenta casos cuyas últimas dos observaciones efectivas coinciden en fallo o error. La causa puede ser distinta. |
| `isolate_failure` | Aísla un fallo pendiente y busca una comprobación que distinga dos explicaciones. |
| `complete_evidence` | Revisa la colección esperada, las omisiones y las particiones ausentes. |
| `verify_recovery` | Explica la recuperación y comprueba el alcance original. |
| `done` | La matriz de ese destino está completa y verde. |

Los recuentos se pueden solapar. Cada destino conserva su propio historial.
La herramienta nunca ejecuta pruebas ni cambia las condiciones de aprobación.


## Siguiente comprobación por caso

```text
python scripts/suite_evidence.py --expect win=3 --report win=base.xml --retry win=segunda.xml --diagnose --next
```

`--next` agrega `next_steps` sin modificar las decisiones globales ni ejecutar acciones.
`coverage_delta` resta la cantidad esperada a la observada en el informe inicial. Un valor
negativo indica casos ausentes y uno positivo indica que la colección supera lo previsto.
`total` cuenta casos que requieren atención. `cases` muestra hasta diez y `omitted` cuenta
los que quedan fuera de la muestra. Si hay casos sin identificar por falta de informe, la
diferencia se refleja solo en la cobertura.

Cada entrada incluye el identificador abreviado, el estado conciliado, la acción, el patrón,
los reintentos efectivos y el margen hasta el límite de dos. El margen indica el límite,
sin autorizar ejecuciones. `recent` conserva como máximo tres resultados efectivos, incluido
el inicial cuando corresponde. La omisión cuenta para la cobertura y no sustituye un
resultado previo en la secuencia de observaciones efectivas.

| Patrón | Pregunta que orienta la siguiente comprobación |
|---|---|
| `oscillation` | Al volver al primer estado tras otro distinto, ¿qué condición vuelve a coincidir? |
| `repeated` | ¿Qué hipótesis alternativa se puede descartar con una prueba diferente? |
| `changed` | ¿Qué varió entre los dos últimos resultados? |
| `insufficient` | ¿Falta evidencia del caso o solo se ha observado una vez? |

Primero aparecen los casos abiertos con el presupuesto agotado. Después se priorizan
regresiones, repeticiones, otros fallos, omisiones y recuperaciones. Los empates se ordenan
por identificador. Una regresión mantiene su prioridad aunque el último resultado sea
correcto. Una secuencia éxito, omisión y fallo sigue contando como regresión.
El diagnóstico por destino puede pedir investigar una regresión al mismo tiempo que un
caso concreto exige dejar de repetirlo. La investigación puede continuar con los informes
ya disponibles.
