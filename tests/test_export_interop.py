#!/usr/bin/env python3
"""Suite de la INTEROP con Codex y OpenCode (`scripts/export-interop.py`).

Cubre las tres cosas que pueden romper la importación del plugin en otra herramienta:

1. **Sincronía** — el árbol generado refleja las piezas del repo (`--check` en verde). Es la
   misma puerta que corre CI y `release.py`: si alguien toca un agente y no regenera, falla aquí.
2. **Formato** — lo generado es válido y COMPLETO para cada runtime: TOML parseable con las tres
   claves obligatorias de Codex, frontmatter con `description` en OpenCode, manifiesto con los
   punteros que Codex lee, hooks solo con eventos que Codex dispara de verdad.
3. **Invariantes que no se pueden perder al traducir** — el `reviewer` declara límites reales
   de permisos por runtime, y ninguna `description` de skill pasa del tope de OpenCode
   (1.024 caracteres): pasarse no es un aviso, es una skill que NO carga.

Ejecutar: python3 -m pytest -q tests/test_export_interop.py   (o `python3 tests/test_export_interop.py`)
"""
import importlib.util
import json
import os
import re
import sys
import tomllib

import pytest

for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Tope de `description` de una skill en OpenCode (doc oficial: «1-1024 characters»).
OPENCODE_DESC_MAX = 1024
# Eventos verificados en la documentación oficial de Codex, 2026-10-06.
CODEX_EVENTOS_OK = {"SessionStart", "UserPromptSubmit", "SubagentStop", "SessionEnd",
                    "PreToolUse", "PostToolUse", "Stop", "PreCompact", "PostCompact",
                    "SubagentStart", "PermissionRequest"}


def _mod():
    p = os.path.join(ROOT, "scripts", "export-interop.py")
    spec = importlib.util.spec_from_file_location("export_interop", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


MOD = _mod()


def test_opencode_default_roles_do_not_override_native_model_or_generation_settings():
    """Logical Claude tiers do not impose a sampling proxy on another runtime."""
    exports = MOD.generar(ROOT)
    agents = {path: text for path, text in exports.items() if path.startswith('interop/opencode/agents/')}
    assert agents
    for path, text in agents.items():
        header, _ = MOD.partir_frontmatter(text)
        fields = set(re.findall(r'^([A-Za-z_]\w*):', header, re.M))
        assert 'request' not in fields and 'model' not in fields, f'{path}: generated role must inherit native model and generation defaults'
        assert 'permissions' in fields and 'mode' in fields


def test_opencode_agents_use_native_fields_and_preserve_observed_semantics():
    """Own agent files load through the V2 schema with the same request and permission rules."""
    with open(os.path.join(ROOT, 'tests/fixtures/opencode-v2-agent-contract.json'), encoding='utf8') as stream:
        contract = json.load(stream)
    exports = MOD.generar(ROOT)
    agents = {path: text for path, text in exports.items() if path.startswith('interop/opencode/agents/')}
    assert len(agents) == len(contract['owned_semantics'])
    for path, text in agents.items():
        block, body = MOD.partir_frontmatter(text)
        fields = set(re.findall(r'^([A-Za-z_]\w*):', block, re.M))
        assert fields <= set(contract['native_config_fields']), f'{path}: non-native agent fields {fields - set(contract["native_config_fields"])}'
        assert 'permissions' in fields, f'{path}: native permissions required'
        expected = contract['owned_semantics'][os.path.basename(path)[:-3]]
        assert MOD.campo(block, 'mode') == expected['mode']
        description = json.loads(re.search(r'^description:\s*(.*)$', block, re.M).group(1))
        assert description == expected['description']
        if expected.get('description_reference'):
            assert expected['description_reference'] in body
            with open(os.path.join(ROOT, expected['description_reference']), encoding='utf8') as stream:
                assert expected['description_body'] in stream.read()
        elif expected.get('description_body'):
            assert expected['description_body'] in body
        assert 'request' not in fields and 'model' not in fields
        permissions = json.loads(MOD.campo(block, 'permissions'))
        assert permissions == expected['permissions']
        assert all(set(rule) == {'action', 'resource', 'effect'} for rule in permissions)


def test_opencode_skill_examples_match_observed_native_tool_contract():
    """Every generated adaptation supplies the native V2 skill tool's required ID."""
    with open(os.path.join(ROOT, 'tests/fixtures/opencode-v2-skill-contract.json'), encoding='utf8') as stream:
        contract = json.load(stream)
    schema = contract['parameters']
    exports = MOD.generar(ROOT)
    adapted = {path: text for path, text in exports.items()
               if path.startswith(('interop/opencode/agents/', 'interop/opencode/commands/'))}
    assert adapted, 'No native role or command instructions checked'
    for path, text in adapted.items():
        examples = re.findall(r'skill\(\{\s*(\w+)\s*:\s*"([^"]+)"\s*\}\)', text)
        assert examples, f'{path}: missing concrete native skill example'
        for key, value in examples:
            payload = {key: value}
            assert set(schema['required']) <= payload.keys(), f'{path}: native skill tool requires {schema["required"]}, got {payload}'
            assert set(payload) <= schema['properties'].keys(), f'{path}: unsupported native skill field {key}'
            assert schema['properties'][key]['type'] == 'string' and isinstance(value, str)


@pytest.mark.parametrize("runtime", ["Codex", "OpenCode"])
def test_curator_keeps_service_decisions_without_direct_edit_permissions(runtime):
    frontmatter = "description: Curator\ntools: Read, Glob, Grep, Bash"
    body = "Curator ejecuta knowledge-curation.py apply y recover.\n"
    rendered = (MOD.codex_agente if runtime == "Codex" else MOD.opencode_agente)("knowledge-curator", frontmatter, body)
    prompt = tomllib.loads(rendered)["developer_instructions"] if runtime == "Codex" else rendered
    assert "knowledge-curation.py" in prompt and "apply" in prompt and "recover" in prompt
    assert "servicio compartido" in MOD.guardrail_de("knowledge-curator", ["Read", "Glob", "Grep", "Bash"], runtime)
    assert MOD.guardrail_de("knowledge-curator", ["Read", "Glob", "Grep", "Bash"], runtime) != MOD.GUARDRAIL_SOLO_LECTURA[runtime]
    assert MOD.guardrail_de("reviewer", ["Read", "Glob", "Grep", "Bash"], runtime) == MOD.GUARDRAIL_SOLO_LECTURA[runtime]
    if runtime == "OpenCode":
        permissions = MOD.permisos_opencode(["Read", "Glob", "Grep", "Bash"])
        assert permissions["edit"] == "deny" and permissions["shell"] == "allow"


def test_native_roles_map_and_exports_use_exact_owned_ids():
    plan = MOD.generar(ROOT)
    assert 'agent-kits/shared/native-roles.json' in plan
    mapping = json.loads(plan['agent-kits/shared/native-roles.json'])
    roles = [n for n, _, _ in MOD.piezas(ROOT, 'agents')]
    assert mapping == {'schema_version': 1, 'runtimes': {
        runtime: {n: ('custom-agents:' if runtime == 'claude' else 'custom-agents-') + n
                  for n in roles} for runtime in ('claude', 'codex', 'opencode')}}
    for role in roles:
        native = mapping['runtimes']['codex'][role]
        assert tomllib.loads(plan[f'interop/codex/agents/{native}.toml'])['name'] == native
        assert f'interop/opencode/agents/{native}.md' in plan
        assert f'interop/codex/agents/{role}.toml' not in plan


def test_delegation_adapts_owned_ids_without_rewriting_source_body():
    body = 'Delegate reviewer. Read agents/reviewer.md and user-reviewer instructions.\n'
    codex = MOD.codex_agente('architect', 'description: Own\ntools: Read, Agent', body)
    assert 'spawn_agent' in codex and 'agent_type' in codex
    assert 'reviewer → `custom-agents-reviewer`' in codex
    assert body in codex
    opencode = MOD.opencode_agente('architect', 'description: Own\ntools: Read, Agent', body)
    assert '`subagent`' in opencode and 'agent: "custom-agents-reviewer"' in opencode
    assert body in opencode


def test_only_agents_with_the_agent_tool_receive_the_delegation_instruction():
    """Audit H-47: nine of ten OpenCode agents denied `subagent` and were still told to delegate."""
    exports = MOD.generar(ROOT)
    can_delegate = 0
    for nombre, bloque, _ in MOD.piezas(ROOT, 'agents'):
        delegates = 'Agent' in MOD.tools_de(bloque)
        can_delegate += delegates
        native = 'custom-agents-' + nombre
        codex = exports[f'interop/codex/agents/{native}.toml']
        opencode = exports[f'interop/opencode/agents/{native}.md']
        for runtime, text in (('codex', codex), ('opencode', opencode)):
            assert ('Delegar en otro agente' in text) is delegates, (runtime, nombre)
            assert ('se resuelven con este mapa' in text) is delegates, (runtime, nombre)
        assert ('spawn_agent' in codex) is delegates, nombre
        assert ('`subagent`' in opencode) is delegates, nombre
    assert can_delegate >= 1       # nemesis keeps the instruction


def test_obsolete_generated_exports_are_removed_without_touching_unowned_files(tmp_path, capsys):
    own = tmp_path / 'interop/codex/agents/architect.toml'
    own.parent.mkdir(parents=True)
    own.write_text(MOD.cabecera('toml', 'agents/architect.md') + 'old export\n', encoding='utf8')
    user = tmp_path / 'interop/codex/agents/consumer.toml'
    user.write_text('name = "consumer"\n', encoding='utf8')
    plan = {'interop/codex/agents/custom-agents-architect.toml': 'new export\n'}
    assert MOD.comprobar(str(tmp_path), plan) == 1
    assert 'OBSOLETO' in capsys.readouterr().out
    assert MOD.escribir(str(tmp_path), plan, quiet=True) == 0
    assert not own.exists() and user.read_text(encoding='utf8') == 'name = "consumer"\n'
    assert MOD.comprobar(str(tmp_path), plan) == 0


def test_retired_opencode_command_is_reported_and_removed_only_with_matching_marker(tmp_path, capsys):
    folder = tmp_path / "interop/opencode/commands"
    folder.mkdir(parents=True)
    retired = folder / "retired-demo.md"
    marker = MOD.cabecera("html", "commands/retired-demo.md")
    retired.write_text("---\ndescription: Old command\n---\n\n" + marker, encoding="utf-8")
    foreign = folder / "local.md"
    foreign.write_text(marker, encoding="utf-8")

    assert MOD.comprobar(str(tmp_path), {}) == 1
    assert "OBSOLETO      interop/opencode/commands/retired-demo.md" in capsys.readouterr().out
    assert MOD.escribir(str(tmp_path), {}, quiet=True) == 0
    assert not retired.exists()
    assert foreign.read_text(encoding="utf-8") == marker
    assert MOD.comprobar(str(tmp_path), {}) == 0


def _enlazar(tipo, destino, enlace):
    """Crea el enlace o salta con motivo (Windows sin privilegio de symlink).

    Un directorio padre enlazado se prueba en Windows con una junction, que no pide privilegio."""
    try:
        if tipo == "hardlink":
            os.link(destino, enlace)
        elif tipo == "padre" and os.name == "nt":
            import _winapi
            _winapi.CreateJunction(str(destino), str(enlace))
        else:
            os.symlink(destino, enlace, target_is_directory=(tipo == "padre"))
    except (OSError, NotImplementedError) as exc:
        pytest.skip("el sistema no permite crear el enlace (%s): se confirma en Linux" % exc)


@pytest.mark.parametrize("tipo", ["symlink", "padre", "hardlink"])
def test_check_rechaza_destino_enlazado_como_la_escritura(tmp_path, capsys, tipo):
    """`--check` aplica `_regular_export_path` igual que `escribir`: un export con el contenido
    correcto pero enlazado (él o un ancestro) no está al día (auditoria-astra T-07, hallazgo 22)."""
    rel = "interop/codex/agents/custom-agents-demo.toml"
    contenido = "export al dia\n"
    raiz = tmp_path / "repo"
    fuera = tmp_path / "fuera"
    (fuera / "agents").mkdir(parents=True)
    (fuera / "agents" / "custom-agents-demo.toml").write_text(contenido, encoding="utf8")
    if tipo == "padre":
        (raiz / "interop/codex").mkdir(parents=True)
        _enlazar(tipo, fuera / "agents", raiz / "interop/codex/agents")
    else:
        (raiz / "interop/codex/agents").mkdir(parents=True)
        _enlazar(tipo, fuera / "agents" / "custom-agents-demo.toml", raiz / rel)
    assert MOD.leer(str(raiz / rel)) == contenido       # el contenido, por sí solo, «está al día»
    assert MOD.comprobar(str(raiz), {rel: contenido}) == 1
    salida = capsys.readouterr().out
    assert "NO REGULAR    %s" % rel in salida, salida
    assert "al día" not in salida


@pytest.mark.parametrize('quote', ['', '"'])
def test_codex_exports_known_launcher_runtime_and_pretool_registration(tmp_path, quote):
    (tmp_path / 'hooks').mkdir()
    command = 'node "${CLAUDE_PLUGIN_ROOT}/hooks/run-hook.mjs" ' + quote + 'session-context.sh' + quote
    guard = 'node "${CLAUDE_PLUGIN_ROOT}/hooks/run-hook.mjs" ' + quote + 'native-guardrail' + quote + ' --runtime=claude'
    src = {'hooks': {'SessionStart': [{'hooks': [{'command': command, 'timeout': 5}]}],
                     'PreToolUse': [{'matcher': 'Write|Bash', 'hooks': [{'command': guard, 'timeout': 5}]}]}}
    (tmp_path / 'hooks/hooks.json').write_text(json.dumps(src), encoding='utf8')
    hooks = json.loads(MOD.codex_hooks_json(str(tmp_path)))['hooks']
    assert hooks['SessionStart'][0]['hooks'][0]['command'] == command + ' --runtime=codex'
    assert hooks['PreToolUse'][0]['matcher'] == '^(Bash|apply_patch|PowerShell)$'
    assert hooks['PreToolUse'][0]['hooks'][0]['command'] == guard.replace('--runtime=claude', '--runtime=codex')


ACTIVIDAD = 'node "${CLAUDE_PLUGIN_ROOT}/hooks/run-hook.mjs" agent-activity'


def _grupos_actividad(grupos):
    return [g for g in grupos if g["hooks"] and all("agent-activity" in h["command"] for h in g["hooks"])]


def test_codex_activity_group_keeps_its_matcher_async_and_drops_failure(tmp_path):
    """panel-redesign T-45: el grupo `PostToolUse` de actividad conserva su matcher (sin matcher =
    toda herramienta) y su `async`; los demás grupos `PostToolUse` siguen con `^apply_patch$`;
    `PostToolUseFailure` no existe en Codex y se omite."""
    (tmp_path / 'hooks').mkdir()
    act = {'type': 'command', 'command': ACTIVIDAD, 'async': True, 'timeout': 5}
    src = {'hooks': {
        'PostToolUse': [
            {'matcher': 'Write|Edit|MultiEdit', 'hooks': [{'type': 'command', 'command':
                'node "${CLAUDE_PLUGIN_ROOT}/hooks/run-hook.mjs" progress-line.sh'}]},
            {'hooks': [dict(act)]},
            {'matcher': 'Bash', 'hooks': [dict(act)]}],
        'PostToolUseFailure': [{'hooks': [dict(act)]}]}}
    (tmp_path / 'hooks/hooks.json').write_text(json.dumps(src), encoding='utf8')
    hooks = json.loads(MOD.codex_hooks_json(str(tmp_path)))['hooks']
    assert 'PostToolUseFailure' not in hooks
    post = hooks['PostToolUse']
    assert post[0]['matcher'] == '^apply_patch$'
    assert 'matcher' not in post[1] and post[2]['matcher'] == 'Bash'
    for g in post[1:]:
        assert g['hooks'] == [{'type': 'command', 'command': ACTIVIDAD + ' --runtime=codex',
                               'async': True, 'timeout': 5, 'statusMessage': 'Record agent activity'}]


def test_codex_mixed_group_with_activity_is_not_an_activity_group(tmp_path):
    """Un grupo que mezcla actividad con otro hook no es «de actividad»: sigue con `^apply_patch$`."""
    (tmp_path / 'hooks').mkdir()
    src = {'hooks': {'PostToolUse': [{'hooks': [
        {'type': 'command', 'command': ACTIVIDAD, 'async': True},
        {'type': 'command', 'command': 'node "${CLAUDE_PLUGIN_ROOT}/hooks/run-hook.mjs" progress-line.sh'}]}]}}
    (tmp_path / 'hooks/hooks.json').write_text(json.dumps(src), encoding='utf8')
    hooks = json.loads(MOD.codex_hooks_json(str(tmp_path)))['hooks']
    assert hooks['PostToolUse'][0]['matcher'] == '^apply_patch$'


def test_real_hooks_register_async_tool_activity_and_codex_export_matches():
    """panel-redesign T-45 (O5): `hooks/hooks.json` registra `agent-activity` en `PostToolUse` (sin
    matcher) y en `PostToolUseFailure`, `async` y `timeout: 5`; el resto de grupos `PostToolUse` no
    cambia; `interop/codex/hooks.json` lo refleja sin `PostToolUseFailure`."""
    src = json.loads(leer("hooks/hooks.json"))["hooks"]
    for evento in ("PostToolUse", "PostToolUseFailure"):
        act = _grupos_actividad(src[evento])
        assert len(act) == 1, evento
        assert "matcher" not in act[0]
        assert act[0]["hooks"] == [{"type": "command", "command": ACTIVIDAD, "async": True, "timeout": 5}]
    otros = [g for g in src["PostToolUse"] if g not in _grupos_actividad(src["PostToolUse"])]
    assert [g["matcher"] for g in otros] == ["Write|Edit|MultiEdit"]
    assert not any(h.get("async") for g in otros for h in g["hooks"])
    codex = json.loads(leer("interop/codex/hooks.json"))["hooks"]
    assert "PostToolUseFailure" not in codex
    act = _grupos_actividad(codex["PostToolUse"])
    assert len(act) == 1 and "matcher" not in act[0]
    assert act[0]["hooks"] == [{"type": "command", "command": ACTIVIDAD + " --runtime=codex",
                              "async": True, "timeout": 5, "statusMessage": "Record agent activity"}]
    assert codex["PostToolUse"][0]["matcher"] == "^apply_patch$"


def test_opencode_v2_permission_actions_match_native_shell_and_subagent():
    permissions = MOD.permisos_opencode(['Read'])
    assert permissions['shell'] == 'deny' and permissions['subagent'] == 'deny'
    assert 'bash' not in permissions and 'task' not in permissions
    permissions = MOD.permisos_opencode(['Read', 'Bash', 'Agent'])
    assert permissions['shell'] == 'allow' and permissions['subagent'] == 'allow'


def test_guard_description_uses_the_same_native_map_as_exported_name():
    mapping = {'schema_version': 1, 'runtimes': {'codex': {'architect': 'custom-agents-own-architect'}}}
    exported = tomllib.loads(MOD.codex_agente('architect', 'description: Owned\ntools: Read, Edit', 'Own body', mapping))
    assert exported['name'] == 'custom-agents-own-architect'
    assert 'ID exacto `custom-agents-own-architect`' in exported['developer_instructions']
    assert '{native_id}' not in exported['developer_instructions']


def test_opencode_exporta_paquete_nativo_y_config_sin_instructions():
    plan = MOD.generar(ROOT)
    package = json.loads(plan['interop/opencode/plugins/custom-agents/package.json'])
    assert package['type'] == 'module' and package['main'] == 'index.js'
    assert 'interop/opencode/plugins/custom-agents/index.js' in plan
    assert 'interop/opencode/plugins/custom-agents-hooks.js' not in plan
    config = json.loads(plan['interop/opencode/opencode.json'])
    assert config['plugins'] == ['./.opencode/plugins/custom-agents']
    assert 'instructions' not in config


def test_exportacion_omite_escrituras_identicas_y_repara_cambios(tmp_path, monkeypatch):
    plan = {'interop/codex/hooks.json': '{}\n', 'interop/opencode/opencode.json': '{}\n'}
    assert MOD.escribir(str(tmp_path), plan, quiet=True) == 0
    writes = []
    replace = MOD.os.replace

    def observe(src, dest, *args, **kwargs):
        writes.append(dest.name)
        return replace(src, dest, *args, **kwargs)

    monkeypatch.setattr(MOD.os, 'replace', observe)
    assert MOD.escribir(str(tmp_path), plan, quiet=True) == 0
    assert writes == []
    (tmp_path / 'interop/codex/hooks.json').write_bytes(b'changed')
    assert MOD.escribir(str(tmp_path), plan, quiet=True) == 0
    assert writes == ['hooks.json']
    assert MOD.comprobar(str(tmp_path), plan) == 0


def test_exportacion_detecta_artefactos_ausentes_y_modificados(tmp_path, capsys):
    plan = {'interop/codex/hooks.json': '{"hooks": {}}\n', 'interop/opencode/opencode.json': '{}\n'}
    assert MOD.escribir(str(tmp_path), plan, quiet=True) == 0
    assert MOD.comprobar(str(tmp_path), plan) == 0
    (tmp_path / 'interop/codex/hooks.json').write_text('changed', encoding='utf8')
    (tmp_path / 'interop/opencode/opencode.json').unlink()
    assert MOD.comprobar(str(tmp_path), plan) == 1
    output = capsys.readouterr().out
    assert 'DESINCRONIZADO interop/codex/hooks.json' in output
    assert 'FALTA         interop/opencode/opencode.json' in output


@pytest.mark.parametrize('ruta', ['/home/alguien/repo/x.md', '/Users/alguien/repo/x.md',
                                  'C:\\Users\\alguien\\repo\\x.md', 'C:/Users/alguien/x.md'])
def test_check_falla_si_lo_generado_lleva_una_ruta_de_usuario_absoluta(tmp_path, capsys, ruta):
    """Lo generado viaja a otras máquinas: una ruta de home absoluta filtra un usuario y no resuelve
    en el destino. `--check` la denuncia aunque el fichero esté al día con su fuente."""
    plan = {'interop/opencode/commands/x.md': 'lee %s\n' % ruta, 'interop/codex/hooks.json': '{}\n'}
    assert MOD.escribir(str(tmp_path), plan, quiet=True) == 0
    assert MOD.comprobar(str(tmp_path), plan) == 1
    assert 'RUTA ABSOLUTA interop/opencode/commands/x.md:1' in capsys.readouterr().out


def test_check_no_confunde_rutas_relativas_ni_home_simbolico(tmp_path):
    plan = {'interop/opencode/commands/x.md': 'usa ~/.claude, $HOME/.codex y docs/Users/guia.md\n'}
    assert MOD.escribir(str(tmp_path), plan, quiet=True) == 0
    assert MOD.comprobar(str(tmp_path), plan) == 0


def test_indice_opencode_degrada_si_falta_el_kit(tmp_path):
    for folder in ('agents', 'commands', 'skills/demo'):
        (tmp_path / folder).mkdir(parents=True)
    (tmp_path / 'agents/demo.md').write_text('---\ndescription: Demo agent.\n---\nBody', encoding='utf8')
    (tmp_path / 'skills/demo/SKILL.md').write_text('---\nname: demo\ndescription: Demo skill.\n---\nBody', encoding='utf8')
    index = MOD.opencode_indice(str(tmp_path))
    assert '**Agentes**' in index and '**Skills**' in index
    assert 'Demo agent' in index and 'Demo skill' in index


def leer(rel):
    with open(os.path.join(ROOT, rel.replace("/", os.sep)), encoding="utf-8") as f:
        return f.read()


# --------------------------------------------------------------------- 1. sincronía

def test_arbol_generado_al_dia():
    """`--check` en verde: lo del disco == lo que produciría el generador ahora mismo."""
    plan = MOD.generar(ROOT)
    desincronizados = []
    for rel, contenido in plan.items():
        p = os.path.join(ROOT, rel.replace("/", os.sep))
        if not os.path.isfile(p):
            desincronizados.append("FALTA " + rel)
        elif leer(rel) != contenido:
            desincronizados.append("DISTINTO " + rel)
    assert not desincronizados, ("interop desincronizada; corre `python3 scripts/export-interop.py`:\n  "
                                 + "\n  ".join(desincronizados))


def test_generacion_determinista():
    """Dos generaciones seguidas dan exactamente el mismo árbol (ni fechas ni orden aleatorio)."""
    assert MOD.generar(ROOT) == MOD.generar(ROOT)


def test_cubre_todas_las_piezas():
    """Cada agente y cada comando del repo tiene su traducción en LOS DOS runtimes."""
    plan = MOD.generar(ROOT)
    agentes = [f[:-3] for f in sorted(os.listdir(os.path.join(ROOT, "agents"))) if f.endswith(".md")]
    comandos = [f[:-3] for f in sorted(os.listdir(os.path.join(ROOT, "commands"))) if f.endswith(".md")]
    faltan = [r for n in agentes for r in (f"interop/codex/agents/custom-agents-{n}.toml",
                                           f"interop/opencode/agents/custom-agents-{n}.md") if r not in plan]
    faltan += [r for n in comandos for r in (f"interop/codex/command-skills/custom-agents-{n}/SKILL.md",
                                             f"interop/opencode/commands/{n}.md") if r not in plan]
    assert not faltan, "piezas sin traducir: %s" % faltan


# --------------------------------------------------------------------- 2. formato

def test_codex_agentes_toml_valido():
    """TOML parseable con las tres claves que Codex exige, y `developer_instructions` con cuerpo."""
    base = os.path.join(ROOT, "interop", "codex", "agents")
    for fn in sorted(os.listdir(base)):
        with open(os.path.join(base, fn), "rb") as f:
            d = tomllib.load(f)
        for k in ("name", "description", "developer_instructions"):
            assert d.get(k), "%s: falta o está vacía la clave obligatoria `%s`" % (fn, k)
        assert d["name"] == fn[:-5], "%s: `name` debe coincidir con el fichero" % fn
        assert len(d["developer_instructions"]) > 500, "%s: cuerpo sospechosamente corto" % fn
        if "model_reasoning_effort" in d:
            assert d["model_reasoning_effort"] in ("low", "medium", "high", "xhigh", "max"), fn


def test_codex_manifiesto_apunta_a_lo_que_existe():
    m = json.loads(leer(".codex-plugin/plugin.json"))
    assert m["name"] == "custom-agents"
    for clave in ("skills", "hooks"):
        destinos = m[clave] if isinstance(m[clave], list) else [m[clave]]
        for destino in destinos:
            assert destino.startswith('./')
            assert os.path.exists(os.path.join(ROOT, destino[2:].replace("/", os.sep))), \
                "plugin.json `%s` apunta a %s, que no existe" % (clave, destino)
    # La versión no puede divergir del manifiesto de Claude Code (los bumpea `release.py` juntos).
    assert m["version"] == json.loads(leer(".claude-plugin/plugin.json"))["version"]
    assert m["interface"]["displayName"]


def test_codex_marketplace_valido():
    mk = json.loads(leer(".agents/plugins/marketplace.json"))
    assert mk["plugins"], "marketplace sin plugins"
    p = mk["plugins"][0]
    assert p["policy"]["installation"] in ("AVAILABLE", "INSTALLED_BY_DEFAULT", "NOT_AVAILABLE")
    # Codex ≥ 0.155 (esquema serde) solo admite estos dos valores: un `NONE` invalida el manifiesto
    # ENTERO y rompe `codex plugin marketplace list` para TODOS los marketplaces del usuario
    # (gap M-01, verificado con codex-cli 0.155.1 en Windows).
    assert p["policy"]["authentication"] in ("ON_INSTALL", "ON_USE"), \
        "authentication no válido para Codex: %r" % p["policy"]["authentication"]
    assert p["category"] and p["source"]["source"] == "local"
    assert p["version"] == json.loads(leer(".claude-plugin/plugin.json"))["version"]


def test_codex_hooks_solo_eventos_que_dispara():
    h = json.loads(leer("interop/codex/hooks.json"))["hooks"]
    assert h, "hooks.json de Codex vacío"
    desconocidos = set(h) - CODEX_EVENTOS_OK
    assert not desconocidos, "eventos que Codex no conoce: %s" % desconocidos
    assert h["PostToolUse"][0]["matcher"] == "^apply_patch$"
    # plugin-audit-2 T-24: un solo launcher por edición (`post-edit`), también en Codex.
    assert len(h["PostToolUse"][0]["hooks"]) == 1
    assert h["PostToolUse"][0]["hooks"][0]["command"].endswith('post-edit --runtime=codex')
    for grupo in h.get("SessionStart", []):
        assert "compact" in grupo.get("matcher", "")


def test_codex_hook_browser_does_not_show_unnamed_own_hooks():
    """The native hook browser uses statusMessage as the handler's visible name."""
    hooks = json.loads(MOD.codex_hooks_json(ROOT))["hooks"]
    missing = []
    for event, groups in hooks.items():
        for group_index, group in enumerate(groups):
            labels = []
            for index, hook in enumerate(group["hooks"]):
                label = hook.get("statusMessage")
                if not isinstance(label, str) or not label.strip():
                    missing.append(f"{event}:{group_index}:{index}")
                    continue
                assert label == label.strip() and "\n" not in label
                assert len(label) <= 80 and label.casefold() != "unnamed hook"
                labels.append(label)
            assert len(set(labels)) == len(labels), "Neighbouring handlers need distinct names"
    assert not missing, f"Codex would display Unnamed hook for: {missing}"


def test_codex_hook_labels_preserve_explicit_names_and_foreign_commands(tmp_path):
    hooks_dir = tmp_path / "hooks"
    hooks_dir.mkdir()
    own_command = 'node "${CLAUDE_PLUGIN_ROOT}/hooks/run-hook.mjs" session-context.sh'
    foreign_command = 'node "${CLAUDE_PLUGIN_ROOT}/hooks/run-hook.mjs" session-context.sh-custom'
    (hooks_dir / "hooks.json").write_text(json.dumps({"hooks": {"SessionStart": [
        {"hooks": [
            {"type": "command", "command": own_command,
             "statusMessage": "Project-specific context", "timeout": 17},
            {"type": "command", "command": foreign_command, "timeout": 19},
        ]},
    ]}}), encoding="utf-8")
    own, foreign = json.loads(MOD.codex_hooks_json(str(tmp_path)))["hooks"]["SessionStart"][0]["hooks"]
    assert own["statusMessage"] == "Project-specific context" and own["timeout"] == 17
    assert foreign == {"type": "command", "command": foreign_command, "timeout": 19}


def test_codex_session_end_va_en_shell_form_no_exec_form():
    """Gap 16 de la revisión intento 1 (C5 · CWE-78): Codex no tiene el contrato de `args` (exec
    form) verificado como Claude Code; `SessionEnd` (declarado en exec form en `hooks/hooks.json`)
    se traduce a shell form (`bash "<ruta>"`) para la interop, sin `args` sueltos. Gap 36 de la
    revisión intento 2: la cadena se construye por interpolación directa entre comillas DOBLES
    (nunca `shlex.quote`), segura porque el argumento ya pasó el patrón `_ARG_SEGURO_RE`. Gap 49 de
    la revisión intento 3 (A-49): el formato es IDÉNTICO —comillas DOBLES— al de los otros cuatro
    hooks del mismo fichero (antes `shlex.quote` producía comillas simples aquí, un formato
    distinto sin ninguna fuente que confirme cuál expande Codex de verdad)."""
    src = json.loads(leer("hooks/hooks.json"))["hooks"]["SessionEnd"][0]["hooks"][0]
    assert src.get("args"), "hooks/hooks.json ya no declara SessionEnd en exec form: revisa este test"
    h = json.loads(leer("interop/codex/hooks.json"))["hooks"]["SessionEnd"][0]["hooks"][0]
    assert "args" not in h
    assert h["command"] == ('node "%s" "%s"' % tuple(src["args"])) + ' --runtime=codex'
    assert h.get("timeout") == 3
    # mismo formato (comillas dobles) que los otros hooks de shell form del propio fichero
    otro = json.loads(leer("interop/codex/hooks.json"))["hooks"]["SessionStart"][0]["hooks"][0]["command"]
    assert otro.startswith('node "') and h["command"].startswith('node "')


def test_codex_hooks_respetan_limite_session_end_y_runner_windows():
    hooks = json.loads(MOD.codex_hooks_json(ROOT))["hooks"]
    assert hooks["SessionEnd"][0]["hooks"][0]["command"].endswith(' --runtime=codex')
    assert hooks["SessionEnd"][0]["hooks"][0]["timeout"] == 3
    assert hooks["UserPromptSubmit"][0]["hooks"][0]["timeout"] == 5
    for groups in hooks.values():
        for group in groups:
            for hook in group["hooks"]:
                assert hook["command"].startswith('node "')
                assert 'run-hook.mjs' in hook["command"]


def test_hook_a_shell_form_pasa_intacto_lo_que_no_es_exec_form():
    """Un hook sin `args` (la mayoría: ya en shell form) no lo toca `_hook_a_shell_form`."""
    h = {"type": "command", "command": 'bash "${CLAUDE_PLUGIN_ROOT}/hooks/x.sh"', "timeout": 5}
    assert MOD._hook_a_shell_form(h, "UserPromptSubmit") == h


def test_hook_a_shell_form_falla_con_args_invalidos_en_vez_de_exportar_tal_cual():
    """Gap 36 (B12): un hook con `command: bash` y `args` de forma inválida (≠ 1 arg, o un arg con
    metacaracteres de shell) se exportaba TAL CUAL, sin traducir y sin ningún aviso — la peor
    combinación posible. Ahora `ValueError` nombrando el evento, y NUNCA se llega a construir/
    emitir una cadena `command`."""
    base = {"type": "command", "command": "bash"}
    casos = [
        {**base, "args": []},                                    # 0 argumentos
        {**base, "args": ["a.sh", "b.sh"]},                       # 2 argumentos
        {**base, "args": ["$(rm -rf /)"]},                        # `$(` — command substitution
        {**base, "args": ['"; rm -rf / #']},                      # `"` — rompe las comillas
        {**base, "args": ["`whoami`"]},                           # backtick
        {**base, "args": ["python3 -c 'evil()'"]},                # espacios (ni siquiera un arg único válido)
    ]
    for h in casos:
        with pytest.raises(ValueError, match="SessionEnd"):
            MOD._hook_a_shell_form(h, "SessionEnd")


def test_hook_a_shell_form_arg_seguro_con_placeholder_no_lanza():
    """El patrón seguro SÍ admite `${CLAUDE_PLUGIN_ROOT}` (placeholder que Codex sustituye antes de
    pasar el `command` a una shell): no debe fallar el caso normal."""
    h = {"type": "command", "command": "bash", "args": ["${CLAUDE_PLUGIN_ROOT}/hooks/session-journal.sh"]}
    nh = MOD._hook_a_shell_form(h, "SessionEnd")
    assert "args" not in nh and nh["command"].startswith("bash ")


def test_hook_a_shell_form_command_bash_produce_comillas_dobles_no_shlex_quote():
    """Gap 49 (A-49): el `command` traducido usa comillas DOBLES por interpolación directa, NUNCA
    `shlex.quote` (que sobre un valor con `$`/`{`/`}` produce comillas simples — un formato distinto
    al de los otros hooks de `interop/codex/hooks.json`, sin fuente que confirme que Codex las
    expande igual)."""
    h = {"type": "command", "command": "bash", "args": ["${CLAUDE_PLUGIN_ROOT}/hooks/x.sh"]}
    nh = MOD._hook_a_shell_form(h, "SessionEnd")
    assert nh["command"] == 'bash "${CLAUDE_PLUGIN_ROOT}/hooks/x.sh"'
    assert "'" not in nh["command"]


def test_hook_a_shell_form_intercepta_sh_no_solo_bash():
    """Gap 53 (B-52): el intérprete traducible no es solo `bash` — `sh` también es shell form
    seguro con el mismo patrón."""
    h = {"type": "command", "command": "sh", "args": ["${CLAUDE_PLUGIN_ROOT}/hooks/x.sh"]}
    nh = MOD._hook_a_shell_form(h, "SessionEnd")
    assert "args" not in nh and nh["command"] == 'sh "${CLAUDE_PLUGIN_ROOT}/hooks/x.sh"'


def test_hook_a_shell_form_falla_con_command_no_literal_bash_o_sh_con_args():
    """Gap 53 (B-52 · CWE-78 latente): antes solo se interceptaba `command == "bash"` EXACTO —
    `/bin/bash`, `python3` (u otro intérprete cualquiera) con `args` se exportaban a Codex TAL CUAL,
    exit 0, sin ningún aviso, pese a que el docstring prometía traducir TODO exec form. Ahora
    cualquier `command` con `args` que no sea `bash`/`sh` literal hace fallar el export."""
    casos = [
        {"type": "command", "command": "/bin/bash", "args": ["${CLAUDE_PLUGIN_ROOT}/hooks/x.sh"]},
        {"type": "command", "command": "python3", "args": ["${CLAUDE_PLUGIN_ROOT}/hooks/x.py"]},
        {"type": "command", "command": "bash", "args": ["a.sh", "b.sh"]},   # dos argumentos
    ]
    for h in casos:
        with pytest.raises(ValueError, match="SessionEnd"):
            MOD._hook_a_shell_form(h, "SessionEnd")


def test_opencode_agentes_frontmatter():
    """Frontmatter con campos V2; el cuerpo conserva el prompt."""
    base = os.path.join(ROOT, "interop", "opencode", "agents")
    for fn in sorted(os.listdir(base)):
        t = leer("interop/opencode/agents/" + fn)
        bloque, cuerpo = MOD.partir_frontmatter(t)
        assert bloque, "%s: sin frontmatter" % fn
        assert MOD.campo(bloque, "description"), "%s: sin description" % fn
        assert re.search(r"^mode: (subagent|primary|all)$", bloque, re.M), "%s: `mode` inválido" % fn
        assert isinstance(json.loads(MOD.campo(bloque, "permissions")), list), "%s: sin reglas `permissions`" % fn
        assert not MOD.campo(bloque, "request") and not MOD.campo(bloque, "model")
        assert len(cuerpo) > 500, "%s: cuerpo sospechosamente corto" % fn


def test_opencode_config_valida():
    cfg = json.loads(leer("interop/opencode/opencode.json"))
    assert cfg["$schema"] == "https://opencode.ai/config.json"
    assert cfg["plugins"] == ["./.opencode/plugins/custom-agents"]
    assert "instructions" not in cfg


def test_opencode_adaptador_de_hooks_es_copia_fiel():
    """El .js de interop es copia EXACTA de su fuente en hooks/ (una sola fuente de verdad)."""
    assert leer("interop/opencode/plugins/custom-agents/index.js") == leer("hooks/opencode-plugin.js")


def test_generados_llevan_marca():
    """Todo fichero generado se identifica como tal (nadie lo edita a mano por error)."""
    sin_marca = [rel for rel, txt in MOD.generar(ROOT).items()
                 if MOD.MARCA not in txt and not rel.endswith((".json", ".js"))]
    assert not sin_marca, "generados sin cabecera «GENERADO»: %s" % sin_marca


# --------------------------------------------------------------------- 3. invariantes

def test_reviewer_no_declara_sandbox_independiente_inexistente():
    """Codex 0.161.0 conserva permisos del padre: el TOML no impone read-only."""
    with open(os.path.join(ROOT, "interop", "codex", "agents", "custom-agents-reviewer.toml"), "rb") as f:
        codex = tomllib.load(f)
    assert "sandbox_mode" not in codex, "Codex ignora este campo por rol; no debe exportarse como protección"
    bloque, _ = MOD.partir_frontmatter(leer("interop/opencode/agents/custom-agents-reviewer.md"))
    assert {"action": "edit", "resource": "*", "effect": "deny"} in json.loads(MOD.campo(bloque, "permissions")), "reviewer con `edit` permitido en OpenCode"


def test_agentes_con_escritura_la_conservan():
    """La traducción no puede DEJAR SIN herramientas a quien las declara (p. ej. implementer)."""
    bloque, _ = MOD.partir_frontmatter(leer("interop/opencode/agents/custom-agents-implementer.md"))
    rules = json.loads(MOD.campo(bloque, "permissions"))
    assert {"action": "edit", "resource": "*", "effect": "allow"} in rules
    assert {"action": "shell", "resource": "*", "effect": "allow"} in rules


def test_descripciones_de_skill_caben_en_opencode():
    """OpenCode valida `description` en 1-1024 caracteres: pasarse = skill que no carga."""
    largas = []
    for d in sorted(os.listdir(os.path.join(ROOT, "skills"))):
        p = os.path.join(ROOT, "skills", d, "SKILL.md")
        if not os.path.isfile(p):
            continue
        with open(p, encoding="utf-8") as f:
            bloque, _ = MOD.partir_frontmatter(f.read())
        n = len(MOD.campo(bloque, "description"))
        assert n, "skill `%s`: sin description (OpenCode y Codex la exigen)" % d
        if n > OPENCODE_DESC_MAX:
            largas.append("%s (%d)" % (d, n))
    assert not largas, ("descriptions por encima de %d caracteres — OpenCode NO cargaría la skill: %s"
                        % (OPENCODE_DESC_MAX, ", ".join(largas)))


def test_skills_nombre_coincide_con_carpeta():
    """Requisito de los dos runtimes: `name` == carpeta, kebab-case."""
    for d in sorted(os.listdir(os.path.join(ROOT, "skills"))):
        p = os.path.join(ROOT, "skills", d, "SKILL.md")
        if not os.path.isfile(p):
            continue
        with open(p, encoding="utf-8") as f:
            bloque, _ = MOD.partir_frontmatter(f.read())
        assert MOD.campo(bloque, "name") == d, "skill `%s`: `name` no coincide con la carpeta" % d
        assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", d), "skill `%s`: no es kebab-case" % d


def test_campo_plieta_escalares_de_bloque():
    """`campo()` entiende `>` y `|` de YAML: 12 de las 17 skills escriben así su description."""
    bloque = "name: x\ndescription: >\n  linea uno\n  linea dos\nmodel: opus\n"
    assert MOD.campo(bloque, "description") == "linea uno linea dos"
    assert MOD.campo(bloque, "model") == "opus"
    assert MOD.campo("description: plano\n", "description") == "plano"
    assert MOD.campo("a: 1\n", "ausente") == ""


def test_toml_multi_escapa_cuerpo_con_triple_comilla():
    """Un cuerpo con `'''` no puede romper el TOML generado."""
    out = MOD.toml_multi("texto con ''' dentro")
    assert out.startswith('"""'), "debería caer al literal escapado"
    assert tomllib.loads("k = " + out)["k"].strip() == "texto con ''' dentro"


def _tests():
    """Casos sin parámetros: los que piden fixtures (`tmp_path`, `capsys`, parametrize) solo los
    corre pytest, que la CI ejecuta en su paso propio; en modo script se cuentan como omitidos."""
    import inspect
    return [(k, v) for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)
            and not inspect.signature(v).parameters]


def _rutas_de_skill(texto):
    return set(re.findall(r"skills/[a-z0-9-]+/SKILL\.md", texto))


@pytest.mark.parametrize("agente", ["implementer", "qa"])
def test_los_agentes_generados_conservan_la_ruta_skill_md_de_cada_skill(agente):
    """T-02 fix1 (gap 9): el cuerpo de `implementer` y `qa` da la ruta `skills/<x>/SKILL.md` como vía que no
    depende de la herramienta `Skill`; la traducción a Codex y OpenCode no puede perderla."""
    fuente = open(os.path.join(ROOT, "agents", agente + ".md"), encoding="utf-8").read()
    rutas = _rutas_de_skill(fuente)
    assert rutas, f"agents/{agente}.md ya no da ninguna ruta skills/<x>/SKILL.md"
    for generado in (f"interop/codex/agents/custom-agents-{agente}.toml",
                     f"interop/opencode/agents/custom-agents-{agente}.md"):
        texto = open(os.path.join(ROOT, generado), encoding="utf-8").read()
        assert rutas <= _rutas_de_skill(texto), (generado, sorted(rutas - _rutas_de_skill(texto)))
    # el detector no es decorativo: sin la ruta, el conjunto deja de incluirla
    assert not rutas <= _rutas_de_skill(fuente.replace("SKILL.md", "SKILL"))


if __name__ == "__main__":
    fallos = 0
    for nombre, fn in _tests():
        try:
            fn()
            print("ok   %s" % nombre)
        except AssertionError as e:
            fallos += 1
            print("FAIL %s\n     %s" % (nombre, e))
    print("\ntest_export_interop: %d casos · %d fallo(s)" % (len(_tests()), fallos))
    sys.exit(1 if fallos else 0)


# --- plugin-audit-2 T-21: la cabecera «ORQUESTA agentes» solo en comandos que despachan un rol ---
DESPACHAN = {"dev-cycle", "pm-cycle", "retro", "knowledge-category-check", "spec-drift"}


def _comandos_exportados():
    gen = MOD.generar(ROOT)
    nombres = sorted(n for n, _, _ in MOD.piezas(ROOT, "commands"))
    return gen, nombres, {
        "opencode": {n: gen["interop/opencode/commands/%s.md" % n] for n in nombres},
        "codex": {n: gen["interop/codex/command-skills/custom-agents-%s/references/command.md" % n]
                  for n in nombres},
    }


def test_cabecera_orquesta_solo_en_los_comandos_que_despachan_un_agente():
    _, nombres, por_runtime = _comandos_exportados()
    assert DESPACHAN <= set(nombres)
    for runtime, textos in por_runtime.items():
        con = {n for n, t in textos.items() if "ORQUESTA agentes" in t}
        assert con == DESPACHAN, (runtime, sorted(con))
        for n, t in textos.items():
            assert "Adaptación a" in t and "Las skills se invocan" in t, (runtime, n)


def test_cabecera_orquesta_conserva_la_misma_lista_de_roles():
    _, _, por_runtime = _comandos_exportados()
    for runtime, textos in por_runtime.items():
        mapa = MOD.delegaciones(runtime)
        for n in DESPACHAN:
            assert mapa in textos[n], (runtime, n)
        for n, t in textos.items():
            if n not in DESPACHAN:
                assert "los roles propios se resuelven con este mapa" not in t, (runtime, n)


def test_cabecera_orquesta_detecta_el_despacho_en_el_cuerpo():
    assert MOD.despacha_agentes("Invoca al `planner` con el objetivo.\n")
    assert MOD.despacha_agentes("Usa el agente `reviewer` por lente.\n")


@pytest.mark.parametrize("cuerpo", [
    "Verifica cada spec con un subagente de contexto fresco.",
    "Usa los agentes `planner` y `implementer`.",
    "Llama al `planner`.",
    "Pasa el brief a `implementer`.",
    "Despacha cada lente al `reviewer`.",
    "Handoff a `qa`.",
    "Ejecuta subagentes en paralelo.",
    "Lanza subagentes por lotes.",
    "Delega en `reviewer`.",
])
def test_cabecera_orquesta_reconoce_redacciones_de_despacho(cuerpo):
    assert MOD.despacha_agentes(cuerpo)


def test_cabecera_orquesta_ignora_descripciones_de_roles():
    comandos = {n: cuerpo for n, _, cuerpo in MOD.piezas(ROOT, "commands")}
    for nombre in ("setup", "roadmap-status"):
        assert not MOD.despacha_agentes(comandos[nombre]), nombre
    assert not MOD.despacha_agentes("`planner` estima. Consulta con el usuario.")
    assert MOD.despacha_agentes("Entrega candidatos y SHA a `knowledge-curator` mediante el proceso.\n")
    assert not MOD.despacha_agentes("Mientras `/pm-cycle` y `planner` estiman, esto mide.\n")
    assert not MOD.despacha_agentes("`lite` despacha cada tarea en secuencia, sin paralelismo, al `implementer` nativo.\n")
    assert not MOD.despacha_agentes("Sin roles: solo lee el roadmap.\n")


@pytest.mark.parametrize("cuerpo,esperado", [
    ("Esta vía no usa subagentes.", False),
    ("Sin subagentes en paralelo: todo en el hilo principal.", False),
    ("Si el gate pasa a verde, informa a `qa` del resultado.", False),
    ("El comando se llama igual que el agente `planner`.", False),
    ("```\nsubagent_type: reviewer\n```", False),
    ("¿Despacho al `reviewer` ahora?", True),
    ("Compara con `subagentes: true` en dev.json.", False),
    ("Cuando pasa la puerta, el ledger de `implementer` queda marcado.", False),
    ("Crea la fila del `planner` en la tabla.", False),
    ("Usa el formato de los agentes `planner` y `qa`.", False),
    ("Pasa a la fase de verificación con `qa`.", False),
    ("Continúa delegando al `planner`.", True),
    ("Continúa invocándolo.", True),
    ("No invoca a `planner`, pero llama al `reviewer`.", True),
    ("No se despacha al `reviewer`.", False),
    ("Sin embargo, invoca a `planner`.", True),
    ("~~~md\n```python\nDespacha a `reviewer`.\n~~~", False),
    ("¿Cada tarea implementada por un subagente de contexto fresco (más calidad por tarea, más tokens)?", False),
])
def test_distingue_despachos_de_descripciones_y_negaciones(cuerpo, esperado):
    assert MOD.despacha_agentes(cuerpo) is esperado


@pytest.mark.parametrize("cuerpo,esperado", [
    ("Despacha las lentes al agente `reviewer`.", True),
    ("Lentes despachadas al agente `reviewer`.", True),
    ("Invoca el agente `planner`.", True),
    ("Lanza el agente `qa`.", True),
    ("Delega la tarea en el `planner`.", True),
    ("Despacha a cada `reviewer`.", True),
    ("Nunca bloquea: despacha al `qa`.", True),
    ("Nunca invoca al `qa`.", False),
    ("No hace falta: despacha al `reviewer` solo si hay diff.", False),
    ("Sin delegar en el `planner`.", False),
    ("El formato de los agentes `planner` y `qa`.", False),
    ("```\nDespacha al agente `reviewer`.\n```", False),
    ("Pasa a la fase de `qa`.", False),
    ("Pasa a `qa` verde.", False),
    ("Lanza un aviso a `qa`.", False),
])
def test_recupera_despachos_sin_avisos_ni_descripciones(cuerpo, esperado):
    assert MOD.despacha_agentes(cuerpo) is esperado


def test_los_15_comandos_conservan_el_conjunto_despachan():
    _, nombres, por_runtime = _comandos_exportados()
    assert len(nombres) == 14   # el informe de métricas es ahora el modo --metrics de /roadmap-status
    for textos in por_runtime.values():
        assert {n for n, t in textos.items() if "ORQUESTA agentes" in t} == DESPACHAN


def test_check_sanea_el_nombre_obsoleto_simulado(tmp_path, capsys, monkeypatch):
    nombre = "interop/opencode/commands/uno\nDOS\r\x1b[31m\x00\x07\x85\x9b\u202e\u2066\u2028.md"
    monkeypatch.setattr(MOD, "obsoletos", lambda _root, _plan: [nombre])
    assert MOD.comprobar(tmp_path, {}) == 1
    salida = capsys.readouterr().out
    obsoleto = salida.splitlines()[0]
    assert obsoleto.startswith("OBSOLETO") and "uno" in obsoleto and "DOS" in obsoleto and obsoleto.endswith(".md")
    assert not any(control in salida for control in "\r\x1b\x00\x07\x85\x9b\u202e\u2066\u2028")


def test_codex_async_prompt_is_not_propagated_without_m_d():
    """plugin-audit-2 T-24: Codex solo marca `async` donde ya lo hacía el exportador (el grupo de actividad);
    ninguna suite demuestra que Codex honre `async` en `UserPromptSubmit`, así que no se propaga sin M-D."""
    hooks = json.loads(MOD.codex_hooks_json(ROOT))["hooks"]
    asincronos = [(evento, h["command"]) for evento, grupos in hooks.items() for g in grupos for h in g["hooks"]
                  if h.get("async")]
    assert asincronos and all(c.endswith(" agent-activity --runtime=codex") for _, c in asincronos)
    assert [h.get("async") for g in hooks["UserPromptSubmit"] for h in g["hooks"]] == [None]
    assert json.loads(leer("interop/codex/hooks.json"))["hooks"] == hooks


def test_estado_de_export_acepta_un_marcador_de_la_nube_como_el_escritor(tmp_path, monkeypatch):
    """auditoria-astra T-07, revisión intento 1, Minor 1: un export que OneDrive deja solo en la nube es un reparse
    point con la etiqueta CLOUD (0x9000001A). El escritor (`local-read._redirected`) lo acepta como fichero, así
    que `--check` no puede declararlo irregular y bloquear el release; un reparse de otro tipo sí lo es."""
    f = tmp_path / "interop" / "a.md"
    f.parent.mkdir()
    f.write_text("x", encoding="utf-8")
    real = os.lstat

    class Info:
        def __init__(self, base, tag):
            self._b, self.st_file_attributes, self.st_reparse_tag = base, 0x400, tag

        def __getattr__(self, name):
            return getattr(self._b, name)

    for tag, esperado in ((0x9000001A, "regular"), (0xA000000C, "irregular")):
        monkeypatch.setattr(MOD.os, "lstat", lambda p, _t=tag: Info(real(p), _t) if str(p) == str(f) else real(p))
        assert MOD._export_path_state(str(tmp_path), str(f)) == esperado, hex(tag)


def test_estado_de_export_un_componente_que_no_es_directorio_es_irregular(tmp_path):
    """auditoria-astra T-07, revisión intento 1, Minor 2: solo «no existe» es `ausente`; un componente intermedio
    que es un fichero (ENOTDIR) es `irregular`, igual que lo trata el escritor (`unsafe_state`)."""
    (tmp_path / "interop").write_text("no soy un directorio", encoding="utf-8")
    assert MOD._export_path_state(str(tmp_path), str(tmp_path / "interop" / "a.md")) == "irregular"
    assert MOD._export_path_state(str(tmp_path), str(tmp_path / "otro" / "a.md")) == "ausente"
