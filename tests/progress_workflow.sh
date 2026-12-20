#!/usr/bin/env bash
set -euo pipefail
bin="$1"
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT
db="$tmp/progress.sqlite3"
checks=0

s() { "$bin" --db "$db" "$@"; }
contains() {
  checks=$((checks+1))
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
observation_id() {
  printf '%s' "$1" | sed -n 's/.*"observation":\([0-9][0-9]*\).*/\1/p'
}
require_equal() {
  checks=$((checks+1))
  if [[ "$1" != "$2" ]]; then
    printf 'Expected %q, got %q\n' "$2" "$1" >&2
    exit 1
  fi
}

contains "$(s init-fixture)" '"fixture":true'
rejects 5 fixture_database_already_exists init-fixture

# No evidence is not the same fact as a verified zero.
empty="$(s a-viewer progress torre instalaciones R4 bandeja-nivel-03 instalacion-bandejas 2026-01-15)"
contains "$empty" '"status":"insufficient_evidence","reason":"insufficient_evidence","progress":null'
contains "$empty" '"forecast":{"status":"not_evaluated","reason":"insufficient_evidence"}'

# A viewer can read, but cannot record evidence or invent an actor.
rejects 3 role_forbidden a-viewer observe torre instalaciones R4 bandeja-nivel-03 instalacion-bandejas 2026-01-01 0 metre proof-unauth unauth-1
rejects 3 unknown_actor outsider progress torre instalaciones R4 bandeja-nivel-03 instalacion-bandejas 2026-01-15

first="$(s a-inspector observe torre instalaciones R4 bandeja-nivel-03 instalacion-bandejas 2026-01-01 0 metre proof-band-01 obs-band-01)"
contains "$first" '"state":"recorded","replayed":false'
zero="$(s a-viewer progress torre instalaciones R4 bandeja-nivel-03 instalacion-bandejas 2026-01-15)"
contains "$zero" '"status":"ready","reason":null'
contains "$zero" '"observed":{"quantity":0,"unit":"metre","evidence_date":"2026-01-01"}'
contains "$zero" '"baseline":{"quantity":60,"unit":"metre","checkpoint_due":"2026-01-15"}'
contains "$zero" '"deviation":{"percentage_points":-60,"unit":"percentage_points"}'
contains "$zero" '"forecast":{"status":"insufficient_dates","reason":"insufficient_dates"}'

second="$(s a-inspector observe torre instalaciones R4 bandeja-nivel-03 instalacion-bandejas 2026-01-08 20 metre proof-band-02 obs-band-02)"
contains "$second" '"state":"recorded","replayed":false'
partial="$(s a-viewer progress torre instalaciones R4 bandeja-nivel-03 instalacion-bandejas 2026-01-15)"
contains "$partial" '"status":"ready"'
contains "$partial" '"forecast":{"status":"insufficient_dates","reason":"insufficient_dates"}'

# Exact retries return the first receipt; reusing a key for new data conflicts.
repeat="$(s a-inspector observe torre instalaciones R4 bandeja-nivel-03 instalacion-bandejas 2026-01-08 20 metre proof-band-02 obs-band-02)"
contains "$repeat" '"state":"recorded","replayed":true'
require_equal "$(observation_id "$repeat")" "$(observation_id "$second")"
rejects 5 retry_key_conflict a-inspector observe torre instalaciones R4 bandeja-nivel-03 instalacion-bandejas 2026-01-08 21 metre proof-band-02 obs-band-02

third="$(s a-inspector observe torre instalaciones R4 bandeja-nivel-03 instalacion-bandejas 2026-01-15 40 metre proof-band-03 obs-band-03)"
contains "$third" '"state":"recorded","replayed":false'
ready="$(s a-viewer progress torre instalaciones R4 bandeja-nivel-03 instalacion-bandejas 2026-01-15)"
contains "$ready" '"status":"ready","reason":null'
contains "$ready" '"progress":{"revision":"R4","evidence_date":"2026-01-15"'
contains "$ready" '"baseline":{"quantity":60,"unit":"metre","checkpoint_due":"2026-01-15"}'
contains "$ready" '"observed":{"quantity":40,"unit":"metre","evidence_date":"2026-01-15"}'
contains "$ready" '"total":{"quantity":100,"unit":"metre"}'
contains "$ready" '"deviation":{"percentage_points":-20,"unit":"percentage_points"}'
contains "$ready" '"forecast":{"status":"ready","reason":null,"estimated_finish":"2026-02-05","earliest_finish":"2026-02-05","latest_finish":"2026-02-05","units_per_day":2.857142857142857,"days_vs_schedule":7,"qualifying_dates":3}'

# Freshness is evaluated at the explicit cutoff, never against wall-clock time.
stale="$(s a-viewer progress torre instalaciones R4 bandeja-nivel-03 instalacion-bandejas 2026-01-30)"
contains "$stale" '"status":"stale_evidence","reason":"stale_evidence","progress":null'
contains "$stale" '"forecast":{"status":"not_evaluated","reason":"stale_evidence"}'

# A stale revision is rejected both when recording and when assessing.
rejects 5 stale_plan a-viewer progress torre instalaciones R3 bandeja-nivel-03 instalacion-bandejas 2026-01-15
rejects 5 stale_plan a-inspector observe torre instalaciones R3 bandeja-nivel-03 instalacion-bandejas 2026-01-15 41 metre proof-stale-rev obs-stale-rev
rejects 5 stale_plan a-viewer progress torre instalaciones R99 bandeja-nivel-03 instalacion-bandejas 2026-01-15
rejects 4 approved_plan_not_found a-viewer progress torre cubierta R1 bandeja-nivel-03 instalacion-bandejas 2026-01-15

# A well-formed capture in the wrong unit is persisted and makes the kernel
# withhold progress as invalid_observation instead of coercing or guessing.
contains "$(s a-inspector observe torre instalaciones R4 losa-nivel-03 hormigon-losa 2026-01-31 10 metre proof-losa obs-losa)" '"state":"recorded"'
bad_unit="$(s a-viewer progress torre instalaciones R4 losa-nivel-03 hormigon-losa 2026-01-31)"
contains "$bad_unit" '"status":"invalid_observation","reason":"invalid_observation","progress":null'
contains "$bad_unit" '"forecast":{"status":"not_evaluated","reason":"invalid_observation"}'

# Older-revision evidence still exists, but it cannot silently stand in for R4.
old_history="$(s a-viewer progress torre instalaciones R4 muro-nivel-04 hormigon-muro 2026-01-15)"
contains "$old_history" '"status":"revision_mismatch","reason":"revision_mismatch","progress":null'
contains "$(s a-inspector observe torre instalaciones R4 muro-nivel-04 hormigon-muro 2026-01-15 40 metre proof-muro obs-muro)" '"state":"recorded"'
rev_boundary="$(s a-viewer progress torre instalaciones R4 muro-nivel-04 hormigon-muro 2026-01-15)"
contains "$rev_boundary" '"status":"ready"'
contains "$rev_boundary" '"observed":{"quantity":40,"unit":"metre","evidence_date":"2026-01-15"}'
contains "$rev_boundary" '"deviation":{"percentage_points":-20,"unit":"percentage_points"}'
contains "$rev_boundary" '"forecast":{"status":"insufficient_dates","reason":"insufficient_dates"}'

# demo-b has the same project/element/activity names and its own approved revision.
tenant_b="$(s b-inspector progress torre instalaciones R9 bandeja-nivel-03 instalacion-bandejas 2026-01-15)"
contains "$tenant_b" '"tenant":"demo-b"'
contains "$tenant_b" '"status":"insufficient_evidence","reason":"insufficient_evidence","progress":null'
rejects 5 stale_plan b-inspector observe torre instalaciones R4 bandeja-nivel-03 instalacion-bandejas 2026-01-31 20 metre proof-b-wrong-rev obs-b-wrong-rev
rejects 4 foreman_not_found a-inspector intake torre instalaciones R4 b-foreman cross-tenant 'Caso fuera del cliente'
contains "$(s b-inspector observe torre instalaciones R9 bandeja-nivel-03 instalacion-bandejas 2026-01-31 25 metre proof-b-01 obs-b-01)" '"state":"recorded"'
tenant_b_ready="$(s b-inspector progress torre instalaciones R9 bandeja-nivel-03 instalacion-bandejas 2026-01-31)"
contains "$tenant_b_ready" '"status":"ready"'
contains "$tenant_b_ready" '"baseline":{"quantity":50,"unit":"metre","checkpoint_due":"2026-01-31"}'
contains "$tenant_b_ready" '"deviation":{"percentage_points":-31.25,"unit":"percentage_points"}'
contains "$(s a-viewer progress torre instalaciones R4 bandeja-nivel-03 instalacion-bandejas 2026-01-15)" '"observed":{"quantity":40,"unit":"metre","evidence_date":"2026-01-15"}'

# Invalid scalar input fails before writing.
rejects 2 invalid_date a-inspector observe torre instalaciones R4 tabique-nivel-02 tabiqueria 2026-02-30 10 square_metre proof-bad-date bad-date
rejects 2 invalid_quantity a-inspector observe torre instalaciones R4 tabique-nivel-02 tabiqueria 2026-01-31 -1 square_metre proof-bad-qty bad-qty
rejects 2 invalid_unit a-inspector observe torre instalaciones R4 tabique-nivel-02 tabiqueria 2026-01-31 10 metres proof-bad-unit bad-unit
rejects 2 invalid_quality a-inspector observe torre instalaciones R4 tabique-nivel-02 tabiqueria 2026-01-31 10 square_metre proof-bad-quality bad-quality trusted

# An unverified record is stored but cannot become progress evidence.
contains "$(s a-inspector observe torre instalaciones R4 tabique-nivel-02 tabiqueria 2026-01-31 20 square_metre proof-unverified unverified-obs unverified)" '"state":"recorded"'
unverified="$(s a-viewer progress torre instalaciones R4 tabique-nivel-02 tabiqueria 2026-01-31)"
contains "$unverified" '"status":"insufficient_evidence","reason":"insufficient_evidence","progress":null'

# Concurrent exact retries still produce one observation and one durable receipt.
s a-inspector observe torre instalaciones R4 tabique-nivel-02 tabiqueria 2026-01-31 0 square_metre proof-parallel parallel-obs >"$tmp/one" &
p1=$!
s a-inspector observe torre instalaciones R4 tabique-nivel-02 tabiqueria 2026-01-31 0 square_metre proof-parallel parallel-obs >"$tmp/two" &
p2=$!
wait "$p1"
wait "$p2"
one="$(cat "$tmp/one")"
two="$(cat "$tmp/two")"
contains "$one" '"state":"recorded"'
contains "$two" '"state":"recorded"'
require_equal "$(observation_id "$one")" "$(observation_id "$two")"
new_count=0
if grep -q '"replayed":false' "$tmp/one"; then new_count=$((new_count+1)); fi
if grep -q '"replayed":false' "$tmp/two"; then new_count=$((new_count+1)); fi
require_equal "$new_count" "1"
parallel="$(s a-viewer progress torre instalaciones R4 tabique-nivel-02 tabiqueria 2026-01-31)"
contains "$parallel" '"status":"ready"'
contains "$parallel" '"observed":{"quantity":0,"unit":"square_metre","evidence_date":"2026-01-31"}'
contains "$parallel" '"deviation":{"percentage_points":-60,"unit":"percentage_points"}'

printf 'PASS: %s progress integration checks (tenant, revision, units, retry and forecast states)\n' "$checks"
