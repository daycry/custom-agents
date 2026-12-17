"""Deuda de la Fase 3 (T-32): el adaptador acepta el recibo con la huella cruda, como el curador."""

import json

import pytest

from test_kairos_documento import Project, enqueue, sha256  # noqa: F401


@pytest.mark.parametrize("variante", ["crlf", "bom", "lf"])
def test_un_recibo_con_la_huella_cruda_de_una_entrada_crlf_o_con_bom_publica(tmp_path, enqueue, capsys, variante):
    proyecto = Project(tmp_path)
    proyecto.entry("antigua", receipt="missing")
    ruta = tmp_path / "docs/knowledge/approved/gotchas/antigua.md"
    datos = ruta.read_bytes()
    if variante == "crlf":
        datos = datos.replace(b"\n", b"\r\n")
    if variante == "bom":
        datos = b"\xef\xbb\xbf" + datos
    ruta.write_bytes(datos)
    operacion = sha256(b"x")
    recibo = {"operation_id": operacion, "status": "complete",
              "source": "docs/knowledge/candidates/gotchas/antigua.md", "source_sha256": sha256(b"s"),
              "target": "docs/knowledge/approved/gotchas/antigua.md", "target_sha256": sha256(datos)}
    carpeta = tmp_path / "docs/knowledge/candidates/.curation/receipts"
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / f"{operacion}.json").write_text(json.dumps(recibo), encoding="utf-8")
    proyecto.publish()
    assert "sin recibo válido" not in capsys.readouterr().err
    assert len(enqueue()) == 1
