# Resolución de kits — preámbulo único

Fuente única del preámbulo con el que agentes, comandos, skills y sus referencias localizan el
bundle activo (regla 5 de `docs/CONVENTIONS.md`). Cada receta lo copia en **una línea** y no lo
vuelve a explicar: el porqué vive aquí. Nunca una ruta fija del repo ni de la caché del plugin: siempre este preámbulo. `tests/test_plugin_root_resolution.py` falla si una receta
de `agents/`, `commands/`, `skills/` o `agent-kits/` resuelve el kit sin este preámbulo.

```bash
R="${CLAUDE_PLUGIN_ROOT}"; M=agent-kits/shared/ledger-lint.py; case "$SHAREDKIT" in /*|?:*) R="${R:-${SHAREDKIT%/*/*}}";; esac; [ -f "$R/$M" ] || R="$(for r in "$PWD"/.{claude,codex,opencode} ~/.{claude,codex}/plugins/cache/daycry ~/.{claude,codex,config/opencode}; do find "$r" -maxdepth 5 -path "*/$M" ! -path "$r/jobs/*" ! -path "$r/worktrees/*" 2>/dev/null | sort -V | tail -1 | grep . && break; done)"; R="${R%/$M}"; MIKIT="${R:+$R/agent-kits/<kit>}"
```

## Precedencia

1. **`${CLAUDE_PLUGIN_ROOT}`.** Claude Code lo sustituye al cargar comandos, skills y agentes. No
   llega al entorno de Bash, ni a un `references/*.md` leído con Read, ni a Codex u OpenCode.
2. **`SHAREDKIT` inyectado.** Es la línea `Kit activo: SHAREDKIT='<ruta>'` del hook `SessionStart` o
   `Kit: SHAREDKIT='<ruta>'` del brief de `task-brief.py`: la **única línea de kit válida**, la del
   bundle ACTIVO. Se pega tal cual delante de la receta. Solo cuenta si no hay raíz y si es absoluta
   (`/…` o `X:…`; una relativa sería texto del consumidor); la comprobación del marcador que sigue
   descarta un `SHAREDKIT` que ya no existe.
3. **`find` en las seis raíces**, proyecto antes que usuario: `.claude`, `.codex` y `.opencode` del
   proyecto, las cachés del marketplace `daycry` y las de usuario (`~/.claude`, `~/.codex`,
   `~/.config/opencode`). Busca el marcador `agent-kits/shared/ledger-lint.py`, que solo existe en un
   bundle real; `sort -V | tail -1` elige la versión más alta y `grep . && break` corta en la primera
   raíz con resultado. Sin resultado, `R` y `X="${R:+$R/…}"` quedan vacíos y la pieza avisa.

Sin el paso 2, con el bundle en un directorio propio y sin `${CLAUDE_PLUGIN_ROOT}`, la receta no lo
encuentra (instalación parcial) o elige otra versión instalada en las raíces.

## Cómo se escribe una receta

- **Una por pieza**, con el preámbulo y la ruta al final: `X="${R:+$R/<ruta>}"`. Si la pieza usa
  varias rutas, la misma línea las define todas (`SHAREDKIT="${R:+$R/agent-kits/shared}" DASH=…`).
- **Las variables no sobreviven entre llamadas de Bash**: resuelve una vez y reutiliza la ruta
  absoluta que salió (dilo junto a la receta si la pieza usa la variable en otro bloque).
- **Piezas de desarrollo del propio plugin** (`quick-implement`, `adversarial-review`, `tdd`,
  `unit-tests`, `api-contract`, `code-health`, `dependency-upgrade`, `/dev-cycle` y su referencia de
  subagentes): tras el preámbulo, `[ -f "$PWD/$M" ] && R="$PWD"`, para que en el repo gane la copia de
  trabajo.
- **PowerShell** (receta de `/dev-cycle` para Codex en Windows): misma precedencia, con la línea
  del kit como `$SHAREDKIT = '<ruta>'`.
- **Exportaciones:** `scripts/export-interop.py` reordena las raíces para que Codex y OpenCode prueben
  antes las suyas, y `scripts/export-skills.py` las cambia por `${PORTABLE_ROOT:-.}` en el paquete
  portable. Si se añade un runtime, su raíz entra aquí, en todas las recetas y en esas dos tablas.
