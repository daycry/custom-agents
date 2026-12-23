"""Hitos: título «<iniciativa> · Diseño: <título>», etiquetas, lección/decisión y `category` solo con `event_category`."""

from pathlib import Path

import pytest

from test_kairos_episodios import (  # noqa: F401
    PROJECT, SLUG, adapter, assert_event_contract, captured, cfg, hit, loopback_only, milestones, sessions,
    OBSERVATION,
)


def diseno(milestones):
    return next(m for m in milestones if m.get("artefacto") == "design.md")


def retro(milestones):
    return next(m for m in milestones if m.get("origen") == "retro")


def variante(cfg, nombre, **extra):
    """La misma configuración con su propia cola local, para capturar el mismo hito con otras opciones."""
    raiz = Path(cfg["_root"]) / nombre
    raiz.mkdir()
    return {**cfg, "_root": str(raiz), **extra}


def evento(adapter, cfg, episodio):
    (resultado,) = captured(adapter, [episodio], cfg)
    return resultado


def test_un_hito_de_diseno_lleva_titulo_con_la_iniciativa_y_el_titulo_del_documento(adapter, cfg, milestones):
    resultado = evento(adapter, cfg, diseno(milestones))

    assert resultado["payload"]["title"] == f"{SLUG} · Diseño: Diseño sintético"
    assert resultado["event_type"] == "note"


def test_un_hito_de_diseno_lleva_las_etiquetas_de_iniciativa_artefacto_y_categoria(adapter, cfg, milestones):
    resultado = evento(adapter, cfg, diseno(milestones))

    assert resultado["payload"]["tags"] == [f"iniciativa:{SLUG}", "artefacto:design.md", "categoria:decision"]


def test_una_leccion_es_learning_y_una_decision_es_note_con_su_categoria(adapter, cfg, milestones):
    leccion = evento(adapter, cfg, retro(milestones))
    decision = evento(adapter, variante(cfg, "otra"), diseno(milestones))

    assert leccion["event_type"] == "learning" and "categoria:leccion" in leccion["payload"]["tags"]
    assert decision["event_type"] == "note" and "categoria:decision" in decision["payload"]["tags"]


def test_la_categoria_viaja_siempre_en_payload_category(adapter, cfg, milestones):
    sin_features = evento(adapter, cfg, diseno(milestones))
    otras = evento(adapter, variante(cfg, "b", features=["otra"]), diseno(milestones))
    texto = evento(adapter, variante(cfg, "t", features="event_category"), diseno(milestones))

    assert sin_features["payload"]["category"] == otras["payload"]["category"] == "decision"
    assert texto["payload"]["category"] == "decision"


def test_una_leccion_lleva_su_categoria_sin_depender_de_ninguna_clave_de_configuracion(adapter, cfg, milestones):
    leccion = evento(adapter, cfg, retro(milestones))

    assert leccion["payload"]["category"] == "leccion" and leccion["event_type"] == "learning"


def test_el_event_id_de_un_hito_no_cambia_con_el_titulo_ni_con_la_categoria(adapter, cfg, milestones):
    episodio = diseno(milestones)
    sin = evento(adapter, variante(cfg, "x"), episodio)
    con = evento(adapter, variante(cfg, "y", features=["event_category"]), episodio)
    esperado = adapter._identidades_episodicas(episodio, PROJECT, False)

    assert sin["event_id"] == con["event_id"] == esperado[0]
    assert sin["item_id"] == con["item_id"] == esperado[1]


def test_todos_los_hitos_llevan_etiquetas_de_iniciativa_y_artefacto(adapter, cfg, milestones):
    eventos = captured(adapter, milestones, cfg, count=6)

    for resultado in eventos:
        etiquetas = resultado["payload"]["tags"]
        assert f"iniciativa:{SLUG}" in etiquetas
        assert any(e.startswith("artefacto:") for e in etiquetas) and any(e.startswith("categoria:") for e in etiquetas)


def test_una_sesion_no_lleva_etiquetas_de_hito(adapter, cfg, sessions):
    resultado = evento(adapter, cfg, sessions[0])

    assert "tags" not in resultado["payload"] and "category" not in resultado["payload"]


def test_el_titulo_y_las_etiquetas_se_redactan_y_el_evento_sigue_cumpliendo_su_esquema(adapter, cfg, milestones):
    episodio = {**diseno(milestones), "content": diseno(milestones)["content"].replace(
        "# Diseño sintético", "# Diseño con ghp_a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8s9T0")}

    resultado = evento(adapter, cfg, episodio)

    assert "ghp_a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8s9T0" not in str(resultado)
    assert_event_contract(resultado, OBSERVATION)


def test_un_hito_sin_titulo_de_documento_usa_el_nombre_del_artefacto(adapter, cfg, milestones):
    episodio = {**diseno(milestones), "content": "---\nestado: aprobado\n---\n\nSin encabezado, solo texto."}

    resultado = evento(adapter, cfg, episodio)

    assert resultado["payload"]["title"] == f"{SLUG} · Diseño: design.md"
