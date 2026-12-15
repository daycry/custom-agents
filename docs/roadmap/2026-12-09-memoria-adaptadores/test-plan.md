# Plan de pruebas de adaptadores

Cada fase se valida con servicios falsos locales y el reloj controlado. Las pruebas de extremo a extremo con servicios reales requieren destinos proporcionados por el operador.

### E2E-01 — Validar la configuración y leer el worker

- **Cubre tareas**: T-01
- **Criterios**: CA-04, CA-13, CA-14, CA-15, CA-26
- **Comprobación**: Validar sin red el proyecto, la sugerencia de puerto, la URL y el fichero privado. Sondear capacidades en un plazo común. Restringir la consulta al proyecto, filtrar observaciones ajenas y recomponer por ID en lotes de hasta 100. Dividir el lote si la respuesta supera 2 MiB.
- **Comando**: `python -m pytest -q skills/knowledge-services/scripts -k "claude_mem or nucleo_sin_backend_concreto"`

### E2E-02 — Publicar y revocar entradas aprobadas

- **Cubre tareas**: T-02
- **Criterios**: CA-06, CA-07, CA-08, CA-11, CA-12, CA-26, CA-27, CA-28, CA-29
- **Comprobación**: Validar la huella y el destino antes del envío. Guardar primero la versión nueva, persistir la revocación y comprobar que el ID anterior es propio y distinto. Reanudar tras caída, probar exclusión y límites. Comprobar el mapa remoto sin volver a publicar.
- **Comando**: `python -m pytest -q skills/knowledge-services/scripts -k "claude_mem or nucleo_sin_backend_concreto"`

### E2E-03 — Validar el destino de exportación y vincular el snapshot

- **Cubre tareas**: T-03
- **Criterios**: CA-05, CA-18, CA-19
- **Comprobación**: Validar export_dir sin modificarlo. Verificar todos los vínculos del snapshot y los hashes del manifiesto antes de consultar. Con una fuente ajena, degradar a local. Distinguir los fallos del bridge, índice, permiso de escritura y lectura.
- **Comando**: `python -m pytest -q skills/knowledge-services/scripts -k "kwipu or nucleo_sin_backend_concreto"`

### E2E-04 — Exportar con manifiesto y recuperación

- **Cubre tareas**: T-04
- **Criterios**: CA-12, CA-16, CA-17
- **Comprobación**: Usar el formato de v3.3.0 con redacción previa, diario y manifiesto propios. Conservar ficheros ajenos y reanudar interrupciones. Registrar pendiente mientras falte el índice. No disparar la reindexación del servicio.
- **Comando**: `python -m pytest -q skills/knowledge-services/scripts -k "kwipu or nucleo_sin_backend_concreto"`

### E2E-05 — Validar coexistencia, errores y arneses

- **Cubre tareas**: T-05
- **Criterios**: CA-01, CA-02, CA-03, CA-20, CA-21, CA-22, CA-25
- **Comprobación**: Ejecutar pruebas con ambos servicios falsos y Kairos, categorías disjuntas, respuestas mal formadas y fallos temporales. Comprobar los límites de red local, la independencia del núcleo y la omisión de pruebas reales cuando no se configuren.
- **Comando**: `python -m pytest -q skills/knowledge-services/scripts tests/test_retired_backends_absent.py tests/test_hook_network_egress.py`

### E2E-06 — Actualizar documentación, compatibilidad y distribución

- **Cubre tareas**: T-06
- **Criterios**: CA-23, CA-24
- **Comprobación**: Publicar las instrucciones de configuración y diagnóstico en ambos idiomas. Validar que la retirada histórica solo se reabre dentro del adaptador autorizado. Verificar interop y ausencia de datos locales.
- **Comando**: `python -m pytest -q skills/knowledge-services/scripts tests/test_retired_backends_absent.py tests/test_hook_network_egress.py`

### E2E-07 — Emitir hitos con autorización explícita

- **Cubre tareas**: T-07
- **Criterios**: CA-09, CA-10, CA-12
- **Comprobación**: Excluir el resumen de sesión. Con hitos activos, separar cada cierre, veredicto y retro por ocurrencia. Comprobar la reapertura, los duplicados y la redacción antes de guardar.
- **Comando**: `python -m pytest -q skills/knowledge-services/scripts -k "claude_mem or nucleo_sin_backend_concreto"`

### E2E-08 — Comprobar servicios externos opcionales

- **Cubre tareas**: T-08
- **Criterios**: CA-25
- **Comprobación**: Ejecutar cada arnés con opt-in y un proyecto de prueba aislado cuando su servicio esté disponible. Identificar versión, comprobaciones y evidencia depurada. Registrar las omisiones por separado.
- **Comando**: `python -m pytest -q skills/knowledge-services/scripts tests/test_retired_backends_absent.py tests/test_hook_network_egress.py`
