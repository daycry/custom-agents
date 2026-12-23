---
tasks: redaccion-kairos-0-6
descripcion: >
  Kairos 0.6.0 reconoce dos secretos nuevos, la invitación de un solo uso (`kinv_`) y el secreto de cliente de Google
  (`GOCSPX-`), que la redacción del plugin deja pasar al journal y a un servidor de memoria. Se traen las copias del
  comprobador y del contrato de v0.6.0 y se cubren los dos prefijos en la redacción local y en la de envío.
estado: completado     # borrador | en-progreso | completado | cancelado
creado: 2026-12-23
actualizado: 2026-12-23
flujo: rapido             # vía rápida de /dev-cycle: sin spec/evaluación/plan; conserva verificación + revisión de dos lentes
changelog: Security
verificacion: obligatoria # cada `### T-XX` lleva `- **Verificación**:`; ledger-lint lo exige
test-plan: n/a (sin UI)   # biblioteca de redacción, con pruebas de comportamiento
---

# Checklist de Tareas — redaccion-kairos-0-6 (vía rápida)

| | |
|---|---|
| **Estado** | completado |
| **Fecha** | 2026-12-23 |
| **Plan** | n/a — **vía rápida** (sin spec, evaluación ni plan; ledger ligero, verificación y revisión de dos lentes) |

> **⚠️ Ledger canónico de progreso.** Este fichero es la **fuente única de verdad** del avance del cambio.

- **Retro**: exenta (vía rápida)

## Fase 1 — redacción al día con Kairos 0.6.0

**Estado**: completado · **Estimado**: 2h IA · **Real**: — · **Lentes**: A + B + **C** (redacción de secretos)

### T-01 — Las invitaciones de Kairos y los secretos de cliente de Google se ocultan en toda la redacción

- **Descripción**: Se vendorizan el comprobador, su equivalente del cliente y el contrato de casos de v0.6.0. `redactar_para`, `redactar_estructura_para` y `redactar` ocultan `kinv_` con 43 o más caracteres y `GOCSPX-` con 20 o más, con los límites de token del contrato.
- **Changelog**: Los enlaces de invitación de Kairos y los secretos de cliente de Google se ocultan antes de escribir en el journal o de enviar algo a un servidor de memoria.
- **Estado**: completado
- **Cerrada**: 2026-12-23
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 2h · real —
- **Dependencias**: —
- **Archivos**: `agent-kits/shared/redact.py`, `agent-kits/shared/redact_comprobador.py`, `agent-kits/shared/fixtures/privacy-oracle-copy.py`, `agent-kits/shared/fixtures/privacy-client-copy.mjs`, `agent-kits/shared/fixtures/redaction-cases-copy.json`, `agent-kits/shared/fixtures/redaction-server-copy.json`, `agent-kits/shared/fixtures/oraculo_privacidad.py`, `agent-kits/shared/test_redact.py`, `agent-kits/shared/test_redact_para.py`, `agent-kits/shared/test_redact_propiedad.py`, `skills/cybersecurity/references/semgrep-patterns.md`, `docs/roadmap/README.md` (fila de la iniciativa), `CHANGELOG.md`, `CHANGELOG.es.md`
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_redact.py agent-kits/shared/test_redact_para.py agent-kits/shared/test_redact_propiedad.py` → verde.
  - `python scripts/lint_plugin.py` → sin errores.
  - `python scripts/export-interop.py --check` → al día.

**Criterios de aceptación**

- [x] Las cuatro copias coinciden con v0.6.0 (salvo finales de línea) y su procedencia guarda commit y SHA-256.
- [x] Los 10 casos nuevos del contrato salen exactamente como pide `expect` en `redactar_para` y en `redactar`, incluidos los que no hay que redactar.
- [x] `redactar_estructura_para` oculta los dos secretos en valores y en claves.
- [x] Los recuentos fijados por las pruebas son los medidos y ninguna lista cerrada de excepciones crece.


RED: `agent-kits/shared/test_redact.py,test_redact_para.py,test_redact_propiedad.py` falló con 32 failed, 9 passed, 2347 deselected: redactar, redactar_para y redactar_estructura_para dejan pasar los dos prefijos y las copias son las de deb9f62 (1241 casos en lugar de 1251) · 2026-12-23.

**Evidencia** · 2026-12-23

- Estado previo: con las copias de `deb9f62`, `redactar` y `redactar_para` devuelven intactos los dos secretos. Las suites `test_redact.py`, `test_redact_para.py`, `test_redact_propiedad.py` y `test_journal_payloads_redactados.py` daban `2454 passed`.
- RED: `32 failed, 9 passed, 2347 deselected` en Windows, con las pruebas nuevas o cambiadas.
- GREEN, en Windows y con 6 procesos (`-m "not serie"`): las pruebas de redacción y del journal, la de seguridad transversal, la de evidencia, las de documento y episodios de Kairos, el corpus de no regresión y las copias declaradas → `4020 passed, 11 skipped, 7 failed`. Los 7 rojos son del journal y dependen del tiempo (plazo agotado, carrera de capturas y dos esperas medidas con el reloj); los mismos 7, solos y en serie → `7 passed in 39.18s`.
- Pruebas marcadas `serie` (coste lineal) de redacción, corpus de no regresión y cifras publicadas → `59 passed`.
- `python scripts/lint_plugin.py` → `11 agentes · 0 errores · 0 avisos`; `python scripts/export-interop.py --check` → `86 ficheros al día`; `scope-check.py` → 0 fuera de alcance.

**Procedencia** (Kairos `v0.6.0`, commit `f55b4f36d7b658f3e87ec1260d977815ef0266f1`)

| Origen | SHA-256 del origen | Copia |
|---|---|---|
| `server/memory_platform/privacy.py` | `94dd81a3…` (`c79e3c6e…` con finales LF) | `privacy-oracle-copy.py` y `redact_comprobador.py`, iguales |
| `client/lib/privacy.mjs` | `02aaf9f8…` | `privacy-client-copy.mjs`; sigue existiendo y cambia solo la lista de prefijos |
| `docs/contracts/redaction-cases.json` | `20773541…` | `redaction-cases-copy.json` |

`.errors` se sustituye al cargar la copia, como hasta ahora; el contenido no se edita.

**Recuentos medidos** con `redactar_para` sobre el contrato: 1251 casos (antes 1241) y 21 `payload_cases`; 1180 conformes (antes 1170), 5 errores previstos, 14 cierres por bloque privado y 52 sobre-redacciones. De los 415 pendientes de kairos-mem, 387, 14 y 14. Las listas cerradas de excepciones no cambian: los 10 casos nuevos salen exactos.

**Listas de prefijos encontradas**

| Lista | Qué se hace |
|---|---|
| `redact.py`, envío a un servidor (`_TOKEN_PREFIJO_RE`) | Se añaden los dos prefijos. |
| `redact.py`, redacción local (`redactar`) | Se añaden los dos, con la misma expresión y los mismos límites que el envío. Con `\b` se escapaban tras `%23` o un `\n` escapado. |
| `redact_comprobador.py` y copias de `fixtures/` | Se sustituyen por las de v0.6.0. |
| `fixtures/redact-referencia-66f4c31.py` | No cambia: es la referencia histórica fijada por su SHA. |
| `skills/cybersecurity/references/semgrep-patterns.md` | Se añade el secreto de cliente de Google, un formato público. La invitación es propia de Kairos y no va en una guía de análisis general. |
| `skills/cybersecurity/references/agent-prompts.md` | No cambia: da ejemplos, no una lista cerrada. |
| `tests/test_demo_record.py` y `tests/test_demo_svg.py` | No cambian: comprueban los ficheros de demostración versionados, no redactan. |

Journal, evidencia, panel, exportadores y hooks usan `redactar` o `redactar_para`; no tienen listas propias. `docs/` no enumera los prefijos.

### T-02 — La redacción local oculta los mismos secretos sueltos que el envío

- **Descripción**: `redactar` y `redactar_para` comparten la lista de formatos y los límites de token. Cada redacción suma lo que ocultaba la 5.0.1 y lo que ocultan las reglas nuevas, que deciden sobre el texto original. Las diferencias entre las dos se declaran más abajo.
- **Changelog**: El journal de sesión oculta también las claves sueltas de Kairos, Stripe, Hugging Face, npm y Google, que antes solo se ocultaban al enviarlas a un servidor.
- **Estado**: completado
- **Cerrada**: 2026-12-23
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 1h · real —
- **Dependencias**: T-01
- **Archivos**: `agent-kits/shared/redact.py`, `agent-kits/shared/test_redact.py`, `agent-kits/shared/test_redact_para.py`, `agent-kits/shared/test_redact_local_no_deja_colas.py`, `CHANGELOG.md`, `CHANGELOG.es.md`
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_redact.py agent-kits/shared/test_redact_para.py agent-kits/shared/test_redact_propiedad.py` → verde, incluidas las `serie`.
  - `python scripts/lint_plugin.py` → sin errores.

**Criterios de aceptación**

- [x] Una sola lista de formatos y límites para las dos redacciones.
- [x] Todo prefijo extraído del comprobador vendorizado sale oculto en las dos: suelto, tras `%23`, tras un salto de línea escapado y como clave JSON; uno nuevo sin cubrir pone la prueba en rojo.
- [x] `redactar` conserva los casos `*-short` y `*-word-boundary` del contrato, salvo los tres que ya tapaba.
- [x] Redactar dos veces da lo mismo y el coste sigue siendo lineal.

RED: `agent-kits/shared/test_redact_para.py` falló con 30 failed, 23 passed: en la local pasan sueltos mp_, sk_live_, sk_test_, rk_live_, hf_, npm_, AIza y Bearer de 16 a 19 caracteres, y tras %23 o un salto escapado todos los formatos de la lista antigua · 2026-12-23.

**Evidencia** · 2026-12-23

- Faltaban sueltos en la local: `mp_`, `sk_live_`, `sk_test_`, `rk_live_`, `hf_`, `npm_`, `AIza` y `Bearer` con 16 a 19 caracteres. Los demás (`glpat-`, `gh?_`, `github_pat_`, `xox?-`, `sk-`, `AKIA`) solo se escapaban tras `%23` o un salto de línea escapado.
- RED: `30 failed, 23 passed`. Los prefijos se extraen de los patrones de la copia vendorizada; con un prefijo inventado, la comprobación lo señala en las dos redacciones.
- GREEN en Windows: `test_redact.py` y `test_redact_para.py` → `2420 passed`; el resto de pruebas de redacción y las de panel, Jira, exportación de casos, episodios de Kairos, evidencia y seguridad transversal → `1274 passed, 1 skipped`.
- Pruebas `serie` de coste → `59 passed`.
- Coste de `redactar` medido con ocho textos de 50.000 a 82.000 caracteres y sus dobles y cuádruples: crece en proporción al tamaño; con prosa pasa de unos 477 a 619 ms en 200.000 caracteres.
- Rojos del journal vistos en T-01: los tres ficheros completos con `-n 2` dan `268 passed, 11 skipped` en esta rama y lo mismo en `origin/master` (`7b5aff3`). No se reproducen en ninguna de las dos; solo se vieron con 6 procesos.

**Dónde se aparta la local del envío**

- Conserva la palabra `Bearer` y tapa solo la credencial, como ya hacía.
- No tapa claves de Stripe de 16 a 23 caracteres, más cortas que las reales: el contrato pide conservarlas (`sk-live-short`, `sk-test-short`, `rk-live-short`). `rk_test_` lleva el mismo mínimo.
- Tapa la credencial aunque entre `Bearer` y ella haya un salto de línea; el envío no.
- No tapa `Bearer` seguido de 16 a 19 letras minúsculas («bearer responsibilities»); el envío sí.
- Tapa las claves de Kairos y los secretos de cliente de Google seguidos de una letra no ASCII; el envío los deja, porque el contrato lo pide (`provider-right-boundary`, `boundary-unicode-right`). Los demás formatos los tapan las dos.
- En un campo con nombre de secreto, la local aplica su propia regla de valores: puede dejar una cola que por sí sola no tiene forma de secreto y que el envío tapa por el nombre.
- Por la misma regla puede dejar el valor **entero**, si tiene menos de 8 caracteres, si solo lleva letras (`password: correcthorsebattery`) o si va entre comillas escapadas (`password=\"S3creto99\"`); el envío lo tapa. Ya pasaba en la 5.0.1.
- No reconoce `curl` tras un salto de línea escapado (`\ncurl -u a:clave`); el envío sí. Ya pasaba en la 5.0.1.
- Reconoce menos nombres de campo y menos formas que el envío. Quedan a la vista en la local, y se tapan al enviar: las direcciones de base de datos con contraseña (`esquema://usuario:clave@host`), los campos `passphrase`, `credentials`, `cookie`, `private_key`, `ssh_key`, `db_pass` y `connection_string`, el argumento `--password` con un espacio, un valor en un bloque YAML (`password: |`), un nombre seguido de `%3d` y lo que va entre `<private>` y `</private>`. Ya pasaba en la 5.0.1.
- No tiene la heurística de entropía del envío: una cadena aleatoria sin prefijo ni nombre puede quedar a la vista.
- Una clave `sk-` de 16 a 31 caracteres tras un salto de línea escapado queda a la vista en la local, y en el envío también si no está en un campo con nombre. Taparla ocultaría rutas como `\ask-…`.
- Las dos tapan parte de una ruta de Windows con `\ask-` y 32 o más caracteres detrás. Conservarla en la local dejaría pasar una clave `sk-` tras `\a`, que el contrato pide tapar: gana la cobertura.
- De los casos `*-short`, `*-word-boundary` y `openai-31`, solo tapa de más `glpat-short`, `openai-31` y `openai-word-boundary`, que ya tapaba antes.
- Las entradas del journal ya escritas no se tocan y su formato no cambia.


RED: `agent-kits/shared/test_redact_local_no_deja_colas.py` falló con 28 failed, 11 passed (fix1): la prueba diferencial con la 5.0.1, la comparada con el envio y la de segunda pasada salen en rojo, y tambien los casos H1 a H4 de la revision · 2026-12-23.

**Evidencia de fix1** · 2026-12-23

- Los hallazgos 1 a 6 se reprodujeron antes de corregir: todos ciertos.
- Mecanismo: `redactar` reúne los tramos de todas las reglas sobre el mismo texto, une los que se tocan y sustituye una vez. Solo los bloques PEM van antes. Un token llega hasta el final de su racha, y una cola unida de 16 o más caracteres se tapa con él.
- _Nota de fix2: en fix1 dos de estas frases eran falsas. «Nada de lo que ocultaba la 5.0.1 queda visible» solo se cumplía con los textos de aquel generador, y «sigue siendo proporcional» no valía con muchos tokens de AWS en la misma racha, donde el coste era cuadrático._
- Propiedad con semilla fija y 12.000 textos: (a) nada de lo que ocultaba la 5.0.1 queda visible; (b) lo que oculta el envío lo oculta la local; (c) la segunda pasada no cambia nada; (d) el envío no pierde lo que ocultaba. La referencia es `redact-referencia-66f4c31.py`, ya fijada por SHA-256: su `redactar` es igual al de la 5.0.1.
- Excepciones de (b) y (d), en lista cerrada: Stripe de menos de 24 caracteres y, en un campo con nombre, lo que no tiene forma propia de secreto. La lista y el contexto `curl -u` del generador se ajustaron durante el arreglo, al clasificar los fallos restantes; (d) se añadió después del rojo.
- RED con el código anterior: `28 failed, 11 passed`; tras ampliar la prueba al envío, `30 failed, 13 passed`. GREEN: `44 passed`. Con otras tres semillas y 24.000 textos, 0 fallos en (a), (b) y (c).
- `test_redact*.py` y el corpus de no regresión, con 3 procesos y sin las `serie`: `3256 passed`. No cambia ningún `expect` ni se amplían las listas de excepciones del contrato.
- `test_journal*.py` con 3 procesos, sin las `serie`: `523 passed, 11 skipped`.
- Pruebas `serie` de redacción y journal: `59 passed, 1 failed`. El rojo es `test_replay_con_recover_transcript_inactivo_recupera`, que usa un presupuesto real de 2 segundos. Repetida sola pasa 14 de 14 veces con este código y 8 de 8 con el anterior, con tiempos iguales (en torno a 1 s); se atribuye a la carga de la máquina, sin demostrarlo.
- Consumidores (panel, Jira, exportación de casos, episodios y documento de Kairos, evidencia, seguridad, `ledger-write`): `535 passed, 3 skipped, 1 failed`. El rojo es `test_explicit_hash_allows_only_one_concurrent_writer`: un escritor salió con `state_busy` en vez de `conflict`. Repetida sola pasa 5 de 5 veces; ese código no cambia en esta rama.
- Coste con ocho textos y sus dobles y cuádruples: sigue siendo proporcional al tamaño en las dos redacciones. En la local, la repetición de `sk-` sube de 14 a 182 ms en 300.000 caracteres; los demás casos quedan parecidos.
- `python scripts/lint_plugin.py` → `11 agentes · 0 errores · 0 avisos`; `python scripts/export-interop.py --check` → `86 ficheros al día`.

**El envío, medido en fix1**

- Dejaba las mismas colas visibles que la local en los casos 1 y 4: corregido con el mismo mecanismo.
- `API_TOKEN=<token>,resto` y `password=<token>\nresto` dejaban el resto en claro, aunque con un valor normal se tapaba entero: corregido. Los tokens se cambian por un carácter provisional mientras se deciden las asignaciones.
- Los 1251 casos del contrato dan la misma salida que antes del cambio.
- `client_secret=<valor>&code=4/0…` sigue dejando `code` a la vista en el envío, con token o sin él. El comprobador vendorizado corta el valor en `&` y da ese texto por bueno: no se toca aquí y queda por tratar con Kairos. La local sí lo tapa.
- En 2 de 24.000 textos, una cola sin forma de secreto tras `&` o `=` que antes caía por la heurística de entropía ahora queda visible; en 1.347 ocurre lo contrario.


RED: `agent-kits/shared/test_redact_local_no_deja_colas.py` falló con 28 failed, 48 passed (fix2) con el codigo de fix1: la propiedad (a) tiene 183 casos, la (d) 76 y la (e) 70; tambien los casos minimos de la revision 2 y el coste con muchos tokens de AWS en una racha · 2026-12-23.

**Evidencia de fix2** · 2026-12-23

- Los hallazgos 1, 2 y 4 a 7 se reprodujeron en rojo antes de corregir.
- **Garantía por construcción, en la local:** `redactar` ejecuta las siete reglas de la 5.0.1 en su orden, anota qué caracteres del original ocultaban y los une con los de las reglas nuevas. Una prueba comprueba que esa secuencia da la salida exacta de la 5.0.1 en los 11.000 textos del generador (18.000 antes de reducirlo). Además repite la pasada hasta que el texto no cambia, con un tope de 8.
- **En el envío, solo en parte:** cada pasada suma del mismo modo los tokens, DSN, asignaciones y entropía de la 5.0.1. Lo que pasa después (más pasadas, JSON y comprobador del servidor) no está garantizado por construcción, solo por prueba.
- Las reglas nuevas buscan nombres de campo también dentro de un valor sin espacios, así que `api_key: x\npassword: y` tapa los dos. Los demás tramos no se tragan nombres: cada regla lee el texto original entero.
- Cada racha se extiende una sola vez. Un tramo nuevo deja fuera la barra de `\"`; si la 5.0.1 ya rompía ese JSON, sigue igual. _Nota de la revisión 3: queda una rotura nueva, anotada como deuda: un token como contraseña de `curl -u` o `mysql -p` al final de una cadena JSON se lleva la comilla de cierre._
- RED: `28 failed, 48 passed`. GREEN: `70 passed` en las `serie` de redacción y journal; `3281 passed` en `test_redact*.py` y el corpus de no regresión; `523 passed, 11 skipped` en `test_journal*.py`; `536 passed, 3 skipped` en los consumidores. Ningún rojo.
- La propiedad ya no usa exenciones en (a), (c), (d) ni (e); `_exento` queda igual y solo se aplica a (b). Tras el rojo y las pasadas de abajo se redujo de 18.000 a 11.000 textos (7.000 del generador de fix1 y 4.000 del nuevo) para que el fichero tarde unos 20 s más que antes y no 70; así da `79 passed`, y con el código de fix1 siguen en rojo (a), (d), (e) y las cuatro de coste.
- Otras tres semillas, 72.000 textos contra la 5.0.1: 0 fallos en (a), (c) y (e); 1 en (b), por la entropía; 7 en (d). En esos mismos textos, el código de fix1 fallaba 1.039 veces en (a) y 768 en (d), y el de `1af55de` 327 en (d).
- De los 7 casos de (d) se examinaron 5: llevan un marcador ya escrito delante del secreto o un token de Google dentro de un JSON. _Nota de la revisión 3: hay más causas. El nombre de un programa pegado sin separador a una clave de AWS se tapa con ella y su contraseña queda a la vista; también algunas mezclas de comillas y escapes en las que la 5.0.1 tapaba de más._
- La referencia fijada por SHA-256 es igual a la 5.0.1 en la local, pero anterior a ella en el envío: por eso la comparación de (d) con otras semillas se hizo con el código de `origin/master`.
- Un generador adversario independiente, contra la 5.0.1: 0 fugas en 40.000 textos en la local y 0 en 24.000 en el envío.
- Los 1251 casos del contrato dan la misma salida en el envío. No cambia ningún `expect` ni las listas de excepciones.
- `test_redact.py`: una prueba comparaba `redactar` con la regla antigua y daba por bueno que el segundo campo quedara a la vista. Ahora compara solo esa regla.
- Coste lineal en las 34 entradas de la sonda, en las dos redacciones. Con `aAKIA…` repetido en 80.000 caracteres, la local pasa de 483 ms en fix1 a 52 y el envío de 256 a 54. A cambio, la local tarda de 2 a 5 veces lo que tardaba la 5.0.1 (54 ms frente a 27 en 80.000 caracteres de prosa) y el envío hasta el doble.
- `python scripts/lint_plugin.py` → `11 agentes · 0 errores · 0 avisos`; `python scripts/export-interop.py --check` → `86 ficheros al día`; `scope-check.py --base origin/master` → 0 fuera de alcance.

### T-03 — La prueba de integración con el servidor caído admite hitos ya entregados

- **Descripción**: El arnés de delegación comparaba la cola con cero entregas. Si el servidor ya había procesado un hito anterior, daba un rojo falso. Ahora exige que la cola quede como estaba y sin nada descartado.
- **Changelog**: n/a (herramienta interna de pruebas)
- **Estado**: completado
- **Cerrada**: 2026-12-23
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 0.5h · real —
- **Dependencias**: —
- **Archivos**: `tests/integration/kairos_delegacion.py`, `tests/test_kairos_delegacion_arnes.py`
- **Verificación**:
  - `python -m pytest -q tests/test_kairos_delegacion_arnes.py` → verde.

**Criterios de aceptación**

- [x] Con entregas anteriores y la cola intacta, la comprobación pasa.
- [x] Un sobre entregado, perdido o rechazado durante la caída la pone en rojo.

RED: `tests/test_kairos_delegacion_arnes.py` falló con 1 failed, 3 passed al ejecutar la prueba nueva con el código anterior: la cola intacta con una entrega previa salía en rojo · 2026-12-23.

**Evidencia** · 2026-12-23

- Prueba y arreglo van en el mismo commit (`746cad1`); el rojo se obtuvo restaurando el código anterior con la prueba ya escrita.
- GREEN en Windows: `tests/test_kairos_delegacion_arnes.py` → `16 passed`.
- `tests/test_kairos_it_harness.py`: en la primera pasada falló `test_todo_encadena_las_operaciones_y_suma_las_comprobaciones_de_cada_fase`; repetida sola dos veces, pasa. La causa no está demostrada.
- Contra Kairos 0.6.0 y kairos-mem 1.4.1 reales, con el código 5.0.1 y pausas entre comprobaciones: pasada completa, 15 correctas y esta en rojo; con el arreglo, una pasada parcial de 6 comprobaciones que la incluye, todas correctas.

## Revisión de dos lentes — intento 1: dos regresiones de la redaccion local y claves de Stripe sin cubrir (3 Important, 5 Minor) (T-01, T-02, T-03)

**Veredicto del plugin**: gaps (T-02)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01","T-02","T-03"],"hallazgos":[{"correccion":"fix1: ningún carácter que la 5.0.1 ocultaba queda visible; prueba diferencial contra esa versión","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:901-907","gap":"regresión: un patrón estrecho (AKIA, gh?_, github_pat_, xox?-) sustituye solo su trozo y deja en claro el secreto unido con _ o -, que antes se tapaba entero (CWE-532)","grado":"Important","id":"H1","origen":["B","C"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"fix1: las asignaciones y los argumentos se deciden sobre el texto original","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:348,352-353","gap":"regresión: el marcador contiene un espacio y corta el valor de una asignación sensible; lo que sigue al token queda en claro, por ejemplo el código OAuth de un intercambio de Google (CWE-532)","grado":"Important","id":"H2","origen":["B","C"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"fix1: la local cubre las de 24 o más caracteres con cualquier continuación, y rk_test_","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:911-914","gap":"la local no tapa rk_test_ ni claves de Stripe de longitud real seguidas de -, _ o letra no ASCII; el envío sí, y el CHANGELOG dice que quedan cubiertas","grado":"Important","id":"H3","origen":["A"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"fix1: punto fijo en la primera pasada","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:900-908","gap":"una segunda pasada cambia el resultado con dos secretos pegados sin separador","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"fix1: conservarla en la local si no abre una fuga; si no, declararlo","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:725","gap":"una ruta de Windows con \\ask- y 32 o más caracteres pierde parte del nombre","grado":"Minor","id":"H5","origen":["B"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"fix1: declararlo en el ledger","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:53,581","gap":"la local tapa Bearer seguido de salto de línea y el envío no; el ledger no lo declara entre las diferencias","grado":"Minor","id":"H6","origen":["A"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"fix1: ejecutarlo y anotar la salida","estado":"pendiente","evidencia":"docs/roadmap/2026-12-23-redaccion-kairos-0-6/tasks.md, Evidencia de T-02","gap":"T-02 declara lint_plugin.py en su Verificación y la evidencia no recoge la ejecución","grado":"Minor","id":"H7","origen":["A"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"ninguna: lo pide el contrato y el ledger lo declara","estado":"deuda","evidencia":"agent-kits/shared/redact.py:581","gap":"la palabra Bearer con una palabra corriente de 16 a 19 letras detrás se toma por credencial y se tapa","grado":"Minor","id":"H8","origen":["B"],"reclasificado_desde":null,"tareas":["T-02"]}],"id":"R1:T-01,T-02,T-03","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-01":"limpia","T-02":"con-hallazgos","T-03":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"el diff cambia el filtro de secretos; el selector no la marcó y se lanzó por decisión del ledger"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"origin/master...ce5b9dc"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | regresión: un patrón estrecho (AKIA, gh?_, github_pat_, xox?-) sustituye solo su trozo y deja en claro el secreto unido con _ o -, que antes se tapaba entero (CWE-532) (B, C) | T-02 | pendiente: fix1: ningún carácter que la 5.0.1 ocultaba queda visible; prueba diferencial contra esa versión | agent-kits/shared/redact.py:901-907 |
| 2 | Important | regresión: el marcador contiene un espacio y corta el valor de una asignación sensible; lo que sigue al token queda en claro, por ejemplo el código OAuth de un intercambio de Google (CWE-532) (B, C) | T-02 | pendiente: fix1: las asignaciones y los argumentos se deciden sobre el texto original | agent-kits/shared/redact.py:348,352-353 |
| 3 | Important | la local no tapa rk_test_ ni claves de Stripe de longitud real seguidas de -, _ o letra no ASCII; el envío sí, y el CHANGELOG dice que quedan cubiertas (A) | T-02 | pendiente: fix1: la local cubre las de 24 o más caracteres con cualquier continuación, y rk_test_ | agent-kits/shared/redact.py:911-914 |
| 4 | Minor | una segunda pasada cambia el resultado con dos secretos pegados sin separador (B) | T-02 | pendiente: fix1: punto fijo en la primera pasada | agent-kits/shared/redact.py:900-908 |
| 5 | Minor | una ruta de Windows con \ask- y 32 o más caracteres pierde parte del nombre (B) | T-02 | pendiente: fix1: conservarla en la local si no abre una fuga; si no, declararlo | agent-kits/shared/redact.py:725 |
| 6 | Minor | la local tapa Bearer seguido de salto de línea y el envío no; el ledger no lo declara entre las diferencias (A) | T-02 | pendiente: fix1: declararlo en el ledger | agent-kits/shared/redact.py:53,581 |
| 7 | Minor | T-02 declara lint_plugin.py en su Verificación y la evidencia no recoge la ejecución (A) | T-02 | pendiente: fix1: ejecutarlo y anotar la salida | docs/roadmap/2026-12-23-redaccion-kairos-0-6/tasks.md, Evidencia de T-02 |
| 8 | Minor | la palabra Bearer con una palabra corriente de 16 a 19 letras detrás se toma por credencial y se tapa (B) | T-02 | deuda aceptada: ninguna: lo pide el contrato y el ledger lo declara | agent-kits/shared/redact.py:581 |

Selección (`review-lens-select`, `origin/master...ce5b9dc`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 3 Important, 5 Minor. Por tarea: T-01 limpia, T-02 con hallazgos, T-03 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 2: los hallazgos del intento 1 quedan cerrados, con dos regresiones nuevas y un texto que promete de mas (3 Important, 6 Minor) (T-01, T-02, T-03)

**Veredicto del plugin**: gaps (T-02)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01","T-02","T-03"],"hallazgos":[{"correccion":"fix2: seguir buscando nombres dentro del tramo ya asignado; el generador incluye varias asignaciones","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:109-136,354","gap":"regresión en la local: el valor de la primera asignación llega hasta el primer espacio e incluye el nombre del campo siguiente; el valor de ese segundo campo queda en claro. Ocurre con YAML o .env dentro de un JSON escapado (CWE-532)","grado":"Important","id":"H1","origen":["B","C"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"fix2: extender cada racha una sola vez; prueba de coste con esa entrada","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:940-943","gap":"regresión: coste cuadrático en las dos redacciones cuando muchos tokens de AWS caen en la misma racha; la 5.0.1 era lineal (CWE-407)","grado":"Important","id":"H2","origen":["D","B"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"fix2: acotar la frase en los dos idiomas a lo que hace el código","estado":"pendiente","evidencia":"CHANGELOG.es.md:17, CHANGELOG.md:17","gap":"la frase nueva de los dos CHANGELOG promete que todo lo unido a una clave queda oculto; solo se cumple con 16 o más caracteres unidos por letras, cifras, guion o guion bajo","grado":"Important","id":"H3","origen":["A"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"fix2: el nombre del campo sigue contando para la asignación","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:905-917,940-943","gap":"regresión en el envío: un nombre de campo pegado al token con guion o guion bajo se tapa con él y su valor queda en claro (CWE-201)","grado":"Minor","id":"H4","origen":["C"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"fix2: ninguna cola que ocultaba la 5.0.1 queda visible","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:2377-2391","gap":"regresión en el envío: tras un token seguido de un bloque PEM o de un marcador previo, la cola del valor queda visible (CWE-201)","grado":"Minor","id":"H5","origen":["B","C"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"fix2: el tramo no incluye la barra que escapa la comilla final","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:127-134","gap":"regresión en la local: se tapa la barra que escapa una comilla y el JSON serializado deja de ser válido","grado":"Minor","id":"H6","origen":["B"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"fix2: la extensión de la racha no parte un JWT","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:940-943","gap":"una segunda pasada de la local puede cambiar el resultado: un JWT unido a un token de AWS tras un carácter no ASCII solo se tapa en la segunda","grado":"Minor","id":"H7","origen":["B","C"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"fix2: completar la lista","estado":"pendiente","evidencia":"docs/roadmap/2026-12-23-redaccion-kairos-0-6/tasks.md:128","gap":"la lista de diferencias entre la local y el envío no dice que en un campo con nombre la local puede dejar el valor entero, ni que deja una clave sk- corta tras un salto escapado","grado":"Minor","id":"H8","origen":["A"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"se consulta con Kairos: el comportamiento viene del contrato","estado":"deuda","evidencia":"agent-kits/shared/redact.py (_bloques_yaml_para) y el comprobador vendorizado","gap":"un token de Google unido a un bloque PEM sin cierre dentro de un bloque YAML ya no se rechaza y deja visible el cuerpo; el comprobador 0.6 consume el inicio del PEM como parte del token, y con mp_ ya ocurría (CWE-201)","grado":"Minor","id":"H9","origen":["C"],"reclasificado_desde":null,"tareas":["T-01"]}],"id":"R2:T-01,T-02,T-03","intento":2,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"hallazgos"},"registro":"revision","resultado":{"T-01":"limpia","T-02":"con-hallazgos","T-03":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"el diff cambia el filtro de secretos; el selector no la marcó y se lanzó por decisión del ledger"},"D":{"marcada":true,"motivo":"posible regex en bucle en redact.py"},"rango":"origin/master...38f9442"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | regresión en la local: el valor de la primera asignación llega hasta el primer espacio e incluye el nombre del campo siguiente; el valor de ese segundo campo queda en claro. Ocurre con YAML o .env dentro de un JSON escapado (CWE-532) (B, C) | T-02 | pendiente: fix2: seguir buscando nombres dentro del tramo ya asignado; el generador incluye varias asignaciones | agent-kits/shared/redact.py:109-136,354 |
| 2 | Important | regresión: coste cuadrático en las dos redacciones cuando muchos tokens de AWS caen en la misma racha; la 5.0.1 era lineal (CWE-407) (D, B) | T-02 | pendiente: fix2: extender cada racha una sola vez; prueba de coste con esa entrada | agent-kits/shared/redact.py:940-943 |
| 3 | Important | la frase nueva de los dos CHANGELOG promete que todo lo unido a una clave queda oculto; solo se cumple con 16 o más caracteres unidos por letras, cifras, guion o guion bajo (A) | T-02 | pendiente: fix2: acotar la frase en los dos idiomas a lo que hace el código | CHANGELOG.es.md:17, CHANGELOG.md:17 |
| 4 | Minor | regresión en el envío: un nombre de campo pegado al token con guion o guion bajo se tapa con él y su valor queda en claro (CWE-201) (C) | T-02 | pendiente: fix2: el nombre del campo sigue contando para la asignación | agent-kits/shared/redact.py:905-917,940-943 |
| 5 | Minor | regresión en el envío: tras un token seguido de un bloque PEM o de un marcador previo, la cola del valor queda visible (CWE-201) (B, C) | T-02 | pendiente: fix2: ninguna cola que ocultaba la 5.0.1 queda visible | agent-kits/shared/redact.py:2377-2391 |
| 6 | Minor | regresión en la local: se tapa la barra que escapa una comilla y el JSON serializado deja de ser válido (B) | T-02 | pendiente: fix2: el tramo no incluye la barra que escapa la comilla final | agent-kits/shared/redact.py:127-134 |
| 7 | Minor | una segunda pasada de la local puede cambiar el resultado: un JWT unido a un token de AWS tras un carácter no ASCII solo se tapa en la segunda (B, C) | T-02 | pendiente: fix2: la extensión de la racha no parte un JWT | agent-kits/shared/redact.py:940-943 |
| 8 | Minor | la lista de diferencias entre la local y el envío no dice que en un campo con nombre la local puede dejar el valor entero, ni que deja una clave sk- corta tras un salto escapado (A) | T-02 | pendiente: fix2: completar la lista | docs/roadmap/2026-12-23-redaccion-kairos-0-6/tasks.md:128 |
| 9 | Minor | un token de Google unido a un bloque PEM sin cierre dentro de un bloque YAML ya no se rechaza y deja visible el cuerpo; el comprobador 0.6 consume el inicio del PEM como parte del token, y con mp_ ya ocurría (CWE-201) (C) | T-01 | deuda aceptada: se consulta con Kairos: el comportamiento viene del contrato | agent-kits/shared/redact.py (_bloques_yaml_para) y el comprobador vendorizado |

Selección (`review-lens-select`, `origin/master...38f9442`): C marcada · D marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D con hallazgos. Resultado: 0 Critical, 3 Important, 6 Minor. Por tarea: T-01 limpia, T-02 con hallazgos, T-03 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 3: limpia, sin Critical ni Important; quedan 2 Minor como deuda (3 Minor) (T-01, T-02, T-03)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01","T-02","T-03"],"hallazgos":[{"correccion":"deuda para la siguiente versión del corpus de Kairos: el argumento no debe incluir la comilla que cierra la cadena","estado":"deuda","evidencia":"agent-kits/shared/redact.py:442","gap":"regresión en la local, sin fuga: un token como contraseña de curl -u o mysql -p al final de una cadena JSON se lleva la comilla de cierre y el JSON deja de ser válido; con una contraseña corriente la 5.0.1 ya lo rompía","grado":"Minor","id":"H1","origen":["A","B"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"deuda para la siguiente versión del corpus de Kairos; las causas quedan anotadas en la evidencia de fix2","estado":"deuda","evidencia":"agent-kits/shared/redact.py:2516-2541","gap":"resto de regresión en el envío, ya declarado como parcial: en mezclas poco habituales queda a la vista texto que la 5.0.1 tapaba, por ejemplo un programa pegado sin separador a una clave de AWS (CWE-201)","grado":"Minor","id":"H2","origen":["A","C"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"lista completada en el ledger; sin cambio de código","estado":"corregido","evidencia":"docs/roadmap/2026-12-23-redaccion-kairos-0-6/tasks.md:121-135","gap":"la lista de diferencias entre la local y el envío omitía las direcciones de base de datos con contraseña, varios nombres de campo y otras formas, y generalizaba el caso de la letra no ASCII","grado":"Minor","id":"H3","origen":["A"],"reclasificado_desde":null,"tareas":["T-02"]}],"id":"R3:T-01,T-02,T-03","intento":3,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"sin-hallazgos"},"registro":"revision","resultado":{"T-01":"limpia","T-02":"limpia","T-03":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"el diff cambia el filtro de secretos"},"D":{"marcada":true,"motivo":"posible regex en bucle en redact.py"},"rango":"origin/master...b146958"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | regresión en la local, sin fuga: un token como contraseña de curl -u o mysql -p al final de una cadena JSON se lleva la comilla de cierre y el JSON deja de ser válido; con una contraseña corriente la 5.0.1 ya lo rompía (A, B) | T-02 | deuda aceptada: deuda para la siguiente versión del corpus de Kairos: el argumento no debe incluir la comilla que cierra la cadena | agent-kits/shared/redact.py:442 |
| 2 | Minor | resto de regresión en el envío, ya declarado como parcial: en mezclas poco habituales queda a la vista texto que la 5.0.1 tapaba, por ejemplo un programa pegado sin separador a una clave de AWS (CWE-201) (A, C) | T-02 | deuda aceptada: deuda para la siguiente versión del corpus de Kairos; las causas quedan anotadas en la evidencia de fix2 | agent-kits/shared/redact.py:2516-2541 |
| 3 | Minor | la lista de diferencias entre la local y el envío omitía las direcciones de base de datos con contraseña, varios nombres de campo y otras formas, y generalizaba el caso de la letra no ASCII (A) | T-02 | corregido: lista completada en el ledger; sin cambio de código | docs/roadmap/2026-12-23-redaccion-kairos-0-6/tasks.md:121-135 |

Selección (`review-lens-select`, `origin/master...b146958`): C marcada · D marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D sin hallazgos. Resultado: 0 Critical, 0 Important, 3 Minor. Por tarea: T-01 limpia, T-02 limpia, T-03 limpia.
<!-- fin del registro de revisión -->
