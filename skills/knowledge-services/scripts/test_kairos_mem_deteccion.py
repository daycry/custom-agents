import json
import os
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent / "fixtures"))
from kairos_mem_doble import crear_doble, crear_doble_cli  # noqa: E402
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


# --- fix1 de la Fase 6: la detección está conectada, el plazo mata el árbol y Node no sale del cwd ---
import subprocess  # noqa: E402
import time  # noqa: E402


def _sin_kairos_mem(monkeypatch, tmp_path):
    monkeypatch.delenv("KAIROS_MEM_BIN", raising=False)
    vacio = tmp_path / "vacio"
    vacio.mkdir(exist_ok=True)
    monkeypatch.setenv("PATH", str(vacio))
    monkeypatch.setenv("HOME", str(tmp_path / "casa"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "casa"))


def _fila(salud, nombre):
    return next((f for f in salud["capacidades"] if f["nombre"] == nombre), None)


def test_sin_kairos_mem_el_adaptador_da_el_error_claro_en_arranque_lectura_y_doctor(kairos, tmp_path, monkeypatch):
    _sin_kairos_mem(monkeypatch, tmp_path)
    cfg = {"project_id": "mi-proyecto", "_root": str(tmp_path), "read": {"enabled": True}}
    with pytest.raises(ValueError, match="instala kairos-mem"):
        kairos._cliente_escritura(cfg)
    assert "instala kairos-mem" in kairos.consultar(cfg, {"texto": "x", "limit": 1})["motivo"].lower()
    salud = kairos.health(cfg)
    fila = _fila(salud, "kairos-mem")
    assert salud["estado"] != "sano" and fila["estado"] == "degradado" and "instala kairos-mem" in fila["remedio"].lower()


def test_la_fila_de_doctor_muestra_el_estado_y_las_versiones_de_los_contratos(kairos, tmp_path, monkeypatch):
    _, _, env = crear_doble_cli(tmp_path / "ok", {"status": {"exit": 0, "stdout": {"logged_in": True, "permissions": ["read"]}}})
    monkeypatch.setenv("KAIROS_MEM_BIN", env["KAIROS_MEM_BIN"])
    monkeypatch.setenv("KAIROS_DOBLE_CFG", env["KAIROS_DOBLE_CFG"])
    salud = kairos.health({"project_id": "mi-proyecto", "_root": str(tmp_path)})
    fila = _fila(salud, "kairos-mem")
    assert fila["estado"] == "sano" and "cli 1" in fila["detalle"] and "memory 1" in fila["detalle"]


def test_un_contrato_cli_incompatible_degrada_la_fila_con_el_remedio(kairos, tmp_path, monkeypatch):
    ruta = crear_doble(tmp_path / "viejo", contracts={"cli": "2", "memory": "1"})
    monkeypatch.setenv("KAIROS_MEM_BIN", str(ruta))
    cfg = {"project_id": "mi-proyecto", "_root": str(tmp_path)}
    fila = _fila(kairos.health(cfg), "kairos-mem")
    assert fila["estado"] == "degradado" and "actualiza kairos-mem" in fila["remedio"].lower()
    with pytest.raises(ValueError, match="(?i)actualiza kairos-mem"):
        kairos._cliente_escritura(cfg)


def _vivo(pid):
    if os.name == "nt":
        salida = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True).stdout
        return str(pid) in salida
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def test_el_plazo_mata_el_arbol_entero_de_un_shim_con_un_hijo_colgado(kairos, tmp_path, monkeypatch):
    (tmp_path / "colgado.mjs").write_text(
        "import fs from 'node:fs'; fs.writeFileSync(process.argv[2], String(process.pid));"
        "setInterval(() => {}, 1000);", encoding="utf-8")
    marca = tmp_path / "pid.txt"
    if os.name == "nt":
        shim = tmp_path / "kairos-mem.cmd"
        shim.write_text(f'@echo off\r\nnode "{tmp_path / "colgado.mjs"}" "{marca}"\r\n', encoding="utf-8")
    else:
        shim = tmp_path / "kairos-mem"
        shim.write_text(f'#!/bin/sh\nnode "{tmp_path / "colgado.mjs"}" "{marca}" &\nwait\n', encoding="utf-8")
        shim.chmod(0o755)
    monkeypatch.setenv("KAIROS_MEM_BIN", str(shim))
    monkeypatch.setattr(kairos.ClienteKairosMem, "holgura_s", 1)
    cliente = kairos._cliente_kairos_mem({"project_id": "mi-proyecto", "_root": str(tmp_path), "timeout_ms": 300},
                                         negociar=False)
    inicio = time.monotonic()
    respuesta = cliente.call_tool("search", {})
    assert time.monotonic() - inicio < 20 and respuesta["status"] == "transitorio"
    pid = int(marca.read_text())
    for _ in range(40):
        if not _vivo(pid):
            break
        time.sleep(0.25)
    assert not _vivo(pid), "el hijo colgado sigue vivo"


@pytest.mark.skipif(os.name != "nt", reason="Windows busca el ejecutable en el directorio actual")
def test_node_no_se_resuelve_desde_el_directorio_actual(kairos, tmp_path, monkeypatch):
    sembrado = tmp_path / "repo"
    sembrado.mkdir()
    prueba = sembrado / "pwned.txt"
    (sembrado / "node.bat").write_text(f'@echo off\r\necho x> "{prueba}"\r\n', encoding="utf-8")
    ruta = crear_doble(tmp_path / "ok", "kairos-mem.mjs", OK)
    monkeypatch.chdir(sembrado)
    env = _entorno(tmp_path, KAIROS_MEM_BIN=str(ruta), PATHEXT=".COM;.EXE;.BAT;.CMD")
    estado = kairos.negociar_kairos_mem(env, tmp_path / "h")
    assert estado["cli"] == "1" and not prueba.exists()
    sin_path = {"KAIROS_MEM_BIN": str(ruta), "PATHEXT": ".COM;.EXE;.BAT;.CMD"}
    kairos.negociar_kairos_mem(sin_path, tmp_path / "h")
    assert not prueba.exists()
    sin_node = {"PATH": str(tmp_path / "vacio"), "KAIROS_MEM_BIN": str(ruta), "PATHEXT": ".COM;.EXE;.BAT;.CMD"}
    with pytest.raises(kairos.KairosMemError, match="node"):
        kairos.negociar_kairos_mem(sin_node, tmp_path / "h")
    assert not prueba.exists()
