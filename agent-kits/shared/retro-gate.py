#!/usr/bin/env python3
"""
retro-gate.py — PUERTA determinista del cierre de una iniciativa: sin retro no hay cierre (memory-retrieval T-17; spec CA-23).

`/retro` era «un comando que alguien recuerda», y `docs/roadmap/CALIBRATION.md` llevaba semanas sin fila con
iniciativas cerradas detrás (medido en `analysis.md`: 15 días y 13 cerradas). Esta puerta la usa `/dev-cycle`
Fase 6 (paso 8 del ritual de cierre) con el mismo patrón que `qa-gate.py` y `ledger-lint.py`: una puerta con exit
code, no un aviso ignorable («un aviso que se puede ignorar se ignorará», `LES-012`). Comprueba dos hechos
mecánicos: (1) existe `docs/roadmap/<fecha>-<slug>/retro.md` con contenido — el formato REAL que escribe `/retro`
(título `# Retro — …` y secciones, sin frontmatter) o, si lo lleva, un frontmatter cerrado con `---` exacto y
cuerpo detrás (revisión F5-F6, gap B1: la primera versión exigía frontmatter y ninguna de las 7 retros del
repo lo tenía — la puerta nunca habría abierto); (2)
`docs/roadmap/CALIBRATION.md` tiene una fila cuya columna «Iniciativa» es el slug (con o sin fecha, con o sin
acentos graves). NO escribe la retro ni la fila —eso es `/retro`, con las causas que solo conoce quien las
vivió—: automatiza EXIGIRLA. Informa (ℹ️) si el ledger no está `completado`, sin cambiar el veredicto.

Vía rápida (plugin-audit-2 T-34): la retro es OPCIONAL si el frontmatter del ledger declara `flujo: rapido` (lo
escribe `/dev-cycle` al crear el `tasks.md` ligero; es la única señal: la prosa no cuenta). Sin retro, la puerta se
abre con aviso (⚠️ exenta) y `--sync` deja en la cabecera del ledger la línea `- **Retro**: exenta (vía rápida)`
en la misma escritura del cierre; esa marca es la que `roadmap-sync.py` lee para no contarla como retro pendiente.
El flujo completo (sin `flujo: rapido`) sigue exigiendo retro y fila.

Uso:
  retro-gate.py <docs/roadmap/<fecha>-<slug> | <fecha>-<slug> | slug> [--root DIR] [--json] [--sync]
`--sync` (plugin-audit-2 T-42; fix2, gap 2): con retro y fila, aplica el cierre COMPLETO con `roadmap-sync.py
--cerrar` (ledger `completado` aunque se olvidara el paso de la Fase 6, plan `completado`, spec `implementada` y
fila del índice): la retro solo existe tras qa verde, así que es evidencia suficiente. Si queda alguna tarea
abierta, el ledger no tiene campo `estado` o no se puede verificar (> 256 KiB o ilegible; fix3), la puerta NO se
abre, lo dice y no escribe nada; el cierre es todo o nada (si una escritura falla, restaura). Con la puerta cerrada
no escribe nada. Sin `--sync`, solo lee.
Exit: 0 puerta abierta · 1 cerrada (imprime qué falta y el comando exacto `/retro docs/roadmap/<carpeta>`; con `--sync`, también tareas abiertas, ledger sin `estado` o no verificable, o cierre no escrito) ·
2 error de uso (carpeta no encontrada o ambigua).
"""
import argparse
import importlib.util
import json
import os
import re
import sys

# Consola Windows (cp1252) o tuberías: reconfigurar ANTES de imprimir nada (GOT-005).
for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001 — sin reconfigure, ya leído o None (capsys, pythonw)

OK, KO, INFO, WARN = "✅", "❌", "ℹ️", "⚠️"
_FILA_RE = re.compile(r"^\|\s*(\d{4}-\d{2}-\d{2})\s*\|\s*([^|]+?)\s*\|")
_FECHA_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-")
_CIERRE_FM_RE = re.compile(r"^---\s*$", re.M)     # cierre EXACTO del frontmatter: `----` (regla horizontal) no vale
_FLUJO_RAPIDO_RE = re.compile(r"^flujo:[ \t]*rapido[ \t]*(?:#.*)?$", re.M)
MARCA_EXENTA = "- **Retro**: exenta (vía rápida)"
_MARCA_EXENTA_RE = re.compile(r"^- \*\*Retro\*\*: exenta \(vía rápida\)[ \t]*$", re.M)
_SECCION_RE = re.compile(r"^#{2,3} ", re.M)      # primera sección (`## `) o tarea (`### T-XX`) tras el frontmatter


def slug_de(nombre_carpeta):
    return _FECHA_RE.sub("", nombre_carpeta)


def resolver_carpeta(root, arg):
    """`docs/roadmap/<fecha>-<slug>` (relativa a root o absoluta), `<fecha>-<slug>` o `slug` → carpeta absoluta.
    None si no existe O si no cuelga de un `docs/roadmap/` (una carpeta suelta con `tasks.md` juzgaría el
    CALIBRATION.md de otro proyecto — gap B4); "ambigua" si un slug sin fecha casa con varias carpetas."""
    roadmap = os.path.join(root, "docs", "roadmap")
    candidatos = [arg, os.path.join(root, arg), os.path.join(roadmap, arg)]
    for c in candidatos:
        if os.path.isdir(c) and raiz_de(c) is not None:
            return os.path.abspath(c)
    if os.path.isdir(roadmap):
        iguales = [d for d in sorted(os.listdir(roadmap))
                   if os.path.isdir(os.path.join(roadmap, d)) and slug_de(d) == arg]
        if len(iguales) == 1:
            return os.path.join(roadmap, iguales[0])
        if len(iguales) > 1:
            return "ambigua"
    return None


def raiz_de(carpeta):
    """Raíz del proyecto a partir de `<raíz>/docs/roadmap/<carpeta>` (None si la carpeta no cuelga de ahí): la puerta
    juzga el CALIBRATION.md del proyecto de la iniciativa, no el del cwd."""
    c = os.path.abspath(carpeta)
    roadmap, docs = os.path.dirname(c), os.path.dirname(os.path.dirname(c))
    if os.path.basename(roadmap) == "roadmap" and os.path.basename(docs) == "docs":
        return os.path.dirname(docs)
    return None


def retro_ok(carpeta):
    """(bool, motivo) — retro.md existe y tiene contenido: el formato real de `/retro` (título `# …` + cuerpo) o
    un frontmatter cerrado con `---` exacto seguido de cuerpo. Un fichero vacío, solo título o con frontmatter
    sin cerrar NO cuenta."""
    p = os.path.join(carpeta, "retro.md")
    if not os.path.isfile(p):
        return False, "retro.md no existe"
    try:
        text = open(p, encoding="utf-8-sig", errors="replace").read()
    except OSError as e:
        return False, f"retro.md ilegible ({e.__class__.__name__})"
    if not text.strip():
        return False, "retro.md está vacío"
    if text.startswith("---"):
        m = _CIERRE_FM_RE.search(text, 3)
        if not m:
            return False, "retro.md con frontmatter sin cerrar (`---` … `---`)"
        cuerpo = text[m.end():].strip()
        if not cuerpo:
            return False, "retro.md sin cuerpo tras el frontmatter"
        return True, "retro.md con frontmatter y cuerpo"
    lineas = text.split("\n")
    primera = next((l for l in lineas if l.strip()), "")
    if not primera.lstrip().startswith("#"):
        return False, "retro.md sin título (`# …`) ni frontmatter: no parece una retro de /retro"
    cuerpo = "\n".join(l for l in lineas if l.strip() and not l.lstrip().startswith("#")).strip()
    if not cuerpo:
        return False, "retro.md solo tiene títulos, sin cuerpo (est vs real, causas, aprendizajes)"
    return True, "retro.md con título y cuerpo"


def fila_calibracion(root, carpeta):
    """(bool, motivo) — CALIBRATION.md tiene una fila cuya Iniciativa es el slug o la carpeta completa."""
    cal = os.path.join(root, "docs", "roadmap", "CALIBRATION.md")
    if not os.path.isfile(cal):
        return False, "docs/roadmap/CALIBRATION.md no existe"
    nombre = os.path.basename(os.path.normpath(carpeta))
    slug = slug_de(nombre)
    peers = None
    try:
        for ln in open(cal, encoding="utf-8-sig", errors="replace"):
            m = _FILA_RE.match(ln)
            if not m:
                continue
            identity = m.group(2).strip().strip("`").strip()
            if identity == nombre:
                return True, f"fila del {m.group(1)} para `{nombre}` en CALIBRATION.md"
            # Only a relevant legacy row needs an ambiguity scan, at most once.
            if identity != slug or m.group(1) < nombre[:10]:
                continue
            if peers is None:
                peers = [entry for entry in os.listdir(os.path.dirname(carpeta))
                         if slug_de(entry) == slug and os.path.isdir(os.path.join(os.path.dirname(carpeta), entry))]
            if len(peers) == 1:
                return True, f"fila del {m.group(1)} para `{nombre}` en CALIBRATION.md"
    except OSError as e:
        return False, f"CALIBRATION.md ilegible ({e.__class__.__name__})"
    return False, f"sin fila para `{slug_de(nombre)}` en docs/roadmap/CALIBRATION.md"


def estado_ledger(carpeta):
    p = os.path.join(carpeta, "tasks.md")
    try:
        text = open(p, encoding="utf-8-sig", errors="replace").read()
    except OSError:
        return None
    m = re.search(r"^estado:\s*([a-z\-]+)", text, re.M)
    return m.group(1) if m else None


def _lf(text):
    return text.lstrip("﻿").replace("\r\n", "\n")


def frontmatter(text):
    """El frontmatter del ledger (entre el `---` inicial y su cierre exacto), o "" si no lo tiene."""
    text = _lf(text)
    if not text.startswith("---\n"):
        return ""
    m = _CIERRE_FM_RE.search(text, 4)
    return text[4:m.start()] if m else ""


def es_via_rapida(text):
    """T-34: ¿el ledger declara la vía rápida? SOLO `flujo: rapido` en su frontmatter (determinista)."""
    return bool(_FLUJO_RAPIDO_RE.search(frontmatter(text)))


def exenta_registrada(text):
    """T-34: ledger de vía rápida con la marca `- **Retro**: exenta (vía rápida)` ya escrita (la lee roadmap-sync)."""
    return es_via_rapida(text) and bool(_MARCA_EXENTA_RE.search(_lf(text)))


def con_exencion(text):
    """T-34: el texto (LF) con la marca en la cabecera del ledger: antes del primer `## ` o `### ` tras el frontmatter
    (nunca como campo de una tarea); sin ninguno, al final. Idempotente."""
    if _MARCA_EXENTA_RE.search(text):
        return text
    inicio = 0
    if text.startswith("---\n"):
        m = _CIERRE_FM_RE.search(text, 4)
        inicio = m.end() if m else 0
    h = _SECCION_RE.search(text, inicio)
    if h:
        return text[:h.start()] + MARCA_EXENTA + "\n\n" + text[h.start():]
    return text.rstrip("\n") + "\n\n" + MARCA_EXENTA + "\n"


def _leer_ledger(carpeta):
    try:
        return open(os.path.join(carpeta, "tasks.md"), encoding="utf-8-sig", errors="replace").read()
    except OSError:
        return ""


def veredicto(root, carpeta):
    nombre = os.path.basename(os.path.normpath(carpeta))
    slug = slug_de(nombre)
    r_ok, r_motivo = retro_ok(carpeta)
    f_ok, f_motivo = fila_calibracion(root, carpeta)
    faltan = ([] if r_ok else ["retro.md"]) + ([] if f_ok else ["fila en CALIBRATION.md"])
    estado = estado_ledger(carpeta)
    lineas = [(OK if r_ok else KO, r_motivo), (OK if f_ok else KO, f_motivo)]
    exenta = bool(faltan) and es_via_rapida(_leer_ledger(carpeta))
    if exenta:
        lineas = [(OK if ok else WARN, texto) for ok, (_, texto) in zip((r_ok, f_ok), lineas)]
        lineas.append((WARN, f"vía rápida (`flujo: rapido` en el frontmatter del ledger): retro exenta (vía rápida), "
                             f"opcional — ofrécela con `/retro docs/roadmap/{nombre}` si el cambio superó la "
                             f"estimación; `--sync` deja `{MARCA_EXENTA}` en el ledger"))
    if estado and estado != "completado":
        lineas.append((INFO, f"el ledger está `{estado}`, no `completado`: la retro es de iniciativas cerradas (no cambia el veredicto)"))
    return {"abierta": not faltan or exenta, "exenta": exenta, "carpeta": f"docs/roadmap/{nombre}", "slug": slug,
            "retro": r_ok, "fila": f_ok, "faltan": faltan, "ledger_estado": estado,
            "comando": f"/retro docs/roadmap/{nombre}", "lineas": lineas}


_BLOQUEAN = {"open_tasks": "tareas abiertas en el ledger (ciérralas o cancélalas; el cierre exige todas cerradas)",
             "sin_estado": "tasks.md sin campo `estado` (añádelo: el cierre no tiene dónde escribirse)",
             "too_large": "ledger > 256 KiB: archívalo con ledger-archive.py --fases-cerradas --apply antes de cerrar (no se puede verificar "
                          "que todas las tareas estén cerradas)",
             "unreadable_ledger": "tasks.md ilegible (enlace, no regular o E/S): no se puede verificar que todas las "
                                  "tareas estén cerradas"}


def _motivo_sync(e):
    """fix3 (gaps 3 y 5): por qué el cierre no se aplicó; la puerta no se abre."""
    if e.status in _BLOQUEAN:
        return _BLOQUEAN[e.status]
    if e.status == "partial":
        return (f"cierre a medias: escritos {', '.join(e.extra.get('escritos', []))}; no escritos "
                f"{', '.join(e.extra.get('no_escritos', []))} — revísalos y repite --sync")
    return f"el cierre no se pudo escribir ({e.status}); nada queda a medias: repite --sync"


def sincronizar(carpeta, exenta=False):
    """T-42: el cierre (ledger, plan, spec, índice) lo aplica roadmap-sync.py `--cerrar`, no el orquestador. fix2
    (gap 2): tareas abiertas o ledger sin `estado` → `{"bloquea": motivo}` y nada escrito. fix3: también un ledger
    que no se puede verificar (> 256 KiB o ilegible) y un cierre que no se pudo escribir entero (todo o nada; exit 3
    `partial` con la lista). Sin ledger sincroniza sin cerrar. Si roadmap-sync no carga, degrada con aviso."""
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        spec = importlib.util.spec_from_file_location("retro_gate_roadmap_sync", os.path.join(here, "roadmap-sync.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        try:
            informe = mod.sincronizar(carpeta, cerrar=True, exenta=exenta)
        except mod.SyncError as e:
            if e.status != "not_found":
                return {"cambios": [], "bloquea": _motivo_sync(e), "lineas": []}
            informe = mod.sincronizar(carpeta)
    except Exception as e:  # noqa: BLE001 — la puerta ya está decidida; la sincronización solo degrada
        return {"cambios": [], "lineas": [f"roadmap-sync no disponible ({getattr(e, 'status', e.__class__.__name__)}): "
                                          "ejecútalo a mano sobre esta carpeta"]}
    lineas = [f"sincronizado {c['tipo']}: {c['artefacto']} {c['de']} → {c['a']}" for c in informe["cambios"]]
    lineas += [f"roadmap-sync: no escrito {p}" for p in informe["pendientes"]]
    return {"cambios": informe["cambios"], "lineas": lineas or ["roadmap-sync: sin cambios (ya al día)"]}


def render(v):
    out = [f"retro-gate: {v['carpeta']} (slug `{v['slug']}`)"]
    out += [f"{icono} {texto}" for icono, texto in v["lineas"]]
    if v.get("bloquea"):
        out.append(f"{KO} Puerta CERRADA — retro y fila están, pero queda pendiente: {v['bloquea']}. La iniciativa NO se declara "
                   "cerrada hasta entonces; vuelve a pasar la puerta con --sync.")
    elif v["abierta"] and v.get("exenta"):
        out.append(f"{OK} Puerta ABIERTA (vía rápida, retro exenta): la iniciativa puede declararse cerrada.")
    elif v["abierta"]:
        out.append(f"{OK} Puerta ABIERTA: la iniciativa puede declararse cerrada.")
    else:
        out.append(f"{KO} Puerta CERRADA — falta: {', '.join(v['faltan'])}. Ejecuta `{v['comando']}` (escribe retro.md y la "
                   "fila de CALIBRATION.md con las causas reales) y vuelve a pasar la puerta. La iniciativa NO se declara "
                   "cerrada hasta entonces.")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[1].strip())
    ap.add_argument("carpeta", nargs="?", help="docs/roadmap/<fecha>-<slug>, <fecha>-<slug> o slug")
    ap.add_argument("--root", default=None, help="raíz del proyecto (default: la de la carpeta, o CLAUDE_PROJECT_DIR, o cwd)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--sync", action="store_true", help="puerta abierta → cierra con roadmap-sync.py")
    a = ap.parse_args(argv)
    if not a.carpeta:
        ap.print_usage(sys.stderr)
        print("retro-gate: falta la carpeta de la iniciativa", file=sys.stderr)
        return 2
    root = os.path.abspath(a.root or os.environ.get("CLAUDE_PROJECT_DIR") or ".")
    carpeta = resolver_carpeta(root, a.carpeta)
    if carpeta not in (None, "ambigua"):
        root = raiz_de(carpeta) or root                 # la raíz manda desde la carpeta resuelta
    if carpeta is None:
        print(f"retro-gate: no encuentro la iniciativa `{a.carpeta}` bajo {os.path.join(root, 'docs', 'roadmap')} "
              "(una carpeta con tasks.md fuera de docs/roadmap/ no vale: la puerta juzga el CALIBRATION.md de SU proyecto)",
              file=sys.stderr)
        return 2
    if carpeta == "ambigua":
        print(f"retro-gate: `{a.carpeta}` casa con varias carpetas de docs/roadmap/: pasa la carpeta con su fecha", file=sys.stderr)
        return 2
    v = veredicto(root, carpeta)
    if a.sync and v["abierta"]:
        v["sync"] = sincronizar(carpeta, exenta=v["exenta"])
        v["lineas"] += [(INFO, linea) for linea in v["sync"].pop("lineas")]
        if v["sync"].get("bloquea"):
            v["abierta"], v["bloquea"] = False, v["sync"]["bloquea"]
            v["faltan"] = v["faltan"] + ["tareas cerradas"]
    if a.json:
        print(json.dumps({k: val for k, val in v.items() if k != "lineas"}, ensure_ascii=False, indent=2))
    else:
        print(render(v))
    return 0 if v["abierta"] else 1


if __name__ == "__main__":
    sys.exit(main())
