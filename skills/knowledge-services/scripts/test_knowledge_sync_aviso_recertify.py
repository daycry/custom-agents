"""El aviso de una entrada aprobada sin recibo nombra el comando que la recertifica."""

import pytest

from test_kairos_documento import Project, enqueue, json_text  # noqa: F401


def avisos(capsys, outcome):
    captured = capsys.readouterr()
    return json_text(outcome) + captured.out + captured.err, captured


def test_una_entrada_sin_recibo_se_avisa_con_el_comando_exacto_y_su_id(tmp_path, enqueue, capsys):
    project = Project(tmp_path)
    project.entry("antigua", receipt="missing")

    outcome = project.publish()

    texto, captured = avisos(capsys, outcome)
    assert "knowledge-curation.py recertify antigua" in captured.err, texto
    assert "antigua" in captured.err


def test_el_aviso_no_envia_la_entrada_sin_recibo_ni_cambia_el_resultado(tmp_path, enqueue, capsys):
    sin_recibo = Project(tmp_path / "sin")
    sin_recibo.entry("antigua", receipt="missing")
    editada = Project(tmp_path / "editada")
    editada.entry("antigua", receipt="stale")

    resultado_sin = sin_recibo.publish()
    resultado_editada = editada.publish()

    assert not enqueue()
    assert resultado_sin == resultado_editada


@pytest.mark.parametrize("receipt", ["stale", "incomplete"])
def test_el_aviso_conserva_la_via_de_volver_a_aprobar_cuando_el_recibo_existe_pero_no_vale(
        tmp_path, enqueue, capsys, receipt):
    project = Project(tmp_path)
    project.entry("antigua", receipt=receipt)

    outcome = project.publish()

    texto, captured = avisos(capsys, outcome)
    assert "knowledge-curator" in captured.err and "antigua" in captured.err, texto


def test_el_id_del_aviso_se_redacta_como_el_nombre_de_la_entrada(tmp_path, enqueue, capsys):
    project = Project(tmp_path)
    secreto = "ghp_a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8s9T0"
    project.entry(secreto.lower(), receipt="missing")

    project.publish()

    assert secreto.lower() not in capsys.readouterr().err


@pytest.mark.parametrize("final", [b"\r\n", b"\n"], ids=["crlf", "lf"])
def test_una_entrada_con_recibo_se_publica_con_cualquier_final_de_linea_sin_avisar(tmp_path, enqueue, capsys, final):
    project = Project(tmp_path)
    project.entry("antigua", receipt="valid")
    ruta = tmp_path / "docs/knowledge/approved/gotchas/antigua.md"
    ruta.write_bytes(ruta.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", final))

    outcome = project.publish()

    captured = capsys.readouterr()
    assert "sin recibo válido" not in captured.err, captured.err
    assert len(enqueue()) == 1, json_text(outcome)
