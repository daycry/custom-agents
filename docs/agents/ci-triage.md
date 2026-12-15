# ci-triage

Usa este agente cuando una matriz de integración continua da resultados contradictorios.
Su ficha identifica la menor reproducción que separa dos causas posibles y el conjunto
que debe repetirse para comprobar la corrección. La ficha se devuelve en la conversación.

**Ejemplo de uso**

> Diagnostica esta matriz de CI. Los dos trabajos validan la misma revisión. Windows
> declara dos fallos en 120 casos y Linux pasa los 120. El reintento de Windows contiene
> un solo caso. Indica qué sigue abierto y qué repetir.

Adjunta los recuentos de colección y las rutas de los XML locales. El agente usa
[suite-evidence](../../skills/suite-evidence/SKILL.md) para conservar los casos omitidos
en el reintento y el método de análisis de causa para separar hipótesis de hechos.
Sin XML, registra el alcance documentado y las lagunas. Un éxito posterior no elimina
el historial del primer fallo. Las tareas de corrección vuelven al implementador y las
pruebas de interfaz a [QA](qa.md).
