"""El journal es un fichero versionado que además se envía a la memoria: los correos y las rutas personales se quitan antes de escribirlo.

La consola entrega al agente el texto tal como lo escribió la persona; aquí se comprueba lo que queda después en disco.
"""
import importlib.util
import json
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent
PERSONAL = ("casa-inventada", "personainventada", "ana@h.example.com")


def modulo(nombre, fichero):
    spec = importlib.util.spec_from_file_location(nombre, AQUI / fichero)
    cargado = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cargado)
    return cargado


captura = modulo("journal_prompt_personal", "journal-prompt.py")
journal = modulo("journal_personal", "journal.py")


@pytest.fixture
def proyecto(tmp_path, monkeypatch):
    casa = tmp_path / "casa-inventada"
    raiz = casa / "proyecto"
    (raiz / "docs/roadmap").mkdir(parents=True)
    (raiz / ".claude").mkdir()
    (raiz / ".claude/dev.json").write_text("{}", encoding="utf-8")
    for variable in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(variable, str(casa))
    for variable in ("USER", "USERNAME", "LOGNAME"):
        monkeypatch.setenv(variable, "personainventada")
    return raiz


def frase(raiz):
    return f"Decidimos copiar {raiz.parent / 'copia'} a ana@h.example.com con la cuenta personainventada"


def en_disco(raiz):
    return "\n".join(f.read_text(encoding="utf-8", errors="replace") for f in raiz.rglob("*") if f.is_file())


def escribir(raiz, **mas):
    return journal.escribir_sesion(str(raiz), "sesion-1", "manual", fuente="cli", ia="off", **mas)


def test_un_turno_deja_su_decision_sin_correos_ni_rutas_personales(proyecto):
    turno = frase(proyecto) + ".\nQueda pendiente avisar a ana@h.example.com."
    assert captura.capture(str(proyecto), {"session_id": "sesion-1", "prompt": turno})
    assert not [dato for dato in PERSONAL if dato in en_disco(proyecto)]
    ruta, _ = escribir(proyecto)
    texto = Path(ruta).read_text(encoding="utf-8")
    assert "Decidimos copiar" in texto and "<correo>" in texto and "~" in texto and "Queda pendiente" in texto
    assert not [dato for dato in PERSONAL if dato in en_disco(proyecto)]


def test_un_correo_que_cruza_el_corte_del_turno_no_deja_su_mitad(proyecto):
    for relleno in range(captura.CAPTURA_MAX_CHARS - 40, captura.CAPTURA_MAX_CHARS + 4, 3):
        texto = captura._texto_capturable("x" * relleno + " ana@h.example.com " + "y" * 200, str(proyecto))
        assert "ana@" not in texto


def test_lo_que_se_aporta_a_mano_tambien_se_anonimiza(proyecto, tmp_path):
    dato = frase(proyecto)
    aporte = tmp_path / "aporte.json"
    aporte.write_text(json.dumps({"resumen": dato, "decisiones": [dato], "pendientes": [dato], "objetivo": dato, "siguientes_pasos": [dato]}),
                      encoding="utf-8")
    ruta, _ = escribir(proyecto, enrich=str(aporte))
    texto = Path(ruta).read_text(encoding="utf-8")
    assert texto.count("Decidimos copiar") >= 5 and not [d for d in PERSONAL if d in texto]


def test_el_estado_de_una_version_anterior_se_anonimiza_al_escribir_la_entrada(proyecto):
    registro = captura.registro_de_turno("Decidimos avisar a ana@h.example.com")
    registro["decisiones"] = [frase(proyecto)]
    Path(captura.log_path(str(proyecto), "sesion-1")).write_text(json.dumps(registro) + "\n", encoding="utf-8")
    ruta, _ = escribir(proyecto)
    texto = Path(ruta).read_text(encoding="utf-8")
    assert "Decidimos copiar" in texto and not [d for d in PERSONAL if d in texto]


def test_lo_que_lee_el_resumen_por_ia_ya_va_anonimizado(proyecto):
    registro = captura.registro_de_turno("x")
    registro["decisiones"] = [frase(proyecto)]
    Path(captura.log_path(str(proyecto), "sesion-1")).write_text(json.dumps(registro) + "\n", encoding="utf-8")
    visto = []

    def lanzar(orden, **mas):
        visto.append(json.dumps(orden) + mas["input"])
        raise OSError
    journal.escribir_sesion(str(proyecto), "sesion-1", "manual", fuente="cli", ia="on", runner=lanzar, which=lambda _: "claude",
                            environ={"ANTHROPIC_API_KEY": "inventada"})
    assert visto and "Decidimos copiar" in visto[0] and not [d for d in PERSONAL if d in visto[0]]


def test_las_entradas_ya_escritas_de_otras_sesiones_no_se_tocan(proyecto):
    ruta, _ = escribir(proyecto)
    previa = Path(ruta)
    antigua = previa.with_name("2026-01-01-antigua.md")
    antigua.write_text(previa.read_text(encoding="utf-8").replace("sesion-1", "sesion-0") + "\nana@h.example.com\n", encoding="utf-8")
    antes = antigua.read_bytes()
    captura.capture(str(proyecto), {"session_id": "sesion-1", "prompt": frase(proyecto)})
    escribir(proyecto)
    assert antigua.read_bytes() == antes
