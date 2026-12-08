# jira-sync — crear issues (idempotente) y escribir de vuelta (Pasos 5 y 6)

> Referencia de la skill `jira-sync`. Léela **solo** al llegar al Paso 5 (tras el "sí" del Paso 4): detalle de `createJiraIssue` en modo tarea / modo fase, manifiesto de idempotencia y write-back a `tasks.md`.

## Paso 5 — crear (idempotente)

**[modo tarea]** Con el "sí", por cada tarea `T-XX` de `tasks.md`:
- `createJiraIssue(projectKey, issueTypeName, summary, description, parent?)`:
  - `summary` = `"T-XX · <título de la tarea>"`.
  - `description` = detalle/criterios de aceptación de la tarea (formato markdown) **+ enlace de vuelta** a la iniciativa (`docs/roadmap/<fecha>-<slug>/`) para no perder el contexto.
  - `parent` = la clave del padre (si aplica).
  - **Labels** (via `additional_fields`): `roadmap` y `<slug>` de la iniciativa, para poder filtrarla luego por JQL (`labels = "<slug>"`) — lo aprovecha el dashboard vivo desde Jira.
  - **`assignee`** (via `additional_fields`, siempre explícito): según `.claude/jira.json` (Paso 0-ter) — accountId propio si `"me"`, sin asignar si `"none"`. No dejes que el "asignado por defecto" del proyecto decida.
- **Idempotencia — manifiesto `.claude/jira-state.json`, decidida por el script:** antes de cada alta, `scripts/jira-flow.py alta --root "$PROJECT_ROOT" --ledger tasks.md --unidad T-XX --json` (sin red). Sigue su `accion`:
  - `existe` → ya hay `issueKey`: compruébalo con `getJiraIssue` y **no dupliques** (si cambió el título, ofrece `editJiraIssue`). Si Jira responde que **no existe** (borrado, no un error de red; ojo: Jira también da 404 **sin permiso** de lectura, p. ej. por un nivel de seguridad del issue, así que confírmalo con el usuario antes), `alta --unidad T-XX --no-existe KEY` retira esa clave (queda en `borrados`) y vuelve a `crear` con la misma label.
  - `crear` → el script ya anotó la **intención pendiente** (label `ca-alta-<hash>` + resumen redactado). Crea con el `summary` y **todas** las `labels` de la op y registra la clave con `jira-flow.py alta-confirmar --unidad T-XX --issue KEY`.
  - `reconciliar` → un alta anterior no se confirmó (timeout, corte): **no crees**. Lanza la `jql` de la op con `searchJiraIssuesUsingJql` y repite `alta` con `--encontrados` y **todas** las claves que devuelva (manda la label; el resumen es solo informativo, el issue pudo renombrarse): una → la adopta; varias → `decidir` (pregunta cuál vale y confirma esa). Sin resultados, `--sin-coincidencias`.
  - `reconfirmar` → Jira indexa la búsqueda con retraso: un issue creado justo antes del corte puede no salir aún. Espera `esperarSegundos`, repite la misma JQL y vuelve con `--encontrados` o `--sin-coincidencias`; solo una segunda búsqueda vacía tras la espera devuelve `crear`.
  - Exit 2 (estado ilegible, etiqueta del manifiesto inválida o intención no anotable) → no crees nada; repara el manifiesto primero. El manifiesto se lee y escribe bajo cerrojo (`.claude/.jira-state/.lock`) y de forma atómica, así que dos altas en paralelo no se pisan; `fase-01` y `fase-1` son la misma unidad.
- Muestra progreso ligero si son muchas ("Creando… 3 de 6").

**[modo fase]** Antes de agrupar, **valida el ledger** con el script compartido — un `tasks.md` mal formado (una `T-XX` fuera de fase, resumen descuadrado) crearía issues incorrectos:
```bash
R="${CLAUDE_PLUGIN_ROOT}"; M=agent-kits/shared/ledger-lint.py; case "$SHAREDKIT" in /*|?:*) R="${R:-${SHAREDKIT%/*/*}}";; esac; [ -f "$R/$M" ] || R="$(for r in "$PWD"/.{claude,codex,opencode} ~/.{claude,codex}/plugins/cache/daycry ~/.{claude,codex,config/opencode}; do find "$r" -maxdepth 5 -path "*/$M" ! -path "$r/jobs/*" ! -path "$r/worktrees/*" 2>/dev/null | sort -V | tail -1 | grep . && break; done)"; R="${R%/$M}"; LL="${R:+$R/agent-kits/shared/ledger-lint.py}"
python3 "$LL" "docs/roadmap/<fecha>-<slug>/tasks.md"   # exit 0 obligatorio para volcar en modo fase
```
Si da incoherencias duras, repórtalas y no vuelques hasta que el ledger esté limpio. Con el ledger en verde y el "sí", por cada **Fase** del plan (agrupa las `T-XX` por su fase leyendo `tasks.md`):
- `createJiraIssue(...)`:
  - `summary` = `"Fase N · <título de la fase>"`.
  - `description` = objetivo de la fase + **checklist de sus tareas** en markdown (`- [ ] T-XX · <título>` una por tarea) + enlace de vuelta a la iniciativa.
  - `parent`, tipo, labels y `assignee` igual que en modo tarea (el tipo se descubre por jerarquía, Paso 2; el `assignee` sale de `.claude/jira.json`, Paso 0-ter).
- **Fase sin tareas → no se crea issue** (avísalo).
- **Idempotencia:** el manifiesto mapea `fase-N → issueKey`. Mismo procedimiento con `jira-flow.py alta --unidad fase-N` y `alta-confirmar --unidad fase-N --issue KEY`.
- Escribe la clave Jira en la **cabecera de cada fase** de `tasks.md` (Paso 6).

## Paso 6 — escribir de vuelta y cerrar

- En `tasks.md`, anota junto a cada `T-XX` su **clave Jira** (p. ej. una columna "Jira" o un sufijo `→ PROJ-123`). Si se usó un padre/épica, anótalo en `improvement-plan.md`.
- Actualiza `.claude/jira-state.json`.
- Cierra en llano con el recuento y **enlaces clicables**: "Creé 6 subtareas bajo PROJ-59. Aquí las tienes: <URLs>."
