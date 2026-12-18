#!/usr/bin/env python3
"""Intento 4 de la revision de T-31 (ciclo 2): coste del recorrido XML, diferencial en la reapertura de cabeceras, cobertura XML del
motor propio SIN la red de seguridad, tope de tamano del comprobador y `<private>` sin cerrar dentro de un valor secreto.

El motor propio se prueba con `_asignaciones_para` (sin la red), y las propiedades publicas con `redactar_para`.
"""
import importlib.util
import os
import sys
import time

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
MARCA = "[REDACTADO]"


def _cargar(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = modulo
    spec.loader.exec_module(modulo)
    return modulo


redact = _cargar("redact_revision4", os.path.join(HERE, "redact.py"))
referencia = _cargar("redact_revision4_referencia", os.path.join(HERE, "fixtures", "redact-referencia-66f4c31.py"))


def motor(texto):
    return redact._asignaciones_para(texto, MARCA)


def _cpu(funcion, texto):
    mejor = None
    for _ in range(3):
        inicio = time.process_time()
        funcion(texto)
        duracion = time.process_time() - inicio
        mejor = duracion if mejor is None else min(mejor, duracion)
    return mejor


# ---- I1: muchas claves y un solo valor al final del tag: coste lineal --------------------------------------------------------
def _muchas_claves(caracteres):
    return "<add " + 'key="password" ' * (caracteres // 15) + 'value="hunter2xyz"/>'


@pytest.mark.serie
@pytest.mark.parametrize("funcion", [motor, lambda t: redact.redactar_para(t, MARCA)], ids=["motor", "redactar_para"])
def test_i1_muchas_claves_y_un_solo_valor_al_final_cuestan_lo_mismo_por_caracter(funcion):
    pequeno, grande = _cpu(funcion, _muchas_claves(20_000)), _cpu(funcion, _muchas_claves(80_000))
    # x4 de entrada: lineal ~4, cuadratico ~16 (medido antes del arreglo: 0,36 s -> 5,75 s)
    assert grande < 9 * max(pequeno, 0.05), (pequeno, grande)
    assert "hunter2xyz" not in funcion(_muchas_claves(2_000))


# ---- I2: diferencial contra la referencia 66f4c31 en la reapertura de cabeceras -----------------------------------------------
REAPERTURA = [
    ("--Authorization Authorization = authorization=Basic `x`Qv5NU2mJ5Prmi==", "Qv5NU2mJ5Prmi"),
    ('passphrase=X-Api-Key: "client-secret"﹦QvFNJcq6vpC2zzZnP', "QvFNJcq6vpC2zzZnP"),
]


@pytest.mark.parametrize("texto,secreto", REAPERTURA, ids=["autorizacion", "passphrase"])
def test_i2_lo_que_la_referencia_redactaba_tras_una_cabecera_reabierta_no_sale_ahora(texto, secreto):
    assert secreto not in referencia._asignaciones_para(texto, MARCA)      # la referencia lo redactaba
    assert secreto not in motor(texto), motor(texto)
    assert secreto not in redact.redactar_para(texto, MARCA)


# ---- I3a: cobertura XML del motor propio, sin la red --------------------------------------------------------------------------
@pytest.mark.parametrize("texto", [
    'key="password" value="hunter2xyz"',                                   # fuera de una etiqueta
    '<add key="password" value="a<b>hunter2xyz"/>',                        # `<b>` dentro del valor
    '<add key="password" value="hunter2xyz" note="x<y"/>',                 # `<` dentro de otro atributo
    'name="secret" xdt:a="1" value="hunter2xyz"',
    "<add key='api_key' a='1' b='2' value='hunter2xyz'/>",
])
def test_i3a_el_motor_solo_redacta_el_valor_de_una_clave_secreta_en_xml(texto):
    salida = motor(texto)
    assert "hunter2xyz" not in salida and MARCA in salida, salida


@pytest.mark.parametrize("texto", [
    'key="password" value="hunter2xyz"', '<add key="password" value="a<b>hunter2xyz"/>',
    '<add key="password" value="hunter2xyz" note="x<y"/>'])
def test_i3a_lo_que_la_referencia_redactaba_en_xml_sigue_redactado(texto):
    assert "hunter2xyz" not in referencia._asignaciones_para(texto, MARCA)
    assert "hunter2xyz" not in motor(texto)


@pytest.mark.parametrize("texto", [
    '<add key="AppName" value="Kairos"/>', 'key="title" value="un titulo"', '<add key="password" note="x"/>',
])
def test_i3a_un_valor_de_una_clave_publica_o_sin_valor_no_se_toca(texto):
    assert motor(texto) == texto


# ---- I3b: tope de tamano decidido sobre la entrada ORIGINAL, y fallar cerrado ------------------------------------------------
def test_i3b_un_texto_mayor_que_el_tope_del_comprobador_falla_cerrado_con_texto_excede():
    tope = redact._comprobador().MAX_TEXT
    grande = "x" * (tope + 1) + "\npassword=hunter2xyz"
    with pytest.raises(redact.RedaccionInvalida) as error:
        redact.redactar_para(grande, MARCA)
    assert error.value.codigo == "texto_excede"


def test_i3b_un_texto_que_cabe_pero_crece_al_redactar_se_decide_por_el_original():
    tope = redact._comprobador().MAX_TEXT
    relleno = "y" * (tope - 40)
    texto = relleno + "\npassword=hunter2xyz"
    assert len(texto) <= tope
    assert "hunter2xyz" not in redact.redactar_para(texto, MARCA)


def test_i3b_ninguna_salida_se_salta_la_red_si_el_texto_a_comprobar_supera_el_tope():
    """Lente C: un texto que cabe en el tope pero CRECE al sustituir cada valor por el marcador pasaba sin comprobar (el tope es en
    caracteres, `len(texto)`, como en el comprobador) y dejaba `hunter2xyz` en claro. Ahora falla cerrado en ESE punto tambien."""
    tope = redact._comprobador().MAX_TEXT
    n = (1045025 - 25) // 11
    reproduccion = "api_key=ab " * n + "\nENV API_TOKEN hunter2xyz"
    assert len(reproduccion) <= tope
    with pytest.raises(redact.RedaccionInvalida) as error:
        redact.redactar_para(reproduccion, MARCA)
    assert error.value.codigo == "texto_excede"


def test_i3b_un_texto_bajo_el_tope_que_crece_justo_por_encima_falla_cerrado():
    tope = redact._comprobador().MAX_TEXT
    texto = "a" * (tope - 20) + "\npassword=x"            # len = tope - 9: `[REDACTADO]` suma 10 caracteres y pasa del tope
    assert len(texto) <= tope
    with pytest.raises(redact.RedaccionInvalida) as error:
        redact.redactar_para(texto, MARCA)
    assert error.value.codigo == "texto_excede"


def test_i3b_los_llamantes_directos_ven_un_valueerror_y_degradan_con_aviso():
    """`backends/_projection.clean` (claude-mem y Kwipu) propaga la excepcion propia, que es un `ValueError`: `knowledge-sync`
    la recoge con su aviso (`plan` del adaptador falló); kairos usa el mismo `RedaccionInvalida` en sus rutas."""
    spec = importlib.util.spec_from_file_location(
        "proyeccion_revision4", os.path.join(HERE, "..", "..", "skills", "knowledge-services", "backends", "_projection.py"))
    try:
        proyeccion = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(proyeccion)
    except Exception as exc:                                    # pragma: no cover - el modulo depende de su entorno
        pytest.skip(f"la proyeccion no se carga aislada: {exc}")
    tope = redact._comprobador().MAX_TEXT
    with pytest.raises(ValueError) as error:
        proyeccion.clean("x" * (tope + 1) + " password=hunter2xyz")
    assert getattr(error.value, "codigo", None) == "texto_excede"
    assert issubclass(redact.RedaccionInvalida, ValueError)
    # y con un texto que CABE pero crece al redactar: la misma excepcion (un `ValueError`), que `knowledge-sync` avisa y no tumba
    crece = "api_key=ab " * ((1045025 - 25) // 11) + "\nENV API_TOKEN hunter2xyz"
    with pytest.raises(ValueError) as error:
        proyeccion.clean(crece)
    assert getattr(error.value, "codigo", None) == "texto_excede"


# ---- I4: un `<private>` sin cerrar dentro de un valor secreto falla cerrado --------------------------------------------------
@pytest.mark.parametrize("texto", [
    '{"api_key":"<private> rest","b":"later fixture"}',
    '["curl","-u","user:pw <private>","later fixture"]',
    "password=abc <private>mas texto",
    "token: <private> todo lo posterior",
    '{"password":"x","note":"<private>sin cerrar"}',
])
def test_i4_un_private_sin_cerrar_en_la_entrada_falla_cerrado_con_bloque_privado(texto):
    with pytest.raises(redact.RedaccionInvalida) as error:
        redact.redactar_para(texto, MARCA)
    assert error.value.codigo == "bloque_privado"


def test_i4_un_private_cerrado_dentro_de_un_secreto_no_falla():
    salida = redact.redactar_para("password=abc <private>x</private> fin", MARCA)
    assert "x</private>" not in salida and "<private>" not in salida
