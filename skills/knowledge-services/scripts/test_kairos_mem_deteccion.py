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


def _entorno(tmp_path, **extra):
    """Entorno aislado: PATH vacío salvo Node, sin KAIROS_MEM_BIN."""
    nodo = str(Path(shutil.which("node")).parent)
    env = {"PATH": nodo, "PATHEXT": ".EXE;.CMD", "SYSTEMROOT": os.environ.get("SYSTEMROOT", "")}
    env.update(extra)
    return env


def _install(home, bin_):
    home.mkdir(parents=True, exist_ok=True)
    (home / "install.json").write_text(json.dumps({"bin": str(bin_), "version": "1.0.0"}), encoding="utf-8")


def test_orden_env_path_install(kairos, tmp_path):
    a = crear_doble(tmp_path / "a", "a.mjs", OK)
    b = crear_doble(tmp_path / "b", "kairos-mem.cmd" if os.name == "nt" else "kairos-mem", OK)
    c = crear_doble(tmp_path / "c", "c.mjs", OK)
    home = tmp_path / "home"
    _install(home, c)
    env = _entorno(tmp_path, KAIROS_MEM_BIN=str(a))
    env["PATH"] += os.pathsep + str(tmp_path / "b")
    assert kairos.localizar_kairos_mem(env, home)["origen"] == "env"
    del env["KAIROS_MEM_BIN"]
    hallado = kairos.localizar_kairos_mem(env, home)
    assert hallado["origen"] == "path" and Path(hallado["ruta"]) == b
    env["PATH"] = str(Path(shutil.which("node")).parent)
    hallado = kairos.localizar_kairos_mem(env, home)
    assert hallado["origen"] == "install" and Path(hallado["ruta"]) == c


def test_env_inexistente_no_cae_al_resto(kairos, tmp_path):
    c = crear_doble(tmp_path / "c", "c.mjs", OK)
    _install(tmp_path / "home", c)
    env = _entorno(tmp_path, KAIROS_MEM_BIN=str(tmp_path / "no-existe.mjs"))
    assert kairos.localizar_kairos_mem(env, tmp_path / "home") is None


def test_install_solo_toma_la_ruta(kairos, tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    (home / "install.json").write_text(json.dumps({"bin": "relativa.mjs", "token": "secreto"}), encoding="utf-8")
    assert kairos.localizar_kairos_mem(_entorno(tmp_path), home) is None


@pytest.mark.parametrize("nombre", ["kairos-mem.mjs", "kairos-mem.cjs", "kairos-mem.js"])
def test_ejecutable_de_node_sin_shell(kairos, tmp_path, nombre):
    ruta = crear_doble(tmp_path, nombre, OK)
    estado = kairos.negociar_kairos_mem(_entorno(tmp_path, KAIROS_MEM_BIN=str(ruta)), tmp_path / "h")
    assert estado["cli"] == "1" and estado["memory"] == "1"
    assert kairos._lanzador_kairos_mem(str(ruta), {"PATH": str(Path(shutil.which("node")).parent)})[1] == str(ruta)


def test_contratos_expuestos_y_memoria_disponible(kairos, tmp_path):
    ruta = crear_doble(tmp_path, contracts=OK)
    estado = kairos.negociar_kairos_mem(_entorno(tmp_path, KAIROS_MEM_BIN=str(ruta)), tmp_path / "h")
    assert estado["contratos"] == OK and estado["memoria_sesion"] is True and estado["avisos"] == []


@pytest.mark.parametrize("contracts", [{"cli": "1"}, {"cli": "1", "memory": "2"}])
def test_sin_memory_degrada_con_aviso(kairos, tmp_path, contracts):
    ruta = crear_doble(tmp_path, contracts=contracts)
    estado = kairos.negociar_kairos_mem(_entorno(tmp_path, KAIROS_MEM_BIN=str(ruta)), tmp_path / "h")
    assert estado["memoria_sesion"] is False and estado["avisos"] and "memoria de sesi" in estado["avisos"][0]
    assert estado["cli"] == "1"


def test_cli_incompatible_error_claro(kairos, tmp_path):
    ruta = crear_doble(tmp_path, contracts={"cli": "2", "memory": "1"})
    with pytest.raises(kairos.KairosMemError) as e:
        kairos.negociar_kairos_mem(_entorno(tmp_path, KAIROS_MEM_BIN=str(ruta)), tmp_path / "h")
    assert "actualiza kairos-mem" in str(e.value).lower()


def test_ausente_error_instala_sin_modo_heredado(kairos, tmp_path):
    with pytest.raises(kairos.KairosMemError) as e:
        kairos.negociar_kairos_mem(_entorno(tmp_path), tmp_path / "h")
    texto = str(e.value).lower()
    assert "instala kairos-mem" in texto and "/plugin" in texto and "mp_" not in texto


def test_salida_no_cero_o_json_roto_error(kairos, tmp_path):
    malo = crear_doble(tmp_path / "m", salida=5, cuerpo={"error": "transient"})
    with pytest.raises(kairos.KairosMemError):
        kairos.negociar_kairos_mem(_entorno(tmp_path, KAIROS_MEM_BIN=str(malo)), tmp_path / "h")
