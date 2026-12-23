"""`/doctor` avisa de la caducidad con el `expires_at` de `kairos-mem status`; nunca usa `token`."""

import importlib.util
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from fixtures.kairos_mem_doble import error_cli, llamadas
from test_kairos_mem_delegacion import STATUS, _cfg, doble, kairos  # noqa: F401

RAIZ = Path(__file__).resolve().parents[3]
AHORA = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc)


def _salud(kairos, doble, tmp_path, monkeypatch, caduca_en=None, **estado):
    datos = {**STATUS, **estado, "expires_at": None}
    if caduca_en is not None:
        datos["expires_at"] = (AHORA + caduca_en).strftime("%Y-%m-%dT%H:%M:%SZ")
    registro = doble({"status": {"exit": 0, "stdout": datos}})
    monkeypatch.setattr(kairos, "_ahora", lambda: AHORA)
    return kairos.health(_cfg(tmp_path)), registro


def _fila(salud, nombre):
    return next((f for f in salud["capacidades"] if f["nombre"] == nombre), None)


def test_a_14_dias_o_menos_avisa_y_el_remedio_es_login(kairos, doble, tmp_path, monkeypatch):
    salud, _ = _salud(kairos, doble, tmp_path, monkeypatch, caduca_en=timedelta(days=14))
    fila = _fila(salud, "credencial")
    assert fila["estado"] == "aviso" and "14" in fila["detalle"] and "kairos-mem login" in fila["remedio"]
    assert salud["estado"] == "sano"


def test_a_mas_de_14_dias_no_avisa(kairos, doble, tmp_path, monkeypatch):
    salud, _ = _salud(kairos, doble, tmp_path, monkeypatch, caduca_en=timedelta(days=15))
    assert _fila(salud, "credencial") is None


def test_una_sesion_caducada_segun_el_contrato_es_sin_sesion_con_remedio_de_login(kairos, doble, tmp_path, monkeypatch):
    doble({"status": {"exit": 0, "stdout": {**STATUS, "logged_in": False, "expires_at": None}}})
    monkeypatch.setattr(kairos, "_ahora", lambda: AHORA)
    salud = kairos.health(_cfg(tmp_path))
    fila = _fila(salud, "sesión")
    assert fila["estado"] == "degradado" and "kairos-mem login" in fila["remedio"]
    assert salud["estado"] != "sano" and _fila(salud, "credencial") is None


def test_un_expires_at_vencido_es_un_aviso_degradado_con_remedio_de_login_y_nunca_un_error(kairos, doble, tmp_path, monkeypatch):
    salud, _ = _salud(kairos, doble, tmp_path, monkeypatch, caduca_en=timedelta(hours=-1))
    fila = _fila(salud, "credencial")
    assert fila["estado"] == "degradado" and "kairos-mem login" in fila["remedio"]
    assert all(f["estado"] != "error" for f in salud["capacidades"])


def test_sin_expires_at_no_hay_error_ni_aviso(kairos, doble, tmp_path, monkeypatch):
    salud, _ = _salud(kairos, doble, tmp_path, monkeypatch)
    assert _fila(salud, "credencial") is None and salud["estado"] == "sano"


def test_un_expires_at_ilegible_no_genera_aviso(kairos, doble, tmp_path, monkeypatch):
    registro = doble({"status": {"exit": 0, "stdout": {**STATUS, "expires_at": "mañana"}, "fuera_de_contrato": True}})
    monkeypatch.setattr(kairos, "_ahora", lambda: AHORA)
    assert _fila(kairos.health(_cfg(tmp_path)), "credencial") is None


def test_sin_sesion_o_exit_3_el_remedio_es_login_y_no_hay_aviso_de_caducidad(kairos, doble, tmp_path, monkeypatch):
    salud, _ = _salud(kairos, doble, tmp_path, monkeypatch, caduca_en=timedelta(days=1), logged_in=False)
    assert _fila(salud, "credencial") is None and "kairos-mem login" in json.dumps(salud, ensure_ascii=False)
    doble({"status": error_cli("expired", 3)})
    assert "kairos-mem login" in json.dumps(kairos.health(_cfg(tmp_path)), ensure_ascii=False)


def test_solo_usa_status_y_nunca_token(kairos, doble, tmp_path, monkeypatch):
    _, registro = _salud(kairos, doble, tmp_path, monkeypatch, caduca_en=timedelta(days=3))
    comandos = [llamada["argv"][0] for llamada in llamadas(registro)]
    assert "status" in comandos and "token" not in comandos


def test_el_doctor_nunca_hace_salir_con_error_a_un_backend_externo():
    spec = importlib.util.spec_from_file_location("doctor_caducidad", RAIZ / "agent-kits/shared/doctor.py")
    doctor = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(doctor)
    filas = doctor._lineas_capacidades_backend("integracion", [
        {"nombre": "credencial", "estado": "degradado", "detalle": "caducó", "remedio": "Ejecuta `kairos-mem login`"},
        {"nombre": "credencial2", "estado": "aviso", "detalle": "caduca en 3 días", "remedio": "Ejecuta `kairos-mem login`"}])
    assert [f["estado"] for f in filas] == [doctor.AVISO, doctor.AVISO]
