"""Lite changes execution cost while retaining every quality gate."""
import importlib.util
import json
import re
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
SHARED = ROOT / "agent-kits/shared"


def profile_module():
    spec = importlib.util.spec_from_file_location("lite_profile_test", SHARED / "execution-profile.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def config(project, data):
    (project / ".claude").mkdir(exist_ok=True)
    path = project / ".claude/dev.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_normal_defaults_and_explicit_lite_effective_flags(tmp_path):
    module = profile_module()
    normal = module.resolve(tmp_path)
    assert normal["perfil"] == "normal" and normal["brief_max_chars"] == 10000
    assert normal["subagentes"] is False and normal["blocked"] is False
    config(tmp_path, {"perfil": "lite", "subagentes": True, "paralelismo": True,
                      "tdd": True, "worktree": True})
    lite = module.resolve(tmp_path)
    assert lite["perfil"] == "lite" and lite["brief_max_chars"] == 6000
    assert lite["subagentes"] is True and lite["paralelismo"] is False
    assert lite["tdd"] is True and lite["worktree"] is True
    assert lite["reviewers"] == "fresh_sequential"
    assert lite["qa_gate"] is True and lite["review_required"] is True
    assert lite["writer_required"] is True and lite["blocked"] is False


@pytest.mark.parametrize("perfil", ["small", "LITE", True, [], None])
def test_invalid_declared_profile_blocks_without_guessing(tmp_path, perfil):
    config(tmp_path, {"perfil": perfil})
    row = profile_module().resolve(tmp_path)
    assert row["blocked"] and row["warnings"]


def test_partial_bundle_blocks_lite_but_preserves_normal_fallback(tmp_path):
    partial = tmp_path / "partial"
    partial.mkdir()
    module = profile_module()
    config(tmp_path, {"perfil": "lite"})
    assert module.resolve(tmp_path, shared_dir=partial)["blocked"]
    config(tmp_path, {"perfil": "normal"})
    normal = module.resolve(tmp_path, shared_dir=partial)
    assert not normal["blocked"] and normal["warnings"]


def brief_fixture(project, payload=""):
    folder = project / "docs/roadmap/fixture"
    folder.mkdir(parents=True)
    (folder / "tasks.md").write_text("""# Tasks
## Fase 1 — Fixture
### T-01 — Implement
- **Estado**: en-progreso
- **Verificación**: python verify.py → exit 0
**Criterios de aceptación**
- [ ] Keep this entire criterion.
""" + payload, encoding="utf-8")
    return folder


def run_brief(folder):
    return subprocess.run([sys.executable, str(SHARED / "task-brief.py"), str(folder), "T-01",
                           "--sin-lint", "--constitucion", str(folder / "absent.md"),
                           "--extensions-project-only"], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=30)


def test_lite_brief_preserves_contract_tdd_and_budget(tmp_path):
    config(tmp_path, {"perfil": "lite", "tdd": True})
    result = run_brief(brief_fixture(tmp_path))
    assert result.returncode == 0, result.stderr
    assert "## Perfil lite" in result.stdout
    assert len(result.stdout) <= 6000
    for value in ("Keep this entire criterion.", "python verify.py", "TDD", "RED:",
                  "DONE_WITH_CONCERNS", "NEEDS_CONTEXT", "BLOCKED", "ledger-write.py", "lite"):
        assert value in result.stdout


def test_lite_overflow_emits_no_partial_dispatch(tmp_path):
    config(tmp_path, {"perfil": "lite"})
    payload = "\n- [ ] " + "Mandatory criterion " * 500 + "END-CRITERION\n"
    result = run_brief(brief_fixture(tmp_path, payload))
    assert result.returncode == 2
    assert result.stdout == ""
    assert "6000" in result.stderr and "lite" in result.stderr


def test_lite_missing_writer_does_not_emit_a_brief(tmp_path):
    folder = brief_fixture(tmp_path)
    config(tmp_path, {"perfil": "lite"})
    bundle = tmp_path / "bundle"
    shutil.copytree(SHARED, bundle, ignore=shutil.ignore_patterns("__pycache__", "test_*"))
    (bundle / "ledger-write.py").unlink()
    result = subprocess.run([sys.executable, str(bundle / "task-brief.py"), str(folder), "T-01",
                             "--sin-lint"], capture_output=True, text=True,
                            encoding="utf-8", errors="replace", timeout=30)
    assert result.returncode == 2 and result.stdout == ""
    assert "writer" in result.stderr.lower()


def test_doctor_recognizes_profile_and_reports_effective_lite(tmp_path):
    spec = importlib.util.spec_from_file_location("lite_doctor_test", SHARED / "doctor.py")
    doctor = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(doctor)
    data = {"perfil": "lite", "subagentes": True, "paralelismo": True}
    config(tmp_path, data)
    assert not any(row["estado"] == "aviso" for row in doctor._dev_valida(data))
    rows = doctor._dev(str(ROOT), str(tmp_path))
    row = next(row for row in rows if row.get("perfil") == "lite")
    assert row["subagentes"] is True and row["paralelismo"] is False
    assert row["brief_max_chars"] == 6000 and row["writer_available"] is True
    assert row["reviewers"] == "fresh_sequential" and row["qa_gate"] is True


def test_lite_preserves_full_verification_even_above_normal_section_cap(tmp_path):
    config(tmp_path, {"perfil": "lite"})
    folder = brief_fixture(tmp_path)
    path = folder / "tasks.md"
    command = "python verify.py --case=" + "a" * 1200 + "LAST-ARGUMENT"
    path.write_text(path.read_text(encoding="utf-8").replace("python verify.py", command), encoding="utf-8")
    result = run_brief(folder)
    assert result.returncode == 0, result.stderr
    assert command in result.stdout and len(result.stdout) <= 6000


def test_profile_cli_is_read_only_and_emits_ascii_json(tmp_path):
    config(tmp_path, {"perfil": "lite", "ignored": "\u2603"})
    before = {p.relative_to(tmp_path): p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    result = subprocess.run([sys.executable, str(SHARED / "execution-profile.py"), "--project", str(tmp_path), "--json"],
                            capture_output=True, timeout=10)
    assert result.returncode == 0 and json.loads(result.stdout)["perfil"] == "lite"
    result.stdout.decode("ascii")
    assert before == {p.relative_to(tmp_path): p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}


def test_normal_can_disable_parallelism_without_disabling_review(tmp_path):
    config(tmp_path, {"perfil": "normal", "paralelismo": False, "subagentes": True})
    row = profile_module().resolve(tmp_path)
    assert row["subagentes"] is True and row["paralelismo"] is False
    assert row["reviewers"] == "fresh_sequential" and row["review_required"] is True


@pytest.mark.parametrize("raw", [b'{broken', b'[]', b'{"a":' * 10000 + b'0' + b'}' * 10000],
                         ids=["syntax", "non-object", "deep"])
def test_bad_json_warns_without_claiming_lite(tmp_path, raw):
    path = config(tmp_path, {})
    path.write_bytes(raw)
    row = profile_module().resolve(tmp_path)
    assert row["perfil"] == "normal" and row["warnings"] and not row["blocked"]


@pytest.mark.parametrize('depth', [31, 32, 33])
def test_config_depth_budget_does_not_depend_on_json_decoder(tmp_path, depth):
    nested = 0
    for _ in range(depth): nested = {'nested': nested}
    config(tmp_path, {'perfil': 'lite', 'extra': nested})
    data, warnings = profile_module().read_config(tmp_path)
    assert bool(warnings) is (depth > 32)
    assert data == {} if depth > 32 else data['perfil'] == 'lite'


def test_brief_missing_profile_resolver_preserves_only_undeclared_normal_fallback(tmp_path):
    folder = brief_fixture(tmp_path)
    bundle = tmp_path / "bundle"
    shutil.copytree(SHARED, bundle, ignore=shutil.ignore_patterns("__pycache__", "test_*"))
    (bundle / "execution-profile.py").unlink()
    args = [sys.executable, str(bundle / "task-brief.py"), str(folder), "T-01", "--sin-lint",
            "--constitucion", str(folder / "absent.md")]
    normal = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    assert normal.returncode == 0 and normal.stdout and "fallback" in normal.stderr
    config(tmp_path, {"perfil": "lite"})
    lite = subprocess.run(args, capture_output=True, timeout=30)
    assert lite.returncode == 2 and lite.stdout == b""


def test_lite_keeps_the_entire_project_persona_or_rejects_dispatch(tmp_path):
    config(tmp_path, {"perfil": "lite"})
    folder = brief_fixture(tmp_path)
    path = folder / "tasks.md"
    path.write_text(path.read_text(encoding="utf-8").replace("- **Estado**", "- **Tipo**: backend\n- **Estado**"), encoding="utf-8")
    personas = tmp_path / ".claude/personas"
    personas.mkdir()
    content = "Mandatory domain rule.\n" * 90 + "END-OF-PERSONA"
    (personas / "backend.md").write_text(content, encoding="utf-8")
    result = run_brief(folder)
    assert result.returncode == 0, result.stderr
    assert content in result.stdout and len(result.stdout) <= 6000
    (personas / "backend.md").write_text(content * 4, encoding="utf-8")
    overflow = run_brief(folder)
    assert overflow.returncode == 2 and overflow.stdout == ""


def test_lite_never_truncates_a_long_pending_gap_into_a_small_brief(tmp_path):
    config(tmp_path, {"perfil": "lite"})
    folder = brief_fixture(tmp_path)
    path = folder / "tasks.md"
    with path.open("a", encoding="utf-8") as handle:
        handle.write("\n## Revisión de dos lentes — intento 1: Fase 1 (T-01)\n\n"
                     "| # | Grado | Gap | Tarea | Corrección | Evidencia |\n"
                     "|---|---|---|---|---|---|\n"
                     "| 1 | Important | " + "Mandatory gap " * 500 + " | T-01 | pendiente: Fix entirely | fixture |\n")
    result = run_brief(folder)
    assert result.returncode == 2 and result.stdout == ""


def test_doctor_partial_writer_warns_that_lite_dispatch_is_blocked(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("lite_partial_doctor_test", SHARED / "doctor.py")
    doctor = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(doctor)
    config(tmp_path, {"perfil": "lite"})
    partial = tmp_path / "partial"
    partial.mkdir()
    for name in ("execution-profile.py", "local-read.py"):
        shutil.copyfile(SHARED / name, partial / name)
    monkeypatch.setattr(doctor, "HERE", str(partial))
    row = next(row for row in doctor._dev(None, str(tmp_path)) if row.get("perfil") == "lite")
    assert row["estado"] == "aviso" and row["blocked"] is True
    assert row["writer_available"] is False and "writer" in row["arreglo"]


def approved_design_fixture(project, heading):
    folder = brief_fixture(project)
    path = folder / "tasks.md"
    path.write_text(path.read_text(encoding="utf-8").replace("- **Estado**", "- **Archivos**: `app.py`\n- **Estado**"), encoding="utf-8")
    (folder / "design.md").write_text("---\nestado: aprobado\nopcion_elegida: O1\n---\n" + heading +
        "\n\nMANDATORY_DESIGN_O1: preserve the chosen boundary.\n\n## 5. Impacto\n\n"
        "| Archivo | Cambio |\n|---|---|\n| `app.py` | Implement |\n", encoding="utf-8")
    return folder


@pytest.mark.parametrize("heading", ["## 4. Recomendación y opción elegida", "## 4. Recomendación · opción elegida y por qué"])
def test_lite_includes_the_approved_applicable_design(tmp_path, heading):
    config(tmp_path, {"perfil": "lite"})
    result = run_brief(approved_design_fixture(tmp_path, heading))
    assert result.returncode == 0, result.stderr
    assert "MANDATORY_DESIGN_O1" in result.stdout


def test_unreadable_approved_design_section_blocks_lite_dispatch(tmp_path):
    config(tmp_path, {"perfil": "lite"})
    result = run_brief(approved_design_fixture(tmp_path, "## 4. Unrecognized approved decision"))
    assert result.returncode == 2 and result.stdout == ""
    assert "design" in result.stderr.lower()


def test_empty_approved_decision_cannot_dispatch_lite(tmp_path):
    config(tmp_path, {"perfil": "lite"})
    folder = approved_design_fixture(tmp_path, "## 4. Opción elegida")
    path = folder / "design.md"
    path.write_text(path.read_text(encoding="utf-8").replace(
        "MANDATORY_DESIGN_O1: preserve the chosen boundary.", ""), encoding="utf-8")
    result = run_brief(folder)
    assert result.returncode == 2 and result.stdout == ""


def test_unavailable_design_file_blocks_without_a_partial_brief(tmp_path, monkeypatch, capsys):
    import builtins
    config(tmp_path, {"perfil": "lite"})
    folder = approved_design_fixture(tmp_path, "## 4. Opción elegida")
    spec = importlib.util.spec_from_file_location("lite_unreadable_design", SHARED / "task-brief.py")
    brief = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(brief)
    original_open = builtins.open

    def unavailable(path, *args, **kwargs):
        if str(path) == str(folder / "design.md"):
            raise PermissionError("fixture unreadable design")
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", unavailable)
    assert brief.main([str(folder), "T-01", "--sin-lint", "--constitucion", str(folder / "absent.md")]) == 2
    assert capsys.readouterr().out == ""


def test_descriptors_explain_lite_and_writer_contracts():
    contracts = (ROOT / "docs/agents/CONTRACTS.md").read_text(encoding="utf-8")
    row = next(line for line in contracts.splitlines() if line.startswith("| E8 "))
    for marker in ("lite", "6000", "10000", "`2`", "stdout"):
        assert marker in row, ("E8", marker)
    shared = (SHARED / "README.md").read_text(encoding="utf-8")
    for marker in ("execution-profile.py", "ledger-write.py", "6000", "lite"):
        assert marker in shared, marker
    implementer = (ROOT / "docs/agents/implementer.md").read_text(encoding="utf-8")
    assert "ledger-write.py" in implementer and "lite" in implementer


# --- `lite` como preajuste de `subagentes` -------------------------------------------------------

CHARACTERIZATION = ROOT / "tests/fixtures/lite-profile-characterization.json"
LEGACY_LITE = {"minimal": {"perfil": "lite"},
               "full": {"perfil": "lite", "tdd": True, "subagentes": True, "paralelismo": True,
                        "worktree": True, "tests": {"coberturaMinima": 80}}}
# El único flag que la fusión redefine: `lite` ya despachaba un `implementer` nativo fresco por
# tarea (eso es `subagentes`), pero lo publicaba como `false` y el núcleo lo describía aparte.
REDEFINED_BY_THE_MERGE = {"subagentes"}


def _normalized_brief(folder, stdout):
    text = stdout.replace(str(folder), "<FOLDER>").replace(str(folder).replace("\\", "/"), "<FOLDER>")
    text = text.replace("<FOLDER>\\", "<FOLDER>/")   # el separador del SO no forma parte del brief
    return "\n".join("Kit: <KIT>" if line.startswith("Kit: `SHAREDKIT=") else line
                     for line in text.split("\n"))


def _legacy_lite_capture(project, variant):
    config(project, LEGACY_LITE[variant])
    folder = brief_fixture(project)
    result = run_brief(folder)
    assert result.returncode == 0, result.stderr
    return _normalized_brief(folder, result.stdout), profile_module().resolve(project)


@pytest.mark.parametrize("variant", sorted(LEGACY_LITE))
def test_legacy_lite_config_keeps_its_brief_byte_for_byte_and_its_effective_flags(tmp_path, variant):
    golden = json.loads(CHARACTERIZATION.read_text(encoding="utf-8"))[variant]
    brief, flags = _legacy_lite_capture(tmp_path, variant)
    assert brief == golden["brief"]
    kept = {key: value for key, value in golden["flags"].items() if key not in REDEFINED_BY_THE_MERGE}
    assert {key: flags[key] for key in kept} == kept
    assert set(flags) == set(golden["flags"])


def test_lite_preajuste_is_sequential_subagents_with_a_brief_ceiling(tmp_path):
    config(tmp_path, {"perfil": "lite"})
    lite = profile_module().resolve(tmp_path)
    config(tmp_path, {"subagentes": True, "paralelismo": False})
    sequential = profile_module().resolve(tmp_path)
    assert lite["subagentes"] is True and lite["paralelismo"] is False
    for key in ("subagentes", "paralelismo", "reviewers", "review_required", "qa_gate", "tdd", "worktree"):
        assert lite[key] == sequential[key], key
    assert lite["brief_max_chars"] == 6000 and sequential["brief_max_chars"] == 10000
    assert lite["writer_required"] is True and sequential["writer_required"] is False


def test_lite_preajuste_lives_in_the_subagents_reference_not_in_the_core():
    core = (ROOT / "commands/dev-cycle.md").read_text(encoding="utf-8")
    own = [p for p in re.split(r"\n\s*\n", core) if re.search(r"(?<![\w-])lite(?![\w-])", p)]
    assert len(own) == 1 and "phase3-subagents.md" in own[0], own
    assert "preajuste" in own[0] and len(" ".join(own[0].split())) < 400, own[0]
    reference = " ".join((ROOT / "agent-kits/dev-cycle/references/phase3-subagents.md")
                         .read_text(encoding="utf-8").split())
    preset = reference[reference.index("**Preajuste `lite`"):]
    for marker in ("`subagentes: true`", "secuencia", "6000", "ledger-write.py", "`implementer`",
                   "native-roles.json", "task-brief.py", "fresh_sequential", "qa-gate"):
        assert marker in preset[:1500], marker
    assert "lote paralelo" in reference and "worktree" in reference


@pytest.mark.parametrize("profile", ["normal", "lite"])
def test_a_dispatched_brief_names_a_single_ledger_writer(tmp_path, profile):
    """gastar-menos T-04: the header forbids the subagent to touch the ledger and another section told it to
    use the writer. Every order of the brief that names the writer gives it to the orchestrator."""
    config(tmp_path, {"tdd": True, **({"perfil": "lite"} if profile == "lite" else {})})
    result = run_brief(brief_fixture(tmp_path))
    assert result.returncode == 0, result.stderr
    assert "**NO toques el ledger**" in result.stdout
    flat = " ".join(line.strip("> ") for line in result.stdout.splitlines())
    orders = [s for s in re.split(r"(?<=[.;:])\s", flat) if "ledger-write.py" in s]
    assert orders, "the brief names the writer"
    assert all("orquestador" in s for s in orders), orders
