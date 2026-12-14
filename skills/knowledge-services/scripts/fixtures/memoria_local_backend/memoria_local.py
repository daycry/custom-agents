"""Almacén de prueba local para documentos y episodios."""

from hashlib import sha256
import importlib.util
import json
import sys
import time
from pathlib import Path
from types import SimpleNamespace


_BACKENDS = Path(__file__).resolve().parents[3] / "backends"
_SHARED = _BACKENDS.parents[2] / "agent-kits" / "shared"
_DOCUMENTOS = "documentos.json"
_MANIFIESTO = ".documentos-objetivo.json"
_EPISODIOS = "episodios.json"
_MAX_JSON = 16 * 1024 * 1024
_REMEDIO = "vuelve a sincronizar la publicación local"


def _cargar(ruta):
    nombre = f"_memoria_local_{ruta.stem}"
    if nombre not in sys.modules:
        spec = importlib.util.spec_from_file_location(nombre, ruta)
        modulo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modulo)
        sys.modules[nombre] = modulo
    return sys.modules[nombre]


def _exigir(condicion, causa):
    if not condicion:
        raise ValueError(f"Estado de memoria local inválido: {causa}")


_IO = _cargar(_SHARED / "local-state.py").StateIO(
    _cargar(_SHARED / "local-read.py"), _exigir, lambda _: None, maximum=_MAX_JSON,
)


def _directorio(cfg, raiz):
    valor = cfg.get("directorio")
    if not isinstance(valor, str) or not valor.strip() or "\0" in valor:
        raise ValueError("config.directorio debe ser una ruta no vacía")
    destino = (Path(raiz) / valor).resolve()
    if destino.exists() and not destino.is_dir():
        raise ValueError("config.directorio debe apuntar a un directorio")
    return destino


def _destino(cfg):
    return _directorio(cfg, cfg.get("_root", "."))


def campos_config():
    return [
        {"nombre": "directorio", "tipo": "string", "requerido": True,
         "ayuda": "Directorio de almacenamiento. Las rutas relativas parten del proyecto."},
        {"nombre": "journal", "tipo": "boolean", "predeterminado": True,
         "ayuda": "Capturar las entradas de sesión."},
        {"nombre": "hitos", "tipo": "boolean", "predeterminado": True,
         "ayuda": "Capturar los hitos del roadmap."},
    ]


def validar_config(cfg, raiz):
    errores = []
    try:
        _directorio(cfg, raiz)
    except (OSError, RuntimeError, ValueError):
        errores.append("config.directorio debe ser una ruta de directorio válida")
    errores.extend(f"config.{campo} debe ser booleano"
                   for campo in ("journal", "hitos") if type(cfg.get(campo, True)) is not bool)
    return errores


def health(cfg):
    try:
        disponible = _destino(cfg).is_dir()
    except (OSError, RuntimeError, ValueError):
        disponible = False
    captura = cfg.get("journal", True) is True or cfg.get("hitos", True) is True
    estado = "sano" if disponible else "degradado"
    detalle = "Directorio de memoria local disponible" if disponible else "Directorio de memoria local no disponible"
    return {"estado": estado, "detalle": detalle, "capacidades": [
        {"nombre": "publicación", "estado": estado, "detalle": detalle,
         "remedio": None if disponible else "crea el directorio de memoria local"},
        {"nombre": "captura", "estado": estado if captura else "off",
         "detalle": detalle if captura else "Captura deshabilitada",
         "remedio": None if captura and disponible else "habilita la escritura de episodios en el directorio local"},
    ]}


def _leer(ruta, vacio):
    try:
        bruto, _ = _IO.read(ruta, _MAX_JSON)
    except FileNotFoundError:
        return vacio
    datos = json.loads(bruto)
    _exigir(isinstance(datos, type(vacio)), ruta.name)
    return datos


def _json(datos):
    return json.dumps(datos, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _guardar(ruta, datos):
    try:
        anterior = _IO.file(ruta)
    except FileNotFoundError:
        anterior = None
    _IO.write(ruta, _json(datos).encode("utf-8"), float("inf"), expected=anterior)


def _documento(entrada):
    cuerpo = entrada.get("cuerpo", "")
    if entrada.get("modo") == "resumen":
        cuerpo = entrada.get("resumen") or cuerpo.split("\n\n", 1)[0].strip()
    return {"version": entrada["version"], "contenido": cuerpo, "revocado": False}


def _operacion(identidad, documento):
    return {"id": identidad, "documento": documento}


def plan(entries, cfg):
    destino = _destino(cfg)
    objetivo = _leer(destino / _MANIFIESTO, {})
    publicados = _leer(destino / _DOCUMENTOS, {})
    previstos = {entry["id"]: _documento(entry) for entry in entries}
    for identidad in objetivo.keys() - previstos.keys():
        previstos[identidad] = {"revocado": True}
    return [_operacion(identidad, documento) for identidad, documento in sorted(previstos.items())
            if documento != publicados.get(identidad) or documento != objetivo.get(identidad, {}).get("documento")]


def estado_remoto(registro, cfg, *, instantanea=None):
    if instantanea is None:
        destino = _destino(cfg)
        instantanea = _leer(destino / _MANIFIESTO, {}), _leer(destino / _DOCUMENTOS, {})
    objetivo, publicados = instantanea
    identidad = registro["grupo"]
    if registro != objetivo.get(identidad):
        return {"status": "terminal"}
    if publicados.get(identidad) == registro["documento"]:
        return {"status": "completo", "recibo": {"id": identidad}}
    return {"status": "ausente"}


def enviar(registro, cfg):
    # El drenaje del fixture mantiene el cerrojo del directorio durante la conciliación y el envío.
    estado = estado_remoto(registro, cfg)
    if estado["status"] != "ausente":
        return estado
    ruta = _destino(cfg) / _DOCUMENTOS
    documentos = _leer(ruta, {})
    identidad = registro["grupo"]
    documentos[identidad] = registro["documento"]
    _guardar(ruta, documentos)
    return {"status": "completo", "recibo": {"id": identidad}}


def apply(ops, cfg):
    destino = _destino(cfg)
    destino.mkdir(parents=True, exist_ok=True)
    entrega = _cargar(_BACKENDS / "_delivery.py")
    cola = destino / ".entrega"
    with _IO.locked(destino, float("inf"), initialize=True, wait=1):
        ruta = destino / _MANIFIESTO
        objetivo = _leer(ruta, {})
        documentos = _leer(destino / _DOCUMENTOS, {})
        for op in ops:
            identidad, documento = op["id"], op["documento"]
            vigente = objetivo.get(identidad, {})
            if vigente.get("documento") == documento == documentos.get(identidad):
                continue
            objetivo[identidad] = {"grupo": identidad, "orden": vigente.get("orden", 0) + 1,
                                   "operacion": "revocar" if documento["revocado"] else "publicar",
                                   "documento": documento}
        pendientes = [registro for identidad, registro in objetivo.items()
                      if registro["documento"] != documentos.get(identidad)]
        if ops or not ruta.is_file():
            _guardar(ruta, objetivo)
        if pendientes:
            entrega.encolar_lote(cola, [(_json([r["grupo"], r["orden"]]), r) for r in pendientes])
        if cola.is_dir():
            consumidor = SimpleNamespace(estado_remoto=estado_remoto, enviar=enviar)
            config = dict(cfg, huella_credencial="memoria-local")
            plazo = time.monotonic() + 10
            while time.monotonic() < plazo:
                # El reemplazo local es síncrono: se puede conciliar de inmediato tras un corte.
                informe = entrega.drenar(cola, consumidor, config, time, 30,
                                         plazo - time.monotonic(), cortesia_incierto_s=0)
                publicados = _leer(destino / _DOCUMENTOS, {})
                if all(publicados.get(r["grupo"]) == r["documento"] for r in pendientes):
                    break
                if not informe["registros"] or informe["retry_after"]:
                    raise OSError("Quedan documentos pendientes de entrega local")
            else:
                raise OSError("Venció el plazo de la entrega local")
    return {"ok": True, "aplicados": list(ops)}


def verify(cfg):
    try:
        destino = _destino(cfg)
        ruta = destino / _MANIFIESTO
        objetivo = _leer(ruta, {})
        if not ruta.is_file():
            return {"ok": False, "estado": "incompleto", "desfase": [], "aviso": _REMEDIO}
        publicados = _leer(destino / _DOCUMENTOS, {})
        desfase = sorted((publicados.keys() - objetivo.keys()) | {
            identidad for identidad, registro in objetivo.items()
            if estado_remoto(registro, cfg, instantanea=(objetivo, publicados))["status"] != "completo"
        })
    except (OSError, RuntimeError, ValueError):
        return {"ok": False, "estado": "incompleto", "desfase": [], "aviso": _REMEDIO}
    return {"ok": not desfase, "estado": "desfase" if desfase else "ok",
            "desfase": desfase, "aviso": _REMEDIO if desfase else None}


def rebuild(entries, cfg):
    return apply(plan(entries, cfg), cfg)


def revoke(knowledge_id, cfg):
    return apply([_operacion(knowledge_id, {"revocado": True})], cfg)


def capturar(episodios, cfg):
    nuevos = {_json(episodio): episodio for episodio in episodios}
    if not nuevos:
        return {"ok": True, "encolados": [], "fallos": []}
    destino = _destino(cfg)
    destino.mkdir(parents=True, exist_ok=True)
    with _IO.locked(destino, float("inf"), initialize=True, wait=1):
        ruta = destino / _EPISODIOS
        guardados = _leer(ruta, [])
        existentes = {_json(episodio) for episodio in guardados}
        incorporados = [clave for clave in nuevos if clave not in existentes]
        if incorporados:
            _guardar(ruta, guardados + [nuevos[clave] for clave in incorporados])
    return {"ok": True, "encolados": [sha256(clave.encode("utf-8")).hexdigest()
                                      for clave in incorporados], "fallos": []}
