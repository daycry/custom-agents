#!/usr/bin/env python3
"""Propiedad que cierra la CLASE de fugas de `redactar_para`, no forma a forma (T-31, ciclo nuevo).

(a) Para cada entrada del corpus del servidor y de un fuzz determinista: si el comprobador vendorizado del servidor detecta
    algo en la entrada, ya no detecta nada en `redactar_para(entrada)`. Eso es lo que impide que una escritura redactada por
    el cliente sea reescrita por el servidor (conflicto de hash).
(b) Diferencial contra una copia de referencia de `redact.py` en `66f4c31` (`fixtures/redact-referencia-66f4c31.py`, con su
    sha256): ningún secreto que la referencia redactaba puede aparecer en la salida actual. El secreto es el valor
    GENERADO conocido de cada caso (o los fragmentos `must_remove` del corpus), nunca un diff de texto.

Fuzz: semilla fija `SEMILLA` y `TAMANO` casos; con la máquina libre dura unos segundos y el test falla si pasa de 60 s.
Generadores: nombres, separadores (incluidos Unicode, `%3D`, `=>`, `+=`), valores con comillas, `\\"`, `${X}`, CRLF y tab,
formas set/setenv/Env:/os.environ/-D/--flag/XML con 0 a 20 atributos, anidamiento hasta 4 niveles y prefijos pegados.
"""
import hashlib
import importlib.util
import json
import os
import random
import sys
import time

import pytest

from fixtures.oraculo_privacidad import FIXTURES, oraculo_detecta

HERE = os.path.dirname(os.path.abspath(__file__))
MARCA = "[REDACTADO]"
SEMILLA = 20261218          # semilla fija del fuzz
TAMANO = 12000              # casos del fuzz: unos 21 s de CPU con la maquina libre (con 20 000 pasaban de 35 s): margen frente a los 60 s de CI
LIMITE_SEGUNDOS = 60


def _cargar(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = modulo
    spec.loader.exec_module(modulo)
    return modulo


redact = _cargar("redact_propiedad_actual", os.path.join(HERE, "redact.py"))
_META = json.loads((FIXTURES / "redact-referencia-66f4c31.json").read_text(encoding="utf-8"))
_RUTA_REFERENCIA = FIXTURES / _META["copia"]
referencia = _cargar("redact_propiedad_referencia", str(_RUTA_REFERENCIA))
_CORPUS = json.loads((FIXTURES / "redaction-cases-copy.json").read_text(encoding="utf-8"))


def test_la_referencia_es_la_copia_fijada_con_su_sha256():
    contenido = _RUTA_REFERENCIA.read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(contenido).hexdigest() == _META["sha256"]
    assert _META["commit"].startswith("66f4c31")


def _servidor_rechaza(texto):
    """Lo que el servidor haria con la entrada: su error (rechazo) o si oculta hasta el final un `<private>` sin cerrar."""
    from fixtures.oraculo_privacidad import ORACULO, OraculoRechaza
    alcance = ORACULO._PrivateScope()
    ficha = ORACULO._SCOPE.set(alcance)
    try:
        ORACULO._sanitize_text(texto)
    except OraculoRechaza as rechazo:
        return rechazo.code, False
    except (RecursionError, ValueError):
        return "comprobador_rechaza", False
    finally:
        ORACULO._SCOPE.reset(ficha)
    return None, alcance.hidden


def _codigo(modulo, texto):
    try:
        modulo.redactar_para(texto, MARCA)
    except modulo.RedaccionInvalida as error:
        return error.codigo
    return None


def _ejecutar(modulo, texto):
    """`(salida, codigo)` de UNA llamada a `modulo.redactar_para`: la salida, o None y el codigo de la excepcion que lanza."""
    try:
        return modulo.redactar_para(texto, MARCA), None
    except modulo.RedaccionInvalida as error:
        return None, error.codigo


def _salida(modulo, texto):
    """La salida de `modulo.redactar_para`, o None si la rechaza (fallar cerrado no es una fuga)."""
    try:
        return modulo.redactar_para(texto, MARCA)
    except modulo.RedaccionInvalida:
        return None


# ---------------------------------------------------------------------------------------------------------------------
# Generadores del fuzz
# ---------------------------------------------------------------------------------------------------------------------
NOMBRES = ["password", "PASSWORD", "DB_PASS", "API_TOKEN", "api_key", "secret", "SECRET_KEY", "auth_token",
           "client_secret", "token", "passwd", "SESSION_SECRET", "x-api-key", "db.password"]
SEPARADORES = ["=", ": ", " = ", "=>", " => ", "+=", "%3D", "＝", "﹦", "：", ": ", "=\t", ":", " : "]
PREFIJOS = ["", "-", ".", "_", "pre", "x-", "a.b"]
ALFABETO = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"


def _secreto(rng):
    return "Zq" + "".join(rng.choice(ALFABETO) for _ in range(rng.randint(8, 14)))


def _valor(rng, secreto):
    """El secreto con comillas, escapes, un placeholder previo o un final de línea."""
    forma = rng.randrange(9)
    if forma == 0:
        return secreto
    if forma == 1:
        return f'"{secreto}"'
    if forma == 2:
        return f"'{secreto}'"
    if forma == 3:
        return f'\\"{secreto}\\"'
    if forma == 4:
        return "${X}" + secreto
    if forma == 5:
        return f'"{secreto}"\r\n'
    if forma == 6:
        return secreto + "\t"
    if forma == 7:
        return f"a\\\"b {secreto}"
    return secreto + " mas texto"


def _atributos(rng):
    """0 a 20 atributos entrecomillados; y, a veces, sin comillas (`x=1`), un hueco de 200 a 2000 caracteres o un atributo anterior
    con una comilla sin pareja."""
    partes = [f' a{i}="{rng.randint(0, 99)}"' for i in range(rng.randint(0, 20))]
    if rng.random() < 0.3:
        partes.insert(rng.randint(0, len(partes)), " x=1 y=2")
    if rng.random() < 0.15:
        partes.insert(rng.randint(0, len(partes)), " pad=1" * rng.randint(34, 340))        # 200 a 2000 caracteres
    if rng.random() < 0.1:
        partes.insert(0, ' roto="sin pareja')
    return "".join(partes)


def _asignacion(rng, nombre, valor):
    """Una asignación de `nombre` con `valor` en una de las formas del corpus; `valor` puede ser otra asignación."""
    separador = rng.choice(SEPARADORES)
    forma = rng.randrange(14)
    mayus = nombre.upper().replace(".", "_").replace("-", "_")
    if forma == 0:
        return f"{nombre}{separador}{valor}"
    if forma == 1:
        return f"export {mayus}={valor}"
    if forma == 2:
        return f"set -gx {mayus} {valor}"
    if forma == 3:
        return f"setenv {mayus} {valor}"
    if forma == 4:
        return f"Set-Item Env:{mayus} {valor}"
    if forma == 5:
        return f"os.environ['{mayus}'] = {valor}"
    if forma == 6:
        return f"-D{nombre}={valor}"
    if forma == 7:
        return f"--{nombre}={valor}"
    if forma == 8:
        return f"--{nombre} {valor}"
    if forma == 9:
        if rng.random() < 0.4:                                                    # `value` ANTES de `key`
            return f'<add value="{valor}"{_atributos(rng)} key="{nombre}"/>'
        return f'<add key="{nombre}"{_atributos(rng)} value="{valor}"/>'
    if forma == 10:
        return f"<{mayus}>{valor}</{mayus}>"
    if forma == 11:
        return f'{{"{nombre}": "{valor}"}}'
    if forma == 12:
        return f"ENV {mayus} {valor}"
    return f"{nombre}: {valor}"


CABECERAS = ["Authorization", "X-Api-Key", "passphrase", "password", "token", "Cookie", "client_secret"]


def _familia_reabierta(rng):
    """Intento 4 (I2): una cabecera repetida, o una cabecera con un valor entrecomillado, seguida de otra asignación. La cabecera
    reabierta no puede consumir el nombre de la asignación siguiente ni dejar su secreto."""
    cabecera, secreto = rng.choice(CABECERAS), _secreto(rng)
    forma = rng.randrange(8)
    if forma == 5:                      # una comilla sin cerrar tras una cabecera: el servidor rechaza la entrada (regla i)
        return f'{rng.choice(NOMBRES)}={cabecera}: "{secreto}', [secreto]
    if forma == 6:                      # un `<private>` sin cerrar tras una cabecera: el servidor lo oculta hasta el final (regla ii)
        return f"{cabecera}: x <private> {secreto}", [secreto]
    if forma == 7:                      # un `<private>` cerrado: el servidor lo acepta sin ocultar nada
        return f"{cabecera}: <private>y</private> {rng.choice(NOMBRES)}={secreto}", [secreto]
    if forma == 0:
        return f"--{cabecera} {cabecera} = {cabecera.lower()}=Basic `x`{secreto}", [secreto]
    if forma == 1:
        return f'{rng.choice(NOMBRES)}={cabecera}: "client-secret"{rng.choice(SEPARADORES)}{secreto}', [secreto]
    if forma == 2:
        return f"{cabecera}: {cabecera} {cabecera}={secreto}", [secreto]
    if forma == 3:
        return f'--{cabecera}="{rng.choice(NOMBRES)}" {rng.choice(NOMBRES)}{rng.choice(SEPARADORES)}{secreto}', [secreto]
    return f"{cabecera}={cabecera} {cabecera} {rng.choice(NOMBRES)}{rng.choice(SEPARADORES)}{secreto}", [secreto]


def generar(rng):
    """`(texto, secretos)`: el secreto conocido, hasta 4 niveles de anidamiento y prefijos pegados; una de cada cuatro es de la
    familia de cabeceras reabiertas."""
    if rng.random() < 0.25:
        return _familia_reabierta(rng)
    secreto = _secreto(rng)
    texto = _valor(rng, secreto)
    secretos = [secreto]
    for _ in range(rng.randint(1, 4)):
        prefijo = rng.choice(PREFIJOS)
        texto = _asignacion(rng, rng.choice(NOMBRES), prefijo + texto)
    return texto, secretos


def _casos_fuzz():
    rng = random.Random(SEMILLA)
    return [generar(rng) for _ in range(TAMANO)]


# ---------------------------------------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def corpus():
    return [caso for caso in _CORPUS["cases"] if isinstance(caso.get("input"), str)]


@pytest.fixture(scope="module")
def fuzz():
    """Calcula el fuzz y guarda el CPU que costó (`time.process_time()`: no depende de cuántos procesos comparten la máquina)."""
    inicio = time.process_time()
    casos = []
    for texto, secretos in _casos_fuzz():
        ahora, codigo = _ejecutar(redact, texto)
        casos.append((texto, secretos, ahora, _salida(referencia, texto), codigo))
    return casos, time.process_time() - inicio


def test_el_corpus_v2_trae_los_casos_y_los_payloads_pactados():
    assert _CORPUS["schema"] == "kairos/redaction-cases/v2"
    assert (len(_CORPUS["cases"]), len(_CORPUS["payload_cases"])) == (1251, 21)
    assert "token_boundaries" in _CORPUS


def test_a_corpus_lo_que_el_servidor_detecta_en_la_entrada_ya_no_se_detecta_en_la_salida(corpus):
    fugas = []
    for caso in corpus:
        if not oraculo_detecta(caso["input"]):
            continue
        salida = _salida(redact, caso["input"])
        if salida is not None and oraculo_detecta(salida):
            fugas.append((caso["id"], salida[:80]))
    assert not fugas, (len(fugas), fugas[:8])


def test_el_fuzz_cuesta_menos_de_60_s_de_cpu(fuzz):
    assert fuzz[1] < LIMITE_SEGUNDOS, f"el fuzz de {TAMANO} casos costó {fuzz[1]:.1f} s de CPU (límite {LIMITE_SEGUNDOS} s)"


def test_a_fuzz_lo_que_el_servidor_detecta_en_la_entrada_ya_no_se_detecta_en_la_salida(fuzz):
    detectadas = [(texto, salida) for texto, _, salida, _, _ in fuzz[0] if oraculo_detecta(texto)]
    assert len(detectadas) > TAMANO // 2, "el fuzz tiene que generar sobre todo entradas con secretos"
    fugas = [(texto, salida) for texto, salida in detectadas if salida is not None and oraculo_detecta(salida)]
    assert not fugas, (len(fugas), fugas[:5])


def test_b_corpus_ningun_fragmento_que_la_referencia_quitaba_aparece_ahora(corpus):
    fugas = []
    for caso in corpus:
        antes, ahora = _salida(referencia, caso["input"]), _salida(redact, caso["input"])
        if antes is None or ahora is None:
            continue
        fugas += [(caso["id"], f) for f in caso["must_remove"] if f not in antes and f in ahora]
    assert not fugas, fugas[:8]


def test_b_fuzz_ningun_secreto_que_la_referencia_quitaba_aparece_ahora(fuzz):
    fugas = []
    for texto, secretos, ahora, antes, _ in fuzz[0]:
        if antes is None or ahora is None:
            continue
        fugas += [(texto, s) for s in secretos if s not in antes and s in ahora]
    assert not fugas, (len(fugas), fugas[:5])


def test_el_fuzz_es_determinista_y_no_se_vuelve_trivial():
    assert _casos_fuzz() == _casos_fuzz()
    assert len({texto for texto, _ in _casos_fuzz()}) > TAMANO * 0.9


# ---------------------------------------------------------------------------------------------------------------------
# El comprobador del servidor vendorizado en `redact_comprobador.py` (la red de seguridad)
# ---------------------------------------------------------------------------------------------------------------------
def test_el_comprobador_vendorizado_es_la_copia_fijada_del_servidor():
    from fixtures.oraculo_privacidad import SERVIDOR
    contenido = (pathlib_ruta("redact_comprobador.py")).read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(contenido).hexdigest() == SERVIDOR["sha256"]


def pathlib_ruta(nombre):
    import pathlib
    return pathlib.Path(HERE) / nombre


@pytest.mark.parametrize("texto", [
    "localhost:5432:app:dbuser:hunter2xyz",                  # .pgpass
    "machine host login u password hunter2xyz",              # .netrc
    "docker login -u u -p hunter2xyz",
    "ENV DB_PASS hunter2xyz",
    "<meta name=\"csrf-token\" content=\"hunter2xyz\">",
])
def test_la_red_de_seguridad_cierra_lo_que_el_motor_propio_deja_pasar(texto):
    """El motor de asignaciones solo no cubre estas formas; con la red, la salida deja de detectarse y no lleva el secreto."""
    assert "hunter2xyz" in redact._asignaciones_para(texto, MARCA) or oraculo_detecta(redact._asignaciones_para(texto, MARCA))
    salida = redact.redactar_para(texto, MARCA)
    assert not oraculo_detecta(salida) and "hunter2xyz" not in salida, salida


def test_sin_el_comprobador_vendorizado_el_cliente_falla_cerrado(monkeypatch):
    monkeypatch.setattr(redact, "_COMPROBADOR", None)
    monkeypatch.setitem(redact.__dict__, "__file__", os.path.join(HERE, "no-existe", "redact.py"))
    with pytest.raises(redact.RedaccionInvalida) as error:
        redact.redactar_para("password=hunter2xyz", MARCA)
    assert error.value.codigo == "comprobador_ausente"


# ---------------------------------------------------------------------------------------------------------------------
# Propiedad (c), regla estructural: el comprobador del servidor sobre la entrada ORIGINAL
# ---------------------------------------------------------------------------------------------------------------------
def test_c_corpus_si_el_servidor_rechaza_u_oculta_la_entrada_redactar_para_falla_cerrado_y_solo_entonces(corpus):
    incumplidos, de_mas = [], []
    for caso in corpus:
        rechazo, oculta = _servidor_rechaza(caso["input"])
        codigo = _codigo(redact, caso["input"])
        if (rechazo or oculta) and codigo is None:
            incumplidos.append((caso["id"], rechazo, oculta))
        if codigo in (rechazo, "bloque_privado") and not (rechazo or oculta) and codigo is not None:
            de_mas.append((caso["id"], codigo))
    assert not incumplidos, incumplidos[:8]
    assert not de_mas, de_mas[:8]


def test_c_fuzz_si_el_servidor_rechaza_u_oculta_la_entrada_redactar_para_falla_cerrado_y_solo_entonces(fuzz):
    incumplidos, de_mas = [], []
    for texto, _, _, _, codigo in fuzz[0]:
        rechazo, oculta = _servidor_rechaza(texto)
        if (rechazo or oculta) and codigo is None:
            incumplidos.append((texto[:120], rechazo, oculta))
        # falla cerrado por la regla (i) o (ii) solo si el servidor rechaza u oculta: nunca algo que acepta sin ocultar nada
        if codigo in ("bloque_privado",) and not oculta and rechazo is None:
            de_mas.append((texto[:120], codigo))
    assert not incumplidos, (len(incumplidos), incumplidos[:5])
    assert not de_mas, (len(de_mas), de_mas[:5])


def test_c_el_fuzz_tiene_entradas_rechazadas_u_ocultas_por_el_servidor_y_otras_que_acepta(fuzz):
    estados = [bool(_servidor_rechaza(texto)[0] or _servidor_rechaza(texto)[1]) for texto, *_ in fuzz[0][:2000]]
    assert any(estados) and not all(estados)


def test_c_fuzz_marcadores_y_bloques_private_contiguos():
    rng = random.Random(SEMILLA)
    for _ in range(256):
        partes = [rng.choice([MARCA, f"<private>{_secreto(rng)}</private>"]) for _ in range(rng.randint(2, 8))]
        texto = "password=" + "".join(partes)
        texto = rng.choice([texto, texto + " tail", json.dumps({"note": texto})])
        rechazo, oculta = _servidor_rechaza(texto)
        assert bool(_codigo(redact, texto)) == bool(rechazo or oculta), texto
