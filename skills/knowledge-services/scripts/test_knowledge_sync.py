"""Tests de `knowledge-sync.py` (knowledge-services T-07, ADR-018).

Cubre: routing aplicado ANTES de plan() (fail-closed, CA-09/CA-11), modos --dry-run/--check/
--rebuild, staging + dead-letter via outbox.py (CA-15, apply() roto no borra nada previo), y que
un adaptador `type: "test"` cargado desde fuera del árbol real del plugin recibe EXACTAMENTE las
entradas ya enrutadas (CA-12: añadir un backend no toca el núcleo).
"""
import importlib.util
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURES_BACKENDS = os.path.normpath(os.path.join(HERE, "..", "..", "..", "evals", "fixtures", "knowledge-services"))


def _load(nombre_fichero, nombre_modulo):
    ruta = os.path.join(HERE, nombre_fichero)
    spec = importlib.util.spec_from_file_location(nombre_modulo, ruta)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[nombre_modulo] = mod
    spec.loader.exec_module(mod)
    return mod


ks_sync = _load("knowledge-sync.py", "ks_sync_bajo_test")


def _taxonomy(root, categories, backend_cfg=None, enabled=True):
    cfg = {
        "version": 1,
        "id_prefix": "ks",
        "categories": categories,
        "evidence_levels": ["observation", "single_case", "validated_case",
                             "multiple_validated_cases", "human_confirmed_rule"],
        "backends": {
            "testx": {"type": "test", "enabled": enabled, "config": backend_cfg or {}},
        },
    }
    d = os.path.join(root, ".claude", "knowledge-services")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "taxonomy.json"), "w", encoding="utf-8") as f:
        json.dump(cfg, f)
    return cfg


def _entrada(root, folder, filename, id_, category, version=1, estado="aprobado", evidencia="observation"):
    d = os.path.join(root, "docs", "knowledge", "approved", folder)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, filename), "w", encoding="utf-8") as f:
        f.write(
            f"---\nid: {id_}\nversion: {version}\nestado: {estado}\ncategory: {category}\n"
            f"evidencia: {evidencia}\nfuentes:\n  - a\ntags:\n  - clave:valor\n---\n\ncuerpo de {id_}\n"
        )


def _categorias():
    return [
        {"key": "ENRUTADA", "folder": "gotchas", "min_evidence": "observation",
         "routing": {"testx": True}},
        {"key": "SIN_ROUTING", "folder": "gotchas", "min_evidence": "observation"},
        {"key": "DESACTIVADA", "folder": "adr", "min_evidence": "observation",
         "routing": {"testx": False}},
        {"key": "RESUMEN", "folder": "lessons", "min_evidence": "observation",
         "routing": {"testx": "summary"}},
    ]


# ------------------------------------------------------------------ routing antes de plan

def test_dry_run_solo_incluye_categorias_enrutadas_a_true_o_summary(tmp_path, capsys):
    root = str(tmp_path)
    _taxonomy(root, _categorias())
    _entrada(root, "gotchas", "e1.md", "e1", "ENRUTADA")
    _entrada(root, "gotchas", "e2.md", "e2", "SIN_ROUTING")
    _entrada(root, "adr", "e3.md", "e3", "DESACTIVADA")
    _entrada(root, "lessons", "e4.md", "e4", "RESUMEN")

    exit_code = ks_sync.main(["--backend", "testx", "--root", root, "--dry-run", "--json",
                               "--backends-dir", FIXTURES_BACKENDS])
    assert exit_code == 0
    salida = json.loads(capsys.readouterr().out)
    ids = {op["id"] for op in salida["ops"]}
    assert ids == {"e1", "e4"}
    modos = {op["id"]: op["modo"] for op in salida["ops"]}
    assert modos["e1"] == "completo"
    assert modos["e4"] == "resumen"


def test_categoria_sin_routing_declarado_nunca_llega_al_adaptador(tmp_path, capsys):
    root = str(tmp_path)
    _taxonomy(root, _categorias())
    _entrada(root, "gotchas", "e2.md", "e2", "SIN_ROUTING")

    ks_sync.main(["--backend", "testx", "--root", root, "--dry-run", "--json",
                  "--backends-dir", FIXTURES_BACKENDS])
    salida = json.loads(capsys.readouterr().out)
    assert salida["ops"] == []


def test_routing_false_nunca_llega_al_adaptador(tmp_path, capsys):
    root = str(tmp_path)
    _taxonomy(root, _categorias())
    _entrada(root, "adr", "e3.md", "e3", "DESACTIVADA")

    ks_sync.main(["--backend", "testx", "--root", root, "--dry-run", "--json",
                  "--backends-dir", FIXTURES_BACKENDS])
    salida = json.loads(capsys.readouterr().out)
    assert salida["ops"] == []


# ------------------------------------------------------------------ modos del CLI

def test_check_llama_health_y_verify_sin_tocar_publicacion(tmp_path, capsys):
    root = str(tmp_path)
    _taxonomy(root, _categorias(), backend_cfg={"estado_salud": "sano"})
    exit_code = ks_sync.main(["--backend", "testx", "--root", root, "--check", "--json",
                              "--backends-dir", FIXTURES_BACKENDS])
    assert exit_code == 0
    salida = json.loads(capsys.readouterr().out)
    assert salida["health"]["estado"] == "sano"
    assert salida["verify"]["ok"] is True
    assert not os.path.isdir(os.path.join(root, ".claude", "knowledge-services", "_sync-outbox"))


def test_check_reporta_desfase_como_no_ok(tmp_path, capsys):
    root = str(tmp_path)
    _taxonomy(root, _categorias(), backend_cfg={"desfase": ["e1"]})
    exit_code = ks_sync.main(["--backend", "testx", "--root", root, "--check", "--json",
                              "--backends-dir", FIXTURES_BACKENDS])
    assert exit_code == 1
    salida = json.loads(capsys.readouterr().out)
    assert salida["verify"]["ok"] is False


def test_rebuild_recibe_todas_las_entradas_enrutadas(tmp_path, capsys):
    root = str(tmp_path)
    _taxonomy(root, _categorias())
    _entrada(root, "gotchas", "e1.md", "e1", "ENRUTADA")
    _entrada(root, "lessons", "e4.md", "e4", "RESUMEN")
    exit_code = ks_sync.main(["--backend", "testx", "--root", root, "--rebuild", "--json",
                              "--backends-dir", FIXTURES_BACKENDS])
    assert exit_code == 0
    salida = json.loads(capsys.readouterr().out)
    assert salida["rebuild"]["reconstruidos"] == 2


def test_modos_exclusivos_es_error_de_uso(tmp_path):
    root = str(tmp_path)
    _taxonomy(root, _categorias())
    assert ks_sync.main(["--backend", "testx", "--root", root, "--dry-run", "--check"]) == 2


# ------------------------------------------------------------------ publicacion real + outbox

def test_apply_real_publica_y_completa_en_outbox(tmp_path, capsys):
    root = str(tmp_path)
    _taxonomy(root, _categorias())
    _entrada(root, "gotchas", "e1.md", "e1", "ENRUTADA")
    exit_code = ks_sync.main(["--backend", "testx", "--root", root, "--json",
                              "--backends-dir", FIXTURES_BACKENDS])
    assert exit_code == 0
    salida = json.loads(capsys.readouterr().out)
    assert salida["apply"]["aplicados"] == 1

    dir_outbox = os.path.join(root, ".claude", "knowledge-services", "_sync-outbox", "testx")
    done = os.path.join(dir_outbox, "done")
    assert os.path.isdir(done)
    assert any(n.endswith(".json") and not n.endswith(".manifest.json") for n in os.listdir(done))


def test_reejecucion_es_idempotente_en_el_resultado(tmp_path, capsys):
    root = str(tmp_path)
    _taxonomy(root, _categorias())
    _entrada(root, "gotchas", "e1.md", "e1", "ENRUTADA")
    ks_sync.main(["--backend", "testx", "--root", root, "--json", "--backends-dir", FIXTURES_BACKENDS])
    capsys.readouterr()
    exit_code = ks_sync.main(["--backend", "testx", "--root", root, "--json",
                              "--backends-dir", FIXTURES_BACKENDS])
    assert exit_code == 0
    salida = json.loads(capsys.readouterr().out)
    assert salida["apply"]["aplicados"] == 1


def test_apply_roto_reencola_con_backoff_y_no_borra_publicacion_anterior(tmp_path, capsys):
    """gap 116 (revision de dos lentes, intento 2 fix2): un fallo de `apply()` reencola con
    backoff en vez de ir directo a dead-letter (podria ser transitorio) — solo tras agotar los
    reintentos de ESE MISMO envelope cae a dead-letter (comportamiento de
    `outbox.reencolar_o_dead_letter`, ya cubierto por su propia suite)."""
    root = str(tmp_path)
    _taxonomy(root, _categorias())
    _entrada(root, "gotchas", "e1.md", "e1", "ENRUTADA")

    # Primera corrida: publica de verdad.
    ks_sync.main(["--backend", "testx", "--root", root, "--json", "--backends-dir", FIXTURES_BACKENDS])
    capsys.readouterr()
    dir_outbox = os.path.join(root, ".claude", "knowledge-services", "_sync-outbox", "testx")
    done_antes = set(os.listdir(os.path.join(dir_outbox, "done")))

    # Segunda corrida: se fuerza el error de apply() reescribiendo taxonomy.json con el flag.
    _taxonomy(root, _categorias(), backend_cfg={"forzar_error_apply": True})
    exit_code = ks_sync.main(["--backend", "testx", "--root", root, "--json",
                              "--backends-dir", FIXTURES_BACKENDS])
    assert exit_code == 1
    err = capsys.readouterr().err
    assert "apply()" in err and "puede haberse aplicado parcialmente" in err
    assert "--outbox-status" in err
    assert "envelope: reencolado" in err  # gap 116: NO dead-letter al primer fallo

    dead = os.path.join(dir_outbox, "dead-letter")
    assert not os.path.isdir(dead) or not os.listdir(dead)
    # el envelope fallido sigue vivo en outbox/, en backoff, listo para reintentarse mas tarde
    assert any(n.endswith(".json") for n in os.listdir(os.path.join(dir_outbox, "outbox")))
    # La publicacion de la primera corrida sigue intacta en done/.
    assert set(os.listdir(os.path.join(dir_outbox, "done"))) == done_antes


def test_drenaje_de_envelope_propio_reencolado_agota_intentos_y_va_a_dead_letter(tmp_path, capsys):
    """gap 128 (Critical): un envelope PROPIO reencolado tras un fallo real de `apply()` ya no se
    queda atascado para siempre — cada corrida futura lo DRENA y reintenta aplicarlo; si el
    backend sigue roto, escala de verdad (`intentos` sube en cada drenaje) hasta `MAX_INTENTOS` y
    cae a dead-letter con causa REAL (antes: nunca llegaba, se trataba como "ajeno" sin fin)."""
    root = str(tmp_path)
    _taxonomy(root, _categorias(), backend_cfg={"forzar_error_apply": True})
    _entrada(root, "gotchas", "e1.md", "e1", "ENRUTADA")
    dir_outbox = os.path.join(root, ".claude", "knowledge-services", "_sync-outbox", "testx")

    # Primera corrida: falla, reencola con backoff (intentos=1).
    exit_code = ks_sync.main(["--backend", "testx", "--root", root, "--json",
                              "--backends-dir", FIXTURES_BACKENDS])
    assert exit_code == 1
    capsys.readouterr()

    ob_mod = ks_sync._cargar_por_ruta(  # noqa: SLF001
        os.path.join(ks_sync.SHARED, "outbox.py"), "ks_outbox_test_drenaje_dl")
    # libera el backoff para poder drenarlo de inmediato en la siguiente corrida (test determinista,
    # sin esperar minutos reales)
    ob_mod.reintentar_ahora(dir_outbox)

    for _ in range(2):  # de intentos=1 a intentos=3 (MAX_INTENTOS) en dos drenajes mas
        ks_sync.main(["--backend", "testx", "--root", root, "--json",
                      "--backends-dir", FIXTURES_BACKENDS])
        capsys.readouterr()
        ob_mod.reintentar_ahora(dir_outbox)

    dead = os.listdir(os.path.join(dir_outbox, "dead-letter"))
    assert any(n.endswith(".causa.json") for n in dead)
    causa_json = next(n for n in dead if n.endswith(".causa.json"))
    with open(os.path.join(dir_outbox, "dead-letter", causa_json), encoding="utf-8") as f:
        causa = json.load(f)
    assert causa["intentos"] >= 3
    assert "RuntimeError" in causa["causa"]  # causa REAL, no generica


# ------------------------------------------------------------------ backend/adaptador invalidos

def test_backend_no_declarado_es_error_de_uso(tmp_path):
    root = str(tmp_path)
    _taxonomy(root, _categorias())
    assert ks_sync.main(["--backend", "no-existe", "--root", root]) == 2


def test_backend_desactivado_es_error_de_uso(tmp_path):
    root = str(tmp_path)
    _taxonomy(root, _categorias(), enabled=False)
    assert ks_sync.main(["--backend", "testx", "--root", root]) == 2


def test_adaptador_incompleto_falla_al_cargar_con_mensaje_claro(tmp_path):
    root = str(tmp_path)
    incompleto_dir = os.path.join(root, "adaptadores-incompletos")
    os.makedirs(incompleto_dir, exist_ok=True)
    with open(os.path.join(incompleto_dir, "incompleto.py"), "w", encoding="utf-8") as f:
        f.write("def health(cfg):\n    return {'estado': 'sano'}\n")
    cfg = {
        "version": 1,
        "id_prefix": "ks",
        "categories": _categorias(),
        "backends": {"testx": {"type": "incompleto", "enabled": True, "config": {}}},
    }
    d = os.path.join(root, ".claude", "knowledge-services")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "taxonomy.json"), "w", encoding="utf-8") as f:
        json.dump(cfg, f)

    exit_code = ks_sync.main(["--backend", "testx", "--root", root, "--check",
                              "--backends-dir", incompleto_dir])
    assert exit_code == 2


# ------------------------------------------------------------------ fix1 (2026-09-18): gaps 84/88/90/91/104

def test_check_reporta_error_de_adaptador_como_exit_1_sin_traceback(tmp_path, capsys):
    """gap 90: `health()`/`verify()` de un adaptador que lanza no tumban el CLI con traceback."""
    root = str(tmp_path)
    _taxonomy(root, _categorias(), backend_cfg={"forzar_error_health": True})
    exit_code = ks_sync.main(["--backend", "testx", "--root", root, "--check",
                              "--backends-dir", FIXTURES_BACKENDS])
    assert exit_code == 1
    err = capsys.readouterr().err
    assert "falló" in err and "RuntimeError" in err


def test_plan_roto_reporta_exit_1_sin_traceback(tmp_path, capsys):
    """gap 90: `plan()` de un adaptador que lanza (camino de publicación real) sale limpio."""
    root = str(tmp_path)
    _taxonomy(root, _categorias(), backend_cfg={"forzar_error_plan": True})
    _entrada(root, "gotchas", "e1.md", "e1", "ENRUTADA")
    exit_code = ks_sync.main(["--backend", "testx", "--root", root, "--json",
                              "--backends-dir", FIXTURES_BACKENDS])
    assert exit_code == 1
    err = capsys.readouterr().err
    assert "plan" in err and "RuntimeError" in err
    # no se escribió nada en la outbox: el fallo fue antes de llegar a ella
    assert not os.path.isdir(os.path.join(root, ".claude", "knowledge-services", "_sync-outbox"))


def test_omitidas_por_routing_se_informan_por_stderr(tmp_path, capsys):
    """gap 84: una entrada sin routing para este backend no desaparece en silencio."""
    root = str(tmp_path)
    _taxonomy(root, _categorias())
    _entrada(root, "gotchas", "e1.md", "e1", "ENRUTADA")
    _entrada(root, "gotchas", "e2.md", "e2", "SIN_ROUTING")
    exit_code = ks_sync.main(["--backend", "testx", "--root", root, "--dry-run", "--json",
                              "--backends-dir", FIXTURES_BACKENDS])
    assert exit_code == 0
    err = capsys.readouterr().err
    assert "omitida" in err and "e2" in err


def test_reclamar_recoge_el_envelope_propio_aunque_haya_otro_pendiente(tmp_path, capsys):
    """gap 91/128: si `outbox/` ya tenía un envelope PROPIO pendiente de una corrida anterior (p.
    ej. un proceso muerto a medias con `apply()` reencolado), `_drenar_outbox_propia` lo DRENA
    (lo aplica y completa) ANTES de escribir el envelope fresco de esta corrida — ya no se queda
    reencolado para siempre (gap 128, corrige la deuda declarada en #116/#120: antes un envelope
    propio pendiente se trataba como "ajeno" indefinidamente)."""
    root = str(tmp_path)
    _taxonomy(root, _categorias())
    _entrada(root, "gotchas", "e1.md", "e1", "ENRUTADA")

    ob_mod = ks_sync._cargar_por_ruta(  # noqa: SLF001 - reuso deliberado en el propio test
        os.path.join(ks_sync.SHARED, "outbox.py"), "ks_outbox_test_reclamar")
    dir_outbox = os.path.join(root, ".claude", "knowledge-services", "_sync-outbox", "testx")
    ob_mod.escribir(dir_outbox, "sync-0-pendiente-propio", {"backend": "testx", "type": "test", "ops": []})

    exit_code = ks_sync.main(["--backend", "testx", "--root", root, "--json",
                              "--backends-dir", FIXTURES_BACKENDS])
    assert exit_code == 0
    salida = json.loads(capsys.readouterr().out)
    assert salida["apply"]["aplicados"] == 1
    # el envelope propio pendiente se drenó (aplicado y completado), no se quedó reencolado
    assert not os.path.isfile(os.path.join(dir_outbox, "outbox", "sync-0-pendiente-propio.json"))
    assert os.path.isfile(os.path.join(dir_outbox, "done", "sync-0-pendiente-propio.json"))


def test_drenaje_cede_el_paso_a_envelope_de_otro_backend_sin_incrementar_intentos(tmp_path, capsys):
    """gap 120/128: un envelope de OTRO backend/productor no se aplica ni se pierde — se le cede
    el paso (`outbox.ceder_paso`, sin tocar su `.intentos`) y sigue disponible para quien deba
    procesarlo."""
    root = str(tmp_path)
    _taxonomy(root, _categorias())
    _entrada(root, "gotchas", "e1.md", "e1", "ENRUTADA")

    ob_mod = ks_sync._cargar_por_ruta(  # noqa: SLF001
        os.path.join(ks_sync.SHARED, "outbox.py"), "ks_outbox_test_devolver")
    dir_outbox = os.path.join(root, ".claude", "knowledge-services", "_sync-outbox", "testx")
    ob_mod.escribir(dir_outbox, "sync-0-ajeno", {"backend": "otro-backend", "type": "test", "ops": []})

    exit_code = ks_sync.main(["--backend", "testx", "--root", root, "--json",
                              "--backends-dir", FIXTURES_BACKENDS])
    assert exit_code == 0
    salida = json.loads(capsys.readouterr().out)
    assert salida["apply"]["aplicados"] == 1
    sidecar_path = os.path.join(dir_outbox, "outbox", "sync-0-ajeno.json.intentos")
    assert os.path.isfile(os.path.join(dir_outbox, "outbox", "sync-0-ajeno.json"))
    with open(sidecar_path, encoding="utf-8") as f:
        sidecar = json.load(f)
    assert sidecar["intentos"] == 0
    assert sidecar["no_antes_de"] > 0  # cortesia, para no ser reclamado de inmediato otra vez


def test_outbox_status_imprime_estado_sin_tocar_taxonomia(tmp_path, capsys):
    """gap 120: `--outbox-status` reemplaza la referencia fantasma a un `--check` de la outbox
    (que nunca existió) por un flag real; funciona incluso sin `taxonomy.json` valido, porque solo
    necesita `outbox.estado()`."""
    root = str(tmp_path)
    exit_code = ks_sync.main(["--backend", "testx", "--root", root, "--outbox-status", "--json"])
    assert exit_code == 0
    salida = json.loads(capsys.readouterr().out)
    assert salida["backend"] == "testx"
    assert "outbox" in salida
    assert salida["outbox"]["outbox"] == 0  # cola vacia (nunca se escribio nada todavia)


def test_apply_exitoso_purga_done_antiguo(tmp_path, monkeypatch):
    """gap 125 (segunda mitad): tras `completar()`, se purga `done/` por retencion — sin esto
    crecia sin limite con un `.manifest.json` por corrida para siempre. gap 139 (fix3): el
    throttle de `_purgar_done_con_throttle` (como mucho una purga real cada `_PURGA_DONE_CADA_S`)
    se desactiva aqui (`0`) para poder purgar dos veces seguidas dentro del mismo test."""
    monkeypatch.setattr(ks_sync, "_PURGA_DONE_CADA_S", 0)
    root = str(tmp_path)
    _taxonomy(root, _categorias())
    _entrada(root, "gotchas", "e1.md", "e1", "ENRUTADA")
    ks_sync.main(["--backend", "testx", "--root", root, "--json", "--backends-dir", FIXTURES_BACKENDS])
    dir_outbox = os.path.join(root, ".claude", "knowledge-services", "_sync-outbox", "testx")
    done_dir = os.path.join(dir_outbox, "done")
    manifest_viejo = next(f for f in os.listdir(done_dir) if f.endswith(".manifest.json"))
    manifest_path = os.path.join(done_dir, manifest_viejo)
    with open(manifest_path, encoding="utf-8") as f:
        datos = json.load(f)
    datos["completado_en"] = "2020-01-01T00:00:00Z"  # muy anterior a RETENCION_DONE_DIAS
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(datos, f)

    _entrada(root, "gotchas", "e2.md", "e2", "ENRUTADA")
    ks_sync.main(["--backend", "testx", "--root", root, "--json", "--backends-dir", FIXTURES_BACKENDS])
    assert not os.path.isfile(manifest_path)  # se purgo tras la segunda publicacion


def test_entradas_enrutadas_no_reabren_el_fichero_md(tmp_path, monkeypatch):
    """gap 104: `_construir_entradas_enrutadas` usa los campos que ya trae `build_index()`
    (`category`/`evidencia`/`fuentes`/`tags`/`cuerpo`) en vez de reabrir cada `.md`."""
    root = str(tmp_path)
    _taxonomy(root, _categorias())
    _entrada(root, "gotchas", "e1.md", "e1", "ENRUTADA")

    ki = ks_sync._cargar_por_ruta(  # noqa: SLF001
        os.path.join(ks_sync.SHARED, "knowledge-index.py"), "ks_ki_test_no_reread")
    ks = ks_sync._cargar_por_ruta(os.path.join(ks_sync.SHARED, "knowledge-schema.py"), "ks_ks_test_no_reread")
    indice, errores = ki.build_index(root)
    assert errores == []

    aperturas = []
    real_open = open

    def _open_espia(ruta, *a, **kw):
        aperturas.append(ruta)
        return real_open(ruta, *a, **kw)

    config, _o, _r, _e = ks.cargar_taxonomia(root)
    monkeypatch.setattr("builtins.open", _open_espia)
    entradas, errores_e, omitidas = ks_sync._construir_entradas_enrutadas(  # noqa: SLF001
        ki, ks, root, config, "testx", indice)
    assert errores_e == []
    assert len(entradas) == 1
    assert entradas[0]["cuerpo"].strip() == "cuerpo de e1"
    assert not any(a.endswith("e1.md") for a in aperturas)


def test_export_dir_relativo_del_backend_recibe_root_absoluto(tmp_path, capsys):
    """gap 88: el `cfg` que llega al adaptador trae `_root` absoluto (nunca depende del cwd del
    proceso que invoca `knowledge-sync.py`)."""
    root = str(tmp_path)
    _taxonomy(root, _categorias())
    _entrada(root, "gotchas", "e1.md", "e1", "ENRUTADA")
    capturado = {}
    adaptador_dir = os.path.join(root, "adaptador-espia")
    os.makedirs(adaptador_dir, exist_ok=True)
    with open(os.path.join(adaptador_dir, "espia.py"), "w", encoding="utf-8") as f:
        f.write(
            "def health(cfg):\n    return {'estado': 'sano'}\n"
            "def plan(entries, cfg):\n"
            "    import json, os\n"
            "    with open(os.path.join(os.path.dirname(__file__), 'visto.json'), 'w') as fh:\n"
            "        json.dump({'root': cfg.get('_root')}, fh)\n"
            "    return []\n"
            "def apply(ops, cfg):\n    return {'aplicados': 0}\n"
            "def verify(cfg):\n    return {'ok': True, 'desfase': []}\n"
            "def rebuild(entries, cfg):\n    return {'reconstruidos': 0}\n"
            "def revoke(knowledge_id, cfg):\n    return {'revocado': knowledge_id}\n"
        )
    taxonomy = {
        "version": 1, "id_prefix": "ks", "categories": _categorias(),
        "evidence_levels": ["observation"],
        "backends": {"testx": {"type": "espia", "enabled": True, "config": {}}},
    }
    d = os.path.join(root, ".claude", "knowledge-services")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "taxonomy.json"), "w", encoding="utf-8") as f:
        json.dump(taxonomy, f)
    exit_code = ks_sync.main(["--backend", "testx", "--root", root, "--dry-run",
                              "--backends-dir", adaptador_dir])
    assert exit_code == 0
    with open(os.path.join(adaptador_dir, "visto.json"), "r", encoding="utf-8") as f:
        visto = json.load(f)
    assert visto["root"] == os.path.abspath(root)


def test_adaptador_tipo_desconocido_falla_al_cargar_con_mensaje_claro(tmp_path, capsys):
    root = str(tmp_path)
    cfg = {
        "version": 1,
        "id_prefix": "ks",
        "categories": _categorias(),
        "backends": {"testx": {"type": "no-existe", "enabled": True, "config": {}}},
    }
    d = os.path.join(root, ".claude", "knowledge-services")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "taxonomy.json"), "w", encoding="utf-8") as f:
        json.dump(cfg, f)

    exit_code = ks_sync.main(["--backend", "testx", "--root", root, "--check"])
    assert exit_code == 2
    assert "no se encontró un adaptador" in capsys.readouterr().err


# ------------------------------------------------------------------ fix4 (#72/#77)

def _adaptador_tmp(tmp_path, tipo, cuerpo_extra=""):
    """Escribe un adaptador de fixture completo (`backend_<tipo>.py`) en una carpeta propia y
    devuelve esa carpeta, para pasarla por `--backends-dir` (CA-12: el nucleo no cambia)."""
    d = tmp_path / f"adaptadores-{tipo}"
    d.mkdir(exist_ok=True)
    (d / f"backend_{tipo}.py").write_text(
        "def health(cfg):\n    return {'estado': 'sano'}\n\n"
        "def plan(entries, cfg):\n    return []\n\n"
        "def apply(ops, cfg):\n    return {'aplicados': 0}\n\n"
        "def verify(cfg):\n    return {'ok': True, 'desfase': []}\n\n"
        "def rebuild(entries, cfg):\n    return {'aplicados': 0}\n\n"
        "def revoke(kid, cfg):\n    return {'revocado': False}\n\n" + cuerpo_extra,
        encoding="utf-8")
    return str(d)


def test_propose_config_delega_en_la_funcion_opcional_del_adaptador(tmp_path, capsys):
    """El nucleo llama a `proponer_config(taxonomy, cfg)` SI el adaptador la define; el contenido
    de la propuesta es cosa del backend."""
    root = str(tmp_path)
    _taxonomy(root, _categorias())
    dir_adaptador = _adaptador_tmp(
        tmp_path, "test",
        "def proponer_config(taxonomy, cfg):\n"
        "    return {'texto': 'PROPUESTA DEL ADAPTADOR', 'entity_map': {'X': 'Y'}}\n")
    rc = ks_sync.main(["--backend", "testx", "--root", root, "--propose-config",
                       "--backends-dir", dir_adaptador])
    assert rc == 0
    assert "PROPUESTA DEL ADAPTADOR" in capsys.readouterr().out


def test_propose_config_en_un_backend_que_no_la_define_lo_dice_sin_traceback(tmp_path, capsys):
    root = str(tmp_path)
    _taxonomy(root, _categorias())
    rc = ks_sync.main(["--backend", "testx", "--root", root, "--propose-config",
                       "--backends-dir", FIXTURES_BACKENDS])
    assert rc == 2
    assert "no propone configuraci" in capsys.readouterr().err


def test_causa_con_ansi_del_adaptador_se_sanea_antes_de_imprimirla(tmp_path, capsys):
    """Gap #72 (Important, CWE-117): `knowledge-sync.py` interpolaba `{e}` tal cual (`:183`,
    `:387`, `:450`), asi que el texto CRUDO del servidor (secuencias ANSI, CRLF, 3 000
    caracteres) llegaba a stderr y a la `causa` persistida en la dead-letter. Mutante: quitar
    `_sanear_causa` de esos tres puntos."""
    root = str(tmp_path)
    _taxonomy(root, _categorias())
    _entrada(root, "gotchas", "GOT-001.md", "ks.gotchas.uno", "ENRUTADA")
    dir_adaptador = _adaptador_tmp(
        tmp_path, "test",
        "def _explota():\n"
        "    raise RuntimeError('\\x1b[2Jbanner falso\\r\\n' + 'A' * 3000)\n")
    # `plan` del adaptador de fixture no explota: se sustituye por uno que si lo hace
    ruta = os.path.join(dir_adaptador, "backend_test.py")
    fuente = io.open(ruta, encoding="utf-8").read().replace(
        "def plan(entries, cfg):\n    return []", "def plan(entries, cfg):\n    _explota()")
    io.open(ruta, "w", encoding="utf-8").write(fuente)
    rc = ks_sync.main(["--backend", "testx", "--root", root, "--backends-dir", dir_adaptador])
    err = capsys.readouterr().err
    assert rc == 1
    assert "\x1b" not in err
    assert "banner falso" in err
    assert len(err) < 1000


def test_la_causa_sanea_bidi_separadores_unicode_y_controles_u0080_a_u009f():
    """Mutante #93: la clase `[\x00-\x1f\x7f]` de `_sanear_causa` dejaba pasar los controles bidi
    (`U+202E` RLO invierte visualmente lo que lee el humano), los separadores Unicode
    `U+2028`/`U+2029` (muchos visores los rompen como salto de linea, igual que el CRLF de #72)
    y los C1 `U+0080-U+009F` (entre ellos `U+009B`, el CSI de un caracter) — y esta causa se
    imprime por stderr y se persiste como `causa` en la dead-letter."""
    saneada = ks_sync._sanear_causa("a\u202eb c d\u009be⁦f\u0080g")
    for prohibido in ("\u202e", " ", " ", "\u009b", "⁦", "\u0080"):
        assert prohibido not in saneada, repr(prohibido)
    assert "abcdefg" == saneada.replace(" ", "")


def test_la_causa_sanea_cc_cf_zl_zp_completos():
    """#25 (intento 3): U+200E/U+200F/U+061C (Cf) pasaban; la clase debe cubrir Cc/Cf/Zl/Zp."""
    import unicodedata
    mezcla = "a‎b‏c؜d​e⁠f﻿g h ij\x1bk­l"
    saneada = ks_sync._sanear_causa(mezcla)
    for c in saneada:
        assert unicodedata.category(c) not in ("Cc", "Cf", "Zl", "Zp"), repr(c)
    assert saneada.replace(" ", "") == "abcdefghijkl"
    assert ks_sync._sanear_causa("ñandú 知識") == "ñandú 知識"


def test_avisos_grupo_json_sin_backend_sale_en_ascii(tmp_path, capsys):
    root = str(tmp_path)
    d = os.path.join(root, ".claude", "knowledge-services")
    os.makedirs(d)
    with open(os.path.join(d, "taxonomy.json"), "w", encoding="utf-8") as f:
        json.dump({"version": 1, "id_prefix": "ks",
                   "categories": [{"key": "X", "folder": "gotchas", "min_evidence": "observation"}],
                   "backends": {"b‎ñ": {"type": "no-existe-t14", "enabled": False,
                                                        "config": {}}}}, f)
    assert ks_sync.main(["--root", root, "--avisos-grupo", "--json"]) == 0
    crudo = capsys.readouterr().out
    assert crudo.isascii(), crudo
    assert json.loads(crudo)["avisos"], "el aviso de adaptador ausente debe existir"


# ------------------------------------------------------------------ fix3 Fase 3 (#133)

def test_check_imprime_el_veredicto_incompleto_y_sale_no_cero(tmp_path, capsys):
    """Gap #133: `--check` imprimia `verify: ok []` y salia 0 con la verificacion INCOMPLETA (el
    tercer veredicto del gap #120), tirando `no_verificado` y el `aviso` -incluido el remedio de
    migracion `--rebuild`-. «No he podido mirarlo» no es «esta todo bien»."""
    root = str(tmp_path)
    _taxonomy(root, _categorias(), backend_cfg={
        "estado_salud": "sano", "no_verificado": 7,
        "aviso_verify": "7 entrada(s) sin confirmar; republica con `--rebuild`"})
    exit_code = ks_sync.main(["--backend", "testx", "--root", root, "--check",
                              "--backends-dir", FIXTURES_BACKENDS])
    salida = capsys.readouterr().out
    assert exit_code != 0, salida
    assert "incompleto" in salida, salida
    assert "no_verificado: 7" in salida, salida
    assert "rebuild" in salida, salida


def test_check_sin_desfase_sigue_saliendo_cero(tmp_path, capsys):
    root = str(tmp_path)
    _taxonomy(root, _categorias(), backend_cfg={"estado_salud": "sano"})
    assert ks_sync.main(["--backend", "testx", "--root", root, "--check",
                         "--backends-dir", FIXTURES_BACKENDS]) == 0
    assert "verify: ok" in capsys.readouterr().out


# ------------------------------------------------------------------ CA-15 (aviso de grupo, funcion OPCIONAL)

_ESTADO_GRUPO = (
    "def estado_grupo(cfg, consultar_servidor=False):\n"
    "    if cfg.get('fallar'):\n        raise RuntimeError('boom')\n"
    "    return {'estado': cfg.get('estado', 'no_verificado'), 'origen': 'local',\n"
    "            'aviso': cfg.get('aviso', '')}\n")


def _taxonomia_grupos(root, backends):
    d = os.path.join(root, ".claude", "knowledge-services")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "taxonomy.json"), "w", encoding="utf-8") as f:
        json.dump({"version": 1, "id_prefix": "ks",
                   "categories": [{"key": "X", "folder": "gotchas", "min_evidence": "observation"}],
                   "backends": {bid: {"type": tipo, "enabled": False, "config": cfg}
                                for bid, (tipo, cfg) in backends.items()}}, f)
    return d


def test_aviso_grupo_delegado_en_el_adaptador_y_exit_0(tmp_path, capsys):
    root = str(tmp_path)
    dir_ad = _adaptador_tmp(tmp_path, "grupo", _ESTADO_GRUPO)
    _taxonomia_grupos(root, {"memoria": ("grupo", {"estado": "otro_origen", "aviso": "viene de x"})})
    assert ks_sync.main(["--backend", "memoria", "--root", root, "--avisos-grupo", "--json",
                         "--backends-dir", dir_ad]) == 0
    salida = json.loads(capsys.readouterr().out)
    assert salida["grupo"]["estado"] == "otro_origen" and salida["backend"] == "memoria"


def test_un_estado_grupo_que_lanza_degrada_a_no_verificado_exit_0(tmp_path, capsys):
    root = str(tmp_path)
    dir_ad = _adaptador_tmp(tmp_path, "grupo", _ESTADO_GRUPO)
    _taxonomia_grupos(root, {"memoria": ("grupo", {"fallar": True})})
    assert ks_sync.main(["--backend", "memoria", "--root", root, "--avisos-grupo", "--json",
                         "--backends-dir", dir_ad]) == 0
    assert json.loads(capsys.readouterr().out)["grupo"]["estado"] == "no_verificado"


def test_aviso_grupo_es_excluyente_con_los_otros_modos(tmp_path, capsys):
    root = str(tmp_path)
    dir_ad = _adaptador_tmp(tmp_path, "grupo", _ESTADO_GRUPO)
    _taxonomia_grupos(root, {"memoria": ("grupo", {})})
    assert ks_sync.main(["--backend", "memoria", "--root", root, "--avisos-grupo", "--check",
                         "--backends-dir", dir_ad]) == 2


def test_consultar_servidor_sin_avisos_grupo_es_error_de_uso(tmp_path, capsys):
    root = str(tmp_path)
    _taxonomia_grupos(root, {"memoria": ("grupo", {})})
    assert ks_sync.main(["--backend", "memoria", "--root", root, "--consultar-servidor"]) == 2


def test_aviso_grupo_adaptador_sin_la_funcion_sale_2(tmp_path, capsys):
    root = str(tmp_path)
    _taxonomy(root, _categorias())
    assert ks_sync.main(["--backend", "testx", "--root", root, "--avisos-grupo",
                         "--backends-dir", FIXTURES_BACKENDS]) == 2
    assert "estado_grupo" in capsys.readouterr().err


# ------------------------------------------------------------------ aviso de grupo sin --backend

def test_avisos_grupo_sin_backend_recorre_los_que_avisan_y_sale_0(tmp_path, capsys):
    """#4: el id del backend lo elige el proyecto; sin `--backend` se recorren todos los backends
    cuyo adaptador avisa de grupo, y siempre exit 0."""
    root = str(tmp_path)
    dir_ad = _adaptador_tmp(tmp_path, "grupo", _ESTADO_GRUPO)
    _taxonomia_grupos(root, {"memoria-a": ("grupo", {"estado": "otro_origen"}),
                             "memoria-b": ("grupo", {"estado": "otro_origen"}),
                             "sin-aviso": ("test", {})})
    argv = ["--root", root, "--avisos-grupo", "--backends-dir", dir_ad, "--backends-dir", FIXTURES_BACKENDS]
    assert ks_sync.main(argv + ["--json"]) == 0
    salida = json.loads(capsys.readouterr().out)
    assert [g["backend"] for g in salida["grupos"]] == ["memoria-a", "memoria-b"]
    assert all(g["grupo"]["estado"] == "otro_origen" for g in salida["grupos"])
    assert ks_sync.main(argv) == 0
    texto = capsys.readouterr().out
    assert "memoria-a" in texto and "memoria-b" in texto and "sin-aviso" not in texto


def test_avisos_grupo_sin_backend_nunca_bloquea(tmp_path, capsys):
    root = str(tmp_path)
    assert ks_sync.main(["--root", root, "--avisos-grupo"]) == 0             # sin taxonomy.json
    capsys.readouterr()
    d0 = os.path.join(root, ".claude", "knowledge-services")
    os.makedirs(d0, exist_ok=True)
    with open(os.path.join(d0, "taxonomy.json"), "w", encoding="utf-8") as f:
        json.dump({"version": 1, "id_prefix": "ks", "categories": [
            {"key": "X", "folder": "gotchas", "min_evidence": "observation"}], "backends": {}}, f)
    assert ks_sync.main(["--root", root, "--avisos-grupo"]) == 0             # ninguno que avise
    assert "no hay backends" in capsys.readouterr().out
    with open(os.path.join(d0, "taxonomy.json"), "w", encoding="utf-8") as f:
        f.write("{no json")
    assert ks_sync.main(["--root", root, "--avisos-grupo"]) == 0             # taxonomia rota
    capsys.readouterr()
    assert ks_sync.main(["--root", root, "--avisos-grupo", "--backends-dir", str(tmp_path / "x")]) == 0
    capsys.readouterr()


def test_sin_backend_fuera_de_avisos_grupo_es_error_de_uso(tmp_path, capsys):
    assert ks_sync.main(["--root", str(tmp_path), "--dry-run"]) == 2
    assert "--backend" in capsys.readouterr().err


def test_setup_no_invoca_scripts_por_ruta_relativa_del_repo():
    """#4: en un proyecto consumidor `skills/...` no existe; todo script se localiza con el `find`
    de seis raíces (regla 5)."""
    import re
    raiz = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
    for rel in (("commands", "setup.md"), ("interop", "codex", "prompts", "setup.md"),
                ("interop", "opencode", "commands", "setup.md")):
        ruta = os.path.join(raiz, *rel)
        if not os.path.isfile(ruta):
            continue
        texto = open(ruta, encoding="utf-8").read()
        assert not re.search(r"python3?\s+(\./)?(skills|agent-kits)/", texto), rel


def test_avisos_grupo_sanea_el_id_del_backend(tmp_path, capsys):
    """#22: el recorrido de `--avisos-grupo` sin `--backend` imprimía el id del backend crudo."""
    root = str(tmp_path)
    dir_ad = _adaptador_tmp(tmp_path, "grupo", _ESTADO_GRUPO)
    _taxonomia_grupos(root, {"mem\x1b[2Jx\u202e": ("grupo", {}), "memoria-b": ("grupo", {})})
    assert ks_sync.main(["--root", root, "--avisos-grupo", "--backends-dir", dir_ad]) == 0
    cap = capsys.readouterr()
    assert "\x1b" not in cap.out and "\u202e" not in cap.out
    assert "mem" in cap.out and "memoria-b" in cap.out


# ------------------------------------------------------------------ plugin-audit-2 T-08/T-10

import pytest


@pytest.mark.parametrize("bid,tipo", [("heredado", "antiguo"), ("otro", "otro-heredado")])
def test_un_type_sin_adaptador_sale_con_el_aviso_generico_sin_traceback(tmp_path, capsys, bid, tipo):
    """T-41: una taxonomia heredada que declara un `type` sin adaptador no rompe con traceback:
    exit 2 con el MISMO aviso que cualquier adaptador ausente (sin lista de retirados) y el
    camino para anadir un backend propio; sin prometer ningun sustituto."""
    root = str(tmp_path)
    d = os.path.join(root, ".claude", "knowledge-services")
    os.makedirs(d, exist_ok=True)
    categorias = [{"key": "ENRUTADA", "folder": "gotchas", "min_evidence": "observation",
                   "routing": {bid: True}}]
    cfg = {"version": 1, "id_prefix": "ca", "categories": categorias,
           "backends": {bid: {"type": tipo, "enabled": True, "config": {}}}}
    with open(os.path.join(d, "taxonomy.json"), "w", encoding="utf-8") as f:
        json.dump(cfg, f)
    assert ks_sync.main(["--backend", bid, "--root", root, "--check"]) == 2
    err = capsys.readouterr().err
    assert "no se encontró un adaptador" in err and "add-backend.md" in err
    assert "retirado" not in err
    assert "Traceback" not in err and "kairos" not in err.lower()


def test_el_cargador_no_guarda_lista_de_retirados():
    """T-41: el cargador no conserva `RETIRADOS` ni la version de la retirada; ningun `type`
    recibe un mensaje propio."""
    ruta = os.path.join(HERE, "..", "backends", "__init__.py")
    spec = importlib.util.spec_from_file_location("ks_backends_t41", ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert not hasattr(mod, "RETIRADOS") and not hasattr(mod, "VERSION_RETIRADA")
    fuente = io.open(ruta, encoding="utf-8").read()
    assert "retirad" not in fuente.lower()


# ------------------------------------------------------------------ T-05 (auditoria-astra): identidad del lote
import re as _re
import subprocess as _subprocess
import textwrap as _textwrap
import time as _time


def _dir_outbox(root):
    return os.path.join(root, ".claude", "knowledge-services", "_sync-outbox", "testx")


def _sobres_done(root):
    done = os.path.join(_dir_outbox(root), "done")
    if not os.path.isdir(done):
        return []
    return sorted(n[:-len(".json")] for n in os.listdir(done)
                  if n.startswith("sync-") and n.endswith(".json") and not n.endswith(".manifest.json"))


def test_clave_unica_con_reloj_fijo_en_el_mismo_proceso(tmp_path, capsys, monkeypatch):
    """Dos publicaciones en el mismo milisegundo (reloj fijo) y el mismo pid: cada una tiene su lote."""
    root = str(tmp_path)
    _taxonomy(root, _categorias())
    _entrada(root, "gotchas", "e1.md", "e1", "ENRUTADA")
    monkeypatch.setattr(ks_sync.time, "time", lambda: 1765180800.123)
    argv = ["--backend", "testx", "--root", root, "--json", "--backends-dir", FIXTURES_BACKENDS]
    assert ks_sync.main(argv) == 0
    capsys.readouterr()
    assert ks_sync.main(argv) == 0, "la segunda publicación del mismo milisegundo chocó con la primera"
    lotes = _sobres_done(root)
    assert len(lotes) == 2, lotes
    for lote in lotes:
        assert _re.fullmatch(rf"sync-1765180800123-{os.getpid()}-[0-9a-f]{{8}}", lote), lote


def test_ops_del_sobre_reclamado_son_las_que_se_aplican_y_el_recibo_es_de_ese_lote(tmp_path, capsys, monkeypatch):
    """Lo que se aplica es el contenido del sobre reclamado, no las `ops` que el proceso tiene en memoria."""
    root = str(tmp_path)
    _taxonomy(root, _categorias())
    _entrada(root, "gotchas", "e1.md", "e1", "ENRUTADA")
    original = ks_sync._cargar_por_ruta
    lote_del_sobre = [{"accion": "upsert", "id": f"x{i}", "modo": "full"} for i in range(3)]

    def cargar(ruta, nombre):
        mod = original(ruta, nombre)
        if nombre == "ks_outbox":
            real = mod.reclamar

            def reclamar(*a, **k):
                item = real(*a, **k)
                if item is not None and isinstance(item.get("payload"), dict):
                    item["payload"]["ops"] = lote_del_sobre      # el sobre reclamado lleva este lote
                    with open(item["path"], "w", encoding="utf-8") as fh:
                        json.dump(item["payload"], fh)
                return item
            mod.reclamar = reclamar
        return mod
    monkeypatch.setattr(ks_sync, "_cargar_por_ruta", cargar)
    assert ks_sync.main(["--backend", "testx", "--root", root, "--json",
                         "--backends-dir", FIXTURES_BACKENDS]) == 0
    salida = json.loads(capsys.readouterr().out)
    assert salida["apply"]["aplicados"] == 3, "se aplicaron las ops en memoria, no las del sobre reclamado"
    (lote,) = _sobres_done(root)
    assert salida.get("lote") == lote
    with open(os.path.join(_dir_outbox(root), "done", lote + ".json.manifest.json"), encoding="utf-8") as fh:
        recibo = json.load(fh)
    assert recibo.get("lote") == lote and recibo.get("aplicados") == 3


_LANZADOR = _textwrap.dedent('''
    import os, runpy, sys, time
    fijo, salida, script = float(sys.argv[1]), sys.argv[2], sys.argv[3]
    while not os.path.exists(salida):
        time.sleep(0.002)
    time.time = lambda: fijo          # mismo milisegundo en los dos procesos
    sys.argv = [script] + sys.argv[4:]
    runpy.run_path(script, run_name="__main__")
''')


def test_clave_unica_dos_procesos_concurrentes_con_reloj_fijo(tmp_path):
    """Dos procesos publican a la vez, en el mismo milisegundo, al mismo backend: dos lotes, dos recibos."""
    root = str(tmp_path / "proyecto")
    os.makedirs(root)
    _taxonomy(root, _categorias())
    _entrada(root, "gotchas", "e1.md", "e1", "ENRUTADA")
    lanzador = tmp_path / "lanzador.py"
    lanzador.write_text(_LANZADOR, encoding="utf-8")
    salida = tmp_path / "salida"
    script = os.path.join(HERE, "knowledge-sync.py")
    entorno = dict(os.environ, PYTHONIOENCODING="utf-8")
    procs = [_subprocess.Popen([sys.executable, str(lanzador), "1765180800.123", str(salida), script,
                                "--backend", "testx", "--root", root, "--json",
                                "--backends-dir", FIXTURES_BACKENDS],
                               stdout=_subprocess.PIPE, stderr=_subprocess.PIPE, env=entorno)
             for _ in range(2)]
    _time.sleep(0.5)                  # ambos importados y esperando la salida
    salida.write_text("ya", encoding="utf-8")
    resultados = [p.communicate(timeout=60) for p in procs]
    for p, (out, err) in zip(procs, resultados):
        assert p.returncode == 0, err.decode("utf-8", "replace")
    lotes = _sobres_done(root)
    assert len(lotes) == 2, f"dos publicaciones concurrentes compartieron lote: {lotes}"
    informados = {json.loads(out.decode("utf-8"))["lote"] for out, _ in resultados}
    assert informados == set(lotes)
    for lote in lotes:
        with open(os.path.join(_dir_outbox(root), "done", lote + ".json.manifest.json"), encoding="utf-8") as fh:
            assert json.load(fh).get("lote") == lote


# ------------------------------------------------------------------ T-05 fix1 (auditoria-astra)

_ARGV_SYNC = ["--backend", "testx", "--json", "--backends-dir", FIXTURES_BACKENDS]


def _parchear_outbox(monkeypatch, parche):
    """Aplica `parche(mod)` al `outbox.py` que carga `knowledge-sync` en esta corrida."""
    original = ks_sync._cargar_por_ruta

    def cargar(ruta, nombre):
        mod = original(ruta, nombre)
        if nombre == "ks_outbox":
            parche(mod)
        return mod
    monkeypatch.setattr(ks_sync, "_cargar_por_ruta", cargar)


def _backend_test():
    return ks_sync._cargar_por_ruta(os.path.join(FIXTURES_BACKENDS, "backend_test.py"), "bt_fix1")


def _drenaje_concurrente(monkeypatch, entradas, veces=None, adaptador=None):
    """Simula otra corrida cuyo drenaje (con SU instantánea `entradas`) reclama el lote recién
    creado antes que su dueño. `veces=None`: en cada lote; si no, solo en los `veces` primeros."""
    cuenta = {"n": 0}

    def parche(ob):
        real = ob.crear

        def crear(d, clave, payload):
            r = real(d, clave, payload)
            if veces is None or cuenta["n"] < veces:
                cuenta["n"] += 1
                ks_sync._drenar_outbox_propia(ob, adaptador or _backend_test(), {}, d, "testx",
                                              current_entries=entradas)
            return r
        ob.crear = crear
    _parchear_outbox(monkeypatch, parche)
    return cuenta


def _proyecto(root, n):
    _taxonomy(root, _categorias())
    for i in range(n):
        _entrada(root, "gotchas", f"e{i}.md", f"e{i}", "ENRUTADA")


def _ops_de_lote(root, lote, carpeta="done"):
    with open(os.path.join(_dir_outbox(root), carpeta, lote + ".json"), encoding="utf-8") as fh:
        return json.load(fh)["ops"]


def test_ops_del_sobre_drenaje_ajeno_con_otra_instantanea_no_da_exito_falso(tmp_path, capsys, monkeypatch):
    """Fila 1 (sonda P1): el drenaje de otra corrida reclama el lote y replanifica con SU
    instantánea (solo e0). La corrida dueña comprueba en el recibo qué ops se aplicaron y publica
    lo que faltó en un lote nuevo: las dos entradas quedan publicadas."""
    root = str(tmp_path)
    _proyecto(root, 2)
    cuenta = _drenaje_concurrente(monkeypatch, [{"id": "e0", "modo": "completo"}], veces=1)
    assert ks_sync.main(_ARGV_SYNC + ["--root", root]) == 0
    assert cuenta["n"] == 1
    salida = json.loads(capsys.readouterr().out)
    lotes = _sobres_done(root)
    assert len(lotes) == 2, lotes
    assert [op["id"] for op in _ops_de_lote(root, salida["lote"])] == ["e1"]
    with open(os.path.join(_dir_outbox(root), "done", salida["lote"] + ".json.manifest.json"),
              encoding="utf-8") as fh:
        assert json.load(fh)["aplicados"] == 1


def test_ops_del_sobre_drenaje_ajeno_persistente_sale_con_error_claro(tmp_path, capsys, monkeypatch):
    """Fila 1: si la otra corrida se lleva cada lote sin aplicar las ops propias, la corrida sale
    con 1, sin recibo en la salida, y dice cuántas operaciones quedaron sin aplicar."""
    root = str(tmp_path)
    _proyecto(root, 2)
    _drenaje_concurrente(monkeypatch, [{"id": "e0", "modo": "completo"}])
    assert ks_sync.main(_ARGV_SYNC + ["--root", root]) == 1
    capturado = capsys.readouterr()
    assert capturado.out == ""
    assert "corrida concurrente" in capturado.err and "sin aplicar" in capturado.err


def test_ops_del_sobre_drenaje_ajeno_con_la_misma_instantanea_sale_con_su_recibo(tmp_path, capsys, monkeypatch):
    """Fila 5: otra corrida completó el lote con las mismas ops: sale 0 con el recibo de su lote."""
    root = str(tmp_path)
    _proyecto(root, 1)
    _drenaje_concurrente(monkeypatch, [{"id": "e0", "modo": "completo"}])
    assert ks_sync.main(_ARGV_SYNC + ["--root", root]) == 0
    capturado = capsys.readouterr()
    salida = json.loads(capturado.out)
    (lote,) = _sobres_done(root)
    assert salida["lote"] == lote and salida["apply"]["lote"] == lote
    assert salida["apply"]["aplicados"] == 1
    assert "corrida concurrente" in capturado.err


def test_clave_unica_reintenta_con_clave_nueva_y_propaga_tras_tres(tmp_path, capsys, monkeypatch):
    """Fila 5: `ClaveOcupada` prueba otra clave; a la tercera, la corrida sale con 1 sin pisar nada."""
    root = str(tmp_path)
    _proyecto(root, 1)
    vistas = []

    def ocupada_dos_veces(ob):
        real = ob.crear

        def crear(d, clave, payload):
            vistas.append(clave)
            if len(vistas) <= 2:
                raise ob.ClaveOcupada(clave)
            return real(d, clave, payload)
        ob.crear = crear
    _parchear_outbox(monkeypatch, ocupada_dos_veces)
    assert ks_sync.main(_ARGV_SYNC + ["--root", root]) == 0
    assert len(set(vistas)) == 3
    assert json.loads(capsys.readouterr().out)["lote"] == vistas[-1]

    vistas.clear()

    def siempre_ocupada(ob):
        def crear(d, clave, payload):
            vistas.append(clave)
            raise ob.ClaveOcupada(clave)
        ob.crear = crear
    _parchear_outbox(monkeypatch, siempre_ocupada)
    assert ks_sync.main(_ARGV_SYNC + ["--root", root]) == 1
    assert len(set(vistas)) == ks_sync._MAX_CLAVES_LOTE == 3
    assert "no se pudo crear el lote" in capsys.readouterr().err


@pytest.mark.parametrize("payload", [None, {"backend": "otro", "ops": []}, {"backend": "testx", "ops": "x"}])
def test_ops_del_sobre_ilegible_o_de_otro_backend_va_a_dead_letter(tmp_path, capsys, monkeypatch, payload):
    """Fila 5: un sobre reclamado ilegible o de otro backend va a dead-letter y la corrida sale 1."""
    root = str(tmp_path)
    _proyecto(root, 1)

    def parche(ob):
        real = ob.reclamar

        def reclamar(*a, **k):
            item = real(*a, **k)
            if item is not None and k.get("clave"):
                item["payload"] = payload
            return item
        ob.reclamar = reclamar
    _parchear_outbox(monkeypatch, parche)
    assert ks_sync.main(_ARGV_SYNC + ["--root", root]) == 1
    assert "dead-letter" in capsys.readouterr().err
    dl = os.path.join(_dir_outbox(root), "dead-letter")
    assert [f for f in os.listdir(dl) if f.endswith(".causa.json")]


def _bloquear(fd):
    if os.name == "nt":
        import msvcrt
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
    else:
        import fcntl
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)


def _desbloquear(fd):
    if os.name == "nt":
        import msvcrt
        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
    os.close(fd)


def test_espera_agotada_con_el_cerrojo_ocupado_lo_dice(tmp_path, capsys, monkeypatch):
    """Filas 2 y 5: otra corrida mantiene `.claim.lock`; tras la espera, el mensaje nombra el cerrojo."""
    root = str(tmp_path)
    _proyecto(root, 1)
    monkeypatch.setattr(ks_sync, "_ESPERA_RECLAMO_S", 0.3)
    d = _dir_outbox(root)
    os.makedirs(d, exist_ok=True)
    fd = os.open(os.path.join(d, ".claim.lock"), os.O_RDWR | os.O_CREAT, 0o600)
    try:
        _bloquear(fd)
        t0 = _time.monotonic()
        assert ks_sync.main(_ARGV_SYNC + ["--root", root]) == 1
        assert _time.monotonic() - t0 < 5
    finally:
        _desbloquear(fd)
    err = capsys.readouterr().err
    assert "cerrojo" in err and "ocupado" in err


def test_lote_reencolado_con_backoff_por_otra_corrida_lo_dice_sin_esperar(tmp_path, capsys, monkeypatch):
    """Fila 2 (sonda P2): el drenaje ajeno falla al aplicar y reencola el lote con backoff; la
    corrida no espera en vano y dice que está reencolado, con la hora del próximo intento."""
    root = str(tmp_path)
    _proyecto(root, 1)

    class Falla:
        def plan(self, e, c):
            return [{"x": 1}]

        def apply(self, o, c):
            raise RuntimeError("bridge caido")
    _drenaje_concurrente(monkeypatch, [], adaptador=Falla())
    t0 = _time.monotonic()
    assert ks_sync.main(_ARGV_SYNC + ["--root", root]) == 1
    assert _time.monotonic() - t0 < ks_sync._ESPERA_RECLAMO_S / 2
    err = capsys.readouterr().err
    assert "backoff" in err and "cerrojo" not in err


def test_cerrojo_no_usable_lo_dice(tmp_path, capsys, monkeypatch):
    """Fila 2: `.claim.lock` no es un fichero regular; el mensaje lo nombra y no espera en vano."""
    root = str(tmp_path)
    _proyecto(root, 1)
    d = _dir_outbox(root)
    os.makedirs(os.path.join(d, ".claim.lock"))
    t0 = _time.monotonic()
    assert ks_sync.main(_ARGV_SYNC + ["--root", root]) == 1
    assert _time.monotonic() - t0 < ks_sync._ESPERA_RECLAMO_S / 2
    err = capsys.readouterr().err
    assert ".claim.lock" in err and "no es usable" in err
