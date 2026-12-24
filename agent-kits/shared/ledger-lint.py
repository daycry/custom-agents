#!/usr/bin/env python3
"""
ledger-lint.py — validación MECÁNICA del ledger canónico `tasks.md`
(agent-kits/shared: lo invocan implementer (DoD), qa (P1), /dev-cycle (puertas)
y el hook PostToolUse en modo aviso).

ERRORES (exit 1, incoherencias duras):
  - Estado inválido (vocabulario: borrador · en-progreso · en-revision ·
    completado · cancelado).
  - IDs de tarea `T-XX` duplicados.
  - Tarea `completado` con criterios de aceptación sin marcar (`- [ ]`).
  - Tabla de resumen que no cuadra con las tareas (completadas/total por fase).
  - Campo OPCIONAL `- **Cerrada**: AAAA-MM-DD` (fecha en que se marcó `completado` la tarea; lo escribe
    quien la cierra, como `Changelog`) vacío, con formato inválido o anterior a la creación del ledger
    (`creado:` del frontmatter o fila `| **Fecha** |`): la línea lleva `fichero:línea`. Sin el campo, nada.
  - Con `verificacion: obligatoria` en el frontmatter: tarea sin campo `- **Verificación**:` o con
    el campo VACÍO (plan-and-diet T-02 — sin verificación ejecutable la tarea no está bien definida).
    Formas aceptadas (T-fix1): en línea `- **Verificación**: cmd → res · cmd2 → res2`, sub-lista
    (`- **Verificación**:` + ítems `  - cmd → res` indentados debajo) y la variante ya ejecutada
    `- **Verificación** (ejecutada <fecha> — salida: …): cmd → res` (el paréntesis se parsea aparte;
    `parse_verificacion()` es importable — lo reutiliza `task-brief.py`).

AVISOS (no rompen; formato/legacy):
  - Falta el banner de ledger canónico.
  - Falta la tabla «Resumen de progreso».
  - Tarea sin campo Estado o sin bloque de criterios.
  - Tarea sin `Verificación` cuando el ledger NO declara `verificacion: obligatoria` pero ya usa el
    campo en otras tareas (adopción parcial) o declara `verificacion:` con otro valor. Un ledger
    legacy sin la clave y sin ningún `Verificación` no recibe aviso (los ledgers previos validan
    idéntico).
  - Tarea sin `- **Changelog**:` (resumen del cambio para el CHANGELOG, skill `changelog-sync`)
    cuando el ledger ya usa el campo en otra tarea — adopción PARCIAL. El campo es **opcional por
    diseño**: un ledger que no lo usa en ninguna tarea no recibe aviso (los ledgers previos validan
    idéntico) y el empuje para escribirlo lo da `changelog-sync.py --check`, no este linter. Nunca
    es incoherencia dura. El TOPE de longitud vive solo en `changelog-sync.py` (`RESUMEN_MAX`), que
    es quien renderiza: aquí no se duplica la constante.
  - Campo `- **Changelog**:` VACÍO, o que ES todavía el placeholder `{{…}}` de la plantilla: en los
    dos casos `changelog-sync` degrada el bullet al título, así que el campo no está escrito. Un
    `{{…}}` CITADO (entre acentos graves, o dentro de una frase que dice algo más) sí está escrito
    y se publica: el criterio es «el campo ES el placeholder», no «lo menciona».
  - Ledger de más de `UMBRAL_TAMANO_BYTES` (60.000 bytes por defecto, `--umbral-bytes N` lo cambia;
    plugin-audit-2 T-14: freno de TOKENS, muy por debajo del tope de lectura acotada de 256 KiB de
    `local-read.py`): el aviso da el comando `ledger-archive.py <carpeta> --apply`, que traslada la
    historia cerrada a `execution-history.md` conservando los bytes con su SHA.
  - `Verificación` de más de `VERIFICACION_MAX` caracteres: narrativa acumulada, no un
    `comando → resultado` vigente (`ledger-archive.py` la recorta con el mismo umbral).

Uso:
  python3 ledger-lint.py <ruta/a/tasks.md> [--warn-only] [--umbral-bytes N]
  --warn-only: imprime todo como aviso y SIEMPRE exit 0 (modo hook).
  --umbral-bytes N: tamaño a partir del cual avisa de archivar (por defecto UMBRAL_TAMANO_BYTES).
  python3 ledger-lint.py <tasks.md> --decisiones: JSON con la decisión de revisión de cada tarea
    (lector único `decision_revision`, T-14 de auditoria-astra).
  python3 ledger-lint.py --migracion-revisiones <tasks.md>...: comparación en seco, tarea por tarea,
    de la aprobación antigua y la nueva; exit 1 si alguna tarea pasaría a aprobada sin evidencia.

Como módulo: `parse_ledger(text)` expone el parser estructural (fases, tareas, estados,
horas IA) sin efectos secundarios — lo reutiliza `progress-report.py` (live-visibility).
"""
import argparse
import datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sys

# Consola Windows (cp1252) o tuberías: reconfigurar ANTES de leer o imprimir nada (GOT-005).
for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001 — sin reconfigure, ya leído o None (capsys, pythonw)

ESTADOS = {"borrador", "en-progreso", "en-revision", "completado", "cancelado"}

# Tamaño del ledger: el tope de lectura acotada es `MAX_BYTES` de `local-read.py` (256 KiB; lo usan
# la retoma `progress-report.py resume` y `plan-review.py`). El aviso salta mucho antes, por TOKENS
# (plugin-audit-2 T-14): a 60.000 bytes una lectura ya cuesta ≈15 K tokens; antes avisaba a 183.500
# (≈45 K). El aviso da el comando que archiva la historia cerrada.
TOPE_LECTURA_BYTES = 256 * 1024
UMBRAL_TAMANO_BYTES = 60_000           # freno de tokens; configurable con --umbral-bytes
VERIFICACION_MAX = 2000                # caracteres de `Verificación` antes de avisar / recortar
# --8<-- norm_estado — REPLICADO LITERAL en agent-kits/shared/ledger-lint.py y
# skills/changelog-sync/scripts/changelog-sync.py (su paquete viaja sin este kit); declarado en copias.json.
# Quita emojis y decoración al comparar estados: "completado ✅" → "completado"
def norm_estado(s):
    s = re.sub(r"[\s_]+", "-", s.strip().lower())   # "En Progreso" → "en-progreso"
    return re.sub(r"[^a-z\-]", "", s).strip("-")    # "en-progreso 🚧" → "en-progreso"
# --8<-- fin norm_estado


# `- **Verificación**: …` · `- **Verificación** (ejecutada … — salida: …): …` (paréntesis con un nivel de
# anidamiento, consumido ANTES de los dos puntos: la salida grabada no se confunde con el comando)
VERIF_RE = re.compile(
    r"^\s*-\s*\*\*Verificaci[oó]n\*\*\s*(?P<paren>\((?:[^()]|\([^()]*\))*\))?\s*:\s*(?P<inline>.*)$", re.I)
_SUBITEM_RE = re.compile(r"^\s+[-*]\s+(.*\S)\s*$")
# `- **Changelog**: …` — resumen del cambio que consume la skill `changelog-sync` (opcional).
# FUENTE ÚNICA del criterio de este campo: `skills/changelog-sync/scripts/changelog-sync.py` guarda
# una copia LITERAL de esta cadena (su paquete portable viaja sin este kit) y su suite compara las
# dos byte a byte. Antes cada uno tenía su criterio —aquí `^\s*-\s*` (indentación y espaciado
# libres), allí `^- ` exacto—, así que un `-  **Changelog**: …` con dos espacios pasaba este linter
# y el generador lo descartaba en silencio, devolviendo el bullet a la `Descripción` cruda.
# `[^\S\n]*` y no `\s*`: usado con `re.M` sobre un bloque de varias líneas, `\s*` se come el salto
# de línea y un campo VACÍO captura la línea siguiente entera.
CHANGELOG_FIELD_PATTERN = \
    r"^[^\S\n]*-[^\S\n]*\*\*Changelog\*\*[^\S\n]*:[^\S\n]*(?P<txt>.*)$"
CHANGELOG_RE = re.compile(CHANGELOG_FIELD_PATTERN, re.I)
# `- **Cerrada**: AAAA-MM-DD` — fecha en que se marcó `completado` la tarea (OPCIONAL, mismo patrón que
# `Changelog`: la escribe quien CIERRA la tarea). La lee `ledger-view.py` (burndown del panel) y este
# linter valida SOLO su formato y que no sea anterior a la fecha de creación del ledger; un ledger que no la
# usa valida idéntico. Mismo `[^\S\n]*` que `CHANGELOG_FIELD_PATTERN` (un campo vacío no captura la línea
# siguiente).
CERRADA_FIELD_PATTERN = \
    r"^[^\S\n]*-[^\S\n]*\*\*Cerrada\*\*[^\S\n]*:[^\S\n]*(?P<txt>.*)$"
CERRADA_FECHA_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# `- **Bloqueada**: <fecha AAAA-MM-DD> · <motivo> · <quién la desbloquea>` — OPCIONAL: por qué no avanza una tarea
# abierta. No es un estado ni decide ninguna puerta. `bloqueo()` es su único analizador (linter, ledger-view, progreso).
BLOQUEADA_RE = re.compile(r"^[^\S\n]*-[^\S\n]*\*\*Bloqueada\*\*[^\S\n]*:[^\S\n]*(?P<txt>.*)$", re.I)
BLOQUEADA_FORMA = "<fecha AAAA-MM-DD> · <motivo> · <quién la desbloquea>"
_NOTAS_RE = re.compile(r"^[^\S\n]*(?P<vineta>-[^\S\n]*)?\*\*Notas\*\*[^\S\n]*:[^\S\n]*(?P<txt>.*)$", re.I)
# --- Criterios que `changelog-sync.py` REPLICA LITERAL (su paquete portable viaja sin este kit).
# La suite compara las tres cadenas byte a byte y enfrenta los dos PARSERS sobre bloques de ledger
# COMPLETOS (con `Verificación` + sub-lista, `### Fase`, valla de código y cola tras la última
# tarea), no dos regex sobre una línea suelta: el test del intento 1 comparaba las regex, y por eso
# no cazó que un `- **Changelog**:` indentado bajo `- **Verificación**:` lo publicaba el generador
# y este linter lo daba por ausente (el bug del intento 1 con los papeles invertidos).
#
# (a) Valla de código: un `## Ejemplo` citado dentro de una valla ```markdown NO cierra la tarea.
VALLA_PATTERN = r"^[^\S\n]*(?:`{3,}|~{3,})"
# (b) Campos del bloque de una tarea: una línea que es uno de ellos no es prosa de continuación ni
#     ítem de la sub-lista de `Verificación`.
CAMPO_LEDGER_PATTERN = (r"^[^\S\n]*(?:[-*+][^\S\n]*)?\*\*(?:Changelog|Cerrada|Bloqueada|Descripci[oó]n|Archivos|"
                        r"Estado|Verificaci[oó]n|Tiempo[^*]*|Supervisi[oó]n|Notas|"
                        r"Criterios[^*]*)\*\*")
# (c) Continuación indentada del campo (una persona parte una frase larga en dos líneas): se
#     absorbe, no se pierde en silencio — pero SOLO si es prosa.
CONTINUACION_PATTERN = r"^[ \t]{1,3}(?![-*+>|]\s|\d+[.)]\s|<!--|\|)\S"
_VALLA_RE = re.compile(VALLA_PATTERN)
_CAMPO_LEDGER_RE = re.compile(CAMPO_LEDGER_PATTERN, re.I)
_CONTINUACION_RE = re.compile(CONTINUACION_PATTERN)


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


def es_continuacion(ln):
    """¿`ln` es la continuación indentada (prosa) del campo anterior?"""
    return bool(_CONTINUACION_RE.match(ln)) and not _CAMPO_LEDGER_RE.match(ln)
# Placeholder de plantilla sin sustituir: `{{OPCIONAL, lo rellena quien CIERRA la tarea: …}}` no es
# un resumen escrito. `changelog-sync.py` lo ignora y degrada al título; aquí se avisa.
#
# FUENTE ÚNICA del criterio, igual que `CHANGELOG_FIELD_PATTERN`: `changelog-sync.py` guarda una
# copia LITERAL de `PLACEHOLDER_PATTERN` y replica `es_placeholder()`, y su suite compara las dos
# cadenas byte a byte y las dos FUNCIONES sobre la misma tabla de casos. El criterio es «el campo
# ES el placeholder» (quitando los tramos de código y los bloques `{{…}}` no queda prosa propia),
# NO «el campo menciona un `{{…}}`»: en un repo cuyas plantillas van llenas de `{{…}}`, una CITA
# entre acentos graves es texto humano legítimo y descartarla era pérdida silenciosa.
PLACEHOLDER_PATTERN = r"\{\{.*?\}\}"
_PLACEHOLDER_RE = re.compile(PLACEHOLDER_PATTERN, re.S)
PLACEHOLDER_RELLENO = " \t\n.,;:!?—–·-*_`\"'()[]{}«»"
_RUN_CODIGO_RE = re.compile(r"`+")


def sin_codigo(s):
    """`s` con los tramos entre acentos graves sustituidos por un espacio, emparejando los
    delimitadores por RUNS (regla CommonMark). Réplica del criterio de `changelog-sync.py`
    (`sin_codigo`), comparado por la suite sobre la misma tabla de casos."""
    runs = [(m.start(), m.end()) for m in _RUN_CODIGO_RE.finditer(s)]
    tramos, k = [], 0
    while k < len(runs):
        largo = runs[k][1] - runs[k][0]
        cierre = next((j for j in range(k + 1, len(runs))
                       if runs[j][1] - runs[j][0] == largo), None)
        if cierre is None:
            k += 1
            continue
        tramos.append((runs[k][0], runs[cierre][1]))
        k = cierre + 1
    out, pos = [], 0
    for a, b in tramos:
        out.append(s[pos:a])
        out.append(" ")
        pos = b
    out.append(s[pos:])
    return "".join(out)


def es_placeholder(t):
    """¿El campo NO está escrito porque ES (todavía) el placeholder de la plantilla?"""
    s = (t or "").strip()
    if not s:
        return False
    resto = _PLACEHOLDER_RE.sub(" ", sin_codigo(s))
    return not resto.strip(PLACEHOLDER_RELLENO)

# ---------------------------------------------------------------------------------------------
# Cabecera de una sección de revisión adversarial: FUENTE ÚNICA del criterio de parseo
# [roles-and-jira-flow T-fix1]. La usan `task-brief.py` (inyección de gaps al implementer) y
# `skills/jira-sync/scripts/jira-flow.py` (eventos `revision`/`gaps`). Antes cada uno tenía su
# copia y NO coincidían: jira-flow exigía `:` tras el número de intento y task-brief no, así que
# una cabecera sin `:` daba brief CON gaps y Jira exit 2 sobre el MISMO ledger. Criterio único (el
# laxo): los dos puntos y el resumen son OPCIONALES; grupo 1 = número de intento, grupo 2 = resumen
# (None si no hay). Quien necesite una copia local (paquete portable sin este kit) debe replicar
# este patrón LITERALMENTE — hay test que compara las dos cadenas. Las copias vivas están DECLARADAS
# en `agent-kits/shared/copias.json` (bloque `revision_hdr_pattern`, ADR-016).
REVISION_HDR_PATTERN = \
    r"^##\s+Revisi[oó]n de dos lentes\s*[\u2014\u2013-]\s*intento\s+(\d+)\s*(?::\s*(.*))?$"
REVISION_HDR_RE = re.compile(REVISION_HDR_PATTERN, re.M)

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
_PLUGIN_VERDICT = re.compile(r"^\*\*Veredicto del plugin\*\*: (limpio|gaps)(?: \((T-\d+(?:, T-\d+)*)\))?\r?$", re.M)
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
    for m in REVISION_HDR_RE.finditer(limpio):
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


def filas_pendientes_de_tarea(secciones, tarea, *, efectivas=None):
    """Devuelve el mayor intento que menciona la tarea y sus pendientes en orden del ledger.

    Una sección posterior con intento mayor y veredicto `limpio` supera una fila pendiente
    cuando el alcance de su registro válido contiene todas las tareas de la fila. Las tablas
    manuales aportan pendientes, pero un cierre manual carece del alcance declarado para
    superarlos. Cada fila lleva su sección e intento de origen para que el llamador pueda citarla."""
    if efectivas is None:
        efectivas = _menciones_efectivas(secciones)
    citantes = [s for s, eff in zip(secciones, efectivas) if tarea in eff]
    intento = max((s["intento"] for s in citantes), default=None)
    limpios_posteriores = []
    grupos = []
    for s in reversed(citantes):
        numero = s["intento"]
        registro = s.get("registro")
        if registro is None:
            filas = [(f, tareas_de_fila(f)) for f in s["filas"]
                     if tarea in tareas_de_fila(f) and gap_pendiente(f)]
        else:
            filas = [(_fila_de_hallazgo(h), frozenset(h["tareas"])) for h in registro["hallazgos"]
                     if tarea in h["tareas"] and h["estado"] == "pendiente"]
        grupos.append([dict(f, seccion=s["cabecera"], intento=numero) for f, tareas in filas
                       if not any(n > numero and tareas <= alcance for n, alcance in limpios_posteriores)])
        if (registro is not None and tarea in registro["alcance"] and s.get("veredicto") == "limpio"
                and _problema_de_seccion(s, tarea) is None):
            limpios_posteriores.append((numero, frozenset(registro["alcance"])))
    return intento, [fila for grupo in reversed(grupos) for fila in grupo]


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
    con `seccion` e `intento`) y `motivos`. Lee los pendientes con `filas_pendientes_de_tarea`
    y comprueba la integridad de la traza a partir del último registro válido de la tarea."""
    efectivas = _menciones_efectivas(secciones)
    intento, pendientes = filas_pendientes_de_tarea(secciones, tarea, efectivas=efectivas)
    base = None
    for i, s in enumerate(secciones):
        if s.get("registro") is not None and tarea in s["registro"]["alcance"]:
            base = i
    problemas, completa = [], -1
    for i in range(base or 0, len(secciones)):
        s = secciones[i]
        cita = tarea in efectivas[i]
        if not cita and (efectivas[i] or tarea not in s["alcance_implicito"]):
            continue
        registro = s.get("registro")
        problema = _problema_de_seccion(s, tarea)
        if problema:
            problemas.append((i, problema))
        elif cita and (registro is None or tarea in registro["alcance"]):
            completa = i
    abiertos = [p for p in problemas if p[0] > completa]
    archivo = (archivados or {}).get(tarea)
    aprobado = archivo if archivo and archivo.get("veredicto") == "aprobado" else None
    out = {"tarea": tarea, "resultado": None, "intento": intento,
           "fuente": "registro" if base is not None else ("prosa" if intento is not None else None),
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
    elif intento is not None:
        out["resultado"] = "limpia"
    elif aprobado:
        out.update(resultado="limpia", fuente="archivo", intento=aprobado["intento"])
    return out


# --8<-- fin secciones_revision

# gastar-menos T-01: CICLOS de revision por tarea. El intento numera; el tope de tres se cuenta aparte.
# Una RONDA de una tarea es toda revision que la nombra y no demuestra que salio sin Critical/Important:
# con un hallazgo de esos grados sobre ella, abierta o sin veredicto legible, con una lente que no corrio
# o escrita a mano con gaps. Solo la perdona un cierre que se demuestre POSTERIOR y tenga a la tarea en su
# cabecera: un `limpio` del plugin, o un OK citado si la tarea ya estaba en el tope. El ledger manda: cada
# puntero de lo archivado lleva debajo su `cuenta`, con el sitio que ocupaba la seccion entre todas, las
# tareas a las que suma ronda o deja limpias, y un sello de lo que tenia delante. Con ella el orden es el
# mismo que en vivo, y el historico no hace falta. Un puntero sin `cuenta`, o cuyo sello no casa con el
# ledger, no tiene orden: el historico solo le aporta el cuerpo que casa con su SHA-256 y, sin el, es una
# ronda para lo que nombra.
RONDAS_POR_CICLO = 3
CICLOS_MAX = 3
_OK_CICLO = " — ciclo {}, abierto con OK del usuario: «{}»"
OK_CICLO_RE = re.compile(r" — ciclo [0-9]+, abierto con OK del usuario: «[^«»]*»")
_ARCHIVADO_RE = re.compile(r"^SHA-256 del bloque: `([0-9a-f]{64})`\.\n\n", re.M)
_PUNTERO_SECCION_RE = re.compile(
    r"^- [0-9-]{10} · «(.+)» → \[execution-history\.md\]\(execution-history\.md\) · SHA-256 `([0-9a-f]{64})`")
_CUENTA_RE = re.compile(r"^  - (cuenta ([0-9]+)(?: · rondas ([T0-9, -]+))?(?: · limpias ([T0-9, -]+))?) · `([0-9a-f]{12})`$")
_VEREDICTO_FINAL_RE = re.compile(r"\b(T-[0-9]+) (?:aprobado|cancelado) \(intento ([0-9]+)\)")


def resumen_con_ok(resumen, ciclo, cita):
    return resumen + _OK_CICLO.format(ciclo, cita)


def _punteros_de_revision(texto):
    """[SHA-256, cabecera, veredictos finales, `cuenta` o None] de cada puntero de `## Historial archivado`."""
    out, dentro, ultimo = [], False, None
    for ln in sin_vallas(texto).splitlines():
        if ln.startswith("## "):
            dentro = bool(_HISTORIAL_ARCHIVADO_RE.match(ln))
        if ultimo is not None:
            ultimo[3] = _CUENTA_RE.match(ln)
        marca = _PUNTERO_SECCION_RE.match(ln) if dentro else None
        ultimo = [marca[2], "## " + marca[1], ln[marca.end():], None] if marca else None
        if marca:
            out.append(ultimo)
    return out


def _sello(seccion, sha, cuenta):
    """Ata una `cuenta` a su puntero y a las cabeceras de todas las secciones que van delante."""
    return hashlib.sha256(f"{seccion['delante']} {sha} {cuenta}".encode("utf-8")).hexdigest()[:12]


def linea_de_cuenta(seccion, sha):
    """Linea que `ledger-archive.py` deja bajo el puntero de `seccion` (una viva de `secciones_de_ciclo`)."""
    cuenta = f"cuenta {seccion['orden']}"
    for nombre, efecto in (("rondas", "ronda"), ("limpias", "limpio")):
        if tareas := sorted(t for t in menciones(seccion) if _efecto_en_ciclo(seccion, t) == efecto):
            cuenta += f" · {nombre} {', '.join(tareas)}"
    return f"  - {cuenta} · `{_sello(seccion, sha, cuenta)}`"


def secciones_de_ciclo(texto, historial=None):
    """Secciones de revision vivas, en su orden, y archivadas. `orden` = sitio entre todas ellas, o None si
    no se demuestra. Sin un bloque que case con el SHA-256, `efectos` = {tarea: efecto} sale del puntero, y
    no es `legible` si tampoco vale su `cuenta`. `citas` = {tarea: intento} que nombra cada una."""
    esqueleto = "\n".join(ln for ln in sin_vallas(texto).split("\n")
                          if (ln.startswith("## ") and not REVISION_HDR_RE.match(ln))
                          or _TAREA_LEDGER_RE.match(ln)) + "\n\n"
    historial = (historial or "").replace("\r\n", "\n")
    cortes = [m.start() for m in _HDR_CUALQUIERA_RE.finditer(historial)] + [len(historial) + 1]
    inicios = {}
    for marca in _ARCHIVADO_RE.finditer(historial):
        inicios.setdefault(marca[1], []).append(marca.end())

    def cuerpo(sha):
        # La seccion acaba en la siguiente cabecera `## `, salvo que esa este citada en una valla, con o sin
        # linea en blanco delante: el corte bueno es el que casa con el SHA.
        for inicio in inicios.get(sha, ()):
            k = _bisect_right(cortes, inicio)
            for corte in cortes[k:k + 20]:
                for bloque in (historial[inicio:corte - n] for n in range(3)):
                    if hashlib.sha256(bloque.encode("utf-8")).hexdigest() == sha:
                        return bloque
        return None
    vivas = [dict(s, legible=True, citas=dict.fromkeys(s["ids_cabecera"], s["intento"]))
             for s in secciones_revision(texto)]
    archivadas, sitios = [], {}
    for sha, cabecera, finales, cuenta in _punteros_de_revision(texto):
        bloque = cuerpo(sha)
        for s in secciones_revision(esqueleto + (bloque or cabecera + "\n")):
            s.update(orden=None, legible=bloque is not None, sha=sha, cuenta=cuenta,
                     citas=dict.fromkeys(s["ids_cabecera"], s["intento"]))
            s["citas"].update((t, int(n)) for t, n in _VEREDICTO_FINAL_RE.findall(finales))
            if bloque is None:
                s["efectos"] = dict.fromkeys(s["ids_cabecera"].union(ids_de_tarea(cuenta and cuenta[3] or "")), "ronda")
            archivadas.append(s)
            if cuenta:
                sitios.setdefault(int(cuenta[2]), s)
    # Cada archivada con `cuenta` vuelve a su sitio y las vivas ocupan los demas, en su orden.
    delante, orden, cola = hashlib.sha256(), 0, iter(vivas)
    while (s := sitios.get(orden) or next(cola, None)) is not None:
        s["delante"] = delante.hexdigest()
        cuenta = s.get("cuenta")
        if cuenta is None or _sello(s, s["sha"], cuenta[1]) == cuenta[5]:
            s["orden"] = orden
            if not s["legible"]:
                s["legible"] = True
                s["efectos"] = {t: efecto for n, efecto in ((3, "ronda"), (4, "limpio"))
                                for t in ids_de_tarea(cuenta[n] or "")}
        delante.update((re.sub(r"^#+\s*", "", s["cabecera"]) + "\n").encode("utf-8"))
        orden += 1
    return vivas + archivadas


def _hallazgo_grave(seccion, tarea):
    """La seccion trae un Critical/Important (o un grado ilegible) sobre `tarea`, sin rebatir."""
    registro = seccion.get("registro")
    if registro is not None:
        return any(h["grado"] != "Minor" and h["estado"] != "rebatido" and tarea in h["tareas"]
                   for h in registro["hallazgos"])
    return any(tarea in tareas_de_fila(f) and grado_de_celda(f["grado"])[0] != "minor"
               and not GAP_REBATIDO_RE.search(f["correccion"] + " " + f["evidencia"])
               for f in seccion["filas"])


def _efecto_en_ciclo(seccion, tarea):
    """`limpio`, `ronda` o None (no la nombra, o demuestra que salio sin Critical/Important)."""
    if "efectos" in seccion:
        return seccion["efectos"].get(tarea)
    grave = _hallazgo_grave(seccion, tarea)
    if tarea not in seccion["ids_cabecera"]:
        return "ronda" if grave else None
    problema = _problema_de_seccion(seccion, tarea)
    veredicto = seccion.get("veredicto")
    if veredicto == "limpio" and not problema and not blocking_tasks(seccion, {tarea}):
        return "limpio"
    citadas = seccion.get("gaps_plugin")
    if problema or grave or (veredicto == "gaps" and (not citadas or tarea in citadas)):
        return "ronda"
    return None


def _demuestra_anterior(s, cierre):
    """`s` se escribio antes que `cierre`. Con el sitio de las dos lo dicen el intento y el sitio. Si falta
    alguno, el intento, y solo con una tarea comun en las cabeceras: el writer numera cada una por encima
    de todo lo que ya la nombraba. Una tabla a mano con sitio puede llevar cualquier numero, asi que no se
    demuestra anterior a un cierre sin el."""
    if s["intento"] >= cierre["intento"]:
        return False
    if s["orden"] is not None and cierre["orden"] is not None:
        return s["orden"] < cierre["orden"]
    return bool(s["ids_cabecera"] & cierre["ids_cabecera"]) and bool(
        s["orden"] is None or s.get("abierta") or s.get("veredicto") or s.get("registro"))


def ciclo_de_tarea(secciones, tarea):
    """{"rondas", "ciclos", "ilegibles"}: rondas de `tarea` sin perdonar, OK de ciclo gastados desde su
    ultimo `limpio` y cuantas de esas rondas lo son porque no se pueden leer. `secciones` =
    `secciones_de_ciclo()`."""
    efectos = [(s, _efecto_en_ciclo(s, tarea)) for s in secciones]
    rondas, ciclos, claro = [s for s, efecto in efectos if efecto == "ronda"], 0, True
    for cierre, efecto in sorted(efectos, key=lambda par: par[0]["intento"]):
        limpio = efecto == "limpio"
        if not limpio and not (tarea in cierre["ids_cabecera"] and OK_CICLO_RE.search(cierre["cabecera"])):
            continue
        quedan = [s for s in rondas if not _demuestra_anterior(s, cierre)]
        # Sin orden frente al cierre no se sabe cuantas rondas llevaba la tarea, ni entonces ni en los OK
        # siguientes. Un OK perdona y gasta el ciclo solo si se demuestra que la tarea estaba en el tope: de
        # una ronda ilegible pudo salir limpia.
        claro = (limpio or claro) and all(
            s is cierre or _demuestra_anterior(cierre, s)
            or (None not in (s["orden"], cierre["orden"]) and s["orden"] > cierre["orden"]) for s in quedan)
        if limpio or (claro and len(rondas) - len(quedan) >= RONDAS_POR_CICLO
                      and all(s["legible"] for s in rondas)):
            rondas, ciclos = quedan, 0 if limpio else ciclos + 1
    return {"rondas": len(rondas), "ciclos": ciclos, "ilegibles": sum(not s["legible"] for s in rondas)}


INITIATIVE_FOLDER = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9]+(?:-[a-z0-9]+)*")
TASK_ARTIFACT = re.compile(r"([a-z0-9]+(?:-[a-z0-9]+)*)/(T-[0-9]+)(?:-fix[1-9][0-9]*)?")


def latest_reviews(sections):
    return {task: section for section in sections for task in menciones(section)}


def review_status(section):
    """Machine verdict, with evidence-compatible reads of historical sections."""
    if section.get("veredicto"):
        return section["veredicto"]
    if section.get("abierta"):
        return "abierta"
    if section["filas"] or section.get("veredicto_historico"):
        return "historica"
    return None


def blocking_tasks(section, tasks):
    """Tasks with a pending Critical/Important finding in this section. A section with a
    structured record (T-14) is read from its JSON, never from the generated table."""
    tasks = set(tasks)
    blocked = set(section.get("gaps_plugin", ())) & tasks
    record = section.get("registro")
    if record is not None:
        for finding in record["hallazgos"]:
            if finding["estado"] == "pendiente" and finding["grado"] in ("Critical", "Important"):
                blocked.update(tasks & set(finding["tareas"]))
        return blocked
    for row in section["filas"]:
        if _blocking_severity(row) and gap_pendiente(row):
            blocked.update(tasks & tareas_de_fila(row, tasks))
    return blocked


def _blocking_severity(row):
    """Effective severity after a written reclassification (`X → Y`, `~~X~~ Y`, `Y (reclasificado
    desde X)`). T-14: `Minor → Important` blocks; the literal comparison let it through."""
    return fila_bloqueante(row)


def _review_count_warnings(text, sections):
    """Compare heading totals (digits or words, T-14) for diagnostics, using review order in the
    ledger. A section with a structured record is never read from its heading."""
    later_evidence = set()
    offsets = []
    for section, scope in reversed(list(zip(sections, _menciones_efectivas(sections)))):
        if (not scope or scope - later_evidence) and section.get("recuento_incompleto"):
            offsets.append(section["inicio"])
        if section.get("veredicto") or section.get("veredicto_historico"):
            later_evidence.update(scope)
    if not offsets:
        return
    # `inicio` es un desplazamiento en el texto ORIGINAL (T-40): se cuentan sus saltos, no los de
    # `sin_vallas(text)`, que tiene las mismas líneas pero otras longitudes.
    line, previous = 1, 0
    for offset in reversed(offsets):
        line += text.count("\n", previous, offset)
        yield f"línea {line}: recuento de gaps sin filas legibles suficientes"
        previous = offset


_FILA_NUMERADA_RE = re.compile(r"^\|[ \t]*[0-9]+[ \t]*\|")


def _split_row_warnings(text, sections):
    """Fila `| N | …` de una sección de revisión sin `|` final y con menos de seis celdas: el
    parser la salta en silencio, así que su gap deja de contar (plugin-audit-2 T-40: un veredicto
    escrito en mitad de una fila la partió en dos). Las líneas de valla no cuentan."""
    if not sections:
        return
    lineas = sin_vallas(text).split("\n")
    for section in sections:
        desde = text.count("\n", 0, section["inicio"])
        hasta = desde + text.count("\n", section["inicio"], section["fin"])
        for n, ln in enumerate(lineas[desde:hasta], desde + 1):
            s = ln.strip()
            if _FILA_NUMERADA_RE.match(s) and not s.endswith("|") and len(split_fila_md(s)) < 6:
                yield f"línea {n}: fila de tabla de revisión partida (sin `|` final; el parser no la lee)"


def unverified_fix(section, task):
    """A historical gap table records the correction, without a later review of it."""
    for row in section["filas"]:
        affected = tareas_de_fila(row, {task})
        correction = row["correccion"]
        if (_blocking_severity(row) and task in affected
                and not GAP_REBATIDO_RE.search(correction)
                and _FIX_SIN_VERIFICAR_RE.search(correction)):
            return True
    return False


# T-14: the structured record and the table/totals generated from it live between these two
# lines. `ledger-write.py record` is the only writer; lint warns if the region was edited by hand.
REGISTRO_INICIO = "<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->"
REGISTRO_FIN = "<!-- fin del registro de revisión -->"
# gastar-menos T-02: the table says each state with the word `record` admits. Tables generated before
# used these two others, and stay valid as they are.
_ESTADO_EN_TABLA_ANTERIOR = {"rebatido": "descartado (rebatido)", "deuda": "deuda aceptada"}
_LENTE_LEGIBLE = {"sin-hallazgos": "sin hallazgos", "hallazgos": "con hallazgos",
                  "no-aplica": "no aplica", "no-ejecutada": "no ejecutada", "fallida": "fallida"}


def registro_filas(record, palabras=None):
    """Cells of the generated table, one list of six per finding. `palabras` renames states."""
    rows = []
    for n, finding in enumerate(record["hallazgos"], 1):
        grade = finding["grado"]
        if finding["reclasificado_desde"]:
            grade += f" (reclasificado desde {finding['reclasificado_desde']})"
        correction = (palabras or {}).get(finding["estado"], finding["estado"])
        if finding["correccion"]:
            correction += ": " + finding["correccion"]
        rows.append([str(n), grade, f"{finding['gap']} ({', '.join(finding['origen'])})",
                     ", ".join(finding["tareas"]), correction, finding["evidencia"] or "—"])
    return rows


def render_registro(record, palabras=None):
    """Generated region: fenced JSON, table and totals. Deterministic (sorted keys, LF)."""
    data = json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")).replace("`", "\\u0060")
    lines = [REGISTRO_INICIO, REGISTRO_VALLA, data, "```", ""]
    rows = registro_filas(record, palabras)
    if rows:
        lines += ["| # | Grado | Gap | Tarea | Corrección | Evidencia |", "|---|---|---|---|---|---|"]
        lines += ["| " + " | ".join(cells) + " |" for cells in rows] + [""]
    totals = {grade: sum(f["grado"] == grade for f in record["hallazgos"]) for grade in GRADOS}
    lenses = " · ".join(f"{lens} {_LENTE_LEGIBLE[record['lentes'][lens]]}" for lens in LENTES)
    selection = record["seleccion"]
    marks = " · ".join(f"{lens} {'marcada' if selection[lens]['marcada'] else 'no marcada'}"
                       for lens in _LENTES_SELECCIONABLES)
    per_task = ", ".join(f"{task} {record['resultado'][task].replace('-', ' ')}"
                         for task in record["alcance"])
    lines += [f"Selección (`review-lens-select`, `{selection['rango']}`): {marks}.",
              f"Lentes: {lenses}. Resultado: {totals['Critical']} Critical, "
              f"{totals['Important']} Important, {totals['Minor']} Minor. Por tarea: {per_task}.",
              REGISTRO_FIN]
    return "\n".join(lines) + "\n"


def registro_region(text, section):
    """(start, end) offsets of the generated region inside the section, or None."""
    body = text[section["inicio"]:section["fin"]]
    lines = body.split("\n")
    starts = [i for i, line in enumerate(lines) if line.rstrip() == REGISTRO_INICIO]
    ends = [i for i, line in enumerate(lines) if line.rstrip() == REGISTRO_FIN]
    if len(starts) != 1 or len(ends) != 1 or ends[0] < starts[0]:
        return None
    offset = section["inicio"] + sum(len(line) + 1 for line in lines[:starts[0]])
    length = sum(len(line) + 1 for line in lines[starts[0]:ends[0] + 1])
    return offset, min(offset + length, section["fin"])


def _record_warnings(text, sections):
    for section in sections:
        if "registro_error" in section:
            line, reason = section["registro_error"]
            yield f"línea {line}: registro de revisión no válido ({reason}); la revisión queda indeterminada"
        elif section.get("registro") is not None:
            region = registro_region(text, section)
            if region is None or text[region[0]:region[1]] not in (
                    render_registro(section["registro"], words) for words in (None, _ESTADO_EN_TABLA_ANTERIOR)):
                yield (f"línea {section['registro_linea']}: la tabla o los totales no coinciden con el "
                       f"registro de revisión (editados a mano); la decisión sale del registro")


def decisiones(text, path=None):
    """Per-task review decision through the single reader, in ledger order."""
    sections = secciones_revision(text) if "dos lentes" in text else []
    archived = veredictos_archivados(text, leer_historial(path)) if path else {}
    return [decision_revision(sections, task["id"], archived) for task in parse_ledger(text)["tareas"]]


def _legacy_approval(sections, task, archived):
    """Approval as `jira-flow aprobado` read it before T-14: cited and no pending row, or an
    archived `aprobado` pointer. Used only by the dry-run migration report."""
    attempt, rows = filas_pendientes_de_tarea(sections, task)
    if attempt is None:
        return archived.get(task, {}).get("veredicto") == "aprobado"
    return not rows


def migracion_revisiones(paths):
    """Dry-run comparison, task by task, of the legacy approval and the new decision. Nothing is
    written. Returns (rows, gained): `gained` lists tasks approvable now (clean, nothing pending,
    as `jira-flow aprobado` reads it) that the legacy reading did not approve, unless a structured
    record is the evidence. It must be empty: the migration never recovers an approval."""
    rows, gained = [], []
    for path in paths:
        text = open(path, encoding="utf-8", errors="replace").read()
        sections = secciones_revision(text) if "dos lentes" in text else []
        archived = veredictos_archivados(text, leer_historial(path))
        for task in parse_ledger(text)["tareas"]:
            new = decision_revision(sections, task["id"], archived)
            old = _legacy_approval(sections, task["id"], archived)
            row = {"ledger": path, "tarea": task["id"], "estado": task["estado"],
                   "antes": "aprobable" if old else "no-aprobable", "ahora": new["resultado"],
                   "motivos": new["motivos"]}
            rows.append(row)
            approvable = new["resultado"] == "limpia" and not new["pendientes"]
            if approvable and not old and new["fuente"] != "registro":
                gained.append(row)
    return rows, gained


def ledger_project(path):
    path = Path(path).absolute()
    if (path.name == "tasks.md" and INITIATIVE_FOLDER.fullmatch(path.parent.name)
            and path.parent.parent.name == "roadmap" and path.parents[2].name == "docs"):
        return path.parents[3]


def _closed_measurements(path):
    """One bounded read of the default marker store, only for a canonical ledger."""
    root = ledger_project(path)
    if root is None:
        return set()
    try:
        spec = importlib.util.spec_from_file_location("ledger_local_read", Path(__file__).with_name("local-read.py"))
        reader = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(reader)
        value = reader.read_text(root, ".claude/usage-state.json", max_bytes=TOPE_LECTURA_BYTES)
        if value["status"] != "ok":
            return set()
        state = json.loads(value["text"])
    except (OSError, ValueError, ImportError, RecursionError):
        return set()
    if not isinstance(state, dict):
        return set()
    folder = Path(path).parent.name
    latest = {}
    for order, (key, marker) in enumerate(state.items()):
        match = TASK_ARTIFACT.fullmatch(key)
        if not match or match[1] not in (folder, folder[11:]) or not isinstance(marker, dict):
            continue
        task = match[2]
        start = marker.get("inicio")
        observed = (start if isinstance(start, str) else "", order)
        if task not in latest or observed > latest[task][0]:
            latest[task] = (observed, marker.get("ultimoCierre"))
    return {task for task, (_, closed) in latest.items() if isinstance(closed, str) and closed}

def parse_verificacion(lines, i):
    """Parsea el campo Verificación que EMPIEZA en lines[i]. Devuelve (info, siguiente_i) o (None, i)
    si la línea no es el campo. info = {"items": [str], "ejecutada": str|None, "inline": str}.
    Formas: en línea (ítems separados por ` · `), sub-lista (`  - ítem` indentados justo debajo; termina
    en la primera línea que no sea un ítem indentado) o mezcla de ambas."""
    m = VERIF_RE.match(lines[i])
    if not m:
        return None, i
    paren = m.group("paren")
    inline = m.group("inline").strip()
    items = [s.strip() for s in re.split(r"\s+·\s+", inline) if s.strip()] if inline else []
    j = i + 1
    while j < len(lines):
        ms = _SUBITEM_RE.match(lines[j])
        if not ms or _CAMPO_LEDGER_RE.match(lines[j]):
            # un `  - **Changelog**: …` indentado bajo `- **Verificación**:` es EL CAMPO, no un
            # ítem de la verificación: si esta sub-lista se lo comía, el generador lo publicaba y
            # este linter avisaba de «sin campo Changelog» sobre el MISMO ledger.
            break
        items.append(ms.group(1).strip())
        j += 1
    ejecutada = paren[1:-1].strip() if paren else None
    return {"items": items, "ejecutada": ejecutada, "inline": inline}, j


_TROCEO_TAREA_RE = re.compile(r"^###\s+(T-\d+)\b")
_TROCEO_FIN_RE = re.compile(r"^(##\s|###\s+Fase\b)")


def bloques_de_tarea(text):
    """{T-XX: texto del bloque} con las MISMAS fronteras que `parse_ledger`: desde `### T-XX` hasta la
    siguiente `### T-YY`, `### Fase …` o cabecera `## …`, y con las líneas de dentro de un bloque de
    código vaciadas (`sin_vallas`). Troceo ÚNICO del ledger (auditoría 2026-11-09, H-22/H-23/H-26):
    lo usan `scope-check.py`, `coverage-check.py` y `jira-flow.py` en lugar de su propio `re.split`.
    Una tarea repetida conserva su primer bloque, como el resto de campos."""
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


def _frontmatter_de(lines):
    """Claves planas `clave: valor` del bloque YAML inicial (líneas ya sin vallas)."""
    frontmatter = {}
    if lines and lines[0].strip() == "---":
        for ln in lines[1:]:
            if ln.strip() == "---":
                break
            m = re.match(r"^([A-Za-z_][\w-]*)\s*:\s*(.*)$", ln)
            if m:
                val = m.group(2).split("#", 1)[0].strip()
                frontmatter[m.group(1)] = val
    return frontmatter


def _estado_tabla_de(text):
    m = re.search(r"^\|\s*\*\*Estado\*\*\s*\|[ \t]*([^|\s][^|]*)\|", text, re.M)
    return norm_estado(m.group(1)) if m else None


def estado_ledger(text):
    """Estado del ledger con la MISMA regla que `parse_ledger` (frontmatter `estado:` o, si falta, la
    fila `| **Estado** |`), sin trocear las tareas: lo usan las lecturas de cabecera del arranque
    (H-28, T-13), que solo necesitan saber si la iniciativa está activa."""
    text = text.lstrip("﻿")
    fm = _frontmatter_de(sin_vallas(text).splitlines()).get("estado")
    return norm_estado(fm) if fm else _estado_tabla_de(text)


_FASE_RE = re.compile(r"^##\s+(Fase\b[^\n]*)")
_TASK_RE = re.compile(r"^###\s+(T-\d+)\b\s*(?:[—–:-]\s*)?(.*)$")
_ESTADO_RE = re.compile(r"^\s*-\s*\*\*Estado\*\*\s*:\s*(.+)$")
_DESC_RE = re.compile(r"^\s*-\s*\*\*Descripci[oó]n\*\*\s*:\s*(.*)$", re.I)


def estados_tareas(text):
    """Estados (normalizados o None) de las `### T-XX` en orden, con la MISMA regla que `parse_ledger`
    (vallas vaciadas, `## `/`### Fase` cierran la tarea, primer `- **Estado**:` de cada tarea y las mismas
    líneas absorbidas por Verificación, Changelog y Descripción) pero sin trocear el resto de campos: lo usan
    el panel y `roadmap-sync.py`, que solo cuentan estados (plugin-audit-2 T-42 fix2, gap 9: un parser, dos
    profundidades; `tests/test_roadmap_la_prosa_y_el_panel_dicen_lo_que_hace_la_herramienta.py` comprueba la igualdad sobre los ledgers reales)."""
    lines = sin_vallas(text.lstrip("﻿")).splitlines()
    # Fuera de una tarea sin estado solo importan las cabeceras: se salta de una a otra (gap 9: el panel recorre
    # todos los ledgers del roadmap y la mayoría de las líneas son cuerpo de tareas ya resueltas).
    cabeceras = [i for i, ln in enumerate(lines) if ln.startswith("##")]
    estados, actual, idx, vistos, h = [], None, 0, set(), 0
    while idx < len(lines):
        ln = lines[idx]
        idx += 1
        if ln.startswith("##"):
            if _FASE_RE.match(ln) or re.match(r"^##\s", ln) or re.match(r"^###\s+Fase\b", ln):
                actual = None
                continue
            if _TASK_RE.match(ln):
                estados.append(None)
                actual, vistos = len(estados) - 1, set()
                continue
        if actual is None or estados[actual] is not None:
            while h < len(cabeceras) and cabeceras[h] < idx:
                h += 1
            if h == len(cabeceras):
                break
            idx = cabeceras[h]
            continue
        m = _ESTADO_RE.match(ln)
        if m:
            estados[actual] = norm_estado(m.group(1))
        elif "verif" not in vistos and VERIF_RE.match(ln):
            vistos.add("verif")
            idx = parse_verificacion(lines, idx - 1)[1]
        else:
            # Changelog y Descripción absorben sus continuaciones solo la primera vez (como `parse_ledger`).
            campo = "changelog" if CHANGELOG_RE.match(ln) else "desc" if _DESC_RE.match(ln) else None
            if campo and campo not in vistos:
                vistos.add(campo)
                while idx < len(lines) and es_continuacion(lines[idx]):
                    idx += 1
    return estados


def bloqueo(tarea):
    """El bloqueo VIGENTE de una tarea de `parse_ledger`: `{"desde", "motivo", "desbloquea"}`, o None si no declara
    ninguno o ya está cerrada. Un campo mal escrito no se pierde: su texto entero va en `motivo`, sin fecha ni quién."""
    texto = tarea["bloqueada"]
    if tarea["estado"] in ("completado", "cancelado") or _sin_valor(texto):
        return None
    return _bloqueo_bien_escrito(texto) or {"desde": None, "motivo": texto, "desbloquea": None}


def _sin_valor(texto):
    return not texto or texto in ("—", "–", "-") or es_placeholder(texto)


def _bloqueo_bien_escrito(texto):
    partes = [p.strip() for p in re.split(r"\s+·\s+", texto)]
    if len(partes) < 3 or not all(partes) or not CERRADA_FECHA_RE.match(partes[0]) or not _fecha_real(partes[0]):
        return None
    return {"desde": partes[0], "motivo": " · ".join(partes[1:-1]), "desbloquea": partes[-1]}


def _notas_de(lines, i):
    """Texto de unas `Notas` que empiezan en `lines[i]` (párrafo o viñeta), hasta una línea en blanco, una cabecera u
    otro campo; None si no hay nada escrito. Solo mira: las líneas siguen su camino en `parse_ledger`."""
    m = _NOTAS_RE.match(lines[i])
    partes = [m.group("txt").strip()]
    for n in range(i + 1, len(lines)):
        ln = lines[n]
        if not ln.strip() or re.match(r"^\s*(?:#|---|\*\*|-\s*\*\*)", ln) or (m.group("vineta") and re.match(r"^\s*-", ln)):
            break
        partes.append(ln.strip())
    texto = " ".join(p for p in partes if p)
    return None if _sin_valor(texto) else texto


def parse_ledger(text):
    """Parser ESTRUCTURAL del ledger (sin efectos secundarios, importable).

    Devuelve un dict:
      frontmatter: {clave: valor} del bloque YAML inicial (solo `clave: valor` planos)
      estado_tabla: valor de la fila `| **Estado** | … |` de la tabla de cabecera (o None)
      creado: `AAAA-MM-DD` del `creado:` del frontmatter o de la fila `| **Fecha** |` (o None)
      fases: [{"nombre": str, "tareas": [tarea, …]}, …]  (cabeceras `## Fase …`)
      huerfanas: [tarea, …]  (tareas `### T-XX` fuera de toda fase)
      tareas: todas las tareas en orden de aparición
    Cada tarea: {"id", "titulo", "estado" (normalizado o None), "checked", "unchecked",
                 "tiene_criterios", "ia_real_h" (float o None), "ia_est_h" (float o None),
                 "ia_real_fuente" ("medido" | "estimado" | None: cómo se obtuvo el real),
                 "verificacion" (texto plano del campo `- **Verificación**:`: ítems unidos por ` · `,
                 "" si el campo existe pero está vacío, None si no existe),
                 "verificacion_items" ([str]: un ítem por comando → resultado),
                 "verificacion_ejecutada" (texto del paréntesis `(ejecutada …)` o None),
                 "changelog" (texto del campo `- **Changelog**:`, "" si existe vacío, None si no),
                 "criterios" ([str]: texto de cada línea `- [ ]`/`- [x]` del bloque de criterios, sin la
                 casilla; lo usa `scope-check.py` para detectar criterios aprobados reescritos),
                 "criterios_marcados" ([bool], paralelo a `criterios`), "descripcion" / "dependencias" /
                 "verificacion_salida" (texto de `- **Descripción**:` / `- **Dependencias**:` /
                 `- **Verificación ejecutada** (…):`, None si no existen), "humano_real_h"/"humano_est_h" y
                 "sup_real_h"/"sup_est_h" (como las horas IA; `—`/`n/d` → None), "cerrada" (texto del
                 campo `- **Cerrada**:`, "" si existe vacío, None si no) y "cerrada_linea" (su línea),
                 "bloqueada" (texto del campo `- **Bloqueada**:`, "" si existe vacío, None si no; se interpreta con
                 `bloqueo()`), "bloqueada_linea" y "notas" (texto de `Notas`, None si no hay)}.
                 Los consume también `ledger-view.py` (proyección del panel).
    Lo consumen `lint()` (aquí) y `progress-report.py` (línea de progreso).
    """
    text = text.lstrip("\ufeff")          # BOM UTF-8: sin esto el frontmatter no se reconoce
    # Las líneas DENTRO de una valla de código se vacían antes de parsear: un `## Ejemplo` o un
    # `- **Changelog**:` citados en una valla ```markdown no son estructura del ledger.
    lines = sin_vallas(text).splitlines()

    # ---- frontmatter (claves planas) y tabla de cabecera ----
    frontmatter = _frontmatter_de(lines)
    estado_tabla = _estado_tabla_de(text)
    # Fecha de creación del ledger: `creado:` del frontmatter o la fila `| **Fecha** | AAAA-MM-DD |` de la
    # tabla de cabecera (la usa `lint()` para que `Cerrada` no sea anterior). Solo si es una fecha bien formada.
    m = re.search(r"^\|\s*\*\*Fecha\*\*\s*\|[ \t]*([^|\s][^|]*)\|", text, re.M)
    creado = (frontmatter.get("creado") or (m.group(1).strip() if m else "")).strip()
    creado = creado if CERRADA_FECHA_RE.match(creado) else None

    # ---- estructura: fases y tareas ----
    fase_re = re.compile(r"^##\s+(Fase\b[^\n]*)")
    task_re = re.compile(r"^###\s+(T-\d+)\b\s*(?:[—–:-]\s*)?(.*)$")
    estado_re = re.compile(r"^\s*-\s*\*\*Estado\*\*\s*:\s*(.+)$")
    # Estado de la FASE: va como párrafo en negrita (`**Estado**: completado · **Estimado**: …`),
    # no como viñeta de tarea. Se recoge para detectar la fase que declara DOS estados a la vez
    # (gap A-4 de la revisión de R4b): el ledger se contradecía —«completado, 9/9» y
    # «en-progreso … sin empezar» en la misma fase— y `ledger-lint` salía 0 sin verlo.
    fase_estado_re = re.compile(r"^\s*\*\*Estado\*\*\s*:\s*(.+)$")
    ia_re = re.compile(r"^\s*-\s*\*\*Tiempo IA[^*]*\*\*\s*:\s*(.+)$")
    # Campos que el panel (`ledger-view.py`) proyecta: se leen AQUÍ, en el parser único, no en un segundo
    # lector con reglas propias (ADR-011/ADR-016). Primera aparición por tarea, como el resto de campos.
    humano_re = re.compile(r"^\s*-\s*\*\*Tiempo humano[^*]*\*\*\s*:\s*(.+)$", re.I)
    sup_re = re.compile(r"^\s*-\s*\*\*Supervisi[oó]n[^*]*\*\*\s*:\s*(.+)$", re.I)
    desc_re = re.compile(r"^\s*-\s*\*\*Descripci[oó]n\*\*\s*:\s*(.*)$", re.I)
    dep_re = re.compile(r"^\s*-\s*\*\*Dependencias\*\*\s*:\s*(.*)$", re.I)
    salida_re = re.compile(r"^\s*-\s*\*\*Verificaci[oó]n ejecutada\*\*\s*(?P<paren>\((?:[^()]|\([^()]*\))*\))?"
                           r"\s*:\s*(?P<txt>.*)$", re.I)
    cerrada_re = re.compile(CERRADA_FIELD_PATTERN, re.I)
    check_re = re.compile(r"^\s*[-*]\s*\[( |x|X)\]")

    fases = []
    huerfanas = []
    cur_fase = None
    cur_task = None
    in_criterios = False

    def close_task():
        nonlocal cur_task
        if cur_task is not None:
            (cur_fase["tareas"] if cur_fase else huerfanas).append(cur_task)
            cur_task = None

    idx = 0
    while idx < len(lines):
        ln = lines[idx]
        idx += 1
        m = fase_re.match(ln)
        if m:
            close_task()
            cur_fase = {"nombre": m.group(1).strip(), "tareas": [], "estados": []}
            fases.append(cur_fase)
            continue
        if re.match(r"^##\s", ln) and not fase_re.match(ln):
            # sección de nivel 2 que no es una fase (Apéndice, Notas...) → cierra la fase
            close_task()
            cur_fase = None
            continue
        if re.match(r"^###\s+Fase\b", ln):
            # MINOR 8: `### Fase …` cierra el bloque de la tarea en `changelog-sync` (parte ahí) y
            # aquí no lo cerraba, así que un campo escrito bajo `### Fase 2` se atribuía distinto en
            # cada parser. Mismo criterio en los dos.
            close_task()
            continue
        if cur_task is None and cur_fase is not None:
            m = fase_estado_re.match(ln)
            if m:
                cur_fase["estados"].append((idx, m.group(1).strip()))
        m = task_re.match(ln)
        if m:
            close_task()
            # Título sin énfasis: `**Bold** resto` → `Bold resto` (la negrita interior salía con
            # los `**` en la línea de progreso — deuda de live-visibility, saldada en debt-cleanup)
            titulo = re.sub(r"\*\*(.+?)\*\*", r"\1", m.group(2)).strip().strip("*").strip()
            cur_task = {"id": m.group(1), "titulo": titulo,
                        "estado": None, "unchecked": 0, "checked": 0,
                        "tiene_criterios": False, "ia_real_h": None, "ia_est_h": None,
                        "ia_real_fuente": None, "verificacion": None,
                        "verificacion_items": [], "verificacion_ejecutada": None,
                        "changelog": None, "criterios": [], "criterios_marcados": [],
                        "descripcion": None, "dependencias": None, "verificacion_salida": None,
                        "humano_real_h": None, "humano_est_h": None,
                        "sup_real_h": None, "sup_est_h": None,
                        "cerrada": None, "cerrada_linea": None,
                        "bloqueada": None, "bloqueada_linea": None, "notas": None}
            in_criterios = False
            continue
        if cur_task is not None:
            m = estado_re.match(ln)
            if m and cur_task["estado"] is None:
                cur_task["estado"] = norm_estado(m.group(1))
                continue
            if cur_task["verificacion"] is None and VERIF_RE.match(ln):
                info, nxt = parse_verificacion(lines, idx - 1)
                cur_task["verificacion"] = " · ".join(info["items"])
                cur_task["verificacion_items"] = info["items"]
                cur_task["verificacion_ejecutada"] = info["ejecutada"]
                idx = nxt          # los ítems de la sub-lista ya están consumidos
                continue
            m = CHANGELOG_RE.match(ln)
            if m and cur_task["changelog"] is None:
                partes = [m.group("txt").strip()]
                while idx < len(lines) and es_continuacion(lines[idx]):
                    partes.append(lines[idx].strip())
                    idx += 1               # continuación indentada: absorbida, no perdida
                cur_task["changelog"] = " ".join(p for p in partes if p).strip()
                continue
            m = cerrada_re.match(ln)
            if m and cur_task["cerrada"] is None:
                cur_task["cerrada"] = m.group("txt").strip()
                cur_task["cerrada_linea"] = idx          # número de línea (1-based) para `fichero:línea`
                continue
            m = BLOQUEADA_RE.match(ln)
            if m and cur_task["bloqueada"] is None:
                cur_task["bloqueada_linea"] = idx
                partes = [m.group("txt").strip()]
                while idx < len(lines) and es_continuacion(lines[idx]):
                    partes.append(lines[idx].strip())
                    idx += 1
                cur_task["bloqueada"] = " ".join(p for p in partes if p)
                continue
            if cur_task["notas"] is None and _NOTAS_RE.match(ln):
                cur_task["notas"] = _notas_de(lines, idx - 1)
            m = desc_re.match(ln)
            if m and cur_task["descripcion"] is None:
                partes = [m.group(1).strip()]
                while idx < len(lines) and es_continuacion(lines[idx]):
                    partes.append(lines[idx].strip())
                    idx += 1               # continuación indentada: absorbida, no perdida
                cur_task["descripcion"] = " ".join(p for p in partes if p).strip()
                continue
            m = dep_re.match(ln)
            if m and cur_task["dependencias"] is None:
                cur_task["dependencias"] = m.group(1).strip()
                continue
            m = salida_re.match(ln)
            if m and cur_task["verificacion_salida"] is None:
                cur_task["verificacion_salida"] = (m.group("txt").strip()
                                                   or (m.group("paren") or "")[1:-1].strip())
                continue
            m = humano_re.match(ln)
            if m and cur_task["humano_est_h"] is None and cur_task["humano_real_h"] is None:
                cur_task["humano_est_h"], cur_task["humano_real_h"] = _parse_horas(m.group(1))
                continue
            m = sup_re.match(ln)
            if m and cur_task["sup_est_h"] is None and cur_task["sup_real_h"] is None:
                cur_task["sup_est_h"], cur_task["sup_real_h"] = _parse_horas(m.group(1))
                continue
            m = ia_re.match(ln)
            if m and cur_task["ia_real_h"] is None and cur_task["ia_est_h"] is None:
                cur_task["ia_est_h"], cur_task["ia_real_h"] = _parse_horas(m.group(1))
                if cur_task["ia_real_h"] is not None:
                    cur_task["ia_real_fuente"] = "estimado" if re.search(
                        r"\(\s*estimad[oa]\s*\)", m.group(1), re.I) else "medido"
                continue
            if re.match(r"^(\*\*|#{3,5}\s*)Criterios de aceptación", ln.strip()):
                in_criterios = True
                cur_task["tiene_criterios"] = True
                continue
            if in_criterios:
                mc = check_re.match(ln)
                if mc:
                    cur_task["criterios"].append(ln[mc.end():].strip())
                    cur_task["criterios_marcados"].append(mc.group(1) in ("x", "X"))
                    if mc.group(1) in ("x", "X"):
                        cur_task["checked"] += 1
                    else:
                        cur_task["unchecked"] += 1
                elif ln.strip() and not ln.startswith((" ", "\t")) \
                        and not ln.strip().startswith(("-", "*")):
                    # párrafo/encabezado de nivel superior → fin del bloque de criterios. Vuelto al
                    # comportamiento de `bcf564c` (gap 70 de la revisión tramo 2): la variante
                    # anterior (`^[-*]\s`, exigiendo espacio tras el marcador) excluía del bloque
                    # cualquier línea en **negrita** a columna 0 (`**Subtareas**`, `**Checklist
                    # manual…**`) porque no hay espacio tras el segundo `*` — eso cambiaba el
                    # conteo de criterios en 177 tareas de 24 ledgers del repo (verificado:
                    # `parse_ledger` de los 41 `tasks.md` contra `bcf564c` da 0 con ESTE check).
                    # Una línea en negrita a columna 0 (`**Algo**` o `**Algo**:`) sigue sin contar
                    # como criterio (no matchea `check_re`, que exige `[ ]`/`[x]`) — CONTINÚA el
                    # bloque, no lo cierra; lo que sí sigue bloqueando `completado` es un `- [ ]`
                    # REAL bajo esa negrita (ver `tests/test_ledger_lint_cli.py`, casos `con_checklist`
                    # y `con_checklist_pendiente_real`).
                    in_criterios = False
    close_task()

    tareas = [t for f in fases for t in f["tareas"]] + huerfanas
    return {"frontmatter": frontmatter, "estado_tabla": estado_tabla, "creado": creado,
            "fases": fases, "huerfanas": huerfanas, "tareas": tareas}


_HORAS_RE = r"[.:]?\s*(\d+(?:[.,]\d+)?)\s*h(?:\s*(\d{1,2})\s*m(?:in)?)?"


def _parse_horas(campo):
    """'est. 0,3h · real 1,2h (medido)' → (0.3, 1.2); 'real 1h30m' → 1.5; 'real: 2h' → 2.0;
    'real —' → None. Tolerante."""
    def num(m):
        if not m:
            return None
        try:
            h = float(m.group(1).replace(",", "."))
            return h + (int(m.group(2)) / 60 if m.group(2) else 0)
        except ValueError:
            return None
    est = num(re.search(r"\best" + _HORAS_RE, campo, re.I))
    real = num(re.search(r"\breal" + _HORAS_RE, campo, re.I))
    return est, real


# Formas reales de la evidencia: `RED:`, `RED fix1:`, `RED (fix2):`, `**RED**:`, con o sin viñeta (`- RED:`).
_RED_RE = re.compile(r"^[ \t]*(?:[-*+][ \t]+)?(?:\*\*)?(?:RED(?:\*\*)?(?![ \t]+(?:no|sin|ni|nunca|a[uú]n|todav[ií]a)\b)(?:[ \t]+[\w-]+){0,6}(?:[ \t]*\([^)\n]*\))?"
                     r"(?:\*\*)?[ \t]*:|TDD[ \t]+n/a\b)", re.M)


def _tdd_activo(path):
    """¿El `.claude/dev.json` del proyecto de este ledger declara `tdd: true`? Se busca subiendo desde
    la carpeta del ledger (hasta 6 niveles); sin fichero, ilegible o sin la clave → False."""
    try:
        carpeta = os.path.dirname(os.path.abspath(path))
    except (TypeError, ValueError):
        return False
    for _ in range(6):
        candidato = os.path.join(carpeta, ".claude", "dev.json")
        if os.path.isfile(candidato):
            try:
                with open(candidato, encoding="utf-8-sig") as fh:
                    return json.load(fh).get("tdd") is True
            except (OSError, ValueError, AttributeError):
                return False
        padre = os.path.dirname(carpeta)
        if padre == carpeta:
            break
        carpeta = padre
    return False


def _ruta_de_orden(ruta):
    """`ruta` para una orden que el usuario copia: relativa a la carpeta actual o, bajo la personal, con
    `$HOME` (los avisos se pegan en ledgers, y ahi no va el nombre de nadie)."""
    ruta = Path(os.path.abspath(ruta))
    for base, prefijo in ((Path.cwd(), ""), (Path(os.path.expanduser("~")), "$HOME/")):
        if ruta.is_relative_to(base):
            return prefijo + ruta.relative_to(base).as_posix()
    return ruta.as_posix()


def consejo_de_archivado(path):
    """Que hacer con un ledger grande: la orden exacta si archivar lo reduce y, si no, por que no. Calcula
    el plan entero (segundos en un ledger de cientos de KB): solo para la linea de ordenes."""
    archivador = Path(__file__).with_name("ledger-archive.py")
    carpeta = os.path.dirname(os.path.abspath(path))
    orden = f'python3 "{_ruta_de_orden(archivador)}" "{_ruta_de_orden(carpeta)}" --fases-cerradas'
    try:
        spec = importlib.util.spec_from_file_location("ledger_archive_consejo", archivador)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        plan = mod.planificar(carpeta, VERIFICACION_MAX, datetime.date.today().isoformat(), fases=True)
        motivo = mod.verificar(plan)
    except (OSError, ValueError, ImportError) as error:
        return f"no se pudo calcular el archivado ({type(error).__name__}); `{orden}` da el detalle"
    antes, despues = len(plan["antes"]), len(plan["despues"])
    if motivo is None and despues < antes:
        resto = "" if despues <= TOPE_LECTURA_BYTES else ", todavía por encima del tope"
        return f"archiva la historia cerrada con `{orden} --apply` ({antes} → {despues} bytes{resto})"
    motivos = [motivo] if motivo else [f"«{o['fase'][:40]}»: {o['motivo']}" for o in plan["fases"]["omitidas"][:3]]
    return ("archivar no lo reduce ahora" + (f" ({'; '.join(motivos)})" if motivos else "")
            + f"; `{orden}` da el detalle sin escribir nada")


def lint(path, *, text=None, parsed=None, umbral_bytes=None, closed_measurements=None, consejo=None):
    """Validate a ledger; a composing caller may supply matching text and its shared parse."""
    errors, warnings = [], []
    if text is None:
        try:
            text = open(path, encoding="utf-8").read()
        except UnicodeDecodeError:
            text = open(path, encoding="utf-8", errors="replace").read()
            warnings.append("el fichero no es UTF-8 limpio (leído con reemplazos)")

    if "edger canónico" not in text and "edger can" not in text:
        warnings.append("falta el banner de «ledger canónico» (formato legacy)")

    if parsed is None:
        parsed = parse_ledger(text)
    fases = [(f["nombre"], f["tareas"]) for f in parsed["fases"]]
    all_tasks = parsed["tareas"]

    # Una fase con DOS líneas `**Estado**:` es una contradicción, no un descuido de formato: la
    # nueva dice «completado» y la vieja se queda diciendo «sin empezar», y quien lee el ledger (o
    # el orquestador que decide si el tramo sigue) cree la que encuentra primero.
    for f in parsed["fases"]:
        ests = f.get("estados") or []
        if len(ests) > 1:
            detalle = " · ".join(f"línea {n}: «{v[:60]}»" for n, v in ests)
            errors.append(f"fase «{f['nombre'][:40]}»: {len(ests)} líneas `**Estado**:` — "
                          f"el ledger se contradice ({detalle})")

    seen_ids = set()
    for t in all_tasks:
        if t["id"] in seen_ids:
            errors.append(f"ID de tarea duplicado: {t['id']}")
        seen_ids.add(t["id"])

    if not all_tasks:
        warnings.append("no se han detectado tareas `### T-XX` (¿formato distinto?)")

    # El `estado` del LEDGER (frontmatter o fila `| **Estado** |`) usa el mismo vocabulario que las
    # tareas: un valor fuera de él no lo reconoce ningún consumidor (auditoría 2026-11-09).
    fm_estado = parsed["frontmatter"].get("estado")
    estado_ledger = norm_estado(fm_estado) if fm_estado else parsed["estado_tabla"]
    if estado_ledger and estado_ledger not in ESTADOS:
        errors.append(f"estado del ledger inválido «{estado_ledger}» "
                      f"(vocabulario: {' · '.join(sorted(ESTADOS))})")

    for t in all_tasks:
        if t["estado"] is None:
            warnings.append(f"{t['id']}: sin campo **Estado** (legacy)")
        elif t["estado"] not in ESTADOS:
            errors.append(f"{t['id']}: estado inválido «{t['estado']}» "
                          f"(vocabulario: {' · '.join(sorted(ESTADOS))})")
        if not t["tiene_criterios"]:
            warnings.append(f"{t['id']}: sin bloque de criterios de aceptación")
        if t["estado"] == "completado" and t["unchecked"] > 0:
            errors.append(f"{t['id']}: marcado `completado` con {t['unchecked']} "
                          f"criterio(s) sin marcar `- [ ]` — incoherencia dura")

    states = {t["id"]: t["estado"] for t in all_tasks}
    sections = secciones_revision(text) if "dos lentes" in text else []
    reviews = latest_reviews(sections)
    warnings.extend(_review_count_warnings(text, sections))
    warnings.extend(_split_row_warnings(text, sections))
    warnings.extend(_record_warnings(text, sections))
    for section in sections:
        for elemento in (section, *section["filas"]):
            if "alias_ambiguos" in elemento:
                linea, detalles = elemento["alias_ambiguos"]
                warnings.append(f"línea {linea}: alias ambiguo de tarea: {', '.join(detalles)}")
            if "tareas_desconocidas" in elemento:
                linea, ids = elemento["tareas_desconocidas"]
                warnings.append(f"línea {linea}: ID de tarea desconocido: {', '.join(ids)}")
        for row in section["filas"]:
            if "linea_tarea_no_reconocida" in row:
                warnings.append(f"línea {row['linea_tarea_no_reconocida']}: celda Tarea no reconocida "
                                f"«{row['tarea']}»; el gap afecta a toda la sección y a los IDs citados")
    closed = set()
    if path and "en-progreso" in states.values():
        closed = closed_measurements() if closed_measurements is not None else _closed_measurements(path)
    for task, state in states.items():
        section = reviews.get(task)
        status = review_status(section) if section else None
        if state == "completado" and section and blocking_tasks(section, {task}):
            warnings.append(f"{task}: completado con gap Critical/Important pendiente en su última revisión")
        if state == "en-progreso" and status == "abierta":
            warnings.append(f"{task}: en-progreso con revisión abierta sin veredicto")
        if state == "en-progreso" and task in closed and status != "gaps" and not (
                section and blocking_tasks(section, {task})):
            warnings.append(f"{task}: en-progreso con medición cerrada")

    # ---- `- **Cerrada**: AAAA-MM-DD` (panel-redesign T-22): opcional; si está, formato y orden ----
    # Solo se valida el FORMATO (una fecha real) y que no sea anterior a la creación del ledger: el campo
    # lo lee el burndown del panel y una fecha basura lo falsearía. Un ledger sin el campo valida idéntico.
    for t in all_tasks:
        if t["cerrada"] is None:
            continue
        donde = f"{path}:{t['cerrada_linea']}: {t['id']}: campo **Cerrada**"
        if not CERRADA_FECHA_RE.match(t["cerrada"]) or not _fecha_real(t["cerrada"]):
            errors.append(f"{donde} {'VACÍO' if not t['cerrada'] else 'con «' + t['cerrada'][:40] + '»'} — "
                          f"el formato es `AAAA-MM-DD` (una fecha real)")
        elif parsed["creado"] and t["cerrada"] < parsed["creado"]:
            errors.append(f"{donde} ({t['cerrada']}) anterior a la creación ({parsed['creado']}) del ledger")

    # ---- `- **Bloqueada**:` (panel-para-decidir T-01): opcional e informativo, nunca una incoherencia ----
    for t in all_tasks:
        crudo = t["bloqueada"]
        if crudo is not None and crudo not in ("—", "–", "-") and not _bloqueo_bien_escrito(crudo):
            warnings.append(f"{path}:{t['bloqueada_linea']}: {t['id']}: campo **Bloqueada** mal escrito: usa "
                            f"`- **Bloqueada**: {BLOQUEADA_FORMA}` o quita la línea")

    # ---- Verificación por tarea (plan-and-diet T-02) ----
    verif_fm = norm_estado(parsed["frontmatter"].get("verificacion", "")) if parsed["frontmatter"].get("verificacion") else ""
    usa_verif = any(t["verificacion"] for t in all_tasks)
    for t in all_tasks:
        if t["verificacion"]:
            continue
        que = ("campo **Verificación** VACÍO (ni texto en línea ni sub-lista `  - cmd → resultado` debajo)"
               if t["verificacion"] == "" else "sin campo **Verificación**")
        if verif_fm == "obligatoria":
            errors.append(f"{t['id']}: {que} (el ledger declara "
                          f"verificacion: obligatoria) — sin verificación ejecutable la tarea no está bien definida")
        elif verif_fm or usa_verif:
            warnings.append(f"{t['id']}: {que}"
                            + (" (otras tareas lo declaran)" if usa_verif else ""))
    for t in all_tasks:
        n = len(t["verificacion"] or "")
        if n > VERIFICACION_MAX:
            warnings.append(f"{t['id']}: campo **Verificación** de {n} caracteres (> "
                            f"{VERIFICACION_MAX}) — la narrativa va a comparisons/ o al histórico; "
                            f"aquí, comando → resultado vigente")

    # ---- tamaño del ledger frente al tope de lectura acotada (ledger-archive) ----
    try:
        tam = os.path.getsize(path)
    except OSError:
        tam = 0
    umbral = UMBRAL_TAMANO_BYTES if umbral_bytes is None else umbral_bytes
    if tam > umbral:
        # Los hooks y el writer no pagan el plan de archivado: remiten a esta misma orden, que si lo calcula.
        que_hacer = consejo(path) if consejo else (
            f'`python3 "{_ruta_de_orden(__file__)}" "{_ruta_de_orden(path)}"` dice si archivar lo reduce y cómo')
        warnings.append(f"ledger de {tam} bytes (aviso a {umbral} bytes por tokens; tope de "
                        f"lectura {TOPE_LECTURA_BYTES} bytes): {que_hacer}")

    # ---- Changelog por tarea (changelog-brief): AVISO, nunca incoherencia ----
    # Opcional por diseño. Solo se avisa en ADOPCIÓN PARCIAL (alguna tarea lo trae y otra no) o
    # con el campo presente y vacío: un ledger que no lo usa en ninguna tarea valida idéntico a
    # antes. El recordatorio a escribirlo lo da `changelog-sync.py --check`.
    # Un campo con placeholder `{{…}}` NO cuenta como escrito, igual que para `changelog-sync`:
    # si contara, un ledger recién copiado de la plantilla acusaría de «adopción parcial» a las
    # tareas honestas que todavía no lo traen.
    usa_changelog = any(t["changelog"] and not es_placeholder(t["changelog"])
                        for t in all_tasks)
    for t in all_tasks:
        if es_placeholder(t["changelog"]):
            warnings.append(f"{t['id']}: campo **Changelog** sin sustituir (ES el placeholder "
                            f"`{{{{…}}}}` de la plantilla) — `changelog-sync` lo IGNORA y el "
                            f"bullet degrada al título; escribe la frase de verdad o quita el "
                            f"campo")
            continue
        if t["changelog"]:
            continue
        if t["changelog"] == "":
            warnings.append(f"{t['id']}: campo **Changelog** VACÍO — escribe una frase (qué cambia "
                            f"para quien USA el proyecto) o quita el campo")
        elif usa_changelog:
            warnings.append(f"{t['id']}: sin campo **Changelog** (otras tareas lo declaran) — su "
                            f"bullet del CHANGELOG degradará al título")

    # ---- cabeceras de revisión que no casan con REVISION_HDR_PATTERN (T-04, jira-review-comments) ----
    # `jira-flow.py` (evento `revision`/`gaps`) y `task-brief.py` solo VEN las secciones que casan con
    # este patrón — una cabecera con paréntesis tras el número («intento 1 (Fase 2: T-04): …») no
    # casa (el patrón exige `:` o fin de línea justo tras el número) y esa sección queda invisible
    # para los dos, sin aviso alguno hasta ahora: el implementer creía que el mecanismo fallaba
    # cuando en realidad la sección nunca se veía. Respeta `sin_vallas()` [gap #12]: una cabecera
    # citada dentro de una valla de código (ejemplo en la propia doc del ledger) no es una sección
    # de revisión real y no debe avisar. Acepta `##` Y `###` [gap #13]: `secciones_revision()` solo
    # reconoce `##` exacto, así que un `### Revisión…` tampoco se ve — y el aviso original, con
    # `startswith("## Revisi")`, no lo detectaba (ni con dos ni con tres almohadillas si además
    # llevaba paréntesis).
    limpio_para_aviso = sin_vallas(text)
    for i, (ln, ln_limpia) in enumerate(zip(text.splitlines(), limpio_para_aviso.splitlines()), 1):
        s = ln_limpia.strip()
        if re.match(r"^#{2,3}\s+Revisi", s) and "dos lentes" in s and not REVISION_HDR_RE.match(s):
            warnings.append(
                f"línea {i}: cabecera de revisión no casa con REVISION_HDR_PATTERN: "
                f"jira-flow/task-brief no la verán — usa `## Revisión de dos lentes — "
                f"intento N: <resumen>` (`##` exacto, sin paréntesis tras N)")

    # ---- tabla de resumen (completadas/total por fase) ----
    # Un resumen citado dentro de un bloque de código no es el del ledger (auditoría 2026-11-09).
    resumen_rows = re.findall(
        r"^\|\s*\*{0,2}\s*(Fase\s+(?:\d+|única|unica)\b[^|*]*)\*{0,2}\s*\|\s*\*{0,2}(\d+)\*{0,2}\*?\s*\|\s*\*{0,2}(\d+)\*{0,2}\s*\|",
        sin_vallas(text), re.M | re.I)
    if not resumen_rows:
        # La plantilla de la via rapida no lleva esa tabla: solo se pide a quien la tiene que tener.
        if (parsed["frontmatter"].get("flujo") != "rapido"
                or re.search(r"^##[ \t]+Resumen de progreso", sin_vallas(text), re.M)):
            warnings.append("sin tabla «Resumen de progreso» reconocible (legacy)")
    else:
        real = {}
        for nombre, ts in fases:
            key = norm_fase(nombre)
            done = sum(1 for t in ts if t["estado"] == "completado")
            real[key] = (done, len(ts))
        for nombre, comp, total in resumen_rows:
            key = norm_fase(nombre)
            if key not in real:
                warnings.append(f"resumen: fila «{nombre.strip()}» sin sección de fase que le corresponda")
                continue
            rdone, rtotal = real[key]
            if int(total) != rtotal or int(comp) != rdone:
                errors.append(
                    f"resumen descuadrado en «{nombre.strip()}»: tabla dice "
                    f"{comp}/{total}, las tareas dicen {rdone}/{rtotal}")

    # ---- TDD (deuda de T-08): con `tdd: true` una tarea completada trae la evidencia del rojo ----
    # Hoy solo lo comprobaba la Lente A (criterio 5b); aquí es un AVISO mecánico, nunca un error.
    if path and any(t["estado"] == "completado" for t in all_tasks) and _tdd_activo(path):
        bloques = bloques_de_tarea(text)
        for t in all_tasks:
            if t["estado"] == "completado" and not _RED_RE.search(bloques.get(t["id"], "")):
                warnings.append(f"{t['id']}: completado sin evidencia `RED:` ni `TDD n/a` (dev.json "
                                f"`tdd: true`): añade la línea `RED: <test> falló con <error> · <fecha>` "
                                f"o `TDD n/a: <motivo>` en la tarea")
    return errors, warnings


def _fecha_real(texto):
    """¿`texto` (ya con forma `AAAA-MM-DD`) es una fecha del calendario? (`2026-02-30` no lo es)."""
    try:
        datetime.date.fromisoformat(texto)
    except ValueError:
        return False
    return True


def norm_fase(s):
    # captura sufijos ("Fase 3-bis") para que no colisionen con "Fase 3"; «Fase única» (vía
    # rápida: una sola fase sin número) también es una clave válida
    m = re.match(r"\s*Fase\s+(\d+(?:[.-]\w+)*|única|unica)\b", s, re.I)
    return f"fase-{m.group(1).lower().replace('ú', 'u')}" if m else s.strip().lower()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tasks", nargs="+", help="ruta a tasks.md (varias solo con --migracion-revisiones)")
    ap.add_argument("--warn-only", action="store_true",
                    help="modo hook: todo como aviso, siempre exit 0")
    ap.add_argument("--umbral-bytes", type=int, default=None,
                    help=f"avisa de archivar por encima de N bytes (por defecto {UMBRAL_TAMANO_BYTES})")
    modo = ap.add_mutually_exclusive_group()
    modo.add_argument("--decisiones", action="store_true",
                      help="JSON con la decisión de revisión de cada tarea (lector único, T-14)")
    modo.add_argument("--migracion-revisiones", action="store_true",
                      help="comparación en seco, tarea por tarea, de la aprobación antigua y la nueva; "
                           "exit 1 si alguna tarea pasaría a aprobada")
    args = ap.parse_args()
    if args.umbral_bytes is not None and args.umbral_bytes <= 0:
        ap.error("--umbral-bytes debe ser positivo")
    if len(args.tasks) > 1 and not args.migracion_revisiones:
        ap.error("varias rutas solo con --migracion-revisiones")
    missing = [path for path in args.tasks if not os.path.isfile(path)]
    if missing:
        print(f"⚠️  ledger-lint: no existe {missing[0]}")
        sys.exit(0 if args.warn_only else 1)
    if args.migracion_revisiones:
        rows, gained = migracion_revisiones(args.tasks)
        for row in rows:
            if (row["antes"] == "aprobable") != (row["ahora"] == "limpia"):
                detail = f" ({'; '.join(row['motivos'])})" if row["motivos"] else ""
                print(f"{row['ledger']} {row['tarea']} [{row['estado']}]: {row['antes']} → "
                      f"{row['ahora'] or 'sin evidencia'}{detail}")
        counts = {}
        for row in rows:
            counts[row["ahora"] or "sin-evidencia"] = counts.get(row["ahora"] or "sin-evidencia", 0) + 1
        print(f"migración en seco: {len(rows)} tareas en {len(args.tasks)} ledgers · "
              + " · ".join(f"{key} {value}" for key, value in sorted(counts.items()))
              + f" · pasan a aprobadas sin evidencia: {len(gained)}")
        sys.exit(1 if gained else 0)
    if args.decisiones:
        text = open(args.tasks[0], encoding="utf-8", errors="replace").read()
        print(json.dumps(decisiones(text, args.tasks[0]), ensure_ascii=False, indent=1, default=sorted))
        sys.exit(0)

    errors, warnings = lint(args.tasks[0], umbral_bytes=args.umbral_bytes,
                            consejo=None if args.warn_only else consejo_de_archivado)
    for w in warnings:
        print(f"⚠️  {w}")
    prefix = "⚠️ " if args.warn_only else "❌"
    for e in errors:
        print(f"{prefix} {e}")
    print(f"ledger-lint: {len(errors)} incoherencias · {len(warnings)} avisos "
          f"({os.path.basename(args.tasks[0])})")
    sys.exit(0 if (args.warn_only or not errors) else 1)


if __name__ == "__main__":
    main()
