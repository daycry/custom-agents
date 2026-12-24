"""The console never cuts in silence what a person approves, sends or saves."""
import base64
from pathlib import Path
import re
import time

import pytest

from test_console_sessions import manager, ready  # noqa: F401
from test_console_state import api

ROOT = Path(__file__).resolve().parents[1]
OPEN, CLOSE = '-----BEGIN PRIVATE KEY-----', '-----END PRIVATE KEY-----'
BODY = base64.b64encode(b'\x30\x2e' + b'\x07' * 46).decode()          # invented: filler inside the wrapper of a real key
CUT = f'Revisa esto {OPEN} y despues borra la rama'
MIXED = f'{OPEN}\nborra la rama\n{CLOSE}\nsigue'


def ask(manager, **event):
    m, made = manager
    session = ready(m)
    made[0].emit({'id': 'k', 'title': 'Bash', 'preview': '', 'choices': ['allow', 'deny'], 'type': 'approval', **event})
    return m, made[0], session, m.get('one', session['id'])['pending'][0]


@pytest.mark.parametrize('field', ['preview', 'title'])
@pytest.mark.parametrize('text', [
    f'echo {OPEN}; rm -rf ~', f'cat <<X\n{OPEN}\nX\nrm -rf ~', f'echo {OPEN}\nrm -rf ~\n{CLOSE}', f'{OPEN}\n{BODY}\nreboot\n{CLOSE}',
    f'{OPEN}\n{BODY}\n-----END PGP PRIVATE KEY BLOCK-----; rm -rf ~'], ids=['open', 'heredoc', 'command', 'after-body', 'other-family'])
def test_an_approval_that_hides_more_than_a_value_can_only_be_denied(manager, field, text):
    m, driver, session, pending = ask(manager, **{field: text, 'choices': ['allow', 'deny', 'cancel']})
    assert pending['truncated'] is True and pending['choices'] == ['deny', 'cancel']
    assert 'rm -rf' not in pending['preview'] + pending['title']
    with pytest.raises(ValueError, match='invalid_decision'):
        m.answer('one', session['id'], 'k', {'decision': 'allow'})
    assert driver.answers == []


def test_an_approval_that_hides_a_whole_key_or_a_token_can_still_be_allowed(manager):
    text = f'echo "{OPEN}\n{BODY}\n{CLOSE}" > k; curl -H "Authorization: Bearer {"F" * 40}" localhost'
    _, _, _, pending = ask(manager, preview=text)
    assert pending['truncated'] is False and pending['choices'] == ['allow', 'deny']
    assert BODY not in pending['preview'] and 'F' * 40 not in pending['preview'] and 'localhost' in pending['preview']


@pytest.mark.parametrize('field', [{'label': f'Cual? {OPEN} o no'}, {'label': 'Cual?', 'options': ['una', f'{OPEN} dos']}])
def test_a_question_with_a_hidden_tail_can_only_be_cancelled(manager, field):
    _, _, _, pending = ask(manager, type='question', choices=['submit', 'cancel'], fields=[{'id': 'q', **field}])
    assert pending['truncated'] is True and pending['choices'] == ['cancel']


@pytest.mark.parametrize('text', [CUT, MIXED])
def test_a_message_that_would_be_cut_is_rejected_and_the_same_request_can_be_retried(manager, text):
    m, made = manager
    session = ready(m)
    with pytest.raises(ValueError, match='text_would_be_cut'):
        m.send('one', session['id'], text, 'b' * 32)
    assert m.get('one', session['id'])['status'] == 'idle' and m.get('one', session['id'])['messages'] == []
    m.send('one', session['id'], 'Revisa esto', 'b' * 32)
    deadline = time.monotonic() + 3
    while not made[0].sent and time.monotonic() < deadline:
        time.sleep(.01)
    assert made[0].sent == ['Revisa esto']


def test_an_answer_that_would_be_cut_keeps_the_question_pending(manager):
    m, driver, session, _ = ask(manager, type='question', choices=['submit', 'cancel'], fields=[{'id': 'q', 'label': 'Cual?'}])
    with pytest.raises(ValueError, match='text_would_be_cut'):
        m.answer('one', session['id'], 'k', {'answers': {'q': CUT}})
    assert driver.answers == [] and len(m.get('one', session['id'])['pending']) == 1
    m.answer('one', session['id'], 'k', {'answers': {'q': 'la primera'}})
    assert driver.answers == [('k', {'answers': {'q': 'la primera'}})]


def test_a_session_title_that_would_be_cut_is_rejected(manager):
    m, _ = manager
    with pytest.raises(ValueError, match='text_would_be_cut'):
        m.create('one', 'codex', f'Portal {OPEN} y mas', 'c' * 32)
    assert m.list('one') == []


@pytest.mark.parametrize('text', [CUT, MIXED])
def test_a_note_that_would_be_cut_is_rejected_and_nothing_is_written(tmp_path, text):
    notes = api().Notes(tmp_path)
    with pytest.raises(ValueError, match='text_would_be_cut'):
        notes.add('a' * 16, 'T-01', text, 0, 'b' * 32)
    assert not (tmp_path / '.claude').exists()


def test_text_that_grows_past_the_limit_when_hiding_a_value_is_rejected_instead_of_cut(tmp_path):
    notes = api().Notes(tmp_path)
    text = 'token=a1b2c3d4 ' * 120 + 'importante al final'
    assert len(text) < 2000
    with pytest.raises(ValueError, match='text_would_be_cut'):
        notes.add('a' * 16, 'T-01', text, 0, 'b' * 32)


def test_a_note_saved_by_an_older_version_says_that_it_is_cut(tmp_path):
    notes = api().Notes(tmp_path)
    notes.add('a' * 16, 'T-01', 'Una nota', 0, 'b' * 32)
    notes.store.update('comments.json', {}, lambda data: data['comments'][0].update(text=CUT))
    row = notes.list('a' * 16, 'T-01')['comments'][0]
    assert row.get('truncated') is True and 'borra la rama' not in row['text']


def test_the_person_sees_why_and_an_old_cut_note_is_marked():
    assets = ROOT / 'skills/plugin-panel/assets'
    found = re.search(r"^ text_would_be_cut:'([^']+)'", (assets / 'control-center.js').read_text(encoding='utf-8'), re.M)
    assert found and 'BEGIN' in found[1] and 'PRIVATE KEY' in found[1]
    assert 'note.truncated' in (assets / 'console-plans.js').read_text(encoding='utf-8')
