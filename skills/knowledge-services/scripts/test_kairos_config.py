import builtins
import csv
import ctypes
import io
import os
import shutil
import struct
import subprocess
import sys
import tempfile
from ctypes import wintypes
from functools import lru_cache
from pathlib import Path
from time import monotonic
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from test_backend_config import invocar, sin_red
from test_backends_init import binit


CLAVE_FICTICIA = "fixture-clave-solo-para-pruebas"


def _icacls(ruta, *args):
    subprocess.run(["icacls", str(ruta), *args], stdin=subprocess.DEVNULL,
                   capture_output=True, check=True, timeout=10)


@lru_cache(maxsize=1)
def _sid_usuario():
    resultado = subprocess.run(["whoami", "/user", "/fo", "csv", "/nh"], stdin=subprocess.DEVNULL,
                               capture_output=True, check=True, timeout=10)
    return next(csv.reader([resultado.stdout.decode(errors="replace").strip()]))[1]


def escribir_clave_privada(ruta, contenido):
    if os.name == "nt" and sys.version_info >= (3, 13):
        directorio = ruta.with_name(f"{ruta.name}.privada")
        os.mkdir(directorio, 0o700)
        ruta = directorio / ruta.name
    else:
        ruta.touch(mode=0o600)
        if os.name == "nt":
            _icacls(ruta, "/inheritance:r", "/grant:r", f"*{_sid_usuario()}:(F)")
    ruta.write_text(contenido, encoding="ascii")
    return ruta


@pytest.fixture
def config(tmp_path):
    raiz = tmp_path / "proyecto"
    raiz.mkdir()
    cfg = {"base_url": "http://127.0.0.1:8051", "project_id": "proyecto-prueba",
           "journal": False, "hitos": False}
    for permiso in ("read", "write"):
        clave = escribir_clave_privada(tmp_path / f"{permiso}.key", CLAVE_FICTICIA)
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


@pytest.mark.parametrize("valor", ["true", 1, None])
def test_base_url_is_endpoint_rechaza_valores_no_booleanos(config, monkeypatch, capsys, sin_red, valor):
    raiz, cfg = config
    codigo, diagnostico = _validar(raiz, {**cfg, "base_url_is_endpoint": valor},
                                   monkeypatch, capsys, sin_red)

    assert codigo == 1, diagnostico
    assert "`base_url_is_endpoint` debe ser booleano" in diagnostico


def test_base_url_is_endpoint_es_opcional_y_por_defecto_es_false(config, monkeypatch, capsys, sin_red):
    raiz, cfg = config
    codigo, diagnostico = _validar(raiz, cfg, monkeypatch, capsys, sin_red)
    campos = binit.cargar_adaptador("kairos").campos_config()

    assert codigo == 0, diagnostico
    campo = next(campo for campo in campos if campo["nombre"] == "base_url_is_endpoint")
    assert campo["predeterminado"] is False


@pytest.fixture
def urls_de_lectura_y_escritura(config, monkeypatch, sin_red):
    raiz, cfg = config
    adaptador = binit.cargar_adaptador("kairos")
    mcp, _ = adaptador._recursos_mcp()
    peticion = Mock(return_value={"status": "transitorio", "error": "timeout"})
    monkeypatch.setattr(mcp, "http_request", peticion)

    def consultar(ruta, **opciones):
        efectiva = {**cfg, "_root": raiz, "base_url": cfg["base_url"] + ruta, **opciones}
        lectura, _ = adaptador._clientes(efectiva, monotonic(), solo_lectura=True)
        escritura, _ = adaptador._cliente_escritura(efectiva)
        lectura.initialize()
        escritura.initialize()
        assert not sin_red
        urls = [llamada.args[0] for llamada in peticion.call_args_list]
        return urls, cfg["base_url"]

    return consultar


@pytest.mark.parametrize("ruta", ["/gateway/rpc", "/gateway/rpc/"])
def test_lectura_y_escritura_conservan_la_ruta_exacta(urls_de_lectura_y_escritura, ruta):
    urls, base = urls_de_lectura_y_escritura(ruta, base_url_is_endpoint=True)

    assert urls == [base + ruta, base + ruta]


@pytest.mark.parametrize("ruta", ["/gateway/mcp", "/gateway/mcp/"])
@pytest.mark.parametrize("opciones", [{}, {"base_url_is_endpoint": False}], ids=["ausente", "false"])
def test_lectura_y_escritura_normalizan_un_sufijo_mcp(urls_de_lectura_y_escritura, ruta, opciones):
    urls, base = urls_de_lectura_y_escritura(ruta, **opciones)

    assert urls == [base + "/gateway/mcp/", base + "/gateway/mcp/"]


@pytest.mark.parametrize("cambio,campos", [
    pytest.param({"project_id": "Proyecto inválido"}, ("project_id",), id="project-id"),
    pytest.param({"base_url": "https://8.8.8.8", "allow_remote": False},
                 ("base_url", "allow_remote"), id="host-publico-sin-opt-in"),
    pytest.param({"base_url": "http://8.8.8.8", "allow_remote": True},
                 ("base_url",), id="host-remoto-http"),
])
def test_rechaza_proyecto_o_url(config, monkeypatch, capsys, sin_red, cambio, campos):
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
        interior = escribir_clave_privada(raiz / "interior.key", CLAVE_FICTICIA)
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
                _winapi.CreateJunction(str(interior.parent), str(enlace))
                ruta = enlace / interior.name
            assert ruta.resolve(strict=True) == interior.resolve(strict=True)
    elif caso == "traversal":
        clave = Path(cfg[campo])
        ruta = raiz / ".." / clave.relative_to(tmp_path)
        assert ruta.resolve(strict=True) == clave.resolve(strict=True)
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


@pytest.mark.skipif(os.name != "nt" or sys.version_info < (3, 13),
                    reason="Windows aplica una ACL privada a mkdir(0o700) desde Python 3.13")
@pytest.mark.parametrize("creacion", ["mkdir", "mkdtemp"])
def test_acl_windows_acepta_clave_heredada_de_directorio_privado(
        tmp_path, monkeypatch, capsys, sin_red, creacion):
    raiz = tmp_path / "proyecto"
    raiz.mkdir()
    if creacion == "mkdir":
        directorio = tmp_path / "privado"
        os.mkdir(directorio, 0o700)
    else:
        directorio = Path(tempfile.mkdtemp(dir=tmp_path))
    clave = directorio / "read.key"
    clave.write_text(CLAVE_FICTICIA, encoding="ascii")
    cfg = {"base_url": "http://127.0.0.1:8051", "project_id": "proyecto-prueba",
           "read_key_file": str(clave)}

    codigo, diagnostico = _validar(raiz, cfg, monkeypatch, capsys, sin_red)

    assert codigo == 0, diagnostico


def _sid_binario(sid):
    revision, autoridad, *subautoridades = map(int, sid.split("-")[1:])
    return (bytes((revision, len(subautoridades))) + autoridad.to_bytes(6, "big")
            + struct.pack(f"<{len(subautoridades)}I", *subautoridades))


def _simular_ace_windows(monkeypatch, propietario, sid, mascara):
    """Inyecta una DACL de una entrada en GetAce sin depender del sistema de archivos."""
    sids_conocidos = {
        1: "S-1-1-0", 17: "S-1-5-11", 22: "S-1-5-18", 26: "S-1-5-32-544", 27: "S-1-5-32-545",
        71: "S-1-3-4",
    }
    sid_propietario = ctypes.create_string_buffer(_sid_binario(propietario))
    datos_sid = _sid_binario(sid)
    ace = ctypes.create_string_buffer(struct.pack("<BBHI", 0, 0, 8 + len(datos_sid), mascara) + datos_sid)
    acl = ctypes.create_string_buffer(struct.pack("<BBHHH", 2, 0, 8 + len(ace) - 1, 1, 0))

    def escribir_puntero(destino, direccion):
        if destino is not None:
            ctypes.cast(destino, ctypes.POINTER(ctypes.c_void_p))[0] = direccion

    def leer_descriptor(ruta, tipo, campos, owner, grupo, dacl, sacl, descriptor):
        escribir_puntero(owner, ctypes.addressof(sid_propietario))
        escribir_puntero(dacl, ctypes.addressof(acl))
        escribir_puntero(descriptor, ctypes.addressof(acl))
        return 0

    def leer_ace(dacl, indice, salida):
        assert indice == 0
        escribir_puntero(salida, ctypes.addressof(ace))
        return True

    def leer_sid(direccion):
        direccion = getattr(direccion, "value", direccion)
        cabecera = ctypes.string_at(direccion, 8)
        return cabecera + ctypes.string_at(direccion + 8, 4 * cabecera[1])

    api = SimpleNamespace(
        GetNamedSecurityInfoW=Mock(side_effect=leer_descriptor),
        GetAce=Mock(side_effect=leer_ace),
        IsWellKnownSid=Mock(side_effect=lambda direccion, tipo:
                            leer_sid(direccion) == _sid_binario(sids_conocidos[tipo])),
        EqualSid=Mock(side_effect=lambda a, b: leer_sid(a) == leer_sid(b)),
    )
    memoria = SimpleNamespace(LocalFree=Mock(return_value=None))
    monkeypatch.setattr(wintypes, "DWORD", ctypes.c_uint32)
    monkeypatch.setattr(ctypes, "WinDLL",
                        lambda biblioteca, **kwargs: {"advapi32": api, "kernel32": memoria}[biblioteca],
                        raising=False)
    return api.GetAce


_SID_PROPIETARIO = "S-1-5-21-10-20-30-1001"
_SID_OTRO_USUARIO = "S-1-5-21-10-20-30-1002"
_SID_INVITADOS = "S-1-5-32-546"


@pytest.mark.parametrize("sid,mascara,privada", [
    pytest.param(_SID_PROPIETARIO, 0x10000000, True, id="propietario-control-total"),
    pytest.param("S-1-5-18", 0x10000000, True, id="system-control-total"),
    pytest.param("S-1-5-32-544", 0x10000000, True, id="administradores-control-total"),
    pytest.param(_SID_INVITADOS, 0x80000000, False, id="invitados-generic-read"),
    pytest.param(_SID_OTRO_USUARIO, 0x00000001, False, id="otro-sid-file-read-data"),
    pytest.param(_SID_OTRO_USUARIO, 0x10000000, False, id="otro-sid-generic-all"),
    pytest.param("S-1-1-0", 0x00040000, False, id="everyone-write-dac"),
    pytest.param("S-1-1-0", 0x00080000, False, id="everyone-write-owner"),
    pytest.param(_SID_OTRO_USUARIO, 0x00040000, False, id="otro-sid-write-dac"),
    pytest.param(_SID_OTRO_USUARIO, 0x00080000, False, id="otro-sid-write-owner"),
    pytest.param(_SID_OTRO_USUARIO, 0x00000002, False, id="fix2-otro-sid-file-write-data"),
    pytest.param(_SID_OTRO_USUARIO, 0x00000004, False, id="fix2-otro-sid-file-append-data"),
    pytest.param(_SID_OTRO_USUARIO, 0x40000000, False, id="fix2-otro-sid-generic-write"),
    pytest.param(_SID_OTRO_USUARIO, 0x00010000, False, id="fix2-otro-sid-delete"),
])
def test_acl_windows_aplica_lista_blanca(monkeypatch, tmp_path, sid, mascara, privada):
    adaptador = binit.cargar_adaptador("kairos")
    leer_ace = _simular_ace_windows(monkeypatch, _SID_PROPIETARIO, sid, mascara)

    resultado = adaptador._acl_windows_privada(tmp_path / "fixture.key")

    assert leer_ace.called
    assert resultado is privada


@pytest.mark.skipif(os.name != "nt" or shutil.which("icacls") is None, reason="requiere icacls en Windows")
def test_acl_windows_real_rechaza_lectura_para_invitados(config, monkeypatch, capsys, sin_red):
    raiz, cfg = config
    campo = "read_key_file"
    codigo, diagnostico = _validar(raiz, cfg, monkeypatch, capsys, sin_red)
    assert codigo == 0, diagnostico
    _icacls(Path(cfg[campo]), "/grant:r", f"*{_SID_INVITADOS}:(R)")

    codigo, diagnostico = _validar(raiz, cfg, monkeypatch, capsys, sin_red)

    assert codigo == 1, diagnostico
    assert campo in diagnostico, diagnostico


def test_rechaza_fichero_de_clave_con_mas_de_un_enlace(config, tmp_path, monkeypatch, capsys, sin_red):
    raiz, cfg = config
    campo = "read_key_file"
    clave = Path(cfg[campo])
    os.link(clave, tmp_path / "alias.key")
    assert clave.stat().st_nlink > 1

    codigo, diagnostico = _validar(raiz, cfg, monkeypatch, capsys, sin_red)

    assert codigo == 1, diagnostico
    assert campo in diagnostico, diagnostico


@pytest.mark.skipif(os.name != "posix", reason="los permisos de modo se comprueban en POSIX")
def test_modo_posix_con_lectura_para_otros(config, monkeypatch, capsys, sin_red):
    raiz, cfg = config
    campo = "read_key_file"
    Path(cfg[campo]).chmod(0o644)

    codigo, diagnostico = _validar(raiz, cfg, monkeypatch, capsys, sin_red)
    assert codigo == 1, diagnostico
    assert campo in diagnostico, diagnostico
