# T-48 · Pruebas conjuntas de memoria, adaptadores y consola

Las primeras pasadas cubrieron las suites completas de Python y Node en copias temporales. Las correcciones y la ampliación del catálogo se comprobaron por grupos. Los reintentos se solapan con la ejecución inicial. No se suman los aciertos ni se atribuye al último cambio una pasada completa de una revisión anterior.

## Cómo reproducir

Usar una copia de Git que conserve los permisos de ejecución del índice. En Windows, seleccionar Git Bash y sus utilidades GNU durante las pruebas que ejecutan scripts de shell. Una copia creada descomprimiendo un tar y haciendo `git add` desde Windows puede registrar los scripts como 100644 aunque el repositorio de origen declare 100755. En Linux se usó una imagen local basada en `python:3.11-slim`, con finales LF, Bash 5.2.37, Git, Node 22 y pytest. La ejecución se hizo sin red exterior.

```text
python -m pytest -n 4 -m "not serie" -v --tb=line
python -m pytest -m serie -q --tb=line
node --test --test-concurrency=2 tests/*.test.mjs
```

En Linux se usaron cinco procesos de pytest. En Windows se pasó a Node la lista de archivos expandida, con Python 3.13, pytest 8.4.2 y Node 23.8 para la primera ejecución. La selección de diagnóstico usó Node 24.12.0. Los ensayos con plazos cortos son sensibles a la carga de CPU y disco. Para contrastar la causa se repitieron selecciones manteniendo los límites originales.

## Ejecuciones iniciales

| Sistema y partición | Aprobadas | Fallos | Omisiones | Observaciones |
|---|---:|---:|---:|---|
| Linux, Python sin serie | 17.567 | 7 | 101 | 79 subpruebas aprobadas, 38 min 21 s |
| Windows, Python sin serie | 17.382 | 196 | 94 | 2 h 31 min 6 s |
| Linux, Node | 683 | 0 | 38 | 721 casos, 83 min 8 s |
| Windows, Node | 697 | 13 | 11 | 721 casos, 75 min 4 s |
| Linux, Python en serie | 66 | 1 | — | También hubo dos errores de preparación. En una segunda ejecución con el catálogo ampliado pasaron 68 de 69. Se recuperaron los casos anteriores y falló una medición de coste. |
| Windows, Python en serie | 69 | 0 | 0 | Catálogo ampliado. 7 min 29 s |

## Diagnóstico y comprobaciones

| Grupo | Resultado |
|---|---|
| Linux sin serie | Los siete fallos se volvieron a cubrir en una selección de 116 pruebas aprobadas. Se corrigieron el contrato de rechazo de Kairos, la declaración del ensayo del piloto, los ejemplos de sincronización, las ediciones PDF y el aislamiento del reloj del medidor. Dos pruebas de actividad con Git pasaron en un temporal en memoria. Ese cambio de almacenamiento no prueba por sí solo la causa. |
| Windows y Git Bash | 41 de 42 casos de la primera repetición pasaron. Los seis pendientes del conjunto inicial de 47 pasaron después. La comprobación de ejecutables pasó al conservar los bits del índice. La expansión de rutas y la precedencia de los kits se comprobaron con Git Bash. |
| Rutas, consola y lectura | Se corrigieron la codificación de los datos de prueba, el tratamiento de un directorio ya existente y la equivalencia de los nombres largos y cortos de Windows. Se mantuvieron los errores de escritura que no corresponden a un directorio existente. |
| Selección del catálogo | Pasaron 224 casos y se omitió uno en Windows, incluidas las pruebas de publicación con dobles locales de npm y GitHub. La ampliación reveló un contrato de OpenCode que enumeraba diez roles. Se agregó el contrato del undécimo y se conservó la comparación de todos los permisos. |
| Nuevas pruebas | Windows registró 407 aciertos, cuatro omisiones y el contrato pendiente. Linux registró 601 aciertos, una omisión y dos fallos, el contrato y una ejecución del medidor. Las 39 pruebas de contrato, medidor y transiciones pasaron después en Linux con el directorio temporal en memoria. |
| Node en Windows | Con Node 24 en serie pasaron 53 pruebas, quedó una omitida y fallaron nueve cierres de perfil del navegador. Se recuperaron las otras cuatro incidencias iniciales. |

## Cierre de las regresiones

El último barrido en serie de Linux terminó con **69 aprobadas** en 266,41 s. El de Windows terminó con **69 aprobadas** en 448,88 s. Los resultados incluyen las particiones en serie de las dos iniciativas. La selección de Linux con las 39 pruebas del medidor, transiciones y contrato también pasó. Ninguno de estos ensayos modifica los umbrales de tiempo.

En Windows se repitieron 52 pruebas de Kairos, proceso de cierre, actividad de OpenCode y contrato. Pasaron 49 en el primer intento. Para las dos pruebas de Kairos se adelantó el inicio de PowerShell al montaje del servidor simulado. La lectura de permisos se sigue haciendo con los archivos de prueba presentes, dentro de la petición. Pasaron ambas. Se mantuvieron el límite de diez segundos y las comprobaciones de permisos y retirada de archivos temporales.

El cierre sin identificador de sesión cargaba el almacenamiento antes de saber si había trabajo. Se retrasó la carga en la entrada de línea de comandos. La regresión comprueba cuatro entradas sin identificador válido y una con identificador válido. En Windows, sin otras suites en marcha, pasaron esta prueba y las dos de limpieza de procesos. Una ejecución simultánea con el navegador agotó el presupuesto original de 800 ms. En cinco lanzamientos de Python con un programa vacío se observaron entre 232 y 596 ms. La carga simultánea sigue siendo un riesgo de latencia.

El linter repetía recorridos del árbol de sintaxis para encontrar los alias antes de revisar las llamadas. Ahora registra ambos durante el mismo recorrido y conserva el reconocimiento de identificadores Unicode. La prueba nueva vio dos recorridos antes y uno después. Pasaron 160 pruebas de codificación y consistencia en Windows, incluidas las comprobaciones con cp1252 y ASCII. El perfil completo pasó de 23.889.590 llamadas en 42,79 s a 11.192.200 en 33,52 s. El análisis de llamadas a subprocesos bajó de 23,34 a 12,03 s. Son dos observaciones locales con carga variable. Ambas dieron 16 avisos y cero errores.

El control posterior de `0cdcb33` pasó en Linux con 373 pruebas aprobadas y dos omitidas, y en Windows con 54 aprobadas. Incluyó las rutas modificadas de cierre de sesión, el medidor y la comprobación de codificación según la selección de cada plataforma. Las selecciones comparten casos con los grupos anteriores. En una comprobación posterior de Node sobre selección de módulos y navegador en Linux pasaron nueve casos y se omitieron los nueve que necesitaban un ejecutable de navegador. Esos nueve se ejecutaron en Windows.

## Navegador en Windows

Edge dejó en uso archivos de su perfil temporal. Dos pruebas de diagnóstico con la salida convencional de Chromium se interrumpieron al quedar esperando el cierre del navegador. La variante que funcionó usa el navegador sin interfaz de Playwright y cierra su instancia después de leer el HTML local. Se conservaron las aserciones del archivo de pruebas local, los tres intentos máximos y el límite exterior de 30 segundos por intento. Los 12 casos del archivo pasaron en 102,4 s, sin omisiones. Esta es evidencia de Chromium. La comprobación humana de NVDA con Edge sigue pendiente.

Para repetir la variante, hacer que Node pueda resolver el módulo `playwright` instalado para las pruebas. Configurar `CUSTOM_AGENTS_TEST_BROWSER_DRIVER=playwright` y `CUSTOM_AGENTS_TEST_BROWSER` con la ruta del ejecutable de Chromium Headless Shell de esa instalación. Ejecutar `node --test --test-concurrency=1 tests/artifact-dom-security.test.mjs`. La vía habitual sigue disponible sin esas variables. Solo se usa el navegador durante la prueba. El plugin instalado no adquiere una dependencia de Playwright.

## Lectura del resultado

Se ejecutaron las dos suites completas por particiones. Cada fallo de las primeras pasadas cuenta con una comprobación posterior aprobada. Las omisiones se conservan. El resultado es una ejecución con recuperaciones y cambios de entorno. No se dispone de una pasada íntegra sin fallos de principio a fin sobre un único commit final.

El [análisis del sistema](revision-sistema.md) explica las ampliaciones de producto y la [medición de Inicio](p01.md) distingue entre sondeo, caché y retraso observado. Para las pruebas de servicios reales y las pruebas manuales hay registros independientes.
