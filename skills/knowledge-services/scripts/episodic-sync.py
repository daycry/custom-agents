"""Envía las sesiones y los hitos locales mediante el adaptador configurado."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import re
import sys
import time


# Consolas y tuberías de Windows pueden arrancar con una codificación local.
for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001 — stream sin reconfigure, ya leído o None


HERE = Path(__file__).resolve().parent
ROADMAP = Path("docs/roadmap")
ARTEFACTOS = {"retro.md": "retro", "evaluation.md": "decision", "design.md": "decision"}
_REVISION_FASE = re.compile(
    r"^##[ \t]+Revisi[oó]n adversarial[ \t]+(Fase[ \t]+\d+)[ \t]*[—–-][ \t]*intento[ \t]+(\d+)([^\r\n]*)$",
    re.M | re.I,
)


def _cargar_sync():
    spec = importlib.util.spec_from_file_location("episodic_sync_cli", HERE / "knowledge-sync.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _fecha(fecha):
    if isinstance(fecha, str) and len(fecha) == 10:
        return fecha + "T00:00:00Z"
    return fecha


def _sesiones(raiz, journal):
    for entrada in journal.entradas(str(raiz)):
        continuidad = {campo: entrada[campo] for campo in journal.CONTINUIDAD if campo in entrada}
        contenido = [entrada.get(campo) for campo in ("fecha", "resumen", "iniciativa")]
        huella = sha256(json.dumps([*contenido, continuidad], sort_keys=True).encode("utf-8")).hexdigest()
        ocurrencia = entrada.get("captura_hasta") or huella
        yield {"tipo": "sesion", "fecha": _fecha(entrada["fecha"]), "id_entrada": ocurrencia,
               "session_id": entrada["session_id"], "resumen": entrada.get("resumen"),
               "continuidad": continuidad}


def _lectura(lector, raiz, ruta, *, limite=256 * 1024):
    resultado = lector.read_text(raiz, ruta.as_posix(), max_bytes=limite, include_identity=True)
    if resultado["status"] == "ok":
        mtime_ns = resultado["generation"][1]
        fecha = datetime.fromtimestamp(mtime_ns / 1_000_000_000, timezone.utc).isoformat()
        return resultado["text"].replace("\r\n", "\n"), fecha
    if resultado["status"] == "not_found":
        return "", None
    print(f"episodic-sync: no se pudo leer {str(ruta.as_posix()).encode('unicode_escape').decode()} "
          f"({resultado['status']})", file=sys.stderr)
    return None, None


def _cierres(texto):
    for linea in texto.splitlines():
        try:
            fila = json.loads(linea)
        except (ValueError, RecursionError):
            continue  # Una escritura concurrente puede dejar la última línea parcial.
        if (isinstance(fila, dict) and fila.get("estado") == "completado"
                and isinstance(fila.get("tarea"), str) and type(fila.get("ocurrencia")) is int
                and fila["ocurrencia"] > 0):
            yield {campo: fila.get(campo) for campo in ("tarea", "estado", "ocurrencia", "fecha")}


def _hitos_artefactos(lector, lint, raiz, carpeta, texto, fecha_ledger):
    # Conserva el ámbito de las cabeceras de fase en el formato que entiende el ledger.
    normalizado = _REVISION_FASE.sub(r"## Revisión de dos lentes — intento \2: \1\3", texto)
    for seccion in lint.secciones_revision(normalizado):
        if "veredicto" not in seccion:
            continue
        cabecera = seccion["cabecera"]
        identidad = sha256(cabecera.encode("utf-8")).hexdigest()[:24]
        yield {"origen": "veredicto", "artefacto": f"tasks.md#revision-{identidad}",
               "title": cabecera.removeprefix("## "), "fecha": fecha_ledger,
               "content": f"{cabecera}\n\nVeredicto del plugin: {seccion['veredicto']}",
               "ocurrencia": seccion["intento"]}
    for artefacto, clase in ARTEFACTOS.items():
        ruta = carpeta / artefacto
        contenido, fecha = _lectura(lector, raiz, ruta, limite=100_000)
        if contenido and contenido.strip():
            yield {"origen": clase, "artefacto": artefacto, "fecha": fecha,
                   "content": contenido, "ocurrencia": 1}


def _hitos(raiz, lector, lint, *, relaciones=None):
    """`relaciones` = (modulo `episodic_relations`, lector de frontmatter): sin el, los hitos no llevan relaciones."""
    memorias = None
    for ledger in sorted((raiz / ROADMAP).glob("*/tasks.md")):
        carpeta = ledger.parent.relative_to(raiz)
        texto, fecha = _lectura(lector, raiz, carpeta / "tasks.md", limite=1024 * 1024)
        tareas = {t["id"]: t for t in lint.parse_ledger(texto or "")["tareas"]}
        log, _ = _lectura(lector, raiz, carpeta / ".ledger-write/hitos.jsonl", limite=8 * 1024 * 1024)
        cierres = list(_cierres(log or ""))
        base = {"tipo": "hito", "slug": carpeta.name}
        if relaciones and memorias is None:
            memorias = relaciones[0].memorias_aprobadas(raiz, lector, relaciones[1],
                                                        relaciones[2] if len(relaciones) > 2 else None)

        def leer(nombre, carpeta=carpeta):
            return _lectura(lector, raiz, carpeta / nombre, limite=100_000)[0] or ""

        def con_relaciones(hito, texto=texto or "", leer=leer):
            if relaciones:
                hito["relaciones"] = relaciones[0].relaciones_del_hito(
                    hito, texto_ledger=texto, leer=leer, memorias=memorias, raiz=raiz)
            return hito

        for cierre in cierres:
            tarea = cierre["tarea"]
            datos = tareas.get(tarea, {})
            titulo = datos.get("titulo") or tarea
            contenido = datos.get("descripcion") or titulo
            yield con_relaciones({**base, **cierre, "origen": "tarea", "title": titulo, "content": contenido})
        for hito in _hitos_artefactos(lector, lint, raiz, carpeta, texto or "", fecha):
            yield con_relaciones({**base, **hito})


HISTORICO = ".ledger-write/historico.json"


def _marcadas(lector, raiz, carpeta):
    """Tareas que el usuario marcó como históricas (anteriores al registro de hitos); un fichero ilegible no marca nada."""
    texto, _ = _lectura(lector, raiz, carpeta / HISTORICO, limite=256 * 1024)
    try:
        datos = json.loads(texto or "{}")
        tareas = datos.get("tareas") if isinstance(datos, dict) else None
    except (ValueError, RecursionError):
        return set()
    return {t for t in tareas or [] if isinstance(t, str)}


def _sin_hito(raiz, lector, lint, iniciativa=None):
    """(slug, carpeta, con_registro, sin marcar, marcadas): tareas cerradas sin hito de cada iniciativa.

    Lo marcado como histórico (`historico.json`) se aparta aunque la iniciativa tenga otros hitos."""
    for ledger in sorted((raiz / ROADMAP).glob("*/tasks.md")):
        carpeta = ledger.parent.relative_to(raiz)
        if iniciativa and carpeta.name != iniciativa:
            continue
        log, _ = _lectura(lector, raiz, carpeta / ".ledger-write/hitos.jsonl", limite=8 * 1024 * 1024)
        if log is None:
            continue
        texto, _ = _lectura(lector, raiz, carpeta / "tasks.md", limite=1024 * 1024)
        registrados = {cierre["tarea"] for cierre in _cierres(log)}
        cerradas = {t["id"] for t in lint.parse_ledger(texto or "")["tareas"] if t["estado"] == "completado"}
        pendientes = cerradas - registrados
        marcadas = pendientes & _marcadas(lector, raiz, carpeta)
        if pendientes:
            yield carpeta.name, carpeta, bool(log), sorted(pendientes - marcadas), sorted(marcadas)


def _escribir_historico(raiz, carpeta, tareas, shared):
    """Lectura-modificación-escritura atómica y bajo bloqueo de `historico.json` (sin temporal de nombre fijo)."""
    lector = _cargar_modulo(Path(shared) / "local-read.py", "episodic_sync_local_read")
    estado = _cargar_modulo(Path(shared) / "local-state.py", "episodic_sync_local_state")

    def necesita(condicion, motivo):
        if not condicion:
            raise OSError(f"estado local no seguro ({motivo})")

    def plazo(limite):
        necesita(time.monotonic() < limite, "plazo")

    io = estado.StateIO(lector, necesita, plazo, maximum=256 * 1024)
    limite = time.monotonic() + 10
    carpeta_estado = raiz / carpeta / ".ledger-write"
    carpeta_estado.mkdir(parents=True, exist_ok=True)
    with io.locked(carpeta_estado, limite, True, wait=2):
        destino = carpeta_estado / "historico.json"
        try:
            esperado = io.file(destino)
            previas = _tareas_del_historico(io.read(destino, 256 * 1024)[0])
        except FileNotFoundError:
            esperado, previas = None, set()
        crudo = (json.dumps({"version": 1, "tareas": sorted(previas | set(tareas))}, indent=2) + "\n").encode("utf-8")
        io.write(destino, crudo, limite, expected=esperado)


def _tareas_del_historico(crudo):
    try:
        datos = json.loads(crudo.decode("utf-8"))
    except (ValueError, UnicodeError, RecursionError):
        return set()
    tareas = datos.get("tareas") if isinstance(datos, dict) else None
    return {t for t in tareas or [] if isinstance(t, str)}


def _cargar_modulo(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _marcar_historico(raiz, lector, lint, sanear, shared, iniciativa=None):
    total = 0
    for slug, carpeta, _, sin_marcar, _ in _sin_hito(raiz, lector, lint, iniciativa):
        if not sin_marcar:
            continue
        try:
            _escribir_historico(raiz, carpeta, sin_marcar, shared)
        except OSError as error:
            print(f"episodic-sync: no se pudo marcar {sanear(slug)} como histórica ({sanear(error)})", file=sys.stderr)
            return 1
        total += len(sin_marcar)
        print(f"episodic-sync: {sanear(slug)} · {len(sin_marcar)} tareas marcadas como históricas")
    if not total:
        print("episodic-sync: nada que marcar como histórico")
    return 0


_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f\u200e\u200f\u202a-\u202e\u2066-\u2069]")


def _breve(texto, redactar, limite):
    """Texto de una línea, redactado y acotado: lo que `--verbose` enseña de un episodio (nunca un secreto)."""
    limpio = _CONTROL_RE.sub(" ", redactar(str(texto or "")))
    limpio = " ".join(limpio.split())
    return limpio if len(limpio) <= limite else limpio[:limite - 1].rstrip() + "…"


def _linea_verbosa(episodio, explicar, cfg, redactar):
    sesion = episodio.get("tipo") == "sesion"
    titulo = f"Sesión {episodio.get('session_id')}" if sesion else episodio.get("title")
    extracto = episodio.get("resumen") if sesion else episodio.get("content")
    if callable(explicar):
        veredicto = explicar(episodio, cfg)
        accion = ("se enviará" if veredicto.get("accion") == "enviar" else "descartado")
        decision = f"{accion}: {veredicto.get('motivo')}"
    else:
        decision = "sin explicación del adaptador"
    return (f"  [{episodio.get('tipo')}] {_breve(titulo, redactar, 80)} — {_breve(extracto, redactar, 120)} "
            f"→ {decision}")


def _informar_estado(raiz, cfg, adaptador, lector, lint, sanear):
    for slug, _, con_registro, sin_marcar, marcadas in _sin_hito(raiz, lector, lint):
        if sin_marcar and not con_registro:
            print(f"episodic-sync: {sanear(slug)} · {len(sin_marcar)} tareas cerradas anteriores al registro de hitos "
                  f"(márcalas como históricas con --marcar-historico --iniciativa <iniciativa>)")
        elif sin_marcar:
            for tarea in sin_marcar:
                print(f"episodic-sync: tarea cerrada sin hito registrado · {sanear(slug)}/{sanear(tarea)}")
        if marcadas:
            print(f"episodic-sync: {sanear(slug)} · {len(marcadas)} tareas marcadas como históricas")
    consultar = getattr(adaptador, "estado_episodico", None)
    if callable(consultar):
        estado = consultar(cfg)
        if estado.get("rechazadas"):
            print(f"episodic-sync: {estado['rechazadas']} entregas que no se aceptan y siguen en la cola "
                  f"({sanear(estado.get('causa') or 'causa no reconocida')})")
        edad = estado.get("pendiente_mas_antiguo_s")
        if edad is not None:
            print(f"episodic-sync: entrega pendiente desde hace al menos {int(edad // 3600)} h")
        if estado.get("marcas_ilegibles") or estado.get("parcial"):
            print("episodic-sync: inspección parcial del estado local de entrega", file=sys.stderr)
    return 0


def _sincronizar(capturar, adaptador, cfg, episodios, sanear):
    politica = getattr(adaptador, "politica_captura", None)
    drenar = getattr(adaptador, "drenar_episodios", None)
    permiso = (politica(cfg) if callable(politica)
               else {"permitida": True, "detalle": None, "conciliar": False})
    detalle = permiso.get("detalle") if isinstance(permiso, dict) else None
    if (not isinstance(permiso, dict) or type(permiso.get("permitida")) is not bool
            or type(permiso.get("conciliar")) is not bool or "detalle" not in permiso
            or not (isinstance(detalle, str) or (detalle is None and permiso["permitida"]))):
        causa = f" ({sanear(detalle)})" if isinstance(detalle, str) and detalle else ""
        print(f"episodic-sync: política de captura incompleta o inválida{causa}. "
              "Los episodios nuevos quedan en local", file=sys.stderr)
        return 0

    if not permiso["permitida"]:
        print(f"episodic-sync: {sanear(detalle)}. Los episodios nuevos quedan en local",
              file=sys.stderr)
        if callable(drenar) and permiso["conciliar"]:
            drenar(cfg, solo_conciliar=True)
        return 0

    resultado = capturar(episodios, cfg)
    sin_enviar = dict(resultado.get("sin_enviar") or {})
    if callable(drenar):
        informe = drenar(cfg)
        if informe.get("motivo") or informe.get("detalle"):
            detalle = informe.get("detalle") or informe.get("remedio") or informe["motivo"]
            print(f"episodic-sync: entrega aplazada ({sanear(detalle)})", file=sys.stderr)
        for motivo, veces in (informe.get("cerrados_sin_enviar") or {}).items():
            sin_enviar[motivo] = sin_enviar.get(motivo, 0) + veces
    for motivo, veces in sin_enviar.items():
        print(f"episodic-sync: {veces} sesión(es) sin enviar: {sanear(motivo)}")
    fallos = resultado.get("fallos", [])
    print(f"episodic-sync: {len(resultado.get('encolados', []))} episodios preparados · "
          f"{len(fallos)} fallos de preparación")
    return 0 if resultado.get("ok", True) else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", required=True, help="id declarado en taxonomy.json → backends")
    parser.add_argument("--root", default=".", help="raíz del proyecto")
    parser.add_argument("--backends-dir", action="append", default=[], help="directorio adicional de adaptadores")
    modos = parser.add_mutually_exclusive_group()
    modos.add_argument("--dry-run", action="store_true", help="muestra los episodios locales disponibles")
    modos.add_argument("--status", action="store_true", help="informa del estado local y de cierres sin hito")
    modos.add_argument("--marcar-historico", action="store_true", dest="marcar_historico",
                       help="marca como históricas las tareas cerradas anteriores al registro de hitos (no toca el ledger)")
    parser.add_argument("--iniciativa", help="con --marcar-historico: solo esa iniciativa (nombre de su carpeta)")
    parser.add_argument("--verbose", action="store_true",
                        help="con --dry-run: título, extracto saneado y motivo del envío o del descarte de cada episodio")
    args = parser.parse_args(argv)
    if args.verbose and not args.dry_run:
        parser.error("--verbose solo se admite con --dry-run")
    if args.iniciativa and not args.marcar_historico:
        parser.error("--iniciativa solo se admite con --marcar-historico")
    raiz = Path(args.root).resolve()
    if args.iniciativa and (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", args.iniciativa)
                            or not (raiz / ROADMAP / args.iniciativa / "tasks.md").is_file()):
        parser.error(f"--iniciativa: no existe `docs/roadmap/{args.iniciativa}` con un `tasks.md`")
    sync = _cargar_sync()

    def cargar(ruta):
        return sync._cargar_por_ruta(ruta, f"episodic_sync_{Path(ruta).stem}")

    try:
        esquema = cargar(Path(sync.SHARED) / "knowledge-schema.py")
        backends = cargar(Path(sync.BACKENDS_DIR) / "__init__.py")
        taxonomia, _, _, errores = esquema.cargar_taxonomia(str(raiz))
        if errores:
            for error in errores:
                print(f"{error['fichero']}: {error['campo']}: {error['mensaje']}", file=sys.stderr)
            return 2
        declarado = (taxonomia.get("backends") or {}).get(args.backend)
        if declarado is None:
            print(f"episodic-sync: backend {args.backend} no declarado en taxonomy.json", file=sys.stderr)
            return 2
        if not declarado.get("enabled", True):
            print(f"episodic-sync: backend {args.backend} deshabilitado")
            return 0
        try:
            adaptador = backends.cargar_adaptador(declarado["type"], directorios=[sync.BACKENDS_DIR, *args.backends_dir])
        except backends.AdaptadorNoDisponible as error:
            print(f"episodic-sync: {sync._sanear_causa(error)}", file=sys.stderr)
            return 2
        capturar = getattr(adaptador, "capturar", None)
        if not callable(capturar):
            print(f"episodic-sync: el backend {args.backend} no captura episodios")
            return 0
        cfg = dict(declarado.get("config") or {}, _root=str(raiz))
        lector = cargar(Path(sync.SHARED) / "local-read.py")
        lint = cargar(Path(sync.SHARED) / "ledger-lint.py")
        if args.marcar_historico:
            return _marcar_historico(raiz, lector, lint, sync._sanear_causa, sync.SHARED, args.iniciativa)
        if args.status:
            return _informar_estado(raiz, cfg, adaptador, lector, lint, sync._sanear_causa)

        def cargar_relaciones():
            # Solo las categorias enrutadas a este backend aportan relaciones de memoria (fail-closed, CWE-200).
            enrutadas = {c.get("key") for c in taxonomia.get("categories") or []
                         if (c.get("routing") or {}).get(args.backend) in (True, "summary")}
            return (cargar(HERE / "episodic_relations.py"),
                    cargar(Path(sync.SHARED) / "knowledge-local.py")._frontmatter, enrutadas)

        def episodios(todos=False):
            if todos or cfg.get("journal", True):
                journal = cargar(Path(sync.SHARED) / "journal.py")
                yield from _sesiones(raiz, journal)
            if todos or cfg.get("hitos", True):
                yield from _hitos(raiz, lector, lint, relaciones=cargar_relaciones())

        if args.dry_run:
            sesiones = hitos = 0
            explicar = getattr(adaptador, "motivo_episodio", None) if args.verbose else None
            redactar = cargar(Path(sync.SHARED) / "redact.py").redactar if args.verbose else None
            # Con --verbose se listan también los episodios que un interruptor deja fuera, para explicar su descarte.
            for episodio in episodios(todos=args.verbose):
                sesiones += episodio["tipo"] == "sesion"
                hitos += episodio["tipo"] == "hito"
                if args.verbose:
                    print(_linea_verbosa(episodio, explicar, cfg, redactar))
            print(f"episodic-sync: {sesiones} entradas de sesión y {hitos} hitos disponibles")
            return 0
        return _sincronizar(capturar, adaptador, cfg, episodios(), sync._sanear_causa)
    except sync.KitCompartidoNoDisponible as error:
        print(f"episodic-sync: {sync._sanear_causa(error)}", file=sys.stderr)
        return 2
    except Exception as error:  # Un fallo del adaptador conserva las fuentes y los sobres.
        print(f"episodic-sync: falló la sincronización ({type(error).__name__})", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
