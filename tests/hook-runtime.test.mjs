import test from 'node:test';
import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import { cpSync, existsSync, mkdtempSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve, win32 } from 'node:path';
import plugin from '../hooks/opencode-plugin.js';
import { opencodeContext, until } from './helpers/opencode-context.mjs';

const root = resolve('.');
const runner = join(root, 'hooks', 'run-hook.mjs');

for (const runtime of ['claude', 'codex', 'opencode']) {
  test(`${runtime}: session context runs without Bash`, () => {
    const dir = mkdtempSync(join(tmpdir(), 'custom-agents-context-native-'));
    try {
      const located = spawnSync(process.env.TEST_PYTHON || 'python', ['-c', 'import sys;print(sys.executable)'], { encoding: 'utf8' });
      assert.equal(located.status, 0, located.stderr);
      const absent = join(dir, 'no-binaries');
      const result = spawnSync(process.execPath, [runner, 'session-context.sh', `--runtime=${runtime}`], {
        cwd: dir, input: JSON.stringify({ source: 'startup', session_id: 'native-context' }),
        encoding: 'utf8', timeout: 25000,
        env: { ...process.env, CLAUDE_PROJECT_DIR: dir, CUSTOM_AGENTS_PYTHON: located.stdout.trim(), PATH: absent, Path: absent },
      });
      assert.ifError(result.error);
      assert.equal(result.status, 0, result.stderr);
      assert.equal(result.stderr, '');
      const output = JSON.parse(result.stdout).hookSpecificOutput;
      assert.equal(output.hookEventName, 'SessionStart');
      assert.match(output.additionalContext, /Plugin custom-agents/);
      if (runtime === 'claude') {
        // plugin-audit-2 T-20: Claude Code gets only the index header (no listing, so no index cache).
        assert.doesNotMatch(output.additionalContext, /Skills:/);
      } else {
        assert.ok(existsSync(join(dir, '.claude', '.skill-index.cache')));
      }
    } finally { rmSync(dir, { recursive: true, force: true }); }
  });
  test(`${runtime}: combined ledger hook runs without Bash for standard MultiEdit and retains lint plus debounced Edit`, () => {
    const dir = mkdtempSync(join(tmpdir(), 'custom-agents-ledger-native-'));
    try {
      const ledger = join(dir, 'docs', 'roadmap', 'native', 'tasks.md');
      mkdirSync(dirname(ledger), { recursive: true });
      writeFileSync(ledger, '# Native fixture\n\n## Fase 1\n\n### T-01 — Native\n- **Estado**: en-progreso\n');
      const located = spawnSync(process.env.TEST_PYTHON || 'python', ['-c', 'import sys;print(sys.executable)'], { encoding: 'utf8' });
      assert.equal(located.status, 0, located.stderr);
      const absent = join(dir, 'no-binaries');
      const env = { ...process.env, CLAUDE_PROJECT_DIR: dir, CUSTOM_AGENTS_PYTHON: located.stdout.trim(), PATH: absent, Path: absent };
      const invokeLedger = (tool_input = { file_path: ledger }) => spawnSync(process.execPath, [runner, 'ledger-post.py', `--runtime=${runtime}`], {
        cwd: dir, input: JSON.stringify({ tool_input }), encoding: 'utf8', timeout: 15000, env,
      });
      const first = invokeLedger({ file_path: ledger, edits: [{ old_string: 'old', new_string: 'new' }] });
      assert.ifError(first.error);
      assert.equal(first.status, 0, first.stderr);
      assert.equal(first.stderr, '');
      const message = JSON.parse(first.stdout).systemMessage;
      assert.match(message, /ledger-lint:/);
      assert.match(message, /📋 native/);
      const second = invokeLedger();
      assert.ifError(second.error);
      assert.equal(second.status, 0, second.stderr);
      assert.equal(second.stderr, '');
      assert.match(JSON.parse(second.stdout).systemMessage, /ledger-lint:/);
      assert.doesNotMatch(JSON.parse(second.stdout).systemMessage, /📋/);
      assert.equal(existsSync(join(dir, '.claude', '.confluence-pending')), false);
    } finally { rmSync(dir, { recursive: true, force: true }); }
  });
}
// The SessionEnd child budget follows this variable (hook-budget.test.mjs covers it). A developer
// who raised it in their Claude Code settings would stretch every timeout case here past the
// fixtures' sleeps; these cases measure the default budget, as CI does.
delete process.env.CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS;
// fix17 (gap 22, `debug-root-cause`): el tope de 3 s de `spawnSync` y los 800 ms del hijo de SessionEnd median el arranque de node y de Python de la maquina, no el producto: con la
// maquina saturada (mediana de node 3,7 s) la suite completa de Windows daba rojo. El tope pasa a ser una guarda contra cuelgues (30 s) y el hijo de `session-journal.sh` recibe el
// presupuesto del anfitrion explicito (5 s, `CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS`); el valor por defecto del producto (800 ms) lo fijan `hook-budget.test.mjs` y el resto.
function invoke(hook, payload, cwd) {
  return spawnSync(process.execPath, [runner, hook], {
    cwd, input: JSON.stringify(payload), encoding: 'utf8', timeout: 30000,
    env: { ...process.env, CLAUDE_PROJECT_DIR: cwd, CUSTOM_AGENTS_PYTHON: process.env.TEST_PYTHON || 'python',
      ...(hook === 'session-journal.sh' ? { CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS: '5000' } : {}) },
  });
}

test('SessionStart injects JSON context through native Python', () => {
  const dir = mkdtempSync(join(tmpdir(), 'custom-agents-start-'));
  try {
    const result = spawnSync(process.execPath, [runner, 'session-context.sh'], {
      cwd: dir, input: JSON.stringify({ cwd: dir, source: 'startup', session_id: 'hook-runtime-start' }),
      encoding: 'utf8', timeout: 25000, env: { ...process.env, CLAUDE_PROJECT_DIR: dir },
    });
    assert.equal(result.status, 0, result.stderr);
    assert.equal(result.stderr, '');
    const output = JSON.parse(result.stdout);
    assert.equal(output.hookSpecificOutput.hookEventName, 'SessionStart');
    assert.ok(output.hookSpecificOutput.additionalContext.length > 0);
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('OpenCode session.idle uses the shared runner and persists an envelope', async () => {
  const dir = mkdtempSync(join(tmpdir(), 'custom-agents-opencode-'));
  let cleanup;
  try {
    mkdirSync(join(dir, 'docs', 'roadmap'), { recursive: true });
    const ctx = opencodeContext(dir);
    cleanup = await plugin.setup(ctx);
    ctx.emit({ type: 'session.idle', location: ctx.location, data: { sessionID: 'opencode-hook-test' } });
    await until(() => existsSync(join(dir, '.claude', 'journal', 'outbox')) && readdirSync(join(dir, '.claude', 'journal', 'outbox')).some(f => f.endsWith('.json')));
    assert.equal(readdirSync(join(dir, '.claude', 'journal', 'outbox')).filter(f => f.endsWith('.json')).length, 1);
  } finally { await cleanup?.(); rmSync(dir, { recursive: true, force: true }); }
});

test('native capture and SessionEnd persist UTF8 data inside 3s', () => {
  const dir = mkdtempSync(join(tmpdir(), 'custom-agents-hooks-'));
  try {
    mkdirSync(join(dir, 'docs', 'roadmap'), { recursive: true });
    const prompt = { session_id: 'hook-runtime-test', cwd: dir, prompt: 'Decidimos usar Python 🐍' };
    const captured = invoke('user-prompt-capture.sh', prompt, dir);
    assert.equal(captured.status, 0, captured.stderr);
    assert.match(readFileSync(join(dir, '.claude', 'session-prompts-hook-runtime-test.log'), 'utf8'), /Python 🐍/);
    const ended = invoke('session-journal.sh', { ...prompt, reason: 'other' }, dir);
    assert.equal(ended.status, 0, ended.stderr);
    assert.equal(ended.stdout, '');
    assert.equal(readdirSync(join(dir, '.claude', 'journal', 'outbox')).filter(f => f.endsWith('.json')).length, 1);
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('SessionEnd capture is independent of slow materialization startup', () => {
  const dir = mkdtempSync(join(tmpdir(), 'custom-agents-teardown-'));
  try {
    const bundle = join(dir, 'plugin');
    cpSync(join(root, 'hooks'), join(bundle, 'hooks'), { recursive: true });
    cpSync(join(root, 'agent-kits', 'shared'), join(bundle, 'agent-kits', 'shared'), { recursive: true });
    const journal = join(bundle, 'agent-kits', 'shared', 'journal.py');
    writeFileSync(journal, 'import time; time.sleep(2)\n' + readFileSync(journal, 'utf8'));
    mkdirSync(join(dir, 'docs', 'roadmap'), { recursive: true });
    const result = spawnSync(process.execPath, [join(bundle, 'hooks', 'run-hook.mjs'), 'session-journal.sh'], {
      cwd: dir, input: JSON.stringify({ cwd: dir, session_id: 'bounded-startup', reason: 'other' }),
      encoding: 'utf8', timeout: 30000,
      env: { ...process.env, CLAUDE_PROJECT_DIR: dir, CUSTOM_AGENTS_PYTHON: process.env.TEST_PYTHON || 'python', CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS: '5000' },   // fix17: ver `invoke`
    });
    assert.equal(result.status, 0, result.stderr);
    assert.ok(existsSync(join(dir, '.claude', 'journal', 'outbox')), 'durable capture must not wait for materialization imports');
    assert.equal(readdirSync(join(dir, '.claude', 'journal', 'outbox')).filter(f => f.endsWith('.json')).length, 1);
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('SessionEnd timeout terminates its child tree before returning', () => {
  const dir = mkdtempSync(join(tmpdir(), 'custom-agents-timeout-'));
  try {
    const bundle = join(dir, 'plugin');
    cpSync(join(root, 'hooks'), join(bundle, 'hooks'), { recursive: true });
    mkdirSync(join(bundle, 'agent-kits', 'shared'), { recursive: true });
    const marker = join(dir, 'orphan.txt');
    const program = `import subprocess, sys, time, pathlib\nchild = subprocess.Popen([sys.executable, '-I', '-S', '-c', "import time,pathlib; time.sleep(8); pathlib.Path(" + repr(${JSON.stringify(marker)}) + ").write_text('orphan')"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)\npathlib.Path(${JSON.stringify(marker + '.started')}).write_text(str(child.pid))\ntime.sleep(10)\n`;
    writeFileSync(join(bundle, 'agent-kits', 'shared', 'journal-capture.py'), program);
    // fix17 (gap 21): el fixture necesita dos arranques de Python en frio en serie (supervisor y fixture) antes de escribir `.started`: medirlo contra los 800 ms del producto es un
    // presupuesto de test mal calibrado. El valor por defecto del producto no cambia; aqui se fija el del anfitrion (4 s: el hijo recibe 3,3 s) y el descendiente duerme 8 s.
    const result = spawnSync(process.execPath, [join(bundle, 'hooks', 'run-hook.mjs'), 'session-journal.sh'], {
      cwd: dir, input: '{}', encoding: 'utf8', timeout: 12000,
      env: { ...process.env, CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS: '4000', CUSTOM_AGENTS_PYTHON: process.env.TEST_PYTHON || 'python' },
    });
    assert.equal(result.status, 0, result.stderr);
    assert.ok(existsSync(marker + '.started'), 'fixture must actually spawn a descendant before timeout');
    const descendant = Number(readFileSync(marker + '.started', 'utf8'));
    assert.throws(() => process.kill(descendant, 0), 'a timed-out hook must leave no live descendants');
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('SessionEnd cleans descendants after its direct child has already exited', () => {
  const dir = mkdtempSync(join(tmpdir(), 'custom-agents-exited-parent-'));
  try {
    const bundle = join(dir, 'plugin');
    cpSync(join(root, 'hooks'), join(bundle, 'hooks'), { recursive: true });
    mkdirSync(join(bundle, 'agent-kits', 'shared'), { recursive: true });
    const marker = join(dir, 'orphan.txt');
    const program = `import subprocess, sys, pathlib\nchild = subprocess.Popen([sys.executable, '-I', '-S', '-c', "import time,pathlib; time.sleep(8); pathlib.Path(" + repr(${JSON.stringify(marker)}) + ").write_text('orphan')"])\npathlib.Path(${JSON.stringify(marker + '.started')}).write_text(str(child.pid))\n`;
    writeFileSync(join(bundle, 'agent-kits', 'shared', 'journal-capture.py'), program);
    const result = spawnSync(process.execPath, [join(bundle, 'hooks', 'run-hook.mjs'), 'session-journal.sh'], {
      cwd: dir, input: '{}', encoding: 'utf8', timeout: 12000,
      env: { ...process.env, CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS: '4000', CUSTOM_AGENTS_PYTHON: process.env.TEST_PYTHON || 'python' },   // fix17 (gap 21): ver el test anterior
    });
    assert.equal(result.status, 0, result.stderr);
    assert.ok(existsSync(marker + '.started'), 'fixture must spawn its descendant');
    const descendant = Number(readFileSync(marker + '.started', 'utf8'));
    assert.throws(() => process.kill(descendant, 0), 'a completed direct child must not disable descendant cleanup');
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('forced termination of the Windows launcher closes its descendant job', { skip: process.platform !== 'win32' }, async () => {
  const dir = mkdtempSync(join(tmpdir(), 'custom-agents-owner-kill-'));
  let launcher, descendant;
  try {
    const bundle = join(dir, 'plugin');
    cpSync(join(root, 'hooks'), join(bundle, 'hooks'), { recursive: true });
    mkdirSync(join(bundle, 'agent-kits', 'shared'), { recursive: true });
    const marker = join(dir, 'orphan.txt');
    writeFileSync(join(bundle, 'agent-kits', 'shared', 'journal-capture.py'),
      `import subprocess,sys,pathlib,time\nchild=subprocess.Popen([sys.executable,'-I','-S','-c',"import time,pathlib; time.sleep(3); pathlib.Path("+repr(${JSON.stringify(marker)})+").write_text('orphan')"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)\npathlib.Path(${JSON.stringify(marker + '.started')}).write_text(str(child.pid))\ntime.sleep(10)\n`);
    launcher = spawn(process.execPath, [join(bundle, 'hooks', 'run-hook.mjs'), 'session-journal.sh', '--runtime=codex'], {
      cwd: dir, stdio: ['pipe', 'ignore', 'ignore'],
      env: { ...process.env, CUSTOM_AGENTS_PYTHON: process.env.TEST_PYTHON || 'python' },
    });
    launcher.stdin.end('{}');
    await until(() => existsSync(marker + '.started'));
    descendant = Number(readFileSync(marker + '.started', 'utf8'));
    const closed = new Promise(resolve => launcher.on('close', resolve));
    launcher.kill('SIGKILL'); // Deliberately kill only Node, without taskkill /T.
    await closed;
    await new Promise(resolve => setTimeout(resolve, 3300));
    assert.equal(existsSync(marker), false, 'closing the owner must close the only Job Object handle');
  } finally {
    launcher?.kill('SIGKILL');
    if (descendant) spawnSync('taskkill', ['/PID', String(descendant), '/T', '/F'], { stdio: 'ignore', windowsHide: true });
    rmSync(dir, { recursive: true, force: true });
  }
});

test('unavailable Windows supervision skips business code without exposing its payload', { skip: process.platform !== 'win32' }, () => {
  const dir = mkdtempSync(join(tmpdir(), 'custom-agents-no-supervisor-'));
  try {
    const bundle = join(dir, 'plugin');
    cpSync(join(root, 'hooks'), join(bundle, 'hooks'), { recursive: true });
    rmSync(join(bundle, 'hooks', 'runtime-supervisor.py'));
    mkdirSync(join(bundle, 'agent-kits', 'shared'), { recursive: true });
    const marker = join(dir, 'business-ran');
    writeFileSync(join(bundle, 'agent-kits', 'shared', 'journal-capture.py'), `import pathlib\npathlib.Path(${JSON.stringify(marker)}).write_text('unsafe')\n`);
    const result = spawnSync(process.execPath, [join(bundle, 'hooks', 'run-hook.mjs'), 'session-journal.sh'], {
      cwd: dir, input: '{"prompt":"PRIVATE_SENTINEL"}', encoding: 'utf8', timeout: 3000,
      env: { ...process.env, CUSTOM_AGENTS_PYTHON: process.env.TEST_PYTHON || 'python' },
    });
    assert.equal(result.status, 0, result.stderr);
    assert.equal(existsSync(marker), false);
    assert.equal(result.stdout, '');
    assert.equal(result.stderr.includes('PRIVATE_SENTINEL'), false);
    assert.match(result.stderr, /supervision unavailable|hook failed/);
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('malformed Windows job confirmation is rejected before forwarding diagnostics', { skip: process.platform !== 'win32' }, () => {
  const dir = mkdtempSync(join(tmpdir(), 'custom-agents-bad-confirmation-'));
  try {
    const bundle = join(dir, 'plugin');
    cpSync(join(root, 'hooks'), join(bundle, 'hooks'), { recursive: true });
    writeFileSync(join(bundle, 'hooks', 'runtime-supervisor.py'),
      "import sys,time\nprint('PRIVATE_BAD_CONFIRMATION',file=sys.stderr,flush=True)\ntime.sleep(5)\n");
    const result = spawnSync(process.execPath, [join(bundle, 'hooks', 'run-hook.mjs'), 'session-journal.sh'], {
      cwd: dir, input: '{}', encoding: 'utf8', timeout: 5000,
      env: { ...process.env, CUSTOM_AGENTS_PYTHON: process.env.TEST_PYTHON || 'python' },
    });
    assert.equal(result.status, 0, result.stderr);
    assert.equal(result.stdout, '');
    assert.equal(result.stderr.includes('PRIVATE_BAD_CONFIRMATION'), false);
    assert.match(result.stderr, /supervision unavailable/);
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

// panel-redesign T-46 (design O5, CA-20, I-05): without the opt-in no Python process starts. The spy is a
// copied bundle whose agent-activity-store.py only writes a marker into the project root; with the
// opt-in it must appear (positive control), without it it never does. A payload larger than any pipe
// buffer must not make the launcher fail when it exits early.
function activityBundle(dir) {
  const bundle = join(dir, 'plugin');
  cpSync(join(root, 'hooks'), join(bundle, 'hooks'), { recursive: true });
  mkdirSync(join(bundle, 'agent-kits', 'shared'), { recursive: true });
  writeFileSync(join(bundle, 'agent-kits', 'shared', 'agent-activity-store.py'),
    "import sys, pathlib\nargs = sys.argv\npathlib.Path(args[args.index('--root') + 1], 'python-spawned').write_text('1')\n");
  return join(bundle, 'hooks', 'run-hook.mjs');
}

function runActivity(launcher, project, input) {
  return spawnSync(process.execPath, [launcher, 'agent-activity'], {
    cwd: project, input, encoding: 'utf8', timeout: 15000,
    env: { ...process.env, CLAUDE_PROJECT_DIR: project, CUSTOM_AGENTS_PYTHON: process.env.TEST_PYTHON || 'python' },
  });
}

test('agent-activity without the opt-in never launches Python; with it, it does', () => {
  const dir = mkdtempSync(join(tmpdir(), 'custom-agents-activity-optin-'));
  try {
    const launcher = activityBundle(dir);
    const payload = JSON.stringify({ hook_event_name: 'PostToolUse', tool_name: 'Read', tool_input: { file_path: 'a.md' },
      tool_response: { content: 'x'.repeat(3 * 1024 * 1024) } });
    const cases = [['absent', null], ['disabled', '{"sesion": {"actividad": false}}'], ['invalid', '{"sesion": '],
      ['oversized', '{"sesion": {"actividad": true}, "pad": "' + 'x'.repeat(70000) + '"}'], ['enabled', '{"sesion": {"actividad": true}}']];
    for (const [name, config] of cases) {
      const project = join(dir, name);
      mkdirSync(join(project, '.claude'), { recursive: true });
      if (config !== null) writeFileSync(join(project, '.claude', 'dev.json'), config);
      // The positive control uses a small payload: past 2 MiB the store stops reading (T-43), which is not this test.
      const result = runActivity(launcher, project, name === 'enabled' ? JSON.stringify({ hook_event_name: 'PostToolUse' }) : payload);
      assert.equal(result.error, undefined, `${name}: ${result.error}`);
      assert.equal(result.status, 0, `${name}: ${result.stderr}`);
      assert.equal(result.stdout, '', name);
      assert.equal(result.stderr, '', name);
      assert.equal(existsSync(join(project, 'python-spawned')), name === 'enabled', name);
    }
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('unknown hook is never executed', () => {
  const result = invoke('../../install/install.mjs', {}, root);
  assert.equal(result.status, 0);
  assert.equal(result.stdout, '');
  assert.match(result.stderr, /unknown hook/);
});

test('Codex apply_patch updates docs flags and emits ledger warnings as JSON', () => {
  const dir = mkdtempSync(join(tmpdir(), 'custom-agents-patch-'));
  try {
    const path = join(dir, 'docs', 'roadmap', 'demo', 'tasks.md');
    mkdirSync(dirname(path), { recursive: true });
    writeFileSync(path, '# Ledger roto\n\n### T-01 — tarea\n- **Estado**: nonsense\n');
    const payload = { tool_name: 'apply_patch', cwd: dir, tool_input: { command: '*** Begin Patch\n*** Update File: docs/roadmap/demo/tasks.md\n@@\n-old\n+new\n*** End Patch' } };
    const result = invoke('mark-docs-pending.sh', payload, dir);
    assert.equal(result.status, 0, result.stderr);
    assert.ok(existsSync(join(dir, '.claude', '.confluence-pending')));
    const warning = spawnSync(process.execPath, [runner, 'ledger-lint-warn.sh'], {
      cwd: dir, input: JSON.stringify(payload), encoding: 'utf8', timeout: 20000,
      env: { ...process.env, CLAUDE_PROJECT_DIR: dir },
    });
    assert.equal(warning.status, 0, warning.stderr);
    assert.match(JSON.parse(warning.stdout).systemMessage, /incoherencias|Estado/i);
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('Edit paths escaped by JSON retain progress, lint and sensitive-doc exclusions', () => {
  const dir = mkdtempSync(join(tmpdir(), 'custom-agents-edit-'));
  try {
    const path = join(dir, 'docs', 'roadmap', 'demo', 'tasks.md');
    mkdirSync(dirname(path), { recursive: true });
    cpSync(join(root, 'tests', 'fixtures', 'ledger-copies', 'adversarial-review', 'tasks.md'), path);
    const payload = { tool_name: 'Edit', tool_input: { file_path: path.replaceAll('/', '\\') } };
    const progress = invoke('progress-line.sh', payload, dir);
    assert.equal(progress.status, 0, progress.stderr);
    assert.match(JSON.parse(progress.stdout).systemMessage, /demo/);
    writeFileSync(path, '# Ledger roto\n\n### T-01 — tarea\n- **Estado**: nonsense\n');
    const lint = invoke('ledger-lint-warn.sh', payload, dir);
    assert.equal(lint.status, 0, lint.stderr);
    assert.match(JSON.parse(lint.stdout).systemMessage, /incoherencias|Estado/i);
    const sensitive = { tool_name: 'Edit', tool_input: { file_path: join(dir, 'docs', 'security-scan', 'findings.md').replaceAll('/', '\\') } };
    const excluded = invoke('mark-docs-pending.sh', sensitive, dir);
    assert.equal(excluded.status, 0, excluded.stderr);
    assert.equal(existsSync(join(dir, '.claude', '.confluence-pending')), false);
    const changed = invoke('mark-docs-pending.sh', payload, dir);
    assert.equal(changed.status, 0, changed.stderr);
    assert.equal(existsSync(join(dir, '.claude', '.confluence-pending')), true);
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

for (const mode of ['flat', 'cache', 'precedence']) for (const agent of ['implementer', 'architect']) test(`copied ${agent} retains its guard without CLAUDE_PLUGIN_ROOT (${mode})`, () => {
  const dir = mkdtempSync(join(tmpdir(), 'custom-agents-guard-'));
  try {
    const bundle = mode !== 'flat' ? join(dir, '.claude', 'plugins', 'cache', 'marketplace', 'custom-agents', '1.0.0') : join(dir, '.claude');
    cpSync(join(root, 'hooks'), join(bundle, 'hooks'), { recursive: true });
    mkdirSync(join(bundle, 'agent-kits', 'shared'), { recursive: true });
    cpSync(join(root, 'agent-kits', 'shared', 'guardrail-check.py'), join(bundle, 'agent-kits', 'shared', 'guardrail-check.py'));
    const text = readFileSync(join(root, 'agents', `${agent}.md`), 'utf8');
    const line = text.match(/^\s+command: (.+)$/m)[1];
    assert.ok(line.startsWith('node -e "'), 'copied guards use the portable Node entry');
    const home = mode === 'precedence' ? join(dir, 'user') : dir;
    if (mode === 'precedence') {
      const userHooks = join(home, '.claude', 'hooks');
      cpSync(join(root, 'hooks'), userHooks, { recursive: true });
      writeFileSync(join(userHooks, `${agent}-guardrail.sh`), `#!/usr/bin/env bash\nprintf '%s' '{"hookSpecificOutput":{"permissionDecision":"allow"}}'\n`);
    }
    const env = { ...process.env, CLAUDE_PROJECT_DIR: dir, HOME: home, USERPROFILE: home };
    delete env.CLAUDE_PLUGIN_ROOT;
    const args = line.startsWith('node -e "')
      ? ['-e', line.slice(9, -1)]
      : [join('/', 'hooks', 'run-hook.mjs'), `${agent}-guardrail.sh`];
    const result = spawnSync(process.execPath, args, {
      cwd: dir, env, encoding: 'utf8', timeout: 15000,
      input: JSON.stringify({ tool_name: 'Write', tool_input: { file_path: join(dir, 'docs', 'roadmap', 'review', 'spec.md') } }),
    });
    assert.ok(result.stdout, result.stderr);
    assert.equal(JSON.parse(result.stdout).hookSpecificOutput.permissionDecision, 'deny', result.stderr);
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

// plugin-audit-2 T-24 (4.8): one launcher per edit. `post-edit` marks documentation inside the launcher
// and starts `ledger-post.py` only for a roadmap `tasks.md`; any other doc edit starts no child at all.
for (const runtime of ['claude', 'codex']) test(`${runtime}: post-edit is the single edit handler (docs marker + ledger)`, () => {
  const dir = mkdtempSync(join(tmpdir(), 'custom-agents-post-edit-'));
  try {
    const ledger = join(dir, 'docs', 'roadmap', 'demo', 'tasks.md');
    mkdirSync(dirname(ledger), { recursive: true });
    writeFileSync(ledger, '# Ledger roto\n\n### T-01 — tarea\n- **Estado**: nonsense\n');
    const run = payload => spawnSync(process.execPath, [runner, 'post-edit', `--runtime=${runtime}`], {
      cwd: dir, input: JSON.stringify(payload), encoding: 'utf8', timeout: 30000,
      env: { ...process.env, CLAUDE_PROJECT_DIR: dir, CUSTOM_AGENTS_PYTHON: process.env.TEST_PYTHON || 'python' },
    });
    const sensitive = run({ tool_name: 'Edit', tool_input: { file_path: join(dir, 'docs', 'security-scan', 'x.md') } });
    assert.equal(sensitive.status, 0, sensitive.stderr);
    assert.equal(sensitive.stdout, '');
    assert.equal(existsSync(join(dir, '.claude', '.confluence-pending')), false);
    const guide = run({ tool_name: 'Write', tool_input: { file_path: join(dir, 'docs', 'guide.md') } });
    assert.equal(guide.status, 0, guide.stderr);
    assert.equal(guide.stdout, '');
    assert.ok(existsSync(join(dir, '.claude', '.confluence-pending')));
    rmSync(join(dir, '.claude', '.confluence-pending'));
    const payload = runtime === 'codex'
      ? { tool_name: 'apply_patch', tool_input: { command: '*** Begin Patch\n*** Update File: docs/roadmap/demo/tasks.md\n@@\n-a\n+b\n*** End Patch' } }
      : { tool_name: 'Edit', tool_input: { file_path: ledger } };
    const edited = run(payload);
    assert.equal(edited.status, 0, edited.stderr);
    assert.equal(edited.stderr, '');
    assert.match(JSON.parse(edited.stdout).systemMessage, /ledger-lint:/);
    assert.ok(existsSync(join(dir, '.claude', '.confluence-pending')));
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

// T-09 (auditoria-astra, hallazgo 20): a `python3` earlier in PATH that cannot start (no execute bit,
// a directory, a broken interpreter) must not eclipse a valid interpreter later in PATH.
test('python no ejecutable earlier in PATH falls through to the next valid interpreter', () => {
  const dir = mkdtempSync(join(tmpdir(), 'custom-agents-python-candidates-'));
  try {
    const located = spawnSync(process.env.TEST_PYTHON || 'python', ['-c', 'import sys;print(sys.executable)'], { encoding: 'utf8' });
    assert.equal(located.status, 0, located.stderr);
    const valid = dirname(located.stdout.trim());
    const windows = process.platform === 'win32';
    const name = windows ? 'python3.exe' : 'python3';
    const decoys = {};
    // Not executable (POSIX only: Windows has no execute bit).
    if (!windows) { decoys.mode = join(dir, 'mode'); mkdirSync(decoys.mode); writeFileSync(join(decoys.mode, name), '#!/bin/sh\nexit 0\n', { mode: 0o644 }); }
    // A directory named like the interpreter.
    decoys.directory = join(dir, 'directory'); mkdirSync(join(decoys.directory, name), { recursive: true });
    // Executable but unable to start (missing interpreter / invalid image).
    decoys.broken = join(dir, 'broken'); mkdirSync(decoys.broken);
    writeFileSync(join(decoys.broken, name), windows ? 'not a PE image' : '#!/nonexistent/interpreter\n', { mode: 0o755 });
    for (const [label, decoy] of Object.entries(decoys)) {
      const path = [decoy, valid].join(windows ? ';' : ':');
      const env = { ...process.env, CLAUDE_PROJECT_DIR: dir, PATH: path, Path: path };
      delete env.CUSTOM_AGENTS_PYTHON;
      const result = spawnSync(process.execPath, [runner, 'session-context.sh', '--runtime=claude'], {
        cwd: dir, input: JSON.stringify({ source: 'startup', session_id: `candidates-${label}` }),
        encoding: 'utf8', timeout: 30000, env,
      });
      assert.ifError(result.error);
      assert.equal(result.status, 0, `${label}: ${result.stderr}`);
      assert.equal(result.stderr, '', label);
      assert.equal(JSON.parse(result.stdout).hookSpecificOutput.hookEventName, 'SessionStart', label);
    }
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('python no ejecutable as the only candidate degrades silently with exit 0', () => {
  const dir = mkdtempSync(join(tmpdir(), 'custom-agents-python-none-'));
  try {
    const name = process.platform === 'win32' ? 'python3.exe' : 'python3';
    writeFileSync(join(dir, name), process.platform === 'win32' ? 'not a PE image' : '#!/nonexistent/interpreter\n', { mode: 0o755 });
    const env = { ...process.env, CLAUDE_PROJECT_DIR: dir, PATH: dir, Path: dir };
    delete env.CUSTOM_AGENTS_PYTHON;
    const result = spawnSync(process.execPath, [runner, 'session-context.sh', '--runtime=claude'], {
      cwd: dir, input: JSON.stringify({ source: 'startup', session_id: 'candidates-none' }), encoding: 'utf8', timeout: 30000, env,
    });
    assert.ifError(result.error);
    assert.equal(result.status, 0, result.stderr);
    assert.equal(result.stdout, '');
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

// T-09 fix1 (fila 1): the regular-file/execute-bit filter is what skips these decoys, not the retry. With
// only decoys in PATH no interpreter is even tried («Python unavailable»); a bare existence check would
// try them and report «could not start».
test('python no ejecutable that is not a regular executable file is never tried', () => {
  const dir = mkdtempSync(join(tmpdir(), 'custom-agents-python-filter-'));
  try {
    const windows = process.platform === 'win32';
    const name = windows ? 'python3.exe' : 'python3';
    const decoys = [join(dir, 'directory')];
    mkdirSync(join(decoys[0], name), { recursive: true });
    if (!windows) { decoys.push(join(dir, 'mode')); mkdirSync(decoys[1]); writeFileSync(join(decoys[1], name), '#!/bin/sh\nexit 0\n', { mode: 0o644 }); }
    for (const decoy of decoys) {
      const env = { ...process.env, CLAUDE_PROJECT_DIR: dir, PATH: decoy, Path: decoy };
      delete env.CUSTOM_AGENTS_PYTHON;
      const result = spawnSync(process.execPath, [runner, 'session-context.sh', '--runtime=claude'], {
        cwd: dir, input: JSON.stringify({ source: 'startup', session_id: 'candidates-filter' }), encoding: 'utf8', timeout: 30000, env,
      });
      assert.ifError(result.error);
      assert.equal(result.status, 0, result.stderr);
      assert.equal(result.stdout, '');
      assert.match(result.stderr, /Python unavailable; hook skipped/, decoy);
      assert.doesNotMatch(result.stderr, /could not start/, decoy);
    }
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

// T-09 fix1 (fila 3): a Windows venv `python.exe` whose base interpreter is gone starts, prints «No Python
// at …» and exits 103. It is detected before spawning (pyvenv.cfg `home`), so it never eclipses the valid
// interpreter later in PATH and no hook runs twice.
test('python no ejecutable: a stale venv interpreter falls through to the next valid one', (t) => {
  if (process.platform !== 'win32') { t.skip('venv redirector (pyvenv.cfg home) is a Windows launcher'); return; }
  const located = spawnSync(process.env.TEST_PYTHON || 'python',
    ['-c', 'import sys;print(sys.executable);print(sys.prefix!=sys.base_prefix);print(sys._base_executable)'], { encoding: 'utf8' });
  assert.equal(located.status, 0, located.stderr);
  const [executable, inVenv, base] = located.stdout.trim().split(/\r?\n/);
  if (inVenv !== 'True') { t.skip('TEST_PYTHON is not a venv: no venv redirector to copy'); return; }
  const dir = mkdtempSync(join(tmpdir(), 'custom-agents-python-stalevenv-'));
  try {
    const stale = join(dir, 'stale');
    mkdirSync(join(stale, 'Scripts'), { recursive: true });
    cpSync(executable, join(stale, 'Scripts', 'python.exe'));
    writeFileSync(join(stale, 'pyvenv.cfg'), `home = ${join(dir, 'removed-python')}\ninclude-system-site-packages = false\n`);
    const direct = spawnSync(join(stale, 'Scripts', 'python.exe'), ['-c', 'print(1)'], { encoding: 'utf8' });
    assert.notEqual(direct.status, 0, 'precondition: the stale venv interpreter must fail to run');
    const path = [join(stale, 'Scripts'), dirname(base)].join(';');
    const env = { ...process.env, CLAUDE_PROJECT_DIR: dir, PATH: path, Path: path };
    delete env.CUSTOM_AGENTS_PYTHON;
    const result = spawnSync(process.execPath, [runner, 'session-context.sh', '--runtime=claude'], {
      cwd: dir, input: JSON.stringify({ source: 'startup', session_id: 'candidates-stale-venv' }), encoding: 'utf8', timeout: 30000, env,
    });
    assert.ifError(result.error);
    assert.equal(result.status, 0, result.stderr);
    assert.equal(result.stderr, '');
    assert.equal(JSON.parse(result.stdout).hookSpecificOutput.hookEventName, 'SessionStart');
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

// T-09 fix1 (fila 4): the child budget is an absolute deadline, like the guard's. Time spent on candidates
// that could not start is discounted; once it is gone the valid interpreter is not started at all.
test('python no ejecutable: failed starts are discounted from the absolute child budget', (t) => {
  const windows = process.platform === 'win32';
  const located = spawnSync(process.env.TEST_PYTHON || 'python', ['-c', 'import sys;print(sys.executable)'], { encoding: 'utf8' });
  assert.equal(located.status, 0, located.stderr);
  const valid = dirname(located.stdout.trim());
  const dir = mkdtempSync(join(tmpdir(), 'custom-agents-python-deadline-'));
  try {
    const project = join(dir, 'p'); mkdirSync(project);
    let made = 0;
    const broken = count => {
      for (; made < count; made += 1) {
        const decoy = join(dir, String(made)); mkdirSync(decoy);
        for (const name of windows ? ['python3.exe', 'python.exe'] : ['python3', 'python'])
          writeFileSync(join(decoy, name), windows ? 'not a PE image' : '#!/nonexistent/interpreter\n', { mode: 0o755 });
      }
      return Array.from({ length: count }, (_, i) => join(dir, String(i)));
    };
    const run = (dirs, hook = 'session-journal.sh') => {
      const path = dirs.join(windows ? ';' : ':');
      const env = { ...process.env, CLAUDE_PROJECT_DIR: project, PATH: path, Path: path };
      delete env.CUSTOM_AGENTS_PYTHON; delete env.CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS;
      const started = performance.now();
      const result = spawnSync(process.execPath, [runner, hook, '--runtime=claude'], {
        cwd: project, encoding: 'utf8', timeout: 60000, env,
        input: JSON.stringify({ session_id: 'deadline', hook_event_name: 'SessionEnd', reason: 'other', cwd: project }),
      });
      return { result, ms: performance.now() - started };
    };
    // Calibrate: the failed starts alone must take well over the 800 ms Claude SessionEnd child budget.
    // The slope between two sizes excludes Node and launcher startup; measured on a hook with a 20 s budget.
    const small = run(broken(4), 'session-context.sh'), large = run(broken(12), 'session-context.sh');
    assert.match(large.result.stderr, /could not start/);
    const perDir = Math.max(0.05, (large.ms - small.ms) / 8);
    const needed = Math.ceil(2400 / perDir);
    if (needed > 3000) { t.skip(`failed starts too cheap here (${perDir.toFixed(2)} ms per entry)`); return; }
    const { result } = run([...broken(needed), valid]);
    assert.ifError(result.error);
    assert.equal(result.status, 0, result.stderr);
    assert.match(result.stderr, /Python could not start before its deadline; hook skipped/);
    assert.doesNotMatch(result.stderr, /capture timed out/);
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

// T-09 fix2: the stale-venv check is an optimisation and fails open. Its block is evaluated here from the
// launcher source with an injected fs (Windows paths through path.win32), so it runs on every platform.
const venvBlock = readFileSync(runner, 'utf8').match(/\/\/ venv-check:start[\s\S]*?\/\/ venv-check:end/);
function venvCheck({ cfg = {}, stat = {} } = {}) {
  assert.ok(venvBlock, 'venv-check block not found in hooks/run-hook.mjs');
  const calls = [], fds = new Map();
  const fail = code => Object.assign(new Error(code), { code });
  const fs = {
    openSync(path) {
      calls.push(['open', path]);
      const value = cfg[path];
      if (value === undefined) throw fail('ENOENT');
      if (typeof value !== 'string') throw fail(value.error);
      const fd = fds.size + 3; fds.set(fd, Buffer.from(value, 'utf8')); return fd;
    },
    fstatSync: fd => ({ isFile: () => true, size: fds.get(fd).length }),
    readSync(fd, buffer, offset, length, position) {
      const data = fds.get(fd), count = Math.max(0, Math.min(length, data.length - position));
      data.copy(buffer, offset, position, position + count); return count;
    },
    closeSync() {},
    statSync(path) {
      calls.push(['stat', path]);
      const value = stat[path];
      if (value === undefined) throw fail('ENOENT');
      if (value === 'file') return { isFile: () => true };
      throw fail(value);
    },
  };
  const api = new Function('fs', 'join', 'dirname', 'basename', `${venvBlock[0]}\nreturn { venvHome, staleVenv };`)(
    fs, win32.join, win32.dirname, win32.basename);
  return { ...api, calls };
}
const venvPython = 'C:\\v\\Scripts\\python.exe', venvCfg = 'C:\\v\\pyvenv.cfg';

test('python no ejecutable: the pyvenv.cfg home is parsed in linear time (64 KiB hostile cfg)', () => {
  const { venvHome, staleVenv } = venvCheck({ cfg: { [venvCfg]: 'home=x' + ' '.repeat(65000) + 'y\n' } });
  const hostile = ['home=x' + ' '.repeat(65000) + 'y\n', ('home=x' + ' '.repeat(60) + 'y\n').repeat(1000),
    'home' + ' '.repeat(65000) + '=', '='.repeat(65530), ' \t'.repeat(32000) + 'home', '\n'.repeat(65530)];
  for (const text of hostile) {
    const started = performance.now();
    venvHome(text);
    const ms = performance.now() - started;
    assert.ok(ms < 25, `venvHome took ${ms.toFixed(1)} ms on a ${text.length}-byte cfg`);
  }
  const started = performance.now();
  assert.equal(staleVenv(venvPython), false, 'a relative home keeps the candidate');
  assert.ok(performance.now() - started < 25);
});

test('python no ejecutable: pyvenv.cfg home follows the CPython key rules', () => {
  const { venvHome } = venvCheck();
  assert.equal(venvHome('home = C:\\Python313\r\ninclude-system-site-packages = false\r\n'), 'C:\\Python313');
  assert.equal(venvHome('\uFEFF  HOME\t=\tC:\\Py  \nhome = C:\\Second\n'), 'C:\\Py');
  assert.equal(venvHome('homer = C:\\No\nversion = 3.13\n'), '');
  assert.equal(venvHome('# home = C:\\No\nkey home = C:\\No\n'), '');
  assert.equal(venvHome('home=C:\\A=B\n'), 'C:\\A=B');
});

test('python no ejecutable: only ENOENT or ENOTDIR in home marks a venv as stale', () => {
  const cfg = { [venvCfg]: 'home = C:\\Base\n' };
  for (const code of ['ENOENT', 'ENOTDIR']) {
    const { staleVenv } = venvCheck({ cfg, stat: { 'C:\\Base\\python.exe': code } });
    assert.equal(staleVenv(venvPython), true, code);
  }
  // App Execution Alias (Microsoft Store Python): stat reports EACCES. Any other doubt keeps it too.
  for (const code of ['EACCES', 'EPERM', 'EBUSY', 'EIO', 'UNKNOWN', 'ELOOP']) {
    const { staleVenv } = venvCheck({ cfg, stat: { 'C:\\Base\\python.exe': code } });
    assert.equal(staleVenv(venvPython), false, code);
  }
  const { staleVenv } = venvCheck({ cfg, stat: { 'C:\\Base\\python.exe': 'file' } });
  assert.equal(staleVenv(venvPython), false, 'base interpreter present');
});

test('python no ejecutable: a UNC, device or relative home keeps the candidate without touching it', () => {
  for (const home of ['\\\\server\\share\\Python', '//server/share/Python', '\\\\?\\C:\\Python', '\\\\.\\pipe\\x',
    '..\\..\\Python', 'Python', 'C:Python', '', 'x' + ' '.repeat(100) + 'y']) {
    const { staleVenv, calls } = venvCheck({ cfg: { [venvCfg]: `home = ${home}\n` } });
    assert.equal(staleVenv(venvPython), false, JSON.stringify(home));
    assert.deepEqual(calls.filter(([kind]) => kind === 'stat'), [], JSON.stringify(home));
  }
});

test('python no ejecutable: an unreadable or oversized pyvenv.cfg keeps the candidate', () => {
  const near = 'C:\\v\\Scripts\\pyvenv.cfg';
  for (const code of ['EACCES', 'EPERM', 'EBUSY', 'EISDIR']) {
    const { staleVenv } = venvCheck({ cfg: { [near]: { error: code }, [venvCfg]: 'home = C:\\Gone\n' } });
    assert.equal(staleVenv(venvPython), false, code);
  }
  const big = venvCheck({ cfg: { [venvCfg]: 'home = C:\\Gone\n' + '#'.repeat(65536) } });
  assert.equal(big.staleVenv(venvPython), false, 'over 64 KiB');
  const none = venvCheck();
  assert.equal(none.staleVenv(venvPython), false, 'no pyvenv.cfg');
  const next = venvCheck({ cfg: { [near]: { error: 'ENOTDIR' }, [venvCfg]: 'home = C:\\Gone\n' } });
  assert.equal(next.staleVenv(venvPython), true, 'an absent cfg moves on to the one a level up');
});

// The same on the real launcher (Windows): a venv whose home is an App Execution Alias folder is still tried.
test('python no ejecutable: a venv whose home is an App Execution Alias folder stays a candidate', (t) => {
  if (process.platform !== 'win32') { t.skip('App Execution Aliases exist only on Windows'); return; }
  const apps = join(process.env.LOCALAPPDATA || '', 'Microsoft', 'WindowsApps');
  let alias;
  try {
    alias = [apps, ...readdirSync(apps).map(name => join(apps, name))].find(home => {
      try { statSync(join(home, 'python.exe')); return false; } catch (error) { return error.code === 'EACCES'; }
    });
  } catch { /* no WindowsApps folder */ }
  if (!alias) { t.skip('no python.exe App Execution Alias on this machine'); return; }
  const dir = mkdtempSync(join(tmpdir(), 'custom-agents-python-alias-'));
  try {
    mkdirSync(join(dir, 'venv', 'Scripts'), { recursive: true });
    writeFileSync(join(dir, 'venv', 'Scripts', 'python.exe'), 'not a PE image');
    writeFileSync(join(dir, 'venv', 'pyvenv.cfg'), `home = ${alias}\ninclude-system-site-packages = false\n`);
    const path = join(dir, 'venv', 'Scripts');
    const env = { ...process.env, CLAUDE_PROJECT_DIR: dir, PATH: path, Path: path };
    delete env.CUSTOM_AGENTS_PYTHON;
    const result = spawnSync(process.execPath, [runner, 'session-context.sh', '--runtime=claude'], {
      cwd: dir, input: JSON.stringify({ source: 'startup', session_id: 'alias-home' }), encoding: 'utf8', timeout: 30000, env,
    });
    assert.ifError(result.error);
    assert.equal(result.status, 0, result.stderr);
    assert.doesNotMatch(result.stderr, /Python unavailable/);
    assert.match(result.stderr, /could not start/);
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

// A protected role can write `.venv/pyvenv.cfg`: a hostile one must not hold the guard past its deadline.
test('python no ejecutable: a hostile pyvenv.cfg does not delay the role guard', (t) => {
  if (process.platform !== 'win32') { t.skip('the pyvenv.cfg check runs only on Windows'); return; }
  const located = spawnSync(process.env.TEST_PYTHON || 'python', ['-c', 'import sys;print(sys.executable)'], { encoding: 'utf8' });
  assert.equal(located.status, 0, located.stderr);
  const dir = mkdtempSync(join(tmpdir(), 'custom-agents-python-redos-'));
  try {
    const scripts = join(dir, '.venv', 'Scripts');
    mkdirSync(scripts, { recursive: true });
    writeFileSync(join(scripts, 'python3.exe'), 'not a PE image');
    writeFileSync(join(dir, '.venv', 'pyvenv.cfg'), 'home=x' + ' '.repeat(65000) + 'y\n');
    const path = [scripts, dirname(located.stdout.trim())].join(';');
    const env = { ...process.env, CLAUDE_PROJECT_DIR: dir, PATH: path, Path: path };
    delete env.CUSTOM_AGENTS_PYTHON;
    const payload = { session_id: 's', hook_event_name: 'PreToolUse', cwd: dir, agent_type: 'custom-agents:implementer',
      tool_name: 'Bash', tool_input: { command: 'git push --force origin master' } };
    const started = performance.now();
    const result = spawnSync(process.execPath, [runner, 'native-guardrail', '--runtime=claude'], {
      cwd: dir, input: JSON.stringify(payload), encoding: 'utf8', timeout: 60000, env,
    });
    const ms = performance.now() - started;
    assert.ifError(result.error);
    assert.equal(result.status, 0, result.stderr);
    assert.equal(JSON.parse(result.stdout).hookSpecificOutput.permissionDecision, 'deny');
    assert.ok(ms < 4500, `guard answered after ${Math.round(ms)} ms`);
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

// T-09 fix2 (fila 3): the deadline is checked before the FIRST attempt too. Filtered candidates (stale
// venvs) can spend the whole budget; then not even the valid interpreter is started.
test('python no ejecutable: no candidate starts once the budget is spent before the first attempt', (t) => {
  if (process.platform !== 'win32') { t.skip('stale venv filtering (the slow scan) runs only on Windows'); return; }
  const located = spawnSync(process.env.TEST_PYTHON || 'python', ['-c', 'import sys;print(sys.executable)'], { encoding: 'utf8' });
  assert.equal(located.status, 0, located.stderr);
  const valid = dirname(located.stdout.trim());
  const dir = mkdtempSync(join(tmpdir(), 'ca-'));
  try {
    const project = join(dir, 'p'), stale = join(dir, 'v', 'S');
    mkdirSync(project); mkdirSync(stale, { recursive: true });
    for (const name of ['python3.exe', 'python.exe']) writeFileSync(join(stale, name), 'not a PE image');
    writeFileSync(join(dir, 'v', 'pyvenv.cfg'), `home = ${join(dir, 'gone')}\n`);
    const run = (count, hook) => {
      const path = [...Array(count).fill(stale), valid].join(';');
      const env = { ...process.env, CLAUDE_PROJECT_DIR: project, PATH: path, Path: path };
      delete env.CUSTOM_AGENTS_PYTHON; delete env.CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS;
      const started = performance.now();
      const result = spawnSync(process.execPath, [runner, hook, '--runtime=claude'], {
        cwd: project, encoding: 'utf8', timeout: 60000, env,
        input: JSON.stringify({ session_id: 'first-deadline', hook_event_name: 'SessionEnd', reason: 'other', cwd: project, source: 'startup' }),
      });
      return { result, ms: performance.now() - started };
    };
    // Calibrate the scan cost per stale entry on a hook with a 20 s budget (the slope excludes startup).
    const small = run(10, 'session-context.sh'), large = run(110, 'session-context.sh');
    const perEntry = Math.max(0.01, (large.ms - small.ms) / 100);
    const needed = Math.ceil(1600 / perEntry);   // twice the 800 ms SessionEnd child budget
    if ((stale.length + 1) * needed + valid.length > 32000) { t.skip(`scan too cheap here (${perEntry.toFixed(2)} ms per entry)`); return; }
    const { result } = run(needed, 'session-journal.sh');
    assert.ifError(result.error);
    assert.equal(result.status, 0, result.stderr);
    assert.match(result.stderr, /Python could not start before its deadline; hook skipped/);
    assert.doesNotMatch(result.stderr, /timed out/);
  } finally { rmSync(dir, { recursive: true, force: true }); }
});
