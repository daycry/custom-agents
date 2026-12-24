// Shared launcher for Claude Code, Codex and OpenCode. No shell interprets the payload.
import { spawn, spawnSync } from 'node:child_process';
import { accessSync, constants, closeSync, existsSync, fstatSync, lstatSync, mkdirSync, openSync, readFileSync, readSync, statSync } from 'node:fs';
import { basename, dirname, delimiter, join, resolve, relative, isAbsolute, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

// child-budget:start — child budget per hook; tests/hook-budget.test.mjs evaluates this block.
// Native guard registrations also leave room for launcher startup and confirmed tree cleanup;
// capture does no deferred work. SessionEnd in Claude Code has a 1.5 s global budget by default
// and a plugin's `timeout` does not raise it (code.claude.com/docs/en/hooks, «SessionEnd»,
// 2026-10-14). The user can raise it with CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS; then this hook
// may run up to its declared `timeout: 5`.
const SESSION_END_DEFAULT_MS = 1500;
const SESSION_END_HOOK_TIMEOUT_MS = 5000;   // hooks/hooks.json SessionEnd `timeout: 5`
const LAUNCHER_MARGIN_MS = 700;             // launcher startup + tree cleanup inside the budget
const SESSION_END_CHILD_MS = 800;           // SESSION_END_DEFAULT_MS - LAUNCHER_MARGIN_MS

function sessionEndBudgetMs(env) {
  const raw = env.CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS;
  if (typeof raw !== 'string' || !/^[0-9]{1,7}$/.test(raw)) return SESSION_END_DEFAULT_MS;
  return Math.max(SESSION_END_DEFAULT_MS, Number(raw));
}

function childBudgetMs(hook, runtime, env) {
  if (hook === 'native-guardrail') return 4500;
  if (hook === 'agent-activity') return 2000;
  if (hook !== 'session-journal.sh') return 20000;
  // fix16 (gap 22): OpenCode no impone plazo al hook de captura (su catalogo declara 20 s): 8 s de presupuesto del producto (con 12 bucles de CPU la captura
  // real tardaba 2,96-3,32 s y se perdia a los 2,2 s). Codex y los plazos del anfitrion (800 ms de SessionEnd de Claude Code, 4.500 ms del guard) no se tocan.
  if (runtime === '--runtime=opencode') return 8000;
  if (runtime !== '--runtime=claude') return 2200;
  const budget = Math.min(sessionEndBudgetMs(env), SESSION_END_HOOK_TIMEOUT_MS);
  return Math.max(SESSION_END_CHILD_MS, budget - LAUNCHER_MARGIN_MS);
}

// fix17 (gap 20): la confirmacion de la limpieza de los hooks informativos de OpenCode (que no impone plazo) toma lo que queda de la ventana de 20 s del catalogo del adaptador, que corre
// desde que lanza este launcher (`performance.now()` cuenta desde el arranque del proceso): arranque + captura (8 s) + confirmacion caben en 20 s POR CONSTRUCCION, con un tope de 10 s y un
// minimo de 250 ms. El guard y los demas runtimes conservan 500 ms: su plazo lo impone el anfitrion.
const OPENCODE_CATALOG_MS = 20000;
function cleanupConfirmationMs(runtime, guard, uptimeMs) {
  if (runtime !== '--runtime=opencode' || guard) return 500;
  return Math.max(250, Math.min(10000, OPENCODE_CATALOG_MS - 1000 - uptimeMs));
}
// child-budget:end
const START_FAILED = Symbol('start-failed');   // launch(): the interpreter never started (T-09)
const JOB_EMPTY = 1 << 24;   // hooks/runtime-supervisor.py JOB_EMPTY (H-29): the job holds no other process

// activity-optin:start — agent-activity shortcut (panel-redesign T-46, design O5). Without
// `sesion.actividad === true` in .claude/dev.json no Python process is started. The store checks
// the opt-in again (defence in depth, CA-20). Absent, unreadable, non-regular, larger than 64 KiB
// or invalid JSON means disabled. tests/hook-budget.test.mjs evaluates this block with node:fs.
const ACTIVITY_CONFIG_MAX = 65536;

function activityEnabled(path, key = 'actividad') {
  let fd;
  try {
    fd = fs.openSync(path, 'r');
    const info = fs.fstatSync(fd);
    if (!info.isFile() || info.size > ACTIVITY_CONFIG_MAX) return false;
    const buffer = Buffer.alloc(ACTIVITY_CONFIG_MAX + 1);
    let size = 0, read;
    while (size < buffer.length && (read = fs.readSync(fd, buffer, size, buffer.length - size, size)) > 0) size += read;
    if (size > ACTIVITY_CONFIG_MAX) return false;
    const text = new TextDecoder('utf-8', { fatal: true }).decode(buffer.subarray(0, size)); // drops a leading BOM
    const config = JSON.parse(text);
    if (!config || typeof config !== 'object' || Array.isArray(config)) return false;
    const session = config.sesion;
    return !!session && typeof session === 'object' && !Array.isArray(session) && session[key] === true;
  } catch { return false; }
  finally { if (fd !== undefined) try { fs.closeSync(fd); } catch { /* already closed */ } }
}
// activity-optin:end

// native-prefilter:start
const GUARD_INPUT_MAX = 65536;
// --8<-- native protected role selection
const PROTECTED_GUARD_ROLES = ['implementer', 'architect'];

function nativeProtectedIDs(mapping, runtime) {
  const roles = mapping?.runtimes?.[runtime];
  if (!['claude', 'codex', 'opencode'].includes(runtime) || mapping?.schema_version !== 1
      || !Object.hasOwn(mapping?.runtimes || {}, runtime)
      || !roles || typeof roles !== 'object' || Array.isArray(roles)
      || PROTECTED_GUARD_ROLES.some(role => !Object.hasOwn(roles, role) || typeof roles[role] !== 'string' || !roles[role])) return null;
  const ids = new Set(PROTECTED_GUARD_ROLES.map(role => roles[role]));
  return ids.size === PROTECTED_GUARD_ROLES.length ? ids : null;
}
// --8<-- fin native protected role selection

function guardNeedsPython(payload, runtime, path) {
  let fd;
  try {
    if (!['claude', 'codex', 'opencode'].includes(runtime)
        || !payload || typeof payload !== 'object' || Array.isArray(payload)) return true;
    // Nonblocking/no-follow flags keep uncertain file types on the contained Python path.
    const flags = fs.constants.O_RDONLY | (fs.constants.O_NONBLOCK || 0) | (fs.constants.O_NOFOLLOW || 0);
    fd = fs.openSync(path, flags);
    const info = fs.fstatSync(fd);
    if (!info.isFile() || info.size > GUARD_INPUT_MAX) return true;
    const buffer = Buffer.alloc(GUARD_INPUT_MAX + 1);
    let size = 0, read;
    while (size < buffer.length && (read = fs.readSync(fd, buffer, size, buffer.length - size, size)) > 0) size += read;
    if (size > GUARD_INPUT_MAX) return true;
    const mapping = JSON.parse(new TextDecoder('utf-8', {fatal: true, ignoreBOM: true}).decode(buffer.subarray(0, size)));
    const ids = nativeProtectedIDs(mapping, runtime);
    if (!ids) return true;
    const key = runtime === 'opencode' ? 'agent' : 'agent_type';
    if (!Object.hasOwn(payload, key)) return false;
    const identity = payload[key];
    return typeof identity !== 'string' || ids.has(identity);
  } catch { return true; }
  finally { if (fd !== undefined) try { fs.closeSync(fd); } catch { /* already closed */ } }
}
// native-prefilter:end

// Over GUARD_INPUT_MAX the role key is looked for in the WHOLE stream, with no size bound (T-06 fix8, gap 5): the key order
// of a runtime payload is not a contract, so `agent_type`/`agent` may come after `tool_input`. Constant memory: the launcher
// keeps only the first GUARD_INPUT_MAX + 1 bytes for the child plus a sliding window of the last GUARD_WINDOW bytes, so a key
// split across two reads is still found. Same pattern and same identity policy as `protectedRoleOf`.
const GUARD_WINDOW = 1024;   // longer than any match: key + 64 blanks + `:` + 64 blanks + up to 256 escaped characters + quotes

function makeRoleScanner(name) {
  const key = name === 'opencode' ? 'agent' : 'agent_type';
  let roles = null, ids = null, tail = '', found = null;
  try {
    const mapping = JSON.parse(readFileSync(join(root, 'agent-kits', 'shared', 'native-roles.json'), 'utf8'));
    roles = mapping?.runtimes?.[name]; ids = nativeProtectedIDs(mapping, name);
  } catch { /* unreadable map: no role can be named */ }
  const pattern = new RegExp('"' + key + '"[ \\t\\n\\r]{0,64}:[ \\t\\n\\r]{0,64}("(?:[^"\\\\\\r\\n]|\\\\.){0,256}")', 'g');
  return {
    feed(chunk) {
      if (found || !ids || !roles) return;
      try {
        const text = tail + chunk.toString('latin1');
        tail = text.slice(-GUARD_WINDOW);
        for (const match of text.matchAll(pattern)) {
          let identity;
          try { identity = JSON.parse(match[1]); } catch { continue; }
          const role = PROTECTED_GUARD_ROLES.find(r => typeof identity === 'string' && ids.has(identity) && roles[r] === identity) ?? null;
          if (role) { found = role; return; }
        }
      } catch { /* a scanning failure leaves normal permissions, as before */ }
    },
    get role() { return found; },
  };
}

function readGuardInput(deadline, scanner) {
  return new Promise(resolve => {
    const head = [];
    let kept = 0, total = 0, finished = false;
    const finish = available => {
      if (finished) return;
      finished = true; clearTimeout(timer);
      process.stdin.off('data', data); process.stdin.off('end', end); process.stdin.off('error', error);
      // Drain anything still arriving without retaining it or keeping the launcher alive after its child.
      process.stdin.resume(); process.stdin.unref?.();
      resolve({available, raw: Buffer.concat(head, kept), total});
    };
    const data = chunk => {
      total += chunk.length;
      scanner.feed(chunk);
      const part = chunk.subarray(0, Math.max(0, GUARD_INPUT_MAX + 1 - kept));
      if (part.length) { head.push(part); kept += part.length; }
    };
    const end = () => finish(true), error = () => finish(false);
    const timer = setTimeout(() => finish(false), Math.max(0, deadline - performance.now()));
    process.stdin.on('error', () => {});
    process.stdin.on('data', data); process.stdin.once('end', end); process.stdin.once('error', error);
  });
}

const fs = { constants, closeSync, fstatSync, openSync, readSync, statSync };
const here = dirname(fileURLToPath(import.meta.url));
const root = dirname(here);
const known = new Set(['session-journal.sh', 'user-prompt-capture.sh', 'session-context.sh',
  'subagent-progress.sh', 'mark-docs-pending.sh', 'ledger-lint-warn.sh', 'progress-line.sh', 'ledger-post.py',
  'implementer-guardrail.sh', 'architect-guardrail.sh', 'native-guardrail', 'agent-activity', 'post-edit', 'file-context']);
const hook = process.argv[2];
const runtime = process.argv[3] || '--runtime=claude';
const activity = hook === 'agent-activity';
const fileContext = hook === 'file-context';
// plugin-audit-2 T-24 (4.8): `post-edit` is the single registered edit handler. It marks documentation inside this
// launcher and starts `ledger-post.py` only for a roadmap `tasks.md`; the two separate targets stay for OpenCode.
const postEdit = hook === 'post-edit';
const ledgerHook = hook === 'ledger-post.py' || postEdit;
const warn = message => { if (!activity && !fileContext) process.stderr.write(`custom-agents hooks: ${message}\n`); };
const windows = process.platform === 'win32';
// Programs come only from absolute PATH entries. Every spawn below gets a path of its own; the
// variable and the filtered PATH are for the children, which inherit both.
process.env.NoDefaultCurrentDirectoryInExePath = '1';
if (process.env.PATH !== undefined) process.env.PATH = pathEntries(process.env.PATH).join(delimiter) || sep;
const env = { ...process.env, CLAUDE_PLUGIN_ROOT: root, PYTHONIOENCODING: 'utf-8:replace', NoDefaultCurrentDirectoryInExePath: '1' };
const guard = hook === 'native-guardrail';
const guardMessage = 'custom-agents: role guard unavailable; normal permissions continue';
const guardDiagnostics = new Set(['input-unrecognized', 'role-map-unavailable', 'guardrails-disabled',
  'branch-unavailable', 'evaluator-unavailable', 'input-too-large', 'input-invalid-json', 'input-unavailable']);
let guardEmitted = false;
let guardRole = null;   // protected role of the payload (ADR-023), known as soon as the input is captured

// Fail closed for the protected role (T-06 fix6, point 1): when the evaluator cannot decide (deadline, input over
// 64 KiB, error, missing interpreter) the launcher DENIES for `implementer`/`architect` and keeps `continue` for
// every other identity. The role comes from the complete payload or, over 64 KiB, from an identity key found by one
// bounded regex scan of the whole stream (no JSON parse of it; a quoted value cannot forge the key because JSON
// escapes its quotes, and a nested repeat of the key can only make the guard stricter).
function protectedRoleOf(raw, runtime) {
  try {
    const name = runtime.slice('--runtime='.length), key = name === 'opencode' ? 'agent' : 'agent_type';
    const mapping = JSON.parse(readFileSync(join(root, 'agent-kits', 'shared', 'native-roles.json'), 'utf8'));
    const roles = mapping?.runtimes?.[name], ids = nativeProtectedIDs(mapping, name);
    if (!roles || !ids || !raw || !raw.length) return null;
    const text = new TextDecoder('utf-8').decode(raw);
    const roleOf = identity => PROTECTED_GUARD_ROLES.find(role => typeof identity === 'string' && ids.has(identity) && roles[role] === identity) ?? null;
    if (raw.length <= GUARD_INPUT_MAX) {
      try { return roleOf(JSON.parse(text)?.[key]); } catch { /* truncated or invalid: scan below */ }
    }
    const pattern = new RegExp('"' + key + '"[ \\t\\n\\r]{0,64}:[ \\t\\n\\r]{0,64}("(?:[^"\\\\\\r\\n]|\\\\.){0,256}")', 'g');
    for (const found of text.matchAll(pattern)) {
      let identity;
      try { identity = JSON.parse(found[1]); } catch { continue; }
      const role = roleOf(identity);
      if (role) return role;
    }
    return null;
  } catch { return null; }
}

function emitGuard(result, why = 'guard-unavailable') {
  if (guardEmitted) return;
  guardEmitted = true;
  const value = result || (guardRole
    ? { decision: 'deny', role: guardRole, diagnostic: null,
        reason: `custom-agents: the ${guardRole} role guard could not decide (${why}), so the call is denied — retry with a smaller payload (split the command, or the file content, into several shorter operations); the user can run it by hand.` }
    : { decision: 'continue', role: null, reason: null, diagnostic: 'guard-unavailable' });
  if (runtime === '--runtime=opencode') {
    process.stdout.write(JSON.stringify(value) + '\n');
    return;
  }
  const output = {};
  if (value.decision === 'deny') output.hookSpecificOutput = { hookEventName: 'PreToolUse',
    permissionDecision: 'deny', permissionDecisionReason: value.reason };
  if (value.diagnostic) output.systemMessage = value.diagnostic === 'guardrails-disabled'
    ? 'custom-agents: role guards disabled by project configuration' : guardMessage;
  if (Object.keys(output).length) process.stdout.write(JSON.stringify(output) + '\n');
}

function guardResult(output) {
  try {
    const value = JSON.parse(output);
    if (!value || typeof value !== 'object' || Array.isArray(value)
      || !['deny', 'continue'].includes(value.decision)
      || ![null, 'implementer', 'architect'].includes(value.role)
      || !(value.diagnostic === null || guardDiagnostics.has(value.diagnostic))) return null;
    if (value.decision === 'deny') {
      if (!value.role || typeof value.reason !== 'string' || !value.reason.trim() || [...value.reason].length > 2048) return null;
    } else if (value.reason !== null) return null;
    return { decision: value.decision, role: value.role, reason: value.reason, diagnostic: value.diagnostic };
  } catch { return null; }
}

// Only absolute PATH entries: empty or relative ones (`.`, `bin`, `C:bin`) resolve against the
// project cwd, where an untrusted repository could plant an interpreter (review attempt 3, C6).
// An entry is used exactly as it was checked: only Windows allows quotes and blanks around it.
function pathEntries(path) {
  return path.split(delimiter).map(dir => windows ? dir.trim().replace(/^"|"$/g, '') : dir)
    .filter(dir => windows ? /^(?:[A-Za-z]:[\\/]|[\\/]{2})/.test(dir) : isAbsolute(dir));
}

// T-09 (auditoria-astra): a candidate must be a regular file; on POSIX the user also needs its execute
// bit (Windows has none), and on Windows a stale venv redirector is skipped. A directory, a `python3`
// without `x` or a venv whose base Python is gone no longer eclipses a valid interpreter later in PATH.
// T-09 fix2: only «does not exist» rejects; any other stat error on Windows (EACCES, EPERM, …) leaves the
// decision to spawn, whose start failure is retried. The venv check applies to Python candidates only.
function startable(path) {
  try {
    if (!statSync(path).isFile()) return false;
  } catch (error) { return windows && !VENV_ABSENT.has(error.code); }
  try {
    if (!windows) accessSync(path, constants.X_OK);
  } catch { return false; }
  return !windows || !/^python/i.test(basename(path)) || !staleVenv(path);
}

// venv-check:start — stale Windows venv detection; tests/hook-runtime.test.mjs evaluates this block with an
// injected `fs` and path functions.
// T-09 fix1: a Windows venv `python.exe` is a redirector to the `home` of its pyvenv.cfg (next to it or one
// level up, the first found). With that interpreter gone it starts, prints «No Python at …» and exits 103,
// so the start-failure retry cannot see it, and retrying on a 103 would re-run a hook that really failed
// with that code (and lose the stdin it consumed). Reading the cfg before spawning decides without running
// anything.
// T-09 fix2: it is only an optimisation, so it fails open and its synchronous work is bounded: one read of
// at most 64 KiB, a linear parse, and at most two stats, only of a local drive path. The candidate is
// dropped only when the base interpreter is certainly gone (ENOENT/ENOTDIR for both names); an unreadable
// or oversized cfg, a cfg without `home`, a UNC, device or relative `home`, or any other error (App
// Execution Aliases give EACCES) keeps it.
const VENV_CFG_MAX = 65536;
const VENV_ABSENT = new Set(['ENOENT', 'ENOTDIR']);

// CPython's rule: the first `key = value` line whose key, trimmed and case-folded, is `home`.
function venvHome(text) {
  for (const line of text.split('\n')) {
    const equal = line.indexOf('=');
    if (equal >= 0 && line.slice(0, equal).trim().toLowerCase() === 'home') return line.slice(equal + 1).trim();
  }
  return '';
}

// The cfg text; null when it does not exist (try the next location); undefined when it cannot be used.
function venvConfig(path) {
  let fd;
  try { fd = fs.openSync(path, 'r'); }
  catch (error) { return VENV_ABSENT.has(error.code) ? null : undefined; }
  try {
    if (!fs.fstatSync(fd).isFile()) return undefined;
    const buffer = Buffer.alloc(VENV_CFG_MAX + 1);
    let size = 0;
    for (let read; size < buffer.length && (read = fs.readSync(fd, buffer, size, buffer.length - size, size)); ) size += read;
    return size > VENV_CFG_MAX ? undefined : buffer.toString('utf8', 0, size);
  } catch { return undefined; }
  finally { try { fs.closeSync(fd); } catch { /* Best effort. */ } }
}

function staleVenv(path) {
  for (const cfg of [join(dirname(path), 'pyvenv.cfg'), join(dirname(dirname(path)), 'pyvenv.cfg')]) {
    const text = venvConfig(cfg);
    if (text === null) continue;
    if (text === undefined) return false;
    const home = venvHome(text);
    if (!/^[A-Za-z]:[\\/]/.test(home)) return false;
    return [basename(path), 'python.exe'].every(name => {
      try { fs.statSync(join(home, name)); return false; }
      catch (error) { return VENV_ABSENT.has(error.code); }
    });
  }
  return false;
}
// venv-check:end

// Lazy: the usual case stops at the first PATH entry that holds the program. With a deadline, the scan
// stops once it is spent (T-09 fix2): skipped candidates cannot hold the hook past its budget.
// `everywhere` keeps the Windows folders that a search by a default name skips.
function* candidates(names, deadline = Infinity, everywhere = false) {
  for (const dir of pathEntries(env.PATH || env.Path || '')) {
    if (performance.now() >= deadline) return;
    for (const name of names) {
      const path = join(dir, name);
      if ((!windows || everywhere || !/[/\\](WindowsApps|System32)[/\\]/i.test(path)) && startable(path)) yield path;
    }
  }
}

function first(iterable) {
  for (const value of iterable) return value;
  return undefined;
}

// Interpreters in preference order. An explicit CUSTOM_AGENTS_PYTHON is the only one tried (a bare name is
// looked up in PATH, with the extensions Windows itself would add); otherwise
// main() moves on to the next one when a candidate fails to start (T-09). The `py.exe` query (Windows
// fallback) is bounded by what is left of the hook deadline.
function* interpreters(override, deadline) {
  if (override) {
    const names = windows ? [...(override.includes('.') ? [override] : []), `${override}.com`, `${override}.exe`] : [override];
    const command = /[\\/]/.test(override) ? override : first(candidates(names, deadline, true));
    if (command) yield { command, args: [] };
    return;
  }
  for (const command of candidates(windows ? ['python3.exe', 'python.exe'] : ['python3', 'python'], deadline)) yield { command, args: [] };
  if (windows) {
    const launcher = first(candidates(['py.exe']));
    const left = Math.min(500, Math.floor(deadline - performance.now()));
    if (launcher && left > 0) {
      const result = spawnSync(launcher, ['-3', '-c', 'import sys;print(sys.executable)'],
        { encoding: 'utf8', timeout: left, windowsHide: true });
      const executable = result.stdout?.trim();
      if (result.status === 0 && executable && existsSync(executable)) yield { command: executable, args: [] };
    }
  }
}

function postPaths(payload) {
  const value = payload?.tool_input;
  if (!value || typeof value !== 'object' || Array.isArray(value)) return null;
  const paths = [];
  if ('file_path' in value) {
    if (typeof value.file_path !== 'string' || !value.file_path || /[\r\n]/.test(value.file_path)) return null;
    paths.push(value.file_path);
  }
  if ('edits' in value) {
    if (!Array.isArray(value.edits)) return null;
    for (const edit of value.edits) {
      if (!edit || typeof edit !== 'object' || Array.isArray(edit)) return null;
      if (!('file_path' in edit)) {
        if (!('file_path' in value)) return null;
        continue; // Standard MultiEdit content changes share the top-level path.
      }
      if (typeof edit.file_path !== 'string' || !edit.file_path || /[\r\n]/.test(edit.file_path)) return null;
      paths.push(edit.file_path);
    }
  }
  return paths.length ? paths : null;
}

function postApplies(paths, kind = hook) {
  const project=resolve(env.CLAUDE_PROJECT_DIR || process.cwd());
  return paths.some(path => {
    const local=relative(project,resolve(project,path.replaceAll('\\','/')));
    if(isAbsolute(local) || local==='..' || local.startsWith('..'+sep))return false;
    const value=local.split(sep).join('/');
    if(kind==='mark-docs-pending.sh')return value.startsWith('docs/')
      && !value.startsWith('docs/security-scan/') && !value.startsWith('docs/confluence/');
    return value.startsWith('docs/roadmap/') && value.split('/').at(-1)==='tasks.md';
  });
}


function markDocumentation() {
  const directory = join(env.CLAUDE_PROJECT_DIR || process.cwd(), '.claude');
  let fd;
  try {
    try { mkdirSync(directory); }
    catch (error) { if (error.code !== 'EEXIST') throw error; }
    const info = lstatSync(directory);
    if (!info.isDirectory() || info.isSymbolicLink()) throw new Error('unsafe state directory');
    const marker = join(directory, '.confluence-pending');
    try {
      // Never truncate an existing file or follow a marker link. An already empty
      // regular marker is the complete state; no interpreter or child is needed.
      fd = openSync(marker, constants.O_WRONLY | constants.O_CREAT | constants.O_EXCL, 0o600);
    } catch (error) {
      if (error.code !== 'EEXIST') throw error;
      const previous = lstatSync(marker);
      if (!previous.isFile() || previous.isSymbolicLink() || previous.size !== 0) throw error;
    }
  } catch { warn('documentation marker unavailable; hook skipped'); }
  finally { if (fd !== undefined) try { closeSync(fd); } catch { /* Best-effort informative hook. */ } }
}

async function main() {
  if (!known.has(hook)) { warn('unknown hook'); return; }
  if (!['--runtime=claude', '--runtime=codex', '--runtime=opencode'].includes(runtime)) {
    warn('unknown runtime'); return;
  }
  env.CUSTOM_AGENTS_RUNTIME = runtime.slice('--runtime='.length);
  if ((fileContext && runtime === '--runtime=opencode') ||
      ((activity || fileContext) && !activityEnabled(join(env.CLAUDE_PROJECT_DIR || process.cwd(), '.claude', 'dev.json'),
        fileContext ? 'contextoFichero' : 'actividad'))) {
    // Drain the payload so a large one never meets a closed pipe; the runtime closes stdin after writing.
    process.stdin.on('error', () => {});
    process.stdin.resume();
    setTimeout(() => process.exit(0), 1000).unref();
    return;
  }
  const post = ['mark-docs-pending.sh', 'ledger-lint-warn.sh', 'progress-line.sh', 'ledger-post.py', 'post-edit'].includes(hook);
  let input, guardDeadline;
  if (guard) {
    guardDeadline = performance.now() + childBudgetMs(hook, runtime, process.env);
    const scanner = makeRoleScanner(runtime.slice('--runtime='.length));
    const captured = await readGuardInput(guardDeadline, scanner);
    input = captured.raw;
    // Over 64 KiB the role comes from the scan of the whole stream; otherwise (or if the read was cut short) from the payload.
    guardRole = captured.total > GUARD_INPUT_MAX ? scanner.role : (protectedRoleOf(input, runtime) ?? scanner.role);
    if (!captured.available) { warn('role guard input unavailable or timed out'); emitGuard(null, 'input-unavailable'); return; }
    if (input.length > GUARD_INPUT_MAX && guardRole) {
      // Over 64 KiB the guard cannot evaluate the payload: the protected role is denied without starting the child
      // (the key may sit after `tool_input`, beyond what the child receives); every other identity keeps the
      // evaluator's own `input-too-large` diagnostic and normal permissions.
      emitGuard(null, 'input over 64 KiB');
      return;
    }
    if (input.length > GUARD_INPUT_MAX) input = input.subarray(0, GUARD_INPUT_MAX + 1);
    if (input.length <= GUARD_INPUT_MAX) {
      try {
        const payload = JSON.parse(new TextDecoder('utf-8', {fatal: true, ignoreBOM: true}).decode(input));
        if (!guardNeedsPython(payload, runtime.slice('--runtime='.length), join(root, 'agent-kits', 'shared', 'native-roles.json'))) {
          emitGuard({decision: 'continue', role: null, reason: null, diagnostic: null});
          return;
        }
      } catch { /* Invalid encoding/JSON keeps the Python diagnostic and its input limit. */ }
    }
  }
  if (post) {
    process.stdin.setEncoding('utf8');
    input = '';
    for await (const chunk of process.stdin) input += chunk;
    try {
      const payload = JSON.parse(input);
      let paths;
      if (payload.tool_name === 'apply_patch' && typeof payload.tool_input?.command === 'string') {
        const normalized = [...payload.tool_input.command.matchAll(/^\*\*\* (?:Add File: |Update File: |Delete File: |Move to: )([^\r\n]+)$/gm)]
          .map(match => match[1].replaceAll('\\', '/'));
        payload.tool_input = { edits: [...new Set(normalized)].map(file_path => ({ file_path })) };
        input = JSON.stringify(payload);
        paths = normalized.length ? normalized : null;
      } else paths = postPaths(payload);
      if (postEdit) {
        if (!paths) warn('documentation paths unavailable; hook skipped');
        else {
          if (postApplies(paths, 'mark-docs-pending.sh')) markDocumentation();
          if (!postApplies(paths, 'ledger-post.py')) return;
        }
      } else if (paths && !postApplies(paths)) return;
      if (hook === 'mark-docs-pending.sh') {
        if (paths) markDocumentation();
        else warn('documentation paths unavailable; hook skipped');
        return;
      }
    } catch {
      if (hook === 'mark-docs-pending.sh' || postEdit) warn('documentation input unavailable; hook skipped');
      if (hook === 'mark-docs-pending.sh') return;
      // Other hooks (and the ledger half of post-edit) retain their existing conservative fallback.
    }
  }
  // Builds the child invocation for one interpreter; null when Bash is missing.
  const invocation = py => {
    let command, args;
    // Capture and native guards use contained Python without shell startup.
    // T-14: SubagentStop (H-30) and the prompt capture (H-31) also run in one contained Python.
    if (guard || activity || fileContext || hook === 'session-journal.sh' || hook === 'user-prompt-capture.sh' || ledgerHook
        || hook === 'session-context.sh' || hook === 'subagent-progress.sh') {
      command = py.command;
      args = fileContext
        ? [...py.args, '-I', '-S', ...(!windows ? ['-B'] : []), join(root, 'agent-kits', 'shared', 'file-context.py')]
        : activity
        ? [...py.args, '-I', '-S', ...(!windows ? ['-X', 'utf8', '-B'] : []), join(root, 'agent-kits', 'shared', 'agent-activity-store.py'),
          '--runtime', runtime.slice('--runtime='.length), '--root', env.CLAUDE_PROJECT_DIR || process.cwd()]
        : ledgerHook
        ? [...py.args, '-I', '-S', join(here, 'ledger-post.py')]
        : hook === 'session-context.sh'
        ? [...py.args, '-I', '-S', join(here, 'session-context.py'), runtime]
        : hook === 'subagent-progress.sh'
        ? [...py.args, '-I', '-S', join(here, 'subagent-progress.py')]
        : guard
        ? [...py.args, '-I', '-S', join(root, 'agent-kits', 'shared', 'native-guardrail.py'),
          '--runtime', runtime.slice('--runtime='.length), '--output', 'structured']
        : hook === 'session-journal.sh'
        ? [...py.args, '-I', '-S', join(root, 'agent-kits', 'shared', 'journal-capture.py')]
        : [...py.args, '-I', '-S', join(root, 'agent-kits', 'shared', 'journal-prompt.py')];
      if (guard) args.push('--project-dir', env.CLAUDE_PROJECT_DIR || process.cwd());
      else if (activity) { /* The activity root is explicit above. */ }
      else if (env.CLAUDE_PROJECT_DIR) args.push('--root', env.CLAUDE_PROJECT_DIR);
    } else {
      command = first(candidates([windows ? 'bash.exe' : 'bash']));
      if (!command) return null;
      env.CUSTOM_AGENTS_PYTHON = windows ? py.command.replaceAll('\\', '/') : py.command;
      if (windows) {
        env.CLAUDE_PLUGIN_ROOT = root.replaceAll('\\', '/');
        if (env.CLAUDE_PROJECT_DIR) env.CLAUDE_PROJECT_DIR = env.CLAUDE_PROJECT_DIR.replaceAll('\\', '/');
      }
      args = [join(here, 'runtime-entry.sh'), hook];
      if (hook === 'session-context.sh') args.push(runtime);
    }
    if (windows) {
      const mode = guard || activity || fileContext || ledgerHook || ['session-journal.sh', 'user-prompt-capture.sh', 'session-context.sh',
        'subagent-progress.sh'].includes(hook) ? 'python' : 'exec';
      args = [...py.args, '-I', '-S', ...((activity || fileContext) ? ['-X', 'utf8', '-B'] : []), join(here, 'runtime-supervisor.py'), 'run', String(process.pid), mode, command, ...args];
      command = py.command;
    }
    return { command, args };
  };
  // T-09 fix1: one absolute deadline for every attempt, like the guard's: the time spent on candidates
  // that could not start is discounted from the child budget, and none is started once it is spent.
  const deadline = guard ? guardDeadline : performance.now() + childBudgetMs(hook, runtime, process.env);
  // T-09 fix2: the deadline is checked before EVERY attempt, the first included, and once the candidate
  // scan stops on it (with or without attempts) nothing else is started.
  let tried = 0;
  for (const py of interpreters(env.CUSTOM_AGENTS_PYTHON, deadline)) {
    if (performance.now() >= deadline) break;
    const call = invocation(py);
    if (!call) { warn(`${windows ? 'Git ' : ''}Bash unavailable; hook skipped`); return; }
    // Only an interpreter that never started is retried; a missing Bash is not a Python problem.
    if (await launch(py, call.command, call.args, call.command === py.command) !== START_FAILED) return;
    tried += 1;
  }
  if (performance.now() >= deadline) {
    warn(guard ? 'role guard could not start before its deadline' : 'Python could not start before its deadline; hook skipped');
    if (guard) emitGuard(null, 'deadline');
  } else if (!tried) { warn('Python unavailable; hook skipped'); if (guard) emitGuard(null, 'interpreter-missing'); }
  else { warn(guard ? 'role guard could not start' : 'Python could not start; hook skipped'); if (guard) emitGuard(null, 'start-failed'); }

  function launch(py, command, args, retryable) { return new Promise(resolve => {
    const inheritedGroup = !windows && runtime === '--runtime=opencode' && env.CUSTOM_AGENTS_HOOK_OWN_GROUP === '1';
    let child;
    try {
      child = spawn(command, args, { env, windowsHide: true, detached: !windows && !inheritedGroup, stdio: ['pipe', 'pipe', 'pipe'] });
    } catch (error) {
      // Some start failures (an invalid image on Windows) throw instead of emitting `error`.
      if (retryable) { resolve(START_FAILED); return; }
      throw error;
    }
    let timedOut = false, jobHandle, stopping, supervisionFailed = false, outputOverflow = false, spawned = false, startFailed = false;
    const abandon = () => {
      child.kill('SIGKILL');
      child.stdout.destroy(); child.stderr.destroy(); child.stdin.destroy();
    };
    const stop = () => {
      if (stopping) return stopping;
      stopping = new Promise(done => {
        // fix16 (gap 22): OpenCode (que no impone plazo a sus hooks informativos) espera hasta 10 s la confirmacion de la limpieza: 500 ms no alcanzaba (0,61-0,78 s medidos) y 2 s tampoco con 12 bucles de CPU
        // (el arranque del supervisor en Python: p50 1,1 s, p95 2,0 s, max 2,5 s; con 2 s quedaban huerfanos). fix17 (gap 20): lo que queda de los 20 s del catalogo, con ese tope (`cleanupConfirmationMs`).
        const confirmMs = cleanupConfirmationMs(runtime, guard, performance.now());
        if (inheritedGroup || (windows && jobHandle)) {
          const operation = inheritedGroup ? ['close-group', String(process.pid)] : ['close', String(process.pid), jobHandle];
          const cleanup = spawn(py.command, [...py.args, '-I', '-S', join(here, 'runtime-supervisor.py'),
            ...operation], { env, windowsHide: true, detached: inheritedGroup, stdio: 'ignore' });
          const cleanupTimer = setTimeout(() => {
            cleanup.kill('SIGKILL'); warn('child cleanup confirmation timed out'); abandon();
          }, confirmMs);
          cleanup.on('error', () => { clearTimeout(cleanupTimer); warn('child job cleanup unavailable'); abandon(); done(); });
          cleanup.on('close', code => {
            clearTimeout(cleanupTimer);
            if (code) { warn('child job cleanup failed'); abandon(); }
            done();
          });
        } else if (windows) {
          // Before bootstrap confirmation, no business code may run. Closing the
          // launcher also closes any job handle transferred during bootstrap.
          abandon();
          done();
        } else {
          try { process.kill(-child.pid, 'SIGKILL'); }
          catch (error) { if (error.code !== 'ESRCH') { child.kill('SIGKILL'); warn('child tree cleanup failed'); } }
          done();
        }
      });
      return stopping;
    };
    const timer = setTimeout(() => {
      if (!child.pid) return;
      timedOut = true;
      void stop();
    }, Math.max(0, deadline - performance.now()));
    let output = '';
    if (guard) {
      let bytes = 0;
      child.stdout.setEncoding('utf8');
      child.stdout.on('data', chunk => {
        bytes += Buffer.byteLength(chunk, 'utf8');
        if (bytes > 16384) { outputOverflow = true; output = ''; void stop(); }
        else if (!outputOverflow) output += chunk;
      });
    } else if (post) {
      child.stdout.setEncoding('utf8');
      child.stdout.on('data', chunk => { output += chunk; });
    } else if (activity) child.stdout.resume();
    else child.stdout.pipe(process.stdout);
    if (windows) {
      let header = '', pendingHeader = true;
      child.stderr.setEncoding('utf8');
      child.stderr.on('data', chunk => {
        if (!pendingHeader) { if (!guard && !activity) process.stderr.write(chunk); return; }
        header += chunk;
        const end = header.indexOf('\n');
        if (end < 0 && header.length <= 512) return;
        pendingHeader = false;
        try {
          const control = JSON.parse(header.slice(0, end));
          if (control.owner !== process.pid || !/^[1-9][0-9]{0,19}$/.test(control.customAgentsJob)) throw Error();
          jobHandle = control.customAgentsJob;
          if (!guard && !activity && header.slice(end + 1)) process.stderr.write(header.slice(end + 1));
        } catch { supervisionFailed = true; warn('process supervision unavailable; hook skipped'); void stop(); }
        header = '';
      });
    } else if (guard || activity) child.stderr.resume();
    else child.stderr.pipe(process.stderr);
    child.stdin.on('error', () => {});
    // stdin is fed once the child exists, so a failed start consumes none of the payload.
    child.on('spawn', () => {
      spawned = true;
      if (post || guard) child.stdin.end(input, 'utf8');
      else process.stdin.pipe(child.stdin);
    });
    child.on('error', error => {
      if (!spawned && retryable) { startFailed = true; clearTimeout(timer); resolve(START_FAILED); return; }
      warn(guard ? 'role guard could not start' : error.message);
      if (guard) emitGuard(null, 'start-failed'); clearTimeout(timer); resolve(); });
    child.on('exit', code => {
      clearTimeout(timer);
      // H-29: the supervisor reports (only it can set JOB_EMPTY) that its job holds no other
      // process; no second Python is needed to close it. Any other exit keeps the cleanup.
      if (windows && jobHandle && !timedOut && Number.isInteger(code) && code >= JOB_EMPTY && code < JOB_EMPTY + 256) {
        stopping = stopping || Promise.resolve();
        return;
      }
      void stop();
    });
    child.on('close', async code => {
      if (startFailed) return;
      await stopping;
      if (windows && Number.isInteger(code) && code >= JOB_EMPTY && code < JOB_EMPTY + 256) code -= JOB_EMPTY;
      if (guard) {
        const result = !outputOverflow && !supervisionFailed && (!windows || jobHandle) ? guardResult(output) : null;
        // A complete denial must never become permission to continue because
        // cleanup or the remaining evaluator lifetime exceeded its budget.
        // The evaluator itself crashed for a protected role («evaluator-unavailable»): also fail closed. An
        // unrecognized tool schema keeps its documented contract (normal permissions, native-guardrail.py header).
        const undecided = result && result.decision === 'continue' && result.role
          && result.diagnostic === 'evaluator-unavailable';
        if (undecided && !guardRole) guardRole = result.role;
        emitGuard(result && !undecided && (result.decision === 'deny' || (!timedOut && code === 0)) ? result : null,
          timedOut ? 'deadline' : outputOverflow ? 'output-overflow' : undecided ? result.diagnostic
            : code ? 'evaluator-error' : 'invalid-result');
      }
      if (post && output.trim()) {
        let message = output.trim();
        try { message = output.trim().split('\n').map(line => JSON.parse(line).systemMessage).filter(Boolean).join('\n'); }
        catch { /* ledger-lint emits plain text; wrap it in the universal message field */ }
        if (message) process.stdout.write(JSON.stringify({ systemMessage: message }) + '\n');
      }
      if (timedOut) warn(hook === 'session-journal.sh'
        ? 'capture timed out; journal recover can reconcile the retained prompt log'
        : 'hook timed out');
      else if (code) warn(`hook failed (${code})`);
      clearTimeout(timer); resolve();
    });
  }); }
}

main().catch(error => {
  warn(guard ? 'role guard unavailable' : error.message);
  if (guard && ['--runtime=claude', '--runtime=codex', '--runtime=opencode'].includes(runtime)) emitGuard(null, 'launcher-error');
}); // Informational hooks always exit 0.
