---
retro: plugin-audit-2
fecha: 2026-12-08
---

# Retro — plugin-audit-2

Segunda auditoría del plugin: 45 tareas en 6 fases (defectos, retirada de Kwipu y Graphiti, tokens, simplificación del código, alcance y entrenamiento, higiene del roadmap), del 2026-11-10 al 2026-12-08. Todas `completado`. La verificación final reproduce CI en Linux (imagen de CI, Python 3.11 y Node 22): lint 0 errores, evals 0 errores, pytest `15077 passed` + `serie` 61, bench de SessionEnd, interop y Node, todo en verde.

**Causas:** se han derivado del ledger y de las trazas de revisión, sin entrevista. El objetivo que fijó el usuario era implementar el roadmap de forma autónoma; las respuestas que dé se añadirán aquí.

## Estimado frente a real

| Medida | Estimado | Real | Desviación |
|---|---:|---:|---:|
| Horas humanas | 184,5 h | 0 h imputadas (ejecución por agentes; supervisión sin registrar) | −100 % |
| Horas IA de ejecución, toda la iniciativa | 48,1 h (plan) | ≥ 148,7 h | **+209 %** |
| Horas IA sin T-06 | 47,6 h | 37,2 h | **−22 %** |
| T-06 (guardarraíl) | 0,5 h | 111,45 h | ×223 |
| Tokens | 12.570k | no agregados por iniciativa | no comparable |
| Coste | 8.425 € de referencia (índice) | no comparable sin tokens agregados | — |
| Tokens/hora | — | 1.064.238 (plan y ledger, una ventana medida de 11 min 30 s; 203.979 tokens facturables) | muestra de proceso |

Notas sobre los datos:
- **Horas reales.** Son la suma de `Tiempo IA (ejec.)` del ledger: 144,1 h, más T-45 (4,09 h medidas en sus tandas y fixes) y la corrección de offsets de T-40 (0,47 h).
- **Tareas sin horas reales.** T-31, T-36, T-42 y las primeras rondas de T-40 no las registraron. El real es, por tanto, una cota inferior.
- **T-06.** Sus ventanas fix16 (47,14 h) y fix17 (45,00 h) son reloj de pared con esperas de suites y noches dentro. Esas 92 h son sobre todo ventana abierta, no trabajo.
- **Tokens.** Las únicas mediciones con bloque `generacion:` son las del plan y el ledger, que comparten ventana y cuentan una vez. Los cierres por tarea dieron horas, pero nadie agregó sus tokens: no hay desviación de tokens honesta.

## Causas de la desviación

1. **Un guardarraíl de lista negra cerrado caso a caso (T-06, con T-07 y T-23 en la misma ventana).**
   - Cada revisión encontraba otra forma destructiva de `git`: rutas, submódulos, envoltorios, tokenizador o `case`.
   - Hicieron falta 25 fixes y hasta 20 intentos de revisión.
   - El usuario decidió a mitad del ciclo que una clase abierta se cierra con lista blanca, no forma a forma; desde ahí la fase cerró.
2. **Revisión no presupuestada, otra vez.**
   - T-40 necesitó 9 intentos, T-42 dos ciclos (con OK del usuario para el segundo), T-32 cinco fixes, T-39 dos intentos y T-45 tres.
   - El plan presupuestaba implementar, no las rondas de corrección. La causa ya estaba en las filas de `graphiti-memory` y `memory-retrieval`.
3. **Ventanas del medidor abiertas durante esperas.** Varias ventanas incluyen suites de 45-90 min, cortes de sesión o noches (T-06 fix16/fix17, T-26, T-28). Inflan el real sin trabajo detrás.
4. **El tope de lectura del ledger.**
   - Un ledger único de 45 tareas rozó varias veces los 262.144 bytes y obligó a archivar a mano entre revisiones. Por eso se creó T-44 (archivado por fase cerrada).
   - Al final destapó un defecto real: `secciones_revision` daba desplazamientos sobre el texto sin vallas, y `verdict` partió una fila. Se corrigió en T-40 (`bd3ecdd`), y la auditoría de 53 versiones archivadas no encontró más daño.

## Aprendizajes

1. **Lista blanca desde el primer Important de un guardarraíl.** Si el primer gap de seguridad es «otra forma de la misma clase», no se corrige la forma: se cambia el diseño a lista blanca o a un analizador. Habría ahorrado la mayor parte de las 111 h de T-06.
2. **Presupuestar la revisión como línea propia.** Para guardarraíles o parsers, contar unas 3 rondas de corrección; para prosa o renombrados, una.
3. **Cerrar la ventana del medidor al esperar.** Cerrar el marcador durante una suite larga, o separar la espera, y no dejar una ventana abierta entre sesiones.
4. **Ledgers por iniciativa más pequeños.** Con más de ~30 tareas, partir la iniciativa o archivar por fase cerrada (T-44) en cuanto la fase cierra, no al rozar el tope.
5. **Los tests no leen el ledger vivo.** Un test del formato usa una copia fija en `fixtures/`, porque el plugin archiva y reescribe el ledger. Dos tests cayeron al archivar la Fase 1 (`c08b9d8`). Otros cuatro siguen leyendo bloques vivos de T-40, T-41 y T-42; están anotados como deuda en la revisión intento 9 de T-40.

**Ajuste sugerido:** las tareas de guardarraíl o seguridad de tipo lista negra se estiman ×4 y se diseñan por lista blanca desde el principio. Sin T-06, la iniciativa salió −22 % en horas IA.

## Propuestas técnicas (paso 4-bis)

Estado: **actualizado**. Hay dos candidatos persistidos con `knowledge-curation.py propose` (productor `retro`), pendientes de `knowledge-curator`:
- `docs/knowledge/candidates/pending/2026-12-08-offsets-texto-transformado.md`, SHA-256 `70cea80adc99ccfb425433d04ec0a345321d909ea7093ed7fe2eed695b47d9e6`;
- `docs/knowledge/candidates/pending/2026-12-08-tests-sobre-ledger-vivo.md`, SHA-256 `c3db3c89ef6bc33ab6614e2fae44bc20c1af7161c54c99d0e6ed88879b4bf9d8`.

Candidatas del journal (`journal.py candidatas`): ninguna. Las tres sesiones con `iniciativa: plugin-audit-2` (2026-11-24) no repiten un patrón en dos sesiones distintas.

## Deuda que queda

Todas las deudas son Minor aceptadas con el criterio de cierre del usuario (2026-11-20):
- **Puerta de nombres:** falsos positivos y negativos latentes, y citas `-k` y `::` que no resuelven igual que pytest.
- **Aviso de fila partida:** no ve la última línea de una sección al EOF sin `\n`, y cuesta O(N·secciones).
- **Ledger vivo:** los 4 tests que lo leen.
- **T-02:** la lectura M-A en Codex y OpenCode, que se preguntará al usuario.
