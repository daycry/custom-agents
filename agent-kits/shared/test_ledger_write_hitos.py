"""Registro local de transiciones a través de las CLI del ledger y del medidor."""

import json
import subprocess
import sys
from datetime import datetime

import pytest

from test_ledger_write_transitions import KIT, SLUG, ledger, source


@pytest.fixture
def hitos(ledger):
    return ledger.parent / ".ledger-write" / "hitos.jsonl"


def command(script, *args):
    return [sys.executable, str(KIT / f"{script}.py"), *args]


def run(ledger, *args):
    result = subprocess.run(command(*args), cwd=ledger.parents[3], stdin=subprocess.DEVNULL,
                            capture_output=True, encoding="utf-8", timeout=15)
    assert result.returncode == 0, result.stdout + result.stderr
    return result


def state_args(ledger, task, state):
    return ("ledger-write", "state", str(ledger), "--task", task, "--state", state,
            "--runtime", "codex")


def read_lines(hitos):
    assert hitos.is_file(), "no se creó .ledger-write/hitos.jsonl"
    data = hitos.read_bytes()
    assert data.endswith(b"\n"), "el último hito debe terminar en un salto de línea"
    return data.splitlines()


def read_record(line):
    try:
        record = json.loads(line.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise AssertionError(f"línea de hito inválida: {error}") from error
    assert isinstance(record, dict)
    return record


def transition(record):
    return record["tarea"], record["estado"], record["ocurrencia"]


def test_hitos_numeran_cierres_por_tarea_y_estado(ledger, hitos):
    for state in ("completado", "en-progreso", "completado", "completado"):
        run(ledger, *state_args(ledger, "T-01", state))
        assert f"- **Estado**: {state}" in source(ledger)

    assert [transition(read_record(line)) for line in read_lines(hitos)] == [
        ("T-01", "completado", 1),
        ("T-01", "en-progreso", 1),
        ("T-01", "completado", 2),
    ]


def test_hitos_dos_procesos_concurrentes_conservan_ambas_lineas(ledger, hitos):
    tasks = ("T-01", "T-02")
    children = []
    try:
        for task in tasks:
            args = command(*state_args(ledger, task, "en-progreso"))
            children.append(subprocess.Popen(args, cwd=ledger.parents[3], stdin=subprocess.DEVNULL,
                                             stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                             encoding="utf-8"))
        for task, child in zip(tasks, children):
            stdout, stderr = child.communicate(timeout=20)
            if child.returncode == 4 and "state_busy" in stdout + stderr:
                # Contrato documentado: con la máquina saturada el cerrojo cooperativo puede agotar su espera y el
                # escritor sale con 4 (`state_busy`) SIN haber escrito nada; el llamador reintenta. Lo que no puede
                # pasar es perder o duplicar una línea, y eso es lo que se comprueba abajo.
                run(ledger, *state_args(ledger, task, "en-progreso"))
                continue
            assert child.returncode == 0, stdout + stderr
    finally:
        for child in children:
            if child.poll() is None:
                child.kill()
                child.communicate(timeout=5)

    assert source(ledger).count("- **Estado**: en-progreso") == 2
    assert sorted(transition(read_record(line)) for line in read_lines(hitos)) == [
        (task, "en-progreso", 1) for task in tasks
    ]


def test_hitos_fallo_de_escritura_avisa_y_conserva_transicion(ledger, hitos):
    # Un directorio en la ruta del archivo fuerza el fallo incluso con permisos elevados.
    hitos.mkdir(parents=True)
    result = run(ledger, *state_args(ledger, "T-01", "en-progreso"))

    assert "- **Estado**: en-progreso" in source(ledger)
    assert hitos.is_dir()
    assert any(line.startswith("ledger:") for line in result.stderr.splitlines()), result.stderr


def test_hitos_git_check_ignore(ledger, hitos):
    root = ledger.parents[3]
    subprocess.run(["git", "init", "-q"], cwd=root, stdin=subprocess.DEVNULL,
                   capture_output=True, check=True, timeout=15)
    run(ledger, *state_args(ledger, "T-01", "en-progreso"))

    result = subprocess.run(["git", "check-ignore", "-v", "--", hitos.relative_to(root).as_posix()],
                            cwd=root, stdin=subprocess.DEVNULL, capture_output=True,
                            encoding="utf-8", timeout=15)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "/.ledger-write/.gitignore:" in result.stdout.replace("\\", "/")


def test_hitos_usage_meter_close_registra_la_transicion(ledger, hitos, tmp_path):
    transcripts = tmp_path / "transcripts"
    transcripts.mkdir()
    args = ("--artefacto", f"{SLUG}/T-01", "--state", "usage.json", "--runtime", "claude",
            "--transcript-dir", str(transcripts))
    run(ledger, "usage-meter", "start", *args)
    assert "- **Estado**: en-progreso" in source(ledger)
    run(ledger, "usage-meter", "close", *args)

    assert "- **Estado**: en-revision" in source(ledger)
    lines = read_lines(hitos)
    assert len(lines) == 2
    started, closed = map(read_record, lines)
    assert transition(started) == ("T-01", "en-progreso", 1)
    assert transition(closed) == ("T-01", "en-revision", 1)
    assert closed["runtime"] == "claude"


def test_hitos_jsonl_acotado_solo_contiene_metadatos(ledger, hitos):
    secret = "token=falso-solo-para-prueba"
    summary = f'Revisión con comillas " y barra \\ {secret} ' + "x" * 400
    ledger.write_text(source(ledger).replace("### T-02", f"**Notas**: {secret}\n"
                                           '{"texto":"segunda línea"}\n\n### T-02'),
                      encoding="utf-8")
    run(ledger, "ledger-write", "review", str(ledger), "--tasks", "T-01", "--attempt", "1",
        "--summary", summary, "--runtime", "codex")
    assert summary in source(ledger)

    lines = read_lines(hitos)
    assert len(lines) == 1
    line = lines[0]
    assert len(line) <= 512  # Cota por transición para un registro de solo cinco campos.
    assert secret.encode() not in line
    assert b"segunda" not in line
    record = read_record(line)
    assert set(record) == {"tarea", "estado", "ocurrencia", "fecha", "runtime"}
    assert transition(record) == ("T-01", "en-revision", 1)
    assert type(record["ocurrencia"]) is int
    assert record["runtime"] == "codex"
    assert isinstance(record["fecha"], str)
    datetime.fromisoformat(record["fecha"].replace("Z", "+00:00"))
