---
retro: agrupada-2026-12-07
fecha: 2026-12-07
origen: plugin-audit-2 T-36
---

# Retro agrupada — iniciativas `completado` sin retro desde el 2026-10-31

**Decisión del usuario (2026-12-07): «Retro agrupada».** Una sola retro para las 7 iniciativas `completado` sin retro desde el 2026-10-31, con los datos reales que existan, y fila en [CALIBRATION.md](CALIBRATION.md) solo donde haya medida. Las que no tienen datos quedan anotadas como **no calibrables**. **Causas derivadas del ledger; sin entrevista (objetivo del usuario, 2026-12-07).** Fuentes: el `tasks.md` de cada carpeta, sus `testing/`, los commits y los merges de los PR.

Se añade una octava, `2026-10-27-opencode-reader-fixes`, que plugin-audit-2 T-36 listaba como estado rancio: es la misma situación (ledger `completado` y entregado sin retro).

Cada carpeta lleva un `retro.md` mínimo que remite aquí (lo exige `retro-gate.py`) y una fila en CALIBRATION con la celda `tokens/hora` marcada `**(estimado)**`. Esa marca la excluye de la mediana (`usage-meter.py`, `_ratio_calibrado`). **Ninguna de las 8 calibra.** El ratio vigente no cambia.

## Est vs real

Ninguna pidió presupuesto (`evaluation.md` ausente o `evaluacion: no-aplica`) y ninguna tiene bloques `generacion:` ni horas reales en el ledger. Todas las desviaciones son **no calculables**. No se reconstruyen cifras.

| Iniciativa | Entrega | Tareas | Intentos de revisión | Gaps de revisión (filas del ledger) | Horas / tokens | Calibra |
|---|---|---|---|---|---|---|
| `2026-11-03-second-brain-foundation` | PR #27, v3.1.0 | 3 | 3 | Important A2, A4, B1, B2, D1 y D2 corregidos; A1 rebatido | No medidos | No |
| `2026-11-04-token-efficiency` | PR #28, v3.2.0 | 5 (T-05 añadida por el usuario) | 3 + 3 (ampliación T-05) | B-1 y B-2 Important (JSON profundo, recibo Unicode y límite CRLF) | No medidos | No |
| `2026-11-04-user-handbooks` | PR #28, v3.2.0 | 3 | 2 | B1 y B2 Important (afirmaciones sobre CLI y skill) | No medidos | No |
| `2026-11-05-npm-payload` | PR #29, v3.2.1 | 2 | 1 | Ninguno | No medidos | No |
| `2026-11-05-audit-remediation` | PR #30, v3.2.2 | 10 | 3 + 4 continuaciones explícitas (7) | 1 Critical, 14 Important y 2 Minor en sus tablas | No medidos | No |
| `2026-11-06-external-session-discovery` | PR #30, v3.2.2 | 4 | 2 | Ninguno; el contraste final de contratos halló un caso válido descartado (RED y fix) | No medidos | No |
| `2026-11-06-nemesis-remediation` | PR #30, v3.2.2 | 5 | 3 | 3 Important de las lentes y 2 del contraste con Claude CLI | No medidos | No |
| `2026-10-27-opencode-reader-fixes` | v2.1.0 | 1 | Autorrevisión secuencial, sin revisión independiente | 1 gap propio corregido (flag `enabled` inválido) | No medidos | No |

## Causas derivadas

1. **Por qué no hay retro: el cierre no la exigía.** Las 8 se cerraron con el ledger `completado` y el PR mergeado, en ciclos que no pasaron por la puerta de la Fase 6. `retro-gate.py --sync` (plugin-audit-2 T-42) ya ata el cierre a la retro, así que el patrón no debería repetirse.
2. **Por qué no hay medida.** Ningún ledger tiene marcadores de `usage-meter` ni bloques `generacion:`. El de `session-visibility`, de la misma época, lo dice explícitamente: «no medidos». Con eso no hay ratio que calibrar.
3. **Dónde se fue el trabajo (cualitativo).** Igual que en las retros con medida: en la revisión y la corrección, no en escribir. Las 7 suman 24 intentos de revisión de dos lentes, contando las 4 continuaciones explícitas de audit-remediation (media ≈ 3,4), y 6 de ellas necesitaron 2 o más (por gaps Important, por una ampliación del alcance o por un caso hallado en el contraste final).
4. **Gaps recurrentes.**
   - Límites de tamaño y de plataforma: Unicode, CRLF en Windows y JSON profundo (token-efficiency).
   - Concurrencia y carreras bajo cerrojo (second-brain-foundation y audit-remediation).
   - Afirmaciones de documentación sin contrastar con la fuente (user-handbooks y nemesis-remediation).
5. **La CI de publicación caza lo que la suite local no ve.** Entradas de catálogo ausentes (second-brain-foundation) y modos de consola no registrados (nemesis-remediation).

## Aprendizajes

- Sin medida no hay calibración: una iniciativa que no abre ventanas de `usage-meter` desde el inicio no puede aportar muestra, por bien que se cierre.
- Cerrar con PR mergeado no es cerrar la iniciativa: la retro y su fila son parte del cierre (lo impone ya `retro-gate.py --sync`).
- En correcciones con documentación de terceros (CLI, skills, proveedores), un test que fije la afirmación contra la fuente evita una ronda de revisión.

## Ajuste sugerido

Abrir `usage-meter` por tarea desde la primera tarea en todo ciclo, aunque sea una corrección. Presupuestar al menos 2 intentos de revisión en cuanto el diff toca cerrojos, límites de tamaño o fin de línea de Windows.

## Fuera de esta retro

- Las 25 iniciativas anteriores al 2026-10-31 que `roadmap-sync --check` da con la retro abierta (24 sin `retro.md` y `project-extensions`, con retro pero sin fila): fuera de alcance (plugin-audit-2 T-36).
- `2026-10-31-control-center`, `2026-10-31-go-stack`, `2026-10-31-handbook-readability` y `2026-10-31-memory-integrations`: ya tenían `retro.md` y fila, con la puerta abierta. No se tocan.
- `2026-11-02-kwipu-metadata`, `2026-11-02-session-visibility` y `2026-11-03-knowledge-verification` tienen retro propia en su carpeta.

## Journal

`journal.py candidatas --iniciativa <slug>` sale vacío para las 8 y no hay entradas del journal atribuidas a ellas.

## Conocimiento

Estado: sin cambios. El aprendizaje de proceso (retro y medida como parte del cierre) ya está impuesto por `retro-gate.py --sync` y `usage-meter`. No cruza el umbral de `knowledge-write.md` como doctrina nueva.
