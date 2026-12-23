"""Contrato CLI v1 de kairos-mem copiado de su repositorio y validador mínimo de sus esquemas, sin dependencias.

Para repetir la copia con otra versión, desde la raíz del repo y con un clon de kairos-mem:
`python skills/knowledge-services/scripts/fixtures/kairos_mem_contrato.py <clon> <commit> <etiqueta>`.
El README del contrato no se copia: cita rutas de su repositorio. Reescribe la carpeta y PROCEDENCIA.json, el único sitio que guarda el commit de origen."""
import json
import re
import shutil
import sys
from datetime import datetime
from hashlib import sha256
from pathlib import Path

CARPETA = Path(__file__).with_name("kairos_mem_cli_v1")
_ANOTACIONES = {"$schema", "$id", "title", "description"}
_TIPOS = {"object": dict, "array": list, "string": str, "boolean": bool, "integer": int, "number": (int, float),
          "null": type(None)}


class FueraDeContrato(ValueError):
    """La respuesta no cumple el contrato CLI v1."""


def huellas(carpeta):
    return {ruta.relative_to(carpeta).as_posix(): sha256(ruta.read_bytes()).hexdigest()
            for ruta in sorted(carpeta.rglob("*.json")) if ruta.name != "PROCEDENCIA.json"}


def copiar(clon, commit, etiqueta, destino=CARPETA):
    """Sustituye la copia por `contracts/cli/v1` de `clon`, byte a byte, y anota de dónde sale."""
    origen = Path(clon) / "contracts" / "cli" / "v1"
    huellas_origen = huellas(origen)
    if "status.schema.json" not in huellas_origen:
        raise SystemExit("La carpeta indicada no contiene contracts/cli/v1")
    shutil.rmtree(destino, ignore_errors=True)
    for nombre in huellas_origen:
        (destino / nombre).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(origen / nombre, destino / nombre)
    ficha = {"origen": "https://github.com/daycry/kairos-mem", "ruta": "contracts/cli/v1", "commit": commit,
             "etiqueta": etiqueta,
             "version": json.loads((Path(clon) / "package.json").read_text(encoding="utf-8"))["version"],
             "sha256": huellas_origen}
    (destino / "PROCEDENCIA.json").write_bytes((json.dumps(ficha, indent=2) + "\n").encode("utf-8"))


def cargar(nombre):
    return json.loads((CARPETA / nombre).read_text(encoding="utf-8"))


def ejemplos():
    return {ruta.stem: json.loads(ruta.read_text(encoding="utf-8")) for ruta in sorted((CARPETA / "examples").glob("*.json"))}


def _es(valor, tipo):
    return isinstance(valor, _TIPOS[tipo]) and (tipo == "boolean" or not isinstance(valor, bool))


def _exigir(condicion, donde, motivo):
    if not condicion:
        raise FueraDeContrato(f"{donde}: {motivo}")


def validar(esquema, valor, donde="stdout"):
    """Falla con FueraDeContrato si `valor` no cumple `esquema`, y también ante una palabra clave que no entiende."""
    for clave, regla in esquema.items():
        if clave in _ANOTACIONES:
            continue
        if clave == "type":
            tipos = regla if isinstance(regla, list) else [regla]
            _exigir(any(_es(valor, tipo) for tipo in tipos), donde, f"debe ser {' o '.join(tipos)}")
        elif clave == "enum":
            _exigir(valor in regla, donde, f"{valor!r} no está en {regla}")
        elif clave == "const":
            _exigir(valor == regla, donde, f"debe ser {regla!r}")
        elif clave == "required":
            ausentes = [campo for campo in regla if campo not in valor] if isinstance(valor, dict) else []
            _exigir(not ausentes, donde, f"faltan {ausentes}")
        elif clave == "properties":
            for campo, interior in regla.items():
                if isinstance(valor, dict) and campo in valor:
                    validar(interior, valor[campo], f"{donde}.{campo}")
        elif clave == "additionalProperties":
            extra = [c for c in valor if c not in esquema.get("properties", {})] if isinstance(valor, dict) else []
            _exigir(regla is not False or not extra, donde, f"sobran {extra}")
            if isinstance(regla, dict):
                for campo in extra:
                    validar(regla, valor[campo], f"{donde}.{campo}")
        elif clave == "items":
            for n, item in enumerate(valor if isinstance(valor, list) else []):
                validar(regla, item, f"{donde}[{n}]")
        elif clave == "pattern":
            _exigir(not isinstance(valor, str) or re.search(regla, valor), donde, f"no cumple {regla}")
        elif clave == "minLength":
            _exigir(not isinstance(valor, str) or len(valor) >= regla, donde, "es demasiado corto")
        elif clave in ("minimum", "maximum"):
            numero = _es(valor, "number")
            _exigir(not numero or (valor >= regla if clave == "minimum" else valor <= regla), donde, f"{clave} {regla}")
        elif clave == "format" and regla == "date-time":
            if isinstance(valor, str):
                try:
                    zona = datetime.fromisoformat(valor.replace("Z", "+00:00")).tzinfo
                except ValueError:
                    zona = None
                _exigir(zona is not None, donde, "no es una fecha con zona horaria")
        else:
            raise FueraDeContrato(f"{donde}: el validador no entiende `{clave}`")


def validar_respuesta(orden, salida, stdout):
    """Comprueba una respuesta de `orden` (`version`, `status`, `call` o `token`) con su código de salida."""
    if salida == 0:
        validar(cargar({"call": "call-result"}.get(orden, orden) + ".schema.json"), stdout)
        return
    validar(cargar("error.schema.json"), stdout)
    esperada = cargar("exit-codes.json")["errors"][stdout["error"]["code"]]
    _exigir(salida == esperada, "exit", f"{salida} no es la salida de `{stdout['error']['code']}` ({esperada})")


if __name__ == "__main__":
    copiar(*sys.argv[1:4])
