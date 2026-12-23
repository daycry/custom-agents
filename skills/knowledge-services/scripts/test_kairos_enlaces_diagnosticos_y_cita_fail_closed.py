"""fix2 de T-32: se lanza la ruta original (no el destino del enlace), diagnósticos propios, y `toca` y la cita por lista blanca."""

import json
import os
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent / "fixtures"))
from kairos_mem_doble import crear_doble  # noqa: E402
from test_backends_init import binit  # noqa: E402
from test_episodic_relaciones import CARPETA, INICIATIVA, del_hito, hitos, modulos, raiz, triples  # noqa: E402,F401

OK = {"cli": "1", "memory": "1"}


@pytest.fixture
def kairos():
    return binit.cargar_adaptador("kairos")


def _entorno():
    return {"PATH": str(Path(shutil.which("node")).parent), "PATHEXT": ".EXE;.CMD", "SystemRoot": os.environ.get("SystemRoot", "")}


def _puede_enlazar(tmp_path):
    try:
        (tmp_path / "_a").write_text("x", encoding="utf-8")
        os.symlink(tmp_path / "_a", tmp_path / "_b")
        return True
    except (OSError, NotImplementedError):
        return False


# --- 1. Se lanza la ruta ORIGINAL cuando su nombre clasifica igual que el resuelto ---

LANZADOR_POR_NOMBRE = (
    '#!/bin/sh\ncase "${0##*/}" in\n'
    '  kairos-mem) echo \'{"contracts":{"cli":"1","memory":"1"},"version":"1.0.0"}\';;\n'
    '  *) echo "lanzador llamado por su nombre real: $0" >&2; exit 1;;\nesac\n')


@pytest.mark.skipif(os.name == "nt", reason="el lanzador de prueba es un script de sh")
def test_un_enlace_hacia_un_lanzador_que_mira_argv0_funciona_porque_se_lanza_la_ruta_original(kairos, tmp_path):
    destino = tmp_path / "shim" / "volta-shim"
    destino.parent.mkdir()
    destino.write_text(LANZADOR_POR_NOMBRE, encoding="utf-8")
    destino.chmod(0o755)
    enlace = tmp_path / "bin" / "kairos-mem"
    enlace.parent.mkdir()
    if not _puede_enlazar(tmp_path):
        pytest.skip("sin permiso para crear enlaces simbólicos")
    enlace.symlink_to(destino)
    estado = kairos.negociar_kairos_mem({"PATH": str(enlace.parent)}, tmp_path / "sin-hogar")
    assert estado["cli"] == "1" and estado["ruta"] == os.path.normpath(str(enlace))


def test_se_lanza_la_ruta_original_normalizada_y_no_la_del_enlace(kairos, tmp_path, monkeypatch):
    if not _puede_enlazar(tmp_path):
        pytest.skip("sin permiso para crear enlaces simbólicos")
    real = crear_doble(tmp_path / "real", "kairos-mem.mjs", OK)
    enlace = tmp_path / "bin" / "kairos-mem.mjs"
    enlace.parent.mkdir()
    enlace.symlink_to(real)
    lanzadas = []
    original = kairos._lanzar_con_plazo
    monkeypatch.setattr(kairos, "_lanzar_con_plazo", lambda orden, *a, **k: (lanzadas.append(orden), original(orden, *a, **k))[1])
    kairos.negociar_kairos_mem({**_entorno(), "KAIROS_MEM_BIN": str(enlace)}, tmp_path / "h")
    assert lanzadas[0][-3] == os.path.normpath(str(enlace)), lanzadas[0]


def test_un_enlace_cuyo_nombre_no_clasifica_como_el_destino_se_rechaza(kairos, tmp_path):
    if not _puede_enlazar(tmp_path):
        pytest.skip("sin permiso para crear enlaces simbólicos")
    shim = tmp_path / "real" / "kairos-mem.cmd"
    shim.parent.mkdir()
    shim.write_text("@echo off\r\n", encoding="utf-8")
    enlace = tmp_path / "bin" / "kairos-mem"          # sin extensión: «directo»; el destino es un shim
    enlace.parent.mkdir()
    enlace.symlink_to(shim)
    with pytest.raises(kairos.KairosMemError, match="(?i)no se puede lanzar tal cual"):
        kairos.negociar_kairos_mem({"KAIROS_MEM_BIN": str(enlace), "PATH": _entorno()["PATH"]}, tmp_path / "h")


def test_el_node_se_lanza_por_su_ruta_original_y_node_com_no_vale(kairos, tmp_path):
    carpeta = tmp_path / "bin"
    carpeta.mkdir()
    nodo = kairos._resolver_node(_entorno())
    assert nodo is not None and os.path.normpath(nodo) == nodo
    assert Path(nodo).parent == Path(shutil.which("node")).parent or os.path.samefile(nodo, shutil.which("node"))


# --- 4. Diagnósticos propios ---

def test_una_ruta_no_resoluble_da_su_propio_mensaje_y_no_el_del_shim(kairos, tmp_path, monkeypatch):
    if not _puede_enlazar(tmp_path):
        pytest.skip("sin permiso para crear enlaces simbólicos")
    roto = tmp_path / "kairos-mem.mjs"
    roto.symlink_to(tmp_path / "no-existe.mjs")
    monkeypatch.setenv("KAIROS_MEM_BIN", str(roto))
    with pytest.raises(kairos.KairosMemError) as error:
        kairos.negociar_kairos_mem(dict(os.environ), tmp_path / "h")
    assert "no resoluble" in str(error.value).lower() and "shim" not in str(error.value).lower()


def test_un_candidato_descartado_del_path_se_avisa_en_el_diagnostico_y_no_en_silencio(kairos, tmp_path):
    carpeta = tmp_path / "bin"
    carpeta.mkdir()
    (carpeta / "kairos-mem.cmd").write_text("@echo off\r\n", encoding="utf-8")   # shim sin .mjs resoluble
    env = {**_entorno(), "PATH": str(carpeta) + os.pathsep + _entorno()["PATH"], "PATHEXT": ".CMD;.EXE"}
    if os.name != "nt":
        (carpeta / "kairos-mem").symlink_to(carpeta / "no-existe") if _puede_enlazar(tmp_path) else None
    with pytest.raises(kairos.KairosMemError) as error:
        kairos.negociar_kairos_mem(env, tmp_path / "h")
    texto = str(error.value)
    assert "instala kairos-mem" in texto.lower() and "se descartó" in texto.lower()


def test_el_diagnostico_de_localizar_lista_los_candidatos_descartados(kairos, tmp_path):
    carpeta = tmp_path / "bin"
    carpeta.mkdir()
    (carpeta / "kairos-mem.cmd").write_text("@echo off\r\n", encoding="utf-8")
    diagnostico = []
    env = {"PATH": str(carpeta), "PATHEXT": ".CMD"}
    if os.name == "nt":
        assert kairos.localizar_kairos_mem(env, tmp_path / "h", diagnostico=diagnostico) is None
        assert diagnostico and "shim" in diagnostico[0].lower()


# --- 5. `toca`: lista blanca con letras Unicode, espacios, corchetes, paréntesis y `$` dentro de un segmento ---

def _ledger_con_archivos(raiz, linea):
    ledger = raiz / CARPETA / "tasks.md"
    ledger.write_text(ledger.read_text(encoding="utf-8").replace(
        "- **Archivos**: `skills/uno/uno.py`, `skills/dos/dos.py`", linea), encoding="utf-8")


@pytest.mark.parametrize("ruta", ["app/[slug]/page.tsx", "app/(auth)/x.tsx", "routes/$id.tsx", "docs/guía.md",
                                  "mi fichero.md", "docs/a+b,c@d-e.md", "src/日本語/x.py"])
def test_toca_admite_las_rutas_legitimas_del_repo(raiz, modulos, ruta):
    _ledger_con_archivos(raiz, f"- **Archivos**: `{ruta}`")
    hito = del_hito(hitos(raiz, modulos), origen="tarea", tarea="T-01")
    assert triples(hito, "toca") == [(f"{INICIATIVA}#T-01", "toca", ruta)]


@pytest.mark.parametrize("ruta", ["/home/p/x.py", "\\Users\\p\\x.py", "C:\\x.py", "C:x.py", "c:/x.py", "~/x.py", "~x.py",
                                  "../x.py", "a/../../x.py", "${HOME}/x.py", "%USERPROFILE%/x.py", "$HOME/x.py",
                                  "file:///x.py", "x;rm.py", "x|y.py", "x\"y.py", "x\x00.py", "x\ny.py"])
def test_toca_sigue_rechazando_lo_que_no_es_una_ruta_relativa_del_repo(raiz, modulos, ruta):
    _ledger_con_archivos(raiz, f"- **Archivos**: `skills/uno/uno.py`, `{ruta}`")
    hito = del_hito(hitos(raiz, modulos), origen="tarea", tarea="T-01")
    assert triples(hito, "toca") == [(f"{INICIATIVA}#T-01", "toca", "skills/uno/uno.py")]


# --- 6. La cita es fail-closed: una secuencia con forma de ruta que no sea una ruta del repo descarta la relación ---

@pytest.mark.parametrize("cita", [
    "ver C:\\Users\\Juan persona\\datos", "ver \\\\srv\\home\\persona\\x", "ver file:///home/persona/x", "ver /home/persona/x",
    "a,/home/persona/x", "ver ~/persona/x", "ver ~persona", "ver D:datos", "ver //srv/x", "ver $HOME/x", "ver %USERPROFILE%\\x",
    "ver \\Users\\persona\\x", "ver ../../etc/passwd", "ver docs/../../x"])
def test_una_cita_con_forma_de_ruta_que_no_es_del_repo_descarta_la_relacion_entera(modulos, cita, monkeypatch):
    rel = modulos["rel"]
    relaciones = [rel.relacion("a", "se_apoya_en", "b", f"linea {cita}"), rel.relacion("a", "se_apoya_en", "c", "linea limpia")]
    monkeypatch.setattr(rel, "_tarea", lambda *a, **k: relaciones)
    hito = {"slug": "2026-12-01-demo", "origen": "tarea", "tarea": "T-01"}
    salida = rel.relaciones_del_hito(hito, texto_ledger="", leer=None, memorias=[])
    assert [r["objeto"] for r in salida] == ["c"]


@pytest.mark.parametrize("cita", ["ver C:\\Users\\Juan persona\\datos", "ver /home/persona/x", "a,/home/persona/x", "ver ~persona"])
def test_un_toca_con_cita_insegura_conserva_la_relacion_con_una_evidencia_construida_desde_la_ruta_admitida(raiz, modulos, cita):
    _ledger_con_archivos(raiz, f"- **Archivos**: `skills/uno/uno.py` ({cita})")
    hito = del_hito(hitos(raiz, modulos), origen="tarea", tarea="T-01")
    assert triples(hito, "toca") == [(f"{INICIATIVA}#T-01", "toca", "skills/uno/uno.py")]
    assert "persona" not in json.dumps(hito["relaciones"]) and "Juan" not in json.dumps(hito["relaciones"])


def test_una_cita_con_rutas_del_repo_y_texto_normal_sobrevive(raiz, modulos):
    hito = del_hito(hitos(raiz, modulos), origen="tarea", tarea="T-01")
    assert triples(hito, "toca") and any("skills/uno/uno.py" in r["evidencia"] for r in hito["relaciones"])


def test_una_cita_con_una_barra_suelta_o_una_conjuncion_y_o_no_se_descarta(modulos):
    rel = modulos["rel"]
    for texto in ("revisado y/o aprobado", "uno / dos / tres", "ver `skills/uno/uno.py`, `docs/guía.md`"):
        assert rel.evidencia_segura(texto) is True, texto


@pytest.mark.parametrize("texto", ["C:\\Users\\Juan persona\\datos", "/home/persona/x", "~/x", "file:///x", "//srv/x",
                                   "a,/home/persona/x", "\\\\srv\\home\\x", "D:datos"])
def test_el_generador_neutro_marca_como_insegura_cualquier_ruta_que_no_sea_del_repo(modulos, texto):
    assert modulos["rel"].evidencia_segura(f"ver {texto}") is False


def test_el_adaptador_aplica_la_misma_comprobacion_de_la_cita(kairos):
    malas = ["ver C:\\Users\\Juan persona\\datos", "ver /home/persona/x", "ver ~/x", "ver file:///x", "ver //srv/x",
             "a,/home/persona/x", "ver \\\\srv\\home\\x", "ver D:datos", "ver ../../x"]
    buenas = ["- **Archivos**: `skills/uno/uno.py`", "revisado y/o aprobado", "uno / dos"]
    for cita in malas + buenas:
        episodio = {"slug": "2026-12-01-demo", "relaciones": [
            {"sujeto": "demo#T-01", "predicado": "toca", "objeto": "skills/x.py", "evidencia": cita}]}
        hechos, _ = kairos._hechos_de_relaciones(episodio, [], 100000)
        assert bool(hechos) is (cita in buenas), cita
