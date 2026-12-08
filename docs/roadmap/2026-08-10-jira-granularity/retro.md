---
retro: jira-granularity
fecha: 2026-12-08
---

# Retro — jira-granularity (volcado a Jira por fase y resultado del revisor en Jira)

Retro escrita a posteriori (2026-12-08). **Causas derivadas del ledger; sin entrevista (decisión del usuario, 2026-12-08).** Fuentes: [tasks.md](tasks.md), [evaluation.md](evaluation.md), [improvement-plan.md](improvement-plan.md) y `git log` de la carpeta.

| Magnitud | Estimado | Real | Desviación |
|---|---|---|---|
| Horas humanas | 22,5 h (18,75 h base +20 %); plan 20,25 h base | No registradas (columna «real» a 0 y «—» por tarea) | No calculable |
| Horas IA | 7,2 h (+1,8 h supervisión); plan 6,6 h | No medidas (sin `generacion:`) | No calculable |
| Tokens y coste | ~1,96 M tokens · ~1.168 € (plan 2.073k) | No medidos | No calculable |
| Tokens/hora | — | Sin medida | No calibra |

## Qué pasó (del ledger)

- 9 tareas en 4 fases: campo `granularidad`, modo fase (issue por fase con checklist, comentario y worklog por tarea, read-back), salida estructurada del revisor con bucle acotado a 3 y worklog `[revisión]`.
- Ampliación por decisión del usuario en T-07: un worklog por intento de revisión (`--attempt N`), con test (13/13 en verde en `test_worklog.py`).
- Todo se implementó el 2026-08-10 salvo la puerta manual T-08 (dry-run contra Jira en vivo), que se ejecutó el 2026-09-02, unas tres semanas después.
- El dry-run verificó las cuatro capacidades del conector sin plan B y destapó dos sorpresas: transición de cierre con nombre localizado y autoasignación por defecto del proyecto.

## Causas derivadas

1. **Capacidades del conector no ejercitadas al presupuestar** (confianza de tokens Baja): el diseño dependía de supuestos que solo el dry-run podía confirmar.
2. **La puerta manual retrasó el cierre**: el código estaba listo el mismo día, pero la verificación en vivo dependía del usuario y de un proyecto de pruebas.
3. **Sin medición**: no hay horas ni tokens reales por tarea.

## Ajuste sugerido

En integraciones con un conector externo, hacer el dry-run de las capacidades al principio (spike) y no como puerta final. Resolver transiciones por categoría de estado y fijar el `assignee` explícito desde el diseño.

## Conocimiento

Estado: sin cambios. Las dos sorpresas del dry-run ya quedaron incorporadas al SKILL de `jira-sync` en su momento.
