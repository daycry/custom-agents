#!/usr/bin/env python3
"""Tests de `redactar_para` y `redactar_estructura_para` (kairos-memory T-01/T-02, CA-19 y CA-29). Ejecutar:
python -m pytest -q agent-kits/shared/test_redact_para.py

La redacción por destino sustituye el valor COMPLETO, esquema incluido, por el marcador que acepta el
servidor de memoria (`[REDACTADO]`). La comprobación de fondo es la del servidor: el texto resultante
pasa por el comprobador del servidor vendorizado entero (`fixtures/privacy-oracle-copy.py`, fijado a
un commit y con su sha256 en `fixtures/redaction-server-copy.json`) sin que detecte nada. Si el servidor redactara algo que el cliente dejó pasar, cambiaría el contenido después
de hashearlo y la escritura idempotente chocaría con `Conflicting event or version`.
"""
import copy
import hashlib
import importlib.util
import json
import os
import random
import re
import string
import subprocess
import sys
import time
from statistics import median

import pytest

from fixtures.oraculo_privacidad import (
    CASOS_19,
    FIXTURES,
    ORACULO,
    SERVIDOR,
    OraculoRechaza,
    _COPIA_ORACULO,
    _SECRETOS_19,
    oraculo_detecta,
)

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("redact_para", os.path.join(HERE, "redact.py"))
redact = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(redact)

MARCA = "[REDACTADO]"


servidor_detecta = oraculo_detecta


def _sha256_lf(ruta):
    with open(ruta, "rb") as fh:
        return hashlib.sha256(fh.read().replace(b"\r\n", b"\n")).hexdigest()


def test_oraculo_vendorizado_entero_con_commit_y_sha256():
    assert SERVIDOR["origen"] == "repo knowledge-graphs, `server/memory_platform/privacy.py`"
    assert SERVIDOR["commit"] == "6227b5a150453dc231a36267e2966b49ab5e69a8"
    assert SERVIDOR["ultimo_cambio_de_redaccion"] == "2210705"
    assert SERVIDOR["sha256_bytes_origen"] == "606b80d853361e7a4d0657b49671001b3834ec44fa765ba5d6a6cb8a5840b513"
    assert SERVIDOR["sha256"] == "ad07fab733b9ce6e63f18355a11916a6a417b45325253fa57d967f701918b4b9"
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", SERVIDOR["fecha"])
    assert _sha256_lf(_COPIA_ORACULO) == SERVIDOR["sha256"]
    assert {"has_sensitive", "_assignments", "_assignment_names", "_jwt_spans", "_sanitize_text"} <= set(vars(ORACULO))
    assert oraculo_detecta("password=Sup3rS3cr3t!") and not oraculo_detecta("password=[REDACTADO]")


_CONTRATO = FIXTURES / "redaction-cases-copy.json"
with _CONTRATO.open(encoding="utf-8") as _fh:
    _CONTRATO_PRIVACIDAD = json.load(_fh)
_CASOS_CONTRATO = {caso["id"]: caso for caso in _CONTRATO_PRIVACIDAD["cases"]}


def test_copias_del_cliente_y_del_contrato_con_sha256():
    copias = SERVIDOR["copias_adicionales"]
    assert set(copias) == {"privacy-client-copy.mjs", _CONTRATO.name}
    for nombre, sha256 in {
        "privacy-client-copy.mjs": "15ee6c3286699340e89ecb41cd90bebc41586d35cbc35cb2f60dd1085dd7c924",
        _CONTRATO.name: "5fcc733e08acd7b03b23f685e8225dabc9e5ca23de06b4a28f1846b275f9b008",
    }.items():
        assert _sha256_lf(FIXTURES / nombre) == copias[nombre]["sha256"] == sha256
        assert copias[nombre]["sha256_bytes_origen"] == sha256
    assert _CONTRATO_PRIVACIDAD["schema"] == "kairos/redaction-cases/v2"
    assert len(_CASOS_CONTRATO) == len(_CONTRATO_PRIVACIDAD["cases"]) == 1275
    assert copias[_CONTRATO.name]["commit"] == "6227b5a150453dc231a36267e2966b49ab5e69a8"
    assert copias[_CONTRATO.name]["ultimo_cambio_del_fichero"] == "2210705"
    assert "1275 casos" in copias[_CONTRATO.name]["nota"] and "21 `payload_cases`" in copias[_CONTRATO.name]["nota"]


# ---- `client_pending`: el corpus marca 415 casos que Kairos aún no cumplía en su propio cliente ----------------------
# Hay 1194 salidas conformes y 15 errores previstos.
# Se comprueban aparte las 52 sobre-redacciones autorizadas y los 14 de `<private>` SIN CERRAR (bloque sin cerrar, etiqueta cortada, bloque abierto dentro de
# un secreto...): la semántica de kairos-mem (descartar hasta el final y ocultar lo posterior) no es de este cliente, que FALLA
# CERRADO: un `<private>` sin cerrar en la ENTRADA lanza `RedaccionInvalida("bloque_privado")` antes de redactar nada, también
# cuando está dentro de un valor secreto (donde la redacción se lo comería con todo lo posterior). Lista CERRADA con ese único
# motivo y comprobada: cada caso lanza esa excepción, no basta con saltarlo.
_PENDIENTES = [caso for caso in _CONTRATO_PRIVACIDAD["cases"] if "client_pending" in caso]
_IDS_PRIVATE_SIN_CERRAR = [
    "private-unclosed-to-end", "private-unclosed-only-tag", "private-closed-then-unclosed",
    "private-nested-unclosed-inner-closed", "private-unclosed-in-json-string", "private-block-across-json-strings",
    "private-unclosed-hides-later-json-array-values", "private-unclosed-hides-later-json-members",
    "private-tag-cut-at-the-end", "private-tag-cut-with-spaces-at-the-end", "private-tag-cut-in-json-string",
    "private-block-opened-inside-a-secret-json-member", "private-block-opened-inside-a-curl-password-argument",
    "private-block-after-duplicate-json-members-in-document-order"]


def _cumple_el_corpus(caso):
    """True si `redactar_para` cumple el caso tal como lo pide el corpus."""
    try:
        salida = redact.redactar_para(caso["input"], MARCA)
    except redact.RedaccionInvalida:
        return False
    return (all(fragmento not in salida for fragmento in caso["must_remove"])
            and all(fragmento in salida for fragmento in caso["must_keep"]))


def test_el_corpus_marca_415_casos_pendientes_y_todos_de_kairos_mem():
    assert len(_PENDIENTES) == 415
    assert {caso["client_pending"] for caso in _PENDIENTES} == {"kairos-mem"}


def test_solo_se_salta_la_lista_cerrada_de_private_sin_cerrar_y_la_sobre_redaccion_autorizada():
    incumplidos = [caso["id"] for caso in _PENDIENTES if "error" not in caso
                   and caso["id"] not in _SOBRE_REDACCION and not _cumple_el_corpus(caso)]
    assert incumplidos == _IDS_PRIVATE_SIN_CERRAR


@pytest.mark.parametrize("caso_id", _IDS_PRIVATE_SIN_CERRAR)
def test_cada_private_sin_cerrar_de_la_lista_cerrada_falla_cerrado_con_bloque_privado(caso_id):
    with pytest.raises(redact.RedaccionInvalida) as error:
        redact.redactar_para(_CASOS_CONTRATO[caso_id]["input"], MARCA)
    assert error.value.codigo == "bloque_privado"


# ---- `payload_cases` (sección opcional del corpus): payloads completos, con sus campos y su `structured` -------------
# `redactar_estructura_para` redacta CADA cadena por separado y NO propaga un `<private>` abierto a lo posterior del payload
# (título, contenido, evidencia, tags, facts, structured, en orden de documento) y aquí un `<private>` sin cerrar lanza: esa semántica de payload es de kairos-mem.
# Lista CERRADA de los 15 que la piden, con ese único motivo; el resto se cumple (comparando con `expect`, con `[REDACTED]` y
# `[PRIVATE]` normalizados al marcador) y los 2 que el servidor rechaza también los rechaza este cliente.
_PAYLOADS = _CONTRATO_PRIVACIDAD["payload_cases"]
_IDS_PAYLOADS_SALTADOS = [
    "payload-open-block-in-title-hides-every-later-field", "payload-open-block-in-the-middle-keeps-what-precedes-it",
    "payload-block-in-evidence-hides-tags-and-facts", "payload-block-opened-inside-a-secret-json-member",
    "payload-block-opened-inside-a-curl-password-argument", "payload-tag-cut-at-the-end-of-the-title-hides-the-content",
    "payload-duplicate-json-members-follow-document-order", "payload-open-block-hides-the-strings-of-structured",
    "payload-open-block-in-the-facts-reaches-structured", "payload-key-with-a-token-opens-the-block",
    "payload-first-of-two-equal-keys-opens-the-block", "payload-block-opened-inside-the-json-text-of-a-secret-member",
    "payload-structured-keeps-keys-and-numbers-after-an-open-block",
    "payload-first-of-two-equal-token-keys-opens-the-block", "payload-block-opened-two-json-texts-deep-in-a-secret-member"]


def _cumple_el_payload(caso):
    try:
        limpio = redact.redactar_estructura_para(caso["payload"], MARCA)
    except redact.RedaccionInvalida:
        return "error" in caso
    if "error" in caso:
        return False
    esperado = json.loads(json.dumps(caso["expect"], ensure_ascii=False).replace("[REDACTED]", MARCA).replace("[PRIVATE]", MARCA))
    texto = json.dumps(limpio, ensure_ascii=False)
    return limpio == esperado and all(fragmento not in texto for fragmento in caso["must_remove"])


def test_el_corpus_trae_21_payloads_todos_de_kairos_mem():
    assert len(_PAYLOADS) == 21 and {caso["client_pending"] for caso in _PAYLOADS} == {"kairos-mem"}


def test_los_payloads_saltados_son_exactamente_los_15_de_bloque_abierto():
    assert sorted(caso["id"] for caso in _PAYLOADS if not _cumple_el_payload(caso)) == sorted(_IDS_PAYLOADS_SALTADOS)
    assert len(_IDS_PAYLOADS_SALTADOS) == 15


@pytest.mark.parametrize("caso", _PAYLOADS, ids=lambda caso: caso["id"])
def test_payload_cases_se_cumplen_o_fallan_cerrado_con_bloque_privado_si_traen_un_bloque_abierto(caso):
    if caso["id"] in _IDS_PAYLOADS_SALTADOS:
        # la semántica de kairos-mem (ocultar lo posterior del payload) no es de este cliente: aquí se falla cerrado
        with pytest.raises(redact.RedaccionInvalida) as error:
            redact.redactar_estructura_para(caso["payload"], MARCA)
        assert error.value.codigo == "bloque_privado"
        return
    assert _cumple_el_payload(caso), caso["id"]


# ---- El corpus ENTERO: nada queda fuera sin decirlo --------------------------------------------------------------
# Cada caso del corpus se comprueba con `redactar_para`: lo pactado en `must_remove` desaparece, `must_keep` se conserva, el
# resultado es estable (redactar dos veces no cambia nada) y un caso con `error` lo lanza. Las únicas excepciones son
# estas listas, y un caso nuevo que no esté ni cubierto ni en ellas falla.

# El cliente REDACTA DE MÁS que el servidor (es un superconjunto, lo que protege): estos casos piden conservar un texto que el
# cliente prefiere quitar. `must_remove` sigue exigiéndose; solo se relaja `must_keep`. Kairos admite que el cliente redacte de más.
_SOBRE_REDACCION = frozenset((
    # El cliente interpreta -Force en PowerShell como primer valor.
    "f5-ps-set-item-force-before-value",
    # El cliente oculta el esquema Basic junto con la credencial.
    "f5-proxy-authorization-basic",
    # Las comillas pegadas o escapadas prolongan el valor hasta otro campo o cierre.
    "f5-pasted-apostrophe-next-line",
    "f5-pasted-double-quote-next-line",
    "f5-pasted-unclosed-crlf",
    "f5-pasted-after-heredoc-ends-at-line",
    "f6-unclosed-string-ends-before-next-name",
    # Las comillas invertidas se leen como sustitución de shell incluso dentro de Markdown.
    "f13-mysql-code-span-then-text-in-quotes",
    "f14-markdown-unquoted-assignment-in-a-code-span",
    "f15-code-span-of-two-backticks-keeps-the-text-after-it",
    "f15-code-span-of-one-backtick-ends-at-a-run-of-two-no-more",
    "f16-value-starting-with-a-backtick-closes-at-the-last-one",
    "f16-a-span-with-a-plain-value-keeps-the-text-after-it",
    "f18-value-glued-after-an-empty-name-starts-with-a-slash",
    # casos sueltos de sobre-redacción
    "json-shadow-stable-text-utf8-bound",
    "trailing-escaped-quote",
    "yaml-sequence-form-feed-is-not-indentation",
    "escaped-letter-remains-part-of-name",
    "entropy-key-keeps-bom",
    "entropy-no-context",
    # placeholders en curl
    "curl-argv-placeholder",
    "curl-password-placeholder",
    "curl-password-plain-placeholder",
    # placeholders YAML
    "yaml-placeholder-block",
    # claves cortas con prefijo conocido
    "sk-live-short",
    "sk-test-short",
    "rk-live-short",
    "glpat-short",
    "openai-31",
    "openai-word-boundary",
    # placeholders en Basic
    "basic-placeholder-idempotent",
    "basic-placeholder-with-comma",
    # espacios Unicode como separador (U+001C a U+00A0)
    "assignment-space-u001c",
    "curl-option-space-u001c",
    "assignment-space-u001d",
    "curl-option-space-u001d",
    "assignment-space-u001e",
    "curl-option-space-u001e",
    "assignment-space-u001f",
    "curl-option-space-u001f",
    "assignment-space-u0085",
    "curl-option-space-u0085",
    "assignment-space-u00a0",
    "curl-option-space-u00a0",
    # sufijos no ASCII del secreto
    "non-ascii-secret-suffix-json",
    "non-ascii-known-secret-json",
    # secuencias YAML con líneas vacías, comentarios o anclas
    "yaml-sequence-blank-and-comment-lines",
    "yaml-sequence-after-anchor-and-tag",
    "yaml-sequence-comment-after-empty-last-item",
    "yaml-sequence-field-anchor-before-items",
    "yaml-sequence-property-then-blanks",
    "yaml-sequence-comment-on-the-next-line",
))

def _casos_del_corpus():
    return [pytest.param(caso, id=caso["id"]) for caso in _CONTRATO_PRIVACIDAD["cases"]]


def test_la_lista_de_excepciones_solo_nombra_casos_del_corpus():
    assert _SOBRE_REDACCION <= set(_CASOS_CONTRATO) and len(_SOBRE_REDACCION) == 52
    assert not [nombre for nombre in _SOBRE_REDACCION if _cumple_el_corpus(_CASOS_CONTRATO[nombre])]


@pytest.mark.parametrize("caso", _casos_del_corpus())
def test_corpus_entero_con_redactar_para(caso):
    if caso["id"] in _IDS_PRIVATE_SIN_CERRAR:
        return          # fallan cerrado con `bloque_privado`: lo comprueba `test_cada_private_sin_cerrar_de_la_lista_cerrada...`
    if "error" in caso:
        with pytest.raises(redact.RedaccionInvalida):
            redact.redactar_para(caso["input"], MARCA)
        return
    salida = redact.redactar_para(caso["input"], MARCA)
    assert all(fragmento not in salida for fragmento in caso["must_remove"]), salida
    if caso["id"] not in _SOBRE_REDACCION:
        assert all(fragmento in salida for fragmento in caso["must_keep"]), salida
    assert redact.redactar_para(salida, MARCA) == salida, salida


@pytest.mark.parametrize("caso_id", [
    "yaml-plain-continuation-after-first-line-text",
    "entropy-yaml-block",
    "yaml-anchored-plain",
    "yaml-tagged-block",
    "flag-long-equals",
    "flag-long-arg",
    "flag-single-dash",
    "flag-java-property",
    "flag-default-expansion",
    "unquoted-delimiter-right-paren",
    "unquoted-delimiter-right-brace",
    "unquoted-delimiter-right-bracket",
    "unquoted-delimiter-comma",
    "semicolon-followed-by-quoted-assignment",
    "pass-boolean-at-whitespace",
    "entropy-percent-separator",
    "curl-text-argv-with-wrapper",
    "curl-argv-json",
    "curl-proxy-long",
    "curl-proxy-short",
    "curl-squeezed-backtick",
    "curl-squeezed-caret",
])
def test_superconjunto_del_contrato_v2_quita_y_conserva_lo_pactado(caso_id):
    caso = _CASOS_CONTRATO[caso_id]
    salida = redact.redactar_para(caso["input"], MARCA)
    assert all(fragmento not in salida for fragmento in caso["must_remove"]), salida
    assert all(fragmento in salida for fragmento in caso["must_keep"]), salida
    assert not oraculo_detecta(salida) and redact.redactar_para(salida, MARCA) == salida, salida


@pytest.mark.parametrize("caso_id", [
    "flag-java-property-simple-password",
    "flag-java-property-simple-after-java",
    "flag-java-property-simple-after-space",
    "flag-java-property-simple-camel",
    "flag-java-property-simple-argv",
    "public-flag-java-property-simple",
    "public-flag-short-without-property",
    "curl-argv-wrapper-option",
    "curl-argv-wrapper-option-spaced",
    "curl-argv-wrapper-option-value",
    "curl-argv-env-assignment",
    "curl-argv-wrapper-option-in-object",
    "curl-argv-wrapper-option-beside-marker",
    "curl-argv-wrapper-option-single-quotes",
    "curl-argv-wrapper-option-in-text",
    "curl-argv-env-path-single-quotes",
    "curl-argv-wrapper-without-password",
    "curl-argv-wrapper-without-curl",
    "curl-argv-wrapper-without-credential",
    "curl-argv-not-wrapped",
    "curl-argv-wrapper-placeholder",
])
def test_superconjunto_del_contrato_v2_en_propiedades_java_y_envoltorios_de_curl(caso_id):
    caso = _CASOS_CONTRATO[caso_id]
    salida = redact.redactar_para(caso["input"], MARCA)
    assert not oraculo_detecta(salida), repr(salida)
    assert all(fragmento not in salida for fragmento in caso["must_remove"]), repr(salida)


def test_argv_de_curl_en_json_decodificado():
    caso = _CASOS_CONTRATO["curl-argv-wrapper-option-in-object"]
    entrada = json.loads(caso["input"])
    salida = redact.redactar_estructura_para(entrada, MARCA)
    texto = json.dumps(salida, ensure_ascii=False)
    assert not oraculo_detecta(texto), texto
    assert all(fragmento not in texto for fragmento in caso["must_remove"]), texto


@pytest.mark.parametrize("separador", _CONTRATO_PRIVACIDAD["token_boundaries"]["separators"])
def test_fronteras_de_token_del_contrato_v2(separador):
    fallos = []
    for prefijo, fragmentos in _CONTRATO_PRIVACIDAD["token_boundaries"]["tokens"]:
        texto = "log" + separador + prefijo + "".join(fragmentos)
        salida = redact.redactar_para(texto, MARCA)
        if any(fragmento in salida for fragmento in fragmentos) or oraculo_detecta(salida):
            fallos.append((texto, salida))
        elif redact.redactar_para(salida, MARCA) != salida:
            fallos.append((texto, salida))
    assert not fallos, fallos


@pytest.mark.parametrize("caso_id", [
    "json-token-key-collisions",
    "json-key-marker-alternates",
    "json-key-marker-alternates-reversed",
    "json-assignment-key-collision",
    "json-shadow-member-password",
    "json-shadow-member-api_key",
    "json-shadow-member-key",
    "json-shadowed-token-with-marker",
    "json-shadowed-private-member",
    "json-shadowed-public-member",
    "json-duplicate-property-last-value",
])
def test_claves_json_y_miembros_duplicados(caso_id):
    caso = _CASOS_CONTRATO[caso_id]
    entrada = caso["input"]
    esperado = caso.get("expect_server", caso["expect"].replace("[REDACTED]", MARCA))
    salida = redact.redactar_para(entrada, MARCA)
    assert all(fragmento not in salida for fragmento in caso["must_remove"]), salida
    # Conservar también los miembros públicos duplicados cuando no hace falta reserializar.
    assert json.loads(salida, object_pairs_hook=list) == json.loads(esperado, object_pairs_hook=list)
    assert not oraculo_detecta(salida) and redact.redactar_para(salida, MARCA) == salida, salida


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
def test_cada_nombre_y_variante_deja_el_valor_completo_como_marcador(texto):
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
def test_valor_completo_esquema_incluido_y_valores_seguros(texto, esperado):
    assert redact.redactar_para(texto, MARCA) == esperado


@pytest.mark.parametrize("texto", [
    'password="abc123 sin cerrar',
    "token='Zx8K2pQ9vL3mN7rT",
    'config={\\"secret\\": \\"abc}',
])
def test_comilla_sin_cerrar_lanza_la_excepcion_propia(texto):
    with pytest.raises(redact.RedaccionInvalida) as exc:
        redact.redactar_para(texto, MARCA)
    # la regla (i) hace que el comprobador del servidor, que rechaza la entrada, ponga su propio codigo antes que el motor
    assert exc.value.codigo in ("comilla_sin_cerrar", "invalid_secret_assignment")
    assert isinstance(exc.value, ValueError)


@pytest.mark.parametrize("texto", list(CASOS_19.values()), ids=list(CASOS_19))
def test_cada_patron_desaparece_y_el_servidor_no_detecta_nada(texto):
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


_JWT_ORIGINAL = re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")


def test_jwt_fuzz_conserva_los_spans_de_la_regex_original():
    azar = random.Random(20261209)
    inicios = ("", "eyJ", "-eyJ", "_eyJ", "aeyJ", "a-eyJ", "eyJ-eyJ", "eyJ_eyJ")
    separadores = (".", ".", ".", "..", " .", "", "-")
    bordes = ("", " ", ".", "-", "_", "é", "１", "☃", "\u0301")
    for _ in range(50_000):
        rachas = ["".join(azar.choices("abAZ09_-", k=azar.choice((7, 8, 9))))
                  for _ in range(azar.randint(3, 5))]
        texto = azar.choice(bordes) + azar.choice(inicios) + rachas[0]
        for racha in rachas[1:]:
            texto += azar.choice(separadores) + azar.choice(("", "", "", "eyJ", "-eyJ")) + racha
        texto += azar.choice(bordes)

        # Hasta cinco rachas permiten como mucho un JWT. El marcador, ausente de
        # la entrada, permite medir su inicio y su fin a partir del texto visible.
        esperados = [m.span() for m in _JWT_ORIGINAL.finditer(texto)]
        esperado = _JWT_ORIGINAL.sub(MARCA, texto)
        salidas = (redact.redactar_para(texto, MARCA), redact.redactar(texto).replace(redact.REDACTADO, MARCA))
        for salida in salidas:
            antes, marca, despues = salida.partition(MARCA)
            obtenidos = [(len(antes), len(texto) - len(despues))] if marca else []
            assert obtenidos == esperados, (texto, salida)
            assert salida == esperado, texto


_ADVERSARIAS = {
    "asignaciones": lambda n: "password: x\n" * n,
    "comillas": lambda n: 'a="' * n,
    "entropia": lambda n: "token Zx8K2pQ9vL3mN7rT5wY1aB " * n,
    "curl": lambda n: "curl -u a:b " * n,
    "barras-en-comillas": lambda n: 'password="' + "\\" * n + '"',
    "private": lambda n: "<private>s</private>" * n,
    # nombres tras `\` (fix1, I1): rachas de barras delante y detrás de un nombre
    "barras-solas": lambda n: "\\" * (4 * n),
    "barra-letra": lambda n: "\\a" * (2 * n),
    "racha-y-nombre": lambda n: ("\\" * 40 + "nDB_PASSWORD=x ") * (n // 20),
    "nombre-y-racha": lambda n: ("a" + "\\" * 40 + "u00") * (n // 20),
    "barra-comilla": lambda n: 'a\\"' * (2 * n),
    # DSN (fix1, M2): esquemas que no llegan a `://` y `://` sin `@`
    "dsn-a.": lambda n: "a." * n,
    "dsn-a-": lambda n: "a-" * n,
    "dsn-dos-puntos": lambda n: "x://" + ":" * (2 * n),
    "dsn-esquemas": lambda n: "a://" * n,
    "dsn-userinfo": lambda n: "a://u:p" * n,
    "dsn-validos": lambda n: "postgres://u:p@h/db " * (n // 10),
    # JWT sin puntos (fix4), con muchos comienzos posibles o uno solo.
    "jwt-prefijos-repetidos": lambda n: "eyJ-" * n,
    "jwt-prefijo-unico": lambda n: "eyJ" + "a" * n,
    "yaml-bloques": lambda n: "password: >-\n  valor ficticio\n  segunda línea\ncampo: visible\n" * (n // 40),
    "yaml-bloque-largo": lambda n: "password: |2+\n" + "  valor ficticio\n\n" * (n // 16),
    "yaml-prefijo-compuesto": lambda n: "> " * n + "- - password: |\n" + "> " * n + "      valor ficticio\n",
    "yaml-fix3-prefijo-largo": lambda n: "> " * n + "* password: |\n    valor ficticio\n",
}


@pytest.mark.parametrize("nombre", list(_ADVERSARIAS))
def test_coste_lineal_en_entradas_adversarias(nombre):
    """La entrada ×4 permite un coste ×8 (lineal: ×4; cuadrático: ×16)."""
    generar = _ADVERSARIAS[nombre]

    def medir(texto, repeticiones):
        inicio = time.process_time()
        for _ in range(repeticiones):
            try:
                redact.redactar_para(texto, MARCA)
            except redact.RedaccionInvalida:
                pass
        return time.process_time() - inicio

    # Acotar el caso cuadrático para que el RED tarde segundos.
    tamanos_acotados = {"jwt-prefijos-repetidos": 2_000, "yaml-bloques": 1_000,
                        "yaml-bloque-largo": 1_000, "yaml-prefijo-compuesto": 1_000,
                        "yaml-fix3-prefijo-largo": 1_000}
    n = tamanos_acotados.get(nombre, 20_000)
    entrada_corta, entrada_larga = generar(n), generar(4 * n)
    # El reloj de CPU evita las pausas de planificación. En Windows puede
    # devolver cero para llamadas breves, así que calibramos un lote medible.
    repeticiones = 1
    while min(medir(entrada_corta, repeticiones) for _ in range(3)) < 0.05:
        repeticiones *= 2
    cortos, largos = [], []
    for _ in range(5):
        cortos.append(medir(entrada_corta, repeticiones))
        largos.append(medir(entrada_larga, repeticiones))
    corto, largo = median(cortos), median(largos)
    assert largo < 8 * corto, (corto, largo)
    if nombre.startswith("yaml-"):
        bloque_oculto = "valor ficticio" not in redact.redactar_para(entrada_larga, MARCA)
        assert bloque_oculto, "La redacción conserva valores del bloque YAML"


@pytest.mark.parametrize(
    "indicador",
    ["|", ">", "|-", ">+", "|2", ">-", "|+", ">2-", "|+2",
     "&pw |", "!!binary |", "!vault |"],
)
def test_redacta_todo_el_bloque_yaml(indicador):
    valores = ("valor ficticio uno", "valor ficticio dos", "valor ficticio tres")
    texto = (f"db:\n  password: {indicador} # comentario\n"
             f"    {valores[0]}\n\n      {valores[1]}\n    {valores[2]}\n"
             "  host: db.local\napp: demo\n")

    if not indicador.startswith("&"):
        assert oraculo_detecta(texto)
    salida = redact.redactar_para(texto, MARCA)
    assert not oraculo_detecta(salida)
    assert all(valor not in salida for valor in valores), salida
    assert salida.startswith(f"db:\n  password: {MARCA}")
    assert salida.endswith("  host: db.local\napp: demo\n")


def test_redacta_el_valor_yaml_anclado():
    texto = "db:\n  password: &pw valor ficticio\n  host: db.local\n"

    salida = redact.redactar_para(texto, MARCA)
    assert salida == f"db:\n  password: {MARCA}\n  host: db.local\n"
    assert not oraculo_detecta(salida)


@pytest.mark.parametrize("cabecera,prefijo,resto,detecta_oraculo", [
    ("items:\n  - - {clave}: |", "        ", "host: visible\n", True),
    ("? {clave}\n: |", "  ", "host: visible\n", True),
    ("- ? {clave}\n  : >-", "    ", "- host: visible\n", True),
    ("> {clave}: |", ">   ", "> host: visible\n", True),
    ("> - {clave}: |", ">     ", "> - host: visible\n", True),
    ("  > > - - ? {clave}\n  > >     : >", "  > >       ", "  > >     host: visible\n", False),
], ids=["lista-anidada", "clave-compleja", "lista-clave-compleja", "cita", "cita-lista", "prefijo-mixto"])
def test_redacta_bloques_yaml_con_prefijo_generico(cabecera, prefijo, resto, detecta_oraculo):
    valores = ("valor ficticio uno", "valor ficticio dos")
    bloque = "\n" + "".join(f"{prefijo}{valor}\n" for valor in valores) + resto
    publico = cabecera.format(clave="descripcion") + bloque
    assert redact.redactar_para(publico, MARCA) == publico

    texto = cabecera.format(clave="password") + bloque
    if detecta_oraculo:
        assert oraculo_detecta(texto), texto
    salida = redact.redactar_para(texto, MARCA)
    assert all(valor not in salida for valor in valores), salida
    assert MARCA in salida and salida.endswith(resto), salida
    assert not oraculo_detecta(salida), salida
    assert redact.redactar_para(salida, MARCA) == salida


@pytest.mark.parametrize("plantilla", [
    pytest.param(">>password: |\n>>  %s\n", id="cita-doble-pegada"),
    pytest.param(">password: |\n>  %s\n", id="cita-pegada"),
    pytest.param("> > password: |\n> >   %s\n", id="cita-doble-separada"),
    pytest.param(">> password: |\n>>   %s\n", id="cita-doble"),
    pytest.param("> password: |\n    %s\n", id="cita-perezosa"),
    pytest.param("1. password: |\n     %s\n", id="lista-numerada"),
    pytest.param("* password: |\n    %s\n", id="lista-asterisco"),
    pytest.param("+ password: |\n    %s\n", id="lista-mas"),
    pytest.param("# password: |\n#   %s\n", id="comentario-almohadilla"),
    pytest.param("// password: |\n//   %s\n", id="comentario-barras"),
    pytest.param("- &a password: |\n    %s\n", id="clave-con-ancla"),
    pytest.param("!!str password: |\n  %s\n", id="clave-con-etiqueta"),
    pytest.param("x: {a: 1}\npassword: |\n  %s\n", id="tras-mapa"),
    pytest.param("-\tpassword: |\n\t  %s\n", id="lista-tabulada"),
    pytest.param("? password : |\n  %s\n", id="clave-explicita-en-linea"),
    pytest.param("? - password\n: |\n  %s\n", id="clave-explicita-con-guion"),
    pytest.param("  ? password\n  : |\n    %s\n", id="clave-explicita-sangrada"),
    pytest.param("? password\n   : |\n     %s\n", id="continuacion-otra-sangria"),
    pytest.param("- ? password\n  : |\n    %s\n", id="clave-explicita-en-lista"),
    pytest.param("? password\n- : |\n  %s\n", id="continuacion-con-guion"),
    pytest.param("> ? password\n> : |\n>   %s\n", id="continuacion-en-cita"),
    pytest.param("> ? password\n: |\n  %s\n", id="continuacion-sin-cita"),
    pytest.param("? password\n\n: |\n  %s\n", id="clave-explicita-linea-en-blanco"),
    pytest.param("? password\n# c\n: |\n  %s\n", id="clave-explicita-con-comentario"),
    pytest.param("- > - password: |\n        %s\n", id="lista-cita-lista"),
    pytest.param(">\tpassword: |\n>\t  %s\n", id="cita-tabulada"),
    pytest.param("> - password: |\n>       %s\n>     x\n", id="cita-lista-sangrada"),
    pytest.param("> > password: |\n>    %s\n", id="cuerpo-con-menos-citas"),
    pytest.param("> password: |\n>   a\n> b\n>   %s\n", id="cita-con-sangria-intermedia"),
    pytest.param("password: >\n  %s\n", id="bloque-plegado"),
    pytest.param("| password: |\n|   %s\n", id="tabla-con-barras"),
    pytest.param("password: |\r  %s\r", id="retorno-de-carro"),
    pytest.param("-   ? password\n    : |\n      %s\n", id="lista-clave-explicita-sangrada"),
])
def test_redacta_las_variantes_de_bloque_yaml(plantilla):
    secreto = "Zx8K2pQ9vL3mN7rT5wY1aB"
    salida = redact.redactar_para(plantilla % secreto, MARCA)

    assert (secreto in salida, oraculo_detecta(salida)) == (False, False), salida


@pytest.fixture(scope="module")
def oraculo_yaml_fix4():
    ruta = os.environ.get("PRIVACY_ORACLE_FIX4_PATH")
    if not ruta:
        return oraculo_detecta

    # La revisión usa la copia externa; en CI se conserva el oráculo vendorizado.
    with open(ruta, "rb") as archivo:
        copia = archivo.read()
    sha256_4417ef8 = "53c11eef0a5ec7488a82a25908d72452fee24a71c8af02b2febc3a2b49eb8968"
    assert hashlib.sha256(copia).hexdigest() == sha256_4417ef8
    spec = importlib.util.spec_from_file_location(f"{ORACULO.__name__}_fix4", ruta)
    oraculo = importlib.util.module_from_spec(spec)
    exec(compile(copia, ruta, "exec"), vars(oraculo))

    def detecta(texto):
        try:
            return oraculo.has_sensitive(texto)
        except OraculoRechaza:
            return True

    return detecta


@pytest.mark.parametrize("plantilla", [
    pytest.param("password: |\n  x\r%s\n", id="literal-cr"),
    pytest.param("password: |\n  x\r%s\nnext: 1\n", id="literal-con-campo-siguiente"),
    pytest.param("password: |\n  aaa\r%s\r\n", id="literal-lf-y-crlf"),
    pytest.param("  - password: |\n      x\r%s\n", id="literal-en-lista"),
    pytest.param("token: >-\n  safe\r%s\n  more\n", id="plegado"),
    pytest.param("api_key: |\n  x\r\r%s\n", id="cr-doble"),
    pytest.param("password: |\r\n  x\r%s\r\n", id="crlf-y-cr"),
])
def test_redacta_bloques_yaml_con_cr_suelto(plantilla, oraculo_yaml_fix4):
    secreto = "Zx8K2pQ9vL3mN7rT5wY1aB"
    texto = plantilla % secreto
    assert oraculo_yaml_fix4(texto), repr(texto)

    salida = redact.redactar_para(texto, MARCA)

    assert (secreto in salida, oraculo_yaml_fix4(salida)) == (False, False), repr(salida)


def test_redacta_bloques_yaml_con_prefijos_generados(oraculo_yaml_fix4):
    azar = random.Random(20261210)
    secreto = "Zx8K2pQ9vL3mN7rT5wY1aB"
    fallos = []
    for caso in range(120):
        sangria = " " * azar.randrange(5)
        fragmentos = (">", ">> ", "- ", "? ", "* ", "+ ", "!!str ", "# ", "// ",
                      f"{azar.randrange(1, 100)}. ", f"&a{azar.randrange(100)} ")
        prefijo = "".join(azar.choices(fragmentos, k=azar.randrange(2, 8)))
        clave = azar.choice(("password", "api_key", "access_token"))
        indicador = azar.choice(("|", ">", "|-", ">+", "|2-"))
        publico = f"{sangria}host: visible\n"
        sangria_cuerpo = f"{sangria}    "
        fin_cabecera, fin_linea = ("\n", "\r\n") if caso % 2 else ("\r\n", "\n")
        cr_suelto = "\r" * (1 + caso % 2)
        cabecera = f"{sangria}{prefijo}{clave}: {indicador}"
        bloques = (
            f"{cabecera}\n{sangria_cuerpo}{secreto}\n{publico}",
            f"{cabecera}{fin_cabecera}{sangria_cuerpo}primera{fin_linea}"
            f"{sangria_cuerpo}segunda{cr_suelto}{secreto}{fin_cabecera}{publico}",
        )
        for texto in bloques:
            salida = redact.redactar_para(texto, MARCA)
            detectado = oraculo_yaml_fix4(salida)
            if secreto in salida or detectado or not salida.endswith(publico):
                fallos.append((texto, salida))

    assert not fallos, f"{len(fallos)} de 240 bloques fallaron: {fallos[:5]}"


_SECRETO_YAML_FIX5 = "Zx8K2pQ9vL3mN7rT5wY1aB"


def test_redacta_bloques_yaml_con_finales_de_linea(oraculo_yaml_fix4):
    plantillas = (
        "credentials\r: &a |\r\r  %s\rnext: 1\r",
        "\x1b[1mmy.key : |\r  x\r    %s\rnext: 1\r",
        "password: |\n\r  %s\n\rnext: 1\n\r",
    )
    fallos = []
    for plantilla in plantillas:
        salida = redact.redactar_para(plantilla % _SECRETO_YAML_FIX5, MARCA)
        visible = _SECRETO_YAML_FIX5 in salida
        detectado = oraculo_yaml_fix4(salida)
        if visible or detectado:
            fallos.append((plantilla, visible, detectado, salida))

    assert not fallos, repr(fallos)


@pytest.mark.parametrize("plantilla", [
    "credentials\r:\t&a |\n x\r%s\r\nnext: 1\r",
    " \x1b[1mmy.key :\n\r!!binary |\n    x\r%s\r\nnext: 1\r\n",
    "\x1b[1mmy.key : abc\n\r    next: 1\r\n",
])
def test_redacta_valores_yaml_tras_un_limite_cr_o_csi(plantilla, oraculo_yaml_fix4):
    secreto = _SECRETO_YAML_FIX5 if "%s" in plantilla else "abc"
    texto = plantilla.replace("%s", secreto)
    salida = redact.redactar_para(texto, MARCA)
    assert (secreto in salida, oraculo_yaml_fix4(salida), MARCA in salida, "next: 1" in salida) == (
        False, False, True, True
    ), repr(salida)


@pytest.mark.parametrize("final_cabecera,final_cuerpo", [
    ("\n", "\n"), ("\r\n", "\r\n"), ("\r", "\n"), ("\n\r", "\r\n"),
])
def test_redacta_continuaciones_yaml_de_valores_planos(final_cabecera, final_cuerpo):
    secreto = _SECRETO_YAML_FIX5
    texto = f"password: abc{final_cabecera}  inicio\r{secreto}{final_cuerpo}next: 1\n"
    salida = redact.redactar_para(texto, MARCA)
    assert (secreto in salida, salida.endswith("next: 1\n")) == (False, True), repr(salida)


@pytest.mark.parametrize("cabecera", [
    pytest.param("- password: abc\n", id="lista"),
    pytest.param("password: abc\n\n", id="linea-en-blanco"),
    pytest.param("? password\n: abc\n", id="clave-explicita"),
])
def test_continuaciones_de_escalar_plano(cabecera):
    secreto = "valorCorto"
    texto = f"{cabecera}    {secreto}\nnext: visible\n"
    salida = redact.redactar_para(texto, MARCA)
    assert "abc" not in salida and secreto not in salida, repr(salida)
    assert MARCA in salida and salida.endswith("next: visible\n"), repr(salida)
    assert redact.redactar_para(salida, MARCA) == salida


def _mejor_de_tres(reloj, texto):
    """Salida y menor tiempo de tres redacciones de `texto`. Con la máquina cargada (CI en paralelo, poca
    memoria) una sola medida puede inflarse varias veces; un coste cuadrático, en cambio, sale en las tres."""
    mejor = None
    for _ in range(3):
        inicio = reloj()
        salida = redact.redactar_para(texto, MARCA)
        segundos = reloj() - inicio
        mejor = segundos if mejor is None else min(mejor, segundos)
    return salida, mejor


@pytest.mark.serie
def test_coste_de_cadena_cr_en_frio():
    tiempos = []
    for tamano in (128 * 1024, 1024 * 1024 - 8):
        texto = "k\r" * (tamano // 2) + ": |"
        salida, segundos = _mejor_de_tres(time.perf_counter, texto)
        tiempos.append(segundos)
        assert salida == texto
    pequeno, grande = tiempos
    # a6183bb tardaba alrededor de 1 s por MiB. El margen coincide con el tope de --check.
    assert grande < 5 and grande <= 12 * pequeno + 0.25, f"128 KiB: {pequeno:.2f} s, 1 MiB: {grande:.2f} s"


def _bloques_yaml_fix5(azar, finales, muestras):
    # Ejes de las sondas fz1 y fz1c. Cada muestra coloca el testigo bajo una clave sensible.
    claves = (
        "password", "DB_PASSWORD", "dbPassword", "api_key", "apiKey", "STRIPE_KEY", "key",
        "sig", "hmac", "pat", "auth", "credential", "credentials", "token", "my.key", "my-key",
        "signature", "Authorization", "cookie", "dsn", "pgpassword", "client_secret",
        "private_key", "my_pass", r"\u0070assword", "'password'", '"password"', "`key`", r'\"token\"',
    )
    prefijos = ("", "  ", "- ", "  - ", "> ", ">> ", "\t", "-\t", "1. ", "# ", "| ", "x ",
                "a: b ", "? ", "  ? ", "%20", "\n", "\x1b[1m", "&a ", "!!str ")
    separadores = (": ", ":", " : ", ":\t", ":\n", ":\n  ", "\n: ", "\n\n: ")
    indicadores = ("|", ">", "|-", ">+", "|2", "|+2", "| # c", "&a |", "!!binary |", "!x &y |", "&a\t|", "|\t")
    secreto = _SECRETO_YAML_FIX5
    for _ in range(muestras):
        clave, prefijo, separador, indicador = map(azar.choice, (claves, prefijos, separadores, indicadores))
        sangria = " " * (len(prefijo) - len(prefijo.lstrip(" ")) + 2)
        cuerpo = azar.choice((
            f"{sangria}{secreto}", f"\n{sangria}{secreto}", f"{sangria}x\n{sangria}  {secreto}",
            f"{' ' * (len(prefijo) + 2)}{secreto}", f"{sangria}\t{secreto}",
            f"{sangria}safe words here\n{sangria}{secreto}",
        ))
        lineas = f"{prefijo}{clave}{separador}{indicador}\n{cuerpo}\nnext: 1".split("\n")
        yield "".join(linea + azar.choice(finales) for linea in lineas)


def test_redacta_corpus_yaml_de_finales_de_linea(oraculo_yaml_fix4):
    finales = ("\r", "\n", "\r\n", "\n\r")
    perfiles = [(final,) for final in finales] + [finales]
    fallos = []
    total = 0
    for semilla in (20261210, 4417):
        azar = random.Random(semilla)
        for perfil in perfiles:
            for texto in _bloques_yaml_fix5(azar, perfil, 384):
                total += 1
                salida = redact.redactar_para(texto, MARCA)
                visible = _SECRETO_YAML_FIX5 in salida
                detectado = oraculo_yaml_fix4(salida)
                if visible or detectado:
                    fallos.append((semilla, perfil, visible, detectado, texto, salida))

    visibles = sum(fallo[2] for fallo in fallos)
    detectados = sum(fallo[3] for fallo in fallos)
    assert (visibles, detectados) == (0, 0), (
        f"{total} muestras, {visibles} con K visible, {detectados} detectadas por el oráculo. "
        f"Primeros fallos (semilla, perfil, K visible, oráculo, entrada, salida): {fallos[:5]!r}"
    )


# ---- T-02: estructuras y «redactar → serializar una vez → hashear» ------------------------------
_s_estructura_sensible = oraculo_detecta  # `has_sensitive` recorre valores, nombres de clave y listas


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


def test_secreto_en_cualquier_nivel_de_structured_sale_como_marcador():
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
def test_profundidad_8_listas_de_dicts_y_claves_json(hoja):
    salida = redact.redactar_estructura_para(_anidar(hoja, 8), MARCA)
    texto = json.dumps(salida, ensure_ascii=False)
    assert "Sup3rS3cr3t" not in texto and "AbCdEfGh" not in texto, texto
    assert MARCA in texto and not _s_estructura_sensible(salida)


def test_no_muta_la_entrada_y_devuelve_un_objeto_nuevo():
    original = copy.deepcopy(STRUCTURED)
    salida = redact.redactar_estructura_para(STRUCTURED, MARCA)
    assert STRUCTURED == original
    assert salida is not STRUCTURED and salida["payload"] is not STRUCTURED["payload"]
    lista = [1, "x"]
    assert redact.redactar_estructura_para(lista, MARCA) is not lista


def test_determinista_bytes_identicos():
    una = json.dumps(redact.redactar_estructura_para(STRUCTURED, MARCA), ensure_ascii=False)
    otra = json.dumps(redact.redactar_estructura_para(copy.deepcopy(STRUCTURED), MARCA), ensure_ascii=False)
    assert una.encode("utf-8") == otra.encode("utf-8")


@pytest.mark.parametrize("valor,esperado", [
    ({"password": "${DB_PASSWORD}", "token": "", "secret": None}, {"password": "${DB_PASSWORD}", "token": "", "secret": None}),
    ({"password": "[REDACTADO]"}, {"password": "[REDACTADO]"}),
    ((1, 2.5, True, None), [1, 2.5, True, None]),
    ({"a": {"b": ["c"]}}, {"a": {"b": ["c"]}}),
])
def test_valores_seguros_y_escalares_intactos(valor, esperado):
    assert redact.redactar_estructura_para(valor, MARCA) == esperado


def test_cadena_json_se_redacta_como_estructura():
    assert redact.redactar_para('{"password": ["a", "b"], "user": "x"}', MARCA) == '{"password":"[REDACTADO]","user":"x"}'
    assert redact.redactar_para('{ "a": 1 }', MARCA) == '{ "a": 1 }'


# Los topes de estructura los rechaza el propio servidor (regla i) con su codigo, o el motor con el suyo.
_CODIGOS_DE_TOPE = ("estructura_excede", "invalid_capture_text", "capture_tree_too_large")


@pytest.mark.parametrize("valor", [_anidar("x", 17), [{"k": i} for i in range(10001)]])
def test_tope_de_profundidad_y_nodos(valor):
    with pytest.raises(redact.RedaccionInvalida) as exc:
        redact.redactar_estructura_para(valor, MARCA)
    assert exc.value.codigo in _CODIGOS_DE_TOPE


def test_cadena_json_demasiado_anidada():
    texto = "password=Sup3rS3cr3t"
    for _ in range(10):
        texto = json.dumps({"v": texto})
    with pytest.raises(redact.RedaccionInvalida) as exc:
        redact.redactar_para(texto, MARCA)
    assert exc.value.codigo in _CODIGOS_DE_TOPE


def test_preparar_envio_hashea_el_cuerpo_ya_redactado():
    cuerpo, sha = redact.preparar_envio(STRUCTURED, MARCA)
    assert isinstance(cuerpo, bytes) and hashlib.sha256(cuerpo).hexdigest() == sha
    assert b"Sup3rS3cr3t" not in cuerpo
    assert json.loads(cuerpo.decode("utf-8")) == redact.redactar_estructura_para(STRUCTURED, MARCA)
    assert redact.preparar_envio(copy.deepcopy(STRUCTURED), MARCA) == (cuerpo, sha)
    assert "sesión".encode("utf-8") in cuerpo  # ensure_ascii=False: UTF-8 tal cual, una sola serialización


def test_preparar_envio_rechaza_lo_no_serializable_sin_devolver_nada():
    with pytest.raises(ValueError):
        redact.preparar_envio({"x": float("nan")}, MARCA)


def test_coste_acotado_1000_nodos():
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


# ---- fix1: oráculo entero (B1), terminador, superconjunto (A11) y gaps de la revisión -----------
def _redactar_y_comprobar(texto):
    salida = redact.redactar_para(texto, MARCA)
    assert not oraculo_detecta(salida), (texto, salida)
    return salida


@pytest.mark.parametrize("texto,secreto", [
    (r"stdout: 'HOST=db\nDB_PASSWORD=hunter2\nPORT=5432'", "hunter2"),
    (r"x\tPASSWORD=hunter2", "hunter2"),
    (r"log \nAPI_KEY=abc123", "abc123"),
    (r"a\nPgPassword=hunter2", "hunter2"),
    (r"C:\x\SECRET=hunter2", "hunter2"),
    (r"C:\token=abc123", "abc123"),
    ('a\\\\"password": "hunter2"', "hunter2"),
    (r"x \\u0070assword=hunter2", "hunter2"),
])
def test_oraculo_superconjunto_nombre_tras_barra_invertida(texto, secreto):
    """I1: el servidor lee el nombre que empieza justo detrás de `\\` (`\\nDB_PASSWORD` → `nDB_PASSWORD`)."""
    assert oraculo_detecta(texto)
    assert secreto not in _redactar_y_comprobar(texto)


@pytest.mark.parametrize("valor", [
    {"cmd": 'export token=abc"; echo ok'},
    {"password": None, "api_key": "Sup3rS3cr3t"},
    {"password": None},
    {"a": 'token=abc\\"x'},
    {"log": 'password=a\\"b'},
    {"x": "password=abc\nb"},
    {"x": "password=[REDACTADO]\nb"},
    {"o": {"secret": None, "k": ["token=abc\tz"]}},
    {"x": json.dumps({"token": None, "y": 'password=abc"q'})},
])
def test_oraculo_json_entero_compacto_sigue_limpio_y_es_json(valor):
    """I2: el JSON entero que se reescribe compacto pasa por el oráculo también como texto crudo."""
    salida = _redactar_y_comprobar(json.dumps(valor))
    assert "Sup3rS3cr3t" not in salida and "abc" not in salida, salida
    json.loads(salida)


def test_estructura_oraculo_texto_de_las_claves_se_redacta_sin_perder_valores():
    """M3: el texto de una clave también se redacta; si dos claves colisionan, ninguna pisa a la otra."""
    entrada = {"postgres://u:pw@h/db": 1, "Bearer abcdefghijklmnopqrstuvwxyz0123": 2, "ok": 3}
    salida = redact.redactar_estructura_para(entrada, MARCA)
    texto = json.dumps(salida)
    assert "pw@h" not in texto and "abcdefghijklmnop" not in texto, texto
    assert sorted(salida.values()) == [1, 2, 3] and salida["ok"] == 3
    assert not oraculo_detecta(salida) and not oraculo_detecta(texto)
    assert redact.redactar_estructura_para(salida, MARCA) == salida


@pytest.mark.parametrize("entrada", [
    pytest.param({"token=a": 1, f"token={MARCA}": 2}, id="redactada-primero"),
    pytest.param({f"token={MARCA}": 2, "token=a": 1}, id="original-primero"),
    pytest.param({"token=a": 1, "token=b": 2, f"token={MARCA} (2)": 3}, id="sufijo-ocupado"),
])
def test_estructura_claves_colision_con_original_conserva_los_valores(entrada):
    salida = redact.redactar_estructura_para(entrada, MARCA)
    assert sorted(salida.values()) == sorted(entrada.values())
    assert not oraculo_detecta(salida)
    assert list(redact.redactar_estructura_para(entrada, MARCA).items()) == list(salida.items())
    assert redact.redactar_estructura_para(salida, MARCA) == salida


@pytest.mark.parametrize("valor", [{"Password": 0}, {"password": False}, {"password": []}, {"password": {}},
                                   {"a": ["x", {"Password": 0}]}, {"structured": {"log": r"a\nDB_PASSWORD=hunter2"}}])
def test_estructura_oraculo_valores_no_texto_bajo_nombre_de_secreto(valor):
    salida = redact.redactar_estructura_para(valor, MARCA)
    assert not oraculo_detecta(salida) and not oraculo_detecta(json.dumps(salida)), salida


@pytest.mark.parametrize("texto,esperado", [
    ("(token=abcd)", "(token=[REDACTADO]"),
    ("password=hunter2.", "password=[REDACTADO]"),
    ("token: ${TOKEN}x", "token: [REDACTADO]"),   # la llave de un ${NOMBRE} no termina el valor (servidor 9881e52)
    ("password=hunter2&user=x", "password=[REDACTADO]&user=x"),
    ("password=hunter2\nsigue", "password=[REDACTADO]\nsigue"),
    ("a={password=hunter2} b", "a={password=[REDACTADO]} b"),
    ("x=[token=hunter2] b", "x=[token=[REDACTADO]] b"),
    ('export token=abc\\"; echo ok', "export token=[REDACTADO]"),
    ('cmd "token=abc\\"x" fin', 'cmd "token=[REDACTADO]" fin'),
])
def test_terminador_del_servidor_y_sin_comilla_desemparejada(texto, esperado):
    """B1/M6: el valor sin comillas acaba en el terminador del servidor (`\\r\\n&}]"'`), salvo una comilla
    escapada con `\\`, que no cierra nada: el marcador nunca deja una comilla desemparejada."""
    salida = redact.redactar_para(texto, MARCA)
    assert salida == esperado and not oraculo_detecta(salida)


_HEX = "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"
_UUID = "123e4567-e89b-12d3-a456-426614174000"
NO_REDACTAR = [_HEX, _UUID, f"curator:operation:{_HEX}", "custom-agents:plugin/T-01#g2",
               "custom-agents:plugin/Ab12CdEf34GhIj56KlMn#g2", "custom-agents:mi-proyecto/2026-01-01-demo#g12"]


@pytest.mark.parametrize("plantilla", ["{}", "id {} fin", "source.sha256={}", "ref: {}", "token ref {}",
                                       "la clave del evento {}", "{} token", "secret id {}"])
@pytest.mark.parametrize("valor", NO_REDACTAR)
def test_no_redactar_identificadores_en_texto(valor, plantilla):
    """A11/M4: hashes, UUID e identificadores de operación o de fuente no se tocan (cambiarían el hash)."""
    texto = plantilla.format(valor)
    assert not oraculo_detecta(texto)
    assert redact.redactar_para(texto, MARCA) == texto


_CLAVE_RUTA = "Zq9xT4vB7nK2mP5wR8yL3aB6cD"


@pytest.mark.parametrize(("texto", "esperado"), [
    pytest.param(f"api key en https://api.x.com/v1/{_CLAVE_RUTA}",
                 f"api key en https://api.x.com/v1/{MARCA}", id="https"),
    pytest.param(f"clave s3:bucket/{_CLAVE_RUTA}", f"clave s3:bucket/{MARCA}", id="s3"),
    pytest.param(f"token x:/{_CLAVE_RUTA}/Ab1cD2eF3gH4iJ5kL6mN7oP8",
                 f"token x:/{MARCA}/{MARCA}", id="dos-tramos"),
    pytest.param(f"token custom-agents:p/{_CLAVE_RUTA}",
                 f"token custom-agents:p/{MARCA}", id="sin-generacion"),
    pytest.param(f"token custom-agents:p/{_CLAVE_RUTA}#g2extra",
                 f"token custom-agents:p/{MARCA}#g2extra", id="generacion-invalida"),
])
def test_entropia_redacta_tramos_que_no_son_referencias_propias(texto, esperado):
    assert redact.redactar_para(texto, MARCA) == esperado


@pytest.mark.parametrize("referencia", [
    f"custom-agents:p/{_CLAVE_RUTA}#g2",
    f'"custom-agents:mi-proyecto/{_CLAVE_RUTA}#g12"',
])
def test_entropia_conserva_referencias_propias(referencia):
    texto = f"token ref {referencia} fin"
    assert redact.redactar_para(texto, MARCA) == texto


@pytest.mark.parametrize("plantilla", [
    pytest.param("la clave **{}**", id="negrita"),
    pytest.param("token |{}|", id="barra-vertical"),
    pytest.param("token ref {}#x", id="almohadilla"),
    pytest.param("token ref {}...", id="puntos-suspensivos"),
    pytest.param("token ref {}/x", id="barra"),
    pytest.param("token ref:{}", id="dos-puntos"),
    pytest.param(r'traza {{"nota":"token {}\nfin"}}', id="escape-json-n"),
    pytest.param(r'traza {{"nota":"token {}\tfin"}}', id="escape-json-t"),
])
@pytest.mark.parametrize("referencia", [
    pytest.param(f"custom-agents:p/{_CLAVE_RUTA}#g2", id="id-sintetico"),
    pytest.param("custom-agents:plugin/ADR-013-memory-retrieval#g1", id="id-adr"),
])
def test_entropia_conserva_referencia_propia_junto_a_delimitadores(plantilla, referencia):
    texto = plantilla.format(referencia)
    salida = _redactar_y_comprobar(texto)
    assert salida == texto
    assert redact.redactar_para(salida, MARCA) == salida


@pytest.mark.parametrize("separador", [pytest.param("\n", id="salto"), pytest.param("\t", id="tabulador")])
def test_estructura_conserva_referencia_propia_en_json_anidado(separador):
    texto = f"token custom-agents:p/{_CLAVE_RUTA}#g2{separador}fin"
    entrada = {"nota": json.dumps({"n": texto})}
    salida = redact.redactar_estructura_para(entrada, MARCA)
    assert not oraculo_detecta(salida)
    assert salida == entrada
    assert redact.redactar_estructura_para(salida, MARCA) == salida


_REF_PROPIA = f"custom-agents:p/{_CLAVE_RUTA}#g1"


@pytest.mark.parametrize(("texto", "esperado"), [
    pytest.param(f"token {_REF_PROPIA}", f"token {_REF_PROPIA}", id="exacta"),
    pytest.param(f"token {_REF_PROPIA}.", f"token {_REF_PROPIA}.", id="punto-final"),
    pytest.param(f"token {_REF_PROPIA}:x", f"token custom-agents:p/{MARCA}#g1:x", id="sufijo-dos-puntos"),
    pytest.param(f"token {_REF_PROPIA}abc", f"token custom-agents:p/{MARCA}#g1abc", id="generacion-con-letras"),
    pytest.param(f"token custom-agents:a/b/{_CLAVE_RUTA}#g1",
                 f"token custom-agents:a/b/{MARCA}#g1", id="ruta-de-tres-tramos"),
    pytest.param(f"token x{_REF_PROPIA}", f"token xcustom-agents:p/{MARCA}#g1", id="prefijo-con-letra"),
    pytest.param(f"token custom-agents:p/{_CLAVE_RUTA}#g0",
                 f"token custom-agents:p/{MARCA}#g0", id="generacion-cero"),
    pytest.param(f"token custom-agents:{_CLAVE_RUTA}/x#g1",
                 f"token custom-agents:{_CLAVE_RUTA}/x#g1", id="proyecto-de-alta-entropia"),
    pytest.param(f"token custom-agents:p/{_CLAVE_RUTA}+x#g1",
                 f"token custom-agents:p/{MARCA}#g1", id="id-con-mas"),
    pytest.param(f"token custom-agents:p/x#g1/{_CLAVE_RUTA}",
                 f"token custom-agents:p/x#g1/{MARCA}", id="tramo-tras-generacion"),
    pytest.param(f"token custom-agents:p/{_CLAVE_RUTA}?#g1",
                 f"token custom-agents:p/{MARCA}?#g1", id="id-con-interrogacion"),
    pytest.param(f"token ({_REF_PROPIA})", f"token ({_REF_PROPIA})", id="parentesis"),
    pytest.param(f"token {_REF_PROPIA} y otra {_CLAVE_RUTA}",
                 f"token {_REF_PROPIA} y otra {_CLAVE_RUTA}", id="otro-id-fuera-de-ventana"),
    pytest.param(f"token custom-agents:p/{_CLAVE_RUTA}=#g1",
                 f"token custom-agents:p/{MARCA}#g1", id="id-con-igual"),
    pytest.param(f"token {_REF_PROPIA}#g2", f"token custom-agents:p/{MARCA}#g1#g2", id="dos-generaciones"),
    pytest.param(f"api key en https://{_REF_PROPIA}",
                 f"api key en https://custom-agents:p/{MARCA}#g1", id="url-con-referencia"),
    pytest.param(f"token custom-agents:p/é{_CLAVE_RUTA}#g1",
                 f"token custom-agents:p/é{_CLAVE_RUTA}#g1", id="id-unicode"),
    pytest.param(f"token custom-agents:p/{_CLAVE_RUTA}\u0301#g1",
                 f"token custom-agents:p/{MARCA}\u0301#g1", id="id-con-marca-combinante"),
    pytest.param(f"token={_REF_PROPIA}", f"token={MARCA}", id="asignacion-con-igual"),
    pytest.param(f"token: {_REF_PROPIA}", f"token: {MARCA}", id="asignacion-con-dos-puntos"),
    pytest.param(f"Authorization: Bearer {_REF_PROPIA}", f"Authorization: {MARCA}", id="bearer"),
    pytest.param(f"password {_REF_PROPIA}", f"password {_REF_PROPIA}", id="mencion-de-password"),
])
def test_entropia_sanea_secretos_y_conserva_identificadores(texto, esperado):
    salida = _redactar_y_comprobar(texto)
    assert salida == esperado
    assert redact.redactar_para(salida, MARCA) == salida


def test_estructura_no_redactar_identificadores_en_ninguna_posicion():
    obj = {
        "source": {"sha256": _HEX, "path": "docs/x.md", "id": _UUID},
        "ops": [f"curator:operation:{_HEX}", {"ref": "custom-agents:plugin/T-01#g2"}],
        "nota": json.dumps({"sha256": _HEX, "ref": "custom-agents:plugin/Ab12CdEf34GhIj56KlMn#g2"}),
        _HEX: _UUID, "token_ref": "custom-agents:mi-proyecto/2026-01-01-demo#g12",
    }
    assert not oraculo_detecta(obj)
    assert redact.redactar_estructura_para(obj, MARCA) == obj
    cuerpo, sha = redact.preparar_envio(obj, MARCA)
    esperado = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    assert cuerpo == esperado and sha == hashlib.sha256(esperado).hexdigest()


def _token(prefijo, alfabeto, largo, azar):
    return prefijo + "".join(azar.choice(alfabeto) for _ in range(largo))


def test_mp_claves_por_forma_y_longitud_sin_depender_de_un_digito():
    """`mp_` + `token_urlsafe(48)` (64 de `[A-Za-z0-9_-]`); `hf_` + 34 y `npm_` + 36 alfanuméricos (I3, M1)."""
    azar = random.Random(20261209)
    sin_digito = string.ascii_letters + "_-"
    for prefijo, alfabeto, largo in (("mp_", sin_digito, 64), ("mp_", string.ascii_letters + string.digits + "_-", 64),
                                     ("hf_", string.ascii_letters, 34), ("npm_", string.ascii_letters, 36),
                                     ("npm_", string.ascii_letters + string.digits, 36),
                                     ("kinv_", sin_digito, 43), ("mpo_", sin_digito, 43), ("GOCSPX-", sin_digito, 28)):
        for _ in range(300):
            clave = _token(prefijo, alfabeto, largo, azar)
            salida = redact.redactar_para(f"usa {clave} aqui", MARCA)
            assert clave[len(prefijo):] not in salida and salida == f"usa {MARCA} aqui", (clave, salida)


# ---- invitaciones de Kairos y secretos de cliente de Google (contrato 0.6.0): en `redactar_para` y en `redactar` -----
_IDS_KAIROS_0_6 = ["kinv", "kinv-invitation-link", "kinv-invitation-link-markdown", "kinv-invitation-link-json",
                   "kinv-json-key", "kinv-invitation-link-percent-encoded", "kinv-short", "kinv-word-boundary",
                   "google-client-secret", "google-client-secret-short"]
_IDS_KAIROS_0_7 = ["mpo", "mpo-token-answer", "mpo-json-key", "mpo-short", "mpo-word-boundary"]


@pytest.mark.parametrize("caso_id", _IDS_KAIROS_0_6 + _IDS_KAIROS_0_7)
def test_invitaciones_y_secretos_de_google_salen_como_pide_el_contrato_en_las_dos_redacciones(caso_id):
    caso = _CASOS_CONTRATO[caso_id]
    assert redact.redactar_para(caso["input"], MARCA) == caso["expect"].replace("[REDACTED]", MARCA)
    assert redact.redactar(caso["input"]) == caso["expect"].replace("[REDACTED]", redact.REDACTADO)


@pytest.mark.parametrize("prefijo,minimo", [("kin" + "v_", 43), ("mp" + "o_", 43), ("GOC" + "SPX-", 20)])
def test_estructura_sin_invitaciones_ni_secretos_de_google_en_valores_ni_claves(prefijo, minimo):
    secreto, corto = prefijo + "F" * minimo, prefijo + "F" * (minimo - 1)
    limpio = redact.redactar_estructura_para({"nota": f"usa {secreto} aqui", secreto: [secreto], "corto": corto}, MARCA)
    assert limpio == {"nota": f"usa {MARCA} aqui", MARCA: [MARCA], "corto": corto}


# ---- una clave privada sin cierre pegada a un token (contrato 0.7.0): se busca ANTES que los tokens -----------------
_IDS_PEM_SIN_CIERRE = [caso_id for caso_id in _CASOS_CONTRATO if "-glued-unclosed-private-key-block" in caso_id]
_IDS_PEM_CERRADO = [caso_id for caso_id in _CASOS_CONTRATO if caso_id.endswith("-glued-private-key-block")]


def test_el_contrato_trae_los_casos_de_clave_privada_pegada_a_un_token():
    assert (len(_IDS_PEM_SIN_CIERRE), len(_IDS_PEM_CERRADO)) == (10, 9)


@pytest.mark.parametrize("caso_id", _IDS_PEM_SIN_CIERRE)
def test_una_clave_privada_sin_cierre_pegada_a_un_token_no_se_envia_y_en_local_no_se_ve(caso_id):
    texto = _CASOS_CONTRATO[caso_id]["input"]
    for enviar in (lambda: redact.redactar_para(texto, MARCA), lambda: redact.redactar_estructura_para({"nota": [texto]}, MARCA)):
        with pytest.raises(redact.RedaccionInvalida) as error:
            enviar()
        assert error.value.codigo == "pem_incompleto"
    salida = redact.redactar(texto)
    assert "synthetic-body" not in salida and "FFFF" not in salida and "PRIVATE KEY" not in salida, salida
    assert redact.redactar(salida) == salida


@pytest.mark.parametrize("caso_id", _IDS_PEM_CERRADO)
def test_una_clave_privada_completa_pegada_a_un_token_sale_como_pide_el_contrato(caso_id):
    caso = _CASOS_CONTRATO[caso_id]
    assert redact.redactar_para(caso["input"], MARCA) == caso["expect"].replace("[REDACTED]", MARCA)
    salida = redact.redactar(caso["input"])
    assert "synthetic-body" not in salida and "FFFF" not in salida and salida.endswith("\nend"), salida


# ---- la redacción local oculta los mismos secretos sueltos que el envío ------------------------------------------
# Los prefijos salen de la copia vendorizada del comprobador: si una copia nueva trae uno que `redact.py` no cubre, esto falla.
try:
    from re import _parser as _analizador
except ImportError:                             # Python < 3.11
    import sre_parse as _analizador


def _ejemplos_minimos(nodos):
    """Los textos más cortos que casan con un patrón ya analizado: una variante por alternativa, letra de prefijo y trozo opcional."""
    salida = [""]
    for operacion, dato in nodos:
        nombre = str(operacion)
        if nombre == "LITERAL":
            trozos = [chr(dato)]
        elif nombre == "IN":
            trozos = [chr(valor) if str(tipo) == "LITERAL" else chr(valor[0]) for tipo, valor in dato]
        elif nombre == "BRANCH":
            trozos = [texto for rama in dato[1] for texto in _ejemplos_minimos(rama)]
        elif nombre == "SUBPATTERN":
            trozos = _ejemplos_minimos(dato[-1])
        elif nombre in ("MAX_REPEAT", "MIN_REPEAT"):
            minimo, maximo, cuerpo = dato
            unidades = _ejemplos_minimos(cuerpo)
            trozos = [""] + unidades if (minimo, maximo) == (0, 1) else [unidades[0] * max(minimo, 1)]
        elif nombre == "ASSERT_NOT":
            continue
        else:
            raise AssertionError(f"el patrón vendorizado usa {nombre}: amplía este generador")
        salida = [antes + trozo for antes in salida for trozo in trozos]
    return salida


def _secretos_de(patrones):
    return [texto for patron in patrones for texto in _ejemplos_minimos(_analizador.parse(patron.pattern, patron.flags))]


_PATRONES_DEL_SERVIDOR = [ORACULO._TOKEN_PREFIX] + [patron for patron, _ in ORACULO._TOKEN_PATTERNS]
_CONTEXTOS = {"suelto": "{}", "en-frase": "usa {} aqui", "tras-%23": "https://a.example.com/x%23{}",
              "tras-salto-escapado": r"linea\n{}\nfin", "clave-json": '{{"{}": 1}}'}


def _sin_ocultar(secretos):
    """(redacción, contexto, secreto) de lo que no sale oculto, o cambia al redactar otra vez."""
    fallos = []
    for secreto in secretos:
        esquema = re.match(r"(?i)bearer[ \t]+", secreto)      # la redacción local conserva la palabra `Bearer`
        cuerpo = secreto[esquema.end():] if esquema else secreto
        for contexto, plantilla in _CONTEXTOS.items():
            for nombre, redactar in (("local", redact.redactar), ("envio", lambda t: redact.redactar_para(t, MARCA))):
                salida = redactar(plantilla.format(secreto))
                if cuerpo in salida or redactar(salida) != salida:
                    fallos.append((nombre, contexto, secreto[:14]))
    return fallos


def test_todo_prefijo_del_comprobador_vendorizado_sale_oculto_en_las_dos_redacciones():
    secretos = _secretos_de(_PATRONES_DEL_SERVIDOR)
    for conocido in ("mp_", "mpo_", "sk_live_", "sk_test_", "rk_live_", "glpat-", "hf_", "npm_", "AIza", "ghp_", "ghr_", "github_pat_",
                     "xoxb-", "xoxs-", "sk-proj-", "AKIA", "kinv_", "GOCSPX-", "Bearer "):
        assert any(secreto.startswith(conocido) for secreto in secretos), conocido
    assert all(oraculo_detecta(secreto) for secreto in secretos)
    assert not _sin_ocultar(secretos)


def test_un_prefijo_nuevo_sin_cubrir_se_detecta_como_fuga_en_las_dos_redacciones():
    nuevos = _secretos_de([re.compile(r"(?:zznuevo_[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,})")])
    assert {(nombre, secreto[:8]) for nombre, _, secreto in _sin_ocultar(nuevos)} == {("local", "zznuevo_"), ("envio", "zznuevo_")}


@pytest.mark.parametrize("separador", _CONTRATO_PRIVACIDAD["token_boundaries"]["separators"])
def test_la_redaccion_local_respeta_las_fronteras_de_token_del_contrato(separador):
    for prefijo, fragmentos in _CONTRATO_PRIVACIDAD["token_boundaries"]["tokens"]:
        if prefijo:                             # asignaciones (`password=`): la redacción local tiene su propia regla
            continue
        secreto = "".join(fragmentos)
        salida = redact.redactar("log" + separador + secreto)
        assert secreto.split()[-1] not in salida and redact.redactar(salida) == salida, salida


_IDS_LIMITE = [caso_id for caso_id in _CASOS_CONTRATO if re.search(r"-(?:short|word-boundary|31)$", caso_id)]


# Lista CERRADA: `redactar` ya tapaba estos formatos desde 16 caracteres; el envío también los tapa (`_SOBRE_REDACCION`).
_LOCAL_MAS_CORTOS = {"glpat-short", "openai-31", "openai-word-boundary"}


@pytest.mark.parametrize("caso_id", _IDS_LIMITE)
def test_la_redaccion_local_no_tapa_de_mas_en_los_limites_del_contrato(caso_id):
    caso = _CASOS_CONTRATO[caso_id]
    salida = redact.redactar(caso["input"])
    assert all(fragmento in salida for fragmento in caso["must_keep"]) == (caso_id not in _LOCAL_MAS_CORTOS), salida


@pytest.mark.parametrize("texto", ["mp_utils", "import mp_config_loader", "hf_hub_download(repo)",
                                   "npm_install_dependencies", "npm_config_cache"])
def test_mp_hf_npm_identificadores_no_se_tapan(texto):
    assert redact.redactar_para(texto, MARCA) == texto


@pytest.mark.parametrize("clave", [
    pytest.param("hf_AbC1EfGhIjKlMnOpQrStUvWxYzAbCdEfGh", id="hf"),
    pytest.param("npm_AbC1EfGhIjKlMnOpQrStUvWxYzAbCdEfGhIj", id="npm"),
])
@pytest.mark.parametrize("sufijo", ["_old", "-x"])
def test_hf_npm_redacta_el_token_pegado_a_un_sufijo(clave, sufijo):
    assert redact.redactar_para(f"usa {clave}{sufijo} aqui", MARCA) == f"usa {MARCA}{sufijo} aqui"


@pytest.mark.parametrize("texto", ["hf_hub_download(repo)", "mod_hf_AbC1EfGhIjKlMnOpQrStUvWxYzAbCdEfGh"])
def test_hf_npm_conserva_identificadores_que_no_empiezan_por_un_token(texto):
    assert redact.redactar_para(texto, MARCA) == texto


# Sondas de la revisión (intento 1, lentes A, B y C) y aclaraciones del servidor: cada una por el oráculo.
SONDAS = [
    r"log: export\nDB_PASSWORD=Sup3rS3cr3t fin", r"x\password=Sup3rS3cr3t", r"C:\token=Zx8K2pQ9vL3mN7rT",
    "(token=abc123) y sigue", "password=Sup3rS3cr3t.", "the bearer authentication_mechanism_described",
    "Authorization: Bearer abcdefghijklmnopqrstuvwxyz0123", '{"a": "x", "b": "token=abc)"}',
    "-----BEGIN PRIVATE KEY-----\nabc\n-----END PRIVATE KEY----- password=x", "secret_name: x\\\\\"",
    json.dumps({"log": "config:\npassword: hunter2\nuser: bob"}), json.dumps({"cmd": "export token=abc\"; echo ok"}),
    json.dumps({"password": None, "api_key": "Sup3rS3cr3t"}), 'x {"password": null, "api_key": "Sup3rS3cr3t"}',
    r"stdout: 'HOST=db\nDB_PASSWORD=hunter2\nPORT=5432'", r"log \nAPI_KEY=abc123", r"x\tPASSWORD=hunter2",
    r"C:\x\SECRET=hunter2", r"a\nPgPassword=hunter2", "password=hunter2", "(token=abcd)", "password=hunter2.",
    "note: password: hunter2, more", "url postgres://u:p@h/db", "password=\"a\\\"b\"",
    r'msg={\"password\":\"x1\"}', r'msg={\\\"password\\\":\\\"x1\\\"}', r'\u0070assword=hunter2',
    r'k \u0070assword=hunter2', r'{"a":"{\"password\":\"x\"}"}', "{'password': 'hunter2'}",
    "x DB_PASSWORD = 'hunter2'", "password\t:\thunter2", "PASSWORD=hunter2&user=x", "dbPassword: hunter2",
    "aws.secret-access-key=abc", "X-Api-Key: abc123", "cookie: sid=abc; path=/", "Set-Cookie: sid=abcdef",
    "authorization: Basic dXNlcjpwYXNz", "connection_string=Server=x;Password=y;", "password=", 'password=""',
    "token: ${TOKEN}x", "password = [REDACTED] more", "password=[REDACTADO]x", "secret: <SECRET>", "pwd=changeme2",
    '{"password": "hunter2", "a": 1} trailing', '["password=hunter2"]', '"password=hunter2"',
    "first line\r\npassword=a\rb", "password=a\u2028b", "password=a\u0085b", "password=a\x0bb",
    "export token=abc\\\"; echo ok", "export HF_HUB=hf_AbCdEfGhIjKlMnOpQrStUvWxYzAbCdEfGh",
    "my token hf_AbCdEfGhIjKlMnOpQrStUvWxYzAbCdEfGh", "npm_AbCdEfGhIjKlMnOpQrStUvWxYzAbCdEfGhIj",
    "mp_AbCdEfGhIjKlMnOp-_QrStUvWxYzAbCdEfGhIjKlMnOpQrStUvWxYzAbCdEfGh",
    "token ref custom-agents:plugin/Ab12CdEf34GhIj56KlMn#g2", "secret id " + _UUID,
]


@pytest.mark.parametrize("texto", SONDAS)
def test_oraculo_sondas_de_la_revision(texto):
    try:
        salida = redact.redactar_para(texto, MARCA)
    except redact.RedaccionInvalida:
        return
    assert not oraculo_detecta(salida), salida
    try:
        estructura = redact.redactar_estructura_para({"structured": {"nota": texto, texto: [texto]}}, MARCA)
    except redact.RedaccionInvalida:
        return                                  # el servidor rechaza la estructura: fallar cerrado es lo correcto (regla i)
    assert not oraculo_detecta(estructura), estructura  # el servidor recibe la estructura, no su forma en texto


_PIEZAS = ["password", "token", "apiKey", "DB_PASSWORD", "secret", "aws.secret-access-key", "=", ": ", "\"", "'",
           "\\", "\\\"", "\\n", "\\t", "\n", " ", "(", ")", ".", ",", "Sup3rS3cr3t", "[REDACTADO]", "${X}", "{", "}",
           "[", "]", "&", "Bearer ", "abcdefghijklmnopqrstuvwxyz012345", "<private>a</private>", "x", "-", "_",
           "\\u0070assword", "changeme", "#", "@", "postgres://a:b@h/d", ";", "null", "1", "x://", "a.",
           "hf_AbCdEfGhIjKlMnOpQrStUvWxYzAbCdEfGh", "mp_" + "AbCdEfGhIj-_" * 5, _HEX, _UUID,
           "custom-agents:plugin/Ab12CdEf34GhIj56KlMn#g2", "eyJabcdefghi.abcdefghij.abcdefghij", "nDB_PASSWORD",
           "curl -u a:b ", "\t", "\r"]


def _texto_al_azar(azar):
    return "".join(azar.choice(_PIEZAS) for _ in range(azar.randint(1, 9)))


def test_oraculo_fuzz_textos_nada_de_lo_que_sale_es_sensible():
    """Propiedad (B1/A11): con semilla fija, nada de lo que devuelve `redactar_para` lo detecta el oráculo, y
    volver a redactar la salida no la cambia (idempotencia: el hash de lo enviado no depende de cuántas
    veces se redactó). Cada texto va también como JSON entero, con él mismo de clave (`{"k": t, t: [t]}`)."""
    azar, fallos, probados = random.Random(7), [], 0
    for _ in range(4000):
        texto = _texto_al_azar(azar)
        for entrada in (texto, json.dumps({"k": texto, texto: [texto]})):
            try:
                salida = redact.redactar_para(entrada, MARCA)
            except redact.RedaccionInvalida:
                continue
            probados += 1
            if oraculo_detecta(salida) or redact.redactar_para(salida, MARCA) != salida:
                fallos.append((entrada, salida))
    assert probados > 5000 and not fallos, (len(fallos), sorted(fallos, key=lambda f: len(f[0]))[:8])


def _estructura_al_azar(azar, profundidad=0):
    r = azar.random()
    if profundidad > 3 or r < 0.4:
        return azar.choice([_texto_al_azar(azar), _texto_al_azar(azar), 0, None, "", True, 1.5])
    if r < 0.7:
        return {azar.choice([_texto_al_azar(azar), "password", "token", "x", "dbPassword"]):
                _estructura_al_azar(azar, profundidad + 1) for _ in range(azar.randint(1, 3))}
    return [_estructura_al_azar(azar, profundidad + 1) for _ in range(azar.randint(1, 3))]


def test_estructura_oraculo_fuzz_redactar_y_preparar_envio():
    """La estructura y el cuerpo JSON se mantienen limpios y estables al volver a redactar."""
    azar, fallos, probados = random.Random(11), [], 0
    for _ in range(2500):
        valor = _estructura_al_azar(azar)
        for entrada in (valor, json.dumps(valor)):
            try:
                salida = redact.redactar_estructura_para(entrada, MARCA)
                envio = redact.preparar_envio(entrada, MARCA)
            except redact.RedaccionInvalida:
                continue
            probados += 1
            enviado = json.loads(envio[0].decode("utf-8"))
            if (oraculo_detecta(salida) or oraculo_detecta(enviado)
                    or redact.redactar_estructura_para(salida, MARCA) != salida
                    or redact.preparar_envio(enviado, MARCA) != envio):
                fallos.append((entrada, salida))
    assert probados > 3000 and not fallos, (len(fallos), fallos[:5])


_CLAVES_CON_SECRETO = {
    "proveedor": "ghp_" + "Ab3dE6gH9j" * 4,
    "jwt": CASOS_19["JWT"],
    "mp": CASOS_19["mp_"].split()[1],
    "mpo": CASOS_19["mpo_"].split()[1],
}


@pytest.mark.parametrize("clave", _CLAVES_CON_SECRETO.values(), ids=_CLAVES_CON_SECRETO)
@pytest.mark.parametrize("anidada", [False, True], ids=["directa", "anidada"])
def test_claves_con_secreto_en_structured(clave, anidada):
    def payload(nombre):
        campo = {nombre: "visible", "password": MARCA}
        return {"structured": {"observaciones": [campo]} if anidada else campo}

    original = payload(clave)
    # El oráculo de privacidad lee las claves de structured sin renombrarlas.
    assert ORACULO.sanitize_payload(original) == (original, False)
    assert ORACULO.has_sensitive(original)
    assert not ORACULO.has_sensitive(payload("campo"))
    cuerpo, _ = redact.preparar_envio(original, MARCA)
    enviado = json.loads(cuerpo)
    assert not ORACULO.has_sensitive(enviado), enviado
    assert enviado == payload(MARCA)


@pytest.mark.parametrize("clave", _CLAVES_CON_SECRETO.values(), ids=_CLAVES_CON_SECRETO)
def test_clave_secreta_en_json_de_un_campo_structured(clave):
    observacion = {
        "schema_version": "observation.v1", "type": "decision", "title": "Resumen",
        "facts": [], "concepts": [], "files_read": [], "files_modified": [],
        "narrative": json.dumps({"detalle": [{clave: "visible", "password": MARCA}]}),
    }
    original = {"structured": observacion}
    assert ORACULO.sanitize_payload(original) == (original, False)
    assert ORACULO.has_sensitive(original)
    cuerpo, _ = redact.preparar_envio(original, MARCA)
    enviado = json.loads(cuerpo)
    assert not ORACULO.has_sensitive(enviado), enviado
    assert json.loads(enviado["structured"]["narrative"]) == {
        "detalle": [{MARCA: "visible", "password": MARCA}],
    }


def test_fuzz_superconjunto_con_claves_secretas():
    azar = random.Random(27)
    fallos = []
    for i in range(120):
        ejemplo = azar.choice(tuple(_CLAVES_CON_SECRETO.values()))
        clave = azar.choice([ejemplo, f"nota ({ejemplo})", f"{ejemplo} visible"])
        entrada = {"structured": [{"nivel": [{clave: i, "password": MARCA}]}]}
        esperado = {"structured": [{"nivel": [{MARCA: i, "password": MARCA}]}]}
        assert ORACULO.has_sensitive(entrada), entrada
        texto = redact.redactar_para(json.dumps(entrada), MARCA)
        cuerpo, _ = redact.preparar_envio(entrada, MARCA)
        for salida in (json.loads(texto), json.loads(cuerpo)):
            if salida != esperado or oraculo_detecta(salida):
                fallos.append((i, salida))
        if redact.redactar_para(texto, MARCA) != texto:
            fallos.append((i, texto))
    assert not fallos, (len(fallos), fallos[:5])


@pytest.mark.parametrize("texto,secreto", [
    pytest.param("ｐａｓｓｗｏｒｄ＝abc", "abc", id="nombre-y-separador-full-width"),
    pytest.param("password：abc", "abc", id="dos-puntos-full-width"),
    pytest.param("password%3Dabc", "abc", id="igual-percent-encoded"),
    pytest.param("password%3dabc", "abc", id="igual-percent-encoded-minuscula"),
    pytest.param("Zx8K2pQ9vL3mN7rT5wY1aB", "Zx8K2pQ9vL3mN7rT5wY1aB", id="alta-entropia-sin-nombre"),
])
def test_formas_locales_de_secreto(texto, secreto):
    salida = redact.redactar_para(texto, MARCA)
    assert secreto not in salida and MARCA in salida, salida
    assert not oraculo_detecta(salida) and redact.redactar_para(salida, MARCA) == salida


def _json_en_capas(texto, capas):
    for _ in range(capas):
        texto = json.dumps({"nota": texto}, separators=(",", ":"))
    return texto


@pytest.mark.serie
def test_coste_lineal_del_reescaneo():
    def medir(repeticiones):
        entrada = {"nota": _json_en_capas("nota publica. " * repeticiones, 3)}
        tiempos = []
        for _ in range(3):
            inicio = time.process_time()
            for _ in range(3):
                assert redact.redactar_estructura_para(entrada, MARCA) == entrada
            tiempos.append(time.process_time() - inicio)
        return median(tiempos)

    pequeno, grande = medir(128), medir(512)
    # La CPU de Windows puede medirse en intervalos de ~16 ms.
    assert grande <= 8 * pequeno + 0.032, (pequeno, grande)


def _decision_local(api, entrada):
    try:
        return True, getattr(redact, api)(entrada, MARCA)
    except redact.RedaccionInvalida as error:
        assert error.codigo in _CODIGOS_DE_TOPE
        return False, None


@pytest.mark.parametrize("api", ["redactar_estructura_para", "preparar_envio"])
@pytest.mark.parametrize("como_clave", [False, True], ids=["valor", "clave"])
def test_presupuesto_por_cadena_cuenta_claves_y_no_toma_relleno(api, como_clave):
    anidado = _json_en_capas("nota publica. " * 100, 5)
    entrada = {anidado: None, "relleno": "x" * 20000} if como_clave else {
        "nota": anidado, "relleno": "x" * 20000,
    }
    with pytest.raises(OraculoRechaza) as exc:
        ORACULO.has_sensitive(entrada)
    assert (exc.value.code, str(exc.value)) == (
        "invalid_capture_text", "Serialized privacy input exceeds its scan budget",
    )
    acepta, _ = _decision_local(api, entrada)
    assert not acepta, f"{api} acepta el JSON que el oráculo rechaza"


def test_fuzz_de_decisiones_de_presupuesto():
    azar = random.Random(72)
    fallos = []
    decisiones = set()
    for i in range(96):
        texto = _json_en_capas("nota publica. " * azar.randint(1, 150), azar.randint(1, 6))
        entrada = {texto: None} if azar.choice((True, False)) else {"nota": texto}
        entrada["relleno"] = "x" * azar.randint(0, 1000)
        try:
            assert not ORACULO.has_sensitive(entrada)
            oraculo_acepta = True
        except OraculoRechaza as error:
            assert str(error) == "Serialized privacy input exceeds its scan budget"
            oraculo_acepta = False
        decisiones.add(oraculo_acepta)
        local_acepta, salida = _decision_local("redactar_estructura_para", entrada)
        if local_acepta != oraculo_acepta or (local_acepta and salida != entrada):
            fallos.append((i, oraculo_acepta, local_acepta))
    assert decisiones == {True, False}
    assert not fallos, (len(fallos), fallos[:8])


@pytest.mark.parametrize("api", ["redactar_para", "redactar_estructura_para", "preparar_envio"])
def test_json_que_supera_la_recursion_del_parser(api):
    profundidad = max(8000, sys.getrecursionlimit() + 1)
    texto = "[" * profundidad + "0" + "]" * profundidad
    with pytest.raises(RecursionError):
        json.loads(texto)
    entrada = texto if api == "redactar_para" else {"nota": texto}
    with pytest.raises(OraculoRechaza) as exc:
        ORACULO.has_sensitive(entrada)
    assert (exc.value.code, str(exc.value)) == (
        "capture_tree_too_large", "Serialized privacy input is too deeply nested",
    )
    acepta, _ = _decision_local(api, entrada)
    assert not acepta, f"{api} acepta el JSON que produce RecursionError"


@pytest.mark.parametrize("api", ["redactar_para", "redactar_estructura_para", "preparar_envio"])
def test_oraculo_presupuesto_de_reescaneo_del_json_anidado(api):
    texto = "nota de trabajo sin datos sensibles. " * 16
    for _ in range(5):
        texto = json.dumps({"nota": texto})
    entrada = texto if api == "redactar_para" else {"nota": texto}
    with pytest.raises(OraculoRechaza, match="exceeds its scan budget") as exc:
        ORACULO.has_sensitive(entrada)
    assert exc.value.code == "invalid_capture_text"

    try:
        salida = getattr(redact, api)(entrada, MARCA)
    except redact.RedaccionInvalida:
        return
    if api == "preparar_envio":
        salida = json.loads(salida[0].decode("utf-8"))
    assert not oraculo_detecta(salida), f"{api} devuelve un JSON que el oráculo rechaza"


_DERIVA = os.path.join(os.path.dirname(os.path.dirname(HERE)), "tests", "integration", "privacy-oracle-drift.py")


def _deriva(**extra):
    entorno = {k: v for k, v in os.environ.items() if k != "KAIROS_REPO_DIR"}
    entorno.update(extra)
    return subprocess.run([sys.executable, _DERIVA], capture_output=True, encoding="utf-8",
                          env=entorno, timeout=60)


def test_oraculo_deriva_sin_variable_se_omite():
    r = _deriva()
    assert r.returncode == 0 and r.stdout.startswith("privacy-oracle-drift: OMITIDO"), r.stdout + r.stderr


def test_oraculo_deriva_compara_el_sha256_vendorizado(tmp_path):
    destino = tmp_path / "server" / "memory_platform"
    destino.mkdir(parents=True)
    with open(_COPIA_ORACULO, "rb") as fh:
        original = fh.read().replace(b"\r\n", b"\n")
    (destino / "privacy.py").write_bytes(original.replace(b"\n", b"\r\n"))  # CRLF: no cuenta como deriva
    r = _deriva(KAIROS_REPO_DIR=str(tmp_path))
    assert r.returncode == 0 and r.stdout.startswith("privacy-oracle-drift: OK"), r.stdout + r.stderr
    (destino / "privacy.py").write_bytes(original + b"\n_ENTROPY=1\n")
    r = _deriva(KAIROS_REPO_DIR=str(tmp_path))
    assert r.returncode == 1 and r.stdout.startswith("privacy-oracle-drift: DERIVA"), r.stdout + r.stderr
    assert SERVIDOR["sha256"] in r.stdout


def test_oraculo_deriva_ruta_sin_el_fichero(tmp_path):
    r = _deriva(KAIROS_REPO_DIR=str(tmp_path))
    assert r.returncode == 2 and r.stdout.startswith("privacy-oracle-drift: ERROR"), r.stdout + r.stderr


_ESPACIOS_FIX1 = ("\xa0", "\u2028", "\u3000", "\u2003", "\u202f", "\x85", "\x0b", "\x0c", "\t")


@pytest.mark.parametrize("espacio", _ESPACIOS_FIX1, ids=lambda c: f"U+{ord(c):04X}")
def test_sangria_de_secuencia_yaml(espacio):
    entradas = (f"token:{espacio}- hunter2", f"token:\n{espacio}- hunter2",
                f"token:\r\n{espacio}  - hunter2\r\n", f"token:\n\t{espacio}- hunter2")
    for entrada in entradas:
        salida = redact.redactar_para(entrada, MARCA)
        cuerpo, _ = redact.preparar_envio({"narrative": entrada}, MARCA)
        assert MARCA in salida and "hunter2" not in salida, repr(salida)
        assert json.loads(cuerpo)["narrative"] == salida
        assert not oraculo_detecta(salida) and redact.redactar_para(salida, MARCA) == salida


@pytest.mark.parametrize("item,resto", [
    pytest.param("- \x1c", "", id="U+001C"),
    pytest.param("\x0c- \x1d", "", id="U+001D"),
    pytest.param("- \x1f", "", id="U+001F"),
    pytest.param("\x0c- \x85", "", id="U+0085"),
    pytest.param("\x0c- \u2028", "", id="U+2028"),
    pytest.param("\x0c- \x1c", "\nnext: 1", id="U+001C-con-campo-siguiente"),
])
def test_elemento_yaml_con_un_solo_espacio(item, resto):
    entrada = f"password:\n{item}{resto}"
    salida = redact.redactar_para(entrada, MARCA)
    assert not oraculo_detecta(salida), repr(salida)
    assert MARCA in salida and salida.endswith(resto), repr(salida)


@pytest.mark.parametrize("espacio", _ESPACIOS_FIX1, ids=lambda c: f"U+{ord(c):04X}")
def test_espacio_tras_separador(espacio):
    entradas = (f"password={espacio}hunter2", f"password:{espacio}hunter2",
                f"token={espacio}x", f"password ={espacio}hunter2 fin")
    for entrada, secreto in zip(entradas, ("hunter2", "hunter2", "x", "hunter2")):
        salida = redact.redactar_para(entrada, MARCA)
        assert MARCA in salida and secreto not in salida, repr(salida)
        assert not oraculo_detecta(salida) and redact.redactar_para(salida, MARCA) == salida


def test_propiedad_java_al_inicio_y_en_argv():
    argumento = "-Dpassword=hunter2x"
    entrada = {"structured": {"argv": ["java", argumento, "-jar", "a.jar"]}}
    esperado = "-Dpassword=" + MARCA
    salida = redact.redactar_para(argumento, MARCA)
    cuerpo, _ = redact.preparar_envio(entrada, MARCA)
    assert (salida, json.loads(cuerpo)["structured"]["argv"][1]) == (esperado, esperado)


def test_triple_json_con_marcador_exacto():
    entrada = json.dumps(json.dumps(json.dumps({"token": "1"})))
    assert oraculo_detecta(entrada)
    salida = redact.redactar_para(entrada, MARCA)
    estructura = redact.redactar_estructura_para({"nota": entrada}, MARCA)
    assert json.loads(json.loads(json.loads(salida))) == {"token": MARCA}
    assert estructura["nota"] == salida and not oraculo_detecta(estructura)
    assert redact.redactar_para(salida, MARCA) == salida


def test_hf_repetido_con_un_mismo_hash():
    entrada = "hf_" + "a" * 34
    salida = redact.redactar_para(entrada, MARCA)
    cuerpo, sha = redact.preparar_envio({"nota": entrada}, MARCA)
    assert salida == MARCA
    assert (cuerpo, sha) == redact.preparar_envio({"nota": salida}, MARCA)
    assert sha == hashlib.sha256(cuerpo).hexdigest()


@pytest.mark.serie
def test_coste_de_racha_de_escapes():
    _comprobar_coste_lineal(r"\u0070", 15, sin_cambios=True)


@pytest.mark.serie
def test_coste_y_fin_de_linea_yaml():
    _comprobar_coste_lineal("sig: |\n", 18)                                      # no crece al redactar: 1 MiB entero
    _comprobar_coste_lineal("- password: a\n", 18, tamanos=(64 * 1024, 512 * 1024))   # crece x1,7: por debajo del tope de 1 MiB
    for entrada in ("sig: |\n  final", "password: a\n  final"):
        assert not redact.redactar_para(entrada, MARCA).endswith("\n"), repr(entrada)


def _comprobar_coste_lineal(patron, limite_cpu, *, sin_cambios=False, tamanos=(128 * 1024, 1024 * 1024)):
    # `redactar_para` falla cerrado si el texto que crece al redactar pasa del tope de 1 MiB del comprobador: las formas que crecen
    # (`- password: a`) se miden por debajo de el
    # Measure adjacent pairs so changes in CPU speed affect both sizes. Alternate
    # order and use the median pair by growth ratio, keeping both original limits.
    def measure(size):
        entrada = (patron * (size // len(patron) + 1))[:size].rstrip("\n")
        inicio = time.process_time()
        salida = redact.redactar_para(entrada, MARCA)
        segundos = time.process_time() - inicio
        assert not salida.endswith("\n"), repr(patron)
        if sin_cambios:
            assert salida == entrada
        return segundos

    small, large = tamanos
    pairs = []
    for order in ((small, large), (large, small), (small, large)):
        sample = {size: measure(size) for size in order}
        pairs.append((sample[small], sample[large]))
    tiempos = sorted(pairs, key=lambda pair: pair[1] / max(pair[0], 1e-9))[1]
    referencia, grande = tiempos
    # process_time avanza a saltos de ~15,6 ms en Windows: una referencia de 2-5 ticks
    # hace oscilar el cociente; el margen fijo es el mismo que el de la otra medida de coste.
    assert grande <= 12 * referencia + 0.25, (patron, tiempos)
    assert grande <= limite_cpu, (patron, tiempos, limite_cpu)


@pytest.mark.parametrize("nivel", range(1, 5))
@pytest.mark.parametrize("prefijo", ["password=", "token: ", "--password="])
@pytest.mark.parametrize("envoltorio", ["json", "traza", "fragmento", "json-con-traza"])
@pytest.mark.parametrize("valor", ["  ", " hunter2x\\  "])
def test_fin_del_valor_escapado(nivel, prefijo, envoltorio, valor):
    entrada = f'{prefijo}"{valor}"'
    esperado = f'{prefijo}"{MARCA}"'
    for capa in range(nivel):
        entrada, esperado = json.dumps(entrada), json.dumps(esperado)
        if envoltorio == "json-con-traza" and capa == 0 and nivel > 1:
            entrada, esperado = f"log {entrada[1:-1]} fin", f"log {esperado[1:-1]} fin"
    if envoltorio == "traza":
        entrada, esperado = f"log {entrada} fin", f"log {esperado} fin"
    elif envoltorio == "fragmento":
        entrada, esperado = entrada[1:-1], esperado[1:-1]
    assert oraculo_detecta(entrada)
    salida = redact.redactar_para(entrada, MARCA)
    assert salida == esperado
    cuerpo, _ = redact.preparar_envio({"narrative": entrada, "structured": {"nota": entrada}}, MARCA)
    assert json.loads(cuerpo) == {"narrative": esperado, "structured": {"nota": esperado}}
    assert not oraculo_detecta(json.loads(cuerpo))
    assert redact.redactar_para(salida, MARCA) == salida


@pytest.mark.parametrize("nivel", range(1, 5))
def test_fin_del_valor_sin_comillas_en_cadena_escapada(nivel):
    comilla = "\\" * (2**nivel - 1) + '"'
    entrada = f"log {{{comilla}nota{comilla}:{comilla}password=hunter2x{comilla}}} fin"
    esperado = entrada.replace("hunter2x", MARCA)
    assert redact.redactar_para(entrada, MARCA) == esperado
    assert not oraculo_detecta(esperado)


@pytest.mark.parametrize("espacio", ["\xa0", "\u2028", "\u3000", "\u2003"])
@pytest.mark.parametrize("cola", ["", "\r\nnext", "hunter2x fin", '"'])
def test_opcion_con_espacio_ascii_y_unicode(espacio, cola):
    entrada = f"--password {espacio}{cola}"
    esperado = f"--password {MARCA}{' fin' if cola == 'hunter2x fin' else cola}"
    acepta, salida = _decision_local("redactar_para", entrada)
    assert acepta and salida == esperado, repr(salida)
    cuerpo, _ = redact.preparar_envio({"structured": {"argv": [entrada]}}, MARCA)
    assert json.loads(cuerpo)["structured"]["argv"] == [esperado]
    assert not oraculo_detecta(json.loads(cuerpo))


@pytest.mark.parametrize("obj", [
    {"ghp_AbCdEfGhIjKlMnOpQrStUvWxYz012345 <private>q": "v", "z": "AFTERSECRETTEXT"},
    *[{campo: ["curl", "-u", r'user:{"x": "\u003cprivate>q"}', "AFTERSECRETTEXT"]}
      for campo in ("facts", "evidence", "tags")],
])
def test_previa_claves_y_argv(obj):
    with pytest.raises(redact.RedaccionInvalida) as error:
        redact.redactar_estructura_para(obj, MARCA)
    assert error.value.codigo == "bloque_privado"


def test_previa_coste_nodos():
    obj = ["password=abc x"] * 100_000
    inicio = time.process_time()
    with pytest.raises(redact.RedaccionInvalida) as error:
        redact.redactar_estructura_para(obj, MARCA)
    cpu = time.process_time() - inicio
    print("nodos CPU", cpu)
    assert error.value.codigo == "estructura_excede"
    assert cpu < 0.5


def test_previa_profundidad_antes_de_escanear():
    obj = "<private>q"
    for _ in range(17):
        obj = [obj]
    with pytest.raises(redact.RedaccionInvalida) as error:
        redact.redactar_estructura_para(obj, MARCA)
    assert error.value.codigo == "estructura_excede"


def test_previa_preserva_texto_excede():
    with pytest.raises(redact.RedaccionInvalida) as error:
        redact.redactar_estructura_para({"content": "x" * 1_048_577}, MARCA)
    assert error.value.codigo == "texto_excede"


def test_previa_tope_por_cadena():
    obj = {"structured": {"a": "x" * 619_000, "b": "y" * 619_000}}
    assert not ORACULO.has_sensitive(obj)
    assert redact.redactar_estructura_para(obj, MARCA) == obj


def test_previa_coste_red_sin_progreso():
    atributos = "".join(f' a{i}="1"' for i in range(90_000))
    texto = f'ENV PASSWORD pre<add value="v"{atributos} key="k"/>'
    inicio = time.process_time()
    with pytest.raises(redact.RedaccionInvalida) as error:
        redact.redactar_para(texto, MARCA)
    cpu = time.process_time() - inicio
    print("red CPU", cpu)
    assert error.value.codigo == "redaccion_inestable"
    assert cpu < 15


@pytest.mark.parametrize("valor", ["abc", ["abc"], 123, {"x": "abc"}])
def test_previa_auth_npm(valor):
    obj = {"structured": {"_auth": valor}}
    assert redact.redactar_estructura_para(obj, MARCA) == {"structured": {"_auth": MARCA}}


@pytest.mark.parametrize("texto, esperado", [
    ("password=<private>a</private><private>b</private> tail", "password=[REDACTADO] tail"),
    ("password=[REDACTADO][REDACTADO] tail", "password=[REDACTADO] tail"),
    ('{"note":"password=[REDACTADO][REDACTADO]"}', '{"note":"password=[REDACTADO]"}'),
])
def test_marcadores_contiguos_convergen_sin_redaccion_inestable(texto, esperado):
    assert redact.redactar_para(texto, MARCA) == esperado


def test_marcadores_contiguos_en_estructura_convergen():
    obj = {"content": "password=[REDACTADO][REDACTADO] tail"}
    assert redact.redactar_estructura_para(obj, MARCA) == {"content": "password=[REDACTADO] tail"}


def test_private_sin_cerrar_en_tupla_de_clave_secreta_falla_cerrado():
    obj = {"content": "c", "structured": {"password": ("<private>nota",), "after": "datos"}}
    with pytest.raises(redact.RedaccionInvalida) as error:
        redact.preparar_envio(obj, MARCA)
    assert error.value.codigo == "bloque_privado"
