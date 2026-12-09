---
tasks: difusion-v4
descripcion: >
  Visibilidad de custom-agents tras la v4.0.0. El paquete npm sigue en 1.20.1 porque `release.yml` solo publica
  en GitHub. El README tiene un TODO del GIF del quickstart y no explica el valor en el primer pantallazo.
  Tampoco hay ninguna demo. Origen: análisis de difusión revisado por Codex el 2026-12-09 (informe en el
  scratchpad de la sesión) y decisiones del usuario del mismo día («Añadir npm a release.yml»; «mejorar el
  readme para hacerlo más viral, la creación de un video»). La descripción, los 20 topics y Discussions ya se
  aplicaron en GitHub con OK del usuario.
estado: en-progreso       # borrador | en-progreso | completado | cancelado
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
| **Estado** | en-progreso |
| **Fecha** | 2026-12-09 |
| **Plan** | n/a — **vía rápida** (sin spec, evaluación ni plan; ledger ligero, verificación y revisión de dos lentes) |

> **⚠️ Ledger canónico de progreso.** Este fichero es la **fuente única de verdad** del avance del cambio.

> **Autorización.** El usuario decidió el 2026-12-09 añadir la publicación npm a `release.yml` y mejorar el README y la demo para la difusión. Implementa Codex gpt-6.2-sol (esfuerzo high, sin sandbox, en la carpeta del repo), comitea Claude y revisa Claude Opus 5.5 (regla permanente del usuario). Nada se publica fuera del repo sin un OK aparte: ni npm, ni redes, ni directorios.

## Fase 1 — distribución, README y demo

**Estado**: en-progreso · **Estimado**: 5,5h IA · **Real**: — · **Lentes**: A + B (+ C en T-01: secretos de CI)

### T-01 — `release.yml` prepara también la publicación en npm

- **Descripción**: añadir a `release.yml.MANUAL-COPY` y a `.github/workflows/release.yml`, que deben quedar idénticos, un paso que envíe a staging de npm el mismo paquete de la release.
  - Se envía el `.tgz` del tag con `npm stage publish --access public --provenance`, autenticando con el secret `NPM_TOKEN` y con `id-token: write` para la procedencia. La [política de npm](https://docs.npmjs.com/policies/dual-use/) exige aprobación con 2FA para la promoción de este paquete declarado `dual-use`.
  - Antes de publicar, el paso comprueba que la versión de `package.json` coincide con el tag. Si esa versión ya existe en el registro, no se sobrescribe: se verifica su integridad y el paso termina sin error.
  - Sin `NPM_TOKEN`, avisa y salta la publicación sin romper la release de GitHub.
  - `docs/INSTALL.md` y su espejo EN explican la automatización y conservan el procedimiento manual como respaldo.
- **Changelog**: Cada release adjunta el tarball npm y envía el mismo artefacto a staging con procedencia verificable para su aprobación con 2FA.
- **Estado**: en-revision
- **Tipo**: ci
- **Tiempo IA (ejec.)**: est. 1,0h · real —
- **Dependencias**: —
- **Archivos**: `release.yml.MANUAL-COPY`, `.github/workflows/release.yml`, `docs/INSTALL.md`, `docs/en/INSTALL.md`, `tests/test_ci_manual_copy.py`, `tests/test_release_npm_step.py`, `CHANGELOG.md`, `CHANGELOG.es.md`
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

### T-02 — README que explica el valor en el primer pantallazo (EN y ES)

- **Descripción**: rehacer el inicio de `README.md` y su espejo `README.es.md`:
  - un titular con la propuesta de valor en una frase;
  - qué problema resuelve: pasar del vibe coding a un flujo con requisitos, presupuesto, plan aprobado, revisión y evidencia;
  - la instalación en un comando por runtime;
  - la demo de T-03 incrustada, en lugar del `TODO(gif)`;
  - los enlaces a la documentación.

  Parte del borrador del informe de difusión. Cada afirmación debe ser verificable en el repo: nada de cifras de ahorro de tokens sin medir; solo las de tamaño de `docs/TOKEN-EFFICIENCY.md`, citadas como tamaño. El resto del README se conserva y solo se reordena.
- **Changelog**: El README presenta en su primer pantallazo qué hace custom-agents, cómo se instala y una demo animada del flujo.
- **Estado**: en-revision
- **Tipo**: docs
- **Tiempo IA (ejec.)**: est. 1,5h · real —
- **Dependencias**: T-03 (la demo que se incrusta)
- **Archivos**: `README.md`, `README.es.md`, `tests/test_readme_claims.py`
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

### T-03 — Demo animada del flujo, reproducible y sin herramientas externas

- **Descripción**: un generador sin dependencias, `scripts/demo/render_terminal_svg.py`, convierte un guion de sesión en un **SVG animado de terminal** que GitHub reproduce en el README. El guion son comandos y salidas reales capturadas de una ejecución del plugin sobre una fixture de demo. El generador es determinista: la misma entrada da los mismos bytes.
  - Guion de 60 s: `/custom-agents:pm-cycle` con un objetivo pequeño → spec → evaluación con presupuesto → `/custom-agents:dev-cycle` → ledger con estados → revisión → `/custom-agents:roadmap-status`.
  - Las salidas se capturan de verdad (`scripts/demo/capture.py` sobre `scripts/demo/fixture/`). Lo que no se pueda capturar sin un modelo se marca en el guion como «ilustrativo».
  - Junto al SVG se deja el guion de grabación para un MP4 de 60 s, `docs/demo/video-script.md` (EN), para que el usuario lo grabe o se automatice con VHS si autoriza instalarlo.
  - Sin rutas absolutas, nombres de usuario ni datos personales en el SVG.
- **Changelog**: El repo incluye una demo animada del flujo, regenerable con un script, y el guion para grabar el vídeo.
- **Estado**: en-revision
- **Tipo**: feature
- **Tiempo IA (ejec.)**: est. 3,0h · real —
- **Dependencias**: —
- **Archivos**: `scripts/demo/render_terminal_svg.py`, `scripts/demo/capture.py`, `scripts/demo/demo-script.json`, `scripts/demo/fixture/**`, `docs/demo/demo.svg`, `docs/demo/video-script.md`, `tests/test_demo_svg.py`
- **Verificación**:
  - `python -m pytest -q tests/test_demo_svg.py` → verde. Cubre el determinismo (dos ejecuciones dan los mismos bytes), un SVG válido (XML bien formado y animación CSS), el tamaño < 300 KB, la ausencia de rutas absolutas, usuarios, correos y tokens, y el escape de los caracteres especiales del guion.
  - `python scripts/demo/render_terminal_svg.py scripts/demo/demo-script.json -o docs/demo/demo.svg && git diff --exit-code docs/demo/demo.svg` → sin diferencias (el SVG del repo es el regenerado).

**Criterios de aceptación**
- [ ] El SVG se ve animado en GitHub (CSS dentro del SVG, sin JavaScript) y dura unos 60 s.
- [x] Regenerarlo da los mismos bytes.
- [x] Las salidas mostradas salen de una captura real o están marcadas como ilustrativas.
- [x] El SVG pasa la comprobación de rutas absolutas, cuentas y secretos.

RED: `tests/test_demo_svg.py` falló con 7 failed in 1.29s (exit 1). AssertionError: Missing demo artifact: docs/demo/demo.svg (3) y Missing render CLI: scripts/demo/render_terminal_svg.py (4) · 2026-12-09.

**Evidencia GREEN** · 2026-12-09

- `python -m pytest -q tests/test_demo_svg.py` → `7 passed`, exit 0. Incluye la comparación byte a byte del SVG regenerado con el SVG de trabajo y la comprobación del bucle CSS de 60 s.
- `python scripts/demo/render_terminal_svg.py scripts/demo/demo-script.json -o docs/demo/demo.svg` y `git diff --exit-code -- docs/demo/demo.svg` → exit 0. Como el SVG todavía es nuevo en Git, se compararon además los SHA-256 del JSON y del SVG antes y después de recapturar y renderizar. Ambos coincidieron. SVG de 4.772 bytes, estable en checkouts que convierten finales de línea.
- La fixture devuelve `PASS: header order and CSV quoting` y `ledger-lint: 0 incoherencias · 0 avisos (tasks.md)`. Chromium local mostró dos escenas distintas con el SVG incrustado como imagen. Queda pendiente la vista desde GitHub.

### T-04 — Vídeo de la demo automatizado con VHS (MP4 y GIF)

- **Descripción**: el usuario pidió el 2026-12-09 instalar VHS y automatizar el vídeo. Ya están instalados con winget: VHS 0.12.1, ttyd 1.7.7 y FFmpeg 9.0.2. Esta tarea añade:
  - `docs/demo/demo.tape`: guion VHS de unos 60 s que reproduce el flujo de la demo sobre la fixture de T-03, con los mismos pasos que el SVG. Usa los scripts deterministas del plugin; lo que requiere un modelo se muestra como texto marcado «illustrative».
  - `scripts/demo/record.py`: localiza `vhs`, `ttyd` y `ffmpeg` en el PATH. Si falta alguno, sale con exit 2 y un aviso con el comando de instalación. Prepara una copia temporal de la fixture, ejecuta VHS y deja `dist/demo/custom-agents-demo.mp4` y `.gif` (`dist/` está ignorado): los binarios no se versionan.
  - Una sección en `docs/demo/video-script.md` con cómo regenerarlo.
  - Sin rutas absolutas, nombres de usuario ni datos personales en lo que se graba: prompt genérico, HOME temporal y la fixture.
- **Changelog**: El vídeo de la demo se regenera con un comando a partir de un guion versionado.
- **Estado**: borrador
- **Tipo**: feature
- **Tiempo IA (ejec.)**: est. 1,5h · real —
- **Dependencias**: T-03 (fixture y guion)
- **Archivos**: `docs/demo/demo.tape`, `scripts/demo/record.py`, `docs/demo/video-script.md`, `tests/test_demo_record.py`
- **Verificación**:
  - `python -m pytest -q tests/test_demo_record.py` → verde. Sin red y sin VHS real: un `vhs` falso en el PATH comprueba la orquestación, el exit 2 si falta una herramienta, las rutas de salida en `dist/demo/` y que el tape no contiene rutas absolutas ni datos personales.
  - `python scripts/demo/record.py` (con las herramientas en el PATH) → exit 0 y `dist/demo/custom-agents-demo.mp4` > 100 KB y < 20 MB. Lo ejecuta el orquestador, porque necesita VHS real.

**Criterios de aceptación**
- [ ] El MP4 y el GIF se generan con un solo comando a partir del tape versionado.
- [ ] Sin una de las herramientas, exit 2 con un aviso accionable; nunca un vídeo parcial.
- [ ] Ningún dato personal ni ruta absoluta aparece en lo grabado.
- [ ] Los binarios no entran en Git.

## Revisión de dos lentes — intento 1: Fase 1 (T-01, T-02, T-03) — npm, README y demo (T-01, T-02, T-03)

Pendiente de revisión; sin veredicto.
