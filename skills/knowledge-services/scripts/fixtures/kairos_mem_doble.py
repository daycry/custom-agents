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


_GUION_CLI = """import fs from 'node:fs';
const a = process.argv.slice(2);
const cfg = JSON.parse(fs.readFileSync(process.env.KAIROS_DOBLE_CFG, 'utf8'));
let stdin = '';
try { stdin = fs.readFileSync(0, 'utf8'); } catch (e) { stdin = ''; }
fs.appendFileSync(cfg.registro, JSON.stringify({argv: a, stdin}) + '\\n');
const clave = a[0] === 'call' ? 'call:' + a[1] : a[0];
const r = cfg.respuestas[clave] || cfg.respuestas['*'] || {exit: 0, stdout: {}};
if (r.stderr) process.stderr.write(r.stderr);
if (r.colgar) { setTimeout(() => {}, 60000); } else {
  process.stdout.write(typeof r.stdout === 'string' ? r.stdout : JSON.stringify(r.stdout));
  process.exit(r.exit);
}
"""
VERSION_OK = {"exit": 0, "stdout": {"version": "1.0.0", "contract": "1", "contracts": {"cli": "1", "memory": "1"}}}


def error_cli(codigo, salida, **campos):
    """Respuesta de error del contrato CLI v1: JSON por stdout y el exit fijo de `codigo`."""
    return {"exit": salida, "stdout": {"error": {"code": codigo, "message": "Mensaje saneado", **campos}}}


def crear_doble_cli(carpeta, respuestas):
    """Doble `.mjs` que registra argv y stdin y responde por `call:<herramienta>`, `status`, `version` o `*`.

    Devuelve (ruta, registro, entorno): el entorno fija KAIROS_MEM_BIN y KAIROS_DOBLE_CFG."""
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / "kairos-mem.mjs"
    ruta.write_text(_GUION_CLI, encoding="utf-8")
    registro = carpeta / "llamadas.jsonl"
    registro.write_text("", encoding="utf-8")
    cfg = carpeta / "doble.json"
    cfg.write_text(json.dumps({"registro": str(registro), "respuestas": {"version": VERSION_OK, **respuestas}}),
                   encoding="utf-8")
    return ruta, registro, {"KAIROS_MEM_BIN": str(ruta), "KAIROS_DOBLE_CFG": str(cfg)}


def llamadas(registro):
    return [json.loads(linea) for linea in Path(registro).read_text(encoding="utf-8").splitlines() if linea]
