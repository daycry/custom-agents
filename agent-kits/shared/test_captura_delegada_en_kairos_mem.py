"""La activación de kairos-mem decide quién captura la sesión."""

import importlib.util
import json
import os
import shutil
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

SHARED = Path(__file__).resolve().parent
ROOT = SHARED.parents[1]
KS = ROOT / "skills" / "knowledge-services"
DATOS = KS / "scripts" / "fixtures"
AVISO = "captura de sesión delegada en kairos-mem"


def cargar(ruta):
    spec = importlib.util.spec_from_file_location("delegacion_" + ruta.stem, ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


hooks = cargar(ROOT / "tests" / "test_hooks_shell.py")
doble = cargar(DATOS / "kairos_mem_doble.py")


@pytest.fixture
def proyecto(tmp_path, monkeypatch):
    raiz, _ = hooks.proyecto(tmp_path)
    (raiz / ".git").mkdir()  # kairos-mem solo captura dentro de un repositorio
    for variable in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(variable, str(tmp_path))
    monkeypatch.setenv("CLAUDE_PLUGIN_ROOT", str(ROOT))
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(raiz))
    monkeypatch.delenv("KAIROS_MEM_BIN", raising=False)
    monkeypatch.setenv("PATH", str(tmp_path / "vacio"))
    monkeypatch.setenv("CUSTOM_AGENTS_RUNTIME", "claude")
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / ".claude"))
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / ".codex"))
    return raiz


def instalar(raiz, monkeypatch):
    estado = {"logged_in": True, "resource": "https://kairos.example.com", "project_id": "demo",
              "scopes": ["read", "write"], "expires_at": None, "capture": True, "kind": "oauth",
              "permissions": ["read", "write", "publish", "validate"], "features": None, "checked_at": None}
    _, registro, entorno = doble.crear_doble_cli(
        raiz / "bin", {"status": {"exit": 0, "stdout": estado}})
    for clave, valor in entorno.items():
        monkeypatch.setenv(clave, valor)
    return registro


PLUGIN = "kairos-mem@demo"


def escribir(ruta, datos):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos), encoding="utf-8")


def habilitar(perfil):
    escribir(perfil / "settings.json", {"enabledPlugins": {PLUGIN: True}})
    escribir(perfil / "plugins/installed_plugins.json", {"plugins": {PLUGIN: [{"scope": "user"}]}})


@pytest.fixture(params=["habilitado", "ausente", "registro", "variable", "path", "otro_perfil",
                        "local", "sin_instalar", "codex", "opencode", "desconocido"])
def delegado(request, proyecto, monkeypatch, tmp_path):
    caso = request.param
    perfil = tmp_path / ".claude"
    if caso in ("habilitado", "otro_perfil", "local", "sin_instalar", "desconocido"):
        habilitar(perfil)
    if caso == "otro_perfil":
        monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "otro"))
    elif caso == "local":
        escribir(proyecto / ".claude/settings.local.json", {"enabledPlugins": {PLUGIN: False}})
    elif caso == "sin_instalar":
        (perfil / "plugins/installed_plugins.json").unlink()
    elif caso in ("codex", "opencode", "desconocido"):
        monkeypatch.setenv("CUSTOM_AGENTS_RUNTIME", caso)
        habilitar(perfil)
        if caso == "codex":
            cfg = tmp_path / ".codex/config.toml"
            cfg.parent.mkdir()
            cfg.write_text(f'[plugins."{PLUGIN}"]\nenabled = true', encoding="utf-8")
        elif caso == "opencode":
            escribir(proyecto / "opencode.json", {"plugins": ["@daycry/kairos-mem@1.2.3"]})
    elif caso in ("registro", "variable", "path"):
        cli = tmp_path / ("kairos-mem.exe" if os.name == "nt" else "kairos-mem")
        cli.touch(mode=0o755)
        if caso == "registro":
            escribir(tmp_path / ".kairos/install.json", {"bin": str(cli)})
        elif caso == "variable":
            monkeypatch.setenv("KAIROS_MEM_BIN", str(cli))
        else:
            monkeypatch.setenv("PATH", str(tmp_path))
            monkeypatch.setenv("PATHEXT", ".EXE")
    return caso in ("habilitado", "opencode") or (caso == "codex" and importlib.util.find_spec("tomllib") is not None)


def test_turno_solo_se_registra_con_captura_propia(proyecto, delegado):
    comprobar_turno(proyecto, delegado)


def comprobar_turno(proyecto, delegado):
    turno = cargar(SHARED / "journal-prompt.py")
    turno.capture(str(proyecto), {"session_id": "demo", "prompt": "Consultar el estado del plan"})
    logs = list((proyecto / ".claude").glob("session-prompts-*.log"))
    assert len(logs) == (0 if delegado else 1)
    if logs:
        assert json.loads(logs[0].read_text(encoding="utf-8"))


def test_cierre_solo_deja_sobre_de_journal_con_captura_propia(proyecto, delegado):
    cierre = cargar(SHARED / "journal-capture.py")
    cierre.capture_end(str(proyecto), hooks.session_end(proyecto))
    assert len(hooks.outbox_pendientes(proyecto)) == (0 if delegado else 1)
    assert not list((proyecto / ".claude").glob("session-prompts-pendiente-*.json"))
    assert not hooks.entradas_journal(proyecto)


@pytest.mark.parametrize("origen", ["startup", "resume"])
def test_arranque_conserva_el_ledger_y_solo_reinyecta_el_journal_propio(proyecto, delegado, origen):
    hooks._owned_history(proyecto, "anterior.md", "demo", "Resumen del turno anterior")
    contexto = cargar(ROOT / "hooks" / "session-context.py")
    salida = contexto.compose({"source": origen, "session_id": "nueva"}, root=str(proyecto), runtime=os.environ["CUSTOM_AGENTS_RUNTIME"])
    texto = json.loads(salida)["hookSpecificOutput"]["additionalContext"]
    assert "Ledger canónico" in texto
    assert ("Resumen del turno anterior" in texto) is not delegado


@pytest.fixture
def kairos():
    return cargar(KS / "backends" / "kairos.py")


@pytest.fixture
def cfg(proyecto):
    return {"_root": str(proyecto), "project_id": "demo", "journal": True, "hitos": True}


def encolar_sesion(kairos, cfg):
    datos = (DATOS / "ledger_hitos" / "journal.jsonl").read_text(encoding="utf-8")
    sobres = {}
    with patch.object(kairos._motor_entrega(), "encolar_lote", lambda cola, lote: sobres.update(lote)):
        resultado = kairos.capturar([json.loads(datos.splitlines()[0])], cfg)
    assert not resultado["fallos"]
    return list(sobres.values())


def test_solo_se_encola_el_episodio_de_sesion_con_captura_propia(kairos, cfg, delegado):
    assert len(encolar_sesion(kairos, cfg)) == (0 if delegado else 1)


@pytest.mark.parametrize("instalado", [True, False], ids=["con_kairos_mem", "sin_kairos_mem"])
def test_solo_se_envia_la_sesion_ya_encolada_con_captura_propia(kairos, cfg, proyecto, monkeypatch, instalado):
    sobre, = encolar_sesion(kairos, cfg)
    if instalado:
        habilitar(Path.home() / ".claude")
    cliente = Mock(spec=kairos.ClienteKairosMem)
    evento = json.loads(sobre["cuerpo"])["params"]["arguments"]["event"]
    recibo = {clave: evento[clave] for clave in ("event_id", "item_id", "version")}
    cliente.call_tool.return_value = {"result": {"structuredContent": {**recibo, "status": "accepted"}}}
    monkeypatch.setattr(kairos, "_cliente_escritura", lambda cfg: (cliente, None))
    resultado = kairos.enviar(sobre, cfg)
    assert cliente.call_tool.call_count == (0 if instalado else 1)
    if not instalado:
        cliente.call_tool.assert_called_once_with("remember", {"event": evento}, write=True)
        assert resultado["status"] == "pendiente"


NODE = shutil.which("node")


@pytest.mark.skipif(not NODE, reason="El doble de la CLI requiere Node")
@pytest.mark.parametrize("activo", [True, False])
def test_doctor_informa_de_la_captura(kairos, cfg, proyecto, monkeypatch, activo):
    if activo:
        habilitar(Path.home() / ".claude")
    instalar(proyecto, monkeypatch)
    monkeypatch.setenv("PATH", str(Path(NODE).parent))
    doctor = cargar(SHARED / "doctor.py")
    salud = kairos.health(cfg)
    assert salud["estado"] == "sano", salud
    filas = doctor._lineas_capacidades_backend("memoria", salud["capacidades"])
    aviso = AVISO if activo else "kairos-mem está instalado, pero no habilitado en este perfil: custom-agents sigue capturando"
    assert aviso in json.dumps(filas, ensure_ascii=False).lower()


@pytest.mark.skipif(not NODE, reason="El doble de la CLI requiere Node")
def test_doctor_explica_que_kairos_mem_habilitado_no_captura_fuera_de_un_repositorio(kairos, cfg, proyecto, monkeypatch):
    habilitar(Path.home() / ".claude")
    instalar(proyecto, monkeypatch)
    monkeypatch.setenv("PATH", str(Path(NODE).parent))
    (proyecto / ".git").rmdir()
    detalles = [fila["detalle"] for fila in kairos.health(cfg)["capacidades"]]
    assert "kairos-mem no captura fuera de un repositorio git: custom-agents sigue capturando" in detalles


@pytest.mark.parametrize("caso", ["ilegible", "enorme", "enlace", "lista", "invalido"])
def test_configuracion_dudosa_conserva_turno(proyecto, tmp_path, caso, monkeypatch):
    habilitar(tmp_path / ".claude")
    instalar(proyecto, monkeypatch)
    ruta = proyecto / ".claude/settings.local.json"
    if caso == "ilegible":
        ruta.mkdir()
    elif caso == "enlace":
        try:
            ruta.symlink_to(tmp_path / "ausente")
        except OSError as exc:
            if getattr(exc, "winerror", None) != 1314:
                raise
            # Sin permiso para crear el enlace, simular el resultado de lstat del enlace roto.
            import stat
            original = os.lstat
            monkeypatch.setattr(os, "lstat", lambda p, **k: Mock(st_mode=stat.S_IFLNK)
                                if str(p) == str(ruta) else original(p, **k))
    else:
        ruta.write_bytes({"enorme": b"{}" + b" " * 65536, "lista": b"[]", "invalido": b"{"}[caso])
    comprobar_turno(proyecto, False)


@pytest.mark.parametrize("runtime", ["codex", "opencode"])
def test_otro_runtime_no_delega(proyecto, tmp_path, monkeypatch, runtime):
    habilitar(tmp_path / ".claude")
    instalar(proyecto, monkeypatch)
    monkeypatch.setenv("CUSTOM_AGENTS_RUNTIME", runtime)
    comprobar_turno(proyecto, False)


def test_opencode_respeta_el_perfil_xdg_del_instalador(proyecto, tmp_path, monkeypatch):
    cfg = tmp_path / "xdg/opencode/opencode.json"
    escribir(cfg, {"plugin": ["@daycry/kairos-mem"]})
    monkeypatch.setenv("CUSTOM_AGENTS_RUNTIME", "opencode")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    comprobar_turno(proyecto, True)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "otro"))
    comprobar_turno(proyecto, False)


def test_claude_proyecto_habilita_solo_el_marketplace_instalado(proyecto, tmp_path):
    perfil = tmp_path / ".claude"
    habilitar(perfil)
    escribir(perfil / "settings.json", {"enabledPlugins": {PLUGIN: False}})
    ruta = proyecto / ".claude/settings.json"
    escribir(ruta, {"enabledPlugins": {PLUGIN: True}})
    comprobar_turno(proyecto, True)
    escribir(ruta, {"enabledPlugins": {"kairos-mem@otro": True}})
    comprobar_turno(proyecto, False)


def test_opencode_usuario_jsonc(proyecto, tmp_path, monkeypatch):
    cfg = tmp_path / ".config/opencode/opencode.jsonc"
    cfg.parent.mkdir(parents=True)
    cfg.write_text('{// usuario\n"plugins": ["@daycry/kairos-mem",],}', encoding="utf-8")
    monkeypatch.setenv("CUSTOM_AGENTS_RUNTIME", "opencode")
    comprobar_turno(proyecto, True)


@pytest.mark.parametrize("origen", ["startup", "resume", "drain"])
def test_delegar_conserva_el_log_y_el_sobre_sin_replay(proyecto, monkeypatch, origen):
    cierre = cargar(SHARED / "journal-capture.py")
    cierre.capture_end(str(proyecto), hooks.session_end(proyecto))
    sobre, = hooks.outbox_pendientes(proyecto)
    ruta = proyecto / ".claude/journal/outbox" / sobre
    previo = ruta.read_bytes()
    log = proyecto / ".claude/session-prompts-demo.log"
    log.write_bytes(b"previo")
    habilitar(Path.home() / ".claude")
    cierre.capture_end(str(proyecto), hooks.session_end(proyecto))
    contexto = cargar(ROOT / "hooks" / "session-context.py")
    contexto.compose({"source": origen}, runtime="claude", root=str(proyecto))
    assert log.read_bytes() == b"previo"
    assert ruta.read_bytes() == previo
    assert not hooks.entradas_journal(proyecto)


def test_la_delegacion_aplaza_sesiones_y_permite_hitos(kairos, cfg, proyecto, monkeypatch):
    sobre, = encolar_sesion(kairos, cfg)
    habilitar(Path.home() / ".claude")
    assert kairos.motivo_episodio({"tipo": "sesion"}, cfg)["motivo"] == AVISO
    assert kairos.politica_captura(dict(cfg, hitos=False)) == {
        "permitida": False, "detalle": AVISO, "conciliar": False}
    with patch.object(kairos, "_cliente_escritura", side_effect=AssertionError):
        for operacion in (kairos.estado_remoto, kairos.enviar):
            assert operacion(sobre, cfg) == {"status": "delegado", "causa": AVISO}
    hito = {"tipo": "hito", "slug": "demo", "origen": "decision", "artefacto": "design.md",
            "ocurrencia": 1, "fecha": "2026-12-01T15:00:00Z", "title": "Diseño", "content": (DATOS / "ledger_hitos/design.md").read_text(encoding="utf-8")}
    lote = {}
    with patch.object(kairos._motor_entrega(), "encolar_lote", lambda cola, datos: lote.update(datos)):
        assert kairos.capturar([hito], cfg)["ok"]
    pendiente, = lote.values()
    evento = json.loads(pendiente["cuerpo"])["params"]["arguments"]["event"]
    recibo = {clave: evento[clave] for clave in ("event_id", "item_id", "version")}
    respuesta = {"result": {"structuredContent": {**recibo, "status": "accepted"}}}
    with patch.object(kairos, "_cliente_escritura", return_value=(Mock(), None)), \
            patch.object(kairos, "_enviar_sobre", return_value=respuesta) as enviar:
        assert kairos.enviar(pendiente, cfg) == {"status": "pendiente"}
        enviar.assert_called_once()


ACTIVACIONES = {
    "claude": lambda perfil, raiz: habilitar(perfil / ".claude"),
    "opencode": lambda perfil, raiz: escribir(raiz / "opencode.json", {"plugin": ["@daycry/kairos-mem"]}),
}


@pytest.mark.parametrize("runtime", sorted(ACTIVACIONES))
def test_fuera_de_un_repositorio_no_se_delega(proyecto, tmp_path, monkeypatch, runtime):
    monkeypatch.setenv("CUSTOM_AGENTS_RUNTIME", runtime)
    ACTIVACIONES[runtime](tmp_path, proyecto)
    (proyecto / ".git").rmdir()
    comprobar_turno(proyecto, False)


@pytest.mark.skipif(importlib.util.find_spec("tomllib") is None, reason="Sin tomllib nunca se delega en Codex")
def test_codex_fuera_de_un_repositorio_no_delega(proyecto, tmp_path, monkeypatch):
    monkeypatch.setenv("CUSTOM_AGENTS_RUNTIME", "codex")
    cfg = tmp_path / ".codex/config.toml"
    cfg.parent.mkdir()
    cfg.write_text(f'[plugins."{PLUGIN}"]\nenabled = true', encoding="utf-8")
    (proyecto / ".git").rmdir()
    comprobar_turno(proyecto, False)


@pytest.mark.parametrize("superior", [False, True], ids=["raiz", "carpeta_superior"])
def test_sin_repositorio_solo_basta_el_enlace_kairos_de_la_raiz(proyecto, tmp_path, superior):
    habilitar(tmp_path / ".claude")
    (proyecto / ".git").rmdir()
    escribir((proyecto.parent if superior else proyecto) / ".kairos/project.json", {"version": 1})
    comprobar_turno(proyecto, not superior)


@pytest.mark.parametrize("marca", ["carpeta", "fichero"])
def test_el_repositorio_se_reconoce_desde_una_subcarpeta_y_en_un_worktree(proyecto, tmp_path, marca):
    habilitar(tmp_path / ".claude")
    if marca == "fichero":
        (proyecto / ".git").rmdir()
        (proyecto / ".git").write_text("gitdir: ../otro/.git/worktrees/demo", encoding="utf-8")
    interior = proyecto / "a/b"
    interior.mkdir(parents=True)
    assert cargar(SHARED / "captura-delegada.py").delegada(str(interior), "claude")


@pytest.mark.parametrize("ambito", ["proyecto", "usuario"])
def test_apagar_la_captura_en_kairos_mem_no_la_devuelve_a_custom_agents(proyecto, tmp_path, ambito):
    habilitar(tmp_path / ".claude")
    destino = proyecto / ".kairos/project.json" if ambito == "proyecto" else tmp_path / ".kairos/config.json"
    escribir(destino, {"version": 1, "capture": "off"})
    comprobar_turno(proyecto, True)


PROVEEDOR_FICTICIO = {"id": "memoria-ficticia", "plugin": "memoria-ficticia", "paquete": "@demo/memoria-ficticia",
                      "solo_en_repositorio_git": True, "enlace": ".ficticia/enlace.json", "aviso": "captura delegada"}


def detector_con(tmp_path, monkeypatch, declaracion):
    detector = cargar(SHARED / "captura-delegada.py")
    ruta = tmp_path / "proveedores.json"
    if declaracion is not None:
        ruta.write_text(declaracion if isinstance(declaracion, str) else json.dumps(declaracion), encoding="utf-8")
    monkeypatch.setattr(detector, "DECLARACION", str(ruta))
    return detector


def activar_ficticio(proyecto, tmp_path, runtime):
    clave = "memoria-ficticia@demo"
    if runtime == "claude":
        escribir(tmp_path / ".claude/settings.json", {"enabledPlugins": {clave: True}})
        escribir(tmp_path / ".claude/plugins/installed_plugins.json", {"plugins": {clave: [{"scope": "user"}]}})
    elif runtime == "codex":
        cfg = tmp_path / ".codex/config.toml"
        cfg.parent.mkdir()
        cfg.write_text(f'[plugins."{clave}"]\nenabled = true', encoding="utf-8")
    else:
        escribir(proyecto / "opencode.json", {"plugin": ["@demo/memoria-ficticia@2.0.0"]})


@pytest.mark.parametrize("runtime", ["claude", "codex", "opencode"])
def test_cualquier_proveedor_declarado_recibe_la_captura_sin_cambiar_el_detector(proyecto, tmp_path, monkeypatch, runtime):
    if runtime == "codex" and importlib.util.find_spec("tomllib") is None:
        pytest.skip("Sin tomllib nunca se delega en Codex")
    detector = detector_con(tmp_path, monkeypatch, {"version": 1, "proveedores": [PROVEEDOR_FICTICIO]})
    habilitar(tmp_path / ".claude")
    assert detector.delegada(str(proyecto), runtime) is None  # kairos-mem no está declarado aquí
    activar_ficticio(proyecto, tmp_path, runtime)
    assert detector.delegada(str(proyecto), runtime)["id"] == "memoria-ficticia"
    (proyecto / ".git").rmdir()
    assert detector.delegada(str(proyecto), runtime) is None
    escribir(proyecto / ".ficticia/enlace.json", {})
    assert detector.delegada(str(proyecto), runtime)["id"] == "memoria-ficticia"


def test_un_proveedor_que_captura_en_cualquier_carpeta_no_exige_repositorio(proyecto, tmp_path, monkeypatch):
    libre = {**PROVEEDOR_FICTICIO, "solo_en_repositorio_git": False}
    detector = detector_con(tmp_path, monkeypatch, {"version": 1, "proveedores": [libre]})
    activar_ficticio(proyecto, tmp_path, "claude")
    (proyecto / ".git").rmdir()
    assert detector.delegada(str(proyecto), "claude")["id"] == "memoria-ficticia"


@pytest.mark.parametrize("declaracion", [
    None, "{", "[]", {"version": 2, "proveedores": [PROVEEDOR_FICTICIO]}, {"version": 1},
    {"version": 1, "proveedores": [PROVEEDOR_FICTICIO, {"id": "incompleto"}]},
    {"version": 1, "proveedores": [{**PROVEEDOR_FICTICIO, "enlace": "../fuera.json"}]},
    json.dumps({"version": 1, "proveedores": [PROVEEDOR_FICTICIO]}) + " " * 65536,
], ids=["ausente", "invalido", "lista", "version", "sin_lista", "incompleto", "enlace_exterior", "enorme"])
def test_una_declaracion_que_no_se_entiende_no_delega(proyecto, tmp_path, monkeypatch, declaracion):
    detector = detector_con(tmp_path, monkeypatch, declaracion)
    activar_ficticio(proyecto, tmp_path, "claude")
    assert detector.delegada(str(proyecto), "claude") is None


def test_el_hogar_del_operador_no_afecta_al_subproceso(tmp_path, monkeypatch, tmp_path_factory):
    import subprocess
    import sys

    operador = tmp_path / "operador"
    habilitar(operador / ".claude")
    for nombre in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(nombre, str(operador))
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(operador / ".claude"))
    monkeypatch.setenv("CODEX_HOME", str(operador / ".codex"))
    monkeypatch.setenv("KAIROS_MEM_BIN", str(operador / "cli.mjs"))
    # Simula el entorno heredado justo antes de aplicar la misma fixture de la suite.
    conftest = cargar(ROOT / "conftest.py")
    conftest.perfil_aislado.__wrapped__(monkeypatch, tmp_path_factory)
    codigo = ("import os,runpy,sys; "
              "assert not any(os.getenv(k) for k in ('CLAUDE_CONFIG_DIR','CODEX_HOME','KAIROS_MEM_BIN')); "
              "assert not runpy.run_path(sys.argv[1])['delegada'](sys.argv[2], 'claude')")
    subprocess.run([sys.executable, "-I", "-S", "-c", codigo, str(SHARED / "captura-delegada.py"),
                    str(tmp_path)], check=True)
