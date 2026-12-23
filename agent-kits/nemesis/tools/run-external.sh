#!/usr/bin/env bash
# ============================================================================
# run-external.sh — orchestrate the installed external tools against a LOCAL
# target, guardrailed. Raw outputs are dropped in <out-dir>/raw/ for the agent
# to read and fold into findings.json.
#
# Usage:  run-external.sh <target-url> <out-dir> [--sqli "<url-with-param>"]
#
# Runs by default (safe, non-exploitative): httpx, wafw00f, testssl, nuclei,
# nikto. sqlmap runs ONLY when --sqli is passed with an explicit parameterised
# URL (active exploitation — opt-in).
# ============================================================================
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
. "$HERE/lib-guardrail.sh"

TARGET="${1:?usage: run-external.sh <target-url> <out-dir> [--sqli <url>]}"
OUTDIR="${2:?missing out-dir}"
SQLI=""
[ "${3:-}" = "--sqli" ] && SQLI="${4:-}"

guardrail_assert "$TARGET"
[ -n "$SQLI" ] && guardrail_assert "$SQLI"
# Every tool gets the URL rebuilt from what was checked, always as ONE argument (never inside
# a `bash -c` string). Bare hosts become a URL: several tools would otherwise read them as a
# file, a list or a CIDR range.
TARGET="$(guardrail_canonical "$TARGET")" || exit 3
[ -z "$SQLI" ] || SQLI="$(guardrail_canonical "$SQLI")" || exit 3
AUTHORITY="$(guardrail_authority_of "$TARGET")" || exit 3
# A proxy from the environment would be a third-party host.
unset http_proxy https_proxy all_proxy HTTP_PROXY HTTPS_PROXY ALL_PROXY
# Without those variables Python tools read the system proxy (Windows registry, macOS settings);
# '*' disables every proxy.
export NO_PROXY='*' no_proxy='*'
# Git for Windows: do not rewrite URL arguments as paths.
export MSYS2_ARG_CONV_EXCL='http'

ROOT="${SECURITY_TOOLS_DIR:-$HOME/.claude/security-tools}"
BIN="$ROOT/bin"
export PATH="$BIN:$PATH"
RAW="$OUTDIR/raw"; mkdir -p "$RAW"
EXE=""; case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) EXE=".exe";; esac
avail(){ [ -x "$BIN/$1$EXE" ] || [ -x "$BIN/$1" ] || command -v "$1" >/dev/null 2>&1; }
echo ">> external tools target: $TARGET  (host: $AUTHORITY)"
echo ">> tool dir: $BIN"

# Redirects: httpx does not follow them unless asked, testssl only talks to the given host, and
# nikto keeps the connection on the target; the other three need their option to stop. With --batch sqlmap would
# also follow a page's meta/JS refresh; --answers declines that question.
if avail httpx; then
  echo ">> httpx (fingerprint)"
  printf '%s\n' "$TARGET" | httpx -silent -duc -title -tech-detect -status-code -server -json \
    > "$RAW/httpx.json" 2>/dev/null || true
else echo "  [--] httpx not installed"; fi

if avail wafw00f; then
  echo ">> wafw00f (WAF detect)"
  wafw00f --noredirect "$TARGET" > "$RAW/wafw00f.txt" 2>&1 || true
else echo "  [--] wafw00f not installed"; fi

if avail testssl && [ "${TARGET#https://}" != "$TARGET" ]; then
  echo ">> testssl (TLS)"
  testssl --quiet --color 0 --jsonfile "$RAW/testssl.json" "$AUTHORITY" >/dev/null 2>&1 || true
else echo "  [--] testssl skipped (not installed or http target)"; fi

if avail nuclei; then
  # safe template set: misconfig/exposures/tech; no intrusive/dos templates.
  # -disable-redirects overrides templates that ask to follow them; -no-interactsh keeps the
  # target from being told to call public OAST servers.
  echo ">> nuclei (templated checks)"
  nuclei -silent -disable-redirects -no-interactsh -u "$TARGET" -severity low,medium,high,critical \
    -tags misconfig,exposure,tech,default-login -jsonl -o "$RAW/nuclei.jsonl" >/dev/null 2>&1 || true
else echo "  [--] nuclei not installed"; fi

if avail nikto; then
  echo ">> nikto (web server scan)"
  nikto -host "$TARGET" -nocheck -maxtime 120s -nointeractive -output "$RAW/nikto.txt" >/dev/null 2>&1 || true
else echo "  [--] nikto not installed"; fi

if [ -n "$SQLI" ]; then
  if avail sqlmap; then
    echo ">> sqlmap (ACTIVE SQLi — opt-in) on: $SQLI"
    sqlmap -u "$SQLI" --batch --ignore-redirects --answers "refresh intent=N" --ignore-proxy \
      --level 1 --risk 1 --crawl 0 --output-dir "$RAW/sqlmap" > "$RAW/sqlmap.txt" 2>&1 || true
  else echo "  [--] sqlmap not installed"; fi
fi

echo ">> raw outputs in: $RAW"
ls -1 "$RAW" 2>/dev/null | sed 's/^/   - /'
