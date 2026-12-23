---
retro: kairos-cliente
fecha: 2026-12-23
---

# Retro — kairos-cliente

custom-agents usa Kairos a través del plugin kairos-mem, con errores explicados, journal filtrado, hitos con relaciones y sin captura duplicada. Se planificó el 2026-12-16 y se cerró el 2026-12-23. De las 41 tareas, 27 quedan completadas y 14 canceladas. La última revisión de cada tarea no deja Critical ni Important. La CI de Linux salió en verde sobre `f9e31ee` (20.296 pruebas y 106 en serie). Contra kairos-mem 1.0.0 y Kairos 0.5.0 reales, 15 de 16 comprobaciones son correctas y falta una por permisos ([informe](testing/kairos-mem-validacion.md)).

## Estimado frente a real

| Medida | Estimado | Real | Desviación |
|---|---:|---:|---:|
| Horas humanas | 144 h | 0 h imputadas (ejecución por agentes; supervisión sin registrar) | no comparable |
| Horas IA | 78,6 h (43,5 h base para revisión, corrección y contratos) | **sin imputar**: todas las tareas tienen `real —` | no comparable |
| Supervisión | 19,65 h | sin registrar | no comparable |
| Tokens facturables | 56,4 M | sin medir: el medidor no encontró las transcripciones desde el worktree, y parte la hizo Codex | no comparable |
| Tareas | 34 en el primer plan | 41 (T-35 a T-41 añadidas), 14 de ellas canceladas | +21 % |
| Revisiones | hasta 3 intentos por fase | 39 secciones; T-31 llegó a 8 intentos y T-32 a 6 | por encima del tope en 4 frentes |
| Commits de la rama, sin uniones | — | 234, de ellos 78 nombran un `fixN` | — |

**Sin horas reales no se puede calcular la desviación de producción.** Lo que hay es volumen de corrección: un tercio de los commits son arreglos de una revisión, casi igual que en kairos-memory (77 de 234).

## Dónde se fue el esfuerzo

| Frente | Tareas | Intentos | Qué lo alargó |
|---|---|---:|---|
| Redacción de secretos | T-31 | 8 (tres ciclos) | Cada arreglo puntual abría otro hueco. Se cerró al cambiar a una propiedad comprobable: lo que detecta el comprobador del servidor no puede salir del cliente |
| Deuda de seguridad | T-32 | 6 (dos ciclos) | Lanzamiento de procesos, citas recortadas antes de validarlas y rutas personales en `/doctor` |
| Journal | T-08 a T-12 | 4 | `depurar --apply` podía borrar entradas legítimas en tres intentos seguidos. Se cerró dejándolo en solo lectura |
| Captura duplicada | T-41 | 3 | El primer diseño decidía por configuración y perdía sesiones (1 Critical). Se cerró preguntando a kairos-mem por cada sesión y conservándola en la duda |
| kairos-mem real | T-33 | 3 | La primera pasada real dio 11 fallos de 15 que el doble no enseñaba |

## Causas (respuesta del usuario, 2026-12-23)

El usuario marcó las cuatro causas propuestas:

1. **Reparto con kairos-mem.** El login con Google, el registro del MCP y la captura cambiaron de repositorio con el plan ya aprobado. Casi todas las 14 cancelaciones vienen de ahí.
2. **Redacción de secretos.** Los arreglos caso a caso abrían otros huecos y el corpus de Kairos cambió varias veces.
3. **Journal y captura doble.** Agotó varios ciclos de revisión en código que se retirará.
4. **Coordinación y proveedores.** Tres sesiones a la vez y cambios entre Codex y Claude: esperas, confirmaciones y trabajo repetido.

## Aprendizajes

- Qué hace cada repositorio es una decisión de la spec. Tomarla con el plan aprobado obligó a cancelar 14 tareas y a replanificar otras.
- El doble de un sistema externo confirma lo que ya se supone. La primera pasada real encuentra lo demás.
- En seguridad y borrado, una lista de casos no converge. Funcionaron tres cosas: lista blanca, propiedad comprobable y conservar en la duda.
- Dos iniciativas seguidas dedican un tercio de los commits a corregir revisiones. Es parte del trabajo, no un imprevisto; la evaluación ya lo contaba, pero sin horas reales no se sabe si bastó.

## Ajuste sugerido

Lo que el usuario haría distinto:

- **Decidir antes el reparto** entre repositorios, antes de aprobar el plan.
- **Probar antes contra lo real**, desde la primera fase. Ya salió en la retro de kairos-memory y no se aplicó.
- **Propiedades, no casos**, en seguridad y borrado.
- **Presupuestar las revisiones** y sus correcciones. La pregunta decía por error que no estaban contadas: la evaluación les reservó 43,5 de 65,5 h base. Lo que faltó fue medir las horas reales para saber si es suficiente.

Para estimar: mantener la reserva para revisiones, sumar al menos un ciclo extra por cada contrato compartido con otro repositorio e imputar las horas de cada tarea al cerrarla.

## Deuda que sale de aquí

A **memoria-proveedor**:

- **Journal (T-41 y T-33):** un nombre no válido en la cola corta ese arranque si se agota el tiempo; un `runtime` que no es texto deja la sesión sin recuperar; una sesión reabierta y sin cerrar pierde sus últimos turnos tras más de 60 días sin abrir el proyecto; `journal.py status` muestra datos sin sanear.
- **Adaptador de Kairos (T-33):** un fallo pasajero de `status` se cuenta como rechazo; el enlace se comprueba una vez por envío y no antes de cada escritura; los nombres locales equivalentes también autorizan el envío; la lectura no comprueba el enlace; las filas de sesión y conexión no nombran el servidor.
- **`/doctor` (T-32 y T-33):** `scope_key` es una huella sin sal, y la versión vista se muestra sin sanear.

A **mantenimiento del ciclo**: `changelog-sync` cuenta las tareas canceladas como novedades. En esta iniciativa se etiquetaron las entradas escritas a mano y no se generaron.

Sin comprobar: publicar documentos en Kairos real (hace falta una clave con `publish`), la instalación desde el marketplace y `kairos-mem login`.

## Propuestas de conocimiento

**Estado: pendiente.** Candidata: «en seguridad y borrado, empezar por lista blanca y propiedad comprobable, no por casos». No se ha propuesto con `knowledge-curation.py` porque el almacén de conocimiento no viaja en esta rama. Fuentes: esta retro y las revisiones de T-11, T-31 y T-41.
