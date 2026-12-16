"""Canario de secretos: valores ficticios y búsqueda de su rastro en salidas y ficheros.

Una credencial real nunca debe aparecer fuera de su fichero privado. Los flujos
usan estos valores como credencial y `rastros` devuelve dónde quedó cada uno.
"""

import base64
import json
from pathlib import Path
from urllib.parse import quote

CANARIOS = {
    "clave": "canario-clave-mp_7f3a9c51d2e84b60",
    "token": "canario-token-mpo_c41e08b7a95d3f26",
    "code_verifier": "canario-code-verifier-9b1d5e7a3c2f4086-ab",
    "codigo_de_dispositivo": "canario-device-code-5e2a8d4c1b7f9063",
}


def variantes(valor):
    """El valor tal cual y sus codificaciones habituales (JSON, URL, base64)."""
    crudo = valor.encode("utf-8")
    return {
        crudo,
        json.dumps(valor)[1:-1].encode("utf-8"),
        quote(valor, safe="").encode("ascii"),
        base64.b64encode(crudo),
        base64.urlsafe_b64encode(crudo),
        base64.urlsafe_b64encode(crudo).rstrip(b"="),
    }


def rastros(valores, *, salidas=(), carpetas=(), excluir=()):
    """Lista dónde aparece algún valor (o su codificación): salidas y ficheros de las carpetas."""
    excluidos = {Path(e).resolve() for e in excluir}
    buscados = {variante for valor in valores for variante in variantes(valor)}
    hallazgos = []
    for nombre, contenido in salidas:
        datos = contenido if isinstance(contenido, bytes) else str(contenido).encode("utf-8", "replace")
        if any(variante in datos for variante in buscados):
            hallazgos.append(f"salida:{nombre}")
    for carpeta in carpetas:
        for ruta in sorted(Path(carpeta).rglob("*")):
            if not ruta.is_file() or ruta.resolve() in excluidos:
                continue
            datos = ruta.read_bytes()
            if any(variante in datos for variante in buscados):
                hallazgos.append(f"fichero:{ruta.name}")
    return hallazgos
