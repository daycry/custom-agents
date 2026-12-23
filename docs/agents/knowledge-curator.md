# Documentación del agente `knowledge-curator`

[English](../en/agents/knowledge-curator.md) · **Español**

Único agente que **aprueba, rechaza o pide cambios** sobre conocimiento propuesto bajo
`docs/knowledge/candidates/`, y el **único dueño del juicio y las transiciones** a `docs/knowledge/approved/`
(`ADR-018`, `knowledge-services` T-04). El veredicto de contrato (evidencia mínima, `fuentes`,
`tags`, lista negra, token de `estado`) **no es una impresión**: lo da un script determinista con
exit code.

```mermaid
flowchart LR
    IN["servicio propose<br/>pending + SHA · sin estado"] --> P2["curator decide<br/>categoria EXACTA"]
    P2 --> GATE{"curator-gate.py<br/>--decision approve"}
    GATE -->|"juicio resuelto + contrato válido"| APPLY["servicio apply<br/>SHA original + motivo + metadata"]
    APPLY --> OK["destino verificado<br/>intención + recibo / recover"]
    GATE -.->|"errores"| NC["needs_changes / rejected<br/>(o pregunta al usuario<br/>si es contradiccion/alto impacto)"]
    style OK fill:#e8f5e9,stroke:#81c784
    style NC fill:#fdecea,stroke:#ef9a9a
```

---

## 1. Entrada y salida

- **Entrada:** candidatos bajo `docs/knowledge/candidates/{pending,needs_changes}/`
  (propuestos mediante el servicio compartido por los productores) y el índice de
  `docs/knowledge/approved/` junto al legado aceptado pertinente (contradicciones/duplicados). `rejected/` es
  **terminal** (gap 49/67 de la revisión de dos lentes de la Fase 2): una vez ahí, un candidato
  solo admite `--decision reject` (idempotente) — el curador no lo vuelve a leer para `approve`
  ni `needs_changes`, y el disparador de la Fase 4-bis de `/dev-cycle` tampoco reacciona a
  `rejected/**` (`commands/dev-cycle.md`).
- **Salida:** decisiones persistidas por `agent-kits/shared/knowledge-curation.py apply` sobre
  candidates/approved, con intención y recibo. Curator no mueve/escribe a mano ni modifica
  incidentalmente legado; no exporta a backend ni toca roadmap. Needs changes conserva
  propuesta/motivo, sin editar en sitio; rejected es terminal.

## 2. Cómo funciona

Los enlaces YAML simples admiten listas en bloques e inline, con o sin comillas
coincidentes en sus valores. Conservan los mismos IDs y la validación de evidencia
y relaciones. Las comillas mal formadas no se corrigen para aceptar un enlace.
El [contrato de recuperación local](../roadmap/2026-10-07-catalog-capabilities/comparisons/memory-local-recovery-contract.md)
incluye su regresión y conserva la separación entre autoridad heredada y aprobación.

Carga la taxonomía del proyecto (`.claude/knowledge-services/taxonomy.json`, o el default del
plugin) con `agent-kits/shared/knowledge-schema.py` y el índice de lo ya aprobado con
`agent-kits/shared/knowledge-index.py`. Decide la **categoría exacta** de cada candidato (un
`folder` puede servir a varias categorías — p. ej. `PATTERN` y `GOTCHA` comparten `gotchas/` en el
default del plugin — así que solo el Curator, que conoce la categoría con la que aprueba, puede
comparar la evidencia contra el `min_evidence` correcto; delegado desde el **gap 3** de la revisión
de dos lentes de T-01/T-02: el índice exige id/version/category/estado final y valida forma,
pero no acredita juicio semántico ni aprobación humana).

Ejecuta `agent-kits/knowledge-curator/curator-gate.py <candidato.md> --decision approve|reject|needs_changes
[--category KEY] --root . --json` por cada candidato. `approve` exige el contrato completo:
`evidencia` presente y con rango ≥ `min_evidence` de la categoría exacta, `fuentes` no vacía,
`tags` en forma `clave:valor`, sin términos de la lista negra (`taxonomy.json` → `denylist`), y
`estado` (si se declara) solo con el token en español **`aprobado`** —nunca
`approved`/`pending`/`needs_changes`/`rejected`, que son nombres de carpeta del flujo de
candidatos, no valores de `estado` (delegado desde el **gap 34** de la revisión de dos lentes de
T-02: el mismo token que exige `knowledge-index.py` sobre `approved/`); y sin colisión con
`approved/` (**gap 50**: ni un `id` ya indexado ni un fichero con el mismo nombre en la carpeta
destino). `reject`/`needs_changes` **no corren nada de eso** (**gap 58**): ni evidencia, ni
`fuentes`/`tags`, ni lista negra, ni el token de `estado`, ni siquiera exigen que `category` esté
declarada (**gap 53** — si falta, se dictamina igual con solo un `aviso` no bloqueante); una
`category` **inválida** (declarada pero inexistente en `taxonomy.json`) sigue siendo error de uso
en las tres decisiones. El candidato, además, debe vivir bajo
`docs/knowledge/candidates/{pending,needs_changes,rejected}/` del `--root` (**gap 48**,
contención por `realpath`): cualquier otra ruta es un error de uso, no un candidato.

El gate **no mueve ficheros ni detecta contradicciones semánticas**: eso es juicio del agente. Ante
una contradicción con una entrada ya `approved/` o legado aceptado pertinente, o un candidato de **alto impacto** (afecta a 2+
piezas, o reescribe una decisión ya tomada), el Curator **pregunta al usuario** antes de decidir —
nunca resuelve solo.

## 3. Contrato de aprobación (`curator-gate.py`)

| Entrada | Salida | Exit codes |
|---|---|---|
| ruta del candidato + `--decision` + categoría (frontmatter o `--category`) + `--root` [+ `--id`] | `{decision, categoria, errores[], avisos[]}` (`--json`) o texto | `0` decisión permitida · `1` con errores bloqueantes (solo en `approve`) · `2` uso/taxonomía inválida/candidato inexistente/`rejected/` con decisión distinta de `reject` |

La guarda de colisión de `id` (gap 68 de la revisión de dos lentes de la Fase 2) compara el `id`
del frontmatter — o, si no lo trae, el que se le vaya a asignar vía `--id <el-id>` — contra el
índice de `approved/`; si el candidato no declara `id` y tampoco se pasa `--id`, el gate **no
bloquea** pero añade un `aviso` (`avisos[]`, no `errores[]`) de que la colisión de id no se ha
comprobado. `--id` se valida antes de usarse (gaps 75/79): en blanco (`--id "   "`) es error de
**uso** (`exit 2`); debe tener forma `[A-Za-z0-9._-]+` y empezar por el `id_prefix.` de la
taxonomía; y si el frontmatter YA trae `id` y `--id` es un valor **distinto**, es un error
bloqueante (`exit 1`, `errores[]`) que nombra los dos — el gate ya no descarta `--id` en silencio
quedándose con el del frontmatter. La lista negra (`denylist` de `taxonomy.json`) pliega acentos en
ambos lados de la comparación (`conversación` casa con el término `conversacion` y viceversa, gap
64), acepta términos de varias palabras separadas por espacio, guion o guion bajo (`chain of
thought` ≡ `chain-of-thought` ≡ `chain_of_thought`, gap 66/80) y solo exige límite de palabra en el
lado del término que empieza/termina con un carácter de palabra (`TODO:` dispara aunque le siga
`limpiar` sin espacio, gap 65) — el límite izquierdo es además más estricto que "no letra": solo
dispara tras inicio de texto, espacio o puntuación de apertura de frase, nunca tras un separador de
ruta/URL sin espacio (`https://x/TODO:1234` no dispara, gap 77), y el separador flexible entre
palabras no cruza una frontera de lista markdown (`codigo\n- duplicado` no dispara, gap 78).

Ver `agent-kits/knowledge-curator/README.md` para el detalle del contrato y
`agent-kits/knowledge-curator/test_curator_gate.py` para los casos cubiertos.

## 4. Relación con el resto de la cadena

- **Productores proponen, nunca aprueban.** Architect/planner/implementer/debug-root-cause/qa/documenter,
  retro y bridge solicitan `propose`; el servicio persiste y Curator juzga. Design/revisión/QA,
  Gold y repetición son evidencia. Retro posterior al Gate entrega handoff o deja ruta/ID pendientes.
- **`/dev-cycle` Fase 4-bis "Knowledge Gate" (T-06)** invoca al Curator sobre los candidatos de una
  iniciativa **después** de QA verde y `documenter`, con **omisión honesta** si no hay candidatos.
- **Autoridad sobre el canon aprobado.** El Curator decide qué entra en `approved/`.
  La publicación externa corresponde a `knowledge-sync.py`, que entrega al adaptador
  únicamente entradas aprobadas y autorizadas por `routing.<id>` en `taxonomy.json`.
  La captura opcional del journal y los hitos usa `episodic-sync.py` con su propia
  autorización y deja intacto el canon (E18 y E69 de `docs/agents/CONTRACTS.md`).

## 5. Guardrails

Los contratos opcionales de categoría exigen `required_metadata`,
`required_sections` con contenido y un origen declarado compatible con
`allowed_producers`. La plantilla del
proyecto ayuda a redactar; no sustituye esta comprobación ni la aprobación.
`content_origin` y `proposed_by` son declaraciones, no identidades autenticadas.
La corrección final conserva sus valores originales aunque los omita; no puede
cambiarlos. Los workflows [W-28 a W-30](../guides/knowledge-categories.md) explican
la preparación y revisión de categorías humanas, de agentes y mixtas.

- **Propuesta, juicio y persistencia separados.** Productores solicitan `propose`; Curator
  decide y solicita `apply_decision` ligado al SHA. Sólo el servicio persiste/transiciona.
  No hay fallback Write/Edit si falta el bundle. El gate sigue de solo lectura.
- **El gate decide el contrato, el agente decide el juicio.** Nunca aprueba con `errores != []`.
- **Sin exportación ni roadmap.** Fuera de `docs/knowledge/**`, no toca nada.

## Contexto técnico común

Aplica `agent-kits/shared/capability-check.md` con tu rol y el paquete/áreas de
la tarea. La selección comparte criterios y escenarios del ledger; consulta
solo mapas/referencias pertinentes. Stack-practices consolida PHP/CodeIgniter,
Python y React. Los métodos, artefactos y puertas del rol conservan su dueño.
Sin selector o guía disponible, avisa del límite y continúa con el contrato de
la tarea; no confundas selección con ejecución, tools o permisos.

## Persistencia compartida (Bloque 23; aceptación pendiente)

Todas las operaciones del servicio devuelven `(resultado, código)` con `status`, `errores`,
`avisos` y rutas relativas verificadas: 0 operación confirmada; 1 contrato rechazado;
2 uso/dependencia/IO no verificable. La CLI ofrece salida JSON y `--root <proyecto>`.

- `propose(root, filename, text, producer=...)`: Markdown por stdin en CLI `propose
  --filename <nombre.md> --producer <rol>`; redacta antes de crear pending sin estado,
  no sobrescribe nombres existentes y devuelve SHA de bytes finales.
- `apply_decision(root, candidate, decision, expected_sha256=..., metadata=None,
  replacement_text=None, reason=..., decider="knowledge-curator")`: CLI `apply <ruta-relativa> --decision
  <decisión> --expected-sha256 <sha> --reason <motivo> [--metadata-json <objeto>] [--replacement-stdin]`.
  SHA y motivo obligatorios; approve exige id válido/prefijado, categoría exacta, versión
  inicial 1, evidencia/fuentes/tags y estado aprobado finales. Errores de índice/colisión bloquean.
- `inspect_reference(root, candidate, expected_sha256, *, operation_id=None)`:
  observación de solo lectura usada por `/work-resume` para asociaciones explícitas
  del ledger. No decide ni persiste; no limpia staging ni recupera. Un recibo completo
  no certifica QA ni cuerpos approved vigentes. No añade un subcomando CLI.
- `recover(root, operation_id, decider="knowledge-curator")`: CLI `recover <operation-id>`.
  Recupera intención existente sin nuevo juicio ni aprobación de contenido cambiado; fuente
  modificada no se elimina y fallo queda pendiente visible.

- `recertify(root, id)`: CLI `recertify <id>`. Para una entrada ya en `approved/` **sin recibo** (anterior
  a los recibos) propone un candidato en `pending/` con el mismo id, nombre, cuerpo y frontmatter (salvo
  `estado`, que se retira, y `recertifica_sha256: <hash de la entrada>`, que se añade). Conserva el
  `content_origin` y el `proposed_by` de la entrada; si no los declara, no se los atribuye. El curador lo
  juzga por la vía normal: `curator-gate.py` no da colisión de id ni de nombre y `apply approve` no escribe
  `approved/`: comprueba que la entrada sigue con esos bytes, que id, cuerpo y frontmatter certificable
  (`fuentes`, `tags`, `category`, evidencia, origen…) coinciden y que pasa las reglas de aprobación, retira el
  candidato y deja el recibo. No admite metadatos ni `--replacement-stdin`.
  - **Quién decide.** Las comprobaciones viven en el gate y en `apply`, no en `recertify`: un candidato escrito
    a mano con `recertifica_sha256` pasa por las mismas puertas. `already_certified` (la entrada ya tiene recibo:
    no hay segundo recibo) y `changed_after_certification` (la entrada se editó fuera del servicio tras su
    recibo) bloquean en los tres sitios.
  - **Decisión de seguridad.** Una entrada editada a mano tras su recibo **no se recertifica**, ni siquiera con
    una señal para el curador: aprobar su recibo la blanquearía y el diff lo vería quien ya confía en el
    servicio. La vía correcta es revertir la edición o proponer el contenido como entrada nueva por `propose`.
    Un cambio de metadatos certificables en una recertificación también va por la propuesta normal.
  - **Final de línea y BOM.** El hash de una recertificación (`recertifica_sha256` y el `target_sha256` de su
    recibo) ignora CRLF frente a LF y el BOM, para que un recibo sobreviva a `autocrlf`. Los recibos
    anteriores guardan el hash de los bytes crudos y siguen valiendo: se aceptan ambas formas. El adaptador de
    Kairos compara con la misma huella normalizada.
  - Otros rechazos: `not_found` (id inexistente) y `recertify_body_changed` (la redacción cambiaría el cuerpo).
    Sin esta operación no hay otra vía para dar recibo a una entrada antigua.

Sólo `approve` admite `replacement_text` (CLI `--replacement-stdin`): una corrección final
redactada y validada, conservando el original y ambos hashes en la intención. No edita
approved ni cambia candidatos en sitio para needs_changes/reject.

La intención inmutable vincula bytes originales/finales y política/taxonomía. Se publica
destino sin sobrescritura, se verifica y sólo después se retira fuente exacta y se registra
recibo final. Approved puede ser visible antes del recibo; no hay atomicidad multiarchivo.
Curator devuelve candidate/SHA originales, operation-id y recibo al dueño del
ledger según `knowledge-write.md`; sólo ese dueño registra la asociación para
retoma. No amplía el permiso de Curator sobre roadmap.
El cerrojo es cooperativo, no excluye editores externos; decider declarado no autentica actor
ni garantiza sandbox. Legado mantiene bytes/estados/autoridad sin migración/reaprobación.
Fecha/score/ranking no resuelven contradicción; Constitución prima y conflicto/alto impacto
requieren resolución humana trazada. Sin servicio, informa pendiente. Aceptación nativa y de
implementación pendientes. [Contrato](../roadmap/2026-10-07-catalog-capabilities/comparisons/memory-curation-contract.md).

## Contexto y lecturas

Aplica la [disciplina compartida](../../agent-kits/shared/read-discipline.md):
reutiliza navegación vigente, consulta fuentes pertinentes y conserva todos los
criterios y gates del rol. Los recibos no sustituyen análisis, aprobación o tests.
[Medición y ejemplos](../TOKEN-EFFICIENCY.md).
