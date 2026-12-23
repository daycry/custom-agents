#!/usr/bin/env python3
"""Un valor sin comillas no absorbe la cabecera de OTRA asignacion sensible (CWE-532).

`set -gx API_TOKEN password="hunter2xyz"`: el valor sin comillas de `API_TOKEN` llegaba hasta la comilla y se
consumia entero, asi que `password` (que empieza dentro del valor consumido) se saltaba y su secreto salia. La regla
es general: un valor sin comillas se acorta en la cabecera de la siguiente asignacion sensible, que se analiza sola.
Tambien se comprueban las formas cercanas (XML con atributos intermedios, CDATA, hijo `<value>`, `Env:\\NOMBRE`,
separadores Unicode, `set -x nombre v`, etiqueta autocerrada con texto) y que el coste sigue siendo lineal.
"""
import importlib.util
import itertools
import os
import sys
import time

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("redact_anidada", os.path.join(HERE, "redact.py"))
redact = importlib.util.module_from_spec(_spec)
sys.modules["redact_anidada"] = redact
_spec.loader.exec_module(redact)

MARCADOR = "[REDACTADO]"
SECRETO = "hunter2xyz"

REPRODUCCIONES = [
    'set -gx API_TOKEN password="hunter2xyz"',
    'set -x API_TOKEN token: hunter2xyz',
    "os.environ['DB_PASS'] = password: hunter2xyz",
    'Set-Item Env:API_TOKEN api_key="hunter2xyz"',
    'password=${PW}api_key="hunter2xyz"',
    'DB_PASS=token: hunter2xyz',          # el caso generico antiguo
]

VARIANTES = [
    '<add key="DB_PASS" xdt:Transform="Replace" value="hunter2xyz"/>',
    '<add key="DB_PASS" xdt:Locator="Match(key)" xdt:Transform="SetAttributes" value="hunter2xyz"/>',
    '<password><![CDATA[hunter2xyz]]></password>',
    '<password><![CDATA[hunter2xyz',                        # CDATA sin cerrar: todo el resto es el valor
    '<property name="password"><value>hunter2xyz</value></property>',
    '<property name="password">\n  <value>hunter2xyz</value>\n</property>',
    "Set-Item Env:\\SECRET_KEY 'hunter2xyz'",
    "Set-Item Env:/SECRET_KEY 'hunter2xyz'",
    "os.environ['DB_PASS'] ﹦ 'hunter2xyz'",
    "os.environ['DB_PASS'] ＝ 'hunter2xyz'",
    "os.environ['DB_PASS'] += 'hunter2xyz'",
    'set -x api_token hunter2xyz',
    'set -gx api_token hunter2xyz',
    '<entry key="api_token" />hunter2xyz</entry>',
]


def limpio(texto):
    return redact.redactar_para(texto, MARCADOR)


@pytest.mark.parametrize("texto", REPRODUCCIONES + VARIANTES)
def test_el_secreto_no_sale_en_ninguna_forma_pegada_ni_cercana(texto):
    salida = limpio(texto)
    assert SECRETO not in salida, (texto, salida)
    assert MARCADOR in salida


def test_el_valor_exterior_se_sustituye_entero_y_el_secreto_anidado_tambien():
    # Como el servidor (corpus 5443126): el exterior llega a su fin natural y el valor de la cabecera anidada se analiza aparte.
    assert limpio('set -x API_TOKEN token: hunter2xyz') == 'set -x API_TOKEN ' + MARCADOR + ' ' + MARCADOR
    # una cadena pegada al valor forma parte de él (como en el corpus `pasted-*`): todo hasta el separador sale
    assert limpio('password=${PW}api_key="hunter2xyz"') == 'password=' + MARCADOR
    assert limpio('DB_PASS=token: hunter2xyz') == 'DB_PASS=' + MARCADOR + ' ' + MARCADOR


# fix2: una cabecera que empieza en el valor, o pegada a caracteres de nombre, es parte del SECRETO del exterior.
PEGADAS = [
    ("PASSWORD=SuperSecret=", ["SuperSecret"]),
    ("export GITHUB_TOKEN=ghx_Abcdef123456MySecret=", ["Abcdef123456MySecret"]),
    ("auth_token=AbCdEf123Token=", ["AbCdEf123"]),
    ("DB_PASS=p4ss-key=", ["p4ss"]),
    ("DB_PASS=a1b2c3d4e5_token= more", ["a1b2c3d4e5"]),
    ("password: Winter2024-pass:x", ["Winter2024"]),
    ("SECRET_KEY=django-insecure-abc123secret_key=zz", ["django-insecure", "abc123"]),
    ("SESSION_SECRET=Zm9vYmFyYmF6apiKey=", ["Zm9vYmFyYmF6"]),
    ("PASSWORD=Sup3rS3cret.password=changeme", ["Sup3rS3cret"]),
    ("API_KEY=x9Kq2LmZpA8_token=", ["x9Kq2LmZpA8"]),
    ("export DB_PASSWORD=R3dis_Pass:2024", ["R3dis"]),
    ("password=hunter2xyz.token=abc", ["hunter2xyz"]),
    ("password=p@ss.w0rd_secret=[REDACTED]", ["p@ss"]),
]


@pytest.mark.parametrize("texto,secretos", PEGADAS, ids=[caso[0] for caso in PEGADAS])
def test_una_cabecera_pegada_al_valor_no_deja_salir_el_secreto_del_exterior(texto, secretos):
    salida = limpio(texto)
    assert not [secreto for secreto in secretos if secreto in salida], salida


def test_un_valor_sin_comillas_que_no_contiene_otra_cabecera_se_sigue_sustituyendo_entero():
    assert limpio("DB_PASS=abc123xyz") == "DB_PASS=" + MARCADOR
    assert limpio("set -x API_TOKEN abc123xyz") == "set -x API_TOKEN " + MARCADOR


def test_la_prosa_con_set_y_nombres_en_minuscula_sin_bandera_no_se_toca():
    texto = "to set token value x in the console"
    assert limpio(texto) == texto


# --- fuzz diferencial determinista: cualquier asignacion sensible pegada tras otra deja el secreto fuera ---
EXTERIORES = [
    "{n}={v}", "export {n}={v}", "{n}: {v}", "set -gx {n} {v}", "set -x {n} {v}", "os.environ['{n}'] = {v}",
    "Set-Item Env:{n} {v}", "setenv {n} {v}", "{n} = {v}", "--{n}={v}",
]
NOMBRES_EXTERIORES = ["API_TOKEN", "DB_PASS", "password", "SECRET_KEY", "auth_token"]
INTERIORES = [
    'password="{s}"', "password='{s}'", "token: {s}", "api_key={s}", 'api_key="{s}"', "secret={s}", "DB_PASS={s}",
    "authorization: {s}", "client_secret={s}", "${{PW}}api_key={s}", "${{PW}}password: {s}",
]
CONECTORES = ["", " ", "\t", ";", ",", "&"]


def test_para_cualquier_asignacion_sensible_pegada_tras_otra_el_secreto_nunca_sale():
    fallos = []
    for exterior, nombre, interior, conector in itertools.product(EXTERIORES, NOMBRES_EXTERIORES, INTERIORES, CONECTORES):
        valor = interior.format(s=SECRETO)
        # El secreto del interior tiene que quedar fuera aunque el exterior lo trate como valor propio o no.
        texto = exterior.format(n=nombre, v="pre" + conector + valor if conector else valor)
        salida = limpio(texto)
        if SECRETO in salida:
            fallos.append((texto, salida))
    assert not fallos, fallos[:5]


PREFIJOS_SECRETOS = ["", "-", ".", "_"]


def test_un_prefijo_secreto_pegado_a_la_cabecera_anidada_nunca_sale():
    """Diferencial contra el comportamiento que ya redactaba (66f4c31): un valor sin comillas llegaba a su fin natural, así que
    el prefijo secreto pegado a otra cabecera (separador vacío, `-`, `.` o `_`) no puede salir por ver una cabecera dentro."""
    fallos = []
    for exterior, nombre, interior, union in itertools.product(EXTERIORES, NOMBRES_EXTERIORES, INTERIORES, PREFIJOS_SECRETOS):
        if exterior.startswith("setenv") and nombre.islower():
            continue        # `setenv nombre v` solo se trata con el nombre en mayúsculas (la prosa conserva sus palabras)
        valor = "PrefijoSecreto" + union + interior.format(s=SECRETO)
        texto = exterior.format(n=nombre, v=valor)
        salida = limpio(texto)
        # Con separador vacío la palabra pegada (`PrefijoSecretopassword`) ya no es un nombre sensible y su valor entrecomillado
        # no es un secreto por nombre: solo se exige que el prefijo, que era parte del valor exterior, no salga.
        if "PrefijoSecreto" in salida or (union and SECRETO in salida):
            fallos.append((texto, salida))
    assert not fallos, fallos[:5]


def test_tres_asignaciones_encadenadas_dejan_los_tres_valores_fuera():
    for texto in ('set -x API_TOKEN password="s1xxxxxx"api_key="s2xxxxxx"secret=s3xxxxxx',
                  'DB_PASS=token: s1xxxxxx secret: s2xxxxxx password=s3xxxxxx'):
        salida = limpio(texto)
        assert not any(f"s{i}xxxxxx" in salida for i in (1, 2, 3)), salida


# --- coste: el valor acortado no hace cuadratica la busqueda de su fin ---
def _cpu(texto):
    mejor = None
    for _ in range(3):
        inicio = time.process_time()
        limpio(texto)
        mejor = min(mejor, time.process_time() - inicio) if mejor is not None else time.process_time() - inicio
    return mejor


@pytest.mark.serie
@pytest.mark.parametrize("base", [
    "password=${PW}api_key=", "set -x API_TOKEN password=", "DB_TOKEN=", "token=",
    'key="password" ',                                      # `_FORMA_XML_AJUSTE_RE`: atributos intermedios sin acotar (CWE-1333)
    '<add key="password" a="1" ', '<password><![CDATA[', '<property name="password"><value ', "set -x ",
    "Set-Item Env:", "os.environ['A'] ", 'name="password" xdt:a="1" ',
    "password=$(cat ", 'password=a"b ', 'password=${X}a"b"c', "password=`x "])    # sustitución de comando y cadena pegada
def test_el_coste_de_las_cabeceras_pegadas_es_lineal(base):
    chico, grande = _cpu(base * 4000), _cpu(base * 16000)
    # x4 de entrada: lineal da ~4; cuadratico, ~16. Con suelo de 50 ms y margen amplio para una maquina cargada.
    assert grande < 9 * max(chico, 0.05), (base, chico, grande)
