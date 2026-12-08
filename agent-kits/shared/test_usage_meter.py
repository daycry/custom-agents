#!/usr/bin/env python3
"""Tests de usage-meter.py (iniciativa coste-generacion).

Cubre: suma por ventana, dedupe por message.id (hallazgo T-01: hasta 6 registros por
respuesta), sidechains (fichero nuevo en la ventana), exclusión pre-marcador,
degradación (carpeta ausente, JSON corrupto, usage incompleto), € fiable/no fiable,
caché sin precio → 0 con aviso, ratio CALIBRATION vs default vs explícito,
idempotencia del re-close, marcadores concurrentes y el helper fmt (formato XhYm).

Ejecutar:  python3 -m pytest test_usage_meter.py -q
"""

import importlib.util
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

_SPEC = importlib.util.spec_from_file_location(
    "usage_meter", Path(__file__).parent / "usage-meter.py")
um = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(um)


# ------------------------------------------------------------------ helpers

def _rec(msg_id, inp=0, out=0, cc=0, cr=0, typ="assistant", sidechain=False):
    return json.dumps({
        "type": typ, "isSidechain": sidechain, "uuid": f"u-{msg_id}",
        "requestId": f"req-{msg_id}",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "message": {"id": msg_id, "usage": {
            "input_tokens": inp, "output_tokens": out,
            "cache_creation_input_tokens": cc, "cache_read_input_tokens": cr,
            "service_tier": "standard"}},
    })


def _write(path, lines):
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _run(tmp, argv):
    """Ejecuta el CLI capturando el JSON impreso."""
    import io
    import contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = um.main(argv)
    out = buf.getvalue().strip()
    return rc, json.loads(out) if out.startswith("{") else out


def _rates(tmp, input_p=15.0, output_p=75.0, verificado=None, extra=None):
    pt = {"moneda": "USD", "unidad": "por_millon", "input": input_p, "output": output_p}
    if verificado:
        pt["verificadoEl"] = verificado
    if extra:
        pt.update(extra)
    f = tmp / "rates.json"
    f.write_text(json.dumps({"precioTokens": pt, "tipoCambioUsdEur": 0.92}), encoding="utf-8")
    return str(f)


HOY = datetime.now(timezone.utc).strftime("%Y-%m-%d")


@pytest.fixture(autouse=True)
def _sin_identidad_de_sesion(monkeypatch):
    """T-11: la identidad de sesión del runtime que lanza pytest no debe filtrar los transcripts sintéticos."""
    for variable in ("CLAUDE_CODE_SESSION_ID", "CODEX_THREAD_ID"):
        monkeypatch.delenv(variable, raising=False)


@pytest.fixture()
def entorno(tmp_path):
    tdir = tmp_path / "transcripts"
    tdir.mkdir()
    state = tmp_path / "usage-state.json"
    return tmp_path, tdir, state


def _start_close(tdir, state, antes, despues, close_args=()):
    _write(tdir / "sesion.jsonl", antes)
    rc, _ = _run(None, ["start", "--artefacto", "a.md", "--state", str(state),
                        "--transcript-dir", str(tdir)])
    assert rc == 0
    with open(tdir / "sesion.jsonl", "a", encoding="utf-8") as f:
        for line in despues:
            f.write(line + "\n")
    rc, res = _run(None, ["close", "--artefacto", "a.md", "--state", str(state),
                          "--transcript-dir", str(tdir), *close_args])
    assert rc == 0
    return res


# ------------------------------------------------------------------- ventana

def test_suma_solo_ventana(entorno):
    _, tdir, state = entorno
    res = _start_close(tdir, state,
                       antes=[_rec("m1", inp=1000, out=500)],
                       despues=[_rec("m2", inp=200, out=100, cc=50, cr=30)])
    t = res["tokens_reales"]
    assert res["fuente"] == "medido"
    assert (t["entrada"], t["salida"], t["cache_creacion"], t["cache_lectura"]) == (200, 100, 50, 30)
    assert t["respuestas"] == 1


def test_dedupe_por_message_id(entorno):
    """Hallazgo T-01: una respuesta = hasta 6 registros con usage idéntico → contar UNA vez."""
    _, tdir, state = entorno
    repetidos = [_rec("mX", inp=100, out=50)] * 6
    res = _start_close(tdir, state, antes=[], despues=repetidos)
    t = res["tokens_reales"]
    assert (t["entrada"], t["salida"], t["respuestas"]) == (100, 50, 1)


def test_sidechain_fichero_nuevo_en_ventana(entorno):
    _, tdir, state = entorno
    _write(tdir / "sesion.jsonl", [_rec("m1", inp=10, out=5)])
    rc, _ = _run(None, ["start", "--artefacto", "a.md", "--state", str(state),
                        "--transcript-dir", str(tdir)])
    assert rc == 0
    _write(tdir / "sidechain.jsonl", [_rec("s1", inp=300, out=80, sidechain=True)])
    rc, res = _run(None, ["close", "--artefacto", "a.md", "--state", str(state),
                          "--transcript-dir", str(tdir)])
    assert res["tokens_reales"]["entrada"] == 300
    assert res["tokens_reales"]["salida"] == 80


def test_subagente_anidado_se_suma_con_el_principal(entorno):
    # T-03: los subagentes escriben en <sesion>/subagents/agent-*.jsonl (formato real,
    # incl. isSidechain=True), NO en el .jsonl principal. Antes (glob no recursivo) ese
    # fichero se ignoraba por completo: 43,6 % de los tokens facturables sin contar.
    _, tdir, state = entorno
    _write(tdir / "main.jsonl", [_rec("m1", inp=10, out=5)])  # fuera de ventana (antes del start)
    sesion_dir = tdir / "76684689-5475-48bb-b737-8ca949139c64" / "subagents"
    sesion_dir.mkdir(parents=True)
    subagente = sesion_dir / "agent-a014b85dec1ed31e2.jsonl"
    rc, _ = _run(None, ["start", "--artefacto", "a.md", "--state", str(state),
                        "--transcript-dir", str(tdir)])
    assert rc == 0
    with open(tdir / "main.jsonl", "a", encoding="utf-8") as f:
        f.write(_rec("m2", inp=1, out=1) + "\n")
    _write(subagente, [_rec("s1", inp=300, out=80, sidechain=True)])
    rc, res = _run(None, ["close", "--artefacto", "a.md", "--state", str(state),
                          "--transcript-dir", str(tdir)])
    assert rc == 0
    t = res["tokens_reales"]
    # m1 queda fuera de ventana (antes del start); m2 (principal) y s1 (subagente,
    # creado DENTRO de la ventana) sí se suman: la ventana cruza ambos ficheros
    assert (t["entrada"], t["salida"]) == (301, 81)
    assert t["respuestas"] == 2


def test_subagente_creado_despues_del_start_se_cuenta_entero(entorno):
    # Un subagente lanzado DENTRO de la ventana: su fichero no existe en el snapshot del
    # `start` (offset ausente -> 0), así que se cuenta entero, no solo lo posterior a un
    # offset heredado de otro fichero por error.
    _, tdir, state = entorno
    _write(tdir / "main.jsonl", [_rec("m0", inp=1, out=1)])
    rc, _ = _run(None, ["start", "--artefacto", "a.md", "--state", str(state),
                        "--transcript-dir", str(tdir)])
    assert rc == 0
    subagentes_dir = tdir / "sess-x" / "subagents"
    subagentes_dir.mkdir(parents=True)
    _write(subagentes_dir / "agent-nuevo.jsonl",
           [_rec("sub1", inp=500, out=200), _rec("sub2", inp=100, out=50)])
    rc, res = _run(None, ["close", "--artefacto", "a.md", "--state", str(state),
                          "--transcript-dir", str(tdir)])
    assert rc == 0
    t = res["tokens_reales"]
    assert (t["entrada"], t["salida"]) == (600, 250)
    assert t["respuestas"] == 2


def test_message_id_repetido_entre_principal_y_subagente_cuenta_una_vez(entorno):
    # Intersección real medida en esta máquina: 0 ids compartidos entre sesión principal
    # y subagentes; el código no debe ASUMIRLO — un id repetido entre ambos se cuenta UNA
    # vez (mismo dedupe global que ya aplicaba dentro de un solo fichero).
    _, tdir, state = entorno
    subagentes_dir = tdir / "sess-y" / "subagents"
    subagentes_dir.mkdir(parents=True)
    rc, _ = _run(None, ["start", "--artefacto", "a.md", "--state", str(state),
                        "--transcript-dir", str(tdir)])
    assert rc == 0
    _write(tdir / "main.jsonl", [_rec("compartido", inp=100, out=40)])
    _write(subagentes_dir / "agent-z.jsonl", [_rec("compartido", inp=100, out=40)])
    rc, res = _run(None, ["close", "--artefacto", "a.md", "--state", str(state),
                          "--transcript-dir", str(tdir)])
    assert rc == 0
    t = res["tokens_reales"]
    assert (t["entrada"], t["salida"]) == (100, 40)  # no 200/80: mismo id, una sola vez
    assert t["respuestas"] == 1


def test_docstring_no_afirma_isSidechain_como_mecanismo_de_localizacion():
    # Gap B-6: el docstring viejo decía "isSidechain marca subagentes ... se suman TODOS
    # los .jsonl de la carpeta" (describía un mecanismo que ya no existe: 0 registros
    # isSidechain en el .jsonl PRINCIPAL de una sesión real, y los subagentes viven en
    # ficheros aparte, no intercalados).
    doc = um.__doc__
    assert "isSidechain marca registros de subagentes" not in doc
    assert "se suman TODOS los .jsonl de la carpeta" not in doc


def test_ignora_tipos_no_assistant_y_usage_incompleto(entorno):
    _, tdir, state = entorno
    res = _start_close(tdir, state, antes=[], despues=[
        _rec("m1", inp=100, out=10),
        json.dumps({"type": "user", "message": {"content": "hola"}}),
        json.dumps({"type": "assistant", "message": {"id": "m2", "usage": {"output_tokens": 7}}}),
    ])
    t = res["tokens_reales"]
    assert t["entrada"] == 100 and t["salida"] == 17 and t["respuestas"] == 2


# -------------------------------------------------------------- degradación

def test_degrada_sin_transcripciones(tmp_path):
    state = tmp_path / "s.json"
    rc, _ = _run(None, ["start", "--artefacto", "a.md", "--state", str(state),
                        "--transcript-dir", str(tmp_path / "no-existe")])
    assert rc == 0
    rc, res = _run(None, ["close", "--artefacto", "a.md", "--state", str(state),
                          "--transcript-dir", str(tmp_path / "no-existe")])
    assert rc == 0  # NUNCA bloquea
    assert res["fuente"] == "estimado"
    assert res["tokens_reales"] is None
    assert any("no disponible" in a for a in res["avisos"])


def test_degrada_sin_marcador(entorno):
    _, tdir, state = entorno
    rc, res = _run(None, ["close", "--artefacto", "nunca-abierto.md", "--state", str(state),
                          "--transcript-dir", str(tdir)])
    assert rc == 0 and res["fuente"] == "estimado"


def test_lineas_corruptas_tolerantes(entorno):
    _, tdir, state = entorno
    res = _start_close(tdir, state, antes=[], despues=[
        "{esto no es json", _rec("m1", inp=50, out=20), '{"type": "assistant"}'])
    assert res["fuente"] == "medido"
    assert res["tokens_reales"]["entrada"] == 50


def test_ventana_vacia_degrada_a_estimado(entorno):
    _, tdir, state = entorno
    res = _start_close(tdir, state, antes=[_rec("m1", inp=10, out=5)], despues=[])
    assert res["fuente"] == "estimado"
    assert any("sin respuestas" in a for a in res["avisos"])


# --------------------------------------------------- T-04: filtro por timestamp

def _rec_ts(msg_id, timestamp, inp=0, out=0):
    """Como `_rec`, pero con timestamp EXPLÍCITO (para probar el filtro de ventana)."""
    return json.dumps({
        "type": "assistant", "isSidechain": False, "uuid": f"u-{msg_id}",
        "requestId": f"req-{msg_id}", "timestamp": timestamp,
        "message": {"id": msg_id, "usage": {
            "input_tokens": inp, "output_tokens": out,
            "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0}},
    })


def _hermetico(tmp_path):
    """B-7 (revisión R1): `--calibration`/`--rates` a ficheros INEXISTENTES bajo `tmp_path`,
    para que el test no dependa de `docs/roadmap/CALIBRATION.md` ni `.claude/rates.json`
    reales del repo/máquina (ratio y € deterministas, sin fiarse del entorno)."""
    return ["--calibration", str(tmp_path / "no-existe-CALIBRATION.md"),
            "--rates", str(tmp_path / "no-existe-rates.json")]


def test_registro_anterior_al_inicio_en_fichero_nuevo_se_descarta(entorno):
    """Hallazgo T-04: un fichero NO visto en `start` (offset 0, p. ej. un subagente
    reaparecido) ya no cuenta enteros los registros anteriores a la ventana."""
    tmp_path, tdir, state = entorno
    rc, res_start = _run(None, ["start", "--artefacto", "a.md", "--state", str(state),
                                "--transcript-dir", str(tdir)])
    assert rc == 0
    inicio = res_start["inicio"]
    inicio_dt = datetime.strptime(inicio, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    antes = (inicio_dt - timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
    dentro = (inicio_dt + timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    # fichero nuevo, jamás visto en el snapshot de `start` → offset 0
    _write(tdir / "nuevo.jsonl", [
        _rec_ts("viejo", antes, inp=1000, out=1000),
        _rec_ts("nuevo", dentro, inp=7, out=3),
    ])
    rc, res = _run(None, ["close", "--artefacto", "a.md", "--state", str(state),
                          "--transcript-dir", str(tdir), *_hermetico(tmp_path)])
    assert rc == 0
    t = res["tokens_reales"]
    assert (t["entrada"], t["salida"]) == (7, 3)
    assert any("descartad" in a for a in res["avisos"])


def test_tolerancia_60s_del_filtro_de_ventana(entorno):
    """El filtro admite hasta 60s antes de `inicio` (relojes de fichero vs. `start`)."""
    tmp_path, tdir, state = entorno
    rc, res_start = _run(None, ["start", "--artefacto", "a.md", "--state", str(state),
                                "--transcript-dir", str(tdir)])
    assert rc == 0
    inicio_dt = datetime.strptime(res_start["inicio"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    dentro_tolerancia = (inicio_dt - timedelta(seconds=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
    fuera_tolerancia = (inicio_dt - timedelta(seconds=90)).strftime("%Y-%m-%dT%H:%M:%SZ")
    _write(tdir / "nuevo.jsonl", [
        _rec_ts("fuera", fuera_tolerancia, inp=500, out=0),
        _rec_ts("dentro", dentro_tolerancia, inp=9, out=1),
    ])
    rc, res = _run(None, ["close", "--artefacto", "a.md", "--state", str(state),
                          "--transcript-dir", str(tdir), *_hermetico(tmp_path)])
    assert rc == 0
    assert res["tokens_reales"]["entrada"] == 9


def test_marcador_sin_version_degrada_a_estimado(entorno):
    """Un marcador escrito por el código ANTERIOR a T-04 (sin `version`) degrada, no mide."""
    tmp_path, tdir, state = entorno
    _write(tdir / "sesion.jsonl", [])
    state.write_text(json.dumps({
        "a.md": {"inicio": _now_marker(), "transcriptDir": str(tdir), "offsets": {}}
    }), encoding="utf-8")
    with open(tdir / "sesion.jsonl", "a", encoding="utf-8") as f:
        f.write(_rec("m1", inp=100, out=10) + "\n")
    rc, res = _run(None, ["close", "--artefacto", "a.md", "--state", str(state),
                          "--transcript-dir", str(tdir), *_hermetico(tmp_path)])
    assert rc == 0
    assert res["fuente"] == "estimado"
    assert any("anterior al arreglo" in a for a in res["avisos"])


def _now_marker(delta=None):
    dt = datetime.now(timezone.utc)
    if delta is not None:
        dt -= delta
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def test_duracion_reloj_aditiva_no_cambia_duracion(entorno):
    """`duracion_reloj` es NUEVA y aditiva; `duracion` (tokens ÷ ratio) no cambia de semántica."""
    tmp_path, tdir, state = entorno
    res = _start_close(tdir, state, antes=[], despues=[_rec("m1", inp=300_000, out=0)],
                       close_args=["--ratio", "300000", *_hermetico(tmp_path)])
    assert res["fuente"] == "medido"
    assert "duracion_reloj" in res
    assert res["duracion"] == "1h"  # 300k / 300k (ratio explícito) = 1h, como antes de T-04


def test_duracion_reloj_valor_exacto_37_minutos(entorno):
    """B-3 (revisión R1): `duracion_reloj` no tenía oráculo de VALOR, solo de clave (el test
    original solo comprobaba `"duracion_reloj" in res`) — un mutante que devolviera `None` o
    `fmt_horas(0.0)` pasaba la suite entera. `inicio` fijado a 37 minutos antes del cierre →
    "37m" exacto."""
    tmp_path, tdir, state = entorno
    state.write_text(json.dumps({
        "a.md": {"version": 2, "inicio": _now_marker(delta=timedelta(minutes=37)),
                 "transcriptDir": str(tdir), "offsets": {}}
    }), encoding="utf-8")
    rc, res = _run(None, ["close", "--artefacto", "a.md", "--state", str(state),
                          "--transcript-dir", str(tdir), *_hermetico(tmp_path)])
    assert rc == 0
    assert res["duracion_reloj"] == "37m"


def test_marcador_version2_sin_inicio_degrada_con_aviso(entorno):
    """B-5 (revisión R1): un marcador `version: 2` sin `inicio` desactivaba en silencio el
    filtro por timestamp (`inicio=None` → `_sum_usage_window` no filtra nada) y volvía al bug
    exacto que T-04 arregla, reportando `fuente: medido`. `offsets` ya tenía esta defensa
    (rama "marcador sin offsets"); `inicio` no."""
    tmp_path, tdir, state = entorno
    hace_30_dias = (datetime.now(timezone.utc) - timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
    _write(tdir / "viejo.jsonl", [_rec_ts("viejo", hace_30_dias, inp=777777, out=1)])
    state.write_text(json.dumps({
        "a.md": {"version": 2, "transcriptDir": str(tdir), "offsets": {}}   # sin "inicio"
    }), encoding="utf-8")
    rc, res = _run(None, ["close", "--artefacto", "a.md", "--state", str(state),
                          "--transcript-dir", str(tdir), *_hermetico(tmp_path)])
    assert rc == 0
    assert res["fuente"] == "estimado"
    assert res["tokens_reales"] is None
    assert any("inicio" in a for a in res["avisos"])


def test_marcador_con_inicio_naive_close_no_revienta_y_mide(entorno):
    """B-1 (revisión R1): un `inicio` ISO SIN zona (ni `Z` ni offset — p. ej. un marcador
    editado a mano) hacía morir `close` (`TypeError` sin capturar al restar un datetime
    *naive* de uno *aware* para `duracion_reloj`, en `:491`). `_parse_iso` ahora asume UTC
    cuando falta la zona: `close` sigue midiendo con normalidad, sin reventar."""
    tmp_path, tdir, state = entorno
    inicio_naive = (datetime.now(timezone.utc) - timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%S")
    assert "Z" not in inicio_naive and "+" not in inicio_naive
    state.write_text(json.dumps({
        "a.md": {"version": 2, "inicio": inicio_naive, "transcriptDir": str(tdir), "offsets": {}}
    }), encoding="utf-8")
    _write(tdir / "nuevo.jsonl", [_rec("m1", inp=100, out=10)])
    rc, res = _run(None, ["close", "--artefacto", "a.md", "--state", str(state),
                          "--transcript-dir", str(tdir), *_hermetico(tmp_path)])
    assert rc == 0
    assert res["fuente"] == "medido"
    assert res["duracion_reloj"] is not None


def test_registro_con_timestamp_naive_entre_correctos_se_cuenta(entorno):
    """B-1 (revisión R1): un registro con `timestamp` sin zona, mezclado entre 100 correctos,
    ya NO pierde la ventana entera — antes `_sum_usage_window` lanzaba `TypeError` al comparar
    ese timestamp *naive* con `inicio` *aware*, lo capturaba el `except Exception` de
    `cmd_close` (`:260`/`:491`) y degradaba TODOS los tokens a estimado por un solo registro."""
    tmp_path, tdir, state = entorno
    rc, res_start = _run(None, ["start", "--artefacto", "a.md", "--state", str(state),
                                "--transcript-dir", str(tdir)])
    assert rc == 0
    naive_ahora = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")  # sin 'Z': naive
    lineas = [_rec(f"m{i}", inp=1, out=1) for i in range(100)]
    lineas.append(_rec_ts("naive", naive_ahora, inp=1, out=1))
    _write(tdir / "nuevo.jsonl", lineas)
    rc, res = _run(None, ["close", "--artefacto", "a.md", "--state", str(state),
                          "--transcript-dir", str(tdir), *_hermetico(tmp_path)])
    assert rc == 0
    assert res["fuente"] == "medido"
    assert res["tokens_reales"]["respuestas"] == 101


def test_marcadores_encadenados_dentro_de_60s_duplican_solape(entorno):
    """B-4 (revisión R1, documentado — NO corregido, fuera de alcance declarado): un fichero de
    transcript ya EXISTENTE al hacer `start` queda correctamente baselineado (su contenido previo
    no cuenta) — el hueco está en un fichero NUEVO que aparece DESPUÉS del `start` del siguiente
    marcador (p. ej. un subagente que reescribe/duplica registros en un fichero propio, ver el
    docstring de `_sum_usage_window` sobre 0 intersecciones «medidas, pero no asumidas»): al ser
    la primera vez que ese marcador lo ve, arranca en offset 0, y si sus timestamps caen dentro de
    la tolerancia de 60 s del `inicio` de este marcador, se cuentan otra vez aunque YA los hubiera
    medido el marcador anterior. A mide 100, B mide 105 (100 «reaparecidos» + 5 nuevos) en vez de
    5. No es una regresión (antes de esta iniciativa se recontaba el transcript ENTERO en este
    caso), pero es la grieta que documenta `docs/observability.md` (+EN). Este test fija el
    comportamiento ACTUAL a propósito (no lo arregla) para que no cambie en silencio."""
    tmp_path, tdir, state = entorno
    rc, res_a = _run(None, ["start", "--artefacto", "a.md", "--state", str(state),
                            "--transcript-dir", str(tdir)])
    assert rc == 0
    inicio_a_dt = datetime.strptime(res_a["inicio"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    ts_viejos = (inicio_a_dt + timedelta(seconds=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
    _write(tdir / "principal.jsonl", [_rec_ts(f"m{i}", ts_viejos, inp=10, out=0) for i in range(10)])
    rc, res_close_a = _run(None, ["close", "--artefacto", "a.md", "--state", str(state),
                          "--transcript-dir", str(tdir), *_hermetico(tmp_path)])
    assert rc == 0
    assert res_close_a["tokens_reales"]["entrada"] == 100

    # B arranca casi inmediatamente (< 60 s) tras el close de A; "principal.jsonl" YA existía al
    # arrancar B, así que su `start` lo baselinea correctamente (offset = tamaño actual)
    rc, res_b = _run(None, ["start", "--artefacto", "b.md", "--state", str(state),
                            "--transcript-dir", str(tdir)])
    assert rc == 0
    inicio_b_dt = datetime.strptime(res_b["inicio"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    ts_nuevo = (inicio_b_dt + timedelta(seconds=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    # Un fichero NUEVO aparece DESPUÉS del `start` de B (nunca visto bajo el artefacto "b.md" →
    # offset 0) y "reaparecen" en él los mismos registros que A ya midió, junto a uno genuinamente
    # nuevo — simula un subagente que reescribe contexto ya contado en su propio transcript
    (tdir / "subagents").mkdir(exist_ok=True)
    registros_rotados = [_rec_ts(f"m{i}", ts_viejos, inp=10, out=0) for i in range(10)]
    registros_rotados.append(_rec_ts("mNuevo", ts_nuevo, inp=5, out=0))
    _write(tdir / "subagents" / "rotado.jsonl", registros_rotados)
    rc, res_close_b = _run(None, ["close", "--artefacto", "b.md", "--state", str(state),
                          "--transcript-dir", str(tdir), *_hermetico(tmp_path)])
    assert rc == 0
    # Límite conocido: 105 (100 «reaparecidos» + 5 nuevos), no 5 — ver nota en observability.md
    assert res_close_b["tokens_reales"]["entrada"] == 105


def test_con_90s_de_separacion_no_hay_solape(entorno):
    """Contraste del mismo B-4: si B arranca fuera de la tolerancia de 60 s respecto a los
    timestamps ya medidos por A, no hay doble conteo (5, el valor correcto)."""
    tmp_path, tdir, state = entorno
    rc, res_a = _run(None, ["start", "--artefacto", "a.md", "--state", str(state),
                            "--transcript-dir", str(tdir)])
    assert rc == 0
    inicio_a_dt = datetime.strptime(res_a["inicio"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    ts_viejos = (inicio_a_dt + timedelta(seconds=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
    _write(tdir / "nuevo.jsonl", [_rec_ts(f"m{i}", ts_viejos, inp=10, out=0) for i in range(10)])
    rc, res_close_a = _run(None, ["close", "--artefacto", "a.md", "--state", str(state),
                          "--transcript-dir", str(tdir), *_hermetico(tmp_path)])
    assert rc == 0
    assert res_close_a["tokens_reales"]["entrada"] == 100

    # Marcador B se escribe a mano con `inicio` 90 s después de los timestamps viejos
    inicio_b_forzado = (inicio_a_dt + timedelta(seconds=95)).strftime("%Y-%m-%dT%H:%M:%SZ")
    estado = json.loads(state.read_text(encoding="utf-8"))
    estado["b.md"] = {"version": 2, "inicio": inicio_b_forzado, "transcriptDir": str(tdir),
                       "offsets": {}}
    state.write_text(json.dumps(estado), encoding="utf-8")
    ts_nuevo = (datetime.strptime(inicio_b_forzado, "%Y-%m-%dT%H:%M:%SZ")
                .replace(tzinfo=timezone.utc) + timedelta(seconds=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    with open(tdir / "nuevo.jsonl", "a", encoding="utf-8") as f:
        f.write(_rec_ts("mNuevo", ts_nuevo, inp=5, out=0) + "\n")
    rc, res_close_b = _run(None, ["close", "--artefacto", "b.md", "--state", str(state),
                          "--transcript-dir", str(tdir), *_hermetico(tmp_path)])
    assert rc == 0
    assert res_close_b["tokens_reales"]["entrada"] == 5


# ------------------------------------------------------------------ € y horas

def test_eur_con_precios_fiables(entorno):
    tmp, tdir, state = entorno
    rates = _rates(tmp, verificado=HOY)
    res = _start_close(tdir, state, antes=[],
                       despues=[_rec("m1", inp=1_000_000, out=100_000)],
                       close_args=["--rates", rates])
    # (1M×15 + 0,1M×75) USD/M × 0,92 = (15+7,5)×0,92 = 20,70 €
    assert res["eur"] == pytest.approx(20.70, abs=0.01)


def test_eur_null_sin_verificadoEl(entorno):
    tmp, tdir, state = entorno
    rates = _rates(tmp, verificado=None)
    res = _start_close(tdir, state, antes=[], despues=[_rec("m1", inp=1000, out=100)],
                       close_args=["--rates", rates])
    assert res["eur"] is None
    assert any("rates-verify" in a for a in res["avisos"])


def test_cache_sin_precio_valorada_a_cero_con_aviso(entorno):
    tmp, tdir, state = entorno
    rates = _rates(tmp, verificado=HOY)
    res = _start_close(tdir, state, antes=[],
                       despues=[_rec("m1", inp=1_000_000, out=0, cr=5_000_000)],
                       close_args=["--rates", rates])
    assert res["eur"] == pytest.approx(13.80, abs=0.01)  # solo el input
    assert any("cache_lectura" in a for a in res["avisos"])
    assert res["tokens_reales"]["cache_lectura"] == 5_000_000  # se informa igualmente


def test_horas_excluyen_lectura_de_cache(entorno):
    _, tdir, state = entorno
    res = _start_close(tdir, state, antes=[],
                       despues=[_rec("m1", inp=100_000, cc=140_000, out=60_000, cr=9_000_000)],
                       close_args=["--ratio", "300000"])
    # facturables = 100k+140k+60k = 300k → 1,0 h (la lectura de caché NO computa)
    assert res["horas_ia"] == 1.0
    assert res["duracion"] == "1h"


def test_ratio_de_calibration_mediana(entorno, tmp_path):
    tmp, tdir, state = entorno
    cal = tmp_path / "CALIBRATION.md"
    cal.write_text(
        "| Iniciativa | tokens/hora (medido) |\n|---|---|\n"
        "| a | 200000 |\n| b | 400.000 |\n| c | ~250000 |\n", encoding="utf-8")
    res = _start_close(tdir, state, antes=[],
                       despues=[_rec("m1", inp=250_000)],
                       close_args=["--calibration", str(cal)])
    assert res["ratio_usado"] == 250_000  # mediana de {200k, 250k, 400k}
    assert "CALIBRATION" in res["ratio_origen"]
    assert res["horas_ia"] == 1.0


def test_ratio_ignora_filas_marcadas_estimado(entorno, tmp_path):
    """T-17 (arista E7): una fila cuyo `tokens/hora` NO se midió se marca `(estimado)` en la celda
    y queda FUERA de la mediana. Sin el filtro, la mediana se alimenta de su propia salida (la fila
    estimada suele traer el ratio vigente heredado) y la calibración se vuelve circular.

    El caso está construido para que el filtro sea VISIBLE: con la fila estimada dentro, la mediana
    de {200k, 250k, 400k, 1M} sería 325k; sin ella, la mediana de {200k, 250k, 400k} es 250k."""
    tmp, tdir, state = entorno
    cal = tmp_path / "CALIBRATION.md"
    cal.write_text(
        "| Iniciativa | tokens/hora (medido) |\n|---|---|\n"
        "| a | 200000 |\n| b | 400.000 |\n| c | ~250000 |\n"
        "| d | **(estimado)** -- heredó el ratio vigente 1000000, no lo midió |\n",
        encoding="utf-8")
    res = _start_close(tdir, state, antes=[],
                       despues=[_rec("m1", inp=250_000)],
                       close_args=["--calibration", str(cal)])
    assert res["ratio_usado"] == 250_000, (
        "la fila (estimado) no puede entrar en la mediana; con ella saldría 325000")
    assert res["ratio_origen"] == "CALIBRATION.md (mediana de 3)", res["ratio_origen"]


def test_ratio_cuenta_la_fila_sin_marca(entorno, tmp_path):
    """La otra mitad del filtro: una fila SIN la marca sigue contando. El mismo fichero del test
    anterior con `(estimado)` quitado vuelve a dar 4 muestras y mediana 325k — si este test pasara
    con 3, el filtro estaría descartando filas buenas."""
    tmp, tdir, state = entorno
    cal = tmp_path / "CALIBRATION.md"
    cal.write_text(
        "| Iniciativa | tokens/hora (medido) |\n|---|---|\n"
        "| a | 200000 |\n| b | 400.000 |\n| c | ~250000 |\n"
        "| d | 1000000 |\n", encoding="utf-8")
    res = _start_close(tdir, state, antes=[],
                       despues=[_rec("m1", inp=325_000)],
                       close_args=["--calibration", str(cal)])
    assert res["ratio_usado"] == 325_000, "sin marca, la 4.a fila cuenta (mediana de 250k y 400k)"
    assert res["ratio_origen"] == "CALIBRATION.md (mediana de 4)", res["ratio_origen"]


def test_ratio_ignora_la_marca_en_otra_columna_y_en_mayusculas(entorno, tmp_path):
    """Gap B-11: el filtro miraba SOLO la celda de `tokens/hora` y SOLO en minúsculas. Quien marca
    una fila la marca donde le cabe —casi siempre en la celda de notas— y escribe «(Estimado)» tan
    a menudo como «(estimado)», así que las dos filas de abajo entraban en la mediana pese a estar
    marcadas: 325k en vez de 250k, y la calibración volvía a comerse su propia salida."""
    tmp, tdir, state = entorno
    cal = tmp_path / "CALIBRATION.md"
    cal.write_text(
        "| Iniciativa | tokens/hora (medido) | Notas |\n|---|---|---|\n"
        "| a | 200000 | medido |\n| b | 400.000 | medido |\n| c | ~250000 | medido |\n"
        "| d | 1000000 | **(Estimado)**: heredó el ratio vigente, no lo midió |\n",
        encoding="utf-8")
    res = _start_close(tdir, state, antes=[],
                       despues=[_rec("m1", inp=250_000)],
                       close_args=["--calibration", str(cal)])
    assert res["ratio_usado"] == 250_000, (
        "la marca vale en cualquier celda de la fila y en cualquier caja; con la fila dentro "
        "saldría 325000")
    assert res["ratio_origen"] == "CALIBRATION.md (mediana de 3)", res["ratio_origen"]


def test_ratio_default_marcado_no_calibrado(entorno, tmp_path):
    """Sin CALIBRATION.md se usa el default y se marca como no calibrado.
    El test apunta --calibration a una ruta INEXISTENTE a propósito: si no, leería
    el CALIBRATION.md real del repo (que ya está calibrado) y el resultado dependería
    del cwd — así fallaba al crear el fichero de calibración de verdad."""
    _, tdir, state = entorno
    inexistente = tmp_path / "no-hay" / "CALIBRATION.md"
    res = _start_close(tdir, state, antes=[], despues=[_rec("m1", inp=100)],
                       close_args=["--calibration", str(inexistente)])
    assert res["ratio_usado"] == um.DEFAULT_RATIO
    assert "no calibrado" in res["ratio_origen"]


# --------------------------------------------------------------- idempotencia

def test_reclose_misma_ventana_sustituye(entorno):
    """Re-cerrar el mismo artefacto re-mide la MISMA ventana (sustituye, no acumula)."""
    _, tdir, state = entorno
    res1 = _start_close(tdir, state, antes=[], despues=[_rec("m1", inp=100, out=10)])
    rc, res2 = _run(None, ["close", "--artefacto", "a.md", "--state", str(state),
                           "--transcript-dir", str(tdir)])
    assert res2["tokens_reales"]["entrada"] == res1["tokens_reales"]["entrada"] == 100


def test_snapshot_identity_survives_reclose(entorno):
    """Copies of cumulative snapshots can identify their source and shared window."""
    _, tdir, state = entorno
    first = _start_close(tdir, state, antes=[], despues=[_rec("first", inp=150)])
    with (tdir / "sesion.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(_rec("second", inp=50) + "\n")
    rc, second = _run(None, ["close", "--artefacto", "a.md", "--state", str(state),
                           "--transcript-dir", str(tdir)])
    assert rc == 0
    assert first["fuente_id"] == second["fuente_id"]
    assert "ventana_id" in first, first
    assert "ventana_id" in second, second
    assert first["ventana_id"] == second["ventana_id"]
    assert first["revision_medicion"] == 1 and second["revision_medicion"] == 2
    assert second["tokens_reales"]["entrada"] == 200
    assert str(tdir) not in first["fuente_id"]
    saved = json.loads(state.read_text(encoding="utf-8"))["a.md"]
    assert saved["revision_medicion"] == 2


def test_new_start_has_distinct_window_even_at_same_time(entorno, monkeypatch):
    _, tdir, state = entorno
    monkeypatch.setattr(um, "_now_iso", lambda: "2026-10-11T00:00:00Z")
    args = ["start", "--artefacto", "a.md", "--state", str(state),
            "--transcript-dir", str(tdir)]
    _run(None, args)
    first = json.loads(state.read_text(encoding="utf-8"))["a.md"]["ventana_id"]
    _run(None, args)
    second = json.loads(state.read_text(encoding="utf-8"))["a.md"]["ventana_id"]
    assert first != second


def test_legacy_marker_gets_identity_on_first_measured_close(entorno):
    _, tdir, state = entorno
    state.write_text(json.dumps({"a.md": {"version": 2, "inicio": um._now_iso(),
                                          "transcriptDir": str(tdir), "offsets": {}}}),
                     encoding="utf-8")
    _write(tdir / "sesion.jsonl", [_rec("legacy", inp=150)])
    args = ["close", "--artefacto", "a.md", "--state", str(state),
            "--transcript-dir", str(tdir)]
    _, first = _run(None, args)
    _, second = _run(None, args)
    assert "ventana_id" in first, first
    assert "ventana_id" in second, second
    assert first["ventana_id"] == second["ventana_id"]
    assert (first["revision_medicion"], second["revision_medicion"]) == (1, 2)


def test_failed_state_write_emits_no_persisted_identity(entorno, monkeypatch):
    _, tdir, state = entorno
    _write(tdir / "sesion.jsonl", [])
    _run(None, ["start", "--artefacto", "a.md", "--state", str(state),
                "--transcript-dir", str(tdir)])
    with (tdir / "sesion.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(_rec("response", inp=150) + "\n")
    def fail_replace(*args):
        raise PermissionError("synthetic state write failure")
    monkeypatch.setattr(um.os, "replace", fail_replace)
    rc, result = _run(None, ["close", "--artefacto", "a.md", "--state", str(state),
                           "--transcript-dir", str(tdir)])
    assert rc == 0 and result["tokens_reales"]["entrada"] == 150
    assert result["medicion_persistida"] is False
    assert not any(key in result for key in ("fuente_id", "ventana_id", "revision_medicion"))
    assert any("guardar" in warning for warning in result["avisos"])


def test_estimated_close_has_no_measurement_identity(entorno):
    _, tdir, state = entorno
    result = _start_close(tdir, state, antes=[], despues=[])
    assert result["fuente"] == "estimado"
    assert not any(key in result for key in ("fuente_id", "ventana_id", "revision_medicion"))


def test_marcadores_concurrentes_independientes(entorno):
    _, tdir, state = entorno
    _write(tdir / "sesion.jsonl", [])
    for art in ("spec.md", "evaluation.md"):
        rc, _ = _run(None, ["start", "--artefacto", art, "--state", str(state),
                            "--transcript-dir", str(tdir)])
        assert rc == 0
    with open(tdir / "sesion.jsonl", "a", encoding="utf-8") as f:
        f.write(_rec("m1", inp=100, out=10) + "\n")
    for art in ("spec.md", "evaluation.md"):
        rc, res = _run(None, ["close", "--artefacto", art, "--state", str(state),
                              "--transcript-dir", str(tdir)])
        assert res["tokens_reales"]["entrada"] == 100  # cada marcador, su ventana

    rc, st = _run(None, ["status", "--state", str(state)])
    assert rc == 0 and len(st["marcadores"]) == 2
    assert all(m["cerrado"] for m in st["marcadores"])


# ----------------------------------------------------------------- fmt (C-08)

@pytest.mark.parametrize("horas,esperado", [
    ("0,53", "32m"),      # el caso del usuario
    ("1,53", "1h 32m"),
    ("1.25", "1h 15m"),
    ("18", "18h"),
    ("0", "0m"),
    ("0,005", "0m"),      # <1 min redondea a 0m
    ("0,999", "1h"),      # 59,94 min → 60 → 1h
    ("2", "2h"),
])
def test_fmt(horas, esperado):
    rc, out = _run(None, ["fmt", horas])
    assert rc == 0 and out == esperado


def test_fmt_negativo_error():
    rc, out = _run(None, ["fmt", "-1"])
    assert rc == 2


def test_fmt_infinito_no_crashea():
    rc, out = _run(None, ["fmt", "inf"])
    assert rc == 2  # error limpio, no traceback


# ------------------------------------------------- robustez (revisión lente B)

def test_calibration_notacion_k_y_miles(entorno, tmp_path):
    """'300k' y '300,000' deben leerse como 300000, no 300 (bug alta de la revisión)."""
    tmp, tdir, state = entorno
    cal = tmp_path / "CALIBRATION.md"
    cal.write_text(
        "| slug | tokens/hora |\n|---|---|\n"
        "| a | 300k |\n| b | 300.000 |\n| c | 300,000 |\n", encoding="utf-8")
    res = _start_close(tdir, state, antes=[], despues=[_rec("m1", inp=300_000)],
                       close_args=["--calibration", str(cal)])
    assert res["ratio_usado"] == 300_000
    assert res["horas_ia"] == 1.0


def test_calibration_ignora_tablas_posteriores_y_fuera_de_rango(entorno, tmp_path):
    tmp, tdir, state = entorno
    cal = tmp_path / "CALIBRATION.md"
    cal.write_text(
        "| slug | tokens/hora |\n|---|---|\n| a | 250000 |\n"
        "\n## Otra tabla\n\n| fecha | precio |\n|---|---|\n| 2026-01-01 | 15 |\n",
        encoding="utf-8")
    res = _start_close(tdir, state, antes=[], despues=[_rec("m1", inp=250_000)],
                       close_args=["--calibration", str(cal)])
    assert res["ratio_usado"] == 250_000  # el '15' de la otra tabla NO entra en la mediana


def test_state_corrupto_degrada_sin_crashear(entorno):
    """Marcador corrupto dentro de un objeto → exit 0 y degradación con aviso (contrato 'nunca bloquea')."""
    _, tdir, state = entorno
    _write(tdir / "sesion.jsonl", [_rec("m1", inp=10)])
    for corrupto in ('{"a.md": 5}',):
        state.write_text(corrupto, encoding="utf-8")
        rc, res = _run(None, ["close", "--artefacto", "a.md", "--state", str(state),
                              "--transcript-dir", str(tdir)])
        assert rc == 0 and res["fuente"] == "estimado", corrupto
        rc, _ = _run(None, ["status", "--state", str(state)])
        assert rc == 0
        state.write_text(corrupto, encoding="utf-8")
        rc, _ = _run(None, ["start", "--artefacto", "b.md", "--state", str(state),
                            "--transcript-dir", str(tdir)])
        assert rc == 0


def test_state_ilegible_no_se_sobrescribe(entorno):
    """Revisión intento 1 (gap 3): ilegible o raíz no objeto ≠ vacío. start/close no escriben y
    salen con exit 3 (la medición degrada: el ciclo sigue con estimación); status solo avisa."""
    _, tdir, state = entorno
    _write(tdir / "sesion.jsonl", [_rec("m1", inp=10)])
    for corrupto in ('["x"]', "{esto no es json", '{"spec": {"inicio": "2026'):
        state.write_text(corrupto, encoding="utf-8")
        for argv in (["start", "--artefacto", "b.md"], ["close", "--artefacto", "a.md"]):
            rc, res = _run(None, argv + ["--state", str(state), "--transcript-dir", str(tdir)])
            assert rc == 3, (corrupto, argv, rc, res)
            assert res["ok"] is False and "ilegible" in res["error"], res
            assert state.read_text(encoding="utf-8") == corrupto, "el estado ilegible se sobrescribió"
        rc, res = _run(None, ["status", "--state", str(state)])
        assert rc == 0 and res["marcadores"] == [] and res.get("avisos"), res


def test_state_con_bom_conserva_marcadores(entorno):
    _, tdir, state = entorno
    _write(tdir / "sesion.jsonl", [_rec("m1", inp=10)])
    previo = {"spec": {"version": 2, "inicio": "2026-11-09T00:00:00Z", "offsets": {}}}
    state.write_bytes(b"\xef\xbb\xbf" + json.dumps(previo).encode("utf-8"))
    rc, _ = _run(None, ["start", "--artefacto", "plan", "--state", str(state),
                        "--transcript-dir", str(tdir)])
    assert rc == 0
    assert sorted(json.loads(state.read_text(encoding="utf-8-sig"))) == ["plan", "spec"]


def test_marcador_sin_offsets_degrada_con_aviso(entorno):
    """Marcador viejo/a mano sin offsets: NO contar todo el histórico como ventana."""
    _, tdir, state = entorno
    _write(tdir / "sesion.jsonl", [_rec("m1", inp=999_999)])
    state.write_text(json.dumps({"a.md": {"inicio": "2026-08-11T00:00:00Z"}}), encoding="utf-8")
    rc, res = _run(None, ["close", "--artefacto", "a.md", "--state", str(state),
                          "--transcript-dir", str(tdir)])
    assert rc == 0 and res["fuente"] == "estimado"
    assert any("sin offsets" in a for a in res["avisos"])


def test_fichero_truncado_tras_marcador_avisa_y_relee(entorno):
    _, tdir, state = entorno
    _write(tdir / "sesion.jsonl", [_rec("viejo", inp=5000, out=5000)] * 3)
    rc, _ = _run(None, ["start", "--artefacto", "a.md", "--state", str(state),
                        "--transcript-dir", str(tdir)])
    _write(tdir / "sesion.jsonl", [_rec("nuevo", inp=777, out=111)])  # truncado+reescrito
    rc, res = _run(None, ["close", "--artefacto", "a.md", "--state", str(state),
                          "--transcript-dir", str(tdir)])
    assert rc == 0 and res["fuente"] == "medido"
    assert res["tokens_reales"]["entrada"] == 777  # releído completo, no perdido
    assert any("truncado" in a for a in res["avisos"])


def test_usage_no_numerico_no_revienta_la_ventana(entorno):
    _, tdir, state = entorno
    malo = json.dumps({"type": "assistant", "message": {"id": "mx", "usage": {
        "input_tokens": "N/A", "output_tokens": 7}}})
    res = _start_close(tdir, state, antes=[], despues=[_rec("m1", inp=500), malo])
    assert res["fuente"] == "medido"
    assert res["tokens_reales"]["entrada"] == 500  # el válido no se pierde
    assert res["tokens_reales"]["salida"] == 7     # el campo bueno del malo se suma
    assert any("no numéricos" in a for a in res["avisos"])


def test_registros_sin_id_no_colapsan(entorno):
    _, tdir, state = entorno
    sin_id = [json.dumps({"type": "assistant", "message": {"usage": {
        "input_tokens": n, "output_tokens": 0}}}) for n in (100, 900)]
    res = _start_close(tdir, state, antes=[], despues=sin_id)
    assert res["tokens_reales"]["entrada"] == 1000  # 100+900, no solo el último
    assert res["tokens_reales"]["respuestas"] == 2


def test_ratio_cero_rechazado_y_precios_a_cero_no_fiables(entorno):
    tmp, tdir, state = entorno
    # --ratio 0 debe rechazarse como error de uso (no caer al default en silencio)
    _write(tdir / "s.jsonl", [])
    with pytest.raises(SystemExit):
        _run(None, ["close", "--artefacto", "a.md", "--state", str(state),
                    "--transcript-dir", str(tdir), "--ratio", "0"])
    # precios input/output a 0 → no fiables aunque verificadoEl sea reciente (C-01/T-02)
    rates = _rates(tmp, input_p=0, output_p=0, verificado=HOY)
    res = _start_close(tdir, state, antes=[], despues=[_rec("m1", inp=1000)],
                       close_args=["--rates", rates])
    assert res["eur"] is None


def test_usd_sin_tipo_de_cambio_no_asume_paridad(entorno, tmp_path):
    tmp, tdir, state = entorno
    f = tmp_path / "rates-sin-fx.json"
    f.write_text(json.dumps({"precioTokens": {
        "moneda": "USD", "input": 15.0, "output": 75.0, "verificadoEl": HOY}}),
        encoding="utf-8")
    res = _start_close(tdir, state, antes=[], despues=[_rec("m1", inp=1_000_000)],
                       close_args=["--rates", str(f)])
    assert res["eur"] is None  # sin fx no se inventa 1:1
    assert any("tipoCambio" in a for a in res["avisos"])


# --------------------------------------------- localizacion de transcripciones (sin --transcript-dir)
#
# GOT-010: los 28 tests de arriba inyectan --transcript-dir, así que
# _project_transcript_dir() tenía cobertura cero. Estos ejercitan la codificación del
# cwd (HOME/cwd redirigidos a tmp_path) SIN ese flag. Oráculo: nombres de carpeta REALES
# de ~/.claude/projects/ en esta máquina (T-01 de usage-meter-transcripts, 2026-09-10).

def test_encoding_ruta_windows_con_espacios_y_puntos():
    # Carpeta real observada en esta máquina para este mismo repo (con espacios y puntos).
    cwd = r"C:\Users\usuario\OneDrive - Empresa Ejemplo S.L\claude-cowork\custom-agents"
    esperado = "C--Users-usuario-OneDrive---Empresa-Ejemplo-S-L-claude-cowork-custom-agents"
    assert um._encode_cwd(cwd) == esperado


def test_encoding_ruta_windows_con_segmento_oculto():
    # Variante de la segunda carpeta real de esta máquina (`.claude-mem-observer`), con un
    # segmento extra CON ESPACIO para que discrimine de la regex vieja `[/\\.:]` (que no
    # toca espacios ni barras): con ambas regexes el segmento oculto sale igual, así que
    # sin el espacio este test no distinguía el fix del bug (gap B-7 de la revisión).
    # Ninguna carpeta real de esta máquina contiene '_'; ese supuesto queda en el
    # docstring de `_encode_cwd`, no en un test (criterio de aceptación de T-01).
    cwd = r"C:\Users\usuario\.claude-mem-observer\my sessions"
    esperado = "C--Users-usuario--claude-mem-observer-my-sessions"
    assert um._encode_cwd(cwd) == esperado


def test_encoding_ruta_posix_sin_caracteres_especiales():
    # Sin regresión en Linux/CI: una ruta POSIX simple sigue codificando solo las '/'.
    assert um._encode_cwd("/home/u/proj") == "-home-u-proj"


def test_project_transcript_dir_localiza_sin_transcript_dir(monkeypatch, tmp_path):
    # HOME (y USERPROFILE en Windows, que Path.home() consulta) redirigidos a tmp_path;
    # cwd redirigido a un `cwd` LITERAL (no bajo tmp_path: no hace falta que exista en
    # disco, solo que os.getcwd() lo devuelva). El nombre de carpeta esperado es el
    # LITERAL real de esta máquina (oráculo), no una llamada a `_encode_cwd` (gap B-3 de
    # la revisión: usar la función bajo prueba para fabricar su propio oráculo es una
    # tautología que no detectaría una regresión en la propia función).
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    cwd_literal = r"C:\Users\usuario\OneDrive - Empresa Ejemplo S.L\claude-cowork\custom-agents"
    encoded_literal = "C--Users-usuario-OneDrive---Empresa-Ejemplo-S-L-claude-cowork-custom-agents"
    (home / ".claude" / "projects" / encoded_literal).mkdir(parents=True)
    monkeypatch.setattr(um.os, "getcwd", lambda: cwd_literal)
    monkeypatch.setattr(um.Path, "home", classmethod(lambda cls: home))
    resultado = um._project_transcript_dir()
    assert resultado is not None
    assert resultado.name == encoded_literal


def test_project_transcript_dir_ausente_devuelve_none(monkeypatch, tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setattr(um.os, "getcwd", lambda: str(tmp_path / "no-tiene-carpeta"))
    monkeypatch.setattr(um.Path, "home", classmethod(lambda cls: home))
    assert um._project_transcript_dir() is None


def test_project_transcript_dir_respaldo_root_sin_permiso_no_revienta(monkeypatch, tmp_path):
    """CI (y cualquier contenedor) corre como usuario normal: `/root` responde PermissionError.
    Localizar la carpeta es best-effort — devuelve None, no tumba la medicion. Sin este caso el
    fallo solo se veia en CI, porque en Windows `/root` ni existe."""
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setattr(um.os, "getcwd", lambda: str(tmp_path / "sin-carpeta"))
    real_path_cls = um.Path

    class _NiegaRoot(real_path_cls):
        pass

    def _path_que_niega_root(*args, **kwargs):
        p = real_path_cls(*args, **kwargs)
        if str(args[0] if args else "").startswith("/root"):
            class _Denegado:
                def __truediv__(self, _otro):
                    return self

                def is_dir(self):
                    raise PermissionError(13, "Permission denied", "/root/.claude/projects")

            return _Denegado()
        return p

    _path_que_niega_root.home = lambda: home
    monkeypatch.setattr(um, "Path", _path_que_niega_root)
    assert um._project_transcript_dir() is None


def test_project_transcript_dir_respaldo_root(monkeypatch, tmp_path):
    # Gap B-8: el respaldo `Path("/root/.claude/projects")` estaba sin cobertura. `Path.home()`
    # (Windows y POSIX) apunta a un tmp_path SIN carpeta de proyecto; se ejercita el respaldo
    # sustituyendo directamente `um.Path` por un patch que redirige "/root" a otro tmp_path
    # con la carpeta ya creada.
    home_vacio = tmp_path / "home-sin-proyecto"
    home_vacio.mkdir()
    root_falso = tmp_path / "root-falso"
    cwd_literal = r"C:\Users\usuario\OneDrive - Empresa Ejemplo S.L\claude-cowork\custom-agents"
    encoded_literal = "C--Users-usuario-OneDrive---Empresa-Ejemplo-S-L-claude-cowork-custom-agents"
    (root_falso / ".claude" / "projects" / encoded_literal).mkdir(parents=True)
    monkeypatch.setenv("HOME", str(home_vacio))
    monkeypatch.setenv("USERPROFILE", str(home_vacio))
    monkeypatch.setattr(um.os, "getcwd", lambda: cwd_literal)

    # Se sustituye `um.Path` por una FUNCION que delega en la clase real y redirige la ruta
    # del respaldo. Subclasear `pathlib.Path` no es portable entre versiones (en 3.11 exige
    # `_flavour`, en 3.12+ resuelve los args en `__init__`): la CI corre 3.11 y el desarrollo 3.13.
    real_path_cls = um.Path

    def _path_redirigido(*args, **kwargs):
        if len(args) == 1 and str(args[0]) == "/root/.claude/projects":
            return real_path_cls(root_falso, ".claude", "projects")
        return real_path_cls(*args, **kwargs)

    _path_redirigido.home = lambda: home_vacio
    monkeypatch.setattr(um, "Path", _path_redirigido)

    resultado = um._project_transcript_dir()
    assert resultado is not None
    assert resultado.name == encoded_literal


def test_close_sin_transcript_dir_usa_localizacion_real(monkeypatch, tmp_path):
    # Extremo a extremo: close SIN --transcript-dir encuentra la carpeta creada con el
    # nombre codificado y devuelve fuente="medido" (el criterio de aceptación de T-01).
    # El `cwd` y su nombre de carpeta esperado son LITERALES (segunda carpeta real de
    # esta máquina), no el resultado de llamar a `_encode_cwd` (gap B-3): así, si la
    # codificación se rompiera, el fixture seguiría teniendo el nombre CORRECTO y el
    # test detectaría el fallo en vez de "seguir la corrupción" del código bajo prueba.
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    cwd_literal = r"C:\Users\usuario\.claude-mem-observer\sessions"
    encoded_literal = "C--Users-usuario--claude-mem-observer-sessions"
    tdir = home / ".claude" / "projects" / encoded_literal
    tdir.mkdir(parents=True)
    _write(tdir / "sesion.jsonl", [_rec("m1", inp=1000, out=500)])
    monkeypatch.setattr(um.os, "getcwd", lambda: cwd_literal)
    monkeypatch.setattr(um.Path, "home", classmethod(lambda cls: home))
    state = tmp_path / "usage-state.json"
    rc, _ = _run(None, ["start", "--artefacto", "b.md", "--state", str(state)])
    assert rc == 0
    with open(tdir / "sesion.jsonl", "a", encoding="utf-8") as f:
        f.write(_rec("m2", inp=200, out=100) + "\n")
    rc, res = _run(None, ["close", "--artefacto", "b.md", "--state", str(state),
                          "--calibration", str(tmp_path / "no-existe-CALIBRATION.md")])
    assert rc == 0
    assert res["fuente"] == "medido"


def test_state_interleaved_saves_keep_their_own_payload(tmp_path, monkeypatch):
    """A second writer must not consume or overwrite the first writer's temporary."""
    state = tmp_path / "state.json"
    replace = um.os.replace
    interleaved = False
    sources = []
    def racing_replace(source, target):
        nonlocal interleaved
        sources.append(str(source))
        if not interleaved:
            interleaved = True
            warnings = []
            assert um._save_state(state, {"inner": {"value": 2}}, warnings), warnings
        replace(source, target)
    monkeypatch.setattr(um.os, "replace", racing_replace)
    warnings = []
    assert um._save_state(state, {"outer": {"value": 1}}, warnings), warnings
    assert len(set(sources)) == 2
    assert json.loads(state.read_text(encoding="utf-8")) == {"outer": {"value": 1}}
    assert not list(tmp_path.glob("*.tmp"))


@pytest.mark.parametrize("winerror", [5, 32, 33])
def test_state_windows_transient_replace_has_bounded_delay(tmp_path, monkeypatch, winerror):
    from types import SimpleNamespace
    state = tmp_path / "state.json"
    replace = um.os.replace
    calls, delays = [], []
    monkeypatch.setattr(um, "_STATE_WINDOWS", True, raising=False)
    monkeypatch.setattr(um, "time", SimpleNamespace(sleep=delays.append), raising=False)
    def transient(source, target):
        calls.append(str(source))
        if len(calls) == 1:
            error = OSError("synthetic transient replacement error")
            error.winerror = winerror
            raise error
        replace(source, target)
    monkeypatch.setattr(um.os, "replace", transient)
    assert um._save_state(state, {"saved": {"value": 1}})
    assert len(calls) == 2 and len(set(calls)) == 1 and delays == [.02]
    assert json.loads(state.read_text(encoding="utf-8")) == {"saved": {"value": 1}}


@pytest.mark.parametrize("windows,winerror", [(False, 5), (True, 112), (True, None)])
def test_state_other_errors_do_not_retry(tmp_path, monkeypatch, windows, winerror):
    from types import SimpleNamespace
    state = tmp_path / "state.json"
    state.write_text('{"old": {"value": 1}}', encoding="utf-8")
    before = state.read_bytes()
    calls, delays, warnings = [], [], []
    monkeypatch.setattr(um, "_STATE_WINDOWS", windows, raising=False)
    monkeypatch.setattr(um, "time", SimpleNamespace(sleep=delays.append), raising=False)
    def rejected(source, target):
        calls.append(str(source))
        error = OSError("synthetic permanent error")
        error.winerror = winerror
        raise error
    monkeypatch.setattr(um.os, "replace", rejected)
    assert not um._save_state(state, {"new": {"value": 2}}, warnings)
    assert len(calls) == 1 and not delays and warnings
    assert state.read_bytes() == before
    assert not list(tmp_path.glob("*.tmp"))


def test_state_exhausted_replacements_preserve_previous_state(tmp_path, monkeypatch):
    from types import SimpleNamespace
    state = tmp_path / "state.json"
    state.write_text('{"old": {"value": 1}}', encoding="utf-8")
    before = state.read_bytes()
    calls, delays, warnings = [], [], []
    monkeypatch.setattr(um, "_STATE_WINDOWS", True, raising=False)
    monkeypatch.setattr(um, "time", SimpleNamespace(sleep=delays.append), raising=False)
    def rejected(source, target):
        calls.append(str(source))
        error = PermissionError("synthetic busy target")
        error.winerror = 5
        raise error
    monkeypatch.setattr(um.os, "replace", rejected)
    assert not um._save_state(state, {"new": {"value": 2}}, warnings)
    assert len(calls) == 4 and delays == [.02, .04, .08]
    assert state.read_bytes() == before and warnings
    assert not list(tmp_path.glob("*.tmp"))


def test_state_existing_temporary_is_not_owned_or_deleted(tmp_path, monkeypatch):
    from types import SimpleNamespace
    state = tmp_path / "state.json"
    token = "a" * 32
    monkeypatch.setattr(um.uuid, "uuid4", lambda: SimpleNamespace(hex=token))
    sentinel = tmp_path / ("state.json." + str(um.os.getpid()) + "." + token + ".tmp")
    sentinel.write_bytes(b"foreign bytes")
    warnings = []
    assert not um._save_state(state, {"new": {"value": 1}}, warnings)
    assert sentinel.read_bytes() == b"foreign bytes" and not state.exists()


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))


# ------------------------------------------------------------------ procedencia y cobertura (D-086)

def test_procedencia_medida_completa_con_subagente_y_tarifa(entorno):
    """Tokens medidos, coste estimado y cobertura van SEPARADOS en claves planas aditivas."""
    tmp, tdir, state = entorno
    rates = _rates(tmp, verificado=HOY, extra={"cacheCreacion": 18.75, "cacheLectura": 1.5})
    _write(tdir / "sesion.jsonl", [])
    rc, _ = _run(None, ["start", "--artefacto", "a.md", "--state", str(state), "--transcript-dir", str(tdir)])
    with open(tdir / "sesion.jsonl", "a", encoding="utf-8") as f:
        f.write(_rec("m1", inp=1000, out=100, cr=50) + "\n")
    sub = tdir / "sesion" / "subagents"   # T-11: el subagente vive bajo la carpeta de SU sesión
    sub.mkdir(parents=True)
    _write(sub / "agent-x.jsonl", [_rec("s1", inp=10, out=1)])
    rc, res = _run(None, ["close", "--artefacto", "a.md", "--state", str(state), "--transcript-dir", str(tdir),
                          "--rates", rates])
    assert rc == 0 and res["fuente"] == "medido"
    assert res["tokens_procedencia"] == "transcript" and res["tokens_cobertura"] == "completa"
    assert (res["transcripts_leidos"], res["transcripts_subagente"], res["transcripts_con_error"]) == (2, 1, 0)
    assert res["coste_procedencia"] == "estimado_tarifa" and res["coste_cobertura"] == "completa"
    assert res["coste_sin_precio"] == [] and res["tarifa_verificada_el"] == HOY


def test_procedencia_coste_incompleto_si_una_clase_no_tiene_precio(entorno):
    tmp, tdir, state = entorno
    rates = _rates(tmp, verificado=HOY)
    res = _start_close(tdir, state, antes=[], despues=[_rec("m1", inp=1000, out=0, cr=5000)],
                       close_args=["--rates", rates])
    assert res["eur"] is not None and res["coste_procedencia"] == "estimado_tarifa"
    assert res["coste_cobertura"] == "incompleta" and res["coste_sin_precio"] == ["cache_lectura"]


def test_procedencia_sin_coste_y_sin_medida_no_se_presentan_como_cero(entorno, tmp_path):
    tmp, tdir, state = entorno
    res = _start_close(tdir, state, antes=[], despues=[_rec("m1", inp=1000, out=100)],
                       close_args=["--rates", _rates(tmp, verificado=None)])
    assert res["tokens_procedencia"] == "transcript" and res["eur"] is None
    assert res["coste_procedencia"] == "sin_coste" and res["coste_cobertura"] == "sin_coste"
    st = tmp_path / "otro.json"
    _run(None, ["start", "--artefacto", "b.md", "--state", str(st), "--transcript-dir", str(tmp_path / "no")])
    rc, res = _run(None, ["close", "--artefacto", "b.md", "--state", str(st), "--transcript-dir", str(tmp_path / "no")])
    assert res["tokens_procedencia"] == "sin_medida" and res["tokens_cobertura"] == "sin_medida"
    assert res["transcripts_leidos"] is None and res["coste_procedencia"] == "sin_coste"


def test_procedencia_cobertura_parcial_con_usage_no_numerico(entorno):
    _, tdir, state = entorno
    malo = json.loads(_rec("m2", inp=5, out=5))
    malo["message"]["usage"]["input_tokens"] = "muchos"
    res = _start_close(tdir, state, antes=[], despues=[_rec("m1", inp=10, out=5), json.dumps(malo)])
    assert res["fuente"] == "medido" and res["tokens_cobertura"] == "parcial"


def test_status_marca_solo_el_estado_ilegible_como_fatal(entorno):
    """Revisión intento 3 (B5): `status` distingue ilegible (start/close salen con 3) de marcador corrupto."""
    _, _tdir, state = entorno
    state.write_text("{ roto", encoding="utf-8")
    rc, res = _run(None, ["status", "--state", str(state)])
    assert rc == 0 and res.get("estado_ilegible") is True, res
    state.write_text(json.dumps({"roto": 5}), encoding="utf-8")
    rc, res = _run(None, ["status", "--state", str(state)])
    assert rc == 0 and not res.get("estado_ilegible") and res.get("avisos"), res



# ------------------------------------------- H-40 (auditoría 2026-11-09, T-13): state acotado

def _envejecer(path, horas=3):
    """mtime `horas` atrás: un transcript que no se ha tocado desde antes de la ventana."""
    import os
    import time
    viejo = time.time() - horas * 3600
    os.utime(path, (viejo, viejo))


def _rec_viejo(msg_id, inp, horas=3):
    """Registro escrito `horas` atrás (timestamp coherente con el mtime envejecido)."""
    rec = json.loads(_rec(msg_id, inp=inp))
    rec["timestamp"] = (datetime.now(timezone.utc) - timedelta(hours=horas)).isoformat()
    return json.dumps(rec)


def _cerrar(tdir, state, artefacto="a.md"):
    return _run(None, ["close", "--artefacto", artefacto, "--state", str(state),
                       "--transcript-dir", str(tdir)])[1]


def test_close_poda_los_offsets_de_transcripts_sin_cambios(entorno):
    """H-40: un marcador cerrado no guarda el tamaño de cada transcript antiguo (crecía sin límite:
    3,9 MB con ~120 marcadores); solo los ficheros tocados en la ventana, y re-cerrar mide igual."""
    _, tdir, state = entorno
    for n in range(40):
        _write(tdir / f"vieja-{n:02d}.jsonl", [_rec_viejo(f"v{n}", inp=999)])
        _envejecer(tdir / f"vieja-{n:02d}.jsonl")
    res = _start_close(tdir, state, antes=[_rec("m1", inp=7)], despues=[_rec("m2", inp=100, out=10)])
    marcador = json.loads(state.read_text(encoding="utf-8"))["a.md"]
    assert marcador["offsets"] == {"sesion.jsonl": marcador["offsets"]["sesion.jsonl"]}
    assert marcador.get("offsets_podados") is True
    # re-close: misma ventana; un transcript antiguo que se reanuda cuenta solo lo nuevo
    with open(tdir / "vieja-00.jsonl", "a", encoding="utf-8") as f:
        f.write(_rec("reanudada", inp=5) + "\n")
    res2 = _cerrar(tdir, state)
    assert res["tokens_reales"]["entrada"] == 100
    assert res2["tokens_reales"]["entrada"] == 105 and res2["tokens_reales"]["respuestas"] == 2
    assert res2["revision_medicion"] == 2 and res2["ventana_id"] == res["ventana_id"]


def test_migracion_poda_los_marcadores_cerrados_existentes_sin_perder_la_medicion(entorno):
    """H-40: los marcadores ya cerrados con todos sus offsets se podan al siguiente start/close;
    los abiertos no se tocan y los campos de medición se conservan."""
    _, tdir, state = entorno
    for n in range(30):
        _write(tdir / f"vieja-{n:02d}.jsonl", [_rec_viejo(f"v{n}", inp=999)])
        _envejecer(tdir / f"vieja-{n:02d}.jsonl")
    _write(tdir / "sesion.jsonl", [])
    rc, _ = _run(None, ["start", "--artefacto", "cerrado.md", "--state", str(state), "--transcript-dir", str(tdir)])
    rc, _ = _run(None, ["start", "--artefacto", "abierto.md", "--state", str(state), "--transcript-dir", str(tdir)])
    with open(tdir / "sesion.jsonl", "a", encoding="utf-8") as f:
        f.write(_rec("m1", inp=40) + "\n")
    data = json.loads(state.read_text(encoding="utf-8"))
    data["cerrado.md"].update({"ultimoCierre": um._now_iso(), "ventana_id": "win-" + "a" * 32,
                               "revision_medicion": 3, "fuente_id": "src-x"})   # cierre de una versión anterior
    legacy = dict(data["cerrado.md"])
    state.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")   # como lo guarda el meter
    antes = state.stat().st_size
    rc, _ = _run(None, ["start", "--artefacto", "otro.md", "--state", str(state), "--transcript-dir", str(tdir)])
    assert rc == 0
    data = json.loads(state.read_text(encoding="utf-8"))
    cerrado = data["cerrado.md"]
    assert set(cerrado["offsets"]) == {"sesion.jsonl"} and cerrado["offsets_podados"] is True
    assert {k: v for k, v in cerrado.items() if k not in ("offsets", "offsets_podados")} == \
        {k: v for k, v in legacy.items() if k != "offsets"}
    assert len(data["abierto.md"]["offsets"]) == 31 and "offsets_podados" not in data["abierto.md"]
    # la ventana del migrado se sigue midiendo igual
    assert _cerrar(tdir, state, "cerrado.md")["tokens_reales"]["entrada"] == 40
    assert _cerrar(tdir, state, "abierto.md")["tokens_reales"]["entrada"] == 40
    assert state.stat().st_size < antes


# ------------------------------------- revisión intento 1 (fase 3): B1 y D2 de la poda (T-13)

def test_un_timestamp_anidado_no_es_la_fecha_del_registro(entorno):
    """B1: una línea JSON válida sin `timestamp` en la raíz (p. ej. `file-history-snapshot` con
    `snapshot.timestamp` de 20 minutos antes) no da fecha: se conserva el offset y re-cerrar mide
    lo mismo que con todos los offsets."""
    _, tdir, state = entorno
    hace_20 = (datetime.now(timezone.utc) - timedelta(minutes=20)).isoformat()
    previo = tdir / "sesion.jsonl"
    _write(previo, [_rec("dentro-de-la-tolerancia", inp=50),
                    json.dumps({"type": "file-history-snapshot", "snapshot": {"timestamp": hace_20}})])
    assert um._ts_previo(previo, previo.stat().st_size) is None
    rc, _ = _run(None, ["start", "--artefacto", "a.md", "--state", str(state), "--transcript-dir", str(tdir)])
    with open(previo, "a", encoding="utf-8") as f:
        f.write(_rec("ventana", inp=7) + "\n")
    res = _cerrar(tdir, state)
    marcador = json.loads(state.read_text(encoding="utf-8"))["a.md"]
    assert "sesion.jsonl" in marcador["offsets"]
    assert res["tokens_reales"]["entrada"] == 7
    assert _cerrar(tdir, state)["tokens_reales"]["entrada"] == 7


def test_la_migracion_abre_un_transcript_cada_vez_y_reintenta_tras_un_error(entorno, monkeypatch):
    """D2: la migración dejaba abiertos todos los transcripts a la vez y, con un error de E/S
    (EMFILE), marcaba el marcador como podado y nunca lo reintentaba."""
    import builtins
    import errno
    _, tdir, state = entorno
    for n in range(6):
        _write(tdir / f"t{n}.jsonl", [_rec(f"r{n}", inp=1)])
    estado = {f"m{k}.md": {"version": 2, "inicio": um._now_iso(), "ultimoCierre": um._now_iso(),
                           "transcriptDir": str(tdir), "offsets": {f"t{n}.jsonl": (tdir / f"t{n}.jsonl").stat().st_size
                                                                    for n in range(6)}}
              for k in range(3)}
    abiertos, maximo = set(), [0]
    real_open = builtins.open
    class Contado:
        def __init__(self, fh, clave): self.fh, self.clave = fh, clave
        def __enter__(self): return self
        def __exit__(self, *a): self.close()
        def __getattr__(self, n): return getattr(self.fh, n)
        def close(self):
            abiertos.discard(self.clave); self.fh.close()
    def contar(path, mode="r", *a, **k):
        fh = real_open(path, mode, *a, **k)
        if str(path).endswith(".jsonl") and "b" in mode:
            abiertos.add(id(fh)); maximo[0] = max(maximo[0], len(abiertos))
            return Contado(fh, id(fh))
        return fh
    monkeypatch.setattr(builtins, "open", contar)
    um._migrar_cerrados(estado)
    monkeypatch.setattr(builtins, "open", real_open)
    assert maximo[0] <= 1, maximo[0]
    assert all(m["offsets_podados"] for m in estado.values())
    # con EMFILE en la lectura de cola: ni se poda ni se marca, para reintentar
    estado2 = {"m.md": {"version": 2, "inicio": um._now_iso(), "ultimoCierre": um._now_iso(),
                        "transcriptDir": str(tdir), "offsets": {"t0.jsonl": (tdir / "t0.jsonl").stat().st_size}}}
    def emfile(path, mode="r", *a, **k):
        if str(path).endswith(".jsonl"):
            raise OSError(errno.EMFILE, "Too many open files")
        return real_open(path, mode, *a, **k)
    monkeypatch.setattr(builtins, "open", emfile)
    um._migrar_cerrados(estado2)
    monkeypatch.setattr(builtins, "open", real_open)
    assert "offsets_podados" not in estado2["m.md"] and "t0.jsonl" in estado2["m.md"]["offsets"]


# ------------------------------------- revisión intento 2 (fase 3): B1 con líneas largas y D (T-13)

import pytest as _pytest


@_pytest.mark.parametrize("relleno_kib", [7.5, 30, 105])
def test_una_linea_larga_sin_fecha_en_la_raiz_no_da_la_anidada(entorno, relleno_kib):
    """B1 (intento 2): si la cola de 4 KiB solo trae un trozo de la línea, la regex cogía el
    `snapshot.timestamp` anidado sin probar la cola de 64 KiB. Una línea que no se puede leer entera
    da None (se conserva el offset); nunca una regex sobre texto que puede ser anidado."""
    _, tdir, _ = entorno
    hace_20 = (datetime.now(timezone.utc) - timedelta(minutes=20)).isoformat()
    f = tdir / "sesion.jsonl"
    linea = json.dumps({"type": "file-history-snapshot", "relleno": "x" * int(relleno_kib * 1024),
                        "snapshot": {"timestamp": hace_20}})
    _write(f, [_rec("antes", inp=1), linea])
    assert um._ts_previo(f, f.stat().st_size) is None


def test_una_linea_larga_con_fecha_en_la_raiz_si_la_da(entorno):
    _, tdir, _ = entorno
    ts = (datetime.now(timezone.utc) - timedelta(hours=2)).replace(microsecond=0)
    f = tdir / "sesion.jsonl"
    _write(f, [json.dumps({"type": "assistant", "relleno": "y" * 30000, "timestamp": ts.isoformat()})])
    assert um._ts_previo(f, f.stat().st_size) == ts


def test_un_transcript_ilegible_no_se_reintenta_hasta_que_cambia(entorno, monkeypatch):
    """D (intento 2): un transcript que existe pero no se abre (EACCES, un directorio) hacía repetir
    la poda en cada start/close sin límite. Solo se reintenta si cambia su mtime."""
    import os as _os
    _, tdir, _ = entorno
    roto = tdir / "roto.jsonl"
    roto.mkdir()                                   # existe, no se puede abrir como fichero
    estado = {"m.md": {"version": 2, "inicio": um._now_iso(), "ultimoCierre": um._now_iso(),
                       "transcriptDir": str(tdir), "offsets": {"roto.jsonl": 10}}}
    um._migrar_cerrados(estado)
    assert "offsets_podados" not in estado["m.md"]
    llamadas = []
    real = um._candidatos_de_poda
    monkeypatch.setattr(um, "_candidatos_de_poda", lambda *a, **k: llamadas.append(1) or real(*a, **k))
    um._migrar_cerrados(estado)
    assert llamadas == [], "sin cambios en el fichero ilegible no se vuelve a intentar"
    futuro = _os.stat(roto).st_mtime + 100
    _os.utime(roto, (futuro, futuro))
    um._migrar_cerrados(estado)
    assert llamadas == [1]


# ------------------------------------- revisión intento 3 (fase 3): 5 (T-13)

def _marcador_viejo(tdir, nombre="t.jsonl"):
    return {"version": 2, "inicio": um._now_iso(), "ultimoCierre": um._now_iso(),
            "transcriptDir": str(tdir), "offsets": {nombre: 10}}


def test_un_transcript_que_desaparece_tras_el_error_se_poda(entorno):
    """5: si el `stat` fallaba tras el error de lectura quedaba `poda_fallida=[clave, None]` y el
    fichero, que ya no existe, no se podaba nunca. Un fichero que no existe se descarta, como siempre."""
    _, tdir, _ = entorno
    f = tdir / "t.jsonl"
    _write(f, [_rec("a", inp=1)])
    m = _marcador_viejo(tdir)
    def desaparece(ruta, offset):
        ruta.unlink()
        raise OSError("se fue")
    assert um._podar_offsets(m, str(tdir), desaparece) is True
    assert m["offsets_podados"] is True and m["offsets"] == {} and "poda_fallida" not in m


def test_un_error_pasajero_en_un_transcript_viejo_tiene_tope(entorno):
    """5: un error pasajero (EMFILE, un bloqueo de Windows) en un transcript que ya no cambia dejaba el
    marcador sin podar para siempre. Al tercer intento se poda conservando ese offset."""
    import errno
    _, tdir, _ = entorno
    _write(tdir / "t.jsonl", [_rec("a", inp=1)])
    m = _marcador_viejo(tdir)
    def emfile(ruta, offset):
        raise OSError(errno.EMFILE, "Too many open files")
    assert um._podar_offsets(m, str(tdir), emfile) is False
    assert um._podar_offsets(m, str(tdir), emfile) is False
    assert um._podar_offsets(m, str(tdir), emfile) is True
    assert m["offsets_podados"] is True and m["offsets"] == {"t.jsonl": 10}
    assert "poda_fallida" not in m and "poda_intentos" not in m
