#!/usr/bin/env python3
"""
review-lens-select.py — decide de forma DETERMINISTA si la Lente C (seguridad) y/o la Lente D
(rendimiento) de la skill `adversarial-review` aplican a un diff.

(Iniciativa adversarial-review: la revisión de dos lentes A+B se lanza siempre; C y D solo si el
diff toca algo sensible/costoso — así no se gastan revisores de más en cambios de prosa o de
scripts inocuos. La decisión va en script con tests, no en el juicio del orquestador. Iniciativa
superiority T-04: añade la Lente D con el mismo contrato y el mismo script.)

Qué hace:
  1. Ficheros cambiados = `git diff --name-only <base>` (base…working tree: comiteado + sin
     comitear) ∪ untracked (`git status --porcelain`), o los `--files` dados (sin git).
     base: `--base <ref>`; si no, el merge-base más reciente con `main`/`master`, mirando la copia
     local y la remota ya descargada (`base_rama_principal`, sin red); si la rama actual ES la
     principal → HEAD (solo cambios sin comitear); si no hay base clara → aviso y HEAD.
  2. Heurística por RUTA (case-insensitive), con los stems ANCLADOS al inicio de un token de la
     ruta (`(?<![a-z0-9])`: `authz.py`, `session-context.sh`, `jwt_utils.py` sí; `oracle.py`,
     `myacl.py` no) y, en los stems que son también prefijo de palabras inocuas, con LÍMITE final
     (`(?![a-z])`: `tokens.py`/`token_store.py` sí, `tokenizer.py` no; `helm/` sí, `helmet.py` no;
     `acl.py` sí, `aclimate.py` no; `auth(?!or)`: `auth_middleware.py` sí, `author.md` no). Lista
     exacta = RUTA_RE (abajo): auth|login|session(s)|token(s)|oauth|jwt|password|passwd|secret(s)|
     crypt|permission(s)|acl|rbac|cors|csrf|upload|payment|billing|docker|nginx|k8s|helm; y como
     casos aparte `.env*`, `Dockerfile*` y `.github/workflows/`. La ruta NO se evalúa para prosa
     (.md/.txt/.rst) ni para `docs/**` (`docs/author.md`, `docs/roadmap/…-token-diet/` no son
     superficie de ataque); `tests/**` sí se evalúa por ruta. `.claude/dev.json` →
     "revision": {"excluir": ["hooks/**", …]} excluye globs (`**` = cero o más directorios, `*` =
     un nivel; traductor de `confluence-scope.py`) SOLO de la heurística de ruta: un fichero
     excluido sigue escaneándose por CONTENIDO (una línea con ejecución dinámica añadida en `hooks/x.sh` dispara).
  3. Heurística por CONTENIDO sobre las líneas AÑADIDAS del diff (las borradas no cuentan; los
     untracked cuentan enteros): ejecución dinámica de código (eval/exec), shell vía subprocess con
     shell activado, os.system/popen, inyección en el DOM (React incluido), deserialización
     insegura (pickle, yaml.load sin Loader), SQL concatenado o en f-string, secretos (API keys,
     claves privadas PEM), cabeceras de autorización y de cookies, directiva de acción de servidor
     (React/Next.js: toda función que marca es un endpoint público). La lista exacta es CONTENIDO
     (abajo). No se escanea el contenido de prosa (.md/.txt/.rst), de tests ni de fixtures
     (contienen payloads a propósito); la ruta sí se evalúa siempre. Binarios (NUL en la cabecera
     o «Binary files differ») se saltan.
  4. Config: `.claude/dev.json` → "revision": {"lenteSeguridad": "auto" | "siempre" | "nunca",
     "excluir": ["glob", …]} (default auto y sin exclusiones; fichero ausente/corrupto/valor
     desconocido → auto + aviso en stderr; `excluir` que no sea lista de cadenas → se ignora + aviso).
  5. **Lente D (rendimiento, superiority T-04):** mismo `--base`/`--files`/`excluir`, decisión
     independiente. Por RUTA (stems anclados): repository|repo|dao|query|sql|migration|cache|
     queue|worker|batch|export|import|report|loop|scheduler — lista exacta RUTA_RE_D (abajo); misma
     exclusión de prosa/`docs/**` y mismo `revision.excluir` (comparte glob, no el resto de la
     config). Por CONTENIDO de las líneas añadidas: dos familias. (a) **Independientes de contexto**
     (bastan en cualquier línea): una llamada `sleep` bloqueante, `readFileSync` síncrono, la doble
     conversión `JSON.parse`/`JSON.stringify` para clonar un objeto. (b) **Dependientes de un bucle
     previo** (`for`/`foreach` de una sola línea, mirado en las siguientes líneas AÑADIDAS del mismo
     fichero — ventana corta, heurística de proximidad, no un parser real): una llamada de consulta
     dentro (`.query`/`.all()`/`->get()`/`->first()`/`SELECT` → N+1), `await` dentro del bucle,
     compilar una expresión regular dentro del bucle, concatenar cadenas con `+=` dentro del bucle, o
     un segundo bucle dentro del primero que a su vez contiene una llamada (bucle anidado con
     llamada). Config: `.claude/dev.json` → "revision": {"lenteRendimiento": "auto|siempre|nunca"}
     (mismo vocabulario y mismo default `auto` que `lenteSeguridad`; valor desconocido → auto +
     aviso). Contrato exacto: constantes `RUTA_RE_D`/`CONTENIDO_D_INDEPENDIENTE`/`PATRONES_TRAS_BUCLE_D`
     de este fichero, con sus tests.

Uso:
  review-lens-select.py [--base <ref>] [--files f1 f2 …] [--json] [--root <dir>]
Salida: `lente_c`/`lente_d`: true|false + motivos de cada una (tipo ruta|contenido|config, fichero,
patrón, línea).
Exit: 0 SIEMPRE (nunca bloquea la revisión; ante error evaluando el diff —`--base` inválido, `.git`
roto o ilegible— aviso en stderr y, en modo `auto`, ambas `true`: falla cerrado. Fuera de git de
verdad y sin `--files` no hay diff: ambas `false` con aviso).
"""
import argparse
import codecs
import importlib.util
import io
import json
import os
import re
import subprocess
import sys

# Consola Windows (cp1252) o tuberías: reconfigurar ANTES de leer o imprimir nada (GOT-005).
for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001 — sin reconfigure, ya leído o None (capsys, pythonw)

# Los programas externos se buscan solo en las carpetas absolutas del PATH.
vars(os).setdefault("_entorno_del_usuario", {
    k: os.environ.get(k) for k in ("PATH", "NoDefaultCurrentDirectoryInExePath")})
os.environ.update(NoDefaultCurrentDirectoryInExePath="1", PATH=os.pathsep.join(d for d in (
    e.strip('"') if os.name == "nt" else e for e in os.environ.get("PATH", os.defpath).split(os.pathsep))
    if os.path.isabs(d)) or os.sep)

HERE = os.path.dirname(os.path.abspath(__file__))
MAIN_BRANCHES = ("main", "master")
MODOS = ("auto", "siempre", "nunca")

# Stems anclados al inicio de token; los marcados con (?![a-z]) llevan además límite final porque son
# prefijo de palabras inocuas (tokenizer, helmet, aclimate…). Los demás siguen amplios a propósito
# (`sessions`, `oauth2`, `jwt_utils`, `passwd`, `secrets`, `cryptography`, `uploads`, `docker-compose`).
RUTA_RE = re.compile(
    r"(?<![a-z0-9])(auth(?!or)|login|sessions?|tokens?(?![a-z])|oauth|jwt|password|passwd|secrets?|crypt|"
    r"permissions?|acl(?![a-z])|rbac(?![a-z])|cors(?![a-z])|csrf|upload|payment|billing|docker|nginx|"
    r"k8s|helm(?![a-z]))"
    r"|(^|/)\.env(?=[^/]*$)|(^|/)Dockerfile(?=[^/]*$)|(^|/)\.github/workflows/",
    re.IGNORECASE)

# Lente D (rendimiento, superiority T-04): stems anclados al inicio de token, sin límite final (no
# son prefijo de palabras inocuas habituales en este repo). `dao`/`sql` cortos pero anclados evitan
# falsos positivos tipo `oracle.py`/`nginx-sql-proxy.py` (el stem no empieza donde no hay separador).
RUTA_RE_D = re.compile(
    r"(?<![a-z0-9])(repository|repo|dao|query|sql|migrations?|cache|queue|worker|batch|export|"
    r"import|report|loop|scheduler)",
    re.IGNORECASE)


def _load_glob_to_regex():
    """Reutiliza el traductor glob→regex de confluence-scope.py (`**/` = cero o más directorios, `*` =
    un nivel), fuente única de esa semántica en el repo (scope-check.py hace lo mismo); si la skill
    no está instalada, copia local equivalente."""
    cand = os.path.join(HERE, "..", "..", "confluence-publish", "scripts", "confluence-scope.py")
    if os.path.isfile(cand):
        try:
            spec = importlib.util.spec_from_file_location("confluence_scope", cand)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod.glob_to_regex
        except Exception:  # noqa: BLE001 — degradación al traductor local
            pass

    # --8<-- glob_to_regex (respaldo local) — REPLICADO LITERAL en agent-kits/shared/scope-check.py y
    # skills/adversarial-review/scripts/review-lens-select.py; el canónico de la semántica es
    # skills/confluence-publish/scripts/confluence-scope.py (otra forma: no comparable byte a byte).
    # DECLARADO en agent-kits/shared/copias.json (ADR-016); tests/test_copias_declaradas.py compara
    # estas dos copias byte a byte: no lo edites en una sola.
    def local(pattern):
        pattern = pattern.replace("\\", "/")
        out, i, n = [], 0, len(pattern)
        while i < n:
            if pattern[i:i + 3] == "**/":
                out.append("(?:.*/)?"); i += 3
            elif pattern[i:i + 2] == "**":
                out.append(".*"); i += 2
            elif pattern[i] == "*":
                out.append("[^/]*"); i += 1
            elif pattern[i] == "?":
                out.append("[^/]"); i += 1
            else:
                out.append(re.escape(pattern[i])); i += 1
        return re.compile("^" + "".join(out) + "$")
    # --8<-- fin glob_to_regex (respaldo local)
    return local


GLOB_TO_REGEX = _load_glob_to_regex()
DOCS_RE = re.compile(r"(^|/)docs/", re.IGNORECASE)

# (etiqueta, regex). Etiquetas y regex escritas para que ESTE fichero no se dispare a sí mismo
# (`[.]`, `[ ]`, etiquetas en kebab-case): un cambio en este script no debe forzar la Lente C.
CONTENIDO = [
    ("eval", re.compile(r"\beval\s*\(")),
    ("exec", re.compile(r"\bexec\s*\(")),
    ("subprocess-shell", re.compile(r"subprocess\b.*shell\s*=\s*True")),
    ("os-system", re.compile(r"\bos[.](system|popen)\s*\(")),
    ("inner-html", re.compile(r"\binner[H]TML\b")),
    ("dangerously-set-inner-html", re.compile(r"dangerouslySet[I]nnerHTML")),
    ("pickle-loads", re.compile(r"\bpickle[.]loads?\s*\(")),
    ("yaml-load", re.compile(r"\byaml[.]load\s*\(")),
    ("sql-concat", re.compile(r"SELECT\b.*\s[+]\s")),
    ("sql-fstring", re.compile(r"""f['"]\s*SELECT\b""")),
    ("api-key", re.compile(r"\bAPI[_]?KEY\b")),
    ("private-key", re.compile(r"PRIVATE[ ]KEY")),
    ("begin-rsa", re.compile(r"BEGIN[ ]RSA")),
    ("authorization-header", re.compile(r"Authorization[:]")),
    ("set-cookie", re.compile(r"Set[-]Cookie")),
    # Directiva de acción de servidor (React/Next.js): cada función exportada es un endpoint
    # público invocable desde el cliente; autenticar y autorizar va DENTRO de la función.
    ("server-action", re.compile(r"""['"]use[ ]server['"]""")),
]

# ---- Lente D (rendimiento, superiority T-04) --------------------------------------------------
# Mismo cuidado de auto-inmunidad que CONTENIDO: ninguna etiqueta/regex de aquí abajo debe casar
# consigo misma NI con ninguna línea de este bloque de constantes (van todas ANTES de cualquier
# bucle real del script, así que un `for` añadido más abajo nunca las tiene delante en su ventana).

# Apertura de un bucle de una sola línea: `for x in y:` de Python, o la forma con paréntesis de
# otros lenguajes — for/foreach clásicos, sin mostrar aquí el símbolo exacto para que este propio
# comentario no case con la regex que describe. Heurística de PROXIMIDAD sobre líneas añadidas, no
# un parser del lenguaje — por diseño puede tener falsos positivos que `revision.excluir` o el
# rebate con evidencia (§4 de adversarial-review) resuelven.
LOOP_D_RE = re.compile(r"^\s*for\s+\S.*:\s*$|\bforeach\s*\(|\bfor\s*\(")

# Independientes de contexto: basta con que aparezcan en cualquier línea añadida.
CONTENIDO_D_INDEPENDIENTE = [
    ("sleep-bloqueante", re.compile(r"\bsleep\s*\(")),
    ("read-file-sync", re.compile(r"\breadFileSync\s*\(")),
    ("json-doble-vuelta", re.compile(r"JSON[.]parse\s*\(\s*JSON[.]stringify\s*\(")),
]

# Dependientes de un LOOP_D_RE previo: solo cuentan dentro de VENTANA_D líneas añadidas siguientes
# (mismo fichero). `n-plus-one` cubre `.query(`/`.all()`/`->get()`/`->first()`/`SELECT` a la vez.
PATRONES_TRAS_BUCLE_D = [
    ("n-plus-one", re.compile(r"[.]query\s*\(|[.]all\s*\(\s*\)|->get\s*\(\s*\)|->first\s*\(\s*\)|\bSELECT\b")),
    ("await-en-bucle", re.compile(r"\bawait\b")),
    ("regex-en-bucle", re.compile(r"\bre[.]compile\s*\(")),
    ("concat-en-bucle", re.compile(r"[+]=\s*['\"]")),
]
VENTANA_D = 6   # líneas añadidas siguientes (del mismo fichero) que cuentan como "dentro del bucle"

PROSA_EXT = (".md", ".markdown", ".txt", ".rst")
TEST_RE = re.compile(r"(^|/)(tests?|__tests__|spec|fixtures?)/|(^|/)test_[^/]*$|_test\.[^/]+$|\.(test|spec)\.[^/]+$",
                     re.IGNORECASE)


def avisar(msg):
    print(f"review-lens-select: {msg}", file=sys.stderr)


# ------------------------------------------------------------------ config ----

def _leer_modo_clave(rev, clave, avisos):
    """Lee `rev[clave]` (lenteSeguridad|lenteRendimiento) validado contra MODOS; auto + aviso si
    falta o es desconocido. `rev` ya se sabe dict."""
    if clave not in rev:
        return "auto"
    val = rev.get(clave)
    if isinstance(val, str) and val.strip().lower() in MODOS:
        return val.strip().lower()
    avisos.append(f".claude/dev.json revision.{clave} = {val!r} desconocido (auto|siempre|nunca): uso auto")
    return "auto"


def leer_config(root):
    """Devuelve (modo_c, modo_d, excluir[list[str]], avisos[list[str]]). Nunca lanza. `excluir` es
    COMPARTIDO por las lentes C y D (mismos globs, solo afectan a la heurística de RUTA de cada una)."""
    path = os.path.join(root, ".claude", "dev.json")
    if not os.path.isfile(path):
        return "auto", "auto", [], []
    try:
        with open(path, encoding="utf-8-sig") as f:
            cfg = json.load(f)
    except (OSError, ValueError) as e:
        return "auto", "auto", [], [f".claude/dev.json ilegible ({e.__class__.__name__}): lenteSeguridad/lenteRendimiento = auto"]
    rev = cfg.get("revision") if isinstance(cfg, dict) else None
    if rev is None:
        return "auto", "auto", [], []
    if not isinstance(rev, dict):
        return "auto", "auto", [], [f".claude/dev.json revision = {rev!r} no es un objeto {{\"lenteSeguridad\": …}}: uso auto"]
    avisos = []
    modo_c = _leer_modo_clave(rev, "lenteSeguridad", avisos)
    modo_d = _leer_modo_clave(rev, "lenteRendimiento", avisos)
    excluir = []
    if "excluir" in rev:
        ex = rev.get("excluir")
        if isinstance(ex, list) and all(isinstance(x, str) for x in ex):
            excluir = [re.sub(r"^(\./)+", "", x.replace("\\", "/").strip()) for x in ex if x.strip()]
        else:
            avisos.append(f".claude/dev.json revision.excluir = {ex!r} no es una lista de globs: se ignora")
    return modo_c, modo_d, excluir, avisos


def leer_modo(root):
    """Compatibilidad (solo Lente C): (modo, primer aviso|None)."""
    modo_c, _modo_d, _excluir, avisos = leer_config(root)
    return modo_c, (avisos[0] if avisos else None)


def excluido_de_ruta(rel, excluir):
    """¿La ruta casa algún glob de `revision.excluir`? Solo afecta a la heurística de RUTA."""
    for g in excluir:
        try:
            if GLOB_TO_REGEX(g).match(rel):
                return True
        except re.error:
            continue
    return False


# --------------------------------------------------------------------- git ----

def git(root, *args):
    # core.quotepath=false: rutas no-ASCII tal cual (con el default git escribe "caf\303\251.py")
    r = subprocess.run(["git", "-c", "core.quotepath=false", *args], cwd=root, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip()}")
    return r.stdout


def repo_root(path):
    try:
        return os.path.realpath(git(path, "rev-parse", "--show-toplevel").strip())
    except (RuntimeError, OSError):
        return None


def _hay_git_arriba(path):
    """¿Hay un `.git` (carpeta o fichero) en `path` o en algún ancestro?"""
    d = os.path.abspath(path)
    while True:
        if os.path.exists(os.path.join(d, ".git")):
            return True
        nd = os.path.dirname(d)
        if nd == d:
            return False
        d = nd


# --8<-- base del diff (rama principal más reciente) — REPLICADO LITERAL en agent-kits/shared/scope-check.py,
# skills/adversarial-review/scripts/review-lens-select.py y skills/unit-tests/scripts/coverage-gate.py: las
# tres puertas miran el MISMO diff.
# DECLARADO en agent-kits/shared/copias.json (ADR-016): no lo edites en una sola.
def base_rama_principal(root):
    """(commit, descripción, aviso o None) del merge-base MÁS RECIENTE de HEAD con la rama principal, o None
    si no hay rama principal.

    Candidatas: la rama principal local y UNA copia remota, tal como estén ya descargadas (nunca la red):
    la que sigue la local, solo si su rama en el remoto es exactamente `main` o `master`; sin seguimiento,
    `origin/<rama>`. Cualquier otro seguimiento se descarta con aviso y vale la local: si una rama de trabajo
    pasara por principal (`origin/wip/main`), el diff saldría vacío y las puertas, apagadas (CWE-693). Límite:
    los demás remotos no se miran; con un fork atrasado hay que pasar `--base`.
    Si HEAD contiene dos copias que han divergido, ninguna base es más reciente: manda la remota, porque los
    commits locales sin subir irían en la misma PR y sus ficheros deben contar."""
    def lee(*args):
        r = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, encoding="utf-8",
                           errors="replace")
        return r.stdout.strip() if r.returncode == 0 else ""

    def commit(ref):
        # Se compara el nombre listado: donde el disco no distingue mayúsculas, `rev-parse` abre `Main` por `main`.
        for linea in lee("for-each-ref", "--format=%(objectname) %(refname)", ref).splitlines():
            sha, _, nombre = linea.partition(" ")
            if nombre == ref:
                return sha
        return ""

    aviso, principales = None, tuple(f"refs/heads/{rama}" for rama in MAIN_BRANCHES)
    rama = next((r for r in MAIN_BRANCHES if commit(f"refs/heads/{r}")), None)   # la local decide el nombre
    if rama:
        refs = [f"refs/heads/{rama}"]
        en_remoto = lee("config", "--get-all", f"branch.{rama}.merge")
        sigue = lee("for-each-ref", "--format=%(upstream)", refs[0])
        if not en_remoto:
            refs.append(f"refs/remotes/origin/{rama}")
        elif en_remoto in principales and sigue.startswith("refs/remotes/"):
            refs.append(sigue)
        elif en_remoto not in principales or sigue:      # vacío: el remoto seguido ya no existe
            otra = (sigue or en_remoto.split()[0]).split("/", 2)[-1]
            aviso = (f"la rama principal local «{rama}» sigue a «{otra}», que no es la rama principal de un "
                     f"remoto: se ignora y vale la copia local. Corrige el seguimiento o pasa `--base <ref>`")
    else:
        refs = [ref for ref in (f"refs/remotes/origin/{r}" for r in MAIN_BRANCHES) if commit(ref)][:1]
    if not refs:
        return None
    copias = [(ref.split("/", 2)[2], commit(ref)) for ref in refs]
    bases = [(nombre, lee("merge-base", sha, "HEAD")) for nombre, sha in copias if sha]
    bases = [par for par in bases if par[1]]             # sin historia común con HEAD no hay base
    if not bases:
        raise RuntimeError(f"HEAD no comparte historia con la rama principal ({copias[0][0]}) "
                           f"— pasa `--base <ref>`")
    nota, (nombre, base) = "", bases[0]
    if len(bases) == 2 and bases[1][1] != base:
        comun = lee("merge-base", base, bases[1][1])
        if comun != bases[1][1]:                         # la remota no es anterior a la local
            if comun != base:
                nota = f"; {nombre} y {bases[1][0]} han divergido"
            nombre, base = bases[1]
    return base, f"merge-base {nombre}…HEAD ({base[:8]}{nota})", aviso
# --8<-- fin base del diff (rama principal más reciente)


def resolver_base(root, base):
    """(ref, descripción, aviso|None). Nunca lanza salvo --base inválido."""
    if base:
        git(root, "rev-parse", "--verify", "--quiet", base + "^{commit}")
        return base, f"--base {base}", None
    try:
        actual = git(root, "rev-parse", "--abbrev-ref", "HEAD").strip()
    except RuntimeError:
        return "HEAD", "HEAD (repo sin commits)", "repo sin commits: solo ficheros sin comitear"
    if actual in MAIN_BRANCHES:
        return "HEAD", f"HEAD (rama principal «{actual}»: solo cambios sin comitear)", None
    principal = base_rama_principal(root)
    if principal:
        return principal
    return "HEAD", "HEAD (sin main/master)", (f"no hay base clara (rama «{actual}», sin main/master): "
                                              f"solo cambios sin comitear — pasa `--base <ref>` para el rango completo")


def _sin_comillas(p):
    """Quita las comillas que git pone a rutas con espacios/caracteres especiales (`"a b.py"`)."""
    p = p.strip()
    if len(p) >= 2 and p[0] == '"' and p[-1] == '"':
        p = p[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    return p


def tiene_commits(root):
    return subprocess.run(["git", "rev-parse", "--verify", "--quiet", "HEAD"], cwd=root,
                          capture_output=True).returncode == 0


def untracked(root):
    out = []
    for ln in git(root, "status", "--porcelain", "--untracked-files=all").splitlines():
        if ln.startswith("??"):
            p = _sin_comillas(ln[3:])
            if p:
                out.append(p)
    return out


def cambiados_git(root, base):
    """Ficheros cambiados (base…working tree) y untracked."""
    tracked = []
    if tiene_commits(root):
        tracked = [_sin_comillas(l) for l in git(root, "diff", "--name-only", base, "--").splitlines() if l.strip()]
    unt = untracked(root)
    return sorted(set(tracked) | set(unt)), set(unt)


def lineas_anadidas_git(root, base):
    """{fichero: [(nº línea nueva, texto)]} de las líneas '+' del diff base…working tree."""
    out, actual, nline, en_cabecera = {}, None, 0, False
    if not tiene_commits(root):
        return out
    for ln in git(root, "diff", "--no-color", "--unified=0", base, "--").splitlines():
        if ln.startswith("diff --git "):
            en_cabecera, actual = True, None
            continue
        # `+++` solo es cabecera dentro del preámbulo de `diff --git`; una línea añadida que empieza
        # por `++ x` aparece como `+++ x` en el cuerpo y NO debe tomarse por cabecera (gap M3)
        if en_cabecera and ln.startswith("+++ "):
            actual = _sin_comillas(ln[4:])
            actual = actual[2:] if actual.startswith("b/") else actual
            if actual == "/dev/null":
                actual = None
            en_cabecera = False
            continue
        if ln.startswith("@@"):
            en_cabecera = False
            m = re.search(r"\+(\d+)", ln)
            nline = int(m.group(1)) if m else 0
            continue
        if actual is None or ln.startswith(("---", "diff ", "index ", "Binary files", "old mode", "new mode",
                                            "similarity", "rename ", "new file", "deleted file")):
            continue
        if ln.startswith("+"):
            out.setdefault(actual, []).append((nline, ln[1:]))
            nline += 1
    return out


# ----------------------------------------------------------------- ficheros ----

def es_binario(path):
    try:
        with open(path, "rb") as f:
            return b"\x00" in f.read(8192)
    except OSError:
        return True


def lineas_fichero_entero(path):
    return _leer_fichero(path, entero=True)[1]


def _leer_fichero(path, entero=False):
    """Una apertura, sin releer bytes: sondeo binario y UTF-8 incremental compartidos.

    Mantiene el sondeo de 8192 bytes, la cabecera de 8192 caracteres y las
    nuevas lineas universales del lector anterior. Las lecturas son acotadas;
    solo los modos de fichero entero conservan todas las lineas, como antes.
    """
    if not os.path.isfile(path):
        return "", []
    try:
        with open(path, "rb") as f:
            bloque = f.read(8192)
            if b"\x00" in bloque:
                return "", []
            decoder = io.IncrementalNewlineDecoder(
                codecs.getincrementaldecoder("utf-8")(errors="replace"), translate=True)
            cabecera, pendiente, lineas = "", [], []
            while True:
                texto = decoder.decode(bloque, final=not bloque)
                cabecera += texto[:8192 - len(cabecera)]
                if entero:
                    partes = texto.split("\n")
                    if len(partes) > 1:
                        pendiente.append(partes[0])
                        lineas.append((len(lineas) + 1, "".join(pendiente)))
                        inicio = len(lineas)
                        lineas.extend((inicio + i, l) for i, l in enumerate(partes[1:-1], 1))
                        pendiente = [partes[-1]]
                    elif texto:
                        pendiente.append(texto)
                if not bloque or (not entero and len(cabecera) == 8192):
                    break
                bloque = f.read(8192)
            if entero and pendiente:
                ultima = "".join(pendiente)
                if ultima:
                    lineas.append((len(lineas) + 1, ultima))
            return cabecera, lineas
    except OSError:
        return "", []


class _Lecturas:
    """Cabeceras por ejecucion; ningun contenido sobrevive a una llamada a main."""

    def __init__(self, root):
        self.root = root
        self.cabeceras = {}

    def lineas(self, rel):
        cabecera, lineas = _leer_fichero(os.path.join(self.root, rel), entero=True)
        self.cabeceras[rel] = cabecera
        return lineas

    def cabecera(self, rel):
        if rel not in self.cabeceras:
            self.cabeceras[rel] = _leer_fichero(os.path.join(self.root, rel))[0]
        return self.cabeceras[rel]


def es_prosa(rel):
    return rel.lower().endswith(PROSA_EXT) or bool(DOCS_RE.search(rel))


def escanear_contenido(rel):
    """¿Se escanea el CONTENIDO de este fichero? Prosa/docs, tests y fixtures no."""
    return not es_prosa(rel) and not TEST_RE.search(rel)


def evaluar_ruta(rel):
    """¿Se evalúa la RUTA de este fichero? Prosa/docs no; tests sí (`tests/test_auth.py` cuenta)."""
    return not es_prosa(rel)


# ---------------------------------------------------------------- decisión ----


# ---- Lente C, heurística de FLUJO (T-18, hueco E4 de docs/agents/CONTRACTS.md) -----------------
# Las dos heurísticas de arriba miran patrones de código peligroso (CONTENIDO) y stems de ruta
# (RUTA_RE). Ninguna ve **flujo de datos**, y por eso `lente_c` salió `false` tres veces seguidas en
# `project-specialization` F1 mientras el diff abría un canal de texto del CONSUMIDOR
# (`.claude/personas/*.md`, `dev.json`) hacia el brief que lee un modelo. La Lente B lo cazó las
# tres veces; la selección, ninguna.
#
# Definición operativa (conjunción de DOS condiciones, no una):
#   1) el diff AÑADE una línea que nombra una fuente de texto del consumidor (FUENTE_CONSUMIDOR_RE)
#      y esa línea, o alguna de las VENTANA_FLUJO añadidas siguientes del mismo fichero, LEE
#      (LECTURA_RE) — nombrar una ruta en un mensaje de error no abre ningún canal;
#   2) el fichero COMPONE TEXTO PARA UN MODELO (`_compone_prompt`): lo dice su nombre o su docstring
#      de módulo, o lanza `claude -p`.
# Sin la condición 2 esto avisaría de cualquier script que lea `dev.json` (que son casi todos).
#
# AUTO-INMUNIDAD (misma disciplina que CONTENIDO y CONTENIDO_D): las palabras clave van en clases de
# un carácter (`[b]rief`, `[p]ersona`…) para que ESTE bloque de constantes no case consigo mismo, y
# `_compone_prompt` solo mira el nombre del fichero y su docstring de módulo — nunca el cuerpo —,
# así que un script que se limite a MENCIONAR estas palabras en una constante no se dispara.
FUENTE_CONSUMIDOR_RE = re.compile(
    r"[.]claude/|[.]claude[\"'],|dev[.]json|personas/|CONTINUE-HERE|docs/knowledge/")
LECTURA_RE = re.compile(
    r"\bopen\s*\(|\bread_text\s*\(|[.]read\s*\(|\bjson[.]load\b|\breadFileSync\s*\(|"
    r"\bPath\s*\([^)]*\)\s*[.]|\bglob[.]|\bos[.]listdir\s*\(|\bloads?\s*\(")
# El fichero compone texto para un modelo. `[x]` = auto-inmunidad (ver arriba).
#
# ACOTADA tras el gap B-1 de la revisión de R4b: la primera versión clasificaba como «compone un
# prompt» a **67 de los 139** ficheros escaneables del repo (48 %), incluidos los 18
# `evals/cases/*.json` y `plugin.json`. Una condición que se cumple en la mitad del árbol no es una
# condición: convierte la conjunción en la heurística de fuente a secas, que es justo lo que el
# negativo 1 prohíbe. Tres recortes, cada uno con su motivo medido:
#   · `[\"']-p[\"']` fuera: casaba con CUALQUIER `add_argument("-p")` de argparse.
#   · `[s]ystem` fuera: casaba con «sistema de ficheros», `systemd`, `system()`…
#   · mencionar la palabra ya no basta en la CABECERA: tiene que decir que COMPONE o ENTREGA ese
#     texto a un modelo (o lanzar `claude -p`). En el NOMBRE sí basta: un fichero que se llama
#     `task-brief.py` compone un brief.
# Un fichero de DATOS (`.json`, `.yml`, `.toml`…) no compone nada —lo compone quien lo lee—, así
# que queda fuera por extensión; era el 78 % de los falsos positivos.
NOMBRE_PROMPT_RE = re.compile(r"[b]rief|[p]rompt|[p]ersona", re.IGNORECASE)
CABECERA_PROMPT_RE = re.compile(
    r"(?:compone|construye|genera|monta|arma|redacta|entrega|inyecta|antepone)"
    r"[^\n]{0,60}(?:[p]rompt|[b]rief|[p]ersona)"
    r"|(?:[p]rompt|[b]rief)[^\n]{0,60}(?:subagente|modelo|lente|revisor)"
    r"|claude\s+-p\b", re.IGNORECASE)
EXT_DE_DATOS = (".json", ".yml", ".yaml", ".toml", ".ini", ".cfg", ".lock", ".csv", ".tsv")
# Los prompts de ESTE plugin viven en prosa (`agents/*.md`, `commands/*.md`, `skills/**/*.md`), no
# en código: el canal «texto del consumidor → modelo» del caso F1 se abre escribiendo una frase, no
# un `open()` (gap B-2). `docs/roadmap/**` y el journal quedan fuera: son registro, no pieza.
PIEZA_MD_RE = re.compile(r"(^|/)(agents|commands|skills|hooks|agent-kits)/")
NO_ES_PIEZA_RE = re.compile(r"(^|/)docs/roadmap/|(^|/)journal/")
# AUTO-INMUNIDAD en prosa: la documentación de ESTA skill explica el canal que la heurística busca
# —nombra `.claude/personas/**` y dice que se lee hacia un prompt— así que se dispararía consigo
# misma en cuanto alguien edite `lens-c-heuristics.md`. Es la misma decisión que arriba para el
# código (palabras clave en clases de un carácter, cabecera y no cuerpo): el selector no puede
# juzgarse a sí mismo, y un aviso perpetuo sobre la propia skill es un aviso que nadie lee.
AUTOINMUNE_RE = re.compile(r"(^|/)skills/adversarial-review/")
# En prosa, «leer» se escribe con un verbo, no con `open(`.
LECTURA_PROSA_RE = re.compile(
    r"\b(lee|léelo|leyendo|leer|carga|cargar|inyecta|antep[oó]n|antepone|pega|vuelca|incluye)\b",
    re.IGNORECASE)
# Las dos juntas, compiladas UNA vez: en un `.md` la lectura puede escribirse de las dos formas
# (una skill cita `open(` en un ejemplo de código tan bien como lo cuenta en prosa).
LECTURA_MD_RE = re.compile("(?:%s)|(?:%s)" % (LECTURA_RE.pattern, LECTURA_PROSA_RE.pattern),
                           re.IGNORECASE)
VENTANA_FLUJO = 8   # líneas añadidas siguientes (mismo fichero) donde aún cuenta la lectura
_DELIMS_DOCSTRING = (chr(34) * 3, chr(39) * 3)   # delimitadores de docstring, sin escribirlos literales


def _cabecera_modulo(texto):
    """Las primeras líneas de un fuente hasta el fin de su docstring de módulo (o 40 líneas si no
    tiene). Es lo único que mira `_compone_prompt`: el cuerpo no, para que un script que solo
    MENCIONE «prompt» o «persona» en una constante no quede marcado como compositor."""
    lineas = texto.split("\n")
    if not lineas:
        return ""
    i = 0
    while i < len(lineas) and not lineas[i].strip():
        i += 1
    if i < len(lineas) and lineas[i].lstrip().startswith(_DELIMS_DOCSTRING):
        delim = lineas[i].lstrip()[:3]
        resto = lineas[i].lstrip()[3:]
        if delim in resto:                       # docstring de una sola línea
            return "\n".join(lineas[:i + 1])
        for j in range(i + 1, min(len(lineas), i + 200)):
            if delim in lineas[j]:
                return "\n".join(lineas[:j + 1])
    return "\n".join(lineas[:40])


def _compone_prompt(rel, root=None, lecturas=None):
    """¿Este fichero compone texto que acabará en un modelo? Por su NOMBRE o por su CABECERA
    (docstring de módulo, o frontmatter + intro si es un `.md` de pieza), nunca por el cuerpo: ver
    auto-inmunidad arriba. Si el fichero no se puede leer, decide solo con el nombre — degradar a
    `false` silencioso sería perder el caso."""
    if os.path.splitext(rel)[1].lower() in EXT_DE_DATOS:
        return False          # un fichero de datos no compone: lo compone quien lo lee
    if NOMBRE_PROMPT_RE.search(os.path.basename(rel)):
        return True
    texto = (lecturas.cabecera(rel) if lecturas is not None else
             _leer_fichero(os.path.join(root, rel) if root else rel)[0])
    cabecera = _cabecera_modulo(texto)
    return bool(CABECERA_PROMPT_RE.search(cabecera))


def es_pieza_de_prompt(rel):
    """¿Es un `.md` de PIEZA (agente, comando, skill, hook, kit)? Entonces es un prompt, y su
    contenido se escanea para la heurística de flujo aunque `escanear_contenido` lo trate como
    prosa para las otras dos (gap B-2). El registro —`docs/roadmap/**`, journal— no es pieza."""
    if not rel.lower().endswith(".md") or NO_ES_PIEZA_RE.search(rel):
        return False
    if AUTOINMUNE_RE.search(rel):
        return False
    return bool(PIEZA_MD_RE.search(rel)) and not TEST_RE.search(rel)


def escanear_flujo(rel):
    """Corpus de la heurística de FLUJO: el código que ya se escaneaba, más los `.md` de pieza."""
    return escanear_contenido(rel) or es_pieza_de_prompt(rel)


def motivos_de_flujo(ficheros, lineas_por_fichero, excluir=(), root=None, lecturas=None):
    """Motivos `tipo: flujo`: el diff abre un canal de texto del CONSUMIDOR hacia un prompt o brief.

    Devuelve la MISMA forma de motivo que `motivos_de` (dict con `tipo`, `fichero`, `patron`,
    `linea`), con `tipo: "flujo"` como valor NUEVO del campo `tipo` que ya existía — no una clave
    nueva ni un flag nuevo: la forma del `--json` no cambia."""
    motivos = []
    for f in ficheros:
        if excluido_de_ruta(f, excluir) or not escanear_flujo(f):
            continue
        if not _compone_prompt(f, root, lecturas=lecturas):
            continue
        # en un `.md` de pieza la lectura se escribe con un verbo; en código, con una llamada
        lee = LECTURA_MD_RE if es_pieza_de_prompt(f) else LECTURA_RE
        lineas = lineas_por_fichero.get(f, [])
        for idx, (nline, texto) in enumerate(lineas):
            m = FUENTE_CONSUMIDOR_RE.search(texto)
            if not m:
                continue
            ventana = [texto] + [t for _n, t in lineas[idx + 1: idx + 1 + VENTANA_FLUJO]]
            if any(lee.search(t) for t in ventana):
                motivos.append({"tipo": "flujo", "fichero": f, "linea": nline,
                                "patron": f"texto del consumidor ({m.group(0)}) leído hacia un prompt/brief"})
                break     # un canal por fichero basta para disparar; no se inunda de motivos
    return motivos


def motivos_de(ficheros, lineas_por_fichero, excluir=()):
    motivos = []
    for f in ficheros:
        m = RUTA_RE.search(f) if evaluar_ruta(f) and not excluido_de_ruta(f, excluir) else None
        if m:
            motivos.append({"tipo": "ruta", "fichero": f, "patron": m.group(0)})
        if not escanear_contenido(f):
            continue
        vistos = set()
        for nline, texto in lineas_por_fichero.get(f, []):
            for nombre, rx in CONTENIDO:
                if nombre in vistos:
                    continue
                if rx.search(texto):
                    vistos.add(nombre)
                    motivos.append({"tipo": "contenido", "fichero": f, "patron": nombre, "linea": nline})
    return motivos


def decidir(modo, motivos):
    if modo == "siempre":
        return True, [{"tipo": "config", "fichero": ".claude/dev.json", "patron": "lenteSeguridad: siempre"}] + motivos
    if modo == "nunca":
        return False, []
    return bool(motivos), motivos


# ---- Lente D (rendimiento, superiority T-04) --------------------------------------------------

def motivos_de_d(ficheros, lineas_por_fichero, excluir=()):
    """Mismo contrato que `motivos_de` (Lente C) pero con la heurística de rendimiento: RUTA_RE_D +
    CONTENIDO_D_INDEPENDIENTE (por línea) + PATRONES_TRAS_BUCLE_D (por ventana tras LOOP_D_RE)."""
    motivos = []
    for f in ficheros:
        m = RUTA_RE_D.search(f) if evaluar_ruta(f) and not excluido_de_ruta(f, excluir) else None
        if m:
            motivos.append({"tipo": "ruta", "fichero": f, "patron": m.group(0)})
        if not escanear_contenido(f):
            continue
        lineas = lineas_por_fichero.get(f, [])
        vistos = set()
        for nline, texto in lineas:
            for nombre, rx in CONTENIDO_D_INDEPENDIENTE:
                if nombre in vistos:
                    continue
                if rx.search(texto):
                    vistos.add(nombre)
                    motivos.append({"tipo": "contenido", "fichero": f, "patron": nombre, "linea": nline})
        aperturas = [i for i, (_n, t) in enumerate(lineas) if LOOP_D_RE.search(t)]
        for idx in aperturas:
            nline_apertura = lineas[idx][0]
            ventana = lineas[idx + 1: idx + 1 + VENTANA_D]
            hallados = set()
            for _n2, texto2 in ventana:
                for nombre, rx in PATRONES_TRAS_BUCLE_D:
                    if nombre in hallados:
                        continue
                    if rx.search(texto2):
                        hallados.add(nombre)
                        motivos.append({"tipo": "contenido", "fichero": f, "patron": nombre, "linea": nline_apertura})
            hay_bucle_anidado = any(idx < j <= idx + VENTANA_D for j in aperturas)
            if "n-plus-one" in hallados and hay_bucle_anidado:
                motivos.append({"tipo": "contenido", "fichero": f, "patron": "bucle-anidado-con-llamada",
                                "linea": nline_apertura})
    return motivos


def decidir_d(modo, motivos):
    if modo == "siempre":
        return True, [{"tipo": "config", "fichero": ".claude/dev.json", "patron": "lenteRendimiento: siempre"}] + motivos
    if modo == "nunca":
        return False, []
    return bool(motivos), motivos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=None, help="ref base del diff (por defecto, el merge-base más reciente con main/master: la copia local y la "
                         "remota que sigue, o la de origin, ya descargadas; con otros remotos, pásala)")
    ap.add_argument("--files", nargs="*", default=None, help="ficheros a evaluar (sin git: se escanean enteros)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--root", default=".", help="raíz del proyecto (default: cwd)")
    args = ap.parse_args()

    avisos = []
    root = os.path.abspath(args.root)
    modo_c, modo_d, excluir, avisos_cfg = leer_config(root)
    avisos.extend(avisos_cfg)

    base_desc, ficheros, lineas = "—", [], {}
    root_evaluacion = root      # raiz desde la que `motivos_de_flujo` abre los ficheros del diff
    lecturas = _Lecturas(root)
    error_diff = False
    try:
        if args.files is not None:
            base_desc = "--files"
            ficheros = sorted({re.sub(r"^(\./)+", "", f.replace("\\", "/")) for f in args.files if f.strip()})
            lineas = {f: lecturas.lineas(f) for f in ficheros}
        else:
            groot = repo_root(root)
            if not groot and _hay_git_arriba(root):
                # Revisión intento 1: `.git` presente pero inservible (gitdir roto, safe.directory,
                # git ausente del PATH) es un ERROR del diff, no «fuera de un repositorio».
                raise RuntimeError("hay `.git` pero git no lo puede leer")
            if not groot:
                avisos.append("fuera de un repositorio git y sin --files: no hay diff que evaluar (lente_c/lente_d: false)")
            else:
                root_git = groot
                root_evaluacion = root_git
                lecturas = _Lecturas(root_git)
                base, base_desc, av = resolver_base(root_git, args.base)
                if av:
                    avisos.append(av)
                ficheros, unt = cambiados_git(root_git, base)
                lineas = lineas_anadidas_git(root_git, base)
                for f in unt:
                    lineas[f] = lecturas.lineas(f)
    except Exception as e:  # noqa: BLE001 — nunca bloquea (exit 0), pero falla CERRADO
        # Auditoría H-8: un diff que no se pudo evaluar no prueba que no haya nada sensible; en
        # `auto` se activan C y D (un `nunca` explícito del usuario se respeta).
        error_diff = True
        avisos.append(f"error evaluando el diff ({e.__class__.__name__}: {e}); "
                      f"lente_c/lente_d: true en modo auto (no se puede descartar nada)")
        ficheros, lineas = [], {}

    # Los motivos de la Lente C son la union de las dos heuristicas: patron (ruta/contenido) y
    # FLUJO (T-18). Se concatenan ANTES de `decidir`, asi que `revision.lenteSeguridad: nunca` y
    # `revision.excluir` apagan las dos por igual -- la valvula no se duplica.
    motivos_c = (motivos_de(ficheros, lineas, excluir)
                 + motivos_de_flujo(ficheros, lineas, excluir, root=root_evaluacion,
                                    lecturas=lecturas)) if ficheros else []
    lente_c, motivos_c = decidir(modo_c, motivos_c)
    motivos_d = motivos_de_d(ficheros, lineas, excluir) if ficheros else []
    lente_d, motivos_d = decidir_d(modo_d, motivos_d)
    if error_diff:
        motivo_error = {"tipo": "error", "fichero": "(diff)", "patron": "diff no evaluable"}
        if modo_c == "auto":
            lente_c, motivos_c = True, [motivo_error]
        if modo_d == "auto":
            lente_d, motivos_d = True, [dict(motivo_error)]

    for a in avisos:
        avisar(a)
    if args.json:
        print(json.dumps({"lente_c": lente_c, "modo": modo_c, "motivos": motivos_c,
                          "lente_d": lente_d, "modo_d": modo_d, "motivos_d": motivos_d,
                          "base": base_desc, "ficheros": len(ficheros), "avisos": avisos},
                         ensure_ascii=False, indent=2))
    else:
        print(f"review-lens-select: lente_c: {'true' if lente_c else 'false'} · modo {modo_c} · "
              f"lente_d: {'true' if lente_d else 'false'} · modo {modo_d} · base {base_desc} · "
              f"{len(ficheros)} fichero(s) cambiado(s)")
        if motivos_c:
            print(f"motivos lente_c ({len(motivos_c)}):")
            for m in motivos_c:
                pos = f":{m['linea']}" if "linea" in m else ""
                print(f"   {m['tipo']:<9} {m['fichero']}{pos}  ~ {m['patron']}")
        else:
            print("motivos lente_c: —")
        if motivos_d:
            print(f"motivos lente_d ({len(motivos_d)}):")
            for m in motivos_d:
                pos = f":{m['linea']}" if "linea" in m else ""
                print(f"   {m['tipo']:<9} {m['fichero']}{pos}  ~ {m['patron']}")
        else:
            print("motivos lente_d: —")
    return 0


if __name__ == "__main__":
    sys.exit(main())
