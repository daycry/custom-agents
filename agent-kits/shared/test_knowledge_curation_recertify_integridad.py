"""recertify: la decisión no depende de quien propone. El gate y `apply` imponen el recibo y el frontmatter,
y el hash del recibo no depende de CRLF ni de BOM.

Un candidato escrito a mano con `recertifica_sha256` no puede dar un segundo recibo, ni recertificar en
silencio una entrada editada tras su recibo, ni cambiar metadatos certificables de la entrada aprobada.
"""
import json

import pytest

from test_knowledge_curation import APPROVED, META, PENDING, _apply, _approved, _propose, _result, _sha, _tree, root, service  # noqa: F401
from test_knowledge_curation_recertify import ID, LEGACY, _legacy, _receipts, gate  # noqa: F401


def _forjar(raiz, entrada_bytes, nombre, *, cambios=()):
    """Un candidato escrito a mano: el texto de la entrada sin `estado` y con el sha de sus bytes."""
    texto = entrada_bytes.decode("utf-8-sig")
    cabecera, cuerpo = texto.split("\n---\n", 1)
    lineas = [linea for linea in cabecera.split("\n") if not linea.startswith("estado")]
    texto = "\n".join(lineas) + f"\nrecertifica_sha256: {_sha(entrada_bytes)}\n---\n" + cuerpo
    for viejo, nuevo in cambios:
        assert viejo in texto
        texto = texto.replace(viejo, nuevo)
    ruta = raiz / PENDING / nombre
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(texto.encode("utf-8"))
    return ruta


def _aprobar(service, raiz, ruta):
    relativa = ruta.relative_to(raiz).as_posix()
    return service.apply_decision(str(raiz), relativa, "approve", expected_sha256=_sha(ruta.read_bytes()),
                                  metadata={}, reason="Revisado.", decider="knowledge-curator")


def _aprobada_con_recibo(service, root):
    candidato, digest = _propose(service, root)
    _result(_apply(service, root, candidato, digest), 0)
    return _approved(root)


def _mensajes(veredicto):
    return " ".join(e["mensaje"] for e in veredicto["errores"])


# --- C1: el recibo se impone donde se decide --------------------------------------------------------

def test_un_candidato_escrito_a_mano_para_una_entrada_editada_tras_su_recibo_no_pasa_el_gate_ni_apply(
        service, root, gate):
    aprobada = _aprobada_con_recibo(service, root)
    aprobada.write_bytes(aprobada.read_bytes() + b"\nEditada a mano fuera del servicio.\n")
    candidato = _forjar(root, aprobada.read_bytes(), "sample.md")
    recibos = len(_receipts(root, service))

    veredicto, codigo = gate.evaluar(str(candidato), "approve", root=str(root))
    resultado, codigo_apply = _result(_aprobar(service, root, candidato))

    assert codigo == 1 and "editó" in _mensajes(veredicto), veredicto
    assert codigo_apply != 0 and resultado["status"] == "changed_after_certification"
    assert len(_receipts(root, service)) == recibos and candidato.exists()


def test_un_candidato_escrito_a_mano_para_una_entrada_que_ya_tiene_recibo_no_deja_un_segundo_recibo(
        service, root, gate):
    aprobada = _aprobada_con_recibo(service, root)
    candidato = _forjar(root, aprobada.read_bytes(), "sample.md")
    recibos = len(_receipts(root, service))

    veredicto, codigo = gate.evaluar(str(candidato), "approve", root=str(root))
    resultado, codigo_apply = _result(_aprobar(service, root, candidato))

    assert codigo == 1 and "ya tiene recibo" in _mensajes(veredicto), veredicto
    assert resultado["status"] == "already_certified" and codigo_apply != 0
    assert len(_receipts(root, service)) == recibos


def test_una_entrada_sin_recibo_sigue_recertificandose_por_la_via_normal(service, root, gate):
    _legacy(root)
    propuesto, _ = _result(service.recertify(str(root), ID), 0)
    candidato = root / propuesto["ruta"]

    veredicto, codigo = gate.evaluar(str(candidato), "approve", root=str(root))
    aprobado, _ = _result(_aprobar(service, root, candidato), 0)

    assert codigo == 0 and veredicto["errores"] == [] and aprobado["status"] == "complete"
    assert len(_receipts(root, service)) == 1


# --- C2: el frontmatter certificable queda atado al de la entrada -------------------------------------

@pytest.mark.parametrize("viejo,nuevo", [
    ("fuentes: [docs/evidence.md]", "fuentes: [docs/OTRA-fuente-fiable.md]"),
    ("tags: [area:testing]", "tags: [area:seguridad]"),
    ("evidencia: validated_case", "evidencia: observation"),
], ids=["fuentes", "tags", "evidencia"])
def test_un_recertificado_con_metadatos_certificables_distintos_no_pasa_el_gate_ni_apply(
        service, root, gate, viejo, nuevo):
    antigua = _legacy(root)
    antes = antigua.read_bytes()
    propuesto, _ = _result(service.recertify(str(root), ID), 0)
    candidato = root / propuesto["ruta"]
    candidato.write_bytes(candidato.read_bytes().replace(viejo.encode(), nuevo.encode()))

    veredicto, codigo = gate.evaluar(str(candidato), "approve", root=str(root))
    resultado, codigo_apply = _result(_aprobar(service, root, candidato))

    assert codigo == 1 and "frontmatter" in _mensajes(veredicto), veredicto
    assert codigo_apply != 0 and antigua.read_bytes() == antes and _receipts(root, service) == []


def test_un_recertificado_con_otra_categoria_de_la_misma_carpeta_no_pasa(service, root, gate):
    taxonomia = root / ".claude/knowledge-services/taxonomy.json"
    datos = json.loads(taxonomia.read_text(encoding="utf-8"))
    datos["categories"].append({"key": "OTRA", "folder": "gotchas", "min_evidence": "validated_case"})
    taxonomia.write_text(json.dumps(datos), encoding="utf-8")
    antigua = _legacy(root)
    antes = antigua.read_bytes()
    propuesto, _ = _result(service.recertify(str(root), ID), 0)
    candidato = root / propuesto["ruta"]
    candidato.write_bytes(candidato.read_bytes().replace(b"category: GOTCHA", b"category: OTRA"))

    veredicto, codigo = gate.evaluar(str(candidato), "approve", root=str(root))
    resultado, codigo_apply = _result(_aprobar(service, root, candidato))

    assert codigo == 1 and codigo_apply != 0 and antigua.read_bytes() == antes


def test_un_recertificado_con_una_clave_nueva_en_el_frontmatter_no_pasa(service, root, gate):
    antigua = _legacy(root)
    propuesto, _ = _result(service.recertify(str(root), ID), 0)
    candidato = root / propuesto["ruta"]
    candidato.write_bytes(candidato.read_bytes().replace(b"tags:", b"revisado_por: alguien\ntags:"))

    veredicto, codigo = gate.evaluar(str(candidato), "approve", root=str(root))
    _, codigo_apply = _result(_aprobar(service, root, candidato))

    assert codigo == 1 and codigo_apply != 0


def test_recertify_conserva_el_origen_y_el_proponente_de_la_entrada(service, root):
    texto = LEGACY.replace("tags:", "content_origin: human\nproposed_by: human\ntags:")
    _legacy(root, text=texto)

    propuesto, _ = _result(service.recertify(str(root), ID), 0)

    candidato = (root / propuesto["ruta"]).read_text(encoding="utf-8")
    assert "content_origin: human" in candidato and "proposed_by: human" in candidato
    assert "recertify" not in candidato.replace("recertifica_sha256", "") and "content_origin: agent" not in candidato


def test_recertify_no_atribuye_origen_ni_proponente_a_una_entrada_que_no_los_declara(service, root):
    _legacy(root)

    propuesto, _ = _result(service.recertify(str(root), ID), 0)

    candidato = (root / propuesto["ruta"]).read_text(encoding="utf-8")
    assert "content_origin" not in candidato and "proposed_by" not in candidato


# --- B1: CRLF y BOM -------------------------------------------------------------------------------------

@pytest.mark.parametrize("variante", ["crlf", "bom", "bom-crlf"])
def test_una_entrada_con_crlf_o_bom_se_recertifica_de_extremo_a_extremo_sin_cambiar_sus_bytes(
        service, root, gate, variante):
    texto = LEGACY.replace("\n", "\r\n") if "crlf" in variante else LEGACY
    datos = (b"\xef\xbb\xbf" if "bom" in variante else b"") + texto.encode("utf-8")
    antigua = _approved(root, "antigua.md")
    antigua.parent.mkdir(parents=True, exist_ok=True)
    antigua.write_bytes(datos)

    propuesto, _ = _result(service.recertify(str(root), ID), 0)
    candidato = root / propuesto["ruta"]
    veredicto, codigo = gate.evaluar(str(candidato), "approve", root=str(root))
    aprobado, _ = _result(_aprobar(service, root, candidato), 0)

    assert codigo == 0 and veredicto["errores"] == [], veredicto
    assert aprobado["status"] == "complete" and antigua.read_bytes() == datos
    assert not candidato.exists()


@pytest.mark.parametrize("variante", ["crlf", "lf"])
def test_el_candidato_conserva_un_unico_final_de_linea(service, root, variante):
    texto = LEGACY.replace("\n", "\r\n") if variante == "crlf" else LEGACY
    _legacy(root, text=texto)

    propuesto, _ = _result(service.recertify(str(root), ID), 0)

    crudo = (root / propuesto["ruta"]).read_bytes()
    assert crudo.count(b"\n") == (crudo.count(b"\r\n") if variante == "crlf" else crudo.count(b"\n"))
    assert variante == "lf" or b"\n" not in crudo.replace(b"\r\n", b"")


# --- B2: el recibo no depende del final de línea ------------------------------------------------------

def test_una_entrada_con_recibo_leida_con_otro_final_de_linea_sigue_certificada(service, root, gate):
    aprobada = _aprobada_con_recibo(service, root)
    aprobada.write_bytes(aprobada.read_bytes().replace(b"\n", b"\r\n"))
    antes = _tree(root)

    resultado, _ = _result(service.recertify(str(root), META["id"]), 1)

    assert resultado["status"] == "already_certified" and _tree(root) == antes


def test_el_recibo_de_una_recertificacion_vale_con_cualquier_final_de_linea(service, root):
    texto = LEGACY.replace("\n", "\r\n")
    antigua = _approved(root, "antigua.md")
    antigua.parent.mkdir(parents=True, exist_ok=True)
    antigua.write_bytes(texto.encode("utf-8"))
    propuesto, _ = _result(service.recertify(str(root), ID), 0)
    _result(_aprobar(service, root, root / propuesto["ruta"]), 0)

    antigua.write_bytes(texto.replace("\r\n", "\n").encode("utf-8"))
    resultado, _ = _result(service.recertify(str(root), ID), 1)

    assert resultado["status"] == "already_certified"


def test_un_recibo_anterior_con_el_hash_de_los_bytes_crudos_sigue_valiendo(service, root):
    aprobada = _aprobada_con_recibo(service, root)
    recibo = _receipts(root, service)[0]
    datos = json.loads(recibo.read_text(encoding="utf-8"))
    assert datos["target_sha256"] == _sha(aprobada.read_bytes())

    resultado, _ = _result(service.recertify(str(root), META["id"]), 1)

    assert resultado["status"] == "already_certified"
