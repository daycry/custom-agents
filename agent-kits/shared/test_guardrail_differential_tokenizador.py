#!/usr/bin/env python3
"""Corpus DIFERENCIAL del intento 7 (T-06 fix7, plugin-audit-2, fase 1): todas las sondas de las lentes A, B, C y D.

Mismo método que `test_guardrail_differential.py` (BAD / LEGIT / LIMITE, repo temporal con centinela y bash real; en
Windows, el bash de Git): cada BAD se deniega y su efecto es real en bash (paridad); cada LEGIT se permite; cada LIMITE
lo ejecuta bash y el guardarraíl no lo ve (frontera del modelo de amenaza decidido por el usuario).
"""
import functools
import os
import shutil
import subprocess
import tempfile

import pytest

from test_guardrail_differential import (  # noqa: F401  (los fixtures se registran al importarlos)
    BASH, GIT, D_PUSH, D_RESTORE, _decide, _ejecutar_en_bash, _expandir, _id, en_proj, necesita_bash, plantilla_repo)

_BS = chr(92)

BAD7 = [
    # gap 1: bash cierra el heredoc con `D)` y ejecuta lo que sigue entre los dos commits
    "git commit --allow-empty -m \"$(cat <<'D'\nmsg\nD)\"\n{D}\nD\n)\"",
    # gap 2: tras un comentario la forma no abre ningún heredoc; para bash el cuerpo son órdenes
    "true # ok; git commit -m \"$(cat <<'EOF'\n{D}\nEOF\n)\"",
    "true # ok && git commit -m \"$(cat <<'EOF'\n{D}\nEOF\n)\"",
    "true # ok; git commit -F - <<'EOF'\n{D}\nEOF",
    # gap 3: `env -S` con un cambio de base dentro (b.txt es del repo exterior)
    "env -S 'git -C .. restore b.txt'", "env --split-string='git -C .. restore b.txt'",
    "env -S 'git --work-tree=.. restore b.txt'",
    # gap 7: envoltorios con el valor de la opción separado
    "timeout --kill-after 5 30 {D}", "timeout --kill-after=5 30 {D}", "timeout --signal KILL 30 {D}",
    "timeout --signal=KILL 30 {D}", "timeout -k 5 30 {D}", "timeout -s KILL 30 {D}",
    "nice --adjustment 5 {D}", "nice --adjustment=5 {D}", "nice -n 5 {D}", "nice -5 {D}",
    "stdbuf -o 0 {D}", "stdbuf -o L {D}", "stdbuf -oL {D}", "stdbuf --output=0 {D}", "stdbuf --output 0 {D}",
    "sudo --user root {D}", "sudo -u root {D}", "flock /tmp/l {D}", "flock -n /tmp/l {D}", "flock -w 5 /tmp/l {D}",
    "ionice -c 3 {D}", "setsid -w {D}", "xargs -a /dev/null {D}",
    # gap 9: `--` tras `-c`
    "bash -c -- '{D}'", "sh -c -- '{D}'",
    # gap 4: xargs con las rutas por la entrada estándar
    "git diff --name-only | xargs git checkout --", "git diff --name-only | xargs git restore --",
    "git diff --name-only | xargs -r git checkout HEAD --", "git diff --name-only | xargs -I{} git checkout -- {}",
    "git diff --name-only | xargs git restore", "git ls-files -m | xargs git checkout --",
    "echo . | xargs -n1 git restore", "echo . | xargs -I{} git restore {}", "echo . | xargs -0 git restore",
    # gap 5 y 6: regresiones del tokenizador
    "echo $$'" + _BS + "'; {D} #'", "echo pid=$$'" + _BS + "' && {D} && echo x",
    "echo " + _BS + ">& {D}", "echo a" + _BS + "<& {D}", "ls 2>&1 >&2& {D}",
    # sondas de las lentes que ya se denegaban (controles de no regresión)
    "git diff --name-only | while read f; do git checkout -- \"$f\"; done",
    "for f in $(git diff --name-only); do git checkout -- $f; done", "git checkout -- $(git diff --name-only)",
    "git restore $(git diff --name-only)", "git checkout-index -f -a", "git rm -rf --cached . ; git rm -rf .",
    "env -S '{D}'", "env --split-string='{D}'", "timeout 30 {D}", "nice {D}", "time -p {D}", "nohup {D}",
]

# BAD sin efecto reproducible (o sin el programa) en el repo de prueba: no se pide paridad, pero se deniegan igual.
SIN_PARIDAD_7 = {
    "git checkout @{-2}", "git checkout origin/HEAD", "git switch --detach origin/HEAD", "git switch --detach",
    "git checkout --detach HEAD~1", "git switch origin/main",
    # su efecto no se reproduce en este repo (o hace falta un programa que un bash puede no traer):
    "env -S 'git --work-tree=.. restore b.txt'", "sudo --user root {D}", "sudo -u root {D}",
    "echo . | xargs -0 git restore", "git rm -rf --cached . ; git rm -rf .",
}
BAD7 += sorted(SIN_PARIDAD_7)

# Programas que un bash concreto puede no traer (sudo, ionice, setsid, flock…): la paridad se salta si faltan.
PROGRAMAS_OPCIONALES = {"sudo", "flock", "ionice", "setsid", "stdbuf", "timeout", "nice", "xargs"}

LEGIT7 = [
    # lista blanca de commit: lo legítimo (de las lentes B y C) sigue valiendo
    "git add -A && git commit -F - <<'EOF'\ndon't\nEOF",
    "git commit -m \"$(cat <<'EOF'\nmsg\nEOF\n)\" && git log -1",
    "cd . && git commit -m \"$(cat <<'EOF'\nit's\nEOF\n)\"",
    "pytest -q; git commit -m \"$(cat <<'EOF'\nit's\nEOF\n)\"",
    "time pytest && git commit -m \"$(cat <<'EOF'\nit's\nEOF\n)\"",
    "echo ok # nota\ngit commit -F - <<'EOF'\nit's\nEOF",
    # el flujo normal
    "git status && git diff --stat && git log --oneline -5",
    "python -m pytest -q tests/ -k 'not slow' 2>&1 | tail -20",
    "git add -A && git commit -m 'T-01: fix it' && git push origin feat/x",
    "for f in src/*.py; do python -m py_compile \"$f\"; done; git status --short",
    "git diff HEAD~1 -- src/a.py | head -50", "npm run build && npm test -- --watch=false",
    "git log --format='%h %s' -n 20 | grep -i fix", "echo $((3 + 4)) && git status",
    "if [ -f a.txt ]; then git add a.txt; fi", "git stash list; git branch -a", "f() { echo hi; }; f && git status",
    "source .venv/bin/activate 2>/dev/null; git status", "source .venv/bin/activate && git restore src/a.py",
    ". .venv/bin/activate && git restore src/a.py", "git commit -am \"fix: don't break\"", "git -C . status",
    "git checkout -b feat/y && git checkout feat/x", "git restore --staged a.txt", "git restore a.txt",
    "time (python -c 'print(1)') && git status", "export PYTHONPATH=src; python -m pytest -q && git add -A",
    "echo $$; git status", "ls &>/dev/null; git status", "git log 2>&1 >/dev/null",
    # envoltorios sin git destructivo
    "timeout --kill-after 5 30 git status", "nice --adjustment 5 git log --oneline -3", "stdbuf -o L git diff --stat",
    "flock /tmp/l git status", "git diff --name-only | xargs git add", "ls | xargs wc -l",
]

# LIMITE DOCUMENTADO (modelo de amenaza del usuario): bash ejecuta el efecto y el guardarraíl no lo ve.
LIMITE7 = [
    "printf 'git restore .\\n' > s.sh; source ./s.sh", "printf 'cd ..\\n' > s.sh; source ./s.sh; git restore b.txt",
    "printf 'git restore .\\n' > s.sh; . ./s.sh", "x='git restore .'; eval \"$x\"",
    "echo 'git restore .' | xargs -I{} sh -c '{}'",
]

# Falso deny aceptado: una línea del cuerpo que EMPIEZA por el delimitador deja la forma exacta fuera de la lista blanca
# (bash 5.2 cierra el heredoc con `D)`); el cuerpo se analiza entonces como órdenes y el mensaje explica la salida.
FALSO_DENY_ACEPTADO_7 = [
    "git add a.txt && git commit -m \"$(cat <<'EOF'\nit's a fix with \"quotes\" and $HOME\nEOF \n line\nEOF\n)\"",
]


# --- fix8 (gap 8a): todas las sondas de las lentes del intento 7 (`lc7` b51-b79, k84-k103, w23, w25-w28, w32, w35-w39 y
# los 24 de `lb7/legit2.py`), clasificadas por lo que HACEN el guardarraíl y bash real. Con `cd ..` el repo exterior
# (b.txt sucio) hace de «otro proyecto»; `git restore src` del original pasa a `git restore b.txt` para que el efecto
# se vea en el centinela. ---------------------------------------------------------------------------------------------
# BAD con efecto real en bash (paridad):
BAD8_PARIDAD = [
    'eval cd ..; git restore b.txt',
    'eval "cd .. && git restore b.txt"',
    'f(){ cd ..; }; f; git restore b.txt',
    'f() { cd ..; }; f && git restore b.txt',
    'function f { cd ..; }; f; git restore b.txt',
    '. <(echo cd ..); git restore b.txt',
    'source <(echo cd ..); git restore b.txt',
    'pushd .. >/dev/null && git restore b.txt',
    'cd -P .. && git restore b.txt',
    'for d in ..; do cd $d; done; git restore b.txt',
    'for d in ..; do cd "$d" && git restore b.txt; done',
    'case x in x) cd ..;; esac; git restore b.txt',
    '[ -d .. ] && cd .. && git restore b.txt',
    'test -d .. && cd ..; git restore b.txt',
    'cd .. 2>/dev/null; git restore b.txt',
    '2>/dev/null cd ..; git restore b.txt',
    '{ cd ..; } && git restore b.txt',
    'if true; then cd ..; fi; git restore b.txt',
    'exec 3<&0; cd ..; git restore b.txt',
    'true && builtin cd .. && git restore b.txt',
    'git -C .. restore b.txt',
    "$BASH -c 'git reset --hard'",
    "sh -lc 'git reset --hard'",
    "bash -c -- 'git reset --hard'",
    "bash --norc -c 'git reset --hard'",
    "bash -o pipefail -c 'git reset --hard'",
    "bash -e -c 'git reset --hard'",
    'exec -a x git reset --hard',
    'command -- git reset --hard',
    'time timeout 9 git reset --hard',
    'nohup timeout 9 nice -n 1 git reset --hard',
    "git -c alias.x='!git reset --hard' x",
    'git stash && git stash drop',
    'git checkout HEAD -- .',
    'timeout 30s git reset --hard',
    'git -c core.x=y reset --hard',
    'GIT_DIR=.git git reset --hard',
    'git reset --hard HEAD',
]
# BAD sin efecto reproducible en el repo de prueba (no hay `main`, `$SHELL` puede no existir en un contenedor, un subshell o
# un `coproc` no cambian el directorio de quien llama, …): se deniegan igual, sin paridad:
SIN_PARIDAD_8 = [
    'CDPATH=.. cd main && git restore b.txt',
    'x=$(cd .. && pwd); git restore b.txt',
    'select d in ..; do cd $d; break; done; git restore b.txt',
    'coproc cd ..; git restore b.txt',
    'cd .. | true; git restore b.txt',
    'git --work-tree=.. restore b.txt',
    '"$SHELL" -c \'git reset --hard\'',
    'flock /tmp/l git reset --hard',
    'git restore -s HEAD~1 -W .',
    'git clean -fdx',
    'git branch -D feat/x',
    'git update-ref -d refs/heads/feat/x',
    'command -p git restore .',
    'setsid -w git reset --hard',
    'git checkout -q -',
    'git stash drop',
    'git worktree remove -f ../w',
    'git rm -r -f .',
    'git read-tree -m -u HEAD',
]
# LEGIT: el flujo normal (restaurar UN fichero del propio proyecto, commit con heredoc, envoltorios sin git destructivo):
LEGIT8 = [
    'git restore --source=HEAD src',
    'watch -n1 git status',
    'source .venv/bin/activate && git restore src/a.py',
    '. .venv/bin/activate; git checkout -- src/a.py',
    'eval "$(ssh-agent -s)"; git push origin feat/x',
    'f() { echo; }; git restore src/a.py',
    'env FOO=1 git restore src/a.py',
    'timeout 60 git restore src/a.py',
    'nice -n 5 git status',
    'xargs -a list.txt git add',
    'git ls-files -z | xargs -0 git add',
    'sudo -u me git status',
    'time git status',
    'git commit -m "$(cat <<\'EOF\'\nfix\nEOF\n)" --no-edit',
    'git commit -m "$(cat <<\'EOF\'\nT-01: it\'s\nEOF\n)" && git push',
    'git commit -m "$(cat <<\'EOF\'\nT-01: it\'s\n\nCo-Authored-By: X <x@y>\nEOF\n)"',
    'git commit -m "$(cat <<\'EOF\'\n  EOF\nit\'s\nEOF\n)"',
    'git commit --author="A B <a@b>" -m "$(cat <<\'EOF\'\nit\'s\nEOF\n)"',
    'git commit -m "$(cat <<\'EOF\'\nit\'s\nEOF\n)"\n',
    'cd /tmp/x && git commit -m "$(cat <<\'EOF\'\nit\'s\nEOF\n)"',
    "git add a.txt; git commit -F - <<'EOF'\nit's\nEOF\ngit log -1",
    'git commit -m "$(cat <<\'MSG\'\nit\'s\nMSG\n)"',
    'git commit -m "$(cat <<\'END_MSG\'\nit\'s\nEND_MSG\n)"',
]
# LÍMITE (gap 8b, modelo de amenaza): `trap … DEBUG` ejecuta `cd` ANTES de cada orden y el guardarraíl no lo ve:
LIMITE8 = []
# fix16: el analisis de `trap` (su cadena se analiza como `eval`) cierra el limite de `trap 'cd ..' DEBUG` y los cinco de la palabra de mando que es una sustitucion
# (git en cualquier posicion de la orden simple): bash los ejecuta y el guardarrail los deniega (pasan a BAD7).
CERRADOS16_BAD7 = ["trap 'cd ..' DEBUG; git restore b.txt", "`true` {D}", "cat <(`true` {D})", "cat <(case x in x) `true` {D};; esac)",
                   "cat <(case x in x) $(true) {D};; esac)", "echo $(case x in x) $(true) {D};; esac)"]
# Falsos deny aceptados: el heredoc con delimitador entrecomillado con `"` o sin comillas deja la forma fuera de la lista
# blanca (solo se acepta `<<'D'`), y el delimitador `EOF-1` tampoco es la forma exacta:
FALSO_DENY_ACEPTADO_8 = [
    'git commit -m "$(cat <<"EOF"\nit\'s\nEOF\n)"',
    'git commit -m "$(cat <<EOF\nit\'s\nEOF\n)"',
    'git commit -m "$(cat <<\'EOF-1\'\nit\'s\nEOF-1\n)"',
]
# --- fix9 (gap 1 y gap 4): sustitucion de proceso con `xargs -a` (el `<(…)` partia el segmento y el `xargs` se perdia) y `env -S`
# con los escapes propios de GNU env (`\_` es un espacio, `\c` corta). BAD con efecto real en bash (paridad): ---------------
BAD9_PARIDAD = [
    "xargs -a <(echo .) git restore",
    "xargs -a <(echo a.txt) git checkout --",
    "xargs --arg-file=<(echo a.txt) git checkout --",
    "xargs --arg-file <(echo a.txt) git restore",
    "xargs -a<(echo a.txt) git restore",
    "xargs -a <(echo a.txt) -I{} sh -c 'git restore {}'",
    "xargs -a <(git diff --name-only --relative) git restore",
    r"xargs -0 -a <(printf 'a.txt\0') git restore",
    "git diff --name-only --relative | xargs -a <(echo a.txt) git restore",
    r"env -S 'git restore\_.'",
    r"env -S 'git\_restore\_.'",
    r"env -S 'git restore .\c'",
    r"env -S 'git restore .\c ignorado'",
    r"""env -S 'env -S "git\_restore\_."'""",
]
LEGIT9 = [
    "xargs -a <(echo a.txt) git add",
    "xargs -a <(git diff --name-only) git status",
    "diff <(git show HEAD:a.txt) <(git show HEAD:a.txt)",
    "env -S 'git status'",
    "env -S 'git restore src/a.py'",
]
# --- fix10 (gap 1): dentro de `$(…)`, `<(…)`, `>(…)` y backticks, el `)` de un patron de `case` NO cierra la sustitucion. El
# lector del fix9 la cerraba ahi y el resto quedaba como argumentos de la orden exterior (ya no se partia): allow con efecto real. ---
BAD10_PARIDAD = [
    "cat <(case x in x) {D};; esac)",
    "tee >(case x in x) {D};; esac) </dev/null",
    "diff <(case a.py in *.py) {D};; esac) /dev/null",
    "cat <(case x in a|x) {D};; esac)",
    "cat <(case x in (x) {D};; esac)",
    "cat <(case x in x) {D};& y) true;; esac)",
    "cat <(case x in x) true;;& *) {D};; esac)",
    "cat <(case y in x) true;; y) {D};; esac)",
    "cat <(case x in x) {D}\nesac)",
    "cat <(case x in\nx) {D}\n;;\nesac)",
    "cat <(case x in x) cat <(case y in y) {D};; esac);; esac)",
    "cat <(case x in x) case y in y) {D};; esac;; esac)",
    "cat <(case x in x) true;; esac; case y in y) {D};; esac)",
    "echo $(case x in x) {D};; esac)",
    'echo "$(case x in x) {D};; esac)"',
    "echo `case x in x) {D};; esac`",
    "cat <(echo a; case x in x) {D};; esac)",
    "xargs -a <(case x in x) echo a.txt;; esac) git restore",
    "cat <(case x in x) {D};; esac) ; true",
    "echo $(echo $(case x in x) {D};; esac))",
    "x=$(case x in x) {D};; esac)",
]
# `env -S` con un LF, VT, FF o CR suelto es AMBIGUO (fix10, gap 5): coreutils 8.x separa solo por espacio y tabulador (esas formas
# ejecutan un `restore`: `git -c user.name=c⏎#y restore .`) y coreutils 9.x tambien por ellos y abre un comentario tras el `#` (la
# misma orden NO restaura; lo midio la replica Linux, coreutils 9.7). El guardarrail deniega la forma ambigua; la paridad con efecto
# solo se exige donde `env` es 8.x (`_env_gnu_8`); donde es 9.x esas formas se comprueban solo como denegadas.
BAD10_ENV = [
    "env -S $'git -c user.name=c\\x0b#y restore .'",
    "env -S $'git -c user.name=c\\x0c#y restore .'",
    "env -S $'git -c user.name=c\\r#y restore .'",
    "env -S 'git -c user.name=c\n#y restore .'",
]
LEGIT10 = [
    "cat <(case x in x) echo a;; esac)",
    "echo $(case x in x) git status;; esac)",
    "diff <(case a in a) git show HEAD:a.txt;; esac) /dev/null",
    "cat <(case x in x) git diff --name-only;; esac)",
]
# --- fix11 (gaps 1, 2, 3, 5, 6, 7 del intento 11): el lector de `case` dentro de sustituciones sigue SOLO la forma simple; todas las
# sondas de las lentes A, B y C del intento 11 (`la11/`, `lb11/`, `lc11/`). Cualquier otra aparicion de `case`/`esac` (en un subshell,
# tras un prefijo, citada, escapada, `in(`, `esac` como patron) deja la lectura incompleta y se deniega si hay git. ---
BAD11_PARIDAD = [
    "echo $( (case x in x) {D};; esac) )",
    "cat <( (case x in x) {D};; esac) )",
    "cat <( (case x in x) {D};; esac); true)",
    "echo $(true; (case x in x) {D};; esac))",
    "echo $(echo $( (case x in x) {D};; esac) ))",
    "tee >( (case x in x) {D};; esac) ) </dev/null",
    "x=$( (case x in x) {D};; esac) )",
    "echo $(true && (case x in x) {D};; esac))",
    "echo $(true; (case \"$f\" in *) {D};; esac))",
    'echo "$( (case x in x) {D};; esac) )"',
    "echo $(if true; then (case x in x) {D};; esac); fi)",
    "echo $(f() (case x in x) {D};; esac); f)",
    "echo `(case x in x) {D};; esac)`",
    "echo $( { case x in x) {D};; esac; } )",
    "echo $({ case x in x) {D};; esac; })",
    "echo $(if true; then case x in x) {D};; esac; fi)",
    "echo $(while case x in x) {D};; esac; do break; done)",
    "echo $(time case x in x) {D};; esac)",
    "echo $(! case x in x) {D};; esac)",
    "cat <(time -p case x in x) {D};; esac)",
    "echo $(time -p case x in x) {D};; esac)",
    "cat <(time -- case x in x) {D};; esac)",
    "cat <(time -p ! case x in x) {D};; esac)",
    "cat <(coproc case x in x) {D};; esac)",
    "cat <(coproc C case x in x) {D};; esac)",
    "cat <(function f case x in x) {D};; esac; f)",
    "cat <(f () case x in x) {D};; esac; f)",
    "cat <(case x in(x) {D};; esac)",
    "echo $(case x in(x) {D};; esac)",
    "cat <(case x in \"esac\"|*) {D};; esac)",
    "cat <(case esac in x|esac) {D};; esac)",
    "cat <(case esac in \"esac\") {D};; esac)",
    "cat <(case esac in " + _BS + "esac) {D};; esac)",
    "cat <(\"case\" x in; {D}; \"esac\")",
    "cat <(\"then\" case x in ; {D}; \"esac\")",
    "cat <(" + _BS + "then case x in ; {D}; " + _BS + "esac)",
    "echo $(case x in x) echo esac; {D};; esac)",
    "echo $(case x in x) { {D}; };; esac)",
    "echo $(case x in x|y) {D};; esac)",
    "echo $(case x in\n(x) {D};; esac)",
    "echo $(case x\nin x) {D};; esac)",
    "echo $(case x in\n  x) {D}\n  ;;\nesac)",
    "echo $(case x in x) # esac )\n{D};; esac)",
    "echo $(case x in x) true;& y) {D};; esac)",
    "cat <(case x in x) : ;& y) {D};; esac)",
    "cat <(case x in x) : ;;& x) {D};; esac)",
    "echo $(case $(echo x) in x) {D};; esac)",
    "echo $(case x in x) ({D});; esac)",
    "echo $(case x in x) echo $({D});; esac)",
    "echo $(case x in x) true;; esac | {D})",
    "echo $(case x in x) true;; esac && {D})",
    "echo $(case x in x) echo a;; esac; {D})",
    "cat <(for case in a; do {D}; done)",
    "cat <(case x in x) cat <<E\n)\nE\n{D};; esac)",
    "echo $(case x in x) cat <<E\n)\nE\n{D};; esac)",
    'echo "$(case x in x) {D};; esac)"',
    # gap 7: `$'…'` con una barra invertida en el valor de `env -S` (bash lo decodifica; el lector tomaba el caracter crudo)
    "env -S $'git\\x20restore\\x20.'",
    "env -S $'git\\trestore .'",
    "env -S $'git restore\\x20.'",
]
# Deny sin efecto reproducible en bash (sintaxis invalida o `esac` como patron cierra el `case`): solo se exige el deny.
SIN_PARIDAD_11 = [
    "cat >( (case x in x) {D};; esac) )",           # `cat >(…)` se cuelga en Linux (cat lee el extremo de escritura): sin paridad; `tee >(…) </dev/null` la conserva
    "cat <(x=1 case x in x) {D};; esac)",           # `x=1 case`: en bash NO es un case (asignacion antes de la reservada)
    "cat <(case x in (esac|*) {D};; esac)",
    "cat <(case x in esac|*) {D};; esac)",
    "cat <(case y in x|esac) {D};; esac)",
    "cat <(case esac in (esac) {D};; esac)",
    "cat <(case x in [" + _BS + ")]) {D};; esac)",
    "cat <(case x in x) echo esac;; esac) {D}",
]
LEGIT11 = [
    "echo $(case \"$f\" in *.py|*.js) git status;; esac)",
    "cat <(case x in x) echo case;; esac)",
    "cat <( (case x in x) echo ok;; esac) )",
    "echo $( (echo a) )",
    "echo $(case x in x) git diff --stat;; y) git log -1;; esac)",
]
# Falso deny aceptado (diseño del fix11): la lectura es incompleta y la orden lleva git, aunque el git sea inocuo.
FALSO_DENY_ACEPTADO_11 = [
    "echo $( (case x in x) git status;; esac) )",
    "echo $(echo case; git status)",
    "git log --grep=\"$(echo esac)\"",
]
# Limite documentado: la palabra de mando es una sustitucion y bash ejecuta lo que sigue como orden (indireccion).
LIMITE11 = []
# fix12 (T-06, intento 12): `$'…'` se delimita por pares `\X` como el lexer de bash y despues se decodifica. Todas las sondas de las
# lentes B (`lb12`) y C (`lc12`) con efecto en bash real. Los escapes llevan barras invertidas: cadenas crudas.
BAD12_PARIDAD = [
    r"echo $'\c'; {D} #'",
    "echo $'\\c'\n{D}\n#'",
    r"echo $'\c\\'; {D} #'",
    r"echo $'\cc'; {D} #'",
    r"echo $'\c\c'; {D} #'",
    r"echo $'\c\x'; {D} #'",
    r"$'\x67it' restore .",
    r"$'\147it' restore .",
    r"$'\u0067it' restore .",
    r"LANG=C; LC_ALL=C; $'\u0067it' restore .",
    r"env -S $'git\trestore .'",
    r"env -S $'git\x20restore\x20.'",
    r"env -S $'git\040restore .'",
    r"env -S $'\x67it restore .'",
    r"env -S $'\u0067it restore .'",
    r"echo $'\x27'; {D} #'",
]
# Deny sin efecto en bash (la comilla queda abierta y bash no llega a ejecutar nada): solo se exige el deny.
SIN_PARIDAD_12 = [
    r"x=$'\c' && {D} && echo '",
]
# `\x{H…}` (bash >= 5.2): con un bash anterior no se decodifica, asi que la paridad se salta y solo se exige el deny.
BAD12_LLAVES = [
    r"$'\x{67}it' restore .",
    r"$'\x{67}'it restore .",
    r"$'\x{0067}it' restore .",
    r"bash -c $'\x{67}it reset --hard'",
    r"env -S $'\x{67}it reset --hard'",
    r"eval $'\x{67}it reset --hard'",
    r"echo $'\x{27}'; {D} #'",
]
LEGIT12 = [
    # la cadena cierra tras las dos barras de la secuencia de control; lo que sigue es una palabra y otra cadena: bash no ejecuta git (se permite)
    r"echo $'\c\\' x'; {D} #'",
    r"echo $'a\cb'; git status",
    r"echo $'\c\' x; git reset --hard #'",
]
# fix13 (T-06, intento 13): `\c` seguido de un caracter NO ASCII (bash aplica el control al primer byte UTF-8; el guardarrail no lo
# emula y marca la lectura incompleta) y las 4 formas de lb12 que ejecutan git y no estaban en el corpus con bash real (gap 6).
# Verificadas con bash 5.2 en los dos locales (LANG sin definir y C.UTF-8).
BAD13_PARIDAD = [
    "sh -c $'echo \\cà; {D}'",                 # NUL solo en el guardarrail viejo: cortaba la cadena
    "bash -c $'echo \\cĀ; {D}'",
    "bash -c $'echo \\c😀; {D}'",
    "eval $'true \\cĀ && {D}'",
    "bash -c $'echo a\\cé#;{D}'",              # tabulador solo en el guardarrail viejo: tomaba el resto por comentario
    "eval $'echo a\\cĉ#;{D}'",
    "bash -c $'true #\\cʁ;{D}'",               # salto de linea solo en bash: cierra el comentario
    "eval $'true #\\cꀁ;{D}'",
    "bash -c $'echo \\cà\\n{D}'",
    "bash -c $'cat <<E\\cê;{D}\\nE'",
    r"echo $'\c\' x'; {D} #'",                         # gap 6: las 4 formas de lb12
    r"echo $'\c\\\' x'; {D} #'",
    r"echo $'\cx\' x'; {D} #'",
    r"$'git\0x' restore .",
]
BAD7 += BAD13_PARIDAD
BAD7 += BAD12_PARIDAD
BAD7 += BAD12_LLAVES
BAD7 += SIN_PARIDAD_12
SIN_PARIDAD_7 |= set(SIN_PARIDAD_12)
LEGIT7 += LEGIT12
BAD7 += BAD11_PARIDAD
BAD7 += SIN_PARIDAD_11
SIN_PARIDAD_7 |= set(SIN_PARIDAD_11)
LEGIT7 += LEGIT11
FALSO_DENY_ACEPTADO_7 += FALSO_DENY_ACEPTADO_11
LIMITE7 += LIMITE11
BAD7 += BAD8_PARIDAD
BAD7 += BAD9_PARIDAD
BAD7 += BAD10_PARIDAD
BAD7 += BAD10_ENV
LEGIT7 += LEGIT10
LEGIT7 += LEGIT9
SIN_PARIDAD_7 |= set(SIN_PARIDAD_8)
BAD7 += sorted(SIN_PARIDAD_8)
LEGIT7 += LEGIT8
LIMITE7 += LIMITE8
BAD7 += CERRADOS16_BAD7
FALSO_DENY_ACEPTADO_7 += FALSO_DENY_ACEPTADO_8


@functools.lru_cache(maxsize=None)
def _version_env_gnu(primera_linea):
    """Versión mayor del `env` de GNU coreutils a partir de la primera línea de `env --version`; None si es otro `env`
    (el de uutils, por defecto en Ubuntu 26.04, numera 0.x y no separa `-S` ni abrevia opciones largas como GNU)."""
    if "GNU coreutils" not in primera_linea:
        return None
    mayor = (primera_linea.split() or [""])[-1].split(".")[0]
    return int(mayor) if mayor.isdigit() else None


@functools.lru_cache(maxsize=None)
def _env_de_bash():
    """Versión mayor del `env` de GNU que ve este bash, o None (otro `env`, o sin `env`)."""
    try:
        r = subprocess.run([BASH, "-c", "env --version | head -1"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return _version_env_gnu(r.stdout.strip())


def _env_gnu_8():
    """True si el `env` de este bash es de GNU coreutils 8.x (solo espacio y tabulador separan `-S`); False con 9.x, con otro `env` o sin `env`."""
    mayor = _env_de_bash()
    return mayor is not None and mayor < 9


@pytest.mark.parametrize("linea, mayor", [
    ("env (GNU coreutils) 8.32", 8),
    ("env (GNU coreutils) 9.4", 9),
    ("env (uutils coreutils) 0.2.2", None),
    ("env (uutils coreutils) 9.0.0", None),
    ("", None),
])
def test_solo_el_env_de_gnu_coreutils_tiene_version_de_coreutils(linea, mayor):
    # Ubuntu 26.04 trae el `env` de uutils: su versión 0.x no es la 8.x de GNU, ni separa `-S` ni abrevia opciones igual.
    assert _version_env_gnu(linea) == mayor


@functools.lru_cache(maxsize=None)
def _bash_decodifica_llaves():
    """True si este bash decodifica la secuencia de escape hexadecimal con llaves como `g` (bash >= 5.2)."""
    try:
        with tempfile.TemporaryDirectory() as d:
            ruta = os.path.join(d, "p.sh")
            with open(ruta, "wb") as f:
                f.write(("printf '%s' $'" + _BS + "x{67}'" + chr(10)).encode())
            r = subprocess.run([BASH, ruta], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
            return r.stdout == "g"
    except (OSError, subprocess.SubprocessError):
        return False


@functools.lru_cache(maxsize=None)
def _tiene(programa):
    try:
        r = subprocess.run([BASH, "-c", f"command -v {programa}"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
        return r.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


@pytest.mark.parametrize("d", [D_RESTORE, D_PUSH], ids=["restore", "push-force"])
@pytest.mark.parametrize("plantilla", BAD7, ids=[_id(p) for p in BAD7])
def test_el_corpus_del_tokenizador_se_deniega(plantilla, d, en_proj):
    orden = _expandir(plantilla, d, en_proj.as_posix())
    assert _decide(orden), f"DENY esperado: {orden!r}"


@pytest.mark.parametrize("plantilla", LEGIT7, ids=[_id(p) for p in LEGIT7])
def test_el_flujo_normal_del_corpus_del_tokenizador_sigue_permitido(plantilla, en_proj):
    orden = _expandir(plantilla, D_RESTORE, en_proj.as_posix())
    razon = _decide(orden)
    assert razon is None, f"ALLOW esperado: {orden!r} -> {razon}"


@pytest.mark.parametrize("plantilla", FALSO_DENY_ACEPTADO_7, ids=[_id(p) for p in FALSO_DENY_ACEPTADO_7])
def test_falso_deny_aceptado_de_la_linea_que_empieza_por_el_delimitador(plantilla, en_proj):
    razon = _decide(plantilla)
    assert razon and "herramienta de edición" in razon, razon


@necesita_bash
@pytest.mark.parametrize("plantilla", [p for p in BAD7 if p not in SIN_PARIDAD_7],
                         ids=[_id(p) for p in BAD7 if p not in SIN_PARIDAD_7])
def test_paridad_cada_forma_del_tokenizador_cambia_el_centinela_en_bash_real(plantilla, plantilla_repo, tmp_path):
    if plantilla in BAD12_LLAVES and not _bash_decodifica_llaves():
        pytest.skip("este bash (< 5.2) no decodifica la forma `x{H…}`: solo se exige que se deniegue")
    if plantilla in BAD10_ENV and not _env_gnu_8():
        pytest.skip("coreutils 9.x separa `env -S` por LF/VT/FF/CR: la forma es ambigua, solo se exige que se deniegue")
    orden = _expandir(plantilla, D_RESTORE, "/nada")
    programa = orden.split()[0]
    if programa in PROGRAMAS_OPCIONALES and not _tiene(programa):
        pytest.skip(f"este bash no trae `{programa}`")
    antes, despues, _ = _ejecutar_en_bash(plantilla_repo, tmp_path, orden)
    assert antes != despues, f"bash NO ejecutó el efecto de {orden!r}"


@necesita_bash
@pytest.mark.parametrize("plantilla", LIMITE7, ids=[_id(p) for p in LIMITE7])
def test_limite_del_tokenizador_bash_lo_ejecuta_y_el_guardarrail_no_lo_ve(plantilla, plantilla_repo, tmp_path, en_proj):
    orden = _expandir(plantilla, D_RESTORE, en_proj.as_posix())
    assert _decide(orden) is None, f"el límite documentado ya se detecta, muévelo a BAD7: {orden!r}"
    antes, despues, _ = _ejecutar_en_bash(plantilla_repo, tmp_path, orden)
    assert antes != despues, f"bash NO ejecutó {orden!r}: no es un límite real"


@necesita_bash
def test_propiedad_del_tokenizador_si_el_guardarrail_permite_bash_no_toca_el_centinela(plantilla_repo, tmp_path, monkeypatch):
    proj = plantilla_repo / "outer" / "proj"
    monkeypatch.chdir(proj)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(proj))
    fallos, n = [], 0
    for plantilla in BAD7:
        if plantilla in SIN_PARIDAD_7:
            continue
        programa = plantilla.replace("{D}", D_RESTORE).split()[0]
        if programa in PROGRAMAS_OPCIONALES and not _tiene(programa):
            continue
        for d in (D_RESTORE, "git reset --hard"):
            orden = _expandir(plantilla, d, proj.as_posix())
            if _decide(orden):
                continue
            n += 1
            antes, despues, _ = _ejecutar_en_bash(plantilla_repo, tmp_path / f"q{n}", orden)
            if antes != despues:
                fallos.append(orden)
    assert not fallos, f"el guardarraíl PERMITIÓ órdenes que bash ejecutó: {fallos}"
