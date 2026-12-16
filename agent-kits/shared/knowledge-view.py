#!/usr/bin/env python3
"""Bounded canonical memory snapshots and read-only compact projections.

Trusted sibling readers/parsers remain the authority. Journal reads only project
exact citations; this module never loads project code, adapters or cache indexes.
"""
from functools import lru_cache
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import re
import time
from datetime import datetime, timezone

HERE = Path(__file__).resolve().parent
MAX_SCAN = 256
MAX_FILES = 128
MAX_FILE_BYTES = 256 * 1024
MAX_BYTES = 2 * 1024 * 1024
MAX_DEPTH = 8
MAX_OUTPUT_BYTES = 65536
MAX_RESULTS = 20
MAX_ID = 256
MAX_QUERY = 1000
MAX_BODY = 12000
JOURNAL_PATH = 'docs/knowledge/journal'
JOURNAL_MAX_FILES = 32
JOURNAL_MAX_BYTES = 256 * 1024
JOURNAL_MAX_SECONDS = 0.25
_CONTROLS = re.compile(r'[\x00-\x1f\x7f-\x9f\u2028\u2029\u202a-\u202e\u2066-\u2069]')
_JOURNAL_DATE = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}')
_JOURNAL_SESSION = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,159}')


def _load(filename):
    spec = importlib.util.spec_from_file_location('knowledge_view_' + filename.replace('-', '_'), HERE / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@lru_cache(maxsize=2)
def _shared(filename):
    """Reuse stateless bundled code only. Readers still open every project file anew."""
    if filename not in ('local-read.py', 'redact.py'):
        raise ValueError('stateful_helper')
    return _load(filename)


def _unique_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError('duplicate_key')
        out[key] = value
    return out


def _valid_id(identifier):
    return isinstance(identifier, str) and 0 < len(identifier) <= MAX_ID


def valid_request(operation='search', text='', id='', area='', tipo='', limit=10):
    """Shared request shape/selector validation; no I/O or Unicode coercion."""
    return (operation in ('search', 'show', 'related')
            and all(isinstance(value, str) for value in (text, id, area, tipo))
            and all(len(value) <= MAX_QUERY for value in (text, area, tipo))
            and type(limit) is int and 1 <= limit <= MAX_RESULTS
            and ((operation == 'search' and not id)
                 or (operation != 'search' and _valid_id(id) and not text and not area and not tipo)))


def snapshot(root, *, include_digests=False, deadline=None):
    """Return bounded source tuples plus explicit completeness and read accounting.

    Approved validation is fail closed for that tree; valid legacy entries remain
    available. Source tuples preserve exact decoded text and relative identity.
    """
    budget = {'files': 0, 'bytes': 0, 'entries': 0, 'scans': 0}
    if (type(include_digests) is not bool or (deadline is not None and
            (type(deadline) not in (int, float) or not math.isfinite(deadline)))):
        return {'files': [], 'corpus_read': {
            'complete': False, 'issues': ['invalid_options'], 'budget': budget}}
    source_digests = {}
    def result(files, issues):
        value = {'files': files, 'corpus_read': {'complete': not issues, 'issues': issues, 'budget': budget}}
        if include_digests:
            value['source_digests'] = source_digests
        return value
    issues = []
    read_status = {}
    def issue(code):
        if code not in issues: issues.append(code)

    def expired():
        if deadline is not None and time.monotonic() >= deadline:
            issue('read_deadline')
            return True
        return False

    if expired(): return result([], issues)
    reader = _shared('local-read.py')

    def exhausted():
        if expired(): return True
        if budget['files'] >= MAX_FILES:
            issue('file_budget')
            return True
        if MAX_BYTES - budget['bytes'] <= 1:
            issue('byte_budget')
            return True
        return False

    def read(relative, optional=False):
        if exhausted(): return None
        remaining = MAX_BYTES - budget['bytes']
        budget['files'] += 1
        options = {'include_digest': True} if include_digests else {}
        observed = reader.read_text(root, relative, max_bytes=min(MAX_FILE_BYTES, remaining - 1), **options)
        budget['bytes'] += observed['bytes']
        read_status[relative] = observed['status']
        if observed['status'] == 'ok':
            if include_digests:
                source_digests[relative] = observed['sha256']
            return observed['text']
        if not (optional and observed['status'] == 'not_found'):
            issue('read_' + observed['status'])
        return None

    def scan(relative, optional=False, classify=False):
        empty = {'status': 'budget', 'names': [], 'complete': False}
        if exhausted(): return empty
        if budget['scans'] >= MAX_SCAN:
            issue('scan_call_budget')
            return empty
        remaining = MAX_SCAN - budget['entries']
        if remaining <= 0:
            issue('scan_budget')
            return empty
        budget['scans'] += 1
        result = reader.list_names(root, relative, max_entries=remaining)
        budget['entries'] += len(result['names'])
        if result['status'] == 'incomplete': issue('scan_budget')
        elif (result['status'] != 'ok'
              and not (optional and result['status'] == 'not_found')
              and not (classify and result['status'] == 'not_regular')):
            issue('scan_' + result['status'])
        return result

    def names(relative, optional=False):
        return scan(relative, optional=optional)['names']

    # Presence is checked by safe listing; this also rejects linked corpus roots.
    names('docs/knowledge', optional=True)
    files = []
    text = read('docs/knowledge/README.md', optional=True)
    if text is not None: files.append(('README.md', text.encode('utf-8')))
    for folder in ('adr', 'gotchas', 'lessons'):
        for name in names('docs/knowledge/' + folder, optional=True):
            if name.lower().endswith('.md') and name.lower() != 'readme.md':
                text = read('docs/knowledge/' + folder + '/' + name)
                if text is not None: files.append((folder + '/' + name, text.encode('utf-8')))

    if expired(): return result(files, issues)
    try:
        local = _load('knowledge-local.py')
        taxonomy = local._TAXONOMY
        config = taxonomy._con_id_prefix_por_defecto(
            json.loads(json.dumps(taxonomy._TAXONOMY_FALLBACK)), str(root))
    except Exception:
        issue('approved_helper_unavailable')
        return result(files, issues)
    taxonomy_text = read('.claude/knowledge-services/taxonomy.json', optional=True)
    taxonomy_failed = False
    if taxonomy_text is not None:
        try:
            config = json.loads(taxonomy_text, object_pairs_hook=_unique_object)
            taxonomy_failed = bool(local._TAXONOMY.validar(config))
        except (ValueError, RecursionError): taxonomy_failed = True
    elif read_status.get('.claude/knowledge-services/taxonomy.json') not in ('not_found',):
        taxonomy_failed = True
        issue('taxonomy_unavailable')
    if taxonomy_failed:
        issue('taxonomy_invalid')
    else:
        sources = []
        visited = set()
        def walk(relative, folder, depth, listed=None):
            if relative in visited: return
            visited.add(relative)
            if depth > MAX_DEPTH:
                issue('depth_budget')
                return
            for name in names(relative, optional=True) if listed is None else listed:
                if exhausted(): break
                target = relative + '/' + name
                if depth >= MAX_DEPTH:
                    if name.lower().endswith('.md') and name.lower() != 'readme.md':
                        text = read(target)
                        if text is not None: sources.append((str(Path(root) / target), folder, text))
                        elif read_status.get(target) == 'not_regular': issue('depth_budget')
                    elif name.lower() != 'readme.md': issue('depth_budget')
                    continue
                result = scan(target, classify=True)
                if result['status'] == 'budget': break
                if result['status'] in ('ok', 'incomplete'):
                    if depth >= MAX_DEPTH: issue('depth_budget')
                    else: walk(target, folder, depth + 1, result['names'])
                elif result['status'] == 'not_regular':
                    if name.lower().endswith('.md') and name.lower() != 'readme.md':
                        text = read(target)
                        if text is not None: sources.append((str(Path(root) / target), folder, text))
                # Other failures were classified by the common scan budget.
        config = local._TAXONOMY._con_id_prefix_por_defecto(config, str(root))
        folders = local._carpetas_declaradas(config)
        for folder in sorted(folders, key=lambda f: (-f.count('/'), f)):
            if exhausted(): break
            if budget['scans'] >= MAX_SCAN:
                issue('scan_call_budget')
                break
            if budget['entries'] >= MAX_SCAN:
                issue('scan_budget')
                break
            walk('docs/knowledge/approved/' + folder, folder, folder.count('/') + 1)
        if expired(): return result(files, issues)
        records, errors = local.index_snapshot(sources, config, include_source=True, root=str(root))
        if expired(): return result(files, issues)
        if errors:
            issue('approved_invalid')
            records = {}
        if sources:
            files.append(('__approved_meta__.json', json.dumps({'config': config, 'entries': records}, ensure_ascii=False, sort_keys=True).encode('utf-8')))
            files.extend((meta['ruta_rel'], meta['texto'].encode('utf-8')) for meta in records.values())
    return result(files, issues)


def _journal_identity(text):
    """Read only the two scalar fields that identify a journal entry."""
    header, separator, body = text.replace('\r\n', '\n').partition('\n---\n')
    if not separator or not header.startswith('---\n'):
        raise ValueError('invalid_journal_header')
    fields = {}
    for line in header.split('\n')[1:]:
        name, _, value = line.partition(':')
        if name.strip() not in ('fecha', 'session_id'):
            continue
        if name != name.strip() or name in fields:
            raise ValueError('invalid_journal_identity')
        value = value.strip()
        fields[name] = json.loads(value) if value.startswith('"') else value
    fecha, session = fields.get('fecha'), fields.get('session_id')
    if (not isinstance(fecha, str) or not _JOURNAL_DATE.fullmatch(fecha)
            or not isinstance(session, str) or not _JOURNAL_SESSION.fullmatch(session)):
        raise ValueError('invalid_journal_identity')
    datetime.fromisoformat(fecha)
    return (fecha, session), body


def journal_citations(root, identifier, *, max_files=JOURNAL_MAX_FILES, max_bytes=JOURNAL_MAX_BYTES):
    """Scan journal Markdown within file, byte and elapsed-time budgets."""
    result = {'status': 'incomplete', 'sessions': []}
    if (not _valid_id(identifier) or _CONTROLS.search(identifier)
            or type(max_files) is not int or not 0 < max_files <= JOURNAL_MAX_FILES
            or type(max_bytes) is not int or not 0 < max_bytes <= JOURNAL_MAX_BYTES):
        return result
    deadline = time.monotonic() + JOURNAL_MAX_SECONDS
    try:
        reader = _shared('local-read.py')
        redactor = _shared('redact.py')
        if time.monotonic() >= deadline:
            return result
        listing = reader.list_names(root, JOURNAL_PATH, max_entries=MAX_SCAN,
                                    scan_limit=MAX_SCAN, newest_first=True)
    except Exception:
        return result
    if time.monotonic() >= deadline:
        return result
    if listing['status'] == 'not_found':
        return dict(result, status='ok')
    if listing['status'] not in ('ok', 'incomplete'):
        return result
    names = [name for name in listing['names'] if name.lower().endswith('.md')
             and name.lower() != 'readme.md']
    complete = listing['complete'] and len(names) <= max_files
    # A period or colon is punctuation unless it continues the identifier.
    exact = re.compile(r'(?<![\w./:\\-])' + re.escape(identifier) + r'(?![\w/\\-]|[.:][\w./:\\-])')
    seen = set()
    for name in names[:max_files]:
        if time.monotonic() >= deadline or max_bytes <= 1:
            complete = False
            break
        # The safe reader may consume one extra byte to detect file growth.
        read = reader.read_bytes(root, JOURNAL_PATH + '/' + name, max_bytes=max_bytes - 1)
        max_bytes -= read['bytes']
        if time.monotonic() >= deadline:
            complete = False
            break
        if read['status'] != 'ok':
            complete = False
            continue
        try:
            identity, body = _journal_identity(read['data'].decode('utf-8-sig'))
            cited = exact.search(body)
        except (ValueError, RecursionError):
            complete = False
            continue
        if time.monotonic() >= deadline:
            complete = False
            break
        fecha, session = identity
        if cited and identity not in seen:
            if redactor.redactar(session) != session:
                complete = False
                continue
            seen.add(identity)
            result['sessions'].append({'fecha': fecha, 'session_id': session})
    if complete and time.monotonic() < deadline:
        result['status'] = 'ok'
    return result


def query(root, operation='search', text='', id='', area='', tipo='', limit=10, *, include_detail=True):
    """Project safe read-only results. Invalid selectors never touch the corpus."""
    data = {'version': 1, 'source': 'canonical_knowledge',
            'observed_at': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
            'operation': operation if operation in ('search', 'show', 'related') else '',
            'status': 'ok', 'complete': True, 'issues': [], 'entries': [],
            'selected': None, 'related': None,
            'budget': {'files': 0, 'bytes': 0, 'entries': 0}}
    def issue(code):
        _query_issue(data, code)
    if not valid_request(operation, text, id, area, tipo, limit):
        data.update(status='invalid_request', complete=False, issues=['invalid_request'])
        return data
    try:
        find = _load('knowledge-find.py')
        redactor = _shared('redact.py')
        snap = snapshot(root)
        entries = find.parsear_corpus(snap['files'])
    except Exception:
        data.update(status='unavailable', complete=False, issues=['helper_unavailable'])
        return data
    data['budget'] = snap['corpus_read']['budget']
    for code in snap['corpus_read']['issues']: issue(code)
    def clean(value, maximum=160, multiline=False):
        value = redactor.redactar('' if value is None else str(value))
        value = (_CONTROLS.sub(' ', value) if not multiline else
                 _CONTROLS.sub(lambda m: m.group() if m.group() in '\n\r\t' else ' ', value))
        if len(value) > maximum: issue('text_budget')
        return value[:maximum]
    eligible = []
    for e in entries:
        if not _valid_id(e.get('id')):
            issue('identity_invalid')
            continue
        if clean(e['id'], MAX_ID) != e['id']:
            issue('identity_redacted')
            continue
        if e.get('_legacy_version_invalid'): issue('version_invalid')
        if e['estado'] not in ('aceptada', 'propuesta', 'obsoleta', 'aprobado'): issue('unknown_state')
        eligible.append(e)
    counts = {}
    for e in eligible: counts[e['id'].casefold()] = counts.get(e['id'].casefold(), 0) + 1
    if any(n > 1 for n in counts.values()): issue('identity_collision')
    def projected_version(e):
        value = e.get('version')
        if value is None: return None
        if type(value) is not int or value <= 0:
            issue('version_invalid')
            return None
        if value <= 9007199254740991: return value
        try: decimal = str(value)
        except ValueError:
            issue('version_budget')
            return None
        if len(decimal) > 4300:
            issue('version_budget')
            return None
        return decimal

    def compact(e):
        approved = e['ruta'].startswith('docs/knowledge/approved/')
        fields = find.frontmatter(e['texto'])[0] if approved else {}
        return {'id': e['id'], 'tipo': clean(e['tipo']), 'estado': clean(e['estado']),
                'estado_detalle': clean(e['estado_detalle']), 'titular': clean(e['titular']),
                'area': clean(e['area']), 'version': projected_version(e),
                'category': clean(e['category']) if e.get('category') is not None else None,
                'evidencia': clean(e.get('evidencia'), 1000),
                **{field: clean(fields[field]) if fields.get(field) else None
                   for field in ('curador', 'fecha_aprobacion', 'proposed_by')},
                'origen': 'approved' if approved else 'legacy',
                'ruta': clean(e['ruta'], 1000),
                'source_sha256': hashlib.sha256(e['texto'].encode('utf-8')).hexdigest()}
    if operation == 'search':
        hits, total = find.buscar(eligible, texto=text, area=area, tipo=tipo, limit=limit)
        data['entries'] = [compact(e) for e in hits]
        if total > len(hits): issue('result_budget')
        if not hits and data['complete']: data['status'] = 'not_found'
    else:
        matches = [e for e in eligible if e['id'].casefold() == id.casefold()]
        if len(matches) > 1:
            data.update(status='ambiguous', complete=False)
        elif not matches:
            if data['complete']: data['status'] = 'not_found'
        else:
            e = matches[0]
            if operation == 'show':
                data['selected'] = dict(compact(e), texto=clean(e['texto'], MAX_BODY, multiline=True))
                if not include_detail:
                    return bound_output(data)
            # The canonical relation methods use dictionary lookup: remove collided
            # peers before invoking them, preserving unresolved successor identities.
            unique = [x for x in eligible if counts[x['id'].casefold()] == 1]
            relations = find.relaciones(unique, e)

            def vigente(entry, succession):
                return entry['estado'] != 'obsoleta' and not any(
                    relation == 'sustituida por' for relation, _, _ in succession)

            result = {'sucesion': [], 'iniciativa': [], 'area': [], 'enlaces': []}
            groups = result if operation == 'related' else ('sucesion',)
            remaining_results = MAX_RESULTS
            for group in groups:
                rows = relations.get(group, [])
                if len(rows) > remaining_results: issue('result_budget')
                selected_rows = rows[:remaining_results]
                remaining_results -= len(selected_rows)
                for row in selected_rows:
                    if group != 'sucesion':
                        result[group].append(compact(row))
                        continue
                    relation, target, identifier = row
                    if not _valid_id(identifier):
                        issue('identity_invalid')
                        continue
                    if clean(identifier, MAX_ID) != identifier:
                        issue('identity_redacted')
                        continue
                    entry = None
                    if target is None:
                        issue('unresolved_relation')
                    else:
                        entry = compact(target)
                        if operation == 'show':
                            entry['vigente'] = vigente(target, find._relaciones_sucesion(unique, target))
                    result[group].append({'relation': clean(relation), 'id': identifier, 'entry': entry})
            data['related'] = result
            if operation == 'show':
                data['selected']['vigente'] = vigente(e, relations['sucesion'])
                data['citations'] = journal_citations(root, e['id'])
    return bound_output(data)


def _query_issue(data, code):
    if code not in data['issues']:
        data['issues'].append(code)
    data['complete'] = False
    if data['status'] in ('ok', 'not_found'):
        data['status'] = 'partial'


def bound_output(data, encode=None):
    """Keep the response bounded, including after console-specific scrubbing."""
    def encoded_size():
        return len(encode(data) if encode else json.dumps(data, ensure_ascii=False).encode('utf-8'))

    if encoded_size() > MAX_OUTPUT_BYTES:
        _query_issue(data, 'output_budget')
        while encoded_size() > MAX_OUTPUT_BYTES:
            if data['entries']: data['entries'].pop()
            elif data['selected'] and data['selected']['texto']:
                data['selected']['texto'] = data['selected']['texto'][:len(data['selected']['texto'])//2]  # the text goes first: the succession stays what is seen first
            elif data.get('citations', {}).get('sessions'):
                data['citations']['sessions'].pop()
                data['citations']['status'] = 'incomplete'
            elif data['related'] and any(data['related'].values()):
                next(rows for rows in reversed(list(data['related'].values())) if rows).pop()
            else:
                data['selected'] = None
                break
    return data
