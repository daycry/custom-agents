import ast
import importlib
import importlib.util
import json
import os
import sys
import time
from pathlib import Path

import pytest

from fixtures.consumidor_falso import ConsumidorFalso, identidad
from test_backends_init import binit


DELIVERY = Path(binit.HERE) / "_delivery.py"
SHARED = Path(__file__).resolve().parents[3] / "agent-kits" / "shared"
CFG = {"huella_credencial": "credencial-1"}
RECIBO = {"id": "aceptado"}
AUSENTE = {"status": "ausente"}
COMPLETO = {"status": "completo", "recibo": RECIBO}
PENDIENTE = {"status": "pendiente", "plazo": 17}
INCIERTO = {"status": "incierto"}
CONFLICTO = {"status": "incierto", "error_code": "conflict"}


class Reloj:
    def __init__(self):
        self.transcurrido = 0

    def time(self):
        return 1_800_000_000 + self.transcurrido

    def monotonic(self):
        return self.transcurrido

    def avanzar(self, segundos):
        self.transcurrido += segundos

    def sleep(self, segundos):
        pytest.fail(f"El drenaje debe aplazar sin dormir ({segundos} s)")


def test_un_delete_bloqueado_despues_de_completar_no_aborta_el_drenaje(
    motor, reloj, tmp_path, monkeypatch,
):
    primero, segundo = registro(), registro("otra-entrada")
    primero_path = Path(motor.encolar(tmp_path, identidad(primero), primero))
    segundo_path = Path(motor.encolar(tmp_path, identidad(segundo), segundo))
    for orden, ruta in enumerate((primero_path, segundo_path)):
        os.utime(ruta, (reloj.time() + orden,) * 2)

    sqlite = motor.sqlite3
    conectar = sqlite.connect
    bloqueos = []

    class IndiceConDeleteOcupado(sqlite.Connection):
        def execute(self, sql, parameters=()):
            if (sql.upper().startswith("DELETE FROM SOBRES") and not bloqueos
                    and (tmp_path / "done" / primero_path.name).is_file()):
                bloqueos.append(parameters)
                raise sqlite.OperationalError("database is locked")
            return super().execute(sql, parameters)

    monkeypatch.setattr(sqlite, "connect",
                        lambda *args, **kwargs: conectar(*args, factory=IndiceConDeleteOcupado, **kwargs))
    consumidor = ConsumidorFalso()
    for cuerpo in (primero, segundo):
        consumidor.programar("estado", identidad(cuerpo), COMPLETO)
    try:
        informe = motor.drenar(tmp_path, consumidor, CFG, reloj, max_registros=10, max_segundos=5)
    except sqlite.OperationalError as error:
        informe = {"error": str(error)}

    assert bloqueos
    assert "error" not in informe, f"El DELETE bloqueado abortó el drenaje: {informe}"
    assert informe["registros"] == 2 and informe["motivo"] is None
    assert all((tmp_path / "done" / ruta.name).is_file() for ruta in (primero_path, segundo_path))
    assert not list(tmp_path.glob("dead-letter/*.json"))


@pytest.mark.parametrize("ahora", ["solo_conciliar", "cuota", "credencial_rechazada"])
def test_un_rechazo_deja_de_contarse_cuando_lo_que_frena_el_registro_es_otra_causa(motor, reloj, tmp_path, ahora):
    primero, segundo = registro(), registro("otra-entrada")
    for orden, cuerpo in enumerate((primero, segundo)):
        os.utime(motor.encolar(tmp_path, identidad(cuerpo), cuerpo), (reloj.time() + orden,) * 2)
    consumidor = ConsumidorFalso()
    rechazo = {"status": "configuracion", "causa": "No se acepta", "codigo": "usage", "solo_registro": True}
    consumidor.programar("enviar", identidad(segundo), rechazo)
    consumidor.programar("enviar", identidad(primero), PENDIENTE,
                         {"status": "transitorio", "error_code": "quota_exceeded", "retry_after": 7200})
    drenar = lambda **mas: motor.drenar(tmp_path, consumidor, CFG, reloj, max_registros=10, max_segundos=5, **mas)
    drenar()
    estado = motor.estado(tmp_path, reloj)
    assert (estado["rechazadas"], estado["codigo"]) == (1, "usage")
    reloj.avanzar(3600)
    if ahora == "credencial_rechazada":
        consumidor.programar("estado", identidad(primero), PENDIENTE)
        consumidor.programar("estado", identidad(segundo), {"status": "credencial_rechazada"})
    elif ahora == "cuota":
        consumidor.programar("estado", identidad(primero), AUSENTE)
    drenar(solo_conciliar=ahora == "solo_conciliar")
    assert motor.estado(tmp_path, reloj)["rechazadas"] == 0


@pytest.fixture
def reloj(outbox, monkeypatch):
    reloj = Reloj()
    # La outbox usa time.time para sus plazos. El motor recibe también el reloj.
    monkeypatch.setattr(time, "time", reloj.time)
    monkeypatch.setattr(time, "sleep", reloj.sleep)
    monkeypatch.setattr(
        outbox, "_iso_now",
        lambda: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(reloj.time())),
    )
    return reloj


@pytest.fixture
def outbox(monkeypatch):
    monkeypatch.syspath_prepend(str(SHARED))
    modulo = importlib.import_module("outbox")

    def prohibido(*args, **kwargs):
        pytest.fail("La entrega no debe consumir intentos con reencolar_o_dead_letter")

    monkeypatch.setattr(modulo, "reencolar_o_dead_letter", prohibido)
    return modulo


@pytest.fixture
def motor(outbox, monkeypatch):
    spec = importlib.util.spec_from_file_location("ks_delivery_test", DELIVERY)
    modulo = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, modulo)
    spec.loader.exec_module(modulo)
    return modulo


def registro(grupo="entrada", orden=1, contenido="café [oculto]"):
    return {
        "grupo": grupo, "orden": orden, "operacion": "publish",
        "payload": {"titulo": "Ejemplo", "contenido": contenido, "tags": ["uno", "dos"]},
    }


def sembrar(outbox, cola, cuerpo, reloj, *, prioridad=0, intentos=0):
    clave = f"{cuerpo['grupo']}.{cuerpo['orden']}.{cuerpo['operacion']}"
    sobre = Path(outbox.escribir(str(cola), clave, cuerpo))
    instante = reloj.time() + prioridad
    os.utime(sobre, (instante, instante))
    if intentos:
        Path(f"{sobre}.intentos").write_text(
            json.dumps({"intentos": intentos, "no_antes_de": 0}), encoding="utf-8"
        )
    return sobre


def leer(ruta):
    return json.loads(ruta.read_text(encoding="utf-8"))


def sembrar_lote(cola, cantidad):
    sobres = cola / "outbox"
    sobres.mkdir()
    for i in range(cantidad):
        grupo = f"entrada-{i:04d}"
        (sobres / f"{grupo}.json").write_text(json.dumps(registro(grupo)), encoding="utf-8")
    return sobres


def test_encolar_conserva_el_primer_cuerpo_de_cada_identidad(motor, tmp_path):
    v1 = registro()
    sobres = tmp_path / "outbox"
    motor.encolar(tmp_path, identidad(v1), v1)
    assert len(list(sobres.glob("*.json"))) == 1
    primer_sobre = next(sobres.glob("*.json"))
    assert leer(primer_sobre) == v1
    originales = primer_sobre.read_bytes()

    motor.encolar(tmp_path, identidad(v1), registro(contenido="otro patrón"))
    v2 = registro(orden=2, contenido="edición")
    motor.encolar(tmp_path, identidad(v2), v2)

    assert primer_sobre.read_bytes() == originales
    assert sorted(leer(p)["orden"] for p in sobres.glob("*.json")) == [1, 2]


@pytest.mark.parametrize(
    "remoto,envio,destino,plazo",
    [
        pytest.param(COMPLETO, None, "done", None, id="completo"),
        pytest.param({"status": "terminal", "recibo": RECIBO, "error_code": "job_failed"},
                     None, "done", None, id="terminal-con-recibo"),
        pytest.param(PENDIENTE, None, "outbox", 17, id="pendiente"),
        pytest.param(AUSENTE, COMPLETO, "done", None, id="ausente-envia"),
        pytest.param(INCIERTO, None, "outbox", 60, id="incierto-al-conciliar"),
        pytest.param(AUSENTE, INCIERTO, "outbox", 60, id="incierto-al-enviar"),
        pytest.param(AUSENTE, {"status": "transitorio"}, "outbox", None, id="transitorio-al-enviar"),
        pytest.param({"status": "permanente", "causa": "versión incompatible"},
                     None, "dead-letter", None, id="permanente-al-conciliar"),
        pytest.param(AUSENTE, {"status": "permanente", "causa": "versión incompatible"},
                     "dead-letter", None, id="permanente-al-enviar"),
        pytest.param({"status": "configuracion", "causa": "acceso no probado"},
                     None, "outbox", None, id="configuracion-al-conciliar"),
        pytest.param(AUSENTE, {"status": "configuracion", "causa": "acceso no probado"},
                     "outbox", None, id="configuracion-al-enviar"),
    ],
)
def test_tabla_de_transiciones(motor, outbox, tmp_path, reloj, remoto, envio, destino, plazo):
    cuerpo = registro()
    clave = identidad(cuerpo)
    sobre = sembrar(outbox, tmp_path, cuerpo, reloj, intentos=2)
    falso = ConsumidorFalso()
    falso.programar("estado", clave, remoto)
    if envio is not None:
        falso.programar("enviar", clave, envio)

    motor.drenar(tmp_path, falso, CFG, reloj, max_registros=1, max_segundos=5)

    metodos = ["estado"] if envio is None else ["estado", "enviar"]
    assert falso.llamadas == [(metodo, clave, CFG["huella_credencial"]) for metodo in metodos]
    estado = outbox.estado(str(tmp_path))
    assert {carpeta: estado[carpeta] for carpeta in outbox.SUBDIRS} == {
        carpeta: int(carpeta == destino) for carpeta in outbox.SUBDIRS
    }
    resultado = envio or remoto
    movido = tmp_path / destino / sobre.name
    assert leer(movido) == cuerpo
    if destino == "done":
        manifiesto = leer(Path(f"{movido}.manifest.json"))
        assert manifiesto["recibo"] == RECIBO
        if remoto["status"] == "terminal":
            assert manifiesto["error_code"] == remoto["error_code"]
    if destino == "dead-letter":
        assert leer(Path(f"{movido}.causa.json"))["causa"] == resultado["causa"]
    if destino == "outbox":
        sidecar = leer(Path(f"{movido}.intentos"))
        assert sidecar["intentos"] == 2
        if plazo is not None:
            assert sidecar["no_antes_de"] >= reloj.time() + plazo


def test_reclama_la_menor_version_y_deja_avanzar_a_otro_grupo(
    motor, outbox, tmp_path, reloj, monkeypatch
):
    v2, v1, otra = registro(orden=2), registro(), registro("otra")
    for prioridad, cuerpo in enumerate((v2, v1, otra)):
        sembrar(outbox, tmp_path, cuerpo, reloj, prioridad=prioridad)
    falso = ConsumidorFalso()
    falso.programar("estado", identidad(v1), PENDIENTE, COMPLETO)
    falso.programar("estado", identidad(otra), COMPLETO)
    reclamar = outbox.reclamar
    reclamados = []

    def observar_reclamo(*args, **kwargs):
        item = reclamar(*args, **kwargs)
        if item is not None:
            reclamados.append(identidad(item["payload"]))
        return item

    monkeypatch.setattr(outbox, "reclamar", observar_reclamo)

    motor.drenar(tmp_path, falso, CFG, reloj, max_registros=10, max_segundos=5)

    consultas = {clave for metodo, clave, _ in falso.llamadas if metodo == "estado"}
    assert consultas == {identidad(v1), identidad(otra)}
    assert set(reclamados) == consultas
    assert outbox.estado(str(tmp_path))["outbox"] == 2
    reloj.avanzar(17)
    falso.llamadas.clear()
    motor.drenar(tmp_path, falso, CFG, reloj, max_registros=10, max_segundos=5)
    assert [clave for metodo, clave, _ in falso.llamadas if metodo == "estado"] == [
        identidad(v1), identidad(v2),
    ]


@pytest.mark.parametrize(
    "conciliado,destino",
    [
        (COMPLETO, "done"),
        (PENDIENTE, "outbox"),
        ({"status": "permanente", "causa": "otra versión"}, "dead-letter"),
    ],
    ids=["confirmado", "pendiente", "version-incompatible"],
)
def test_el_conflicto_se_concilia_antes_de_clasificar(
    motor, outbox, tmp_path, reloj, conciliado, destino
):
    cuerpo = registro()
    clave = identidad(cuerpo)
    sembrar(outbox, tmp_path, cuerpo, reloj)
    falso = ConsumidorFalso()
    falso.programar("estado", clave, AUSENTE, conciliado)
    falso.programar("enviar", clave, CONFLICTO)

    motor.drenar(tmp_path, falso, CFG, reloj, max_registros=1, max_segundos=5)

    assert [metodo for metodo, _, _ in falso.llamadas] == ["estado", "enviar", "estado"]
    assert outbox.estado(str(tmp_path))[destino] == 1


def test_espera_60_s_antes_de_conciliar_un_envio_incierto(motor, outbox, tmp_path, reloj):
    cuerpo = registro()
    clave = identidad(cuerpo)
    sembrar(outbox, tmp_path, cuerpo, reloj)
    falso = ConsumidorFalso()
    falso.programar("estado", clave, AUSENTE, COMPLETO)
    falso.programar("enviar", clave, INCIERTO)

    motor.drenar(tmp_path, falso, CFG, reloj, max_registros=10, max_segundos=5)
    assert [metodo for metodo, _, _ in falso.llamadas] == ["estado", "enviar"]

    reloj.avanzar(59)
    motor.drenar(tmp_path, falso, CFG, reloj, max_registros=10, max_segundos=5)
    assert [metodo for metodo, _, _ in falso.llamadas] == ["estado", "enviar"]
    assert outbox.estado(str(tmp_path))["outbox"] == 1

    reloj.avanzar(1)
    motor.drenar(tmp_path, falso, CFG, reloj, max_registros=10, max_segundos=5)
    assert [metodo for metodo, _, _ in falso.llamadas] == ["estado", "enviar", "estado"]
    assert outbox.estado(str(tmp_path))["done"] == 1


def test_limita_los_reenvios_por_drenaje(motor, outbox, tmp_path, reloj):
    cuerpo = registro()
    clave = identidad(cuerpo)
    sembrar(outbox, tmp_path, cuerpo, reloj)
    falso = ConsumidorFalso()
    falso.programar("enviar", clave, *([INCIERTO] * 8))

    motor.drenar(tmp_path, falso, CFG, reloj, max_registros=8, max_segundos=5,
                 max_llamadas=16, cortesia_incierto_s=0)

    assert 1 <= len(falso.cuerpos_enviados) <= 3  # Un envío inicial y hasta dos reenvíos.
    assert outbox.estado(str(tmp_path))["outbox"] == 1


def test_reenvio_identico_sin_cortesia_es_idempotente(motor, outbox, tmp_path, reloj):
    cuerpo = registro()
    clave = identidad(cuerpo)
    sembrar(outbox, tmp_path, cuerpo, reloj)
    falso = ConsumidorFalso(confirmar_incierto=True)
    # La primera escritura entra, pero su respuesta se pierde y el primer estado sigue ausente.
    falso.programar("estado", clave, AUSENTE, AUSENTE)
    falso.programar("enviar", clave, INCIERTO)

    for _ in range(2):
        motor.drenar(tmp_path, falso, CFG, reloj, max_registros=10, max_segundos=5,
                     cortesia_incierto_s=0)

    assert [metodo for metodo, _, _ in falso.llamadas] == ["estado", "enviar", "estado", "enviar"]
    assert falso.cuerpos_enviados[0] == falso.cuerpos_enviados[1] == falso.registros[clave]
    assert falso.confirmaciones == [clave]
    assert outbox.estado(str(tmp_path))["done"] == 1


@pytest.mark.parametrize(
    "metodo,respuesta,espera",
    [
        pytest.param("estado", {"status": "transitorio", "http_status": 429, "retry_after": 2},
                     2, id="429-al-conciliar"),
        pytest.param("enviar", {"status": "transitorio", "http_status": 429, "retry_after": 2},
                     2, id="429-al-enviar"),
        pytest.param("enviar", {"status": "transitorio", "retry_after": 2},
                     2, id="retry-after-tipado-al-enviar"),
        pytest.param("estado", {"status": "transitorio"}, None, id="transitorio-al-conciliar"),
    ],
)
def test_para_toda_la_credencial_sin_consumir_intentos(
    motor, outbox, tmp_path, reloj, metodo, respuesta, espera
):
    primero, segundo = registro(), registro("otro-grupo")
    sobre = sembrar(outbox, tmp_path, primero, reloj, intentos=2)
    sembrar(outbox, tmp_path, segundo, reloj, prioridad=1)
    falso = ConsumidorFalso()
    falso.programar(metodo, identidad(primero), respuesta)

    motor.drenar(tmp_path, falso, CFG, reloj, max_registros=10, max_segundos=5)

    esperadas = ["estado"] if metodo == "estado" else ["estado", "enviar"]
    assert [(m, clave) for m, clave, _ in falso.llamadas] == [
        (m, identidad(primero)) for m in esperadas
    ]
    assert outbox.estado(str(tmp_path))["outbox"] == 2
    assert outbox.estado(str(tmp_path))["dead-letter"] == 0
    datos = leer(Path(f"{sobre}.intentos"))
    assert datos["intentos"] == 2
    if espera is None:
        assert datos["no_antes_de"] > reloj.time()
    else:
        assert datos["no_antes_de"] <= reloj.time()
        reloj.avanzar(espera - 1)
        motor.drenar(tmp_path, falso, CFG, reloj, max_registros=10, max_segundos=5)
        assert len(falso.llamadas) == len(esperadas)
        reloj.avanzar(1)
        motor.drenar(tmp_path, falso, CFG, reloj, max_registros=10, max_segundos=5)
        assert outbox.estado(str(tmp_path))["done"] == 2


def test_cuota_detiene_escrituras_y_permite_conciliar(motor, outbox, tmp_path, reloj):
    agotada, conciliable, ausente = registro(), registro("confirmada"), registro("nueva")
    for prioridad, cuerpo in enumerate((agotada, conciliable, ausente)):
        sembrar(outbox, tmp_path, cuerpo, reloj, prioridad=prioridad)
    falso = ConsumidorFalso()
    falso.programar("enviar", identidad(agotada),
                    {"status": "transitorio", "error_code": "quota_exceeded", "retry_after": 7200})
    falso.programar("estado", identidad(conciliable), COMPLETO)

    motor.drenar(tmp_path, falso, CFG, reloj, max_registros=10, max_segundos=5)

    assert [(m, clave) for m, clave, _ in falso.llamadas] == [
        ("estado", identidad(agotada)), ("enviar", identidad(agotada)),
        ("estado", identidad(conciliable)), ("estado", identidad(ausente)),
    ]
    assert outbox.estado(str(tmp_path))["done"] == 1
    assert outbox.estado(str(tmp_path))["outbox"] == 2

    # La cuota sigue vigente después de una hora, pero permite conciliar.
    reloj.avanzar(3600)
    falso.llamadas.clear()
    motor.drenar(tmp_path, falso, CFG, reloj, max_registros=10, max_segundos=5)
    assert sorted((m, clave) for m, clave, _ in falso.llamadas) == sorted([
        ("estado", identidad(agotada)), ("estado", identidad(ausente)),
    ])
    assert outbox.estado(str(tmp_path))["outbox"] == 2

    otra_cola = tmp_path / "otra-cola"
    otra_credencial = {"huella_credencial": "credencial-2"}
    sembrar(outbox, otra_cola, registro("otro-acceso"), reloj)
    motor.drenar(otra_cola, falso, otra_credencial, reloj, max_registros=10, max_segundos=5)
    assert outbox.estado(str(otra_cola))["done"] == 1

    reloj.avanzar(3600)
    motor.drenar(tmp_path, falso, CFG, reloj, max_registros=10, max_segundos=5)
    assert outbox.estado(str(tmp_path))["done"] == 3


def test_el_tope_cuenta_consulta_envio_y_reconciliacion(motor, outbox, tmp_path, reloj):
    primero, segundo = registro(), registro("segundo")
    sembrar(outbox, tmp_path, primero, reloj)
    sembrar(outbox, tmp_path, segundo, reloj, prioridad=1)
    falso = ConsumidorFalso()
    falso.programar("estado", identidad(primero), AUSENTE, COMPLETO)
    falso.programar("enviar", identidad(primero), CONFLICTO)

    motor.drenar(tmp_path, falso, CFG, reloj, max_registros=10, max_segundos=5, max_llamadas=3)

    assert [(m, clave) for m, clave, _ in falso.llamadas] == [
        (m, identidad(primero)) for m in ("estado", "enviar", "estado")
    ]
    assert outbox.estado(str(tmp_path))["outbox"] == 1
    assert outbox.estado(str(tmp_path))["processing"] == 0


def test_tope_por_defecto_no_supera_la_rafaga(motor, outbox, tmp_path, reloj):
    falso = ConsumidorFalso()
    for i in range(32):
        cuerpo = registro(f"entrada-{i}")
        sembrar(outbox, tmp_path, cuerpo, reloj, prioridad=i)
        clave = identidad(cuerpo)
        falso.programar("estado", clave, AUSENTE, COMPLETO)
        falso.programar("enviar", clave, CONFLICTO)

    motor.drenar(tmp_path, falso, CFG, reloj, max_registros=100, max_segundos=5)

    assert 0 < len(falso.llamadas) <= 60
    assert outbox.estado(str(tmp_path))["outbox"] > 0


def test_tope_de_llamadas_aplaza_la_reconciliacion_de_un_conflicto(motor, outbox, tmp_path, reloj):
    cuerpo = registro()
    clave = identidad(cuerpo)
    sembrar(outbox, tmp_path, cuerpo, reloj)
    falso = ConsumidorFalso()
    falso.programar("estado", clave, AUSENTE, AUSENTE)
    falso.programar("enviar", clave, CONFLICTO)

    motor.drenar(tmp_path, falso, CFG, reloj, max_registros=10, max_segundos=5, max_llamadas=2)

    assert [metodo for metodo, _, _ in falso.llamadas] == ["estado", "enviar"]
    assert outbox.estado(str(tmp_path))["outbox"] == 1
    assert outbox.estado(str(tmp_path))["processing"] == 0

    motor.drenar(tmp_path, falso, CFG, reloj, max_registros=10, max_segundos=5)

    assert [metodo for metodo, _, _ in falso.llamadas] == ["estado", "enviar", "estado"]
    assert outbox.estado(str(tmp_path))["dead-letter"] == 1


def test_tope_de_registros_cuenta_los_sobres_reclamados(motor, outbox, tmp_path, reloj):
    v1, v2 = registro(), registro(orden=2)
    for cuerpo in (v1, v2):
        sembrar(outbox, tmp_path, cuerpo, reloj)
    falso = ConsumidorFalso()

    motor.drenar(tmp_path, falso, CFG, reloj, max_registros=1, max_segundos=5)

    assert [(metodo, clave) for metodo, clave, _ in falso.llamadas] == [
        ("estado", identidad(v1)), ("enviar", identidad(v1)),
    ]
    assert outbox.estado(str(tmp_path))["outbox"] == 1
    assert outbox.estado(str(tmp_path))["processing"] == 0


def test_tope_de_tiempo_se_comprueba_entre_llamadas(motor, outbox, tmp_path, reloj, monkeypatch):
    cuerpo = registro()
    sembrar(outbox, tmp_path, cuerpo, reloj)
    falso = ConsumidorFalso()
    estado_remoto = falso.estado_remoto

    def consulta_lenta(registro, cfg):
        respuesta = estado_remoto(registro, cfg)
        reloj.avanzar(5)
        return respuesta

    monkeypatch.setattr(falso, "estado_remoto", consulta_lenta)
    motor.drenar(tmp_path, falso, CFG, reloj, max_registros=10, max_segundos=5)

    assert [metodo for metodo, _, _ in falso.llamadas] == ["estado"]
    assert outbox.estado(str(tmp_path))["outbox"] == 1
    assert outbox.estado(str(tmp_path))["processing"] == 0


def test_purga_done_y_reencolado_con_otra_redaccion_concilia_sin_enviar(
    motor, outbox, tmp_path, reloj
):
    cuerpo = registro()
    clave = identidad(cuerpo)
    motor.encolar(tmp_path, clave, cuerpo)
    falso = ConsumidorFalso()
    motor.drenar(tmp_path, falso, CFG, reloj, max_registros=5, max_segundos=5)
    assert falso.confirmaciones == [clave]
    assert outbox.estado(str(tmp_path))["done"] == 1

    reloj.avanzar(2 * 86400)
    assert outbox.purgar_antiguos(str(tmp_path), "done", dias=1) == 1
    falso.llamadas.clear()
    motor.encolar(tmp_path, clave, registro(contenido="café [nuevo marcador]"))
    motor.drenar(tmp_path, falso, CFG, reloj, max_registros=5, max_segundos=5)

    assert [(metodo, id_) for metodo, id_, _ in falso.llamadas] == [("estado", clave)]
    assert len(falso.cuerpos_enviados) == 1
    assert outbox.estado(str(tmp_path))["done"] == 1


def test_cargador_rechaza_el_modulo_privado():
    with pytest.raises(binit.AdaptadorNoDisponible, match="no cumple la forma"):
        binit.cargar_adaptador("_delivery")
    with pytest.raises(binit.AdaptadorNoDisponible, match="no se encontró"):
        binit.cargar_adaptador("delivery")


def test_motor_y_consumidor_no_dependen_del_cliente_de_red():
    falso = Path(__file__).with_name("fixtures") / "consumidor_falso.py"
    for ruta in (DELIVERY, falso):
        arbol = ast.parse(ruta.read_text(encoding="utf-8"))
        referencias = [
            nodo.value if isinstance(nodo, ast.Constant) else ast.unparse(nodo)
            for nodo in ast.walk(arbol)
            if isinstance(nodo, (ast.Import, ast.ImportFrom))
            or (isinstance(nodo, ast.Constant) and isinstance(nodo.value, str))
        ]
        assert not any("mcp_client" in ref or "mcp-client" in ref for ref in referencias)


def test_cada_drenaje_avanza_con_2000_sobres(motor, tmp_path, reloj, monkeypatch):
    sobres = sembrar_lote(tmp_path, 2000)
    abrir = Path.open
    plazo = 5

    def abrir_con_coste(ruta, *args, **kwargs):
        if ruta.parent == sobres and ruta.suffix == ".json":
            reloj.avanzar(1 / 32)
        return abrir(ruta, *args, **kwargs)

    monkeypatch.setattr(Path, "open", abrir_con_coste)
    falso = ConsumidorFalso()
    avances = []
    for _ in range(2):
        inicio = reloj.monotonic()
        informe = motor.drenar(tmp_path, falso, CFG, reloj, max_registros=1,
                               max_segundos=plazo, max_llamadas=2)
        avances.append((informe["registros"], informe["llamadas"], reloj.monotonic() - inicio))

    assert len(falso.confirmaciones) == 2, avances
    assert all(registros == 1 and llamadas <= 2 and segundos <= plazo
               for registros, llamadas, segundos in avances), avances


def test_drena_la_version_elegible_mas_antigua_con_entrada_sostenida(
    motor, outbox, tmp_path, reloj, monkeypatch,
):
    falso = ConsumidorFalso()

    def encolar(cuerpo):
        ruta = motor.encolar(tmp_path, identidad(cuerpo), cuerpo)
        os.utime(ruta, (reloj.time(), reloj.time()))
        reloj.avanzar(1)

    def drenar():
        return motor.drenar(tmp_path, falso, CFG, reloj, max_registros=1,
                            max_segundos=5, max_llamadas=2)

    primera, antigua = registro("antigua"), registro("antigua", orden=2)
    encolar(primera)
    drenar()
    assert falso.confirmaciones == [identidad(primera)]

    encolar(antigua)
    bloqueada, anterior = registro("bloqueada", orden=2), registro("bloqueada")
    encolar(bloqueada)
    encolar(anterior)
    falso.programar("estado", identidad(anterior), {"status": "pendiente", "plazo": 3600})

    reclamar = outbox.reclamar
    reclamados = []

    def observar_reclamo(*args, **kwargs):
        item = reclamar(*args, **kwargs)
        if item is not None:
            reclamados.append(identidad(item["payload"]))
        return item

    monkeypatch.setattr(outbox, "reclamar", observar_reclamo)
    limite_drenajes = 4
    for vuelta in range(limite_drenajes):
        # Cada lote supera las 32 lecturas nuevas del índice con max_registros=1.
        for i in range(33):
            encolar(registro(f"nueva-{vuelta}-{i}"))
        drenar()

    assert identidad(bloqueada) not in reclamados, reclamados
    assert identidad(antigua) in falso.confirmaciones, (
        f"La v2 elegible más antigua sigue pendiente tras {limite_drenajes} drenajes",
        falso.confirmaciones,
    )


def test_sanea_y_acota_la_causa_guardada(motor, outbox, tmp_path, reloj):
    cuerpo = registro()
    sembrar(outbox, tmp_path, cuerpo, reloj)
    falso = ConsumidorFalso()
    causa = "Versión inválida:\x1b[2J\r\n\x85\u202e\u2028\u2029" + "x" * 50_000
    falso.programar("enviar", identidad(cuerpo), {"status": "permanente", "causa": causa})

    motor.drenar(tmp_path, falso, CFG, reloj, max_registros=1, max_segundos=5)

    sidecar, = (tmp_path / "dead-letter").glob("*.causa.json")
    esperada = ("Versión inválida:" + " " * 7 + "x" * 400)[:400]
    guardada = leer(sidecar)["causa"]
    assert (len(guardada), guardada[:32]) == (400, esperada[:32])
    assert guardada == esperada


@pytest.mark.parametrize("metodo,limite", [
    pytest.param("estado", {"http_status": 429}, id="429-al-conciliar"),
    pytest.param("enviar", {"http_status": 429}, id="429-al-enviar"),
    pytest.param("enviar", {"error_code": "quota_exceeded"}, id="cuota-al-enviar"),
])
def test_otra_credencial_puede_entregar_el_mismo_sobre(
    motor, outbox, tmp_path, reloj, metodo, limite,
):
    cuerpo = registro()
    clave = identidad(cuerpo)
    sobre = sembrar(outbox, tmp_path, cuerpo, reloj, intentos=2)
    otra_cfg = {**CFG, "huella_credencial": "credencial-2"}
    falso = ConsumidorFalso()
    falso.programar(metodo, clave, {"status": "transitorio", "retry_after": 3000, **limite})

    motor.drenar(tmp_path, falso, CFG, reloj, max_registros=1, max_segundos=5)
    intentos = leer(Path(f"{sobre}.intentos"))["intentos"]
    falso.llamadas.clear()
    motor.drenar(tmp_path, falso, CFG, reloj, max_registros=1, max_segundos=5)
    espera_con_la_misma = falso.llamadas.copy()
    falso.llamadas.clear()
    motor.drenar(tmp_path, falso, otra_cfg, reloj, max_registros=1, max_segundos=5)

    assert falso.llamadas == [(paso, clave, otra_cfg["huella_credencial"]) for paso in ("estado", "enviar")]
    assert falso.confirmaciones == [clave]
    assert intentos == 2
    assert espera_con_la_misma == ([("estado", clave, CFG["huella_credencial"])]
                                 if "error_code" in limite else [])
