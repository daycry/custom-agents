"""Oráculo vendorizado y casos de privacidad compartidos por las pruebas."""

import importlib.util
import json
import re
import sys
import types
from functools import cache
from pathlib import Path


FIXTURES = Path(__file__).resolve().parent

# ---- oráculo: el comprobador del servidor de memoria, vendorizado entero -------------------------
# `fixtures/privacy-oracle-copy.py` es una copia byte a byte del fichero de origen, fijada al commit y al
# sha256 que guarda `fixtures/redaction-server-copy.json`. Se carga tal cual: su única dependencia
# (`from .errors import MemoryError`) se sustituye por una excepción con el mismo constructor.
with open(FIXTURES / "redaction-server-copy.json", encoding="utf-8") as _fh:
    SERVIDOR = json.load(_fh)
_COPIA_ORACULO = FIXTURES / SERVIDOR["copia"]


class OraculoRechaza(Exception):
    """El servidor respondería 422 (`code` dice por qué)."""

    def __init__(self, code, message, status_code=400):
        super().__init__(message)
        self.code = code


@cache
def _cargar_oraculo():
    paquete = types.ModuleType("oraculo_servidor")
    paquete.__path__ = []
    errores = types.ModuleType("oraculo_servidor.errors")
    errores.MemoryError = OraculoRechaza
    sys.modules[paquete.__name__] = paquete
    sys.modules[errores.__name__] = errores
    spec = importlib.util.spec_from_file_location("oraculo_servidor.privacy", _COPIA_ORACULO)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


ORACULO = _cargar_oraculo()


def oraculo_detecta(valor):
    """`has_sensitive` del servidor; un 422 (comilla, bloque o tope) también cuenta como detección."""
    try:
        return ORACULO.has_sensitive(valor)
    except OraculoRechaza:
        return True


# ---- CA-19: patrones del servidor y del hito B ---------------------------------------------------
CASOS_19 = {
    "sk-": "clave sk-proj-AbCdEfGhIjKlMnOpQrStUvWxYz0123456789 aqui",
    "sk-ant-": "export X=sk-ant-api03-AbCdEfGhIjKlMnOpQrStUv",
    "AKIA": "id AKIAIOSFODNN7EXAMPLE fin",
    "AKIA-pegado": "xAKIAIOSFODNN7EXAMPLE fin",
    "Bearer": "usa Bearer AbCdEfGhIjKlMnOpQrStUvWxYz0123456789 en la cabecera",
    "ghp_": "ghp_AbCdEfGhIjKlMnOpQrStUvWxYz012345",
    "gho_": "gho_AbCdEfGhIjKlMnOpQrStUvWxYz012345",
    "github_pat_": "github_pat_11AbCdEfGhIjKlMnOpQrStUvWxYz",
    "xoxb-": "slack xoxb-1234567890-AbCdEfGhIjKl",
    "AIza": "maps AIzaSyAbCdEfGhIjKlMnOpQrStUvWxYz012345",
    "JWT": "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dQw4w9WgXcQ_abcdefghij",
    "DSN": "conecta a postgres://app:Sup3rS3cr3t@db.internal:5432/app ya",
    "PEM": "-----BEGIN RSA PRIVATE KEY-----\nMIIBVQIBADANBgkqhkiG9w0BAQEFAASCAT8wggE7\n-----END RSA PRIVATE KEY-----",
    "PEM-PGP": "-----BEGIN PGP PRIVATE KEY BLOCK-----\nlQOYBF0abc123\n-----END PGP PRIVATE KEY BLOCK-----",
    "<private>": "antes <private>Sup3rS3cr3t dentro</private> despues",
    "mp_": "clave mp_Zx8K2pQ9vL3mN7rT5wY1aBcDeFgHiJkLmNoPqRsTuVwXyZ01234567890abcdef",
    "mpo_": "token mp" + "o_AbCdEfGhIjKlMnOpQrStUvWxYz0123456789_-AbCdEfGhIj",
    # prefijo partido: la protección de secretos de GitHub toma esta clave falsa por una real
    "sk_live_": "stripe sk_" + "live_51AbCdEfGhIjKlMnOpQrStUv",
    "sk_test_": "stripe sk_" + "test_51AbCdEfGhIjKlMnOpQrStUv",
    "rk_live_": "stripe rk_" + "live_51AbCdEfGhIjKlMnOpQrStUv",
    "glpat-": "gitlab glpat-AbCdEfGhIjKlMnOpQrSt",
    "hf_": "hugging hf_AbCdEfGhIjKlMnOpQrStUvWxYz01234567",
    "npm_": "registry npm_AbCdEfGhIjKlMnOpQrStUvWxYz0123456789",
    "kinv_": "enlace https://kairos.example.com/app/invite#kin" + "v_AbCdEfGhIjKlMnOpQrStUvWxYz0123456789_-AbCdEfGhIj",
    "GOCSPX-": "google GOC" + "SPX-AbCdEfGhIjKlMnOpQrStUvWx",
    "*_KEY": "SECRET_KEY=Sup3rS3cr3t",
    "*_KEY-stripe": "STRIPE_KEY: Sup3rS3cr3t",
    "*_PASS": "DB_PASS=Sup3rS3cr3t",
    "curl -u": "curl -u admin:Sup3rS3cr3t https://api.test",
    "curl --user": "curl --user admin:Sup3rS3cr3t https://api.test",
    "curl --user=": "curl --user=admin:Sup3rS3cr3t https://api.test",
    "Authorization: Basic": "-H 'Authorization: Basic YWRtaW46U3VwM3JTM2NyM3Q='",
    "entropia": "my api key is Zx8K2pQ9vL3mN7rT5wY1aB, keep it",
    "entropia-es": "la clave del servicio es Qm7Vt2Lp9Xz4Rw8Ks3Nb6Hd",
}
_SECRETOS_19 = re.compile(r"Sup3rS3cr3t|AbCdEfGhIjKl|IOSFODNN7|MIIBVQ|lQOYBF0|Zx8K2pQ9|YWRtaW46|Qm7Vt2Lp|eyJzdWIi|1234567890-")
