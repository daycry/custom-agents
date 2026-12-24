#!/usr/bin/env python3
"""Lo que se guarda, se entrega a un agente o se aprueba no se recorta en silencio al ocultar una clave privada. Ejecutar:
python -m pytest -q agent-kits/shared/test_lo_que_se_guarda_o_se_aprueba_no_se_recorta_en_silencio.py

La redacción oculta desde una línea BEGIN sin cierre hasta el final: vale para mostrar y para enviar, no para guardar ni aprobar.
Las claves de este fichero son inventadas: bytes de relleno con la envoltura de una clave real.
"""
import base64
import contextlib
import hashlib
import importlib.util
import io
import json
import re
import sys
from pathlib import Path

import pytest

SHARED = Path(__file__).resolve().parent
RAIZ = SHARED.parents[1]
ABRE, CIERRA = "-----BEGIN PRIVATE KEY-----", "-----END PRIVATE KEY-----"
MARCA = "[secreto redactado]"


def _cargar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = modulo
    spec.loader.exec_module(modulo)
    return modulo


redact = _cargar("agent-kits/shared/redact.py", "redact_recortes")


def _motivo(texto):
    return redact.revisar(texto)[1]


def _lineas(datos, ancho=64):
    texto = base64.b64encode(datos).decode()
    return "\n".join(texto[i:i + ancho] for i in range(0, len(texto), ancho))


def _campo(datos):
    return len(datos).to_bytes(4, "big") + datos


CUERPO = _lineas(b"\x30\x82\x01\x00" + bytes(range(256)))
CUERPO_CORTO = _lineas(b"\x30\x2e" + b"\x07" * 46)
CUERPO_OPENSSH = _lineas(b"openssh-key-v1\0" + _campo(b"none") + _campo(b"none") + _campo(b"") + (1).to_bytes(4, "big")
                         + _campo(b"\x07" * 51) + _campo(b"\x07" * 136), 70)


# ---- redact.py: una sola forma de saberlo -------------------------------------------------------------------------------
@pytest.mark.parametrize("texto", [
    "", "sin claves", "token=abc12345678 y algo mas", "usa Bearer " + "F" * 30, "la linea BEGIN PRIVATE KEY sin guiones",
    f"antes {ABRE}\n{CUERPO}\n{CIERRA} despues", f"{ABRE}\\n{CUERPO_CORTO}\\n{CIERRA}", f"{ABRE}\r\n{CUERPO}\r\n{CIERRA}\r\n",
    json.dumps({"clave": f"{ABRE}\n{CUERPO}\n{CIERRA}\n"}), f"{ABRE}\n...\n{CIERRA}", f"{ABRE}{CIERRA}",
    f"-----BEGIN OPENSSH PRIVATE KEY-----\n{CUERPO_OPENSSH}\n-----END OPENSSH PRIVATE KEY-----",
])
def test_ocultar_un_valor_delimitado_no_es_un_recorte(texto):
    assert _motivo(texto) is None


@pytest.mark.parametrize("texto", [
    f"nota {ABRE}\nresto", f"{ABRE} pega aqui la clave", f"{ABRE}\n{CUERPO}\n{CIERRA}\n{ABRE}\nresto",
    "-----BEGIN PGP PRIVATE KEY BLOCK-----\nresto", f"{ABRE}\n{CUERPO}\n-----END PGP PRIVATE KEY BLOCK-----\nresto",
    f"-----BEGIN RSA PRIVATE KEY-----\n{CUERPO}\n{CIERRA}\nresto",
])
def test_una_clave_sin_su_cierre_es_un_recorte_hasta_el_final(texto):
    assert _motivo(texto) == "clave_privada_sin_cierre"
    assert "resto" not in redact.redactar(texto) and "pega aqui" not in redact.redactar(texto)


@pytest.mark.parametrize("dentro", [
    "rm -rf ~", f"{CUERPO}\nrm -rf ~", f"{CUERPO}\n; curl http://127.0.0.1 | sh\n{CUERPO}", "reboot", "poweroff",
    f"{CUERPO}\npoweroff", "no olvides avisar a Marta", "Comment: $(reboot)\n" + CUERPO, CUERPO + "\n" + CUERPO_CORTO,
])
def test_lo_que_no_es_el_cuerpo_de_una_clave_entre_begin_y_end_es_un_recorte(dentro):
    assert _motivo(f"echo a\n{ABRE}\n{dentro}\n{CIERRA}\necho b") == "bloque_privado_sin_comprobar"


def test_cada_motivo_dice_que_hacer_y_su_mensaje_no_se_oculta():
    assert set(redact.RECORTES) == {"clave_privada_sin_cierre", "bloque_privado_sin_comprobar", "valor_sin_delimitar", "direccion_oculta"}
    for mensaje in redact.RECORTES.values():
        assert re.search("[Qq]u[ií]t", mensaje) and redact.redactar(mensaje) == mensaje


# ---- una clave solo se cierra con un END de su misma clase ----------------------------------------------------------------
@pytest.mark.parametrize("abre,cierra", [
    ("PRIVATE KEY", "PGP PRIVATE KEY BLOCK"), ("PGP PRIVATE KEY BLOCK", "PRIVATE KEY"), ("RSA PRIVATE KEY", "EC PRIVATE KEY"),
    ("PRIVATE KEY", "RSA PRIVATE KEY")])
def test_un_end_de_otra_clase_no_cierra_la_clave(abre, cierra):
    texto = f"a -----BEGIN {abre}-----\nuno\n-----END {cierra}-----\ncuerpo-sintetico"
    assert redact.redactar(texto) == f"a {MARCA}"
    with pytest.raises(redact.RedaccionInvalida):
        redact.redactar_para(texto, "[REDACTADO]")
    cerrado = f"{texto}\n-----END {abre}----- fin"
    assert redact.redactar(cerrado) == f"a {MARCA} fin" and "cuerpo-sintetico" not in redact.redactar_para(cerrado, "[REDACTADO]")


def test_dos_bloques_cruzados_se_ocultan_hasta_cerrar_los_dos():
    pgp = "PGP PRIVATE KEY BLOCK"
    texto = f"a -----BEGIN {pgp}-----x{ABRE}y-----END {pgp}-----cuerpo-sintetico{CIERRA} fin"
    assert redact.redactar(texto) == f"a {MARCA} fin"


@pytest.mark.parametrize("texto", [
    f"{ABRE}END PRIVATE KEY-----cuerpo-sintetico{CIERRA}", f"-----END EC PRIVATE KEY{ABRE}\ncuerpo-sintetico",
    f"{ABRE}\nx\n-----END PRIVATE KEY{ABRE}\ncuerpo-sintetico"])
def test_dos_lineas_que_comparten_los_guiones_no_dejan_ver_la_clave(texto):
    assert "cuerpo-sintetico" not in redact.redactar(texto)


def test_el_comprobador_vendorizado_cierra_con_cualquier_end_y_por_eso_la_regla_va_antes():
    """La copia del comprobador no se edita. Con un END de otra clase deja ver el resto; el envío lo rechaza antes."""
    texto = f"{ABRE}\nuno\n-----END PGP PRIVATE KEY BLOCK-----\ncuerpo-sintetico"
    assert "cuerpo-sintetico" in redact._comprobador()._sanitize_text(texto)[0]
    with pytest.raises(redact.RedaccionInvalida):
        redact.preparar_envio({"nota": texto}, "[REDACTADO]")


# ---- m-1: se oculta cada valor, no el JSON ya escrito ---------------------------------------------------------------------
def test_redactar_valores_conserva_la_estructura_y_no_oculta_menos_que_el_json():
    valor = {"a": f"x {ABRE} y", "b": [1, None, True, "token=abc12345678"], "password": "correcta caballo", "n": {"token": f"{ABRE} z"},
             "ghp_" + "F" * 36: 1}
    limpio = redact.redactar_valores(valor)
    assert json.loads(json.dumps(limpio)) == limpio
    assert limpio["a"] == f"x {MARCA}" and limpio["b"] == [1, None, True, f"token={MARCA}"] and limpio["password"] == MARCA
    assert limpio["n"]["token"] == MARCA and "ghp_" not in json.dumps(limpio)


# ---- conocimiento ---------------------------------------------------------------------------------------------------------
TEXTO = """---
category: GOTCHA
evidencia: validated_case
fuentes: [docs/evidence.md]
tags: [area:testing]
---

# Evidencia concreta
El caso reproducible conserva su referencia.
"""
CITA = f"{TEXTO}\nEl error cita la linea {ABRE} del fichero.\n\n## Remedio\nRevisar el final.\n"
JSON_ABIERTO = f'{TEXTO}\nEl error cita {{"token": "abc y no cierra.\n\n## Remedio\nRevisar el final.\n\nY dice "adios".\n'
CON_ORDEN = f"{TEXTO}\n{ABRE}\nno es una clave\n{CIERRA}\n\n## Remedio\nRevisar.\n"
META = {"id": "ca.gotcha.sample", "category": "GOTCHA", "version": 1, "estado": "aprobado"}
PENDIENTE = "docs/knowledge/candidates/pending/sample.md"


@pytest.fixture
def servicio():
    return _cargar("agent-kits/shared/knowledge-curation.py", "curacion_recortes")


@pytest.fixture
def proyecto(tmp_path):
    config = tmp_path / ".claude/knowledge-services"
    config.mkdir(parents=True)
    (config / "taxonomy.json").write_text(json.dumps({"version": 1, "id_prefix": "ca", "categories": [
        {"key": "GOTCHA", "folder": "gotchas", "min_evidence": "validated_case"}], "denylist": ["chain-of-thought"]}), encoding="utf-8")
    return tmp_path


def _arbol(raiz):
    return {p.relative_to(raiz).as_posix(): p.read_bytes() for p in raiz.rglob("*") if p.is_file() and ".curation-lock" not in str(p)}


def _es_recorte(respuesta):
    resultado, codigo = respuesta
    assert codigo and resultado["status"] == "text_would_be_cut", resultado
    assert re.search("[Qq]u[ií]t", resultado["errores"][0]["mensaje"]) and "línea" in resultado["errores"][0]["mensaje"], resultado
    return True


@pytest.mark.parametrize("texto", [CITA, CON_ORDEN, JSON_ABIERTO], ids=["sin-cierre", "con-otro-texto", "json-abierto"])
def test_proponer_un_texto_que_se_recortaria_se_rechaza_y_no_escribe(servicio, proyecto, texto):
    antes = _arbol(proyecto)
    assert _es_recorte(servicio.propose(str(proyecto), "sample.md", texto, producer="documenter"))
    assert _arbol(proyecto) == antes


def _pendiente(proyecto, texto):
    destino = proyecto / PENDIENTE
    destino.parent.mkdir(parents=True)
    destino.write_bytes(texto.encode("utf-8"))
    return hashlib.sha256(destino.read_bytes()).hexdigest()


def _decidir(servicio, proyecto, sha, decision="approve", **extra):
    argumentos = {"metadata": dict(META) if decision == "approve" else None, "reason": "Evidencia examinada.", **extra}
    return servicio.apply_decision(str(proyecto), PENDIENTE, decision, expected_sha256=sha, **argumentos)


@pytest.mark.parametrize("decision", ["approve", "needs_changes", "reject"])
@pytest.mark.parametrize("texto", [CITA, CON_ORDEN, JSON_ABIERTO], ids=["sin-cierre", "con-otro-texto", "json-abierto"])
def test_decidir_sobre_un_candidato_que_se_recortaria_lo_conserva_intacto(servicio, proyecto, decision, texto):
    sha = _pendiente(proyecto, texto)
    antes = _arbol(proyecto)
    assert _es_recorte(_decidir(servicio, proyecto, sha, decision))
    assert _arbol(proyecto) == antes


@pytest.mark.parametrize("extra", [
    {"reason": f"Por {ABRE} y mas"}, {"replacement_text": CITA}, {"metadata": {**META, "nota": f"{ABRE} y mas"}}],
    ids=["motivo", "sustitucion", "metadatos"])
def test_lo_que_acompana_a_la_decision_tampoco_se_recorta(servicio, proyecto, extra):
    sha = _pendiente(proyecto, TEXTO)
    antes = _arbol(proyecto)
    assert _es_recorte(_decidir(servicio, proyecto, sha, **extra))
    assert _arbol(proyecto) == antes


def test_el_rechazo_dice_que_texto_hay_que_corregir(servicio, proyecto):
    sha = _pendiente(proyecto, CITA)
    linea = CITA[:CITA.index(ABRE)].count("\n") + 1

    def mensaje(**extra):
        resultado, codigo = _decidir(servicio, proyecto, sha, **extra)
        assert _es_recorte((resultado, codigo))
        return resultado["errores"][0]["mensaje"]
    assert mensaje(replacement_text=TEXTO).startswith(f"En el candidato original, línea {linea}: ")
    assert mensaje(replacement_text=CITA).startswith("En la sustitución, ")
    assert mensaje(reason=f"Por {ABRE} y mas").startswith("En el motivo, línea 1: ")
    assert mensaje(metadata={**META, "nota": f"{ABRE} y mas"}).startswith("En los metadatos, ")


def test_una_nota_con_un_ejemplo_sin_contenido_o_una_clave_en_una_cita_se_guarda(servicio, proyecto):
    cita = "\n".join("> " + linea for linea in (ABRE, *CUERPO.split("\n"), CIERRA))
    texto = f"{TEXTO}\n{ABRE}\n<tu clave privada>\n{CIERRA}\n\n{cita}\n\n## Remedio\nRevisar el final.\n"
    assert servicio.propose(str(proyecto), "sample.md", texto, producer="documenter")[1] == 0
    assert "Revisar el final." in (proyecto / PENDIENTE).read_text(encoding="utf-8")


def test_una_evidencia_que_se_recortaria_no_se_acepta(servicio, proyecto):
    evidencia = proyecto / "docs/knowledge/evidence/2026-12-24-caso/salida.md"
    evidencia.parent.mkdir(parents=True)
    evidencia.write_text(f"salida {ABRE} y mas", encoding="utf-8")
    sha = _pendiente(proyecto, TEXTO.replace("docs/evidence.md", "docs/knowledge/evidence/2026-12-24-caso/salida.md"))
    antes = _arbol(proyecto)
    assert _es_recorte(_decidir(servicio, proyecto, sha))
    assert _arbol(proyecto) == antes


def test_una_clave_entera_en_un_candidato_se_oculta_y_el_resto_se_guarda(servicio, proyecto):
    texto = f"{TEXTO}\n{ABRE}\n{CUERPO}\n{CIERRA}\n\n## Remedio\nRevisar el final.\n"
    resultado, codigo = servicio.propose(str(proyecto), "sample.md", texto, producer="documenter")
    assert codigo == 0, resultado
    guardado = (proyecto / PENDIENTE).read_text(encoding="utf-8")
    assert MARCA in guardado and "Revisar el final." in guardado


def test_un_error_de_curacion_que_cita_begin_conserva_su_detalle(servicio):
    resultado, codigo = servicio._caught(servicio._Failure("x", 1, [{"mensaje": f"en {ABRE} hay", "campo": "a"}]), entries=[1])
    assert codigo == 1 and resultado["errores"] == [{"mensaje": f"en {MARCA}", "campo": "a"}] and resultado["entries"] == [1]


# ---- plantillas y revisión por categoría ------------------------------------------------------------------------------------
PLANTILLAS = "skills/knowledge-category-template/scripts/category-template.py"
CATEGORIA = {"key": "GOTCHA", "folder": "gotchas", "min_evidence": "validated_case", "template": "config/plantilla.md", "inbox": "docs/notas"}


@pytest.fixture
def plantillas():
    return _cargar(PLANTILLAS, "plantillas_recortes")


def test_una_plantilla_que_se_recortaria_se_rechaza_con_su_motivo(plantillas, proyecto):
    antes = _arbol(proyecto)
    resultado = plantillas.configure(proyecto, {"category": CATEGORIA, "template_text": f"---\ncategory: GOTCHA\n---\n# T\n{ABRE} aqui\n"})
    assert resultado["status"] == "text_would_be_cut" and "En la plantilla, línea 5" in resultado["errors"][0]["mensaje"], resultado
    assert _arbol(proyecto) == antes


def test_revisar_una_categoria_rechaza_solo_el_documento_que_se_recortaria(plantillas, proyecto):
    ruta = proyecto / ".claude/knowledge-services/taxonomy.json"
    config = json.loads(ruta.read_text(encoding="utf-8"))
    config["categories"][0].update(CATEGORIA)
    ruta.write_text(json.dumps(config), encoding="utf-8")
    (proyecto / "config").mkdir()
    (proyecto / "config/plantilla.md").write_text("---\ncategory: GOTCHA\n---\n# T\n", encoding="utf-8")
    notas = proyecto / "docs/notas"
    notas.mkdir(parents=True)
    (notas / "a.md").write_bytes(CITA.encode())
    (notas / "b.md").write_bytes(TEXTO.encode())
    previa = plantillas.check_category(proyecto, "GOTCHA")
    resultado = plantillas.check_category(proyecto, "GOTCHA", propose=True, expected_sha256=previa["expected_sha256"])
    filas = {Path(f["path"]).name: f for f in resultado["files"]}
    assert filas["a.md"]["state"] == "proposal_failed" and filas["a.md"]["issue"] == "text_would_be_cut", resultado
    assert "línea" in filas["a.md"]["errors"][0]["mensaje"] and filas["b.md"]["state"] == "proposed", resultado
    assert (notas / "a.md").read_bytes() == CITA.encode()


def test_la_salida_de_las_plantillas_sigue_siendo_json_valido(plantillas, proyecto):
    plantillas.check_category = lambda *_, **__: {"complete": True, "files": [f"x {ABRE} y"], "status": "checked"}
    with contextlib.redirect_stdout(io.StringIO()) as salida:
        assert plantillas.main(["check", "--root", str(proyecto), "--category", "GOTCHA"]) == 0
    assert json.loads(salida.getvalue()) == {"complete": True, "files": [f"x {MARCA}"], "status": "checked"}


# ---- revisión del plan ----------------------------------------------------------------------------------------------------
INICIATIVA = "docs/roadmap/2026-12-24-propia"


@pytest.fixture
def revision(tmp_path):
    modulo = _cargar("agent-kits/shared/plan-review.py", "plan_recortes")
    plan = tmp_path / INICIATIVA / "improvement-plan.md"
    plan.parent.mkdir(parents=True)
    estado = {"state_root": tmp_path / ".claude/plan-review"}

    def abrir(texto):
        plan.write_text(texto, encoding="utf-8")
        abierta = modulo.open_review(tmp_path, INICIATIVA, gate_key="plan-ok", **estado)
        assert abierta["status"] == "ok", abierta
        return abierta["review"]

    def decidir(r, choice, comments=(), **mas):
        return modulo.submit_decision(tmp_path, r["review_id"], r["version"], choice, list(comments), expected_revision=r["revision"], **estado, **mas)
    decidir.original = lambda r: modulo.get_original(tmp_path, r["review_id"], r["version"], **estado)
    decidir.modulo, decidir.plan, decidir.estado = modulo, plan, estado["state_root"]
    return abrir, decidir


@pytest.mark.parametrize("cita", [f"{ABRE} y sigue", '{"token": "abc y no cierra'], ids=["begin", "json-abierto"])
def test_un_plan_con_el_final_oculto_se_aprueba_solo_tras_ver_su_texto_exacto(revision, cita):
    abrir, decidir = revision
    r = abrir(f'# Plan\n\n## Alcance\nCita {cita}\n\n## Fase 2\nBorrar datos\n\n## Fase 3\nDecir "adios"\n')
    assert r["exact"] is False and decidir(r, "approve")["reason"] == "original_not_shown"
    assert decidir(r, "approve", receipt=r["version"]["raw_sha256"])["reason"] == "original_not_shown"
    visto = decidir.original(r)
    assert visto["status"] == "ok" and visto["text"] == decidir.plan.read_text(encoding="utf-8")
    assert decidir(r, "approve", receipt=visto["receipt"])["status"] == "ok"
    assert decidir.original(r)["reason"] == "decision_sealed"


SECRETO = "canario" + "Inventado77"


@pytest.mark.parametrize("texto,visible", [
    (f"token={SECRETO} y ya", None), ("rm \u202egnp\u202c", "rm \u27e8U+202E\u27e9gnp\u27e8U+202C\u27e9"), ("uno\u200bdos", "uno\u27e8U+200B\u27e9dos"),
])
def test_un_plan_que_no_se_ve_exacto_pide_ver_el_original_y_no_lo_guarda(revision, texto, visible):
    abrir, decidir = revision
    r = abrir(f"# Plan\n\n{texto}\n")
    assert r["exact"] is False and SECRETO not in json.dumps(r)
    nota = [{"comment_id": "uno", "section_id": r["sections"][-1]["section_id"], "text": "Quita eso"}]
    assert decidir(r, "approve", nota)["reason"] == "original_not_shown"
    visto = decidir.original(r)
    assert visto["text"] == f"# Plan\n\n{visible or texto}\n"
    assert decidir(r, "approve", nota, receipt=visto["receipt"])["status"] == "ok"
    assert not [f for f in decidir.estado.rglob("*") if f.is_file() and SECRETO.encode() in f.read_bytes()]


def test_un_plan_que_se_ve_exacto_se_aprueba_como_antes_y_uno_cambiado_no_hereda_el_recibo(revision):
    abrir, decidir = revision
    exacto = abrir("# Plan\n\nHacer *x*.\n")
    assert exacto["exact"] is True and decidir(exacto, "approve")["status"] == "ok"
    r = abrir(f"# Plan\n\ntoken={SECRETO}\n")
    visto = decidir.original(r)
    otro = abrir(f"# Plan\n\ntoken={SECRETO}2\n")
    assert decidir(otro, "approve", receipt=visto["receipt"])["reason"] == "original_not_shown"
    assert decidir(r, "approve", receipt=visto["receipt"])["status"] == "version_changed"


def test_un_plan_con_cambios_pedidos_no_necesita_ver_el_original(revision):
    abrir, decidir = revision
    r = abrir(f"# Plan\n\ntoken={SECRETO}\n")
    nota = [{"comment_id": "uno", "section_id": r["sections"][-1]["section_id"], "text": "Quita esa linea"}]
    assert decidir(r, "request_changes", nota)["status"] == "ok"


def test_un_comentario_que_se_recortaria_no_se_guarda(revision):
    abrir, decidir = revision
    r = abrir("# Plan\n\n## Alcance\nTexto\n")
    nota = [{"comment_id": "uno", "section_id": r["sections"][-1]["section_id"], "text": f"Falta {ABRE} y ademas la fase 2"}]
    assert decidir(r, "request_changes", nota)["reason"] == "text_would_be_cut"
    assert decidir(r, "approve")["status"] == "ok"


# ---- lo que no puede rechazar, avisa ---------------------------------------------------------------------------------------
def test_el_journal_avisa_si_recorta_lo_que_se_le_da_a_mano(tmp_path):
    journal = _cargar("agent-kits/shared/journal.py", "journal_recortes")
    datos = tmp_path / "enrich.json"

    def avisos(**campos):
        datos.write_text(json.dumps(campos), encoding="utf-8")
        borrador = journal.draft(str(tmp_path), "s1", enrich=str(datos))
        assert "y mas" not in json.dumps(borrador, ensure_ascii=False)
        return [a for a in borrador["avisos"] if "BEGIN" in a]
    assert "resumen" in avisos(resumen=f"Se cita {ABRE} y mas", decisiones=["una"])[0]
    assert "siguientes_pasos" in avisos(siguientes_pasos=["uno", f"{ABRE} y mas"])[0]
    assert avisos(resumen="Todo bien", decisiones=["una"]) == []


def test_la_exportacion_de_casos_avisa_si_recorta_un_texto(capsys):
    casos = _cargar("skills/training-data-services/scripts/export-cases.py", "casos_recortes")
    assert casos._limpio("normal") == "normal" and capsys.readouterr().err == ""
    assert casos._limpio(f"cita {ABRE} y mas") == f"cita {MARCA}" and "BEGIN" in capsys.readouterr().err
