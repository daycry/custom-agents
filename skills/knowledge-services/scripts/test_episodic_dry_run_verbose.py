"""`episodic-sync --dry-run --verbose`: por cada episodio, título, extracto saneado y motivo del envío o del descarte."""

import hashlib

import pytest

from test_episodic_sync import (  # noqa: F401
    RESUMEN, SESION, adaptador_cli, cli, ejecutar, journal, ledger, peticiones, proyecto, reloj_simulado,
    restringir_red, servidor, taxonomia,
)
from test_kairos_salud import config  # noqa: F401

CANARIO = "ghp_a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8s9T0"


def arbol(raiz):
    return {p.relative_to(raiz).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(raiz.rglob("*")) if p.is_file()}


def preparar(proyecto, config, *, journal_activo=True, hitos_activos=True, descripcion=None):
    config["journal"], config["hitos"] = journal_activo, hitos_activos
    journal(proyecto)
    registro = ledger(proyecto)
    if descripcion:
        tareas = registro.parent.parent / "tasks.md"
        tareas.write_text(tareas.read_text(encoding="utf-8").replace("Se midió el backoff.", descripcion),
                          encoding="utf-8")


def test_el_ensayo_verboso_muestra_titulo_extracto_y_motivo_de_cada_episodio(proyecto, config, ejecutar):
    preparar(proyecto, config)
    with servidor(config):
        taxonomia(proyecto, config)
        code, salida = ejecutar("--dry-run", "--verbose")

    assert code == 0, salida
    assert "Medir reintentos" in salida and "Se midió el backoff." in salida
    assert SESION in salida and RESUMEN in salida
    assert salida.count("se enviará") >= 2, salida


@pytest.mark.parametrize("opcion,episodio,motivo", [
    ({"journal_activo": False}, SESION, "journal desactivado"),
    ({"hitos_activos": False}, "Medir reintentos", "hitos desactivados"),
])
def test_un_episodio_descartado_dice_por_que(proyecto, config, ejecutar, opcion, episodio, motivo):
    preparar(proyecto, config, **opcion)
    with servidor(config):
        taxonomia(proyecto, config)
        code, salida = ejecutar("--dry-run", "--verbose")

    linea = next(linea for linea in salida.splitlines() if episodio in linea)
    assert code == 0 and "descartado" in linea and motivo in linea, salida


def test_un_hito_que_ya_esta_en_la_cola_se_descarta_con_su_motivo(proyecto, config, ejecutar):
    preparar(proyecto, config)
    with servidor(config):
        taxonomia(proyecto, config)
        assert ejecutar()[0] == 0
        code, salida = ejecutar("--dry-run", "--verbose")

    linea = next(linea for linea in salida.splitlines() if "Medir reintentos" in linea)
    assert code == 0 and "descartado" in linea and "ya está en la cola" in linea, salida


def test_el_extracto_se_sanea_y_nunca_muestra_un_secreto(proyecto, config, ejecutar):
    preparar(proyecto, config, descripcion=f"Se midió con el token {CANARIO} del entorno.")
    with servidor(config):
        taxonomia(proyecto, config)
        code, salida = ejecutar("--dry-run", "--verbose")

    assert code == 0 and CANARIO not in salida and "[REDACTADO]" in salida, salida


def test_el_ensayo_no_hace_red_ni_escribe_en_la_cola(proyecto, config, ejecutar):
    preparar(proyecto, config)
    with servidor(config) as fake:
        taxonomia(proyecto, config)
        antes = arbol(proyecto)
        code, salida = ejecutar("--dry-run", "--verbose")
        despues = arbol(proyecto)

    assert code == 0 and despues == antes, salida
    assert peticiones(fake) == []


def test_sin_verbose_el_ensayo_conserva_su_salida_de_recuento(proyecto, config, ejecutar):
    preparar(proyecto, config)
    with servidor(config):
        taxonomia(proyecto, config)
        code, salida = ejecutar("--dry-run")

    assert code == 0 and "entradas de sesión" in salida and "se enviará" not in salida


def test_verbose_sin_dry_run_es_un_error_de_uso(proyecto, config, ejecutar, cli):
    preparar(proyecto, config)
    with servidor(config):
        taxonomia(proyecto, config)
        with pytest.raises(SystemExit) as salida:
            ejecutar("--verbose")

    assert salida.value.code == 2
