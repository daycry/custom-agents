# Cómo añadir un backend a `knowledge-services`

El módulo incluye Kairos y carga otros adaptadores por `type`. Cada adaptador implementa
el mismo contrato para Claude Code, Codex y OpenCode. Elige el transporte según el
servicio que administras y declara el backend en `taxonomy.json`. Consulta el
[contrato de cada función](../backends/README.md).

Instalar el plugin o declarar un backend no conecta nada por sí solo: el backend nace
`enabled: false` y solo publica lo que `routing` autoriza y tú ejecutas.

## 1. El adaptador: un fichero con seis funciones

Nombre: el `type` con `-` por `_` → `<type>.py` (p. ej. `type: "mi-servicio"` → `mi_servicio.py`); también vale
`backend_<type>.py`. Funciones obligatorias (`FUNCIONES_OBLIGATORIAS` de `backends/__init__.py`):

| Función | Qué hace | Nunca |
|---|---|---|
| `health(cfg)` | `{"estado": "off"\|"sano"\|"degradado"\|"error", "detalle": str}` sin publicar | lanzar |
| `plan(entries, cfg)` | `ops` idempotentes desde las entradas ya enrutadas | tocar red o disco |
| `apply(ops, cfg)` | ejecuta `ops` con un diario que permita retomar | borrar lo que no controla |
| `verify(cfg)` | `{"ok", "estado", "desfase"}`; nombra el remedio sin ejecutarlo | escribir |
| `rebuild(entries, cfg)` | reconstruye la proyección entera | decidir qué entra |
| `revoke(knowledge_id, cfg)` | invalida una entrada que salió de `approved/` (puede ser un no-op declarado) | |

`cfg` es el `config` del backend en `taxonomy.json` más `_root` (la raíz absoluta del proyecto: resuelve ahí las
rutas relativas, nunca contra el cwd). Un esqueleto mínimo, sin dependencias:

```python
def health(cfg):
    return {"estado": "sano", "detalle": "sin comprobar red"}

def plan(entries, cfg):
    return [{"accion": "upsert", "id": e["id"], "cuerpo": e.get("cuerpo", "")} for e in entries]

def apply(ops, cfg):
    return {"aplicados": len(ops)}      # publica de verdad, fichero a fichero o llamada a llamada

def verify(cfg):
    return {"ok": True, "estado": "ok", "desfase": []}

def rebuild(entries, cfg):
    return apply(plan(entries, cfg), cfg)

def revoke(knowledge_id, cfg):
    return {"revocado": False}
```

Un ejemplo completo y probado, que publica en una carpeta con un diario de recuperación y **contiene sus rutas**
(`dir` dentro de `_root`; toda ruta de su manifiesto, dentro de `dir`), es
[`scripts/fixtures/adaptador_prueba.py`](../scripts/fixtures/adaptador_prueba.py); léelo antes de escribir el tuyo.

### Patrones de transporte

- **MCP por HTTP.** El adaptador mapea las operaciones y respuestas de su servicio a este
  contrato. Reutiliza `McpClient` de `agent-kits/shared/mcp-client.py` para iniciar la
  sesión, listar y llamar herramientas, aplicar topes y clasificar errores. La guía
  de [Kairos](kairos.md) muestra la configuración del adaptador incluido.
- **Sin el cliente MCP por HTTP.** El adaptador habla con su API local, escribe en
  disco o implementa un transporte propio, como MCP por stdio. El fixture
  [`memoria_local.py`](../scripts/fixtures/memoria_local_backend/memoria_local.py)
  (T-25) implementa la variante sin MCP y sin red. Publica, consulta y captura
  episodios en una carpeta contenida, y usa `_delivery.py` para conciliar su
  proyección documental.

`_delivery.py` es reutilizable con ambos patrones. El adaptador define un espacio
de nombres de cola propio, aporta el consumidor con `estado_remoto` y `enviar`
y devuelve resultados con `status` según el contrato. La elección de transporte
pertenece al adaptador y se conserva en los tres runtimes.

- **Red acotada, como la constitución** (`docs/CONSTITUTION.md`): toda capacidad con red es opt-in y, por defecto,
  queda acotada a hosts locales o privados. El cliente HTTP compartido aplica ese límite con
  opt-in explícito para HTTPS remoto. Un transporte propio aplica los controles equivalentes.
- **Rutas contenidas** (CWE-22/73): ninguna lectura, escritura ni borrado fuera de la carpeta que el backend declara.
  Resuelve `dir` contra `_root` y exige que quede dentro (`realpath` + `commonpath`); toda ruta que leas de un
  manifiesto o de un `id` es un dato no confiable: si sale de esa carpeta, ignórala con aviso, nunca la sigas.
  `taxonomy.json` viaja entre sistemas: rechaza en cualquier SO un `dir` absoluto con forma de Windows (unidad `X:`
  o UNC `\\servidor`), que en POSIX pasaría por un nombre relativo (`ntpath.splitdrive`).
  No sigas enlaces al escribir: crea cada temporal con nombre aleatorio y creación exclusiva (`tempfile.mkstemp`, nunca
  `<destino>.tmp`), y rechaza un destino que sea enlace simbólico o tenga varios nombres duros antes del `os.replace`.
- **Referencias a credenciales**. Guarda en `taxonomy.json` la ruta privada o el nombre
  de la variable de entorno que espera tu adaptador. El valor queda fuera de la taxonomía.
- **Sanea** lo que devuelva el servidor antes de escribirlo en un `detalle`, y trata una respuesta de «encolado» como
  no confirmada.

Ofrece `campos_config()` y `validar_config(cfg, raiz)` para que `/setup` solicite campos
y valide sin red. Con `health(cfg).capacidades`, `/doctor` muestra una fila por
capacidad con estado, detalle y remedio. El README del contrato describe también
`puede_leer`, `consultar`, `proponer_config` y `estado_grupo`.

**Captura de sesiones e hitos.** Con `capturar(episodios, cfg)` recibes un iterable de
episodios neutros y la configuración más `_root`. `config.journal` controla las sesiones y
`config.hitos` los hitos. Omitir cualquiera de esas claves incluye su fuente. Devuelve
`{"ok": bool, "encolados": [...], "fallos": [...]}`, con identidades preparadas y diagnósticos
de preparación, respectivamente. Si no envías una sesión a propósito, cuéntala en `sin_enviar: {motivo: n}`. El CLI solo cuenta los elementos de cada lista. Ante
claves omitidas, usa `true` para `ok` y listas vacías para `encolados` y `fallos`.
El fixture `memoria_local_backend/memoria_local.py` muestra la captura en un destino local.
Si tu memoria tiene además un plugin que captura sesiones por su cuenta, decláralo con su módulo de
`consulta` para no duplicarlas ([contrato](../backends/README.md#plugins-que-capturan-la-sesión-por-su-cuenta)).

Si implementas `politica_captura(cfg)`, devuelve las tres claves `permitida` y `conciliar`
(booleanos), y `detalle` (texto o `None` cuando se permite). Si la respuesta es incompleta
o inválida, el CLI avisa, deja los episodios en local y sale con código 0 sin preparar ni
drenar. Si deniegas la captura, el CLI avisa con `detalle` y deja los episodios nuevos en
local. Con `conciliar: true`, llama a la función opcional
`drenar_episodios(cfg, solo_conciliar=True)` para consultar la entrega previa sin enviar.
Sin política o con captura permitida, el CLI llama a `capturar` y después a
`drenar_episodios(cfg)` si existe. Consulta el [contrato episódico](../backends/README.md#captura-episódica)
para los campos de los episodios, los códigos de salida y el informe de entrega.

**Lectura (`consultar`, solo si implementas `puede_leer`).** El núcleo ya **no** acota la consulta al proyecto ni
deriva un `group_id`: te entrega la `config` declarada tal cual (más `_root`). Acotar al proyecto lo que sirve la
consulta es **responsabilidad del adaptador** (filtra por el prefijo de ID o la carpeta de tu backend); lo que
devuelves pasa después por el filtro de aciertos del router y se degrada a lo local si falla.
`agent-kits/shared/knowledge-find.py` admite hasta 32 backends candidatos por intent.
Cuando hay más, elige una muestra distribuida sobre la lista ordenada por ID y
avisa cuántos omitió.

**Claves que `/doctor` añade a `cfg`.** `_root`, `_runtime` (`claude`, `codex` u `opencode`), `health.timeout_ms` y `timeout_ms` recortados a unos segundos y
`max_episodes` (≤ 200): la ventana de lectura de `verify()` en un diagnóstico rápido. Un adaptador que lea muchas
entradas la respeta; si no la usa, la ignora.

## 2. Dónde vive y cómo se carga

- **Carpeta propia del proyecto** (recomendado): déjalo, por ejemplo, en `.claude/knowledge-services/adapters/` y pasa
  `--backends-dir <carpeta>` a `knowledge-sync.py` (y a `knowledge-find.py --intent`). Sobrevive a las
  actualizaciones del plugin porque no está dentro de su caché.
- **`backends/<type>.py` del plugin**: solo si trabajas en un clon o un fork del plugin; en una instalación normal
  esa carpeta es la caché y se sobrescribe al actualizar.

Un `type` sin adaptador sale con exit 2 y «adaptador no disponible … ver add-backend.md», sin traceback;
el aviso es el mismo para cualquier `type`.

## 3. Declararlo en `taxonomy.json`

Siempre apagado al principio, y con `routing` explícito por categoría (una categoría sin `routing` no sale):

```json
{
  "categories": [
    {"key": "DECISION", "folder": "adr", "min_evidence": "human_confirmed_rule",
     "routing": {"mi-servicio": false}}
  ],
  "backends": {
    "mi-servicio": {"type": "mi-servicio", "enabled": false, "config": {"dir": "salida"}}
  }
}
```

Valida el fichero con `knowledge-schema.py <ruta>`: comprueba la forma genérica (`type`, `enabled` booleano, `config`
objeto, `routing` solo a ids declarados). La `config` propia del adaptador la valida el adaptador.

## 4. Probarlo y habilitarlo

1. Selecciona las categorías autorizadas con `routing.<id>` y habilita el backend
   con `enabled: true` para poder previsualizar.
2. Ejecuta `knowledge-sync.py --backend mi-servicio --root . --backends-dir <carpeta> --dry-run`
   y contrasta ID, versión y destino en el plan. Tras aprobar el plan, ejecuta sin `--dry-run`.
3. `--check`: `health()` + `verify()`; «incompleto» no es un verde. `--outbox-status` enseña la cola si algo falló.
4. `/doctor` pinta la fila en vivo del backend **si su adaptador está en `backends/`**; un adaptador de carpeta propia se
   comprueba con `--check --backends-dir`.
5. Escribe tus pruebas con el patrón de las suites del marco en el repositorio del plugin
   (`test_backend_verification` y `test_knowledge_sync_replay`): cargan el adaptador por `directorios` y recorren
   plan, apply, verify y un fallo a medias.

Retirar un backend: `enabled: false` y quitar sus claves de `routing`. Los datos ya publicados no se borran solos.
