"""Todo docs/<ruta>.md publicado tiene su espejo docs/en/<ruta>.md, y los enlaces relativos de los dos funcionan.

Quedan fuera docs/roadmap/ (artefactos del ciclo, solo ES) y docs/knowledge/ (memoria local, no se publica).
La prueba no juzga la traducción: solo que ningún documento se quede en un idioma y que se pueda pasar de uno a otro."""
import os
import re
import subprocess
from pathlib import Path, PurePosixPath

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FUERA = ("docs/en/", "docs/roadmap/", "docs/knowledge/")
# El original no se edita para añadir el enlace: es la constitución del proyecto.
SIN_ENLACE_EN_EL_ORIGINAL = {"docs/CONSTITUTION.md"}
_BLOQUE = re.compile(r"^[ \t]*(```|~~~).*?^[ \t]*\1[^\n]*$", re.S | re.M)
_CODIGO = re.compile(r"`[^`\n]*`")
_ENLACE = re.compile(r"\]\(<?([^)\s>]+)>?\)")


def _publicados():
    salida = subprocess.run(["git", "-c", "core.quotepath=false", "ls-files", "--cached", "--others", "--exclude-standard", "docs"],
                            cwd=RAIZ, capture_output=True, encoding="utf-8")
    if salida.returncode:
        rutas = [p.relative_to(RAIZ).as_posix() for p in (RAIZ / "docs").rglob("*.md")]
    else:
        rutas = [r for r in salida.stdout.splitlines() if r.endswith(".md")]
    return sorted({r for r in rutas if (RAIZ / r).is_file()})


TODOS = _publicados()
ORIGINALES = [r for r in TODOS if not r.startswith(FUERA)]
ESPEJOS = [r for r in TODOS if r.startswith("docs/en/")]


def _enlaces(ruta):
    texto = _BLOQUE.sub("", (RAIZ / ruta).read_text(encoding="utf-8").replace("\r\n", "\n"))
    return [e.split("#")[0] for e in _ENLACE.findall(_CODIGO.sub("", texto)) if not re.match(r"[a-z][a-z0-9+.-]*:|#", e)]


def _destino(ruta, enlace):
    return PurePosixPath(os.path.normpath(PurePosixPath(ruta).parent / enlace).replace(os.sep, "/")).as_posix()


def test_hay_documentos_que_comprobar():
    assert len(ORIGINALES) > 50


@pytest.mark.parametrize("ruta", ORIGINALES)
def test_cada_documento_tiene_espejo_en_ingles_y_se_enlazan(ruta):
    espejo = "docs/en/" + ruta[len("docs/"):]
    assert (RAIZ / espejo).is_file(), f"falta {espejo}"
    assert ruta in {_destino(espejo, e) for e in _enlaces(espejo)}, f"{espejo} no enlaza con su original"
    if ruta not in SIN_ENLACE_EN_EL_ORIGINAL:
        assert espejo in {_destino(ruta, e) for e in _enlaces(ruta)}, f"{ruta} no enlaza con su espejo"


@pytest.mark.parametrize("ruta", ESPEJOS)
def test_ningun_espejo_se_queda_sin_original(ruta):
    assert (RAIZ / ("docs/" + ruta[len("docs/en/"):])).is_file()


@pytest.mark.parametrize("ruta", ORIGINALES + ESPEJOS)
def test_los_enlaces_relativos_existen(ruta):
    rotos = [e for e in _enlaces(ruta) if e and not (RAIZ / ruta).parent.joinpath(e).exists()]
    assert not rotos, rotos
