# Activar Kairos como memoria de un proyecto

El módulo `memory-integrations` incluye el adaptador `kairos`. Elige qué operaciones
habilita el proyecto y qué categorías de conocimiento aprobado pueden salir. La
memoria Markdown y los hooks siguen leyendo y escribiendo sus fuentes locales.

## Preparar el destino y habilitarlo

1. Consigue la URL del servicio MCP, el `project_id` y una credencial con permiso de lectura en ese proyecto.
   Desde Kairos 0.7.0 es un **token de CI** (`mpo_…`): lo crea en el portal quien administra el proyecto, con
   permiso de lectura o de lectura y escritura, y caduca a los 90, 180 o 365 días. Las claves `mp_` anteriores
   siguen valiendo, pero ya no se crean. Para no guardar ninguna credencial, usa
   [`kairos-mem`](#detectar-kairos-mem). Configura la URL de una de estas dos formas.

   - **URL base.** Con `base_url_is_endpoint: false` (valor predeterminado), el
     adaptador usa `<base>/mcp/` para leer y escribir. Si configuras `<base>/mcp`
     o `<base>/mcp/`, normaliza la ruta a una sola terminación `/mcp/`.
   - **URL del endpoint.** Con `base_url_is_endpoint: true`, el adaptador usa la
     ruta exacta de `base_url` para leer y escribir, incluida la barra final si existe.

   Usa `localhost` o una IP privada para un servidor local. Un destino remoto o un
   nombre DNS distinto de `localhost` requiere HTTPS y `allow_remote: true`, que
   autoriza explícitamente esa salida. El cliente no sigue redirecciones.
2. Guarda cada clave en su propio fichero privado **fuera del proyecto**, accesible
   por la cuenta que ejecuta el plugin. Configura únicamente las rutas
   `read_key_file` y, si necesitas publicar o capturar, `write_key_file`. Para
   publicación documental, la clave necesita `read`, `publish` y `validate`; para captura, `read` y `write`, y su
   propietario también en el proyecto. Con tokens de CI, `write_key_file` necesita un token de **Lectura y escritura**, también si
   solo capturas: antes de enviar nada se consulta la política de captura, y con solo escritura Kairos no deja leerla.
3. En el paso de capacidades opcionales de `/setup`, elige un ID de backend para
   este proyecto y el tipo `kairos`. Indica la URL base, el ID de proyecto, las rutas
   privadas y los opt-ins que correspondan. La validación comprueba sintaxis y
   metadatos de los ficheros localmente; guarda la configuración confirmada en
   `.claude/knowledge-services/taxonomy.json` con `backends.<id>.enabled: true`.
4. Autoriza cada operación por separado.
   - Publicación documental mediante `categories[].routing.<id>`. Usa `true`
     para contenido completo, `"summary"` para resumen o `false` para excluirlo.
   - Consulta mediante `config.read.enabled: true` y
     `config.router.intents.<intent>: true` en el backend. Prueba
     `knowledge-find.py --intent <intent>` y revisa procedencia y motivo.
   - Envío episódico mediante `config.journal: true` o `config.hitos: true`.
     Ambos empiezan apagados. El adaptador comprueba que la política del servidor
     permite la captura para ese proyecto y credencial antes de preparar episodios.
5. Prueba con `/doctor`. Para publicar, revisa
   `knowledge-sync.py --backend <id> --root . --dry-run` antes de ejecutar la
   publicación autorizada y verifica el resultado con `--check`. Para episodios,
   usa `episodic-sync.py --backend <id> --root . --dry-run` para contar las fuentes
   locales, `--dry-run --verbose` para ver, sin red ni escritura en la cola, el título, el extracto saneado y el motivo del envío o del descarte de cada sesión e hito, y `--status` para consultar la entrega y los cierres sin hito registrado.
   El envío episódico se puede ejecutar explícitamente o desde el cierre de
   `/dev-cycle` y `/retro` con la captura configurada.
   Los hitos de un documento llegan con el título `<iniciativa> · Diseño|Evaluación|Retro: <título>`, las
   etiquetas `iniciativa:`, `artefacto:` y `categoria:` (en `payload.tags`), `learning` para una lección y `note`
   para una decisión. `payload.category` (cadena opcional de hasta 200 caracteres, confirmada por Kairos y
   aceptada por el servidor 0.4.x) viaja siempre junto a `payload.tags`; no existe `features.event_category`.
   El `event_id` de un hito no depende del título, las etiquetas ni la categoría.
   Cada hito lleva además `relaciones` deterministas (sin modelo; predicados cerrados `tiene_tarea`, `toca`,
   `pertenece_a`, `tiene_artefacto`, `se_apoya_en` y `afecta_a`, versión 1, la lista de CA-70): el adaptador las
   envía como `payload.facts` (hasta 30; primero las de la iniciativa y al final las de fichero; `subject` 300,
   `predicate` 200, `object` 2000 y `evidence_quote` 4000 caracteres, con secretos redactados) y añade al
   `content` una sección «Relaciones:» con las citas literales. `afecta_a` solo sale de un ADR que declare
   `afecta_a: [...]` en su frontmatter. Solo salen rutas del repo
   (las absolutas o del home se descartan), solo relaciones de memoria de categorías con `routing` hacia este
   backend, y si el `content` no deja espacio el hito sale con menos relaciones. El aviso de `/doctor` de que el
   proyecto no proyecta hechos (`temporal_projection` ausente de `features`) depende del estado de `kairos-mem`
   (T-35/T-37): `features` no es una clave de configuración local y no se lee aquí. La fase `hechos` de
   `tests/integration/kairos-it.py` comprueba la entrega; leer la proyección queda para un servidor con esa capacidad.

## Detectar `kairos-mem`

Sin `read_key_file` ni `write_key_file` en la configuración, todo lo que va hacia Kairos pasa por `kairos-mem` (plugin aparte; versión 1.4.3 o posterior, la primera que oculta los tokens `mpo_` sueltos) y este adaptador no guarda credenciales. Con esos ficheros de clave se usa el cliente MCP propio, como se describe arriba; ese modo se mantiene por compatibilidad. Para cambiar, consulta [Migrar a la 5.0.0](../../../docs/guides/migration-5.0.md). Lo localiza en este orden y se queda con el primero que existe: `KAIROS_MEM_BIN` (si está fijada y no existe, no se mira lo demás), `kairos-mem` en el PATH y el `bin` de `~/.kairos/install.json` (solo la ruta). Un `.mjs`, `.cjs` o `.js` se lanza con Node y sin shell.

Después ejecuta `kairos-mem version --json`: exige `contracts.cli` igual a `"1"` (si no, error con el remedio de actualizar `kairos-mem`) y expone `contracts.memory`. Sin `memory` compatible, la memoria de sesión queda no disponible con un aviso y el resto del adaptador sigue. Si `kairos-mem` no está, el error dice «instala kairos-mem» con el comando.

## Llamadas con `kairos-mem call` y sus códigos de salida

Sin `read_key_file` ni `write_key_file` en la configuración, todas las llamadas del adaptador son `kairos-mem call <herramienta> --json --root <proyecto> --project <id> --timeout-ms <5000 lectura | 40000 escritura>`, con los argumentos por stdin. El token nunca entra en este proceso: no se usa `kairos-mem token`, no se leen ficheros de credenciales y no se importa el cliente MCP propio. El estado de la sesión sale de `kairos-mem status --json --root <proyecto>`, dentro del plazo de `/doctor`: primero lo guardado, sin red, y después `--online` para los permisos y `features.temporal_projection`. Solo consulta al servidor si es la instancia de `base_url` (cuando está configurada) y es local, privada o HTTPS con `allow_remote: true`. Si no puede consultar, lo dice en la fila «conexión» y muestra lo último que supo `kairos-mem`.

`/doctor` mira primero el enlace, después la sesión y al final los permisos. Si Kairos no responde, lo dice en la fila «conexión» y usa lo último que supo `kairos-mem`; un permiso que nadie ha consultado aparece como «sin comprobar», no como falta de acceso.

`capture: false` en `status` es una decisión del usuario: nadie captura las sesiones de ese proyecto y este plugin no la suple. Los hitos de `config.hitos` no son sesiones y se siguen enviando. `kairos-mem status --session-id <id> --session-at <fecha>` responde sin red si `kairos-mem` vio una sesión: `session_captured` es `true`, `false` o `null` (no se sabe); una versión anterior responde 64.

| Salida | Qué hace el adaptador |
|---|---|
| 0 | Resultado de la herramienta; un `isError` conserva las reglas de estado de `errores.json` |
| 2, 3, 6 | Se queda en la cola, aplazada con backoff, y el remedio nombra `kairos-mem login` o `kairos-mem login --scope write` |
| 4 | Configuración: falta el enlace, o el proyecto o la instancia no coinciden con él; no se envió nada. El remedio trae la orden `kairos-mem setup` con marcadores, que enseña la vista previa; se aplica repitiéndola con `--yes`. El detalle enseña, como dato, el servidor y el proyecto del enlace, los configurados y el servidor de la credencial del entorno. Nunca pide cambiar `KAIROS_MEM_RESOURCE`: el enlace puede venir con el repositorio y recibiría la credencial |
| 5 | Se reintenta respetando `retry_after`. Con `server_code: quota_exceeded` solo se detienen las escrituras; las lecturas siguen |
| 7 | Dead-letter con `http_status` y `server_code` |
| 8 | Incierta: se reintenta con el mismo `event_id` y se concilia con `event_status`, nunca se descarta |
| 64 | Configuración: el sobre sigue en la cola y el mensaje nombra las causas posibles (`.kairos/project.json` roto o solo una de `KAIROS_MEM_TOKEN` y `KAIROS_MEM_RESOURCE`). Si `status` funciona, el rechazo es de esa llamada: el remedio es actualizar, el sobre espera cada vez más y los demás siguen. `/doctor` y `episodic-sync.py --status` cuentan estas entregas con su causa |

Antes de enviar hitos o documentos, el adaptador lee una vez por drenaje `kairos-mem status` sin red. Si el enlace no es la instancia de `base_url`, o es remota sin `allow_remote`, no envía nada: el sobre se queda en la cola con su código de causa. `localhost`, `127.0.0.1` y `[::1]` con el mismo puerto cuentan como la misma instancia. La cola guarda códigos y los textos los pone el plugin: uno que no conoce sale como «causa no reconocida».

Ningún secreto se escribe en el repo, el journal, los logs ni los errores: el stderr de `kairos-mem` no se copia a ninguna salida.

`/doctor` avisa (⚠️) de la caducidad de la sesión a 14 días o menos y la marca como error (❌) al caducar, con el `expires_at` de `kairos-mem status`; el remedio es `kairos-mem login`. Sin `expires_at` no hay aviso ni error.

Con ficheros de clave, `/doctor` pregunta la caducidad de cada credencial a `GET /v1/auth/me` y avisa igual, a 14 días o menos. Un token de CI no se renueva solo: crea otro en el portal, o rota el que tienes, y sustituye el fichero antes de que caduque; después, Kairos responde 401. Si el servidor no da la fecha, o `base_url` es un endpoint exacto que no acaba en `/mcp`, no hay aviso.

## Interpretar los remedios de `/doctor`

| Fila o síntoma | Qué revisar |
|---|---|
| Lectura o reconciliación sin acceso al proyecto | Verifica que el proyecto existe, que figura en los `project_ids` autorizados para la clave y que su propietario conserva `read`. Si la clave fue caducada, revocada o rotada, sustitúyela en el fichero. |
| Publicación, revocación, reconciliación o captura sin clave de escritura | Configura `write_key_file` si necesitas esa operación, con un token de lectura y escritura. Las sondas de publicación y revocación confirman acceso al proyecto y dejan el permiso de escritura sin verificar. |
| Captura apagada o denegada | Pide al administrador habilitar la captura del proyecto y comprueba el permiso `write` en la clave y en su propietario. |
| Rechazo de origen o aviso de URL heredada | Comprueba el origen permitido por el servicio MCP y la ruta que resulta de `base_url` y `base_url_is_endpoint`. Si hay proxy, conserva el `Host` original. |
| Herramienta ausente o esquema incompatible | Revisa la versión y las herramientas que anuncia el servidor MCP para esa capacidad. |
| «La entrada sigue en local sin recibo válido» | Si la entrada se aprobó antes de que existieran los recibos, ejecuta `knowledge-curation.py recertify <id>` y haz que el curador apruebe el candidato: no cambia la entrada, solo le da recibo. Si se editó después de aprobarla, vuelve a aprobarla con `knowledge-curator`. |
| Entrega pendiente o estado local parcial | Consulta el worker del servicio y revisa los permisos y el estado de la cola local según el remedio mostrado. |

El [contrato del adaptador](../backends/README.md) describe la cola local, los fallos
de preparación y las comprobaciones documentales. La [guía de adaptadores](add-backend.md)
explica cómo integrar otro servicio.
