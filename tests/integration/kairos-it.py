"""Arnés de integración bajo demanda contra una pila aislada de Kairos."""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from uuid import uuid4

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

    # Los ficheros heredarán esta ACL. El directorio aún no contiene claves.
    path.mkdir()
    env = {name: value for name, value in os.environ.items() if not name.startswith("KAIROS_IT_")}
    env["KAIROS_KEY_DIR"] = str(path)
    subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", """
        $ErrorActionPreference = 'Stop'
        $user = [Security.Principal.WindowsIdentity]::GetCurrent().User
        $acl = New-Object Security.AccessControl.DirectorySecurity
        $acl.SetAccessRuleProtection($true, $false)
        $rule = [Security.AccessControl.FileSystemAccessRule]::new(
            $user, 'FullControl', 'ContainerInherit,ObjectInherit', 'None', 'Allow')
        $acl.AddAccessRule($rule)
        [IO.DirectoryInfo]::new($env:KAIROS_KEY_DIR).SetAccessControl($acl)
        """], env=env, stdin=subprocess.DEVNULL, capture_output=True, check=True, timeout=10,
    )


def prepare_project(root, key_dir, base_url, project, keys, nonce):
    private_key_dir(key_dir)
    config = {
        "base_url": base_url,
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
    taxonomy.write_text(json.dumps({
        "version": 1,
        "categories": [{"key": "DECISION", "folder": "adr", "min_evidence": "observation"}],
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


def check_read(root, taxonomy, query):
    sys.path.insert(0, str(ROOT / "skills/knowledge-services"))
    from backends import cargar_adaptador

    backend = json.loads(taxonomy.read_text(encoding="utf-8"))["backends"]["integracion"]
    adapter = cargar_adaptador(backend["type"])
    config = {**backend["config"], "_root": str(root)}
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
    if reading["motivo"] and not reading["aciertos"]:
        raise CheckFailed("lectura", reading["motivo"])
    return checked + 1


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog=(
        "Configura KAIROS_IT_URL (base MCP), KAIROS_IT_PROJECT, KAIROS_IT_READ_KEY y "
        "KAIROS_IT_WRITE_KEY. Para un host público usa HTTPS y KAIROS_IT_ALLOW_REMOTE=1. "
        "Las fases que escriben eventos requieren capture_mode summary o full configurado "
        "por un admin y permisos del dueño de la clave de escritura. "
        "Declara el worker en marcha con KAIROS_IT_WORKER=1."
    ))
    parser.add_argument("--fase", choices=("lectura",), required=True)
    parser.parse_args()

    url, project, read_key, write_key = (os.environ.get(name, "").strip() for name in REQUIRED_ENV)
    if not all((url, project, read_key, write_key)):
        print("kairos-it: OMITIDO (faltan KAIROS_IT_*)")
        return 0

    keys = (read_key, write_key)
    nonce = os.environ.get("KAIROS_IT_NONCE") or uuid4().hex
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", nonce) or any(key in nonce for key in keys):
        print("kairos-it: FALLO requisito: KAIROS_IT_NONCE no es válido")
        return 1
    print(f"kairos-it: nonce={nonce}", flush=True)

    try:
        with tempfile.TemporaryDirectory(prefix="kairos-it-") as temp:
            root = Path(temp) / "project"
            taxonomy, query = prepare_project(root, Path(temp) / "keys", url, project, keys, nonce)
            checked = check_read(root, taxonomy, query)
    except CheckFailed as error:
        reason = re.sub("|".join(map(re.escape, sorted(keys, key=len, reverse=True))), "[REDACTADO]", str(error))
        print(f"kairos-it: FALLO {error.check}: {' '.join(reason.split())}")
        return 1
    except Exception:
        # Las excepciones de configuración o E/S pueden incluir valores privados.
        print("kairos-it: FALLO arnés: no se pudo preparar, ejecutar o limpiar el proyecto temporal")
        return 1

    print(f"kairos-it: OK {checked} comprobaciones")
    return 0


if __name__ == "__main__":
    sys.exit(main())
