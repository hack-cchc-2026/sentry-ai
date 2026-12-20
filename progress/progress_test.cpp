#include "progress.hpp"
#include <cmath>
#include <exception>
#include <iostream>
#include <stdexcept>
#include <string_view>

namespace sp = sentry::progress;
using namespace std::chrono;
using enum sp::ProgressStatus;

namespace {
int checks = 0;
void verify(bool pass, std::string_view label) {
    ++checks;
    if (!pass) throw std::runtime_error(std::string(label));
}
sp::Day d(int x) { return sys_days{2026y/January/x}; }
bool nearly(double a, double b) { return std::abs(a - b) < 1e-9; }
const sp::Scope scope{"T1", "site-alpha", "element-wall-01", "trade-install"};
const sp::Unit unit = sp::Unit::metre;
const sp::Plan plan{scope, "R4", {100, unit}, d(29), {
    {scope, "R4", d(8), {30, unit}},
    {scope, "R4", d(15), {60, unit}},
    {scope, "R4", d(29), {100, unit}},
}};
sp::Observation obs(int day, double value) {
    return {scope, "R4", d(day), {value, unit}, sp::Evidence::verified_manual, "proof-" + std::to_string(day)};
}
}

int main() {
    try {
        const std::vector<sp::Observation> history{obs(1, 0), obs(8, 20), obs(15, 40)};
        auto a = sp::assess(plan, history, d(15));
        verify(a.status == ready && a.progress.has_value(), "progress available");
        verify(nearly(a.progress->deviation_pp, -20), "signed shortfall");
        verify(a.progress->planned.value == 60 && a.progress->observed.value == 40, "quantities");
        verify(a.forecast_status == sp::ForecastStatus::ready && a.forecast.has_value(), "ready forecast");
        verify(a.forecast->estimated_finish == sys_days{2026y/February/5}, "date arithmetic");
        verify(a.forecast->days_vs_schedule == 7 && a.forecast->qualifying_dates == 3, "explicit delay and coverage");
        verify(a.forecast->earliest_finish == a.forecast->latest_finish, "constant rate");
        std::vector<sp::Observation> variable{obs(1, 0), obs(8, 14), obs(15, 35)};
        a = sp::assess(plan, variable, d(15));
        verify(a.forecast && a.forecast->earliest_finish < a.forecast->estimated_finish &&
            a.forecast->estimated_finish < a.forecast->latest_finish, "scenario bounds");
        std::vector<sp::Observation> unknown{obs(15, 42)};
        unknown[0].evidence = sp::Evidence::unverified;
        verify(sp::assess(plan, unknown, d(15)).status == insufficient_evidence, "do not promote unverified quantity");
        auto unrelated = obs(15, 99);
        unrelated.scope.tenant = "T2";
        auto mixed = history;
        mixed.push_back(unrelated);
        mixed.push_back(obs(16, 95));
        a = sp::assess(plan, mixed, d(15));
        verify(a.progress && a.progress->observed.value == 40, "isolate and ignore future dates");
        auto duplicate = history;
        duplicate.push_back(obs(15, 40));
        a = sp::assess(plan, duplicate, d(15));
        verify(a.forecast && a.forecast->qualifying_dates == 3, "identical date retry");
        duplicate.back().cumulative.value = 41;
        verify(sp::assess(plan, duplicate, d(15)).status == conflicting_evidence, "same-day conflict");
        auto reuse = history;
        reuse.back().evidence_id = reuse.front().evidence_id;
        verify(sp::assess(plan, reuse, d(15)).status == conflicting_evidence, "same evidence not counted on several dates");
        auto stale = history;
        verify(sp::assess(plan, stale, d(31)).status == stale_evidence, "stale data");
        auto superseded = obs(16, 40);
        superseded.revision = "R3";
        mixed = history;
        mixed.push_back(superseded);
        verify(sp::assess(plan, mixed, d(16)).status == revision_mismatch, "new mismatch blocks");
        auto obsolete_history = obs(10, 22);
        obsolete_history.revision = "R3";
        mixed = history;
        mixed.push_back(obsolete_history);
        a = sp::assess(plan, mixed, d(15));
        verify(a.status == ready && a.forecast_status == sp::ForecastStatus::insufficient_dates,
            "do not extrapolate across the revision change");
        auto different_units = history;
        different_units.back().cumulative.unit = sp::Unit::square_metre;
        verify(sp::assess(plan, different_units, d(15)).status == invalid_observation, "reject mixed units");
        auto nan_values = history;
        nan_values.back().cumulative.value = std::numeric_limits<double>::quiet_NaN();
        verify(sp::assess(plan, nan_values, d(15)).status == invalid_observation, "reject non-finite evidence");
        auto partial = history;
        partial.erase(partial.begin());
        a = sp::assess(plan, partial, d(15));
        verify(a.status == ready && !a.forecast && a.forecast_status == sp::ForecastStatus::insufficient_dates,
            "progress is not forecast");
        auto stall = history;
        stall.back().cumulative.value = 20;
        a = sp::assess(plan, stall, d(15));
        verify(!a.forecast && a.forecast_status == sp::ForecastStatus::inconsistent_rate, "stall or regression");
        auto inconsistent = history;
        inconsistent[1].cumulative.value = 5;
        a = sp::assess(plan, inconsistent, d(15));
        verify(!a.forecast && a.forecast_status == sp::ForecastStatus::inconsistent_rate, "unstable rate");
        sp::Policy short_horizon;
        short_horizon.max_forecast_days = 5;
        verify(sp::assess(plan, history, d(15), short_horizon).forecast_status ==
            sp::ForecastStatus::exceeds_horizon, "bounded horizon");
        auto done = history;
        done.back().cumulative.value = 100;
        a = sp::assess(plan, done, d(15));
        verify(a.forecast_status == sp::ForecastStatus::complete && !a.forecast, "done is fact, not forecast");
        auto elapsed = history;
        elapsed[1].cumulative.value = 45;
        elapsed[2].cumulative.value = 90;
        a = sp::assess(plan, elapsed, d(20));
        verify(a.forecast_status == sp::ForecastStatus::projection_elapsed && !a.forecast, "elapsed projection");
        auto wrong_plan = plan;
        wrong_plan.checkpoints[1].revision = "R3";
        verify(sp::assess(wrong_plan, history, d(15)).status == invalid_plan, "reject mixed baseline");
        wrong_plan = plan;
        wrong_plan.checkpoints[1].scope.activity = "elsewhere";
        verify(sp::assess(wrong_plan, history, d(15)).status == invalid_plan, "track activity identity");
        wrong_plan = plan;
        wrong_plan.checkpoints.back().cumulative.value = 99;
        verify(sp::assess(wrong_plan, history, d(15)).status == invalid_plan, "scheduled total must reconcile");
         auto too_slow = history;
        too_slow[1].cumulative.value = std::numeric_limits<double>::denorm_min();
        too_slow[2].cumulative.value = 2 * std::numeric_limits<double>::denorm_min();
        const auto slow = sp::assess(plan, too_slow, d(15));
        verify(!slow.forecast && slow.forecast_status == sp::ForecastStatus::inconsistent_rate,
            "rate underflow does not produce dates");
        verify(sp::assess(plan, std::vector{obs(1, 0)}, d(1)).status == no_checkpoint, "no baseline at cutoff");
        sp::Policy invalid_window;
        invalid_window.min_dates = 2;
        verify(sp::assess(plan, history, d(15), invalid_window).status == invalid_policy, "conservative minimum");
        auto unit_each = plan;
        unit_each.total.unit = sp::Unit::each;
        for (auto& cp : unit_each.checkpoints) cp.cumulative.unit = sp::Unit::each;
        auto count = obs(15, 2.5);
        count.cumulative.unit = sp::Unit::each;
        verify(sp::assess(unit_each, std::vector{count}, d(15)).status == invalid_observation, "no fractional count");
        std::cout << "PASS: " << checks << " progress/forecast checks\n";
    } catch (const std::exception& e) {
        std::cerr << "FAIL: " << e.what() << '\n';
        return 1;
    }
}
