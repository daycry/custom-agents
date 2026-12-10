"""Validation against a subset of JSON Schema."""

import json
import math
from pathlib import Path


MAX_NODES = 1_000
MAX_DEPTH = 8
_KEYWORDS = {
    'type', 'const', 'enum', 'required', 'properties', 'additionalProperties',
    'minLength', 'maxLength', 'maxItems', 'items', 'uniqueItems',
}
_METADATA = {'$schema', '$id', 'title', 'description'}
_JSON_TYPES = {
    type(None): 'null', bool: 'boolean', str: 'string', int: 'integer',
    float: 'number', list: 'array', dict: 'object',
}


def _pointer(path):
    return ''.join('/' + str(part).replace('~', '~0').replace('/', '~1') for part in path)


def _json_type(value):
    kind = _JSON_TYPES.get(type(value))
    if kind == 'number':
        if not math.isfinite(value):
            return None
        if value.is_integer():
            return 'integer'
    return kind


def _canonical(value):
    """Make JSON equality hashable, including unordered objects and distinct booleans."""
    kind = _json_type(value)
    if kind == 'object':
        if any(type(key) is not str for key in value):
            raise ValueError('object keys must be strings')
        value = frozenset((key, _canonical(child)) for key, child in value.items())
    elif kind == 'array':
        value = tuple(_canonical(child) for child in value)
    elif kind == 'integer':
        # Bytes use a salted hash and normalize integers and integral floats alike.
        integer = int(value)
        value = integer.to_bytes(integer.bit_length() // 8 + 1, 'big', signed=True)
    elif kind == 'number':
        value = value.hex()
    elif kind is None:
        raise ValueError('expected a JSON value')
    return kind, value


def _string_list(value):
    return type(value) is list and all(type(item) is str for item in value)


def _compile_schema(schema, path=()):
    if type(schema) is bool:
        return schema
    if type(schema) is not dict:
        raise ValueError(f'expected a schema at {_pointer(path)!r}')

    rules = {}
    for key, value in schema.items():
        location = path + (key,)
        if key in _METADATA and type(value) is str:
            continue
        if key not in _KEYWORDS and key not in _METADATA:
            raise ValueError(f'unsupported schema keyword at {_pointer(location)!r}')

        if key == 'type':
            names = [value] if type(value) is str else value
            if not _string_list(names) or not names or len(set(names)) != len(names):
                raise ValueError(f'invalid type at {_pointer(location)!r}')
            if any(name not in _JSON_TYPES.values() for name in names):
                raise ValueError(f'unsupported type at {_pointer(location)!r}')
            value = frozenset(names)
        elif key == 'const':
            value = _canonical(value)
        elif key == 'enum' and type(value) is list and value:
            value = frozenset(_canonical(item) for item in value)
        elif key == 'required' and _string_list(value) and len(set(value)) == len(value):
            value = tuple(value)
        elif key == 'properties' and type(value) is dict and all(type(name) is str for name in value):
            value = {name: _compile_schema(child, location + (name,)) for name, child in value.items()}
        elif key in ('items', 'additionalProperties'):
            value = _compile_schema(value, location)
        elif key in ('minLength', 'maxLength', 'maxItems') and _json_type(value) == 'integer' and value >= 0:
            value = int(value)
        elif key == 'uniqueItems' and type(value) is bool:
            pass
        else:
            raise ValueError(f'invalid schema value at {_pointer(location)!r}')
        rules[key] = value
    return rules


class _Schema:
    def __init__(self, schema):
        try:
            self._rules = _compile_schema(schema)
        except RecursionError as exc:
            raise ValueError('schema nesting is too deep') from exc


def _object_from_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'duplicate JSON key {key!r}')
        result[key] = value
    return result


def _reject_constant(literal):
    raise ValueError(f'invalid JSON number {literal}')


def _finite_float(literal):
    value = float(literal)
    if not math.isfinite(value):
        _reject_constant(literal)
    return value


def load_schema(path):
    """Load and check a UTF-8 schema for reuse with validate."""
    try:
        schema = json.loads(
            Path(path).read_text(encoding='utf-8'), object_pairs_hook=_object_from_pairs,
            parse_constant=_reject_constant, parse_float=_finite_float,
        )
    except RecursionError as exc:
        raise ValueError('schema nesting is too deep') from exc
    return _Schema(schema)


def _check_document(document):
    nodes = 0

    def visit(value, path):
        nonlocal nodes
        nodes += 1
        if nodes > MAX_NODES:
            return '', 'maxNodes'
        kind = _json_type(value)
        if kind is None:
            return _pointer(path), 'type'
        if kind not in ('object', 'array'):
            return None

        # The root is at level one and only containers increase nesting.
        if len(path) >= MAX_DEPTH:
            return '', 'maxDepth'
        if len(value) > MAX_NODES - nodes:
            return '', 'maxNodes'
        children = value.items() if kind == 'object' else enumerate(value)
        for key, child in children:
            if kind == 'object' and type(key) is not str:
                return _pointer(path), 'type'
            error = visit(child, path + (key,))
            if error is not None:
                return error
        return None

    return visit(document, ())


def _check_rules(value, rules, path):
    if rules is True:
        return None
    if rules is False:
        return _pointer(path), 'falseSchema'

    kinds = rules.get('type')
    kind = _json_type(value)
    if kinds is not None and kind not in kinds and not (kind == 'integer' and 'number' in kinds):
        return _pointer(path), 'type'

    if 'const' in rules or 'enum' in rules:
        canonical = _canonical(value)
        if 'const' in rules and canonical != rules['const']:
            return _pointer(path), 'const'
        if 'enum' in rules and canonical not in rules['enum']:
            return _pointer(path), 'enum'

    if kind == 'string':
        length = len(value)
        if length < rules.get('minLength', 0):
            return _pointer(path), 'minLength'
        if length > rules.get('maxLength', length):
            return _pointer(path), 'maxLength'

    if kind == 'array':
        length = len(value)
        if length > rules.get('maxItems', length):
            return _pointer(path), 'maxItems'
        if rules.get('uniqueItems') and len({_canonical(item) for item in value}) != length:
            return _pointer(path), 'uniqueItems'
        if 'items' in rules:
            for index, item in enumerate(value):
                error = _check_rules(item, rules['items'], path + (index,))
                if error is not None:
                    return error

    if kind == 'object':
        for name in rules.get('required', ()):
            if name not in value:
                return _pointer(path + (name,)), 'required'
        properties = rules.get('properties', {})
        additional = rules.get('additionalProperties', True)
        if additional is False and any(name not in properties for name in value):
            return _pointer(path), 'additionalProperties'
        for name, child in value.items():
            rule = properties.get(name, additional)
            if rule is not True:
                error = _check_rules(child, rule, path + (name,))
                if error is not None:
                    return error
    return None


def validate(document, schema):
    """Return None or the first (JSON Pointer, rule) error for a loaded or raw schema."""
    if not isinstance(schema, _Schema):
        schema = _Schema(schema)
    return _check_document(document) or _check_rules(document, schema._rules, ())
