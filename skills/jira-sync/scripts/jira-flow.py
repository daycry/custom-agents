#!/usr/bin/env python3
"""jira-flow.py — ciclo de eventos DETERMINISTA de jira-sync (firmado por agente).

(Iniciativa roles-and-jira-flow T-02: «que cuando Jira esté configurado se vaya cambiando de
estado, el implementer añada comentarios de lo que hizo, el reviewer añada comentarios de la
revisión, y si está bien pase a Done, o que el implementer sea notificado». Fix de comportamiento:
antes, el issue pasaba a Done en cuanto la TAREA del ledger llegaba a `completado` — es decir,
justo tras implementar, ANTES de la revisión de dos lentes y de `qa` (orden real de
`commands/dev-cycle.md` Fase 3: 1) implementer, 2) revisión, 3) qa). Aquí se separa la
IMPUTACIÓN de horas (incondicional, al completar cada evento) de la transición a Done (solo con
el evento `aprobado`, que el orquestador dispara cuando revisión Y qa han dado su visto bueno).)

Qué hace (y qué NO hace)
  Dado un evento del ciclo, LEE el ledger (`tasks.md`) y genera el PLAN de operaciones Jira
  — transición · etiqueta · comentario (ya redactado, firmado) · comando de `worklog.py` — que el
  agente/orquestador ejecuta luego vía el conector Atlassian (Rovo MCP). Este script NUNCA llama
  al conector: no hay red aquí, solo lectura del ledger + relleno de plantillas fijas. El MODELO
  no redacta el comentario: los textos vienen de `assets/comment-<evento>.md` con huecos que este
  script rellena SOLO con lo que el ledger ya dice (Descripción/Archivos/Verificación/horas, o la
  fila del intento de revisión) — nunca inventa prosa ni cifras.

  Firma OBLIGATORIA en cada comentario (para saber qué agente comentó cada cosa):
    > 🤖 **[custom-agents · <agente>]** · <rol> · <fecha>
  Etiqueta Jira por actor (para filtrar en Jira): `ca-implementer` · `ca-reviewer` · `ca-qa` ·
  `ca-orquestador` (el cierre del evento `aprobado`).

Eventos (7; el actor que los dispara es fijo — `--actor` debe casar o exit 2):
  arrancar      (implementer)  transición → en curso (lógico `en-curso`).       Sin comentario.
  implementado  (implementer)  comentario (qué se hizo) + worklog `implementacion`. Sin transición
                (regla dura: YA NO pasa a Done aquí — antes lo hacía, era el bug).
  revision      (reviewer)     comentario «sin gaps» + worklog `revision --attempt N`. Sin transición.
  gaps          (reviewer)     transición → en curso (lógico `reabrir`: un intento con gaps REABRE
                el issue) + comentario con la tabla de gaps + worklog `revision --attempt N`. El
                aviso al implementer va por el LADO DEL LEDGER (para que el subagente de la
                corrección lo vea): lo hace `agent-kits/shared/task-brief.py` (inyección de gaps
                pendientes), no este script.
  aprobado      (orquestador)  transición → Done (lógico `done`) + comentario de cierre firmado por
                el orquestador (`ca-orquestador`). NO lo dispara `qa` ni ningún otro agente, y NO se
                emite a ciegas: exige EVIDENCIA en el ledger (última sección de revisión sin gaps
                pendientes para esas tareas) Y `--qa-verde` (el orquestador solo pasa ese flag tras
                leer el exit 0 de `agent-kits/qa/qa-gate.py`). Sin evidencia → exit 2 con la razón y
                `ops: []`.
  qa-verde      (qa)           comentario con el veredicto + evidencias. Sin transición, sin worklog
                (el tiempo de qa no se imputa aparte; el informe local ya lo documenta).
  qa-rojo       (qa)           comentario con el veredicto + evidencias. Sin transición, sin worklog.

Por qué 7 eventos y 6 plantillas: `arrancar` es transición pura (no hay nada nuevo que contar); los
otros 6 llevan comentario+plantilla propia. `revision`/`gaps` son las dos salidas posibles de UN
intento de revisión — el propio script decide cuál aplica mirando si hay filas de gaps para esa
tarea en la sección del intento (exit 2 si el evento pedido no casa con lo que dice el ledger: pide
`--event gaps` con un intento sin gaps, o al revés).

Tres guardarraíles deterministas más (T-fix1), porque un plan que se publica dos veces o con Jira
apagado hace daño real en el Jira del equipo:
  · **Opt-in de verdad.** Lee `.claude/jira.json` (`--root`, o cwd hacia arriba: misma resolución
    que `worklog.py`). Si `enabled` no es exactamente `true` → `ops: []`, `jira: "desactivado"`,
    exit 0 y sin ruido: el ciclo es idéntico, simplemente no publica.
  · **Idempotencia con recibo.** Cada plan con `ops` se anota en `jira-state.json` bajo
    `flow["<issue>|<evento>|<tareas>|<intento>"] = {"fecha": …, "estado": "pendiente"}` y el
    comentario lleva la clave al pie. `confirmar --clave … [--comentario-id ID]`, tras ejecutar las
    ops sin error, la pasa a `publicado`. Repetir un evento publicado → `ops: []` +
    `yaRealizado: true` + exit 0 (no un segundo comentario en Jira); repetir uno pendiente → las
    ops otra vez con `reintento: true` y el aviso de buscar la referencia en el issue antes de
    publicar. Las entradas antiguas sin `estado` cuentan como publicadas. `--force` repite a
    propósito: sobre un pendiente conserva el aviso de buscar la referencia y sobre uno publicado
    avisa de que será un segundo comentario. Estado corrupto o de solo lectura → aviso y sigue, nunca bloquea.
  · **`--intento` obligatorio en `revision`/`gaps`.** Antes caía a 1 en silencio: publicaba los gaps
    del intento 1 con el pie «intento 2 de 3». Ahora falta → exit 2, y se usa SIEMPRE la sección de
    ESE intento.
Las validaciones de USO (actor que no casa, `--intento` ausente, tarea inexistente, evidencia de
`aprobado`) se comprueban con Jira encendido o apagado: son errores de la llamada, no publicaciones.

Uso:
  jira-flow.py plan --ledger <tasks.md> --event <evento>
                     --actor <implementer|reviewer|qa|orquestador>
                     --task T-01[,T-02,...] [--batch] [--intento N] [--issue KEY] [--state PATH]
                     [--root DIR] [--force] [--qa-verde] [--resumen TEXTO] [--evidencia RUTA]
                     [--fecha YYYY-MM-DD] [--json]
  jira-flow.py confirmar --ledger <tasks.md> --clave <claveIdempotencia> [--comentario-id ID]
                     [--state PATH] [--root DIR] [--json]
  Salida por defecto: resumen legible. --json: el plan completo (ops[], avisos[]) para ejecutar.
Exit: 0 plan generado (aunque falte el issueKey — degrada con aviso, nunca bloquea; también con
      Jira apagado o evento ya realizado: `ops: []`) ·
      2 error de uso (ledger inválido, tarea inexistente, actor no casa con el evento, `--intento`
      ausente en `revision`/`gaps`, evento de revisión que no casa con lo que dice el ledger para
      esa tarea/intento, `aprobado` sin evidencia de revisión limpia + `--qa-verde`).

Reutiliza `agent-kits/shared/ledger-lint.py` (`parse_ledger`, `_parse_horas`) como fuente única
del parseo del ledger — el mismo patrón que ya usa `scope-check.py`. Solo stdlib.
"""
import argparse
import datetime
import importlib.util
import json
import os
import re
import sys

# Consola Windows (cp1252) o tuberías: reconfigurar ANTES de leer o imprimir nada (GOT-005).
for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001 — sin reconfigure, ya leído o None (capsys, pythonw)

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(HERE)
ASSETS = os.path.join(SKILL_DIR, "assets")
REPO_ROOT_DESDE_SKILL = os.path.dirname(os.path.dirname(SKILL_DIR))  # skills/jira-sync/scripts → …/skills → raíz

EVENTOS = ("arrancar", "implementado", "revision", "gaps", "aprobado", "qa-verde", "qa-rojo")
# Quién dispara cada evento (fuente única: la tabla «Ciclo Jira de la Fase 3» de
# `commands/dev-cycle.md`). `aprobado` es del ORQUESTADOR, no de `qa`: es la única puerta que mira
# DOS veredictos a la vez (revisión sin gaps + qa verde) y ningún agente ve los dos (T-fix1).
ACTOR_DE_EVENTO = {
    "arrancar": "implementer", "implementado": "implementer",
    "revision": "reviewer", "gaps": "reviewer",
    "aprobado": "orquestador", "qa-verde": "qa", "qa-rojo": "qa",
}
ROL = {"implementer": "implementador", "reviewer": "revisor", "qa": "verificación (qa)",
       "orquestador": "orquestación del ciclo (/dev-cycle)"}
PLANTILLA_DE_EVENTO = {  # evento -> fichero de assets/ (None = evento de transición pura, sin comentario)
    "arrancar": None,
    "implementado": "comment-implementado.md",
    "revision": "comment-revision-aprobada.md",
    "gaps": "comment-revision-gaps.md",
    "aprobado": "comment-aprobado.md",
    "qa-verde": "comment-qa-verde.md",
    "qa-rojo": "comment-qa-rojo.md",
}
EVENTOS_CON_INTENTO = ("revision", "gaps", "qa-verde", "qa-rojo")
# En `revision`/`gaps` el intento NO puede caer a 1 en silencio: el número elige la SECCIÓN del
# ledger que se publica y el pie «intento N+1 de 3» del comentario. Sin él → exit 2 (T-fix1).
EVENTOS_INTENTO_OBLIGATORIO = ("revision", "gaps")
# El criterio de «fila de gap pendiente» y la función `gap_pendiente`/`filas_pendientes_de_tarea`
# viven ahora en el bloque replicado `secciones_revision` (más abajo, jira-review-comments
# T-03-fix3 gap #20) — antes eran privados de este fichero (`_GAP_PENDIENTE_RE`/`_gap_pendiente`).


_LEDGER_LINT = []


def _cargar_ledger_lint():
    """Carga memoizada (fix1, D2: una sola vez por proceso, no una por tarea).
`agent-kits/shared/ledger-lint.py` por ruta (mismo patrón que `scope-check.py`). Ya viaja con
    el paquete portable: `references/create-and-writeback.md` lo cita (`fragmentos_shared`, T-01
    de esta iniciativa/`export-skills.py`)."""
    if _LEDGER_LINT:
        return _LEDGER_LINT[0]
    path = os.path.join(REPO_ROOT_DESDE_SKILL, "agent-kits", "shared", "ledger-lint.py")
    if not os.path.isfile(path):
        return None
    spec = importlib.util.spec_from_file_location("ledger_lint_jf", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    _LEDGER_LINT.append(mod)
    return mod


# ------------------------------------------------------------------ ledger: bloque de UNA tarea

_TASK_BLOCK_RE = r"\n(?=###\s+T-\d+\b)"


def _bloque_de_tarea(texto, tid, ledger_lint=None):
    """Texto de `### T-XX … ` hasta la siguiente `### T-YY`, `### Fase` o `## `, o None si no existe.
    Con `ledger-lint.py` disponible usa su troceo único (bloques de código fuera, H-26); sin él, el
    troceo local sobre el texto sin vallas."""
    return _troceo(texto, ledger_lint or _cargar_ledger_lint())[0].get(tid)


_TROCEO_MEMO = {}


def _troceo(texto, ledger_lint):
    """(bloques por tarea, tareas parseadas por id) de UN ledger, calculados una vez por invocación
    (fix1, D2: en `--batch` se troceaba y parseaba el ledger una vez por tarea)."""
    clave = (id(ledger_lint), texto)
    if clave not in _TROCEO_MEMO:
        if ledger_lint is not None and hasattr(ledger_lint, "bloques_de_tarea"):
            bloques = ledger_lint.bloques_de_tarea(texto)
            tareas = {t["id"]: t for t in ledger_lint.parse_ledger(texto)["tareas"]}
        else:
            bloques, tareas = _bloques_de_tarea_local(texto), {}
        _TROCEO_MEMO.clear()
        _TROCEO_MEMO[clave] = (bloques, tareas)
    return _TROCEO_MEMO[clave]


_TROCEO_TAREA_RE = re.compile(r"^###\s+(T-\d+)\b")
_TROCEO_FIN_RE = re.compile(r"^(##\s|###\s+Fase\b)")


def _bloques_de_tarea_local(text):
    """Troceo de `bloques_de_tarea` (ledger-lint) sin el kit compartido (fix1, B6)."""
    # --8<-- bloques_de_tarea (cuerpo) — REPLICADO LITERAL en agent-kits/shared/ledger-lint.py,
    # agent-kits/qa/coverage-check.py y skills/jira-sync/scripts/jira-flow.py (respaldos sin el kit;
    # declarado en agent-kits/shared/copias.json, revisión fase 2 intento 1, B6).
    out, actual, lineas = {}, None, []
    for ln in sin_vallas(text.lstrip("\ufeff")).splitlines():
        m = _TROCEO_TAREA_RE.match(ln)
        if m or _TROCEO_FIN_RE.match(ln):
            if actual is not None and actual not in out:
                out[actual] = "\n".join(lineas)
            actual, lineas = (m.group(1), [ln]) if m else (None, [])
            continue
        if actual is not None:
            lineas.append(ln)
    if actual is not None and actual not in out:
        out[actual] = "\n".join(lineas)
    return out
    # --8<-- fin bloques_de_tarea (cuerpo)


def _campo(bloque, nombre):
    """Valor de `- **Nombre**: valor` (tolera un paréntesis entre el `**` y los dos puntos, como
    en `- **Verificación** (ejecutada 2026-…: salida …): python3 -m pytest … → …`)."""
    # `[ \t]*` y no `\s*`: un campo vacío no se traga la línea siguiente (H-26)
    m = re.search(rf"^-[ \t]*\*\*{re.escape(nombre)}\*\*(?:[ \t]*\([^\n]*?\))?[ \t]*:[ \t]*(\S[^\n]*)$", bloque, re.M)
    return m.group(1).strip() if m else None


def _acortar(texto, n=160):
    texto = (texto or "").strip()
    return texto if len(texto) <= n else texto[:n].rstrip() + "…"


def _primera_frase(s):
    """Corta en el primer punto seguido de espacio+mayúscula (evita «p. ej.», versiones, horas)."""
    s = re.sub(r"\s+", " ", (s or "")).strip()
    m = re.search(r"\.(?=\s+[A-ZÁÉÍÓÚÑ¿«`])", s)
    return (s[: m.start()] if m else s).rstrip(" .") + ("." if s else "")


def _archivos_clave(campo_archivos, maximo=5):
    out = []
    for tok in re.findall(r"`([^`]+)`", campo_archivos or ""):
        tok = re.sub(r"\s*\([^)]*\)", "", tok).strip()
        if tok and tok not in out:
            out.append(tok)
        if len(out) >= maximo:
            break
    return out


def detalle_tarea(texto, tid, ledger_lint):
    """dict con lo que hace falta para el comentario `implementado` de UNA tarea, TODO leído del
    ledger (nunca inventado). None si la tarea no existe en el ledger."""
    bloque = _bloque_de_tarea(texto, tid, ledger_lint)
    if bloque is None:
        return None
    titulo_m = re.match(r"###\s+T-\d+\s*(?:[—–:-]\s*)?(.*)", bloque.strip().splitlines()[0])
    titulo = re.sub(r"\*\*(.+?)\*\*", r"\1", (titulo_m.group(1) if titulo_m else "")).strip()
    desc = _primera_frase(_campo(bloque, "Descripción") or "")
    archivos = _archivos_clave(_campo(bloque, "Archivos") or "")
    verif = _acortar(_campo(bloque, "Verificación"))
    if ledger_lint is not None:
        # La Verificación en sub-lista llega ENTERA (todos sus ítems), como la lee el parser (H-26).
        tarea = _troceo(texto, ledger_lint)[1].get(tid)
        if tarea and tarea.get("verificacion"):
            verif = _acortar(tarea["verificacion"], 400)
    ia_est, ia_real = (None, None)
    hum_est, hum_real = (None, None)
    sup_est, sup_real = (None, None)
    if ledger_lint:
        ia_campo = _campo(bloque, "Tiempo IA (ejec.)")
        if ia_campo:
            ia_est, ia_real = ledger_lint._parse_horas(ia_campo)
        hum_campo = _campo(bloque, "Tiempo humano")
        if hum_campo:
            hum_est, hum_real = ledger_lint._parse_horas(hum_campo)
        sup_campo = _campo(bloque, "Supervisión")
        if sup_campo:
            sup_est, sup_real = ledger_lint._parse_horas(sup_campo)
    return {
        "id": tid, "titulo": titulo or tid, "descripcion": desc,
        "archivos": archivos, "verificacion": verif or "—",
        "ia_est": ia_est, "ia_real": ia_real,
        "hum_est": hum_est, "hum_real": hum_real,
        "sup_est": sup_est, "sup_real": sup_real,
    }


# ------------------------------------------------------------------ ledger: sección de revisión

# Copia LITERAL de `REVISION_HDR_PATTERN` de `agent-kits/shared/ledger-lint.py`, solo para cuando
# el kit no viaja con el paquete portable. `test_jira_flow.py` compara las dos cadenas: si divergen,
# el test falla. Antes esta regex EXIGÍA `:` tras el número y la de `task-brief.py` no, así que una
# cabecera sin `:` daba brief CON gaps y este script exit 2 sobre el MISMO ledger (T-fix1).
# DECLARADA en `agent-kits/shared/copias.json` (bloque `revision_hdr_pattern`, ADR-016): el registro
# es la lista única de copias del repo y `scripts/lint_plugin.py` da error si aparece una `_*_FALLBACK`
# sin fila.
_REVISION_HDR_FALLBACK = \
    r"^##\s+Revisi[oó]n de dos lentes\s*[\u2014\u2013-]\s*intento\s+(\d+)\s*(?::\s*(.*))?$"


def _revision_hdr_re(ledger_lint=None):
    """Regex canónica de `## Revisión de dos lentes — intento N` (de `ledger-lint.py`), o la copia
    literal de arriba si el kit no está: UN solo criterio para el brief y para Jira."""
    pat = getattr(ledger_lint, "REVISION_HDR_PATTERN", None) if ledger_lint is not None else None
    return re.compile(pat or _REVISION_HDR_FALLBACK, re.M)


_REVISION_HDR_RE = _revision_hdr_re(_cargar_ledger_lint())


VALLA_PATTERN = r"^[^\S\n]*(?:`{3,}|~{3,})"

_VALLA_RE = re.compile(VALLA_PATTERN)


def sin_vallas(text):
    """`text` con las líneas DENTRO de una valla de código vaciadas (mismo número de líneas)."""
    # --8<-- sin_vallas (cuerpo) — REPLICADO LITERAL en agent-kits/shared/ledger-lint.py y en
    # skills/changelog-sync/scripts/changelog-sync.py (dos copias independientes: la skill viaja sin
    # este kit). DECLARADO en agent-kits/shared/copias.json (ADR-016), que lista la ÚNICA diferencia
    # tolerada (el nombre de la regex de valla); tests/test_copias_declaradas.py compara el resto
    # byte a byte — antes solo había un test CONDUCTUAL y una divergencia sin efecto pasaba.
    out, cerco = [], None
    for ln in text.split("\n"):
        m = _VALLA_RE.match(ln)
        if cerco is None:
            if m:
                cerco = m.group(0).strip()[0] * len(m.group(0).strip())
                out.append("")
                continue
        else:
            out.append("")
            if m and m.group(0).strip()[0] == cerco[0] and len(m.group(0).strip()) >= len(cerco):
                cerco = None
            continue
        out.append(ln)
    # --8<-- fin sin_vallas (cuerpo)
    return "\n".join(out)


# --8<-- secciones_revision (parser de secciones + seleccion) -- REPLICADO LITERAL en
# agent-kits/shared/ledger-lint.py (canonico) y como respaldo local en
# skills/jira-sync/scripts/jira-flow.py (sin este kit, ADR-016, jira-review-comments
# T-03-fix1; task-brief.py la importa, plugin-audit-2 T-26). Declarado en agent-kits/shared/copias.json.
# ---------------------------------------------------------------------------------------------
# Parser UNICO de SECCIONES de revision + seleccion entre varias del mismo intento
# [jira-review-comments T-03-fix1, gaps #1/#2/#5]. Antes `jira-flow.py` y `task-brief.py` tenian
# CADA UNO su propio criterio de "que seccion es esta": `jira-flow` cortaba el cuerpo de una
# seccion en la siguiente cabecera de REVISION (no en el siguiente `## ` cualquiera), asi que el
# parrafo de contexto se tragaba fases enteras (bloques `### T-XX` de la fase siguiente) y una
# "mencion" casaba con celdas `Correccion`/`Evidencia` que citan otras tareas de contexto; ademas
# elegia la PRIMERA candidata que mencionaba la tarea, no la mas reciente. `task-brief.py` ni
# siquiera filtraba por fase: usaba el intento MAXIMO GLOBAL del ledger. Fuente unica: parsea
# TODAS las secciones de una vez (`secciones_revision`), calcula la mencion con el mismo criterio
# (`menciones`: solo cabecera+resumen y columna `Tarea`, nunca `Correccion`/`Evidencia`) y elige
# con el mismo criterio (`seleccionar_seccion`, `ultimo_intento_para`). `jira-flow.py` y
# `task-brief.py` importan este modulo; `jira-flow.py`, si el kit no viaja con el paquete, replica
# estas funciones LITERALMENTE como respaldo local - DECLARADO en `agent-kits/shared/copias.json`
# (bloque `secciones_revision`, ADR-016): hay test que compara las cadenas.
_HDR_CUALQUIERA_RE = re.compile(r"^##[ \t]+.*$", re.M)
_OPEN_REVIEW = "Pendiente de revisión; sin veredicto."
_PLUGIN_VERDICT = re.compile(r"^\*\*Veredicto del plugin\*\*: (limpio|gaps)(?: \((T-\d+(?:, T-\d+)*)\))?$", re.M)
_CELDA_ID = r"T-[0-9]+(?:-fix[1-9][0-9]*)?"
_CELDA_ID_MD = rf"(?:`{_CELDA_ID}`|{_CELDA_ID})"
_CELDA_RANGO = r"(?:[ \t]*(?:\.\.|–|-)[ \t]*|[ \t]+(?i:a)[ \t]+)"
_CELDA_TRAMO = rf"({_CELDA_ID_MD})(?:{_CELDA_RANGO}({_CELDA_ID_MD}))?"
_CELDA_CONTEXTO = rf"\([ \t]*(?i:origen|mensaje de|ver|cf\.)[ \t]+{_CELDA_ID_MD}[ \t]*\)"
_CELDA_ITEM_RE = re.compile(rf"{_CELDA_TRAMO}(?:[ \t]*{_CELDA_CONTEXTO})*")
_CELDA_SEPARADOR_RE = re.compile(r"(?:[ \t]*[,;+&/→–][ \t]*|[ \t]+(?i:y)[ \t]+)")
_CELDA_SECCION_RE = re.compile(r"todas|Fase[ \t]+[0-9]+", re.I)
_RANGO_CABECERA_RE = re.compile(rf"(?<![\w`]){_CELDA_ID_MD}(?:{_CELDA_RANGO}{_CELDA_ID_MD})+(?![\w`])")
_MAX_TAREAS_POR_RANGO = 500
_FASE_REVISION_RE = re.compile(r"\bFase[ \t]+([0-9]+)\b", re.I)
_FASE_LEDGER_RE = re.compile(r"^##[ \t]+Fase[ \t]+([0-9]+)\b", re.I)
_TAREA_LEDGER_RE = re.compile(r"^###[ \t]+(T-[0-9]+)\b")
from bisect import bisect_right as _bisect_right
from bisect import bisect_left as _bisect_left


def split_fila_md(ln):
    """Divide una fila de tabla Markdown por `|`, ignorando los `|` dentro de un tramo
    `` `codigo` `` (una celda de gap puede citar una regex con alternancia `a|b|c`; un split
    ingenuo la trocearia). No es un parser Markdown completo: basta para code spans de una linea.
    Trocea por `` ` `` y por `|` en vez de recorrer cada caracter (H-36, T-16): los tramos pares
    quedan fuera de codigo; una comilla sin pareja deja el resto dentro, como antes."""
    fila = ln.strip().strip("|")
    if "`" not in fila:
        return [c.strip() for c in fila.split("|")]
    celdas, actual = [], []
    for n, tramo in enumerate(fila.split("`")):
        if n:
            actual.append("`")
        if n % 2:
            actual.append(tramo)
            continue
        partes = tramo.split("|")
        actual.append(partes[0])
        for parte in partes[1:]:
            celdas.append("".join(actual).strip())
            actual = [parte]
    celdas.append("".join(actual).strip())
    return celdas


def _a_offset_original(texto, limpio):
    """Traduce un desplazamiento de `limpio = sin_vallas(texto)` al MISMO punto de `texto`.
    `sin_vallas` conserva el numero de lineas pero vacia las de dentro de una valla: un
    desplazamiento de `limpio` usado para cortar `texto` caeria antes de la cabecera tantos
    caracteres como tuvieran las vallas anteriores (plugin-audit-2 T-40). Las lineas FUERA de
    valla son identicas en los dos textos, asi que linea + columna se conservan."""
    if limpio == texto:
        return lambda p: p
    saltos = [p.start() for p in re.finditer("\n", limpio)]
    lineas = [0] + [p.end() for p in re.finditer("\n", texto)]

    def traducir(p):
        if p >= len(limpio):
            return len(texto)
        k = _bisect_left(saltos, p)            # saltos de linea antes de `p` = su linea
        return lineas[k] + p - (saltos[k - 1] + 1 if k else 0)
    return traducir


def secciones_revision(texto):
    """Lista de TODAS las secciones `## Revision de dos lentes - intento N` del ledger, en orden
    de aparicion: [{"intento", "cabecera", "resumen", "filas", "inicio", "fin"}, ...]. `fin` es el
    siguiente encabezado `## ` de CUALQUIER tipo (o fin de fichero) - no el siguiente `##
    Revision`, que dejaba fases enteras dentro del cuerpo de una seccion (gap #1). Respeta
    `sin_vallas()`: una cabecera citada dentro de una valla de codigo no cuenta como seccion.
    `inicio`/`fin` son desplazamientos en `texto` (el ORIGINAL): se pueden usar para cortarlo."""
    limpio = sin_vallas(texto)
    cabeceras = [m.start() for m in _HDR_CUALQUIERA_RE.finditer(limpio)]
    out = []
    catalogo = None
    for m in _REVISION_HDR_RE.finditer(limpio):
        if catalogo is None:
            original = _a_offset_original(texto, limpio)
            fases, catalogo = _catalogo_de_tareas(limpio)
            todas = frozenset(catalogo)
            con_registros = REGISTRO_VALLA in texto
            por_numero = {}
            for tarea in catalogo:
                por_numero.setdefault(_numero_tarea(tarea), set()).add(tarea)
        intento = int(m.group(1))
        resumen = (m.group(2) or "").strip()
        cabecera = m.group(0).strip()
        ids_cabecera, desconocidos, alias = _resolver_ids(_ids_con_rangos(cabecera, por_numero), por_numero)
        k = _bisect_right(cabeceras, m.start())   # H-36: siguiente cabecera por bisección
        fin = cabeceras[k] if k < len(cabeceras) else len(limpio)
        cuerpo = limpio[m.end():fin]
        parrafo = []
        lineas = cuerpo.splitlines()
        for ln in lineas:
            s = ln.strip()
            if s.startswith("|"):
                break
            if s:
                parrafo.append(s)
        if parrafo:
            resumen = (resumen + " " + " ".join(parrafo)).strip()
        filas = []
        globales = []
        celdas_tarea = {}
        partidas = False
        linea_cuerpo = limpio.count("\n", 0, m.end()) + 1
        for linea, ln in enumerate(lineas, linea_cuerpo):
            s = ln.strip()
            if not s.startswith("|") or set(s.replace("|", "").strip()) <= {"-", " "}:
                continue
            celdas = split_fila_md(s)
            if len(celdas) < 6 and not s.endswith("|") and re.match(r"^\|[ \t]*[0-9]+[ \t]*\|", s):
                partidas = True
            if len(celdas) < 6 or celdas[0] in ("#", "") or not re.match(r"^\d+$", celdas[0]):
                continue
            fila = {"num": celdas[0], "grado": celdas[1], "gap": celdas[2],
                    "tarea": celdas[3], "correccion": celdas[4], "evidencia": celdas[5]}
            celda = fila["tarea"]
            if celda not in celdas_tarea:
                ids = ids_de_celda_tarea(celda)
                citados = _ids_con_rangos(celda, por_numero) if ids is None else ids
                celdas_tarea[celda] = (ids is None, not ids, *_resolver_ids(citados, por_numero))
            ambigua, global_, fila["ids_tarea"], desconocidos_fila, alias_fila = celdas_tarea[celda]
            if global_:
                globales.append(fila)
                if ambigua:
                    fila["linea_tarea_no_reconocida"] = linea
            if alias_fila:
                fila["alias_ambiguos"] = (linea, alias_fila)
            if desconocidos_fila:
                fila["tareas_desconocidas"] = (linea, desconocidos_fila)
            filas.append(fila)
        fase = _FASE_REVISION_RE.search(cabecera)
        section = {"intento": intento, "cabecera": cabecera, "resumen": resumen,
                   "filas": filas, "inicio": original(m.start()), "fin": original(fin),
                   "ids_cabecera": ids_cabecera,
                   "alcance_implicito": frozenset(fases[fase[1]]) if fase and fase[1] in fases else todas}
        if partidas:
            section["filas_partidas"] = True
        if con_registros:
            _leer_registro(section, texto, original(m.end()), catalogo)
        if "registro" not in section and _recuento_incompleto(cabecera, filas):
            section["recuento_incompleto"] = True
        if alias:
            section["alias_ambiguos"] = (linea_cuerpo, alias)
        if desconocidos:
            section["tareas_desconocidas"] = (linea_cuerpo, desconocidos)
        if globales:
            fase = _FASE_REVISION_RE.search(cabecera)
            alcance = set(ids_cabecera or (fases.get(fase[1], catalogo) if fase else catalogo))
            for fila in filas:
                if "linea_tarea_no_reconocida" not in fila:
                    alcance.update(fila["ids_tarea"])
            alcance = frozenset(alcance)
            for fila in globales:
                fila["ids_tarea"] = alcance | fila["ids_tarea"] if fila["ids_tarea"] else alcance
        verdict = _PLUGIN_VERDICT.search(cuerpo)
        if verdict:
            section["veredicto"] = verdict[1]
            section["gaps_plugin"] = _resolver_ids(ids_de_tarea(verdict[2] or ""), por_numero)[0]
        if _OPEN_REVIEW in cuerpo.splitlines():
            section["abierta"] = True
        elif re.search(r"\b0\s+Critical\b.*\b0\s+Important\b|\bsin gaps\b", resumen, re.I):
            section["veredicto_historico"] = True
        out.append(section)
    return out


def ids_de_tarea(texto):
    """IDs de tarea citados en texto libre (p. ej., la cabecera de una revisión)."""
    return set(re.findall(r"\bT-[0-9]+\b", texto))


def ids_de_celda_tarea(texto):
    """IDs de una celda completa, vacío para toda la sección, None si no se reconoce."""
    texto = texto.strip()
    if _CELDA_SECCION_RE.fullmatch(texto):
        return set()
    ids = set()
    pos = 0
    while (item := _CELDA_ITEM_RE.match(texto, pos)):
        primero, ultimo = (token.strip("`").split("-fix", 1)[0] if token else None
                           for token in item.groups())
        if ultimo is None:
            ids.add(primero)
        else:
            ancho = min(len(primero) - 2, 6)
            # Acota el tamaño del rango y de los IDs intermedios antes de expandir.
            a, b = _numero_tarea(primero), _numero_tarea(ultimo)
            if max(len(a), len(b)) > 6:
                return None
            inicio, fin = int(a), int(b)
            if not 0 <= fin - inicio < _MAX_TAREAS_POR_RANGO:
                return None
            ids.update((primero, ultimo))
            ids.update(f"T-{n:0{ancho}d}" for n in range(inicio + 1, fin))
        if item.end() == len(texto):
            return ids
        separador = _CELDA_SEPARADOR_RE.match(texto, item.end())
        if not separador or (ultimo is not None and separador[0].strip() == "–"):
            break
        pos = separador.end()
    return None


def _catalogo_de_tareas(texto):
    """Tareas por fase y tareas del ledger para revisiones sin IDs en la cabecera."""
    fases, todas, fase = {}, set(), None
    for linea in texto.splitlines():
        if linea.startswith("## "):
            marca = _FASE_LEDGER_RE.match(linea)
            fase = marca[1] if marca else None
        elif (tarea := _TAREA_LEDGER_RE.match(linea)):
            todas.add(tarea[1])
            if fase:
                fases.setdefault(fase, set()).add(tarea[1])
    return fases, todas


def _numero_tarea(tarea):
    return tarea[2:].lstrip("0") or "0"


def _orden_numero(numero):
    return len(numero), numero


def _ids_con_rangos(texto, por_numero):
    """Conserva cada tramo, incluso solapado o inverso, de una mención libre."""
    ids = ids_de_tarea(texto)
    for rango in _RANGO_CABECERA_RE.finditer(texto):
        extremos = re.findall(r"T-[0-9]+", rango[0])
        for primero, ultimo in zip(extremos, extremos[1:]):
            a, b = sorted((_numero_tarea(primero), _numero_tarea(ultimo)), key=_orden_numero)
            if len(b) <= 6 and int(b) - int(a) < _MAX_TAREAS_POR_RANGO:
                ancho = min(len(primero) - 2, 6)
                ids.update(f"T-{n:0{ancho}d}" for n in range(int(a) + 1, int(b)))
            else:
                # Sin materializar el rango: solo pueden bloquearse tareas reales.
                for numero, candidatas in por_numero.items():
                    if _orden_numero(a) <= _orden_numero(numero) <= _orden_numero(b):
                        ids.update(candidatas)
    return ids


def _resolver_ids(ids, por_numero):
    resueltos, desconocidos, ambiguos = set(), [], []
    for tarea in ids:
        candidatas = por_numero.get(_numero_tarea(tarea), ())
        if candidatas:
            resueltos.update(candidatas)
            if len(candidatas) > 1:
                ambiguos.append(f"{tarea} ({', '.join(sorted(candidatas))})")
        else:
            resueltos.add(tarea)
            desconocidos.append(tarea)
    return frozenset(resueltos), tuple(sorted(desconocidos)), tuple(sorted(ambiguos))


def tareas_de_fila(fila, por_defecto=()):
    """Devuelve el alcance calculado al leer la sección."""
    return fila["ids_tarea"] or frozenset(por_defecto)


def menciones(seccion):
    """IDs `T-NN` que una seccion MENCIONA, para elegir entre varias del mismo intento: SOLO la
    LINEA de cabecera (`seccion["cabecera"]`, una sola linea: nunca el parrafo de contexto que le
    sigue, que `secciones_revision` pega a `resumen` solo para renderizar el comentario) y la
    columna `Tarea` de sus filas - NUNCA `Correccion`/`Evidencia`, que citan tests y otras tareas
    de contexto y dan falsos positivos en un ledger real con fases que se referencian entre si
    (gap #1: una fila de la Fase 1 cita "T-04" en su celda `Correccion`; el parrafo de contexto de
    otra fase tambien puede citar "T-04" sin ser SU tarea)."""
    ids = set(seccion["ids_cabecera"])
    for f in seccion["filas"]:
        ids.update(tareas_de_fila(f))
    registro = seccion.get("registro")
    if registro is not None:
        ids.update(registro["alcance"])
        for hallazgo in registro["hallazgos"]:
            ids.update(hallazgo["tareas"])
    return ids


def seleccionar_seccion(secciones, intento, tareas):
    """(seccion, aviso) - entre las secciones de `secciones` con ese `intento`, prioriza en TRES
    niveles (jira-review-comments T-03-fix2, gap #14, con el ledger REAL de knowledge-services
    como caso de aceptacion: `T-04 --intento 2` tiene DOS candidatas con filas de T-04 - la Fase 2,
    su seccion PROPIA -cabecera "Fase 2 (T-04, T-05, T-06)"-, con 13 filas; y la Fase 3, que solo
    la cita en dos filas `T-02/T-04` como gap CRUZADO descubierto durante la revision de OTRA
    fase-):
      1) seccion PROPIA: alguna de `tareas` esta en la CABECERA -> entre esas, la ULTIMA (si mas
         de una fase, insolito, declarase la misma tarea en su cabecera). Gana SIEMPRE sobre una
         seccion ajena que solo la cite en una fila, tenga o no gaps propios (si no tiene filas es
         el caso legitimo "sin gaps para T-XX": una fase que cerro limpia esa tarea).
      2) sin seccion propia: seccion AJENA con FILAS que citan alguna de `tareas` (celda combinada
         `T-02/T-04` u otra) -> la ULTIMA de esas, sin aviso (gaps cruzados reales: FX2 de la ronda
         fix2, una fila `T-02/T-04` Critical sin secccion propia para ninguna de las dos).
      3) ninguna la menciona de ningun modo -> la ULTIMA de ese intento, con aviso.
    Sin candidatas para ese `intento` -> (None, None). Sin `tareas`, o con UNA SOLA candidata para
    ese intento (ledger de una sola fase: no hay ambiguedad que resolver) -> esa candidata, sin
    aviso."""
    candidatas = [s for s in secciones if s["intento"] == intento]
    if not candidatas:
        return None, None
    if not tareas or len(candidatas) == 1:
        return candidatas[-1], None
    tareas_set = set(tareas)
    propias = [s for s in candidatas if s["ids_cabecera"] & tareas_set]
    if propias:
        return propias[-1], None
    ajenas = [s for s in candidatas
              if any(tareas_de_fila(f) & tareas_set for f in s["filas"])]
    if ajenas:
        return ajenas[-1], None
    aviso = (f"el intento {intento} tiene {len(candidatas)} secciones «## Revisión de dos "
             f"lentes — intento {intento}» (probablemente una por fase) y ninguna menciona "
             f"{', '.join(tareas)} en la cabecera o en la columna Tarea: se usa la última "
             f"(más reciente) — revisa si es la sección correcta")
    return candidatas[-1], aviso


def _menciones_efectivas(secciones):
    """`menciones()` de cada seccion, EN ORDEN, con herencia para las rondas de cierre ANONIMAS
    (`## Revision de dos lentes - intento N: sin gaps`, sin ningun T-NN en la cabecera NI filas):
    heredan las menciones de la seccion INMEDIATAMENTE anterior, porque un "sin gaps" de cierre no
    tiene por que repetir el nombre de la tarea que ya cerro limpia (ledger de una sola fase:
    intento 1 cita T-01 en sus filas, intento 2 "sin gaps" no cita nada y aun asi es SU cierre).
    Una seccion que si declara tareas en la cabecera (aunque sean DE OTRA fase, p.ej. "Fase 2
    (T-04)") NO es anonima y NUNCA hereda - es la fase de otra tarea, no un cierre generico (gap
    #16 de jira-review-comments fix2: numeracion CONTINUA entre fases, Fase 1 intento 1 (T-01) /
    Fase 2 intento 2 (T-04), sin repetir numero; el intento 2 de Fase 2 no puede "servir" de cierre
    para T-01). Tampoco hereda si hay una FRONTERA estructural con la seccion anterior - otro
    encabezado `## ` (una `## Fase N`, un `### T-XX` nuevo...) entre el `fin` de la seccion previa
    y el `inicio` de esta (`secciones_revision` ya calcula `fin` como el siguiente `## ` de
    CUALQUIER tipo): sin esa frontera, "sin gaps" tras "sin gaps" en cabeceras igual de anonimas
    (p.ej. "Fase 2 - sin gaps" dos veces, sin ningun T-NN en ninguna) haria que la Fase 2 heredara
    las menciones de la Fase 1 anterior solo por venir despues en el fichero."""
    out = []
    previa = set()
    fin_previa = None
    for s in secciones:
        m = menciones(s)
        anonima = not s["ids_cabecera"] and not s["filas"]
        sin_frontera = fin_previa is not None and fin_previa == s["inicio"]
        eff = previa if (not m and anonima and sin_frontera) else m
        out.append(eff)
        previa = eff
        fin_previa = s["fin"]
    return out


def ultimo_intento_para(secciones, tareas):
    """Intento MAS ALTO relevante para `tareas`, restringido a las secciones cuyas menciones
    EFECTIVAS (`_menciones_efectivas()`: `menciones()` con herencia solo para cierres anonimos, ver
    arriba) casan con `tareas` - SIN el atajo anterior de usar el maximo GLOBAL cuando los numeros
    de intento no se repiten (gap #16 de jira-review-comments fix2: con numeracion CONTINUA entre
    fases, el atajo cogia la ultima fase aunque no mencionara la tarea pedida y dejaba inalcanzable
    el aviso de "ninguna seccion menciona"). El maximo GLOBAL podia venir de otra fase sin que la
    tarea pedida tenga nada que ver (gap #2: `aprobado` concedia Done con un Critical pendiente de
    OTRA fase). `None` si ninguna seccion menciona esas tareas, ni directa ni por herencia (sin
    evidencia: rechazo, no adivinar)."""
    if not secciones:
        return None
    tareas_set = set(tareas)
    efectivas = _menciones_efectivas(secciones)
    candidatas = [s["intento"] for s, eff in zip(secciones, efectivas) if eff & tareas_set]
    if not candidatas:
        return None
    return max(candidatas)


# jira-review-comments T-03-fix3, gap #20 — criterio de "gap pendiente" de una fila (misma lista
# que ya usaba `evidencia_aprobado`: sin corrección registrada, o placeholder de que sigue
# abierta; `descartado (rebatido)` cierra la fila aunque no haya código). Antes vivía SOLO en
# `jira-flow.py` (privado, `_gap_pendiente`); ahora es canónico aquí porque `filas_pendientes_de_
# tarea` (abajo) lo necesita y la usan los dos llamadores por igual.
GAP_PENDIENTE_RE = re.compile(r"^(?:|-+|—|–|n/?a|todo|pendiente\b.*|sin corregir\b.*|\?+)$", re.I)
GAP_REBATIDO_RE = re.compile(r"rebatid|descartad", re.I)


def gap_pendiente(fila):
    """True si la fila de gap NO tiene corrección registrada (celda vacía o placeholder) y no está
    `descartado (rebatido)`: una tarea con gaps así NO puede pasar a Done."""
    correccion = re.sub(r"[`*_]", "", (fila.get("correccion") or "")).strip()
    evidencia = (fila.get("evidencia") or "").strip()
    if GAP_REBATIDO_RE.search(correccion) or GAP_REBATIDO_RE.search(evidencia):
        return False
    return bool(GAP_PENDIENTE_RE.match(correccion))


def filas_pendientes_de_tarea(secciones, tarea):
    """(intento, [filas]) — evidencia para DECIDIR sobre `tarea` (evento `aprobado`; gaps
    pendientes del brief de `task-brief.py`; jira-review-comments T-03-fix3, gap #20).

    Dos usos, dos reglas (arbitraje fix3, sustituye a (2) del fix2 para DECIDIR — PUBLICAR un
    comentario de un intento concreto sigue siendo `seleccionar_seccion()`/`seccion_revision()`,
    cabecera-primero, sin cambios):
      - **Publicar un intento** (`revision`/`gaps`): UNA sección por intento, la dueña de la fase
        (`seleccionar_seccion`).
      - **Decidir sobre una tarea** (esta función): UNIÓN de TODAS las filas de TODAS las secciones
        de revisión que MENCIONAN `tarea` EFECTIVAMENTE (`_menciones_efectivas()`: `menciones()` —
        cabecera o columna `Tarea` — con herencia solo para cierres anónimos, igual que
        `ultimo_intento_para`), en
        CUALQUIER intento y CUALQUIER fase — no solo la sección "dueña". Antes `evidencia_aprobado`
        miraba UNA sola sección por intento (cabecera-primero, vía `seccion_revision`): con la
        sección propia de la fase limpia («Fase 2 (T-04, T-05) — sin gaps») y un Critical cruzado
        `T-04/T-07` descubierto en la revisión de OTRA fase del MISMO intento, la regla
        cabecera-primero elegía la limpia y `aprobado T-04` concedía Done sin ver el Critical.

    Devuelve `(intento_reportado, filas)`: `intento_reportado` es el intento MÁS ALTO entre las
    secciones que MENCIONAN `tarea`; `filas` son SOLO las PENDIENTES (`gap_pendiente()`) de esas
    secciones, cada una anotada con `seccion` (su cabecera) e `intento` de origen, para que el
    llamador cite fichero+sección al rechazar. `(None, [])` si NINGUNA sección menciona `tarea` —
    sin evidencia, no se adivina."""
    if not secciones:
        return None, []
    efectivas = _menciones_efectivas(secciones)
    citantes = [s for s, eff in zip(secciones, efectivas) if tarea in eff]
    if not citantes:
        return None, []
    intento = max(s["intento"] for s in citantes)
    pendientes = []
    for s in citantes:
        for f in s["filas"]:
            if tarea in tareas_de_fila(f) and gap_pendiente(f):
                pendientes.append(dict(f, seccion=s["cabecera"], intento=s["intento"]))
    return intento, pendientes


# T-44 (plugin-audit-2): veredicto final de las tareas cuyas secciones de revision se archivaron
# con su fase cerrada (`ledger-archive.py --fases-cerradas`). Su linea de `## Historial archivado`
# termina en `· veredicto final: T-NN aprobado (intento N), ...`: sin esta lectura, una tarea
# cerrada sin ninguna seccion viva quedaba «sin evidencia» para `jira-flow aprobado` y su
# numeracion de intentos volvia a 1 en `ledger-write review`. T-44-fix1: solo cuenta un puntero
# con el formato EXACTO que escribe el archivo y cuyo SHA-256 figura en el `execution-history.md`
# de la misma carpeta (`leer_historial`); sin acceso al historico, ningun puntero cuenta.
_HISTORIAL_ARCHIVADO_RE = re.compile(r"^##[ \t]+Historial archivado[ \t]*$")
_PUNTERO_VEREDICTO_RE = re.compile(
    r"^- [0-9]{4}-[0-9]{2}-[0-9]{2} · «.+» → "
    r"\[execution-history\.md\]\(execution-history\.md\) · SHA-256 `([0-9a-f]{64})` · "
    r"veredicto final: (T-[0-9]+ (?:aprobado|cancelado) \(intento [0-9]+\)"
    r"(?:, T-[0-9]+ (?:aprobado|cancelado) \(intento [0-9]+\))*)$")
_VEREDICTO_TAREA_RE = re.compile(r"^(T-[0-9]+) (aprobado|cancelado) \(intento ([0-9]+)\)$")
_HISTORIAL_MAX = 128 * 1024 * 1024


def leer_historial(ruta_ledger):
    """Texto de `execution-history.md` junto a `ruta_ledger`, o None si no existe, es un enlace,
    pasa de 128 MiB o no se puede leer como UTF-8 (sin historico, ningun puntero cuenta)."""
    ruta = os.path.join(os.path.dirname(os.path.abspath(ruta_ledger)), "execution-history.md")
    try:
        if os.path.islink(ruta) or not os.path.isfile(ruta) or os.path.getsize(ruta) > _HISTORIAL_MAX:
            return None
        with open(ruta, "rb") as fh:
            return fh.read(_HISTORIAL_MAX + 1).decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def veredictos_archivados(texto, historial):
    """{tarea: {"veredicto", "intento"}} de los punteros de `## Historial archivado` (fuera de
    vallas) con el formato exacto del archivo y cuyo SHA-256 aparece como `SHA-256 del bloque`
    en `historial` (texto de `execution-history.md`; None → {}). Una tarea repetida conserva su
    intento mas alto."""
    out = {}
    if not historial:
        return out
    dentro = False
    for ln in sin_vallas(texto).splitlines():
        if ln.startswith("## "):
            dentro = bool(_HISTORIAL_ARCHIVADO_RE.match(ln))
            continue
        marca = _PUNTERO_VEREDICTO_RE.match(ln) if dentro else None
        if not marca or f"SHA-256 del bloque: `{marca[1]}`." not in historial:
            continue
        for item in marca[2].split(", "):
            v = _VEREDICTO_TAREA_RE.match(item)
            if v and (v[1] not in out or int(v[3]) > out[v[1]]["intento"]):
                out[v[1]] = {"veredicto": v[2], "intento": int(v[3])}
    return out


# T-14 (auditoria-astra): REGISTRO ESTRUCTURADO de revision y LECTOR UNICO de la decision por
# tarea. Una seccion de revision puede llevar UNA valla ```revision-registro con JSON (lo escribe
# `ledger-write.py record`); la tabla y los totales se generan de el, asi que la decision sale del
# JSON y nunca de la prosa de la cabecera. Sin registro se lee la prosa como antes, pero una traza
# incompleta (recuento mayor que las filas, fila partida, grado no reconocido, seccion sin veredicto
# legible, revision abierta, gaps o fix sin revision posterior) deja la tarea `indeterminada`: no
# cambia su estado, impide aprobaciones nuevas y la despeja una revision posterior completa que la
# cite o un puntero archivado verificable con un intento mayor.
# fix1 (revision intento 1): el registro solo cuenta en el NIVEL SUPERIOR de la seccion (un ejemplo
# citado dentro de otra valla ``` o ~~~ no es el registro), su `alcance` tiene que ser el de la
# cabecera de su seccion, y conserva la `seleccion` de `review-lens-select` (C/D marcadas, motivo y
# rango del diff): una lente marcada no puede declararse `no-aplica`. Contrato v1 AMPLIADO, no v2:
# ningun ledger tenia aun un registro escrito con la forma anterior (la rama no tenia PR ni tag).
REGISTRO_VALLA = "```revision-registro"
REGISTRO_VERSION = 1
LENTES = ("A", "B", "C", "D")
LENTE_VALORES = ("sin-hallazgos", "hallazgos", "no-aplica", "no-ejecutada", "fallida")
GRADOS = ("Critical", "Important", "Minor")
ESTADOS_HALLAZGO = ("pendiente", "rebatido", "corregido", "deuda")
RESULTADOS = ("limpia", "con-hallazgos", "indeterminada")
_REGISTRO_MAX = 64 * 1024
_REGISTRO_TEXTO_MAX = 2000
_CLAVES_REGISTRO = frozenset(("registro", "version", "id", "intento", "alcance", "lentes",
                              "hallazgos", "resultado", "seleccion"))
_CLAVES_SELECCION = frozenset(("rango", "C", "D"))
_LENTES_SELECCIONABLES = ("C", "D")
_RANGO_DIFF_RE = re.compile(r"[0-9A-Za-z][\w./~^@{}-]{0,99}\.\.[0-9A-Za-z][\w./~^@{}-]{0,99}")
_CLAVES_HALLAZGO = frozenset(("id", "grado", "reclasificado_desde", "origen", "tareas", "estado",
                              "gap", "correccion", "evidencia"))
_ID_TAREA_RE = re.compile(r"T-[0-9]+")
_GRADO_CELDA_RE = re.compile(r"(critical|important|minor)(?:[ \t]*\((.*)\))?")
_GRADO_CAMBIO_RE = re.compile(r"(?:~~[ \t]*(critical|important|minor)[ \t]*~~[ \t]*|"
                              r"(critical|important|minor)[ \t]*(?:→|->)[ \t]*)"
                              r"(critical|important|minor)(?:[ \t]*\((.*)\))?")
_GRADO_PISTA_RE = re.compile(r"reclasificad|reclassified|\bantes\b|\bera\b|\bdesde\b|\bfrom\b|\bwas\b")
_GRADO_HACIA_RE = re.compile(r"(?:reclasificad[oa]s?|reclassified)[ \t]+(?:a|to|as|como)[ \t]+"
                             r"(critical|important|minor)\b")
_PALABRAS_NUMERO = {"un": 1, "uno": 1, "una": 1, "one": 1, "a": 1, "an": 1, "dos": 2, "two": 2, "tres": 3, "three": 3,
                    "cuatro": 4, "four": 4, "cinco": 5, "five": 5, "seis": 6, "six": 6, "siete": 7,
                    "seven": 7, "ocho": 8, "eight": 8, "nueve": 9, "nine": 9, "diez": 10, "ten": 10,
                    "once": 11, "eleven": 11, "doce": 12, "twelve": 12,
                    "cero": 0, "zero": 0, "ninguno": 0, "ninguna": 0, "ningún": 0, "ningun": 0,
                    "none": 0, "no": 0}
# `a`/`an` solo son el articulo de un recuento al inicio de una clausula («— an Important»); detras
# de otra palabra son la preposicion castellana («de Minor a Important») y no cuentan.
_ARTICULO_UNO = frozenset(("a", "an"))
_PALABRAS_INCIERTAS = frozenset(("varios", "varias", "algunos", "algunas", "muchos", "muchas",
                                 "several", "some", "many", "multiple", "multiples", "múltiples"))
# Un numero escrito que no esta en `_PALABRAS_NUMERO` (trece, veinte, thirteen, hundred, dozen…)
# no se puede contrastar con las filas: falla cerrado como un cuantificador.
_NUMERO_NO_RECONOCIDO_RE = re.compile(
    r"(?:trece|catorce|quince|dieci\w*|veint\w*|treint\w*|cuarent\w*|cincuent\w*|sesent\w*|"
    r"setent\w*|ochent\w*|novent\w*|cien\w*|ciento\w*|doscient\w*|mil|miles|docenas?|"
    r"\w+teen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundreds?|thousands?|dozens?)")
_GRADO_RECUENTO = r"(?:Critical|Important|Cr[ií]tic[oa])(?:e?s)?"
_RECUENTO_RE = re.compile(r"(?<![\w#.-])([0-9]+|[^\W\d_]+)[ \t]+" + _GRADO_RECUENTO + r"\b"
                          r"|\b" + _GRADO_RECUENTO + r"[ \t]*:[ \t]*([^\s,;.·)]+)", re.I)
_FIX_SIN_VERIFICAR_RE = re.compile(r"\bcorregid[oa]s?\b.*\bfix\d+\b", re.I)


def grado_de_celda(celda):
    """(grado efectivo, grado anterior) de una celda `Grado`, en minusculas; (None, None) si no se
    reconoce. Una reclasificacion vale si se escribe `X → Y`, `~~X~~ Y`, `Y (reclasificado desde
    X)` o `X (reclasificado a Y)` / `X (reclassified to Y)`: cuenta Y. Un parentesis que nombra otro
    grado sin decir que es una reclasificacion, o que nombra mas de uno, es ambiguo y no se
    reconoce (falla cerrado)."""
    c = re.sub(r"[*_`]", "", celda).strip().casefold()
    cambio = _GRADO_CAMBIO_RE.fullmatch(c)
    if cambio:
        return cambio[3], cambio[1] or cambio[2]
    simple = _GRADO_CELDA_RE.fullmatch(c)
    if not simple:
        return None, None
    nombrados = set(re.findall(r"critical|important|minor", simple[2] or ""))
    otros = nombrados - {simple[1]}
    if not otros:
        return simple[1], None
    hacia = _GRADO_HACIA_RE.search(simple[2])
    if hacia:
        return (hacia[1], simple[1]) if nombrados == {hacia[1]} else (None, None)
    if len(otros) == 1 and _GRADO_PISTA_RE.search(simple[2]):
        return simple[1], otros.pop()
    return None, None


def fila_bloqueante(fila):
    """La fila es Critical o Important (grado efectivo, tras una reclasificacion)."""
    return grado_de_celda(fila["grado"])[0] in ("critical", "important")


def _recuento_incompleto(cabecera, filas):
    """La cabecera declara mas Critical/Important (en cifras o en palabras) que las filas legibles
    de esos grados, contando como legible una fila reclasificada desde uno de ellos; un cuantificador
    sin numero (`varios Important`), un numero escrito fuera del lexico (`trece Important`) o un
    valor tras `Grado:` que no es un numero (`Important: muchos`) tampoco se pueden contrastar.
    Falla cerrado. `a`/`an` cuentan uno («an Important»)."""
    declarados = 0
    cabecera = re.sub(r"[*_`]", "", cabecera)
    for marca in _RECUENTO_RE.finditer(cabecera):
        palabra = (marca[1] or marca[2]).casefold()
        if palabra in _ARTICULO_UNO and re.search(r"\w[ \t]*$", cabecera[:marca.start()]):
            continue
        if palabra.isdigit():
            if len(palabra.lstrip("0")) > 6:
                return True
            declarados += int(palabra)
        elif palabra in _PALABRAS_NUMERO:
            declarados += _PALABRAS_NUMERO[palabra]
        elif (palabra in _PALABRAS_INCIERTAS or marca[2] is not None
              or _NUMERO_NO_RECONOCIDO_RE.fullmatch(palabra)):
            return True
    if not declarados:
        return False
    legibles = sum(1 for f in filas
                   if {"critical", "important"} & set(grado_de_celda(f["grado"])))
    return declarados > legibles


def _texto_de_registro(valor):
    return (isinstance(valor, str) and len(valor) <= _REGISTRO_TEXTO_MAX
            and "\n" not in valor and "\r" not in valor
            and all(ord(c) >= 32 and ord(c) != 127 for c in valor))


def resultado_de_registro(registro, tarea):
    """Resultado DERIVADO de un registro valido para una tarea de su alcance."""
    if any(registro["lentes"][lente] in ("no-ejecutada", "fallida") for lente in LENTES):
        return "indeterminada"
    if any(h["estado"] == "pendiente" and h["grado"] in ("Critical", "Important")
           and tarea in h["tareas"] for h in registro["hallazgos"]):
        return "con-hallazgos"
    return "limpia"


def validar_registro(registro, intento=None, tareas_conocidas=None):
    """Motivo por el que `registro` (JSON ya cargado) no es un registro v1 valido, o None. Con
    `intento`, el del registro tiene que coincidir; con `tareas_conocidas`, cada ID tiene que ser
    una tarea del ledger. `resultado` tiene que ser exactamente el derivado y `seleccion` la de
    `review-lens-select` (`_problema_de_seleccion`)."""
    if not isinstance(registro, dict) or set(registro) != _CLAVES_REGISTRO:
        return "claves del registro distintas de las de la version 1"
    if registro["registro"] != "revision" or registro["version"] != REGISTRO_VERSION:
        return "version de registro no soportada"
    numero = registro["intento"]
    if type(numero) is not int or not 1 <= numero <= 99 or (intento is not None and numero != intento):
        return "intento distinto del de la cabecera"
    alcance = registro["alcance"]

    def ids_validos(lista):
        return (isinstance(lista, list) and lista and len(set(map(str, lista))) == len(lista)
                and all(isinstance(t, str) and _ID_TAREA_RE.fullmatch(t)
                        and (tareas_conocidas is None or t in tareas_conocidas) for t in lista))
    if not ids_validos(alcance):
        return "alcance vacio, repetido o con tareas desconocidas"
    if registro["id"] != f"R{numero}:{','.join(alcance)}":
        return "identificador distinto de R<intento>:<alcance>"
    lentes = registro["lentes"]
    if (not isinstance(lentes, dict) or set(lentes) != set(LENTES)
            or any(lentes[lente] not in LENTE_VALORES for lente in LENTES)
            or "no-aplica" in (lentes["A"], lentes["B"])):
        return "lentes A-D incompletas o con un valor no admitido"
    hallazgos = registro["hallazgos"]
    if not isinstance(hallazgos, list):
        return "hallazgos no es una lista"
    con_hallazgos = set()
    for n, h in enumerate(hallazgos, 1):
        if not isinstance(h, dict) or set(h) != _CLAVES_HALLAZGO or h["id"] != f"H{n}":
            return f"hallazgo {n}: claves o identificador no validos"
        if h["grado"] not in GRADOS or h["estado"] not in ESTADOS_HALLAZGO:
            return f"hallazgo {n}: grado o estado no admitido"
        if h["reclasificado_desde"] is not None and (h["reclasificado_desde"] not in GRADOS
                                                    or h["reclasificado_desde"] == h["grado"]):
            return f"hallazgo {n}: reclasificacion no valida"
        if h["grado"] != "Minor" and h["estado"] not in ("pendiente", "rebatido"):
            return f"hallazgo {n}: un {h['grado']} solo se cierra en una revision posterior"
        origen = h["origen"]
        if (not isinstance(origen, list) or not origen or len(set(map(str, origen))) != len(origen)
                or any(o not in LENTES + ("orquestador",) for o in origen)):
            return f"hallazgo {n}: origen no valido"
        if any(o in LENTES and lentes[o] != "hallazgos" for o in origen):
            return f"hallazgo {n}: lo atribuye una lente que no declara hallazgos"
        con_hallazgos.update(o for o in origen if o in LENTES)
        if not ids_validos(h["tareas"]):
            return f"hallazgo {n}: tareas no validas"
        if not all(_texto_de_registro(h[k]) for k in ("gap", "correccion", "evidencia")) or not h["gap"].strip():
            return f"hallazgo {n}: texto vacio, multilinea o demasiado largo"
    if any(lentes[lente] == "hallazgos" and lente not in con_hallazgos for lente in LENTES):
        return "una lente declara hallazgos que no figuran"
    motivo = _problema_de_seleccion(registro["seleccion"], lentes)
    if motivo:
        return motivo
    resultado = registro["resultado"]
    if (not isinstance(resultado, dict) or set(resultado) != set(alcance)
            or any(resultado[t] != resultado_de_registro(registro, t) for t in alcance)):
        return "resultado por tarea distinto del derivado de lentes y hallazgos"
    return None


def _problema_de_seleccion(seleccion, lentes):
    """Motivo por el que `seleccion` no es la de `review-lens-select`, o None: `{"rango":
    "<base>..<head>", "C": {"marcada", "motivo"}, "D": {...}}`. Una lente marcada no puede
    declararse `no-aplica` (T-02 exige su resultado); una no marcada puede haber corrido igual."""
    if not isinstance(seleccion, dict) or set(seleccion) != _CLAVES_SELECCION:
        return "seleccion de lentes ausente o con claves distintas de rango, C y D"
    rango = seleccion["rango"]
    if (not isinstance(rango, str) or not _RANGO_DIFF_RE.fullmatch(rango)
            or _ID_TAREA_RE.search(rango)):
        return "seleccion: rango del diff no valido (<base>..<head>, sin espacios ni IDs de tarea)"
    for lente in _LENTES_SELECCIONABLES:
        marca = seleccion[lente]
        if (not isinstance(marca, dict) or set(marca) != {"marcada", "motivo"}
                or type(marca["marcada"]) is not bool or not _texto_de_registro(marca["motivo"])
                or not marca["motivo"].strip()):
            return f"seleccion: lente {lente} sin marcada (true/false) o sin motivo"
        if marca["marcada"] and lentes[lente] == "no-aplica":
            return f"seleccion: la lente {lente} la marco review-lens-select y no puede ser no-aplica"
    return None


def _registro_de_nivel_superior(lineas):
    """(apertura, cierre) de cada valla ```revision-registro del NIVEL SUPERIOR de `lineas` (cierre
    None si no cierra). Misma logica de vallas que `sin_vallas` (apertura ``` o ~~~ de cualquier
    longitud; la cierra una del mismo caracter y longitud >= la de apertura): un ejemplo citado
    dentro de otra valla no es el registro (fix1, fila 1)."""
    out, cerco, abierta = [], None, None
    for i, ln in enumerate(lineas):
        m = _VALLA_RE.match(ln)
        if cerco is None:
            if m:
                cerco = m.group(0).strip()[0] * len(m.group(0).strip())
                if ln.rstrip() == REGISTRO_VALLA:
                    abierta = i
                    out.append((i, None))
        elif m and m.group(0).strip()[0] == cerco[0] and len(m.group(0).strip()) >= len(cerco):
            cerco = None
            if abierta is not None:
                out[-1] = (abierta, i)
                abierta = None
    return out


def _leer_registro(seccion, texto, desde, catalogo):
    """Anota en `seccion` su registro (`registro` + `registro_linea`) o el motivo de que no valga
    (`registro_error`). El JSON se lee del texto ORIGINAL: `sin_vallas` vacia la valla."""
    cuerpo = texto[desde:seccion["fin"]]
    if REGISTRO_VALLA not in cuerpo:
        return
    lineas = cuerpo.split("\n")
    vallas = _registro_de_nivel_superior(lineas)
    base = texto.count("\n", 0, desde) + 1
    if len(vallas) != 1:
        if vallas:
            seccion["registro_error"] = (base + vallas[0][0], "mas de un registro en la seccion")
        return
    inicio, cierre = vallas[0]
    if cierre is None:
        seccion["registro_error"] = (base + inicio, "registro sin cierre de valla")
        return
    crudo = "\n".join(lineas[inicio + 1:cierre])
    try:
        registro = json.loads(crudo) if len(crudo) <= _REGISTRO_MAX else None
    except (ValueError, RecursionError):
        registro = None
    motivo = ("JSON no legible o demasiado grande" if registro is None
              else validar_registro(registro, seccion["intento"], catalogo))
    if not motivo and set(registro["alcance"]) != seccion["ids_cabecera"]:
        motivo = "alcance del registro distinto de las tareas de la cabecera de su seccion"
    if motivo:
        seccion["registro_error"] = (base + inicio, motivo)
        return
    seccion["registro"] = registro
    seccion["registro_linea"] = base + inicio


def _fila_de_hallazgo(h):
    return {"num": h["id"][1:], "grado": h["grado"], "gap": h["gap"], "tarea": ", ".join(h["tareas"]),
            "correccion": h["correccion"] or h["estado"], "evidencia": h["evidencia"]}


def _problema_de_seccion(seccion, tarea):
    """Motivo por el que la seccion no da una traza completa para `tarea` (la deja indeterminada
    hasta una revision posterior completa: un `gaps` o un fix sin verificar tampoco aprueba), o
    None si la traza es completa."""
    if seccion.get("registro_error"):
        return f"registro invalido: {seccion['registro_error'][1]}"
    if seccion.get("abierta") and not seccion.get("veredicto"):
        return "revision abierta sin veredicto"
    registro = seccion.get("registro")
    if registro is not None:
        if tarea in registro["alcance"] and resultado_de_registro(registro, tarea) == "indeterminada":
            return "el registro tiene lentes sin ejecutar o fallidas"
        return None
    if seccion.get("filas_partidas"):
        return "fila de la tabla partida"
    if seccion.get("recuento_incompleto"):
        return "la cabecera declara mas gaps que filas legibles"
    propias = [f for f in seccion["filas"] if tarea in tareas_de_fila(f)]
    for f in propias:
        if grado_de_celda(f["grado"])[0] is None:
            return f"grado no reconocido «{f['grado'][:40]}»"
    if not (seccion.get("veredicto") or seccion.get("veredicto_historico") or seccion["filas"]):
        return "seccion sin veredicto legible"
    if seccion.get("veredicto") == "gaps" and tarea in seccion.get("gaps_plugin", ()):
        return "veredicto gaps sin revision posterior"
    for f in propias:
        if (fila_bloqueante(f) and _FIX_SIN_VERIFICAR_RE.search(f["correccion"])
                and not GAP_REBATIDO_RE.search(f["correccion"])):
            return "correccion en un fix sin revision posterior"
    return None


def decision_revision(secciones, tarea, archivados=None):
    """LECTOR UNICO de la decision de revision de `tarea` (writer, lint, brief y Jira): dict con
    `resultado` (`limpia`, `con-hallazgos`, `indeterminada` o None sin evidencia), `intento`,
    `fuente` (`registro`, `prosa` o `archivo`), `pendientes` (filas sin corregir de cualquier grado,
    con `seccion` e `intento`) y `motivos`. Parte del ULTIMO registro valido que cubre la tarea (lo
    anterior queda superado; lo posterior se suma: un Critical cruzado de otra fase sigue contando)."""
    efectivas = _menciones_efectivas(secciones)
    base = None
    for i, s in enumerate(secciones):
        if s.get("registro") is not None and tarea in s["registro"]["alcance"]:
            base = i
    intentos, pendientes, problemas, completa = [], [], [], -1
    for i in range(base or 0, len(secciones)):
        s = secciones[i]
        cita = tarea in efectivas[i]
        if not cita and (efectivas[i] or tarea not in s["alcance_implicito"]):
            continue
        registro = s.get("registro")
        if cita:
            intentos.append(s["intento"])
            if registro is not None:
                filas = [_fila_de_hallazgo(h) for h in registro["hallazgos"]
                         if tarea in h["tareas"] and h["estado"] == "pendiente"]
            else:
                filas = [f for f in s["filas"] if tarea in tareas_de_fila(f) and gap_pendiente(f)]
            pendientes.extend(dict(f, seccion=s["cabecera"], intento=s["intento"]) for f in filas)
        problema = _problema_de_seccion(s, tarea)
        if problema:
            problemas.append((i, problema))
        elif cita and (registro is None or tarea in registro["alcance"]):
            completa = i
    abiertos = [p for p in problemas if p[0] > completa]
    archivo = (archivados or {}).get(tarea)
    aprobado = archivo if archivo and archivo.get("veredicto") == "aprobado" else None
    out = {"tarea": tarea, "resultado": None, "intento": max(intentos) if intentos else None,
           "fuente": "registro" if base is not None else ("prosa" if intentos else None),
           "pendientes": pendientes,
           "motivos": list(dict.fromkeys(f"intento {secciones[i]['intento']}: {motivo}"
                                         for i, motivo in abiertos))}
    if any(fila_bloqueante(f) for f in pendientes):
        out["resultado"] = "con-hallazgos"
    elif abiertos:
        ultimo = max(secciones[i]["intento"] for i, _ in abiertos)
        if aprobado and aprobado["intento"] > ultimo:
            out.update(resultado="limpia", fuente="archivo", intento=aprobado["intento"], motivos=[])
        else:
            out["resultado"] = "indeterminada"
    elif intentos:
        out["resultado"] = "limpia"
    elif aprobado:
        out.update(resultado="limpia", fuente="archivo", intento=aprobado["intento"])
    return out


# --8<-- fin secciones_revision


def seccion_revision(texto, intento, tareas=None):
    """(resumen_cabecera, [filas de gap], aviso) de la sección `## Revisión de dos lentes —
    intento N` que MENCIONA alguna de `tareas` (o la última de ese intento si ninguna encaja o
    si `tareas` es None/vacío). Delega en `agent-kits/shared/ledger-lint.py` (fuente única del
    parser + criterio de selección, gaps #1/#2/#5 de jira-review-comments); si el kit no viaja
    con el paquete portable, usa la replica local sentinelada mas abajo. (None, [], None) si esa
    N no existe en el ledger."""
    ledger_lint = _cargar_ledger_lint()
    lista_tareas = list(tareas) if tareas else []
    if ledger_lint is not None:
        secciones = ledger_lint.secciones_revision(texto)
        seccion, aviso = ledger_lint.seleccionar_seccion(secciones, intento, lista_tareas)
    else:
        secciones = secciones_revision(texto)
        seccion, aviso = seleccionar_seccion(secciones, intento, lista_tareas)
    if seccion is None:
        return None, [], None
    return seccion["resumen"], seccion["filas"], aviso




# ------------------------------------------------------------------ plantillas + firma

def _firma(actor, fecha):
    return f"> 🤖 **[custom-agents · {actor}]** · {ROL[actor]} · {fecha}"


def _plantilla(nombre):
    path = os.path.join(ASSETS, nombre)
    with open(path, encoding="utf-8") as f:
        return f.read()


def _rellenar(plantilla, valores):
    out = plantilla
    for k, v in valores.items():
        out = out.replace("{{" + k + "}}", str(v))
    faltan = re.findall(r"\{\{(\w+)\}\}", out)
    if faltan:
        raise ValueError(f"placeholders sin rellenar: {sorted(set(faltan))}")
    return out.strip() + "\n"


def _fmt_horas(d):
    partes = []
    if d.get("ia_real") is not None or d.get("ia_est") is not None:
        h = d["ia_real"] if d["ia_real"] is not None else d["ia_est"]
        partes.append(f"IA {h:g}h" + ("" if d["ia_real"] is not None else " (est.)"))
    if d.get("sup_real") is not None or d.get("sup_est") is not None:
        h = d["sup_real"] if d["sup_real"] is not None else d["sup_est"]
        partes.append(f"supervisión {h:g}h" + ("" if d["sup_real"] is not None else " (est.)"))
    if not partes and (d.get("hum_real") is not None or d.get("hum_est") is not None):
        h = d["hum_real"] if d["hum_real"] is not None else d["hum_est"]
        partes.append(f"humano {h:g}h" + ("" if d["hum_real"] is not None else " (est.)"))
    return " · ".join(partes) if partes else "—"


def render_implementado(tareas_det, actor, fecha):
    bloques = []
    for d in tareas_det:
        bloques.append(
            f"**{d['id']}** — {d['titulo']}\n{d['descripcion']}\n"
            f"Archivos: {', '.join('`' + a + '`' for a in d['archivos']) or '—'} · "
            f"Verificación: {d['verificacion']} · Horas: {_fmt_horas(d)}")
    valores = {"firma": _firma(actor, fecha), "tareas": ", ".join(d["id"] for d in tareas_det),
              "tareas_detalle": "\n\n".join(bloques)}
    return _rellenar(_plantilla(PLANTILLA_DE_EVENTO["implementado"]), valores)


def render_revision(actor, fecha, intento, tareas, resumen):
    valores = {"firma": _firma(actor, fecha), "intento": intento, "tareas": ", ".join(tareas),
              "resumen": _acortar(resumen, 400) or "sin gaps para estas tareas."}
    return _rellenar(_plantilla(PLANTILLA_DE_EVENTO["revision"]), valores)


def render_gaps(actor, fecha, intento, tareas, filas):
    cab = "| # | Grado | Gap | Tarea | Corrección | Evidencia |\n|---|---|---|---|---|---|\n"
    filas_txt = "\n".join(
        f"| {f['num']} | {f['grado']} | {f['gap']} | {f['tarea']} | {f['correccion']} | {f['evidencia']} |"
        for f in filas)
    valores = {"firma": _firma(actor, fecha), "intento": intento, "n_gaps": len(filas),
              "tareas": ", ".join(tareas), "tabla_gaps": cab + filas_txt,
              "siguiente": intento + 1}
    return _rellenar(_plantilla(PLANTILLA_DE_EVENTO["gaps"]), valores)


def render_aprobado(actor, fecha, tareas, intento, resumen):
    """Comentario de CIERRE del evento `aprobado`, firmado por el ORQUESTADOR (`ca-orquestador`).
    Antes `aprobado` no comentaba nada: el issue pasaba a Done sin dejar en Jira quién lo cerró ni
    con qué evidencia — justo lo que pedía la decisión del usuario («que se sepa quién comentó»), y
    lo que la tabla de la Fase 3 de `/dev-cycle` ya prometía en su columna «Comentario» (T-fix1)."""
    valores = {"firma": _firma(actor, fecha), "tareas": ", ".join(tareas), "intento": intento,
              "resumen": _acortar(resumen, 180) or "sin gaps."}
    return _rellenar(_plantilla(PLANTILLA_DE_EVENTO["aprobado"]), valores)


def render_qa(evento, actor, fecha, intento, tareas, resumen, evidencia):
    valores = {"firma": _firma(actor, fecha), "intento": intento, "tareas": ", ".join(tareas),
              "resumen": resumen or "ver informe.", "evidencia": evidencia}
    return _rellenar(_plantilla(PLANTILLA_DE_EVENTO[evento]), valores)


# ------------------------------------------------------------------ estado: resolver issueKey

def _resolver_issue(state_path, tid):
    if not state_path or not os.path.isfile(state_path):
        return None
    try:
        with open(state_path, encoding="utf-8-sig") as f:
            st = json.load(f)
    except (json.JSONDecodeError, OSError):
        return None
    return (st.get("tasks", {}).get(tid, {}) or {}).get("issueKey")


def _find_up(name, start="."):
    d = os.path.abspath(start)
    while True:
        p = os.path.join(d, ".claude", name)
        if os.path.isfile(p):
            return p
        nd = os.path.dirname(d)
        if nd == d:
            return None
        d = nd


# ------------------------------------------------------- opt-in: `.claude/jira.json` (T-fix1 #4)

def _jira_activo(root, *, search_parents=False):
    """(activo, ruta, motivo): explicit roots are exact opt-in boundaries.
    Only implicit cwd invocation searches parents, like worklog.py.

    **`enabled: true` o no se publica NADA.** Antes este script no miraba la config: con
    `{"enabled": false}` seguía devolviendo 3 ops y el agente las ejecutaba en el Jira del equipo.
    Falla CERRADO a propósito (config ausente = no activado): la skill dice que el volcado es
    opt-in y quien llama ya ha pasado por el Paso 0."""
    path = _find_up('jira.json', root) if search_parents else os.path.join(root, '.claude', 'jira.json')
    if not path or not os.path.isfile(path):
        return False, None, "sin `.claude/jira.json` (Jira no activado para este proyecto)"
    try:
        with open(path, encoding="utf-8-sig") as f:
            cfg = json.load(f)
    except (json.JSONDecodeError, OSError) as e:
        return False, path, f"`{path}` ilegible ({type(e).__name__}) — se trata como no activado"
    if cfg.get("enabled") is not True:
        return False, path, f"`enabled` no es `true` en {path}"
    return True, path, ""


# ------------------------------------------------------- idempotencia: `flow` en el estado (#3)

def _clave_flujo(issue, evento, tareas, intento):
    """Clave del evento ya publicado: `<issue>|<evento>|<tareas>|<intento>`. Con `--batch` las
    tareas van en la clave tal cual (una pasada = una clave), y sin issue resuelto va `-`."""
    return "|".join([issue or "-", evento, ",".join(tareas),
                     str(intento) if intento is not None else "-"])


def _leer_estado(state_path):
    """(dict del estado, aviso|None). Estado ausente → {} sin aviso; corrupto o ilegible → {} CON
    aviso, que todos los llamantes convierten en exit 2: reescribirlo desde `{}` borraría el
    manifiesto (`issueKey`, intenciones de alta, recibos). El ciclo del ledger no se para; solo no se
    publica en Jira hasta repararlo (T-04 fix1)."""
    if not state_path or not os.path.isfile(state_path):
        return {}, None
    try:
        with open(state_path, encoding="utf-8-sig") as f:
            st = json.load(f)
        if not isinstance(st, dict):
            raise ValueError("la raíz no es un objeto")
        return st, None
    except (json.JSONDecodeError, OSError, ValueError) as e:
        return {}, (f"estado `{state_path}` ilegible o corrupto ({type(e).__name__}): no se "
                    f"publica ni se anota nada para no reescribirlo — repáralo o restáuralo")


def _publicado(entrada):
    """Una entrada `flow` cuenta como publicada salvo que diga `estado: pendiente`. Las escritas
    antes del recibo solo tienen `fecha` y se respetan como publicadas (compatibilidad)."""
    return isinstance(entrada, dict) and entrada.get("estado", "publicado") != "pendiente"


def _anotar_flujo(state_path, clave, valor):
    """Anota `flow[clave] = valor` en el estado, bajo el cerrojo y con escritura atómica. Devuelve
    aviso|None: un estado de SOLO LECTURA (o un disco lleno) degrada con aviso — el plan sigue siendo
    válido —; un estado ilegible no se reescribe nunca desde `{}` (T-04 fix1)."""
    if not state_path:
        return "sin `jira-state.json` resoluble: no se anota la idempotencia de este evento"

    def anotar(estado):
        if not isinstance(estado.get("flow"), dict):
            estado["flow"] = {}
        estado["flow"][clave] = valor
        return None, True
    try:
        _transaccion(state_path, anotar)
        return None
    except _EstadoError as e:
        return (f"no se pudo anotar la idempotencia en `{state_path}` ({e}): si "
                f"repites este evento, revisa antes en Jira que el comentario no esté ya puesto")


# ------------------------------------ E/S del manifiesto: cerrojo + escritura atómica (T-04 fix1)
# Dos `alta` simultáneas leían, modificaban y escribían `jira-state.json` sin exclusión y una pisaba
# la intención de la otra. Toda escritura pasa ahora por `_transaccion`: el cerrojo cooperativo de
# `agent-kits/shared/local-state.py` (el mismo de `ledger-write.py`, en `<dir>/.jira-state/.lock`),
# la relectura bajo él y la publicación atómica de `StateIO.write` (temporal + replace, con la
# identidad leída como precondición).

_ESTADO_MAX_BYTES = 8 * 1024 * 1024
_CERROJO_ESPERA_S = 5.0
_MOTIVOS_ESTADO = {
    "state_busy": "otro proceso tiene el cerrojo del manifiesto; reintenta",
    "unsafe_state": "el manifiesto o su carpeta no es un fichero o directorio propio (enlace, "
                    "redirección, directorio) o cambió fuera del cerrojo",
    "invalid_state": "manifiesto ilegible",
    "state_budget": "manifiesto demasiado grande",
    "timeout": "tiempo de espera agotado",
    "durability_degraded": "no se pudo sincronizar a disco",
}


class _EstadoError(Exception):
    """Fallo de E/S del manifiesto, con un motivo legible."""


_KITS = {}


def _kit_compartido(nombre):
    """Módulo `agent-kits/shared/<nombre>` cargado por ruta una sola vez; `_EstadoError` si falta."""
    if nombre not in _KITS:
        path = os.path.join(REPO_ROOT_DESDE_SKILL, "agent-kits", "shared", nombre)
        previo = sys.dont_write_bytecode
        try:
            sys.dont_write_bytecode = True
            spec = importlib.util.spec_from_file_location(
                "jira_flow_" + re.sub(r"\W", "_", nombre[:-3]), path)
            modulo = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(modulo)
        except Exception as e:  # noqa: BLE001 — kit ausente o roto: el llamante decide (exit 2/aviso)
            raise _EstadoError(f"falta `agent-kits/shared/{nombre}` ({type(e).__name__})") from None
        finally:
            sys.dont_write_bytecode = previo
        _KITS[nombre] = modulo
    return _KITS[nombre]


def _estado_io():
    if "io" not in _KITS:
        import time

        def need(condicion, motivo):
            if not condicion:
                raise _EstadoError(_MOTIVOS_ESTADO.get(motivo, motivo))

        def guard(deadline):
            need(time.monotonic() < deadline, "timeout")
        _KITS["io"] = _kit_compartido("local-state.py").StateIO(
            _kit_compartido("local-read.py"), need, guard, maximum=_ESTADO_MAX_BYTES)
    return _KITS["io"]


def _transaccion(state_path, decidir):
    """Lee el manifiesto bajo el cerrojo, llama a `decidir(estado)` → (resultado, escribir) y, si
    `escribir`, lo publica de forma atómica antes de soltar el cerrojo. Devuelve `resultado`.
    Estado ilegible o corrupto → `_EstadoError` sin escribir nada."""
    import time
    io = _estado_io()
    ruta = os.path.abspath(state_path)
    cerrojo = os.path.join(os.path.dirname(ruta), ".jira-state")
    deadline = time.monotonic() + 2 * _CERROJO_ESPERA_S
    try:
        os.makedirs(cerrojo, exist_ok=True)
        with io.locked(cerrojo, deadline, True, wait=_CERROJO_ESPERA_S):
            try:
                with open(os.path.join(cerrojo, ".gitignore"), "xb") as f:
                    f.write(b"*\n")
            except FileExistsError:
                pass
            estado, identidad = {}, None
            if os.path.lexists(ruta):
                raw, identidad = io.read(ruta, _ESTADO_MAX_BYTES)
                try:
                    estado = json.loads(raw.decode("utf-8-sig"))
                except (UnicodeDecodeError, json.JSONDecodeError) as e:
                    raise _EstadoError(f"estado ilegible o corrupto ({type(e).__name__})") from None
                if not isinstance(estado, dict):
                    raise _EstadoError("estado corrupto: la raíz no es un objeto")
            resultado, escribir = decidir(estado)
            if escribir:
                modo = os.lstat(ruta).st_mode & 0o777 if identidad and os.name != "nt" else None
                io.write(ruta, json.dumps(estado, ensure_ascii=False, indent=2).encode("utf-8"),
                         deadline, expected=identidad, mode=modo)
            return resultado
    except OSError as e:
        raise _EstadoError(f"{type(e).__name__}") from None


# ------------------------------------- evidencia para `aprobado` (la puerta de Done, T-fix1 #1)

def evidencia_aprobado(texto, tareas, qa_verde, historial=None):
    """(info, razon): que evidencia respalda un `aprobado`, o por que NO se puede emitir.

    `aprobado` es el UNICO evento que marca Done, asi que no se emite a ciegas (antes se emitia
    siempre, sin comprobar nada). Exige las DOS cosas que la tabla de la Fase 3 promete:
      1) **revision limpia, POR TAREA, UNION de TODAS las secciones que la citan** (arbitraje
         fix3, gap #20 de jira-review-comments — sustituye al criterio de UNA sola sección por
         intento que usaba antes esta funcion): para cada tarea de `tareas`, `filas_pendientes_
         de_tarea()` recorre TODAS las secciones `## Revision de dos lentes` que la mencionan
         EFECTIVAMENTE (cabecera o columna Tarea, con herencia solo en cierres anonimos), en
         CUALQUIER intento y CUALQUIER fase — no solo la seccion "duena" de su fase (eso es
         `seleccionar_seccion()`, que sigue siendo cabecera-primero pero es SOLO para PUBLICAR el
         comentario de un intento concreto). Antes, con la seccion propia de la fase limpia
         ("Fase 2 (T-04, T-05) — sin gaps") y un Critical cruzado `T-04/T-07` nacido en la
         revision de OTRA fase del MISMO intento, la regla cabecera-primero elegia la limpia y
         `aprobado T-04` concedia Done sin ver el Critical. El intento que se REPORTA es el mas
         alto entre las secciones que citan cada tarea; sin ninguna sección que la cite,
         rechazo sin adivinar (gap #2 original, sigue vigente).
      2) **rastro de qa verde**: `--qa-verde`. El ledger no tiene una marca canonica de «qa verde»
         (el veredicto vive en `docs/roadmap/<slug>/testing/report.md`), asi que el flag es la
         declaracion explicita del orquestador, que SOLO lo pasa tras leer el **exit 0 de
         `agent-kits/qa/qa-gate.py`** (documentado en `references/progress-sync.md`).
    """
    if not qa_verde:
        return None, ("`aprobado` sin `--qa-verde`: Done exige el verde de qa. Ejecuta "
                      "`agent-kits/qa/qa-gate.py` y, SOLO si su exit es 0, repite con `--qa-verde`")
    ledger_lint = _cargar_ledger_lint()
    if ledger_lint is not None:
        secciones = ledger_lint.secciones_revision(texto)
        archivados = ledger_lint.veredictos_archivados(texto, historial)
    else:
        secciones = secciones_revision(texto)
        archivados = veredictos_archivados(texto, historial)
    if not secciones and not archivados:
        return None, ("`aprobado` sin evidencia: el ledger no tiene ninguna sección `## Revisión de "
                      "dos lentes — intento N`. Sin revisión de dos lentes no hay Done")
    # T-14 (auditoria-astra): la decisión sale del LECTOR ÚNICO `decision_revision` (el mismo que
    # usan el writer, el lint y el brief): registro estructurado si lo hay, prosa si no, y los
    # punteros archivados de T-44. Una traza incompleta (`indeterminada`) o un `gaps`/fix sin
    # revisión posterior bloquean; las filas sin corregir de cualquier grado siguen bloqueando.
    decidir = ledger_lint.decision_revision if ledger_lint is not None else decision_revision
    intentos, pendientes, vivas, incompletas = [], [], [], []
    for t in tareas:
        decision = decidir(secciones, t, archivados)
        if decision["resultado"] is None:
            return None, (f"`aprobado` sin evidencia: ninguna sección `## Revisión de dos lentes — "
                          f"intento N` menciona {t} en la cabecera o en la columna Tarea — no se "
                          f"puede dar por revisada sin evidencia")
        if decision["fuente"] != "archivo":
            vivas.append(t)
        intentos.append(decision["intento"])
        pendientes.extend(decision["pendientes"])
        if decision["resultado"] != "limpia" and not decision["pendientes"]:
            incompletas.append(f"{t} {decision['resultado']}: {'; '.join(decision['motivos'])}")
    if incompletas and not pendientes:
        return None, (f"`aprobado` bloqueado: la traza de revisión no permite aprobar → "
                      f"{_acortar(' · '.join(incompletas), 400)}. Hace falta una revisión posterior "
                      f"completa que cite la tarea (o un puntero archivado verificable)")
    if pendientes:
        detalle = "; ".join(
            f"#{f['num']} {f['grado']}: {_acortar(f['gap'], 60)} (sección «{_acortar(f['seccion'], 50)}»)"
            for f in pendientes)
        return None, (f"`aprobado` bloqueado: {', '.join(tareas)} deja(n) {len(pendientes)} gap(s) "
                      f"sin corrección registrada en las secciones de revisión que los citan → "
                      f"{detalle}. Corrígelos (o anótalos como `descartado (rebatido)` con "
                      f"evidencia) y vuelve a intentarlo")
    intento = max(intentos)
    if vivas:
        resumen, _filas_pub, _aviso_pub = seccion_revision(texto, max(
            i for t, i in zip(tareas, intentos) if t in vivas), vivas)
    else:
        resumen = f"revisión archivada con su fase: veredicto final aprobado (intento {intento})"
    info = {"intento": intento, "resumen": resumen or "", "gaps": len(pendientes)}
    return info, None


# ------------------------------------------------------------------ plan principal

def construir_plan(args):
    ledger_lint = _cargar_ledger_lint()
    with open(args.ledger, encoding="utf-8", errors="replace") as f:
        texto = f.read()

    tareas = [t.strip() for t in args.task.split(",") if t.strip()] if args.batch else [args.task.strip()]
    if not args.batch and "," in args.task:
        return None, ["`--task` con varias tareas requiere `--batch`"], 2
    if not tareas:
        return None, ["`--task` vacío"], 2

    actor_esperado = ACTOR_DE_EVENTO[args.event]
    if args.actor != actor_esperado:
        return None, [f"el evento `{args.event}` lo dispara `{actor_esperado}`, no `{args.actor}` "
                      f"(actor esperado para `{args.event}`: `{actor_esperado}`)"], 2
    if args.event in EVENTOS_INTENTO_OBLIGATORIO and args.intento is None:
        return None, [f"el evento `{args.event}` exige `--intento N`: el número elige la sección "
                      f"`## Revisión de dos lentes — intento N` que se publica y el pie del "
                      f"comentario — no se adivina"], 2

    fecha = args.fecha or datetime.date.today().isoformat()
    avisos = []
    issue_por_tarea = {}
    for tid in tareas:
        if _bloque_de_tarea(texto, tid) is None:
            return None, [f"la tarea `{tid}` no existe en {args.ledger}"], 2

    # --- evidencia de `aprobado`: se comprueba ANTES de resolver issues/estado (es un error de uso)
    evidencia_ok = None
    if args.event == "aprobado":
        evidencia_ok, razon = evidencia_aprobado(texto, tareas, args.qa_verde,
                                                 leer_historial(args.ledger))
        if evidencia_ok is None:
            return None, [razon], 2
        if evidencia_ok.get("aviso"):
            avisos.append(evidencia_ok["aviso"])

    # --- opt-in: con Jira apagado el ciclo es idéntico, simplemente no publica nada
    root = args.root or os.getcwd()
    activo, cfg_path, motivo = _jira_activo(root, search_parents=args.root is None)
    if not activo:
        plan = {"evento": args.event, "actor": args.actor, "rol": ROL[args.actor], "fecha": fecha,
               "tareas": tareas, "issueKey": None, "jira": "desactivado", "ops": [],
               "avisos": [f"Jira desactivado: {motivo} — nada que publicar (el ciclo del ledger "
                          f"sigue igual)"]}
        return plan, plan["avisos"], 0

    state_path = _resolver_estado(args, cfg_path)
    for tid in tareas:
        key = args.issue if (args.issue and not args.batch) else _resolver_issue(state_path, tid)
        issue_por_tarea[tid] = key
        if not key:
            avisos.append(f"{tid}: sin issueKey en el manifiesto — vuelca el plan a Jira "
                          f"(jira-sync Paso 5) antes de ejecutar este plan")
    issue_principal = args.issue or next((k for k in issue_por_tarea.values() if k), None)

    # --- idempotencia: ¿este mismo evento ya se publicó?
    estado, aviso_estado = _leer_estado(state_path)
    if aviso_estado:   # nunca se reescribe desde `{}`: se perderían `issueKey` e intenciones (T-04 fix1)
        return None, [aviso_estado], 2
    clave = _clave_flujo(issue_principal, args.event, tareas, args.intento)
    ya = (estado.get("flow") or {}).get(clave) if isinstance(estado.get("flow"), dict) else None
    # `--force` salta la idempotencia, no la duda: un pendiente pudo llegar, así que el aviso de
    # buscar la referencia se mantiene; y forzar uno publicado se dice como segundo comentario.
    reintento = bool(ya) and not _publicado(ya)
    if ya and _publicado(ya) and args.force:
        id_previo = f", comentario {ya['comentarioId']}" if ya.get("comentarioId") else ""
        avisos.append(f"evento ya publicado el {ya.get('fecha', '?')}{id_previo} (clave `{clave}`): "
                      f"`--force` publica un segundo comentario, no reintenta el anterior")
    if reintento:
        avisos.append(f"un plan anterior de este evento ({ya.get('fecha', '?')}) no se confirmó: "
                      f"antes de publicar, busca en los comentarios del issue la referencia "
                      f"`{clave}`; si ya está, no lo publiques otra vez y ejecuta solo "
                      f"`jira-flow.py confirmar --clave \"{clave}\"`")
    if ya and _publicado(ya) and not args.force:
        plan = {"evento": args.event, "actor": args.actor, "rol": ROL[args.actor], "fecha": fecha,
               "tareas": tareas, "issueKey": issue_principal, "jira": "activado",
               "yaRealizado": True, "ops": [],
               "avisos": avisos + [f"evento ya publicado el {ya.get('fecha', '?')} "
                                   f"(clave `{clave}`): no se repite — usa `--force` si de verdad "
                                   f"quieres publicarlo otra vez"]}
        return plan, plan["avisos"], 0

    ops = []
    comentario = None

    if args.event == "arrancar":
        ops.append({"tipo": "etiqueta", "issueKey": issue_principal, "add": [f"ca-{args.actor}"]})
        ops.append(_transicion_op(issue_principal, "en-curso"))

    elif args.event == "implementado":
        detalles = [detalle_tarea(texto, t, ledger_lint) for t in tareas]
        comentario = render_implementado(detalles, args.actor, fecha)
        ops.append({"tipo": "etiqueta", "issueKey": issue_principal, "add": [f"ca-{args.actor}"]})
        ops.append({"tipo": "comentario", "issueKey": issue_principal, "cuerpo": comentario})
        for d in detalles:
            ops.append(_worklog_op(issue_por_tarea[d["id"]], d["id"], "implementacion", None, d))

    elif args.event in ("revision", "gaps"):
        intento = args.intento          # obligatorio para estos dos eventos (validado arriba)
        resumen_hdr, filas, aviso_seccion = seccion_revision(texto, intento, tareas)
        if resumen_hdr is None:
            return None, [f"no hay sección `## Revisión de dos lentes — intento {intento}` en el ledger"], 2
        if aviso_seccion:
            avisos.append(aviso_seccion)
        tareas_set = set(tareas)
        filas_tarea = [f for f in filas if tareas_de_fila(f, tareas_set) & tareas_set]
        if args.event == "gaps" and not filas_tarea:
            return None, [f"el intento {intento} no tiene gaps para {', '.join(tareas)} — usa `--event revision`"], 2
        if args.event == "revision" and filas_tarea:
            return None, [f"el intento {intento} SÍ tiene gaps para {', '.join(tareas)} — usa `--event gaps`"], 2
        if args.event == "revision":
            comentario = render_revision(args.actor, fecha, intento, tareas, resumen_hdr)
        else:
            comentario = render_gaps(args.actor, fecha, intento, tareas, filas_tarea)
        ops.append({"tipo": "etiqueta", "issueKey": issue_principal, "add": [f"ca-{args.actor}"]})
        if args.event == "gaps":
            # Un intento CON gaps devuelve la tarea a `en-progreso` en el ledger; el issue tiene que
            # contarlo igual o Jira miente (la tabla de la Fase 3 ya prometía «→ En curso (reabre)»
            # y el script no la emitía: quedaba en la columna Done de un tablero mientras el
            # implementer corregía). Mismo GOT-004 que las demás transiciones (T-fix1).
            ops.append(_transicion_op(issue_principal, "reabrir"))
        ops.append({"tipo": "comentario", "issueKey": issue_principal, "cuerpo": comentario})
        if args.ia_real is not None or args.ia_est is not None:
            horas = {"ia_real": args.ia_real, "ia_est": args.ia_est,
                    "sup_real": args.sup_real, "sup_est": args.sup_est,
                    "hum_real": None, "hum_est": None}
            if len(tareas) == 1:
                ops.append(_worklog_op(issue_por_tarea[tareas[0]], tareas[0], "revision", intento, horas))
            else:
                # UNA pasada de revisión cubre varias tareas a la vez (--batch): una única entrada
                # sintética — NUNCA se duplican las mismas horas por tarea (doblaría/triplicaría el
                # tiempo real de esa pasada si el llamador ejecutase los N comandos generados).
                # OJO: nombre propio, no `clave` — esa es la de idempotencia del evento y
                # pisarla anotaría el `flow` bajo «rev-T-01-T-02» (T-fix1).
                clave_worklog = "rev-" + "-".join(tareas)
                ops.append(_worklog_op(issue_principal, clave_worklog, "revision", intento, horas))
                avisos.append(f"horas de revisión agrupadas bajo la clave sintética `{clave_worklog}` "
                              f"(una pasada cubre {len(tareas)} tareas — no se duplican por tarea)")
        else:
            avisos.append("sin --ia-real/--ia-est: no se imputan horas de esta revisión, solo el comentario")

    elif args.event == "aprobado":
        comentario = render_aprobado(args.actor, fecha, tareas,
                                     evidencia_ok["intento"], evidencia_ok["resumen"])
        ops.append({"tipo": "etiqueta", "issueKey": issue_principal, "add": [f"ca-{args.actor}"]})
        ops.append(_transicion_op(issue_principal, "done"))
        ops.append({"tipo": "comentario", "issueKey": issue_principal, "cuerpo": comentario})

    else:  # qa-verde | qa-rojo
        intento = args.intento or 1
        slug = os.path.basename(os.path.dirname(os.path.abspath(args.ledger)))
        evidencia = args.evidencia or f"docs/roadmap/{slug}/testing/"
        comentario = render_qa(args.event, args.actor, fecha, intento, tareas, args.resumen, evidencia)
        ops.append({"tipo": "etiqueta", "issueKey": issue_principal, "add": [f"ca-{args.actor}"]})
        ops.append({"tipo": "comentario", "issueKey": issue_principal, "cuerpo": comentario})

    try:
        redactor = _kit_compartido("redact.py")
    except _EstadoError:
        return None, ['redactor no disponible: no se genera una publicacion externa'], 2
    project_root = os.path.dirname(os.path.dirname(cfg_path))
    rates_path = _find_up('rates.json', project_root) or os.path.join(project_root, '.claude', 'rates.json')
    for op in ops:
        if op['tipo'] == 'worklog' and 'comando' in op:
            op['comando'] += ['--state', os.path.abspath(state_path), '--jira', cfg_path,
                              '--rates', rates_path, '--fecha', fecha]
        if op['tipo'] == 'comentario':
            op['cuerpo'] = redactor.redactar(op['cuerpo'])
    for op in ops:   # la referencia permite comprobar en Jira si un envío ambiguo llegó
        if op["tipo"] == "comentario":
            op["cuerpo"] = op["cuerpo"].rstrip("\n") + f"\n\n_Ref. custom-agents: `{clave}`_\n"
    if ops:   # el plan queda PENDIENTE hasta `confirmar`, que se ejecuta tras publicar en Jira
        aviso_anotar = _anotar_flujo(state_path, clave, {"fecha": fecha, "estado": "pendiente"})
        if aviso_anotar:
            avisos.append(aviso_anotar)

    plan = {"evento": args.event, "actor": args.actor, "rol": ROL[args.actor], "fecha": fecha,
           "tareas": tareas, "issueKey": issue_principal, "jira": "activado",
           "yaRealizado": False, "reintento": reintento, "claveIdempotencia": clave,
           "confirmar": [sys.executable, os.path.join(HERE, "jira-flow.py"), "confirmar",
                         "--ledger", os.path.abspath(args.ledger), "--clave", clave,
                         "--root", project_root, "--state", os.path.abspath(state_path)] if ops else None,
           "ops": ops, "avisos": avisos}
    return plan, avisos, 0


def _resolver_estado(args, cfg_path):
    """`--state`, o `jira-state.json` hacia arriba desde el ledger, o hermano de `jira.json`."""
    state_path = os.path.abspath(args.state) if args.state else None
    if not state_path and cfg_path:   # por defecto, hermano de jira.json (donde vive el manifiesto)
        state_path = os.path.join(os.path.dirname(cfg_path), "jira-state.json")
    return state_path


def confirmar(args):
    """Recibo tras publicar: `flow[clave]` pasa de `pendiente` a `publicado` (con el id del
    comentario si lo hay). Una clave que nunca se planificó es un error de uso: confirmar a ciegas
    escondería un evento que no se publicó."""
    _activo, cfg_path, _motivo = _jira_activo(args.root or os.getcwd(), search_parents=args.root is None)
    state_path = _resolver_estado(args, cfg_path)
    estado, aviso = _leer_estado(state_path)
    if aviso:
        return None, [aviso], 2
    entrada = (estado.get("flow") or {}).get(args.clave) if isinstance(estado.get("flow"), dict) else None
    if not entrada:
        return None, [f"no hay ningún plan anotado con la clave `{args.clave}` en "
                      f"`{state_path or 'jira-state.json'}`: genera el plan antes de confirmarlo"], 2
    recibo = {"fecha": entrada.get("fecha"), "estado": "publicado",
              "confirmado": args.fecha or datetime.date.today().isoformat()}
    if args.comentario_id:
        recibo["comentarioId"] = args.comentario_id
    aviso_anotar = _anotar_flujo(state_path, args.clave, recibo)
    if aviso_anotar:
        return None, [aviso_anotar], 2
    return dict(recibo, clave=args.clave), [], 0


# ------------------------------------------- alta idempotente del Paso 5 (auditoria-astra T-04)
# Si Jira crea el issue pero la respuesta se pierde antes de guardar `issueKey`, reanudar el Paso 5
# lo creaba otra vez: la idempotencia solo miraba la clave del manifiesto. Ahora la INTENCIÓN se
# anota antes del alta en `tasks[<unidad>].alta` con una identidad buscable (label
# `ca-alta-<hash de carpeta+unidad>` + resumen informativo) y, si hay intención sin clave, el
# siguiente `alta` no crea: pide la búsqueda JQL por esa label (manda la label: el issue pudo
# renombrarse) y decide con lo encontrado (1 → adopta la clave, varias → decisión humana, 0 → otra
# búsqueda tras la espera de indexación de Jira y, si sigue vacía, vuelve a crear con la MISMA
# identidad). `--no-existe KEY` retira una clave cuyo issue se borró en Jira y vuelve a `crear`.
# Todo el manifiesto se lee, decide y escribe bajo el cerrojo de `local-state.py` (T-04 fix1).
# Sin red: el agente ejecuta `createJiraIssue`/`searchJiraIssuesUsingJql`/`getJiraIssue` y devuelve
# aquí el resultado. (Uso aquí y no en el docstring del módulo: su rango está declarado en
# `copias.json`, bloque `imports_de_cabecera`.)
#   jira-flow.py alta --ledger <tasks.md> --unidad <T-XX|fase-N> [--encontrados KEY[,KEY]]
#                     [--sin-coincidencias] [--no-existe KEY] [--state PATH] [--root DIR]
#                     [--fecha YYYY-MM-DD] [--json]
#   jira-flow.py alta-confirmar --ledger <tasks.md> --unidad <T-XX|fase-N> --issue KEY
#                     [--state PATH] [--root DIR] [--json]
# Exit 0 con `accion` (existe · crear · reconciliar · reconfirmar · adoptada · decidir) · 2 error
# de uso, estado ilegible, etiqueta inválida o intención no anotable (entonces no hay `crear`).

_UNIDAD_RE = re.compile(r"^(?:T-\d+|fase-\d+)$")
_FASE_TITULO_RE = re.compile(r"^##[ \t]+Fase[ \t]+(\d+)\b[ \t]*(?:[—–:-][ \t]*)?(.*)$")
_CLAVE_ISSUE_RE = re.compile(r"^[A-Z][A-Z0-9_]*-\d+$")
_ETIQUETA_RE = re.compile(r"^ca-alta-[0-9a-f]{12}$")
# La búsqueda de Jira indexa con retraso: un issue creado justo antes del corte puede no salir aún.
# Una búsqueda vacía solo permite recrear si otra, al menos estos segundos después, también lo está.
_ESPERA_INDEXACION_S = 60


def _normalizar_unidad(unidad):
    """`fase-01` y `fase-1` son la misma fase: sin ceros a la izquierda, una sola label y una sola
    clave del manifiesto. `T-XX` se deja tal cual (es el id literal del ledger)."""
    return f"fase-{int(unidad[5:])}" if unidad.startswith("fase-") else unidad


def _etiqueta_alta(carpeta, unidad):
    """Label estable por carpeta+unidad: sin espacios (Jira no los admite en labels) y única entre
    iniciativas aunque dos ledgers tengan su propia `T-01`."""
    import hashlib
    return "ca-alta-" + hashlib.sha256(f"{carpeta}|{unidad}".encode("utf-8")).hexdigest()[:12]


def _resumen_alta(texto, unidad):
    """`T-XX · <título>` o `Fase N · <título>`, leído del ledger; None si la unidad no existe."""
    if unidad.startswith("T-"):
        bloque = _bloque_de_tarea(texto, unidad)
        if bloque is None:
            return None
        m = re.match(r"###\s+T-\d+\s*(?:[—–:-]\s*)?(.*)", bloque.strip().splitlines()[0])
        titulo = re.sub(r"\*\*(.+?)\*\*", r"\1", m.group(1) if m else "").strip()
        return f"{unidad} · {titulo}" if titulo else unidad
    numero = unidad.split("-", 1)[1]
    for ln in sin_vallas(texto.lstrip("﻿")).splitlines():
        m = _FASE_TITULO_RE.match(ln.strip())
        if m and int(m.group(1)) == int(numero):
            titulo = m.group(2).strip()
            return f"Fase {int(numero)} · {titulo}" if titulo else f"Fase {int(numero)}"
    return None


def _contexto_alta(args):
    """(contexto, plan_desactivado, errores, exit) común a `alta` y `alta-confirmar`. No lee el
    manifiesto: eso ocurre bajo el cerrojo, en `_transaccion`."""
    unidad = (args.unidad or "").strip()
    if not _UNIDAD_RE.match(unidad):
        return None, None, [f"`--unidad` debe ser `T-XX` o `fase-N`, no `{unidad}`"], 2
    unidad = _normalizar_unidad(unidad)
    with open(args.ledger, encoding="utf-8", errors="replace") as f:
        texto = f.read()
    resumen = _resumen_alta(texto, unidad)
    if resumen is None:
        return None, None, [f"la unidad `{unidad}` no existe en {args.ledger}"], 2
    root = args.root or os.getcwd()
    activo, cfg_path, motivo = _jira_activo(root, search_parents=args.root is None)
    if not activo:
        return None, {"unidad": unidad, "jira": "desactivado", "ops": [],
                      "avisos": [f"Jira desactivado: {motivo} — no se crea ni se anota nada"]}, [], 0
    try:   # el título viaja a Jira y al manifiesto: pasa por el mismo redactor que los comentarios
        redactar = _kit_compartido("redact.py").redactar
    except _EstadoError:
        return None, None, ["redactor no disponible: no se genera una publicacion externa"], 2
    carpeta = os.path.basename(os.path.dirname(os.path.abspath(args.ledger)))
    return {"unidad": unidad, "resumen": redactar(resumen), "redactar": redactar,
            "carpeta": carpeta, "state_path": _resolver_estado(args, cfg_path),
            "fecha": args.fecha or datetime.date.today().isoformat()}, None, [], 0


def _sin_intencion(ctx, accion):
    return (f"`{ctx['unidad']}` no tiene una intención de alta pendiente: no hay nada que {accion} "
            f"— ejecuta antes `jira-flow.py alta --unidad {ctx['unidad']}`")


def _entrada_de_unidad(estado, ctx):
    """(entrada, error): `tasks[<unidad>]` del manifiesto, creada si falta."""
    tareas = estado.setdefault("tasks", {})
    if not isinstance(tareas, dict) or not all(isinstance(t, dict) for t in tareas.values()):
        return None, f"estado `{ctx['state_path']}`: `tasks` no es un objeto de objetos; no se crea nada"
    return tareas.setdefault(ctx["unidad"], {}), None


def _en_transaccion(ctx, decidir):
    """Corre `decidir(estado)` bajo el cerrojo del manifiesto. Un fallo de E/S o un estado ilegible
    es exit 2 sin `crear`: sin la intención anotada, un corte dejaría un alta imposible de reconciliar."""
    try:
        return _transaccion(ctx["state_path"], decidir)
    except _EstadoError as e:
        return None, [f"no se pudo leer ni anotar la intención de alta en `{ctx['state_path']}` ({e}): "
                      f"no se crea nada — repara o restaura el manifiesto antes del alta"], 2


def _instante(valor):
    """`AAAA-MM-DDTHH:MM:SSZ` → datetime UTC, o None si falta o no se entiende."""
    try:
        return datetime.datetime.strptime(str(valor), "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=datetime.timezone.utc)
    except ValueError:
        return None


def _buscar_op(ctx, etiqueta, resumen, **extra):
    return dict({"tipo": "buscar", "jql": f'labels = "{etiqueta}" ORDER BY created ASC',
                 "resumen": ctx["redactar"](str(resumen))}, **extra)


def planificar_alta(args):
    """Plan del alta de UNA unidad. Exit 0 con `accion` ∈ existe · crear · reconciliar ·
    reconfirmar · adoptada · decidir; 2 ante error de uso, estado ilegible, etiqueta inválida o si
    la intención no se puede anotar (entonces NO hay `crear`)."""
    opciones = [n for n, v in (("--encontrados", args.encontrados is not None),
                               ("--sin-coincidencias", args.sin_coincidencias),
                               ("--no-existe", args.no_existe is not None)) if v]
    if len(opciones) > 1:
        return None, [f"{' y '.join(opciones)} se excluyen"], 2
    claves = None
    if args.encontrados is not None:
        claves = [c.strip() for c in args.encontrados.split(",") if c.strip()]
        malas = [c for c in claves if not _CLAVE_ISSUE_RE.match(c)]
        if malas or not claves:
            return None, [f"`--encontrados` espera claves Jira (`PROJ-123`), no {malas or 'nada'}; "
                          f"sin resultados usa `--sin-coincidencias`"], 2
        claves = list(dict.fromkeys(claves))
    if args.no_existe is not None and not _CLAVE_ISSUE_RE.match(args.no_existe.strip()):
        return None, [f"`--no-existe` espera una clave Jira (`PROJ-123`), no `{args.no_existe}`"], 2
    ctx, desactivado, errores, code = _contexto_alta(args)
    if ctx is None:
        return desactivado, errores, code
    return _en_transaccion(ctx, lambda estado: _decidir_alta(ctx, args, claves, estado))


def _decidir_alta(ctx, args, claves, estado):
    """((resultado, errores, exit), escribir): la decisión del alta sobre el manifiesto ya leído
    bajo el cerrojo. Solo se escribe si `escribir` es True y nada se devuelve antes de escribir."""
    entrada, error = _entrada_de_unidad(estado, ctx)
    if error:
        return (None, [error], 2), False
    unidad = ctx["unidad"]
    intencion = entrada.get("alta") if isinstance(entrada.get("alta"), dict) else None
    reconciliando = claves is not None or args.sin_coincidencias
    base = {"unidad": unidad, "jira": "activado", "resumen": ctx["resumen"], "ops": [], "avisos": []}
    recreando = False

    if args.no_existe is not None:   # el issue mapeado se borró en Jira: se retira y se recrea
        borrada = args.no_existe.strip()
        if entrada.get("issueKey") != borrada:
            actual = entrada.get("issueKey")
            return (None, [f"`{unidad}` " + (f"está mapeada a `{actual}`, no a `{borrada}`" if actual
                                             else "no tiene `issueKey` en el manifiesto")
                           + ": `--no-existe` solo retira la clave mapeada, tras comprobar con "
                             "`getJiraIssue` que ese issue ya no existe"], 2), False
        entrada.pop("issueKey")
        previos = entrada.get("borrados") if isinstance(entrada.get("borrados"), list) else []
        entrada["borrados"] = previos + [borrada]
        intencion, recreando = None, True
    elif entrada.get("issueKey"):
        if reconciliando:
            return (None, [f"`{unidad}` ya tiene `{entrada['issueKey']}` en el manifiesto: no hay "
                           f"nada que reconciliar"], 2), False
        return (dict(base, accion="existe", issueKey=entrada["issueKey"], avisos=[
            f"comprueba con `getJiraIssue` que sigue existiendo; no se crea otro. Si Jira responde "
            f"que no existe (borrado), recréalo con `alta --unidad {unidad} --no-existe "
            f"{entrada['issueKey']}`"]), [], 0), False
    if reconciliando and (intencion is None or intencion.get("estado") != "pendiente"):
        return (None, [_sin_intencion(ctx, "reconciliar")], 2), False

    esperada = _etiqueta_alta(ctx["carpeta"], unidad)
    etiqueta = intencion.get("etiqueta") if intencion else esperada
    if not isinstance(etiqueta, str) or not _ETIQUETA_RE.match(etiqueta):
        return (None, [f"la etiqueta de la intención de `{unidad}` en el manifiesto no tiene el formato "
                       f"`ca-alta-<12 hex>` (¿editada a mano?): no se usa en la JQL ni en las labels — "
                       f"corrígela (la de esta unidad es `{esperada}`) y repite"], 2), False
    base["etiquetaIdempotencia"] = etiqueta
    resumen_intencion = intencion.get("resumen", ctx["resumen"]) if intencion else ctx["resumen"]

    if intencion and not reconciliando:   # alta incierta: primero buscar, nunca crear a ciegas
        return (dict(base, accion="reconciliar", ops=[_buscar_op(ctx, etiqueta, resumen_intencion,
            instruccion=(f"`searchJiraIssuesUsingJql` con esta JQL y repite `alta --unidad {unidad}` "
                         f"con `--encontrados KEY[,KEY…]` (todas las claves que devuelva: manda la "
                         f"label; el resumen es solo informativo, el issue pudo renombrarse) o "
                         f"`--sin-coincidencias`"))],
            avisos=[f"un alta anterior de `{unidad}` ({intencion.get('fecha', '?')}) no se "
                    f"confirmó: pudo llegar a Jira, se reconcilia antes de crear"]), [], 0), False

    if args.sin_coincidencias:   # una búsqueda vacía justo tras el corte no prueba que no exista
        ahora = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
        primera = _instante(intencion.get("primeraBusquedaVacia"))
        if primera is None or primera > ahora:
            intencion["primeraBusquedaVacia"] = ahora.strftime("%Y-%m-%dT%H:%M:%SZ")
            espera, escribir = _ESPERA_INDEXACION_S, True
        else:
            espera, escribir = _ESPERA_INDEXACION_S - int((ahora - primera).total_seconds()), False
        if espera > 0:
            return (dict(base, accion="reconfirmar", ops=[_buscar_op(ctx, etiqueta, resumen_intencion,
                esperarSegundos=espera,
                instruccion=(f"Jira indexa la búsqueda con retraso y el issue creado justo antes del "
                             f"corte puede no salir aún: espera {espera} s, repite esta JQL y vuelve "
                             f"con `alta --unidad {unidad} --encontrados KEY[,KEY…]` o "
                             f"`--sin-coincidencias`; solo otra búsqueda vacía tras la espera "
                             f"permite recrear"))]), [], 0), escribir

    if claves is not None:
        if len(claves) > 1:
            return (dict(base, accion="decidir", requiereDecision=True, candidatos=claves,
                         avisos=[f"varios issues llevan `{etiqueta}`: elige el bueno y regístralo con "
                                 f"`alta-confirmar --issue KEY`; el resto son duplicados a cerrar a "
                                 f"mano"]), [], 0), False
        entrada.pop("alta", None)
        entrada["issueKey"] = claves[0]
        return (dict(base, accion="adoptada", issueKey=claves[0]), [], 0), True

    # crear (primera vez, recreación de un borrado, o reintento tras dos búsquedas vacías): la
    # intención se anota ANTES de devolver la op; si no se puede escribir, `_transaccion` falla.
    intentos = (intencion or {}).get("intentos", 0)
    entrada["alta"] = {"estado": "pendiente", "etiqueta": etiqueta, "resumen": ctx["resumen"],
                       "fecha": ctx["fecha"], "intentos": (intentos if isinstance(intentos, int) else 0) + 1}
    return (dict(base, accion="crear", reintento=intencion is not None or recreando, ops=[{
        "tipo": "crear", "unidad": unidad, "summary": ctx["resumen"],
        "labels": ["roadmap", ctx["carpeta"], etiqueta],
        "instruccion": (f"`createJiraIssue` con este summary y estas labels (más descripción, padre y "
                        f"assignee del Paso 5); con la clave devuelta, `alta-confirmar --unidad "
                        f"{unidad} --issue KEY`")}],
        confirmar=[sys.executable, os.path.join(HERE, "jira-flow.py"), "alta-confirmar", "--ledger",
                   os.path.abspath(args.ledger), "--unidad", unidad, "--state",
                   os.path.abspath(ctx["state_path"]), "--issue", "<KEY>"]), [], 0), True


def confirmar_alta(args):
    """Recibo del alta: registra `issueKey` y retira la intención. Idempotente con la misma clave;
    otra clave distinta de la ya registrada es error (no se pisa un mapeo)."""
    clave = (args.issue or "").strip()
    if not _CLAVE_ISSUE_RE.match(clave):
        return None, [f"`--issue` espera una clave Jira (`PROJ-123`), no `{clave}`"], 2
    ctx, desactivado, errores, code = _contexto_alta(args)
    if ctx is None:
        return desactivado, errores, code

    def decidir(estado):
        entrada, error = _entrada_de_unidad(estado, ctx)
        if error:
            return (None, [error], 2), False
        if entrada.get("issueKey"):
            if entrada["issueKey"] == clave:
                return ({"unidad": ctx["unidad"], "issueKey": clave, "yaConfirmado": True}, [], 0), False
            return (None, [f"`{ctx['unidad']}` ya está mapeada a `{entrada['issueKey']}`: no se pisa "
                           f"con `{clave}`"], 2), False
        if not (isinstance(entrada.get("alta"), dict) and entrada["alta"].get("estado") == "pendiente"):
            return (None, [_sin_intencion(ctx, "confirmar")], 2), False
        entrada.pop("alta")
        entrada["issueKey"] = clave
        return ({"unidad": ctx["unidad"], "issueKey": clave, "yaConfirmado": False}, [], 0), True
    return _en_transaccion(ctx, decidir)


def _transicion_op(issue_key, logico):
    """Op de transición con el destino LÓGICO (`en-curso` · `reabrir` · `done`) y la regla GOT-004
    para resolverlo: la categoría se descubre con `getTransitionsForJiraIssue`, nunca por el nombre
    de la transición ni por un id fijo (un "Done" puede apuntar a un estado localizado)."""
    cat = "done" if logico == "done" else "indeterminate"
    extra = ("; sáltala si el issue ya está en curso" if logico == "en-curso" else
             "; el issue vuelve a En curso mientras el implementer corrige" if logico == "reabrir"
             else "")
    return {"tipo": "transicion", "issueKey": issue_key, "objetivo_logico": logico,
           "objetivo_statuscategory": cat,
           "regla": f'GOT-004: descubre la transición por to.statusCategory.key == "{cat}", nunca '
                    f'por nombre ni id fijo{extra}'}


def _worklog_op(issue_key, tid, kind, intento, horas):
    """Op de worklog: el COMANDO de `worklog.py` ya compuesto… solo si hay issueKey.

    Sin issue resuelto NO se emite comando: `worklog.py` acepta `--issue "<issueKey>"` como si fuera
    una clave real y devuelve exit 0, así que un comando con el placeholder parecía listo para
    ejecutar y grababa estado bajo una clave inventada. Ahora la op sale marcada
    `pendiente: "issueKey"` / `requiereIssue: true`, con la instrucción de qué hacer (T-fix1)."""
    if not issue_key:
        return {"tipo": "worklog", "issueKey": None, "pendiente": "issueKey", "requiereIssue": True,
               "task": tid, "kind": kind, "intento": intento,
               "horas": {k: v for k, v in horas.items() if v is not None},
               "instruccion": f"NO ejecutable todavía: {tid} no está mapeada a ningún issue. Vuelca "
                              f"el plan a Jira (jira-sync Paso 5) y repite este evento; entonces la "
                              f"op traerá el comando de `worklog.py` con `--issue <KEY>` ya puesto."}
    wl = os.path.join(HERE, "worklog.py")
    cmd = [sys.executable, wl, "plan", "--task", tid, "--issue", issue_key, "--kind", kind]
    tiene_ia = horas.get("ia_real") is not None or horas.get("ia_est") is not None
    campos = [("--ia-real", horas.get("ia_real")), ("--ia-est", horas.get("ia_est")),
             ("--sup-real", horas.get("sup_real")), ("--sup-est", horas.get("sup_est"))]
    if not tiene_ia:   # worklog.py solo mira humano cuando NO hay IA (tarea puramente humana)
        campos += [("--human-real", horas.get("hum_real")), ("--human-est", horas.get("hum_est"))]
    for flag, val in campos:
        if val is not None:
            cmd += [flag, str(val)]
    if intento is not None:
        cmd += ["--attempt", str(intento)]
    return {"tipo": "worklog", "issueKey": issue_key,
           "comando": cmd,
           "nota": "sin --apply: previsualiza (revisa requiereDecision); repite con --apply al confirmar"}


# ------------------------------------------------------------------ CLI

def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["plan", "confirmar", "alta", "alta-confirmar"])
    ap.add_argument("--ledger", required=True)
    ap.add_argument("--event", choices=EVENTOS)
    ap.add_argument("--actor", choices=sorted(ROL))
    ap.add_argument("--task")
    ap.add_argument("--clave", help="`confirmar`: la `claveIdempotencia` del plan ya publicado")
    ap.add_argument("--comentario-id", dest="comentario_id",
                    help="`confirmar`: id del comentario que devolvió Jira (recibo)")
    ap.add_argument("--batch", action="store_true")
    ap.add_argument("--intento", type=int)
    ap.add_argument("--issue")
    ap.add_argument("--state")
    ap.add_argument("--root", help="raíz exacta de `.claude/jira.json`; sin --root se busca desde cwd hacia arriba")
    ap.add_argument("--force", action="store_true",
                    help="repite un evento ya publicado (salta la idempotencia)")
    ap.add_argument("--qa-verde", action="store_true", dest="qa_verde",
                    help="obligatorio en `aprobado`: declara que `qa-gate.py` dio exit 0. El "
                         "orquestador solo lo pasa tras LEER ese exit 0, nunca por impresión")
    ap.add_argument("--resumen")
    ap.add_argument("--evidencia")
    ap.add_argument("--fecha")
    ap.add_argument("--ia-real", type=float, dest="ia_real")
    ap.add_argument("--ia-est", type=float, dest="ia_est")
    ap.add_argument("--sup-real", type=float, dest="sup_real")
    ap.add_argument("--sup-est", type=float, dest="sup_est")
    ap.add_argument("--unidad", help="`alta`/`alta-confirmar`: `T-XX` (modo tarea) o `fase-N` (modo fase)")
    ap.add_argument("--encontrados",
                    help="`alta`: claves que devolvió la búsqueda JQL de la reconciliación (KEY[,KEY…])")
    ap.add_argument("--sin-coincidencias", action="store_true", dest="sin_coincidencias",
                    help="`alta`: la búsqueda JQL de la reconciliación no devolvió ningún issue "
                         "(hace falta otra tras la espera de indexación antes de recrear)")
    ap.add_argument("--no-existe", dest="no_existe",
                    help="`alta`: `getJiraIssue` dice que el issue mapeado ya no existe; retira esa "
                         "clave y vuelve a `crear`")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.cmd in ("alta", "alta-confirmar"):
        if not args.unidad:
            ap.error(f"`{args.cmd}` exige --unidad")
        if args.cmd == "alta-confirmar" and not args.issue:
            ap.error("`alta-confirmar` exige --issue")
        if not os.path.isfile(args.ledger):
            errores, code = [f"no existe el ledger {args.ledger}"], 2
        else:
            resultado, errores, code = (planificar_alta if args.cmd == "alta" else confirmar_alta)(args)
        if code != 0:
            print(json.dumps({"error": errores, "ops": []}, ensure_ascii=False) if args.json
                  else "\n".join(f"jira-flow: {e}" for e in errores),
                  file=sys.stdout if args.json else sys.stderr)
            return code
        if args.json:
            print(json.dumps(resultado, ensure_ascii=False, indent=2))
        else:
            print(f"jira-flow: {args.cmd} {resultado['unidad']} · "
                  f"{resultado.get('accion') or resultado.get('jira') or 'confirmado'}"
                  + (f" · {resultado['issueKey']}" if resultado.get("issueKey") else ""))
            for op in resultado.get("ops", []):
                print(f"  - {op['tipo']}: {op.get('jql') or op.get('summary')}")
            for a in resultado.get("avisos", []):
                print(f"  ⚠️  {a}")
        return 0

    if args.cmd == "confirmar":
        if not args.clave:
            ap.error("`confirmar` exige --clave")
        recibo, errores, code = confirmar(args)
        if code != 0:
            print(json.dumps({"error": errores}, ensure_ascii=False) if args.json
                  else "\n".join(f"jira-flow: {e}" for e in errores), file=sys.stdout if args.json else sys.stderr)
            return code
        print(json.dumps(recibo, ensure_ascii=False, indent=2) if args.json
              else f"jira-flow: `{recibo['clave']}` confirmado como publicado")
        return 0
    faltan = [f"--{n}" for n in ("event", "actor", "task") if getattr(args, n) is None]
    if faltan:
        ap.error("`plan` exige " + ", ".join(faltan))

    if not os.path.isfile(args.ledger):
        print(json.dumps({"error": f"no existe el ledger {args.ledger}", "ops": []}), file=sys.stderr)
        return 2
    # `revision`/`gaps` exigen `--intento` (lo valida construir_plan, con la razón); en los eventos
    # de qa el intento es solo el rótulo del comentario, así que ahí sí cae a 1.
    if args.event in EVENTOS_CON_INTENTO and args.intento is None \
            and args.event not in EVENTOS_INTENTO_OBLIGATORIO:
        args.intento = 1

    plan, avisos, code = construir_plan(args)
    if code != 0:
        if args.json:
            print(json.dumps({"error": avisos, "ops": []}, ensure_ascii=False))
        else:
            for a in avisos:
                print(f"jira-flow: {a}", file=sys.stderr)
        return code

    if args.json:
        print(json.dumps(plan, ensure_ascii=False, indent=2))
    else:
        estado = ("jira desactivado" if plan.get("jira") == "desactivado"
                  else "ya realizado" if plan.get("yaRealizado") else f"{len(plan['ops'])} op(s)")
        print(f"jira-flow: evento «{plan['evento']}» · actor {plan['actor']} ({plan['rol']}) · "
             f"{', '.join(plan['tareas'])} · issue {plan['issueKey'] or '(sin resolver)'} · "
             f"{estado}")
        for op in plan["ops"]:
            print(f"  - {op['tipo']}" + (f" → {op.get('objetivo_logico')} "
                                         f"({op.get('objetivo_statuscategory')})"
                                         if op["tipo"] == "transicion" else "")
                  + (" · PENDIENTE de issueKey" if op.get("requiereIssue") else ""))
        for a in plan["avisos"]:
            print(f"  ⚠️  {a}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
