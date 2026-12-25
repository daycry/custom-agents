---
tasks: kairos-0-7-0
descripcion: >
  Kairos 0.7.0 emite tokens `mpo_`, que la redacción del plugin deja pasar, y acepta ya `kairos-mem login`, que la guía
  de migración da por roto. Se ocultan los tokens nuevos y las claves privadas sin cierre en todos los destinos, se
  corrige la documentación y se comprueban los contratos copiados.
estado: completado     # borrador | en-progreso | completado | cancelado
creado: 2026-12-24
actualizado: 2026-12-25
flujo: rapido             # vía rápida de /dev-cycle: sin spec/evaluación/plan; conserva verificación + revisión de dos lentes
changelog: Security
verificacion: obligatoria # cada `### T-XX` lleva `- **Verificación**:`; ledger-lint lo exige
test-plan: n/a (sin UI)   # bibliotecas y documentación, con pruebas de comportamiento
---

# Checklist de Tareas — kairos-0-7-0 (vía rápida)

| | |
|---|---|
| **Estado** | completado |
| **Fecha** | 2026-12-24 |
| **Plan** | n/a — **vía rápida** (sin spec, evaluación ni plan; ledger ligero, verificación y revisión de dos lentes) |

> **⚠️ Ledger canónico de progreso.** Este fichero es la **fuente única de verdad** del avance del cambio.

- **Retro**: exenta (vía rápida)

## Fase 1 — al día con Kairos 0.7.0

**Estado**: completado · **Estimado**: 5h IA · **Real**: — · **Lentes**: A + B + **C** (redacción de secretos)

### T-01 — Los tokens de Kairos 0.7.0 y las claves privadas sin cierre se ocultan en todos los destinos

- **Descripción**: Se vendorizan el comprobador, su equivalente del cliente y el contrato de casos de v0.7.0. `redactar_para`, `redactar_estructura_para` y `redactar` ocultan `mpo_` con 43 o más caracteres. Una clave privada sin su línea END se busca antes que los tokens: el envío la rechaza y la redacción local la oculta hasta el final. La regla vive solo en `redact.py`.
- **Changelog**: Los tokens que emite Kairos 0.7.0 se ocultan en el journal, en el panel y en todo lo que se envía a un servidor de memoria. Una clave privada incompleta se oculta también, aunque lleve otra clave pegada delante.
- **Estado**: completado
- **Cerrada**: 2026-12-25
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 2h · real —
- **Dependencias**: —
- **Archivos**: `agent-kits/shared/redact.py`, `agent-kits/shared/redact_comprobador.py`, `agent-kits/shared/journal-prompt.py`, `agent-kits/shared/agent-activity-store.py`, `agent-kits/shared/fixtures/privacy-oracle-copy.py`, `agent-kits/shared/fixtures/privacy-client-copy.mjs`, `agent-kits/shared/fixtures/redaction-cases-copy.json`, `agent-kits/shared/fixtures/redaction-server-copy.json`, `agent-kits/shared/fixtures/oraculo_privacidad.py`, `agent-kits/shared/test_redact.py`, `agent-kits/shared/test_redact_para.py`, `agent-kits/shared/test_redact_propiedad.py`, `agent-kits/shared/test_redact_local_no_deja_colas.py`, `agent-kits/shared/test_tokens_y_claves_privadas_ocultos_en_cada_destino.py`, `skills/knowledge-services/scripts/test_kairos_episodios.py`, `tests/test_hook_network_egress.py` (huella revisada), `docs/roadmap/README.md` (fila de la iniciativa), `CHANGELOG.md`, `CHANGELOG.es.md`, `agent-kits/shared/README.md`, `agent-kits/shared/code-context.py`, `agent-kits/shared/context-footprint.py`, `agent-kits/shared/doctor.py`, `agent-kits/shared/journal.py`, `agent-kits/shared/knowledge-curation.py`, `agent-kits/shared/knowledge-write.md`, `agent-kits/shared/plan-review.py`, `agent-kits/shared/source-snapshot.py`, `agent-kits/shared/test_doctor.py`, `agent-kits/shared/test_inventario_de_consumidores_del_redactor.py`, `agent-kits/shared/test_lo_que_se_guarda_o_se_aprueba_no_se_recorta_en_silencio.py`, `agent-kits/shared/test_solo_se_acepta_un_texto_si_lo_oculto_son_valores_delimitados.py`, `skills/plugin-panel/scripts/console_claude.py`, `skills/plugin-panel/scripts/console_codex.py`, `skills/plugin-panel/scripts/console_opencode.py`, `docs/PLUGIN-PANEL.md`, `docs/en/PLUGIN-PANEL.md`, `skills/jira-sync/scripts/jira-flow.py`, `skills/knowledge-category-template/references/project-contract.md`, `skills/knowledge-category-template/scripts/category-template.py`, `skills/plugin-panel/assets/console-plans.js`, `skills/plugin-panel/assets/console-sessions.js`, `skills/plugin-panel/assets/control-center.js`, `skills/plugin-panel/assets/panel-review.js`, `skills/plugin-panel/references/control-center.md`, `skills/plugin-panel/scripts/console_common.py`, `skills/plugin-panel/scripts/console_service.py`, `skills/plugin-panel/scripts/console_sessions.py`, `skills/plugin-panel/scripts/console_state.py`, `skills/training-data-services/scripts/export-cases.py`, `tests/test_agent_activity_store.py`, `tests/test_console_rejects_text_it_would_cut.py`, `tests/test_panel_review_ui.py`, `skills/plugin-panel/scripts/control_center.py`, `skills/plugin-panel/scripts/serve_panel.py`, `skills/plugin-panel/scripts/build_panel.py`, `skills/plugin-panel/assets/control-center.css`, `tests/console-approval.test.mjs`, `tests/test_console_shows_the_exact_text_before_allowing.py`, `tests/test_console_sessions.py`, `tests/test_panel_review_server.py`, `tests/test_console_native_boundaries.py`, `skills/plugin-panel/assets/panel.css`, `skills/plugin-panel/scripts/panel_data.py`, `tests/test_panel_saneado_servido_por_lista_blanca.py`, `tests/test_panel_contrato_del_saneado_y_topes_tras_anonimizar.py`, `tests/console_fixture_server.py`, `tests/e2e/control-center.mjs`, `tests/test_panel_server.py`, `tests/test_panel_api_servida_sin_datos_personales_y_rutas_cerradas.py`, `agent-kits/shared/journal.py`, `agent-kits/shared/test_journal_sin_datos_personales.py`, `docs/observability.md`, `docs/en/observability.md`
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_redact.py agent-kits/shared/test_redact_para.py agent-kits/shared/test_redact_propiedad.py agent-kits/shared/test_redact_local_no_deja_colas.py agent-kits/shared/test_tokens_y_claves_privadas_ocultos_en_cada_destino.py` → verde.
  - `python scripts/lint_plugin.py` → sin errores.

**Criterios de aceptación**

- [x] Las cuatro copias coinciden con v0.7.0 (salvo finales de línea), el contrato da el SHA-256 pactado y la procedencia guarda números medidos.
- [x] Los casos nuevos del contrato salen como pide `expect` en el envío, y ninguna lista cerrada de excepciones crece.
- [x] Un token `mpo_` y una clave privada sin cierre, sola o pegada a un token, no llegan a ningún destino, y ningún otro fichero del plugin guarda su propia lista de formatos.
- [x] La redacción no oculta menos que la de `2703777` en el contrato ni en los textos generados.
- [x] Las dos deudas menores de la iniciativa del 2026-12-23 quedan cerradas o declaradas.

RED: `agent-kits/shared/test_redact.py,test_redact_para.py,test_redact_propiedad.py,test_tokens_y_claves_privadas_ocultos_en_cada_destino.py` falló con 127 failed, 381 passed (seleccion de pruebas con -n 3): los tokens mpo de Kairos pasan sueltos en todos los destinos y un token pegado a una clave privada sin cierre deja ver su cuerpo · 2026-12-24.

RED: `agent-kits/shared/test_lo_que_se_guarda_o_se_aprueba_no_se_recorta_en_silencio.py,test_inventario_de_consumidores_del_redactor.py,test_redact.py,tests/test_console_rejects_text_it_would_cut.py,tests/test_agent_activity_store.py,tests/test_panel_review_ui.py` falló con 91 failed: conocimiento, consola y revisión del plan guardan, envían o dejan aprobar un texto recortado por una clave privada sin cierre, y un END de otra clase o el corte de la actividad dejan ver un secreto · 2026-12-24.

RED: `agent-kits/shared/test_solo_se_acepta_un_texto_si_lo_oculto_son_valores_delimitados.py,test_lo_que_se_guarda_o_se_aprueba_no_se_recorta_en_silencio.py,test_inventario_de_consumidores_del_redactor.py,tests/test_console_rejects_text_it_would_cut.py` falló con 161 failed, 82 passed, mas 24 de coste: la consola deja aprobar una orden con lineas ocultas, una comilla sin cerrar borra parrafos de una nota o de un plan, el END dentro de un valor deja ver su cola y falta `revisar`, que comparten las pruebas de la decision · 2026-12-24.

RED: `tests/test_console_shows_the_exact_text_before_allowing.py,test_console_rejects_text_it_would_cut.py,test_console_sessions.py,test_panel_review_ui.py,test_panel_review_server.py,tests/console-approval.test.mjs,agent-kits/shared/test_solo_se_acepta_un_texto_si_lo_oculto_son_valores_delimitados.py,test_lo_que_se_guarda_o_se_aprueba_no_se_recorta_en_silencio.py,test_inventario_de_consumidores_del_redactor.py` falló con 106 failed, 366 passed, y 7 de 8 en `node --test`: se permite sin ver el texto exacto, no se puede pedir el original y una dirección con credenciales pierde su servidor · 2026-12-24.

RED: `tests/test_console_shows_the_exact_text_before_allowing.py,test_panel_review_server.py` falló con 8 failed, 14 passed: una solicitud corriente de cada programa, con la carpeta de trabajo dentro del hogar, no ofrece «Permitir», y un plan con un correo no se puede aprobar directamente · 2026-12-24.

RED: `tests/test_console_shows_the_exact_text_before_allowing.py,tests/console-approval.test.mjs,agent-kits/shared/test_journal_sin_datos_personales.py,test_redact.py,test_solo_se_acepta_un_texto_si_lo_oculto_son_valores_delimitados.py` falló con 51 failed, 442 passed, y 6 de 13 en `node --test`: las preguntas se dan por exactas sin enseñar todo el mensaje, las opciones largas se cortan, el journal guarda correos y rutas personales, y fallan los topes, los caracteres sin dibujo y los códigos en la ruta · 2026-12-25.

RED: `tests/test_console_shows_the_exact_text_before_allowing.py,test_console_native_boundaries.py,tests/console-approval.test.mjs,agent-kits/shared/test_journal_sin_datos_personales.py,test_redact.py` falló con 65 failed, 158 passed, y 4 de 14 en `node --test`: con los mensajes reales toda pregunta obliga a «Mostrar completa», dos solicitudes distintas dan la misma tarjeta, una opción repetida no llega, y el journal conserva medio correo o borra palabras corrientes · 2026-12-25.

**Evidencia** · 2026-12-24

- Las cuatro copias son iguales a las de v0.7.0 (`6227b5a`) sin contar los finales de línea. El contrato de casos da `5fcc733e08acd7b03b23f685e8225dabc9e5ca23de06b4a28f1846b275f9b008`.
- Contrato medido en el envío: 1275 casos, de ellos 1194 conformes, 15 errores previstos, 14 cierres por bloque privado abierto y 52 sobre-redacciones. Con 0.6.0 eran 1251, 1180, 5, 14 y 52: las dos listas de excepciones no crecen. En los 21 `payload_cases`: 4 conformes, 2 rechazos y 15 cierres.
- GREEN: las siete suites `test_redact*.py`, `2688 passed` (163 + 39 + 7 + 50 + 69 + 2341 + 19), y `44 passed` en las `serie` de redacción y journal (coste lineal incluido).
- Dos de las 127 pruebas en rojo fallaban además por un error propio (el orden de las claves esperadas y una carpeta llamada `chart.js`), corregido en el commit del arreglo.
- Contra `2703777`: 25 296 textos (contrato, `payload_cases`, 12 000 del generador de propiedad con cuatro semillas y 12 000 mezclas de tokens, claves privadas y contextos), ninguno redacta menos. Con el generador de `test_redact_local_no_deja_colas.py`, 24 000 textos y una diferencia: el envío conserva la `n` de un `\n` escapado delante de un `mpo_`, que antes se tragaba. No es parte de un secreto.
- La captura del turno y la actividad tenían su propia búsqueda de claves privadas sin cierre, después de `redactar`: con un token pegado delante, el cuerpo de la clave quedaba a la vista. Se retiran y la regla queda en `redact.py`.
- Límite: la redacción local oculta desde una línea BEGIN sin END hasta el final del texto. También pierde el resto un texto que solo cite esa línea, y un JSON cortado así deja de ser válido.
- Deudas menores de la iniciativa del 2026-12-23: el contrato nuevo no cubre ninguna de las dos (la comilla de cierre tras una contraseña de `curl -u` o `mysql -p` al final de una cadena JSON, y las mezclas raras del envío con un programa pegado a una clave de AWS). Siguen abiertas.

**Garantía de aprobación tras la revisión 3** · 2026-12-24

En la consola nunca se puede permitir una operación sin haber tenido delante el texto exacto que se va a ejecutar. Ninguna regla decide ya qué diferencia es inocua: cualquiera obliga a ver el original.

- `console_common.approval_view` da la vista y por qué no es exacta. Solo oculta secretos y marca caracteres invisibles: las rutas personales, los nombres de usuario y los correos se ven tal cual, porque dicen adónde va la operación. Si es idéntica al original, se permite con su `version`. Si no, la solicitud sale saneada, sin «Permitir» y con «Mostrar completa»; «Rechazar» está siempre.
- `POST …/sessions/<id>/original` entrega cada campo entero y un recibo de esa solicitud, solo mientras está pendiente. `…/answer` sin esa prueba responde `409 original_not_shown`. La comprobación y la retirada de la solicitud se hacen sobre el mismo objeto.
- Cada solicitud recibe un identificador que no se ha usado antes en la sesión (`Waiting`). Si el agente reutiliza el suyo, la respuesta a la primera no puede llegar a la segunda.
- El original vive en la solicitud pendiente y en el driver que la espera. Desaparece al responder, al resolverse en el agente, al acabar el turno, al desconectar y al cerrar.
- Los caracteres invisibles, de control y bidireccionales se escriben como `⟨U+202E⟩` (`redact.visible`), de forma reversible.
- Tope: 2000 caracteres de vista previa y 200 KiB de original. Por encima, o si Codex no envía la orden o los cambios, solo se puede rechazar.
- **La exactitud se decide en un solo sitio, `console_common.card`, sobre el mensaje nativo completo.** Cada driver entrega ese mensaje y dice en qué ruta está cada cosa que pinta la tarjeta; los valores los lee el núcleo. Todo lo demás se pinta como «Otros datos de la solicitud», en un permiso y en una pregunta. «Mostrado» significa «pintado»: nada se calla por estar vacío o por parecerse al texto de al lado, y un valor suelto que se podría confundir con otro va entre comillas (`1` y `"1"`, `null` y `""`).
- Los campos que se omiten son una lista cerrada por driver, y solo si tienen la forma esperada (abajo). Una frase en el sitio de un identificador se enseña.
- Las preguntas siguen la misma regla. La opción se elige por su posición y vuelve al agente como él la escribió; si se envía otro valor que su etiqueta, la tarjeta lo dice. Cada etiqueta y cada opción se pintan enteras como texto, y el botón solo elige.
- Planes: lo que se aprueba es un documento, así que la regla vive en su dueño. `plan-review.py` dice si la vista es exacta y, si no, `submit_decision` pide el recibo de `get_original`, que se deriva del texto y no se guarda. El panel enseña las secciones como las da su dueño, sin quitar correos ni rutas; las respuestas del agente y el panel exportado siguen anonimizados. En un plan, el selector de emoji de un símbolo (`⚠️`) no cuenta como invisible.

Campos omitidos, con su motivo:

| Driver | Se omite | Solo si | Motivo |
|---|---|---|---|
| Claude | `type`, `request.subtype`, y `request.tool_name` en una pregunta | es la constante del protocolo | dice qué tarjeta es |
| Claude | `request_id`, `request.tool_use_id`, `request.agent_id` | es un identificador (`[A-Za-z0-9_.:-]`, hasta 200) | encamina la respuesta |
| Claude | `permission_suggestions` vacío o nulo; `blocked_path` y `decision_reason` nulos; `multiSelect` y `requires_user_interaction` falsos | tiene ese valor | no dice nada; `requires_user_interaction: true` se avisa |
| Codex | `id`, `params.threadId`, `turnId`, `itemId`, `approvalId` | es un identificador | encamina la respuesta |
| Codex | `jsonrpc`; `startedAtMs`; `method` en preguntas y formularios | «2.0»; un entero; uno de los cinco que se atienden | constante, hora de envío y clase de tarjeta |
| Codex | `isOther` e `isSecret` falsos o nulos; `mode`, `type` y `required` del formulario | tienen el valor corriente; en `required`, todos los nombres son de campos mostrados | no dicen nada; un campo no obligatorio se avisa |
| Codex | `_meta` y `autoResolutionMs` nulos; `options` nulo o vacío | tienen ese valor | no dicen nada; `isBlocking` y un plazo se avisan |
| OpenCode | `id`, `sessionID` | es un identificador | encamina la respuesta |
| OpenCode | del campo: `type: string`, `hidden` falso, `when` nulo, `required` | tienen ese valor; en `required`, uno de los dos | no dicen nada; si no es `true`, se avisa, igual que `custom: true` |
| OpenCode | `metadata` de una pregunta | es exactamente `{kind: "question", tool: {messageID, id}}` con dos identificadores | dice qué llamada pregunta |

**Garantía de lo que sale a un fichero versionado** · 2026-12-25

El agente recibe el texto que escribió la persona. Lo que la bitácora extrae de él sale sin correos, sin la carpeta personal y sin el nombre de la cuenta. `journal.write` lo aplica al resumen, las decisiones, los pendientes, la continuidad y los avisos antes de tocar el disco, venga de donde venga el texto; la captura del turno lo aplica antes, para que un correo no se corte por la mitad. Las cuentas genéricas (`root`, `runner`, `dev`, `docker`, `claude`…, lista cerrada en `redact.py`) no se sustituyen como palabra; su carpeta personal, sí. `git@servidor:org/repo` no cuenta como correo.

La carpeta personal se reconoce con cualquier separador, como `/c/Users/…`, `/mnt/c/Users/…`, con nombre corto 8.3 y con guiones (`C--Users-<cuenta>-…`). Límites declarados: no se reconoce codificada (`%5C`, `%2F`), ni como recurso de red (`\\localhost\C$\…`), ni un correo con `%40` o con la arroba de ancho completo. Tampoco medio correo que una versión anterior ya hubiera cortado al guardarlo.

Adónde llega un mensaje o una nota de la consola:

| Destino | Qué recibe |
|---|---|
| El agente | El texto real; un secreto, su marca |
| Notas de la consola (estado local, sin versionar) | El texto real; un secreto, su marca |
| `.claude/session-prompts-*` (sin versionar) | Decisiones y pendientes, sin secretos ni datos personales; nunca el turno |
| Cola de `SessionEnd` y su pendiente (sin versionar) | Identificadores, motivo, carpeta y ruta de la transcripción; nada de lo escrito |
| `docs/knowledge/journal/` (versionado) | Sin secretos ni datos personales, desde esta corrección |
| Resumen por IA del cierre (opcional) | Las decisiones y pendientes ya anonimizados |
| Kairos, kairos-mem y otros adaptadores de memoria | Las entradas del journal ya anonimizadas, y encima `redactar_para`, que no cambia |
| Conocimiento aprobado | Nada automático: solo lo que propone un agente y aprueba el Curator; oculta secretos, no correos ni rutas |
| Jira | Nada automático: textos del ledger, sin secretos; no quita correos ni rutas |
| Confluence | `docs/` sin el journal; publica los documentos como están |
| Exportación de casos | Sin secretos, correos ni rutas personales |
| Panel exportado y resumen de actividad | Sin secretos ni datos personales |

Las entradas ya escritas no se reescriben: si llevan un correo o una ruta, siguen así en el repositorio y así se envían a la memoria, sin secretos.

**Garantía al guardar o entregar un texto** · 2026-12-24

Un texto que se guarda de forma duradera o se entrega a un agente nunca se recorta en silencio: cada tramo que `redactar` ocultaría tiene que ser un valor delimitado según una lista blanca. Cualquier otro tramo cuenta como recorte.

- `redact.py` es el único que decide, en `revisar(valor, donde)`: da el texto redactado, el motivo y un mensaje con el texto, la línea y qué hacer. La decisión sale de los mismos tramos que se acaban de ocultar, no de otra búsqueda. `redactar_valores` es esa misma función.
- **Valor delimitado**: letras (también con tilde), cifras y los signos `. _ ~ + / = @ % : ! # ^ * ? -`, y `$` si no abre `$(`, `${` o `$[`. Al final admite hasta tres signos de cierre: `, ) ] }`. Queda fuera todo lo demás: espacios, saltos, barra invertida, comillas, comas en medio, `;`, `|`, `&`, `<`, `>`, el acento grave, los caracteres invisibles y las escrituras sin espacios.
- **Direcciones y rutas**: en `https://token:…@servidor/ruta` se oculta solo la credencial si el servidor y la ruta no parecen otro secreto. Si lo oculto se llevaría un servidor, una dirección o una ruta (`password=./copia.sql`), es recorte (`direccion_oculta`).
- **El valor va en la misma línea que su nombre**: una línea entera tras `token:` es texto, así que cuenta como recorte. Un token con formato propio (`ghp_…`, un JWT) sí puede ocupar la línea.
- **Excepciones**: el valor entero es `${NOMBRE}`; el valor entre comillas de un par `"password": "<tu-clave>"`; una marca de redacción ya escrita; y una clave privada que se puede comprobar (la envoltura mide lo que declara), también con el mismo prefijo de diff o de cita en cada línea, o con los saltos que la rodean.
- **Ejemplos de documentación** entre BEGIN y END, por lista blanca: vacío, puntos suspensivos, una racha de `x` o de `*`, el principio de una clave seguido de puntos suspensivos y, entre `<>`, `[]` o puntos suspensivos, unas pocas palabras que solo dicen «aquí va la clave».
- En una estructura JSON se decide sobre cada valor original, con el nombre de su campo. Una lista de textos se lee también como los argumentos de una orden.
- Quien guarda o entrega rechaza con el estado `text_would_be_cut`, sin escribir ni borrar nada.
- Cada función que llama al redactor está clasificada en `agent-kits/shared/test_inventario_de_consumidores_del_redactor.py`. Una función nueva sin clasificar rompe la prueba. Sigue los alias y los envoltorios del mismo fichero; un envoltorio que use otro fichero se añade a mano, y la prueba lo dice.

Inventario de consumidores (`git grep` y análisis del código; la lista completa por función, con su clase, está en la prueba):

| Qué hace con el texto | Quién | Si se recortaría |
|---|---|---|
| Guarda conocimiento | `knowledge-curation.py`: propuesta, evidencia, decisión, motivo, metadatos y sustitución | Rechaza; el candidato queda intacto |
| Exporta conocimiento aprobado | `knowledge-curation.py`: paquete | Rechaza ante cualquier redacción |
| Guarda una plantilla | `category-template.py`: `configure` | Rechaza; al revisar una categoría, solo falla ese documento |
| Hace aprobar | consola: permiso y pregunta del agente; `plan-review.py` y `serve_panel.py`: plan | Ante cualquier diferencia, no se aprueba sin haber mostrado el texto exacto |
| Entrega a un agente o guarda lo que escribe la persona | consola: título, mensaje, respuesta, nota y preparación de tarea; `plan-review.py`: comentarios | Rechaza y conserva lo escrito |
| Escribe en el ledger, cita el journal, resuelve la integración o emite un recibo de fuentes | `ledger-write.py`, `knowledge-view.py`, `integration-route.py`, `source-snapshot.py` | Ya rechazaban ante cualquier redacción |
| No puede rechazar | `journal.py` (entrada de sesión), `jira-flow.py` (comentario), `export-cases.py` (casos), notas guardadas por una versión anterior | Avisa de que falta texto |
| Guarda un extracto corto | captura del turno, continuidad del journal, resumen de actividad | No aplica: no es el texto entero |
| Envía a un servidor de memoria | `kairos.py`, `_projection.py`, `jira-flow.py` | `redactar_para` lanza un error |
| Solo muestra | panel, consola, `/doctor`, informes y búsquedas | La marca queda a la vista |

**Evidencia de la corrección** · 2026-12-24

- Los siete hallazgos de esta tarea (1, 2, 3, 5, 7 y 8, más el hueco entre BEGIN y END) se reproducen con las pruebas en rojo; ninguno era falso. El 9 queda como deuda.
- Contra `2703777`: 40 000 mezclas de claves privadas de cuatro clases, líneas a medias, tokens y JSON; ninguna oculta menos, y redactar dos veces da lo mismo. La búsqueda es lineal: 320 000 caracteres en menos de 0,05 s.
- El comprobador copiado de Kairos sigue cerrando con el END de cualquier clase. No se edita: nuestra regla va antes y es más estricta, y ningún caso del contrato mezcla clases.
- El informe JSON se redacta ya valor a valor también en `code-context.py`, `context-footprint.py`, `source-snapshot.py` y `doctor.py`, que tenían el mismo defecto.
- La huella de `agent-activity-store.py` se renueva: las 32 cargas de módulos y ficheros son idénticas a las de `a09b2c2`.
- GREEN: conocimiento, consola, panel, journal, revisión del plan, Jira, hooks y salida de datos, `4974 passed, 49 skipped, 1 failed`; el fallo es un plazo con la máquina al 100 % (`test_un_backend_agota_su_plazo_y_el_acierto_del_otro_se_conserva`) y pasa tres veces repetido solo. `node --test` de la consola, `98` de 98.
- `/doctor`: `291 passed, 1 failed`; el fallo era el redactor falso de la prueba, que no tenía `redactar_valores`. Corregido y repetido: `5 passed`.
- En las `serie` de redacción, journal y conocimiento, `43 passed, 1 failed`: `test_coste_de_cadena_cr_en_frio` pasa de su tope de 5 s con la máquina cargada. En tiempo de proceso cuesta lo mismo que en `a09b2c2`: 3,0 s por MiB.
- Las `serie` de actividad, panel, plan, casos y router: `23 passed, 1 failed`. Falla `test_real_opencode_v2_adapter_location_and_idle`, que espera 2,5 s a un proceso real. Con la máquina al 100 %, esa prueba y la del tope de 5 s fallan también con el código de `a09b2c2`: hay que repetirlas en una máquina libre o en la CI.
- Límites: una clave PGP o cifrada con cabeceras no se puede comprobar, así que cuenta como otro texto y se rechaza. Un valor delimitado oculto (`token=…`) sigue siendo aprobable, con la marca a la vista.

**Evidencia de la corrección 2** · 2026-12-24

- Los hallazgos 1 a 6 se reproducen con las pruebas en rojo; ninguno es falso. El 1 ocurría con los tres programas: con un salto real en la orden, el JSON de la vista previa lo convertía en `\n` y el valor oculto se llevaba las líneas siguientes.
- Se pueden aprobar: `curl -H "Authorization: Bearer …" https://…`, `TOKEN=… ./script.sh`, `docker run -e PASSWORD=… img`, `export API_KEY="…"; ls`, `curl -u ana:… https://… | jq .`, `mysql -p… base < x.sql`, `git clone https://ghp_…@…`.
- Solo se pueden denegar: `export API_KEY=…; ls` sin comillas, `…?token=…&otro=1`, `--set password=…,replicas=0`, `TOKEN=$(orden larga)`, comillas escapadas dentro de `bash -c "…"` y una contraseña con espacios. La redacción se lleva el signo pegado al valor desde la 5.0.1; enseñarlo dejaría a la vista algo que hoy se oculta.
- Propiedad: 25 000 textos con otra semilla, 11 285 aceptados, ninguno pierde una palabra, un salto, un espacio ni un signo. Contra `2703777` y `a09b2c2`, 30 000 textos con BEGIN y END dentro de valores: ninguno oculta menos y redactar dos veces da lo mismo.
- De los 1159 documentos Markdown del repositorio, 25 tienen algo que ocultar y 19 se rechazarían. Son documentos que hablan de la propia redacción (`` `DB_PASSWORD=`, `` y expresiones regulares) o código como `token = secrets.token_hex(32)`.
- Coste con 19 entradas hostiles y la máquina cargada, la peor en segundos de reloj (`redactar` / decidir / `redactar_valores`; antes, `redactar` de `a09b2c2`): 16 000 caracteres, 0,42 / 0,38 / 0,44 (0,42); 256 KiB, 6,0 / 6,9 / 7,0 (6,0); 1 MiB, 36,6 / 39,5 / 46,3 (24,0). Esa misma entrada (`curl -u a:b1` repetido) en tiempo de CPU: 256 KiB, 2,9 / 3,0 / 3,1 (3,0); 1 MiB, 11,7 / 12,9 / 12,5 (12,3). Lo que más se encarece son muchos bloques PEM seguidos: de 1,2 a 4,9 s de CPU con 1 MiB. Todo crece en proporción al texto.
- La prueba de coste mide CPU, no reloj, y falla con el patrón cuadrático de antes (27,5 s frente a 3,5 s).
- `send`, `answer`, `create` y la llegada de una solicitud miden el texto antes de tomar el cerrojo del gestor.
- Suites, con la máquina al 100 %: redacción, conocimiento, planes, journal, actividad, `/doctor`, Jira, plantillas, casos, salida de red y cifras publicadas, 5816 passed, 5 failed, 25 skipped; consola y revisión del plan, 1233 passed, 1 failed, 1 skipped; coste de la decisión, 24 passed; `node --test` de la consola, 98 pass.
- Los 6 fallos dependen del plazo. `test_missing_corrupt_or_hardlinked_ignore_preserves_state[hardlink]` y `test_inventory_command_captures_multiline_json_without_shell_or_input` pasan al repetirlos. Las tres `test_memory_journal_citations_*` (plazo de 0,25 s, que incluye cargar los módulos) y `test_real_shared_launcher_captures_metadata` pasan unas veces y otras no con el mismo código; cargar `redact.py` cuesta lo mismo que antes (42,9 ms en compilar sus patrones).
- Sigue en rojo aquí `test_redact_para.py::test_coste_de_cadena_cr_en_frio`: 5,7 s de reloj y su tope es 5. `redactar_para` gasta la misma CPU que en `a09b2c2` (2,98 y 2,88 s). Hay que repetirla con la máquina libre.
- `lint_plugin.py`: 0 errores, 0 avisos. `evals/check.py`: 0 errores. `export-interop.py --check`: 86 ficheros al día. `check-handbook.py`: al día.

**Decisión del usuario tras la revisión 3** · 2026-12-24

La T-01 agotó sus tres intentos con la misma clase de defecto en la aprobación. El usuario abre un ciclo nuevo y elige «Ver la orden completa»: si una orden lleva algo oculto, «Permitir» queda desactivado hasta que la persona pulsa «Mostrar completa» y ve el texto exacto que se va a ejecutar, secreto incluido. Solo se muestra en el navegador, en local, y no se guarda. En las notas y los planes se corrige que no se pierda el servidor.

**Evidencia de la corrección 3** · 2026-12-24

- **Hallazgo 1**: `https://token:…@servidor/ruta` conserva el servidor y la ruta. Si llevan una consulta, otra arroba o algo que parece un token, siguen ocultos y el texto se rechaza con `direccion_oculta`. Propiedad con 6000 direcciones generadas: ningún trozo de secreto que ocultaba la redacción de referencia (`66f4c31`) queda a la vista.
- **Hallazgos 2, 3, 5 y 6**: en las aprobaciones los cierra el diseño, porque cualquier diferencia obliga a ver el original. Al guardar o entregar, un valor que es una ruta con más de un tramo se rechaza (2 y 6). El 3 no pierde texto: el signo de comentario forma parte del valor. El 5 sí puede perder texto útil: el nombre de un paquete que empieza por `sk-` se sustituye por la marca, a la vista de quien escribe. Lo mismo pasa con `TOKEN= palabra1`.
- **Hallazgo 4**: los mensajes ya llegaban al agente con los correos y rutas escritos. Las notas se guardaban con `<correo>` y así entraban en el encargo del agente; ahora conservan correos y rutas. Las notas ya guardadas no se pueden recuperar.
- **Hallazgo 7**: `console_common.reviewed` da el texto y el motivo en una llamada, y `Notes.list` la usa.
- Se retira `motivo_de_recorte`, `cut_reason`, las dos expresiones que reconocían asignaciones de shell y PowerShell, y el parámetro `where` de `approval_view`.
- Dos huecos previos que salen al aplicar la garantía: Codex pide permiso para cambiar ficheros sin repetir los cambios, y la consola dejaba aprobar sin verlos; ahora los toma de la operación abierta o solo deja rechazar. OpenCode mostraba tres campos de la solicitud; ahora se muestran todos.
- Propiedad: 32 textos de las revisiones 1 a 3 y siete corrientes, cada uno como texto y como campo, y 700 solicitudes generadas. Si se ofrece «Permitir», la vista es igual al original; si no, sin el recibo de esa solicitud se rechaza y el original mostrado se puede reconstruir carácter a carácter.
- Un secreto sembrado no aparece, tras mostrarlo y permitir, en ningún fichero del proyecto de prueba, ni en las respuestas de sesiones, actividad, planes y memoria, ni en la salida del proceso.
- GREEN: redacción, conocimiento, journal, planes, actividad y plantillas, `5663 passed, 26 skipped`. Consola, panel, planes, actividad, journal, espejos de documentación, salida de red y cifras publicadas, `3406 passed, 26 skipped, 1 failed`; el fallo (`test_la_respuesta_de_la_consola_se_mide_con_sus_sesiones`) depende de una lectura en segundo plano y pasa al repetirlo solo. `node --test` de la consola, `106 pass`.
- Pruebas `serie` (coste y procesos reales) de redacción, journal, planes, consola, panel y actividad: `78 passed`.
- `lint_plugin.py`: 0 errores, 0 avisos. `evals/check.py`: 0 errores. `export-interop.py --check`: 86 ficheros al día. `check-handbook.py`: al día.
- Límites: más de 2000 caracteres hacen necesaria «Mostrar completa». Claude ejecuta los mismos datos que se mostraron, porque viajan en la respuesta; Codex y OpenCode solo reciben la decisión. Una contraseña corriente en una dirección (`https://ana:palabra1@…`) no se reconoce como secreto, igual que antes.
- Sin comprobar: un lector de pantalla y los tres programas nativos; se ha probado con sus protocolos simulados.

**Ajuste de la vista de aprobación** · 2026-12-24

- Motivo: si «Mostrar completa» sale casi siempre, se pulsa por costumbre y deja de proteger. Con Codex pasaba en casi todas las solicitudes, porque traen la carpeta de trabajo.
- Adónde llega la vista de una solicitud (título, contenido, etiquetas y opciones): solo a la respuesta de `GET …/sessions/<id>`, que sale con `no-store`, y a la tarjeta de la página. No entra en `sessions.json`, la actividad, las notas, los planes, la memoria ni los eventos de la sesión, y desaparece al resolverse. Los nombres de las herramientas, que sí quedan en los eventos, siguen anonimizados.
- Adónde llegan las secciones de un plan en revisión: solo a `api/review` del panel servido. El panel exportado no las lleva. `serve_panel.py` deja de comparar su propia vista con la del dueño, porque ya no oculta nada más que él; se retiran `_served_review` y el parámetro `must_show`.
- Solicitudes de los tres programas con la forma que envían (carpeta de trabajo, identificadores y metadatos): sin secretos se permiten directamente; con un token hace falta el original.
- Navegador real: Edge sin ventana, con el servidor de prueba y un programa simulado. El caso nuevo de `tests/e2e/control-center.mjs` comprueba que no hay «Permitir», llega con el tabulador a «Mostrar completa», lee el texto exacto con el foco en él, permite, y mira que el secreto no queda en la página, los campos, la dirección, el historial ni el almacenamiento, al decidir y al cambiar de sesión. Falla si se quita el foco.
- Los 10 casos del recorrido pasan con plazos de 10 minutos. Con los suyos, cinco casos anteriores agotaron su plazo con la máquina al 100 %; el nuevo tiene 180 s y ha tardado entre 49 y 138 s.
- GREEN: consola, panel, planes, actividad, espejos de documentación, salida de red y cifras publicadas, `3569 passed, 24 skipped, 2 failed`. Los dos fallos fijaban que las secciones de un plan salieran anonimizadas; ahora comprueban la regla nueva y que lo demás no cambia: `173 passed, 2 skipped` en sus ficheros. `node --test` de la consola, `106 pass`.

**Evidencia de la corrección 4** · 2026-12-25

- Los nueve hallazgos se reproducen con las pruebas en rojo; ninguno es falso.
- **H1**: propiedad por driver y clase de solicitud. Se añade un campo inventado, con ocho formas de valor, en cada nivel del mensaje nativo: o se ve, o hay que pedir el original, que lo contiene. Otra prueba pone una frase en el sitio de cada campo técnico y también se enseña. Una pregunta corriente con descripciones se contesta directamente en los tres drivers, pero solo con los mensajes simulados de esa prueba: a los de Codex y OpenCode les faltaban campos que el programa envía siempre (corregido en la corrección 5).
- **H1, de paso**: las preguntas de varias respuestas se pueden contestar con varias. Una pregunta que no se puede representar (sin identificador, repetida, con opciones que no son objetos) lo dice y solo se puede cancelar; antes desaparecía o rompía la sesión.
- **H2**: cada etiqueta, opción y descripción se pinta entera, en la vista exacta y en el original. En Edge se mide que una opción de más de 1600 caracteres no queda cortada y vuelve al agente igual.
- **H3**: un turno, un aporte a mano, un estado de una versión anterior y lo que lee el resumen por IA salen sin correo, carpeta personal ni cuenta; las entradas de otras sesiones no cambian un byte. `redactar_para` y los contratos con Kairos y kairos-mem no se tocan.
- **H4**: la vista exacta que puede no caber dice sus líneas y caracteres y recibe el foco.
- **H5**: al aceptar la decisión se quita la tarjeta antes de leer. Si falla la respuesta y también la lectura, se quita el original y hay que volver a pedirlo.
- **H6**: cada solicitud ocupa como mucho 12 KiB al enviarse. Ocho solicitudes hostiles con las capacidades al máximo se leen y se rechazan.
- **H7**: los nombres se cuentan antes de escribirlos; el pico baja de 153 MiB a menos de 8.
- **H8**: se reconocen por el nombre Unicode (relleno, hueco, unión, selector), no por una lista. Una prueba recorre todo Unicode. No se marcan los signos que apilan letras en jemer o birmano: se usan en texto corriente y cambian el dibujo de su vecina.
- **H9**: en la ruta de una dirección con credencial, un código (`a1b2-c3d4`, `4821`) sigue oculto y el texto se rechaza con `direccion_oculta`. Pasa también con una versión como `v1.2.3`.
- Navegador real (Edge, programa simulado): el caso del secreto se amplía con una pregunta de opciones largas, contestada con el teclado, y con la lectura que falla tras decidir. Pasa, igual que el de la respuesta perdida, con plazos de 10 minutos. Los otros ocho casos no se han repetido: con la máquina al 100 %, uno solo tardó 481 s.
- GREEN, con la máquina al 100 %: consola, salida de red, cifras publicadas y consumidores del redactor, `1457 passed, 1 skipped`; journal, captura y actividad, `1583 passed, 13 skipped`; redacción, planes y exportación de casos, `1239 passed, 18 skipped`; panel, memoria, conocimiento, Jira, Confluence, espejos de documentación, salida de red y cifras publicadas, `6085 passed, 15 skipped`; `serie` de redacción, journal y consola, `94 passed`. `node --test` de la consola, `111 pass`.
- Fallos vistos y resueltos: el inventario de consumidores del redactor y una medida de memoria que contaba la carga del módulo. Tres pruebas de plazo (`test_memory_journal_citations_report_an_empty_complete_read` y dos de `test_hooks_shell.py`) fallaron con la carga y pasan al repetirlas.
- Plazos que siguen fallando a ratos en esta máquina: `test_a_slow_catalog_cannot_reserve_all_readers_while_other_projects_wait` (1,5 s) pasa 2 de 7 veces a solas y 5 de 5 con un plazo de 30 s, en 0,9 a 3,4 s, así que no espera al cerrojo. Dos casos de `test_console_encoding.py` agotan sus 120 s al ejecutar `lint_plugin.py`, que terminado a mano da 0 errores. No se han comparado con la versión anterior bajo la misma carga: hay que verlos en la CI. `test_memory_snapshot_reports_relative_provenance` y `test_large_projection_does_not_hold_the_global_session_lock` fallaron una vez y pasan al repetirlas.
- `lint_plugin.py`: 0 errores, 0 avisos. `evals/check.py`: 0 errores. `export-interop.py --check`: 86 ficheros al día. `check-handbook.py`: al día.
- Límites: si el entorno envía propuestas de permiso o un motivo, se enseñan como «Otros datos de la solicitud». Los formatos de los tres programas se han probado con mensajes simulados, no con los programas reales. Las entradas del journal escritas antes conservan lo que tuvieran.
- Sin comprobar: un lector de pantalla y los tres programas nativos.

**Evidencia de la corrección 5** · 2026-12-25

- Los diez hallazgos se reproducen con las pruebas en rojo; ninguno es falso.
- **Regla que cierra la clase**: lo que la tarjeta no conoce se pinta, también en una pregunta. Que a la lista de campos omitidos le falte uno ya no obliga a pulsar «Mostrar completa»; solo hace la tarjeta más larga.
- **H1, de dónde salen los mensajes de las pruebas**: Codex 0.169.0, tipos generados en local con `codex app-server generate-ts --experimental`. `isBlocking`, `autoResolutionMs`, `_meta` y `options` nulo son como decía la revisión. OpenCode 2.0.12, código de su programa: una pregunta lleva siempre `metadata` y `custom: true`, y un campo sin `required: true` es opcional. Claude Code 2.1.353, texto de su programa: `requires_user_interaction` es verdadero cuando no se debe ofrecer una aprobación de un toque, y siempre en la herramienta de preguntas; se enseña como aviso.
- **H1, conducta**: una pregunta y un formulario corrientes se contestan sin «Mostrar completa» en los tres programas, y una pregunta libre de Codex también, con `options` nulo, vacío o ausente.
- **H2**: propiedad en los tres programas y las nueve clases de solicitud. Cada campo del mensaje se quita o se cambia por 26 valores que se parecen entre sí, y se añaden diez campos más, con diez de esos valores (la primera pasada los probó todos). Dos mensajes que dicen cosas distintas nunca dan la misma tarjeta exacta.
- **H3**: la continuidad se anonimiza al fusionarla. El texto de una versión anterior se anonimiza entero antes de extraer sus frases, y las frases antes de recortarlas.
- **H4**: la página envía la posición de la opción y el núcleo entrega al programa el valor. Con opciones, un texto libre se rechaza.
- **H5 y H6**: cuentas genéricas, `git@servidor:`, carpeta con guiones y `/mnt/<unidad>`. Los límites están en la garantía de lo que sale a un fichero versionado.
- **H7**: si la solicitud trae otros cambios que la operación, se ven los dos. Una operación con una lista o un objeto como identificador solo se puede rechazar.
- **H8 y H9**: al llenarse los 12 KiB de la tarjeta no se redacta nada más, y más de ocho preguntas se descartan antes de darles nombre.
- **H10**: en una racha de barras ya no se prueba la racha entera desde cada barra. La prueba compara la CPU de un texto con la de otro ocho veces mayor: era entre 38 y 58 veces más, y ahora menos de 24.
- GREEN: consola exacta, límites nativos, sesiones, los tres controladores e inventario de consumidores, 258 en verde. Redacción y valores delimitados, 488. Journal, solo las pruebas de datos personales, capturas, registros y continuidad, 300 en verde y 5 omitidas (171 sin elegir). Red de los hooks y cifras publicadas, 103. `node --test tests/console-approval.test.mjs`, 14.
- Sin terminar por lentitud de la máquina: la suite entera del journal se paró tras 83 pruebas y la del panel y la documentación tras 99, sin fallos hasta ahí. No se han completado `test_console_measure.py`, `test_console_encoding.py` y `test_console_contrast.py`; en una pasada anterior, cortada, falló `test_arranca_sin_reventar_en_consola_no_utf8` con `lint_plugin.py` en `ascii`; repetidas solas, las ocho pruebas de ese programa pasan. No se guardó el error de aquella pasada.
- `lint_plugin.py`: 0 errores, 0 avisos. `evals/check.py`: 0 errores. `export-interop.py --check`: 86 ficheros al día. Los manuales PDF no cambian: no se ha tocado ninguna de sus guías.
- Límites: un formulario de Codex con el modo `openaiForm` y una pregunta de OpenCode de varias respuestas (`multiselect`) siguen necesitando la interfaz nativa; solo se pueden cancelar aquí. En un permiso con `requires_user_interaction`, Claude puede tener un aviso que no envía por este canal: la tarjeta enseña la marca, pero deja permitir.
- Sin comprobar: los tres programas en una sesión real, qué otros campos añade Claude a sus preguntas, un lector de pantalla y el recorrido en navegador, cuya comprobación de la respuesta se ha cambiado y no se ha ejecutado.

### T-02 — La guía de migración dice que el inicio de sesión funciona y desde qué versión

- **Descripción**: La guía de la 5.0.0 y su espejo retiran el aviso de que `kairos-mem login` no funciona, fijan Kairos 0.7.0 y kairos-mem 1.4.3 y explican los tokens de CI. `/doctor` avisa de la caducidad de un token usado como fichero de clave.
- **Changelog**: La guía de migración explica cómo iniciar sesión en Kairos 0.7.0 y cómo crear un token para CI, y `/doctor` avisa cuando el token de un fichero de clave está a punto de caducar.
- **Estado**: completado
- **Cerrada**: 2026-12-25
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 2h · real —
- **Dependencias**: —
- **Archivos**: `docs/guides/migration-5.0.md`, `docs/en/guides/migration-5.0.md`, `skills/knowledge-services/references/kairos.md`, `skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/scripts/test_caducidad_credencial_aviso.py`, `skills/knowledge-services/scripts/test_kairos_doctor.py`, `skills/knowledge-services/scripts/test_kairos_salud.py`, `CHANGELOG.md`, `CHANGELOG.es.md`
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_caducidad_credencial_aviso.py skills/knowledge-services/scripts/test_kairos_doctor.py skills/knowledge-services/scripts/test_kairos_salud.py` → verde.
  - `python -m pytest -q tests/test_docs_have_an_english_mirror.py` → verde.

**Criterios de aceptación**

- [x] Las dos guías dicen lo mismo, no conservan el aviso, piden Kairos 0.7.0 y enlazan su guía de conexión.
- [x] Cada orden de la guía existe en `lib/cli.mjs` de kairos-mem 1.4.3.
- [x] La documentación que explica cómo conseguir una clave habla de tokens de CI que caducan.
- [x] Un fichero de clave con un token `mpo_` se acepta, y `/doctor` avisa de su caducidad a 14 días o menos.

RED: `skills/knowledge-services/scripts/test_caducidad_credencial_aviso.py` falló con 4 failed, 20 passed: /doctor no pregunta la caducidad del token de un fichero de clave · 2026-12-24.

RED: `skills/knowledge-services/scripts/test_caducidad_credencial_aviso.py` falló con 3 failed: la consulta de caducidad colgada deja la cola sin comprobar y ni las guías ni la ayuda piden lectura y escritura · 2026-12-24.

**Evidencia** · 2026-12-24

- GREEN: `110 passed` en `test_caducidad_credencial_aviso.py`, `test_kairos_doctor.py` y `test_kairos_salud.py`; `303 passed` en los espejos en inglés, la documentación frente al código y los manuales.
- Las órdenes de la guía (`login --url`, `--device`, `setup --url --project --yes --client opencode`, `status --json`) se han leído en `lib/cli.mjs` de kairos-mem 1.4.3. Sin `--scope`, `login` pide ya lectura y escritura.
- El ancla `connect-by-signing-in-without-a-key` existe en `docs/install.md` de v0.7.0 y tiene edición en español; cada guía enlaza la suya.
- El código no comprobaba el prefijo de las claves: `mpo_` ya se aceptaba y ahora lo fija una prueba. `/doctor` pregunta la fecha a `GET /v1/auth/me` con cada credencial que el servidor ha aceptado; sin fecha no hay aviso ni error.
- Los manuales en PDF no incluyen estas páginas: `check-handbook.py` los da por vigentes.

**Evidencia de la corrección** · 2026-12-24

- Hallazgos 4 y 6 confirmados. La política de captura exige lectura, así que un token de solo escritura no sirve en `write_key_file`: lo dicen las dos guías, la referencia, la ayuda del campo y el remedio de `/doctor`.
- La caducidad se consulta al final, con un tope de 1 s: colgada, la cola conserva sus 5 s enteros.
- GREEN: knowledge-services completas y las siete suites de redacción, `4000 passed, 8 skipped`; espejos, documentación, manuales e interop, `451 passed, 1 skipped`.
- La guía instala kairos-mem 1.5.0 (dato del coordinador, sin comprobar aquí por falta de red). El mínimo sigue siendo 1.4.3 y la copia del contrato no cambia.

**Evidencia de la corrección 2** · 2026-12-24

- Hallazgo 7: las dos guías enlazan kairos-mem 1.5.1 y la recomiendan en Windows. El mínimo por contrato sigue siendo 1.4.3. El paquete lo ha comprobado el coordinador; aquí no hay red.

### T-03 — Los contratos copiados de Kairos y kairos-mem corresponden a las versiones publicadas

- **Descripción**: Los esquemas, los ejemplos y el contrato de línea de comandos se comparan con v0.7.0 y con kairos-mem 1.4.3. El contrato de identidad y errores se pone al día con las respuestas de v0.7.0, que traen `kind`, `client_name` y la cabecera `WWW-Authenticate`.
- **Changelog**: Cuando a tu credencial de Kairos le falta un permiso, `/doctor` vuelve a decir qué revisar también con Kairos 0.7.0.
- **Estado**: completado
- **Cerrada**: 2026-12-25
- **Tipo**: chore
- **Tiempo IA (ejec.)**: est. 1h · real —
- **Dependencias**: —
- **Archivos**: `skills/knowledge-services/backends/kairos_assets/schema-provenance.json`, `skills/knowledge-services/backends/kairos_assets/errores.json`, `skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/scripts/test_kairos_salud.py`, `skills/knowledge-services/scripts/test_kairos_doctor.py`, `CHANGELOG.md`, `CHANGELOG.es.md`, `skills/knowledge-services/scripts/fixtures/kairos_contract/` (contrato y respuestas), `skills/knowledge-services/scripts/fixtures/kairos_mem_cli_v1/PROCEDENCIA.json`, `skills/knowledge-services/scripts/test_kairos_contrato_fixtures.py`, `agent-kits/shared/test_mcp_client_clasificacion_errores.py`
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_kairos_contrato_fixtures.py skills/knowledge-services/scripts/test_kairos_mem_contrato_cli.py agent-kits/shared/test_mcp_client_clasificacion_errores.py` → verde.

**Criterios de aceptación**

- [x] Los ficheros copiados coinciden con las etiquetas publicadas y su procedencia lo dice.
- [x] La respuesta de identidad del contrato de Kairos 0.7.0 y sus 401 pasan el validador, y un campo desconocido se sigue detectando.
- [x] El adaptador trata igual un 401 con `WWW-Authenticate`.
- [x] El rechazo que dice qué permiso falta, nuevo en el MCP de 0.7.0, conserva la clase `configuracion` y su remedio.

RED: `skills/knowledge-services/scripts/test_kairos_contrato_fixtures.py` falló con 44 failed, 93 passed: el validador rechaza las respuestas de identidad y de error de Kairos 0.7.0 · 2026-12-24.

RED: `skills/knowledge-services/scripts/test_kairos_salud.py,test_kairos_doctor.py` falló con 6 failed, 55 passed: el texto de Kairos 0.7.0 que dice que permiso falta no se reconoce y pierde su clase y su remedio · 2026-12-24.

RED: `skills/knowledge-services/scripts/test_kairos_salud.py` falló con 1 failed: el rechazo por captura desactivada con su código no se reconoce como configuración · 2026-12-24.

**Evidencia** · 2026-12-24

- Comparados con v0.7.0: los 2 esquemas y 30 ejemplos de `kairos_assets`, sin diferencias. Con kairos-mem 1.4.3 (`883ff37`): los 21 ficheros del contrato de línea de comandos, sin diferencias. Solo cambia su procedencia.
- `kairos_contract` se escribió a mano y sí estaba atrasado: pasa a la forma de v0.7.0. Una clase de credencial o una acción nuevas se aceptan, porque Kairos las declara abiertas.
- El MCP de 0.7.0 alarga el rechazo por permisos con el que falta. El adaptador comparaba el texto entero: una publicación pendiente habría pasado a fallo permanente en vez de quedar como problema de configuración. Corregido con una regla cerrada.
- GREEN: `193 passed` en el contrato, la línea de comandos y la clasificación de errores; `957 passed, 6 skipped` en las suites de Kairos tras la regla nueva; `1303 passed, 8 skipped` en knowledge-services completas antes de ella.
- Transversales: `1757 passed, 17 skipped, 6 failed` en la primera pasada; cuatro fallos eran la huella revisada de `agent-activity-store.py`, renovada tras comprobar que carga los mismos módulos, y dos fueron por carga de la máquina. Repetidas con la documentación, el diagnóstico y el paquete npm: `806 passed, 1 skipped` en journal, captura, actividad, curación, salida a red y línea roja de la cola.
- `lint_plugin.py`: 0 errores, 0 avisos. `evals/check.py`: 0 errores. `export-interop.py --check`: 86 ficheros al día. `scope-check.py`: 0 fuera de alcance.
- Sin comprobar: un servidor de Kairos 0.7.0 real, el inicio de sesión de kairos-mem y las pruebas en Linux.

**Evidencia de la corrección** · 2026-12-24

- Hallazgo 10 confirmado; la regla está en `skills/knowledge-services/backends/kairos_assets/errores.json`, no en la ruta que cita la tabla. Acepta el texto con y sin `[code=capture_disabled]`, y ningún otro sufijo.
- GREEN: dentro de las `4000 passed` de T-02.

## Revisión de dos lentes — intento 1: T-01, T-02 y T-03 (T-01, T-02, T-03)

**Veredicto del plugin**: gaps (T-01, T-02)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01","T-02","T-03"],"hallazgos":[{"correccion":"lo que se guarda de forma duradera se conserva entero o se rechaza con un estado propio","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:124; agent-kits/shared/knowledge-curation.py:177: aprobada con 354 de 531 caracteres y sin «Remedio»","gap":"Proponer o aprobar conocimiento que cita una línea BEGIN sin cierre guarda la nota cortada, sin aviso, y borra el candidato","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"si lo ocultado es más que un valor delimitado, la solicitud cuenta como recortada y solo admite denegar o cancelar","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/console_sessions.py:213-218: vista cortada en la línea BEGIN, choices allow y deny, truncated=False","gap":"CWE-451: la consola ofrece permitir una orden cuyo final ha quedado oculto","grado":"Important","id":"H2","origen":["C"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"un texto que se ejecuta o se guarda se entrega entero o se rechaza con un motivo visible","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/console_sessions.py:262 y 292; console_state.py:88","gap":"El mensaje de la persona llega cortado al agente, sin error, y puede perder una instrucción","grado":"Important","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"las guías y la referencia piden lectura y escritura en write_key_file, también para capturar","estado":"pendiente","evidencia":"docs/guides/migration-5.0.md:79-80; docs/en/guides/migration-5.0.md:79; skills/knowledge-services/references/kairos.md:28; store_auth.py:27 de v0.7.0","gap":"La guía lleva a crear un token de solo escritura para write_key_file, que no puede leer la política de captura ni publicar","grado":"Important","id":"H4","origen":["A"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"redactar cada valor antes de serializar","estado":"pendiente","evidencia":"category-template.py:403; knowledge-curation.py:81","gap":"category-template redacta el JSON ya serializado y puede devolverlo inválido","grado":"Minor","id":"H5","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"lo opcional no quita tiempo a lo demás","estado":"pendiente","evidencia":"kairos.py:1509: con auth/me colgado, 2,02 s y entrega sin comprobar","gap":"La consulta de caducidad puede gastar el plazo de la fila de entrega y ocultar una cola atascada","grado":"Minor","id":"H6","origen":["B"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"cerrar solo con un END de la misma familia","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:123","gap":"CWE-532: una clave normal se da por cerrada con un END de PGP y el resto queda visible en turno y actividad","grado":"Minor","id":"H7","origen":["C"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"ocultar antes de cortar, o descartar la palabra partida","estado":"pendiente","evidencia":"agent-kits/shared/agent-activity-store.py:1034","gap":"El corte a 8.192 de la actividad puede partir un token y dejar visible parte; es previo","grado":"Minor","id":"H8","origen":["C"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"la redacción local puede ser más estricta que el contrato","estado":"deuda","evidencia":"redact.py: clave_mpo_…, 7mpo_…","gap":"Un token pegado a letras, guion bajo o cifras queda legible en local; el contrato lo pide para el envío; es previo","grado":"Minor","id":"H9","origen":["C"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"clasificar el texto real como configuración","estado":"pendiente","evidencia":"skills/knowledge-services/scripts/fixtures/kairos_contract/errores.json:31","gap":"El rechazo por captura desactivada llega con el sufijo de código desde Kairos 0.5.0 y se da por permanente; es previo","grado":"Minor","id":"H10","origen":["B"],"reclasificado_desde":null,"tareas":["T-03"]}],"id":"R1:T-01,T-02,T-03","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-01":"con-hallazgos","T-02":"con-hallazgos","T-03":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"tokens y credenciales en rutas y contenido"},"D":{"marcada":false,"motivo":"el selector no encuentra motivos"},"rango":"2703777..3404720"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | Proponer o aprobar conocimiento que cita una línea BEGIN sin cierre guarda la nota cortada, sin aviso, y borra el candidato (B) | T-01 | pendiente: lo que se guarda de forma duradera se conserva entero o se rechaza con un estado propio | agent-kits/shared/redact.py:124; agent-kits/shared/knowledge-curation.py:177: aprobada con 354 de 531 caracteres y sin «Remedio» |
| 2 | Important | CWE-451: la consola ofrece permitir una orden cuyo final ha quedado oculto (C) | T-01 | pendiente: si lo ocultado es más que un valor delimitado, la solicitud cuenta como recortada y solo admite denegar o cancelar | skills/plugin-panel/scripts/console_sessions.py:213-218: vista cortada en la línea BEGIN, choices allow y deny, truncated=False |
| 3 | Important | El mensaje de la persona llega cortado al agente, sin error, y puede perder una instrucción (B) | T-01 | pendiente: un texto que se ejecuta o se guarda se entrega entero o se rechaza con un motivo visible | skills/plugin-panel/scripts/console_sessions.py:262 y 292; console_state.py:88 |
| 4 | Important | La guía lleva a crear un token de solo escritura para write_key_file, que no puede leer la política de captura ni publicar (A) | T-02 | pendiente: las guías y la referencia piden lectura y escritura en write_key_file, también para capturar | docs/guides/migration-5.0.md:79-80; docs/en/guides/migration-5.0.md:79; skills/knowledge-services/references/kairos.md:28; store_auth.py:27 de v0.7.0 |
| 5 | Minor | category-template redacta el JSON ya serializado y puede devolverlo inválido (B) | T-01 | pendiente: redactar cada valor antes de serializar | category-template.py:403; knowledge-curation.py:81 |
| 6 | Minor | La consulta de caducidad puede gastar el plazo de la fila de entrega y ocultar una cola atascada (B) | T-02 | pendiente: lo opcional no quita tiempo a lo demás | kairos.py:1509: con auth/me colgado, 2,02 s y entrega sin comprobar |
| 7 | Minor | CWE-532: una clave normal se da por cerrada con un END de PGP y el resto queda visible en turno y actividad (C) | T-01 | pendiente: cerrar solo con un END de la misma familia | agent-kits/shared/redact.py:123 |
| 8 | Minor | El corte a 8.192 de la actividad puede partir un token y dejar visible parte; es previo (C) | T-01 | pendiente: ocultar antes de cortar, o descartar la palabra partida | agent-kits/shared/agent-activity-store.py:1034 |
| 9 | Minor | Un token pegado a letras, guion bajo o cifras queda legible en local; el contrato lo pide para el envío; es previo (C) | T-01 | deuda aceptada: la redacción local puede ser más estricta que el contrato | redact.py: clave_mpo_…, 7mpo_… |
| 10 | Minor | El rechazo por captura desactivada llega con el sufijo de código desde Kairos 0.5.0 y se da por permanente; es previo (B) | T-03 | pendiente: clasificar el texto real como configuración | skills/knowledge-services/scripts/fixtures/kairos_contract/errores.json:31 |

Selección (`review-lens-select`, `2703777..3404720`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 4 Important, 6 Minor. Por tarea: T-01 con hallazgos, T-02 con hallazgos, T-03 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 2: T-01, T-02 y T-03 (T-01, T-02, T-03)

**Veredicto del plugin**: gaps (T-01, T-02, T-03)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01","T-02","T-03"],"hallazgos":[{"correccion":"la decisión sale de los tramos que de verdad se ocultan: solo se aprueba si cada uno es un valor delimitado por lista blanca","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:49 y 174; skills/plugin-panel/scripts/console_sessions.py:218: vista previa sin las dos órdenes siguientes, choices allow y deny, truncated=False","gap":"CWE-451: la consola deja permitir una operación con líneas enteras ocultas cuando una asignación sin comillas (TOKEN=…) precede a un salto escapado","grado":"Important","id":"H1","origen":["C","B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"un valor entre comillas que cruza una línea nunca es un valor delimitado para quien guarda o aprueba","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:60 y 174; knowledge-curation.py:174; plan-review.py:184: status complete sin «Remedio»; plan aprobado sin su Fase 2","gap":"Una nota o un plan que cita una clave JSON con las comillas sin cerrar pierde párrafos enteros en silencio al aprobarse","grado":"Important","id":"H2","origen":["B","A"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"patrón sin retroceso y prueba de coste con barras","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:142: 40.000 barras, 19,3 s","gap":"CWE-1333: motivo_de_recorte es cuadrático con barras invertidas entre BEGIN y END","grado":"Minor","id":"H3","origen":["B","C"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"calcular los tramos de todas las reglas sobre el texto original y unirlos","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:504","gap":"CWE-532: redactar oculta menos que antes si el END que cierra está dentro de un valor secreto","grado":"Minor","id":"H4","origen":["C"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"admitir marcadores sin contenido por lista blanca y decir qué no se puede comprobar y en qué texto","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:151; knowledge-curation.py:179 y 782","gap":"Se rechazan ejemplos habituales de documentación y claves en un diff o una cita, con un mensaje a veces falso; con una sustitución limpia no se dice que la línea está en el original","grado":"Minor","id":"H5","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"seguir alias y envoltorios, o prometer menos","estado":"pendiente","evidencia":"agent-kits/shared/test_inventario_de_consumidores_del_redactor.py:81-90","gap":"La prueba del inventario no ve un alias de importación, un getattr ni un envoltorio del redactor","grado":"Minor","id":"H6","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"enlazar la 1.5.1 y recomendarla como mínimo en Windows","estado":"pendiente","evidencia":"docs/guides/migration-5.0.md:52; docs/en/guides/migration-5.0.md:52","gap":"CWE-426: las guías enlazan kairos-mem 1.5.0, que en Windows tiene un fallo corregido en la 1.5.1","grado":"Minor","id":"H7","origen":["A","C"],"reclasificado_desde":null,"tareas":["T-02"]}],"id":"R2:T-01,T-02,T-03","intento":2,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-ejecutada"},"registro":"revision","resultado":{"T-01":"indeterminada","T-02":"indeterminada","T-03":"indeterminada"},"seleccion":{"C":{"marcada":true,"motivo":"redacción de secretos y aprobaciones"},"D":{"marcada":true,"motivo":"ruta: skills/training-data-services/scripts/export-cases.py (export); no se encargó en este intento"},"rango":"a09b2c2..498ab0d"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | CWE-451: la consola deja permitir una operación con líneas enteras ocultas cuando una asignación sin comillas (TOKEN=…) precede a un salto escapado (C, B) | T-01 | pendiente: la decisión sale de los tramos que de verdad se ocultan: solo se aprueba si cada uno es un valor delimitado por lista blanca | agent-kits/shared/redact.py:49 y 174; skills/plugin-panel/scripts/console_sessions.py:218: vista previa sin las dos órdenes siguientes, choices allow y deny, truncated=False |
| 2 | Important | Una nota o un plan que cita una clave JSON con las comillas sin cerrar pierde párrafos enteros en silencio al aprobarse (B, A) | T-01 | pendiente: un valor entre comillas que cruza una línea nunca es un valor delimitado para quien guarda o aprueba | agent-kits/shared/redact.py:60 y 174; knowledge-curation.py:174; plan-review.py:184: status complete sin «Remedio»; plan aprobado sin su Fase 2 |
| 3 | Minor | CWE-1333: motivo_de_recorte es cuadrático con barras invertidas entre BEGIN y END (B, C) | T-01 | pendiente: patrón sin retroceso y prueba de coste con barras | agent-kits/shared/redact.py:142: 40.000 barras, 19,3 s |
| 4 | Minor | CWE-532: redactar oculta menos que antes si el END que cierra está dentro de un valor secreto (C) | T-01 | pendiente: calcular los tramos de todas las reglas sobre el texto original y unirlos | agent-kits/shared/redact.py:504 |
| 5 | Minor | Se rechazan ejemplos habituales de documentación y claves en un diff o una cita, con un mensaje a veces falso; con una sustitución limpia no se dice que la línea está en el original (B) | T-01 | pendiente: admitir marcadores sin contenido por lista blanca y decir qué no se puede comprobar y en qué texto | agent-kits/shared/redact.py:151; knowledge-curation.py:179 y 782 |
| 6 | Minor | La prueba del inventario no ve un alias de importación, un getattr ni un envoltorio del redactor (B) | T-01 | pendiente: seguir alias y envoltorios, o prometer menos | agent-kits/shared/test_inventario_de_consumidores_del_redactor.py:81-90 |
| 7 | Minor | CWE-426: las guías enlazan kairos-mem 1.5.0, que en Windows tiene un fallo corregido en la 1.5.1 (A, C) | T-02 | pendiente: enlazar la 1.5.1 y recomendarla como mínimo en Windows | docs/guides/migration-5.0.md:52; docs/en/guides/migration-5.0.md:52 |

Selección (`review-lens-select`, `a09b2c2..498ab0d`): C marcada · D marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no ejecutada. Resultado: 0 Critical, 2 Important, 5 Minor. Por tarea: T-01 indeterminada, T-02 indeterminada, T-03 indeterminada.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 3: T-01 (T-01)

**Veredicto del plugin**: gaps (T-01)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01"],"hallazgos":[{"correccion":"en una URL lo oculto acaba antes de la arroba; si incluye servidor o ruta, cuenta como recorte","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:230 y 265: la vista acaba en la credencial; también al guardar una nota y al enviar un mensaje","gap":"CWE-451: con credenciales en una URL se oculta también el servidor y la ruta, y la solicitud se puede aprobar","grado":"Important","id":"H1","origen":["C","B","A"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"para aprobar, el valor va pegado a su nombre o dentro de las comillas de su cabecera; con un espacio en medio, solo denegar","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:233 y 246-262: varias formas de shell y PowerShell aceptadas y ejecutadas con scripts inocuos","gap":"CWE-451: la palabra oculta puede ser la orden si un espacio la separa del supuesto nombre","grado":"Important","id":"H2","origen":["C"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"un valor sin comillas no contiene inicios de comentario ni literales que ejecuten","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:230: un WHERE visible queda comentado","gap":"CWE-451: el valor oculto puede llevar un comentario que cambia lo que hace el texto visible","grado":"Important","id":"H3","origen":["C"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"lo que se somete a aprobación no pierde ningún servidor","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/console_common.py:73-78 y 97-98: scp y git clone por SSH","gap":"CWE-451: la vista previa cambia usuario@servidor por <correo> y oculta el destino; es previo","grado":"Important","id":"H4","origen":["C","A"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"para aprobar, un token suelto sin nombre, cabecera ni URL solo se puede denegar","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:66 y 244: nombre de paquete con prefijo sk-","gap":"CWE-451: un token con formato propio puede ser el nombre de lo que se ejecuta","grado":"Important","id":"H5","origen":["C"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"para aprobar, un valor que empieza por arroba, barra, punto o virgulilla cuenta como recorte","estado":"pendiente","evidencia":"curl -F con un fichero, docker -v con una ruta, variable que se ejecuta después","gap":"CWE-451: se aceptan valores delimitados que son rutas, ficheros o variables","grado":"Minor","id":"H6","origen":["C"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"una sola llamada da el texto y el motivo","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/console_state.py:84: 1,69 a 3,09 s de CPU cerca del tope","gap":"Las notas de una tarea se redactan dos veces en cada lectura","grado":"Minor","id":"H7","origen":["D"],"reclasificado_desde":null,"tareas":["T-01"]}],"id":"R3:T-01","intento":3,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"hallazgos"},"registro":"revision","resultado":{"T-01":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"redacción de secretos y aprobaciones"},"D":{"marcada":true,"motivo":"ruta: export-cases.py (export); se revisa también a09b2c2..498ab0d"},"rango":"da083bd..6bf0b64"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | CWE-451: con credenciales en una URL se oculta también el servidor y la ruta, y la solicitud se puede aprobar (C, B, A) | T-01 | pendiente: en una URL lo oculto acaba antes de la arroba; si incluye servidor o ruta, cuenta como recorte | agent-kits/shared/redact.py:230 y 265: la vista acaba en la credencial; también al guardar una nota y al enviar un mensaje |
| 2 | Important | CWE-451: la palabra oculta puede ser la orden si un espacio la separa del supuesto nombre (C) | T-01 | pendiente: para aprobar, el valor va pegado a su nombre o dentro de las comillas de su cabecera; con un espacio en medio, solo denegar | agent-kits/shared/redact.py:233 y 246-262: varias formas de shell y PowerShell aceptadas y ejecutadas con scripts inocuos |
| 3 | Important | CWE-451: el valor oculto puede llevar un comentario que cambia lo que hace el texto visible (C) | T-01 | pendiente: un valor sin comillas no contiene inicios de comentario ni literales que ejecuten | agent-kits/shared/redact.py:230: un WHERE visible queda comentado |
| 4 | Important | CWE-451: la vista previa cambia usuario@servidor por <correo> y oculta el destino; es previo (C, A) | T-01 | pendiente: lo que se somete a aprobación no pierde ningún servidor | skills/plugin-panel/scripts/console_common.py:73-78 y 97-98: scp y git clone por SSH |
| 5 | Important | CWE-451: un token con formato propio puede ser el nombre de lo que se ejecuta (C) | T-01 | pendiente: para aprobar, un token suelto sin nombre, cabecera ni URL solo se puede denegar | agent-kits/shared/redact.py:66 y 244: nombre de paquete con prefijo sk- |
| 6 | Minor | CWE-451: se aceptan valores delimitados que son rutas, ficheros o variables (C) | T-01 | pendiente: para aprobar, un valor que empieza por arroba, barra, punto o virgulilla cuenta como recorte | curl -F con un fichero, docker -v con una ruta, variable que se ejecuta después |
| 7 | Minor | Las notas de una tarea se redactan dos veces en cada lectura (D) | T-01 | pendiente: una sola llamada da el texto y el motivo | skills/plugin-panel/scripts/console_state.py:84: 1,69 a 3,09 s de CPU cerca del tope |

Selección (`review-lens-select`, `da083bd..6bf0b64`): C marcada · D marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D con hallazgos. Resultado: 0 Critical, 5 Important, 2 Minor. Por tarea: T-01 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 4: T-01 — ciclo 2, abierto con OK del usuario: «Ver la orden completa» (T-01)

**Veredicto del plugin**: gaps (T-01)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01"],"hallazgos":[{"correccion":"la exactitud se decide sobre el mensaje nativo completo; lo que la tarjeta no pinta va en la vista o la solicitud deja de ser exacta","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/console_claude.py:60-64; console_codex.py:144-156; console_opencode.py:132-138: se responde sin haberlo mostrado en los tres drivers","gap":"CWE-451: las preguntas se declaran exactas aunque ocultan la descripción de cada opción y otros campos","grado":"Important","id":"H1","origen":["C","A"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"cada etiqueta y cada opción entera se pinta como texto con saltos; el selector solo elige","estado":"pendiente","evidencia":"skills/plugin-panel/assets/console-sessions.js, paintFields: opción de 2835 caracteres, 12485 px en un control de 520; los saltos y espacios se colapsan","gap":"CWE-451: Mostrar completa no enseña las opciones largas de una pregunta, que quedan cortadas en el selector","grado":"Important","id":"H2","origen":["C","A"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"el agente recibe el texto real y lo que va a un fichero versionado o a un servidor de memoria se anonimiza en la captura o al escribir","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/console_state.py, Notes.add, y de ahí console_service.py, journal-prompt.py y journal.py: reproducida la cadena; antes salía anonimizado","gap":"CWE-359: el correo o la ruta personal de una nota acaba en el journal versionado y puede llegar a Kairos","grado":"Important","id":"H3","origen":["C"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"el mismo aviso y el mismo acceso por teclado que el texto original","estado":"pendiente","evidencia":"skills/plugin-panel/assets/control-center.css:13: 200 de 375 px visibles, sin aviso ni tabindex","gap":"CWE-451: una vista exacta puede dejar el final de la orden fuera del recuadro sin decirlo","grado":"Minor","id":"H4","origen":["B","C"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"quitar el original en cuanto el servidor acepta la decisión","estado":"pendiente","evidencia":"skills/plugin-panel/assets/console-sessions.js, answer: visible a los 4 s","gap":"CWE-200: el secreto sigue en la página si la decisión se acepta y falla la lectura siguiente","grado":"Minor","id":"H5","origen":["B","C"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"medir el tope sobre lo que se envía","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/console_common.py, approval_view: response_budget 413","gap":"Ocho solicitudes con caracteres invisibles dejan la sesión sin lectura","grado":"Minor","id":"H6","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"contar el tamaño de los nombres antes de construirlos","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/console_common.py, exact_rows: 84 KiB de entrada, 153 MiB de pico","gap":"CWE-770: el nombre del campo se multiplica por cada hijo antes de medir","grado":"Minor","id":"H7","origen":["D"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"añadirlos a la lista","estado":"pendiente","evidencia":"agent-kits/shared/redact.py, _VACIOS_RE: U+1D159, U+13441, U+16FE4 y U+FFFC","gap":"Hay glifos en blanco que no se marcan como invisibles","grado":"Minor","id":"H8","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"tratar como posible secreto una ruta con esas piezas","estado":"pendiente","evidencia":"agent-kits/shared/redact.py, _PARECE_UN_TOKEN_RE: piezas con guiones o solo cifras","gap":"CWE-532: una dirección con credenciales puede destapar en su ruta un código que antes quedaba oculto","grado":"Minor","id":"H9","origen":["C"],"reclasificado_desde":null,"tareas":["T-01"]}],"id":"R4:T-01","intento":4,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"hallazgos"},"registro":"revision","resultado":{"T-01":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"ruta: console_sessions.py (sessions); contenido: private-key"},"D":{"marcada":true,"motivo":"contenido: console-sessions.js (await-en-bucle)"},"rango":"6bf0b64..9e7ca76"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | CWE-451: las preguntas se declaran exactas aunque ocultan la descripción de cada opción y otros campos (C, A) | T-01 | pendiente: la exactitud se decide sobre el mensaje nativo completo; lo que la tarjeta no pinta va en la vista o la solicitud deja de ser exacta | skills/plugin-panel/scripts/console_claude.py:60-64; console_codex.py:144-156; console_opencode.py:132-138: se responde sin haberlo mostrado en los tres drivers |
| 2 | Important | CWE-451: Mostrar completa no enseña las opciones largas de una pregunta, que quedan cortadas en el selector (C, A) | T-01 | pendiente: cada etiqueta y cada opción entera se pinta como texto con saltos; el selector solo elige | skills/plugin-panel/assets/console-sessions.js, paintFields: opción de 2835 caracteres, 12485 px en un control de 520; los saltos y espacios se colapsan |
| 3 | Important | CWE-359: el correo o la ruta personal de una nota acaba en el journal versionado y puede llegar a Kairos (C) | T-01 | pendiente: el agente recibe el texto real y lo que va a un fichero versionado o a un servidor de memoria se anonimiza en la captura o al escribir | skills/plugin-panel/scripts/console_state.py, Notes.add, y de ahí console_service.py, journal-prompt.py y journal.py: reproducida la cadena; antes salía anonimizado |
| 4 | Minor | CWE-451: una vista exacta puede dejar el final de la orden fuera del recuadro sin decirlo (B, C) | T-01 | pendiente: el mismo aviso y el mismo acceso por teclado que el texto original | skills/plugin-panel/assets/control-center.css:13: 200 de 375 px visibles, sin aviso ni tabindex |
| 5 | Minor | CWE-200: el secreto sigue en la página si la decisión se acepta y falla la lectura siguiente (B, C) | T-01 | pendiente: quitar el original en cuanto el servidor acepta la decisión | skills/plugin-panel/assets/console-sessions.js, answer: visible a los 4 s |
| 6 | Minor | Ocho solicitudes con caracteres invisibles dejan la sesión sin lectura (B) | T-01 | pendiente: medir el tope sobre lo que se envía | skills/plugin-panel/scripts/console_common.py, approval_view: response_budget 413 |
| 7 | Minor | CWE-770: el nombre del campo se multiplica por cada hijo antes de medir (D) | T-01 | pendiente: contar el tamaño de los nombres antes de construirlos | skills/plugin-panel/scripts/console_common.py, exact_rows: 84 KiB de entrada, 153 MiB de pico |
| 8 | Minor | Hay glifos en blanco que no se marcan como invisibles (B) | T-01 | pendiente: añadirlos a la lista | agent-kits/shared/redact.py, _VACIOS_RE: U+1D159, U+13441, U+16FE4 y U+FFFC |
| 9 | Minor | CWE-532: una dirección con credenciales puede destapar en su ruta un código que antes quedaba oculto (C) | T-01 | pendiente: tratar como posible secreto una ruta con esas piezas | agent-kits/shared/redact.py, _PARECE_UN_TOKEN_RE: piezas con guiones o solo cifras |

Selección (`review-lens-select`, `6bf0b64..9e7ca76`): C marcada · D marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D con hallazgos. Resultado: 0 Critical, 3 Important, 6 Minor. Por tarea: T-01 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 5: T-01 (T-01)

**Veredicto del plugin**: gaps (T-01)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01"],"hallazgos":[{"correccion":"formas del esquema real: omitir solo por valor o forma exacta, pintar como nota lo que informa y usar esos mensajes en las pruebas","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/console_codex.py:77-79 y console_opencode.py:44: isBlocking, autoResolutionMs y _meta en Codex, metadata y custom en OpenCode, no están en las listas; el ledger afirma lo contrario","gap":"Toda pregunta real de Codex y de OpenCode obliga a pulsar Mostrar completa, así que el aviso deja de proteger","grado":"Important","id":"H1","origen":["A","B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"solo cuenta como enseñado lo que se pinta; el valor se omite solo si es idéntico en tipo y contenido a la etiqueta, y si no es texto o está vacío se escribe como JSON","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/console_common.py:175 y console_opencode.py:60: valor vacío o null sin nota, y 1 y su texto se ven iguales","gap":"CWE-451: un formulario se declara exacto aunque la opción envía un valor que la tarjeta no enseña; regresión","grado":"Important","id":"H2","origen":["C"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"anonimizar tras fusionar la continuidad y antes de extraer frases del texto heredado","estado":"pendiente","evidencia":"agent-kits/shared/journal.py:1897 y 2153-2164; journal-prompt.py:355","gap":"CWE-359: el journal puede conservar un correo por la continuidad de la misma sesión o por un corte anterior a la anonimización","grado":"Minor","id":"H3","origen":["A","B","C"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"enviar por posición de la opción","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/console_opencode.py:202: decision_uncertain y después request_not_pending","gap":"Con etiquetas repetidas en OpenCode, la tarjeta ofrece una respuesta que nunca se envía y la solicitud se pierde","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"ampliar las cuentas genéricas y no tratar git@servidor: como correo","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:935: dev, build, docker, jenkins","gap":"El journal pierde palabras corrientes si la cuenta se llama como una de ellas, y git@servidor se trata como correo","grado":"Minor","id":"H5","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"cubrir la forma con guiones y /mnt; el resto, límite declarado","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:868: carpeta de proyectos con guiones, /mnt/unidad, %5C y %40","gap":"CWE-359: hay formas de la carpeta personal que no se quitan","grado":"Minor","id":"H6","origen":["C"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"si el mensaje ya lo trae y difiere, enseñarlo aparte","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/console_codex.py:206","gap":"El campo changes de Codex se sustituye por el de la operación sin decirlo; no alcanzable con el esquema actual","grado":"Minor","id":"H7","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"sumar el tamaño en bruto y no redactar más al pasar del tope","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/console_sessions.py:182-193: 913 KiB, 14,4 s de CPU frente a 0,02","gap":"CWE-770: una pregunta grande se redacta entera y después se descarta por el tope","grado":"Minor","id":"H8","origen":["D"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"comprobar el máximo antes","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/console_common.py:199-206 y console_codex.py:89: 9000 preguntas, 4,4 s","gap":"CWE-407: field_ids es cuadrática y se llama antes de limitar a 8 preguntas","grado":"Minor","id":"H9","origen":["D"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"la barra no puede preceder a la ruta","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:868: 20000 barras, 4,2 s con un plazo de 5 s","gap":"CWE-1333: con carpeta personal POSIX, una racha de barras cuesta tiempo cuadrático en la captura del turno","grado":"Minor","id":"H10","origen":["D"],"reclasificado_desde":null,"tareas":["T-01"]}],"id":"R5:T-01","intento":5,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"hallazgos"},"registro":"revision","resultado":{"T-01":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"ruta: console_sessions.py y console-sessions.js (sessions)"},"D":{"marcada":true,"motivo":"contenido: console-sessions.js (await-en-bucle), console_common.py (concat-en-bucle)"},"rango":"cf21960..4399aee"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | Toda pregunta real de Codex y de OpenCode obliga a pulsar Mostrar completa, así que el aviso deja de proteger (A, B) | T-01 | pendiente: formas del esquema real: omitir solo por valor o forma exacta, pintar como nota lo que informa y usar esos mensajes en las pruebas | skills/plugin-panel/scripts/console_codex.py:77-79 y console_opencode.py:44: isBlocking, autoResolutionMs y _meta en Codex, metadata y custom en OpenCode, no están en las listas; el ledger afirma lo contrario |
| 2 | Important | CWE-451: un formulario se declara exacto aunque la opción envía un valor que la tarjeta no enseña; regresión (C) | T-01 | pendiente: solo cuenta como enseñado lo que se pinta; el valor se omite solo si es idéntico en tipo y contenido a la etiqueta, y si no es texto o está vacío se escribe como JSON | skills/plugin-panel/scripts/console_common.py:175 y console_opencode.py:60: valor vacío o null sin nota, y 1 y su texto se ven iguales |
| 3 | Minor | CWE-359: el journal puede conservar un correo por la continuidad de la misma sesión o por un corte anterior a la anonimización (A, B, C) | T-01 | pendiente: anonimizar tras fusionar la continuidad y antes de extraer frases del texto heredado | agent-kits/shared/journal.py:1897 y 2153-2164; journal-prompt.py:355 |
| 4 | Minor | Con etiquetas repetidas en OpenCode, la tarjeta ofrece una respuesta que nunca se envía y la solicitud se pierde (B) | T-01 | pendiente: enviar por posición de la opción | skills/plugin-panel/scripts/console_opencode.py:202: decision_uncertain y después request_not_pending |
| 5 | Minor | El journal pierde palabras corrientes si la cuenta se llama como una de ellas, y git@servidor se trata como correo (B) | T-01 | pendiente: ampliar las cuentas genéricas y no tratar git@servidor: como correo | agent-kits/shared/redact.py:935: dev, build, docker, jenkins |
| 6 | Minor | CWE-359: hay formas de la carpeta personal que no se quitan (C) | T-01 | pendiente: cubrir la forma con guiones y /mnt; el resto, límite declarado | agent-kits/shared/redact.py:868: carpeta de proyectos con guiones, /mnt/unidad, %5C y %40 |
| 7 | Minor | El campo changes de Codex se sustituye por el de la operación sin decirlo; no alcanzable con el esquema actual (B) | T-01 | pendiente: si el mensaje ya lo trae y difiere, enseñarlo aparte | skills/plugin-panel/scripts/console_codex.py:206 |
| 8 | Minor | CWE-770: una pregunta grande se redacta entera y después se descarta por el tope (D) | T-01 | pendiente: sumar el tamaño en bruto y no redactar más al pasar del tope | skills/plugin-panel/scripts/console_sessions.py:182-193: 913 KiB, 14,4 s de CPU frente a 0,02 |
| 9 | Minor | CWE-407: field_ids es cuadrática y se llama antes de limitar a 8 preguntas (D) | T-01 | pendiente: comprobar el máximo antes | skills/plugin-panel/scripts/console_common.py:199-206 y console_codex.py:89: 9000 preguntas, 4,4 s |
| 10 | Minor | CWE-1333: con carpeta personal POSIX, una racha de barras cuesta tiempo cuadrático en la captura del turno (D) | T-01 | pendiente: la barra no puede preceder a la ruta | agent-kits/shared/redact.py:868: 20000 barras, 4,2 s con un plazo de 5 s |

Selección (`review-lens-select`, `cf21960..4399aee`): C marcada · D marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D con hallazgos. Resultado: 0 Critical, 2 Important, 8 Minor. Por tarea: T-01 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 6: T-01 (T-01)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01"],"hallazgos":[{"correccion":"admitirlo en los textos de una pregunta, nunca en una orden","estado":"deuda","evidencia":"skills/plugin-panel/scripts/console_common.py:119: visible(clean) no admite emoji; en los planes ya se admite","gap":"Un emoji corriente con selector de dibujo, como el de aviso, obliga a pulsar Mostrar completa en una pregunta","grado":"Minor","id":"H1","origen":["A","B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"completar desde la operación solo si kind es command o falta; si no, solo rechazar","estado":"deuda","evidencia":"skills/plugin-panel/scripts/console_codex.py:214-215; en el código público de Codex rust-v0.169.0, bespoke_event_handling.rs solo deja command nulo en los permisos de red, y la orden lleva el texto que se escribe","gap":"Si Codex pide escribir en un terminal abierto sin enviar la orden, la tarjeta la rellena con la del terminal sin decirlo; no alcanzable con Codex 0.169.0","grado":"Minor","id":"H2","origen":["A"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"decirlo en la nota; no hace falta quitar Permitir","estado":"deuda","evidencia":"skills/plugin-panel/scripts/console_claude.py, asks_you; el límite solo está en el ledger","gap":"CWE-451: la nota de requires_user_interaction no dice que Claude puede tener un aviso que no llega a la consola","grado":"Minor","id":"H3","origen":["C"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"avisarlo en la tarjeta o dejar solo Cancelar","estado":"deuda","evidencia":"console_claude.py y console_codex.py, answer; no autoriza ninguna operación","gap":"CWE-451: en Claude y Codex la respuesta viaja como texto, así que dos opciones con la misma etiqueta no se distinguen y la tarjeta no lo dice","grado":"Minor","id":"H4","origen":["C"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"escribir de otra forma el nombre nativo que coincida con un rótulo propio","estado":"deuda","evidencia":"skills/plugin-panel/scripts/console_common.py, exact_rows","gap":"CWE-451: en Mostrar completa, una clave del agente llamada como un rótulo de la consola se ve igual que él; la real va primero y no se oculta nada","grado":"Minor","id":"H5","origen":["C"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"admitirlos como límite de palabra si la cuenta no es genérica, o declararlo","estado":"deuda","evidencia":"agent-kits/shared/redact.py, anonimizar: sustitución del usuario","gap":"CWE-359: la cuenta pegada a un guion o a un guion bajo no se quita del journal, y ese límite no está declarado","grado":"Minor","id":"H6","origen":["C"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"no descartar las marcas propias del redactor","estado":"deuda","evidencia":"agent-kits/shared/journal-prompt.py:95, 339 y 373: tras anonimizar, la frase empieza por el signo que el filtro descarta","gap":"Una decisión o un pendiente que empieza por un correo o por la cuenta no llega al journal, sin aviso","grado":"Minor","id":"H7","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"añadir la excepción en los dos idiomas y partir la frase","estado":"deuda","evidencia":"docs/observability.md:196, docs/en/observability.md:197, control-center.md:133-135","gap":"Las guías de observabilidad no dicen que las cuentas genéricas no se quitan, y una frase de la guía de la consola es demasiado larga","grado":"Minor","id":"H8","origen":["A"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"texto del ledger corregido al registrar esta revisión","estado":"deuda","evidencia":"skills/plugin-panel/scripts/console_codex.py:193; no es inseguro, la orden está a la vista","gap":"El ledger decía que una operación sin identificador válido solo se puede rechazar; eso solo pasa con una lista o un objeto","grado":"Minor","id":"H9","origen":["A"],"reclasificado_desde":null,"tareas":["T-01"]}],"id":"R6:T-01","intento":6,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-01":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"ruta: console_sessions.py y console-sessions.js (sessions)"},"D":{"marcada":false,"motivo":"sin motivos; la Lente B midió el coste de los gaps 8, 9 y 10"},"rango":"1e22f87..0da30ea"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | Un emoji corriente con selector de dibujo, como el de aviso, obliga a pulsar Mostrar completa en una pregunta (A, B) | T-01 | deuda: admitirlo en los textos de una pregunta, nunca en una orden | skills/plugin-panel/scripts/console_common.py:119: visible(clean) no admite emoji; en los planes ya se admite |
| 2 | Minor | Si Codex pide escribir en un terminal abierto sin enviar la orden, la tarjeta la rellena con la del terminal sin decirlo; no alcanzable con Codex 0.169.0 (A) | T-01 | deuda: completar desde la operación solo si kind es command o falta; si no, solo rechazar | skills/plugin-panel/scripts/console_codex.py:214-215; en el código público de Codex rust-v0.169.0, bespoke_event_handling.rs solo deja command nulo en los permisos de red, y la orden lleva el texto que se escribe |
| 3 | Minor | CWE-451: la nota de requires_user_interaction no dice que Claude puede tener un aviso que no llega a la consola (C) | T-01 | deuda: decirlo en la nota; no hace falta quitar Permitir | skills/plugin-panel/scripts/console_claude.py, asks_you; el límite solo está en el ledger |
| 4 | Minor | CWE-451: en Claude y Codex la respuesta viaja como texto, así que dos opciones con la misma etiqueta no se distinguen y la tarjeta no lo dice (C) | T-01 | deuda: avisarlo en la tarjeta o dejar solo Cancelar | console_claude.py y console_codex.py, answer; no autoriza ninguna operación |
| 5 | Minor | CWE-451: en Mostrar completa, una clave del agente llamada como un rótulo de la consola se ve igual que él; la real va primero y no se oculta nada (C) | T-01 | deuda: escribir de otra forma el nombre nativo que coincida con un rótulo propio | skills/plugin-panel/scripts/console_common.py, exact_rows |
| 6 | Minor | CWE-359: la cuenta pegada a un guion o a un guion bajo no se quita del journal, y ese límite no está declarado (C) | T-01 | deuda: admitirlos como límite de palabra si la cuenta no es genérica, o declararlo | agent-kits/shared/redact.py, anonimizar: sustitución del usuario |
| 7 | Minor | Una decisión o un pendiente que empieza por un correo o por la cuenta no llega al journal, sin aviso (B) | T-01 | deuda: no descartar las marcas propias del redactor | agent-kits/shared/journal-prompt.py:95, 339 y 373: tras anonimizar, la frase empieza por el signo que el filtro descarta |
| 8 | Minor | Las guías de observabilidad no dicen que las cuentas genéricas no se quitan, y una frase de la guía de la consola es demasiado larga (A) | T-01 | deuda: añadir la excepción en los dos idiomas y partir la frase | docs/observability.md:196, docs/en/observability.md:197, control-center.md:133-135 |
| 9 | Minor | El ledger decía que una operación sin identificador válido solo se puede rechazar; eso solo pasa con una lista o un objeto (A) | T-01 | deuda: texto del ledger corregido al registrar esta revisión | skills/plugin-panel/scripts/console_codex.py:193; no es inseguro, la orden está a la vista |

Selección (`review-lens-select`, `1e22f87..0da30ea`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 9 Minor. Por tarea: T-01 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 3: T-02 y T-03 (T-02, T-03)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-02","T-03"],"hallazgos":[{"correccion":"añadir la excepción; la iniciativa solo-kairos-mem sube el mínimo a 1.5.1 para todos","estado":"deuda","evidencia":"skills/knowledge-services/references/kairos.md:70; las guías piden 1.5.1 en Windows","gap":"La referencia da kairos-mem 1.4.3 como suficiente, sin la excepción de Windows que ya tienen las guías","grado":"Minor","id":"H1","origen":["A"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"consultar la caducidad con el tiempo que sobre; desaparece al retirar el modo directo en solo-kairos-mem","estado":"deuda","evidencia":"skills/knowledge-services/backends/kairos.py:1517 y agent-kits/shared/doctor.py:2084: 80 ms por petición, 2,10 s frente a un plazo de 2 s","gap":"Con la consulta de caducidad colgada, /doctor puede dejar sin decir si hay documentos atrasados; lo avisa como verificación incompleta","grado":"Minor","id":"H2","origen":["D"],"reclasificado_desde":null,"tareas":["T-02"]}],"id":"R3:T-02,T-03","intento":3,"lentes":{"A":"hallazgos","B":"sin-hallazgos","C":"sin-hallazgos","D":"hallazgos"},"registro":"revision","resultado":{"T-02":"limpia","T-03":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"alcance de T-02 y T-03: credenciales y guía de acceso"},"D":{"marcada":true,"motivo":"quedó sin ejecutar en el intento 2; se pasa sobre el cambio completo de las dos tareas"},"rango":"498ab0d..db1dec9"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | La referencia da kairos-mem 1.4.3 como suficiente, sin la excepción de Windows que ya tienen las guías (A) | T-02 | deuda: añadir la excepción; la iniciativa solo-kairos-mem sube el mínimo a 1.5.1 para todos | skills/knowledge-services/references/kairos.md:70; las guías piden 1.5.1 en Windows |
| 2 | Minor | Con la consulta de caducidad colgada, /doctor puede dejar sin decir si hay documentos atrasados; lo avisa como verificación incompleta (D) | T-02 | deuda: consultar la caducidad con el tiempo que sobre; desaparece al retirar el modo directo en solo-kairos-mem | skills/knowledge-services/backends/kairos.py:1517 y agent-kits/shared/doctor.py:2084: 80 ms por petición, 2,10 s frente a un plazo de 2 s |

Selección (`review-lens-select`, `498ab0d..db1dec9`): C marcada · D marcada.
Lentes: A con hallazgos · B sin hallazgos · C sin hallazgos · D con hallazgos. Resultado: 0 Critical, 0 Important, 2 Minor. Por tarea: T-02 limpia, T-03 limpia.
<!-- fin del registro de revisión -->
