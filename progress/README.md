# Progress and forecast domain kernel

Self-contained C++23, standard library only. Run from the repository root:

```sh
cmake -S progress -B /tmp/sentry-progress-build
cmake --build /tmp/sentry-progress-build
ctest --test-dir /tmp/sentry-progress-build --output-on-failure
```

Or build the same test entry point with `c++ -std=c++23 progress/progress_test.cpp -o /tmp/sentry-progress-test` and execute it. Integration: include `progress/progress.hpp` and call `sentry::progress::assess(plan, observations, as_of)`. It is a domain module, not an API, a persistence migration, or a proof that a capture exists.

## Contract

- Bind tenant, site, BIM element and scheduled activity for both plan and observation. Plan checkpoint days are unique, cumulative and tied to one approved revision and unit. The final checkpoint equals the total on the scheduled finish. Missing/invalid input returns explicit status; no unit coercion, fabricated zero observations or future observations.
- An observation supplies a site-local capture day (convert timestamps upstream), approved revision, cumulative quantity, verified evidence quality and an opaque evidence reference. Unverified evidence is not counted. Conflicting quantities on one day, evidence references reused across days, and a newer or same-day verified capture against a different revision block the result. Historical mismatched data limits the rate window. Ratings must be assigned by an authorized upstream service, never trusted from the client.
- Deviation in percentage points is 100 × (latest observed quantity − last planned checkpoint as of the cutoff) ÷ total. Expose the returned capture date beside any result; stale evidence suppresses the comparison. A single fresh verified record can support a comparison, not a forecast.
- Forecasting needs three or more distinct verified capture days over at least seven days by default (56-day lookback, 14-day freshness). All within-window consecutive rates must be positive and no more than 2× apart. Use the elapsed-days average for a central estimate, and the slowest/fastest rates for a scenario interval, not statistical confidence. Withhold for inconsistent rates, elapsed or out-of-horizon estimates, and unfinished evidence. No false completion inference.
- Tests use synthetic fixtures, including input rejection, stale/revision guards, tenant scope, future dates, duplicated evidence and forecast bounds. No automatic CV measurement or delay notification is shipped here. Next: the authenticated adapter supplies approved inputs and authorized capture references; human or validated CV evidence stays traceable.
