---
tasks: guardrail-rama-del-worktree
descripcion: >
  La guardia del implementer (`guardrail-check.py`, regla ramaPrincipal) decide la rama de un Write/Edit con la
  carpeta del proyecto, no con el repositorio que contiene el fichero. Con la disciplina `worktree`, un implementer
  que escribe en un worktree en rama de trabajo queda bloqueado si el checkout principal está en `master`, y uno que
  escribe en un repositorio ajeno en `main` pasa si el principal está en una rama. Lo destapó la Fase 4 de
  memoria-visible el 2026-12-14: el implementer tuvo que escribir con heredocs de Bash.
estado: en-progreso      # borrador | en-progreso | completado | cancelado
creado: 2026-12-14
actualizado: 2026-12-14
flujo: rapido             # vía rápida de /dev-cycle: sin spec/evaluación/plan; conserva verificación + revisión de dos lentes
changelog: Fixed
verificacion: obligatoria # cada `### T-XX` lleva `- **Verificación**:`; ledger-lint lo exige
test-plan: n/a (sin UI)   # hook PreToolUse con tests unitarios y de CLI
---

# Checklist de Tareas — guardrail-rama-del-worktree (vía rápida)

| | |
|---|---|
| **Estado** | en-progreso |
| **Fecha** | 2026-12-14 |
| **Plan** | n/a — **vía rápida** (sin spec, evaluación ni plan; ledger ligero, verificación y revisión de dos lentes) |

> **⚠️ Ledger canónico de progreso.** Este fichero es la **fuente única de verdad** del avance del cambio.

> **Autorización.** Objetivo permanente del usuario: «implementa todo el roadmap, toma las mejores decisiones para que sea un software de producción, robusto, con buen rendimiento y código limpio». Desde el 2026-12-14 implementa Claude (Codex suspendido para implementar), revisa Claude Opus 5.5. Rama `fix/guardrail-worktree-branch` desde `master` (`e308726`, v4.1.0).

## Fase 1 — rama del repositorio que contiene el fichero

**Estado**: en-progreso · **Estimado**: 1,5h IA · **Real**: — · **Lentes**: A + B + **C** (guardia de seguridad)

### T-01 — La regla ramaPrincipal juzga la rama del repositorio de cada fichero escrito

- **Descripción**: en `decide`, para Write/Edit/MultiEdit/NotebookEdit con `ramaPrincipal`, cada ruta absoluta fuera del proyecto se juzga con la rama del repositorio git que la contiene (el directorio con `.git` más cercano, fichero o carpeta, sin exigir que el fichero exista). Una ruta dentro del proyecto, una relativa o una que no está en ningún repositorio siguen con la rama del proyecto, como hasta ahora. El ledger (`tasks.md`) sigue permitido en la rama principal de cualquier repositorio.
- **Changelog**: La guardia del implementer decide la rama por el repositorio del fichero escrito: un worktree en rama de trabajo ya no se bloquea porque el checkout principal esté en `master`, y un repositorio ajeno en `main` ya no pasa.
- **Estado**: en-progreso
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 1,5h · real —
- **Dependencias**: —
- **Archivos**: `agent-kits/shared/guardrail-check.py`, `agent-kits/shared/test_guardrail_rama_del_repositorio_del_fichero.py`, `CHANGELOG.md`, `CHANGELOG.es.md`
- **Verificación**:
  - `python -m pytest -q -n 2 agent-kits/shared/test_guardrail_rama_del_repositorio_del_fichero.py agent-kits/shared/test_guardrail_check.py` → verde.
  - `python -m pytest -q -n 2 agent-kits/shared/ -k guardrail` → verde.

**Criterios de aceptación**

- [ ] Un Write a un fichero de un worktree en `feature/x` pasa aunque la carpeta del proyecto esté en `master`.
- [ ] Un Write a un fichero de otro repositorio en `main` se deniega aunque la carpeta del proyecto esté en una rama de trabajo.
- [ ] Un Write dentro del proyecto o con ruta relativa sigue decidiéndose con la rama del proyecto (sin regresión de los tests existentes).
- [ ] Una ruta absoluta fuera de cualquier repositorio sigue la rama del proyecto.
- [ ] El `tasks.md` de otro repositorio en `main` sigue permitido.
