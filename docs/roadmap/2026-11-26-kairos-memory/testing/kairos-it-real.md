# CA-20 — Evidencia de integración

## Resultado final (2026-12-11): `--fase todo` en verde contra Kairos real

La sesión Kairos ejecutó `python tests/integration/kairos-it.py --fase todo` con el plugin `4.0.0` en el commit `223c85f` contra la pila aislada `kairos-ca20` (Kairos `06dca6e`, `main`; embeddings simulados; worker en marcha con `KAIROS_IT_WORKER=1`; `capture_mode: summary`; `KAIROS_IT_URL=http://127.0.0.1:18742`). Nonce `fdebee28fa96407d89230b534b11499e`. Última línea:

`kairos-it: OK 14 comprobaciones`

Lectura, publicación idempotente con conciliación y lápida documental, captura episódica con recibo y trabajos completos, y la lápida episódica, verificadas en real. La pila se bajó después y las claves de prueba se borraron.

Causa de los fallos episódicos anteriores, encontrada con `KAIROS_IT_DEBUG=1`: la captura siempre funcionó (recibo `accepted` y trabajos completos); lo que fallaba era la lápida de limpieza del arnés, que no llevaba `content`, obligatorio en todo evento del contrato (también en `delete`). El servidor la rechazaba con `tool_error` y el arnés esperaba un recibo que no podía llegar. Corregido en `223c85f`: la lápida lleva `content` y un rechazo de la herramienta falla al momento.

### Pendiente manual del guion (lado del consumidor)

| Prueba | Estado |
| --- | --- |
| Instalar en un proyecto temporal por cliente y comprobar `tools/list` y una consulta desde Claude Code, Codex y OpenCode 1 y 2 | Pendiente por cliente. T-16 verificó el transporte y la lectura del plugin en real. |
| Listar proyectos permitidos y comprobar la denegación cruzada con una segunda clave autorizada solo para otro proyecto (`ca20-b`) | Solo servidor falso para el alcance y la denegación. |
| Consultar una fuente real con `search`, ampliarla con `details` y comprobar proyecto, fuente y referencia en `context` | Solo servidor falso para la consulta con aciertos. T-16 verificó la consulta con un proyecto vacío. |
| Capturar un `learning` autorizado, esperar sus trabajos y recuperarlo tras reconectar | Pendiente el `learning`. El OK 14 verificó el resumen `summary`, su recibo y sus trabajos. |
| Interrumpir la respuesta, conciliar mediante estado y, si procede, reenviar el mismo sobre sin duplicar identidad ni versión | Solo servidor falso para el corte y el reintento exacto. |
| Publicar etiquetas con comas, comillas y acentos, comparar versión y SHA-256 del contenido redactado, y comprobar persistencia y detalle tras reconectar | Solo servidor falso para el contrato de etiquetas y hash. Pendiente comprobar persistencia y detalle en real. |
| Editar a versión 2 con el mismo UUID y un hash nuevo, conciliar el manifiesto con cursores y retirar en versión 3, comprobando la ausencia en la búsqueda vigente | Pendiente el ciclo manual. El OK 14 verificó la conciliación y la lápida documental de versión 2. |
| Excluir candidatos pendientes, verificar que el marcador sintético de secreto no llega al envío ni a la proyección, y comprobar que desactivar la captura deja el resumen en local | Solo servidor falso para la exclusión, la redacción y el bloqueo de captura. |

CA-15 (tasa, cuota y reintentos), CA-19 (redacción ampliada) y CA-23 (clasificación de errores) quedan **solo servidor falso** hasta que haya una pila con el hito B para contrastarlos. [Guion de CA-20](ca-20-guion.md).

## Historial: estado intermedio del 2026-12-11

La sesión Kairos ejecutó las fases por separado en la pila aislada `kairos-ca20` con Kairos `06dca6e`. La versión declarada del plugin era `4.0.0`.

| Fase | Resultado real |
| --- | --- |
| `--fase lectura` | `kairos-it: OK 5 comprobaciones` |
| `--fase publicacion` | `kairos-it: OK 5 comprobaciones` |
| `--fase episodica` | `kairos-it: FALLO estado episódico: el evento de prueba no dejó recibo`. Pendiente de repetir. |

Para el nonce `e94200d1…`, el `event_id` calculado por el arnés coincidía con el del servidor (`0f86f43d…`). Kairos aceptó el evento con HTTP 202. La primera consulta de `event_status` devolvió `found: false` y el arnés abortó antes de que apareciera el recibo. El arnés corregido espera hasta 8 s cuando se confirma el envío y aplica la espera también al verificar la limpieza. La ejecución posterior de `--fase todo` confirmó la fase episódica en real.

## Verificado en real en T-16

La fase de lectura se ejecutó en `kairos-acc-a` con Kairos `4417ef8` y el plugin `4.0.0` en el commit `7d20963`. La consulta funcionó con el proyecto de prueba vacío y la capa semántica apagada (`no_vectors`). La última línea de aquella ejecución de lectura fue `kairos-it: OK 5 comprobaciones`. La revisión de la Fase 6, intento 3, recoge el resultado de T-16/G4. [Historial de ejecución](../execution-history.md).

## Solo servidor falso en T-24

Se comprobó la secuencia completa con credenciales ficticias y la suma de las tres fases. En una ruta alternativa de principio a fin, la última línea fue `kairos-it: OK 12 comprobaciones`. Se observaron la consulta, la publicación idempotente en versión 1, la conciliación documental, la lápida en versión 2 y los recibos de captura y limpieza episódica. También se verificaron el rechazo de la captura sin permiso y la espera condicionada al worker. La evidencia de T-20 para captura y limpieza también procede del falso. [Historial de ejecución](../execution-history.md).

## Requisitos comprobados en la ejecución del OK 14

| Requisito | Estado |
| --- | --- |
| Pila aislada y endpoint local | Transporte verificado en `kairos-ca20` durante las tres fases mediante la ruta `/mcp/` del proxy. |
| Política por admin y permisos de las claves y de sus dueños | `capture_mode: summary` y permisos efectivos verificados con la lectura, la publicación y el recibo de captura. Las pruebas de denegación figuran entre los pendientes manuales. |
| Worker en marcha | Trabajos documentales y episódicos completados con `KAIROS_IT_WORKER=1`. |
| Nonce y limpieza con lápidas | Ejecución identificada por nonce, con la lápida documental en versión 2 y el recibo de la lápida episódica. Para completar la evidencia manual quedan por adjuntar los IDs de prueba y comprobar la ausencia de elementos vigentes en la recuperación. |

Las referencias de configuración del proxy del guion proceden del checkout Kairos `e0c94d730500a30f2935abae2e3649f8c2217860`.

En ese checkout, `location /mcp` conserva la URI y la envía a `http://memory-mcp:8791`, con el encabezado `Host` y la cookie vacía (repo knowledge-graphs, `web/nginx.conf:73-79`). `location /v1/` la envía a `http://memory-api:8790`, con `Host` y `X-Forwarded-For` (repo knowledge-graphs, `web/nginx.conf:63-69`).
