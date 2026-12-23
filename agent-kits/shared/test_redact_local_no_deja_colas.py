#!/usr/bin/env python3
"""Propiedad de `redactar` (journal, evidencia…): ningún marcador deja a la vista lo que seguía al secreto. Ejecutar:
python -m pytest -q agent-kits/shared/test_redact_local_no_deja_colas.py

Con un generador de semilla fija, para cada texto:
(a) todo carácter secreto que ocultaba la 5.0.1 sigue oculto. La referencia es `fixtures/redact-referencia-66f4c31.py`: su
    `redactar` y las reglas que usa son las de la 5.0.1 (lo que cambió después en `redact.py` es solo del envío);
(b) todo lo que oculta `redactar_para` lo oculta `redactar`, salvo la lista cerrada `EXCEPCIONES`;
(c) redactar dos veces da lo mismo que una.
Los secretos se construyen en ejecución y se comparan por ventanas de su cuerpo aleatorio, no por el texto entero: así se ve
también el trozo que queda en claro.
"""
import importlib.util
import json
import os
import random
import string
import sys

import pytest

from fixtures.oraculo_privacidad import FIXTURES

HERE = os.path.dirname(os.path.abspath(__file__))
MARCA = "[REDACTADO]"
SEMILLA, TAMANO, VENTANA = 20261223, 12000, 5


def _cargar(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = modulo
    spec.loader.exec_module(modulo)
    return modulo


redact = _cargar("redact_colas_actual", os.path.join(HERE, "redact.py"))
_META = json.loads((FIXTURES / "redact-referencia-66f4c31.json").read_text(encoding="utf-8"))
referencia = _cargar("redact_colas_referencia", str(FIXTURES / _META["copia"]))

LETRAS, ALNUM = string.ascii_letters, string.ascii_letters + string.digits
URLSAFE, MAYUS = ALNUM + "_-", string.ascii_uppercase + string.digits
# (prefijo partido para no dejar un literal con forma de secreto, alfabeto, mínimo, máximo)
FORMATOS = [
    ("gh" + "p_", ALNUM, 36, 36), ("gh" + "o_", ALNUM, 20, 40), ("github" + "_pat_", ALNUM + "_", 22, 60),
    ("xox" + "b-", ALNUM + "-", 16, 40), ("AK" + "IA", MAYUS, 16, 16), ("AS" + "IA", MAYUS, 16, 16), ("AI" + "za", URLSAFE, 35, 35),
    ("gl" + "pat-", URLSAFE, 20, 26), ("sk" + "-", ALNUM, 32, 48), ("sk" + "-ant-", URLSAFE, 32, 60), ("sk" + "-proj-", URLSAFE, 32, 60),
    ("mp" + "_", URLSAFE, 43, 64), ("kin" + "v_", URLSAFE, 43, 43), ("GOC" + "SPX-", URLSAFE, 28, 28),
    ("hf" + "_", ALNUM, 34, 34), ("np" + "m_", ALNUM, 36, 36),
    ("sk" + "_live_", ALNUM, 16, 40), ("sk" + "_test_", ALNUM, 16, 40), ("rk" + "_live_", ALNUM, 16, 40), ("rk" + "_test_", ALNUM, 16, 40),
    ("Bearer ", URLSAFE, 16, 40),
]
SEPARADORES = ["_", "-", "", "&", ",", ":", "/", " ", "\n", "%23", r"\n", ".", ";", "é", "&code=4/0", "="]
CLAVES = ["password", "client_secret", "API_TOKEN", "clave", "DB_PASSWORD", "api_key"]
CONTEXTOS = [
    lambda c, t: t, lambda c, t: f"usa {t} aqui", lambda c, t: f"{c}={t}", lambda c, t: f"{c}: {t}", lambda c, t: f'{c}="{t}"',
    lambda c, t: '{"%s": "%s"}' % (c, t), lambda c, t: '{"nota": "%s"}' % t, lambda c, t: '{"%s": 1}' % t,
    lambda c, t: f"curl -u user:{t} https://a.example.com", lambda c, t: f"curl -u {t} https://a.example.com",
    lambda c, t: f"curl --user 'user:{t}' https://a.example.com", lambda c, t: f"curl -d '{c}={t}' https://a.example.com",
    lambda c, t: f"mysql -uroot -p{t} base", lambda c, t: f"X-Api-Key: {t}", lambda c, t: f"Authorization: {t}",
    lambda c, t: f"Authorization: Bearer {t}", lambda c, t: f"https://a.example.com/x?{c}={t}&y=1", lambda c, t: f"https://a.example.com/x%23{t}",
    lambda c, t: rf"linea\n{t}\nfin",
]
# Lista CERRADA de lo que el envío tapa y la local no: claves de Stripe más cortas que las reales (`sk-live-short` del contrato).
EXCEPCIONES = {"stripe-corta"}


def _cuerpo(azar, alfabeto, largo):
    """Aleatorio, con cifra, mayúscula y minúscula cuando el alfabeto las tiene: como una clave real."""
    while True:
        cuerpo = "".join(azar.choice(alfabeto) for _ in range(largo))
        if any(c in string.digits for c in cuerpo) and any(c.isupper() for c in cuerpo) and (alfabeto is MAYUS or any(c.islower() for c in cuerpo)):
            return cuerpo


def generar(azar):
    """`(texto, cuerpos, motivos)`: uno o dos secretos unidos por un separador, con una cola corta o larga, en un contexto."""
    texto, cuerpos, motivos = "", [], set()
    for k in range(azar.choice((1, 2, 2))):
        prefijo, alfabeto, minimo, maximo = azar.choice(FORMATOS)
        cuerpo = _cuerpo(azar, alfabeto, azar.randint(minimo, maximo))
        if prefijo[2:] in ("_live_", "_test_") and len(cuerpo) < 24:
            motivos.add("stripe-corta")
        texto += (azar.choice(SEPARADORES) if k else "") + prefijo + cuerpo
        cuerpos.append(cuerpo)
    if azar.random() < 0.5:
        cola = _cuerpo(azar, ALNUM, azar.choice((5, 8, 12, 40)))
        texto += azar.choice(SEPARADORES) + cola
        cuerpos.append(cola)
    return azar.choice(CONTEXTOS)(azar.choice(CLAVES), texto), cuerpos, motivos


def _visibles(salida, cuerpos):
    return {(k, i) for k, cuerpo in enumerate(cuerpos) for i in range(len(cuerpo) - VENTANA + 1) if cuerpo[i:i + VENTANA] in salida}


@pytest.fixture(scope="module")
def casos():
    azar = random.Random(SEMILLA)
    return [generar(azar) for _ in range(TAMANO)]


def test_a_lo_que_ocultaba_la_5_0_1_sigue_oculto(casos):
    fugas = [(texto, redact.redactar(texto)) for texto, cuerpos, _ in casos
             if _visibles(redact.redactar(texto), cuerpos) - _visibles(referencia.redactar(texto), cuerpos)]
    assert not fugas, (len(fugas), fugas[:4])


def test_b_lo_que_oculta_el_envio_lo_oculta_la_local(casos):
    fugas, comparados = [], 0
    for texto, cuerpos, motivos in casos:
        if motivos & EXCEPCIONES:
            continue
        try:
            envio = redact.redactar_para(texto, MARCA)
        except redact.RedaccionInvalida:
            continue
        comparados += 1
        if _visibles(redact.redactar(texto), cuerpos) - _visibles(envio, cuerpos):
            fugas.append((texto, redact.redactar(texto), envio))
    assert comparados > TAMANO // 2
    assert not fugas, (len(fugas), fugas[:4])


def test_c_la_segunda_pasada_no_cambia_nada(casos):
    distintos = [(texto, una) for texto, _, _ in casos for una in (redact.redactar(texto),) if redact.redactar(una) != una]
    assert not distintos, (len(distintos), distintos[:4])


C36, C40 = "Ab1cD2eF3gH4iJ5kL6mN7oP8qR9sT0uV1wX2", "Zb1cD2eF3gH4iJ5kL6mN7oP8qR9sT0uV1wX2yZ3a"
_GH, _AK, _MP, _HF, _NPM = "gh" + "p_", "AK" + "IA" + "ABCD1234EFGH5678", "mp" + "_" + C40 + "B4c", "hf" + "_" + C36, "np" + "m_" + C36


@pytest.mark.parametrize("texto,esperado", [
    pytest.param(f"{_GH}{C36}_{_GH}{C36}", "{}", id="dos-github-unidos"),
    pytest.param(f"{_AK}-{C40}", "{}", id="aws-y-su-clave-secreta"),
    pytest.param(f"{_HF}-{_MP}", "{}", id="hugging-face-y-kairos"),
    pytest.param(f"client_secret=GOC{'SPX-'}{C36[:28]}&code=4/0Abc123def456", "client_secret={}", id="intercambio-oauth"),
    pytest.param(f"password={_MP}/resto99", "password={}", id="cola-con-barra"),
    pytest.param(f"API_TOKEN={_HF},otra1234567", "API_TOKEN={}", id="cola-con-coma"),
    pytest.param(f"curl -u user:{_NPM}:resto99 https://a.example.com", "curl -u user:{} https://a.example.com", id="curl-con-cola"),
    pytest.param(f"{_AK}{_MP}", "{}", id="aws-pegada-a-kairos"),
    *(pytest.param(f"{familia}_{modo}_{C36[:24]}{cola}", "{}" + cola, id=f"{familia}-{modo}-cola{n}")
      for familia in ("sk", "rk") for modo in ("live", "test") for n, cola in enumerate(("", "-x", "_x", "é"))),
])
def test_casos_de_la_revision_salen_enteros_ocultos(texto, esperado):
    assert redact.redactar(texto) == esperado.format(redact.REDACTADO)


@pytest.mark.parametrize("familia", ["sk", "rk"])
@pytest.mark.parametrize("modo", ["live", "test"])
def test_las_cuatro_familias_de_stripe_tienen_el_mismo_minimo(familia, modo):
    corta = f"{familia}_{modo}_{C36[:23]}"
    assert redact.redactar(corta) == corta


@pytest.mark.parametrize("texto,tapado", [
    ("the bearer responsibilities are shared", False), ("the bearer responsibilities.", False), ("bearer interoperability", False),
    ("Bearer " + "f" * 15 + "7", True), ("Bearer " + "f" * 8 + "." + "f" * 8, True), ("Bearer " + "F" * 16, True),
])
def test_bearer_corto_solo_se_tapa_si_no_es_una_palabra_corriente(texto, tapado):
    assert (redact.redactar(texto) != texto) == tapado


def test_el_envio_no_deja_en_claro_lo_unido_a_un_token():
    for texto in (f"{_GH}{C36}_{_GH}{C36}", f"{_AK}-{C40}", f"{_HF}-{_MP}", f"{_AK}{_MP}"):
        assert redact.redactar_para(texto, MARCA) == MARCA


def test_el_generador_es_determinista_y_variado(casos):
    azar = random.Random(SEMILLA)
    assert [generar(azar) for _ in range(200)] == casos[:200]
    assert len({texto for texto, _, _ in casos}) > TAMANO * 0.99
