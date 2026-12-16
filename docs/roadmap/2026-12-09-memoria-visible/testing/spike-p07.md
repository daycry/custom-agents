# P-07 · Contexto por fichero

Revisión de los contratos públicos y de la integración local del 15 de diciembre de 2026.

| Entorno | Evidencia y decisión |
|---|---|
| Claude Code | [PreToolUse](https://code.claude.com/docs/en/hooks#pretooluse) admite `hookSpecificOutput.additionalContext`. Se usan rutas de herramientas estructuradas. |
| Codex | [PreToolUse](https://developers.openai.com/codex/hooks/#pretooluse) admite el mismo campo. Se proyectan cabeceras de `tool_input.command` únicamente en `apply_patch`. |
| OpenCode | La [guía de plugins](https://opencode.ai/docs/plugins/) y el adaptador de este repositorio no acreditan un canal equivalente en `tool.execute.before`. Sin registro para este evento. Se conserva el brief compartido. |

Se reutilizan el lanzador y el lector de estado del proyecto, sin añadir dependencias. La prueba del lanzador valida su salida JSON. La entrega efectiva a un modelo depende de la instalación y de la versión del entorno.
