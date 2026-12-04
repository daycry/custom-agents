#!/usr/bin/env python3
"""hooks/hooks.json en exec form (session-end-durable-capture T-03, CA-09):
`SessionEnd` declara `command: node` + `args: [launcher, script]` (no una línea de shell) y `timeout: 5` (era
45: el trabajo pesado ya no corre en el teardown). `scripts/lint_plugin.py` sigue resolviendo el
script referenciado en `args` (antes solo miraba `command`). Ejecutar:
python3 -m pytest -q tests/test_hooks_config.py"""
import importlib.util
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOKS_JSON = os.path.join(ROOT, "hooks", "hooks.json")
LINT_SCRIPT = os.path.join(ROOT, "scripts", "lint_plugin.py")

spec = importlib.util.spec_from_file_location("lint_plugin_hooks", LINT_SCRIPT)
lint_plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lint_plugin)


def _session_end_hook():
    data = json.load(open(HOOKS_JSON, encoding="utf-8"))
    grupos = data["hooks"]["SessionEnd"]
    return grupos[0]["hooks"][0]


def test_session_end_usa_exec_form_con_timeout_5():
    h = _session_end_hook()
    assert h["type"] == "command"
    assert h["command"] == "node"
    assert h["args"] == ["${CLAUDE_PLUGIN_ROOT}/hooks/run-hook.mjs", "session-journal.sh"]
    assert h["timeout"] == 5


def test_lint_plugin_resuelve_el_script_referenciado_en_args():
    """El linter escanea `args` además de `command`: sin ese escaneo, `command: bash` solo no
    referencia ningún fichero del repo y el guardarrail de rutas rotas quedaría ciego a esta forma."""
    errs, warns = lint_plugin.lint_hooks(ROOT)
    assert not any("session-journal.sh" in e for e in errs), errs


def test_lint_plugin_da_error_si_el_script_de_args_no_existe(tmp_path):
    (tmp_path / "hooks").mkdir()
    (tmp_path / "hooks" / "hooks.json").write_text(json.dumps({
        "hooks": {"SessionEnd": [{"hooks": [
            {"type": "command", "command": "bash", "args": ["${CLAUDE_PLUGIN_ROOT}/hooks/no-existe.sh"], "timeout": 5}
        ]}]}
    }), encoding="utf-8")
    errs, warns = lint_plugin.lint_hooks(str(tmp_path))
    assert any("hooks/no-existe.sh" in e and "no existe" in e for e in errs), errs


def test_session_start_declares_thirty_second_timeout():
    with open(HOOKS_JSON, encoding="utf-8") as source:
        config = json.load(source)
    assert config["hooks"]["SessionStart"][0]["hooks"][0].get("timeout") == 30


def _registered(config, event):
    return [(g.get("matcher"), h) for g in config["hooks"].get(event, []) for h in g["hooks"]]


def test_async_prompt_capture_does_not_hold_the_turn():
    """plugin-audit-2 T-24 (4.8): la captura de `UserPromptSubmit` no emite nada (su stdout sería contexto),
    así que el turno no espera por ella (`async: true`); conserva su `timeout: 5`."""
    with open(HOOKS_JSON, encoding="utf-8") as source:
        config = json.load(source)
    hooks = [h for _, h in _registered(config, "UserPromptSubmit")]
    assert [h.get("async") for h in hooks] == [True]
    assert hooks[0]["command"].endswith(" user-prompt-capture.sh") and hooks[0]["timeout"] == 5


def test_async_prompt_one_post_edit_handler():
    """plugin-audit-2 T-24 (4.8): una edición lanza UN solo `node` síncrono (`post-edit`: marca de
    documentación en el propio launcher + `ledger-post.py` solo si toca un `tasks.md`); la actividad
    opcional sigue en su grupo asíncrono de toda herramienta."""
    with open(HOOKS_JSON, encoding="utf-8") as source:
        config = json.load(source)
    edit = [h for matcher, h in _registered(config, "PostToolUse") if matcher == "Write|Edit|MultiEdit"]
    assert [h["command"].rsplit(" ", 1)[-1] for h in edit] == ["post-edit"]
    assert not edit[0].get("async")
    commands = [h["command"] for _, h in _registered(config, "PostToolUse")]
    assert not any(c.endswith((" mark-docs-pending.sh", " ledger-post.py")) for c in commands)


# plugin-audit-2 T-25 (4.2): los cuatro alias shell que el launcher nunca ejecutaba (los lanza como un
# Python contenido) se retiran; sus NOMBRES siguen siendo las identidades de hook en los tres runtimes.
T25_ALIAS = ("session-context.sh", "session-journal.sh", "subagent-progress.sh", "user-prompt-capture.sh")


def test_t25_los_cuatro_alias_shell_no_existen_y_conservan_su_identidad():
    presentes = [nombre for nombre in T25_ALIAS if os.path.exists(os.path.join(ROOT, "hooks", nombre))]
    assert presentes == [], f"alias shell retirados que siguen en hooks/: {presentes}"
    registrados = open(HOOKS_JSON, encoding="utf-8").read()
    codex = open(os.path.join(ROOT, "interop", "codex", "hooks.json"), encoding="utf-8").read()
    opencode = open(os.path.join(ROOT, "hooks", "opencode-plugin.js"), encoding="utf-8").read()
    launcher = open(os.path.join(ROOT, "hooks", "run-hook.mjs"), encoding="utf-8").read()
    for nombre in T25_ALIAS:
        # OpenCode no tiene evento de fin de subagente: registra las otras tres identidades.
        assert nombre in registrados and nombre in codex, nombre
        assert (nombre in opencode) == (nombre != "subagent-progress.sh"), nombre
        assert "'" + nombre + "'" in launcher, f"el launcher ya no reconoce {nombre}"
    # El launcher solo pasa por bash (`runtime-entry.sh`) a los shells que quedan; los cuatro van a Python.
    assert registrados.count(".sh") == codex.count(".sh") == 4


def test_t25_fix1_gap5_conventions_describen_la_suite_de_hooks_como_es():
    """plugin-audit-2 T-25 fix1 (gap 5): la suite de hooks ya no lanza solo `bash`; los cuatro alias van por
    `node hooks/run-hook.mjs` y los shells que quedan, por `bash`. Español y espejo inglés."""
    for rel, viejo in (("docs/CONVENTIONS.md", "lanza cada `hooks/*.sh` con `bash`"),
                       ("docs/en/CONVENTIONS.md", "runs every `hooks/*.sh` with `bash`")):
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            linea = next(l for l in f if "tests/test_hooks_shell.py" in l)
        assert viejo not in linea, rel
        assert "node hooks/run-hook.mjs" in linea and "`bash`" in linea, rel
