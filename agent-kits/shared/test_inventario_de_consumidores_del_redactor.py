#!/usr/bin/env python3
"""Cada función que llama al redactor dice qué hace con el resultado. Ejecutar:
python -m pytest -q agent-kits/shared/test_inventario_de_consumidores_del_redactor.py

`redactar` puede ocultar más que un valor. Eso vale para mostrar o enviar; quien guarda o entrega a un agente tiene que
preguntar antes a `redact.revisar`, y quien hace aprobar enseña el texto exacto. Una función nueva que llame al redactor
rompe esta prueba hasta que alguien la clasifique:

- `rechaza`: guarda o entrega a un agente. Pregunta por el recorte y rechaza.
- `aprueba`: enseña lo que se va a aprobar. Si la vista no es el texto exacto, no se puede permitir sin pedir el original.
- `intacto`: rechaza si la redacción cambia CUALQUIER cosa, así que nunca usa un texto recortado.
- `avisa`: no puede rechazar (un hook, un registro que se deriva solo) y dice que falta texto.
- `envia`: sale a un servidor. `redactar_para` lanza un error con una clave sin cierre.
- `extracto`: guarda un resumen corto que por contrato no es el texto entero.
- `muestra`: pantalla, informe o cita. La marca de redacción queda a la vista.
"""
import ast
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
CARPETAS = ("agent-kits", "skills", "hooks", "scripts", "statusline", "install", "interop", "evals")
REDACTOR = {"redactar", "redactar_para", "redactar_estructura_para", "redactar_valores", "preparar_envio", "revisar", "scrub", "approval_view", "whole", "reviewed"}
PREGUNTA = ("revisar(", "whole(", "_entero(", "reviewed(", "approval_view(")
PROPIOS = {"agent-kits/shared/redact.py", "agent-kits/shared/redact_comprobador.py"}
PANEL = "skills/plugin-panel/scripts/"

INVENTARIO = {
    "agent-kits/shared/agent-activity-store.py": {"extracto": "summarize"},
    "agent-kits/shared/capability-route.py": {"muestra": "_redact main"},
    "agent-kits/shared/code-context.py": {"muestra": "main query_graph"},
    "agent-kits/shared/context-footprint.py": {"muestra": "main"},
    "agent-kits/shared/doctor.py": {"muestra": "_config_error_parts bloque_modelos_locales main"},
    "agent-kits/shared/file-context.py": {"muestra": "reserve"},
    "agent-kits/shared/integration-route.py": {"intacto": "route"},
    "agent-kits/shared/journal-prompt.py": {"extracto": "_texto_capturable capture redactar registro_heredado"},
    "agent-kits/shared/journal.py": {"avisa": "draft revisar", "extracto": "<modulo> _parsear_ia continuidad_de", "muestra": "_public_entry public_text"},
    "agent-kits/shared/knowledge-curation.py": {"rechaza": "_entero _evidence _payload apply_decision", "intacto": "export_package", "muestra": "_caught"},
    "agent-kits/shared/knowledge-find.py": {
        "muestra": "_consultar_backend _imprimir_resultado _normalizar_respuesta_generada acierto_remoto"},
    "agent-kits/shared/knowledge-view.py": {"muestra": "query.clean", "intacto": "journal_citations"},
    "agent-kits/shared/ledger-write.py": {"intacto": "single_line"},
    "agent-kits/shared/plan-review.py": {"rechaza": "_comments _feedback_text _whole", "aprueba": "_view"},
    "agent-kits/shared/project-pieces.py": {"muestra": "<modulo>"},
    "agent-kits/shared/source-snapshot.py": {"intacto": "collect", "muestra": "main"},
    "evals/run.py": {"muestra": "_texto_cleanup_seguro ejecutar_caso main"},
    "hooks/ledger-post.py": {"muestra": "main process_payload"},
    "skills/jira-sync/scripts/jira-flow.py": {"avisa": "construir_plan", "envia": "_buscar_op _contexto_alta"},
    "skills/knowledge-category-template/scripts/category-template.py": {"rechaza": "_plan", "muestra": "main"},
    "skills/knowledge-services/backends/_projection.py": {"envia": "clean content"},
    "skills/knowledge-services/backends/kairos.py": {
        "envia": "_aviso_documental _cambios_rebuild _documento _extracto_episodico _hechos_de_relaciones "
                 "_identificador_episodico _payload_episodico _plan_documental _preparar_documento _proyeccion_documental "
                 "_redactar_episodio",
        "muestra": "_codigo_servidor _mostrable"},
    "skills/knowledge-services/scripts/episodic-sync.py": {"muestra": "_breve _linea_verbosa main"},
    "skills/outcome-evals/scripts/report_outcomes.py": {"muestra": "_redact.clean main"},
    "skills/training-data-services/scripts/export-cases.py": {"avisa": "_limpio"},
    PANEL + "build_panel.py": {"muestra": "_cartera_exportada _load_redactor _memoria_exportada _plan_exportado _planes_exportados build_inventory main"},
    PANEL + "console_claude.py": {"muestra": "discover"},
    PANEL + "console_codex.py": {"muestra": "discover"},
    PANEL + "console_opencode.py": {"muestra": "discover"},
    PANEL + "console_common.py": {"muestra": "scrub", "rechaza": "reviewed whole", "aprueba": "approval_view"},
    PANEL + "console_service.py": {
        "rechaza": "Service.prepare",
        "muestra": "Service.activity Service.activity_run Service.catalog.compute Service.document Service.memory.compute Service.portfolio "
                   "Service.memory_query Service.public Service.resolve_transitions"},
    PANEL + "console_sessions.py": {
        "rechaza": "SessionManager._answers SessionManager.create SessionManager.send", "aprueba": "SessionManager._request",
        "muestra": "SessionManager.__init__ SessionManager.emit SessionManager.get"},
    PANEL + "console_state.py": {"rechaza": "Notes.add", "avisa": "Notes.list"},
    PANEL + "console_transport.py": {"muestra": "LineProcess._stderr"},
    PANEL + "console_workspaces.py": {"muestra": "Workspace.public"},
    PANEL + "panel_data.py": {
        "muestra": "RutasDatos._progress RutasDatos._recalcular_cartera RutasDatos._recalcular_memoria RutasDatos.actividad_run "
                   "RutasDatos.actividad_runs RutasDatos.memory RutasDatos.plan RutasDatos.tarea _entradas_memoria _identidad_saneada "
                   "_plan_body _redactado _scrub_history.clean _scrub_memoria _scrub_memoria.ident _scrub_memoria.iniciativa _scrubbed "
                   "_tarea_body progress_snapshot.clean publicar_cartera"},
    PANEL + "serve_panel.py": {"muestra": "PanelServer.review create_server run", "aprueba": "_served_review"},
}
DECLARADO = {(fichero, funcion): clase for fichero, clases in INVENTARIO.items() for clase, funciones in clases.items()
             for funcion in funciones.split()}


def _nombra(nodo, alias=frozenset()):
    """¿Nombra al redactor? Un atributo, un nombre leído, la palabra dada a `getattr` o un alias del fichero."""
    if isinstance(nodo, ast.Name):
        return isinstance(nodo.ctx, ast.Load) and (nodo.id in REDACTOR or nodo.id in alias)
    if isinstance(nodo, ast.Attribute):
        return nodo.attr in REDACTOR or (isinstance(nodo.value, ast.Name) and f"{nodo.value.id}.{nodo.attr}" in alias)
    return isinstance(nodo, ast.Constant) and isinstance(nodo.value, str) and nodo.value in REDACTOR


def _es_el_redactor(valor, alias):
    """El valor ES el redactor, no lo que devuelve: `m.redactar`, `getattr(m, "redactar")`, `partial(m.redactar)` o una lambda."""
    if isinstance(valor, ast.Lambda):
        return isinstance(valor.body, ast.Call) and _nombra(valor.body.func, alias)
    if isinstance(valor, ast.Call):
        return not _nombra(valor.func, alias) and any(_nombra(argumento, alias) for argumento in valor.args)
    return _nombra(valor, alias)


def _es_envoltorio(funcion, alias):
    """Devuelve lo que le da el redactor, directamente o tras guardarlo en una variable."""
    def llama(valor):
        return isinstance(valor, ast.Call) and _nombra(valor.func, alias)
    limpios = {n.id for nodo in ast.walk(funcion) if isinstance(nodo, ast.Assign) and llama(nodo.value)
               for destino in nodo.targets for n in ast.walk(destino) if isinstance(n, ast.Name)}
    return any(isinstance(n, ast.Return) and (llama(n.value) or isinstance(n.value, ast.Name) and n.value.id in limpios)
               for n in ast.walk(funcion))


def _alias_del_fichero(arbol):
    """Los nombres del módulo (o `self.x` de sus clases) que valen lo mismo que el redactor: alias y envoltorios.

    Un envoltorio es una función que devuelve lo que le da el redactor. Solo se mira dentro del fichero: si otro usa ese
    envoltorio, como pasa con `scrub` y `whole`, hay que añadirlo a mano a `REDACTOR`."""
    alias, antes = {a.asname for nodo in arbol.body if isinstance(nodo, ast.ImportFrom) for a in nodo.names
                    if a.asname and a.name in REDACTOR}, None
    cuerpos = [("", arbol.body), *(("self.", nodo.body) for nodo in arbol.body if isinstance(nodo, ast.ClassDef))]
    while antes != alias:
        antes = set(alias)
        for prefijo, cuerpo in cuerpos:
            for nodo in cuerpo:
                if isinstance(nodo, ast.Assign) and _es_el_redactor(nodo.value, alias):
                    alias.update(prefijo + destino.id for destino in nodo.targets if isinstance(destino, ast.Name))
                elif isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef)) and _es_envoltorio(nodo, alias):
                    alias.add(prefijo + nodo.name)
    return alias


def consumidores(texto):
    """`{función: código}` de lo que nombra al redactor, también con un alias o un envoltorio del mismo fichero."""
    hallados, arbol = {}, ast.parse(texto)
    alias = _alias_del_fichero(arbol)

    def visitar(nodo, ruta, dueno):
        for hijo in ast.iter_child_nodes(nodo):
            aqui, quien = ruta, dueno
            if isinstance(hijo, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                aqui, quien = f"{ruta}.{hijo.name}".lstrip("."), hijo
            if _nombra(hijo, alias):
                hallados[aqui or "<modulo>"] = "" if quien is None else ast.get_source_segment(texto, quien)
            visitar(hijo, aqui, quien)
    visitar(arbol, "", None)
    return hallados


def _ficheros(*extensiones):
    for carpeta in CARPETAS:
        for ruta in sorted((RAIZ / carpeta).rglob("*")):
            rel = ruta.relative_to(RAIZ).as_posix()
            if (ruta.suffix in extensiones and ruta.is_file() and rel not in PROPIOS and not ruta.name.startswith("test_")
                    and "/fixtures/" not in rel and "/node_modules/" not in rel and "/__pycache__/" not in rel):
                yield rel, ruta.read_text(encoding="utf-8", errors="replace")


REALES = {(rel, funcion): codigo for rel, texto in _ficheros(".py") for funcion, codigo in consumidores(texto).items()}


def test_todas_las_funciones_que_llaman_al_redactor_estan_clasificadas():
    assert not set(REALES) - set(DECLARADO), f"sin clasificar: {sorted(set(REALES) - set(DECLARADO))}"
    assert not set(DECLARADO) - set(REALES), f"ya no existen: {sorted(set(DECLARADO) - set(REALES))}"


def test_quien_guarda_ejecuta_o_hace_aprobar_pregunta_por_el_recorte():
    mudas = [clave for clave, clase in DECLARADO.items()
             if clase in ("rechaza", "avisa") and not any(p in REALES.get(clave, "") for p in PREGUNTA)]
    assert not mudas, mudas


def test_quien_hace_aprobar_dice_si_lo_que_ensena_es_el_texto_exacto():
    funciones = [clave for clave, clase in DECLARADO.items() if clase == "aprueba"]
    assert len(funciones) == 4 and all("exact" in REALES.get(clave, "") for clave in funciones), funciones


def test_un_consumidor_nuevo_se_detecta_en_cualquier_forma_de_llamada():
    for codigo in ("def nueva(t):\n    return modulo.redactar(t)", "def nueva(t):\n    f = redact.redactar\n    return f(t)",
                   "def nueva(t):\n    return getattr(m, 'redactar')(t)", "class nueva:\n    x = redactar",
                   "from redact import redactar as ocultar\ndef nueva(t):\n    return ocultar(t)"):
        assert "nueva" in consumidores(codigo), codigo


@pytest.mark.parametrize("codigo", [
    "from redact import redactar as ocultar\ndef nueva(t):\n    guardar(ocultar(t))",
    "ocultar = m.redactar\ndef nueva(t):\n    guardar(ocultar(t))",
    "ocultar = getattr(m, 'redactar')\ndef nueva(t):\n    guardar(ocultar(t))",
    "ocultar = partial(m.redactar)\notro = ocultar\ndef nueva(t):\n    guardar(otro(t))",
    "ocultar = lambda t: m.redactar(t)\ndef nueva(t):\n    guardar(ocultar(t))",
    "def limpio(t):\n    claro, _ = m.revisar(t)\n    return claro\ndef nueva(t):\n    guardar(limpio(t))",
    "def limpio(t):\n    return m.redactar(t)\ndef nueva(t):\n    guardar(limpio(t))",
    "class A:\n    def limpio(self, t):\n        return m.redactar(t)\n    def nueva(self, t):\n        guardar(self.limpio(t))",
])
def test_un_alias_o_un_envoltorio_del_mismo_fichero_no_esconde_al_consumidor(codigo):
    assert {"nueva", "A.nueva"} & set(consumidores(codigo)), codigo


def test_llamar_al_redactor_y_usar_el_resultado_no_crea_un_alias():
    assert set(consumidores("def a(t):\n    texto = m.redactar(t)\ndef b(texto):\n    return texto")) == {"a"}


def test_ningun_otro_lenguaje_ni_fichero_decide_por_su_cuenta():
    """Fuera de Python nadie usa el redactor, y nadie más busca la línea BEGIN de una clave."""
    assert not [rel for rel, texto in _ficheros(".js", ".mjs", ".cjs", ".ts", ".sh") if "redact.py" in texto or "BEGIN [" in texto]
    assert not [rel for rel, texto in _ficheros(".py") if "-----BEGIN" in texto]
