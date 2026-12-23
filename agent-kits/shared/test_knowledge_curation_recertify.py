"""`knowledge-curation.py recertify`: una entrada aprobada antigua, sin recibo, se recertifica por la vía normal.

El comando solo PROPONE un candidato que conserva ID, ruta y cuerpo; el recibo lo deja la aprobación del
curador (`apply_decision`), y `approved/` nunca se edita a mano ni se reescribe.
"""
import hashlib
import json
from pathlib import Path

import pytest

from test_knowledge_curation import (  # noqa: F401
    APPROVED, GATE, META, PENDING, TEXT, _apply, _approved, _load, _propose, _result, _sha, _tree, root, service,
)

ID = "ca.gotcha.antigua"
LEGACY = f"""---
id: {ID}
category: GOTCHA
version: 1
estado: aprobado
evidencia: validated_case
fuentes: [docs/evidence.md]
tags: [area:testing]
---

# Evidencia antigua
El cuerpo aprobado hace tiempo no debe cambiar ni un byte.
"""


@pytest.fixture
def gate():
    return _load(GATE, "curator_gate_recertify_test")


def _legacy(root, name="antigua.md", text=LEGACY):
    path = _approved(root, name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))
    return path


def _receipts(root, service):
    directory = root / service.RECEIPTS
    return sorted(directory.glob("*.json")) if directory.exists() else []


def _body(raw):
    return raw.decode("utf-8").split("\n---\n", 1)[1]


def test_recertify_propone_un_candidato_con_el_mismo_id_ruta_y_cuerpo_sin_tocar_approved(service, root):
    antigua = _legacy(root)
    antes = antigua.read_bytes()

    result, _ = _result(service.recertify(str(root), ID), 0)

    candidato = root / result["ruta"]
    assert result["status"] == "proposed" and result["ruta"] == f"{PENDING}/antigua.md"
    assert _body(candidato.read_bytes()) == _body(antes), "el cuerpo debe ser idéntico byte a byte"
    texto = candidato.read_text(encoding="utf-8")
    assert f"id: {ID}" in texto and "estado:" not in texto
    assert f"recertifica_sha256: {_sha(antes)}" in texto
    assert antigua.read_bytes() == antes
    assert _receipts(root, service) == []


def test_el_curador_aprueba_el_recertificado_por_la_via_normal_y_queda_un_recibo(service, root, gate):
    antigua = _legacy(root)
    antes = antigua.read_bytes()
    propuesto, _ = _result(service.recertify(str(root), ID), 0)
    candidato = propuesto["ruta"]

    veredicto, codigo = gate.evaluar(str(root / candidato), "approve", root=str(root))
    assert codigo == 0 and veredicto["errores"] == [], veredicto

    digest = _sha((root / candidato).read_bytes())
    aprobado, _ = _result(_apply(service, root, candidato, digest, metadata={}), 0)

    assert aprobado["status"] == "complete" and aprobado["ruta"] == f"{APPROVED}/antigua.md"
    assert antigua.read_bytes() == antes, "approved/ conserva su cuerpo y su ruta sin reescribirse"
    assert not (root / candidato).exists()
    recibos = _receipts(root, service)
    assert len(recibos) == 1
    recibo = json.loads(recibos[0].read_text(encoding="utf-8"))
    assert recibo["target"] == f"{APPROVED}/antigua.md" and recibo["target_sha256"] == _sha(antes)
    assert recibo["status"] == "complete"


def test_el_gate_sigue_dando_colision_a_un_candidato_normal_que_copia_un_id_existente(service, root, gate):
    _legacy(root)
    copia = LEGACY.split("---\n", 2)[2].lstrip("\n")
    nuevo = f"---\nid: {ID}\ncategory: GOTCHA\nevidencia: validated_case\nfuentes: [docs/evidence.md]\n" \
            f"tags: [area:testing]\n---\n\n{copia}"
    candidato, _ = _propose(service, root, "otra.md", text=nuevo)

    veredicto, codigo = gate.evaluar(str(root / candidato), "approve", root=str(root))

    assert codigo == 1 and any("ya existe una entrada aprobada" in e["mensaje"] for e in veredicto["errores"])


def test_recertify_de_un_id_inexistente_se_rechaza_sin_crear_nada(service, root):
    _legacy(root)
    antes = _tree(root)

    result, _ = _result(service.recertify(str(root), "ca.gotcha.no-existe"), 1)

    assert result["status"] == "not_found" and _tree(root) == antes


def test_recertify_de_una_entrada_que_ya_tiene_recibo_se_rechaza(service, root):
    candidato, digest = _propose(service, root)
    _result(_apply(service, root, candidato, digest), 0)
    antes = _tree(root)

    result, _ = _result(service.recertify(str(root), META["id"]), 1)

    assert result["status"] == "already_certified" and _tree(root) == antes


def test_recertify_de_una_entrada_editada_tras_su_recibo_se_rechaza(service, root):
    candidato, digest = _propose(service, root)
    _result(_apply(service, root, candidato, digest), 0)
    aprobada = _approved(root)
    aprobada.write_bytes(aprobada.read_bytes() + b"\nEditada a mano.\n")
    antes = _tree(root)

    result, _ = _result(service.recertify(str(root), META["id"]), 1)

    assert result["status"] == "changed_after_certification" and _tree(root) == antes


def test_recertify_con_un_cuerpo_que_la_redaccion_cambiaria_se_rechaza(service, root):
    _legacy(root, text=LEGACY + "\nToken ghp_a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8s9T0\n")
    antes = _tree(root)

    result, _ = _result(service.recertify(str(root), ID), 1)

    assert result["status"] == "recertify_body_changed" and _tree(root) == antes


def test_recertify_dos_veces_no_duplica_el_candidato(service, root):
    _legacy(root)
    _result(service.recertify(str(root), ID), 0)
    antes = _tree(root)

    _result(service.recertify(str(root), ID), 1)

    assert _tree(root) == antes


def test_un_candidato_recertificado_falsificado_con_otro_hash_no_se_aprueba(service, root):
    antigua = _legacy(root)
    antes = antigua.read_bytes()
    propuesto, _ = _result(service.recertify(str(root), ID), 0)
    candidato = root / propuesto["ruta"]
    candidato.write_text(candidato.read_text(encoding="utf-8").replace(_sha(antes), "0" * 64), encoding="utf-8")

    result, codigo = _result(_apply(service, root, propuesto["ruta"], _sha(candidato.read_bytes()), metadata={}))

    assert codigo != 0 and antigua.read_bytes() == antes and candidato.exists()
    assert _receipts(root, service) == []


def test_un_recertificado_con_el_cuerpo_cambiado_no_se_aprueba(service, root):
    antigua = _legacy(root)
    antes = antigua.read_bytes()
    propuesto, _ = _result(service.recertify(str(root), ID), 0)
    candidato = root / propuesto["ruta"]
    candidato.write_text(candidato.read_text(encoding="utf-8") + "\nLínea añadida.\n", encoding="utf-8")

    result, codigo = _result(_apply(service, root, propuesto["ruta"], _sha(candidato.read_bytes()), metadata={}))

    assert codigo != 0 and antigua.read_bytes() == antes and candidato.exists()


def test_un_recertificado_no_admite_metadatos_ni_texto_de_reemplazo(service, root):
    antigua = _legacy(root)
    antes = antigua.read_bytes()
    propuesto, _ = _result(service.recertify(str(root), ID), 0)
    digest = _sha((root / propuesto["ruta"]).read_bytes())

    con_metadatos, c1 = _result(_apply(service, root, propuesto["ruta"], digest, metadata={"version": 1}))
    con_reemplazo, c2 = _result(_apply(service, root, propuesto["ruta"], digest, metadata={},
                                       replacement_text=LEGACY + "\nOtro cuerpo\n"))

    assert c1 != 0 and c2 != 0 and antigua.read_bytes() == antes and _receipts(root, service) == []


def test_la_aprobacion_del_recertificado_se_repite_sin_efecto_al_recuperarla(service, root):
    _legacy(root)
    propuesto, _ = _result(service.recertify(str(root), ID), 0)
    digest = _sha((root / propuesto["ruta"]).read_bytes())
    aprobado, _ = _result(_apply(service, root, propuesto["ruta"], digest, metadata={}), 0)
    estable = _tree(root)

    again, _ = _result(service.recover(str(root), aprobado["operation_id"]), 0)

    assert again["status"] == "complete" and _tree(root) == estable


def test_la_linea_de_ordenes_expone_recertify(service, root, capsys):
    _legacy(root)

    codigo = service.main(["recertify", ID, "--root", str(root)])

    salida = json.loads(capsys.readouterr().out)
    assert codigo == 0 and salida["status"] == "proposed" and salida["ruta"] == f"{PENDING}/antigua.md"
