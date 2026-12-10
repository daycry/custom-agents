import builtins
import csv
import io
import os
import subprocess
from pathlib import Path

import pytest

from test_backend_config import invocar, sin_red
from test_backends_init import binit


CLAVE_FICTICIA = "fixture-clave-solo-para-pruebas"


def _icacls(ruta, *args):
    subprocess.run(["icacls", str(ruta), *args], stdin=subprocess.DEVNULL,
                   capture_output=True, check=True, timeout=10)


@pytest.fixture(scope="module")
def sid_usuario():
    if os.name != "nt":
        return None
    resultado = subprocess.run(["whoami", "/user", "/fo", "csv", "/nh"], stdin=subprocess.DEVNULL,
                               capture_output=True, check=True, timeout=10)
    return next(csv.reader([resultado.stdout.decode(errors="replace").strip()]))[1]


@pytest.fixture
def config(tmp_path, sid_usuario):
    raiz = tmp_path / "proyecto"
    raiz.mkdir()
    cfg = {"base_url": "http://127.0.0.1:8051", "project_id": "proyecto-prueba",
           "journal": False, "hitos": False}
    for permiso in ("read", "write"):
        clave = tmp_path / f"{permiso}.key"
        clave.touch(mode=0o600)
        clave.write_text(CLAVE_FICTICIA, encoding="ascii")
        if sid_usuario is not None:
            _icacls(clave, "/inheritance:r", "/grant:r", f"*{sid_usuario}:(F)")
        cfg[f"{permiso}_key_file"] = str(clave)
    return raiz, cfg


def _validar(raiz, cfg, monkeypatch, capsys, sin_red):
    codigo, salida, error = invocar(monkeypatch, capsys, "kairos", "--validar", "-",
                                   "--root", raiz, cfg=cfg)
    diagnostico = salida + error
    assert not sin_red
    assert CLAVE_FICTICIA not in diagnostico
    assert not (raiz / ".claude" / "knowledge-services" / "taxonomy.json").exists()
    return codigo, diagnostico


def test_adaptador_declara_las_funciones_opcionales_de_configuracion():
    adaptador = binit.cargar_adaptador("kairos")
    faltan = [nombre for nombre in ("campos_config", "validar_config")
              if not callable(getattr(adaptador, nombre, None))]
    assert not faltan, f"Faltan funciones del contrato de configuración: {faltan}"


def test_campos_de_configuracion_del_adaptador(monkeypatch, capsys, sin_red):
    codigo, salida, error = invocar(monkeypatch, capsys, "kairos", "--campos")
    assert codigo == 0, salida + error
    for campo in ("base_url", "allow_remote", "project_id", "read_key_file", "write_key_file",
                  "journal", "hitos"):
        assert f'"{campo}"' in salida
    assert not sin_red


@pytest.mark.parametrize("cambio,campos", [
    pytest.param({"project_id": "Proyecto inválido"}, ("project_id",), id="project-id"),
    pytest.param({"base_url": "https://8.8.8.8", "allow_remote": False},
                 ("base_url", "allow_remote"), id="host-publico-sin-opt-in"),
    pytest.param({"base_url": "http://8.8.8.8", "allow_remote": True},
                 ("base_url",), id="host-remoto-http"),
])
def test_ca02_rechaza_proyecto_o_url(config, monkeypatch, capsys, sin_red, cambio, campos):
    raiz, cfg = config
    codigo, diagnostico = _validar(raiz, {**cfg, **cambio}, monkeypatch, capsys, sin_red)
    assert codigo == 1, diagnostico
    assert any(campo in diagnostico for campo in campos), diagnostico


@pytest.mark.parametrize("campo,caso", [
    ("read_key_file", "interior"),
    ("write_key_file", "traversal"),
    ("read_key_file", "enlace"),
    ("write_key_file", "inexistente"),
])
def test_rechaza_rutas_de_clave(config, tmp_path, monkeypatch, capsys, sin_red, campo, caso):
    raiz, cfg = config
    if caso in ("interior", "enlace"):
        interior = raiz / "interior.key"
        interior.touch(mode=0o600)
        ruta = interior
        if caso == "enlace":
            ruta = tmp_path / "enlace.key"
            try:
                ruta.symlink_to(interior)
            except OSError as error:
                if os.name != "nt" or getattr(error, "winerror", None) != 1314:
                    raise
                # Sin el privilegio de symlink, una junction cruza el mismo límite de rutas.
                import _winapi

                enlace = tmp_path / "enlace"
                _winapi.CreateJunction(str(raiz), str(enlace))
                ruta = enlace / interior.name
            assert ruta.resolve(strict=True) == interior.resolve(strict=True)
    elif caso == "traversal":
        ruta = raiz / ".." / Path(cfg[campo]).name
    else:
        ruta = tmp_path / "inexistente.key"

    codigo, diagnostico = _validar(raiz, {**cfg, campo: str(ruta)}, monkeypatch, capsys, sin_red)
    assert codigo == 1, diagnostico
    assert campo in diagnostico, diagnostico


def test_config_valida_sin_leer_las_claves(config, monkeypatch, capsys, sin_red):
    raiz, cfg = config
    claves = {Path(cfg[campo]).resolve() for campo in ("read_key_file", "write_key_file")}
    intentos = []

    def vigilar(abrir):
        def protegida(ruta, *args, **kwargs):
            if isinstance(ruta, (str, bytes, os.PathLike)) and Path(os.fsdecode(ruta)).resolve() in claves:
                intentos.append(True)
                raise AssertionError("la validación abrió el fichero de clave")
            return abrir(ruta, *args, **kwargs)
        return protegida

    for modulo in (builtins, io, os):
        monkeypatch.setattr(modulo, "open", vigilar(modulo.open))

    codigo, diagnostico = _validar(raiz, cfg, monkeypatch, capsys, sin_red)
    assert codigo == 0, diagnostico
    assert not intentos


@pytest.mark.skipif(os.name != "nt", reason="las ACL de Windows se comprueban con icacls en Windows")
@pytest.mark.parametrize("sid", [
    pytest.param("S-1-1-0", id="Everyone"),
    pytest.param("S-1-5-32-545", id="Users"),
    pytest.param("S-1-5-11", id="Authenticated-Users"),
])
def test_acl_windows_con_lectura_para_otros(config, monkeypatch, capsys, sin_red, sid):
    raiz, cfg = config
    campo = "read_key_file"
    _icacls(Path(cfg[campo]), "/grant:r", f"*{sid}:(R)")

    codigo, diagnostico = _validar(raiz, cfg, monkeypatch, capsys, sin_red)
    assert campo in diagnostico, (codigo, diagnostico)
    aviso = any(palabra in diagnostico.casefold() for palabra in ("aviso", "advertencia", "warning"))
    assert codigo == 1 or (codigo == 0 and aviso), diagnostico


@pytest.mark.skipif(os.name != "posix", reason="los permisos de modo se comprueban en POSIX")
def test_modo_posix_con_lectura_para_otros(config, monkeypatch, capsys, sin_red):
    raiz, cfg = config
    campo = "read_key_file"
    Path(cfg[campo]).chmod(0o644)

    codigo, diagnostico = _validar(raiz, cfg, monkeypatch, capsys, sin_red)
    assert codigo == 1, diagnostico
    assert campo in diagnostico, diagnostico
