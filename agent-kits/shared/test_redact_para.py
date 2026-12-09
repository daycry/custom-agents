#!/usr/bin/env python3
"""Tests de `redactar_para` y `redactar_estructura_para` (kairos-memory T-01/T-02, CA-19 y CA-29). Ejecutar:
python -m pytest -q agent-kits/shared/test_redact_para.py

La redacción por destino sustituye el valor COMPLETO, esquema incluido, por el marcador que acepta el
servidor de memoria (`[REDACTADO]`). La comprobación de fondo es la del servidor: el texto resultante
pasa por una copia vendorizada de sus reglas (`fixtures/redaction-server-copy.json`) sin que ninguna
detecte nada. Si el servidor redactara algo que el cliente dejó pasar, cambiaría el contenido después
de hashearlo y la escritura idempotente chocaría con `Conflicting event or version`.
"""
import copy
import hashlib
import importlib.util
import json
import os
import re
import time

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("redact_para", os.path.join(HERE, "redact.py"))
redact = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(redact)

MARCA = "[REDACTADO]"


# ---- copia vendorizada de las reglas del servidor -----------------------------------------------
with open(os.path.join(HERE, "fixtures", "redaction-server-copy.json"), encoding="utf-8") as _fh:
    SERVIDOR = json.load(_fh)


def _re(nombre):
    p = SERVIDOR["patrones"][nombre]
    return re.compile(p["patron"], re.IGNORECASE if "IGNORECASE" in p["flags"] else 0)


S_CANDIDATO, S_TAG = _re("_CANDIDATE"), _re("_TAG")
S_PEM_BEGIN = _re("_PEM_BEGIN")
S_PATRONES = [_re(n) for n in ("_PEM", "_OPENAI", "_AWS", "_BEARER", "_PROVIDER", "_JWT", "_DSN")]
S_NOMBRE, S_NOMBRES, S_SEGURO = _re("_SECRET_NAME"), _re("_NAMES"), _re("_SAFE_VALUE")


def _s_secret_name(clave):
    """Port de `secret_name` (repo knowledge-graphs, `server/memory_platform/privacy.py:29-31`)."""
    clave = re.sub(r"\\+u([0-9a-fA-F]{4})", lambda m: chr(int(m[1], 16)), clave)
    return bool(S_NOMBRE.search(re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", clave).replace(".", "_").replace("-", "_")))


def _s_asignacion_sensible(texto):
    """Port de la detección de `_assignments` (privacy.py:33-59): True si queda un valor no seguro tras
    un nombre de secreto, o una comilla sin cerrar (el servidor la rechaza con 422)."""
    for m in S_NOMBRES.finditer(texto):
        if not _s_secret_name(m[2]):
            continue
        begin = end = m.end()
        if re.match(r"""(?:\[(?:REDACTED|REDACTADO)\]|\$\{[A-Za-z_][A-Za-z0-9_]*\})(?=$|[\s,;&}\]"'])""",
                    texto[begin:], re.IGNORECASE):
            continue
        quote = re.match(r"""(\\*)(["'])""", texto[begin:])
        if quote:
            begin += len(quote[0])
            end = begin
            while end < len(texto):
                if texto[end] == quote[2]:
                    slashes, at = 0, end - 1
                    while at >= begin and texto[at] == "\\":
                        slashes, at = slashes + 1, at - 1
                    if slashes >= len(quote[1]) and (slashes - len(quote[1])) % (2 * (len(quote[1]) + 1)) == 0:
                        break
                end += 1
            if end == len(texto):
                return True
            end -= len(quote[1])
        else:
            while end < len(texto) and not re.match(r"""[\r\n&}\]"']""", texto[end]):
                end += 1
        if end > begin and not S_SEGURO.fullmatch(texto[begin:end]):
            return True
    return False


def servidor_detecta(texto):
    """True si alguna regla vendorizada del servidor vería algo sensible (o rechazaría) en `texto`."""
    if S_CANDIDATO.search(texto) or S_PEM_BEGIN.search(texto):
        return True
    if any(p.search(texto) for p in S_PATRONES):
        return True
    return _s_asignacion_sensible(texto)


def test_la_copia_vendorizada_cita_origen_y_fecha():
    assert SERVIDOR["origen"].startswith("repo knowledge-graphs, `server/memory_platform/privacy.py:")
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", SERVIDOR["fecha"])
    assert servidor_detecta("password=Sup3rS3cr3t!") and not servidor_detecta("password=[REDACTADO]")


# ---- CA-29: nombres de secreto y variantes -------------------------------------------------------
NOMBRES = ["password", "passwd", "pwd", "passphrase", "secret", "token", "credential", "credentials",
           "api_key", "apikey", "access_key", "access_key_id", "secret_access_key", "access_token",
           "client_secret", "private_key", "connection_string", "authorization", "cookie", "dsn",
           "pgpassword"]
SECRETO = "Sup3r-S3cr3t_Valor!9"


def _camel(nombre):
    trozos = nombre.split("_")
    return trozos[0] + "".join(t.capitalize() for t in trozos[1:])


def _variantes(nombre):
    """(id, texto) por cada forma en que el nombre aparece delante de un valor."""
    salida = [
        ("igual", f"{nombre}={SECRETO}"),
        ("dos-puntos", f"{nombre}: {SECRETO}"),
        ("mayusculas", f"{nombre.upper()}={SECRETO}"),
        ("sufijo", f"DB_{nombre.upper()}={SECRETO}"),
        ("json", '{"%s": "%s"}' % (nombre, SECRETO)),
        ("json-en-cadena", 'payload="{\\"%s\\": \\"%s\\"}"' % (nombre, SECRETO)),
        ("comilla-simple", f"{nombre} = '{SECRETO}'"),
        ("camel", f"db{_camel(nombre)[0].upper()}{_camel(nombre)[1:]}={SECRETO}"),
    ]
    if "_" in nombre:
        salida += [("punto", f"aws.{nombre.replace('_', '.')}={SECRETO}"),
                   ("guion", f"aws-{nombre.replace('_', '-')}: {SECRETO}"),
                   ("camel-solo", f"{_camel(nombre)}={SECRETO}")]
    return salida


CASOS_29 = [(f"{n}-{v}", t) for n in NOMBRES if n != "pgpassword" for v, t in _variantes(n)]
CASOS_29 += [("pgpassword-igual", f"PGPASSWORD={SECRETO}"), ("pgpassword-json", '{"pgpassword": "%s"}' % SECRETO),
             ("aws.secret-access-key", f"aws.secret-access-key={SECRETO}"), ("dbPassword", f"dbPassword={SECRETO}")]


@pytest.mark.parametrize("texto", [t for _, t in CASOS_29], ids=[i for i, _ in CASOS_29])
def test_ca29_cada_nombre_y_variante_deja_el_valor_completo_como_marcador(texto):
    salida = redact.redactar_para(texto, MARCA)
    assert SECRETO not in salida and "S3cr3t" not in salida, salida
    assert MARCA in salida
    assert "Bearer [" not in salida and redact.REDACTADO not in salida
    assert not servidor_detecta(salida), salida


@pytest.mark.parametrize("texto,esperado", [
    ("Authorization: Bearer abc.def-ghi", "Authorization: [REDACTADO]"),
    ("Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dQw4w9WgXcQ_abcdefghij",
     "Authorization: [REDACTADO]"),
    ("Authorization: Basic YWRtaW46c2VjcmV0", "Authorization: [REDACTADO]"),
    ('{"Authorization": "Bearer AbCdEfGhIjKlMnOpQrStUvWxYz0123456789"}', '{"Authorization":"[REDACTADO]"}'),  # JSON entero: como estructura, compacto (T-02)
    ("Proxy-Authorization: Basic YWRtaW46c2VjcmV0", "Proxy-Authorization: [REDACTADO]"),
    ("token=[REDACTADO]", "token=[REDACTADO]"),
    ("password=${DB_PASSWORD}", "password=${DB_PASSWORD}"),
    ("password: changeme", "password: changeme"),
    ('password=""', 'password=""'),
])
def test_ca29_valor_completo_esquema_incluido_y_valores_seguros(texto, esperado):
    assert redact.redactar_para(texto, MARCA) == esperado


@pytest.mark.parametrize("texto", [
    'password="abc123 sin cerrar',
    "token='Zx8K2pQ9vL3mN7rT",
    'config={\\"secret\\": \\"abc}',
])
def test_ca29_comilla_sin_cerrar_lanza_la_excepcion_propia(texto):
    with pytest.raises(redact.RedaccionInvalida) as exc:
        redact.redactar_para(texto, MARCA)
    assert exc.value.codigo == "comilla_sin_cerrar"
    assert isinstance(exc.value, ValueError)


# ---- CA-19: patrones del servidor y del hito B ---------------------------------------------------
CASOS_19 = {
    "sk-": "clave sk-proj-AbCdEfGhIjKlMnOpQrStUvWxYz0123456789 aqui",
    "sk-ant-": "export X=sk-ant-api03-AbCdEfGhIjKlMnOpQrStUv",
    "AKIA": "id AKIAIOSFODNN7EXAMPLE fin",
    "AKIA-pegado": "xAKIAIOSFODNN7EXAMPLE fin",
    "Bearer": "usa Bearer AbCdEfGhIjKlMnOpQrStUvWxYz0123456789 en la cabecera",
    "ghp_": "ghp_AbCdEfGhIjKlMnOpQrStUvWxYz012345",
    "gho_": "gho_AbCdEfGhIjKlMnOpQrStUvWxYz012345",
    "github_pat_": "github_pat_11AbCdEfGhIjKlMnOpQrStUvWxYz",
    "xoxb-": "slack xoxb-1234567890-AbCdEfGhIjKl",
    "AIza": "maps AIzaSyAbCdEfGhIjKlMnOpQrStUvWxYz012345",
    "JWT": "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dQw4w9WgXcQ_abcdefghij",
    "DSN": "conecta a postgres://app:Sup3rS3cr3t@db.internal:5432/app ya",
    "PEM": "-----BEGIN RSA PRIVATE KEY-----\nMIIBVQIBADANBgkqhkiG9w0BAQEFAASCAT8wggE7\n-----END RSA PRIVATE KEY-----",
    "PEM-PGP": "-----BEGIN PGP PRIVATE KEY BLOCK-----\nlQOYBF0abc123\n-----END PGP PRIVATE KEY BLOCK-----",
    "<private>": "antes <private>Sup3rS3cr3t dentro</private> despues",
    "mp_": "clave mp_Zx8K2pQ9vL3mN7rT5wY1aBcDeFgHiJkLmNoPqRsTuVwXyZ01234567890abcdef",
    "sk_live_": "stripe sk_live_51AbCdEfGhIjKlMnOpQrStUv",
    "sk_test_": "stripe sk_test_51AbCdEfGhIjKlMnOpQrStUv",
    "rk_live_": "stripe rk_live_51AbCdEfGhIjKlMnOpQrStUv",
    "glpat-": "gitlab glpat-AbCdEfGhIjKlMnOpQrSt",
    "hf_": "hugging hf_AbCdEfGhIjKlMnOpQrStUvWxYz01234567",
    "npm_": "registry npm_AbCdEfGhIjKlMnOpQrStUvWxYz0123456789",
    "*_KEY": "SECRET_KEY=Sup3rS3cr3t",
    "*_KEY-stripe": "STRIPE_KEY: Sup3rS3cr3t",
    "*_PASS": "DB_PASS=Sup3rS3cr3t",
    "curl -u": "curl -u admin:Sup3rS3cr3t https://api.test",
    "curl --user": "curl --user admin:Sup3rS3cr3t https://api.test",
    "curl --user=": "curl --user=admin:Sup3rS3cr3t https://api.test",
    "Authorization: Basic": "-H 'Authorization: Basic YWRtaW46U3VwM3JTM2NyM3Q='",
    "entropia": "my api key is Zx8K2pQ9vL3mN7rT5wY1aB, keep it",
    "entropia-es": "la clave del servicio es Qm7Vt2Lp9Xz4Rw8Ks3Nb6Hd",
}
_SECRETOS_19 = re.compile(r"Sup3rS3cr3t|AbCdEfGhIjKl|IOSFODNN7|MIIBVQ|lQOYBF0|Zx8K2pQ9|YWRtaW46|Qm7Vt2Lp|eyJzdWIi|1234567890-")


@pytest.mark.parametrize("texto", list(CASOS_19.values()), ids=list(CASOS_19))
def test_ca19_cada_patron_desaparece_y_el_servidor_no_detecta_nada(texto):
    salida = redact.redactar_para(texto, MARCA)
    assert not _SECRETOS_19.search(salida), salida
    assert MARCA in salida
    assert not servidor_detecta(salida), salida


@pytest.mark.parametrize("texto,codigo", [
    ("antes <private>sin cierre", "bloque_privado"),
    ("antes </private> sin apertura", "bloque_privado"),
    ("-----BEGIN PRIVATE KEY-----\nMIIBVQ sin final", "pem_incompleto"),
])
def test_bloques_incompletos_lanzan_y_no_devuelven_texto_parcial(texto, codigo):
    with pytest.raises(redact.RedaccionInvalida) as exc:
        redact.redactar_para(texto, MARCA)
    assert exc.value.codigo == codigo


# ---- falsos positivos: no se tocan (no cambian hashes) ------------------------------------------
NO_SECRETOS = [
    "id 123e4567-e89b-12d3-a456-426614174000 del registro",
    "token sha256 9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08",
    "commit de la clave: 1436aaa6256a84b7bff072ab0ac8e1f0d2c3b4a5",
    "ruta del token agent-kits/shared/redact.py y C:/Users/x/AppData/Local/Temp/file.txt",
    "tokens por hora (479326)",
    "password reset flow",
    "my_token_count=5",
    "idempotency_key=evt-2026-12-09-0001",
    "primary_key: id",
    "la clave del exito es SessionStart",
    "auth via the MemoryPlatformConfiguration loader",
    "La Clave: el diseño",
    "**Tokens**: 5,16M",
]


@pytest.mark.parametrize("texto", NO_SECRETOS)
def test_falsos_positivos_quedan_intactos(texto):
    assert redact.redactar_para(texto, MARCA) == texto


# ---- propiedades ---------------------------------------------------------------------------------
@pytest.mark.parametrize("texto", list(CASOS_19.values()) + [t for _, t in CASOS_29[:40]])
def test_idempotente_y_determinista(texto):
    una = redact.redactar_para(texto, MARCA)
    assert redact.redactar_para(texto, MARCA) == una
    assert redact.redactar_para(una, MARCA) == una


def test_el_marcador_es_un_parametro():
    assert redact.redactar_para("password=Sup3rS3cr3t", "<x>") == "password=<x>"


@pytest.mark.parametrize("marcador", ["", None, 3])
def test_marcador_invalido_se_rechaza(marcador):
    with pytest.raises(ValueError):
        redact.redactar_para("x", marcador)


def test_redactar_y_su_marcador_no_cambian():
    assert redact.REDACTADO == "[secreto redactado]"
    assert redact.redactar("Bearer AbCdEfGhIjKlMnOpQrStUvWxYz0123456789") == f"Bearer {redact.REDACTADO}"
    assert redact.redactar("password=Sup3rS3cr3t!") == f"password={redact.REDACTADO}"


@pytest.mark.parametrize("texto,esperado", [
    ('password: ["Sup3rS3cr3t", "otro"]', "password: [REDACTADO]"),
    ("token={'a': 'Sup3rS3cr3t'}\nsigue", "token=[REDACTADO]\nsigue"),
])
def test_lista_u_objeto_tras_un_nombre_se_tapa_hasta_el_fin_de_linea(texto, esperado):
    salida = redact.redactar_para(texto, MARCA)
    assert salida == esperado and not servidor_detecta(salida)


@pytest.mark.parametrize("unidad", [
    "password: x\n", 'a="', "token Zx8K2pQ9vL3mN7rT5wY1aB ", "curl -u a:b ", "\\", "<private>s</private>",
])
def test_coste_lineal_en_entradas_adversarias(unidad):
    """Cuadruplicar la entrada no puede multiplicar el tiempo por más de 8 (lineal: ×4; cuadrático: ×16).
    Margen holgado y el mejor de tres para que la carga de la máquina no lo vuelva intermitente."""
    def medir(n):
        texto = 'password="' + unidad * n + '"' if unidad == "\\" else unidad * n
        inicio = time.perf_counter()
        redact.redactar_para(texto, MARCA)
        return time.perf_counter() - inicio
    medir(500)
    corto, largo = min(medir(2000) for _ in range(3)), min(medir(8000) for _ in range(3))
    assert largo < max(8 * corto, 0.1), (corto, largo)


# ---- T-02: estructuras y «redactar → serializar una vez → hashear» ------------------------------
def _s_estructura_sensible(valor, profundidad=0):
    """Port de `has_sensitive` (privacy.py:184-201) con las reglas vendorizadas."""
    if isinstance(valor, str):
        return servidor_detecta(valor)
    if isinstance(valor, dict):
        for clave, hijo in valor.items():
            if _s_secret_name(str(clave)) and hijo is not None and hijo != "" and not (
                    isinstance(hijo, str) and S_SEGURO.fullmatch(hijo)):
                return True
        return any(_s_estructura_sensible(h, profundidad + 1) for h in valor.values())
    if isinstance(valor, (list, tuple)):
        return any(_s_estructura_sensible(h, profundidad + 1) for h in valor)
    return False


def _anidar(hoja, niveles):
    for k in range(niveles):
        hoja = {f"n{k}": hoja} if k % 2 else [hoja]
    return hoja


STRUCTURED = {
    "payload": {
        "summary": "sesión con Authorization: Bearer AbCdEfGhIjKlMnOpQrStUvWxYz0123456789",
        "structured": {
            "decisiones": [{"texto": "usar DB_PASSWORD=Sup3rS3cr3t", "fuente": "turno 3"}],
            "config": {"dbPassword": "Sup3rS3cr3t", "aws.secret-access-key": {"v": "Sup3rS3cr3t"},
                       "token": 12345, "idempotency_key": "evt-0001", "password_hint": None},
            "nota_json": "{\"client_secret\": \"Sup3rS3cr3t\", \"otro\": 1}",
            "claves": ["ghp_AbCdEfGhIjKlMnOpQrStUvWxYz012345", "texto normal"],
        },
    },
}


def test_t02_secreto_en_cualquier_nivel_de_structured_sale_como_marcador():
    salida = redact.redactar_estructura_para(STRUCTURED, MARCA)
    texto = json.dumps(salida, ensure_ascii=False)
    assert "Sup3rS3cr3t" not in texto and "AbCdEfGh" not in texto, texto
    config = salida["payload"]["structured"]["config"]
    assert config["dbPassword"] == MARCA and config["aws.secret-access-key"] == MARCA and config["token"] == MARCA
    assert config["idempotency_key"] == "evt-0001" and config["password_hint"] is None
    assert salida["payload"]["structured"]["claves"] == [MARCA, "texto normal"]
    assert not _s_estructura_sensible(salida)


@pytest.mark.parametrize("hoja", [
    {"password": "Sup3rS3cr3t"},
    "usa sk-proj-AbCdEfGhIjKlMnOpQrStUvWxYz0123456789",
    [{"x": 1}, {"apiKey": "Sup3rS3cr3t"}],
    "{\"token\": \"Sup3rS3cr3t\"}",
])
def test_t02_profundidad_8_listas_de_dicts_y_claves_json(hoja):
    salida = redact.redactar_estructura_para(_anidar(hoja, 8), MARCA)
    texto = json.dumps(salida, ensure_ascii=False)
    assert "Sup3rS3cr3t" not in texto and "AbCdEfGh" not in texto, texto
    assert MARCA in texto and not _s_estructura_sensible(salida)


def test_t02_no_muta_la_entrada_y_devuelve_un_objeto_nuevo():
    original = copy.deepcopy(STRUCTURED)
    salida = redact.redactar_estructura_para(STRUCTURED, MARCA)
    assert STRUCTURED == original
    assert salida is not STRUCTURED and salida["payload"] is not STRUCTURED["payload"]
    lista = [1, "x"]
    assert redact.redactar_estructura_para(lista, MARCA) is not lista


def test_t02_determinista_bytes_identicos():
    una = json.dumps(redact.redactar_estructura_para(STRUCTURED, MARCA), ensure_ascii=False)
    otra = json.dumps(redact.redactar_estructura_para(copy.deepcopy(STRUCTURED), MARCA), ensure_ascii=False)
    assert una.encode("utf-8") == otra.encode("utf-8")


@pytest.mark.parametrize("valor,esperado", [
    ({"password": "${DB_PASSWORD}", "token": "", "secret": None}, {"password": "${DB_PASSWORD}", "token": "", "secret": None}),
    ({"password": "[REDACTADO]"}, {"password": "[REDACTADO]"}),
    ((1, 2.5, True, None), [1, 2.5, True, None]),
    ({"a": {"b": ["c"]}}, {"a": {"b": ["c"]}}),
])
def test_t02_valores_seguros_y_escalares_intactos(valor, esperado):
    assert redact.redactar_estructura_para(valor, MARCA) == esperado


def test_t02_cadena_json_se_redacta_como_estructura():
    assert redact.redactar_para('{"password": ["a", "b"], "user": "x"}', MARCA) == '{"password":"[REDACTADO]","user":"x"}'
    assert redact.redactar_para('{ "a": 1 }', MARCA) == '{ "a": 1 }'


@pytest.mark.parametrize("valor", [_anidar("x", 17), [{"k": i} for i in range(10001)]])
def test_t02_tope_de_profundidad_y_nodos(valor):
    with pytest.raises(redact.RedaccionInvalida) as exc:
        redact.redactar_estructura_para(valor, MARCA)
    assert exc.value.codigo == "estructura_excede"


def test_t02_cadena_json_demasiado_anidada():
    texto = "password=Sup3rS3cr3t"
    for _ in range(10):
        texto = json.dumps({"v": texto})
    with pytest.raises(redact.RedaccionInvalida) as exc:
        redact.redactar_para(texto, MARCA)
    assert exc.value.codigo == "estructura_excede"


def test_t02_preparar_envio_hashea_el_cuerpo_ya_redactado():
    cuerpo, sha = redact.preparar_envio(STRUCTURED, MARCA)
    assert isinstance(cuerpo, bytes) and hashlib.sha256(cuerpo).hexdigest() == sha
    assert b"Sup3rS3cr3t" not in cuerpo
    assert json.loads(cuerpo.decode("utf-8")) == redact.redactar_estructura_para(STRUCTURED, MARCA)
    assert redact.preparar_envio(copy.deepcopy(STRUCTURED), MARCA) == (cuerpo, sha)
    assert "sesión".encode("utf-8") in cuerpo  # ensure_ascii=False: UTF-8 tal cual, una sola serialización


def test_t02_preparar_envio_rechaza_lo_no_serializable_sin_devolver_nada():
    with pytest.raises(ValueError):
        redact.preparar_envio({"x": float("nan")}, MARCA)


def test_t02_coste_acotado_1000_nodos():
    estructura = [{"id": i, "texto": f"nota {i} con token=Sup3rS3cr3t{i}", "dbPassword": "x"} for i in range(250)]
    inicio = time.perf_counter()
    salida = redact.redactar_estructura_para(estructura, MARCA)
    assert time.perf_counter() - inicio < 2.0
    assert "Sup3rS3cr3t" not in json.dumps(salida)


@pytest.mark.parametrize("texto,esperado", [
    ('password="Sup3r\\"S3cr3t" y sigue', "password=\"[REDACTADO]\" y sigue"),
    ("sh -c \"curl -u admin:Sup3rS3cr3t https://x.test\"", "sh -c \"curl -u admin:[REDACTADO] https://x.test\""),
])
def test_comilla_escapada_dentro_del_valor_y_comando_anidado(texto, esperado):
    salida = redact.redactar_para(texto, MARCA)
    assert salida == esperado and not servidor_detecta(salida)
