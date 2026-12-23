"""Arnés de integración bajo demanda contra una pila aislada de Kairos."""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from time import monotonic, sleep
from urllib.parse import urlsplit
from uuid import NAMESPACE_URL, uuid4, uuid5

# Consola Windows y tuberías (GOT-005).
for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001 — sin reconfigure, ya leído o None (capsys, pythonw)


ROOT = Path(__file__).resolve().parents[2]
REQUIRED_ENV = ("KAIROS_IT_URL", "KAIROS_IT_PROJECT", "KAIROS_IT_READ_KEY", "KAIROS_IT_WRITE_KEY")


class CheckFailed(Exception):
    def __init__(self, check, reason):
        super().__init__(reason)
        self.check = check


def private_key_dir(path):
    if os.name != "nt":
        path.mkdir(mode=0o700)
        return

    # Los ficheros heredarán esta ACL. El directorio aún no contiene claves. `icacls` tarda decenas de
    # milisegundos; PowerShell tardaba ~1 s en reposo y más de 10 s con la máquina cargada.
    path.mkdir()
    env = {name: value for name, value in os.environ.items() if not name.startswith("KAIROS_IT_")}
    quiet = {"env": env, "stdin": subprocess.DEVNULL, "capture_output": True, "check": True, "timeout": 30}
    # `whoami` escribe en la página OEM: solo se usa el SID (ASCII), así que un nombre con ü o É no debe romper.
    user = subprocess.run(["whoami", "/user", "/fo", "csv", "/nh"], encoding="utf-8", errors="replace", **quiet).stdout
    sid = user.strip().split(",")[-1].strip('"')
    if not sid.startswith("S-1-"):
        raise RuntimeError("no se pudo identificar al usuario actual")
    subprocess.run(["icacls", str(path), "/inheritance:r", "/grant:r", f"*{sid}:(OI)(CI)F"], **quiet)


def prepare_project(root, key_dir, base_url, project, keys, nonce, phase):
    private_key_dir(key_dir)
    config = {
        "base_url": base_url,
        "base_url_is_endpoint": urlsplit(base_url).path not in ("", "/"),
        "project_id": project,
        "allow_remote": os.environ.get("KAIROS_IT_ALLOW_REMOTE") == "1",
        "read": {"enabled": True},
    }
    for role, key in zip(("read", "write"), keys):
        path = key_dir / f"{role}.key"
        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as stream:
            stream.write(key.encode("utf-8"))
        config[f"{role}_key_file"] = str(path)

    taxonomy = root / ".claude/knowledge-services/taxonomy.json"
    taxonomy.parent.mkdir(parents=True)
    category = {"key": "DECISION", "folder": "adr", "min_evidence": "observation"}
    if phase == "publicacion":
        category["routing"] = {"integracion": True}
    if phase == "episodica":
        config["journal"] = True
    if phase == "hechos":
        config["hitos"] = True
    taxonomy.write_text(json.dumps({
        "version": 1,
        "categories": [category],
        "backends": {"integracion": {"type": "kairos", "enabled": True, "config": config}},
    }), encoding="utf-8")

    slug = f"kairos-it-{nonce}"
    fixture = root / "docs/knowledge/adr" / f"ADR-001-{slug}.md"
    fixture.parent.mkdir(parents=True)
    fixture.write_text(
        f"---\nid: ADR-001-{slug}\nslug: {slug}\ntitulo: Integración de lectura\n"
        "estado: aceptada\n---\n\n# Integración de lectura\n\nEntrada local del arnés.\n",
        encoding="utf-8",
    )
    return taxonomy, slug


def load_backend(root, taxonomy):
    sys.path.insert(0, str(ROOT / "skills/knowledge-services"))
    from backends import cargar_adaptador

    backend = json.loads(taxonomy.read_text(encoding="utf-8"))["backends"]["integracion"]
    return cargar_adaptador(backend["type"]), {**backend["config"], "_root": str(root)}


def check_read(root, taxonomy, query):
    adapter, config = load_backend(root, taxonomy)
    health = adapter.health(config)
    if health["estado"] == "error":
        raise CheckFailed("salud", health["detalle"])

    checked = 0
    for row in health["capacidades"]:
        # La política de captura ya se sondeó. La fase de lectura admite captura apagada.
        if row["nombre"] == "captura":
            continue
        if row["estado"] != "sano":
            raise CheckFailed(f"salud {row['nombre']}", row["detalle"])
        checked += 1

    reading = adapter.consultar(config, {"texto": query, "limit": 1})
    # Una consulta válida puede devolver cero resultados en un proyecto recién creado.
    if reading["motivo"] and (reading.get("motivo_semantico") or not reading["aciertos"]):
        raise CheckFailed("lectura", reading["motivo"])
    if reading.get("motivo_semantico"):
        print(f"kairos-it: capa semántica desactivada ({reading['motivo_semantico']})")
    return checked + 1


def prepare_approved(root, slug):
    relative = f"docs/knowledge/approved/adr/{slug}.md"
    approved = root / relative
    approved.parent.mkdir(parents=True)
    approved.write_bytes((f"---\nid: {slug}\nslug: {slug}\nversion: 1\nestado: aprobado\n"
                          "category: DECISION\ntitle: Integración de publicación\n"
                          "evidencia: observation\nfuentes:\n  - docs/integracion.md\n"
                          "---\n\nEntrada aprobada del arnés de publicación.\n").encode("utf-8"))
    operation = sha256(slug.encode("ascii")).hexdigest()
    receipt = root / "docs/knowledge/candidates/.curation/receipts" / f"{operation}.json"
    receipt.parent.mkdir(parents=True)
    receipt.write_text(json.dumps({"operation_id": operation, "status": "complete", "target": relative,
                                   "target_sha256": sha256(approved.read_bytes()).hexdigest()}), encoding="utf-8")
    return approved


def run_sync(root, script_name, check, *options, plazo=15):
    script = ROOT / "skills/knowledge-services/scripts" / script_name
    env = {name: value for name, value in os.environ.items() if not name.startswith("KAIROS_IT_")}
    result = subprocess.run([sys.executable, str(script), "--root", str(root), "--backend", "integracion", *options],
                            env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=plazo)
    if result.returncode:
        raise CheckFailed(check, f"{script_name} no pudo sincronizar la entrada de prueba")


def document_status(client, args):
    response = client.call_tool("document_status", args)
    if response.get("message") == "Error executing tool document_status: Resource not found":
        return None
    row = response.get("result", {}).get("structuredContent")
    if (not isinstance(row, dict) or row.get("project_id") != args["project_id"]
            or row.get("document_id") != args["document_id"]):
        raise CheckFailed("estado documental", "no se pudo leer el estado del documento de prueba")
    return row


def check_worker(client, args):
    deadline = monotonic() + 8
    while monotonic() < deadline:
        row = document_status(client, args)
        jobs = row.get("jobs") if row else None
        if not isinstance(jobs, list) or any(job.get("state") == "failed" for job in jobs):
            break
        if all(job.get("state") == "succeeded" for job in jobs):
            return
        sleep(0.2)
    raise CheckFailed("worker", "los trabajos documentales no se completaron")


def check_publication(root, taxonomy, slug):
    adapter, config = load_backend(root, taxonomy)
    project = config["project_id"]
    document_id = str(uuid5(NAMESPACE_URL, f"custom-agents:{project}/{slug}#g1"))
    args = {"project_id": project, "document_id": document_id}
    client, _ = adapter._cliente_escritura(config)
    if document_status(client, args) is not None:
        raise CheckFailed("nonce", "el documento de prueba ya existe, usa un nonce nuevo")
    approved = prepare_approved(root, slug)
    published = None
    try:
        run_sync(root, "knowledge-sync.py", "publicación", "--json")
        published = document_status(client, args)
        if not published or published.get("deleted") is not False or published.get("version") != 1:
            raise CheckFailed("publicación", "la primera sincronización no dejó un documento vigente en versión 1")
        run_sync(root, "knowledge-sync.py", "publicación", "--json")
        repeated = document_status(client, args)
        if not repeated or any(repeated.get(key) != published.get(key)
                               for key in ("version", "deleted", "source_sha256")):
            raise CheckFailed("idempotencia", "la segunda sincronización cambió el documento")
        verification = adapter.verify(config)
        if not verification["ok"]:
            raise CheckFailed("conciliación", verification.get("aviso") or "el manifiesto no coincide")
        worker = os.environ.get("KAIROS_IT_WORKER") == "1"
        if worker:
            check_worker(client, args)
    finally:
        approved.unlink()
        revoked = adapter.revoke(slug, config)
        row = document_status(client, args)
        if (not revoked["ok"] or (row is not None and row.get("deleted") is not True)
                or (published is not None and (row is None or row.get("version") != 2))):
            raise CheckFailed("limpieza", revoked.get("detalle") or "el documento de prueba sigue vigente")
    return 4 + worker


def debug_event(operation, client, event, *, response=None, **outcome):
    if os.environ.get("KAIROS_IT_DEBUG") != "1":
        return

    keys = [os.environ.get(name, "").strip() for name in REQUIRED_ENV[2:]]

    def safe_text(value):
        for key in sorted(keys, key=len, reverse=True):
            if key:
                value = value.replace(key, "[REDACTADO]")
        return value

    endpoint = None
    url = getattr(client, "_url", None)  # el cliente de kairos-mem no conoce la URL
    if url:
        parts = urlsplit(url)
        host = f"[{parts.hostname}]" if ":" in parts.hostname else parts.hostname
        port = parts.port if parts.port is not None else (443 if parts.scheme == "https" else 80)
        endpoint = safe_text(f"{parts.scheme}://{host}:{port}{parts.path or '/'}")
    fields = ("event_id", "project_id")
    trace = {"operation": operation, "endpoint": endpoint, **outcome,
             **{field: safe_text(event[field]) for field in fields}}
    if response is not None:
        if "http_status" in response:
            trace["http_status"] = response["http_status"]
        if "error" in response:
            trace["client_error"] = response["error"]
        row = response.get("result", {}).get("structuredContent")
        if isinstance(row, dict):
            summary = {"keys": sorted(safe_text(key) for key in row)}
            if type(row.get("found")) is bool:
                summary["found"] = row["found"]
            receipt = row.get("receipt")
            if isinstance(receipt, dict):
                summary["receipt"] = {field: safe_text(receipt[field]) for field in fields
                                      if isinstance(receipt.get(field), str)}
            trace["body"] = summary
    print(f"kairos-it[debug] {json.dumps(trace)}", file=sys.stderr, flush=True)


def read_event_status(client, event, *, deadline=None):
    args = {campo: event[campo] for campo in ("project_id", "event_id")}
    while True:
        response = client.call_tool("event_status", args)
        debug_event("event_status", client, args, response=response)
        row = response.get("result", {}).get("structuredContent")
        if not isinstance(row, dict):
            raise CheckFailed("estado episódico", "no se pudo consultar el evento de prueba")
        if row.get("found") is not False or "receipt" in row:
            break
        remaining = 0 if deadline is None else deadline - monotonic()
        if remaining <= 0:
            return None
        sleep(min(0.2, remaining))
    receipt, jobs = row.get("receipt"), row.get("jobs")
    if (not isinstance(receipt, dict) or receipt.get("status") != "accepted"
            or any(receipt.get(campo) != event[campo] for campo in ("event_id", "item_id", "version"))
            or not isinstance(jobs, list) or any(not isinstance(job, dict) for job in jobs)):
        raise CheckFailed("estado episódico", "recibo o lista de trabajos inválidos")
    return row


EVENT_STATUS_TIMEOUT = 8


def check_event_status(client, event, worker, deadline):
    while True:
        row = read_event_status(client, event, deadline=deadline)
        if row is None:
            raise CheckFailed("estado episódico", "el recibo del evento de prueba no apareció en el plazo")
        if any(job.get("state") == "failed" for job in row["jobs"]):
            raise CheckFailed("estado episódico", "falló un trabajo del evento de prueba")
        if not worker or row.get("complete") is True:
            return
        if monotonic() >= deadline:
            raise CheckFailed("worker", "los trabajos episódicos no se completaron")
        sleep(0.2)


def check_capture_delivery(root, adapter, config, client, event):
    # El proyecto temporal solo contiene el resumen de esta ejecución.
    queue = adapter._cola_episodica(root, config)
    delivery = adapter._motor_entrega()
    # Solo el dead-letter es un rechazo definitivo. Una respuesta perdida o un HTTP no clasificado
    # dejan el mismo estado local que una entrega aceptada cuyo recibo aún no es visible: eso lo
    # decide la espera del recibo, que además permite limpiar el evento si llegó a aplicarse.
    if delivery.outbox.estado(queue)["dead-letter"]:
        raise CheckFailed("captura episódica", "Kairos rechazó el resumen de prueba")


def cleanup_event(client, event, worker):
    tombstone = {**event, "event_id": str(uuid5(NAMESPACE_URL, f"{event['event_id']}:delete")),
                 "version": event["version"] + 1, "event_type": "delete",
                 # El contrato exige `title` y `content` en todo evento, también en `delete`.
                 "payload": {"title": "Limpieza de integración", "content": "", "validation_status": "observed"}}
    response = client.call_tool("remember", {"event": tombstone}, write=True)
    debug_event("remember", client, tombstone, response=response)
    if response.get("error") == "tool_error" or 400 <= response.get("http_status", 0) < 500:
        raise CheckFailed("limpieza", "Kairos rechazó la lápida del evento de prueba")
    # Si el envío pierde la respuesta, el recibo de la lápida confirma la limpieza.
    check_event_status(client, tombstone, worker, monotonic() + EVENT_STATUS_TIMEOUT)


def check_episodes(root, taxonomy, slug):
    adapter, config = load_backend(root, taxonomy)
    policy = adapter.politica_captura(config)
    if not policy["permitida"]:
        raise CheckFailed("requisito", "capture_mode debe ser summary o full y la clave debe tener permiso de escritura. "
                          + (policy["detalle"] or ""))
    journal = root / "docs/knowledge/journal" / f"{slug}.md"
    journal.parent.mkdir(parents=True)
    fecha = datetime.now(timezone.utc).isoformat()
    entrada = sha256(slug.encode("ascii")).hexdigest()
    journal.write_text(
        f"---\nfecha: {fecha}\nsession_id: {slug}\ncaptura_hasta: {entrada}\n"
        "resumen: Resumen de integración episódica.\n---\n",
        encoding="utf-8",
    )
    client, _ = adapter._cliente_escritura(config)
    proyecto = config["project_id"]
    event_id, item_id = adapter._identidades_episodicas({"session_id": slug, "id_entrada": entrada}, proyecto, True)
    event = {"project_id": proyecto, "event_id": event_id, "item_id": item_id, "version": 1,
             "session_id": slug, "agent_id": "custom-agents", "occurred_at": fecha, "generate": False}
    if read_event_status(client, event) is not None:
        raise CheckFailed("nonce", "el evento de prueba ya existe, usa un nonce nuevo")
    worker = os.environ.get("KAIROS_IT_WORKER") == "1"
    deadline = None
    capture_failed = True
    try:
        try:
            run_sync(root, "episodic-sync.py", "captura episódica")
        except (CheckFailed, OSError, subprocess.TimeoutExpired) as error:
            debug_event("episodic-sync", client, event, client_error=type(error).__name__)
            raise
        # El subproceso solo expone aquí el resultado de su ejecución.
        debug_event("episodic-sync", client, event, exit_code=0)
        check_capture_delivery(root, adapter, config, client, event)
        deadline = monotonic() + EVENT_STATUS_TIMEOUT
        check_event_status(client, event, worker, deadline)
        capture_failed = False
    finally:
        try:
            if read_event_status(client, event, deadline=deadline) is not None:
                cleanup_event(client, event, worker)
        except Exception as error:
            if not capture_failed:
                raise
            # El fallo de la captura es el que se informa; la limpieza fallida se avisa aparte.
            print(f"kairos-it: AVISO limpieza: no se pudo retirar el evento de prueba ({type(error).__name__}); "
                  "puede seguir vigente en el proyecto", file=sys.stderr)
            debug_event("limpieza", client, event, client_error=type(error).__name__)
    return 3 + worker


def check_hechos(root, taxonomy, slug):
    """Un hito con relaciones llega como `facts` aceptados por Kairos (contrato de los hechos, CA-70).

    Comprueba la entrega y el recibo del evento. Leer los hechos en la proyeccion temporal exige el servidor con
    `temporal_projection`: sin ese dato la fase se queda en el contrato de entrada y lo dice."""
    adapter, config = load_backend(root, taxonomy)
    policy = adapter.politica_captura(config)
    if not policy["permitida"]:
        raise CheckFailed("requisito", "capture_mode debe ser summary o full y la clave debe tener permiso de escritura. "
                          + (policy["detalle"] or ""))
    fecha = datetime.now(timezone.utc).isoformat()
    ini = slug
    evidencia = f"### T-01 — Tarea de integracion {slug}"
    hito = {"tipo": "hito", "slug": slug, "origen": "tarea", "tarea": "T-01", "estado": "completado",
            "ocurrencia": 1, "fecha": fecha, "title": "Tarea de integracion", "content": "Hito de prueba con relaciones.",
            "relaciones": [
                {"sujeto": ini, "predicado": "tiene_tarea", "objeto": f"{ini}#T-01", "evidencia": evidencia},
                {"sujeto": f"{ini}#T-01", "predicado": "toca", "objeto": "skills/prueba/pieza.py",
                 "evidencia": "- **Archivos**: `skills/prueba/pieza.py`"}]}
    client, _ = adapter._cliente_escritura(config)
    proyecto = config["project_id"]
    event_id, item_id = adapter._identidades_episodicas(hito, proyecto, False)
    event = {"project_id": proyecto, "event_id": event_id, "item_id": item_id, "version": 1,
             "session_id": item_id, "agent_id": "custom-agents", "occurred_at": fecha, "generate": False}
    if read_event_status(client, event) is not None:
        raise CheckFailed("nonce", "el evento de prueba ya existe, usa un nonce nuevo")
    worker = os.environ.get("KAIROS_IT_WORKER") == "1"
    deadline = None
    try:
        resultado = adapter.capturar([hito], config)
        if not resultado["ok"]:
            raise CheckFailed("hechos", "el adaptador no pudo preparar el hito con relaciones")
        adapter.drenar_episodios(config)
        check_capture_delivery(root, adapter, config, client, event)
        deadline = monotonic() + EVENT_STATUS_TIMEOUT
        check_event_status(client, event, worker, deadline)
    finally:
        try:
            if read_event_status(client, event, deadline=deadline) is not None:
                cleanup_event(client, event, worker)
        except Exception as error:
            print(f"kairos-it: AVISO limpieza: no se pudo retirar el evento de prueba ({type(error).__name__})",
                  file=sys.stderr)
    print("kairos-it: AVISO hechos: entrega verificada; la lectura de la proyeccion exige `temporal_projection` "
          "y no se comprueba aqui", file=sys.stderr)
    return 2


def check_contracts(url, read_key):
    """Compara `/v1/auth/me` y el sobre de error de la pila con las fixtures congeladas."""
    from importlib.util import module_from_spec, spec_from_file_location
    shared = ROOT / "agent-kits/shared/mcp-client.py"
    spec = spec_from_file_location("kairos_it_mcp_client", shared)
    client = module_from_spec(spec)
    spec.loader.exec_module(client)
    sys.path.insert(0, str(ROOT / "skills/knowledge-services/scripts"))
    from fixtures.kairos_contract import contrato

    parts = urlsplit(url)
    origin = f"{parts.scheme}://{parts.netloc}"
    remote = os.environ.get("KAIROS_IT_ALLOW_REMOTE") == "1"

    def ask(key):
        return client.http_request(f"{origin}/v1/auth/me", method="GET", allow_remote=remote,
                                   headers={"Authorization": f"Bearer {key}", "Accept": "application/json"})

    def body(response, check):
        if response.get("status") not in (200, 401) and "http_status" not in response:
            raise CheckFailed(check, f"la petición no obtuvo respuesta ({response.get('error', 'sin detalle')})")
        try:
            return json.loads(response.get("body", b"")) if response.get("body") else None
        except ValueError:
            raise CheckFailed(check, "el cuerpo no es JSON") from None

    identity = ask(read_key)
    if identity.get("status") != 200:
        raise CheckFailed("contrato identidad", f"GET /v1/auth/me no respondió 200 ({identity.get('http_status', identity.get('status'))})")
    try:
        contrato.validar_identidad(body(identity, "contrato identidad"))
    except contrato.ContratoInvalido as error:
        raise CheckFailed("contrato identidad", str(error)) from None

    rejected = ask("mp_clave-invalida-del-arnes")
    status = rejected.get("http_status", rejected.get("status"))
    if status != 401:
        raise CheckFailed("contrato error", f"una clave inválida debía dar 401 y dio {status}")
    try:
        contrato.validar_error(401, body({**rejected, "status": 401}, "contrato error"), rejected.get("headers"))
    except contrato.ContratoInvalido as error:
        raise CheckFailed("contrato error", str(error)) from None
    return 2


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog=(
        "Configura KAIROS_IT_URL (origen para /mcp/ o URL completa del endpoint MCP), "
        "KAIROS_IT_PROJECT, KAIROS_IT_READ_KEY y "
        "KAIROS_IT_WRITE_KEY. Para un host público usa HTTPS y KAIROS_IT_ALLOW_REMOTE=1. "
        "En Windows usa KAIROS_IT_URL=http://127.0.0.1:<puerto> para el proxy local. "
        "Con localhost se intenta ::1 primero, lo que puede sumar unos 2 s por conexión "
        "y agotar el plazo de lectura de 5 s. "
        "Las fases que escriben eventos requieren capture_mode summary o full configurado "
        "por un admin y permisos del dueño de la clave de escritura. "
        "Declara el worker en marcha con KAIROS_IT_WORKER=1. "
        "La fase delegacion usa KAIROS_IT_URL, KAIROS_IT_PROJECT, KAIROS_IT_MEM_BIN (ruta del CLI kairos-mem) y "
        "KAIROS_IT_MEM_KEY_FILE (fichero con la credencial) en lugar de las claves; borra sus eventos con una lápida. "
        "Sale con 3 si nada falla pero algo queda sin comprobar."
    ))
    checks = {"lectura": check_read, "publicacion": check_publication, "episodica": check_episodes, "hechos": check_hechos}
    parser.add_argument("--fase", choices=(*checks, "contratos", "delegacion", "todo"), required=True)
    phase = parser.parse_args().fase
    if phase == "delegacion":
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import kairos_delegacion
        if not all(os.environ.get(name, "").strip() for name in kairos_delegacion.ENV_DELEGACION):
            print("kairos-it: OMITIDO (faltan KAIROS_IT_* de la fase delegacion)")
            return 0
        nonce = os.environ.get("KAIROS_IT_NONCE") or uuid4().hex
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", nonce):
            print("kairos-it: FALLO requisito: KAIROS_IT_NONCE no es válido")
            return 1
        print(f"kairos-it: nonce={nonce}", flush=True)
        return kairos_delegacion.fase_delegacion(sys.modules[__name__], nonce)

    url, project, read_key, write_key = (os.environ.get(name, "").strip() for name in REQUIRED_ENV)
    if not all((url, project, read_key, write_key)):
        print("kairos-it: OMITIDO (faltan KAIROS_IT_*)")
        return 0

    keys = (read_key, write_key)
    if phase == "contratos":
        try:
            checked = check_contracts(url, read_key)
        except CheckFailed as error:
            reason = re.sub("|".join(map(re.escape, sorted(keys, key=len, reverse=True))), "[REDACTADO]", str(error))
            print(f"kairos-it: FALLO {error.check}: {' '.join(reason.split())}")
            return 1
        except Exception:
            print("kairos-it: FALLO arnés: no se pudo ejecutar la fase contratos")
            return 1
        print(f"kairos-it: OK {checked} comprobaciones")
        return 0
    nonce = os.environ.get("KAIROS_IT_NONCE") or uuid4().hex
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", nonce) or any(key in nonce for key in keys):
        print("kairos-it: FALLO requisito: KAIROS_IT_NONCE no es válido")
        return 1
    print(f"kairos-it: nonce={nonce}", flush=True)

    phases = ("lectura", "publicacion", "episodica") if phase == "todo" else (phase,)  # `hechos` se pide por separado
    checked = 0
    for current in phases:
        prefix = f"{current} " if phase == "todo" else ""
        try:
            with tempfile.TemporaryDirectory(prefix="kairos-it-") as temp:
                root = Path(temp) / "project"
                taxonomy, query = prepare_project(root, Path(temp) / "keys", url, project, keys, nonce, current)
                checked += checks[current](root, taxonomy, query)
        except CheckFailed as error:
            reason = re.sub("|".join(map(re.escape, sorted(keys, key=len, reverse=True))), "[REDACTADO]", str(error))
            print(f"kairos-it: FALLO {prefix}{error.check}: {' '.join(reason.split())}")
            return 1
        except Exception:
            # Las excepciones de configuración o E/S pueden incluir valores privados.
            print(f"kairos-it: FALLO {prefix}arnés: no se pudo preparar, ejecutar o limpiar el proyecto temporal")
            return 1

    print(f"kairos-it: OK {checked} comprobaciones")
    return 0


if __name__ == "__main__":
    sys.exit(main())
