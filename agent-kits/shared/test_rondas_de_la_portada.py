"""La portada pide decidir solo cuando `ledger-write.py` lo pediría: ni mientras la revisión está en marcha, ni con una
decisión ya tomada, ni por rondas archivadas que no se pueden leer."""
import pytest

from test_ledger_write_ciclo import PHASES, Ledger, load

VISTA = load("ledger-view")
T, GRUPO = "T-01", PHASES[0]


def rondas(ledger):
    return VISTA.rondas_graves(ledger.text).get(T, (0, 0))[0]


@pytest.fixture
def dos(tmp_path):
    ledger = Ledger(tmp_path)
    for intento in (1, 2):
        ledger.round(GRUPO, intento, gaps=(T,))
    return ledger


def test_la_tercera_revision_en_marcha_no_pide_decidir_hasta_su_veredicto(dos):
    assert dos.open(GRUPO, 3) == "ok"
    assert rondas(dos) == 2
    dos.record(GRUPO, 3, [(T, "Important")])
    assert rondas(dos) == 2
    dos.verdict(GRUPO, 3, "gaps")
    assert rondas(dos) == 3


def test_con_la_decision_tomada_y_la_cuarta_en_marcha_tampoco(dos):
    dos.round(GRUPO, 3, gaps=(T,))
    assert dos.open(GRUPO, 4, "--new-cycle-ok", "seguir") == "ok"
    assert rondas(dos) == 0


def test_una_revision_abandonada_que_otra_deja_atras_si_cuenta(dos):
    assert dos.open(GRUPO, 3) == "ok"
    dos.by_hand(4, GRUPO, T)
    assert rondas(dos) >= 3


def test_una_ronda_archivada_ilegible_no_pide_decidir(dos):
    dos.round(GRUPO, 3)
    dos.archive("--fases-cerradas")
    dos.forget_counts()
    dos.round(GRUPO, 4, gaps=(T,))
    assert rondas(dos) == 1
