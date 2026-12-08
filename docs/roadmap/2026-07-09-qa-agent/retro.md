---
retro: qa-agent
fecha: 2026-12-08
---

# Retro — qa-agent (agente qa con E2E Playwright e informe md/pdf)

Retro escrita a posteriori (2026-12-08). **Causas derivadas del ledger; sin entrevista (decisión del usuario, 2026-12-08).** Fuentes: [tasks.md](tasks.md), [evaluation.md](evaluation.md), [improvement-plan.md](improvement-plan.md) y `git log` de la carpeta.

| Magnitud | Estimado | Real | Desviación |
|---|---|---|---|
| Horas humanas | 21,6 h (18 h base +20 %) | No registradas (columna «real» a 0 y «—» por tarea) | No calculable |
| Horas IA | 1,4 h (+0,35 h supervisión) | No medidas (sin `generacion:`) | No calculable |
| Tokens y coste | 320k tokens · ~1.087 € | No medidos | No calculable |
| Tokens/hora | — | Sin medida | No calibra |

## Qué pasó (del ledger)

- 10 tareas en 3 fases: plantilla `test-plan.md` en planner, agente `qa` con runner Playwright (solo Chromium) y guardrail local, informe md + pdf vía `to-pdf`.
- Decisión de diseño: el runner no interpreta el markdown; el agente traduce cada `E2E-xx` a un `*.spec.mjs`.
- Verificación en sesión: `bash -n`, prueba del guardrail (local permitido, externo rechazado), `node --check` de config y spec de ejemplo. Chromium estaba bloqueado en el sandbox: la pasada real quedó pendiente para la máquina del usuario.
- Cierre por reconciliación global (2026-08-12), sin auditoría tarea a tarea.

## Causas derivadas

1. **Ledger anterior a la regla 8**: sin horas, tokens ni evidencia por tarea; no hay real que comparar.
2. **La pieza de más riesgo (Playwright) no se pudo ejecutar** en el entorno de implementación; la verificación fue estática.

## Ajuste sugerido

Para agentes que dependen de un navegador, presupuestar y planificar una tarea explícita de pasada real en un entorno que lo permita antes de cerrar. Registrar horas y tokens por tarea.

## Conocimiento

Estado: sin cambios. Iniciativa sin medición; no aporta datos de calibración.
