---
retro: nemesis-sca-iac
fecha: 2026-12-08
---

# Retro — nemesis-sca-iac (trivy para SCA y hadolint para IaC en nemesis)

Retro escrita a posteriori (2026-12-08). **Causas derivadas del ledger; sin entrevista (decisión del usuario, 2026-12-08).** Fuentes: [tasks.md](tasks.md), [evaluation.md](evaluation.md), [improvement-plan.md](improvement-plan.md) y `git log` de la carpeta.

| Magnitud | Estimado | Real | Desviación |
|---|---|---|---|
| Horas humanas | 12 h (10 h base +20 %) | No registradas (columna «real» a 0 y «—» por tarea) | No calculable |
| Horas IA | 1,2 h (+0,3 h supervisión) | No medidas (sin `generacion:`) | No calculable |
| Tokens y coste | 195k tokens · ~605 € | No medidos | No calculable |
| Tokens/hora | — | Sin medida | No calibra |

## Qué pasó (del ledger)

- 7 tareas en 2 fases (hadolint → `iac`, trivy → `deps`), todas marcadas completadas.
- Desvío de diseño: los wrappers no fueron a `run-external.sh` (exige URL y guardrail) sino a un `run-static.sh` nuevo, sin host.
- Verificación en sesión: `bash -n` de los scripts y selección de binarios de `pick_asset.py` para linux/windows. La instalación real y una pasada de `run-static.sh` quedaron pendientes para la máquina del usuario.
- Cierre por reconciliación global (2026-08-12) con la funcionalidad publicada, sin auditoría tarea a tarea.

## Causas derivadas

1. **Ledger anterior a la regla 8**: no se registraron horas, tokens ni evidencia por tarea; no hay real contra el que comparar.
2. **El plan asumió un punto de integración inadecuado** (`run-external.sh` con guardrail de URL) y la implementación lo corrigió sobre la marcha.
3. **Verificación limitada por el entorno**: el sandbox no permitía instalar ni ejecutar los escáneres, así que la prueba funcional quedó en manos del usuario.

## Ajuste sugerido

Al integrar herramientas sin host, prever en el plan un punto de ejecución estático separado del DAST. Registrar horas y tokens por tarea desde el inicio para que la iniciativa calibre.

## Conocimiento

Estado: sin cambios. Es una iniciativa sin medición; no aporta datos nuevos más allá de este registro.
