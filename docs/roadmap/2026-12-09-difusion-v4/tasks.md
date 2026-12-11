---
tasks: difusion-v4
descripcion: >
  Visibilidad de custom-agents tras la v4.0.0. El paquete npm sigue en 1.20.1 porque `release.yml` solo publica
  en GitHub. El README tiene un TODO del GIF del quickstart y no explica el valor en el primer pantallazo.
  Tampoco hay ninguna demo. Origen: análisis de difusión revisado por Codex el 2026-12-09 (informe en el
  scratchpad de la sesión) y decisiones del usuario del mismo día («Añadir npm a release.yml»; «mejorar el
  readme para hacerlo más viral, la creación de un video»). La descripción, los 20 topics y Discussions ya se
  aplicaron en GitHub con OK del usuario.
estado: completado       # borrador | en-progreso | completado | cancelado
creado: 2026-12-09
actualizado: 2026-12-09
flujo: rapido             # vía rápida de /dev-cycle: sin spec/evaluación/plan; conserva verificación + revisión de dos lentes
changelog: Changed
verificacion: obligatoria # cada `### T-XX` lleva `- **Verificación**:`; ledger-lint lo exige
test-plan: n/a (sin UI)   # README, workflow de release y un generador de SVG con tests
---

# Checklist de Tareas — difusion-v4 (vía rápida)

| | |
|---|---|
| **Estado** | completado |
| **Fecha** | 2026-12-09 |
| **Plan** | n/a — **vía rápida** (sin spec, evaluación ni plan; ledger ligero, verificación y revisión de dos lentes) |

> **⚠️ Ledger canónico de progreso.** Este fichero es la **fuente única de verdad** del avance del cambio.

> **Autorización.** El usuario decidió el 2026-12-09 añadir la publicación npm a `release.yml` y mejorar el README y la demo para la difusión. Implementa Codex gpt-6.2-sol (esfuerzo high, sin sandbox, en la carpeta del repo), comitea Claude y revisa Claude Opus 5.5 (regla permanente del usuario). Nada se publica fuera del repo sin un OK aparte: ni npm, ni redes, ni directorios.

> **Nota de lanzamiento (orquestador, 2026-12-09, revisión intento 2).** La difusión externa (Show HN, Reddit, directorios) no empieza hasta que npm sirva ≥ 4.x: hoy `latest` es 1.20.1. Pasos del mantenedor:
> 1. crear el secret `NPM_TOKEN`;
> 2. sacar la siguiente release con este workflow, que la deja en staging;
> 3. aprobarla con 2FA (`npm stage approve` o npmjs.com).

- **Retro**: exenta (vía rápida)

## Fase 1 — distribución, README y demo

**Estado**: completado · **Estimado**: 5,5h IA · **Real**: — · **Lentes**: A + B (+ C en T-01: secretos de CI)

### T-01 — `release.yml` prepara también la publicación en npm

- **Descripción**: añadir a `release.yml.MANUAL-COPY` y a `.github/workflows/release.yml`, que deben quedar idénticos, un paso que envíe a staging de npm el mismo paquete de la release.
  - Se envía el `.tgz` del tag con `npm stage publish --access public --provenance`, autenticando con el secret `NPM_TOKEN` y con `id-token: write` para la procedencia. La [política de npm](https://docs.npmjs.com/policies/dual-use/) exige aprobación con 2FA para la promoción de este paquete declarado `dual-use`.
  - Antes de publicar, el paso comprueba que la versión de `package.json` coincide con el tag. Si esa versión ya existe en el registro, no se sobrescribe: se verifica su integridad y el paso termina sin error.
  - Sin `NPM_TOKEN`, avisa y salta la publicación sin romper la release de GitHub.
  - `docs/INSTALL.md` y su espejo EN explican la automatización y conservan el procedimiento manual como respaldo.
- **Changelog**: Cada release adjunta el tarball npm y envía el mismo artefacto a staging con procedencia verificable para su aprobación con 2FA.
- **Estado**: completado
- **Cerrada**: 2026-12-09
- **Tipo**: ci
- **Tiempo IA (ejec.)**: est. 1,0h · real —
- **Dependencias**: —
- **Archivos**: `release.yml.MANUAL-COPY`, `.github/workflows/release.yml`, `docs/INSTALL.md`, `docs/en/INSTALL.md`, `tests/test_ci_manual_copy.py`, `tests/test_release_npm_step.py`, `CHANGELOG.md`, `CHANGELOG.es.md`, `scripts/release/npm-stage.sh` (fix1 M1–M3, paso compartido de staging).
- **Verificación**:
  - `python -m pytest -q tests/test_ci_manual_copy.py tests/test_release_npm_step.py` → verde. El test comprueba el paso de staging, la comprobación de versión, `--provenance`, el permiso `id-token: write`, el salto sin secret y la ausencia de tokens en claro.
  - `python scripts/release.py --check` → OK.

**Criterios de aceptación**
- [x] El workflow prepara la publicación en staging con `--provenance` y solo en tags `v*`.
- [x] Una versión de `package.json` que no coincide con el tag hace fallar el paso, antes de publicar.
- [x] Una versión ya publicada no se sobrescribe y el paso termina en verde tras verificar su integridad.
- [x] Sin `NPM_TOKEN`, se emite un aviso y la release de GitHub sigue.
- [x] La copia `.MANUAL-COPY` y la del workflow coinciden (`test_ci_manual_copy`).

RED: `tests/test_release_npm_step.py` falló con 5 failed, 16 passed in 2.27s (exit 1). AssertionError: release.yml has no npm publish step. release.py --check: exit 0, versiones 4.0.0 y CHANGELOG EN/ES coherentes · 2026-12-09.

**Evidencia GREEN** · 2026-12-09

- `python -m pytest -q tests/test_ci_manual_copy.py tests/test_release_npm_step.py` → `21 passed`, exit 0. Se ajustó la comprobación del comando del RED para exigir staging y rechazar la publicación directa desde CI.
- `python scripts/release.py --check` → `OK: todas coinciden en 4.0.0` y ambas secciones `[4.0.0]` presentes, exit 0.
- Bash con npm simulado → 9 casos correctos. Cubre secret ausente, tag incoherente, integridad coincidente o distinta en npm y en staging, fallo del registro y versión ausente. Queda por verificar el recorrido en GitHub Actions y la promoción con 2FA.


RED: `tests/test_ci_manual_copy.py tests/test_release_npm_step.py` falló con fix1: 6 failed, 25 passed (exit 1). AssertionError por el paso npm todavía en línea, dos casos con entradas rechazadas y la recuperación manual sin workflow ni guías EN/ES. Los siete casos base con npm falso pasan. El mutante de revisión falla 4/4 por assert y su cambio aislado de detección de staging falla 2/2 · 2026-12-09.

**Evidencia GREEN fix1** · 2026-12-09

- `python -m pytest -q tests/test_ci_manual_copy.py tests/test_release_npm_step.py` → `31 passed`, exit 0. Las dos copias del workflow son idénticas. El script compartido comprueba el nombre del paquete y la versión, y considera solo las entradas pendientes.
- `python scripts/release.py --check` → `OK: todas coinciden en 4.0.0` y ambas secciones `[4.0.0]` presentes, exit 0. `bash -n scripts/release/npm-stage.sh` → exit 0.
- Las tres mutaciones de la revisión aplicadas en una copia temporal se detectaron en 4/4 casos. El mutante aislado de detección de pendientes falló en 2/2 casos.
- Con `gh` y `npm` simulados, la recuperación manual pasó 3/3 casos. Envió los mismos bytes del tarball publicado y rechazó un tag inválido y una release en borrador. Queda por comprobar el recorrido en GitHub Actions y la promoción con 2FA.


RED: `tests/test_ci_manual_copy.py tests/test_release_npm_step.py` falló con fix2: 7 failed, 37 passed (exit 1). AssertionError por falta de atestación, permisos del build, verificación previa al staging y documentación EN/ES. Con gh simulado, el dispatch actual llama a npm sin verificar. Los 4 mutantes nuevos de M1 fallan por assert en sus casos aislados (5/5 casos), que pasan contra el script original. El mutante de tag ya cubierto también falla. release.py --check: exit 0 · 2026-12-09.

**Evidencia GREEN fix2** · 2026-12-09

- `python -m pytest -q tests/test_ci_manual_copy.py tests/test_release_npm_step.py` → `44 passed in 35.35s`, exit 0. Las dos copias del workflow son idénticas byte a byte. El build atesta el `.tgz` antes de subirlo y la recuperación verifica el repositorio, el workflow firmante y el tag. Con `gh` y `npm` simulados, un fallo de verificación devuelve exit 1 antes de invocar npm. El recorrido en GitHub Actions queda pendiente.
- `python scripts/release.py --check` → `OK: todas coinciden en 4.0.0` y ambas secciones `[4.0.0]` presentes, exit 0. `bash -n scripts/release/npm-stage.sh` → exit 0.
- `mutant_probe2.py` → 5/5 mutantes detectados. `e404-siempre` falló en 2 casos. `every-a-some`, `next-roto`, `nombre-sin-comprobar` y el control `tag-sin-comprobar` fallaron en 1 caso cada uno.

- Decisión del orquestador (2026-12-11, kairos-memory T-23): el job `attest` descarga el artefacto de `build` y atesta el mismo `.tgz` con dos acciones fijadas por SHA, sin pasos `run` y con permisos `contents: read`, `id-token: write` y `attestations: write`. Así, el código del repositorio que ejecuta `npm pack` en `build` queda sin token OIDC. En push, `stage-npm` espera a `publish` y `attest`. `publish` sigue dependiendo de `build`.

### T-02 — README que explica el valor en el primer pantallazo (EN y ES)

- **Descripción**: rehacer el inicio de `README.md` y su espejo `README.es.md`:
  - un titular con la propuesta de valor en una frase;
  - qué problema resuelve: pasar del vibe coding a un flujo con requisitos, presupuesto, plan aprobado, revisión y evidencia;
  - la instalación en un comando por runtime;
  - la demo de T-03 incrustada, en lugar del `TODO(gif)`;
  - los enlaces a la documentación.

  Parte del borrador del informe de difusión. Cada afirmación debe ser verificable en el repo: nada de cifras de ahorro de tokens sin medir; solo las de tamaño de `docs/TOKEN-EFFICIENCY.md`, citadas como tamaño. El resto del README se conserva y solo se reordena.
- **Changelog**: El README presenta en su primer pantallazo qué hace custom-agents, cómo se instala y una demo animada del flujo.
- **Estado**: completado
- **Cerrada**: 2026-12-09
- **Tipo**: docs
- **Tiempo IA (ejec.)**: est. 1,5h · real —
- **Dependencias**: T-03 (la demo que se incrusta)
- **Archivos**: `README.md`, `README.es.md`, `tests/test_readme_claims.py`, `docs/INSTALL.md`, `docs/en/INSTALL.md` (fix1 I1, comandos de instalación EN/ES).
- **Verificación**:
  - `python -m pytest -q tests/test_readme_claims.py` → verde. Comprueba que no queda el `TODO(gif)`, que la demo incrustada existe, que cada enlace relativo del inicio resuelve y que cada cifra del inicio aparece en `docs/TOKEN-EFFICIENCY.md`.
  - `python scripts/lint_plugin.py` → 0 errores (citas de rutas y comandos válidas).

**Criterios de aceptación**
- [x] En las primeras 40 líneas hay titular, propuesta de valor, instalación en un comando y demo.
- [x] EN y ES cuentan lo mismo y están en espejo.
- [x] Las cifras de tamaño están enlazadas al método y la medición de referencia.

RED: `tests/test_readme_claims.py` falló con 8 failed, 4 passed in 1.01s (exit 1). AssertionError en ambos README por TODO(gif), demo ausente, evidencia sin explicar y comando de instalación ausente en las primeras 40 líneas. lint_plugin: 0 errores, 16 avisos · 2026-12-09.

**Evidencia GREEN** · 2026-12-09

- `python -m pytest -q tests/test_readme_claims.py` → `12 passed`, exit 0.
- `python scripts/lint_plugin.py` → `10 agentes · 0 errores · 16 avisos`, exit 0. Mismo total de avisos que en RED.
- Los comandos de Codex y OpenCode apuntan al tag de GitHub `v4.0.0`. El instalador local v4.0.0 devolvió exit 0 en modo `--dry-run` para ambos runtimes. Queda pendiente comprobar la descarga desde GitHub.


RED: `tests/test_readme_claims.py` falló con fix1: 14 failed, 10 passed (exit 1). AssertionError en ambos README por comandos distintos de INSTALL, tag fijo, falta de la vía npm genérica, ausencia de tres razones separadas y cifra de tamaño en la apertura. El test de I4 exige comandos sin versión fija · 2026-12-09.

**Evidencia GREEN fix1** · 2026-12-09

- `python -m pytest -q tests/test_readme_claims.py` → `24 passed`, exit 0. Los comandos coinciden literalmente con INSTALL EN/ES y Claude Code usa los dos comandos del marketplace.
- `python scripts/lint_plugin.py` → `10 agentes · 0 errores · 16 avisos`, exit 0. El instalador local v4.0.0 en modo `--dry-run` devolvió exit 0 para Codex y OpenCode.
- I4 usa los comandos sin versión fija de INSTALL. Codex y OpenCode resuelven la versión de npm disponible tras la aprobación en staging, por lo que el README sigue siendo válido en la siguiente release. Las cifras de caracteres están en recursos y enlazan al método.

### T-03 — Demo animada del flujo, reproducible y sin herramientas externas

- **Descripción**: un generador sin dependencias, `scripts/demo/render_terminal_svg.py`, convierte un guion de sesión en un **SVG animado de terminal** que GitHub reproduce en el README. El guion son comandos y salidas reales capturadas de una ejecución del plugin sobre una fixture de demo. El generador es determinista: la misma entrada da los mismos bytes.
  - Guion de 60 s: `/custom-agents:pm-cycle` con un objetivo pequeño → spec → evaluación con presupuesto → `/custom-agents:dev-cycle` → ledger con estados → revisión → `/custom-agents:roadmap-status`.
  - Las salidas se capturan de verdad (`scripts/demo/capture.py` sobre `scripts/demo/fixture/`). Lo que no se pueda capturar sin un modelo se marca en el guion como «ilustrativo».
  - Junto al SVG se deja el guion de grabación para un MP4 de 60 s, `docs/demo/video-script.md` (EN), para que el usuario lo grabe o se automatice con VHS si autoriza instalarlo.
  - Sin rutas absolutas, nombres de usuario ni datos personales en el SVG.
- **Changelog**: El repo incluye una demo animada del flujo, regenerable con un script, y el guion para grabar el vídeo.
- **Estado**: completado
- **Cerrada**: 2026-12-09
- **Tipo**: feature
- **Tiempo IA (ejec.)**: est. 3,0h · real —
- **Dependencias**: —
- **Archivos**: `scripts/demo/render_terminal_svg.py`, `scripts/demo/capture.py`, `scripts/demo/demo-script.json`, `scripts/demo/fixture/**`, `docs/demo/demo.svg`, `docs/demo/video-script.md`, `tests/test_demo_svg.py`
- **Verificación**:
  - `python -m pytest -q tests/test_demo_svg.py` → verde. Cubre el determinismo (dos ejecuciones dan los mismos bytes), un SVG válido (XML bien formado y animación CSS), el tamaño < 300 KB, la ausencia de rutas absolutas, usuarios, correos y tokens, y el escape de los caracteres especiales del guion.
  - `python scripts/demo/render_terminal_svg.py scripts/demo/demo-script.json -o docs/demo/demo.svg && git diff --exit-code docs/demo/demo.svg` → sin diferencias (el SVG del repo es el regenerado).

**Criterios de aceptación**
- [x] El SVG se ve animado en GitHub (CSS dentro del SVG, sin JavaScript) y dura unos 60 s. (Automático: CSS `@keyframes` de 60 s sin `<script>`, con test, y animación comprobada en Chromium. **Pendiente manual:** verlo en la página del repo tras el merge.)
- [x] Regenerarlo da los mismos bytes.
- [x] Las salidas mostradas salen de una captura real o están marcadas como ilustrativas.
- [x] El SVG pasa la comprobación de rutas absolutas, cuentas y secretos.

RED: `tests/test_demo_svg.py` falló con 7 failed in 1.29s (exit 1). AssertionError: Missing demo artifact: docs/demo/demo.svg (3) y Missing render CLI: scripts/demo/render_terminal_svg.py (4) · 2026-12-09.

**Evidencia GREEN** · 2026-12-09

- `python -m pytest -q tests/test_demo_svg.py` → `7 passed`, exit 0. Incluye la comparación byte a byte del SVG regenerado con el SVG de trabajo y la comprobación del bucle CSS de 60 s.
- `python scripts/demo/render_terminal_svg.py scripts/demo/demo-script.json -o docs/demo/demo.svg` y `git diff --exit-code -- docs/demo/demo.svg` → exit 0. Como el SVG todavía es nuevo en Git, se compararon además los SHA-256 del JSON y del SVG antes y después de recapturar y renderizar. Ambos coincidieron. SVG de 4.772 bytes, estable en checkouts que convierten finales de línea.
- La fixture devuelve `PASS: header order and CSV quoting` y `ledger-lint: 0 incoherencias · 0 avisos (tasks.md)`. Chromium local mostró dos escenas distintas con el SVG incrustado como imagen. Queda pendiente la vista desde GitHub.


RED: `tests/test_demo_svg.py` falló con fix1: 9 failed, 7 passed (exit 1). AssertionError por spec y evaluación ausentes, orden y etiquetas de escenas, estados y texto en castellano, revisión sin gap ni veredicto capturados y falta de captura y fila de roadmap-status · 2026-12-09.

**Evidencia GREEN fix1** · 2026-12-09

- `python -m pytest -q tests/test_demo_svg.py` → `16 passed`, exit 0. El selector del test de revisión busca el hallazgo en su escena. La escena de presupuesto también contiene la palabra «Verdict».
- `python scripts/demo/render_terminal_svg.py scripts/demo/demo-script.json -o docs/demo/demo.svg` → exit 0. `git diff --exit-code -- docs/demo/demo.svg` → exit 1 por el SVG actualizado frente a HEAD. Tras repetir la captura y el render, los SHA-256 del JSON y del SVG coincidieron con los del árbol de trabajo antes de regenerar. El SVG ocupa 5.005 bytes y dura 60 s.
- La fixture pasó `ledger-lint` con 0 incoherencias y 0 avisos. El dashboard devolvió «Orders CSV export» con 2/2 tareas completadas. La demo muestra seis escenas capturadas en inglés y una petición ilustrativa. Queda pendiente comprobar la vista en GitHub.
- El DOM volcado por Chromium confirmó `7/7 scenes; 0 clipped text elements; loop=true` con el SVG insertado en HTML local. Chromium agotó el tiempo de cierre después de producir el volcado.


RED: `tests/test_demo_svg.py` falló con fix2: 2 failed, 15 passed (exit 1). AssertionError porque la escena presenta una línea añadida por la captura sin etiquetarla como tal y el guion no precisa su origen · 2026-12-09.

**Evidencia GREEN fix2** · 2026-12-09

- `python -m pytest -q tests/test_demo_svg.py` → `17 passed in 4.27s`, exit 0. La captura añade `ledger-lint exit status: 0` después de que termine el linter y el guion identifica el origen de esa línea.
- `python scripts/demo/render_terminal_svg.py scripts/demo/demo-script.json -o docs/demo/demo.svg` → exit 0. `git diff --exit-code -- docs/demo/demo.svg` → exit 1 por el rótulo actualizado frente al índice. Dos capturas y dos renders dieron los mismos SHA-256 para el JSON y el SVG. El SVG ocupa 4.996 bytes. La vista en GitHub queda pendiente.

### T-04 — Vídeo de la demo automatizado con VHS (MP4 y GIF)

- **Descripción**: el usuario pidió el 2026-12-09 instalar VHS y automatizar el vídeo. Ya están instalados con winget: VHS 0.12.1, ttyd 1.7.7 y FFmpeg 9.0.2. Esta tarea añade:
  - `docs/demo/demo.tape`: guion VHS de unos 60 s que reproduce el flujo de la demo sobre la fixture de T-03, con los mismos pasos que el SVG. Usa los scripts deterministas del plugin; lo que requiere un modelo se muestra como texto marcado «illustrative».
  - `scripts/demo/record.py`: localiza `vhs`, `ttyd` y `ffmpeg` en el PATH. Si falta alguno, sale con exit 2 y un aviso con el comando de instalación. Prepara una copia temporal de la fixture, ejecuta VHS y deja `dist/demo/custom-agents-demo.mp4` y `.gif` (`dist/` está ignorado): los binarios no se versionan.
  - Una sección en `docs/demo/video-script.md` con cómo regenerarlo.
  - Sin rutas absolutas, nombres de usuario ni datos personales en lo que se graba: prompt genérico, HOME temporal y la fixture.
- **Changelog**: El vídeo de la demo se regenera con un comando a partir de un guion versionado.
- **Estado**: completado
- **Cerrada**: 2026-12-09
- **Tipo**: feature
- **Tiempo IA (ejec.)**: est. 1,5h · real —
- **Dependencias**: T-03 (fixture y guion)
- **Archivos**: `docs/demo/demo.tape`, `scripts/demo/record.py`, `docs/demo/video-script.md`, `tests/test_demo_record.py`
- **Verificación**:
  - `python -m pytest -q tests/test_demo_record.py` → verde. Sin red y sin VHS real: un `vhs` falso en el PATH comprueba la orquestación, el exit 2 si falta una herramienta, las rutas de salida en `dist/demo/` y que el tape no contiene rutas absolutas ni datos personales.
  - `python scripts/demo/record.py` (con las herramientas en el PATH) → exit 0 y `dist/demo/custom-agents-demo.mp4` > 100 KB y < 20 MB. Lo ejecuta el orquestador, porque necesita VHS real.

**Criterios de aceptación**
- [x] El MP4 y el GIF se generan con un solo comando a partir del tape versionado. (`python scripts/demo/record.py`: MP4 de 243.663 B y GIF de 258.751 B, 59,28 s; grabación real del orquestador, 2026-12-09)
- [x] Sin una de las herramientas, exit 2 con un aviso accionable; nunca un vídeo parcial.
- [x] Ningún dato personal ni ruta absoluta aparece en lo grabado. (El orquestador revisó tres fotogramas; grep de usuario, empresa, `Users/`, OneDrive y `daycry` sobre los binarios: 0 coincidencias; revisión del intento 3)
- [x] Los binarios no entran en Git.

RED: `tests/test_demo_record.py` falló con 11 failed in 0.64s (exit 1). AssertionError por scripts/demo/record.py ausente (9) y docs/demo/demo.tape ausente (2) · 2026-12-09.

**Evidencia GREEN** · 2026-12-09

- `python -m pytest -q tests/test_demo_record.py` → `11 passed in 7.92s`, exit 0. Con VHS simulado se verifican ambas salidas, el reemplazo por renombrado, el exit 2 si falta cada herramienta y la conservación de una grabación previa si falla la nueva.
- `python -m pytest -q tests/test_demo_record.py tests/test_demo_svg.py` → `27 passed`, exit 0. `vhs validate docs/demo/demo.tape` aceptó el guion. Los comandos ejecutados con Git Bash sobre una copia de la fixture reprodujeron las siete escenas y coincidieron con el guion del SVG.
- `git check-ignore -v` confirmó que `dist/` cubre ambas salidas. Se comprobó también que un fallo al reemplazar el MP4 restaura el GIF anterior.
- La grabación real y la inspección de la imagen, la duración y el tamaño de los binarios quedan pendientes del orquestador.


RED: `tests/test_demo_record.py` falló con fix2: 2 failed, 11 passed (exit 1). AssertionError porque VHS simulado recibe HOME y USERPROFILE sustituidos y el bloque oculto del tape no asigna HOME al shell grabado · 2026-12-09.

**Evidencia GREEN fix2** · 2026-12-09

- `python -m pytest -q tests/test_demo_record.py` → `13 passed in 8.86s`, exit 0. VHS simulado heredó `HOME` y `USERPROFILE` del proceso invocador. Git Bash ejecutó el bloque oculto con el HOME temporal y el prompt neutro, seguido de las siete escenas en una copia de la fixture. La grabación real y la inspección de los binarios quedan pendientes del orquestador.
- `python -m pytest -q tests/test_demo_record.py tests/test_demo_svg.py` → `31 passed in 11.74s`, exit 0. La espera inicial admite `bash-5.3$` y el prompt heredado `> `. Las ocho esperas posteriores coinciden con la salida de sus respectivos comandos ejecutados en Git Bash sobre una copia de la fixture.


RED: `tests/test_demo_record.py::test_tape_startup_wait_accepts_bash_before_prompt_setup` falló con AssertionError: el patron de arranque exigia > antes de aplicar PS1 y no aceptaba bash-5.3$ (1 failed) · 2026-12-09.

RED: `tests/test_demo_record.py::test_windows_stages_ttyd_next_to_git_bash_before_system_bash` → `1 failed`, exit 1. La aserción detectó que `ttyd.exe` seguía fuera del directorio temporal de Git Bash · 2026-12-09.

RED: `tests/test_demo_record.py::test_tape_limits_framerate_to_preserve_scene_duration` → `1 failed`, exit 1. El tape usaba la cadencia predeterminada de 50 fps de VHS y `ffprobe` midió 28,64 s para los 60 s del guion · 2026-12-09.

**Evidencia GREEN fix2 · grabación real** · 2026-12-09

- VHS mostró `bash: : command not found`. Una sonda en la sesión grabada confirmó `OSTYPE=linux-gnu` y la ausencia de `DEMO_PYTHON` y `DEMO_HOME`. Al colocar `ttyd.exe` junto a Git Bash en la fixture temporal, la sonda devolvió `OSTYPE=msys`, recibió ambas variables y ejecutó `check_csv.py` con exit 0 desde el intérprete cuya ruta contenía espacios. [Orden de búsqueda de CreateProcessW](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-createprocessw)
- `python -m pytest -q tests/test_demo_record.py tests/test_demo_svg.py` → `33 passed`, exit 0. Las dos regresiones cubren la selección de Git Bash y la cadencia de captura. El tape usa 16 fps para conservar la duración de las escenas. [Captura de fotogramas de VHS](https://github.com/charmbracelet/vhs/blob/v0.12.1/vhs.go#L605-L656)
- `python scripts/demo/record.py` con las herramientas proporcionadas → exit 0. `ffprobe` confirmó 59,28 s y 1280 × 720 en los dos archivos. El MP4 ocupa 243 663 bytes y el GIF 258 751 bytes. Se revisó un fotograma de cada una de las siete escenas y los metadatos de ambas salidas. Se vio `ledger-lint exit status: 0` y `2/2 tasks complete`, sin rutas del usuario ni datos personales. PNG para el orquestador en `frames/` a 0,00 s, 29,64 s y 59,18 s.

## Revisión de dos lentes — intento 1: Fase 1 (T-01, T-02, T-03) — npm, README y demo (T-01, T-02, T-03)

Lentes: A+B y C (Opus, contexto fresco, en dos agentes) sobre `92be924..80d7638`, sin `docs/roadmap`. Implementó Codex.

- **La Lente C no encuentra defectos:**
  - `NPM_TOKEN` solo va en el `env` del paso y no se imprime;
  - los permisos son mínimos (`contents: read` y `id-token: write` solo en `stage-npm`);
  - npm 11.21.3 va fijado y con `--ignore-scripts`;
  - las acciones van fijadas por SHA, `setup-node` incluida (comprobado con `ls-remote`);
  - el tarball es el de la release: se comprueban la versión frente al tag y la integridad;
  - no hay `${{ }}` en los scripts;
  - no hay datos personales.
- **Diseño de T-01 verificado por el orquestador** en la documentación oficial de npm: el paquete declara `contentPolicy: dual-use`, así que publicar exige 2FA. CI usa staging (`npm stage publish`, npm ≥ 11.15) y el mantenedor aprueba.
- **Lentes A+B:** 40 tests en verde, el SVG regenerado es idéntico y el espejo EN/ES es correcto. Pero la demo y el inicio del README cumplen el objetivo de difusión solo a medias.

Resultado: 0 Critical, 4 Important y 3 Minor. T-01, T-02 y T-03 vuelven a `en-progreso` para el fix1, que corrige también los Minor.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| I1 | Important | Los comandos de instalación del README no son los de `docs/INSTALL.md`. Claude Code no se instala con un solo comando: la fila exige descargar y extraer el zip, y `--plugin-dir` solo dura la sesión. Además, `npx github:…#v4.0.0` no está documentado en INSTALL. Lo documentado es `/plugin marketplace add daycry/custom-agents` + `/plugin install custom-agents@daycry` (INSTALL.md:162-163) y `npx @daycry/custom-agents install` (:51-56) | T-02 | corregido en fix1 (`269d1ae`/`2c70333`; verificado en el intento 2) | `README.md:11-15`, `README.es.md:11-15` |
| I2 | Important | La demo no tiene escena de revisión, aunque el guion de T-03 la exige y el `<desc>`, el texto alternativo y el README la anuncian. Hoy la revisión solo aparece como una línea de estado `en-revision` | T-03 | corregido en fix1 (`269d1ae`/`2c70333`; verificado en el intento 2) | `scripts/demo/demo-script.json:5-68`, `scripts/demo/render_terminal_svg.py:64`, `README.md:19` |
| I3 | Important | La demo no enseña con salida real el valor que promete el titular. Spec, presupuesto y plan son escenas ilustrativas. Lo capturado es un `PASS` de un script de la fixture y texto en castellano («0 incoherencias», «completadas») en una demo en inglés. La línea 18.136→3.034 caracteres del primer pantallazo no le dice nada a quien llega. Propuesta de la revisión: fixture con `spec.md` y `evaluation.md` reales de la plantilla, mostrando la tabla h/€/tokens y el veredicto go; una sección de revisión con gaps y veredicto en su ledger; `/roadmap-status` capturado con `build_dashboard.py`; y sustituir la línea de tamaño por tres «por qué» (estimar antes de programar, aprobar el plan, evidencia en el ledger) | T-03, T-02 | corregido en fix1 (`269d1ae`/`2c70333`; verificado en el intento 2) | `scripts/demo/demo-script.json:5-30,52,68`, `README.md:25`, `README.es.md:25` |
| I4 | Important | El tag de instalación del README queda fijado en v4.0.0: `release.py` no lo actualiza y ningún test lo vigila, así que tras la 4.1.0 el README seguiría instalando v4.0.0 | T-02 | corregido en fix1 (`269d1ae`/`2c70333`; verificado en el intento 2) | `README.md:12-13`, `scripts/release.py`, `tests/test_readme_claims.py` |
| M1 | Minor | Los tests de T-01 comprueban texto y no comportamiento: un mutante con tres ramas rotas (integridad siempre `undefined`, E404 nunca tolerado, staging nunca detectado) pasa los 8 | T-01 | corregido en fix1 (`269d1ae`/`2c70333`; verificado en el intento 2) | `tests/test_release_npm_step.py:70-89` |
| M2 | Minor | `npm stage list` ignora `status` y se queda con el primer elemento de la versión: una entrada rechazada con los mismos bytes daría «pendiente de aprobación» con exit 0 | T-01 | corregido en fix1 (`269d1ae`/`2c70333`; verificado en el intento 2) | `.github/workflows/release.yml:171` |
| M3 | Minor | Una release que se saltó npm (sin el secret) no se puede pasar a staging después sin reconstruirla: con `retention-days: 1`, relanzar reempaqueta con node «22» flotante y sobrescribe el asset. INSTALL no cubre el caso | T-01 | corregido en fix1 (`269d1ae`/`2c70333`; verificado en el intento 2) | `.github/workflows/release.yml:82`, `docs/INSTALL.md` |

**Veredicto del plugin**: gaps (T-01, T-02, T-03)


## Revisión de dos lentes — intento 2: Fase 1 (T-01, T-02, T-03) — npm, README y demo, fix1 (T-01, T-02, T-03)

Lentes: A+B+C (Opus, contexto fresco, en un solo agente) sobre el fix1 (`5bc67a0..2c70333`; RED `269d1ae`, GREEN `2c70333`, de Codex), con la tabla del intento 1 traspasada.
- **Los 7 gaps del intento 1 están corregidos.** El mutante de la revisión muere en sus tres ramas originales y también en la de status ignorado.
- **No hay regresiones.**
- **La Lente C no encuentra más defectos en la vía nueva de recuperación:**
  - permisos mínimos;
  - `inputs.tag` llega por `env` y se valida con una regex;
  - el dispatch solo corre desde la rama por defecto;
  - `persist-credentials: false`.
- **Valoración de difusión:** el titular, los tres «por qué» y la demo spec → presupuesto → plan → revisión con gap → roadmap se entienden en 30 s.

Resultado: 0 Critical, 1 Important (rebatido con evidencia, ver abajo) y 3 Minor. T-01 y T-03 vuelven a `en-progreso` para el fix2 de los Minor.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| I1 | Important | `npx @daycry/custom-agents install …`, en el primer pantallazo, instala hoy la 1.20.1 (`dist-tags.latest = 1.20.1`), y la v4.0.0 no tiene `.tgz` entre sus assets, así que la recuperación no puede subirla a npm | T-02 | descartado (rebatido): los comandos del README son correctos y no fijan versión a propósito (I4 del intento 1, con test). Lo desfasado es el registro, no el código. Queda como **condición previa a difundir** (ver la nota de lanzamiento de este ledger): no se publica en HN ni en Reddit hasta que `npm view @daycry/custom-agents version` dé ≥ 4.x. Eso llega con la siguiente release (este workflow la deja en staging) y la aprobación del mantenedor con 2FA. | `README.md:17-20`, `README.es.md:17-20` |
| M1 | Minor | Hay cuatro ramas de `npm-stage.sh` sin test; sobreviven los mutantes E404-siempre (un E403 o ETIMEDOUT se trataría como «no existe»), `every`→`some`, prerelease→`latest` y la comprobación de nombre eliminada | T-01 | corregido en fix2 (`793e773`/`5380883`; verificado en el intento 3) | `scripts/release/npm-stage.sh:21,45,55,68`, `tests/test_release_npm_step.py:131-147` |
| M2 | Minor | La línea «ledger-lint: checks passed (exit 0)» la escribe `capture.py`, no ledger-lint, y aparece en una escena marcada como capturada | T-03 | corregido en fix2 (`793e773`/`5380883`; verificado en el intento 3) | `scripts/demo/capture.py:84`, `docs/demo/video-script.md:28` |
| M3 | Minor | En la recuperación manual, el tarball sale de un asset de la release, que se puede modificar después de publicarla; solo se comprueban el nombre y la versión (CWE-345). Lo mitiga la aprobación con 2FA | T-01 | corregido en fix2 (`793e773`/`5380883`; verificado en el intento 3) | `.github/workflows/release.yml:146-158`, `scripts/release/npm-stage.sh:16-29` |

**Veredicto del plugin**: gaps (T-01, T-03)

## Revisión de dos lentes — intento 3: Fase 1 (T-01 a T-04) — npm, README, demo y vídeo, fix2 (T-01, T-02, T-03, T-04)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01","T-02","T-03","T-04"],"hallazgos":[],"id":"R3:T-01,T-02,T-03,T-04","intento":3,"lentes":{"A":"sin-hallazgos","B":"sin-hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-01":"limpia","T-02":"limpia","T-03":"limpia","T-04":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"secret NPM_TOKEN, permisos de CI, atestacion y grabacion del shell (privacidad)"},"D":{"marcada":false,"motivo":"sin rutas ni patrones de rendimiento; coste del render cubierto por tests"},"rango":"d63b239..5380883"},"version":1}
```

Selección (`review-lens-select`, `d63b239..5380883`): C marcada · D no marcada.
Lentes: A sin hallazgos · B sin hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 0 Minor. Por tarea: T-01 limpia, T-02 limpia, T-03 limpia, T-04 limpia.
<!-- fin del registro de revisión -->

Lentes: A+B+C (Opus, contexto fresco, en un solo agente) sobre `d63b239..5380883`.
- **Alcance:** el fix2 de T-01 y T-03 (RED `793e773`, GREEN `5380883`, de Codex) y la primera revisión de T-04 (RED `538940f`, GREEN `b199126` y `5380883`).
- **Corregidos y verificados:**
  - M1: 5 de 5 mutantes de `npm-stage.sh` mueren.
  - M2: la demo dice `ledger-lint exit status: 0`, y el guion aclara que esa línea la añade la captura.
  - M3: el build atesta el `.tgz` y la recuperación lo verifica con `gh attestation verify --signer-workflow … --source-ref refs/tags/$RELEASE_TAG` antes del staging, con fallo cerrado.
  - M4: VHS hereda el perfil real y el shell grabado queda aislado (`DEMO_HOME`, PS1, Git Bash sin ficheros de inicio y sin `PROMPT_COMMAND`).
- **T-04 cumple sus cuatro criterios.** La grabación real del orquestador da un MP4 de 59,28 s y 243.663 B y un GIF de 258.751 B; los tres fotogramas revisados no contienen ningún dato personal.
- **Lente C:**
  - permisos `attestations: write` solo en el build;
  - `attest-build-provenance` fijada al SHA de v3.2.0;
  - sin `${{ }}` en los `run`, e `inputs.tag` validado con una regex;
  - `record.py` solo ejecuta `vhs`, `ttyd` y Git Bash sobre una copia temporal.
- **I1 no se reabre:** sigue siendo la condición de lanzamiento.
- **Verificación:** 101 pruebas en verde.

Resultado: 0 Critical, 0 Important y 0 Minor. **La iniciativa cierra.** Queda manual, tras el merge, ver el SVG animado en la página de GitHub y el recorrido real en Actions (atestación, `gh attestation verify` y staging de npm).
