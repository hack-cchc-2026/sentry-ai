#pragma once

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <limits>
#include <iterator>
#include <map>
#include <optional>
#include <span>
#include <string>
#include <vector>

namespace sentry::progress {

using Day = std::chrono::sys_days;
enum class Unit { each, metre, square_metre, cubic_metre };
enum class Evidence { unverified, verified_manual, validated_capture };

struct Scope {
    std::string tenant, site, element, activity;
    bool operator==(const Scope&) const = default;
};
struct Quantity { double value{}; Unit unit{}; };
struct Checkpoint {
    Scope scope;
    std::string revision;
    Day due;
    Quantity cumulative;
};
struct Plan {
    Scope scope;
    std::string approved_revision;
    Quantity total;
    Day scheduled_finish;
    std::vector<Checkpoint> checkpoints;
};
struct Observation {
    Scope scope;
    std::string revision;
    Day captured;
    Quantity cumulative;
    Evidence evidence{Evidence::unverified};
    std::string evidence_id; // Authorized upstream reference, not a path or credential.
};
struct Policy {
    int fresh_days{14};
    int rate_window_days{56};
    int min_rate_span_days{7};
    std::size_t min_dates{3};
    double max_rate_ratio{2.0};
    int max_forecast_days{365};
};

enum class ProgressStatus {
    ready, invalid_plan, invalid_policy, invalid_observation, revision_mismatch,
    insufficient_evidence, stale_evidence, conflicting_evidence, no_checkpoint
};
enum class ForecastStatus {
    not_evaluated, ready, complete, insufficient_dates, inconsistent_rate, exceeds_horizon, projection_elapsed
};
struct Progress {
    Day observed_on;
    Quantity planned, observed;
    double deviation_pp; // observed minus planned, percentage points of the scope total.
};
struct Forecast {
    Day estimated_finish, earliest_finish, latest_finish;
    double units_per_day;
    std::int64_t days_vs_schedule;
    std::size_t qualifying_dates;
};
struct Assessment {
    ProgressStatus status{ProgressStatus::invalid_plan};
    ForecastStatus forecast_status{ForecastStatus::not_evaluated};
    std::optional<Progress> progress;
    std::optional<Forecast> forecast;
};

namespace detail {
using namespace std::chrono;
inline constexpr Day min_day{year{1900}/1/1}, max_day{year{2199}/12/31};
inline constexpr double max_quantity = 1e12;
inline bool valid_day(Day d) { return d >= min_day && d <= max_day; }
inline bool valid_scope(const Scope& s) {
    return !s.tenant.empty() && !s.site.empty() && !s.element.empty() && !s.activity.empty();
}
inline bool valid_quantity(Quantity q) {
    if (!std::isfinite(q.value) || q.value < 0 || q.value > max_quantity) return false;
    switch (q.unit) {
        case Unit::each: return std::floor(q.value) == q.value;
        case Unit::metre: case Unit::square_metre: case Unit::cubic_metre: return true;
    }
    return false;
}
inline bool valid_policy(const Policy& p) {
    return p.fresh_days >= 0 && p.fresh_days <= p.rate_window_days &&
        p.rate_window_days <= 730 && p.min_rate_span_days >= 2 &&
        p.min_rate_span_days <= p.rate_window_days &&
        p.min_dates >= 3 && p.min_dates <= static_cast<std::size_t>(p.rate_window_days + 1) &&
        std::isfinite(p.max_rate_ratio) && p.max_rate_ratio >= 1 && p.max_rate_ratio <= 10 &&
        p.max_forecast_days >= 1 && p.max_forecast_days <= 730;
}
inline bool supported(Evidence evidence) {
    return evidence == Evidence::verified_manual || evidence == Evidence::validated_capture;
}
inline Assessment blocked(ProgressStatus s) {
    return {s, ForecastStatus::not_evaluated, std::nullopt, std::nullopt};
}
} // namespace detail

// All observations are filtered by the exact aggregate identity; this pure function
// is not a replacement for upstream authorization and evidence validation.
inline Assessment assess(const Plan& plan, std::span<const Observation> observations,
                         Day as_of, const Policy& policy = {}) {
    using namespace std::chrono;
    using namespace detail;
    if (!valid_policy(policy)) return blocked(ProgressStatus::invalid_policy);
    if (!valid_day(as_of) || !valid_day(plan.scheduled_finish) || !valid_scope(plan.scope) ||
        plan.approved_revision.empty() || !valid_quantity(plan.total) || plan.total.value <= 0 ||
        plan.checkpoints.empty()) return blocked(ProgressStatus::invalid_plan);

    std::map<Day, double> planned;
    for (const Checkpoint& p : plan.checkpoints) {
        if (p.scope != plan.scope || p.revision != plan.approved_revision ||
            !valid_day(p.due) || p.due > plan.scheduled_finish ||
            !valid_quantity(p.cumulative) || p.cumulative.unit != plan.total.unit ||
            p.cumulative.value > plan.total.value ||
            !planned.emplace(p.due, p.cumulative.value).second)
            return blocked(ProgressStatus::invalid_plan);
    }
    double previous = 0.0;
    for (const auto& [day, value] : planned) {
        (void)day;
        if (value < previous) return blocked(ProgressStatus::invalid_plan);
        previous = value;
    }
    if (planned.rbegin()->first != plan.scheduled_finish ||
        planned.rbegin()->second != plan.total.value) return blocked(ProgressStatus::invalid_plan);
    auto checkpoint = planned.upper_bound(as_of);

    std::map<Day, double> qualified;
    std::map<std::string, Day> evidence_dates;
    std::optional<Day> newer_other_revision;
    for (const Observation& o : observations) {
        if (o.scope != plan.scope || !supported(o.evidence)) continue;
        if (!valid_day(o.captured)) return blocked(ProgressStatus::invalid_observation);
        if (o.captured > as_of) continue;
        if (o.revision.empty() || o.evidence_id.empty())
            return blocked(ProgressStatus::invalid_observation);
        if (o.revision != plan.approved_revision) {
            if (!newer_other_revision || o.captured > *newer_other_revision)
                newer_other_revision = o.captured;
            continue;
        }
        if (!valid_quantity(o.cumulative) || o.cumulative.unit != plan.total.unit ||
            o.cumulative.value > plan.total.value)
            return blocked(ProgressStatus::invalid_observation);
        const auto [reference, new_reference] = evidence_dates.emplace(o.evidence_id, o.captured);
        if (!new_reference && reference->second != o.captured)
            return blocked(ProgressStatus::conflicting_evidence);
        const auto [it, inserted] = qualified.emplace(o.captured, o.cumulative.value);
        if (!inserted && it->second != o.cumulative.value)
            return blocked(ProgressStatus::conflicting_evidence);
    }
    if (newer_other_revision &&
        (qualified.empty() || *newer_other_revision >= qualified.rbegin()->first))
        return blocked(ProgressStatus::revision_mismatch);
    if (qualified.empty()) return blocked(ProgressStatus::insufficient_evidence);
    const auto [latest_day, actual] = *qualified.rbegin();
    if ((as_of - latest_day).count() > policy.fresh_days)
        return blocked(ProgressStatus::stale_evidence);
    if (checkpoint == planned.begin()) return blocked(ProgressStatus::no_checkpoint);
    const double planned_value = std::prev(checkpoint)->second;
    Assessment result{ProgressStatus::ready, ForecastStatus::not_evaluated,
        Progress{latest_day, {planned_value, plan.total.unit}, {actual, plan.total.unit},
                 100.0 * ((actual - planned_value) / plan.total.value)}, std::nullopt};
    if (actual == plan.total.value) {
        result.forecast_status = ForecastStatus::complete;
        return result;
    }

    // Never fit across a recorded change of revision or use future evidence.
    Day window = as_of - days{policy.rate_window_days};
    if (newer_other_revision) window = std::max(window, *newer_other_revision + days{1});
    const auto start = qualified.lower_bound(window);
    const auto n = static_cast<std::size_t>(std::distance(start, qualified.end()));
    if (n < policy.min_dates || (latest_day - start->first).count() < policy.min_rate_span_days) {
        result.forecast_status = ForecastStatus::insufficient_dates;
        return result;
    }
    double min_rate = std::numeric_limits<double>::infinity(), max_rate = 0;
    for (auto old = start, fresh = std::next(start); fresh != qualified.end(); ++old, ++fresh) {
        const double rate = (fresh->second - old->second) /
            static_cast<double>((fresh->first - old->first).count());
        if (!(rate > 0) || !std::isfinite(rate)) {
            result.forecast_status = ForecastStatus::inconsistent_rate;
            return result;
        }
        min_rate = std::min(min_rate, rate);
        max_rate = std::max(max_rate, rate);
    }
    if (max_rate / min_rate > policy.max_rate_ratio) {
        result.forecast_status = ForecastStatus::inconsistent_rate;
        return result;
    }
    const double mean = (actual - start->second) / static_cast<double>((latest_day - start->first).count());
    const double remaining = plan.total.value - actual;
    const auto offset = [&](double rate) {
        return std::max(1.0, std::ceil(remaining / rate));
    };
    const double estimate = offset(mean), early = offset(max_rate), late = offset(min_rate);
    if (!(late <= policy.max_forecast_days) || latest_day + days{static_cast<int>(late)} > max_day) {
        result.forecast_status = ForecastStatus::exceeds_horizon;
        return result;
    }
    // Don't publish a projection that implies completion has already happened.
    if (latest_day + days{static_cast<int>(early)} <= as_of) {
        result.forecast_status = ForecastStatus::projection_elapsed;
        return result;
    }
    const Day finish = latest_day + days{static_cast<int>(estimate)};
    result.forecast_status = ForecastStatus::ready;
    result.forecast = Forecast{finish, latest_day + days{static_cast<int>(early)},
        latest_day + days{static_cast<int>(late)}, mean, (finish - plan.scheduled_finish).count(), n};
    return result;
}

} // namespace sentry::progress
