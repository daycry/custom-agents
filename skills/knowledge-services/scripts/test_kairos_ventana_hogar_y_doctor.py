"""fix3 de T-32: la cita se valida entera antes de recortar, los diagnósticos no llevan el hogar, `..` se rechaza y `/doctor` abrevia el hogar."""

import importlib.util
import json
import os
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent / "fixtures"))
from kairos_mem_doble import crear_doble  # noqa: E402
from test_backends_init import binit  # noqa: E402
from test_episodic_relaciones import CARPETA, del_hito, hitos, modulos, raiz  # noqa: E402,F401

RAIZ = Path(__file__).resolve().parents[3]
OK = {"cli": "1", "memory": "1"}
ORIG = "- **Archivos**: `skills/uno/uno.py`, `skills/dos/dos.py`"


@pytest.fixture
def kairos():
    return binit.cargar_adaptador("kairos")


def _entorno():
    return {"PATH": str(Path(shutil.which("node")).parent), "PATHEXT": ".EXE;.CMD", "SystemRoot": os.environ.get("SystemRoot", "")}


def _hojas(valor):
    """Todas las cadenas del valor ya decodificado (así no importa cómo escape el JSON las barras)."""
    if isinstance(valor, str):
        yield valor
    elif isinstance(valor, dict):
        for k, v in valor.items():
            yield from _hojas(k)
            yield from _hojas(v)
    elif isinstance(valor, (list, tuple)):
        for v in valor:
            yield from _hojas(v)


# --- 1. La línea se valida ENTERA antes de recortar: nunca se recorta una línea insegura ---

def _linea_larga(ajena, secreto):
    """Una línea de Archivos de más de 300 caracteres con una ruta ajena antes del corte de la ventana."""
    prefijo = "- **Archivos**: `" + ajena + "`, "
    corte = len("- **Archivos**: `") + ajena.index(secreto) - 8             # el corte cae dentro de la ruta ajena
    relleno = "`" + "x" * (corte + 100 - len(prefijo) - 4) + ".md`, "
    return prefijo + relleno + "`skills/uno/uno.py`, " + "`skills/r" + "z" * 300 + ".md`"


@pytest.mark.parametrize("ajena", ["/home/xxpersona/otros/notas.md", "C:/Users/xxpersona/otros/notas.md",
                                   "D:\\Users\\xxpersona\\o\\n.md"])
def test_una_linea_de_archivos_larga_con_una_ruta_ajena_antes_del_corte_no_llega_ni_recortada(raiz, modulos, kairos, ajena):
    ledger = raiz / CARPETA / "tasks.md"
    ledger.write_text(ledger.read_text(encoding="utf-8").replace(ORIG, _linea_larga(ajena, "persona")), encoding="utf-8")
    hito = del_hito(hitos(raiz, modulos), origen="tarea", tarea="T-01")
    assert "persona" not in json.dumps(hito["relaciones"])
    assert any(r["predicado"] == "toca" and r["objeto"] == "skills/uno/uno.py" for r in hito["relaciones"])
    _, lineas = kairos._hechos_de_relaciones({"slug": "2026-12-01-demo", "relaciones": hito["relaciones"]}, [], 100000)
    assert "persona" not in json.dumps(lineas, ensure_ascii=False)


def test_ventana_devuelve_none_para_una_linea_insegura_y_recorta_una_segura(modulos):
    rel = modulos["rel"]
    insegura = "x" * 250 + " /home/xxpersona/otros/notas.md " + "y" * 200
    assert rel._ventana(insegura, "notas") is None
    segura = "- **Archivos**: `skills/uno/uno.py` " + "x" * 400
    recortada = rel._ventana(segura, "uno.py")
    assert recortada is not None and len(recortada) <= rel.MAX_EVIDENCIA


# --- 2. Diagnósticos sin el hogar: origen nombrado y `~` ---

def _hogar_con_candidato_no_utilizable(tmp_path):
    """Un candidato del PATH que existe pero no sirve, en cada plataforma: en Windows un shim sin `.mjs` resoluble; en
    POSIX, donde solo se busca `kairos-mem`, un enlace roto."""
    hogar = tmp_path / "hogar-usuario-ficticio"
    npm = hogar / "AppData" / "Roaming" / "npm"
    npm.mkdir(parents=True)
    if os.name == "nt":
        (npm / "kairos-mem.cmd").write_text("@echo off\r\n", encoding="utf-8")
    else:
        try:
            (npm / "kairos-mem").symlink_to(npm / "no-existe")
        except OSError:
            pytest.skip("sin permiso para crear enlaces simbólicos")
    return hogar, npm


def test_el_diagnostico_de_un_candidato_descartado_nombra_el_origen_y_abrevia_el_hogar(kairos, tmp_path, monkeypatch):
    hogar, npm = _hogar_con_candidato_no_utilizable(tmp_path)
    monkeypatch.delenv("KAIROS_MEM_BIN", raising=False)
    for variable in ("USERPROFILE", "HOME"):
        monkeypatch.setenv(variable, str(hogar))
    env = {**_entorno(), "PATH": str(npm) + os.pathsep + _entorno()["PATH"], "PATHEXT": ".CMD;.EXE"}
    diagnostico = []
    assert kairos.localizar_kairos_mem(env, tmp_path / "sin-install", diagnostico=diagnostico) is None
    texto = " ".join(diagnostico)
    assert diagnostico and "PATH" in texto and str(hogar) not in texto and "~" in texto
    salud = kairos.health({"project_id": "mi-proyecto", "_root": str(tmp_path)})
    assert all(str(hogar) not in hoja for hoja in _hojas(salud))


def test_el_error_de_negociar_y_el_de_kairos_mem_bin_tampoco_llevan_el_hogar(kairos, tmp_path, monkeypatch):
    hogar = tmp_path / "hogar-usuario-ficticio"
    hogar.mkdir()
    for variable in ("USERPROFILE", "HOME"):
        monkeypatch.setenv(variable, str(hogar))
    inexistente = hogar / "no-existe" / "kairos-mem.mjs"
    with pytest.raises(kairos.KairosMemError) as error:
        kairos.negociar_kairos_mem({**_entorno(), "KAIROS_MEM_BIN": str(inexistente)}, tmp_path / "h")
    assert str(hogar) not in str(error.value) and "KAIROS_MEM_BIN" in str(error.value)
    (hogar / "kairos-mem.txt").write_text("x", encoding="utf-8")
    with pytest.raises(kairos.KairosMemError) as error:
        kairos.negociar_kairos_mem({**_entorno(), "KAIROS_MEM_BIN": str(hogar / "kairos-mem.txt")}, tmp_path / "h")
    assert str(hogar) not in str(error.value)


# --- 3. CWE-59: se rechazan los componentes `..` de la ruta ORIGINAL antes de normalizar ---

def test_una_ruta_original_con_componentes_dotdot_se_rechaza_antes_de_normalizar(kairos, tmp_path):
    (tmp_path / "a").mkdir()
    mjs = crear_doble(tmp_path / "b", "kairos-mem.mjs", OK)
    rodeo = str(tmp_path / "a" / ".." / "b" / "kairos-mem.mjs")
    assert os.path.samefile(rodeo, mjs)
    with pytest.raises(kairos.KairosMemError, match=r"(?i)\.\."):
        kairos._lanzador_kairos_mem(rodeo, _entorno())
    with pytest.raises(kairos.KairosMemError, match=r"(?i)\.\."):
        kairos.negociar_kairos_mem({**_entorno(), "KAIROS_MEM_BIN": rodeo}, tmp_path / "h")


# --- 6. `/doctor` abrevia el hogar y el linter no avisa ---

def _doctor():
    spec = importlib.util.spec_from_file_location("doctor_t32_fix3", RAIZ / "agent-kits/shared/doctor.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _informe_con_hogar(hogar):
    base = f"{hogar}/.claude"
    fila = {"estado": "aviso", "que": f"a {base}", "detalle": f"en {base} y {hogar.replace('/', os.sep)}{os.sep}.codex",
            "arreglo": f"abre {base}/settings.json"}
    return {"proyecto": f"{hogar}/proyecto", "plugin_root": f"{base}/plugins/x", "exit": 0,
            "resumen": {"ok": 0, "aviso": 1, "error": 0, "info": 0},
            "acciones_prioritarias": {"total": 1, "limite": 5, "acciones": [dict(fila, bloque="B", linea=1)]},
            "bloques": [{"clave": "x", "titulo": f"Bloque en {hogar}", "lineas": [fila]}]}


def test_doctor_anonimiza_todo_el_informe_en_una_sola_frontera_sin_dejar_campos_fuera(tmp_path):
    doctor = _doctor()
    hogar = (tmp_path / "hogar-usuario-ficticio").as_posix()
    salida = doctor.abreviar_hogar(_informe_con_hogar(hogar), [hogar])
    assert [h for h in _hojas(salida) if "hogar-usuario-ficticio" in h] == []
    acciones = salida["acciones_prioritarias"]["acciones"][0]
    assert all("~" in acciones[c] for c in ("que", "detalle", "arreglo"))
    assert "~" in salida["proyecto"] and "~" in salida["plugin_root"]
    assert salida["exit"] == 0 and salida["acciones_prioritarias"]["total"] == 1
    assert "hogar-usuario-ficticio" not in doctor.render_md(salida)


@pytest.mark.parametrize("hogar_configurado", ["{h}", "{h}/", "{h}\\"])
def test_el_hogar_se_sustituye_solo_si_va_seguido_de_separador_o_del_fin_y_se_normaliza_la_barra_final(tmp_path, hogar_configurado):
    doctor = _doctor()
    hogar = (tmp_path / "ana").as_posix()
    vecino = (tmp_path / "anabel").as_posix()
    informe = {"bloques": [{"lineas": [{"que": "q", "arreglo": "", "detalle": f"{hogar}/x {hogar} {vecino}/y {hogar}"}]}]}
    detalle = doctor.abreviar_hogar(informe, [hogar_configurado.format(h=hogar)])["bloques"][0]["lineas"][0]["detalle"]
    assert detalle == f"~/x ~ {vecino}/y ~"


@pytest.mark.skipif(os.name != "nt", reason="los nombres cortos 8.3 son de Windows")
def test_la_forma_corta_8_3_del_hogar_tambien_se_sustituye_en_el_doctor_y_en_el_adaptador(tmp_path, monkeypatch, kairos):
    import ctypes
    largo = tmp_path / "hogar-usuario-con-nombre-largo"
    largo.mkdir()
    buffer = ctypes.create_unicode_buffer(500)
    ctypes.windll.kernel32.GetShortPathNameW(str(largo), buffer, 500)
    corto = buffer.value
    if not corto or corto.lower() == str(largo).lower():
        pytest.skip("este volumen no genera nombres cortos")
    doctor = _doctor()
    informe = {"bloques": [{"lineas": [{"que": "q", "arreglo": "", "detalle": f"en {corto}\\.claude y {largo}\\.codex"}]}]}
    detalle = doctor.abreviar_hogar(informe, [str(largo)])["bloques"][0]["lineas"][0]["detalle"]
    assert corto.lower() not in detalle.lower() and str(largo).lower() not in detalle.lower()
    for variable in ("USERPROFILE", "HOME"):
        monkeypatch.setenv(variable, str(largo))
    texto = kairos._abreviar_hogar(f"causa en {corto}\\x y {largo}\\y")
    assert corto.lower() not in texto.lower() and str(largo).lower() not in texto.lower() and "~" in texto


def test_el_adaptador_abrevia_con_la_misma_regla_de_separador_y_barra_final(tmp_path, monkeypatch, kairos):
    hogar = (tmp_path / "ana").as_posix()
    vecino = (tmp_path / "anabel").as_posix()
    monkeypatch.setenv("USERPROFILE", hogar + "/")
    monkeypatch.setenv("HOME", hogar + "/")
    assert kairos._abreviar_hogar(f"{hogar}/x {vecino}/y {hogar}") == f"~/x {vecino}/y ~"


def test_doctor_abrevia_el_hogar_en_las_filas_del_informe(tmp_path):
    doctor = _doctor()
    hogar = str(tmp_path / "hogar-usuario-ficticio")
    informe = {"proyecto": "/p", "exit": 0, "bloques": [{"clave": "x", "lineas": [
        {"estado": "ok", "que": "a", "detalle": f"en {hogar}/.claude y {hogar.replace(os.sep, '/')}/.codex", "arreglo": ""}]}]}
    salida = doctor.abreviar_hogar(informe, [hogar])
    assert [h for h in _hojas(salida) if "hogar-usuario-ficticio" in h] == []
    assert any("~" in h and ".claude" in h for h in _hojas(salida))
    assert salida["exit"] == 0 and salida["proyecto"] == "/p"


def test_episodic_relations_es_una_biblioteca_solo_ascii_que_no_toca_los_streams():
    datos = (Path(__file__).resolve().parent / "episodic_relations.py").read_bytes()
    assert datos.isascii(), "un fichero con no ASCII que imprime tendría que declarar su modo de arranque"
    assert b"reconfigure(" not in datos


def _doctor_cli(tmp_path, *opciones):
    import subprocess
    hogar = tmp_path / "hogar-usuario-ficticio"
    proyecto = hogar / "proyecto"
    proyecto.mkdir(parents=True)
    entorno = {n: os.environ[n] for n in ("PATH", "SystemRoot", "WINDIR", "ComSpec", "PATHEXT", "TEMP", "TMP") if n in os.environ}
    entorno.update(PYTHONIOENCODING="utf-8", HOME=str(hogar), USERPROFILE=str(hogar), CODEX_HOME=str(hogar / ".codex"))
    ejecucion = subprocess.run([sys.executable, str(RAIZ / "agent-kits/shared/doctor.py"), "--root", str(proyecto), *opciones],
                               env=entorno, stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", errors="replace",
                               timeout=300)
    return hogar, ejecucion.stdout


def test_el_doctor_no_muestra_el_hogar_ni_en_json_ni_en_markdown_ni_en_las_acciones(tmp_path):
    hogar, salida_json = _doctor_cli(tmp_path / "a", "--json")
    informe = json.loads(salida_json)
    assert informe["acciones_prioritarias"] is not None
    assert [h for h in _hojas(informe) if str(hogar).lower() in h.lower().replace("/", os.sep)] == []
    assert "~" in informe["proyecto"]
    hogar, markdown = _doctor_cli(tmp_path / "b")
    assert str(hogar).lower() not in markdown.lower().replace("/", os.sep) and "## Acciones prioritarias" in markdown
