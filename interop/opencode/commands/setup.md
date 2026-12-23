---
description: "Onboarding del plugin en un proyecto: presupuesto, desarrollo, hooks, statusline, memoria y capacidades opcionales en una pasada guiada. Conserva preferencias existentes. Úsalo con /setup o cuando el usuario pida configurar el plugin o preparar un proyecto nuevo."
---
<!-- GENERADO por scripts/export-interop.py desde commands/setup.md — no lo edites a mano.
     Regenera con `python3 scripts/export-interop.py`; el porqué está en `docs/INTEROP.md`. -->

> **Adaptación a OpenCode** (fichero generado; la fuente es `commands/setup.md`).
> Las skills se invocan con la herramienta `skill` (`skill({ id: "nombre" })`). Todo lo demás (puertas, artefactos, ledger) no cambia.

# /setup — dejar el proyecto listo en una pasada

Si hay otro comando con el mismo nombre, invoca el del plugin con `/custom-agents:setup`.

Evita el onboarding disperso (cada skill preguntando su opt-in la primera vez que se activa).
Una conversación corta y el proyecto queda configurado. **Idempotente**: si ya hay config, muestra
los valores actuales y ofrece cambiarlos.

## Pasos (una pregunta cada vez, en llano)
Resuelve el kit una vez y reutiliza las rutas absolutas (las variables no sobreviven entre llamadas de Bash):
```bash
R="${CLAUDE_PLUGIN_ROOT}"; M=agent-kits/shared/ledger-lint.py; case "$SHAREDKIT" in /*|?:*) R="${R:-${SHAREDKIT%/*/*}}";; esac; [ -f "$R/$M" ] || R="$(for r in "$PWD"/.{opencode,claude,codex} ~/.config/opencode ~/.{claude,codex}/plugins/cache/daycry ~/.{claude,codex}; do find "$r" -maxdepth 5 -path "*/$M" ! -path "$r/jobs/*" ! -path "$r/worktrees/*" 2>/dev/null | sort -V | tail -1 | grep . && break; done)"; R="${R%/$M}"; SL="${R:+$R/statusline/roadmap-statusline.sh}" SHAREDKIT="${R:+$R/agent-kits/shared}" KSYNC="${R:+$R/skills/knowledge-services/scripts/knowledge-sync.py}"
```
0. **¿Ya había configuración? → ofrece `/doctor` primero.** Si existe alguna de `.claude/rates.json`, `.claude/dev.json`, `.claude/integrations.json`, este proyecto ya pasó por aquí: ofrece ejecutar **`/doctor`** (solo lectura; red acotada únicamente para capacidades opcionales activadas) y parte de sus acciones prioritarias y del informe completo — así reconfiguras solo lo que sale ⚠️/❌ en vez de repreguntar todo. Si no hay ninguna config, salta al paso 1 sin mencionar `/doctor`.
1. **Presupuesto — `.claude/rates.json`.** Si no existe, créalo desde la plantilla (`agent-kits/evaluator/templates/rates.example.json`) confirmando con el usuario: tarifa €/h, jornada (8/7), ratio de supervisión, margen. Para el **precio de tokens**, ofrece ejecutar la skill **`rates-verify`** (consulta la doc oficial y lo escribe con fecha) en vez de dejarlo a 0; si el usuario no quiere ahora, déjalo a 0 = "a verificar". Si existe, resume valores y ofrece ajustar (y relanzar `rates-verify` si el precio es antiguo o está a 0).
2. **Integraciones por función — `.claude/integrations.json`.** Pregunta si necesita seguimiento de tareas, publicación de documentación u otra función, o ninguna. No elijas proveedor por defecto. Ejemplos: Atlassian (Jira/Confluence), Redmine, GitHub/GitLab, una wiki propia; la lista es abierta. Lee `agent-kits/shared/project-integrations.md`. Si el usuario declina, guarda `{"version":1,"bindings":[]}`; si elige una función, prepara bindings con la skill/herramienta real del proyecto o sesión, eventos y capacidades concretas. Nunca inventes nombres de tools. Valida con `integration-route.py --project <raíz> --check` antes de dar la configuración por válida. Configurado no significa conectado ni autorizado.
3. **Configuración del adaptador.** Solo para los bindings elegidos: identifica destino, granularidad tarea/fase, jerarquía, permisos y mapeos de estados. Credenciales en el conector o almacén seguro, no en el JSON. Si falta herramienta, deja el binding desactivado y explica cómo conectarla. No instales MCP, conectes cuentas, crees tareas ni publiques durante setup sin instrucción expresa. Una configuración existente no se migra ni reemplaza en silencio; previsualiza los cambios y conserva claves ajenas.
4. **Constitución del proyecto — `docs/CONSTITUTION.md` (opt-in).** Pregunta: "¿Quieres una constitución del proyecto — principios permanentes (código, arquitectura, convenciones, seguridad) que todos los agentes respetan y la revisión hace cumplir? [Sí/No]".
   - **No** → no se crea; los agentes trabajan sin ella (nunca bloquea). **Persiste la decisión** en `.claude/dev.json` con `"constitucion": false` — así los relanzamientos distinguen "declinado" (resume la decisión y ofrece cambiarla, sin re-preguntar de cero) de "nunca preguntado".
   - **Sí** → créala guiada desde la plantilla (`agent-kits/shared/templates/CONSTITUTION.template.md`): recorre las 4 secciones preguntando 2-3 principios por sección (breve — el fichero debe quedarse en 1-2 páginas); deja fuera lo que el usuario no tenga claro (mejor corta y real que larga e inventada). **Si el repo ya tiene código, propón cada principio desde lo que el código hace** con este umbral de señal: si una práctica domina y la alternativa es una minoría pequeña, va al borrador como principio con un fichero ejemplar, sin pregunta aparte (el usuario la ve al confirmar la sección); si hay empate o bifurcación en una dimensión central (gestión de errores, acceso a datos, estado, estructura de ficheros), pregunta **de una en una**, con evidencia de ambos lados (`fichero:línea` de cada variante y cuántos ficheros siguen cada una). Persiste `"constitucion": true` en `.claude/dev.json`. Si el fichero ya existe, resume sus principios y ofrece revisarla.
5. **Disciplina de desarrollo — `.claude/dev.json` (opt-in, defaults off).** Pregunta las tres opciones de la cadena nativa de `/dev-cycle`, explicando el coste/beneficio en una frase cada una:
   - `tdd` — "¿Test antes del código (skill `tdd`: RED-GREEN-REFACTOR con evidencia del rojo en el ledger)? [No]"
   - `worktree` — "¿Cada iniciativa en un worktree de git aislado? [No]"
   - `subagentes` — "¿Cada tarea implementada por un subagente de contexto fresco (más calidad por tarea, más tokens)? [No]"
   - `guardrails` — **default ACTIVADO** (solo se ofrece desactivar): "El `implementer` lleva un hook de guardia determinista (en `docs/roadmap/` solo `tasks.md`, trabajar en rama, sin `git push --force`/`branch -D`/`rm -rf` peligrosos). ¿Mantenerlo activo? [Sí]". Solo si el usuario dice no, escribe `"guardrails": false` (o por regla: `{"alcance": true, "ramaPrincipal": false, "git": true}`); si dice sí, no escribas la clave (ausente = activo).
   Escribe `.claude/dev.json` con lo elegido (p. ej. `{"tdd": false, "worktree": false, "subagentes": false}`). Si ya existe, resume y ofrece cambiar.
   Pregunta «¿Quieres activar `sesion.contextoFichero` para consultar memoria aprobada al leer o editar?». Por defecto está apagado. Explica que cada llamada añade latencia local y hasta 800 caracteres de contexto (4.000 por sesión) y puede introducir sesgo. Solo guarda `true` con aceptación explícita. Conserva la configuración existente si se omite la respuesta.

   Claves opcionales de `sesion` que **no** se preguntan (defaults sensatos; se cambian a mano, regla 9 de CONVENTIONS): `indice` (true), `journal` (true), `captura` (true: el hook `UserPromptSubmit` guarda el turno del usuario en un log crudo NO versionado para el journal, con opt-out `<private>` y secretos redactados), `resumen` (false por defecto; con `sesion.resumen: true` el cierre reescribe la entrada del journal con un resumen por IA, `claude -p --bare` sobre las decisiones y pendientes ya extraídos, nunca sobre el texto de los turnos; requiere `ANTHROPIC_API_KEY` y el binario `claude` en el PATH, y sin cualquiera de los dos se queda el resumen determinista con un aviso; el determinista nunca cita el turno), `memoria` (true) y `actividad` (booleano, false: señales nativas recientes en el panel servido, sin liveness; [uso y límites](../docs/PLUGIN-PANEL.md)). Menciónalas en una línea al terminar el paso, sin preguntar ni crear/activar la clave automáticamente.
5-perfil. **Perfil de ejecución (opt-in, normal por defecto).** Ofrece `normal` o `lite`, conservando la elección ya guardada. `lite` es un preajuste de `subagentes`: reduce contexto y despacha cada tarea en secuencia, sin paralelismo, al `implementer` nativo (su guardia no aplica al hilo principal); mantiene revisores frescos secuenciales, TDD elegido, revisión, QA y cobertura. Mergea solo `"perfil": "normal|lite"` en `.claude/dev.json`; no cambies los toggles anteriores: al volver a normal recuperan su efecto. Muestra `execution-profile.py --project <raíz del proyecto> --json` del shared del mismo bundle: es la fuente de flags efectivos. En lite el brief tiene techo de 6.000 caracteres y requiere writer operativo; un mínimo obligatorio que no cabe o writer ausente impide el despacho, con diagnóstico para dividir la tarea o restaurar el bundle. No prometas un contexto efectivo del modelo ni capacidad de edición por elegir este perfil.
5-bis. **Statusline (opt-in, default No).** Pregunta: "¿Mostrar el progreso del roadmap y el coste de la sesión en la barra de estado de Claude Code? [No]".
   - **No** → persiste `"statusline": false` en `.claude/dev.json` y no toca `settings.json`.
   - **Sí** → resuelve la ruta del script **en tiempo de setup** y escríbela **ABSOLUTA** (la doc oficial de `statusLine` solo documenta `~` en `command`, no `${CLAUDE_PLUGIN_ROOT}`, y el `settings.json` de un plugin no admite la clave `statusLine`; verificado 2026-09-02): la de `$SL`, de la receta del kit.
     (La búsqueda excluye `jobs/` y `worktrees/` bajo cada raíz: las copias temporales y los worktrees no se eligen nunca; gana el plugin instalado o el proyecto. Si `$SL` queda vacío, no hay instalación válida.) Luego **mergea** (sin pisar otras claves) en `.claude/settings.json` del proyecto el bloque oficial:
     ```json
     { "statusLine": { "type": "command", "command": "<ruta absoluta de $SL>" } }
     ```
     Si `settings.json` no existe, créalo con solo ese bloque. **Si ya hay una `statusLine` del usuario**, muéstrala y **no la sustituyas** sin confirmación explícita (por defecto se conserva la suya y se anota `"statusline": false`). Persiste `"statusline": true` en `.claude/dev.json`. Si `$SL` está vacío (instalación parcial), avisa y no escribas nada.
   - Qué muestra (una línea, ≤ ~100 caracteres): `[Opus] $0.01 ctx 8% · 📋 <slug> T-04/12 33%` (varias iniciativas activas → `📋 N iniciativas activas`). Sin `jq` usa `python3`; sin ninguno, solo el modelo. Nunca falla.
   - **Reversión**: borrar la clave `statusLine` de `.claude/settings.json` (o `/statusline remove`) y poner `"statusline": false` en `dev.json`. Relanzar `/setup` también lo ofrece.
5-ter. **Lentes condicionales de la revisión — seguridad Y rendimiento (opt-in, default `auto` cada una).** Son dos preguntas independientes, misma mecánica y mismo script (`review-lens-select.py`) por debajo:
   - **Seguridad:** "¿Añadir una lente de SEGURIDAD a la revisión adversarial cuando el cambio toque auth/sesiones/secretos/config sensible? [auto (recomendado) / siempre / nunca]". Explica en una frase: `auto` = solo si se detectan rutas o líneas sensibles en el diff (coste cero en cambios de prosa); `siempre` = un revisor de seguridad en cada revisión; `nunca` = sin ella.
   - **Rendimiento:** "¿Añadir una lente de RENDIMIENTO cuando el cambio toque repositorios/consultas/colas/bucles o introduzca patrones costosos (N+1, `await` en bucle, `sleep` bloqueante)? [auto (recomendado) / siempre / nunca]". Misma explicación de `auto`/`siempre`/`nunca` que la de seguridad, adaptada a rendimiento.
   - Persiste `"revision": {"lenteSeguridad": "<auto|siempre|nunca>", "lenteRendimiento": "<auto|siempre|nunca>"}` en `.claude/dev.json` **mergeando** (sin pisar `tdd`/`worktree`/`subagentes`/`guardrails`/`statusline` ni otras claves de `revision`). Si el usuario elige `auto` en alguna, escribe la clave igualmente (deja constancia de que se preguntó).
   - Menciona como **ajuste manual** (no preguntes): `"revision": {"excluir": ["hooks/**"]}` saca globs de la heurística de **ruta** de AMBAS lentes (para repos cuyos ficheros inocuos casen los stems, p. ej. hooks llamados `session-*.sh`, o un módulo `queue-utils.py` sin coste real) sin sacarlos del escaneo de contenido. Detalle en la skill `adversarial-review` §1 y en `docs/CONVENTIONS.md` regla 9.
   - Idempotente: si `revision.lenteSeguridad` o `revision.lenteRendimiento` ya existen, resume el valor actual de cada una y ofrece cambiarlo por separado.
5-quater. **Modelos por agente (opcional, default = frontmatter).** Muestra la tabla efectiva con el script determinista y pregunta: "¿Quieres cambiar el modelo de algún agente para este proyecto? [No]".
   ```bash
   python3 "$SHAREDKIT/model-tier.py" --all      # tabla: agente · model · effort · fuente (frontmatter / dev.json)
   ```
   - **No** → no escribas la clave (ausente = tiering del frontmatter, tabla de `docs/CONVENTIONS.md`).
   - **Sí** → por cada agente que el usuario nombre, pregunta `model` (`haiku` · `sonnet` · `opus` · `inherit` · un id `claude-…`) y, opcionalmente, `effort` (`low` · `medium` · `high` · `xhigh` · `max`); **mergea** `"modelos": {"<agente>": {"model": "…", "effort": "…"}}` en `.claude/dev.json` sin pisar otras claves (solo las claves que el usuario cambie; el resto sigue en el frontmatter) y vuelve a mostrar `model-tier.py --all` como confirmación.
   - **Dilo en llano y con honestidad:** el `model` de `dev.json` se aplica cuando un **orquestador** (`/dev-cycle`, `/pm-cycle`, la revisión) despacha al agente (lo pasa en el parámetro `model` del Agent tool); si el usuario invoca `@agente` a mano, manda el frontmatter. El `effort` de `dev.json` es **informativo**: el Agent tool no lo admite por invocación (contrato oficial verificado 2026-09-03), así que el efectivo es el del frontmatter.
   - Idempotente: si `modelos` ya existe, la tabla ya lo refleja (columna `fuente` = `dev.json`); ofrece cambiar o borrar la entrada.
5-quinquies. **Cobertura mínima de tests (opt-in, default sin gate; skill `unit-tests`).** Pregunta: "¿Quieres un umbral MÍNIMO de cobertura de tests que el `implementer` compruebe al cerrar cada fase (solo sobre los ficheros que esa fase cambió, nunca sobre el proyecto entero)? [No / número %]". Explica en una frase: mide con la herramienta oficial del stack (pytest-cov, jest, phpunit, go) si está instalada; sin ella, solo informa y no bloquea.
   - **No** → no escribas la clave `tests` (ausente = sin gate; el `implementer` solo informa si la herramienta de cobertura está disponible).
   - **Número** → escribe `"tests": {"coberturaMinima": N}` en `.claude/dev.json` (mergeando, sin pisar `tdd`/`worktree`/`subagentes`/`guardrails`/`statusline`/`revision`/`modelos`).
   - Idempotente: si `tests.coberturaMinima` ya existe, muestra el valor y ofrece cambiarlo o quitarlo.
5-sexies. **Capacidades opcionales del plugin (registro `capabilities.py`, CA-14).** Lista las capacidades registradas en un único paso. El Knowledge Gate está siempre activo y `training` avisa de su retirada. El proyecto declara sus backends de `knowledge-services` en `taxonomy.json`. Para añadir un adaptador propio, consulta `skills/knowledge-services/references/add-backend.md`.
   ```bash
   python3 "$SHAREDKIT/capabilities.py" --root .      # una línea por capacidad: id, enabled, health, doctor
   ```
   - **Activación o cambio de un backend, sin conectar.** Pide el `id` y el `type` que el usuario quiere configurar. Lista los campos del adaptador elegido y recórrelos según su tipo, ayuda y valor actual o predeterminado. Conserva los demás campos de la `config` guardada. Si un campo lleva `secreto: true`, pide únicamente la ruta al fichero. Si el adaptador no declara `campos_config` o `validar_config`, comunícalo y remite a su guía de configuración.
     ```bash
     python3 "$R/skills/knowledge-services/scripts/backend-config.py" --type "$tipo" --campos
     python3 "$R/skills/knowledge-services/scripts/backend-config.py" --type "$tipo" --validar - --root . <<'JSON'
     <objeto JSON de config propuesto>
     JSON
     ```
     Solo con exit 0 puedes guardar `taxonomy.json`. Prepara `backends.<id>` con `type`, `enabled: true` y la `config` validada. Si falla, muestra los errores por campo y deja la taxonomía intacta hasta que la configuración pase. Si el adaptador está en un directorio extra, pasa `--backends-dir` en ambas llamadas.
   - Si aún no existe `.claude/knowledge-services/taxonomy.json`, ofrece crearlo desde `agent-kits/shared/templates/taxonomy.json`. La plantilla no declara ningún backend y el Knowledge Gate puede usarla en memoria.
   - **Nombre del proyecto (`id_prefix`).** Propón el nombre con el script (no escribe nada sin `--aplicar`) y pide confirmación o uno propio; si no cumple `^[a-z][a-z0-9-]*$` (hasta 64, y no es una palabra reservada de YAML: `y`, `n`, `yes`, `no`, `on`, `off`, `true`, `false`, `null`, `~`) el script sale con 2: rechaza, vuelve a preguntar y no guardes:
     ```bash
     python3 "$SHAREDKIT/knowledge-schema.py" --setup-id-prefix --root . [--id-prefix <nombre>] [--aplicar]   # JSON: propuesta, avisos, escrito; exit 0/2
     ```
     Muestra tal cual los `avisos` del JSON, si los hay: nunca bloquean. Si `approved/` ya tiene entradas, la propuesta es el prefijo dominante de sus `id` (campo `dominante` del JSON: prefijo, entradas y total) en vez del nombre de la carpeta, y el script avisa de la discrepancia cuando `taxonomy.json` o el nombre elegido difieren de él: enséñasela al usuario antes de guardar.
   - Si se está configurando un backend, omite `--aplicar` y guarda en una sola escritura la propuesta validada y los cambios de taxonomía confirmados por el usuario.
   - **Antes de la primera sincronización de un backend enchufado**, si su adaptador implementa `estado_grupo`, revisa primero si el estado local indica que el destino ya trae contenido de otro origen. La consulta al servidor es opt-in y solo para el backend con destino loopback que el usuario autorice. Si no responde, muestra «no verificado». El aviso es informativo (exit 0).
     ```bash
     python3 "$KSYNC" --avisos-grupo
     python3 "$KSYNC" --avisos-grupo --consultar-servidor --backend <id>   # solo con opt-in
     ```
   - Para las demás capacidades que el usuario quiera activar, sigue su `setup_step` declarado (nada de auto-discovery de red).
   - **`training` está retirada**: la captura de casos en vivo ya no existe y este paso no la ofrece. Si el proyecto trae un `.claude/knowledge-services/training.json` antiguo, `/doctor` lo avisa; los casos cerrados se exportan a posteriori con `skills/training-data-services/scripts/export-cases.py`.
   - Menciona `/doctor` como la forma de comprobar, DESPUÉS de activar una capacidad con backend, si está sana en vivo (comprobación de red real, opcional y sin bloquear este paso).
   - Idempotente: relanzar este paso vuelve a mostrar el estado actual sin repreguntar lo ya declarado.
6. **Resumen final**: tabla corta con lo decidido y dónde vive cada config, y los siguientes pasos naturales (`/pm-cycle <idea>` para la primera iniciativa, o `@analyst` si la idea está verde).

## Reglas
- **Nada de jerga** (no menciones cloudId, manifiestos, etc.); los tecnicismos se resuelven por debajo.
- **No conectes ni publiques nada** en este comando salvo autorización expresa para una operación concreta del adaptador elegido.
- Respeta decisiones previas: esto **configura**, no fuerza. Cambiar de opinión = relanzar `/setup`.
- Los mergeos en `.claude/dev.json` (pasos 5, 5-bis, 5-ter, 5-quater) nunca pisan claves que no se hayan preguntado en ese paso.
