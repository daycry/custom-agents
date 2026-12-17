#!/usr/bin/env python3
"""
knowledge-sync.py — punto de entrada ÚNICO para publicar `docs/knowledge/approved/` a un backend
declarado en `.claude/knowledge-services/taxonomy.json` (ADR-018, `knowledge-services` T-07). Este
fichero NUNCA menciona un backend concreto: carga el adaptador por `type` (contrato de 6 funciones
en `backends/__init__.py` / `backends/README.md`) y aplica `routing` ANTES de llamar a `plan`
(CA-09/CA-11) — una categoría con `routing.<id>: false`, o sin `routing` declarado, NUNCA llega al
adaptador; `"summary"` marca la entrada en modo `resumen` (el adaptador decide qué es un resumen).

Sin dependencias externas; solo stdlib. Reutiliza `agent-kits/shared/knowledge-schema.py`
(taxonomía), `agent-kits/shared/knowledge-index.py` (índice de `approved/`) y
`agent-kits/shared/outbox.py` (staging/dead-letter, CA-15 — nunca reimplementado aquí).

Uso:
  knowledge-sync.py --backend <id> [--root .] [--json] [--backends-dir DIR ...]
                     [--dry-run | --check | --rebuild | --outbox-status]
Modos (excluyentes entre sí):
  (ninguno)       DRENA la outbox propia (envelopes pendientes de este backend con backoff ya
                  vencido, ver `_drenar_outbox_propia`) y luego plan() + apply() reales del sync
                  fresco, con staging/dead-letter de outbox.py
  --dry-run       solo calcula plan() y lo imprime; nunca llama a apply() ni drena la outbox
  --check         health() + verify(); no toca la publicación ni la outbox
  --rebuild       rebuild(entries, cfg) sobre TODAS las entradas ya enrutadas para este backend
  --outbox-status imprime `outbox.estado()` de la cola de este backend y sale (no publica nada)
Exit codes: 0 ok · 1 con errores de índice/taxonomía/salud/desfase/apply · 2 uso/adaptador inválido.

Gaps de la revisión de dos lentes corregidos en este fichero (Fase 3, intento 2, fix2, 2026-09-18):
  - #116: un `apply()` que lanza excepción ya NO manda el envelope directo a `dead_letter` (que
    quema su presupuesto de reintentos de un solo fallo, posiblemente transitorio: red intermitente
    al servidor del backend). Ahora usa `reencolar_o_dead_letter(item, causa, backoff=True)`: reintenta
    con backoff creciente hasta `MAX_INTENTOS` de `outbox.py`, y solo entonces cae a dead-letter —
    mismo criterio que ya se usaba para el envelope "ajeno" bloqueando la cola.
  - #120: un envelope AJENO (no el de esta corrida) que bloquea `reclamar()` ya NO se manda a
    `reencolar_o_dead_letter` sin más — eso quema SU presupuesto de reintentos por una colisión que
    no es culpa suya (tres corridas separadas podían mandarlo a dead-letter sin que fallara nunca).
    Ahora se mueve de vuelta a `outbox/` con `os.replace` sin tocar sus sidecars `.intentos`/
    `.claimed_at` (su historial de reintentos queda intacto). Desde T-05 (auditoria-astra) la
    corrida reclama SU lote por clave (`reclamar(..., clave=)`), sin tocar los demás pendientes;
    si no lo consigue, sale con diagnóstico apuntando a `--outbox-status`.
  - T-05 (auditoria-astra): cada publicación es un lote con identidad única
    `sync-<ms>-<pid>-<uuid8>`, creado con `outbox.crear` (exclusivo: una colisión con otro
    contenido genera otra clave o falla, nunca sobrescribe), y lo que se aplica son las `ops` del
    sobre reclamado; el recibo (`.manifest.json`) lleva `lote` con esa clave.
  - T-05 fix1 (auditoria-astra): el drenaje replanifica con SU instantánea, así que un lote fresco
    de otra corrida puede quedar completado sin sus `ops`. El recibo del drenaje lleva `huellas`
    (sha256 corto de cada op aplicada); la corrida dueña publica lo que falte en un lote nuevo
    (hasta `_MAX_RONDAS_LOTE`) y, si no lo consigue, sale con 1 sin recibo. Si no puede reclamar
    su lote dice por qué: reencolado con backoff, cerrojo ocupado o `.claim.lock` no usable.
  - #125 (segunda mitad): tras `completar()`, se purga `done/` con `ob.purgar_antiguos(dir_outbox,
    "done", dias=RETENCION_DONE_DIAS)` — sin esto, `done/` crecía sin límite con un `.manifest.json`
    por corrida para siempre.

Gaps de la revisión de dos lentes corregidos en este fichero (Fase 3, intento 3, fix3, 2026-09-19,
ronda `T-07-fix3`):
  - **#128 (Critical): la outbox se atascaba de forma ACUMULATIVA.** `main()` solo publicaba los
    `ops` FRESCOS de cada corrida; un envelope reencolado tras un fallo de `apply()` (#116) nunca
    se volvía a aplicar, y en corridas futuras se trataba SIEMPRE como "ajeno" (colisión de clave
    con la corrida actual): cortesía indefinida vía `ceder_paso`, sin incrementar `intentos`, sin
    llegar NUNCA a `MAX_INTENTOS` ni a `dead-letter` — un backend caído dejaba `knowledge-sync`
    inservible para siempre, incluso arreglado. `_drenar_outbox_propia()` corrige esto: ANTES de
    escribir el envelope fresco, reclama y REINTENTA aplicar (`adaptador.apply(item["payload"]
    ["ops"], cfg)`, idempotente porque `plan()` ya deduplica por hash) cualquier envelope PROPIO
    (mismo `backend`) con backoff vencido; si vuelve a fallar, `reencolar_o_dead_letter` incrementa
    `intentos` de verdad y cae a dead-letter con causa real al llegar a `MAX_INTENTOS`. Los
    envelopes de OTRO backend/productor (payload sin `backend` o distinto) ni se tocan para aplicar
    ni cuentan para `_MAX_DRENAJE` como "propios": se les cede el paso igual que antes.
  - #120/#139: `ob.ceder_paso()` (nueva primitiva PÚBLICA de `outbox.py`) sustituye
    `_devolver_envelope_ajeno`, que reimplementaba a mano el formato de los sidecars `.intentos`/
    `.claimed_at` — única fuente de verdad del formato: `outbox.py`.
  - #135: `--outbox-status` ya aparece en `Uso:`/`Modos` de este docstring (y en `SKILL.md`), no
    solo en el mensaje de error que lo citaba.
  - #139: la retención de `done/` (`RETENCION_DONE_DIAS`, documentada arriba) sigue aplicándose
    tras cada publicación real; `_drenar_outbox_propia` no añade una purga adicional (purgar en
    cada drenaje, además de tras `apply()`, no aporta nada nuevo — sigue siendo "como mucho una vez
    por corrida real de publicación", nunca por cada envelope drenado individualmente).
"""
import argparse
import hashlib
import importlib.util
import json
import os
import re
import unicodedata
import sys
import time
import uuid

# Consola no UTF-8 (Windows cp1252) o tuberías: reconfigurar ANTES de leer/imprimir (GOT-005).
for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001 — sin reconfigure, ya leído o None (capsys, pythonw)

HERE = os.path.dirname(os.path.abspath(__file__))
SHARED = os.path.normpath(os.path.join(HERE, "..", "..", "..", "agent-kits", "shared"))
BACKENDS_DIR = os.path.normpath(os.path.join(HERE, "..", "backends"))

RETENCION_DONE_DIAS = 14  # gap 125 (segunda mitad): retención de `done/` tras publicar
_MAX_CLAVES_LOTE = 3  # T-05: claves nuevas a probar si la creación exclusiva choca con otro lote
_ESPERA_RECLAMO_S = 10.0  # T-05: `reclamar` no bloquea; espera máxima a que otra corrida suelte el cerrojo
_PAUSA_RECLAMO_S = 0.05
_MAX_RONDAS_LOTE = 3  # T-05 fix1: lotes nuevos con las ops que el drenaje de otra corrida no aplicó
_CORTESIA_BACKOFF_S = 5  # gap 120: retraso NO punitivo (no toca `.intentos`) para ceder el turno
_MAX_DRENAJE = 50  # gap 128: tope de vueltas drenando la outbox propia antes del sync fresco
_PURGA_DONE_CADA_S = 24 * 3600  # gap 139: `purgar_antiguos(done)` abre y parsea CADA manifiesto de
                                # `done/` en cada corrida (1.500 envelopes -> 3,17 s con 0 borrados
                                # medido); un marcador de última purga evita pagar ese coste en
                                # todas las corridas reales cuando ya se purgó recientemente
_MARCADOR_ULTIMA_PURGA_DONE = ".ultima-purga-done"


def _purgar_done_con_throttle(ob, dir_outbox, dias, cada_s=_PURGA_DONE_CADA_S, ahora=None):
    """gap 139: envuelve `ob.purgar_antiguos(dir_outbox, "done", dias)` con un marcador de
    fichero (`<dir_outbox>/.ultima-purga-done`, con el epoch de la última purga real) para que el
    barrido de TODO `done/` — que abre y parsea el `.manifest.json` de cada envelope, coste
    proporcional al TAMAÑO de `done/` sin importar cuántos haya que borrar — se pague como mucho
    una vez cada `cada_s` segundos, no en cada publicación real. Un marcador ilegible/ausente se
    trata como "purgar ahora" (fail-safe: purgar de más nunca pierde datos dentro de la retención,
    `purgar_antiguos` solo borra lo que ya superó `dias`). Devuelve el resultado de
    `purgar_antiguos` (`int`) o `None` si se saltó por estar dentro de la ventana."""
    ahora = ahora if ahora is not None else time.time()
    marcador = os.path.join(dir_outbox, _MARCADOR_ULTIMA_PURGA_DONE)
    try:
        with open(marcador, encoding="utf-8") as fh:
            ultima = float(fh.read().strip())
    except (OSError, ValueError):
        ultima = 0.0
    if ahora - ultima < cada_s:
        return None
    borrados = ob.purgar_antiguos(dir_outbox, "done", dias=dias)
    try:
        os.makedirs(dir_outbox, exist_ok=True)
        with open(marcador, "w", encoding="utf-8") as fh:
            fh.write(str(ahora))
    except OSError:
        pass
    return borrados


class KitCompartidoNoDisponible(Exception):
    """Un módulo del que este script depende (`knowledge-schema.py`, `knowledge-index.py`,
    `outbox.py`, `backends/__init__.py`) no viaja o no cargó — degradación explícita en vez de un
    traceback de `importlib` (mismo criterio que `curator-gate.py`)."""


def _cargar_por_ruta(ruta, nombre_modulo):
    if not os.path.isfile(ruta):
        raise KitCompartidoNoDisponible(f"no se encontró `{ruta}` (debería viajar con el plugin)")
    spec = importlib.util.spec_from_file_location(nombre_modulo, ruta)
    if spec is None or spec.loader is None:
        raise KitCompartidoNoDisponible(f"no se pudo preparar la carga de `{ruta}`")
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
    except Exception as e:  # noqa: BLE001 - cualquier fallo de carga degrada, no tumba el CLI
        raise KitCompartidoNoDisponible(f"{type(e).__name__}: {e}") from e
    return mod


# Gap #93 (fix5) y #25 (T-14): la causa se imprime por stderr y se persiste en la dead-letter.
# Se quitan las secuencias ANSI y TODA la clase Unicode Cc/Cf/Zl/Zp (C0, C1, bidi, marcas de
# direccion U+200E/U+200F/U+061C, separadores de linea/parrafo). Sin caracteres literales invisibles en el fuente.
_ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
_CATEGORIAS_PELIGROSAS = frozenset(("Cc", "Cf", "Zl", "Zp"))
_TOPE_CAUSA_CHARS = 400


def _sanear_causa(texto):
    """Gap #72 (Important, CWE-117): la causa de un fallo del adaptador puede traer texto CRUDO
    del servidor (secuencias ANSI que borran la pantalla, CRLF que falsifican una linea de log con
    el prefijo real del CLI, miles de caracteres). Se sanea ANTES de imprimirla por stderr y
    ANTES de persistirla como `causa` en la outbox/dead-letter. No es especifico de ningun
    backend: cualquier adaptador puede propagar texto de un tercero."""
    sin_ansi = _ANSI_RE.sub(" ", str(texto))
    limpio = "".join(" " if unicodedata.category(c) in _CATEGORIAS_PELIGROSAS else c
                     for c in sin_ansi)
    return limpio[:_TOPE_CAUSA_CHARS]


def _causa(e):
    return _sanear_causa(f"{type(e).__name__}: {e}")


def _error(mensaje, fichero, campo):
    return {"mensaje": mensaje, "fichero": fichero, "campo": campo}


def _drenar_outbox_propia(ob, adaptador, cfg, dir_outbox, backend_id, *, current_entries=None, backend_type=None):
    """Recover our queue using current authorization, never queued publication bodies.

    Adapter planning reconciles partial receipts against currently approved/routed
    entries. A queue envelope is a retry signal, not continuing publication consent.
    Without a current snapshot we refuse to send. Foreign producers retain courtesy
    backoff; real failures retain the bounded retry/dead-letter policy.
    """
    drenados = fallidos = cedidos = 0
    for _ in range(_MAX_DRENAJE):
        item = ob.reclamar(dir_outbox)
        if item is None:
            break
        payload = item.get("payload") or {}
        if not isinstance(payload, dict) or payload.get("backend") != backend_id or "ops" not in payload:
            ob.ceder_paso(item, cortesia_s=_CORTESIA_BACKOFF_S)
            cedidos += 1
            continue
        try:
            if current_entries is None:
                raise ValueError('current approved/routing snapshot required before replay')
            ops = adaptador.plan(current_entries, cfg)
            resultado = adaptador.apply(ops, cfg) if ops else {'obsolete_queue': True}
        except Exception as e:  # noqa: BLE001 - un fallo del adaptador se registra, no tumba el CLI
            ob.reencolar_o_dead_letter(item, _causa(e), backoff=True)  # gap #72: saneada
            fallidos += 1
            continue
        ob.completar(item, manifiesto=_recibo(resultado, item.get("clave"), aplicadas=ops))
        drenados += 1
    return drenados, fallidos, cedidos


def _huella_op(op):
    """Identidad estable de una op (para cotejar recibos de drenaje con el sobre del lote)."""
    canon = json.dumps(op, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()[:16]


def _ops_sin_aplicar(ops, recibo):
    """Las `ops` del lote que el recibo no declara aplicadas. Un recibo sin `huellas` (anterior a
    T-05 fix1, o ilegible) no garantiza nada: todas cuentan como pendientes."""
    huellas = recibo.get("huellas") if isinstance(recibo, dict) else None
    if not isinstance(huellas, list):
        return list(ops)
    aplicadas = set(huellas)
    return [op for op in ops if _huella_op(op) not in aplicadas]


def _clave_lote():
    """Identidad del lote: `sync-<ms>-<pid>-<uuid8>`. El reloj ordena y da contexto; el pid y el
    uuid la hacen única aunque dos procesos publiquen en el mismo milisegundo (T-05)."""
    return f"sync-{int(time.time() * 1000)}-{os.getpid()}-{uuid.uuid4().hex[:8]}"


def _crear_lote(ob, dir_outbox, sobre):
    """Crea el sobre del lote con creación exclusiva y devuelve su clave. Reintentar con la misma
    clave y el mismo sobre es idempotente; si la clave ya la tiene OTRO lote (`ClaveOcupada`), se
    prueba una clave nueva y, tras `_MAX_CLAVES_LOTE`, el error se propaga: nunca se sobrescribe."""
    for intento in range(_MAX_CLAVES_LOTE):
        clave = _clave_lote()
        try:
            ob.crear(dir_outbox, clave, sobre)
            return clave
        except ob.ClaveOcupada:
            if intento == _MAX_CLAVES_LOTE - 1:
                raise
    raise AssertionError("inalcanzable")


def _reclamar_lote(ob, dir_outbox, clave, espera_s=None, pausa_s=None):
    """Reclama exactamente el sobre `clave`. Devuelve `(item, None)` o `(None, estado)`, donde
    `estado["motivo"]` es `done` (el drenaje de otra corrida lo completó), `dead-letter`, `backoff`
    (reencolado tras fallar ese drenaje; trae `no_antes_de`), `cerrojo_inutilizable` o, agotada la
    espera, `cerrojo_ocupado`/`en_curso`/`sin_pendientes`. Solo se espera (con pausa, hasta
    `espera_s`, reloj monotónico) cuando otra corrida puede soltar el lote: cerrojo ocupado o
    lote en `processing/` de otra corrida."""
    espera_s = _ESPERA_RECLAMO_S if espera_s is None else espera_s
    pausa_s = _PAUSA_RECLAMO_S if pausa_s is None else pausa_s
    limite = time.monotonic() + espera_s
    while True:
        motivo = []
        item = ob.reclamar(dir_outbox, clave=clave, motivo=motivo)
        if item is not None:
            return item, None
        for destino in ("done", "dead-letter"):
            if os.path.isfile(os.path.join(dir_outbox, destino, f"{clave}.json")):
                return None, {"motivo": destino}
        estado = dict(motivo[-1]) if motivo else {"motivo": "sin_pendientes"}
        if estado["motivo"] == "sin_pendientes" and os.path.isfile(
                os.path.join(dir_outbox, "processing", f"{clave}.json")):
            estado["motivo"] = "en_curso"
        if estado["motivo"] in ("backoff", "cerrojo_inutilizable") or time.monotonic() >= limite:
            return None, estado
        time.sleep(pausa_s)


def _sin_reclamar(clave, estado, espera_s):
    """Diagnóstico de por qué la corrida no pudo reclamar su lote (siempre sale con 1)."""
    motivo = estado.get("motivo")
    if motivo == "dead-letter":
        causa = "está en dead-letter"
    elif motivo == "backoff":
        causa = (f"lo reencoló con backoff hasta {estado.get('no_antes_de')} (intento "
                 f"{estado.get('intentos')}) el drenaje fallido de una corrida concurrente; la próxima "
                 "corrida lo reintentará")
    elif motivo == "cerrojo_inutilizable":
        causa = f"el cerrojo `.claim.lock` de la outbox no es usable ({estado.get('detalle', '')}); revísalo"
    elif motivo == "cerrojo_ocupado":
        causa = f"otra corrida mantiene ocupado el cerrojo `.claim.lock` más de {espera_s:g} s"
    elif motivo == "en_curso":
        causa = f"otra corrida lo está aplicando y no terminó en {espera_s:g} s"
    else:
        causa = "no está en la outbox"
    return (f"knowledge-sync: no se pudo reclamar el lote `{clave}` de esta corrida: "
            f"{_sanear_causa(causa)}; usa `--outbox-status` para inspeccionarla")


def _recibo(resultado, clave, aplicadas=None):
    manifiesto = dict(resultado) if isinstance(resultado, dict) else {"resultado": str(resultado)}
    manifiesto["lote"] = clave
    if aplicadas is not None:
        manifiesto["huellas"] = [_huella_op(op) for op in aplicadas]
    return manifiesto


def _leer_recibo(dir_outbox, clave):
    try:
        with open(os.path.join(dir_outbox, "done", f"{clave}.json.manifest.json"), encoding="utf-8") as fh:
            recibo = json.load(fh)
    except (OSError, ValueError):
        return {"lote": clave}
    return recibo if isinstance(recibo, dict) else {"lote": clave}


def _asegurar_gitignore_local(dirpath):
    """`.gitignore` propio dentro de la carpeta de staging: aunque viva bajo `.claude/`, que ya
    está fuera de git en la mayoría de proyectos, esto la protege igual si un proyecto versiona
    `.claude/` a propósito (mismo criterio que `journal._asegurar_gitignore_local`, replicado en
    pequeño porque aquí no hay marcador de cola que mantener)."""
    try:
        os.makedirs(dirpath, exist_ok=True)
        gi = os.path.join(dirpath, ".gitignore")
        if not os.path.isfile(gi):
            with open(gi, "w", encoding="utf-8") as fh:
                fh.write("# knowledge-services: staging de sincronizacion, nunca versionar\n*\n")
    except OSError:
        pass


def _construir_entradas_enrutadas(ki, ks, root, config, backend_id, indice):
    """Entradas de `approved/` YA filtradas por `routing[backend_id]` (fail-closed: sin `routing`
    declarado, o `routing.<backend_id>: false`, la entrada NUNCA se construye aquí, así que el
    adaptador jamás la ve — CA-09/CA-11).

    Gap 104 (fix1): `build_index()` ahora incluye `category`/`evidencia`/`fuentes`/`tags`/`cuerpo`
    directamente en el índice (ya se abrió y parseó el fichero para construirlo) — este helper ya
    NO reabre ni reparsea cada `.md`, solo lee lo que el índice ya trae.

    Devuelve `(entradas, errores, omitidas_por_routing)`: `omitidas_por_routing` es la lista de
    `id` que existen en `approved/` pero no llegaron al adaptador por falta de `routing` (gap 84:
    visibilidad de por qué una entrada "no se publicó", en vez de desaparecer en silencio)."""
    return ks.entradas_enrutadas(config, backend_id, indice)


def _construir_parser():
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--backend", default=None,
                     help="id declarado en taxonomy.json -> backends (obligatorio salvo con "
                          "--avisos-grupo: sin él recorre todos los backends que avisan de grupo)")
    ap.add_argument("--root", default=".", help="raíz del proyecto (default: cwd)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--dry-run", action="store_true", dest="dry_run")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--rebuild", action="store_true")
    ap.add_argument("--outbox-status", action="store_true", dest="outbox_status",
                     help="imprime `outbox.estado()` de la cola de este backend y sale (gap 120)")
    ap.add_argument("--propose-config", action="store_true", dest="propose_config",
                     help="imprime la propuesta de configuración del adaptador del backend "
                          "(función OPCIONAL `proponer_config` del contrato) y sale, sin aplicar "
                          "nada ni tocar la red (gap #36, CA-13)")
    ap.add_argument("--avisos-grupo", action="store_true", dest="avisos_grupo",
                     help="avisa si el destino del backend (su «grupo») ya trae contenido de otro "
                          "origen (funcion OPCIONAL `estado_grupo` del adaptador; primero estado "
                          "local, sin bloquear; exit 0)")
    ap.add_argument("--consultar-servidor", action="store_true", dest="consultar_servidor",
                     help="con --avisos-grupo: ademas pregunta al servicio del backend (opt-in; "
                          "si no responde, «no verificado»)")
    ap.add_argument("--backends-dir", action="append", default=[], dest="backends_dir",
                     help="carpeta extra donde buscar el adaptador `type` (repetible; CA-12)")
    return ap


def _avisos_grupo_de_todos(args):
    """setup-statusline-polish fix1 #4: `--avisos-grupo` sin `--backend`. El id del backend lo
    elige el proyecto, asi que `/setup` no puede fijarlo: se recorren TODOS los backends declarados
    cuyo adaptador define la funcion OPCIONAL `estado_grupo` (el nucleo no nombra ningun backend
    concreto, gap #77; hoy solo la define el adaptador de memoria de grafo). Es un aviso: SIEMPRE
    exit 0, tambien sin taxonomia, con taxonomia rota o con un adaptador que no carga."""
    avisos, grupos = [], []
    try:
        ks = _cargar_por_ruta(os.path.join(SHARED, "knowledge-schema.py"), "ks_knowledge_schema")
        binit = _cargar_por_ruta(os.path.join(BACKENDS_DIR, "__init__.py"), "ks_backends_init")
        config, _o, _r, errores = ks.cargar_taxonomia(args.root)
    except KitCompartidoNoDisponible as e:
        config, errores = None, []
        avisos.append(str(e))
    for e in errores or []:
        avisos.append(f"{e['fichero']}: {e['campo']}: {e['mensaje']}")
    backends = (config.get("backends") if isinstance(config, dict) and not errores else None) or {}
    for bid in sorted(backends):
        decl = backends[bid] if isinstance(backends[bid], dict) else {}
        tipo = decl.get("type")
        if not tipo:
            continue
        try:
            adaptador = binit.cargar_adaptador(tipo, directorios=[BACKENDS_DIR, *args.backends_dir])
        except binit.AdaptadorNoDisponible as e:
            avisos.append(f"`{bid}`: {e}")
            continue
        estado_grupo = getattr(adaptador, "estado_grupo", None)
        if not callable(estado_grupo):
            continue
        cfg = dict(decl.get("config") or {})
        cfg["_root"] = os.path.abspath(args.root)
        try:
            grupo = estado_grupo(cfg, consultar_servidor=args.consultar_servidor)
        except Exception as e:  # noqa: BLE001 - un adaptador que lanza no tumba el CLI (gap 90)
            grupo = {"estado": "no_verificado", "origen": "local",
                     "aviso": f"`estado_grupo` fallo: {_causa(e)}"}
        grupos.append({"backend": bid, "grupo": grupo})
    if args.json:
        # #25: ASCII puro (C1 y bidi no llegan crudos al terminal)
        print(json.dumps({"grupos": grupos, "avisos": avisos}, ensure_ascii=True, indent=2))
        return 0
    for a in avisos:
        print(f"knowledge-sync: {_sanear_causa(a)}", file=sys.stderr)
    if not grupos:
        print("grupo: no hay backends que avisen de grupo en taxonomy.json (nada que comprobar)")
    for g in grupos:
        gr = g["grupo"]
        print(f"grupo `{_sanear_causa(g['backend'])}`: {gr.get('estado')} ({gr.get('origen')})"
              + (f" · {gr['aviso']}" if gr.get("aviso") else ""))
    return 0


def main(argv=None):
    args = _construir_parser().parse_args(argv)
    modos = [args.dry_run, args.check, args.rebuild, args.outbox_status, args.propose_config,
             args.avisos_grupo]
    if sum(bool(m) for m in modos) > 1:
        print("knowledge-sync: --dry-run, --check, --rebuild, --outbox-status, --propose-config "
              "y --avisos-grupo son excluyentes entre sí", file=sys.stderr)
        return 2
    if args.consultar_servidor and not args.avisos_grupo:
        print("knowledge-sync: --consultar-servidor solo se usa con --avisos-grupo", file=sys.stderr)
        return 2
    if not args.backend:
        if args.avisos_grupo:
            return _avisos_grupo_de_todos(args)
        print("knowledge-sync: falta --backend <id> (solo --avisos-grupo funciona sin él)",
              file=sys.stderr)
        return 2

    try:
        ks = _cargar_por_ruta(os.path.join(SHARED, "knowledge-schema.py"), "ks_knowledge_schema")
        ki = _cargar_por_ruta(os.path.join(SHARED, "knowledge-index.py"), "ks_knowledge_index")
        ob = _cargar_por_ruta(os.path.join(SHARED, "outbox.py"), "ks_outbox")
        binit = _cargar_por_ruta(os.path.join(BACKENDS_DIR, "__init__.py"), "ks_backends_init")
    except KitCompartidoNoDisponible as e:
        print(f"knowledge-sync: {e}", file=sys.stderr)
        return 2

    if args.outbox_status:
        # gap 120: no necesita taxonomía/adaptador — solo el estado de la cola de este backend.
        dir_outbox = os.path.join(args.root, ".claude", "knowledge-services", "_sync-outbox", args.backend)
        estado_cola = ob.estado(dir_outbox)
        print(json.dumps({"backend": args.backend, "outbox": estado_cola}, ensure_ascii=False, indent=2)
              if args.json else f"outbox `{args.backend}`: {estado_cola}")
        return 0

    config, _origen, _ruta_tax, errores_tax = ks.cargar_taxonomia(args.root)
    if errores_tax:
        for e in errores_tax:
            print(f"{e['fichero']}: {e['campo']}: {e['mensaje']}", file=sys.stderr)
        return 2

    backends_declarados = config.get("backends") or {}
    if args.backend not in backends_declarados:
        print(f"knowledge-sync: backend `{args.backend}` no declarado en taxonomy.json -> backends "
              f"(declarados: {sorted(backends_declarados) or 'ninguno'})", file=sys.stderr)
        return 2
    decl = backends_declarados[args.backend] or {}
    tipo = decl.get("type")
    if not tipo:
        print(f"knowledge-sync: backend `{args.backend}` no declara `type` en taxonomy.json", file=sys.stderr)
        return 2
    cfg = dict(decl.get("config") or {})
    cfg["_root"] = os.path.abspath(args.root)  # Los destinos relativos se resuelven contra el proyecto, nunca contra el CWD.

    if args.propose_config:
        # Gap #36 (CA-13): la propuesta de configuracion no tenia ningun llamador -esta es su
        # unica puerta de entrada prevista por el plan (T-02 la aplazo "a T-04/T-05")-.
        #
        # Gap #61 (Minor): este modo no toca red ni manifiestos -solo propone configuracion a
        # partir de la taxonomia local- así que NO depende de que el backend esté habilitado. El
        # chequeo de `enabled: false` corria ANTES de esta rama, y la plantilla por defecto trae
        # el backend con `enabled: false` -así que `--propose-config` era inalcanzable en la
        # configuración de fábrica, justo el caso de uso mas comun (proponer antes de habilitar).
        #
        # Gap #77 (Important, fix4): el NUCLEO no nombra ningun backend concreto (invariante del
        # plan, `improvement-plan.md:17`, y CA-12 de ADR-018). Antes, esta rama cortaba con
        # `if tipo != "<un backend>"` y cargaba un modulo de ESE backend por ruta: un tercer
        # backend con configuracion proponible no podia usar el flag sin editar este fichero.
        # Ahora es una funcion OPCIONAL del contrato de adaptador: `proponer_config(taxonomy,
        # cfg)`; si el adaptador no la define, se dice y se sale.
        try:
            adaptador_propuesta = binit.cargar_adaptador(
                tipo, directorios=[BACKENDS_DIR, *args.backends_dir])
        except binit.AdaptadorNoDisponible as e:
            print(f"knowledge-sync: {e}", file=sys.stderr)
            return 2
        proponer = getattr(adaptador_propuesta, "proponer_config", None)
        if not callable(proponer):
            print(f"knowledge-sync: el backend `{args.backend}` (`type: {tipo}`) no propone "
                  f"configuración (su adaptador no define `proponer_config`)", file=sys.stderr)
            return 2
        try:
            propuesta = proponer(config, cfg)
        except Exception as e:  # noqa: BLE001 - un adaptador que lanza no tumba el CLI (gap 90)
            print(f"knowledge-sync: `proponer_config` del adaptador `{tipo}` falló: {_causa(e)}",
                  file=sys.stderr)
            return 1
        if args.json:
            print(json.dumps({"backend": args.backend, "propose_config": propuesta},
                              ensure_ascii=False, indent=2))
        elif isinstance(propuesta, dict) and propuesta.get("texto"):
            # `texto` es el render legible que devuelve el propio adaptador (el nucleo no conoce
            # las claves concretas de la propuesta).
            print(propuesta["texto"])
        else:
            print(json.dumps(propuesta, ensure_ascii=False, indent=2))
        return 0

    if args.avisos_grupo:
        # T-11 (CA-15): aviso ANTES de la primera sincronizacion; no depende de `enabled` (se usa
        # justo al activar el backend) y NUNCA bloquea (exit 0 con cualquier veredicto).
        try:
            adaptador_grupo = binit.cargar_adaptador(
                tipo, directorios=[BACKENDS_DIR, *args.backends_dir])
        except binit.AdaptadorNoDisponible as e:
            print(f"knowledge-sync: {e}", file=sys.stderr)
            return 2
        estado_grupo = getattr(adaptador_grupo, "estado_grupo", None)
        if not callable(estado_grupo):
            print(f"knowledge-sync: el backend `{args.backend}` (`type: {tipo}`) no avisa de "
                  f"grupos ajenos (su adaptador no define `estado_grupo`)", file=sys.stderr)
            return 2
        try:
            grupo = estado_grupo(cfg, consultar_servidor=args.consultar_servidor)
        except Exception as e:  # noqa: BLE001 - un adaptador que lanza no tumba el CLI (gap 90)
            grupo = {"estado": "no_verificado", "origen": "local",
                     "aviso": f"`estado_grupo` fallo: {_causa(e)}"}
        if args.json:
            print(json.dumps({"backend": args.backend, "grupo": grupo}, ensure_ascii=False, indent=2))
        else:
            print(f"grupo: {grupo.get('estado')} ({grupo.get('origen')})"
                  + (f" · {grupo['aviso']}" if grupo.get("aviso") else ""))
        return 0

    if not decl.get("enabled", False):
        print(f"knowledge-sync: backend `{args.backend}` tiene `enabled: false` en taxonomy.json", file=sys.stderr)
        return 2

    try:
        adaptador = binit.cargar_adaptador(tipo, directorios=[BACKENDS_DIR, *args.backends_dir])
    except binit.AdaptadorNoDisponible as e:
        print(f"knowledge-sync: {e}", file=sys.stderr)
        return 2

    if args.check:
        try:
            salud = adaptador.health(cfg)
            verificacion = adaptador.verify(cfg)
        except Exception as e:  # noqa: BLE001 - gap 90: un adaptador que lanza no tumba el CLI
            print(f"knowledge-sync: `health`/`verify` del adaptador `{tipo}` falló: "
                  f"{_causa(e)}", file=sys.stderr)  # gap #72
            return 1
        salida = {"backend": args.backend, "type": tipo, "health": salud, "verify": verificacion}
        # gap #133 (fix3 de la Fase 3 del ciclo en curso): `verify()` tiene TRES veredictos
        # (`ok` · `incompleto` · `desfase`). `--check` imprimia «ok»/«desfase» y tiraba
        # `no_verificado` y `aviso` -incluido el remedio de migracion (`--rebuild`)-, asi que una
        # verificacion que no pudo mirar el grafo se leia como «todo en orden» (y salia 0).
        estado_verify = verificacion.get("estado") or ("ok" if verificacion.get("ok") else "desfase")
        texto = (f"health: {salud.get('estado')} ({salud.get('detalle', '')})\n"
                 f"verify: {estado_verify} {verificacion.get('desfase', [])}")
        if verificacion.get("no_verificado"):
            texto += f" · no_verificado: {verificacion['no_verificado']}"
        if verificacion.get("aviso"):
            texto += f"\naviso: {verificacion['aviso']}"
        capacidades = [c for c in salud.get("capacidades") or [] if isinstance(c, dict)]
        fallan = [str(c.get("nombre")) for c in capacidades if c.get("estado") not in ("sano", "no_aplica", "aviso")]
        if fallan and salud.get("estado") != "sano":
            texto += f"\nfalla: {', '.join(fallan)}"
        print(json.dumps(salida, ensure_ascii=False, indent=2) if args.json else texto)
        return 0 if salud.get("estado") == "sano" and verificacion.get("ok") else 1

    indice, errores_indice = ki.build_index(args.root)
    if errores_indice:
        for e in errores_indice:
            print(f"{e['fichero']}: {e['campo']}: {e['mensaje']}", file=sys.stderr)
        return 1

    entradas, errores_entradas, omitidas_por_routing = _construir_entradas_enrutadas(
        ki, ks, args.root, config, args.backend, indice)
    if errores_entradas:
        for e in errores_entradas:
            print(f"{e['fichero']}: {e['campo']}: {e['mensaje']}", file=sys.stderr)
        return 1
    if omitidas_por_routing:
        print(f"knowledge-sync: {len(omitidas_por_routing)} entrada(s) omitida(s) por routing "
              f"(sin `routing.{args.backend}` o `false`): {omitidas_por_routing}", file=sys.stderr)

    if args.rebuild:
        try:
            resultado = adaptador.rebuild(entradas, cfg)
        except Exception as e:  # noqa: BLE001 - gap 90
            print(f"knowledge-sync: `rebuild` del adaptador `{tipo}` falló: {_causa(e)}",
                  file=sys.stderr)  # gap #72
            return 1
        print(json.dumps({"backend": args.backend, "rebuild": resultado}, ensure_ascii=False, indent=2)
              if args.json else f"rebuild: {resultado}")
        return 0

    # El replay puede cambiar el destino; el plan fresco debe observar esa publicación.
    if not args.dry_run:
        dir_outbox = os.path.join(args.root, ".claude", "knowledge-services", "_sync-outbox", args.backend)
        # gap 128 (Critical, fix3): ANTES de escribir el envelope fresco, drena lo que ya estuviera
        # pendiente de ESTE backend con backoff vencido (un fallo de `apply()` de una corrida anterior,
        # gap 116) — sin esto, un envelope reencolado no se volvía a aplicar NUNCA, solo se le "cedía
        # el paso" indefinidamente sin llegar a `MAX_INTENTOS`.
        if os.path.isdir(dir_outbox):
            drenados, fallidos_drenaje, _cedidos = _drenar_outbox_propia(ob, adaptador, cfg, dir_outbox, args.backend, current_entries=entradas, backend_type=tipo)
            if drenados or fallidos_drenaje:
                print(f"knowledge-sync: drenaje de la outbox propia — {drenados} completado(s), "
                      f"{fallidos_drenaje} reencolado(s)/dead-letter", file=sys.stderr)

    try:
        ops = adaptador.plan(entradas, cfg)
    except Exception as e:  # noqa: BLE001 - gap 90
        print(f"knowledge-sync: `plan` del adaptador `{tipo}` falló: {_causa(e)}",
              file=sys.stderr)  # gap #72
        return 1

    if args.dry_run:
        print(json.dumps({"backend": args.backend, "entradas": len(entradas), "ops": ops},
                          ensure_ascii=False, indent=2) if args.json
              else f"dry-run: {len(entradas)} entrada(s) enrutada(s), {len(ops)} operacion(es):\n"
                   + json.dumps(ops, ensure_ascii=False, indent=2))
        return 0

    # Staging del lote con identidad única y apply. Un fallo puede dejar una publicación parcial;
    # la outbox conserva el sobre para recuperación, sin repetir el apply fresco aquí.
    _asegurar_gitignore_local(dir_outbox)
    return _publicar(ob, adaptador, cfg, dir_outbox, args, tipo, ops, len(entradas))


def _publicar(ob, adaptador, cfg, dir_outbox, args, tipo, ops, n_entradas):
    """Crea el lote, lo reclama y aplica sus `ops`. Si el drenaje de otra corrida lo completó con
    otra instantánea, publica en un lote nuevo las `ops` que su recibo no declara aplicadas; sale
    con 0 solo cuando todas constan aplicadas (T-05 fix1)."""
    pendientes = ops
    for ronda in range(_MAX_RONDAS_LOTE):
        try:
            clave = _crear_lote(ob, dir_outbox, {"backend": args.backend, "type": tipo, "ops": pendientes})
        except OSError as e:     # `ClaveOcupada` repetida o FS sin creación exclusiva: nunca se pisa nada
            print(f"knowledge-sync: no se pudo crear el lote en la outbox: {_causa(e)}", file=sys.stderr)
            return 1
        item, estado = _reclamar_lote(ob, dir_outbox, clave)
        if item is not None:
            return _aplicar_lote(ob, adaptador, cfg, dir_outbox, args, tipo, item, clave, n_entradas)
        if estado["motivo"] != "done":
            print(_sin_reclamar(clave, estado, _ESPERA_RECLAMO_S), file=sys.stderr)
            return 1
        recibo = _leer_recibo(dir_outbox, clave)
        faltan = _ops_sin_aplicar(pendientes, recibo)
        if not faltan:
            print(f"knowledge-sync: el lote `{clave}` lo completó una corrida concurrente con las "
                  "mismas operaciones", file=sys.stderr)
            print(json.dumps({"backend": args.backend, "lote": clave, "entradas": n_entradas,
                              "apply": recibo}, ensure_ascii=False, indent=2)
                  if args.json else f"apply: {recibo}")
            return 0
        print(f"knowledge-sync: el lote `{clave}` lo completó una corrida concurrente con otra "
              f"instantánea; quedan {len(faltan)} de {len(pendientes)} operación(es) sin aplicar"
              + ("; se publican en un lote nuevo" if ronda + 1 < _MAX_RONDAS_LOTE else ""),
              file=sys.stderr)
        pendientes = faltan
    print(f"knowledge-sync: tras {_MAX_RONDAS_LOTE} lotes, el drenaje de una corrida concurrente se "
          f"los llevó todos y quedan {len(pendientes)} operación(es) de esta corrida sin aplicar; "
          "vuelve a ejecutar knowledge-sync cuando termine la otra corrida", file=sys.stderr)
    return 1


def _aplicar_lote(ob, adaptador, cfg, dir_outbox, args, tipo, item, clave, n_entradas):
    sobre = item.get("payload")
    if (not isinstance(sobre, dict) or sobre.get("backend") != args.backend
            or not isinstance(sobre.get("ops"), list)):
        ob.dead_letter(item, "sobre del lote ilegible o de otro backend")
        print(f"knowledge-sync: el sobre reclamado del lote `{clave}` es ilegible o de otro backend "
              "(enviado a dead-letter)", file=sys.stderr)
        return 1
    try:
        resultado = adaptador.apply(sobre["ops"], cfg)
    except Exception as e:  # noqa: BLE001 - un fallo del adaptador se registra, no tumba el CLI
        # gap 116: reintenta con backoff antes de dead-letter (un fallo de `apply()` puede ser
        # transitorio — red intermitente al bridge — y no merece perder el envelope al primer golpe).
        veredicto = ob.reencolar_o_dead_letter(item, _causa(e), backoff=True)  # gap #72
        print(f"knowledge-sync: apply() del adaptador `{tipo}` falló: {_causa(e)}"
              f" (la publicación puede haberse aplicado parcialmente; envelope: {veredicto}; "
              "consulta --outbox-status y verifica el backend antes de reintentar)", file=sys.stderr)
        return 1
    ob.completar(item, manifiesto=_recibo(resultado, clave))
    # gap 125 (segunda mitad): `done/` no crece sin límite — se purga lo ya viejo tras publicar.
    _purgar_done_con_throttle(ob, dir_outbox, RETENCION_DONE_DIAS, cada_s=_PURGA_DONE_CADA_S)
    print(json.dumps({"backend": args.backend, "lote": clave, "entradas": n_entradas, "apply": resultado},
                      ensure_ascii=False, indent=2) if args.json else f"apply: {resultado}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
