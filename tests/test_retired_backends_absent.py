#!/usr/bin/env python3
"""No regresion de la retirada de los backends de memoria (plugin-audit-2 T-41).

Los adaptadores Kwipu (`markdown-export`) y Graphiti se retiraron en 4.0.0 y el usuario decidio
(2026-11-26) borrar todo rastro del codigo vivo. Este test es el UNICO sitio vivo que puede
nombrarlos: recorre el arbol (ficheros versionados y nuevos sin ignorar) y falla con la lista de
rutas que aun los citan. Solo quedan como se escribieron los registros fechados de la
`LISTA_BLANCA` (roadmap, memoria del proyecto, CHANGELOG y la copia literal de una tarea historica
que usa `test_task_brief.py`).

Ejecutar: python -m pytest -q -p no:xdist tests/test_retired_backends_absent.py
"""
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PATRON = re.compile(r"kwipu|graphiti|markdown[-_]export", re.IGNORECASE)

# Registros fechados: se conservan tal como se escribieron. Prefijos con `/` final = carpeta.
LISTA_BLANCA = (
    "docs/roadmap/",
    "docs/knowledge/",
    "CHANGELOG.md",
    "CHANGELOG.es.md",
    "tests/test_retired_backends_absent.py",
    "agent-kits/shared/fixtures/task-brief-historical-t08.md",
    "tests/fixtures/ledger-copies/",   # copias literales fijas de docs/roadmap/ (auditoria-astra T-12): historia
)

# Sin git (tarball exportado): recorrido del disco sin lo que nunca es fuente del plugin.
_DIRS_FUERA = {".git", ".venv", "venv", "node_modules", "dist", "__pycache__", ".pytest_cache"}

# fix1 (gap 3): `.claude/` es la configuracion local del proyecto; lo VERSIONADO de ella si se recorre (con git, por
# `ls-files --cached`; sin git, esta configuracion conocida, la que declara los backends). Lo local no versionado
# (`settings.json`, estados, cachés) sigue fuera.
_CLAUDE_VERSIONADO_SIN_GIT = (".claude/knowledge-services/taxonomy.json",)


def _en_lista_blanca(ruta):
    return any(ruta == p or (p.endswith("/") and ruta.startswith(p)) for p in LISTA_BLANCA)


def _git_ls(root, *args):
    salida = subprocess.run(["git", "-C", root, "ls-files", "-z", *args],
                            capture_output=True, check=True, timeout=60).stdout
    return [r.decode("utf-8", "replace") for r in salida.split(b"\0") if r]


def _ficheros_vivos(root=ROOT):
    try:
        versionados = _git_ls(root, "--cached")
        nuevos = [r for r in _git_ls(root, "--others", "--exclude-standard") if not r.startswith(".claude/")]
        return sorted(set(versionados) | set(nuevos))
    except (OSError, subprocess.SubprocessError):
        rutas = []
        for base, dirs, ficheros in os.walk(root):
            dirs[:] = [d for d in dirs if d not in _DIRS_FUERA]
            rutas += [os.path.relpath(os.path.join(base, f), root).replace(os.sep, "/") for f in ficheros]
        return sorted(r for r in rutas if not r.startswith(".claude/") or r in _CLAUDE_VERSIONADO_SIN_GIT)


# El plan memoria-adaptadores admite la nueva proyeccion solo en estos puntos.
PROYECCION_OPCIONAL = {
    "skills/knowledge-services/backends/kwipu.py",
    "skills/knowledge-services/backends/README.md",
    "skills/knowledge-services/scripts/test_optional_projections.py",
    "skills/knowledge-services/scripts/test_backends_init.py",
    "skills/knowledge-services/references/kwipu.md",
    "tests/integration/kwipu-it.py",
}


def _nombra_retirados(ruta):
    try:
        with open(os.path.join(ROOT, ruta), "rb") as f:
            datos = f.read()
    except OSError:          # borrado en el arbol de trabajo pero aun en el indice
        return False
    patron = re.compile(r"graphiti|markdown[-_]export", re.I) if ruta in PROYECCION_OPCIONAL else PATRON
    return bool(patron.search(datos.decode("utf-8", "replace")))


def test_ningun_fichero_vivo_nombra_los_backends_retirados():
    vivos = [r for r in _ficheros_vivos() if not _en_lista_blanca(r)]
    assert len(vivos) > 100, "el recorrido no encontro el arbol del plugin"
    culpables = [r for r in vivos if _nombra_retirados(r)]
    assert culpables == [], "rutas vivas que aun nombran un backend retirado:\n" + "\n".join(culpables)


def test_la_lista_blanca_solo_tiene_ficheros_historicos_existentes():
    """Un FICHERO de la lista que ya no existe es una puerta abierta sin uso: se quita de la lista. Las carpetas no se
    exigen: `docs/knowledge/` es memoria local del proyecto y no viaja en un clon limpio ni en la CI."""
    for entrada in LISTA_BLANCA:
        if not entrada.endswith("/"):
            assert os.path.isfile(os.path.join(ROOT, entrada)), entrada


def test_el_patron_reconoce_las_tres_formas():
    for texto in ("Kwipu", "GRAPHITI", "markdown-export", "markdown_export"):
        assert PATRON.search(texto), texto
    assert not PATRON.search("markdown export de un backend propio")


# ---------------------------------------------------------------- T-41 fix1 (revision intento 1, gaps 1-3)

FIXTURE_HISTORICA = "agent-kits/shared/fixtures/task-brief-historical-t08.md"
LEDGER = os.path.join(ROOT, "tests", "fixtures", "ledger-copies", "plugin-audit-2", "tasks.md")  # copia fija


def _bloque_t41():
    try:
        with open(LEDGER, encoding="utf-8") as f:
            texto = f.read()
    except OSError:
        return None
    inicio = texto.find("### T-41 ")
    if inicio < 0:
        return None
    fin = texto.find("\n### ", inicio + 1)
    return texto[inicio:fin if fin > 0 else len(texto)]


def test_el_criterio_y_la_verificacion_de_la_retirada_admiten_la_fixture_historica():
    """Gap 1 (decision del usuario del 2026-12-03, «Enmendar el criterio 1»): la copia literal que exige el criterio 4
    es historia; el criterio 1 y el `git grep` de la Verificacion la exceptuan, igual que la `LISTA_BLANCA`."""
    import pytest
    bloque = _bloque_t41()
    if bloque is None:
        pytest.skip("T-41 archivada o ledger ausente (clon sin docs/roadmap)")
    assert FIXTURE_HISTORICA in LISTA_BLANCA
    criterio = next(l for l in bloque.splitlines() if l.startswith("- [") and "Ningún fichero vivo" in l)
    assert FIXTURE_HISTORICA in criterio and "enmendado por decisión del usuario del 2026-12-03" in criterio, criterio
    grep = next(l for l in bloque.splitlines() if "git grep -ilE" in l)
    assert "':!" + FIXTURE_HISTORICA + "'" in grep, grep


# Frases que describen un aviso «retirado» que el cargador ya no da (T-41 lo borro): ningun texto vivo las usa.
FRASES_RETIRADO = ("retirado desde la versión", "retired since version", "como «retirado»", "as «retirado»",
                   "**retirado**", "**retired**")
TEXTOS_DEL_AVISO = (("agent-kits/shared/doctor-reference.md", "aviso genérico de adaptador ausente"),
                    ("docs/en/reference/doctor.md", "generic missing-adapter message"),
                    ("docs/README.md", "aviso genérico de adaptador ausente"),
                    ("docs/en/README.md", "generic missing-adapter message"))


def test_los_textos_vivos_describen_el_aviso_generico_no_el_retirado():
    """Gap 2: `/doctor` lee `doctor-reference.md`; los README y la referencia EN dicen lo mismo. Un `type` sin adaptador
    da el aviso generico de adaptador ausente: ningun texto vivo (fuera de la historia) describe un aviso «retirado»."""
    for ruta, frase in TEXTOS_DEL_AVISO:
        with open(os.path.join(ROOT, ruta), encoding="utf-8") as f:
            assert frase in f.read(), ruta
    culpables = []
    for ruta in _ficheros_vivos(ROOT):
        if _en_lista_blanca(ruta) or not ruta.endswith(".md"):
            continue
        try:
            with open(os.path.join(ROOT, ruta), encoding="utf-8") as f:
                texto = f.read()
        except (OSError, UnicodeError):
            continue
        culpables += [f"{ruta}: {fr}" for fr in FRASES_RETIRADO if fr in texto]
    assert culpables == [], culpables


def _git(raiz, *args):
    subprocess.run(["git", "-C", str(raiz), *args], check=True, capture_output=True, timeout=60)


def test_el_recorrido_incluye_lo_versionado_de_claude_y_no_lo_local(tmp_path, monkeypatch):
    """Gap 3: `.claude/knowledge-services/taxonomy.json` esta versionado (nombraba los backends retirados): el test lo
    recorre. Lo local no versionado de `.claude/` (p. ej. `settings.json`) sigue fuera. Sin git, el recorrido de disco
    incluye esa configuracion versionada."""
    import pytest
    for rel in (".claude/knowledge-services/taxonomy.json", ".claude/settings.json", "a.md"):
        destino = tmp_path / rel
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text("{}\n", encoding="utf-8")
    try:
        _git(tmp_path, "init", "-q")
        _git(tmp_path, "add", "--", "a.md", ".claude/knowledge-services/taxonomy.json")
    except (OSError, subprocess.SubprocessError):
        pytest.skip("git no disponible")
    vivos = _ficheros_vivos(str(tmp_path))
    assert ".claude/knowledge-services/taxonomy.json" in vivos and "a.md" in vivos, vivos
    assert ".claude/settings.json" not in vivos, vivos

    def sin_git(*a, **k):
        raise OSError("sin git")
    monkeypatch.setattr(subprocess, "run", sin_git)
    vivos = _ficheros_vivos(str(tmp_path))
    assert ".claude/knowledge-services/taxonomy.json" in vivos and ".claude/settings.json" not in vivos, vivos
