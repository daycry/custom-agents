"""Contract tests for the shared JSON schema subset."""

import importlib.util
import json
from pathlib import Path

import pytest


HERE = Path(__file__).resolve().parent
ASSETS = HERE.parents[1] / 'skills/knowledge-services/backends/kairos_assets'
OBSERVATION = 'observation.v1'
SUMMARY = 'session-summary.v1'

spec = importlib.util.spec_from_file_location('schema_subset', HERE / 'schema-subset.py')
schema_subset = importlib.util.module_from_spec(spec)
spec.loader.exec_module(schema_subset)


def load_example(version, kind, example):
    path = ASSETS / 'ejemplos' / version / kind / f'{kind}-{example}.json'
    return json.loads(path.read_text(encoding='utf-8'))


@pytest.mark.parametrize(('version', 'example'), [
    (OBSERVATION, 'at-every-limit'),
    (OBSERVATION, 'bugfix'),
    (OBSERVATION, 'minimal'),
    (OBSERVATION, 'unicode'),
    (SUMMARY, 'at-every-limit'),
    (SUMMARY, 'complete'),
    (SUMMARY, 'unicode'),
])
def test_accepts_valid_examples(version, example):
    schema = schema_subset.load_schema(ASSETS / f'{version}.schema.json')
    assert schema_subset.validate(load_example(version, 'valid', example), schema) is None


@pytest.mark.parametrize(('version', 'example', 'path', 'rule'), [
    (OBSERVATION, 'duplicate-concepts', '/concepts', 'uniqueItems'),
    (OBSERVATION, 'empty-title', '/title', 'minLength'),
    (OBSERVATION, 'extra-field-in-fact', '/facts/0', 'additionalProperties'),
    (OBSERVATION, 'extra-field', '', 'additionalProperties'),
    (OBSERVATION, 'missing-narrative', '/narrative', 'required'),
    (OBSERVATION, 'missing-schema-version', '/schema_version', 'required'),
    (OBSERVATION, 'narrative-too-long', '/narrative', 'maxLength'),
    (OBSERVATION, 'quote-too-long', '/facts/0/evidence_quote', 'maxLength'),
    (OBSERVATION, 'title-too-long', '/title', 'maxLength'),
    (OBSERVATION, 'too-many-facts', '/facts', 'maxItems'),
    (OBSERVATION, 'too-many-files', '/files_read', 'maxItems'),
    (OBSERVATION, 'unknown-type', '/type', 'enum'),
    (OBSERVATION, 'unknown-version', '/schema_version', 'const'),
    (OBSERVATION, 'wrong-type-concepts', '/concepts', 'type'),
    (OBSERVATION, 'wrong-type-fact', '/facts/0', 'type'),
    (SUMMARY, 'empty-request', '/request', 'minLength'),
    (SUMMARY, 'extra-field', '', 'additionalProperties'),
    (SUMMARY, 'missing-learned', '/learned', 'required'),
    (SUMMARY, 'missing-schema-version', '/schema_version', 'required'),
    (SUMMARY, 'observation-version', '/schema_version', 'const'),
    (SUMMARY, 'request-too-long', '/request', 'maxLength'),
    (SUMMARY, 'unknown-version', '/schema_version', 'const'),
    (SUMMARY, 'wrong-type-next-steps', '/next_steps', 'type'),
])
def test_rejects_invalid_examples_with_error_path(version, example, path, rule):
    schema = schema_subset.load_schema(ASSETS / f'{version}.schema.json')
    assert schema_subset.validate(load_example(version, 'invalid', example), schema) == (path, rule)


@pytest.mark.parametrize('field', ['concepts', 'files_read', 'files_modified'])
def test_rejects_duplicate_items_in_each_unique_array(field):
    schema = schema_subset.load_schema(ASSETS / f'{OBSERVATION}.schema.json')
    document = load_example(OBSERVATION, 'valid', 'minimal')
    document[field] = ['repeated', 'other', 'repeated']
    assert schema_subset.validate(document, schema) == (f'/{field}', 'uniqueItems')


def write_schema(tmp_path, document):
    path = tmp_path / 'schema.json'
    path.write_text(document, encoding='utf-8')
    return path


def schema_load_error(path):
    error = None
    try:
        schema_subset.load_schema(path)
    except ValueError as exc:
        error = exc
    assert error is not None, 'expected a schema loading error'
    return str(error)


@pytest.mark.parametrize('document', [
    '{"type": "string", "pattern": "^x"}',
    '{"type": "array", "items": {"type": "string", "pattern": "^x"}}',
], ids=['root', 'nested'])
def test_rejects_unsupported_keywords_at_load(tmp_path, document):
    assert 'pattern' in schema_load_error(write_schema(tmp_path, document))


def test_rejects_external_ref_at_load(tmp_path):
    referenced = tmp_path / 'other.json'
    referenced.write_text('{"type": "string"}', encoding='utf-8')
    document = json.dumps({'$ref': referenced.as_uri()})
    assert '$ref' in schema_load_error(write_schema(tmp_path, document))


@pytest.mark.parametrize(('document', 'key'), [
    ('{"type": "string", "type": "object"}', 'type'),
    ('{"properties": {"item": {"type": "string"}, "item": {"type": "array"}}}', 'item'),
], ids=['root', 'nested'])
def test_rejects_duplicate_json_keys_at_load(tmp_path, document, key):
    assert key in schema_load_error(write_schema(tmp_path, document))


@pytest.mark.parametrize('literal', ['NaN', 'Infinity', '-Infinity', '1e309'])
def test_rejects_non_finite_numbers_at_load(tmp_path, literal):
    schema_load_error(write_schema(tmp_path, f'{{"const": {literal}}}'))


def nested_object(depth):
    document = {}
    for _ in range(depth - 1):
        document = {'value': document}
    return document


@pytest.fixture
def object_schema(tmp_path):
    return schema_subset.load_schema(write_schema(tmp_path, '{"type": "object"}'))


def test_accepts_exactly_1000_nodes(object_schema):
    assert schema_subset.validate({'values': [0] * 998}, object_schema) is None


def test_rejects_1001_nodes(object_schema):
    assert schema_subset.validate({'values': [0] * 999}, object_schema) == ('', 'maxNodes')


def test_accepts_depth_8(object_schema):
    assert schema_subset.validate(nested_object(8), object_schema) is None


def test_rejects_depth_9(object_schema):
    assert schema_subset.validate(nested_object(9), object_schema) == ('', 'maxDepth')


@pytest.mark.parametrize('value', [True, False])
def test_does_not_treat_booleans_as_integers(tmp_path, value):
    document = '{"properties": {"value": {"type": "integer"}}}'
    schema = schema_subset.load_schema(write_schema(tmp_path, document))
    assert schema_subset.validate({'value': value}, schema) == ('/value', 'type')


@pytest.mark.parametrize('value', [b'bytes', (1, 2), {1, 2}], ids=['bytes', 'tuple', 'set'])
def test_rejects_non_json_python_values(object_schema, value):
    error = schema_subset.validate({'value': value}, object_schema)
    assert isinstance(error, tuple) and error[0] == '/value'


def test_rejects_non_string_json_object_keys(object_schema):
    error = schema_subset.validate({'value': {1: 'text'}}, object_schema)
    assert isinstance(error, tuple) and error[0] == '/value'


@pytest.mark.parametrize('value', [float('nan'), float('inf'), float('-inf')])
def test_rejects_non_finite_python_numbers(tmp_path, value):
    document = '{"properties": {"value": {"type": "number"}}}'
    schema = schema_subset.load_schema(write_schema(tmp_path, document))
    error = schema_subset.validate({'value': value}, schema)
    assert isinstance(error, tuple) and error[0] == '/value'
