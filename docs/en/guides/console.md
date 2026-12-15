[Español](../../guides/console.md) · **English**

# Console guide: what each section answers

The local custom-agents console gathers a project's conversations, activity, memory, integrations and capabilities. For each section this guide says which question it answers, where to look first, three concrete uses and where the data comes from.

To open the console and pick a project, start with [the shared dashboard](dashboard.md). On a first visit, press **Cómo empezar** in the sidebar. The dialog offers five goals ("Continuar una conversación", "Comprobar una operación", "Buscar una decisión", "Ver servicios configurados" and "Encontrar un procedimiento"), each with an example and an **Ir a la sección** button that navigates and closes. Escape closes the dialog without navigating and returns focus to the help button.

The console interface is in Spanish, so quoted texts below are shown exactly as the screen shows them, with a gloss where it helps.

## Sesiones (Sessions)

Refreshing the view every two seconds does not force a new external inventory. Discovery waits 15 to 120 seconds between attempts.

**What it answers.** Which conversations can I continue here, and what exists in other applications?

**Look first at:**

- The **Conversaciones que puedes continuar aquí** block ("conversations you can continue here"): sessions opened from this console. The chosen one is marked as current.
- The sidebar counter. With a partial reading it shows "≥ 3": at least three, maybe more. Home and Sessions apply the same rule.
- The **Encontradas en otras aplicaciones · solo consulta** block ("found in other applications, read-only") below it.

**Three uses.**

1. Resume a conversation: pick it and type. If its connection closed, use **Retomar**.
2. Search by title. With no match the view says "No hay conversaciones con ese título", and **Quitar filtro** brings the list back and returns focus to the search field.
3. Check a session from another application: its card is read-only and its identifier is folded under **Datos técnicos**.

**Source and freshness.** The console records its own conversations in the project. Each runtime supplies the external inventory its own way (see [session visibility](session-visibility.md)). "Leído" shows the time of the last good reading; a provider that fails keeps the earlier time. The list refreshes every two seconds while the tab is visible.

## Actividad (Activity)

While visible, Activity polls every two seconds. It combines local hook events with snapshots from up to eight connected sessions. A missing measurement means that the provider did not report it.

**What it answers.** What is happening now, and what changed a moment ago?

**Look first at:**

- The counters **Subagentes con señal en el último minuto** and **Sin señal reciente**. A missing signal does not prove the process stopped.
- The **Línea de actividad**. Its **Leyenda** explains the four outcomes: "Iniciada", "Completada", "Falló" and "Operación observada · resultado sin comunicar".
- The **Cambios de estado de tareas** block, with rows "initiative · task · title".

**Three uses.**

1. Open **Ver tarea** on a state change to read that task's criteria. If the plan cannot be identified the row says "Plan sin identificar" and offers no button.
2. Open **Ver ejecución** to see a subagent's operations and last state.
3. Read the "Tokens y coste" note: hooks do not report them, and "—" does not mean zero.

**Source and freshness.** Project hooks (`sesion.actividad: true` in `.claude/dev.json`) and this console's own connections supply the signals. The plugin writes state changes to `.ledger-write/task-transitions.json`. When that file cannot be read the view shows "No se pudieron leer los cambios de estado de tareas".

## Memoria (Memory)

**What it answers.** Which decisions and rules does the project know, who approved them and what replaced them?

**Look first at:**

- The line "Lectura obtenida a las HH:MM · hace N s". After a failed refresh: "El refresco falló. Se conserva la lectura anterior y no se acredita su vigencia."
- Each row's provenance: **Aprobada**, **Heredada**, **Propuesta** or **Journal**.

**Three uses.**

1. Search a decision by word and open its detail.
2. See who curated it and when: "Curador: … · Fecha de aprobación: …".
3. Follow the succession ("Sustituida por", "Sustituye a") to the current entry, and see the journal sessions that cite its identifier.

**Source and freshness.** The console reads the project's `docs/knowledge/` read-only and caches the reading for ten seconds. A "partial" reading shows its code. An empty list caused by an exceeded budget is never presented as an empty memory.

## Integraciones (Integrations)

The visible view polls every two seconds. Check the reading time on the card and use **Reintentar lectura** to request a fresh check when a provider fails.

**What it answers.** Which environments and services does the project declare, and in what state?

**Look first at:** the **Entornos y servicios configurados** title and one of three states: "Sin servicios declarados", "Servicios desactivados" or "Configuración ilegible · revisa .claude/integrations.json". A valid declaration says "Declarado en el proyecto · conexión sin comprobar".

**Three uses.**

1. Open **¿Qué se ha comprobado?**: it names the file read, whether the declaration is valid and the next step, and states that the connection was not tried.
2. Press **Reintentar lectura** after fixing an unreadable file.
3. Press **Preparar configuración en una conversación**: it opens a draft you can review and sends nothing.

**Source and freshness.** The console reads `.claude/integrations.json` (or the legacy `.claude/jira.json` and `.claude/confluence.json`) and `.claude/knowledge-services/taxonomy.json`. It opens no connection: a card shows what is declared, never what is available.

## Capacidades (Capabilities)

The local catalog can reuse the previous result for up to 60 seconds. After installing an extension, allow that interval before checking the list again.

**What it answers.** Which agents, procedures and tools can I use in this project?

**Look first at:** the **Qué puedes usar en este proyecto** title and its three groups: **Especialistas**, **Procedimientos y comandos** and **Herramientas y automatizaciones**.

**Three uses.**

1. Combine the scope, environment and type filters with the search box. With no result "Ninguna coincidencia" appears and **Quitar filtros** resets everything.
2. Review a name conflict: the card lists the scope, environment and relative source of each piece sharing the name.
3. Press **Preparar mensaje para usar este procedimiento** on a skill to leave a draft in a new session.

**Source and freshness.** The inventory is local declarations: a piece found does not prove the environment loaded it. If it cannot be read the view says "No se pudo leer el catálogo" and **Volver a consultar** forces a new reading; while it recomputes it shows "Volviendo a consultar el catálogo…".

## Glossary

| Term | Meaning in the console |
|---|---|
| Scope (ámbito) | Where a piece lives: the plugin bundle or the project. |
| Environment (entorno) | The runtime it serves: Claude Code, Codex or OpenCode. |
| Bundle | The agents, skills and commands the plugin ships. |
| Declaration | What a project file asserts. It does not prove the thing works. |
| Hook | A notice an environment sends the project when it acts; it feeds Activity. |
| External inventory | Sessions other applications stored for this project. Read-only. |
| Ledger | An initiative's `tasks.md`: the source of its tasks' state. |
| Provenance (procedencia) | Where a row comes from: origin, scope, environment and relative source. |
| Subagent | An agent another one launches for a bounded task. |
| Succession (sucesión) | The chain of memory entries that replace one another. |
| Current (vigente) | The memory entry that has not been replaced. |
| "conexión sin comprobar" | Declared, but the console did not try the connection. |

Quoted texts are the ones the interface shows. The console listens only on `127.0.0.1`; no link in this guide carries credentials or the start-link fragment.
