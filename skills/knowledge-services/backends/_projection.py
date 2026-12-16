"""Shared projection helpers. All transport stays in the kit's bounded HTTP client."""
from contextlib import contextmanager
from hashlib import sha256
import importlib.util
import ipaddress
import json
import os
from pathlib import Path
import re
import time
from urllib.parse import urlsplit


def load(relative):
    path = Path(__file__).parent / relative
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


delivery = load('_delivery.py')
shared = delivery._cargar_compartido
http = shared('mcp-client')
io = delivery._state.StateIO(delivery._reader, delivery._validar_estado, lambda _: None, maximum=16 << 20)
identifier = re.compile(r'[a-zA-Z0-9][a-zA-Z0-9._-]{0,199}')


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def digest(value):
    return sha256(value if isinstance(value, bytes) else encode(value)).hexdigest()


def clean(text):
    if not isinstance(text, str):
        raise ValueError('invalid text')
    return shared('redact').redactar_para(text, '[redacted]')


def content(entry):
    if not identifier.fullmatch(entry['id']) or type(entry['version']) is not int or entry['version'] < 1:
        raise ValueError('invalid identity')
    if entry.get('estado', 'aprobado') != 'aprobado':
        raise ValueError('unapproved')
    value = entry['cuerpo']
    if entry.get('modo') == 'resumen':
        value = entry.get('resumen') or clean(value).strip().split('\n\n')[0]
    return clean(value).strip()


def root(cfg):
    return Path(cfg.get('_root', '.')).resolve()


def loopback(url):
    host = urlsplit(url).hostname
    if host == 'localhost':
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def validate(cfg):
    errors = []
    try:
        url = cfg['base_url']
        parts = http._url_parts(url)
        remote = cfg.get('allow_remote', False)
        if (type(remote) is not bool or parts.query or parts.path not in ('', '/')
                or not parts.hostname or parts.port == 0
                or not loopback(url) and not (remote and parts.scheme == 'https')):
            raise ValueError
    except (ValueError, KeyError, TypeError):
        errors.append('base_url: use loopback or authorize remote HTTPS explicitly')
    limit = cfg.get('timeout_ms', 5000)
    if type(limit) is not int or not 1 <= limit <= 5000:
        errors.append('timeout_ms: 1..5000')
    if not isinstance(cfg.get('read', {}), dict):
        errors.append('read: expected an object')
    return errors


def deadline(cfg):
    return min(cfg.get('_deadline_at', float('inf')), time.monotonic() + cfg.get('timeout_ms', 5000)/1000)


def request(cfg, path, *, method='GET', body=None, deadline_at=None, headers=None):
    if validate(cfg):
        return {'error': 'invalid_config'}
    end = deadline_at if deadline_at is not None else deadline(cfg)
    if time.monotonic() >= end:
        return {'error': 'timeout'}
    safe = dict(headers or {})
    if body is not None:
        safe['Content-Type'] = 'application/json'
    return http.http_request(cfg['base_url'].rstrip('/') + path, method=method, body=body, headers=safe,
                             allow_remote=cfg.get('allow_remote', False), deadline_at=end)


def json_response(response):
    if response.get('status') != 200:
        raise ValueError('service unavailable')
    return json.loads(response['body'])


def authorized(cfg, intent=None):
    read = cfg.get('read') or {}
    intents = read.get('intents', [])
    if not isinstance(intents, list) or not intents or read.get('enabled', True) is not True:
        return False
    return intent is None or (intent in intents and cfg.get('router', {}).get('intents', {}).get(intent) is True)


def capability(name, detail, remedy=None):
    return {'nombre': name, 'estado': 'degradado' if remedy else 'sano',
            'detalle': detail, 'remedio': remedy}


def health(rows):
    return {'estado': 'sano' if all(row['estado']=='sano' for row in rows) else 'degradado',
            'detalle': ' - '.join(row['detalle'] for row in rows), 'capacidades': rows}


def fields():
    return [{'nombre': 'base_url', 'tipo': 'string', 'requerido': True, 'ayuda': 'HTTP local o HTTPS remoto autorizado'},
            {'nombre': 'allow_remote', 'tipo': 'boolean', 'predeterminado': False, 'ayuda': 'Autorizar HTTPS remoto'},
            {'nombre': 'timeout_ms', 'tipo': 'integer', 'predeterminado': 5000, 'ayuda': 'Plazo en milisegundos'}]


def read(path, default=None):
    if not os.path.lexists(path):
        return default
    raw, _ = io.read(path, io.maximum)
    return json.loads(raw)


def write(path, value):
    raw = encode(value)
    identity = None
    if os.path.lexists(path):
        old, identity = io.read(path, io.maximum)
        if old == raw:
            return
    io.write(path, raw, time.monotonic()+3, expected=identity, mode=0o600)


def mkdir(folder):
    missing = []
    while not os.path.lexists(folder):
        missing.append(folder)
        folder = folder.parent
    io.dirs(folder)
    for path in reversed(missing):
        path.mkdir(mode=0o700, exist_ok=True)
        io.dirs(path)


@contextmanager
def locked(folder):
    mkdir(folder)
    with io.locked(folder, time.monotonic()+10, True, wait=5):
        yield


def service_state(cfg, kind, key):
    return root(cfg) / '.claude' / 'knowledge-services' / '_delivery' / kind / digest(key)


def drain(queue, consumer, cfg, *, reconcile=False):
    return delivery.drenar(queue, consumer, cfg, time, 512, 5, solo_conciliar=reconcile)


def failure(reason):
    return {'aciertos': [], 'descartados': 0, 'motivo': reason}
