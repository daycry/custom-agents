"""`/setup` propone el `id_prefix` que ya usa `approved/` y avisa si difiere del de `taxonomy.json`."""

import importlib.util
import json
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[3]
SPEC = importlib.util.spec_from_file_location("ks_id_prefix_dominante", RAIZ / "agent-kits/shared/knowledge-schema.py")
ks = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ks)


def proyecto(tmp_path, ids, *, prefijo_taxonomia=None, nombre="mi-proyecto"):
    raiz = tmp_path / nombre
    aprobadas = raiz / "docs/knowledge/approved/gotchas"
    aprobadas.mkdir(parents=True)
    for n, identificador in enumerate(ids):
        (aprobadas / f"entrada-{n}.md").write_text(
            f"---\nid: {identificador}\nversion: 1\nestado: aprobado\ncategory: GOTCHA\n---\n\nCuerpo {n}.\n",
            encoding="utf-8")
    if prefijo_taxonomia is not None:
        taxonomia = ks.default_taxonomy()
        taxonomia["id_prefix"] = prefijo_taxonomia
        ruta = raiz / ".claude/knowledge-services/taxonomy.json"
        ruta.parent.mkdir(parents=True)
        ruta.write_text(json.dumps(taxonomia), encoding="utf-8")
    return str(raiz)


def test_propone_el_prefijo_dominante_de_approved_en_lugar_del_slug_de_la_carpeta(tmp_path):
    raiz = proyecto(tmp_path, ["ca.gotcha.a", "ca.gotcha.b", "ca.adr.c", "zz.gotcha.d"])

    resultado = ks.preparar_id_prefix(raiz)

    assert resultado["propuesta"] == "ca" and resultado["id_prefix"] == "ca"
    assert resultado["dominante"] == {"prefijo": "ca", "entradas": 3, "total": 4}


def test_avisa_de_la_discrepancia_con_el_id_prefix_de_taxonomy_json_sin_bloquear(tmp_path):
    raiz = proyecto(tmp_path, ["ca.gotcha.a", "ca.gotcha.b"], prefijo_taxonomia="mi-proyecto")

    resultado = ks.preparar_id_prefix(raiz)

    assert resultado["ok"] is True
    aviso = " ".join(resultado["avisos"])
    assert "`ca`" in aviso and "`mi-proyecto`" in aviso and "approved/" in aviso


def test_sin_discrepancia_no_hay_aviso(tmp_path):
    raiz = proyecto(tmp_path, ["ca.gotcha.a", "ca.gotcha.b"], prefijo_taxonomia="ca")

    assert ks.preparar_id_prefix(raiz)["avisos"] == []


def test_elegir_un_prefijo_distinto_del_dominante_se_acepta_con_aviso(tmp_path):
    raiz = proyecto(tmp_path, ["ca.gotcha.a", "ca.gotcha.b"])

    resultado = ks.preparar_id_prefix(raiz, "otro")

    assert resultado["ok"] is True and resultado["id_prefix"] == "otro"
    assert any("`ca`" in aviso and "`otro`" in aviso for aviso in resultado["avisos"])


def test_sin_entradas_aprobadas_conserva_la_propuesta_del_slug_de_la_carpeta(tmp_path):
    raiz = proyecto(tmp_path, [], nombre="mi-proyecto")

    resultado = ks.preparar_id_prefix(raiz)

    assert resultado["propuesta"] == "mi-proyecto" and "dominante" not in resultado


def test_un_empate_no_tiene_prefijo_dominante(tmp_path):
    raiz = proyecto(tmp_path, ["ca.gotcha.a", "zz.gotcha.b"], nombre="mi-proyecto")

    resultado = ks.preparar_id_prefix(raiz)

    assert resultado["propuesta"] == "mi-proyecto" and "dominante" not in resultado


@pytest.mark.parametrize("ids", [["sinpuntos", "otra"], ["Mayus.gotcha.a"], ["1ca.gotcha.a"]])
def test_los_ids_sin_prefijo_valido_no_cuentan(tmp_path, ids):
    raiz = proyecto(tmp_path, ids, nombre="mi-proyecto")

    assert ks.preparar_id_prefix(raiz)["propuesta"] == "mi-proyecto"


def test_con_aplicar_se_guarda_el_dominante_en_taxonomy_json(tmp_path):
    raiz = proyecto(tmp_path, ["ca.gotcha.a", "ca.gotcha.b"], prefijo_taxonomia="mi-proyecto")

    resultado = ks.preparar_id_prefix(raiz, aplicar=True)

    guardado = json.loads((Path(raiz) / ".claude/knowledge-services/taxonomy.json").read_text(encoding="utf-8"))
    assert resultado["escrito"] is True and guardado["id_prefix"] == "ca"


def test_la_linea_de_ordenes_devuelve_el_dominante_en_su_json(tmp_path, capsys):
    raiz = proyecto(tmp_path, ["ca.gotcha.a", "ca.gotcha.b"])

    assert ks.main(["--setup-id-prefix", "--root", raiz]) == 0

    assert json.loads(capsys.readouterr().out)["dominante"]["prefijo"] == "ca"


def test_setup_explica_el_prefijo_dominante_y_su_aviso():
    texto = (RAIZ / "commands/setup.md").read_text(encoding="utf-8")

    assert "dominante" in texto and "discrepancia" in texto
