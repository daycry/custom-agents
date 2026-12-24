#!/usr/bin/env python3
"""Cada función que llama al redactor dice qué hace con el resultado. Ejecutar:
python -m pytest -q agent-kits/shared/test_inventario_de_consumidores_del_redactor.py

`redactar` puede ocultar desde una línea BEGIN sin cierre hasta el final. Eso vale para mostrar o enviar; quien guarda, ejecuta o
hace aprobar tiene que preguntar antes a `redact.motivo_de_recorte`. Una función nueva que llame al redactor rompe esta prueba
hasta que alguien la clasifique:

- `rechaza`: guarda, entrega a un agente o hace aprobar. Pregunta por el recorte y rechaza.
- `intacto`: rechaza si la redacción cambia CUALQUIER cosa, así que nunca usa un texto recortado.
- `avisa`: no puede rechazar (un hook, un registro que se deriva solo) y dice que falta texto.
- `envia`: sale a un servidor. `redactar_para` lanza un error con una clave sin cierre.
- `extracto`: guarda un resumen corto que por contrato no es el texto entero.
- `muestra`: pantalla, informe o cita. La marca de redacción queda a la vista.
"""
import ast
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
CARPETAS = ("agent-kits", "skills", "hooks", "scripts", "statusline", "install", "interop", "evals")
REDACTOR = {"redactar", "redactar_para", "redactar_estructura_para", "redactar_valores", "preparar_envio", "scrub", "whole"}
PREGUNTA = ("motivo_de_recorte", "whole(", "_entero(", "cut_reason(")
PROPIOS = {"agent-kits/shared/redact.py", "agent-kits/shared/redact_comprobador.py"}
PANEL = "skills/plugin-panel/scripts/"

INVENTARIO = {
    "agent-kits/shared/agent-activity-store.py": {"extracto": "summarize"},
    "agent-kits/shared/capability-route.py": {"muestra": "_redact"},
    "agent-kits/shared/code-context.py": {"muestra": "main query_graph"},
    "agent-kits/shared/context-footprint.py": {"muestra": "main"},
    "agent-kits/shared/doctor.py": {"muestra": "_config_error_parts bloque_modelos_locales main"},
    "agent-kits/shared/file-context.py": {"muestra": "reserve"},
    "agent-kits/shared/integration-route.py": {"intacto": "route"},
    "agent-kits/shared/journal-prompt.py": {"extracto": "_texto_capturable redactar registro_heredado"},
    "agent-kits/shared/journal.py": {"avisa": "draft", "extracto": "<modulo> _parsear_ia continuidad_de", "muestra": "_public_entry public_text"},
    "agent-kits/shared/knowledge-curation.py": {"rechaza": "_entero", "intacto": "export_package", "muestra": "_caught"},
    "agent-kits/shared/knowledge-find.py": {
        "muestra": "_consultar_backend _imprimir_resultado _normalizar_respuesta_generada acierto_remoto"},
    "agent-kits/shared/knowledge-view.py": {"muestra": "query.clean", "intacto": "journal_citations"},
    "agent-kits/shared/ledger-write.py": {"intacto": "single_line"},
    "agent-kits/shared/plan-review.py": {"rechaza": "_whole _view"},
    "agent-kits/shared/project-pieces.py": {"muestra": "<modulo>"},
    "agent-kits/shared/source-snapshot.py": {"intacto": "collect", "muestra": "main"},
    "evals/run.py": {"muestra": "_texto_cleanup_seguro"},
    "hooks/ledger-post.py": {"muestra": "process_payload"},
    "skills/jira-sync/scripts/jira-flow.py": {"avisa": "construir_plan", "envia": "_buscar_op _contexto_alta"},
    "skills/knowledge-category-template/scripts/category-template.py": {"rechaza": "_plan", "muestra": "main"},
    "skills/knowledge-services/backends/_projection.py": {"envia": "clean"},
    "skills/knowledge-services/backends/kairos.py": {
        "envia": "_aviso_documental _cambios_rebuild _documento _extracto_episodico _redactar_episodio",
        "muestra": "_codigo_servidor _mostrable"},
    "skills/knowledge-services/scripts/episodic-sync.py": {"muestra": "_breve _linea_verbosa main"},
    "skills/outcome-evals/scripts/report_outcomes.py": {"muestra": "_redact.clean"},
    "skills/training-data-services/scripts/export-cases.py": {"avisa": "_limpio"},
    PANEL + "build_panel.py": {"muestra": "_cartera_exportada _load_redactor _memoria_exportada _planes_exportados build_inventory main"},
    PANEL + "console_claude.py": {"muestra": "discover"},
    PANEL + "console_codex.py": {"muestra": "discover"},
    PANEL + "console_opencode.py": {"muestra": "discover"},
    PANEL + "console_common.py": {"muestra": "scrub", "rechaza": "whole"},
    PANEL + "console_service.py": {
        "rechaza": "Service.prepare",
        "muestra": "Service.activity Service.activity_run Service.catalog.compute Service.document Service.memory.compute "
                   "Service.memory_query Service.public Service.resolve_transitions"},
    PANEL + "console_sessions.py": {
        "rechaza": "SessionManager.answer SessionManager.create SessionManager.emit SessionManager.send",
        "muestra": "SessionManager.__init__ SessionManager.get"},
    PANEL + "console_state.py": {"rechaza": "Notes.add", "avisa": "Notes.list"},
    PANEL + "console_transport.py": {"muestra": "LineProcess._stderr"},
    PANEL + "console_workspaces.py": {"muestra": "Workspace.public"},
    PANEL + "panel_data.py": {
        "muestra": "RutasDatos._progress RutasDatos._recalcular_cartera RutasDatos._recalcular_memoria RutasDatos.actividad_run "
                   "RutasDatos.actividad_runs RutasDatos.memory RutasDatos.plan RutasDatos.tarea _entradas_memoria _identidad_saneada "
                   "_plan_body _redactado _scrub_history.clean _scrub_memoria _scrub_memoria.ident _scrub_memoria.iniciativa _scrubbed "
                   "_tarea_body progress_snapshot.clean"},
    PANEL + "serve_panel.py": {"muestra": "PanelServer.review create_server run"},
}
DECLARADO = {(fichero, funcion): clase for fichero, clases in INVENTARIO.items() for clase, funciones in clases.items()
             for funcion in funciones.split()}


def consumidores(texto):
    """`{función: código}` de lo que nombra al redactor: un atributo, un nombre leído o el nombre dado a `getattr`."""
    hallados = {}

    def visitar(nodo, ruta, dueno):
        for hijo in ast.iter_child_nodes(nodo):
            aqui, quien = ruta, dueno
            if isinstance(hijo, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                aqui, quien = f"{ruta}.{hijo.name}".lstrip("."), hijo
            nombre = (hijo.attr if isinstance(hijo, ast.Attribute) else hijo.id if isinstance(hijo, ast.Name)
                      and isinstance(hijo.ctx, ast.Load) else hijo.value if isinstance(hijo, ast.Constant) else None)
            if isinstance(nombre, str) and nombre in REDACTOR:
                hallados[aqui or "<modulo>"] = "" if quien is None else ast.get_source_segment(texto, quien)
            visitar(hijo, aqui, quien)
    visitar(ast.parse(texto), "", None)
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


def test_un_consumidor_nuevo_se_detecta_en_cualquier_forma_de_llamada():
    for codigo in ("def nueva(t):\n    return modulo.redactar(t)", "def nueva(t):\n    f = redact.redactar\n    return f(t)",
                   "def nueva(t):\n    return getattr(m, 'redactar')(t)", "class nueva:\n    x = redactar"):
        assert set(consumidores(codigo)) == {"nueva"}


def test_ningun_otro_lenguaje_ni_fichero_decide_por_su_cuenta():
    """Fuera de Python nadie usa el redactor, y nadie más busca la línea BEGIN de una clave."""
    assert not [rel for rel, texto in _ficheros(".js", ".mjs", ".cjs", ".ts", ".sh") if "redact.py" in texto or "BEGIN [" in texto]
    assert not [rel for rel, texto in _ficheros(".py") if "-----BEGIN" in texto]
