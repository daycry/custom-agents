#!/usr/bin/env python3
"""
roadmap-dashboard - generador
Escanea docs/roadmap/<fecha>-<slug>/ y produce:
  - un dashboard en Markdown (--md RUTA)             -> para publicar en Confluence
  - un resumen JSON de todas las iniciativas (--json)
La presentación HTML de la cartera ya no vive aquí: es del panel (skill plugin-panel).
Sin dependencias externas (solo stdlib). No modifica los ficheros de roadmap.

Uso:
  python build_dashboard.py --root docs/roadmap --md   docs/roadmap/dashboard.md
  python build_dashboard.py --root docs/roadmap --json
"""
import argparse
import datetime
import glob
import hashlib
from collections import OrderedDict
from threading import Lock
import json
import os
import re
import sys

# Consola Windows (cp1252) o tuberías: reconfigurar ANTES de leer o imprimir nada (GOT-005).
for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001 — sin reconfigure, ya leído o None (capsys, pythonw)

# ---- estados y colores ------------------------------------------------------
SPEC_STATES = ["borrador", "aprobada", "implementada", "obsoleta"]
EVAL_STATES = ["borrador", "en-progreso", "en-revision", "completado", "cancelado"]


def parse_frontmatter(text):
    """Lee un frontmatter YAML sencillo (key: value) al inicio del fichero."""
    m = re.match(r"^\s*---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not m:
        return {}
    fm = {}
    for line in m.group(1).splitlines():
        line = line.split("#", 1)[0].rstrip()  # quita comentarios inline
        if ":" in line:
            k, v = line.split(":", 1)
            fm[k.strip()] = v.strip()
    return fm


def _gen_toks_inline(v):
    """Dict inline con o sin comillas: { entrada: 1, \"salida\": 2 }."""
    toks = {}
    for tk, tv in re.findall(r"[\"']?([\w_]+)[\"']?\s*:\s*([\d]+)", v):
        toks[tk] = int(tv)
    return toks or None


def _gen_tokens_reales(v, lines, i, indent):
    """Valor de `tokens_reales`: dict inline, bloque anidado YAML, o None. Devuelve (valor, i)."""
    if v.startswith("{"):
        return _gen_toks_inline(v), i
    if v and v.lower() not in ("null", "~", "none"):
        return None, i  # escalar no-dict → sin medida
    # posible bloque anidado estilo YAML estándar: consumir hijos más indentados
    toks = {}
    j = i + 1
    while j < len(lines):
        hijo = re.match(r"(\s+)[\"']?([\w_]+)[\"']?\s*:\s*([\d]+)\s*(?:#.*)?$", lines[j])
        if not hijo or len(hijo.group(1)) <= len(indent):
            break
        toks[hijo.group(2)] = int(hijo.group(3))
        j += 1
    return (toks or None), (j - 1 if toks else i)


# Claves de procedencia y cobertura de `usage-meter.py close` (D-086) con tipo propio.
_GEN_CONTADORES = ("transcripts_leidos", "transcripts_subagente", "transcripts_con_error")
_GEN_LISTAS = ("coste_sin_precio",)


def _gen_lista(v, lines, i, indent):
    """Lista inline (`[a, 'b']`, `[]`) o en bloque YAML (`- a`); null → None. Devuelve (valor, i)."""
    if v.startswith("["):
        cuerpo = v.strip()[1:].rstrip("]").strip()
        return [x.strip().strip("'\"") for x in cuerpo.split(",") if x.strip().strip("'\"")], i
    if v:
        return None, i  # null, ~ o un escalar: no es una lista declarada
    items, j = [], i + 1
    while j < len(lines):
        hijo = re.match(r"(\s+)-\s*(.*?)\s*(?:#.*)?$", lines[j])
        if not hijo or len(hijo.group(1)) <= len(indent):
            break
        if hijo.group(2).strip("'\""):
            items.append(hijo.group(2).strip("'\""))
        j += 1
    return (items, j - 1) if j > i + 1 else (None, i)


def _gen_valor(k, v):
    """Valor de una clave `generacion:` que NO es `tokens_reales`."""
    if k == "medicion_persistida":
        return {"true": True, "false": False}.get(v.lower())
    if k in ("eur", "horas_ia", "ratio_usado"):
        # numérico solo si el valor EMPIEZA por número (evita "verificar 2026" → 2026)
        mnum = re.match(r"~?\s*(-?[\d]+(?:[.,]\d+)?)", v)
        return float(mnum.group(1).replace(",", ".")) if mnum else None
    if k == "revision_medicion":
        return (int(v) if re.fullmatch(r"[1-9][0-9]{0,18}", v)
                and int(v) <= 2**63 - 1 else None)
    if k in _GEN_CONTADORES:
        return int(v) if re.fullmatch(r"[0-9]{1,18}", v) else None  # null/texto → None, nunca 0
    v = v.strip("'\"")
    return None if v.lower() in ("", "null", "~", "none") else v


def _generacion_de_lineas(lines, start):
    gen = {}
    i = start + 1
    while i < len(lines):
        ln = lines[i]
        if ln.lstrip().startswith("#"):
            i += 1
            continue  # comentario suelto (aunque esté a columna 0) no corta el bloque
        if ln.strip() and not ln.startswith((" ", "\t")):
            break  # fin del bloque anidado
        mm = re.match(r"(\s+)[\"']?([\w_]+)[\"']?\s*:\s*(.*)", ln)
        if not mm:
            i += 1
            continue
        indent, k, v = mm.group(1), mm.group(2), mm.group(3).split("#", 1)[0].strip()
        if k == "tokens_reales":
            gen[k], i = _gen_tokens_reales(v, lines, i, indent)
        elif k in _GEN_LISTAS:
            gen[k], i = _gen_lista(v, lines, i, indent)
        else:
            gen[k] = _gen_valor(k, v)
        i += 1
    return gen or None


def parse_generacion(text):
    """Lee el bloque `generacion:` del frontmatter (iniciativa coste-generacion):
    coste real de producir el documento. Devuelve dict o None (sin bloque = sin datos,
    NUNCA 0 inventado). Parser tolerante: claves anidadas por indentación y dict
    inline para tokens_reales."""
    m = re.match(r"^\s*---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not m:
        return None
    lines = m.group(1).splitlines()
    try:
        start = next(i for i, ln in enumerate(lines)
                     if re.match(r"^generacion\s*:", ln))
    except StopIteration:
        return None

    return _generacion_de_lineas(lines, start)


def _miles(n):
    """42123 → '42.123' (separador de miles europeo)."""
    return f"{int(n):,}".replace(",", ".")


def _load_fmt_horas():
    """Helper ÚNICO de formato XhYm: se importa de agent-kits/shared/usage-meter.py
    (mismo bundle: skills/roadmap-dashboard/scripts → ../../.. → agent-kits/shared).
    Solo si el bundle está incompleto se usa el fallback local equivalente."""
    import importlib.util
    base = os.path.dirname(os.path.abspath(__file__))
    cand = os.path.normpath(os.path.join(
        base, "..", "..", "..", "agent-kits", "shared", "usage-meter.py"))
    try:
        spec = importlib.util.spec_from_file_location("usage_meter", cand)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.fmt_horas
    except Exception:
        def _fallback(horas):
            total_min = round(float(horas) * 60)
            h, mnt = divmod(total_min, 60)
            return f"{h}h {mnt}m" if h and mnt else (f"{h}h" if h else f"{mnt}m")
        return _fallback


_FMT_HORAS = None


def _xhym(horas):
    """Duración legible XhYm (delegado en usage-meter.fmt_horas — helper único C-08)."""
    global _FMT_HORAS
    if horas is None:
        return "—"
    if _FMT_HORAS is None:
        _FMT_HORAS = _load_fmt_horas()
    try:
        return _FMT_HORAS(horas)
    except (ValueError, OverflowError):
        return "—"


def table_value(text, key):
    """Extrae el valor de una fila markdown tipo | **key** | valor | ... |."""
    for line in text.splitlines():
        if "|" not in line:
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        label = re.sub(r"[*`]", "", cells[0]).strip().lower()
        if label == key.lower():
            val = re.sub(r"[*`]", "", cells[1]).strip()
            return val or None
    return None


def table_value_any(text, keys, prefixes=()):
    """Primer valor de `table_value` para cualquiera de `keys` (etiqueta exacta) o, si no hay,
    la primera fila cuya etiqueta EMPIECE por alguno de `prefixes` (p. ej. «Coste humano a 50 EUR/h»).
    El valor se devuelve como TEXTO: nunca se convierte a número (la coma de «1,300 EUR» es de miles)."""
    for k in keys:
        v = table_value(text, k)
        if v:
            return v
    for line in text.splitlines():
        if "|" not in line:
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        label = re.sub(r"[*`]", "", cells[0]).strip().lower()
        if any(label.startswith(pf.lower()) for pf in prefixes):
            val = re.sub(r"[*`]", "", cells[1]).strip()
            if val:
                return val
    return None


# LISTA CERRADA de lo que cuenta como cifra: un número con su unidad y, si acaso, su procedencia. Un cálculo, un rango,
# un texto o una unidad desconocida no dan cifra: es mejor un guion que un número falso.
_MEDIDA = re.compile(r"[~≈]?\s*([1-9]\d{0,2}(?:[.,]\d{3}){2,}|\d+(?:[.,]\d+)?)\s*(h|k|m|tok(?:ens)?)?"
                     r"(?:\s*\((medido|estimado|est\.?)(,[^()\d]*)?\))?", re.I)
_GRUPO_DE_MILES = re.compile(r"[1-9]\d{0,2}[.,]\d{3}")


def _medida(texto, tokens=False):
    """(valor, ¿dice exactamente «(medido)»?) de una mitad «real» o «est.» de la fila TOTAL; None si no es una cifra."""
    m = _MEDIDA.fullmatch(texto.strip())
    if not m:
        return None
    numero, unidad = m.group(1), (m.group(2) or "").lower()
    if (unidad == "h") if tokens else unidad not in ("", "h"):
        return None                   # horas en la columna de tokens, o al revés
    # Los tokens son enteros: «2.073k» son miles de miles. En horas, un solo grupo de tres cifras son decimales.
    miles = len(re.findall(r"[.,]", numero)) > 1 or (tokens and unidad != "m" and _GRUPO_DE_MILES.fullmatch(numero))
    valor = float(re.sub(r"[.,]", "", numero) if miles else numero.replace(",", "."))
    if tokens and unidad not in ("k", "m") and valor % 1:
        return None                   # «0,70 / 32 M»: no hay medio token y la unidad no se adivina
    return round(valor * {"k": 1000, "m": 1000000}.get(unidad, 1), 6), (m.group(3) or "").lower() == "medido" and not m.group(4)


def _real_est(cell, tokens=False):
    """(real, est) de una celda «real / est.» del TOTAL del ledger. El 0 real con el que nace la plantilla («0 / 40h»)
    no es una medida: solo cuenta escrito «0 (medido) / 40h»."""
    partes = cell.split("/", 1)
    if len(partes) < 2:
        return None, None
    real, est = (_medida(p, tokens) for p in partes)
    return (real[0] if real and (real[0] or real[1]) else None), (est[0] if est else None)


_IMPORTE = r"(?:\d{1,3}(?:[.,]\d{3})+(?:[.,]\d{1,2})?|\d+(?:[.,]\d{1,2})?)"
_UNIDAD_ESTIMADA = {"h": r"h(?:oras)?\b(?:\s+humanas\b)?", "eur": r"(?:€|EUR\b|euros\b)"}
MARGEN_POR_DEFECTO = 20               # «X base» sin porcentaje: el margen de la plantilla del evaluator


def estimacion_unica(texto, unidad):
    """(«~»/«≈» o «», número tal como está escrito) de una estimación de `evaluation.md` que es UNA cifra; None si no.

    Lista cerrada: la cifra con su unidad («h» o «eur») y, si acaso, un paréntesis con un desglose que CUADRA con ella
    (`_es_desglose`) y su valor anterior («— antes 48h»). Un cálculo, un rango, dos alternativas o un texto no dan
    cifra, tampoco si están en el paréntesis."""
    if len(texto or "") > 400:
        return None                   # una cifra con su desglose cabe de sobra; acota también el coste del patrón
    cantidad = rf"[~≈]?\s*({_IMPORTE})\s*{_UNIDAD_ESTIMADA[unidad]}"
    m = re.fullmatch(rf"([~≈]?)\s*({_IMPORTE})\s*{_UNIDAD_ESTIMADA[unidad]}(?:\s*\(([^()]*)\))?"
                     rf"(?:\s*—\s*antes\s+{cantidad})?", (texto or "").strip(), re.I)
    if not m or (m.group(3) is not None and not _es_desglose(m.group(3), m.group(2), re.compile(cantidad, re.I))):
        return None
    return m.group(1), m.group(2)


def importe(numero):
    """El número de un importe escrito: «1.116,60» → 1116.6 y «2,800» → 2800.0 (un grupo de tres cifras son miles)."""
    entero, decimales = re.fullmatch(r"(.*?)(?:[.,](\d{1,2}))?", numero).groups()
    return float(re.sub(r"[.,]", "", entero) + "." + (decimales or "0"))


def _es_desglose(dentro, total, cantidad):
    """¿Desglosa el paréntesis la cifra `total`? Lo decide la ARITMÉTICA y no la redacción: cuadra entero, o cuadra cada
    tramo separado por «;». El valor anterior («antes 48h») no participa. Lo que no cuadra no da cifra."""
    tramos = [t.strip() for t in dentro.split(";")]
    actuales = [t for t in tramos if not re.fullmatch(rf"antes\s+{cantidad.pattern}", t, re.I)]
    return _cuadra(" ".join(actuales), total, cantidad) or all(_cuadra(t, total, cantidad) for t in actuales)


def _cuadra(tramo, total, cantidad):
    """¿Suman `total` las cantidades del tramo, con su margen si lo lleva? Cualquier otro número o signo que no sea «+»
    es un cálculo, un rango u otra unidad, y no cuadra."""
    cantidades = [importe(m.group(1)) for m in cantidad.finditer(tramo)]
    resto = cantidad.sub(" ", tramo)
    margen = re.search(r"\+\s*(\d{1,3})\s*%$", tramo)
    if margen:
        resto = margen.re.sub("", resto)
    if not cantidades or re.search(r"[^\s+,.:a-záéíóúüñç]", resto, re.I):
        return False
    margenes = [int(margen.group(1))] if margen else [0] + [MARGEN_POR_DEFECTO] * bool(re.search(r"\bbase\b", resto, re.I))
    # Redondeo: a la unidad si el total es entero, a su último decimal si no, y a un 1 por mil en los importes grandes.
    valor, decimales = importe(total), re.search(r"[.,](\d{1,2})$", total)
    tolerancia = max(10.0 ** -len(decimales.group(1)) if decimales else 0.5, valor / 1000) + 1e-6
    return any(abs(sum(cantidades) * (100 + m) / 100 - valor) <= tolerancia for m in margenes)


def parse_progress_totals(text):
    """Lee la fila TOTAL del 'Resumen de progreso' de tasks.md → real/est por categoría. Lo no medido es None."""
    header = total = None
    for ln in text.splitlines():
        if "|" not in ln:
            continue
        low = ln.lower()
        if "progreso" in low and re.match(r"\s*\|[\s*`]*fase[\s*`]*\|", low):
            header = ln
        elif header and re.match(r"\s*\|[\s*`]*total\b", low) and "**" in ln:
            total = ln
            break                     # la del resumen: ninguna tabla posterior del ledger la sustituye
    if not header or not total:
        return None
    hc = [c.strip() for c in header.strip().strip("|").split("|")]
    tc = [c.strip() for c in total.strip().strip("|").split("|")]
    res = {}
    for i, h in enumerate(hc):
        if i >= len(tc):
            continue
        hl = re.sub(r"[*`]", "", h).lower()
        cell = re.sub(r"[*`]", "", tc[i])
        if "human" in hl:
            res["humanas"] = _real_est(cell)
        elif "ia" in hl:
            res["ia"] = _real_est(cell)
        elif "supervis" in hl:
            res["supervision"] = _real_est(cell)
        elif "token" in hl:
            res["tokens"] = _real_est(cell, tokens=True)
    return res or None


def _scan_rutas(path):
    """Rutas de los artefactos de una carpeta de iniciativa (existan o no)."""
    return {
        "spec": os.path.join(path, "spec.md"),
        "eval": os.path.join(path, "evaluation.md"),
        "plan": os.path.join(path, "improvement-plan.md"),
        "design": os.path.join(path, "design.md"),   # opcional (agente architect, parity-core)
        "tasks": os.path.join(path, "tasks.md"),
        "testing": os.path.join(path, "testing"),
    }


def _scan_rec_base(name, path, r):
    return {
        "slug": name, "path": path,
        "titulo": name, "descripcion": None,
        "spec_estado": None, "eval_estado": None,
        "prioridad": None, "coste": None, "esfuerzo": None,
        "tokens": None, "multiplicador": None, "caracteristicas": None,
        "creado": None, "actualizado": None, "progreso": None,
        "has_spec": os.path.exists(r["spec"]),
        "has_eval": os.path.exists(r["eval"]),
        "has_plan": os.path.exists(r["plan"]),
        "has_design": os.path.exists(r["design"]),
        "design_estado": None,
        "has_tasks": os.path.exists(r["tasks"]),
        "ledger_estado": None, "tareas": None,
        "has_testing": os.path.isdir(r["testing"]),
        "via_rapida": False,
    }


def _scan_leer_spec(rec, t):
    fm = parse_frontmatter(t)
    rec["spec_estado"] = fm.get("estado")
    rec["descripcion"] = fm.get("descripcion")
    rec["creado"] = fm.get("creado")
    rec["actualizado"] = fm.get("actualizado")
    hm = re.search(r"^#\s+(.+)$", t, re.M)
    if hm:
        rec["titulo"] = hm.group(1).strip()


def _scan_leer_eval(rec, t):
    # Dos familias de etiquetas: histórica (Coste / Esfuerzo humano) y nueva (Tiempo humano /
    # Coste humano a N EUR/h / Coste humano (N EUR/h)). Sin fila «Estado» → `estado:` del frontmatter.
    rec["eval_estado"] = table_value(t, "Estado") or parse_frontmatter(t).get("estado")
    rec["prioridad"] = table_value(t, "Prioridad global")
    rec["caracteristicas"] = table_value(t, "Características") or \
        table_value(t, "Características evaluadas")
    # T-42 (plugin-audit-2): las etiquetas reales del evaluator llevan sufijo («Esfuerzo humano (referencia)»,
    # «Esfuerzo humano equivalente», «Coste (presupuesto humano + tokens)», «Coste de referencia (…)»): se leen
    # por prefijo; si no hay tabla, la estimación en prosa; «No se solicitó presupuesto» se declara, no se avisa.
    rec["coste"] = table_value_any(t, ("Coste",), ("Coste humano", "Coste (", "Coste de referencia"))
    rec["esfuerzo"] = table_value_any(t, ("Esfuerzo humano", "Tiempo humano"),
                                      ("Esfuerzo humano", "Tiempo humano", "Horas humanas"))
    if not rec["esfuerzo"]:
        m = re.search(r"\*\*(\d+(?:[.,]\d+)?\s*h\s+humanas)", t)
        rec["esfuerzo"] = m.group(1) if m else None
    if not rec["coste"]:
        m = re.search(r"coste[^\n*]*?\*\*(\d[\d.,]*\s*(?:EUR|€))\*\*", t, re.I)
        rec["coste"] = m.group(1) if m else None
    if re.search(r"no se solicit[oó] presupuesto", t, re.I):
        rec["coste"] = rec["coste"] or "no estimado"
        rec["esfuerzo"] = rec["esfuerzo"] or "no estimado"
    rec["tokens"] = table_value(t, "Tokens IA")
    rec["multiplicador"] = table_value(t, "Multiplicador productividad")


_summaries = OrderedDict()
_summary_lock = Lock()


def _task_summary(text):
    """Reuse only aggregate numbers, never project text, names or paths."""
    key = (hashlib.sha256(text.encode("utf-8")).digest(), _ESTADOS_TAREAS)
    with _summary_lock:
        summary = _summaries.get(key)
        if summary is not None:
            _summaries.move_to_end(key)
    if summary is None:
        states = _task_states(text)
        summary = (parse_progress_totals(text), _count_states(states), bool(states))
        with _summary_lock:
            _summaries[key] = summary
            if len(_summaries) > 128:
                _summaries.popitem(last=False)
    progress, counts, derivable = summary
    return (progress.copy() if progress else None), counts.copy(), derivable


def _scan_leer_tasks(rec, tasks_text):
    rec["progreso"], rec["tareas"], rec["_derivable"] = _task_summary(tasks_text)
    rec["ledger_estado"] = parse_frontmatter(tasks_text).get("estado") or table_value(tasks_text, "Estado")
    # T-43: si falta la sección de tareas, un ledger sin `### T-XX` (checklist heredada, `- [x] C-01 …`) no permite derivar la fase: ni «vía rápida»
    # ni «planificada» por un 0/0. Marca interna: `_scan_una` la cambia por `ledger_sin_tareas: true` (clave aditiva,
    # solo cuando aplica: el `--json` de los demás no cambia).
    # Vía rápida: cuando falta la spec, o el propio ledger la DECLARA en su fila Plan
    # («| **Plan** | n/a — **vía rápida** …»). Lo segundo cubre las vías rápidas
    # que nacen de una spec de backlog, que sí tienen spec.md.
    declarada = bool(re.search(
        r"^\|\s*\*\*Plan\*\*\s*\|.*v[íi]a\s+r[áa]pida", tasks_text,
        re.M | re.I))
    if not rec["has_spec"] or declarada:
        rec["via_rapida"] = True
        if not rec["has_spec"]:
            # sin spec, el título sale del propio ledger
            hm = re.search(
                r"^#\s+(?:Checklist de Tareas\s*[—-]\s*)?(.+)$", tasks_text, re.M)
            if hm:
                rec["titulo"] = hm.group(1).strip()


def _scan_artifacts(rec, paths):
    """Derive the view and generation costs from the same read of each artifact."""
    generation = {}
    for label in ("spec", "eval", "design", "plan", "tasks"):
        if not rec["has_" + label]:
            continue
        with open(paths[label], encoding="utf-8", errors="replace") as stream:
            text = stream.read()
        if label == "spec":
            _scan_leer_spec(rec, text)
        elif label == "eval":
            _scan_leer_eval(rec, text)
        elif label == "design":
            rec["design_estado"] = parse_frontmatter(text).get("estado")
        elif label == "tasks":
            _scan_leer_tasks(rec, text)
        cost = parse_generacion(text)
        if cost:
            generation[label] = cost
    rec["generacion"] = generation or None


def _load_parse_ledger():
    """Parser CANÓNICO de estados de tarea (`ledger-lint.estados_tareas`, ADR-016; T-42 fix1, gap 14): el panel
    no mantiene un segundo parser. fix2 (gap 9): la profundidad ligera del mismo parser (solo estados, mismas
    reglas que `parse_ledger`), una vez por ledger y con la lectura ya hecha. Mismo bundle que `usage-meter.py`
    (../../../agent-kits/shared); solo si el bundle está incompleto (paquete portable de la skill) devuelve
    None y se usa el recuento local mínimo."""
    import importlib.util
    base = os.path.dirname(os.path.abspath(__file__))
    cand = os.path.normpath(os.path.join(base, "..", "..", "..", "agent-kits", "shared", "ledger-lint.py"))
    try:
        spec = importlib.util.spec_from_file_location("dashboard_ledger_lint", cand)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.estados_tareas
    except Exception:  # noqa: BLE001 — bundle incompleto: recuento local
        return None


_ESTADOS_TAREAS = _load_parse_ledger()


def _estados_locales(text):
    estados, actual = [], None
    for linea in text.splitlines():
        if re.match(r"^###\s+T-\d+", linea):
            actual = len(estados)
            estados.append("borrador")
        elif actual is not None:
            m = re.match(r"^\s*-\s*\*\*Estado\*\*\s*:\s*(.+)$", linea)
            if m:
                estados[actual] = _norm_estado(m.group(1)) or "borrador"
                actual = None
    return estados


def _task_states(text):
    if _ESTADOS_TAREAS is not None:
        return [state or "borrador" for state in _ESTADOS_TAREAS(text)]
    return _estados_locales(text)


def contar_tareas(text):
    """Cuenta las tareas del ledger excluyendo las canceladas del total."""
    return _count_states(_task_states(text))


def _count_states(estados):
    vivas = [e for e in estados if e != "cancelado"]
    return {"completadas": vivas.count("completado"), "total": len(vivas),
            "abiertas": sum(e != "completado" for e in vivas),
            "iniciadas": sum(e in ("en-progreso", "en-revision", "completado") for e in vivas)}


def _scan_fase(rec):
    """Fase derivada de los ESTADOS y del progreso del ledger (T-42), no de los ficheros presentes:
    cancelada · completada · en curso N/M · planificada · vía rápida · evaluada · solo spec. Un ledger sin
    `### T-XX` (T-43) conserva el estado que DECLARA (completado → completada; en-progreso → en curso) y, si no
    declara ninguno de esos, es «no derivable»: nunca «vía rápida» ni «planificada» por un 0/0."""
    spec, ev = _norm_estado(rec.get("spec_estado")), _norm_estado(rec.get("eval_estado"))
    ledger, t = _norm_estado(rec.get("ledger_estado")), rec.get("tareas")
    if "cancelado" in (ev, ledger) or spec == "obsoleta":
        return "cancelada"
    if t and not t["total"] and rec.get("_derivable") and ledger != "completado":
        return "cancelada"            # tiene tareas y todas están canceladas: no queda nada por hacer
    if t and t["total"]:
        if not t["abiertas"]:
            return "completada"
        if t["iniciadas"]:
            return f"en curso {t['completadas']}/{t['total']}"
    if ledger == "completado":
        return "completada"
    if ledger in ("en-progreso", "en-revision"):
        return "en curso"
    if rec.get("_derivable") is False:
        return "no derivable"
    if rec["has_plan"] or (rec["has_tasks"] and not rec.get("via_rapida")):
        return "planificada"
    if rec.get("via_rapida"):
        return "vía rápida"
    if rec["has_eval"]:
        return "evaluada"
    return "solo spec"


def situacion(rec):
    """La `fase` de una iniciativa en el vocabulario cerrado que muestran el panel y la consola:
    `cerrada` · `activa` (con trabajo pendiente) · `por_preparar` · `cancelada` · `sin_datos` (no se pudo leer o el
    ledger no permite derivarla). Única traducción de la fase: ninguna pantalla la recalcula desde los recuentos."""
    fase = (rec or {}).get("fase")
    if fase in (None, "no derivable"):
        return "sin_datos"
    if fase == "completada":
        return "cerrada"
    if fase == "cancelada":
        return "cancelada"
    if fase.startswith("en curso") or (rec.get("tareas") or {}).get("abiertas"):
        return "activa"
    return "por_preparar"


def _scan_una(path):
    """Registro de una carpeta de iniciativa, o None si no lo es."""
    name = os.path.basename(path)
    r = _scan_rutas(path)
    rec = _scan_rec_base(name, path, r)
    if not (rec["has_spec"] or rec["has_eval"] or rec["has_tasks"]):
        return None
    _scan_artifacts(rec, r)
    rec["fase"] = _scan_fase(rec)
    if rec.pop("_derivable", True) is False:
        rec["ledger_sin_tareas"] = True
    return rec


def scan(root):
    inits = []
    for path in sorted(glob.glob(os.path.join(root, "*"))):
        if not os.path.isdir(path):
            continue
        rec = _scan_una(path)
        if rec is not None:
            inits.append(rec)
    return inits


def _norm_estado(s):
    """Normaliza un estado para comparar: quita emojis/decoración en cualquier posición
    ('completado ✅' y '✅ completado' → 'completado'). Devuelve la primera palabra de
    estado encontrada — los sufijos textuales raros se conservan para no suprimir avisos."""
    if not s:
        return s
    palabras = re.findall(r"[a-záéíóúü-]+", s.strip().lower())
    return "-".join(palabras) if palabras else s.strip().lower()


def warnings_for(inits):
    """Avisos no fatales: campos que no se han podido leer (posible desajuste de
    etiquetas entre las plantillas y este parser) e incoherencias de estado.
    Las comparaciones de estado se hacen NORMALIZADAS (los emojis de decoración
    no son incoherencias)."""
    warns = []
    for r in inits:
        s = r["slug"]
        if r["has_eval"]:
            missing = [k for k in ("eval_estado", "coste", "esfuerzo") if not r.get(k)]
            if missing:
                warns.append(f"{s}: evaluation.md presente pero no se leyeron "
                             f"{', '.join(missing)} (¿cambiaron las etiquetas de la tabla?)")
        if r.get("ledger_sin_tareas"):
            warns.append(f"{s}: tasks.md sin tareas `### T-XX` (ledger heredado): fase no derivable")
        if r["has_spec"] and not r["spec_estado"]:
            warns.append(f"{s}: spec.md sin 'estado' en el frontmatter")
        if _norm_estado(r["spec_estado"]) == "aprobada" and r["has_eval"] \
                and _norm_estado(r["eval_estado"]) not in (None, "completado"):
            warns.append(f"{s}: spec 'aprobada' pero evaluación '{r['eval_estado']}' "
                         f"(se esperaba 'completado')")
        if _norm_estado(r["spec_estado"]) == "implementada" and not r["has_plan"] \
                and not r.get("via_rapida"):
            # en vía rápida NO hay improvement-plan.md por diseño: el ledger es todo el plan
            warns.append(f"{s}: spec 'implementada' pero sin improvement-plan.md")
    return warns



# ---- Markdown (para Confluence) --------------------------------------------
def md_cell(val):
    """Valor seguro para una celda de tabla markdown (sin romper con | ni saltos)."""
    if val is None:
        return "—"
    return str(val).replace("|", "/").replace("\n", " ").strip() or "—"


def _render_md_tabla_iniciativas(inits):
    out = ["## Iniciativas", "",
           "| Iniciativa | Spec | Evaluación | Prioridad | Fase | Coste | Esfuerzo | Tokens | Prod. |",
           "|---|---|---|---|---|---|---|---|---|"]
    for r in inits:
        out.append("| " + " | ".join(md_cell(x) for x in [
            f"{r['titulo']} (`{r['slug']}`)",
            r["spec_estado"], r["eval_estado"] if r["has_eval"] else "—",
            r["prioridad"], r["fase"], r["coste"], r["esfuerzo"],
            r["tokens"], r["multiplicador"],
        ]) + " |")
    out.append("")
    return out


def _render_md_tabla_artefactos(inits):
    out = ["## Artefactos por iniciativa", "",
           "| Iniciativa | spec | evaluación | diseño | plan | tasks | testing |",
           "|---|---|---|---|---|---|---|"]
    mark = lambda b: "✅" if b else "—"
    for r in inits:
        diseno = (f"✅ {md_cell(r['design_estado'])}" if r.get("design_estado") else "✅") if r.get("has_design") else "—"
        out.append("| " + " | ".join([
            md_cell(r["slug"]), mark(r["has_spec"]), mark(r["has_eval"]), diseno,
            mark(r["has_plan"]), mark(r["has_tasks"]), mark(r["has_testing"]),
        ]) + " |")
    out.append("")
    return out


def render_markdown(inits, root):
    """Dashboard en Markdown, apto para publicarse como página de Confluence."""
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    by_spec = {}
    for r in inits:
        k = r["spec_estado"] or "sin-dato"
        by_spec[k] = by_spec.get(k, 0) + 1

    out = []
    out.append("# 🗺️ Roadmap — estado de iniciativas")
    out.append("")
    out.append(f"> Generado automáticamente el **{now}** · **{len(inits)}** iniciativa(s). "
               "Página de solo lectura; el estado real vive en `docs/roadmap/`. No editar a mano.")
    out.append("")
    if not inits:
        out.append("_No hay iniciativas en el roadmap todavía._")
        out.append("")
        return "\n".join(out)

    reparto = " · ".join(f"{n} {st}" for st, n in sorted(by_spec.items(), key=lambda x: -x[1]))
    out.append(f"**Reparto por estado (spec):** {reparto}")
    out.append("")
    out.extend(_render_md_tabla_iniciativas(inits))
    out.extend(_render_md_tabla_artefactos(inits))
    return "\n".join(out)


def _fmt(x):
    if x is None:
        return "—"
    return str(int(x)) if float(x).is_integer() else f"{x:.1f}"


def agregar(pares):
    """(real, est) de unas categorías `(real, est)`, siempre comparables entre sí.

    Con alguna categoría medida solo cuentan las medidas, y sin estimación de alguna de ellas no hay `est`; sin ninguna
    medida, real None y toda la estimación. Es lo que se muestra y también lo que entra en desviaciones y totales."""
    medidas = [p for p in pares if p[0] is not None]
    if any(p[1] is None for p in medidas):
        return sum(p[0] for p in medidas), None
    return tuple(_suma_presentes(p[i] for p in (medidas or pares)) for i in (0, 1))


def _suma_presentes(valores):
    presentes = [v for v in valores if v is not None]
    return sum(presentes) if presentes else None


def _desviacion(par):
    return f"{(par[0] - par[1]) / par[1] * 100:+.0f}%" if par and par[0] is not None and par[1] else "—"


def _metrics_filas(inits):
    """Filas de la tabla real-vs-estimado, acumulados comparables de la fila TOTAL (None = nada que comparar) y
    cuántas iniciativas no tienen medida de producción."""
    tot, rows, sin_medida = {"p": None, "h": None, "t": None}, [], 0
    for r in inits:
        p = r.get("progreso")
        if not p:
            continue
        ia = p.get("ia") or (None, None)
        su = p.get("supervision") or (None, None)
        hu = p.get("humanas") or (None, None)
        tk = p.get("tokens") or (None, None)
        pr, pe = produccion = agregar([ia, su])
        sin_medida += pr is None
        for clave, par in (("p", produccion), ("h", hu), ("t", tk)):
            if None not in par:
                tot[clave] = tuple(a + b for a, b in zip(tot[clave] or (0, 0), par))
        rows.append("| {t} | {pr} / {pe}h | {d} | {hr} / {he}h | {tr} / {te} |".format(
            t=md_cell(r["titulo"]), pr=_fmt(pr), pe=_fmt(pe),
            d=_desviacion(produccion),
            hr=_fmt(hu[0]), he=_fmt(hu[1]), tr=_fmt(tk[0]), te=_fmt(tk[1])))
    return rows, tot, sin_medida


def render_metrics_md(inits, root):
    """Informe real vs estimado. Producción = Tiempo IA (ejec.) + Supervisión (lo imputable)."""
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    out = ["# 📊 Roadmap — real vs estimado", "",
           f"> Generado el **{now}**. «Producción» = Tiempo IA (ejec.) + Supervisión "
           "(lo que se imputa en Jira). Real/est de la fila TOTAL de cada `tasks.md`. «—» = sin medida: "
           "no es 0. Totales y desviaciones solo comparan lo que tiene medida y estimación.", ""]
    rows, tot, sin_medida = _metrics_filas(inits)
    if not rows:
        out += ["_Aún no hay horas reales registradas en ningún `tasks.md`._",
                "", render_proceso_md(inits)]
        return "\n".join(out)
    out += ["| Iniciativa | Producción real/est | Desv. | Humanas real/est | Tokens real/est |",
            "|---|---|---|---|---|"]
    out += rows
    nada = (None, None)
    out.append("| **TOTAL** | **{}/{}h** | **{}** | **{}/{}h** | **{}/{}** |".format(
        *map(_fmt, tot["p"] or nada), _desviacion(tot["p"]),
        *map(_fmt, tot["h"] or nada), *map(_fmt, tot["t"] or nada)))
    if sin_medida:
        out += ["", f"_{sin_medida} de {len(rows)} iniciativas sin medida de producción: quedan fuera del total y de "
                "la desviación. Un 0 real se anota con su procedencia, p. ej. `0 (medido) / 3h`._"]
    out += ["", "_Desv. negativa = menos horas reales que estimadas (más eficiente). "
            "Coste € = horas × tarifa de `.claude/rates.json`._"]
    out += ["", render_proceso_md(inits)]
    return "\n".join(out)


def contar_fuentes(inits):
    """Cuenta los bloques `generacion:` de TODO el roadmap por su campo `fuente:` (E7 de la matriz
    de contratos). Devuelve `{"estimados": N, "medidos": K, "otros": O, "total": M}`, con
    `N + K + O == M`.

    Por qué existe: la cadena de calibración se alimentaba de estimaciones sin que nadie lo viera
    AGREGADO. Un bloque suelto con `fuente: estimado` es visible si lo buscas; que la mitad del
    roadmap lo sea, no. Aquí NO se deduplican las ventanas compartidas a propósito: la pregunta es
    «cuántos bloques declaran una medida que no es una medida», y cada bloque es una declaración.

    `otros` NO es relleno (gap B-12): la versión anterior devolvía solo `estimados` y `medidos` y
    los presentaba como si fueran todo el total, así que un bloque con `fuente:` ausente o escrita
    de otra forma desaparecía de las dos cuentas sin que nadie lo echara de menos — y ese bloque es
    justo el que hay que mirar, porque ni siquiera declara qué es.

    Un `generacion:` que no sea un mapa de artefactos (YAML a medio escribir, una lista, una
    cadena) se cuenta como UN bloque de fuente desconocida en vez de reventar el informe: este
    script lo corre `/roadmap-status --metrics` sobre el roadmap del proyecto CONSUMIDOR, y ahí un
    frontmatter mal escrito es cuestión de tiempo.
    """
    estimados = medidos = otros = total = 0
    for r in inits:
        gen = r.get("generacion")
        bloques = list(gen.values()) if isinstance(gen, dict) else ([gen] if gen else [])
        for g in bloques:
            total += 1
            fuente = (g.get("fuente") or "") if isinstance(g, dict) else ""
            if fuente == "estimado":
                estimados += 1
            elif fuente == "medido":
                medidos += 1
            else:
                otros += 1
    return {"estimados": estimados, "medidos": medidos, "otros": otros, "total": total}


_IDENTIDAD_GENERACION = ("fuente_id", "ventana_id", "revision_medicion")


def _identidad_generacion(g):
    """Validate comparable local metadata; never authenticate a producer."""
    source, window, revision = (g.get(key) for key in _IDENTIDAD_GENERACION)
    if (g.get("fuente") == "medido" and isinstance(g.get("tokens_reales"), dict)
            and isinstance(source, str) and re.fullmatch(r"src-[0-9a-f]{64}", source)
            and isinstance(window, str) and re.fullmatch(r"win-[0-9a-f]{32}", window)
            and type(revision) is int and 1 <= revision <= 2**63 - 1):
        return source, window, revision
    return None


def _seleccionar_snapshots_generacion(gen):
    """Keep the latest whole revision per identified source/window, without writes.

    Legacy data has no reliable source/window binding: retain its exact-copy
    compatibility, without inferring cumulative revisions from similar dates.
    """
    selected, groups, warnings = [], {}, []
    for g in gen.values():
        if not isinstance(g, dict):
            warnings.append("bloque de generación no verificable")
            continue
        if (g.get("fuente") == "medido" and "medicion_persistida" in g
                and g["medicion_persistida"] is not True):
            warnings.append("medición sin persistencia acreditada; ventana sin sumar")
            continue
        identity = _identidad_generacion(g)
        if identity:
            groups.setdefault(identity[:2], []).append((identity[2], g))
        elif g.get("fuente") == "medido" and ("medicion_persistida" in g
                or any(key in g for key in _IDENTIDAD_GENERACION)):
            warnings.append("identidad de medición incompleta o inválida; ventana sin sumar")
        else:
            selected.append(g)
    metric_fields = ("fuente", "inicio", "fin", "tokens_reales", "horas_ia", "eur",
                     "ratio_usado", "ratio_origen")
    for snapshots in groups.values():
        revision = max(item[0] for item in snapshots)
        latest = [g for rev, g in snapshots if rev == revision]
        values = tuple(latest[0].get(key) for key in metric_fields)
        if any(tuple(g.get(key) for key in metric_fields) != values for g in latest[1:]):
            warnings.append("revisiones de medición contradictorias; ventana sin sumar")
        else:
            selected.append(latest[0])
    return selected, warnings


def _clave_ventana_generacion(g, t):
    identity = _identidad_generacion(g)
    if identity:
        return ("identificada", *identity[:2])
    clave = None
    if g.get("fuente") == "medido" and isinstance(t, dict) and g.get("inicio") and g.get("fin"):
        clave = (g.get("inicio"), g.get("fin"), g.get("horas_ia"),
                 tuple(sorted(t.items())))
    return clave


def _sumar_generacion(g, t, toks, horas, docs_con_tokens, eur, eur_ok):
    if isinstance(t, dict):
        # facturables: entrada + creación de caché + salida (convención usage-meter)
        toks += (t.get("entrada") or 0) + (t.get("cache_creacion") or 0) + (t.get("salida") or 0)
        docs_con_tokens += 1
    horas += g.get("horas_ia") or 0
    if g.get("eur") is not None:
        eur += g["eur"]
    else:
        eur_ok = False
    return toks, horas, docs_con_tokens, eur, eur_ok


def _proceso_gen_stats(gen):
    """Acumula tokens/horas/€ de un `generacion` dict, deduplicando ventanas compartidas.
    Una MISMA ventana de medición puede estar declarada en dos artefactos (el planner mide
    improvement-plan.md + tasks.md juntos y escribe el mismo bloque en los dos). Se cuenta
    UNA vez: identidad de fuente/ventana y última revisión completa cuando están
    disponibles; legacy por (inicio, fin, tokens). Solo se deduplica una medición REAL idéntica
    (mismos tokens, misma ventana y mismas horas): los bloques `estimado` comparten fechas
    de referencia pero son estimaciones distintas por artefacto y deben sumarse."""
    toks = horas = docs_con_tokens = 0
    eur = 0.0
    eur_ok = True
    fuentes = set()
    ventanas = 0
    selected, avisos = _seleccionar_snapshots_generacion(gen)
    fuentes.update(g.get("fuente") or "?" for g in gen.values() if isinstance(g, dict))
    fuentes.update(g.get("fuente") or "?" for g in selected)
    for g in _ventanas_a_sumar(selected):
        ventanas += 1
        toks, horas, docs_con_tokens, eur, eur_ok = _sumar_generacion(
            g, g.get("tokens_reales"), toks, horas, docs_con_tokens, eur, eur_ok)
    if avisos:
        eur_ok = False
    return {"toks": toks, "horas": horas, "eur": eur, "eur_ok": eur_ok,
            "fuentes": fuentes, "ventanas": ventanas, "docs_con_tokens": docs_con_tokens,
            "parcial": bool(avisos), "avisos": avisos}


def _ventanas_a_sumar(selected):
    """Bloques seleccionados SIN las ventanas compartidas ya vistas (se cuentan una vez)."""
    vistas, out = set(), []
    for g in selected:
        clave = _clave_ventana_generacion(g, g.get("tokens_reales"))
        if clave is not None:
            if clave in vistas:
                continue  # ventana compartida ya contada
            vistas.add(clave)
        out.append(g)
    return out


# ---- Procedencia y cobertura (D-086): claves planas de `usage-meter.py close` ---------------
_CLASES_TOKENS = (("transcript_completa", "transcript completa"),
                  ("transcript_parcial", "transcript parcial"),
                  ("sin_medida", "sin medida"), ("desconocida", "desconocida"))
_CLASES_COSTE = (("estimado_completo", "completo"), ("estimado_incompleto", "incompleto"),
                 ("sin_coste", "sin coste"), ("desconocida", "desconocido"))
_CONTADORES_TRANSCRIPT = (("leidos", "transcripts_leidos"),
                          ("subagente", "transcripts_subagente"),
                          ("con_error", "transcripts_con_error"))


def _clase_tokens(g):
    """Bloque sin las claves (anterior a D-086) o con valores no reconocidos → `desconocida`:
    NUNCA se presume medido aunque declare `fuente: medido`."""
    if not isinstance(g, dict):
        return "desconocida"
    proc, cob = g.get("tokens_procedencia"), g.get("tokens_cobertura")
    if proc == "transcript" and cob in ("completa", "parcial"):
        return "transcript_" + cob
    return "sin_medida" if proc == "sin_medida" else "desconocida"


def _clase_coste(g):
    if not isinstance(g, dict):
        return "desconocida"
    proc, cob = g.get("coste_procedencia"), g.get("coste_cobertura")
    if proc == "estimado_tarifa" and cob in ("completa", "incompleta"):
        return "estimado_completo" if cob == "completa" else "estimado_incompleto"
    return "sin_coste" if proc == "sin_coste" else "desconocida"


def _sumar_opcional(acc, v):
    """Suma que conserva el «sin dato»: None + None = None; nunca un 0 inventado."""
    if v is None:
        return acc
    return v if acc is None else acc + v


def _procedencia_vacia():
    return {"tokens": {k: {"artefactos": 0, "tokens": None} for k, _ in _CLASES_TOKENS},
            "coste": {k: ({"artefactos": 0, "eur": None, "sin_precio": []}
                          if k == "estimado_incompleto" else {"artefactos": 0, "eur": None})
                      for k, _ in _CLASES_COSTE},
            "transcripts": {k: None for k, _ in _CONTADORES_TRANSCRIPT},
            "tarifas_verificadas_el": []}


def _facturables(t):
    if not isinstance(t, dict):
        return None
    return (t.get("entrada") or 0) + (t.get("cache_creacion") or 0) + (t.get("salida") or 0)


def procedencia_generacion(gen):
    """Reparto por procedencia/cobertura de los bloques `generacion:` de UNA iniciativa.

    `artefactos` cuenta cada bloque (como `contar_fuentes`: cada bloque es una declaración);
    `tokens`/`eur` suman solo las ventanas que el total de la fila ya suma (sin duplicar una
    ventana compartida ni sumar una medición excluida), así que los tokens por clase cuadran con
    el total. Ausente = None (JSON `null`), nunca 0."""
    p = _procedencia_vacia()
    bloques = list(gen.values()) if isinstance(gen, dict) else ([gen] if gen else [])
    sin_precio, tarifas = set(), set()
    for g in bloques:
        p["tokens"][_clase_tokens(g)]["artefactos"] += 1
        clase = _clase_coste(g)
        p["coste"][clase]["artefactos"] += 1
        if not isinstance(g, dict):
            continue
        if clase == "estimado_incompleto" and isinstance(g.get("coste_sin_precio"), list):
            sin_precio.update(g["coste_sin_precio"])
        if g.get("tarifa_verificada_el"):
            tarifas.add(str(g["tarifa_verificada_el"]))
    if isinstance(gen, dict):
        selected, _ = _seleccionar_snapshots_generacion(gen)
        for g in _ventanas_a_sumar(selected):
            tok = p["tokens"][_clase_tokens(g)]
            tok["tokens"] = _sumar_opcional(tok["tokens"], _facturables(g.get("tokens_reales")))
            cos = p["coste"][_clase_coste(g)]
            cos["eur"] = _sumar_opcional(cos["eur"], g.get("eur"))
            for corto, clave in _CONTADORES_TRANSCRIPT:
                v = g.get(clave)
                if type(v) is int:
                    p["transcripts"][corto] = _sumar_opcional(p["transcripts"][corto], v)
    p["coste"]["estimado_incompleto"]["sin_precio"] = sorted(sin_precio)
    p["tarifas_verificadas_el"] = sorted(tarifas)
    return p


def procedencia_cartera(inits):
    """Total de cartera: suma las procedencias por iniciativa conservando los None."""
    tot = _procedencia_vacia()
    sin_precio, tarifas = set(), set()
    for r in inits:
        p = procedencia_generacion(r.get("generacion"))
        for eje, campo in (("tokens", "tokens"), ("coste", "eur")):
            for clase, v in p[eje].items():
                tot[eje][clase]["artefactos"] += v["artefactos"]
                tot[eje][clase][campo] = _sumar_opcional(tot[eje][clase][campo], v[campo])
        for corto, v in p["transcripts"].items():
            tot["transcripts"][corto] = _sumar_opcional(tot["transcripts"][corto], v)
        sin_precio.update(p["coste"]["estimado_incompleto"]["sin_precio"])
        tarifas.update(p["tarifas_verificadas_el"])
    tot["coste"]["estimado_incompleto"]["sin_precio"] = sorted(sin_precio)
    tot["tarifas_verificadas_el"] = sorted(tarifas)
    return tot


def _procedencia_celda(p):
    """Texto corto por iniciativa: cuántos artefactos aportan cada caso (solo los no vacíos)."""
    tok = [f"{p['tokens'][k]['artefactos']} {txt}" for k, txt in _CLASES_TOKENS
           if p["tokens"][k]["artefactos"]]
    eur = []
    for k, txt in _CLASES_COSTE:
        v = p["coste"][k]
        if v["artefactos"]:
            extra = (f" (sin precio: {', '.join(v['sin_precio'])})"
                     if k == "estimado_incompleto" and v["sin_precio"] else "")
            eur.append(f"{v['artefactos']} {txt}{extra}")
    if not tok and not eur:
        return "—"
    return f"tok: {' · '.join(tok) or '—'}; €: {' · '.join(eur) or '—'}"


def _n_art(n):
    return f"{n} artefacto" + ("" if n == 1 else "s")


def _procedencia_cartera_md(inits):
    tot = procedencia_cartera(inits)
    t, c = tot["tokens"], tot["coste"]
    if not sum(v["artefactos"] for v in t.values()):
        return []
    comp, parc = t["transcript_completa"], t["transcript_parcial"]
    med_tok = _sumar_opcional(comp["tokens"], parc["tokens"])
    med_tok_txt = f"{_miles(med_tok)} tok" if med_tok is not None else "—"
    desc = t["desconocida"]
    desc_tok = f" ({_miles(desc['tokens'])} tok, nunca contados como medidos)" \
        if desc["tokens"] is not None else ""

    def eur_txt(v):
        return f"{v['eur']:.2f} €" if v["eur"] is not None else "—"
    inc = c["estimado_incompleto"]
    inc_sp = f" (sin precio: {', '.join(inc['sin_precio'])})" if inc["sin_precio"] else ""
    return ["", f"> **Procedencia (cartera):** tokens medidos por transcript: {med_tok_txt} en "
                f"{_n_art(comp['artefactos'] + parc['artefactos'])} (cobertura completa: "
                f"{comp['artefactos']}, parcial: {parc['artefactos']}) · sin medida: "
                f"{_n_art(t['sin_medida']['artefactos'])} · procedencia desconocida: "
                f"{_n_art(desc['artefactos'])}{desc_tok}. Coste estimado por tarifa: completo "
                f"{eur_txt(c['estimado_completo'])} en {_n_art(c['estimado_completo']['artefactos'])}"
                f" · incompleto {eur_txt(inc)} en {_n_art(inc['artefactos'])}{inc_sp} · sin coste: "
                f"{_n_art(c['sin_coste']['artefactos'])} · desconocido: "
                f"{_n_art(c['desconocida']['artefactos'])}. `eur` = tokens × `precioTokens`, "
                f"nunca una factura; «sin medida» y «sin coste» no son 0."]


def _proceso_fila(r):
    """Fila de la tabla de coste de proceso para una iniciativa. None si no tiene datos."""
    gen = r.get("generacion")
    if not gen:
        return f"| {md_cell(r['titulo'])} | _sin datos_ | — | — | — | — |", None
    s = _proceso_gen_stats(gen)
    fuente = "medido" if s["fuentes"] == {"medido"} else "/".join(sorted(s["fuentes"]))
    eur_cell = f"{s['eur']:.2f} €" if s["eur_ok"] else "⚠️ verificar"
    # sin NINGÚN dato de tokens → '—', no un 0 inventado (regla C-04)
    compartida = " · ventana compartida" if not s["parcial"] and s["ventanas"] < len(gen) else ""
    tok_cell = (f"{_miles(s['toks'])} tok ({s['docs_con_tokens']}/{len(gen)} docs con medida, "
                f"{fuente}{compartida})"
                if s["docs_con_tokens"] else f"— (sin tokens; {len(gen)} docs, {fuente})")
    if s["parcial"]:
        tok_cell += " · datos parciales ⚠️"
    fila = (f"| {md_cell(r['titulo'])} | {tok_cell} "
            f"| {_xhym(s['horas']) if s['horas'] else '—'} | {eur_cell} | "
            f"{', '.join(sorted(gen))} | {md_cell(_procedencia_celda(procedencia_generacion(gen)))} |")
    return fila, s


def _totales_de_proceso(inits):
    rows, tot_tok, tot_h, tot_eur, con_datos = [], 0, 0.0, 0.0, 0
    eur_incompleto = False
    for r in inits:
        fila, s = _proceso_fila(r)
        rows.append(fila)
        if s is None:
            continue
        con_datos += 1
        tot_tok += s["toks"]
        tot_h += s["horas"]
        if s["eur_ok"]:
            tot_eur += s["eur"]
        else:
            eur_incompleto = True
    return rows, tot_tok, tot_h, tot_eur, con_datos, eur_incompleto


def _fuentes_de_proceso(inits):
    out = []
    f = contar_fuentes(inits)
    if f["total"]:
        resto = (f", {f['otros']} sin `fuente:` reconocible" if f["otros"] else "")
        out += ["", f"> **{f['estimados']} de {f['total']} bloques `generacion:` con "
                    f"`fuente: estimado`** ({f['medidos']} con `fuente: medido`{resto}). Un bloque "
                    f"`estimado` es una estimación a juicio con formato de medida: no calibra "
                    f"nada. Las filas de `CALIBRATION.md` marcadas `(estimado)` quedan fuera de "
                    f"la mediana que usa `usage-meter.py`."]
    return out


def render_proceso_md(inits):
    """Sección 'Coste de proceso': lo que costó PRODUCIR los artefactos del ciclo
    (spec/eval/plan/tasks), medido por usage-meter (bloque generacion:). Separado
    del coste de implementación. Sin bloque → 'sin datos' (nunca 0 inventado)."""
    out = ["## 🧾 Coste de proceso (generación de artefactos)", "",
           "> Lo que costó **producir** spec / evaluación / plan / tasks "
           "(tokens reales de `usage-meter`; horas = tokens ÷ ratio calibrado; "
           "fechas solo contexto). Separado del coste de implementación de arriba.", ""]
    rows, tot_tok, tot_h, tot_eur, con_datos, eur_incompleto = _totales_de_proceso(inits)
    avisos = sorted({warning for r in inits for warning in
                     _proceso_gen_stats(r.get("generacion") or {})["avisos"]})
    out += ["| Iniciativa | Tokens facturables | Horas-IA | Coste | Artefactos medidos | Procedencia |",
            "|---|---|---|---|---|---|"]
    out += rows
    if con_datos:
        if eur_incompleto and not tot_eur:
            tot_eur_cell = "⚠️ verificar"
        else:
            tot_eur_cell = f"{tot_eur:.2f} €" + (" (parcial ⚠️)" if eur_incompleto else "")
        parcial = "; parcial" if avisos else ""
        out.append(f"| **TOTAL ({con_datos} con datos{parcial})** | "
                   f"**{_miles(tot_tok) + ' tok' if tot_tok else '—'}** | "
                   f"**{_xhym(tot_h) if tot_h else '—'}** | **{tot_eur_cell}** | | |")
    else:
        out += ["", "_Ninguna iniciativa tiene aún bloque `generacion:` "
                "(se rellena con usage-meter a partir de la iniciativa coste-generacion)._"]

    # E7: cuántos de estos números son una MEDIDA y cuántos una estimación con formato de medida.
    # Va después de la tabla, no dentro: es un juicio sobre la tabla entera, no sobre una fila.
    out += _fuentes_de_proceso(inits)
    # D-086: tokens medidos vs sin medida vs procedencia desconocida, y coste completo vs incompleto.
    out += _procedencia_cartera_md(inits)
    if avisos:
        out += ["", "> ⚠️ Coste de proceso parcial: " + "; ".join(avisos) + "."]
    return "\n".join(out)


def _dashboard_parser():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="docs/roadmap")
    ap.add_argument("--md", help="ruta de salida del Markdown (para Confluence)")
    ap.add_argument("--metrics-md", dest="metrics_md",
                    help="ruta de salida del informe real vs estimado (Markdown)")
    ap.add_argument("--json", action="store_true", help="volcar JSON a stdout")
    ap.add_argument("--strict", action="store_true",
                    help="salir con código 1 si hay avisos (para CI)")
    return ap


def _dashboard_archivos(args, inits):
    if args.md:
        os.makedirs(os.path.dirname(os.path.abspath(args.md)), exist_ok=True)
        with open(args.md, "w", encoding="utf-8") as f:
            f.write(render_markdown(inits, args.root))
        print(f"[roadmap-dashboard] MD: {len(inits)} iniciativa(s) -> {args.md}")
    if args.metrics_md:
        os.makedirs(os.path.dirname(os.path.abspath(args.metrics_md)), exist_ok=True)
        with open(args.metrics_md, "w", encoding="utf-8") as f:
            f.write(render_metrics_md(inits, args.root))
        print(f"[roadmap-dashboard] MÉTRICAS: -> {args.metrics_md}")


def vista_json(inits):
    """Proyección pura de `--json`: añade a cada iniciativa su procedencia y sus contadores.

    No lee disco ni imprime: recibe las iniciativas de `scan()` y las devuelve (la misma lista,
    enriquecida en sitio). Clave ADITIVA por iniciativa (E7). El `--json` sigue siendo la LISTA de
    iniciativas que ya consumían `/roadmap-status --metrics` y `/pm-backlog`: añadir un envoltorio
    `{"proceso": …}` habría roto a todo consumidor existente, así que el agregado se deriva sumando
    `estimados` (y está escrito tal cual en la línea del informe de proceso, `--metrics-md`; `--md`
    es el DASHBOARD y esa línea no sale ahí).
    """
    for r in inits:
        f = contar_fuentes([r])
        r["estimados"], r["medidos"], r["generacion_total"] = (
            f["estimados"], f["medidos"], f["total"])
        r["generacion_otros"] = f["otros"]
        # D-086 (aditiva): reparto por procedencia/cobertura; ausente = null, nunca 0.
        r["procedencia"] = procedencia_generacion(r.get("generacion"))
    return inits


def main():
    ap = _dashboard_parser()
    args = ap.parse_args()

    if not os.path.isdir(args.root):
        print(f"[roadmap-dashboard] no existe {args.root}", file=sys.stderr)
        sys.exit(2)

    inits = scan(args.root)
    warns = warnings_for(inits)
    for w in warns:
        print(f"[roadmap-dashboard][aviso] {w}", file=sys.stderr)

    if args.json:
        print(json.dumps(vista_json(inits), ensure_ascii=False, indent=2))
    _dashboard_archivos(args, inits)
    if not any([args.md, args.metrics_md, args.json]):
        print(f"[roadmap-dashboard] {len(inits)} iniciativa(s) encontradas")

    if args.strict and warns:
        sys.exit(1)


if __name__ == "__main__":
    main()
