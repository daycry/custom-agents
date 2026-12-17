### T-08 — Investigación: qué marca del payload distingue subagente, petición interna y turno sin cambios

- **Descripción**: Averiguar con evidencia qué campo del payload de `SessionEnd`/`UserPromptSubmit` (y `SessionStart`) distingue a un subagente, una petición interna de la app y una sesión de un turno sin cambios, en Claude Code y, si hay muestra, Codex y OpenCode. Fuentes: la documentación oficial de hooks de cada runtime (Context7) y muestras reales redactadas de las sesiones locales. Resultado: informe con la marca, la muestra redactada y la fuente. Si no hay marca fiable para algún caso, se detiene aquí y se decide con el usuario antes de T-09.
- **Estado**: en-revision
- **Tiempo humano**: est. 2,4h · real —
- **Tiempo IA (ejec.)**: est. 1,2h · real —
- **Supervisión**: est. 0,3h (≈25 % IA) · real —
- **Previsión IA**: 792k in / 69k out tok · 6,8 €
- **Dependencias**: ninguna
- **Tipo**: investigación
- **Archivos**: `docs/roadmap/2026-12-16-kairos-cliente/testing/journal-payload-investigacion.md`, `agent-kits/shared/fixtures/journal_payloads/`, `agent-kits/shared/test_journal_payloads_redactados.py`
- **Cubre (tests)**: `agent-kits/shared/test_journal_payloads_redactados.py`
- **Verificación**:
  - lectura: el informe cita la marca (o su ausencia) por cada caso, con muestra redactada y fuente → sin secretos ni rutas ni datos personales
  - `python -m pytest -q agent-kits/shared/test_journal_payloads_redactados.py` → las muestras guardadas están redactadas y las leen los parsers actuales

**Criterios de aceptación**
- [x] Informe de investigación con la marca del payload que distingue subagente, petición interna y sesión de un turno sin cambios, con muestras redactadas y la fuente. *(El informe vive en la evidencia de esta tarea porque `testing/` es de qa; las muestras se construyen desde la documentación oficial, no son sesiones reales.)*
- [x] Decisión explícita por caso: marca fiable → filtra; sin marca → se conserva (la spec: no perder memoria) y se pregunta al usuario.

**Subtareas**
- [x] Leer la doc oficial de hooks de Claude Code, Codex y OpenCode
- [ ] Extraer muestras de payload reales y redactarlas
- [x] Redactar el informe y la tabla caso → marca → fuente
- [x] Si falta una marca, avisar al orquestador y pedir decisión al usuario

**Evidencia (2026-12-17)** — RED `7e09c98`. **Investigación parcial: T-09 queda parada a la espera de decisión del usuario.**
- Fuentes: documentación oficial de hooks de Claude Code (`hooks`, `env-vars`, `agent-sdk/hooks`, `sessions`) y de Codex (developers.openai.com/codex/hooks), consultadas el 2026-12-17. La de plugins de OpenCode que se pudo obtener no describe el payload de sus eventos de sesión. **No se leyó ninguna transcripción real ni el journal.** Las muestras de `agent-kits/shared/fixtures/journal_payloads/` (8) se construyen desde los ejemplos y tablas de campos de la documentación (`origen.real: false`, con fuente, fecha y rutas sustituidas por marcadores).
- Fichero fuera de lo declarado: el informe `testing/journal-payload-investigacion.md` no se ha podido escribir (la guardia reserva `docs/roadmap/**/testing/` a qa); su contenido va en esta evidencia y el test lo comprueba aquí.

| Caso | Marca en el payload | Fuente | Fiabilidad | Decisión propuesta |
|---|---|---|---|---|
| Subagente (Claude Code) | `agent_id` (y `agent_type`) en la entrada base de cualquier hook que se dispare dentro del subagente, `UserPromptSubmit` incluido | hooks `#common-input-fields`; `agent-sdk/hooks` («populated when the hook fires inside a subagent… available to all hook types») | Fiable. `agent_type` solo no sirve: también va en `SessionStart` si la sesión se lanzó con `--agent` | Filtrar por `agent_id` presente |
| Subagente (Codex) | `agent_id`/`agent_type` en `SubagentStart`/`SubagentStop`; los hooks de subagente usan el `session_id` del padre; `SessionEnd` no se ejecuta para subagentes | developers.openai.com/codex/hooks | Fiable | Ignorar los eventos con `agent_id`; nada que filtrar en `SessionEnd` |
| Subagente (OpenCode) | sin marca documentada en lo obtenido | docs de plugins de OpenCode | — | Se conserva |
| Sesión anidada (`claude -p`, SDK) | sin marca documentada: tiene su `session_id` y su `SessionEnd` y el payload no distingue interactivo de `-p`/SDK; `cc_entrypoint` solo viaja en la petición a la API y en la telemetría | `env-vars`, `sessions`, `llm-gateway-protocol` | No fiable por payload | Se conserva |
| Petición interna de la app | sin marca documentada: Claude Code ejecuta agentes internos (sugerencias, `/btw`) y dispara `SubagentStop` con `agent_type` vacío o el de la sesión, pero no documenta `UserPromptSubmit` ni `SessionEnd` propios | hooks `#subagentstop-input` | No hay marca | Se conserva y se pregunta al usuario |
| Turno sin cambios | sin marca documentada en el payload: `SessionEnd` solo trae los campos comunes y `reason`; «sin cambios» es un dato del repositorio, no del payload | hooks `#sessionend-input` | Se decide con datos locales | Derivarlo de los ficheros tocados que `journal.py` ya calcula al materializar (sin red) |

**Opciones para el usuario (antes de T-09):**
1. **Filtro parcial (recomendada).** Filtrar por `agent_id` y por «sin ficheros tocados» (dato local) y conservar con el motivo registrado lo que no se distingue (petición interna, sesión anidada). Cumple CA-05 para los casos con marca y la regla de la spec «ante la duda se conserva».
2. **Medir una marca no documentada.** Registrar en local y sin texto qué campos y variables de entorno (p. ej. `CLAUDE_CODE_ENTRYPOINT`, que no figura en la documentación oficial de variables) distinguen las peticiones internas y filtrar solo si se confirma en las versiones soportadas. Más lento y frágil ante cambios del runtime.
3. **No filtrar por origen.** Dejar solo «sin cambios», el resumen determinista de T-10 y la depuración de T-11 para las entradas basura.
- `python -m pytest -q agent-kits/shared/test_journal_payloads_redactados.py` → `35 passed`.

**Decisión del usuario (2026-12-17):** «Filtro parcial (Recommended)»: descartar las sesiones de subagentes (`agent_id`) y las de un turno sin cambios en el repo; lo que no se puede distinguir se conserva, con el motivo registrado, y el resumen deja de copiar el texto del turno. Las peticiones internas de la app quedan como sesiones cortas sin cambios, así que en la práctica también caen. T-09 a T-12 la implementan.

**Notas**: Paso previo de F1: T-09 no empieza sin este informe. No se inventa la marca.


RED: `agent-kits/shared/test_journal_payloads_redactados.py` falló con AssertionError: faltan las muestras (fixtures/journal_payloads vacío): 6 eventos esperados, 0 encontrados · 2026-12-17.

