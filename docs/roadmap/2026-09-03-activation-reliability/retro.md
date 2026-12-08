---
retro: activation-reliability
fecha: 2026-12-08
---

# Retro — activation-reliability (evals de activación, índice de piezas y tablas de racionalización)

Retro escrita a posteriori (2026-12-08). **Causas derivadas del ledger; sin entrevista (decisión del usuario, 2026-12-08).** Fuentes: [tasks.md](tasks.md) (vía rápida, sin spec, evaluación ni plan) y `git log` de la carpeta.

| Magnitud | Estimado | Real | Desviación |
|---|---|---|---|
| Horas humanas | 7,5 h | 7,4 h, marcado «(estimado)» | −1 % declarado; no cronometrado |
| Horas IA | 0,40 h (+0,08 h supervisión) | 0,39 h (+0,08 h), marcado «(estimado)» | −3 % declarado; no medido |
| Tokens y coste | 160k tokens · ≈390 € | 155k, sin medición (`generacion: fuente: estimado`, meter no disponible en el sandbox) | −3 % declarado; no medido |
| Tokens/hora | — | Sin `generacion:` medido | No calibra |

## Qué pasó (del ledger)

- 4 tareas en una fase: `evals/` con 31 piezas y 96 casos (`check.py` estático en CI, `run.py` local), `skill-index.py` inyectado al arrancar sesión (37 líneas, 3.408 caracteres), tablas de racionalización en implementer, adversarial-review y qa, y dos avisos nuevos del linter.
- Revisión intento 1: 0 Critical, 2 Important, 3 Minor, todos corregidos. Important: una caché no UTF-8 hacía desaparecer el índice en silencio, y la doc decía que los comandos solo se disparan con `/` mientras los evals los activaban en lenguaje natural.
- Intento 2 sin gaps. 229 passed, `lint_plugin` 0 errores, `scope-check` 0 fuera de alcance.
- La única deuda (una justificación histórica en `quick-implement`) la saldó el orquestador en el mismo cierre.

## Causas derivadas

1. **Un supuesto de diseño contradecía los datos de la propia iniciativa**: la regla «comandos solo con barra» no resistía los casos de los evals.
2. **Degradación silenciosa por caché corrupta**: el manejo de errores capturaba `OSError` pero no errores de decodificación.

## Ajuste sugerido

Cuando una iniciativa produce datos (evals, casos), contrastar con ellos la documentación que escribe antes de la revisión. En cachés, tratar cualquier error de lectura como caché ausente.

## Conocimiento

Estado: sin cambios. La lección sobre evals de activación ya se registró y aceptó en su momento.
