"""Contratos de prosa de la tanda A de plugin-audit-2."""

import hashlib
import re
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
# Copia literal fija del plan y el ledger de plugin-audit-2 (b22dcba): los vivos se archivan y cambian de estado.
ROADMAP = "tests/fixtures/ledger-copies/plugin-audit-2"
PROMPTS = "skills/adversarial-review/references/lens-prompts.md"
REVISION_INTENTO2_FASE3 = "tests/fixtures/plugin-audit-2-review-attempt2-phase3.md"
REVISION_INTENTO2_FASE3_SHA256 = "8a947be0de7372ee1a481bb47eef881e43a3b811aac82162982f6e630017c616"


def _read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def _literal_lente_a():
    return next(line for line in _read(PROMPTS).splitlines() if line.startswith("- **Lente A —"))


def test_lente_a_y_reviewer_piden_la_vista_de_fase():
    prompt = _literal_lente_a()
    reviewer = " ".join(_read("agents/reviewer.md").split())
    for texto in (prompt, reviewer):
        assert "`task-brief.py <carpeta> --fase N`" in texto
        assert "y `tasks.md`" not in texto
    assert "Abre `tasks.md` solo para citar una línea concreta." in prompt
    assert "solo abre `tasks.md` para citar una línea concreta." in reviewer


@pytest.mark.parametrize("path,claude,otros", [
    ("docs/FLOWS.md", "cabecera de piezas en Claude Code", "índice completo en Codex y OpenCode"),
    ("docs/en/FLOWS.md", "catalog header in Claude Code", "full index in Codex and OpenCode"),
])
def test_flujos_documentan_el_indice_por_runtime(path, claude, otros):
    flecha = next(line for line in _read(path).splitlines() if 'H3 -->|"additionalContext:' in line)
    assert claude in flecha and otros in flecha


@pytest.mark.parametrize("path,inicio", [
    ("agent-kits/shared/README.md", "| `task-brief.py`"),
    ("docs/agents/CONTRACTS.md", "| E8 ·"),
])
def test_contratos_documentan_la_vista_de_fase(path, inicio):
    fila = next(line for line in _read(path).splitlines() if line.startswith(inicio))
    assert "--fase N" in fila and "Lente A" in fila


def test_m_c_incluye_evals_reales_de_activacion():
    fila = next(line for line in _read(f"{ROADMAP}/improvement-plan.md").splitlines()
                if line.startswith("| M-C |"))
    assert "T-20" in fila and "`python evals/run.py`" in fila and "línea base" in fila


def test_modo_sin_plan_sustituye_el_texto_vigente_de_lente_a():
    modo = next(line for line in _read(PROMPTS).splitlines() if "*Modo sin plan:*" in line)
    original, reemplazo = re.findall(r"«([^»]*)»", modo)[:2]
    assert original in _literal_lente_a()
    assert "`task-brief.py <carpeta> --fase N`" in original
    assert "<objetivo>" in reemplazo and "`<base>..HEAD`" in reemplazo
    assert "desde el ledger" not in reemplazo and "--fase" not in reemplazo
    assert "(5) y (5b) no aplican sin ledger" in modo


def test_changelogs_bilingues_en_changed_y_trazados_por_tarea():
    ledger = _read(f"{ROADMAP}/tasks.md")

    # Las notas viven en `[Unreleased]` hasta la release y después en la sección de su versión: se busca la que las contiene.
    def seccion(fichero, linea):
        return next((b for b in _read(fichero).split("\n## ") if f"- {linea}" in b.splitlines()), "")
    fuente_12 = next(line.removeprefix("- **Changelog**: ") for line in
                     ledger.split("### T-12 —", 1)[1].split("\n### ", 1)[0].splitlines() if line.startswith("- **Changelog**: "))
    en = seccion("CHANGELOG.md", "Each task brief includes the essential TDD rule, so the subagent no longer loads the whole skill.")
    es = seccion("CHANGELOG.es.md", fuente_12)
    assert en and es, "las notas de plugin-audit-2 T-12 no están en ninguna sección de los CHANGELOG"
    traducciones = {
        "12": "Each task brief includes the essential TDD rule, so the subagent no longer loads the whole skill.",
        "13": "The reviewer reads only the lens table it needs, without loading the full adversarial review skill.",
        "14": "Ledgers warn before they grow too large, can be archived by phase, and reviews read only the current phase.",
        "20": "Claude Code startup no longer repeats the skill listing. Codex and OpenCode keep it.",
        "21": "Codex and OpenCode commands that do not dispatch agents no longer include the orchestration header.",
    }
    for tid, traduccion in traducciones.items():
        tarea = ledger.split(f"### T-{tid} —", 1)[1].split("\n### ", 1)[0]
        fuente = next(line.removeprefix("- **Changelog**: ") for line in tarea.splitlines()
                      if line.startswith("- **Changelog**: "))
        archivos = next(line for line in tarea.splitlines() if line.startswith("- **Archivos**:"))
        assert "`CHANGELOG.md`" in archivos and "`CHANGELOG.es.md`" in archivos
        for bloque, texto in [(en, traduccion), (es, fuente)]:
            changed = bloque.split("### Changed\n", 1)[1].split("\n### ", 1)[0]
            assert changed.splitlines().count(f"- {texto}") == 1
            assert bloque.splitlines().count(f"- {texto}") == 1
    assert "changelog-sync" in ledger.split("### T-14 —", 1)[1].split("\n### ", 1)[0]


def test_la_evidencia_conserva_las_medidas_originales_y_la_correccion_las_revisadas():
    ledger = _read(f"{ROADMAP}/tasks.md")
    tarea = ledger.split("### T-21 —", 1)[1].split("\n### T-22 —", 1)[0]
    evidencia = tarea.split("- **Evidencia**", 1)[1].split("\n- **Runtimes**", 1)[0]
    fix1 = tarea.split("\n**fix1 (", 1)[1].split("\n**Criterios de aceptación**", 1)[0]
    original = ("11 de 15", "−7.656", "−7.238", "GREEN `e8cceba`")
    revision = ("10 de 15", "−6.960", "−6.580", "GREEN `f627de3`")
    assert all(dato in evidencia and dato not in fix1 for dato in original)
    assert all(dato in fix1 and dato not in evidencia for dato in revision)

    # T-44: la sección se archivó con su fase (`ledger-archive.py --fases-cerradas`); la fixture es
    # su copia byte a byte (LF) y el ledger conserva el puntero con el mismo SHA-256.
    intento2 = (ROOT / REVISION_INTENTO2_FASE3).read_bytes().replace(b"\r\n", b"\n")
    sha = hashlib.sha256(intento2).hexdigest()
    assert sha == REVISION_INTENTO2_FASE3_SHA256
    intento2 = intento2.decode("utf-8")
    assert intento2.startswith("## Revisión de dos lentes — intento 2: Fase 3 (T-13, T-14, T-20, T-21)")
    assert f"SHA-256 `{sha}`" in ledger or intento2 in ledger
    gap8 = next(line for line in intento2.splitlines() if line.startswith("| 8 |"))
    assert "test `test_fix3_gap1_t21_conserva_medidas_y_traza_del_intento2`" in gap8


@pytest.mark.parametrize("path,inicio,terminos", [
    ("skills/adversarial-review/SKILL.md", "**Lente A con ledger:", ("cabecera", "## Fase N", "Revisión")),
    ("docs/CONVENTIONS.md", "- **Historia cerrada", ("cabecera", "## Fase N", "Revisión")),
    ("docs/en/CONVENTIONS.md", "- **Closed history", ("header", "## Fase N", "Revisión")),
])
def test_vista_documenta_cabecera_fase_intentos_y_rangos(path, inicio, terminos):
    texto = _read(path).split(f"\n{inicio}", 1)[1]
    parrafo = re.split(r"\n(?:\n|- \*\*)", texto, maxsplit=1)[0]
    for literal in (*terminos, "--fase", "intento K: Fase N", "tasks.md:A-B"):
        assert literal in parrafo
