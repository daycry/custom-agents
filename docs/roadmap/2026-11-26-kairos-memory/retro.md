---
retro: kairos-memory
fecha: 2026-12-14
---

# Retro — kairos-memory

Kairos como memoria opcional de los agentes, mediante un adaptador por `type`. La spec, la evaluación y el diseño se escribieron el 2026-11-26. El plan se escribió el 2026-12-09 y la ejecución fue del 2026-12-09 al 2026-12-14. Las 31 tareas están `completado` y su última revisión está limpia. CA-20 pasó contra Kairos real (`kairos-it: OK 14 comprobaciones`). La réplica de la CI en Linux (Python 3.11 y Node 22) sacó 4 rojos al final, que se corrigieron en `feb607c` y `4e62686`:

- un nombre de variable que el detector de egress leía como llamada de red;
- 29 nombres de test con historia;
- dos medidas de coste frágiles con la máquina cargada.

## Estimado frente a real

| Medida | Estimado | Real | Desviación |
|---|---:|---:|---:|
| Horas humanas | 166,8 h | 0 h imputadas (ejecución por agentes; supervisión sin registrar) | −100 % |
| Horas IA | 68,28 h | **sin imputar**: todas las tareas tienen `**Real**: —` | no comparable |
| Supervisión | 17,07 h | sin registrar | no comparable |
| Tokens | 48,96M | no agregados por tarea; la implementación la hizo sobre todo Codex, fuera del medidor | no comparable |
| Tareas | 25 planificadas al aprobar | 31 (T-26 a T-31 añadidas en marcha) | +24 % |
| Intentos de revisión | hasta 3 por fase (presupuesto) | 36 secciones; dos ciclos nuevos (Fases 6 y 8) y T-24 con 5 intentos | por encima del tope en 3 frentes |
| Commits de la rama | — | 234, de ellos 77 de corrección (`fixN`) | — |
| Coste de proceso medido | — | spec 0,85 h · evaluación 0,26 h · diseño 0,48 h · plan 0,30 h (1,06M tokens facturables, 4 ventanas) | muestra de proceso |

**Sin horas reales no hay retro de producción.** Lo que se puede afirmar con datos es el volumen de corrección: 77 de los 234 commits son fixes y hay 36 secciones de revisión.

## Dónde se fue el esfuerzo

| Frente | Tareas | Intentos | Qué lo alargó |
|---|---|---:|---|
| Redacción hacia Kairos | T-01, T-26, T-27, T-29 | 3 + 1 (más las Fases 1 y 3) | El oráculo de Kairos cambió tres veces durante la iniciativa: se vendorizó en 83a2374, en 2a74c23 y en a24d937, y cada versión trajo casos nuevos (espacios Unicode, contexto escapado, argv de curl con envoltorio) |
| Arnés real CA-20 | T-24 | 5 | Contratos no escritos que solo aparecieron contra Kairos real: la lápida exige `content`, y la respuesta perdida se decide por recibo. Además, una regresión del fix3 que el fix4 corrigió |
| Herramientas del propio ciclo | T-28, T-30, T-31 | 4 + 2 | El ledger rozó el tope de 256 KiB (T-28 archiva la evidencia de las fases cerradas). Una revisión limpia de otra fase podía anular un Critical cruzado (T-30). El instalador fallaba a través de junctions (T-31) |
| Estado durable | Fase 6 (T-14 a T-16) | 6 (dos ciclos) | Outbox, recibos y reintentos con varios consumidores |

## Causas (respuesta del usuario, 2026-12-14)

El usuario marcó las cuatro causas propuestas:

1. **Contrato de redacción móvil.** El oráculo de Kairos cambió durante la iniciativa, hubo que revendorizarlo tres veces (T-26, T-27 y T-29) y la redacción pasó por 3 ciclos.
2. **Integración real tardía.** CA-20 contra Kairos real destapó contratos no escritos y forzó los fix3 y fix4 de T-24.
3. **Herramientas internas.** El ledger, la regla de gaps y el instalador (T-28, T-30 y T-31) no estaban en la spec.
4. **Coordinación y proveedores.** Las sesiones kairos y plugin se alternaban, igual que Codex y Claude. Hubo esperas, mensajes que no llegaban y trabajo rehecho. Desde el 2026-12-14 Codex queda suspendido para implementar.

## Aprendizajes

- Un contrato con otro repositorio que todavía se mueve no se cierra con una copia. Hay que pactar antes fixtures versionadas por las dos partes.
- El arnés contra el sistema real encuentra en minutos lo que las dobles de prueba no ven. Su sitio es la primera fase, no la última.
- Las iniciativas largas consumen las herramientas del ciclo (ledger, instalador, CI). Ese mantenimiento hay que presupuestarlo.
- La réplica de la CI en Linux al final sacó rojos que llevaban días en la rama (nombres de test, egress). Al cerrar cada fase habrían costado menos.
- La réplica tiene que extraer el código dentro del contenedor. Montado desde NTFS, los ficheros salen ejecutables y la copia del instalador supera los 30 s de algunos tests.

## Ajuste sugerido

Lo que el usuario haría distinto:

- **Contrato compartido antes.** Fijar con el sistema externo fixtures versionadas (redacción y eventos) antes de implementar el cliente.
- **Arnés real en la Fase 1.** Un humo contra el sistema real al principio.
- **Margen para herramientas.** En iniciativas de más de 20 tareas, estimar con margen el mantenimiento del propio ciclo (ledger, instalador, CI).
- **Réplica Linux por fase.** Pasar la CI en Linux al cerrar cada fase.

Para estimar: en integraciones con un sistema externo que evoluciona en paralelo, presupuestar al menos un ciclo de revisión extra por cada contrato compartido.

## Deuda que sale de aquí

- El adaptador clasifica una escritura HTTP 4xx como `incierto`, y debería fallar en el acto. Va a **memoria-adaptadores** (Minor del intento 5 de T-24).
- Dos Minor de T-28 en el archivado de la evidencia: van al BACKLOG de mantenimiento de `ledger-archive`.
- Comprobaciones manuales de CA-20 declaradas pendientes en `testing/kairos-it-real.md`:
  - la instalación desde cada cliente;
  - la denegación entre proyectos con una segunda clave;
  - la respuesta perdida;
  - la captura de aprendizaje y su recuperación;
  - tags, versión y hash en real.

## Propuestas de conocimiento

**Estado: pendiente.** El GOTCHA «la réplica de la CI en Linux extrae el código dentro del contenedor, no lo monta desde NTFS» no se pudo persistir. `knowledge-curation.py propose` respondió `incomplete_inventory` (exit 2). Queda para `knowledge-curator` cuando el inventario de candidatos esté completo. Fuentes: esta retro, `tests/test_hooks_shell.py` y `tests/installer.test.mjs`.
