#!/usr/bin/env python3
"""Tests de skill-index.py (índice compacto de piezas inyectado al arrancar; activation-reliability T-02).

Ejecutar:  python3 -m pytest agent-kits/shared/test_skill_index.py -q
"""
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).parent
SCRIPT = HERE / "skill-index.py"
REPO = HERE.parent.parent

_SPEC = importlib.util.spec_from_file_location("skill_index", SCRIPT)
si = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(si)


# ------------------------------------------------------------------ helpers ----

def plugin(tmp_path, n_skills=2, n_cmds=1, n_agents=1, desc=None):
    """Plugin sintético con frontmatters válidos."""
    root = tmp_path / "plugin"
    d = desc or "Hace una cosa concreta con mucho cuidado. Segunda frase que no debe salir. Úsala cuando el usuario diga «hazlo»."
    for i in range(n_skills):
        p = root / "skills" / f"skill-{i}"
        p.mkdir(parents=True)
        (p / "SKILL.md").write_text(f"---\nname: skill-{i}\ndescription: >\n  {d}\n---\n# cuerpo\n", encoding="utf-8")
    for i in range(n_cmds):
        (root / "commands").mkdir(parents=True, exist_ok=True)
        (root / "commands" / f"cmd-{i}.md").write_text(
            f"---\ndescription: {d}\nargument-hint: \"<objetivo> [rapido | completo]\"\n---\n# cmd\n", encoding="utf-8")
    for i in range(n_agents):
        (root / "agents").mkdir(parents=True, exist_ok=True)
        (root / "agents" / f"agent-{i}.md").write_text(
            f"---\nname: agent-{i}\ndescription: {d}\nmodel: sonnet\ntools: Read\n---\n# agente\n", encoding="utf-8")
    return root


def run(args, env_extra=None, cwd=None):
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_PROJECT_DIR", "CLAUDE_PLUGIN_ROOT")}
    env.update(env_extra or {})
    r = subprocess.run([sys.executable, str(SCRIPT)] + args, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, cwd=cwd)
    return r.returncode, r.stdout, r.stderr


# ------------------------------------------------------------------ tests ----

def test_determinista_y_estructura_sobre_el_repo_real():
    a = si.construir(si.piezas(str(REPO)))
    b = si.construir(si.piezas(str(REPO)))
    assert a["texto"] == b["texto"] and a["hash"] == b["hash"]
    lineas = a["lineas"]
    assert lineas[:3] == si.CABECERA
    assert "Comandos:" in lineas and "Skills:" in lineas and "Agentes:" in lineas
    assert lineas.index("Comandos:") < lineas.index("Skills:") < lineas.index("Agentes:")
    # una línea por pieza salvo recorte por LIMITE_LINEAS (superiority T-05/T-06: el repo real ya
    # roza el tope con 40+ piezas — cada grupo recortado cierra en una línea «… y N piezas más», así
    # que el conteo válido es «líneas de pieza visibles + piezas resumidas en extras == n», no un
    # número fijo de líneas; `test_tope_de_tamano_sobre_el_repo_real` ya cubre que quepa en el tope.
    n = sum(1 for d in ("commands", "agents") for f in os.listdir(REPO / d) if f.endswith(".md"))
    n += sum(1 for d in os.listdir(REPO / "skills") if (REPO / "skills" / d / "SKILL.md").is_file())
    extras = [l for l in lineas if l.startswith("… y ")]
    ocultas = sum(int(l.split()[2]) for l in extras)
    n_lineas_de_pieza = len(lineas) - 3 - 3 - len(extras)   # cabecera(3) + 3 encabezados de grupo
    assert a["piezas"] == n
    assert n_lineas_de_pieza + ocultas == n, (n_lineas_de_pieza, ocultas, n)
    assert len(lineas) <= 3 + 3 + n
    assert any(l.startswith("/dev-cycle ") for l in lineas) and any(l.startswith("quick-implement — ") for l in lineas)


def test_tope_de_tamano_sobre_el_repo_real():
    idx = si.construir(si.piezas(str(REPO)))
    assert idx["n_lineas"] <= si.LIMITE_LINEAS, idx["n_lineas"]
    assert idx["chars"] <= si.LIMITE_CHARS, idx["chars"]
    for l in idx["lineas"]:
        assert len(l) <= si.LIMITE_LINEA, (len(l), l)


@pytest.mark.parametrize('runtime', [None, 'claude', 'codex', 'opencode'])
def test_core_entrypoints_survive_proportional_catalog_truncation(runtime):
    ps = [(kind, f'aaa-{i:03d}', 'Una función concreta con evidencia verificable.', '', '')
          for kind in ('command', 'skill', 'agent') for i in range(60)]
    ps += [(kind, name, 'Entrada principal del ciclo.', '', '')
           for kind, name in [('command', 'dev-cycle'), ('skill', 'quick-implement'), ('agent', 'implementer')]]
    mapping = {'runtimes': {r: {'implementer': 'custom-agents-implementer'}
                            for r in ('codex', 'opencode')}}
    idx = si.construir(ps, runtime=runtime, mapping=mapping)
    agent = 'custom-agents-implementer' if runtime in ('codex', 'opencode') else 'implementer'
    for name in ('/dev-cycle', 'quick-implement', agent):
        assert any(line.startswith(name + ' — ') for line in idx['lineas']), name
    assert idx['n_lineas'] <= si.LIMITE_LINEAS and idx['chars'] <= si.LIMITE_CHARS
    assert all(len(line) <= si.LIMITE_LINEA for line in idx['lineas'])
    assert idx == si.construir(ps, runtime=runtime, mapping=mapping)
    assert idx['texto'].count('piezas más') == 3


def test_tope_se_respeta_aunque_haya_muchas_piezas_con_descriptions_largas(tmp_path):
    root = plugin(tmp_path, n_skills=20, n_cmds=10, n_agents=8, desc="Palabra " * 60 + "final.")
    idx = si.construir(si.piezas(str(root)))
    assert idx["chars"] <= si.LIMITE_CHARS and all(len(l) <= si.LIMITE_LINEA for l in idx["lineas"])
    assert idx["ancho"] < si.LIMITE_LINEA          # el ancho por línea bajó para caber


def test_recorte_de_description_primera_frase_o_gatillo():
    assert si.resumen("Hace X con Y y Z de forma bastante detallada y larga. Segunda frase larga. Úsala cuando digan hola.", 110) == "Hace X con Y y Z de forma bastante detallada y larga"
    assert si.resumen("Convierte a PDF, p. ej. informes largos de la cartera. Otra frase.", 110) == "Convierte a PDF, p. ej. informes largos de la cartera"
    assert si.resumen("Sin punto pero con gatillo largo de verdad para pasar el mínimo. Úsalo cuando X", 110) == "Sin punto pero con gatillo largo de verdad para pasar el mínimo"
    # primera frase-título corta arrastra la siguiente (MIN_FRASE)
    assert si.resumen("Experto en X. Conversa con el humano para convertir ideas. Tercera.", 110) == "Experto en X. Conversa con el humano para convertir ideas"
    # exceso → corte en palabra + «…», nunca más largo que el ancho
    r = si.resumen("palabra " * 40, 50)
    assert r.endswith("…") and len(r) <= 50
    assert si.resumen("", 110) == "(sin description)"
    assert si.resumen("**Negrita** y `código` limpios.", 110) == "Negrita y código limpios"


def test_hint_corto():
    # hint real de /dev-cycle: varios tokens `<…>`/`[…]` → se conservan TODOS, sin las comillas
    assert si.hint_corto('"<objetivo de la iniciativa> [rapido | completo]"') == "<objetivo de la iniciativa> [rapido | completo]"
    assert si.hint_corto('"(opcional) ruta al roadmap; por defecto docs/roadmap"') == "[opcional]"
    assert si.hint_corto('"(sin argumentos)"') == ""
    assert si.hint_corto("prosa cualquiera") == "<args>"
    assert si.hint_corto("") == ""


def test_hint_largo_se_recorta_en_la_linea():
    """El recorte del hint LARGO ocurre al pintar la línea (no en `hint_corto`): no roba más de
    media línea, corta en palabra y acaba en «…».

    «Corta en palabra» se afirma de verdad: lo que queda antes de «…» es un prefijo del hint que
    termina justo donde el hint tiene un espacio (la palabra siguiente cae ENTERA). Un assert del
    tipo `" " in etiqueta` no vale, porque lo satisface el propio prefijo `/dev-cycle ` aunque el
    corte partiera una palabra por la mitad (mutante `h = h[:tope - 1] + "…"`: sobrevivía)."""
    hint = "<objetivo de la iniciativa> [rapido | completo]"
    ps = [("command", "dev-cycle", "Orquesta el ciclo completo de una iniciativa con puertas.",
           f'"{hint}"', "raw")]
    linea = [l for l in si._lineas(ps, 60) if l.startswith("/dev-cycle")][0]
    etiqueta = linea.split(" — ")[0]
    assert etiqueta.startswith("/dev-cycle <objetivo")
    assert etiqueta.endswith("…")
    recorte = etiqueta[len("/dev-cycle "):-1]                       # lo que quedó del hint
    assert recorte and hint.startswith(recorte)                     # es un prefijo del hint…
    assert hint[len(recorte)] == " "                                # …que acaba en frontera de palabra
    assert recorte[-1] not in ",;:( "                               # y sin puntuación colgando
    assert len(etiqueta) <= 60 // 2                                 # media línea como tope
    # con ancho de sobra el hint entra completo
    ancha = [l for l in si._lineas(ps, 200) if l.startswith("/dev-cycle")][0]
    assert ancha.split(" — ")[0] == "/dev-cycle <objetivo de la iniciativa> [rapido | completo]"


def test_cache_invalidada_por_cambio_de_frontmatter(tmp_path):
    root = plugin(tmp_path)
    proj = tmp_path / "proj"
    (proj / ".claude").mkdir(parents=True)
    env = {"CLAUDE_PROJECT_DIR": str(proj), "CLAUDE_PLUGIN_ROOT": str(root)}
    rc, out1, _ = run([], env)
    assert rc == 0 and "Comandos:" in out1
    cache = proj / ".claude" / ".skill-index.cache"
    assert cache.is_file()
    h1 = cache.read_text(encoding="utf-8").splitlines()[0]
    assert h1.startswith("# skill-index ") and len(h1.split()[-1]) == 16
    # 2.ª ejecución: mismo hash → se sirve desde la caché (texto idéntico)
    rc, out2, _ = run(["--json"], env)
    d = json.loads(out2)
    assert d["cache"] is True and d["texto"] == out1.rstrip("\n")
    # cambia una description → hash distinto, regeneración y caché reescrita
    sk = root / "skills" / "skill-0" / "SKILL.md"
    sk.write_text(sk.read_text(encoding="utf-8").replace("Hace una cosa concreta", "Hace OTRA cosa distinta"), encoding="utf-8")
    rc, out3, _ = run(["--json"], env)
    d3 = json.loads(out3)
    assert d3["cache"] is False and d3["hash"] != d["hash"] and "OTRA cosa" in d3["texto"]
    assert cache.read_text(encoding="utf-8").splitlines()[0] == f"# skill-index {d3['hash']}"
    # --no-cache: ni lee ni escribe
    cache.write_text("# skill-index 0000000000000000\nbasura\n", encoding="utf-8")
    rc, out4, _ = run(["--no-cache"], env)
    assert "OTRA cosa" in out4 and cache.read_text(encoding="utf-8").startswith("# skill-index 0000000000000000")


def test_cache_corrupta_no_utf8_se_regenera_y_sobrescribe(tmp_path):
    """Gap Important #1 (revisión intento 1): caché con bytes no UTF-8 → antes stdout vacío y la caché
    corrupta se conservaba (el índice desaparecía de todas las sesiones). Ahora se regenera y sobrescribe."""
    root = plugin(tmp_path)
    proj = tmp_path / "proj"
    (proj / ".claude").mkdir(parents=True)
    cache = proj / ".claude" / ".skill-index.cache"
    cache.write_bytes(b"garbage\x00\xff")
    env = {"CLAUDE_PROJECT_DIR": str(proj), "CLAUDE_PLUGIN_ROOT": str(root)}
    rc, out, err = run([], env)
    assert rc == 0 and "Comandos:" in out and err == ""
    assert cache.read_text(encoding="utf-8").startswith("# skill-index ")
    # hash correcto pero cuerpo vacío → también regenera
    cache.write_text(f"# skill-index {json.loads(run(['--json'], env)[1])['hash']}\n", encoding="utf-8")
    rc, out, _ = run([], env)
    assert rc == 0 and "Comandos:" in out


def test_limite_de_lineas_recorta_grupos_proporcionalmente(tmp_path):
    """Gap Minor #3: LIMITE_LINEAS se aplica — 60 skills + 11 comandos + 8 agentes → ≤ 45 líneas, cada
    grupo recortado cierra con «… y N piezas más (ver `<carpeta>/`)» y los tres bloques siguen presentes."""
    root = plugin(tmp_path, n_skills=60, n_cmds=11, n_agents=8)
    idx = si.construir(si.piezas(str(root)))
    assert idx["n_lineas"] <= si.LIMITE_LINEAS and idx["chars"] <= si.LIMITE_CHARS
    extras = [l for l in idx["lineas"] if l.startswith("… y ")]
    # fix1 (A1, revisión fase 2): los agentes ya no se recortan; se resumen comandos fuera del ciclo y skills
    assert len(extras) == 2 and any("`skills/`" in l for l in extras) and not any("`agents/`" in l for l in extras)
    assert sum(1 for l in idx["lineas"] if l.startswith("agent-")) == 8
    n_skill_lineas = sum(1 for l in idx["lineas"] if l.startswith("skill-"))
    n_extra_skills = int([l for l in extras if "`skills/`" in l][0].split()[2])
    assert n_skill_lineas + n_extra_skills == 60                 # nada se pierde: visibles + «N más»
    assert n_skill_lineas > sum(1 for l in idx["lineas"] if l.startswith("agent-"))   # proporcional


def test_plugin_sin_piezas_exit_0_sin_salida(tmp_path):
    vacio = tmp_path / "vacio"
    vacio.mkdir()
    assert run(["--root", str(vacio)]) == (0, "", "")
    # raíz con carpetas pero sin ficheros .md → tampoco
    (vacio / "skills").mkdir()
    (vacio / "commands").mkdir()
    assert run(["--root", str(vacio)]) == (0, "", "")
    # sin CLAUDE_PLUGIN_ROOT ni plugin localizable: el propio kit del repo es el fallback (dirname)
    rc, out, _ = run([], {"HOME": str(tmp_path)}, cwd=str(tmp_path))
    assert rc == 0 and "Comandos:" in out


def test_frontmatter_roto_no_rompe(tmp_path):
    root = plugin(tmp_path)
    (root / "skills" / "rota").mkdir()
    (root / "skills" / "rota" / "SKILL.md").write_text("---\nname: rota\ndescription: sin cierre", encoding="utf-8")
    (root / "agents" / "sinfm.md").write_text("# sin frontmatter\n", encoding="utf-8")
    (root / "commands" / "bin.md").write_bytes(b"---\ndescription: \xff\xfe binario\n---\n")
    rc, out, err = run(["--root", str(root), "--no-cache"])
    assert rc == 0 and err == ""
    assert "rota — (sin description)" in out and "sinfm — (sin description)" in out and "/bin — (sin description)" in out


def test_json(tmp_path):
    root = plugin(tmp_path)
    rc, out, _ = run(["--root", str(root), "--no-cache", "--json"])
    assert rc == 0
    d = json.loads(out)
    assert set(d) >= {"lineas", "texto", "chars", "n_lineas", "hash", "piezas", "cache"}
    assert d["piezas"] == 4 and d["n_lineas"] == len(d["lineas"]) and d["chars"] == len(d["texto"])
    assert d["texto"] == "\n".join(d["lineas"])
    assert "Segunda frase" not in d["texto"]           # recorte en la primera frase
    assert any(l.startswith("/cmd-0 <objetivo> [rapido | completo] — ") for l in d["lineas"])


def test_runtime_map_translates_owned_agents_and_invalidates_shared_cache(tmp_path):
    root = plugin(tmp_path, n_agents=2)
    mapping = {'schema_version': 1, 'runtimes': {
        r: {'agent-0': ('custom-agents:' if r == 'claude' else 'custom-agents-') + 'agent-0'}
        for r in ('claude', 'codex', 'opencode')}}
    shared = root / 'agent-kits/shared'
    shared.mkdir(parents=True)
    (shared / 'native-roles.json').write_text(json.dumps(mapping), encoding='utf8')
    cache = tmp_path / 'shared-cache'
    outputs = []
    for runtime in ('claude', 'codex', 'opencode'):
        rc, out, err = run(['--root', str(root), '--runtime', runtime, '--cache', str(cache), '--json'])
        assert rc == 0 and not err
        idx = json.loads(out)
        assert idx['cache'] is False
        native = mapping['runtimes'][runtime]['agent-0']
        assert any(l.startswith(native + ' — ') for l in idx['lineas'])
        assert any(l.startswith('agent-1 — ') for l in idx['lineas'])
        assert any(l.startswith('/cmd-0 ') for l in idx['lineas'])
        outputs.append(idx)
    assert len({i['hash'] for i in outputs}) == 3
    assert 'spawn_agent' in outputs[1]['texto']
    assert 'subagent' in outputs[2]['texto'] and '(Agent)' not in outputs[2]['texto']
    canonical = si.generar(str(root), cache=str(cache))
    assert any(l.startswith('agent-0 — ') for l in canonical['lineas'])
    assert canonical['cache'] is False


@pytest.mark.parametrize('bad_map', [None, '{invalid', '[]', '{"schema_version":2,"runtimes":{}}',
                                     '{"schema_version":1,"runtimes":{"unknown":{}}}',
                                     '{"schema_version":1,"runtimes":{"codex":[]}}',
                                     '{"schema_version":1,"runtimes":{"codex":{"agent-0":"bad\\nname"}}}'])
def test_missing_or_invalid_runtime_map_keeps_canonical_names_without_failing(tmp_path, bad_map):
    root = plugin(tmp_path)
    if bad_map is not None:
        shared = root / 'agent-kits/shared'
        shared.mkdir(parents=True)
        (shared / 'native-roles.json').write_text(bad_map, encoding='utf8')
    idx = si.generar(str(root), runtime='codex')
    assert any(line.startswith('agent-0 — ') for line in idx['lineas'])
    assert 'custom-agents-agent-0' not in idx['texto']


def test_native_mapping_change_refreshes_cache_without_changing_frontmatter(tmp_path):
    root = plugin(tmp_path)
    shared = root / 'agent-kits/shared'
    shared.mkdir(parents=True)
    path = shared / 'native-roles.json'
    mapping = {'schema_version': 1, 'runtimes': {'codex': {'agent-0': 'custom-agents-agent-0'}}}
    path.write_text(json.dumps(mapping), encoding='utf8')
    cache = tmp_path / 'cache'
    old = si.generar(str(root), runtime='codex', cache=str(cache))
    assert si.generar(str(root), runtime='codex', cache=str(cache))['cache'] is True
    mapping['runtimes']['codex']['agent-0'] = 'custom-agents-renamed'
    path.write_text(json.dumps(mapping), encoding='utf8')
    updated = si.generar(str(root), runtime='codex', cache=str(cache))
    assert updated['cache'] is False and updated['hash'] != old['hash']
    assert 'custom-agents-renamed — ' in updated['texto']


def test_dev_json_off_y_corrupto(tmp_path):
    root = plugin(tmp_path)
    proj = tmp_path / "proj"
    (proj / ".claude").mkdir(parents=True)
    env = {"CLAUDE_PROJECT_DIR": str(proj), "CLAUDE_PLUGIN_ROOT": str(root)}
    (proj / ".claude" / "dev.json").write_text('{"sesion": {"indice": false}}', encoding="utf-8")
    assert run([], env) == (0, "", "")
    assert not (proj / ".claude" / ".skill-index.cache").exists()
    (proj / ".claude" / "dev.json").write_text('{"sesion": {"indice": true}}', encoding="utf-8")
    assert "Comandos:" in run([], env)[1]
    (proj / ".claude" / "dev.json").write_text('{ roto', encoding="utf-8")          # corrupto → activado
    assert "Comandos:" in run([], env)[1]


def test_exit_0_siempre_con_root_inexistente_y_cache_no_escribible(tmp_path):
    assert run(["--root", str(tmp_path / "no-existe")]) == (0, "", "")
    root = plugin(tmp_path)
    rc, out, _ = run(["--root", str(root), "--cache", str(tmp_path / "fichero-plano" / "x" / "cache")])
    assert rc == 0 and "Comandos:" in out
    # caché apuntando a un fichero como directorio padre → se ignora el fallo de escritura
    (tmp_path / "plano").write_text("x", encoding="utf-8")
    rc, out, _ = run(["--root", str(root), "--cache", str(tmp_path / "plano" / "cache")])
    assert rc == 0 and "Comandos:" in out


# ------------------------------------------------------------------ H-21 (auditoría 2026-11-09)

def test_h21_indice_del_repo_prioriza_las_piezas_del_ciclo_dentro_del_tope():
    idx = si.construir(si.piezas(str(REPO)))
    lineas = idx["lineas"]
    for nombre in ("/setup", "/work-resume", "tdd", "unit-tests", "planner",
                   "qa", "reviewer"):
        assert any(l.split(" ", 1)[0] == nombre or l.startswith(nombre + " — ") for l in lineas), nombre
    assert idx["chars"] <= si.LIMITE_CHARS and idx["n_lineas"] <= si.LIMITE_LINEAS
    skills = lineas[lineas.index("Skills:") + 1:lineas.index("Agentes:")]
    nombres = [l.split(" — ", 1)[0] for l in skills if " — " in l]
    assert nombres.index("tdd") < nombres.index("adversarial-review") + 3
    assert "voice-profile" not in nombres, "una skill opcional no desplaza a las del ciclo"


def test_h21_orden_de_prioridad_y_despues_alfabetico(tmp_path):
    ps = [("skill", nombre, "Algo concreto.", "", "") for nombre in ("zeta", "tdd", "alfa", "quick-implement")]
    lineas = si.construir(ps)["lineas"]
    skills = [l.split(" — ", 1)[0] for l in lineas[lineas.index("Skills:") + 1:]]
    assert skills == ["quick-implement", "tdd", "alfa", "zeta"]


def test_h21_dev_json_con_bom_respeta_indice_false(tmp_path):
    root = plugin(tmp_path)
    proj = tmp_path / "proj"
    (proj / ".claude").mkdir(parents=True)
    env = {"CLAUDE_PROJECT_DIR": str(proj), "CLAUDE_PLUGIN_ROOT": str(root)}
    (proj / ".claude" / "dev.json").write_bytes(b"\xef\xbb\xbf" + b'{"sesion": {"indice": false}}')
    assert run([], env) == (0, "", "")


def test_fix1_a1_todos_los_agentes_y_los_comandos_del_ciclo_siempre_visibles():
    """A1 (revisión fase 2): la cuota fija por grupo dejaba 5 agentes; se resumen las skills opcionales."""
    idx = si.construir(si.piezas(str(REPO)))
    lineas = idx["lineas"]
    agentes = lineas[lineas.index("Agentes:") + 1:]
    nombres = {l.split(" — ", 1)[0] for l in agentes if " — " in l}
    esperados = {f[:-3] for f in os.listdir(REPO / "agents") if f.endswith(".md")}
    assert len(esperados) == 10 and nombres == esperados, (nombres, esperados)
    for cmd in ("/setup", "/dev-cycle", "/pm-cycle", "/work-resume"):
        assert any(l.startswith(cmd + " ") or l.startswith(cmd + " —") for l in lineas), cmd
    assert idx["chars"] <= si.LIMITE_CHARS and idx["n_lineas"] <= si.LIMITE_LINEAS



def test_fix2_a_m3_rama_proporcional_conserva_agentes_y_comandos_del_ciclo():
    """A-M3 (revisión fase 2 intento 2): con tantos agentes que la cuota fija no cabe, el reparto
    proporcional sigue mostrando los 10 agentes del plugin y los comandos clave."""
    reales = list(si.PRIORIDAD["agent"])
    ps = [("agent", n, "Rol del plugin.", "", "") for n in reales]
    ps += [("agent", f"zz-extra-{i:02d}", "Agente extra.", "", "") for i in range(40)]
    ps += [("command", n, "Comando.", "", "") for n in ("dev-cycle", "pm-cycle", "setup", "work-resume", "zz-otro")]
    ps += [("skill", f"skill-{i:02d}", "Skill.", "", "") for i in range(30)]
    idx = si.construir(ps)
    lineas = idx["lineas"]
    nombres = {l.split(" — ", 1)[0].split(" ", 1)[0] for l in lineas if " — " in l}
    assert set(reales) <= nombres, set(reales) - nombres
    assert {"/dev-cycle", "/pm-cycle", "/setup", "/work-resume"} <= nombres
    assert idx["n_lineas"] <= si.LIMITE_LINEAS and idx["chars"] <= si.LIMITE_CHARS


def test_fix2_a_m4_docstrings_sin_cesion_proporcional_del_ciclo():
    fuente = (REPO / "agent-kits/shared/skill-index.py").read_text(encoding="utf-8")
    cupos = fuente[fuente.index("def _cupos"):][:900]
    assert "cede proporcionalmente" not in cupos
    assert "agentes" in fuente[:1200] and "PRIORIDAD" in fuente[:1500]


# --- plugin-audit-2 T-20: cabecera sola para el bloque de sesión de Claude Code ---
@pytest.mark.parametrize('runtime', ['claude', 'codex', 'opencode'])
def test_t20_cabecera_sola_son_las_tres_lineas_de_cabecera_sin_listado(runtime):
    texto = si.cabecera_sola(runtime)
    lineas = texto.splitlines()
    assert len(lineas) == 3 and lineas[0].startswith('Plugin custom-agents')
    assert lineas[1:] == si.CABECERAS_RUNTIME[runtime][1:]
    assert 'Skills:' not in texto and 'Comandos:' not in texto


def test_t20_solo_cabecera_respeta_sesion_indice_false(tmp_path):
    proj = tmp_path / 'proj'
    (proj / '.claude').mkdir(parents=True)
    (proj / '.claude' / 'dev.json').write_text('{"sesion": {"indice": false}}', encoding='utf-8')
    env = {'CLAUDE_PROJECT_DIR': str(proj)}
    rc, out, _err = run(['--root', str(REPO), '--runtime', 'claude', '--solo-cabecera'], env_extra=env)
    assert rc == 0 and out.strip() == ''
    (proj / '.claude' / 'dev.json').write_text('{}', encoding='utf-8')
    rc, out, _err = run(['--root', str(REPO), '--runtime', 'claude', '--solo-cabecera'], env_extra=env)
    assert rc == 0 and out.strip() == si.cabecera_sola('claude')


def test_fix1_solo_cabecera_rechaza_json(tmp_path):
    rc, out, err = run(["--root", str(REPO), "--solo-cabecera", "--json"],
                       env_extra={"CLAUDE_PROJECT_DIR": str(tmp_path)})
    assert (rc, out) == (2, "")
    assert "--json" in err and "--solo-cabecera" in err
