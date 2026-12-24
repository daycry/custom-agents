---
tasks: gastar-menos
descripcion: >
  La auditoría posterior a la 5.0.0 mide que el gasto está en el bucle de corrección (29 de los 48 hallazgos Critical o Important
  de la segunda ronda en adelante los introdujo un arreglo) y en contexto que se relee. Se cuentan bien los intentos, se
  cambian las reglas del bucle y se acortan instrucciones, sin quitar puertas, pruebas ni lentes.
estado: completado     # borrador | en-progreso | completado | cancelado
creado: 2026-12-24
actualizado: 2026-12-24
flujo: rapido             # vía rápida de /dev-cycle: sin spec/evaluación/plan; conserva verificación + revisión de dos lentes
changelog: Changed
verificacion: obligatoria # cada `### T-XX` lleva `- **Verificación**:`; ledger-lint lo exige
test-plan: n/a (sin UI nueva)   # scripts e instrucciones; sin interfaz
---

# Checklist de Tareas — gastar-menos (vía rápida)

| | |
|---|---|
| **Estado** | completado |
| **Fecha** | 2026-12-24 |
| **Plan** | n/a — **vía rápida** (sin spec, evaluación ni plan; ledger ligero, verificación y revisión de dos lentes) |

> **⚠️ Ledger canónico de progreso.** Este fichero es la **fuente única de verdad** del avance del cambio.

- **Retro**: exenta (vía rápida)

## Fase 1 — scripts del bucle de revisión y del ledger

**Estado**: completado · **Estimado**: 4h IA · **Real**: — · **Lentes**: A + B

### T-01 — El tope de tres intentos se cuenta por tarea y desde su último veredicto limpio

- **Descripción**: `ledger-write.py review` usa el intento máximo del grupo: la primera revisión de una tarea nueva junto a otra ya limpia exige abrir un ciclo con el OK del usuario. El tope pasa a contar las rondas con hallazgos de cada tarea desde su último veredicto limpio. La numeración visible de los intentos no cambia, porque la usa la identidad de los hitos que se envían a la memoria.
- **Changelog**: El tope de tres intentos de revisión se cuenta por tarea, así que ya no se te pide permiso para abrir otro ciclo solo por revisar juntas una tarea nueva y otra ya aprobada.
- **Estado**: completado
- **Cerrada**: 2026-12-24
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 1.5h · real —
- **Dependencias**: —
- **Archivos**: `agent-kits/shared/ledger-write.py`, `agent-kits/shared/ledger-lint.py`, `agent-kits/shared/ledger-write.md`, `agent-kits/shared/`, `skills/adversarial-review/`, `interop/`, `docs/`, `tests/`, `CHANGELOG.md`, `CHANGELOG.es.md`, `commands/dev-cycle.md` (nota: describe el mismo tope)
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_ledger_write_transitions.py` → verde.
  - `python scripts/lint_plugin.py` → sin errores.

**Criterios de aceptación**

- [x] La primera revisión de una tarea junto a otra ya limpia no pide abrir ciclo, sea cual sea el número del intento.
- [x] Una tarea con tres rondas con hallazgos desde su último veredicto limpio sigue exigiendo el OK citado, también si se agrupa con otras o si sus revisiones están archivadas; una prueba intenta reiniciar el contador agrupando y no lo consigue.
- [x] La numeración y las cabeceras de los intentos no cambian: la identidad de los hitos es la misma antes y después.
- [x] Los ledgers existentes del repositorio siguen validando igual.

RED: `agent-kits/shared/test_ledger_write_ciclo.py` falló con 35 failed, 8 passed: 'new_cycle_ok_required' == 'ok' en la primera revisión de T-02 junto a T-01 ya limpia (intento 4), y ningún intento por encima del 9 · 2026-12-24.

GREEN: `python -m pytest -q agent-kits/shared/test_ledger_write_transitions.py agent-kits/shared/test_ledger_write_ciclo.py` junto con las suites de contexto, tamaño de skills y prosa de la revisión → `344 passed, 1 skipped`. `python scripts/lint_plugin.py` → `0 errores · 0 avisos`.

**Notas**: garantía elegida: la cuenta de una tarea sale del conjunto de sus revisiones (vivas y archivadas con SHA verificado), no del grupo, del orden ni del estado; solo la bajan un `limpio` o un OK citado en una cabecera que la nombre y que se demuestre posterior. Cuenta como ronda toda revisión que nombra a la tarea y no demuestra que salió sin Critical/Important: sin veredicto, lente que no corrió, tabla a mano con gaps, hallazgo llegado desde la revisión de otra tarea o bloque archivado que no se puede verificar. No suma ni reinicia salir limpia de un veredicto `gaps` ni un cierre escrito a mano. Cancelar no cambia nada. El límite de tres ciclos pasa del intento 9 a tres ciclos por tarea sin un `limpio`. El barrido de la propiedad con 50 semillas encontró un fallo propio (el OK de un ciclo que acababa limpio seguía contando), que quedó corregido y con prueba.

**Comprobado aparte**: las mismas aperturas con el writer anterior y el nuevo dan ledgers idénticos byte a byte (11 cabeceras), y `ledger-lint.py` da la misma salida antes y después en los 101 ledgers del repositorio y de las pruebas.

**Garantía del arreglo del intento 1** (declarada antes del código):

1. Lo que cuenta es lo que se lee. El writer compone la cabecera, la lee con el mismo lector que luego la cuenta y solo la escribe si nombra exactamente las tareas pedidas y lleva un OK de ciclo si y solo si se pasó `--new-cycle-ok`.
2. El ledger manda. Lo archivado se cuenta por sus punteros. El histórico solo aporta el cuerpo de un puntero cuyo SHA-256 casa. Sin cuerpo legible, la revisión es una ronda para las tareas de su cabecera y nunca perdona. La numeración sale de las secciones vivas y de los punteros, sin mirar el histórico.
3. Una ronda solo se perdona si se demuestra anterior al cierre: intento menor y, entre dos secciones vivas, escrita antes; si alguna está archivada, con una tarea común en las dos cabeceras, que es lo que ordena el writer. El orden de archivado no se usa.
4. Archivar no cambia `{rondas, ciclos}` de ninguna tarea, ni ahora ni cuando llegue el cierre siguiente. Lo calcula el mismo lector, sección a sección al elegir y con los ficheros resultantes antes de escribir. La sección que lo cambiaría se queda y el informe dice por qué.
5. Un OK perdona solo a las tareas que estaban en el tope al pedirlo. Se deduce recorriendo los cierres por número de intento.
6. La cabecera es la del writer anterior siempre que este admitiría la apertura: el ciclo 2 en el intento 4 y el 3 en el 7.

Con solo el writer y el archivador, la cuenta es exacta y nunca pide un OK de más. Con el histórico perdido o alterado puede pedir uno de más, nunca uno de menos.

GREEN: ciclo, archivado, transiciones, avisos, Jira y resto de suites del ledger → `293 passed` y `1350 passed, 2 skipped, 1 failed`. El fallo es `test_doctor_recognizes_profile_and_reports_effective_lite`, un plazo de 2 s con la máquina cargada: repetida sola, esa suite da `34 passed`. Tras el último cambio, 18 suites del ledger y de los hooks → `845 passed, 5 skipped`. Barrido adicional de la propiedad, con cruces a mano: 1026 recorridos y 11815 aperturas sin fallos; las 6842 que también admitía el writer anterior dan ledgers idénticos byte a byte. `ledger-lint.py` da la misma salida en 113 ledgers del repositorio y de las pruebas, salvo la orden del aviso de tamaño.

**Notas del arreglo del intento 1**: el writer pierde `cycle_state` y el filtro por número de intento. El lector pierde la zona de cada sección, el orden de archivado y la lista de contenidos repetidos. Consecuencias que hay que conocer: una tabla a mano que sigue viva no se da por anterior a un cierre ya archivado, porque puede llevar cualquier número. Un puntero con un SHA-256 que no está en el histórico cuenta ahora para la numeración, aunque sigue sin aprobar nada. La prueba que pedía lo contrario se ajustó a la regla nueva. En dos ledgers antiguos escritos a mano (`graphiti-memory` y `knowledge-services`) el archivado saca 2 secciones en vez de 4: las otras dos traen hallazgos de una tarea que su cabecera no nombra.


RED: `agent-kits/shared/test_ledger_write_ciclo.py` falló con 23 failed, 23 passed (arreglo del intento 1): 'ok' != 'summary_claims_cycle_ok' con el resumen que empieza por la raya, 'ok' == 'review_sequence' al reabrir en el intento 1 con el histórico perdido, 'ok' == 'new_cycle_ok_required' tras archivar un hallazgo cruzado y 'review_cycle_limit' == 'new_cycle_ok_required' en la tarea que acompaña · 2026-12-24.


RED: `agent-kits/shared/test_ledger_write_ciclo.py::test_un_ok_ajeno_no_perdona_a_quien_parece_en_el_tope_por_lo_ilegible` falló con 3 failed sobre el primer borrador del arreglo: 'ok' == 'new_cycle_ok_required'. Lo encontró la prueba de propiedad con más semillas: con el histórico perdido, una tarea parecía en el tope y el OK pedido por otra le perdonaba rondas · 2026-12-24.

**Garantía del arreglo del intento 2** (sustituye los puntos 2, 3 y 4 de la anterior y cambia el método del archivado):

1. Archivar conserva el orden en vez de deducirlo. Bajo cada puntero queda una línea `cuenta` con el sitio que ocupaba la sección entre todas, vivas y archivadas, las tareas a las que suma ronda o deja limpias y un sello. El lector devuelve cada archivada a su sitio y cuenta como si nada se hubiera movido, también con los cierres que lleguen después.
2. Por eso ninguna sección se queda por la cuenta. Una fase cerrada, sin hallazgos pendientes y con sus revisiones limpias sale entera, salvo que comparta una revisión con una fase que sigue abierta. Esa revisión es evidencia viva de la fase abierta: se queda, como antes, y el informe dice que sale al cerrarla.
3. La cuenta sale del ledger. Con la línea `cuenta`, perder, vaciar o rehacer el histórico no cambia nada: ni regala rondas ni pide OK de más.
4. El sello ata la línea a su puntero y a las cabeceras de todas las secciones que van delante. Si algo de eso cambia, esa línea no demuestra ningún orden y no perdona: solo puede sumar rondas.
5. Los punteros sin esa línea cuentan como hasta ahora: el histórico aporta el cuerpo que casa con su SHA-256 y, sin él, son una ronda para su cabecera.
6. Un OK gasta ciclo y perdona solo si se demuestra que la tarea estaba en el tope: con una ronda ilegible, o sin orden frente a un cierre, no perdona ni él ni los siguientes hasta un `limpio`. Lo ilegible puede hacer que se pida un OK, nunca que se cierre el último ciclo.


RED: `agent-kits/shared/test_ledger_write_ciclo.py` falló con 37 failed, 41 passed (arreglo del intento 2): las fases cerradas se quedan con 4 secciones vivas por un hallazgo cruzado ya corregido, el histórico perdido cambia la cuenta, 'review_cycle_limit' == 'new_cycle_ok_required' por lo ilegible y [False, False, True] == [True, True, True] con el corte sin línea en blanco · 2026-12-24.


RED: `agent-kits/shared/test_ledger_write_ciclo.py::test_un_ok_archivado_sin_su_cuenta_no_deja_que_otro_ok_perdone_de_mas` falló con assert 1 >= 2 sobre el primer borrador del arreglo: con una cuenta borrada, un OK pedido por otra tarea perdonaba rondas que no tocaban. Lo encontró el barrido de semillas · 2026-12-24.

GREEN: ciclo, avisos, transiciones, archivado, linter, vista y progreso → `548 passed, 1 failed`; el fallo es el plazo de 5 s del escritor (`'timeout' == 'ok'`) con la máquina al 100 %, y esa prueba repetida sola da `6 passed`. Jira, red de los hooks, cifras publicadas, briefs y resto del ledger → `583 passed, 13 skipped, 4 failed`; los 4 eran reales, están corregidos y repetidos en verde (ver T-02). Otras suites que citan estas piezas → `1349 passed, 10 skipped`.

**Comprobado aparte (arreglo del intento 2)**: barrido de la propiedad fuera del repositorio con el código final → 200 recorridos, 615 archivados, 2.144 secciones y 2.338 mezclas sin fallos, con el histórico perdido, vaciado, rehecho e intacto y punteros con y sin `cuenta` mezclados. Antes había encontrado tres fallos, todos corregidos y con prueba propia. De 858 aperturas, las 297 que admiten el escritor de `1578dfa` y el nuevo dan ledgers idénticos byte a byte. En los 107 ledgers del repositorio y de las pruebas, el archivado saca exactamente las mismas secciones que `398ded8`; frente a la versión anterior vuelven a salir 4 en vez de 2 en `graphiti-memory`, `knowledge-services` y su copia de pruebas. De 1.342 tareas cambia la cuenta de seis: en `plugin-audit-2`, T-23 pasa de 16 rondas a 1 y T-07 de 5 a 1, porque sus bloques ya se leen; en la copia de pruebas sin histórico, T-23, T-32, T-40 y T-42 conservan sus rondas y dejan de contar ciclos que nadie puede demostrar.

**Notas del arreglo del intento 2**: el escenario de la revisión pasa de 5.030 a 2.304 bytes sin secciones vivas, y uno de 313.030 bytes a 2.304. El archivador pierde `al_archivar` y `motivo_de_cuenta`. Una línea `cuenta` borrada a mano junto con el histórico deja sin saber qué hallazgo ajeno traía la sección: esa información no existe en ningún otro sitio.

### T-02 — Los avisos del ledger dicen qué hacer y no piden lo que no aplica

- **Descripción**: Al crecer un ledger, el aviso y las instrucciones recomiendan archivar sin la opción que de verdad reduce el fichero. Un ledger de vía rápida recién creado recibe un aviso de tabla ausente que su plantilla no pide. El rechazo por evidencia no segura no dice qué hallazgo ni qué campo. La tabla de revisión escribe estados que la orden de registro no admite.
- **Changelog**: Los avisos del registro de tareas dicen qué hallazgo y qué campo corregir, recomiendan el archivado que de verdad reduce el fichero y dejan de pedir una tabla a la vía rápida.
- **Estado**: completado
- **Cerrada**: 2026-12-24
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 1.5h · real —
- **Dependencias**: T-01
- **Archivos**: `agent-kits/shared/ledger-lint.py`, `agent-kits/shared/ledger-write.py`, `agent-kits/shared/ledger-archive.py`, `agent-kits/shared/ledger-write.md`, `commands/dev-cycle.md`, `agent-kits/shared/`, `skills/adversarial-review/`, `interop/`, `tests/`, `agents/reviewer.md`, `agent-kits/dev-cycle/references/phase6-close.md`, `docs/CONVENTIONS.md`, `docs/en/CONVENTIONS.md`, `CHANGELOG.md`, `CHANGELOG.es.md` (nota: las otras piezas que nombran el archivado o los estados), `skills/jira-sync/scripts/jira-flow.py`, `skills/jira-sync/scripts/test_jira_flow.py`, `skills/jira-sync/references/progress-sync.md` (nota: mandaban escribir una palabra que `record` no admite)
- **Verificación**:
  - `python -m pytest -q agent-kits/shared -k "ledger_lint or ledger_write or ledger_archive"` → verde.

**Criterios de aceptación**

- [x] El aviso de tamaño y las instrucciones recomiendan archivar las fases cerradas y dan la orden exacta.
- [x] Los hallazgos menores que queden pendientes en una fase archivada se listan en el recibo, no se pierden.
- [x] Un ledger de vía rápida sin tabla de resumen no da aviso; uno de vía completa sin ella sí.
- [x] El rechazo por evidencia no segura nombra el hallazgo y el campo sin repetir el texto rechazado.
- [x] El vocabulario de la tabla y el de la orden de registro coinciden, y las tablas antiguas se siguen leyendo.

RED: `agent-kits/shared/test_ledger_write_avisos.py` falló con 13 failed, 3 passed: la orden del aviso no reduce el ledger, el recibo no trae menores_sin_cerrar, aviso de tabla en un ledger rápido, KeyError message en unsafe_evidence y 'descartado (rebatido)' != 'rebatido' · 2026-12-24.

GREEN: `python -m pytest -q agent-kits/shared -k "ledger_lint or ledger_write or ledger_archive"` → `402 passed`. Suites afectadas (ledger, brief, Jira, roadmap, retro, progreso, panel, interop, documentación y casos exportados) → `2632 passed, 16 skipped`.

**Notas**: el recibo lista los Minor pendientes y toda deuda aceptada de lo que se archiva, con su último estado registrado. Un Minor corregido sin que ninguna revisión posterior lo anote sigue saliendo como pendiente. Una fase con un Minor `pendiente` en su última revisión se sigue sin archivar: esa puerta no cambia. En los 101 ledgers del repositorio y de las pruebas la salida de `ledger-lint.py` solo cambia en la orden del aviso de tamaño (26) y en el aviso de tabla ausente de los ledgers rápidos (7).

**Garantía del arreglo del intento 1** (declarada antes del código): un hallazgo sale del recibo solo si una revisión posterior trae otro con el mismo texto y tarea. Dentro de una misma sección, cada fila cuenta por separado. Las órdenes que mandan escribir un estado usan las palabras que admite `record`.

**El aviso de tamaño** compone la ruta de `ledger-archive.py` desde la carpeta del propio script: relativa si está bajo la carpeta actual y con `$HOME` si está bajo la personal. Funciona en una terminal sin `SHAREDKIT` y no escribe el nombre de nadie. La cita entra en el escaneo de red de los hooks por la tabla nominal, sin ampliar excepciones.

GREEN: `python -m pytest -q tests/test_hook_network_egress.py` junto con las suites del ledger → `845 passed, 5 skipped`, incluidas las dos pruebas de citas que estaban en rojo.


RED: `agent-kits/shared/test_ledger_write_avisos.py y skills/jira-sync/scripts/test_jira_flow.py` falló con 3 failed (arreglo del intento 1): [] == ['pendiente'] con dos hallazgos iguales en una sección, y el mensaje de Jira manda escribir una palabra que record no admite · 2026-12-24.


RED: `tests/test_hook_network_egress.py` falló con 2 failed: [('agent-kits/shared/ledger-lint.py', '$SHAREDKIT/ledger-archive.py')] == [] en test_toda_cita_de_script_desde_un_hook_resuelve_a_un_fichero_real y en test_activity_hook_closure_includes_real_local_modules; y 2 failed en test_ledger_write_avisos.py -k la_orden_del, porque la orden lleva la variable · 2026-12-24.

**Garantía del arreglo del intento 2**: el aviso de tamaño solo da la orden de archivar si el plan completo, ya verificado, deja el ledger más pequeño, y dice en cuántos bytes. Si no, dice qué lo impide y qué revisión lo resuelve. Ese plan lo calcula la línea de órdenes de `ledger-lint.py`; los hooks y el escritor remiten a ella para no pagarlo en cada edición. Por encima del tope, el escritor responde `ledger_budget` con el mismo consejo.


RED: `agent-kits/shared/test_ledger_write_avisos.py` falló con 5 failed, 19 passed (arreglo del intento 2): 'invalid_state' == 'ledger_budget' en review por encima del tope, y el aviso da la orden con --apply en un ledger que no reduce nada · 2026-12-24.


RED: `agent-kits/shared/test_ledger_write_ciclo.py::test_la_revision_que_cierra_una_abierta_sale_con_ella` falló con assert 3 == 0 sobre el segundo borrador del arreglo: la revisión limpia que cerraba otra abierta salía antes, sola, y la abierta se quedaba para siempre. Lo encontró el barrido de semillas · 2026-12-24.

GREEN: ver las tandas en T-01. Corregidos en este arreglo: dos pruebas de `tests/test_ledger_lint_cli.py` exigían la orden con `--apply` en un ledger con la fase abierta, donde no reduce nada, y ahora exigen lo contrario; y las cifras publicadas de `adversarial-review` y de la vía rápida llevaban atrasadas desde los primeros commits de T-01 y T-02.

**Notas del arreglo del intento 2**: siguen quedándose, como antes de esta iniciativa, las revisiones que son evidencia viva: hallazgo pendiente en la última revisión, revisión sin veredicto que ninguna posterior cierra y revisión compartida con una fase abierta. El informe dice en cada caso qué la saca.

## Fase 2 — reglas del bucle e instrucciones más cortas

**Estado**: completado · **Estimado**: 5h IA · **Real**: — · **Lentes**: A + B

### T-03 — El bucle de corrección cambia de método cuando un arreglo rompe algo

- **Descripción**: Tres reglas en el método de revisión. Si un hallazgo Critical o Important lo introdujo el arreglo anterior o sigue la misma clase, el arreglo siguiente declara antes una garantía (lista blanca, propiedad contra la versión anterior o retirar la función). Una tarea limpia no se reabre por hallazgos menores: van a deuda agrupada. A partir del segundo intento, las lentes leen el diff desde lo ya revisado, con libertad para abrir cualquier fichero, y las lentes condicionales se deciden sobre el rango completo. Se resuelve además la contradicción entre dos instrucciones sobre quién ejecuta la verificación.
- **Changelog**: Las rondas de revisión son menos y más cortas: si un arreglo rompe algo, el siguiente parte de una garantía, y una tarea aprobada no se reabre por detalles menores.
- **Estado**: completado
- **Cerrada**: 2026-12-24
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 1.5h · real —
- **Dependencias**: T-01
- **Archivos**: `skills/adversarial-review/`, `agents/reviewer.md`, `agents/implementer.md`, `commands/dev-cycle.md`, `skills/quick-implement/`, `agent-kits/shared/`, `interop/`, `docs/`, `tests/`, `agent-kits/dev-cycle/references/phase6-close.md`, `CHANGELOG.md`, `CHANGELOG.es.md` (nota: la pasada de menores de seguridad abre el ritual de cierre)
- **Verificación**:
  - `python -m pytest -q tests/test_skill_size.py` → verde.
  - `python scripts/export-interop.py --check` → al día.
  - `python -m pytest -q agent-kits/shared/test_scope_check_codigo_probado_por_qa.py` → verde.

**Criterios de aceptación**

- [x] Las tres reglas están en una sola fuente y las demás piezas remiten a ella.
- [x] Los menores de seguridad tienen una pasada al cierre y no se acumulan sin destino.
- [x] Un Critical o Important solo se da por corregido en una revisión posterior: esa regla no cambia.
- [x] `reviewer.md` y los textos de las lentes dicen lo mismo sobre ejecutar la verificación.

TDD n/a: solo cambian instrucciones; ningún script cambia de comportamiento.

GREEN: `python -m pytest -q tests/test_skill_size.py` → `36 passed`. `python scripts/export-interop.py --check` → `export-interop --check: 86 ficheros al día`.

**Notas**: la fuente única es `skills/adversarial-review/references/correction-loop.md`; la skill, `/dev-cycle`, su ritual de cierre, el implementer y el reviewer remiten a ella, y `lens-prompts.md` lleva el texto literal que recibe cada lente. Comprobado con el writer real en una iniciativa de prueba: la marca del gap llega al brief del arreglo, un Minor registrado como `deuda` con su tarea de destino deja limpia la tarea, y la orden de la pasada de cierre lo encuentra. Sobre la verificación queda una sola regla: si la salida consta, el revisor puede repetir el comando; si no consta, es gap Important aunque a él le pase. Además se reparan cuatro pruebas de `tests/test_dev_cycle_split.py` que la Fase 1 dejó en rojo: `/dev-cycle` pasaba de su tope de 23.000 caracteres y dos párrafos habían cambiado sin registrar su sustitución.

**Corrección del intento 1 (fix1)**: qué lee un revisor lo dice solo la línea de contrato de `lens-prompts.md`, que recibe toda lente en todo intento: `git diff <desde>` más los ficheros sin seguimiento. `reviewer.md`, la skill y la sección 4 del bucle remiten a ella. La pasada de menores de seguridad va antes de despachar qa, igual que la deuda agrupada que se corrija; se anota el SHA que prueba qa y el paso 1 del cierre exige que desde él solo cambie documentación: si cambia código, se reabre la tarea y se repiten revisión, pasada y qa. Lo dicen igual `/dev-cycle`, `quick-implement` y los dos `FLOWS.md`. `ledger-write.md` pide SHA en los dos extremos de `rango`; que `record` rechace `HEAD` queda pendiente en `ledger-write.py` (hecho en fix2).

GREEN fix1: `python -m pytest -q tests/test_review_scope_and_close_prose_contracts.py` → `13 passed`. `python -m pytest -q tests/test_skill_size.py` → `36 passed`. `python scripts/export-interop.py --check` → `export-interop --check: 86 ficheros al día`.

Recorrido del revisor, hecho en este árbol con un fichero nuevo sin comitear: en el intento 2, `git diff 60dceda` no lo nombra y `git status --porcelain -uall` da `?? sonda_revision.py`; en el intento 1, con `git merge-base d83a4ce HEAD`, pasa lo mismo. Con la línea de contrato lo ve en los dos. Recorrido del orquestador, leído paso a paso: revisión limpia → pasada de menores y SHA anotado → qa → documentación → paso 1 del cierre contra ese SHA → commits → cierre del ledger.


RED: `tests/test_review_scope_and_close_prose_contracts.py::test_every_attempt_reads_the_diff_plus_the_untracked_files` falló con AssertionError: el texto anterior no da esa garantía (13 failed en el fichero) · 2026-12-24.

**Garantía (fix2)**: lista blanca — si el código cambió desde lo que probó qa lo decide `scope-check.py --desde-qa` por código de salida, no una lectura a ojo. Bloquea (exit 1) si y solo si cambió de contenido un fichero que esa misma puerta considera relevante y que no es documentación ni artefacto de la iniciativa; la documentación es una lista cerrada y todo lo demás cuenta como código. Lo ajeno sin comitear no bloquea mientras no entre en la rama. Sin git, sin marca y con el commit de la marca perdido hay una salida propia (exit 3) que nunca pide repetir lo que no lo arregla. Queda fuera: lo que git ignora y los cambios sin comitear dentro de un submódulo.

RED: `agent-kits/shared/test_scope_check_codigo_probado_por_qa.py::test_the_whole_normal_sequence_closes_without_a_warning` falló con AssertionError: `--marca-qa` no existe (33 failed, 4 passed en el fichero) · 2026-12-24.

RED: `agent-kits/shared/test_ledger_write_transitions.py::test_record_solo_acepta_un_rango_que_no_se_mueve` falló con AssertionError: `record` acepta `HEAD` y ramas en el rango (5 failed, 5 passed) · 2026-12-24.

RED: `agent-kits/shared/test_scope_check_codigo_probado_por_qa.py::test_the_executable_bit_set_only_in_the_commit_is_not_a_change_where_the_disk_has_none` falló con AssertionError: exit 1 al poner en Windows el bit de ejecución en el commit · 2026-12-24.

**Corrección del intento 2 (fix2)**: `scope-check.py --marca-qa` anota en la cabecera del ledger el commit que va a probar qa y, si hay algo sin comitear, su huella sin rutas; `--desde-qa` compara contenidos y decide por exit code (0, 1, 2 o 3). Reutiliza la clasificación y las exclusiones de la puerta de alcance y el escritor del ledger; no hay script nuevo. Qué hacer con cada exit lo dice solo la sección 3 de `correction-loop.md`: `/dev-cycle`, `quick-implement`, el paso 2 de `phase6-close.md` y los dos `FLOWS.md` remiten a ella o solo nombran la orden. Con qa omitida por el usuario se marca lo revisado (`--sin-qa`) y nunca se pide qa. El arreglo de un rojo de qa vuelve por alcance y revisión. `record` rechaza un rango con `HEAD` o una rama, y admite `sin-git..sin-git` donde no hay git; los registros ya escritos se leen igual, porque el validador común no cambia.

De `tests/test_review_scope_and_close_prose_contracts.py` quedan tres pruebas, que ejecutan las órdenes que dan los textos. Se borran las demás: solo comparaban frases. Quedan sin prueba, a juicio de la revisión, las reglas que son solo prosa: «ignora los no seguidos» añadido al texto, quién añade un fichero a `Archivos`, leer el ledger entero si no hay sección de fase y saltarse un exit 1.

GREEN fix2: `python -m pytest -q agent-kits/shared/test_scope_check_codigo_probado_por_qa.py` → `38 passed`. `python -m pytest -q agent-kits/shared/test_ledger_write_transitions.py -k "rango or seleccion"` → `11 passed`. `python -m pytest -q tests/test_review_scope_and_close_prose_contracts.py` → `3 passed`. `python -m pytest -q tests/test_skill_size.py` → `36 passed`. `python scripts/export-interop.py --check` → `export-interop --check: 86 ficheros al día`.

### T-04 — Los agentes leen menos sin perder reglas

- **Descripción**: El implementer con encargo recibe órdenes contradictorias sobre el ledger y lee pasos que no le aplican. `ledger-write.md` obliga a leer gramática y migración que casi nunca hacen falta. qa y el flujo clásico leen el ledger entero aunque sea grande. El `CLAUDE.md` de este repositorio repite en tablas lo que el runtime ya lista.
- **Changelog**: Los agentes cargan menos instrucciones en cada tarea, sin perder ninguna regla ni puerta.
- **Estado**: completado
- **Cerrada**: 2026-12-24
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 3.5h · real —
- **Dependencias**: T-03
- **Archivos**: `agents/implementer.md`, `agents/qa.md`, `agent-kits/implementer/`, `agent-kits/shared/ledger-write.md`, `agent-kits/shared/task-brief.py`, `agent-kits/shared/`, `CLAUDE.md`, `docs/`, `skills/`, `commands/`, `interop/`, `tests/`, `agent-kits/dev-cycle/references/phase3-subagents.md`, `CHANGELOG.md`, `CHANGELOG.es.md` (nota: el orquestador registra lo que devuelve el informe), `README.md`, `README.es.md`, `agent-kits/planner/templates/` (nota: también decían quién escribe el ledger), `output/pdf/**` (manuales regenerados al cerrar, porque cambian dos de sus textos)
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_context_footprint.py agent-kits/shared/test_source_snapshot.py` → verde.
  - `python scripts/lint_plugin.py` → sin errores.

**Criterios de aceptación**

- [x] El tamaño que lee siempre cada rol queda medido antes y después con el mismo método, y baja en implementer con encargo, en quien escribe el ledger y en `CLAUDE.md`.
- [x] Una comprobación de párrafos demuestra que ninguna regla se ha perdido: cada una sigue en el núcleo o en una referencia que dice cuándo abrirla.
- [x] Con encargo no queda ninguna orden contradictoria sobre quién escribe el ledger.
- [x] qa sigue cubriendo todos los criterios con un ledger grande; los scripts de cobertura y validación leen el fichero completo.
- [x] `docs/TOKEN-EFFICIENCY.md` y su espejo inglés recogen el cambio y separan tamaño medido de consumo observado.

RED: `tests/test_lite_profile.py` falló con 3 failed, 33 passed: con perfil lite el brief prohíbe tocar el ledger en la cabecera y ordena usar ledger-write.py al final · 2026-12-24.

GREEN: `python -m pytest -q tests/test_lite_profile.py` → `36 passed`. `python -m pytest -q agent-kits/shared/test_context_footprint.py agent-kits/shared/test_source_snapshot.py` → `48 passed, 1 skipped`. `python scripts/lint_plugin.py` → `11 agentes · 0 errores · 0 avisos`. El resto de la tarea es texto: TDD n/a, sin comportamiento de script.

**Notas**: tamaños en caracteres LF con `context-footprint.py` sobre `55160a2` y sobre esta tarea. Implementer con encargo: 16.654 → 16.174 (28.370 si además abría `ledger-write.md`). Quien escribe el ledger: 11.716 → 7.149. `CLAUDE.md`: 29.621 → 16.747. Suben una lente (+356) y qa sin interfaz (+556), que ganan instrucciones. Comprobación de reglas: las líneas del implementer, contra `tests/fixtures/implementer-core-lines.json`; los 139 fragmentos de `ledger-write.md`, todos en el núcleo o en `references/ledger-write-detail.md` salvo cuatro reescritos por el corte; los 314 literales de `CLAUDE.md`, todos presentes en `docs/` o en las piezas salvo tres que solo cambian de formato. De los 20 ledgers de más de 60.000 bytes, el índice cubre todas las tareas y criterios, y las vistas por fase los de 18. `2026-09-03-windows-console` y `2026-09-04-changelog-brief` no tienen vista posible porque su única sección es `## Fase única`: ahí qa y el flujo clásico leen el ledger entero (nota corregida en fix1). Con todas las fases a prueba, qa lee casi lo mismo que el ledger entero; el ahorro aparece cuando prueba parte. El consumo observado queda sin medir. Quedan en rojo dos pruebas de `tests/test_hook_network_egress.py`: `ledger-lint.py`, que esta tarea no toca, cita `$SHAREDKIT/ledger-archive.py` en un aviso y el recorrido de hooks no resuelve esa ruta; viene de la Fase 1.

**Corrección del intento 1 (fix1)**: con brief, un exit 1 de `scope-check.py` debido solo a ficheros que el informe lista con su motivo no impide `DONE`; el orquestador los añade a `Archivos` o devuelve la tarea, y repite la puerta hasta exit 0 antes de revisar. qa y el flujo clásico leen el ledger entero si la vista por fase da exit 1. La guía de piezas apunta solo a los índices de `docs/`. Las guías y la ficha del implementer distinguen el caso con brief.

GREEN fix1: `python -m pytest -q tests/test_review_scope_and_close_prose_contracts.py` → `13 passed`. `python -m pytest -q agent-kits/shared/test_context_footprint.py agent-kits/shared/test_source_snapshot.py` → `48 passed, 1 skipped`. `python scripts/lint_plugin.py` → `11 agentes · 0 errores · 0 avisos`.

Tamaños tras fix1, mismo método: implementer con brief 16.174 → 16.206; quien escribe el ledger 7.149 → 7.272; implementer sin brief 33.583 → 33.777; una lente 14.171 → 14.147; qa sin interfaz 22.535 → 22.503; orquestador 40.722 → 40.830.

Recorrido del implementer: con un fichero no declarado, `scope-check.py` da exit 1 y nombra solo ese fichero; al declararlo da exit 0, y al retirarlo también. Con brief `lite` generado en una iniciativa de prueba, el encargo prohíbe tocar el ledger y el núcleo permite `DONE` con el fichero en el informe. Sin brief, el implementer añade él el fichero a `Archivos` y la puerta exige exit 0.

Quedan en rojo por una sola causa, a la espera de regenerar los manuales PDF: `scripts/check-handbook.py`, `tests/test_user_handbooks.py` (la edición de `quality-playbook`) y `tests/test_npm_payload.py` (las ediciones enlazadas). Las páginas en español de `quality-playbook` y `reference/core-workflows` son fuente de esos PDF y su texto ha cambiado.



RED: `tests/test_review_scope_and_close_prose_contracts.py::test_with_a_brief_the_orchestrator_settles_undeclared_files` falló con AssertionError: el texto anterior no da esa garantía (13 failed en el fichero) · 2026-12-24.

**Corrección del intento 2 (fix2)**: quién mide y quién escribe el ledger, con brief y sin él, en `docs/reference/core-workflows.md`, `docs/FLOWS.md`, `docs/README.md` y sus espejos; además en los dos README de la raíz, en `docs/en/agents/implementer.md`, en las dos plantillas de `planner`, en el paso 1 de la Fase 3 de `/dev-cycle` y en la descripción del implementer.

Tamaños tras fix2, medidos en el commit del arreglo: implementer con brief 16.206; quien escribe el ledger 7.372; implementer sin brief 33.877; una lente 14.147; qa sin interfaz 22.503; orquestador 40.816 (`/dev-cycle`, 22.979); `correction-loop.md`, 6.858. `docs/TOKEN-EFFICIENCY.md` y su espejo publican esas sumas.

GREEN fix2: `python -m pytest -q agent-kits/shared/test_context_footprint.py agent-kits/shared/test_source_snapshot.py` → `48 passed, 1 skipped`. `python scripts/lint_plugin.py` → `11 agentes · 0 errores · 0 avisos`.

`tests/test_lite_profile.py` falla a veces con la máquina cargada por un plazo: `writer_available` de `execution-profile.py` da 2 s a `ledger-write.py --help` y, si no llega, el perfil lite sale bloqueado con «ledger writer unavailable». Afecta también a quien use lite en una máquina lenta. Queda como deuda, porque ese script no es de esta tarea.

## Revisión de dos lentes — intento 1: T-01 y T-02 (T-01, T-02)

**Veredicto del plugin**: gaps (T-01)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01","T-02"],"hallazgos":[{"correccion":"la cabecera compuesta lleva un OK de ciclo si y solo si se pasó la opción que lo cita, comprobado con el mismo lector que lo cuenta","estado":"pendiente","evidencia":"agent-kits/shared/ledger-write.py:513; trece intentos seguidos aceptados con un Important en todas las rondas","gap":"Un resumen que imita la frase del OK pasa la guarda y anula el tope: la frase se busca en el resumen y no en la cabecera ya compuesta","grado":"Important","id":"H1","origen":["A","B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"cuentan todas las secciones salvo la que se reabre, sin filtrar por número, y la numeración no baja del mayor intento citado en un puntero","estado":"pendiente","evidencia":"agent-kits/shared/ledger-write.py:445","gap":"Con la fase archivada y el histórico perdido o alterado, la numeración vuelve a uno y la tarea recupera dos rondas sin OK","grado":"Important","id":"H2","origen":["A","B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"la cuenta de cada tarea es un invariante del archivado; si el orden no se puede demostrar, la ronda no se perdona","estado":"pendiente","evidencia":"agent-kits/shared/ledger-lint.py:1195-1201","gap":"Archivar cambia la cuenta de una tarea cuando un hallazgo le llegó desde la revisión de otra en una tabla hecha a mano; puede bajarla o subirla","grado":"Important","id":"H3","origen":["A","B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"un OK solo afecta a las tareas que estaban en el tope al pedirlo","estado":"pendiente","evidencia":"agent-kits/shared/ledger-lint.py:1192-1193","gap":"Una tarea acompañante gasta ciclos que no necesitaba, y el OK pedido por una borra las rondas de otra que no se nombró","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"cabecera idéntica para toda secuencia que acepten los dos escritores","estado":"pendiente","evidencia":"agent-kits/shared/ledger-write.py:522","gap":"El número de ciclo de la cabecera cambia respecto al escritor anterior en una misma secuencia aceptada","grado":"Minor","id":"H5","origen":["A"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"decir tercera ronda y contar el cambio del máximo","estado":"pendiente","evidencia":"docs/agents/reviewer.md:36; docs/en/agents/reviewer.md:36; CHANGELOG.md","gap":"La ficha del revisor sigue hablando de tercer intento en los dos idiomas, y las notas de cambios no dicen que desaparece el máximo de nueve","grado":"Minor","id":"H6","origen":["A"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"un hallazgo solo lo cierra otro de una revisión posterior","estado":"pendiente","evidencia":"agent-kits/shared/ledger-archive.py, hallazgos_sin_cerrar","gap":"El recibo del archivado pierde un menor pendiente si otro de la misma sección tiene igual texto y tarea","grado":"Minor","id":"H7","origen":["B"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"usar el vocabulario único","estado":"pendiente","evidencia":"skills/jira-sync/scripts/jira-flow.py:1555; skills/jira-sync/references/progress-sync.md:73","gap":"Quedan instrucciones de Jira con una palabra que la orden de registro no admite","grado":"Minor","id":"H8","origen":["A"],"reclasificado_desde":null,"tareas":["T-02"]}],"id":"R1:T-01,T-02","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"no-aplica","D":"sin-hallazgos"},"registro":"revision","resultado":{"T-01":"con-hallazgos","T-02":"limpia"},"seleccion":{"C":{"marcada":false,"motivo":"sin rutas ni patrones sensibles"},"D":{"marcada":true,"motivo":"ruta progress-report.py"},"rango":"1578dfa..1a8b9d1"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | Un resumen que imita la frase del OK pasa la guarda y anula el tope: la frase se busca en el resumen y no en la cabecera ya compuesta (A, B) | T-01 | pendiente: la cabecera compuesta lleva un OK de ciclo si y solo si se pasó la opción que lo cita, comprobado con el mismo lector que lo cuenta | agent-kits/shared/ledger-write.py:513; trece intentos seguidos aceptados con un Important en todas las rondas |
| 2 | Important | Con la fase archivada y el histórico perdido o alterado, la numeración vuelve a uno y la tarea recupera dos rondas sin OK (A, B) | T-01 | pendiente: cuentan todas las secciones salvo la que se reabre, sin filtrar por número, y la numeración no baja del mayor intento citado en un puntero | agent-kits/shared/ledger-write.py:445 |
| 3 | Important | Archivar cambia la cuenta de una tarea cuando un hallazgo le llegó desde la revisión de otra en una tabla hecha a mano; puede bajarla o subirla (A, B) | T-01 | pendiente: la cuenta de cada tarea es un invariante del archivado; si el orden no se puede demostrar, la ronda no se perdona | agent-kits/shared/ledger-lint.py:1195-1201 |
| 4 | Minor | Una tarea acompañante gasta ciclos que no necesitaba, y el OK pedido por una borra las rondas de otra que no se nombró (B) | T-01 | pendiente: un OK solo afecta a las tareas que estaban en el tope al pedirlo | agent-kits/shared/ledger-lint.py:1192-1193 |
| 5 | Minor | El número de ciclo de la cabecera cambia respecto al escritor anterior en una misma secuencia aceptada (A) | T-01 | pendiente: cabecera idéntica para toda secuencia que acepten los dos escritores | agent-kits/shared/ledger-write.py:522 |
| 6 | Minor | La ficha del revisor sigue hablando de tercer intento en los dos idiomas, y las notas de cambios no dicen que desaparece el máximo de nueve (A) | T-01 | pendiente: decir tercera ronda y contar el cambio del máximo | docs/agents/reviewer.md:36; docs/en/agents/reviewer.md:36; CHANGELOG.md |
| 7 | Minor | El recibo del archivado pierde un menor pendiente si otro de la misma sección tiene igual texto y tarea (B) | T-02 | pendiente: un hallazgo solo lo cierra otro de una revisión posterior | agent-kits/shared/ledger-archive.py, hallazgos_sin_cerrar |
| 8 | Minor | Quedan instrucciones de Jira con una palabra que la orden de registro no admite (A) | T-02 | pendiente: usar el vocabulario único | skills/jira-sync/scripts/jira-flow.py:1555; skills/jira-sync/references/progress-sync.md:73 |

Selección (`review-lens-select`, `1578dfa..1a8b9d1`): C no marcada · D marcada.
Lentes: A con hallazgos · B con hallazgos · C no aplica · D sin hallazgos. Resultado: 0 Critical, 3 Important, 5 Minor. Por tarea: T-01 con hallazgos, T-02 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 2: T-01 y T-02 (T-01, T-02)

**Veredicto del plugin**: gaps (T-02)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01","T-02"],"hallazgos":[{"correccion":"una fase cerrada cuyas tareas tienen cero rondas y cero ciclos siempre se puede archivar, y el cero se conserva ahora y con cierres futuros","estado":"pendiente","evidencia":"agent-kits/shared/ledger-archive.py:413-419; agent-kits/shared/ledger-lint.py:1173-1183,1204-1205; 286.308 bytes quedan en 284.338 en vez de 115.750","gap":"Un hallazgo que cruza de una fase a otra impide archivar fases enteras ya cerradas y limpias; un ledger grande se queda por encima del tope de lectura y el aviso repite una orden que no reduce nada","grado":"Important","id":"H1","origen":["A","B"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"un OK solo gasta ciclo de una tarea si lo ilegible la cita; si al límite se llega solo por lo ilegible, se pide OK","estado":"pendiente","evidencia":"agent-kits/shared/ledger-lint.py:1191-1203","gap":"Una sola sección ilegible hace que tareas ajenas gasten ciclos y lleguen al límite sin haber agotado ninguno","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"probar también ese corte: solo se acepta si el SHA-256 casa","estado":"pendiente","evidencia":"agent-kits/shared/ledger-lint.py:1128-1133; T-23 de plugin-audit-2 pasa de 1 a 16 rondas","gap":"Cuatro secciones archivadas y sin alterar salen ilegibles porque no se prueba el corte con el salto de línea final","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]}],"id":"R2:T-01,T-02","intento":2,"lentes":{"A":"hallazgos","B":"hallazgos","C":"no-aplica","D":"sin-hallazgos"},"registro":"revision","resultado":{"T-01":"limpia","T-02":"con-hallazgos"},"seleccion":{"C":{"marcada":false,"motivo":"scripts locales sin entrada externa ni red"},"D":{"marcada":true,"motivo":"el ledger entero se lee en cada apertura de revisión"},"rango":"398ded8..7ec72e7"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | Un hallazgo que cruza de una fase a otra impide archivar fases enteras ya cerradas y limpias; un ledger grande se queda por encima del tope de lectura y el aviso repite una orden que no reduce nada (A, B) | T-02 | pendiente: una fase cerrada cuyas tareas tienen cero rondas y cero ciclos siempre se puede archivar, y el cero se conserva ahora y con cierres futuros | agent-kits/shared/ledger-archive.py:413-419; agent-kits/shared/ledger-lint.py:1173-1183,1204-1205; 286.308 bytes quedan en 284.338 en vez de 115.750 |
| 2 | Minor | Una sola sección ilegible hace que tareas ajenas gasten ciclos y lleguen al límite sin haber agotado ninguno (B) | T-01 | pendiente: un OK solo gasta ciclo de una tarea si lo ilegible la cita; si al límite se llega solo por lo ilegible, se pide OK | agent-kits/shared/ledger-lint.py:1191-1203 |
| 3 | Minor | Cuatro secciones archivadas y sin alterar salen ilegibles porque no se prueba el corte con el salto de línea final (B) | T-01 | pendiente: probar también ese corte: solo se acepta si el SHA-256 casa | agent-kits/shared/ledger-lint.py:1128-1133; T-23 de plugin-audit-2 pasa de 1 a 16 rondas |

Selección (`review-lens-select`, `398ded8..7ec72e7`): C no marcada · D marcada.
Lentes: A con hallazgos · B con hallazgos · C no aplica · D sin hallazgos. Resultado: 0 Critical, 1 Important, 2 Minor. Por tarea: T-01 limpia, T-02 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 3: T-01 y T-02 (T-01, T-02)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01","T-02"],"hallazgos":[{"correccion":"de una fase cerrada solo se queda la sección que cita la fase abierta, y el consejo es algo que se puede hacer en ese estado","estado":"deuda","evidencia":"agent-kits/shared/ledger-archive.py:357,378,400: 262142 bytes sin reducción y consejo circular","gap":"Un ledger a menos de 4 KB del tope, con una fase cerrada que comparte revisión con otra abierta, no se puede reducir ni cerrar con las herramientas; es previo","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"un OK con tres rondas anteriores demostradas gasta su ciclo y las perdona","estado":"deuda","evidencia":"agent-kits/shared/ledger-lint.py:1242-1247: 5 rondas y 0 ciclos hasta el siguiente limpio","gap":"Con revisiones en paralelo y un hallazgo cruzado, un OK válido deja de contar y se vuelve a pedir","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"el sello depende de la identidad de la sección y no del texto libre de su resumen","estado":"deuda","evidencia":"agent-kits/shared/ledger-lint.py:1120,1182,1215","gap":"Retocar a mano la cabecera de una revisión viva después de archivar devuelve rondas ya limpias","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]}],"id":"R3:T-01,T-02","intento":3,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"sin-hallazgos"},"registro":"revision","resultado":{"T-01":"limpia","T-02":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"lectura de ledger e histórico del consumidor"},"D":{"marcada":true,"motivo":"recuento de todas las secciones en cada escritura"},"rango":"beb6ed3..c810232"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | Un ledger a menos de 4 KB del tope, con una fase cerrada que comparte revisión con otra abierta, no se puede reducir ni cerrar con las herramientas; es previo (B) | T-02 | deuda: de una fase cerrada solo se queda la sección que cita la fase abierta, y el consejo es algo que se puede hacer en ese estado | agent-kits/shared/ledger-archive.py:357,378,400: 262142 bytes sin reducción y consejo circular |
| 2 | Minor | Con revisiones en paralelo y un hallazgo cruzado, un OK válido deja de contar y se vuelve a pedir (B) | T-01 | deuda: un OK con tres rondas anteriores demostradas gasta su ciclo y las perdona | agent-kits/shared/ledger-lint.py:1242-1247: 5 rondas y 0 ciclos hasta el siguiente limpio |
| 3 | Minor | Retocar a mano la cabecera de una revisión viva después de archivar devuelve rondas ya limpias (B) | T-01 | deuda: el sello depende de la identidad de la sección y no del texto libre de su resumen | agent-kits/shared/ledger-lint.py:1120,1182,1215 |

Selección (`review-lens-select`, `beb6ed3..c810232`): C marcada · D marcada.
Lentes: A sin hallazgos · B con hallazgos · C sin hallazgos · D sin hallazgos. Resultado: 0 Critical, 0 Important, 3 Minor. Por tarea: T-01 limpia, T-02 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 1: T-03 y T-04 (T-03, T-04)

**Veredicto del plugin**: gaps (T-03, T-04)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-03","T-04"],"hallazgos":[{"correccion":"lo que lee el revisor es siempre el diff más los ficheros sin seguimiento, dicho una vez y citado desde los demás sitios","estado":"pendiente","evidencia":"skills/adversarial-review/references/correction-loop.md:75; references/lens-prompts.md:17; agents/reviewer.md:85","gap":"Desde el segundo intento el revisor lee un diff que no enseña los ficheros nuevos sin seguimiento, y un defecto grave puede cerrarse sin que nadie lo vea","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"un fallo debido solo a ficheros que lista en su informe no impide terminar; el orquestador los añade y repite el control","estado":"pendiente","evidencia":"agents/implementer.md:107,119,123","gap":"Con encargo, el implementer no puede cerrar si necesita un fichero no declarado: se le exige el control de alcance en verde y se le prohíbe tocar el ledger","grado":"Important","id":"H2","origen":["A"],"reclasificado_desde":null,"tareas":["T-04"]},{"correccion":"ninguna línea de código posterior a la última qa verde: la pasada va antes de qa","estado":"pendiente","evidencia":"skills/adversarial-review/references/correction-loop.md:63; agent-kits/dev-cycle/references/phase6-close.md:9","gap":"La pasada de menores de seguridad va después de qa y puede cambiar código que qa ya no ve","grado":"Important","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"apuntar a los índices de documentación","estado":"pendiente","evidencia":"skills/project-extensions/references/custom-agents-repo.md:102-104","gap":"La guía para crear piezas sigue mandando añadir filas a unas tablas que ya no existen","grado":"Minor","id":"H4","origen":["A"],"reclasificado_desde":null,"tareas":["T-04"]},{"correccion":"si la vista falla, leer el ledger entero; corregir la nota","estado":"pendiente","evidencia":"agents/qa.md:73; agent-kits/implementer/references/classic-flow.md:30","gap":"qa y el flujo clásico no dicen qué hacer si la vista por fase no se puede sacar, y la nota del ledger exagera la cobertura","grado":"Minor","id":"H5","origen":["A"],"reclasificado_desde":null,"tareas":["T-04"]},{"correccion":"decirlo donde se escribe el registro; que el escritor lo rechace es mejor garantía","estado":"pendiente","evidencia":"skills/adversarial-review/references/correction-loop.md:72-73; agent-kits/shared/ledger-write.md:41-42","gap":"El rango revisado puede registrarse con HEAD y el intento siguiente no vería el arreglo","grado":"Minor","id":"H6","origen":["B"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"distinguir el caso con encargo","estado":"pendiente","evidencia":"docs/agents/implementer.md:21-22 y espejo; docs/guides/quality-playbook.md:120","gap":"Dos documentos siguen diciendo que el implementer escribe siempre el ledger","grado":"Minor","id":"H7","origen":["A"],"reclasificado_desde":null,"tareas":["T-04"]}],"id":"R1:T-03,T-04","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-03":"con-hallazgos","T-04":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"texto del consumidor hacia un prompt en el implementer"},"D":{"marcada":false,"motivo":"sin patrones de rendimiento"},"rango":"55160a2..9c87adb"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | Desde el segundo intento el revisor lee un diff que no enseña los ficheros nuevos sin seguimiento, y un defecto grave puede cerrarse sin que nadie lo vea (B) | T-03 | pendiente: lo que lee el revisor es siempre el diff más los ficheros sin seguimiento, dicho una vez y citado desde los demás sitios | skills/adversarial-review/references/correction-loop.md:75; references/lens-prompts.md:17; agents/reviewer.md:85 |
| 2 | Important | Con encargo, el implementer no puede cerrar si necesita un fichero no declarado: se le exige el control de alcance en verde y se le prohíbe tocar el ledger (A) | T-04 | pendiente: un fallo debido solo a ficheros que lista en su informe no impide terminar; el orquestador los añade y repite el control | agents/implementer.md:107,119,123 |
| 3 | Important | La pasada de menores de seguridad va después de qa y puede cambiar código que qa ya no ve (B) | T-03 | pendiente: ninguna línea de código posterior a la última qa verde: la pasada va antes de qa | skills/adversarial-review/references/correction-loop.md:63; agent-kits/dev-cycle/references/phase6-close.md:9 |
| 4 | Minor | La guía para crear piezas sigue mandando añadir filas a unas tablas que ya no existen (A) | T-04 | pendiente: apuntar a los índices de documentación | skills/project-extensions/references/custom-agents-repo.md:102-104 |
| 5 | Minor | qa y el flujo clásico no dicen qué hacer si la vista por fase no se puede sacar, y la nota del ledger exagera la cobertura (A) | T-04 | pendiente: si la vista falla, leer el ledger entero; corregir la nota | agents/qa.md:73; agent-kits/implementer/references/classic-flow.md:30 |
| 6 | Minor | El rango revisado puede registrarse con HEAD y el intento siguiente no vería el arreglo (B) | T-03 | pendiente: decirlo donde se escribe el registro; que el escritor lo rechace es mejor garantía | skills/adversarial-review/references/correction-loop.md:72-73; agent-kits/shared/ledger-write.md:41-42 |
| 7 | Minor | Dos documentos siguen diciendo que el implementer escribe siempre el ledger (A) | T-04 | pendiente: distinguir el caso con encargo | docs/agents/implementer.md:21-22 y espejo; docs/guides/quality-playbook.md:120 |

Selección (`review-lens-select`, `55160a2..9c87adb`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 3 Important, 4 Minor. Por tarea: T-03 con hallazgos, T-04 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 2: T-03 y T-04 (T-03, T-04)

**Veredicto del plugin**: gaps (T-03)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-03","T-04"],"hallazgos":[{"correccion":"el cierre se bloquea si y solo si cambió, desde lo que probó qa, un fichero que scope-check.py considera de la iniciativa y no es documentación, con salida explícita sin git, sin SHA y con commit pendiente","estado":"pendiente","evidencia":"agent-kits/dev-cycle/references/phase6-close.md:9; skills/adversarial-review/references/correction-loop.md:69-72","gap":"La comprobación del cierre manda repetir revisión y qa sin que haya cambiado nada: un fichero del propio plugin, uno ajeno o un commit pendiente bastan, y repetir no lo arregla; sin git no hay salida escrita","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"ningún código llega al cierre sin una revisión posterior a su último cambio","estado":"pendiente","evidencia":"commands/dev-cycle.md:165","gap":"El bucle de qa en rojo no dice que el arreglo pase por alcance y revisión, y contradice la regla nueva","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"cada fila compuesta es la suma medida en el commit final","estado":"pendiente","evidencia":"docs/TOKEN-EFFICIENCY.md:206; docs/en/TOKEN-EFFICIENCY.md:196","gap":"La cifra publicada del implementer sin encargo no suma el tamaño nuevo de la guía del ledger","grado":"Minor","id":"H3","origen":["A"],"reclasificado_desde":null,"tareas":["T-04"]},{"correccion":"todo sitio que asigne la medición o el ledger distingue el caso con encargo","estado":"pendiente","evidencia":"docs/reference/core-workflows.md:101,103; docs/FLOWS.md:470; docs/README.md:71 y sus espejos","gap":"Quedan guías que dan la medición o el ledger al implementer sin distinguir el caso con encargo","grado":"Minor","id":"H4","origen":["A"],"reclasificado_desde":null,"tareas":["T-04"]},{"correccion":"cada prueba cae al invertir su regla y admite reformularla","estado":"pendiente","evidencia":"tests/test_review_scope_and_close_prose_contracts.py","gap":"Las pruebas nuevas protegen frases: seis reglas invertidas pasan y dos reformulaciones correctas fallan","grado":"Minor","id":"H5","origen":["A"],"reclasificado_desde":null,"tareas":["T-03","T-04"]}],"id":"R2:T-03,T-04","intento":2,"lentes":{"A":"hallazgos","B":"hallazgos","C":"no-aplica","D":"no-aplica"},"registro":"revision","resultado":{"T-03":"con-hallazgos","T-04":"limpia"},"seleccion":{"C":{"marcada":false,"motivo":"solo instrucciones y documentación"},"D":{"marcada":false,"motivo":"sin código de ejecución"},"rango":"60dceda..6d80ae6"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | La comprobación del cierre manda repetir revisión y qa sin que haya cambiado nada: un fichero del propio plugin, uno ajeno o un commit pendiente bastan, y repetir no lo arregla; sin git no hay salida escrita (B) | T-03 | pendiente: el cierre se bloquea si y solo si cambió, desde lo que probó qa, un fichero que scope-check.py considera de la iniciativa y no es documentación, con salida explícita sin git, sin SHA y con commit pendiente | agent-kits/dev-cycle/references/phase6-close.md:9; skills/adversarial-review/references/correction-loop.md:69-72 |
| 2 | Minor | El bucle de qa en rojo no dice que el arreglo pase por alcance y revisión, y contradice la regla nueva (B) | T-03 | pendiente: ningún código llega al cierre sin una revisión posterior a su último cambio | commands/dev-cycle.md:165 |
| 3 | Minor | La cifra publicada del implementer sin encargo no suma el tamaño nuevo de la guía del ledger (A) | T-04 | pendiente: cada fila compuesta es la suma medida en el commit final | docs/TOKEN-EFFICIENCY.md:206; docs/en/TOKEN-EFFICIENCY.md:196 |
| 4 | Minor | Quedan guías que dan la medición o el ledger al implementer sin distinguir el caso con encargo (A) | T-04 | pendiente: todo sitio que asigne la medición o el ledger distingue el caso con encargo | docs/reference/core-workflows.md:101,103; docs/FLOWS.md:470; docs/README.md:71 y sus espejos |
| 5 | Minor | Las pruebas nuevas protegen frases: seis reglas invertidas pasan y dos reformulaciones correctas fallan (A) | T-03, T-04 | pendiente: cada prueba cae al invertir su regla y admite reformularla | tests/test_review_scope_and_close_prose_contracts.py |

Selección (`review-lens-select`, `60dceda..6d80ae6`): C no marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C no aplica · D no aplica. Resultado: 0 Critical, 1 Important, 4 Minor. Por tarea: T-03 con hallazgos, T-04 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 3: T-03 y T-04 (T-03, T-04)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-03","T-04"],"hallazgos":[{"correccion":"lo que un rol del ciclo escribe por contrato después de qa no bloquea","estado":"deuda","evidencia":"agent-kits/shared/scope-check.py:997,1133; agents/nemesis.md:103,191","gap":"La línea que nemesis añade al .gitignore tras qa bloquea el cierre una vez por proyecto","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"una huella conjunta para lo ajeno y un error que nombre la causa","estado":"deuda","evidencia":"agent-kits/shared/scope-check.py:1087; agent-kits/shared/ledger-write.py:448","gap":"La marca crece con cada fichero ajeno sin seguimiento y con miles no cabe, sin decir la causa","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"la orden de marcar figura en el paso que se ejecuta cuando qa se omite","estado":"deuda","evidencia":"skills/adversarial-review/references/correction-loop.md:79,92; commands/dev-cycle.md:103,163; skills/quick-implement/SKILL.md:77-78","gap":"Con qa omitida, ningún paso manda poner la marca a tiempo, y sin revisión no hay salida escrita","grado":"Minor","id":"H3","origen":["A"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"lector y escritor delimitan la cabecera con la misma función","estado":"deuda","evidencia":"agent-kits/shared/scope-check.py:1108","gap":"Un bloque de código con una línea de título en la cabecera del ledger deja la marca ilegible","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"decir qué se repite tras integrar la base y sobre qué tarea","estado":"deuda","evidencia":"agent-kits/shared/scope-check.py:1133; agent-kits/dev-cycle/references/phase6-close.md:10","gap":"Tras integrar la rama base se manda reabrir una tarea que no existe para ese código","grado":"Minor","id":"H5","origen":["A"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"un estado propio, o que la tabla remita al mensaje","estado":"deuda","evidencia":"agent-kits/shared/scope-check.py:1067; skills/adversarial-review/references/correction-loop.md:92","gap":"En un repositorio sin commits, el mensaje y la tabla se contradicen","grado":"Minor","id":"H6","origen":["A"],"reclasificado_desde":null,"tareas":["T-03"]}],"id":"R3:T-03,T-04","intento":3,"lentes":{"A":"hallazgos","B":"hallazgos","C":"no-aplica","D":"no-aplica"},"registro":"revision","resultado":{"T-03":"limpia","T-04":"limpia"},"seleccion":{"C":{"marcada":false,"motivo":"review-lens-select no la marca: script local sin red ni entrada externa"},"D":{"marcada":false,"motivo":"review-lens-select no la marca; se ejecuta dos veces por ciclo"},"rango":"dc0d2be..57ccfb6"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | La línea que nemesis añade al .gitignore tras qa bloquea el cierre una vez por proyecto (B) | T-03 | deuda: lo que un rol del ciclo escribe por contrato después de qa no bloquea | agent-kits/shared/scope-check.py:997,1133; agents/nemesis.md:103,191 |
| 2 | Minor | La marca crece con cada fichero ajeno sin seguimiento y con miles no cabe, sin decir la causa (B) | T-03 | deuda: una huella conjunta para lo ajeno y un error que nombre la causa | agent-kits/shared/scope-check.py:1087; agent-kits/shared/ledger-write.py:448 |
| 3 | Minor | Con qa omitida, ningún paso manda poner la marca a tiempo, y sin revisión no hay salida escrita (A) | T-03 | deuda: la orden de marcar figura en el paso que se ejecuta cuando qa se omite | skills/adversarial-review/references/correction-loop.md:79,92; commands/dev-cycle.md:103,163; skills/quick-implement/SKILL.md:77-78 |
| 4 | Minor | Un bloque de código con una línea de título en la cabecera del ledger deja la marca ilegible (B) | T-03 | deuda: lector y escritor delimitan la cabecera con la misma función | agent-kits/shared/scope-check.py:1108 |
| 5 | Minor | Tras integrar la rama base se manda reabrir una tarea que no existe para ese código (A) | T-03 | deuda: decir qué se repite tras integrar la base y sobre qué tarea | agent-kits/shared/scope-check.py:1133; agent-kits/dev-cycle/references/phase6-close.md:10 |
| 6 | Minor | En un repositorio sin commits, el mensaje y la tabla se contradicen (A) | T-03 | deuda: un estado propio, o que la tabla remita al mensaje | agent-kits/shared/scope-check.py:1067; skills/adversarial-review/references/correction-loop.md:92 |

Selección (`review-lens-select`, `dc0d2be..57ccfb6`): C no marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C no aplica · D no aplica. Resultado: 0 Critical, 0 Important, 6 Minor. Por tarea: T-03 limpia, T-04 limpia.
<!-- fin del registro de revisión -->
