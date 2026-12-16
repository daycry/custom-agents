"""Bounded observation index and batch joins for a project-scoped worker client.

The caller supplies transport and deadline. This module does not open connections,
pick a project or read configuration. It never forwards free-form response bodies.
"""
import json
from time import monotonic
from urllib.parse import urlencode


def _observation(row, project):
    if not isinstance(row, dict) or row.get('project') != project:
        return False
    if type(row.get('id')) is not int or row['id'] <= 0:
        return False
    if row.get('kind', 'observation') != 'observation':
        return False
    kind = row.get('type')
    return (isinstance(kind, str) and bool(kind.strip())
            and kind.strip().casefold() not in {'prompt', 'session', 'summary', 'user_prompt'}
            and 'prompt' not in row and 'user_prompt' not in row)


def _project_hit(row):
    reference = 'claude-mem:obs#' + str(row['id'])
    title = row.get('title')
    return {'id': reference, 'ruta': reference, 'untrusted': True, 'estado': 'observed',
            'evidencia': 'observed', 'tipo': 'observacion', 'area': '',
            'titular': ' '.join(title.split())[:400] if isinstance(title, str) else reference}


def search(project, query, limit, *, request, deadline_at, clock=monotonic):
    """Return only requested observations, in index order, within one deadline."""
    hits = []
    dropped = 0

    def result(reason=''):
        return {'aciertos': hits, 'descartados': dropped,
                'motivo': reason or ('Observaciones omitidas o no disponibles' if dropped else '')}

    def fetch(path, ids=None):
        if clock() >= deadline_at:
            raise TimeoutError
        body = None if ids is None else json.dumps({'project': project, 'ids': ids}).encode()
        response = request(path, method='GET' if ids is None else 'POST',
                           body=body, deadline_at=deadline_at)
        if not isinstance(response, dict):
            raise ValueError
        if clock() >= deadline_at or response.get('error') == 'timeout':
            raise TimeoutError
        if response.get('error') == 'response_too_large' and ids:
            if len(ids) == 1:
                return []
            mid = len(ids) // 2
            return fetch(path, ids[:mid]) + fetch(path, ids[mid:])
        if response.get('status') != 200:
            raise ValueError
        value = json.loads(response['body'])
        rows = value.get('observations') if ids is None and isinstance(value, dict) else value
        if not isinstance(rows, list):
            raise ValueError
        return rows

    if not isinstance(project, str) or not project.strip() or type(limit) is not int or limit <= 0:
        return result('Consulta sin proyecto o sin capacidad')
    params = urlencode({'project': project, 'type': 'observations', 'format': 'json',
                        'query': query, 'limit': limit})
    try:
        index = {}
        for row in fetch('/api/search?' + params)[:limit]:
            if not _observation(row, project) or row['id'] in index:
                dropped += 1
                continue
            index[row['id']] = None
        ordered = list(index)
        for start in range(0, len(ordered), 100):
            ids = ordered[start:start + 100]
            expected = set(ids)
            by_id = {}
            for row in fetch('/api/observations/batch', ids):
                if not _observation(row, project) or row['id'] not in expected:
                    continue
                key = row['id']
                # Duplicate details cannot establish an unambiguous match.
                by_id[key] = None if key in by_id else row
            for key in ids:
                if by_id.get(key) is None:
                    dropped += 1
                else:
                    hits.append(_project_hit(by_id[key]))
    except TimeoutError:
        return result('Plazo de lectura agotado')
    except (OSError, KeyError, TypeError, ValueError, RecursionError):
        return result('Respuesta de observaciones no disponible')
    return result()
