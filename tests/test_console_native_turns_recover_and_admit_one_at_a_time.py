"""A native console turn recovers after a failure or a dead driver, and a session admits one turn at a time."""
import time
import threading

from test_console_sessions import manager, ready
from test_console_opencode import driver
import pytest


def test_failed_turn_allows_a_new_explicit_message(manager):
    m, made = manager
    session = ready(m)
    made[0].emit({'type': 'status', 'status': 'failed', 'error': 'native_turn_failed'})
    m.send('one', session['id'], 'Continue with a different approach.', 'b' * 32)
    deadline = time.monotonic() + 2
    while not made[0].sent and time.monotonic() < deadline:
        time.sleep(.01)
    assert made[0].sent == ['Continue with a different approach.']


def test_dead_driver_is_closed_and_detached_before_resuming(manager):
    m, made = manager
    session = ready(m)
    made[0].emit({'type': 'status', 'status': 'disconnected', 'error': 'native_closed'})
    deadline = time.monotonic() + 2
    while not m.get('one', session['id'])['can_resume'] and time.monotonic() < deadline:
        time.sleep(.01)
    assert made[0].closed
    assert m.get('one', session['id'])['can_resume']
    assert m._connection_count() == 0
    made[0].emit({'type': 'status', 'status': 'running'})
    assert m.get('one', session['id'])['status'] == 'disconnected'


def test_verified_idle_poll_recovers_after_transient_monitor_failure(tmp_path):
    d, client, events = driver(tmp_path)
    try:
        d.start()
        d.refresh()
        assert events[-1]['status'] == 'idle'
        assert not d.inflight
    finally:
        d.close()


def test_idle_poll_cannot_release_a_message_waiting_for_driver_admission(manager, monkeypatch):
    m, made = manager; session = ready(m)
    entered = threading.Event(); release = threading.Event()
    def blocked(text):
        entered.set(); release.wait(timeout=10)
    monkeypatch.setattr(made[0], 'send', blocked)
    try:
        m.send('one', session['id'], 'First explicit message.', 'c' * 32)
        assert entered.wait(timeout=5)
        made[0].emit({'type': 'status', 'status': 'idle', 'source': 'poll'})
        with pytest.raises(ValueError, match='session_busy'):
            m.send('one', session['id'], 'Second explicit message.', 'd' * 32)
    finally:
        release.set()


def test_opencode_rejects_a_second_turn_until_the_first_finishes(tmp_path):
    d, client, events = driver(tmp_path)
    try:
        d.start(); d.send('First message.')
        with pytest.raises(ValueError, match='native_busy'):
            d.send('Second message.')
        assert len([row for row in client.calls if row[1].endswith('/prompt')]) == 1
    finally:
        d.close()
