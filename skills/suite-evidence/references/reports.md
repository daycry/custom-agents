# Contrato de informes de pruebas

Recoge un XML por partición. Conserva junto a él la revisión, versión del runtime, sistema,
comando, código de salida y momento de la ejecución. El script no ejecuta pruebas ni puede
deducir estos datos de un XML. Si el proceso acabó con error de infraestructura, consígnalo
aunque el XML declare éxitos.

```text
python -m pytest tests --junitxml=primera.xml
python -m pytest tests --lf --junitxml=repeticion.xml
```

Usa el segundo comando solo para repetir fallos de la primera pasada en el mismo entorno
y con el mismo conjunto de fuentes. En Node, cuando el ejecutor instalado ofrezca JUnit,
comprueba primero la estructura del XML. El lector admite `testsuite` y `testsuites`,
incluidas suites anidadas. Los recuentos declarados de errores, fallos, omisiones y casos
deben cuadrar con los casos presentes. Se rechazan extensiones de resultado ambiguas.

El identificador combina los nombres de suites ascendentes, `classname` y `name`.
Usa nombres estables en las repeticiones. Un caso duplicado en un informe o nuevo en un
reintento impide conciliar. Un reintento parcial conserva los casos que no contiene.
Los reintentos se aplican por orden. Una omisión nunca resuelve un fallo. Un resultado
posterior fallido reabre el caso. Si una omisión intermedia da paso a otro éxito,
se conserva el antecedente de fallo. Las cifras de los informes de origen se conservan.

Cada `--expect` especifica un identificador breve sin datos personales y un total positivo,
obtenido de la colección independiente. Usa distintas etiquetas para fragmentos de una
misma plataforma. Los totales no demuestran por sí solos que el universo sea el correcto.
La herramienta limita la entrada a 32 destinos, 64 informes UTF-8, 16 MiB por XML y 32 MiB
en conjunto, 100.000 casos por informe y 50 identificadores abiertos por destino en la
salida. Las huellas de los informes incluyen los bytes originales. Usa solo archivos
locales explícitos del trabajo analizado.
