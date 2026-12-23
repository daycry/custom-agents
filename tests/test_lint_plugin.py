#!/usr/bin/env python3
"""Tests de lint_plugin.py con fixtures sintéticas. Ejecuta: python tests/test_lint_plugin.py"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "scripts", "lint_plugin.py")

AGENT_OK = """---
name: {name}
description: Hace algo útil. Úsalo cuando el usuario diga "haz X".
model: sonnet
effort: medium
tools: Read, Grep, Glob, Bash, Write, Edit
dependencies:
  skills:
    - my-skill
  kits:
    - agent-kits/my-kit
  agents: []
---
# {name}
Cuerpo del agente.
"""


def make_plugin(tmp, agents):
    """agents: dict name -> frontmatter string (ya formateado)."""
    os.makedirs(os.path.join(tmp, "agents"))
    os.makedirs(os.path.join(tmp, "skills", "my-skill"))
    open(os.path.join(tmp, "skills", "my-skill", "SKILL.md"), "w").write("x")
    os.makedirs(os.path.join(tmp, "agent-kits", "my-kit"))
    for name, body in agents.items():
        open(os.path.join(tmp, "agents", name + ".md"), "w", encoding="utf-8").write(body)


def run(tmp, deny_exec=None):
    argv = [sys.executable, SCRIPT, "--root", tmp]
    if deny_exec is not None:
        # Controlled permission input for the warning branch. Windows chmod
        # cannot remove X_OK; this does not claim native POSIX mode evidence.
        wrapper = """import os, runpy, sys
denied = os.path.normcase(os.path.abspath(sys.argv.pop(1)))
original = os.access
def access(path, mode, *args, **kwargs):
    if mode & os.X_OK and os.path.normcase(os.path.abspath(path)) == denied:
        return False
    return original(path, mode, *args, **kwargs)
os.access = access
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""
        argv = [sys.executable, "-c", wrapper, deny_exec, SCRIPT, "--root", tmp]
    r = subprocess.run(argv,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout + r.stderr


def _escribe(tmp, rel, texto):
    p = os.path.join(tmp, *rel.split("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(texto)
    return p


def _registro_copias(tmp, bloques):
    _escribe(tmp, "agent-kits/shared/copias.json",
             json.dumps({"version": 1, "que_es": "x", "comparacion": "x", "delimitacion": "x",
                         "detecta": "x", "bloques": bloques}, ensure_ascii=False))


def casos_copias_declaradas():
    """38-39) ADR-016: un bloque replicado (centinela de recorte) o una constante `_*_FALLBACK` SIN
    fila en `agent-kits/shared/copias.json` es ERROR; declarado, exit 0; `interop/**` tolerado."""
    # 38) centinela de recorte sin registro → error con fichero:línea e id sugerido
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        _escribe(tmp, "pieza.py", "x = 1\n# --8<-- criterio compartido\ny = 2\n# --8<-- fin criterio compartido\n")
        code, out = run(tmp)
        assert code == 1, f"un bloque sin registrar es error, no aviso\n{out}"
        assert "pieza.py:2" in out and "copias.json" in out, out
        assert "`criterio_compartido`" in out, f"el error tiene que sugerir el id\n{out}"
        # el mismo marcador DENTRO de interop/ (generado) está tolerado
        _escribe(tmp, "interop/codex/pieza.py", "# --8<-- criterio compartido\n")
        code2, out2 = run(tmp)
        assert out2.count("copias.json") == out.count("copias.json"), f"interop/** no debe contar\n{out2}"
        # declarado en el registro → exit 0 (la comprobación LEE copias.json de la raíz analizada)
        _registro_copias(tmp, [{"id": "criterio_compartido", "mecanismo": "A", "que_es": "x",
                                "canonico": "pieza.py",
                                "copias": [{"ruta": "pieza.py", "inicio": "# --8<-- criterio compartido",
                                            "fin": "# --8<-- fin criterio compartido"}]}])
        code3, out3 = run(tmp)
        assert code3 == 0 and "0 errores" in out3, f"declarado en copias.json no puede dar error\n{out3}"

    # 39) constante de respaldo `_*_FALLBACK` sin registro → error (se detecta por NOMBRE)
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        _escribe(tmp, "copia.py", 'import re\n_PATRON_FALLBACK = r"^x$"\n')
        code, out = run(tmp)
        assert code == 1, f"una `_*_FALLBACK` sin registrar es error\n{out}"
        assert "copia.py:2" in out and "_PATRON_FALLBACK" in out and "copias.json" in out, out
        # una MENCIÓN (uso, aserción, atributo) no es una definición: no cuenta
        _escribe(tmp, "usa.py", "import copia\nassert copia._PATRON_FALLBACK == 1\n")
        code2, out2 = run(tmp)
        assert "usa.py" not in out2, f"una mención no es una copia\n{out2}"
        # `inicio` es la LÍNEA ENTERA del centinela (se casa por igualdad, no por prefijo)
        _registro_copias(tmp, [{"id": "patron", "mecanismo": "B", "que_es": "x", "canonico": "canon.py",
                                "copias": [{"ruta": "copia.py", "inicio": '_PATRON_FALLBACK = r"^x$"',
                                            "respaldos": ["_PATRON_FALLBACK"]}]}])
        code3, out3 = run(tmp)
        assert code3 == 0 and "0 errores" in out3, f"declarada en copias.json no puede dar error\n{out3}"


def casos_copias_registro_fino():
    """40-43) Lo que la revisión de dos lentes del tramo R3 encontró abierto en la puerta de ADR-016:
    la lista blanca `respaldos` no puede ser un permiso en blanco (gap 5), el centinela se casa por
    LÍNEA ENTERA y no por prefijo (gap 7), la ruta de error no puede reventar con los warnings como
    error (gap 6) y el id sugerido translitera los acentos (gap 8)."""
    # 40) `respaldos` solo tolera la constante DENTRO del rango de una copia de ESE fichero:
    #     una entrada de la lista blanca no da vía libre a cualquier `_*_FALLBACK` nuevo del fichero
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        _escribe(tmp, "copia.py", 'import re\n_PATRON_FALLBACK = \\\n    r"^x$"\n_INVENTADO_FALLBACK = 1\n')
        bloque = {"id": "patron", "mecanismo": "B", "que_es": "x", "canonico": "canon.py",
                  "copias": [{"ruta": "copia.py", "inicio": 'r"^x$"',
                              "respaldos": ["_PATRON_FALLBACK"]}]}
        _registro_copias(tmp, [bloque])
        code, out = run(tmp)
        assert code == 1, f"`_INVENTADO_FALLBACK` no está declarado: es error\n{out}"
        assert "copia.py:4" in out and "_INVENTADO_FALLBACK" in out, out
        assert "copia.py:2" not in out, \
            f"`_PATRON_FALLBACK = \\` es la cabecera de la sentencia declarada: no es una copia nueva\n{out}"
        # y el escenario de la lente B: colarlo en `respaldos` NO lo declara (sigue fuera del rango)
        bloque["copias"][0]["respaldos"] = ["_PATRON_FALLBACK", "_INVENTADO_FALLBACK"]
        _registro_copias(tmp, [bloque])
        code2, out2 = run(tmp)
        assert code2 == 1 and "copia.py:4" in out2, \
            f"una entrada en `respaldos` sin bloque que la contenga no puede silenciar al linter\n{out2}"

    # 41) el centinela se casa por LÍNEA ENTERA: un bloque nuevo que EXTIENDA a uno declarado
    #     (`… v2`) sigue siendo un bloque sin declarar
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        _escribe(tmp, "pieza.py",
                 "# --8<-- criterio compartido\nx = 1\n# --8<-- fin criterio compartido\n"
                 "# --8<-- criterio compartido v2 (bloque NUEVO sin registrar)\ny = 2\n")
        _registro_copias(tmp, [{"id": "criterio_compartido", "mecanismo": "A", "que_es": "x",
                                "canonico": "pieza.py",
                                "copias": [{"ruta": "pieza.py", "inicio": "# --8<-- criterio compartido",
                                            "fin": "# --8<-- fin criterio compartido"}]}])
        code, out = run(tmp)
        assert code == 1 and "pieza.py:4" in out, f"un centinela que extiende a otro no está declarado\n{out}"
        assert "`criterio_compartido_v2`" in out, f"el id sugerido distingue el bloque nuevo\n{out}"

    # 42) la RUTA DE ERROR con los DeprecationWarning como error: el mensaje completo por stdout,
    #     stderr vacío y exit 1 (con `re.split(..., 1)` posicional esto era un traceback en 3.13+)
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        _escribe(tmp, "pieza.py", "x = 1\n# --8<-- prueba\n")
        r = subprocess.run([sys.executable, "-W", "error::DeprecationWarning", SCRIPT, "--root", tmp],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert r.stderr == "", f"la ruta de error no puede escribir en stderr (warnings como error):\n{r.stderr}"
        assert r.returncode == 1, f"esperaba exit 1, fue {r.returncode}\n{r.stdout}"
        assert "pieza.py:2" in r.stdout and "copias.json" in r.stdout, r.stdout
        assert "id sugerido `prueba`" in r.stdout, f"el mensaje tiene que llegar entero\n{r.stdout}"
        assert "1 errores" in r.stdout, f"y el resumen detrás\n{r.stdout}"

    # 43) el id sugerido TRANSLITERA los acentos (antes: `criterio_del_ndice_de_knowledge`)
    spec = importlib.util.spec_from_file_location("lint_plugin_bajo_prueba", SCRIPT)
    lp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lp)
    assert lp._id_sugerido("--8<-- criterio del índice de knowledge COMPARTIDO") == \
        "criterio_del_indice_de_knowledge_compartido", lp._id_sugerido("--8<-- criterio del índice de knowledge COMPARTIDO")
    assert lp._id_sugerido("--8<-- fin del criterio de consola COMPARTIDO") == "criterio_de_consola_compartido"


def casos_copias_por_copia():
    """44-45) Lo que la revisión de dos lentes del tramo R3 dejó abierto en el intento 2:
    `respaldos` es POR COPIA y solo tolera la constante en la ruta que la DEFINE (B-3), y un
    centinela declarado que aparezca MÁS VECES de las declaradas para esa ruta es error (B-4)."""
    # 44) B-3: `respaldos` declarado en UNA copia no tolera la constante en las OTRAS rutas del
    #     mismo bloque — renombrar el canónico a `_*_FALLBACK` (dentro de su rango) tiene que morder
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        # `canon.py` DEFINE el patrón con su nombre canónico; `copia.py` guarda el respaldo local
        _escribe(tmp, "canon.py", 'import re\nPATRON = \\\n    r"^x$"\n')
        _escribe(tmp, "copia.py", 'import re\n_PATRON_FALLBACK = \\\n    r"^x$"\n')
        bloque = {"id": "patron", "mecanismo": "B", "que_es": "x", "canonico": "canon.py",
                  "copias": [{"ruta": "canon.py", "inicio": 'r"^x$"'},
                             {"ruta": "copia.py", "inicio": 'r"^x$"',
                              "respaldos": ["_PATRON_FALLBACK"]}]}
        _registro_copias(tmp, [bloque])
        code, out = run(tmp)
        assert code == 0 and "0 errores" in out, \
            f"la constante declarada en SU copia no puede dar error\n{out}"
        # el escenario de la lente B: el canónico renombrado a `_*_FALLBACK`, dentro del rango de SU
        # copia — con `respaldos` a nivel de BLOQUE esto pasaba, porque la tolerancia se repartía
        _escribe(tmp, "canon.py", 'import re\n_PATRON_FALLBACK = \\\n    r"^x$"\n')
        code2, out2 = run(tmp)
        assert code2 == 1, f"renombrar el canónico a `_*_FALLBACK` no está declarado en canon.py\n{out2}"
        assert "canon.py:2" in out2 and "_PATRON_FALLBACK" in out2, out2
        assert "copia.py" not in out2, f"la copia que SÍ lo declara sigue tolerada\n{out2}"

    # 45) B-4: una SEGUNDA copia del mismo bloque en un fichero YA declarado es error (antes el
    #     linter solo miraba pertenencia y el comparador se quedaba con la primera aparición)
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        _escribe(tmp, "pieza.py", "# --8<-- criterio compartido\nx = 1\n# --8<-- fin criterio compartido\n")
        _registro_copias(tmp, [{"id": "criterio_compartido", "mecanismo": "A", "que_es": "x",
                                "canonico": "pieza.py",
                                "copias": [{"ruta": "pieza.py", "inicio": "# --8<-- criterio compartido",
                                            "fin": "# --8<-- fin criterio compartido"}]}])
        code, out = run(tmp)
        assert code == 0 and "0 errores" in out, f"una sola aparición es la declarada\n{out}"
        _escribe(tmp, "pieza.py",
                 "# --8<-- criterio compartido\nx = 1\n# --8<-- fin criterio compartido\n"
                 "# --8<-- criterio compartido\nx = 2  # divergida, y nadie la compara\n"
                 "# --8<-- fin criterio compartido\n")
        code2, out2 = run(tmp)
        assert code2 == 1, f"la segunda copia del bloque tiene que ser error\n{out2}"
        assert "pieza.py:4" in out2, f"el error señala la aparición SOBRANTE, no la primera\n{out2}"
        assert "pieza.py:6" in out2, f"y también el `fin` repetido\n{out2}"
        assert "aparece 2 veces" in out2, out2


def casos_copias_forma_de_definicion():
    """46) R3-3: una constante de respaldo se DEFINE de tres formas y el detector las ve las tres.

    El patrón anterior exigía el nombre pegado al `=` (`^_X_FALLBACK[ \t]*=`), así que bastaba con
    ANOTAR el tipo (`_X_FALLBACK: str = …`) o con colgar la constante de una cadena de asignación
    (`_A_FALLBACK = _B_FALLBACK = …`) para meter una copia nueva sin fila en el registro. Aquí las
    dos formas tienen que dar error, cada una con SU nombre; y la ENCADENADA, un error por nombre.
    """
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        _escribe(tmp, "copia.py",
                 'import re\n'
                 '_NUEVO_FALLBACK: str = r"^x$"\n'
                 '_OTRO_FALLBACK = _TERCERO_FALLBACK = r"^y$"\n'
                 'usa = _NUEVO_FALLBACK\n')
        code, out = run(tmp)
        assert code == 1, f"anotada y encadenada son definiciones: tienen que morder\n{out}"
        assert "copia.py:2" in out and "_NUEVO_FALLBACK" in out, \
            f"la definición ANOTADA (`: str =`) no puede esquivar el registro\n{out}"
        assert "copia.py:3" in out and "_OTRO_FALLBACK" in out and "_TERCERO_FALLBACK" in out, \
            f"la ENCADENADA define los DOS nombres y los dos van al error\n{out}"
        assert out.count("constante de respaldo") == 3, \
            f"tres nombres definidos = tres errores, uno por nombre\n{out}"
        assert "copia.py:4" not in out, \
            f"`usa = _NUEVO_FALLBACK` es un USO en el valor, no una definición\n{out}"
        # declaradas en el registro (una copia por línea) → exit 0: el detector no es un veto
        _registro_copias(tmp, [{"id": "patron", "mecanismo": "B", "que_es": "x", "canonico": "canon.py",
                                "copias": [{"ruta": "copia.py", "inicio": '_NUEVO_FALLBACK: str = r"^x$"',
                                            "respaldos": ["_NUEVO_FALLBACK"]},
                                           {"ruta": "copia.py",
                                            "inicio": '_OTRO_FALLBACK = _TERCERO_FALLBACK = r"^y$"',
                                            "respaldos": ["_OTRO_FALLBACK", "_TERCERO_FALLBACK"]}]}])
        code2, out2 = run(tmp)
        assert code2 == 0 and "0 errores" in out2, \
            f"declaradas en copias.json, las tres formas quedan toleradas\n{out2}"


# --------------------------------------------------------------------------------------------
# T-16 (C-07): las tres comprobaciones de CITAS. Una pareja por comprobación: el positivo (la cita
# rota se ve, con fichero y línea) y la tolerancia (lo que NO debe avisar, que es lo que decide si
# la puerta se puede dejar encendida en la CI sin bloquear releases).
# --------------------------------------------------------------------------------------------

CABECERA_MATRIZ = (
    "| Arista | Invocador | Invocado | Flags/entrada | Exit codes/salida | Ficheros | Marcadores "
    "| Puerta | Piezas que describen |\n"
    "|---|---|---|---|---|---|---|---|---|\n")


def casos_citas_rutas():
    """47-48) Una ruta del repo citada entre acentos graves que no existe es AVISO con
    `fichero:línea`; las tres tolerancias (artefacto del consumidor, placeholder `x`, ruta relativa
    a la raíz de la skill que la cita) no avisan nunca."""
    # 47) positivo: la ruta no existe -> aviso con fichero, línea y la ruta citada
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        _escribe(tmp, "agents/alpha.md",
                 AGENT_OK.format(name="alpha") + "\nLee `agent-kits/shared/no-existe.py`.\n")
        code, out = run(tmp)
        assert code == 0, f"la comprobacion nace como AVISO, no como error\n{out}"
        assert "agent-kits/shared/no-existe.py" in out, f"la ruta rota no se ve\n{out}"
        assert "agents/alpha.md:" in out, f"falta fichero:linea\n{out}"

    # 48) tolerancias: ninguna de las tres puede producir aviso
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        # (i) artefacto del proyecto CONSUMIDOR y (ii) placeholder `x`
        _escribe(tmp, "agents/alpha.md", AGENT_OK.format(name="alpha")
                 + "\nLee `docs/CONSTITUTION.md`, `docs/roadmap/BACKLOG.md` y `tests/test_x.py`.\n")
        # (iii) ruta relativa a la raiz de la skill que la cita: `scripts/util.py` desde
        # `skills/my-skill/` significa `skills/my-skill/scripts/util.py`, y ese si existe
        _escribe(tmp, "skills/my-skill/scripts/util.py", "x = 1\n")
        _escribe(tmp, "skills/my-skill/SKILL.md", "Ejecuta `scripts/util.py`.\n")
        code, out = run(tmp)
        assert code == 0, out
        assert "que no existe" not in out, f"falso positivo en una tolerancia declarada\n{out}"


def caso_citas_rutas_skill_knowledge_services():
    """T-10 (knowledge-services): una pieza que cita una ruta inexistente DENTRO de la skill nueva
    `skills/knowledge-services/` recibe el mismo aviso que cualquier otra skill — la tolerancia
    (iii) de `casos_citas_rutas` (ruta relativa a la raíz de la skill que la cita) no debe
    esconder un fichero que de verdad no existe."""
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        _escribe(tmp, "skills/knowledge-services/SKILL.md",
                 "Ejecuta `scripts/no-existe-de-verdad.py` para publicar.\n")
        _escribe(tmp, "skills/knowledge-services/scripts/knowledge-sync.py", "x = 1\n")
        code, out = run(tmp)
        assert code == 0, f"la comprobacion nace como AVISO, no como error\n{out}"
        assert "scripts/no-existe-de-verdad.py" in out, \
            f"la ruta rota de la skill nueva no se ve\n{out}"
        assert "skills/knowledge-services/SKILL.md:" in out, f"falta fichero:linea\n{out}"


def casos_citas_comandos():
    """49-50) Un `/comando` citado que no existe como `commands/<x>.md` es AVISO; los nativos de
    Claude Code, los comodines de la doc y la forma con espacio de nombres `/custom-agents:<cmd>`
    (T-12) no avisan."""
    # 49) positivo
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        _escribe(tmp, "agents/alpha.md",
                 AGENT_OK.format(name="alpha") + "\nLanza `/no-existe` al terminar.\n")
        code, out = run(tmp)
        assert code == 0, f"la comprobacion nace como AVISO\n{out}"
        assert "/no-existe" in out and "commands/no-existe.md" in out, out
        assert "agents/alpha.md:" in out, f"falta fichero:linea\n{out}"

    # 50) tolerancias: nativo + comodin + namespace del plugin sobre un comando que SI existe
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        _escribe(tmp, "commands/dev-cycle.md",
                 "---\ndescription: Cicla. Usalo cuando el usuario diga \"cicla\".\n---\nx\n")
        _escribe(tmp, "agents/alpha.md", AGENT_OK.format(name="alpha")
                 + "\nUsa `/clear`, `/algo`, `/dev-cycle` y `/custom-agents:dev-cycle`.\n")
        code, out = run(tmp)
        assert code == 0, out
        assert "no existe como" not in out, f"falso positivo en una tolerancia declarada\n{out}"


def caso_citas_comandos_exit_resume():
    """Gap 81 de la revisión tramo 2: `/exit`/`/resume` (nativos de sesión, `COMANDOS_TOLERADOS`)
    no tenían un test PROPIO — solo `/clear` estaba cubierto explícitamente en 50, y `/exit`/`/resume`
    se citan de verdad en la matriz de garantías de esta iniciativa (`docs/observability.md`)."""
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        _escribe(tmp, "agents/alpha.md", AGENT_OK.format(name="alpha")
                 + "\nAl cerrar con `/exit` o `/resume` la sesión, ver la matriz de garantías.\n")
        code, out = run(tmp)
        assert code == 0, out
        assert "/exit" not in out and "/resume" not in out, \
            f"/exit y /resume son nativos de sesion (COMANDOS_TOLERADOS): no deben avisar\n{out}"


def caso_citas_comandos_skills_nativo():
    """`/skills` es nativo de Claude Code y de Codex (lista las skills; lo citan `docs/INSTALL.md` e
    `INTEROP.md` en ES y EN): no es una pieza de este plugin y no debe avisar."""
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        _escribe(tmp, "agents/alpha.md", AGENT_OK.format(name="alpha")
                 + "\nInvócalo sin argumentos, o selecciónalo en `/skills`.\n")
        code, out = run(tmp)
        assert code == 0, out
        assert "/skills" not in out, f"/skills es nativo (COMANDOS_TOLERADOS): no debe avisar\n{out}"


def casos_matriz_contratos():
    """51-52) `docs/agents/CONTRACTS.md`: una fila de arista con la columna Puerta VACIA avisa con
    la arista, y una Puerta que nombra un script inexistente tambien; una matriz sana no avisa."""
    # 51) positivo doble: puerta vacia (E2) y puerta con script que no existe (E3)
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        _escribe(tmp, "scripts/real.py", "x = 1\n")
        _escribe(tmp, "docs/agents/CONTRACTS.md", CABECERA_MATRIZ
                 + "| E1 · sana | a | b | `--x` | `0` | f | m | `python3 scripts/real.py` | d |\n"
                 + "| E2 · sin puerta | a | b | `--x` | `0` | f | m |  | d |\n"
                 + "| E3 · puerta rota | a | b | `--x` | `0` | f | m | `python3 scripts/fantasma.py` | d |\n")
        code, out = run(tmp)
        assert code == 0, f"la comprobacion nace como AVISO\n{out}"
        assert "no tiene Puerta" in out and "E2" in out, f"la puerta vacia no se ve\n{out}"
        assert "scripts/fantasma.py" in out and "E3" in out, f"el script inexistente no se ve\n{out}"
        assert "E1" not in out.replace("E12", ""), f"la fila sana no puede avisar\n{out}"

    # 52) tolerancia: sin fichero de matriz no hay nada que avisar (es opcional para el consumidor),
    # y una fila cuya Puerta es prosa declarada («puerta pendiente», «sin puerta») tampoco avisa
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        code, out = run(tmp)
        assert code == 0 and "CONTRACTS.md" not in out, f"sin matriz no se avisa\n{out}"
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        _escribe(tmp, "docs/agents/CONTRACTS.md", CABECERA_MATRIZ
                 + "| E1 · pendiente | a | b | `--x` | `0` | f | m | puerta pendiente: la trae T-19 | d |\n"
                 + "| E2 · sin ella | a | b | `--x` | `0` | f | m | sin puerta (decision del usuario, 2026-09-11) | d |\n")
        code, out = run(tmp)
        assert code == 0, out
        assert "no tiene Puerta" not in out, f"una Puerta declarada en prosa NO es una celda vacia\n{out}"
def casos_citas_en_docs():
    """53-55) El alcance de las tres comprobaciones incluye `docs/` (gap B-5): con solo `agents/`,
    `commands/` y `skills/` daban CERO avisos sobre este repo y dejaban fuera tres de las cuatro
    familias de piezas que describen a otra. Con `docs/` dentro hay que resolver antes la ruta
    RELATIVA AL CITANTE, o el aviso es un falso positivo."""
    # 53) positivo: una ruta rota citada en `docs/` avisa igual que en `agents/`
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        _escribe(tmp, "docs/agents/alpha.md", "El agente usa `agent-kits/shared/no-existe.py`.\n")
        code, out = run(tmp)
        assert code == 0, f"la comprobacion nace como AVISO\n{out}"
        assert "agent-kits/shared/no-existe.py" in out and "docs/agents/alpha.md:" in out, out

    # 54) relativa AL CITANTE: `docs/en/x.md` que cita `agents/alpha.md` se lee desde la raiz, y
    #     `docs/observability.md` que cita `agents/alpha.md` tambien. Ninguna avisa.
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        _escribe(tmp, "docs/guia/sub/nota.md", "Ver `scripts/util.py`.\n")
        _escribe(tmp, "docs/guia/sub/scripts/util.py", "x = 1\n")
        code, out = run(tmp)
        assert code == 0, out
        assert "que no existe" not in out, f"falso positivo en ruta relativa al citante\n{out}"

    # 55) el REGISTRO no se escanea: un ledger o una entrada de journal cita a proposito rutas del
    #     dia en que se escribio, y `docs/examples/` es un proyecto consumidor de ejemplo
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        _escribe(tmp, "docs/roadmap/2026-01-01-x/tasks.md", "Toco `agents/borrado.md` y `/no-existe`.\n")
        _escribe(tmp, "docs/knowledge/journal/2026-01-01-sesion.md", "Vi `agents/borrado.md`.\n")
        _escribe(tmp, "docs/examples/demo/spec.md", "El usuario escribe `/contacto`.\n")
        _escribe(tmp, "docs/en/examples/demo/spec.md", "The user types `/contacto`.\n")
        code, out = run(tmp)
        assert code == 0, out
        assert "borrado.md" not in out and "/contacto" not in out, f"el registro no se escanea\n{out}"


def caso_citas_memoria_local():
    """60) `docs/knowledge/**` es memoria LOCAL no versionada de este repo (TOLERANCIA 6): una pieza
    que cita `docs/knowledge/...` no avisa aunque la carpeta falte (CI, clon limpio), y si la
    carpeta existe en local tampoco se escanea como citante — mismo veredicto con ella y sin ella.
    El control negativo prueba que la tolerancia es de ESE prefijo, no un silencio general."""
    cita = ("Ver `docs/knowledge/adr/ADR-099-inventada.md`, `docs/knowledge/README.md` y "
            "`agent-kits/shared/no-existe.py`.\n")
    salidas = []
    for con_memoria in (False, True):
        with tempfile.TemporaryDirectory() as tmp:
            make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
            _escribe(tmp, "agents/alpha.md", AGENT_OK.format(name="alpha") + "\n" + cita)
            _escribe(tmp, "docs/agents/alpha.md", cita)
            if con_memoria:     # memoria local presente, con una cita rota DENTRO: no se escanea
                _escribe(tmp, "docs/knowledge/candidates/pending/c.md", "Vi `agents/borrado.md`.\n")
            code, out = run(tmp)
            assert code == 0, out
            assert "docs/knowledge/" not in out, \
                f"una cita a la memoria local no es rot (con_memoria={con_memoria})\n{out}"
            assert "borrado.md" not in out, f"la memoria local no se escanea como citante\n{out}"
            assert out.count("agent-kits/shared/no-existe.py") == 2, \
                f"el resto de rutas rotas sigue avisando\n{out}"
            salidas.append(sorted(l for l in out.splitlines() if "que no existe" in l))
    assert salidas[0] == salidas[1], f"mismo veredicto de citas con y sin la carpeta\n{salidas}"


def casos_cita_de_comando_con_argumento():
    """56) La forma CANONICA de citar un comando en este repo es `/comando <argumento>` (gap B-8).
    El filtro de plantillas la descartaba entera, asi que las citas BIEN escritas eran justo las
    invisibles."""
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        _escribe(tmp, "agents/alpha.md",
                 AGENT_OK.format(name="alpha") + "\nLanza `/no-existe <objetivo>` al terminar.\n")
        code, out = run(tmp)
        assert code == 0, out
        assert "/no-existe" in out and "commands/no-existe.md" in out, \
            f"la forma `/cmd <arg>` tiene que verse\n{out}"


def casos_matriz_fila_en_negrita():
    """57) La fila de arista se reconoce con la celda en negrita (gap B-7): anclar en `| E` literal
    dejaba escapar `| **E4** · …`, que son las filas que alguien ha resaltado."""
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        _escribe(tmp, "docs/agents/CONTRACTS.md",
                 "| Arista | A | B | C | D | E | F | Puerta | Estado |\n"
                 "|---|---|---|---|---|---|---|---|---|\n"
                 "| **E4** · flujo | a | b | c | d | e | f |  | abierto |\n")
        code, out = run(tmp)
        assert code == 0, f"la comprobacion nace como AVISO\n{out}"
        assert "E4" in out and "Puerta" in out, f"la fila en negrita tiene que verse\n{out}"


def casos_tolerancias_caducadas():
    """58) Una lista de excepciones sin caducidad es la alfombra bajo la que se barre todo: si la
    ruta RETIRADA reaparece, el linter pide registrar la decisión antes de quitar la tolerancia.
    (La tolerancia de piezas PLANIFICADAS se retiró el 2026-10-27 al cancelarse la F2 de
    project-specialization: ya no queda nada planificado que tolerar.)"""
    # Una ruta RETIRADA que reaparece no es solo una tolerancia que sobra: contradice la decisión
    # que la retiró. El aviso nombra esa decisión y pide registrarla ANTES de quitar la tolerancia.
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        _escribe(tmp, "docs/knowledge/LESSONS.md", "# lecciones\n")
        code, out = run(tmp)
        assert "`docs/knowledge/LESSONS.md` vuelve a existir y la retiró ADR-006" in out, \
            f"el aviso tiene que nombrar la decisión que la retiró\n{out}"
        assert "registra la decisión" in out and "luego quítala de RUTAS_RETIRADAS" in out, \
            f"el aviso tiene que pedir registrar la decisión antes de quitar la tolerancia\n{out}"



def casos_claves_frontmatter_skill():
    """59) Claude Code ignora EN SILENCIO una clave de frontmatter de skill que no reconoce: con
    `user-invokable` (sin la c) un `false` no oculta nada y nadie se entera. Se avisa por nombre y,
    si es una errata de una clave real, se propone la buena."""
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        _escribe(tmp, "skills/typo/SKILL.md",
                 "---\nname: typo\ndescription: prueba de claves\nuser-invokable: false\n"
                 "argument-hint: \"[ruta]\"\nmetadata:\n  origin: x\n---\n\nx\n")
        code, out = run(tmp)
        assert "skill `typo`: clave `user-invokable`" in out and "`user-invocable`" in out, \
            f"la errata tiene que avisarse con la clave buena\n{out}"
        assert "`argument-hint`" not in out and "`metadata`" not in out, \
            f"las claves documentadas no avisan\n{out}"
        _escribe(tmp, "skills/typo/SKILL.md",
                 "---\nname: typo\ndescription: prueba de claves\nuser-invocable: false\n---\n\nx\n")
        code, out = run(tmp)
        assert "skill `typo`: clave" not in out, f"una clave válida no avisa\n{out}"
        assert "no coincide con su carpeta" not in out, out
        _escribe(tmp, "skills/typo/SKILL.md", "---\nname: otra\ndescription: prueba\n---\n\nx\n")
        code, out = run(tmp)
        assert "skill `typo`: `name: otra` no coincide con su carpeta" in out, \
            f"un name distinto de la carpeta cambia el comando del plugin\n{out}"


def caso_permiso_controlado_no_oculta_el_resto():
    """The permission probe is exact-path and preserves unrelated existence/access."""
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        hook = _escribe(tmp, "hooks/noexec.sh", "exit 0\n")
        other = _escribe(tmp, "hooks/other.sh", "exit 0\n")
        os.chmod(other, 0o755)
        def config(path):
            _escribe(tmp, "hooks/hooks.json", json.dumps({"hooks": {
                "PostToolUse": [{"hooks": [{"type": "command", "command": "${CLAUDE_PLUGIN_ROOT}/" + path}]}]}}))
        config("hooks/noexec.sh")
        code, out = run(tmp, deny_exec=hook)
        assert code == 0 and "hooks/noexec.sh` no es ejecutable" in out, out
        config("hooks/other.sh")
        code, out = run(tmp, deny_exec=hook)
        assert code == 0 and "no es ejecutable" not in out, out
        config("hooks/missing.sh")
        code, out = run(tmp, deny_exec=hook)
        assert code == 1 and "missing.sh" in out and "no existe" in out, out


def main():
    caso_permiso_controlado_no_oculta_el_resto()
    # 1) Plugin válido → exit 0
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        code, out = run(tmp)
        assert code == 0, f"esperaba 0, fue {code}\n{out}"
        assert "0 errores" in out, out

    # 2) Falta el campo model → error
    with tempfile.TemporaryDirectory() as tmp:
        body = AGENT_OK.format(name="alpha").replace("model: sonnet\n", "")
        make_plugin(tmp, {"alpha": body})
        code, out = run(tmp)
        assert code == 1, f"esperaba 1\n{out}"
        assert "requerido `model`" in out, out

    # 3) model inválido → error
    with tempfile.TemporaryDirectory() as tmp:
        body = AGENT_OK.format(name="alpha").replace("model: sonnet", "model: gpt-turbo")
        make_plugin(tmp, {"alpha": body})
        code, out = run(tmp)
        assert code == 1 and "no es válido" in out, out

    # 3b) falta el campo effort → error (parity-core T-01)
    with tempfile.TemporaryDirectory() as tmp:
        body = AGENT_OK.format(name="alpha").replace("effort: medium\n", "")
        make_plugin(tmp, {"alpha": body})
        code, out = run(tmp)
        assert code == 1 and "requerido `effort`" in out, out

    # 3c) effort inválido → error (valores oficiales low|medium|high|xhigh|max)
    with tempfile.TemporaryDirectory() as tmp:
        body = AGENT_OK.format(name="alpha").replace("effort: medium", "effort: ultra")
        make_plugin(tmp, {"alpha": body})
        code, out = run(tmp)
        assert code == 1 and "`effort: ultra` no es válido" in out, out
    with tempfile.TemporaryDirectory() as tmp:
        body = AGENT_OK.format(name="alpha").replace("effort: medium", "effort: xhigh")
        make_plugin(tmp, {"alpha": body})
        code, out = run(tmp)
        assert code == 0, out

    # 4) dependencia a agente inexistente → error
    with tempfile.TemporaryDirectory() as tmp:
        body = AGENT_OK.format(name="alpha").replace("agents: []", "agents:\n    - fantasma")
        make_plugin(tmp, {"alpha": body})
        code, out = run(tmp)
        assert code == 1 and "handoff inexistente" in out, out

    # 5) skill inexistente → error
    with tempfile.TemporaryDirectory() as tmp:
        body = AGENT_OK.format(name="alpha").replace("- my-skill", "- no-existe")
        make_plugin(tmp, {"alpha": body})
        code, out = run(tmp)
        assert code == 1 and "skill declarada inexistente" in out, out

    # 6) ciclo entre agentes → error
    with tempfile.TemporaryDirectory() as tmp:
        a = AGENT_OK.format(name="alpha").replace("agents: []", "agents:\n    - beta")
        b = AGENT_OK.format(name="beta").replace("agents: []", "agents:\n    - alpha")
        make_plugin(tmp, {"alpha": a, "beta": b})
        code, out = run(tmp)
        assert code == 1 and "Ciclo" in out, out

    # 7) name != fichero → error
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="otro-nombre")})
        code, out = run(tmp)
        assert code == 1 and "no coincide con el nombre de fichero" in out, out

    # 8) description sin trigger → aviso (no error)
    with tempfile.TemporaryDirectory() as tmp:
        body = AGENT_OK.format(name="alpha").replace(
            'description: Hace algo útil. Úsalo cuando el usuario diga "haz X".',
            'description: Solo describe qué hace sin gatillo.')
        make_plugin(tmp, {"alpha": body})
        code, out = run(tmp)
        assert code == 0, f"el trigger es aviso, no error\n{out}"
        assert "frase-gatillo" in out, out

    # 9) hooks/hooks.json: JSON válido y cada `command` apunta a un fichero existente y ejecutable
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        os.makedirs(os.path.join(tmp, "hooks"))
        hook = os.path.join(tmp, "hooks", "ok.sh")
        open(hook, "w").write("#!/usr/bin/env bash\nexit 0\n")
        os.chmod(hook, 0o755)
        open(os.path.join(tmp, "hooks", "hooks.json"), "w").write(json.dumps({"hooks": {
            "PostToolUse": [{"matcher": "Write|Edit", "hooks": [
                {"type": "command", "command": 'bash "${CLAUDE_PLUGIN_ROOT}/hooks/ok.sh"'}]}],
            "SessionStart": [{"matcher": "startup|resume|compact", "hooks": [
                {"type": "command", "command": 'bash "${CLAUDE_PLUGIN_ROOT}/hooks/ok.sh"'}]}],
            "SubagentStop": [{"hooks": [
                {"type": "command", "command": "${CLAUDE_PLUGIN_ROOT}/hooks/ok.sh"}]}],
        }}))
        code, out = run(tmp)
        assert code == 0 and "0 errores" in out, out

    # 10) hook cuyo command referencia un fichero inexistente → error
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        os.makedirs(os.path.join(tmp, "hooks"))
        open(os.path.join(tmp, "hooks", "hooks.json"), "w").write(json.dumps({"hooks": {
            "PostToolUse": [{"matcher": "Write", "hooks": [
                {"type": "command", "command": 'bash "${CLAUDE_PLUGIN_ROOT}/hooks/fantasma.sh"'}]}]}}))
        code, out = run(tmp)
        assert code == 1 and "fantasma.sh" in out and "no existe" in out, out

    # 11) hook existente pero NO ejecutable → AVISO (no error); hooks.json inválido → error
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        os.makedirs(os.path.join(tmp, "hooks"))
        hook = os.path.join(tmp, "hooks", "noexec.sh")
        open(hook, "w").write("exit 0\n")
        os.chmod(hook, 0o644)
        open(os.path.join(tmp, "hooks", "hooks.json"), "w").write(json.dumps({"hooks": {
            "PostToolUse": [{"hooks": [{"type": "command", "command": "${CLAUDE_PLUGIN_ROOT}/hooks/noexec.sh"}]}]}}))
        code, out = run(tmp, deny_exec=hook if os.name == "nt" else None)
        assert code == 0 and "no es ejecutable" in out, f"ejecutable es aviso, no error\n{out}"
        open(os.path.join(tmp, "hooks", "hooks.json"), "w").write("{ esto no es json")
        code, out = run(tmp)
        assert code == 1 and "hooks.json" in out and "JSON" in out, out

    # 12) campos nativos `skills:` + `hooks:` válidos (skill existe y está en dependencies; hook existe) → 0 errores
    NATIVO = """---
name: alpha
description: Hace algo útil. Úsalo cuando el usuario diga "haz X".
model: sonnet
effort: medium
tools: Read, Write
skills:
  - my-skill
hooks:
  PreToolUse:
    - matcher: "Write|Edit|Bash"
      hooks:
        - type: command
          command: 'f="${{CLAUDE_PLUGIN_ROOT}}/hooks/{hook}"; [ -f "$f" ] && exec bash "$f"; exit 0'
dependencies:
  skills:
    - my-skill
  kits: []
  agents: []
---
# alpha
"""
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": NATIVO.format(hook="guard.sh")})
        os.makedirs(os.path.join(tmp, "hooks"))
        hook = os.path.join(tmp, "hooks", "guard.sh")
        open(hook, "w").write("#!/usr/bin/env bash\nexit 0\n")
        os.chmod(hook, 0o755)
        code, out = run(tmp)
        assert code == 0 and "0 errores" in out, out

    # 13) `skills:` con skill inexistente → error; existente pero NO en dependencies.skills → error
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": NATIVO.format(hook="guard.sh").replace("skills:\n  - my-skill", "skills:\n  - fantasma")})
        os.makedirs(os.path.join(tmp, "hooks")); open(os.path.join(tmp, "hooks", "guard.sh"), "w").write("exit 0\n")
        code, out = run(tmp)
        assert code == 1 and "precargada" in out and "fantasma" in out, out
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, "skills", "otra"))
        open(os.path.join(tmp, "skills", "otra", "SKILL.md"), "w").write("x")
        make_plugin(tmp, {"alpha": NATIVO.format(hook="guard.sh").replace("skills:\n  - my-skill", "skills:\n  - otra")})
        os.makedirs(os.path.join(tmp, "hooks")); open(os.path.join(tmp, "hooks", "guard.sh"), "w").write("exit 0\n")
        code, out = run(tmp)
        assert code == 1 and "no está en `dependencies.skills`" in out, out

    # 14) `hooks:` del frontmatter cuyo command referencia un fichero inexistente → error
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": NATIVO.format(hook="no-existe.sh")})
        code, out = run(tmp)
        assert code == 1 and "no-existe.sh" in out and "[hooks]" in out, out

    # 15) `skills:` que precarga > 16 KB → AVISO token-diet (no error); precarga pequeña → sin aviso
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": NATIVO.format(hook="guard.sh")})
        os.makedirs(os.path.join(tmp, "hooks")); open(os.path.join(tmp, "hooks", "guard.sh"), "w").write("exit 0\n")
        code, out = run(tmp)
        assert code == 0 and "token-diet" not in out, out
        open(os.path.join(tmp, "skills", "my-skill", "SKILL.md"), "w").write("x" * (17 * 1024))
        code, out = run(tmp)
        assert code == 0 and "token-diet" in out and "precarga 17 KB" in out, out

    # 16) [debt-cleanup T-01c] hooks/*.json con bit ejecutable → AVISO (no error); sin bit → sin aviso
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        os.makedirs(os.path.join(tmp, "hooks"))
        hook = os.path.join(tmp, "hooks", "ok.sh")
        open(hook, "w").write("exit 0\n"); os.chmod(hook, 0o755)
        hj = os.path.join(tmp, "hooks", "hooks.json")
        open(hj, "w").write(json.dumps({"hooks": {"PostToolUse": [{"hooks": [
            {"type": "command", "command": "${CLAUDE_PLUGIN_ROOT}/hooks/ok.sh"}]}]}}))
        os.chmod(hj, 0o644)
        code, out = run(tmp, deny_exec=hj if os.name == "nt" else None)
        assert code == 0 and "no debería ser ejecutable" not in out, out
        os.chmod(hj, 0o755)
        code, out = run(tmp)
        assert code == 0 and "hooks/hooks.json: un .json no debería ser ejecutable" in out, out
        # 16b) versionado en git con modo 100644 pero bit ejecutable en el FS (montajes OneDrive/
        # Windows/WSL muestran todo como ejecutable) → manda el ÍNDICE: sin aviso.
        import subprocess as _sp
        if _sp.run(["git", "--version"], capture_output=True).returncode == 0:
            g = ["git", "-C", tmp]
            _sp.run(g + ["init", "-q"], check=True)
            _sp.run(g + ["-c", "core.fileMode=true", "add", "hooks/hooks.json"], check=True)
            _sp.run(g + ["update-index", "--chmod=-x", "hooks/hooks.json"], check=True)
            os.chmod(hj, 0o755)
            code, out = run(tmp)
            assert code == 0 and "no debería ser ejecutable" not in out, f"el índice manda\n{out}"

    # 17) [debt-cleanup T-04b] nombre genérico: skill compuesta `adversarial-review` sin aviso;
    #     skill `review` con aviso; command `setup` con aviso (regla original para commands)
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        for sk in ("adversarial-review", "review"):
            os.makedirs(os.path.join(tmp, "skills", sk))
            open(os.path.join(tmp, "skills", sk, "SKILL.md"), "w").write("x")
        os.makedirs(os.path.join(tmp, "commands"))
        open(os.path.join(tmp, "commands", "setup.md"), "w").write("# setup\n")
        open(os.path.join(tmp, "commands", "roadmap-status.md"), "w").write("# rs\n")
        code, out = run(tmp)
        assert code == 0, out
        assert "skill `adversarial-review`" not in out, out
        assert "skill `review`: nombre genérico" in out, out
        assert "command `setup`: nombre genérico" in out, out
        assert "command `roadmap-status`: nombre genérico" in out, out
        assert "3 avisos" in out, out

    # 18) [debt-cleanup T-04a] ci.yml.MANUAL-COPY vs .github/workflows/ci.yml: iguales → sin aviso;
    #     distintos → AVISO con el `cp` a ejecutar; sin copia en .github → sin aviso
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        open(os.path.join(tmp, "ci.yml.MANUAL-COPY"), "w").write("name: CI\n")
        code, out = run(tmp)
        assert code == 0 and "MANUAL-COPY" not in out, out
        os.makedirs(os.path.join(tmp, ".github", "workflows"))
        open(os.path.join(tmp, ".github", "workflows", "ci.yml"), "w").write("name: CI\n")
        code, out = run(tmp)
        assert code == 0 and "MANUAL-COPY" not in out, out
        open(os.path.join(tmp, ".github", "workflows", "ci.yml"), "w").write("name: CI\n# viejo\n")
        code, out = run(tmp)
        assert code == 0 and "difieren" in out and "cp ci.yml.MANUAL-COPY .github/workflows/ci.yml" in out, out

    # 19) [activation-reliability T-04] cobertura en evals/cases/: pieza sin caso positivo → AVISO (no error);
    #     con positivo → sin aviso; sin carpeta evals/cases/ → sin aviso (plugin consumidor)
    import shutil
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        code, out = run(tmp)
        assert code == 0 and "sin caso positivo" not in out, f"sin evals/cases no se avisa\n{out}"
        os.makedirs(os.path.join(tmp, "evals", "cases"))
        shutil.copy(os.path.join(ROOT, "evals", "check.py"), os.path.join(tmp, "evals", "check.py"))
        # `check.py` lleva bloques `--8<--` declarados en `copias.json` (ADR-016): si se copia el fichero
        # y no el registro, el linter avisa con razon de que hay copias sin declarar y este caso no mide
        # lo que dice medir. Se copia tambien el registro, como en un arbol de verdad.
        os.makedirs(os.path.join(tmp, "agent-kits", "shared"), exist_ok=True)
        shutil.copy(os.path.join(ROOT, "agent-kits", "shared", "copias.json"),
                    os.path.join(tmp, "agent-kits", "shared", "copias.json"))
        # solo el agente tiene caso positivo; la skill `my-skill` no tiene fichero
        open(os.path.join(tmp, "evals", "cases", "agent-alpha.json"), "w", encoding="utf-8").write(json.dumps({
            "target": "agent:alpha", "cases": [{"id": "alpha-literal", "prompt": "haz X por favor", "trigger": "literal",
                                                "expect": {"activates": True}}]}))
        # fichero con SOLO negativos → también cuenta como sin positivo
        open(os.path.join(tmp, "evals", "cases", "skill-my-skill.json"), "w", encoding="utf-8").write(json.dumps({
            "target": "skill:my-skill", "cases": [{"id": "my-skill-neg", "prompt": "otra cosa", "expect": {"activates": False}}]}))
        code, out = run(tmp)
        assert code == 0, out
        assert "skill:my-skill: sin caso positivo en evals/cases/skill-my-skill.json" in out, out
        assert "agent:alpha: sin caso positivo" not in out, out
        # añadido el positivo → desaparece el aviso
        open(os.path.join(tmp, "evals", "cases", "skill-my-skill.json"), "w", encoding="utf-8").write(json.dumps({
            "target": "skill:my-skill", "cases": [{"id": "my-skill-pos", "prompt": "usa my-skill", "trigger": "parafrasis",
                                                   "expect": {"activates": True}}]}))
        code, out = run(tmp)
        assert code == 0 and "sin caso positivo" not in out, out

    # 20) [activation-reliability T-04] description > 1.200 caracteres → AVISO token-diet (agente, y skill con
    #     bloque plegado `>` leído por el lector local cuando no hay evals/check.py); ≤ 1.200 → sin aviso
    with tempfile.TemporaryDirectory() as tmp:
        larga = ("Hace algo útil. " * 82).strip()          # ≈1.300 caracteres, con gatillo al final
        larga += ' Úsalo cuando el usuario diga "haz X".'
        assert len(larga) > 1200
        body = AGENT_OK.format(name="alpha").replace(
            'description: Hace algo útil. Úsalo cuando el usuario diga "haz X".', f"description: {larga}")
        make_plugin(tmp, {"alpha": body})
        open(os.path.join(tmp, "skills", "my-skill", "SKILL.md"), "w", encoding="utf-8").write(
            "---\nname: my-skill\ndescription: >\n  " + ("palabra " * 200).strip() + "\n---\n# skill\n")
        code, out = run(tmp)
        assert code == 0, out
        assert f"agent:alpha: description de {len(larga)} caracteres (> 600)" in out, out
        assert "skill:my-skill: description de 1599 caracteres (> 600)" in out, out
        # corta → sin aviso
        make_plugin(tmp + "/b", {"alpha": AGENT_OK.format(name="alpha")})
        code, out = run(tmp + "/b")
        assert code == 0 and "caracteres (>" not in out, out

    # 21) [plan-and-diet T-01] SKILL.md > 200 líneas → AVISO token-diet (skills cortas + references/);
    #     de 150 líneas → sin aviso. El umbral duro (250) lo impone tests/test_skill_size.py, no el linter.
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        open(os.path.join(tmp, "skills", "my-skill", "SKILL.md"), "w", encoding="utf-8").write(
            "---\nname: my-skill\ndescription: Corta. Úsala cuando el usuario diga \"x\".\n---\n" + "línea\n" * 197)
        code, out = run(tmp)
        assert code == 0, out
        assert "skill `my-skill`: SKILL.md de 201 líneas (> 200)" in out, out
        assert "references/<tema>.md" in out, out
        open(os.path.join(tmp, "skills", "my-skill", "SKILL.md"), "w", encoding="utf-8").write(
            "---\nname: my-skill\ndescription: Corta. Úsala cuando el usuario diga \"x\".\n---\n" + "línea\n" * 146)
        code, out = run(tmp)
        assert code == 0 and "SKILL.md de" not in out, out

    # 22) [plan-and-diet T-03] el aviso de copia manual está generalizado a TODO `*.yml.MANUAL-COPY`:
    #     headless.yml.MANUAL-COPY ≠ .github/workflows/headless.yml → aviso con el `cp` exacto; idénticos → nada
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        os.makedirs(os.path.join(tmp, ".github", "workflows"))
        open(os.path.join(tmp, "headless.yml.MANUAL-COPY"), "w").write("name: Headless\n")
        open(os.path.join(tmp, ".github", "workflows", "headless.yml"), "w").write("name: Headless\n# atrasada\n")
        code, out = run(tmp)
        assert code == 0, out
        assert "cp headless.yml.MANUAL-COPY .github/workflows/headless.yml" in out, out
        open(os.path.join(tmp, ".github", "workflows", "headless.yml"), "w").write("name: Headless\n")
        code, out = run(tmp)
        assert code == 0 and "difieren" not in out, out

    # 23) [roles-and-jira-flow T-01] disparador literal entrecomillado duplicado entre DOS piezas
    #     distintas → AVISO (heurístico ADR-011, no error, no bloquea); frases distintas → sin aviso
    with tempfile.TemporaryDirectory() as tmp:
        body = AGENT_OK.format(name="alpha").replace(
            'description: Hace algo útil. Úsalo cuando el usuario diga "haz X".',
            'description: Hace algo útil. Úsalo cuando el usuario diga "haz algo especial".')
        make_plugin(tmp, {"alpha": body})
        open(os.path.join(tmp, "skills", "my-skill", "SKILL.md"), "w", encoding="utf-8").write(
            '---\nname: my-skill\ndescription: Otra cosa. Úsala cuando el usuario diga "haz algo especial".\n---\n# skill\n')
        code, out = run(tmp)
        assert code == 0, f"es aviso, no error\n{out}"
        assert 'disparador duplicado "haz algo especial" en agent:alpha, skill:my-skill' in out, out
        # frase distinta entre las dos piezas → sin aviso
        open(os.path.join(tmp, "skills", "my-skill", "SKILL.md"), "w", encoding="utf-8").write(
            '---\nname: my-skill\ndescription: Otra cosa. Úsala cuando el usuario diga "haz otra cosa".\n---\n# skill\n')
        code, out = run(tmp)
        assert code == 0 and "disparador duplicado" not in out, out

    # 24) [roles-and-jira-flow T-fix1] el aviso de disparador duplicado, afinado:
    #     (a) plega ACENTOS y mayúsculas («revisión de código» ≡ «Revision de codigo»);
    #     (b) solo mira las frases de ≥3 palabras que siguen a «Úsalo/Úsala cuando…»
    #         → una cita corta, o una cita fuera de esa cola, ya NO avisan (era ruido).
    with tempfile.TemporaryDirectory() as tmp:
        body = AGENT_OK.format(name="alpha").replace(
            'description: Hace algo útil. Úsalo cuando el usuario diga "haz X".',
            'description: Hace algo útil. Úsalo cuando el usuario diga "revisión de código".')
        make_plugin(tmp, {"alpha": body})
        open(os.path.join(tmp, "skills", "my-skill", "SKILL.md"), "w", encoding="utf-8").write(
            '---\nname: my-skill\ndescription: Otra cosa. Úsala cuando el usuario diga '
            '"Revision de codigo".\n---\n# skill\n')
        code, out = run(tmp)
        assert code == 0, f"es aviso, no error\n{out}"
        assert 'disparador duplicado "revision de codigo" en agent:alpha, skill:my-skill' in out, out
        assert "sin acentos" in out, out

    with tempfile.TemporaryDirectory() as tmp:
        # cita CORTA (2 palabras) repetida en las dos piezas → sin aviso
        body = AGENT_OK.format(name="alpha").replace(
            'description: Hace algo útil. Úsalo cuando el usuario diga "haz X".',
            'description: Lee el "ledger canónico". Úsalo cuando el usuario diga "ledger canónico".')
        make_plugin(tmp, {"alpha": body})
        open(os.path.join(tmp, "skills", "my-skill", "SKILL.md"), "w", encoding="utf-8").write(
            '---\nname: my-skill\ndescription: Otra cosa. Úsala cuando el usuario diga '
            '"ledger canónico".\n---\n# skill\n')
        code, out = run(tmp)
        assert code == 0 and "disparador duplicado" not in out, out

    with tempfile.TemporaryDirectory() as tmp:
        # frase larga compartida pero ANTES del marcador de disparadores → sin aviso
        body = AGENT_OK.format(name="alpha").replace(
            'description: Hace algo útil. Úsalo cuando el usuario diga "haz X".',
            'description: Escribe el "informe de revisión adversarial" del ciclo. '
            'Úsalo cuando el usuario diga "audita el diseño".')
        make_plugin(tmp, {"alpha": body})
        open(os.path.join(tmp, "skills", "my-skill", "SKILL.md"), "w", encoding="utf-8").write(
            '---\nname: my-skill\ndescription: Lee el "informe de revisión adversarial". '
            'Úsala cuando el usuario diga "pásalo a PDF".\n---\n# skill\n')
        code, out = run(tmp)
        assert code == 0 and "disparador duplicado" not in out, out

    # 25) `.py` con símbolos y SIN el snippet de consola → aviso (no error) [windows-console T-01]
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        os.makedirs(os.path.join(tmp, "scripts"))
        with open(os.path.join(tmp, "scripts", "grita.py"), "w", encoding="utf-8") as f:
            f.write('import sys\nprint("✅ listo")\n')
        code, out = run(tmp)
        assert code == 0, f"es aviso, no error\n{out}"
        assert "grita.py" in out and "no reconfigura los streams AL ARRANCAR" in out, out
        assert "UnicodeEncodeError" in out and "GOT-005" in out, out

    # 26) el mismo fichero CON el snippet → sin aviso; y un `.py` solo-ASCII tampoco avisa
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        os.makedirs(os.path.join(tmp, "scripts"))
        with open(os.path.join(tmp, "scripts", "grita.py"), "w", encoding="utf-8") as f:
            f.write('import sys\nfor _s in (sys.stdin, sys.stdout, sys.stderr):\n'
                    '    try: _s.reconfigure(encoding="utf-8", errors="replace")\n'
                    '    except Exception: pass\nprint("✅ listo")\n')
        with open(os.path.join(tmp, "scripts", "mudo.py"), "w", encoding="utf-8") as f:
            f.write('print("plain ascii")\n')
        # las suites (`test_*.py`) y los fixtures del consumidor quedan fuera del criterio
        with open(os.path.join(tmp, "scripts", "test_grita.py"), "w", encoding="utf-8") as f:
            f.write('print("✅ suite")\n')
        os.makedirs(os.path.join(tmp, "evals", "fixtures", "project"))
        with open(os.path.join(tmp, "evals", "fixtures", "project", "app.py"), "w", encoding="utf-8") as f:
            f.write('print("✅ código del consumidor simulado")\n')
        code, out = run(tmp)
        assert code == 0 and "no reconfigura los streams" not in out, out

    # 27) la marca DENTRO de `main()`, con un print de símbolos a nivel de módulo antes → aviso.
    #     Antes se buscaba por subcadena (`CONSOLE_MARK in data`) y daba 0 avisos mientras el script
    #     reventaba igual bajo cp1252 [windows-console T-04].
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        os.makedirs(os.path.join(tmp, "scripts"))
        with open(os.path.join(tmp, "scripts", "tarde.py"), "w", encoding="utf-8") as f:
            f.write('import sys\nprint("⚠️  a nivel de módulo")\n\n\ndef main():\n'
                    '    for _s in (sys.stdin, sys.stdout, sys.stderr):\n'
                    '        try: _s.reconfigure(encoding="utf-8", errors="replace")\n'
                    '        except Exception: pass\n')
        code, out = run(tmp)
        assert code == 0, f"es aviso, no error\n{out}"
        assert "tarde.py" in out and "AL ARRANCAR" in out, out

    # 28) la marca SOLO citada en un docstring → aviso (no es una llamada, no protege nada) [T-04]
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        os.makedirs(os.path.join(tmp, "scripts"))
        with open(os.path.join(tmp, "scripts", "cita.py"), "w", encoding="utf-8") as f:
            f.write('"""Debería llamar a reconfigure(encoding="utf-8", errors="replace").\n"""\n'
                    'print("⚠️  sin snippet de verdad")\n')
        code, out = run(tmp)
        assert code == 0 and "cita.py" in out and "AL ARRANCAR" in out, out

    # 29) lado PADRE: capturar un subproceso en modo texto sin `encoding=` → aviso; con él, no [T-04]
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        os.makedirs(os.path.join(tmp, "scripts"))
        with open(os.path.join(tmp, "scripts", "padre.py"), "w", encoding="utf-8") as f:
            f.write('import subprocess\nr = subprocess.run(["git", "log"], capture_output=True, text=True)\n')
        code, out = run(tmp)
        assert code == 0, f"es aviso, no error\n{out}"
        assert "padre.py" in out and "modo texto SIN `encoding=`" in out and "línea 2" in out, out

        # el mismo fichero CON encoding, y uno que solo mira el returncode (bytes: no decodifica)
        with open(os.path.join(tmp, "scripts", "padre.py"), "w", encoding="utf-8") as f:
            f.write('import subprocess\nr = subprocess.run(["git", "log"], capture_output=True, '
                    'text=True, encoding="utf-8", errors="replace")\n'
                    'ok = subprocess.run(["git", "status"], capture_output=True).returncode == 0\n')
        code, out = run(tmp)
        assert code == 0 and "modo texto SIN" not in out, out

    # 30) lector de `stdin` ASCII PURO → aviso, aunque su fuente no tenga un solo símbolo. El lado
    #     que LEE no depende del fuente sino del payload: era el caso de `pick_asset.py`, la 28.ª
    #     pieza del repo, invisible para el criterio de T-04 [windows-console T-05].
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        os.makedirs(os.path.join(tmp, "scripts"))
        with open(os.path.join(tmp, "scripts", "lector.py"), "w", encoding="utf-8") as f:
            f.write('import json, sys\nprint(json.load(sys.stdin)["url"])\n')
        code, out = run(tmp)
        assert code == 0, f"es aviso, no error\n{out}"
        assert "lector.py" in out and "lee de `sys.stdin`" in out, out
        assert "imprime caracteres no ASCII" not in out, (
            f"el motivo del aviso debe ser SOLO la lectura de stdin\n{out}")

        # el mismo lector CON el snippet → sin aviso
        with open(os.path.join(tmp, "scripts", "lector.py"), "w", encoding="utf-8") as f:
            f.write('import json, sys\nfor _s in (sys.stdin, sys.stdout, sys.stderr):\n'
                    '    try: _s.reconfigure(encoding="utf-8", errors="replace")\n'
                    '    except Exception: pass\nprint(json.load(sys.stdin)["url"])\n')
        code, out = run(tmp)
        assert code == 0 and "no reconfigura los streams" not in out, out

    # 31) `sys.stdin` citado en un comentario o dentro de una cadena NO cuenta como lectura: el
    #     criterio es `ast`, no `grep`, y un fichero ASCII sin lectura real queda fuera [T-05].
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        os.makedirs(os.path.join(tmp, "scripts"))
        with open(os.path.join(tmp, "scripts", "menciona.py"), "w", encoding="utf-8") as f:
            f.write('# algun dia leera de sys.stdin\nprint("usa sys.stdin")\n')
        code, out = run(tmp)
        assert code == 0 and "no reconfigura los streams" not in out, out

    # 32) los dos motivos a la vez → el aviso los NOMBRA a los dos (el mensaje no miente) [T-05]
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        os.makedirs(os.path.join(tmp, "scripts"))
        with open(os.path.join(tmp, "scripts", "ambos.py"), "w", encoding="utf-8") as f:
            f.write('import sys\nprint("⚠️ ", sys.stdin.read())\n')
        code, out = run(tmp)
        assert code == 0, f"es aviso, no error\n{out}"
        assert "imprime caracteres no ASCII y lee de `sys.stdin`" in out, out

    # 33-36) docs/knowledge/README.md: biyección ficheros ↔ filas + «Área» (memory-retrieval T-04) → ERROR
    def make_knowledge(tmp, filas, ficheros=("adr/ADR-001-a.md", "gotchas/GOT-001-g.md")):
        kn = os.path.join(tmp, "docs", "knowledge")
        for rel in ficheros:
            os.makedirs(os.path.dirname(os.path.join(kn, rel)), exist_ok=True)
            open(os.path.join(kn, rel), "w", encoding="utf-8").write("---\nid: X\n---\n# x\n")
        cab = "| Entrada | ID | Tipo | Área | Estado | Fuente |\n|---|---|---|---|---|---|\n"
        open(os.path.join(kn, "README.md"), "w", encoding="utf-8").write(cab + "\n".join(filas) + "\n")

    fila_adr = "| [`adr/ADR-001-a.md`](adr/ADR-001-a.md) — a | ADR-001 | ADR | Hooks / implementer | aceptada | `x` |"
    fila_got = "| [`gotchas/GOT-001-g.md`](gotchas/GOT-001-g.md) — g | GOT-001 | Gotcha | Tests / CI | aceptada | `x` |"
    # 33) índice correcto → exit 0
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        make_knowledge(tmp, [fila_adr, fila_got])
        code, out = run(tmp)
        assert code == 0 and "0 errores" in out, out
    # 34) entrada sin fila → ERROR que nombra el fichero
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        make_knowledge(tmp, [fila_adr])
        code, out = run(tmp)
        assert code == 1 and "gotchas/GOT-001-g.md: entrada sin fila" in out, out
    # 35) fila sin «Área» → ERROR que nombra el ID (para los ADR el área solo vive en la fila)
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        make_knowledge(tmp, [fila_adr.replace("| Hooks / implementer |", "|  |"), fila_got])
        code, out = run(tmp)
        assert code == 1 and "(ADR-001): fila sin «Área»" in out, out
    # 36) fila que enlaza a un fichero inexistente → ERROR (la biyección va en los dos sentidos);
    #     y sin docs/knowledge/ (plugin consumidor recién instalado) no se comprueba nada.
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        make_knowledge(tmp, [fila_adr, fila_got, fila_got.replace("GOT-001-g", "GOT-002-h").replace("GOT-001", "GOT-002")])
        code, out = run(tmp)
        assert code == 1 and "(GOT-002): enlaza a `gotchas/GOT-002-h.md`, que no existe" in out, out
    with tempfile.TemporaryDirectory() as tmp:
        make_plugin(tmp, {"alpha": AGENT_OK.format(name="alpha")})
        code, out = run(tmp)
        assert code == 0 and "knowledge" not in out, out

    # 37) Frontmatter que un parser YAML de verdad rechaza — lo que GitHub pinta como «Error in
    #     user YAML: (<unknown>): mapping values not allowed in this context»: un escalar PLANO con
    #     `: ` dentro, o un placeholder `{{X}}` (que YAML lee como mapa en flujo con clave no
    #     escalar). Y lo que NO puede denunciar: bloque `>`, entrecomillado, valor que es SOLO un
    #     comentario y colección en flujo (`tokens_reales: { … }` de los ledgers es válido).
    #     El veredicto se cruzó con PyYAML (que no es dependencia del repo) sobre los 187 .md el
    #     2026-09-08: coincide en todos.
    rompen = [
        'description: Hace X: y luego Y. Úsalo cuando el usuario diga "haz X".',
        "estado: aceptada (validada: usuario, 2026-01-01)",
        "design: {{SLUG}}",
    ]
    validos = [
        'description: "Con dos puntos: pero entrecomillado."',
        "otra_clave:                  # handoff: la spec se presupuesta con evaluator",
        "tokens_reales: { entrada: 40, salida: 16, cache_lectura: 2091654 }",
        "eur: 1.52                    # verificado con rates-verify (Opus 4.8; caché) el 2026-08-18",
    ]
    for linea in rompen:
        with tempfile.TemporaryDirectory() as tmp:
            body = AGENT_OK.format(name="alpha").replace("---\n# alpha", linea + "\n---\n# alpha")
            make_plugin(tmp, {"alpha": body})
            code, out = run(tmp)
            assert code == 1, f"esperaba error con `{linea[:40]}`\n{out}"
            assert "YAML inválido" in out or "mapa en flujo" in out, f"mensaje inesperado\n{out}"
    for linea in validos:
        with tempfile.TemporaryDirectory() as tmp:
            body = AGENT_OK.format(name="alpha").replace("---\n# alpha", linea + "\n---\n# alpha")
            make_plugin(tmp, {"alpha": body})
            code, out = run(tmp)
            assert "YAML inválido" not in out and "mapa en flujo" not in out, \
                f"falso positivo con `{linea[:40]}`\n{out}"
    # Y el bloque plegado `>`, que es el arreglo recomendado para textos largos.
    with tempfile.TemporaryDirectory() as tmp:
        body = AGENT_OK.format(name="alpha").replace(
            'description: Hace algo útil. Úsalo cuando el usuario diga "haz X".',
            'description: >\n  Hace X: y luego Y. Úsalo cuando el usuario diga "haz X".')
        make_plugin(tmp, {"alpha": body})
        code, out = run(tmp)
        assert code == 0, f"el bloque `>` es el arreglo bueno; no puede fallar\n{out}"
        assert "YAML inválido" not in out, out

    casos_copias_declaradas()
    casos_copias_registro_fino()
    casos_copias_por_copia()
    casos_copias_forma_de_definicion()
    casos_citas_rutas()
    caso_citas_rutas_skill_knowledge_services()
    casos_citas_comandos()
    caso_citas_comandos_exit_resume()
    caso_citas_comandos_skills_nativo()
    casos_matriz_contratos()
    casos_citas_en_docs()
    caso_citas_memoria_local()
    casos_cita_de_comando_con_argumento()
    casos_matriz_fila_en_negrita()
    casos_tolerancias_caducadas()
    casos_claves_frontmatter_skill()

    print("test_lint_plugin: OK")


if __name__ == "__main__":
    main()



def test_description_warns_above_six_hundred(tmp_path):
    trigger = ' ' + chr(218) + 'salo cuando el usuario diga "haz X".'
    description = 'x' * (601 - len(trigger)) + trigger
    lines = AGENT_OK.format(name='alpha').splitlines()
    lines = ['description: ' + description if line.startswith('description:') else line for line in lines]
    make_plugin(str(tmp_path), {'alpha': '\n'.join(lines) + '\n'})
    code, out = run(str(tmp_path))
    assert code == 0
    assert 'agent:alpha: description de 601 caracteres (> 600)' in out


def test_repository_descriptions_fit_six_hundred():
    from pathlib import Path
    spec = importlib.util.spec_from_file_location('description_lint', SCRIPT)
    lint = importlib.util.module_from_spec(spec);spec.loader.exec_module(lint)
    paths = [*Path(ROOT, 'agents').glob('*.md'), *Path(ROOT, 'skills').glob('*/SKILL.md'), *Path(ROOT, 'commands').glob('*.md')]
    oversized = []
    for path in paths:
        data = lint.parse_frontmatter(path.read_text(encoding='utf-8')) or {}
        if len(data.get('description', '')) > 600:
            oversized.append((str(path.relative_to(ROOT)), len(data['description'])))
    assert not oversized, oversized


def _comando_y_skill(tmp, invocable):
    make_plugin(str(tmp), {'alpha': AGENT_OK.format(name='alpha')})
    os.makedirs(os.path.join(str(tmp), 'commands'))
    open(os.path.join(str(tmp), 'commands', 'duplo.md'), 'w', encoding='utf-8').write(
        '---\ndescription: Hace algo con el comando. Úsalo cuando el usuario diga "haz duplo".\n---\n# /duplo\n')
    os.makedirs(os.path.join(str(tmp), 'skills', 'duplo'))
    open(os.path.join(str(tmp), 'skills', 'duplo', 'SKILL.md'), 'w', encoding='utf-8').write(
        '---\nname: duplo\ndescription: Hace algo con la skill. Úsala cuando el usuario diga "haz duplo".\n'
        f'user-invocable: {invocable}\n---\n# duplo\n')


def test_colision_comando_skill_es_error(tmp_path):
    """T-03 (plugin-audit-2): un comando y una skill `user-invocable` con el mismo nombre chocan en
    Claude Code (`/duplo` dos veces): el linter lo da como ERROR."""
    _comando_y_skill(tmp_path, 'true')
    code, out = run(str(tmp_path))
    assert code == 1 and 'colisión' in out and 'duplo' in out, out


def test_colision_comando_skill_no_salta_si_la_skill_no_es_invocable(tmp_path):
    _comando_y_skill(tmp_path, 'false')
    code, out = run(str(tmp_path))
    assert 'colisión' not in out, out


def _skill(tmp, carpeta, texto, bom=False):
    os.makedirs(os.path.join(str(tmp), 'skills', carpeta), exist_ok=True)
    with open(os.path.join(str(tmp), 'skills', carpeta, 'SKILL.md'), 'wb') as fh:
        fh.write((b'\xef\xbb\xbf' if bom else b'') + texto.encode('utf-8'))


def _comando(tmp, nombre):
    make_plugin(str(tmp), {'alpha': AGENT_OK.format(name='alpha')})
    os.makedirs(os.path.join(str(tmp), 'commands'), exist_ok=True)
    open(os.path.join(str(tmp), 'commands', nombre + '.md'), 'w', encoding='utf-8').write(
        '---\ndescription: Hace algo con el comando. Úsalo cuando el usuario diga "haz duplo".\n---\n# /' + nombre + '\n')


def test_colision_comando_skill_se_busca_por_name_y_no_por_carpeta(tmp_path):
    """T-03 fix1 (gap 15): lo que se invoca es el `name:` de la skill; una carpeta con otro nombre
    que declara `name: duplo` choca con `/duplo` igual."""
    _comando(tmp_path, 'duplo')
    _skill(tmp_path, 'otra-carpeta', '---\nname: duplo\ndescription: Hace algo. Úsala cuando digan "duplo".\n---\n# x\n')
    code, out = run(str(tmp_path))
    assert code == 1 and 'colisión' in out and 'duplo' in out, out


def test_colision_comando_skill_no_salta_si_name_es_otro_aunque_la_carpeta_coincida(tmp_path):
    _comando(tmp_path, 'duplo')
    _skill(tmp_path, 'duplo', '---\nname: distinta\ndescription: Hace algo. Úsala cuando digan "distinta".\n---\n# x\n')
    code, out = run(str(tmp_path))
    assert 'colisión' not in out, out


def test_colision_comando_skill_con_bom_y_user_invocable_false_no_cuenta_como_invocable(tmp_path):
    """T-03 fix1 (gap 15): un `SKILL.md` con BOM no tenía frontmatter para el linter y se daba por invocable."""
    _comando(tmp_path, 'duplo')
    _skill(tmp_path, 'duplo', '---\nname: duplo\ndescription: Hace algo. Úsala cuando digan "duplo".\n'
           'user-invocable: false\n---\n# x\n', bom=True)
    code, out = run(str(tmp_path))
    assert 'colisión' not in out, out


def test_suite_legada_main():
    """T-23 fix1 (gap 1): los casos de `main()` solo colgaban de `__main__`; la CI ya no ejecuta scripts,
    así que pytest los recoge por aquí (`test_ningun_caso_de_la_ci_queda_solo_en_main`)."""
    main()


# Invariante de clase con puerta (T-45, de `tests/test_repo_rules_out_of_agents.py`): ningún agente nombra
# `export-interop` ni `CONTRACTS.md`; las reglas E2/E3 de ESTE repo viven en
# `skills/project-extensions/references/custom-agents-repo.md` (CONTRACTS E2/E3, CLAUDE.md).
def _lint_module():
    spec = importlib.util.spec_from_file_location('repo_rules_lint', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_un_agente_que_nombra_las_reglas_del_repo_es_error(tmp_path):
    body = AGENT_OK.format(name='alpha') + 'Regenera con `python3 scripts/export-interop.py`.\n'
    make_plugin(str(tmp_path), {'alpha': body, 'beta': AGENT_OK.format(name='beta') + 'Lee docs/agents/CONTRACTS.md.\n'})
    code, out = run(str(tmp_path))
    assert code == 1, out
    assert 'alpha.md: nombra `export-interop`' in out and 'beta.md: nombra `CONTRACTS.md`' in out, out
    assert 'custom-agents-repo.md' in out, out


def test_un_agente_sin_reglas_del_repo_pasa(tmp_path):
    make_plugin(str(tmp_path), {'alpha': AGENT_OK.format(name='alpha') + 'Regenera lo generado en la misma tarea.\n'})
    code, out = run(str(tmp_path))
    assert code == 0 and 'nombra `' not in out, out


def test_ningun_agente_del_repo_nombra_las_reglas_del_repo():
    check = getattr(_lint_module(), 'lint_agentes_sin_reglas_del_repo', None)
    assert check is not None and check(os.path.join(ROOT, 'agents')) == []


# T-09 (auditoria-astra, hallazgo 19): un grupo de hooks inerte o malformado es un error con el evento
# afectado; nunca un `TypeError` ni un silencio (`hooks: {}`, `[]`, `null`, ausente, grupo o handler que no
# son objetos).
def _hooks_json(tmp, grupos, evento="PostToolUse"):
    os.makedirs(os.path.join(tmp, "hooks"), exist_ok=True)
    with open(os.path.join(tmp, "hooks", "hooks.json"), "w", encoding="utf-8") as f:
        f.write(json.dumps({"hooks": {evento: grupos}}))


GRUPOS_INVALIDOS = {
    "objeto": [{"matcher": "Write", "hooks": {}}],
    "lista_vacia": [{"matcher": "Write", "hooks": []}],
    "null": [{"matcher": "Write", "hooks": None}],
    "ausente": [{"matcher": "Write"}],
    "grupo_no_objeto": ["Write"],
    "handler_no_objeto": [{"hooks": ["bash x.sh"]}],
}


def test_grupo_hooks_invalido_es_error_con_el_evento(tmp_path):
    lint = _lint_module()
    for caso, grupos in GRUPOS_INVALIDOS.items():
        tmp = str(tmp_path / caso)
        _hooks_json(tmp, grupos, evento="SessionStart")
        errs, _ = lint.lint_hooks(tmp)
        assert len(errs) == 1, (caso, errs)
        assert "[SessionStart]" in errs[0] and "grupo 1" in errs[0], (caso, errs)


def test_grupo_hooks_invalido_null_no_rompe_el_linter(tmp_path):
    make_plugin(str(tmp_path), {"alpha": AGENT_OK.format(name="alpha")})
    _hooks_json(str(tmp_path), [{"hooks": None}])
    code, out = run(str(tmp_path))
    assert code == 1 and "Traceback" not in out and "[PostToolUse]" in out, out


def test_grupo_hooks_valido_sigue_sin_errores(tmp_path):
    tmp = str(tmp_path)
    _hooks_json(tmp, [{"matcher": "Write", "hooks": [{"type": "command", "command": "true"}]}])
    errs, _ = _lint_module().lint_hooks(tmp)
    assert errs == [], errs


def test_native_cli_references_and_explicit_namespace(tmp_path):
    root = str(tmp_path)
    make_plugin(root, {'alpha': AGENT_OK.format(name='alpha')})
    _escribe(root, 'commands/setup.md', "# setup\nUsa `/custom-agents:setup`.\n")
    _escribe(root, 'commands/retro.md', "# retro\nUsa `/other:retro`.\n")
    _escribe(root, 'docs/cli.md', ' '.join('`/' + name + '`' for name in
             'hooks usage status context model effort compact mcp fast fork hookz'.split()))
    for manifest in ('{}', 'null', '{', '{"name":"different"}', '{"name":"custom-agents"}'):
        _escribe(root, '.claude-plugin/plugin.json', manifest)
        code, out = run(root)
        assert code == 0, out
        assert ('command `setup`: nombre genérico' in out) == ('custom-agents' not in manifest), out
        assert 'command `retro`: nombre genérico' in out, out
        assert '/hookz' in out and out.count('cita el comando') == 1, out
