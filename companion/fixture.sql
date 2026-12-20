BEGIN TRANSACTION;
CREATE TABLE actors (
 tenant TEXT NOT NULL REFERENCES tenants(id), actor TEXT NOT NULL, role TEXT NOT NULL
 CHECK(role IN ('viewer','inspector','foreman')), PRIMARY KEY(tenant,actor), UNIQUE(actor)
) STRICT;
INSERT INTO "actors" VALUES('demo-a','a-inspector','inspector');
INSERT INTO "actors" VALUES('demo-a','a-foreman','foreman');
INSERT INTO "actors" VALUES('demo-a','a-other-foreman','foreman');
INSERT INTO "actors" VALUES('demo-a','a-viewer','viewer');
INSERT INTO "actors" VALUES('demo-b','b-inspector','inspector');
INSERT INTO "actors" VALUES('demo-b','b-foreman','foreman');
CREATE TABLE audit (
 seq INTEGER PRIMARY KEY, tenant TEXT NOT NULL, issue INTEGER NOT NULL, actor TEXT NOT NULL,
 event TEXT NOT NULL CHECK(event IN ('assigned','acknowledged')),
 occurred TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, UNIQUE(tenant,issue,event),
 FOREIGN KEY(tenant,issue) REFERENCES issues(tenant,id), FOREIGN KEY(tenant,actor) REFERENCES actors(tenant,actor)
) STRICT;
CREATE TABLE issues (
 id INTEGER PRIMARY KEY, tenant TEXT NOT NULL, project TEXT NOT NULL, plan TEXT NOT NULL,
 revision TEXT NOT NULL, reporter TEXT NOT NULL, foreman TEXT NOT NULL, summary TEXT NOT NULL,
 state TEXT NOT NULL CHECK(state IN ('assigned','acknowledged')),
 created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 acknowledged TEXT,
 UNIQUE(tenant,id),
 FOREIGN KEY(tenant,project,plan,revision) REFERENCES revisions(tenant,project,plan,revision),
 FOREIGN KEY(tenant,reporter) REFERENCES actors(tenant,actor),
 FOREIGN KEY(tenant,foreman) REFERENCES actors(tenant,actor),
 CHECK((state='assigned' AND acknowledged IS NULL) OR (state='acknowledged' AND acknowledged IS NOT NULL))
) STRICT;
CREATE TABLE observation_retries (
 tenant TEXT NOT NULL, actor TEXT NOT NULL, retry_key TEXT NOT NULL,
 request TEXT NOT NULL, observation INTEGER NOT NULL,
 PRIMARY KEY(tenant,actor,retry_key),
 FOREIGN KEY(tenant,actor) REFERENCES actors(tenant,actor),
 FOREIGN KEY(tenant,observation) REFERENCES observations(tenant,id)
) STRICT;
CREATE TABLE observations (
 id INTEGER PRIMARY KEY, tenant TEXT NOT NULL,
 project TEXT NOT NULL, plan TEXT NOT NULL, revision TEXT NOT NULL,
 element TEXT NOT NULL, activity TEXT NOT NULL, captured TEXT NOT NULL,
 quantity REAL NOT NULL CHECK(quantity>=0 AND quantity<=1000000000000),
 unit TEXT NOT NULL CHECK(unit IN ('each','metre','square_metre','cubic_metre')),
 evidence_quality TEXT NOT NULL CHECK(evidence_quality IN ('unverified','verified_manual','validated_capture')),
 evidence_ref TEXT NOT NULL CHECK(length(evidence_ref)>0),
 recorded_by TEXT NOT NULL, recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 UNIQUE(tenant,id),
 FOREIGN KEY(tenant,project,plan,revision,element,activity)
  REFERENCES progress_baselines(tenant,project,plan,revision,element,activity),
 FOREIGN KEY(tenant,recorded_by) REFERENCES actors(tenant,actor)
) STRICT;
INSERT INTO "observations" VALUES(1,'demo-a','torre','instalaciones','R3','muro-nivel-04','hormigon-muro','2026-01-08',20.0,'metre','verified_manual','legacy-proof-01','a-inspector','2026-12-19 19:07:29');
CREATE TABLE progress_baselines (
 tenant TEXT NOT NULL REFERENCES tenants(id), project TEXT NOT NULL, plan TEXT NOT NULL,
 revision TEXT NOT NULL, element TEXT NOT NULL, activity TEXT NOT NULL,
 unit TEXT NOT NULL CHECK(unit IN ('each','metre','square_metre','cubic_metre')),
 total REAL NOT NULL CHECK(total>0 AND total<=1000000000000),
 scheduled_finish TEXT NOT NULL,
 PRIMARY KEY(tenant,project,plan,revision,element,activity),
 FOREIGN KEY(tenant,project,plan,revision) REFERENCES revisions(tenant,project,plan,revision)
) STRICT;
INSERT INTO "progress_baselines" VALUES('demo-a','torre','instalaciones','R4','bandeja-nivel-03','instalacion-bandejas','metre',100.0,'2026-01-29');
INSERT INTO "progress_baselines" VALUES('demo-a','torre','instalaciones','R4','losa-nivel-03','hormigon-losa','cubic_metre',120.0,'2026-02-10');
INSERT INTO "progress_baselines" VALUES('demo-a','torre','instalaciones','R4','tabique-nivel-02','tabiqueria','square_metre',200.0,'2026-02-20');
INSERT INTO "progress_baselines" VALUES('demo-a','torre','instalaciones','R4','muro-nivel-04','hormigon-muro','metre',100.0,'2026-01-29');
INSERT INTO "progress_baselines" VALUES('demo-a','torre','instalaciones','R3','muro-nivel-04','hormigon-muro','metre',100.0,'2026-01-29');
INSERT INTO "progress_baselines" VALUES('demo-b','torre','instalaciones','R9','bandeja-nivel-03','instalacion-bandejas','metre',80.0,'2026-02-28');
CREATE TABLE progress_checkpoints (
 tenant TEXT NOT NULL, project TEXT NOT NULL, plan TEXT NOT NULL, revision TEXT NOT NULL,
 element TEXT NOT NULL, activity TEXT NOT NULL, due TEXT NOT NULL,
 cumulative REAL NOT NULL CHECK(cumulative>=0 AND cumulative<=1000000000000),
 PRIMARY KEY(tenant,project,plan,revision,element,activity,due),
 FOREIGN KEY(tenant,project,plan,revision,element,activity)
  REFERENCES progress_baselines(tenant,project,plan,revision,element,activity)
) STRICT;
INSERT INTO "progress_checkpoints" VALUES('demo-a','torre','instalaciones','R4','bandeja-nivel-03','instalacion-bandejas','2026-01-08',30.0);
INSERT INTO "progress_checkpoints" VALUES('demo-a','torre','instalaciones','R4','bandeja-nivel-03','instalacion-bandejas','2026-01-15',60.0);
INSERT INTO "progress_checkpoints" VALUES('demo-a','torre','instalaciones','R4','bandeja-nivel-03','instalacion-bandejas','2026-01-29',100.0);
INSERT INTO "progress_checkpoints" VALUES('demo-a','torre','instalaciones','R4','losa-nivel-03','hormigon-losa','2026-01-15',30.0);
INSERT INTO "progress_checkpoints" VALUES('demo-a','torre','instalaciones','R4','losa-nivel-03','hormigon-losa','2026-01-31',80.0);
INSERT INTO "progress_checkpoints" VALUES('demo-a','torre','instalaciones','R4','losa-nivel-03','hormigon-losa','2026-02-10',120.0);
INSERT INTO "progress_checkpoints" VALUES('demo-a','torre','instalaciones','R4','tabique-nivel-02','tabiqueria','2026-01-10',40.0);
INSERT INTO "progress_checkpoints" VALUES('demo-a','torre','instalaciones','R4','tabique-nivel-02','tabiqueria','2026-01-31',120.0);
INSERT INTO "progress_checkpoints" VALUES('demo-a','torre','instalaciones','R4','tabique-nivel-02','tabiqueria','2026-02-20',200.0);
INSERT INTO "progress_checkpoints" VALUES('demo-a','torre','instalaciones','R4','muro-nivel-04','hormigon-muro','2026-01-08',30.0);
INSERT INTO "progress_checkpoints" VALUES('demo-a','torre','instalaciones','R4','muro-nivel-04','hormigon-muro','2026-01-15',60.0);
INSERT INTO "progress_checkpoints" VALUES('demo-a','torre','instalaciones','R4','muro-nivel-04','hormigon-muro','2026-01-29',100.0);
INSERT INTO "progress_checkpoints" VALUES('demo-a','torre','instalaciones','R3','muro-nivel-04','hormigon-muro','2026-01-08',30.0);
INSERT INTO "progress_checkpoints" VALUES('demo-a','torre','instalaciones','R3','muro-nivel-04','hormigon-muro','2026-01-15',60.0);
INSERT INTO "progress_checkpoints" VALUES('demo-a','torre','instalaciones','R3','muro-nivel-04','hormigon-muro','2026-01-29',100.0);
INSERT INTO "progress_checkpoints" VALUES('demo-b','torre','instalaciones','R9','bandeja-nivel-03','instalacion-bandejas','2026-01-15',20.0);
INSERT INTO "progress_checkpoints" VALUES('demo-b','torre','instalaciones','R9','bandeja-nivel-03','instalacion-bandejas','2026-01-31',50.0);
INSERT INTO "progress_checkpoints" VALUES('demo-b','torre','instalaciones','R9','bandeja-nivel-03','instalacion-bandejas','2026-02-28',80.0);
CREATE TABLE retries (
 tenant TEXT NOT NULL, actor TEXT NOT NULL, retry_key TEXT NOT NULL,
 request TEXT NOT NULL, issue INTEGER NOT NULL, PRIMARY KEY(tenant,actor,retry_key),
 FOREIGN KEY(tenant,actor) REFERENCES actors(tenant,actor), FOREIGN KEY(tenant,issue) REFERENCES issues(tenant,id)
) STRICT;
CREATE TABLE revisions (
 tenant TEXT NOT NULL REFERENCES tenants(id), project TEXT NOT NULL, plan TEXT NOT NULL,
 revision TEXT NOT NULL, approved INTEGER NOT NULL CHECK(approved IN (0,1)),
 PRIMARY KEY(tenant,project,plan,revision)
) STRICT;
INSERT INTO "revisions" VALUES('demo-a','torre','instalaciones','R3',0);
INSERT INTO "revisions" VALUES('demo-a','torre','instalaciones','R4',1);
INSERT INTO "revisions" VALUES('demo-b','torre','instalaciones','R9',1);
INSERT INTO "revisions" VALUES('demo-a','torre','cubierta','R1',0);
CREATE TABLE tenants (
 id TEXT PRIMARY KEY
) STRICT;
INSERT INTO "tenants" VALUES('demo-a');
INSERT INTO "tenants" VALUES('demo-b');
CREATE UNIQUE INDEX one_approved ON revisions(tenant,project,plan) WHERE approved=1;
CREATE INDEX observations_scope
 ON observations(tenant,project,plan,element,activity,captured);
COMMIT;
