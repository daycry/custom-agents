#!/usr/bin/env python3
"""Propiedad de `redactar` (journal, evidencia…): ningún marcador deja a la vista lo que seguía al secreto. Ejecutar:
python -m pytest -q agent-kits/shared/test_redact_local_no_deja_colas.py

Con dos generadores de semilla fija (`generar`, uno o dos secretos; `generar_varias`, varias asignaciones, PEM, marcadores previos,
nombres pegados a un token, prefijos no ASCII y textos dentro de un JSON), para cada texto:
(a) todo carácter secreto que ocultaba la 5.0.1 sigue oculto. La referencia es `fixtures/redact-referencia-66f4c31.py`: su
    `redactar` y las reglas que usa son las de la 5.0.1 (lo que cambió después en `redact.py` es solo del envío);
(b) todo lo que oculta `redactar_para` lo oculta `redactar`, salvo la lista cerrada de `_exento`;
(c) redactar dos veces da lo mismo que una;
(d) lo que ocultaba `redactar_para` de la referencia lo sigue ocultando el envío actual, sin excepciones. En el envío la
    referencia es anterior a la 5.0.1: con otras semillas salen casos que ya había cambiado la 5.0.1;
(e) si la entrada es un JSON válido, la salida de `redactar` también, salvo que ya lo rompiera la 5.0.1.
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
import time

import pytest

from fixtures.oraculo_privacidad import FIXTURES

HERE = os.path.dirname(os.path.abspath(__file__))
MARCA = "[REDACTADO]"
SEMILLA, TAMANO, VENTANA = 20261223, 7000, 5
TAMANO_VARIAS = 4000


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


UNIONES = [r"\n", "\n", ",", ";", "&", " ", r"\n  ", ", "]
PEGADOS = ["", "日", "ñ", "é", "a", "7", "_", "[REDACTADO]", "[REDACTED]", "[secreto redactado]"]


def _pieza(azar, piezas):
    """Un secreto con formato, un JWT, un valor corriente o un bloque PEM completo; apunta en `piezas` lo que no se puede ver."""
    clase = azar.random()
    if clase < 0.1:
        cuerpos = [_cuerpo(azar, URLSAFE, azar.randint(8, 24)) for _ in range(3)]
        piezas.extend(("", c) for c in cuerpos)
        return "ey" + "J" + ".".join(cuerpos)
    if clase < 0.2:
        cuerpo = _cuerpo(azar, ALNUM, 40)
        piezas.append(("", cuerpo))
        salto = azar.choice(("\n", r"\n"))
        return f"-----BEGIN PRIVATE KEY-----{salto}{cuerpo}{salto}-----END PRIVATE KEY-----"
    if clase < 0.4:
        piezas.append(("", _cuerpo(azar, ALNUM, azar.randint(8, 20))))
        return piezas[-1][1]
    prefijo, alfabeto, minimo, maximo = azar.choice(FORMATOS)
    piezas.append((prefijo, _cuerpo(azar, alfabeto, azar.randint(minimo, maximo))))
    return "".join(piezas[-1])


def generar_varias(azar):
    """Como `generar`, con de dos a cinco piezas repartidas en una o más asignaciones y, a veces, serializado como JSON."""
    piezas, texto = [], ""
    for k in range(azar.choice((1, 2, 2, 3))):
        valor = azar.choice(PEGADOS) if azar.random() < 0.4 else ""
        for j in range(azar.choice((1, 1, 2))):
            valor += (azar.choice(SEPARADORES + PEGADOS) if j else "") + _pieza(azar, piezas)
        if azar.random() < 0.2:                         # el nombre del campo, pegado al token
            piezas.append(("", _cuerpo(azar, ALNUM, azar.randint(8, 20))))
            valor += azar.choice("_-") + azar.choice(CLAVES) + azar.choice(("=", ": ")) + piezas[-1][1]
        comilla = azar.choice(("", "", "", '"', "'"))
        texto += (azar.choice(UNIONES) if k else "") + azar.choice(CLAVES) + azar.choice(("=", ": ", "= ")) + comilla + valor + comilla
    if azar.random() < 0.5:
        texto = json.dumps({"salida": texto + azar.choice(("", "\n"))}, ensure_ascii=azar.random() < 0.3)
    return texto, piezas, True


def _con_token_de_kairos_0_7(caso):
    """El mismo caso con cada clave `mp_` cambiada por un token `mpo_`. Va aparte de `FORMATOS` para no mover las dos secuencias de
    semilla fija: con otras, (d) da casos que ya había cambiado la 5.0.1."""
    texto, piezas, con_nombre = caso
    for prefijo, cuerpo in piezas:
        if prefijo == "mp" + "_":
            texto = texto.replace(prefijo + cuerpo, "mp" + "o_" + cuerpo)
    return texto, [("mp" + "o_" if prefijo == "mp" + "_" else prefijo, cuerpo) for prefijo, cuerpo in piezas], con_nombre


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


def _envio(modulo, texto):
    try:
        return modulo.redactar_para(texto, MARCA)
    except modulo.RedaccionInvalida:
        return None                             # rechazar no es una fuga


@pytest.fixture(scope="module")
def casos():
    """`(texto, piezas, con_nombre, local, envío, local de la referencia, envío de la referencia)`"""
    azar, otro = random.Random(SEMILLA), random.Random(SEMILLA + 1)
    textos = [generar(azar) for _ in range(TAMANO)] + [generar_varias(otro) for _ in range(TAMANO_VARIAS)]
    textos += [_con_token_de_kairos_0_7(caso) for caso in textos if any(prefijo == "mp" + "_" for prefijo, _ in caso[1])]
    return [(*caso, redact.redactar(caso[0]), _envio(redact, caso[0]), referencia.redactar(caso[0]), _envio(referencia, caso[0]))
            for caso in textos]


def test_a_lo_que_ocultaba_la_5_0_1_sigue_oculto(casos):
    fugas = [(texto, local) for texto, piezas, _, local, _, antes, _ in casos if _visibles(local, piezas) - _visibles(antes, piezas)]
    assert not fugas, (len(fugas), fugas[:4])


def test_el_orden_de_la_5_0_1_se_reproduce_exacto(casos):
    """En esto descansa la garantía de (a): `redactar` suma lo que oculta esta secuencia, que tiene que ser la de entonces."""
    for texto, _, _, _, _, antes, _ in casos:
        vista = redact._Vista(redact._redactar_pem(texto))
        for regla in redact._REGLAS_5_0_1:
            vista.sustituir(regla(vista.texto), redact.REDACTADO)
        assert vista.texto == antes, texto


def test_b_lo_que_oculta_el_envio_lo_oculta_la_local(casos):
    fugas, comparados = [], 0
    for texto, piezas, con_nombre, local, envio, _, _ in casos:
        if envio is None:
            continue
        comparados += 1
        if any(not _exento(texto, piezas[k], con_nombre) for k, _ in _visibles(local, piezas) - _visibles(envio, piezas)):
            fugas.append((texto, local, envio))
    assert comparados > len(casos) * 0.8
    assert not fugas, (len(fugas), fugas[:4])


def test_c_la_segunda_pasada_no_cambia_nada(casos):
    distintos = [(caso[0], caso[3]) for caso in casos if redact.redactar(caso[3]) != caso[3]]
    assert not distintos, (len(distintos), distintos[:4])


def test_d_lo_que_ocultaba_el_envio_sigue_oculto(casos):
    fugas = [(texto, envio, antes) for texto, piezas, _, _, envio, _, antes in casos
             if envio is not None and (antes is None or _visibles(envio, piezas) - _visibles(antes, piezas))]
    assert not fugas, (len(fugas), fugas[:4])


def _es_json(texto):
    try:
        json.loads(texto)
    except ValueError:
        return False
    return True


def test_e_un_json_valido_sigue_siendolo(casos):
    entradas = [caso for caso in casos if _es_json(caso[0])]
    rotos = [(caso[0], caso[3]) for caso in entradas if not _es_json(caso[3]) and _es_json(caso[5])]
    assert len(entradas) > TAMANO_VARIAS * 0.4
    assert not rotos, (len(rotos), rotos[:4])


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


@pytest.mark.parametrize("token", [_GH + C36, _HF, "abcd12345"], ids=["github", "hugging-face", "valor-normal"])
@pytest.mark.parametrize("union", [r"\n", ",", ";", "&", r"\ndb_"])
def test_el_segundo_campo_de_un_valor_sin_espacios_tambien_se_tapa(token, union):
    salida = redact.redactar(f"api_key: {token}{union}password: S3creto99")
    assert "S3creto99" not in salida and token not in salida


@pytest.mark.parametrize("texto", [
    f"{_AK}_secret: S3creto99x", f"{_GH}{C36}_password=S3creto99x", f"password={_GH}{C36}[REDACTED]S3creto99x",
    f"password={_GH}{C36}-----BEGIN PRIVATE KEY-----\nQUJD\n-----END PRIVATE KEY-----S3creto99x",
    f"{_AK}passwd={_GH}{C36}password=yLDm+{_NPM}\u200bS3creto99x", f"iKey={_GH}{C36}\xa0Authorization: Bearer {C36}[REDACTED]S3creto99x",
])
def test_el_envio_no_pierde_lo_que_seguia_al_token(texto):
    assert "S3creto99x" not in redact.redactar_para(texto, MARCA)


def test_la_comilla_escapada_de_un_json_no_pierde_su_barra():
    texto = json.dumps({"m": f'di "password={_GH}{C36}" ya'})
    assert json.loads(redact.redactar(texto)) == {"m": f'di "password={redact.REDACTADO}" ya'}


def test_un_jwt_unido_a_un_token_se_tapa_en_la_primera_pasada():
    una = redact.redactar("日" + _AK + "ey" + "J70HpByoF7.79vY38JigWEvwF.TZPYKGAVLrlpetwV1u")
    assert "79vY38" not in una and redact.redactar(una) == una


@pytest.mark.serie
@pytest.mark.parametrize("trozo", ["a" + _AK, "a" + _AK + "-", "-" + _GH + C36 + ".", "token=" + _AK + r"\n", _AK + _MP + "日"],
                         ids=["aws", "aws-guion", "github", "asignaciones", "mezcla"])
@pytest.mark.parametrize("modo", ["local", "envio"])
def test_muchos_tokens_en_la_misma_racha_cuestan_lineal(modo, trozo):
    funcion = redact.redactar if modo == "local" else lambda texto: redact.redactar_para(texto, MARCA)
    chico, grande = trozo * (6000 // len(trozo)), trozo * (48000 // len(trozo))
    razones = []
    for vuelta in range(3):                             # medidas adyacentes en orden alterno: decide el par mediano
        tiempos = {}
        for texto in ((chico, grande) if vuelta % 2 else (grande, chico)):
            inicio = time.perf_counter()
            funcion(texto)
            tiempos[len(texto)] = time.perf_counter() - inicio
        razones.append(tiempos[len(grande)] / tiempos[len(chico)])
    assert sorted(razones)[1] < 16, razones             # ocho veces más texto: 8 si es lineal, 64 si es cuadrático


def test_los_generadores_son_deterministas_y_variados(casos):
    azar, otro = random.Random(SEMILLA), random.Random(SEMILLA + 1)
    assert [generar(azar) for _ in range(200)] == [caso[:3] for caso in casos[:200]]
    assert [generar_varias(otro) for _ in range(200)] == [caso[:3] for caso in casos[TAMANO:TAMANO + 200]]
    assert len({caso[0] for caso in casos}) > len(casos) * 0.99
