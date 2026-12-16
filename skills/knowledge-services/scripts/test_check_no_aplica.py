"""`knowledge-sync --check`: una capacidad opcional desactivada cuenta como «no aplica» y no hace fallar la comprobación."""

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from fixtures.servidor_kairos_cooperante import servidor_cooperante

RAIZ = Path(__file__).resolve().parents[3]
SYNC = RAIZ / "skills/knowledge-services/scripts/knowledge-sync.py"
CLAVE = "fixture-only-no-aplica-clave"
PROYECTO = "proyecto-no-aplica"


def cargar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


@pytest.fixture(scope="module")
def arnes():
    return cargar(RAIZ / "tests/integration/kairos-it.py", "kairos_it_no_aplica")


def preparar(arnes, tmp_path, servidor, *, episodica=False):
    raiz = tmp_path / "proyecto"
    arnes.prepare_project(raiz, tmp_path / "claves", f"http://127.0.0.1:{servidor.port}", PROYECTO,
                          (CLAVE, CLAVE), "na", "episodica" if episodica else "lectura")
    return raiz


def comprobar(raiz, *opciones):
    entorno = {n: os.environ[n] for n in ("PATH", "SystemRoot", "WINDIR", "ComSpec", "PATHEXT", "TEMP", "TMP")
               if n in os.environ}
    entorno["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run([sys.executable, str(SYNC), "--root", str(raiz), "--backend", "integracion", "--check", *opciones],
                          env=entorno, stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", timeout=60)


def filas(resultado):
    return {fila["nombre"]: fila for fila in json.loads(resultado.stdout)["health"]["capacidades"]}


def test_con_la_captura_desactivada_y_el_resto_sano_la_cuenta_como_no_aplica_y_sale_con_0(arnes, tmp_path):
    with servidor_cooperante(credencial=CLAVE, proyecto=PROYECTO) as servidor:
        resultado = comprobar(preparar(arnes, tmp_path, servidor), "--json")

    assert filas(resultado)["captura"]["estado"] == "no_aplica", resultado.stdout
    assert json.loads(resultado.stdout)["health"]["estado"] == "sano"
    assert resultado.returncode == 0, resultado.stdout


def test_la_salida_de_texto_dice_cuantas_no_aplican(arnes, tmp_path):
    with servidor_cooperante(credencial=CLAVE, proyecto=PROYECTO) as servidor:
        resultado = comprobar(preparar(arnes, tmp_path, servidor))

    assert "no aplica" in resultado.stdout and resultado.returncode == 0, resultado.stdout


def test_una_capacidad_rota_con_otra_desactivada_sale_con_1_y_nombra_la_que_falla(arnes, tmp_path):
    with servidor_cooperante(credencial=CLAVE, proyecto=PROYECTO, fallos={"capture_policy": {"error": "caido"}}) as s:
        resultado = comprobar(preparar(arnes, tmp_path, s))

    assert resultado.returncode == 1
    assert "falla" in resultado.stdout and "lectura" in resultado.stdout
    assert "captura" not in resultado.stdout.split("falla", 1)[1]


def test_con_el_journal_activado_la_captura_si_se_comprueba(arnes, tmp_path):
    with servidor_cooperante(credencial=CLAVE, proyecto=PROYECTO) as servidor:
        resultado = comprobar(preparar(arnes, tmp_path, servidor, episodica=True), "--json")

    assert filas(resultado)["captura"]["estado"] == "sano", resultado.stdout


def test_el_doctor_muestra_una_capacidad_no_aplica_como_informacion_y_no_como_aviso():
    doctor = cargar(RAIZ / "agent-kits/shared/doctor.py", "doctor_no_aplica")

    lineas = doctor._lineas_capacidades_backend("integracion", [
        {"nombre": "lectura", "estado": "sano", "detalle": "ok", "remedio": None},
        {"nombre": "captura", "estado": "no_aplica", "detalle": "desactivada", "remedio": None}])

    assert lineas[-1]["estado"] == doctor.INFO
    assert all("desconocido" not in str(linea) for linea in lineas)
