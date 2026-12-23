"""Motor de entrega para los adaptadores de conocimiento."""

from collections import defaultdict, deque
from contextlib import contextmanager
from copy import deepcopy
from hashlib import sha256
from heapq import heapify, heappop, heappush
import importlib.util
from itertools import islice
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import stat
import sys
import time
from typing import NamedTuple
import unicodedata


_SHARED = Path(__file__).resolve().parents[3] / "agent-kits" / "shared"
_MAX_ESPERA = 24 * 3600
_UMBRAL_PENDIENTE_S = 24 * 3600
_TOPE_MARCAS = 256
_PLAZO_ESTADO_S = 0.25
_REMEDIO_401 = "clave caducada, revocada o rotada: crea o rota la clave y actualiza el fichero"
_CAUSA_RE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|[\s\S]")
_CODIGO_RE = re.compile(r"[a-z_]{1,40}")
_CONTROLES_CAUSA = frozenset(("Cc", "Cf", "Zl", "Zp"))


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


class _Sobre(NamedTuple):
    orden: int
    antiguedad: int
    clave: str
    procesando: bool


def _validar_estado(condicion, causa):
    if not condicion:
        if causa == "state_busy":
            raise _DrenajeOcupado
        raise OSError(causa)


_IO = _state.StateIO(_reader, _validar_estado, lambda _: None, maximum=64)


def _hash(clave):
    return sha256(clave.encode("utf-8")).hexdigest()


def contiene(cola, clave):
    """Comprueba una identidad por ruta, sin leer ni listar sobres."""
    return outbox._localizar(str(cola), _hash(clave)) is not None


def encolar(cola, clave, cuerpo):
    """Guarda el primer sobre de cada identidad y conserva su cuerpo."""
    return encolar_lote(cola, [(clave, cuerpo)])[0]


def encolar_lote(cola, registros):
    """Publica sobres inmutables e indexa el lote con un solo commit."""
    raiz = str(cola)
    cola = Path(cola).absolute()
    rutas = []
    with _abrir_indice(cola / ".delivery") as indice, indice:
        # El drenaje solo usa metadatos de productores que terminaron de escribir.
        indice.execute("BEGIN IMMEDIATE")
        for identidad, cuerpo in registros:
            clave = _hash(identidad)
            if indice.execute("SELECT 1 FROM sobres WHERE clave = ?", (clave,)).fetchone():
                if not _sobre_activo(cola, clave):
                    indice.execute("DELETE FROM sobres WHERE clave = ?", (clave,))
            ruta = outbox.escribir(raiz, clave, cuerpo)
            rutas.append(ruta)
            ruta_sobre = Path(ruta)
            if ruta_sobre.parent.name not in ("outbox", "processing"):
                continue
            try:
                grupo, orden = _datos_sobre(ruta_sobre)
            except FileNotFoundError:
                continue  # El sobre pudo cambiar de carpeta en otro proceso.
            indice.execute("INSERT INTO sobres (clave, grupo, orden) VALUES (?, ?, ?) "
                           "ON CONFLICT(clave) DO UPDATE SET grupo = excluded.grupo, orden = excluded.orden",
                           (clave, grupo, str(orden)))
    return rutas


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

    def llamar(self, metodo, *args):
        if not self.disponible():
            return None
        self.llamadas += 1
        resultado = metodo(*deepcopy(args), self.cfg)
        if resultado is None:
            return None
        if resultado.get("http_status") == 401:
            resultado = dict(resultado, status="credencial_rechazada")
        status = resultado.get("status")
        # La ausencia puede ser ambigua. El acceso dura lo que este drenaje.
        if status in ("credencial_rechazada", "configuracion"):
            self.acceso = False
        elif self.pareja[1] is not None and (status == "completo" or (args and status in ("pendiente", "terminal"))):
            self.acceso = True
        return resultado


def _entradas(carpeta):
    try:
        with os.scandir(carpeta) as entradas:
            yield from entradas
    except FileNotFoundError:
        return


def _ruta_estado_privada(ruta):
    ruta.mkdir(mode=0o700, exist_ok=True)
    _IO.dirs(ruta)
    if os.name == "nt":
        _privar_windows(ruta)
    elif stat.S_IMODE(ruta.stat().st_mode) != 0o700:
        ruta.chmod(0o700)


def _privar_windows(ruta):
    import ctypes as c
    from ctypes import wintypes as w

    seguridad = c.WinDLL("advapi32", use_last_error=True)
    kernel = c.WinDLL("kernel32", use_last_error=True)
    convertir = seguridad.ConvertStringSecurityDescriptorToSecurityDescriptorW
    convertir.argtypes = (w.LPCWSTR, w.DWORD, c.POINTER(w.LPVOID), c.POINTER(w.DWORD))
    obtener_dacl = seguridad.GetSecurityDescriptorDacl
    obtener_dacl.argtypes = (w.LPVOID, c.POINTER(w.BOOL), c.POINTER(w.LPVOID), c.POINTER(w.BOOL))
    control = seguridad.GetSecurityDescriptorControl
    control.argtypes = (w.LPVOID, c.POINTER(w.WORD), c.POINTER(w.DWORD))
    consultar = seguridad.GetNamedSecurityInfoW
    consultar.argtypes = (w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.LPVOID, c.POINTER(w.LPVOID),
                          w.LPVOID, c.POINTER(w.LPVOID))
    instalar = seguridad.SetNamedSecurityInfoW
    instalar.argtypes = (w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.LPVOID, w.LPVOID, w.LPVOID)
    liberar = kernel.LocalFree
    liberar.argtypes = (w.HLOCAL,)
    liberar.restype = w.HLOCAL

    class CabeceraACL(c.Structure):
        _fields_ = (("revision", w.BYTE), ("reservado", w.BYTE), ("bytes", w.WORD),
                    ("entradas", w.WORD), ("reservado2", w.WORD))

    def contenido_acl(acl):
        return c.string_at(acl, CabeceraACL.from_address(acl.value).bytes)

    tipo_fichero = 1
    info_dacl = 4
    dacl_protegida = 0x1000
    proteger_dacl = 0x80000000
    descriptor, dacl, existente, actual = w.LPVOID(), w.LPVOID(), w.LPVOID(), w.LPVOID()
    # DACL protegida con permisos heredables para propietario, SYSTEM y administradores.
    if not convertir("D:P(A;OICI;FA;;;OW)(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)", 1, c.byref(descriptor), None):
        raise c.WinError(c.get_last_error())
    try:
        if not obtener_dacl(descriptor, c.byref(w.BOOL()), c.byref(dacl), c.byref(w.BOOL())):
            raise c.WinError(c.get_last_error())
        error = consultar(str(ruta), tipo_fichero, info_dacl, None, None, c.byref(actual),
                          None, c.byref(existente))
        if error:
            raise c.WinError(error)
        flags = w.WORD()
        if not control(existente, c.byref(flags), c.byref(w.DWORD())):
            raise c.WinError(c.get_last_error())
        # Reinstalar una DACL heredable propaga las ACE a los hijos.
        if flags.value & dacl_protegida and actual and contenido_acl(actual) == contenido_acl(dacl):
            return
        error = instalar(str(ruta), tipo_fichero, info_dacl | proteger_dacl, None, None, dacl, None)
        if error:
            raise c.WinError(error)
    finally:
        if existente:
            liberar(existente)
        liberar(descriptor)


@contextmanager
def _abrir_indice(estado, *, lectura=False):
    ruta = estado / "entrega.sqlite3"
    try:
        _IO.dirs(estado)
        _IO.file(ruta)
    except FileNotFoundError:
        if lectura:
            raise
        estado.parent.mkdir(parents=True, exist_ok=True)
        _ruta_estado_privada(estado)
    ubicacion = f"{ruta.as_uri()}?mode=ro" if lectura else str(ruta)
    indice = sqlite3.connect(ubicacion, uri=lectura, timeout=0 if lectura else 1)
    try:
        if not lectura:
            indice.execute("CREATE TABLE IF NOT EXISTS sobres (clave TEXT PRIMARY KEY, grupo TEXT, "
                           "orden TEXT, desde REAL)")
            indice.execute("CREATE INDEX IF NOT EXISTS pendientes_por_fecha ON sobres (desde, clave) "
                           "WHERE desde IS NOT NULL")
        yield indice
    finally:
        indice.close()


def _indice_ocupado(error):
    codigo = getattr(error, "sqlite_errorcode", None)
    if codigo is not None:
        return codigo & 0xFF in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED)
    return str(error) == "database is locked"


@contextmanager
def _actualizar_indice(indice):
    """El estado auxiliar no impide completar un sobre si hay un productor activo."""
    indice.execute("PRAGMA busy_timeout = 0")
    try:
        with indice:
            yield
    except sqlite3.OperationalError as error:
        if not _indice_ocupado(error):
            raise
    finally:
        indice.execute("PRAGMA busy_timeout = 1000")


def _limpiar_huerfanas(cola, estado, indice, ahora, fin):
    # Se avanza aunque el plazo solo permita revisar una parte de las filas.
    cursor = estado / ".cursor-huerfanas"
    try:
        marca, _ = _IO.read(cursor, 64)
        clave = marca.decode("ascii")
    except (OSError, ValueError):
        clave = ""
    with _actualizar_indice(indice):
        indice.execute("BEGIN IMMEDIATE")
        filas = indice.execute("SELECT clave FROM sobres WHERE clave > ? ORDER BY clave", (clave,))
        lote = []
        for (candidata,) in filas:
            if ahora() >= fin:
                break
            if not _sobre_activo(cola, candidata):
                lote.append((candidata,))
            clave = candidata
        else:
            clave = ""
        filas.close()
        if lote:
            indice.executemany("DELETE FROM sobres WHERE clave = ?", lote)
    if clave:
        outbox._escribir_atomico(str(cursor), clave, dir_raiz=str(estado))
    else:
        cursor.unlink(missing_ok=True)


def _sobres_encolados(indice, ahora, fin):
    grupos = {}
    try:
        indice.execute("PRAGMA busy_timeout = 0")
        indice.execute("BEGIN IMMEDIATE")
        for clave, grupo, orden in indice.execute("SELECT clave, grupo, orden FROM sobres WHERE orden IS NOT NULL"):
            if ahora() >= fin:
                break
            grupos[clave] = grupo, int(orden)
    except sqlite3.OperationalError:
        pass  # Si hay un productor activo, se mantiene el recorrido conservador.
    finally:
        indice.rollback()
        indice.execute("PRAGMA busy_timeout = 1000")
    return grupos


def _indice_pendientes(ruta):
    # Los metadatos se pueden reconstruir desde los sobres inmutables.
    try:
        _IO.file(ruta)
        with ruta.open(encoding="utf-8") as archivo:
            indice = json.load(archivo)
        return indice if isinstance(indice, dict) else {}
    except (OSError, ValueError):
        return {}


def _datos_sobre(ruta):
    try:
        with ruta.open(encoding="utf-8") as archivo:
            cuerpo = json.load(archivo)
    except ValueError:
        cuerpo = None
    if (isinstance(cuerpo, dict) and isinstance(cuerpo.get("grupo"), str)
            and type(cuerpo.get("orden")) is int and cuerpo["orden"] >= 1):
        return sha256(cuerpo["grupo"].encode("utf-8", errors="surrogatepass")).hexdigest(), cuerpo["orden"]
    return None, 0


def _grupos_pendientes(cola, estado, presupuesto, max_registros, indice):
    # Conserva el trabajo hecho entre drenajes. Mientras queden sobres por
    # leer, solo el orden inicial es el menor posible por grupo (M1).
    ruta_indice = estado / ".indice-pendientes.json"
    anterior = _indice_pendientes(ruta_indice)
    observado = {}
    grupos = defaultdict(list)
    completo = True
    lecturas = int(max(32, min(max_registros * 4, 256)))
    ahora = presupuesto.reloj.monotonic
    inicio = ahora()
    restante = max(0, presupuesto.limite - inicio)
    fin_lecturas = inicio + restante / 2
    fin_recorrido = inicio + restante * 0.75
    _limpiar_huerfanas(cola, estado, indice, ahora, inicio + restante / 8)
    encolados = _sobres_encolados(indice, ahora, fin_lecturas)

    for entrada, sufijo in _entradas_pendientes(cola, presupuesto):
        if ahora() >= fin_recorrido:
            completo = False
            break
        ruta = Path(entrada.path)
        clave = entrada.name[:-len(sufijo)]
        local = f"{ruta.parent.name}/{entrada.name}"
        try:
            info = entrada.stat(follow_symlinks=False)
            if not stat.S_ISREG(info.st_mode) or _reader._redirected(info):
                continue
            firma = [info.st_mtime_ns, info.st_size]
            memoria = anterior.get(local)
            if clave in encolados:
                grupo, orden = encolados[clave]
            elif (isinstance(memoria, list) and len(memoria) == 4 and memoria[:2] == firma
                    and (memoria[2] is None or isinstance(memoria[2], str)) and type(memoria[3]) is int):
                grupo, orden = memoria[2:]
            elif lecturas and ahora() < fin_lecturas:
                lecturas -= 1
                grupo, orden = _datos_sobre(ruta)
            else:
                completo = False
                continue
        except FileNotFoundError:
            continue
        if clave not in encolados:
            observado[local] = [*firma, grupo, orden]
        recuperable = ruta.parent.name == "processing" and sufijo == ".json"
        grupos[grupo].append(_Sobre(orden, info.st_mtime_ns, clave, recuperable))
    completo = completo and presupuesto.disponible()
    if (anterior or not completo) and observado != anterior:
        outbox._escribir_atomico(str(ruta_indice), json.dumps(observado, separators=(",", ":")),
                                 dir_raiz=str(estado))
    return {grupo: deque(sorted(candidatos)) for grupo, sobres in grupos.items()
            if (candidatos := [sobre for sobre in sobres if completo or sobre.orden <= 1])}


def _entradas_pendientes(cola, presupuesto):
    for carpeta in ("processing", "outbox"):
        for entrada in _entradas(cola / carpeta):
            if not presupuesto.disponible():
                return
            nombre = entrada.name
            if nombre.startswith(".tmp-") or nombre.endswith((".manifest.json", ".causa.json")):
                continue
            if nombre.endswith(".json"):
                yield entrada, ".json"
            elif carpeta == "processing" and nombre.endswith(".json.claiming"):
                yield entrada, ".json.claiming"


def _plazo(valor, defecto, minimo=1, maximo=_MAX_ESPERA):
    if type(valor) not in (int, float) or (isinstance(valor, float) and not math.isfinite(valor)):
        valor = defecto
    return max(minimo, min(maximo, valor))


def _aplazar(item, segundos):
    if not outbox.ceder_paso(item, cortesia_s=min(segundos, outbox.BACKOFF_MAX_S)):
        raise OSError("No se pudo aplazar el registro reclamado")


def _guardar_numero(ruta, valor):
    outbox._escribir_atomico(str(ruta), str(valor), dir_raiz=str(ruta.parent))


def _sobre_activo(cola, clave):
    sobre = f"{clave}.json"
    return any((cola / carpeta / nombre).is_file() for carpeta, nombre in (
        ("outbox", sobre), ("processing", sobre), ("processing", f"{sobre}.claiming"),
    ))


def _pendiente_indexado(cola, reloj, fin, antes_de):
    try:
        with _abrir_indice(cola / ".delivery", lectura=True) as indice:
            filas = indice.execute("SELECT clave, desde FROM sobres WHERE desde < ? "
                                  "ORDER BY desde, clave LIMIT ?", (antes_de, _TOPE_MARCAS + 1))
            for i, (clave, desde) in enumerate(filas):
                if i >= _TOPE_MARCAS or reloj.monotonic() >= fin:
                    return None, True
                if _sobre_activo(cola, clave):
                    return desde, False
    except FileNotFoundError:
        pass
    except sqlite3.Error:
        return None, True
    return None, False


def _leer_marca(ruta):
    datos, _ = _IO.read(ruta, 64)
    desde = float(datos)
    if not math.isfinite(desde):
        raise ValueError
    return desde


def _estado_anterior(cola, reloj, fin, mayor, ahora, tope):
    if reloj.monotonic() >= fin:
        return mayor, 0, True
    ilegibles = 0
    parcial = False
    for i, entrada in enumerate(_entradas(cola / ".delivery")):
        if i >= tope or reloj.monotonic() >= fin:
            parcial = True
            break
        if not entrada.name.endswith(".pendiente"):
            continue
        ruta = Path(entrada.path)
        if not _sobre_activo(cola, ruta.stem):
            continue
        if reloj.monotonic() >= fin:
            parcial = True
            break
        try:
            desde = _leer_marca(ruta)
        except FileNotFoundError:
            continue  # Otro drenaje pudo completar el registro durante la lectura.
        except (OSError, ValueError):
            ilegibles += 1
            continue
        mayor = max(mayor, ahora - desde)
    return mayor, ilegibles, parcial


def estado(cola, reloj=time, *, umbral_pendiente_s=_UMBRAL_PENDIENTE_S, deadline_at=math.inf):
    """Consulta la mayor antiguedad y acota la lectura del formato anterior."""
    cola = Path(cola).absolute()
    ahora = reloj.time()
    fin = min(deadline_at, reloj.monotonic() + _PLAZO_ESTADO_S)
    if reloj.monotonic() >= fin:
        return {"pendiente_mas_antiguo_s": None, "marcas_ilegibles": 0, "rechazadas": 0, "codigo": None, "parcial": True}
    desde, incompleto = _pendiente_indexado(cola, reloj, fin, ahora - umbral_pendiente_s)
    mayor = umbral_pendiente_s if desde is None else ahora - desde
    # Una alerta confirmada solo necesita comprobar si quedan marcas antiguas cerca.
    tope = _TOPE_MARCAS if desde is None else 4
    mayor, ilegibles, parcial = _estado_anterior(cola, reloj, fin, mayor, ahora, tope)
    rechazadas, codigo, sin_mirar = _rechazos(cola, reloj, fin)
    return {"pendiente_mas_antiguo_s": mayor if mayor > umbral_pendiente_s else None, "marcas_ilegibles": ilegibles,
            "rechazadas": rechazadas, "codigo": codigo, "parcial": incompleto or parcial or sin_mirar}


def _leer_rechazo(ruta):
    """(veces seguidas, codigo de la causa) de un registro que el destino no acepta con la configuracion actual.

    El fichero esta dentro del proyecto: lo que no tenga forma de codigo no se devuelve."""
    try:
        datos = json.loads(_IO.read(ruta, 4096)[0])
        return max(0, int(datos["veces"])), _codigo(datos.get("codigo"))
    except (OSError, ValueError, TypeError, KeyError, OverflowError, AttributeError, RecursionError):
        return 0, ""


def _codigo(valor):
    return valor if isinstance(valor, str) and _CODIGO_RE.fullmatch(valor) else ""


def _anotar_rechazo(ruta, codigo):
    veces = _leer_rechazo(ruta)[0] + 1
    outbox._escribir_atomico(str(ruta), json.dumps({"veces": veces, "codigo": codigo}),
                             dir_raiz=str(ruta.parent))
    return veces


def _rechazos(cola, reloj, fin):
    """(registros en cola que no se aceptan, codigo de la causa de uno de ellos, si falta mirar alguno)."""
    total, codigo = 0, ""
    for i, entrada in enumerate(_entradas(cola / ".delivery")):
        if i >= _TOPE_MARCAS or reloj.monotonic() >= fin:
            return total, codigo, True
        if entrada.name.endswith(".rechazo") and _sobre_activo(cola, Path(entrada.path).stem):
            total += 1
            codigo = codigo or _leer_rechazo(Path(entrada.path))[1]
    return total, codigo, False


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


def _causa_segura(causa):
    partes = (m[0] for m in _CAUSA_RE.finditer(str(causa)))
    return "".join(" " if len(parte) > 1 or unicodedata.category(parte) in _CONTROLES_CAUSA else parte
                   for parte in islice(partes, 400))


def _conciliar(consumidor, cuerpo, presupuesto):
    sonda = getattr(consumidor, "probar_acceso", None)
    if callable(sonda) and presupuesto.pareja[1] is not None and not presupuesto.acceso:
        resultado = presupuesto.llamar(sonda)
        if resultado is None or resultado.get("status") == "credencial_rechazada" or _limite_credencial(resultado)[0]:
            return resultado
        if resultado.get("status") != "completo":
            # Un fallo de la sonda no dice nada del registro concreto.
            if resultado.get("status") in ("credencial_rechazada", "configuracion", "transitorio"):
                return resultado
            return {"status": "configuracion", "plazo": resultado.get("plazo"), "causa": resultado.get("causa"),
                    "codigo": resultado.get("codigo")}
    return presupuesto.llamar(consumidor.estado_remoto, cuerpo)


def _leer_cursor(ruta):
    try:
        datos, _ = _IO.read(ruta, 512)
        fecha, clave = json.loads(datos)
        if type(fecha) is int and isinstance(clave, str):
            return fecha, clave
    except (OSError, ValueError, TypeError):
        pass
    return -math.inf, ""


def _prioridad(sobre, cursor, posicion, grupo):
    orden = (sobre.antiguedad, sobre.clave)
    return orden <= cursor, orden, posicion, grupo


def _entregar(item, consumidor, presupuesto, estado, bloqueos, cortesia, indice, solo_conciliar, informe):
    cuerpo = item["payload"]
    if (not isinstance(cuerpo, dict) or not isinstance(cuerpo.get("grupo"), str)
            or type(cuerpo.get("orden")) is not int or cuerpo["orden"] < 1
            or not isinstance(cuerpo.get("operacion"), str)):
        resultado = {"status": "permanente", "causa": "Registro de entrega mal formado"}
    else:
        resultado = _conciliar(consumidor, cuerpo, presupuesto)

    conflicto = estado / f"{item['clave']}.conflict"
    pendiente = estado / f"{item['clave']}.pendiente"
    rechazo = estado / f"{item['clave']}.rechazo"
    consulta = True
    if _ausencia(resultado):
        pendiente.unlink(missing_ok=True)
        with _actualizar_indice(indice):
            indice.execute("UPDATE sobres SET desde = NULL WHERE clave = ? AND desde IS NOT NULL", (item["clave"],))
        if conflicto.exists():
            resultado = _resolver_conflicto(resultado)
        else:
            espera = _restante(bloqueos["escritura"], presupuesto.reloj)
            if espera or solo_conciliar:
                rechazo.unlink(missing_ok=True)   # ya no lo frena que el destino no lo acepte
                _aplazar(item, 0)
                return False, None, espera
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
        rechazo.unlink(missing_ok=True)
        _guardar_numero(bloqueos[status], 2)
        _aplazar(item, 0)
        return False, status, 0
    if status == "configuracion":
        espera = _plazo(resultado.get("plazo"), outbox.BACKOFF_S)
        causa = _causa_segura(resultado.get("causa") or "")
        if causa:
            informe["detalle"] = causa
            veces = _anotar_rechazo(rechazo, _codigo(resultado.get("codigo")) or "configuracion")
            if resultado.get("solo_registro"):
                # El destino funciona y solo rechaza este registro: la espera crece y los otros siguen.
                _aplazar(item, espera * veces)
                return False, None, 0
        _aplazar(item, espera)
        return False, status, espera
    rechazo.unlink(missing_ok=True)

    tipo, espera = _limite_credencial(resultado)
    if tipo:
        ruta = bloqueos[tipo]
        espera = max(espera, _restante(ruta, presupuesto.reloj))
        _guardar_numero(ruta, presupuesto.reloj.time() + espera)
        _aplazar(item, 0)
        return False, "limite_credencial" if tipo == "total" else None, espera
    if status in ("completo", "terminal"):
        manifiesto = {campo: resultado[campo] for campo in ("status", "recibo", "error_code") if campo in resultado}
        outbox.completar(item, manifiesto)
        if resultado.get("sin_enviar"):
            motivo, cerrados = _causa_segura(resultado["sin_enviar"]), informe.setdefault("cerrados_sin_enviar", {})
            cerrados[motivo] = cerrados.get(motivo, 0) + 1
    elif status == "permanente":
        intentos = outbox._leer_sidecar(item["path"] + outbox.INTENTOS_SUFFIX)["intentos"]
        causa = _causa_segura(resultado.get("causa", "Fallo permanente de entrega"))
        outbox.dead_letter(item, causa, intentos=intentos)
    else:
        espera = cortesia
        if status in ("pendiente", "transitorio"):
            espera = _plazo(resultado.get("plazo"), outbox.BACKOFF_S)
        if status == "pendiente":
            desde = presupuesto.reloj.time()
            if pendiente.exists():
                try:
                    desde = _leer_marca(pendiente)
                except (OSError, ValueError):
                    pass
            guardada = False
            with _actualizar_indice(indice):
                indice.execute("INSERT INTO sobres (clave, desde) VALUES (?, ?) "
                               "ON CONFLICT(clave) DO UPDATE SET desde = "
                               "MIN(COALESCE(desde, excluded.desde), excluded.desde)", (item["clave"], desde))
                indice.commit()
                guardada = True
            if guardada:
                pendiente.unlink(missing_ok=True)
            elif not pendiente.exists():
                _guardar_numero(pendiente, desde)
        if status == "transitorio" and consulta:
            _guardar_numero(bloqueos["total"], presupuesto.reloj.time() + espera)
            _aplazar(item, espera)
            return False, "conciliacion_transitoria", espera
        _aplazar(item, espera)
        return False, None, 0

    pendiente.unlink(missing_ok=True)
    conflicto.unlink(missing_ok=True)
    with _actualizar_indice(indice):
        indice.execute("DELETE FROM sobres WHERE clave = ?", (item["clave"],))
    return True, None, 0


def drenar(cola, consumidor, cfg, reloj, max_registros, max_segundos, *,
           max_llamadas=60, cortesia_incierto_s=60, solo_conciliar=False):
    """Concilia con la credencial de escritura y aplica hasta los topes indicados.

    Antes de cada llamada se compara el reloj con el plazo. El consumidor
    aplica su propio timeout de E/S. Tras una entrega incierta se cede el
    registro hasta otro drenaje. La espera de 60 s da tiempo al destino para
    confirmar. Volver a enviar el mismo cuerpo debe ser idempotente aunque
    el primer intento siga en curso.

    El orden de entrega empieza en 1. El consumidor recibe
    acceso_probado(huella, project_id) en su cfg. Un
    rechazo de credencial persiste en la cola y cede el sobre para que una
    credencial nueva pueda conciliarlo enseguida.
    probar_acceso(cfg) es opcional: devuelve completo para confirmar el
    acceso al proyecto y consume una llamada del presupuesto.
    Un registro que el consumidor da por terminado sin enviarlo (`sin_enviar`, con el motivo) se cuenta en
    `cerrados_sin_enviar` del informe.
    Con solo_conciliar se actualiza el estado remoto sin enviar registros ausentes.
    """
    cola = Path(cola).absolute()
    informe = {"registros": 0, "llamadas": 0, "motivo": None, "retry_after": 0}
    if min(max_registros, max_segundos, max_llamadas) <= 0 or not cola.is_dir():
        return informe
    presupuesto = _Drenaje(cfg, reloj, max_segundos, min(max_llamadas, 60))
    estado = cola / ".delivery"
    _ruta_estado_privada(estado)
    huella = _hash(cfg["huella_credencial"])
    bloqueos = {tipo: estado / f"{huella}.{tipo}" for tipo in ("total", "escritura")}
    rechazo = estado / f"{huella}.rechazada"
    bloqueos["credencial_rechazada"] = rechazo
    cortesia = _plazo(cortesia_incierto_s, 60, minimo=0, maximo=outbox.BACKOFF_MAX_S)

    try:
        with _IO.locked(estado, math.inf, initialize=True, wait=0), _abrir_indice(estado) as indice:
            valor = cfg["huella_credencial"]
            if re.fullmatch(r"[0-9a-fA-F]{64}", valor):
                anterior = estado / f"{valor.lower()}.rechazada"
                if anterior != rechazo and anterior.is_file():
                    datos, _ = _IO.read(anterior, 64)
                    if datos == b"1":
                        _guardar_numero(rechazo, 2)
                        anterior.unlink(missing_ok=True)
            if rechazo.exists():
                return dict(informe, motivo="credencial_rechazada", remedio=_REMEDIO_401)
            espera = _restante(bloqueos["total"], reloj)
            if espera:
                return dict(informe, motivo="limite_credencial", retry_after=espera)
            grupos = _grupos_pendientes(cola, estado, presupuesto, max_registros, indice)
            ruta_cursor = estado / ".cursor-pendientes.json"
            cursor = _leer_cursor(ruta_cursor)
            candidatos = [_prioridad(sobres[0], cursor, i, grupo)
                          for i, (grupo, sobres) in enumerate(grupos.items())]
            heapify(candidatos)
            tope_reclamos = max(32, min(max_registros, 256), presupuesto.max_llamadas)
            intentados = 0
            ultimo = cursor
            while candidatos and presupuesto.disponible() and informe["registros"] < max_registros:
                if intentados >= tope_reclamos:
                    break
                _, ultimo, i, grupo = heappop(candidatos)
                clave = grupos[grupo][0].clave
                intentados += 1
                if grupos[grupo][0].procesando:
                    ruta = cola / "processing" / f"{clave}.json"
                    if not outbox.ceder_paso(ruta, cortesia_s=cortesia) and ruta.exists():
                        raise OSError("No se pudo recuperar el registro reclamado")
                    continue
                item = outbox.reclamar(str(cola), clave=clave, processing_ttl_s=math.inf)
                if item is None:
                    continue
                informe["registros"] += 1
                try:
                    terminado, motivo, espera = _entregar(
                        item, consumidor, presupuesto, estado, bloqueos, cortesia, indice, solo_conciliar,
                        informe,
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
                        heappush(candidatos, _prioridad(grupos[grupo][0], cursor, i, grupo))
            if not informe["registros"] and intentados and (candidatos or intentados >= tope_reclamos):
                # Los sobres ocupados o en backoff no deben monopolizar cada vuelta.
                outbox._escribir_atomico(str(ruta_cursor), json.dumps(ultimo), dir_raiz=str(estado))
            elif not candidatos:
                ruta_cursor.unlink(missing_ok=True)
    except _DrenajeOcupado:
        informe["motivo"] = "drenaje_ocupado"
    informe["llamadas"] = presupuesto.llamadas
    return informe
