"""The console never cuts in silence what a person sends or saves. What is approved: test_console_shows_the_exact_text_before_allowing.py"""
import base64
import json
from pathlib import Path
import re
import threading
import time
from types import SimpleNamespace

import pytest

from test_console_sessions import load, manager, ready  # noqa: F401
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
    m, driver, session, shown = ask(manager, type='question', choices=['submit', 'cancel'], fields=[{'id': 'q', 'label': 'Cual?'}])
    with pytest.raises(ValueError, match='text_would_be_cut'):
        m.answer('one', session['id'], 'k', {'answers': {'q': CUT}}, shown['version'])
    assert driver.answers == [] and len(m.get('one', session['id'])['pending']) == 1
    m.answer('one', session['id'], 'k', {'answers': {'q': 'la primera'}}, shown['version'])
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


def test_the_card_shows_the_reason_that_the_request_carries():
    assert 'request.reason' in (ROOT / 'skills/plugin-panel/assets/console-sessions.js').read_text(encoding='utf-8')


@pytest.mark.parametrize('action', ['send', 'answer', 'create', 'approval'])
def test_a_slow_check_does_not_hold_the_session_lock(manager, monkeypatch, action):
    m, driver, session, shown = ask(manager, type='question', choices=['submit', 'cancel'], fields=[{'id': 'q', 'label': 'Cual?'}])
    common = m.emit.__globals__['C']
    entered, release, listed = threading.Event(), threading.Event(), threading.Event()
    real = common.bundled('redact.py')

    def slow(*args):
        entered.set()
        release.wait(timeout=3)
        return real.revisar(*args)

    def slow_values(value):
        entered.set()
        release.wait(timeout=3)
        return real.redactar_valores(value)
    monkeypatch.setattr(common, 'bundled', lambda _: SimpleNamespace(revisar=slow, redactar_valores=slow_values, anonimizar=real.anonimizar, redactar=real.redactar, visible=real.visible))
    calls = {'send': lambda: m.send('one', session['id'], 'hola', 'b' * 32), 'create': lambda: m.create('one', 'codex', 'Otra', 'c' * 32),
             'answer': lambda: m.answer('one', session['id'], 'k', {'answers': {'q': 'una'}}, shown['version']),
             'approval': lambda: driver.emit({'type': 'approval', 'id': 'z', 'title': 'Bash', 'preview': {'command': 'ls'}, 'choices': ['allow']})}

    def run():
        try:
            calls[action]()
        except ValueError:
            pass                                       # a session that waits for an answer does not take a message
    worker = threading.Thread(target=run)
    reader = threading.Thread(target=lambda: (m.list('two'), listed.set()))
    try:
        worker.start()
        assert entered.wait(timeout=2)
        reader.start()
        assert listed.wait(timeout=1), 'checking one text blocked another project'
    finally:
        release.set()
        worker.join(timeout=5)
        reader.join(timeout=5)
