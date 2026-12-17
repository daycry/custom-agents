# Historial de ejecución — kairos-cliente

## Archivado 2026-12-17 — Revisión de dos lentes — intento 1: Fase 3 (T-06, T-07) - 3 Important de recertify en T-06 y 1 Minor al fix1 (T-06, T-07) (bytes sin cambios)

SHA-256 del bloque: `5d09faefbd756e73fc8fe3ff143bed5a60c11d4aaada8e18b5778509b2057e3d`.

## Revisión de dos lentes — intento 1: Fase 3 (T-06, T-07) - 3 Important de recertify en T-06 y 1 Minor al fix1 (T-06, T-07)

**Veredicto del plugin**: gaps (T-06)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-06","T-07"],"hallazgos":[{"correccion":"fix1","estado":"pendiente","evidencia":"knowledge-curation.py:432-455,758; curator-gate.py:175-194 (sonda kc/f3rev1 P1)","gap":"los rechazos de ya tiene recibo y editada tras su recibo solo existen en recertify; un candidato escrito a mano en pending con el sha nuevo pasa el gate y apply y deja dos recibos, asi una edicion manual sale recertificada sin senal al curador (CWE-863)","grado":"Important","id":"H1","origen":["C"],"reclasificado_desde":null,"tareas":["T-06"]},{"correccion":"fix1","estado":"pendiente","evidencia":"knowledge-curation-rules.py:254-271; knowledge-curation.py:446-450 (sonda P2)","gap":"el frontmatter del candidato no esta atado al de la entrada aprobada: el curador juzga unas fuentes y tags y el recibo certifica las originales; propose anade content_origin agent y proposed_by recertify aunque la entrada la escribiera una persona (CWE-345)","grado":"Important","id":"H2","origen":["C"],"reclasificado_desde":null,"tareas":["T-06"]},{"correccion":"fix1","estado":"pendiente","evidencia":"curator-gate.py:139,181-183; knowledge-curation.py:620-622 (sonda P3)","gap":"con CRLF el gate lee el candidato en texto y la entrada en binario: el gate rechaza lo que apply acepta, asi que recertify no se puede usar en Windows con autocrlf; el candidato mezcla LF y CRLF","grado":"Important","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-06"]},{"correccion":"fix1","estado":"pendiente","evidencia":"knowledge-curation.py:589-593; kairos.py:52","gap":"el recibo se ata a los bytes del arbol de trabajo: la misma entrada con otro final de linea da changed_after_certification y el aviso remite a recertify, sin salida","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-06","T-07"]}],"id":"R1:T-06,T-07","intento":1,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-06":"con-hallazgos","T-07":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"recertify toca la curacion y los recibos (ADR-018); la cabecera de la fase declaraba A + B"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"43eea2b..d503183"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | los rechazos de ya tiene recibo y editada tras su recibo solo existen en recertify; un candidato escrito a mano en pending con el sha nuevo pasa el gate y apply y deja dos recibos, asi una edicion manual sale recertificada sin senal al curador (CWE-863) (C) | T-06 | pendiente: fix1 | knowledge-curation.py:432-455,758; curator-gate.py:175-194 (sonda kc/f3rev1 P1) |
| 2 | Important | el frontmatter del candidato no esta atado al de la entrada aprobada: el curador juzga unas fuentes y tags y el recibo certifica las originales; propose anade content_origin agent y proposed_by recertify aunque la entrada la escribiera una persona (CWE-345) (C) | T-06 | pendiente: fix1 | knowledge-curation-rules.py:254-271; knowledge-curation.py:446-450 (sonda P2) |
| 3 | Important | con CRLF el gate lee el candidato en texto y la entrada en binario: el gate rechaza lo que apply acepta, asi que recertify no se puede usar en Windows con autocrlf; el candidato mezcla LF y CRLF (B) | T-06 | pendiente: fix1 | curator-gate.py:139,181-183; knowledge-curation.py:620-622 (sonda P3) |
| 4 | Minor | el recibo se ata a los bytes del arbol de trabajo: la misma entrada con otro final de linea da changed_after_certification y el aviso remite a recertify, sin salida (B) | T-06, T-07 | pendiente: fix1 | knowledge-curation.py:589-593; kairos.py:52 |

Selección (`review-lens-select`, `43eea2b..d503183`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 3 Important, 1 Minor. Por tarea: T-06 con hallazgos, T-07 limpia.
<!-- fin del registro de revisión -->


## Archivado 2026-12-17 — Revisión de dos lentes — intento 2: Fase 3 (T-06, T-07) - fix1 verificado; 0 Critical ni Important; 3 Minor a deuda en el cierre transversal (T-06, T-07) (bytes sin cambios)

SHA-256 del bloque: `bf467933a66a7db0afdc818a4a87fc980758951e7849ea53c98f9f1ab5385d0e`.

## Revisión de dos lentes — intento 2: Fase 3 (T-06, T-07) - fix1 verificado; 0 Critical ni Important; 3 Minor a deuda en el cierre transversal (T-06, T-07)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-06","T-07"],"hallazgos":[{"correccion":"deuda con destino T-32","estado":"deuda","evidencia":"curator-gate.py:140; knowledge-curation-rules.py:303 (sonda kc/f3rev2 P6)","gap":"con un CR suelto en el cuerpo el gate (modo texto) y apply (solo CRLF) vuelven a divergir: falla del lado seguro pero la entrada no puede recertificarse por el gate","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-06"]},{"correccion":"deuda con destino T-32","estado":"deuda","evidencia":"kairos.py:652-655,1337,2313 (sonda K1)","gap":"el adaptador kairos solo acepta la huella normalizada mientras el curador acepta tambien la cruda: un recibo crudo de una entrada CRLF o con BOM da aviso sin recibo valido; hoy latente","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-06"]},{"correccion":"deuda con destino T-32","estado":"deuda","evidencia":"knowledge-curation-rules.py:305; knowledge-local.py:103 (sonda P8)","gap":"el frontmatter se compara ya parseado: una clave duplicada o un comentario en un candidato escrito a mano pasan el gate y apply y el curador ve metadatos que no son los de la entrada, sin cambiar la entrada ni su recibo (CWE-436)","grado":"Minor","id":"H3","origen":["C"],"reclasificado_desde":null,"tareas":["T-06"]}],"id":"R2:T-06,T-07","intento":2,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-06":"limpia","T-07":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"recertify toca la curacion y los recibos (ADR-018)"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"427b4e8..ec4ac43"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | con un CR suelto en el cuerpo el gate (modo texto) y apply (solo CRLF) vuelven a divergir: falla del lado seguro pero la entrada no puede recertificarse por el gate (B) | T-06 | deuda aceptada: deuda con destino T-32 | curator-gate.py:140; knowledge-curation-rules.py:303 (sonda kc/f3rev2 P6) |
| 2 | Minor | el adaptador kairos solo acepta la huella normalizada mientras el curador acepta tambien la cruda: un recibo crudo de una entrada CRLF o con BOM da aviso sin recibo valido; hoy latente (B) | T-06 | deuda aceptada: deuda con destino T-32 | kairos.py:652-655,1337,2313 (sonda K1) |
| 3 | Minor | el frontmatter se compara ya parseado: una clave duplicada o un comentario en un candidato escrito a mano pasan el gate y apply y el curador ve metadatos que no son los de la entrada, sin cambiar la entrada ni su recibo (CWE-436) (C) | T-06 | deuda aceptada: deuda con destino T-32 | knowledge-curation-rules.py:305; knowledge-local.py:103 (sonda P8) |

Selección (`review-lens-select`, `427b4e8..ec4ac43`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 3 Minor. Por tarea: T-06 limpia, T-07 limpia.
<!-- fin del registro de revisión -->


## Archivado 2026-12-17 — Revisión de dos lentes — intento 1: Fase 5 (T-13 a T-17 y T-34) - 2 Important en T-16, T-34 y T-17 y 5 Minor al fix1 (T-13, T-14, T-15, T-16, T-17, T-34) (bytes sin cambios)

SHA-256 del bloque: `0f5fa00b6a0d80e15f65b5ba365a7551b0f78d060f91e8ae436a749a427dfe01`.

## Revisión de dos lentes — intento 1: Fase 5 (T-13 a T-17 y T-34) - 2 Important en T-16, T-34 y T-17 y 5 Minor al fix1 (T-13, T-14, T-15, T-16, T-17, T-34)

**Veredicto del plugin**: gaps (T-16, T-17, T-34)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-13","T-14","T-15","T-16","T-17","T-34"],"hallazgos":[{"correccion":"fix1: category incondicional; temporal_projection desde el status de kairos-mem o anotado como dependencia de T-35","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:550,1719,1794","gap":"features sale de una clave local no declarada ni validada que nada produce; ademas Kairos confirma que no existe features.event_category: category va siempre en payload.category (Payload de origin/main), y temporal_projection debe venir de kairos-mem status (T-35)","grado":"Important","id":"H1","origen":["A"],"reclasificado_desde":null,"tareas":["T-16","T-34"]},{"correccion":"fix1","estado":"pendiente","evidencia":"agent-kits/shared/knowledge-curation-rules.py:19; confluence-scope.py:84","gap":"docs/knowledge/evidence/ guarda originales sin redactar y no esta en la exclusion fija de Confluence ni en el exclude de ejemplo: con include **/*.md el original se publica sin pasar por el curador (CWE-200, CWE-538)","grado":"Important","id":"H2","origen":["C"],"reclasificado_desde":null,"tareas":["T-17"]},{"correccion":"fix1 (desaparece con category incondicional)","estado":"pendiente","evidencia":"kairos.py:1719","gap":"se comprueba event_category in features sin mirar que sea una lista: un texto que lo contiene activa category","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-16"]},{"correccion":"fix1","estado":"pendiente","evidencia":"kairos.py:1697 (sonda f5rev1 test_zz_sonda_f5.py)","gap":"al anadir la seccion Relaciones un hito valido cerca del tope de content pasa a fallar del todo en vez de quedarse sin relaciones","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-34"]},{"correccion":"fix1","estado":"pendiente","evidencia":"scripts/episodic_relations.py:83; kairos.py:1667","gap":"toca envia la ruta tal cual: la redaccion quita secretos pero no anonimiza rutas absolutas ni el home (CWE-200)","grado":"Minor","id":"H5","origen":["C"],"reclasificado_desde":null,"tareas":["T-34"]},{"correccion":"fix1","estado":"pendiente","evidencia":"scripts/episodic_relations.py:96,120,126","gap":"memorias_aprobadas ignora el routing por categoria y envia ids y fuentes de categorias no enrutadas a este backend (CWE-200)","grado":"Minor","id":"H6","origen":["C"],"reclasificado_desde":null,"tareas":["T-34"]},{"correccion":"fix1","estado":"pendiente","evidencia":"test_nucleo_sin_backend_concreto.py:8-19","gap":"episodic_relations.py no esta en la lista NUCLEO del test que protege el nucleo","grado":"Minor","id":"H7","origen":["A"],"reclasificado_desde":null,"tareas":["T-34"]}],"id":"R1:T-13,T-14,T-15,T-16,T-17,T-34","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-13":"limpia","T-14":"limpia","T-15":"limpia","T-16":"con-hallazgos","T-17":"con-hallazgos","T-34":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"evidencias con originales, relaciones enviadas al servidor y dry-run con extractos"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"e0f042c..be1b577"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | features sale de una clave local no declarada ni validada que nada produce; ademas Kairos confirma que no existe features.event_category: category va siempre en payload.category (Payload de origin/main), y temporal_projection debe venir de kairos-mem status (T-35) (A) | T-16, T-34 | pendiente: fix1: category incondicional; temporal_projection desde el status de kairos-mem o anotado como dependencia de T-35 | skills/knowledge-services/backends/kairos.py:550,1719,1794 |
| 2 | Important | docs/knowledge/evidence/ guarda originales sin redactar y no esta en la exclusion fija de Confluence ni en el exclude de ejemplo: con include **/*.md el original se publica sin pasar por el curador (CWE-200, CWE-538) (C) | T-17 | pendiente: fix1 | agent-kits/shared/knowledge-curation-rules.py:19; confluence-scope.py:84 |
| 3 | Minor | se comprueba event_category in features sin mirar que sea una lista: un texto que lo contiene activa category (B) | T-16 | pendiente: fix1 (desaparece con category incondicional) | kairos.py:1719 |
| 4 | Minor | al anadir la seccion Relaciones un hito valido cerca del tope de content pasa a fallar del todo en vez de quedarse sin relaciones (B) | T-34 | pendiente: fix1 | kairos.py:1697 (sonda f5rev1 test_zz_sonda_f5.py) |
| 5 | Minor | toca envia la ruta tal cual: la redaccion quita secretos pero no anonimiza rutas absolutas ni el home (CWE-200) (C) | T-34 | pendiente: fix1 | scripts/episodic_relations.py:83; kairos.py:1667 |
| 6 | Minor | memorias_aprobadas ignora el routing por categoria y envia ids y fuentes de categorias no enrutadas a este backend (CWE-200) (C) | T-34 | pendiente: fix1 | scripts/episodic_relations.py:96,120,126 |
| 7 | Minor | episodic_relations.py no esta en la lista NUCLEO del test que protege el nucleo (A) | T-34 | pendiente: fix1 | test_nucleo_sin_backend_concreto.py:8-19 |

Selección (`review-lens-select`, `e0f042c..be1b577`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 2 Important, 5 Minor. Por tarea: T-13 limpia, T-14 limpia, T-15 limpia, T-16 con hallazgos, T-17 con hallazgos, T-34 con hallazgos.
<!-- fin del registro de revisión -->


## Archivado 2026-12-17 — Revisión de dos lentes — intento 2: Fase 5 (T-13 a T-17 y T-34) - fix1 verificado; 0 Critical ni Important; 4 Minor a deuda del cierre transversal (T-13, T-14, T-15, T-16, T-17, T-34) (bytes sin cambios)

SHA-256 del bloque: `42e7114a2ae426631319abe92882e9a54495d6248ff8684cc2fe56e54612ad06`.

## Revisión de dos lentes — intento 2: Fase 5 (T-13 a T-17 y T-34) - fix1 verificado; 0 Critical ni Important; 4 Minor a deuda del cierre transversal (T-13, T-14, T-15, T-16, T-17, T-34)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-13","T-14","T-15","T-16","T-17","T-34"],"hallazgos":[{"correccion":"deuda con destino T-32: normalizar y descartar lo que salga del repo o use variables","estado":"deuda","evidencia":"scripts/episodic_relations.py:75-80 (sonda r2 del revisor)","gap":"_relativa no normaliza .. y las rutas relativas o con variable de entorno se envian tal cual: ../fuera, ../../Users/x y $HOME o %USERPROFILE% salen en toca (CWE-200)","grado":"Minor","id":"H1","origen":["C"],"reclasificado_desde":null,"tareas":["T-34"]},{"correccion":"deuda con destino T-32: filtrar sobre el texto ya recortado","estado":"deuda","evidencia":"skills/knowledge-services/backends/kairos.py:1659 frente a 1668","gap":"el filtro de rutas absolutas del adaptador mira el objeto antes de strip y envia el recortado: un espacio duro delante salta la defensa en profundidad; el nucleo si lo descarta","grado":"Minor","id":"H2","origen":["C"],"reclasificado_desde":null,"tareas":["T-34"]},{"correccion":"deuda con destino T-32: redactar rutas absolutas en la cita o descartar la relacion","estado":"deuda","evidencia":"scripts/episodic_relations.py:104","gap":"una ruta absoluta fuera de las comillas invertidas de Archivos viaja literal en evidence_quote","grado":"Minor","id":"H3","origen":["C"],"reclasificado_desde":null,"tareas":["T-34"]},{"correccion":"deuda con destino T-32: tolerar listas y la clave categoria sin caer","estado":"deuda","evidencia":"scripts/episodic_relations.py:132; agent-kits/knowledge-curator/curator-gate.py:308","gap":"una category en forma de lista en approved tumba toda la sincronizacion con TypeError unhashable list; antes del fix no fallaba; ademas se ignora la clave categoria que admite curator-gate","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-34"]}],"id":"R2:T-13,T-14,T-15,T-16,T-17,T-34","intento":2,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-13":"limpia","T-14":"limpia","T-15":"limpia","T-16":"limpia","T-17":"limpia","T-34":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"rutas y evidencias que viajan al servidor"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"2bc2579..539a0c4"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | _relativa no normaliza .. y las rutas relativas o con variable de entorno se envian tal cual: ../fuera, ../../Users/x y $HOME o %USERPROFILE% salen en toca (CWE-200) (C) | T-34 | deuda aceptada: deuda con destino T-32: normalizar y descartar lo que salga del repo o use variables | scripts/episodic_relations.py:75-80 (sonda r2 del revisor) |
| 2 | Minor | el filtro de rutas absolutas del adaptador mira el objeto antes de strip y envia el recortado: un espacio duro delante salta la defensa en profundidad; el nucleo si lo descarta (C) | T-34 | deuda aceptada: deuda con destino T-32: filtrar sobre el texto ya recortado | skills/knowledge-services/backends/kairos.py:1659 frente a 1668 |
| 3 | Minor | una ruta absoluta fuera de las comillas invertidas de Archivos viaja literal en evidence_quote (C) | T-34 | deuda aceptada: deuda con destino T-32: redactar rutas absolutas en la cita o descartar la relacion | scripts/episodic_relations.py:104 |
| 4 | Minor | una category en forma de lista en approved tumba toda la sincronizacion con TypeError unhashable list; antes del fix no fallaba; ademas se ignora la clave categoria que admite curator-gate (B) | T-34 | deuda aceptada: deuda con destino T-32: tolerar listas y la clave categoria sin caer | scripts/episodic_relations.py:132; agent-kits/knowledge-curator/curator-gate.py:308 |

Selección (`review-lens-select`, `2bc2579..539a0c4`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 4 Minor. Por tarea: T-13 limpia, T-14 limpia, T-15 limpia, T-16 limpia, T-17 limpia, T-34 limpia.
<!-- fin del registro de revisión -->


## Archivado 2026-12-17 — T-01 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `cbcad4cbf525a8f62e6e61a3cf8c7a1afdc67d24e2bee51c0ff2b99a034f8f75`.

**Evidencia (2026-12-16)**:
- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_contrato_fixtures.py` → `55 passed in 4.57s`; commits RED `ce925e6` y GREEN `d233cd7`.
- `python tests/integration/kairos-it.py --fase contratos` (sin `KAIROS_IT_*`) → `kairos-it: OMITIDO (faltan KAIROS_IT_*)`, exit 0; el test con guardia de sockets comprueba que no resuelve nombres ni conecta.
- Regresión: `tests/test_kairos_it_harness.py` + `test_nucleo_sin_backend_concreto.py` → `59 passed in 377.79s`.
- Origen de las fixtures: «contrato acordado con la sesión kairos el 2026-12-16 sobre `6d8590b`» (no había código de Kairos a mano). Dudas: el tipo de `actor`, el cuerpo del 403 de Cloudflare (hay variante JSON `{"error_code":1010}` y de texto `error code: 1010`) y el código del 5xx (`internal_error`) son ilustrativos; el 422 usa un código ficticio porque el conjunto es abierto. La fase `contratos` no entra en `--fase todo`.

## Archivado 2026-12-17 — T-02 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `2e38d1d40d348bb845d3c61fc263b1701ced06143c699df912b662f4fde81b0f`.

**Evidencia (2026-12-16)**:
- `python -m pytest -q agent-kits/shared/test_seguridad_transversal_kairos_cliente.py` → `29 passed in 15.37s` (canario sin rastro en cliente MCP, `knowledge-sync` --check y publicación, `episodic-sync` y doctor; hooks sin red ni OAuth; redirección rechazada antes de enviar el token); commits RED `be73ac2` y GREEN `2369784`.
- `python -m pytest -q skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py` → `11 passed in 0.35s`.
- Los flujos ya cumplían las tres garantías (GREEN sin cambio de producto). El host distinto del `resource` sin redirección lo cubre T-04. Sin ficheros `hooks/` ni `interop/` tocados.

## Archivado 2026-12-17 — T-02 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `24135ab07fba4df6638d3f5ed59c298816fcbc89add3577b2152cf9bce440fe9`.

**Evidencia fix1 (2026-12-16)** — commits RED `b44adf9` y GREEN `588283f`:
- Important del canario: el servidor cooperante (`fixtures/servidor_kairos_cooperante.py`) responde con éxito a política de captura, lectura, `publish_document`, `remember` y estado, y el fallo se inyecta en la operación concreta (error de herramienta y HTTP 500 que repiten la credencial). Cada caso exige que el servidor haya recibido la operación (`publish_document`, `remember`…), que la credencial se haya usado (también en doctor) y que no haya rastro en stdout, stderr, journal, `outbox/*.intentos`, `dead-letter/*.causa.json` ni la base de entrega. `episodic-sync` procesa 1 sesión sembrada (antes 0).
- Los hooks se analizan con su cierre transitivo (recorrido de `tests/test_hook_network_egress.py`: journal, knowledge-find, progress-report…), sin red, sin OAuth ni cliente MCP.
- `python -m pytest -q agent-kits/shared/test_seguridad_transversal_kairos_cliente.py` → `76 passed in 70.54s`.

## Archivado 2026-12-17 — T-02 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `366360c9e5eecbe8fdd831f8a2dbe7946023f140ed5b2415e00d31ff645b6eca`.

**Evidencia fix2 (2026-12-16)** — commits RED `1ea8cb4` y GREEN `b2e15c3`:
- Important: el flujo `cliente-mcp` pedía `/mcp/mcp/` (el cliente ya añade `/mcp/`) y el servidor respondía 404, así que nunca llegaba a `search` ni `remember`. Ahora usa la URL base y el servidor cooperante cuenta solo las herramientas despachadas (`llamadas`) y anota en `rechazadas` toda petición que el transporte rechaza (ruta, credencial o cabeceras); cada caso exige `rechazadas == []`. Hay un test de que la URL antigua queda como `("/mcp/mcp/", 404)` y no cuenta.
- Casos nuevos: fuga solo en lectura (`search`) y la mutación del oráculo (sin `_without_bearer` el caso de fuga en lectura encuentra el canario en la salida de `search`).
- Minor (timeout de `/doctor`): la causa es que `/doctor` consulta el estado nativo de Codex con un helper de Node (~2 s en reposo, hasta 10 s de tope y más con la máquina cargada) cuando existe `~/.codex`. El flujo del canario corre ahora con `HOME`, `USERPROFILE` y `CODEX_HOME` en un directorio temporal, sin ese helper; `/doctor` pasa a 2-4 s con el proyecto incluido. No se sube el timeout de 60 s. Sin RED propio: el aislamiento vive en el propio test.
- `python -m pytest -q agent-kits/shared/test_seguridad_transversal_kairos_cliente.py` → `81 passed in 53.10s`.

## Archivado 2026-12-17 — T-02 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `01c2d5dfc740dcd3f69e252c4de0244c6a2510e311f734b59d28ef3aa76347d2`.

**Evidencia deuda de la Fase 1 (2026-12-17)** — RED `85dbb19`, GREEN `da4be2c`:
- Causa del timeout del arnés: el arranque de PowerShell (~0,8-1,4 s en reposo, más de 10 s con la máquina cargada). `private_key_dir` usa ahora `whoami /user` e `icacls` (~0,06 s) con la misma ACL (solo el usuario actual, herencia cortada) y un tope de 30 s; no se subió el tope de PowerShell. Fichero nuevo declarado: `tests/test_kairos_it_clave_privada.py` (sin PowerShell, un único principal en la ACL del directorio y de sus ficheros, error propagado). `tests/test_kairos_it_harness.py` (incluida la comprobación de ACL por PowerShell de sus fixtures) sigue en verde.

## Archivado 2026-12-17 — T-06 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `d31ad706eb0bc39153c2da579f3ab03792964d6fbb70487c1b6051258db86d7d`.

**Evidencia (2026-12-16)** — RED `680b365`, GREEN `25d9fb9`:
- `python -m pytest -q agent-kits/shared/test_knowledge_curation_recertify.py` → `13 passed in 22.99s` (candidato con el mismo id, ruta y cuerpo idéntico byte a byte; el gate lo admite sin colisión de id ni de nombre; `apply approve` deja el recibo sin reescribir `approved/`; inexistente, ya con recibo, editada tras su recibo, cuerpo que la redacción cambiaría, candidato falsificado o con el cuerpo cambiado, metadatos o reemplazo: todo se rechaza sin tocar nada).
- `python -m pytest -q agent-kits/shared agent-kits/knowledge-curator -k "curation or curator or recertify"` → `199 passed, 2 skipped`.
- Diseño: `recertify` solo propone (`pending/`, con `recertifica_sha256`); la aprobación por `apply_decision` no publica nada: comprueba que la entrada de esa ruta sigue con esos bytes, mismo id y cuerpo, y que pasa las reglas de aprobación, retira el candidato y escribe el recibo. `propose` gana un parámetro interno `owned` para permitir el nombre ya presente en `approved/`. Un candidato normal que copia un id existente sigue dando `id_collision` (test). Reglas comunes en `knowledge-curation-rules.py` (`validar_recertificacion`); documentado en `docs/agents/knowledge-curator.md`.
- Duda: un candidato forjado a mano con `recertifica_sha256` solo puede dar recibo a una entrada de su misma ruta cuyos bytes, id y cuerpo coinciden, pero sigue pasando por el juicio del curador (ADR-018); no hay una vía que escriba en `approved/`.

## Archivado 2026-12-17 — T-07 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `a610a9c548705b2d4efc52a2c65055cc13b47885f55c1de5a574f0686b52a2fa`.

**Evidencia (2026-12-16)** — RED `22eb0e7`, GREEN `d503183`:
- `python -m pytest -q skills/knowledge-services/scripts/test_knowledge_sync_aviso_recertify.py` → `5 passed in 4.14s`: el aviso dice «recertifícala con `knowledge-curation.py recertify <id>`» (id redactado como el nombre de la entrada) y conserva la vía de volver a aprobar si el recibo existe pero no vale; no se encola la entrada ni cambia el resultado.
- `python -m pytest -q skills/knowledge-services/scripts -k "kairos or sync or delivery"` → `639 passed, 1 skipped, 2 failed` en una máquina saturada; los 2 (`test_kairos_lectura.py::test_proxy_sin_json_recurre_a_local[502]`, `::test_servidor_apagado_recurre_a_local`) agotan el plazo de 9 s del subproceso por carga y pasan al repetirlos (4 passed en 5 s).
- Fichero fuera del `Archivos` original, ya declarado arriba: `backends/kairos.py`, porque el texto del aviso vive en el adaptador (el núcleo `knowledge-sync.py` no nombra backend y no ha cambiado). Se añade una fila a `references/kairos.md`.

## Archivado 2026-12-17 — T-16 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `942c74b071d415933b11a5e6af46c90de9452491550f775ddd6ad64823f36382`.

**Evidencia (2026-12-17)** — RED `c4eb526`, GREEN `8808d03`:
- Título «<iniciativa> · Diseño|Evaluación|Retro: <título>», etiquetas `iniciativa:`/`artefacto:`/`categoria:` en `payload.tags`, `learning` para la lección y `note` para la decisión; `event_id` independiente de título y etiquetas.
- **Ubicación de `category` (duda):** `kairos.py` la escribe en `payload.category`, junto a `payload.tags`, y solo si `features` incluye `event_category`. Las fixtures del contrato (`6d8590b`) fijan el `event_type` cerrado y la capacidad `event_category`, pero **no** dónde va `category` en el evento; no hay otra fuente local para confirmarlo. Hoy ningún servidor anuncia `event_category`, así que en la práctica solo viajan las etiquetas. Queda anotado en `references/kairos.md` y **pendiente de confirmar con Kairos** antes de que un servidor la anuncie.
- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_hitos_titulo_etiquetas.py` → `10 passed` (con y sin `event_category`).
- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_episodios.py` → `127 passed` (sin regresiones).

## Archivado 2026-12-17 — T-17 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `22a9f192e4be10416ec0de1ce96a850c11dabee013aa9ebbefa7cbdf527a0f6b`.

**Evidencia (2026-12-17)** — RED `c91560d`, GREEN `5253de4`:
- `knowledge-curation-rules.py` fija la forma de la fuente (`docs/knowledge/evidence/<AAAA-MM-DD>-<slug>/<fichero>`, un nivel, sin `..`) y la valida en `validar_aprobacion` (gate y servicio); el gate comprueba que exista y avisa de que se redactará; `knowledge-curation.py` lee cada evidencia al aprobar (acotada a `MAX_BYTES`, UTF-8), la redacta con `redact.py` y guarda en el registro de la operación solo la ruta, el hash del original, el texto redactado y si cambió algo. El original no se copia ni se toca. Un fallo de lectura, tamaño o codificación da `invalid_evidence_source`.
- `python -m pytest -q agent-kits/shared/test_evidencia_carpeta_redaccion.py` → `15 passed` (canario: no queda rastro fuera del original).

## Archivado 2026-12-17 — T-34 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `543e34c90704589c12e06cc0ccd64c143801943df5d9fd4aa22b5df5e5c1bcc1`.

**Evidencia (2026-12-17)** — RED `4bed373` y `9383953`, GREEN `090d7fb`:
- `skills/knowledge-services/scripts/episodic_relations.py` (núcleo, sin backend, red ni procesos): `PREDICADOS` cerrados y versionados (`VERSION_PREDICADOS = 1`), `relacion()` rechaza un predicado fuera de la lista y una evidencia vacía o de varias líneas; `relaciones_del_hito` lee el ledger y los frontmatter (`tiene_tarea`, `toca`, `pertenece_a`, `tiene_artefacto`, `se_apoya_en`, `afecta_a` solo con `afecta_a:` estructurado en un ADR). `episodic-sync.py` las adjunta al hito (`relaciones`); `evidencia` es una línea de la fuente (o un fragmento literal de ella de hasta 300 caracteres, centrado en el fichero cuando la lista `Archivos` es larga).
- `kairos.py` traduce a `payload.facts` (hasta 30; primero las de la iniciativa, al final las de fichero; límites de `_LIMITES_HECHO`; secretos redactados) y añade al `content` una sección «Relaciones:» con las citas, de modo que cada `evidence_quote` figura literal; ignora predicados fuera de la lista (`_PREDICADOS_HECHO`, comprobado contra el núcleo). Los demás adaptadores las ignoran (`claude_mem` produce lo mismo con y sin ellas).
- `/doctor`: con `features` declarado sin `temporal_projection`, `health()` añade la fila `hechos` con estado `aviso` (aditivo: no cuenta como fallo ni como «no aplica»; sin `features` o con la capacidad, no hay fila). `doctor.py` y `knowledge-sync.py --check` conocen el estado `aviso` (el segundo, añadido al `Archivos`).
- Fase `hechos` en `tests/integration/kairos-it.py`: sin pila aislada, exit 0 con «OMITIDO»; con pila comprueba la entrega y el recibo del evento con relaciones. **No** lee la proyección temporal (el cliente no tiene esa lectura y exige un servidor con `temporal_projection`): queda para la validación contra el servidor real (T-33). Fila en `references/kairos.md`.
- **Pendiente externo:** los predicados son los de CA-70 según el encargo, sin vendorizar el contrato de Kairos (`6148188` no está en su remoto).
- `python -m pytest -q skills/knowledge-services/scripts/test_episodic_relaciones.py` → `18 passed`.
- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_hechos_desde_relaciones.py` → `18 passed`.
- `python -m pytest -q skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py` → `11 passed`.
- `python tests/integration/kairos-it.py --fase hechos` → `kairos-it: OMITIDO (faltan KAIROS_IT_*)`, exit 0.

## Archivado 2026-12-17 — Revisión de dos lentes — intento 1: Fase 6 (T-35 y T-21) - 4 Important y 3 Minor al fix1 (T-35, T-21) (bytes sin cambios)

SHA-256 del bloque: `211350a2be57dc5c53a56d662c10251897db683a002a1aace8e70fd3298c5e87`.

## Revisión de dos lentes — intento 1: Fase 6 (T-35 y T-21) - 4 Important y 3 Minor al fix1 (T-35, T-21)

**Veredicto del plugin**: gaps (T-21, T-35)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-35","T-21"],"hallazgos":[{"correccion":"fix1","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:159","gap":"nadie llama a negociar_kairos_mem al arrancar el adaptador: con kairos activo y sin kairos-mem no hay error de instalacion ni fila en /doctor, aunque el criterio esta marcado; el pase a T-36 no tiene criterio que lo recoja","grado":"Important","id":"H1","origen":["A"],"reclasificado_desde":null,"tareas":["T-35"]},{"correccion":"fix1: matar el arbol de procesos y no esperar tuberias heredadas","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:168 (sonda probe_cmd.py del revisor)","gap":"con un shim .cmd en Windows el plazo no se cumple: se mata cmd.exe pero el nieto node mantiene las tuberias y communicate se bloquea; queda un node huerfano","grado":"Important","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-35"]},{"correccion":"fix1: resolver node sin el directorio actual","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:151 (sonda probe_cwd.py)","gap":"en Windows shutil.which busca node primero en el directorio actual: un node.bat en la raiz del repo se ejecuta al lanzar un .mjs legitimo (CWE-427)","grado":"Important","id":"H3","origen":["C"],"reclasificado_desde":null,"tareas":["T-35"]},{"correccion":"fix1","estado":"pendiente","evidencia":"ledger T-35","gap":"el criterio de ausencia esta marcado sin estar conectado; se resuelve con el primer Important","grado":"Minor","id":"H4","origen":["A"],"reclasificado_desde":null,"tareas":["T-35"]},{"correccion":"fix1","estado":"pendiente","evidencia":"skills/knowledge-services/scripts/episodic-sync.py:160,107-110 (sonda test_zz_sonda_f6.py)","gap":"la marca de historico solo cubre iniciativas sin ningun hito y _hitos no consulta historico.json: una iniciativa con un hito sigue listando sus tareas sin hito y las ya marcadas vuelven a salir al cerrar otra con hito","grado":"Important","id":"H5","origen":["B"],"reclasificado_desde":null,"tareas":["T-21"]},{"correccion":"fix1: usar la escritura atomica de ledger-write","estado":"pendiente","evidencia":"skills/knowledge-services/scripts/episodic-sync.py:176-179","gap":"historico.json.tmp con nombre fijo, write_text sin O_NOFOLLOW ni bloqueo: un symlink en el repo trunca el destino y dos ejecuciones a la vez lanzan FileNotFoundError (CWE-59)","grado":"Minor","id":"H6","origen":["C"],"reclasificado_desde":null,"tareas":["T-21"]},{"correccion":"fix1: avisar y salir con error de uso","estado":"pendiente","evidencia":"skills/knowledge-services/scripts/episodic-sync.py:157,183","gap":"--iniciativa con un nombre inexistente responde nada que marcar con exit 0","grado":"Minor","id":"H7","origen":["B"],"reclasificado_desde":null,"tareas":["T-21"]}],"id":"R1:T-35,T-21","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-21":"con-hallazgos","T-35":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"lanzamiento de un ejecutable externo descubierto por PATH e install.json"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"77f5c6c..9f2fbb4"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | nadie llama a negociar_kairos_mem al arrancar el adaptador: con kairos activo y sin kairos-mem no hay error de instalacion ni fila en /doctor, aunque el criterio esta marcado; el pase a T-36 no tiene criterio que lo recoja (A) | T-35 | pendiente: fix1 | skills/knowledge-services/backends/kairos.py:159 |
| 2 | Important | con un shim .cmd en Windows el plazo no se cumple: se mata cmd.exe pero el nieto node mantiene las tuberias y communicate se bloquea; queda un node huerfano (B) | T-35 | pendiente: fix1: matar el arbol de procesos y no esperar tuberias heredadas | skills/knowledge-services/backends/kairos.py:168 (sonda probe_cmd.py del revisor) |
| 3 | Important | en Windows shutil.which busca node primero en el directorio actual: un node.bat en la raiz del repo se ejecuta al lanzar un .mjs legitimo (CWE-427) (C) | T-35 | pendiente: fix1: resolver node sin el directorio actual | skills/knowledge-services/backends/kairos.py:151 (sonda probe_cwd.py) |
| 4 | Minor | el criterio de ausencia esta marcado sin estar conectado; se resuelve con el primer Important (A) | T-35 | pendiente: fix1 | ledger T-35 |
| 5 | Important | la marca de historico solo cubre iniciativas sin ningun hito y _hitos no consulta historico.json: una iniciativa con un hito sigue listando sus tareas sin hito y las ya marcadas vuelven a salir al cerrar otra con hito (B) | T-21 | pendiente: fix1 | skills/knowledge-services/scripts/episodic-sync.py:160,107-110 (sonda test_zz_sonda_f6.py) |
| 6 | Minor | historico.json.tmp con nombre fijo, write_text sin O_NOFOLLOW ni bloqueo: un symlink en el repo trunca el destino y dos ejecuciones a la vez lanzan FileNotFoundError (CWE-59) (C) | T-21 | pendiente: fix1: usar la escritura atomica de ledger-write | skills/knowledge-services/scripts/episodic-sync.py:176-179 |
| 7 | Minor | --iniciativa con un nombre inexistente responde nada que marcar con exit 0 (B) | T-21 | pendiente: fix1: avisar y salir con error de uso | skills/knowledge-services/scripts/episodic-sync.py:157,183 |

Selección (`review-lens-select`, `77f5c6c..9f2fbb4`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 4 Important, 3 Minor. Por tarea: T-35 con hallazgos, T-21 con hallazgos.
<!-- fin del registro de revisión -->


## Archivado 2026-12-17 — Revisión de dos lentes — intento 2: Fase 6 (T-35 y T-21) - fix1 verificado en T-21; 3 Important nuevos en T-35 (negociacion sin plazo, taskkill desde el cwd, inyeccion con shim cmd) y 3 Minor al fix2 (T-35, T-21) (bytes sin cambios)

SHA-256 del bloque: `a76d7edb5f87613373db82d76faa142f22a7c881c9d4d8e06da47ab967165a84`.

## Revisión de dos lentes — intento 2: Fase 6 (T-35 y T-21) - fix1 verificado en T-21; 3 Important nuevos en T-35 (negociacion sin plazo, taskkill desde el cwd, inyeccion con shim cmd) y 3 Minor al fix2 (T-35, T-21)

**Veredicto del plugin**: gaps (T-35)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-35","T-21"],"hallazgos":[{"correccion":"fix2: un unico lanzador con plazo y muerte del arbol para negociar y para ejecutar","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:200 (llamada desde 406 y 849; sonda probe_cmd.py hang)","gap":"la negociacion usa subprocess.run sin matar el arbol: con un shim cmd y un node colgado se queda en communicate para siempre; afecta a consultar, drenaje y doctor y no respeta el deadline de la lectura","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-35"]},{"correccion":"fix2: ruta absoluta bajo SystemRoot System32","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:167","gap":"taskkill se resuelve desde el directorio actual: un taskkill.exe plantado en la raiz del repo se ejecuta al vencer el plazo (CWE-427)","grado":"Important","id":"H2","origen":["C"],"reclasificado_desde":null,"tareas":["T-35"]},{"correccion":"fix2: no lanzar .cmd o .bat; resolver el script de node que envuelve el shim o exigir un ejecutable o .mjs","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:188,340","gap":"un shim .cmd se lanza a traves de cmd.exe sin escapar metacaracteres: un --root con & ejecuto whoami (CWE-78); el docstring dice nunca con shell","grado":"Important","id":"H3","origen":["C"],"reclasificado_desde":null,"tareas":["T-35","T-36"]},{"correccion":"fix2: monkeypatch.delenv de esa variable y corregir el motivo en el ledger","estado":"pendiente","evidencia":"skills/knowledge-services/scripts/test_kairos_mem_deteccion.py:195","gap":"el RED de la guarda de node en el cwd pasaba por la variable NoDefaultCurrentDirectoryInExePath del entorno, no por Python 3.13; el test no prueba nada","grado":"Minor","id":"H4","origen":["A"],"reclasificado_desde":null,"tareas":["T-35"]},{"correccion":"fix2: exigir ruta absoluta","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:125-126","gap":"KAIROS_MEM_BIN relativo se resuelve contra el directorio actual y se ejecuta, mientras install.json exige ruta absoluta (CWE-427)","grado":"Minor","id":"H5","origen":["C"],"reclasificado_desde":null,"tareas":["T-35"]},{"correccion":"fix2: acotar los criterios al modo kairos-mem y anotar la retirada como deuda de memoria-proveedor","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:242-244; ledger T-35","gap":"con read_key_file o write_key_file sigue el modo heredado de claves mp_ y dos criterios de T-35 marcados son falsos en ese caso; la retirada se movio a memoria-proveedor","grado":"Minor","id":"H6","origen":["A"],"reclasificado_desde":null,"tareas":["T-35"]}],"id":"R2:T-35,T-21","intento":2,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-21":"limpia","T-35":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"lanzamiento de binarios externos y muerte del arbol de procesos"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"5a4ee63~1..92786e6"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | la negociacion usa subprocess.run sin matar el arbol: con un shim cmd y un node colgado se queda en communicate para siempre; afecta a consultar, drenaje y doctor y no respeta el deadline de la lectura (B) | T-35 | pendiente: fix2: un unico lanzador con plazo y muerte del arbol para negociar y para ejecutar | skills/knowledge-services/backends/kairos.py:200 (llamada desde 406 y 849; sonda probe_cmd.py hang) |
| 2 | Important | taskkill se resuelve desde el directorio actual: un taskkill.exe plantado en la raiz del repo se ejecuta al vencer el plazo (CWE-427) (C) | T-35 | pendiente: fix2: ruta absoluta bajo SystemRoot System32 | skills/knowledge-services/backends/kairos.py:167 |
| 3 | Important | un shim .cmd se lanza a traves de cmd.exe sin escapar metacaracteres: un --root con & ejecuto whoami (CWE-78); el docstring dice nunca con shell (C) | T-35, T-36 | pendiente: fix2: no lanzar .cmd o .bat; resolver el script de node que envuelve el shim o exigir un ejecutable o .mjs | skills/knowledge-services/backends/kairos.py:188,340 |
| 4 | Minor | el RED de la guarda de node en el cwd pasaba por la variable NoDefaultCurrentDirectoryInExePath del entorno, no por Python 3.13; el test no prueba nada (A) | T-35 | pendiente: fix2: monkeypatch.delenv de esa variable y corregir el motivo en el ledger | skills/knowledge-services/scripts/test_kairos_mem_deteccion.py:195 |
| 5 | Minor | KAIROS_MEM_BIN relativo se resuelve contra el directorio actual y se ejecuta, mientras install.json exige ruta absoluta (CWE-427) (C) | T-35 | pendiente: fix2: exigir ruta absoluta | skills/knowledge-services/backends/kairos.py:125-126 |
| 6 | Minor | con read_key_file o write_key_file sigue el modo heredado de claves mp_ y dos criterios de T-35 marcados son falsos en ese caso; la retirada se movio a memoria-proveedor (A) | T-35 | pendiente: fix2: acotar los criterios al modo kairos-mem y anotar la retirada como deuda de memoria-proveedor | skills/knowledge-services/backends/kairos.py:242-244; ledger T-35 |

Selección (`review-lens-select`, `5a4ee63~1..92786e6`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 3 Important, 3 Minor. Por tarea: T-35 con hallazgos, T-21 limpia.
<!-- fin del registro de revisión -->


## Archivado 2026-12-17 — Revisión de dos lentes — intento 3: Fase 7 (T-36 y T-26) - primera revision de la fase, numerada 3 porque T-36 ya figuraba en el intento 2 de la Fase 6; 1 Important de T-36 (project_id sin comparar en la salud) y 4 Minor al fix1 (T-36, T-26) (bytes sin cambios)

SHA-256 del bloque: `f3a95dff3455a684efd6070e2011c37581885ea43ea74bb92675150eabf33f95`.

## Revisión de dos lentes — intento 3: Fase 7 (T-36 y T-26) - primera revision de la fase, numerada 3 porque T-36 ya figuraba en el intento 2 de la Fase 6; 1 Important de T-36 (project_id sin comparar en la salud) y 4 Minor al fix1 (T-36, T-26)

**Veredicto del plugin**: gaps (T-36)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-36","T-26"],"hallazgos":[{"correccion":"fix1","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:862-866 (sonda MISMATCH de f7rev1-probe)","gap":"la salud no compara el project_id de status con el de la configuracion: con el enlace a otro proyecto doctor dice sano mientras toda llamada sale con exit 4 y la cola queda en configuracion sin diagnostico","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-36"]},{"correccion":"fix1: doble conforme al contrato y aviso, no error","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:911-913; agent-kits/shared/doctor.py:1971-1982","gap":"con el contrato real una sesion caducada da logged_in false y expires_at null, asi que el error al caducar no llega nunca; el test usa un doble que viola el contrato y el error contradice la politica de doctor de no salir con exit 1 por un backend externo","grado":"Minor","id":"H2","origen":["A"],"reclasificado_desde":null,"tareas":["T-26"]},{"correccion":"fix1","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:879 (sonda TPNULL)","gap":"temporal_projection null, que segun el esquema significa no informado, se trata como no proyecta hechos y avisa","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-36"]},{"correccion":"fix1: acotar al maximo admitido","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:275 (sonda RA)","gap":"un retry_after de 86400 s o mas se descarta en vez de acotarse y se reintenta cada 60 s","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-36"]},{"correccion":"fix1: 409 conflict pasa por la conciliacion como en la via MCP","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:279-287; skills/knowledge-services/backends/_delivery.py:588-593","gap":"un exit 7 con 409 conflict va a dead-letter sin la conciliacion de conflicto: un remember cortado con exit 8 y reenviado acaba en dead-letter aunque llego","grado":"Minor","id":"H5","origen":["B"],"reclasificado_desde":null,"tareas":["T-36"]}],"id":"R3:T-36,T-26","intento":3,"lentes":{"A":"hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-26":"limpia","T-36":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"salida de un binario externo hacia cola, logs y doctor"},"D":{"marcada":false,"motivo":"status solo desde health, sin N+1"},"rango":"0ac6233..445e993"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | la salud no compara el project_id de status con el de la configuracion: con el enlace a otro proyecto doctor dice sano mientras toda llamada sale con exit 4 y la cola queda en configuracion sin diagnostico (B) | T-36 | pendiente: fix1 | skills/knowledge-services/backends/kairos.py:862-866 (sonda MISMATCH de f7rev1-probe) |
| 2 | Minor | con el contrato real una sesion caducada da logged_in false y expires_at null, asi que el error al caducar no llega nunca; el test usa un doble que viola el contrato y el error contradice la politica de doctor de no salir con exit 1 por un backend externo (A) | T-26 | pendiente: fix1: doble conforme al contrato y aviso, no error | skills/knowledge-services/backends/kairos.py:911-913; agent-kits/shared/doctor.py:1971-1982 |
| 3 | Minor | temporal_projection null, que segun el esquema significa no informado, se trata como no proyecta hechos y avisa (B) | T-36 | pendiente: fix1 | skills/knowledge-services/backends/kairos.py:879 (sonda TPNULL) |
| 4 | Minor | un retry_after de 86400 s o mas se descarta en vez de acotarse y se reintenta cada 60 s (B) | T-36 | pendiente: fix1: acotar al maximo admitido | skills/knowledge-services/backends/kairos.py:275 (sonda RA) |
| 5 | Minor | un exit 7 con 409 conflict va a dead-letter sin la conciliacion de conflicto: un remember cortado con exit 8 y reenviado acaba en dead-letter aunque llego (B) | T-36 | pendiente: fix1: 409 conflict pasa por la conciliacion como en la via MCP | skills/knowledge-services/backends/kairos.py:279-287; skills/knowledge-services/backends/_delivery.py:588-593 |

Selección (`review-lens-select`, `0ac6233..445e993`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 1 Important, 4 Minor. Por tarea: T-36 con hallazgos, T-26 limpia.
<!-- fin del registro de revisión -->


## Archivado 2026-12-17 — Revisión de dos lentes — intento 4: Fases 6 y 7 (T-35, T-21, T-36 y T-26) - arreglos revisados juntos; 0 Critical ni Important; 4 Minor a deuda en el cierre transversal — ciclo 2, abierto con OK del usuario: «Sí, una sección conjunta» (T-35, T-21, T-36, T-26) (bytes sin cambios)

SHA-256 del bloque: `5002d5a71caef3a03e5e19dca623d3d6d19913c0efa2be6784d1a1997538259f`.

## Revisión de dos lentes — intento 4: Fases 6 y 7 (T-35, T-21, T-36 y T-26) - arreglos revisados juntos; 0 Critical ni Important; 4 Minor a deuda en el cierre transversal — ciclo 2, abierto con OK del usuario: «Sí, una sección conjunta» (T-35, T-21, T-36, T-26)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-35","T-21","T-36","T-26"],"hallazgos":[{"correccion":"deuda con destino T-32, prioridad alta: aplicar el filtro de shims tambien a node","estado":"deuda","evidencia":"skills/knowledge-services/backends/kairos.py:196,269-273 (sonda f67probe/probe_f67c.py)","gap":"el node de install.json no pasa por el filtro de shims: con node apuntando a un .cmd y un --root con & se ejecuta la orden inyectada (CWE-78); exige un install.json que el instalador nunca escribe","grado":"Minor","id":"H1","origen":["C"],"reclasificado_desde":null,"tareas":["T-35"]},{"correccion":"deuda con destino T-32, prioridad alta: normalizar espacios y puntos finales antes de clasificar la extension","estado":"deuda","evidencia":"skills/knowledge-services/backends/kairos.py:122,152,269 (sonda f67probe/probe_f67c.py)","gap":"_SHIM no reconoce .cmd con espacio o punto final, que Windows ignora: KAIROS_MEM_BIN o bin con x.cmd seguido de espacio permite la inyeccion (CWE-78); precondicion de configuracion del usuario","grado":"Minor","id":"H2","origen":["C"],"reclasificado_desde":null,"tareas":["T-35"]},{"correccion":"deuda con destino T-32: corregir el texto de la Descripcion","estado":"deuda","evidencia":"docs/roadmap/2026-12-16-kairos-cliente/tasks.md:1222; skills/knowledge-services/backends/kairos.py:1017","gap":"la Descripcion de T-26 sigue diciendo error al caducar, pero tras revertir doctor.py una sesion caducada sale degradada con aviso","grado":"Minor","id":"H3","origen":["A"],"reclasificado_desde":null,"tareas":["T-26"]},{"correccion":"deuda con destino T-32: descartar no finitos antes de acotar","estado":"deuda","evidencia":"skills/knowledge-services/backends/kairos.py:370-371","gap":"regresion del acotado: un retry_after infinito lanza ValueError al redondear en vez de devolver transitorio; un kairos-mem conforme no lo emite","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-36"]}],"id":"R4:T-35,T-21,T-36,T-26","intento":4,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-21":"limpia","T-26":"limpia","T-35":"limpia","T-36":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"lanzamiento de binarios externos, shims de Windows y salida hacia cola y doctor"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"d645279..ccfa88b"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | el node de install.json no pasa por el filtro de shims: con node apuntando a un .cmd y un --root con & se ejecuta la orden inyectada (CWE-78); exige un install.json que el instalador nunca escribe (C) | T-35 | deuda aceptada: deuda con destino T-32, prioridad alta: aplicar el filtro de shims tambien a node | skills/knowledge-services/backends/kairos.py:196,269-273 (sonda f67probe/probe_f67c.py) |
| 2 | Minor | _SHIM no reconoce .cmd con espacio o punto final, que Windows ignora: KAIROS_MEM_BIN o bin con x.cmd seguido de espacio permite la inyeccion (CWE-78); precondicion de configuracion del usuario (C) | T-35 | deuda aceptada: deuda con destino T-32, prioridad alta: normalizar espacios y puntos finales antes de clasificar la extension | skills/knowledge-services/backends/kairos.py:122,152,269 (sonda f67probe/probe_f67c.py) |
| 3 | Minor | la Descripcion de T-26 sigue diciendo error al caducar, pero tras revertir doctor.py una sesion caducada sale degradada con aviso (A) | T-26 | deuda aceptada: deuda con destino T-32: corregir el texto de la Descripcion | docs/roadmap/2026-12-16-kairos-cliente/tasks.md:1222; skills/knowledge-services/backends/kairos.py:1017 |
| 4 | Minor | regresion del acotado: un retry_after infinito lanza ValueError al redondear en vez de devolver transitorio; un kairos-mem conforme no lo emite (B) | T-36 | deuda aceptada: deuda con destino T-32: descartar no finitos antes de acotar | skills/knowledge-services/backends/kairos.py:370-371 |

Selección (`review-lens-select`, `d645279..ccfa88b`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 4 Minor. Por tarea: T-35 limpia, T-21 limpia, T-36 limpia, T-26 limpia.
<!-- fin del registro de revisión -->


## Archivado 2026-12-17 — T-21 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `3e8e35a8f51a839da1d65ebf8fe97a4154b1f50abcf83e1d08ef9f0053b5c64b`.

**Evidencia (2026-12-17)** — RED `b8e29c1`, GREEN `6cbf5f1`:
- `episodic-sync.py --status` resume por iniciativa las tareas cerradas sin registro de hitos («N tareas cerradas anteriores al registro de hitos») sin listarlas y ofrece `--marcar-historico [--iniciativa <slug>]`; esa marca escribe solo `.ledger-write/historico.json` (idempotente, ids), sin tocar `tasks.md` ni `hitos.jsonl`; una tarea cerrada después vuelve al resumen. Con registro de hitos se siguen listando las tareas sin hito una a una (comportamiento previo).
- `knowledge-sync.py` de `Archivos` no hizo falta: el `--status` vive en `episodic-sync.py`.
- `python -m pytest -q skills/knowledge-services/scripts/test_status_por_iniciativa.py` → `5 passed`; con `test_episodic_sync.py`, `test_episodic_dry_run_verbose.py`, `test_episodic_relaciones.py` y `test_nucleo_sin_backend_concreto.py`: `82 passed`.

## Archivado 2026-12-17 — T-35 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `7d28c14b5b0f4bdda9c64237b0881edf13bf8f785ce431718ba9bf5e22d73543`.

**Evidencia (2026-12-17)** — RED `f3e2c4a`, GREEN `19a9d96`:
- `kairos.py`: `localizar_kairos_mem` (`KAIROS_MEM_BIN` → PATH → `bin` de `install.json`, solo la ruta; un `KAIROS_MEM_BIN` inexistente no cae al resto, como en `kairos-mem`), `_lanzador_kairos_mem` (`.mjs/.cjs/.js` con Node, sin shell) y `negociar_kairos_mem` (`version --json`: exige `contracts.cli == "1"`, expone `cli` y `memory`; sin `memory` compatible, `memoria_sesion: false` con aviso; ausente o incompatible → `KairosMemError` con «instala kairos-mem» y los comandos, o «actualiza kairos-mem»). Sin modo heredado ni lectura de credenciales.
- Doble de la CLI en Node: `scripts/fixtures/kairos_mem_doble.py` (probado con `.mjs`, `.cjs` y `.js`). Referencia en `references/kairos.md`.
- Decisión: la fila de `/doctor` no se añade aquí porque `health()` sigue sondeando por MCP hasta T-36 (que lo sustituye y ya trae `agent-kits/shared/doctor.py` en su `Archivos`); queda para T-36.
- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_mem_deteccion.py` → `13 passed`.
- `python -m pytest -q skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py` → `11 passed` (ambos juntos: `24 passed`).

## Archivado 2026-12-17 — T-35 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `d1236e7577577b1d5e84820685ca07b342663915568868ad6eaaf9e45f5f0def`.

**Evidencia fix1 (2026-12-17)** — RED `5a4ee63`, GREEN `92786e6`:
- Importante 1: la detección queda conectada. `_cliente_kairos_mem` negocia una vez por binario (`_negociado_en_arranque`) y todo cliente (`_cliente_escritura`, `_clientes`, `consultar`) falla con «instala kairos-mem…» o «actualiza kairos-mem…»; `health()`/`--check` añaden la fila `kairos-mem` con el estado y los contratos (`cli 1 · memory 1`), y degradada con el remedio si falta o es incompatible. `doctor.py` no cambia: pinta las filas de `health()`.
- Importante 2: `_ejecutar` usa `Popen` con grupo propio (`CREATE_NEW_PROCESS_GROUP` o `start_new_session`), y al vencer el plazo `taskkill /T /F` o `killpg` mata el árbol y no espera sin límite a las tuberías heredadas. Prueba con un shim `.cmd` (o `sh`) que lanza un `node` colgado: vuelve con `transitorio` y el hijo muere.
- Importante 3: `_resolver_node` recorre solo directorios absolutos del PATH (nunca el actual ni entradas vacías o relativas), y `localizar_kairos_mem` salta las entradas relativas. **Corrección (fix2):** el motivo de que la prueba del `node.bat` plantado no diera rojo no era Python 3.13, sino que la variable `NoDefaultCurrentDirectoryInExePath` estaba definida en el entorno; la prueba ya la quita con `monkeypatch.delenv` y vuelve a ser una guarda real.
- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_mem_deteccion.py` → `17 passed`; suite completa de `skills/knowledge-services/scripts` y `agent-kits/shared/test_seguridad_transversal_kairos_cliente.py` → `1007 passed, 1 skipped`.

## Archivado 2026-12-17 — T-26 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `03bd42d8e8da45fc84ed365f1f3d7c55c228813e6d2102816fcb4d3112feba25`.

**Evidencia (2026-12-17)** — RED `51efe9d`, GREEN `a171e8e`:
- `kairos.py` lee el `expires_at` de `kairos-mem status --json --root` en `health()`: fila `credencial` en aviso con 14 días o menos (con los días y el remedio `kairos-mem login`), en `error` si ya caducó, y nada si falta o es ilegible; con `logged_in: false` o exit 2/3 el remedio es `kairos-mem login` y no hay aviso de caducidad. Solo se usa `status`, nunca `token`.
- `agent-kits/shared/doctor.py`: el estado `error` de una fila de capacidad se pinta ❌ (antes salía ⚠️).
- `python -m pytest -q skills/knowledge-services/scripts/test_caducidad_credencial_aviso.py` → `8 passed`; con `test_kairos_doctor.py`, `test_check_no_aplica.py` y `test_kairos_mem_delegacion.py`: `51 passed`; `agent-kits/shared/test_doctor*.py` → `287 passed, 1 skipped`.

## Archivado 2026-12-17 — T-29 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `199c1bd97a922f993def133562f3aca7031629e8533fa80392977ffd34096513`.

**Evidencia (2026-12-17)** — RED `d1082dc`, GREEN `7188ddd`:
- `agent-kits/shared/test_seguridad_transversal_kairos_cliente.py` engancha los flujos de `kairos-mem` al canario, con el doble de la CLI en Node: detección y negociación, `status` y salud, `call` con cada código de salida (2, 3, 4, 5, 6, 7, 8 y 64), `/doctor`, `--check` y la captura episódica real por `episodic-sync` (rechazo 422, transitorio 429, incierto y sin sesión). El doble emite canarios en `message`, en el stderr, en `server_code`, en `status` (`token`, `access_token`, `project_id`) y en el `version`, y el hogar del usuario trae un almacén de credenciales con canarios.
- Comprueba que ningún secreto ni ruta del usuario sale por los argumentos de `kairos-mem`, el stdin de `call`, la cola, el dead-letter, los logs, la salida de `/doctor` y de `--check` ni los mensajes de error; que el adaptador solo abre el `install.json` del almacén (nunca `tokens/`), que ningún flujo usa `token`, y que ningún hook ni script que ejecutan conocen `kairos-mem`. Un caso de control demuestra que el canario detecta una fuga si el adaptador copia el `message`.
- Fallos reales que encontró y se corrigieron: `server_code` con un secreto salía en la respuesta y en la causa (ahora lista blanca `[a-z_]` y redacción); la fila de salud repetía el `project_id` de `status` (ya no lo repite); y la captura episódica en modo `kairos-mem` no estaba cableada (`plan`, `apply` y `politica_captura` pedían `write_key_file`, así que `episodic-sync` quedaba «sin clave de escritura» y la cola no recibía nada). Ahora `_puede_escribir` cubre el modo `kairos-mem`.
- Hallazgo sin corregir: con el `/doctor` por defecto la fila del backend sale «no comprobado» en esta máquina porque dos arranques de Node (`version` y `status`) no caben en el tope de 2,5 s; es del `/doctor`, no una fuga. Queda como observación para la revisión.
- Suite `skills/knowledge-services/scripts` → `1008 passed, 1 skipped`; subconjunto nuevo de seguridad → `63 passed`.
- Pendiente: la ronda de Lente C de contexto fresco y su corrección (la lanza el coordinador).

## Archivado 2026-12-17 — T-36 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `36c51d13b44ee3e8bd9413035dfb9637939a6a5466afdfab866bfd2bc65424e8`.

**Evidencia (2026-12-17)** — RED `331f432`, GREEN `ac824dc`:
- `kairos.py`: `ClienteKairosMem.call_tool` ejecuta `kairos-mem call <tool> --json --root --project --timeout-ms` (5 s lectura, 40 s escritura) con el cuerpo por stdin y sin shell; no usa `token`, no lee credenciales y no importa `mcp-client.py` (`_recursos_mcp` ya no se usa en esa ruta: los tres límites de cuerpo son `_LIMITE_CUERPO`). Traducción: 0 → resultado (un `isError` conserva las reglas de `errores.json`); 2, 3, 6 y 4 → `configuracion` (se queda en la cola, aplazada con backoff, remedio `kairos-mem login` o `login --scope write`); 5 → `transitorio` con `retry_after`; 7 → `permanente` con `http_status` y `server_code`; 8 → `incierto`; 64 → `KairosMemError`; plazo agotado → `incierto` en escritura y `transitorio` en lectura.
- Salud desde `kairos-mem status --json --root`: permisos por capacidad, sesión con remedio de login y fila `hechos` (aviso) solo si `features` declara y no trae `temporal_projection` (criterio movido de T-34).
- **Decisión:** el modo de `kairos-mem` se elige cuando la configuración no trae `read_key_file` ni `write_key_file` (`validar_config` y `campos_config` ya no piden URL ni claves en ese caso). El camino con claves y cliente MCP sigue en el fichero porque los tests heredados lo cubren; su retirada (T-38) pasó a `memoria-proveedor`.
- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_mem_delegacion.py` → `21 passed`; `test_delivery.py` y `agent-kits/shared/test_seguridad_transversal_kairos_cliente.py` en la suite completa: `1007 passed, 1 skipped`.

## Archivado 2026-12-18 — Revisión de dos lentes — intento 1: Fase 1 (T-01, T-02) - 1 Important del canario de T-02 y 6 Minor al fix1; Lente C sin hallazgos (T-01, T-02) (bytes sin cambios)

SHA-256 del bloque: `189719999f70bdbb33f7ea60646f6e2cbaa478ef4b782b6fe914459dd3c103f8`.

## Revisión de dos lentes — intento 1: Fase 1 (T-01, T-02) - 1 Important del canario de T-02 y 6 Minor al fix1; Lente C sin hallazgos (T-01, T-02)

**Veredicto del plugin**: gaps (T-02)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01","T-02"],"hallazgos":[{"correccion":"fix1","estado":"pendiente","evidencia":"test_seguridad_transversal_kairos_cliente.py:178-184,216-229 (sondas scratchpad kc/rev1)","gap":"el canario solo prueba el primer fallo: el servidor falso hace fallar todas las herramientas y los flujos cortan en capture_policy, asi que publish_document y remember nunca se llaman ni se escribe journal","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"fix1","estado":"pendiente","evidencia":"contrato.py:50-58","gap":"el validador rechaza null en los opcionales expires_at, key, capabilities y features","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"fix1","estado":"pendiente","evidencia":"contrato.py:16,48,95-96","gap":"project_ids y scopes sin comprobacion de tipo; actor falso o lista pasa; un 429 sin cabecera Retry-After pasa","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"fix1","estado":"pendiente","evidencia":"test_kairos_contrato_fixtures.py:116-120","gap":"el test de codigos no compara codigos_error ni campos_opcionales_aditivos del JSON congelado con las constantes del validador","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"fix1","estado":"pendiente","evidencia":"test_seguridad_transversal_kairos_cliente.py:254","gap":"el flujo doctor esta exento de comprobar que usa la credencial","grado":"Minor","id":"H5","origen":["B"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"fix1","estado":"pendiente","evidencia":"test_seguridad_transversal_kairos_cliente.py:75-92","gap":"el analisis de hooks no sigue los scripts que ejecutan (journal, knowledge-find, progress-report)","grado":"Minor","id":"H6","origen":["B"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"fix1","estado":"pendiente","evidencia":"error_500_interno.json:18; error_403_cloudflare_1010_json.json:21","gap":"internal_error y los cuerpos del 403 de Cloudflare no estan marcados como ilustrativos en las fixtures","grado":"Minor","id":"H7","origen":["A"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"la base correcta de la puerta es 84ad167, tras los commits de PM; con ella sale 0","estado":"rebatido","evidencia":"scope-check --base 84ad167 exit 0","gap":"scope-check con base af5bfb6 sale 1 por los artefactos de PM de la propia iniciativa","grado":"Minor","id":"H8","origen":["A"],"reclasificado_desde":null,"tareas":["T-01"]}],"id":"R1:T-01,T-02","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-01":"limpia","T-02":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"canario de secretos y fixtures de contrato con forma de credencial"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"af5bfb6..3a3622b"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | el canario solo prueba el primer fallo: el servidor falso hace fallar todas las herramientas y los flujos cortan en capture_policy, asi que publish_document y remember nunca se llaman ni se escribe journal (B) | T-02 | pendiente: fix1 | test_seguridad_transversal_kairos_cliente.py:178-184,216-229 (sondas scratchpad kc/rev1) |
| 2 | Minor | el validador rechaza null en los opcionales expires_at, key, capabilities y features (B) | T-01 | pendiente: fix1 | contrato.py:50-58 |
| 3 | Minor | project_ids y scopes sin comprobacion de tipo; actor falso o lista pasa; un 429 sin cabecera Retry-After pasa (B) | T-01 | pendiente: fix1 | contrato.py:16,48,95-96 |
| 4 | Minor | el test de codigos no compara codigos_error ni campos_opcionales_aditivos del JSON congelado con las constantes del validador (B) | T-01 | pendiente: fix1 | test_kairos_contrato_fixtures.py:116-120 |
| 5 | Minor | el flujo doctor esta exento de comprobar que usa la credencial (B) | T-02 | pendiente: fix1 | test_seguridad_transversal_kairos_cliente.py:254 |
| 6 | Minor | el analisis de hooks no sigue los scripts que ejecutan (journal, knowledge-find, progress-report) (B) | T-02 | pendiente: fix1 | test_seguridad_transversal_kairos_cliente.py:75-92 |
| 7 | Minor | internal_error y los cuerpos del 403 de Cloudflare no estan marcados como ilustrativos en las fixtures (A) | T-01 | pendiente: fix1 | error_500_interno.json:18; error_403_cloudflare_1010_json.json:21 |
| 8 | Minor | scope-check con base af5bfb6 sale 1 por los artefactos de PM de la propia iniciativa (A) | T-01 | descartado (rebatido): la base correcta de la puerta es 84ad167, tras los commits de PM; con ella sale 0 | scope-check --base 84ad167 exit 0 |

Selección (`review-lens-select`, `af5bfb6..3a3622b`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 1 Important, 7 Minor. Por tarea: T-01 limpia, T-02 con hallazgos.
<!-- fin del registro de revisión -->


## Archivado 2026-12-18 — Revisión de dos lentes — intento 2: Fase 1 (T-01, T-02) - Minor de T-01 corregidos; 1 Important del canario del cliente MCP en T-02 y 1 Minor al fix2 (T-01, T-02) (bytes sin cambios)

SHA-256 del bloque: `e777bab318e605b424093106a5497569cee665cd31f9a42f404a29823ba37ff6`.

## Revisión de dos lentes — intento 2: Fase 1 (T-01, T-02) - Minor de T-01 corregidos; 1 Important del canario del cliente MCP en T-02 y 1 Minor al fix2 (T-01, T-02)

**Veredicto del plugin**: gaps (T-02)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01","T-02"],"hallazgos":[{"correccion":"fix2","estado":"pendiente","evidencia":"test_seguridad_transversal_kairos_cliente.py:243; servidor_kairos_cooperante.py:45-54 (sondas scratchpad kc/rev2/sondas)","gap":"los dos casos cliente-mcp no ejercitan ninguna herramienta: McpClient anade otro /mcp/ y pide /mcp/mcp/, el servidor responde 404 y herramientas_llamadas cuenta cualquier cuerpo sin mirar ruta ni estado; una fuga solo en lecturas no la detectaria ningun caso","grado":"Important","id":"H1","origen":["A"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"fix2","estado":"pendiente","evidencia":"test_seguridad_transversal_kairos_cliente.py:230","gap":"doctor-falla-la-politica fallo 1 de 7 con la maquina cargada: la prueba tarda entre 8 y 75 s frente a un timeout de 60","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-02"]}],"id":"R2:T-01,T-02","intento":2,"lentes":{"A":"hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-01":"limpia","T-02":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"canario de secretos y servidor cooperante"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"b44adf9~1..c31b33c"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | los dos casos cliente-mcp no ejercitan ninguna herramienta: McpClient anade otro /mcp/ y pide /mcp/mcp/, el servidor responde 404 y herramientas_llamadas cuenta cualquier cuerpo sin mirar ruta ni estado; una fuga solo en lecturas no la detectaria ningun caso (A) | T-02 | pendiente: fix2 | test_seguridad_transversal_kairos_cliente.py:243; servidor_kairos_cooperante.py:45-54 (sondas scratchpad kc/rev2/sondas) |
| 2 | Minor | doctor-falla-la-politica fallo 1 de 7 con la maquina cargada: la prueba tarda entre 8 y 75 s frente a un timeout de 60 (B) | T-02 | pendiente: fix2 | test_seguridad_transversal_kairos_cliente.py:230 |

Selección (`review-lens-select`, `b44adf9~1..c31b33c`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 1 Important, 1 Minor. Por tarea: T-01 limpia, T-02 con hallazgos.
<!-- fin del registro de revisión -->


## Archivado 2026-12-18 — Revisión de dos lentes — intento 1: Fase 2 (T-03, T-04) - 1 Important de T-04 y 4 Minor al fix1 (T-03, T-04) (bytes sin cambios)

SHA-256 del bloque: `83e0b797c26d9ae9dffa8ef3b05b34280c47b3f546e14f6b7f6a70726da99d4c`.

## Revisión de dos lentes — intento 1: Fase 2 (T-03, T-04) - 1 Important de T-04 y 4 Minor al fix1 (T-03, T-04)

**Veredicto del plugin**: gaps (T-04)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-03","T-04"],"hallazgos":[{"correccion":"fix1","estado":"pendiente","evidencia":"agent-kits/shared/mcp-client.py:437-446 (sonda scratchpad kc/f2rev1/probe.py)","gap":"un 403 forbidden del propio servidor detras de Cloudflare se clasifica como bloqueo del proxy: Server cloudflare va en todas las respuestas y behind_proxy se mira antes que code forbidden","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-04"]},{"correccion":"fix1","estado":"pendiente","evidencia":"mcp-client.py:424-425; kairos.py:1986; _delivery.py:620-623","gap":"un 422 en una lectura de conciliacion pasa ahora a permanente y manda el item a dead-letter; CA-04 solo lo pide al enviar un evento","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-04"]},{"correccion":"fix1","estado":"pendiente","evidencia":"mcp-client.py:64; install/providers.mjs:386-387","gap":"en la instalacion npx para Codex el User-Agent sale desconocida porque no se busca .codex-plugin/plugin.json","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"fix1","estado":"pendiente","evidencia":"mcp-client.py:64","gap":"el User-Agent puede llevar la version del package.json del proyecto del usuario en OpenCode con alcance de proyecto (CWE-200)","grado":"Minor","id":"H4","origen":["C"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"fix1","estado":"pendiente","evidencia":"mcp-client.py:83,413","gap":"el filtro de error_code admite 64 caracteres y solo excluye la credencial completa: pasan un hex de 64 o un fragmento de la credencial; hoy no se guarda en ningun sitio (CWE-532)","grado":"Minor","id":"H5","origen":["C"],"reclasificado_desde":null,"tareas":["T-04"]}],"id":"R1:T-03,T-04","intento":1,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-03":"limpia","T-04":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"clasificacion de errores que copia codigos del servidor y User-Agent"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"c31b33c..43eea2b"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | un 403 forbidden del propio servidor detras de Cloudflare se clasifica como bloqueo del proxy: Server cloudflare va en todas las respuestas y behind_proxy se mira antes que code forbidden (B) | T-04 | pendiente: fix1 | agent-kits/shared/mcp-client.py:437-446 (sonda scratchpad kc/f2rev1/probe.py) |
| 2 | Minor | un 422 en una lectura de conciliacion pasa ahora a permanente y manda el item a dead-letter; CA-04 solo lo pide al enviar un evento (B) | T-04 | pendiente: fix1 | mcp-client.py:424-425; kairos.py:1986; _delivery.py:620-623 |
| 3 | Minor | en la instalacion npx para Codex el User-Agent sale desconocida porque no se busca .codex-plugin/plugin.json (B) | T-03 | pendiente: fix1 | mcp-client.py:64; install/providers.mjs:386-387 |
| 4 | Minor | el User-Agent puede llevar la version del package.json del proyecto del usuario en OpenCode con alcance de proyecto (CWE-200) (C) | T-03 | pendiente: fix1 | mcp-client.py:64 |
| 5 | Minor | el filtro de error_code admite 64 caracteres y solo excluye la credencial completa: pasan un hex de 64 o un fragmento de la credencial; hoy no se guarda en ningun sitio (CWE-532) (C) | T-04 | pendiente: fix1 | mcp-client.py:83,413 |

Selección (`review-lens-select`, `c31b33c..43eea2b`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 1 Important, 4 Minor. Por tarea: T-03 limpia, T-04 con hallazgos.
<!-- fin del registro de revisión -->


## Archivado 2026-12-18 — Revisión de dos lentes — intento 3: Fase 1 (T-01, T-02) - fix2 verificado; 0 Critical ni Important; 1 Minor de estabilidad del arnes a deuda (T-01, T-02) (bytes sin cambios)

SHA-256 del bloque: `ef951ad4e478f3108d5d98d66133565c2953e1e4ebe66eee7452182500a1e328`.

## Revisión de dos lentes — intento 3: Fase 1 (T-01, T-02) - fix2 verificado; 0 Critical ni Important; 1 Minor de estabilidad del arnes a deuda (T-01, T-02)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01","T-02"],"hallazgos":[{"correccion":"deuda con destino el fix1 de la Fase 2 (T-04)","estado":"deuda","evidencia":"tests/integration/kairos-it.py:52 (instantaneas scratchpad kc/rev3, run3 y run4)","gap":"con la maquina cargada, el arnes que prepara el directorio de claves agota el timeout de 10 s de PowerShell para la ACL y el caso del canario falla en preparacion","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-02"]}],"id":"R3:T-01,T-02","intento":3,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-01":"limpia","T-02":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"canario de secretos y servidor cooperante"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"1ea8cb4~1..b2e15c3"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | con la maquina cargada, el arnes que prepara el directorio de claves agota el timeout de 10 s de PowerShell para la ACL y el caso del canario falla en preparacion (B) | T-02 | deuda aceptada: deuda con destino el fix1 de la Fase 2 (T-04) | tests/integration/kairos-it.py:52 (instantaneas scratchpad kc/rev3, run3 y run4) |

Selección (`review-lens-select`, `1ea8cb4~1..b2e15c3`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 1 Minor. Por tarea: T-01 limpia, T-02 limpia.
<!-- fin del registro de revisión -->


## Archivado 2026-12-18 — Revisión de dos lentes — intento 2: Fase 2 (T-03, T-04) - fix1 verificado; 0 Critical ni Important; 1 Minor del arnes a deuda (T-03, T-04) (bytes sin cambios)

SHA-256 del bloque: `184719599543030bfc341fe96fe30c99be0f86fede8025ca63a9a3ebefbafd68`.

## Revisión de dos lentes — intento 2: Fase 2 (T-03, T-04) - fix1 verificado; 0 Critical ni Important; 1 Minor del arnes a deuda (T-03, T-04)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-03","T-04"],"hallazgos":[{"correccion":"deuda con destino el fix1 de la Fase 3 (decodificar con errors replace; solo se usa el SID ASCII)","estado":"deuda","evidencia":"tests/integration/kairos-it.py:43","gap":"la salida de whoami se decodifica con la codificacion del sistema y whoami escribe en la pagina OEM: un usuario o dominio con caracteres como la u con dieresis lanza UnicodeDecodeError en vez del error claro","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-02"]}],"id":"R2:T-03,T-04","intento":2,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-03":"limpia","T-04":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"clasificacion de errores, filtro de error_code y ACL de claves"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"933279f..a17c377"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | la salida de whoami se decodifica con la codificacion del sistema y whoami escribe en la pagina OEM: un usuario o dominio con caracteres como la u con dieresis lanza UnicodeDecodeError en vez del error claro (B) | T-02 | deuda aceptada: deuda con destino el fix1 de la Fase 3 (decodificar con errors replace; solo se usa el SID ASCII) | tests/integration/kairos-it.py:43 |

Selección (`review-lens-select`, `933279f..a17c377`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 1 Minor. Por tarea: T-03 limpia, T-04 limpia.
<!-- fin del registro de revisión -->


## Archivado 2026-12-18 — T-03 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `bfa786245941927c2d2fe0fbecaa9efde3162034099cc661679ad8739c5fa49b`.

**Evidencia (2026-12-16)** — RED `ace1b5a` (compartido con T-04), GREEN `1ed307c`:
- `python -m pytest -q agent-kits/shared/test_mcp_client_user_agent.py` → `10 passed` (toda petición lleva `User-Agent: custom-agents/<versión de package.json>` una sola vez; el servidor falso que responde 403 de proxy a `Python-urllib` deja pasar al cliente; sin manifiesto, `desconocida`; tras la primera petición no se abre ningún fichero; importar el cliente no abre ficheros).
- `python -m pytest -q agent-kits/shared/test_mcp_client.py agent-kits/shared/test_mcp_client_errores.py agent-kits/shared/test_mcp_client_http.py` → sin regresiones (148 passed junto a T-04).
- Desviación: la versión se resuelve **una vez en la primera petición del proceso** (`functools.cache`), no al importar: `test_backends_init` prohíbe que importar un adaptador abra ficheros y `claude_mem`/`kairos` importan este cliente. Ningún hook hace red, así que no hay lectura en un hook. `package.json` (declarado en `Archivos`) no se ha tocado.

## Archivado 2026-12-18 — T-04 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `2f3ca1f406f36e25238f246b9070c71ae27b24961ca90de53204e0409688b7c2`.

**Evidencia (2026-12-16)** — RED `ace1b5a`, GREEN `1ed307c`:
- `python -m pytest -q agent-kits/shared/test_mcp_client_clasificacion_errores.py` → `26 passed` (una prueba por fila de la tabla, alimentada con las fixtures de contrato `6d8590b`: 401 `credencial_rechazada`, 403 `forbidden` con `cause: sin_permiso`, 403 de Cloudflare con `cause: bloqueado_por_proxy`, `proxy_code` y remedio sin `MEMORY_ALLOWED_ORIGINS`, 429 transitorio con `Retry-After` y `error_code`, 5xx transitorio al leer e incierto al escribir, 422 permanente con `cause: rechazo_permanente`).
- `python -m pytest -q agent-kits/shared/test_seguridad_transversal_kairos_cliente.py tests/test_hook_network_egress.py tests/test_kairos_it_harness.py` → `215 passed in 497.26s`; `python -m pytest -q skills/knowledge-services/scripts agent-kits/shared/test_mcp_client*.py` → `936 passed` (+1 fallo de `test_nucleo_sin_backend_concreto` por la palabra del backend en un docstring, corregido y vuelto a pasar: 11 passed).
- Sin cambiar la interfaz: los consumidores (`kairos.py`, `_delivery.py`, `mcp_fixture`) siguen usando `status`; se añaden `cause`, `error_code` y `proxy_code`, y `status` de un 403 sigue siendo `configuracion`. Un 5xx tras escribir pasa a `incierto` (antes solo 502 y 504). El código de error solo se copia si es un token corto en minúsculas y no contiene la credencial; nunca el texto del servidor.
- Dudas: «si supera el plazo, reencola» lo hace el motor de entrega con el `retry_after` que ya devuelve el cliente (que además difiere las llamadas siguientes); `too_many_streams` se trata como el resto de 429. El host distinto del `resource` solo es posible por redirección (el cliente no admite otra URL por llamada): la redirección se rechaza y un test comprueba que no llega nada al otro servidor.
- RED de T-03 y T-04 en un único commit por compartir fixture y cliente; los GREEN, también.
