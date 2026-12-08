"""Guardia: ningún test lee el ledger, el plan ni el historial de una iniciativa real de `docs/roadmap/`.

auditoria-astra T-12. Un test que lee `docs/roadmap/<iniciativa>/tasks.md` (o su plan) se pone en rojo en
cuanto el plugin hace su trabajo: `roadmap-sync` cambia el `estado`, `ledger-archive` mueve las revisiones a
`execution-history.md` o el usuario archiva la carpeta. Los tests leen una copia literal fija
(`tests/fixtures/ledger-copies/`) o un fixture sintético.

Qué detecta (análisis estático; Python por AST, `.mjs` por un léxico de cadenas y llamadas):
  · un literal que nombra una carpeta REAL de `docs/roadmap/` (clave = el slug), salvo si la RUTA que
    forma (`a / b`, `join(…)`, `Path(…)`, f-string) parte de un temporal (`tmp_path`, `tempfile`, `tmpdir()`
    o una variable que solo se asigna desde uno): ahí el nombre es solo una carpeta del fixture. Que la
    línea nombre un temporal no exime: `shutil.copy(ROOT / "docs/roadmap/<slug>/…", tmp_path / …)` lee
    el original;
  · un literal que es la raíz del roadmap (`roadmap`, `docs/roadmap`) anclado a la raíz del repo
    (`ROOT`, `HERE`, `KIT`, `parents[…]`, `__file__`; en `.mjs`, `root`, `__dirname`, `import.meta`) o
    pasado como ruta relativa suelta (`--root docs/roadmap`, `readdirSync('docs/roadmap')` con `cwd` en
    el repo) (clave `*`: el test recorre el corpus vivo).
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
# versiona en su carpeta `testing/` (no es su ledger ni su plan; esa evidencia viaja con la carpeta, así
# que renombrar o archivar la iniciativa pone el test en rojo: se mueve la ruta junto con la carpeta, o se
# copia la evidencia a `tests/fixtures/`); «corpus» = recorre TODAS las carpetas
# vivas sin nombrar ninguna: renombrar o archivar una no lo rompe, salvo que el test vigile justo la
# coherencia del roadmap con sus carpetas (el índice): entonces el rojo ES el defecto y la entrada lo
# dice; «doc» = el fichero es objeto vigilado de una puerta documental y se salta si no existe.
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
        "doc: el ledger es uno de los documentos cuyas cifras vigila la puerta; `_recorrer` lo salta si falta "
        "(las cifras `base_*` se miden sobre copias fijas del corpus base, no sobre docs/roadmap/)",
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
        "corpus: el índice `docs/roadmap/README.md` enlaza las carpetas que existen, sean las que sean; "
        "renombrar o archivar una sin actualizar el índice lo pone en rojo a propósito (enlace roto = defecto)",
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


def _expresion_de_ruta(nodo, padres):
    """La ruta completa que construye el literal: sube por `a / b`, por `join(…)`/`Path(…)` y por las
    f-strings. Lo que se haga después con ella (`copy`, `read_text`, `copytree`…) ya no es la ruta."""
    while True:
        padre = padres.get(nodo)
        if isinstance(padre, ast.BinOp) and isinstance(padre.op, ast.Div):
            nodo = padre
        elif isinstance(padre, ast.Call) and nodo in padre.args \
                and ast.unparse(padre.func).endswith(("join", "Path")):
            nodo = padre
        elif isinstance(padre, (ast.JoinedStr, ast.FormattedValue)):
            nodo = padre
        else:
            return nodo


def _nombres(expresion):
    """Los identificadores de la expresión (variables, atributos y llamadas), sin cadenas ni comentarios:
    un `tmp` dentro de una ruta o detrás de un `#` no convierte la ruta en temporal."""
    return [n.id if isinstance(n, ast.Name) else n.attr
            for n in ast.walk(expresion) if isinstance(n, (ast.Name, ast.Attribute))]


def _es_temporal(expresion, temporales):
    """¿La ruta parte de un temporal? Por el nombre (`tmp_path`, `tempfile.mkdtemp()`) o por una variable
    temporal; un atributo (`os.path`) no es esa variable aunque se llame igual."""
    return any(ANCLA_TEMPORAL.search(n) for n in _nombres(expresion)) or any(
        isinstance(n, ast.Name) and n.id in temporales for n in ast.walk(expresion))


def _variables_temporales(arbol):
    """Variables que SOLO se asignan desde un temporal (`proj = tmp_path / "p"`): la ruta construida
    sobre ellas también lo es. Una que en algún sitio se asigna desde otra cosa no cuenta."""
    asignaciones = {}
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Assign) and len(nodo.targets) == 1 and isinstance(nodo.targets[0], ast.Name):
            asignaciones.setdefault(nodo.targets[0].id, []).append(nodo.value)
    temporales = set()
    for _vuelta in range(4):          # cadenas cortas: `proj = tmp_path / "p"; d = proj / "x"`
        nuevas = {nombre for nombre, valores in asignaciones.items()
                  if all(_es_temporal(v, temporales) for v in valores)}
        if nuevas <= temporales:
            break
        temporales |= nuevas
    return temporales


def _raiz_viva(nodo, expresion, padres):
    """El literal `roadmap`/`docs/roadmap` apunta al roadmap del repo: anclado a su raíz, o como argumento
    `--root docs/roadmap` relativo al `cwd` del repo. Comparado, parametrizado o como trozo de otra cadena
    no es una lectura."""
    if expresion is not nodo:
        texto = ast.unparse(expresion)
        anclada = any(ANCLA_RAIZ.search(n) for n in _nombres(expresion)) or "parents[" in texto
        return anclada and "fixtures" not in texto
    padre = padres.get(nodo)
    hermanos = padre.elts if isinstance(padre, (ast.List, ast.Tuple)) else \
        padre.args if isinstance(padre, ast.Call) else []
    i = next((n for n, h in enumerate(hermanos) if h is nodo), 0)
    anterior = hermanos[i - 1] if i else None
    return nodo.value != "roadmap" and isinstance(anterior, ast.Constant) and anterior.value == "--root"


def acoplamientos_py(fuente, reales):
    """[(línea, clave)] de un fuente Python. `clave` = slug real o `*` (raíz del roadmap vivo).

    La exención por temporal se decide sobre la RUTA que forma el literal, no sobre la línea (revisión,
    intento 1, gap 3): en `shutil.copy(ROOT / "docs/roadmap/<slug>/tasks.md", tmp_path / …)` la ruta del
    literal es la del repo aunque la línea nombre un temporal, y un `# tmp` detrás no cuenta."""
    arbol = ast.parse(fuente)
    docs, padres, temporales = _docstrings(arbol), _padres(arbol), _variables_temporales(arbol)
    hallados = []
    for nodo in ast.walk(arbol):
        if not (isinstance(nodo, ast.Constant) and isinstance(nodo.value, str)) or id(nodo) in docs:
            continue
        valor = nodo.value.replace("\\", "/")
        slugs = [slug for slug in reales if slug in valor]
        raiz = valor in RAIZ_ROADMAP
        if not (slugs or raiz):
            continue
        expresion = _expresion_de_ruta(nodo, padres)
        if _es_temporal(expresion, temporales):
            continue
        hallados.extend((nodo.lineno, slug) for slug in slugs)
        if raiz and _raiz_viva(nodo, expresion, padres):
            hallados.append((nodo.lineno, "*"))
    return sorted(set(hallados))


# ------------------------------------------------------------------ `.mjs` (léxico, sin parser)
LITERAL_JS = re.compile(r"""(['"`])((?:\\.|(?!\1).)*)\1""")
ANCLA_RAIZ_JS = re.compile(r"\b(?:ROOT|REPO\w*|repo\w*|root|HERE|KIT|__dirname)\b|import\.meta|process\.cwd")
FUNCIONES_RUTA_JS = ("join", "resolve")
LECTURAS_JS = ("readdirSync", "readFileSync", "existsSync", "statSync", "cpSync", "opendirSync", "globSync",
               "readdir", "readFile", "opendir", "glob")
DECLARACION_JS = re.compile(r"\b(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*([^;\n]*)")
IDENTIFICADOR_JS = re.compile(r"[A-Za-z_$][\w$]*")


def _sin_comentarios_js(fuente):
    """El fuente con los comentarios `//` y `/* */` en blanco (mismas líneas y columnas). Las cadenas se
    conservan; una `'` o `"` no cruza de línea. Límite: un literal de regex con comillas despista."""
    out, i, n, cadena = [], 0, len(fuente), None
    while i < n:
        c = fuente[i]
        if cadena:
            out.append(c)
            if c == "\\" and i + 1 < n:
                out.append(fuente[i + 1])
                i += 2
                continue
            if c == cadena or (c == "\n" and cadena != "`"):
                cadena = None
        elif c in "'\"`":
            cadena = c
            out.append(c)
        elif fuente.startswith("//", i) or fuente.startswith("/*", i):
            cierre = "\n" if fuente[i + 1] == "/" else "*/"
            fin = fuente.find(cierre, i + 2)
            fin = n if fin < 0 else fin + (0 if cierre == "\n" else 2)
            out.append("".join(ch if ch == "\n" else " " for ch in fuente[i:fin]))
            i = fin
            continue
        else:
            out.append(c)
        i += 1
    return "".join(out)


def _enmascarar_js(linea):
    """La línea con el contenido de cada cadena sustituido por `_`: sus paréntesis e identificadores no
    cuentan."""
    return LITERAL_JS.sub(lambda m: m.group(1) + "_" * (len(m.group(0)) - 2) + m.group(1), linea)


def _llamada_que_contiene(enmascarada, inicio, fin):
    """(nombre, inicio, fin) de la llamada cuyos argumentos contienen `[inicio, fin)` en la misma línea, o
    None. `fin` de la llamada incluye su `)`."""
    nivel = 0
    for i in range(inicio - 1, -1, -1):
        c = enmascarada[i]
        if c == ")":
            nivel += 1
        elif c == "(" and nivel:
            nivel -= 1
        elif c == "(":
            nombre = re.search(r"([\w$.]*)\s*$", enmascarada[:i]).group(1)
            nivel, j = 0, fin
            while j < len(enmascarada) and (enmascarada[j] != ")" or nivel):
                nivel += {"(": 1, ")": -1}.get(enmascarada[j], 0)
                j += 1
            return nombre, i - len(nombre), min(j + 1, len(enmascarada))
    return None


def _funcion(llamada):
    return llamada[0].rsplit(".", 1)[-1] if llamada else ""


def acoplamientos_js(fuente, reales):
    """[(línea, clave)] de un fuente `.mjs`, fuera de comentarios: literales que nombran un slug real y la
    raíz del roadmap del repo (`join(root, 'docs', 'roadmap')`, `readdirSync('docs/roadmap')`).

    Como en Python, la exención por temporal mira la ruta que forma el literal (las llamadas `join(…)` o
    `resolve(…)` que lo envuelven), no la línea: `cpSync(join(root, …, '<slug>'), join(tmpdir(), …))` lee
    el original. Una variable que solo se declara desde un temporal (`const dir = mkdtempSync(…)`) es
    temporal. Límite: una ruta partida en varias líneas solo se ve en la línea del literal."""
    codigo = _sin_comentarios_js(fuente)
    declaraciones = {}
    for nombre, valor in DECLARACION_JS.findall(codigo):
        declaraciones.setdefault(nombre, []).append(_enmascarar_js(valor))
    temporales = {nombre for nombre, valores in declaraciones.items()
                  if all(any(ANCLA_TEMPORAL.search(t) for t in IDENTIFICADOR_JS.findall(v)) for v in valores)}

    def es_temporal(ruta):
        return any(ANCLA_TEMPORAL.search(t) or t in temporales for t in IDENTIFICADOR_JS.findall(ruta))

    hallados = []
    for n, linea in enumerate(codigo.splitlines(), 1):
        enmascarada = _enmascarar_js(linea)
        for m in LITERAL_JS.finditer(linea):
            valor = m.group(2).replace("\\\\", "/")
            slugs = [slug for slug in reales if slug in valor]
            raiz = valor in RAIZ_ROADMAP
            if not (slugs or raiz):
                continue
            ini, fin = m.start(), m.end()
            llamada = _llamada_que_contiene(enmascarada, ini, fin)
            while _funcion(llamada) in FUNCIONES_RUTA_JS:
                ini, fin = llamada[1], llamada[2]
                llamada = _llamada_que_contiene(enmascarada, ini, fin)
            ruta = enmascarada[ini:fin]
            if es_temporal(ruta):
                continue
            hallados.extend((n, slug) for slug in slugs)
            if not raiz or valor == "roadmap" and not re.search(r"""(['"`])docs\1\s*,\s*$""", linea[:m.start()]):
                continue
            if (ini, fin) != (m.start(), m.end()):
                # dentro de `join(…)`/`resolve(…)`: cuenta si está anclada a la raíz del repo
                if ANCLA_RAIZ_JS.search(ruta) and "fixtures" not in linea[ini:fin]:
                    hallados.append((n, "*"))
            elif valor != "roadmap" and (_funcion(llamada) in LECTURAS_JS
                                         or re.search(r"""(['"`])--root\1\s*,\s*$""", linea[:m.start()])):
                hallados.append((n, "*"))     # ruta relativa al `cwd` del repo
    return sorted(set(hallados))


def ficheros_de_test(raiz=ROOT):
    patrones = ("tests/**/*.py", "tests/**/*.mjs", "agent-kits/**/test_*.py", "skills/**/test_*.py",
                "evals/**/test_*.py", "agent-kits/**/*.test.mjs", "skills/**/*.test.mjs", "evals/**/*.test.mjs")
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
    assert acoplamientos_js(js, {"2026-05-05-real"}) == [(2, "*"), (2, "2026-05-05-real")]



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



# Revisión intento 2, fila 1: la exención por variable temporal se decide POR ÁMBITO (módulo, cada función
# o lambda, cada clase). Un nombre es temporal en un ámbito solo si TODAS sus vinculaciones ahí (`=`,
# anotada, aumentada, `for`, `with … as`, `except … as`, `:=`, `import`, parámetros) vienen de un temporal;
# un parámetro nunca lo es, salvo los fixtures `tmp_path`, `tmpdir` y `tmp_path_factory`.
COLISIONES_PY = {
    "parametro": ('def test_a(tmp_path):\n    root = tmp_path / "r"\n'
                  'def _leer(root):\n    return (root / "docs/roadmap/2026-05-05-real/tasks.md").read_text()\n'
                  'def test_b():\n    assert _leer(ROOT)\n', [(4, "2026-05-05-real")]),
    "for": ('def test_a(tmp_path):\n    d = tmp_path / "x"\n'
            'def test_b():\n    for d in (ROOT,):\n'
            '        t = (d / "docs/roadmap/2026-05-05-real/tasks.md").read_text()\n', [(5, "2026-05-05-real")]),
    "with": ('def test_a(tmp_path):\n    base = tmp_path / "x"\n'
             'def test_b():\n    with ctx() as base:\n'
             '        t = (base / "docs" / "roadmap" / "2026-05-05-real" / "tasks.md").read_text()\n',
             [(5, "2026-05-05-real")]),
    "raiz-parametro": ('def test_a(tmp_path):\n    repo = tmp_path / "r"\n'
                       'def _todos(repo):\n    return sorted((repo / "docs/roadmap").glob("*/tasks.md"))\n'
                       'def test_b():\n    _todos(ROOT)\n', [(4, "*")]),
    "anotada": ('d = tmp_path / "x"\nd: Path = ROOT\n(d / "docs/roadmap/2026-05-05-real/tasks.md").read_text()\n',
                [(3, "2026-05-05-real")]),
    "aumentada": ('d = tmp_path / "x"\nd += ROOT\n(d / "docs/roadmap/2026-05-05-real/tasks.md").read_text()\n',
                  [(3, "2026-05-05-real")]),
    "except": ('d = tmp_path / "x"\ntry:\n    pass\nexcept Exception as d:\n    pass\n'
               '(d / "docs/roadmap/2026-05-05-real/tasks.md").read_text()\n', [(6, "2026-05-05-real")]),
    "walrus": ('d = tmp_path / "x"\nif (d := ROOT):\n    (d / "docs/roadmap/2026-05-05-real/tasks.md").read_text()\n',
               [(3, "2026-05-05-real")]),
    "import": ('d = tmp_path / "x"\nfrom conf import d\n(d / "docs/roadmap/2026-05-05-real/tasks.md").read_text()\n',
               [(3, "2026-05-05-real")]),
    "lambda": ('d = tmp_path / "x"\nleer = lambda d: (d / "docs/roadmap/2026-05-05-real/tasks.md").read_text()\n',
               [(2, "2026-05-05-real")]),
    "clase": ('class T:\n    d = tmp_path / "x"\n    def leer(self, d):\n'
              '        return (d / "docs/roadmap/2026-05-05-real/tasks.md").read_text()\n', [(4, "2026-05-05-real")]),
    "comprension": ('d = tmp_path / "x"\ntextos = [(d / "docs/roadmap/2026-05-05-real/tasks.md").read_text() '
                    'for d in (ROOT,)]\n', [(2, "2026-05-05-real")]),
}


@pytest.mark.parametrize("caso", sorted(COLISIONES_PY))
def test_un_temporal_de_otro_ambito_o_un_parametro_no_exime_la_lectura_real(caso):
    fuente, esperado = COLISIONES_PY[caso]
    assert acoplamientos_py(fuente, REAL) == esperado, fuente


TEMPORALES_POR_AMBITO_PY = {
    "fixture": 'def test_a(tmp_path):\n    (tmp_path / "docs/roadmap/2026-05-05-real").mkdir(parents=True)\n',
    "fixture-factory": ('def test_a(tmp_path_factory):\n    d = tmp_path_factory.mktemp("x")\n'
                        '    (d / "docs/roadmap/2026-05-05-real").mkdir(parents=True)\n'),
    "with-tempfile": ('with tempfile.TemporaryDirectory() as d:\n'
                      '    (Path(d) / "docs/roadmap/2026-05-05-real").mkdir(parents=True)\n'),
    "cierre": ('def test_a(tmp_path):\n    proj = tmp_path / "p"\n    def crear():\n'
               '        (proj / "docs/roadmap/2026-05-05-real").mkdir(parents=True)\n    crear()\n'),
    "for-temporal": ('def test_a(tmp_path):\n    for d in (tmp_path / "a", tmp_path / "b"):\n'
                     '        (d / "docs/roadmap/2026-05-05-real").mkdir(parents=True)\n'),
    "aumentada-constante": ('def test_a(tmp_path):\n    d = tmp_path / "p"\n    d /= "q"\n'
                            '    (d / "docs/roadmap/2026-05-05-real").mkdir(parents=True)\n'),
    "otro-ambito-real": ('def test_a():\n    d = ROOT\ndef test_b(tmp_path):\n    d = tmp_path / "p"\n'
                         '    (d / "docs/roadmap/2026-05-05-real").mkdir(parents=True)\n'),
}


@pytest.mark.parametrize("caso", sorted(TEMPORALES_POR_AMBITO_PY))
def test_un_temporal_de_su_propio_ambito_sigue_eximiendo(caso):
    assert acoplamientos_py(TEMPORALES_POR_AMBITO_PY[caso], REAL) == [], TEMPORALES_POR_AMBITO_PY[caso]


COLISIONES_JS = {
    "parametro": ("test('a', () => { const dir = mkdtempSync(join(tmpdir(), 'x')); });\n"
                  "function leer(dir) { return readFileSync(join(dir, 'docs', 'roadmap', '2026-05-05-real', "
                  "'tasks.md'), 'utf8'); }\nleer(root);\n", [(2, "2026-05-05-real")]),
    "flecha": ("const dir = mkdtempSync(join(tmpdir(), 'x'));\n"
               "const leer = (dir) => readFileSync(join(dir, 'docs', 'roadmap', '2026-05-05-real', 'tasks.md'));\n",
               [(2, "2026-05-05-real")]),
    "otro-bloque": ("test('a', () => { const dir = mkdtempSync(join(tmpdir(), 'x')); });\n"
                    "test('b', () => { const dir = root;\n"
                    "  readFileSync(join(dir, 'docs', 'roadmap', '2026-05-05-real', 'tasks.md')); });\n",
                    [(3, "2026-05-05-real")]),
    "reasignada": ("let dir = mkdtempSync(join(tmpdir(), 'x'));\ndir = root;\n"
                   "readFileSync(join(dir, 'docs', 'roadmap', '2026-05-05-real', 'tasks.md'));\n",
                   [(3, "2026-05-05-real")]),
    "for-of": ("const dir = mkdtempSync(join(tmpdir(), 'x'));\nfor (const dir of [root]) {\n"
               "  readFileSync(join(dir, 'docs', 'roadmap', '2026-05-05-real', 'tasks.md'));\n}\n",
               [(3, "2026-05-05-real")]),
}


@pytest.mark.parametrize("caso", sorted(COLISIONES_JS))
def test_mjs_un_parametro_o_un_temporal_de_otro_bloque_no_exime(caso):
    fuente, esperado = COLISIONES_JS[caso]
    assert acoplamientos_js(fuente, REAL) == esperado, fuente


TEMPORALES_POR_AMBITO_JS = {
    "cierre": ("const dir = mkdtempSync(join(tmpdir(), 'x'));\n"
               "test('a', () => { mkdirSync(join(dir, 'docs', 'roadmap', '2026-05-05-real')); });\n"),
    "mismo-bloque": ("test('a', () => {\n  const dir = mkdtempSync(join(tmpdir(), 'x'));\n"
                     "  mkdirSync(join(dir, 'docs', 'roadmap', '2026-05-05-real'));\n});\n"),
    "for-of-temporal": ("for (const dir of [mkdtempSync(join(tmpdir(), 'x'))]) {\n"
                        "  mkdirSync(join(dir, 'docs', 'roadmap', '2026-05-05-real'));\n}\n"),
}


@pytest.mark.parametrize("caso", sorted(TEMPORALES_POR_AMBITO_JS))
def test_mjs_un_temporal_de_su_bloque_o_de_uno_exterior_sigue_eximiendo(caso):
    assert acoplamientos_js(TEMPORALES_POR_AMBITO_JS[caso], REAL) == [], TEMPORALES_POR_AMBITO_JS[caso]
