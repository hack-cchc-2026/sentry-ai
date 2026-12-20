# Progress and forecast · local integrated workflow

This is the runnable, two-tenant integration of the approved-plan/SQLite slice with the independent `progress/` kernel. It persists a dated, verified observation for a BIM element and calendar activity, compares it to the approved revision's cumulative baseline, and returns an explicit forecast or an explicit blocker.

The CLI remains a **local operator/test adapter with fixture identities, not authentication**. A future authenticated gateway must resolve the actor's tenant and role on the server. `docs/ARCHITECTURE.md` records the boundary, invariants, risks and next cut.

## Build and run

Use a C++23 compiler, CMake 3.20+, SQLite 3.37+ development files and Bash for the tests. The kernel target has no SQLite dependency. On Windows, `BASH_PROGRAM`, SQLite include/library paths and the Visual Studio generator may be supplied explicitly:

```powershell
# Set SQLITE_ROOT to the local SQLite installation with include/ and lib/ folders.
cmake -S . -B build -G "Visual Studio 18 2026" -A x64 `
  -DSQLite3_INCLUDE_DIR="<sqlite-include-dir>" `
  -DSQLite3_LIBRARY="<sqlite-library>" `
  -DBASH_PROGRAM="C:/Program Files/Git/bin/bash.exe"
cmake --build build --config Debug --parallel
ctest --test-dir build -C Debug --output-on-failure
```

On Unix-like hosts the short form is:

```sh
cmake -S . -B build
cmake --build build
ctest --test-dir build --output-on-failure
```

CTest runs `progress_forecast` (the existing kernel checks), `workflow` (the existing approved-plan/acknowledgement checks) and `progress_workflow` (the new end-to-end checks). The Windows test registration gives the two Bash suites a temp directory inside the build tree so SQLite can open temporary fixtures.

## Commands

All dates are `YYYY-MM-DD` site-local days. The caller supplies the assessment cutoff; freshness never reads the wall clock. Units are exact labels: `each`, `metre`, `square_metre` or `cubic_metre`; there is no implicit unit conversion.

```sh
# Seed the synthetic tenants, approved revisions, issue fixtures, progress baselines and checkpoints.
build/Debug/sentry.exe --db build/demo.sqlite3 init-fixture

# Record three verified manual observations. The optional final quality is
# unverified | verified_manual | validated_capture; the default is verified_manual.
build/Debug/sentry.exe --db build/demo.sqlite3 a-inspector observe \
  torre instalaciones R4 bandeja-nivel-03 instalacion-bandejas \
  2026-01-01 0 metre proof-band-01 obs-band-01
build/Debug/sentry.exe --db build/demo.sqlite3 a-inspector observe \
  torre instalaciones R4 bandeja-nivel-03 instalacion-bandejas \
  2026-01-08 20 metre proof-band-02 obs-band-02
build/Debug/sentry.exe --db build/demo.sqlite3 a-inspector observe \
  torre instalaciones R4 bandeja-nivel-03 instalacion-bandejas \
  2026-01-15 40 metre proof-band-03 obs-band-03

# Assess against revision R4 at the explicit cutoff.
build/Debug/sentry.exe --db build/demo.sqlite3 a-viewer progress \
  torre instalaciones R4 bandeja-nivel-03 instalacion-bandejas 2026-01-15
```

`observe` exits 0 with `{"observation":ID,"state":"recorded","replayed":false}` on first intake. An exact retry (same actor, key and canonical request) returns the same ID with `"replayed":true`. Reusing that key for a different payload exits 5 with `{"error":"retry_key_conflict"}`. The key is case-sensitive and scoped to the tenant and actor. The revision must match the currently approved revision; otherwise the error is `stale_plan` (exit 5). The element/activity/revision must have a progress baseline or the error is `progress_baseline_not_found` (exit 4).

`progress` exits 0 for both computed results and assessment blockers. Its shape is:

```json
{
  "tenant": "demo-a",
  "project": "torre",
  "plan": "instalaciones",
  "element": "bandeja-nivel-03",
  "activity": "instalacion-bandejas",
  "revision": "R4",
  "as_of": "2026-01-15",
  "status": "ready",
  "reason": null,
  "progress": {
    "revision": "R4",
    "evidence_date": "2026-01-15",
    "baseline": {"quantity": 60, "unit": "metre", "checkpoint_due": "2026-01-15"},
    "observed": {"quantity": 40, "unit": "metre", "evidence_date": "2026-01-15"},
    "total": {"quantity": 100, "unit": "metre"},
    "deviation": {"percentage_points": -20, "unit": "percentage_points"}
  },
  "forecast": {
    "status": "ready",
    "reason": null,
    "estimated_finish": "2026-02-05",
    "earliest_finish": "2026-02-05",
    "latest_finish": "2026-02-05",
    "units_per_day": 2.857142857142857,
    "days_vs_schedule": 7,
    "qualifying_dates": 3
  }
}
```

(Whitespace is shown for readability; the CLI emits one compact JSON line.)

## Status and reason contract

`status` is the progress state. When it is not `ready`, `progress` is `null` and top-level `reason` repeats the status. `insufficient_evidence` and a verified zero are deliberately different:

```json
{"status":"insufficient_evidence","reason":"insufficient_evidence","progress":null,"forecast":{"status":"not_evaluated","reason":"insufficient_evidence"}}
```

With a verified capture of quantity 0 on 2026-01-01 and cutoff 2026-01-15, the same scope returns `status: "ready"`, `observed.quantity: 0`, `baseline.quantity: 60`, `deviation.percentage_points: -60` and `forecast.status: "insufficient_dates"`.

| Progress status | Meaning |
| --- | --- |
| `ready` | A fresh, qualifying verified capture exists and a cumulative checkpoint is available. `progress` is present. |
| `insufficient_evidence` | No qualifying verified capture exists at or before `as_of`. Unverified observations do not count. |
| `stale_evidence` | The latest qualifying capture is older than the 14-day default freshness window at `as_of`. |
| `invalid_observation` | The kernel found a malformed quantity or an incompatible unit/quantity for this baseline, such as a `metre` capture on a `cubic_metre` activity. It never coerces. |
| `revision_mismatch` | Newer or same-day verified evidence belongs to a different approved revision. |
| `conflicting_evidence` | Two qualifying quantities on one day disagree, or one evidence reference is reused on different days. |
| `no_checkpoint` | The cutoff is before the first cumulative checkpoint. |
| `invalid_plan` | Baseline checkpoints are missing, non-monotonic, mix revisions/scopes/units, or do not reconcile the total to the scheduled finish. |
| `invalid_policy` | The default internal forecast policy is outside its accepted bounds. |

When progress is ready, forecast status is separate: `ready` (adds finish scenario fields), `complete` (observed total; no projection), `insufficient_dates` (fewer than three distinct verified capture days or less than seven days' span), `inconsistent_rate` (non-positive or more than 2× rate spread), `exceeds_horizon`, `projection_elapsed`, or `not_evaluated`. For a forecast that is not settled, `forecast.reason` is the progress blocker when progress is unavailable, otherwise the forecast status. It is `null` for `ready` and `complete`. Finish bounds come from the slowest/fastest rates and are scenarios, not statistical confidence intervals.

## Synthetic fixture

`init-fixture` seeds two tenants. `demo-a` approves `torre/instalaciones` as R4; `demo-b` approves the same project/plan names as R9, with different totals and checkpoints. `demo-a` has baseline scopes for `bandeja-nivel-03/instalacion-bandejas` (`metre`), `losa-nivel-03/hormigon-losa` (`cubic_metre`) and `tabique-nivel-02/tabiqueria` (`square_metre`), plus a `muro-nivel-04/hormigon-muro` scope carrying one historical R3 capture. The fresh fixture has no observations for `bandeja-nivel-03`; tests add captures explicitly. All names, dates and quantities are fictional.

The new test covers:

- no evidence versus verified zero; one/two dates with progress but no forecast; three qualifying dates yielding finish, range, delay and coverage;
- exact replay (including two concurrent processes), conflicting retry, stale revision for observation and assessment, and an older-revision historical capture blocking/unblocking exactly as the kernel requires;
- insufficient/stale evidence, incompatible physical units, unverified evidence, malformed dates/quantities/units/quality;
- two tenants with identical project/element names, a foreman outside the tenant, and viewer/unknown-actor role checks.

## Reproducible verification

Run on 2026-12-19 (America/Santiago) with Windows 11 Home 10.0.26300, Visual Studio Build Tools 2026 18.11.1 (MSVC 19.51.36260.0), CMake 4.3.1-msvc1, SQLite 3.53.2 and Git Bash:

```powershell
# Set SQLITE_ROOT to the local SQLite installation with include/ and lib/ folders.
cmake -S . -B build -G "Visual Studio 18 2026" -A x64 `
  -DSQLite3_INCLUDE_DIR="$env:SQLITE_ROOT/include" `
  -DSQLite3_LIBRARY="$env:SQLITE_ROOT/lib/sqlite3.lib"
cmake --build build --config Debug --parallel 4
ctest --test-dir build -C Debug --output-on-failure
```

Actual result:

```
1/3 Test #1: progress_forecast ................   Passed    0.01 sec
2/3 Test #2: workflow .........................   Passed    1.74 sec
3/3 Test #3: progress_workflow ................   Passed    2.14 sec
100% tests passed, 0 tests failed out of 3
Total Test time (real) =   3.91 sec
```

The issue-only `workflow.sh` received a small Windows compatibility adjustment: Windows command-line arguments arrive as UTF-16, so an intentionally overlong UTF-8 byte pair in a Git Bash argument can be normalised to valid UTF-8 before the process starts. On MinGW/MSYS/Cygwin the test therefore uses a real C1 control code point for its invalid-summary case; POSIX keeps the original overlong-byte check. The valid accent-bearing Spanish summary still exercises UTF-8 on every platform.

The documented commands and this result describe the first local slice only. No HTTP endpoint, real client data, image capture, BIM/calendar import, message delivery or deployment was exercised.
