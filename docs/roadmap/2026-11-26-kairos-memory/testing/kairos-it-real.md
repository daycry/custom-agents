# CA-20 — Evidencia de integración

## Estado al 2026-12-11

**Ejecución real de `--fase todo` pendiente.** `docker ps` devolvió cero contenedores en ejecución. La comprobación de escucha local tampoco encontró los puertos de la pila documentada ni los del ensayo aislado previo. La carpeta privada del ensayo anterior ya no estaba disponible y la sesión carecía de las variables de las dos claves de prueba. T-24 queda `en-revision`.

## Verificado en real en T-16

La fase de lectura se ejecutó en `kairos-acc-a` con Kairos `4417ef8` y el plugin `4.0.0` en el commit `7d20963`. La consulta funcionó con el proyecto de prueba vacío y la capa semántica apagada (`no_vectors`). La última línea de aquella ejecución de lectura fue `kairos-it: OK 5 comprobaciones`. La revisión de la Fase 6, intento 3, recoge el resultado de T-16/G4. [Historial de ejecución](../execution-history.md).

## Solo servidor falso en T-24

Se comprobó la secuencia completa con credenciales ficticias y la suma de las tres fases. En una ruta alternativa de principio a fin, la última línea fue `kairos-it: OK 12 comprobaciones`. Se observaron la consulta, la publicación idempotente en versión 1, la conciliación documental, la lápida en versión 2 y los recibos de captura y limpieza episódica. También se verificaron el rechazo de la captura sin permiso y la espera condicionada al worker. La evidencia de T-20 para captura y limpieza también procede del falso. [Historial de ejecución](../execution-history.md).

## Requisitos para la ejecución pendiente

| Requisito | Estado |
| --- | --- |
| Pila aislada y endpoint local | Pila ausente. La ruta prevista por el proxy es `/mcp/`. Pendiente confirmar la ruta efectiva del próximo despliegue. |
| Política por admin y permisos de las claves y de sus dueños | Pendiente comprobar en la pila. El falso cubrió captura desactivada y falta de permiso. |
| Worker en marcha | Pendiente confirmar y esperar a que terminen los trabajos reales. El falso cubrió la espera con `KAIROS_IT_WORKER=1`. |
| Nonce y limpieza con lápidas | Verificados con el servidor falso. Pendiente adjuntar nonce, IDs y estados de retirada de una ejecución real. |

Completa los pasos del [guion de CA-20](ca-20-guion.md) y registra la última línea de `--fase todo`, el commit desplegado de Kairos y la versión del plugin ejecutada. El checkout inspeccionado para este informe fue Kairos `e0c94d730500a30f2935abae2e3649f8c2217860` y el manifiesto local del plugin declara `4.0.0`.

En ese checkout, `location /mcp` conserva la URI y la envía a `http://memory-mcp:8791`, con el encabezado `Host` y la cookie vacía (repo knowledge-graphs, `web/nginx.conf:73-79`). `location /v1/` la envía a `http://memory-api:8790`, con `Host` y `X-Forwarded-For` (repo knowledge-graphs, `web/nginx.conf:63-69`).
