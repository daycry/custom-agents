# Revisión del sistema y ampliación del catálogo · 15 de diciembre de 2026

## Alcance y decisión

Se contrastaron los registros de tareas de memoria visible y adaptadores con la revisión de consola, la integración de Kairos y las decisiones técnicas. El inventario inicial contenía 10 agentes, 31 skills y 14 comandos. La lectura de responsabilidades y dependencias abarcó 53 piezas iniciales. La comprobación de estructura abarca el catálogo entero. No equivale a ejecutar cada agente contra un modelo ni a validar servicios de terceros.

El problema repetido durante la ejecución de T-48 fue explicar resultados distintos entre Windows y Linux. Una segunda selección puede aprobar aunque deje sin comprobar una partición. La ampliación separa el recuento mecánico de la interpretación del incidente.

| Evidencia | Decisión aplicada | Cómo comprobarla |
|---|---|---|
| Los reintentos parciales se solapan y el número de éxitos no se puede sumar. | El [lector JUnit](../../../../skills/suite-evidence/scripts/suite_evidence.py) compara identificadores por destino y conserva las huellas de las entradas. | [Pruebas de conciliación](../../../../tests/test_suite_evidence.py) y [resultado de la matriz real](suite-evidence.json). |
| El alcance de QA incluye el veredicto E2E y la cobertura ya tiene dueño. | [ci-triage](../../../agents/ci-triage.md) entrega una ficha de incidencia y una reproducción mínima. Mantiene el código y el registro de tareas intactos. | Roles y dependencias en los tres formatos. La ficha distingue fallo confirmado, entorno confirmado y causa abierta. |
| La información de un ejecutor puede estar incompleta aunque todos los casos recibidos pasen. | [suite-evidence](../../../../skills/suite-evidence/SKILL.md) exige totales independientes. Su referencia explica límites, formatos y reintentos. | Un destino ausente, una omisión o una recuperación bloquean la salida 0. Un XML contradictorio da salida 2. |
| Un reintento omitido podía ocultar la recuperación tras un fallo. | Se conserva el historial por destino y caso, incluso con una omisión intermedia. | La regresión pasó de devolver 0 a informar de la recuperación con salida 1. |
| La exportación sustituía incluso los archivos idénticos y recorría repetidamente los directorios padre. | Se cotejan los bytes ya leídos. Se conserva la validación del árbol y se vuelve a comprobar la identidad antes de omitir la escritura. | Dos sustituciones innecesarias en la prueba inicial, cero tras el cambio y una al editar un destino. En el repositorio se escribieron 20 de 86 archivos en 12,56 s. Los 86 pasaron la comprobación. |
| El panel reconstruía conjuntos y repetía escrituras durante las transiciones de actividad. | Se indexan los planes activos una vez y se evita actualizar el archivo de exclusiones cuando ya está al día. | [Regresiones de transiciones](../../../../tests/test_plugin_panel_transitions.py). |
| Inicio repetía lecturas y esperaba una ronda completa tras cada respuesta. | Se escalonan las consultas y se reutilizan los módulos del lector de cartera. Los datos se vuelven a leer. | [Intervalos, muestras y límites de la comparación](p01.md). |

## Decisiones de arquitectura aplicadas

- ADR-008 y ADR-011. La guía de uso es corta y deriva los detalles al contrato. La investigación de CI tiene una salida propia. El agente de implementación corrige, QA valida y el diagnóstico no cambia su veredicto.
- ADR-014 y ADR-015. La pieza se distribuye con el perfil básico. La ruta de pruebas solo la selecciona para los roles adecuados. El agente se incluye en las exportaciones sin fijar el modelo del consumidor.
- ADR-016. Las copias para Codex y OpenCode salen del exportador. El contrato de OpenCode comprueba el rol y sus campos, y el ensayo de empaquetado ejecuta el lector desde el paquete extraído.
- ADR-018 y ADR-022. El informe local no crea entradas de conocimiento ni transmite los XML. Se preserva el alcance de cada prueba y se enlaza la evidencia desde el registro. Los conectores de memoria opcionales se comprueban por separado.

## Comprobaciones y límites

El panel cuenta 11 agentes, 32 skills, 14 comandos, 9 herramientas declaradas y 29 registros de hooks. Las 9 herramientas son nombres del campo de permisos de los agentes. El nuevo lector se distribuye como script de la skill. El inventario no registró avisos. El índice de arranque ocupa 3.381 caracteres en 45 líneas e incluye el agente. La lista compacta resume skills opcionales. Se puede llegar al lector desde el agente y desde el enrutador con el área de pruebas.

La validación de evaluaciones comprobó 235 casos de 57 piezas. El linter informó de 16 avisos y cero errores. La comprobación de versión conserva 4.1.0 y las notas nuevas quedan pendientes de publicación. La verificación de piezas locales del proyecto no encontró conflictos ni huérfanos. El trabajo no inicia sesiones adicionales de pago ni publica paquetes.

La [matriz de ejemplo real](suite-evidence.json) procede exclusivamente de las 16 pruebas del conciliador en cada plataforma. Se generaron dos JUnit con pytest y se procesaron juntos. Las suites históricas de T-48 produjeron registros de texto. Sus resultados y reintentos se documentan aparte para no presentar este ejemplo como la certificación de toda la aplicación.
