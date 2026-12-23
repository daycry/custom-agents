#!/usr/bin/env python3
"""Intento 3 de la revision de T-31: los motores propios de `redact.py` (G1, G2 y tres Minor) sin la red de seguridad.

Todo se prueba contra `_asignaciones_para`, el motor de asignaciones, y no contra `redactar_para`: asi un fallo del motor no
queda tapado por la comprobacion final contra el comprobador del servidor (esa red tiene sus propios tests).
"""
import importlib.util
import os
import sys
import time

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("redact_cierre_de_clase", os.path.join(HERE, "redact.py"))
redact = importlib.util.module_from_spec(_spec)
sys.modules["redact_cierre_de_clase"] = redact
_spec.loader.exec_module(redact)

MARCA = "[REDACTADO]"


def motor(texto):
    return redact._asignaciones_para(texto, MARCA)


def test_g1_la_via_legado_salta_la_llave_de_un_placeholder_abierto():
    texto = 'DB_PASS=token: a\\"b api_key=c${X}hunter2xyz'
    salida = motor(texto)
    assert "hunter2xyz" not in salida and "}hunter" not in salida, salida


@pytest.mark.parametrize("texto", [
    'DB_PASS=a\\"b ${X}hunter2xyz',
    'API_TOKEN=q\\"r api_key=${Z}hunter2xyz',
])
def test_g1_el_resto_de_formas_con_comilla_escapada_y_placeholder(texto):
    assert "hunter2xyz" not in motor(texto), motor(texto)


def test_g2_una_etiqueta_con_mas_de_ocho_atributos_entre_la_clave_y_el_valor_se_redacta():
    atributos = "".join(f' a{i}="{i}"' for i in range(30))
    texto = f'<add key="DB_PASS"{atributos} value="hunter2xyz"/>'
    assert "hunter2xyz" not in motor(texto), motor(texto)
    # y con el valor ANTES de la clave
    assert "hunter2xyz" not in motor(f'<add value="hunter2xyz"{atributos} key="DB_PASS"/>')


def _cpu(texto):
    mejor = None
    for _ in range(3):
        inicio = time.process_time()
        motor(texto)
        duracion = time.process_time() - inicio
        mejor = duracion if mejor is None else min(mejor, duracion)
    return mejor


@pytest.mark.serie
@pytest.mark.parametrize("base", ['key="password" ', '<add key="password" a="1" ', 'name="secret" b="2" c="3" '])
def test_g2_el_recorrido_de_atributos_es_lineal_hasta_800k_caracteres(base):
    pequeno, grande = _cpu(base * (200_000 // len(base))), _cpu(base * (800_000 // len(base)))
    assert grande < 9 * max(pequeno, 0.05), (base, pequeno, grande)


def test_minor_la_ventana_de_entropia_no_cuenta_el_marcador_como_palabra_de_contexto():
    candidata = "Zx9Kq2LmZpA8Rt5Bv7Cn3Dw1"
    # El marcador `[SECRET]` contiene una palabra de contexto: solo cuenta la que trae el texto de entrada.
    assert redact._entropia_para(f"valor [SECRET] {candidata}", "[SECRET]") == f"valor [SECRET] {candidata}"
    assert redact._entropia_para(f"secret {candidata}", "[SECRET]") == "secret [SECRET]"


def test_minor_una_comilla_prematura_dentro_de_value_deja_analizar_el_resto_del_valor():
    for texto in ('<add key="password" value="abc"def"/>', '<add value="abc"def" key="password"/>',
                  '<add key="password" a="1" value="abc"def ghi"/>'):
        salida = motor(texto)
        assert "def" not in salida and "abc" not in salida, (texto, salida)


def test_minor_con_una_cabecera_reabierta_el_hueco_mixto_conserva_el_tramo_anterior_al_marcador():
    # `--password` queda dentro del valor sin comillas de `A_TOKEN`; su relleno Unicode mixto y la comilla sin cierre llevan a la
    # rama del hueco mixto, que antes tiraba el tramo entre las dos redacciones. La comilla cae FUERA de lo ya sustituido: el motor
    # la trata como siempre (y `redactar_para` ya habria fallado cerrado por la regla (i), que el servidor rechaza esa entrada).
    salida = motor('set -x A_TOKEN --password \u2003"')
    assert salida == 'set -x A_TOKEN [REDACTADO] \u2003[REDACTADO]"', salida
