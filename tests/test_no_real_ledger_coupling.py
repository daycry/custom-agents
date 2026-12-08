"""Guardia: ningún test lee el ledger, el plan ni el historial de una iniciativa real de `docs/roadmap/`.

auditoria-astra T-12. Un test que lee `docs/roadmap/<iniciativa>/tasks.md` (o su plan) se pone en rojo en
cuanto el plugin hace su trabajo: `roadmap-sync` cambia el `estado`, `ledger-archive` mueve las revisiones a
`execution-history.md` o el usuario archiva la carpeta. Los tests leen una copia literal fija
(`tests/fixtures/ledger-copies/`) o un fixture sintético.

Qué detecta (análisis estático; Python por AST, `.mjs` por literales de línea):
  · un literal que nombra una carpeta REAL de `docs/roadmap/` (clave = el slug), salvo dentro de una
    sentencia que construye la ruta en un temporal (`tmp_path`, `tempfile`…), donde el nombre es solo un
    nombre de carpeta del fixture;
  · un literal que es la raíz del roadmap (`roadmap`, `docs/roadmap`) anclado a la raíz del repo
    (`ROOT`, `HERE`, `KIT`, `parents[…]`, `__file__`) o pasado como ruta relativa suelta (`--root
    docs/roadmap` con `cwd` en el repo) (clave `*`: el test recorre el corpus vivo).
Los docstrings y los comentarios no cuentan: citar una iniciativa como origen de un caso es trazabilidad.

Lista blanca: cada entrada se justifica en su línea y se revisa; una entrada que ya no detecta nada falla
también, para que la lista no crezca sin control. Límite honesto: una ruta construida sin ningún literal
reconocible (p. ej. leída de una variable de entorno) no se ve.
"""
import ast
from pathlib import Path
import re

import pytest

ROOT = Path(__file__).resolve().parents[1]
ROADMAP = ROOT / "docs" / "roadmap"
PROPIO = "tests/test_no_real_ledger_coupling.py"   # su lista blanca nombra los slugs a propósito
SLUG_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-[a-z0-9][a-z0-9-]*$")
ANCLA_RAIZ = re.compile(r"\b(?:ROOT|REPO\w*|HERE|KIT)\b|parents\[|__file__")
ANCLA_TEMPORAL = re.compile(r"tmp|tempfile|mkdtemp", re.I)
RAIZ_ROADMAP = {"roadmap", "docs/roadmap", "./docs/roadmap", "docs/roadmap/"}

# (fichero, clave) → justificación. Categorías: «testing/» = evidencia o fixture que la propia iniciativa
# versiona en su carpeta `testing/` (no es su ledger ni su plan); «corpus» = recorre TODAS las carpetas
# vivas: renombrar o archivar una no lo rompe, porque no nombra ninguna; «doc» = el fichero es objeto
# vigilado de una puerta documental y se salta si no existe.
LISTA_BLANCA = {
    ("tests/test_code_context.py", "2026-10-06-workflow-integration"):
        "testing/: lee el fixture de código `testing/fixtures/code-context` de esa iniciativa, no su ledger",
    ("tests/test_native_python_compat.py", "2026-10-06-workflow-integration"):
        "testing/: mismo fixture de código `testing/fixtures/code-context`, no su ledger",
    ("tests/test_outbox_red_line_and_published_figures.py", "2026-11-09-plugin-audit-remediation"):
        "testing/: lee las cifras publicadas en `testing/` de la iniciativa, no su ledger",
    ("tests/test_token_efficiency_distribution.py", "2026-11-04-token-efficiency"):
        "testing/: la línea base `testing/scenario-before.json` de la medición de tokens",
    ("tests/test_token_estimates.py", "2026-11-04-token-efficiency"):
        "testing/: los ficheros de estimación de `testing/` que el script de auditoría regenera",
    ("tests/test_console_encoding.py", "2026-11-04-token-efficiency"):
        "testing/: arranca el script `testing/audit-token-estimates.py` para vigilar su salida UTF-8",
    ("tests/test_cifras_medidas.py", "2026-09-04-changelog-brief"):
        "doc: el ledger es uno de los documentos cuyas cifras vigila la puerta; `_recorrer` lo salta si falta",
    ("tests/test_console_encoding.py", "*"):
        "corpus: `build_dashboard.py --root docs/roadmap` sobre el roadmap vivo solo vigila la salida UTF-8",
    ("tests/test_dashboard_estado.py", "*"):
        "corpus: el estado de cada iniciativa viva se deriva igual en el panel; no nombra ninguna",
    ("tests/test_ledger_lint.py", "*"):
        "corpus: todo ledger vivo pasa el lint; una carpeta renombrada o archivada sigue en el recorrido",
    ("tests/test_ledger_single_parser.py", "*"):
        "corpus: el parser único lee todos los ledgers vivos igual que el completo",
    ("tests/test_review_jira_owner.py", "*"):
        "corpus: recorre los ledgers vivos para comprobar el dueño único de los comentarios de revisión",
    ("tests/test_roadmap_index.py", "*"):
        "corpus: el índice `docs/roadmap/README.md` enlaza las carpetas que existen, sean las que sean",
    ("tests/test_roadmap_la_prosa_y_el_panel_dicen_lo_que_hace_la_herramienta.py", "*"):
        "corpus: el contador ligero del panel coincide con el parser canónico en todos los ledgers vivos",
    ("agent-kits/shared/test_ledger_archive.py", "*"):
        "corpus: el archivado es idempotente sobre cada ledger vivo",
    ("agent-kits/shared/test_progress_report.py", "*"):
        "corpus: el informe de progreso lee todos los ledgers vivos sin desconocidos",
    ("agent-kits/shared/test_retro_gate.py", "*"):
        "corpus: cada `retro.md` vivo cumple el formato de la puerta de retro",
    ("skills/changelog-sync/scripts/test_changelog_sync.py", "*"):
        "corpus: la medición del changelog sobre el corpus vivo; se salta sin `docs/roadmap`",
}


def slugs_reales(raiz=ROADMAP):
    """Carpetas de iniciativa que existen hoy en el roadmap del repo."""
    if not raiz.is_dir():
        return frozenset()
    return frozenset(p.name for p in raiz.iterdir() if p.is_dir() and SLUG_RE.match(p.name))


def _docstrings(arbol):
    ids = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and nodo.body:
            primero = nodo.body[0]
            if isinstance(primero, ast.Expr) and isinstance(primero.value, ast.Constant) \
                    and isinstance(primero.value.value, str):
                ids.add(id(primero.value))
    return ids


def _padres(arbol):
    padres = {}
    for nodo in ast.walk(arbol):
        for hijo in ast.iter_child_nodes(nodo):
            padres[hijo] = nodo
    return padres


def _sentencia(nodo, padres):
    while nodo in padres and not isinstance(nodo, ast.stmt):
        nodo = padres[nodo]
    return nodo


def _expresion_de_ruta(nodo, padres):
    """La ruta completa que construye el literal: sube por `a / b` y por `join(…)`/`Path(…)`."""
    while True:
        padre = padres.get(nodo)
        if isinstance(padre, ast.BinOp) and isinstance(padre.op, ast.Div):
            nodo = padre
        elif isinstance(padre, ast.Call) and nodo in padre.args \
                and ast.unparse(padre.func).endswith(("join", "Path")):
            nodo = padre
        else:
            return nodo


def _raiz_viva(nodo, padres, fuente):
    """El literal `roadmap`/`docs/roadmap` apunta al roadmap del repo: anclado a su raíz, o como argumento
    `--root docs/roadmap` relativo al `cwd` del repo. Comparado, parametrizado o como trozo de otra cadena
    no es una lectura."""
    expresion = _expresion_de_ruta(nodo, padres)
    if expresion is not nodo:
        texto = ast.get_source_segment(fuente, expresion) or ""
        return bool(ANCLA_RAIZ.search(texto)) and "fixtures" not in texto
    padre = padres.get(nodo)
    hermanos = padre.elts if isinstance(padre, (ast.List, ast.Tuple)) else \
        padre.args if isinstance(padre, ast.Call) else []
    i = next((n for n, h in enumerate(hermanos) if h is nodo), 0)
    anterior = hermanos[i - 1] if i else None
    return nodo.value != "roadmap" and isinstance(anterior, ast.Constant) and anterior.value == "--root"


def acoplamientos_py(fuente, reales):
    """[(línea, clave)] de un fuente Python. `clave` = slug real o `*` (raíz del roadmap vivo)."""
    arbol = ast.parse(fuente)
    docs, padres, lineas = _docstrings(arbol), _padres(arbol), fuente.splitlines()
    hallados = []
    for nodo in ast.walk(arbol):
        if not (isinstance(nodo, ast.Constant) and isinstance(nodo.value, str)) or id(nodo) in docs:
            continue
        valor = nodo.value.replace("\\", "/")
        slugs = [slug for slug in reales if slug in valor]
        raiz = valor in RAIZ_ROADMAP
        if not (slugs or raiz):
            continue
        # La sentencia que contiene el literal; de una compuesta (`for`, `if`, `with`), solo su cabecera
        # hasta el literal, para que un temporal del cuerpo no tape una lectura real de la cabecera.
        stmt = _sentencia(nodo, padres)
        fin = nodo.end_lineno if hasattr(stmt, "body") else stmt.end_lineno
        sentencia = "\n".join(lineas[stmt.lineno - 1:fin])
        if ANCLA_TEMPORAL.search(sentencia):
            continue
        hallados.extend((nodo.lineno, slug) for slug in slugs)
        if raiz and _raiz_viva(nodo, padres, fuente):
            hallados.append((nodo.lineno, "*"))
    return sorted(set(hallados))


LITERAL_JS = re.compile(r"""(['"`])((?:\\.|(?!\1).)*)\1""")


def acoplamientos_js(fuente, reales):
    """[(línea, clave)] de un fuente `.mjs`: literales que nombran un slug real, fuera de comentarios."""
    hallados = []
    for n, linea in enumerate(fuente.splitlines(), 1):
        codigo = linea.split("//", 1)[0] if not linea.lstrip().startswith("*") else ""
        if ANCLA_TEMPORAL.search(codigo):
            continue
        for _q, valor in LITERAL_JS.findall(codigo):
            hallados.extend((n, slug) for slug in reales if slug in valor)
    return sorted(set(hallados))


def ficheros_de_test(raiz=ROOT):
    patrones = ("tests/**/*.py", "tests/**/*.mjs", "agent-kits/**/test_*.py", "skills/**/test_*.py",
                "agent-kits/**/*.test.mjs", "skills/**/*.test.mjs")
    vistos = set()
    for patron in patrones:
        for p in raiz.glob(patron):
            rel = p.relative_to(raiz).as_posix()
            if "/fixtures/" in rel or "__pycache__" in rel or rel in vistos or rel == PROPIO:
                continue
            vistos.add(rel)
            yield rel, p


def inventario(raiz=ROOT, reales=None):
    """{(fichero, clave): [líneas]} de todo test del repo que se acopla a una iniciativa real."""
    reales = slugs_reales(raiz / "docs" / "roadmap") if reales is None else reales
    salida = {}
    for rel, p in ficheros_de_test(raiz):
        fuente = p.read_text(encoding="utf-8")
        if "roadmap" not in fuente and not any(slug in fuente for slug in reales):
            continue
        hallados = acoplamientos_js(fuente, reales) if rel.endswith(".mjs") else acoplamientos_py(fuente, reales)
        for linea, clave in hallados:
            salida.setdefault((rel, clave), []).append(linea)
    return salida


def test_ningun_test_lee_una_iniciativa_real_fuera_de_la_lista_blanca():
    fuera = {k: v for k, v in inventario().items() if k not in LISTA_BLANCA}
    assert not fuera, ("tests acoplados a una iniciativa real de docs/roadmap/ (usa una copia literal en "
                       "tests/fixtures/ledger-copies/ o un fixture sintético; ver CONTRIBUTING.md): "
                       + "; ".join(f"{f}:{lineas} → {clave}" for (f, clave), lineas in sorted(fuera.items())))


def test_la_lista_blanca_no_guarda_entradas_muertas_y_todas_se_justifican():
    reales = slugs_reales()
    if not reales:
        pytest.skip("sin docs/roadmap/ en este árbol: no hay iniciativas reales que detectar")
    vivas = inventario(reales=reales)
    # Una entrada cuyo slug ya no existe (iniciativa renombrada o archivada) no detecta nada ni tapa nada:
    # no se exige borrarla aquí, para que archivar una carpeta no ponga esta guardia en rojo.
    muertas = sorted(k for k in LISTA_BLANCA if k not in vivas and (k[1] == "*" or k[1] in reales))
    assert not muertas, f"entradas de la lista blanca que ya no detectan nada (bórralas): {muertas}"
    assert all(j.split(":", 1)[0] in ("testing/", "corpus", "doc") and len(j) > 30 for j in LISTA_BLANCA.values())


SINTETICO = '''"""Docstring que cita docs/roadmap/2026-05-05-real/tasks.md: no cuenta."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "docs/roadmap/2026-05-05-real/tasks.md"            # 4: lee un ledger real
PLAN = ("docs", "roadmap", "2026-05-05-real", "improvement-plan.md")  # 5: el slug real a secas
def caso(tmp_path):
    destino = tmp_path / "docs" / "roadmap" / "2026-05-05-real"     # 7: nombre de carpeta en un temporal
    copia = ROOT / "tests/fixtures/ledger-copies/real/tasks.md"     # 8: copia literal fija
    otra = "docs/roadmap/2026-01-01-demo/tasks.md"                  # 9: slug sintético
    todo = sorted((ROOT / "docs/roadmap").glob("*/tasks.md"))       # 10: el corpus vivo
    propio = tmp_path / "docs/roadmap"                              # 11: roadmap de un temporal
    cli = ["--root", "docs/roadmap", "--json"]                      # 12: el roadmap vivo por cwd
    # comentario con docs/roadmap/2026-05-05-real/tasks.md          # 13: no cuenta
'''


def test_el_detector_distingue_lectura_real_copia_temporal_y_cita():
    assert acoplamientos_py(SINTETICO, {"2026-05-05-real"}) == [
        (4, "2026-05-05-real"), (5, "2026-05-05-real"), (10, "*"), (12, "*")]
    js = ("// cita docs/roadmap/2026-05-05-real/tasks.md\n"
          "cpSync(join(root, 'docs', 'roadmap', '2026-05-05-real', 'tasks.md'), path);\n"
          "const p = join(tmpdir(), '2026-05-05-real');\n")
    assert acoplamientos_js(js, {"2026-05-05-real"}) == [(2, "2026-05-05-real")]



# Revisión intento 1, gap 3: la exención por temporal mira SOLO la ruta que forma el literal (sin
# comentarios), no la línea: copiar el original real a un temporal sigue siendo leerlo.
REAL = {"2026-05-05-real"}
LECTURAS_PY = {
    "copy": 'shutil.copy(ROOT / "docs/roadmap/2026-05-05-real/tasks.md", tmp_path / "tasks.md")\n',
    "copytree": 'shutil.copytree(ROOT / "docs" / "roadmap" / "2026-05-05-real", tmp_path / "r")\n',
    "write_text": '(tmp / "x.md").write_text((ROOT / "docs/roadmap/2026-05-05-real/tasks.md").read_text())\n',
    "comentario": 'texto = (ROOT / "docs/roadmap/2026-05-05-real/tasks.md").read_text()  # tmp\n',
    "join": 'datos = open(os.path.join(ROOT, "docs", "roadmap", "2026-05-05-real", "tasks.md")).read()  # tmp_path\n',
}


@pytest.mark.parametrize("caso", sorted(LECTURAS_PY))
def test_copiar_o_leer_el_original_real_no_se_exime_por_un_temporal_en_la_linea(caso):
    assert (1, "2026-05-05-real") in acoplamientos_py(LECTURAS_PY[caso], REAL), LECTURAS_PY[caso]


TEMPORALES_PY = {
    "division": 'd = tmp_path / "docs" / "roadmap" / "2026-05-05-real"\n',
    "fstring": 'd = f"{tmp}/docs/roadmap/2026-05-05-real"\n',
    "join": 'd = os.path.join(tempfile.mkdtemp(), "docs", "roadmap", "2026-05-05-real")\n',
    "variable": 'proj = tmp_path / "p"\nd = proj / "docs/roadmap/2026-05-05-real"\n',
}


@pytest.mark.parametrize("caso", sorted(TEMPORALES_PY))
def test_una_ruta_construida_en_un_temporal_sigue_exenta(caso):
    assert acoplamientos_py(TEMPORALES_PY[caso], REAL) == [], TEMPORALES_PY[caso]


LECTURAS_JS = {
    "cpSync-slug": ("cpSync(join(root, 'docs', 'roadmap', '2026-05-05-real', 'tasks.md'), join(tmpdir(), 'x'));\n",
                    [(1, "*"), (1, "2026-05-05-real")]),
    "cpSync-variable": ("cpSync(join(root, 'docs', 'roadmap', slug, 'tasks.md'), join(tmpdir(), 'x'));\n",
                        [(1, "*")]),
    "readdirSync": ("const todas = readdirSync(join(root, 'docs', 'roadmap'));\n", [(1, "*")]),
    "relativa": ("const todas = readdirSync('docs/roadmap');\n", [(1, "*")]),
    "import-meta": ("const r = join(fileURLToPath(new URL('..', import.meta.url)), 'docs/roadmap');\n", [(1, "*")]),
    "comentario-tmp": ("const t = readFileSync(join(ROOT, 'docs/roadmap/2026-05-05-real/tasks.md')); // tmp\n",
                       [(1, "2026-05-05-real")]),
}


@pytest.mark.parametrize("caso", sorted(LECTURAS_JS))
def test_mjs_detecta_la_raiz_del_roadmap_y_no_exime_por_la_linea(caso):
    fuente, esperado = LECTURAS_JS[caso]
    assert acoplamientos_js(fuente, REAL) == esperado, fuente


TEMPORALES_JS = {
    "mkdtemp": ("const dir = mkdtempSync(join(tmpdir(), 'x'));\n"
                "mkdirSync(join(dir, 'docs', 'roadmap', '2026-05-05-real'), { recursive: true });\n"),
    "tmpdir": "const p = join(tmpdir(), 'docs', 'roadmap', '2026-05-05-real');\n",
    "comentario": "// readdirSync(join(root, 'docs', 'roadmap', '2026-05-05-real'))\n/* join(root, 'docs/roadmap') */\n",
    "url": "const u = 'https://x.test/docs/roadmap'; mkdirSync(join(dir, 'docs', 'roadmap'));\n",
}


@pytest.mark.parametrize("caso", sorted(TEMPORALES_JS))
def test_mjs_temporal_y_comentario_no_cuentan(caso):
    assert acoplamientos_js(TEMPORALES_JS[caso], REAL) == [], TEMPORALES_JS[caso]


def test_el_recorrido_incluye_los_tests_de_evals():
    """Gap 5: CI ejecuta `evals/test_evals.py`; la guardia también lo recorre."""
    assert "evals/test_evals.py" in {rel for rel, _p in ficheros_de_test()}
