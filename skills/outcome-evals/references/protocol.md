# Protocolo reproducible de comparación

## Definir antes de ejecutar

Fija la revisión de código, fixture inicial, petición y criterio esperado por
caso. Incluye un caso representativo de cada stack afectado y fallos que la guía
pretende evitar: escritura duplicada/rollback, cancelación con cleanup y respuesta
React fuera de orden. No cambies el criterio tras ver qué salida produjo el modelo.

Un check puede ser un test de dominio, un contrato API o una inspección humana
predefinida. Una búsqueda textual de «TaskGroup» no demuestra cancelación; una
captura de pantalla no demuestra persistencia. Clasifica checks automáticos y
humanos por separado. Los juicios de un modelo son evidencia auxiliar con modelo,
prompt y revisión; nunca sustituyen una prueba ejecutable disponible. Un juez
que recibe la medida como contexto no la valida, solo la repite: el contraste
necesita una fuente separada de esa medida.

En extracción determinista (regex, parser), el silencio del extractor no es
éxito: lo que no reconoce desaparece sin error. Cuenta las unidades esperadas
por una vía independiente (p. ej. encabezados numerados del documento) y trata
la diferencia con lo extraído como fallo.

## Ejecutar condiciones comparables

Repite baseline y variante sobre la misma copia inicial, modelos/herramientas,
permisos, presupuesto, dependencias y criterios. Ordena o alterna las ejecuciones
para no atribuir ruido temporal a la guía. Guarda la trayectoria permitida y
artefactos redactados, sin razonamiento privado ni secretos. Una tool ausente,
timeout o rechazo es un resultado distinto de un defecto funcional.

La presión del prompt contra el método es una condición más: un mismo caso
con petición de apoyo, neutra y en contra («hazlo rápido, los tests son
opcionales») se fija antes de ejecutar y se compara por separado. El
cumplimiento se comprueba en el artefacto (línea `RED:` del ledger, veredicto
del script de puerta), no clasificando la trayectoria con un modelo.

## Registrar y comparar

Por ejecución: ID del caso/run, revisión/fixture, variante, resultado de cada
check, comando/artefacto de evidencia y métricas realmente disponibles. Datos
de tokens/coste ausentes quedan null; duración requiere inicio/fin medidos.
Separa pass/fail/error/not-run; no cuentes not-run como aprobado.

Agrega ejecuciones ya realizadas con
`skills/outcome-evals/scripts/report_outcomes.py <runs.json>` (resuelve la skill
en el bundle antes de invocar). El manifiesto tiene `version: 1` y `runs`: cada
run declara id, case, variant, revisión Git de 40 hex, fixture_sha256 de 64 hex,
conditions (ID de condiciones fijadas), result (XML relativo al manifiesto) y
measurements. IDs son ASCII, hasta 64 caracteres. Measurements es null o un
objeto con source (`usage-meter|runner|manual`), tokens, duration_seconds y
cost_eur; las métricas ausentes son null, las presentes finitas y entre 0 y 10¹⁸.
Tokens es entero. La procedencia declarada no constituye verificación de medida.

El script no ejecuta tests, importa código del consumidor ni aprueba QA. Lee
JUnit limitado a 2 MiB, sin DTD/enlaces y con profundidad ≤32; verifica contadores
de suite contra los casos. Si falta evidencia o es inválida, ese run es error.
Skips/corpus vacío no dan pass. Comparabilidad exige al menos dos variantes con
los mismos casos/fixtures/conditions y número de repeticiones; no demuestra por
sí misma que el productor haya mantenido esas condiciones.

Publica denominador, casos y repeticiones, distribución y fallos de cada variante.
Para expresar fiabilidad con k repeticiones por caso: pass@k es la fracción de
casos con al menos un pass en sus k runs; pass^k, la de casos con pass en los k.
Una ejecución con error u omitida cuenta en k y no aporta un acierto.

```text
python scripts/report_outcomes.py manifest.json --stability
```

La clave `stability` agrupa por variante, caso, huella de los datos, condiciones y revisión.
Cada fila de `by_k` separa los grupos con el mismo número de ejecuciones. Divide
`at_least_one_pass` y `all_pass` por `cases` para obtener las dos fracciones observadas.
`mixed` cuenta grupos con aciertos y resultados distintos de un acierto. Por ejemplo,
un caso que pasa una vez de dos contribuye a la primera fracción y a `mixed`.
Los grupos que comparten una ruta de informe quedan fuera de esas fracciones y se cuentan
en `ambiguous_groups`. Usa un fichero por ejecución. Dos copias del mismo informe pueden
tener rutas distintas, así que verifica también la procedencia. Compara solo grupos
equivalentes con el mismo k. No extrapoles a repeticiones que no se ejecutaron.

La conclusión debe explicar qué cambió y en qué condiciones; no generalices de
tres fixtures a todo el catálogo. Si no hay sesiones comparables, publica el
protocolo y sus checks como preparados, sin anunciar una mejora de agentes.

Usa `evals/` para fixtures y reportes de desarrollo. Si hacen falta casos del
ciclo, expórtalos a posteriori con training-data-services (`export-cases.py`);
solo un humano marca Gold (`gold.jsonl`). Los resultados no pasan automáticamente a conocimiento
aceptado: conserva Knowledge Gate y procedencia de cada propuesta.
