# Approved-plan workflow · C++23 prototype

A private, runnable first slice. Uses the system SQLite library (3.37+), CMake 3.20+, a C++23 compiler and Bash for the CLI integration test. There is no HTTP server or production deployment.

The integrated progress/forecast flow, its JSON status contract and the current verification results are in [PROGRESS-WORKFLOW.md](PROGRESS-WORKFLOW.md). The design boundary and remaining risks are in [ARCHITECTURE.md](ARCHITECTURE.md).

```sh
cmake -S . -B build
cmake --build build
ctest --test-dir build --output-on-failure
build/sentry --db ./fixture.sqlite3 init-fixture
build/sentry --db ./fixture.sqlite3 a-viewer plan torre instalaciones
build/sentry --db ./fixture.sqlite3 a-inspector intake torre instalaciones R4 a-foreman report-1 'Verificar bandejas antes del cierre'
build/sentry --db ./fixture.sqlite3 a-foreman ack 1 ack-1
build/sentry --db ./fixture.sqlite3 a-inspector issue 1
```

**Behavior.** A tenant's approved revision is authoritative. Only inspectors can report; the approved revision must match and the assigned foreman must be in the same tenant. Only that foreman can acknowledge. The case is visible to the reporter and assigned foreman. Assignment, acknowledgement, audit events and retry records commit atomically. Repeating the same request for the same actor and retry key returns the original result; changed payload or operation yields a conflict. Keys are case-sensitive. An acknowledgement with a new key after acknowledgement is a conflict. Output is JSON; error exits are 2 (validation), 3 (forbidden/unknown actor), 4 (not found in scope), 5 (conflict), and 70 (local operational failure).

**Trust boundary.** This adapter runs as a trusted local operator with private filesystem access; an actor argument selects a seeded fixture identity and is _not_ authentication. It does not accept submitted tenant or role claims; those come from the actor record. Do not put this command behind a web endpoint that accepts caller-supplied actor IDs, and do not import real records into the fixture. Production next requires an authenticated transport with verified IdP/admission mapping, per-request authorization, migrations and backups with operational review, automated build/deploy, secrets, observability, and durable database topology. This first slice does not upload evidence or send notifications.
