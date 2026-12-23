# Validación del adaptador `kairos` contra kairos-mem 1.0.0 (T-33)

**Veredicto: INCOMPLETO, sin fallos y con una comprobación pendiente.** El 2026-12-23, sobre el commit `f9e31ee`, 15 de las 16 comprobaciones salieron correctas. Falta la publicación de documentos curados, porque la credencial de prueba no tiene el permiso `publish`.

Iniciativa: [`tasks.md`](../tasks.md), tarea T-33.

## Qué se validó

| Pieza | Versión |
|---|---|
| Adaptador `kairos` | Commit `f9e31ee` de `feat/kairos-cliente` |
| kairos-mem | 1.0.0 publicado, tag `kairos-mem--v1.0.0`, commit `9fce5a3703de0d6c2f55dcc27feb529c0cc97e34` |
| Contrato de la CLI | `contracts/cli/v1` de `https://github.com/daycry/kairos-mem` en ese commit: 21 ficheros copiados, con su sha256 en [`PROCEDENCIA.json`](../../../../skills/knowledge-services/scripts/fixtures/kairos_mem_cli_v1/PROCEDENCIA.json) |
| Servidor | Kairos 0.5.0, en local, con un proyecto de prueba |

Imágenes del servidor, las mismas en todas las pasadas del 2026-12-23 (comprobadas con `docker inspect`):

- `ghcr.io/daycry/kairos:0.5.0-api@sha256:bbdce63ea26283a0f255175971fc2e207dfdb380fd9e77e7d942ab1c58f99759`
- `ghcr.io/daycry/kairos:0.5.0-mcp@sha256:8721af4a37a949981394d37e2df669f25a74a27370e970d62daa8975315e22cf`
- `ghcr.io/daycry/kairos:0.5.0-web@sha256:d4a863bfd5889e595f468e302b29ddd887d714d197cdd4545d3a6c7167dd8c96`
- `ghcr.io/daycry/kairos:0.5.0-postgres@sha256:4d754f16de290047bae8f7558c30f8406c95aaaf60bcadc9f68823f319e4ba5e`
- `ghcr.io/daycry/kairos:0.5.0-inference@sha256:4436ea42e75f23272017ae26d0af0be20585d10b3ac61b44ab8351df01873a0d`

## Cómo se ejecutó

```bash
KAIROS_IT_URL=<URL local de Kairos> \
KAIROS_IT_PROJECT=<proyecto de prueba> \
KAIROS_IT_MEM_BIN=<ruta de kairos-mem.mjs> \
KAIROS_IT_MEM_KEY_FILE=<fichero de la clave> \
python tests/integration/kairos-it.py --fase delegacion
```

El arnés usa hogar, estado y proyecto temporales. Lee la credencial de un fichero y la pasa solo en el entorno del proceso hijo.

## Resultado

- Línea final: `INCOMPLETO 15 comprobaciones, 0 fallos, 1 sin comprobar`. El 15 cuenta solo las correctas; la fase define 16.
- Código de salida: 3, que significa que nada falló pero algo quedó sin comprobar.
- Nonce: `f6a7cc65a3c74aa8b20709ab5c154d96`.
- Datos creados: dos eventos de prueba, retirados con una lápida.

| # | Comprobación | Resultado |
|---|---|---|
| 1 | Negociación de versión: contratos `cli` 1 y `memory` 1 | OK, kairos-mem 1.0.0 |
| 2 | Sin enlace, `/doctor` pide enlazar; su orden enseña la vista previa y con `--yes` crea el enlace | OK |
| 3 | Salud sin sesión: pide `kairos-mem login` | OK |
| 4 | Salud con una credencial inválida | OK |
| 5 | Salud con sesión: las filas reflejan los permisos del servidor | OK, `read` y `write` |
| 6 | Caducidad leída de `expires_at` | OK, caduca en 5 días |
| 7 | Lectura con `search` | OK |
| 8 | Hito entregado y repetido: mismo recibo, versión 1 | OK |
| 9 | Hito entregado con la captura de kairos-mem apagada | OK |
| 10 | Proyecto distinto: no se envía nada | OK |
| 11 | Recurso distinto: no se envía nada | OK |
| 12 | La salida 64 nombra sus causas | OK |
| 13 | Sesión que kairos-mem no vio: `session_captured: null` | OK |
| 14 | Documento curado: publicar, repetir, verificar y retirar | **SIN COMPROBAR**: falta el permiso `publish` |
| 15 | Servidor caído: error transitorio y el sobre sigue en la cola | OK |
| 16 | La credencial no aparece en salidas ni ficheros | OK |

La CI de Linux sobre el mismo commit terminó en verde (run 51269665755): 20.296 pruebas correctas en la tanda principal y 106 en la tanda en serie. No incluye esta fase, que necesita un servidor y una credencial.

## Pasada con kairos-mem 1.3.0

La 1.3.0 se publicó el 2026-12-23 y es la versión que instalarán los usuarios. La fase se ejecutó ese día una vez en cada idioma, con el mismo servidor y el mismo adaptador que con la 1.0.0.

- **Versión:** tag `kairos-mem--v1.3.0`, commit `998b1a1876fc50c2a59ddf4abdcb560544cf09d2`.
- **Contratos:** entre los dos tags solo cambian los README de `contracts/`. Los esquemas, los ejemplos y `exit-codes.json` son iguales, así que las copias del repositorio siguen siendo las de la 1.0.0.

| `KAIROS_MEM_LANG` | Llamadas a kairos-mem en ese idioma | Resultado | Salida | Nonce |
|---|---|---|---|---|
| `es` | 65 | 15 correctas, 0 fallos, 1 sin comprobar | 3 | `21eb405dc93547aaa2f7b215b6c6afa7` |
| `en` | 65 | 15 correctas, 0 fallos, 1 sin comprobar | 3 | `77444cba2679483ab7920650e800e966` |

La comprobación pendiente es la misma que con la 1.0.0: `documento_curado`. Los eventos de prueba se retiraron con una lápida; el arnés cuenta como fallo cualquier resto.

El arnés borraba `KAIROS_MEM_LANG` antes de llamar a kairos-mem. Se corrigió para estas pasadas, y una sonda anotó el idioma que recibió cada proceso.

## Diferencias con el doble local y su corrección

Contra kairos-mem real, la primera versión del arnés dio 11 fallos en 15 comprobaciones. Estas son las diferencias encontradas en el doble y en el adaptador, corregidas en `3127e07`:

| Diferencia | Corrección |
|---|---|
| El remedio citaba `kairos-mem link`, que no existe | Usa `kairos-mem setup`, primero con vista previa |
| `permissions: null` se mostraba como falta de acceso | Se muestra como «sin comprobar» y se consulta `status --online` |
| Sin enlace se pedía iniciar sesión, y esa orden falla | Primero el enlace y después `login` |
| La captura apagada en kairos-mem degradaba los hitos | La fila «captura» depende solo del permiso `write` |
| La salida 64 culpaba al plugin y lanzaba una excepción | El mensaje nombra las causas y el sobre queda en la cola |
| `quota_exceeded` perdía su código y bloqueaba las lecturas | Conserva el código y solo detiene las escrituras |
| El doble daba respuestas que el contrato no permite | Valida cada respuesta contra los esquemas copiados |

La revisión posterior encontró más defectos, corregidos en dos rondas:

| Ronda | RED | GREEN | Qué cambió |
|---|---|---|---|
| Inicial | `ae96225` | `3127e07` | Las siete diferencias de la tabla anterior |
| fix1 | `5549360` | `28053b3` | `/doctor` no consulta servidores sin autorizar; el remedio ya no lleva `--yes`; los rechazos se cuentan con su causa; el arnés sale con 3 si algo queda sin comprobar |
| fix2 | `1e1297a` | `a5092b1` | Los remedios no copian texto ajeno; la entrega comprueba el enlace antes de salir y, si no coincide, no envía nada: el hito se queda en local o en la cola y se reintenta en la siguiente sincronización |

El tercer intento de revisión terminó sin hallazgos Critical ni Important. Dejó 10 Minor: 3 de textos y declaración de ficheros, ya corregidos, y 7 anotados como deuda en `tasks.md`.

## Límites conocidos

- **Publicación de documentos curados:** sin comprobar contra el servidor real. Hay que repetir la fase con una credencial que tenga `publish`.
- **Instalación desde el marketplace:** no se ejecutó.
- **`kairos-mem login`:** no se completó ningún inicio de sesión. La fase usa una credencial por variables de entorno, así que tampoco cubre la caducidad de una sesión iniciada con esa orden.
- **`quota_exceeded`:** no se provocó en el servidor real; se probó con una respuesta válida según el contrato publicado.
