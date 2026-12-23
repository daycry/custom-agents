"""Deuda de la Fase 3 (T-32): la recertificación coincide en gate y apply, y compara el frontmatter como texto."""

import pytest

from test_knowledge_curation import PENDING, _approved, _sha, root, service  # noqa: F401
from test_knowledge_curation_recertify import ID, LEGACY, gate  # noqa: F401


def _poner(root, contenido):
    ruta = _approved(root, "antigua.md")
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(contenido)
    return ruta


def _aprobar(service, root, relativa):
    ruta = root / relativa
    return service.apply_decision(str(root), relativa, "approve", expected_sha256=_sha(ruta.read_bytes()),
                                  metadata={}, reason="ok", decider="knowledge-curator")


@pytest.mark.parametrize("trozo", [b"a\rb", b"a\r\r\nb", b"a\r"], ids=["cr-suelto", "cr-cr-lf", "cr-final"])
def test_un_cr_suelto_en_el_cuerpo_da_el_mismo_veredicto_en_el_gate_y_en_apply(service, root, gate, trozo):
    _poner(root, LEGACY.encode().rstrip(b"\n") + b"\n" + trozo + b"\n")
    propuesta, codigo = service.recertify(str(root), ID)
    assert codigo == 0, propuesta
    veredicto, codigo_gate = gate.evaluar(str(root / propuesta["ruta"]), "approve", root=str(root))
    _, codigo_apply = _aprobar(service, root, propuesta["ruta"])
    assert (codigo_gate == 0) == (codigo_apply == 0), (veredicto["errores"], codigo_apply)


@pytest.mark.parametrize("viejo,nuevo", [
    (b"fuentes: [docs/evidence.md]", b"fuentes: [docs/OTRA.md]\nfuentes: [docs/evidence.md]"),
    (b"fuentes: [docs/evidence.md]", b"fuentes: [docs/evidence.md]\nfuentes: [docs/OTRA.md]"),
    (b"tags: [area:testing]", b"# revisado y ampliado: fuentes docs/OTRA.md\ntags: [area:testing]"),
    (b"tags: [area:testing]", b"tags: [\"area:testing\"]"),
], ids=["duplicada-antes", "duplicada-despues", "comentario", "comillas"])
def test_un_frontmatter_distinto_como_texto_se_rechaza_aunque_parsee_igual(service, root, gate, viejo, nuevo):
    antigua = _poner(root, LEGACY.encode())
    antes = antigua.read_bytes()
    propuesta, codigo = service.recertify(str(root), ID)
    assert codigo == 0, propuesta
    candidato = root / propuesta["ruta"]
    assert viejo in candidato.read_bytes()
    candidato.write_bytes(candidato.read_bytes().replace(viejo, nuevo))
    veredicto, codigo_gate = gate.evaluar(str(candidato), "approve", root=str(root))
    resultado, codigo_apply = _aprobar(service, root, propuesta["ruta"])
    assert codigo_gate != 0 and codigo_apply != 0, (veredicto["errores"], resultado.get("status"))
    assert antigua.read_bytes() == antes


def test_una_recertificacion_legitima_con_crlf_sigue_aprobandose(service, root, gate):
    _poner(root, LEGACY.replace("\n", "\r\n").encode())
    propuesta, codigo = service.recertify(str(root), ID)
    assert codigo == 0, propuesta
    _, codigo_gate = gate.evaluar(str(root / propuesta["ruta"]), "approve", root=str(root))
    _, codigo_apply = _aprobar(service, root, propuesta["ruta"])
    assert codigo_gate == 0 and codigo_apply == 0


@pytest.mark.parametrize("caracter", ["\u2028", "\u0085", "\x0c", "\x1c", "\u2029", "\x0b"],
                         ids=["u2028", "u0085", "ff", "fs", "u2029", "vt"])
def test_una_recertificacion_legitima_con_separadores_unicode_en_un_valor_se_aprueba(service, root, gate, caracter):
    texto = LEGACY.replace("tags: [area:testing]", f"tags: [area:testing]\nnota: antes{caracter}despues")
    _poner(root, texto.encode("utf-8"))
    propuesta, codigo = service.recertify(str(root), ID)
    assert codigo == 0, propuesta
    candidato = (root / propuesta["ruta"]).read_text(encoding="utf-8")
    assert f"nota: antes{caracter}despues" in candidato, "recertify no debe cortar el valor ni alterarlo"
    veredicto, codigo_gate = gate.evaluar(str(root / propuesta["ruta"]), "approve", root=str(root))
    _, codigo_apply = _aprobar(service, root, propuesta["ruta"])
    assert codigo_gate == 0 and codigo_apply == 0, veredicto["errores"]
