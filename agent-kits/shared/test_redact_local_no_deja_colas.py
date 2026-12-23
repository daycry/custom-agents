#!/usr/bin/env python3
"""Propiedad de `redactar` (journal, evidencia…): ningún marcador deja a la vista lo que seguía al secreto. Ejecutar:
python -m pytest -q agent-kits/shared/test_redact_local_no_deja_colas.py

Con un generador de semilla fija, para cada texto:
(a) todo carácter secreto que ocultaba la 5.0.1 sigue oculto. La referencia es `fixtures/redact-referencia-66f4c31.py`: su
    `redactar` y las reglas que usa son las de la 5.0.1 (lo que cambió después en `redact.py` es solo del envío);
(b) todo lo que oculta `redactar_para` lo oculta `redactar`, salvo la lista cerrada de `_exento`;
(c) redactar dos veces da lo mismo que una;
(d) lo que ocultaba `redactar_para` de la referencia lo sigue ocultando el envío actual, con la misma lista: una cola sin forma
    de secreto solo caía a veces, por la heurística de entropía.
Los secretos se construyen en ejecución y se comparan por ventanas de su cuerpo aleatorio, no por el texto entero: así se ve
también el trozo que queda en claro.
"""
import importlib.util
import json
import os
import random
import re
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
CONTEXTOS_SUELTOS = [
    lambda c, t: t, lambda c, t: f"usa {t} aqui", lambda c, t: '{"nota": "%s"}' % t,
    lambda c, t: f"curl -u user:{t} https://a.example.com", lambda c, t: f"curl -U '{t}' https://a.example.com",
    lambda c, t: f"curl --user 'user:{t}' https://a.example.com", lambda c, t: f"mysql -uroot -p{t} base",
    lambda c, t: f"https://a.example.com/x%23{t}", lambda c, t: rf"linea\n{t}\nfin",
]
# Aquí el envío decide por el NOMBRE del campo (o por ser una clave JSON) y tapa también lo que no tiene forma de secreto.
CONTEXTOS_CON_NOMBRE = [
    lambda c, t: f"{c}={t}", lambda c, t: f"{c}: {t}", lambda c, t: f'{c}="{t}"', lambda c, t: '{"%s": "%s"}' % (c, t),
    lambda c, t: '{"%s": 1}' % t, lambda c, t: f"curl -d '{c}={t}' https://a.example.com", lambda c, t: f"X-Api-Key: {t}",
    lambda c, t: f"Authorization: {t}", lambda c, t: f"Authorization: Bearer {t}", lambda c, t: f"https://a.example.com/x?{c}={t}&y=1",
]
CONTEXTOS = CONTEXTOS_SUELTOS + CONTEXTOS_CON_NOMBRE


def _cuerpo(azar, alfabeto, largo):
    """Aleatorio, con cifra, mayúscula y minúscula cuando el alfabeto las tiene: como una clave real."""
    while True:
        cuerpo = "".join(azar.choice(alfabeto) for _ in range(largo))
        if any(c in string.digits for c in cuerpo) and any(c.isupper() for c in cuerpo) and (alfabeto is MAYUS or any(c.islower() for c in cuerpo)):
            return cuerpo


def generar(azar):
    """`(texto, piezas, con_nombre)`: uno o dos secretos unidos por un separador, con una cola corta o larga, en un contexto.
    Cada pieza es `(prefijo, cuerpo)`; la cola no tiene prefijo."""
    texto, piezas = "", []
    for k in range(azar.choice((1, 2, 2))):
        prefijo, alfabeto, minimo, maximo = azar.choice(FORMATOS)
        cuerpo = _cuerpo(azar, alfabeto, azar.randint(minimo, maximo))
        texto += (azar.choice(SEPARADORES) if k else "") + prefijo + cuerpo
        piezas.append((prefijo, cuerpo))
    if azar.random() < 0.5:
        cola = _cuerpo(azar, ALNUM, azar.choice((5, 8, 12, 40)))
        texto += azar.choice(SEPARADORES) + cola
        piezas.append(("", cola))
    contexto = azar.choice(CONTEXTOS)
    return contexto(azar.choice(CLAVES), texto), piezas, contexto in CONTEXTOS_CON_NOMBRE


def _visibles(salida, piezas):
    return {(k, i) for k, (_, cuerpo) in enumerate(piezas) for i in range(len(cuerpo) - VENTANA + 1) if cuerpo[i:i + VENTANA] in salida}


def _exento(texto, pieza, con_nombre):
    """Lista CERRADA de lo que el envío puede tapar y la local no:
    1. una clave de Stripe más corta que las reales (`sk-live-short` y sus hermanas del contrato);
    2. dentro de un campo con nombre, lo que por sí solo no tiene forma de secreto: una cola, o un prefijo pegado a otra palabra
       (`*-word-boundary` del contrato). El envío tapa el valor entero por el nombre; la local tiene su propia regla de nombres,
       y (a) vigila que no pierda nada."""
    prefijo, cuerpo = pieza
    inicio = texto.index(prefijo + cuerpo)
    stripe = re.search(r"[sr]k_(?:live|test)_([A-Za-z0-9]*)\Z", texto[:inicio + len(prefijo)])
    if stripe and len(stripe[1]) + len(re.match(r"[A-Za-z0-9]*", texto[inicio + len(prefijo):])[0]) < 24:
        return True
    antes = texto[:inicio]
    pegado = bool(antes) and (antes[-1].isalnum() or antes[-1] in "_-") and not antes.endswith(("%23", r"\n"))
    return con_nombre and (not prefijo or pegado)


@pytest.fixture(scope="module")
def casos():
    azar = random.Random(SEMILLA)
    return [generar(azar) for _ in range(TAMANO)]


def test_a_lo_que_ocultaba_la_5_0_1_sigue_oculto(casos):
    fugas = [(texto, redact.redactar(texto)) for texto, piezas, _ in casos
             if _visibles(redact.redactar(texto), piezas) - _visibles(referencia.redactar(texto), piezas)]
    assert not fugas, (len(fugas), fugas[:4])


def test_b_lo_que_oculta_el_envio_lo_oculta_la_local(casos):
    fugas, comparados = [], 0
    for texto, piezas, con_nombre in casos:
        try:
            envio = redact.redactar_para(texto, MARCA)
        except redact.RedaccionInvalida:
            continue
        comparados += 1
        de_mas = _visibles(redact.redactar(texto), piezas) - _visibles(envio, piezas)
        if any(not _exento(texto, piezas[k], con_nombre) for k, _ in de_mas):
            fugas.append((texto, redact.redactar(texto), envio))
    assert comparados > TAMANO * 0.9
    assert not fugas, (len(fugas), fugas[:4])


def test_c_la_segunda_pasada_no_cambia_nada(casos):
    distintos = [(texto, una) for texto, _, _ in casos for una in (redact.redactar(texto),) if redact.redactar(una) != una]
    assert not distintos, (len(distintos), distintos[:4])


def _envio(modulo, texto):
    try:
        return modulo.redactar_para(texto, MARCA)
    except modulo.RedaccionInvalida:
        return ""                               # rechazar no es una fuga


def test_d_lo_que_ocultaba_el_envio_sigue_oculto(casos):
    fugas = []
    for texto, piezas, con_nombre in casos:
        ahora = _envio(redact, texto)
        de_mas = _visibles(ahora, piezas) - _visibles(_envio(referencia, texto), piezas)
        if any(not _exento(texto, piezas[k], con_nombre) for k, _ in de_mas):
            fugas.append((texto, ahora))
    assert not fugas, (len(fugas), fugas[:4])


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


@pytest.mark.parametrize("cola", [",otra1234567", r"\nb89zGfArUS1n", "/resto99", ""])
def test_el_envio_tapa_el_valor_entero_aunque_empiece_por_un_token(cola):
    for nombre, token in (("API_TOKEN", _HF), ("password", _GH + C36), ("client_secret", _MP)):
        assert redact.redactar_para(f"{nombre}={token}{cola}", MARCA) == f"{nombre}={MARCA}"


def test_el_generador_es_determinista_y_variado(casos):
    azar = random.Random(SEMILLA)
    assert [generar(azar) for _ in range(200)] == casos[:200]
    assert len({texto for texto, _, _ in casos}) > TAMANO * 0.99
