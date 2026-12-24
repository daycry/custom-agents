---
description: "Muestra el estado de todas las iniciativas del roadmap (spec, evaluación, plan, tasks, testing), sus estados, prioridad y presupuesto. Lee docs/roadmap/ y ESCRIBE docs/roadmap/dashboard.md y la carpeta docs/roadmap/panel/ (panel multi-página exportado); no toca spec, evaluación, plan ni tasks, y no crea docs/roadmap/ si falta. Con --metrics, en su lugar, el informe real vs estimado (horas y tokens estimados frente a los reales imputados en tasks.md, con desviaciones y total de cartera) en docs/roadmap/metrics.md. Usa las skills roadmap-dashboard (datos) y plugin-panel (presentación)."
---
<!-- GENERADO por scripts/export-interop.py desde commands/roadmap-status.md — no lo edites a mano.
     Regenera con `python3 scripts/export-interop.py`; el porqué está en `docs/INTEROP.md`. -->

> **Adaptación a OpenCode** (fichero generado; la fuente es `commands/roadmap-status.md`).
> Las skills se invocan con la herramienta `skill` (`skill({ id: "nombre" })`). Todo lo demás (puertas, artefactos, ledger) no cambia.

# /roadmap-status — panel de estado del roadmap

Si hay otro comando con el mismo nombre, invoca el del plugin con `/custom-agents:roadmap-status`.

Produce una vista de un vistazo de la cartera de iniciativas en `docs/roadmap/`. **Lee** el roadmap y
**escribe solo** `docs/roadmap/dashboard.md` y la carpeta `docs/roadmap/panel/`: no toca
spec/evaluación/plan/tasks. Complemento visual de `/pm-cycle` (que define una a
una) y de `/pm-backlog` (que prioriza).

## Pasos
1. Fija la raíz: `docs/roadmap` por defecto, o la que pase **$ARGUMENTS**. Si **$ARGUMENTS** trae `--metrics`, sigue el «Modo `--metrics`» de abajo y no generes el panel.
2. Localiza el generador de datos y el panel opcional sin depender del scope. Si el panel no está disponible, entrega `dashboard.md` y avisa sin bloquear el estado local. Reutiliza la ruta absoluta de `DASH` en cada llamada (las variables no sobreviven entre llamadas de Bash):

   ```bash
   R="${CLAUDE_PLUGIN_ROOT}"; M=agent-kits/shared/ledger-lint.py; case "$SHAREDKIT" in /*|?:*) R="${R:-${SHAREDKIT%/*/*}}";; esac; [ -f "$R/$M" ] || R="$(for r in "$PWD"/.{opencode,claude,codex} ~/.config/opencode ~/.{claude,codex}/plugins/cache/daycry ~/.{claude,codex}; do find "$r" -maxdepth 5 -path "*/$M" ! -path "$r/jobs/*" ! -path "$r/worktrees/*" 2>/dev/null | sort -V | tail -1 | grep . && break; done)"; R="${R%/$M}"; DASH="${R:+$R/skills/roadmap-dashboard/scripts/build_dashboard.py}" PANEL="${R:+$R/skills/plugin-panel/scripts/build_panel.py}"
   if [ -d docs/roadmap ] && [ -f "$DASH" ]; then
     python3 "$DASH" --root docs/roadmap --md docs/roadmap/dashboard.md
     if [ "$?" -eq 0 ] && [ -f "$PANEL" ]; then
       python3 "$PANEL" --export docs/roadmap/panel --project "$PWD"
     fi
   fi
   ```

3. Si `docs/roadmap/` no existe todavía, el bloque anterior no ejecuta nada: dilo y sugiere crear la primera iniciativa con `/pm-cycle <objetivo>`. No crees carpetas vacías. Si `build_dashboard.py` falla, tampoco se exporta el panel: informa del error en vez de dejar una exportación a medias.
4. Entrega el resultado generado en esta ejecución: `dashboard.md` y, solo si el módulo opcional pudo exportarlo, `panel/iniciativas.html`. Un HTML antiguo no acredita exportación actual. Resume nº de iniciativas y reparto por estado de spec.
5. Si existe un `docs/roadmap/dashboard.html` de una versión anterior, avisa **una vez** de que ya no se regenera y de que la vista nueva es `docs/roadmap/panel/`. Nunca lo borres.

## Notas
- Genera `dashboard.md` y, con el módulo de catálogo disponible, un panel HTML local. La documentación puede proyectarse mediante `project-integrations.md`, sin exigir un proveedor.
- La carpeta `panel/` es una exportación estática con las iniciativas, sus tareas y la memoria si la hay, sin el catálogo del plugin: para progreso en vivo usa `/plugin-catalog --serve`. No hay refresco automático: vuelve a ejecutar `/roadmap-status` para actualizarla. En Confluence, la página se refresca cuando se sincroniza `docs/` (la skill regenera el `.md` antes de publicar).
- Las integraciones se eligen en este proyecto; este comando no fuerza publicación ni conexión.

## Modo `--metrics` — real vs estimado (cierre del presupuesto)

Con `--metrics` en **$ARGUMENTS** (`/roadmap-status --metrics [ruta]`) no se genera el panel: se escribe el informe real vs estimado.

Cierra el bucle del presupuesto: mientras `/pm-cycle` y `planner` **estiman** (horas, coste €,
tokens), este comando muestra lo que **de verdad ha costado**, leyendo las horas `real` de cada
`tasks.md`. **Lee** las iniciativas sin tocarlas y escribe un único fichero: `docs/roadmap/metrics.md`.

### Pasos del modo `--metrics`
1. Fija la raíz (`docs/roadmap` por defecto, o la ruta que acompañe a `--metrics` en **$ARGUMENTS**).
2. Localiza el generador de la skill **`roadmap-dashboard`** con la receta del paso 2 de «Pasos» (una sola receta por comando) y ejecútalo en modo métricas en lugar de su bloque `if`:

   `python3 "$DASH" --root docs/roadmap --metrics-md docs/roadmap/metrics.md`

3. Presenta `docs/roadmap/metrics.md` y resume en 1-2 líneas: desviación total (real vs estimado) y qué iniciativas se desvían más.

### Notas del modo `--metrics`
- **Producción = Tiempo IA (ejec.) + Supervisión** (lo que `jira-sync` imputa). Se compara real/est de la fila TOTAL de cada `tasks.md`; también muestra horas humanas y tokens.
- El informe incluye la sección **Coste de proceso**: lo que costó *producir* spec/evaluación/plan/tasks (bloque `generacion:` del frontmatter, medido con tokens reales por `usage-meter`), separado del coste de implementación. Duraciones en formato `XhYm`. Iniciativas sin bloque → "sin datos" (no se inventa 0).
- `usage-meter.py close` emite además claves de procedencia y cobertura (`tokens_procedencia`, `tokens_cobertura`, `coste_procedencia`, `coste_cobertura`, `coste_sin_precio`…; ver `docs/observability.md`) que se copian al bloque `generacion:`. El informe las agrega: columna **Procedencia** por iniciativa y línea **«Procedencia (cartera)»** que separan tokens medidos por transcript (cobertura completa/parcial) de sin medida y de procedencia desconocida, y coste estimado completo de incompleto (con sus clases sin precio), contando cuántos artefactos aportan cada caso. Un bloque antiguo sin esas claves es «procedencia desconocida», nunca medido; un `eur` es tokens × tarifa, nunca una factura, y un dato ausente sale como `—`/`null`, nunca como 0.
- Desviación negativa = menos horas reales que estimadas (más eficiente); positiva = sobrecoste.
- El **coste €** sale de multiplicar horas por la tarifa de `.claude/rates.json` (config compartida de presupuesto).
- Si aún no hay horas `real` registradas, lo indica en vez de inventar cifras.
- Se apoya en los avisos del generador: si una `evaluation.md`/`tasks.md` cambió sus etiquetas y algo no se lee, sale por `stderr`.

Lo que no se midió sale como «—» y queda fuera del total y de la desviación. El `0 / 40h` de la plantilla es «sin medir»; un cero real se anota con su procedencia: `0 (medido) / 40h`.

> El informe cierra el coste de proceso con la línea «N de M bloques `generacion:` con `fuente: estimado`»: dice cuántas de esas cifras son una medida y cuántas una estimación con formato de medida. Las filas de `docs/roadmap/CALIBRATION.md` marcadas `(estimado)` quedan fuera de la mediana que usa `agent-kits/shared/usage-meter.py`.
