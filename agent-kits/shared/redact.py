#!/usr/bin/env python3
"""
redact.py — redacción DETERMINISTA de secretos evidentes (agent-kits/shared).

Extraído de `journal.py:redactar` (session-end-durable-capture T-02, CA-11): fuente ÚNICA de
`redactar` y sus constantes (`REDACTADO`, `_SECRETOS_RE`). Antes de que la prosa del usuario toque
el LOG CRUDO (`journal.py capture`) o la entrada del journal (que SE VERSIONA), se sustituyen los
secretos evidentes: claves de API con prefijo conocido, JWT, bloques PEM, `Bearer`, y
`clave|token|password… = valor` con valor de ≥ 8 caracteres que mezcla letras y dígitos/símbolos.
Alta precisión antes que cobertura: «tokens por hora (479326)» o «password reset flow» no se tocan.

`anonimizar(texto, raiz, home, usuario)` (panel-redesign T-04, CA-41) quita además los datos
personales de lo que el panel publica: raíz del proyecto → `.`, home → `~`, correos → `<correo>` y
usuario del sistema → `<usuario>`.
Orden fijo del saneado de todo texto persistido o exportado por el panel y el almacén de actividad:
redactar → anonimizar → quitar controles → recortar. Redactar va primero porque sus patrones
reconocen el secreto entero (`token=…`); recortar va al final para no partir un secreto ni una ruta
antes de sustituirlos.

`journal.py` importa `redactar`/`REDACTADO`/`_SECRETOS_RE` de aquí (misma carpeta,
`agent-kits/shared/`). Desde plugin-audit-2 T-26 no lleva copia: si viaja sin este fichero, redacta
el texto entero y lo avisa (fail-closed).
"""
import binascii
import collections
import copy
from bisect import bisect_left
import hashlib
import json
import math
import os
import re
from functools import lru_cache
from heapq import merge
import sys
import unicodedata

# Consola Windows (cp1252) o tuberías: reconfigurar ANTES de leer o imprimir nada (GOT-005).
for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001 — sin reconfigure, ya leído o None (capsys, pythonw)

REDACTADO = "[secreto redactado]"
_CLAVES_SENSIBLES = r"api[_-]?key|secret[_-]?key|access[_-]?key|secret|token|passw(?:or)?d|pwd|clave|contrase[ñn]a"
_CLAVE_SENSIBLE_RE = re.compile(r"(?i)(?:" + _CLAVES_SENSIBLES + r")")
# Los guiones del final no se consumen: dos líneas pegadas pueden compartirlos (`_bloques_privados`).
_PEM_LINEA_RE = re.compile(r"-----(BEGIN|END) ([A-Z ]*PRIVATE KEY(?: BLOCK)?)(?=-----)")
_PEM_BEGIN_5_0_1_RE = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")
_PEM_END_5_0_1_RE = re.compile(r"-----END [A-Z ]*PRIVATE KEY-----")
# Sin `\b` a la izquierda: la clave casa tambien tras `_`, `-` o un prefijo (`DB_PASSWORD=`, `API_TOKEN=`,
# `AWS_SECRET_ACCESS_KEY=`, `PGPASSWORD=`; panel-redesign T-42 fix1, C-1). El `\b` final se mantiene:
# `my_token_count=` o `tokens=` no son claves sensibles.
_ASIGNACION_RE = re.compile(r"(?i)(?:" + _CLAVES_SENSIBLES + r")\b\s*[:=]\s*[\"']?")
_ASIGNACION_FIN_RE = re.compile(r"[\s\"']")
_ASIGNACION_LETRA_RE = re.compile(r"[A-Za-z]", re.I)
_ASIGNACION_VARIADA_RE = re.compile(r"[0-9!@#$%^&*]")
_SECRETOS_RE = (
    re.compile(r"\b(?P<sec>(?:sk-ant-|sk-|ghp_|gho_|ghu_|ghs_|ghr_|github_pat_|xox[baprs]-|glpat-|AKIA|ASIA)[A-Za-z0-9_\-]{16,})"),
    re.compile(r"(?i)(?P<pre>\bbearer\s+)(?P<sec>[A-Za-z0-9._~+/=\-]{20,})"),
    # `Authorization: Basic <base64>` (cabecera HTTP, tambien como par JSON o con `Proxy-`): panel-redesign T-42
    re.compile(r"(?i)(?P<pre>\bauthorization[\"']?\s*[:=]\s*[\"']?basic\s+)(?P<sec>[A-Za-z0-9+/=_\-]{6,})"),
    # par clave-valor JSON (o repr de Python) con la clave sensible ENTRECOMILLADA: el valor entero, sea
    # cual sea su forma (#139 de training-data-services: `"password": "…"` no casaba con `password=`)
    re.compile(r"(?i)(?P<pre>(?P<q>[\"'])(?:" + _CLAVES_SENSIBLES + r")(?P=q)\s*:\s*(?P<q2>[\"']))"
               r"(?P<sec>(?:\\.|(?!(?P=q2))[^\\])+)(?=(?P=q2))"),
)
# Solo el prefijo: el secreto llega hasta el final de su racha (`_tramos_anchos`).
_ANCHO_RE = re.compile(r"(?:sk-|ghp_|gho_|ghu_|ghs_|ghr_|github_pat_|xox[baprs]-|glpat-|AKIA|ASIA)(?=[A-Za-z0-9_\-]{16})")
# Como las de `_SECRETOS_RE`, sin consumir la credencial: puede acabar en otra cabecera (`Bearer x=Bearer y`).
_CABECERAS_LOCALES_RE = (
    re.compile(r"(?i)\bbearer\s+(?=(?P<sec>[A-Za-z0-9._~+/=\-]{20,}))"),
    re.compile(r"(?i)\bauthorization[\"']?\s*[:=]\s*[\"']?basic\s+(?=(?P<sec>[A-Za-z0-9+/=_\-]{6,}))"),
    _SECRETOS_RE[3],
)
_JWT_RACHA_RE = re.compile(r"[A-Za-z0-9_-]+")
_JWT_INICIO_RE = re.compile(r"\beyJ")
_JWT_COLA_RE = re.compile(r"(?:\.[A-Za-z0-9_-]{8,}){2}")


def _tramos_jwt_con_borde(texto):
    """Tramos de los JWT tras una frontera de palabra, sin reexaminar la cola para cada prefijo de una misma racha."""
    if "eyJ" not in texto:
        return

    posicion = 0
    for racha in _JWT_RACHA_RE.finditer(texto):
        fin = racha.end()
        if racha.start() < posicion or not texto.startswith(".", fin):
            continue
        # Todos los prefijos de esta racha comparten cola. Se toma el primero
        # con frontera de palabra que deja ocho caracteres antes del punto.
        inicio = _JWT_INICIO_RE.search(texto, racha.start(), fin - 8)
        if inicio is None:
            continue
        cola = _JWT_COLA_RE.match(texto, fin)
        if cola is not None:
            yield inicio.start(), cola.end()
            posicion = cola.end()


def _bloques_privados(texto):
    """`[(inicio, fin, clase)]` de las claves privadas; `fin` es None si no se cierran. Es la única búsqueda de BEGIN y END.

    Una clave solo se cierra con un END de su misma clase: con otro, el resto del cuerpo quedaría a la vista. Si se abre otra
    dentro, el bloque acaba cuando se cierran todas. Un END no cuenta si comparte los guiones con la línea BEGIN anterior."""
    bloques, abiertas, inicio, clase, tras_begin = [], set(), 0, "", 0
    for linea in _PEM_LINEA_RE.finditer(texto):
        fin = linea.end() + 5
        if linea[1] == "BEGIN":
            if not abiertas:
                inicio, clase = linea.start(), linea[2]
                if bloques and inicio < bloques[-1][1]:
                    inicio, _, clase = bloques.pop()
            abiertas.add(linea[2])
            tras_begin = fin
        elif linea.start() >= tras_begin and linea[2] in abiertas:
            abiertas.discard(linea[2])
            if not abiertas:
                bloques.append((inicio, fin, clase))
    if abiertas:
        bloques.append((inicio, None, clase))
    return bloques


def _tramos_pem_completos(texto):
    """Las claves privadas que se cierran, salvo las PGP."""
    return [(inicio, fin) for inicio, fin, clase in _bloques_privados(texto) if fin is not None and not clase.endswith("BLOCK")]


def _tramos_pem_5_0_1(texto):
    """Las claves privadas como las buscaba la 5.0.1: cualquier END las cierra. Solo sirve para no ocultar menos que ella."""
    tramos, cursor = [], 0
    while True:
        inicio = _PEM_BEGIN_5_0_1_RE.search(texto, cursor)
        fin = _PEM_END_5_0_1_RE.search(texto, inicio.end()) if inicio else None
        if fin is None:
            return tramos
        tramos.append((inicio.start(), fin.end()))
        cursor = fin.end()


def _redactar_pem(texto):
    return _redactar_tramos(texto, _tramos_pem_5_0_1(texto), REDACTADO)


def _tramos_pem(texto):
    """Todos los bloques privados y, desde una línea BEGIN sin su END, todo lo que sigue.

    Kairos busca la clave incompleta antes que los tokens y rechaza el texto. La redacción local no puede rechazar: oculta hasta
    el final, porque no se sabe dónde acaba la clave."""
    return [(inicio, len(texto) if fin is None else fin) for inicio, fin, _ in _bloques_privados(texto)]


# ---- ¿lo que se oculta son solo valores? -------------------------------------------------------------------------------------
# Quien guarda un texto o se lo entrega a un agente llama a `revisar` y rechaza si hay motivo. Nadie más lo decide. No sirve para
# aprobar una operación: ahí la persona ve el texto exacto (`console_common.approval_view`).
RECORTES = {
    "clave_privada_sin_cierre": "una línea BEGIN … PRIVATE KEY no tiene su línea END de la misma clase y oculta todo lo que la sigue. "
                                "Cierra el bloque o quita esa línea",
    "bloque_privado_sin_comprobar": "entre las líneas BEGIN y END … PRIVATE KEY hay algo que no se puede comprobar: una clave PGP, una "
                                    "clave cifrada con cabeceras u otro texto. Quítalo o deja «...» en su lugar",
    "valor_sin_delimitar": "al ocultar un dato sensible se perdería algo más que su valor: espacios, un salto de línea, comillas, comas "
                           "o signos como ; | & < > ` $( pegados a él, o una palabra que está en otra línea que su nombre. Sepáralo o quítalo",
    "direccion_oculta": "al ocultar un dato sensible se perdería también el servidor, la dirección o la ruta que van con él. Escribe la "
                        "dirección sin la credencial, o quítala",
}
_SALTOS_RE = re.compile(r"(?:(?<!\\)\\+[nrt]|\s)+")
_BASE64_RE = re.compile(r"[A-Za-z0-9+/]+={0,2}")
# Un ejemplo sin contenido: puntos suspensivos, una racha de `x` o `*`, o entre `<>`, `[]` o puntos suspensivos unas pocas palabras
# que solo dicen «aquí va la clave». Las palabras sueltas no valen: `. private` es una orden.
_EJEMPLO_RE = re.compile(r"\.{3,}|…|\*{3,}|[xX]{3,}|(?:<|\[|\.{3}|…)([\w .…-]{0,60})(?:>|\]|\.{3}|…)")
_PALABRA_RE = re.compile(r"[^\W_]+")
_PALABRAS_DE_EJEMPLO = frozenset(
    "tu su la el de aquí aqui va clave privada private your the key goes here contenido content cuerpo body base64 pem omitido omitida "
    "omitted oculto oculta hidden redactado redactada redacted secreto secret ejemplo example".split())
_PRINCIPIO_DE_CLAVE_RE = re.compile(r"(?:MI[IGHEC]|b3BlbnNzaC1rZXktdjE)[A-Za-z0-9+/]{0,61}(?:\.{3,}|…)")
_PREFIJO_DE_LINEA_RE = re.compile(r"[ \t>+\-#*/|]{1,8}")          # un diff, una cita o un comentario


def _es_ejemplo(linea):
    linea = linea.strip()
    ejemplo = _EJEMPLO_RE.fullmatch(linea) if len(linea) <= 80 else None
    if ejemplo is None:
        return not linea or _PRINCIPIO_DE_CLAVE_RE.fullmatch(linea) is not None
    return all(palabra.lower() in _PALABRAS_DE_EJEMPLO or not palabra.strip("xX") for palabra in _PALABRA_RE.findall(ejemplo[1] or ""))


def _sin_prefijo(texto, inicio, cuerpo):
    """El cuerpo sin lo que cada línea repite delante, si es lo mismo que lleva la línea BEGIN: en un diff o una cita, `+` o `> `."""
    antes = texto[max(0, inicio - 9):inicio]
    prefijo = antes[antes.rfind("\n") + 1:]
    if ("\n" not in antes and inicio > 8) or not prefijo.strip() or not _PREFIJO_DE_LINEA_RE.fullmatch(prefijo):
        return cuerpo
    primera, *lineas = cuerpo.split("\n")
    if primera.strip() or not lineas or lineas[-1] != prefijo:
        return cuerpo
    if not all(linea.startswith(prefijo) or linea.rstrip() == prefijo.rstrip() for linea in lineas):
        return cuerpo
    return "\n".join(linea[len(prefijo):] for linea in lineas)


def _es_cuerpo_de_clave(cuerpo):
    """¿Lo que hay entre BEGIN y END es una clave y nada más? Lista blanca: la envoltura (DER u OpenSSH) mide justo lo que declara.

    Una clave PGP o cifrada con cabeceras no se puede comprobar así: cuenta como otro texto. Un ejemplo sin contenido, sí."""
    if len(cuerpo) < 1000 and all(map(_es_ejemplo, re.split(r"\n|(?<!\\)\\+[nr]", cuerpo))):
        return True
    lineas = [linea for linea in _SALTOS_RE.split(cuerpo) if linea]
    if not lineas:
        return True
    if len({len(linea) for linea in lineas[:-1]} | {len(lineas[0])}) > 1 or len(lineas[-1]) > len(lineas[0]):
        return False
    texto = "".join(lineas)
    if not _BASE64_RE.fullmatch(texto) or len(texto) % 4:
        return False
    datos = binascii.a2b_base64(texto)
    if datos.startswith(b"openssh-key-v1\0"):
        posicion = 15
        for campo in range(6):
            if campo == 3:                               # número de claves: los demás campos llevan delante su longitud
                posicion += 4
                continue
            posicion += 4 + int.from_bytes(datos[posicion:posicion + 4], "big")
        return posicion == len(datos)
    if len(datos) < 2 or datos[0] != 0x30:
        return False
    ancho = datos[1] & 0x7F if datos[1] & 0x80 else 0
    declarado = int.from_bytes(datos[2:2 + ancho], "big") if ancho else datos[1]
    return ancho <= 4 and 2 + ancho + declarado == len(datos)


# Lista blanca de un valor delimitado: letras (también con tilde), cifras y signos que no separan nada ni en un shell ni en la prosa.
# Quedan fuera espacios, saltos, barra invertida, comillas, coma, `;`, `|`, `&`, `<`, `>`, el acento grave, `$(` y `${`. Al final se admite la puntuación que
# cierra una frase o un paréntesis. Excepción: el valor entero es `${NOMBRE}`, que solo lee una variable.
_VALOR_RE = re.compile(r"(?:[A-Za-z0-9À-ÖØ-öø-ɏ._~+/=@%:!#^*?-]|\$(?![({\[]))+[,)\]}]{0,3}|\$\{[A-Za-z_][A-Za-z0-9_]*\}")
_MARCAS_RE = re.compile(r"\[(?:secreto redactado|REDACTADO|REDACTED)\]")          # ocultar una marca no pierde nada
_MARCADOR_JSON_RE = re.compile(r"<[A-Za-z0-9À-ÖØ-öø-ɏ_.-]{1,40}>")             # `"password": "<tu-clave>"`
_SERVIDOR_RE = re.compile(r"://|@(?:\[|[\w-]+[.:/])")                               # `…@servidor.com`, `…@servidor:ruta`
_RUTA_RE = re.compile(r"\A@?(?:(?:~|\.{1,2}|[A-Za-z]:)/|/[\w.:-]+/)|/\.{1,2}/")      # `./x.sh`, `@/tmp/x`, `a/../x`


def _pierde_una_direccion(texto, inicio, valor):
    """¿Lo oculto se lleva un servidor o una ruta? `https://token:abc12345@servidor/x?y=1`, `password=./copia.sql`."""
    if _SERVIDOR_RE.search(valor) or _RUTA_RE.search(valor):
        return True
    esquema = texto.rfind("://", max(0, inicio - 2048), inicio)
    delante = texto[esquema + 3:inicio] if esquema >= 0 else " "
    if _ASIGNACION_FIN_RE.search(delante) or "?" in delante or "#" in delante:
        return False                                     # el valor no está en una dirección, o es de su consulta
    return "/" in valor or ("/" not in delante and "@" in valor)


def _en_la_linea_de_su_nombre(texto, inicio, final, conocidos):
    """Un valor en otra línea que su nombre (`token:⏎migracion-2024 hecha`) es parte del texto, no un secreto con nombre.

    Un token con formato propio (`conocidos`) se reconoce solo y puede ocupar la línea entera."""
    if texto[inicio - 1:inicio] == "\\":
        return False                                     # la letra siguiente es parte de un escape
    if final <= conocidos.get(inicio, -1):
        return True
    corte = inicio - 1 if texto[inicio - 1:inicio] in ('"', "'") else inicio
    while corte and texto[corte - 1].isspace():
        corte -= 1
    return corte > 0 and len(texto[corte:inicio + 1].splitlines()) == 1


def _es_valor_delimitado(texto, inicio, fin, conocidos):
    valor = _MARCAS_RE.sub("", texto[inicio:fin])
    if not valor:
        return True
    if not _VALOR_RE.fullmatch(valor):
        comilla = texto[inicio - 1:inicio]
        return bool(comilla in ('"', "'") and texto[fin:fin + 1] == comilla and _MARCADOR_JSON_RE.fullmatch(valor)
                    and texto[max(0, inicio - 4):inicio - 1].rstrip().endswith(":"))
    return _en_la_linea_de_su_nombre(texto, inicio, fin, conocidos)


def _recorte(texto, ocultos):
    """`(motivo, posición)` del primer tramo oculto que no es un valor delimitado ni una clave privada comprobada, o None."""
    bloques, comprobados = _bloques_privados(texto), []
    if bloques and bloques[-1][1] is None:
        return "clave_privada_sin_cierre", bloques[-1][0]
    for inicio, fin, clase in bloques:
        cuerpo = texto[inicio + len(clase) + 16:fin - len(clase) - 14]
        if not _es_cuerpo_de_clave(_sin_prefijo(texto, inicio, cuerpo)):
            return "bloque_privado_sin_comprobar", inicio
        comprobados.append((inicio, fin))
    conocidos, k = None, 0
    aperturas, cierres = {inicio for inicio, _ in comprobados}, {fin for _, fin in comprobados}
    for desde, hasta in ocultos:
        while desde < hasta:                             # lo que queda del tramo al quitarle las claves comprobadas
            while k < len(comprobados) and comprobados[k][1] <= desde:
                k += 1
            siguiente = comprobados[k] if k < len(comprobados) else (hasta, hasta)
            tope = min(hasta, max(desde, siguiente[0]))
            # Junto a una clave comprobada, unos saltos sueltos no separan nada: `"clave": "-----BEGIN…END…-----\\n"`.
            if desde < tope and not ((desde in cierres or tope in aperturas) and _SALTOS_RE.fullmatch(texto, desde, tope)):
                if conocidos is None:
                    conocidos = dict(sorted((*_tramos_jwt_con_borde(texto), *map(tuple, _tramos_comunes(texto, False)))))
                if _pierde_una_direccion(texto, desde, texto[desde:tope]):
                    return "direccion_oculta", desde
                if not _es_valor_delimitado(texto, desde, tope, conocidos):
                    return "valor_sin_delimitar", desde
            desde = max(tope, siguiente[1])
    return None


def _tramos_asignaciones(texto, anidadas=False):
    """Spans of the values. Preserve the original >=8, letter and diverse-character classification.

    With `anidadas`, keep looking for names inside a value: without spaces, it may hold the name of
    the next field (`api_key: x\\npassword: y`), whose own value starts after it.

    Cache each whitespace/quote-delimited value's end and last qualifying
    characters. Repeated sensitive prefixes inside a failed candidate reuse
    that scan instead of rescanning the remaining suffix quadratically.
    """
    posicion = 0
    token_fin = -1
    ultima_letra = ultimo_variado = -1
    while True:
        prefijo = _ASIGNACION_RE.search(texto, posicion)
        if prefijo is None:
            break
        inicio = prefijo.end()
        if inicio >= token_fin:
            fin = _ASIGNACION_FIN_RE.search(texto, inicio)
            token_fin = fin.start() if fin else len(texto)
            ultima_letra = ultimo_variado = -1
            for match in _ASIGNACION_LETRA_RE.finditer(texto, inicio, token_fin):
                ultima_letra = match.start()
            for match in _ASIGNACION_VARIADA_RE.finditer(texto, inicio, token_fin):
                ultimo_variado = match.start()
        if token_fin - inicio >= 8 and ultima_letra >= inicio and ultimo_variado >= inicio:
            yield inicio, token_fin
            posicion = inicio if anidadas else token_fin
        else:
            posicion = inicio


# Credenciales como argumento de un comando conocido (T-42 fix1 C-1, fix2 2-2/2-3, fix3 3-1): `curl -u|-U|
# --user|--proxy-user usuario:clave` (tambien agrupadas, `-sSu`) y `mysql*`/`mariadb* -p<clave>|--password=`.
# Se trocea como un shell: `|`, `;`, `&` y salto de linea separan comandos fuera de comillas (un `&` pegado por
# los dos lados, como en una URL, no separa). Una credencial se tapa si el programa (`curl`, `mysql…`, por
# nombre, con o sin ruta y en CUALQUIER posicion: tras `sudo -u x`, `--`, `timeout 10`, `xargs`, `$(`) aparece
# ANTES en el mismo comando (las formas con `=`, en cualquier punto del comando); asi `cp -pr /var/lib/mysql`, `docker run -p3306:3306 mysql:8` o `docker run -u
# 1000:1000 img curl …` no se tocan (el programa va despues). Una comilla solo agrupa si cierra en la misma
# linea: la que no cierra (`can't`) es un caracter mas y no esconde nada. Lo que va entre comillas se trocea
# ademas como comando anidado (`sh -c "…"`, `ssh host '…'`; dentro de `"…"`, `\"` vuelve a ser comilla).
# fix4 (C4-1): si el texto lleva comillas se trocea OTRA vez con las comillas como un caracter mas
# (`_TROZO_LITERAL_RE`, sin emparejar ni anidar) y se suman las dos pasadas: un apostrofo de la prosa que
# cierra con la comilla de la credencial (`can't … -p'X'`) ya no la esconde. Una palabra que empieza por `-`
# nunca es el programa (fix4 B4-1: `-pRoot!mysql`, `--password=mysql`).
# Ante la duda, tapar de mas. Lineal (cada nivel de comillas recorre su texto una vez) e idempotente.
_TROZO_RE = re.compile(r"[^\s\"'\\|;&]+")
_TROZO_LITERAL_RE = re.compile(r"[^\s\\|;&]+")  # comillas como un caracter mas
_DOBLE_CIERRE_RE = re.compile(r"(?:\\.|[^\"\\\n])*\"")
_ESCAPE_DOBLE_RE = re.compile(r"\\([\"\\$`])")
_PROGRAMA_RE = re.compile(r"(?i)(?<![\w.\-])(?:(?P<curl>curl)|mysql[a-z]*|mariadb(?:-[a-z]+)?)(?:\.exe)?(?![\w.\-:])")
_VALOR_DE_OPCION = frozenset(("--name", "--hostname"))  # `docker run --name mysql -p3306:3306`: un nombre
_CURL_SIN_ARGUMENTO = frozenset("0123456#aBfgGIijJkLlMnNOpqRsSvZ")
_PROFUNDIDAD_MAX = 4


def _desescapar(escape):
    r"""`\"` -> `\x01"` y `\\` -> `\x01\x01` (mismo largo): dentro de `"…"`, lo escapado vuelve a ser texto."""
    return "\x01" + ("\x01" if escape.group(1) == "\\" else escape.group(1))


def _sin_comillas(palabra):
    return palabra.replace('"', "").replace("'", "")


def _programa(palabra, anterior):
    """'curl', 'mysql' o None para una palabra (sin comillas) de un comando; `anterior`, la palabra previa."""
    if palabra.startswith("-"):
        return None  # `-pRoot!mysql`, `--password=mysql`: el valor de una opcion no es el programa
    m = _PROGRAMA_RE.search(palabra)
    if m is None or ":" in palabra[2:m.start()]:
        return None  # `/data/x:/var/lib/mysql` (volumen) o `https://h/curl` (URL) no son el programa
    if anterior in _VALOR_DE_OPCION:
        return None
    return "curl" if m.group("curl") else "mysql"


def _tapar(texto, inicio, fin, base, cambios, curl):
    """Tapa la clave de texto[inicio:fin] (tras el primer `:` en curl); respeta comillas e idempotencia."""
    valor = texto[inicio:fin]
    if curl:
        dos_puntos = valor.find(":")
        if dos_puntos < 0:
            return
        inicio += dos_puntos + 1
    while inicio < fin and texto[inicio] in "\"'\x01":
        inicio += 1
    final = fin
    while final > inicio and texto[final - 1] in "\"'\x01":
        final -= 1
    if final > inicio and not texto.startswith(REDACTADO, inicio):
        cambios.append((base + inicio, base + final))


def _redactar_comando(texto, palabras, base, cambios, heredado):
    """Redacta un comando y devuelve, por palabra, los programas vistos ANTES de ella (y todos los del comando).

    Las formas cortas o separadas (`-u x:y`, `-pX`) se anclan a un programa anterior; las de `=` (`--user=`,
    `--proxy-user=`, `--password=`), a un programa en cualquier punto del comando, como fix1. `heredado` son
    los programas del comando que envuelve a unas comillas (`curl '-u' 'a:X'`, `mysql "-pX"`)."""
    limpias = [_sin_comillas(texto[a:b]) for a, b in palabras]
    programas = [_programa(p, limpias[k - 1] if k else None) for k, p in enumerate(limpias)]
    vistos, todos = heredado
    todos = todos.union(programas)
    antes, j = [], 0
    while j < len(palabras):
        a, b = palabras[j]
        w = texto[a:b]
        programa = programas[j]
        antes.append(vistos)
        j += 1
        if programa is not None:
            vistos = vistos | {programa}
            continue
        q = len(w) - len(w.lstrip("\"'\x01"))  # `"-pX"`: la opcion entre comillas tambien cuenta
        a, w = a + q, w[q:]
        if w.startswith("--password=") and "mysql" in todos:
            _tapar(texto, a + 11, b, base, cambios, False)
        elif w.startswith(("--user=", "--proxy-user=")) and "curl" in todos:
            _tapar(texto, a + w.index("=") + 1, b, base, cambios, True)
        if "mysql" in vistos and w.startswith("-p") and len(w.rstrip("\"'\x01")) > 2:
            _tapar(texto, a + 2, b, base, cambios, False)
        if "curl" not in vistos:
            continue
        if limpias[j - 1] in ("-u", "-U", "--user", "--proxy-user"):
            if j < len(palabras):  # el valor se mira tambien como palabra: `-u -pX` tras curl y mysql
                _tapar(texto, palabras[j][0], palabras[j][1], base, cambios, True)
        elif w.startswith("-") and not w.startswith("--"):
            for i in range(1, len(w)):
                if w[i] in "uU":
                    if i + 1 < len(w.rstrip("\"'\x01")):
                        _tapar(texto, a + i + 1, b, base, cambios, True)
                    elif j < len(palabras):
                        _tapar(texto, palabras[j][0], palabras[j][1], base, cambios, True)
                    break
                if w[i] not in _CURL_SIN_ARGUMENTO:
                    break
    antes.append(vistos)
    return antes, todos


def _trocear(texto, base, profundidad, cambios, heredado=(frozenset(), frozenset()), trozo=_TROZO_RE):
    """Trocea `texto` en comandos y redacta cada uno; el contenido de cada comilla cerrada, tambien, como
    comando anidado que hereda los programas que su comando tenia antes de esa palabra."""
    # Credential arguments always start with '-'; option-free quoted prose needs no scan.
    if "-" not in texto:
        return
    palabras, pendientes, anidados, inicio, i, n = [], [], [], None, 0, len(texto)
    fin_linea, sin_cierre = -1, {"'": -1, '"': -1}

    def cerrar_comando():
        antes, todos = _redactar_comando(texto, palabras, base, cambios, heredado)
        anidados.extend((a, b, c, (antes[k], todos)) for a, b, c, k in pendientes)
        palabras.clear()
        pendientes.clear()

    while i < n:
        m = trozo.match(texto, i)
        if m is not None:
            inicio = i if inicio is None else inicio
            i = m.end()
            continue
        c = texto[i]
        if c == "\\":
            salto = 2 if texto.startswith("\n", i + 1) else 3 if texto.startswith("\r\n", i + 1) else 0
            if salto:  # continuacion de linea: separa palabras, no comandos
                if inicio is not None:
                    palabras.append((inicio, i))
                    inicio = None
                i += salto
                continue
            inicio = i if inicio is None else inicio
            i += 2
            continue
        if c in "\"'":
            inicio = i if inicio is None else inicio
            if i >= fin_linea:
                fin_linea = texto.find("\n", i)
                fin_linea = n if fin_linea < 0 else fin_linea
            cierre = -1
            if i >= sin_cierre[c]:
                if c == "'":
                    cierre = texto.find("'", i + 1, fin_linea)
                else:
                    d = _DOBLE_CIERRE_RE.match(texto, i + 1, fin_linea)
                    cierre = d.end() - 1 if d else -1
                if cierre < 0:
                    sin_cierre[c] = fin_linea  # ninguna comilla de este tipo cierra ya en esta linea
            if cierre < 0:
                i += 1  # una comilla que no cierra es un caracter mas
            else:
                if cierre > i + 1 and profundidad < _PROFUNDIDAD_MAX:
                    pendientes.append((i + 1, cierre, c, len(palabras)))
                i = cierre + 1
            continue
        if c == "&" and inicio is not None and i + 1 < n and not (texto[i + 1].isspace() or texto[i + 1] in "|;&"):
            i += 1  # `&` pegado por los dos lados (`?a=1&b=2`): parte de la palabra
            continue
        if inicio is not None:
            palabras.append((inicio, i))
            inicio = None
        if c in "|;&\n":
            cerrar_comando()
        i += 1
    if inicio is not None:
        palabras.append((inicio, n))
    cerrar_comando()
    for a, b, c, contexto in anidados:
        interior = texto[a:b]
        if c == '"':  # mismo largo: `\"` -> `\x01"`, para que la comilla escapada vuelva a agrupar
            interior = _ESCAPE_DOBLE_RE.sub(_desescapar, interior)
        _trocear(interior, base + a, profundidad + 1, cambios, contexto)


def _tramos_argumentos(texto):
    cambios = []
    _trocear(texto, 0, 0, cambios)
    if "'" in texto or '"' in texto:  # fix4 C4-1: segunda pasada ciega a las comillas, unida a la primera
        _trocear(texto, 0, 0, cambios, trozo=_TROZO_LITERAL_RE)
    return cambios


def es_clave_sensible(clave):
    """True si `clave` es EXACTAMENTE una clave sensible (`password`, `api_key`, `token`…, sin
    distinguir mayusculas): `redactar_estructura` del recorder redacta entonces su valor textual."""
    return isinstance(clave, str) and _CLAVE_SENSIBLE_RE.fullmatch(clave) is not None


def _es_palabra_corriente(credencial):
    """True para una credencial corta que solo lleva minúsculas: «bearer responsibilities»."""
    credencial = credencial.rstrip(".")
    return len(credencial) < 20 and credencial.isalpha() and credencial.islower()


class _Vista:
    """Un texto al que se le aplican reglas una tras otra sin perder qué caracteres del ORIGINAL siguen a la vista.

    Sirve para repetir el orden exacto de la 5.0.1 y sumar lo que ocultaba a lo que ocultan las reglas de ahora."""

    def __init__(self, texto):
        self.texto = texto
        self.largo = len(texto)
        self.piezas = [(0, 0, len(texto))]      # (posición en `self.texto`, posición en el original, caracteres)
        self.retoques = []                      # (inicio, fin, texto) del original que cambia sin ocultar nada
        self.mudos = []                         # tramos del original que se ocultan sin marcador

    def _original(self, posicion):
        k = bisect_left(self.piezas, (posicion + 1,)) - 1
        if k < 0:
            return 0
        en_vista, en_original, largo = self.piezas[k]
        return en_original + min(posicion - en_vista, largo)

    def sustituir(self, tramos, marcador):
        self.cambiar([(inicio, fin, marcador) for inicio, fin in sorted(tramos)], marcador)

    def cambiar(self, cambios, marcador):
        """`(inicio, fin, texto nuevo)` en orden. Es visible lo que queda entre dos cambios; un marcador no es del original."""
        if not cambios:
            return
        partes, piezas, cursor, escrito, k = [], [], 0, 0, 0
        for inicio, fin, nuevo in (*cambios, (len(self.texto), len(self.texto), None)):
            if inicio < cursor:                  # solapa con lo ya tapado: una sola marca
                cursor = max(cursor, fin)
                continue
            while k < len(self.piezas) and self.piezas[k][0] < inicio:
                en_vista, en_original, largo = self.piezas[k]
                desde, hasta = max(cursor, en_vista), min(inicio, en_vista + largo)
                if desde < hasta:
                    piezas.append((escrito + desde - cursor, en_original + desde - en_vista, hasta - desde))
                if en_vista + largo > inicio:
                    break
                k += 1
            partes.append(self.texto[cursor:inicio])
            escrito += inicio - cursor
            if nuevo is not None:
                if nuevo != marcador or inicio == fin:
                    (self.retoques if nuevo else self.mudos).append((self._original(inicio), self._original(fin), nuevo))
                partes.append(nuevo)
                escrito += len(nuevo)
            cursor = max(cursor, fin)
        self.texto, self.piezas = "".join(partes), piezas

    def ocultos(self):
        """Los tramos del original que ya no están a la vista."""
        cursor = 0
        a_la_vista = [(en_original, en_original + largo) for _, en_original, largo in self.piezas]
        for inicio, fin in merge(a_la_vista, sorted(r[:2] for r in self.retoques), [(self.largo, self.largo)]):
            if inicio > cursor:
                yield cursor, inicio
            cursor = max(cursor, fin)


def _tramos_sec(patron):
    return lambda texto: [m.span("sec") for m in patron.finditer(texto)]


# El orden de la 5.0.1, regla a regla. NO se toca: es lo que garantiza que `redactar` no oculta menos que ella.
_REGLAS_5_0_1 = (_tramos_sec(_SECRETOS_RE[0]), _tramos_jwt_con_borde, _tramos_sec(_SECRETOS_RE[1]), _tramos_sec(_SECRETOS_RE[2]),
                 _tramos_argumentos, _tramos_asignaciones, _tramos_sec(_SECRETOS_RE[3]))
_PASADAS_LOCALES = 8


def _sin_barra_de_comilla(texto, tramos):
    r"""Un tramo que acaba en la barra de `\"` la deja fuera: sin ella, el JSON que lo contiene deja de ser válido."""
    for inicio, fin in tramos:
        if texto[fin:fin + 1] in ('"', "'") and texto[fin - 1] == "\\":
            fin -= (fin - _inicio_barras(texto, fin)) % 2
        if inicio < fin:
            yield inicio, fin


# La credencial de una dirección: lo oculto acaba en su arroba y el servidor y la ruta siguen a la vista.
_DIRECCION_RE = re.compile(r"://([^\s/?#@\"'<>]*)@[A-Za-z0-9.-]+(?::\d{1,5})?(?:/[\w.~+%-]*)*")
_CIERRE_DE_DIRECCION_RE = re.compile(r"[,)\]};.:]{0,3}")
_PARECE_UN_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9])(?!(?:[A-Z]?[a-z]+|[0-9]+)(?![A-Za-z0-9]))[A-Za-z0-9]{8,}")   # `x7Kq2Lm9`, no `servidor`
_PIEZA_DE_RUTA_RE = re.compile(r"[^._~+%-]+")
_PIEZA_CLARA_RE = re.compile(r"[^\W\d_]*[0-9]{0,2}")   # `repo`, `v2`, `12`


def _ruta_clara(ruta):
    """¿Son nombres corrientes todos los componentes? Un código (`a1b2-c3d4`, `4821`) puede ser parte de la credencial: sigue oculto."""
    for componente in ruta.split("/"):
        piezas = _PIEZA_DE_RUTA_RE.findall(componente)
        if sum(any(c.isdigit() for c in pieza) for pieza in piezas) > 1 or not all(map(_PIEZA_CLARA_RE.fullmatch, piezas)):
            return False
    return True


def _sin_el_servidor(texto, tramos):
    """Recorta en la arroba el tramo que empieza en la credencial de una dirección y se lleva también su servidor y su ruta.

    Solo si lo que se destapa no puede ser un secreto: ni consulta, ni otra arroba, ni una racha de letras y cifras mezcladas, ni un
    código en la ruta. En otro caso sigue oculto entero, y `revisar` lo cuenta como recorte."""
    if "@" not in texto or "://" not in texto:
        return tramos
    credenciales, k, salida = [(m.start(1), m.end(1), m.end()) for m in _DIRECCION_RE.finditer(texto)], 0, []
    for inicio, fin in tramos:
        while k < len(credenciales) and credenciales[k][1] <= inicio:
            k += 1
        if k < len(credenciales):
            desde, arroba, final = credenciales[k]
            if desde <= inicio < arroba < fin and final <= fin and _CIERRE_DE_DIRECCION_RE.fullmatch(texto, final, fin):
                visto = texto[arroba:final]
                if not _ANCHO_RE.search(visto) and not _PARECE_UN_TOKEN_RE.search(visto) and _ruta_clara(visto.partition("/")[2]):
                    fin = arroba
        salida.append([inicio, fin])
    return salida


def _tramos_de_la_pasada(texto):
    """Lo que hay que ocultar en `texto`: lo que ocultaba la 5.0.1 y lo que ocultan las reglas de ahora, unido.

    Todas las reglas miran el texto original, así que ninguna esconde a otra el principio de un secreto. Si hay claves privadas,
    miran también el texto con ellas ya sustituidas (como la 5.0.1 y como ahora): la marca lleva un espacio y corta el valor
    anterior, y tras `-----END …-----` empieza otro secreto. La unión garantiza que no se oculta menos en ningún caso."""
    tramos, vistas = _tramos_pem(texto), [[]]
    if "PRIVATE KEY" in texto:
        for bloques in (_tramos_pem_completos(texto), _tramos_pem_5_0_1(texto)):
            if bloques not in vistas:
                vistas.append(bloques)
    for bloques in vistas:
        vista = _Vista(texto)
        vista.sustituir(bloques, REDACTADO)
        ahora = copy.copy(vista)
        ahora.sustituir(_tramos_de_ahora(vista.texto), REDACTADO)
        tramos.extend(ahora.ocultos())
        for regla in _REGLAS_5_0_1:
            vista.sustituir(regla(vista.texto), REDACTADO)
        tramos.extend(vista.ocultos())
    return _sin_el_servidor(texto, _unir_tramos(tramos))


def _tramos_de_ahora(texto):
    """Las reglas de ahora, todas sobre el mismo texto: no ven los marcadores de las otras, que cortarían un valor."""
    tramos = _tramos_comunes(texto, borde_derecho=False)
    tramos.extend(m.span("sec") for m in _cabeceras_bearer(texto) if not _es_palabra_corriente(m["sec"]))
    tramos.extend(_tramos_jwt_con_borde(texto))
    for patron in _CABECERAS_LOCALES_RE:
        tramos.extend(m.span("sec") for m in patron.finditer(texto))
    tramos.extend(_tramos_argumentos(texto))
    tramos.extend(_tramos_asignaciones(texto, anidadas=True))
    return _unir_tramos(_sin_barra_de_comilla(texto, _unir_tramos(tramos)))


def _ocultar(texto):
    """La `_Vista` con los secretos ya sustituidos: su texto y los tramos del original que han quedado ocultos.

    Repite la pasada hasta que el texto no cambia: un secreto unido a otro puede reconocerse solo cuando el primero ya es un
    marcador, y así una segunda llamada da lo mismo que la primera."""
    vista = _Vista(texto)
    for _ in range(_PASADAS_LOCALES):
        anterior, piezas = vista.texto, vista.piezas
        vista.sustituir(_tramos_de_la_pasada(anterior), REDACTADO)
        if vista.texto == anterior:
            vista.piezas = piezas
            break
    return vista


def redactar(texto):
    """Sustituye los secretos evidentes por REDACTADO conservando el prefijo (`token=`, `Bearer `)."""
    return _ocultar(str(texto)).texto


def revisar(valor, donde="el texto"):
    """`(redactado, motivo, mensaje)` de un texto o de una estructura JSON. Es lo que usa quien guarda o entrega a un agente.

    Sin motivo, todo lo que se ha ocultado son valores delimitados. Con motivo (una clave de `RECORTES`), ocultar se lleva algo más
    y hay que rechazar: el mensaje dice en qué texto, en qué línea y qué hacer. La decisión sale de los mismos tramos que se han
    ocultado, y en una estructura se toma sobre cada valor original, no sobre el JSON ya escrito."""
    recortes = []
    limpio = _revisar(valor, recortes)
    if not recortes:
        return limpio, None, None
    motivo, linea = recortes[0]
    return limpio, motivo, f"En {donde}, línea {linea}: {RECORTES[motivo]}"


# Lo que no se ve o cambia el orden de lo que se ve: controles, formato (bidi, ancho cero), sustitutos, uso privado, sin asignar,
# separadores de línea y todo espacio que no sea el normal. Más los que Unicode clasifica como letra, marca o símbolo y se pintan vacíos:
# se reconocen por lo que su nombre dice que son (relleno, hueco, unión, selector), no por una lista. Los signos de puntuación con uno
# de esos nombres sí tienen dibujo, y `␢` también.
_CATEGORIAS_INVISIBLES = frozenset(("Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp", "Zs"))
_VACIO_POR_NOMBRE_RE = re.compile(r"\bFILLER\b|\bBLANK\b|JOINER\b|\bSELECTOR\b|OBJECT REPLACEMENT|NULL NOTEHEAD|VOWEL INHERENT|PLANE SPACE\b")
_CORRIENTE_RE = re.compile(r"[\n\t -~]*")


@lru_cache(maxsize=4096)
def _no_se_ve(letra):
    clase = unicodedata.category(letra)
    return (letra == "⟨" or clase in _CATEGORIAS_INVISIBLES
            or clase[0] != "P" and letra != "\u2422" and _VACIO_POR_NOMBRE_RE.search(unicodedata.name(letra, "")) is not None)


def visible(texto, emoji=False):
    """`texto` con cada carácter invisible, de control o bidireccional escrito como `⟨U+202E⟩`. Los saltos y tabuladores siguen igual.

    Es reversible: el propio `⟨` también se escribe así, y un texto no puede imitar una marca. Con `emoji`, se deja tal cual el selector que
    solo elige el dibujo de un símbolo (`⚠️`): para documentos, nunca para una orden."""
    if _CORRIENTE_RE.fullmatch(texto):
        return texto
    salida = []
    for i, letra in enumerate(texto):
        if " " <= letra <= "~" or letra in "\n\t":
            salida.append(letra)
        elif emoji and letra == "\ufe0f" and i and unicodedata.category(texto[i - 1]) in ("So", "Sm"):
            salida.append(letra)
        elif _no_se_ve(letra):
            salida.append(f"⟨U+{ord(letra):04X}⟩")
        else:
            salida.append(letra)
    return "".join(salida)


def redactar_valores(valor):
    """`redactar` sobre cada texto de una estructura JSON. Redactar el JSON ya escrito puede llevarse sus comillas y llaves."""
    return revisar(valor)[0]


_NOMBRE_QUE_DECIDE_RE = re.compile(r"(?i)(?:" + _CLAVES_SENSIBLES + r"|authorization|curl|mysql|mariadb)")


def _dentro(tramos, inicio, fin):
    return [(max(a, inicio) - inicio, min(b, fin) - inicio) for a, b in tramos if a < fin and b > inicio]


def _revisar_texto(texto, recortes, rodeado=(), delante=""):
    """Un texto suelto. `rodeado` son los tramos que además oculta lo que lo rodea, y `delante`, lo que se ve justo antes de él."""
    vista = _ocultar(texto)
    limpio, ocultos = vista.texto, list(vista.ocultos())
    if rodeado:
        unidos = [tuple(tramo) for tramo in _unir_tramos([*ocultos, *rodeado])]
        if unidos != ocultos:
            ocultos, limpio = unidos, redactar(_redactar_tramos(texto, unidos, REDACTADO))
    if ocultos and not recortes:
        base = len(delante)
        recorte = _recorte(delante + texto, [(a + base, b + base) for a, b in ocultos])
        if recorte:
            recortes.append((recorte[0], texto.count("\n", 0, max(0, recorte[1] - base)) + 1))
    return limpio


def _revisar(valor, recortes):
    if isinstance(valor, str):
        return _revisar_texto(valor, recortes)
    if isinstance(valor, list):
        if len(valor) < 2 or not all(isinstance(hijo, str) for hijo in valor):
            return [_revisar(hijo, recortes) for hijo in valor]
        limpio, inicio = [], 0                           # pueden ser los argumentos de una orden: `["curl", "-u", "ana:…"]`
        ocultos, k = list(_ocultar(" ".join(valor)).ocultos()), 0
        for hijo in valor:
            fin = inicio + len(hijo)
            while k < len(ocultos) and ocultos[k][1] <= inicio:
                k += 1
            hasta = k
            while hasta < len(ocultos) and ocultos[hasta][0] < fin:
                hasta += 1
            limpio.append(_revisar_texto(hijo, recortes, _dentro(ocultos[k:hasta], inicio, fin)))
            inicio = fin + 1
        return limpio
    if not isinstance(valor, dict):
        return valor
    limpio, repetidas = {}, {}
    for clave, hijo in valor.items():
        nombre = _revisar_texto(clave, recortes) if isinstance(clave, str) else clave
        while nombre in limpio:                          # dos claves ocultas dan la misma marca: ninguna entrada se pierde
            repetidas[nombre] = repetidas.get(nombre, 1) + 1
            nombre = f"{nombre} ({repetidas[nombre]})"
        if isinstance(hijo, str) and hijo and isinstance(clave, str) and _NOMBRE_QUE_DECIDE_RE.search(clave):
            delante = clave + ": "                       # el nombre decide si el valor es un secreto
            fin = len(delante) + len(hijo)
            tramos = [(0, len(hijo))] if es_clave_sensible(clave) else _dentro(_ocultar(delante + hijo).ocultos(), len(delante), fin)
            limpio[nombre] = _revisar_texto(hijo, recortes, tramos, delante)
        else:
            limpio[nombre] = _revisar(hijo, recortes)
    return limpio


# ---- anonimizar (panel-redesign T-04, CA-41) — FUERA del bloque replicado: solo vive aquí --------
ANON_RAIZ = "."
ANON_HOME = "~"
ANON_USUARIO = "<usuario>"
ANON_CORREO = "<correo>"
_MARCAS_PROPIAS = frozenset(m for m in (ANON_RAIZ, ANON_HOME, ANON_USUARIO, ANON_CORREO)
                            if m.startswith("<") and m.endswith(">"))
_ANON_USUARIO_MIN = 3   # «a», «yo»: un usuario tan corto casaría con palabras corrientes
# Local-part y dominio con TLD alfabético: «chart.js@4.5.1» o «@playwright/test» no son correos.
# `git@servidor:org/repo` es la dirección de un repositorio: `git` no es una persona.
_CORREO_RE = re.compile(r"(?<![\w.%+\-])(?!git@[\w.\-]+:[^\s:])[\w.%+\-]+@[\w\-]+(?:\.[\w\-]+)*\.[A-Za-z]{2,}(?![\w\-])")
_DRIVE_RE = re.compile(r"^([A-Za-z]):(?:[\\/]|$)")
_SEP = r"[\\/]+"                         # separador de ruta: barra invertida o barra, repetidas
_ANTES_RUTA = r"(?<![\w.\-])"            # no empieza en mitad de un nombre («docs/home/x»)
_TRAS_RUTA = r"(?![\w\-]|\.[\w\-])"      # termina en límite de componente; un punto final sí vale


def _componentes(ruta):
    return [c for c in re.split(_SEP, ruta.strip()) if c]


def _corto_83(componente):
    """Forma corta 8.3 de Windows (`ABCDEFGHIJ` → `ABCDEF~N`) de un componente largo sin punto."""
    if "." in componente or (len(componente) <= 8 and " " not in componente):
        return None
    base = re.sub(r"[^A-Za-z0-9_$%'`\-@{}!#()&^]", "", componente)[:6]
    return re.escape(base) + r"~\d{1,4}" if base else None


def _patron_ruta(ruta):
    """Regex de una ruta absoluta con cualquier separador, en sus formas equivalentes. Windows (con
    unidad): sin distinguir mayúsculas, también `/c/…` (Git Bash), `/mnt/c/…` (WSL) y los alias 8.3. POSIX: literal.
    En una racha de barras solo se prueba la primera y, detrás de otra, una suelta: probar la racha entera desde cada una
    de sus barras costaba tiempo cuadrático."""
    ruta = str(ruta).strip()
    unidad = _DRIVE_RE.match(ruta)
    partes = _componentes(ruta[2:] if unidad else ruta)
    if not partes:
        return None   # la raíz «/» o una unidad sola borrarían toda ruta absoluta
    if unidad:
        cuerpo = _SEP.join("(?:" + re.escape(p) + ("|" + _corto_83(p) if _corto_83(p) else "") + ")" for p in partes)
        letra = re.escape(unidad.group(1))
        return re.compile(_ANTES_RUTA + "(?:" + letra + ":|(?:/mnt|/cygdrive)?/" + letra + ")" + _SEP + cuerpo + _TRAS_RUTA, re.I)
    return re.compile(r"(?:(?<![\w.\-\\/])" + _SEP + r"|(?<=[\\/])[\\/])" + _SEP.join(re.escape(p) for p in partes) + _TRAS_RUTA)


def _patron_con_guiones(ruta):
    """La carpeta personal como nombre de una carpeta de proyectos de Claude Code, que cambia cada signo por un guion
    (`C--Users-ana-demo`). Una ruta POSIX de un solo tramo (`/root`) se confundiría con una opción (`-root`)."""
    ruta = str(ruta).strip().rstrip("\\/")
    unidad = _DRIVE_RE.match(ruta + "/")
    if len(_componentes(ruta)) < 2:
        return None
    return re.compile(r"(?<!\w)" + re.escape(re.sub(r"[^A-Za-z0-9]", "-", ruta)) + r"(?!\w)", re.I if unidad else 0)


def _alias(valor):
    if valor is None or isinstance(valor, (str, bytes)) or hasattr(valor, "__fspath__"):
        valor = [valor]
    return [str(v) for v in valor if v is not None and str(v).strip()]


def _marca_usuario(m):
    """Sustituye el usuario salvo que sea EXACTAMENTE el interior de una marca que produce este
    módulo (`<usuario>`, `<correo>`: constantes `ANON_*` entre `<>`, en minúsculas): así `anonimizar`
    es idempotente aunque la cuenta se llame como una marca, y un texto que se anonimiza en origen y
    otra vez al exportar no acaba en `<<usuario>>`. Cualquier otro `<…>` (`<jdoeuser>`) se anonimiza."""
    texto = m.string
    marca = texto[m.start() - 1:m.end() + 1]
    return m.group(0) if marca in _MARCAS_PROPIAS else ANON_USUARIO


def anonimizar(texto, raiz, home, usuario):
    """Quita los datos personales de un texto que va a un HTML/JSON del panel (CA-41).

    Función PURA: no lee el entorno, el disco ni la plataforma; lo que se anonimiza son
    exactamente los argumentos. `raiz` y `home` aceptan una ruta (str/Path) o una lista de alias
    equivalentes; `usuario` es el nombre de la cuenta del sistema. Sustituye, en este orden:
      1. la raíz del proyecto → `.` (antes que el home: suele estar dentro de él);
      2. el home → `~`;
      3. los correos → `<correo>` (antes que el usuario: `ana@x.org` no deja `<usuario>@x.org`);
      4. el usuario como palabra entera → `<usuario>`, sin distinguir mayúsculas.
    Las rutas casan con barra invertida o `/`, solo en límite de componente y nunca dentro de una ruta
    relativa; las de Windows (con unidad) sin distinguir mayúsculas y también como `/c/…`, `/mnt/c/…` y con
    sus nombres cortos 8.3; el home, también con guiones (`C--Users-ana-demo`). Un usuario de menos de 3 caracteres, la raíz `/` o una unidad sola
    se ignoran. Va DESPUÉS de `redactar` (ver el orden del módulo)."""
    texto = str(texto)
    for valor, marca, formas in ((raiz, ANON_RAIZ, (_patron_ruta,)), (home, ANON_HOME, (_patron_ruta, _patron_con_guiones))):
        for patron in filter(None, (forma(r) for r in sorted(_alias(valor), key=len, reverse=True) for forma in formas)):
            texto = patron.sub(marca, texto)
    texto = _CORREO_RE.sub(ANON_CORREO, texto)
    usuario = str(usuario or "").strip()
    if len(usuario) >= _ANON_USUARIO_MIN:
        texto = re.sub(_ANTES_RUTA + re.escape(usuario) + r"(?![\w\-])", _marca_usuario, texto, flags=re.I)
    return texto


def hogares_con_alias(hogares):
    """Los hogares dados MÁS sus formas larga y corta 8.3 reales (solo Windows, por la API del sistema).

    `anonimizar` es pura y solo deduce nombres cortos por heurística; aquí se añaden los que el sistema de ficheros
    asigna de verdad (`GetShortPathNameW`/`GetLongPathNameW`), para que un hogar mostrado en cualquiera de las dos
    formas se sustituya. Fuera de Windows, o si un nombre no existe, devuelve la lista tal cual."""
    lista = [str(h) for h in _alias(hogares)]
    if os.name != "nt":
        return lista
    import ctypes
    extra = []
    for ruta in lista:
        for funcion in ("GetShortPathNameW", "GetLongPathNameW"):
            try:
                buffer = ctypes.create_unicode_buffer(1024)
                if getattr(ctypes.windll.kernel32, funcion)(ruta, buffer, 1024) and buffer.value:
                    extra.append(buffer.value)
            except (OSError, AttributeError):
                continue
    return sorted(set(lista) | set(extra))


# Cuentas que no dicen quién es nadie: «root» en una frase es una palabra, no una persona. La carpeta personal se quita igual.
# De sistema o de reparto, de integración continua y servicios, de rol, y nombres de los programas que ejecutan el plugin.
_CUENTAS_GENERICAS = frozenset(("root", "admin", "administrator", "administrador", "user", "usuario", "runner", "node", "ubuntu", "vscode",
                                "codespace", "test", "guest", "users", "home", "default", "public", "system", "service", "daemon", "nobody", "local", "demo", "vagrant",
                                "debian", "fedora", "centos", "alpine", "arch", "linux", "windows", "ci", "cd", "build", "builder", "deploy", "deployer", "release", "agent",
                                "worker", "docker", "container", "podman", "jenkins", "gitlab", "github", "actions", "circleci", "azure", "aws", "git", "www", "web", "app",
                                "api", "server", "backup", "postgres", "mysql", "redis", "nginx", "apache", "dev", "devel", "developer", "development", "desarrollo", "desarrollador",
                                "ops", "devops", "qa", "tester", "staging", "production", "support", "claude", "codex", "opencode", "python", "code"))


def anonimizar_aqui(valor, raiz):
    """`anonimizar` con la carpeta personal y la cuenta de quien ejecuta, en cada texto de `valor` (texto, lista u objeto).

    Es la salida hacia un fichero versionado: sí lee el entorno. Va DESPUÉS de `redactar` y ANTES de cortar, para que un correo
    partido por el corte no deje su mitad."""
    raiz = os.path.abspath(str(raiz))
    hogares = [h for h in (os.path.expanduser("~"), os.environ.get("USERPROFILE"), os.environ.get("HOME")) if h and h != "~"]
    usuario = os.environ.get("USERNAME") or os.environ.get("USER") or os.environ.get("LOGNAME") or ""
    fijos = (sorted({raiz, os.path.realpath(raiz)}), hogares_con_alias(sorted(set(hogares))),
             "" if usuario.lower() in _CUENTAS_GENERICAS else usuario)

    def limpio(dato):
        if isinstance(dato, str):
            return anonimizar(dato, *fijos)
        if isinstance(dato, dict):
            return {clave: limpio(hijo) for clave, hijo in dato.items()}
        return [limpio(hijo) for hijo in dato] if isinstance(dato, (list, tuple)) else dato
    return limpio(valor)


# ---- redactar_para (kairos-memory T-01) — FUERA del bloque replicado: solo vive aquí ---------------
# Redacción POR DESTINO: lo que se envía a un servidor externo (memoria, documentación) se redacta con el
# marcador que ESE servidor acepta como valor seguro, sustituyendo el valor COMPLETO, esquema incluido
# (`Authorization: [REDACTADO]`, nunca `Bearer [REDACTADO]`). Es más agresiva que `redactar()` a
# propósito: replica las reglas de detección del servidor de memoria (repo knowledge-graphs,
# `server/memory_platform/privacy.py:15-59`, 2026-12-09) y añade los patrones de su hito B. Si el servidor
# redactara algo que el cliente dejó pasar, el contenido cambiaría DESPUÉS de hashearlo y la escritura
# idempotente chocaría. Ante la duda, tapa de más; lo que no se puede redactar sin riesgo (comilla sin
# cerrar, bloque privado o PEM incompleto) lanza `RedaccionInvalida`: nunca devuelve texto parcial.
# `redactar()`, `REDACTADO` y lo que lee `journal.py` no cambian (ADR-016).
class RedaccionInvalida(ValueError):
    """El texto no se puede redactar sin riesgo; `codigo` dice por qué (no se envía ni se encola)."""

    def __init__(self, codigo, mensaje):
        super().__init__(mensaje)
        self.codigo = codigo


# Nombres de secreto: los del servidor (privacy.py:25) más `*_key` y `*_pass` del hito B. Se comparan tras
# normalizar camelCase y `.`/`-` a `_` (privacy.py:29-31), así `dbPassword` o `aws.secret-access-key` casan.
_NOMBRE_SECRETO_RE = re.compile(
    r"(?:^|_)(?:password|passwd|pwd|passphrase|secret|token|credentials?|api_?key|access_?key(?:_id)?"
    r"|secret_access_key|access_token|client_secret|private_key|connection_string|authorization|cookie|dsn)$"
    r"|^pgpassword$|_(?:key|pass)$", re.I)
# `*_key` que nunca guardan un secreto: sin esta lista, `idempotency_key` o `primary_key` se taparían.
_NOMBRES_NO_SECRETOS = frozenset((
    "primary_key", "foreign_key", "sort_key", "partition_key", "range_key", "hash_key", "row_key",
    "cache_key", "idempotency_key",
    "public_key", "cluster_key"))
_ESCAPE_UNICODE_RE = re.compile(r"(?<!\\)\\+u([0-9a-fA-F]{4})")
_CAMEL_RE = re.compile(r"([a-z0-9])([A-Z])")
# Nombre delante de `:`/`=`, con comillas (también escapadas, JSON dentro de una cadena): privacy.py:26.
# El servidor también empieza un nombre justo detrás de `\`: `\nDB_PASSWORD=` es `nDB_PASSWORD`, nombre
# de secreto por su sufijo. Dos alternativas para casar lo mismo en tiempo lineal:
#  1. la del servidor, pero sin empezar tras `\`: una racha de barras la recorre una sola vez, desde la
#     primera (reintentar `\\*["']` en cada barra de la racha es el coste cuadrático del servidor);
#  2. detrás de `\`: comilla opcional sin barras y primer carácter `[A-Za-z_]` o `\uXXXX` con UNA barra;
#     así cada posición de la racha se descarta en O(1) y el nombre (y el final) son los del servidor.
_NOMBRE_CUERPO = r"""(?:[A-Za-z0-9_.-]|\\+u[0-9a-fA-F]{4}){0,127}"""
_NOMBRE_FIN = r"""(?:\\*["'])?\s*(?:\+(?==))?(?:=>|%3[dD]|[:=：＝﹦])\s*"""
# El espacio Unicode se reconoce con \s o isspace. CR y LF separan las líneas YAML.
_ESPACIO_HORIZONTAL = r"[^\S\r\n]"
# En la vista que separa por LF, un CR aislado todavía pertenece a su línea.
_ESPACIO_EN_LINEA_LF = r"[^\S\n]"
_ESPACIOS_EN_LINEA_LF_RE = re.compile(_ESPACIO_EN_LINEA_LF + "*")
_ESPACIO_DE_ENVIO_RE = re.compile(r"[^\S \t\r\n]")
_SEPARADOR_ASIGNACION_RE = re.compile(r"[:=：＝﹦]|%3[dD]")
_NOMBRE_ANCHO_RE = re.compile(r"(?<![Ａ-Ｚａ-ｚ０-９＿．－])([Ａ-Ｚａ-ｚ０-９＿．－]+)\s*[=:＝：﹦]\s*")
_NOMBRE_ANCHO_TRAD = {i: i - 0xfee0 for i in range(0xff01, 0xff5f)}
_FLAGS_SECRETOS_RE = re.compile(
    r"""(?<![^\s"';({=])(?:--(?P<largo>[A-Za-z_][A-Za-z0-9_.-]{2,127})(?:=\s*|"""
    + _ESPACIO_HORIZONTAL + r"""+(?=[^=\s])|[ \t]+(?=[^= \t\r\n\f\v]))|-(?P<corto>[A-Za-z_][A-Za-z0-9_.-]{2,127})=\s*)"""
    r"""|\$\{[A-Za-z_][A-Za-z0-9_]*:-(?P<defecto>[A-Za-z_][A-Za-z0-9_.-]{2,127})=\s*""")
_POSIBLE_FLAG_RE = re.compile(r"-[-A-Za-z_]")


def _patron_nombres(fin, comillas=r"""["']""", cuerpo=_NOMBRE_CUERPO):
    return re.compile(
        r"(?<![A-Za-z0-9_.\\-])((?:\\*" + comillas + r")?((?:[A-Za-z_]|\\+u[0-9a-fA-F]{4})"
        + cuerpo + ")" + fin + ")"
        r"|(?<=\\)(" + comillas + r"?((?:[A-Za-z_]|\\u[0-9a-fA-F]{4})" + cuerpo + ")" + fin + ")")


_NOMBRES_RE = _patron_nombres(_NOMBRE_FIN)
# Valores que el servidor ya da por seguros (privacy.py:27) y su prefijo seguro (privacy.py:39).
_VALOR_SEGURO_RE = re.compile(
    r"^(?:\[(?:REDACTED|REDACTADO)\]|REDACTED|REDACTADO|changeme|replace[_ -]?me|example-placeholder-value"
    r"|<(?:REDACTED|SECRET|PASSWORD|TOKEN|API_KEY|YOUR_[A-Z_]+)>|\$\{[A-Za-z_][A-Za-z0-9_]*\})$", re.I | re.ASCII)
_PREFIJO_SEGURO_RE = re.compile(r"""(?:\[(?:REDACTED|REDACTADO)\]|\$\{[A-Za-z_][A-Za-z0-9_]*\})(?=$|[ \t\r\n\f\v,;)&}\]"']|\\+["'])""",
                                re.I | re.ASCII)
_COMILLA_VALOR_RE = re.compile(r"""(\\*)(["'])""")
_FIN_VALOR_RE = re.compile(r"""[ \t\r\n\f\v;,)&}\]"']""")
_FIN_VALOR_LEGADO_RE = re.compile(r"""[\r\n&}\]"']""")
_TRAS_MARCADOR_RE = re.compile(r"""$|[ \t\r\n\f\v,;)&}\]"']""")
_ESCALAR_JSON_SEGURO_RE = re.compile(r"null(?=[ \t\r\n]*[,}])")
_PASS_BOOLEAN_RE = re.compile(r"""(?:true|false)(?=$|[ \t\r\n\f\v;,)&}\]])""", re.I | re.ASCII)
_BASIC_PARA_RE = re.compile(r"Basic[ \t]+", re.I | re.ASCII)
_BEARER_PARA_RE = re.compile(r"(?:Bearer|Token)[ \t]+", re.I | re.ASCII)
_BASIC_CONTINUACION_RE = re.compile(r"(?:\r\n|[\r\n])([ \t]*)([A-Za-z0-9+/]{8,}={0,2})(?=[ \t]*(?:[\r\n]|$))")
_FIN_LINEA_RE = re.compile(r"\r?\n")
_CLAVE_YAML_FIN = rf"""(?:\\*["'\x60])?{_ESPACIO_EN_LINEA_LF}*(?::{_ESPACIO_EN_LINEA_LF}*|\Z)"""
_CLAVE_YAML_RE = _patron_nombres(_CLAVE_YAML_FIN, r"""["'\x60]""")
# Comprobar nombres partidos por CR solo cerca de un sufijo que pueda ser sensible.
# Quitar CR de la vista del nombre evita que una racha de CR tenga múltiples particiones.
_CLAVE_YAML_TRAS_LIMITE_RE = re.compile(
    r"""((?:\\*["'\x60])?((?:[A-Za-z_]|\\+u[0-9a-fA-F]{4})""" + _NOMBRE_CUERPO + ")" + _CLAVE_YAML_FIN + ")")
_ASIGNACION_YAML_TRAS_LIMITE_RE = re.compile(
    r"""((?:\\*["'])?((?:[A-Za-z_]|\\+u[0-9a-fA-F]{4})""" + _NOMBRE_CUERPO + ")" + _NOMBRE_FIN + ")")
# Los escapes de transporte y de terminal también delimitan nombres para el oráculo.
_LIMITE_CODIFICADO_RE = re.compile(
    r"(?:\x1b|\\(?:u001[bB]|x1[bB]|e|033))\[|\x9b|"
    r"""%[0-9a-fA-F]{2}|%[uU][0-9a-fA-F]{4}|\\(?:[abfnrtv"]|"""
    r"x[0-9a-fA-F]{2}|u[0-9a-fA-F]{4}|U[0-9a-fA-F]{8})")
_FIN_CSI_YAML_RE = re.compile(r"[ -?]*[@-~]")
_HEX_ESCAPE_RE = re.compile(r"[0-9a-fA-F]{2}")
_CONTINUA_CLAVE_YAML_RE = re.compile(rf"[^:\w]*:{_ESPACIO_EN_LINEA_LF}*")
_PROPIEDAD_YAML_RE = re.compile(rf"[&!][^\s,\[\]{{}}]+(?:{_ESPACIO_HORIZONTAL}+|\Z)")
_BLOQUE_YAML_RE = re.compile(rf"[|>](?:[1-9][+-]?|[+-][1-9]?)?{_ESPACIO_HORIZONTAL}*(?:#.*)?\Z")
_POSIBLE_BLOQUE_YAML_RE = re.compile(r"[|>&!]")
_LINEA_YAML_RE = re.compile(r"([^\n]*?)(" + _FIN_LINEA_RE.pattern + r"|\Z)")
_LINEA_YAML_CR_RE = re.compile(r"([^\r\n]*)(\r\n|[\r\n]|\Z)")
_CR_SUELTO_RE = re.compile(r"\r(?!\n)")
_POSIBLE_CONTINUACION_YAML_RE = re.compile(rf"[\r\n]{_ESPACIO_HORIZONTAL}")
_INICIO_CONTINUACION_YAML_RE = re.compile(rf"(?:{_ESPACIO_HORIZONTAL}*(?:\r(?!\n)|\r?\n))*{_ESPACIO_HORIZONTAL}")
_SANGRIA_YAML_RE = re.compile(_ESPACIO_HORIZONTAL + "*")
_SANGRIA_CUERPO_YAML_RE = re.compile(rf"\r*({_ESPACIO_HORIZONTAL}*)")
_CITAS_YAML_RE = re.compile(rf"(?:{_ESPACIO_HORIZONTAL}*>)+")
_NOMBRE_BLOQUE_EXTRA_RE = re.compile(r"key|auth|sig|signature|hmac|pat|credential", re.I | re.ASCII)
_NOMBRES_BLOQUE_PUBLICOS = frozenset(("public_key", "cache_key", "partition_key", "foreign_key",
                                    "idempotency_key", "primary_key", "sort_key", "hash_key", "range_key", "row_key"))
_PRIVADO_CANDIDATO_RE = re.compile(r"<\s*/?\s*private\b", re.I | re.ASCII)
_PRIVADO_TAG_RE = re.compile(r"<\s*(/?)\s*private\s*>", re.I | re.ASCII)
# Formatos y límites de token del contrato de privacidad del servidor.
_OPENAI = re.compile(r'sk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{32,}(?![A-Za-z0-9_-])')
_AWS = re.compile(r'AKIA[A-Z0-9]{16}(?![A-Z0-9])')
_BEARER = re.compile(r'Bearer[ \t]+(?=(?P<sec>eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}|[A-Za-z0-9._~+/=-]{16,}))',
                     re.IGNORECASE | re.ASCII)
# La de la 5.0.1, que consume la credencial.
_BEARER_5_0_1 = re.compile(r'Bearer[ \t]+(?:eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}|[A-Za-z0-9._~+/=-]{16,})',
                           re.IGNORECASE | re.ASCII)
_PROVIDER = re.compile(r'(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|xox[baprs]-[A-Za-z0-9-]{16,}|AIza[A-Za-z0-9_-]{30,})')
_PREFIJOS_5_0_1 = (
    r'sk_live_[A-Za-z0-9]{24,}|sk_test_[A-Za-z0-9]{24,}|rk_live_[A-Za-z0-9]{24,}'
    r'|glpat-[A-Za-z0-9_-]{20,}|hf_[A-Za-z0-9]{30,}|npm_[A-Za-z0-9]{36,}|mp_[A-Za-z0-9_-]{43,}'
)
_TOKEN_PREFIJO_5_0_1_RE = re.compile('(?:' + _PREFIJOS_5_0_1 + ')')
_TOKEN_PREFIJO_RE = re.compile('(?:' + _PREFIJOS_5_0_1 + r'|mpo_[A-Za-z0-9_-]{43,}|kinv_[A-Za-z0-9_-]{43,}|GOCSPX-[A-Za-z0-9_-]{20,})')
_CURL_COMMAND = re.compile(r'curl(?:\.exe)?', re.IGNORECASE | re.ASCII)
_CURL_WRAPPERS = frozenset(('sudo', 'env'))
_CURL_LONG = r'--(?:proxy-)?user'
_CURL_SHORT = r'-[A-Za-z0-9#]*?[uU]'
_CURL_MARKER = re.compile(
    r'(?P<command>(?i:curl(?:\.exe)?))(?=[ \t\f\v\\\x60^])'
    r'|(?:^|(?<=[ \t\r\n\f\v]))(?P<option>' + _CURL_LONG + r'(?:[ \t]+|=)|' + _CURL_SHORT + r'[ \t]*)'
    r'''|(?:^|(?<=[ \t\r\n\f\v]))(?:-d[ \t]*|--data(?:-[a-z]+)?(?:[ \t]+|=))(?P<data>["'])'''
    r'''|(?P<continued>[\\\x60^]\r?\n)|[\r\n;&|]''', re.ASCII,
)
_CURL_USER = re.compile(r'''(?P<quote>["']?)[^ \t\r\n\f\v:'";&|<>]*:''')
# Una lista que arranca dentro de un argumento no puede superar el primer
# elemento entre comillas. Así la búsqueda de prefijos no solapa listas.
_CURL_ARGV = re.compile(
    r"""\[[ \t\r\n]*(?:(?P<wrapper>["'])(?i:(?:[^"'\r\n]*[/\\])?(?:sudo|env))(?P=wrapper)[ \t\r\n]*,[ \t\r\n]*"""
    r"""(?:(?P<item>["'])[^"'\r\n]*(?P=item)[ \t\r\n]*,[ \t\r\n]*)*?)?"""
    r"""(?P<quote>["'])(?i:(?:[^"'\r\n]*[/\\])?curl(?:\.exe)?)(?P=quote)(?=[ \t\r\n]*,)""",
    re.ASCII,
)
_CURL_SPLIT_USER = re.compile(r"""(?P<quote>["'])[^ \t\r\n\f\v'";&|<>]*(?P=quote):""")
_CURL_ARG = re.compile(r'''[ \t\r\n]*,[ \t\r\n]*(?P<quote>["'])(?P<arg>(?:\\[\s\S]|(?!(?P=quote))[^\\])*)(?P=quote)''')
_CURL_ARG_OPTION = re.compile(r'(?:' + _CURL_LONG + r'(?==|\Z)=?|' + _CURL_SHORT + r')', re.ASCII)
_CURL_ARG_USER = re.compile(r'[^:]*:')
_CURL_QUOTED_ARG = {
    '"': re.compile(r'(?:[^"\\]|\\[\s\S])*"'),
    "'": re.compile(r"[^']*'"),
}
_CURL_VALUE = {
    '': re.compile(r'''(?:[^ \t\r\n\f\v"'\\;&|<>]|\\[^\r\n])*'''),
    '"': re.compile(r'(?:[^"\\\r\n]|\\[^\r\n])*'),
    "'": re.compile(r"[^'\r\n]*"),
}
_CURL_CLEAN_PASSWORD = re.compile(
    r'''\[(?:REDACTED|REDACTADO)\](?=\\|$|[ \t\r\n\f\v"';&|<>])''', re.IGNORECASE | re.ASCII,
)
_NUMERIC_USER = re.compile(r'[0-9]+:[0-9]+\Z')
_WORD = re.compile(r'[A-Za-z0-9_]')
_UNICODE_WORD = re.compile(r'\w')
_AWS_WORD = re.compile(r'[A-Z0-9]')
_SK_WORD = re.compile(r'[A-Za-z0-9_-]')
_COMILLAS = frozenset(('"', "'"))
_HEX_CHARS = frozenset('0123456789abcdefABCDEF')
_STRIPE_CORTA_RE = re.compile(r"(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{16,}")
# Las cuatro familias de Stripe con la longitud real de una clave, siga lo que siga (`-`, `_`, una letra no ASCII).
_STRIPE_RE = re.compile(r"(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{24,}")
# También cubre prefijos locales más cortos o pegados a un sufijo.
_HF_NPM_RE = re.compile(r"(?:hf|npm)_([A-Za-z0-9]{30,})")
_ESQUEMA_DSN = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+.-")
_LETRA_ASCII = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz")
_DSN_USUARIO_RE = re.compile(r"""[^ \t\r\n\f\v/@"'<>]*""")
_DSN_HOST_RE = re.compile(r"""[^ \t\r\n\f\v"'<>]+""")
# Alta entropía, CONSERVADOR: solo con una palabra de secreto en las 40 posiciones anteriores de la misma
# línea. Se conservan los hexadecimales, las referencias propias y los identificadores sin dígitos.
_ENTROPIA_CONTEXTO_RE = re.compile(
    r"(?i)\b(?:api[ _-]?key|secret|secreto|token|password|passwd|passphrase|contrase[ñn]a|clave|credentials?"
    r"|credencial(?:es)?|auth|bearer|private[ _-]?key|access[ _-]?key)\b")
_ENTROPIA_SOLA_RE = re.compile(r"[A-Za-z0-9]{20,}")
_ENTROPIA_CANDIDATA_RE = re.compile(r"(?<![A-Za-z0-9+_=-])[A-Za-z0-9+_=-]{20,}(?![A-Za-z0-9+_=-])")
_HEX_RE = re.compile(r"[0-9a-fA-F-]+")
_ENTROPIA_VENTANA = 40
_ENTROPIA_MINIMA = 3.5  # bits por carácter; una clave aleatoria de 20+ caracteres da ≥ 4


def _normalizar_nombre_secreto(clave):
    nombre = str(clave)
    if "\\" in nombre:
        nombre = _ESCAPE_UNICODE_RE.sub(lambda m: chr(int(m[1], 16)), nombre)
    if not nombre.isascii():
        nombre = nombre.translate(_NOMBRE_ANCHO_TRAD)
    nombre = nombre.strip()
    if not nombre.islower():
        nombre = _CAMEL_RE.sub(r"\1_\2", nombre)
    return nombre.replace(".", "_").replace("-", "_")


def es_nombre_secreto(clave):
    """True si el nombre identifica un secreto, salvo las claves de uso público."""
    nombre = _normalizar_nombre_secreto(clave)
    return _es_nombre_normalizado_secreto(nombre)


def _es_nombre_normalizado_secreto(nombre):
    return _NOMBRE_SECRETO_RE.search(nombre) is not None and nombre.lower() not in _NOMBRES_NO_SECRETOS


def _es_valor_seguro(valor, marcador):
    return valor == marcador or _VALOR_SEGURO_RE.fullmatch(valor) is not None


def _privados_para(texto, marcador):
    """Cada bloque `<private>…</private>` exterior → marcador; etiquetas desparejadas → excepción."""
    if _PRIVADO_CANDIDATO_RE.search(texto) is None:
        return texto
    partes, posicion, profundidad = [], 0, 0
    for candidato in _PRIVADO_CANDIDATO_RE.finditer(texto):
        tag = _PRIVADO_TAG_RE.match(texto, candidato.start())
        if tag is None or (tag.group(1) and profundidad == 0):
            raise RedaccionInvalida("bloque_privado", "las etiquetas <private> deben ir emparejadas")
        if not tag.group(1):
            if profundidad == 0:
                partes.append(texto[posicion:tag.start()])
            profundidad += 1
            continue
        profundidad -= 1
        if profundidad == 0:
            partes.append(marcador)
            posicion = tag.end()
    if profundidad:
        raise RedaccionInvalida("bloque_privado", "las etiquetas <private> deben ir emparejadas")
    partes.append(texto[posicion:])
    return "".join(partes)


def _pem_para(texto, marcador):
    """Cada clave privada → marcador; una sin su END → excepción. El servidor acepta el END de otra clase y deja ver el resto."""
    tramos = [(inicio, fin) for inicio, fin, _ in _bloques_privados(texto)]
    if tramos and tramos[-1][1] is None:
        raise RedaccionInvalida("pem_incompleto", "bloque de clave privada sin su línea END")
    return _redactar_tramos(texto, tramos, marcador)


def _limite_token(text, start, extra='', word=None):
    if not start:
        return True
    previous = text[start - 1]
    if previous not in extra and not (word.fullmatch(previous) if word else
                                      previous.isalnum() or previous in '_-'):
        return True
    if start >= 2 and text[start - 2] == '\\' and previous in 'abfnrtv"\\':
        return True
    if previous == '-' and text[start - 2:start] == ':-':
        return True
    if previous in _HEX_CHARS:
        if start >= 3 and text[start - 3] == '%' and text[start - 2] in _HEX_CHARS:
            return True
        if start >= 5 and text[start - 5:start - 2] == '%25' and text[start - 2] in _HEX_CHARS:
            return True
        for width, escape in ((2, '\\x'), (4, '\\u'), (4, '%u'), (4, '%U'), (8, '\\U')):
            if (start >= width + 2 and text.startswith(escape, start - width - 2)
                    and all(c in _HEX_CHARS for c in text[start - width:start])):
                return True
    if '@' <= previous <= '~':
        # The final byte of a CSI follows parameters/intermediates, never letters.
        at = start - 2
        while at >= 0 and ' ' <= text[at] <= '?':
            at -= 1
        if at >= 0 and text[at] == '\x9b':
            return True
        if at >= 0 and text[at] == '[':
            return text.endswith(('\x1b', r'\u001b', r'\u001B', r'\x1b', r'\x1B', r'\e', r'\033'), 0, at)
    return False


def _tramos_patron(text, pattern, word):
    for match in pattern.finditer(text):
        if _limite_token(text, match.start(), word=word):
            yield match.span()


def _inicio_argv_curl(arguments):
    wrapped = False
    for index, value in enumerate(arguments):
        if not isinstance(value, str):
            break
        basename = re.split(r'[/\\]', value)[-1]
        if _CURL_COMMAND.fullmatch(basename):
            return index + 1
        if basename.lower() in _CURL_WRAPPERS:
            wrapped = True
        elif not wrapped:
            break
    return None


def _tramos_prefijo(text, borde_derecho=True, patron=None):
    """Con `borde_derecho`, como el contrato: si sigue una letra, `_` o `-`, no es un token."""
    for match in (patron or _TOKEN_PREFIJO_RE).finditer(text):
        start, end = match.span()
        after = text[end] if borde_derecho and end < len(text) else ''
        if _limite_token(text, start) and not (after.isalnum() or after in ('_', '-')):
            yield start, end


def _valores_argv_curl(arguments):
    consumes_next = False
    for index, arg in arguments:
        if not isinstance(arg, str):
            consumes_next = False
            continue
        if consumes_next:
            consumes_next = False
            begin = 0
        else:
            option = _CURL_ARG_OPTION.match(arg)
            if not option:
                continue
            begin = option.end()
            if begin == len(arg):
                consumes_next = not arg.endswith('=')
                continue
        user = _CURL_ARG_USER.match(arg, begin)
        if user and user.end() < len(arg) and not _VALOR_SEGURO_RE.fullmatch(arg[user.end():]):
            yield index, user.end(), len(arg)


def _tramos_argv_curl(text):
    position = 0
    while command := _CURL_ARGV.search(text, position):
        position = command.end()

        def arguments():
            nonlocal position
            while argument := _CURL_ARG.match(text, position):
                position = argument.end()
                yield argument.start('arg'), argument['arg']

        for index, begin, end in _valores_argv_curl(arguments()):
            yield index + begin, index + end


def _tramos_curl(text):
    if '-' not in text:
        return
    tras_programa = False
    position = 0
    while marker := _CURL_MARKER.search(text, position):
        position = marker.end()
        if marker['command']:
            if _limite_token(text, marker.start(), extra='.'):
                tras_programa = True
            continue
        option = marker['option']
        if not option:
            if marker['data']:
                if tras_programa:
                    quoted = _CURL_QUOTED_ARG[marker['data']].match(text, position)
                    if quoted:
                        position = quoted.end()
            elif not marker['continued']:
                tras_programa = False
            continue
        if not tras_programa and not option.startswith('--'):
            continue
        user = _CURL_USER.match(text, position)
        split_user = _CURL_SPLIT_USER.match(text, position) if tras_programa and not user else None
        user = user or split_user
        if not user:
            continue
        begin = user.end()
        quote = '' if split_user else user['quote']
        if not quote and text[begin:begin + 1] in _COMILLAS:
            quote = text[begin]
            begin += 1
        if clean := _CURL_CLEAN_PASSWORD.match(text, begin):
            position = clean.end()
            continue
        value = _CURL_VALUE[quote].match(text, begin)
        position = value.end()
        if not tras_programa:
            username = user[0][len(user['quote']):]
            if username == ':' or '\\' in username or _NUMERIC_USER.fullmatch(username + value[0]):
                continue
        if value[0] and not _VALOR_SEGURO_RE.fullmatch(value[0]):
            yield value.span()


def _tramos_jwt(text):
    position = 0
    while prefix := _JWT_PREFIJO_RE.search(text, position):
        if not _limite_token(text, prefix.start(), word=_UNICODE_WORD):
            position = prefix.end()
            continue
        # Los prefijos posteriores de esta racha comparten cola y tienen menos caracteres.
        run = _JWT_RACHA_RE.match(text, prefix.end())
        position = run.end() if run else prefix.end()
        if position - prefix.end() >= 8 and (tail := _JWT_COLA_RE.match(text, position)):
            position = tail.end()
            yield prefix.start(), position


_JWT_PREFIJO_RE = re.compile("eyJ")


def _redactar_tramos(texto, tramos, marcador):
    return _aplicar_cambios(texto, ((inicio, fin, marcador) for inicio, fin in tramos))


def _aplicar_cambios(texto, cambios):
    partes, cursor = [], 0
    for inicio, fin, nuevo in cambios:
        partes.extend((texto[cursor:inicio], nuevo))
        cursor = fin
    if not partes:
        return texto
    partes.append(texto[cursor:])
    return "".join(partes)


_PATRONES_CON_LIMITE = ((_OPENAI, _SK_WORD), (_AWS, _AWS_WORD), (_PROVIDER, _UNICODE_WORD))
_COLA_SOSPECHOSA = 16


def _unir_tramos(tramos):
    """Los tramos ordenados, con los que se solapan o se tocan fundidos en uno: un solo marcador para cada trozo oculto."""
    unidos = []
    for inicio, fin in sorted(map(tuple, tramos)):
        if unidos and inicio <= unidos[-1][1]:
            unidos[-1][1] = max(unidos[-1][1], fin)
        else:
            unidos.append([inicio, fin])
    return unidos


def _tramos_anchos(texto):
    """Prefijos inequívocos con 16 o más caracteres detrás: el tramo es la racha entera, aunque lleve otro secreto unido.

    `sk-` no vale tras un escape (`\\n`, `%23`): ahí solo cuenta con la longitud del contrato, o taparía rutas como `\\ask-…`."""
    hasta = 0
    for m in _ANCHO_RE.finditer(texto):
        inicio = m.start()
        if inicio < hasta or not (inicio == 0 or not _es_palabra(texto[inicio - 1])
                                  or (m[0] != "sk-" and _limite_token(texto, inicio))):
            continue
        hasta = _JWT_RACHA_RE.match(texto, m.end()).end()
        yield inicio, hasta


def _cabeceras_bearer(texto):
    return (m for m in _BEARER.finditer(texto) if _limite_token(texto, m.start(), word=_WORD))


def _tramos_comunes(texto, borde_derecho=True):
    """Los secretos sueltos con formato conocido. Es la ÚNICA lista: la usan `redactar` y `redactar_para`.

    Los límites son los mismos salvo uno: el contrato deja en claro un token seguido de una letra no ASCII, y la local
    lo tapa igual (`borde_derecho=False`).

    Un patrón puede acabar antes que su racha de `[A-Za-z0-9_-]` (`ghp_…_ghp_…`, `AKIA…-<clave secreta>`). Si lo que queda tiene
    longitud de secreto, el tramo sigue hasta el final: no se sabe qué es, y el prefijo de un segundo secreto ya no se reconoce."""
    tramos = list(_tramos_prefijo(texto, borde_derecho))
    for patron, palabra in _PATRONES_CON_LIMITE:
        tramos.extend(_tramos_patron(texto, patron, palabra))
    tramos.extend(_tramos_patron(texto, _STRIPE_RE, _SK_WORD))
    tramos.extend(_tramos_jwt(texto))
    tramos.extend(_tramos_anchos(texto))
    tramos.extend(_tramos_hf_npm(texto))
    extendidos, fin_racha = [], 0
    for inicio, fin in _unir_tramos(tramos):
        if fin >= fin_racha:                    # la misma racha no se vuelve a recorrer para cada uno de sus secretos
            cola = _JWT_RACHA_RE.match(texto, fin)
            fin_racha = cola.end() if cola else fin
        extendidos.append((inicio, fin_racha if fin_racha - fin >= _COLA_SOSPECHOSA else fin))
    return _unir_tramos(extendidos)


def _tramos_tokens_para(texto):
    """Lo común y, solo en el envío, `Bearer` con su credencial y las claves de Stripe más cortas que las reales."""
    tramos = _tramos_comunes(texto)
    tramos.extend((m.start(), m.end("sec")) for m in _cabeceras_bearer(texto))
    tramos.extend(_tramos_patron(texto, _STRIPE_CORTA_RE, _SK_WORD))
    return _unir_tramos(tramos)


_MYSQL_RE = re.compile(r"mysql|mariadb", re.I)
_PROGRAMA_CANDIDATO_RE = re.compile(r"curl|mysql|mariadb", re.I)


def _argumentos_para(texto, marcador):
    """Credenciales de `curl -u|--user` y `mysql -p|--password=` (mismo troceo que `redactar()`)."""
    if "-" not in texto:
        return texto
    hay_programa = _PROGRAMA_CANDIDATO_RE.search(_sin_comillas(texto)) is not None
    if hay_programa:
        texto = _redactar_tramos(texto, _tramos_argv_curl(texto), marcador)
    # Las opciones largas con credenciales pueden aparecer sin el programa.
    if hay_programa or "--user" in texto or "--proxy-user" in texto:
        texto = _redactar_tramos(texto, _tramos_curl(texto), marcador)
    if not hay_programa:
        return texto
    cambios = []
    _trocear(texto, 0, 0, cambios)
    if "'" in texto or '"' in texto:
        _trocear(texto, 0, 0, cambios, trozo=_TROZO_LITERAL_RE)
    # En un comando entrecomillado, la contraseña puede incluir espacios, $(...) y piezas pegadas.
    if "-p" in texto and _MYSQL_RE.search(texto):
        servidor = _comprobador()
        for _, _, _, inicio, forma, _ in servidor._named_forms(texto):
            if not isinstance(forma, str) or forma[:2] not in ("mp", "mq"):
                continue
            fin = servidor._mysql_value_end(texto, inicio, forma[2:])
            if forma.startswith("mq"):
                cierre = texto.find(forma[2:], inicio, inicio + servidor._WINDOW)
                if cierre >= 0 and not servidor._crosses_line(texto, inicio, cierre):
                    fin = max(fin, cierre)
            if fin > inicio and not _es_valor_seguro(texto[inicio:fin], marcador):
                cambios.append((inicio, fin))
    if not cambios:
        return texto
    partes, cursor = [], 0
    for inicio, fin in sorted(cambios):
        if inicio < cursor:
            cursor = max(cursor, fin)
            continue
        partes.extend((texto[cursor:inicio], marcador))
        cursor = fin
    partes.append(texto[cursor:])
    return "".join(partes)


def _cierre_comilla(texto, inicio, fin, barras):
    """Devuelve el inicio del cierre a su nivel de escape, dejando dentro las barras del valor."""
    previas = fin - max(inicio, _inicio_barras(texto, fin))
    if previas >= barras and (previas - barras) % (2 * (barras + 1)) == 0:
        return fin - barras
    return None


def _fin_entrecomillado(texto, inicio, barras, comilla):
    """Índice donde acaba un valor abierto con `barras` barras invertidas y `comilla` (privacy.py:44-53)."""
    fin = inicio
    while True:
        fin = texto.find(comilla, fin)
        if fin < 0:
            raise RedaccionInvalida("comilla_sin_cerrar", "una asignación de secreto tiene una comilla sin cerrar")
        limite = _cierre_comilla(texto, inicio, fin, barras)
        if limite is not None:
            return limite
        fin += 1


_MARCADOR_ABIERTO_RE = re.compile(r"\$\{[A-Za-z_][A-Za-z0-9_]*")


def _llave_de_marcador(texto, inicio, corte):
    """True si `corte` es la `}` que cierra un `${NOMBRE}` abierto dentro del valor (`DB_PASS=${P}cola`): no lo termina."""
    if corte[0] != "}":
        return False
    apertura = texto.rfind("${", inicio, corte.start())
    return apertura >= 0 and _MARCADOR_ABIERTO_RE.fullmatch(texto, apertura, corte.start()) is not None


def _fin_sin_comillas(texto, inicio):
    """Localiza el delimitador del valor sin dejar una comilla escapada suelta."""
    desde = inicio
    while True:
        corte = _FIN_VALOR_RE.search(texto, desde)
        if corte and corte[0] in " \t" and (corte.start() - _inicio_barras(texto, corte.start())) % 2:
            desde = corte.end()
            continue
        if corte is not None and _llave_de_marcador(texto, inicio, corte):
            # La llave que cierra un `${NOMBRE}` dentro del valor no lo termina (`DB_PASS=${P}cola`).
            desde = corte.end()
            continue
        break
    if corte is None:
        return len(texto)
    if corte[0] == ")" and corte.end() == len(texto):
        return corte.end()
    if corte[0] not in "\"'" or corte.start() == inicio or texto[corte.start() - 1] != "\\":
        return corte.start()
    # Una asignación sin comillas puede estar dentro de una cadena escapada. Las comillas
    # interiores a otro nivel pertenecen al valor. Busca la apertura una vez por delimitador.
    aperturas = {}
    cursor = corte.start()
    while True:
        corte = _FIN_VALOR_LEGADO_RE.search(texto, cursor)
        if corte is None:
            return len(texto)
        if _llave_de_marcador(texto, inicio, corte):      # G1: la vía legado también salta la llave de `${X}`
            cursor = corte.end()
            continue
        k = corte.start()
        if texto[k] not in "\"'" or k == inicio or texto[k - 1] != "\\":
            return k
        comilla = corte[0]
        if comilla not in aperturas:
            apertura = texto.rfind(comilla, 0, inicio)
            aperturas[comilla] = apertura - _inicio_barras(texto, apertura) if apertura > 0 else 0
        barras = aperturas[comilla]
        if barras % 2:
            limite = _cierre_comilla(texto, inicio, k, barras)
            if limite is not None:
                return limite
        cursor = k + 1


def _claves_yaml_codificadas(linea, patron):
    for limite in _LIMITE_CODIFICADO_RE.finditer(linea):
        posicion = limite.end()
        if limite[0].endswith("[") or limite[0] == "\x9b":
            csi = _FIN_CSI_YAML_RE.match(linea, posicion)
            if csi:
                posicion = csi.end()
        if clave := patron.match(linea, posicion):
            yield clave
        if limite[0] == "%25" and _HEX_ESCAPE_RE.match(linea, posicion):
            if clave := patron.match(linea, posicion + 2):
                yield clave


def _cabeceras_yaml(texto, lineas):
    """Localiza nombre y dos puntos sin interpretar el prefijo de la línea."""
    pendiente = None
    valor_pendiente = None
    sangria_lf = None
    for renglon in lineas.finditer(texto):
        linea, salto = renglon.groups()
        sangria = _SANGRIA_YAML_RE.match(linea).end()
        padre = sangria if sangria_lf is None else min(sangria, sangria_lf)
        if salto == "\r":
            # Un nombre tras CR puede heredar el margen de la línea que ve el oráculo.
            if sangria_lf is None:
                sangria_lf = sangria
        else:
            sangria_lf = None
        if valor_pendiente is not None:
            yield renglon, linea, _ESPACIOS_EN_LINEA_LF_RE.match(linea).end(), valor_pendiente
            if linea.strip():
                valor_pendiente = None
        if pendiente is not None:
            continuacion = _CONTINUA_CLAVE_YAML_RE.match(linea)
            if continuacion:
                yield renglon, linea, continuacion.end(), pendiente
                if continuacion.end() == len(linea):
                    valor_pendiente = pendiente
                pendiente = None
            elif linea.strip() and not linea.lstrip().startswith("#"):
                pendiente = None
        claves = _CLAVE_YAML_RE.finditer(linea)
        if "%" in linea or "\\" in linea or "\x1b" in linea or "\x9b" in linea:
            claves = merge(claves, _claves_yaml_codificadas(linea, _CLAVE_YAML_TRAS_LIMITE_RE),
                           key=lambda clave: clave.start())
        for clave in claves:
            nombre = _normalizar_nombre_secreto((clave[2] or clave[4]).replace("\r", ""))
            nombre_secreto = _NOMBRE_SECRETO_RE.search(nombre) is not None
            if not (_NOMBRE_BLOQUE_EXTRA_RE.fullmatch(nombre) or (
                    nombre_secreto and nombre.lower() not in _NOMBRES_BLOQUE_PUBLICOS)):
                continue
            admite_plano = nombre_secreto and nombre.lower() not in _NOMBRES_NO_SECRETOS
            cabecera = (padre, linea, clave.start(), admite_plano)
            if clave[0].rstrip().endswith(":"):
                yield renglon, linea, clave.end(), cabecera
                if clave.end() == len(linea):
                    valor_pendiente = cabecera
            else:
                pendiente = cabecera


def _fin_bloque_yaml(texto, inicio, padre, prefijo, linea_valor, lineas):
    """Aplica la sangría del oráculo y admite además márgenes de texto citado."""
    es_cita = _CITAS_YAML_RE.match(prefijo) is not None
    margen = prefijo.strip()
    sangria_margen = len(prefijo) - len(prefijo.rstrip())
    if es_cita and (cita := _CITAS_YAML_RE.match(linea_valor)):
        sangria_margen = _SANGRIA_YAML_RE.match(linea_valor, cita.end()).end() - cita.end()
    fin = inicio
    for renglon in lineas.finditer(texto, inicio):
        linea = renglon[1]
        sangria = _SANGRIA_CUERPO_YAML_RE.match(linea)
        contenido = sangria.end()
        if contenido < len(linea) and contenido - sangria.start(1) <= padre:
            cita = _CITAS_YAML_RE.match(linea) if es_cita else None
            if cita:
                margen_fin = cita.end()
            elif margen and linea.startswith(margen, contenido):
                margen_fin = contenido + len(margen)
            else:
                break
            contenido_citado = _SANGRIA_YAML_RE.match(linea, margen_fin).end()
            if contenido_citado - margen_fin <= sangria_margen and (not cita or ":" in linea[contenido_citado:]):
                break
        fin = renglon.end()
    return fin


_PREFIJO_ESCALAR_YAML_RE = re.compile(rf"{_ESPACIO_HORIZONTAL}*(?:[-?]{_ESPACIO_HORIZONTAL}+)*")


def _tramos_yaml(texto, lineas, marcador):
    """Emite tramos disjuntos en orden para una lectura de los saltos de línea."""
    cursor = 0
    for renglon, linea, inicio, cabecera in _cabeceras_yaml(texto, lineas):
        padre, linea_clave, limite_prefijo, admite_plano = cabecera
        posicion = renglon.start() + inicio
        if posicion < cursor:
            continue
        valor = inicio
        while propiedad := _PROPIEDAD_YAML_RE.match(linea, valor):
            valor = propiedad.end()
        bloque = valor != inicio or _BLOQUE_YAML_RE.match(linea, valor) is not None
        if not bloque:
            # Un escalar plano bajo una clave al comienzo de línea también puede continuar indentado.
            if (not admite_plano or inicio == len(linea)
                    or not _PREFIJO_ESCALAR_YAML_RE.fullmatch(linea_clave[:limite_prefijo])
                    or _BASIC_PARA_RE.match(linea, inicio)
                    or linea.startswith(("[", "{"), inicio)
                    or not _INICIO_CONTINUACION_YAML_RE.match(texto, renglon.end())
                    or _COMILLA_VALOR_RE.match(linea, inicio) or _PREFIJO_SEGURO_RE.match(linea, inicio)
                    or (linea.startswith(marcador, inicio) and _TRAS_MARCADOR_RE.match(linea, inicio + len(marcador)))
                    or _es_valor_seguro(linea[inicio:], marcador)):
                continue
        fin = _fin_bloque_yaml(texto, renglon.end(), padre, linea_clave[:limite_prefijo], linea, lineas)
        if fin == renglon.end() and (not bloque or not admite_plano and valor == inicio):
            # Un indicador sin cuerpo no contiene un valor de entropía.
            continue
        if not bloque:
            corte = _fin_sin_comillas(linea, inicio)
            cuerpo = renglon.end()
            sangria = _SANGRIA_YAML_RE.match(texto, cuerpo).end()
            if corte > inicio:
                yield posicion, renglon.start() + corte, ""
            posicion = sangria
        cursor = fin
        salto = "\r\n" if texto.endswith("\r\n", 0, fin) else texto[fin - 1:fin]
        yield posicion, cursor, salto if salto in ("\r\n", "\r", "\n") else ""


def _bloques_yaml_para(texto, marcador):
    """Une los tramos del oráculo (LF/CRLF) y los que añade un CR como salto."""
    separador = texto.find(":")
    if separador < 0:
        return texto
    if not (_YAML_BREAK.search(texto, separador + 1) or texto.find("&", separador) >= 0
            or texto.find("!", separador) >= 0):
        return texto
    if not (_POSIBLE_BLOQUE_YAML_RE.search(texto, separador + 1)
            or _POSIBLE_CONTINUACION_YAML_RE.search(texto, separador + 1)):
        return texto
    tramos = _tramos_yaml(texto, _LINEA_YAML_RE, marcador)
    if _CR_SUELTO_RE.search(texto):
        # Ambas lecturas recorren el original: redactar una primero puede ocultar la cabecera de la otra.
        tramos = merge(tramos, _tramos_yaml(texto, _LINEA_YAML_CR_RE, marcador), key=lambda tramo: tramo[0])
    partes, cursor = [], 0
    for inicio, fin, salto in tramos:
        if inicio >= cursor:
            partes.extend((texto[cursor:inicio], marcador, salto))
        cursor = max(cursor, fin)
    if not partes:
        return texto
    partes.append(texto[cursor:])
    return "".join(partes)


_CONTAINER_TOKEN = re.compile(r'''[\[\]{}"'`\\]''')
_BACKSLASH_RUN = re.compile(r'\\+')
_ESCAPED_SPACE = re.compile(rf'(?:\\+[nrt]{_ESPACIO_HORIZONTAL}*)+')
_CONTAINER_OPENER = {']': '[', '}': '{'}

_YAML_BREAK = re.compile(r'[\r\n]')
_YAML_ITEM = re.compile(r'-(?=\s|\Z)')
_YAML_SAME_LINE_ITEM = re.compile(rf'-{_ESPACIO_HORIZONTAL}+(?=\S)')
_YAML_TAIL_PROPERTY = re.compile(rf'[&!][^\s,\[\]{{}}]+{_ESPACIO_HORIZONTAL}*')
_YAML_EMPHASIS = re.compile(rf'\*+{_ESPACIO_HORIZONTAL}*')
_POSIBLE_SECUENCIA_YAML_RE = re.compile(rf':{_ESPACIO_HORIZONTAL}*[-#&!*\r\n]')
_YAML_FIELD_QUOTE = re.compile(r'''(?<!\\)\\*["']''')
_YAML_VALUE_OPENERS = re.compile(rf'(?:-{_ESPACIO_HORIZONTAL}+)*(?:[\[{{]|{_ESPACIO_HORIZONTAL})*')
_ASCII_SPACE = ' \t\r\n\f\v'


def _inicio_barras(texto, fin):
    while fin and texto[fin - 1] == "\\":
        fin -= 1
    return fin


def _element_start(text, index, start):
    """Whether index begins a list or object element: after the opener, a comma, a colon or an equals sign.

    Spaces before it may be raw or escaped (\\n, \\r, \\t) as inside a JSON string.
    """
    index -= 1
    while index > start:
        if text[index] in _ASCII_SPACE:
            index -= 1
        elif text[index] in 'nrt' and text[index - 1] == '\\':
            index = _inicio_barras(text, index) - 1
        else:
            break
    return index >= start and text[index] in '[{,:='


_STRING_PREFIXES = frozenset(('br', 'rb', 'fr', 'rf'))


def _string_opens(text, index, start, character):
    """Whether a quote at index, or at the end of the backslash run at index, opens a string.

    A double quote opens one where an element begins. A single quote or a
    backtick also opens one after a character that is not a word character,
    or after a string prefix (b, f, r, u, br, rb, fr, rf) that does not follow
    one, so an apostrophe between two words or after a word is text.
    """
    if character != '"':
        # Before the start of the text there is no word character.
        if index < 1 or not _UNICODE_WORD.match(text[index - 1]):
            return True
        if text[index - 1] in 'bfruBFRU' and (index < 2 or not _UNICODE_WORD.match(text[index - 2])):
            return True
        if (index >= 2 and text[index - 2:index].lower() in _STRING_PREFIXES
                and (index < 3 or not _UNICODE_WORD.match(text[index - 3]))):
            return True
    return _element_start(text, index, start)


def _fin_contenedor(text, start, level=0):
    """End of the list or object that opens at start, or of the text if it never closes.

    A double quote opens a string anywhere; a single quote or a backtick where
    _string_opens says so, so an apostrophe inside or after a word is text. A
    quote after an odd run of backslashes (JSON inside a string) also opens a
    string there, and only a quote with the same escaping closes it.
    That escaping, or the one of the name (level), is the escaping of the
    enclosing string: other quotes count their backslashes at that level, and
    an unescaped double quote that does not begin an element ends the
    enclosing string, so the container does not close. Inside a string only
    its own quote closes it, and a closer of the other type closes nothing.
    """
    stack = []
    quote = None
    position = start
    while match := _CONTAINER_TOKEN.search(text, position):
        at = match.start()
        character = match[0]
        position = match.end()
        count = 0
        if character == '\\':
            run = _BACKSLASH_RUN.match(text, at).end()
            if run == len(text):
                break
            count = run - at
            character = text[run]
            position = run + 1
            if character not in '"\'`' and (count % 2 or character not in '[]{}'):
                # An odd run escapes the next character, inside or outside a string.
                continue
        if character in '"\'`':
            if quote:
                closing, width, period = quote
                if character == closing and count >= width and not (count - width) % period:
                    quote = None
            elif count % 2:
                if _string_opens(text, at, start, character):
                    quote = character, count, 2 * count + 2
                    level = level or count
            elif count % (2 * level + 2):
                continue
            elif _string_opens(text, at, start, character):
                quote = character, 0, 2 * level + 2
            elif character == '"':
                if level:
                    break
                quote = character, 0, 2
        elif quote:
            continue
        elif character in '[{':
            stack.append(character)
        elif stack and stack[-1] == _CONTAINER_OPENER[character]:
            stack.pop()
            if not stack:
                return position
    return len(text)


class _LineasYaml:
    """Line bounds that several names can ask about, each region read once."""

    def __init__(self, text):
        self.text = text
        self.end = (-1, -1)
        self.start = (0, 0)
        self.content = (-1, -1, None)
        self.column = (-1, 0)
        self.quotes = None

    def line_end(self, position):
        start, end = self.end
        if not start <= position <= end:
            found = _YAML_BREAK.search(self.text, position)
            end = found.start() if found else len(self.text)
            self.end = position, end
        return end

    def line_start(self, position):
        text = self.text
        start, checked = self.start
        if position < start:
            start, checked = 0, 0
        if position > checked:
            start = max(start, text.rfind('\n', checked, position) + 1, text.rfind('\r', checked, position) + 1)
            checked = position
        self.start = start, checked
        return start

    def name_column(self, start):
        """Indentation of the content of the line at start, past its leading dashes."""
        line, column = self.column
        if line != start:
            text = self.text
            position = _SANGRIA_YAML_RE.match(text, start).end()
            while text.startswith('-', position) and text[position + 1:position + 2].isspace() and text[position + 1] not in '\r\n':
                position = _SANGRIA_YAML_RE.match(text, position + 1).end()
            column = position - start
            self.column = start, column
        return column

    def field_quotes(self, character, count, start, end):
        """Quotes of character after exactly count backslashes in [start, end), from an index built once."""
        if self.quotes is None:
            self.quotes = {}
            for found in _YAML_FIELD_QUOTE.finditer(self.text):
                self.quotes.setdefault((found[0][-1], len(found[0]) - 1), []).append(found.end() - 1)
        positions = self.quotes.get((character, count), ())
        index = bisect_left(positions, start)
        while index < len(positions) and positions[index] < end:
            yield positions[index]
            index += 1

    def first_content(self, position):
        """First line after the break at position that is not blank or a comment.

        Returns its start, its content and the least indentation of the
        comment lines before it (None without comments). A later position in
        the same region reuses the result: its comments are a subset, so the
        indentation can only be lower, which widens the block.
        """
        start, line, result = self.content
        if start <= position < line:
            return result
        text = self.text
        origin = position
        lowest = None
        while True:
            position += 2 if text.startswith('\r\n', position) else 1
            line = position
            content = _SANGRIA_YAML_RE.match(text, position).end()
            if content == len(text):
                result = None
                break
            if text[content] in '\r\n':
                position = content
            elif text[content] == '#':
                if lowest is None or content - line < lowest:
                    lowest = content - line
                position = self.line_end(content)
                if position == len(text):
                    result = None
                    break
            else:
                result = line, content, lowest
                break
        self.content = origin, line if result else len(text) + 1, result
        return result


def _yaml_field_stop(text, lines, field, start, stop):
    """Where the quoted field closes in [start, stop), at its backslashes, or -1.

    Its closer has the escaping of its opener and no word character after it
    (an apostrophe in a word is text). Two unescaped quotes in a row are an
    escaped quote, as in CSV, and close nothing.
    """
    character, count = field
    doubled = -1
    for index in lines.field_quotes(character, count, start, stop):
        if index == doubled:
            continue
        following = text[index + 1:index + 2]
        if not count and following == character:
            doubled = index + 1
        elif not following or not _UNICODE_WORD.match(following):
            return index - count
    return -1


def _yaml_value_quote(text, lines, field, value, stop):
    """Where the field closer may start on a line whose content begins at value.

    Content that opens with the quote of the field, after any dashes of nested
    items and any brackets, pairs that quote on its line: the closer comes
    after its pair, or not on this line if it has none.
    """
    character = field[0]
    position = _YAML_VALUE_OPENERS.match(text, value, stop).end()
    quote = _BACKSLASH_RUN.match(text, position, stop)
    quote = quote.end() if quote else position
    if quote >= stop or text[quote] != character:
        return value
    # A doubled quote pairs with itself, as an escaped quote of the field.
    for index in lines.field_quotes(character, quote - position, quote + 1, stop):
        return index + 1
    return stop


def _secuencia_yaml(text, lines, match_start, name_start, name_end, begin):
    """A block sequence after a secret name with no value on its line.

    Returns the first item line, the item lines and value spans, and the end of the last
    content line. The block ends at the first content line that is less
    indented than the name, or as indented without a dash. The column of the
    name is the indentation of its line past leading dashes. A name that opens
    a quoted field starts at column 0 and its block ends at the closing quote,
    which the walk looks for only on the lines of the block.
    """
    if _YAML_BREAK.search(text, name_end, begin):
        # The separator crossed the line break, so begin starts a later line.
        line = max(text.rfind('\n', name_end, begin), text.rfind('\r', name_end, begin)) + 1
        if _SANGRIA_YAML_RE.match(text, line).end() != begin:
            return None
        first = (line, begin, None)
        if text[begin] == '#':
            first = lines.first_content(lines.line_end(begin))
            if first is not None and (first[2] is None or begin - line < first[2]):
                first = first[0], first[1], begin - line
    else:
        # Only a property, a Markdown emphasis closer or a comment may follow the name on its line.
        position = begin
        if text[position] in '&!':
            prop = _YAML_TAIL_PROPERTY.match(text, position)
            if not prop:
                return None
            position = prop.end()
        elif text[position] == '*':
            position = _YAML_EMPHASIS.match(text, position).end()
        if position < len(text) and text[position] == '#' and text[position - 1].isspace():
            position = lines.line_end(position)
        if position == len(text) or text[position] not in '\r\n':
            return None
        first = lines.first_content(position)
    if first is None or not _YAML_ITEM.match(text, first[1]):
        return None
    line, content, comment_indent = first
    field = None
    if name_start and text[name_start - 1] in _COMILLAS and text[name_end:name_end + 1] not in ('"', "'", '\\'):
        field = text[name_start - 1], name_start - 1 - _inicio_barras(text, name_start - 1)
        column = 0
        if next(lines.field_quotes(*field, name_end, line), None) is not None:
            # The field closes before the first item.
            return None
    else:
        line_start = lines.line_start(match_start)
        column = lines.name_column(line_start)
        if comment_indent is not None and comment_indent < column:
            # A comment less indented than the name before the first item
            # widens the block, as one between items does.
            column = comment_indent
    sequence_indent = content - line
    if sequence_indent < column:
        return None
    items = []
    item_line = body = item_end = block_end = None
    position = line
    while True:
        indent_end = _SANGRIA_YAML_RE.match(text, position).end()
        found = _YAML_BREAK.search(text, indent_end)
        stop = found.start() if found else len(text)
        closed = False
        if indent_end < stop:
            indent = indent_end - position
            comment = text[indent_end] == '#'
            item = not comment and _YAML_ITEM.match(text, indent_end)
            if not comment and (indent < column or (indent == column and not item)):
                break
            if comment and indent < column:
                # A comment less indented than the name widens the block, so
                # a name in it cannot leave the items after it outside.
                column = indent
            new_item = item and indent <= sequence_indent
            value = None
            if new_item:
                value = _SANGRIA_YAML_RE.match(text, item.end()).end()
            elif body is None and not comment:
                value = indent_end
            if field:
                start = indent_end if value is None or value >= stop else value
                scan = indent_end if comment else _yaml_value_quote(text, lines, field, start, stop)
                closer = _yaml_field_stop(text, lines, field, scan, stop)
                if closer >= 0:
                    stop = closer
                    closed = True
            if indent_end < stop:
                last = stop
                # Al final del valor se conservan los espacios que tolera el lector del marcador.
                while last > indent_end and text[last - 1] in " \t":
                    last -= 1
                if new_item:
                    if body is not None:
                        items.append((item_line, body, item_end))
                    item_line = position
                    body = value if value < stop else None
                    if body is None:
                        # Para un lector con sintaxis ASCII este espacio es el valor del elemento.
                        espacio = _ESPACIO_DE_ENVIO_RE.search(text, item.end(), last)
                        if espacio:
                            body = espacio.start()
                elif body is None:
                    item_line, body = position, indent_end
                if body is not None:
                    item_end = last
                if not comment:
                    block_end = last
        if closed or stop == len(text):
            break
        position = stop + (2 if text.startswith('\r\n', stop) else 1)
    if body is not None:
        items.append((item_line, body, min(item_end, block_end)))
    return line, items, block_end


def _nombres_para(texto):
    # No buscar nombres en texto que no contiene ningún separador.
    if not _SEPARADOR_ASIGNACION_RE.search(texto) and not _POSIBLE_FLAG_RE.search(texto):
        return ()
    nombres = ((m.start(), m.end(), *(m.span(2) if m[2] is not None else m.span(4)))
               for m in _NOMBRES_RE.finditer(texto))
    if any(c in texto for c in ("%", "\\", "\x1b", "\x9b")):
        codificadas = _claves_yaml_codificadas(texto, _ASIGNACION_YAML_TRAS_LIMITE_RE)
        nombres = merge(nombres, ((m.start(), m.end(), *m.span(2)) for m in codificadas))
    if _POSIBLE_FLAG_RE.search(texto):
        flags = ((m.start(), m.end(), *m.span(m.lastgroup)) for m in _FLAGS_SECRETOS_RE.finditer(texto))
        nombres = merge(nombres, flags)
    if texto.isascii():
        return nombres
    anchos = ((m.start(), m.end(), *m.span(1)) for m in _NOMBRE_ANCHO_RE.finditer(texto))
    return merge(nombres, anchos)


_NOMBRE_FORMA = r"(?P<name>[A-Za-z_][A-Za-z0-9_.-]{2,127})"
# os.environ['NOMBRE'] = v, process.env["NOMBRE"] = v, ENV['NOMBRE'] = v, y `+= v`.
_FORMA_INDICE_RE = re.compile(r"""\[[ \t]*(?P<quote>["'])""" + _NOMBRE_FORMA + r"""(?P=quote)[ \t]*\][ \t]*\+?[=\uFE66\uFF1D](?![=~])[ \t]*""")
# setenv('NOMBRE', 'v'), os.Setenv, putenv, env::set_var, SetEnvironmentVariable, setdefault y System.setProperty.
_FORMA_LLAMADA_RE = re.compile(
    r"""(?<![A-Za-z0-9_])(?:setenv|putenv|set_var|SetEnvironmentVariable|setdefault|setProperty)[ \t]*\([ \t]*"""
    r"""(?P<quote>["'])""" + _NOMBRE_FORMA + r"""(?P=quote)[ \t]*,[ \t]*(?=["'])""", re.IGNORECASE | re.ASCII)
# set NOMBRE v (cmd y fish, con banderas cortas o largas) y setenv NOMBRE v (csh) al empezar una orden; solo
# nombres de entorno en mayúsculas, para que la prosa conserve sus palabras.
_FORMA_SET_RE = re.compile(
    r"(?:^|(?<=[\r\n;&|(]))[ \t]*(?:set|setenv)(?:[ \t]+--?[A-Za-z][A-Za-z-]*)*[ \t]+"
    r"(?P<name>[A-Z_][A-Z0-9_]{2,127})[ \t]+(?=[^ \t\r\n=])")
# set -x nombre v (fish): con al menos una bandera el nombre puede ir en minúsculas (`set -x api_token v`).
_FORMA_SET_BANDERA_RE = re.compile(
    r"(?:^|(?<=[\r\n;&|(]))[ \t]*(?:set|setenv)(?:[ \t]+--?[A-Za-z][A-Za-z-]*)+[ \t]+"
    r"(?P<name>[A-Za-z_][A-Za-z0-9_]{2,127})[ \t]+(?=[^ \t\r\n=])")
# Set-Item -Path Env:NOMBRE -Value v y New-Item Env:NOMBRE v (PowerShell).
_FORMA_ENV_ITEM_RE = re.compile(
    r"""(?<![A-Za-z0-9_-])(?:Set|New)-Item[ \t]+(?:-(?:Path|LiteralPath)[ \t]+)?(?P<quote>["']?)Env:[\\/]?"""
    + _NOMBRE_FORMA + r"""(?P=quote)[ \t]+(?:-Value:?[ \t]+)?(?=[^ \t\r\n])""", re.IGNORECASE | re.ASCII)
# <NOMBRE>v</NOMBRE> y <ns:NOMBRE>v</ns:NOMBRE>: un elemento cuyo texto llega hasta su propia etiqueta de cierre.
_FORMA_XML_ELEMENTO_RE = re.compile(
    r"<(?P<prefix>(?:[A-Za-z_][A-Za-z0-9_.-]{0,63}:)?)" + _NOMBRE_FORMA
    + r"(?:[ \t\r\n][^<>]*)?(?<!/)>(?=<!\[CDATA\[|[^<]*</(?P=prefix)(?P=name)[ \t\r\n]*>)")
# <property name="NOMBRE">v</property>, <entry key="NOMBRE">v</entry> y <add value="v" key="NOMBRE"/>.
_XML_ETIQUETA_RE = re.compile(r"<(?P<tag>[A-Za-z_][A-Za-z0-9_.:-]{0,127})[ \t\r\n](?P<attributes>[^<>]*)>")
_XML_ATRIBUTO_CLAVE_RE = re.compile(
    r"""(?<![A-Za-z0-9_:.-])(?:key|name)[ \t\r\n]*=[ \t\r\n]*(?P<quote>["'])""" + _NOMBRE_FORMA + r"""(?P=quote)""",
    re.IGNORECASE | re.ASCII)
_XML_ATRIBUTO_VALOR_RE = re.compile(r"""(?<![A-Za-z0-9_:.-])value[ \t\r\n]*=[ \t\r\n]*(?=["'])""", re.IGNORECASE | re.ASCII)
_XML_FIN_CIERRE_RE = re.compile(r"[ \t\r\n]*>")
_XML_HIJO_VALOR_RE = re.compile(r"[ \t\r\n]*<value(?:[ \t\r\n][^<>/]*)?>", re.IGNORECASE | re.ASCII)


_XML_ATRIBUTO_RE = re.compile(
    r"""(?<![A-Za-z0-9_:.-])(?P<nombre>[A-Za-z_][A-Za-z0-9_:.-]*)[ \t\r\n]*=[ \t\r\n]*(?P<valor>"[^"]*"|'[^']*')""", re.ASCII)
_XML_NOMBRE_DE_CLAVE_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_.-]{2,127}", re.ASCII)


def _fin_de_los_atributos(texto, cierres, desde):
    """Dónde acaba la lista de atributos que sigue a `desde`: el `>` siguiente, sin los espacios ni la `/` de un cierre `/>`."""
    k = bisect_left(cierres, desde)
    if k >= len(cierres):
        return None
    fin = cierres[k]
    while fin > desde and texto[fin - 1] in " \t\r\n":
        fin -= 1
    if fin > desde and texto[fin - 1] == "/":
        fin -= 1
    return fin


def _corta_la_serie(texto, desde, hasta):
    """Dos atributos entrecomillados siguen en la misma serie si entre ellos solo hay espacio, otros atributos (`a=1`, `/`) o una
    comilla prematura: nada de `<` ni `>` (otra etiqueta), a cualquier distancia."""
    hueco = texto[desde:hasta]
    return "<" in hueco or ">" in hueco


def _formas_xml_en_serie(texto):
    """`key="NOMBRE"`/`name="NOMBRE"` con su `value="..."`, antes o después, dentro de una MISMA serie de atributos entrecomillados:
    también fuera de una etiqueta o con `<` y `>` dentro de otros valores. Una sola pasada lineal: cada atributo se lee una vez y
    cada valor se empareja con a lo sumo una clave secreta (no se recorre el tramo entre ambos por cada clave)."""
    anterior = None
    serie = []
    series = []
    for token in _XML_ATRIBUTO_RE.finditer(texto):
        if anterior is not None and _corta_la_serie(texto, anterior.end(), token.start()):
            series.append(serie)
            serie = []
        serie.append(token)
        anterior = token
    if serie:
        series.append(serie)
    cierres = None
    for serie in series:
        valores = [tk for tk in serie if tk["nombre"].lower() == "value"]
        if not valores:
            continue
        posiciones = [tk.start() for tk in valores]
        usados, con_resto = set(), set()
        for clave in serie:
            if clave["nombre"].lower() not in ("key", "name"):
                continue
            desde, hasta = clave.start("valor") + 1, clave.end("valor") - 1
            if not _XML_NOMBRE_DE_CLAVE_RE.fullmatch(texto, desde, hasta):
                continue
            if _nombre_sensible(texto, clave.start("valor"), desde, hasta) is None:
                continue
            candidatos = []
            siguiente = bisect_left(posiciones, clave.end())
            if siguiente < len(valores):
                candidatos.append((siguiente, clave.start("valor")))
            if posiciones[0] < clave.start():
                candidatos.append((0, valores[0].start("nombre")))
            for indice, comienzo in candidatos:
                if indice in usados:
                    continue
                usados.add(indice)
                valor = valores[indice]
                yield comienzo, desde, hasta, valor.start("valor"), "="
                final = valor.end()
                if indice not in con_resto and final < len(texto) and texto[final] not in " \t\r\n/>":
                    # una comilla prematura: el resto de los atributos es parte del valor
                    con_resto.add(indice)
                    if cierres is None:
                        cierres = [m.start() for m in re.finditer(">", texto)]
                    fin = _fin_de_los_atributos(texto, cierres, final)
                    if fin is not None and fin > final + 1 and texto[fin - 1] == valor["valor"][0]:
                        fin -= 1            # la comilla que cierra el atributo se queda: las comillas siguen emparejadas
                    if fin is not None and fin > final:
                        yield final - 1, desde, hasta, final, ("x", fin)


def _formas_xml_por_cercania(texto):
    """Como `_formas_xml_en_serie`, pero sin leer todos los atributos: busca las claves `key=`/`name=` secretas y los `value=` por
    separado y empareja cada clave con el valor más cercano, antes o después, SI entre los dos no hay `<` ni `>` (misma etiqueta). No
    depende de que las comillas de los demás atributos tengan pareja ni de su forma (`x=1`). Lineal: una pasada por tipo y `bisect`."""
    valores = [m for m in _XML_ATRIBUTO_VALOR_RE.finditer(texto)]
    if not valores:
        return
    posiciones = [m.start() for m in valores]
    angulos = [m.start() for m in re.finditer("[<>]", texto)]
    usados = set()

    def misma_etiqueta(desde, hasta):
        k = bisect_left(angulos, desde)
        return k >= len(angulos) or angulos[k] >= hasta

    for clave in _XML_ATRIBUTO_CLAVE_RE.finditer(texto):
        desde, hasta = clave.start("name"), clave.end("name")
        if _nombre_sensible(texto, clave.start("quote"), desde, hasta) is None:
            continue
        siguiente = bisect_left(posiciones, clave.end())
        anterior = bisect_left(posiciones, clave.start()) - 1
        opciones = []
        if siguiente < len(valores):
            opciones.append((siguiente, clave.end(), valores[siguiente].start(), clave.start("quote")))
        if anterior >= 0:
            opciones.append((anterior, valores[anterior].end(), clave.start(), valores[anterior].start()))
        for indice, a, b, comienzo in opciones:
            if indice in usados or not misma_etiqueta(a, b):
                continue
            usados.add(indice)
            yield comienzo, desde, hasta, valores[indice].end(), "="


def _formas_xml_con_atributos(texto):
    """El texto de un elemento nombrado por su atributo `key`/`name`: `<entry key="n"/>texto</entry>`, `<password key="n">texto
    </password>` y `<property name="n"><value>texto</value></property>`. Una forma por etiqueta, para su primera clave secreta."""
    for etiqueta in _XML_ETIQUETA_RE.finditer(texto):
        desplazamiento = etiqueta.start("attributes")
        atributos = etiqueta["attributes"]
        for atributo in _XML_ATRIBUTO_CLAVE_RE.finditer(atributos):
            desde, hasta = atributo.start("name") + desplazamiento, atributo.end("name") + desplazamiento
            if _nombre_sensible(texto, desde - 1, desde, hasta) is None:
                continue
            siguiente = texto.find("<", etiqueta.end())
            nombre = etiqueta["tag"]
            cerrada = bool(siguiente >= 0 and texto.startswith("/", siguiente + 1)
                           and texto.startswith(nombre, siguiente + 2)
                           and _XML_FIN_CIERRE_RE.match(texto, siguiente + 2 + len(nombre)))
            # `<property name="n"><value>v</value></property>`: el valor es el texto del hijo `<value>`.
            hijo = None if cerrada or atributos.endswith("/") else _XML_HIJO_VALOR_RE.match(texto, etiqueta.end())
            if cerrada:
                yield etiqueta.end() - 1, desde, hasta, etiqueta.end(), ">"
            elif hijo:
                yield hijo.end() - 1, desde, hasta, hijo.end(), ">"
            break


def _formas_con_nombre(texto):
    """Nombres cuyo valor sigue a una llamada, un índice, una orden de shell o XML: `(comienzo, inicio, desde, hasta, operador)`."""
    formas = []
    patrones = []
    if "[" in texto:
        patrones.append(_FORMA_INDICE_RE)
    if "(" in texto:
        patrones.append(_FORMA_LLAMADA_RE)
    for patron in patrones:
        for m in patron.finditer(texto):
            formas.append((m.start("quote"), m.end(), m.start("name"), m.end("name"), "="))
    if "set" in texto:
        for patron in (_FORMA_SET_RE, _FORMA_SET_BANDERA_RE):
            for m in patron.finditer(texto):
                formas.append((m.start("name"), m.end(), m.start("name"), m.end("name"), "="))
    if ":" in texto:
        for m in _FORMA_ENV_ITEM_RE.finditer(texto):
            formas.append((m.start("name"), m.end(), m.start("name"), m.end("name"), "="))
    if "</" in texto or "<![CDATA[" in texto:
        for m in _FORMA_XML_ELEMENTO_RE.finditer(texto):
            formas.append((m.start(), m.end(), m.start("name"), m.end("name"), ">"))
    if "=" in texto:
        for generador in (_formas_xml_en_serie, _formas_xml_por_cercania):
            for comienzo, desde, hasta, inicio, operador in generador(texto):
                formas.append((comienzo, inicio, desde, hasta, operador))
        if "<" in texto:
            for comienzo, desde, hasta, inicio, operador in _formas_xml_con_atributos(texto):
                formas.append((comienzo, inicio, desde, hasta, operador))
    formas.sort(key=lambda forma: forma[0])
    return formas


def _nombres_con_formas_para(texto):
    """Los nombres de `_nombres_para` y las formas con nombre, en orden de comienzo, con su operador (`""`, `=` o `>`)."""
    base = ((*nombre, "") for nombre in _nombres_para(texto))
    formas = _formas_con_nombre(texto)
    return merge(base, formas, key=lambda nombre: nombre[0]) if formas else base


def _redactar_secuencias_yaml(texto, marcador):
    if "-" not in texto or not _YAML_BREAK.search(texto) or not _POSIBLE_SECUENCIA_YAML_RE.search(texto):
        return texto
    lineas = _LineasYaml(texto)
    partes, cursor = [], 0
    for comienzo, inicio, desde_nombre, hasta_nombre in _nombres_para(texto):
        if (comienzo < cursor or inicio >= len(texto) or texto[inicio] not in "-#&!*\r\n"
                or ":" not in texto[hasta_nombre:inicio]
                or not es_nombre_secreto(texto[desde_nombre:hasta_nombre])):
            continue
        secuencia = _secuencia_yaml(texto, lineas, comienzo, desde_nombre, hasta_nombre, inicio)
        if secuencia is None:
            # La asignación normal consume primero el indicador del comentario.
            # Un nombre en ese comentario no puede reinterpretar el documento original.
            if texto[inicio] == "#" and texto[inicio + 1:inicio + 2].isspace():
                partes.extend((texto[cursor:inicio], marcador))
                cursor = inicio + 1
            continue
        primera_linea, tramos, fin = secuencia
        if fin is None:
            continue
        # Los nombres de los comentarios anteriores serán visibles a las reglas
        # de asignación, salvo su propia cabecera de secuencia.
        if inicio < primera_linea:
            try:
                cabecera = _asignaciones_para(texto[inicio:primera_linea], marcador)
            except RedaccionInvalida as error:
                if error.codigo != "comilla_sin_cerrar":
                    raise
                partes.extend((texto[cursor:inicio], marcador))
                return "".join(partes)
            partes.extend((texto[cursor:inicio], cabecera))
            cursor = primera_linea
        for linea, desde, hasta in tramos:
            margen = texto[linea:desde]
            margen_envio = _ESPACIO_DE_ENVIO_RE.sub(" ", margen)
            if margen_envio != margen:
                partes.extend((texto[cursor:linea], margen_envio))
                cursor = desde
            if desde < hasta and not _es_valor_seguro(texto[desde:hasta], marcador):
                partes.extend((texto[cursor:desde], marcador))
                cursor = hasta
        # Una vez consumido el bloque, ninguna cabecera dentro del valor vuelve a abrirlo.
        partes.append(texto[cursor:fin])
        cursor = fin
    if not partes:
        return texto
    partes.append(texto[cursor:])
    return "".join(partes)


def _es_null_json(texto, nombre, valor, marcador):
    if (nombre == 0 or texto[nombre - 1] != '"' or texto[nombre - 2:nombre - 1] == "\\"
            or not _ESCALAR_JSON_SEGURO_RE.match(texto, valor)):
        return False
    anterior = nombre - 2
    while anterior >= 0 and texto[anterior] in _ASCII_SPACE:
        anterior -= 1
    return anterior >= 0 and (texto[anterior] in "{," or texto.endswith(marcador, 0, anterior + 1))


def _nombre_sensible(texto, comienzo, desde_nombre, hasta_nombre):
    """Si el nombre hallado en `texto` es el de un secreto; devuelve el nombre normalizado o None."""
    nombre = texto[desde_nombre:hasta_nombre]
    normalizado = _normalizar_nombre_secreto(nombre)
    es_java = nombre.startswith("D") and texto[comienzo] == "-"
    if _es_nombre_normalizado_secreto(normalizado) or es_java and es_nombre_secreto(nombre[1:]):
        return normalizado
    return None


# ---- el valor sin comillas con una sustitución de comando o una cadena pegada (`password=$(cat x)tail`, `password=abc"tail"`) ------
_SUSTITUCION_RE = re.compile(r"\$\(|`")
_TOKEN_SUSTITUCION_RE = re.compile(r"""\"(?:[^"\\]|\\.)*"|'[^']*'|\\.|[()]""", re.DOTALL)
_NOMBRE_ENTRECOMILLADO_DELANTE_RE = re.compile(
    r"""["'](?:[A-Za-z0-9_.-]|\\+u[0-9a-fA-F]{4}){3,128}\\*["'][ \t\r\n\f\v]*(?:=>|[=:])""")
_CIERRES_DE_COMILLA = frozenset(" \t\r\n\f\v,;&}])>|:<\\")
_APERTURA_COMILLA_RE = re.compile(r"""(\\*)(["'])""")


def _fin_sustitucion(texto, sustitucion, faltan):
    """Dónde acaba la sustitución de comando que empieza en `sustitucion` (`$(...)` o una pareja de comillas inversas), o -1."""
    inicio = sustitucion.end()
    if inicio >= faltan.get(sustitucion[0], len(texto) + 1):
        return -1
    if sustitucion[0] == "`":
        fin = texto.find("`", inicio)
        fin = fin + 1 if fin >= 0 else -1
    else:
        nivel, fin = 1, -1
        for token in _TOKEN_SUSTITUCION_RE.finditer(texto, inicio):
            if token[0] in "()":
                nivel += 1 if token[0] == "(" else -1
                if not nivel:
                    fin = token.end()
                    break
    if fin < 0:
        faltan[sustitucion[0]] = inicio
    return fin


def _clave_sin_cierre(barras, comilla, triple):
    """La clave UNICA de la cache de comillas sin cierre: las barras que la preceden y su delimitador (`\"\"\"` si es triple)."""
    return barras, comilla * (3 if triple else 1)


def _fin_cadena_pegada(texto, inicio, fin, sin_cierre):
    """Dónde acaba la cadena pegada a un valor sin comillas, para la comilla que está en `fin`: hasta su comilla de cierre.

    Una comilla simple sin cierre deja el valor hasta el siguiente separador; una escapada sin cierre es el final de otra cadena
    exterior y no abre ninguna: None, el valor se queda donde estaba."""
    apertura = _APERTURA_COMILLA_RE.match(texto, max(inicio, _inicio_barras(texto, fin)))
    barras, comilla = apertura.groups()
    triple = not barras and texto.startswith(comilla * 2, apertura.end())
    clave = _clave_sin_cierre(len(barras), comilla, triple)
    cierre = -1
    if clave not in sin_cierre:
        if triple:
            cierre = texto.find(comilla * 3, apertura.end() + 2)
        else:
            try:
                cierre = _fin_entrecomillado(texto, apertura.end(), len(barras), comilla)
            except RedaccionInvalida:
                cierre = -1
        if cierre < 0:
            sin_cierre.add(clave)
    if cierre >= 0:
        return cierre + (3 if triple else len(barras) + 1)
    if barras:
        return None
    parada = _comprobador()._FIELD_END.search(texto, apertura.end())
    return parada.start() if parada else len(texto)


def _extender_valor_pegado(texto, inicio, fin, faltan, sin_cierre):
    """El fin de un valor sin comillas cuando lleva una sustitución de comando o una cadena pegada: sigue hasta el separador
    que viene detrás (`password=$(cat x)tail`, `password=abc"tail" next`)."""
    busqueda = inicio
    while True:
        sustitucion = _SUSTITUCION_RE.search(texto, busqueda, fin)
        if sustitucion:
            cerrada = _fin_sustitucion(texto, sustitucion, faltan)
            if cerrada >= 0:
                busqueda = cerrada
                fin = _fin_sin_comillas(texto, cerrada)
                continue
            # Una sustitución que no cierra llega hasta el final de la línea.
            linea = _FIN_LINEA_RE.search(texto, sustitucion.end())
            return linea.start() if linea else len(texto)
        if fin < len(texto) and texto[fin] in "\"'":
            if _NOMBRE_ENTRECOMILLADO_DELANTE_RE.match(texto, fin):
                return fin
            if fin + 1 == len(texto) or texto[fin + 1] in _CIERRES_DE_COMILLA:
                return fin
            pegado = _fin_cadena_pegada(texto, inicio, fin, sin_cierre)
            if pegado is not None:
                busqueda = pegado
                fin = _fin_sin_comillas(texto, pegado)
                continue
        return fin


def _valor_tras_esquema_fuera(texto, inicio, posicion, nombre_normalizado):
    """Una cabecera `Authorization` dentro de lo ya sustituido cuyo valor, tras su esquema (`Basic `, `Bearer `, `Token `), empieza fuera."""
    if inicio >= posicion or not nombre_normalizado.lower().endswith("authorization"):
        return False
    esquema = _BASIC_PARA_RE.match(texto, inicio) or _BEARER_PARA_RE.match(texto, inicio)
    return esquema is not None and esquema.end() >= posicion


def _comilla_cierra(texto, comilla, sin_cierre):
    """Si la comilla que abre un valor tiene su cierre (sin lanzar): una cabecera reabierta no puede fallar por una comilla suelta."""
    barras, delimitador = len(comilla.group(1)), comilla.group(2)
    inicio = comilla.end()
    triple = not barras and texto.startswith(delimitador * 2, inicio)
    clave = _clave_sin_cierre(barras, delimitador, triple)
    if clave in sin_cierre:
        return False
    if triple:
        cierra = texto.find(delimitador * 3, inicio + 2) >= 0
    else:
        try:
            _fin_entrecomillado(texto, inicio, barras, delimitador)
            cierra = True
        except RedaccionInvalida:
            cierra = False
    if not cierra:
        sin_cierre.add(clave)
    return cierra


def _cambios_asignaciones(texto, marcador):
    """`(inicio, fin, texto nuevo)` de cada valor de una asignación sensible, que pasa a ser el marcador, y de los espacios
    Unicode de su cabecera, que pasan a ser ASCII."""
    cambios, posicion = [], 0
    lineas = _LineasYaml(texto)
    zona = None   # `(inicio, fin)` del último valor sustituido: la zona donde puede haber cabeceras ajenas
    faltan, sin_cierre = {}, set()      # sustituciones de comando y comillas sin cierre ya vistas: cada una se busca una vez
    for comienzo, inicio, desde_nombre, hasta_nombre, operador in _nombres_con_formas_para(texto):
        reabierta = False
        inicio_entrada = inicio
        if comienzo < posicion:
            # La cabecera de OTRA asignación sensible quedó dentro de un valor ya sustituido. Lo consumido sigue siendo lo que se
            # redactaba antes (el valor exterior llega a su fin natural: una cabecera pegada a él es parte de su secreto), pero
            # el valor de esa cabecera, si empieza ya fuera de lo consumido, no puede quedarse en claro.
            if not (zona is not None and zona[0] <= comienzo and posicion == zona[1]):
                continue
            reabierta = True
        nombre = texto[desde_nombre:hasta_nombre]
        nombre_normalizado = _nombre_sensible(texto, comienzo, desde_nombre, hasta_nombre)
        if nombre_normalizado is None:
            continue
        if reabierta and not (inicio >= posicion or operador == ">" or isinstance(operador, tuple)
                              or _valor_tras_esquema_fuera(texto, inicio, posicion, nombre_normalizado)):
            continue
        if isinstance(operador, tuple):
            # Resto de un `value="..."` con una comilla prematura: todo hasta el final de los atributos es el valor.
            if operador[1] > max(inicio, posicion) and not _es_valor_seguro(texto[max(inicio, posicion):operador[1]], marcador):
                cambios.append((max(inicio, posicion), operador[1], marcador))
                posicion = operador[1]
                zona = (inicio_entrada, posicion)
            continue
        if operador == ">":
            # El texto de un elemento XML con nombre de secreto, hasta su etiqueta de cierre: solo lo salva ser
            # entero un valor seguro (o un booleano de un `*_pass`).
            if texto.startswith("<![CDATA[", inicio):
                # El contenido de una sección CDATA es el valor; sin cierre, todo el resto lo es.
                inicio += 9
                fin = texto.find("]]>", inicio)
                fin = len(texto) if fin < 0 else fin
            else:
                fin = texto.find("<", inicio)
            if reabierta and inicio < posicion:
                # Su texto empieza dentro de lo ya sustituido: solo importa lo que llega más allá (el fin se mide desde SU inicio).
                if fin <= posicion:
                    continue
                inicio = posicion
            valor = texto[inicio:fin]
            es_pass = nombre_normalizado.lower().endswith("_pass")
            if (fin > inicio and valor.strip(_ASCII_SPACE) and not _es_valor_seguro(valor, marcador)
                    and not (es_pass and valor.lower() in ("true", "false"))):
                cambios.append((inicio, fin, marcador))
                posicion = fin
            continue
        separador = texto[hasta_nombre:inicio].rstrip()
        fin_cabecera = inicio
        secuencia = None
        if separador.endswith(":"):
            if inicio < len(texto) and texto[inicio] in "-#&!*\r\n":
                secuencia = _secuencia_yaml(texto, lineas, comienzo, desde_nombre, hasta_nombre, inicio)
            if not secuencia and (guion := _YAML_SAME_LINE_ITEM.match(texto, inicio)) and not _YAML_BREAK.search(
                    texto, hasta_nombre, inicio):
                inicio = fin_cabecera = guion.end()
            if (espacio := _ESCAPED_SPACE.match(texto, inicio)) and texto.startswith(("[", "{"), espacio.end()):
                inicio = espacio.end()
        # Canonicaliza el espacio del encabezado sensible para lectores con sintaxis ASCII.
        cabecera = texto[hasta_nombre:fin_cabecera]
        cabecera_envio = _ESPACIO_DE_ENVIO_RE.sub(" ", cabecera)
        hueco_mixto = False
        if not separador and texto.startswith("--", comienzo) and cabecera_envio != cabecera:
            ancho_ascii = len(cabecera) - len(cabecera.lstrip(" \t"))
            if ancho_ascii:
                # El separador ASCII ya basta. El relleno Unicode no forma parte del encabezado.
                hueco_mixto = True
                cabecera_envio = cabecera[:ancho_ascii]
        if cabecera_envio != cabecera and not reabierta:
            cambios.append((hasta_nombre, fin_cabecera, cabecera_envio))
            posicion = fin_cabecera
        if secuencia:
            # La pasada de secuencias ya trató los valores de sus elementos.
            if secuencia[2] is not None:
                posicion = max(posicion, secuencia[2])
            continue
        if separador.endswith('":') and _es_null_json(texto, desde_nombre, inicio, marcador):
            continue
        if separador.endswith("=>") and (fina := _COMILLA_VALOR_RE.match(texto, inicio)):
            if _PREFIJO_SEGURO_RE.match(texto, fina.end()):
                continue
        if _PREFIJO_SEGURO_RE.match(texto, inicio) or (
                texto.startswith(marcador, inicio) and _TRAS_MARCADOR_RE.match(texto, inicio + len(marcador))):
            continue
        es_pass = nombre_normalizado.lower().endswith("_pass")
        if es_pass and _PASS_BOOLEAN_RE.match(texto, inicio):
            continue
        comilla = _COMILLA_VALOR_RE.match(texto, inicio)
        if reabierta and inicio < posicion and (comilla or texto.startswith(("[", "{"), inicio)):
            continue        # un valor entrecomillado o un contenedor que empieza dentro de lo ya sustituido va entero en ello
        if reabierta and comilla and inicio < posicion and not _comilla_cierra(texto, comilla, sin_cierre):
            continue        # una comilla suelta DENTRO de lo ya sustituido no abre un valor; fuera de ello falla cerrado como siempre
        esquema = inicio_sin_comillas = None
        if nombre_normalizado.lower().endswith("authorization"):
            esquema = _BASIC_PARA_RE.match(texto, inicio) or _comprobador()._BASIC_SCHEME.match(texto, inicio)
            if esquema and esquema[0].strip().lower() in _comprobador()._LINE_SCHEMES:
                corte = _FIN_LINEA_RE.search(texto, esquema.end())
                fin = corte.start() if corte else len(texto)
                cambios.append((max(inicio, posicion), fin, marcador))
                posicion = fin
                zona = (inicio_entrada, fin)
                continue
        if comilla:
            barras = len(comilla.group(1))
            inicio = comilla.end()
            delimitador = comilla.group(2)
            if not barras and texto.startswith(delimitador * 2, inicio):
                inicio += 2
                fin = texto.find(delimitador * 3, inicio)
                if fin < 0:
                    raise RedaccionInvalida("comilla_sin_cerrar", "una asignación de secreto tiene una comilla sin cerrar")
            else:
                try:
                    fin = _fin_entrecomillado(texto, inicio, barras, delimitador)
                except RedaccionInvalida:
                    if hueco_mixto and texto[inicio:inicio + 1] in ("", "\r", "\n", ",", "}", "]", ")", ";", "&"):
                        # Una comilla final tras el relleno cierra el contexto, no abre otro valor.
                        cambios.append((comilla.start(), comilla.start(), marcador))
                        posicion = comilla.start()
                        continue
                    if not separador.endswith("=>"):
                        raise
                    # Sin cierre para la flecha, el resto es parte del valor.
                    fin = len(texto)
            if es_pass and texto[inicio:fin].lower() in ("true", "false"):
                continue
        elif texto.startswith(("[", "{"), inicio):
            comilla_nombre = desde_nombre - 1
            nivel = 0
            if comilla_nombre >= 0 and texto[comilla_nombre] in _COMILLAS:
                barras = comilla_nombre - _inicio_barras(texto, comilla_nombre)
                nivel = barras if barras % 2 else 0
            fin = _fin_contenedor(texto, inicio, nivel)
        else:
            inicio_valor = esquema.end() if esquema else inicio
            seguro = _PREFIJO_SEGURO_RE.match(texto, inicio_valor) if esquema else None
            fin = seguro.end() if seguro else _fin_sin_comillas(texto, inicio_valor)
            if not seguro:
                fin = _extender_valor_pegado(texto, inicio_valor, fin, faltan, sin_cierre)
            if texto[fin:fin + 1] in (",", ";") and not reabierta:
                fin = max(fin, _comprobador()._line_value_end(texto, desde_nombre, inicio, separador.strip()))
            inicio_sin_comillas = inicio_valor
            if esquema and esquema.re is _BASIC_PARA_RE and fin > inicio_valor:
                while texto[fin - 1] != "=" and (continuacion := _BASIC_CONTINUACION_RE.match(texto, fin)):
                    sangria, cuerpo = continuacion.groups()
                    if len(cuerpo) % 4 or (not sangria and not cuerpo.endswith("=")):
                        break
                    fin = continuacion.end()
        desde_valor = max(inicio, posicion)
        if fin <= desde_valor or _es_valor_seguro(texto[inicio:fin], marcador):
            continue
        cambios.append((desde_valor, fin, marcador))
        posicion = fin
        if comilla and not barras and not operador and separador.strip() == "=":
            cierre = fin + (3 if inicio == comilla.end() + 2 else 1)
            siguiente = texto[cierre:cierre + 1]
            if siguiente and (siguiente.isalnum() or siguiente in "_\"'$"):
                posicion = _comprobador()._shell_word_end(texto, cierre)
                cambios.append((cierre, posicion, ""))
        zona = (inicio_entrada, posicion)
    return cambios


def _asignaciones_para(texto, marcador):
    """Sustituye por el marcador cada valor de una asignación sensible."""
    return _aplicar_cambios(texto, _cambios_asignaciones(texto, marcador))


ENTROPY_FRACTION = 0.84
ENTROPY_MIN_LENGTH = 24
_ENTROPY_CONTEXT = r'key|auth|sig|signature|hmac|pat|credential'
_ENTROPY_NAME = re.compile(_ENTROPY_CONTEXT, re.IGNORECASE | re.ASCII)
_ENTROPY_ASSIGNMENT = re.compile(
    r'''(?P<namequote>\\["']|["'\x60]|)(?:'''
    + _ENTROPY_CONTEXT + r''')(?P=namequote)[ \t\f\v]*(?:(?:=>?|%3d)[ \t\f\v]*|(?P<colon>:)[ \t\f\v]*(?P<fold>\r?\n[ \t]+)?)''',
    re.IGNORECASE | re.ASCII,
)
_ENTROPY_VALUE = re.compile(r'''(?P<quote>\\["']|["'\x60]|)(?P<value>[^ \t\r\n\f\v"'\x60,;<>}\]&]+)''')
_ENTROPY_ALPHABET = re.compile(r'[A-Za-z0-9+/_=-]+')
_ENTROPY_PATH = re.compile(r'^(?:/|(?:[a-z][a-z0-9_-]{2,}/){2})|//')
_ENTROPY_PROTECTED = re.compile(
    r'[0-9a-f]+|[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}', re.IGNORECASE | re.ASCII,
)
_ENTROPY_CLASSES = tuple(map(re.compile, ('[A-Z]', '[a-z]', '[0-9]')))


_ULID = re.compile(r'[0-7][0-9A-HJKMNP-TV-Z]{25}')
_WORD_SEGMENT = re.compile(r'[A-Z]?[a-z]+|[A-Z]+(?=[A-Z][a-z]|[^A-Za-z]|\Z)')
_WORD_VOWEL = re.compile('[AEIOUaeiou]')
_WORD_CONSONANTS = re.compile('[^AEIOUYaeiouy]{4}')
_PERCENT_ESCAPE = re.compile(r'%([0-9A-Fa-f]{2})')


def _puntuacion_entropia(value):
    if '%' in value:
        value = _PERCENT_ESCAPE.sub(lambda match: chr(int(match[1], 16)), value)
    length = len(value)
    if (length < ENTROPY_MIN_LENGTH or not _ENTROPY_ALPHABET.fullmatch(value)
            or _ENTROPY_PATH.search(value) or _ENTROPY_PROTECTED.fullmatch(value) or _ULID.fullmatch(value)
            or sum(bool(pattern.search(value)) for pattern in _ENTROPY_CLASSES) < 2):
        return None
    word_letters = sum(len(segment[0]) for segment in _WORD_SEGMENT.finditer(value)
                       if len(segment[0]) >= 3 and _WORD_VOWEL.search(segment[0]) and not _WORD_CONSONANTS.search(segment[0]))
    if 5 * word_letters >= 3 * length:
        return None
    repeated = sum(count * math.log2(count) for count in collections.Counter(value).values())
    return (math.log2(length) - repeated / length) / math.log2(min(length, 64))


def _candidatas_entropia(text):
    # Avanzar también tras los candidatos descartados evita reescanear key=key=…
    position = 0
    while match := _ENTROPY_ASSIGNMENT.search(text, position):
        if not _limite_token(text, match.start(), extra='./\\', word=_SK_WORD):
            position = match.end()
            continue
        position = match.end()
        value = _ENTROPY_VALUE.match(text, position)
        if not value:
            continue
        position = value.end()
        start, end = value.span('value')
        quote = value['quote']
        if quote:
            if quote.startswith('\\'):
                end -= 1
            if end <= start or not text.startswith(quote, end):
                continue
        else:
            while end > start and (text[end - 1] == ')' or (
                text[end - 1] == '.' and (end < start + 2 or text[end - 2] != '/')
            )):
                end -= 1
        candidate = text[start:end]
        if match['fold'] and '=' in candidate.rstrip('='):
            continue
        score = _puntuacion_entropia(candidate)
        if score is not None:
            yield start, end, score


def _tramos_entropia(text):
    for start, end, score in _candidatas_entropia(text):
        if score >= ENTROPY_FRACTION:
            yield start, end


def _miembro_entropia(key, value):
    if isinstance(value, str) and _ENTROPY_NAME.fullmatch(key.strip()):
        score = _puntuacion_entropia(value)
        return score is not None and score >= ENTROPY_FRACTION
    return False




def _entropia(cadena):
    total = len(cadena)
    return -sum(n / total * math.log2(n / total) for n in collections.Counter(cadena).values())


def _parece_clave(candidata):
    return (any(c.islower() for c in candidata) and any(c.isupper() for c in candidata)
            and any(c.isdigit() for c in candidata) and _HEX_RE.fullmatch(candidata) is None
            and _ULID.fullmatch(candidata) is None
            and _entropia(candidata) >= _ENTROPIA_MINIMA)


# La primera alternativa consume las URLs para que ningún tramo se confunda con una referencia propia.
# Fuera de ellas, una referencia empieza fuera de una palabra o ruta (también tras escapes JSON) y su
# generación no admite texto pegado, otra generación ni un sufijo con dos puntos como `#g1:x`.
_REFERENCIA_PROPIA_RE = re.compile(
    r"://[\w.~:/?#\[\]@!$&()*+,;=%-]*|"
    r"(?P<referencia>(?:(?<![\w./-])|(?<=\\[bfnrt]))custom-agents:[\w.-]+/[\w.-]+#g[1-9][0-9]*"
    r"(?!\w|#g[0-9]|:[\w/]))"
)


def _tramos_entropia_junto_a_nombre(texto, marcador):
    """Candidatas de alta entropía junto a una palabra de secreto. El contexto se mira en la
    SALIDA ya escrita, no en la entrada: así una segunda pasada ve lo mismo y la redacción es idempotente
    (si se mirara la entrada, al cambiar una candidata larga por el marcador, más corto, otra palabra de
    secreto entraría en la ventana de la candidata siguiente)."""
    posicion, cola = 0, ""
    referencias = (m for m in _REFERENCIA_PROPIA_RE.finditer(texto) if m.group("referencia") is not None)
    referencia = next(referencias, None)
    for m in _ENTROPIA_CANDIDATA_RE.finditer(texto):
        while referencia and referencia.end() <= m.start():
            referencia = next(referencias, None)
        if referencia and referencia.start() <= m.start() and m.end() <= referencia.end():
            continue
        antes = (cola + texto[max(posicion, m.start() - _ENTROPIA_VENTANA):m.start()])[-_ENTROPIA_VENTANA:]
        ventana = antes[antes.rfind("\n") + 1:].replace(marcador, " ")      # el marcador no es una palabra de contexto
        if _ENTROPIA_CONTEXTO_RE.search(ventana) and _parece_clave(m.group()):
            yield m.span()
            cola = (antes + marcador)[-_ENTROPIA_VENTANA:]
            posicion = m.end()


def _entropia_para(texto, marcador):
    return _redactar_tramos(texto, _tramos_entropia_junto_a_nombre(texto, marcador), marcador)


def _validar_marcador(marcador):
    if not isinstance(marcador, str) or not marcador:
        raise ValueError("el marcador debe ser una cadena no vacía")


def _tramos_hf_npm(texto):
    for m in _HF_NPM_RE.finditer(texto):
        cuerpo = m.group(1)
        clave = any(c.isdigit() for c in cuerpo) or (any(c.isupper() for c in cuerpo) and any(c.islower() for c in cuerpo))
        if clave and _limite_token(texto, m.start()):
            yield m.span()


def _es_palabra(caracter):
    return caracter.isalnum() or caracter == "_"


def _tramos_dsn(texto):
    """Tramos de los DSN con credenciales (`esquema://usuario:clave@host…`), en tiempo LINEAL.

    Casa lo mismo que privacy.py:24 (`\\b[A-Za-z][A-Za-z0-9+.-]*://[^\\s/@"'<>]*:[^\\s/@"'<>]*@[^\\s"'<>]+`),
    pero esa expresión es cuadrática: en `a.a.a.…` reintenta el esquema desde cada `\\b` hasta el final, y
    en `x://::::…` cada `:` es un punto de retroceso que vuelve a recorrer el resto. Aquí se ancla en cada
    `://` (str.find) y se mira una sola vez a cada lado:
      - esquema: la racha de `[A-Za-z0-9+.-]` pegada a la izquierda de `://` (no contiene `:` ni `/`, así
        que no cruza el `://` anterior); empieza en su primera letra ASCII con frontera de palabra;
      - credenciales: el tramo sin `\\s/@"'<>` a la derecha (tampoco cruza el `://` siguiente); casa si
        acaba en `@` y contiene `:`, sin retroceso;
      - host: `[^\\s"'<>]+` tras la `@`; solo se recorre si casa, y lo sustituido ya no se vuelve a mirar.
    Cada carácter se visita un número acotado de veces."""
    posicion = cursor = 0
    while True:
        separador = texto.find("://", cursor)
        if separador < 0:
            break
        cursor = separador + 1
        izquierda = separador
        while izquierda > posicion and texto[izquierda - 1] in _ESQUEMA_DSN:
            izquierda -= 1
        inicio = next((k for k in range(izquierda, separador) if texto[k] in _LETRA_ASCII
                       and (k == 0 or not _es_palabra(texto[k - 1]))), None)
        if inicio is None:
            continue
        arroba = _DSN_USUARIO_RE.match(texto, separador + 3).end()
        if arroba >= len(texto) or texto[arroba] != "@" or texto.find(":", separador + 3, arroba) < 0:
            continue
        host = _DSN_HOST_RE.match(texto, arroba + 1)
        if host is None:
            continue
        yield inicio, host.end()
        posicion = cursor = host.end()


def _bearer_consumido(texto):
    return _tramos_patron(texto, _BEARER_5_0_1, _WORD)


# El orden de la 5.0.1 en el envío, regla a regla. NO se toca: `_sueltos_para` suma lo que ocultaba.
_REGLAS_5_0_1_PARA = (
    lambda texto: _tramos_prefijo(texto, patron=_TOKEN_PREFIJO_5_0_1_RE), lambda texto: _tramos_patron(texto, _OPENAI, _SK_WORD),
    lambda texto: _tramos_patron(texto, _AWS, _AWS_WORD), _bearer_consumido, lambda texto: _tramos_patron(texto, _PROVIDER, _UNICODE_WORD),
    _tramos_jwt, _tramos_sec(_SECRETOS_RE[0]), lambda texto: _tramos_patron(texto, _STRIPE_CORTA_RE, _SK_WORD), _tramos_hf_npm, _tramos_dsn,
)


def _reglas_de_entropia(marcador):
    def sola(texto):
        candidato = texto.strip()
        if _ENTROPIA_SOLA_RE.fullmatch(candidato) and _parece_clave(candidato):
            inicio = texto.index(candidato)
            yield inicio, inicio + len(candidato)

    return _tramos_entropia, sola, lambda texto: _tramos_entropia_junto_a_nombre(texto, marcador)


def _sueltos_para(texto, marcador):
    """Tokens, DSN y valores de asignaciones: lo que ocultaba el orden de la 5.0.1 más lo que ocultan las reglas de ahora.

    En la 5.0.1 un valor que empezaba por un token se daba por redactado y su cola (`TOKEN=hf_…,resto`) quedaba en claro. Las
    reglas de ahora cambian antes cada token por un carácter de uso privado que no está en el texto: para la regla de asignaciones
    es un valor cualquiera. Lo que la 5.0.1 rechazaba se sigue rechazando."""
    anterior = _Vista(texto)
    for regla in _REGLAS_5_0_1_PARA:
        anterior.sustituir(regla(anterior.texto), marcador)
    anterior.cambiar(_cambios_asignaciones(anterior.texto, marcador), marcador)
    for regla in _reglas_de_entropia(marcador):
        anterior.sustituir(regla(anterior.texto), marcador)
    actual = _Vista(texto)
    usados = set(texto)
    hueco = next((c for c in map(chr, range(0xE000, 0xF900)) if c not in usados), marcador)
    actual.sustituir(_tramos_tokens_para(texto), hueco)
    actual.sustituir(_tramos_dsn(actual.texto), hueco)
    try:
        actual.cambiar(_cambios_asignaciones(actual.texto, marcador), marcador)
    except RedaccionInvalida:
        pass                # un token tras una comilla sin cerrar (`token="ghp_…`): lo resuelve `anterior`, que ya ve el marcador
    de_antes, de_ahora = list(anterior.ocultos()), list(actual.ocultos())
    if de_ahora != de_antes:
        de_ahora = _menos(_sin_partir_marcas(texto, de_ahora, marcador), _cabeceras_a_la_vista(anterior))
    ocultos = _unir_tramos([*de_antes, *de_ahora])
    return _aplicar_cambios(texto, _con_retoques(ocultos, (anterior, actual), marcador))


_FINAL_DE_NOMBRE_RE = re.compile(r"[A-Za-z]{1,24}\Z")


def _cabeceras_a_la_vista(vista):
    """Los nombres de secreto que la 5.0.1 dejaba a la vista, con su separador. Si un token unido a ellos los tapara, ni la pasada
    siguiente ni el comprobador del servidor sabrían que lo que sigue es un valor."""
    texto, cabeceras = vista.texto, []
    for comienzo, inicio, desde, hasta, _ in _nombres_con_formas_para(texto):
        if _nombre_sensible(texto, comienzo, desde, hasta) is not None:
            nombre = texto[desde:hasta]     # solo su palabra final: delante puede haber otro token
            palabra = _NOMBRE_SECRETO_RE.search(nombre) or _FINAL_DE_NOMBRE_RE.search(nombre)
            cabeceras.append((vista._original(desde + (palabra.start() if palabra else 0)), vista._original(inicio)))
    return _unir_tramos(cabeceras)


def _menos(tramos, salvados):
    """`tramos` sin los trozos que están en `salvados`; los dos, en orden y sin solapes."""
    k = 0
    for inicio, fin in tramos:
        while k < len(salvados) and salvados[k][1] <= inicio:
            k += 1
        j = k
        while j < len(salvados) and salvados[j][0] < fin:
            if inicio < salvados[j][0]:
                yield inicio, salvados[j][0]
            inicio = max(inicio, salvados[j][1])
            j += 1
        if inicio < fin:
            yield inicio, fin


def _sin_partir_marcas(texto, tramos, marcador):
    """Un tramo que acaba dentro de un marcador previo se queda antes de él: su resto (`]`) haría pasar por redactado lo que sigue."""
    marcas = [m.span() for m in re.finditer(r"\[(?:REDACTADO|REDACTED|PRIVADO|PRIVATE)\]|" + re.escape(marcador), texto)]
    for inicio, fin in tramos:
        k = bisect_left(marcas, (fin,)) - 1
        if k >= 0 and fin < marcas[k][1]:
            fin = marcas[k][0]
        if inicio < fin:
            yield inicio, fin


def _con_retoques(ocultos, vistas, marcador):
    """Los tramos ocultos con su marcador (los `mudos`, sin él) y, entre ellos, los retoques que caen en lo visible."""
    mudos = {m[:2] for vista in vistas for m in vista.mudos}
    cambios = [(inicio, fin, "" if (inicio, fin) in mudos else marcador) for inicio, fin in ocultos]
    k = 0
    for retoque in sorted({r for vista in vistas for r in vista.retoques}):
        while k < len(ocultos) and ocultos[k][1] < retoque[0]:
            k += 1
        if k == len(ocultos) or retoque[1] < ocultos[k][0] or retoque[0] < retoque[1] and retoque[1] == ocultos[k][0]:
            cambios.append(retoque)
    cambios.sort()
    return cambios


def _crudo_para(texto, marcador):
    """Aplica las reglas léxicas al texto tal cual."""
    texto = _redactar_secuencias_yaml(texto, marcador)
    texto = _bloques_yaml_para(texto, marcador)
    texto = _pem_para(texto, marcador)
    texto = _argumentos_para(texto, marcador)
    texto = _sueltos_para(texto, marcador)
    for regla in _reglas_de_entropia(marcador):
        texto = _redactar_tramos(texto, regla(texto), marcador)
    return texto


def _validar_entrada(texto, marcador):
    """Lo que se decide sobre la entrada ORIGINAL de un texto, antes de redactar nada: su tamaño (un texto mayor que el tope del
    comprobador del servidor no se puede comprobar contra él) y el comprobador del servidor mismo (`_comprobar_en_el_servidor`)."""
    if len(texto) > _comprobador().MAX_TEXT:
        raise RedaccionInvalida("texto_excede", "el texto supera el tamaño que el servidor puede comprobar")


_ORDEN_DEL_ENVIO = ("title", "content", "problem", "correction", "evidence", "tags", "facts")
_CAMPOS_DE_UN_HECHO = ("subject", "predicate", "object", "evidence_quote")
_CODIGOS_PROPIOS = {"invalid_private_block": "bloque_privado", "invalid_private_key_block": "pem_incompleto"}


def _validar_arbol(valor):
    """Acota incluso los hijos secretos antes de escanear o copiar cualquier contenedor."""
    pendientes = [(valor, 0)]
    nodos = 0
    while pendientes:
        actual, profundidad = pendientes.pop()
        nodos += 1
        _comprobar_limites(nodos, profundidad)
        if isinstance(actual, (dict, list, tuple)) and actual:
            _comprobar_limites(nodos + len(pendientes) + len(actual), profundidad + 1)
            hijos = actual.values() if isinstance(actual, dict) else actual
            pendientes.extend((hijo, profundidad + 1) for hijo in hijos)


def _normalizar_tuplas(valor):
    """El comprobador solo recorre listas y diccionarios dentro de miembros secretos."""
    if isinstance(valor, dict):
        return {k: _normalizar_tuplas(v) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [_normalizar_tuplas(v) for v in valor]
    return valor


def _comprobar_cadenas(valor, comprobador, orden=()):
    """Escanea cada cadena con su presupuesto, compartiendo solo el ámbito de bloques privados."""
    if isinstance(valor, str):
        _validar_entrada(valor, None)
        return comprobador._sanitize_text(valor)
    elif isinstance(valor, dict):
        claves = [k for k in orden if k in valor] + [k for k in valor if k not in orden]
        for clave in claves:
            nombre = str(clave)
            _validar_entrada(nombre, None)
            comprobador._sanitize_key(nombre)
            hijo = valor[clave]
            if comprobador._secret_member(nombre, hijo) or comprobador._entropy_member(nombre, hijo):
                comprobador._open_in_redacted(hijo)
            else:
                _comprobar_cadenas(hijo, comprobador, _CAMPOS_DE_UN_HECHO if clave == "facts" else ())
    elif isinstance(valor, (list, tuple)):
        inicio = comprobador._curl_argument_start(valor)
        secretos = {} if inicio is None else {
            i: pos for i, pos, _ in comprobador._curl_arg_passwords(enumerate(valor[inicio:], inicio))}
        for i, hijo in enumerate(valor):
            if i in secretos:
                _validar_entrada(hijo, None)
                comprobador._sanitize_text(hijo, budget_only=True)
                comprobador._open_in_redacted(hijo[secretos[i]:])
            else:
                _comprobar_cadenas(hijo, comprobador, orden)


def _comprobar_en_el_servidor(valor):
    """Regla estructural sobre la entrada ORIGINAL de TODA ruta de envío, con el comprobador del servidor vendorizado y su propia
    lógica (decodificación JSON, `\\u003c`, anidamiento, claves, argv de curl, miembros secretos):
    (i) lo que el servidor RECHAZA se rechaza aquí con su mismo código (lo traduce a su nombre solo el de los bloques privados y PEM);
    (ii) un `<private>` sin cerrar que el servidor trataría como bloque oculto hasta el final falla cerrado con `bloque_privado`.
    Lo que el servidor acepta sin ocultar nada pasa."""
    comprobador = _comprobador()
    alcance = comprobador._PrivateScope()
    ficha = comprobador._SCOPE.set(alcance)
    try:
        resultado = _comprobar_cadenas(valor, comprobador, _ORDEN_DEL_ENVIO if isinstance(valor, dict) else ())
    except RedaccionInvalida:
        raise
    except _ErrorDelComprobador as exc:
        raise RedaccionInvalida(_CODIGOS_PROPIOS.get(exc.code, exc.code), str(exc)) from exc
    except (RecursionError, ValueError) as exc:
        raise RedaccionInvalida("comprobador_rechaza", "el comprobador de privacidad no puede analizar el texto") from exc
    finally:
        comprobador._SCOPE.reset(ficha)
    if alcance.hidden:
        raise RedaccionInvalida("bloque_privado", "un bloque <private> sin cerrar oculta el resto del texto")
    return resultado


def _texto_para(texto, marcador, anidamiento, *, previa=None):
    """Repite la redacción hasta que el texto se estabiliza, con un tope fijo de pasadas.

    Cuando el texto es estable pasa por el comprobador vendorizado del servidor: si detecta algo se usa su
    texto saneado y se vuelven a pasar los motores propios (cierra la CLASE de fugas, no una forma)."""
    if anidamiento > _JSON_ANIDAMIENTO_MAX:
        raise RedaccionInvalida("estructura_excede", "texto JSON anidado más allá del tope")
    _validar_entrada(texto, marcador)
    for _ in range(_PASADAS_MAX):
        nuevo = _pasada_para(texto, marcador, anidamiento)
        if nuevo == texto:
            nuevo = _red_de_seguridad(texto, marcador, previa)
            if nuevo == texto:
                return texto
        # Solo el original idéntico puede reutilizar la primera pasada del comprobador.
        previa = None
        texto = nuevo
    raise RedaccionInvalida("redaccion_inestable", "el texto no se estabiliza al redactarlo")


_PASADAS_MAX = 6

# ---- red de seguridad: el comprobador de privacidad del servidor de memoria, vendorizado ------------------------------------
# `redact_comprobador.py` es una copia byte a byte (finales de línea LF) del comprobador del servidor, fijada por su sha256 en
# `fixtures/redaction-server-copy.json` y vigilada por `test_redact_propiedad.py`. Su única dependencia (`.errors.MemoryError`) se
# sustituye por una excepción propia. Garantiza la propiedad: lo que el servidor detecta en la entrada ya no se detecta en la salida,
# así que el servidor nunca reescribe lo que este cliente envió (la reescritura cambiaría el hash y chocaría al reintentar).
_COMPROBADOR = None


class _ErrorDelComprobador(Exception):
    def __init__(self, code, message, status_code=400):
        super().__init__(message)
        self.code = code


def _comprobador():
    global _COMPROBADOR
    if _COMPROBADOR is None:
        ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "redact_comprobador.py")
        try:
            import importlib.util
            import types
            paquete = types.ModuleType("redact_comprobador_paquete")
            paquete.__path__ = []
            errores = types.ModuleType("redact_comprobador_paquete.errors")
            errores.MemoryError = _ErrorDelComprobador
            sys.modules[paquete.__name__] = paquete
            sys.modules[errores.__name__] = errores
            spec = importlib.util.spec_from_file_location("redact_comprobador_paquete.privacy", ruta)
            modulo = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(modulo)
        except (OSError, ImportError, SyntaxError, AttributeError) as exc:
            raise RedaccionInvalida("comprobador_ausente", f"falta el comprobador de privacidad vendorizado: {exc}") from exc
        _COMPROBADOR = modulo
    return _COMPROBADOR


_PASADAS_DE_LA_RED = 64


def _red_de_seguridad(texto, marcador, previa=None):
    """El texto saneado por el comprobador del servidor si aún detecta algo en `texto`; si no, `texto` tal cual."""
    comprobador = _comprobador()
    if len(texto) > comprobador.MAX_TEXT:
        # Ninguna salida se salta la red: si el texto que iría al comprobador (el original, o uno que cabía y CRECE al sustituir cada
        # valor por el marcador) pasa de su tope, que cuenta caracteres como `len(texto)`, se falla cerrado.
        raise RedaccionInvalida("texto_excede", "el texto supera el tamaño que el servidor puede comprobar")
    # Fusionar marcadores también es progreso. Si aún detecta algo y devuelve
    # el mismo texto, repetir la comprobación no puede resolverlo.
    trabajo, cambiado = texto, False
    for _ in range(_PASADAS_DE_LA_RED):
        try:
            limpio, detectado = previa if previa is not None else comprobador._sanitize_text(trabajo)
            previa = None
        except _ErrorDelComprobador as exc:
            raise RedaccionInvalida(exc.code, str(exc)) from exc
        except (RecursionError, ValueError) as exc:
            raise RedaccionInvalida("comprobador_rechaza", "el comprobador de privacidad no puede analizar el texto") from exc
        if not detectado:
            break
        if len(limpio) > comprobador.MAX_TEXT or limpio == trabajo:
            raise RedaccionInvalida("redaccion_inestable", "la red no converge dentro del límite del comprobador")
        trabajo, cambiado = limpio, True          # el servidor puede ir sustituyendo una palabra por pasada (`ENV NOMBRE a b c`)
    else:
        raise RedaccionInvalida("redaccion_inestable", "el comprobador de privacidad no deja de encontrar valores")
    if not cambiado:
        return texto
    return trabajo.replace(comprobador.REDACTED, marcador).replace(comprobador.PRIVATE, marcador)


def _pasada_para(texto, marcador, anidamiento):
    """Redacta el JSON como estructura y comprueba su representación cruda cuando corresponde."""
    decodificado = _decodificar_json(texto)
    if decodificado is None:
        return _crudo_para(_privados_para(texto, marcador), marcador)
    recorrido = _Recorrido(marcador)
    limpio = _visitar(decodificado, recorrido, 0, anidamiento + 1)
    if recorrido.cambiado:
        texto = json.dumps(limpio, ensure_ascii=False, separators=(",", ":"))
    if any(m in texto for m in (marcador, "[REDACTADO]", "[REDACTED]", "[PRIVADO]", "[PRIVATE]")):
        try:
            crudo = _crudo_para(_privados_para(texto, marcador), marcador)
        except RedaccionInvalida:
            return texto
        return crudo if _decodificar_json(crudo) is not None else texto
    if recorrido.cambiado:
        try:
            if _crudo_para(_privados_para(texto, marcador), marcador) == texto:
                return texto
        except RedaccionInvalida as error:
            if error.codigo != "comilla_sin_cerrar":
                raise
        # Un miembro duplicado sensible puede desaparecer sin dejar un marcador.
        # Si las reglas crudas aún interpretan el resultado como secreto, se tapa el JSON entero.
        return json.dumps(marcador)
    crudo = _crudo_para(_privados_para(texto, marcador), marcador)
    if crudo == texto or _decodificar_json(crudo) is not None:
        return crudo
    # El saneado crudo no puede convertir un JSON válido en texto inválido.
    return json.dumps(marcador)


def redactar_para(texto, marcador):
    """Redacta `texto` para enviarlo a un servidor externo que acepta `marcador` como valor seguro.

    Sustituye por `marcador` el valor COMPLETO de cada secreto, esquema incluido: bloques `<private>`,
    PEM, claves con prefijo conocido, `Bearer …`, JWT, DSN con credenciales, `curl -u`/`mysql -p`, el
    valor tras un nombre de secreto (con camelCase, `.`/`-`, comillas y claves JSON escapadas) y las
    cadenas de alta entropía junto a una palabra de secreto. Un texto que es JSON entero se redacta
    como estructura y, si cambia, se devuelve compacto. Determinista e idempotente. Lanza
    `RedaccionInvalida` (subclase de `ValueError`) si una asignación tiene la comilla sin cerrar, un
    bloque `<private>`/PEM está incompleto o el JSON anidado pasa los topes de tamaño, profundidad
    o reescaneo: nunca devuelve texto parcial."""
    _validar_marcador(marcador)
    texto = str(texto)
    _validar_entrada(texto, marcador)
    previa = _comprobar_en_el_servidor(texto)
    _validar_reescaneo(texto)
    limpio = _texto_para(texto, marcador, 0, previa=previa)
    if limpio != texto:
        _validar_reescaneo(limpio)
    return limpio


# ---- redactar_estructura_para y preparar_envio (kairos-memory T-02) — FUERA del bloque replicado ------
# Cada cadena serializada tiene un presupuesto de reescaneo de cuatro veces su longitud.
# El recorrido cuenta sus claves, incluso las de miembros JSON sustituidos por duplicados.
_ESTRUCTURA_NODOS_MAX = 10000
_ESTRUCTURA_PROFUNDIDAD_MAX = 16
_JSON_ANIDAMIENTO_MAX = 8
_FACTOR_REESCANEO = 4
_PARECE_JSON_RE = re.compile(r'[ \t\r\n\f\v]*[{[\"]')


class _ObjetoJSON(dict):
    def __init__(self, pares):
        super().__init__()
        self.duplicados = []
        for clave, valor in pares:
            if clave in self:
                self.duplicados.append((clave, self[clave]))
            self[clave] = valor


def _entero_json(valor):
    if len(valor) - valor.startswith("-") > 4300:
        raise ValueError("entero JSON fuera del límite")
    return int(valor)


def _decodificar_json(texto):
    """Devuelve un objeto, lista o cadena si el texto entero es JSON de ese tipo."""
    if _PARECE_JSON_RE.match(texto):
        try:
            return json.loads(texto, object_pairs_hook=_ObjetoJSON, parse_int=_entero_json)
        except json.JSONDecodeError:
            pass
        except (ValueError, RecursionError):
            raise RedaccionInvalida("estructura_excede", "JSON serializado fuera de los límites") from None
    return None


def _comprobar_limites(nodos, profundidad):
    if nodos > _ESTRUCTURA_NODOS_MAX or profundidad > _ESTRUCTURA_PROFUNDIDAD_MAX:
        raise RedaccionInvalida("estructura_excede", "estructura con más nodos o profundidad que el tope")


def _textos_json(valor):
    pendientes = [(valor, 0)]
    nodos = 0
    while pendientes:
        actual, profundidad = pendientes.pop()
        nodos += 1
        _comprobar_limites(nodos, profundidad)
        if isinstance(actual, str):
            yield actual
        elif isinstance(actual, dict):
            miembros = actual.items()
            if isinstance(actual, _ObjetoJSON):
                miembros = (*actual.duplicados, *miembros)
            for clave, hijo in miembros:
                if isinstance(clave, str):
                    yield clave
                if not (_ocultar_miembro(clave, hijo, None) or _miembro_entropia(str(clave), hijo)):
                    pendientes.append((hijo, profundidad + 1))
        elif isinstance(actual, (list, tuple)):
            pendientes.extend((hijo, profundidad + 1) for hijo in actual)


_TEXTO_ENVIO_MAX = 1_048_576


def _validar_reescaneo(valor, *, acotar_texto=False):
    """Cada cadena original financia sus descendientes JSON, incluidas las claves."""
    for texto in _textos_json(valor):
        restante = _FACTOR_REESCANEO * len(texto)
        pendientes = [(texto, 0)]
        while pendientes:
            actual, anidamiento = pendientes.pop()
            if anidamiento > _JSON_ANIDAMIENTO_MAX:
                raise RedaccionInvalida("estructura_excede", "texto JSON anidado más allá del tope")
            if acotar_texto and len(actual) > _TEXTO_ENVIO_MAX:
                raise RedaccionInvalida("estructura_excede", "el texto de envío supera el tamaño permitido")
            if anidamiento:
                restante -= len(actual)
                if restante < 0:
                    raise RedaccionInvalida("estructura_excede", "el texto JSON supera el presupuesto de reescaneo")
            decodificado = _decodificar_json(actual)
            if decodificado is not None:
                pendientes.extend((hijo, anidamiento + 1) for hijo in _textos_json(decodificado))


class _Recorrido:
    __slots__ = ("marcador", "nodos", "cambiado")

    def __init__(self, marcador):
        self.marcador, self.nodos, self.cambiado = marcador, 0, False


def _ocultar_miembro(clave, hijo, marcador):
    nombre = _normalizar_nombre_secreto(clave)
    if nombre.lower() != "_auth" and not (_NOMBRE_SECRETO_RE.search(nombre) and nombre.lower() not in _NOMBRES_NO_SECRETOS):
        return False
    if hijo is None or hijo == "":
        return False
    if nombre.lower().endswith("_pass") and (isinstance(hijo, bool)
                                             or isinstance(hijo, str) and hijo.lower() in ("true", "false")):
        return False
    return not isinstance(hijo, str) or not _es_valor_seguro(hijo, marcador)


def _identidad_clave(clave, marcador):
    if isinstance(clave, str):
        return clave.replace(marcador, "[REDACTED]").replace("[REDACTADO]", "[REDACTED]")
    return clave


def _clave_libre(clave, marcador, reservadas, sufijo):
    identidad = _identidad_clave(clave, marcador)
    while identidad in reservadas:
        sufijo += 1
        clave = f"{marcador}#{sufijo}"
        identidad = _identidad_clave(clave, marcador)
    reservadas.add(identidad)
    return clave, sufijo


def _visitar_miembro(clave, hijo, recorrido, profundidad, anidamiento):
    if _ocultar_miembro(clave, hijo, recorrido.marcador) or _miembro_entropia(str(clave), hijo):
        recorrido.cambiado = True
        return recorrido.marcador
    return _visitar(hijo, recorrido, profundidad + 1, anidamiento)


def _visitar(valor, recorrido, profundidad, anidamiento):
    """Redacta valores y claves, con un presupuesto de nodos por árbol JSON."""
    recorrido.nodos += 1
    _comprobar_limites(recorrido.nodos, profundidad)
    if isinstance(valor, str):
        limpio = _texto_para(valor, recorrido.marcador, anidamiento)
        recorrido.cambiado |= limpio != valor
        return limpio
    if isinstance(valor, (list, tuple)):
        inicio = _inicio_argv_curl(valor)
        secretos = {}
        if inicio is not None:
            secretos = {idx: comienzo for idx, comienzo, _ in _valores_argv_curl(enumerate(valor[inicio:], inicio))}
        salida = []
        for idx, hijo in enumerate(valor):
            if idx in secretos and hijo[secretos[idx]:] != recorrido.marcador:
                hijo = hijo[:secretos[idx]] + recorrido.marcador
                recorrido.cambiado = True
            salida.append(_visitar(hijo, recorrido, profundidad + 1, anidamiento))
        return salida
    if isinstance(valor, dict):
        salida, reservadas, sufijo = {}, None, 1
        marcador = recorrido.marcador
        if isinstance(valor, _ObjetoJSON):
            for clave, hijo in valor.duplicados:
                recorrido.cambiado |= _redactar_clave(clave, marcador, anidamiento) != clave
                _visitar_miembro(clave, hijo, recorrido, profundidad, anidamiento)
        for clave, hijo in valor.items():
            nueva = _redactar_clave(clave, marcador, anidamiento)
            if nueva != clave:
                recorrido.cambiado = True
                if reservadas is None:
                    reservadas = {_identidad_clave(original, marcador) for original in valor}
                nueva, sufijo = _clave_libre(nueva, marcador, reservadas, sufijo)
            salida[nueva] = _visitar_miembro(clave, hijo, recorrido, profundidad, anidamiento)
        return salida
    return valor


def _redactar_clave(clave, marcador, anidamiento):
    if not isinstance(clave, str):
        return clave
    if _tramos_tokens_para(clave):
        return marcador
    return _texto_para(clave, marcador, anidamiento)


def redactar_estructura_para(obj, marcador):
    """Copia redactada de `obj` (dicts, listas y tuplas → listas; escalares tal cual) para un servidor
    que acepta `marcador` como valor seguro. Cubre también `payload.structured`, que el servidor no
    redacta. No muta la entrada y es determinista. Lanza `RedaccionInvalida` si pasa los topes de
    nodos, profundidad o reescaneo o si un texto no se puede redactar sin riesgo."""
    _validar_marcador(marcador)
    _validar_arbol(obj)
    obj = _normalizar_tuplas(obj)
    _comprobar_en_el_servidor(obj)
    _validar_reescaneo(obj, acotar_texto=True)
    limpio = _visitar(obj, _Recorrido(marcador), 0, 0)
    _validar_reescaneo(limpio, acotar_texto=True)
    return limpio


def preparar_envio(obj, marcador):
    """Orden fijo antes de encolar: redactar → serializar UNA vez → hashear. Devuelve
    `(cuerpo_bytes, sha256_hex)`, con el hash calculado sobre el cuerpo ya redactado (JSON UTF-8
    compacto, claves ordenadas, `ensure_ascii=False`). Lo no serializable, o `NaN`/`Infinity`, lanza
    `RedaccionInvalida` (`no_serializable`): nada se encola a medias."""
    limpio = redactar_estructura_para(obj, marcador)
    try:
        cuerpo = json.dumps(limpio, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                            allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:  # UnicodeEncodeError (surrogado suelto) es un ValueError
        raise RedaccionInvalida("no_serializable", f"el envío no se puede serializar como JSON: {exc}") from exc
    return cuerpo, hashlib.sha256(cuerpo).hexdigest()
