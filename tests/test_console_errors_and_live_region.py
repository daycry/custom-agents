"""Console minors (audit 2026-11-09): user-facing error codes have a message and the chat is a live region."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'skills/plugin-panel/assets'
# Codes the server returns for conditions a person can act on; without an entry the UI shows the generic text.
MISSING_BEFORE_T21 = ('workspace_not_found', 'session_not_found', 'session_not_resumable', 'session_not_running',
                      'runtime_not_enabled', 'native_busy', 'native_connection_lost')


def error_keys():
    source = (ASSETS / 'control-center.js').read_text(encoding='utf-8')
    block = source[source.index('const errors={'):]
    block = block[:block.index('\n\nconst ')]
    return set(re.findall(r"^\s*([a-z_0-9]+):'", block, re.M))


def test_every_actionable_server_code_has_a_message():
    keys = error_keys()
    assert not set(MISSING_BEFORE_T21) - keys, sorted(set(MISSING_BEFORE_T21) - keys)


def test_each_mapped_code_is_one_the_server_can_return_or_a_known_client_code():
    server = ''.join(path.read_text(encoding='utf-8') for path in (ROOT / 'skills/plugin-panel/scripts').glob('*.py'))
    client_only = {'delivery_uncertain', 'native_v2_required', 'service_unavailable'}
    for code in error_keys() - client_only:
        assert f"'{code}'" in server, code


def test_the_chat_is_a_polite_live_region_and_pending_requests_are_announced():
    html = (ASSETS / 'control-center.html').read_text(encoding='utf-8')
    chat = re.search(r'<div id="chat-messages"[^>]*>', html)[0]
    # f4fix1 gap 6: the log is rebuilt on every poll, so the announcement moved to a region of its own.
    assert 'role="log"' in chat and 'aria-live="off"' in chat and 'aria-live="polite"' not in chat
    assert 'aria-live="polite"' in re.search(r'<div id="chat-live"[^>]*>', html)[0]
    requests = re.search(r'<div id="chat-requests"[^>]*>', html)[0]
    assert 'aria-live="polite"' in requests


def test_execution_detail_shares_the_focus_helper_with_other_views():
    context = (ASSETS / 'console-context.js').read_text(encoding='utf-8')
    assert re.search(r'import\s*\{[^}]*\bfocusById\b[^}]*\}\s*from\s*[\'"]\./console-dom\.js[\'"]', context)


def messages():
    source = (ASSETS / 'control-center.js').read_text(encoding='utf-8')
    block = source[source.index('const errors={'):]
    block = block[:block.index('\n\nconst ')]
    return dict(re.findall(r"^\s*([a-z_0-9]+):'((?:[^'\\]|\\.)*)'", block, re.M))


def test_the_three_budget_messages_are_exact_and_the_generic_budget_code_is_gone():
    found = messages()
    assert found['session_connections'] == 'Hay ocho conexiones ocupadas. Cierra una conexión propia disponible.'
    assert found['session_registry_full'] == ('Este proyecto ha alcanzado el límite de sesiones registradas. '
                                              'Consulta al operador.')
    assert found['turn_budget'] == ('Esta conversación ha alcanzado su límite de envíos. '
                                    'Abre otra sesión para el siguiente objetivo.')
    assert 'session_budget' not in found
    server = ''.join(path.read_text(encoding='utf-8') for path in (ROOT / 'skills/plugin-panel/scripts').glob('*.py'))
    assert "'session_budget'" not in server


def test_no_interface_text_uses_the_internal_words_common_port_or_core():
    for name in ('console-context.js', 'control-center.html', 'console-sessions.js', 'console-plans.js'):
        text = (ASSETS / name).read_text(encoding='utf-8')
        assert 'puerto común' not in text, name
        assert not re.search(r'\bcore\b', text, re.I), name
