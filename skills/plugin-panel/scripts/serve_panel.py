"""Loopback transport of the served panel and of the plan review (T-29: the public projection lives in panel_data)."""
from datetime import datetime, timezone
import hashlib
import hmac
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn
import importlib.util
import json
import os
from pathlib import Path
import re
import secrets
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
MAX_SCAN = 128
MAX_INITIATIVES = 64
MAX_REQUEST_BYTES = 4096
BODY_TIMEOUT = 3
REVIEW_READ_TIMEOUT = 2.5  # review-summary/current: + the owner's 0.25 s grace stays well under the client's 4 s abort
MAX_REVIEW_REQUEST_BYTES = 16 * 1024
MAX_REVIEW_RESPONSE_BYTES = 512 * 1024
MAX_REVIEW_IDS = 128
REVIEW_BATCH = 64  # plan-review.MAX_RECORDS: `summarize_reviews` refuses more initiatives per call
REVIEW_OPEN_GATE = 'requested-review'  # the only gate the browser can open; `plan-ok` belongs to the orchestrator
TOO_MANY_REVIEWS = 'demasiadas revisiones abiertas en este proceso'


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError('bundled helper unavailable')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_shared(filename):
    return _load('panel_service_' + filename.replace('-', '_'), HERE.parents[2] / 'agent-kits/shared' / filename)


def _load_builder():
    return _load('panel_service_builder', HERE / 'build_panel.py')


# Public projection (single scrubber, bounded bodies, progress, activity) and the data routes: panel_data (T-29).
D = _load('panel_service_data_public', HERE / 'panel_data.py')
_encoded, MAX_RESPONSE_BYTES, CACHE_MAX_AGE = D._encoded, D.MAX_RESPONSE_BYTES, D.CACHE_MAX_AGE
_INITIATIVE_FOLDER = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9]+(?:-[a-z0-9]+)*')   # names a plan review accepts

PLAN_PAGE = re.compile(r'plan-[a-f0-9]{16}\.html')
PLAN_API = re.compile(r'api/plan-([a-f0-9]{16})')
TAREA_API = re.compile(r'api/plan-([a-f0-9]{16})-(T-\d{1,4})')
REVIEW_OPEN_API = re.compile(r'api/review-open/([a-f0-9]{16})')
REVIEW_CURRENT_API = re.compile(r'api/review-current/([a-f0-9]{16})')
ACTIVIDAD_RUN_API = re.compile(r'api/actividad-run-([a-f0-9]{16})')
ASSET_TYPES = {'.css': 'text/css; charset=utf-8', '.js': 'text/javascript; charset=utf-8',
               '.json': 'application/json; charset=utf-8', '.md': 'text/markdown; charset=utf-8'}


def _load_data():
    return _load('panel_service_data', HERE / 'panel_data.py')


def _load_review():
    return _load_shared('plan-review.py')


def _review_failure(reason='reader_unavailable'):
    return {'schema_version': 1, 'status': 'unavailable', 'reason': reason, 'review': None}


def _review_code(result):
    if result.get('status') in ('version_changed', 'conflict'):
        return 409
    reason = result.get('reason') or ''
    if reason in ('invalid_input', 'invalid_comments', 'comments_required', 'invalid_version'):
        return 400
    if reason.endswith('_budget'):
        return 413
    return 200 if result.get('status') in ('ok', 'waiting') else 503


def _version_shape(version):
    return (type(version) is dict and set(version) == {'raw_sha256', 'view_sha256', 'view_version'}
            and version['view_version'] == 'plan-text-v1'
            and all(type(version[key]) is str and re.fullmatch('[a-f0-9]{64}', version[key]) is not None
                    for key in ('raw_sha256', 'view_sha256')))


def _served_review(result, scrub):
    """What the browser gets. `exact` stays true only if this panel hides or cuts nothing on top of the owner's view."""
    served = D._scrubbed(result, scrub)
    review = served.get('review')
    if type(review) is dict and review.get('exact') is True and 'sections' in review:
        review['exact'] = review['sections'] == result['review']['sections']
    return served


def _review_payload_error(operation, payload, review_id):
    """Validate transport shapes; the owner checks section membership and CAS."""
    if type(payload) is not dict:
        return 400
    if operation == 'refresh':
        return None if set(payload) == {'review_id'} and payload['review_id'] == review_id else 400
    if operation == 'original':
        return None if set(payload) == {'version'} and _version_shape(payload['version']) else 400
    fields = {'version', 'comments', 'expected_revision'}
    if operation == 'submit':
        if 'receipt' in payload:
            fields.add('receipt')
            if type(payload['receipt']) is not str or re.fullmatch('[a-f0-9]{64}', payload['receipt']) is None:
                return 400
        fields.add('choice')
        if payload.get('choice') not in ('approve', 'request_changes'):
            return 400
    if set(payload) != fields or type(payload['expected_revision']) is not int or payload['expected_revision'] < 0:
        return 400
    if not _version_shape(payload['version']):
        return 400
    comments = payload['comments']
    if type(comments) is not list:
        return 400
    if len(comments) > 20:
        return 413
    identities = set(); total = 0
    for row in comments:
        if type(row) is not dict or set(row) != {'comment_id', 'section_id', 'text'}:
            return 400
        if (type(row['comment_id']) is not str or re.fullmatch('[A-Za-z0-9_-]{1,64}', row['comment_id']) is None
                or row['comment_id'] in identities or type(row['section_id']) is not str
                or re.fullmatch('[a-f0-9]{64}', row['section_id']) is None
                or type(row['text']) is not str):
            return 400
        if len(row['text']) > 2000:
            return 413
        identities.add(row['comment_id'])
        try: total += len(row['text'].encode('utf8'))
        except UnicodeError: return 400
    return None if total <= 10 * 1024 else 413


def review_initiatives(project):
    """`{id16: 'docs/roadmap/<carpeta>'}` of the initiatives with a plan: the only paths the browser can name
    (by id, never by path). Folders that are not valid initiatives, have no `improvement-plan.md` (listed, never
    read) or collide in id16 (both leave) are out. Never loads the review owner."""
    try:
        reader = _load_shared('local-read.py')
        # fix2 (A-I1): the MAX_SCAN newest folders by name, not the first ones the file system returns
        listing = reader.list_names(project, 'docs/roadmap', max_entries=MAX_SCAN, newest_first=True)
        if listing['status'] not in ('ok', 'incomplete'):
            return {}
        found, collided = {}, set()
        for folder in listing['names']:
            if len(folder) > 160 or _INITIATIVE_FOLDER.fullmatch(folder) is None:
                continue
            inner = reader.list_names(project, 'docs/roadmap/' + folder, max_entries=MAX_SCAN)
            if inner['status'] not in ('ok', 'incomplete') or 'improvement-plan.md' not in inner['names']:
                continue
            ident = hashlib.sha256(folder.encode('utf8')).hexdigest()[:16]
            if ident in found:
                collided.add(ident)
            found[ident] = 'docs/roadmap/' + folder
        return {i: path for i, path in sorted(found.items()) if i not in collided}
    except Exception:
        return {}


def _review_summary_failure(reason='reader_unavailable'):
    return {'schema_version': 1, 'status': 'unavailable', 'reason': reason, 'complete': False,
            'observed_at': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
            'initiatives': [], 'omitted': 0, 'approval_granted': False}


class PanelServer(D.RutasDatos, ThreadingMixIn, HTTPServer):
    """Bounded threads (review attempt 1 of phase 3, A4): at most `MAX_WORKERS` requests at once, so a
    slow read (a large plan, activity) no longer holds the others; the accept loop waits for a free
    worker. POSTs and the review routes keep running one at a time under `escritura`: their owners
    write state. Caches are guarded by their own locks (progress, portfolio, memory) or are plain dict
    updates. A stalled socket expires in three seconds."""
    request_queue_size = 8
    daemon_threads = True
    block_on_close = False
    MAX_WORKERS = 4

    def process_request(self, request, client_address):
        self._workers.acquire()
        try:
            super().process_request(request, client_address)
        except BaseException:
            self._workers.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._workers.release()

    def get_request(self):
        socket, address = super().get_request()
        socket.settimeout(3)
        return socket, address

    def handle_error(self, request, client_address):
        # No request targets, capability or project paths enter access/error logs.
        pass

    def plan_page(self, route):
        """`plan-<id16>.html`: the page rendered at startup or, for a plan created afterwards, rendered once from the
        same template when its id resolves to a current roadmap folder with tasks or a plan (H-20). `None` -> 404."""
        page = self.plan_pages.get(route)
        if page is not None or not PLAN_PAGE.fullmatch(route) or len(self.plan_pages) >= MAX_SCAN + MAX_INITIATIVES:
            return page
        ident = route[len('plan-'):-len('.html')]
        if D.plan_page_path(self.project, ident) is None:
            return None
        # Review attempt 2 of phase 3 (7): with bounded threads two new plans may arrive at once; the
        # read-modify-write of `plan_ids` (and the page cache) runs under one lock so no id is lost.
        with self._planes_lock:
            page = self.plan_pages.get(route)
            if page is None:
                page = self.render_plan_page(ident)
                self.plan_pages[route] = page
            self.plan_ids = self.plan_ids | {ident}   # its `api/plan-<id16>` now answers too
        return page

    @staticmethod
    def _datos():
        return _load_data()   # the projection owner the data routes read

    @property
    def review_ids(self):
        """Registered review ids (a copy; the registry is the authority)."""
        return set(self.review_registry)

    def owner(self):
        if self.review_owner is None:
            self.review_owner = _load_review()
        return self.review_owner

    def review(self, operation, review_id, payload, deadline):
        """Only the common owner reads or changes durable review state."""
        touched = None   # initiative whose state the owner may have changed, whatever the response ends up being
        try:
            if time.monotonic() >= deadline:
                raise TimeoutError
            entry = self.review_registry[review_id]
            helper = self.owner()
            if operation not in ('view', 'status', 'original'):
                touched = entry['initiative']
            args = {'state_root': self.review_state_root, 'deadline': deadline}
            if operation == 'refresh':
                result = helper.open_review(self.project, entry['initiative'],
                    gate_key=entry['gate_key'], consumer=entry['consumer'], **args)
            elif operation in ('view', 'status'):
                function = helper.get_view if operation == 'view' else helper.get_status
                result = function(self.project, review_id, **args)
            elif operation == 'original':   # asked for on purpose: the exact text, neither scrubbed nor kept
                result = helper.get_original(self.project, review_id, payload['version'], **args)
            else:
                call_args = (self.project, review_id, payload['version'])
                if operation == 'comments':
                    result = helper.save_comments(*call_args, payload['comments'],
                        expected_revision=payload['expected_revision'], **args)
                else:
                    if payload['choice'] == 'approve':
                        view = _served_review(helper.get_view(self.project, review_id, **args), self.scrub).get('review')
                        args.update(receipt=payload.get('receipt'), must_show=type(view) is not dict or view.get('exact') is not True)
                    result = helper.submit_decision(*call_args, payload['choice'], payload['comments'],
                        expected_revision=payload['expected_revision'], **args)
            body = _encoded(result if operation == 'original' else _served_review(result, self.scrub))
            if time.monotonic() >= deadline:
                raise TimeoutError
            if len(body) > MAX_REVIEW_RESPONSE_BYTES:
                return 413, _encoded(_review_failure('response_budget'))
            if operation == 'refresh':
                self.register_review(result, entry['initiative'], entry['gate_key'], entry['consumer'], entry['escritura'])
            return _review_code(result), body
        except Exception:
            return 503, _encoded(_review_failure())
        finally:
            if touched is not None:   # a timeout or a 413 after the owner wrote must not leave a stale summary or current
                self._forget_review_cache(touched)

    def _forget_review_cache(self, initiative):
        """An operation that changes review state (open, refresh, comments, submit) must show at once in
        `review-current` of THAT initiative and in `review-summary`; the other initiatives keep their cache."""
        self._review_summary = None
        for ident in [i for i, path in (self._review_map or {}).items() if path == initiative]:
            self._review_current.pop(ident, None); self._review_current_at.pop(ident, None)

    def register_review(self, result, initiative, gate_key, consumer=None, escritura=None):
        """Register a review id taken from an OWNER response (never from a request body). An id that is already
        registered keeps its entry; at the cap new ids are left out instead of evicting."""
        review = result.get('review') if type(result) is dict else None
        if not (type(result) is dict and result.get('status') in ('ok', 'waiting') and type(review) is dict
                and type(review.get('review_id')) is str
                and re.fullmatch('[a-f0-9]{64}', review['review_id']) is not None):
            return ''
        rid = review['review_id']
        if rid not in self.review_registry:
            writable = gate_key == REVIEW_OPEN_GATE if escritura is None else escritura
            if len(self.review_registry) >= MAX_REVIEW_IDS:
                # An initiative that already has an id at the cap replaces it (same gate: a new plan version makes
                # the old review obsolete); an initiative with none is left out instead of evicting another's. An entry
                # with write access (the orchestrator's) is never displaced by one without it.
                old = next((k for k, e in self.review_registry.items()
                            if e['initiative'] == initiative and e['gate_key'] == gate_key
                            and (writable or not e['escritura'])), None)
                if old is None:
                    return ''
                del self.review_registry[old]
            self.review_registry[rid] = {'initiative': initiative, 'gate_key': gate_key, 'consumer': consumer,
                'escritura': writable}
        return rid

    def review_paths(self):
        """`id16 -> initiative path`, refreshed every 5 s (the portfolio cache cadence)."""
        now = time.monotonic()
        if self._review_map is None or now - self._review_map_at >= 5:
            self._review_map, self._review_map_at = review_initiatives(self.project), now
        return self._review_map

    def review_summary(self):
        """`api/review-summary`: the owner's read-only summary keyed by id16 (no paths, no review ids), 5 s cache."""
        now = time.monotonic()
        if self._review_summary is not None and now - self._review_summary_at < 5:
            return self._review_summary
        firma = self._review_firma()
        if (self._review_summary is not None and firma == self._review_summary_firma
                and now - self._review_summary_built < CACHE_MAX_AGE):
            self._review_summary_at = now  # nothing changed since the last read: the poll (10 s) costs no owner call
            return self._review_summary
        try:
            paths = self.review_paths()
            ids = {path: ident for ident, path in paths.items()}
            deadline = time.monotonic() + REVIEW_READ_TIMEOUT
            data = self._summarize(list(paths.values()), deadline)
            rows = []
            for row in data.get('initiatives', []):
                ident = ids.get(row.get('initiative'))
                if ident is not None:
                    rows.append({'initiative_id': ident,
                                 **{k: v for k, v in row.items() if k not in ('initiative', 'review_id')}})
            data = {**data, 'initiatives': rows}
            body = _encoded(data)
            while len(body) > MAX_RESPONSE_BYTES and rows:
                rows.pop(); data['omitted'] = data.get('omitted', 0) + 1
                data['status'] = 'partial'; data['complete'] = False
                body = _encoded(data)
        except Exception:
            body = _encoded(_review_summary_failure())
            firma = None
        self._review_summary, self._review_summary_at = body, now
        self._review_summary_built, self._review_summary_firma = now, firma
        return body

    def _summarize(self, initiatives, deadline):
        """The owner's summary, asked in batches of `REVIEW_BATCH` (it refuses more initiatives per call than its
        record budget): a project with more plans than that keeps every row instead of answering `invalid_input`.
        A batch that fails is counted in `omitted` and makes the answer `partial`; if none succeeds, the first failure."""
        owner = self.owner()
        batches = [initiatives[i:i + REVIEW_BATCH] for i in range(0, len(initiatives), REVIEW_BATCH)] or [[]]
        results = [owner.summarize_reviews(self.project, batch, state_root=self.review_state_root, deadline=deadline)
                   for batch in batches]
        if len(results) == 1:
            return results[0]
        good = [(r, b) for r, b in zip(results, batches) if r.get('status') in ('ok', 'partial')]
        if not good:
            return results[0]
        merged = dict(good[0][0])
        merged['initiatives'] = [row for r, _ in good for row in r.get('initiatives', [])]
        merged['omitted'] = (sum(r.get('omitted', 0) for r, _ in good)
                             + sum(len(b) for r, b in zip(results, batches) if r.get('status') not in ('ok', 'partial')))
        merged['complete'] = all(r.get('complete') is True for r in results)
        merged['status'] = 'ok' if merged['complete'] else 'partial'
        merged['reason'] = None if merged['complete'] else next(
            (r.get('reason') for r in results if r.get('reason')), 'deadline_expired')
        return merged

    def _review_firma(self):
        """Cheap signature of what the owner reads for the summary: every file of the review state folder and the plan
        of each mappable initiative (name, mtime, size). Equal signatures = nothing to re-read. Unreadable -> a value
        that never equals another, so an error is never served from cache."""
        def stat(path):
            try:
                info = os.stat(path)
            except OSError:
                return None
            return (info.st_mtime_ns, info.st_size)
        try:
            root = Path(self.review_state_root)
            records = []
            if root.is_dir():
                with os.scandir(root) as it:
                    records = sorted((e.name, stat(e.path)) for e in it)
            plans = [(path, stat(Path(self.project) / path / 'improvement-plan.md'))
                     for path in sorted(self.review_paths().values())]
            return (stat(root), tuple(records), tuple(plans))
        except Exception:
            return object()

    def _current_failure(self, ident, reason, estado='no_disponible', **extra):
        return _encoded({'schema_version': 1, 'status': 'unavailable', 'reason': reason, 'initiative_id': ident,
                         'review_id': None, 'estado': estado, 'escritura': False, **extra})

    def review_current(self, ident):
        """`api/review-current/<id16>`: registers the main review id of ONE initiative for the browser. A
        `requested-review` review gets write access; any other gate (`plan-ok` of another process) is read-only."""
        initiative = self.review_paths().get(ident)
        if initiative is None:
            if ident in self.plan_ids:  # a plan the panel lists but cannot review (folder name, id collision)
                return self._current_failure(ident, 'not_reviewable')
            return None
        now = time.monotonic()
        hit = self._review_current.get(ident)
        if hit is not None and now - self._review_current_at.get(ident, 0) < 5:
            return hit[2]
        firma = self._review_firma()
        if hit is not None and hit[0] == firma and now - hit[1] < CACHE_MAX_AGE:
            self._review_current_at[ident] = now
            return hit[2]
        body = self._review_current_body(ident, initiative)
        if body is not None and json.loads(body).get('status') == 'ok':
            self._review_current[ident] = (firma, now, body)
            self._review_current_at[ident] = now
        else:
            self._review_current.pop(ident, None)
            body = body or self._current_failure(ident, 'reader_unavailable')
        return body

    def _review_current_body(self, ident, initiative):
        try:
            data = self.owner().summarize_reviews(self.project, [initiative], state_root=self.review_state_root,
                                                  deadline=time.monotonic() + REVIEW_READ_TIMEOUT)
            row = (data.get('initiatives') or [None])[0]
            if row is None or data.get('status') not in ('ok', 'partial'):
                return self._current_failure(ident, data.get('reason') or 'reader_unavailable')
            rid, entry = row.get('review_id'), None
            if type(rid) is str:
                self.register_review({'status': 'ok', 'review': {'review_id': rid}}, initiative, row['gate_key'])
                entry = self.review_registry.get(rid)
                if entry is None:
                    return self._current_failure(ident, 'too_many_reviews', row['estado'], message=TOO_MANY_REVIEWS)
            return _encoded({'schema_version': 1, 'status': 'ok', 'reason': None, 'initiative_id': ident,
                'review_id': rid, 'estado': row['estado'], 'version_ordinal': row['version_ordinal'],
                'gate_key': row['gate_key'], 'escritura': bool(entry and entry['escritura'])})
        except Exception:
            return self._current_failure(ident, 'reader_unavailable')

    def review_open(self, ident, deadline):
        """`POST api/review-open/<id16>` (the id is already known to be in the map): opens with the literal gate."""
        initiative = self.review_paths().get(ident)
        if initiative is None:  # the folder left the map between the route check and here
            return 404, _encoded(_review_failure('initiative_unavailable'))
        full = {'schema_version': 1, 'status': 'unavailable', 'reason': 'too_many_reviews',
                'message': TOO_MANY_REVIEWS, 'initiative_id': ident, 'review_id': None}
        if len(self.review_registry) >= MAX_REVIEW_IDS and not any(
                e['initiative'] == initiative and e['gate_key'] == REVIEW_OPEN_GATE for e in self.review_registry.values()):
            return 429, _encoded(full)
        try:
            if time.monotonic() >= deadline:
                raise TimeoutError
            result = self.owner().open_review(self.project, initiative, state_root=self.review_state_root,
                gate_key=REVIEW_OPEN_GATE, consumer=None, deadline=deadline)
            if time.monotonic() >= deadline:
                raise TimeoutError
            rid = self.register_review(result, initiative, REVIEW_OPEN_GATE, None, True)
            self._forget_review_cache(initiative)
            if not rid and result.get('status') in ('ok', 'waiting'):
                return 429, _encoded(full)
            reason = result.get('reason')
            return _review_code(result), _encoded({'schema_version': 1, 'status': result.get('status'),
                'reason': reason if type(reason) is str else None, 'initiative_id': ident,
                'review_id': rid or None, 'escritura': bool(rid)})
        except Exception:
            return 503, _encoded(_review_failure())


class PanelHandler(BaseHTTPRequestHandler):
    server_version = 'CustomAgentsPanel'
    sys_version = ''

    def log_message(self, format, *args):
        pass

    def _reply(self, code, body=b'Panel request unavailable.', content_type='text/plain; charset=utf-8'):
        self.send_response(code)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', self.server.csp)
        self.send_header('Connection', 'close')
        self.end_headers(); self.close_connection = True
        if self.command != 'HEAD':
            self.wfile.write(body)

    def send_error(self, code, message=None, explain=None):
        self._reply(code)

    def _allowed(self, *, body=False):
        origin = f'http://127.0.0.1:{self.server.server_port}'
        if self.headers.get_all('Host') != [origin.removeprefix('http://')]:
            self._reply(403); return False
        supplied = self.headers.get_all('Origin')
        if supplied is not None and supplied != [origin]:
            self._reply(403); return False
        sites = self.headers.get_all('Sec-Fetch-Site')
        if sites is not None and (len(sites) != 1 or sites[0] not in ('same-origin', 'none')):
            self._reply(403); return False
        if self.headers.get_all('Transfer-Encoding') is not None:
            self._reply(400); return False
        lengths = self.headers.get_all('Content-Length')
        if not body and lengths is not None and lengths != ['0']:
            self._reply(400); return False
        return True

    def _route(self):
        if not self.path.startswith('/') or any(c in self.path for c in ('?', '%', '\\', '#')):
            return None
        parts = self.path.split('/')
        if (len(parts) < 3 or re.fullmatch(r'[A-Za-z0-9_-]{43}', parts[1]) is None
                or not hmac.compare_digest(parts[1], self.server.capability)):
            return None
        return '/'.join(parts[2:])

    def _review_route(self, route, operations, *, write=False):
        if not route or not self.server.review_enabled:
            return None
        match = re.fullmatch(r'api/review/([a-f0-9]{64})/([a-z]+)', route)
        entry = self.server.review_registry.get(match[1]) if match else None
        if entry is not None and match[2] in operations and (entry['escritura'] or not write):
            return match[1], match[2]  # a read-only review (`plan-ok` of another process) has no write route
        return None

    def do_GET(self):
        deadline = time.monotonic() + BODY_TIMEOUT
        if not self._allowed():return
        route = self._route()
        if route == '':
            route = 'index.html'
        if route is None:
            self._reply(404)
        elif route in self.server.pages:
            self._reply(200, self.server.pages[route], 'text/html; charset=utf-8')
        elif PLAN_PAGE.fullmatch(route) and self.server.plan_page(route) is not None:
            self._reply(200, self.server.plan_page(route), 'text/html; charset=utf-8')
        elif route in self.server.assets:
            self._reply(200, self.server.assets[route][0], self.server.assets[route][1])
        elif route == 'api/progress':
            self._reply(200, self.server.snapshot(), 'application/json; charset=utf-8')
        elif route == 'api/cartera':
            self._reply(200, self.server.cartera(), 'application/json; charset=utf-8')
        elif (plan := PLAN_API.fullmatch(route)) is not None or (tarea := TAREA_API.fullmatch(route)) is not None:
            body = self.server.plan(plan[1]) if plan is not None else self.server.tarea(tarea[1], tarea[2])
            if body is None:
                self._reply(404)
            else:
                self._reply(200, body, 'application/json; charset=utf-8')
        elif route == 'api/memoria':
            self._reply(200, self.server.memoria_panel(), 'application/json; charset=utf-8')
        elif route == 'api/activity':
            self._reply(200, self.server.activity(), 'application/json; charset=utf-8')
        elif route == 'api/actividad-runs':
            self._reply(200, self.server.actividad_runs(), 'application/json; charset=utf-8')
        elif (run := ACTIVIDAD_RUN_API.fullmatch(route)) is not None:
            body = self.server.actividad_run(run[1])
            if body is None:
                self._reply(404)
            else:
                self._reply(200, body, 'application/json; charset=utf-8')
        elif self.server.review_scope is not None and route == 'api/review-summary':
            with self.server.escritura:
                body = self.server.review_summary()
            self._reply(200, body, 'application/json; charset=utf-8')
        elif self.server.review_scope is not None and (current := REVIEW_CURRENT_API.fullmatch(route)) is not None:
            with self.server.escritura:
                body = self.server.review_current(current[1])
            if body is None:
                self._reply(404)
            else:
                self._reply(200, body, 'application/json; charset=utf-8')
        elif (review := self._review_route(route, ('view', 'status'))) is not None:
            with self.server.escritura:
                code, body = self.server.review(review[1], review[0], None, deadline)
            self._reply(code, body, 'application/json; charset=utf-8')
        else:
            self._reply(404)

    do_HEAD = do_GET

    def do_POST(self):
        with self.server.escritura:   # writers stay serialized (A4)
            self._do_post()

    def _do_post(self):
        deadline = time.monotonic() + BODY_TIMEOUT
        if not self._allowed(body=True): return
        route = self._route()
        if route is None:
            self._reply(404); return
        review = self._review_route(route, ('comments', 'submit', 'refresh', 'original'), write=True)
        opening = REVIEW_OPEN_API.fullmatch(route) if self.server.review_scope is not None else None
        if opening is not None and opening[1] not in self.server.review_paths():
            self._reply(404); return  # unknown initiative: before the body and before loading the owner
        if route != 'api/memory' and review is None and opening is None:
            self._reply(405); return
        lengths = self.headers.get_all('Content-Length')
        if lengths is None or len(lengths) != 1 or re.fullmatch(r'[0-9]{1,8}', lengths[0]) is None:
            self._reply(400); return
        size = int(lengths[0])
        if size > (MAX_REVIEW_REQUEST_BYTES if review or opening else MAX_REQUEST_BYTES):
            self._reply(413); return
        if size == 0:
            self._reply(400); return
        types = self.headers.get_all('Content-Type')
        if types is None or len(types) != 1 or re.fullmatch(r'application/json(?:\s*;\s*charset=utf-8)?', types[0], re.I) is None:
            self._reply(415); return
        chunks = []; remaining = size
        try:
            while remaining:
                timeout = deadline - time.monotonic()
                if timeout <= 0: raise TimeoutError
                self.connection.settimeout(timeout)
                chunk = self.rfile.read1(remaining)
                if not chunk: raise ValueError('incomplete body')
                chunks.append(chunk); remaining -= len(chunk)
            if time.monotonic() > deadline: raise TimeoutError
            def unique(pairs):
                value = {}
                for key, item in pairs:
                    if key in value: raise ValueError('duplicate field')
                    value[key] = item
                return value
            def constant(value): raise ValueError('nonfinite number')
            payload = json.loads(b''.join(chunks).decode('utf8'), object_pairs_hook=unique, parse_constant=constant)
        except (OSError, ValueError, RecursionError):
            self._reply(400); return
        if opening is not None:
            if type(payload) is not dict or set(payload) != {'initiative_id'} or payload['initiative_id'] != opening[1]:
                self._reply(400); return
            code, body = self.server.review_open(opening[1], deadline)
            self._reply(code, body, 'application/json; charset=utf-8'); return
        if review is not None:
            error = _review_payload_error(review[1], payload, review[0])
            if error is not None:
                self._reply(error); return
            code, body = self.server.review(review[1], review[0], payload, deadline)
            self._reply(code, body, 'application/json; charset=utf-8'); return
        if type(payload) is not dict or set(payload) - {'operation', 'text', 'id', 'area', 'tipo', 'limit'}:
            self._reply(400); return
        code, body = self.server.memory(payload)
        self._reply(code, body, 'application/json; charset=utf-8' if code == 200 else 'text/plain; charset=utf-8')

    def _reject_method(self):
        self._reply(405)

    do_PUT = _reject_method
    do_DELETE = _reject_method
    do_PATCH = _reject_method
    do_OPTIONS = _reject_method


def create_server(project, inventory, *, port=0, review_selection=None, review_scope=None, scrub=None):
    """Return an owned stoppable HTTPServer; start only at the caller's request."""
    if type(port) is not int or not 0 <= port <= 65535:
        raise ValueError('invalid panel port')
    if review_selection is not None and (type(review_selection) is not dict
            or set(review_selection) - {'initiative', 'state_root', 'gate_key', 'consumer'}
            or not {'initiative', 'state_root'} <= set(review_selection)):
        raise ValueError('invalid review selection')
    if review_scope is not None and (type(review_scope) is not dict or set(review_scope) != {'state_root'}
            or (review_selection is not None and str(review_selection['state_root']) != str(review_scope['state_root']))):
        raise ValueError('invalid review scope')
    builder = _load_builder()
    pages = builder._load_pages()
    # Allowlisted assets: read once here; the disk is never touched per request.
    files, chart_ok, warnings = pages.cargar_assets('servido', review=review_selection is not None or review_scope is not None)
    nonce = secrets.token_urlsafe(24)
    server = PanelServer(('127.0.0.1', port), PanelHandler)
    try:
        server.project = project
        server.scrub = scrub
        server.review_selection = dict(review_selection) if review_selection is not None else None
        server.review_scope = dict(review_scope) if review_scope is not None else None
        server.review_enabled = review_selection is not None or review_scope is not None
        server.review_state_root = (review_selection or review_scope or {}).get('state_root')
        server.review_registry = {}; server.review_owner = None
        server._review_map = None; server._review_map_at = 0
        server._review_summary = None; server._review_summary_at = 0
        server._review_summary_built = 0; server._review_summary_firma = None
        server._review_current = {}; server._review_current_at = {}
        server.firma_fallos = 0
        review_id = ''
        if review_selection is not None:
            try:
                server.review_owner = _load_review()
                deadline = time.monotonic() + BODY_TIMEOUT
                opened = server.review_owner.open_review(project, review_selection['initiative'],
                    state_root=review_selection['state_root'], gate_key=review_selection.get('gate_key', 'requested-review'),
                    consumer=review_selection.get('consumer'), deadline=deadline)
                if time.monotonic() < deadline and len(_encoded(opened)) <= MAX_REVIEW_RESPONSE_BYTES:
                    review_id = server.register_review(opened, review_selection['initiative'],
                        review_selection.get('gate_key', REVIEW_OPEN_GATE), review_selection.get('consumer'), True)
            except Exception:
                pass  # Optional UI remains unavailable; no invented decision.
        server.capability = secrets.token_urlsafe(32)
        server.access_prefix = '/' + server.capability + '/'
        server._snapshot = None; server._snapshot_at = 0
        server._snapshot_firma = None; server._snapshot_built = 0   # H-32: signature-cached, background recompute
        server._snapshot_lock = threading.Lock(); server._snapshot_hilo = None
        server._workers = threading.BoundedSemaphore(PanelServer.MAX_WORKERS)
        server.escritura = threading.RLock()
        server._planes_lock = threading.Lock()
        server.snapshot_inicial = False
        server._cartera = None; server._cartera_at = 0; server._cartera_built = 0; server._cartera_firma = None
        server._cartera_lock = threading.Lock(); server._cartera_hilo = None
        server._plans = {}
        server._memoria = None; server._memoria_at = 0
        server._memoria_lock = threading.Lock(); server._memoria_hilo = None
        server.csp = pages.CSP_SERVIDO.format(nonce=nonce)
        server.warnings = warnings
        # The portfolio is computed ONCE here, before `serving`: the same reading feeds the plan inventory and the first
        # `api/cartera` answer (no request computes it afterwards; see `PanelServer.cartera`).
        planes, con_plan, planes_fuera = [], {}, None
        try:
            data = _load_data()
            firma = data.cartera_firma(project)
            inicial, abribles = D.publicar_cartera(data.cartera(project), scrub)
            body_cartera = _encoded(inicial)
            planes, planes_fuera = abribles['planes'], abribles['fuera']   # every open initiative, listed or not
            con_plan = {plan['id']: plan['tiene_plan'] for plan in planes}
            built = time.monotonic()
            server._cartera, server._cartera_at, server._cartera_built, server._cartera_firma = body_cartera, built, built, firma
        except Exception:
            planes = []   # no portfolio yet: the first `api/cartera` answers `calculando` and starts the background thread
        server.plan_ids = {plan['id'] for plan in planes}
        # A4: the first progress version is computed here, like the portfolio: no request waits for it.
        server._snapshot_at = server._snapshot_built = time.monotonic()
        server._snapshot_firma = D._progress_firma(project)
        server._snapshot = server._progress()
        server.snapshot_inicial = True
        reviewable = set(review_initiatives(project)) if review_scope is not None else set()  # plans the panel can review
        bodies = builder.cuerpos_paginas(inventory, live=True, review_enabled=review_selection is not None,
                                         review_id=review_id, actividad='assets/panel-activity.js' in files,
                                         planes=planes, planes_fuera=planes_fuera, review_panel=review_scope is not None)
        generated = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
        hidden = {name for name in pages.LIVE_ASSET_FILES if 'assets/' + name not in files}  # review not selected or asset missing
        server.pages = {archivo: pages.render_page(slug, modo='servido', generado=generated, chart_ok=chart_ok, nonce=nonce,
                                                   datos=pages.datos_de_pagina(slug, inventory, modo='servido'),
                                                   cuerpo=bodies[slug], scripts_omitidos=hidden).encode('utf8')
                        for slug, archivo, _ in pages.PAGES}
        # plan-<id16>.html: una pagina por iniciativa con tareas o plan, del inventario leido al arrancar (su contenido llega
        # por `api/plan-<id16>`, asi que servirlas no toca disco). Sin los JS vivos del indice (progreso, revision).
        def render_plan_page(plan_id):
            # Created after startup: looked up now. Without a plan there is nothing to review.
            if plan_id not in con_plan:
                con_plan[plan_id] = D.plan_page_path(project, plan_id, ('improvement-plan.md',)) is not None
            # One template for the startup inventory and for plans created later (H-20).
            return pages.render_page(
                'plan', modo='servido', generado=generated, chart_ok=chart_ok, nonce=nonce, plan_id=plan_id,
                datos=pages.datos_de_pagina('plan', inventory, modo='servido', plan_id=plan_id),
                scripts_omitidos=hidden,
                cuerpo=builder.cuerpo_plan_iniciativa(
                    None if not con_plan[plan_id] else 'activa' if review_scope is not None and plan_id in reviewable else 'inactiva',
                    plan_id)).encode('utf8')
        server.render_plan_page = render_plan_page
        server.plan_pages = {f"plan-{plan['id']}.html": render_plan_page(plan['id']) for plan in planes}
        server.assets = {rel: (content, ASSET_TYPES.get(Path(rel).suffix, 'application/octet-stream'))
                         for rel, content in files.items()}
    except BaseException:
        server.server_close()  # nada a medias: no deja el puerto abierto
        raise
    return server


def run(project, inventory, *, port=0, review_selection=None, review_scope=None, scrub=None):
    server = create_server(project, inventory, port=port, review_selection=review_selection,
                           review_scope=review_scope, scrub=scrub)
    try:
        for warning in server.warnings:
            print('plugin-panel: aviso: ' + warning, file=sys.stderr, flush=True)
        server.memoria_panel()   # warms `api/memoria` in the background (the first tab visit finds it ready)
        print(json.dumps({'status': 'serving', 'url': f'http://127.0.0.1:{server.server_port}' + server.access_prefix,
                          'catalog': 'startup_snapshot', 'progress': 'canonical_ledger'}), flush=True)
        server.serve_forever(poll_interval=0.2)
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0
