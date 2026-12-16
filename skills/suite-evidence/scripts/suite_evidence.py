#!/usr/bin/env python3
"""Concilia informes JUnit por destino y reintentos sin exponer la salida de las pruebas. Comprueba el número de casos."""

import argparse
from collections import Counter
import hashlib
import heapq
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001

MAX_BYTES = 16 * 1024 * 1024
MAX_CASES = 100000
FAILURES = {'failed', 'errors'}
OUTCOMES = {'error': 'errors', 'failure': 'failed', 'skipped': 'skipped'}
METADATA = {'properties', 'system-out', 'system-err'}


class Invalid(ValueError):
    """Only fixed error codes may cross the CLI boundary."""


def pairs(values):
    for value in values:
        label, _, argument = value.partition('=')
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,47}', label) or not argument:
            raise Invalid('invalid_argument')
        yield label, argument


def check_counts(element, counts):
    for attr, key in [('tests', 'total'), ('failures', 'failed'), ('errors', 'errors'), ('skipped', 'skipped')]:
        value = element.get(attr)
        if value is not None and (not re.fullmatch('[0-9]{1,8}', value) or int(value) != counts[key]):
            raise Invalid('inconsistent_counts')


def read_report(path, remaining):
    if not path.is_file():
        raise Invalid('missing_report')
    with path.open('rb') as stream:
        raw = stream.read(min(MAX_BYTES, remaining) + 1)
    if len(raw) > min(MAX_BYTES, remaining):
        raise Invalid('report_budget')
    text = raw.decode('utf-8-sig')
    if '\0' in text or '<!DOCTYPE' in text or '<!ENTITY' in text:
        raise Invalid('unsupported_xml')
    cases = {}

    def visit(node, parents):
        if len(parents) > 24 or node.tag not in ('testsuites', 'testsuite'):
            raise Invalid('unsupported_xml')
        parents = (*parents, node.get('name', ''))
        counts = Counter()
        for child in node:
            if child.tag in METADATA:
                continue
            if child.tag in ('testsuites', 'testsuite'):
                counts.update(visit(child, parents))
                continue
            if child.tag != 'testcase' or not child.get('name', '').strip():
                raise Invalid('unsupported_case')
            if len(cases) >= MAX_CASES:
                raise Invalid('case_budget')
            if child.get('status', 'run') not in ('run', 'passed') or child.get('result', 'completed') != 'completed':
                raise Invalid('ambiguous_outcome')
            tags = [item.tag for item in child if item.tag not in METADATA]
            if len(tags) > 1 or (tags and tags[0] not in OUTCOMES):
                raise Invalid('ambiguous_outcome')
            if tags and child.get('status') == 'passed':
                raise Invalid('ambiguous_outcome')
            status = OUTCOMES[tags[0]] if tags else 'passed'
            identity = (*parents, child.get('classname', ''), child.get('name'))
            if sum(map(len, identity)) > 4096:
                raise Invalid('case_budget')
            key = hashlib.sha256('\0'.join(identity).encode()).hexdigest()[:20]
            if key in cases:
                raise Invalid('duplicate_case')
            cases[key] = status
            counts[status] += 1
            counts['total'] += 1
        check_counts(node, counts)
        return counts

    visit(ET.fromstring(text), ())
    if not cases:
        raise Invalid('empty_report')
    return cases, hashlib.sha256(raw).hexdigest(), len(raw)


class RetryHistory:
    """Track only outcomes of cases actually retried within one target."""

    def __init__(self):
        self.attempts = Counter()
        self.repeated = set()
        self.regressions = set()
        self.recent = {}

    def observe(self, key, previous, outcome):
        # The verdict tracks skips, but a skip is not an observation of behaviour.
        if key not in self.recent:
            self.recent[key] = () if previous == 'skipped' else (previous,)
        if outcome == 'skipped':
            return
        self.attempts[key] += 1
        self.repeated.discard(key)
        trail = self.recent[key]
        if outcome in FAILURES and trail:
            if trail[-1] == outcome:
                self.repeated.add(key)
            if trail[-1] == 'passed':
                self.regressions.add(key)
        self.recent[key] = (*trail[-2:], outcome)

    def next_steps(self, current, expected):
        """One bounded queue per target. Never schedule tests or change a verdict."""
        def candidates():
            for key, status in current.items():
                if status == 'passed':
                    continue
                if status in FAILURES and self.attempts[key] >= 2:
                    yield 0, key, 'stop_retrying'
                elif key in self.regressions:
                    yield 1, key, 'inspect_regression'
                elif key in self.repeated:
                    yield 2, key, 'change_hypothesis'
                elif status in FAILURES:
                    yield 3, key, 'isolate_failure'
                elif status == 'skipped':
                    yield 4, key, 'complete_evidence'
                else:
                    yield 5, key, 'verify_recovery'

        total = sum(status != 'passed' for status in current.values())
        cases = []
        for _, key, action in heapq.nsmallest(10, candidates()):
            status = current[key]
            recent = self.recent.get(key, () if status == 'skipped' else (status,))
            if len(recent) == 3 and recent[0] == recent[2] != recent[1]:
                pattern = 'oscillation'
            elif len(recent) >= 2 and recent[-1] == recent[-2]:
                pattern = 'repeated'
            elif len(recent) >= 2:
                pattern = 'changed'
            else:
                pattern = 'insufficient'
            attempts = self.attempts[key]
            cases.append({'id': key, 'status': status, 'action': action, 'pattern': pattern,
                          'attempts': attempts, 'remaining': max(0, 2 - attempts),
                          'recent': list(recent)})
        return {'cases': cases, 'total': total, 'omitted': total - len(cases),
                'coverage_delta': len(current) - expected}

    def guidance(self, target, opened):
        exhausted = sum(self.attempts[key] >= 2 for key in opened)
        if self.regressions:
            action = 'inspect_regression'
        elif exhausted:
            action = 'stop_retrying'
        elif self.repeated:
            action = 'change_hypothesis'
        else:
            action = {'failed': 'isolate_failure', 'incomplete': 'complete_evidence',
                      'recovered': 'verify_recovery', 'passed': 'done'}[target['status']]
        return {'action': action, 'exhausted': exhausted, 'repeated': len(self.repeated),
                'regressions': len(self.regressions)}


def compare_targets(states):
    """Contrast open cases by identity, never transfer outcomes between targets."""
    opened = {key for cases in states.values() for key, status in cases.items() if status in FAILURES}
    counts = Counter()
    rows = []
    for key in sorted(opened):
        observed = {label: cases.get(key, 'missing') for label, cases in states.items()}
        failures = sum(value in FAILURES for value in observed.values())
        if 'passed' in observed.values():
            pattern = 'divergent'
        elif failures > 1:
            pattern = 'shared'
        else:
            pattern = 'insufficient'
        counts[pattern] += 1
        if len(rows) < 10:
            rows.append({'id': key, 'pattern': pattern, 'outcomes': observed})
    return {'counts': dict(counts), 'cases': rows, 'omitted': len(opened) - len(rows)}


def summarize(args):
    targets = {}
    for label, amount in pairs(args.expect):
        if label in targets or not re.fullmatch(r'[1-9][0-9]{0,5}', amount) or int(amount) > MAX_CASES:
            raise Invalid('invalid_expectation')
        targets[label] = {'expected': int(amount), 'reports': []}
    if not targets or len(targets) > 32 or len(args.report) + len(args.retry) > 64:
        raise Invalid('invalid_matrix')

    budget = 32 * 1024 * 1024
    states = {label: {} for label in targets}
    histories = {label: RetryHistory() for label in targets} if args.diagnose or args.next_steps else {}
    ever_failed = {label: set() for label in targets}
    for retry, values in ((False, args.report), (True, args.retry)):
        for label, path in pairs(values):
            if label not in targets or bool(states[label]) != retry:
                raise Invalid('unexpected_report')
            cases, digest, used = read_report(Path(path), budget)
            budget -= used
            current = states[label]
            if retry and not cases.keys() <= current.keys():
                raise Invalid('unknown_case')
            for key, outcome in cases.items():
                previous = current.get(key)
                if retry and histories:
                    histories[label].observe(key, previous, outcome)
                if outcome == 'skipped' and previous in FAILURES:
                    continue
                if outcome in FAILURES:
                    ever_failed[label].add(key)
                if outcome == 'passed' and key in ever_failed[label]:
                    outcome = 'recovered'
                current[key] = outcome
            targets[label]['reports'].append({'sha256': digest, 'counts': dict(Counter(cases.values()))})

    priorities = ['passed', 'recovered', 'incomplete', 'failed']
    for label, target in targets.items():
        current = states[label]
        counts = Counter(current.values())
        opened = sorted(key for key, value in current.items() if value in FAILURES)
        status = 'passed'
        if opened:
            status = 'failed'
        elif len(current) != target['expected'] or counts['skipped']:
            status = 'incomplete'
        elif counts['recovered']:
            status = 'recovered'
        target.update({k: counts[k] for k in ('passed', 'recovered', 'skipped', 'failed', 'errors')})
        target.update(status=status, total=len(current), open_ids=opened[:50])
        if args.diagnose:
            target['diagnosis'] = histories[label].guidance(target, opened)
        if args.next_steps:
            target['next_steps'] = histories[label].next_steps(current, target['expected'])
    status = max((t['status'] for t in targets.values()), key=priorities.index)
    result = {'version': 1, 'status': status, 'targets': targets}
    if args.compare:
        result['comparison'] = compare_targets(states)
    return result


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Invalid('invalid_argument')


def main(argv=None):
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--compare', action='store_true', help='Contrast open cases across targets')
    parser.add_argument('--diagnose', action='store_true', help='Suggest a bounded next step per target')
    parser.add_argument('--next', dest='next_steps', action='store_true',
                        help='Show up to ten prioritised case decisions per target')
    parser.add_argument('--expect', metavar='TARGET=COUNT', action='append', required=True)
    parser.add_argument('--report', metavar='TARGET=XML', action='append', default=[])
    parser.add_argument('--retry', metavar='TARGET=XML', action='append', default=[])
    try:
        result = summarize(parser.parse_args(argv))
    except (ValueError, OSError, ET.ParseError) as error:
        code = str(error) if isinstance(error, Invalid) else 'unreadable_report'
        print(json.dumps({'version': 1, 'status': 'invalid', 'error': code}))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0 if result['status'] == 'passed' else 1


if __name__ == '__main__':
    sys.exit(main())
