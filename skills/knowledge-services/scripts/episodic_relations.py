"""Relaciones deterministas de los hitos: generador neutro, sin modelo, red ni procesos.

Lee el ledger y los frontmatter de la iniciativa y devuelve, por hito, una lista
`[{sujeto, predicado, objeto, evidencia}]`. Los predicados son una lista cerrada y versionada;
`evidencia` es una linea (o un fragmento literal de una linea) de la fuente, de 300 caracteres como maximo.
No nombra ningun backend: cada adaptador decide si las usa y como."""

import posixpath
import re

VERSION_PREDICADOS = 1
PREDICADOS = ("tiene_tarea", "toca", "pertenece_a", "tiene_artefacto", "se_apoya_en", "afecta_a")
MAX_EVIDENCIA = 300
_FECHA = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}-")
_ARCHIVOS = re.compile(r"^\s*-\s*\*\*Archivos\*\*\s*:(.*)$")
_TITULO = re.compile(r"^#\s+\S")
_MAX_MEMORIA = 64 * 1024
_ABSOLUTA = re.compile(r"^(?:[A-Za-z]:[\\/]|[\\/]|~)")
_VAR_ENTORNO = re.compile(r"\$\{?[A-Za-z_]|%[A-Za-z_][^%\s]*%")
_RUTA_EN_TEXTO = re.compile(r"(?:^|[\s(\[\"'=:])(?:[A-Za-z]:[\\/]|/[\w.~-]+/|~[/\\])")


_NO_ESPACIO = r"[^\s`'\")]*"
_PATRONES_RUTA = tuple(re.compile(patron) for patron in (
    r"\\\\[^\s\\/`'\"]+[\\/]" + _NO_ESPACIO,                       # UNC: \\srv\home\persona
    r"file:/{1,3}" + _NO_ESPACIO,                                         # file:///home/persona
    r"[A-Za-z]:[\\/]" + _NO_ESPACIO,                                      # C:\Users\persona
    r"(?<![\w\\])\\[\w.~$@+-]+\\" + _NO_ESPACIO,                       # \Users\persona sin unidad
    r"(?<![\w.:/\\-])/(?:[\w.~@+-]+/)+[\w.~@+-]*",                      # /home/persona/x
    r"(?<![\w])~[/\\]" + _NO_ESPACIO,                                    # ~/x
    r"\$\{?[A-Za-z_]\w*\}?[/\\]" + _NO_ESPACIO,                          # $HOME/x
    r"%[A-Za-z_]\w*%[/\\]?" + _NO_ESPACIO,                               # %USERPROFILE%\x
))
_RUTA_REPO = re.compile(r"[A-Za-z0-9_@+.*-]+(?:/[A-Za-z0-9_@+.*-]+)*")


def sin_rutas(texto):
    """Sustituye por `[RUTA]` toda secuencia con forma de ruta absoluta, UNC, URI de fichero o del home."""
    for patron in _PATRONES_RUTA:
        texto = patron.sub("[RUTA]", texto)
    return texto


def es_absoluta(ruta):
    """Ruta absoluta, de red o del home: nunca sale del repositorio."""
    return isinstance(ruta, str) and bool(_ABSOLUTA.match(ruta.strip()))


def iniciativa_de(slug):
    return _FECHA.sub("", slug)


def _ventana(linea, fragmento=None):
    linea = linea.strip()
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
    return {"sujeto": sujeto, "predicado": predicado, "objeto": objeto, "evidencia": sin_rutas(evidencia)}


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
    """Lista blanca: solo rutas relativas al repo con caracteres de ruta normales; lo demás se descarta."""
    return destino if destino and _RUTA_REPO.fullmatch(destino) else None


def _destino(fichero, raiz):
    """Ruta del repo que se envia: sin `..` que escape, sin variables de entorno y nunca absoluta ajena."""
    if _VAR_ENTORNO.search(fichero):
        return None
    if es_absoluta(fichero):
        return _destino_permitido(_relativa(fichero, raiz))
    limpia = posixpath.normpath(fichero.strip().replace("\\", "/"))
    return _destino_permitido(None if limpia in (".", "..") or limpia.startswith("../") else limpia)


def _tarea(hito, ini, texto_ledger, raiz=None):
    tarea = hito["tarea"]
    sujeto = f"{ini}#{tarea}"
    cabecera, bloque = _bloque_de_tarea(texto_ledger, tarea)
    if cabecera is None:
        return []
    evidencia = _ventana(cabecera)
    relaciones = [relacion(ini, "tiene_tarea", sujeto, evidencia), relacion(sujeto, "pertenece_a", ini, evidencia)]
    for linea in bloque:
        encontrada = _ARCHIVOS.match(linea)
        if encontrada:
            vistos, hay_absolutas = [], False
            ficheros = re.findall(r"`([^`]+)`", encontrada.group(1))
            for fichero in ficheros:
                hay_absolutas = hay_absolutas or es_absoluta(fichero)
            # Una ruta absoluta o una variable de entorno fuera de las comillas tambien viajaria en la cita literal.
            fuera = re.sub(r"`[^`]*`", " ", linea)
            hay_absolutas = hay_absolutas or bool(_RUTA_EN_TEXTO.search(fuera) or _VAR_ENTORNO.search(linea)
                                                  or sin_rutas(linea) != linea)
            for fichero in ficheros:
                destino = _destino(fichero, raiz)
                if destino is None or destino in vistos:
                    continue
                vistos.append(destino)
                # Con una ruta absoluta en la linea, la cita literal la arrastraria: se sintetiza sin ella.
                evidencia = (f"- **Archivos**: `{destino}`" if hay_absolutas or destino != fichero
                             else _ventana(linea, fichero))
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
    evidencia = evidencia or _ventana(str(hito.get("title") or nombre).replace("\n", " "))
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
        return _tarea(hito, ini, texto_ledger, raiz)
    if isinstance(hito.get("artefacto"), str):
        return _artefacto(hito, slug, ini, texto_ledger, leer, memorias)
    return []
