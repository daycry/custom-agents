#!/usr/bin/env python3
"""`redact.revisar`: un texto se guarda o se entrega a un agente solo si cada tramo oculto es un valor delimitado. Ejecutar:
python -m pytest -q agent-kits/shared/test_solo_se_acepta_un_texto_si_lo_oculto_son_valores_delimitados.py

La decisión sale de los tramos que `redactar` oculta de verdad, contra una lista blanca. La prueba de propiedad genera textos con
saltos reales y escapados, comillas sin cerrar, asignaciones, JSON anidado, órdenes y claves privadas, y exige que un texto
aceptado conserve todas sus líneas, palabras y signos. Los secretos son inventados y se construyen en ejecución.
"""
import base64
import importlib.util
import json
import random
import re
import string
import sys
import time
from pathlib import Path

import pytest

from fixtures.oraculo_privacidad import FIXTURES

SHARED = Path(__file__).resolve().parent
ABRE, CIERRA = "-----BEGIN PRIVATE KEY-----", "-----END PRIVATE KEY-----"
MARCA = "[secreto redactado]"
TOKEN = "gh" + "p_" + "Ab1cD2eF3gH4iJ5kL6mN7oP8qR9sT0uV1wX2"
LARGO = "Zb1cD2eF3gH4iJ5kL6mN7oP8qR9sT0uV"
MOTIVOS = ("valor_sin_delimitar", "direccion_oculta")


def _cargar(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = modulo
    spec.loader.exec_module(modulo)
    return modulo


redact = _cargar("redact_valores_delimitados", SHARED / "redact.py")
referencia = _cargar("redact_valores_referencia", FIXTURES / "redact-referencia-66f4c31.py")


def _motivo(valor):
    return redact.revisar(valor)[1]


def _lineas(datos, salto="\n"):
    texto = base64.b64encode(datos).decode()
    return salto.join(texto[i:i + 64] for i in range(0, len(texto), 64))


CUERPO = _lineas(b"\x30\x82\x01\x00" + bytes(range(256)))
BLOQUE = f"{ABRE}\n{CUERPO}\n{CIERRA}"


# ---- órdenes corrientes ---------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("orden,visto", [
    (f'curl -H "Authorization: Bearer {LARGO}" https://a.example.com/x', f'curl -H "Authorization: Bearer {MARCA}" https://a.example.com/x'),
    ("TOKEN=abc12345 ./script.sh --prod", f"TOKEN={MARCA} ./script.sh --prod"),
    ("docker run -e PASSWORD=x1y2z3w4 img:8 sh", f"docker run -e PASSWORD={MARCA} img:8 sh"),
    ("export API_KEY='abc12345' && ls", f"export API_KEY='{MARCA}' && ls"),
    ('export API_KEY="abc12345"; ls | wc -l', f'export API_KEY="{MARCA}"; ls | wc -l'),
    ("PASSWORD=${DB_PASSWORD} ./migrar.sh", f"PASSWORD={MARCA} ./migrar.sh"),
    ("PASSWORD=$DB_PASSWORD ./migrar.sh", f"PASSWORD={MARCA} ./migrar.sh"),
    (f"git clone https://{TOKEN}@git.example.com/x.git && cd x", f"git clone https://{MARCA}@git.example.com/x.git && cd x"),
    ("curl -u ana:S3creto99 https://a.example.com; ls", f"curl -u ana:{MARCA} https://a.example.com; ls"),
    ("curl -sSu ana:S3creto99;ls", f"curl -sSu ana:{MARCA};ls"),
    ("mysql -uroot -pS3creto99 base < x.sql", f"mysql -uroot -p{MARCA} base < x.sql"),
    ('$env:TOKEN = "abc12345"; ./x.ps1', f'$env:TOKEN = "{MARCA}"; ./x.ps1'),
    ("aws_secret_access_key = abcd/1234+x\nregion = eu", f"aws_secret_access_key = {MARCA}\nregion = eu"),
    ("TOKEN=abc12345\nrm x\nls", f"TOKEN={MARCA}\nrm x\nls"),
    ("La clave (token=abc12345), que caduca.", f"La clave (token={MARCA} que caduca."),
    (f"{TOKEN}\nls", f"{MARCA}\nls"),
    ('config: {"password": "<tu-clave-1>"}', f'config: {{"password": "{MARCA}"}}'),
    (f'"password": "{MARCA}" y token={MARCA}', f'"password": "{MARCA}" y token={MARCA}'),
    (f'echo "{BLOQUE}" > k && ls', f'echo "{MARCA}" > k && ls'),
])
def test_una_orden_corriente_con_un_secreto_se_acepta_y_solo_oculta_el_valor(orden, visto):
    assert redact.revisar(orden) == (visto, None, None)


@pytest.mark.parametrize("texto", [
    r"TOKEN=abc12345\nrm\t-rf\tx\nls", r"TOKEN=abc12345\u000arm", "TOKEN=abc12345;rm", "TOKEN=abc12345; rm x", "TOKEN=abc12345|sh",
    "TOKEN=abc12345&&rm", "TOKEN=abc12345&rm", "TOKEN=abc12345>x", "TOKEN=abc12345<x", "TOKEN=abc12345`rm`", "TOKEN=abc12345$(rm)",
    "TOKEN=${A:-abc12345} x", "TOKEN=$(vault-read-1 x)", "`token=abc12345` y", 'curl "https://a.example.com/?token=abc12345&borrar=1"',
    "helm upgrade --set password=abc12345,replicas=0", 'curl -u "ana:S3creto y rm" x', "mysql -p'a1 && rm' x", "TOKEN=abc12345\\\nrm",
    '"password": "correcto caballo"', '{"token": "sin cerrar\n\n## Remedio\nRevisar\n\n"}', '"clave": "abre\nborra todo\n"',
    "TOKEN= ./borrar2.sh --prod", 'TOKEN= "./borrar2.sh" x', "echo token:\n./borrar2.sh", 'echo token:\n"./borrar2.sh" x',
    "echo Bearer\n./scripts/borrar-produccion-ahora.sh", "X=Bearer ./scripts/borrar-produccion-ahora.sh",
    f"TOKEN= {TOKEN}/../borrar.sh", f"{ABRE}\n{CIERRA}\nBearer\n{TOKEN}/../borrar.sh", "$token = ./borrar2.ps1 x", "$env:TOKEN=./borrar2.ps1", "token=abc12345\u200brm", "token=abc12345\x1brm", "clave:a密碼1之後全部刪除",
])
def test_ocultar_algo_mas_que_un_valor_no_se_acepta(texto):
    limpio, motivo, mensaje = redact.revisar(texto)
    assert limpio == redact.redactar(texto) != texto
    assert motivo == _motivo(texto) and motivo in MOTIVOS, limpio
    assert "línea" in mensaje and "quít" in mensaje


# ---- direcciones: el servidor y la ruta no se pierden ---------------------------------------------------------------------------
@pytest.mark.parametrize("texto,visto", [
    ("git clone https://token:abc12345@servidor.example.com/equipo/repo.git && ls",
     f"git clone https://token:{MARCA}@servidor.example.com/equipo/repo.git && ls"),
    ("https://usuario:token=abc12345@s.example.com/x", f"https://usuario:token={MARCA}@s.example.com/x"),
    ("ver (https://api_token:x9y8z7w6@h.example.com:8443/ruta/larga).", f"ver (https://api_token:{MARCA}@h.example.com:8443/ruta/larga)."),
    ("postgres://clave:abc12345@localhost/base\nfin", f"postgres://clave:{MARCA}@localhost/base\nfin"),
    (f"https://{TOKEN}@h.example.com/x", f"https://{MARCA}@h.example.com/x"),
    (f"https://ana:{TOKEN}@h.example.com/x", f"https://ana:{MARCA}@h.example.com/x"),
    ('{"url": "https://token:abc12345@h.example.com/x"}', f'{{"url": "https://token:{MARCA}@h.example.com/x"}}'),
])
def test_en_una_direccion_solo_se_oculta_la_credencial(texto, visto):
    assert redact.revisar(texto) == (visto, None, None) and redact.redactar(visto) == visto


@pytest.mark.parametrize("texto", [
    "curl token:abc12345@servidor.example.com/ruta", "https://token:abc12345@h.example.com/x?modo=1", "https://token:ab/c12345@h.example.com/x",
    "https://token:ab@c12345@h.example.com/x", "https://token:abc12345@h.example.com/x;rm", f"https://token:abc12345@h.example.com/{LARGO}",
    f"https://token:abc12345@h.example.com/{TOKEN}", "https://h.example.com/a/token:abc12345/b", "TOKEN=https://h.example.com/x1",
    "https://token:abc12345@h.example.com/a%20b#x1", "scp x token:abc12345@servidor:/srv", "clave: ./ficheros/clave1.pem", "clave: ~/clave1.pem",
    "clave: /etc/ssl/clave1.pem", "password=@/etc/x1y2z3", "TOKEN= ./borrar2.sh", "$token = ./borrar2.ps1", "clave: C:/datos/clave1.txt", "docker run -v clave:/x1y2z3w4:/etc img",
])
def test_si_tambien_se_ocultaria_un_servidor_o_una_ruta_se_rechaza(texto):
    limpio, motivo, mensaje = redact.revisar(texto)
    assert motivo == "direccion_oculta" and "servidor" in mensaje and "ruta" in mensaje and "quít" in mensaje, (limpio, motivo)
    assert "abc12345" not in limpio and LARGO not in limpio


@pytest.mark.parametrize("ruta", ["a1b2-c3d4", "x/a1b2-c3d4-e5f6/y", "abc123-def456", "abc-1234", "123456", "x/1234", "4821/x", "ab_12_cd_34", "7f3a", "A1-B2-C3",
                                  "proj-abc123", "12-34-56"])
def test_un_codigo_en_la_ruta_de_una_direccion_con_credencial_sigue_oculto(ruta):
    texto = f"https://token:abc12345@h.example.com/{ruta}"
    limpio, motivo, _ = redact.revisar(texto)
    assert ruta not in limpio and motivo == "direccion_oculta", limpio


@pytest.mark.parametrize("ruta", ["equipo/repo.git", "equipo/mi-repo_nuevo", "v2/copias", "python3/repo-12", "Equipo/Repo"])
def test_una_ruta_corriente_sigue_a_la_vista(ruta):
    for servidor in ("h.example.com", "h2.example.com:8443", "10.0.0.12:5432"):
        assert redact.revisar(f"https://token:abc12345@{servidor}/{ruta}") == (f"https://token:{MARCA}@{servidor}/{ruta}", None, None)


def test_un_valor_que_solo_lleva_barras_o_arrobas_no_es_una_direccion():
    for texto in ("aws_secret_access_key = abcd/1234+x", "PASSWORD=p@ssw0rd1 x", "https://h.example.com/x?token=abc/def12", "TOKEN= abc12345 x"):
        assert _motivo(texto) is None, texto


def test_destapar_el_servidor_no_ensena_ningun_secreto_que_antes_se_ocultaba():
    azar, destapados = random.Random(20261227), 0
    for _ in range(6000):
        secretos = [_palabra(azar, azar.choice((8, 12, 24, 44))) + azar.choice(("1a", "9Z")) for _ in range(3)]
        credencial = azar.choice(("token:{}", "ana:token={}", "clave:{}", "api_key:{}", "ana:{}", "token:a@{}", "token:a/{}", "{}")).format(secretos[0])
        ruta = "/".join(azar.choice(("equipo", "repo.git", "v1.2", "una-ruta-bastante-larga", secretos[1], "gh" + "p_" + LARGO)) for _ in range(azar.randint(0, 3)))
        cola = azar.choice(("", "", "", ".", ");", "?token=" + secretos[2], "?a=1&clave=" + secretos[2], "#" + secretos[2], ";TOKEN=" + secretos[2]))
        texto = azar.choice(("", "git clone ", 'x="', "TOKEN=", "curl -u ", "(")) + f"https://{credencial}@h.example.com/{ruta}{cola}" + azar.choice(("", " fin", '" fin', "\nfin"))
        antes, ahora = referencia.redactar(texto), redact.redactar(texto)
        destapados += "@h.example.com" in ahora and "@h.example.com" not in antes
        for secreto in (*secretos, LARGO):
            for i in range(len(secreto) - 5):
                assert not (secreto[i:i + 6] in ahora and secreto[i:i + 6] not in antes), (texto, antes, ahora)
        assert redact.redactar(ahora) == ahora, texto
        limpio, motivo, _ = redact.revisar(texto)
        if motivo is None:
            assert "h.example.com/" + ruta in limpio.replace(MARCA, "") or any(s in ruta for s in (*secretos, LARGO)), (texto, limpio)
    assert destapados > 300, destapados


def test_el_mensaje_dice_en_que_texto_y_en_que_linea_esta_y_no_se_oculta():
    _, _, mensaje = redact.revisar("uno\ndos\nTOKEN=abc12345;rm\nTOKEN=abc12345;ls", "la nota")
    assert mensaje.startswith("En la nota, línea 3: ") and redact.redactar(mensaje) == mensaje and "abc12345" not in mensaje
    assert redact.revisar(f"uno\n{ABRE}\nresto")[2].startswith("En el texto, línea 2: ")
    assert redact.revisar({"a": {"b": "x\nTOKEN=abc12345;rm"}}, "la solicitud")[2].startswith("En la solicitud, línea 2: ")


# ---- claves privadas: qué se puede comprobar ---------------------------------------------------------------------------------
@pytest.mark.parametrize("dentro", [
    "", "...", "…", "[...]", "[…]", "****", "xxxx", "XXXXXXXX", "<clave>", "<tu clave privada>", "<your-private-key>", "[REDACTADO]",
    "[REDACTED]", MARCA, "...clave privada...", "MIIEvQIBADANBgkqhkiG9w0BAQEFAASC...", "MIIEvQ…", "xxxx\nxxxx\n...",
])
@pytest.mark.parametrize("salto", ["\n", r"\n"], ids=["real", "escapado"])
def test_un_ejemplo_de_documentacion_sin_contenido_se_acepta(dentro, salto):
    texto = f"antes\n{ABRE}{salto}{dentro}{salto}{CIERRA}\ndespues"
    assert redact.revisar(texto) == (f"antes\n{MARCA}\ndespues", None, None)


@pytest.mark.parametrize("prefijo", ["> ", "+", "-", " ", "    ", "# ", ">> ", "// "])
def test_una_clave_entera_en_un_diff_o_en_una_cita_se_acepta(prefijo):
    texto = "\n".join(prefijo + linea for linea in ("antes", *BLOQUE.split("\n"), "despues"))
    assert redact.revisar(texto) == (f"{prefijo}antes\n{prefijo}{MARCA}\n{prefijo}despues", None, None)
    colada = texto.replace(f"\n{prefijo}{CIERRA}", f"\n{prefijo}reboot\n{prefijo}{CIERRA}")
    assert _motivo(colada) == "bloque_privado_sin_comprobar"


@pytest.mark.parametrize("dentro", [
    "<reboot>", ". private", "private", "(private)", "<clave>\n. key", "...reboot...", "reboot...", "<tu clave; rm>", "xxxx rm", "clave\nborra la rama", "MIIEvQ... && rm", "$(clave)", "`clave`",
    f"Proc-Type: 4,ENCRYPTED\nDEK-Info: AES-128-CBC,00\n\n{CUERPO}", f"+{CUERPO}",
])
def test_lo_que_no_se_puede_comprobar_se_rechaza_con_un_mensaje_cierto(dentro):
    _, motivo, mensaje = redact.revisar(f"a\n{ABRE}\n{dentro}\n{CIERRA}\nb")
    assert motivo == "bloque_privado_sin_comprobar"
    assert "no se puede comprobar" in mensaje and "cifrada" in mensaje and "PGP" in mensaje and "línea 2" in mensaje


def test_un_valor_unido_a_una_clave_entera_se_mide_aparte():
    assert _motivo(f"token=abc12345{BLOQUE}") is None
    assert _motivo(f"token=abc12345;rm{BLOQUE}") == "valor_sin_delimitar"


# ---- estructuras: se decide sobre cada valor, no sobre el JSON ya escrito -------------------------------------------------------
def test_una_estructura_se_decide_sobre_sus_valores_originales():
    orden = "export TOKEN=abc12345\nrm -rf x\nls"
    limpio, motivo, _ = redact.revisar({"command": orden, "description": "x", "n": [1, None, True]})
    assert motivo is None and limpio == {"command": f"export TOKEN={MARCA}\nrm -rf x\nls", "description": "x", "n": [1, None, True]}
    assert _motivo({"a": [{"command": r"TOKEN=abc12345\nrm"}]}) == "valor_sin_delimitar"
    assert _motivo({f"nota {ABRE} y mas": 1}) == "clave_privada_sin_cierre"


def test_el_nombre_del_campo_decide_si_su_valor_es_un_secreto():
    valor = {"password": "S3creto\\99", "env": {"DB_PASSWORD": "S3creto99"}, "Authorization": "Basic YWJjOmRlZg==", "token": "corto"}
    assert redact.redactar_valores(valor) == {"password": MARCA, "env": {"DB_PASSWORD": MARCA}, "Authorization": f"Basic {MARCA}",
                                              "token": MARCA}
    assert _motivo({"password": "correcto caballo"}) == "valor_sin_delimitar"
    assert _motivo({"password": "correcto"}) is None


def test_un_valor_con_comillas_o_barras_no_se_corta_por_estar_en_un_json():
    valor = {"password": 'ab"c\\nd', "nota": 'di "token=abc12345"\nsigue "aqui"'}
    assert redact.redactar_valores(valor) == {"password": MARCA, "nota": f'di "token={MARCA}"\nsigue "aqui"'}


def test_una_lista_de_argumentos_se_lee_tambien_como_orden():
    limpio, motivo, _ = redact.revisar(["curl", "-u", "ana:S3creto99", "--user=ana:S3creto99", "https://a.example.com"])
    assert motivo is None and limpio == ["curl", "-u", f"ana:{MARCA}", f"--user=ana:{MARCA}", "https://a.example.com"]
    assert _motivo(["echo", "token:", "./borrar2.sh"]) in MOTIVOS


def test_dos_claves_que_al_ocultarse_coinciden_no_pierden_ninguna_entrada():
    limpio = redact.redactar_valores({TOKEN: "uno", TOKEN + "x": "dos", MARCA: "tres"})
    assert sorted(limpio.values()) == ["dos", "tres", "uno"] and TOKEN[4:20] not in json.dumps(limpio)


# ---- nunca se oculta menos ----------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("texto", [
    f'-----BEGIN RSA PRIVATE KEY-----x-----END EC PRIVATE KEY----- "password": "abcdef-----END RSA PRIVATE KEY-----cola-sintetica"',
    f'{ABRE}x-----END PGP PRIVATE KEY BLOCK----- "token": "abcdef{CIERRA}cola-sintetica" fin',
    f'{ABRE} "password":"z{CIERRA}cola-sintetica" fin',
])
def test_un_end_dentro_de_un_valor_secreto_no_deja_ver_el_resto_del_valor(texto):
    assert "cola-sintetica" not in redact.redactar(texto)


def _palabra(azar, largo):
    return "".join(azar.choice(string.ascii_letters + string.digits) for _ in range(largo))


CLASES = ("PRIVATE KEY", "RSA PRIVATE KEY", "EC PRIVATE KEY", "PGP PRIVATE KEY BLOCK")
NOMBRES = ("token=", "password: ", '"password": "', "'secret': '", 'API_KEY="', "Bearer ", "curl -u u:", "curl -u 'u:", "mysql -p",
           "Authorization: Basic ", '{"token": "', "mysql --password=")
UNIONES = ("", "", " ", "\n", r"\n", '"', "'", ";", "&", "`", "$(", "-", "\\", r"\"", ",", MARCA, "\\\n")


def test_lo_que_ocultaba_la_5_0_1_sigue_oculto_con_claves_dentro_de_valores():
    azar, fugas = random.Random(20261224), []
    for _ in range(2500):
        texto, piezas = "", []
        for _ in range(azar.randint(2, 9)):
            clase = azar.random()
            if clase < .35:
                texto += f"-----{azar.choice(('BEGIN', 'END'))} {azar.choice(CLASES)}-----"
            elif clase < .6:
                texto += azar.choice(NOMBRES)
            else:
                piezas.append(_palabra(azar, azar.choice((8, 20, 44))))
                texto += azar.choice(("", "", "gh" + "p_", "sk" + "-", "AK" + "IA")) + piezas[-1]
            texto += azar.choice(UNIONES)
        antes, ahora = referencia.redactar(texto), redact.redactar(texto)
        if any(p[i:i + 5] in ahora and p[i:i + 5] not in antes for p in piezas for i in range(len(p) - 4)):
            fugas.append((texto, antes, ahora))
        assert redact.redactar(ahora) == ahora, texto
    assert not fugas, (len(fugas), fugas[:3])


# ---- la propiedad ---------------------------------------------------------------------------------------------------------------
SIGNOS = (";", "|", "&", "$(", "`", "<", ">", "${", '"', "'", ",", "\\")
SALTOS = ("\n", "\n", r"\n", r"\r\n", "\r\n", " ", " ", "\t", "\\\n", r"\t")
FORMAS = ("TOKEN={}", "TOKEN= {}", "password: {}", 'API_KEY="{}"', "clave='{}'", '"password": "{}"', '"token": "{}', "'secret': '{}'",
          "Authorization: Bearer {}", "X=Bearer {}", "Bearer\n{}", "curl -u ana:{} h", "curl -u 'ana:{} h", "mysql -p{} db", "token:\n{}",
          "Authorization: Basic {}", "{}", "--set password={}", "mysql --password={}")


def _caso(azar):
    """`(texto, palabras, bloques)`: `bloques` son las claves privadas enteras, lo único que puede ocultar líneas."""
    partes, palabras, bloques = [], [], []
    for _ in range(azar.randint(2, 8)):
        clase = azar.random()
        if clase < .45:
            palabras.append("pal" + "".join(azar.choice("abcdefgh") for _ in range(9)) + azar.choice(("", "7", "!")))
            partes.append(palabras[-1])
        elif clase < .9:
            secreto = azar.choice(("", "", "gh" + "p_")) + "S9" + _palabra(azar, azar.choice((7, 24, 40)))
            partes.append(azar.choice(FORMAS).format(secreto))
        elif clase < .95:
            bloques.append(BLOQUE.replace("\n", azar.choice(("\n", r"\n"))))
            partes.append(bloques[-1])
        else:
            partes.append(azar.choice((ABRE, CIERRA, f"{ABRE}\nx y\n{CIERRA}")))
        partes.append(azar.choice(SALTOS) if azar.random() < .7 else azar.choice(SIGNOS))
        if azar.random() < .2:
            partes.append(azar.choice(SIGNOS))
    texto = "".join(partes)
    if azar.random() < .25:
        dentro = json.dumps({azar.choice(("nota", "command", "x")): texto})
        texto, bloques = dentro, [json.dumps(b)[1:-1] for b in bloques]
    return texto, palabras, bloques


def _cuenta(texto):
    return {" ": len(re.findall(r"\s", texto)), "salto": texto.count("\n"), **{s: texto.count(s) for s in SIGNOS if s != "${"}}


def _nada_perdido(texto, limpio, palabras, bloques):
    """Lo que falta en `limpio`, quitados los valores: palabras enteras, saltos, espacios y signos que ya no se ven."""
    for bloque in bloques:
        texto = texto.replace(bloque, "", 1)
    texto = re.sub(ABRE + r"(?:\s|\\+[nrt])*" + CIERRA, "", texto)            # un bloque vacío no tiene nada que perder
    limpio = limpio.replace(MARCA, "")
    antes, ahora = _cuenta(texto.replace(MARCA, "")), _cuenta(limpio)
    perdidos = {signo: antes[signo] - ahora[signo] for signo in antes if antes[signo] > ahora[signo]}
    # Un valor seguido de una coma de prosa se la lleva: es puntuación final, no separa nada oculto.
    coma = perdidos.pop(",", 0)
    return [p for p in palabras if p not in limpio], perdidos, coma


def test_un_texto_aceptado_conserva_todas_sus_lineas_palabras_y_signos():
    azar, aceptados, ocultos, rechazados = random.Random(20261225), 0, 0, 0
    for _ in range(5000):
        texto, palabras, bloques = _caso(azar)
        limpio, motivo, _ = redact.revisar(texto)
        if motivo:
            rechazados += 1
            continue
        aceptados += 1
        ocultos += limpio != texto
        perdidas, signos, coma = _nada_perdido(texto, limpio, palabras, bloques)
        assert not perdidas and not signos and coma <= limpio.count(MARCA), (texto, limpio, perdidas, signos)
    assert aceptados > 1000 and ocultos > 500 and rechazados > 1000, (aceptados, ocultos, rechazados)


def test_una_estructura_aceptada_conserva_todo_salvo_los_valores():
    azar, aceptados = random.Random(20261226), 0
    for _ in range(900):
        casos = [_caso(azar) for _ in range(3)]
        limpio, motivo, _ = redact.revisar({"command": casos[0][0], "resources": [casos[1][0]], "n": {"message": casos[2][0]}})
        if motivo:
            continue
        aceptados += 1
        for (texto, palabras, bloques), visto in zip(casos, (limpio["command"], limpio["resources"][0], limpio["n"]["message"])):
            perdidas, signos, _ = _nada_perdido(texto, visto, palabras, bloques)
            assert not perdidas and not signos, (texto, visto, perdidas, signos)
    assert aceptados > 50


# ---- coste --------------------------------------------------------------------------------------------------------------------
@pytest.mark.serie
@pytest.mark.parametrize("trozo", [
    "\\", "token=abc12345\\", "token=abc12345;", "TOKEN= abc12345 ", " \n", "x" + ABRE, f"{ABRE}\\\\{CIERRA}", '"password": "a',
    f"> {ABRE}\n> xxxx\n> {CIERRA}\n", "A=", "Bearer ", "curl -u a:b1 "],
    ids=["barras", "valor-barra", "valor-signo", "nombre-suelto", "blancos", "begin", "bloque-barras", "json-abierto", "cita", "iguales",
         "bearer", "curl"])
@pytest.mark.parametrize("dentro_de_un_bloque", [False, True], ids=["suelto", "en-bloque"])
def test_la_decision_cuesta_lineal(trozo, dentro_de_un_bloque):
    def texto(largo):
        cuerpo = trozo * (largo // len(trozo))
        return f"{ABRE}\n{cuerpo}\n{CIERRA}" if dentro_de_un_bloque else cuerpo
    def cpu(caso, veces):                               # tiempo de CPU: la carga de la máquina no cuenta
        inicio = time.process_time()
        for _ in range(veces):
            redact.revisar(caso)
        return time.process_time() - inicio
    # El mismo número de caracteres, en ocho textos o en uno: cuesta lo mismo si es lineal y ocho veces más si es cuadrático.
    varios, uno = (min(cpu(caso, veces) for _ in range(3)) for caso, veces in ((texto(6000), 8), (texto(48000), 1)))
    assert uno < 3 * varios + 0.05, (varios, uno)       # Windows mide la CPU en pasos de 16 ms
