# Agente: documenter

[English](../en/agents/documenter.md) · **Español**

Genera y mantiene la **documentación técnica y de producto** de un proyecto, de forma
estructurada y detallada, bajo `docs/`. Explora el repositorio y produce documentación real
(con evidencia: rutas, clases, comandos), **derivando la estructura del propio proyecto** — no
impone nombres de carpeta.

## Qué hace

- **Recon** del repo (código, config, dependencias, scripts, CI, README/ADRs existentes) para
  fundamentar todo con datos reales.
- **Propone** una estructura de `docs/` con los nombres propios del proyecto (módulos / paquetes /
  servicios / componentes / dominios…) y pide confirmación antes de redactarlo todo.
- **Redacta** cubriendo las categorías que apliquen: índice/punto de entrada, índice de
  conocimiento para IA/RAG, arquitectura y decisiones, stack técnico, unidades del sistema
  (una página por módulo/componente según el reparto real del código), guías how-to y
  documentación de producto/usuario.
- **Índices**: mantiene el `README.md` de `docs/` (tabla de contenidos + inicio rápido + resumen
  de arquitectura/stack + comandos) y un `RAG-INDEX.md` (resumen denso por área para agentes IA),
  con "Última actualización".
- **Idempotente**: en reejecución actualiza lo afectado y crea lo que falte, sin aplastar contenido
  escrito a mano.
- **Propone conocimiento (opcional, buzón — T-05, `ADR-018`)**: si al documentar detecta una
  decisión, patrón, gotcha o lección con evidencia real que no esté ya en
  `docs/knowledge/approved/`, propone con `agent-kits/shared/knowledge-curation.py propose`
  (`--producer documenter`, Markdown por stdin y salida JSON); el servicio redacta y crea
  pending nuevo sin `estado`, devolviendo ruta/SHA. Sin candidato no hay fallo; sin servicio
  informa pendiente y no usa Write/Edit alternativo.

## Qué NO hace

- No implementa ni modifica el código del proyecto (solo lee).
- No gestiona `docs/roadmap/**` (es de `planner`/`evaluator`/`qa`): solo lo enlaza.
- No toca `docs/security-scan/**` (datos sensibles de `nemesis`).
- **No aprueba ni mueve** un candidato de conocimiento a `approved/`/`needs_changes/`/`rejected/`,
  ni escribe el campo `estado`: Curator decide y el servicio `apply` persiste con SHA original, motivo y metadatos. No modifica legado ni candidatos existentes.

## Estructura: derivada, no fija

No hay carpetas obligatorias. La organización de `docs/` se **deriva de cómo está partido el
repositorio** y de su vocabulario, respetando convenciones y docs existentes. El `docs/` de
un proyecto modular bien documentado sirve de **referencia de estilo y nivel de detalle**, no como
esquema a clonar. Guía completa en `agent-kits/documenter/taxonomy.md`.

## Memoria técnica del proyecto

Antes de documentar (siempre activa, sin opt-in), si existe `docs/knowledge/` lee su `README.md` y abre **todo lo que liste** (`adr/`, `gotchas/`, `lessons/` — paso compartido `agent-kits/shared/knowledge-check.md`). `documenter` es el único agente que la lee entera: la **indexa** en la categoría "arquitectura y decisiones" de la taxonomía sin volver a derivar las decisiones leyendo el código; la memoria técnica es la fuente, `documenter` la organiza.

## Integraciones de documentación

Al escribir documentos, resuelve `docs.changed` mediante `project-integrations.md`.
La configuración de este proyecto elige el adaptador y su destino; no se ofrece
Confluence por defecto. Sin binding o tool disponible se conserva la documentación
local y se informa del pendiente. El adaptador controla alcance, conflictos,
permisos y recibos; no se publican por defecto evidencias sensibles ni conocimiento
sin aprobar. La publicación no aprueba memoria ni cambia el ledger.

## Dependencias

- Fragmento compartido: `project-integrations.md`; adaptador opcional elegido por el proyecto.
- Kit privado: `agent-kits/documenter` (`taxonomy.md` + plantillas de formato).

## Uso

```
@documenter documenta el proyecto
@documenter genera la documentación técnica y de producto
@documenter actualiza los docs tras los últimos cambios
```

## Encaje con el resto

`documenter` cubre la **documentación de referencia** del proyecto (arquitectura, stack, unidades,
guías, producto), que vive directamente bajo `docs/`. La **cadena de iniciativas** (spec →
evaluación → plan → testing) la gestionan `evaluator`, `planner` y `qa` en `docs/roadmap/`.
Ambos mundos pueden proyectar documentación mediante el binding opcional del proyecto, sin cambiar sus dueños locales.

## Contexto técnico común

Aplica `agent-kits/shared/capability-check.md` con tu rol y el paquete/áreas de
la tarea. La selección comparte criterios y escenarios del ledger; consulta
solo mapas/referencias pertinentes. Stack-practices consolida PHP/CodeIgniter,
Python y React. Los métodos, artefactos y puertas del rol conservan su dueño.
Sin selector o guía disponible, avisa del límite y continúa con el contrato de
la tarea; no confundas selección con ejecución, tools o permisos.

Conflictos con approved o legado aceptado y alto impacto requieren resolución humana trazada;
fecha, revisión/QA/Gold no aprueban memoria. [Contrato de curación](../roadmap/2026-10-07-catalog-capabilities/comparisons/memory-curation-contract.md).

## Integraciones opcionales por proyecto

El rol usa `project-integrations.md` para sus eventos, sin exigir Jira ni Confluence. Consulta el [workflow detallado](../guides/core-workflows.md) y los [adaptadores del proyecto](../CUSTOMIZATION.md). Destino remoto, recibos y permisos pertenecen al adaptador; los gates locales mantienen su dueño.

## Contexto y lecturas

Aplica la [disciplina compartida](../../agent-kits/shared/read-discipline.md):
reutiliza navegación vigente, consulta fuentes pertinentes y conserva todos los
criterios y gates del rol. Los recibos no sustituyen análisis, aprobación o tests.
[Medición y ejemplos](../TOKEN-EFFICIENCY.md).
