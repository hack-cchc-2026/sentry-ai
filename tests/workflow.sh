#!/usr/bin/env bash
set -euo pipefail
bin="$1"
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT
db="$tmp/workflow.sqlite3"

s() { "$bin" --db "$db" "$@"; }
contains() {
  if [[ "$1" != *"$2"* ]]; then
    printf 'Expected substring %q in %q\n' "$2" "$1" >&2
    exit 1
  fi
}
rejects() {
  local expected="$1" code="$2" out rc=0
  shift 2
  out="$(s "$@" 2>&1)" || rc="$?"
  if [[ "$rc" != "$expected" ]]; then
    printf 'Expected exit %s, got %s: %s\n' "$expected" "$rc" "$out" >&2
    exit 1
  fi
  contains "$out" "\"error\":\"$code\""
}
contains "$(s init-fixture)" '"fixture":true'
rejects 5 fixture_database_already_exists init-fixture
contains "$(s a-viewer plan torre instalaciones)" '"revision":"R4"'
contains "$(s b-inspector plan torre instalaciones)" '"revision":"R9"'
rejects 3 unknown_actor impostor plan torre instalaciones
rejects 4 approved_plan_not_found a-viewer plan torre cubierta
rejects 2 invalid_identifier a-viewer plan "' OR 'x'='x" instalaciones
rejects 3 role_forbidden a-viewer intake torre instalaciones R4 a-foreman key forbidden
rejects 5 stale_plan a-inspector intake torre instalaciones R3 a-foreman stale wrong
rejects 4 foreman_not_found a-inspector intake torre instalaciones R4 b-foreman wrong other
rejects 2 invalid_summary a-inspector intake torre instalaciones R4 a-foreman ctrl $'bad\ncontrol'
# Windows argv is UTF-16, so Git Bash may normalise an overlong UTF-8 byte pair before
# the process starts. Exercise a real C1 control there and keep the overlong-byte check
# on POSIX.
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*) invalid_utf8=$'\xc2\x80' ;;
  *) invalid_utf8=$'\xc0\xaf' ;;
esac
rejects 2 invalid_summary a-inspector intake torre instalaciones R4 a-foreman utf "$invalid_utf8"
contains "$(s a-inspector intake torre instalaciones R4 a-foreman report-1 'Bandejas: revisión en nivel 03')" '"issue":1,"state":"assigned","replayed":false'
contains "$(s a-inspector intake torre instalaciones R4 a-foreman report-1 'Bandejas: revisión en nivel 03')" '"issue":1,"state":"assigned","replayed":true'
rejects 5 retry_key_conflict a-inspector intake torre instalaciones R4 a-foreman report-1 'Distinto'
rejects 4 issue_not_found b-inspector issue 1
rejects 4 issue_not_found a-other-foreman issue 1
rejects 4 issue_not_found a-viewer issue 1
rejects 4 issue_not_found b-foreman ack 1 x
rejects 4 issue_not_found a-other-foreman ack 1 x
rejects 3 role_forbidden a-inspector ack 1 x
contains "$(s a-foreman ack 1 ack-1)" '"issue":1,"state":"acknowledged","replayed":false'
contains "$(s a-foreman ack 1 ack-1)" '"issue":1,"state":"acknowledged","replayed":true'
rejects 5 already_acknowledged a-foreman ack 1 ack-2
rejects 5 retry_key_conflict a-foreman ack 2 ack-1
row="$(s a-inspector issue 1)"
contains "$row" '"summary":"Bandejas: revisión en nivel 03"'
contains "$row" '"state":"acknowledged"'
contains "$row" '"audit_count":2'
# The same request key remains available to the other tenant. Do not disclose that case to tenant A.
contains "$(s b-inspector intake torre instalaciones R9 b-foreman report-1 'Otro tenant')" '"issue":2,"state":"assigned","replayed":false'
rejects 4 issue_not_found a-inspector issue 2
# Distinct processes retry concurrently against the same durable key.
s a-inspector intake torre instalaciones R4 a-foreman parallel 'Caso concurrente' >"$tmp/one" &
p1=$!
s a-inspector intake torre instalaciones R4 a-foreman parallel 'Caso concurrente' >"$tmp/two" &
p2=$!
wait "$p1"; wait "$p2"
contains "$(cat "$tmp/one")" '"issue":3'
contains "$(cat "$tmp/two")" '"issue":3'
if [[ "$(grep -hc '"replayed":false' "$tmp/one" "$tmp/two" | paste -sd+ -)" != "0+1" && "$(grep -hc '"replayed":false' "$tmp/one" "$tmp/two" | paste -sd+ -)" != "1+0" ]]; then
  echo 'Expected exactly one new parallel intake' >&2
  exit 1
fi
contains "$(s a-foreman issue 3)" '"audit_count":1'
printf 'PASS: revision, UTF-8 input, persistence, role, tenant, retry conflicts and concurrent durable retries\n'
