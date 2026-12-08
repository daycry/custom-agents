"""Las piezas fusionadas conservan su contenido en su nuevo hogar y dejan de existir por nombre.

`llm-pipeline` y `data-collection` pasan a referencias de `backend-practices`, `confluence-pull` a
modo pull de `confluence-publish` y `/roadmap-metrics` a `/roadmap-status --metrics`. La foto de
lo retirado (`tests/fixtures/merged-pieces.json`: cada párrafo del cuerpo de más de 40 caracteres y
los disparadores entrecomillados de su `description`) se tomó ANTES de fusionar: ningún párrafo se
pierde salvo los reescritos que declara `REWORDED` con su motivo, y cada disparador pasa a la
`description` de su heredera.
"""
import importlib.util
import json
from pathlib import Path
import re
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "tests/fixtures/merged-pieces.json"
HOMES = {"skill:backend-practices": ["skills/backend-practices"],
         "skill:confluence-publish": ["skills/confluence-publish"],
         "command:roadmap-status": ["commands/roadmap-status.md"]}
RETIRED_PATHS = ("skills/llm-pipeline", "skills/data-collection", "skills/confluence-pull",
                 "commands/roadmap-metrics.md", "evals/cases/skill-llm-pipeline.json",
                 "evals/cases/skill-data-collection.json", "evals/cases/skill-confluence-pull.json",
                 "evals/cases/command-roadmap-metrics.json")
_PIPELINES = "data-collection citaba la skill hermana; ahora es una referencia hermana de backend-practices"
# Cambios declarados: (patrón regex del texto antiguo, texto nuevo, motivo). Los destinos de los enlaces
# se comparan vacíos (`](…)` → `]()`): mover un fichero cambia la ruta, no el texto que se lee.
REWORDED = (
    (re.escape("`llm-pipeline` puede guiar"), "[Pipelines LLM]() puede guiar", _PIPELINES),
    (re.escape("de la skill `llm-pipeline`"), "de [pipelines LLM]()", _PIPELINES),
    (re.escape("# confluence-pull — traer"), "# Modo pull de confluence-publish — traer",
     "el título nombra el modo de confluence-publish, no la skill retirada"),
    (re.escape("entrada de `confluence-pull`"), "entrada del modo pull", "confluence-pull ya no existe como skill"),
    (re.escape("# /roadmap-metrics — real vs estimado"), "## Modo `--metrics` — real vs estimado",
     "el comando retirado es ahora un modo de /roadmap-status"),
    (re.escape("## Pasos 1. Fija la raíz (`docs/roadmap` por defecto, o **$ARGUMENTS**). 2. Localiza el generador "
               "de la skill **`roadmap-dashboard`** y ejecútalo en modo métricas:"),
     "### Pasos del modo `--metrics` 1. Fija la raíz (`docs/roadmap` por defecto, o la ruta que acompañe a "
     "`--metrics` en **$ARGUMENTS**). 2. Localiza el generador de la skill **`roadmap-dashboard`** con la receta "
     "del paso 2 de «Pasos» (una sola receta por comando) y ejecútalo en modo métricas en lugar de su bloque `if`:",
     "la raíz va detrás de --metrics y el comando reutiliza su única receta del kit (una por pieza)"),
    (r"```bash R=.*--metrics-md docs/roadmap/metrics\.md ```",
     '`python3 "$DASH" --root docs/roadmap --metrics-md docs/roadmap/metrics.md`',
     "misma orden del generador; la receta que localiza el kit es la única del comando (tests/test_recipe_once.py)"),
    (re.escape("## Notas -"), "### Notas del modo `--metrics` -", "las notas pasan a ser las del modo"),
    (re.escape('propios cálculos de ruta: ```bash R="${CLAUDE_PLUGIN_ROOT}"; M=agent-kits/shared/ledger-lint.py; [ -f'),
     'propios cálculos de ruta: Resuelve aquí también `DASH`, que el Paso 5 reutiliza como ruta absoluta (las '
     'variables no sobreviven entre llamadas de Bash). ```bash R="${CLAUDE_PLUGIN_ROOT}"; '
     'M=agent-kits/shared/ledger-lint.py; case "$SHAREDKIT" in /*|?:*) R="${R:-${SHAREDKIT%/*/*}}";; esac; [ -f',
     "auditoria-astra T-10: preámbulo único de kit-resolution.md, que respeta SHAREDKIT y resuelve DASH una vez"),
    (re.escape('confluence-scope.py}" python3 "$SCOPE" --map'),
     'confluence-scope.py}" DASH="${R:+$R/skills/roadmap-dashboard/scripts/build_dashboard.py}" '
     'python3 "$SCOPE" --map',
     "auditoria-astra T-10: el Paso 1 resuelve también DASH para no repetir la receta en el Paso 5"),
    (r'(\(el panel HTML local lo exporta `/roadmap-status`\): ```bash )R=.*?build_dashboard\.py\}" (\[ -d docs/roadmap \])',
     '(el panel HTML local lo exporta `/roadmap-status`): ```bash [ -d docs/roadmap ]',
     "auditoria-astra T-10: una sola receta por pieza; el Paso 5 reutiliza el DASH absoluto del Paso 1"),
)


def _norm(text):
    return re.sub(r"\s+", " ", text).strip()


def _folded(text):
    text = unicodedata.normalize("NFKD", text.lower())
    return _norm("".join(c for c in text if not unicodedata.combining(c)))


def _unlinked(text):
    return re.sub(r"\]\([^)]*\)", "]()", text)


def _snapshot():
    return json.loads(SNAPSHOT.read_text(encoding="utf-8"))


def _corpus(home):
    files = []
    for rel in HOMES[home]:
        path = ROOT / rel
        files += sorted(path.rglob("*.md")) if path.is_dir() else [path]
    return _unlinked(_norm(" ".join(f.read_text(encoding="utf-8") for f in files)))


def _description(target):
    kind, name = target.split(":")
    path = ROOT / ("skills/%s/SKILL.md" % name if kind == "skill" else "commands/%s.md" % name)
    frontmatter = path.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n---\n", 1)[0]
    return _folded(re.search(r"(?ms)^description:(.*?)(?=^\S|\Z)", frontmatter).group(1))


def test_every_paragraph_of_a_merged_piece_lives_on_in_its_heir():
    used = set()
    for piece, row in _snapshot().items():
        corpus = _corpus(row["heir"])
        lost = []
        for paragraph in map(_unlinked, row["paragraphs"]):
            if paragraph in corpus:
                continue
            reworded = paragraph
            for index, (pattern, new, _reason) in enumerate(REWORDED):
                if re.search(pattern, reworded):
                    reworded = re.sub(pattern, lambda _m, new=new: new, reworded)
                    used.add(index)
            if reworded not in corpus:
                lost.append(paragraph)
        assert not lost, (piece, lost)
    assert used == set(range(len(REWORDED))), "regla de REWORDED sin uso: quítala"
    assert all(reason for _pattern, _new, reason in REWORDED)


def test_heirs_inherit_the_triggers_of_the_merged_pieces_within_the_size_limit():
    for piece, row in _snapshot().items():
        description = _description(row["heir"])
        for trigger in row["triggers"]:
            assert _folded(trigger) in description, (piece, trigger)
    for heir in HOMES:
        assert len(_description(heir)) <= 1024, heir


def test_merged_pieces_no_longer_exist_by_name():
    for rel in RETIRED_PATHS:
        assert not (ROOT / rel).exists(), rel
    spec = importlib.util.spec_from_file_location("merged_export", ROOT / "scripts/export-interop.py")
    exporter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(exporter)
    plan = exporter.generar(str(ROOT))
    for retired in ("roadmap-metrics", "llm-pipeline", "data-collection", "confluence-pull"):
        assert not [p for p in plan if re.search(r"(^|/)(custom-agents-)?%s(\.md|\.toml|/|$)" % retired, p)], retired
    status = plan["interop/codex/command-skills/custom-agents-roadmap-status/references/command.md"]
    assert "--metrics" in status and "docs/roadmap/metrics.md" in status
    assert "--metrics" in plan["interop/opencode/commands/roadmap-status.md"]


def test_the_metrics_mode_runs_the_same_generator_as_the_retired_command():
    body = (ROOT / "commands/roadmap-status.md").read_text(encoding="utf-8")
    assert "--metrics-md docs/roadmap/metrics.md" in body
    assert "argument-hint" in body and "--metrics" in body.split("---", 2)[1]


RETIRED_NAMES = re.compile(r"llm-pipeline|data-collection|confluence-pull|roadmap-metrics")
# Registros fechados (se conservan como se escribieron) y la foto/prueba de esta fusión.
HISTORY = ("docs/roadmap/", "docs/knowledge/", "CHANGELOG.md", "CHANGELOG.es.md",
           "tests/fixtures/ledger-copies/",   # copias literales de docs/roadmap/ (auditoria-astra T-12)
           "tests/fixtures/merged-pieces.json", "tests/test_merged_pieces_keep_their_content.py")


def _live_files():
    import subprocess
    out = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                         capture_output=True, check=True, timeout=60).stdout
    return sorted({r.decode("utf-8", "replace") for r in out.split(b"\0") if r})


def test_no_live_file_names_a_merged_piece():
    live = [rel for rel in _live_files() if not rel.startswith(".claude/")
            and not any(rel == h or (h.endswith("/") and rel.startswith(h)) for h in HISTORY)]
    assert len(live) > 100
    named = []
    for rel in live:
        try:
            text = (ROOT / rel).read_bytes().decode("utf-8", "replace")
        except OSError:
            continue
        if RETIRED_NAMES.search(text):
            named.append(rel)
    assert named == [], named
