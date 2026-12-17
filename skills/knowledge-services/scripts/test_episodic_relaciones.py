"""Relaciones deterministas de los hitos: generador neutro del núcleo, sin modelo y con predicados cerrados."""

import json
from pathlib import Path

import pytest

from test_kairos_episodios import HERE, load_module

SLUG = "2026-12-01-demo"
INICIATIVA = "demo"
CARPETA = f"docs/roadmap/{SLUG}"

LEDGER = """---
estado: en-progreso
---

# Checklist de tareas

## Fase 1 — Cimientos

### T-01 — Primera tarea

- **Descripción**: Hace lo primero.
- **Estado**: completado
- **Archivos**: `skills/uno/uno.py`, `skills/dos/dos.py`

**Criterios de aceptación**
- [x] Hecho

### T-02 — Segunda tarea

- **Descripción**: Hace lo segundo.
- **Estado**: completado
- **Archivos**: `skills/tres/tres.py`

**Criterios de aceptación**
- [x] Hecho
"""

LECCION = """---
id: LES-001
category: LESSON
fuentes: [docs/roadmap/2026-12-01-demo/retro.md]
tags: [area:demo]
---

# Lección de la retro

Cuerpo.
"""

ADR = """---
id: ADR-001
category: ADR
fuentes:
  - docs/roadmap/2026-12-01-demo/design.md
afecta_a: [skills/uno, skills/dos]
tags: [area:demo]
---

# Decisión de diseño

Cuerpo.
"""

ADR_SIN_DECLARACION = """---
id: ADR-002
category: ADR
fuentes: [docs/roadmap/2026-12-01-demo/design.md]
tags: [area:demo]
---

# Decisión sin piezas declaradas

Afecta a `skills/uno` según el texto, pero no lo declara de forma estructurada.
"""

ARTEFACTOS = {
    "spec.md": "# Especificación de demo\n\nTexto.\n",
    "evaluation.md": "# Evaluación de demo\n\n| **Decisión** | go |\n",
    "improvement-plan.md": "# Plan de demo\n\nTexto.\n",
    "design.md": "---\nestado: aprobado\n---\n\n# Diseño de demo\n\nTexto.\n",
    "retro.md": "# Retro de demo\n\nTexto.\n",
}


@pytest.fixture
def raiz(tmp_path):
    carpeta = tmp_path / CARPETA
    (carpeta / ".ledger-write").mkdir(parents=True)
    (carpeta / "tasks.md").write_text(LEDGER, encoding="utf-8")
    for nombre, texto in ARTEFACTOS.items():
        (carpeta / nombre).write_text(texto, encoding="utf-8")
    cierres = [{"tarea": "T-01", "estado": "completado", "ocurrencia": 1, "fecha": "2026-12-01T10:00:00Z"},
               {"tarea": "T-02", "estado": "completado", "ocurrencia": 1, "fecha": "2026-12-01T11:00:00Z"}]
    (carpeta / ".ledger-write" / "hitos.jsonl").write_text(
        "\n".join(json.dumps(c) for c in cierres) + "\n", encoding="utf-8")
    memoria = tmp_path / "docs/knowledge/approved"
    for ruta, texto in (("lessons/LES-001-demo.md", LECCION), ("adr/ADR-001-demo.md", ADR),
                        ("adr/ADR-002-demo.md", ADR_SIN_DECLARACION)):
        (memoria / ruta).parent.mkdir(parents=True, exist_ok=True)
        (memoria / ruta).write_text(texto, encoding="utf-8")
    return tmp_path


@pytest.fixture
def modulos():
    cli = load_module("episodic_sync_relaciones", HERE / "episodic-sync.py")
    sync = cli._cargar_sync()
    shared = Path(sync.SHARED)
    cargar = sync._cargar_por_ruta
    return {
        "cli": cli,
        "rel": load_module("episodic_relations_prueba", HERE / "episodic_relations.py"),
        "lector": cargar(shared / "local-read.py", "rel_local_read"),
        "lint": cargar(shared / "ledger-lint.py", "rel_ledger_lint"),
        "frontmatter": cargar(shared / "knowledge-local.py", "rel_knowledge_local")._frontmatter,
    }


def hitos(raiz, modulos, categorias=("LESSON", "ADR")):
    return list(modulos["cli"]._hitos(raiz, modulos["lector"], modulos["lint"],
                                      relaciones=(modulos["rel"], modulos["frontmatter"], set(categorias))))


def del_hito(todos, **campos):
    (hito,) = [h for h in todos if all(h.get(k) == v for k, v in campos.items())]
    return hito


def triples(hito, predicado=None):
    return sorted((r["sujeto"], r["predicado"], r["objeto"]) for r in hito["relaciones"]
                  if predicado in (None, r["predicado"]))


def test_un_hito_de_tarea_lleva_tiene_tarea_pertenece_a_y_un_toca_por_fichero(raiz, modulos):
    hito = del_hito(hitos(raiz, modulos), origen="tarea", tarea="T-01")

    assert triples(hito) == sorted([
        (INICIATIVA, "tiene_tarea", f"{INICIATIVA}#T-01"),
        (f"{INICIATIVA}#T-01", "pertenece_a", INICIATIVA),
        (f"{INICIATIVA}#T-01", "toca", "skills/uno/uno.py"),
        (f"{INICIATIVA}#T-01", "toca", "skills/dos/dos.py"),
    ])


def test_un_hito_de_diseno_lleva_tiene_artefacto_y_su_pertenencia(raiz, modulos):
    hito = del_hito(hitos(raiz, modulos), artefacto="design.md")

    assert (INICIATIVA, "tiene_artefacto", f"{INICIATIVA}/design.md") in triples(hito)
    assert (f"{INICIATIVA}/design.md", "pertenece_a", INICIATIVA) in triples(hito)


def test_la_evaluacion_enlaza_la_spec_y_el_plan_de_la_iniciativa(raiz, modulos):
    hito = del_hito(hitos(raiz, modulos), artefacto="evaluation.md")

    assert triples(hito, "tiene_artefacto") == [
        (INICIATIVA, "tiene_artefacto", f"{INICIATIVA}/improvement-plan.md"),
        (INICIATIVA, "tiene_artefacto", f"{INICIATIVA}/spec.md"),
    ]


def test_la_retro_lleva_su_artefacto_y_la_leccion_que_se_apoya_en_ella(raiz, modulos):
    hito = del_hito(hitos(raiz, modulos), origen="retro")

    assert (INICIATIVA, "tiene_artefacto", f"{INICIATIVA}/retro.md") in triples(hito)
    assert triples(hito, "se_apoya_en") == [("LES-001", "se_apoya_en", f"{CARPETA}/retro.md")]


def test_un_adr_con_afecta_a_estructurado_lleva_una_relacion_por_pieza(raiz, modulos):
    hito = del_hito(hitos(raiz, modulos), artefacto="design.md")

    assert triples(hito, "afecta_a") == [("ADR-001", "afecta_a", "skills/dos"),
                                         ("ADR-001", "afecta_a", "skills/uno")]


def test_un_adr_que_no_declara_afecta_a_no_genera_la_relacion(raiz, modulos):
    hito = del_hito(hitos(raiz, modulos), artefacto="design.md")

    assert all(r["sujeto"] != "ADR-002" or r["predicado"] != "afecta_a" for r in hito["relaciones"])
    assert ("ADR-002", "se_apoya_en", f"{CARPETA}/design.md") in triples(hito, "se_apoya_en")


def test_la_evidencia_de_cada_relacion_es_una_linea_literal_de_su_fuente(raiz, modulos):
    fuentes = {p.name: p.read_text(encoding="utf-8") for p in (raiz / CARPETA).glob("*.md")}
    fuentes.update({p.name: p.read_text(encoding="utf-8") for p in (raiz / "docs/knowledge/approved").rglob("*.md")})
    texto_total = "\n".join(fuentes.values())
    todos = hitos(raiz, modulos)

    relaciones = [r for h in todos for r in h["relaciones"]]
    assert relaciones, "el proyecto de prueba debe producir relaciones"
    for r in relaciones:
        assert "\n" not in r["evidencia"] and r["evidencia"].strip()
        assert r["evidencia"] in texto_total, r


def test_la_evidencia_de_un_toca_con_una_lista_larga_sigue_nombrando_el_fichero(raiz, modulos):
    ficheros = [f"skills/modulo-{i:03d}/pieza.py" for i in range(60)]
    linea = "- **Archivos**: " + ", ".join(f"`{f}`" for f in ficheros)
    ledger = raiz / CARPETA / "tasks.md"
    ledger.write_text(ledger.read_text(encoding="utf-8").replace(
        "- **Archivos**: `skills/uno/uno.py`, `skills/dos/dos.py`", linea), encoding="utf-8")

    hito = del_hito(hitos(raiz, modulos), origen="tarea", tarea="T-01")

    toca = [r for r in hito["relaciones"] if r["predicado"] == "toca"]
    assert len(toca) == 60
    for r in toca:
        assert r["objeto"] in r["evidencia"] and r["evidencia"] in linea and len(r["evidencia"]) <= 300


def test_la_salida_es_identica_en_dos_ejecuciones(raiz, modulos):
    primera = json.dumps(hitos(raiz, modulos), sort_keys=True)
    segunda = json.dumps(hitos(raiz, modulos), sort_keys=True)

    assert primera == segunda


def test_la_lista_de_predicados_es_cerrada_y_versionada(modulos):
    rel = modulos["rel"]

    assert rel.VERSION_PREDICADOS == 1
    assert rel.PREDICADOS == ("tiene_tarea", "toca", "pertenece_a", "tiene_artefacto", "se_apoya_en", "afecta_a")


@pytest.mark.parametrize("predicado", ["usa", "depende_de", "", "TOCA", "toca "])
def test_un_predicado_fuera_de_la_lista_se_rechaza(modulos, predicado):
    with pytest.raises(ValueError, match="predicado"):
        modulos["rel"].relacion("a", predicado, "b", "linea literal")


def test_una_relacion_sin_evidencia_o_con_saltos_de_linea_se_rechaza(modulos):
    rel = modulos["rel"]

    with pytest.raises(ValueError):
        rel.relacion("a", "toca", "b", "")
    with pytest.raises(ValueError):
        rel.relacion("a", "toca", "b", "dos\nlineas")


def test_sin_pedir_relaciones_los_hitos_conservan_su_forma_anterior(raiz, modulos):
    todos = list(modulos["cli"]._hitos(raiz, modulos["lector"], modulos["lint"]))

    assert todos and all("relaciones" not in h for h in todos)


def test_el_generador_no_usa_modelo_ni_red_ni_procesos():
    fuente = (HERE / "episodic_relations.py").read_text(encoding="utf-8")

    for prohibido in ("import socket", "import subprocess", "urllib", "http.client", "anthropic", "openai"):
        assert prohibido not in fuente, prohibido


# --- fix1 de la Fase 5: rutas del repo y routing por categoria ---

@pytest.mark.parametrize("ruta", ["/home/persona/otro/a.py", "C:/Users/persona/otro/a.py", "~/otro/a.py"])
def test_un_toca_con_ruta_absoluta_o_del_home_se_descarta_con_su_evidencia(raiz, modulos, ruta):
    ledger = raiz / CARPETA / "tasks.md"
    ledger.write_text(ledger.read_text(encoding="utf-8").replace(
        "- **Archivos**: `skills/uno/uno.py`, `skills/dos/dos.py`",
        f"- **Archivos**: `skills/uno/uno.py`, `{ruta}`"), encoding="utf-8")

    hito = del_hito(hitos(raiz, modulos), origen="tarea", tarea="T-01")

    assert triples(hito, "toca") == [(f"{INICIATIVA}#T-01", "toca", "skills/uno/uno.py")]
    assert "persona" not in json.dumps(hito["relaciones"])


def test_una_ruta_absoluta_dentro_del_repo_se_envia_relativa_sin_dejar_el_prefijo_en_la_evidencia(raiz, modulos):
    ledger = raiz / CARPETA / "tasks.md"
    absoluta = (raiz / "skills/uno/uno.py").as_posix()
    ledger.write_text(ledger.read_text(encoding="utf-8").replace("`skills/uno/uno.py`", f"`{absoluta}`"),
                      encoding="utf-8")

    hito = del_hito(hitos(raiz, modulos), origen="tarea", tarea="T-01")

    assert (f"{INICIATIVA}#T-01", "toca", "skills/uno/uno.py") in triples(hito)
    assert absoluta not in json.dumps(hito["relaciones"]) and raiz.as_posix() not in json.dumps(hito["relaciones"])


def test_solo_salen_relaciones_de_las_categorias_enrutadas_al_backend(raiz, modulos):
    solo_lecciones = del_hito(hitos(raiz, modulos, categorias=("LESSON",)), origen="retro")
    design = del_hito(hitos(raiz, modulos, categorias=("LESSON",)), artefacto="design.md")

    assert triples(solo_lecciones, "se_apoya_en") == [("LES-001", "se_apoya_en", f"{CARPETA}/retro.md")]
    assert triples(design, "se_apoya_en") == [] and triples(design, "afecta_a") == []


def test_sin_categorias_enrutadas_no_sale_ninguna_relacion_de_memoria(raiz, modulos):
    todos = hitos(raiz, modulos, categorias=())

    assert all(r["predicado"] not in ("se_apoya_en", "afecta_a") for h in todos for r in h["relaciones"])


def test_sin_indicar_categorias_no_sale_ninguna_relacion_de_memoria_fail_closed(raiz, modulos):
    todos = list(modulos["cli"]._hitos(raiz, modulos["lector"], modulos["lint"],
                                       relaciones=(modulos["rel"], modulos["frontmatter"])))

    assert todos and all(r["predicado"] not in ("se_apoya_en", "afecta_a") for h in todos for r in h["relaciones"])
