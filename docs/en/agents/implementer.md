# Agent: implementer

**English** · [Español](../../agents/implementer.md)

It implements an **approved plan** by executing it **phase by phase**. It is the link between
`planner` and `qa`: it turns `improvement-plan.md` + `tasks.md` into **working code**.

```mermaid
flowchart LR
    P["approved plan<br/>(tasks.md)"] --> B{"dev.json"}
    B -->|"worktree: true"| W["isolated worktree<br/>../repo-slug"]
    B -->|default| R["branch feature/slug"]
    W --> T & R --> T["for each T-XX:<br/>📏 usage-meter (measured)<br/>🔴 RED→🟢GREEN→refactor if tdd<br/>✅ ledger + Jira opt-in"]
    T --> H["handoff to qa"]
```

## What it does

- Reads the initiative in `docs/roadmap/<fecha>-<slug>/` (`<fecha>` = date; `improvement-plan.md`, `tasks.md`, `test-plan.md` if there is UI) and `docs/CONSTITUTION.md` if it exists (it respects it and cites it).
- Works on a **work branch** (`feature/<slug>`) — or, with `worktree: true` in `.claude/dev.json`, in an **isolated git worktree** per initiative (it degrades to a normal branch if there is no support).
- Implements each `T-XX` task and meets its acceptance criteria. With `tdd: true`, it follows **RED-GREEN-REFACTOR** with the **evidence of the red** (`RED: <test> falló con <error> · <fecha>`, "failed with"): in its report with a brief, in the ledger without one; tasks without testable code are declared `TDD n/a`.
- **Regenerates generated files before it closes the task** (edge E2 of [`CONTRACTS.md`](CONTRACTS.md)): if it touched `commands/`, `agents/` or `hooks/`, it runs `python3 scripts/export-interop.py` and records the evidence of `python3 scripts/export-interop.py --check` (exit 0): in its report with a brief, in the ledger without one. Lens A runs that same `--check` on its own, so reaching the review with `interop/` out of sync is a certain gap. In the SAME task it also updates the pieces that **describe** what it touched (edge E3), which `planner` already left in `Archivos` (files).
- **Measures each task** with `usage-meter.py` (actual tokens → AI hours `(medido)`, "measured", in the ledger, which are the ones logged to Jira). With a brief, the orchestrator does the measuring.
- Provides the evidence and the checked criteria. **With a brief** it returns them in its report, together with the undeclared files it needed, and the orchestrator records them in **tasks.md** and runs `scope-check.py` again; **without a brief** it records them itself. The dispatch or **usage-meter start** moves the task to `en-progreso` (in progress) and **usage-meter close** leaves it in `en-revision` (in review). A clean `ledger-write.py verdict`, which first requires the lens record from `ledger-write.py record`, sets `completado` (completed) with the criteria verified and writes `Cerrada` (closed: date of the current close; reopening removes it) for the burndown. A verdict with gaps reopens the affected tasks. The writer recalculates the phase and the summary.
- Is the **single owner of the task commits** (`T-XX: …`) and of their exact selection procedure with `commit-selection.py` (P4 of the prompt; [commit selection](../COMMIT-SELECTION.md)). Phase 6 of `/dev-cycle` only verifies it and reuses it for the orchestrator's artifacts.
- **Hands off to `qa`** when it finishes. Documentation (`documenter`) comes later, only if `qa` is green.

## Ledger and execution profile

The ledger has a single writer: the orchestrator when there is a brief, the implementer when there is none.
For states, RED evidence and review headings, use `ledger-write.py` from
shared as described in `ledger-write.md`: it is preferred in normal and mandatory in `lite`. The rare cases
(aliases, migration, lock, milestones) are in `references/ledger-write-detail.md`.
The writer validates the ledger, keeps fields it does not own and publishes after a lock and a
version check. A conflict requires a new read; do not overwrite its evidence.
The manual fallback of a partial normal installation keeps `ledger-lint.py`.

`execution-profile.py` resolves the effective flags. Lite is a preset of
`subagentes` (`subagentes: true`, no parallelism): each task is
dispatched in sequence, without parallelism, to this native identity (`implementer`), so
that its guard applies: never to the main thread or to a generic subagent. It consumes the complete brief
that `task-brief.py` generates: ceiling 6000, exit 2 and empty stdout if the writer is missing or
the mandatory context does not fit. An approved design that cannot be verified prevents that
dispatch. Do not cut criteria, verification, design, persona or gates to fit
under the ceiling. Normal keeps its budgets and ceiling 10000. Fresh sequential
reviewers, chosen TDD, QA, coverage and Knowledge Gate keep their gates.

## What it does NOT do

- It does not plan or evaluate (that is `planner`/`evaluator`).
- It does not test the product (`qa` does E2E) and does not write the reference documentation (`documenter`).
- It does not touch `docs/roadmap/` except `tasks.md` (progress) and the index `docs/roadmap/README.md`, nor `docs/security-scan/`.

## Unlike the rest

It is the **only agent that modifies the code** of the project. That is why it works on a branch, respects
the repo's guardrails and hands the evidence of the tests and the criteria to review.

## Deterministic guardrails (guard hook scoped to the agent)

Its hard rules use `agent-kits/shared/guardrail-check.py`. The dispatcher
`agent-kits/shared/native-guardrail.py` selects the exact own IDs of
`implementer` and `architect` in Claude, Codex and OpenCode. It does not restrict foreign
agents because of a similar name. Claude ignores hooks in the frontmatter of plugin
agents; a local copy keeps `hooks/implementer-guardrail.sh`.
Global registration does not turn the implementer's rules into rules for
`planner`/`evaluator`, which write in `docs/roadmap/` legitimately.
The implementer's rules deny with a reason and how to proceed:

| Rule (`dev.json` → `guardrails`) | What it blocks |
|---|---|
| `alcance` (scope) | Write/Edit/MultiEdit/NotebookEdit on `docs/roadmap/**` other than `tasks.md` (incl. `testing/`, owned by qa) and on `docs/security-scan/**`; paths are case-insensitive (`Docs/Roadmap/…` too). `docs/knowledge/**` is still allowed by the historical path policy; that does not authorize new memory writes outside the shared service and does not prove native confinement of that route. In the root of `docs/roadmap/` only `README.md` is allowed (the index of initiatives, which the close of each initiative updates); `CALIBRATION.md`, `DRIFT.md` and `BACKLOG.md` are blocked **by design**: `/retro`, `/spec-drift` and `/pm-backlog` write them, and those are commands that do not go through this hook. |
| `ramaPrincipal` (main branch) | Writes outside the ledger with HEAD on `main`/`master` («trabaja en `feature/<slug>`», "work on"). Without git → does not apply. |
| `git` | `git push --force|-f|--force-with-lease`, refspec `+rama` (`rama` = branch), `git branch -D`, `git branch -D|-M|-C|-f` and `--force` (also with `-d`), `git update-ref -d|--stdin`, `git reset --hard|--keep|--merge`, `git checkout-index -f`, `git read-tree -u|--reset`, `git rm -f`, `git worktree remove -f`, `git clean -f*` without simulation (really parsed: what follows `--` are paths, `-e`/`--exclude` consume their value and the last of `-n`/`--dry-run` versus `--no-dry-run` wins; `-fn` is a simulation, `-fen` is not), `git push --delete|-d|--mirror|--prune` or refspec `:rama`, `git stash drop|clear`, the restores that discard uncommitted changes (`git checkout -f`, `git checkout|restore` that touch the tree with a pathspec that is not a literal relative path (allowlist: no `:` magic, no wildcards `*?[`, no `$`/backtick/initial `~`, no absolute paths, and, once normalized, it must stay inside the project without being the current directory, an ancestor or the root; `../otro.py` passes if it is still inside the project, `..` or `../..` do not; in `restore` every argument that is not an option counts as a pathspec, before or after `--`; in `checkout`, those after `--` and, without `--` or `-b/-B`, the loose ones; the separate value of `-s`/`--source` does NOT count as a pathspec; if the command changes the base (`git -C`, `--work-tree`, `--git-dir`, `env -C`/`--chdir` or a `cd`/`pushd`/`popd` at ANY point of the same command —also after `command`, `builtin`, `time`, `!`, assignments, `{`, `if/then/do` or inside parentheses, and inherited by `bash -c`/`sh -c`/`eval`—, except a `cd` whose resolved destination is the working directory itself; only in PROGRAM POSITION —`echo cd` or `git restore src/cd` do not count—; the body of a heredoc is ALWAYS analyzed as commands, without a list of interpreters or skip rules; the only exception is the two EXACT FORMS of `git commit` with a message —`git commit [opciones] -m "$(cat <<'D'⏎…⏎D⏎)"` and `git commit [opciones] -F - <<'D'⏎…⏎D` (`opciones` = options), with a quoted delimiter— where the body is the message and is not analyzed (the options are: `--no-verify`/`-n` are denied). The form is only valid if it STARTS a statement according to the real tokenizer —outside a comment, quote, heredoc and substitution: `true # ok; git commit -m "$(cat <<'EOF'…` is NOT the form, because for bash all of it is a comment and the body is executed—, there is no other heredoc before it and no line of the body, without its leading tabs, STARTS with the delimiter without being the exact closing line (`D)`, `D;`, `D x`: bash 5.2 closes the heredoc inside `$(…)` with `D)` and executes what follows); its cost is linear. Each command is analyzed normally (`git add …`, `cd <own dir>`, `pytest`, `timeout 600 …`, joined with `&&`, `;` or line breaks). The accepted price: a heredoc outside those forms whose body has an odd number of quotes is denied with `git`, and the message explains the way out (write the file with the editing tool and use `git commit -F <file>`). `<<<` and the arithmetic `<<` (`$((1<<2))`, `$[1<<2]`) change nothing: if the guardrail thinks it sees a heredoc where bash does not, the following lines are analyzed all the same. Substitutions with backticks are read as bash does (it removes the backslashes of `` \` ``, `\$`, `\\` and reads the content: `` \` `` nests another one), `$'…'` (ANSI-C) and `$"…"` are not part of the word, CR is a normal character (a command with CR and `git` is denied) and `2>&1`, `&>f` or `>f` before the command do not hide it. Whatever is left open when the command has been read —quote, `$(`, backtick, heredoc without a close, final escape— denies it ENTIRELY if it contains `git` or a change of base; above 4,000 words or 16 KB (of the whole command) it is denied BEFORE tokenizing if the text contains `git` (case-insensitive) or something that changes the base, and above 256 KB raw, always; the analysis is linear (the arithmetic `$(( … ))` uses a single parenthesis table per command). `bash -c`/`eval` nested more than 3 levels deep are denied) the restore that touches the tree is denied («cambia la base», "it changes the base"): run it from that directory; `git -C <dir> status|log|diff` and `restore --staged` are still allowed) or with `--pathspec-from-file`, `git restore --worktree|-W`, `git switch -f|--discard-changes`; a destructive `git` command that cannot be tokenized entirely (final escape or unclosed quote) fails closed with «orden incompleta» ("incomplete command"; commands without git do not); still allowed are `git checkout <the current branch>`, `git checkout HEAD` (it keeps the branch with real git), `git checkout main -- <file>`, `git checkout -b|-c <new>`, `git restore <file>` and `git restore --staged <anything>`, which only touches the index) — every destructive long option by ANY prefix (`--h`, `--m`, `--force-w`), as git accepts it. Configuration by ALLOWLIST: `-c`/`--config-env` only with `user.name`, `user.email`, `core.quotepath`, `commit.gpgsign` (only to a true value), `init.defaultBranch`, `color.*` or `advice.*` (`core.editor`, `core.pager`, `core.sshCommand`, `core.hooksPath`, `alias.*`, `include*`, `remote.*`… are denied); `git config` writes only those keys (reads allowed; `--file`/`--blob`, `--rename-section`, `--remove-section` and `--edit` are denied); variables `GIT_*`, `HOME` and `XDG_CONFIG_HOME` (case-insensitive; as a prefix, `env`, `export` or `set`) when the command runs git; and any unrecognized global git option, `git checkout|switch main|master` (also `refs/heads/master`, `origin/main`, `master^0`, `MAIN`, `-`, `@{-N}`, any remote ref such as `origin/HEAD`, and `--detach`/`-d`, which detaches HEAD from the branch) from a work branch (except with `-b|-c|-t`, which create a new branch; the `--` does not exempt —`git switch main --`, `git switch -- main`, `git checkout main --` leave the branch; only `git checkout <ref> -- <files>` restores files—; fix17: the branch rule is an **allowlist** —with one positional, `checkout`/`switch` only allow the current branch, `HEAD` (in `checkout`) and, in `checkout`, a path that exists WITHOUT being a ref (fix18: a branch, a tag or a remote wins over a path with its name —`git checkout main` with a directory `main` changes branch—, and before `--` it is still a ref; refs are read from `.git/refs` and `packed-refs` without launching git, and paths are resolved against the payload's `cwd`); any other ref (another work branch, a tag without `tags/`, `FETCH_HEAD`/`ORIG_HEAD`/`MERGE_HEAD`, `fork/main`, a SHA of any length, `HEAD~1`, `@{1}`, `-`) is denied because it is not possible to know syntactically whether it detaches HEAD (declared false deny: changing to ANOTHER existing work branch; creating one with `-c`/`-b` is still allowed); `-B|-C|--force-create` are only valid on the current branch and without a start point; `-t`/`--track` without a name towards `main`/`master` is denied; `-p`/`--patch`/`--ours`/`--theirs` operate on files—; `git symbolic-ref HEAD <ref>`, `git update-ref HEAD <sha>` and `git update-ref refs/heads/<branch> …` are denied; `git rebase <upstream> <branch>` (2 positionals, or `--root <branch>`) changes to the branch and rewrites it: it is denied (`git rebase <upstream>` is still allowed); `git bisect` with any subcommand except `log|visualize|view|help` is denied (fix18: a bare `start` followed by `good|bad <ref>` detaches HEAD); and with the branch UNKNOWN —no repository or unreadable HEAD— the commands that leave the branch are denied, it fails closed) and `rm -rf` of `/`, `~`, `.git` or `.`. Also `git commit` with verification disabled (`--no-verify`/`-n`) or an explicit override of `core.hooksPath`. Commands with effects outside the repo: `npm|pnpm|yarn publish`, `docker|podman system|volume prune`, `kubectl delete` (except `--dry-run`) and `DROP TABLE|DATABASE|SCHEMA` passed to a SQL client; literal analysis (it does not see SQL from a file or through a pipe). |

The `git` rule also protects `architect`. The parser consumes values of
commit options, including unambiguous long prefixes, and respects `--` before
the paths: a message with `-n` is not an executable flag. A later `--verify` or
`--no-no-verify` restores verification;
`--amend` alone does not disable it. An override of `core.hooksPath` during
the commit requires explicit review, even if it points to another valid folder.

Each command keeps its own decision, also across lines. Punctuation
inside quotes is text; comments contribute no flags. An escaped line
break keeps the command. The wrappers recognize clusters of their supported
flags and attached values, such as `exec -cl` and `env -C.`.

The parser recognizes literal assignments and these wrappers: `env -i` or
`--ignore-environment`; `-u NAME`, `-uNAME` or `--unset=NAME`; `-C DIR` or
`--chdir=DIR`; `command -p`; `exec -a NAME`, `-c` or `-l`. It analyzes the Git options
`-c` and `--config-env` against an ALLOWLIST (`user.name`, `user.email`,
`core.quotepath`, `commit.gpgsign` (only to a true value), `init.defaultBranch`, `color.*`, `advice.*`;
any other key is denied), classifies `git config` as read or write
(it only writes keys from the allowlist, without `--file`/`--blob`, without renaming or
deleting sections) and denies the variables `GIT_*`, `HOME` and `XDG_CONFIG_HOME`
when the command runs git (in the same segment or exported before). The wrappers that are unwrapped to find the real program are the same for "which git is invoked" and "what changes the base": `timeout [opciones] N`, `nice [-n N]`, `stdbuf …`, `time [-p]`, `setsid`, `sudo [opciones]`, `env [-S «línea»]` (`línea` = line), `xargs [opciones]`, `ionice`, `flock`, `nohup`, `command`, `exec` and `builtin`. There is only ONE implementation (`_desenvuelve`, fix7): the value of `env -S` is analyzed whole (it is split only by space and tab, like GNU env; a loose LF, VT, FF or CR is an AMBIGUOUS form and is denied if the command carries git: coreutils 8.x takes them as part of the word and 9.x separates by them and opens a comment after `#`, fix10; `$'…'` is decoded with bash semantics (`\t`, `\x20`, `\040`, `\u00e9`…), so `env -S $'git\trestore .'` is seen as git, fix11; in the analysis of `$(…)`, `<(…)` and `>(…)` the `)` of a `case` pattern does not close the substitution, but only the simple form is followed (`case` without quotes or escapes as the first word, without prefixes and at depth 0; `in` followed by blank; patterns without quotes, escapes, brackets or `esac`): any other appearance of `case`/`esac` —in a subshell, after `time`, `coproc`, `function` or `!`, quoted, escaped, `in(`, `esac` as a pattern or argument— leaves the reading incomplete and is denied if there is git, fix11, also its change of base (`env -S 'git -C .. restore a.txt'`), and the options with a separate value are consumed (`timeout --kill-after 5 30`, `--signal KILL`, `nice --adjustment 5`, `stdbuf -o L`, `sudo --user root`, `flock -w 5 f`); an UNKNOWN option of a wrapper in a command with `git` is denied («opción … de un envoltorio», "option … of a wrapper"), and `bash -c -- '…'` skips the `--`. `xargs … git restore|checkout|reset|clean|rm|checkout-index|read-tree` is ALWAYS denied (the paths arrive on stdin: the same case as `--pathspec-from-file`). That "paths on stdin" mark is INHERITED when recursing into `sh|bash -c`/`env -S`/`eval` launched by `xargs`: `xargs -I{} sh -c 'git restore {}'` is denied with or without `{}` (fix8). `--replace`, `--eof` and `--max-lines` of GNU xargs take the OPTIONAL value only attached with `=`, so `xargs --replace git restore {}` runs `git`; the value of `env -S` is split as GNU env does, with its own escapes (`\_` is a space, `\c` cuts, `\t \n \v \f \r \\ \' \" \# \$`; fix9) and an unreadable one —with an open quote, longer than 2,048 characters or from the fifth nested split on— is ALWAYS denied for the protected role, with or without git; an unknown escape (env fails too) is denied if the command contains git. A process substitution `<(…)`/`>(…)` is part of the word that carries it: its interior is analyzed separately and the outer command stays whole (`xargs -a <(git diff --name-only) git restore` is denied, fix9). The change of base is also searched inside `eval` and inside `source`/`.` whose content is visible (`/dev/stdin`, `<(…)`, a heredoc); a `source` of a normal file (`source .venv/bin/activate`) does NOT count: its content is not visible and it is a known limit (below). The comparison of the executable's base name ignores
case and covers Windows names with `.exe`.

**Threat model (T-06 fix6, user decision, 2026-11-13).** The guardrail
stops the **mistakes of an honest agent**; it does not stop someone who tries to bypass it, and
it is not a sandbox. After six reviews in which each attempt to read bash with an
own tokenizer opened a new hole, the model is fixed as follows: it analyzes what
the command **says** (programs, options, paths and the body of heredocs), not
what would end up running after expansions and indirections. **Known limit,
without a fix**: variables as program or option (`g=git; $g reset --hard`,
`X='git restore .'; eval "$X"`), code on stdin towards an interpreter
(`echo '…' | bash`, `bash <<< '…'`, `bash <(echo …)`), `find -exec git …`,
`source ./script.sh` whose content changes directory or launches git, `trap 'cd …' DEBUG`
(it runs BEFORE each command: fix8, `LIMITE7`), a substitution as command word
(`$(true) git reset --hard`, `` `true` git restore . ``: bash executes what follows; fix11,
`LIMITE11`), `xargs git …` with a
subcommand that does not destroy files, expansions in the command word (`{git,} reset --hard`, `{g..g}it reset --hard`, `x=; g${x}it reset --hard`,
`g$()it reset --hard`, a glob such as `./g[i]t`, and `${VAR}` inside `env -S`; fix15, `LIMITE15`), `xargs git` with the subcommand on stdin
(`echo reset --hard | xargs git`), a raw NUL `g<NUL>it` (bash ignores it or not depending on the version), a heredoc to `python3`/`perl`/`ex` with
code that starts git inside, and the configuration files or scripts that
the agent itself writes (ADR-023, ADR-007). `test_guardrail_differential.py`
records those cases in a list `LIMITE` (limit; it checks that bash executes them and that the
guardrail does not see them), so the limit is explicit and a change moves it to
the denied list in the same commit.

**Criterion by class and limits of fix16 (T-06, attempt 16).** The review of wrappers did not converge form by form (each attempt found a new syntax), so
the closure is **by class**: if the program of a simple command is not git (after unwrapping) but a word of that same command IS git (base name, case-insensitive,
decoded, with `.exe`), the suffix that starts at that word is also analyzed as if it were the command; this holds even if the wrapper is not in the table
(`chroot / git …`, `strace git …`, `env 1=x git …`, `coproc NAME { git …; }`) and even if the table is wrong about its options. The wrapper table remains only for the
command string (`-c`, `--command`) and for the change of base. In addition: `env` only accepts as an assignment an argument with `=`, and its signal options (`--block-signal`,
`--default-signal`, `--ignore-signal`) take an argument only with `=`; `eval --`, `builtin --` and `trap` (whose string is analyzed like `eval`) skip the `--`; `-o`/`-O` of
the shells consume their value inside the cluster (`bash -oc errexit '…'`); `flock` keeps looking for `-c` after an unknown option; the fixed point of the decoding
(8 rounds, opaque if exhausted) also applies to the decoded words and to a generous shell pass (`$'…'` and `\X`) over the incomplete reading.
**Accepted and declared false denies**: `echo`/`printf`/`grep`… with git WITHOUT quotes and a destructive form after it (`echo git reset --hard is blocked`,
`printf '%s\n' git checkout main`, `docker run img git reset --hard`) are denied; with quotes (`echo 'git reset --hard'`) the text is a single word and is allowed;
more than 32 appearances of `git` as an argument of a program that is not git are denied (the cost cannot be bounded). **`LIMITE16`** (bash executes them and the guardrail
does not see them): arithmetic injection (`[[ 'a[$(git reset --hard)]' -eq 1 ]]`), `mapfile -C 'git …'`, `${x@P}` with a command substitution, and the commands received in ONE
string by programs that are not shells of the table (`script -c '…'`, `runuser -c '…'`). The branch is read from `.git/HEAD` (`rama_barata`: it resolves `gitdir:` of worktrees and
submodules; 0.8 ms at rest and 47 ms with a saturated machine, versus 150-500 ms of `git rev-parse`) and it falls back to git only if that is not conclusive (`GIT_DIR`/`GIT_WORK_TREE`/
`GIT_COMMON_DIR` in the environment, reftable, unreadable HEAD or no `.git`); `current_branch` keeps its contract. Without a repository the branch is unknown and each Bash command
can show «role guard unavailable; normal permissions continue» (diagnostic `branch-unavailable` of the launcher): it is the notice that the branch rule could not be evaluated.
**General re-anchoring and limits of fix17 (T-06, attempt 17).** The criterion by class no longer looks only at `git` words: in each simple command, any word (decoded, case-insensitive,
base name, `.exe`) that is git, a wrapper of the table (`env`, `xargs`, `sudo`, `timeout`…), a shell (`sh`, `bash`, `dash`, `zsh`, `ksh`) or `eval`/`trap` opens a
suffix that is analyzed as a NEW and complete SEGMENT (its own assignments, `env -S`/`-C`, `xargs`, `bash -c`, configuration and change of base): `uv run bash -c 'git clean -fdx'`,
`chroot / sh -c '…'`, `strace env GIT_WORK_TREE=.. git restore a.txt`, `strace xargs git restore`. Inside git, what git passes to a shell is analyzed as code: `submodule foreach`,
`rebase -x|--exec`, `bisect run`, the filters of `filter-branch` and `--upload-pack`/`--receive-pack`; the configuration allowlist already denies the `!…` aliases. More than 32 words of
this type in one command are denied. **New declared false denies**: changing to another existing work branch with `checkout`/`switch` (allowlist), `git checkout <path that does not exist>`
(git fails too unless the file is deleted: use `git checkout -- <path>`), `git submodule foreach 'git checkout …'` and everything that `git rebase -x` executes with a
destructive form. If a later review finds wrappers form by form again, the class is declared a known limit with the user. `rama_barata` requires a valid repository
(`HEAD` + `objects/` + `refs/`, or `commondir` in a worktree); a half-made `.git` falls back to git.
**Classes, new denies and limit of fix18 (T-06, attempt 18).** *Branch without path ambiguity*: a ref (local or remote branch, tag, pseudo-ref, `x~1`, `@{u}`) wins over a path with the same name. *Movements of `refs/heads/*` as a class*: `fetch`/`pull` with a local destination refspec with `+`, `--force` or from `.`; `push . <src>:<branch>`; `push <remote> <src>:main|master`; `worktree add -B`; `filter-branch` and `filter-repo`; `rebase` with the real arity of its options (`-S` does not consume the next word; `-s`, `-X`, `-x`, `-C`, `--onto`, `--whitespace`, `--empty`, `--trailer` do); `git -C <dir>` is analyzed with the HEAD of that directory (with HEAD on the main branch, `merge|pull|rebase|cherry-pick|revert|am|commit|reset` are denied). *They destroy*: `submodule update|deinit --force|-f`, `gc --prune=now|all`, `prune`, `reflog expire|delete` (except `--dry-run`). *They run a shell*: `difftool -x|--extcmd`, `grep -O|--open-files-in-pager`, `archive --exec`, `fetch-pack --upload-pack`, `send-pack --receive-pack`, `instaweb --httpd` and `filter-branch --setup` are added to the table of options whose value is analyzed as code (`git difftool -x 'diff -u'` is still allowed). `rama_barata` validates `commondir` (it must point to a directory with `objects/` and `refs/`). **New declared false denies**: `git bisect start|reset|good|bad|run` (and everything except `log|visualize|view|help`), `git prune`, `git gc --prune=now`, `git reflog expire|delete`, `git push <remote> <src>:main|master`, `git filter-branch|filter-repo`, `git fetch --force origin x:rama`, `git -C <dir on main> commit`. Still allowed are `git worktree add <dir> -b <branch>` (the P2 flow), `git push -u origin <branch>`, `git push origin HEAD:<work branch>`, `git fetch origin`, `git checkout -- <path>`, `git checkout HEAD`, `status`, `diff`, `add`, `commit`, `log`, `stash`, `restore --staged`. **Known LIMIT (decided by the user on 2026-11-17): chains of programs outside the table.** The unwrapped suffix is not re-anchored again, so these are left out: `uv run env -S 'strace git reset --hard'`, `uv run xargs -a f strace git restore`, `chroot / env GIT_WORK_TREE=.. chroot / git restore a.txt`, `echo a.txt | chroot / xargs chroot / git restore` and the shells `ash`/`mksh`/`fish` as an unknown program: they need two nested wrappers that the table does not know, which is not very plausible in an honest agent; the class is not chased form by form (`test_guardrail_rama_sin_ambiguedad_de_ruta.py::LIMITE18` records them as allowed, with their reason). Also left out are `cd <main worktree> && git merge …` (the destination of a `cd` is not resolved) and `push` without an explicit refspec.
**Git allowlist of fix24 (T-06, attempt 19; user decision 2026-11-20).** The implementer's git guard changes from chasing loose forms to an **allowlist** (`_lista_blanca`, last layer of `_razon_git`; single policy, ADR-023): what the previous rules let through is only valid if the subcommand and its global options are in the list; everything else is denied with a message that says what is allowed. *Read*: `status`, `diff`, `log`, `show`, `rev-parse`, `ls-files`, `blame`, `grep`, `merge-base`, `describe`, `cat-file`, `shortlog`, `ls-tree`, `rev-list`, `show-ref`, `for-each-ref` and similar. *Write on the work branch*: `add`, `commit`, `mv`, `rm` (without `-f`; `--cached` is allowed), `revert`, `cherry-pick`, `merge`, `rebase` and `pull` (only TOWARDS the work branch: with HEAD on the main branch they are denied), `reset` (`--soft`/`--mixed`/path; never `--hard`/`--merge`/`--keep`), `switch`/`checkout` to the current branch, `HEAD` or `-b`/`-c`, `checkout|restore -- <path>` (**a path is only valid after `--`**: without it the name can be a branch, a tag, `-`, a SHA or a remote that git creates by DWIM, even if a file with that name exists), `restore --staged`, `stash push|list|show|pop|apply`, `branch` (list, create, `-d`; never `-m|-M|-c|-C|-f|-D`), `push` (only the current branch to its remote: `push [-u] [<remote> [<branch>|HEAD|HEAD:<branch>]]`, without a refspec to another branch, `.` as remote or `--force|--delete|--mirror|--no-verify`), `fetch` and `pull` without a refspec, `worktree list|add|remove|prune` (without `--force`), `tag` and `notes` and `remote` and `reflog` for reading, `apply`, `format-patch`, `clean -n`, `config` (harmless keys), `submodule status|update|init|sync|summary|foreach`, `bisect log|visualize|view|help`. *Global options*: `-C <dir>` (with `$PWD`, `~`, `$HOME`, `/c/…` of Git Bash on Windows and 8.3 short paths resolved; with a destination that only the shell resolves —`$VAR`, `$(…)`, globs, `~usuario` (`usuario` = user)— only read subcommands are valid), `-c` with harmless keys, `--no-pager`, `-p`/`-P`, `--no-optional-locks`, `--no-advice`, `--*-pathspecs`; `--git-dir`, `--work-tree`, `--exec-path`, `--bare`, `--namespace`, `--config-env` and any unknown global option are denied. This closes BY CLASS gaps 4-11 and 24 of attempt 19 (remote DWIM, `checkout -`/SHA, unresolvable `-C`, `@:main`, `gc --prune=<fecha>` (`fecha` = date), `branch -m`, `fast-import`, `send-email --*-cmd`, `bisect reset`); the test proves the class (`test_guardrail_lista_blanca_de_subcomandos.py`: denied corpus + negative control of normal commands, all allowed). **Declared behavior changes** (allowed before, now deny): `git checkout <path>` without `--`, `tag`/`gc`/`archive`/`clone`/`ls-remote`/`difftool`/`fetch-pack`/`update-ref`/`read-tree`/`checkout-index`/`am`/`init`, `submodule deinit`, `reflog expire --dry-run`, `branch -m|-c`, `push <remote> <other-branch>`, `push --porcelain|--no-prune|--push-option` and `--git-dir|--work-tree|--bare`. Chained wrappers are still a known limit: the list applies to what the guard recognizes as git.

**OPTION allowlist of fix25 (T-06, attempt 20; same user decision).** The fix24 list filtered subcommands but not their options, and several of them move the main branch with an allowed subcommand. Now each subcommand that writes (`add`, `commit`, `merge`, `rebase`, `fetch`, `pull`, `branch`, `stash`, `reset`, `cherry-pick`, `revert`, `switch`, `checkout`, `restore`, `rm`, `mv`, `apply`, `worktree add|list|prune|remove`) accepts ONLY its known and harmless options (`--x=v`, `--x v` and grouped short ones such as `-am`); any other —including those that git adds in the future and their abbreviations— is denied with a message that lists the accepted ones. This closes by class `rebase --update-refs` (rewrites other local branches), `fetch|pull --refmap`/`-u|--update-head-ok` (they force the local main branch) and `--no-verify` in `merge|pull|rebase`. In addition: `branch -d|--delete` of the main branch or of the current work branch is denied (deleting and recreating is equivalent to `branch -f`), as is creating a branch with the name of the main one (`branch main`, `switch -c main`, `checkout -b main`, `worktree add -b main`); `worktree add` is only valid with `-b <new branch>` (the message and the code now say the same); `-C <dir>` towards a worktree whose HEAD is the main branch only admits read subcommands (`push`, `add`, `commit`, `fetch`… are denied); `_expande_C` imitates the shell (nothing is expanded inside single quotes and `~` is not expanded inside double quotes). Recovered fluency: `git push [-u] origin "$(git branch --show-current)"` and `$(git rev-parse --abbrev-ref HEAD)` (only those exact substitutions, one per command) and `refs/heads/<current branch>` are valid as a `push` destination. **Declared behavior changes** (allowed before, now deny): `--update-refs`, `--refmap`, `fetch|pull -u|--update-head-ok`, `fetch|pull|rebase|merge --no-verify` and `merge|pull -s|--strategy` (the strategy executes `git-merge-<s>`); any option of those subcommands that is not in its list; `branch -d main|<current branch>`; `branch|switch -c|checkout -b` with the name of the main branch; `worktree add` without `-b` (e.g. `worktree add <dir> <branch>`, `--detach`); `-C <wt on the main branch>` with subcommands that are not read-only; `git -C '~/x'`/`"~/x"` (it expanded `~` before, now it is treated as unresolvable). `tag`, `notes`, `remote`, `reflog`, `bisect`, `config`, `clean`, `submodule`, `format-patch` and `push` keep their own semantic rules (none of their options moves a branch). The test proves the class (`test_guardrail_lista_blanca_de_opciones.py`).
**Journal (child of SessionEnd).** The deadline of the capture process is `max(_ARRANQUE + 0,35 s, primera espera + 0,10 s)` (start + 0.35 s, first wait + 0.10 s): 0.35 s from the start of the process, and the minimum of
0.10 s is spent on the first REAL wait for a transient state (not on the first call or on the `queue()` marker); the 800 ms bound of the cold child is at rest:
under load, the Python start and the imports are outside any internal deadline (2 out of 10 went over 800 ms with 12 CPU loops).

**It fails closed for the protected role** (point 1 of the fix6 design). If the
guardrail cannot decide —deadline exhausted, input larger than 64 KiB, error or
invalid output of the evaluator, missing interpreter— the launcher
`hooks/run-hook.mjs` **denies** when the identity is `implementer` or
`architect` (the role policy of ADR-023) and keeps `continue` for the
rest; `native-guardrail.py` does the same with `input-too-large`, and the OpenCode
bridge (`hooks/opencode-plugin.js`) throws a tool error, also if
it cannot resolve the session's project (no `sessionID` or no location; a
session from another KNOWN location keeps the documented skip; two locations are the same if their REAL path matches —links, 8.3 names and case resolved— and their `workspaceID` values do not contradict each other, fix8). Above 64 KiB
the role key is searched in the WHOLE stream (a linear scanner with a sliding window of constant
memory and NO size cap, without parsing the whole JSON), because the order of the keys is not a contract; the Python adapter and the launcher use the same pattern, and a parity test gives them the same corpus (fix9). Limit of the threat model (fix9): the launcher's read has a deadline of 4.5 s, so a hostile payload of dense keys of 128 MiB or more exhausts the deadline before it reaches the role and returns `continue` (before fix8 this already happened above 16 MiB); no tool of an honest agent produces an input like that; an exception
inside the evaluator is `evaluator-unavailable` (denies) and only the schema validation
before evaluating produces `input-unrecognized` (normal permissions). The `pre-tool` mode of
`guardrail-check.py` (the inherited route of the package copy) follows the same criterion (fix12): an
internal exception of its `main()` (also a `realpath` that raises `ValueError` or `UnicodeEncodeError` with a
loose surrogate) denies with an explicit reason; a stdin that is not JSON is still allowed. `$'…'` is
delimited by `\X` pairs like the bash lexer and only then decoded (`\cX`, `\xHH`, `\x{H…}` of
bash 5.2, octal, `\u`, `\U`); a `\c` followed by a non-ASCII character is an **opaque** reading (fix13 marked it incomplete; fix14 always denies it: bash
applies the control to the first UTF-8 byte and the result depends on the locale, so it is not emulated, and git can arrive escaped or split
without the text `git`). These are **opaque** readings —the guardrail loses text or does not know what runs—: `\c` + non-ASCII, `\U` out of range,
a nesting of more than 20 levels and a loose LF/VT/FF/CR in the value of `env -S` (coreutils 8 and 9 read it differently): they are **always
denied** for the protected role, with or without git, and the reason names the form. In the other incomplete readings (`case` outside the
allowlist, unclosed quotes or heredoc) git is searched case-insensitively (`GIT`, `Git`) in the raw text, in each decoded word
and in a flattened text (numeric escapes applied, without quotes or backslashes), and the mark is inherited when `bash -c`/`eval` is analyzed again. A
wrapper option that the guardrail does not know (e.g. `nice -+5`) denies with git in any spelling or with an interpreter (`bash`,
`sh`, `eval`, `env`, `xargs`…) after it: the interpreter is searched in the WHOLE simple command, without a word window (fix15). The wrappers are in
a single table (`nohup`, `time`, `timeout`, `nice`, `flock`, `su`, `sudo`, `doas`, `chrt`, `taskset`, `winpty`, `stdbuf`, `ionice`, `setsid`, `xargs`, `env`…): each
one declares its options, its own arguments and whether it admits `--`, and it is normalized by the base name (`/usr/bin/time`); `flock -c` and `su -c`
(also `--command`) analyze their string like `bash -c`, and inherit the mark; the abbreviations of `env -S` (`--split`, `--s`, `--split=`) are equivalent to `-S`.
The decoding of the numeric escapes of an incomplete reading is repeated until a **fixed point** (8 rounds; if it still changes, it is an
opaque reading and is denied), so a git encoded twice (`$'\x24\x27\x5cx67it\x27'`) does not pass either. The work branch is **always** looked up
(`decide()` calls `branch_fn` in any non-empty Bash command): no decision depends on `git` appearing in lowercase.
The three runtimes go through the same launcher and behave the same
(`tests/test_native_guard_failclosed.py`, `tests/hook-guard-failclosed.test.mjs`).

It keeps the existing recursion of shell `-c` and `eval`, up to depth 3.
It does not expand variables, resolve aliases, open scripts or inspect
external Git configuration. The dispatcher recognizes the PowerShell tool, but
its assignments and scripts are outside this literal grammar. It does not
constitute a sandbox. `{"git": false}` disables this rule in
`.claude/dev.json` → `guardrails`.

Degradation: with the plugin launcher (`hooks/run-hook.mjs`), without `python3` the protected role is **denied** (missing interpreter, see
above) and the rest continues; only the inherited wrapper `hooks/implementer-guardrail.sh` warns once (`systemMessage`) and does not
block. An internal error of the script **denies** with an explicit reason (fails closed, fix12: only the hooks of the
protected role, implementer and architect, launch the `pre-tool` mode; allowing on an exception would open exactly the
protection that exists for them), and a stdin that is not JSON is still allowed. To disable: `.claude/dev.json` →
`"guardrails": false` (everything, with a warning) or `{"alcance": false, …}` per rule. **A DENY is not an
error**: the agent reads the reason and changes file or branch.

Its skills (`jira-sync`, `confluence-publish`) are opt-in and are invoked on demand: the agent
does **not** preload them with the native field `skills:` (≈15k tokens per startup; token-diet rule of
rule 4 of `CONVENTIONS.md`).

**Skills without the `Skill` tool.** `Skill` belongs to Claude Code and `tools:` leaves it out on purpose: the agent
body gives the path `skills/<x>/SKILL.md` of each skill that it orders to invoke (`tdd`, `debug-root-cause`,
`dependency-upgrade`, `adversarial-review`, `unit-tests`), which is valid in the three runtimes; `tests/test_agent_tools_skill.py`
watches it for all agents. Adding `Skill` to `tools:` is subject to a test in a real session (M-A).

Separately, `agent-kits/shared/scope-check.py` checks the scope of the **complete diff**
(changed files vs. the ledger's `Archivos` fields; exit 0 is mandatory in its DoD and as the gate
before the two-lens review in `/dev-cycle`). A rename counts by its **two ends**
(the script requests the diff with `--no-renames`): moving a file from an undeclared path is out
of scope even if the destination is in scope, so the origin also goes in `Archivos`. An
`Archivos` entry whose braces generate more than 1024 patterns gives exit 2 with the entry and its task: narrow it
with a glob or a folder. And **exit 0 is not enough**: if the script prints
⚠️ —on **stderr**, and in the key `avisos` (warnings) if the command is repeated with `--json`— it means that a glob of
`alcance.excluir` is turning off the gate, and the DoD treats it as an Important gap —narrow the glob,
declare the files or justify the exclusion in the ledger—; the skill `adversarial-review` reads the
same warnings in its prior gate. The ⚠️ is **a single trigger with two forms**, and both
require the user exclusion to be doing the heavy lifting (≥ 3 files and ≥ half of the
diff, counting only what the default does NOT exclude), whether it leaves the "out of scope" list empty or
eats that fraction with a single glob: a legitimate exclusion that only removes noise never
warns, because a ⚠️ in every green run would be a perpetual Important gap that is impossible to close.
Below that threshold there is no ⚠️, but there is no silence either: the script **always** publishes an ℹ️
line —stderr, and keys `info`/`excluidos_usuario` of `--json`— with the files that each
user glob hides and its pattern. It is visibility, not a verdict: the DoD orders to read it and check that what is
excluded is what was meant to be excluded; the gap appears if undeclared code shows up there.

## Project technical memory

`knowledge-find.py --fichero src/ejemplo.py --json` looks for explicit project sources in current approved entries. Repeat `--fichero` for several paths. The lookup is local and incompatible with `--intent`. The brief alternates matches by file and by area, without repeating an ID and with 2,400 characters at most. At session start, each line distinguishes inherited and approved memory and gives the approval date when it is available.

Look up relevant memory with `agent-kits/shared/knowledge-check.md`: accepted legacy and
approved entries keep their states/authority; proposals are not applied as doctrine. A resolved ambiguity that crosses the threshold is proposed with decision and evidence from the code.
Use `agent-kits/shared/knowledge-curation.py propose --root <proyecto> --filename <nombre.md>
--producer implementer` with Markdown on stdin and JSON output. The service redacts, creates only pending entries
without `estado` and returns path/SHA. It does not write or promote new entries in legacy. Without the service,
report it as pending and do not fall back to Write/Edit. Curator decides; `apply` persists tied to the original SHA,
with a reason and valid metadata. Conflict/high impact requires human resolution, not a date.
[Contract](../../roadmap/2026-10-07-catalog-capabilities/comparisons/memory-curation-contract.md).

## Canonical ledger

`tasks.md` is the **single source of truth** for progress. If other tools with their
own record coexist (todo-list, external SDD orchestrators), those records are a
mirror, not a source. See rule 8 of [`CONVENTIONS.md`](../CONVENTIONS.md).

## Usage

```
@implementer implement the plan docs/roadmap/2026-07-10-mi-feature/
@implementer execute phase 2
```

Or, inside the complete cycle, through the command `/dev-cycle`. `implementer` is **the** implementation
engine of the plugin: the cycle does not delegate implementation to any external orchestrator.
`tasks.md` is always the canonical ledger.
With `subagentes: true` in `dev.json`, `/dev-cycle` dispatches the tasks to **fresh-context
subagents** (deterministic brief from `task-brief.py`) and `implementer` acts as the fallback
when a dispatch fails twice.

## Dependencies

- Agent `qa` (testing handoff when it finishes).
- Shared kit: `usage-meter.py` (measurement per task), `ledger-lint.py`; the constitution is read directly from `docs/CONSTITUTION.md` (the Lens A fragment is not a dependency).
- Config `.claude/dev.json` (opt-in: `tdd` · `worktree` · `subagentes`; defaults off).

## Common technical context

Apply `agent-kits/shared/capability-check.md` with your role and the package/areas of
the task. The selection shares the ledger's criteria and scenarios; read
only the relevant maps/references. Stack-practices consolidates PHP/CodeIgniter,
Python and React. The role's methods, artifacts and gates keep their owner.
If no selector or guide is available, warn about the limit and continue with the
task contract; do not confuse selection with execution, tools or permissions.

## Optional per-project integrations

The role uses `project-integrations.md` for its events and requires neither Jira nor Confluence. See the [detailed workflow](../guides/core-workflows.md) and the [project adapters](../CUSTOMIZATION.md). The remote destination, receipts and permissions belong to the adapter; the local gates keep their owner.

## Context and reads

Apply the [shared discipline](../../../agent-kits/shared/read-discipline.md):
reuse current navigation, read relevant sources and keep all the
criteria and gates of the role. Receipts do not replace analysis, approval or tests.
[Measurement and examples](../TOKEN-EFFICIENCY.md).

**Core and classic flow (plugin-audit-2 T-19).** `agents/implementer.md` is a core:
guardrails, ledger, per-task rules, commits, rationalization table and DoD. The subagent
dispatched with a brief also loads it and needs nothing more. Without a brief (direct invocation or
fallback of a dispatch), the agent also reads
[`classic-flow.md`](../../../agent-kits/implementer/references/classic-flow.md): context,
constitution and memory, branch or worktree, ledger writing, phase view, measurement, integrations, phase verification and
handoff to qa. The reference travels in the common payload (`agent-kits/`) to Codex and OpenCode.

### Closing authority

Whoever writes the ledger (the orchestrator with a brief, the implementer without one) records criteria and evidence in `tasks.md`. The plugin moves tasks and recalculates the phase at each handover. `/dev-cycle` coordinates the states of the plan and the spec; when the implementation is invoked separately, a handoff is also delivered. QA provides evidence, and the spec only moves to `implementada` (implemented) with the retro gate green.
