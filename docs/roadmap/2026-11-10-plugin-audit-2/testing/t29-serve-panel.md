# T-29 — Inventario de `serve_panel.py` (antes de reducirlo)

Fecha: 2026-12-04 · Medido sobre `9a31b5f` (1.575 líneas) · grep en `skills/`, `tests/`, `commands/`, `agents/`, `docs/` (sin `docs/roadmap` ni `docs/knowledge`).

## Rutas HTTP → quién las pide

| Ruta | Página / cliente | Decisión |
|---|---|---|
| `api/progress` | `panel-live.js` (Inicio, Plan) | se conserva |
| `api/cartera` | `page-cartera.js`, `page-inicio.js`, `page-iniciativas.js` | se conserva |
| `api/plan-<id16>`, `api/plan-<id16>-<T-XX>` | `page-plan.js` | se conserva |
| `api/memoria` | `page-memoria.js` | se conserva |
| `POST api/memory` | `page-memoria.js`, `panel-memory.js` | se conserva |
| `api/activity` | `panel-activity.js` (Agentes) | se conserva |
| `api/actividad-runs`, `api/actividad-run-<key16>` | `page-agentes.js`, `page-inicio.js` | se conserva |
| `api/review-summary`, `api/review-current/<id16>`, `POST api/review-open/<id16>`, `api/review/<id>/<op>` | `panel-review.js` | se conserva (revisión de plan) |
| `plan-<id16>.html`, páginas y `assets/` | navegador | se conserva |

Ninguna ruta se retira: todas las piden las páginas que sirve `build_panel.py --serve`
(test `test_t29_ninguna_ruta_que_piden_las_paginas_desaparece_del_servidor`).

## Funciones → quién las usa (fuera de `serve_panel.py`)

| Función / constante | Usuarios | Destino |
|---|---|---|
| `_scrubbed` | `console_service.py`, `build_panel.py` (copia exportada), tests fix3/fix4/review | `panel_data.py` |
| `_scrub_memoria` | `console_service.py`, `build_panel.py`, tests fix4/memoria_fix1 | `panel_data.py` |
| `activity_history`, `_scrub_history`, `_unavailable_history` | `console_service.py`, tests console_service/activity/fix24 | `panel_data.py` |
| `progress_snapshot` (+ `_progress_firma`, `_header_summary`) | servidor, tests server/fix1/large_roadmaps/perf | `panel_data.py` |
| `activity_snapshot` | servidor, test activity_server | `panel_data.py` |
| `_plan_body`, `_tarea_body`, `_clip`, `_CAPS`, `_DISPLAY_KEYS` | servidor, test fix4 | `panel_data.py` |
| `plan_page_path`, `_planes_de`, `_load_memory` | servidor, tests large_roadmaps/perf/memory | `panel_data.py` |
| métodos de rutas de datos (`snapshot`, `cartera`, `plan`, `tarea`, `activity`, `actividad_runs`, `actividad_run`, `memoria_panel`, `memory`) | `PanelServer` | `panel_data.RutasDatos` (mixin; mismos atributos y cachés) |
| `plan_inventory` | nadie (solo su definición) | **retirada** |
| revisión de plan (`review_initiatives`, `_review_payload_error`, `review*`, `register_review`, `owner`), transporte (`PanelServer`, `PanelHandler`, `create_server`, `run`) | build_panel `--serve`, control_center, tests review/server | se quedan en `serve_panel.py` |

## Medida

- `serve_panel.py`: 1.575 → 769 líneas (−806).
- `panel_data.py`: 1.107 → 1.923 líneas (+816: lo movido; la consola y la copia exportada ya no cargan el servidor para sanear).
- Neto del par: 2.682 → 2.692 (+10). La reducción neta prevista (−600-800) no existe: todo lo que había salvo `plan_inventory` tiene usuarios.
