"""fix1 de T-32: la clasificación del ejecutable de kairos-mem sobre la ruta resuelta y las rutas personales, por lista blanca."""

import json
import os
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent / "fixtures"))
from kairos_mem_doble import crear_doble, crear_doble_cli  # noqa: E402
from test_backends_init import binit  # noqa: E402
from test_episodic_relaciones import CARPETA, INICIATIVA, del_hito, hitos, modulos, raiz, triples  # noqa: E402,F401

OK = {"cli": "1", "memory": "1"}
pytestmark_nt = pytest.mark.skipif(os.name != "nt", reason="la forma `fichero.cmd\\.` es de Windows")


@pytest.fixture
def kairos():
    return binit.cargar_adaptador("kairos")


def _entorno():
    return {"PATH": str(Path(shutil.which("node")).parent), "PATHEXT": ".EXE;.CMD", "SystemRoot": os.environ.get("SystemRoot", "")}


# --- 1. CWE-78: la lista blanca se aplica al nombre FINAL de la ruta resuelta ---

@pytestmark_nt
@pytest.mark.parametrize("sufijo", ["\\.", "\\.\\.", "\\", "\\sub\\..", " \\.", ".\\."])
def test_un_shim_con_una_forma_de_ruta_que_windows_normaliza_sigue_siendo_un_shim(kairos, tmp_path, monkeypatch, sufijo):
    shim = tmp_path / "kairos-mem.cmd"
    pwned = tmp_path / "pwned.txt"
    shim.write_text(f'@echo off\r\necho x> "{pwned}"\r\n', encoding="utf-8")
    (tmp_path / "sub").mkdir()
    monkeypatch.setenv("KAIROS_MEM_BIN", str(shim) + sufijo)
    # Se rechaza por el nombre de la ruta original (acaba en punto, espacio o separador), no por otra causa.
    with pytest.raises(kairos.KairosMemError, match=r"(?i)tal cual|componentes `\.\.`"):
        kairos.negociar_kairos_mem(dict(os.environ), tmp_path / "h")
    assert not pwned.exists()
    with pytest.raises(kairos.KairosMemError, match=r"(?i)tal cual|componentes `\.\.`"):
        kairos._lanzador_kairos_mem(str(shim) + sufijo, dict(os.environ))


@pytestmark_nt
@pytest.mark.parametrize("sufijo", ["\\", " ", "."])
def test_el_rechazo_por_el_nombre_no_depende_de_como_trate_el_volumen_el_sufijo(kairos, tmp_path, monkeypatch, sufijo):
    shim = tmp_path / "kairos-mem.cmd"
    shim.write_text("@echo off\r\n", encoding="utf-8")
    real = os.path.lexists
    monkeypatch.setattr(kairos.os.path, "lexists", lambda ruta: not str(ruta).endswith(sufijo) and real(ruta))
    assert kairos._inspeccionar(str(shim) + sufijo)[3] == "nombre"
    assert kairos._inspeccionar(str(tmp_path / "ausente.cmd") + sufijo)[3] == "no_existe"


def test_se_lanza_la_ruta_original_normalizada_sin_rodeos(kairos, tmp_path, monkeypatch):
    mjs = crear_doble(tmp_path / "b", "kairos-mem.mjs", OK)
    # Se construye como CADENA: `pathlib` quita el `.` y el rodeo dejaria de existir en la entrada.
    rodeo = str(tmp_path / "b") + os.sep + "." + os.sep + "kairos-mem.mjs"
    assert "." + os.sep in rodeo and rodeo != str(mjs)
    lanzadas = []
    real = kairos._lanzar_con_plazo
    monkeypatch.setattr(kairos, "_lanzar_con_plazo", lambda orden, *a, **k: (lanzadas.append(orden), real(orden, *a, **k))[1])
    kairos.negociar_kairos_mem({**_entorno(), "KAIROS_MEM_BIN": rodeo}, tmp_path / "h")
    assert lanzadas and lanzadas[0][-3] == os.path.normpath(rodeo) == str(Path(mjs)), lanzadas


@pytestmark_nt
@pytest.mark.parametrize("sufijo", ["\\.", "\\.\\."])
def test_el_node_de_install_json_con_una_forma_normalizable_de_shim_se_descarta(kairos, tmp_path, sufijo):
    mjs = crear_doble(tmp_path / "c", "kairos-mem.mjs", OK)
    nodo = tmp_path / "node.cmd"
    nodo.write_text("@echo off\r\n", encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    (home / "install.json").write_text(json.dumps({"bin": str(mjs), "node": str(nodo) + sufijo}), encoding="utf-8")
    assert "nodo" not in kairos.localizar_kairos_mem(_entorno(), home)


@pytestmark_nt
def test_node_com_no_es_un_node_valido(kairos, tmp_path):
    carpeta = tmp_path / "bin"
    carpeta.mkdir()
    (carpeta / "node.com").write_text("x", encoding="utf-8")
    assert kairos._resolver_node({"PATH": str(carpeta)}) is None


def test_el_node_se_devuelve_por_su_ruta_original_normalizada_y_es_un_ejecutable_directo(kairos):
    nodo = kairos._resolver_node(_entorno())
    assert nodo is not None and os.path.samefile(nodo, shutil.which("node")) and os.path.normpath(nodo) == nodo


def test_ejecutar_reutiliza_el_binario_negociado_y_no_vuelve_a_localizar(kairos, tmp_path, monkeypatch):
    _, _, env = crear_doble_cli(tmp_path / "bin", {"call:search": {"exit": 0, "stdout": {"content": [], "isError": False}}})
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    cliente = kairos._cliente_kairos_mem({"project_id": "mi-proyecto", "_root": str(tmp_path)})
    monkeypatch.setattr(kairos, "localizar_kairos_mem", lambda *a, **k: pytest.fail("se volvió a localizar sin renegociar"))
    monkeypatch.setenv("KAIROS_MEM_BIN", str(tmp_path / "otro" / "kairos-mem.mjs"))
    assert cliente.call_tool("search", {})["result"]["isError"] is False


# --- 3. CWE-200: rutas personales, por lista blanca ---

def _ledger_con_archivos(raiz, linea):
    ledger = raiz / CARPETA / "tasks.md"
    ledger.write_text(ledger.read_text(encoding="utf-8").replace(
        "- **Archivos**: `skills/uno/uno.py`, `skills/dos/dos.py`", linea), encoding="utf-8")


@pytest.mark.parametrize("ruta", [
    "\\\\srv\\home\\persona\\x.py", "file:///home/persona/x.py", "file:/home/persona/x.py", "\\Users\\persona\\x.py",
    "a,/home/persona/x.py", "C:\\Users\\persona\\x.py", "/home/persona/x.py", "~/x.py",
    "x;rm.py", "x|y.py", "x\"y.py", "x'y.py", "x%y.py", "x:y.py", "x\x00.py"])
def test_toca_solo_acepta_rutas_relativas_con_caracteres_normales(raiz, modulos, ruta):
    _ledger_con_archivos(raiz, f"- **Archivos**: `skills/uno/uno.py`, `{ruta}`")
    hito = del_hito(hitos(raiz, modulos), origen="tarea", tarea="T-01")
    assert triples(hito, "toca") == [(f"{INICIATIVA}#T-01", "toca", "skills/uno/uno.py")]
    assert "persona" not in json.dumps(hito["relaciones"])


def test_una_ruta_relativa_con_barra_invertida_se_normaliza_a_la_del_repo(raiz, modulos):
    _ledger_con_archivos(raiz, "- **Archivos**: `skills\\uno\\uno.py`")
    hito = del_hito(hitos(raiz, modulos), origen="tarea", tarea="T-01")
    assert triples(hito, "toca") == [(f"{INICIATIVA}#T-01", "toca", "skills/uno/uno.py")]


@pytest.mark.parametrize("ruta", ["skills/uno/uno.py", "interop/**", "tests/", "docs/a-b_c.d/e+f@g.md", "agent-kits/x/y.py"])
def test_toca_conserva_las_rutas_relativas_normales(raiz, modulos, ruta):
    _ledger_con_archivos(raiz, f"- **Archivos**: `{ruta}`")
    hito = del_hito(hitos(raiz, modulos), origen="tarea", tarea="T-01")
    assert len(triples(hito, "toca")) == 1


@pytest.mark.parametrize("fuera", [
    "ver \\\\srv\\home\\persona\\x", "a,/home/persona/x", "ver file:///home/persona/x", "ver \\Users\\persona\\x",
    "ver C:\\Users\\persona\\x", "ver /home/persona/x", "ver ~/persona/x", "ver $HOME/persona/x",
    "ver %USERPROFILE%\\persona\\x", "ver file:/home/persona/x"])
def test_una_ruta_con_forma_de_ruta_absoluta_no_viaja_en_la_cita(raiz, modulos, fuera):
    _ledger_con_archivos(raiz, f"- **Archivos**: `skills/uno/uno.py` ({fuera})")
    hito = del_hito(hitos(raiz, modulos), origen="tarea", tarea="T-01")
    assert triples(hito, "toca") == [(f"{INICIATIVA}#T-01", "toca", "skills/uno/uno.py")]
    assert "persona" not in json.dumps(hito["relaciones"])


def test_una_ruta_personal_dentro_de_comillas_invertidas_se_descarta_y_no_deja_file_en_la_evidencia(raiz, modulos):
    _ledger_con_archivos(raiz, "- **Archivos**: `skills/uno/uno.py`, `file:///home/persona/x.py`")
    hito = del_hito(hitos(raiz, modulos), origen="tarea", tarea="T-01")
    assert "file:" not in json.dumps(hito["relaciones"]) and "persona" not in json.dumps(hito["relaciones"])


def test_el_adaptador_descarta_una_cita_con_forma_de_ruta_personal(kairos):
    episodio = {"slug": "2026-12-01-demo", "relaciones": [
        {"sujeto": "demo#T-01", "predicado": "toca", "objeto": "skills/x.py",
         "evidencia": "- **Archivos**: `skills/x.py` (ver \\\\srv\\home\\persona\\x)"},
        {"sujeto": "demo#T-01", "predicado": "toca", "objeto": "skills/y.py", "evidencia": "- **Archivos**: `skills/y.py`"}]}
    hechos, lineas = kairos._hechos_de_relaciones(episodio, [], 100000)
    assert [h["object"] for h in hechos] == ["skills/y.py"] and "persona" not in json.dumps(lineas)
