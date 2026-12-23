"""Validador del contrato congelado de Kairos (`main` 6d8590b) para fixtures y arnés.

Sin dependencias ni red. Rechaza lo que se sale del contrato: así la deriva de
Kairos se ve en un test o en la fase `contratos` del arnés, no en producción.
"""

import re

COMMIT = "6d8590b"
EVENT_TYPES = ("note", "summary", "learning", "correction", "session_start", "session_end", "delete")
ACCIONES = frozenset({"account.password", "account.sessions", "projects.create", "users.list", "users.manage"})
# 422 y 5xx son abiertos: cualquier código textual es válido.
CODIGOS = {401: {"unauthorized"}, 403: {"forbidden"}, 404: {"not_found"}, 409: {"conflict"},
           429: {"rate_limited", "quota_exceeded", "too_many_streams"}}
CAMPOS_ADITIVOS = frozenset({"key.project_ids", "key.scopes", "capabilities.features"})
_IDENTITY = {"actor", "csrf_token", "key", "capabilities"}
_KEY = {"id", "name", "prefix", "expires_at", "project_ids", "scopes"}
_CAPABILITIES = {"actions", "delegate", "delegate_keys", "features"}


class ContratoInvalido(ValueError):
    pass


def _exigir(condicion, motivo):
    if not condicion:
        raise ContratoInvalido(motivo)


def _texto(valor):
    return isinstance(valor, str) and bool(valor)


def _solo(objeto, permitidos, donde):
    _exigir(isinstance(objeto, dict), f"{donde} no es un objeto")
    sobrantes = sorted(set(objeto) - permitidos)
    _exigir(not sobrantes, f"{donde} trae campos fuera del contrato: {', '.join(sobrantes)}")


def validar_origen(fixture):
    origen = fixture.get("origen") if isinstance(fixture, dict) else None
    _exigir(isinstance(origen, dict), "la fixture no declara `origen`")
    _exigir(origen.get("commit") == COMMIT, f"el commit de origen no es {COMMIT}")
    _exigir(_texto(origen.get("procedencia")), "el origen no declara su procedencia")


def _presente(objeto, campo):
    """Un opcional con `null` cuenta como ausente."""
    return objeto.get(campo) is not None


def _lista_de_textos(valor, campo):
    _exigir(isinstance(valor, list) and all(_texto(x) for x in valor), f"{campo} no es una lista de textos")


def validar_identidad(cuerpo):
    _solo(cuerpo, _IDENTITY, "Identity")
    actor = cuerpo.get("actor")
    _exigir(_texto(actor) or (isinstance(actor, dict) and bool(actor)), "Identity sin actor (texto u objeto)")
    _exigir(_texto(cuerpo.get("csrf_token")), "Identity sin csrf_token")
    if _presente(cuerpo, "key"):
        clave = cuerpo["key"]
        _solo(clave, _KEY, "KeyIdentity")
        for campo in ("id", "name", "prefix"):
            _exigir(_texto(clave.get(campo)), f"KeyIdentity sin {campo}")
        _exigir(not _presente(clave, "expires_at") or _texto(clave["expires_at"]), "expires_at no es un texto")
        for campo in ("project_ids", "scopes"):
            if _presente(clave, campo):
                _lista_de_textos(clave[campo], f"key.{campo}")
    if _presente(cuerpo, "capabilities"):
        capacidades = cuerpo["capabilities"]
        _solo(capacidades, _CAPABILITIES, "Capabilities")
        acciones = capacidades.get("actions")
        _exigir(isinstance(acciones, list), "Capabilities sin actions")
        fuera = sorted(set(map(str, acciones)) - ACCIONES)
        _exigir(not fuera, f"actions fuera del conjunto cerrado: {', '.join(fuera)}")
        for campo in ("delegate", "delegate_keys"):
            _exigir(isinstance(capacidades.get(campo), bool), f"{campo} no es booleano")
        if _presente(capacidades, "features"):
            _lista_de_textos(capacidades["features"], "capabilities.features")


def _cabecera(cabeceras, nombre):
    for clave, valor in (cabeceras or {}).items():
        if clave.lower() == nombre:
            return valor
    return None


def validar_error(status, cuerpo, cabeceras):
    if status == 403 and str(_cabecera(cabeceras, "server") or "").lower() == "cloudflare":
        if cuerpo is not None:
            _solo(cuerpo, {"error_code"}, "cuerpo de Cloudflare")
            _exigir(isinstance(cuerpo.get("error_code"), int) and 1000 <= cuerpo["error_code"] < 2000,
                    "error_code de Cloudflare fuera de 1xxx")
        return
    _exigir(isinstance(cuerpo, dict) and set(cuerpo) == {"error"}, "el cuerpo no es {\"error\": {...}}")
    error = cuerpo["error"]
    _exigir(isinstance(error, dict) and _texto(error.get("code")) and _texto(error.get("message")),
            "error sin code o message")
    if status in CODIGOS:
        _exigir(error["code"] in CODIGOS[status], f"código {error['code']} no admitido en {status}")
    if "retry_after" in error:
        _exigir(isinstance(error["retry_after"], (int, float)) and not isinstance(error["retry_after"], bool)
                and error["retry_after"] >= 0, "retry_after no es un número")
    espera = _cabecera(cabeceras, "retry-after")
    _exigir(espera is None or re.fullmatch(r"\d+", str(espera)), "Retry-After no son segundos")
    if status == 429:
        _exigir(espera is not None, "un 429 sin la cabecera Retry-After")
