"""Resolución de la raíz del plugin en las piezas (regla 5 de docs/CONVENTIONS.md).

Bug: `find … "$HOME/.claude" … | head -1` devolvía la primera coincidencia del disco: un temporal de
`~/.claude/jobs/`, la versión más antigua de la caché (`2.0.0` antes que `3.2.2`), un fixture de tests
(`tests/fixtures/…/bundle/agent-kits/shared`), el clon del marketplace o una copia `synced` vieja.
Ahora cada resolución usa primero `${CLAUDE_PLUGIN_ROOT}` (Claude Code lo sustituye en el contenido
de comandos, skills y agentes) y, si no existe, busca el MARCADOR `agent-kits/shared/ledger-lint.py`
—solo existe en un bundle real— raíz a raíz (proyecto, cachés del marketplace `daycry`, usuario),
cada raíz acotada a la disposición real con `-maxdepth 5` (deja fuera el clon del marketplace,
`synced/`, `.staging/`, `plugin-install-*`, `temp_git_*` y otros marketplaces), `jobs/` y
`worktrees/` excluidos bajo cada raíz, la versión más alta dentro de una caché y corte en la primera
raíz con resultado. Sin resultado, la ruta queda vacía.

Las instalaciones simuladas reproducen las de una máquina real con las tres CLIs.
"""
import os
import pathlib
import re
import shutil
import subprocess
import sys

import pytest

ROOT = pathlib.Path(os.environ.get("CA_RESOLUTION_ROOT") or pathlib.Path(__file__).resolve().parent.parent)
BASH = shutil.which("bash")
PWSH = shutil.which("pwsh") or shutil.which("powershell")
PIEZAS = ("commands", "skills", "agents", "agent-kits")
MARCADOR = pathlib.Path("agent-kits", "shared", "ledger-lint.py")
GENERADO = {   # copias del comando que lee cada runtime: (doctor, dev-cycle)
    "claude": (("commands", "doctor.md"), ("commands", "dev-cycle.md")),
    "codex": (("interop", "codex", "command-skills", "custom-agents-doctor", "references", "command.md"),
              ("interop", "codex", "command-skills", "custom-agents-dev-cycle", "references", "command.md")),
    "opencode": (("interop", "opencode", "commands", "doctor.md"), ("interop", "opencode", "commands", "dev-cycle.md")),
}
CACHE = {"claude": (".claude", "plugins", "cache", "daycry", "custom-agents"),
         "codex": (".codex", "plugins", "cache", "daycry", "custom-agents")}


def bundle(d):
    """Un bundle real: marcador + los ficheros que resuelven los tests."""
    for rel in (MARCADOR, pathlib.Path("agent-kits", "shared", "doctor.py"),
                pathlib.Path("agent-kits", "dev-cycle", "references", "phase2-planning.md")):
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        (d / rel).write_text("#\n", encoding="utf-8")
    return d


def maquina(home, runtimes=("claude",), versiones=("2.0.0", "10.1.0", "3.2.2")):
    """HOME con las instalaciones y los distractores que se ven en una máquina real."""
    bundle(home / ".claude" / "jobs" / "e1" / "mut")                       # mutante de revisión
    if "claude" in runtimes:
        for v in versiones:
            b = bundle(home.joinpath(*CACHE["claude"], v))
            fx = b / "tests" / "fixtures" / "panel-redesign" / "bundle" / "agent-kits" / "shared"
            fx.mkdir(parents=True)
            (fx / "native-roles.json").write_text("{}", encoding="utf-8")   # fixture sin marcador
        bundle(home / ".claude" / "plugins" / "marketplaces" / "daycry")   # clon del marketplace
        bundle(home / ".claude" / "plugins" / "cache" / "local" / "custom-agents" / "99.0.0")   # otro marketplace
        bundle(home / ".claude" / "plugins" / "cache" / "temp_git_17_x")   # clon temporal sobrante
        sync = home / ".claude" / "plugins" / "synced" / "a1_b2"
        bundle(sync / "custom-agents")                                     # copia sincronizada vieja
        bundle(sync / ".staging" / "1" / "custom-agents" / "unzip-x")
    if "codex" in runtimes:
        for v in versiones:
            bundle(home.joinpath(*CACHE["codex"], v))
        bundle(home / ".codex" / "plugins" / "cache" / "daycry" / "plugin-install-Tz" / "custom-agents" / "99.0.0")
        bundle(home / ".codex" / "plugins" / "custom-agents")              # fuente del instalador
    if "opencode" in runtimes:
        bundle(home / ".config" / "opencode")


def _env(home):
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_PLUGIN_ROOT", "SHAREDKIT")}
    env.update(HOME=str(home), USERPROFILE=str(home))
    return env


def _bash(runtime, tmp_path, *, plugin_root=None, proyecto=None, worktree=False):
    home, proj = tmp_path / "home", tmp_path / "proj"
    proj.mkdir(exist_ok=True)
    if proyecto:
        bundle(proj / proyecto)
    if worktree:   # worktree de Claude Code con su propia copia del bundle (otra rama)
        bundle(proj / ".claude" / "worktrees" / "feat" / ".claude")
        bundle(proj / ".claude" / "worktrees" / "feat")
    md = ROOT.joinpath(*GENERADO[runtime][0]).read_text(encoding="utf-8")
    linea = next(l.strip() for l in md.splitlines()
                 if 'DOC="$R/' in l or 'DOC="${R:+' in l or l.strip().startswith("DOC="))
    if plugin_root is not None:   # lo que hace Claude Code al cargar el comando
        linea = linea.replace("${CLAUDE_PLUGIN_ROOT}", str(plugin_root).replace("\\", "/"))
    r = subprocess.run([BASH, "-c", linea + '\nprintf "%s" "$DOC"'], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", cwd=str(proj), env=_env(home), timeout=120)
    return r.stdout.replace("\\", "/"), r.stderr


def _esperado(runtime, v="10.1.0"):
    return "/" + "/".join(CACHE[runtime]) + f"/{v}/agent-kits/shared/doctor.py"


@pytest.mark.skipif(not BASH, reason="sin bash")
def test_sin_raiz_sustituida_elige_la_cache_de_version_mas_alta(tmp_path):
    maquina(tmp_path / "home")
    ruta, err = _bash("claude", tmp_path)
    assert ruta.endswith(_esperado("claude")), ruta
    assert err == "", err   # sin `tail: write error` ni otros restos en stderr


@pytest.mark.skipif(not BASH, reason="sin bash")
def test_raiz_sustituida_gana_a_cualquier_otra_copia(tmp_path):
    maquina(tmp_path / "home")
    raiz = tmp_path / "home" / ".claude" / "plugins" / "cache" / "daycry" / "custom-agents" / "2.0.0"
    ruta, _ = _bash("claude", tmp_path, plugin_root=raiz, proyecto=".claude")
    assert ruta.endswith("/custom-agents/2.0.0/agent-kits/shared/doctor.py"), ruta


@pytest.mark.skipif(not BASH, reason="sin bash")
def test_sin_raiz_la_copia_del_proyecto_sigue_ganando(tmp_path):
    maquina(tmp_path / "home")
    ruta, _ = _bash("claude", tmp_path, proyecto=".claude")
    assert ruta.endswith("/proj/.claude/agent-kits/shared/doctor.py"), ruta


@pytest.mark.skipif(not BASH, reason="sin bash")
def test_sin_instalacion_la_ruta_queda_vacia(tmp_path):
    """Sin raíz sustituida ni instalación válida (solo clon del marketplace, synced y fixture), la ruta
    queda VACÍA: las comprobaciones de vacío de cada pieza (`/setup` 5-bis…) siguen avisando."""
    home = tmp_path / "home"
    bundle(home / ".claude" / "plugins" / "marketplaces" / "daycry")
    bundle(home / ".claude" / "plugins" / "synced" / "a1_b2" / "custom-agents")
    fx = home / ".claude" / "tests" / "fixtures" / "x" / "bundle" / "agent-kits" / "shared"
    fx.mkdir(parents=True)
    ruta, err = _bash("claude", tmp_path)
    assert ruta == "" and err == "", (ruta, err)


@pytest.mark.skipif(not BASH, reason="sin bash")
def test_un_worktree_bajo_el_proyecto_no_gana_a_su_copia(tmp_path):
    maquina(tmp_path / "home")
    ruta, _ = _bash("claude", tmp_path, proyecto=".claude", worktree=True)
    assert ruta.endswith("/proj/.claude/agent-kits/shared/doctor.py"), ruta


@pytest.mark.skipif(not BASH, reason="sin bash")
def test_proyecto_bajo_jobs_conserva_su_copia(tmp_path):
    """La exclusión de `jobs/` es relativa a cada raíz: un proyecto que vive bajo `~/.claude/jobs/` usa su copia."""
    home = tmp_path / "home"
    maquina(home)
    proj = home / ".claude" / "jobs" / "e2" / "proj"
    bundle(proj / ".claude")
    md = (ROOT / "commands" / "doctor.md").read_text(encoding="utf-8")
    linea = next(l.strip() for l in md.splitlines() if 'DOC="${R:+' in l)
    r = subprocess.run([BASH, "-c", linea + '\nprintf "%s" "$DOC"'], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", cwd=str(proj), env=_env(home), timeout=120)
    assert r.stdout.replace("\\", "/").endswith("/jobs/e2/proj/.claude/agent-kits/shared/doctor.py"), r.stdout


PROPIO = ("skills/quick-implement/SKILL.md", "skills/adversarial-review/SKILL.md", "skills/tdd/SKILL.md",
          "skills/unit-tests/SKILL.md", "skills/api-contract/SKILL.md", "skills/code-health/SKILL.md",
          "skills/dependency-upgrade/SKILL.md", "commands/dev-cycle.md")


@pytest.mark.skipif(not BASH, reason="sin bash")
def test_en_el_propio_repo_gana_la_copia_de_trabajo(tmp_path):
    """Las piezas que se usan al desarrollar el plugin prefieren el repo propio (como `"$PWD/commands"` en master)."""
    home, proj = tmp_path / "home", tmp_path / "repo"
    maquina(home)
    bundle(proj)
    (proj / "commands").mkdir()
    (proj / "commands" / "dev-cycle.md").write_text("#\n", encoding="utf-8")
    md = (ROOT / "skills" / "quick-implement" / "SKILL.md").read_text(encoding="utf-8")
    linea = next(l.strip().lstrip("> ") for l in md.splitlines() if "DEVCYCLE=" in l and "M=agent-kits" in l)
    r = subprocess.run([BASH, "-c", linea + '\nprintf "%s" "$DEVCYCLE"'], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", cwd=str(proj), env=_env(home), timeout=120)
    assert r.stdout.replace("\\", "/").endswith("/repo/commands/dev-cycle.md"), r.stdout
    for rel in PROPIO:
        assert '[ -f "$PWD/$M" ] && R="$PWD"' in (ROOT / rel).read_text(encoding="utf-8"), rel


@pytest.mark.skipif(not BASH, reason="sin bash")
def test_las_raices_no_se_mezclan_al_ordenar_versiones(tmp_path):
    """Con OpenCode y Codex instalados, la pieza canónica (Claude Code) usa la caché de Claude."""
    maquina(tmp_path / "home", runtimes=("claude", "codex", "opencode"))
    ruta, _ = _bash("claude", tmp_path)
    assert ruta.endswith(_esperado("claude")), ruta


@pytest.mark.skipif(not BASH, reason="sin bash")
def test_codex_usa_su_cache_y_nunca_plugin_install(tmp_path):
    maquina(tmp_path / "home", runtimes=("claude", "codex", "opencode"))
    ruta, _ = _bash("codex", tmp_path)
    assert ruta.endswith(_esperado("codex")), ruta


@pytest.mark.skipif(not BASH, reason="sin bash")
def test_opencode_usa_su_instalacion_global(tmp_path):
    maquina(tmp_path / "home", runtimes=("claude", "codex", "opencode"))
    ruta, _ = _bash("opencode", tmp_path)
    assert ruta.endswith("/home/.config/opencode/agent-kits/shared/doctor.py"), ruta


@pytest.mark.skipif(not PWSH, reason="sin PowerShell")
@pytest.mark.parametrize("runtime", ["claude", "codex", "opencode"])
def test_receta_powershell_de_dev_cycle_usa_la_instalacion_de_su_runtime(tmp_path, runtime):
    """La receta PowerShell de `/dev-cycle` (Codex en Windows) tenía el mismo `Select-Object -First 1`."""
    home, proj = tmp_path / "home", tmp_path / "proj"
    proj.mkdir()
    maquina(home, runtimes=("claude", "codex", "opencode"))
    md = ROOT.joinpath(*GENERADO[runtime][1]).read_text(encoding="utf-8")
    receta = re.search(r"```powershell\n(.*?)\n```", md, re.S)[1]
    r = subprocess.run([PWSH, "-NoProfile", "-NonInteractive", "-Command", receta + "\nWrite-Output $DevCycleKit"],
                       cwd=str(proj), capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=180, env=_env(home))
    assert r.returncode == 0 and r.stderr == "", r.stderr
    ruta = r.stdout.strip().replace("\\", "/")
    esperado = ("/home/.config/opencode" if runtime == "opencode"
                else "/" + "/".join(CACHE[runtime]) + "/10.1.0") + "/agent-kits/dev-cycle"
    assert ruta.endswith(esperado), ruta


# Una resolución con `find` sobre las raíces del proyecto/usuario: la forma vieja (`$(find "$PWD/.claude" …`)
# o el bucle actual (`for r in "$PWD"/.{claude,…} …; do find "$r" …`).
VIEJA_RE = re.compile(r"\$\(find \"\$PWD/\.claude\"[^\n]*?-path '\*((?:agent-kits|skills|statusline|hooks|commands)/[^']+)'")
BUCLE = 'for r in "$PWD"/.{claude,'
CONTRATO = ('R="${CLAUDE_PLUGIN_ROOT}"; M=agent-kits/shared/ledger-lint.py;', '[ -f "$R/$M" ] ||',
            "/plugins/cache/daycry", '-maxdepth 5 -path "*/$M"', '! -path "$r/jobs/*"', '! -path "$r/worktrees/*"',
            "| sort -V | tail -1 | grep . && break", 'R="${R%/$M}"')


def test_toda_resolucion_del_plugin_usa_la_raiz_por_marcador():
    malas, vistas = [], 0
    for d in PIEZAS:
        for p in sorted((ROOT / d).rglob("*.md")):
            for n, linea in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
                if VIEJA_RE.search(linea):
                    malas.append(f"{p.relative_to(ROOT)}:{n} (forma vieja)")
                for _ in range(linea.count(BUCLE)):
                    vistas += 1
                    if not all(c in linea for c in CONTRATO):
                        malas.append(f"{p.relative_to(ROOT)}:{n} (bucle sin el contrato completo)")
    # plugin-audit-2 T-17: una receta por agente/comando (eran 33 en 18 piezas) deja 51 resoluciones.
    # auditoria-astra T-10: 6 recetas duplicadas en la misma skill o referencia se funden y el README del kit
    # cita kit-resolution.md en vez de copiarla (44 con la del propio fragmento).
    assert vistas >= 40, f"solo {vistas} resoluciones reconocidas: ¿cambió la forma y el test mira en vacío?"
    assert not malas, malas


@pytest.mark.skipif(not BASH, reason="sin bash")
def test_paquete_portable_resuelve_sus_propios_kits(tmp_path):
    """`export-skills.py` reescribe el bucle de raíces a `${PORTABLE_ROOT:-.}`: la resolución de una
    skill exportada encuentra el kit DEL PAQUETE y el `--check` no deja raíces colgando."""
    out = tmp_path / "pkg"
    script = str(ROOT / "scripts" / "export-skills.py")
    r = subprocess.run([sys.executable, script, "--out", str(out), "--format", "claude", "--quiet"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    assert r.returncode == 0, r.stderr
    chk = subprocess.run([sys.executable, script, "--check", str(out)], capture_output=True, text=True,
                         encoding="utf-8", errors="replace", timeout=300)
    assert chk.returncode == 0, chk.stdout + chk.stderr
    md = (out / "skills" / "adversarial-review" / "SKILL.md").read_text(encoding="utf-8")
    linea = next(l.strip() for l in md.splitlines() if 'SHAREDKIT="${R:+$R/' in l)
    assert 'for r in "${PORTABLE_ROOT:-.}"; do' in linea, linea
    env = _env(tmp_path / "home")
    env["PORTABLE_ROOT"] = str(out)
    res = subprocess.run([BASH, "-c", linea + '\nprintf "%s" "$SHAREDKIT"'], capture_output=True, text=True,
                         encoding="utf-8", errors="replace", cwd=str(tmp_path), env=env, timeout=60)
    assert res.stdout.replace("\\", "/").endswith("/pkg/agent-kits/shared"), (res.stdout, res.stderr)


@pytest.mark.skipif(not PWSH, reason="sin PowerShell")
def test_receta_powershell_sin_instalacion_deja_la_ruta_vacia(tmp_path):
    """Sin coincidencias, `$DevCycleKit` queda vacío (antes `$r` del bucle pisaba `$R`: PowerShell no
    distingue mayúsculas y salía una ruta con aspecto válido)."""
    home, proj = tmp_path / "home", tmp_path / "proj"
    proj.mkdir()
    bundle(home / ".claude" / "plugins" / "marketplaces" / "daycry")
    md = (ROOT / "commands" / "dev-cycle.md").read_text(encoding="utf-8")
    receta = re.search(r"```powershell\n(.*?)\n```", md, re.S)[1]
    r = subprocess.run([PWSH, "-NoProfile", "-NonInteractive", "-Command", receta + '\nWrite-Output "[$DevCycleKit]"'],
                       cwd=str(proj), capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=180, env=_env(home))
    assert r.returncode == 0 and r.stderr == "", r.stderr
    assert r.stdout.strip() == "[]", r.stdout


# plugin-audit-2 T-17: la receta única de cada agente y comando resuelve SIN `CLAUDE_PLUGIN_ROOT` (solo
# Claude Code la define) en Codex y OpenCode, y todas las variables que define apuntan al mismo bundle.
RECETA_UNICA = re.compile(r'\b([A-Z][A-Z_]*)="\$\{R:\+\$R/[^"]+\}"')


def _recetas_de_piezas():
    for d in ("agents", "commands"):
        for p in sorted((ROOT / d).glob("*.md")):
            linea = next((l for l in p.read_text(encoding="utf-8").splitlines()
                          if "M=agent-kits/shared/ledger-lint.py" in l), None)
            if linea:
                cuerpo = linea[linea.index('R="${CLAUDE_PLUGIN_ROOT}"'):]
                cuerpo = re.split(r'`|\s+#\s', cuerpo, maxsplit=1)[0].rstrip()
                yield f"{d}/{p.name}", cuerpo, RECETA_UNICA.findall(cuerpo)


@pytest.mark.skipif(not BASH, reason="sin bash")
@pytest.mark.parametrize("runtime", ["codex", "opencode"])
def test_receta_unica_de_cada_pieza_resuelve_sin_claude_plugin_root(tmp_path, runtime):
    home, proj = tmp_path / "home", tmp_path / "proj"
    proj.mkdir()
    maquina(home, runtimes=(runtime,))
    raiz = ("/home/.config/opencode" if runtime == "opencode"
            else "/" + "/".join(CACHE["codex"]) + "/10.1.0")
    recetas = list(_recetas_de_piezas())
    assert len(recetas) >= 19, recetas
    script = []
    for nombre, cuerpo, variables in recetas:
        assert variables, nombre
        eco = '"' + " ".join(f"{v}=${{{v}}}" for v in variables) + '"'
        script.append(f'( unset SHAREDKIT; {cuerpo}\nprintf "%s|%s\\n" "{nombre}" {eco} )')
    env = _env(home)
    env.pop("SHAREDKIT", None)
    # Por stdin: en Windows, un `-c` con ~20 recetas llega troceado a bash (línea de órdenes de MSYS).
    r = subprocess.run([BASH, "-s"], input="\n".join(script) + "\n", capture_output=True, text=True,
                       encoding="utf-8", errors="replace", cwd=str(proj), env=env, timeout=300)
    assert r.stderr == "", r.stderr
    vistas = {}
    for fila in r.stdout.replace("\\", "/").splitlines():
        nombre, _, resto = fila.partition("|")
        vistas[nombre] = resto
    assert set(vistas) == {n for n, _, _ in recetas}, r.stdout
    for nombre, _, variables in recetas:
        for v in variables:
            valor = re.search(rf"(?:^| ){v}=(\S*)", vistas[nombre])[1]
            assert raiz + "/" in valor, (nombre, v, valor)


# auditoria-astra T-10 (hallazgo 21): un único preámbulo de resolución de kits, el de
# `agent-kits/shared/kit-resolution.md`. Antes solo los agentes consultaban `SHAREDKIT` (la línea
# `Kit activo: SHAREDKIT='…'` del hook, la única línea de kit válida); estas 33 recetas iban directas al
# `find` y, con el bundle en un directorio propio y sin `CLAUDE_PLUGIN_ROOT`, no lo encontraban o
# elegían otra instalación.
FRAGMENTO = ROOT / "agent-kits" / "shared" / "kit-resolution.md"
INVENTARIO = (
    "agent-kits/dev-cycle/references/phase3-subagents.md", "agent-kits/evaluator/references/code-health.md",
    "agent-kits/shared/README.md", "agent-kits/shared/knowledge-check-governed.md",
    "commands/dev-cycle.md", "commands/doctor.md", "commands/pm-backlog.md", "commands/pm-cycle.md",
    "commands/retro.md", "commands/roadmap-brief.md", "commands/roadmap-status.md", "commands/setup.md",
    "commands/work-resume.md",
    "skills/adversarial-review/SKILL.md", "skills/api-contract/SKILL.md", "skills/changelog-sync/SKILL.md",
    "skills/code-health/SKILL.md", "skills/debug-root-cause/SKILL.md", "skills/dependency-upgrade/SKILL.md",
    "skills/knowledge-services/SKILL.md", "skills/quick-implement/SKILL.md", "skills/roadmap-dashboard/SKILL.md",
    "skills/tdd/SKILL.md", "skills/to-pdf/SKILL.md", "skills/unit-tests/SKILL.md",
    "skills/confluence-publish/references/publish-and-sync.md", "skills/confluence-publish/references/pull.md",
    "skills/confluence-publish/references/wizard.md",
    "skills/jira-sync/references/create-and-writeback.md", "skills/jira-sync/references/destination-and-types.md",
    "skills/jira-sync/references/progress-sync.md", "skills/jira-sync/references/review-publish.md",
    "skills/project-extensions/references/verify-inventory.md",
)
# Documentación del kit que, en vez de copiar la receta, cita la fuente única en una línea.
PUNTERO = ("agent-kits/shared/README.md",)
CON_RECETA = tuple(r for r in INVENTARIO if r not in PUNTERO)
INICIO = 'R="${CLAUDE_PLUGIN_ROOT}"; M=agent-kits/shared/ledger-lint.py;'


def _preambulo():
    """El preámbulo canónico: la receta del bloque bash de `kit-resolution.md`, hasta el `find`."""
    assert FRAGMENTO.is_file(), "falta la fuente única agent-kits/shared/kit-resolution.md"
    texto = FRAGMENTO.read_text(encoding="utf-8")
    linea = next((l.strip() for l in texto.splitlines() if l.strip().startswith(INICIO) and BUCLE in l), None)
    assert linea, "kit-resolution.md no trae la receta completa"
    preambulo = linea.split(' [ -f "$R/$M" ] ||', 1)[0]
    assert 'case "$SHAREDKIT" in /*|?:*)' in preambulo, preambulo
    return preambulo


def _kit_propio(tmp_path):
    """Un bundle fuera de las seis raíces y la ruta de su `agent-kits/shared`, como la inyecta el hook."""
    propio = bundle(tmp_path / "mis-kits" / "custom-agents")
    (propio / "commands").mkdir()
    (propio / "commands" / "dev-cycle.md").write_text("#\n", encoding="utf-8")
    return propio, str(propio / "agent-kits" / "shared").replace("\\", "/")


def _recetas_del_inventario():
    """(fichero:línea, cuerpo ejecutable, variables) de cada receta de las 33 piezas del inventario."""
    for rel in CON_RECETA:
        for n, l in enumerate((ROOT / rel).read_text(encoding="utf-8").splitlines(), 1):
            if BUCLE not in l:
                continue
            cuerpo = l[l.index('R="${CLAUDE_PLUGIN_ROOT}"'):]
            cuerpo = re.split(r'`|\s+#\s', cuerpo, maxsplit=1)[0]
            cuerpo = cuerpo[:list(RECETA_UNICA.finditer(cuerpo))[-1].end()]   # solo la receta, sin el comando que sigue
            yield f"{rel}:{n}", cuerpo, RECETA_UNICA.findall(cuerpo)


def test_toda_receta_usa_el_preambulo_unico():
    """Toda resolución del plugin (las 33 recetas del inventario, los agentes y cualquier receta nueva)
    empieza por el preámbulo de `kit-resolution.md`: `CLAUDE_PLUGIN_ROOT` → `SHAREDKIT` → `find`."""
    preambulo = _preambulo()
    con_receta, malas = set(), []
    for d in PIEZAS:
        for p in sorted((ROOT / d).rglob("*.md")):
            rel = p.relative_to(ROOT).as_posix()
            for n, linea in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
                if BUCLE in linea:
                    con_receta.add(rel)
                    if preambulo not in linea:
                        malas.append(f"{rel}:{n}")
    assert not malas, f"recetas que resuelven el kit sin el preámbulo de kit-resolution.md: {malas}"
    assert set(CON_RECETA) <= con_receta, sorted(set(CON_RECETA) - con_receta)
    for rel in PUNTERO:
        assert rel not in con_receta and "kit-resolution.md" in (ROOT / rel).read_text(encoding="utf-8"), rel


@pytest.mark.skipif(not BASH, reason="sin bash")
def test_sharedkit_antes_de_find_en_quick_implement(tmp_path):
    """El caso del hallazgo: bundle en un directorio propio, sin `CLAUDE_PLUGIN_ROOT` ni copia en las raíces.
    Antes la receta de `quick-implement` dejaba `DEVCYCLE` vacío (instalación parcial y ciclo detenido)."""
    home, proj = tmp_path / "home", tmp_path / "proj"
    home.mkdir()
    proj.mkdir()
    _, kit = _kit_propio(tmp_path)
    md = (ROOT / "skills" / "quick-implement" / "SKILL.md").read_text(encoding="utf-8")
    linea = next(l.strip().lstrip("> ") for l in md.splitlines() if "DEVCYCLE=" in l and "M=agent-kits" in l)
    env = _env(home)
    env["SHAREDKIT"] = kit
    r = subprocess.run([BASH, "-c", linea + '\nprintf "%s" "$DEVCYCLE"'], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", cwd=str(proj), env=env, timeout=120)
    assert r.stdout.replace("\\", "/").endswith("/mis-kits/custom-agents/commands/dev-cycle.md"), (r.stdout, r.stderr)


@pytest.mark.skipif(not BASH, reason="sin bash")
def test_sharedkit_antes_de_find_en_cada_receta_del_inventario(tmp_path):
    """Con `SHAREDKIT` absoluto y válido, cada receta del inventario resuelve TODAS sus variables desde el kit
    inyectado aunque el `find` encontrase otra instalación (las cachés 10.1.0 de la máquina simulada)."""
    home, proj = tmp_path / "home", tmp_path / "proj"
    proj.mkdir()
    maquina(home, runtimes=("claude", "codex", "opencode"))
    _, kit = _kit_propio(tmp_path)
    recetas = list(_recetas_del_inventario())
    assert {n.rsplit(":", 1)[0] for n, _, _ in recetas} == set(CON_RECETA), recetas
    script = []
    for nombre, cuerpo, variables in recetas:
        assert variables, nombre
        eco = '"' + " ".join(f"{v}=${{{v}}}" for v in variables) + '"'
        script.append(f'( {cuerpo}\nprintf "%s|%s\\n" "{nombre}" {eco} )')
    env = _env(home)
    env["SHAREDKIT"] = kit
    # Por stdin: en Windows, un `-c` con muchas recetas llega troceado a bash (línea de órdenes de MSYS).
    r = subprocess.run([BASH, "-s"], input="\n".join(script) + "\n", capture_output=True, text=True,
                       encoding="utf-8", errors="replace", cwd=str(proj), env=env, timeout=300)
    assert r.stderr == "", r.stderr
    vistas = dict(f.partition("|")[::2] for f in r.stdout.replace("\\", "/").splitlines())
    assert set(vistas) == {n for n, _, _ in recetas}, r.stdout
    malas = [(nombre, v, vistas[nombre]) for nombre, _, variables in recetas for v in variables
             if "/mis-kits/custom-agents/" not in re.search(rf"(?:^| ){v}=(\S*)", vistas[nombre])[1]]
    assert not malas, malas


@pytest.mark.skipif(not BASH, reason="sin bash")
@pytest.mark.parametrize("runtime", ["claude", "codex", "opencode"])
def test_sharedkit_antes_de_find_en_el_comando_de_cada_runtime(tmp_path, runtime):
    """El comando que lee cada runtime (el de Claude Code y los generados para Codex y OpenCode) usa antes
    el kit inyectado y, sin él, conserva sus raíces."""
    home, proj = tmp_path / "home", tmp_path / "proj"
    proj.mkdir()
    maquina(home, runtimes=("claude", "codex", "opencode"))
    _, kit = _kit_propio(tmp_path)
    md = ROOT.joinpath(*GENERADO[runtime][0]).read_text(encoding="utf-8")
    linea = next(l.strip() for l in md.splitlines() if 'DOC="${R:+' in l)
    env = _env(home)
    env["SHAREDKIT"] = kit
    con = subprocess.run([BASH, "-c", linea + '\nprintf "%s" "$DOC"'], capture_output=True, text=True,
                         encoding="utf-8", errors="replace", cwd=str(proj), env=env, timeout=120)
    assert con.stdout.replace("\\", "/").endswith("/mis-kits/custom-agents/agent-kits/shared/doctor.py"), con.stdout
    sin = subprocess.run([BASH, "-c", linea + '\nprintf "%s" "$DOC"'], capture_output=True, text=True,
                         encoding="utf-8", errors="replace", cwd=str(proj), env=_env(home), timeout=120)
    propia = "/home/.config/opencode/agent-kits/shared/doctor.py" if runtime == "opencode" else _esperado(runtime)
    assert sin.stdout.replace("\\", "/").endswith(propia), sin.stdout


@pytest.mark.skipif(not BASH, reason="sin bash")
def test_un_sharedkit_relativo_no_desplaza_al_find(tmp_path):
    """Solo cuenta un `SHAREDKIT` absoluto: uno relativo (texto del consumidor) no elige el kit."""
    home, proj = tmp_path / "home", tmp_path / "proj"
    bundle(proj / "falso")
    maquina(home)
    md = (ROOT / "skills" / "roadmap-dashboard" / "SKILL.md").read_text(encoding="utf-8")
    linea = next(l.strip() for l in md.splitlines() if 'DASHKIT="${R:+' in l)
    env = _env(home)
    env["SHAREDKIT"] = "falso/agent-kits/shared"
    r = subprocess.run([BASH, "-c", linea + '\nprintf "%s" "$DASHKIT"'], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", cwd=str(proj), env=env, timeout=120)
    ruta = r.stdout.replace("\\", "/")
    assert "/" + "/".join(CACHE["claude"]) + "/10.1.0/skills/roadmap-dashboard/" in ruta, ruta


@pytest.mark.skipif(not PWSH, reason="sin PowerShell")
@pytest.mark.parametrize("runtime", ["claude", "codex", "opencode"])
def test_sharedkit_antes_de_find_en_la_receta_powershell(tmp_path, runtime):
    """La receta PowerShell de `/dev-cycle` (Codex en Windows) aplica la misma precedencia."""
    home, proj = tmp_path / "home", tmp_path / "proj"
    proj.mkdir()
    maquina(home, runtimes=("claude", "codex", "opencode"))
    _, kit = _kit_propio(tmp_path)
    md = ROOT.joinpath(*GENERADO[runtime][1]).read_text(encoding="utf-8")
    receta = re.search(r"```powershell\n(.*?)\n```", md, re.S)[1]
    r = subprocess.run([PWSH, "-NoProfile", "-NonInteractive", "-Command",
                        "$SHAREDKIT = '" + kit.replace("'", "''") + "'\n" + receta + "\nWrite-Output $DevCycleKit"],
                       cwd=str(proj), capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=180, env=_env(home))
    assert r.returncode == 0 and r.stderr == "", r.stderr
    assert r.stdout.strip().replace("\\", "/").endswith("/mis-kits/custom-agents/agent-kits/dev-cycle"), r.stdout
