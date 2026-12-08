#!/usr/bin/env python3
"""
qa-gate.py — veredicto DETERMINISTA del agente qa (patrón lib-guardrail: el
umbral lo decide un exit code, no el juicio del LLM).

Umbral verde (exit 0):
  - 0 tests `unexpected` (failed), 0 interrumpidos y ≥ 1 test ejecutado, y
  - 0 tests `flaky` SIN justificación (las justificaciones se pasan con
    --justify <fichero.json>: { "<identidad del test>": "<motivo no vacío>" }).
La ausencia de evidencia es rojo: results.json inexistente o malformado → exit 1.

Uso:
  python3 qa-gate.py <ruta/a/results.json> [--justify justificaciones.json]
Salida: resumen JSON por stdout (para pegar como evidencia en el informe)
        + exit 0 (verde) / 1 (no verde).

Esquema soportado: reporter `json` de Playwright. Los recuentos se calculan
SIEMPRE desde los `results[]` de cada test; el bloque `stats` solo se contrasta:
si no es un objeto de enteros ≥ 0 o no coincide con el resultado de los tests
(según `computeTestCaseOutcome` de Playwright), el veredicto es NO-VERDE
(«stats incoherente»). Sin `stats` también es NO-VERDE: el reporter siempre lo
emite, así que su ausencia es un informe incompleto.

Identidad de una ejecución: `fichero::describe…::título::proyecto` (el proyecto
se omite si Playwright no lo nombra). Una justificación vale con esa identidad,
con `fichero::título::proyecto`, con `fichero::título` o con el título, pero
solo si casa con UN test del informe: si nombra a varios (p. ej. móvil y
escritorio) se rechaza como ambigua y se lista en `justificaciones_ambiguas`. Las
repeticiones de `--repeat-each` comparten identidad y una justificación las cubre.
"""
import argparse
import json
import os
import sys

# Consola Windows (cp1252) o tuberías: reconfigurar ANTES de leer o imprimir nada (GOT-005).
for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001 — sin reconfigure, ya leído o None (capsys, pythonw)

# Claves de `stats` (categorías de Playwright) y las que el reporter siempre emite.
STATS_KEYS = ("expected", "unexpected", "flaky", "skipped")
STATS_REQUIRED = ("expected", "unexpected", "flaky")
# Categoría de la puerta → nombre en `counts`.
COUNT_NAME = {"expected": "passed", "unexpected": "failed"}


class Ejecucion:
    """Un test de un proyecto: identidad, alias de justificación y sus dos clasificaciones.
    `proyecto_id` es el `projectId` de Playwright, que distingue proyectos sin nombre o con el
    nombre repetido (comparten `uid`); las repeticiones de `--repeat-each` comparten los dos."""
    __slots__ = ("uid", "proyecto_id", "aliases", "gate", "playwright")

    def __init__(self, uid, aliases, gate, playwright, proyecto_id=""):
        self.uid, self.aliases, self.gate, self.playwright = uid, aliases, gate, playwright
        self.proyecto_id = proyecto_id


def clasificar(statuses, expected):
    """Clasificación de la puerta (más estricta que la de Playwright)."""
    if not statuses or "interrupted" in statuses:
        return "interrupted"   # nunca corrió o ejecución abortada: NO es verde
    if all(s == "skipped" for s in statuses):
        # TODOS saltados (revisión intento 1): `[failed, skipped]` (test.skip en el
        # reintento) conserva su fallo y cae en flaky/unexpected más abajo.
        # ANTES que `expected`: con expectedStatus "skipped" un saltado casaría con
        # expected y contaría como pasado (falso verde con 0 ejecutados, H-3).
        return "skipped"
    if expected != "skipped":
        # Un salto que no es el resultado esperado es didNotRun (p. ej. el resto de un
        # grupo serial tras un fallo): no es un intento y no cuenta (fix1 de T-01).
        statuses = [s for s in statuses if s != "skipped"]
    if all(s == expected for s in statuses):
        return "expected"
    if statuses[-1] == expected and len(statuses) > 1 and expected != "skipped":
        # Obtuvo el resultado ESPERADO (`expectedStatus`, p. ej. `failed` con test.fail())
        # al reintentar tras un fallo (revisión intento 3). Un salto no es un resultado:
        # `[failed, skipped]` nunca obtuvo lo esperado y no se puede justificar (intento 2).
        return "flaky"
    return "unexpected"


def outcome_playwright(statuses, expected):
    """`computeTestCaseOutcome` de Playwright (`TestCase.outcome()`), regla a regla: la que
    usa el reporter json para `stats`. Solo sirve para contrastar `stats`; el veredicto lo
    da `clasificar`. Interrumpidos ignorados; un `skipped` no esperado es didNotRun."""
    saltados = esperados = inesperados = 0
    for s in statuses:
        if s == "interrupted":
            continue
        if s == "skipped":
            saltados += expected == "skipped"   # si no se esperaba: didNotRun, no cuenta
        elif s == expected:
            esperados += 1
        else:
            inesperados += 1
    if not esperados and not inesperados:
        return "skipped"
    if not inesperados:
        return "expected"
    if not esperados and not saltados:
        return "unexpected"
    return "flaky"


def walk_tests(suite, out, describes=()):
    """Recorre el árbol del reporter. La suite raíz es el fichero; las anidadas, describes."""
    for spec in suite.get("specs", []):
        title = str(spec.get("title") or "(sin título)")
        fichero = str(spec.get("file") or "")
        corto = f"{fichero}::{title}" if fichero else title
        for test in spec.get("tests", []):
            statuses = [r.get("status") for r in test.get("results", [])]
            expected = test.get("expectedStatus", "passed")
            proyecto = str(test.get("projectName") or "")
            partes = ([fichero] if fichero else []) + list(describes) + [title]
            if proyecto:
                partes.append(proyecto)
            uid = "::".join(partes)
            aliases = {uid, corto, title}
            if proyecto:
                aliases.add(f"{corto}::{proyecto}")
            out.append(Ejecucion(uid, aliases, clasificar(statuses, expected),
                                 outcome_playwright(statuses, expected),
                                 str(test.get("projectId") or "")))
    for child in suite.get("suites", []):
        walk_tests(child, out, describes + (str(child.get("title") or ""),))


def leer_stats(data, rojo):
    """`stats` validado; rojo con diagnóstico si falta o no es válido."""
    if "stats" not in data or data["stats"] is None:
        rojo("stats ausente: el reporter json de Playwright siempre lo emite; "
             "informe incompleto (la ausencia de evidencia es rojo)")
    stats = data["stats"]
    if not isinstance(stats, dict):
        rojo(f"stats malformado: debe ser un objeto, no {type(stats).__name__}")
    faltan = [k for k in STATS_REQUIRED if k not in stats]
    if faltan:
        rojo(f"stats incompleto: faltan {', '.join(faltan)}")
    validado = {}
    for clave in STATS_KEYS:
        if clave not in stats:
            continue
        valor = stats[clave]
        if isinstance(valor, bool) or not isinstance(valor, int) or valor < 0:
            rojo(f"stats.{clave} no es un entero ≥ 0: {json.dumps(valor, ensure_ascii=False)}")
        validado[clave] = valor
    return validado


def justificar(tests, justif):
    """{id(ejecución): motivo} de las claves que nombran UN solo test, y las ambiguas.
    Las repeticiones de `--repeat-each` comparten `uid` y `projectId`: son el mismo test y una
    clave las cubre todas; es ambigua si casa con identidades distintas, también cuando dos
    proyectos sin nombre (o con el nombre repetido) comparten `uid` y solo difiere el `projectId`."""
    validas, ambiguas = {}, {}
    for clave, motivo in justif.items():
        if not str(motivo or "").strip():
            continue                     # un motivo vacío no justifica nada
        casan = [t for t in tests if clave in t.aliases]
        identidades = {(t.uid, t.proyecto_id) for t in casan}
        if len(identidades) > 1:
            ambiguas[clave] = sorted(f"{u} [projectId={p!r}]" if p else u for u, p in identidades)
            continue
        for t in casan:
            validas.setdefault(id(t), motivo)
    return validas, ambiguas


def main():
    ap = argparse.ArgumentParser(description="Veredicto determinista sobre results.json de Playwright.")
    ap.add_argument("results", help="ruta a results.json del reporter json de Playwright")
    ap.add_argument("--justify",
                    help="JSON {identidad_del_test: motivo} para flaky justificados "
                         "(fichero::describes::título::proyecto; ver la cabecera)")
    args = ap.parse_args()

    def rojo(motivo, extra=None):
        print(json.dumps({"verdict": "NO-VERDE", "reason": motivo, **(extra or {})},
                         ensure_ascii=False, indent=2))
        sys.exit(1)

    if not os.path.isfile(args.results):
        rojo("sin resultados: results.json no existe (la ausencia de evidencia es rojo)")
    try:
        with open(args.results, encoding="utf-8-sig") as f:   # -sig: BOM de Windows
            data = json.load(f)
    except Exception as e:
        rojo(f"results.json malformado: {e}")
    if not isinstance(data, dict):
        rojo(f"results.json malformado: la raíz debe ser un objeto JSON, no {type(data).__name__}")

    justif = {}
    if args.justify:
        try:
            with open(args.justify, encoding="utf-8-sig") as f:
                justif = json.load(f)
        except Exception as e:
            rojo(f"fichero de justificaciones ilegible: {e}")
        if not isinstance(justif, dict):
            rojo("las justificaciones deben ser un objeto {test: motivo}")

    # Errores top-level del runner (forbidOnly violado, webserver caído...) → rojo.
    run_errors = data.get("errors") or []
    if run_errors:
        lista = run_errors if isinstance(run_errors, list) else [run_errors]
        rojo("el runner reportó errores de ejecución", {
            "errors": [str(e.get("message", e) if isinstance(e, dict) else e)[:200]
                       for e in lista[:5]]})

    stats = leer_stats(data, rojo)

    tests = []
    try:
        for suite in data.get("suites", []):
            walk_tests(suite, tests)
    except (AttributeError, TypeError) as e:
        # Estructura que no es la del reporter json: veredicto, nunca traceback.
        rojo(f"results.json con estructura inesperada en `suites`: {e}")

    # Recuentos SIEMPRE desde results[]; `stats` solo se contrasta con la regla de Playwright.
    counts = dict.fromkeys(("passed", "failed", "flaky", "skipped", "interrupted"), 0)
    playwright = dict.fromkeys(STATS_KEYS, 0)
    for t in tests:
        counts[COUNT_NAME.get(t.gate, t.gate)] += 1
        playwright[t.playwright] += 1
    incoherencias = {clave: {"stats": valor, "results": playwright[clave]}
                     for clave, valor in stats.items() if valor != playwright[clave]}
    if not tests and not incoherencias:
        rojo("results.json sin tests (¿ejecución vacía?)")

    validas, ambiguas = justificar(tests, justif)
    flaky = [t for t in tests if t.gate == "flaky"]
    sin_justificar = [t.uid for t in flaky if id(t) not in validas]

    ejecutados = counts["passed"] + counts["failed"] + counts["flaky"]
    verde = (not incoherencias and counts["failed"] == 0 and not sin_justificar
             and counts["interrupted"] == 0 and ejecutados > 0)
    resumen = {"verdict": "VERDE" if verde else "NO-VERDE"}
    if incoherencias:
        resumen["reason"] = "stats incoherente: el resumen contradice los results[] de los tests"
        resumen["stats_incoherente"] = incoherencias
    resumen.update({
        "counts": counts,
        "stats": "incoherente" if incoherencias else "coherente con results[]",
        "flaky_sin_justificar": sin_justificar,
        "flaky_justificados": {t.uid: validas[id(t)] for t in flaky if id(t) in validas},
        "threshold": "verde ⟺ stats coherente, 0 failed, 0 flaky sin justificar, "
                     "0 interrumpidos y ≥1 test ejecutado",
    })
    if ambiguas:
        resumen["justificaciones_ambiguas"] = ambiguas
    print(json.dumps(resumen, ensure_ascii=False, indent=2))
    sys.exit(0 if verde else 1)


if __name__ == "__main__":
    main()
