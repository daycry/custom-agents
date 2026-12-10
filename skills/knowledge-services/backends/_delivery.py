"""Motor de entrega para los adaptadores de conocimiento."""

from collections import defaultdict, deque
from copy import deepcopy
from hashlib import sha256
from heapq import heapify, heappop, heappush
import importlib.util
import json
import math
from pathlib import Path
import re
import stat
import sys
import time


_SHARED = Path(__file__).resolve().parents[3] / "agent-kits" / "shared"
_MAX_ESPERA = 24 * 3600
_UMBRAL_PENDIENTE_S = 24 * 3600
_REMEDIO_401 = "clave caducada, revocada o rotada: crea o rota la clave y actualiza el fichero"


def _cargar_compartido(nombre):
    ruta = _SHARED / f"{nombre}.py"
    existente = sys.modules.get(nombre)
    if existente is not None and getattr(existente, "__file__", None) == str(ruta):
        return existente
    clave = f"_knowledge_delivery_{nombre}"
    if clave not in sys.modules:
        spec = importlib.util.spec_from_file_location(clave, ruta)
        modulo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modulo)
        sys.modules[clave] = modulo
    return sys.modules[clave]


outbox = _cargar_compartido("outbox")
_state = _cargar_compartido("local-state")
_reader = _cargar_compartido("local-read")


class _DrenajeOcupado(Exception):
    pass


def _validar_estado(condicion, causa):
    if not condicion:
        if causa == "state_busy":
            raise _DrenajeOcupado
        raise OSError(causa)


_IO = _state.StateIO(_reader, _validar_estado, lambda _: None, maximum=64)


def _hash(clave):
    return sha256(clave.encode("utf-8")).hexdigest()


def encolar(cola, clave, cuerpo):
    """Guarda el primer sobre de cada identidad y conserva su cuerpo."""
    return outbox.escribir(str(cola), _hash(clave), cuerpo)


class _Drenaje:
    def __init__(self, cfg, reloj, segundos, llamadas):
        self.reloj = reloj
        self.limite = reloj.monotonic() + segundos
        self.max_llamadas = llamadas
        self.llamadas = 0
        self.pareja = (cfg["huella_credencial"], cfg.get("project_id"))
        self.acceso = False
        self.cfg = dict(cfg, acceso_probado=self.acceso_probado)

    def acceso_probado(self, huella, project_id):
        return self.acceso and self.pareja == (huella, project_id)

    def disponible(self):
        return self.llamadas < self.max_llamadas and self.reloj.monotonic() < self.limite

    def llamar(self, metodo, cuerpo):
        if not self.disponible():
            return None
        self.llamadas += 1
        resultado = metodo(deepcopy(cuerpo), self.cfg)
        if resultado is None:
            return None
        if resultado.get("http_status") == 401:
            resultado = dict(resultado, status="credencial_rechazada")
        status = resultado.get("status")
        # La ausencia puede ser ambigua. Solo una respuesta que confirma
        # el registro prueba acceso, y solo durante este drenaje.
        if status in ("credencial_rechazada", "configuracion"):
            self.acceso = False
        elif status in ("completo", "pendiente", "terminal") and self.pareja[1] is not None:
            self.acceso = True
        return resultado


def _sobres(carpeta, sufijo=".json"):
    try:
        for ruta in carpeta.iterdir():
            if (ruta.name.endswith(sufijo) and not ruta.name.startswith(".tmp-")
                    and not ruta.name.endswith((".manifest.json", ".causa.json"))):
                try:
                    info = ruta.lstat()
                except FileNotFoundError:
                    continue
                if stat.S_ISREG(info.st_mode):
                    yield ruta, info.st_mtime_ns
    except FileNotFoundError:
        return


def _grupos_pendientes(cola, presupuesto, cortesia):
    # El motor conserva el cerrojo durante las llamadas remotas. Recupera los
    # sobres que un drenaje previo abandonara en processing sin gastar intentos.
    for ruta, _ in _sobres(cola / "processing"):
        if not presupuesto.disponible():
            break
        if not outbox.ceder_paso(ruta, cortesia_s=cortesia):
            raise OSError("No se pudo recuperar el registro reclamado")

    grupos = defaultdict(list)
    for carpeta, sufijo in (("outbox", ".json"), ("processing", ".json.claiming")):
        for ruta, antiguedad in _sobres(cola / carpeta, sufijo):
            if not presupuesto.disponible():
                return {}
            clave = ruta.name[:-len(sufijo)]
            try:
                with ruta.open(encoding="utf-8") as archivo:
                    cuerpo = json.load(archivo)
            except FileNotFoundError:
                continue
            except ValueError:
                cuerpo = None
            identidad = isinstance(cuerpo, dict) and isinstance(cuerpo.get("grupo"), str)
            grupo = cuerpo["grupo"] if identidad else None
            orden = cuerpo.get("orden") if identidad else None
            if type(orden) is not int:
                orden = -1
            grupos[grupo].append((orden, antiguedad, clave))
    return {grupo: deque(sorted(sobres)) for grupo, sobres in grupos.items()}


def _plazo(valor, defecto, minimo=1, maximo=_MAX_ESPERA):
    if type(valor) not in (int, float) or (isinstance(valor, float) and not math.isfinite(valor)):
        valor = defecto
    return max(minimo, min(maximo, valor))


def _aplazar(item, segundos):
    if not outbox.ceder_paso(item, cortesia_s=min(segundos, outbox.BACKOFF_MAX_S)):
        raise OSError("No se pudo aplazar el registro reclamado")


def _guardar_numero(ruta, valor):
    outbox._escribir_atomico(str(ruta), str(valor), dir_raiz=str(ruta.parent))


def estado(cola, reloj=time, *, umbral_pendiente_s=_UMBRAL_PENDIENTE_S):
    """Devuelve el tiempo en pendiente si hay un registro que supera el umbral."""
    cola = Path(cola).absolute()
    ahora = reloj.time()
    mayor = umbral_pendiente_s
    sufijo = ".pendiente"
    for ruta, _ in _sobres(cola / ".delivery", sufijo):
        sobre = f"{ruta.name[:-len(sufijo)]}.json"
        if not any((cola / carpeta / nombre).is_file() for carpeta, nombre in (
            ("outbox", sobre), ("processing", sobre), ("processing", f"{sobre}.claiming"),
        )):
            continue
        try:
            datos, _ = _IO.read(ruta, 64)
        except FileNotFoundError:
            continue  # Otro drenaje pudo completar el registro durante la lectura.
        desde = float(datos)
        if not math.isfinite(desde):
            raise ValueError("Marca de entrega pendiente no valida")
        mayor = max(mayor, ahora - desde)
    return {"pendiente_mas_antiguo_s": mayor if mayor > umbral_pendiente_s else None}


def _restante(ruta, reloj):
    try:
        datos, _ = _IO.read(ruta, 64)
    except FileNotFoundError:
        return 0
    hasta = float(datos)
    return _plazo(hasta - reloj.time(), 0, minimo=0)


def _limite_credencial(resultado):
    codigo = resultado.get("error_code")
    espera = resultado.get("retry_after")
    if codigo == "quota_exceeded":
        return "escritura", _plazo(espera, 3600)
    if espera is not None or resultado.get("http_status") == 429 or codigo == "rate_limited":
        return "total", _plazo(espera, outbox.BACKOFF_S)
    return None, 0


def _ausencia(resultado):
    return (resultado is not None and resultado.get("status") == "ausente"
            and not _limite_credencial(resultado)[0])


def _resolver_conflicto(resultado):
    if _ausencia(resultado):
        return {"status": "permanente", "causa": "Conflicto de identidad sin confirmar en el destino"}
    return resultado


def _entregar(item, consumidor, presupuesto, estado, bloqueos, cortesia):
    cuerpo = item["payload"]
    if (not isinstance(cuerpo, dict) or not isinstance(cuerpo.get("grupo"), str)
            or type(cuerpo.get("orden")) is not int or not isinstance(cuerpo.get("operacion"), str)):
        resultado = {"status": "permanente", "causa": "Registro de entrega mal formado"}
    else:
        resultado = presupuesto.llamar(consumidor.estado_remoto, cuerpo)

    conflicto = estado / f"{item['clave']}.conflict"
    pendiente = estado / f"{item['clave']}.pendiente"
    consulta = True
    if _ausencia(resultado):
        pendiente.unlink(missing_ok=True)
        if conflicto.exists():
            resultado = _resolver_conflicto(resultado)
        else:
            espera = _restante(bloqueos["escritura"], presupuesto.reloj)
            if espera:
                _aplazar(item, espera)
                return False, None, 0
            consulta = False
            resultado = presupuesto.llamar(consumidor.enviar, cuerpo)
            if (resultado and resultado.get("error_code") == "conflict"
                    and resultado.get("status") not in ("credencial_rechazada", "configuracion")
                    and not _limite_credencial(resultado)[0]):
                _guardar_numero(conflicto, 0)
                consulta = True
                resultado = _resolver_conflicto(presupuesto.llamar(consumidor.estado_remoto, cuerpo))

    if resultado is None:
        _aplazar(item, 0)
        return False, "presupuesto", 0

    status = resultado.get("status")
    if status == "credencial_rechazada":
        _guardar_numero(bloqueos[status], 1)
        _aplazar(item, 0)
        return False, status, 0
    if status == "configuracion":
        espera = _plazo(resultado.get("plazo"), outbox.BACKOFF_S)
        _aplazar(item, espera)
        return False, status, espera

    tipo, espera = _limite_credencial(resultado)
    if tipo:
        ruta = bloqueos[tipo]
        espera = max(espera, _restante(ruta, presupuesto.reloj))
        _guardar_numero(ruta, presupuesto.reloj.time() + espera)
        _aplazar(item, espera)
        return False, "limite_credencial" if tipo == "total" else None, espera
    if status in ("completo", "terminal"):
        manifiesto = {campo: resultado[campo] for campo in ("status", "recibo", "error_code") if campo in resultado}
        outbox.completar(item, manifiesto)
    elif status == "permanente":
        intentos = outbox._leer_sidecar(item["path"] + outbox.INTENTOS_SUFFIX)["intentos"]
        outbox.dead_letter(item, resultado.get("causa", "Fallo permanente de entrega"), intentos=intentos)
    else:
        espera = cortesia
        if status in ("pendiente", "transitorio"):
            espera = _plazo(resultado.get("plazo"), outbox.BACKOFF_S)
        if status == "pendiente" and not pendiente.exists():
            _guardar_numero(pendiente, presupuesto.reloj.time())
        if status == "transitorio" and consulta:
            _guardar_numero(bloqueos["total"], presupuesto.reloj.time() + espera)
            _aplazar(item, espera)
            return False, "conciliacion_transitoria", espera
        _aplazar(item, espera)
        return False, None, 0

    pendiente.unlink(missing_ok=True)
    conflicto.unlink(missing_ok=True)
    return True, None, 0


def drenar(cola, consumidor, cfg, reloj, max_registros, max_segundos, *,
           max_llamadas=60, cortesia_incierto_s=60):
    """Concilia con la credencial de escritura y aplica hasta los topes indicados.

    Antes de cada llamada se compara el reloj con el plazo. El consumidor
    aplica su propio timeout de E/S. Tras una entrega incierta se cede el
    registro hasta otro drenaje. La espera de 60 s da tiempo al destino para
    confirmar. Volver a enviar el mismo cuerpo debe ser idempotente aunque
    el primer intento siga en curso.

    El consumidor recibe acceso_probado(huella, project_id) en su cfg. Un
    rechazo de credencial persiste en la cola y cede el sobre para que una
    credencial nueva pueda conciliarlo enseguida.
    """
    cola = Path(cola).absolute()
    informe = {"registros": 0, "llamadas": 0, "motivo": None, "retry_after": 0}
    if min(max_registros, max_segundos, max_llamadas) <= 0 or not cola.is_dir():
        return informe
    presupuesto = _Drenaje(cfg, reloj, max_segundos, min(max_llamadas, 60))
    estado = cola / ".delivery"
    estado.mkdir(mode=0o700, exist_ok=True)
    huella = _hash(cfg["huella_credencial"])
    bloqueos = {tipo: estado / f"{huella}.{tipo}" for tipo in ("total", "escritura")}
    # Las marcas de cuota conservan su nombre anterior. La marca de rechazo
    # admite una huella SHA-256 o deriva una para identificadores antiguos.
    valor = cfg["huella_credencial"]
    rechazo = valor.lower() if re.fullmatch(r"[0-9a-fA-F]{64}", valor) else huella
    bloqueos["credencial_rechazada"] = estado / f"{rechazo}.rechazada"
    cortesia = _plazo(cortesia_incierto_s, 60, minimo=0, maximo=outbox.BACKOFF_MAX_S)

    try:
        with _IO.locked(estado, math.inf, initialize=True, wait=0):
            if bloqueos["credencial_rechazada"].exists():
                return dict(informe, motivo="credencial_rechazada", remedio=_REMEDIO_401)
            espera = _restante(bloqueos["total"], reloj)
            if espera:
                return dict(informe, motivo="limite_credencial", retry_after=espera)
            grupos = _grupos_pendientes(cola, presupuesto, cortesia)
            candidatos = [(sobres[0][1], sobres[0][2], grupo) for grupo, sobres in grupos.items()]
            heapify(candidatos)
            while candidatos and presupuesto.disponible() and informe["registros"] < max_registros:
                _, clave, grupo = heappop(candidatos)
                item = outbox.reclamar(str(cola), clave=clave, processing_ttl_s=math.inf)
                if item is None:
                    continue
                informe["registros"] += 1
                try:
                    terminado, motivo, espera = _entregar(
                        item, consumidor, presupuesto, estado, bloqueos, cortesia,
                    )
                except Exception:
                    outbox.ceder_paso(item, cortesia_s=cortesia)
                    raise
                informe["retry_after"] = max(informe["retry_after"], espera)
                if motivo:
                    informe["motivo"] = motivo
                    if motivo == "credencial_rechazada":
                        informe["remedio"] = _REMEDIO_401
                    break
                if terminado:
                    grupos[grupo].popleft()
                    if grupos[grupo]:
                        _, antiguedad, siguiente = grupos[grupo][0]
                        heappush(candidatos, (antiguedad, siguiente, grupo))
    except _DrenajeOcupado:
        informe["motivo"] = "drenaje_ocupado"
    informe["llamadas"] = presupuesto.llamadas
    return informe
