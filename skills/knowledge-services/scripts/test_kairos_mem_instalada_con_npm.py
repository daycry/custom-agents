"""kairos-mem instalada con npm en Linux o macOS: el PATH tiene un enlace sin extensión a su `.mjs`."""
import json
import os
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent / "fixtures"))
from kairos_mem_doble import crear_doble  # noqa: E402
from test_backends_init import binit  # noqa: E402

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="requiere Node")
OK = {"cli": "1", "memory": "1"}


@pytest.fixture
def kairos():
    return binit.cargar_adaptador("kairos")


def _npm(tmp_path, nombre="kairos-mem", paquete="@daycry/kairos-mem"):
    """(enlace, .mjs) como los deja `npm i -g`: `bin/kairos-mem` → `lib/node_modules/<paquete>/bin/kairos-mem.mjs`."""
    raiz = tmp_path / "lib" / "node_modules" / paquete
    real = crear_doble(raiz / "bin", "kairos-mem.mjs", OK)
    (raiz / "package.json").write_text(json.dumps({"name": paquete, "bin": {"kairos-mem": "bin/kairos-mem.mjs"}}),
                                       encoding="utf-8")
    enlace = tmp_path / "bin" / nombre
    enlace.parent.mkdir()
    try:
        enlace.symlink_to(real)
    except (OSError, NotImplementedError):
        pytest.skip("sin permiso para crear enlaces simbólicos")
    return enlace, real


@pytest.mark.parametrize("origen", ["env", "path"])
def test_se_usa_el_mjs_al_que_apunta_el_enlace(kairos, tmp_path, origen):
    if origen == "path" and os.name == "nt":
        pytest.skip("en Windows npm crea un `.cmd`, no un enlace")
    enlace, real = _npm(tmp_path)
    nodo = str(Path(shutil.which("node")).parent)
    env = {"PATH": nodo, "KAIROS_MEM_BIN": str(enlace)} if origen == "env" else {
        "PATH": str(enlace.parent) + os.pathsep + nodo}
    env["SystemRoot"] = os.environ.get("SystemRoot", "")
    estado = kairos.negociar_kairos_mem(env, tmp_path / "sin-hogar")
    assert estado["cli"] == "1" and Path(estado["ruta"]) == real.resolve()


@pytest.mark.parametrize("caso", [{"nombre": "otro"}, {"paquete": "otro-paquete"}])
def test_otro_nombre_u_otro_paquete_se_siguen_rechazando(kairos, tmp_path, caso):
    enlace, _ = _npm(tmp_path, **caso)
    with pytest.raises(kairos.KairosMemError, match="(?i)no se puede lanzar tal cual"):
        kairos.localizar_kairos_mem({"KAIROS_MEM_BIN": str(enlace), "PATH": ""}, tmp_path / "sin-hogar")
