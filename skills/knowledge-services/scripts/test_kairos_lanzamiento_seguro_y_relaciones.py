"""Deuda de T-32: category en lista, rutas de las relaciones, filtro del adaptador y lanzamiento seguro de kairos-mem."""

import json
import os
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent / "fixtures"))
from kairos_mem_doble import crear_doble, crear_doble_cli  # noqa: E402
from test_backends_init import binit  # noqa: E402
from test_episodic_relaciones import (  # noqa: E402,F401
    CARPETA, INICIATIVA, del_hito, hitos, modulos, raiz, triples,
)

OK = {"cli": "1", "memory": "1"}


@pytest.fixture
def kairos():
    return binit.cargar_adaptador("kairos")


def _ledger_con_archivos(raiz, linea):
    ledger = raiz / CARPETA / "tasks.md"
    ledger.write_text(ledger.read_text(encoding="utf-8").replace(
        "- **Archivos**: `skills/uno/uno.py`, `skills/dos/dos.py`", linea), encoding="utf-8")


# --- category en lista o con la clave en español (regresión de T-34) ---

@pytest.mark.parametrize("categoria", ["[LESSON]", "{a: b}", "42", "null", "[[LESSON]]"])
def test_una_category_que_no_es_texto_no_tumba_la_sincronizacion(raiz, modulos, categoria):
    ruta = raiz / "docs/knowledge/approved/lessons/LES-001-demo.md"
    ruta.write_text(ruta.read_text(encoding="utf-8").replace("category: LESSON", f"category: {categoria}"), encoding="utf-8")
    todos = hitos(raiz, modulos)
    assert todos and all(r["objeto"] != f"{CARPETA}/retro.md" or r["sujeto"] != "LES-001"
                         for h in todos for r in h["relaciones"] if r["predicado"] == "se_apoya_en")


def test_la_clave_categoria_en_espanol_cuenta_como_category(raiz, modulos):
    ruta = raiz / "docs/knowledge/approved/lessons/LES-001-demo.md"
    ruta.write_text(ruta.read_text(encoding="utf-8").replace("category: LESSON", "categoria: LESSON"), encoding="utf-8")
    retro = del_hito(hitos(raiz, modulos, categorias=("LESSON",)), origen="retro")
    assert triples(retro, "se_apoya_en") == [("LES-001", "se_apoya_en", f"{CARPETA}/retro.md")]


# --- rutas de `toca` ---

@pytest.mark.parametrize("ruta", ["skills/../../fuera/x.py", "../x.py", "$HOME/x.py", "${HOME}/x.py",
                                  "%USERPROFILE%\\x.py", "$USERPROFILE/x.py", "skills/uno/../../../etc/passwd"])
def test_un_toca_que_se_sale_del_repo_o_usa_variables_de_entorno_se_descarta(raiz, modulos, ruta):
    _ledger_con_archivos(raiz, f"- **Archivos**: `skills/uno/uno.py`, `{ruta}`")
    hito = del_hito(hitos(raiz, modulos), origen="tarea", tarea="T-01")
    assert triples(hito, "toca") == [(f"{INICIATIVA}#T-01", "toca", "skills/uno/uno.py")]
    assert "HOME" not in json.dumps(hito["relaciones"]) and "USERPROFILE" not in json.dumps(hito["relaciones"])


def test_una_ruta_con_puntos_intermedios_se_normaliza_dentro_del_repo(raiz, modulos):
    _ledger_con_archivos(raiz, "- **Archivos**: `skills/uno/../dos/dos.py`")
    hito = del_hito(hitos(raiz, modulos), origen="tarea", tarea="T-01")
    assert triples(hito, "toca") == [(f"{INICIATIVA}#T-01", "toca", "skills/dos/dos.py")]


def test_una_ruta_absoluta_fuera_de_las_comillas_no_viaja_en_la_evidencia(raiz, modulos):
    _ledger_con_archivos(raiz, "- **Archivos**: `skills/uno/uno.py` (ver /home/persona/otro/secreto.txt y C:\\Users\\persona\\x)")
    hito = del_hito(hitos(raiz, modulos), origen="tarea", tarea="T-01")
    assert triples(hito, "toca") == [(f"{INICIATIVA}#T-01", "toca", "skills/uno/uno.py")]
    assert "persona" not in json.dumps(hito["relaciones"])


# --- filtro del adaptador: strip() antes de comprobar la ruta absoluta ---

@pytest.mark.parametrize("sujeto", ["\x0b/home/persona/a.py", "\u00a0/etc/passwd", "\ufeff~/a.py", "\x1c/etc/x", "\n C:/Users/x"])
def test_el_filtro_del_adaptador_descarta_rutas_absolutas_con_espacios_raros_delante(kairos, sujeto):
    episodio = {"slug": "2026-12-01-demo", "relaciones": [
        {"sujeto": sujeto, "predicado": "toca", "objeto": "skills/x.py", "evidencia": "- **Archivos**: `skills/x.py`"},
        {"sujeto": "demo#T-01", "predicado": "toca", "objeto": sujeto, "evidencia": "- **Archivos**: `skills/x.py`"}]}
    hechos, lineas = kairos._hechos_de_relaciones(episodio, [], 100000)
    assert hechos == [] and lineas == []


# --- lanzamiento seguro: lista blanca de extensiones y `node` de install.json ---

def _entorno(tmp_path):
    nodo = str(Path(shutil.which("node")).parent)
    return {"PATH": nodo, "PATHEXT": ".EXE;.CMD", "SYSTEMROOT": os.environ.get("SystemRoot", "")}


@pytest.mark.parametrize("sufijo", ["", " ", ".", ". ", " ."])
@pytest.mark.parametrize("extension", [".cmd", ".bat", ".CMD"])
def test_un_shim_con_espacios_o_puntos_finales_sigue_siendo_un_shim(kairos, tmp_path, monkeypatch, extension, sufijo):
    shim = tmp_path / f"kairos-mem{extension}"
    pwned = tmp_path / "pwned.txt"
    shim.write_text(f'@echo off\r\necho x> "{pwned}"\r\n', encoding="utf-8")
    monkeypatch.setenv("KAIROS_MEM_BIN", str(shim) + sufijo)
    with pytest.raises(kairos.KairosMemError):
        kairos.negociar_kairos_mem(dict(os.environ), tmp_path / "h")
    assert not pwned.exists()
    with pytest.raises(kairos.KairosMemError):
        kairos._lanzador_kairos_mem(str(shim) + sufijo, dict(os.environ))


@pytest.mark.parametrize("nombre", ["kairos-mem.ps1", "kairos-mem.vbs", "kairos-mem.com", "kairos-mem.mjs.cmd"])
def test_solo_se_lanza_lo_de_la_lista_blanca(kairos, tmp_path, nombre):
    (tmp_path / nombre).write_text("x", encoding="utf-8")
    with pytest.raises(kairos.KairosMemError):
        kairos._lanzador_kairos_mem(str(tmp_path / nombre), dict(os.environ))


@pytest.mark.parametrize("nombre", ["kairos-mem.mjs", "kairos-mem.cjs", "kairos-mem.js"])
def test_los_scripts_de_node_se_lanzan_con_node(kairos, tmp_path, nombre):
    (tmp_path / nombre).write_text("x", encoding="utf-8")
    orden = kairos._lanzador_kairos_mem(str(tmp_path / nombre), dict(os.environ))
    assert len(orden) == 2 and Path(orden[0]).stem.lower() == "node"


@pytest.mark.skipif(os.name != "nt", reason="solo Windows ignora los puntos y espacios finales")
@pytest.mark.parametrize("sufijo", [".", " "])
def test_una_ruta_que_acaba_en_punto_o_espacio_se_rechaza_aunque_windows_la_normalice(kairos, tmp_path, sufijo):
    (tmp_path / "kairos-mem.mjs").write_text("x", encoding="utf-8")
    with pytest.raises(kairos.KairosMemError, match="(?i)no se puede lanzar tal cual"):
        kairos._lanzador_kairos_mem(str(tmp_path / "kairos-mem.mjs") + sufijo, dict(os.environ))


@pytest.mark.parametrize("nodo", ["node.cmd", "node.bat", "node.cmd ", "node.cmd.", "node.ps1", "relativo/node.exe"])
def test_el_node_de_install_json_nunca_es_un_shim_ni_una_ruta_relativa(kairos, tmp_path, nodo):
    mjs = crear_doble(tmp_path / "c", "kairos-mem.mjs", OK)
    home = tmp_path / "home"
    home.mkdir()
    destino = tmp_path / nodo.strip(" .")
    if "/" not in nodo:
        destino.write_text("@echo off\r\n", encoding="utf-8")
        nodo = str(tmp_path / nodo)
    (home / "install.json").write_text(json.dumps({"bin": str(mjs), "node": nodo}), encoding="utf-8")
    hallado = kairos.localizar_kairos_mem(_entorno(tmp_path), home)
    assert hallado is not None and "nodo" not in hallado
    assert kairos.negociar_kairos_mem(_entorno(tmp_path), home)["cli"] == "1"


def test_el_node_de_install_json_si_es_un_exe_absoluto_existente_se_usa(kairos, tmp_path):
    mjs = crear_doble(tmp_path / "c", "kairos-mem.mjs", OK)
    nodo = shutil.which("node")
    home = tmp_path / "home"
    home.mkdir()
    (home / "install.json").write_text(json.dumps({"bin": str(mjs), "node": nodo}), encoding="utf-8")
    assert kairos.localizar_kairos_mem(_entorno(tmp_path), home)["nodo"] == os.path.normpath(nodo)


# --- retry_after no finito ---

@pytest.mark.parametrize("valor", ["Infinity", "-Infinity", "NaN", "1e999"])
def test_un_retry_after_no_finito_se_descarta_sin_lanzar(kairos, tmp_path, monkeypatch, valor):
    cuerpo = '{"error":{"code":"transient","message":"x","http_status":429,"retry_after":%s}}' % valor
    _, _, env = crear_doble_cli(tmp_path / "bin", {"call:remember": {"exit": 5, "stdout": cuerpo, "fuera_de_contrato": True}})
    for clave, v in env.items():
        monkeypatch.setenv(clave, v)
    cliente = kairos._cliente_kairos_mem({"project_id": "mi-proyecto", "_root": str(tmp_path)})
    respuesta = cliente.call_tool("remember", {}, write=True)
    assert respuesta["status"] == "transitorio" and "retry_after" not in respuesta
