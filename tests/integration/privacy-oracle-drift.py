#!/usr/bin/env python3
"""privacy-oracle-drift.py — ¿sigue al día la copia vendorizada del comprobador de privacidad del servidor?

Las pruebas de `redactar_para` (agent-kits/shared/test_redact_para.py) usan como oráculo una copia
entera del `privacy.py` del servidor de memoria, fijada a un commit y con su sha256 en
`agent-kits/shared/fixtures/redaction-server-copy.json`. Esta comprobación, opcional, fuera de CI y
sin red, compara ese sha256 con el del fichero actual de un checkout local del servidor:

    KAIROS_REPO_DIR=<checkout del repo del servidor> python tests/integration/privacy-oracle-drift.py

Salida (una línea) y código:
    privacy-oracle-drift: OMITIDO …   exit 0  sin KAIROS_REPO_DIR
    privacy-oracle-drift: OK …        exit 0  mismo sha256 (finales de línea normalizados a LF)
    privacy-oracle-drift: DERIVA …    exit 1  el servidor cambió: revisa sus patrones nuevos, vuelve a
                                              vendorizar el fichero entero y actualiza commit y sha256
    privacy-oracle-drift: ERROR …     exit 2  la ruta no tiene el fichero o la ficha no se puede leer
"""
import hashlib
import json
import os
import sys

# Consola Windows (cp1252) o tuberías: reconfigurar ANTES de leer o imprimir nada (GOT-005).
for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001 — sin reconfigure, ya leído o None (capsys, pythonw)

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FICHA = os.path.join(RAIZ, "agent-kits", "shared", "fixtures", "redaction-server-copy.json")
RUTA_EN_EL_SERVIDOR = ("server", "memory_platform", "privacy.py")
PREFIJO = "privacy-oracle-drift:"


def sha256_lf(ruta):
    """sha256 de los bytes con CRLF → LF: un checkout Windows no cuenta como deriva."""
    with open(ruta, "rb") as fh:
        return hashlib.sha256(fh.read().replace(b"\r\n", b"\n")).hexdigest()


def main():
    repo = os.environ.get("KAIROS_REPO_DIR", "").strip()
    if not repo:
        print(f"{PREFIJO} OMITIDO sin KAIROS_REPO_DIR (ruta local del repositorio); no se comprobó la copia vendorizada")
        return 0
    try:
        with open(FICHA, encoding="utf-8") as fh:
            ficha = json.load(fh)
        vendorizado, commit = ficha["sha256"], ficha["commit"]
    except (OSError, ValueError, KeyError) as exc:
        print(f"{PREFIJO} ERROR no se puede leer la ficha de la copia vendorizada: {exc}")
        return 2
    actual_ruta = os.path.join(repo, *RUTA_EN_EL_SERVIDOR)
    if not os.path.isfile(actual_ruta):
        print(f"{PREFIJO} ERROR no existe {'/'.join(RUTA_EN_EL_SERVIDOR)} bajo KAIROS_REPO_DIR")
        return 2
    actual = sha256_lf(actual_ruta)
    if actual == vendorizado:
        print(f"{PREFIJO} OK la copia vendorizada (commit {commit[:12]}) coincide: sha256 {actual}")
        return 0
    print(f"{PREFIJO} DERIVA el comprobador del servidor cambió: vendorizado {vendorizado} (commit {commit[:12]}), "
          f"actual {actual}. Revisa sus patrones nuevos, vuelve a vendorizarlo entero y actualiza commit y sha256")
    return 1


if __name__ == "__main__":
    sys.exit(main())
