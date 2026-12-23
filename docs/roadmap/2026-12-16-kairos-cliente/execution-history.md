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

## Archivado 2026-12-21 — Revisión de dos lentes — intento 1: Fase 4 (T-08 a T-12) - 2 Important en T-09 y T-11 y 4 Minor al fix1; Lente C sin hallazgos (T-08, T-09, T-10, T-11, T-12) (bytes sin cambios)

SHA-256 del bloque: `7dd208d6de822a87049438c67c5310e68e5954cc9358155a896ab8b573a24269`.

## Revisión de dos lentes — intento 1: Fase 4 (T-08 a T-12) - 2 Important en T-09 y T-11 y 4 Minor al fix1; Lente C sin hallazgos (T-08, T-09, T-10, T-11, T-12)

**Veredicto del plugin**: gaps (T-09, T-11)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-08","T-09","T-10","T-11","T-12"],"hallazgos":[{"correccion":"fix1","estado":"pendiente","evidencia":"agent-kits/shared/journal.py:2473,1719 (sonda scratchpad kc/f4rev1/probe)","gap":"sin turnos capturados (sesion.captura false) una sesion de varios turnos con el trabajo ya comiteado se toma como a lo sumo un turno y se descarta; contradice ante la duda se conserva","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-09"]},{"correccion":"fix1","estado":"pendiente","evidencia":"agent-kits/shared/journal.py:2489,2491 (sonda probe2)","gap":"depurar --apply borra entradas del formato anterior (v1.16.0-v1.17.1, sin turnos ni resumen_por) que tienen resumen real, porque trata los campos ausentes como 0; incumple CA-07","grado":"Important","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-11"]},{"correccion":"fix1","estado":"pendiente","evidencia":"agent-kits/shared/journal.py:2444-2448","gap":"la regla de mas de un turno se evalua por tramo de la sesion: una sesion reanudada de 2 turnos con un cierre entre medias queda con 0 entradas","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-09"]},{"correccion":"fix1","estado":"pendiente","evidencia":"agent-kits/shared/journal.py:2483 frente a 1702","gap":"el descarte repite un escaneo completo del journal que ya hizo draft (unos 4 s con 100 entradas en maquina cargada), solo en replay y recover","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-09"]},{"correccion":"fix1","estado":"pendiente","evidencia":"docs/observability.md:181; docs/en/observability.md:182","gap":"observability ES y EN siguen diciendo que el resumen lleva la primera decision, contradiciendo la misma fila","grado":"Minor","id":"H5","origen":["A"],"reclasificado_desde":null,"tareas":["T-10"]},{"correccion":"fix1: marcar con nota o reformular el criterio","estado":"pendiente","evidencia":"tasks.md bloque T-08","gap":"el criterio 1 de T-08 sigue sin marcar: el informe en testing no existe (lo reserva la guardia a qa) y las muestras no son reales; la evidencia del ledger lo cubre","grado":"Minor","id":"H6","origen":["A"],"reclasificado_desde":null,"tareas":["T-08"]}],"id":"R1:T-08,T-09,T-10,T-11,T-12","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-08":"limpia","T-09":"con-hallazgos","T-10":"limpia","T-11":"con-hallazgos","T-12":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"hooks del journal: privacidad y egress"},"D":{"marcada":false,"motivo":"sin motivos por ruta; la lente B midio el escaneo de descartes"},"rango":"ec4ac43..e0f042c"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | sin turnos capturados (sesion.captura false) una sesion de varios turnos con el trabajo ya comiteado se toma como a lo sumo un turno y se descarta; contradice ante la duda se conserva (B) | T-09 | pendiente: fix1 | agent-kits/shared/journal.py:2473,1719 (sonda scratchpad kc/f4rev1/probe) |
| 2 | Important | depurar --apply borra entradas del formato anterior (v1.16.0-v1.17.1, sin turnos ni resumen_por) que tienen resumen real, porque trata los campos ausentes como 0; incumple CA-07 (B) | T-11 | pendiente: fix1 | agent-kits/shared/journal.py:2489,2491 (sonda probe2) |
| 3 | Minor | la regla de mas de un turno se evalua por tramo de la sesion: una sesion reanudada de 2 turnos con un cierre entre medias queda con 0 entradas (B) | T-09 | pendiente: fix1 | agent-kits/shared/journal.py:2444-2448 |
| 4 | Minor | el descarte repite un escaneo completo del journal que ya hizo draft (unos 4 s con 100 entradas en maquina cargada), solo en replay y recover (B) | T-09 | pendiente: fix1 | agent-kits/shared/journal.py:2483 frente a 1702 |
| 5 | Minor | observability ES y EN siguen diciendo que el resumen lleva la primera decision, contradiciendo la misma fila (A) | T-10 | pendiente: fix1 | docs/observability.md:181; docs/en/observability.md:182 |
| 6 | Minor | el criterio 1 de T-08 sigue sin marcar: el informe en testing no existe (lo reserva la guardia a qa) y las muestras no son reales; la evidencia del ledger lo cubre (A) | T-08 | pendiente: fix1: marcar con nota o reformular el criterio | tasks.md bloque T-08 |

Selección (`review-lens-select`, `ec4ac43..e0f042c`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 2 Important, 4 Minor. Por tarea: T-08 limpia, T-09 con hallazgos, T-10 limpia, T-11 con hallazgos, T-12 limpia.
<!-- fin del registro de revisión -->


## Archivado 2026-12-21 — Revisión de dos lentes — intento 2: Fase 4 (T-08 a T-12) - fix1 verificado; 1 Important de depurar en T-11 y 3 Minor al fix2 (T-08, T-09, T-10, T-11, T-12) (bytes sin cambios)

SHA-256 del bloque: `09d187af379db2b52f48816431711d746c6abb0e5f4394b8d3431b835f67161a`.

## Revisión de dos lentes — intento 2: Fase 4 (T-08 a T-12) - fix1 verificado; 1 Important de depurar en T-11 y 3 Minor al fix2 (T-08, T-09, T-10, T-11, T-12)

**Veredicto del plugin**: gaps (T-11)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-08","T-09","T-10","T-11","T-12"],"hallazgos":[{"correccion":"fix2","estado":"pendiente","evidencia":"agent-kits/shared/journal.py:2508,2516 (sonda scratchpad kc/f4rev2/probe/probe3.py Q1)","gap":"depurar decide con sesion.captura de ahora y no con la del momento de la entrada: una entrada conservada con la captura apagada (con su aviso escrito) se borra en cuanto se reactiva la captura; misma clase que B2","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-11"]},{"correccion":"fix2","estado":"pendiente","evidencia":"agent-kits/shared/journal.py:2432,657 (sonda Q3)","gap":"el log de una sesion descartada se conserva; si el envelope de done se purga antes que el log, recover la toma por huerfana y la materializa con el arbol de otra sesion","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-09"]},{"correccion":"fix2","estado":"pendiente","evidencia":"docs/observability.md:89; docs/en/observability.md:89","gap":"la documentacion no recoge las excepciones nuevas: con la captura apagada se conserva y depurar no toca el formato anterior ni lo conservado con la captura apagada","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-09","T-11"]},{"correccion":"fix2","estado":"pendiente","evidencia":"agent-kits/shared/journal.py _entrada_de_sesion (sonda P8)","gap":"_entrada_de_sesion tarda 42 s con 800 entradas (28 s antes del fix) y draft y write la llaman cada uno al materializar: la busqueda se hace dos veces","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-09"]}],"id":"R2:T-08,T-09,T-10,T-11,T-12","intento":2,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-08":"limpia","T-09":"limpia","T-10":"limpia","T-11":"con-hallazgos","T-12":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"hooks del journal: privacidad y egress"},"D":{"marcada":false,"motivo":"sin motivos por ruta; la lente B midio la busqueda de la entrada de sesion"},"rango":"091aee9~1..f78de9e"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | depurar decide con sesion.captura de ahora y no con la del momento de la entrada: una entrada conservada con la captura apagada (con su aviso escrito) se borra en cuanto se reactiva la captura; misma clase que B2 (B) | T-11 | pendiente: fix2 | agent-kits/shared/journal.py:2508,2516 (sonda scratchpad kc/f4rev2/probe/probe3.py Q1) |
| 2 | Minor | el log de una sesion descartada se conserva; si el envelope de done se purga antes que el log, recover la toma por huerfana y la materializa con el arbol de otra sesion (B) | T-09 | pendiente: fix2 | agent-kits/shared/journal.py:2432,657 (sonda Q3) |
| 3 | Minor | la documentacion no recoge las excepciones nuevas: con la captura apagada se conserva y depurar no toca el formato anterior ni lo conservado con la captura apagada (B) | T-09, T-11 | pendiente: fix2 | docs/observability.md:89; docs/en/observability.md:89 |
| 4 | Minor | _entrada_de_sesion tarda 42 s con 800 entradas (28 s antes del fix) y draft y write la llaman cada uno al materializar: la busqueda se hace dos veces (B) | T-09 | pendiente: fix2 | agent-kits/shared/journal.py _entrada_de_sesion (sonda P8) |

Selección (`review-lens-select`, `091aee9~1..f78de9e`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 1 Important, 3 Minor. Por tarea: T-08 limpia, T-09 limpia, T-10 limpia, T-11 con hallazgos, T-12 limpia.
<!-- fin del registro de revisión -->


## Archivado 2026-12-21 — Revisión de dos lentes — intento 3: Fase 4 (T-08 a T-12) - fix2 verificado; 1 Important de depurar en T-11 aceptado como deuda porque el journal pasa a kairos-mem (T-08, T-09, T-10, T-11, T-12) (bytes sin cambios)

SHA-256 del bloque: `74c2b3f46f7ae06bd8eddb0c75d0e6295adc8ddae2dd2c0807d52c86912229db`.

## Revisión de dos lentes — intento 3: Fase 4 (T-08 a T-12) - fix2 verificado; 1 Important de depurar en T-11 aceptado como deuda porque el journal pasa a kairos-mem (T-08, T-09, T-10, T-11, T-12)

**Veredicto del plugin**: gaps (T-11)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-08","T-09","T-10","T-11","T-12"],"hallazgos":[{"correccion":"a cerrar como deuda: el journal entero, depurar incluido, pasa a kairos-mem segun el reparto de la memoria del 2026-12-17 (respuesta literal: pasa a kairos-mem como bien te ha dicho kairos); custom-agents lo retira en la v5.0.0 y el filtrado del journal viejo lo hace el importador de kairos-mem","estado":"pendiente","evidencia":"agent-kits/shared/journal.py:2537-2540,2462,2879 (sonda scratchpad kc/f4rev3/probe/legacy.py)","gap":"al quitar sesion.captura de depurar se relaja la puerta para las entradas sin marca: las escritas con la captura apagada por v4.2.0 o antes, y las de write --draft, pasan a candidatas y --apply las borra; tercera aparicion de la misma clase","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-11"]}],"id":"R3:T-08,T-09,T-10,T-11,T-12","intento":3,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-08":"limpia","T-09":"limpia","T-10":"limpia","T-11":"con-hallazgos","T-12":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"hooks del journal: privacidad y egress"},"D":{"marcada":false,"motivo":"la cache por firma la midio la lente B"},"rango":"18a2889~1..6dddfab"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | al quitar sesion.captura de depurar se relaja la puerta para las entradas sin marca: las escritas con la captura apagada por v4.2.0 o antes, y las de write --draft, pasan a candidatas y --apply las borra; tercera aparicion de la misma clase (B) | T-11 | pendiente: a cerrar como deuda: el journal entero, depurar incluido, pasa a kairos-mem segun el reparto de la memoria del 2026-12-17 (respuesta literal: pasa a kairos-mem como bien te ha dicho kairos); custom-agents lo retira en la v5.0.0 y el filtrado del journal viejo lo hace el importador de kairos-mem | agent-kits/shared/journal.py:2537-2540,2462,2879 (sonda scratchpad kc/f4rev3/probe/legacy.py) |

Selección (`review-lens-select`, `18a2889~1..6dddfab`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 1 Important, 0 Minor. Por tarea: T-08 limpia, T-09 limpia, T-10 limpia, T-11 con hallazgos, T-12 limpia.
<!-- fin del registro de revisión -->


## Archivado 2026-12-21 — Revisión de dos lentes — intento 4: Fase 4 (T-08 a T-12) - depurar en solo lectura cierra el Important del intento 3; sin hallazgos — ciclo 2, abierto con OK del usuario: «Quitar --apply» (T-08, T-09, T-10, T-11, T-12) (bytes sin cambios)

SHA-256 del bloque: `424af1f5245cda4cb908c7b93fc62829d9dc03b138a954a5bdfaea718adb3eb7`.

## Revisión de dos lentes — intento 4: Fase 4 (T-08 a T-12) - depurar en solo lectura cierra el Important del intento 3; sin hallazgos — ciclo 2, abierto con OK del usuario: «Quitar --apply» (T-08, T-09, T-10, T-11, T-12)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-08","T-09","T-10","T-11","T-12"],"hallazgos":[],"id":"R4:T-08,T-09,T-10,T-11,T-12","intento":4,"lentes":{"A":"sin-hallazgos","B":"sin-hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-08":"limpia","T-09":"limpia","T-10":"limpia","T-11":"limpia","T-12":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"marcada a mano: el diff toca el borrado del journal"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"7a090b7..ad49012"},"version":1}
```

Selección (`review-lens-select`, `7a090b7..ad49012`): C marcada · D no marcada.
Lentes: A sin hallazgos · B sin hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 0 Minor. Por tarea: T-08 limpia, T-09 limpia, T-10 limpia, T-11 limpia, T-12 limpia.
<!-- fin del registro de revisión -->

## Archivado 2026-12-21 — T-09 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `15c37eb6ffa2f71931f2d1103d245f789cf909238115840e1a182c9e2d300a1a`.

**Evidencia (2026-12-17)** — RED `b5deb96`, GREEN `85a481e`:
- Filtro por `agent_id` no vacío (nunca por `agent_type` solo, que `SessionStart` trae con `--agent`): `journal-prompt.capture` no registra el turno y `journal-capture._capture_end` no deja envelope. Sin git ni red en la captura (test que prohíbe `subprocess`).
- Al materializar (`replay` y `recover`): una sesión de a lo sumo un turno sin ficheros tocados (sin contar el estado del propio plugin en `.claude/`), tareas cambiadas, marcadores, decisiones ni pendientes no crea entrada; su cierre se completa como `descartado` con el motivo `sin_cambios_y_a_lo_sumo_un_turno` (`descartadas` y `motivos_descartadas` en el resultado, solo cuando hay descartes, sin texto del turno) y se retira su estado. Se conserva sin git (el aviso «git no disponible» queda en la entrada), con entrada previa, con resumen manual y en la escritura manual.
- `python -m pytest -q agent-kits/shared/test_journal_filtro_de_sesiones.py` → `18 passed`; `agent-kits/shared -k journal` → `468 passed, 11 skipped`; `tests/test_hooks_shell.py tests/test_hook_network_egress.py tests/test_session_context.py tests/test_export_interop.py` → `354 passed, 1 skipped` tras actualizar el golden; `python scripts/export-interop.py --check` → 86 ficheros al día.
- Plazo de `SessionEnd` (Windows): `scripts/bench-session-end.py --iterations 40` con el código anterior y el nuevo, alternados cinco veces en la misma máquina saturada: p50 mediana ≈139 ms antes y ≈108 ms después (ruido de ±50 %, sin diferencia atribuible); el filtro añade una comprobación de un campo del payload. En esta máquina cargada ambos superan los 100 ms del umbral de CI (CA-02); no se ha comparado en el runner de referencia.
- Dudas: una sesión de un turno cuyo trabajo ya se comiteó antes del cierre aparece sin cambios y se descarta; el criterio de «turno sin cambios» es el que eligió el usuario. Cambios fuera del `Archivos` original: `journal-prompt.py` (captura de turnos) y `agent-kits/shared/test_journal.py` (una prueba que cerraba una sesión sin cambios ahora crea un cambio), declarados aquí.

## Archivado 2026-12-21 — T-09 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `3d0d314b20b551e0e90eda77a7eaee1f568b563491f749f7f3c7c1e80e0d922c`.

**Evidencia fix1 (2026-12-17)** — RED `091aee9`, GREEN `f78de9e`:
- Important: con `sesion.captura: false` nadie registra los turnos y «0 turnos» no es un dato: la sesión se conserva y la entrada dice «conservada: captura apagada, no se conoce el número de turnos».
- Minor: una sesión reanudada cuenta los turnos de todos sus tramos (el estado de una sesión descartada se conserva hasta que la retención o `recover` lo limpian, así un segundo tramo suma al primero) y el descarte reutiliza el `previa` que ya calculó `draft` (una sola lectura del journal, con test).
- `python -m pytest -q agent-kits/shared/test_journal_filtro_de_sesiones.py` → `21 passed`; `agent-kits/shared -k journal` → `476 passed, 11 skipped`.

## Archivado 2026-12-21 — T-10 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `5955516243eb797288fc895fcf0ae71d65a736124cd5d063edad87eb0582a8a8`.

**Evidencia (2026-12-17)** — RED `533ea2c`, GREEN `f000560`:
- Sin iniciativa: «Sesión sin iniciativa: N turno(s), ficheros tocados: a, b, c (+k más)»; con iniciativa: «Sesión sobre X: N turno(s), K decisión(es), M pendiente(s)». Las decisiones y pendientes extraídos son citas del turno: se cuentan y nunca se copian (decisión del usuario: el resumen determinista nunca es una cita). Un turno `<private>` no aporta nada.
- `python -m pytest -q agent-kits/shared/test_journal_resumen_sin_cita.py` → `12 passed` (busca el texto distintivo del turno en el resumen: no aparece, con y sin iniciativa). Se actualizaron dos pruebas de `test_journal.py` y el golden `tests/fixtures/session-context-golden.json`, que esperaban la cita.

## Archivado 2026-12-21 — T-11 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `992f9f64b3dbb4c59c5b4df3a650d6990cdb970dadc102906f35c63896a3db0b`.

**Evidencia (2026-12-17)** — RED `570dfa1`, GREEN `5da1048`:
- `journal.py depurar [--apply] [--json]`: lista las entradas basura (hechas por el hook o `recover`, de resumen determinista, de a lo sumo un turno, sin ficheros tocados, tareas, marcadores, decisiones, pendientes ni continuidad, y sin el aviso de falta de git) y solo con `--apply` las borra y regenera el índice; conserva las de resumen real, por IA, manuales y las ajenas al formato. Documentado en `docs/observability.md` y `docs/en/observability.md`.
- `python -m pytest -q agent-kits/shared/test_journal_depuracion.py` → `9 passed` (sin `--apply` no borra nada).

## Archivado 2026-12-21 — T-11 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `e42ce27b94ace0484419c6214047f92d5285701be8446e7786bb586b1b03a49f`.

**Evidencia fix1 (2026-12-17)** — RED `091aee9`, GREEN `f78de9e`:
- Important: un campo ausente no es 0. `depurar` solo considera candidata una entrada con `turnos` y `resumen_por: determinista` presentes (las del formato anterior, v1.16.0 a v1.17.1, no los tienen y no se tocan aunque tengan un resumen real); con `sesion.captura: false` ningún recuento de turnos es fiable y no hay candidatas; un resumen manual, por IA o enriquecido no se borra nunca.
- `python -m pytest -q agent-kits/shared/test_journal_depuracion.py` → `14 passed`.

## Archivado 2026-12-23 — T-01 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `d41794ad96831ceef283bdd8b43331d6f0ec9ea6f7cef6cce63e02c2bf6a1757`.

**Evidencia fix1 (2026-12-16)** — commits RED `b44adf9` y GREEN `588283f`: el validador acepta `null` como ausencia en `expires_at`, `key`, `capabilities` y `features`; tipa `project_ids`, `scopes` (listas de texto) y `actor` (texto u objeto); exige la cabecera `Retry-After` en un 429; las constantes se comparan con `contrato_cerrado.json`; `internal_error`, los cuerpos de Cloudflare, el código 422 y el tipo de `actor` figuran como `ilustrativo` en sus fixtures. `python -m pytest -q skills/knowledge-services/scripts/test_kairos_contrato_fixtures.py` → `75 passed in 12.92s`; con `test_nucleo_sin_backend_concreto.py` → `86 passed in 6.68s`.

## Archivado 2026-12-23 — T-02 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `63056c7dd30ccc5e52a82698f4c81caea1d19483b53be20b38a9761e5195d924`.

**Evidencia deuda (2026-12-17)** — RED `7cffd1d`, GREEN `477ee40`: `whoami` escribe en la página OEM; `private_key_dir` lo decodifica con `errors="replace"` porque solo usa el SID (ASCII). `python -m pytest -q tests/test_kairos_it_clave_privada.py` → `4 passed` (incluye un nombre con el byte 0x81 de cp850).

## Archivado 2026-12-23 — T-03 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `914588e6919d0b6cad13a8281b20faae56676dd42ee0bb268fb6d2c6145bbca2`.

**Evidencia fix1 (2026-12-17)** — RED `85dbb19`, GREEN `da4be2c`:
- La versión del User-Agent sale solo de los manifiestos del propio bundle, reconocidos por su `name` (`package.json` `@daycry/custom-agents`, `.claude-plugin/plugin.json` y `.codex-plugin/plugin.json` `custom-agents`): una instalación npx de Codex ya no cae en `desconocida` y el `package.json` del proyecto del usuario no aporta su versión (CWE-200).
- `python -m pytest -q agent-kits/shared/test_mcp_client_user_agent.py` → 15 passed; con `test_mcp_client*.py` y `test_mcp_client_clasificacion_errores.py` → sin regresiones.

## Archivado 2026-12-23 — T-04 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `39a48723a98c6f53d8a8eaff7018ccf1c0f1c63322f05c16ac028e024e04a818`.

**Evidencia fix1 (2026-12-17)** — RED `85dbb19`, GREEN `da4be2c`:
- Important: un 403 `forbidden` del propio servicio con `Server: cloudflare` y `CF-RAY` es `sin_permiso`. El bloqueo del proxy solo se declara con un `error_code` 1xxx de Cloudflare (JSON) o su página de error («error code: 1xxx») y sin el JSON de error del servicio; la cabecera `Server` no prueba nada. Tests directos sobre `_http_failure` (el servidor falso ya añade su propio `Server`, por eso el test por HTTP solo no lo cubría).
- Minor: el 422 permanente (`cause: rechazo_permanente`) solo aplica al enviar un evento (`write=True`); al leer conserva su clase anterior. El `error_code` se copia solo si es `[a-z_]{1,40}` y no repite un fragmento de 6 caracteres de la credencial.
- `python -m pytest -q agent-kits/shared/test_mcp_client_clasificacion_errores.py` → `48 passed`; la suite `knowledge-services/scripts` + `test_mcp_client*.py` + `test_seguridad_transversal_kairos_cliente.py` + `tests/test_hook_network_egress.py` + `tests/test_kairos_it_harness.py` + `tests/test_kairos_it_clave_privada.py` → `1192 passed, 1 skipped in 730 s`.

## Archivado 2026-12-23 — T-06 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `ec79dc313ebd4f0eff5a24bb9d1d5c1c04d8d96cecb2bc5e92f3c803242938c7`.

**Evidencia fix1 (2026-12-17)** — RED `98a2e32`, GREEN `5f83867`:
- C1: las comprobaciones de recibo viven ahora en el gate y en `apply` (reglas comunes `estado_de_recibos` y `errores_de_recibo`), no solo en `recertify`. `already_certified` y `changed_after_certification` bloquean en los tres. **Decisión de seguridad:** una entrada editada a mano tras su recibo no se recertifica (ni siquiera con aviso al curador): aprobar su recibo la blanquearía; la vía es revertir o proponer el contenido como entrada nueva. Documentada en `docs/agents/knowledge-curator.md`.
- C2: el frontmatter del candidato (sin `recertifica_sha256`) debe coincidir con el de la entrada (sin `estado`): `fuentes`, `tags`, `category`, evidencia, origen y claves nuevas se rechazan en el gate y en `apply`. `propose(..., recertification=True)` no atribuye `content_origin` ni `proposed_by`: conserva los de la entrada o no pone ninguno.
- B1: la comparación de cuerpos y el hash normalizan CRLF y BOM en los tres sitios; el candidato conserva un único final de línea. El gate sigue leyendo en modo texto (volver a binario rompía la lista negra con CRLF).
- B2 (Minor): `hash_lf` (sin BOM, CRLF→LF) en `recertifica_sha256` y en el `target_sha256` del recibo de una recertificación (operación marcada `recertifies`); los recibos anteriores con hash crudo se aceptan (compatibilidad probada). El adaptador de Kairos compara con la misma huella (`kairos.py`: `_aprobado` y la lectura verificable), de modo que un aprobado CRLF con recibo válido se publica sin el aviso. Sin migración de recibos.
- `python -m pytest -q agent-kits/shared/test_knowledge_curation_recertify_integridad.py agent-kits/shared/test_knowledge_curation_recertify.py` → `31 passed`; `agent-kits/shared agent-kits/knowledge-curator -k "curation or curator or recertify or knowledge_view or progress"` → `433 passed, 3 skipped` + `76 passed` tras restaurar la lectura en modo texto del gate; `skills/knowledge-services/scripts` → `795 passed, 1 skipped in 737 s`.

## Archivado 2026-12-23 — T-07 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `9cb142349a81073238ee6bd61acab150ea7d30d5673e897cfc0f9ad0d0159d8d`.

**Evidencia fix1 (2026-12-17)** — RED `98a2e32`, GREEN `5f83867`: la huella del aprobado que el adaptador compara con su recibo ignora CRLF y BOM (B2 de T-06): `test_una_entrada_con_recibo_se_publica_con_cualquier_final_de_linea_sin_avisar[crlf|lf]` → `2 passed`; el aviso de «sin recibo válido» ya no manda a `recertify` por una simple diferencia de final de línea.

## Archivado 2026-12-23 — T-08 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `e08ac4d6a1dd117476648794a4ad4cb2c2e0bf9d0b7ad48c9324b7826e9c5838`.

**Evidencia (2026-12-17)** — RED `7e09c98`. **Investigación parcial: T-09 queda parada a la espera de decisión del usuario.**
- Fuentes: documentación oficial de hooks de Claude Code (`hooks`, `env-vars`, `agent-sdk/hooks`, `sessions`) y de Codex (developers.openai.com/codex/hooks), consultadas el 2026-12-17. La de plugins de OpenCode que se pudo obtener no describe el payload de sus eventos de sesión. **No se leyó ninguna transcripción real ni el journal.** Las muestras de `agent-kits/shared/fixtures/journal_payloads/` (8) se construyen desde los ejemplos y tablas de campos de la documentación (`origen.real: false`, con fuente, fecha y rutas sustituidas por marcadores).
- Fichero fuera de lo declarado: el informe `testing/journal-payload-investigacion.md` no se ha podido escribir (la guardia reserva `docs/roadmap/**/testing/` a qa); su contenido va en esta evidencia y el test lo comprueba aquí.

| Caso | Marca en el payload | Fuente | Fiabilidad | Decisión propuesta |
|---|---|---|---|---|
| Subagente (Claude Code) | `agent_id` (y `agent_type`) en la entrada base de cualquier hook que se dispare dentro del subagente, `UserPromptSubmit` incluido | hooks `#common-input-fields`; `agent-sdk/hooks` («populated when the hook fires inside a subagent… available to all hook types») | Fiable. `agent_type` solo no sirve: también va en `SessionStart` si la sesión se lanzó con `--agent` | Filtrar por `agent_id` presente |
| Subagente (Codex) | `agent_id`/`agent_type` en `SubagentStart`/`SubagentStop`; los hooks de subagente usan el `session_id` del padre; `SessionEnd` no se ejecuta para subagentes | developers.openai.com/codex/hooks | Fiable | Ignorar los eventos con `agent_id`; nada que filtrar en `SessionEnd` |
| Subagente (OpenCode) | sin marca documentada en lo obtenido | docs de plugins de OpenCode | — | Se conserva |
| Sesión anidada (`claude -p`, SDK) | sin marca documentada: tiene su `session_id` y su `SessionEnd` y el payload no distingue interactivo de `-p`/SDK; `cc_entrypoint` solo viaja en la petición a la API y en la telemetría | `env-vars`, `sessions`, `llm-gateway-protocol` | No fiable por payload | Se conserva |
| Petición interna de la app | sin marca documentada: Claude Code ejecuta agentes internos (sugerencias, `/btw`) y dispara `SubagentStop` con `agent_type` vacío o el de la sesión, pero no documenta `UserPromptSubmit` ni `SessionEnd` propios | hooks `#subagentstop-input` | No hay marca | Se conserva y se pregunta al usuario |
| Turno sin cambios | sin marca documentada en el payload: `SessionEnd` solo trae los campos comunes y `reason`; «sin cambios» es un dato del repositorio, no del payload | hooks `#sessionend-input` | Se decide con datos locales | Derivarlo de los ficheros tocados que `journal.py` ya calcula al materializar (sin red) |

**Opciones para el usuario (antes de T-09):**
1. **Filtro parcial (recomendada).** Filtrar por `agent_id` y por «sin ficheros tocados» (dato local) y conservar con el motivo registrado lo que no se distingue (petición interna, sesión anidada). Cumple CA-05 para los casos con marca y la regla de la spec «ante la duda se conserva».
2. **Medir una marca no documentada.** Registrar en local y sin texto qué campos y variables de entorno (p. ej. `CLAUDE_CODE_ENTRYPOINT`, que no figura en la documentación oficial de variables) distinguen las peticiones internas y filtrar solo si se confirma en las versiones soportadas. Más lento y frágil ante cambios del runtime.
3. **No filtrar por origen.** Dejar solo «sin cambios», el resumen determinista de T-10 y la depuración de T-11 para las entradas basura.
- `python -m pytest -q agent-kits/shared/test_journal_payloads_redactados.py` → `35 passed`.

**Decisión del usuario (2026-12-17):** «Filtro parcial (Recommended)»: descartar las sesiones de subagentes (`agent_id`) y las de un turno sin cambios en el repo; lo que no se puede distinguir se conserva, con el motivo registrado, y el resumen deja de copiar el texto del turno. Las peticiones internas de la app quedan como sesiones cortas sin cambios, así que en la práctica también caen. T-09 a T-12 la implementan.

## Archivado 2026-12-23 — T-09 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `6157bbb18c099e5c913307503cea6060348e349753bb3dca6b72ef17c993d8e0`.

**Evidencia fix2 (2026-12-17)** — RED `2a6e34f`, GREEN `6dddfab`:
- H2: `replay` purga los logs vencidos (`_purgar_logs`, más de 30 días) **antes** de `purgar_antiguos` de `done/`, así un log de sesión descartada nunca sobrevive a su envelope ni lo toma `recover` por huérfano; un log reciente se conserva para poder reanudar la sesión.
- H4: `entradas()` memoriza el parseo por firma del fichero (inodo, `mtime_ns`, tamaño; solo ficheros regulares), de modo que `draft` y `write` ya no reparsean el journal dos veces y una entrada reescrita se ve en la lectura siguiente. Con 6 entradas previas, antes 19 parseos para 7 ficheros distintos, ahora ninguno repetido. Medida con 200 entradas (equipo cargado): dos búsquedas de `_entrada_de_sesion` 0,57 s en total y `draft`+`write` 2,19 s tras el cambio; el valor de antes no se pudo medir con limpieza porque la construcción de las 200 entradas, que rescanea el journal en cada escritura, no terminó en 15 minutos con el código anterior (se cortó por tiempo).
- H3: ver T-11.
- `python -m pytest -q agent-kits/shared/test_journal_filtro_de_sesiones.py` → verde (`46 passed` con `test_journal_depuracion.py`).

## Archivado 2026-12-23 — T-10 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `a0ff4f3cdacaa42b877f7e8d3464838676212f7f1283c9c9753a5acc7d4cccf1`.

**Evidencia fix1 (2026-12-17)** — `docs/observability.md` y `docs/en/observability.md` ya no dicen que el resumen lleva «la primera decisión»: describen el resumen actual (recuentos y ficheros, nunca una cita del turno). Commit `f78de9e`.

## Archivado 2026-12-23 — T-11 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `ffbfda14bc56ad80be4ab8a0268b27abc659fd3cc3423520c47f261e3bfd619a`.

**Evidencia fix2 (2026-12-17)** — RED `18a2889`, GREEN `6dddfab`:
- H1 (Important): `depurar` ya no lee `sesion.captura`; `_es_basura` decide con lo que lleva escrito la entrada y descarta cualquier entrada con una viñeta «conservada: …» en `## Avisos` (`MARCA_CONSERVADA`, la misma constante con la que `_motivo_de_descarte` la escribe). Se sustituye la prueba que conservaba todo con la captura apagada por cinco que fijan la conducta nueva (entrada conservada + captura reactivada, resultado igual con `false`/`true`/ausente, marca en cualquier posición y con cualquier motivo, entrada sin marca sí se depura).
- H3: `docs/observability.md` y `docs/en/observability.md` recogen que `depurar` no toca el formato anterior ni lo conservado por duda y que decide con la propia entrada.
- `python -m pytest -q agent-kits/shared/test_journal_depuracion.py` → verde (con `test_journal_filtro_de_sesiones.py`: `46 passed`).

## Archivado 2026-12-23 — T-12 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `11af5a401421fe160ff587910b0843b9d4678b20679f1da4dfc7cdf3bbc50c07`.

**Evidencia (2026-12-17)** — GREEN `04b2a2b` (TDD n/a: prosa):
- `grep -n "sesion.resumen" commands/setup.md` → línea 37: explica `sesion.resumen: true`, que requiere `ANTHROPIC_API_KEY` y `claude` en el PATH, que por defecto está apagado y que el resumen determinista nunca cita el turno. `python scripts/export-interop.py --check` → 86 ficheros al día. `docs/agents/CONTRACTS.md` no ha necesitado cambios.

## Archivado 2026-12-23 — T-13 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `dd082f5869c3793440a41b85a1d37fe59f3dcb89ee79e70e2842e5ef4022f356`.

**Evidencia (2026-12-17)** — RED `8659a62`, GREEN `500412b`:
- `agent-kits/shared/knowledge-schema.py` calcula el prefijo dominante de `approved/` (ya no existe `backend-config.py` en esa ruta: el `Archivos` se corrige) y `commands/setup.md` lo propone y avisa de la discrepancia; `interop/**` regenerado.
- `python -m pytest -q skills/knowledge-services/scripts/test_id_prefix_dominante.py` → `12 passed`.
- `python scripts/export-interop.py --check` → `export-interop --check: 86 ficheros al día`.

## Archivado 2026-12-23 — T-14 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `a52a444d10c4f0429b72ceaacb037bc677e54b94c53561a603825bc993582eca`.

**Evidencia (2026-12-17)** — RED `5623808`, GREEN `cc26d28`:
- `kairos.py` marca `no_aplica` la capacidad desactivada, `knowledge-sync.py --check` no la cuenta como fallo y nombra la que falla; `agent-kits/shared/doctor.py` (añadido al `Archivos`) entiende el estado.
- `python -m pytest -q skills/knowledge-services/scripts/test_check_no_aplica.py` → `5 passed`.

## Archivado 2026-12-23 — T-15 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `646348f40764fc908548b8996d3c4a40f588652a4ff89bffcd9e63bf21d5bd5d`.

**Evidencia (2026-12-17)** — RED `60b9ef2`, GREEN `072c0bb`:
- `episodic-sync.py --dry-run --verbose` imprime por episodio título, extracto saneado con `redact.py` y motivo (`motivo_episodio` del adaptador, sin red ni escritura en la cola).
- `python -m pytest -q skills/knowledge-services/scripts/test_episodic_dry_run_verbose.py` → `8 passed` (incl. el extracto saneado y que el ensayo no escribe en la cola).

## Archivado 2026-12-23 — T-16 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `6771dddb4a639a2fa7841351577e073fad2b3cf766e5262bd1b90d657bf32345`.

**Evidencia fix1 (2026-12-17)** — RED `73e0b42`, GREEN `7df4efb`:
- Kairos confirmó (Payload de su `origin/main`): `category` va en `payload.category`, cadena opcional de hasta 200 caracteres, aceptada por el servidor 0.4.x; **no existe `features.event_category`**. `kairos.py` la envía siempre, sin condición, y ya no lee `features` (se retira `features` de `_payload_episodico`, `_sobre_episodico` y `capturar`). Queda sin efecto la duda de ubicación de la evidencia anterior.
- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_hitos_titulo_etiquetas.py` → verde (la categoría viaja con y sin `features`, también con un texto en `features`; la lección es `learning` con `leccion`).

## Archivado 2026-12-23 — T-17 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `1569306ce64eb711a55b3b2dbbfc6cdcf03d826ab151e407fa98f90d3e902349`.

**Evidencia fix1 (2026-12-17)** — RED `73e0b42`, GREEN `7df4efb`:
- `docs/knowledge/evidence/**` entra en `ALWAYS_EXCLUDE` de `confluence-scope.py` (como `docs/security-scan/**`, también con mayúsculas) y en el `exclude` y el comentario de `confluence.example.json`: con `include: **/*.md` el original sin redactar ya no se publica (CWE-200/538). Otros exportadores revisados: `knowledge-portability.py` solo codifica `approved/`; `training-data-services` (`export-cases.py`) solo lee `docs/roadmap/` y el journal; el panel y la consola solo leen `approved/`, `candidates/` y `journal/`. Ninguno recoge la carpeta.
- `python -m pytest -q skills/confluence-publish tests/test_confluence_scope.py` → verde, con `evidence/2026-12-10-demo` en la prueba de exclusión y en la del staging.

## Archivado 2026-12-23 — T-34 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `483823764cd4b98fa79ae460e7238a740b448afb7414beccc6285f0250ca32d6`.

**Evidencia fix1 (2026-12-17)** — RED `73e0b42`, GREEN `7df4efb`:
- H1: se **retira** la lectura de la clave local `features` (`kairos.py`) y con ella la fila `hechos` de `health()`; el aviso de `temporal_projection` queda como **dependencia de T-35/T-37** (vendrá de `features.temporal_projection` en `kairos-mem status --json`). El estado `aviso` que entienden `doctor.py` y `knowledge-sync.py --check` se conserva para ese uso. Prueba nueva: una clave `features` local, del tipo que sea, no produce aviso ni cambia la salud.
- Tope: el adaptador calcula el espacio que deja el `content` (100.000) y solo añade las relaciones que caben, hasta ninguna; el hito ya no falla.
- Rutas: el núcleo envía `toca` relativo al repo (una absoluta dentro del repo se relativiza, la absoluta ajena o del home se descarta) y sintetiza la evidencia sin la ruta absoluta; el adaptador descarta además cualquier relación cuyo sujeto u objeto sea absoluto, de red o del home.
- Routing: `memorias_aprobadas` solo recoge entradas cuya `category` tenga `routing` activo hacia el backend (`true` o `summary`, tomado de `taxonomy.json` en `episodic-sync.py`); sin categorías indicadas no sale ninguna (fail-closed).
- `episodic_relations.py` añadido a `NUCLEO` de `test_nucleo_sin_backend_concreto.py`.
- `python -m pytest -q skills/knowledge-services/scripts/test_episodic_relaciones.py skills/knowledge-services/scripts/test_kairos_hechos_desde_relaciones.py skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py` → verde.

## Archivado 2026-12-23 — T-21 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `0707e55e873d5d3f9350bbf4a90caabda261add8ad97f95e9b71b61f71c0c9a1`.

**Evidencia fix1 (2026-12-17)** — RED `5a4ee63`, GREEN `92786e6`:
- Importante 4: `_sin_hito` aparta lo marcado en `historico.json` aunque la iniciativa tenga otros hitos y también tras cerrar tareas nuevas; `--marcar-historico` marca las tareas sin hito de iniciativas con registro. Con registro se siguen listando las no marcadas una a una.
- Minor 5: `historico.json` se escribe con `local-state.py` (`StateIO.locked` y `write`: temporal único, enlace exclusivo o sustitución atómica comprobada), sin `.tmp` de nombre fijo.
- Minor 6: `--iniciativa` inexistente o con ruta no válida es un error de uso (exit 2).
- `python -m pytest -q skills/knowledge-services/scripts/test_status_por_iniciativa.py` → `8 passed`; con la suite completa, `1007 passed, 1 skipped`.

## Archivado 2026-12-23 — T-35 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `f161e3aad6753320268265a1a707eb7a783e05e9e7faa9fe499fffca9d6d72d9`.

**Evidencia fix2 (2026-12-17)** — RED `66a8808`, GREEN `710ca0f`:
- Un único lanzador `_lanzar_con_plazo` (sin shell, grupo propio, plazo duro, muerte del árbol) sirve a la negociación y a `_ejecutar`; la negociación respeta `_MEM_PLAZO_S` y el `_deadline_at` de la lectura, y un cliente con el plazo vencido no lanza nada.
- `taskkill` se lanza por `%SystemRoot%\System32\taskkill.exe` (si no existe, solo `kill`). Un `.cmd` o `.bat` nunca se lanza: se sustituye por el `.mjs` de `node_modules/@daycry/kairos-mem` junto al shim (`bin` en cadena u objeto, dentro del paquete); sin resolver, un candidato del PATH o de `install.json` se descarta y `KAIROS_MEM_BIN` da «configura KAIROS_MEM_BIN con la ruta absoluta del .mjs de kairos-mem». Prueba con `--root` que contiene `&`.
- `install.json` puede traer `node` (ruta absoluta existente); sin él, Node se resuelve sin el cwd. `KAIROS_MEM_BIN` relativo se rechaza.
- Criterios de ausencia y de `install.json` acotados al modo kairos-mem, con la retirada del camino con claves anotada hacia `memoria-proveedor` (T-38).
Suite: `skills/knowledge-services/scripts`, `agent-kits/shared/test_doctor*.py` y `test_seguridad_transversal_kairos_cliente.py` → `1318 passed, 2 skipped, 8 subtests passed`.

## Archivado 2026-12-23 — T-26 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `db56bf3e9c948b48c1e4e05acf7aba0f8be5b6651f360048b5dac09f33b47594`.

**Evidencia fix1 de la Fase 7 (2026-12-17)** — RED `66a8808`, GREEN `710ca0f`:
- Según el contrato, una sesión caducada llega como `logged_in: false` y `expires_at: null`: fila `sesión` degradada con `kairos-mem login`. Un `expires_at` vencido con sesión activa sale degradado (⚠️), nunca como error; se revierte el cambio de `doctor.py` (`error` vuelve a pintarse ⚠️) para que un backend externo no haga salir `/doctor` con exit 1.
Suite: `skills/knowledge-services/scripts`, `agent-kits/shared/test_doctor*.py` y `test_seguridad_transversal_kairos_cliente.py` → `1318 passed, 2 skipped, 8 subtests passed`.

## Archivado 2026-12-23 — T-29 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `8a66c218d1e0e06618d657b20e3406649f22fce204869afd5c38a5381a8ec0c7`.

**Evidencia fix1 (2026-12-17)** — RED `a599329`, GREEN `abb660a`:
- `version` y `contracts.cli`/`contracts.memory` de `version --json` se validan con un patrón estricto (versión numérica con sufijo corto; contratos de 1 a 3 dígitos) antes de mostrarse. Si no casan: error «contrato de CLI no válido» sin repetir el valor, y la salud, `/doctor` y `--check` dicen «versión no válida». El canario va dentro de `version` y de `contracts` (flujo `mem-version-con-canario`, y en `/doctor` y `--check`).
- El canario compara contra cada elemento de `argv` y contra el stdin en crudo (`_comprobar_llamadas`), no contra `json.dumps`. Con la mutación «meter `--home str(Path.home())` en argv» y con un secreto en el stdin, la comprobación se pone en rojo (test propio).
- El espía de ficheros cubre `open`, `io.open`, `os.open` y los métodos de `Path`; con la mutación de leer `tokens/` por cada una de esas vías se pone en rojo (test parametrizado).
- Verificación corregida: `python skills/adversarial-review/scripts/review-lens-select.py --help` → exit 0; salida: `usage: review-lens-select.py [-h] [--base BASE] [--files [FILES ...]] [--json] [--root ROOT]` con `--base`, `--files`, `--json` y `--root`.
- `scope-check --base 4db7149` → exit 0 (`sin fuera de alcance`).

- Suites: Windows, `test_t32_fix*.py`, `test_kairos_lanzamiento_seguro_y_relaciones.py`, `test_kairos_mem_*.py`, `test_caducidad_credencial_aviso.py`, `test_episodic_relaciones.py` y `test_kairos_hechos_desde_relaciones.py` → `268 passed, 4 skipped`; seguridad (canario, mutaciones, espía, flujos de `kairos-mem`) → `70 passed`. En `python:3.11-slim` (Linux) la pasada completa de `skills/knowledge-services/scripts`, curación, seguridad y `/doctor` da 65 fallos de entorno del contenedor, y el CONJUNTO de fallos es idéntico en el árbol anterior (`4db7149`) y en este: ninguno es nuevo. Curación y curador en Linux → `211 passed`.

**Cierre de la revisión (2026-12-17):** Lente C de contexto fresco hecha en el intento 1 (`c10161e`: 0 Critical ni Important, 4 Minor corregidos en el fix1) y en el intento 2 (`d7b1231`: limpio, 1 Minor a deuda de T-32, resuelto en el fix3 de T-32: el canario compara contra los valores decodificados de cada campo, no contra `json.dumps`, y así salió y se corrigió que `/doctor` repetía el hogar). No hubo Critical ni Important que corregir.

## Archivado 2026-12-23 — T-36 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `cc19040f36991b80ef1d281e04d3b2bf68aee3b39875907780d747b85bf9869b`.

**Evidencia fix1 de la Fase 7 (2026-12-17)** — RED `66a8808`, GREEN `710ca0f`:
- La salud compara el `project_id` de `status` con el configurado (también `null`): fila `proyecto` degradada con `kairos-mem link <id>`, y `--check` no sale sano. (Se usa `degradado` y no `aviso` porque `aviso` no cuenta en el estado global; `doctor.py` lo pinta ⚠️.)
- Exit 7 con 409 y `server_code: conflict` devuelve `incierto` con `error_code: conflict` (la conciliación del motor, como en la vía MCP); `retry_after` de un día o más se acota a 86 400 s; `temporal_projection: null` es «no informado» y no avisa.
Suite: `skills/knowledge-services/scripts`, `agent-kits/shared/test_doctor*.py` y `test_seguridad_transversal_kairos_cliente.py` → `1318 passed, 2 skipped, 8 subtests passed`.

## Archivado 2026-12-23 — T-30 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `4bdec66d761e72ed8365eeb435600b8ece4b1461a405a2a4980593f80ee00eeb`.

**Evidencia (2026-12-17)** — TDD n/a: es documentación, sin comportamiento que un test pueda poner en rojo; las puertas son las comprobaciones de abajo.
- `changelog-sync` no aplica todavía: solo trabaja con ledgers cerrados y este sigue abierto (`--check` → «sin entradas pendientes»). Las entradas se escribieron a mano, con su formato (una o dos frases, sin truncar), en `[Unreleased]` y `[Sin publicar]` de los dos CHANGELOG, sin abrir sección de versión. Cubren: cliente MCP (User-Agent y errores), `recertify`, filtro y depuración del journal (con su limitación conocida y aceptada), `/setup` y `--check`, hitos con relaciones, detección y llamadas por `kairos-mem` (con el reparto: captura de sesiones, journal y memoria episódica pasan a `kairos-mem` en `memoria-proveedor`, y el camino con claves `mp_` sigue hasta entonces), `--status` y las pruebas de no-fuga.
- Docs: fila de `knowledge-services` de `docs/README.md` y de su espejo `docs/en/README.md`, en el mismo cambio, con la detección por `kairos-mem` y el reparto de la memoria. La guía `docs/guides/memory.md` (fuente del manual operativo en PDF) no se toca: el PDF se regeneraría con otro paso y `check-handbook.py` fallaba con `source_changed:docs/guides/memory.md` en la réplica de CI; el detalle de `kairos-mem` vive en `skills/knowledge-services/references/kairos.md`. `docs/CUSTOMIZATION.md`, `docs/FLOWS.md` y sus espejos, `docs/TOKEN-EFFICIENCY.md` y `docs/agents/CONTRACTS.md` no cambian: no hay flujo nuevo ni cambio de la disciplina de contexto, y la memoria ya vive en esa guía.
- `python scripts/lint_plugin.py` → 0 errores y 0 avisos (sin rutas citadas inexistentes ni avisos nuevos); `python evals/check.py` → 0 errores; `python scripts/export-interop.py --check` → `86 ficheros al día` (no se tocaron agentes, comandos ni hooks: no hay nada que regenerar); `python scripts/release.py --check` → coherente en 4.1.0.
- Pruebas: `test_context_footprint.py`, `test_source_snapshot.py`, `tests/test_skill_size.py`, `test_docs_alignment_with_code_and_shipped_paths.py`, `test_docs_pending_marker_is_scoped_to_project_docs.py`, `test_doctor_notes_in_docs.py`, `test_changelog_sync.py` y `test_nucleo_sin_backend_concreto.py` → `192 passed, 1 skipped`.

## Archivado 2026-12-23 — T-30 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `881f52745c9135df7c2c073eaec5597b2967bace9e6a3c79813eadcbb581ed7c`.

**Evidencia fix1 (2026-12-18):** las rutas de la Verificación apuntaban a `tests/`, pero `test_context_footprint.py` y `test_source_snapshot.py` viven en `agent-kits/shared/`. Corregida: `python -m pytest -q agent-kits/shared/test_context_footprint.py agent-kits/shared/test_source_snapshot.py tests/test_skill_size.py` → `84 passed, 1 skipped`.

## Archivado 2026-12-23 — Revisión de dos lentes — intento 1: T-29 - ronda final de seguridad de la delegacion; 0 Critical ni Important; 4 Minor del canario al fix1 (T-29) (bytes sin cambios)

SHA-256 del bloque: `6dbcd1a17a09a8eb8baee88f866d7638ee0ae34d39565b135c6bb1e7cb9b6936`.

## Revisión de dos lentes — intento 1: T-29 - ronda final de seguridad de la delegacion; 0 Critical ni Important; 4 Minor del canario al fix1 (T-29)

Pendiente de revisión; sin veredicto.

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-29"],"hallazgos":[{"correccion":"fix1: validar version y cli con un patron estricto y redactar; canario dentro de version","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:343,997 (sonda probe/test_probe_version.py)","gap":"version y contracts.cli de version --json se repiten en health, doctor y check sin validar el formato ni redactar; el doble mete los canarios en claves extra y no en version (CWE-200)","grado":"Minor","id":"H1","origen":["C"],"reclasificado_desde":null,"tareas":["T-29"]},{"correccion":"fix1: comparar contra cada elemento de argv y el stdin en crudo","estado":"pendiente","evidencia":"agent-kits/shared/test_seguridad_transversal_kairos_cliente.py:600 (mutacion M2)","gap":"en Windows el canario no ve la ruta del hogar en argv ni en stdin porque compara contra json.dumps, que duplica las barras; la mutacion que mete el home en argv sigue en verde (CWE-200)","grado":"Minor","id":"H2","origen":["C"],"reclasificado_desde":null,"tareas":["T-29"]},{"correccion":"fix1: espiar tambien io.open y os.open","estado":"pendiente","evidencia":"agent-kits/shared/test_seguridad_transversal_kairos_cliente.py:641-644 (mutacion M3b)","gap":"el espia de ficheros solo cubre builtins.open y Path: leer tokens con io.open u os.open pasa en verde (CWE-522)","grado":"Minor","id":"H3","origen":["C"],"reclasificado_desde":null,"tareas":["T-29"]},{"correccion":"fix1: ruta skills/adversarial-review/scripts/review-lens-select.py con su salida","estado":"pendiente","evidencia":"docs/roadmap/2026-12-16-kairos-cliente/tasks.md:1336","gap":"la Verificacion cita agent-kits/shared/review-lens-select.py, que no existe, y falta la seleccion de lentes pegada","grado":"Minor","id":"H4","origen":["A"],"reclasificado_desde":null,"tareas":["T-29"]}],"id":"R1:T-29","intento":1,"lentes":{"A":"hallazgos","B":"sin-hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-29":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"ronda final de seguridad de toda la delegacion en kairos-mem"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"d1082dc~1..7188ddd"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | version y contracts.cli de version --json se repiten en health, doctor y check sin validar el formato ni redactar; el doble mete los canarios en claves extra y no en version (CWE-200) (C) | T-29 | pendiente: fix1: validar version y cli con un patron estricto y redactar; canario dentro de version | skills/knowledge-services/backends/kairos.py:343,997 (sonda probe/test_probe_version.py) |
| 2 | Minor | en Windows el canario no ve la ruta del hogar en argv ni en stdin porque compara contra json.dumps, que duplica las barras; la mutacion que mete el home en argv sigue en verde (CWE-200) (C) | T-29 | pendiente: fix1: comparar contra cada elemento de argv y el stdin en crudo | agent-kits/shared/test_seguridad_transversal_kairos_cliente.py:600 (mutacion M2) |
| 3 | Minor | el espia de ficheros solo cubre builtins.open y Path: leer tokens con io.open u os.open pasa en verde (CWE-522) (C) | T-29 | pendiente: fix1: espiar tambien io.open y os.open | agent-kits/shared/test_seguridad_transversal_kairos_cliente.py:641-644 (mutacion M3b) |
| 4 | Minor | la Verificacion cita agent-kits/shared/review-lens-select.py, que no existe, y falta la seleccion de lentes pegada (A) | T-29 | pendiente: fix1: ruta skills/adversarial-review/scripts/review-lens-select.py con su salida | docs/roadmap/2026-12-16-kairos-cliente/tasks.md:1336 |

Selección (`review-lens-select`, `d1082dc~1..7188ddd`): C marcada · D no marcada.
Lentes: A con hallazgos · B sin hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 4 Minor. Por tarea: T-29 limpia.
<!-- fin del registro de revisión -->


## Archivado 2026-12-23 — Revisión de dos lentes — intento 2: T-29 - fix1 verificado con mutaciones; 0 Critical ni Important; 1 Minor del canario a deuda (T-29) (bytes sin cambios)

SHA-256 del bloque: `ad2fc0b309d2906f4bf3ea1593f888f181b759cc4cae0adffcbea22a0e9e68f9`.

## Revisión de dos lentes — intento 2: T-29 - fix1 verificado con mutaciones; 0 Critical ni Important; 1 Minor del canario a deuda (T-29)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-29"],"hallazgos":[{"correccion":"deuda con destino T-32: comparar contra los valores en crudo de cada campo","estado":"deuda","evidencia":"agent-kits/shared/test_seguridad_transversal_kairos_cliente.py:631","gap":"el canario de salidas compara health contra json.dumps y en Windows no ve el hogar; el punto 8 solo cubrio argv y stdin (CWE-200)","grado":"Minor","id":"H1","origen":["C"],"reclasificado_desde":null,"tareas":["T-29"]}],"id":"R2:T-29","intento":2,"lentes":{"A":"sin-hallazgos","B":"sin-hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-29":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"canario de no-fuga de la delegacion"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"4db7149..5ed826a"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | el canario de salidas compara health contra json.dumps y en Windows no ve el hogar; el punto 8 solo cubrio argv y stdin (CWE-200) (C) | T-29 | deuda aceptada: deuda con destino T-32: comparar contra los valores en crudo de cada campo | agent-kits/shared/test_seguridad_transversal_kairos_cliente.py:631 |

Selección (`review-lens-select`, `4db7149..5ed826a`): C marcada · D no marcada.
Lentes: A sin hallazgos · B sin hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 1 Minor. Por tarea: T-29 limpia.
<!-- fin del registro de revisión -->


## Archivado 2026-12-23 — Revisión de dos lentes — intento 1: T-30 y T-31 - corpus 9881e52 y revendorizacion correctos y sin ReDoS; 1 Important (las formas nuevas dejan salir el secreto de una asignacion pegada) y 2 Minor (T-30, T-31) (bytes sin cambios)

SHA-256 del bloque: `7177c2ad6a769192261c926d450c6f9649b94f61c326dce3d377981a91f60b69`.

## Revisión de dos lentes — intento 1: T-30 y T-31 - corpus 9881e52 y revendorizacion correctos y sin ReDoS; 1 Important (las formas nuevas dejan salir el secreto de una asignacion pegada) y 2 Minor (T-30, T-31)

**Veredicto del plugin**: gaps (T-31)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-30","T-31"],"hallazgos":[{"correccion":"fix1: no saltar un nombre sensible cuyo valor acaba despues de la posicion; casos de regresion con las 5 reproducciones y aviso a Kairos para su corpus","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1697,1542-1563,1624,959-968","gap":"las formas nuevas set, Set-Item Env, os.environ y la llave de placeholder absorben la cabecera de otra asignacion sensible y su secreto sale, cuando la base lo redactaba (CWE-532); el oraculo 9881e52 hace lo mismo","grado":"Important","id":"H1","origen":["C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"fix1: cubrirlas en el cliente, sobre-redactar es aceptable, y proponerlas al corpus de Kairos","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:503,1542,1553,1557-1563","gap":"variantes cercanas que salen en base y en HEAD: atributo entre key y value, CDATA, value de Spring, Set-Item Env con barra, os.environ con signo igual pequeno o de ancho completo (CWE-532)","grado":"Minor","id":"H2","origen":["C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"fix1: corregir las rutas de la Verificacion","estado":"pendiente","evidencia":"docs/roadmap/2026-12-16-kairos-cliente/tasks.md:1475","gap":"la Verificacion cita tests/test_context_footprint.py y tests/test_source_snapshot.py, que viven en agent-kits/shared, y el comando literal no corre ningun test","grado":"Minor","id":"H3","origen":["A"],"reclasificado_desde":null,"tareas":["T-30"]}],"id":"R1:T-30,T-31","intento":1,"lentes":{"A":"hallazgos","B":"sin-hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-30":"limpia","T-31":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"marcada a mano: el diff toca la redaccion de secretos y la anonimizacion de rutas personales"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"2645ec5..66f4c31"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | las formas nuevas set, Set-Item Env, os.environ y la llave de placeholder absorben la cabecera de otra asignacion sensible y su secreto sale, cuando la base lo redactaba (CWE-532); el oraculo 9881e52 hace lo mismo (C) | T-31 | pendiente: fix1: no saltar un nombre sensible cuyo valor acaba despues de la posicion; casos de regresion con las 5 reproducciones y aviso a Kairos para su corpus | agent-kits/shared/redact.py:1697,1542-1563,1624,959-968 |
| 2 | Minor | variantes cercanas que salen en base y en HEAD: atributo entre key y value, CDATA, value de Spring, Set-Item Env con barra, os.environ con signo igual pequeno o de ancho completo (CWE-532) (C) | T-31 | pendiente: fix1: cubrirlas en el cliente, sobre-redactar es aceptable, y proponerlas al corpus de Kairos | agent-kits/shared/redact.py:503,1542,1553,1557-1563 |
| 3 | Minor | la Verificacion cita tests/test_context_footprint.py y tests/test_source_snapshot.py, que viven en agent-kits/shared, y el comando literal no corre ningun test (A) | T-30 | pendiente: fix1: corregir las rutas de la Verificacion | docs/roadmap/2026-12-16-kairos-cliente/tasks.md:1475 |

Selección (`review-lens-select`, `2645ec5..66f4c31`): C marcada · D no marcada.
Lentes: A con hallazgos · B sin hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 1 Important, 2 Minor. Por tarea: T-30 limpia, T-31 con hallazgos.
<!-- fin del registro de revisión -->


## Archivado 2026-12-23 — Revisión de dos lentes — intento 2: T-30 - rutas de la Verificacion corregidas; sin hallazgos (T-30) (bytes sin cambios)

SHA-256 del bloque: `8b82afe0017de3297a5e587c66c8221268372abce80c62b0fc7cb5aad10435df`.

## Revisión de dos lentes — intento 2: T-30 - rutas de la Verificacion corregidas; sin hallazgos (T-30)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-30"],"hallazgos":[],"id":"R2:T-30","intento":2,"lentes":{"A":"sin-hallazgos","B":"sin-hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-30":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"marcada a mano: el diff toca la redaccion de secretos y la anonimizacion de rutas personales"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"66f4c31..bea9c2d"},"version":1}
```

Selección (`review-lens-select`, `66f4c31..bea9c2d`): C marcada · D no marcada.
Lentes: A sin hallazgos · B sin hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 0 Minor. Por tarea: T-30 limpia.
<!-- fin del registro de revisión -->


## Archivado 2026-12-23 — Revisión de dos lentes — intento 2: T-31 - fix1 corrige la cabecera absorbida y las variantes; 2 Important nuevos (regresion con cabecera pegada al valor y ReDoS en la forma XML) y 2 Minor (T-31) (bytes sin cambios)

SHA-256 del bloque: `a073ac103677ba54408e2b04b4bfc0577949fad7d166d06ac81ee1649f837a66`.

## Revisión de dos lentes — intento 2: T-31 - fix1 corrige la cabecera absorbida y las variantes; 2 Important nuevos (regresion con cabecera pegada al valor y ReDoS en la forma XML) y 2 Minor (T-31)

**Veredicto del plugin**: gaps (T-31)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-31"],"hallazgos":[{"correccion":"fix2: acortar solo si la cabecera anidada empieza en un limite real; si no, redactar el exterior hasta el fin de esa cabecera; casos de test y fuzz con prefijo pegado","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1727-1732,1846-1849","gap":"regresion del fix1: un valor cuyo texto forma un nombre sensible seguido de igual o dos puntos se toma como cabecera anidada desde inicio_valor o pegada a caracteres de nombre, el exterior no se redacta y el secreto sale; 7 ejemplos en el informe de la revision (CWE-532)","grado":"Important","id":"H1","origen":["B","C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"fix2: acotar o anclar la repeticion, o trocear por etiqueta; caso de coste lineal con esta forma","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1563-1566","gap":"ReDoS cuadratico en _FORMA_XML_AJUSTE_RE: la repeticion de atributos intermedios no esta acotada ni anclada a la etiqueta y un atributo key con nombre sensible repetido cuesta O(N2), 77 s a 200k caracteres (CWE-1333)","grado":"Important","id":"H2","origen":["C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"fix2: reconcile de T-05","estado":"pendiente","evidencia":"docs/roadmap/2026-12-16-kairos-cliente/tasks.md:267","gap":"T-05 cancelada sin Cerrada: el reconcile solo cubrio las 11 del replan y la Fase 2 no se archiva","grado":"Minor","id":"H3","origen":["A"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"fix2: comparar con expect normalizando el marcador o exigir que el contenido privado no aparezca","estado":"pendiente","evidencia":"agent-kits/shared/test_redact_para.py:168-176","gap":"dos payload_cases cumplidos no comprueban nada: must_remove vacio y sin comparar con expect","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-31"]}],"id":"R2:T-31","intento":2,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-31":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"marcada a mano: el diff toca la redaccion de secretos y la anonimizacion de rutas personales"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"66f4c31..bea9c2d"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | regresion del fix1: un valor cuyo texto forma un nombre sensible seguido de igual o dos puntos se toma como cabecera anidada desde inicio_valor o pegada a caracteres de nombre, el exterior no se redacta y el secreto sale; 7 ejemplos en el informe de la revision (CWE-532) (B, C) | T-31 | pendiente: fix2: acortar solo si la cabecera anidada empieza en un limite real; si no, redactar el exterior hasta el fin de esa cabecera; casos de test y fuzz con prefijo pegado | agent-kits/shared/redact.py:1727-1732,1846-1849 |
| 2 | Important | ReDoS cuadratico en _FORMA_XML_AJUSTE_RE: la repeticion de atributos intermedios no esta acotada ni anclada a la etiqueta y un atributo key con nombre sensible repetido cuesta O(N2), 77 s a 200k caracteres (CWE-1333) (C) | T-31 | pendiente: fix2: acotar o anclar la repeticion, o trocear por etiqueta; caso de coste lineal con esta forma | agent-kits/shared/redact.py:1563-1566 |
| 3 | Minor | T-05 cancelada sin Cerrada: el reconcile solo cubrio las 11 del replan y la Fase 2 no se archiva (A) | T-31 | pendiente: fix2: reconcile de T-05 | docs/roadmap/2026-12-16-kairos-cliente/tasks.md:267 |
| 4 | Minor | dos payload_cases cumplidos no comprueban nada: must_remove vacio y sin comparar con expect (B) | T-31 | pendiente: fix2: comparar con expect normalizando el marcador o exigir que el contenido privado no aparezca | agent-kits/shared/test_redact_para.py:168-176 |

Selección (`review-lens-select`, `66f4c31..bea9c2d`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 2 Important, 2 Minor. Por tarea: T-31 con hallazgos.
<!-- fin del registro de revisión -->


## Archivado 2026-12-23 — Revisión de dos lentes — intento 3: T-31 - fix2 cierra la cabecera pegada y el ReDoS; 2 Important (placeholder tras comilla escapada y tope XML por debajo del servidor) y 3 Minor - bucle de 3 agotado (T-31) (bytes sin cambios)

SHA-256 del bloque: `c3d4c024ca8fd50d9acf08d369c62535ea14628fe7e43c0a6ae049d456522e9f`.

## Revisión de dos lentes — intento 3: T-31 - fix2 cierra la cabecera pegada y el ReDoS; 2 Important (placeholder tras comilla escapada y tope XML por debajo del servidor) y 3 Minor - bucle de 3 agotado (T-31)

**Veredicto del plugin**: gaps (T-31)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-31"],"hallazgos":[{"correccion":"la via legado salta la llave de un placeholder abierto como la via principal; caso de test y fuzz con comilla escapada y placeholder","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:982-987,1720-1726,1828","gap":"regresion del fix2: al reabrir el valor de una cabecera anidada con comilla escapada entra en la via legado de _fin_sin_comillas, que corta en la llave de un placeholder; la cabecera siguiente se salta y la cola de su valor sale en claro, y el oraculo no detecta la salida (CWE-532)","grado":"Important","id":"H1","origen":["C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"recorrer los atributos de cada etiqueta en una pasada lineal o al menos el tope del servidor","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1560-1564","gap":"el tope de 8 atributos intermedios en la forma XML queda por debajo de los 16 del oraculo: con 9 a 16 el secreto sale y el oraculo detecta entrada y salida, incumpliendo el contrato de paso por el comprobador (CWE-532)","grado":"Important","id":"H2","origen":["B","C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"contar el marcador como contexto en la ventana de entropia","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1550-1556,1955-1970","gap":"al redactar el valor exterior entero o absorberlo set -x con nombre en minusculas, la ventana de entropia pierde la palabra de contexto y valores de alta entropia que antes se tapaban por cercania salen (15 de 40000 en fuzz)","grado":"Minor","id":"H3","origen":["B","C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"analizar el resto del valor tras la comilla prematura","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1561-1564","gap":"con XML mal formado (comilla del mismo tipo dentro de value con atributos intermedios) el valor termina en esa comilla y la asignacion interior se salta; heredado del fix1","grado":"Minor","id":"H4","origen":["C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"copiar el tramo antes del marcador o no aplicar hueco_mixto si esta reabierta","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1724-1727,1807-1811","gap":"en una cabecera reabierta la rama hueco_mixto no copia el texto entre posicion y la comilla y pega dos marcadores; perdida de texto sin fuga","grado":"Minor","id":"H5","origen":["B"],"reclasificado_desde":null,"tareas":["T-31"]}],"id":"R3:T-31","intento":3,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-31":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"marcada a mano: el diff toca la redaccion de secretos"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"3fb0e4f..4308e4f"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | regresion del fix2: al reabrir el valor de una cabecera anidada con comilla escapada entra en la via legado de _fin_sin_comillas, que corta en la llave de un placeholder; la cabecera siguiente se salta y la cola de su valor sale en claro, y el oraculo no detecta la salida (CWE-532) (C) | T-31 | pendiente: la via legado salta la llave de un placeholder abierto como la via principal; caso de test y fuzz con comilla escapada y placeholder | agent-kits/shared/redact.py:982-987,1720-1726,1828 |
| 2 | Important | el tope de 8 atributos intermedios en la forma XML queda por debajo de los 16 del oraculo: con 9 a 16 el secreto sale y el oraculo detecta entrada y salida, incumpliendo el contrato de paso por el comprobador (CWE-532) (B, C) | T-31 | pendiente: recorrer los atributos de cada etiqueta en una pasada lineal o al menos el tope del servidor | agent-kits/shared/redact.py:1560-1564 |
| 3 | Minor | al redactar el valor exterior entero o absorberlo set -x con nombre en minusculas, la ventana de entropia pierde la palabra de contexto y valores de alta entropia que antes se tapaban por cercania salen (15 de 40000 en fuzz) (B, C) | T-31 | pendiente: contar el marcador como contexto en la ventana de entropia | agent-kits/shared/redact.py:1550-1556,1955-1970 |
| 4 | Minor | con XML mal formado (comilla del mismo tipo dentro de value con atributos intermedios) el valor termina en esa comilla y la asignacion interior se salta; heredado del fix1 (C) | T-31 | pendiente: analizar el resto del valor tras la comilla prematura | agent-kits/shared/redact.py:1561-1564 |
| 5 | Minor | en una cabecera reabierta la rama hueco_mixto no copia el texto entre posicion y la comilla y pega dos marcadores; perdida de texto sin fuga (B) | T-31 | pendiente: copiar el tramo antes del marcador o no aplicar hueco_mixto si esta reabierta | agent-kits/shared/redact.py:1724-1727,1807-1811 |

Selección (`review-lens-select`, `3fb0e4f..4308e4f`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 2 Important, 3 Minor. Por tarea: T-31 con hallazgos.
<!-- fin del registro de revisión -->


## Archivado 2026-12-23 — Revisión de dos lentes — intento 4: T-31 ciclo 2 - propiedad y red de seguridad; 4 Important (coste cuadratico XML, diferencial en la reapertura, XML del motor y salto de 1 MiB, private sin cerrar) y 2 Minor — ciclo 2, abierto con OK del usuario: «Ciclo nuevo con propiedad» (T-31) (bytes sin cambios)

SHA-256 del bloque: `7ba88797e74680014bb29ad842c451447a6bb8f924dfad3a00325055963c090d`.

## Revisión de dos lentes — intento 4: T-31 ciclo 2 - propiedad y red de seguridad; 4 Important (coste cuadratico XML, diferencial en la reapertura, XML del motor y salto de 1 MiB, private sin cerrar) y 2 Minor — ciclo 2, abierto con OK del usuario: «Ciclo nuevo con propiedad» (T-31)

**Veredicto del plugin**: gaps (T-31)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-31"],"hallazgos":[{"correccion":"emparejar cada nombre con su value una sola vez por etiqueta y no recorrer el tramo intermedio por forma; caso de coste con muchos key y un value final en el test de linealidad","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1611,1874,1886-1887","gap":"el recorrido XML del arreglo de G2 es cuadratico: cada atributo key o name genera una forma cuyo inicio es el value posterior y por cada forma se copia y se aplica sub sobre todo el tramo intermedio; con muchos key repetidos y un value al final, 20k 0,36 s, 40k 1,59 s, 80k 5,75 s de CPU (medido), cuando la referencia y el servidor son lineales (CWE-407)","grado":"Important","id":"H1","origen":["C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"la reapertura no consume el nombre de la asignacion siguiente; las dos formas minimizadas como casos del diferencial y un generador del fuzz que las cubra","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1840-1843,1970","gap":"la propiedad (b) no se cumple: la reapertura de una cabecera consume el nombre de la asignacion siguiente y esa asignacion se salta, asi que dos formas (cabecera Authorization repetida antes de una asignacion con valor tras comilla inversa, y cabecera X-Api-Key con valor entrecomillado seguido de igual de ancho completo) dejan en claro un valor que 66f4c31 redactaba; heredado de un ciclo anterior y no cerrado por este, y el oraculo no lo ve porque el servidor da la misma salida (CWE-212)","grado":"Important","id":"H2","origen":["C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"recuperar en el motor propio la cobertura XML de la referencia (forma sin etiqueta y angulos en atributos) en una pasada lineal, y por encima de MAX_TEXT fallar cerrado con codigo propio o aplicar la red por tramos de linea; decidir sobre la entrada original, con test por encima de 1 MiB","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1574,1596,2237","gap":"por encima de MAX_TEXT la red de seguridad se omite, y el tamano se mide sobre el texto ya redactado; al quitar la forma XML de ajuste el motor propio ya no ve key y value sin etiqueta ni atributos con angulos dentro, asi que en textos de mas de 1 MiB (claude-mem y Kwipu via _projection.clean) el valor sale en claro cuando 66f4c31 lo redactaba; ademas esas formas hacen fallar cerrado entradas que la referencia redactaba (CWE-636)","grado":"Important","id":"H3","origen":["A","B","C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"detectar una apertura private sin cierre en la entrada original antes de redactar y fallar cerrado siempre con bloque_privado; reducir la lista de saltos a lo que de verdad falla cerrado y corregir la justificacion","estado":"pendiente","evidencia":"agent-kits/shared/test_redact_para.py:91,122; docs/roadmap/2026-12-16-kairos-cliente/tasks.md:1563","gap":"un bloque private sin cerrar dentro del valor de una clave secreta no falla cerrado: el valor se redacta, el marcador de apertura desaparece con el y lo posterior sale en claro, incluido contenido que el corpus pone en must_remove (2 de los 14 casos saltados y 4 payloads); la lista cerrada de saltos se justifica en test y ledger con un fallo cerrado que no ocurre (CWE-359)","grado":"Important","id":"H4","origen":["A","B"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"test que monta un arbol de hooks con la copia alterada (sha distinto o import de red) y exige el fallo del escaneo de egress","estado":"pendiente","evidencia":"tests/test_hook_network_egress.py:852","gap":"la excepcion de egress para la copia vendorizada esta condicionada por ruta, sha256 y AST, pero ningun test comprueba que la condicion este conectada: un mutante que la exime sin condicion sobrevive a la suite","grado":"Minor","id":"H5","origen":["A","B"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"actualizar la nota a 1002 casos y 21 payloads de 25aa40a","estado":"pendiente","evidencia":"agent-kits/shared/fixtures/redaction-server-copy.json","gap":"la nota de fixtures/redaction-server-copy.json sigue describiendo el corpus anterior (744 casos y 13 payloads) en vez del v2 de 25aa40a","grado":"Minor","id":"H6","origen":["A"],"reclasificado_desde":null,"tareas":["T-31"]}],"id":"R4:T-31","intento":4,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-31":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"marcada a mano: el diff toca la redaccion de secretos"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento; el coste lo midio la lente C"},"rango":"36fdaf6..2558d86"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | el recorrido XML del arreglo de G2 es cuadratico: cada atributo key o name genera una forma cuyo inicio es el value posterior y por cada forma se copia y se aplica sub sobre todo el tramo intermedio; con muchos key repetidos y un value al final, 20k 0,36 s, 40k 1,59 s, 80k 5,75 s de CPU (medido), cuando la referencia y el servidor son lineales (CWE-407) (C) | T-31 | pendiente: emparejar cada nombre con su value una sola vez por etiqueta y no recorrer el tramo intermedio por forma; caso de coste con muchos key y un value final en el test de linealidad | agent-kits/shared/redact.py:1611,1874,1886-1887 |
| 2 | Important | la propiedad (b) no se cumple: la reapertura de una cabecera consume el nombre de la asignacion siguiente y esa asignacion se salta, asi que dos formas (cabecera Authorization repetida antes de una asignacion con valor tras comilla inversa, y cabecera X-Api-Key con valor entrecomillado seguido de igual de ancho completo) dejan en claro un valor que 66f4c31 redactaba; heredado de un ciclo anterior y no cerrado por este, y el oraculo no lo ve porque el servidor da la misma salida (CWE-212) (C) | T-31 | pendiente: la reapertura no consume el nombre de la asignacion siguiente; las dos formas minimizadas como casos del diferencial y un generador del fuzz que las cubra | agent-kits/shared/redact.py:1840-1843,1970 |
| 3 | Important | por encima de MAX_TEXT la red de seguridad se omite, y el tamano se mide sobre el texto ya redactado; al quitar la forma XML de ajuste el motor propio ya no ve key y value sin etiqueta ni atributos con angulos dentro, asi que en textos de mas de 1 MiB (claude-mem y Kwipu via _projection.clean) el valor sale en claro cuando 66f4c31 lo redactaba; ademas esas formas hacen fallar cerrado entradas que la referencia redactaba (CWE-636) (A, B, C) | T-31 | pendiente: recuperar en el motor propio la cobertura XML de la referencia (forma sin etiqueta y angulos en atributos) en una pasada lineal, y por encima de MAX_TEXT fallar cerrado con codigo propio o aplicar la red por tramos de linea; decidir sobre la entrada original, con test por encima de 1 MiB | agent-kits/shared/redact.py:1574,1596,2237 |
| 4 | Important | un bloque private sin cerrar dentro del valor de una clave secreta no falla cerrado: el valor se redacta, el marcador de apertura desaparece con el y lo posterior sale en claro, incluido contenido que el corpus pone en must_remove (2 de los 14 casos saltados y 4 payloads); la lista cerrada de saltos se justifica en test y ledger con un fallo cerrado que no ocurre (CWE-359) (A, B) | T-31 | pendiente: detectar una apertura private sin cierre en la entrada original antes de redactar y fallar cerrado siempre con bloque_privado; reducir la lista de saltos a lo que de verdad falla cerrado y corregir la justificacion | agent-kits/shared/test_redact_para.py:91,122; docs/roadmap/2026-12-16-kairos-cliente/tasks.md:1563 |
| 5 | Minor | la excepcion de egress para la copia vendorizada esta condicionada por ruta, sha256 y AST, pero ningun test comprueba que la condicion este conectada: un mutante que la exime sin condicion sobrevive a la suite (A, B) | T-31 | pendiente: test que monta un arbol de hooks con la copia alterada (sha distinto o import de red) y exige el fallo del escaneo de egress | tests/test_hook_network_egress.py:852 |
| 6 | Minor | la nota de fixtures/redaction-server-copy.json sigue describiendo el corpus anterior (744 casos y 13 payloads) en vez del v2 de 25aa40a (A) | T-31 | pendiente: actualizar la nota a 1002 casos y 21 payloads de 25aa40a | agent-kits/shared/fixtures/redaction-server-copy.json |

Selección (`review-lens-select`, `36fdaf6..2558d86`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 4 Important, 2 Minor. Por tarea: T-31 con hallazgos.
<!-- fin del registro de revisión -->


## Archivado 2026-12-23 — Revisión de dos lentes — intento 5: T-31 ciclo 2 - I1 a I4 corregidos; 4 Important (serie XML cortada, comilla sin cierre reabierta, cache de comillas, private en profundidad y estructuras) y 2 Minor (T-31) (bytes sin cambios)

SHA-256 del bloque: `adfd79cc9434d69e93fbd6609b8a564e5f1ed406545ae970198eb190b0774518`.

## Revisión de dos lentes — intento 5: T-31 ciclo 2 - I1 a I4 corregidos; 4 Important (serie XML cortada, comilla sin cierre reabierta, cache de comillas, private en profundidad y estructuras) y 2 Minor (T-31)

**Veredicto del plugin**: gaps (T-31)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-31"],"hallazgos":[{"correccion":"emparejar dentro de la etiqueta sin tope de distancia en una pasada lineal; generador del fuzz con huecos largos, atributos sin comillas y value antes de key","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1601-1622,1665-1686","gap":"el arreglo de I1 corta la serie de atributos a 200 caracteres y ya no empareja value dentro de la etiqueta: value y key secreta separados por mas de 200 caracteres de atributos dejan el valor en claro, el servidor no lo detecta y 66f4c31 lo redactaba (CWE-212)","grado":"Important","id":"H1","origen":["B","C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"si el comprobador vendorizado rechaza la entrada original, fallar cerrado con el mismo codigo; quitar el salto cuando la comilla no esta dentro de lo sustituido","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1892-1909,2005","gap":"regresion del arreglo de I2: una cabecera reabierta con comilla sin cierre fuera de lo ya sustituido se salta con continue y su valor sale; el servidor rechaza esa entrada y la base fallaba cerrado (CWE-636)","grado":"Important","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"una sola funcion de clave para la cache usada por _comilla_cierra y _fin_cadena_pegada","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1836,1895,1908","gap":"la cache de comillas guarda la triple sin cierre con la clave de la simple, y una asignacion posterior con cadena pegada se corta en el primer espacio: sale la cola de su valor; la base fallaba cerrado (CWE-212)","grado":"Important","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"decidir la apertura sin cierre con la propia funcion del comprobador vendorizado sobre la entrada original y sobre la estructura serializada, en todas las vias de envio","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:2368,2376,2574-2578,2604,2614-2616","gap":"la clase I4 sigue abierta: un private sin cerrar escapa a la validacion previa a profundidad JSON 7 o mas, dentro de una clave con token, en el sufijo de un argv de curl, y en redactar_estructura_para y preparar_envio, que no validan; lo posterior sale en claro (CWE-359)","grado":"Important","id":"H4","origen":["B","C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"volver a 1 MiB las formas que no crecen","estado":"pendiente","evidencia":"agent-kits/shared/test_redact_para.py:1686-1688","gap":"los tests de coste lineal pasaron de 1 MiB a 512 KiB con la misma cota de CPU, aunque dos de las tres formas no crecen y caben a 1 MiB","grado":"Minor","id":"H5","origen":["B"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"restaurar las decisiones en lineas breves y apuntar cada RED recortada a su commit","estado":"pendiente","evidencia":"docs/roadmap/2026-12-16-kairos-cliente/tasks.md:1504-1533","gap":"la condensacion de T-31 perdio decisiones (redaccion del coordinador, 38 casos de sobre-redaccion, vendorizar el comprobador, nota de la replica y campo Notas) y recorto lineas RED sin puntero al commit completo","grado":"Minor","id":"H6","origen":["A"],"reclasificado_desde":null,"tareas":["T-31"]}],"id":"R5:T-31","intento":5,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-31":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"marcada a mano: el diff toca la redaccion de secretos"},"D":{"marcada":false,"motivo":"el coste lo midieron B y C"},"rango":"cff96b3..395c013"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | el arreglo de I1 corta la serie de atributos a 200 caracteres y ya no empareja value dentro de la etiqueta: value y key secreta separados por mas de 200 caracteres de atributos dejan el valor en claro, el servidor no lo detecta y 66f4c31 lo redactaba (CWE-212) (B, C) | T-31 | pendiente: emparejar dentro de la etiqueta sin tope de distancia en una pasada lineal; generador del fuzz con huecos largos, atributos sin comillas y value antes de key | agent-kits/shared/redact.py:1601-1622,1665-1686 |
| 2 | Important | regresion del arreglo de I2: una cabecera reabierta con comilla sin cierre fuera de lo ya sustituido se salta con continue y su valor sale; el servidor rechaza esa entrada y la base fallaba cerrado (CWE-636) (B) | T-31 | pendiente: si el comprobador vendorizado rechaza la entrada original, fallar cerrado con el mismo codigo; quitar el salto cuando la comilla no esta dentro de lo sustituido | agent-kits/shared/redact.py:1892-1909,2005 |
| 3 | Important | la cache de comillas guarda la triple sin cierre con la clave de la simple, y una asignacion posterior con cadena pegada se corta en el primer espacio: sale la cola de su valor; la base fallaba cerrado (CWE-212) (B) | T-31 | pendiente: una sola funcion de clave para la cache usada por _comilla_cierra y _fin_cadena_pegada | agent-kits/shared/redact.py:1836,1895,1908 |
| 4 | Important | la clase I4 sigue abierta: un private sin cerrar escapa a la validacion previa a profundidad JSON 7 o mas, dentro de una clave con token, en el sufijo de un argv de curl, y en redactar_estructura_para y preparar_envio, que no validan; lo posterior sale en claro (CWE-359) (B, C) | T-31 | pendiente: decidir la apertura sin cierre con la propia funcion del comprobador vendorizado sobre la entrada original y sobre la estructura serializada, en todas las vias de envio | agent-kits/shared/redact.py:2368,2376,2574-2578,2604,2614-2616 |
| 5 | Minor | los tests de coste lineal pasaron de 1 MiB a 512 KiB con la misma cota de CPU, aunque dos de las tres formas no crecen y caben a 1 MiB (B) | T-31 | pendiente: volver a 1 MiB las formas que no crecen | agent-kits/shared/test_redact_para.py:1686-1688 |
| 6 | Minor | la condensacion de T-31 perdio decisiones (redaccion del coordinador, 38 casos de sobre-redaccion, vendorizar el comprobador, nota de la replica y campo Notas) y recorto lineas RED sin puntero al commit completo (A) | T-31 | pendiente: restaurar las decisiones en lineas breves y apuntar cada RED recortada a su commit | docs/roadmap/2026-12-16-kairos-cliente/tasks.md:1504-1533 |

Selección (`review-lens-select`, `cff96b3..395c013`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 4 Important, 2 Minor. Por tarea: T-31 con hallazgos.
<!-- fin del registro de revisión -->


## Archivado 2026-12-23 — Revisión de dos lentes — intento 6: T-31 ciclo 2 - intento 5 corregido y clase cerrada; 0 Critical, 0 Important y 6 Minor del lado seguro (T-31) (bytes sin cambios)

SHA-256 del bloque: `87c7e0713daaca0063247af43c524c0cbebe321316ddec37c435988846653010`.

## Revisión de dos lentes — intento 6: T-31 ciclo 2 - intento 5 corregido y clase cerrada; 0 Critical, 0 Important y 6 Minor del lado seguro (T-31)

Pendiente de revisión; sin veredicto.

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-31"],"hallazgos":[{"correccion":"comprobar las claves de primer nivel y las listas como argv igual que el resto","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:2335,2340-2356","gap":"la comprobacion previa trata cualquier dict de redactar_estructura_para como payload raiz: no mira sus claves de primer nivel y parte por elementos las listas de facts, evidence y tags, asi que un private sin cerrar ahi pasa por la API publica; no se alcanza desde las vias de Kairos y el servidor tampoco lo oculta (CWE-359)","grado":"Minor","id":"H1","origen":["C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"aplicar los topes de nodos y profundidad antes de la comprobacion previa","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:2713-2714","gap":"la comprobacion previa recorre y serializa la estructura entera antes de aplicar los topes de nodos y profundidad: una lista de 100 000 elementos tarda 5 s en vez de 0,03 s antes de fallar cerrado (CWE-400)","grado":"Minor","id":"H2","origen":["C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"dejar pasar RedaccionInvalida sin envolverla","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:2384,2388","gap":"texto_excede lanzado dentro de la comprobacion previa lo recaptura el except de ValueError y sale como comprobador_rechaza; sin fuga","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"comprobar cada cadena por separado como hace el servidor","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:2358","gap":"structured, el resto de un hecho y los metadatos se comprueban como una sola cadena JSON y no cadena a cadena como el servidor: dos campos de 619k o un JSON anidado 8 veces fallan cerrado cuando el servidor los acepta; hoy no se alcanza desde kairos","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"cortar antes el bucle cuando una pasada no reduce lo detectado","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:2452,2464-2475","gap":"las 64 pasadas de la red multiplican el peor caso: una linea de unos 979k caracteres tarda 69 s de CPU en acabar en redaccion_inestable frente a 11 s antes","grado":"Minor","id":"H5","origen":["B"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"tratar _auth como clave secreta en la via de estructuras","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:2713","gap":"previo, no lo introduce el diff: redactar_estructura_para deja en claro el valor de una clave _auth de npm dentro de structured, y el servidor no sanea structured (CWE-312)","grado":"Minor","id":"H6","origen":["C"],"reclasificado_desde":null,"tareas":["T-31"]}],"id":"R6:T-31","intento":6,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-31":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"marcada a mano: el diff toca la redaccion de secretos"},"D":{"marcada":false,"motivo":"el coste lo midieron B y C"},"rango":"7b2fe18..4f30530"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | la comprobacion previa trata cualquier dict de redactar_estructura_para como payload raiz: no mira sus claves de primer nivel y parte por elementos las listas de facts, evidence y tags, asi que un private sin cerrar ahi pasa por la API publica; no se alcanza desde las vias de Kairos y el servidor tampoco lo oculta (CWE-359) (C) | T-31 | pendiente: comprobar las claves de primer nivel y las listas como argv igual que el resto | agent-kits/shared/redact.py:2335,2340-2356 |
| 2 | Minor | la comprobacion previa recorre y serializa la estructura entera antes de aplicar los topes de nodos y profundidad: una lista de 100 000 elementos tarda 5 s en vez de 0,03 s antes de fallar cerrado (CWE-400) (C) | T-31 | pendiente: aplicar los topes de nodos y profundidad antes de la comprobacion previa | agent-kits/shared/redact.py:2713-2714 |
| 3 | Minor | texto_excede lanzado dentro de la comprobacion previa lo recaptura el except de ValueError y sale como comprobador_rechaza; sin fuga (B) | T-31 | pendiente: dejar pasar RedaccionInvalida sin envolverla | agent-kits/shared/redact.py:2384,2388 |
| 4 | Minor | structured, el resto de un hecho y los metadatos se comprueban como una sola cadena JSON y no cadena a cadena como el servidor: dos campos de 619k o un JSON anidado 8 veces fallan cerrado cuando el servidor los acepta; hoy no se alcanza desde kairos (B) | T-31 | pendiente: comprobar cada cadena por separado como hace el servidor | agent-kits/shared/redact.py:2358 |
| 5 | Minor | las 64 pasadas de la red multiplican el peor caso: una linea de unos 979k caracteres tarda 69 s de CPU en acabar en redaccion_inestable frente a 11 s antes (B) | T-31 | pendiente: cortar antes el bucle cuando una pasada no reduce lo detectado | agent-kits/shared/redact.py:2452,2464-2475 |
| 6 | Minor | previo, no lo introduce el diff: redactar_estructura_para deja en claro el valor de una clave _auth de npm dentro de structured, y el servidor no sanea structured (CWE-312) (C) | T-31 | pendiente: tratar _auth como clave secreta en la via de estructuras | agent-kits/shared/redact.py:2713 |

Selección (`review-lens-select`, `7b2fe18..4f30530`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 6 Minor. Por tarea: T-31 limpia.
<!-- fin del registro de revisión -->


## Archivado 2026-12-23 — Revisión de dos lentes — intento 7: T-31 ciclo 3 - corpus deb9f62 y 6 Minor cerrados; 2 Important que fallan cerrado (corte temprano de la red, suite de codificacion) y 3 Minor — ciclo 3, abierto con OK del usuario: «Revendorizar y ciclo nuevo» (T-31) (bytes sin cambios)

SHA-256 del bloque: `b491e706ebad75fa3ad2f29593f3e9c056caff02cd5d0f050cdbcd3d3b88a803`.

## Revisión de dos lentes — intento 7: T-31 ciclo 3 - corpus deb9f62 y 6 Minor cerrados; 2 Important que fallan cerrado (corte temprano de la red, suite de codificacion) y 3 Minor — ciclo 3, abierto con OK del usuario: «Revendorizar y ciclo nuevo» (T-31)

**Veredicto del plugin**: gaps (T-31)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-31"],"hallazgos":[{"correccion":"medir el progreso por lo detectado o por cambio de texto, no por caracteres sin marcador; casos de marcadores contiguos y bloques cerrados seguidos","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:2489-2504","gap":"el corte temprano de la red mide el progreso como caracteres sin marcador; si una pasada del servidor solo fusiona marcadores contiguos no baja y salta redaccion_inestable en entradas que antes convergian y el servidor acepta sin ocultar (password con dos bloques private cerrados seguidos o dos marcadores seguidos); falla cerrado sin fuga pero rechaza texto ya redactado de journal y outbox","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"exencion nominal por ruta y sha256 fijado en el bloque compartido es_pieza, replicada literal en el linter y en el test; la copia no se edita","estado":"pendiente","evidencia":"agent-kits/shared/redact_comprobador.py; tests/test_console_encoding.py:817-829","gap":"la copia revendorizada del comprobador contiene caracteres no ASCII y tests/test_console_encoding.py falla 8 tests sobre ella (8 failed, 796 passed): una suite de CI en rojo, no solo un aviso del linter","grado":"Important","id":"H2","origen":["A","B"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"normalizar tuplas a listas antes de la comprobacion previa","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:2380","gap":"un private sin cerrar dentro de una tupla que es valor de una clave secreta ya no falla cerrado, porque la comprobacion cadena a cadena delega en el recorrido del servidor que solo mira dict y list; el secreto se redacta pero las cadenas posteriores salen (CWE-693)","grado":"Minor","id":"H3","origen":["C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"citar 04fd6a3 y 1a630a3","estado":"pendiente","evidencia":"docs/roadmap/2026-12-16-kairos-cliente/tasks.md:1559,1562","gap":"el ledger cita como RED y GREEN los commits del repo auxiliar de Codex, que no estan en la rama (los reales son 04fd6a3 y 1a630a3)","grado":"Minor","id":"H4","origen":["A"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"sacar el caso de la lista y corregir los recuentos en test, fixture y ledger","estado":"pendiente","evidencia":"agent-kits/shared/test_redact_para.py:197,260; agent-kits/shared/fixtures/redaction-server-copy.json:27","gap":"recuentos inexactos: un caso de PowerShell esta en la lista de sobre-redaccion pero ya cumple must_keep (52 y 1170, no 53 y 1169) y la nota sigue diciendo 38 casos","grado":"Minor","id":"H5","origen":["A"],"reclasificado_desde":null,"tareas":["T-31"]}],"id":"R7:T-31","intento":7,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-31":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"marcada a mano: el diff toca la redaccion de secretos"},"D":{"marcada":false,"motivo":"el coste lo midieron B y C"},"rango":"66e8a88..1ad036a"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | el corte temprano de la red mide el progreso como caracteres sin marcador; si una pasada del servidor solo fusiona marcadores contiguos no baja y salta redaccion_inestable en entradas que antes convergian y el servidor acepta sin ocultar (password con dos bloques private cerrados seguidos o dos marcadores seguidos); falla cerrado sin fuga pero rechaza texto ya redactado de journal y outbox (B) | T-31 | pendiente: medir el progreso por lo detectado o por cambio de texto, no por caracteres sin marcador; casos de marcadores contiguos y bloques cerrados seguidos | agent-kits/shared/redact.py:2489-2504 |
| 2 | Important | la copia revendorizada del comprobador contiene caracteres no ASCII y tests/test_console_encoding.py falla 8 tests sobre ella (8 failed, 796 passed): una suite de CI en rojo, no solo un aviso del linter (A, B) | T-31 | pendiente: exencion nominal por ruta y sha256 fijado en el bloque compartido es_pieza, replicada literal en el linter y en el test; la copia no se edita | agent-kits/shared/redact_comprobador.py; tests/test_console_encoding.py:817-829 |
| 3 | Minor | un private sin cerrar dentro de una tupla que es valor de una clave secreta ya no falla cerrado, porque la comprobacion cadena a cadena delega en el recorrido del servidor que solo mira dict y list; el secreto se redacta pero las cadenas posteriores salen (CWE-693) (C) | T-31 | pendiente: normalizar tuplas a listas antes de la comprobacion previa | agent-kits/shared/redact.py:2380 |
| 4 | Minor | el ledger cita como RED y GREEN los commits del repo auxiliar de Codex, que no estan en la rama (los reales son 04fd6a3 y 1a630a3) (A) | T-31 | pendiente: citar 04fd6a3 y 1a630a3 | docs/roadmap/2026-12-16-kairos-cliente/tasks.md:1559,1562 |
| 5 | Minor | recuentos inexactos: un caso de PowerShell esta en la lista de sobre-redaccion pero ya cumple must_keep (52 y 1170, no 53 y 1169) y la nota sigue diciendo 38 casos (A) | T-31 | pendiente: sacar el caso de la lista y corregir los recuentos en test, fixture y ledger | agent-kits/shared/test_redact_para.py:197,260; agent-kits/shared/fixtures/redaction-server-copy.json:27 |

Selección (`review-lens-select`, `66e8a88..1ad036a`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 2 Important, 3 Minor. Por tarea: T-31 con hallazgos.
<!-- fin del registro de revisión -->


## Archivado 2026-12-23 — Revisión de dos lentes — intento 8: T-31 ciclo 3 - intento 7 corregido; 0 Critical, 0 Important y 1 Minor previo a deuda (T-31) (bytes sin cambios)

SHA-256 del bloque: `d4c1fec3bf940e5d2d3d003adacb269b71b8f372f445cae7108f6bec416081e0`.

## Revisión de dos lentes — intento 8: T-31 ciclo 3 - intento 7 corregido; 0 Critical, 0 Important y 1 Minor previo a deuda (T-31)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-31"],"hallazgos":[{"correccion":"deuda para memoria-proveedor: lista blanca de tipos en _validar_arbol que rechace todo contenedor que no sea dict, list, tuple o str","estado":"deuda","evidencia":"agent-kits/shared/redact.py:2361,2367-2373","gap":"previo al diff y no alcanzable desde Kairos (entradas que salen de JSON): un private sin cerrar dentro de un set, frozenset, UserList o MappingProxyType como valor de una clave secreta no falla cerrado, y redactar_estructura_para devuelve sin redactar las cadenas de un set o una UserList (preparar_envio si falla cerrado con no_serializable)","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-31"]}],"id":"R8:T-31","intento":8,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-31":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"marcada a mano: el diff toca la redaccion de secretos"},"D":{"marcada":false,"motivo":"el coste lo midieron B y C"},"rango":"737518d..fb9260a"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | previo al diff y no alcanzable desde Kairos (entradas que salen de JSON): un private sin cerrar dentro de un set, frozenset, UserList o MappingProxyType como valor de una clave secreta no falla cerrado, y redactar_estructura_para devuelve sin redactar las cadenas de un set o una UserList (preparar_envio si falla cerrado con no_serializable) (B) | T-31 | deuda aceptada: deuda para memoria-proveedor: lista blanca de tipos en _validar_arbol que rechace todo contenedor que no sea dict, list, tuple o str | agent-kits/shared/redact.py:2361,2367-2373 |

Selección (`review-lens-select`, `737518d..fb9260a`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 1 Minor. Por tarea: T-31 limpia.
<!-- fin del registro de revisión -->



## Archivado 2026-12-23 — T-32 · Notas (bytes sin cambios)

SHA-256 del bloque: `728d127e7029e0252b73004a106b6175ca7808ae0d8148a7fedcc11040528ae4`.

**Notas**: 2,5 h reservadas por la evaluación (retro de kairos-memory: ledger, instalador por junctions). `spec.md`, `evaluation.md` y el índice del roadmap son de la planificación (2026-12-16), no de esta tarea: se declaran aquí para el cierre. Los 14 criterios de T-04, T-26, T-29 y T-33 que `scope-check` da por alterados los cambió la replanificación que siguió al reparto con kairos-mem decidido por el usuario, con las tareas aún en `borrador` (`d6f44ff`, `2e28260`, `46bf4cf`); la conciliación de T-04 sigue en `_delivery.py`.
- RED: pruebas de lanzamiento, recertificación, rutas, enlaces, ventana y panel (41/7/33/33/8/6 fallos y scope_mismatch). Detalles en `11bdd97` L1616–1636. Fix5 `8cd5c4e` → `28247c1`.

## Archivado 2026-12-23 — T-33 · Notas (bytes sin cambios)

SHA-256 del bloque: `8139a5ea456fc5a5cd0d1b32ab334c66dc17daa650d3e003404ecd622eadab86`.

**Notas**: Alcance tras el reparto de la memoria (2026-12-17): solo detección, `version --json` y `call`; la validación del contrato de memoria es de `memoria-proveedor`. El bloqueo externo se levantó el 2026-12-22, con kairos-mem 1.0.0 y Kairos 0.5.0 publicados. Antes «Validación con Kairos real de F4 (K4)». `roadmap-sync.py --cerrar` exige todas las tareas cerradas, así que al cerrar F1-F8 el orquestador la traslada a una iniciativa propia con una cancelación autorizada y motivo explícito (decisión del usuario). Lente C obligatoria al corregir la delegación. La guía de migración, prevista en `memoria-proveedor` (T-39 cancelada, T-30), se adelanta a la 5.0.0: el usuario pidió README, INSTALL y guía en los dos idiomas para esta versión. Las tres ediciones PDF se regeneran porque el manual enlaza la guía de migración.
