#!/usr/bin/env python3
"""Un token de Kairos o una clave privada sin cierre no llega a ningún destino de texto del plugin. Ejecutar:
python -m pytest -q agent-kits/shared/test_tokens_y_claves_privadas_ocultos_en_cada_destino.py

Cada destino se prueba por su propia función, no solo por `redact.py`: así se ve si uno añade reglas suyas o cambia el orden.
"""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
SHARED = RAIZ / "agent-kits/shared"
TOKEN = "mp" + "o_" + "TokenDeMentira" + "F" * 30           # inventado: 44 caracteres tras el prefijo
PEM = "-----BEGIN PRIVATE KEY-----"
CUERPO = "cuerpo-sintetico"


def _cargar(ruta):
    nombre = "destino_" + Path(ruta).stem.replace("-", "_")
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = modulo
    spec.loader.exec_module(modulo)
    return modulo


def _turno(texto):
    return _cargar("agent-kits/shared/journal-prompt.py")._texto_capturable(texto)


def _estado_del_turno(texto):
    captura = _cargar("agent-kits/shared/journal-prompt.py")
    return json.dumps(captura.registro_de_turno(captura._texto_capturable("Decidimos usar " + texto)), ensure_ascii=False)


def _journal(texto):
    return _cargar("agent-kits/shared/journal.py").redactar(texto)


def _actividad(texto):
    return _cargar("agent-kits/shared/agent-activity-store.py").summarize(str(RAIZ), "Bash", {"command": f"echo {texto}"}, home="", usuario="")


def _panel(texto):
    return _cargar("skills/plugin-panel/scripts/panel_data.py")._redactado(_cargar("agent-kits/shared/redact.py"), texto, 4000)


def _consola(texto):
    return _cargar("skills/plugin-panel/scripts/console_common.py").scrub(texto)


DESTINOS = {"turno": _turno, "estado-del-turno": _estado_del_turno, "journal": _journal, "actividad": _actividad,
            "panel": _panel, "consola": _consola}


@pytest.mark.parametrize("destino", DESTINOS.values(), ids=DESTINOS)
def test_un_token_de_kairos_suelto_no_llega_al_destino(destino):
    salida = destino(f"el token {TOKEN} de prueba")
    assert "TokenDeMentira" not in salida and "[secreto redactado]" in salida, salida


@pytest.mark.parametrize("destino", DESTINOS.values(), ids=DESTINOS)
@pytest.mark.parametrize("delante", ["", TOKEN, "sk" + "-" + "F" * 32], ids=["sola", "tras-token-de-kairos", "tras-otro-token"])
def test_una_clave_privada_sin_cierre_no_llega_al_destino_ni_pegada_a_un_token(destino, delante):
    salida = destino(f"clave {delante}{PEM} {CUERPO} y mas cuerpo")
    assert CUERPO not in salida and "mas cuerpo" not in salida and "[secreto redactado]" in salida, salida


def test_el_envio_a_un_servidor_oculta_el_token_y_rechaza_la_clave_sin_cierre():
    redact = _cargar("agent-kits/shared/redact.py")
    assert redact.preparar_envio({"nota": TOKEN, TOKEN: 1}, "[REDACTADO]")[0] == b'{"[REDACTADO]":1,"nota":"[REDACTADO]"}'
    with pytest.raises(redact.RedaccionInvalida):
        redact.preparar_envio({"nota": f"{TOKEN}{PEM}\n{CUERPO}"}, "[REDACTADO]")


def test_nadie_mas_guarda_su_propia_lista_de_formatos_de_secreto():
    """`redact.py` (y la copia del comprobador) son el único sitio con prefijos de token o cabeceras PEM que decide qué se oculta."""
    permitidos = {"agent-kits/shared/redact.py", "agent-kits/shared/redact_comprobador.py"}
    otros = []
    for carpeta in ("agent-kits", "skills", "hooks", "scripts", "statusline", "install", "interop"):
        for ruta in (RAIZ / carpeta).rglob("*"):
            rel = ruta.relative_to(RAIZ).as_posix()
            if not ruta.is_file() or ruta.suffix not in (".py", ".js", ".mjs", ".sh") or rel in permitidos or ruta.name.startswith("test_") or "/fixtures/" in rel:
                continue
            texto = ruta.read_text(encoding="utf-8", errors="replace")
            if any(marca in texto for marca in ("ghp_", "gh[pousr]_", "glpat-", "kinv_", "GOCSPX", "BEGIN [A-Z ]*PRIVATE")):
                otros.append(rel)
    assert not otros, otros
