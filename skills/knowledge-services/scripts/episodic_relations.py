"""Relaciones deterministas de los hitos: generador neutro, sin modelo, red ni procesos.

Lee el ledger y los frontmatter de la iniciativa y devuelve, por hito, una lista
`[{sujeto, predicado, objeto, evidencia}]`. Los predicados son una lista cerrada y versionada;
`evidencia` es una linea (o un fragmento literal de una linea) de la fuente, de 300 caracteres como maximo.
No nombra ningun backend: cada adaptador decide si las usa y como."""

import posixpath
import re
import sys

# Consolas y tuberías de Windows pueden arrancar con una codificación local.
for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001 — stream sin reconfigure, ya leído o None

VERSION_PREDICADOS = 1
PREDICADOS = ("tiene_tarea", "toca", "pertenece_a", "tiene_artefacto", "se_apoya_en", "afecta_a")
MAX_EVIDENCIA = 300
_FECHA = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}-")
_ARCHIVOS = re.compile(r"^\s*-\s*\*\*Archivos\*\*\s*:(.*)$")
_TITULO = re.compile(r"^#\s+\S")
_MAX_MEMORIA = 64 * 1024
_ABSOLUTA = re.compile(r"^(?:[A-Za-z]:[\\/]|[\\/]|~)")
# Lista blanca de una ruta del repo: letras Unicode, cifras, espacios, `_ . , @ + - * [ ] ( ) $` dentro de un segmento.
_SEGMENTO = r"[\w .,@+\-\[\]()$*]+"
_RUTA_REPO = re.compile(rf"{_SEGMENTO}(?:/{_SEGMENTO})*")
_UNIDAD = re.compile(r"[A-Za-z]:")
_VAR_PORCIENTO = re.compile(r"%[^%/\s]+%")
_SEPARADORES_DE_CITA = re.compile(r"[\s`'\",;]+")
_PUNTUACION_BORDE = "([{<)]}>.:!?"


def es_absoluta(ruta):
    """Ruta absoluta, de red o del home: nunca sale del repositorio."""
    return isinstance(ruta, str) and bool(_ABSOLUTA.match(ruta.strip()))


def iniciativa_de(slug):
    return _FECHA.sub("", slug)


def _ventana(linea, fragmento=None):
    """La línea (o una ventana de 300 caracteres de ella), o None si la línea ENTERA no es segura.

    Se valida entera ANTES de recortar: el corte podría caer dentro de una ruta ajena y dejar un trozo con forma de
    ruta del repo. Una línea insegura no se recorta nunca."""
    linea = linea.strip()
    if not evidencia_segura(linea):
        return None
    if len(linea) <= MAX_EVIDENCIA:
        return linea
    inicio = max(0, linea.find(fragmento) - 100) if fragmento and fragmento in linea else 0
    return linea[inicio:inicio + MAX_EVIDENCIA].strip()


def relacion(sujeto, predicado, objeto, evidencia):
    if predicado not in PREDICADOS:
        raise ValueError(f"predicado fuera de la lista cerrada v{VERSION_PREDICADOS}: {predicado!r}")
    for valor in (sujeto, objeto, evidencia):
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError("sujeto, objeto y evidencia son texto no vacio")
    if "\n" in evidencia or "\r" in evidencia:
        raise ValueError("la evidencia es una sola linea")
    return {"sujeto": sujeto, "predicado": predicado, "objeto": objeto, "evidencia": evidencia}


def _linea_con(texto, fragmento):
    for linea in texto.splitlines():
        if fragmento in linea and linea.strip():
            return _ventana(linea, fragmento)
    return None


def _titulo_de(texto):
    for linea in texto.splitlines():
        if _TITULO.match(linea):
            return _ventana(linea)
    return None


def _bloque_de_tarea(texto_ledger, tarea):
    lineas, dentro, bloque, cabecera = texto_ledger.splitlines(), False, [], None
    for linea in lineas:
        if re.match(rf"^###\s+{re.escape(tarea)}\b", linea):
            dentro, cabecera = True, linea
        elif dentro and re.match(r"^##", linea):
            break
        elif dentro:
            bloque.append(linea)
    return cabecera, bloque


def _relativa(ruta, raiz):
    """Ruta relativa al repo si la absoluta cae dentro de el; None si es absoluta ajena o del home."""
    if raiz is None or ruta.strip().startswith("~"):
        return None
    base = str(raiz).replace("\\", "/").rstrip("/") + "/"
    limpia = posixpath.normpath(ruta.strip().replace("\\", "/"))
    return limpia[len(base):] if limpia.startswith(base) and len(limpia) > len(base) else None


def _destino_permitido(destino):
    """Lista blanca fail-closed: SOLO una ruta relativa al repo con caracteres de ruta admitidos; todo lo demás, None.

    Se rechazan la raíz, la unidad (también `C:` sin barra), `~` y `$` al inicio, `${`, `%VAR%`, `..`, `:` y `\\`."""
    if not isinstance(destino, str) or not destino or destino != destino.strip():
        return None
    if (destino[0] in "/~$" or _UNIDAD.match(destino) or "${" in destino or _VAR_PORCIENTO.search(destino)
            or ":" in destino or "\\" in destino):
        return None
    if not _RUTA_REPO.fullmatch(destino):
        return None
    for segmento in destino.split("/"):
        if not segmento.strip(" .") or segmento in (".", ".."):
            return None
    return destino


def _destino(fichero, raiz):
    """Ruta del repo que se envia: relativa, normalizada y de la lista blanca; nunca absoluta ajena ni con `..` que escape."""
    if es_absoluta(fichero):
        return _destino_permitido(_relativa(fichero, raiz))
    limpia = posixpath.normpath(fichero.strip().replace("\\", "/"))
    return _destino_permitido(None if limpia in (".", "..") or limpia.startswith("../") else limpia)


def _con_forma_de_ruta(token):
    return ("/" in token or "\\" in token or "//" in token or "file:" in token.lower()
            or bool(re.match(r"~.", token)) or bool(_UNIDAD.match(token)))


def evidencia_segura(texto):
    """True si ninguna secuencia de la cita con forma de ruta deja de ser exactamente una ruta del repo admitida.

    Fail-closed: `C:\\Users\\Juan persona\\datos`, `/home/x`, `~/x`, `~x`, `D:x`, `file:`, `//srv`, `$HOME/x` o `..`
    hacen que la relación se descarte entera; no se redacta a medias."""
    for token in _SEPARADORES_DE_CITA.split(texto):
        token = token.strip(_PUNTUACION_BORDE)
        if not token or not _con_forma_de_ruta(token) or not token.strip("/\\"):
            continue
        if _destino_permitido(token) != token:
            return False
    return True


def _tarea(hito, ini, texto_ledger, raiz=None):
    tarea = hito["tarea"]
    sujeto = f"{ini}#{tarea}"
    cabecera, bloque = _bloque_de_tarea(texto_ledger, tarea)
    if cabecera is None:
        return []
    evidencia = _ventana(cabecera) or f"### {tarea}"
    relaciones = [relacion(ini, "tiene_tarea", sujeto, evidencia), relacion(sujeto, "pertenece_a", ini, evidencia)]
    for linea in bloque:
        encontrada = _ARCHIVOS.match(linea)
        if encontrada:
            vistos = []
            for fichero in re.findall(r"`([^`]+)`", encontrada.group(1)):
                destino = _destino(fichero, raiz)
                if destino is None or destino in vistos:
                    continue
                vistos.append(destino)
                # La cita literal solo viaja si es segura; si no, se construye desde la ruta ya admitida.
                literal = _ventana(linea, fichero)
                evidencia = literal if literal and destino == fichero else f"- **Archivos**: `{destino}`"
                relaciones.append(relacion(sujeto, "toca", destino, evidencia))
            break
    return relaciones


def _memoria(fm, texto):
    return fm.get("id") if isinstance(fm.get("id"), str) and fm["id"] else None


def _es_adr(ruta, fm):
    return "/adr/" in ruta or str(fm.get("id", "")).startswith("ADR")


def memorias_aprobadas(raiz, lector, frontmatter, categorias=None):
    """Entradas de `docs/knowledge/approved/` con `fuentes` y de una categoria enrutada al backend (`categorias`:
    claves de `taxonomy.json` con `routing` activo). Sin `categorias` no sale ninguna: fail-closed (CWE-200)."""
    salida = []
    if not categorias:
        return salida
    for ruta in sorted((raiz / "docs/knowledge/approved").glob("**/*.md")):
        relativa = ruta.relative_to(raiz).as_posix()
        leido = lector.read_text(raiz, relativa, max_bytes=_MAX_MEMORIA)
        if leido.get("status") != "ok":
            continue
        texto = leido["text"].replace("\r\n", "\n")
        fm = frontmatter(texto)
        categoria = next((v for v in (fm.get("category"), fm.get("categoria")) if isinstance(v, str) and v), None)
        if categoria in categorias and _memoria(fm, texto) and isinstance(fm.get("fuentes"), list):
            salida.append({"ruta": relativa, "texto": texto, "fm": fm})
    return salida


def _apoyos(slug, artefacto, memorias):
    fuente = f"docs/roadmap/{slug}/{artefacto}"
    relaciones = []
    for memoria in memorias:
        fm = memoria["fm"]
        if fuente not in fm["fuentes"]:
            continue
        identificador = fm["id"]
        relaciones.append(relacion(identificador, "se_apoya_en", fuente,
                                   _linea_con(memoria["texto"], fuente) or fuente))
        piezas = fm.get("afecta_a")
        if _es_adr(memoria["ruta"], fm) and isinstance(piezas, list):
            for pieza in piezas:
                if isinstance(pieza, str) and pieza:
                    relaciones.append(relacion(identificador, "afecta_a", pieza,
                                               _linea_con(memoria["texto"], pieza) or pieza))
    return relaciones


def _artefacto(hito, slug, ini, texto_ledger, leer, memorias):
    nombre = hito["artefacto"]
    sujeto = f"{ini}/{nombre}"
    if nombre.startswith("tasks.md#"):
        evidencia = _linea_con(texto_ledger, hito.get("title", "")) if hito.get("title") else None
    else:
        evidencia = _titulo_de(leer(nombre))
    evidencia = evidencia or _ventana(str(hito.get("title") or nombre).replace("\n", " ")) or nombre
    relaciones = [relacion(sujeto, "pertenece_a", ini, evidencia)]
    if nombre in ("design.md", "retro.md"):
        relaciones.append(relacion(ini, "tiene_artefacto", sujeto, evidencia))
    if nombre == "evaluation.md":
        for otro in ("spec.md", "improvement-plan.md"):
            titulo = _titulo_de(leer(otro))
            if titulo:
                relaciones.append(relacion(ini, "tiene_artefacto", f"{ini}/{otro}", titulo))
    return relaciones + _apoyos(slug, nombre, memorias)


def relaciones_del_hito(hito, *, texto_ledger, leer, memorias, raiz=None):
    """Relaciones de un hito (`tarea`, `veredicto`, `decision` o `retro`); lista vacia si no hay de que leer."""
    slug = hito.get("slug")
    if not isinstance(slug, str) or not slug:
        return []
    ini = iniciativa_de(slug)
    if hito.get("origen") == "tarea":
        relaciones = _tarea(hito, ini, texto_ledger, raiz)
    elif isinstance(hito.get("artefacto"), str):
        relaciones = _artefacto(hito, slug, ini, texto_ledger, leer, memorias)
    else:
        return []
    return [r for r in relaciones if evidencia_segura(r["evidencia"])]
