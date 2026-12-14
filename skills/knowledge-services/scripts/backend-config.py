#!/usr/bin/env python3
"""Describe y valida la configuración local de un adaptador de knowledge-services."""

import argparse
import importlib.util
import json
import sys
from pathlib import Path

# Consola Windows o tuberías (GOT-005).
for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001 — sin reconfigure, ya leído o None (capsys, pythonw)


BACKENDS = Path(__file__).resolve().parents[1] / "backends"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--type", required=True, help="Tipo de adaptador declarado en la taxonomía")
    parser.add_argument("--root", type=Path, default=Path("."), help="Raíz del proyecto")
    parser.add_argument("--backends-dir", type=Path, action="append", default=[])
    modo = parser.add_mutually_exclusive_group()
    modo.add_argument("--campos", action="store_true", help="Lista de campos en JSON")
    modo.add_argument("--validar", choices=["-"], help="Valida un objeto JSON recibido por stdin")
    args = parser.parse_args(argv)

    spec = importlib.util.spec_from_file_location("ks_backends_init", BACKENDS / "__init__.py")
    backends = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(backends)
    try:
        adaptador = backends.cargar_adaptador(args.type, directorios=[BACKENDS, *args.backends_dir])
    except backends.AdaptadorNoDisponible as error:
        print(error, file=sys.stderr)
        return 1

    listar = args.validar is None
    nombre = "campos_config" if listar else "validar_config"
    funcion = getattr(adaptador, nombre, None)
    if not callable(funcion):
        print(f"El adaptador no declara `{nombre}`.", file=sys.stderr)
        return 1

    if listar:
        print(json.dumps(funcion(), ensure_ascii=False, indent=2))
        return 0

    try:
        cfg = json.load(sys.stdin)
    except (OSError, ValueError, RecursionError):
        print("`config` debe ser un objeto JSON válido en stdin.", file=sys.stderr)
        return 1
    if not isinstance(cfg, dict):
        print("`config` debe ser un objeto JSON.", file=sys.stderr)
        return 1
    try:
        raiz = args.root.resolve(strict=True)
        if not raiz.is_dir():
            raise ValueError
    except (OSError, RuntimeError, ValueError):
        print("`root` debe ser un directorio de proyecto existente.", file=sys.stderr)
        return 1
    errores = funcion(cfg, raiz)
    for error in errores:
        print(error, file=sys.stderr)
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
