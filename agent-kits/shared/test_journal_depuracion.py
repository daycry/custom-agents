"""`journal.py depurar`: lista las entradas basura del journal y solo las borra con `--apply`."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from test_journal import SCRIPT, journal, proyecto


def entrada(proj, sid, *, fuente="hook", resumen_por="determinista", turnos=0, decisiones=(), pendientes=(),
            ficheros=(), tareas=(), marcadores=(), avisos=(), resumen=None, iniciativa="n/a", fecha="2026-12-10"):
    e = {"fecha": fecha, "session_id": sid, "reason": "other", "iniciativa": iniciativa,
         "resumen": resumen or f"Sesión sobre {iniciativa}", "resumen_por": resumen_por, "turnos": turnos,
         "decisiones": list(decisiones), "pendientes": list(pendientes),
         "ficheros_tocados": [{"path": p, "cambio": "M"} for p in ficheros], "tareas_cambiadas": list(tareas),
         "marcadores_cerrados": list(marcadores), "avisos": list(avisos)}
    ruta = journal.write(str(proj), e, fuente)
    assert ruta, sid
    return Path(ruta)


def depurar(proj, *args):
    r = subprocess.run([sys.executable, SCRIPT, "depurar", "--root", str(proj), "--json", *args], capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=90)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.fixture
def diario(tmp_path):
    proj, _ = proyecto(tmp_path)
    ficheros = {
        "basura-sin-turnos": entrada(proj, "basura-sin-turnos", turnos=0),
        "basura-un-turno": entrada(proj, "basura-un-turno", turnos=1, ficheros=[".claude/.gitignore"]),
        "real-con-ficheros": entrada(proj, "real-con-ficheros", turnos=1, ficheros=["src/app.py"]),
        "real-con-decision": entrada(proj, "real-con-decision", turnos=1, decisiones=["Decidimos algo"]),
        "real-con-pendiente": entrada(proj, "real-con-pendiente", turnos=1, pendientes=["Revisar algo"]),
        "real-por-ia": entrada(proj, "real-por-ia", turnos=1, resumen_por="ia", resumen="Resumen escrito por la IA"),
        "real-varios-turnos": entrada(proj, "real-varios-turnos", turnos=3),
        "real-con-tarea": entrada(proj, "real-con-tarea", turnos=1, tareas=[{
            "iniciativa": "demo", "id": "T-01", "titulo": "t", "antes": "borrador", "ahora": "completado"}]),
        "real-manual": entrada(proj, "real-manual", fuente="manual", turnos=0),
        "real-sin-git": entrada(proj, "real-sin-git", turnos=1,
                                avisos=["git no disponible o no es un repositorio: sin ficheros tocados"]),
    }
    return proj, ficheros


BASURA = {"basura-sin-turnos", "basura-un-turno"}


def test_sin_apply_lista_las_candidatas_y_no_borra_nada(diario):
    proj, ficheros = diario

    resultado = depurar(proj)

    assert {c["session_id"] for c in resultado["candidatas"]} == BASURA
    assert resultado["borradas"] == [] and resultado["apply"] is False
    assert all(ruta.exists() for ruta in ficheros.values())


def test_con_apply_borra_solo_las_candidatas_y_conserva_las_de_resumen_real(diario):
    proj, ficheros = diario

    resultado = depurar(proj, "--apply")

    assert {b["session_id"] for b in resultado["borradas"]} == BASURA
    for sid, ruta in ficheros.items():
        assert ruta.exists() is (sid not in BASURA), sid


def test_con_apply_el_indice_deja_de_listar_lo_borrado(diario):
    proj, ficheros = diario

    depurar(proj, "--apply")

    indice = (proj / "docs/knowledge/journal/README.md").read_text(encoding="utf-8")
    for sid in BASURA:
        assert ficheros[sid].name not in indice
    assert ficheros["real-con-ficheros"].name in indice


def test_depurar_dos_veces_con_apply_no_encuentra_mas(diario):
    proj, _ = diario
    depurar(proj, "--apply")

    segunda = depurar(proj, "--apply")

    assert segunda["candidatas"] == [] and segunda["borradas"] == []


def test_cada_candidata_dice_su_fichero_su_fecha_y_el_motivo(diario):
    proj, _ = diario

    candidata = depurar(proj)["candidatas"][0]

    assert set(candidata) >= {"fichero", "fecha", "session_id", "motivo"}
    assert candidata["motivo"] == "sin_cambios_y_a_lo_sumo_un_turno"
    assert not os.path.isabs(candidata["fichero"])


def test_la_salida_de_texto_explica_como_confirmar_y_no_borra(diario):
    proj, ficheros = diario

    r = subprocess.run([sys.executable, SCRIPT, "depurar", "--root", str(proj)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=90)

    assert r.returncode == 0 and "--apply" in r.stdout and "2 candidata" in r.stdout
    assert all(ruta.exists() for ruta in ficheros.values())


def test_el_resultado_conserva_el_recuento_de_lo_que_se_queda(diario):
    proj, _ = diario

    assert depurar(proj)["conservadas"] == 8


def test_un_journal_sin_entradas_no_falla(tmp_path):
    proj, _ = proyecto(tmp_path)

    assert depurar(proj, "--apply")["candidatas"] == []


def test_no_toca_ficheros_que_no_son_entradas(diario):
    proj, _ = diario
    ajeno = proj / "docs/knowledge/journal/notas-ajenas.md"
    ajeno.write_text("# Notas a mano\n\nNo es una entrada del journal.\n", encoding="utf-8")

    depurar(proj, "--apply")

    assert ajeno.exists()
