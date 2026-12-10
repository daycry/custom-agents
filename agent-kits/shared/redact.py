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
import collections
import hashlib
import json
import math
import re
from heapq import merge
import sys

# Consola Windows (cp1252) o tuberías: reconfigurar ANTES de leer o imprimir nada (GOT-005).
for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001 — sin reconfigure, ya leído o None (capsys, pythonw)

REDACTADO = "[secreto redactado]"
_CLAVES_SENSIBLES = r"api[_-]?key|secret[_-]?key|access[_-]?key|secret|token|passw(?:or)?d|pwd|clave|contrase[ñn]a"
_CLAVE_SENSIBLE_RE = re.compile(r"(?i)(?:" + _CLAVES_SENSIBLES + r")")
_PEM_BEGIN_RE = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")
_PEM_END_RE = re.compile(r"-----END [A-Z ]*PRIVATE KEY-----")
# Sin `\b` a la izquierda: la clave casa tambien tras `_`, `-` o un prefijo (`DB_PASSWORD=`, `API_TOKEN=`,
# `AWS_SECRET_ACCESS_KEY=`, `PGPASSWORD=`; panel-redesign T-42 fix1, C-1). El `\b` final se mantiene:
# `my_token_count=` o `tokens=` no son claves sensibles.
_ASIGNACION_RE = re.compile(r"(?i)(?:" + _CLAVES_SENSIBLES + r")\b\s*[:=]\s*[\"']?")
_ASIGNACION_FIN_RE = re.compile(r"[\s\"']")
_ASIGNACION_LETRA_RE = re.compile(r"[A-Za-z]", re.I)
_ASIGNACION_VARIADA_RE = re.compile(r"[0-9!@#$%^&*]")
_SECRETOS_RE = (
    re.compile(r"\b(?:sk-ant-|sk-|ghp_|gho_|ghu_|ghs_|ghr_|github_pat_|xox[baprs]-|glpat-|AKIA|ASIA)[A-Za-z0-9_\-]{16,}"),
    re.compile(r"(?i)(?P<pre>\bbearer\s+)(?P<sec>[A-Za-z0-9._~+/=\-]{20,})"),
    # `Authorization: Basic <base64>` (cabecera HTTP, tambien como par JSON o con `Proxy-`): panel-redesign T-42
    re.compile(r"(?i)(?P<pre>\bauthorization[\"']?\s*[:=]\s*[\"']?basic\s+)(?P<sec>[A-Za-z0-9+/=_\-]{6,})"),
    # par clave-valor JSON (o repr de Python) con la clave sensible ENTRECOMILLADA: el valor entero, sea
    # cual sea su forma (#139 de training-data-services: `"password": "…"` no casaba con `password=`)
    re.compile(r"(?i)(?P<pre>(?P<q>[\"'])(?:" + _CLAVES_SENSIBLES + r")(?P=q)\s*:\s*(?P<q2>[\"']))"
               r"(?P<sec>(?:\\.|(?!(?P=q2))[^\\])+)(?=(?P=q2))"),
)
_JWT_RACHA_RE = re.compile(r"[A-Za-z0-9_-]+")
_JWT_INICIO_RE = re.compile(r"\beyJ")
_JWT_COLA_RE = re.compile(r"(?:\.[A-Za-z0-9_-]{8,}){2}")


def _jwt_para(texto, marcador):
    """Redacta JWT sin reexaminar la cola para cada prefijo de una misma racha."""
    if "eyJ" not in texto:
        return texto

    partes, posicion = [], 0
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
            partes.extend((texto[posicion:inicio.start()], marcador))
            posicion = cola.end()
    partes.append(texto[posicion:])
    return "".join(partes)


def _redactar_pem(texto):
    """First valid BEGIN through the next valid END, independently of family.

    An unterminated block remains intact. Search its missing END only once,
    rather than retrying the entire remaining body at every nested BEGIN.
    """
    partes, cursor = [], 0
    while True:
        inicio = _PEM_BEGIN_RE.search(texto, cursor)
        if inicio is None:
            break
        fin = _PEM_END_RE.search(texto, inicio.end())
        if fin is None:
            break
        partes.extend((texto[cursor:inicio.start()], REDACTADO))
        cursor = fin.end()
    partes.append(texto[cursor:])
    return "".join(partes)


def _redactar_asignaciones(texto):
    """Preserve the original >=8, letter and diverse-character classification.

    Cache each whitespace/quote-delimited value's end and last qualifying
    characters. Repeated sensitive prefixes inside a failed candidate reuse
    that scan instead of rescanning the remaining suffix quadratically.
    """
    partes, cursor, posicion = [], 0, 0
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
            partes.extend((texto[cursor:prefijo.start()], prefijo.group(), REDACTADO))
            cursor = posicion = token_fin
        else:
            posicion = inicio
    partes.append(texto[cursor:])
    return "".join(partes)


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


def _redactar_argumentos(texto):
    cambios = []
    _trocear(texto, 0, 0, cambios)
    if "'" in texto or '"' in texto:  # fix4 C4-1: segunda pasada ciega a las comillas, unida a la primera
        _trocear(texto, 0, 0, cambios, trozo=_TROZO_LITERAL_RE)
    partes, cursor = [], 0
    for inicio, fin in sorted(cambios):
        if inicio < cursor:  # solapa con lo ya tapado (comando y comando anidado): una sola marca
            cursor = max(cursor, fin)
            continue
        partes.extend((texto[cursor:inicio], REDACTADO))
        cursor = fin
    partes.append(texto[cursor:])
    return "".join(partes)


def es_clave_sensible(clave):
    """True si `clave` es EXACTAMENTE una clave sensible (`password`, `api_key`, `token`…, sin
    distinguir mayusculas): `redactar_estructura` del recorder redacta entonces su valor textual."""
    return isinstance(clave, str) and _CLAVE_SENSIBLE_RE.fullmatch(clave) is not None


def redactar(texto):
    """Sustituye los secretos evidentes por REDACTADO conservando el prefijo (`token=`, `Bearer `)."""
    texto = _redactar_pem(str(texto))
    texto = _SECRETOS_RE[0].sub(REDACTADO, texto)
    texto = _jwt_para(texto, REDACTADO)
    for pat in _SECRETOS_RE[1:-1]:
        texto = pat.sub(lambda m: m.group("pre") + REDACTADO, texto)
    texto = _redactar_argumentos(texto)
    texto = _redactar_asignaciones(texto)
    texto = _SECRETOS_RE[-1].sub(lambda m: m.group("pre") + REDACTADO, texto)
    return texto


# ---- anonimizar (panel-redesign T-04, CA-41) — FUERA del bloque replicado: solo vive aquí --------
ANON_RAIZ = "."
ANON_HOME = "~"
ANON_USUARIO = "<usuario>"
ANON_CORREO = "<correo>"
_MARCAS_PROPIAS = frozenset(m for m in (ANON_RAIZ, ANON_HOME, ANON_USUARIO, ANON_CORREO)
                            if m.startswith("<") and m.endswith(">"))
_ANON_USUARIO_MIN = 3   # «a», «yo»: un usuario tan corto casaría con palabras corrientes
# Local-part y dominio con TLD alfabético: «chart.js@4.5.1» o «@playwright/test» no son correos.
_CORREO_RE = re.compile(r"(?<![\w.%+\-])[\w.%+\-]+@[\w\-]+(?:\.[\w\-]+)*\.[A-Za-z]{2,}(?![\w\-])")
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
    unidad): sin distinguir mayúsculas, también `/c/…` (Git Bash) y los alias 8.3. POSIX: literal."""
    ruta = str(ruta).strip()
    unidad = _DRIVE_RE.match(ruta)
    partes = _componentes(ruta[2:] if unidad else ruta)
    if not partes:
        return None   # la raíz «/» o una unidad sola borrarían toda ruta absoluta
    if unidad:
        cuerpo = _SEP.join("(?:" + re.escape(p) + ("|" + _corto_83(p) if _corto_83(p) else "") + ")" for p in partes)
        letra = re.escape(unidad.group(1))
        return re.compile(_ANTES_RUTA + "(?:" + letra + ":|/" + letra + ")" + _SEP + cuerpo + _TRAS_RUTA, re.I)
    return re.compile(_ANTES_RUTA + _SEP + _SEP.join(re.escape(p) for p in partes) + _TRAS_RUTA)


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
    relativa; las de Windows (con unidad) sin distinguir mayúsculas y también como `/c/…` y con
    sus nombres cortos 8.3. Un usuario de menos de 3 caracteres, la raíz `/` o una unidad sola
    se ignoran. Va DESPUÉS de `redactar` (ver el orden del módulo)."""
    texto = str(texto)
    for valor, marca in ((raiz, ANON_RAIZ), (home, ANON_HOME)):
        for patron in filter(None, (_patron_ruta(r) for r in sorted(_alias(valor), key=len, reverse=True))):
            texto = patron.sub(marca, texto)
    texto = _CORREO_RE.sub(ANON_CORREO, texto)
    usuario = str(usuario or "").strip()
    if len(usuario) >= _ANON_USUARIO_MIN:
        texto = re.sub(_ANTES_RUTA + re.escape(usuario) + r"(?![\w\-])", _marca_usuario, texto, flags=re.I)
    return texto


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
    "primary_key", "foreign_key", "unique_key", "natural_key", "composite_key", "sort_key", "partition_key",
    "range_key", "hash_key", "row_key", "shard_key", "routing_key", "cache_key", "idempotency_key",
    "dedupe_key", "lookup_key", "group_key", "order_key", "object_key", "public_key", "first_pass"))
_ESCAPE_UNICODE_RE = re.compile(r"\\+u([0-9a-fA-F]{4})")
_CAMEL_RE = re.compile(r"([a-z0-9])([A-Z])")
# Nombre delante de `:`/`=`, con comillas (también escapadas, JSON dentro de una cadena): privacy.py:26.
# El servidor también empieza un nombre justo detrás de `\`: `\nDB_PASSWORD=` es `nDB_PASSWORD`, nombre
# de secreto por su sufijo. Dos alternativas para casar lo mismo en tiempo lineal:
#  1. la del servidor, pero sin empezar tras `\`: una racha de barras la recorre una sola vez, desde la
#     primera (reintentar `\\*["']` en cada barra de la racha es el coste cuadrático del servidor);
#  2. detrás de `\`: comilla opcional sin barras y primer carácter `[A-Za-z_]` o `\uXXXX` con UNA barra;
#     así cada posición de la racha se descarta en O(1) y el nombre (y el final) son los del servidor.
_NOMBRE_CUERPO = r"""(?:[A-Za-z0-9_.-]|\\+u[0-9a-fA-F]{4}){0,127}"""
_NOMBRE_FIN = r"""(?:\\*["'])?\s*[:=]\s*"""


def _patron_nombres(fin, comillas=r"""["']""", cuerpo=_NOMBRE_CUERPO):
    return re.compile(
        r"(?<![A-Za-z0-9_.\\-])((?:\\*" + comillas + r")?((?:[A-Za-z_]|\\+u[0-9a-fA-F]{4})"
        + cuerpo + ")" + fin + ")"
        r"|(?<=\\)(" + comillas + r"?((?:[A-Za-z_]|\\u[0-9a-fA-F]{4})" + cuerpo + ")" + fin + ")")


_NOMBRES_RE = _patron_nombres(_NOMBRE_FIN)
# Valores que el servidor ya da por seguros (privacy.py:27) y su prefijo seguro (privacy.py:39).
_VALOR_SEGURO_RE = re.compile(
    r"^(?:\[(?:REDACTED|REDACTADO)\]|REDACTED|REDACTADO|changeme|replace[_ -]?me|example-placeholder-value"
    r"|<(?:REDACTED|SECRET|PASSWORD|TOKEN|API_KEY|YOUR_[A-Z_]+)>|\$\{[A-Za-z_][A-Za-z0-9_]*\})$", re.I)
_PREFIJO_SEGURO_RE = re.compile(r"""(?:\[(?:REDACTED|REDACTADO)\]|\$\{[A-Za-z_][A-Za-z0-9_]*\})(?=$|[\s,;&}\]"'])""",
                                re.I)
_COMILLA_VALOR_RE = re.compile(r"""(\\*)(["'])""")
_FIN_VALOR_RE = re.compile(r"""[\r\n&}\]"']""")      # terminador del valor sin comillas (privacy.py:55)
_TRAS_MARCADOR_RE = re.compile(r"""$|[\s,;&}\]"']""")  # lo único que puede seguir al marcador (privacy.py:39)
_FIN_LINEA_RE = re.compile(r"\r?\n")
_CLAVE_YAML_FIN = r"""(?:\\*["'\x60])?[ \t\r\f\v]*(?::[ \t\r\f\v]*|\Z)"""
_CLAVE_YAML_RE = _patron_nombres(_CLAVE_YAML_FIN, r"""["'\x60]""")
# También se comprueban nombres partidos por un CR dentro de una línea LF.
_CLAVE_YAML_CR_RE = _patron_nombres(
    _CLAVE_YAML_FIN, r"""["'\x60]""", r"(?:[A-Za-z0-9_.-]|\r+(?=[A-Za-z0-9_.-])|\\+u[0-9a-fA-F]{4}){0,127}")
_CLAVE_YAML_TRAS_LIMITE_RE = re.compile(
    r"""((?:\\*["'\x60])?((?:[A-Za-z_]|\\+u[0-9a-fA-F]{4})""" + _NOMBRE_CUERPO + ")" + _CLAVE_YAML_FIN + ")")
_ASIGNACION_YAML_TRAS_LIMITE_RE = re.compile(
    r"""((?:\\*["'])?((?:[A-Za-z_]|\\+u[0-9a-fA-F]{4})""" + _NOMBRE_CUERPO + r""")(?:\\*["'])?\s*:\s*)""")
# Los escapes de transporte y de terminal también delimitan nombres para el oráculo.
_LIMITE_CODIFICADO_RE = re.compile(
    r"(?:\x1b|\\(?:u001[bB]|x1[bB]|e|033))\[|\x9b|"
    r"""%[0-9a-fA-F]{2}|%[uU][0-9a-fA-F]{4}|\\(?:[abfnrtv"]|"""
    r"x[0-9a-fA-F]{2}|u[0-9a-fA-F]{4}|U[0-9a-fA-F]{8})")
_FIN_CSI_YAML_RE = re.compile(r"[ -?]*[@-~]")
_HEX_ESCAPE_RE = re.compile(r"[0-9a-fA-F]{2}")
_CONTINUA_CLAVE_YAML_RE = re.compile(r"[^:\w]*:[ \t\r\f\v]*")
_PROPIEDAD_YAML_RE = re.compile(r"[&!][^ \t\r\n\f\v,\[\]{}]+(?:[ \t]+|\Z)")
_BLOQUE_YAML_RE = re.compile(r"[|>](?:[1-9][+-]?|[+-][1-9]?)?[ \t\f\v]*(?:#.*)?\Z")
_POSIBLE_BLOQUE_YAML_RE = re.compile(r"[|>&!]")
_LINEA_YAML_RE = re.compile(r"([^\n]*?)(" + _FIN_LINEA_RE.pattern + r"|\Z)")
_LINEA_YAML_CR_RE = re.compile(r"([^\r\n]*)(\r\n|[\r\n]|\Z)")
_CR_SUELTO_RE = re.compile(r"\r(?!\n)")
_POSIBLE_CONTINUACION_YAML_RE = re.compile(r"[\r\n] ")
_INICIO_CONTINUACION_YAML_RE = re.compile(r"\r* ")
_ESPACIOS_YAML_RE = re.compile(r" *")
_SANGRIA_YAML_RE = re.compile(r"[ \t]*")
_SANGRIA_CUERPO_YAML_RE = re.compile(r"\r*([ \t]*)")
_ESPACIO_VALOR_YAML_RE = re.compile(r"[ \t\r\f\v]*")
_CITAS_YAML_RE = re.compile(r"(?:[ \t]*>)+")
_NOMBRE_BLOQUE_EXTRA_RE = re.compile(r"key|auth|sig|signature|hmac|pat|credential", re.I | re.ASCII)
_NOMBRES_BLOQUE_PUBLICOS = frozenset(("public_key", "cache_key", "partition_key", "foreign_key",
                                    "idempotency_key", "primary_key", "sort_key", "hash_key", "range_key", "row_key"))
_PRIVADO_CANDIDATO_RE = re.compile(r"<\s*/?\s*private\b", re.I)
_PRIVADO_TAG_RE = re.compile(r"<\s*(/?)\s*private\s*>", re.I)
_PEM_INICIO_PARA_RE = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY(?: BLOCK)?-----")
_PEM_FIN_PARA_RE = re.compile(r"-----END [A-Z ]*PRIVATE KEY(?: BLOCK)?-----")
# Patrones de formato, en el orden del servidor (privacy.py:19-24) más los propios y los del hito B. Cada
# coincidencia se sustituye ENTERA: el esquema (`Bearer`, `postgres://usuario:`) también es parte del valor.
_PATRONES_PARA = (
    re.compile(r"(?<![A-Za-z0-9_-])sk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{32,}(?![A-Za-z0-9_-])"),
    re.compile(r"(?<![A-Z0-9])AKIA[A-Z0-9]{16}(?![A-Z0-9])"),
    re.compile(r"(?i)\bbearer[ \t]+[A-Za-z0-9._~+/=-]{20,}"),
    re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|xox[baprs]-[A-Za-z0-9-]{16,}"
               r"|AIza[A-Za-z0-9_-]{30,})"),
    _SECRETOS_RE[0],  # sk-ant-, sk-, gh*_, glpat-, AKIA/ASIA con 16+ caracteres
)
_PATRONES_HITO_B = (
    # Stripe
    re.compile(r"(?<![A-Za-z0-9_-])(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{16,}"),
    # `mp_` por forma y longitud: `'mp_' + secrets.token_urlsafe(48)` son 64 de `[A-Za-z0-9_-]` y pueden no
    # llevar ningún dígito (repo knowledge-graphs, `store_auth.py:261`); `mp_utils` no llega a 43.
    re.compile(r"(?<![A-Za-z0-9_-])mp_[A-Za-z0-9_-]{43,}"),
)
# `hf_` (34) y `npm_` (36) alfanuméricos: cuerpo de 30+ sin `_`/`-` (un identificador `hf_hub_download` los
# lleva) con un dígito o mayúsculas y minúsculas; un token aleatorio sin ninguna de las dos es ≈ 1e-11.
_HF_NPM_RE = re.compile(r"(?<![A-Za-z0-9_-])(?:hf|npm)_([A-Za-z0-9]{30,})")
_ESQUEMA_DSN = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+.-")
_LETRA_ASCII = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz")
_DSN_USUARIO_RE = re.compile(r"""[^\s/@"'<>]*""")
_DSN_HOST_RE = re.compile(r"""[^\s"'<>]+""")
# Alta entropía, CONSERVADOR: solo con una palabra de secreto en las 40 posiciones anteriores de la misma
# línea. Se conservan los hexadecimales, las referencias propias y los identificadores sin dígitos.
_ENTROPIA_CONTEXTO_RE = re.compile(
    r"(?i)\b(?:api[ _-]?key|secret|secreto|token|password|passwd|passphrase|contrase[ñn]a|clave|credentials?"
    r"|credencial(?:es)?|auth|bearer|private[ _-]?key|access[ _-]?key)\b")
_ENTROPIA_CANDIDATA_RE = re.compile(r"(?<![A-Za-z0-9+_=-])[A-Za-z0-9+_=-]{20,}(?![A-Za-z0-9+_=-])")
_HEX_RE = re.compile(r"[0-9a-fA-F-]+")
_ENTROPIA_VENTANA = 40
_ENTROPIA_MINIMA = 3.5  # bits por carácter; una clave aleatoria de 20+ caracteres da ≥ 4


def _normalizar_nombre_secreto(clave):
    nombre = _ESCAPE_UNICODE_RE.sub(lambda m: chr(int(m[1], 16)), str(clave))
    return _CAMEL_RE.sub(r"\1_\2", nombre).replace(".", "_").replace("-", "_")


def es_nombre_secreto(clave):
    """True si el nombre identifica un secreto, salvo las claves de uso público."""
    nombre = _normalizar_nombre_secreto(clave)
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
    """Del primer BEGIN al siguiente END → marcador; un BEGIN sin END → excepción (el servidor lo rechaza)."""
    partes, cursor = [], 0
    while True:
        inicio = _PEM_INICIO_PARA_RE.search(texto, cursor)
        if inicio is None:
            break
        fin = _PEM_FIN_PARA_RE.search(texto, inicio.end())
        if fin is None:
            raise RedaccionInvalida("pem_incompleto", "bloque de clave privada sin su línea END")
        partes.extend((texto[cursor:inicio.start()], marcador))
        cursor = fin.end()
    partes.append(texto[cursor:])
    return "".join(partes)


def _argumentos_para(texto, marcador):
    """Credenciales de `curl -u|--user` y `mysql -p|--password=` (mismo troceo que `redactar()`)."""
    cambios = []
    _trocear(texto, 0, 0, cambios)
    if "'" in texto or '"' in texto:
        _trocear(texto, 0, 0, cambios, trozo=_TROZO_LITERAL_RE)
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


def _fin_entrecomillado(texto, inicio, barras, comilla):
    """Índice donde acaba un valor abierto con `barras` barras invertidas y `comilla` (privacy.py:44-53)."""
    fin = inicio
    while True:
        fin = texto.find(comilla, fin)
        if fin < 0:
            raise RedaccionInvalida("comilla_sin_cerrar", "una asignación de secreto tiene una comilla sin cerrar")
        previas, at = 0, fin - 1
        while at >= inicio and texto[at] == "\\":
            previas, at = previas + 1, at - 1
        if previas >= barras and (previas - barras) % (2 * (barras + 1)) == 0:
            return fin - barras
        fin += 1


def _fin_sin_comillas(texto, inicio):
    """Fin de un valor sin comillas: el terminador del servidor (`\\r\\n&}]"'`, privacy.py:55), salvo una
    comilla escapada con `\\`, que no cierra nada (`token=abc\\"; echo` en un JSON dentro de un texto): el
    servidor corta antes de ella y deja la comilla desemparejada; aquí el valor sigue hasta el siguiente.
    Lineal: cada búsqueda empieza donde acabó la anterior."""
    cursor = inicio
    while True:
        corte = _FIN_VALOR_RE.search(texto, cursor)
        if corte is None:
            return len(texto)
        k = corte.start()
        if texto[k] not in "\"'" or k == inicio or texto[k - 1] != "\\":
            return k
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
        sangria = _ESPACIOS_YAML_RE.match(linea).end()
        padre = sangria if sangria_lf is None else min(sangria, sangria_lf)
        if salto == "\r":
            # Un nombre tras CR puede heredar el margen de la línea que ve el oráculo.
            if sangria_lf is None:
                sangria_lf = sangria
        else:
            sangria_lf = None
        if valor_pendiente is not None:
            yield renglon, linea, _ESPACIO_VALOR_YAML_RE.match(linea).end(), valor_pendiente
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
        if "\r" in linea:
            partidas = (clave for clave in _CLAVE_YAML_CR_RE.finditer(linea) if "\r" in (clave[2] or clave[4]))
            claves = merge(claves, partidas, key=lambda clave: clave.start())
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
    margen = prefijo.strip(" \t")
    sangria_margen = len(prefijo) - len(prefijo.rstrip(" \t"))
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
            if (not admite_plano or limite_prefijo != padre or inicio == len(linea)
                    or not _INICIO_CONTINUACION_YAML_RE.match(texto, renglon.end())
                    or _COMILLA_VALOR_RE.match(linea, inicio) or _PREFIJO_SEGURO_RE.match(linea, inicio)
                    or (linea.startswith(marcador, inicio) and _TRAS_MARCADOR_RE.match(linea, inicio + len(marcador)))
                    or _es_valor_seguro(linea[inicio:], marcador)):
                continue
        fin = _fin_bloque_yaml(texto, renglon.end(), padre, linea_clave[:limite_prefijo], linea, lineas)
        if not bloque and fin == renglon.end():
            continue
        cursor = fin
        yield posicion, cursor, renglon[2]


def _bloques_yaml_para(texto, marcador):
    """Une los tramos del oráculo (LF/CRLF) y los que añade un CR como salto."""
    if ":" not in texto or not (_POSIBLE_BLOQUE_YAML_RE.search(texto)
                                or _POSIBLE_CONTINUACION_YAML_RE.search(texto)):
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


def _asignaciones_para(texto, marcador):
    """`nombre_de_secreto = valor` → `nombre_de_secreto = <marcador>` con el valor COMPLETO."""
    partes, posicion = [], 0
    nombres = ((m.start(), m.end(), m[2] or m[4]) for m in _NOMBRES_RE.finditer(texto))
    if "%" in texto or "\\" in texto or "\x1b" in texto or "\x9b" in texto:
        codificadas = _claves_yaml_codificadas(texto, _ASIGNACION_YAML_TRAS_LIMITE_RE)
        nombres = merge(nombres, ((m.start(), m.end(), m[2]) for m in codificadas))
    for comienzo, inicio, nombre in nombres:
        if comienzo < posicion or not es_nombre_secreto(nombre):
            continue
        if _PREFIJO_SEGURO_RE.match(texto, inicio) or (
                texto.startswith(marcador, inicio) and _TRAS_MARCADOR_RE.match(texto, inicio + len(marcador))):
            continue
        comilla = _COMILLA_VALOR_RE.match(texto, inicio)
        if comilla:
            barras = len(comilla.group(1))
            inicio = comilla.end()
            fin = _fin_entrecomillado(texto, inicio, barras, comilla.group(2))
        elif texto.startswith(("[", "{"), inicio):  # lista u objeto: hasta el fin de línea, sus comillas no la cortan
            corte = _FIN_LINEA_RE.search(texto, inicio)
            fin = corte.start() if corte else len(texto)
        else:
            fin = _fin_sin_comillas(texto, inicio)
        if fin <= inicio or _es_valor_seguro(texto[inicio:fin], marcador):
            continue
        partes.extend((texto[posicion:inicio], marcador))
        posicion = fin
    partes.append(texto[posicion:])
    return "".join(partes)


def _entropia(cadena):
    total = len(cadena)
    return -sum(n / total * math.log2(n / total) for n in collections.Counter(cadena).values())


def _parece_clave(candidata):
    return (any(c.islower() for c in candidata) and any(c.isupper() for c in candidata)
            and any(c.isdigit() for c in candidata) and _HEX_RE.fullmatch(candidata) is None
            and _entropia(candidata) >= _ENTROPIA_MINIMA)


# La primera alternativa consume las URLs para que ningún tramo se confunda con una referencia propia.
# Fuera de ellas, una referencia empieza fuera de una palabra o ruta (también tras escapes JSON) y su
# generación no admite texto pegado, otra generación ni un sufijo con dos puntos como `#g1:x`.
_REFERENCIA_PROPIA_RE = re.compile(
    r"://[\w.~:/?#\[\]@!$&()*+,;=%-]*|"
    r"(?P<referencia>(?:(?<![\w./-])|(?<=\\[bfnrt]))custom-agents:[\w.-]+/[\w.-]+#g[1-9][0-9]*"
    r"(?!\w|#g[0-9]|:[\w/]))"
)


def _entropia_para(texto, marcador):
    """Candidatas de alta entropía junto a una palabra de secreto → marcador. El contexto se mira en la
    SALIDA ya escrita, no en la entrada: así una segunda pasada ve lo mismo y la redacción es idempotente
    (si se mirara la entrada, al cambiar una candidata larga por el marcador, más corto, otra palabra de
    secreto entraría en la ventana de la candidata siguiente)."""
    partes, posicion, cola = [], 0, ""
    referencias = (m for m in _REFERENCIA_PROPIA_RE.finditer(texto) if m.group("referencia") is not None)
    referencia = next(referencias, None)
    for m in _ENTROPIA_CANDIDATA_RE.finditer(texto):
        while referencia and referencia.end() <= m.start():
            referencia = next(referencias, None)
        if referencia and referencia.start() <= m.start() and m.end() <= referencia.end():
            continue
        antes = (cola + texto[max(posicion, m.start() - _ENTROPIA_VENTANA):m.start()])[-_ENTROPIA_VENTANA:]
        ventana = antes[antes.rfind("\n") + 1:]
        if _ENTROPIA_CONTEXTO_RE.search(ventana) and _parece_clave(m.group()):
            partes.extend((texto[posicion:m.start()], marcador))
            cola = (antes + marcador)[-_ENTROPIA_VENTANA:]
            posicion = m.end()
    partes.append(texto[posicion:])
    return "".join(partes)


def _validar_marcador(marcador):
    if not isinstance(marcador, str) or not marcador:
        raise ValueError("el marcador debe ser una cadena no vacía")


def _hf_npm_para(texto, marcador):
    def sustituir(m):
        cuerpo = m.group(1)
        clave = any(c.isdigit() for c in cuerpo) or (any(c.isupper() for c in cuerpo) and any(c.islower() for c in cuerpo))
        return marcador if clave else m.group(0)
    return _HF_NPM_RE.sub(sustituir, texto)


def _es_palabra(caracter):
    return caracter.isalnum() or caracter == "_"


def _dsn_para(texto, marcador):
    """DSN con credenciales (`esquema://usuario:clave@host…`) → marcador entero, en tiempo LINEAL.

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
    partes, posicion, cursor = [], 0, 0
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
        partes.extend((texto[posicion:inicio], marcador))
        posicion = cursor = host.end()
    partes.append(texto[posicion:])
    return "".join(partes)


def _crudo_para(texto, marcador):
    """Las reglas sobre el texto tal cual (privacy.py:121-129), sin la vista JSON."""
    texto = _bloques_yaml_para(texto, marcador)
    texto = _pem_para(texto, marcador)
    for patron in _PATRONES_PARA:
        texto = patron.sub(lambda _m: marcador, texto)
    texto = _jwt_para(texto, marcador)
    for patron in _PATRONES_HITO_B:
        texto = patron.sub(lambda _m: marcador, texto)
    texto = _hf_npm_para(_dsn_para(texto, marcador), marcador)
    texto = _argumentos_para(texto, marcador)
    texto = _asignaciones_para(texto, marcador)
    return _entropia_para(texto, marcador)


def _texto_para(texto, marcador, anidamiento):
    """Redacción de un texto; si es JSON entero, como estructura (privacy.py:111-130).

    El JSON que cambia se devuelve compacto, como el servidor, pero además pasa por las reglas del
    texto crudo: el servidor, al recibirlo, ya no ve cambios en la vista JSON y lee la forma cruda, donde
    una clave escapada o un valor vacío al final de una cadena (`"…secret: "`) se leen de otra manera.
    Lo que esa pasada aún tapa (o rechaza) queda tapado (o rechazado) aquí."""
    if anidamiento > _JSON_ANIDAMIENTO_MAX:
        raise RedaccionInvalida("estructura_excede", "texto JSON anidado más allá del tope")
    if anidamiento:
        return _pasada_para(texto, marcador, anidamiento)[0]
    # En el nivel exterior, un texto JSON se repasa hasta que no cambia: la pasada cruda puede dejar en
    # él algo que la vista JSON aún corrige (el marcador pegado a un carácter escapado). Así la salida es
    # idempotente. Cada pasada es lineal y hay un tope: si no se estabiliza, no se devuelve nada.
    for _ in range(_PASADAS_MAX):
        nuevo, era_json = _pasada_para(texto, marcador, anidamiento)
        if nuevo == texto or not era_json:
            return nuevo
        texto = nuevo
    raise RedaccionInvalida("redaccion_inestable", "el texto JSON no se estabiliza al redactarlo")


_PASADAS_MAX = 4


def _pasada_para(texto, marcador, anidamiento):
    """Una pasada: vista JSON (si el texto entero lo es) y reglas del texto crudo. Devuelve el texto y si
    era JSON."""
    texto = _privados_para(texto, marcador)
    decodificado = _decodificar_json(texto)
    if decodificado is not None:
        recorrido = _Recorrido(marcador)
        limpio = _visitar(decodificado, recorrido, 0, anidamiento + 1)
        if recorrido.cambiado:  # como el servidor: reserializa solo si algo cambió
            texto = json.dumps(limpio, ensure_ascii=False, separators=(",", ":"))
    return _crudo_para(texto, marcador), decodificado is not None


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
    limpio = _texto_para(str(texto), marcador, 0)
    _validar_reescaneo(limpio)
    return limpio


# ---- redactar_estructura_para y preparar_envio (kairos-memory T-02) — FUERA del bloque replicado ------
# Topes del servidor: 10.000 nodos, profundidad 16, 8 niveles de JSON dentro de cadenas y
# un presupuesto compartido de reescaneo de 4 veces la longitud de los valores de texto.
_ESTRUCTURA_NODOS_MAX = 10000
_ESTRUCTURA_PROFUNDIDAD_MAX = 16
_JSON_ANIDAMIENTO_MAX = 8
_FACTOR_REESCANEO = 4
_PARECE_JSON_RE = re.compile(r"\s*[{\[\"]")


def _decodificar_json(texto):
    """Devuelve un objeto, lista o cadena si el texto entero es JSON de ese tipo."""
    if _PARECE_JSON_RE.match(texto):
        try:
            return json.loads(texto)
        except (ValueError, RecursionError):
            pass
    return None


def _comprobar_limites(nodos, profundidad):
    if nodos > _ESTRUCTURA_NODOS_MAX or profundidad > _ESTRUCTURA_PROFUNDIDAD_MAX:
        raise RedaccionInvalida("estructura_excede", "estructura con más nodos o profundidad que el tope")


def _valores_de_texto(valor):
    pendientes = [(valor, 0)]
    nodos = 0
    while pendientes:
        actual, profundidad = pendientes.pop()
        nodos += 1
        _comprobar_limites(nodos, profundidad)
        if isinstance(actual, str):
            yield actual
        elif isinstance(actual, dict):
            pendientes.extend((hijo, profundidad + 1) for hijo in actual.values())
        elif isinstance(actual, (list, tuple)):
            pendientes.extend((hijo, profundidad + 1) for hijo in actual)


def _validar_reescaneo(valor):
    """Mide el JSON que se enviaría, ya que la redacción cambia tanto el presupuesto como su consumo."""
    textos = list(_valores_de_texto(valor))
    restante = _FACTOR_REESCANEO * sum(map(len, textos))
    pendientes = [(texto, 0) for texto in textos]
    while pendientes:
        texto, anidamiento = pendientes.pop()
        if anidamiento:
            if anidamiento > _JSON_ANIDAMIENTO_MAX:
                raise RedaccionInvalida("estructura_excede", "texto JSON anidado más allá del tope")
            restante -= len(texto)
            if restante < 0:
                raise RedaccionInvalida("estructura_excede", "el texto JSON supera el presupuesto de reescaneo")
        decodificado = _decodificar_json(texto)
        if decodificado is not None:
            pendientes.extend((hijo, anidamiento + 1) for hijo in _valores_de_texto(decodificado))


class _Recorrido:
    __slots__ = ("marcador", "nodos", "cambiado", "_escapado")

    def __init__(self, marcador):
        self.marcador, self.nodos, self.cambiado = marcador, 0, False
        self._escapado = None

    def separar_escapes(self, texto):
        """Dentro de un texto JSON, el marcador seguido de un carácter que `json.dumps` escapa (comilla,
        barra invertida o control) queda en el texto crudo pegado a una barra (`[REDACTADO]` + `\\"`): el
        servidor no lo da por seguro (privacy.py:39) y vuelve a ver un valor. Un espacio entre ambos lo
        deja seguro en las dos vistas. Un valor entrecomillado entero (`"[REDACTADO]"`, el de un JSON
        anidado) no se toca: en crudo es `\\"[REDACTADO]\\"` y el servidor lo lee como valor entre comillas."""
        if self.marcador not in texto:
            return texto
        if self._escapado is None:
            m = re.escape(self.marcador)
            self._escapado = re.compile(r'(?<!")' + m + r'(?=["\\\x00-\x1f])|(?<=")' + m + r'(?=[\\\x00-\x1f])')
        return self._escapado.sub(self.marcador + " ", texto)


def _clave_libre(clave, originales, salida, siguiente):
    """Reserva las claves originales aunque aún no hayan pasado al diccionario de salida."""
    if clave not in originales and clave not in salida:
        return clave
    n = siguiente.get(clave, 2)
    libre = f"{clave} ({n})"
    while libre in originales or libre in salida:
        n += 1
        libre = f"{clave} ({n})"
    siguiente[clave] = n + 1
    return libre


def _visitar(valor, recorrido, profundidad, anidamiento):
    """Copia redactada de `valor`: la clave con nombre de secreto tapa su valor entero (sea cadena, número
    o subestructura) salvo vacío, `None` o valor seguro; las cadenas, y el texto de las claves, pasan por
    `_texto_para`. Dentro de un texto JSON (`anidamiento` > 0) el servidor también lee la forma cruda
    (privacy.py:115-129): ahí `None` bajo un nombre de secreto se tapa (`"password":null` es un valor
    para `_assignments`) y el marcador no queda pegado a un carácter que se escapa."""
    recorrido.nodos += 1
    _comprobar_limites(recorrido.nodos, profundidad)
    if isinstance(valor, str):
        limpio = _texto_para(valor, recorrido.marcador, anidamiento)
        if anidamiento:
            limpio = recorrido.separar_escapes(limpio)
        recorrido.cambiado |= limpio != valor
        return limpio
    if isinstance(valor, (list, tuple)):
        return [_visitar(hijo, recorrido, profundidad + 1, anidamiento) for hijo in valor]
    if isinstance(valor, dict):
        salida, siguiente = {}, {}
        for clave, hijo in valor.items():
            nueva = clave
            if isinstance(clave, str):
                nueva = _texto_para(clave, recorrido.marcador, anidamiento)
                if anidamiento:
                    nueva = recorrido.separar_escapes(nueva)
                if nueva != clave:
                    recorrido.cambiado = True
                    nueva = _clave_libre(nueva, valor, salida, siguiente)
            if (es_nombre_secreto(clave) and (hijo is not None or anidamiento) and not (isinstance(hijo, str) and (
                    hijo == "" or _es_valor_seguro(hijo, recorrido.marcador)))):
                salida[nueva] = recorrido.marcador
                recorrido.cambiado = True
            else:
                salida[nueva] = _visitar(hijo, recorrido, profundidad + 1, anidamiento)
        return salida
    return valor


def redactar_estructura_para(obj, marcador):
    """Copia redactada de `obj` (dicts, listas y tuplas → listas; escalares tal cual) para un servidor
    que acepta `marcador` como valor seguro. Cubre también `payload.structured`, que el servidor no
    redacta. No muta la entrada y es determinista. Lanza `RedaccionInvalida` si pasa los topes de
    nodos, profundidad o reescaneo o si un texto no se puede redactar sin riesgo."""
    _validar_marcador(marcador)
    limpio = _visitar(obj, _Recorrido(marcador), 0, 0)
    _validar_reescaneo(limpio)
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
