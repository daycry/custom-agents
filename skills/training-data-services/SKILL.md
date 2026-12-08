---
name: training-data-services
description: >
  Exporta a posteriori los casos cerrados del ciclo a JSONL determinista: petición, brief, diff como
  referencia, veredictos de revisión y trayectoria (pasos y herramientas, sin razonamiento) leída de
  la transcripción local de Claude Code, Codex u OpenCode. Gold opcional por gold.jsonl humano atado al
  hash del caso. No aprueba, no calcula métricas ni entrena. Úsala cuando el usuario diga "exporta los
  casos cerrados", "exporta casos para entrenar un modelo", "prepara el dataset de casos del ciclo"
  o "marca este caso como Gold".
---

# training-data-services — casos cerrados del ciclo, exportados después

Todo lo que un caso de entrenamiento necesita ya existe cuando una tarea se cierra: la petición y
los criterios en el ledger, el cambio en git, la revisión en su traza y la sesión en la transcripción
local del runtime. Esta skill lo **exporta después**, sin grabar nada durante el trabajo.

> Regla central: **Gold es siempre una decisión humana** (`gold.jsonl`), atada al contenido del caso;
> el exportador nunca aprueba ni escribe ese fichero. Nunca sale razonamiento ni texto de la conversación.

## Cuándo NO usarla

- Para curar o aprobar conocimiento (`docs/knowledge/candidates/`): `knowledge-curator`; para
  proponer un candidato, el servicio `agent-kits/shared/knowledge-curation.py propose`.
- Para calcular una métrica de dominio, simular o evaluar un resultado: código del proyecto
  (`outcome-evals` compara resultados reproducibles).
- Para lanzar un fine-tuning, servir un modelo o correr un benchmark: siempre fuera del plugin.
- Para capturar casos en vivo: la captura y la capacidad `training` se retiraron en plugin-audit-2
  T-32 (un `training.json` antiguo solo da un aviso en `/doctor`).

## Pieza

| Fichero | Qué es |
|---|---|
| `scripts/export-cases.py` | Exportador stdlib. Exit 0 exportado · 1 SOLO si el destino ya existe (no se toca) · 2 uso o error de entrada: sin `docs/roadmap/` (o es un enlace), `gold.jsonl` ilegible, sin `agent-kits/shared/redact.py` (fallo cerrado) o un fichero que no se puede leer o escribir. Nunca un traceback. |
| `scripts/fixtures/` | Fixtures sintéticas de los tests: un ledger cerrado y uno abierto, una transcripción por runtime y un `usage-state.json`. |

Usa, por ruta y sin copiarlos, tres scripts de `agent-kits/shared/`: `ledger-lint.py` (parser del
ledger y de las trazas de revisión), `usage-meter.py` (dónde vive la transcripción de cada runtime) y
`redact.py` (redacción y anonimización). Sin `ledger-lint.py` o `usage-meter.py`, exit 2.

## Proceso

1. **Exportar**: `python3 <skill>/scripts/export-cases.py --out casos.jsonl [--project-root .]
   [--iniciativa <slug>]`. El destino se crea en exclusiva: si existe, exit 1 (elige otro nombre).
2. **Revisar** el JSONL: un caso por línea, en orden de carpeta y de tarea.
3. **Aprobar Gold** (opcional y humano): por cada caso que sirva de ejemplo, añade a `gold.jsonl`
   `{"case_id", "content_hash", "approved_by", "approved_at"}` copiando el `content_hash` del export
   (y, si revisaste la trayectoria, su `trayectoria_hash`).
4. **Reexportar con Gold**: `--gold gold.jsonl`. Un caso sale `approved` solo si su `content_hash`
   ACTUAL coincide; si el caso cambió (ledger o commits), vuelve a `pending`.

## Formato del caso

| Campo | Contenido |
|---|---|
| `case_id`, `iniciativa`, `tarea`, `titulo` | `<slug>/T-XX`, de las iniciativas con `estado: completado` y sus tareas `completado`. |
| `request` | La `Descripción` de la tarea. |
| `brief` | `criterios`, `archivos` y `verificacion` del ledger (los campos que inyecta `task-brief.py`; no el brief renderizado, que depende de la máquina). |
| `diff` | Referencia acotada, nunca el parche: commits cuyo asunto es `T-XX (<slug>): …` o `tipo(<slug>): … (T-XX..T-YY)`, con `sha`, `asunto`, `ficheros`, `inserciones`, `borrados`, hasta 50 (`commits_omitidos`), contadas con `git log` sobre una vista temporal que solo lee los objetos del repositorio (ver «Garantías»). Sin git, con git anterior a 2.40 o con una versión que no se reconoce, en un repositorio de otro propietario no declarado en `safe.directory`, en un clon superficial (historia recortada) o parcial (faltan objetos; no se descargan): `null` y un `diff_motivo` distinto para cada caso. |
| `veredictos` | Cada «Revisión de dos lentes — intento N» que menciona la tarea: `intento`, `estado` y sus `gaps` (`grado`, `gap`, `estado`: corregido · rebatido · pendiente). |
| `trayectoria` | Una entrada por ventana medida (`usage-state.json`: `<slug>/T-XX` y sus `-fixN`) con `runtime` y `pasos` (`rol`, `tipo`: texto · herramienta · resultado, y el nombre de la `herramienta`, redactado; uno que no es texto sale `<desconocida>`). Ventana sin fuente legible: `pasos: null` y su `motivo`; transcripción presente sin ninguna entrada en la ventana (borrada o recortada): `pasos: []` y su `motivo`; transcripción ilegible (permiso, marcador de nube) o runtime sin lector: su `motivo`; si falta alguna, `trayectoria_motivo` dice cuántas. Sin ventanas, con `usage-state.json` ilegible (aviso por stderr) o sin ninguna fuente: `null` y `trayectoria_motivo`. |
| `content_hash` | sha256 del caso sin `content_hash`, `validation`, `trayectoria`, `trayectoria_motivo` ni `trayectoria_hash`: cubre lo versionado (petición, brief, diff, veredictos). |
| `trayectoria_hash` | sha256 de la `trayectoria` (`null` sin ella). Un Gold aprobado sigue vigente mientras lo versionado no cambie; si la trayectoria no coincide con el `trayectoria_hash` aprobado (o falta), el caso sigue `approved` pero con `validation.trayectoria: "no revisada"`. |
| `validation` | `{"status": "pending"}` o `{"status": "approved", "approved_by", "approved_at"}` (+ `"trayectoria": "no revisada"` según la fila anterior). |

## Trayectoria por runtime

| Runtime | Fuente (solo lectura) | Qué se descarta |
|---|---|---|
| Claude Code | `~/.claude/projects/<cwd codificado>/**/*.jsonl` | `thinking`, `redacted_thinking`, texto y entradas de herramienta |
| Codex | `$CODEX_HOME/sessions/AAAA/MM/DD/rollout-*.jsonl` con `session_meta.cwd` del proyecto | `reasoning`, mensajes `developer`/`system`, eventos |
| OpenCode | `$XDG_DATA_HOME/opencode/opencode.db` (`session_v2` + `session_message`, `mode=ro`) | partes `reasoning` y texto |

La ventana sale de `.claude/usage-state.json` (`inicio` y `ultimoCierre` de `usage-meter.py`); la
ruta de la transcripción la calcula el exportador, nunca la `transcriptDir` guardada. Ningún enlace
simbólico ni junction se sigue (tampoco `docs/`, `docs/roadmap/` o `.claude/` del proyecto) y nada se
lee fuera de la carpeta del runtime. Cada fuente se lista y se abre una vez por ejecución, no una
por ventana (cabeceras de rollout tras podar por fecha; una conexión a OpenCode). Una transcripción
que no está en esta máquina deja la ventana sin pasos y lo dice; una línea JSON ilegible o demasiado
anidada se salta (aviso por stderr): nada de eso para el export.

## Garantías

- **Determinista e independiente de quién y dónde exporta**: dos ejecuciones sobre el mismo estado
  dan los mismos bytes (orden estable, claves ordenadas, sin fecha de ejecución), y el `content_hash`
  es el mismo con cualquier cuenta, home, raíz del proyecto o configuración de git. Un commit nuevo
  cambia el caso y su hash; una sesión activa cambia la trayectoria y su `trayectoria_hash`, no el
  `content_hash`.
- **Cifras de git por lista blanca**: del repositorio solo se leen sus objetos (repositorio vacío
  temporal con `GIT_OBJECT_DIRECTORY`): ni su config, ni `.git/info/attributes`, ni refs `replace`. Los
  atributos salen del árbol de HEAD (`--attr-source`), no de la copia de trabajo; entorno sin `GIT_*`,
  `LC_*`/`LANG` (`LC_ALL=C`) ni `XDG_CONFIG_HOME`, sin config de sistema ni global; y fijos: sin
  renombres, myers, sin diff ni textconv externos, submódulos contados, umbral de binarios por defecto.
  La vista nace con `--template=` vacío (ni la plantilla compilada en git entra). Única excepción, y
  no toca las cifras: si git rechaza el repositorio por ser de otro propietario, se leen SOLO los
  valores de `safe.directory` de tu config global y de sistema (la de sistema no, si tienes
  `GIT_CONFIG_NOSYSTEM`; la decisión de confianza es tuya y git solo la acepta de esos ámbitos) y se
  pasan con `-c`; sin ellos, `diff: null` y el motivo.
- **Sin red ni comandos del repositorio**: ninguna llamada a git descarga ni ejecuta lo que diga la
  config local (`core.sshCommand`, `ext::`, remote-helpers, `core.fsmonitor`), tampoco las previas a la
  vista: sobre la raíz solo se lee la ref de HEAD (se pela en la vista, sin remoto), con
  `GIT_NO_LAZY_FETCH=1`, `GIT_ALLOW_PROTOCOL=none` (ningún transporte, por encima de
  `protocol.*.allow` del repo) y `core.fsmonitor=false`. Un clon parcial sin los objetos sale con
  `diff: null` y su motivo.
- **Nunca sobrescribe ni borra lo ajeno**: escribe en un temporal del mismo directorio y crea el
  destino en exclusiva al final; un fallo a mitad no deja ni el destino ni el temporal.
- **Redactado**: todo texto exportado (también herramienta, grado, runtime y la aprobación Gold)
  pasa por `redact.py` (`redactar` y correos). Las rutas de home de cualquier máquina
  (`C:\Users\<x>`, también 8.3, escape JSON simple o doble, WSL `/mnt/c/Users/<x>`, UNC
  `\\<srv>\c$\Users\<x>`, MSYS `/c/Users/<x>`, `/home/<x>`, `/Users/<x>` y el home de la cuenta root)
  se anonimizan a `~` por su forma, con 1 o más separadores seguidos en cada tramo, también tras `/`,
  `\`, `:` o `=` (`file:///…`, `file:///c/Users/<x>`, `\\?\C:\…`, `PATH=/opt:/home/<x>`); la forma
  MSYS admite 1 o más barras antes de la unidad (`//c/Users/<x>`, `file:////c/Users/<x>`; ante la duda
  con el UNC de MSYS, se tapa), salvo exactamente dos tras `:`, que es una URL con host
  (`http://c/Users/x`), y no casa tras un host (`http://w/c/Users/x`). La cuenta llega hasta el siguiente separador, con
  espacios, puntos, guiones, apóstrofos, `+` y `=` (`John Smith`, `O'Brien`, `bob+alice`); sin
  separador detrás, hasta la siguiente coma, comilla, paréntesis o fin de línea: ante la duda se tapa
  de más. Nunca se sustituye el literal de la raíz, el home o la cuenta de quien exporta (no toca
  `\w`, `http://w/x` ni `docs/home/x`), y el tiempo es lineal también con entradas hostiles.
- **Sin red, sin hooks**: se ejecuta a demanda; ningún hook lo invoca.

## Scripts y rutas

Rutas relativas dentro de la skill; desde fuera, `find` sobre las seis raíces de la regla 5 de
`docs/CONVENTIONS.md` (`-path '*skills/training-data-services'`). Los tests viven junto al script,
solo en el repo; sin dependencias fuera de la stdlib.
