#include <sqlite3.h>
#include <algorithm>
#include <charconv>
#include <chrono>
#include <cmath>
#include <filesystem>
#include <iostream>
#include <initializer_list>
#include <memory>
#include <optional>
#include <stdexcept>
#include <string>
#include <string_view>
#include <system_error>
#include <utility>
#include <vector>
#ifndef _WIN32
#include <sys/stat.h>
#else
#define NOMINMAX
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#endif
#include "progress.hpp"
using std::string;
using std::string_view;
namespace sp = sentry::progress;
struct Fault final : std::runtime_error {
    int status;
    Fault(int s, const char* m) : runtime_error(m), status(s) {}
};
using DbPtr = std::unique_ptr<sqlite3, decltype(&sqlite3_close)>;
using StmtPtr = std::unique_ptr<sqlite3_stmt, decltype(&sqlite3_finalize)>;

struct Database {
    DbPtr db{nullptr, sqlite3_close};
    explicit Database(const string& path, bool initialize) {
        sqlite3* handle{};
        const int flags=SQLITE_OPEN_READWRITE|(initialize?SQLITE_OPEN_CREATE:0);
        const int rc=sqlite3_open_v2(path.c_str(),&handle,flags,nullptr);
        db.reset(handle);
        if(rc!=SQLITE_OK) throw Fault(70,"database_open_failed");
        if(sqlite3_busy_timeout(db.get(),4000)!=SQLITE_OK) throw Fault(70,"database_setup_failed");
        exec("PRAGMA foreign_keys=ON; PRAGMA trusted_schema=OFF; PRAGMA synchronous=FULL;");
    }
    void exec(const char* sql) const {
        if(sqlite3_exec(db.get(),sql,nullptr,nullptr,nullptr)!=SQLITE_OK)
            throw Fault(70,"database_operation_failed");
    }
};
struct Statement {
    StmtPtr s{nullptr,sqlite3_finalize};
    Statement(const Database& d,const char* sql) {
        sqlite3_stmt* raw{};
        const auto rc=sqlite3_prepare_v2(d.db.get(),sql,-1,&raw,nullptr);
        s.reset(raw);
        if(rc!=SQLITE_OK) throw Fault(70,"database_statement_failed");
    }
    void text(int i,string_view value) {
        if(sqlite3_bind_text(s.get(),i,value.data(),static_cast<int>(value.size()),SQLITE_TRANSIENT)!=SQLITE_OK)
            throw Fault(70,"database_bind_failed");
    }
    void num(int i,sqlite3_int64 value) {
        if(sqlite3_bind_int64(s.get(),i,value)!=SQLITE_OK) throw Fault(70,"database_bind_failed");
    }
    void real(int i,double value) {
        if(sqlite3_bind_double(s.get(),i,value)!=SQLITE_OK) throw Fault(70,"database_bind_failed");
    }
    bool step() {
        const auto rc=sqlite3_step(s.get());
        if(rc==SQLITE_ROW) return true;
        if(rc==SQLITE_DONE) return false;
        throw Fault(70,"database_step_failed");
    }
    string get(int col) const {
        const auto* p=sqlite3_column_text(s.get(),col);
        if(!p) return {};
        return string(reinterpret_cast<const char*>(p),static_cast<size_t>(sqlite3_column_bytes(s.get(),col)));
    }
    sqlite3_int64 number(int col) const {return sqlite3_column_int64(s.get(),col);}
    double real(int col) const {return sqlite3_column_double(s.get(),col);}
};
struct Transaction {
    const Database& d; bool open=true;
    explicit Transaction(const Database& source):d(source){d.exec("BEGIN IMMEDIATE");}
    Transaction(const Transaction&)=delete;
    Transaction& operator=(const Transaction&)=delete;
    void commit(){d.exec("COMMIT");open=false;}
    ~Transaction(){if(open)sqlite3_exec(d.db.get(),"ROLLBACK",nullptr,nullptr,nullptr);}
};
constexpr auto schema=R"sql(
CREATE TABLE IF NOT EXISTS tenants (
 id TEXT PRIMARY KEY
) STRICT;
CREATE TABLE IF NOT EXISTS actors (
 tenant TEXT NOT NULL REFERENCES tenants(id), actor TEXT NOT NULL, role TEXT NOT NULL
 CHECK(role IN ('viewer','inspector','foreman')), PRIMARY KEY(tenant,actor), UNIQUE(actor)
) STRICT;
CREATE TABLE IF NOT EXISTS revisions (
 tenant TEXT NOT NULL REFERENCES tenants(id), project TEXT NOT NULL, plan TEXT NOT NULL,
 revision TEXT NOT NULL, approved INTEGER NOT NULL CHECK(approved IN (0,1)),
 PRIMARY KEY(tenant,project,plan,revision)
) STRICT;
CREATE UNIQUE INDEX IF NOT EXISTS one_approved ON revisions(tenant,project,plan) WHERE approved=1;
CREATE TABLE IF NOT EXISTS issues (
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
CREATE TABLE IF NOT EXISTS audit (
 seq INTEGER PRIMARY KEY, tenant TEXT NOT NULL, issue INTEGER NOT NULL, actor TEXT NOT NULL,
 event TEXT NOT NULL CHECK(event IN ('assigned','acknowledged')),
 occurred TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, UNIQUE(tenant,issue,event),
 FOREIGN KEY(tenant,issue) REFERENCES issues(tenant,id), FOREIGN KEY(tenant,actor) REFERENCES actors(tenant,actor)
) STRICT;
CREATE TABLE IF NOT EXISTS retries (
 tenant TEXT NOT NULL, actor TEXT NOT NULL, retry_key TEXT NOT NULL,
 request TEXT NOT NULL, issue INTEGER NOT NULL, PRIMARY KEY(tenant,actor,retry_key),
 FOREIGN KEY(tenant,actor) REFERENCES actors(tenant,actor), FOREIGN KEY(tenant,issue) REFERENCES issues(tenant,id)
) STRICT;
CREATE TABLE IF NOT EXISTS progress_baselines (
 tenant TEXT NOT NULL REFERENCES tenants(id), project TEXT NOT NULL, plan TEXT NOT NULL,
 revision TEXT NOT NULL, element TEXT NOT NULL, activity TEXT NOT NULL,
 unit TEXT NOT NULL CHECK(unit IN ('each','metre','square_metre','cubic_metre')),
 total REAL NOT NULL CHECK(total>0 AND total<=1000000000000),
 scheduled_finish TEXT NOT NULL,
 PRIMARY KEY(tenant,project,plan,revision,element,activity),
 FOREIGN KEY(tenant,project,plan,revision) REFERENCES revisions(tenant,project,plan,revision)
) STRICT;
CREATE TABLE IF NOT EXISTS progress_checkpoints (
 tenant TEXT NOT NULL, project TEXT NOT NULL, plan TEXT NOT NULL, revision TEXT NOT NULL,
 element TEXT NOT NULL, activity TEXT NOT NULL, due TEXT NOT NULL,
 cumulative REAL NOT NULL CHECK(cumulative>=0 AND cumulative<=1000000000000),
 PRIMARY KEY(tenant,project,plan,revision,element,activity,due),
 FOREIGN KEY(tenant,project,plan,revision,element,activity)
  REFERENCES progress_baselines(tenant,project,plan,revision,element,activity)
) STRICT;
CREATE TABLE IF NOT EXISTS observations (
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
CREATE INDEX IF NOT EXISTS observations_scope
 ON observations(tenant,project,plan,element,activity,captured);
CREATE TABLE IF NOT EXISTS observation_retries (
 tenant TEXT NOT NULL, actor TEXT NOT NULL, retry_key TEXT NOT NULL,
 request TEXT NOT NULL, observation INTEGER NOT NULL,
 PRIMARY KEY(tenant,actor,retry_key),
 FOREIGN KEY(tenant,actor) REFERENCES actors(tenant,actor),
 FOREIGN KEY(tenant,observation) REFERENCES observations(tenant,id)
) STRICT;
)sql";
constexpr auto fixtures=R"sql(
INSERT OR IGNORE INTO tenants VALUES ('demo-a'),('demo-b');
INSERT OR IGNORE INTO actors VALUES ('demo-a','a-inspector','inspector'),('demo-a','a-foreman','foreman'),
 ('demo-a','a-other-foreman','foreman'),('demo-a','a-viewer','viewer'),
 ('demo-b','b-inspector','inspector'),('demo-b','b-foreman','foreman');
INSERT OR IGNORE INTO revisions VALUES
 ('demo-a','torre','instalaciones','R3',0),('demo-a','torre','instalaciones','R4',1),
 ('demo-b','torre','instalaciones','R9',1),
 ('demo-a','torre','cubierta','R1',0);
INSERT OR IGNORE INTO progress_baselines
 (tenant,project,plan,revision,element,activity,unit,total,scheduled_finish) VALUES
 ('demo-a','torre','instalaciones','R4','bandeja-nivel-03','instalacion-bandejas','metre',100.0,'2026-01-29'),
 ('demo-a','torre','instalaciones','R4','losa-nivel-03','hormigon-losa','cubic_metre',120.0,'2026-02-10'),
 ('demo-a','torre','instalaciones','R4','tabique-nivel-02','tabiqueria','square_metre',200.0,'2026-02-20'),
 ('demo-a','torre','instalaciones','R4','muro-nivel-04','hormigon-muro','metre',100.0,'2026-01-29'),
 ('demo-a','torre','instalaciones','R3','muro-nivel-04','hormigon-muro','metre',100.0,'2026-01-29'),
 ('demo-b','torre','instalaciones','R9','bandeja-nivel-03','instalacion-bandejas','metre',80.0,'2026-02-28');
INSERT OR IGNORE INTO progress_checkpoints
 (tenant,project,plan,revision,element,activity,due,cumulative) VALUES
 ('demo-a','torre','instalaciones','R4','bandeja-nivel-03','instalacion-bandejas','2026-01-08',30.0),
 ('demo-a','torre','instalaciones','R4','bandeja-nivel-03','instalacion-bandejas','2026-01-15',60.0),
 ('demo-a','torre','instalaciones','R4','bandeja-nivel-03','instalacion-bandejas','2026-01-29',100.0),
 ('demo-a','torre','instalaciones','R4','losa-nivel-03','hormigon-losa','2026-01-15',30.0),
 ('demo-a','torre','instalaciones','R4','losa-nivel-03','hormigon-losa','2026-01-31',80.0),
 ('demo-a','torre','instalaciones','R4','losa-nivel-03','hormigon-losa','2026-02-10',120.0),
 ('demo-a','torre','instalaciones','R4','tabique-nivel-02','tabiqueria','2026-01-10',40.0),
 ('demo-a','torre','instalaciones','R4','tabique-nivel-02','tabiqueria','2026-01-31',120.0),
 ('demo-a','torre','instalaciones','R4','tabique-nivel-02','tabiqueria','2026-02-20',200.0),
 ('demo-a','torre','instalaciones','R4','muro-nivel-04','hormigon-muro','2026-01-08',30.0),
 ('demo-a','torre','instalaciones','R4','muro-nivel-04','hormigon-muro','2026-01-15',60.0),
 ('demo-a','torre','instalaciones','R4','muro-nivel-04','hormigon-muro','2026-01-29',100.0),
 ('demo-a','torre','instalaciones','R3','muro-nivel-04','hormigon-muro','2026-01-08',30.0),
 ('demo-a','torre','instalaciones','R3','muro-nivel-04','hormigon-muro','2026-01-15',60.0),
 ('demo-a','torre','instalaciones','R3','muro-nivel-04','hormigon-muro','2026-01-29',100.0),
 ('demo-b','torre','instalaciones','R9','bandeja-nivel-03','instalacion-bandejas','2026-01-15',20.0),
 ('demo-b','torre','instalaciones','R9','bandeja-nivel-03','instalacion-bandejas','2026-01-31',50.0),
 ('demo-b','torre','instalaciones','R9','bandeja-nivel-03','instalacion-bandejas','2026-02-28',80.0);
INSERT OR IGNORE INTO observations
 (tenant,project,plan,revision,element,activity,captured,quantity,unit,evidence_quality,evidence_ref,recorded_by) VALUES
 ('demo-a','torre','instalaciones','R3','muro-nivel-04','hormigon-muro','2026-01-08',20.0,'metre','verified_manual','legacy-proof-01','a-inspector');
)sql";

// The CLI is a local operator/test adapter, not a network authentication boundary.
// Tenant and role are resolved from provisioned identity records rather than input flags.
struct Actor {string tenant, id, role;};
void identifier(string_view s) {
    if(s.empty()||s.size()>64) throw Fault(2,"invalid_identifier");
    for(unsigned char c:s)
        if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='-'||c=='_'||c=='.'))
            throw Fault(2,"invalid_identifier");
}
void validate_summary(string_view s) {
    if(s.empty()||s.size()>1024||s.find_first_not_of(' ')==string_view::npos) throw Fault(2,"invalid_summary");
    // Validate UTF-8; reject ASCII controls, overlong sequences, surrogates and values above U+10FFFF.
    for(size_t i=0;i<s.size();) {
        const auto lead=static_cast<unsigned char>(s[i++]);
        if(lead<0x80){if(lead<0x20||lead==0x7f)throw Fault(2,"invalid_summary");continue;}
        unsigned remaining=0, code=0, minimum=0;
        if(lead>=0xc2&&lead<=0xdf){remaining=1;code=lead&0x1f;minimum=0x80;}
        else if(lead>=0xe0&&lead<=0xef){remaining=2;code=lead&0x0f;minimum=0x800;}
        else if(lead>=0xf0&&lead<=0xf4){remaining=3;code=lead&0x07;minimum=0x10000;}
        else throw Fault(2,"invalid_summary");
        if(s.size()-i<remaining) throw Fault(2,"invalid_summary");
        while(remaining--) {
            const auto c=static_cast<unsigned char>(s[i++]);
            if((c&0xc0)!=0x80)throw Fault(2,"invalid_summary");
            code=(code<<6)|(c&0x3f);
        }
        if(code<minimum||code>0x10ffff||(code>=0xd800&&code<=0xdfff)||(code>=0x80&&code<=0x9f)) throw Fault(2,"invalid_summary");
    }
}
Actor resolve(const Database& d,const string& id) {
    identifier(id);
    Statement q(d,"SELECT tenant,role FROM actors WHERE actor=?");
    q.text(1,id);
    if(!q.step()) throw Fault(3,"unknown_actor");
    return {q.get(0),id,q.get(1)};
}
void require(const Actor& actor,string_view role) {
    if(actor.role!=role)throw Fault(3,"role_forbidden");
}
string current_revision(const Database& d,const Actor& who,string_view project,string_view plan) {
    identifier(project);identifier(plan);
    Statement q(d,"SELECT revision FROM revisions WHERE tenant=? AND project=? AND plan=? AND approved=1");
    q.text(1,who.tenant);q.text(2,project);q.text(3,plan);
    if(!q.step())throw Fault(4,"approved_plan_not_found");
    return q.get(0);
}
string json(string_view s) {
    string out="\"";
    for(char ch:s) {
        if(ch=='"'||ch=='\\')out+='\\';
        if(ch=='\n'){out+="\\n";continue;}
        if(static_cast<unsigned char>(ch)<0x20)continue;
        out+=ch;
    }
    return out+'"';
}
string request_key(std::initializer_list<string_view> values) {
    string key;
    for(const auto& value:values){key+=std::to_string(value.size());key+=':';key+=value;}
    return key;
}
sqlite3_int64 replay(const Database& d,const Actor& a,string_view key,string_view request) {
    Statement q(d,"SELECT request,issue FROM retries WHERE tenant=? AND actor=? AND retry_key=?");
    q.text(1,a.tenant);q.text(2,a.id);q.text(3,key);
    if(!q.step())return 0;
    if(q.get(0)!=request)throw Fault(5,"retry_key_conflict");
    return q.number(1);
}
void record(const Database& d,const Actor& a,string_view key,string_view request,sqlite3_int64 id) {
    Statement q(d,"INSERT INTO retries(tenant,actor,retry_key,request,issue) VALUES (?,?,?,?,?)");
    q.text(1,a.tenant);q.text(2,a.id);q.text(3,key);q.text(4,request);q.num(5,id);q.step();
}
void audit(const Database& d,const Actor& a,sqlite3_int64 id,string_view event) {
    Statement q(d,"INSERT INTO audit(tenant,issue,actor,event) VALUES (?,?,?,?)");
    q.text(1,a.tenant);q.num(2,id);q.text(3,a.id);q.text(4,event);q.step();
}
struct Outcome {sqlite3_int64 id;bool replayed;};

sp::Day day_from_iso(string_view s) {
    using namespace std::chrono;
    if(s.size()!=10||s[4]!='-'||s[7]!='-')throw Fault(2,"invalid_date");
    for(const auto at:{static_cast<size_t>(0),static_cast<size_t>(1),static_cast<size_t>(2),static_cast<size_t>(3),
                       static_cast<size_t>(5),static_cast<size_t>(6),static_cast<size_t>(8),static_cast<size_t>(9)})
        if(s[at]<'0'||s[at]>'9')throw Fault(2,"invalid_date");
    unsigned y=0;
    for(size_t i=0;i<4;++i)y=y*10+static_cast<unsigned>(s[i]-'0');
    const auto two=[&](size_t at){return static_cast<unsigned>((s[at]-'0')*10+(s[at+1]-'0'));};
    const year_month_day ymd{year{static_cast<int>(y)},month{two(5)},day{two(8)}};
    if(!ymd.ok())throw Fault(2,"invalid_date");
    const auto result=sys_days{ymd};
    if(result<sys_days{year{1900}/January/1}||result>sys_days{year{2199}/December/31})throw Fault(2,"invalid_date");
    return result;
}
string day_to_iso(sp::Day day) {
    using namespace std::chrono;
    const year_month_day ymd{day};
    if(!ymd.ok())throw Fault(70,"stored_date_invalid");
    const auto two=[](unsigned value) {
        string out(2,'0');
        out[0]=static_cast<char>('0'+value/10);
        out[1]=static_cast<char>('0'+value%10);
        return out;
    };
    string out=std::to_string(static_cast<int>(ymd.year()));
    if(out.size()<4)out.insert(0,4-out.size(),'0');
    return out+"-"+two(static_cast<unsigned>(ymd.month()))+"-"+two(static_cast<unsigned>(ymd.day()));
}
double quantity_value(string_view s) {
    if(s.empty()||s.size()>64)throw Fault(2,"invalid_quantity");
    double value{};
    const auto [end,ec]=std::from_chars(s.data(),s.data()+s.size(),value,std::chars_format::general);
    if(ec!=std::errc{}||end!=s.data()+s.size()||!std::isfinite(value)||value<0||value>1e12)
        throw Fault(2,"invalid_quantity");
    return value;
}
string quantity_text(double value) {
    char buffer[64];
    const auto [end,ec]=std::to_chars(buffer,buffer+sizeof(buffer),value,std::chars_format::general);
    if(ec!=std::errc{})throw Fault(70,"quantity_format_failed");
    return string(buffer,end);
}
std::optional<sp::Unit> unit_from_text(string_view s) {
    if(s=="each")return sp::Unit::each;
    if(s=="metre")return sp::Unit::metre;
    if(s=="square_metre")return sp::Unit::square_metre;
    if(s=="cubic_metre")return sp::Unit::cubic_metre;
    return std::nullopt;
}
sp::Unit unit_value(string_view s) {
    const auto unit=unit_from_text(s);
    if(!unit)throw Fault(2,"invalid_unit");
    return *unit;
}
const char* unit_label(sp::Unit unit) {
    switch(unit) {
        case sp::Unit::each:return "each";
        case sp::Unit::metre:return "metre";
        case sp::Unit::square_metre:return "square_metre";
        case sp::Unit::cubic_metre:return "cubic_metre";
    }
    return "unknown";
}
std::optional<sp::Evidence> quality_from_text(string_view s) {
    if(s=="unverified")return sp::Evidence::unverified;
    if(s=="verified_manual")return sp::Evidence::verified_manual;
    if(s=="validated_capture")return sp::Evidence::validated_capture;
    return std::nullopt;
}
sp::Evidence quality_value(string_view s) {
    const auto quality=quality_from_text(s);
    if(!quality)throw Fault(2,"invalid_quality");
    return *quality;
}
const char* quality_label(sp::Evidence quality) {
    switch(quality) {
        case sp::Evidence::unverified:return "unverified";
        case sp::Evidence::verified_manual:return "verified_manual";
        case sp::Evidence::validated_capture:return "validated_capture";
    }
    return "unknown";
}
const char* progress_label(sp::ProgressStatus status) {
    switch(status) {
        case sp::ProgressStatus::ready:return "ready";
        case sp::ProgressStatus::invalid_plan:return "invalid_plan";
        case sp::ProgressStatus::invalid_policy:return "invalid_policy";
        case sp::ProgressStatus::invalid_observation:return "invalid_observation";
        case sp::ProgressStatus::revision_mismatch:return "revision_mismatch";
        case sp::ProgressStatus::insufficient_evidence:return "insufficient_evidence";
        case sp::ProgressStatus::stale_evidence:return "stale_evidence";
        case sp::ProgressStatus::conflicting_evidence:return "conflicting_evidence";
        case sp::ProgressStatus::no_checkpoint:return "no_checkpoint";
    }
    return "unknown";
}
const char* forecast_label(sp::ForecastStatus status) {
    switch(status) {
        case sp::ForecastStatus::not_evaluated:return "not_evaluated";
        case sp::ForecastStatus::ready:return "ready";
        case sp::ForecastStatus::complete:return "complete";
        case sp::ForecastStatus::insufficient_dates:return "insufficient_dates";
        case sp::ForecastStatus::inconsistent_rate:return "inconsistent_rate";
        case sp::ForecastStatus::exceeds_horizon:return "exceeds_horizon";
        case sp::ForecastStatus::projection_elapsed:return "projection_elapsed";
    }
    return "unknown";
}
sqlite3_int64 replay_observation(const Database& d,const Actor& a,string_view key,string_view request) {
    Statement q(d,"SELECT request,observation FROM observation_retries WHERE tenant=? AND actor=? AND retry_key=?");
    q.text(1,a.tenant);q.text(2,a.id);q.text(3,key);
    if(!q.step())return 0;
    if(q.get(0)!=request)throw Fault(5,"retry_key_conflict");
    return q.number(1);
}
void record_observation(const Database& d,const Actor& a,string_view key,string_view request,sqlite3_int64 id) {
    Statement q(d,"INSERT INTO observation_retries(tenant,actor,retry_key,request,observation) VALUES (?,?,?,?,?)");
    q.text(1,a.tenant);q.text(2,a.id);q.text(3,key);q.text(4,request);q.num(5,id);q.step();
}
Outcome observe(const Database& d,const Actor& a,string_view project,string_view plan,string_view revision,
                string_view element,string_view activity,string_view captured,string_view quantity,
                string_view unit_text,string_view evidence_ref,string_view key,string_view quality_text) {
    require(a,"inspector");
    for(auto s:{project,plan,revision,element,activity,evidence_ref,key})identifier(s);
    const auto captured_day=day_from_iso(captured);
    const auto quantity_number=quantity_value(quantity);
    const auto unit=unit_value(unit_text);
    const auto quality=quality_value(quality_text);
    const auto request=request_key({"observe",project,plan,revision,element,activity,day_to_iso(captured_day),
        quantity_text(quantity_number),unit_label(unit),evidence_ref,quality_label(quality)});
    Transaction txn(d);
    if(const auto id=replay_observation(d,a,key,request);id>0){txn.commit();return {id,true};}
    if(current_revision(d,a,project,plan)!=revision)throw Fault(5,"stale_plan");
    Statement baseline(d,R"sql(SELECT 1 FROM progress_baselines
        WHERE tenant=? AND project=? AND plan=? AND revision=? AND element=? AND activity=?)sql");
    baseline.text(1,a.tenant);baseline.text(2,project);baseline.text(3,plan);baseline.text(4,revision);
    baseline.text(5,element);baseline.text(6,activity);
    if(!baseline.step())throw Fault(4,"progress_baseline_not_found");
    Statement write(d,R"sql(INSERT INTO observations
        (tenant,project,plan,revision,element,activity,captured,quantity,unit,evidence_quality,evidence_ref,recorded_by)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?))sql");
    write.text(1,a.tenant);write.text(2,project);write.text(3,plan);write.text(4,revision);
    write.text(5,element);write.text(6,activity);write.text(7,day_to_iso(captured_day));write.real(8,quantity_number);
    write.text(9,unit_label(unit));write.text(10,quality_label(quality));write.text(11,evidence_ref);write.text(12,a.id);
    write.step();
    const auto id=sqlite3_last_insert_rowid(d.db.get());
    record_observation(d,a,key,request,id);
    txn.commit();return {id,false};
}
sp::Plan load_progress_plan(const Database& d,const Actor& who,string_view project,string_view plan_name,
                            string_view revision,string_view element,string_view activity) {
    Statement q(d,R"sql(SELECT unit,total,scheduled_finish FROM progress_baselines
        WHERE tenant=? AND project=? AND plan=? AND revision=? AND element=? AND activity=?)sql");
    q.text(1,who.tenant);q.text(2,project);q.text(3,plan_name);q.text(4,revision);q.text(5,element);q.text(6,activity);
    if(!q.step())throw Fault(4,"progress_baseline_not_found");
    const auto unit=unit_from_text(q.get(0));
    if(!unit)throw Fault(70,"stored_unit_invalid");
    sp::Plan result{{who.tenant,string(project),string(element),string(activity)},string(revision),
        {q.real(1),*unit},day_from_iso(q.get(2)),{}};
    Statement c(d,R"sql(SELECT due,cumulative FROM progress_checkpoints
        WHERE tenant=? AND project=? AND plan=? AND revision=? AND element=? AND activity=? ORDER BY due)sql");
    c.text(1,who.tenant);c.text(2,project);c.text(3,plan_name);c.text(4,revision);c.text(5,element);c.text(6,activity);
    while(c.step())result.checkpoints.push_back(
        {result.scope,result.approved_revision,day_from_iso(c.get(0)),{c.real(1),*unit}});
    return result;
}
std::vector<sp::Observation> load_progress_observations(const Database& d,const Actor& who,string_view project,
        string_view plan_name,string_view element,string_view activity) {
    Statement q(d,R"sql(SELECT revision,captured,quantity,unit,evidence_quality,evidence_ref FROM observations
        WHERE tenant=? AND project=? AND plan=? AND element=? AND activity=? ORDER BY captured,id)sql");
    q.text(1,who.tenant);q.text(2,project);q.text(3,plan_name);q.text(4,element);q.text(5,activity);
    const sp::Scope scope{who.tenant,string(project),string(element),string(activity)};
    std::vector<sp::Observation> result;
    while(q.step()) {
        const auto unit=unit_from_text(q.get(3));
        const auto quality=quality_from_text(q.get(4));
        if(!unit)throw Fault(70,"stored_unit_invalid");
        if(!quality)throw Fault(70,"stored_quality_invalid");
        result.push_back({scope,q.get(0),day_from_iso(q.get(1)),{q.real(2),*unit},*quality,q.get(5)});
    }
    return result;
}
void progress_report(const Database& d,const Actor& who,string_view project,string_view plan_name,
                     string_view revision,string_view element,string_view activity,string_view as_of_text) {
    for(auto s:{project,plan_name,revision,element,activity})identifier(s);
    const auto as_of=day_from_iso(as_of_text);
    if(current_revision(d,who,project,plan_name)!=revision)throw Fault(5,"stale_plan");
    const auto plan=load_progress_plan(d,who,project,plan_name,revision,element,activity);
    const auto history=load_progress_observations(d,who,project,plan_name,element,activity);
    const auto assessment=sp::assess(plan,history,as_of);
    const auto* status=progress_label(assessment.status);
    std::cout<<"{\"tenant\":"<<json(who.tenant)<<",\"project\":"<<json(project)
        <<",\"plan\":"<<json(plan_name)<<",\"element\":"<<json(element)<<",\"activity\":"<<json(activity)
        <<",\"revision\":"<<json(revision)<<",\"as_of\":"<<json(day_to_iso(as_of))
        <<",\"status\":"<<json(status)<<",\"reason\":"<<(assessment.status==sp::ProgressStatus::ready?"null":json(status))
        <<",\"progress\":";
    if(assessment.progress) {
        const auto& p=*assessment.progress;
        std::optional<sp::Day> baseline_due;
        for(const auto& checkpoint:plan.checkpoints) {
            if(checkpoint.due>as_of)break;
            baseline_due=checkpoint.due;
        }
        if(!baseline_due)throw Fault(70,"baseline_checkpoint_missing");
        std::cout<<"{\"revision\":"<<json(plan.approved_revision)
            <<",\"evidence_date\":"<<json(day_to_iso(p.observed_on))
            <<",\"baseline\":{\"quantity\":"<<quantity_text(p.planned.value)
                <<",\"unit\":"<<json(unit_label(p.planned.unit))
                <<",\"checkpoint_due\":"<<json(day_to_iso(*baseline_due))<<"}"
            <<",\"observed\":{\"quantity\":"<<quantity_text(p.observed.value)
                <<",\"unit\":"<<json(unit_label(p.observed.unit))
                <<",\"evidence_date\":"<<json(day_to_iso(p.observed_on))<<"}"
            <<",\"total\":{\"quantity\":"<<quantity_text(plan.total.value)
                <<",\"unit\":"<<json(unit_label(plan.total.unit))<<"}"
            <<",\"deviation\":{\"percentage_points\":"<<quantity_text(p.deviation_pp)
                <<",\"unit\":\"percentage_points\"}}";
    } else std::cout<<"null";
    const auto forecast_status=assessment.forecast_status;
    const bool forecast_settled=forecast_status==sp::ForecastStatus::ready||forecast_status==sp::ForecastStatus::complete;
    const char* forecast_reason=forecast_settled?nullptr:
        (assessment.status==sp::ProgressStatus::ready?forecast_label(forecast_status):status);
    std::cout<<",\"forecast\":{\"status\":"<<json(forecast_label(forecast_status))
        <<",\"reason\":"<<(forecast_reason?json(forecast_reason):"null");
    if(forecast_status==sp::ForecastStatus::ready&&assessment.forecast) {
        const auto& f=*assessment.forecast;
        std::cout<<",\"estimated_finish\":"<<json(day_to_iso(f.estimated_finish))
            <<",\"earliest_finish\":"<<json(day_to_iso(f.earliest_finish))
            <<",\"latest_finish\":"<<json(day_to_iso(f.latest_finish))
            <<",\"units_per_day\":"<<quantity_text(f.units_per_day)
            <<",\"days_vs_schedule\":"<<f.days_vs_schedule
            <<",\"qualifying_dates\":"<<f.qualifying_dates;
    }
    std::cout<<"}}\n";
}
Outcome intake(const Database& d,const Actor& a,string_view project,string_view plan,string_view rev,
               string_view responsible,string_view key,string_view summary) {
    require(a,"inspector");
    for(auto s:{project,plan,rev,responsible,key})identifier(s);
    validate_summary(summary);
    const auto request=request_key({"intake",project,plan,rev,responsible,summary});
    Transaction txn(d);
    if(const auto id=replay(d,a,key,request);id>0){txn.commit();return {id,true};}
    if(current_revision(d,a,project,plan)!=rev)throw Fault(5,"stale_plan");
    Statement find(d,"SELECT 1 FROM actors WHERE tenant=? AND actor=? AND role='foreman'");
    find.text(1,a.tenant);find.text(2,responsible);
    if(!find.step())throw Fault(4,"foreman_not_found");
    Statement write(d,R"sql(INSERT INTO issues(tenant,project,plan,revision,reporter,foreman,summary,state)
                 VALUES(?,?,?,?,?,?,?,'assigned'))sql");
    write.text(1,a.tenant);write.text(2,project);write.text(3,plan);write.text(4,rev);
    write.text(5,a.id);write.text(6,responsible);write.text(7,summary);write.step();
    const auto id=sqlite3_last_insert_rowid(d.db.get());
    audit(d,a,id,"assigned");
    record(d,a,key,request,id);
    txn.commit();return {id,false};
}
Outcome acknowledge(const Database& d,const Actor& a,sqlite3_int64 id,string_view key) {
    require(a,"foreman");identifier(key);
    const auto id_text=std::to_string(id);
    const auto request=request_key({"ack",id_text});
    Transaction txn(d);
    if(const auto saved=replay(d,a,key,request);saved>0){txn.commit();return {saved,true};}
    Statement find(d,"SELECT state FROM issues WHERE tenant=? AND id=? AND foreman=?");
    find.text(1,a.tenant);find.num(2,id);find.text(3,a.id);
    if(!find.step())throw Fault(4,"issue_not_found");
    if(find.get(0)=="acknowledged")throw Fault(5,"already_acknowledged");
    Statement touch(d,"UPDATE issues SET state='acknowledged',acknowledged=CURRENT_TIMESTAMP WHERE tenant=? AND id=?");
    touch.text(1,a.tenant);touch.num(2,id);touch.step();
    audit(d,a,id,"acknowledged");record(d,a,key,request,id);
    txn.commit();return {id,false};
}
void issue(const Database& d,const Actor& a,sqlite3_int64 id) {
    Statement q(d,R"sql(SELECT project,plan,revision,reporter,foreman,summary,state,created,
        acknowledged,(SELECT COUNT(*) FROM audit e WHERE e.tenant=i.tenant AND e.issue=i.id)
        FROM issues i WHERE tenant=? AND id=? AND (reporter=? OR foreman=?))sql");
    q.text(1,a.tenant);q.num(2,id);q.text(3,a.id);q.text(4,a.id);
    if(!q.step())throw Fault(4,"issue_not_found");
    std::cout<<"{\"issue\":"<<id<<",\"project\":"<<json(q.get(0))<<",\"plan\":"<<json(q.get(1))
      <<",\"revision\":"<<json(q.get(2))<<",\"reporter\":"<<json(q.get(3))
      <<",\"foreman\":"<<json(q.get(4))<<",\"summary\":"<<json(q.get(5))
      <<",\"state\":"<<json(q.get(6))<<",\"created\":"<<json(q.get(7))
      <<",\"acknowledged\":"<<(q.get(8).empty()?"null":json(q.get(8)))
      <<",\"audit_count\":"<<q.number(9)<<"}\n";
}
sqlite3_int64 issue_id(string_view s) {
    sqlite3_int64 id=0;
    const auto [end,ec]=std::from_chars(s.data(),s.data()+s.size(),id);
    if(s.empty()||ec!=std::errc{}||end!=s.data()+s.size()||id<=0)throw Fault(2,"invalid_issue_id");
    return id;
}
void result(const Outcome& out,string_view state) {
    std::cout<<"{\"issue\":"<<out.id<<",\"state\":"<<json(state)<<",\"replayed\":"<<(out.replayed?"true":"false")<<"}\n";
}
void observation_result(const Outcome& out) {
    std::cout<<"{\"observation\":"<<out.id<<",\"state\":\"recorded\",\"replayed\":"
        <<(out.replayed?"true":"false")<<"}\n";
}
void usage() {
    std::cout<<"SENTRY local operator CLI (fixture identities, not authentication)\n"
             "sentry --db PATH init-fixture\n"
             "sentry --db PATH ACTOR plan PROJECT PLAN\n"
             "sentry --db PATH ACTOR intake PROJECT PLAN REVISION FOREMAN RETRY_KEY SUMMARY\n"
             "sentry --db PATH ACTOR ack ISSUE_ID RETRY_KEY\n"
             "sentry --db PATH ACTOR issue ISSUE_ID\n"
             "sentry --db PATH ACTOR observe PROJECT PLAN REVISION ELEMENT ACTIVITY CAPTURED QUANTITY UNIT EVIDENCE_ID RETRY_KEY [QUALITY]\n"
             "sentry --db PATH ACTOR progress PROJECT PLAN REVISION ELEMENT ACTIVITY AS_OF\n"
             "  dates: YYYY-MM-DD; units: each, metre, square_metre, cubic_metre\n"
             "  quality: unverified, verified_manual (default), validated_capture\n";
}
#ifdef _WIN32
string utf8_from_wide(std::wstring_view value) {
    if(value.empty())return {};
    const int needed=WideCharToMultiByte(CP_UTF8,WC_ERR_INVALID_CHARS,value.data(),
        static_cast<int>(value.size()),nullptr,0,nullptr,nullptr);
    if(needed<=0)throw Fault(70,"argument_conversion_failed");
    string out(static_cast<size_t>(needed),'\0');
    if(WideCharToMultiByte(CP_UTF8,WC_ERR_INVALID_CHARS,value.data(),
        static_cast<int>(value.size()),out.data(),needed,nullptr,nullptr)!=needed)
        throw Fault(70,"argument_conversion_failed");
    return out;
}
std::wstring wide_from_utf8(string_view value) {
    if(value.empty())return {};
    const int needed=MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,value.data(),
        static_cast<int>(value.size()),nullptr,0);
    if(needed<=0)throw Fault(70,"argument_conversion_failed");
    std::wstring out(static_cast<size_t>(needed),L'\0');
    if(MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,value.data(),
        static_cast<int>(value.size()),out.data(),needed)!=needed)
        throw Fault(70,"argument_conversion_failed");
    return out;
}
#endif
bool file_exists(const string& path) {
#ifdef _WIN32
    std::error_code error;
    return std::filesystem::exists(std::filesystem::path(wide_from_utf8(path)),error);
#else
    return std::filesystem::exists(path);
#endif
}
int run(int argc,char** argv) {
#ifndef _WIN32
    // Files created by the fixture are private to the OS user.
    ::umask(0077);
#endif
    try {
        if(argc==2&&string_view(argv[1])=="--help"){usage();return 0;}
        if(argc<4||string_view(argv[1])!="--db"||string_view(argv[2]).empty()||string_view(argv[2])==":memory:")
            throw Fault(2,"invalid_arguments");
        const string path=argv[2];
        if(argc==4&&string_view(argv[3])=="init-fixture"){
            if(file_exists(path))throw Fault(5,"fixture_database_already_exists");
            Database d(path,true);Transaction txn(d);d.exec(schema);d.exec(fixtures);txn.commit();
            std::cout<<"{\"fixture\":true}\n";return 0;
        }
        if(argc<5)throw Fault(2,"invalid_arguments");
        const Database d(path,false);const Actor who=resolve(d,argv[3]);
        const string_view cmd=argv[4];
        if(cmd=="plan"&&argc==7){
            const auto revision=current_revision(d,who,argv[5],argv[6]);
            std::cout<<"{\"project\":"<<json(argv[5])<<",\"plan\":"<<json(argv[6])
                <<",\"revision\":"<<json(revision)<<"}\n";
        }else if(cmd=="intake"&&argc==11){
            result(intake(d,who,argv[5],argv[6],argv[7],argv[8],argv[9],argv[10]),"assigned");
        }else if(cmd=="ack"&&argc==7){
            result(acknowledge(d,who,issue_id(argv[5]),argv[6]),"acknowledged");
        }else if(cmd=="issue"&&argc==6){
            issue(d,who,issue_id(argv[5]));
        }else if(cmd=="observe"&&(argc==15||argc==16)){
            const string_view quality=argc==16?string_view(argv[15]):string_view("verified_manual");
            observation_result(observe(d,who,argv[5],argv[6],argv[7],argv[8],argv[9],argv[10],argv[11],
                argv[12],argv[13],argv[14],quality));
        }else if(cmd=="progress"&&argc==11){
            progress_report(d,who,argv[5],argv[6],argv[7],argv[8],argv[9],argv[10]);
        }else throw Fault(2,"invalid_arguments");
        return 0;
    }catch(const Fault& e){
        std::cerr<<"{\"error\":"<<json(e.what())<<"}\n";return e.status;
    }catch(const std::exception&){
        std::cerr<<"{\"error\":\"internal_error\"}\n";return 70;
    }
}
#ifndef _WIN32
int main(int argc,char** argv) {return run(argc,argv);}
#else
int wmain(int argc,wchar_t** argv) {
    SetConsoleOutputCP(CP_UTF8);
    try {
        std::vector<string> arguments;
        arguments.reserve(static_cast<size_t>(argc));
        for(int i=0;i<argc;++i)arguments.push_back(utf8_from_wide(argv[i]));
        std::vector<char*> pointers;
        pointers.reserve(arguments.size());
        for(auto& argument:arguments)pointers.push_back(argument.data());
        return run(static_cast<int>(pointers.size()),pointers.data());
    }catch(const Fault& e){
        std::cerr<<"{\"error\":"<<json(e.what())<<"}\n";return e.status;
    }catch(const std::exception&){
        std::cerr<<"{\"error\":\"internal_error\"}\n";return 70;
    }
}
#endif
