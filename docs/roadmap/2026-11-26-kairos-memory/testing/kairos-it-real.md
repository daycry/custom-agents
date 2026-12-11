# CA-20 — Evidencia de integración

## Resultado final (2026-12-11): `--fase todo` en verde contra Kairos real

La sesión Kairos ejecutó `python tests/integration/kairos-it.py --fase todo` con el plugin en el commit `223c85f` contra la pila aislada `kairos-ca20` (Kairos `06dca6e`, `main`; embeddings simulados; worker en marcha con `KAIROS_IT_WORKER=1`; `capture_mode: summary`; `KAIROS_IT_URL=http://127.0.0.1:18742`). Nonce `fdebee28fa96407d89230b534b11499e`. Última línea:

`kairos-it: OK 14 comprobaciones`

Lectura, publicación idempotente con conciliación y lápida documental, captura episódica con recibo y trabajos completos, y la lápida episódica, verificadas en real. La pila se bajó después y las claves de prueba se borraron.

Causa de los fallos episódicos anteriores, encontrada con `KAIROS_IT_DEBUG=1`: la captura siempre funcionó (recibo `accepted` y trabajos completos); lo que fallaba era la lápida de limpieza del arnés, que no llevaba `content`, obligatorio en todo evento del contrato (también en `delete`). El servidor la rechazaba con `tool_error` y el arnés esperaba un recibo que no podía llegar. Corregido en `223c85f`: la lápida lleva `content` y un rechazo de la herramienta falla al momento.

### Pendiente manual del guion (lado del consumidor)

| Prueba | Estado |
| --- | --- |
| Instalar desde cada cliente (Claude Code, Codex, OpenCode) contra la pila real | pendiente; solo verificado con el instalador en local |
| Denegación cruzada con una segunda clave sobre otro proyecto (`ca20-b`) | pendiente en real; verificado con el servidor falso |
| Respuesta perdida (reintento idempotente tras corte) | pendiente en real; verificado con el servidor falso |
| Captura desactivada por el admin | pendiente en real; verificado con el servidor falso |

La sesión Kairos puede volver a levantar la pila para estas pruebas cuando se pidan.

## Historial: estado intermedio del 2026-12-11

La sesión Kairos ejecutó las fases por separado en la pila aislada `kairos-ca20` con Kairos `06dca6e`. La versión declarada del plugin era `4.0.0`.

| Fase | Resultado real |
| --- | --- |
| `--fase lectura` | `kairos-it: OK 5 comprobaciones` |
| `--fase publicacion` | `kairos-it: OK 5 comprobaciones` |
| `--fase episodica` | `kairos-it: FALLO estado episódico: el evento de prueba no dejó recibo`. Pendiente de repetir. |

Para el nonce `e94200d1…`, el `event_id` calculado por el arnés coincidía con el del servidor (`0f86f43d…`). Kairos aceptó el evento con HTTP 202. La primera consulta de `event_status` devolvió `found: false` y el arnés abortó antes de que apareciera el recibo. El arnés corregido sondea hasta 8 s tras el envío y aplica la espera también al verificar la limpieza. Quedan pendientes la repetición real de la fase episódica y la ejecución real de `--fase todo`. T-24 sigue `en-revision`.

## Verificado en real en T-16

La fase de lectura se ejecutó en `kairos-acc-a` con Kairos `4417ef8` y el plugin `4.0.0` en el commit `7d20963`. La consulta funcionó con el proyecto de prueba vacío y la capa semántica apagada (`no_vectors`). La última línea de aquella ejecución de lectura fue `kairos-it: OK 5 comprobaciones`. La revisión de la Fase 6, intento 3, recoge el resultado de T-16/G4. [Historial de ejecución](../execution-history.md).

## Solo servidor falso en T-24

Se comprobó la secuencia completa con credenciales ficticias y la suma de las tres fases. En una ruta alternativa de principio a fin, la última línea fue `kairos-it: OK 12 comprobaciones`. Se observaron la consulta, la publicación idempotente en versión 1, la conciliación documental, la lápida en versión 2 y los recibos de captura y limpieza episódica. También se verificaron el rechazo de la captura sin permiso y la espera condicionada al worker. La evidencia de T-20 para captura y limpieza también procede del falso. [Historial de ejecución](../execution-history.md).

## Requisitos para la ejecución pendiente

| Requisito | Estado |
| --- | --- |
| Pila aislada y endpoint local | Transporte verificado en `kairos-ca20` durante las tres fases. La ruta prevista por el proxy es `/mcp/`. |
| Política por admin y permisos de las claves y de sus dueños | El evento aceptado acredita que la captura estaba habilitada y que la clave tenía permiso efectivo. Pendiente probar la denegación con la política desactivada o sin permiso en la pila real. |
| Worker en marcha | La fase de publicación comprobó los trabajos documentales. Pendiente confirmar la finalización de los trabajos episódicos. |
| Nonce y limpieza con lápidas | La fase de publicación confirmó la lápida documental. Pendiente adjuntar los IDs documentales y confirmar la lápida episódica en la repetición. |

Completa los pasos del [guion de CA-20](ca-20-guion.md) y registra la última línea de `--fase todo`, el commit desplegado de Kairos y la versión del plugin ejecutada. Las referencias de configuración del proxy proceden del checkout Kairos `e0c94d730500a30f2935abae2e3649f8c2217860`.

En ese checkout, `location /mcp` conserva la URI y la envía a `http://memory-mcp:8791`, con el encabezado `Host` y la cookie vacía (repo knowledge-graphs, `web/nginx.conf:73-79`). `location /v1/` la envía a `http://memory-api:8790`, con `Host` y `X-Forwarded-For` (repo knowledge-graphs, `web/nginx.conf:63-69`).
