# Flujos del plugin — diagramas

[English](en/FLOWS.md) · **Español**

## Arquitectura modular e integraciones por proyecto

El núcleo funciona con `tasks.md` y `docs/` locales. Las integraciones se eligen por función en `.claude/integrations.json`; Jira y Confluence son adaptadores opcionales, y un proyecto puede añadir Redmine, una wiki u otro proveedor sin modificar el core. Declarar una integración no conecta cuentas ni autoriza efectos externos.

El catálogo `agent-kits/shared/modules.json` resuelve perfiles y dependencias. El export portable y la copia Claude con perfil filtran archivos; los plugins nativos siguen siendo bundles completos. No se personaliza una caché compartida para simular selección por proyecto.

El [manual completo](CUSTOMIZATION.md) detalla workflows, agentes, comandos, skills, herramientas, configuración, artefactos, gates, ejemplos Atlassian/Redmine y recuperación. Las secciones históricas de proveedor de este documento describen adaptadores opcionales, no requisitos del core. Esta actualización contiene cambios de contrato para la próxima versión mayor; [migración y límites](guides/operations.md).

Visión visual de cómo encajan agentes, comandos y skills. Los diagramas son Mermaid
(se renderizan en GitHub y editores compatibles).

**Leyenda:** flecha **continua** = flujo principal · flecha **punteada** = opcional, retorno o feedback · rombo = decisión/puerta · verde = camino de avance (*go*/verde) · rojo = rechazo o vuelta atrás (*no-go*/rojo).

## 0 · Mapa general — quién usa qué

### Consola común: elegir proyecto y trabajar con su contexto

El operador registra las raíces autorizadas y abre una sola consola. El selector
mantiene sesiones, planes, notas y memoria en su proyecto; no asigna permisos a
personas distintas. Las acciones conservan la revisión y QA del ciclo nativo.
La memoria local sigue en core; `memory-integrations` entrega los adaptadores
externos opcionales. Configurarlos no demuestra conexión ni autoriza publicar.

```mermaid
flowchart TD
    R[Registro explícito de proyectos] --> C[Una consola y un puerto]
    C --> P[Elegir proyecto]
    P --> S[Sesión y chat nativos]
    P --> L[Planes, kanban y notas locales]
    P --> M[Memoria local y fuentes]
    L --> V[Revisar mensaje y versión del plan]
    V --> S
    S --> D{Decisión nativa pendiente}
    D -->|Sí| H[Respuesta explícita de la persona]
    H --> E[Confirmar resultado y evidencia]
    D -->|No| E
    M -.-> O[Integración externa elegida y autorizada]
```

El [workflow completo W-23 a W-27](guides/dashboard.md) explica el arranque,
la conversación, la recuperación y las comprobaciones entre proyectos.

```mermaid
flowchart TD
    PM(["👤 PM / producto"]) --> S0["/setup"]
    PM --> P1["/pm-cycle<br/>define y presupuesta"]
    PM --> P2["/pm-backlog<br/>prioriza cartera"]
    PM --> P3["confluence-publish modo pull<br/>docs sin git"]
    DEV(["👩‍💻 Dev / equipo"]) --> D1["/dev-cycle<br/>construye"]
    DEV --> D2["/retro<br/>aprende"]
    DEV --> D3["/work-resume<br/>ledger actual + historial seleccionado"]
    DIR(["👔 Dirección"]) --> V1["/roadmap-brief<br/>one-pager PDF"]
    TODOS(["👀 Cualquiera"]) --> V0["/doctor<br/>¿está bien instalado?"]
    TODOS --> V2["/roadmap-status<br/>dashboard"]
    TODOS --> V5["/plugin-catalog<br/>capacidades del plugin"]
    TODOS --> V3["/roadmap-status --metrics<br/>real vs estimado"]
    TODOS --> V4["/roadmap-live<br/>seguimiento remoto"]
    P1 -->|go| D1
    D1 --> V3
    D2 -.->|CALIBRATION.md| P1
```

## Contexto técnico común

`/work-context` y `agent-kits/shared/capability-check.md` usan el mismo registro
del bundle. Planner registra IDs y escenarios en cada tarea; los roles siguientes
comparten esos criterios. Los manifiestos seleccionan guías: no ejecutan código,
otorgan permisos ni demuestran tools disponibles. La instalación parcial avisa y
continúa. TDD, revisión independiente, qa-gate y Knowledge Gate conservan dueño.

El mismo fragmento usa `project-pieces.py` para reconocer extensiones de proyecto
y usuario. Planner registra IDs y fuentes en `Extensiones` y `Procedencia de
extensiones`. El brief refresca esa selección y transfiere referencias acotadas;
las personas mantienen `Tipo`. Los roles contrastan disponibilidad con la sesión
antes de invocar. [Carpetas y contratos](PROJECT-EXTENSIONS.md).

```mermaid
flowchart LR
  Paquete[Paquete y áreas de tarea] --> Seleccion[Selección común de capacidades]
  Propias[Declaraciones de proyecto y usuario] --> Lector[Inventario local de extensiones]
  Lector --> Eleccion[IDs y fuentes explícitos]
  Eleccion --> Ledger
  Seleccion --> Diseno[Architect y planner]
  Diseno --> Ledger[IDs y escenarios por tarea]
  Ledger --> Implementacion[Implementer]
  Ledger --> Revision[Reviewer]
  Ledger --> Pruebas[QA]
  Pruebas --> Memoria[Knowledge Gate]
```

## Memoria local, lectura documental y contexto AST

`knowledge-find.py --fichero src/ejemplo.py --json` busca fuentes explícitas del proyecto en entradas aprobadas vigentes. Repite `--fichero` para varias rutas. La búsqueda es local e incompatible con `--intent`. El brief alterna aciertos por fichero y por área, sin repetir ID y con 2.400 caracteres como máximo. Al iniciar sesión, cada línea distingue memoria heredada y aprobada e indica la fecha de aprobación cuando consta.

`knowledge-find.py` recupera memoria local sin Docker. Un `--intent` explícito
puede solicitar una lectura autorizada de un backend enchufado por el proyecto.
El router exige backend, `read.enabled`, intent, canon completo, routing y filtros
de todo el conjunto publicado antes de importar el adaptador o transmitir la pregunta.

```mermaid
flowchart LR
    Peticion[Consulta manual] --> Local[Legado y approved locales]
    Peticion -.->|intent explícito| Canon[Backend y read habilitados<br/>intent routing filtros canon manifiesto]
    Canon --> Binding[Salud sana y snapshot completo<br/>todos los chunks vinculados]
    Binding --> Consulta[Query con plazo único y cuerpos acotados]
    Consulta --> Refresh[Revalidación de canon y snapshot]
    Refresh --> Generada[Fuentes vinculadas<br/>respuesta no verificada sin autoridad]
    Canon -.->|rechazo| Local
    Binding -.->|rechazo| Local
    Consulta -.->|fallo| Local
    Refresh -.->|cambio o salida incompatible| Local
```

El binding exige ID, versión, hash, proyecto y scope del chunk contra canon,
proyección y manifiesto propios. `source_nodes` son fuentes recuperadas, sin citas
por afirmación. La estabilidad observada no garantiza atomicidad ni detecta ABA.
Detalle y opt-in: [contrato de adaptador](../skills/knowledge-services/backends/README.md).

```mermaid
flowchart LR
    Manual[Producción AST manual explícita] --> Producer[code-context-build<br/>biblioteca externa confiada y inputs declarados]
    Producer --> Par[Grafo local y recibo de bytes]
    Par --> Reader[code-context<br/>rehash de todos los inputs y selector]
    Reader --> Contexto[AST citado no aprobado<br/>coverage unknown]
    Reader -.->|stale inválido o no disponible| Vacio[Contexto vacío y diagnóstico]
```

La consulta AST no importa al productor ni instala Graphify. Un recibo válido
solo acredita `verified-declared-inputs`, sin autenticación de productor ni cobertura
global o semántica. El productor exige destinos nuevos para artefacto y recibo antes
de importar el extractor. Los crea exclusivamente, sin sobrescribir; el par no es atómico.
Si falla el recibo, puede quedar el artefacto sin él: no borra destinos finales al fallar
y la siguiente build requiere otro destino. No garantiza detección de cambios ABA.
Selectores, CLI y dependencias: [CODE_CONTEXT](CODE_CONTEXT.md).

El panel y los hooks mantienen su lectura local. Abrirlos no activa estas consultas,
no inicia servicios y no añade polling de backends.

## Publicación recuperable de memoria

La sincronización real lee el canon y su routing, drena la outbox propia vencida y
calcula después el plan fresco contra el destino observado. El replay no es una
aprobación de memoria: el plan reconcilia retiradas y contenido vigente del canon.
Dry-run calcula sólo el plan y no drena; check no publica. Los servicios conservan
su opt-in y la lectura local funciona sin Docker.

```mermaid
flowchart LR
  Canon[Approved y routing del proyecto] --> Replay[Outbox propia vencida]
  Replay --> Plan[Plan fresco contra el destino]
  Plan --> Envelope[Envelope propio]
  Envelope --> Apply[Publicación del adaptador]
  Apply --> Done[Recibo done]
  Apply -.->|fallo| Pending[Estado parcial y reencolado con backoff]
  Pending -.-> Replay
```

Un adaptador que publica por archivo lleva un manifiesto pendiente; un fallo puede dejar
archivos actualizados o revocados y no revierte el lote. El CLI muestra esa
posibilidad y `--outbox-status`. No hay compare-and-swap frente a escritores externos.
[Contrato del adaptador](../skills/knowledge-services/backends/README.md).

## Retoma dirigida sobre registros existentes

`/work-resume` llama a `progress-report.py resume` y muestra primero el ledger
actual y después la curación desde sus asociaciones explícitas. El selector de
`journal.py` aporta al final el historial de la identidad solicitada.
Una selección explícita fallida no toma otra sesión. Ambigüedad,
registro ilegible y recorrido incompleto conservan su propio estado.
[Selección, límites y lectura](WORK-RESUME.md). Con `--json`, publica el objeto íntegro del compositor, incluido `status`;
una respuesta ambigua espera una nueva petición sin abrir otra interacción.

```mermaid
flowchart LR
  Selector[Iniciativa · sesión · runtime · fichero exacto] --> Resume[progress-report resume]
  Tasks[(tasks.md actual)] --> Resume
  Reviews[(Recibos locales de revisión)] --> Observe[plan-review: consulta sin escritura]
  Observe --> Resume
  Journal[(Journal local)] --> Select[journal: selección acotada]
  Select --> Resume
  Resume --> View[Ledger · revisiones · curación observada · citas históricas]
  View -.-> Decision[El usuario elige cómo continuar]
```

Startup/resume usa el mismo compositor con `--history-only`; compact omite el
historial. Replay y el bloque de progreso siguen separados: el hook completo
añade observaciones de revisiones dentro de sus 15 líneas de progreso, sin abrir,
entregar ni consumir decisiones. El hook completo
conserva operaciones de recuperación. El dossier manual no ejecuta recuperación,
meter, Git ni backends, y no crea otro ciclo o almacén.


```mermaid
flowchart LR
    P["Productores · evidencia"] --> S["knowledge-curation propose<br/>pending + SHA · sin estado"]
    S --> L["Dueño del ledger<br/>candidate + SHA explícitos"]
    L --> C["Juicio del Curator<br/>approved + legado aceptado"]
    C -.->|"conflicto / alto impacto"| U["Resolución humana trazada"]
    U --> C
    C --> A["servicio apply<br/>SHA esperado + motivo + metadatos"]
    A --> D["Destino verificado<br/>intención / recibo / recover"]
    D --> R["Recuperación local<br/>legado compatible + approved"]
    D -.->|"operation-id / recibo al dueño"| L
    L -.-> V["work-resume · observación readonly<br/>sin recover ni QA implícita"]
```

La publicación puede preceder al recibo final; no es una transacción multiarchivo atómica.
Rol declarado y cerrojo cooperativo no prueban actores autenticados ni sandbox universal.
Aceptación nativa y aceptación de implementación del Bloque 23 siguen pendientes.

## 1 · La cadena completa de una iniciativa

Research-first aporta investigación dirigida. La selección común conecta
stack-practices, backend-practices, frontend-quality y delivery-practices con
diseño, planificación, implementación, revisión y QA. La carga es bajo demanda.

Fase de **producto**: `analyst → evaluator` (+ `architect` opcional tras el go). Fase de **desarrollo**: `planner → implementer → qa`. La revisión adversarial despacha sus lentes al agente de solo lectura `reviewer`.

```mermaid
flowchart LR
    idea(["💡 Idea / petición"]) --> analyst["🗣️ analyst<br/>toma de requerimientos"]
    analyst -->|spec aprobada| evaluator["💶 evaluator<br/>presupuesta<br/>(+ code-health opt-in: riesgo medido)"]
    evaluator -->|go| planner["🗺️ planner<br/>plan + tasks"]
    evaluator -.->|"go + complejidad Alta<br/>(opt-in)"| architect["🏗️ architect<br/>2-3 opciones → design.md<br/>2 pasadas: opciones → elección del usuario → propuesta"]
    architect -->|design aprobado| planner
    evaluator -.->|no-go| fin1(["✋ se descarta"])
    planner --> implementer["⚙️ implementer<br/>código (+ ledger sin brief)"]
    implementer --> scope{"scope-check.py<br/>diff ⊆ Archivos?"}
    scope -.->|fuera de alcance| implementer
    scope -->|exit 0| review["🔍 skill adversarial-review<br/>lentes A+B → agente reviewer (solo lectura)<br/>en paralelo, contexto fresco<br/>(+ lente C seguridad si el diff lo amerita)"]
    review -->|sin gaps| qa["✅ qa<br/>E2E Playwright"]
    review -.->|gaps de corrección| implementer
    qa -->|verde| documenter["📚 documenter<br/>docs del proyecto"]
    qa -.->|rojo| implementer
    review -.->|"plan con test-plan: n/a (sin UI)"| qasinui["✅ qa · modo sin UI<br/>ledger-lint + coverage-check<br/>sin Playwright ni URL"]
    qasinui --> documenter
    documenter -.->|"candidato propuesto<br/>(opcional, buzón)"| kcurator["🗂️ knowledge-curator<br/>Knowledge Gate<br/>approve/needs_changes/reject"]
    documenter --> retro["🔁 /retro<br/>calibración"]
    kcurator --> retro
    nemesis["🛡️ nemesis<br/>auditoría"] -.->|hallazgos críticos| analyst
    retro -.->|CALIBRATION.md| evaluator
    style fin1 fill:#fdecea,stroke:#ef9a9a
    style documenter fill:#e8f5e9,stroke:#81c784
    style kcurator fill:#e8f5e9,stroke:#81c784
```

Todo vive en **una carpeta por iniciativa**: `docs/roadmap/<fecha>-<slug>/`
(`spec.md → evaluation.md → [design.md] → improvement-plan.md + tasks.md → testing/ → retro.md`).

## 2 · `/pm-cycle` — rol producto (define y presupuesta, cierra en la puerta)

```mermaid
flowchart TD
    A["/pm-cycle objetivo"] --> B{"¿objetivo<br/>bien definido?"}
    B -->|no| C["@analyst<br/>entrevista → spec.md"]
    B -->|sí| D["evaluator<br/>spec + evaluation.md"]
    C --> D
    D --> E{"puerta<br/>go / no-go"}
    E -->|no-go| F["evaluación → cancelado<br/>spec → obsoleta"]
    E -->|a revisar| C
    E -->|go| G["spec → aprobada<br/>evaluación → completado"]
    G -.->|"opt-in (recomendado si<br/>complejidad Alta)"| AR["architect<br/>design.md: 2-3 opciones<br/>2 pasadas · elección del usuario · propuesta"]
    AR -.-> H
    G --> H["salidas opt-in:<br/>📄 brief PDF · 🎫 épica en Jira"]
    H --> I(["ofrece handoff a /dev-cycle<br/>sin ejecutarlo"])
    style F fill:#fdecea,stroke:#ef9a9a
    style G fill:#e8f5e9,stroke:#81c784
    style I fill:#e8f5e9,stroke:#81c784
```

## 3 · `/dev-cycle` — ciclo de desarrollo (con puertas)

> **Puerta de entrada (Fase 0-bis):** `/dev-cycle` pregunta primero **flujo completo** vs **vía rápida**. La vía rápida salta evaluator+architect+planner (crea un `tasks.md` ligero) y entra directa en implementación, pero mantiene revisión de dos lentes + qa. **La revisión es la skill `adversarial-review`** (fuente única del método: puerta `scope-check.py`, lentes A/B despachadas al agente de solo lectura **`reviewer`** —fallback a subagente genérico—, lentes **condicionales** C de seguridad y **D de rendimiento** decididas por `review-lens-select.py` (rutas/líneas sensibles · patrones N+1, `await`/regex en bucle, `sleep` bloqueante; `dev.json` `revision.lenteSeguridad`/`revision.lenteRendimiento`), bucle acotado a 3); `/dev-cycle` solo la invoca, lleva el contador de intentos e imputa el worklog `[revisión]`. También se usa a demanda («revísame este diff») sin ledger. **Fase 2-a (opcional):** `architect` antes de `planner` cuando hay `design.md` o el usuario lo pide. **Modelo por agente:** antes de cada despacho, `model-tier.py <agente>` (frontmatter + `dev.json` `modelos`) → parámetro `model` del Agent tool.
>
> **Dos puertas de entrada al mismo gate:** el command `/dev-cycle` (explícito, con la barra) y la skill `quick-implement`, que se auto-invoca por lenguaje natural («implementa X rápido») y entra por la rama de vía rápida tras su filtro de idoneidad. La skill no define método propio: delega en esta misma Fase 0-bis.

El núcleo de `commands/dev-cycle.md` conserva las puertas comunes y dirige a
`agent-kits/dev-cycle/references/` al llegar a cada condición: evaluación/plan
en flujo completo, subagentes habilitados, curación con propuestas
pendientes y el cierre (Fase 6 y tabla de transiciones, `phase6-close.md`). `quick-implement` lee ese núcleo y las referencias que correspondan.
Los adaptadores de Codex/OpenCode conservan esta lectura bajo demanda y usan el
kit del mismo bundle; el instalador transporta sus referencias junto a los kits.

El selector C/D comparte una lectura de cada fichero entre contenido y cabecera:
en `--files` y untracked conserva las líneas completas; para ficheros versionados
analiza las líneas añadidas de Git y solo necesita la cabecera local para el flujo
de prompts. El sondeo binario y las exclusiones mantienen sus reglas.

```mermaid
flowchart TD
    NL(["petición en lenguaje natural<br/>«implementa X rápido»"]) -.->|"skill quick-implement<br/>(filtro de idoneidad)"| Z
    A["/dev-cycle objetivo"] --> CT["Encargo: resultado · requisitos y fuentes<br/>restricciones · patrones con rutas · pendientes"]
    CT --> Z{"flujo completo<br/>o vía rápida?"}
    Z -->|vía rápida| Q["tasks.md ligero<br/>requisito/fuente → criterio → verificación<br/>(sin spec/eval/plan)"]
    Q --> H
    Z -->|completo| B{"¿carpeta con<br/>spec+evaluación<br/>de /pm-cycle?"}
    B -->|sí| AD
    B -->|no| C["evaluator → puerta go/no-go<br/>roadmap-sync.py gate"]
    C -->|go| AD{"¿design.md o<br/>lo pide el usuario?"}
    AD -->|sí| AR["architect<br/>opciones → design.md aprobado"]
    AR --> D
    AD -->|no| D["planner<br/>improvement-plan + tasks.md<br/>requisito/fuente → criterio → verificación"]
    C -->|no-go| X(["parar"])
    D --> E["opt-in: volcar plan a Jira<br/>jira-sync: 1 issue por tarea"]
    E --> PO{"¿OK conversacional<br/>suficiente?"}
    PO -->|sí: sin nueva confirmación| H
    PO -->|no| RV{"¿revisión visual<br/>solicitada?"}
    RV -->|no| CO["OK conversacional existente"]
    CO -->|autorizado| H
    RV -->|sí| PB["Caller Bash o PowerShell<br/>Python real · bundle común · open validado"]
    PB --> PV["Vista y comentarios del plan<br/>servidor con handle separado<br/>gate plan-ok · versión exacta"]
    PV --> RC["CLI consume · dueño común<br/>selección → receive → ack → vista vigente"]
    RC -->|approve consumida y vigente| H
    RC -->|request_changes consumida<br/>planner ya autorizado| D
    RC -.->|waiting / cambio / conflicto<br/>sin trabajo por esa decisión| PV
    D -.->|"respuesta a comentario ya consumido"| PF["CLI result<br/>respuesta declarada · versión histórica<br/>sin nueva aprobación"]
    H -.->|"respuesta a comentario ya consumido"| PF
    PF -.->|"observación humana ya recibida<br/>opcional"| VF["CLI verify-result<br/>anotación comunicada · no autenticada<br/>sin otra puerta"]
    H["implementer<br/>tarea a tarea<br/>(dev.json opt-in: TDD ·<br/>worktree · subagentes frescos)<br/>P5: gate de cobertura skill unit-tests<br/>(coverage-gate.py --changed-only)"]
    H -->|"start → en-progreso<br/>close → en-revision"| SC{"scope-check.py<br/>ficheros cambiados ⊆<br/>Archivos del ledger?"}
    SC -.->|"exit 1: gap Important<br/>(sin gastar revisores)"| H
    SC -->|exit 0| R["🔍 skill adversarial-review<br/>lentes A+B → agente reviewer<br/>(solo lectura, tier model-tier.py)<br/>+ C seguridad + D rendimiento<br/>(condicionales: review-lens-select.py)<br/>(fusión + dedupe)"]
    R -.->|"verdict gaps → en-progreso<br/>siguiente ronda: diff aún sin revisar"| H
    R -->|"record + verdict limpio → completado<br/>+ pasada de menores de seguridad<br/>+ scope-check.py --marca-qa"| I["qa · E2E local<br/>veredicto: qa-gate.py"]
    I -->|"rojo (máx. 3 intentos, luego preguntar)<br/>el arreglo vuelve por alcance y revisión"| H
    I -->|verde| J["documenter<br/>una vez al final<br/>estados: roadmap-sync en Fase 6"]
    J --> KG{"¿hay candidatos en<br/>pending o needs_changes?"}
    KG -->|sí| KC["knowledge-curator<br/>juicio + gate solo lectura<br/>servicio apply · SHA original"]
    KG -.->|"no: omisión honesta<br/>(una línea, sin fallo)"| CP
    KC --> CP["Fase 6: verifica la selección literal por tarea<br/>(commits del implementer, P4: commit-selection.py)<br/>selección · patch · staging ajeno"]
    CP -.->|"scope-check.py --desde-qa exit 1:<br/>cambió código desde lo que probó qa<br/>reabrir y repetir revisión y qa"| H
    CP --> CV{"validate por stdin<br/>snapshot vigente · exit 0?"}
    CV -->|sí| GC["Git nativo commit --only<br/>lista UTF-8/NUL revisada<br/>verificar árbol y staging ajeno"]
    CV -.->|no| CH["commit pendiente<br/>motivo visible · nuevo preview"]
    GC --> GV{"¿resultado coincide<br/>y staging ajeno conservado?"}
    GV -->|sí| CL["paso 3: roadmap-sync.py --cerrar<br/>ledger completado antes del PR"]
    CL --> CS["skill changelog-sync<br/>[Unreleased] EN + [Sin publicar] ES<br/>desde el ledger cerrado"]
    GV -.->|no| CE["informar discrepancia<br/>sin reescribir el commit"]
    CS --> K["opcional: nemesis<br/>auditoría"]
    K --> RG["paso 8: /retro + retro-gate.py --sync<br/>retro.md + fila en CALIBRATION.md<br/>(puerta: exit 0; tareas abiertas → exit 1)"]
    RG -.->|"propuesta nueva: servicio propose"| RH["handoff al Curator<br/>o ruta/ID pendiente visible"]
    RG -->|"exit 0"| L(["cierre: retro-gate.py --sync → roadmap-sync.py --cerrar<br/>ledger y plan completado · spec implementada<br/>fila del índice cerrada"])
    RG -.->|tras escribir retro.md| EP["episodic-sync.py por backend con captura activa<br/>si falla, avisa y continúa"]
    L -.->|tras el cierre| EP
    RG -.->|"exit 1"| P(["no cierra: falta la retro,<br/>tareas abiertas o ledger no verificable<br/>(> 256 KiB: ledger-archive.py)"])
    RG -.->|"vía rápida (flujo: rapido) sin retro:<br/>exit 0 con aviso"| L
    style X fill:#fdecea,stroke:#ef9a9a
    style L fill:#e8f5e9,stroke:#81c784
```

`tasks.md` es el **ledger canónico** de progreso de todo el ciclo.

La selección de commits conserva la puerta de alcance y no autoriza integración
externa. Revalidación y commit son operaciones separadas; se comprueba el resultado
real y se informa cualquier discrepancia. [Contrato y CLI](COMMIT-SELECTION.md).

La revisión visual sustituye el OK pendiente y no reabre una autorización previa.
`plan-review.py` es el dueño común de recibos; el panel sólo presenta y transporta.
El caller usa `consume`: selección/vista → receive → ack → vista vigente, con
validaciones del dueño entre operaciones. Las primitivas receive/ack siguen siendo CLI, nunca HTTP. Un recibo consumido vigente permite retoma sin
nueva señal ni confirmación; no acredita efectos externos ni actividad de agentes.
La retoma contrasta ledger/plan vigentes: ack no prueba trabajo terminado tras un crash.
Continúa lo pendiente sin repetir una petición de cambios ya atendida por planner.
Cerrar no decide. Si cambia el plan, selecciona explícitamente su nueva versión.
Un fallo del canal opcional conserva el OK conversacional o la autorización previa.
[Vista, límites y persistencia](PLUGIN-PANEL.md).

## 4 · Jira (opt-in) — volcado del plan al crearlo

> **Granularidad** (`.claude/jira.json` → `granularidad`): **tarea** = un issue por `T-XX` (defecto); **fase** = un issue por Fase con sus tareas como checklist. En modo fase, comentarios/worklog/Done van al issue de la fase; el orquestador lo cierra con `aprobado` cuando todas sus tareas están `completado`, la revisión no tiene gaps y QA está verde. Además, el **resultado del revisor** se publica como comentario (por criterio ✓/✗ + nº intentos) y su tiempo se imputa como worklog `[revisión]` aparte — con la granularidad elegida.

```mermaid
flowchart TD
    A["selector de destino<br/>+ granularidad tarea/fase<br/>artefacto o conversacional"] --> B{"¿padre?"}
    B -->|épica nueva| C["crear Épica<br/>+ Tareas debajo"]
    B -->|issue existente| D{"nivel del padre<br/>descubierto"}
    B -->|sin padre| E["Tareas sueltas<br/>en el proyecto"]
    D -->|épica / iniciativa| C2["Tareas"]
    D -->|tarea / historia| C3["Subtareas"]
    C --> F["dry-run + confirmación<br/>→ crear issues<br/>claves → tasks.md"]
    C2 --> F
    C3 --> F
    E --> F
    O["/roadmap-live<br/>estado en vivo por label"] -.->|lee| F
```

## 4b · Jira (opt-in) — imputación al completar cada tarea

> **Ojo: completar una tarea NO la pasa a Done.** El worklog se imputa al cerrar la tarea; el issue
> solo llega a *Done* con el evento `aprobado` del ciclo de abajo (4c), tras revisión y `qa`.

```mermaid
flowchart TD
    G["tarea completado<br/>en tasks.md"] --> H["worklog.py plan<br/>IA + supervisión, real→est"]
    H --> I{"¿cabe en la<br/>jornada de hoy?"}
    I -->|sí| J["imputar worklog<br/>(el issue SIGUE en curso)"]
    I -->|no| K{"política"}
    K -->|banco| L["imputar resto de hoy<br/>exceso → banco por issue<br/>se paga en días siguientes"]
    K -->|parar| M["imputar resto<br/>y DETENER implementación"]
    K -->|seguir| N["imputar todo<br/>aunque supere jornada"]
    P["read-back<br/>Jira → tasks.md con confirmación"] -.-> G
```

## 4c · Jira (opt-in) — el ciclo de eventos de la Fase 3 (quién dispara qué)

Los 7 eventos los genera `skills/jira-sync/scripts/jira-flow.py` (`ops` deterministas: etiqueta →
transición → comentario firmado → worklog); el agente solo las **ejecuta** vía el conector. El
`--actor` de cada evento es fijo: si no casa, exit 2. El routing del core está en
`agent-kits/shared/project-integrations.md`; el adaptador Jira opcional traduce los eventos
neutrales a estos planes semánticos. La referencia de proveedor no es un paso obligatorio del core.

| Evento | Quién lo dispara | Transición del issue | Comentario (etiqueta) |
|---|---|---|---|
| `arrancar` | `implementer` | → *En curso* (`en-curso`) | — |
| `implementado` | `implementer` | — (sigue En curso) | `ca-implementer` |
| `revision` (intento sin gaps) | skill `adversarial-review` (firma `--actor reviewer`) | — | `ca-reviewer` |
| `gaps` (intento con gaps) | skill `adversarial-review` (firma `--actor reviewer`) | → *En curso* (`reabrir`) | `ca-reviewer` |
| `qa-verde` / `qa-rojo` | `qa` | — | `ca-qa` |
| `aprobado` | **el orquestador** (`/dev-cycle`) | → *Done* (`done`) | `ca-orquestador` |

```mermaid
flowchart LR
    A["arrancar<br/>implementer"] --> B["implementado<br/>implementer"]
    B --> C{"revisión de<br/>dos lentes"}
    C -->|sin gaps| D["revision<br/>adversarial-review"]
    C -->|con gaps| E["gaps<br/>adversarial-review<br/>REABRE el issue"]
    E -->|brief con gaps| B
    D --> F{"qa-gate.py"}
    F -->|rojo| G["qa-rojo<br/>qa"]
    G --> B
    F -->|verde| H["qa-verde<br/>qa"]
    H --> I["aprobado<br/>ORQUESTADOR<br/>exige evidencia + --qa-verde"]
    I --> J[("issue → Done")]
```

> **Done es una puerta, no un efecto colateral.** `aprobado` es el ÚNICO evento que mueve el issue a
> *Done*, lo dispara solo el orquestador y `jira-flow.py` lo rechaza (exit 2, `ops: []`) si el ledger
> no trae una última sección de revisión sin gaps pendientes o si falta `--qa-verde` (el exit 0 de
> `qa-gate.py`). Con `.claude/jira.json` `enabled` ≠ `true` todo el ciclo devuelve `ops: []` sin
> ruido, y cada evento ya publicado queda anotado (`flow` en `jira-state.json`) para no repetirse.

## 5 · Confluence — bidireccional (opt-in)

```mermaid
flowchart LR
    A["docs/ local: escriben los agentes<br/>evaluator · planner · qa · documenter"] -->|hook marca pendiente| C["confluence-publish<br/>manifiesto hash+pageId<br/>crear/actualizar sin duplicar"]
    B["dashboard.md<br/>regenerado si cambia el roadmap"] --> C
    C --> D[("🌐 Confluence<br/>árbol de páginas")]
    D -->|"modo pull · PM sin git"| E["docs/ local al día<br/>preserva frontmatter<br/>avisa de conflictos"]
    D -.->|no permite borrar| F["página obsoleta<br/>→ borrado manual"]
```

> **Política de publicación (2026-08-20-confluence-policy):** opt-out sobre `include: ["**/*.md"]`
> — un documento nuevo se publica salvo que caiga en una exclusión conocida. Detalle normativo y
> tabla completa de exclusiones: `skills/confluence-publish/SKILL.md`, sección "qué sube y qué no".

**Matriz disparador → artefacto → ¿se publica?** (los 11 disparadores conocidos que aplican, o
declaran que no aplican, el paso `agent-kits/shared/confluence-optin.md`):

| Disparador | Artefacto(s) que produce | ¿Se publica? |
|---|---|---|
| `analyst` | `spec.md` | ✅ Sí |
| `evaluator` | `evaluation.md` (+ `spec.md` si lo crea) | ✅ Sí |
| `architect` | `design.md` + propuesta pending por el servicio | ✅ Design; ❌ candidato: elegir diseño no aprueba conocimiento |
| `planner` | `improvement-plan.md`, `tasks.md` | ❌ No — plan y ledger (D1): su sitio es el repo y Jira, no Confluence |
| `implementer` | actualiza `tasks.md` por tarea (con brief lo hace el orquestador); dispara la sincronización **al cerrar cada fase** (D3) | ⚠️ El disparo sí ocurre, pero `tasks.md` en sí **no** sube (D1) — refresca lo demás que haya cambiado bajo `docs/` (típicamente `dashboard.md`) |
| `qa` | `testing/report.md` + `report.pdf`, `screenshots/`, `raw/` | ❌ No — `**/testing/**` (D4): el informe embebe capturas que el conector no puede adjuntar; queda solo-local |
| `documenter` | documentación de referencia bajo `docs/` (arquitectura, stack, guías, producto…) | ✅ Sí |
| `/pm-backlog` | `docs/roadmap/BACKLOG.md` | ✅ Sí |
| `/retro` | `retro.md` + `docs/roadmap/CALIBRATION.md` | ✅ Sí |
| `/spec-drift` | `docs/roadmap/DRIFT.md` | ✅ Sí |
| `/roadmap-brief` | `docs/roadmap/brief.md` + `brief.pdf` | ⚠️ El `.md` sí; el `.pdf` no entra en el espejo (no es `.md`) |

**"No" estructurales** (no dependen de un disparador concreto — son exclusiones de la política que
aplican siempre, escriba quien escriba): `docs/en/**` (árbol EN duplicado, para lectores de
GitHub), `docs/examples/**` y `docs/agents/**` (documentación interna del plugin, no del producto
del proyecto consumidor), `docs/**/atlassian-connector-notes.md` y, como siempre,
`docs/security-scan/**` (invariante no negociable de `nemesis`). Verificable con
`confluence-scope.py --status` / `--check` (`skills/confluence-publish/scripts/`).

**Conocimiento nuevo y legado compatible (Bloque 23).** Productores proponen con
`knowledge-curation.py propose`; Curator juzga y el servicio `apply` persiste con SHA original,
motivo y metadatos finales. Design/revisión/QA/Gold y repetición son evidencia, no aprobación.
ADR/GOT/LES existentes siguen legibles con bytes/estados y autoridad intactos; sin migración
automática ni precedencia por fecha. Conflictos/alto impacto exigen resolución humana trazada.
Retro ocurre después del Gate principal: handoff explícito o ruta/ID y pendiente visibles.
Candidatos y journal no se publican como conocimiento curado: `confluence-scope.py` fuerza
su exclusión incluso con include explícito y diferencias de mayúsculas, también al generar
staging; approved válido permanece publicable. Esta corrección de fuente está en revisión;
no acredita publicación externa ni aceptación global/nativa. Detalle: regla 10 de
[CONVENTIONS.md](CONVENTIONS.md) y [contrato de curación](roadmap/2026-10-07-catalog-capabilities/comparisons/memory-curation-contract.md).

## 6 · Visibilidad y aprendizaje (todo solo-lectura)

> **Coste de generación (usage-meter):** cada artefacto del ciclo (y cada tarea) se **mide** con tokens reales de la transcripción (`agent-kits/shared/usage-meter.py`); el bloque `generacion:` de su frontmatter alimenta la sección **coste de proceso** de `/roadmap-status --metrics`, y `/retro` calibra con ello el **ratio tokens→hora** que usan el evaluator y el propio meter. Fechas = contexto · tokens = medida · horas = derivadas.

```mermaid
flowchart TD
    M["usage-meter.py<br/>start/close por artefacto y tarea<br/>(tokens reales de la transcripción)"] -->|bloque generacion:| R
    R[("docs/roadmap/*/<br/>spec · evaluación · plan · tasks")] --> S["/roadmap-status<br/>dashboard HTML + md"]
    R --> T["/pm-backlog<br/>prioriza la cartera<br/>BACKLOG.md"]
    R --> U["/roadmap-status --metrics<br/>real vs estimado<br/>+ coste de proceso<br/>metrics.md"]
    S --> V["/roadmap-brief<br/>one-pager PDF<br/>para dirección"]
    T --> V
    U --> V
    J[("Jira<br/>issues + worklogs")] --> W["/roadmap-live<br/>estado en tiempo real"]
    U --> X["/retro por iniciativa<br/>causas de desviación<br/>+ ratio tokens/hora medido"]
    R --> DR["/spec-drift<br/>deriva spec↔código<br/>vigente ✓ · derivado ✗ · no verificable<br/>→ DRIFT.md"]
    DR -.->|"deriva → /pm-cycle"| R
    X --> Y[("CALIBRATION.md")]
    Y -->|calibra estimaciones<br/>y ratio tokens→hora| Z["evaluator"]
    Y -.->|ratio| M
```

## 6b · Visibilidad en vivo (hooks deterministas + statusline opt-in)

> Mientras `implementer`/subagentes trabajan, el usuario ve el avance sin que nadie lo redacte:
> todo sale de `progress-report.py` sobre el **ledger canónico** (`tasks.md`). Los hooks
> **informan, no deciden** (siempre exit 0). Detalle: [`observability.md`](observability.md).
> **Journal de sesión** (memory-health + memory-retrieval F4 + **session-end-durable-capture**): en cada
> turno, `UserPromptSubmit` extrae en memoria las decisiones y los pendientes del texto del usuario y
> solo ese estado mínimo (con el contador y la marca de actividad, **nunca el texto**; auditoria-astra
> T-13) llega a un log no versionado (`.claude/session-prompts-<session_id>.log`, opt-out `<private>`,
> secretos evidentes redactados — ese log es también el **checkpoint** de la sesión y la entrada
> confirmada retira lo que integró). Claude registra `SessionEnd` con timeout
> de 5 s en exec form; Codex lo registra con 3 s y comando de shell. Ese tiempo incluye
> el arranque; la declaración no garantiza que el cierre complete. OpenCode captura en
> `session.execution`, con presupuesto propio del adapter, no como teardown SessionEnd.
> El launcher invoca `journal-capture.py` y escribe solo un **envelope atómico**
> (≤ 64 KiB, sin git/IA/red, CA-01) en la **outbox** local (`agent-kits/shared/outbox.py`). La
> **materialización** corre después, de forma recuperable: `SessionStart` invoca `journal.py replay
> --budget-ms 300 --max 3` (drena la outbox reutilizando git/estado de la captura/IA opt-in, nunca bloquea
> el arranque) y `journal.py recover` (una sesión con log sin envelope y sin sesión viva pasada la
> ventana configurada se materializa como `recuperado_sin_cierre`, CA-07) — o `journal.py replay/recover`
> a demanda. Antes de publicar, la captura escribe el envelope por adelantado en
> `.claude/session-prompts-pendiente-<event_id>.json` (sin fsync, no versionado) y lo borra al publicar: si el lanzador
> mata el proceso (0,8 s en Claude Code, 2,2 s en Codex) o la E/S falla o se atasca (plazo de 5 s de `journal-io.py`,
> que no cambia), el pendiente sobrevive y el `replay` del arranque siguiente lo devuelve a la cola, dentro de su
> presupuesto, y lo dice en la línea `Journal` (solo el número). Si el envelope ya estaba en la cola, lo borra sin
> avisar; un pendiente inválido pasa a cuarentena (`.invalido`) con su ruta relativa en el aviso. Un pendiente de menos
> de 5 s no se toca: puede ser el de un cierre que aún publica (`/clear`, otra sesión); lo decide el arranque siguiente.
> Solo entonces se escribe la entrada determinista en `docs/knowledge/journal/` (idempotente
> por `session_id`, atómica); al arrancar/retomar, `SessionStart` la reinyecta compactada. Resumen por
> IA **opt-in** (`sesion.resumen`), degradando siempre. `/doctor` diagnostica la cola (`journal.py
> status`: pendientes, huérfanas, dead-letter con remedio nombrado, triage del «Hook cancelled»). Lo
> que se repite en ≥ 2 sesiones lo propone `journal.py candidatas` como lección `propuesta` por la
> lectura de `/retro`; una propuesta explícita usa el servicio y queda pendiente hasta curación.

```mermaid
flowchart LR
    L[("docs/roadmap/*/tasks.md<br/>ledger canónico")] -->|Write/Edit| H1["hook PostToolUse<br/>progress-line.sh"]
    H1 -->|"systemMessage (con debounce)"| U(["👀 usuario<br/>📋 slug · T-04/12 (33%) · fase 2/4 · en curso T-05"])
    SA["subagente termina"] --> H2["hook SubagentStop<br/>subagent-progress.sh → subagent-progress.py (un Python)"]
    H2 -->|"systemMessage: iniciativas activas (con debounce propio)"| U
    OC["OpenCode V2: session.context"] --> H3
    OCP["OpenCode V2: session.prompt"] --> H5
    OCI["OpenCode V2: session.execution<br/>succeeded · failed · interrupted"] --> H4
    SS["sesión: startup · resume · compact"] --> H3["hook SessionStart<br/>session-context.sh"]
    H3 -->|"additionalContext: cabecera de piezas en Claude Code<br/>índice completo en Codex y OpenCode (≤ 45 líneas, caché por hash)<br/>+ retoma ≤ 15 líneas (tarea en-progreso)<br/>+ journal ≤ 25 líneas (solo startup · resume)"| C(["🧠 contexto de sesión"])
    UP["turno del usuario"] --> H5["hook UserPromptSubmit<br/>user-prompt-capture.sh (timeout 5)"]
    H5 -->|"journal-prompt.py, captura ligera (sin stdout, exit 0; opt-out private; solo lo extraído, sin texto)"| LOG[(".claude/session-prompts-sid.log<br/>no versionado · 0600 · purga 30 d<br/>= checkpoint de la sesión")]
    SE["Claude: cierre / clear<br/>Codex: cierre del hilo principal"] --> H4["captura compartida<br/>Claude: registro 5 s · Codex: registro 3 s<br/>OpenCode: adapter 20 s"]
    H4 -->|"journal-capture.py<br/>(envelope atómico ≤ 64 KiB, sin materializador/git/IA/red)"| OB[(".claude/journal/outbox/<br/>event_id.json")]
    H4 -.->|"write-ahead: sobrevive si el proceso muere o la E/S falla"| PEND[(".claude/session-prompts-pendiente-<br/>event_id.json")]
    PEND -->|"journal.py replay: de vuelta a la cola<br/>+ aviso en la línea Journal"| OB
    OB -->|"journal.py replay --budget-ms 300 --max 3<br/>(claim → materializa con git/log/IA opt-in → done/dead-letter)"| H3
    LOG -->|"journal.py recover<br/>(sin envelope, sin sesión viva, ventana → recuperado_sin_cierre)"| H3
    H3 -->|"journal.py write (idempotente por session_id, atómico)"| J[("docs/knowledge/journal/<br/>AAAA-MM-DD-slug.md")]
    J -->|"progress-report.py resume --history-only<br/>(selección por ledger, sin recuperación)"| H3
    OB -.->|"journal.py status<br/>(pendientes · huérfanas · dead-letter)"| DOC["/doctor<br/>sección Journal"]
    FM[("frontmatters<br/>commands · skills · agents")] --> SI["skill-index.py<br/>(dev.json sesion.indice)"]
    SI --> H3
    L --> P["progress-report.py<br/>line · active · session · --json"]
    P --> H1 & H2 & H3
    P -.->|"active --json"| SL["statusline/roadmap-statusline.sh<br/>(opt-in en /setup 5-bis)"]
    SL -.->|"[Opus] $0.01 ctx 8% · 📋 slug T-04/12 33%"| U
```

### Captura de herramientas para Agentes en vivo (opt-in, panel-redesign F3)

> Un evento por herramienta terminada, en segundo plano: `PostToolUse`/`PostToolUseFailure` de
> `agent-activity` son `async` en Claude Code y Codex, y el adaptador de OpenCode no espera al hijo. Sin
> `sesion.actividad: true` el launcher Node sale antes de arrancar Python; el almacén vuelve a comprobarlo.
> El hook nunca reintenta: un evento que no se escribe se pierde (la página lo avisa). Detalle:
> [`observability.md`](observability.md) («Agentes en vivo») e [`INTEROP.md`](INTEROP.md) §4.

```mermaid
flowchart LR
    T["herramienta terminada"] --> CC["Claude: PostToolUse · PostToolUseFailure<br/>(async, timeout 5)"]
    T --> CX["Codex: PostToolUse (async)<br/>sin subagente ni duración"]
    T --> OC["OpenCode: tool.execute.after<br/>binding tool-activity, sin await"]
    CC & CX & OC --> L["hooks/run-hook.mjs agent-activity"]
    L -->|"sin sesion.actividad: true<br/>(dev.json ≤ 64 KiB)"| X(["sale con 0<br/>sin Python"])
    L -->|"opt-in"| S["agent-activity-store.py<br/>capture → record"]
    S -->|"resumen por lista blanca, redactado<br/>T-XX solo por usage-meter.py start/close<br/>CAS, sin reintento<br/>añadido a events.tail (sin releer el anillo)"| E[(".claude/agent-activity/events.json<br/>runs · ventanas · eventos<br/>500 / 256 KiB / 24 h")]
    E -->|"history() sin cerrojo"| A["panel_data.py → serve_panel.py<br/>api/actividad-runs<br/>api/actividad-run-key16 (≤ 64 KiB)"]
    A --> P(["agentes.html: runs + línea de tiempo<br/>index.html: actividad reciente"])
```

## 6c · Guardrails deterministas de `implementer` y `architect` (alcance de agente)

> Las guardias distribuidas usan un dispatcher global previo a la tool, por IDs nativos
> propios exactos del mapa generado. `native-guardrail.py` normaliza la mutación y aplica
> `guardrail-check.py`; un rol desconocido no adquiere restricciones por parecido del nombre.
> Claude ignora hooks del frontmatter de agentes de plugin; una copia local conserva su
> wrapper. El mapa no acredita origen del prompt ni sandbox efectivo. ADR-023 y regla 8 de
> CONVENTIONS; opt-out en `.claude/dev.json`.
> El launcher valida una única respuesta estructurada acotada. Sin evaluación
> válida, **falla cerrado para el rol protegido** (deniega `implementer` y `architect`)
> y conserva permisos normales, con aviso en el canal nativo, para cualquier otra
> identidad (ADR-023). Un deny completo se conserva ante fallos posteriores.

```mermaid
flowchart LR
    T["implementer/architect propios intentan una mutación<br/>Claude · Codex · OpenCode"] --> W["dispatcher previo<br/>native-guardrail.py + mapa de IDs"]
    W -->|"sin Python / timeout sin decisión / entrada > 64 KiB<br/>respuesta ausente o inválida / error del evaluador"| M(["rol protegido: ❌ deny (falla cerrado)<br/>otra identidad: aviso nativo<br/>+ exit 0 y permisos normales"])
    W --> G["guardrail-check.py pre-tool<br/>(dev.json → guardrails)"]
    G -->|"implementer: roadmap ≠ tasks.md<br/>ambos: docs/security-scan/**"| D(["❌ deny + razón:<br/>«solo tasks.md; el plan lo cambia planner»"])
    G -->|"implementer: HEAD en main/master<br/>+ escritura fuera del ledger"| D2(["❌ deny: «trabaja en feature/<slug>»"])
    G -->|"git push --force · branch -D<br/>checkout main desde feature<br/>rm -rf / ~ .git<br/>commit sin verify / override core.hooksPath"| D3(["❌ deny + cómo proceder"])
    G -->|"architect: fuera de design.md<br/>o del enlace design en spec/plan"| DA(["❌ deny: conserva el alcance de diseño"])
    G -->|"ambos productores: Write/Edit directo<br/>docs/knowledge/**"| DM(["❌ deny: usa el servicio de memoria<br/>conserva el legado"])
    G -->|"todo lo demás"| A(["✅ sin deny, exit 0<br/>(flujo normal de permisos)"])
    D & D2 & D3 & DM & DA -.->|"lee la razón, cambia de fichero/rama"| T
```

La regla `git` protege los IDs propios exactos de `implementer` y `architect`.
Consume valores de opciones, incluidos prefijos largos unívocos, y respeta
`--` antes de rutas; no trata mensajes como flags. `--verify` o
`--no-no-verify` posterior restaura la verificación y `--amend` por sí
solo pasa esta comprobación. Un override de `core.hooksPath` requiere revisión
explícita; cambiar su ruta no siempre implica desactivar hooks.

La gramática reconoce asignaciones literales y wrappers `env -i` o
`--ignore-environment`; `-u NAME`, `-uNAME` o `--unset=NAME`; `-C DIR` o
`--chdir=DIR`; `command -p`; `exec -a NAME`, `-c` o `-l`. Analiza opciones
Git `-c` y `--config-env` contra una LISTA BLANCA (`user.name`, `user.email`,
`core.quotepath`, `commit.gpgsign` (solo a verdadero), `init.defaultBranch`, `color.*`, `advice.*`;
cualquier otra clave se deniega), clasifica `git config` en lectura o escritura
(solo escribe claves de la lista blanca, sin `--file`/`--blob`, sin renombrar ni
borrar secciones) y deniega las variables `GIT_*`, `HOME` y `XDG_CONFIG_HOME`
cuando la orden ejecuta git (en el mismo segmento o exportadas antes). Compara el nombre base del ejecutable sin distinguir
mayúsculas, incluidos nombres Windows con `.exe`.

El guardarraíl frena los errores de un agente honesto; no es un sandbox. El cuerpo de
un heredoc se analiza siempre como órdenes (salvo las dos formas exactas de
`git commit` con mensaje) y se desenvuelven `timeout`, `nice`, `stdbuf`, `time`,
`setsid`, `sudo`, `flock`, `env -S` y `xargs` con una sola implementación (también con
el valor de la opción separado, p. ej. `timeout --kill-after 5 30`; una opción
desconocida de un envoltorio con `git` se deniega, y `xargs … git restore|checkout|reset|clean|rm`
se deniega siempre). La forma exacta de `git commit` solo vale al empezar una sentencia
real (no tras un comentario) y si ninguna línea del cuerpo empieza por el delimitador.
Quedan fuera, por decisión del usuario, las
indirecciones deliberadas (variables como programa, código por stdin hacia un
intérprete, `find -exec`), los scripts que escriba el propio agente y los
ficheros de configuración editados a mano (ADR-023, ADR-007). Si no puede decidir
(plazo, entrada de más de 64 KiB, error), el lanzador deniega para `implementer`
y `architect` y conserva `continue` para el resto.

Cada orden conserva su propia decisión, también entre líneas. Comillas,
comentarios y continuaciones escapadas mantienen la separación entre flags
y texto. Se admiten clusters soportados y valores cortos pegados en wrappers,
como `exec -cl` y `env -C.`.

La recursión existente de shell `-c` y `eval` termina en profundidad 3.
No expande variables, resuelve aliases, abre scripts ni inspecciona
configuración Git externa. El dispatcher reconoce la tool PowerShell;
sus asignaciones y scripts quedan fuera de la gramática literal. No es
un sandbox; configurar
`{"guardrails": {"git": false}}` en `.claude/dev.json` desactiva la regla.

## 6d · Especialización por proyecto — personas y piezas propias

> El plugin sabe **cómo** trabajar y no sabe **dónde**. El proyecto se lo enseña de dos formas:
> **personas** (`.claude/personas/<tipo>.md`), que `task-brief.py` inyecta en el brief de las
> tareas con `- **Tipo**:`, y **piezas propias** escritas a mano en las carpetas nativas de cada
> runtime, que `project-pieces.py` descubre y `/work-context` selecciona. La especialización
> **lee** `docs/knowledge/` y **nunca escribe** en él. El antiguo *specialize* (generar y adoptar
> piezas) se canceló el 2026-10-27. Detalle: [`SPECIALIZATION.md`](SPECIALIZATION.md) ·
> [`PROJECT-EXTENSIONS.md`](PROJECT-EXTENSIONS.md).

```mermaid
flowchart LR
  subgraph MEM["🧠 Memoria — qué sabe el proyecto"]
    K["docs/knowledge/<br/>ADR · gotchas · lecciones · approved"]
  end
  subgraph ESP["🧬 Especialización — cómo se comporta aquí"]
    PE[".claude/personas/&lt;tipo&gt;.md<br/>(cascada: proyecto → catálogo → ninguna)"]
    PZ["piezas propias por runtime<br/>skills · agents · commands · MCP"]
    REG[".claude/pieces.json<br/>registro opcional, solo lectura"]
    INV["project-pieces.py · /work-context"]
  end
  subgraph CIC["⚙️ Ciclo — qué se construye"]
    T["tasks.md<br/>ledger canónico"]
  end
  PZ --> INV
  REG -.->|"propiedad por hash"| INV
  INV -->|"referencias en el brief"| T
  PE -->|"task-brief.py inyecta persona"| T
  K -.->|"knowledge-find.py: indicios"| T
  T -.->|"/retro: servicio propose → Curator"| K
```

## 7 · Configuración (una pasada con `/setup`)

```mermaid
flowchart LR
    A["/setup"] --> B[".claude/rates.json<br/>tarifa · tokens · jornada · ratios<br/>la leen evaluator, planner y jira-sync"]
    A --> C[".claude/confluence.json<br/>opt-in + destino"]
    A --> D[".claude/jira.json<br/>opt-in + política de jornada"]
    A --> G[".claude/dev.json<br/>tdd · worktree · subagentes · statusline<br/>revision.lenteSeguridad/lenteRendimiento ·<br/>tests.coberturaMinima<br/>(+ decisión constitución)"]
    A -.->|"opt-in 5-bis"| SL[".claude/settings.json<br/>statusLine → roadmap-statusline.sh<br/>(ruta absoluta)"]
    A --> H["docs/CONSTITUTION.md<br/>principios permanentes (opt-in)<br/>los leen TODOS los agentes;<br/>la lente A los hace cumplir"]
    C -.->|estado| E[".claude/confluence-state.json"]
    D -.->|estado| F[".claude/jira-state.json<br/>mapeo · imputado/día · banco"]
```

> **Comprobar la instalación:** `/doctor` lee todo esto (y los hooks, la statusline y el estado del trabajo) sin
> escribir nada y da un veredicto ✅/⚠️/❌ por línea con el arreglo al lado. Es la primera parada cuando un hook
> «no salta» o una skill no se activa; `/setup` la ofrece si ya hay config en `.claude/`.

```mermaid
flowchart LR
    Comprobaciones[Filas canónicas de doctor] --> Informe[Tablas y conteos completos]
    Comprobaciones --> Prioridad[Errores antes de avisos con arreglo]
    Prioridad --> Acciones[Hasta tres acciones con bloque y fila]
    Acciones --> Salida[La misma selección en JSON y Markdown]
    Informe --> Salida
```

Las acciones no ejecutan arreglos. Las líneas informativas se conservan en el
informe y no originan recomendaciones. Las capacidades opcionales activadas
pueden comprobar su backend con red acotada; el informe no acredita por sí solo
ejecución de hooks ni salud global.

El catálogo de `/plugin-catalog` sigue un flujo de lectura independiente:

```mermaid
flowchart LR
    Claude[Registro Claude] --> Panel[Inventario por runtime y evento]
    Codex[Registro Codex] --> Panel
    Catalogo[Catálogo JSON del adapter OpenCode] --> Adapter[Registros y supervisión OpenCode]
    Catalogo --> Panel
    Roles[Mapa central de roles] --> Panel
    Doctor[Doctor explícito con --panel-json] --> Proyeccion[Informe portable con fecha y alcance]
    Proyeccion -->|selección explícita| Panel
    Panel --> Vista[JSON con fuentes y límites]
    Panel -->|--export| Exportado["Copia estática file:// con las páginas que tienen datos"]
    Cartera["roadmap-dashboard: datos de cartera"] --> Panel
    Estado["/roadmap-status"] -->|"dashboard.md y export a docs/roadmap/panel"| Exportado
    Panel -->|--serve explícito| Servidor[Servidor loopback con acceso privado]
    Ledger[Ledger canónico tasks.md] --> Lector[local-read acotado]
    Lector --> Resumen[progress-report sobre texto]
    Resumen --> Redactor[Redactor canónico y campos públicos]
    Redactor --> Servidor
    Servidor --> Progreso[Vista de progreso con fecha de lectura]
    Accion[Buscar Ver Relaciones explícitos] --> Consulta[knowledge-view consulta local]
    Corpus[Legado y aprobado canónicos] --> Snapshot[Snapshot acotado y aprobación local]
    Snapshot --> Consulta
    Consulta -->|parser ranking relaciones y redacción| Servidor
    Servidor --> Memoria[Vista con estado versión evidencia y fuente]
    Servidor -->|ledger-view, solo lectura| Plan[Inicio · Iniciativas · Plan con kanban y gráficos]
    Servidor -->|--review-panel: summary| Resumen2[Estado de revisión por iniciativa]
    Servidor -->|POST api/review-open, puerta requested-review| Dueno[plan-review: recibos locales]
```

Un solo comando, dos modos. El servido tiene siete páginas (Inicio, Iniciativas, Plan, Agentes en vivo,
Memoria, Catálogo, Diagnóstico) con scripts vivos bajo CSP con nonce. El exportado es estático y sin red, y lleva
solo Inicio, Iniciativas, Plan y Memoria, si tienen datos; el catálogo, con `--with-catalog`. `roadmap-dashboard` calcula los datos de cartera y ya no
genera HTML; `/roadmap-status` delega la presentación en el panel (`docs/PLUGIN-PANEL.md`).

Inicio, Iniciativas y Plan proyectan la cartera y el ledger (`ledger-view.py`) en solo lectura. Con
`--review-panel`, el panel resume el estado de revisión de cada plan (`plan-review.py summary`) y puede
abrir una revisión desde la página Plan (`api/review-open`, siempre con la puerta `requested-review`):
es la única escritura del panel, sobre los recibos de `.claude/plan-review/`. El navegador nunca abre
`plan-ok` (eso es de `/dev-cycle`).

El panel no ejecuta doctor ni los hooks. Presencia y presupuestos declarados
no acreditan carga o ejecución; el stream de cierre OpenCode tiene su propio
contrato, sin heredar el timeout de teardown Codex.

Detalle de cada fichero: regla 9 de [`CONVENTIONS.md`](CONVENTIONS.md). Comportamientos del
conector Atlassian: [`atlassian-connector-notes.md`](atlassian-connector-notes.md).

> **Nota (Confluence):** si esta página se publica en Confluence vía `confluence-publish`, los
> diagramas Mermaid solo se dibujan si el espacio tiene una app/macro de Mermaid instalada; si no,
> se verá el código fuente del diagrama. En GitHub y editores compatibles se renderizan siempre.

> **Mantenimiento:** al añadir o cambiar un agente, comando o skill, actualiza el diagrama
> correspondiente de este documento (ver checklist de `CONVENTIONS.md`).


## Reconstrucción de memoria por generaciones

La consulta del grafo enlaza episodios por UUID o pertenencia de entidades a fuentes
vigentes confirmadas. El contenido extraído sigue declarado como derivado sin autoridad.

```mermaid
flowchart LR
    H[Hechos y entidades] --> U[UUID de episodio o pertenencia]
    U --> V[Grupo, versión y contenido confirmados]
    V --> D[Resultado derivado con fuente vigente]
```

El coordinador conserva snapshots y recibos, verifica corpus e historial y cambia la
publicación al final. Una interrupción conserva el grupo anterior; pasó la prueba real
acotada del servidor compatible. Los recorridos nativos y la aceptación global siguen pendientes.

```mermaid
flowchart LR
    S[Validar snapshot] --> B[Construir grupo aislado]
    B --> V[Confirmar corpus e historial]
    V --> P[Publicar generación activa]
    P --> A[Conservar grupo anterior]
    B --> R[Reanudar desde recibos propios]
    R --> B
```

## Lectura del estado nativo de Codex

El lector compartido consulta el estado y entrega JSON saneado. Su plazo de
6.000 ms (`CUSTOM_AGENTS_CODEX_QUERY_TIMEOUT_MS` lo sube, de 1.000 a 60.000)
corre desde que el worker está listo y se recorta al tope exterior (límite +
3 s, mínimo 7 s) menos 2 s de reserva para la limpieza: con un worker lento la
consulta expira antes, en vez de recibir el SIGKILL a mitad de la limpieza. El helper que lanza `/doctor` (10 s de tope) descuenta su propio arranque: tope exterior = 8 s − arranque (mínimo 3 s) y límite = ese tope − 3 s. Una
salida recibida fuera de plazo se descarta y produce `unknown` con
`cli-timeout`; en Windows el árbol de la CLI se mata con la raíz viva
(`taskkill /T`, sin esperar al barrido de respaldo) y solo cuentan los procesos nacidos tras el lanzamiento; con la raíz ya muerta, el barrido por identidad corre fuera del job del worker
(`cmd /c start /b`) y sobrevive a su salida. Esta
lectura no cambia la configuración del proyecto.

OpenCode 2.0.12 sobre el candidato actual ha confirmado carga, contexto,
escritura/post-tool, captura/replay de dos loops y actividad opt-in de
fin de ejecución con proveedor local controlado. La actividad observada
no prueba liveness ni todos los agentes; las guardias por rol nativas y
aprobación humana por UI todavía requieren aceptación específica.


La guardia de memoria de ambos productores deniega herramientas de escritura directa en `docs/knowledge/`, incluidos ADR e índice legado, approved y candidatos. El conocimiento nuevo se propone con `knowledge-curation.py`; journal e índices conservan sus servicios. El opt-out explícito y los agentes ajenos al mapa no cambian. [Evidencia nativa y límites](roadmap/2026-10-07-catalog-capabilities/testing/native-memory-guard90-status.md).


La actividad opt-in de OpenCode recibe el inicio de ejecución con su registro propio; la captura SessionEnd conserva únicamente end/idle. La prueba nativa observa el inicio mientras el proveedor espera, con prompt intacto y cero envelopes prematuros, y después el fin. La señal reciente no prueba liveness ni colección completa. [Evidencia](roadmap/2026-10-07-catalog-capabilities/testing/native-activity103-status.md).

```mermaid
flowchart LR
  Start["OpenCode: session.execution.started"] --> Activity["ActivityObserved: opt-in metadata"]
  End["OpenCode: execution end / idle"] --> Activity
  End --> Capture["SessionEnd: canonical capture"]
  Activity --> Store["Shared activity owner / recent signal"]
  Store --> Panel["Panel: observed time and scope"]
```


El inventario de hooks valida vocabularios exactos distintos: ActivityObserved incluye execution.started y SessionEnd no. La revisión del dueño local mantiene cerradas sus dependencias; una mutación de red sigue detectándose. [Evidencia](roadmap/2026-10-07-catalog-capabilities/testing/activity-catalog-closure114-status.md).


## Categorías y plantillas del proyecto

Los workflows [W-28 a W-30](guides/knowledge-categories.md) explican cómo crear
categorías humanas, de agentes o mixtas. `knowledge-category-template` prepara
plantilla y contrato; `/knowledge-category-check` revisa originales sin cambios.
Solo una propuesta explícita crea candidatos mediante `knowledge-curation.py`.

```mermaid
flowchart LR
  Finalidad --> Plantilla[Plantilla y contrato del proyecto]
  Plantilla --> Original[Documento en la carpeta de entrada]
  Original --> Check[knowledge-category-check]
  Check -->|propuesta explícita| Pending[Candidato pendiente]
  Pending --> Curator[knowledge-curator]
  Curator --> Approved[Conocimiento aprobado]
  Approved -->|publicación autorizada| Backend[Servicio externo del proyecto]
```

El origen declarado se conserva durante la revisión; no autentica a la persona
ni concede permisos. Cada categoría decide sus destinos con el routing existente.

## Perfil lite

El perfil efectivo se resuelve antes de despachar. Lite es un preajuste de
`subagentes` (`subagentes: true`, sin paralelismo): carga el núcleo, las referencias
cuyas condiciones siguen activas y el preajuste de `phase3-subagents.md`. Cada tarea se despacha en secuencia al `implementer` nativo, cuya
guardia no aplica al hilo principal. Cada revisor mantiene un contexto fresco propio.

```mermaid
flowchart LR
  Config[dev.json perfil lite] --> Resolver[execution-profile.py]
  Resolver --> Brief[Brief completo hasta 6000]
  Resolver --> Writer[Writer obligatorio]
  Brief --> Implementar[implementer nativo en secuencia]
  Implementar --> A[Revisor A fresco]
  A --> B[Revisor B fresco y lentes condicionales secuenciales]
  B --> QA[qa-gate y cobertura]
  QA --> KG[Knowledge Gate]
  Brief -->|no cabe| Ajustar[Sin despacho: dividir tarea]
```
