"""Acceso y avisos durables del motor, con reloj y consumidor en memoria."""

import importlib.util
from hashlib import sha256

import pytest

from fixtures.consumidor_falso import ConsumidorFalso, identidad
from test_delivery import COMPLETO, PENDIENTE, leer, motor, outbox, registro, reloj, sembrar


CLAVE_INICIAL = "fixture-secret-initial-4bf42d"
CLAVE_ROTADA = "fixture-secret-rotated-d71a90"
HUELLA_INICIAL = sha256(CLAVE_INICIAL.encode()).hexdigest()
HUELLA_ROTADA = sha256(CLAVE_ROTADA.encode()).hexdigest()
CFG = {"project_id": "proyecto-uno", "huella_credencial": HUELLA_INICIAL, "clave": CLAVE_INICIAL}
REMEDIO_401 = "clave caducada, revocada o rotada: crea o rota la clave y actualiza el fichero"
RECHAZADA = {"status": "credencial_rechazada", "http_status": 401, "remedy": REMEDIO_401}


def _drenar(motor, cola, consumidor, reloj, cfg=CFG):
    return motor.drenar(cola, consumidor, cfg, reloj, max_registros=10, max_segundos=5)


@pytest.mark.parametrize("fase", ["estado", "enviar"])
def test_401_detiene_el_drenaje_sin_perder_ni_consumir_registros(motor, outbox, reloj, tmp_path, fase):
    primero, segundo = registro(), registro("otra-entrada")
    sobre = sembrar(outbox, tmp_path, primero, reloj, intentos=2)
    sembrar(outbox, tmp_path, segundo, reloj, prioridad=1)
    falso = ConsumidorFalso()
    falso.programar(fase, identidad(primero), RECHAZADA)

    informe = _drenar(motor, tmp_path, falso, reloj)

    esperadas = ["estado"] if fase == "estado" else ["estado", "enviar"]
    assert falso.llamadas == [(metodo, identidad(primero), HUELLA_INICIAL) for metodo in esperadas]
    estado = outbox.estado(str(tmp_path))
    assert (estado["outbox"], estado["processing"], estado["dead-letter"]) == (2, 0, 0)
    assert leer(sobre) == primero
    assert outbox._leer_sidecar(str(sobre) + outbox.INTENTOS_SUFFIX)["intentos"] == 2
    assert (informe["motivo"], informe.get("remedio")) == ("credencial_rechazada", REMEDIO_401)


def test_401_persiste_al_recargar_y_el_drenaje_se_reanuda_con_otra_huella(motor, outbox, reloj, tmp_path):
    cuerpo = registro()
    sembrar(outbox, tmp_path, cuerpo, reloj)
    falso = ConsumidorFalso()
    falso.programar("enviar", identidad(cuerpo), RECHAZADA)
    _drenar(motor, tmp_path, falso, reloj)
    reloj.avanzar(7 * 86400)

    recargado = importlib.util.module_from_spec(motor.__spec__)
    motor.__spec__.loader.exec_module(recargado)
    falso = ConsumidorFalso()
    bloqueado = _drenar(recargado, tmp_path, falso, reloj)
    llamadas_misma_huella = falso.llamadas.copy()
    retenidos = outbox.estado(str(tmp_path))["outbox"]
    falso.llamadas.clear()

    rotada = {**CFG, "huella_credencial": HUELLA_ROTADA, "clave": CLAVE_ROTADA}
    _drenar(recargado, tmp_path, falso, reloj, rotada)

    assert llamadas_misma_huella == [], "La huella rechazada volvió a hacer peticiones"
    assert bloqueado["motivo"] == "credencial_rechazada"
    assert bloqueado.get("remedio") == REMEDIO_401
    assert retenidos == 1
    assert falso.llamadas == [(metodo, identidad(cuerpo), HUELLA_ROTADA) for metodo in ("estado", "enviar")]
    assert outbox.estado(str(tmp_path))["done"] == 1


@pytest.mark.parametrize("fase,denegacion", [
    pytest.param("estado", RECHAZADA, id="m5-http-401"),
    pytest.param("estado", {"status": "configuracion", "causa": "Operation not permitted"}, id="m5-permiso-retirado"),
    pytest.param("estado", {"status": "configuracion", "causa": "Resource not found"}, id="m5-proyecto-invisible"),
    pytest.param("enviar", {"status": "configuracion", "causa": "Resource not found"}, id="m7-envio-no-visible"),
    pytest.param("enviar", {"status": "configuracion", "causa": "Capture is disabled for this project"},
                 id="m7-captura-apagada"),
])
def test_m5_m7_invalida_el_acceso_y_retiene_la_configuracion(
    motor, outbox, reloj, tmp_path, fase, denegacion,
):
    confirmado, fallido, siguiente = registro(), registro("fallido"), registro("siguiente")
    sembrar(outbox, tmp_path, confirmado, reloj)
    sobre = sembrar(outbox, tmp_path, fallido, reloj, prioridad=1, intentos=2)
    sembrar(outbox, tmp_path, siguiente, reloj, prioridad=2)
    proyecto = CFG["project_id"]
    observado = []
    contextos = []

    class ConsumidorConAcceso(ConsumidorFalso):
        def estado_remoto(self, cuerpo, cfg):
            # El consumidor consulta el contexto de la corrida para clasificar
            # respuestas ambiguas. Recibe una vista consultable por pareja.
            probado = cfg.get("acceso_probado", lambda huella, project_id: False)
            contextos.append(probado)
            observado.append((
                probado(HUELLA_INICIAL, proyecto),
                probado(HUELLA_INICIAL, "otro-proyecto"),
                probado(HUELLA_ROTADA, proyecto),
            ))
            return super().estado_remoto(cuerpo, cfg)

    falso = ConsumidorConAcceso()
    falso.programar("estado", identidad(confirmado), COMPLETO)
    falso.programar(fase, identidad(fallido), denegacion)

    informe = _drenar(motor, tmp_path, falso, reloj)

    esperadas = [("estado", identidad(confirmado)), ("estado", identidad(fallido))]
    if fase == "enviar":
        esperadas.append(("enviar", identidad(fallido)))
    assert [(metodo, clave) for metodo, clave, _ in falso.llamadas] == esperadas
    estado = outbox.estado(str(tmp_path))
    assert (estado["outbox"], estado["done"], estado["processing"], estado["dead-letter"]) == (2, 1, 0, 0)
    assert leer(sobre) == fallido
    assert outbox._leer_sidecar(str(sobre) + outbox.INTENTOS_SUFFIX)["intentos"] == 2
    assert (
        observado, contextos[-1](HUELLA_INICIAL, proyecto), informe["motivo"],
    ) == (
        [(False, False, False), (True, False, False)], False, denegacion["status"],
    )


def test_persiste_el_hash_sin_escribir_el_valor_de_la_clave(motor, outbox, reloj, tmp_path):
    cuerpo = registro()
    sembrar(outbox, tmp_path, cuerpo, reloj)
    falso = ConsumidorFalso()
    falso.programar("enviar", identidad(cuerpo), RECHAZADA, RECHAZADA)
    rotada = {**CFG, "huella_credencial": HUELLA_ROTADA, "clave": CLAVE_ROTADA}
    huellas_en_estado = set()

    for cfg in (CFG, rotada):
        _drenar(motor, tmp_path, falso, reloj, cfg)
        huella = cfg["huella_credencial"]
        for ruta in tmp_path.rglob("*"):
            if not ruta.is_file():
                continue
            nombre = ruta.relative_to(tmp_path).as_posix()
            datos = ruta.read_bytes()
            for clave in (CLAVE_INICIAL, CLAVE_ROTADA):
                assert clave not in nombre and clave.encode() not in datos, nombre
            if nombre.startswith(".delivery/") and (huella in nombre or huella.encode() in datos):
                huellas_en_estado.add(huella)
        reloj.avanzar(7 * 86400)

    assert huellas_en_estado == {HUELLA_INICIAL, HUELLA_ROTADA}, "Faltan las huellas SHA-256 de los rechazos"


def test_m8_estado_conserva_la_antiguedad_desde_el_primer_pendiente(motor, outbox, reloj, tmp_path):
    cuerpo = registro()
    sembrar(outbox, tmp_path, cuerpo, reloj, prioridad=-86400)
    falso = ConsumidorFalso()
    falso.programar("estado", identidad(cuerpo), PENDIENTE, PENDIENTE, COMPLETO)

    def antiguedad():
        # Punto de lectura compartido por los diagnósticos de entrega.
        estado = getattr(motor, "estado", lambda *args, **kwargs: {})
        return estado(tmp_path, reloj, umbral_pendiente_s=60).get("pendiente_mas_antiguo_s")

    antes = antiguedad()
    _drenar(motor, tmp_path, falso, reloj)
    reciente = antiguedad()
    reloj.avanzar(61)
    _drenar(motor, tmp_path, falso, reloj)
    antiguo = antiguedad()
    reloj.avanzar(17)
    _drenar(motor, tmp_path, falso, reloj)

    assert (antes, reciente, antiguo, antiguedad()) == (None, None, 61, None)
