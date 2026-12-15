"""Cross-platform suite evidence is independent of test execution and of the QA verdict."""
import json
from pathlib import Path
import subprocess
import sys

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / 'skills/suite-evidence/scripts/suite_evidence.py'


def run(root, *args, exit_code=0):
    proc = subprocess.run([sys.executable, str(SCRIPT), *args], cwd=root,
                          capture_output=True, encoding='utf-8', timeout=30)
    assert proc.returncode == exit_code, proc.stderr
    assert 'private' not in proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def xml(root, name, cases):
    body = ''.join(f'<testcase classname="private" name="{key}">{status}</testcase>'
                   for key, status in cases)
    (root / name).write_text(f'<testsuites><testsuite tests="{len(cases)}">{body}</testsuite></testsuites>',
                             encoding='utf-8')
    return name


def test_baseline_by_platform_and_no_cross_platform_recovery(tmp_path):
    fail = '<failure message="private">private</failure>'
    xml(tmp_path, 'a.xml', [('a', fail), ('b', '<error/>'), ('c', '<skipped/>')])
    xml(tmp_path, 'b.xml', [('a', ''), ('b', ''), ('c', '')])
    xml(tmp_path, 'retry.xml', [('a', ''), ('b', '<skipped/>')])
    report = run(tmp_path, '--expect', 'win=3', '--expect', 'linux=3',
                 '--report', 'win=a.xml', '--report', 'linux=b.xml',
                 '--retry', 'win=retry.xml', exit_code=1)
    assert report['status'] == 'failed'
    assert report['targets']['linux']['passed'] == 3
    win = report['targets']['win']
    assert win['recovered'] == 1 and win['errors'] == 1
    assert win['skipped'] == 1 and win['passed'] == 0
    assert len(win['open_ids']) == 1


def test_clean_retries_remain_distinct_from_first_pass(tmp_path):
    xml(tmp_path, 'a', [('one', '<failure/>')])
    xml(tmp_path, 'b', [('one', '')])
    report = run(tmp_path, '--expect', 'linux=1', '--report', 'linux=a', '--retry', 'linux=b', exit_code=1)
    assert report['status'] == 'recovered'
    assert report['targets']['linux']['recovered'] == 1
    assert run(tmp_path, '--expect', 'linux=1', '--report', 'linux=b')['status'] == 'passed'
    again = run(tmp_path, '--expect', 'linux=1', '--report', 'linux=b', '--retry', 'linux=a', exit_code=1)
    assert again['targets']['linux']['failed'] == 1


def test_skipped_retry_cannot_erase_failure_history(tmp_path):
    xml(tmp_path, 'bad', [('case', '<failure/>')])
    xml(tmp_path, 'ok', [('case', '')])
    xml(tmp_path, 'skip', [('case', '<skipped/>')])
    sequence = ['--expect', 'win=1', '--report', 'win=bad', '--retry', 'win=ok',
                '--retry', 'win=skip']
    assert run(tmp_path, *sequence, exit_code=1)['status'] == 'incomplete'
    assert run(tmp_path, *sequence, '--retry', 'win=ok', exit_code=1)['status'] == 'recovered'


def test_missing_shards_wrong_counts_and_skips_are_visible(tmp_path):
    xml(tmp_path, 'one', [('case', '')])
    xml(tmp_path, 'two', [('case', '<skipped/>')])
    result = run(tmp_path, '--expect', 'win=2', '--expect', 'linux=1',
                 '--report', 'win=one', exit_code=1)
    assert result['status'] == 'incomplete'
    assert result['targets']['linux']['total'] == 0
    assert result['targets']['win']['total'] == 1
    assert run(tmp_path, '--expect', 'win=1', '--report', 'win=two', exit_code=1)['status'] == 'incomplete'


@pytest.mark.parametrize('bad', [
    '<!DOCTYPE testsuite><testsuite/>', '<testsuite tests="4"><testcase name="a"/></testsuite>',
    '<testsuite><testcase name="x" status="notrun"/></testsuite>',
    '<testsuite><testcase name="x" status="passed"><failure/></testcase></testsuite>',
    '<testsuites/>', '<broken>', '<testsuite><testcase name="x"><unknown/></testcase></testsuite>',
    '<testsuite><testcase name="x"/><testcase name="x"/></testsuite>',
    '<testsuite><testcase name="x"><skipped/><error/></testcase></testsuite>',
    '<testsuite failures="1"><testcase name="x"/></testsuite>',
])
def test_bad_reports_are_not_green(tmp_path, bad):
    (tmp_path / 'private.xml').write_text(bad, encoding='utf-8')
    assert run(tmp_path, '--expect', 'a=1', '--report', 'a=private.xml', exit_code=2)['status'] == 'invalid'


def test_unknown_cases_targets_and_repeat_baselines_are_not_merged(tmp_path):
    xml(tmp_path, 'a', [('first', '<error/>')])
    xml(tmp_path, 'b', [('other', '')])
    for args in [('--report', 'os=a'), ('--report', 'win=b'), ('--retry', 'os=b'), ('--retry', 'os=missing')]:
        assert run(tmp_path, '--expect', 'os=1', '--report', 'os=a', *args, exit_code=2)['status'] == 'invalid'


def test_nested_node_style_suites_keep_independent_cases(tmp_path):
    (tmp_path / 'node.xml').write_text('<testsuites><testsuite name="left"><testcase name="a"/></testsuite>'
                                       '<testsuite name="right"><testcase name="a"/></testsuite></testsuites>',
                                       encoding='utf-8')
    assert run(tmp_path, '--expect', 'node=2', '--report', 'node=node.xml')['targets']['node']['passed'] == 2


def test_diagnose_stalls_only_for_retried_cases_and_keeps_verdict(tmp_path):
    xml(tmp_path, 'a', [('a', '<error/>'), ('b', '<failure/>'), ('c', '')])
    xml(tmp_path, 'b', [('a', '<error/>'), ('b', '<skipped/>'), ('c', '<failure/>')])
    args = ['--expect', 'win=3', '--report', 'win=a', '--retry', 'win=b', '--expect', 'linux=1']
    base = run(tmp_path, *args, exit_code=1)
    report = run(tmp_path, *args, '--diagnose', exit_code=1)
    assert report['targets']['linux'].pop('diagnosis')['action'] == 'complete_evidence'
    diagnosis = report['targets']['win'].pop('diagnosis')
    assert report == base
    assert diagnosis['action'] == 'inspect_regression'
    assert diagnosis['repeated'] == 1 and diagnosis['regressions'] == 1
    assert diagnosis['exhausted'] == 0


@pytest.mark.parametrize('steps,expected', [
    ([], 'isolate_failure'), (['<error/>'], 'change_hypothesis'),
    (['<skipped/>'], 'isolate_failure'), ([''], 'verify_recovery'),
    (['<failure/>', '<error/>'], 'stop_retrying'),
    (['', '<error/>'], 'inspect_regression'),
])
def test_retry_guidance_by_case(tmp_path, steps, expected):
    xml(tmp_path, 'a', [('a', '<error/>')])
    args = ['--expect', 'os=1', '--report', 'os=a', '--diagnose']
    for i, status in enumerate(steps):
        xml(tmp_path, str(i), [('a', status)])
        args.extend(['--retry', f'os={i}'])
    assert run(tmp_path, *args, exit_code=1)['targets']['os']['diagnosis']['action'] == expected
