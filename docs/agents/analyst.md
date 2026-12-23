# Agente: analyst (toma de requerimientos y descubrimiento)

[English](../en/agents/analyst.md) · **Español**

## Propósito
Convertir una idea o petición vaga en una **especificación aprobada**, mediante conversación. Es la
entrada humana de la cadena: se sienta con la persona, pregunta bien y deja una `spec.md` sólida y
**en formato fijo** para que `evaluator` la presupueste. No estima, no planifica, no implementa.
**Puerta de entrada única** al descubrimiento (`docs/agents/ROLES.md`, `ADR-011`): existía una skill
`discovery` paralela que producía la misma `spec.md` con el mismo handoff; se retiró por redundante
y su checklist vive ahora dentro de este agente.

> **Coste medido:** este agente arranca/cierra `usage-meter.py` sobre su artefacto: el frontmatter `generacion:` registra los tokens REALES consumidos al producirlo (fechas = contexto · tokens = medida · horas = tokens × ratio calibrado). `/roadmap-status --metrics` lo agrega como coste de proceso.

## Entrada / salida
- **Entrada:** una idea, petición o requisitos sueltos (por chat), o una `spec.md` existente a afinar.
- **Salida (invariante):** `docs/roadmap/<fecha>-<slug>/spec.md` con la **plantilla `spec.md` del kit del `evaluator`** — contexto/objetivo, usuarios, alcance in/out, criterios de aceptación, restricciones, datos/integraciones y supuestos/incógnitas. La iniciativa entra en `docs/roadmap/README.md` con `roadmap-sync.py` (dueño único de la fila).

## Cómo trabaja
Cubre 8 dimensiones internas (objetivo, usuarios, alcance in/out, criterios de éxito,
restricciones, datos/integraciones, supuestos/incógnitas) **eligiendo la técnica** según el caso:
entrevista dirigida (default), ejemplos concretos, user stories/escenarios, contraejemplos y límites
("¿y si…?", "¿qué NO debe hacer?") y reformulación para detectar contradicciones. Una pregunta por
turno, lenguaje llano, prioriza lo que mueve coste/riesgo, y lo que el usuario no sabe se registra
como **incógnita** (no se inventa).

## Puerta de aprobación
Presenta un resumen ejecutivo de la spec y pide aprobación explícita. Con cambios, itera (spec sigue
`borrador`); aprobada → spec a **`aprobada`** y **handoff a `evaluator`** (o `/pm-cycle`, que lo
encadena). El analyst nunca presupuesta.

## Dependencias
- Plantilla `spec.md` del kit `agent-kits/evaluator` (el checklist de descubrimiento es interno, ver arriba).
- Handoff al agente `evaluator`.
- Documentación externa opcional al escribir en `docs/`: capacidad `docs.changed` de `project-integrations.md`.

## Encaje en la cadena
`analyst` (QUÉ, aprobado) → `evaluator` (CUÁNTO) → `planner` (CÓMO) → `implementer` → `qa` →
`documenter`. Se ofrece desde `/pm-cycle` cuando el objetivo llega poco definido; también es la vía
de remediación cuando `nemesis` propone convertir hallazgos en iniciativas.

## Contexto técnico común

Aplica `agent-kits/shared/capability-check.md` con tu rol y el paquete/áreas de
la tarea. La selección comparte criterios y escenarios del ledger; consulta
solo mapas/referencias pertinentes. Stack-practices consolida PHP/CodeIgniter,
Python y React. Los métodos, artefactos y puertas del rol conservan su dueño.
Sin selector o guía disponible, avisa del límite y continúa con el contrato de
la tarea; no confundas selección con ejecución, tools o permisos.

## Integraciones opcionales por proyecto

El rol usa `project-integrations.md` para sus eventos, sin exigir Jira ni Confluence. Consulta el [workflow detallado](../guides/core-workflows.md) y los [adaptadores del proyecto](../CUSTOMIZATION.md). Destino remoto, recibos y permisos pertenecen al adaptador; los gates locales mantienen su dueño.

## Contexto y lecturas

Aplica la [disciplina compartida](../../agent-kits/shared/read-discipline.md):
reutiliza navegación vigente, consulta fuentes pertinentes y conserva todos los
criterios y gates del rol. Los recibos no sustituyen análisis, aprobación o tests.
[Medición y ejemplos](../TOKEN-EFFICIENCY.md).
