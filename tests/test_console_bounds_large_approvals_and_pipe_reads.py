"""The console bounds what it reads: an oversized approval is cut before scrubbing, and a pipe is read in buffer fills."""
import io
import sys
from types import SimpleNamespace

from test_console_sessions import manager, ready, load


def test_oversized_approval_is_not_scrubbed_under_the_session_lock(manager, monkeypatch):
    m, made = manager
    session = ready(m)
    mod = sys.modules.get(type(m).__module__)
    common = m.emit.__globals__['C']
    real = common.scrub
    sizes = []
    def scrub(text, *args, **kwargs):
        sizes.append(len(text))
        assert len(text) <= 2001, 'An unbounded approval entered the scrubber.'
        return real(text, *args, **kwargs)
    monkeypatch.setattr(common, 'scrub', scrub)
    made[0].emit({'type': 'approval', 'id': 'large', 'title': 'Inspect request',
                  'preview': 'X' * 500000, 'choices': ['allow', 'deny']})
    pending = m.get('one', session['id'])['pending'][0]
    assert pending['truncated'] and pending['choices'] == ['deny']


def test_pipe_reader_uses_bounded_buffer_fills(tmp_path):
    mod = load('console_transport.py')
    payload = b'{"text":"' + b'X' * 65536 + b'"}\n'
    class Raw(io.RawIOBase):
        def __init__(self):
            super().__init__(); self.buffer = io.BytesIO(payload); self.calls = 0
        def readable(self): return True
        def readinto(self, target):
            self.calls += 1
            return self.buffer.readinto(target)
    raw = Raw(); rows = []
    process = mod.LineProcess([sys.executable], tmp_path, rows.append, lambda _: None)
    process.process = SimpleNamespace(stdout=raw)
    process._fail = lambda _: setattr(process, 'closing', True)
    process._read()
    assert len(rows) == 1 and len(rows[0]['text']) == 65536
    assert raw.calls < 32, 'The pipe performs approximately one raw read per byte.'
