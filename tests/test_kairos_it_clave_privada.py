"""El directorio de claves del arnés se protege con ACL sin esperar a PowerShell."""

import importlib.util
import os
import subprocess
from pathlib import Path

import pytest

ARNES = Path(__file__).resolve().parent / "integration" / "kairos-it.py"

pytestmark = pytest.mark.skipif(os.name != "nt", reason="la ACL de Windows solo existe en Windows")


@pytest.fixture
def arnes():
    spec = importlib.util.spec_from_file_location("kairos_it_clave_privada", ARNES)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_el_directorio_de_claves_se_protege_sin_lanzar_powershell(arnes, tmp_path, monkeypatch):
    lanzados = []
    real = subprocess.run

    def espia(orden, *args, **kwargs):
        lanzados.append(str(orden[0]).lower())
        return real(orden, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", espia)
    arnes.private_key_dir(tmp_path / "claves")

    assert lanzados and not any("powershell" in orden for orden in lanzados), lanzados


def test_el_directorio_de_claves_y_sus_ficheros_solo_admiten_al_usuario_actual(arnes, tmp_path):
    carpeta = tmp_path / "claves"
    arnes.private_key_dir(carpeta)
    fichero = carpeta / "read.key"
    fichero.write_bytes(b"fixture-only")

    for ruta in (carpeta, fichero):
        salida = subprocess.run(["icacls", str(ruta)], capture_output=True, text=True, encoding="cp850").stdout
        assert salida.count(":(") == 1, salida


def test_un_fallo_al_proteger_el_directorio_no_deja_las_claves_accesibles(arnes, tmp_path, monkeypatch):
    def falla(*args, **kwargs):
        raise subprocess.CalledProcessError(5, "icacls")

    monkeypatch.setattr(subprocess, "run", falla)
    with pytest.raises(subprocess.CalledProcessError):
        arnes.private_key_dir(tmp_path / "claves")


def test_un_usuario_o_dominio_con_caracteres_oem_no_rompe_la_identificacion_del_usuario(arnes, tmp_path, monkeypatch):
    import locale

    # `whoami` escribe en la página OEM (cp850): 0x81 es «ü» ahí y no existe en cp1252.
    salida = b'"DOMINIO\\usu\x81rio","S-1-5-21-1-2-3-1001"\r\n'
    ordenes = []

    def falso(orden, *args, **kwargs):
        ordenes.append(list(orden))
        if orden[0] != "whoami":
            return subprocess.CompletedProcess(orden, 0, b"", b"")
        if kwargs.get("text") or kwargs.get("encoding"):
            codificacion = kwargs.get("encoding") or locale.getpreferredencoding(False)
            return subprocess.CompletedProcess(orden, 0, salida.decode(codificacion, kwargs.get("errors", "strict")), "")
        return subprocess.CompletedProcess(orden, 0, salida, b"")

    monkeypatch.setattr(subprocess, "run", falso)
    arnes.private_key_dir(tmp_path / "claves")

    assert any(orden[0] == "icacls" and "*S-1-5-21-1-2-3-1001:(OI)(CI)F" in orden for orden in ordenes), ordenes
