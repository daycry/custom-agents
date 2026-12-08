---
retro: auditoria-astra
fecha: 2026-12-08
---

# Retro — auditoria-astra

Auditoría externa del plugin: 22 hallazgos y uno del orquestador, repartidos en 14 tareas y 6 fases (pruebas desacopladas, puertas deterministas, instalador y journal, publicación y hooks, medición, resolución de kits). El plan se replanificó el 2026-12-07 tras plugin-audit-2 y la iniciativa cerró el 2026-12-08. Todas las tareas están `completado` con revisión limpia y registro estructurado. La réplica de CI en Linux (imagen de CI, Python 3.11 y Node 22) sacó 6 rojos de pruebas tras T-10; se corrigieron en `19cfa20` y `ab6ba89`.

**Causas:** se han derivado del ledger y de las trazas de revisión, sin entrevista. El objetivo que fijó el usuario era implementar el roadmap de forma autónoma; las respuestas que dé se añadirán aquí.

## Estimado frente a real

| Medida | Estimado | Real | Desviación |
|---|---:|---:|---:|
| Horas humanas | 102 h | 0 h imputadas (ejecución por agentes; supervisión sin registrar) | −100 % |
| Horas IA de ejecución | 21,93 h | 24,00 h | **+9 %** |
| … de ellas, primera implementación | 21,93 h | 12,78 h | −42 % |
| … de ellas, correcciones de revisión (fixN) | 0 h | 11,22 h (47 % del real) | no presupuestado |
| Intentos de revisión | 14 (uno por tarea) | 26 | +86 % |
| Tokens | 12.815k | no agregados por iniciativa | no comparable |
| Tokens/hora | — | 1.213.943 (plan y ledger, una ventana medida de 8 min 53 s; 179.731 tokens facturables) | muestra de proceso |

Desviación por tarea (horas IA, implementación más fixes):

| Tarea | Est. | Real | Intentos | Nota |
|---|---:|---:|---:|---|
| T-13 journal | 1,18 h | 4,80 h | 2 | ×4: el cambio tocaba hooks, captura y retirada de lo integrado |
| T-09 hooks | 0,74 h | 3,20 h | 3 | fix1 abrió un bypass del límite ReDoS y una regresión de alias |
| T-14 registro | 3,53 h | 3,23 h | 2 | |
| T-12 tests | 2,91 h | 3,03 h | 3 | |
| T-03 instalador | 2,16 h | 2,44 h | 2 | |
| T-05 outbox | 0,89 h | 2,29 h | 2 | fix1 (1,87 h) más largo que la implementación |
| T-02 ledger-write | 1,18 h | 1,23 h | 2 | |
| T-06 scope-check | 1,56 h | 0,76 h | 1 | |
| T-04 jira-sync | 0,98 h | 0,68 h | 2 | |
| T-08 consola | 1,37 h | 0,53 h | 1 | |
| T-10 kits | 2,74 h | 0,50 h | 1 | 6 rojos de CI fuera de su `Verificación`, corregidos por el orquestador |
| T-01 qa-gate | 0,87 h | 0,49 h | 2 | |
| T-11 usage-meter | 1,08 h | 0,44 h | 2 | |
| T-07 publicación | 0,74 h | 0,38 h | 1 | |

Notas sobre los datos:
- **Horas reales.** Son la suma de `Tiempo IA (ejec.)` del ledger, implementación más fixes medidos con usage-meter.
- **Cota inferior.** Las correcciones que hizo el orquestador no se midieron por tarea, así que el real es una cota inferior. Son RED→GREEN en T-01, T-08, T-09, T-10, T-11, T-14 y las regresiones de CI.
- **Cota superior.** Varias ventanas se solaparon con agentes en paralelo y pueden incluir tokens ajenos (T-01, T-02, T-03, T-05, T-06, T-07, T-08, T-13), así que esas tareas son cota superior. Es justo el defecto que corrige T-11; la medición de T-10 y T-11 ya usa la atribución por agente.
- **Tokens.** La única medición con bloque `generacion:` es la del plan y el ledger, que comparten ventana y cuentan una vez.
- **CALIBRATION.** Al añadir la fila apareció un defecto de datos: dos líneas en blanco (desde `21ab105`, 2026-10-06) partían la tabla. `usage-meter.py` deja de leer al acabar la primera tabla, así que las 21 filas posteriores (panel-redesign y plugin-audit-2 entre ellas) no entraban en la mediana, que era 531.798 con 6 muestras. Sin el corte, el ratio vigente es 716.990 con 8 muestras.

## Causas de la desviación

1. **Las correcciones de revisión, otra vez sin presupuestar.**
   - 11,22 h de 24,00 h son fixN.
   - La implementación salió un 42 % por debajo del estimado y las rondas de corrección se comieron todo el margen.
   - Es la misma causa que en `graphiti-memory`, `memory-retrieval` y `plugin-audit-2`.
2. **Correcciones que abren otro defecto.**
   - T-09 fix1 introdujo un bypass del límite ReDoS y una regresión de alias, y necesitó un tercer intento.
   - T-12 también llegó a tres intentos.
   - Los fixes de código defensivo (límites, parsers) merecen el mismo cuidado que la implementación.
3. **Verificación de tarea más estrecha que el radio del cambio.**
   - T-10 propagó un preámbulo a más de 30 piezas.
   - Su `Verificación` y la revisión pasaron, pero la réplica de CI sacó 6 rojos en pruebas de conservación de párrafos que nadie había listado.
4. **Agentes en paralelo sobre el mismo ledger.**
   - El commit del ledger de T-10 (`581d39c`), construido sobre un HEAD anterior, revirtió el cierre de T-11; se restauró en `8262789`.
   - Las ventanas del medidor también se solaparon (ver la nota de cota superior).

## Aprendizajes

1. **Presupuestar la revisión como línea propia.** Cuarta iniciativa seguida con la misma causa. Contar el 50 % de la implementación en fixes para código de puertas, parsers o límites, y el 20 % para prosa o recetas.
2. **La `Verificación` cubre el radio del cambio.** Una tarea que reescribe texto repetido en muchas piezas lista las pruebas de conservación de párrafos o corre la suite completa (en Linux) antes de la revisión. Propuesto como candidato de conocimiento (abajo).
3. **Un solo escritor del ledger a la vez.** Los agentes en paralelo comitean código; el ledger lo escribe el orquestador, o el agente parte del HEAD actual justo antes de escribirlo.
4. **La atribución por agente de T-11 ya da mediciones limpias.** Las de T-10 y T-11 no se solapan; las próximas retros pueden agregar tokens por iniciativa.

**Ajuste sugerido:** añadir a cada tarea de código defensivo una partida de corrección del 50 % de su estimado. Las tareas de recetas o prosa repetida se estiman a la baja (T-10 −82 %, T-08 −61 %), pero su `Verificación` incluye la suite completa.

## Propuestas técnicas (paso 4-bis)

Estado: **actualizado**. Hay un candidato persistido con `knowledge-curation.py propose` (productor `retro`), pendiente de `knowledge-curator`:
- `docs/knowledge/candidates/pending/2026-12-08-receta-compartida-fixtures-de-parrafos.md`, SHA-256 `ef757d15ba00bca626711bd2e03378d8bca6f82acfa236d6ca2e893ecd4ea409`.

Candidatas del journal (`journal.py candidatas --iniciativa auditoria-astra`): ninguna.
