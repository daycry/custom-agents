"""Doble local de la CLI kairos-mem: sus respuestas se validan contra el contrato CLI v1 copiado de kairos-mem.

Una respuesta que incumple el contrato a propósito lo declara con `fuera_de_contrato`."""
import json
import stat
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kairos_mem_contrato as contrato  # noqa: E402

# Valido como CommonJS y como ES module: solo usa `process`.
_GUION = """const a = process.argv.slice(2);
const respuesta = %s;
if (a[0] === 'version' && a.includes('--json')) { process.stdout.write(JSON.stringify(respuesta.stdout)); process.exit(respuesta.exit); }
process.stdout.write(JSON.stringify({error: {code: 'usage', message: 'unknown command'}})); process.exit(64);
"""


def crear_doble(carpeta, nombre="kairos-mem.mjs", contracts=None, salida=0, cuerpo=None, fuera_de_contrato=False):
    """Crea un ejecutable de Node que responde `version --json`; devuelve su ruta."""
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    if cuerpo is None:
        cuerpo = {"version": "1.0.0", "contract": "1"}
        if contracts is not None:
            cuerpo["contracts"] = contracts
    if not fuera_de_contrato:
        contrato.validar_respuesta("version", salida, cuerpo)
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
const enLinea = a.includes('--online') ? cfg.respuestas[clave + ' --online'] : null;
const sinPreparar = {exit: 64, stdout: {error: {code: 'usage', message: 'no response prepared'}}};
const r = enLinea || cfg.respuestas[clave] || (a[0] === 'call' && cfg.respuestas['*']) || sinPreparar;
if (r.stderr) process.stderr.write(r.stderr);
if (r.tardar_ms) await new Promise((listo) => setTimeout(listo, r.tardar_ms));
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
    """Doble `.mjs` que registra argv y stdin y responde por `call:<herramienta>`, `status`, `status --online`,
    `version` o `*` (cualquier `call`). Lo no preparado contesta `usage` (64).

    Devuelve (ruta, registro, entorno): el entorno fija KAIROS_MEM_BIN y KAIROS_DOBLE_CFG."""
    for clave, respuesta in respuestas.items():
        if not respuesta.get("fuera_de_contrato"):
            orden = "call" if clave == "*" else clave.split(":")[0].split()[0]
            contrato.validar_respuesta(orden, respuesta["exit"], respuesta["stdout"])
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
