#!/usr/bin/env python3
"""
capabilities.py — registro de CAPACIDADES OPCIONALES del plugin (ADR-018 punto 7, CA-14,
`knowledge-services` T-13). Sin dependencias externas.

Cada capacidad opcional (hoy: el Knowledge Gate; `training` solo avisa de su retirada) declara un dict
con el contrato:
  {id, config_path, enabled, health, doctor, setup_step}

`enabled`, `health` y `doctor` pueden ser un VALOR ESTATICO o un CALLABLE `f(root) -> valor`;
`enumerar()` los evalua sin que quien llama (`/doctor`, `/setup`) necesite saber cual es cual.
Una capacidad cuyo `enabled`/`health`/`doctor` lanza una excepcion degrada a
`{"estado": "error", "detalle": "..."}` SIN tumbar la evaluacion de las demas (fail soft, nunca
bloquea el ciclo — regla "Degradacion, no bloqueo" de CLAUDE.md).

Anadir una capacidad nueva es UNA llamada a `registrar()`; ni `/setup` ni `/doctor` necesitan
codigo especifico por capacidad (CA-14) — solo recorren `enumerar()`.

Uso:
  capabilities.py [--root <ruta>]   # lista las capacidades registradas y su estado; exit 0
"""
import argparse
import json
import importlib.util
import os
import sys
import time

# Consola no UTF-8 (Windows cp1252) o tuberías: reconfigurar ANTES de leer/imprimir (GOT-005).
for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001 — sin reconfigure, ya leído o None (capsys, pythonw)

HERE = os.path.dirname(os.path.abspath(__file__))
TAXONOMY_CONFIG_PATH = os.path.join(".claude", "knowledge-services", "taxonomy.json")


def _cargar_por_ruta(nombre, ruta):
    """Carga un script por RUTA sin dejar bytecode (#159): `/doctor` y `/setup` solo leen, y ninguna
    carga de una capacidad deja un `__pycache__` en el plugin. Restaura el flag al salir."""
    previo = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location(nombre, ruta)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    finally:
        sys.dont_write_bytecode = previo


def _cargar_knowledge_schema():
    """Carga knowledge-schema.py (T-01) desde el mismo directorio. Ver la misma nota de
    knowledge-index.py: ambos ficheros viajan siempre juntos en agent-kits/shared/."""
    return _cargar_por_ruta("knowledge_schema", os.path.join(HERE, "knowledge-schema.py"))


def _resolver(valor, root):
    """Evalua un campo del contrato: si es callable, lo invoca con `root` y captura cualquier
    excepcion como error; si no, lo devuelve tal cual."""
    if not callable(valor):
        return valor, None
    try:
        return valor(root), None
    except Exception as e:  # noqa: BLE001 — una capacidad rota no puede tumbar las demas
        return None, f"{type(e).__name__}: {e}"


def evaluar_capacidad(cap, root):
    """Evalua una capacidad registrada sobre `root`. Nunca lanza: cualquier fallo en
    enabled/health/doctor se refleja como `{"estado": "error", "detalle": ...}` en ese campo.

    Gap 32 (revision intento 2): esta es la API PUBLICA (documentada, usable fuera de
    `enumerar()`); antes solo `enumerar()` vaciaba `_CACHE_TAXONOMIA`, asi que dos llamadas
    DIRECTAS a `evaluar_capacidad()` entre las que se edita `taxonomy.json` servian la taxonomia
    obsoleta a la segunda. Se vacia la cache al entrar y al salir de esta funcion tambien (mismo
    ciclo de vida que `enumerar()`: nunca sobrevive mas alla de UNA evaluacion), conservando la
    memoizacion intra-llamada entre `enabled`/`health`/`doctor` de la MISMA capacidad."""
    _CACHE_TAXONOMIA.clear()
    try:
        return _evaluar_capacidad_sin_limpiar_cache(cap, root)
    finally:
        _CACHE_TAXONOMIA.clear()


def _evaluar_capacidad_sin_limpiar_cache(cap, root):
    """Cuerpo real de `evaluar_capacidad`, sin gestionar el ciclo de vida de la cache: lo usa
    `enumerar()` para memoizar entre TODAS las capacidades de una pasada, y `evaluar_capacidad()`
    para memoizar solo entre los campos de una capacidad (gap 32)."""
    salida = {"id": cap["id"], "config_path": cap.get("config_path"), "setup_step": cap.get("setup_step")}

    enabled, err = _resolver(cap.get("enabled", False), root)
    if err:
        salida["enabled"] = False
        salida["health"] = {"estado": "error", "detalle": err}
        salida["doctor"] = f"{cap['id']}: error evaluando `enabled` ({err})"
        return salida
    salida["enabled"] = bool(enabled)

    health, err = _resolver(cap.get("health"), root)
    if err:
        salida["health"] = {"estado": "error", "detalle": err}
    elif health is None:
        salida["health"] = {"estado": "desconocido"}
    else:
        salida["health"] = health

    doctor, err = _resolver(cap.get("doctor"), root)
    salida["doctor"] = f"error: {err}" if err else doctor

    return salida


def registrar(cap, registro=None):
    """Anade (o sobrescribe, por `id`) una capacidad en `registro` (por defecto, el registro
    global `REGISTRO`). Devuelve `cap`. Cada capacidad declara el contrato de seis claves; una
    pieza (o un backend que un proyecto enchufe, ver `skills/knowledge-services/references/add-backend.md`)
    la registra sin tocar el resto de este fichero.

    Gap 16 (revision intento 1): `cap` sin un `id` no vacio levanta un `ValueError` explicito
    aqui, en vez de un `KeyError`/comparacion silenciosa mas abajo en el bucle — un registro mal
    formado se detecta al registrar, no a mitad de un `enumerar()` ajeno."""
    if not isinstance(cap, dict) or not cap.get("id"):
        raise ValueError(f"capacidad invalida: falta `id` no vacio en {cap!r}")
    destino = REGISTRO if registro is None else registro
    for i, existente in enumerate(destino):
        if existente["id"] == cap["id"]:
            destino[i] = cap
            return cap
    destino.append(cap)
    return cap


# Cache de taxonomia por `enumerar()` (gap 22): evita releer/revalidar `taxonomy.json` una vez
# por capacidad (knowledge-gate la lee en health/doctor). Se llena bajo demanda por `root` y se vacia al empezar y al terminar
# cada `enumerar()` (nunca sobrevive entre llamadas: una taxonomia editada entre dos `enumerar()`
# debe verse en la siguiente).
_CACHE_TAXONOMIA = {}


def _estado_taxonomia(root):
    """(ks, config, origen, ruta, errores) para `root`, memoizado dentro de la `_CACHE_TAXONOMIA`
    activa (solo mientras dura un `enumerar()`; ver `enumerar()` para el ciclo de vida)."""
    clave = os.path.abspath(root or ".")
    if clave not in _CACHE_TAXONOMIA:
        ks = _cargar_knowledge_schema()
        config, origen, ruta, errores = ks.cargar_taxonomia(root)
        _CACHE_TAXONOMIA[clave] = (ks, config, origen, ruta, errores)
    return _CACHE_TAXONOMIA[clave]


_PLAZO = {}


def plazo_restante(defecto):
    """#164: el tope de tiempo que una capacidad puede gastar AHORA: el MENOR entre su `defecto` y lo
    que queda del `plazo_s` de la `enumerar()` en curso (sin `plazo_s`, `defecto` tal cual; nunca < 0)."""
    hasta = _PLAZO.get("hasta")
    if hasta is None:
        return defecto
    return max(0.0, min(defecto, hasta - time.monotonic()))


def enumerar(root=None, registro=None, plazo_s=None):
    """Lista de capacidades evaluadas sobre `root` (por defecto, cwd). Recorre `registro` (por
    defecto, el registro global `REGISTRO`) sin que el orden de fallos de una capacidad afecte
    a las demas. Memoiza la lectura de `taxonomy.json` durante esta llamada (gap 22): la cache se
    vacia al entrar y al salir, asi que nunca se sirve una taxonomia obsoleta a otra llamada.
    `plazo_s` (#164, opcional): el presupuesto que le queda a quien llama (`/doctor`); una capacidad
    que tarda al evaluarse lo consulta con `plazo_restante()` y nunca se pasa de el."""
    root = root or "."
    destino = REGISTRO if registro is None else registro
    _CACHE_TAXONOMIA.clear()
    _PLAZO["hasta"] = None if plazo_s is None else time.monotonic() + max(0.0, plazo_s)
    try:
        # `_evaluar_capacidad_sin_limpiar_cache`, no `evaluar_capacidad`: esta ultima vacia la
        # cache al entrar/salir (gap 32) y aqui se quiere compartirla entre TODAS las capacidades
        # de la pasada, no solo dentro de cada una.
        return [_evaluar_capacidad_sin_limpiar_cache(cap, root) for cap in destino]
    finally:
        _CACHE_TAXONOMIA.clear()
        _PLAZO.pop("hasta", None)


# ---------------------------------------------------------------- capacidades del registro base

def _knowledge_gate_enabled(root):
    # El Knowledge Gate (validacion de taxonomy.json + indice) funciona SIEMPRE, con o sin
    # configuracion de proyecto (degrada a la plantilla por defecto del plugin, CA-01/CA-09):
    # no es una capacidad que se pueda "apagar", solo reportar su salud.
    return True


def _knowledge_gate_health(root):
    _ks, config, _origen, ruta, errores = _estado_taxonomia(root)
    if errores:
        detalle = "; ".join(f"{e['campo']}: {e['mensaje']}" for e in errores)
        return {"estado": "error", "detalle": detalle, "fichero": ruta or TAXONOMY_CONFIG_PATH}
    salud = {"estado": "ok", "fichero": ruta or "(plantilla por defecto)"}
    # Contrato generico `health.backends` (lo lee `/doctor`, `_ids_backend_declarados`): los ids de
    # backend declarados con `enabled: true`. Sin codigo por backend (CA-14): un backend retirado, uno
    # sin adaptador o uno propio salen en `/doctor` por la misma via, y es el cargador quien decide.
    declarados = config.get("backends") if isinstance(config, dict) else None
    if isinstance(declarados, dict):
        activos = [bid for bid, e in declarados.items()
                   if isinstance(bid, str) and isinstance(e, dict) and e.get("enabled") is True]
        if activos:
            salud["backends"] = activos
    return salud


def _knowledge_gate_doctor(root):
    salud = _knowledge_gate_health(root)
    if salud["estado"] == "ok":
        detalle = f"knowledge-gate: taxonomy.json valido ({salud['fichero']})"
        if not salud.get("backends"):
            return f"Desactivada la memoria externa · {detalle}"
        return detalle
    return f"knowledge-gate: {salud['detalle']} — corrige `{salud.get('fichero', TAXONOMY_CONFIG_PATH)}`"


TRAINING_CONFIG_PATH = os.path.join(".claude", "knowledge-services", "training.json")
TRAINING_EXPORTADOR = "skills/training-data-services/scripts/export-cases.py"


def _training_retirada_health(root):
    """La captura de casos en vivo se retiró (plugin-audit-2 T-32): un `training.json` antiguo no se
    lee ni se valida; solo se avisa (nunca un error) y se apunta al exportador a posteriori. Sin el
    fichero, cero impacto: `/doctor` no pinta fila (regla generica de opt-in sin configurar)."""
    if not os.path.isfile(os.path.join(root or ".", TRAINING_CONFIG_PATH)):
        return {"estado": "deshabilitado"}
    return {"estado": "retirada", "fichero": TRAINING_CONFIG_PATH,
            "arreglo": f"exporta los casos cerrados con `{TRAINING_EXPORTADOR}` y borra `{TRAINING_CONFIG_PATH}`"}


def _training_retirada_doctor(root):
    if _training_retirada_health(root)["estado"] == "deshabilitado":
        return "training: retirada (sin training.json)"
    return ("training: capacidad retirada; el case store ya no se lee ni se graba "
            f"(los casos se exportan a posteriori con `{TRAINING_EXPORTADOR}`)")


REGISTRO = [
    {
        "id": "knowledge-gate",
        "config_path": TAXONOMY_CONFIG_PATH,
        "enabled": _knowledge_gate_enabled,
        "health": _knowledge_gate_health,
        "doctor": _knowledge_gate_doctor,
        "setup_step": "crea `.claude/knowledge-services/taxonomy.json` desde la plantilla del "
                      "plugin si el proyecto quiere categorias propias (opcional; sin el "
                      "fichero, se usa la plantilla por defecto)",
    },
    {
        "id": "training",
        "config_path": TRAINING_CONFIG_PATH,
        "enabled": False,
        "health": _training_retirada_health,
        "doctor": _training_retirada_doctor,
        "setup_step": f"capacidad retirada: no se activa; los casos se exportan con `{TRAINING_EXPORTADOR}`",
    },
]


def _construir_parser():
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--root", default=".", help="raiz del proyecto (default: cwd)")
    return ap


def main(argv=None):
    args = _construir_parser().parse_args(argv)
    for cap in enumerar(args.root):
        estado = cap["health"].get("estado", "?") if isinstance(cap["health"], dict) else cap["health"]
        print(f"{cap['id']}: enabled={cap['enabled']} health={estado} — {cap['doctor']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
