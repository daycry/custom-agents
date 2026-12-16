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


def test_next_steps_keep_independent_case_budgets_and_skip_history(tmp_path):
    xml(tmp_path, 'a', [('a', ''), ('b', '<failure/>'), ('c', '<error/>'), ('d', '<failure/>')])
    xml(tmp_path, 'b', [('a', '<skipped/>'), ('b', '<failure/>'), ('c', '<failure/>')])
    xml(tmp_path, 'c', [('a', '<error/>'), ('c', '<error/>'), ('d', '')])
    args = ['--expect', 'win=4', '--report', 'win=a', '--retry', 'win=b', '--retry', 'win=c']
    base = run(tmp_path, *args, exit_code=1)
    result = run(tmp_path, *args, '--next', exit_code=1)
    target = result['targets']['win']
    plan = target.pop('next_steps')
    assert result == base
    assert plan['total'] == 4 and plan['omitted'] == 0
    steps = plan['cases']
    assert [s['action'] for s in steps] == ['stop_retrying', 'inspect_regression',
                                           'change_hypothesis', 'verify_recovery']
    assert steps[0]['pattern'] == 'oscillation' and steps[0]['remaining'] == 0
    assert steps[1]['recent'] == ['passed', 'errors'] and steps[1]['attempts'] == 1
    assert steps[2]['pattern'] == 'repeated' and steps[2]['remaining'] == 1
    assert {s['id'] for s in steps[:3]} == set(target['open_ids'])
    assert run(tmp_path, *args, '--diagnose', exit_code=1)['targets']['win']['diagnosis']['regressions'] == 1


def test_next_steps_bound_output_and_signal_missing_coverage(tmp_path):
    xml(tmp_path, 'a', [(str(i), '<error/>') for i in range(60)])
    result = run(tmp_path, '--expect', 'full=60', '--expect', 'absent=4',
                 '--report', 'full=a', '--next', '--diagnose', exit_code=1)['targets']
    samples = result['full']['next_steps']
    assert samples['total'] == 60 and len(samples['cases']) == 10 and samples['omitted'] == 50
    assert [s['id'] for s in samples['cases']] == result['full']['open_ids'][:10]
    assert result['absent']['next_steps']['coverage_delta'] == -4
    assert not result['absent']['next_steps']['cases']


def test_next_steps_distinguish_clean_pass_from_recovery_after_failure(tmp_path):
    xml(tmp_path, 'base', [('a', '')])
    xml(tmp_path, 'bad', [('a', '<failure/>')])
    args = ['--expect', 'os=1', '--report', 'os=base', '--next']
    assert run(tmp_path, *args)['targets']['os']['next_steps']['total'] == 0
    r = run(tmp_path, *args, '--retry', 'os=bad', '--retry', 'os=base', exit_code=1)
    step, = r['targets']['os']['next_steps']['cases']
    assert step['action'] == 'inspect_regression' and step['pattern'] == 'oscillation'
    assert step['remaining'] == 0 and step['status'] == 'recovered'


def test_next_steps_do_not_borrow_history_from_another_platform(tmp_path):
    xml(tmp_path, 'a', [('one', '<failure/>')])
    xml(tmp_path, 'b', [('one', '<error/>')])
    xml(tmp_path, 'c', [('one', '<skipped/>')])
    args = ['--expect', 'win=1', '--expect', 'linux=1', '--report', 'win=a', '--report', 'linux=a',
            '--retry', 'win=b', '--retry', 'win=c', '--retry', 'win=a', '--next']
    targets = run(tmp_path, *args, exit_code=1)['targets']
    win, linux = [targets[k]['next_steps']['cases'][0] for k in ('win', 'linux')]
    assert win['id'] == linux['id']
    assert win['action'] == 'stop_retrying' and win['attempts'] == 2
    assert win['recent'] == ['failed', 'errors', 'failed']
    assert linux['action'] == 'isolate_failure' and linux['attempts'] == 0
    assert linux['recent'] == ['failed']


def test_next_steps_preserve_latest_three_effective_statuses(tmp_path):
    args = ['--expect', 'unit=1', '--next']
    for i, status in enumerate(('', '<failure/>', '<error/>', '<skipped/>', '<failure/>')):
        name = xml(tmp_path, f'{i}.xml', [('one', status)])
        args.extend(['--retry' if i else '--report', f'unit={name}'])
    step, = run(tmp_path, *args, exit_code=1)['targets']['unit']['next_steps']['cases']
    assert step['attempts'] == 3 and step['remaining'] == 0
    assert step['recent'] == ['failed', 'errors', 'failed']
    assert step['action'] == 'stop_retrying' and step['pattern'] == 'oscillation'


def test_compare_preserves_verdict_and_distinguishes_missing_evidence(tmp_path):
    xml(tmp_path, 'a', [(str(i), '<failure/>') for i in range(12)])
    xml(tmp_path, 'b', [('0', ''), ('1', '<error/>'), ('2', '<skipped/>')])
    args = ['--expect', 'win=12', '--expect', 'linux=3', '--report', 'win=a', '--report', 'linux=b']
    result = run(tmp_path, *args, '--compare', exit_code=1)
    summary = result.pop('comparison')
    assert result == run(tmp_path, *args, exit_code=1)
    assert summary['counts'] == {'divergent': 1, 'shared': 1, 'insufficient': 10}
    assert len(summary['cases']) == 10 and summary['omitted'] == 2
    assert any(row['outcomes']['linux'] == 'missing' for row in summary['cases'])
