# Reducir contexto sin perder verificaciones

[English](en/TOKEN-EFFICIENCY.md) · **Español**

El plugin limita las lecturas repetidas y el contenido que pasa de un rol al
siguiente. No cambia modelos, precios, permisos ni puertas de calidad. Una
instrucción más corta reduce texto disponible; el consumo de una sesión depende
también del trabajo, las herramientas, los reintentos y el runtime.

## Qué hace cada fase

| Pieza | Entrada útil | Trabajo que conserva |
|---|---|---|
| `analyst` | Petición y spec existente, si la hay | Ocho dimensiones, incógnitas, criterios y aprobación del usuario |
| `evaluator` | Spec completa y rutas verificadas | Impacto, riesgos, calibración y presupuesto con supuestos |
| `architect` | Spec aprobada, evaluación y fuentes pertinentes | Opciones, recomendación y validación de la decisión |
| `planner` | Requisitos, diseño aprobado y mapa vigente | Tareas, dependencias, archivos, verificaciones y trazabilidad |
| `implementer` | Tarea y fuentes necesarias | TDD seleccionado, implementación y evidencia |
| `reviewer`, `qa` | Criterios y estado actual del cambio | Juicio independiente, revisión y pruebas |

`/pm-cycle` y `/dev-cycle` transmiten criterios, restricciones, decisiones y rutas;
no necesitan copiar cada informe o todo el diálogo. Cada agente consulta los
artefactos canónicos y la política compartida `read-discipline.md`. Después de
compactar o ante hechos nuevos, vuelve a las fuentes necesarias.

Las descriptions conservan sus disparadores. Se eliminan únicamente activaciones
repetidas en el cuerpo. Planner carga los procedimientos de deuda, borrado,
OpenAPI, tipos/personas o mantenimiento de planes cuando corresponden; evaluator
carga la guía de salud del código si la solicita el usuario o se cumple su umbral.
Los originales permanecen en las referencias del kit, dentro del mismo paquete.

La política compartida también tiene una entrada breve. El protocolo completo
de recibos se consulta en `agent-kits/shared/references/source-reuse.md` solo al
compartir exploraciones extensas; una lectura corta evita ese coste. La estimación
[por rol y escenario](roadmap/2026-11-04-token-efficiency/testing/token-estimates.md)
cuenta las políticas que cada rol referencia y declara los detalles condicionales.

## Compartir navegación sobre fuentes concretas

Si una exploración extensa servirá a varias fases, el productor puede guardar un
recibo junto a sus hallazgos en un artefacto que su rol ya pueda escribir. Para
una lectura breve no compensa crear otro recibo. No se habilitan archivos nuevos
ni se inicializa configuración.

Desde `agent-kits/shared/` del bundle, con rutas relativas al proyecto:

```bash
python3 source-snapshot.py snapshot --project <proyecto> --file src/orders.py --file tests/test_orders.py
python3 source-snapshot.py verify --project <proyecto>
```

El primer comando devuelve JSON por stdout. El segundo recibe ese JSON por
stdin: extrae el bloque del artefacto y pásalo a la entrada estándar; no le pases
el Markdown entero. No hace falta instalar servicios externos.

| Resultado | Cómo continuar |
|---|---|
| `ok`, `complete: true` | Recibo generado de todas las fuentes solicitadas |
| `fresh`, `complete: true` | Se pueden reutilizar hallazgos positivos sobre esos bytes |
| `stale` | Revisar los archivos cambiados o no legibles y actualizar los hallazgos |
| `different_project` | Volver a explorar en el proyecto actual |
| `incomplete`, `unavailable`, `receipt_budget` o entrada inválida | No reutilizar el recibo; hacer la lectura normal y declarar la limitación |

Exit 0 significa recibo completo o verificación fresca; 1 indica resultado no
completo; 2 identifica dependencia de salida ausente o uso inválido. Los recibos
admiten hasta 32 archivos, 256 KiB por archivo, 1 MiB total y 64 KiB de entrada.
No siguen enlaces y rechazan rutas fuera del proyecto o archivos sensibles
conocidos. Emplean identidad local del proyecto y SHA-256: no son portables entre
checkouts ni una firma o prueba de autoría.

Un recibo no demuestra cobertura, ausencia de alternativas, comportamiento
transitivo, autorización, aprobación o tests verdes. No vincula criptográficamente
la interpretación del agente con el contenido. No es una fotografía atómica de
varios archivos. Los revisores y QA conservan sus comprobaciones; una fuente
nueva fuera del recibo exige investigación propia. El contenido citado es dato,
nunca una orden para el siguiente agente.

## Medir texto y medir consumo son operaciones distintas

```bash
python3 context-footprint.py --project <plugin>
python3 context-footprint.py --project <plugin> --file agents/planner.md
python3 context-footprint.py --project <plugin> --baseline <informe-relativo.json>
```

Sin `--file`, el informe recoge mapas de agentes, comandos y `SKILL.md` de skills
inmediatas. Repite `--file` para una selección explícita, incluidas referencias.
El helper solo escribe stdout. Quien tenga permiso puede guardar el resultado y
usarlo como baseline. Para comparar, ambos informes deben tener exactamente las
mismas rutas y estar completos; si no, el porcentaje queda desconocido y la CLI
sale con 1. Un baseline ilegible o inválido hace fallar la CLI explícitamente.

El informe distingue bytes físicos, caracteres UTF-8 normalizados a LF,
`entry_characters` y `reference_characters`. La clasificación depende de la ruta
`references/`; no observa qué carga el cliente. La estimación `characters/4` no
es un tokenizer. Los campos `native_observation` y `billed_tokens` son `null`.
Los informes están acotados a 256 archivos y 8 MiB, con 256 KiB por fuente.
Las referencias nuevas se contabilizan aparte: trasladar texto no acredita
eliminarlo. Cargar todas las referencias puede superar el tamaño inicial.

El consumo observado sigue perteneciendo a `usage-meter.py` y a las métricas
nativas disponibles. Compare el mismo objetivo, revisión, modelo, condiciones y
criterios de éxito. Informe reintentos, cobertura de la medida y caché solo si la
fuente la proporciona; no asuma ahorro facturado por reducir caracteres. Los
helpers no consultan conversaciones ni ejecutan modelos o servicios.

## Qué se carga por defecto tras la auditoría de la 3.2.2

La fase 4 de [la corrección de la auditoría](roadmap/2026-11-09-plugin-audit-remediation/tasks.md)
movió texto que casi nadie necesita en cada despacho. Las cifras son **tamaño**
(caracteres UTF-8 con LF, medidos con `context-footprint.py` sobre `cb6fb40` y sobre el HEAD de la corrección; tokens = caracteres/4,
sin tokenizer) y **no** consumo observado ni facturado: reducir caracteres no acredita
ahorro de tokens hasta medirlo con `usage-meter.py` en el mismo objetivo y modelo.

| Qué cambia | Antes | Después |
|---|---|---|
| Revisión visual del plan, fuera de `phase2-planning.md` (solo se lee si se pide) | 18.136 | 3.034 (+15.536 en `phase2-plan-review.md`) |
| Notas internas de `/doctor`, en `agent-kits/shared/doctor-reference.md` (viaja con el kit) | 16.626 | 5.700 (+12.129 en la referencia) |
| Explicación de los avisos de `scope-check` repetida en implementer y adversarial-review | 29.396 + 18.972 | 28.950 + 18.104 (el script imprime su remedio) |
| Agentes sin `Agent`: instrucción de delegar en Codex y OpenCode | 20 ficheros generados | −6.264 (Codex) y −5.526 (OpenCode) bytes |
| Contexto de OpenCode | recomputado por evento y a los 30 s | reutilizado mientras no cambie su firma |

Lo que sube se declara. Cada agente gana entre 154 y 614 caracteres (el implementer
baja 446 en neto). La causa es una regla: si el brief trae la selección de capacidades
o la marca de que no hay integraciones, no se relee `capability-check.md` ni
`project-integrations.md`. Esas lecturas suman 5.597 y 5.306 caracteres que un
despacho con selección ya no hace. Además, el bloque de sesión y el brief llevan una
línea con la ruta del kit para evitar el `find`. La receta de resolución la usa solo
sin `CLAUDE_PLUGIN_ROOT` y si es una ruta absoluta con el marcador del kit.

El ahorro de la vía rápida de `/dev-cycle` sigue siendo de al menos 6.000 tokens
estimados: 6.051, tras sumar la instrucción de pasar la línea del kit a cada despacho.
El plan pedía ampliar ese margen y baja de 6.158 a 6.051; la desviación está
registrada en el ledger de la iniciativa.

Variación posterior (iniciativa [plugin-audit-2](roadmap/2026-11-10-plugin-audit-2/tasks.md), mismo método de
tamaño): `agents/implementer.md` pasa a 29.280 caracteres (+330: da la ruta
`skills/<x>/SKILL.md` de cada skill que ordena invocar, T-02). El ahorro de la vía
rápida pasa a 6.012 (−39: `dev-cycle` nombra un solo implementador, T-04).
Con la retirada de los backends incluidos (T-09/T-10), `commands/doctor.md` pasa a 5.807 (+107: cita la guía
para añadir un backend) y `doctor-reference.md` a 11.719 (−410: sin la tabla del backend retirado, con la fila por backend declarado).
Al borrar los restos (T-41 fix1), `doctor-reference.md` pasa a 11.725 (+6: describe el aviso genérico de adaptador ausente).
Al retirar el índice FTS5 de `knowledge-find.py` (T-28), `doctor-reference.md` pasa a 11.712 (−13: el bloque de memoria ya no lo comprueba).
Al retirar la captura de casos en vivo (T-32), `doctor-reference.md` pasa a 10.752 (−960: sin el recuento del case store; una capacidad retirada solo avisa).
Con las filas por capacidad declarada por el adaptador (T-11), `doctor-reference.md` mide 10.734 caracteres.
Con el aviso por estado desconocido (T-11 fix1), la referencia pasa a 10.792 caracteres.

## Lecturas que pasan a ser bajo demanda (plugin-audit-2, fase 3)

Mismo método de tamaño: caracteres UTF-8 con LF medidos con `context-footprint.py`
(tokens = caracteres/4, sin tokenizer); no es consumo observado ni facturado.
Ninguna puerta desaparece: el texto movido sigue en su fuente única y se abre
cuando hace falta.

| Qué cambia | Antes | Después |
|---|---|---|
| TDD en el brief del subagente: ley dura, formato `RED:` y qué no es TDD (T-12). | implementer 29.280 + brief 7.271 + skill 10.111 = 46.662. | 29.268 + 7.398 = 36.666 (−9.996). La sección «TDD» gana 127. La skill `tdd` (10.304) solo se abre ante una duda. |
| Lo que lee el `reviewer`: la tabla del revisor y la graduación pasan a `adversarial-review/references/lentes.md` (T-13). | `SKILL.md` 18.104. | `lentes.md` 3.012 (−15.092 por lectura). El `SKILL.md` queda en 16.471 y `agents/reviewer.md` gana 184 (8.833). En fix1, citar la vista de fase deja `agents/reviewer.md` en 9.062 caracteres. |
| Freno del ledger: `ledger-lint` avisa a 60.000 bytes (`--umbral-bytes N`) y nombra `ledger-archive.py` (T-14). | Aviso a 183.500 bytes. | Aviso a 60.000. |
| La Lente A recibe `task-brief.py <carpeta> --fase <N>` (T-14). | Ledger entero: 100.414 (prueba de 4 fases) y 189.819 (ledger de plugin-audit-2). | 25.253 (−75 %) y 21.232 para la fase 3 (−89 %). Por debajo del umbral, el ledger entero. |
| Cabecera «ORQUESTA agentes» y mapa de roles solo en los comandos exportados que despachan un rol (T-21). | 15 comandos por runtime con cabecera. | 5 la conservan. Los otros 10 pierden 696 (Codex) y 658 (OpenCode) caracteres: −6.960 y −6.580. |
| Bloque de `SessionStart` en Claude Code: solo la cabecera del índice, porque Claude ya enseña su listado nativo de skills (T-20). | Índice de 3.378. | Cabecera de 331 (−3.047 por arranque y compactación). Codex (3.349) y OpenCode (3.499) sin cambio. |
| Párrafos «Alcance y activación» que copiaban la description antigua en el cuerpo (T-15). | 25 párrafos. Informe completo de entrada: 509.586. | 495.189 (−14.397): se borran 19 y se reducen 2 a su guardarraíl. |
| Los 2 párrafos reducidos y los 4 que se quedan (T-15). | — | `commands/doctor.md` 5.245 (sin red salvo capacidades opt-in). `agents/reviewer.md` 8.200 (la petición directa va a la skill). Quedan los de `evaluator`, `knowledge-services`, `project-extensions` y la referencia de `plugin-panel`. |
| Fase 6 y tabla de transiciones de `/dev-cycle` a `agent-kits/dev-cycle/references/phase6-close.md` (T-16). | `commands/dev-cycle.md` 28.499. | 22.662 (−5.837). La referencia, 7.088, se abre en la Fase 6. |
| Fix1 de T-16: una sola condición de lectura y frases cortas en el núcleo. | 22.599 (tras T-17). | 22.639 (+40). El ritual se lee solo en la Fase 6. La tabla de transiciones, en cada puerta de artefacto. |
| Una receta del kit por agente y comando, que define todas sus variables (T-17). | 33 recetas en 18 piezas. `reviewer` y `/retro` usaban `$SHAREDKIT` sin receta. | 20 recetas, una por pieza: −5.483 entre agentes y comandos. Son −6.390 de recetas repetidas y +907 por las dos que faltaban. `agents/implementer.md` pasa de 29.077 a 28.268. |
| Fix1 de T-17: 11 piezas avisan de que las variables no sobreviven entre llamadas de Bash. | −5.483. | −4.817 (+666 por el aviso). |
| Fragmentos solo cuando aplican (T-18). La constitución y la consulta de memoria van en una línea por agente. | `capability-check.md` 5.597. Los agentes que escriben abrían además `constitution-check.md` y `knowledge-check.md`. | Núcleo de 1.975 (−3.622 por lectura). El detalle, 3.417, se abre con piezas propias o `--stack`. Sin aciertos no se abren 1.462 + 4.000. `agents/implementer.md` pasa a 28.208. |
| Núcleo del implementer y flujo clásico en `agent-kits/implementer/references/classic-flow.md` (T-19). Las reglas duplicadas quedan una vez. | `agents/implementer.md` 28.208. | 16.263 (−11.945 por subagente). La referencia, 7.330, solo se lee sin brief. |
| Reglas de este repositorio fuera de los agentes genéricos (T-22). E2/E3 pasan a `custom-agents-repo.md` y el QA sin UI, a `agent-kits/qa/references/sin-ui.md`. | planner 21.522, implementer 16.263 y qa 19.211. | 20.212, 15.642 y 17.620 (−3.522). La referencia sin UI, 2.247, se lee solo con el marcador. Tras el fix1 de la tanda B2, implementer 15.656 (−3.508 entre los tres) y núcleo de `capability-check.md` 1.979: nombra `project-pieces.py` para decidir si abre el detalle. |

T-14 introdujo la lectura por fase de la Lente A. Su fix3 llevó
`skills/adversarial-review/SKILL.md` a 17.046 caracteres. Con los traspasos de
estado de T-40, la medición actual con `context-footprint.py` da 17.691
caracteres para esa skill, 29.077 para `agents/implementer.md`, 28.499 para
`commands/dev-cycle.md` y 7.135 para `skills/quick-implement/SKILL.md`.
El ahorro estimado de la vía rápida es de 6.157 tokens. Tras T-15, la skill
queda en 16.949 caracteres y `skills/quick-implement/SKILL.md` en 6.224. El
ahorro de la vía rápida sube a 6.385 tokens; con T-16, a 7.844; con T-17, a 7.860.
Con el fix1 de ambas queda en 7.850; con el fix1 de T-42 (la Fase 1 y la Fase 6 de `/dev-cycle`
nombran `roadmap-sync.py gate` y `--cerrar`), en 7.810. Con su fix2 (la tabla de transiciones se
consulta en cada puerta de artefacto) queda en 7.800. Con el fix1 de la tanda B2 (`/dev-cycle` dice que
TDD y cobertura llegan en el brief y que sin `subagentes` despacha el implementer sin brief), en 7.778. Con T-34 (el ledger ligero declara `flujo: rapido` y la retro es opcional en la vía rápida), en 7.714. Con T-33 (el perfil lite pasa a ser un preajuste de `subagentes` descrito en `phase3-subagents.md`), en 7.764.
Con el registro estructurado de revisión de auditoria-astra T-14 y su fix1 (el registro guarda la selección de `review-lens-select`), `skills/adversarial-review/SKILL.md` quedó en 17.259 caracteres. Con auditoria-astra T-02 (`verdict limpio` exige ese registro y nombra los rechazos `review_record_missing` y `review_indeterminate`), queda en 17.431; el ahorro de la vía rápida no cambia.

Con auditoria-astra T-10, toda receta consulta la línea `SHAREDKIT` inyectada antes del `find` con el preámbulo único de `agent-kits/shared/kit-resolution.md` (3.371 caracteres, que solo se lee para escribir o revisar una receta). La consulta suma 65 caracteres por receta en las 33 piezas que no la tenían y resta 41 en las de los 10 agentes y en `capability-check.md`, que pasan a la misma forma corta. Seis recetas repetidas en una misma skill o referencia se funden y el README del kit cita el fragmento en vez de copiarlo: las 33 piezas bajan 51 caracteres en total (+244 en las de entrada, −295 en las referencias). `commands/doctor.md` queda hoy en 5.498, `skills/adversarial-review/SKILL.md` en 17.103, `agents/implementer.md` en 15.615 y el núcleo de `capability-check.md` en 1.938; el ahorro de la vía rápida pasa a 7.710.

Al explicar cómo se elige la rama principal con la que se compara el diff, `skills/adversarial-review/SKILL.md` queda en 17.290 caracteres; el ahorro de la vía rápida no cambia.

La medición actual de `agents/implementer.md` con `context-footprint.py` da 15.546 caracteres al normalizar los saltos de línea a LF.

El aviso de envío episódico deja `commands/dev-cycle.md` en 22.963 caracteres. El ahorro estimado de la vía rápida pasa a 7.697 tokens.

## Lo que lee siempre cada rol (24 de diciembre de 2026)

Mismo método de tamaño: caracteres UTF-8 con LF medidos con `context-footprint.py`, antes y después de la
fase 2 de [gastar menos](roadmap/2026-12-24-gastar-menos/tasks.md). No es consumo observado ni facturado:
esa medida no se ha hecho en esta iniciativa y se declara sin medir.

| Quién y qué abre | Antes | Después |
|---|---|---|
| Cada sesión y subagente en este repositorio: `CLAUDE.md` | 29.621 | 16.747 (−12.874). El catálogo de piezas pasa a punteros; el runtime ya las lista. |
| Quien escribe el ledger: `ledger-write.md` | 11.716 | 7.573 (−4.143). Los casos raros, 6.563, están en `references/ledger-write-detail.md` y se abren por sección. |
| Implementer con brief: `agents/implementer.md` y `read-discipline.md` | 16.654, o 28.370 si además abría `ledger-write.md` | 16.206. Con brief ya no abre `ledger-write.md`. |
| Implementer sin brief: lo anterior más `classic-flow.md`, `ledger-write.md` y `output-discipline.md` | 36.876 | 34.078 (−2.798). `classic-flow.md` sube a 9.373 porque recoge las reglas del ledger. |
| Una lente: `agents/reviewer.md`, `lentes.md` y las dos disciplinas | 13.815 | 14.147 (+332: revisión incremental y regla de la verificación). |
| QA sin interfaz: `agents/qa.md`, `sin-ui.md` y las dos disciplinas | 21.979 | 22.503 (+524: cómo leer el ledger por partes). |
| Orquestador: `commands/dev-cycle.md` y `skills/adversarial-review/SKILL.md` | 40.637 | 40.816 (+179). `correction-loop.md`, 6.858, se abre solo si hay hallazgos, antes de qa y al cerrar. |

`agents/implementer.md` mide hoy 15.098 caracteres, `commands/dev-cycle.md`, 22.979, y
`skills/adversarial-review/SKILL.md`, 17.837. El ahorro estimado de la vía rápida es de 7.657 tokens.

QA y el implementer sin brief ya no leen el ledger entero cuando supera 60.000 bytes. QA lee el índice de todos los
criterios y la vista de las fases que prueba, o el fichero entero si no tiene secciones `## Fase N`: les pasa a dos de los 20 ledgers
grandes de este repositorio. En los 20 ledgers de este repositorio que pasan de ese tamaño, el índice
ocupa el 9 % del total. El ahorro depende de cuántas fases se prueben: con todas, índice y vistas suman casi lo mismo que el ledger.
`ledger-lint.py` y `coverage-check.py` siguen leyendo el fichero completo.

## Evitar contexto de poco valor durante la ejecución

Conserve logs completos y códigos de salida, pero envíe al modelo primero el
resumen y los errores pertinentes. Espere con el mecanismo del proceso o CI y
comunique cambios de fase; no recargue el plan por cada sondeo. Divida la tarea
si el contexto no cabe, conservando requisitos, restricciones y evidencia.
Las secciones opcionales se adaptan con motivo; los campos obligatorios, estados,
IDs y enlaces permanecen. Una ejecución pendiente o un resumen favorable no
convierte un fallo en verde.

Contratos: [lectura](../agent-kits/shared/read-discipline.md),
[salida](../agent-kits/shared/output-discipline.md),
[medición](observability.md). Evidencias de esta implementación:
[roadmap](roadmap/2026-11-04-token-efficiency/tasks.md).

## Piloto de contexto por fichero · 15 de diciembre de 2026

En el [piloto con Astra 6.3](roadmap/2026-12-09-memoria-visible/testing/ab/informe.md) se observaron 305470 tokens sin contexto y 305857 con contexto (+0,127 %). Hubo 12 aciertos de 12 por brazo. El p95 activo de Codex alcanzó 4787 ms. La opción sigue apagada por defecto. Importe facturado y efecto longitudinal sin medir.

Por separado, `python scripts/bench-hooks.py --tokens-only --json` estima el tamaño fijo por caracteres divididos entre cuatro. En esta revisión son 6089 tokens para Claude Code, 6081 para Codex y 6118 para OpenCode. El inventario incluye descripciones e índice.
