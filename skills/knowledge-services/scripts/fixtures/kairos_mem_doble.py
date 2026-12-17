"""Doble local de la CLI kairos-mem que sigue el contrato CLI v1 (stdout JSON, códigos de salida)."""
import json
import stat
from pathlib import Path

# Valido como CommonJS y como ES module: solo usa `process`.
_GUION = """const a = process.argv.slice(2);
const respuesta = %s;
if (a[0] === 'version' && a.includes('--json')) { process.stdout.write(JSON.stringify(respuesta.stdout)); process.exit(respuesta.exit); }
process.stdout.write(JSON.stringify({error: 'usage'})); process.exit(64);
"""


def crear_doble(carpeta, nombre="kairos-mem.mjs", contracts=None, salida=0, cuerpo=None):
    """Crea un ejecutable de Node que responde `version --json`; devuelve su ruta."""
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    if cuerpo is None:
        cuerpo = {"version": "1.0.0", "contract": "1"}
        if contracts is not None:
            cuerpo["contracts"] = contracts
    ruta = carpeta / nombre
    ruta.write_text(_GUION % json.dumps({"stdout": cuerpo, "exit": salida}), encoding="utf-8")
    ruta.chmod(ruta.stat().st_mode | stat.S_IXUSR)
    return ruta
