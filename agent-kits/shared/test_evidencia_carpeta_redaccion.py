"""Evidencias en `docs/knowledge/evidence/<fecha>-<slug>/`: el curador las acepta redactadas y no copia el original."""

import json
from pathlib import Path

import pytest

from test_knowledge_curation import GATE, META, TEXT, _approved, _load, _propose, _result, _sha, root, service  # noqa: F401

CANARIO = "ghp_a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8s9T0"
CARPETA = "docs/knowledge/evidence/2026-12-10-demo"
FUENTE = f"{CARPETA}/registro.txt"
ORIGINAL = f"Línea inicial.\nToken de prueba {CANARIO} en el entorno.\nLínea final.\n".encode("utf-8")


@pytest.fixture
def gate():
    return _load(GATE, "curator_gate_evidencia_test")


def evidencia(raiz, ruta=FUENTE, datos=ORIGINAL):
    destino = raiz / ruta
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(datos)
    return destino


def candidato(service, raiz, fuente=FUENTE, nombre="con-evidencia.md"):
    texto = TEXT.replace("fuentes: [docs/evidence.md]", f"fuentes: [{fuente}]")
    return _propose(service, raiz, nombre, text=texto)


def aprobar(service, raiz, ruta, digest):
    return service.apply_decision(str(raiz), ruta, "approve", expected_sha256=digest, metadata=dict(META),
                                  reason="Evidencia revisada.", decider="knowledge-curator")


def operaciones(raiz, service):
    return [json.loads(p.read_text(encoding="utf-8")) for p in (raiz / service.OPERATIONS).rglob("*.json")]


def rastros_del_canario(raiz, excepto):
    return sorted(p.relative_to(raiz).as_posix() for p in raiz.rglob("*")
                  if p.is_file() and p != excepto and CANARIO.encode() in p.read_bytes())


def test_el_gate_admite_la_fuente_de_la_carpeta_de_evidencia_y_avisa_de_que_se_redactara(service, root, gate):
    evidencia(root)
    ruta, _ = candidato(service, root)

    veredicto, codigo = gate.evaluar(str(root / ruta), "approve", root=str(root))

    assert codigo == 0 and veredicto["errores"] == [], veredicto
    assert any("redact" in aviso["mensaje"] for aviso in veredicto["avisos"]), veredicto


def test_aprobar_con_una_fuente_con_secreto_guarda_la_evidencia_redactada(service, root):
    original = evidencia(root)
    ruta, digest = candidato(service, root)

    resultado, _ = _result(aprobar(service, root, ruta, digest), 0)

    (operacion,) = operaciones(root, service)
    (registro,) = operacion["evidence"]
    assert resultado["status"] == "complete"
    assert registro["ruta"] == FUENTE and registro["sha256"] == _sha(ORIGINAL)
    assert CANARIO not in registro["redactada"] and "Línea inicial." in registro["redactada"]
    assert registro["cambios"] is True
    assert original.read_bytes() == ORIGINAL, "el original no se toca"


def test_el_secreto_no_aparece_en_ningun_fichero_salvo_en_el_original(service, root):
    original = evidencia(root)
    ruta, digest = candidato(service, root)
    _result(aprobar(service, root, ruta, digest), 0)

    assert rastros_del_canario(root, original) == []
    assert CANARIO not in _approved(root, "con-evidencia.md").read_text(encoding="utf-8")


def test_una_evidencia_sin_secretos_se_acepta_sin_cambios(service, root):
    evidencia(root, datos=b"Solo texto limpio.\n")
    ruta, digest = candidato(service, root)

    _result(aprobar(service, root, ruta, digest), 0)

    (registro,) = operaciones(root, service)[0]["evidence"]
    assert registro["cambios"] is False and registro["redactada"] == "Solo texto limpio.\n"


@pytest.mark.parametrize("fuente", [
    "docs/knowledge/evidence/../../../secreto.txt",
    "docs/knowledge/evidence/sin-fecha/registro.txt",
    "docs/knowledge/evidence/2026-12-10-demo/../otra/registro.txt",
    "docs/knowledge/evidence/2026-12-10-demo/sub/anidado.txt",
    "docs/knowledge/evidence/2026-12-10-demo",
    "docs/knowledge/evidence/registro.txt",
], ids=["traversal", "sin-fecha", "salto-de-carpeta", "anidado", "solo-carpeta", "sin-carpeta"])
def test_una_ruta_de_evidencia_con_forma_invalida_se_rechaza_en_el_gate_y_en_apply(service, root, gate, fuente):
    ruta, digest = candidato(service, root, fuente=fuente)

    veredicto, codigo = gate.evaluar(str(root / ruta), "approve", root=str(root))
    resultado, codigo_apply = _result(aprobar(service, root, ruta, digest))

    assert codigo == 1 and any(e["campo"] == "fuentes" for e in veredicto["errores"]), veredicto
    assert codigo_apply != 0 and not _approved(root, "con-evidencia.md").exists(), resultado


def test_una_evidencia_inexistente_se_rechaza_y_no_aprueba_nada(service, root, gate):
    ruta, digest = candidato(service, root)

    veredicto, codigo = gate.evaluar(str(root / ruta), "approve", root=str(root))
    resultado, codigo_apply = _result(aprobar(service, root, ruta, digest))

    assert codigo == 1 and codigo_apply != 0 and resultado["status"] == "invalid_evidence_source"
    assert (root / ruta).exists() and not _approved(root, "con-evidencia.md").exists()


def test_una_evidencia_demasiado_grande_se_rechaza(service, root):
    evidencia(root, datos=b"x" * (service.MAX_BYTES + 1))
    ruta, digest = candidato(service, root)

    resultado, codigo = _result(aprobar(service, root, ruta, digest))

    assert codigo != 0 and resultado["status"] == "invalid_evidence_source"


def test_una_evidencia_que_no_es_utf8_se_rechaza(service, root):
    evidencia(root, datos=b"\xff\xfe\x00datos binarios")
    ruta, digest = candidato(service, root)

    resultado, codigo = _result(aprobar(service, root, ruta, digest))

    assert codigo != 0 and resultado["status"] == "invalid_evidence_source"


def test_las_fuentes_que_no_son_de_la_carpeta_de_evidencia_no_generan_registro(service, root):
    ruta, digest = _propose(service, root)

    _result(aprobar(service, root, ruta, digest), 0)

    assert operaciones(root, service)[0].get("evidence", []) == []


def test_varias_fuentes_de_evidencia_se_registran_todas_redactadas(service, root):
    evidencia(root)
    evidencia(root, ruta=f"{CARPETA}/otra.txt", datos=f"otra con {CANARIO}\n".encode())
    texto = TEXT.replace("fuentes: [docs/evidence.md]", f"fuentes: [{FUENTE}, {CARPETA}/otra.txt, docs/evidence.md]")
    ruta, digest = _propose(service, root, "varias.md", text=texto)

    _result(aprobar(service, root, ruta, digest), 0)

    registros = operaciones(root, service)[0]["evidence"]
    assert sorted(r["ruta"] for r in registros) == [f"{CARPETA}/otra.txt", FUENTE]
    assert all(CANARIO not in r["redactada"] for r in registros)
