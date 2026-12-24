#!/usr/bin/env python3
"""
ledger-archive.py — archivado DETERMINISTA de la historia cerrada del ledger canónico `tasks.md`.

`tasks.md` crece sin límite y acaba superando el tope de lectura acotada de 256 KiB
(`local-read.py` `MAX_BYTES`, que usan la retoma `progress-report.py resume` y `plan-review.py`).
Lo que más pesa es historia ya cerrada: secciones `## Revisión de dos lentes — intento N`
superadas campos `- **Verificación**:` y párrafos `**Notas**:` con narrativa acumulada. Este script la traslada a
`<carpeta>/execution-history.md` con los bytes intactos y su SHA-256, y deja en el ledger un
puntero por bloque. Sustituye al traslado a mano (`## Traslado AAAA-MM-DD …`).

A) Secciones de revisión archivables. Candidata si (a) ninguna de sus filas está pendiente
   (`gap_pendiente`), (b) no es la última sección de revisión del fichero y (c) una sección
   POSTERIOR la supera (sus menciones efectivas incluyen todas las de esta). Selección POR
   INVARIANTE: de la más antigua a la más reciente, una candidata se archiva solo si, al quitarla,
   para TODAS las tareas `T-NN` (las del ledger y las citadas en revisiones) siguen idénticos
   `filas_pendientes_de_tarea` (intento y filas: gap/tarea/grado) y `ultimo_intento_para`, el
   intento máximo global no cambia, la lista de tareas tampoco y NINGUNA sección que queda cambia
   sus menciones efectivas (una ronda anónima «sin gaps» no pasa a heredar de otra). Así
   `jira-flow aprobado`, el brief de `task-brief.py` y `ledger-lint` dan lo mismo antes y después.
   Las pasadas se repiten hasta el punto fijo: una segunda ejecución no archiva nada. Cada sección
   archivada deja una línea en `## Historial archivado` (al final del ledger; sin cabecera doble).
B) `Verificación` de más de `--verificacion-max` caracteres (por defecto el `VERIFICACION_MAX` de
   `ledger-lint.py`): se sustituye por su PRIMERA frase (hasta el primer «. » o 400 caracteres, sin
   cortar palabras) + ` Detalle archivado: [execution-history.md](execution-history.md) · SHA-256
   `<sha12>`.`; el campo sigue presente (`verificacion: obligatoria`).
D) `Notas` (párrafo `**Notas**: …`, hasta la línea en blanco) de las tareas `completado` de más de
   `--notas-max` caracteres (600 por defecto: cubre una nota normal de cierre y recorta la narrativa
   de depuración): mismo recorte que (B) — primera frase + puntero + SHA-256 —, con el original íntegro
   en el histórico (`## Archivado … — T-NN · Notas`). Solo tareas `completado`; nunca una abierta, la
   tabla de resumen, las secciones de revisión ni lo que hay dentro de una valla de código. No se
   archivan `Verificación ejecutada` (la lee `ledger-view.py` como `verificacion_salida` para el
   panel, con su tope) ni `Evidencia TDD` (la exige la disciplina `tdd` en el ledger y pesa poco).
E) `--fases-cerradas` (T-44, opt-in): además de (A), una fase con TODAS sus tareas `completado`/
   `cancelado` con `- **Cerrada**:`, sin filas de gap pendientes y cuya decisión de
   revisión es `limpia` según el LECTOR ÚNICO `decision_revision` de `ledger-lint` (auditoria-astra
   T-14 fix1: una tarea `con-hallazgos` o `indeterminada` deja la fase sin archivar) archiva también sus secciones de
   revisión FINALES (las que (A) conserva). Se archiva una sección cuando todas sus menciones
   efectivas son tareas de fases cerradas cuyas secciones citantes salen enteras (una tarea citada
   aún por una sección que se queda, p. ej. compartida con una fase abierta, conserva su historia
   viva). Una revisión abierta («Pendiente de revisión; sin veredicto») sale solo si cada una de sus
   tareas tiene después una sección con veredicto; si no, se queda y el informe dice el motivo. Su puntero en `## Historial archivado` termina en `· veredicto final: T-NN aprobado
   (intento N)` en la sección más reciente de cada tarea; el veredicto sale del lector único,
   nunca del campo Estado. Lo leen `veredictos_archivados` de `ledger-lint.py` (y sus copias en
   `task-brief.py`/`jira-flow.py`) SOLO si el puntero tiene el formato exacto y su SHA-256 está en
   el `execution-history.md` de la carpeta, `jira-flow aprobado` y `ledger-write review` (la
   numeración sigue), y los invariantes de (A). Una fase con alguna tarea abierta, sin `Cerrada`,
   con un gap pendiente o con una decisión no limpia no se toca (motivo en
   `fases_cerradas.omitidas`).
   En esas fases también se archivan los bloques `**Evidencia…**` de tareas `completado`.
   El bloque acaba en la siguiente cabecera de Evidencia, `RED:`, `TDD n/a:`, `---`, un encabezado
   `#` o el fin de la tarea. Los blancos finales se quedan. Si hay Subtareas, Criterios, Notas,
   casillas, campos de tarea o una valla sin cerrar entre medias, se omite el bloque con un aviso.
   Cada bloque conserva su SHA-256 en el histórico y queda un enlace por tarea en el ledger.
   El recibo (texto y `hallazgos_sin_cerrar` con `--json`) lista los Minor pendientes y la deuda
   aceptada de las revisiones que se archivan, también en (A).
C) Histórico: una sección `## Archivado AAAA-MM-DD — <qué> (bytes sin cambios)` por bloque, con
   `SHA-256 del bloque: `<sha>`.` y el bloque tal cual. IDEMPOTENTE: un SHA que ya está en el
   histórico no se vuelve a añadir (cubre un corte entre las dos escrituras). El SHA se calcula
   sobre el bloque con finales LF (UTF-8), lo que ve git tras normalizar (GOT-007). El ledger
   conserva su final de línea (CRLF/LF; uno mixto queda con el dominante). El histórico es de SOLO
   AÑADIR: lo previo no se re-codifica nunca, lo añadido lleva su final dominante y uno nuevo nace
   con el del ledger.
   Archivar no cambia la cuenta de rondas y ciclos de revisión de ninguna tarea (`ciclo_de_tarea` de
   `ledger-lint`), ni entonces ni con los cierres siguientes: bajo cada puntero queda una línea `cuenta`
   con el sitio que ocupaba la sección entre todas, las tareas a las que suma ronda o deja limpias y un
   sello. Con ella el lector no necesita el histórico, y ninguna sección se queda por la cuenta.
   Escrituras atómicas (temporal hermano + `os.replace`): primero el histórico, después el ledger.
   Antes de escribir verifica que `ledger-lint` no da MÁS incoherencias que antes y que los
   invariantes de (A) se mantienen; si no, no escribe nada y sale con 1.

El parser es el de `ledger-lint.py` (cargado con importlib, sin duplicarlo).

Uso:
  ledger-archive.py <carpeta-iniciativa> [--apply] [--fases-cerradas] [--verificacion-max N] [--notas-max N] [--json] [--fecha AAAA-MM-DD]
  Sin --apply: plan en seco (no escribe nada). Lo ejecuta el ORQUESTADOR cuando `ledger-lint` avisa
  del tamaño (el implementer no: su guardia solo le deja escribir `tasks.md` en `docs/roadmap/`).
Exit: 0 éxito (también «nada que archivar») · 1 la verificación posterior falla (nada escrito) ·
      2 error de uso (carpeta sin `tasks.md`, ledger o histórico ilegibles, fecha inválida).
"""
import argparse
import datetime
import hashlib
import importlib.util
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path

# Consola Windows (cp1252) o tuberías: reconfigurar ANTES de leer o imprimir nada (GOT-005).
for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001 — sin reconfigure, ya leído o None (capsys, pythonw)

HERE = os.path.dirname(os.path.abspath(__file__))
HISTORICO = "execution-history.md"
HISTORIAL_HDR = "## Historial archivado"
PUNTERO = f"[{HISTORICO}]({HISTORICO})"
FRASE_MAX = 400
NOTAS_MAX = 600
_NOTAS_RE = re.compile(r"^\*\*Notas\*\*[^\S\n]*:[^\S\n]*(?P<txt>.*)$")
_DEUDA_RE = re.compile(r"[`*_ \t]*deuda\b", re.I)
_FECHA_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_TAREA_HDR_RE = re.compile(r"^###\s+(T-\d+)\b")
_H2_RE = re.compile(r"^##\s")
_FASE_H3_RE = re.compile(r"^###\s+Fase\b")
_ENCABEZADO_RE = re.compile(r"^ {0,3}#{1,6}(?:[ \t]|$)")
_EVIDENCIA_RE = re.compile(r"^\*\*Evidencia\b(?P<tdd> TDD\b)?[^*]*\*\*")
_DELIMITADOR_EVIDENCIA_RE = re.compile(r"^[ \t]*(?:RED:|TDD n/a:|-{3,}[ \t]*$)")
_EXCLUSION_EVIDENCIA_RE = re.compile(
    r"^[ \t]*(?:\*\*(?P<seccion>Subtareas|Criterios|Notas)\b[^*]*\*\*"
    r"|-[ \t]+\*\*(?P<campo>[^*]+)\*\*[ \t]*:"
    r"|(?:[-+*]|\d+[.)])[ \t]+(?P<casilla>\[[ xX]\])(?:[ \t]|$))"
)
PUNTERO_EVIDENCIA = f"**Evidencia archivada**: {PUNTERO}."


def _cargar_ledger_lint():
    """`ledger-lint.py` por ruta (mismo patrón que `scope-check.py` y `jira-flow.py`)."""
    spec = importlib.util.spec_from_file_location("ledger_lint_archive",
                                                  os.path.join(HERE, "ledger-lint.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


LL = _cargar_ledger_lint()
MAX_ARCHIVE_BYTES = 8 * 1024 * 1024
MAX_HISTORY_BUDGET = 128 * 1024 * 1024


def _load_io(name):
    spec = importlib.util.spec_from_file_location('archive_' + name.replace('-', '_'), os.path.join(HERE, name + '.py'))
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    try:
        sys.dont_write_bytecode = True
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


def _need(condition, reason, *_args):
    if not condition:
        raise ValueError(reason)


def _deadline(deadline):
    _need(time.monotonic() < deadline, 'archive_timeout')


IO = _load_io('local-state').StateIO(_load_io('local-read'), _need, _deadline, maximum=MAX_ARCHIVE_BYTES)



def sha256(texto):
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


# ------------------------------------------------------------------ secciones de revisión ----

def bloques_revision(texto):
    """`secciones_revision()` con `a`/`b`: el rango del bloque en `texto`. Desde plugin-audit-2
    T-40, `inicio`/`fin` ya son desplazamientos en el texto ORIGINAL (antes lo eran en
    `sin_vallas(texto)` y aquí se traducían por número de línea); `a`/`b` se conservan como
    alias para no cambiar a los lectores de este módulo."""
    secs = LL.secciones_revision(texto)
    for s in secs:
        s["a"], s["b"] = s["inicio"], s["fin"]
    return secs


def sin_almohadillas(cabecera):
    return re.sub(r"^#+\s*", "", cabecera).strip()


def invariantes(texto, historial=None):
    """Lo que `jira-flow aprobado`, `task-brief.py` y `ledger-lint` deciden sobre cada tarea. Una
    tarea cuyo veredicto final quedó en `## Historial archivado` (modo `--fases-cerradas`) cuenta con
    ese intento si es mayor que el de sus secciones vivas, y sin filas pendientes si no tiene ninguna:
    solo con un puntero cuyo SHA-256 está en `historial` (texto de `execution-history.md`)."""
    secs = LL.secciones_revision(texto)
    archivados = LL.veredictos_archivados(texto, historial)
    ids = [t["id"] for t in LL.parse_ledger(texto)["tareas"]]
    tareas = set(ids) | set(archivados)
    for s in secs:
        tareas |= LL.menciones(s)
    intentos = [s["intento"] for s in secs] + [v["intento"] for v in archivados.values()]
    out = {"__tareas__": ids, "__max__": max(intentos, default=None)}
    for t in sorted(tareas):
        intento, filas = LL.filas_pendientes_de_tarea(secs, t)
        ultimo = LL.ultimo_intento_para(secs, [t])
        if t in archivados:     # manda el mayor: una mención viva puede llevar un número menor que lo ya archivado
            intento, ultimo = (max(n or 0, archivados[t]["intento"]) for n in (intento, ultimo))
        out[t] = {"pendientes": (intento, [(f["gap"], f["tarea"], f["grado"]) for f in filas]),
                  "ultimo_intento": ultimo}
    return out


def diferencia(base, nuevo):
    """Primera diferencia legible entre dos `invariantes()`, o None si son iguales."""
    if base["__tareas__"] != nuevo["__tareas__"]:
        return "cambiaría la lista de tareas del ledger"
    if base["__max__"] != nuevo["__max__"]:
        return f"intento máximo global {base['__max__']} → {nuevo['__max__']}"
    for t in sorted(set(base) | set(nuevo)):
        if t.startswith("__"):
            continue
        a, b = base.get(t), nuevo.get(t)
        if a is None or b is None:
            return f"{t} dejaría de ser citada" if b is None else f"{t} aparecería"
        if a["ultimo_intento"] != b["ultimo_intento"]:
            return f"{t}: último intento {a['ultimo_intento']} → {b['ultimo_intento']}"
        if a["pendientes"] != b["pendientes"]:
            return (f"{t}: evidencia de pendientes cambiaría (intento {a['pendientes'][0]} → "
                    f"{b['pendientes'][0]}, {len(a['pendientes'][1])} → {len(b['pendientes'][1])} fila(s))")
    return None


def motivo_no_candidata(secs, i, efectivas):
    s = secs[i]
    pendientes = [f for f in s["filas"] if LL.gap_pendiente(f)]
    if pendientes:
        return f"tiene {len(pendientes)} fila(s) pendiente(s)"
    if i == len(secs) - 1:
        return "es la última sección de revisión del fichero"
    if not any(efectivas[j] >= efectivas[i] for j in range(i + 1, len(secs))):
        cita = ", ".join(sorted(efectivas[i])) or "ninguna tarea"
        return f"ninguna sección posterior la supera (menciona {cita})"
    return None


def herencia_cambiada(secs, i, efectivas, nuevo):
    """Cabecera de la primera sección que, al quitar `secs[i]`, cambiaría sus menciones EFECTIVAS
    (una ronda anónima «sin gaps» que pasaría a heredar de otra sección), o None. Sin esta
    comprobación, un cambio de herencia sin efecto en ninguna tarea abría candidatas nuevas en la
    siguiente ejecución (no idempotente: lo destapó el ledger real de catalog-capabilities)."""
    despues = LL._menciones_efectivas(LL.secciones_revision(nuevo))
    resto = efectivas[:i] + efectivas[i + 1:]
    for k, (a, b) in enumerate(zip(resto, despues)):
        if a != b:
            return sin_almohadillas(secs[k + (k >= i)]["cabecera"])
    return None


def cuentas(texto, historial):
    """Cuenta de rondas y ciclos de cada tarea, leída del ledger y su histórico."""
    ciclo = LL.secciones_de_ciclo(texto, historial)
    tareas = {t["id"] for t in LL.parse_ledger(texto)["tareas"]}.union(*map(LL.menciones, ciclo))
    return {t: LL.ciclo_de_tarea(ciclo, t) for t in sorted(tareas)}


def _una_pasada(texto, base, historial, vivas):
    cur, archivadas, omitidas, i = texto, [], [], 0
    while True:
        secs = bloques_revision(cur)
        if i >= len(secs):
            break
        s = secs[i]
        efectivas = LL._menciones_efectivas(secs)
        motivo = motivo_no_candidata(secs, i, efectivas)
        if motivo is None:
            nuevo = cur[:s["a"]] + cur[s["b"]:]
            dif = diferencia(base, invariantes(nuevo, historial))
            otra = None if dif else herencia_cambiada(secs, i, efectivas, nuevo)
            if dif is None and otra is None:
                archivadas.append({"cabecera": sin_almohadillas(s["cabecera"]),
                                   "bloque": cur[s["a"]:s["b"]], "seccion": vivas.pop(i)})
                cur = nuevo
                continue                    # la siguiente sección ocupa ahora la posición i
            motivo = (f"invariante: {dif}" if dif else
                      f"invariante: cambiaría la herencia de «{otra[:70]}»")
        omitidas.append({"cabecera": sin_almohadillas(s["cabecera"]), "motivo": motivo})
        i += 1
    return cur, archivadas, omitidas


def seleccionar_revisiones(texto, base, historial, vivas):
    """(texto sin las secciones archivadas, [archivadas], [omitidas]): pasadas greedy por invariante
    hasta el PUNTO FIJO (una pasada que no archiva nada), para que una segunda ejecución no encuentre
    candidatas nuevas. `omitidas` son las de la última pasada: las que se quedan. Lo archivado sale también
    de `vivas` (las secciones vivas de `secciones_de_ciclo`, en orden)."""
    cur, archivadas = texto, []
    while True:
        cur, nuevas, omitidas = _una_pasada(cur, base, historial, vivas)
        archivadas += nuevas
        if not nuevas:
            return cur, archivadas, omitidas


# ------------------------------------------------------- fases cerradas (T-44, opt-in) ----

_CERRADOS = ("completado", "cancelado")


def decision_de_archivo(secs, tarea):
    """Decisión de revisión de `tarea` del LECTOR ÚNICO de `ledger-lint` (`decision_revision`, el
    mismo que writer, brief y Jira; auditoria-astra T-14 fix1): el veredicto final archivado nunca
    sale de otro criterio. Sin punteros archivados previos: falla cerrado (una revisión que ya no
    está en el ledger no aprueba nada nuevo). Nunca mira el campo Estado (T-44-fix1)."""
    return LL.decision_revision(secs, tarea)


def _no_aprobables(secs, ts):
    """[(tarea, resultado)] de las tareas citadas por alguna revisión cuya decisión no es `limpia`
    (`con-hallazgos` o `indeterminada`). Una tarea sin ninguna revisión que la cite no aporta
    puntero y no bloquea."""
    out = []
    for t in ts:
        d = decision_de_archivo(secs, t["id"])
        if d["resultado"] not in (None, "limpia"):
            out.append((t["id"], d["resultado"]))
    return out


def fases_cerradas(texto):
    """([fases cerradas], [{fase, motivo}]): una fase es archivable si TODAS sus tareas están
    `completado`/`cancelado` con `- **Cerrada**:`, ninguna tiene filas de gap pendientes y la
    decisión del lector único de cada una es `limpia` (`decision_de_archivo`): una tarea
    `con-hallazgos` o `indeterminada` deja la fase sin archivar, con el motivo."""
    secs = LL.secciones_revision(texto)
    cerradas, omitidas = [], []
    for f in LL.parse_ledger(texto)["fases"]:
        ts = f["tareas"]
        if not ts:
            continue
        abiertas = [t["id"] for t in ts if t["estado"] not in _CERRADOS]
        sin_fecha = [t["id"] for t in ts if not t["cerrada"]]
        pendientes = [t["id"] for t in ts if LL.filas_pendientes_de_tarea(secs, t["id"])[1]]
        no_aprobables = [] if abiertas or sin_fecha or pendientes else _no_aprobables(secs, ts)
        juntas = sorted({t["id"] for t in ts if t["id"] in pendientes}.union(
            *(LL.ids_de_tarea(f["tarea"]) for t in pendientes for f in LL.filas_pendientes_de_tarea(secs, t)[1])))
        motivo = (f"tarea(s) abierta(s): {', '.join(abiertas)}" if abiertas else
                  f"sin campo `Cerrada`: {', '.join(sin_fecha)}" if sin_fecha else
                  f"gap(s) pendiente(s) en revisión: {', '.join(pendientes)}; los cierra una revisión "
                  f"limpia que incluya juntas {', '.join(juntas)}" if pendientes else
                  "decisión de revisión no limpia (última revisión con gaps o traza incompleta): "
                  + ", ".join(f"{t} {r}" for t, r in no_aprobables)
                  + "; hace falta una revisión posterior limpia" if no_aprobables else None)
        if motivo:
            omitidas.append({"fase": f["nombre"], "motivo": motivo})
        else:
            cerradas.append(f)
    return cerradas, omitidas


def _motivo_de_seccion(secs, i, efectivas, estados):
    """Motivo por el que la sección `i` no se archiva con sus fases, o None. Una revisión abierta
    (sin veredicto) no se puede cerrar cuando ya hay otra posterior: se da por superada si CADA
    tarea que menciona tiene después una sección con veredicto y su decisión es `limpia`."""
    s, e = secs[i], efectivas[i]
    if ajenas := e - set(estados):
        return f"cita tareas de fases que siguen abiertas: {', '.join(sorted(ajenas))}; sale al cerrarlas"
    if s.get("abierta"):
        vivas = sorted(t for t in e
                       if not any(t in efectivas[j] and secs[j].get("veredicto")
                                  for j in range(i + 1, len(secs)))
                       or decision_de_archivo(secs, t)["resultado"] != "limpia")
        if vivas:
            return "está sin veredicto y ninguna revisión posterior la cierra para " + ", ".join(vivas)
    if s.get("registro") is None and any(not LL.tareas_de_fila(f) and LL.gap_pendiente(f)
                                         for f in s["filas"]):
        return "tiene un gap pendiente sin tarea atribuible"
    return None


def _secciones_que_se_quedan(secs, efectivas, estados, cerradas, cand, motivos):
    """[{fase, motivo}] de las secciones que citan alguna tarea de una fase cerrada y no salen."""
    out = []
    for i, e in enumerate(efectivas):
        propias = e & set(estados)
        if not propias or i in cand:
            continue
        motivo = motivos.get(i) or "comparte tarea con otra revisión que se queda"
        fase = next(f["nombre"] for f in cerradas if any(t["id"] in propias for t in f["tareas"]))
        out.append({"fase": fase, "motivo": f"la revisión intento {secs[i]['intento']} "
                                            f"({', '.join(sorted(e))}) {motivo}"})
    return out


def archivar_fases_cerradas(texto, cerradas, omitidas, vivas):
    """(texto sin las secciones, [archivadas con `veredictos`], informe). Se archiva una sección
    cuando TODAS sus menciones efectivas son tareas de fases cerradas cuyas secciones citantes se
    archivan enteras (una tarea citada aún por una sección que se queda conserva toda su historia
    viva). `fases_cerradas` ya comprueba los pendientes vigentes de cada tarea. Lo que impide mover
    una sección (`_motivo_de_seccion`) sale en `omitidas`, con su motivo. Cada tarea
    archivada deja su veredicto final en la línea de su sección más reciente."""
    estados = {t["id"]: t["estado"] for f in cerradas for t in f["tareas"]}
    secs = bloques_revision(texto)
    efectivas = LL._menciones_efectivas(secs)
    motivos = {i: _motivo_de_seccion(secs, i, efectivas, estados)
               for i, e in enumerate(efectivas) if e & set(estados)}
    cand = {i for i, motivo in motivos.items() if motivo is None}
    while True:                                   # punto fijo: quitar una sección puede soltar tareas
        citantes = {t: {i for i, e in enumerate(efectivas) if t in e} for t in estados}
        tareas = {t for t, c in citantes.items() if c and c <= cand}
        nuevo = {i for i in cand if efectivas[i] <= tareas}
        if nuevo == cand:
            break
        cand = nuevo
    omitidas = omitidas + _secciones_que_se_quedan(secs, efectivas, estados, cerradas, cand, motivos)
    informe = {"archivadas": [], "omitidas": omitidas, "veredictos": {}}
    if not cand:
        return texto, [], informe
    partes, cursor = [], 0
    for i in sorted(cand):
        partes.append(texto[cursor:secs[i]["a"]])
        cursor = secs[i]["b"]
    restante = "".join(partes) + texto[cursor:]
    quedan = [e for i, e in enumerate(efectivas) if i not in cand]
    if LL._menciones_efectivas(LL.secciones_revision(restante)) != quedan:
        informe["omitidas"].append({"fase": "—", "motivo": "invariante: cambiaría la herencia de una "
                                                            "ronda anónima que se queda"})
        return texto, [], informe
    veredictos = {}
    for t in sorted(tareas):
        n = LL.ultimo_intento_para(secs, [t])
        resultado = decision_de_archivo(secs, t)["resultado"]   # lector único (T-14 fix1)
        if resultado != "limpia":                               # fases_cerradas ya lo excluye
            informe["omitidas"].append({"fase": "—", "motivo": f"decisión de revisión {resultado}: {t}"})
            informe["veredictos"] = {}
            return texto, [], informe
        v = "aprobado"
        veredictos.setdefault(max(citantes[t]), []).append(f"{t} {v} (intento {n})")
        informe["veredictos"][t] = f"{v} (intento {n})"
    archivadas = [{"cabecera": sin_almohadillas(secs[i]["cabecera"]),
                   "bloque": texto[secs[i]["a"]:secs[i]["b"]], "veredictos": veredictos.get(i, []),
                   "seccion": vivas[i]}
                  for i in sorted(cand)]
    vivas[:] = [s for i, s in enumerate(vivas) if i not in cand]
    informe["archivadas"] = [{"fase": f["nombre"], "tareas": [t["id"] for t in f["tareas"] if t["id"] in tareas]}
                             for f in cerradas if any(t["id"] in tareas for t in f["tareas"])]
    return restante, archivadas, informe


def rangos_vallas(lineas):
    """Tramos de vallas completas y, si existe, índice de la apertura sin cierre."""
    rangos, apertura = {}, None
    for i, linea in enumerate(lineas):
        marca = LL._VALLA_RE.match(linea)
        if not marca:
            continue
        cerco = marca.group().strip()
        if apertura is None:
            apertura, inicial = i, cerco
        elif cerco.startswith(inicial) and not linea[marca.end():].strip():
            rangos[apertura] = i + 1
            apertura = None
    return rangos, apertura


def es_delimitador_evidencia(linea):
    return (_EVIDENCIA_RE.match(linea) or _ENCABEZADO_RE.match(linea)
            or _DELIMITADOR_EVIDENCIA_RE.match(linea))


def fin_evidencia(lineas, inicio, vallas, abierta):
    """Delimitador exclusivo y motivo de omisión del bloque, si lo hay."""
    i, motivo = inicio + 1, None
    while i < len(lineas):
        if i == abierta:
            return len(lineas), f"valla sin cerrar en la línea {i + 1}"
        if es_delimitador_evidencia(lineas[i]):
            break
        if not motivo and (excluida := _EXCLUSION_EVIDENCIA_RE.match(lineas[i])):
            etiqueta = excluida["seccion"] or excluida["campo"] or "casilla"
            motivo = f"{etiqueta} en la línea {i + 1}, antes del delimitador"
        i = vallas.get(i, i + 1)
    return i, motivo


def marcas_evidencia(lineas, vallas, abierta, elegibles):
    """Ubica cabeceras y punteros en sus tareas, fuera de las vallas."""
    marcas, con_puntero, tarea = [], set(), None
    i = 0
    limite = len(lineas) if abierta is None else abierta
    while i < limite:
        if i in vallas:
            i = vallas[i]
            continue
        ln = lineas[i]
        m = _TAREA_HDR_RE.match(ln)
        if m:
            tarea = m.group(1)
        elif _ENCABEZADO_RE.match(ln):
            tarea = None
        elif tarea in elegibles:
            if ln == PUNTERO_EVIDENCIA:
                con_puntero.add(tarea)
            elif (evidencia := _EVIDENCIA_RE.match(ln)) and not evidencia["tdd"]:
                marcas.append((tarea, i))
        i += 1
    return marcas, con_puntero


def archivar_evidencias(texto, elegibles):
    """Extrae bloques completos, incluidas sus vallas, y deja un enlace por tarea."""
    lineas = texto.split("\n")
    vallas, abierta = rangos_vallas(lineas)
    marcas, con_puntero = marcas_evidencia(lineas, vallas, abierta, elegibles)

    partes, entradas, omitidas, cursor = [], [], [], 0
    for tarea, inicio in marcas:
        fin, motivo = fin_evidencia(lineas, inicio, vallas, abierta)
        if motivo:
            omitidas.append({"tarea": tarea, "cabecera": lineas[inicio], "motivo": motivo})
            continue
        while not lineas[fin - 1].strip():
            fin -= 1
        partes.extend(lineas[cursor:inicio])
        if tarea not in con_puntero:
            partes.append(PUNTERO_EVIDENCIA)
            con_puntero.add(tarea)
        bloque = "\n".join(lineas[inicio:fin]) + ("\n" if fin < len(lineas) else "")
        entradas.append({"tarea": tarea, "titulo": f"{tarea} · Evidencia", "inicio": inicio,
                         "bloque": bloque, "sha": sha256(bloque)})
        cursor = fin
    partes.extend(lineas[cursor:])
    return "\n".join(partes), entradas, omitidas


def limite_evidencia_valido(lineas, inicio, fin, vallas, abierta):
    """Audita el tramo retirado y su vecino siguiente a partir del corte propuesto."""
    i = inicio + 1
    while i < fin:
        if i in vallas:
            i = vallas[i]
            continue
        if (i == abierta or es_delimitador_evidencia(lineas[i])
                or _EXCLUSION_EVIDENCIA_RE.match(lineas[i])):
            return False
        i += 1
    if i != fin or not lineas[fin - 1].strip():
        return False
    while i < len(lineas) and not lineas[i].strip():
        i += 1
    return i == len(lineas) or bool(es_delimitador_evidencia(lineas[i]))


def verificar_evidencias(plan):
    """Reconcilia el ledger resultante con los bloques íntegros registrados en el histórico."""
    fuente = plan["base_evidencia"]
    elegibles = plan["tareas_evidencia"]
    entradas = plan["evidencias"]
    if not elegibles:
        return fuente == plan["final"] and not entradas

    lineas = fuente.split("\n")
    vallas, abierta = rangos_vallas(lineas)
    marcas, con_puntero = marcas_evidencia(lineas, vallas, abierta, elegibles)
    tareas_por_linea = {inicio: tarea for tarea, inicio in marcas}
    if entradas and entradas != plan["entradas"][-len(entradas):]:
        return False

    restante, cursor = [], 0
    for entrada in entradas:
        tarea, inicio = entrada["tarea"], entrada["inicio"]
        bloque, sha = entrada["bloque"], entrada["sha"]
        retiradas = bloque.removesuffix("\n").split("\n")
        fin = inicio + len(retiradas)
        if (tareas_por_linea.get(inicio) != tarea or entrada["titulo"] != f"{tarea} · Evidencia"
                or inicio < cursor or retiradas != lineas[inicio:fin]
                or bloque.endswith("\n") != (fin < len(lineas)) or sha != sha256(bloque)
                or f"SHA-256 del bloque: `{sha}`.\n\n{bloque}" not in plan["historial"]
                or not limite_evidencia_valido(lineas, inicio, fin, vallas, abierta)):
            return False
        restante.extend(lineas[cursor:inicio])
        if tarea not in con_puntero:
            restante.append(PUNTERO_EVIDENCIA)
            con_puntero.add(tarea)
        cursor = fin
    restante.extend(lineas[cursor:])
    return "\n".join(restante) == plan["final"]


def recortes_fuera_de_evidencia(cambios, lineas, elegibles):
    """Los campos recortables no se tocan si forman parte de un tramo de evidencia."""
    if not cambios or not elegibles:
        return cambios
    vallas, abierta = rangos_vallas(lineas)
    marcas, _ = marcas_evidencia(lineas, vallas, abierta, elegibles)
    protegidas = set()
    for _, inicio in marcas:
        fin, _ = fin_evidencia(lineas, inicio, vallas, abierta)
        protegidas.update(range(inicio, fin))
    return [cambio for cambio in cambios if protegidas.isdisjoint(range(cambio[1], cambio[2]))]


# ------------------------------------------------------------------------ Verificación ----

def primera_frase(s, tope=FRASE_MAX):
    """Hasta el primer «. » o `tope` caracteres, lo que llegue antes, sin cortar a mitad de palabra."""
    k = s.find(". ")
    if 0 <= k < tope:
        return s[:k + 1]
    if len(s) <= tope:
        return s
    corte = s[:tope]
    if not s[tope].isspace():
        partes = corte.rsplit(None, 1)
        if len(partes) == 2:
            corte = partes[0]
    return corte.rstrip() + "…"


def recortar_verificaciones(texto, maximo, elegibles=()):
    """(texto con las `Verificación` largas recortadas, [{tarea, bloque, sha}]). Mismo criterio de
    campo que `parse_ledger`: la PRIMERA `Verificación` de cada `### T-NN` (un `## ` o `### Fase`
    cierra la tarea), con su sub-lista (`parse_verificacion`) y sus continuaciones de prosa."""
    lineas = texto.split("\n")
    limpias = LL.sin_vallas(texto).split("\n")
    cambios, tarea, vistas, i = [], None, set(), 0
    while i < len(limpias):
        ln = limpias[i]
        m = _TAREA_HDR_RE.match(ln)
        if m:
            tarea = m.group(1)
        elif _H2_RE.match(ln) or _FASE_H3_RE.match(ln):
            tarea = None
        elif tarea and tarea not in vistas and LL.VERIF_RE.match(ln):
            vistas.add(tarea)
            info, j = LL.parse_verificacion(limpias, i)
            cont = []
            while j < len(limpias) and LL.es_continuacion(limpias[j]):
                cont.append(limpias[j].strip())
                j += 1
            campo = " ".join([" · ".join(info["items"])] + cont).strip()
            if len(campo) > maximo:
                cambios.append((tarea, i, j, campo))
            i = j
            continue
        i += 1
    cambios = recortes_fuera_de_evidencia(cambios, lineas, elegibles)
    out = []
    for tarea, i, j, campo in reversed(cambios):         # de abajo arriba: los índices no se mueven
        bloque = "\n".join(lineas[i:j]) + "\n"
        sha = sha256(bloque)
        m = LL.VERIF_RE.match(lineas[i])
        prefijo = lineas[i][:m.start("inline")].rstrip() + " "
        lineas[i:j] = [f"{prefijo}{primera_frase(campo)} Detalle archivado: {PUNTERO} · "
                       f"SHA-256 `{sha[:12]}`."]
        out.append({"tarea": tarea, "bloque": bloque, "sha": sha})
    return "\n".join(lineas), list(reversed(out))


def recortar_notas(texto, maximo, elegibles=()):
    """(texto con las `Notas` largas de tareas `completado` recortadas, [{tarea, bloque, sha}]).
    Párrafo `**Notas**: …` dentro de un `### T-NN` completado (fuera de vallas): llega hasta una línea
    en blanco, un encabezado o el siguiente campo del ledger. Mismo recorte que `Verificación`."""
    estados = {t["id"]: t["estado"] for t in LL.parse_ledger(texto)["tareas"]}
    lineas = texto.split("\n")
    limpias = LL.sin_vallas(texto).split("\n")
    cambios, tarea, i = [], None, 0
    while i < len(limpias):
        ln = limpias[i]
        m = _TAREA_HDR_RE.match(ln)
        if m:
            tarea = m.group(1)
        elif _H2_RE.match(ln) or _FASE_H3_RE.match(ln):
            tarea = None
        elif tarea and estados.get(tarea) == "completado" and _NOTAS_RE.match(ln):
            j = i + 1
            while (j < len(limpias) and limpias[j].strip() and not limpias[j].startswith("#")
                   and not LL._CAMPO_LEDGER_RE.match(limpias[j])):
                j += 1
            campo = " ".join([_NOTAS_RE.match(ln).group("txt").strip()]
                             + [x.strip() for x in limpias[i + 1:j]]).strip()
            if len(campo) > maximo and "Detalle archivado:" not in campo:
                cambios.append((tarea, i, j, campo))
            i = j
            continue
        i += 1
    cambios = recortes_fuera_de_evidencia(cambios, lineas, elegibles)
    out = []
    for tarea, i, j, campo in reversed(cambios):         # de abajo arriba: los índices no se mueven
        bloque = "\n".join(lineas[i:j]) + "\n"
        sha = sha256(bloque)
        lineas[i:j] = [f"**Notas**: {primera_frase(campo)} Detalle archivado: {PUNTERO} · "
                       f"SHA-256 `{sha[:12]}`."]
        out.append({"tarea": tarea, "bloque": bloque, "sha": sha})
    return "\n".join(lineas), list(reversed(out))


# ------------------------------------------------------------------- Historial archivado ----

def anadir_historial(texto, nuevas):
    """Añade `nuevas` líneas a `## Historial archivado` (al final del ledger si no existe)."""
    if not nuevas:
        return texto
    lineas = texto.split("\n")
    limpias = LL.sin_vallas(texto).split("\n")
    idx = next((k for k, ln in enumerate(limpias) if ln.strip() == HISTORIAL_HDR), None)
    if idx is None:
        return texto.rstrip("\n") + "\n\n" + HISTORIAL_HDR + "\n\n" + "\n".join(nuevas) + "\n"
    fin = next((k for k in range(idx + 1, len(limpias)) if _H2_RE.match(limpias[k])), len(lineas))
    ultimo = max((k for k in range(idx + 1, fin) if lineas[k].strip()), default=None)
    if ultimo is None:
        lineas[idx + 1:idx + 1] = [""] + nuevas
    else:
        lineas[ultimo + 1:ultimo + 1] = nuevas
    return "\n".join(lineas)


def componer_historico(previo, slug, entradas, fecha):
    """Texto (LF) del histórico con las entradas cuyo SHA aún no contiene; (texto, añadidas)."""
    h = previo if previo is not None else f"# Historial de ejecución — {slug}\n"
    anadidas = 0
    for e in entradas:
        if e["sha"] in h:
            continue
        if not h.endswith("\n"):
            h += "\n"
        bloque = e["bloque"] if e["bloque"].endswith("\n") else e["bloque"] + "\n"
        h += (f"\n## Archivado {fecha} — {e['titulo']} (bytes sin cambios)\n\n"
              f"SHA-256 del bloque: `{e['sha']}`.\n\n{bloque}")
        anadidas += 1
    return h, anadidas


# ------------------------------------------------------------------------------- E/S ----

def newline_dominante(texto, defecto="\n"):
    """`\r\n` o `\n`, el que más aparece (un fichero mixto conserva su mayoría); `defecto` sin saltos."""
    crlf = texto.count("\r\n")
    lf = texto.count("\n") - crlf
    if not crlf and not lf:
        return defecto
    return "\r\n" if crlf > lf else "\n"


BOM = chr(0xFEFF)           # BOM UTF-8


def _decode_texto(raw):
    texto = raw.decode("utf-8")
    bom = texto.startswith(BOM)
    if bom:
        texto = texto[1:]
    return texto.replace("\r\n", "\n"), bom, newline_dominante(texto)


def leer_texto(path):
    raw, _identity = IO.read(path, MAX_ARCHIVE_BYTES)
    return _decode_texto(raw)


def a_bytes(texto, bom, nl):
    return ((BOM if bom else "") + texto.replace("\n", nl)).encode("utf-8")


def escribir_atomico(path, data, *, expected=None, deadline=None, mode=None):
    IO.write(path, data, deadline or time.monotonic() + 5, expected=expected, mode=mode)


def errores_lint(data):
    """Incoherencias de `ledger-lint` sobre `data` (bytes), en un temporal FUERA del repo."""
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "tasks.md")
        with open(p, "wb") as fh:
            fh.write(data)
        return LL.lint(p)[0]


def slug_de(carpeta):
    return re.sub(r"^\d{4}-\d{2}-\d{2}-", "", os.path.basename(os.path.normpath(carpeta)))


def linea_historial(fecha, a):
    """Puntero de una sección archivada; con `veredictos` (modo `--fases-cerradas`), el veredicto
    final de cada tarea que cierra, que leen `LL.veredictos_archivados` y sus copias. Debajo, la
    `cuenta` con la que `LL.secciones_de_ciclo` le devuelve su sitio y sus rondas."""
    linea = f"- {fecha} · «{a['cabecera']}» → {PUNTERO} · SHA-256 `{a['sha']}`"
    if a.get("veredictos"):
        linea += " · veredicto final: " + ", ".join(a["veredictos"])
    return linea + "\n" + LL.linea_de_cuenta(a["seccion"], a["sha"])


def planificar(carpeta, maximo, fecha, notas_max=NOTAS_MAX, fases=False):
    """Calcula todo sin escribir. Devuelve un dict con el plan y los bytes resultantes."""
    tasks = os.path.join(carpeta, "tasks.md")
    source_raw, source_identity = IO.read(tasks, MAX_ARCHIVE_BYTES)
    texto, bom, nl = _decode_texto(source_raw)
    lineas = texto.split("\n") if fases else None
    abierta = rangos_vallas(lineas)[1] if fases else None
    previo = LL.leer_historial(tasks)
    previo = previo.replace("\r\n", "\n") if previo is not None else None
    base = invariantes(texto, previo)
    vivas = [s for s in LL.secciones_de_ciclo(texto, previo) if "sha" not in s]
    tras_a, archivadas, omitidas, cerradas, fases_info = texto, [], [], [], None
    if fases:
        cerradas, fases_omitidas = fases_cerradas(texto if abierta is None else "\n".join(lineas[:abierta]))
        fases_info = {"archivadas": [], "omitidas": fases_omitidas, "veredictos": {}}
    elegibles = {t["id"] for f in cerradas for t in f["tareas"] if t["estado"] == "completado"}
    # Una valla abierta oculta el resto del ledger. Se conservan revisiones y campos, y solo
    # se consideran bloques de evidencia cuyas cabeceras están en el prefijo visible.
    if abierta is not None and fases:
        fases_omitidas.append({"fase": "—", "motivo": f"valla sin cerrar en la línea {abierta + 1}"})
    # Las fases cerradas van delante: una revisión final que (A) daría por superada puede ser la que
    # cierra otra más antigua. Lo que saque (A) puede soltar más, así que se repite hasta que no saque nada.
    while abierta is None:
        if fases:
            tras_a, por_fase, pasada = archivar_fases_cerradas(tras_a, cerradas, fases_omitidas, vivas)
            archivadas += por_fase
            fases_info["archivadas"] += pasada["archivadas"]
            fases_info["veredictos"].update(pasada["veredictos"])
            fases_info["omitidas"] = pasada["omitidas"]
        tras_a, superadas, omitidas = seleccionar_revisiones(tras_a, invariantes(tras_a, previo), previo, vivas)
        archivadas += superadas
        if not (fases and superadas):
            break
    if abierta is None:
        tras_b, recortes = recortar_verificaciones(tras_a, maximo, elegibles)
        tras_b, notas = recortar_notas(tras_b, notas_max, elegibles)
    else:
        tras_b, recortes, notas = tras_a, [], []
    for a in archivadas:
        a["sha"] = sha256(a["bloque"])
    base_evidencia = anadir_historial(tras_b, [linea_historial(fecha, a) for a in archivadas])
    final, evidencias, evidencias_omitidas = (archivar_evidencias(base_evidencia, elegibles) if elegibles
                                              else (base_evidencia, [], []))
    antes = a_bytes(texto, bom, nl)
    despues = a_bytes(final, bom, nl) if (archivadas or recortes or notas or evidencias) else antes
    entradas = ([{"titulo": a["cabecera"], "bloque": a["bloque"], "sha": a["sha"]} for a in archivadas]
                + [{"titulo": f"{r['tarea']} · Verificación", "bloque": r["bloque"], "sha": r["sha"]}
                   for r in recortes]
                + [{"titulo": f"{r['tarea']} · Notas", "bloque": r["bloque"], "sha": r["sha"]}
                   for r in notas] + evidencias)
    # Histórico tal como quedará: los punteros nuevos se validan contra él (T-44-fix1).
    previsto = componer_historico(previo, slug_de(carpeta), entradas, fecha)[0]
    return {"source_raw": source_raw, "source_identity": source_identity, "tasks": tasks, "texto": texto, "final": final, "nl": nl, "base": base, "previo": previo,
            "antes": antes, "despues": despues, "archivadas": archivadas, "recortes": recortes,
            "base_evidencia": base_evidencia, "tareas_evidencia": elegibles,
            "notas": notas, "evidencias": evidencias, "evidencias_omitidas": evidencias_omitidas,
            "fases": fases_info, "historial": previsto,
            "omitidas": [o for o in omitidas
                         if not any(o["cabecera"] == a["cabecera"] for a in archivadas)],
            "entradas": entradas}


def verificar(plan):
    """Motivo por el que el resultado NO es aceptable, o None."""
    if plan["fases"] is not None:
        if not verificar_evidencias(plan):
            return "el plan no conserva el ledger al trasladar los bloques completos de evidencia"
        bom = plan["antes"].startswith(BOM.encode("utf-8"))
        if a_bytes(plan["final"], bom, plan["nl"]) != plan["despues"]:
            return "los bytes del plan no corresponden al ledger verificado"
    if plan["despues"] == plan["antes"]:
        return None
    dif = diferencia(plan["base"], invariantes(plan["final"], plan["historial"]))
    if dif:
        return f"los invariantes de revisión cambiarían: {dif}"
    antes, despues = cuentas(plan["texto"], plan["previo"]), cuentas(plan["final"], plan["historial"])
    if antes != despues:
        return ("cambiaría la cuenta de rondas de revisión de "
                + ", ".join(t for t in antes if antes[t] != despues.get(t)))
    e_antes, e_despues = errores_lint(plan["antes"]), errores_lint(plan["despues"])
    if len(e_despues) > len(e_antes):
        nuevas = [e for e in e_despues if e not in e_antes][:3]
        return (f"ledger-lint empeoraría: {len(e_antes)} → {len(e_despues)} incoherencias "
                f"({'; '.join(nuevas)})")
    return None


def aplicar(plan, carpeta, fecha, *, history_max_bytes=MAX_ARCHIVE_BYTES):
    """Cooperate with ledger-write; publish append-only history before the ledger.

    A changed source is rejected before either publication. Noncooperating edits
    observed between the two writes can leave history appended, never erase their
    newer ledger; the history's block hashes make that partial state recoverable.
    """
    _need(type(history_max_bytes) is int and 1 <= history_max_bytes <= MAX_HISTORY_BUDGET,
          '--history-max-bytes must be between 1 and 134217728')
    history_io = _load_io('local-state').StateIO(_load_io('local-read'), _need, _deadline, maximum=history_max_bytes)
    folder = Path(carpeta).absolute()
    _need(Path(plan['tasks']).absolute() == folder / 'tasks.md', 'invalid_archive_target')
    IO.dirs(folder)
    state = folder / '.ledger-write'
    state.mkdir(exist_ok=True)
    IO.dirs(state)
    try:
        try:
            with (state / '.gitignore').open('xb') as stream:
                stream.write(b'*\n')
        except FileExistsError:
            pass
    except OSError:
        pass
    deadline = time.monotonic() + 10
    with IO.locked(state, deadline, True, wait=2):
        current, identity = IO.read(plan['tasks'], MAX_ARCHIVE_BYTES)
        _need(current == plan['source_raw'] and identity == plan['source_identity'], 'ledger_changed_since_planning')
        mode = (folder / 'tasks.md').lstat().st_mode & 0o777 if os.name != 'nt' else None
        hist_path = folder / HISTORICO
        history_identity = None
        history_mode = 0o600 if os.name != 'nt' else None
        if os.path.lexists(hist_path):
            _need(history_io.file(hist_path)[2] <= history_max_bytes,
                  'history budget exceeded; retry with a larger explicit --history-max-bytes (maximum 134217728)')
            raw, history_identity = history_io.read(hist_path, history_max_bytes)
            history_mode = hist_path.lstat().st_mode & 0o777 if os.name != 'nt' else None
            previo = raw.decode('utf-8')
            nl = newline_dominante(previo, plan['nl'])
            previo_lf = previo.replace('\r\n', '\n')
            nuevo, anadidas = componer_historico(previo_lf, slug_de(carpeta), plan['entradas'], fecha)
            datos = raw + nuevo[len(previo_lf):].replace('\n', nl).encode('utf-8')
        else:
            nuevo, anadidas = componer_historico(None, slug_de(carpeta), plan['entradas'], fecha)
            datos = a_bytes(nuevo, False, plan['nl'])
        if anadidas:
            _need(len(datos) <= history_max_bytes,
                  'history budget exceeded; retry with a larger explicit --history-max-bytes (maximum 134217728)')
            history_io.write(hist_path, datos, deadline, expected=history_identity, mode=history_mode)
        escribir_atomico(plan['tasks'], plan['despues'], expected=identity, deadline=deadline, mode=mode)
        return anadidas



def bloque_en_fichero(bloque, nl):
    return len(bloque.replace("\n", nl).encode("utf-8"))


def _hallazgos(seccion):
    """(grado, gap, tareas, estado) de cada hallazgo; `corregido` agrupa lo que ya no está abierto."""
    registro = seccion.get("registro")
    if registro is not None:
        return [(h["grado"], h["gap"], ", ".join(h["tareas"]), h["estado"]) for h in registro["hallazgos"]]
    return [((LL.grado_de_celda(f["grado"])[0] or f["grado"]).capitalize(), f["gap"], f["tarea"],
             "pendiente" if LL.gap_pendiente(f) else
             "deuda" if _DEUDA_RE.match(f["correccion"]) else "corregido") for f in seccion["filas"]]


def hallazgos_sin_cerrar(texto, archivadas):
    """Lo que sale del ledger sin cierre registrado: los Minor pendientes y toda deuda aceptada. Un
    Critical/Important pendiente no se lista porque solo se archiva superado por una revisión limpia.
    Lo que vuelve a salir en una revisión posterior vale con su último estado; dentro de una misma
    sección cada fila cuenta por separado."""
    bloques, ultimo = {a["bloque"] for a in archivadas}, {}
    for s in sorted(bloques_revision(texto), key=lambda s: s["intento"]):
        filas = {}
        for grado, gap, tarea, estado in _hallazgos(s):
            filas.setdefault((gap, tarea), []).append(
                {"tarea": tarea, "grado": grado, "gap": gap, "estado": estado, "intento": s["intento"]})
        archivada = texto[s["a"]:s["b"]] in bloques
        ultimo.update({clave: grupo if archivada else [] for clave, grupo in filas.items()})
    return [h for grupo in ultimo.values() for h in grupo
            if h["estado"] == "deuda" or (h["estado"] == "pendiente" and h["grado"] == "Minor")]


def informe(plan, aplicado):
    nl = plan["nl"]
    d = {
        "aplicado": aplicado,
        "secciones": [{"cabecera": a["cabecera"], "sha256": a["sha"],
                       "bytes": bloque_en_fichero(a["bloque"], nl)} for a in plan["archivadas"]],
        "verificaciones": [{"tarea": r["tarea"], "sha256": r["sha"],
                            "bytes": bloque_en_fichero(r["bloque"], nl)} for r in plan["recortes"]],
        "notas": [{"tarea": r["tarea"], "sha256": r["sha"],
                   "bytes": bloque_en_fichero(r["bloque"], nl)} for r in plan["notas"]],
        "bytes_antes": len(plan["antes"]),
        "bytes_despues": len(plan["despues"]),
        "omitidas": plan["omitidas"],
        "hallazgos_sin_cerrar": hallazgos_sin_cerrar(plan["texto"], plan["archivadas"]),
    }
    if plan.get("fases") is not None:
        d["fases_cerradas"] = plan["fases"]
        d["evidencias"] = [{"tarea": e["tarea"], "sha256": e["sha"],
                            "bytes": bloque_en_fichero(e["bloque"], nl)} for e in plan["evidencias"]]
        d["evidencias_omitidas"] = plan["evidencias_omitidas"]
    return d


def imprimir(d, carpeta):
    modo = "aplicado" if d["aplicado"] else "en seco — nada escrito; --apply para aplicar"
    print(f"ledger-archive ({modo}): {carpeta}")
    evidencias = d.get("evidencias", [])
    for omitida in d.get("evidencias_omitidas", []):
        print(f"  aviso · evidencia omitida en {omitida['tarea']} «{omitida['cabecera'][:90]}»: "
              f"{omitida['motivo']}")
    if not d["secciones"] and not d["verificaciones"] and not d["notas"] and not evidencias:
        print("  nada que archivar")
    if evidencias:
        tareas = {e["tarea"] for e in evidencias}
        print(f"  bloques de Evidencia archivados ({len(evidencias)}) de {len(tareas)} tarea(s)")
    if d["secciones"]:
        print(f"  secciones de revisión archivadas ({len(d['secciones'])}):")
        for s in d["secciones"]:
            print(f"    - «{s['cabecera']}» · {s['bytes']} bytes · SHA-256 {s['sha256'][:12]}")
    if d["hallazgos_sin_cerrar"]:
        print(f"  hallazgos sin cerrar en lo archivado ({len(d['hallazgos_sin_cerrar'])}); el detalle sigue en {HISTORICO}:")
        for h in d["hallazgos_sin_cerrar"]:
            print(f"    - {h['tarea']} · {h['grado']} · {h['estado']} · intento {h['intento']}: {h['gap'][:200]}")
    if d["verificaciones"]:
        print(f"  Verificación recortadas ({len(d['verificaciones'])}):")
        for v in d["verificaciones"]:
            print(f"    - {v['tarea']} · {v['bytes']} bytes · SHA-256 {v['sha256'][:12]}")
    if d["notas"]:
        print(f"  Notas recortadas ({len(d['notas'])}):")
        for v in d["notas"]:
            print(f"    - {v['tarea']} · {v['bytes']} bytes · SHA-256 {v['sha256'][:12]}")
    if d["omitidas"]:
        print(f"  secciones de revisión que se quedan ({len(d['omitidas'])}):")
        for o in d["omitidas"]:
            print(f"    - «{o['cabecera'][:90]}»: {o['motivo']}")
    fc = d.get("fases_cerradas")
    if fc is not None:
        for f in fc["archivadas"]:
            print(f"  fase cerrada archivada: «{f['fase'][:60]}» ({', '.join(f['tareas'])})")
        for f in fc["omitidas"]:
            print(f"  fase que se queda: «{f['fase'][:60]}»: {f['motivo']}")
        for tarea, v in fc["veredictos"].items():
            print(f"    - {tarea}: veredicto final {v}")
    a, b = d["bytes_antes"], d["bytes_despues"]
    pct = f" ({(a - b) * 100 / a:.0f} % menos)" if a and b < a else ""
    print(f"  bytes: {a} → {b}{pct}")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Archiva la historia cerrada del ledger tasks.md")
    ap.add_argument("carpeta", help="carpeta de la iniciativa (docs/roadmap/<fecha>-<slug>)")
    ap.add_argument("--apply", action="store_true", help="escribe (sin esto: plan en seco)")
    ap.add_argument("--verificacion-max", type=int, default=LL.VERIFICACION_MAX,
                    help=f"caracteres de Verificación a partir de los que se recorta "
                         f"(por defecto {LL.VERIFICACION_MAX})")
    ap.add_argument("--notas-max", type=int, default=NOTAS_MAX,
                    help=f"caracteres de `Notas` (tareas completado) a partir de los que se recorta "
                         f"(por defecto {NOTAS_MAX})")
    ap.add_argument("--fases-cerradas", action="store_true",
                    help="archiva también TODAS las secciones de revisión (incluidas las finales) de "
                         "las fases con todas sus tareas completado/cancelado con `Cerrada`; deja el "
                         "veredicto final en «Historial archivado» y archiva los bloques de Evidencia "
                         "de las tareas completadas de esas fases")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--history-max-bytes", type=int, default=MAX_ARCHIVE_BYTES,
                    help="explicit history I/O budget in bytes (default 8388608, maximum 134217728)")
    ap.add_argument("--fecha", default=None, help="fecha de las entradas (AAAA-MM-DD; hoy por defecto)")
    args = ap.parse_args(argv)
    if not 1 <= args.history_max_bytes <= MAX_HISTORY_BUDGET:
        ap.error('--history-max-bytes must be between 1 and 134217728')

    fecha = args.fecha or datetime.date.today().isoformat()
    if not _FECHA_RE.match(fecha):
        print(f"ledger-archive: --fecha «{fecha}» no es AAAA-MM-DD", file=sys.stderr)
        return 2
    if args.verificacion_max < 1:
        print("ledger-archive: --verificacion-max tiene que ser un entero positivo", file=sys.stderr)
        return 2
    if args.notas_max < 1:
        print("ledger-archive: --notas-max tiene que ser un entero positivo", file=sys.stderr)
        return 2
    carpeta = args.carpeta
    if not os.path.isfile(os.path.join(carpeta, "tasks.md")):
        print(f"ledger-archive: no existe {os.path.join(carpeta, 'tasks.md')}", file=sys.stderr)
        return 2
    try:
        plan = planificar(carpeta, args.verificacion_max, fecha, args.notas_max,
                          fases=args.fases_cerradas)
    except (OSError, ValueError) as e:
        print(f"ledger-archive: ledger ilegible ({e})", file=sys.stderr)
        return 2

    motivo = verificar(plan)
    if motivo:
        print(f"ledger-archive: no se escribe nada — {motivo}", file=sys.stderr)
        return 1
    aplicado = False
    if args.apply and plan["despues"] != plan["antes"]:
        try:
            aplicar(plan, carpeta, fecha, history_max_bytes=args.history_max_bytes)
        except (OSError, ValueError) as e:
            print(f"ledger-archive: histórico ilegible ({e}); no se escribe nada", file=sys.stderr)
            return 2
        aplicado = True                            # «aplicado» = se escribió algo
    d = informe(plan, aplicado)
    if args.json:
        print(json.dumps(d, ensure_ascii=False, indent=2))
    else:
        imprimir(d, carpeta)
    return 0


if __name__ == "__main__":
    sys.exit(main())
