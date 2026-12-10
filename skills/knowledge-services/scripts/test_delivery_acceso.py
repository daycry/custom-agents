"""Acceso y avisos durables del motor, con reloj y consumidor en memoria."""

import importlib.util
import os
import shutil
import sqlite3
import stat
import subprocess
from hashlib import sha256
from pathlib import Path

import pytest

from fixtures.consumidor_falso import ConsumidorFalso, identidad
from test_delivery import AUSENTE, COMPLETO, PENDIENTE, leer, motor, outbox, registro, reloj, sembrar, sembrar_lote


CLAVE_INICIAL = "fixture-secret-initial-4bf42d"
CLAVE_ROTADA = "fixture-secret-rotated-d71a90"
HUELLA_INICIAL = sha256(CLAVE_INICIAL.encode()).hexdigest()
HUELLA_ROTADA = sha256(CLAVE_ROTADA.encode()).hexdigest()
CFG = {"project_id": "proyecto-uno", "huella_credencial": HUELLA_INICIAL, "clave": CLAVE_INICIAL}
REMEDIO_401 = "clave caducada, revocada o rotada: crea o rota la clave y actualiza el fichero"
RECHAZADA = {"status": "credencial_rechazada", "http_status": 401, "remedy": REMEDIO_401}


def _drenar(motor, cola, consumidor, reloj, cfg=CFG, **topes):
    return motor.drenar(cola, consumidor, cfg, reloj, max_registros=10, max_segundos=5, **topes)


def test_t20_n1_drenar_limpia_huerfanas_que_ocultan_un_pendiente(
    motor, outbox, reloj, tmp_path,
):
    cuerpo = registro("pendiente-real")
    ruta = Path(motor.encolar(tmp_path, identidad(cuerpo), cuerpo))
    consumidor = ConsumidorFalso()
    consumidor.programar("estado", identidad(cuerpo), PENDIENTE, PENDIENTE)
    _drenar(motor, tmp_path, consumidor, reloj)
    desde = reloj.time()
    # Estado persistido tras completar sobres y caer antes de borrar sus filas.
    with sqlite3.connect(tmp_path / ".delivery/entrega.sqlite3") as indice:
        indice.executemany("INSERT INTO sobres (clave, desde) VALUES (?, ?)",
                           [(f"{i:064x}", desde - 100) for i in range(256)])

    reloj.avanzar(90_200)
    _drenar(motor, tmp_path, consumidor, reloj)
    with sqlite3.connect(tmp_path / ".delivery/entrega.sqlite3") as indice:
        filas = indice.execute("SELECT clave, desde FROM sobres").fetchall()
    assert filas == [(ruta.stem, desde)], f"Quedan {len(filas) - 1} filas huérfanas en el índice"
    assert motor.estado(tmp_path, reloj)["pendiente_mas_antiguo_s"] == reloj.time() - desde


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
        huella = sha256(cfg["huella_credencial"].encode()).hexdigest()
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

    assert huellas_en_estado == {sha256(h.encode()).hexdigest() for h in (HUELLA_INICIAL, HUELLA_ROTADA)}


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


class ConsumidorConSonda(ConsumidorFalso):
    def __init__(self, resultado_sonda=COMPLETO):
        super().__init__()
        self.resultado_sonda = resultado_sonda

    def probar_acceso(self, cfg):
        huella, proyecto = cfg["huella_credencial"], cfg["project_id"]
        self.llamadas.append(("probar_acceso", proyecto, huella))
        assert not cfg["acceso_probado"](huella, proyecto)
        return self.resultado_sonda

    def estado_remoto(self, cuerpo, cfg):
        huella, proyecto = cfg["huella_credencial"], cfg["project_id"]
        probado = cfg["acceso_probado"]
        assert not probado(huella, "otro-proyecto")
        assert not probado(HUELLA_ROTADA, proyecto)
        self.llamadas.append(("estado", identidad(cuerpo), huella))
        return AUSENTE if probado(huella, proyecto) else {"status": "configuracion"}


def test_fix1_i1_una_sonda_demuestra_acceso_antes_del_primer_envio(motor, outbox, reloj, tmp_path):
    cuerpos = [registro(f"nueva-{i}") for i in range(3)]
    for i, cuerpo in enumerate(cuerpos):
        sembrar(outbox, tmp_path, cuerpo, reloj, prioridad=i)
    falso = ConsumidorConSonda()

    informe = _drenar(motor, tmp_path, falso, reloj, max_llamadas=7)

    assert falso.llamadas[:1] == [("probar_acceso", CFG["project_id"], HUELLA_INICIAL)]
    assert [paso for paso, _, _ in falso.llamadas] == ["probar_acceso"] + ["estado", "enviar"] * 3
    assert informe["llamadas"] == 7
    assert set(falso.confirmaciones) == {identidad(cuerpo) for cuerpo in cuerpos}
    assert outbox.estado(str(tmp_path))["done"] == 3


def test_fix1_i1_la_sonda_consume_una_llamada_del_presupuesto(motor, outbox, reloj, tmp_path):
    sembrar(outbox, tmp_path, registro(), reloj)
    falso = ConsumidorConSonda()

    informe = _drenar(motor, tmp_path, falso, reloj, max_llamadas=1)

    assert falso.llamadas == [("probar_acceso", CFG["project_id"], HUELLA_INICIAL)]
    assert informe["llamadas"] == 1
    assert outbox.estado(str(tmp_path))["outbox"] == 1


@pytest.mark.parametrize("respuesta,motivo", [
    pytest.param({"status": "transitorio", "http_status": 401}, "credencial_rechazada", id="http-401"),
    pytest.param({"status": "configuracion", "causa": "Proyecto no visible"}, "configuracion",
                 id="configuracion"),
])
def test_fix1_i1_clasifica_el_fallo_de_la_sonda(motor, outbox, reloj, tmp_path, respuesta, motivo):
    sembrar(outbox, tmp_path, registro(), reloj)
    falso = ConsumidorConSonda(respuesta)

    informe = _drenar(motor, tmp_path, falso, reloj)
    assert (informe["motivo"], informe["llamadas"], falso.llamadas) == (
        motivo, 1, [("probar_acceso", CFG["project_id"], HUELLA_INICIAL)],
    )
    estado = outbox.estado(str(tmp_path))
    assert (estado["outbox"], estado["processing"], estado["dead-letter"]) == (1, 0, 0)
    if motivo == "credencial_rechazada":
        assert informe.get("remedio") == REMEDIO_401
        siguiente = _drenar(motor, tmp_path, falso, reloj)
        assert (siguiente["motivo"], siguiente["llamadas"]) == (motivo, 0)


@pytest.mark.parametrize("corrupta", [
    pytest.param(b"invalida", id="texto"),
    pytest.param(b"NaN", id="no-finita"),
    pytest.param(b"1" * 65, id="demasiado-larga"),
])
def test_fix1_i3_cuenta_la_marca_ilegible_y_conserva_la_antiguedad(
    motor, outbox, reloj, tmp_path, corrupta,
):
    buena = sembrar(outbox, tmp_path, registro("buena"), reloj)
    mala = sembrar(outbox, tmp_path, registro("mala"), reloj)
    marcas = tmp_path / ".delivery"
    marcas.mkdir()
    (marcas / f"{buena.stem}.pendiente").write_text(str(reloj.time() - 90_000), encoding="ascii")
    (marcas / f"{mala.stem}.pendiente").write_bytes(corrupta)

    try:
        estado = motor.estado(tmp_path, reloj)
    except (ValueError, OSError) as error:
        raise AssertionError("Una marca corrupta impidió leer la antigüedad de las demás") from error

    assert estado["pendiente_mas_antiguo_s"] == 90_000
    assert estado.get("marcas_ilegibles") == 1


@pytest.mark.parametrize("cantidad,coste,limite", [
    pytest.param(2000, 0, 1999, id="tope-por-elementos"),
    pytest.param(4, 60, 1, id="tope-por-tiempo"),
])
def test_fix1_i3_estado_acota_las_marcas_leidas(motor, reloj, tmp_path, monkeypatch, cantidad, coste, limite):
    sobres = sembrar_lote(tmp_path, cantidad)
    marcas = tmp_path / ".delivery"
    marcas.mkdir()
    desde = str(reloj.time() - 90_000)
    for sobre in sobres.iterdir():
        (marcas / f"{sobre.stem}.pendiente").write_text(desde, encoding="ascii")
    leidas = 0

    def contar(ruta, tope, **kwargs):
        nonlocal leidas
        leidas += 1
        reloj.avanzar(coste)
        return desde.encode("ascii"), None

    monkeypatch.setattr(motor._IO, "read", contar)

    estado = motor.estado(tmp_path, reloj)

    assert 0 < leidas <= limite
    assert estado["pendiente_mas_antiguo_s"] == 90_000


@pytest.mark.parametrize("caida", [False, True], ids=["consulta", "caida-tras-completar"])
def test_fix2_i4_estado_encuentra_el_pendiente_mas_antiguo_con_pocas_entradas(
    motor, outbox, reloj, tmp_path, monkeypatch, caida,
):
    falso = ConsumidorFalso()
    claves = sorted((f"pendiente-{i}" for i in range(42)), key=lambda clave: sha256(clave.encode()).hexdigest())
    recientes, segunda, primera = claves[:-2], claves[-2], claves[-1]

    def encolar(clave):
        cuerpo = registro(clave)
        falso.programar("estado", identidad(cuerpo), PENDIENTE, PENDIENTE, PENDIENTE)
        return motor.encolar(tmp_path, clave, cuerpo)

    desde_primera = reloj.time()
    sobre = Path(encolar(primera))
    _drenar(motor, tmp_path, falso, reloj)
    reloj.avanzar(1_800)
    desde_segunda = reloj.time()
    encolar(segunda)
    _drenar(motor, tmp_path, falso, reloj)
    reloj.avanzar(90_200)
    for clave in recientes:
        encolar(clave)
    motor.drenar(tmp_path, falso, CFG, reloj, max_registros=50, max_segundos=5)

    if caida:
        # La cola confirmó el sobre antes de que el motor limpiara su marca local.
        reloj.avanzar(PENDIENTE["plazo"])
        item = outbox.reclamar(str(tmp_path), clave=sobre.stem)
        assert item is not None
        outbox.completar(item, {"status": "completo"})

    recargado = importlib.util.module_from_spec(motor.__spec__)
    motor.__spec__.loader.exec_module(recargado)
    scandir, listdir = os.scandir, os.listdir
    leidas = 0

    class EntradasContadas:
        def __init__(self, entradas):
            self.entradas = iter(entradas)

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return None

        def __iter__(self):
            return self

        def __next__(self):
            nonlocal leidas
            entrada = next(self.entradas)
            leidas += 1
            return entrada

    def es_cola(ruta):
        return isinstance(ruta, (str, os.PathLike)) and Path(ruta).absolute().is_relative_to(tmp_path)

    def contar_scandir(ruta="."):
        entradas = scandir(ruta)
        if not es_cola(ruta):
            return entradas
        with entradas:
            return EntradasContadas(sorted(entradas, key=lambda entrada: entrada.name))

    def contar_listdir(ruta="."):
        nonlocal leidas
        nombres = listdir(ruta)
        if es_cola(ruta):
            leidas += len(nombres)
        return nombres

    monkeypatch.setattr(os, "scandir", contar_scandir)
    monkeypatch.setattr(os, "listdir", contar_listdir)

    estado = recargado.estado(tmp_path, reloj)

    edad_esperada = reloj.time() - (desde_segunda if caida else desde_primera)
    assert (estado["pendiente_mas_antiguo_s"], leidas <= 8) == (edad_esperada, True), (estado, leidas)


def test_fix1_m2_un_valor_hexadecimal_no_se_persiste_literal(motor, outbox, reloj, tmp_path):
    cuerpo = registro()
    sembrar(outbox, tmp_path, cuerpo, reloj)
    falso = ConsumidorFalso()
    falso.programar("enviar", identidad(cuerpo), RECHAZADA)
    valor = "deadbeef" * 8

    _drenar(motor, tmp_path, falso, reloj, {**CFG, "huella_credencial": valor})

    marcas = sorted(ruta.name for ruta in (tmp_path / ".delivery").glob("*.rechazada"))
    assert marcas == [f"{sha256(valor.encode()).hexdigest()}.rechazada"]
    assert all(valor not in ruta.name and valor.encode() not in ruta.read_bytes()
               for ruta in tmp_path.rglob("*") if ruta.is_file())


def test_fix1_m4_restringe_permisos_de_una_carpeta_de_entrega_preexistente(
    motor, outbox, reloj, tmp_path,
):
    sembrar(outbox, tmp_path, registro(), reloj)
    estado = tmp_path / ".delivery"
    estado.mkdir()

    if os.name == "nt":
        if shutil.which("icacls") is None:
            pytest.skip("La comprobación de la DACL requiere icacls")

        def icacls(*args):
            return subprocess.run(["icacls", str(estado), *args], stdin=subprocess.DEVNULL,
                                  capture_output=True, check=True, timeout=10).stdout

        icacls("/grant:r", "*S-1-1-0:(RX)")
        assert b".delivery" in icacls("/findsid", "*S-1-1-0")
    else:
        estado.chmod(0o755)

    _drenar(motor, tmp_path, ConsumidorFalso(), reloj)

    if os.name == "nt":
        assert b".delivery" not in icacls("/findsid", "*S-1-1-0")
    else:
        assert stat.S_IMODE(estado.stat().st_mode) == 0o700
    assert outbox.estado(str(tmp_path))["done"] == 1
