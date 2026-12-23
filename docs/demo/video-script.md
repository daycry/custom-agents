# Guion de grabación de la demo de Custom Agents

[English](../en/demo/video-script.md) · **Español**

**Duración** 60 segundos · **Idioma del vídeo** inglés

Usa el proyecto ficticio de pedidos de [scripts/demo/fixture](../../scripts/demo/fixture). Muestra un terminal limpio con un prompt genérico. Oculta los datos de la cuenta, las notificaciones y las rutas locales. Mantén el rótulo **Illustrative** en la petición inicial y **Captured output** en las seis escenas reproducidas desde el proyecto ficticio.

| Tiempo | Qué se muestra | Narración o rótulo (en inglés en el vídeo) |
|---|---|---|
| 00–07 | `/custom-agents:pm-cycle Add CSV export for orders` | «Empieza con una petición pequeña: exportar a CSV.» |
| 07–15 | Criterios de aceptación en `spec.md` | «Acuerda el orden de la cabecera y conserva las comas y las comillas de las notas.» |
| 15–25 | Tabla de presupuesto y veredicto go en `evaluation.md` | «Estima horas, euros y tokens para que el responsable decida si sigue adelante.» |
| 25–34 | Plan aprobado y estados iniciales de las tareas | «Aprueba el plan y registra la exportación y la revisión como tareas separadas.» |
| 34–43 | El gap y el veredicto de la primera revisión | «La revisión pide comprobar el campo entrecomillado leyéndolo de vuelta.» |
| 43–54 | Seguimiento de la revisión, comprobación real del CSV y código de salida del linter del ledger | «El lector de CSV recupera la nota original. La comprobación del ledger también pasa.» |
| 54–60 | La fila de la iniciativa en `/custom-agents:roadmap-status` | «El roadmap lee el ledger de tareas y muestra dos de dos tareas completas.» |

Revisa la grabación, los rótulos y los metadatos antes de compartirla. El CSV y la salida de los scripts se pueden capturar sin arrancar un modelo ni contactar con ningún servicio.

## Reproducir el SVG en local

Ejecuta estas órdenes desde la raíz del repositorio con Python:

```sh
python scripts/demo/capture.py
python scripts/demo/render_terminal_svg.py scripts/demo/demo-script.json -o docs/demo/demo.svg
```

La [transcripción de origen](../../scripts/demo/demo-script.json) incluye fragmentos del proyecto ficticio, la salida de la comprobación del CSV y el título y los totales de la iniciativa, leídos del JSON del dashboard. El script de captura y la cinta de VHS añaden `ledger-lint exit status: 0` después de una ejecución correcta. El linter escribe su propio resumen en español, que la escena omite.

## Regenerar el vídeo

Ejecuta desde la raíz del repositorio, con Python, Bash, VHS, ttyd y FFmpeg disponibles. En Windows, usa el Bash de Git for Windows e instala las herramientas de grabación con WinGet.

```powershell
winget install --id charmbracelet.vhs -e
winget install --id tsl0922.ttyd -e
winget install --id Gyan.FFmpeg.Essentials -e
```

En macOS o Linux, usa `brew install vhs` o instala VHS, ttyd y FFmpeg desde los paquetes de tu distribución. VHS usa Chrome o Chromium para dibujar el terminal. Si las herramientas de grabación no están en el `PATH`, define `DEMO_TOOLS_PATH` con sus carpetas, separadas por `;` en Windows o por `:` en macOS y Linux. [Instrucciones de instalación de VHS](https://github.com/charmbracelet/vhs#installation)

```sh
python scripts/demo/record.py
```

El grabador ejecuta [la cinta](demo.tape) en una copia temporal del proyecto ficticio y guarda `custom-agents-demo.mp4` y `custom-agents-demo.gif` en `dist/demo/`. VHS conserva el acceso al perfil de quien lo lanza para usar su navegador, y arranca Bash sin ficheros de inicio. Mientras la grabación está oculta, la cinta asigna al shell una carpeta personal temporal y pone un prompt genérico. Git ignora `dist/demo/`. Antes de publicar los ficheros en local, el grabador comprueba que existen los dos, que el GIF no está vacío y que el MP4 pesa más de 100 KB y menos de 20 MB.
