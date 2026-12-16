# Consola en Chromium · 15 de diciembre de 2026

Playwright con un trabajador, recursos del repositorio y respuestas simuladas locales. Se conserva el último resultado de cada caso. La primera pasada dio 42 correctos y cuatro fallos de E2E-09 al buscar la ayuda dentro de un menú cerrado. Se repitió E2E-09 entrando por el botón de navegación en anchos de 760 y 640 píxeles. La prueba de sondeo adicional reprodujo nueve peticiones antes de cuatro segundos antes del ajuste.

E2E-01 a E2E-08 se ejecutaron antes del cambio de frecuencia de Inicio. El reloj virtual del nuevo escenario comprueba la cadencia y la actualización manual. Los recorridos de teclado cubren el diálogo de ayuda, Escape, la recuperación del foco y la navegación en ambos temas. Al recorrido inicial se añadió el zoom nativo que se detalla al final. El caso adicional P-01 con 750 ms de espera pasó junto con los otros doce casos de E2E-09.

| Caso | Último resultado | Duración (ms) |
|---|---|---:|
| E2E-01 · CA-01 · muestra la hora de lectura local y su edad | passed | 21977 |
| E2E-01 · CA-04 · cada fila identifica su fuente con una ruta relativa | passed | 12136 |
| E2E-01 · CA-03 · un refresco fallido conserva la lectura anterior | passed | 14269 |
| E2E-01 · CA-02 · identifica el recorte con su código | passed | 10004 |
| E2E-02 · CA-05..CA-08 · abre la vigente desde la sucesión y muestra las citas exactas | passed | 12817 |
| E2E-02 · CA-05 y CA-07 · declara la ausencia de curación y citas en legacy | passed | 9934 |
| E2E-02 · CA-08 · el detalle extenso respeta el tope y anuncia el recorte | passed | 11792 |
| E2E-03 · CA-08 · señales y nota única de consumo por ficha | passed | 4654 |
| E2E-03 · T-03 · las filas muestran y anuncian los cuatro resultados | passed | 5346 |
| E2E-03 · T-03 · Tab, Enter y Escape controlan la leyenda | passed | 5056 |
| E2E-03 · T-03 · un segundo Enter pliega la leyenda y conserva el foco | passed | 3717 |
| E2E-03 · T-04 · los resultados de hooks llegan del almacén a la línea de actividad | passed | 5304 |
| E2E-04 · CA-09 · abre la T-03 de 2026-12-02-beta | passed | 4032 |
| E2E-04 · CA-09 · abre la T-03 de 2026-12-01-alpha | passed | 5361 |
| E2E-04 · CA-10 · un plan sin identificar no ofrece Ver tarea | passed | 4773 |
| E2E-04 · CA-11 · un fichero ilegible avisa sin mostrar bloque | passed | 4716 |
| E2E-04 · CA-11 · un fichero ausente o vacío no muestra bloque ni aviso | passed | 6986 |
| E2E-05 · CA-05 · Inicio y Sesiones muestran el mismo recuento con su mínimo | passed | 4039 |
| E2E-05 · CA-06 · los dos bloques llevan sus títulos llanos | passed | 3302 |
| E2E-05 · CA-07 · el vacío por filtro no invita a abrir sesión y Quitar filtro devuelve el foco | passed | 3893 |
| E2E-05 · CA-25 · con 30 externas el primer bloque es el propio y los ID van plegados | passed | 5424 |
| E2E-06 · CA-12 · sin servicios declarados | passed | 4230 |
| E2E-06 · CA-12 · servicios desactivados | passed | 4066 |
| E2E-06 · CA-12 · configuración ilegible con Reintentar lectura y sin invitación a conectar | passed | 4731 |
| E2E-06 · CA-13 · la tarjeta task.read, la ayuda y el borrador sin envío | passed | 4992 |
| E2E-07 · CA-15 · título y tres grupos con sus nombres exactos | passed | 3348 |
| E2E-07 · CA-16 · ámbito, entorno, tipo y buscador se combinan y Quitar filtros restablece | passed | 3101 |
| E2E-07 · CA-17 · el conflicto muestra las dos procedencias junto al nombre | passed | 3216 |
| E2E-07 · CA-18 · un catálogo ilegible no se confunde con un filtro vacío y se vuelve a consultar | passed | 3620 |
| E2E-08 · CA-24 · ayuda por teclado, Escape y navegación | passed | 3715 |
| E2E-08 · T-07 · overview muestra la hora de cartera | passed | 3042 |
| E2E-08 · T-07 · plans muestra la hora de cartera | passed | 3528 |
| E2E-08 · T-07 · Actividad deja de mostrar la hora de Planes | passed | 4854 |
| E2E-08 · T-07 · Integraciones deja de mostrar la hora de Planes | passed | 4041 |
| E2E-08 · T-07 · Capacidades deja de mostrar la hora de Planes | passed | 4359 |
| E2E-09 · Memoria y ayuda por teclado · light · 1000 | passed | 10815 |
| E2E-09 · Memoria y ayuda por teclado · light · 760 | passed | 4396 |
| E2E-09 · Memoria y ayuda por teclado · light · 640 | passed | 4422 |
| E2E-09 · Memoria y ayuda por teclado · dark · 1000 | passed | 3931 |
| E2E-09 · Memoria y ayuda por teclado · dark · 760 | passed | 5728 |
| E2E-09 · Memoria y ayuda por teclado · dark · 640 | passed | 7611 |
| E2E-09 · T-06 · abrir el detalle lleva el foco a su encabezado | passed | 7178 |
| E2E-09 · T-06 · Escape cierra el detalle y devuelve el foco | passed | 5576 |
| E2E-09 · T-06 · Escape devuelve el foco tras un reintento fallido | passed | 4396 |
| E2E-09 · T-20 · la elegida lleva aria-current y cada nombre incluye título, entorno, estado y antigüedad | passed | 4123 |
| E2E-09 · T-20 · un sondeo que renueva la lista deja el foco en la tercera conversación sin desplazar la página | passed | 4204 |
| P-01 · Inicio limita el sondeo sin duplicar la carga inicial | passed | 5667 |

## Capturas

- [E2E-03-actividad](capturas/E2E-03-actividad.png)
- [E2E-05-30-externas](capturas/E2E-05-30-externas.png)
- [E2E-06-ayuda-y-borrador](capturas/E2E-06-ayuda-y-borrador.png)
- [E2E-07-grupos](capturas/E2E-07-grupos.png)
- [E2E-08-ayuda](capturas/E2E-08-ayuda.png)
- [memoria-dark-640](capturas/memoria-dark-640.png)
- [memoria-light-1000](capturas/memoria-light-1000.png)

## Zoom nativo y teclado · T-29

Chromium 153.0.8010.12 en Windows. El [recorrido](zoom.mjs) crea un perfil temporal vacío. Una extensión de prueba cambia el zoom real de la pestaña. La API del navegador confirma el factor y el recorrido verifica el ancho de la página y la escala efectiva. El servidor simulado devuelve únicamente recursos locales y datos de prueba.

Desde la raíz, ejecuta `node docs/roadmap/2026-12-09-memoria-visible/testing/zoom.mjs RUTA`, donde `RUTA` contiene la instalación de Playwright con Chromium completo. El directorio de resultados predeterminado es `.pytest_cache/t48-zoom`. El primer paso abre Memoria. Tab recorre los controles y Enter selecciona cada destino. En pantalla estrecha se abre antes el menú. En la ayuda, Tab mantiene el foco en el diálogo y Escape lo devuelve al botón que lo abrió.

Las columnas indican los controles visibles medidos al llegar a cada vista. Cada celda corresponde a una navegación correcta. En las 36 comprobaciones no hubo desbordamiento horizontal ni intersecciones entre los controles medidos. Los tres tamaños de página son 1000 × 840, 760 × 840 y 640 × 420 píxeles CSS. El último corresponde a una ventana de contenido de 1280 × 840 al 200 %.

| Vista | Claro 1000 | Oscuro 1000 | Claro 760 | Oscuro 760 | Claro 200 % | Oscuro 200 % |
|---|---:|---:|---:|---:|---:|---:|
| Sesiones | 21 | 21 | 12 | 12 | 10 | 12 |
| Actividad | 16 | 16 | 7 | 7 | 7 | 7 |
| Integraciones | 16 | 16 | 7 | 7 | 7 | 7 |
| Capacidades | 19 | 19 | 10 | 10 | 6 | 10 |
| Memoria | 18 | 18 | 9 | 9 | 9 | 9 |
| Cómo empezar | 7 | 7 | 7 | 7 | 7 | 7 |

Se revisaron capturas de la paleta corregida en T-49. La comprobación geométrica cubre botones y campos en estas vistas sintéticas. La valoración humana de densidad y legibilidad de M-02 y el recorrido con NVDA y Edge son independientes.

- [Integraciones · 1000](capturas/zoom-light-1000-integrations.png)
- [Actividad · 1000](capturas/zoom-dark-1000-activity.png)
- [Sesiones · 760](capturas/zoom-light-760-sessions.png)
- [Capacidades · 760](capturas/zoom-dark-760-catalog.png)
- [Ayuda · 200 %](capturas/zoom-light-640-help.png)
- [Memoria · 200 %](capturas/zoom-dark-640-memory.png)
