"""Las relaciones de un hito se traducen a `facts` en el adaptador `kairos`; los demás adaptadores las ignoran."""

import pytest

from test_kairos_episodios import (  # noqa: F401
    HERE, SLUG, adapter, captured, cfg, loopback_only, load_module, milestones,
)

INICIATIVA = SLUG
CANARIO = "ghp_a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8s9T0"
LINEA_TAREA = "### T-01 — Primera tarea"
LINEA_ARCHIVOS = "- **Archivos**: `skills/uno/uno.py`"


def tarea(milestones):
    return milestones[0]


def con_relaciones(milestones, relaciones, **campos):
    return {**tarea(milestones), "relaciones": relaciones, **campos}


def rel(sujeto, predicado, objeto, evidencia):
    return {"sujeto": sujeto, "predicado": predicado, "objeto": objeto, "evidencia": evidencia}


def hechos(adapter, cfg, episodio):
    (evento,) = captured(adapter, [episodio], cfg)
    return evento["payload"].get("facts"), evento["payload"]["content"]


def tres_relaciones():
    return [rel(INICIATIVA, "tiene_tarea", f"{INICIATIVA}#T-01", LINEA_TAREA),
            rel(f"{INICIATIVA}#T-01", "pertenece_a", INICIATIVA, LINEA_TAREA),
            rel(f"{INICIATIVA}#T-01", "toca", "skills/uno/uno.py", LINEA_ARCHIVOS)]


def test_cada_relacion_se_envia_como_hecho_con_sujeto_predicado_objeto_y_cita(adapter, cfg, milestones):
    facts, _ = hechos(adapter, cfg, con_relaciones(milestones, tres_relaciones()))

    assert sorted((f["subject"], f["predicate"], f["object"], f["evidence_quote"]) for f in facts) == sorted(
        (r["sujeto"], r["predicado"], r["objeto"], r["evidencia"]) for r in tres_relaciones())
    assert all(set(f) == {"subject", "predicate", "object", "evidence_quote"} for f in facts)


def test_la_cita_de_cada_hecho_figura_literal_en_el_contenido_del_episodio(adapter, cfg, milestones):
    facts, content = hechos(adapter, cfg, con_relaciones(milestones, tres_relaciones()))

    assert facts and all(f["evidence_quote"] in content for f in facts)


def test_el_contenido_original_del_hito_se_conserva_delante_de_las_relaciones(adapter, cfg, milestones):
    _, content = hechos(adapter, cfg, con_relaciones(milestones, tres_relaciones()))

    assert content.startswith(tarea(milestones)["content"])


def test_con_mas_de_30_relaciones_se_envian_30_y_las_de_iniciativa_van_primero(adapter, cfg, milestones):
    ficheros = [rel(f"{INICIATIVA}#T-01", "toca", f"skills/m{i:03d}/p.py", f"- **Archivos**: `skills/m{i:03d}/p.py`")
                for i in range(40)]
    iniciativa = [rel(INICIATIVA, "tiene_tarea", f"{INICIATIVA}#T-{i:02d}", f"### T-{i:02d} — tarea") for i in range(1, 6)]

    facts, _ = hechos(adapter, cfg, con_relaciones(milestones, ficheros + iniciativa))

    assert len(facts) == 30
    assert [f["predicate"] for f in facts[:5]] == ["tiene_tarea"] * 5
    assert sum(f["predicate"] == "toca" for f in facts) == 25


def test_la_prioridad_se_conserva_con_el_mismo_orden_en_dos_envios(adapter, cfg, milestones, tmp_path):
    relaciones = [rel(f"{INICIATIVA}#T-01", "toca", f"f{i}.py", f"- **Archivos**: `f{i}.py`") for i in range(35)]
    relaciones.append(rel(INICIATIVA, "tiene_artefacto", f"{INICIATIVA}/design.md", "# Diseño"))
    otra = tmp_path / "otra"
    otra.mkdir()

    primeros, _ = hechos(adapter, cfg, con_relaciones(milestones, relaciones))
    segundos, _ = hechos(adapter, {**cfg, "_root": str(otra)}, con_relaciones(milestones, list(relaciones)))

    assert primeros == segundos and primeros[0]["predicate"] == "tiene_artefacto"


def test_los_campos_de_cada_hecho_respetan_los_limites_del_contrato(adapter, cfg, milestones):
    larga = "x" * 5000
    relaciones = [rel("s" * 900, "toca", larga, "e" * 6000)]

    facts, content = hechos(adapter, cfg, con_relaciones(milestones, relaciones))

    (hecho,) = facts
    for campo, limite in adapter._LIMITES_HECHO.items():
        assert 1 <= len(hecho[campo]) <= limite, campo
    assert hecho["evidence_quote"] in content


def test_un_secreto_en_la_evidencia_no_llega_ni_al_hecho_ni_al_contenido(adapter, cfg, milestones):
    relaciones = [rel(f"{INICIATIVA}#T-01", "toca", "skills/uno/uno.py", f"- **Archivos**: `skills/uno/uno.py` {CANARIO}")]

    facts, content = hechos(adapter, cfg, con_relaciones(milestones, relaciones))

    assert CANARIO not in content and all(CANARIO not in str(valor) for f in facts for valor in f.values())
    assert facts and facts[0]["evidence_quote"] in content


def test_un_predicado_fuera_de_la_lista_cerrada_no_genera_hecho(adapter, cfg, milestones):
    relaciones = tres_relaciones() + [rel("a", "depende_de", "b", "linea inventada")]

    facts, content = hechos(adapter, cfg, con_relaciones(milestones, relaciones))

    assert sorted(f["predicate"] for f in facts) == ["pertenece_a", "tiene_tarea", "toca"]
    assert "linea inventada" not in content


def test_una_relacion_malformada_se_descarta_sin_tumbar_el_hito(adapter, cfg, milestones):
    relaciones = tres_relaciones() + [{"sujeto": "a"}, "no es un dict", rel("a", "toca", "b", "")]

    facts, _ = hechos(adapter, cfg, con_relaciones(milestones, relaciones))

    assert len(facts) == 3


def test_las_relaciones_no_cambian_el_identificador_del_evento(adapter, cfg, milestones, tmp_path):
    otra = tmp_path / "otra"
    otra.mkdir()
    (sin,) = captured(adapter, [tarea(milestones)], cfg)
    (con,) = captured(adapter, [con_relaciones(milestones, tres_relaciones())], {**cfg, "_root": str(otra)})

    assert sin["event_id"] == con["event_id"] and sin["item_id"] == con["item_id"]


def test_sin_relaciones_el_evento_no_lleva_hechos_ni_texto_añadido(adapter, cfg, milestones):
    facts, content = hechos(adapter, cfg, tarea(milestones))

    assert facts is None and content == tarea(milestones)["content"]


def test_una_lista_de_relaciones_vacia_es_como_no_tenerla(adapter, cfg, milestones):
    facts, content = hechos(adapter, cfg, con_relaciones(milestones, []))

    assert facts is None and content == tarea(milestones)["content"]


def test_los_predicados_del_adaptador_coinciden_con_los_del_nucleo(adapter):
    nucleo = load_module("episodic_relations_coincide", HERE / "episodic_relations.py")

    assert tuple(adapter._PREDICADOS_HECHO) == nucleo.PREDICADOS
    assert adapter._VERSION_PREDICADOS == nucleo.VERSION_PREDICADOS


def test_otro_adaptador_ignora_las_relaciones_de_un_hito(milestones):
    claude_mem = load_module("claude_mem_relaciones", HERE.parent / "backends" / "claude_mem.py")
    enviados = []
    claude_mem._deliver = lambda ops, cfg, episodes=False: enviados.append(ops) or {"ok": True}
    configuracion = {"hitos": True, "project": "p"}

    claude_mem.capturar([tarea(milestones)], configuracion)
    claude_mem.capturar([con_relaciones(milestones, tres_relaciones())], configuracion)

    assert enviados[0] == enviados[1]
