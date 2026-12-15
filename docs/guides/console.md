[English](../en/guides/console.md) · **Español**

# Guía de la consola: qué responde cada sección

La consola local de custom-agents reúne las conversaciones, la actividad, la memoria, las integraciones y las capacidades de un proyecto. Esta guía dice, por sección, qué pregunta contesta, dónde mirar primero, tres usos concretos y de dónde vienen los datos.

Para abrir la consola y elegir proyecto, empieza por [el dashboard común](dashboard.md). Si es tu primera vez, pulsa **Cómo empezar** en la barra lateral: el diálogo ofrece cinco objetivos («Continuar una conversación», «Comprobar una operación», «Buscar una decisión», «Ver servicios configurados» y «Encontrar un procedimiento»), cada uno con un ejemplo y un botón **Ir a la sección** que navega y cierra. Escape cierra el diálogo sin navegar y devuelve el foco al botón de ayuda.

## Sesiones

Aunque la lista se actualiza cada dos segundos, el descubrimiento de sesiones externas espera de 15 a 120 segundos entre intentos.

**Qué responde.** ¿Qué conversaciones puedo continuar aquí y qué existe en otras aplicaciones?

**Qué mirar primero.**

- El bloque **Conversaciones que puedes continuar aquí**: son las sesiones abiertas desde esta consola. La elegida se marca como actual.
- El contador de la barra lateral. Con una lectura parcial muestra «≥ 3»: hay al menos tres, quizá más. Inicio y Sesiones usan la misma regla.
- El bloque **Encontradas en otras aplicaciones · solo consulta**, que queda debajo.

**Tres usos.**

1. Retomar una conversación: elígela y escribe. Si la conexión se cerró, usa **Retomar**.
2. Buscar por título. Si no hay coincidencias, aparece «No hay conversaciones con ese título» y **Quitar filtro** devuelve la lista y el foco al buscador.
3. Comprobar una sesión de otra aplicación: la tarjeta es de solo lectura. Su identificador está plegado bajo **Datos técnicos**.

**Fuente y frescura.** Las conversaciones propias las registra la consola en el proyecto. El inventario externo lo lee cada runtime con su propio mecanismo (véase [visibilidad de sesiones](session-visibility.md)). «Leído» indica la hora de la última lectura correcta; un proveedor que falla conserva la hora anterior. La lista se renueva cada dos segundos con la pestaña visible.

## Actividad

Mientras está visible, Actividad consulta cada dos segundos los eventos locales de los hooks y el estado de hasta ocho sesiones conectadas. Una medición ausente indica que el proveedor no comunicó el dato.

**Qué responde.** ¿Qué está ocurriendo ahora y qué cambió hace poco?

**Qué mirar primero.**

- Los contadores **Subagentes con señal en el último minuto** y **Sin señal reciente**. Una señal ausente no demuestra que el proceso se detuviera.
- La **Línea de actividad**. Su **Leyenda** explica los cuatro resultados: «Iniciada», «Completada», «Falló» y «Operación observada · resultado sin comunicar».
- El bloque **Cambios de estado de tareas**, con filas «iniciativa · tarea · título».

**Tres usos.**

1. Abrir **Ver tarea** en un cambio de estado para leer los criterios de esa tarea. Si el plan no se puede identificar, la fila dice «Plan sin identificar» y no ofrece el botón.
2. Abrir **Ver ejecución** para ver las operaciones de un subagente y su último estado.
3. Leer la nota «Tokens y coste»: los hooks no los comunican y «—» no equivale a cero.

**Fuente y frescura.** Los hooks del proyecto (`sesion.actividad: true` en `.claude/dev.json`) y las conexiones de esta consola aportan las señales. Los cambios de estado los escribe el plugin en `.ledger-write/task-transitions.json`. Si ese fichero no se puede leer, aparece «No se pudieron leer los cambios de estado de tareas».

## Memoria

**Qué responde.** ¿Qué decisiones y reglas conoce el proyecto, quién las aprobó y por cuáles fueron sustituidas?

**Qué mirar primero.**

- La línea «Lectura obtenida a las HH:MM · hace N s». Con un refresco fallido, «El refresco falló. Se conserva la lectura anterior y no se acredita su vigencia.»
- La procedencia de cada fila: **Aprobada**, **Heredada**, **Propuesta** o **Journal**.

**Tres usos.**

1. Buscar una decisión por palabra y abrir su detalle.
2. Ver quién la curó y cuándo: «Curador: … · Fecha de aprobación: …».
3. Seguir la sucesión («Sustituida por», «Sustituye a») hasta la entrada vigente, y ver las sesiones del journal que citan su identificador.

**Fuente y frescura.** La consola lee `docs/knowledge/` del proyecto en solo lectura y cachea la lectura diez segundos. Una lectura «parcial» enseña su código. Una lista vacía por un presupuesto superado no se presenta como una memoria vacía.

## Integraciones

La vista visible consulta cada dos segundos. Sigue la hora de lectura de la tarjeta y usa **Reintentar lectura** para pedir otra comprobación si el proveedor falla.

**Qué responde.** ¿Qué entornos y servicios declara el proyecto y en qué estado están?

**Qué mirar primero.** El título **Entornos y servicios configurados** y uno de tres estados: «Sin servicios declarados», «Servicios desactivados» o «Configuración ilegible · revisa .claude/integrations.json». Una declaración válida dice «Declarado en el proyecto · conexión sin comprobar».

**Tres usos.**

1. Abrir **¿Qué se ha comprobado?**: nombra el archivo leído, si la declaración es válida y el siguiente paso, y avisa de que no se probó la conexión.
2. Pulsar **Reintentar lectura** tras corregir un archivo ilegible.
3. Pulsar **Preparar configuración en una conversación**: abre un borrador revisable y no envía nada.

**Fuente y frescura.** La consola lee `.claude/integrations.json` (o `.claude/jira.json` y `.claude/confluence.json` heredados) y `.claude/knowledge-services/taxonomy.json`. No abre ninguna conexión: una tarjeta indica lo declarado, nunca lo disponible.

## Capacidades

El catálogo local puede reutilizar la lectura anterior hasta 60 segundos. Tras instalar una extensión, deja pasar ese intervalo antes de comprobar la lista.

**Qué responde.** ¿Qué agentes, procedimientos y herramientas puedo usar en este proyecto?

**Qué mirar primero.** El título **Qué puedes usar en este proyecto** y sus tres grupos: **Especialistas**, **Procedimientos y comandos** y **Herramientas y automatizaciones**.

**Tres usos.**

1. Combinar los filtros de ámbito, entorno y tipo con el buscador. Sin resultados aparece «Ninguna coincidencia» y **Quitar filtros** restablece todo.
2. Revisar un conflicto de nombres: la tarjeta lista el ámbito, el entorno y la fuente relativa de cada pieza que comparte el nombre.
3. Pulsar **Preparar mensaje para usar este procedimiento** en una skill para dejar un borrador en una sesión nueva.

**Fuente y frescura.** El inventario son declaraciones locales: una pieza encontrada no prueba que el entorno la haya cargado. Si no se puede leer, la vista dice «No se pudo leer el catálogo» y **Volver a consultar** fuerza una nueva lectura; mientras se recalcula muestra «Volviendo a consultar el catálogo…».

## Glosario

| Término | Significado en la consola |
|---|---|
| Ámbito | Dónde vive una pieza: del bundle del plugin o del proyecto. |
| Entorno | El runtime al que sirve: Claude Code, Codex u OpenCode. |
| Bundle | El conjunto de agentes, skills y comandos que trae el plugin. |
| Declaración | Lo que un archivo del proyecto afirma. No prueba que funcione. |
| Hook | Aviso que un entorno envía al proyecto cuando hace algo; alimenta Actividad. |
| Inventario externo | Sesiones que otras aplicaciones guardaron para este proyecto. Solo se consultan. |
| Ledger | El `tasks.md` de una iniciativa: la fuente de estado de sus tareas. |
| Procedencia | De dónde viene una fila: origen, ámbito, entorno y fuente relativa. |
| Subagente | Un agente que otro lanza para una tarea acotada. |
| Sucesión | La cadena de entradas de memoria que se sustituyen unas a otras. |
| Vigente | La entrada de memoria que no ha sido sustituida. |
| «conexión sin comprobar» | Se declaró, pero la consola no probó la conexión. |

Los textos entre comillas son los que muestra la interfaz. La consola solo escucha en `127.0.0.1`; ningún enlace de esta guía lleva credenciales ni el fragmento del enlace de arranque.
