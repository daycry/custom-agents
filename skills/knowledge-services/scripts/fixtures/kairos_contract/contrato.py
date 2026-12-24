"""Validador del contrato congelado de Kairos (v0.7.0, commit 6227b5a) para fixtures y arnés.

Sin dependencias ni red. Rechaza lo que se sale del contrato: así la deriva de
Kairos se ve en un test o en la fase `contratos` del arnés, no en producción.
"""

import re

COMMIT = "6227b5a"
EVENT_TYPES = ("note", "summary", "learning", "correction", "session_start", "session_end", "delete")
# 422 y 5xx son abiertos: cualquier código textual es válido.
CODIGOS = {401: {"unauthorized"}, 403: {"forbidden"}, 404: {"not_found"}, 409: {"conflict"},
           429: {"rate_limited", "quota_exceeded", "too_many_streams"}}
# `key.kind` y `capabilities.actions` son enumeraciones abiertas: un valor nuevo es válido.
CAMPOS_ADITIVOS = frozenset({"key.project_ids", "key.scopes", "key.kind", "key.client_name", "capabilities.projects",
                             "capabilities.features", "capabilities.project_quota"})
_IDENTITY = {"actor", "csrf_token", "key", "capabilities"}
_ACTOR = {"id", "username", "scopes", "project_ids"}
_KEY = {"id", "name", "prefix", "expires_at", "project_ids", "scopes", "kind", "client_name"}
_CAPABILITIES = {"actions", "delegate", "delegate_keys", "projects", "features", "project_quota"}
_PROYECTO = {"permissions", "share", "owner", "owner_offer", "can_accept_owner_offer"}
_FEATURES = {"observation_state", "version", "server_extraction", "fact_predicates", "projects", "tool_profiles"}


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
    _solo(actor, _ACTOR, "Actor")
    _exigir(_texto(actor.get("id")), "Actor sin id")
    for campo in ("scopes", "project_ids"):
        _lista_de_textos(actor.get(campo), f"actor.{campo}")
    # Vacío para una clave o un token: solo una sesión del portal lo usa.
    _exigir(isinstance(cuerpo.get("csrf_token"), str), "Identity sin csrf_token")
    if _presente(cuerpo, "key"):
        clave = cuerpo["key"]
        _solo(clave, _KEY, "KeyIdentity")
        for campo in ("id", "name", "prefix"):
            _exigir(_texto(clave.get(campo)), f"KeyIdentity sin {campo}")
        for campo in ("expires_at", "kind", "client_name"):
            _exigir(not _presente(clave, campo) or _texto(clave[campo]), f"{campo} no es un texto")
        for campo in ("project_ids", "scopes"):
            if _presente(clave, campo):
                _lista_de_textos(clave[campo], f"key.{campo}")
    if _presente(cuerpo, "capabilities"):
        capacidades = cuerpo["capabilities"]
        _solo(capacidades, _CAPABILITIES, "Capabilities")
        _lista_de_textos(capacidades.get("actions"), "capabilities.actions")
        for campo in ("delegate", "delegate_keys"):
            _exigir(isinstance(capacidades.get(campo), dict), f"{campo} no es un mapa por proyecto")
            for permisos in capacidades[campo].values():
                _lista_de_textos(permisos, campo)
        if _presente(capacidades, "projects"):
            _exigir(isinstance(capacidades["projects"], dict), "capabilities.projects no es un mapa")
            for proyecto in capacidades["projects"].values():
                _solo(proyecto, _PROYECTO, "ProjectCapabilities")
                _lista_de_textos(proyecto.get("permissions"), "projects.permissions")
        if _presente(capacidades, "features"):
            _solo(capacidades["features"], _FEATURES, "Features")
        if _presente(capacidades, "project_quota"):
            _solo(capacidades["project_quota"], {"used", "limit"}, "ProjectQuota")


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
    _solo(cuerpo, {"error", "request_id"}, "el cuerpo del error")
    _exigir(isinstance(cuerpo.get("request_id", ""), str), "request_id no es un texto")
    error = cuerpo.get("error")
    _exigir(isinstance(error, dict) and _texto(error.get("code")) and _texto(error.get("message")),
            "error sin code o message")
    if status in CODIGOS:
        _exigir(error["code"] in CODIGOS[status], f"código {error['code']} no admitido en {status}")
    if status == 401:
        _exigir(str(_cabecera(cabeceras, "www-authenticate") or "").startswith("Bearer"), "un 401 sin WWW-Authenticate: Bearer")
    if "retry_after" in error:
        _exigir(isinstance(error["retry_after"], (int, float)) and not isinstance(error["retry_after"], bool)
                and error["retry_after"] >= 0, "retry_after no es un número")
    espera = _cabecera(cabeceras, "retry-after")
    _exigir(espera is None or re.fullmatch(r"\d+", str(espera)), "Retry-After no son segundos")
    if status == 429:
        _exigir(espera is not None, "un 429 sin la cabecera Retry-After")
