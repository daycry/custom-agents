import json
import os
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent / "fixtures"))
from kairos_mem_contrato import ejemplos  # noqa: E402
from kairos_mem_doble import crear_doble, crear_doble_cli  # noqa: E402
from test_backends_init import binit  # noqa: E402

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="requiere Node")
OK = {"cli": "1", "memory": "1"}
ESTADO = {**ejemplos()["status.logged-in-capturing"]["stdout"], "project_id": "mi-proyecto"}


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
    b = crear_doble(tmp_path / "b", "kairos-mem.exe" if os.name == "nt" else "kairos-mem", OK)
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
    assert kairos._lanzador_kairos_mem(str(ruta), {"PATH": str(Path(shutil.which("node")).parent)})[1] == str(ruta.resolve())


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
    malo = crear_doble(tmp_path / "m", salida=5, cuerpo={"error": "transient"}, fuera_de_contrato=True)
    with pytest.raises(kairos.KairosMemError):
        kairos.negociar_kairos_mem(_entorno(tmp_path, KAIROS_MEM_BIN=str(malo)), tmp_path / "h")


# --- fix1 de la Fase 6: la detección está conectada, el plazo mata el árbol y Node no sale del cwd ---
import json as _json  # noqa: E402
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
    _, _, env = crear_doble_cli(tmp_path / "ok", {"status": {"exit": 0, "stdout": {**ESTADO, "permissions": ["read"]}}})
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
        salida = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True,
                                encoding="utf-8", errors="replace").stdout
        return str(pid) in salida
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


@pytest.mark.skipif(os.name != "nt", reason="Windows busca el ejecutable en el directorio actual")
def test_node_no_se_resuelve_desde_el_directorio_actual(kairos, tmp_path, monkeypatch):
    monkeypatch.delenv("NoDefaultCurrentDirectoryInExePath", raising=False)
    ruta = crear_doble(tmp_path / "ok", "kairos-mem.mjs", OK)
    env = _entorno(tmp_path, KAIROS_MEM_BIN=str(ruta), PATHEXT=".COM;.EXE;.BAT;.CMD")  # antes de plantar node.bat
    sembrado = tmp_path / "repo"
    sembrado.mkdir()
    prueba = sembrado / "pwned.txt"
    (sembrado / "node.bat").write_text(f'@echo off\r\necho x> "{prueba}"\r\n', encoding="utf-8")
    monkeypatch.chdir(sembrado)
    estado = kairos.negociar_kairos_mem(env, tmp_path / "h")
    assert estado["cli"] == "1" and not prueba.exists()
    sin_path = {"KAIROS_MEM_BIN": str(ruta), "PATHEXT": ".COM;.EXE;.BAT;.CMD"}
    kairos.negociar_kairos_mem(sin_path, tmp_path / "h")
    assert not prueba.exists()
    sin_node = {"PATH": str(tmp_path / "vacio"), "KAIROS_MEM_BIN": str(ruta), "PATHEXT": ".COM;.EXE;.BAT;.CMD"}
    with pytest.raises(kairos.KairosMemError, match="node"):
        kairos.negociar_kairos_mem(sin_node, tmp_path / "h")
    assert not prueba.exists()


# --- fix2 de la Fase 6: un único lanzador con plazo, taskkill absoluto, nunca .cmd/.bat y KAIROS_MEM_BIN absoluto ---
_HIJO_COLGADO = (
    "import {spawn} from 'node:child_process';"
    "spawn(process.execPath, ['-e', 'require(\"fs\").writeFileSync(process.argv[1], String(process.pid));"
    "setInterval(()=>{},1000)', process.env.KAIROS_MARCA], {stdio: 'inherit'});"
    "setInterval(() => {}, 1000);")


def _colgado(tmp_path, monkeypatch):
    ruta = tmp_path / "colgado" / "kairos-mem.mjs"
    ruta.parent.mkdir()
    ruta.write_text(_HIJO_COLGADO, encoding="utf-8")
    marca = tmp_path / "hijo.pid"
    monkeypatch.setenv("KAIROS_MEM_BIN", str(ruta))
    monkeypatch.setenv("KAIROS_MARCA", str(marca))
    return marca


def _esperar_muerte(marca):
    for _ in range(40):
        if marca.exists() and marca.read_text().strip():
            break
        time.sleep(0.25)
    # El centinela lo escribe el nieto al empezar: si no existe, la prueba no ha lanzado nada y no demuestra nada.
    assert marca.exists() and marca.read_text().strip(), "el hijo colgado no llegó a arrancar: la prueba no prueba nada"
    pid = int(marca.read_text())
    for _ in range(40):
        if not _vivo(pid):
            return True
        time.sleep(0.25)
    return False


def test_la_negociacion_tiene_plazo_y_mata_el_arbol_con_un_node_colgado(kairos, tmp_path, monkeypatch):
    marca = _colgado(tmp_path, monkeypatch)
    monkeypatch.setattr(kairos, "_MEM_PLAZO_S", 8)   # holgado: el nieto tiene que haber arrancado antes del corte
    inicio = time.monotonic()
    with pytest.raises(kairos.KairosMemError, match="(?i)version"):
        kairos.negociar_kairos_mem(dict(os.environ), tmp_path / "h")
    assert time.monotonic() - inicio < 40
    assert _esperar_muerte(marca), "el hijo colgado de la negociacion sigue vivo"


def _negociar_con_plazo_total(kairos, tmp_path, monkeypatch, *, respetar):
    """Plazo de cada llamada de 30 s y plazo TOTAL de 8 s; con `respetar=False` se simula el mutante que ignora `deadline_at`."""
    marca = _colgado(tmp_path, monkeypatch)
    monkeypatch.setattr(kairos, "_MEM_PLAZO_S", 30)
    inicio = time.monotonic()
    with pytest.raises(kairos.KairosMemError):
        kairos.negociar_kairos_mem(dict(os.environ), tmp_path / "h",
                                   deadline_at=time.monotonic() + 8 if respetar else None)
    return time.monotonic() - inicio, marca


def test_la_negociacion_respeta_el_plazo_total_de_la_lectura(kairos, tmp_path, monkeypatch):
    # El total (8 s) es claramente menor que el de la llamada (30 s): si no se respeta, tarda unos 30 s.
    transcurrido, marca = _negociar_con_plazo_total(kairos, tmp_path, monkeypatch, respetar=True)
    assert transcurrido < 20
    assert _esperar_muerte(marca)


def test_el_test_del_plazo_total_discrimina_el_mutante_que_ignora_deadline_at(kairos, tmp_path, monkeypatch):
    transcurrido, _ = _negociar_con_plazo_total(kairos, tmp_path, monkeypatch, respetar=False)
    assert transcurrido >= 20, "sin deadline_at la negociación debería esperar los 30 s de la llamada"


def test_un_cliente_con_el_plazo_ya_vencido_no_lanza_ningun_proceso(kairos, tmp_path, monkeypatch):
    _, registro, env = crear_doble_cli(tmp_path / "bin", {})
    monkeypatch.setenv("KAIROS_MEM_BIN", env["KAIROS_MEM_BIN"])
    monkeypatch.setenv("KAIROS_DOBLE_CFG", env["KAIROS_DOBLE_CFG"])
    cliente = kairos._cliente_kairos_mem({"project_id": "mi-proyecto", "_root": str(tmp_path),
                                          "_deadline_at": time.monotonic() - 1}, negociar=False)
    assert cliente.call_tool("search", {})["status"] == "transitorio"
    assert registro.read_text() == ""


@pytest.mark.skipif(os.name != "nt", reason="taskkill es de Windows")
def test_taskkill_se_lanza_por_su_ruta_absoluta_de_system32(kairos, tmp_path, monkeypatch):
    marca = _colgado(tmp_path, monkeypatch)
    llamadas_run = []
    real = subprocess.run
    monkeypatch.setattr(kairos.subprocess, "run", lambda orden, *a, **k: (llamadas_run.append(orden), real(orden, *a, **k))[1])
    monkeypatch.setattr(kairos, "_MEM_PLAZO_S", 8)
    with pytest.raises(kairos.KairosMemError):
        kairos.negociar_kairos_mem(dict(os.environ), tmp_path / "h")
    esperado = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "taskkill.exe")
    assert llamadas_run and llamadas_run[0][0].lower() == esperado.lower() and os.path.isfile(esperado)
    assert _esperar_muerte(marca)


@pytest.mark.parametrize("extension", [".cmd", ".bat"])
def test_un_shim_cmd_o_bat_nunca_se_lanza_y_se_resuelve_su_mjs(kairos, tmp_path, monkeypatch, extension):
    carpeta = tmp_path / "npm"
    paquete = carpeta / "node_modules" / "@daycry" / "kairos-mem"
    (paquete / "bin").mkdir(parents=True)
    _, registro, env = crear_doble_cli(tmp_path / "real", {})
    (paquete / "bin" / "kairos-mem.mjs").write_text(Path(env["KAIROS_MEM_BIN"]).read_text(encoding="utf-8"), encoding="utf-8")
    (paquete / "package.json").write_text(_json.dumps({"name": "@daycry/kairos-mem", "bin": {"kairos-mem": "bin/kairos-mem.mjs"}}))
    pwned = tmp_path / "pwned.txt"
    shim = carpeta / f"kairos-mem{extension}"
    shim.write_text(f'@echo off\r\necho x> "{pwned}"\r\n', encoding="utf-8")
    raiz = tmp_path / "a&b"
    raiz.mkdir()
    monkeypatch.setenv("KAIROS_MEM_BIN", str(shim))
    monkeypatch.setenv("KAIROS_DOBLE_CFG", env["KAIROS_DOBLE_CFG"])
    cliente = kairos._cliente_kairos_mem({"project_id": "mi-proyecto", "_root": str(raiz)})
    cliente.call_tool("search", {})
    assert not pwned.exists()
    llamada = [x for x in _json.loads("[" + ",".join(registro.read_text().splitlines()) + "]") if x["argv"][0] == "call"][0]
    assert str(raiz) in llamada["argv"]


def test_un_shim_cmd_sin_paquete_resoluble_da_el_error_con_el_remedio(kairos, tmp_path, monkeypatch):
    shim = tmp_path / "kairos-mem.cmd"
    pwned = tmp_path / "pwned.txt"
    shim.write_text(f'@echo off\r\necho x> "{pwned}"\r\n', encoding="utf-8")
    monkeypatch.setenv("KAIROS_MEM_BIN", str(shim))
    with pytest.raises(kairos.KairosMemError, match="KAIROS_MEM_BIN.*\\.mjs"):
        kairos.negociar_kairos_mem(dict(os.environ), tmp_path / "h")
    assert not pwned.exists()


def test_el_bin_del_paquete_no_puede_salir_de_su_carpeta(kairos, tmp_path, monkeypatch):
    paquete = tmp_path / "node_modules" / "@daycry" / "kairos-mem"
    paquete.mkdir(parents=True)
    fuera = tmp_path / "fuera.mjs"
    fuera.write_text("process.exit(0)", encoding="utf-8")
    (paquete / "package.json").write_text(_json.dumps({"bin": "../../../fuera.mjs"}))
    shim = tmp_path / "kairos-mem.cmd"
    shim.write_text("@echo off\r\n", encoding="utf-8")
    monkeypatch.setenv("KAIROS_MEM_BIN", str(shim))
    with pytest.raises(kairos.KairosMemError, match="KAIROS_MEM_BIN"):
        kairos.negociar_kairos_mem(dict(os.environ), tmp_path / "h")


def test_kairos_mem_bin_relativo_se_rechaza(kairos, tmp_path, monkeypatch):
    (tmp_path / "kairos-mem.mjs").write_text("process.exit(0)", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    with pytest.raises(kairos.KairosMemError, match="(?i)absoluta"):
        kairos.negociar_kairos_mem({"KAIROS_MEM_BIN": "kairos-mem.mjs", "PATH": os.environ["PATH"]}, tmp_path / "h")


def test_el_plazo_de_una_llamada_mata_el_arbol_entero_con_un_hijo_colgado(kairos, tmp_path, monkeypatch):
    marca = _colgado(tmp_path, monkeypatch)
    monkeypatch.setattr(kairos.ClienteKairosMem, "holgura_s", 3)
    cliente = kairos._cliente_kairos_mem({"project_id": "mi-proyecto", "_root": str(tmp_path), "timeout_ms": 5000},
                                         negociar=False)
    inicio = time.monotonic()
    assert cliente.call_tool("search", {})["status"] == "transitorio"
    assert time.monotonic() - inicio < 40
    assert _esperar_muerte(marca)


def test_install_json_con_node_absoluto_lo_aporta_y_sin_el_se_resuelve_sin_el_cwd(kairos, tmp_path):
    mjs = crear_doble(tmp_path / "c", "kairos-mem.mjs", OK)
    nodo = shutil.which("node")
    home = tmp_path / "home"
    home.mkdir()
    (home / "install.json").write_text(_json.dumps({"bin": str(mjs), "node": nodo, "version": "1.0.0"}), encoding="utf-8")
    env = _entorno(tmp_path)
    assert kairos.localizar_kairos_mem(env, home)["nodo"] == os.path.normpath(nodo)
    (home / "install.json").write_text(_json.dumps({"bin": str(mjs), "node": "relativo/node"}), encoding="utf-8")
    assert "nodo" not in kairos.localizar_kairos_mem(env, home)
    assert kairos.negociar_kairos_mem(env, home)["cli"] == "1"


def test_un_candidato_del_path_no_resoluble_se_descarta_y_se_pasa_al_siguiente(kairos, tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "kairos-mem.cmd").write_text("@echo off\r\n", encoding="utf-8")
    mjs = crear_doble(tmp_path / "c", "kairos-mem.mjs", OK)
    home = tmp_path / "home"
    home.mkdir()
    (home / "install.json").write_text(_json.dumps({"bin": str(mjs)}), encoding="utf-8")
    env = _entorno(tmp_path)
    env["PATH"] += os.pathsep + str(tmp_path / "a")
    env["PATHEXT"] = ".CMD;.EXE"
    hallado = kairos.localizar_kairos_mem(env, home)
    assert hallado["origen"] == "install" and Path(hallado["ruta"]) == mjs
