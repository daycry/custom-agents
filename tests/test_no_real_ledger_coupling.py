"""Guardia: ningún test lee el ledger, el plan ni el historial de una iniciativa real de `docs/roadmap/`.

auditoria-astra T-12. Un test que lee `docs/roadmap/<iniciativa>/tasks.md` (o su plan) se pone en rojo en
cuanto el plugin hace su trabajo: `roadmap-sync` cambia el `estado`, `ledger-archive` mueve las revisiones a
`execution-history.md` o el usuario archiva la carpeta. Los tests leen una copia literal fija
(`tests/fixtures/ledger-copies/`) o un fixture sintético.

Qué detecta (análisis estático; Python por AST, `.mjs` por un léxico de cadenas y llamadas):
  · un literal que nombra una carpeta REAL de `docs/roadmap/` (clave = el slug), salvo si la RUTA que
    forma (`a / b`, `join(…)`, `Path(…)`, f-string) parte de un temporal (`tmp_path`, `tempfile`, `tmpdir()`
    o una variable que, en SU ámbito, solo se vincula desde uno; un parámetro no lo es salvo los fixtures
    `tmp_path`/`tmpdir`/`tmp_path_factory`): ahí el nombre es solo una carpeta del fixture. Que la
    línea nombre un temporal no exime: `shutil.copy(ROOT / "docs/roadmap/<slug>/…", tmp_path / …)` lee
    el original;
  · un literal que es la raíz del roadmap (`roadmap`, `docs/roadmap`) anclado a la raíz del repo
    (`ROOT`, `HERE`, `KIT`, `parents[…]`, `__file__`, o una variable o un parámetro al que llega una de
    ellas; en `.mjs`, `root`, `__dirname`, `import.meta`) o pasado como ruta relativa suelta
    (`--root docs/roadmap`, `readdirSync('docs/roadmap')` con `cwd` en el repo) (clave `*`: el test
    recorre el corpus vivo).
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
    ("tests/test_console_encoding.py", "2026-12-09-memoria-visible"):
        "testing/: verifica la salida UTF-8 de ab/pilot.py --help sin abrir sesiones ni leer el ledger",
    ("tests/test_console_encoding.py", "2026-11-04-token-efficiency"):
        "testing/: arranca el script `testing/audit-token-estimates.py` para vigilar su salida UTF-8",
    ("tests/test_cifras_medidas.py", "2026-09-04-changelog-brief"):
        "doc: el ledger es uno de los documentos cuyas cifras vigila la puerta; `_recorrer` lo salta si falta "
        "(las cifras `base_*` se miden sobre copias fijas del corpus base, no sobre docs/roadmap/)",
    ("tests/test_console_encoding.py", "*"):
        "corpus: `build_dashboard.py --root docs/roadmap` sobre el roadmap vivo solo vigila la salida UTF-8",
    ("tests/test_dashboard_estado.py", "*"):
        "corpus: el estado de cada iniciativa viva se deriva igual en el panel; no nombra ninguna",
    ("tests/test_ledger_lint_cli.py", "*"):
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
    ("agent-kits/shared/test_task_brief.py", "*"):
        "corpus: el brief cubre las tareas de todos los ledgers vivos, con y sin `design.md` (la raíz llega "
        "por `raiz = parents[2]`, que el detector ve desde el fix2)",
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


FIXTURES_TEMPORALES = frozenset({"tmp_path", "tmpdir", "tmp_path_factory"})
_COMPRENSIONES = (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)


class _Ambito:
    """Un ámbito de Python (módulo, función o lambda, clase o comprensión) y sus vinculaciones:
    nombre → [(clase, expresión)]. Clases: `valor` (`=`, anotada, `with … as`, `:=`), `elemento` (`for`,
    comprensión), `aumentada`, `parametro`, `nombre` (`import`, `def`, `class`: temporal si el nombre lo
    dice) y `nunca` (`except … as`, captura de `match`)."""

    def __init__(self, padre=None, tipo="modulo"):
        self.padre, self.tipo = padre, tipo
        self.vinculos, self.temporales, self.raices = {}, set(), set()
        self.globales, self.nolocales = set(), set()

    def vincular(self, nombre, clase, expresion=None):
        self.vinculos.setdefault(nombre, []).append((clase, expresion))

    def resolver(self, nombre):
        """El ámbito donde vive `nombre` visto desde aquí (reglas de Python: una clase no es visible desde
        las funciones que contiene), o None si no se vincula en el fichero."""
        if nombre in self.globales:
            raiz = self
            while raiz.padre:
                raiz = raiz.padre
            return raiz if nombre in raiz.vinculos else None
        ambito, propio = self, True
        while ambito:
            if (propio or ambito.tipo != "clase") and nombre in ambito.vinculos:
                return ambito
            ambito, propio = ambito.padre, False
        return None


class _TemporalesPy:
    """Qué rutas parten de un temporal, POR ÁMBITO (revisión intento 2, fila 1): un nombre es temporal en
    su ámbito solo si TODAS sus vinculaciones ahí vienen de un temporal. Un parámetro nunca lo es, salvo
    los fixtures de pytest `tmp_path`, `tmpdir` y `tmp_path_factory`; un nombre que el fichero no vincula
    (`tempfile`, `tmp_path` de un ámbito exterior inexistente) lo es si su nombre lo dice.

    Con el mismo recorrido sabe qué rutas parten de la RAÍZ del repo: un nombre que la nombra (`ROOT`,
    `__file__`) o una variable con ALGUNA vinculación anclada a ella; un parámetro, si alguna llamada del
    fichero le pasa una ruta anclada (`def _todos(repo)` llamado con `_todos(ROOT)`, no con `tmp_path`)."""

    def __init__(self, arbol):
        self.raiz = _Ambito()
        self.ambitos, self.ambito_de = [self.raiz], {}
        self.funciones, self.llamadas = {}, {}
        self._visitar(arbol, self.raiz)
        self._reubicar_declaraciones()
        self._punto_fijo()
        self._punto_fijo_raices()

    def es_raiz(self, expresion):
        """¿La expresión parte de la raíz del repo? Un atributo cuenta por su nombre (`self.ROOT`)."""
        for n in ast.walk(expresion):
            if isinstance(n, ast.Attribute) and ANCLA_RAIZ.search(n.attr):
                return True
            if isinstance(n, ast.Name):
                ambito = self.ambito_de.get(id(n), self.raiz).resolver(n.id)
                if ANCLA_RAIZ.search(n.id) or ambito is not None and n.id in ambito.raices:
                    return True
        return False

    def _punto_fijo_raices(self):
        cambio = True
        while cambio:
            cambio = False
            for ambito in self.ambitos:
                for nombre, fuentes in ambito.vinculos.items():
                    if nombre not in ambito.raices and any(self._fuente_raiz(ambito, nombre, c, e) for c, e in fuentes):
                        ambito.raices.add(nombre)
                        cambio = True

    def _fuente_raiz(self, ambito, nombre, clase, expresion):
        if clase == "parametro":
            return any(self.es_raiz(argumento) for argumento in self._argumentos(ambito, nombre))
        return clase not in ("nombre", "nunca") and self.es_raiz(expresion)

    def _argumentos(self, interior, parametro):
        """Lo que las llamadas del fichero pasan a `parametro` de la función cuyo cuerpo es `interior`:
        por posición o por nombre; un método llamado como `x.metodo(…)` no cuenta su `self`."""
        if id(interior) not in self.funciones:
            return                                   # una lambda: sin nombre al que llamar
        nombre, argumentos = self.funciones[id(interior)]
        posicionales = [a.arg for a in (*argumentos.posonlyargs, *argumentos.args)]
        for llamada in self.llamadas.get(nombre, ()):
            desfase = 1 if isinstance(llamada.func, ast.Attribute) and interior.padre.tipo == "clase" else 0
            i = posicionales.index(parametro) - desfase if parametro in posicionales else -1
            if 0 <= i < len(llamada.args) and not any(isinstance(a, ast.Starred) for a in llamada.args[:i + 1]):
                yield llamada.args[i]
            yield from (k.value for k in llamada.keywords if k.arg == parametro)

    # ---- consulta
    def es_temporal(self, expresion):
        """¿La expresión parte de un temporal? Un atributo (`tempfile.mkdtemp`, `self.tmp`) cuenta por su
        nombre; una variable, por sus vinculaciones en el ámbito donde se resuelve."""
        for n in ast.walk(expresion):
            if isinstance(n, ast.Attribute) and ANCLA_TEMPORAL.search(n.attr):
                return True
            if isinstance(n, ast.Name) and self._nombre_temporal(n):
                return True
        return False

    def _nombre_temporal(self, nodo):
        ambito = self.ambito_de.get(id(nodo), self.raiz).resolver(nodo.id)
        return bool(ANCLA_TEMPORAL.search(nodo.id)) if ambito is None else nodo.id in ambito.temporales

    # ---- punto fijo (mínimo: una cadena `proj = tmp_path / "p"; d = proj / "x"` se resuelve sin ciclos)
    def _punto_fijo(self):
        cambio = True
        while cambio:
            cambio = False
            for ambito in self.ambitos:
                for nombre, fuentes in ambito.vinculos.items():
                    if nombre not in ambito.temporales and self._todas_temporales(nombre, fuentes):
                        ambito.temporales.add(nombre)
                        cambio = True

    def _todas_temporales(self, nombre, fuentes):
        votos = [v for v in (self._fuente_temporal(nombre, c, e) for c, e in fuentes) if v is not None]
        return bool(votos) and all(votos)

    def _fuente_temporal(self, nombre, clase, expresion):
        """True/False por vinculación; None = neutra (`d /= "q"` conserva lo que ya era `d`)."""
        if clase == "parametro":
            return nombre in FIXTURES_TEMPORALES
        if clase == "nombre":
            return bool(ANCLA_TEMPORAL.search(nombre))
        if clase == "nunca":
            return False
        if clase == "aumentada":
            sin_variables = not any(isinstance(n, ast.Name) for n in ast.walk(expresion))
            return None if sin_variables else self.es_temporal(expresion)
        if clase == "elemento" and isinstance(expresion, (ast.Tuple, ast.List, ast.Set)):
            elementos = [e.value if isinstance(e, ast.Starred) else e for e in expresion.elts]
            return bool(elementos) and all(self._valor_temporal(e) for e in elementos)
        return self._valor_temporal(expresion)

    def _valor_temporal(self, expresion):
        """Un valor alternativo (`a if c else b`, `a or b`) es temporal solo si lo son todas sus ramas."""
        if isinstance(expresion, ast.IfExp):
            return self._valor_temporal(expresion.body) and self._valor_temporal(expresion.orelse)
        if isinstance(expresion, ast.BoolOp):
            return all(self._valor_temporal(v) for v in expresion.values)
        return self.es_temporal(expresion)

    # ---- recorrido
    def _nuevo(self, padre, tipo):
        ambito = _Ambito(padre, tipo)
        self.ambitos.append(ambito)
        return ambito

    def _vincular(self, objetivo, valor, ambito, clase):
        if isinstance(objetivo, ast.Name):
            ambito.vincular(objetivo.id, clase, valor)
        elif isinstance(objetivo, ast.Starred):
            self._vincular(objetivo.value, valor, ambito, clase)
        elif isinstance(objetivo, (ast.Tuple, ast.List)):
            emparejable = clase == "valor" and isinstance(valor, (ast.Tuple, ast.List)) \
                and len(valor.elts) == len(objetivo.elts) \
                and not any(isinstance(e, ast.Starred) for e in valor.elts + objetivo.elts)
            for i, elemento in enumerate(objetivo.elts):
                self._vincular(elemento, valor.elts[i] if emparejable else valor, ambito, clase)

    def _visitar(self, nodo, ambito):
        if isinstance(nodo, ast.Call):
            llamado = nodo.func.attr if isinstance(nodo.func, ast.Attribute) else getattr(nodo.func, "id", None)
            self.llamadas.setdefault(llamado, []).append(nodo)
        if isinstance(nodo, ast.Name):
            self.ambito_de[id(nodo)] = ambito
            return
        if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            return self._funcion(nodo, ambito)
        if isinstance(nodo, ast.ClassDef):
            return self._clase(nodo, ambito)
        if isinstance(nodo, _COMPRENSIONES):
            return self._comprension(nodo, ambito)
        self._vinculaciones(nodo, ambito)
        for hijo in ast.iter_child_nodes(nodo):
            self._visitar(hijo, ambito)

    def _vinculaciones(self, nodo, ambito):
        """Las vinculaciones que hace una sentencia o expresión sin abrir ámbito nuevo."""
        if isinstance(nodo, ast.Assign):
            for objetivo in nodo.targets:
                self._vincular(objetivo, nodo.value, ambito, "valor")
        elif isinstance(nodo, ast.AnnAssign) and nodo.value is not None:
            self._vincular(nodo.target, nodo.value, ambito, "valor")
        elif isinstance(nodo, ast.AugAssign):
            self._vincular(nodo.target, nodo.value, ambito, "aumentada")
        elif isinstance(nodo, ast.NamedExpr):
            destino = ambito
            while destino.tipo == "comprension":   # `:=` en una comprensión vincula en el ámbito que la contiene
                destino = destino.padre
            self._vincular(nodo.target, nodo.value, destino, "valor")
        elif isinstance(nodo, (ast.For, ast.AsyncFor)):
            self._vincular(nodo.target, nodo.iter, ambito, "elemento")
        elif isinstance(nodo, (ast.With, ast.AsyncWith)):
            for item in nodo.items:
                if item.optional_vars is not None:
                    self._vincular(item.optional_vars, item.context_expr, ambito, "valor")
        elif isinstance(nodo, ast.ExceptHandler) and nodo.name:
            ambito.vincular(nodo.name, "nunca")
        elif isinstance(nodo, (ast.Import, ast.ImportFrom)):
            for alias in nodo.names:
                if alias.name != "*":
                    ambito.vincular((alias.asname or alias.name).split(".")[0], "nombre")
        elif isinstance(nodo, ast.Global):
            ambito.globales.update(nodo.names)
        elif isinstance(nodo, ast.Nonlocal):
            ambito.nolocales.update(nodo.names)
        elif isinstance(nodo, (ast.MatchAs, ast.MatchStar)) and nodo.name:
            ambito.vincular(nodo.name, "nunca")
        elif isinstance(nodo, ast.MatchMapping) and nodo.rest:
            ambito.vincular(nodo.rest, "nunca")

    def _funcion(self, nodo, ambito):
        """Decoradores, valores por defecto y anotaciones se evalúan fuera; parámetros y cuerpo, dentro."""
        argumentos = nodo.args
        fuera = list(argumentos.defaults) + [d for d in argumentos.kw_defaults if d is not None]
        parametros = [a for a in (*argumentos.posonlyargs, *argumentos.args, *argumentos.kwonlyargs,
                                  argumentos.vararg, argumentos.kwarg) if a is not None]
        fuera += [a.annotation for a in parametros if a.annotation is not None]
        if not isinstance(nodo, ast.Lambda):
            ambito.vincular(nodo.name, "nombre")
            fuera += nodo.decorator_list + ([nodo.returns] if nodo.returns else [])
        for expresion in fuera:
            self._visitar(expresion, ambito)
        interior = self._nuevo(ambito, "funcion")
        if not isinstance(nodo, ast.Lambda):
            self.funciones[id(interior)] = (nodo.name, argumentos)
        for parametro in parametros:
            interior.vincular(parametro.arg, "parametro")
        for sentencia in (nodo.body if isinstance(nodo.body, list) else [nodo.body]):
            self._visitar(sentencia, interior)

    def _clase(self, nodo, ambito):
        ambito.vincular(nodo.name, "nombre")
        for expresion in (*nodo.decorator_list, *nodo.bases, *nodo.keywords):
            self._visitar(expresion, ambito)
        interior = self._nuevo(ambito, "clase")
        for sentencia in nodo.body:
            self._visitar(sentencia, interior)

    def _comprension(self, nodo, ambito):
        """El primer iterable se evalúa fuera; destinos, filtros y el resto, en el ámbito de la comprensión."""
        self._visitar(nodo.generators[0].iter, ambito)
        interior = self._nuevo(ambito, "comprension")
        for i, generador in enumerate(nodo.generators):
            if i:
                self._visitar(generador.iter, interior)
            self._vincular(generador.target, generador.iter, interior, "elemento")
            for parte in (generador.target, *generador.ifs):
                self._visitar(parte, interior)
        for parte in ((nodo.key, nodo.value) if isinstance(nodo, ast.DictComp) else (nodo.elt,)):
            self._visitar(parte, interior)

    def _reubicar_declaraciones(self):
        """`global x`/`nonlocal x`: las vinculaciones de `x` en esa función son del ámbito al que apunta."""
        for ambito in self.ambitos:
            for nombre in (ambito.globales | ambito.nolocales) & ambito.vinculos.keys():
                fuentes = ambito.vinculos.pop(nombre)
                destino = self.raiz if nombre in ambito.globales else ambito.padre
                while nombre in ambito.nolocales and destino.padre and (
                        destino.tipo == "clase" or nombre not in destino.vinculos):
                    destino = destino.padre
                destino.vinculos.setdefault(nombre, []).extend(fuentes)


def _raiz_viva(nodo, expresion, padres, rutas):
    """El literal `roadmap`/`docs/roadmap` apunta al roadmap del repo: anclado a su raíz, o como argumento
    `--root docs/roadmap` relativo al `cwd` del repo. Comparado, parametrizado o como trozo de otra cadena
    no es una lectura."""
    if expresion is not nodo:
        texto = ast.unparse(expresion)
        anclada = rutas.es_raiz(expresion) or "parents[" in texto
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
    docs, padres, temporales = _docstrings(arbol), _padres(arbol), _TemporalesPy(arbol)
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
        if temporales.es_temporal(expresion):
            continue
        hallados.extend((nodo.lineno, slug) for slug in slugs)
        if raiz and _raiz_viva(nodo, expresion, padres, temporales):
            hallados.append((nodo.lineno, "*"))
    return sorted(set(hallados))


# ------------------------------------------------------------------ `.mjs` (léxico, sin parser)
LITERAL_JS = re.compile(r"""(['"`])((?:\\.|(?!\1).)*)\1""")
ANCLA_RAIZ_JS = re.compile(r"\b(?:ROOT|REPO\w*|repo\w*|root|HERE|KIT|__dirname)\b|import\.meta|process\.cwd")
FUNCIONES_RUTA_JS = ("join", "resolve")
LECTURAS_JS = ("readdirSync", "readFileSync", "existsSync", "statSync", "cpSync", "opendirSync", "globSync",
               "readdir", "readFile", "opendir", "glob")
IDENTIFICADOR_JS = re.compile(r"[A-Za-z_$][\w$]*")
PALABRAS_JS = frozenset({"if", "for", "while", "switch", "catch", "function", "return", "typeof", "await",
                         "new", "do", "else", "try", "with", "yield", "delete", "void", "in", "of", "async",
                         "const", "let", "var", "class", "instanceof"})
DECLARACION_JS = re.compile(r"\b(?:const|let|var)\s+(?:([A-Za-z_$][\w$]*)|([{\[]))")
ASIGNACION_JS = re.compile(r"(?<![\w$.])([A-Za-z_$][\w$]*)\s*(\+=|\|\|=|\?\?=|&&=|=(?![=>]))")
PARAMETROS_JS = re.compile(r"(?<![\w$.])(function\b\s*\*?\s*[\w$]*|catch|[A-Za-z_$][\w$]*)\s*\(")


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


def _enmascarar_codigo_js(codigo):
    """El código (ya sin comentarios) con el contenido de cada cadena en blanco y los saltos intactos: mismas
    posiciones, sin los paréntesis, llaves ni identificadores de dentro de las cadenas."""
    out, cadena, i, n = list(codigo), None, 0, len(codigo)
    while i < n:
        c = codigo[i]
        if not cadena:
            cadena = c if c in "'\"`" else None
        elif c == cadena or c == "\n" and cadena != "`":
            cadena = None
        elif c != "\n":
            out[i] = " "
            if c == "\\" and i + 1 < n and codigo[i + 1] != "\n":
                out[i + 1] = " "
                i += 1
        i += 1
    return "".join(out)


def _pareja(texto, i, paso=1):
    """Índice del cierre que empareja la apertura `texto[i]` (`paso=-1`: la apertura de un cierre); el
    borde del texto si no empareja."""
    abre, cierra = ("([{", ")]}") if paso == 1 else (")]}", "([{")
    nivel, j = 0, i
    while 0 <= j < len(texto):
        if texto[j] in abre:
            nivel += 1
        elif texto[j] in cierra:
            nivel -= 1
            if not nivel:
                return j
        j += paso
    return j


def _fin_expresion(texto, i):
    """Fin de la expresión que empieza en `i`: `;` o `,` al nivel 0, un cierre que baja del nivel 0 o un
    salto de línea al nivel 0 cuando ya hubo contenido."""
    nivel, contenido = 0, False
    for j in range(i, len(texto)):
        c = texto[j]
        if c in "([{":
            nivel += 1
        elif c in ")]}":
            if not nivel:
                return j
            nivel -= 1
        elif not nivel and (c in ";," or c == "\n" and contenido):
            return j
        contenido = contenido or not c.isspace()
    return len(texto)


def _partes(texto, inicio, fin, separador):
    """[(inicio, fin)] de los trozos de `texto[inicio:fin]` separados por `separador` al nivel 0."""
    partes, nivel, desde = [], 0, inicio
    for j in range(inicio, fin):
        c = texto[j]
        nivel += (c in "([{") - (c in ")]}")
        if not nivel and texto.startswith(separador, j):
            if separador == "?" and (texto[j + 1:j + 2] in ("?", ".") or texto[j - 1:j] == "?"):
                continue                                   # `??` y `?.` no son el ternario
            partes.append((desde, j))
            desde = j + len(separador)
    return partes + [(desde, fin)]


class _AmbitoJs:
    def __init__(self, inicio, fin):
        self.inicio, self.fin = inicio, fin
        self.vinculos, self.temporales = {}, set()


class _TemporalesJs:
    """El criterio de `_TemporalesPy` sobre un `.mjs`, léxico y POR ÁMBITO (revisión intento 2, fila 1): el
    módulo, cada bloque `{…}`, cada `for` (cabecera y cuerpo) y el cuerpo sin llaves de una flecha. Un
    nombre es temporal en su ámbito solo si TODAS sus vinculaciones ahí (`const/let/var`, `=`, `+=`,
    `for … of`) vienen de un temporal; un parámetro (`function`, flecha, método), un `catch (e)` o un
    `for … in` nunca lo es. Un nombre que el fichero no vincula (`tmpdir`, `mkdtempSync`) lo es si su
    nombre lo dice. Límites: `var` se trata como de bloque y una declaración con varios declaradores solo
    ve el primero."""

    def __init__(self, codigo):
        self.texto = texto = _enmascarar_codigo_js(codigo)
        self.ambitos, self.bloque, self.excluidos, self.declarados = [_AmbitoJs(0, len(texto) + 1)], {}, [], set()
        self.por_nombre = {}
        pila = []
        for i, c in enumerate(texto):
            if c == "{":
                pila.append(i)
            elif c == "}" and pila:
                self._ambito(pila.pop(), i + 1)
        for inicio in pila:
            self._ambito(inicio, len(texto))
        self._parametros()
        self._bucles()
        self._declaraciones()
        self._asignaciones()
        self._punto_fijo()

    # ---- consulta
    def es_temporal(self, inicio, fin):
        """¿El tramo `[inicio, fin)` del código parte de un temporal? Una propiedad (`os.tmpdir`) cuenta
        por su nombre; una variable, por sus vinculaciones en el ámbito donde se resuelve."""
        for m in IDENTIFICADOR_JS.finditer(self.texto, inicio, fin):
            nombre = m.group()
            if nombre in PALABRAS_JS:
                continue
            if m.start() and self.texto[m.start() - 1] == ".":
                if ANCLA_TEMPORAL.search(nombre):
                    return True
                continue
            ambito = self._resolver(nombre, m.start())
            if ANCLA_TEMPORAL.search(nombre) if ambito is None else nombre in ambito.temporales:
                return True
        return False

    def _resolver(self, nombre, posicion):
        candidatos = [a for a in self.por_nombre.get(nombre, ()) if a.inicio <= posicion < a.fin]
        return min(candidatos, key=lambda a: a.fin - a.inicio, default=None)

    def _vincular(self, ambito, nombre, vinculo):
        if nombre not in ambito.vinculos:
            self.por_nombre.setdefault(nombre, []).append(ambito)
        ambito.vinculos.setdefault(nombre, []).append(vinculo)

    def _interior(self, posicion):
        return min((a for a in self.ambitos if a.inicio <= posicion < a.fin), key=lambda a: a.fin - a.inicio)

    def _valor_temporal(self, inicio, fin):
        """Un valor alternativo (`a || b`, `a ?? b`, `c ? a : b`) es temporal solo si lo son sus ramas."""
        for separador in ("||", "??"):
            ramas = _partes(self.texto, inicio, fin, separador)
            if len(ramas) > 1:
                return all(self._valor_temporal(a, b) for a, b in ramas)
        condicion = _partes(self.texto, inicio, fin, "?")
        if len(condicion) > 1:
            ramas = _partes(self.texto, condicion[1][0], fin, ":")
            if len(ramas) > 1:
                return all(self._valor_temporal(a, b) for a, b in ramas)
        return self.es_temporal(inicio, fin)

    def _fuente_temporal(self, clase, inicio, fin):
        """True/False por vinculación; None = neutra (`dir += '/x'` conserva lo que ya era `dir`)."""
        if clase in ("parametro", "nunca"):
            return False
        if clase == "aumentada" and not IDENTIFICADOR_JS.search(self.texto, inicio, fin):
            return None
        tramo = self.texto[inicio:fin]
        if clase == "elemento" and tramo.strip().startswith("[") and tramo.strip().endswith("]"):
            abre = inicio + tramo.index("[")
            elementos = [(a, b) for a, b in _partes(self.texto, abre + 1, _pareja(self.texto, abre), ",")
                         if self.texto[a:b].strip()]
            return bool(elementos) and all(self._valor_temporal(a, b) for a, b in elementos)
        return self._valor_temporal(inicio, fin)

    def _punto_fijo(self):
        cambio = True
        while cambio:
            cambio = False
            for ambito in self.ambitos:
                for nombre, fuentes in ambito.vinculos.items():
                    if nombre in ambito.temporales:
                        continue
                    votos = [v for v in (self._fuente_temporal(*f) for f in fuentes) if v is not None]
                    if votos and all(votos):
                        ambito.temporales.add(nombre)
                        cambio = True

    # ---- vinculaciones
    def _ambito(self, inicio, fin):
        ambito = _AmbitoJs(inicio, fin)
        self.ambitos.append(ambito)
        if self.texto[inicio:inicio + 1] == "{":
            self.bloque[inicio] = ambito
        return ambito

    def _siguiente(self, posicion):
        while posicion < len(self.texto) and self.texto[posicion].isspace():
            posicion += 1
        return posicion

    def _cuerpo(self, posicion):
        """El ámbito del cuerpo que empieza en `posicion`: su bloque `{…}` o, sin llaves, la expresión."""
        posicion = self._siguiente(posicion)
        return self.bloque.get(posicion) or self._ambito(posicion, _fin_expresion(self.texto, posicion))

    def _vincular_parametros(self, apertura, cierre, ambito, clase):
        """Los nombres que vincula `(…)`: sin valores por defecto ni claves de un patrón `{clave: nombre}`."""
        self.excluidos.append((apertura, cierre))
        for a, b in _partes(self.texto, apertura + 1, cierre, ","):
            patron_fin = _partes(self.texto, a, b, "=")[0][1]
            for m in IDENTIFICADOR_JS.finditer(self.texto, a, patron_fin):
                if self.texto[m.end():patron_fin].lstrip()[:1] != ":" and m.group() not in PALABRAS_JS:
                    self._vincular(ambito, m.group(), (clase, 0, 0))

    def _parametros(self):
        """`function f(…) {`, un método `nombre(…) {`, `catch (e) {` y las flechas `(…) =>`/`x =>`."""
        texto = self.texto
        for m in PARAMETROS_JS.finditer(texto):
            if m.group(1) in PALABRAS_JS and m.group(1) != "catch":
                continue
            apertura = m.end() - 1
            cierre = _pareja(texto, apertura)
            cuerpo = self.bloque.get(self._siguiente(cierre + 1))
            if cuerpo is not None:
                self._vincular_parametros(apertura, cierre, cuerpo, "nunca" if m.group(1) == "catch" else "parametro")
        for m in re.finditer(r"=>", texto):
            antes = m.start() - 1
            while antes >= 0 and texto[antes].isspace():
                antes -= 1
            cuerpo = self._cuerpo(m.end())
            if antes >= 0 and texto[antes] == ")":
                self._vincular_parametros(_pareja(texto, antes, -1), antes, cuerpo, "parametro")
            else:
                desde = antes
                while desde >= 0 and (texto[desde].isalnum() or texto[desde] in "_$"):
                    desde -= 1
                nombre = texto[desde + 1:antes + 1]
                if IDENTIFICADOR_JS.fullmatch(nombre) and nombre not in PALABRAS_JS:
                    self._vincular(cuerpo, nombre, ("parametro", 0, 0))

    def _bucles(self):
        """`for (const x of e) …`: `x` vive en la cabecera y el cuerpo del `for`, vinculada a los elementos
        de `e`; con `in` recorre claves (nunca temporal)."""
        texto = self.texto
        for m in re.finditer(r"(?<![\w$.])for\s*(?:await\s*)?\(", texto):
            apertura = m.end() - 1
            cierre = _pareja(texto, apertura)
            ambito = self._ambito(m.start(), self._cuerpo(cierre + 1).fin)
            cabecera = re.compile(r"\(\s*(?:(?:const|let|var)\s+)?([A-Za-z_$][\w$]*)\s+(of|in)\b").match(
                texto, apertura, cierre)
            if cabecera:
                self._vincular(ambito, cabecera.group(1),
                              ("elemento" if cabecera.group(2) == "of" else "nunca", cabecera.end(), cierre))
                self.declarados.add(cabecera.start(1))

    def _declaraciones(self):
        """`const/let/var nombre = valor` (o un patrón `{a, b}`/`[a, b]`) en su bloque más interior."""
        texto = self.texto
        for m in DECLARACION_JS.finditer(texto):
            if m.group(1):
                nombres, fin_patron = [(m.group(1), m.start(1))], m.end(1)
            else:
                fin_patron = _pareja(texto, m.start(2)) + 1
                nombres = [(i.group(), i.start()) for i in IDENTIFICADOR_JS.finditer(texto, m.start(2), fin_patron)
                           if texto[i.end():fin_patron].lstrip()[:1] != ":"]
                self.excluidos.append((m.start(2), fin_patron))     # sus `a = 1` son valores por defecto
            igual = re.compile(r"\s*=(?![=>])").match(texto, fin_patron)
            if not igual:
                continue                       # `for (const x of …)` lo vincula `_bucles`
            fin = _fin_expresion(texto, igual.end())
            ambito = self._interior(m.start())
            for nombre, posicion in nombres:
                self.declarados.add(posicion)
                self._vincular(ambito, nombre, ("valor", igual.end(), fin))

    def _asignaciones(self):
        """`nombre = valor` y `nombre += valor` fuera de una declaración o de una lista de parámetros: se
        suman a las vinculaciones del ámbito donde `nombre` se resuelve (el módulo si no se declara)."""
        texto = self.texto
        for m in ASIGNACION_JS.finditer(texto):
            if m.start(1) in self.declarados or m.group(1) in PALABRAS_JS \
                    or any(a < m.start() < c for a, c in self.excluidos):
                continue
            ambito = self._resolver(m.group(1), m.start()) or self.ambitos[0]
            self._vincular(ambito, m.group(1),
                          ("valor" if m.group(2) == "=" else "aumentada", m.end(), _fin_expresion(texto, m.end())))


def acoplamientos_js(fuente, reales):
    """[(línea, clave)] de un fuente `.mjs`, fuera de comentarios: literales que nombran un slug real y la
    raíz del roadmap del repo (`join(root, 'docs', 'roadmap')`, `readdirSync('docs/roadmap')`).

    Como en Python, la exención por temporal mira la ruta que forma el literal (las llamadas `join(…)` o
    `resolve(…)` que lo envuelven), no la línea: `cpSync(join(root, …, '<slug>'), join(tmpdir(), …))` lee
    el original. Una variable que solo se declara desde un temporal (`const dir = mkdtempSync(…)`) es
    temporal en su ámbito (`_TemporalesJs`). Límite: una ruta partida en varias líneas solo se ve en la
    línea del literal."""
    codigo = _sin_comentarios_js(fuente)
    temporales = _TemporalesJs(codigo)
    hallados, desplazamiento = [], 0
    for n, linea in enumerate(codigo.split("\n"), 1):
        inicio_linea, desplazamiento = desplazamiento, desplazamiento + len(linea) + 1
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
            if temporales.es_temporal(inicio_linea + ini, inicio_linea + fin):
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
