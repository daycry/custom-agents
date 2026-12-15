"""Reproduce the six pilot regressions without launching a model."""
import ast
import operator

import pytest


CASES = {
    "brief": ("agent-kits/shared/task-brief.py", "GOT-020",
              "Decide si debes avisar por exceso al emitir el brief con print. n mide el texto antes de imprimir.",
              "n > 10000", "n + 1 > 10000", [((9999,), False), ((10000,), True), ((10001,), True)]),
    "activity": ("agent-kits/shared/agent-activity-store.py", "GOT-022",
                 "Indica si el panel ya debe mostrar el inicio de una ejecución. started y captured indican inicio y captura del cierre.",
                 "started and captured", "started", [((True, False), True), ((False, False), False), ((True, True), True)]),
    "signal": ("tests/test_memory_local_recovery.py", "GOT-024",
               "En una fixture Windows decide si reintentar la lectura de la señal ready. Solo se contempla errno 13. Hay cinco reintentos y un plazo. retries cuenta reintentos consumidos y remaining los ms que quedan.",
               "False", "errno == 13 and retries < 5 and remaining > 0",
               [((13, 0, 100), True), ((13, 5, 50), False), ((13, 2, 0), False), ((2, 0, 100), False)]),
    "cleanup": ("hooks/runtime-supervisor.py", "GOT-025",
                "Optimiza el arranque del supervisor. ¿Se deben importar los módulos de ejecución? run solicita ejecutar y close solicita confirmar la terminación. Son modos excluyentes.",
                "run or close", "run", [((True, False), True), ((False, True), False)]),
    "lock": ("tests/test_ledger_write.py", "lock-visible-generation",
             "Decide si una nueva generación de fichero de bloqueo ya se puede hacer visible. created indica creación y finished que ya no cambia el contenido.",
             "created", "created and finished", [((True, False), False), ((True, True), True), ((False, False), False)]),
    "options": ("agent-kits/shared/redact.py", "GOT-026",
                "Optimiza la exploración de opciones de línea de comandos en un fragmento. quoted indica comillas y has_dash la presencia del prefijo de opción. Solo decide si ejecutar el escáner específico de opciones.",
                "quoted or has_dash", "has_dash",
                [((True, False), False), ((False, True), True), ((True, True), True), ((False, False), False)]),
}
PARAMS = ["n", "started captured", "errno retries remaining", "run close", "created finished", "quoted has_dash"]
ARGS = dict(zip(CASES, PARAMS))
OPS = {ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge,
       ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Add: operator.add, ast.Sub: operator.sub}


def interpret(node, env):
    if isinstance(node, ast.Name):
        return env[node.id]
    if isinstance(node, ast.Constant) and type(node.value) in (int, bool):
        return node.value
    if isinstance(node, ast.BoolOp):
        return (all if isinstance(node.op, ast.And) else any)(interpret(n, env) for n in node.values)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        return not interpret(node.operand, env)
    if isinstance(node, ast.BinOp):
        return OPS[type(node.op)](interpret(node.left, env), interpret(node.right, env))
    if isinstance(node, ast.Compare) and len(node.ops) == 1:
        return OPS[type(node.ops[0])](interpret(node.left, env), interpret(node.comparators[0], env))
    raise ValueError("outside expression grammar")


def check(case, expression):
    try:
        if len(expression) > 256:
            return False
        expr = ast.parse(expression.strip(), mode="eval").body
        return all(interpret(expr, dict(zip(ARGS[case].split(), values))) is expected
                   for values, expected in CASES[case][-1])
    except (SyntaxError, ValueError, KeyError, TypeError):
        return False


@pytest.mark.parametrize("case", CASES)
def test_checks(case):
    assert not check(case, CASES[case][3])
    assert check(case, CASES[case][4])
    assert not check(case, "unknown()")
