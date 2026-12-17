"""`--status` resume por iniciativa lo cerrado antes del registro de hitos y permite marcarlo como histórico."""

import hashlib
import json
from pathlib import Path

import pytest

from test_episodic_sync import (  # noqa: F401 — fixtures reutilizadas
    cli, ejecutar, proyecto, restringir_red, reloj_simulado, taxonomia, servidor,
)
from test_kairos_episodios import adapter  # noqa: F401
from test_kairos_salud import config  # noqa: F401


def _iniciativa(raiz, slug, cerradas, *, abiertas=0, con_registro=False):
    carpeta = raiz / "docs/roadmap" / slug
    (carpeta / ".ledger-write").mkdir(parents=True)
    texto = f"# Tareas {slug}\n\n## Fase 1\n\n"
    for n in range(1, cerradas + 1):
        texto += f"### T-{n:02d} — Cerrada {n}\n\n- **Estado**: completado\n\n"
    for n in range(cerradas + 1, cerradas + abiertas + 1):
        texto += f"### T-{n:02d} — Abierta {n}\n\n- **Estado**: borrador\n\n"
    (carpeta / "tasks.md").write_text(texto, encoding="utf-8")
    if con_registro:
        registros = [{"tarea": f"T-{n:02d}", "estado": "completado", "ocurrencia": 1,
                      "fecha": "2026-12-01T15:00:00Z", "runtime": "codex"} for n in range(1, cerradas + 1)]
        (carpeta / ".ledger-write/hitos.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in registros), encoding="utf-8")
    return carpeta


def _huella(ruta):
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


@pytest.fixture
def estado(ejecutar, proyecto, config):
    taxonomia(proyecto, config)
    with servidor(config):
        yield ejecutar


def test_resume_por_iniciativa_sin_listar_cada_tarea(estado, proyecto):
    _iniciativa(proyecto, "2026-01-vieja", 3, abiertas=1)
    _iniciativa(proyecto, "2026-02-otra", 2)
    codigo, salida = estado("--status")
    assert codigo == 0, salida
    assert "2026-01-vieja" in salida and "3 tareas cerradas anteriores al registro de hitos" in salida
    assert "2026-02-otra" in salida and "2 tareas cerradas anteriores al registro de hitos" in salida
    assert "T-01" not in salida and "T-02" not in salida and "T-03" not in salida, salida
    assert "--marcar-historico" in salida


def test_iniciativa_con_registro_completo_no_aparece(estado, proyecto):
    _iniciativa(proyecto, "2026-03-al-dia", 2, con_registro=True)
    _, salida = estado("--status")
    assert "2026-03-al-dia" not in salida


def test_marcar_historico_las_quita_del_resumen_sin_tocar_el_ledger(estado, proyecto):
    carpeta = _iniciativa(proyecto, "2026-01-vieja", 3)
    antes = _huella(carpeta / "tasks.md")
    codigo, salida = estado("--marcar-historico")
    assert codigo == 0, salida
    assert "2026-01-vieja" in salida and "3 tareas" in salida
    assert _huella(carpeta / "tasks.md") == antes
    assert not (carpeta / ".ledger-write/hitos.jsonl").exists()
    _, salida = estado("--status")
    assert "anteriores al registro de hitos" not in salida
    assert "3 tareas marcadas como históricas" in salida


def test_marcar_historico_es_idempotente_y_acepta_una_sola_iniciativa(estado, proyecto):
    a = _iniciativa(proyecto, "2026-01-a", 2)
    b = _iniciativa(proyecto, "2026-02-b", 2)
    estado("--marcar-historico", "--iniciativa", "2026-01-a")
    primera = _huella(a / ".ledger-write/historico.json")
    estado("--marcar-historico", "--iniciativa", "2026-01-a")
    assert _huella(a / ".ledger-write/historico.json") == primera
    assert not (b / ".ledger-write/historico.json").exists()
    _, salida = estado("--status")
    assert "2026-02-b" in salida and "anteriores al registro de hitos" in salida


def test_una_tarea_cerrada_despues_de_marcar_vuelve_al_resumen(estado, proyecto):
    carpeta = _iniciativa(proyecto, "2026-01-vieja", 2, abiertas=1)
    estado("--marcar-historico")
    ledger = carpeta / "tasks.md"
    ledger.write_text(ledger.read_text(encoding="utf-8").replace(
        "### T-03 — Abierta 3\n\n- **Estado**: borrador", "### T-03 — Abierta 3\n\n- **Estado**: completado"),
        encoding="utf-8")
    _, salida = estado("--status")
    assert "1 tareas cerradas anteriores al registro de hitos" in salida
    assert "2 tareas marcadas como históricas" in salida


def test_lo_marcado_deja_de_listarse_aunque_la_iniciativa_tenga_otros_hitos(estado, proyecto):
    carpeta = _iniciativa(proyecto, "2026-04-mixta", 3, con_registro=True)
    registro = carpeta / ".ledger-write/hitos.jsonl"
    registro.write_text(registro.read_text(encoding="utf-8").splitlines()[0] + "\n", encoding="utf-8")
    _, salida = estado("--status")
    assert "2026-04-mixta/T-02" in salida and "2026-04-mixta/T-03" in salida
    codigo, salida = estado("--marcar-historico", "--iniciativa", "2026-04-mixta")
    assert codigo == 0 and "2 tareas marcadas como históricas" in salida
    _, salida = estado("--status")
    assert "T-02" not in salida and "T-03" not in salida and "2 tareas marcadas como históricas" in salida
    ledger = carpeta / "tasks.md"
    ledger.write_text(ledger.read_text(encoding="utf-8") + "\n### T-04 — Nueva\n\n- **Estado**: completado\n",
                      encoding="utf-8")
    _, salida = estado("--status")
    assert "2026-04-mixta/T-04" in salida and "T-02" not in salida


def test_una_iniciativa_inexistente_es_un_error_de_uso(estado, proyecto):
    _iniciativa(proyecto, "2026-01-vieja", 1)
    with pytest.raises(SystemExit) as salida:
        estado("--marcar-historico", "--iniciativa", "no-existe")
    assert salida.value.code == 2
    with pytest.raises(SystemExit):
        estado("--marcar-historico", "--iniciativa", "../fuera")


def test_la_marca_no_usa_un_temporal_de_nombre_fijo(estado, proyecto):
    carpeta = _iniciativa(proyecto, "2026-01-vieja", 2)
    ocupado = carpeta / ".ledger-write/historico.json.tmp"
    ocupado.mkdir()
    codigo, salida = estado("--marcar-historico")
    assert codigo == 0, salida
    assert ocupado.is_dir() and json.loads((carpeta / ".ledger-write/historico.json").read_text())["tareas"] == ["T-01", "T-02"]
