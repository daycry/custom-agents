# Migrar a la 5.0.0

**Español** · [English](../en/guides/migration-5.0.md)

La versión 5.0.0 conecta custom-agents con Kairos a través de
[kairos-mem](https://github.com/daycry/kairos-mem), un plugin aparte que inicia sesión con Google y
captura las sesiones. **Para actualizar no tienes que cambiar nada**: sin Kairos todo sigue en local, y
una configuración de Kairos con claves `mp_` sigue funcionando.

| Tu caso | Qué hacer |
|---|---|
| No usas Kairos | [Actualiza](#actualizar) y lee [qué se comporta distinto](#qué-se-comporta-distinto) |
| Usas Kairos con claves `mp_` | Actualiza. Pásate a kairos-mem [cuando te convenga](#pasar-de-claves-mp_-a-kairos-mem) |
| Quieres empezar a usar Kairos | Actualiza y [conecta un proyecto](#conectar-un-proyecto-con-kairos-mem) |

> **Necesitas Kairos 0.7.0 o posterior para iniciar sesión.** Con un servidor anterior, `kairos-mem login` lo dice y
> termina; la memoria local de kairos-mem sigue funcionando y las
> [claves `mp_`](../../skills/knowledge-services/references/kairos.md) que ya tienes siguen valiendo. No quites
> `read_key_file` ni `write_key_file` hasta haber iniciado sesión.

## Actualizar

- **Claude Code:** `/plugin marketplace update daycry`, `/plugin update custom-agents@daycry` y
  `/reload-plugins`.
- **Codex y OpenCode:** vuelve a ejecutar el instalador como explica la
  [guía de instalación](../INSTALL.md). Retira las piezas que la versión nueva ya no trae y conserva los
  ficheros que hayas modificado.

Después ejecuta `/custom-agents:doctor`. Es de solo lectura y nombra el comando que arregla cada problema.

## Qué se comporta distinto

- **Menos entradas en el journal.** Las sesiones de subagentes y los turnos sin cambios ya no crean una.
  Las entradas existentes no se tocan. `journal.py depurar` lista las candidatas antiguas y nunca las borra.
- **Un resumen útil sin IA.** Una sesión fuera de una iniciativa lleva recuentos y nombres de fichero en
  lugar de una cita del turno.
- **Entradas aprobadas antiguas sin recibo.** `knowledge-sync` nombra
  `knowledge-curation.py recertify <id>`. El curador aprueba el candidato y la entrada no cambia.
- **Redacción más estricta antes de enviar.** Si un texto no se puede limpiar con seguridad, no se envía y
  se muestra el motivo.
- **Identidad del cliente MCP.** Las peticiones llevan el User-Agent `custom-agents/<versión>`. Si un proxy
  filtraba por `Python-urllib`, actualiza esa regla.

## Conectar un proyecto con kairos-mem

1. Instala kairos-mem. No está en el registro de npm:

   | Cliente | Comando |
   |---|---|
   | Claude Code | `claude plugin marketplace add daycry/kairos-mem` y `claude plugin install kairos-mem@kairos-mem` |
   | Codex | `codex plugin marketplace add daycry/kairos-mem` y `codex plugin add kairos-mem@kairos-mem` |
   | OpenCode, o solo el comando | `npm i -g https://github.com/daycry/kairos-mem/releases/download/kairos-mem--v1.5.1/daycry-kairos-mem-1.5.1.tgz` y el paso 4 con `--client opencode` |

   Usa kairos-mem 1.4.3 o posterior: es la primera versión que oculta los tokens de Kairos 0.7.0 (`mpo_…`) que
   aparezcan sueltos en una conversación. En Windows, usa la 1.5.1 o posterior: corrige un fallo de seguridad en
   Windows. En Codex, **aprueba sus hooks** cuando te lo pida. Hasta entonces
   kairos-mem no captura nada.
2. Abre una sesión para que el plugin registre dónde está instalado. custom-agents lo busca en
   `KAIROS_MEM_BIN`, el PATH y `~/.kairos/install.json`, en ese orden.
3. Inicia sesión desde tu terminal: `kairos-mem login --url <url-de-kairos>`. En la página de Kairos, **marca el
   proyecto**, elige lectura y escritura si vas a publicar conocimiento o enviar hitos, y cuánto dura el acceso: 90,
   180 o 365 días. Sin navegador en ese equipo, añade `--device` y aprueba el código desde otro.
4. Desde la raíz del proyecto, enlázalo: `kairos-mem setup --url <url-de-kairos> --project <id>`. Las dos opciones
   van juntas. La orden solo enseña una vista previa; si es correcta, repítela con `--yes` para aplicarla. En
   OpenCode añade `--client opencode` a las dos: también registra el plugin en su configuración. Escribe
   `.kairos/project.json`, que no tiene secretos y se puede versionar.
5. Ejecuta `/custom-agents:setup` y elige un backend `kairos`, con el mismo `project_id` y sin ficheros de clave.
   Si pones `base_url`, usa la misma URL del enlace. Si Kairos no está en tu equipo ni en tu red privada, activa
   también `allow_remote`. Sin eso, custom-agents no envía nada: lo nuevo se queda en local.
6. Compruébalo con `/custom-agents:doctor`.

Si solo tienes el plugin, puede que el comando `kairos-mem` no esté en tu PATH. Pide al asistente «conecta
Kairos»: la skill del propio plugin guía el proceso.

Para conectar además el servidor MCP de Kairos a tu cliente, sigue
[la guía de Kairos para entrar sin clave](https://github.com/daycry/kairos/blob/v0.7.0/docs/install.es.md#conectar-iniciando-sesión-sin-clave).

### En CI, o sin poder iniciar sesión

Usa un **token de CI**. Lo crea en el portal de Kairos quien administra el proyecto. Empieza por `mpo_` y se guarda en un
fichero, como una clave `mp_`:

- `read_key_file` tiene bastante con un token de lectura.
- `write_key_file` necesita un token de **Lectura y escritura**, también si solo capturas: antes de enviar nada, el plugin
  consulta la política de captura, y con un token de solo escritura no puede leerla.

El token **caduca siempre** a los 90, 180 o 365 días: después Kairos lo rechaza. Crea otro y sustituye el fichero antes de esa
fecha; `/custom-agents:doctor` avisa 14 días antes. Kairos 0.7.0 ya no crea claves `mp_`.

## Pasar de claves `mp_` a kairos-mem

1. Entrega lo pendiente: `episodic-sync.py --backend <id> --root . --status` muestra la cola.
2. Sigue los pasos 1 a 4 de arriba con el mismo proyecto de Kairos. En `--url` va tu `base_url` actual.
3. Confirma que `kairos-mem status --json` muestra ese `resource` y ese `project_id`. Después, en
   `.claude/knowledge-services/taxonomy.json`, quita `read_key_file` y `write_key_file` del `config` del
   backend. **Deja `base_url` y `project_id` exactamente como están**: identifican la cola local, y lo que
   siga pendiente se queda en ella.
4. Ejecuta `/custom-agents:doctor`. Sin ficheros de clave configurados, todas las llamadas pasan por kairos-mem.
5. Cuando todo funcione, revoca las claves antiguas en el portal de Kairos, o pide a su administrador que lo haga, y
   borra sus ficheros.

Para volver atrás, restaura los dos campos antes de revocar las claves.

## Quién captura las sesiones

custom-agents guarda siempre su entrada del journal en local y pregunta a kairos-mem si capturó esa sesión.
Descarta nuestra copia si lo confirma, o si kairos-mem está habilitado y tiene la captura apagada
(`"capture": "off"` en `.kairos/project.json`): entonces esa sesión no queda en ningún sitio. Si no contesta, la
entrada se conserva: es mejor un duplicado que una sesión perdida. Los hitos de las iniciativas no son sesiones y custom-agents los sigue enviando.

Una sesión que empieza sin kairos-mem y se reanuda con él cuenta como capturada, así que sus turnos anteriores
no quedan en el journal. Activa kairos-mem entre sesiones, no a mitad de una.

## Si algo falla

| Síntoma | Arreglo |
|---|---|
| `/doctor` no encuentra kairos-mem | Abre una sesión con el plugin activado o define `KAIROS_MEM_BIN` |
| No hay sesión iniciada o ha caducado | `kairos-mem login` |
| `kairos-mem login` dice que el servidor no ofrece el inicio de sesión | Comprueba la dirección de `--url`. Si es correcta, el servidor es anterior a Kairos 0.7.0: actualízalo o sigue con claves `mp_` |
| Un token de CI está a punto de caducar o Kairos lo rechaza | Crea otro en el portal y sustituye el fichero de clave |
| Falta permiso de escritura | `kairos-mem login --scope write` |
| El proyecto o la instancia no coinciden con el enlace | Compara `.kairos/project.json` con el `project_id` y el `base_url` del backend. No cambies `KAIROS_MEM_RESOURCE` para que coincida: llevaría tu credencial al servidor del enlace |
| Los hitos no llegan a Kairos | `/custom-agents:doctor` dice la causa. Los nuevos se quedan en local y se reintentan en la siguiente sincronización; de los que ya estaban en la cola informa `episodic-sync.py --backend <id> --root . --status` |
| Codex no captura sesiones | Aprueba los hooks de kairos-mem |

La [referencia del adaptador de Kairos](../../skills/knowledge-services/references/kairos.md) explica cada
código de salida y la cola.
