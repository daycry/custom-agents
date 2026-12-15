"""The Integrations view separates «nothing declared», «declared but off» and «unreadable», with relative paths only."""
import importlib.util
import json
from pathlib import Path
import socket
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills/plugin-panel/scripts'


def load(name):
    spec = importlib.util.spec_from_file_location('integration_states_' + name.replace('.', '_'), SCRIPTS / name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BINDING = {'id': 'tracker', 'purpose': 'task-tracking', 'enabled': True, 'contract_version': 1,
           'adapter': {'kind': 'skill', 'name': 'jira-sync', 'origin': 'bundle'},
           'events': ['task.started'], 'capabilities': ['task.read']}


def service_for(tmp_path, declaration=None, raw=None, services=None):
    claude = tmp_path / '.claude'
    claude.mkdir()
    if declaration is not None:
        (claude / 'integrations.json').write_text(json.dumps(declaration), encoding='utf-8')
    if raw is not None:
        (claude / 'integrations.json').write_text(raw, encoding='utf-8')
    if services is not None:
        folder = claude / 'knowledge-services'
        folder.mkdir()
        (folder / 'taxonomy.json').write_text(json.dumps({'backends': services}), encoding='utf-8')
    registry = load('console_workspaces.py')
    module = load('console_service.py')
    workspace = registry.Workspace('one', 'One', tmp_path, ())
    return module.Service({'one': workspace}, sessions=SimpleNamespace(close=lambda: None))


def read(tmp_path, **kwargs):
    service = service_for(tmp_path, **kwargs)
    try:
        return service.integrations('one')
    finally:
        service.close()


def test_a_project_without_declarations_reads_as_no_services(tmp_path):
    value = read(tmp_path)
    assert value['estado']['estado'] == 'sin_servicios'
    assert value['estado']['conexion'] == 'sin_comprobar'


def test_declarations_that_are_all_off_read_as_disabled_services(tmp_path):
    value = read(tmp_path, declaration={'version': 1, 'bindings': [{**BINDING, 'enabled': False}]})
    assert value['estado']['estado'] == 'desactivados'
    assert value['estado']['archivo'] == '.claude/integrations.json'


def test_memory_services_that_are_all_off_read_as_disabled_services(tmp_path):
    value = read(tmp_path, services={'kairos': {'type': 'kairos', 'enabled': False}})
    assert value['estado']['estado'] == 'desactivados'


def test_an_invalid_declaration_reads_as_unreadable_with_its_relative_file(tmp_path):
    value = read(tmp_path, raw='{not json')
    assert value['estado']['estado'] == 'ilegible'
    assert value['estado']['archivo'] == '.claude/integrations.json'
    assert value['estado']['valida'] is False


def test_an_unreadable_memory_configuration_names_its_own_relative_file(tmp_path):
    service = service_for(tmp_path)
    folder = tmp_path / '.claude' / 'knowledge-services'
    folder.mkdir()
    (folder / 'taxonomy.json').write_text('{broken', encoding='utf-8')
    try:
        value = service.integrations('one')
    finally:
        service.close()
    assert value['estado']['estado'] == 'ilegible'
    assert value['estado']['archivo'] == '.claude/knowledge-services/taxonomy.json'


def test_a_valid_binding_reads_as_configured_with_a_valid_declaration(tmp_path):
    value = read(tmp_path, declaration={'version': 1, 'bindings': [BINDING]})
    assert value['estado']['estado'] == 'configurados'
    assert value['estado']['valida'] is True
    assert value['integrations']['bindings'][0]['capabilities'] == ['task.read']


@pytest.mark.parametrize('case', ['empty', 'off', 'invalid', 'bound'])
def test_no_state_leaks_an_absolute_path(tmp_path, case):
    kwargs = {'empty': {}, 'off': {'declaration': {'version': 1, 'bindings': [{**BINDING, 'enabled': False}]}},
              'invalid': {'raw': '{nope'}, 'bound': {'declaration': {'version': 1, 'bindings': [BINDING]}}}[case]
    text = json.dumps(read(tmp_path, **kwargs))
    assert str(tmp_path) not in text and str(tmp_path).replace('\\', '/') not in text
    assert str(tmp_path).replace('\\', '\\\\') not in text


def test_reading_integrations_opens_no_network_connection(tmp_path, monkeypatch):
    attempts = []

    class Guard(socket.socket):
        def connect(self, address):
            attempts.append(address)
            if not (isinstance(address, tuple) and address[0] == '127.0.0.1'):
                raise AssertionError('connection outside 127.0.0.1: %r' % (address,))
            raise ConnectionRefusedError()

        connect_ex = connect

    service = service_for(tmp_path, declaration={'version': 1, 'bindings': [BINDING]})
    monkeypatch.setattr(socket, 'socket', Guard)
    monkeypatch.setattr(socket, 'create_connection', lambda *a, **k: (_ for _ in ()).throw(AssertionError('network')))
    try:
        value = service.integrations('one')
    finally:
        service.close()
    assert value['execution'] == 'not_run'
    assert attempts == []


# --- el archivo que se leyó de verdad (fix1) -------------------------------------------------------------------

def write(tmp_path, name, content):
    path = tmp_path / '.claude' / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content if isinstance(content, str) else json.dumps(content), encoding='utf-8')


def read_files(tmp_path, files, services=None):
    for name, content in files.items():
        write(tmp_path, name, content)
    if services is not None:
        write(tmp_path, 'knowledge-services/taxonomy.json', {'backends': services})
    registry = load('console_workspaces.py')
    module = load('console_service.py')
    service = module.Service({'one': registry.Workspace('one', 'One', tmp_path, ())}, sessions=SimpleNamespace(close=lambda: None))
    try:
        return service.integrations('one')['estado']
    finally:
        service.close()


def test_a_legacy_jira_declaration_names_the_legacy_file_and_not_integrations_json(tmp_path):
    estado = read_files(tmp_path, {'jira.json': {'enabled': True, 'cloudId': 'fixture'}})
    assert estado['estado'] == 'configurados' and estado['valida'] is True
    assert estado['archivo'] == '.claude/jira.json'


def test_an_invalid_legacy_file_is_unreadable_and_names_that_file(tmp_path):
    estado = read_files(tmp_path, {'jira.json': '{broken'})
    assert estado['estado'] == 'ilegible' and estado['valida'] is False
    assert estado['archivo'] == '.claude/jira.json'
    assert 'integrations.json' not in json.dumps(estado)


def test_several_files_read_are_all_named_in_relative_form(tmp_path):
    estado = read_files(tmp_path, {'jira.json': {'enabled': True}, 'confluence.json': {'enabled': True}})
    assert estado['archivo'] == '.claude/jira.json, .claude/confluence.json'
    assert estado['archivos'] == ['.claude/jira.json', '.claude/confluence.json']


def test_a_disabled_declaration_with_an_active_memory_service_names_both_files(tmp_path):
    estado = read_files(tmp_path, {'integrations.json': {'version': 1, 'bindings': [{**BINDING, 'enabled': False}]}},
                        services={'kairos': {'type': 'kairos', 'enabled': True}})
    assert estado['estado'] == 'configurados'
    assert estado['archivos'] == ['.claude/integrations.json', '.claude/knowledge-services/taxonomy.json']


def test_a_project_that_declined_integrations_with_no_bindings_reads_as_no_services(tmp_path):
    estado = read_files(tmp_path, {'integrations.json': {'version': 1, 'bindings': []}})
    assert estado['estado'] == 'sin_servicios'
    assert estado['valida'] is None
