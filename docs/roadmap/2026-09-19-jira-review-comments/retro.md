---
retro: jira-review-comments
fecha: 2026-12-08
---

# Retro — jira-review-comments (dueño único del comentario de revisión en Jira)

Retro escrita a posteriori (2026-12-08). **Causas derivadas del ledger; sin entrevista (decisión del usuario, 2026-12-08).** Fuentes: [tasks.md](tasks.md) y `git log --oneline -- docs/roadmap/2026-09-19-jira-review-comments`.

| Magnitud | Estimado | Real | Desviación |
|---|---|---|---|
| Horas humanas | 1,8 h | 0 h imputadas | No calculable: ejecución por agentes |
| Horas IA | 0,7 h + 0,18 h de supervisión | 0,7 h «(estimado)», con fix1 incluido; fix2 y fix3 sin imputar | No calculable |
| Tokens y coste | 140k · ~90 € (50 + 40 por fase) | «—» en el ledger | No calculable (usage-meter degradado) |
| Tokens/hora | — | `generacion: fuente: estimado`, `horas_ia: 0.7`, sin tokens reales | No calibra |

## Qué pasó (del ledger)

- 4 tareas en 2 fases: la skill `adversarial-review` publica el evento de cada intento, un test de propiedad única, `jira-flow.py` elige la sección por tarea, y `ledger-lint.py` avisa de cabeceras que no casan.
- Revisión intento 1: 13 gaps (2 Critical · 7 Important · 4 Minor). Intento 2: 10 de 13 cerrados y 6 nuevos (3 Critical). Intento 3: 5 de 6 cerrados y 5 nuevos (1 Critical).
- Con un Critical al tercer intento y sin usuario disponible, el orquestador abrió una ronda `fix3` de diseño corregido y una verificación dirigida. No hubo un 4.º intento.
- Cierre fix3: 66 passed en `test_jira_flow.py`, 67 passed + 1 xfailed en `test_task_brief.py`, `ledger-lint` 0/0.

## Causas derivadas

1. **Defecto de diseño, no de implementación**: elegir una sección por intento es incompatible con gaps cruzados entre fases. Al final se separó en dos reglas: publicar por sección y decidir por unión de filas.
2. **Cada arreglo abrió Critical nuevos**: mención y filtro incoherentes (intento 2) y `aprobado` concediendo Done con un Critical cruzado (intento 3).
3. **Coste de corrección sin imputar**: las horas solo recogen fix1, aunque hubo tres rondas de arbitraje y corrección.

## Ajuste sugerido

Si una regla de selección vale para dos usos (publicar y decidir), separarlas en el diseño antes de implementar. Imputar cada ronda de corrección en la tarea.

## Conocimiento

Estado: sin cambios. La decisión de diseño ya está en el ledger y en el código, y esta retro no añade doctrina nueva.
