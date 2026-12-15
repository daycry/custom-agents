# Contexto por fichero en Astra 6.3 · 15 de diciembre de 2026

**Decisión**. Mantener el hook experimental, desactivado por defecto y sin activación persistente en este repositorio. Solo se cumple el límite de consumo. En ninguno de los seis casos bajan los defectos y el p95 supera el segundo. La ausencia de fallos en el control impide estimar cuánto ayudaría en tareas difíciles.

Se siguió el [protocolo previo](decision.md) con 24 sesiones efímeras de `gpt-6.3-astra` y una propuesta por sesión. La tabla muestra los tokens del ejecutor en las repeticiones 1 y 2 y los defectos totales por brazo. Se alternó qué brazo se ejecutaba primero.

| Caso | Sin contexto | Con contexto | Defectos sin / con |
|---|---:|---:|---:|
| activity | 25487 / 25522 | 25486 / 25483 | 0 / 0 |
| brief | 25426 / 25424 | 25511 / 25504 | 0 / 0 |
| cleanup | 25477 / 25465 | 25479 / 25492 | 0 / 0 |
| lock | 25413 / 25411 | 25448 / 25442 | 0 / 0 |
| options | 25429 / 25474 | 25518 / 25518 | 0 / 0 |
| signal | 25487 / 25455 | 25501 / 25475 | 0 / 0 |
| **Total** | **305470** | **305857** | **0 / 0** |

12 de 12 propuestas válidas en cada brazo, 0 errores de infraestructura, 0 descartes, 0 reintentos. Diferencia de 387 tokens (+0,127 %) sobre el control. Consumo agregado de 611327 tokens. Importe en euros no medido.

El controlador añadió a la tarea el texto producido por la selección y reserva del hook. Los dos brazos excluyeron el brief y el arranque enriquecido. Los checks deterministas evaluaron expresiones, sin probar la entrega nativa automática en una sesión larga. La revisión de Git del [manifiesto](resultados/manifest.json) identifica la base de trabajo. El controlador y las correcciones se incorporan después de esa revisión. Cada XML registra el veredicto del check, sin guardar mensajes privados.

## Latencia del lanzador

[Medidas](../bench-file-context.json) independientes del consumo, en milisegundos. Diez repeticiones tras un calentamiento, Windows y repositorio en OneDrive bajo carga. La dispersión y el arranque de procesos limitan la extrapolación a otros equipos.

| Entorno | Apagado mediana / p95 | Encendido mediana / p95 |
|---|---:|---:|
| Claude Code | 2559 / 3469 | 4589 / 6615 |
| Codex | 3050 / 3635 | 3593 / 4787 |
| OpenCode (sin canal, sin inyección) | 1643 / 2048 | 1331 / 1703 |

Las fases 1 a 6 acumulan 11 intentos de revisión con 1 hallazgo crítico y 13 importantes, todos con último intento limpio según el registro. Son antecedentes descriptivos. Falta una serie longitudinal con el hook activo y tareas comparables. Antes de otro piloto conviene reducir el coste de arranque y elegir casos en los que el control tenga margen de mejora.

Para recalcular los resultados guardados sin abrir sesiones, desde la raíz del proyecto se ejecuta

```sh
python skills/outcome-evals/scripts/pilot_extract.py docs/roadmap/2026-12-09-memoria-visible/tasks.md --manifest docs/roadmap/2026-12-09-memoria-visible/testing/ab/resultados/manifest.json
```
