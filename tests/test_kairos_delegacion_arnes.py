"""El arnés de delegación no da por bueno lo que no ha comprobado ni deja restos sin contar."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

RUTA = Path(__file__).resolve().parent / "integration/kairos_delegacion.py"
VIGENTE = {"version": 1, "deleted": False, "source_sha256": "a"}


class CheckFailed(Exception):
    def __init__(self, check, message):
        super().__init__(message)


@pytest.fixture
def modulo():
    spec = importlib.util.spec_from_file_location("kairos_delegacion_prueba", RUTA)
    cargado = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cargado)
    return cargado


@pytest.fixture
def fase(modulo, tmp_path):
    """Una fase sin CLI ni servidor: cada prueba sustituye lo que necesita."""
    fase = object.__new__(modulo.Delegacion)
    fase.raiz, fase.url, fase.proyecto, fase.clave, fase.nonce = tmp_path, "http://127.0.0.1:1", "demo", "clave", "n1"
    fase.salidas, fase.creado, fase.cfg = [], [], {"project_id": "demo"}
    fase.arnes = SimpleNamespace(CheckFailed=CheckFailed, monotonic=lambda: 0.0, EVENT_STATUS_TIMEOUT=0)
    fase.cliente = lambda *a: None
    return fase


@pytest.mark.parametrize("fallos,sin_comprobar,salida,texto", [
    (0, 0, 0, "OK"), (0, 1, 3, "INCOMPLETO"), (1, 1, 1, "FALLO")])
def test_lo_que_queda_sin_comprobar_no_sale_como_exito(modulo, tmp_path, monkeypatch, capsys, fallos, sin_comprobar,
                                                       salida, texto):
    clave = tmp_path / "clave"
    clave.write_text("credencial", encoding="utf-8")
    for nombre, valor in zip(modulo.ENV_DELEGACION, ("http://127.0.0.1:1", "demo", "kairos-mem.mjs", str(clave))):
        monkeypatch.setenv(nombre, valor)
    falsa = SimpleNamespace(adaptador=SimpleNamespace(_validar_url=lambda *a: None), cfg={"allow_remote": False},
                            creado=[], limpiar=lambda: [])
    monkeypatch.setattr(modulo, "Delegacion", lambda *a: falsa)
    monkeypatch.setattr(modulo, "comprobar", lambda *a: (3, fallos, sin_comprobar))
    assert modulo.fase_delegacion(None, "n1") == salida
    assert capsys.readouterr().out.strip().splitlines()[-1].startswith(f"kairos-it: {texto} ")


@pytest.mark.parametrize("final,correcto", [({**VIGENTE, "version": 2, "deleted": True}, True), (VIGENTE, False),
                                            (None, False)], ids=["borrado", "vigente", "no_responde"])
def test_retirar_un_documento_exige_verlo_borrado_en_el_servidor(fase, final, correcto):
    aprobado = fase.raiz / "aprobado.md"
    aprobado.write_text("x", encoding="utf-8")
    respuestas = iter([VIGENTE, VIGENTE])
    fase.estado = lambda: {"permissions": ["publish"]}
    fase.arnes.prepare_approved = lambda *a: aprobado
    fase.arnes.run_sync = lambda *a, **k: None
    fase.arnes.document_status = lambda *a: next(respuestas, final)
    fase.adaptador = SimpleNamespace(verify=lambda cfg: {"ok": True}, revoke=lambda *a: {"ok": True})
    if correcto:
        fase.documento_curado()
    else:
        with pytest.raises(CheckFailed, match="borrado"):
            fase.documento_curado()


@pytest.mark.parametrize("comprobacion", ["proyecto_distinto_no_envia_nada", "recurso_distinto_no_envia_nada",
                                          "servidor_caido_conserva_el_sobre"])
def test_lo_que_no_debe_enviarse_se_registra_para_limpiarlo(fase, comprobacion):
    """Si la protección fallase, el evento quedaría en el servidor sin que nadie lo retirara."""
    evento = {"event_id": "e1", "item_id": "i1"}
    fase.hito = lambda nombre: ({}, evento)

    def fallar(*args, **kwargs):
        raise CheckFailed("x", "la protección falló")

    fase.adaptador = SimpleNamespace(capturar=fallar)
    fase.cliente = fallar
    fase.llamar = fallar
    with pytest.raises(CheckFailed):
        getattr(fase, comprobacion)()
    assert fase.creado == [evento]


def test_solo_se_anuncia_como_creado_lo_que_llego_al_servidor(fase):
    dentro, fuera = ({"event_id": nombre, "item_id": nombre} for nombre in ("dentro", "fuera"))
    fase.creado = [dentro, fuera]
    retirados = []
    fase.arnes.read_event_status = lambda cliente, evento: evento if evento is dentro else None
    fase.arnes.cleanup_event = lambda cliente, evento, avisar: retirados.append(evento)
    assert fase.limpiar() == [] and retirados == [dentro]
    assert fase.creado == [dentro]


@pytest.mark.parametrize("consulta,retirada,texto,creado", [(None, None, "no se pudo comprobar", False),
                                                           ("ok", None, "sigue vigente", True)])
def test_un_resto_dice_si_esta_en_el_servidor_o_no_se_sabe(fase, consulta, retirada, texto, creado):
    evento = {"event_id": "e1", "item_id": "i1"}
    fase.creado = [evento]

    def responder(valor):
        if valor is None:
            raise CheckFailed("x", "sin respuesta")
        return valor

    fase.arnes.read_event_status = lambda *a: responder(consulta)
    fase.arnes.cleanup_event = lambda *a: responder(retirada)
    (resto,) = fase.limpiar()
    assert texto in resto and "e1" in resto and fase.creado == ([evento] if creado else [])


@pytest.mark.parametrize("despues,correcto", [({}, True), ({"outbox": 1, "done": 2}, False), ({"outbox": 1}, False),
                                              ({"outbox": 1, "dead-letter": 1}, False)],
                         ids=["intacta", "entregado", "perdido", "rechazado"])
def test_con_el_servidor_caido_la_cola_queda_como_estaba_aunque_ya_hubiera_entregas(fase, despues, correcto):
    antes = {"outbox": 2, "done": 1, "dead-letter": 0}
    colas = iter([antes, {**antes, **despues}])
    fase.cola = lambda: next(colas)
    fase.hito = lambda nombre: ({}, {"event_id": "e"})
    fase.enlazar = lambda *a: None
    fase.salud = lambda **k: {}
    fase.fila = lambda *a: {"estado": "degradado"}
    fase.llamar = lambda *a: {"status": "transitorio"}
    fase.sin_evento = lambda evento: None
    fase.adaptador = SimpleNamespace(capturar=lambda *a: {"ok": True}, drenar_episodios=lambda cfg: {})
    if correcto:
        assert "2 sobres" in fase.servidor_caido_conserva_el_sobre()
    else:
        with pytest.raises(CheckFailed):
            fase.servidor_caido_conserva_el_sobre()
