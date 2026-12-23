# Contrato de adaptador (`backends/<type>.py`)

`knowledge-sync.py` (T-07) es el núcleo de publicación: carga un adaptador por `type` (declarado en
`.claude/knowledge-services/taxonomy.json` → `backends.<id>.type`) y le pasa SOLO las entradas de
`docs/knowledge/approved/` que ya pasaron el filtro de `routing` (fail-closed, CA-09/CA-11). El
núcleo **nunca** menciona un backend concreto; añadir uno nuevo es un fichero nuevo en este
directorio (o en cualquier carpeta que el llamador añada a `--backends-dir`, ver CA-12), sin
tocar `knowledge-sync.py` ni `backends/__init__.py`.

## Adaptadores incluidos y del proyecto

El módulo incluye [Kairos](../references/kairos.md), el cargador (`__init__.py`) y el motor de
entrega reutilizable (`_delivery.py`). El proyecto declara y habilita cada destino en
`taxonomy.json` y autoriza las categorías que puede publicar. Para otro servicio, sigue la guía
[Cómo añadir un backend](../references/add-backend.md).

## Plugins que capturan la sesión por su cuenta

`proveedores-sesion.json` declara los plugins de memoria que capturan sesiones. custom-agents guarda siempre la sesión
y, antes de convertirla en una entrada o de enviarla, pregunta al plugin si ya la capturó. El núcleo
(`agent-kits/shared/captura-delegada.py`) no conoce ningún nombre: para añadir un proveedor basta una entrada nueva con
`id`, `plugin` (nombre en Claude Code y Codex, sin el marketplace), `paquete` (OpenCode), `solo_en_repositorio_git`,
`enlace` (opcional: fichero de la raíz que vale en lugar del repositorio), `aviso` (texto que se muestra) y `consulta`
(opcional: adaptador de esta carpeta, sin `.py`).

El módulo de `consulta` ofrece `estado_de_sesion(raiz, session_id, instante, *, plazo_s)`. Devuelve
`{"capturada": True | False | None, "captura": bool}` o `None` si no hay respuesta fiable dentro del plazo. Solo
`capturada: True` descarta la sesión, o `captura: False` si el plugin podría capturarla: está habilitado en el runtime que
la ejecutó y el proyecto cumple su condición. Una respuesta sin las dos claves vale como `None`. Se ejecuta en el arranque de
sesión: no puede usar la red y conviene que cargue poco. Sin `consulta`, o si el fichero no se entiende, no se descarta
nada.

## Autoridad y recuperación local

El Markdown local es canónico. `knowledge-find.py` recupera ADR/GOT/LES legados y entradas
válidas de `approved/` con su ID completo, versión, estado, evidencia y ruta. Query y relaciones
JSON conservan `version` del conocimiento; `--show --json` conserva `version: 1` del envelope
y añade `knowledge_version`. Las relaciones aprobadas incluyen sus enlaces declarados.

La categoría determina el tipo de consulta, independientemente de la carpeta: DECISION →
`adr`, GOTCHA/PATTERN → `gotcha`, LESSON → `leccion`; una categoría propia usa su etiqueta
normalizada. `aprobado` comparte prioridad con `aceptada`, sin cambiar su estado almacenado.

Los índices locales son metadatos reconstruibles. `ledger-write.py` recompone
`docs/roadmap/<iniciativa>/.ledger-write/hitos-index.json` desde `hitos.jsonl` si falta o cambia
la firma del diario, y lo usa para contar ocurrencias por tarea y estado bajo el cerrojo del
ledger. El índice persistente de aprobados de `--check` del adaptador incluido vive en
`.versiones/.check-v1.json` dentro de su cola documental. Guarda firmas, huellas y textos de
aprobados, más metadatos de recibos y hashes de contenido. Ante datos ausentes, cambiados o una
revisión distinta del adaptador o redactor, se vuelven a leer las fuentes que correspondan.
La comprobación de solo lectura de `/doctor` puede reutilizar esa caché y prescinde de actualizarla.

La lectura local usa reglas compartidas sin cargar adaptadores ni validar conexiones.
Una configuración de servicio inválida no elimina la memoria local; una taxonomía local o
corpus aprobado inválido excluye ese corpus con diagnóstico y conserva el legado válido.
Se rechazan IDs aprobados duplicados y rutas fuera de las carpetas declaradas. Una colisión
entre legado y aprobado hace fallar `--show`/`--related` en vez de elegir el primero.
`candidates/` no participa. Validar carpeta, forma y estado no acredita aprobación humana
o semántica; esta lectura no promueve entradas ni cambia la política del Curator.

El lector común conserva etiquetas de contenido derivado y UUID en JSON, con ID y ruta
exactos dentro de sus límites. La línea compacta antepone «derivado sin autoridad» para
que el recorte no elimine esa distinción en CLI o briefs. Contratos incompletos o
identidades inseguras se descartan; aprobado describe la fuente, no el texto derivado.

Los backends son proyecciones opcionales. Una lectura externa autorizada conserva versiones
válidas; errores o respuestas incompatibles degradan a la recuperación local con motivo. El
versionado del Markdown en Git depende de la política del proyecto consumidor. Una
`respuesta_generada` declara `verificacion: no_verificada`, `autoridad: ninguna` y
`citas_por_afirmacion: false`: sus `source_nodes` son fuentes recuperadas vinculadas, no acreditan
cada afirmación ni convierten el texto generado en conocimiento aprobado.

## Nombre de fichero

`type` → `<type con "-" por "_">.py` (p. ej. `"mi-backend"` → `mi_backend.py`). Los adaptadores
cargados desde un directorio extra pueden usar además `backend_<type>.py` (p. ej. `backend_test.py`
para `type: "test"`), para no chocar de nombre con un adaptador del mismo `type` corto.

## Las 6 funciones obligatorias

| Función | Firma | Qué hace | Efectos permitidos |
|---|---|---|---|
| `health` | `(cfg) -> {"estado": "off"\|"sano"\|"degradado"\|"error", "detalle": str}` | Salud/desfase de red **sin publicar nada**; nunca lanza — cualquier fallo de red/parseo degrada a un `estado` del enum, nunca a una excepción. | Solo lectura (red permitida) |
| `plan` | `(entries, cfg) -> ops` | Calcula las operaciones IDEMPOTENTES a partir de `entries` (YA filtradas por `routing`; el adaptador nunca decide enrutado). Repetir `plan` con las mismas `entries` produce el mismo `ops`. | Ninguno (puro) |
| `apply` | `(ops, cfg) -> result` | Ejecuta `ops`. Si falla a medias, pueden quedar archivos ya actualizados o revocados: el adaptador debe llevar un diario que permita completar el objetivo pendiente, sin rollback global, y nunca borrar nada que no controle. El `knowledge-sync.py` que lo invoca reencola con backoff (nunca dead-letter directo por un solo fallo) y drena la outbox propia ANTES de cada sync fresco. | Escritura (idempotente) |
| `verify` | `(cfg) -> {"ok": bool, "desfase": [...]}` | Compara lo publicado contra la fuente/destino real. Si hay desfase, **nombra el remedio** en `detalle`/`desfase` sin ejecutarlo (CA-16: el reindexado, si aplica, es responsabilidad del servicio externo). Los veredictos son `ok`, `incompleto`, `desfase` y `no_verificable`; solo `ok` sale con exit 0 en `--check`. | Solo lectura (red permitida) |
| `rebuild` | `(entries, cfg) -> result` | Reconstruye la proyección ENTERA desde `entries` (todas las ya enrutadas, no una lista parcial) — mismo resultado que borrar la publicación y repetir `plan`+`apply` desde cero. | Escritura completa |
| `revoke` | `(knowledge_id, cfg) -> result` | Invalida/tombstone una entrada que salió de `approved/`. Puede ser un no-op DECLARADO (una función que exista y no haga nada), pero tiene que existir. | Escritura puntual (o ninguno) |

Nota de diseño (T-07, desviación documentada de la tabla de `design.md`): `rebuild` recibe
`entries` como primer parámetro (no solo `cfg`) porque reconstruir exige saber QUÉ debería
existir; el enrutado sigue siendo responsabilidad exclusiva del núcleo — `rebuild` nunca decide
qué entra, solo cómo se materializa.

`health(cfg)` puede incluir `capacidades`, una lista ordenada de objetos con `nombre` (texto
no vacío), `estado` (uno de los cuatro valores de `health`), `detalle` (texto) y `remedio`
(texto o `null`). Incluye un remedio concreto para cada aviso. `/doctor` muestra una fila
por capacidad con nombre y avisa si su estado es desconocido. Si no recibe filas, conserva
el diagnóstico agregado y llama a `verify()` cuando `health` devuelve `sano`.

## Funciones OPCIONALES del contrato

Además de las 6 obligatorias, un adaptador puede exponer estas; el núcleo las pide con
`getattr(...)` y, si no están, sigue sin ellas (nunca son un requisito de carga).

La lectura se invoca mediante `consultar(cfg, consulta)`: `cfg` contiene la configuración del backend y
`consulta` describe la petición ya autorizada por el router. Esta función opcional devuelve resultados; no
publica ni aprueba conocimiento. La tabla siguiente define su forma y los controles del llamador.

| Función | Firma | Quién la usa | Qué significa que exista |
|---|---|---|---|
| `puede_leer` | `(cfg) -> {"puede": bool, "razon": str}` | el router de `knowledge-find.py --intent` | el backend decide si AUTORIZA una lectura ahora mismo (modo, salud, desfase). Sin `puede: true` exacto, el router no consulta |
| `consultar` | `(cfg, consulta) -> {"aciertos": [...], "descartados": int, "motivo": str}` | el router de `knowledge-find.py --intent` (T-07, CA-12) | **es lo que hace ENRUTABLE a un backend**: un adaptador sin `consultar` puede publicar pero nunca servir una consulta. `consulta` = `{"intent", "texto", "limit", "area", "tipo", "claves", "iniciativa"}`; devuelve `aciertos` (lista), `descartados` (int, lo que se descartó fail-closed) y `motivo` (str); cada acierto tiene que traer `id`, `estado`, `evidencia` y `ruta` canónica (el núcleo descarta, fail-closed, el que no las traiga) y `motivo` NO VACÍO con 0 aciertos significa «no pude servir» → el núcleo degrada a local con ese motivo a la vista (nunca lanza, igual que `health`) |
| `proponer_config` | `(taxonomy, cfg) -> dict` | `knowledge-sync.py --propose-config` | el adaptador sabe proponer su propia configuración a partir de la taxonomía del proyecto |
| `estado_grupo` | `(cfg, consultar_servidor=False) -> {"estado", "origen", "aviso"}` | `knowledge-sync.py --avisos-grupo [--consultar-servidor]` (`/setup`, CA-15) | avisa, ANTES de la primera sincronización, si el destino ya trae contenido de otro origen. Sin respuesta, `no_verificado`. Nunca bloquea (exit 0) |
| `capturar` | `(episodios, cfg) -> {"ok": bool, "encolados": [...], "fallos": [...], "sin_enviar": {motivo: n}}` | `episodic-sync.py` | prepara episodios locales autorizados para el destino. `sin_enviar` (opcional) cuenta las sesiones que no se envían, con su motivo, y el CLI lo dice. Un encolado confirma preparación, y la conciliación determina el estado de entrega. |
| `politica_captura` | `(cfg) -> {"permitida": bool, "detalle": str o None, "conciliar": bool}` | `episodic-sync.py` | decide si se preparan episodios nuevos y si cabe conciliar la cola cuando se deniega la captura |
| `drenar_episodios` | `(cfg, *, solo_conciliar=False) -> dict` | `episodic-sync.py` | procesa la cola episódica o solo concilia entregas previas |

Para la configuración guiada de `/setup`, declara estas dos funciones opcionales:

- `campos_config()` devuelve una lista ordenada de objetos serializables a JSON. Cada campo
  declara `nombre` (clave de `config`), `tipo` (p. ej. `string` o `boolean`) y `ayuda` (texto).
  `secreto` y `requerido` son booleanos opcionales con valor inicial `false`.
  `secreto: true` indica que `/setup` debe pedir la ruta al fichero, y `predeterminado`, si
  aparece, aporta un valor del tipo declarado cuando todavía no hay un valor guardado.
- `validar_config(cfg, raiz)` recibe el objeto `config` propuesto y la raíz del proyecto como
  `Path` absoluto y resuelto de un directorio existente. Devuelve `[]` si la configuración es
  válida o una lista de errores de texto que nombran el campo y omiten sus valores sensibles.
  Comprueba la sintaxis y los metadatos
  locales sin conectar a la red, leer credenciales ni modificar archivos.

`backend-config.py --type <tipo> --campos` imprime la lista en JSON. Con `--validar - --root <proyecto>`,
lee `cfg` desde stdin y sale con código 0 si es válido o con código 1 y los errores en stderr.
La carga del adaptador sigue disponible sin estas funciones. `/setup` remite a su guía si falta alguna.

`consultar` puede añadir el campo genérico opcional `respuesta_generada`. El router
valida su forma y los bindings; no añade autoridad ni un contrato de citas por afirmación.
Los adaptadores que implementan solo las seis funciones siguen siendo compatibles.

### Captura episódica

`episodios` es un iterable de objetos neutros. `cfg` incluye la configuración del backend
y `_root`. En `taxonomy.json`, `backends.<id>.config.journal` controla las sesiones y
`backends.<id>.config.hitos` controla los hitos. El productor incluye cada fuente si su
clave tiene un valor verdadero o se omite. Cada episodio trae `tipo` y `fecha`.

- `sesion` trae `session_id`, `id_entrada`, `resumen` y `continuidad` del journal local.
- `hito` trae `slug`, `origen` y `ocurrencia`. Un cierre incluye `tarea` y `estado`;
  los veredictos, retros y decisiones se identifican con `artefacto`. El productor aporta
  `content` y, cuando procede, `title`.

El adaptador decide identidad, validación y redacción antes de guardar. Devuelve un diccionario
con el veredicto `ok`, una lista `encolados` de identidades preparadas y una lista `fallos`
de diagnósticos de preparación. El CLI solo cuenta los elementos de ambas listas, así que
sus elementos no tienen un esquema impuesto por el núcleo. Si se omiten, toma `ok` como
`true` y cada lista como vacía. Un `ok` falso produce código 1. La entrega se confirma por
separado, mediante la conciliación.

Si existe `politica_captura(cfg)`, devuelve un diccionario con las tres claves de la tabla.
`permitida` y `conciliar` son booleanos. `detalle` es texto y admite `None` si la captura
está permitida. Una política incompleta o inválida deja los episodios en local, avisa
y devuelve código 0 sin preparar ni drenar. Sin la función, se permite la preparación.
Si `permitida` es `false`, el CLI avisa con `detalle` y sale con código 0. Solo llama a
`drenar_episodios(cfg, solo_conciliar=True)` si la función existe y `conciliar` es `true`.
Ese modo consulta el estado de entregas previas y no envía episodios. Con captura permitida,
el CLI llama a `capturar` y luego a `drenar_episodios(cfg)` si existe. En ese informe, un
`motivo` verdadero indica entrega aplazada y el CLI muestra `detalle`, `remedio` o `motivo`,
en ese orden de preferencia.

Los fallos permanentes de validación del adaptador incluido se registran en
`.claude/knowledge-services/_delivery/kairos/episodica/proyecto-<project_id>-<huella-destino>/dead-letter/<hash>.causa.json`
con `status: permanente`, causa saneada, `event_id` si se conoce e `intentos: 0`. Se guarda el
diagnóstico y se descarta el cuerpo inválido.

## Motor de entrega reutilizable

`_delivery.py` reutiliza `outbox.py`. Cada adaptador elige un espacio de nombres propio para
su cola y separa los destinos o canales que requieran entregas independientes. El consumidor
provee `estado_remoto(registro, cfg)` y `enviar(registro, cfg)` y puede exponer
`probar_acceso(cfg)`. Devuelve un resultado tipado por `status`, con campos como `recibo`,
`causa`, `plazo`, `error_code` o `retry_after` según el resultado. `completo` y `terminal`
cierran el registro (`terminal` con `sin_enviar: motivo` se cuenta en `cerrados_sin_enviar` del informe), `permanente` lo lleva a `dead-letter`, y `pendiente`, `incierto`,
`transitorio`, `configuracion` y `credencial_rechazada` aplazan o bloquean según la causa. `configuracion` cuenta el registro como no aceptado y guarda su `codigo` (`[a-z_]`, hasta 40 caracteres), nunca el texto de `causa`: `estado()` lo devuelve en `codigo` y tu `estado_episodico` lo traduce a una `causa` propia, o a ninguna si no lo conoce. Añade `solo_registro: True` si el resto sí puede entregarse, y el drenaje sigue con los demás.
`ausente` permite enviar. Los adaptadores para destinos donde la ausencia es ambigua
deben comprobar el acceso antes de devolver ese estado.

`encolar_lote(cola, registros)` recibe pares de identidad y cuerpo, conserva el primer sobre
de cada identidad e indexa el lote en una transacción. El cuerpo es un objeto con
`grupo` y `operacion` de texto y `orden` entero positivo. `drenar` usa
`cfg.huella_credencial` para los aplazamientos por credencial, concilia antes de enviar,
respeta los topes de registros, llamadas y tiempo, y devuelve un informe con `registros`,
`llamadas`, `motivo` y `retry_after`. El consumidor aplica su propio timeout de E/S y el mismo
cuerpo debe poder reenviarse de forma idempotente. El estado privado del motor vive en
`.delivery/` dentro de cada cola.

## Carga y validación

`backends/__init__.py::cargar_adaptador(tipo, directorios=None)` busca el fichero, lo carga con
`importlib.util` y comprueba que las 6 funciones existen y son invocables. Un adaptador que no
cumple el contrato completo (fichero ausente, no carga, o falta una función) levanta
`AdaptadorNoDisponible` con un mensaje que nombra exactamente qué falta — `knowledge-sync.py` lo
convierte en `exit 2`, nunca en un traceback. Un `type` sin adaptador recibe siempre el mismo aviso
de adaptador ausente, con la guía para añadir uno; el cargador no guarda ninguna lista de tipos aparte.

## Modo `resumen` (gap 83, fix1 2026-09-18)

Cada entrada que `knowledge-sync.py` pasa a `plan`/`rebuild` trae `modo: "completo"` o
`modo: "resumen"` (según `routing.<backend>` sea `true` o `"summary"` en `taxonomy.json`) — el
núcleo NUNCA decide qué es un resumen, solo marca la intención. Cada adaptador es responsable de
interpretarlo: un criterio razonable es «el campo `resumen` del frontmatter si existe, si no el primer
párrafo del cuerpo». Un adaptador puede definir otro criterio, pero tiene que documentarlo — nunca
ignorar `modo` y publicar siempre el cuerpo completo.

## Tope duro de `/doctor` (C-09a)

Cuando el diagnóstico agregado requiere `verify()`, se ejecuta después de `health()`.
Cada función respeta su `timeout_ms`.
`/doctor` corre la sonda en un hilo `daemon` y deja de esperar a `tope_ms` + `CAPACIDAD_MARGEN_MS`
(500 ms); si no termina, la fila es ⚠️ «no comprobado». Por eso ambas funciones deben ser de SOLO
LECTURA: el hilo abandonado sigue hasta que el proceso acaba y no debe dejar escrituras a medias.

## Recuperación local compartida

`knowledge-find.py` usa el snapshot acotado de `knowledge-view.py` para legado
y aprobado. Este valida textos ya leídos mediante `knowledge-local.index_snapshot`,
sin cargar adaptadores. La CLI ordinaria declara `corpus_read`. Un fallo o una
identidad ambigua conserva su diagnóstico.
La lectura por `--intent` mantiene la autorización del router y el respaldo
local con su motivo; estos límites no activan consultas externas.

## Adaptadores de fixture (CA-12)

- `evals/fixtures/knowledge-services/backend_test.py` implementa el contrato completo de forma
  trivial (`type: "test"`) para que los tests de `knowledge-sync.py` demuestren que un backend nuevo
  no toca el núcleo: se carga pasando su carpeta en `--backends-dir`, fuera del árbol real del plugin.
- `scripts/fixtures/adaptador_prueba.py` (`type: "adaptador-prueba"`) publica de verdad en una
  carpeta (un `.md` por entrada y un `manifest.json` con diario) y sirve de adaptador de referencia
  para las suites del marco (`test_knowledge_sync_replay.py`, `test_backend_verification.py`). Vive en
  `scripts/fixtures/` y se carga por `directorios`/`--backends-dir`, nunca desde `backends/`.

## Adaptadores opcionales

Consulta las guías de [Claude Mem](../references/claude-mem.md) y [Kwipu](../references/kwipu.md) para configurar la publicación, la lectura y las pruebas locales. Ambos destinos requieren activación explícita. El estado de entrega se guarda en `.claude/knowledge-services/_delivery/` dentro del proyecto. Mantén ese directorio fuera del control de versiones.
