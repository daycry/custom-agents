---
retro: ci-sin-identidad-git
fecha: 2026-12-08
---

# Retro — ci-sin-identidad-git (fixture de release sin identidad de git en CI)

Retro escrita a posteriori (2026-12-08). **Causas derivadas del ledger; sin entrevista (decisión del usuario, 2026-12-08).** Fuentes: [tasks.md](tasks.md) (vía rápida: sin spec, evaluación ni plan).

| Magnitud | Estimado | Real | Desviación |
|---|---|---|---|
| Horas humanas | 1,0 h | 1,0 h, anotado «(estimado)» | No calculable: el real copia el estimado |
| Horas IA | 0,06 h + 0,02 h de supervisión | 0,06 h + 0,02 h, anotado «(estimado)» | No calculable |
| Tokens y coste | 30k · ≈50 € | 30k, anotado como estimado | No calculable (sin `usage-meter`) |
| Tokens/hora | — | `generacion: fuente: estimado`, sin ventana ni tokens reales | No calibra |

## Qué pasó (del ledger)

- Bug del usuario: la CI del release v1.17.0 dio 11 fallos, todos de `tests/test_release.py`.
- Causa: la fixture comiteaba con `git -c user.name/-c user.email`, que no llega al git del subproceso `release.py`. En local había identidad global y la suite salía verde.
- 2 tareas completadas: T-01 la identidad va en el repo temporal; T-02 guardarraíl y contrato del producto sin identidad.
- Verificación: `26 passed` con `GIT_CONFIG_GLOBAL=/dev/null`. Quitar las dos líneas de la fixture da `12 failed, 14 passed`.
- La vía rápida conservó la verificación; el ledger no trae sección de revisión de dos lentes.

## Causas derivadas

1. **Entorno local distinto de la CI**: la identidad global de git ocultaba el defecto desde que se escribió el fichero.
2. **Destapado por otra iniciativa**: `changelog-brief` T-07 añadió `tests` al paso de pytest de la CI.

## Ajuste sugerido

Correr las suites que crean repos git con la configuración global y de sistema anuladas, como en CI.

## Conocimiento

Estado: sin cambios. El gotcha ya quedó registrado al cerrar y esta retro no añade doctrina nueva.
