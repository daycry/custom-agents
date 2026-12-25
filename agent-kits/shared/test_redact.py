#!/usr/bin/env python3
"""Tests de redact.py (session-end-durable-capture T-02, CA-11). Ejecutar:
python3 -m pytest -q agent-kits/shared/test_redact.py

Extraído de `journal.py:redactar` (única fuente): mismos casos de redacción que ya cubría
`test_journal.py` — claves de API con prefijo conocido, JWT, bloques PEM, `Bearer`, `clave|token|
password… = valor`, sin falsos positivos evidentes."""
import importlib.util
import os
from pathlib import Path
import subprocess
import time
import sys
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "redact.py")

spec = importlib.util.spec_from_file_location("redact", SCRIPT)
redact = importlib.util.module_from_spec(spec)
spec.loader.exec_module(redact)


def test_redacta_api_key_con_prefijo_conocido():
    assert redact.redactar("api_key=AKIAIOSFODNN7EXAMPLE1") == f"api_key={redact.REDACTADO}"


def test_redacta_bearer():
    assert redact.redactar("Bearer AbCdEfGhIjKlMnOpQrStUvWxYz0123456789") == f"Bearer {redact.REDACTADO}"


def test_redacta_jwt():
    jwt = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dQw4w9WgXcQ_abcdefghij"
    assert redact.REDACTADO in redact.redactar(f"token: {jwt}")


# (prefijo, longitud mínima): construidos en ejecución para no dejar un literal con forma de secreto.
PREFIJOS_CON_MINIMO = [pytest.param("mp" + "o_", 43, id="token-de-kairos"), pytest.param("kin" + "v_", 43, id="invitacion"), pytest.param("GOC" + "SPX-", 20, id="google")]


@pytest.mark.parametrize("prefijo,minimo", PREFIJOS_CON_MINIMO)
@pytest.mark.parametrize("antes,despues", [
    ("antes ", " despues"), ("https://kairos.example.com/app/invite#", "\nsiguiente"), ("(", ")."), ('{"url":"', '"}'),
    ("next=https%3A%2F%2Fkairos.example.com%2Finvite%23", ""), (r"linea\n", r"\nfin"), ("\x1b[31m", "\x1b[0m"),
])
def test_redacta_tokens_e_invitaciones_de_kairos_y_secretos_de_cliente_de_google(prefijo, minimo, antes, despues):
    # el cuerpo puede contener otro prefijo conocido: se tapa entero, no solo desde ese prefijo
    for cuerpo in ("F" * minimo, "-_" + "a" * minimo, "FF-sk-" + "F" * minimo):
        assert redact.redactar(antes + prefijo + cuerpo + despues) == antes + redact.REDACTADO + despues


@pytest.mark.parametrize("prefijo,minimo", PREFIJOS_CON_MINIMO)
def test_conserva_lo_que_no_llega_al_minimo_o_va_pegado_a_otra_palabra(prefijo, minimo):
    for limpio in (prefijo + "F" * (minimo - 1), "prefix_" + prefijo + "F" * minimo, "x" + prefijo + "F" * minimo,
                   f"usa {prefijo} como prefijo"):
        assert redact.redactar(limpio) == limpio


def test_redacta_bloque_pem():
    pem = "-----BEGIN PRIVATE KEY-----\nMIIBVQ==\n-----END PRIVATE KEY-----"
    assert redact.redactar(pem) == redact.REDACTADO


def test_sin_falsos_positivos():
    for limpio in ("tokens por hora (479326)", "password reset flow", "hola mundo"):
        assert redact.redactar(limpio) == limpio


def test_solo_stdlib():
    src = open(SCRIPT, encoding="utf-8").read()
    for prohibido in ("import requests", "import urllib.request"):
        assert prohibido not in src


RAZON_CPU_MAX = 25   # CPU del caso / CPU de la referencia lineal; el caso más caro da 5-8 con la máquina libre (réplica Linux)


# serie: mide CPU del hijo relativa a una referencia lineal (antes < 1,5 s absolutos); bajo `-n auto` curl_args y mysql_args tardaron 1,72 s y 1,60 s (T-23 fix1)
@pytest.mark.serie
@pytest.mark.parametrize('case', ['pem', 'assignment', 'quoted_json', 'show', 'prefixed_assignment',
                                  'curl_args', 'mysql_args'])
def test_bounded_memory_inputs_redact_without_superlinear_delay(tmp_path, case):
    """A pathological owned input cannot occupy the serial memory endpoint."""
    pem = '-----BEGIN PRIVATE KEY-----\nx' * 9000
    payload = {'pem': pem, 'assignment': 'token=' * 43000,
               'quoted_json': '"token":"' + '\\a' * 125000,
               # T-42 fix1 (C-1): prefixed keys and per-command credentials stay linear
               'prefixed_assignment': 'DB_TOKEN=' * 40000, 'curl_args': 'curl ' + '-u ' * 120000,
               'mysql_args': 'mysql' + ' -p' * 120000}.get(case, pem)
    own = tmp_path / 'owned'
    own.mkdir()
    fixture = own / 'input.txt'
    fixture.write_text(payload, encoding='utf8', newline='')
    root = own / 'project'
    entry = root / 'docs/knowledge/adr/ADR-001.md'
    if case == 'show':
        entry.parent.mkdir(parents=True)
        entry.write_text('---\nid: ADR-001\nestado: aceptada\ntitulo: Owned\narea: Cache\n---\n' + payload,
                         encoding='utf8', newline='')
        assert entry.stat().st_size <= 256 * 1024
    for variable in ('HOME','USERPROFILE','PROGRAMDATA','APPDATA','LOCALAPPDATA','TEMP','TMP',
                     'CODEX_HOME','CLAUDE_CONFIG_DIR','XDG_CONFIG_HOME'):
        (own / variable.lower()).mkdir()
    env = {'PATH': os.environ.get('PATH',''), 'SystemRoot': os.environ.get('SystemRoot','C:/Windows'),
           'PYTHONDONTWRITEBYTECODE':'1','PYTEST_DISABLE_PLUGIN_AUTOLOAD':'1','PYTHONIOENCODING':'utf8',
           **{name:str(own / name.lower()) for name in ('HOME','USERPROFILE','PROGRAMDATA','APPDATA',
                'LOCALAPPDATA','TEMP','TMP','CODEX_HOME','CLAUDE_CONFIG_DIR','XDG_CONFIG_HOME')}}
    program = '''import importlib.util,pathlib,sys,time
script,fixture,case,root=sys.argv[1:]
spec=importlib.util.spec_from_file_location('owned_redactor',script)
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
def ref():
    t=time.process_time();a=0
    for i in range(1500000): a+=i&7
    return time.process_time()-t
r0=ref()
started=time.process_time()   # CPU, no pared: la carga ajena no cambia el veredicto (T-23 fix4)
if case=='show':
    result=module.query(root,operation='show',id='ADR-001')
    assert result['selected']['id']=='ADR-001' and len(result['selected']['texto'])<=12000
    assert result['selected']['texto'].rstrip().endswith('[secreto redactado]')
else:
    text=pathlib.Path(fixture).read_text(encoding='utf8')
    # una clave privada sin cierre se oculta hasta el final; lo demás no lleva secretos
    assert module.redactar(text)==(module.REDACTADO if case=='pem' else text)
d=time.process_time()-started
print(round(d,4),round(min(r0,ref()),4))   # CPU del caso y de una referencia lineal medida en el MISMO hijo
'''
    script = str(Path(HERE) / ('knowledge-view.py' if case == 'show' else 'redact.py'))
    try:
        result = subprocess.run([sys.executable,'-X','utf8','-B','-c',program,script,str(fixture),case,str(root)],
                                cwd=own,env=env,capture_output=True,encoding='utf8',errors='replace',timeout=20)
    except subprocess.TimeoutExpired:
        pytest.fail('owned bounded input exceeded 20s redaction deadline (colgado): ' + case)
    assert result.returncode == 0, result.stdout + result.stderr
    # El veredicto es RELATIVO: CPU del caso / CPU de una referencia lineal medida en el mismo hijo (la carga de la
    # máquina escala a las dos; con un tope absoluto de 1,5 s el caso `curl_args` dio 1,60 s y 3 s en réplicas
    # cargadas, T-23 fix4/fix5b). El plazo de pared (20 s) solo evita un cuelgue.
    cpu, referencia = (float(x) for x in result.stdout.split())
    assert cpu < RAZON_CPU_MAX * max(referencia, 0.01), (case, cpu, referencia, round(cpu / max(referencia, 0.01), 1))


@pytest.mark.parametrize('text', [
    'before -----BEGIN PRIVATE KEY-----\ndata\n-----END PRIVATE KEY----- after',
    '-----BEGIN RSA PRIVATE KEY-----x-----END OPENSSH PRIVATE KEY-----',
    '-----BEGIN  PRIVATE KEY-----x-----END EC PRIVATE KEY-----',
    '-----BEGIN PRIVATE KEY-----x-----END PRIVATE KEY----- -----BEGIN DSA PRIVATE KEY-----y-----END DSA PRIVATE KEY-----',
    '-----BEGIN private key-----unchanged-----END private key-----',
    '-----BEGIN RSA2 PRIVATE KEY-----unchanged-----END RSA2 PRIVATE KEY-----',
    '-----BEGIN PRIVATE KEY-----unfinished -----BEGIN EC PRIVATE KEY-----x-----END EC PRIVATE KEY-----',
])
def test_linear_pem_preserves_previous_marker_semantics(text):
    import re
    previous = re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----', re.S)
    assert redact.redactar(text) == previous.sub(redact.REDACTADO, text)


def test_a_key_opened_inside_another_is_hidden_until_its_own_end():
    text = '-----BEGIN PRIVATE KEY-----a-----BEGIN EC PRIVATE KEY-----b-----END PRIVATE KEY-----c-----END EC PRIVATE KEY----- d'
    assert redact.redactar(text) == redact.REDACTADO + ' d'       # before, only END PRIVATE KEY counted and `c` was left in sight


def test_linear_assignment_preserves_previous_precision_and_greedy_values():
    import random
    import re
    previous = re.compile(r'(?i)(?P<pre>\b(?:' + redact._CLAVES_SENSIBLES + r')\b\s*[:=]\s*["\']?)'
                          r'(?P<sec>(?=[^\s"\']*[A-Za-z])(?=[^\s"\']*[0-9!@#$%^&*])[^\s"\']{8,})')
    rng = random.Random(20261009)
    keys = ['token','secret','api_key','password','pwd','contraseña','Password','token_hint']
    values = ['abcdef1234','abcdefghi','token=token=','token=123','İıſK1111','áéíóú1234','abcdefgh١٢٣٤',
              '1234567890','a!bcdefgh','a=bcdefgh','abc','\\abc123456','abcDEF$%&*','""abc12345']
    for _ in range(500):
        text = ''.join(rng.choice(keys) + rng.choice(['=',' = ',':\n','="',"='"]) +
                       rng.choice(values) + rng.choice([' ','\n',';','/']) for _ in range(8))
        expected = previous.sub(lambda match: match['pre'] + redact.REDACTADO, text)
        # La regla sola, sin nombres anidados. `redactar` tapa además el valor del campo que sigue dentro de otro valor.
        assert redact._redactar_tramos(text, redact._tramos_asignaciones(text), redact.REDACTADO) == expected, repr(text)


@pytest.mark.parametrize('cabecera', ['PRIVATE KEY', 'RSA PRIVATE KEY', 'OPENSSH PRIVATE KEY', 'PGP PRIVATE KEY BLOCK'])
@pytest.mark.parametrize('delante', ['', 'antes ', '-----END PRIVATE KEY----- ', 'antes mp' + 'o_' + 'F' * 43, 'antes sk' + '-' + 'F' * 32])
def test_una_clave_privada_sin_cierre_se_oculta_hasta_el_final_aunque_lleve_un_token_delante(cabecera, delante):
    # 5.0.2 la dejaba a la vista y un token pegado delante se llevaba su línea BEGIN (Kairos 0.7.0 la busca antes)
    visible = delante.partition('mp' + 'o_')[0].partition('sk-')[0]
    for salto in ('\n', r'\n', ' '):
        salida = redact.redactar(f'{delante}-----BEGIN {cabecera}-----{salto}cuerpo-sintetico{salto}mas-cuerpo')
        assert salida == visible + redact.REDACTADO
        assert redact.redactar(salida) == salida


def test_un_bloque_pgp_completo_se_oculta_y_lo_que_sigue_se_conserva():
    bloque = '-----BEGIN PGP PRIVATE KEY BLOCK-----\ncuerpo-sintetico\n-----END PGP PRIVATE KEY BLOCK-----'
    assert redact.redactar(f'antes {bloque} despues') == f'antes {redact.REDACTADO} despues'


def test_journal_usa_redact_del_mismo_kit():
    """plugin-audit-2 T-26: con `redact.py` al lado, journal usa SUS símbolos (no una réplica)."""
    spec = importlib.util.spec_from_file_location('journal_t26_mismo_kit', os.path.join(HERE, 'journal.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module._redact_mod is not None
    assert module.redactar.__module__ == module._redact_mod.__name__
    text = '-----BEGIN RSA PRIVATE KEY-----x-----END EC PRIVATE KEY----- token=abc1234567'
    assert module.redactar(text) == redact.redactar(text)


def test_139_redacta_el_par_json_de_una_clave_sensible():
    """#139 (training-data-services fix2, CWE-312): la forma JSON `"password": "…"` no casaba con
    `password=`/`password:` (la comilla de cierre de la clave va antes de los dos puntos)."""
    import json
    for clave in ("password", "api_key", "token", "secret", "Password", "API-KEY", "contraseña", "pwd"):
        texto = json.dumps({clave: "hunter2", "otro": "valor"}, ensure_ascii=False)
        salida = redact.redactar(texto)
        assert "hunter2" not in salida, clave
        assert json.loads(salida) == {clave: redact.REDACTADO, "otro": "valor"}, clave
    assert redact.redactar('{"token" :  "a\\"b c"}') == '{"token" :  "' + redact.REDACTADO + '"}'
    assert redact.redactar("{'password': 'hunter2'}") == "{'password': '" + redact.REDACTADO + "'}"


def test_139_par_json_de_una_clave_no_sensible_no_se_toca():
    for limpio in ('{"tokens": "479326"}', '{"passwordless": "si"}', '{"nota": "password"}',
                   '{"password_hint": "el perro"}', '{"password": ""}', '{"token": 5}'):
        assert redact.redactar(limpio) == limpio, limpio


def test_139_es_clave_sensible():
    for k in ("password", "PASSWD", "api_key", "api-key", "apikey", "secret_key", "access_key", "token", "clave"):
        assert redact.es_clave_sensible(k), k
    for k in ("tokens", "my_password", "passwordless", "clave_foranea", "", "nota"):
        assert not redact.es_clave_sensible(k), k


# ------------------------------------------------------------------ training-data-services T-10 fix2 #178
# `journal.py` es fichero de la iniciativa `training-data-services` (copia declarada de `redactar`,
# `copias.json` `redact_redactar`, #139) y el gate de cobertura de la iniciativa —sin `[run] patch =
# subprocess`— lo mide: su CLI solo lo ejercitaban subprocesos (`test_journal.py`). Estos tests lo llaman
# EN PROCESO; los helpers vienen de `test_journal.py`, cargado por ruta (sus tests no se recogen aqui).
import json  # noqa: E402

_TJ_SPEC = importlib.util.spec_from_file_location("test_journal_helpers_178", os.path.join(HERE, "test_journal.py"))
_tj = importlib.util.module_from_spec(_TJ_SPEC)
_TJ_SPEC.loader.exec_module(_tj)
journal = _tj.journal
proyecto, _payload, session_end_payload, _entrada = _tj.proyecto, _tj._payload, _tj.session_end_payload, _tj._entrada


def _main(monkeypatch, capsys, *args, stdin=None):
    import io
    if stdin is not None:
        monkeypatch.setattr(sys, "stdin", io.StringIO(stdin))
    rc = journal.main([str(a) for a in args])
    salida = capsys.readouterr()
    return rc, salida.out, salida.err


def test_cli_en_proceso_capture_replay_status_recover_purge(tmp_path, monkeypatch, capsys):
    proj, _ = proyecto(tmp_path, con_git=False)
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
    assert _main(monkeypatch, capsys, "capture", "--root", proj,
                 stdin=json.dumps(_payload(prompt="decidimos usar FTS5"))) == (0, "", "")
    assert _main(monkeypatch, capsys, "capture", "--root", proj, stdin="{roto") == (0, "", "")
    assert _main(monkeypatch, capsys, "capture-end", "--root", proj,
                 stdin=json.dumps(session_end_payload(proj))) == (0, "", "")
    assert _main(monkeypatch, capsys, "capture-end", stdin="[1]") == (0, "", "")
    rc, out, _ = _main(monkeypatch, capsys, "replay", "--root", proj, "--ia", "no")
    assert rc == 0 and json.loads(out)["materializados"] == 1
    real = journal.replay

    def roto(*a, **k):
        raise RuntimeError("boom")
    monkeypatch.setattr(journal, "replay", roto)
    rc, out, _ = _main(monkeypatch, capsys, "replay", "--root", proj)
    assert rc == 0 and json.loads(out)["errores"][0]["causa"] == "boom"
    monkeypatch.setattr(journal, "replay", real)
    rc, out, _ = _main(monkeypatch, capsys, "status", "--root", proj)
    assert rc == 0 and out.strip()
    rc, out, _ = _main(monkeypatch, capsys, "status", "--root", proj, "--json")
    assert rc == 0 and isinstance(json.loads(out), dict)
    rc, out, _ = _main(monkeypatch, capsys, "recover", "--root", proj)
    assert rc == 0 and isinstance(json.loads(out), dict)
    assert _main(monkeypatch, capsys, "purge", "--root", proj)[0] == 2
    rc, out, _ = _main(monkeypatch, capsys, "purge", "--root", proj, "--confirm")
    assert rc == 0 and "purgado" in json.loads(out)
    monkeypatch.setattr(journal, "_outbox_mod", lambda: None)
    rc, _out, err = _main(monkeypatch, capsys, "purge", "--root", proj, "--confirm")
    assert rc == 0 and "degradado" in err


def test_cli_en_proceso_draft_write_latest_index_candidatas(tmp_path, monkeypatch, capsys):
    proj, _ = proyecto(tmp_path, con_git=False)
    rc, out, _ = _main(monkeypatch, capsys, "draft", "--root", proj, "--session-id", "s1", "--reason", "other")
    assert rc == 0 and json.loads(out)["session_id"] == "s1"
    borrador = tmp_path / "draft.json"
    borrador.write_text(out, encoding="utf-8")
    rc, out, _ = _main(monkeypatch, capsys, "write", "--root", proj, "--session-id", "s1", "--draft", borrador,
                       "--reason", "clear", "--ia", "off")
    assert rc == 0 and "journal" in out
    rc, out, _ = _main(monkeypatch, capsys, "write", "--root", proj, "--session-id", "s2", "--draft", "-", "--ia", "off",
                       stdin=json.dumps(dict(json.loads(borrador.read_text(encoding="utf-8")), resumen="desde stdin")))
    assert rc == 0 and "journal" in out
    assert _main(monkeypatch, capsys, "write", "--root", proj, "--session-id", "s3", "--draft",
                 tmp_path / "no-existe.json")[0] == 2
    rc, out, _ = _main(monkeypatch, capsys, "write", "--root", proj, "--session-id", "s4", "--ia", "off")
    assert rc == 0 and "journal" in out
    vacio = tmp_path / "sin-plugin"
    vacio.mkdir()
    assert _main(monkeypatch, capsys, "write", "--root", vacio, "--session-id", "s5", "--ia", "off") == (0, "", "")
    rc, out, _ = _main(monkeypatch, capsys, "latest", "--root", proj, "--n", "1")
    assert rc == 0 and out.strip()
    rc, out, _ = _main(monkeypatch, capsys, "index", "--root", proj)
    assert rc == 0 and "README" in out
    assert _main(monkeypatch, capsys, "candidatas", "--root", proj) == (0, "", "")
    _entrada(proj, "c1", "2026-09-01", pendientes=["Revisar la CI en Windows"])
    _entrada(proj, "c2", "2026-09-02", pendientes=["Revisar la CI en Windows"])
    rc, out, _ = _main(monkeypatch, capsys, "candidatas", "--root", proj)
    assert rc == 0 and "Revisar la CI en Windows" in out
    rc, out, _ = _main(monkeypatch, capsys, "candidatas", "--root", proj, "--json")
    assert rc == 0 and json.loads(out)[0]["estado"] == "propuesta"

    def roto(a):
        raise RuntimeError("inesperado")
    monkeypatch.setattr(journal, "cmd_latest", roto)
    rc, _out, err = _main(monkeypatch, capsys, "latest", "--root", proj)
    assert rc == 0 and "inesperado" in err


def test_status_con_cola_degradada_y_sin_outbox(tmp_path, monkeypatch):
    """#178: `status` nombra el remedio de cada degradacion y no lanza aunque `en_backoff`/`recover`
    fallen; sin `outbox.py`, contadores en 0 con el aviso."""
    proj, _ = proyecto(tmp_path, con_git=False)

    class _Ob:
        @staticmethod
        def estado(dir_):
            return {"outbox": 0, "processing": 1, "done": 0, "dead-letter": 1, "durabilidad": "degradada",
                    "permisos": "degradados", "reclamacion": "degradada", "en_backoff": 2}

        @staticmethod
        def en_backoff(dir_):
            raise RuntimeError("roto")

    def recover_roto(*a, **k):
        raise RuntimeError("roto")
    monkeypatch.setattr(journal, "_outbox_mod", lambda: _Ob())
    monkeypatch.setattr(journal, "recover", recover_roto)
    st = journal.status(str(proj))
    texto = " ".join(st["avisos"])
    for trozo in ("durabilidad", "permisos", "reclamacion", "backoff", "dead-letter", "processing"):
        assert trozo in texto, (trozo, texto)
    assert st["huerfanas"] == 0 and st["proxima_backoff"] is None
    monkeypatch.setattr(journal, "_outbox_mod", lambda: None)
    st = journal.status(str(proj))
    assert st["outbox"] == 0 and "degradado" in st["avisos"][0]


def test_ultimo_dead_letter_ramas(tmp_path):
    d = tmp_path / "cola"
    assert journal._ultimo_dead_letter(str(d)) is None
    (d / "dead-letter").mkdir(parents=True)
    assert journal._ultimo_dead_letter(str(d)) is None
    (d / "dead-letter" / "a.causa.json").write_text("{roto", encoding="utf-8")
    assert journal._ultimo_dead_letter(str(d)) is None
    (d / "dead-letter" / "a.causa.json").write_text("[1]", encoding="utf-8")
    assert journal._ultimo_dead_letter(str(d)) is None
    (d / "dead-letter" / "a.causa.json").write_text(json.dumps({"causa": "x", "intentos": 3}), encoding="utf-8")
    assert journal._ultimo_dead_letter(str(d)) == {"clave": "a", "causa": "x", "intentos": 3, "en": None}


def test_transcript_seguro_ramas(tmp_path, monkeypatch):
    permitido = tmp_path / "transcripts"
    permitido.mkdir()
    monkeypatch.setattr(journal._prompt_mod, "_transcripts_permitidos_root", lambda: str(permitido))
    bueno = permitido / "s1.jsonl"
    bueno.write_text("{}\n", encoding="utf-8")
    assert journal._transcript_seguro(str(bueno), "s1") == str(bueno)
    assert journal._transcript_seguro("rel/s1.jsonl", "s1") is None
    assert journal._transcript_seguro(str(bueno), "otro") is None
    fuera = tmp_path / "fuera" / "s1.jsonl"
    fuera.parent.mkdir()
    fuera.write_text("{}\n", encoding="utf-8")
    assert journal._transcript_seguro(str(fuera), "s1") is None
    monkeypatch.setattr(journal.os.path, "islink", lambda p: True)
    assert journal._transcript_seguro(str(bueno), "s1") is None
    monkeypatch.undo()
    monkeypatch.setattr(journal._prompt_mod, "_transcripts_permitidos_root", lambda: str(permitido))

    def islink_roto(p):
        raise OSError("no")
    monkeypatch.setattr(journal.os.path, "islink", islink_roto)
    assert journal._transcript_seguro(str(bueno), "s1") is None
    monkeypatch.undo()
    monkeypatch.setattr(journal._prompt_mod, "_transcripts_permitidos_root", lambda: str(permitido))

    def commonpath_roto(ps):
        raise ValueError("otra unidad")
    monkeypatch.setattr(journal.os.path, "commonpath", commonpath_roto)
    assert journal._transcript_seguro(str(bueno), "s1") is None


def test_redactar_y_cerrojos(tmp_path, monkeypatch):
    assert "abc123XYZ789" not in journal.redactar("usa token=abc123XYZ789 ya")
    f = tmp_path / "cerrojo"
    f.write_bytes(b"x")
    fd = os.open(str(f), os.O_RDWR)
    try:
        assert journal._bloquear(fd) is True
        journal._desbloquear(fd)
    finally:
        os.close(fd)
    monkeypatch.setattr(journal.time, "sleep", lambda s: None)
    assert journal._bloquear(10 ** 6) is False                 # fd que no existe: degrada, no bloquea
    journal._desbloquear(10 ** 6)


def test_dir_de_la_cola_y_enrich_ramas(tmp_path, monkeypatch, capsys):
    """#178: `sesion.journal.dir` absoluto o fuera del proyecto cae al default con aviso; `--enrich`
    ilegible o que no es un objeto se ignora con aviso."""
    proj, _ = proyecto(tmp_path, con_git=False)
    dev = proj / ".claude" / "dev.json"
    for d in (str(tmp_path / "abs"), "C:x", "../fuera"):
        dev.write_text(json.dumps({"sesion": {"journal": {"dir": d}}}), encoding="utf-8")
        assert journal._journal_queue_dir(str(proj)).endswith(journal._DIR_DEFAULT), d
    capsys.readouterr()
    dev.write_text(json.dumps({"sesion": {"journal": {"dir": "cola-propia"}}}), encoding="utf-8")
    assert journal._journal_queue_dir(str(proj)) == os.path.join(str(proj), "cola-propia")
    avisos = []
    assert journal.cargar_enrich(None, avisos) == {}
    assert journal.cargar_enrich(str(tmp_path / "no-existe.json"), avisos) == {} and "ilegible" in avisos[0]
    lista = tmp_path / "lista.json"
    lista.write_text("[1]", encoding="utf-8")
    assert journal.cargar_enrich(str(lista), avisos) == {}


# ---- anonimizar (panel-redesign T-04, CA-41) ---------------------------------------------------
# Datos FALSOS: ninguna ruta, usuario ni correo de esta máquina.
_RAIZ_WIN = r"C:\Users\anaperez2024\Proyectos\demo"
_HOME_WIN = r"C:\Users\anaperez2024"


def test_anonimizar_raiz_y_home_windows_con_ambos_separadores_y_mayusculas():
    texto = (r"edita C:\Users\anaperez2024\Proyectos\demo\docs\a.md y "
             "c:/users/ANAPEREZ2024/proyectos/DEMO/skills/x.py; caché en C:/Users/AnaPerez2024/AppData/Local/t")
    assert redact.anonimizar(texto, _RAIZ_WIN, _HOME_WIN, "anaperez2024") == (
        r"edita .\docs\a.md y ./skills/x.py; caché en ~/AppData/Local/t")


def test_anonimizar_formas_alternativas_de_la_misma_ruta_windows():
    # Git Bash (/c/Users/…), URL file:/// y el nombre corto 8.3 del perfil (ANAPER~1).
    texto = r"/c/Users/anaperez2024/x · file:///C:/Users/anaperez2024/Proyectos/demo/i.html · C:\Users\ANAPER~1\AppData\Local\Temp\y"
    assert redact.anonimizar(texto, _RAIZ_WIN, _HOME_WIN, "anaperez2024") == (
        r"~/x · file:///./i.html · ~\AppData\Local\Temp\y")


def test_anonimizar_posix_distingue_mayusculas_y_respeta_limites_de_componente():
    texto = "/home/ana/proj/src/a.py · /home/ana/.ssh/config · /home/anabel/z · /HOME/ANA/w · /home/ana."
    assert redact.anonimizar(texto, "/home/ana/proj", "/home/ana", "ana") == (
        "./src/a.py · ~/.ssh/config · /home/anabel/z · /HOME/<usuario>/w · ~.")


@pytest.mark.parametrize("home,texto,limpio", [
    (r"C:\Users\cuentainventada", "~/.claude/projects/C--Users-cuentainventada-Proyectos-demo/x.jsonl", "~/.claude/projects/~-Proyectos-demo/x.jsonl"),
    (r"C:\Users\cuenta.inventada", "projects/c--users-cuenta-inventada", "projects/~"),
    ("/home/cuentainventada", "projects/-home-cuentainventada-demo/x y -home-cuentainventadas", "projects/~-demo/x y -home-cuentainventadas"),
    (r"C:\Users\cuentainventada", "/mnt/c/Users/cuentainventada/demo y /mnt/d/Users/cuentainventada", "~/demo y /mnt/d/Users/cuentainventada"),
    ("/root", "find -root /root/x", "find -root ~/x"),
])
def test_anonimizar_otras_formas_de_la_carpeta_personal(home, texto, limpio):
    # La carpeta de proyectos de Claude Code (cada signo es un guion) y la unidad de Windows vista desde WSL.
    assert redact.anonimizar(texto, None, home, None) == limpio


def test_anonimizar_una_racha_de_barras_delante_de_la_carpeta_personal():
    for texto, limpio in (("////home/ana/x", "~/x"), ("file:///home/ana/x", "file:~/x"), ("a//home/ana", "a/~"), ("a/home/ana", "a/home/ana")):
        assert redact.anonimizar(texto, None, "/home/ana", None) == limpio


@pytest.mark.parametrize("home", ["/home/ana", r"C:\Users\ana"])
@pytest.mark.parametrize("pieza", ["/", "\\", "/home/", "/home", "-home-", "/mnt/c/", "git@a:", "a@b."])
def test_anonimizar_cuesta_en_proporcion_al_texto(home, pieza):
    """Con ocho veces más texto, unas ocho veces más CPU; con el patrón cuadrático eran sesenta y cuatro."""
    import time

    def coste(largo):
        texto, veces, inicio = pieza * (largo // len(pieza)), 0, time.process_time()
        while time.process_time() - inicio < .12:
            redact.anonimizar(texto, None, home, "ana")
            veces += 1
        return (time.process_time() - inicio) / veces
    assert min(coste(24000) / coste(3000) for _ in range(3)) < 24


def test_anonimizar_la_direccion_de_un_repositorio_no_es_un_correo():
    texto = "git clone git@servidor.example.com:org/repo.git; avisa a git@servidor.example.com y a digit@servidor.example.com:x"
    assert redact.anonimizar(texto, None, None, None) == "git clone git@servidor.example.com:org/repo.git; avisa a <correo> y a <correo>:x"


def test_anonimizar_correo_antes_que_usuario():
    texto = "Autor: Ana <ana.perez@example.org>, revisó ana.perez y anaperez2024@corp.example.com"
    assert redact.anonimizar(texto, None, None, "ana.perez") == (
        "Autor: Ana <<correo>>, revisó <usuario> y <correo>")


def test_anonimizar_usuario_como_palabra_sin_distinguir_mayusculas():
    texto = "lo lanzó anaperez2024 y luego ANAPEREZ2024; no toca anaperez20245 ni x_anaperez2024"
    assert redact.anonimizar(texto, None, None, "anaperez2024") == (
        "lo lanzó <usuario> y luego <usuario>; no toca anaperez20245 ni x_anaperez2024")


def test_anonimizar_sin_falsos_positivos_en_rutas_relativas_y_paquetes():
    for limpio in ("docs/roadmap/2026-01-15-demo/tasks.md", r"skills\plugin-panel\assets\x.js",
                   "home/ana/proj/a.py", "docs/home/ana/b.md", "@playwright/test", "chart.js@4.5.1",
                   '"root_id": "project"', "npm i left-pad@1.3.0", "--root roadmap"):
        assert redact.anonimizar(limpio, "/home/ana/proj", "/home/ana", "root") == limpio, limpio


def test_anonimizar_parametros_ausentes_o_inservibles_no_tocan_nada():
    texto = "texto sin datos C:/otra/ruta"
    assert redact.anonimizar(texto, None, None, None) == texto
    assert redact.anonimizar(texto, "", "", "") == texto
    # Un usuario de < 3 caracteres destrozaría el texto («a», «yo»): se ignora (documentado).
    assert redact.anonimizar("a la ruta yo", None, None, "a") == "a la ruta yo"
    assert redact.anonimizar("a la ruta yo", None, None, "yo") == "a la ruta yo"
    # Raíz «/» o una unidad sola no son una raíz anonimizable: borrarían toda ruta absoluta.
    assert redact.anonimizar(r"/etc/hosts y C:\Windows", "/", "C:\\", None) == r"/etc/hosts y C:\Windows"


def test_anonimizar_es_pura_y_determinista(monkeypatch):
    monkeypatch.setenv("HOME", _HOME_WIN)
    monkeypatch.setenv("USERPROFILE", _HOME_WIN)
    monkeypatch.setenv("USERNAME", "anaperez2024")
    monkeypatch.setenv("USER", "anaperez2024")
    texto = r"C:\Users\anaperez2024\x y anaperez2024"
    # Sin argumentos no lee el entorno: la entrada sale tal cual.
    assert redact.anonimizar(texto, None, None, None) == texto
    primera = redact.anonimizar(texto, _RAIZ_WIN, _HOME_WIN, "anaperez2024")
    assert primera == redact.anonimizar(texto, _RAIZ_WIN, _HOME_WIN, "anaperez2024") == r"~\x y <usuario>"
    # Acepta pathlib y una lista de alias equivalentes (p. ej. la raíz real y la resuelta por un enlace).
    assert redact.anonimizar("/srv/real/p/a /home/ana/p/b", ["/home/ana/p", Path("/srv/real/p")], None, None) == "./a ./b"


def test_anonimizar_despues_de_redactar_y_redactar_intacto():
    # plugin-audit-2 T-26: redact.py ya no lleva centinelas (no hay copia en journal.py que comparar).
    fuente = Path(HERE, "redact.py").read_text(encoding="utf8")
    assert "--8<--" not in fuente
    assert fuente.index("def anonimizar") > fuente.index("def redactar")
    # Orden fijo del saneado, documentado en el módulo (lo siguen panel_data.py y el almacén de actividad).
    assert "redactar → anonimizar → quitar controles → recortar" in redact.__doc__


@pytest.mark.parametrize("usuario", ["usuario", "correo", "jdoeuser"])
def test_anonimizar_es_idempotente_con_usuarios_que_coinciden_con_sus_marcas(usuario):
    # Un texto se anonimiza dos veces (en origen y en la pasada final del panel): la marca `<usuario>`
    # no puede volver a sustituirse (`<<usuario>>`), ni `<correo>` quedar partida por el usuario `correo`.
    texto = f"cuenta {usuario}, correo jdoe@example.org, ruta /home/{usuario}/p"
    una = redact.anonimizar(texto, None, "/home/" + usuario, usuario)
    assert redact.anonimizar(una, None, "/home/" + usuario, usuario) == una
    assert "<<" not in una and ">>" not in una and "<correo>" in una


@pytest.mark.parametrize("texto", [
    "Pregunta a <jdoeuser> antes", "owner: <JDoeUser>", "git log --author=<jdoeuser>",
])
def test_un_usuario_real_entre_angulares_se_anonimiza(texto):
    # Gap 2-2: solo se conservan las marcas exactas del módulo; `<jdoeuser>` es el usuario real.
    out = redact.anonimizar(texto, None, None, "jdoeuser")
    assert "jdoeuser" not in out.lower()
    assert redact.anonimizar(out, None, None, "jdoeuser") == out


@pytest.mark.parametrize("usuario", ["usuario", "correo"])
def test_las_marcas_exactas_se_conservan_y_aplicar_dos_veces_es_una(usuario):
    una = redact.anonimizar(f"hola {usuario} y <usuario> y <correo> a@b.org", None, None, usuario)
    assert "<usuario>" in una and "<correo>" in una and "<<" not in una
    assert redact.anonimizar(una, None, None, usuario) == una


# ---- panel-redesign T-42: `Authorization: Basic` (activity summaries; CA-17) --------------------
@pytest.mark.parametrize("texto,secreto", [
    ("curl -H 'Authorization: Basic dXNlcjpwYXNzd29yZA==' https://x.test", "dXNlcjpwYXNzd29yZA"),
    ('Authorization: basic QWxhZGRpbjpvcGVuIHNlc2FtZQ==', "QWxhZGRpbjpvcGVuIHNlc2FtZQ"),
    ('{"Authorization":"Basic dXNlcjpwYXNz"}', "dXNlcjpwYXNz"),
    ("Proxy-Authorization: Basic YWxhZGRpbjpvcGVu", "YWxhZGRpbjpvcGVu"),
])
def test_authorization_basic_se_redacta(texto, secreto):
    salida = redact.redactar(texto)
    assert secreto not in salida and redact.REDACTADO in salida


def test_authorization_basic_conserva_el_prefijo_y_no_toca_prosa():
    assert redact.redactar("Authorization: Basic dXNlcjpwYXNzd29yZA==") == f"Authorization: Basic {redact.REDACTADO}"
    for limpio in ("a basic configuration of the authorization flow", "basic authentication guide",
                   "Authorization: none", "Authorization header is required"):
        assert redact.redactar(limpio) == limpio


def test_authorization_basic_idem_en_el_respaldo_de_journal():
    spec = importlib.util.spec_from_file_location("journal_basic_t42", os.path.join(HERE, "journal.py"))
    journal = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(journal)
    assert "dXNlcjpwYXNzd29yZA" not in journal.redactar("Authorization: Basic dXNlcjpwYXNzd29yZA==")


# ---- panel-redesign T-42 fix1 (C-1, CWE-532/312): secretos en argumentos de comandos -----------
@pytest.mark.parametrize("texto,secreto", [
    ("DB_PASSWORD=Hunter2xyz! psql -h db", "Hunter2xyz!"),
    ("export API_TOKEN=abc123def456 && make", "abc123def456"),
    ("AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMIK7MDENG aws s3 ls", "wJalrXUtnFEMIK7MDENG"),
    ("PGPASSWORD=s3cretPass1 psql -U app", "s3cretPass1"),
    ("app --db-password=Hunter2xyz! run", "Hunter2xyz!"),
])
def test_clave_sensible_tras_prefijo_o_guion_bajo_se_redacta(texto, secreto):
    salida = redact.redactar(texto)
    assert secreto not in salida and redact.REDACTADO in salida, salida


@pytest.mark.parametrize("texto,secreto", [
    ("curl -u admin:S3cretPw! https://x.test", "S3cretPw!"),
    ("curl --user admin:pw2xyz https://x.test", "pw2xyz"),
    ("curl --user=admin:hunter2 https://x.test", "hunter2"),
    ("curl -uadmin:hunter2 https://x.test", "hunter2"),
    ("curl -s -u 'admin:hunter2' https://x.test", "hunter2"),
    ("curl.exe -u admin:123456 https://x.test", "123456"),
])
def test_curl_usuario_y_clave_se_redacta(texto, secreto):
    salida = redact.redactar(texto)
    assert secreto not in salida and redact.REDACTADO in salida, salida
    assert "admin:" in salida  # el usuario y el resto del comando se conservan


@pytest.mark.parametrize("texto,secreto", [
    ("mysql -uroot -pS3cretPw1 appdb", "S3cretPw1"),
    ("mysqldump -h db -p'hunter2' appdb", "hunter2"),
    ("mariadb -proot -e 'select 1'", "root"),
])
def test_mysql_clave_pegada_a_p_se_redacta(texto, secreto):
    salida = redact.redactar(texto)
    assert "-p" + secreto not in salida and "-p'" + secreto not in salida and redact.REDACTADO in salida, salida


@pytest.mark.parametrize("limpio", [
    "mkdir -p src/dir", "cp -pr a b", "ls -p", "git log -p", "ssh -p2222 host", "tar -xpf a.tar",
    "sort -u lista.txt", "docker run -u 1000:1000 img", "git push -u origin main", "mysql -p appdb",
    "my_token_count=12345678a", "tokens=12345678a", "mkdir -p x; mysql -p db", "curl https://x.test -o out",
])
def test_argumentos_corrientes_no_se_tocan(limpio):
    assert redact.redactar(limpio) == limpio


def test_redactar_dos_veces_es_una():
    for texto in ("DB_PASSWORD=Hunter2xyz! psql", "curl -u admin:S3cretPw! https://x.test",
                  "mysql -uroot -pS3cretPw1 appdb", "mysqldump -p'hunter2' db"):
        una = redact.redactar(texto)
        assert redact.redactar(una) == una, una


# ---- panel-redesign T-42 fix2 (2-2 fugas, 2-3 falsos positivos): argumentos anclados al programa real -----
@pytest.mark.parametrize("texto,secreto,conserva", [
    ("curl -su admin:S3cretPw1 https://x.test", "S3cretPw1", "admin:"),
    ("curl -sSu admin:S3cretPw1 https://x.test", "S3cretPw1", "admin:"),
    ("curl -sSuadmin:S3cretPw1 https://x.test", "S3cretPw1", "admin:"),
    ("curl -U proxy:Pr0xyPw https://x.test", "Pr0xyPw", "proxy:"),
    ("curl --proxy-user proxy:Pr0xyPw https://x.test", "Pr0xyPw", "proxy:"),
    ("curl --proxy-user=proxy:Pr0xyPw https://x.test", "Pr0xyPw", "proxy:"),
    ('curl "https://api.x.test/v1/items?page=1&limit=5" -u admin:S3cretPw!', "S3cretPw!", "admin:"),
    ("curl 'https://x.test/a?b=1&c=2' -u admin:S3cretPw!", "S3cretPw!", "admin:"),
    ('curl -u "admin:pw 2xyz" https://x.test', "2xyz", "admin:"),
    ("curl -u 'admin:pw 2xyz' https://x.test", "2xyz", "admin:"),
    ('mysql -p"S3cret Pw1" appdb', "Pw1", "mysql -p"),
    ("mysql -p'S3cret Pw1' appdb", "Pw1", "mysql -p"),
    ("mysql --password=S3cretPw appdb", "S3cretPw", "--password="),
    ("/usr/bin/mysql -uroot -pS3cretPw1 appdb", "S3cretPw1", "-uroot"),
    ("sudo mysql -pS3cretPw1 appdb", "S3cretPw1", "sudo mysql"),
    (r"C:\tools\curl.exe -u admin:S3cretPw1 x", "S3cretPw1", "admin:"),
    ("sudo -E /usr/bin/mysql -pS3cretPw1", "S3cretPw1", "-E"),
    ("docker exec -it db mysql -uroot -pS3cretPw1", "S3cretPw1", "docker exec"),
    ("docker run -u 1000:1000 img curl -u admin:S3cretPw1 https://x.test", "S3cretPw1", "-u 1000:1000"),
])
def test_2_2_credenciales_de_curl_y_mysql_se_redactan(texto, secreto, conserva):
    salida = redact.redactar(texto)
    assert secreto not in salida and redact.REDACTADO in salida and conserva in salida, salida
    assert redact.redactar(salida) == salida  # idempotente


@pytest.mark.parametrize("limpio", [
    "cp -pr /var/lib/mysql /backup", "mkdir -pv /etc/mysql/conf.d", "docker run -p3306:3306 mysql:8",
    "docker run -u 1000:1000 img curl https://x.test", "ssh -p 22 host", "git log -p", "mkdir -p out",
    "pytest -p no:cacheprovider tests", "mysql -p appdb", "curl --user-agent \"Foo:bar\" https://x.test",
    "curl -A 'Foo:bar' https://x.test", "max_tokens=12345678a", "ls /opt/curl -u", "tar -cpf a.tar /srv/mysql",
    "curl -u admin https://x.test", "rsync -pu a:b c", "curl -o out:file https://x.test",
    "docker run --name mysql -p3306:3306 mysql:8", "service mysql restart", "cat /etc/mysql -p",
])
def test_2_3_rutas_imagenes_y_opciones_ajenas_no_se_tocan(limpio):
    assert redact.redactar(limpio) == limpio


# serie: mide tiempo de CPU; el cuadrático tardaba ~18 s en la máquina de desarrollo y una máquina lenta tarda 2,2 s
# en lo lineal (contenedor sobre Docker Desktop, donde el tope de pared de 1,5 s fallaba; T-23 fix4). El tope está en el
# punto medio geométrico de ambos (raíz de 2,2 × 18 ≈ 6,3 s → 6 s): 2,7× sobre lo lineal más lento medido y 3× bajo
# el cuadrático (con 8 s eran 3,6× y 2,25×: demasiado cerca del cuadrático; T-23 fix5, gap 9).
@pytest.mark.serie
def test_2_2_lineal_con_muchas_comillas_y_operadores():
    for texto in (('curl "a&b" -u x:y ' * 2000) + ("'" * 5000) + ('&|;' * 5000), 'curl -u x:y ' * 30000,
                  'mysql ' * 60000, '/a/mysql ' * 40000, 'sudo -x ' * 45000 + '/a/mysql -pX'):
        started = time.process_time()  # cuadratico antes de precalcular la posicion de comando: ~18 s
        salida = redact.redactar(texto)
        assert time.process_time() - started < 6.0 and "x:y" not in salida and "-pX" not in salida


# ------------------------------------------------------------------ plugin-audit-2 T-26 (4.3)

def test_journal_sin_redact_redacta_todo_y_avisa(tmp_path):
    """journal.py ya no replica `redact.py`: lo importa. Sin el módulo canónico (kit suelto) degrada
    hacia lo seguro —el texto se redacta ENTERO, nunca se persiste sin redactar— y la CLI lo avisa."""
    assert "--8<-- redact" not in Path(HERE, 'journal.py').read_text(encoding='utf8')
    bundle = tmp_path / 'owned-journal'
    bundle.mkdir()
    for filename in ('journal.py', 'journal-capture.py', 'journal-prompt.py'):
        (bundle / filename).write_bytes(Path(HERE, filename).read_bytes())
    spec = importlib.util.spec_from_file_location('owned_journal_t26', bundle / 'journal.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module._redact_mod is None
    assert module.redactar('decidimos usar token=abc1234567') == module.REDACTADO
    assert module.redactar('') == ''
    assert 'redact.py no disponible' in module.AVISO_SIN_REDACT
    r = subprocess.run([sys.executable, str(bundle / 'journal.py'), 'status', '--root', str(tmp_path)],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    assert 'Traceback' not in r.stderr and 'redact.py no disponible' in r.stderr


# ---- lo que no se ve se escribe: por propiedad de Unicode, no por una lista a mano ------------------------------------------------
SIN_DIBUJO = (0x034F, 0x115F, 0x1160, 0x17B4, 0x17B5, 0x180B, 0x180F, 0x2800, 0x2D7F, 0x3164, 0xFE00, 0xFE0F, 0xFFA0, 0xFFFC, 0x1107F, 0x13441, 0x13442,
              0x16FE4, 0x1BC9D, 0x1D159, 0xE0100, 0xE01EF, 0x202E, 0x200B, 0xAD, 0xA0, 0x85, 0xE000, 0xD800, 0x10FFFF)
CON_DIBUJO = "aé€ñ漢あ한अ␢␀␠∅〿�⚠✅🐍𝐀"


def test_cada_caracter_que_se_pinta_vacio_se_escribe_con_su_codigo():
    for codigo in SIN_DIBUJO:
        assert redact.visible("a" + chr(codigo) + "b") == f"a⟨U+{codigo:04X}⟩b", hex(codigo)
    assert redact.visible(CON_DIBUJO) == CON_DIBUJO


def test_en_todo_unicode_lo_que_se_llama_relleno_hueco_o_union_queda_marcado():
    import re
    import unicodedata
    vacio = re.compile(r"\bFILLER\b|\bBLANK\b|JOINER\b|\bSELECTOR\b|OBJECT REPLACEMENT|NULL NOTEHEAD|VOWEL INHERENT")
    vistos = 0
    for codigo in range(0x80, sys.maxunicode + 1):
        letra = chr(codigo)
        clase = unicodedata.category(letra)
        if clase[0] in "CZ" or codigo != 0x2422 and clase[0] != "P" and vacio.search(unicodedata.name(letra, "")):
            vistos += 1
            assert redact.visible(letra) == f"⟨U+{codigo:04X}⟩", hex(codigo)
    assert vistos > 1000
