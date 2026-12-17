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
