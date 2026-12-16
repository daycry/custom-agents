---
name: suite-evidence
description: >
  Concilia informes JUnit XML locales por plataforma y partición con sus reintentos.
  Distingue fallos abiertos, recuperados, omitidos e informes incompletos sin volcar mensajes.
  Úsala cuando el usuario diga "concilia estos JUnit", "resume reintentos de la suite"
  o "compara los resultados de Windows y Linux".
---

# Evidencia de suites

Pide el número de casos esperados por destino solo si el plan, el trabajo de CI y la
colección de pruebas no lo aportan. Una selección parcial debe identificarse como tal.
Separa cada entorno, versión, perfil y partición. No sumes dos informes de la misma
ejecución ni mezcles revisiones del código. Si el código cambió, abre otra comparación.

## Uso

Desde la carpeta de la skill, con Python 3 y rutas de los informes locales:

```text
python scripts/suite_evidence.py --expect win=50 --expect linux=51 --report win=win.xml --report linux=linux.xml --retry win=retry.xml
```

Para generar las entradas o investigar un resultado incompleto, lee el
[contrato de informes](references/reports.md). La herramienta analiza informes existentes.
El ejecutor de cada proyecto decide qué pruebas se lanzan. Si falta el script, informa de
la limitación y conserva por separado los recuentos de origen.

## Decidir si repetir

Añade `--diagnose` para recibir una acción por destino. Ante una regresión, compara los dos
informes y aísla qué cambió. Si se repite el estado del fallo, busca una prueba que distinga
dos causas. Tras dos reintentos efectivos de un caso aún abierto, detén las repeticiones
y entrega la evidencia al responsable. La herramienta solo lee informes y conserva el
veredicto original. Consulta el contrato para interpretar los recuentos.

Con `--next` obtienes hasta diez casos prioritarios por destino, con sus tres últimas
observaciones efectivas y los reintentos que quedan. Se puede combinar con `--diagnose`.
Si un caso alterna entre éxito y fallo, compara sus condiciones con las de una ejecución
estable antes de decidir el siguiente experimento. Un caso agotado se entrega al responsable
aunque otros del mismo destino sigan teniendo margen.

Con `--compare`, compara el mismo identificador en destinos de la misma revisión y alcance.
`divergent` indica fallo y éxito limpio en destinos distintos. Sin éxito limpio,
`shared` requiere al menos dos destinos con fallo. El resto queda como `insufficient`.
La salida cuenta todos los casos abiertos y muestra diez por identificador. Los casos
ausentes, omitidos y recuperados se distinguen. Cada destino conserva su veredicto.

## Interpretación

- Salida 0 y `passed` requieren todos los destinos con el recuento previsto y casos aprobados.
- Salida 1 distingue `failed`, `incomplete` y `recovered`. Revisa cada destino aunque el estado
  global solo muestre el más grave. Un caso recuperado merece una explicación.
- Salida 2 y `invalid` indican evidencia ilegible, ambigua o incompatible. Corrige la entrada.
- Conserva las huellas SHA-256, el alcance y las omisiones. Los identificadores abreviados
  sirven para correlación local. No publiques los XML, las rutas locales ni los mensajes.
- `unit-tests` trata la cobertura, `qa` conserva su veredicto E2E y `ci-triage` decide
  cómo priorizar las incidencias de la matriz. El resultado nunca actualiza un ledger.

### Racionalizaciones que NO valen

| Excusa que el modelo se da | Por qué no vale | Qué hacer en su lugar |
|---|---|---|
| «La segunda ejecución pasó» | Puede abarcar menos casos. | Concilia por destino y caso. |
| «El informe no contiene errores» | Puede faltar una partición entera. | Declara el alcance esperado antes de leer informes. |
| «Pasó en Linux» | Windows tiene su propia evidencia. | Conserva los destinos separados. |
