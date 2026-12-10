"""Motor de entrega para los adaptadores de conocimiento."""

from collections import defaultdict, deque
from copy import deepcopy
from hashlib import sha256
from heapq import heapify, heappop, heappush
import importlib.util
import json
import math
from pathlib import Path
import stat
import sys


_SHARED = Path(__file__).resolve().parents[3] / "agent-kits" / "shared"
_MAX_ESPERA = 24 * 3600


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


class _Presupuesto:
    def __init__(self, reloj, segundos, llamadas):
        self.reloj = reloj
        self.limite = reloj.monotonic() + segundos
        self.max_llamadas = llamadas
        self.llamadas = 0

    def disponible(self):
        return self.llamadas < self.max_llamadas and self.reloj.monotonic() < self.limite

    def llamar(self, metodo, cuerpo, cfg):
        if not self.disponible():
            return None
        self.llamadas += 1
        return metodo(deepcopy(cuerpo), cfg)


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


def _guardar_plazo(ruta, hasta):
    outbox._escribir_atomico(str(ruta), str(hasta), dir_raiz=str(ruta.parent))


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


def _entregar(item, consumidor, cfg, presupuesto, estado, bloqueos, cortesia):
    cuerpo = item["payload"]
    if (not isinstance(cuerpo, dict) or not isinstance(cuerpo.get("grupo"), str)
            or type(cuerpo.get("orden")) is not int or not isinstance(cuerpo.get("operacion"), str)):
        resultado = {"status": "permanente", "causa": "Registro de entrega mal formado"}
    else:
        resultado = presupuesto.llamar(consumidor.estado_remoto, cuerpo, cfg)

    conflicto = estado / f"{item['clave']}.conflict"
    consulta = True
    if _ausencia(resultado):
        if conflicto.exists():
            resultado = _resolver_conflicto(resultado)
        else:
            espera = _restante(bloqueos["escritura"], presupuesto.reloj)
            if espera:
                _aplazar(item, espera)
                return False, None, 0
            consulta = False
            resultado = presupuesto.llamar(consumidor.enviar, cuerpo, cfg)
            if resultado and resultado.get("error_code") == "conflict" and not _limite_credencial(resultado)[0]:
                _guardar_plazo(conflicto, 0)
                consulta = True
                resultado = _resolver_conflicto(presupuesto.llamar(consumidor.estado_remoto, cuerpo, cfg))

    if resultado is None:
        _aplazar(item, 0)
        return False, "presupuesto", 0

    tipo, espera = _limite_credencial(resultado)
    status = resultado.get("status")
    if tipo:
        ruta = bloqueos[tipo]
        espera = max(espera, _restante(ruta, presupuesto.reloj))
        _guardar_plazo(ruta, presupuesto.reloj.time() + espera)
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
        if status in ("pendiente", "transitorio", "configuracion"):
            espera = _plazo(resultado.get("plazo"), outbox.BACKOFF_S)
        if status == "transitorio" and consulta:
            _guardar_plazo(bloqueos["total"], presupuesto.reloj.time() + espera)
            _aplazar(item, espera)
            return False, "conciliacion_transitoria", espera
        _aplazar(item, espera)
        if status == "configuracion":
            return False, "configuracion", espera
        return False, None, 0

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
    """
    cola = Path(cola).absolute()
    presupuesto = _Presupuesto(reloj, max_segundos, min(max_llamadas, 60))
    informe = {"registros": 0, "llamadas": 0, "motivo": None, "retry_after": 0}
    if max_registros <= 0 or not presupuesto.disponible() or not cola.is_dir():
        return informe
    estado = cola / ".delivery"
    estado.mkdir(mode=0o700, exist_ok=True)
    huella = _hash(cfg["huella_credencial"])
    bloqueos = {tipo: estado / f"{huella}.{tipo}" for tipo in ("total", "escritura")}
    cortesia = _plazo(cortesia_incierto_s, 60, minimo=0, maximo=outbox.BACKOFF_MAX_S)

    try:
        with _IO.locked(estado, math.inf, initialize=True, wait=0):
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
                        item, consumidor, cfg, presupuesto, estado, bloqueos, cortesia,
                    )
                except Exception:
                    outbox.ceder_paso(item, cortesia_s=cortesia)
                    raise
                informe["retry_after"] = max(informe["retry_after"], espera)
                if motivo:
                    informe["motivo"] = motivo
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
