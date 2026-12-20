# SENTRY-AI core architecture — first executable slice

This is the private backend blueprint for the first reviewable slice. It is not a deployed service. The product rule is simple: an approved baseline plus dated, verified evidence should either produce a traceable progress state or say exactly why it cannot. A missing forecast must never become invented progress.

## Context and boundary

```text
trusted local operator                     future: authenticated private gateway
        |                                               |
        v                                               v
  CLI adapter  (src/main.cpp)  ------------------------------------+
        |                                                         |
        |-- approved-plan / issue / foreman acknowledgement ----->|
        |-- observe / progress (new) --------------------------->|
        |                                                         v
        |                                           SQLite (one local file, no replication,
        |                                           full synchronous commits in this slice)
        |                                                         |
        +--> pure progress/forecast kernel (progress/progress.hpp)
             no SQLite, no I/O, no clock, no authentication
```

The CLI is a **local operator and test adapter**. The actor name selects a seeded fixture identity; it is not authentication. Tenant and role come from `actors`, never from a payload flag. A future gateway must authenticate the caller and pass its resolved tenant and role to this core rather than giving the browser a way to submit either as an authority.

The forecast kernel owns arithmetic and domain checks. It is standard library only and returns values or explicit statuses. The CLI adapter owns JSON, CLI validation, SQLite I/O, idempotency and transaction boundaries. This separation is deliberate: calculator decisions can be unit-tested without a database, and persistence cannot quietly change them.

## Connected flows

### Existing approved-plan flow

`plan` resolves one currently approved revision in the actor's tenant. `intake` records an issue only for an inspector, only against that revision, and only to a foreman in the same tenant. `ack` lets only the assigned foreman acknowledge it. Audit rows and retry rows commit in the same transaction as the state change. A QR or caller-supplied tenant/role is not authority in this slice.

### New progress flow

1. `observe` resolves an actor and requires the `inspector` role. It validates identifiers, an ISO site-local capture day, a bounded non-negative quantity, a supported unit and an evidence quality. The default quality is `verified_manual`.
2. Inside `BEGIN IMMEDIATE`, it looks up an actor-scoped retry key. An exact replay returns the original observation ID with `replayed: true`. Reusing the key for a changed payload is `retry_key_conflict` (exit 5).
3. It requires the stated revision to equal the currently approved revision for that tenant/project/plan and requires an existing progress baseline for that tenant/project/plan/revision/BIM element/calendar activity. It appends the observation with `recorded_by`, an opaque evidence reference and a server timestamp. Observation creation and its retry receipt commit atomically.
4. `progress` resolves the same scope and the current approved revision. It loads the baseline checkpoints and **all** observations for that tenant/project/plan/element/activity, including older revisions, then calls `sentry::progress::assess(plan, history, as_of)`.
5. The kernel returns an explicit progress status and a forecast status. A progress value is emitted only when its status is `ready`; otherwise `progress` is `null` and `reason` names the blocker. Forecast fields are emitted only for `forecast.status == "ready"`.

The domain boundary intentionally allows a stored observation whose unit does not match its baseline. `assess` then withholds progress as `invalid_observation` instead of coercing units or ignoring the bad record. Shape validation happens before insert; cross-record compatibility is a kernel decision and stays visible as a status.

`as_of` is an explicit cutoff supplied by the caller. No code calls the wall clock for freshness, deviations or forecast dates. Capture days are site-local dates; converting timestamps to those days belongs upstream.

## Data model

All new rows are tenant-keyed and use SQLite `STRICT` tables plus foreign keys.

| Table | Meaning and key |
| --- | --- |
| `progress_baselines` | One synthetic approved baseline per tenant/project/plan/revision/BIM element/calendar activity. Holds unit, total and scheduled finish. Revision is tied to `revisions`. |
| `progress_checkpoints` | Cumulative plan quantities due on dates, uniquely keyed within the same scope and revision. |
| `observations` | Append-only dated quantities with revision, element, activity, unit, evidence quality, opaque evidence reference and recorder. `id` is the receipt referenced on retries. |
| `observation_retries` | Actor-scoped idempotency receipt: `(tenant, actor, retry_key)` maps a canonical request digest to the observation ID. |

Existing tables (`tenants`, `actors`, `revisions`, `issues`, `audit`, `retries`) are unchanged. The issue retry namespace and observation retry namespace are separate. `init-fixture` is the only provisioning path in this slice and creates a new file only.

Useful invariants:

- Every query filters by the actor's tenant. Two tenants may use the same project, plan, element, revision labels and retry keys without seeing each other's rows.
- A baseline, observation and checkpoint cannot point at a revision that is not in `revisions`; SQLite foreign keys enforce this on every connection.
- A baseline's unit and total are fixed for the revision. The kernel checks quantities are finite, within bounds, non-regressing where required, and that the final checkpoint equals the total on the scheduled finish.
- A current-revision observation never silently inherits an older revision's capture: the kernel blocks newer or same-day verified evidence from another revision and limits the rate window after a recorded revision change.
- `unverified` observations may be retained, but do not qualify for progress. An evidence reference reused on a different day is conflicting evidence.
- SQLite runs with `foreign_keys=ON`, `trusted_schema=OFF`, `synchronous=FULL` and a busy timeout. Issue intake/acknowledgement and observation append/replay use immediate transactions. Existing concurrent-retry tests cover both namespaces.

## Output semantics

Top-level `status` is the progress status. `reason` duplicates it only when progress is withheld; it is `null` when progress is ready. `progress: null` means “not computed”, never zero. A verified observation with quantity `0` instead returns `status: "ready"`, `observed.quantity: 0`, a negative deviation and `progress` present.

Progress values include `revision`, `evidence_date`, `baseline {quantity, unit, checkpoint_due}`, `observed {quantity, unit, evidence_date}`, `total {quantity, unit}` and `deviation {percentage_points, unit: "percentage_points"}`. Deviation is observed minus the last planned cumulative checkpoint at `as_of`, divided by the scope total and multiplied by 100. A positive value is ahead; a negative value is behind.

Progress blockers are `invalid_plan`, `invalid_policy`, `invalid_observation`, `revision_mismatch`, `insufficient_evidence`, `stale_evidence`, `conflicting_evidence` and `no_checkpoint`. `insufficient_evidence` means no qualifying verified capture exists at or before the cutoff; `stale_evidence` means a qualifying capture exists but its age exceeds the default 14-day freshness; `no_checkpoint` means the cutoff is before the first planned checkpoint.

Forecast status is independent once progress is ready: `not_evaluated`, `insufficient_dates`, `inconsistent_rate`, `exceeds_horizon`, `projection_elapsed`, `complete` or `ready`. The forecast needs at least three distinct verified capture days across at least seven days by default. Finish ranges come from the slowest and fastest qualifying rates; they are scenarios, not statistical confidence intervals. A single fresh record can establish progress but not a forecast. `complete` is a fact, not a projection.

## Security and failure posture

- Evidence quality is an assertion by this trusted local operator in the first slice. A gateway must not trust a browser-supplied quality rating; an authorized upstream service must assign it. Evidence references are opaque identifiers, not file paths or credentials, and no evidence payload is uploaded here.
- `404`-style CLI results (`exit 4`, e.g. `foreman_not_found`, `issue_not_found`, `progress_baseline_not_found`) avoid disclosing another tenant's resource. `exit 3` is role/unknown-actor rejection, `exit 5` is stale data or retry conflict, `exit 2` is invalid input. Assessment blockers are successful read results (exit 0) carrying a status and reason.
- The forecast is advisory. It does not approve work, certify safety, order material, submit a payment or notify a person. Human inspection and approval remain outside this slice.

## Deliberately not shipped

- No HTTP server, OIDC/identity provider, browser session, public deployment, OpenAPI document or Vercel connection. The HTTP contract in `docs/HTTP-CONTRACT.md` remains the next adapter boundary; do not wire the public demo to the CLI actor argument.
- No migration runner for databases created by the earlier issue-only revision. `init-fixture` creates the integrated schema; a production migration and backup plan are required before real data.
- No baseline-import CLI or IFC/BIM/calendar parser. Fixture baselines are synthetic; real baselines need provenance, an approved revision, unit checking and human confirmation.
- No image capture, automatic computer vision, evidence blob store, alerting, offline sync, procurement, payments or portfolio views. Those remain product opportunities, not claims about current behavior.
- No multi-node database, rate limiting, secrets management, observability or automatic deployment. The single SQLite file and local operator adapter are sufficient only for this reviewable prototype.

## Next cut, in order

1. Add a private authenticated gateway exposing the approved-plan read, observation intake and progress assessment with real session-derived identity, per-resource authorization, bounded bodies, idempotency headers, OpenAPI and two-tenant transport tests.
2. Add schema versioning/migrations and a restore test; keep audit, retry and observation receipts atomic.
3. Import one bounded IFC/BIM example and one calendar activity through a validated, human-confirmed path; keep the same baseline/checkpoint contract and provenance.
4. Put evidence behind an authorized private store, keep only opaque references in this core, and calibrate any automatic measurement separately before it can set verified quantities.
5. Only then connect the field UI (QR → zone/revision → evidence state → human acknowledgement) and measure whether a crew can spot and act on a costly discrepancy sooner. Do not claim time or rework savings from the synthetic fixture.
