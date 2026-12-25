#!/usr/bin/env python3
"""
coverage-gate.py — gate de cobertura DETERMINISTA y agnóstico de stack (skill `unit-tests`,
iniciativa superiority T-03). Nunca inventa un porcentaje: sin herramienta/stack/parseo, avisa y
sale con 2.

  1. Detecta el stack por los ficheros del proyecto (en este orden):
       pytest   pyproject.toml · pytest.ini · setup.cfg  (o `tests/` + algún `*.py`)
       jest     package.json con "jest" en dependencias/devDependencies, `jest.config.*`
                o `"test"` de `scripts` mencionando jest
       vitest   package.json con "vitest", o `vitest.config.*`
       phpunit  phpunit.xml(.dist) · composer.json con `phpunit/phpunit`
       go       go.mod
  2. Ejecuta la cobertura OFICIAL de ese stack, **solo si la herramienta está en PATH** (o si se
     pasa `--runner`, que sustituye el comando y se ejecuta igualmente — así lo mockean los tests):
       pytest   python3 -m pytest --cov=. --cov-report=json         → coverage.json
       jest     npx jest --coverage --coverageReporters=json-summary → coverage/coverage-summary.json
       vitest   npx vitest run --coverage.enabled --coverage.reporter=json-summary → mismo fichero
       phpunit  <phpunit> --coverage-clover clover.xml              → clover.xml
       go       go test -coverprofile=coverage.out ./...            → coverage.out (perfil crudo)
     y parsea el **% global y por fichero** de ese informe (rutas relativas al proyecto).
  3. `--changed-only [--base <ref>]`: mide SOLO los ficheros de CÓDIGO del diff (`git diff
     --name-only <base>` ∪ untracked; sin tests ni prosa), como la media de sus % individuales del
     informe (no el % global del proyecto). `--base` por defecto: el merge-base más reciente
     con `main`/`master`, local o remota ya descargada (`base_rama_principal`); sin
     ninguna, HEAD (aviso). Sin ficheros de código en el diff → nada que evaluar, exit 0.
  4. Sin `--changed-only`: usa el % GLOBAL del informe.

Exit: 0 (>= --min) · 1 (< --min) · 2 (sin herramienta/stack detectado/error de parseo — uso
incorrecto o degradación explícita; SIEMPRE con aviso en stderr, nunca un % inventado).

Uso:
  coverage-gate.py <ruta> [--min 80] [--changed-only [--base <ref>]] [--json] [--runner <cmd>]
"""
import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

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

MAIN_BRANCHES = ("main", "master")

# Ficheros de cobertura que cada stack debe DEJAR (propios o vía --runner), relativos a <ruta>.
COV_FILE = {
    "pytest": "coverage.json",
    "jest": os.path.join("coverage", "coverage-summary.json"),
    "vitest": os.path.join("coverage", "coverage-summary.json"),
    "phpunit": "clover.xml",
    "go": "coverage.out",
}

CODE_EXT = {
    "pytest": (".py",),
    "jest": (".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"),
    "vitest": (".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"),
    "phpunit": (".php",),
    "go": (".go",),
}

# Ficheros de test/fixture: no cuentan como "código" para --changed-only (ni pytest ni tests
# vecinos de una skill). Extendida con el patrón PHP `FooTest.php` (sin guion bajo).
TEST_RE = re.compile(
    r"(^|/)(tests?|__tests__|spec|fixtures?)/|(^|/)test_[^/]*$|_test\.[^/]+$|\.(test|spec)\.[^/]+$"
    r"|[A-Za-z0-9]Test\.php$",
    re.IGNORECASE)


def _which(nombre):
    """`shutil.which` que solo devuelve rutas absolutas."""
    ruta = shutil.which(nombre)
    if ruta and not os.path.isabs(ruta):
        ruta = shutil.which(nombre, path=os.environ["PATH"] + os.pathsep + os.curdir)
    return ruta if ruta and os.path.isabs(ruta) else None


def avisar(msg):
    print(f"coverage-gate: {msg}", file=sys.stderr)


# ------------------------------------------------------------------- detección de stack ----

def _leer_json(path):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _tiene_py_bajo(ruta):
    for dirpath, dirnames, filenames in os.walk(ruta):
        dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__", "node_modules", "vendor", ".venv", "venv")]
        if any(fn.endswith(".py") for fn in filenames):
            return True
    return False


def detectar_stack(ruta):
    """Nombre del stack detectado (pytest|jest|vitest|phpunit|go) o None."""
    def existe(*names):
        return any(os.path.isfile(os.path.join(ruta, n)) for n in names)

    if existe("pyproject.toml", "pytest.ini", "setup.cfg"):
        return "pytest"
    if os.path.isdir(os.path.join(ruta, "tests")) and _tiene_py_bajo(ruta):
        return "pytest"

    pkg = _leer_json(os.path.join(ruta, "package.json"))
    if isinstance(pkg, dict):
        deps = {}
        for k in ("dependencies", "devDependencies"):
            v = pkg.get(k)
            if isinstance(v, dict):
                deps.update(v)
        test_script = ""
        scripts = pkg.get("scripts")
        if isinstance(scripts, dict):
            test_script = str(scripts.get("test", ""))
        if "vitest" in deps or existe("vitest.config.js", "vitest.config.ts", "vitest.config.mjs") \
                or "vitest" in test_script:
            return "vitest"
        if "jest" in deps or existe("jest.config.js", "jest.config.ts", "jest.config.cjs") \
                or "jest" in test_script:
            return "jest"

    if existe("phpunit.xml", "phpunit.xml.dist"):
        return "phpunit"
    composer = _leer_json(os.path.join(ruta, "composer.json"))
    if isinstance(composer, dict):
        req = {}
        for k in ("require", "require-dev"):
            v = composer.get(k)
            if isinstance(v, dict):
                req.update(v)
        if "phpunit/phpunit" in req:
            return "phpunit"

    if existe("go.mod"):
        return "go"
    return None


# Builds que se reconocen para dar un aviso preciso, sin medirlos: el plugin no abre soporte de un
# stack hasta que un consumidor lo declare (regla única de la comparación de catálogo, T-08).
BUILDS_SIN_SOPORTE = (
    (("build.gradle", "build.gradle.kts"), "gradle", "JaCoCo o Kover (`koverVerify`)"),
    (("pom.xml",), "maven", "JaCoCo (`jacoco:check`)"),
    (("Cargo.toml",), "cargo", "cargo-llvm-cov (`--fail-under-lines`)"),
)


def build_sin_soporte(ruta):
    """(build, fichero, herramienta) si `ruta` tiene un build conocido que este gate no mide."""
    for ficheros, build, herramienta in BUILDS_SIN_SOPORTE:
        for fichero in ficheros:
            if os.path.isfile(os.path.join(ruta, fichero)):
                return build, fichero, herramienta
    return None


# ------------------------------------------------------------ herramienta disponible ----

def _local_bin(ruta, nombre):
    p = os.path.join(ruta, "node_modules", ".bin", nombre)
    return p if os.path.isfile(p) else None


# C-04: un arranque lento de Python NO es un import fallido. La sonda distingue tres estados y
# un timeout se reintenta UNA vez con más margen antes de rendirse como «no verificado».
TIMEOUTS_SONDA_PYTEST = (15, 60)


def sondear_herramienta(stack, ruta):
    """'disponible' | 'ausente' | 'no_verificado' (timeout persistente). Nunca lanza."""
    if stack == "pytest":
        for tiempo in TIMEOUTS_SONDA_PYTEST:
            try:
                r = subprocess.run([sys.executable, "-c", "import pytest, pytest_cov"],
                                   cwd=ruta, capture_output=True, timeout=tiempo)
            except subprocess.TimeoutExpired:
                continue  # arranque lento: reintenta con un timeout mayor
            except (OSError, subprocess.SubprocessError):
                return "ausente"
            return "disponible" if r.returncode == 0 else "ausente"
        return "no_verificado"
    if stack in ("jest", "vitest"):
        ok = bool(_local_bin(ruta, stack) or _which(stack))
    elif stack == "phpunit":
        local = os.path.join(ruta, "vendor", "bin", "phpunit")
        ok = os.path.isfile(local) or _which("phpunit") is not None
    elif stack == "go":
        ok = _which("go") is not None
    else:
        ok = False
    return "disponible" if ok else "ausente"


def herramienta_disponible(stack, ruta):
    """¿Está la herramienta OFICIAL de este stack lista para ejecutar? Nunca lanza."""
    return sondear_herramienta(stack, ruta) == "disponible"


def comando_defecto(stack, ruta):
    if stack == "pytest":
        return [sys.executable, "-m", "pytest", "--cov=.", "--cov-report=json"]
    if stack == "jest":
        binario = _local_bin(ruta, "jest") or "jest"
        return [binario, "--coverage", "--coverageReporters=json-summary"]
    if stack == "vitest":
        binario = _local_bin(ruta, "vitest") or "vitest"
        return [binario, "run", "--coverage.enabled", "--coverage.reporter=json-summary"]
    if stack == "phpunit":
        binario = os.path.join(ruta, "vendor", "bin", "phpunit")
        if not os.path.isfile(binario):
            binario = "phpunit"
        return [binario, "--coverage-clover", "clover.xml"]
    if stack == "go":
        return ["go", "test", "-coverprofile=coverage.out", "./..."]
    return None


def ejecutar_cobertura(stack, ruta, runner):
    """Corre el comando (runner si se da, si no el de defecto) con cwd=ruta. No lanza."""
    try:
        cmd = shlex.split(runner) if runner else comando_defecto(stack, ruta)
        subprocess.run(cmd, cwd=ruta, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    except (OSError, subprocess.SubprocessError, ValueError) as e:
        avisar(f"la ejecución de cobertura falló ({e.__class__.__name__}: {e})")


# --------------------------------------------------------------------- parseo ----

class ParseoError(Exception):
    pass


def parsear_pytest(path):
    data = _leer_json(path)
    if not isinstance(data, dict) or "totals" not in data or "files" not in data:
        raise ParseoError(f"{path}: no parece un coverage.json de coverage.py")
    total = float(data["totals"].get("percent_covered", 0.0))
    files = {}
    for rel, info in data.get("files", {}).items():
        summ = info.get("summary", {}) if isinstance(info, dict) else {}
        if "percent_covered" in summ:
            files[rel.replace("\\", "/")] = float(summ["percent_covered"])
    return total, files


def parsear_jest(path):
    data = _leer_json(path)
    if not isinstance(data, dict) or "total" not in data:
        raise ParseoError(f"{path}: no parece un coverage-summary.json de istanbul")
    total = float(data["total"].get("lines", {}).get("pct", 0.0))
    files = {}
    for rel, info in data.items():
        if rel == "total" or not isinstance(info, dict):
            continue
        pct = info.get("lines", {}).get("pct")
        if isinstance(pct, (int, float)):
            files[rel.replace("\\", "/")] = float(pct)
    return total, files


def parsear_clover(path):
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as e:
        raise ParseoError(f"{path}: XML clover inválido ({e})")
    proyecto = root.find("project")
    if proyecto is None:
        raise ParseoError(f"{path}: no parece un clover.xml (falta <project>)")

    def pct(metrics):
        if metrics is None:
            return 0.0
        st = int(metrics.get("statements", 0) or 0)
        cov = int(metrics.get("coveredstatements", 0) or 0)
        return (cov / st * 100.0) if st else 100.0

    total = pct(proyecto.find("metrics"))
    files = {}
    base = os.path.dirname(os.path.abspath(path))
    for fnode in proyecto.findall("file"):
        nombre = fnode.get("name", "")
        rel = os.path.relpath(nombre, base) if os.path.isabs(nombre) else nombre
        files[rel.replace("\\", "/")] = pct(fnode.find("metrics"))
    return total, files


GO_LINE_RE = re.compile(r"^(.+\.go):\d+\.\d+,\d+\.\d+\s+(\d+)\s+(\d+)\s*$")


def parsear_go(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            lineas = f.readlines()
    except OSError as e:
        raise ParseoError(f"{path}: illegible ({e})")
    if not lineas or not lineas[0].startswith("mode:"):
        raise ParseoError(f"{path}: no parece un perfil de `go test -coverprofile`")
    stmts, cubiertos = {}, {}
    for ln in lineas[1:]:
        m = GO_LINE_RE.match(ln.strip())
        if not m:
            continue
        fichero, n, cnt = m.group(1), int(m.group(2)), int(m.group(3))
        stmts[fichero] = stmts.get(fichero, 0) + n
        cubiertos[fichero] = cubiertos.get(fichero, 0) + (n if int(cnt) > 0 else 0)
    if not stmts:
        raise ParseoError(f"{path}: perfil sin bloques de statements")
    files = {f: (cubiertos[f] / stmts[f] * 100.0 if stmts[f] else 100.0) for f in stmts}
    total = (sum(cubiertos.values()) / sum(stmts.values()) * 100.0) if sum(stmts.values()) else 0.0
    return total, files


PARSERS = {"pytest": parsear_pytest, "jest": parsear_jest, "vitest": parsear_jest,
          "phpunit": parsear_clover, "go": parsear_go}


# ------------------------------------------------------------------------ git ----

def git(ruta, *args):
    r = subprocess.run(["git", *args], cwd=ruta, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip()}")
    return r.stdout


def repo_root(ruta):
    try:
        return os.path.realpath(git(ruta, "rev-parse", "--show-toplevel").strip())
    except (RuntimeError, OSError):
        return None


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
    if base:
        return base, None
    try:
        actual = git(root, "rev-parse", "--abbrev-ref", "HEAD").strip()
    except RuntimeError:
        return "HEAD", "repo sin commits: solo ficheros sin comitear"
    if actual in MAIN_BRANCHES:
        return "HEAD", None
    principal = base_rama_principal(root)
    if principal:
        return principal[0], principal[2]
    return "HEAD", f"sin base clara (rama «{actual}», sin main/master): pasa --base <ref> para el rango completo"


def ficheros_cambiados(root, base):
    tracked = [l.strip() for l in git(root, "diff", "--name-only", base, "--").splitlines() if l.strip()] \
        if subprocess.run(["git", "rev-parse", "--verify", "--quiet", "HEAD"], cwd=root,
                          capture_output=True).returncode == 0 else []
    untracked = [l[3:].strip() for l in git(root, "status", "--porcelain", "--untracked-files=all").splitlines()
                if l.startswith("??")]
    return sorted(set(tracked) | set(untracked))


def es_codigo(rel, stack):
    if TEST_RE.search(rel):
        return False
    return rel.lower().endswith(CODE_EXT.get(stack, ()))


# --------------------------------------------------------------------- gate ----

def _match_pct(rel, files):
    """% de `rel` en el informe: exacto o por sufijo de ruta (los reportes usan rutas propias)."""
    rel = rel.replace("\\", "/")
    if rel in files:
        return files[rel]
    for k, v in files.items():
        if k == rel or k.endswith("/" + rel) or rel.endswith("/" + k):
            return v
    return None


def evaluar(ruta, minimo, changed_only, base_ref, runner, root_arg=None):
    """dict con el resultado completo. Nunca lanza: los fallos se traducen en exit 2 + aviso."""
    stack = detectar_stack(ruta)
    if not stack:
        sin_soporte = build_sin_soporte(ruta)
        if sin_soporte:
            build, fichero, herramienta = sin_soporte
            return {"ok": False, "exit": 2, "stack": None, "buildSinSoporte": build,
                    "aviso": f"`{fichero}` es un proyecto {build}, sin soporte en coverage-gate "
                             f"(pytest/jest/vitest/phpunit/go): mide con {herramienta} y su propio "
                             f"umbral; aquí no se inventa un porcentaje"}
        return {"ok": False, "exit": 2, "aviso": "no se detectó ningún stack soportado "
                "(pytest/jest/vitest/phpunit/go): ¿faltan sus ficheros de manifiesto?"}

    estado = "disponible" if runner else sondear_herramienta(stack, ruta)
    if estado == "no_verificado":
        return {"ok": False, "exit": 2, "stack": stack,
               "aviso": f"stack «{stack}»: la comprobación de la herramienta de cobertura agotó el "
                        f"tiempo (no verificado, tras reintentar); no equivale a «no disponible» — "
                        f"reintenta o pasa --runner. Nunca se inventa un porcentaje"}
    if estado != "disponible":
        return {"ok": False, "exit": 2, "stack": stack,
               "aviso": f"stack «{stack}» detectado pero su herramienta de cobertura no está "
                        f"disponible (PATH/paquete) — nunca se inventa un porcentaje"}

    ejecutar_cobertura(stack, ruta, runner)
    cov_path = os.path.join(ruta, COV_FILE[stack])
    if not os.path.isfile(cov_path):
        return {"ok": False, "exit": 2, "stack": stack,
               "aviso": f"no se generó el fichero de cobertura esperado ({COV_FILE[stack]}): "
                        f"revisa que la ejecución haya terminado bien"}
    try:
        total, files = PARSERS[stack](cov_path)
    except ParseoError as e:
        return {"ok": False, "exit": 2, "stack": stack, "aviso": f"no se pudo parsear el informe: {e}"}

    detalle = {"stack": stack, "informe": os.path.relpath(cov_path, ruta), "global": round(total, 2)}
    avisos = []

    if not changed_only:
        pct = total
        detalle["modo"] = "global"
    else:
        detalle["modo"] = "changed-only"
        groot = root_arg or repo_root(ruta)
        if not groot:
            avisos.append("fuera de un repositorio git: --changed-only no puede filtrar por diff")
            detalle["ficheros"] = []
            pct = None
        else:
            try:
                base, av = resolver_base(groot, base_ref)
            except RuntimeError as e:            # nunca exit 1: significaría «por debajo del mínimo»
                return {"ok": False, "exit": 2, "stack": stack, "aviso": f"no se puede calcular el diff: {e}"}
            if av:
                avisos.append(av)
            detalle["base"] = base
            cambiados = [os.path.relpath(os.path.join(groot, f), os.path.realpath(ruta)).replace("\\", "/")
                        for f in ficheros_cambiados(groot, base)]
            codigo = sorted({f for f in cambiados if es_codigo(f, stack)})
            porfichero, sin_datos = {}, []
            for f in codigo:
                p = _match_pct(f, files)
                if p is None:
                    sin_datos.append(f)
                else:
                    porfichero[f] = round(p, 2)
            detalle["ficheros"] = porfichero
            if sin_datos:
                avisos.append(f"sin datos de cobertura para: {', '.join(sin_datos)} (excluidos de la media)")
            pct = (sum(porfichero.values()) / len(porfichero)) if porfichero else None

    if pct is None:
        return {"ok": True, "exit": 0, "stack": stack, "detalle": detalle, "avisos": avisos + (
            [] if changed_only else []) + (["sin ficheros de código en el diff: nada que evaluar"] if changed_only and not avisos else [])}

    aprueba = pct >= minimo
    detalle["porcentaje"] = round(pct, 2)
    detalle["minimo"] = minimo
    return {"ok": aprueba, "exit": 0 if aprueba else 1, "stack": stack, "detalle": detalle, "avisos": avisos}


# --------------------------------------------------------------------- salida ----

def render_md(res):
    d = res.get("detalle", {})
    if not res.get("ok") and "detalle" not in res:
        return f"coverage-gate: {res.get('aviso', 'error')}"
    out = [f"# Gate de cobertura — {d.get('stack', '?')}", ""]
    out.append(f"- Informe: `{d.get('informe', '—')}`")
    out.append(f"- Cobertura global: {d.get('global', '—')}%")
    if d.get("modo") == "changed-only":
        out.append(f"- Modo: solo ficheros cambiados (base `{d.get('base', '—')}`)")
        for f, p in sorted(d.get("ficheros", {}).items()):
            out.append(f"  - `{f}`: {p}%")
    if "porcentaje" in d:
        veredicto = "✅ CUMPLE" if res["exit"] == 0 else "❌ NO CUMPLE"
        out.append(f"- Porcentaje evaluado: **{d['porcentaje']}%** (mínimo {d['minimo']}%) → {veredicto}")
    for a in res.get("avisos", []):
        out.append(f"- ⚠️ {a}")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("ruta")
    ap.add_argument("--min", type=float, default=80.0)
    ap.add_argument("--changed-only", action="store_true")
    ap.add_argument("--base", default=None,
                    help="ref base del diff (por defecto, el merge-base más reciente con main/master: la copia local y la "
                         "remota que sigue, o la de origin, ya descargadas; con otros remotos, pásala)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--runner", default=None, help="comando que sustituye al oficial del stack (tests)")
    args = ap.parse_args(argv)

    ruta = os.path.abspath(args.ruta)
    if not os.path.isdir(ruta):
        print(f"coverage-gate: ruta inexistente: {args.ruta}", file=sys.stderr)
        return 2

    res = evaluar(ruta, args.min, args.changed_only, args.base, args.runner)
    for a in res.get("avisos", []):
        avisar(a)
    if "aviso" in res:
        avisar(res["aviso"])
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(render_md(res))
    return res["exit"]


if __name__ == "__main__":
    sys.exit(main())
