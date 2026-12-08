"""Read-only offline_policy_readiness_v1 audit of existing backup-API vault copies.

No model fitting, forecast reconstruction, migrations, or product writes. See
 docs/reviews/experiment-offline-policy-readiness.md for the frozen estimands.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import math
import tempfile
from collections import Counter, defaultdict
from contextlib import closing
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from statistics import NormalDist
from types import SimpleNamespace

import numpy as np
from scipy.stats import t

from learnloop import delayed_completion as DC
from learnloop import algorithm_versions as AV
from learnloop.adaptive_difficulty import replay as RP
from learnloop.adaptive_difficulty import report as ADR
from learnloop.adaptive_difficulty import scoring as AD
from learnloop.adaptive_difficulty import selection as ADS
from learnloop.adaptive_difficulty.material_view import material_view
from learnloop.adaptive_difficulty.operation import entry as ad_entry
from learnloop.db.connection import connect
from learnloop.db.prediction_target import PredictionTarget
from learnloop.db.repositories import Repository
from learnloop.db.stores.router import ROUTER_DESIGNS
from learnloop.evsi_calibration import forecast_report as FR
from learnloop.router import mixture as R2
from learnloop.router_objective import assignments as A
from learnloop.router_objective import checks as C
from learnloop.router_objective import mix as MX
from learnloop.router_objective import probe_coin as PC
from learnloop.router_objective import scores as S
from learnloop.router_objective import stop_coin as SC
from learnloop.router_objective import tail_data as TD
from learnloop.router_objective import weight as W
from learnloop.scheduling.randomization_layer import draw_from, reading_dose_propensities

try:
    import ad_surprise_kl as old
except ModuleNotFoundError:
    from scripts import ad_surprise_kl as old

shared = old.shared
VERSION = "offline_policy_readiness_v1"


def moment(value):
    if not value:
        raise ValueError("missing timestamp")
    dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("timestamp must include timezone")
    return dt.astimezone(UTC)


def admitted(row, at, field="created_at"):
    try:
        return max(moment(row[field]), moment(row.get("received_at") or row[field])) <= moment(at)
    except (ValueError, KeyError, TypeError):
        return False


def token(salt, value):
    return hmac.new(salt, str(value).encode(), hashlib.sha256).hexdigest()


def tally(values):
    return dict(sorted(Counter(values).items()))


def design_stratum(row, salt):
    versions = {v for k, v in vars(AV).items() if k.endswith("ALGORITHM_VERSION") and isinstance(v, str)}
    kinds = {"plan_block", "plan_interrupt", "today_offer", "staged_p2", "learner_pick", "lesson_suggestion"}
    safe = lambda value, allowed: str(value) if value in allowed else "unknown:" + token(salt, value)
    return "|".join((safe(row.get("design"), {*ROUTER_DESIGNS, None}),
                     safe(row.get("algorithm_version"), versions), safe(row.get("decision_kind"), kinds)))


def exclusion_reasons(value):
    if isinstance(value, dict):
        if value.get("reason") is not None or value.get("constraint_key") is not None:
            yield value.get("reason") or value["constraint_key"]
        else:
            for child in value.values():
                yield from exclusion_reasons(child)
    elif isinstance(value, list):
        for child in value:
            yield from exclusion_reasons(child)
    elif isinstance(value, str):
        yield value


def stats(values):
    a = np.asarray(list(values), dtype=float)
    return {"n": len(a), "mean": float(a.mean()) if len(a) else None,
            "min": float(a.min()) if len(a) else None, "max": float(a.max()) if len(a) else None}


def prequential(rows, labels):
    """Strictly earlier available labels, within a vault, excluding the answer being predicted."""
    result = []
    for row in rows:
        past = [r for r in labels if r["attempt"] != row["attempt"] and r["known"] < row["issued"]]
        baseline = (sum(r["y"] for r in past) + .5) / (len(past) + 1)
        last = max(past, key=lambda r: (r["known"], r["attempt"]))["y"] if past else .5
        result.append({**row, "baseline": baseline, "baseline_n": len(past),
                       "last": last, "ll": AD.log_loss(baseline, row["y"]) - AD.log_loss(row["p"], row["y"]),
                       "bs": AD.brier(baseline, row["y"]) - AD.brier(row["p"], row["y"])})
    return result


def temporal(rows, key, block_days):
    """Calendar-block cluster sandwich for an observation-weighted paired mean, t(G-1)."""
    groups = defaultdict(list)
    for row in rows:
        groups[row["block_time"].toordinal() // block_days].append(float(row[key]))
    n, g = len(rows), len(groups)
    mean = sum(r[key] for r in rows) / n if n else None
    result = {"n": n, "blocks": g, "block_days": block_days, "mean": mean, "ci95": None, "se": None}
    if g < 2:
        return result
    se = math.sqrt(g / (g - 1) * sum((sum(v) - len(v) * mean) ** 2 for v in groups.values())) / n
    # A zero empirical variance cannot establish precision from replicated identical observations.
    if se == 0:
        return result
    half = float(t.ppf(.975, g - 1)) * se
    return {**result, "ci95": [mean - half, mean + half], "se": se}


def prediction(rows, block_days):
    ll = temporal(rows, "ll", block_days)
    sensitivity = temporal(rows, "ll", 2 * block_days)
    intervals = [ll["ci95"], sensitivity["ci95"]]
    verdict = "insufficient evidence"
    if all(ci is not None for ci in intervals):
        if all(ci[0] > 0 for ci in intervals):
            verdict = "adequate prediction"
        elif all(ci[1] < 0 for ci in intervals):
            verdict = "inadequate prediction"
    return {"verdict": verdict, "log_loss_difference": ll,
            "double_block_log_loss_difference": sensitivity, "brier_difference": temporal(rows, "bs", block_days),
            "model": AD._calibration([(r["p"], r["y"]) for r in rows]),
            "baseline": AD._calibration([(r["baseline"], r["y"]) for r in rows]),
            "last_outcome_sensitivity": AD._calibration([(r["last"], r["y"]) for r in rows]),
            "baseline_prior_observations": stats(r["baseline_n"] for r in rows),
            "lag_days": stats((r["known"] - r["issued"]).total_seconds() / 86400 for r in rows),
            "sessions": len({r["session"] for r in rows}),
            "days": len({r["known"].date() for r in rows}),
            "versions": tally(r["version"] for r in rows)}


def close(a, b):
    return math.isfinite(float(a)) and math.isfinite(float(b)) and math.isclose(float(a), float(b), abs_tol=1e-6)


def probability_summary(results):
    return {"records": len(results), "status": tally(r["status"] for r in results),
            "discrepancies": tally(k for r in results for k in r["issues"]),
            "checks_performed": tally(k for r in results for k in r["checked"])}


def validate_dose(row):
    issues, checked = [], []
    try:
        if row.get("base_version") != "reading_dose_base_none_v1":
            return {"status": "unsupported_design", "issues": [], "checked": []}
        pi = reading_dose_propensities(row["feasible"], {"none": 1.0}, row["floor"])
        checked.extend(["dose_distribution", "dose_draw"])
        if set(pi) != set(row["propensities"]) or any(not close(p, row["propensities"][v]) for v, p in pi.items()):
            issues.append("dose_distribution")
        if not close(ADS.uniform(row["seed"]), row["u"]) or draw_from(pi, row["u"]) != row["chosen_variant"]:
            issues.append("dose_draw")
        return {"status": "discrepant" if issues else "validated", "issues": issues, "checked": checked}
    except (KeyError, ValueError, TypeError, IndexError):
        return {"status": "incomplete_or_malformed", "issues": issues, "checked": checked}


def validate_assignments(connection, at):
    results = []
    rows = [r for r in A.rows(connection, A.CHECK) if admitted(r, at)]
    days = {r["detail"].get("local_date"): r for r in rows if r["variant"] == "day"}
    planned = C.administered(connection)
    for row in rows + [r for r in A.rows(connection, A.STOP_COIN) if admitted(r, at)]:
        issues, checked = [], []
        status = "validated"
        detail = row["detail"]
        try:
            if row["experiment_id"] == A.STOP_COIN:
                pi = SC.arm_probabilities(detail["rate"])
                u = R2.uniform(row["seed"], "stop_coin")
                arm = SC.OFFER_STOP if u < pi[SC.OFFER_STOP] else SC.PRESENT_NEXT if u < 2 * pi[SC.OFFER_STOP] else SC.POLICY
                checked += ["stop_arm_probability", "stop_assignment_draw"]
                if not close(pi[row["variant"]], row["propensity"]):
                    issues.append("stop_arm_probability")
                if arm != row["variant"] or not close(u, row["draw"]):
                    issues.append("stop_assignment_draw")
            elif row["variant"] == "day":
                checked.append("check_day_seed")
                if row["seed"] != C.day_seed(detail["local_date"]):
                    issues.append("check_day_seed")
            else:
                day = days[detail["local_date"]]["detail"]
                counts = day["eligible_items"]
                # Topic sampling needs only the frozen pool sizes; item identities were not retained.
                fake_pool = {lo: ["item"] for lo, n in counts.items() if n}
                replayed = C.draw(detail["local_date"], day["mode"], day["value"], fake_pool, day["r"])
                slot = next(s for s in replayed.slots if s["slot"] == detail["slot"])
                checked += ["topic_inclusion_probability", "topic_draw", "item_selection_probability", "item_uniform"]
                if not close(replayed.r[row["variant"]], row["propensity"]):
                    issues.append("topic_inclusion_probability")
                if slot["topic"] != row["variant"] or not close(slot["u"], row["draw"]):
                    issues.append("topic_draw")
                if not close(1 / counts[row["variant"]], detail["item_propensity"]):
                    issues.append("item_selection_probability")
                if not close(R2.uniform(row["seed"], f"item:{detail['slot']}"), detail["item_u"]):
                    issues.append("item_uniform")
                administration = planned.get(row["id"], {})
                redraw = administration.get("redraw")
                if redraw and moment(administration["planned_at"]) <= moment(at):
                    checked.append("redraw_conditional_probability_and_choice")
                    candidates = redraw["candidate_ids"]
                    if (not close(redraw["conditional_propensity"], 1 / len(candidates))
                            or not 0 <= redraw["u"] < 1
                            or candidates[min(int(redraw["u"] * len(candidates)), len(candidates) - 1)] != redraw["replacement_item_id"]):
                        issues.append("redraw_conditional_probability_and_choice")
        except (KeyError, ValueError, TypeError, ZeroDivisionError, StopIteration, IndexError):
            status = "incomplete_or_malformed"
        results.append({"status": "discrepant" if issues else status, "issues": issues, "checked": checked})
    return probability_summary(results)


def validate_decision(row):
    """Replay recorded designs; unsupported/missing records are not certified as correct."""
    detail = old.decoded(row.get("detail_json"), {})
    record = detail.get("mixture") or {}
    design = row.get("design")
    issues, checked = [], []
    if design not in (MX.DESIGN, R2.DESIGN):
        return {"status": "unsupported_design", "issues": [], "checked": []}
    try:
        support = list(record["support"])
        epsilon = float(record["epsilon"])
        if design == MX.DESIGN:
            mu = MX.recompute(record)
            failed = record.get("failed") or []
            weights = MX.effective_weights(float(record["w"]), failed,
                                          to_other_policy=record.get("failure_rule") == MX.OTHER_POLICY_RULE)
            parts = MX.components(support, record["staged_ref"],
                                  llm=None if MX.LLM in failed else record.get("llm_distribution"),
                                  numeric_ref=None if MX.NUMERIC in failed else record.get("numeric_choice"))
            draw_fn = MX.draw
        else:
            weights = record["effective_weights"]
            configured = old.decoded(row.get("mixture_weights_json"), {}).get("configured")
            if configured:
                models = record.get("models") or {}
                failed = [name for name in R2.MODEL_COMPONENTS if models.get(name, {}).get("status") != "answered"]
                expected = R2.effective_weights(configured, failed)
                checked.append("failure_redistribution")
                if any(not close(weights.get(k, 0), v) for k, v in expected.items()):
                    issues.append("failure_redistribution")
                weights = expected
            parts = R2.component_distributions(support, record["staged_ref"],
                                               record.get("distributions") or old.decoded(row.get("model_distributions_json"), {}))
            mu = R2.mixture(support, parts, weights, epsilon)
            draw_fn = R2.draw
        checked += ["normalization", "support", "chosen_probability"]
        if len(set(support)) != len(support) or any(p < 0 or not math.isfinite(p) for p in mu.values()) or not close(sum(mu.values()), 1):
            issues.append("normalization")
        recorded = record.get("mix_pi") or record.get("pi")
        if recorded is not None:
            checked.append("logged_distribution")
            if not isinstance(recorded, dict) or set(recorded) != set(mu) or any(not close(recorded[k], mu[k]) for k in mu):
                issues.append("logged_distribution")
        served = dict(mu)
        stop = record.get("stop_coin") or detail.get("stop_coin") or {}
        probe = record.get("probe_coin") or detail.get("probe_coin") or {}
        if stop.get("rate"):
            served = SC.served_distribution(served, float(stop["rate"]), support)
        candidates = old.decoded(row.get("candidates_json"), [])
        if probe.get("rate"):
            final_support = record.get("pi") or detail.get("served_pi") or [r["ref"] for r in candidates if isinstance(r, dict) and "ref" in r]
            probe_ref = next(ref for ref in final_support if ref not in mu)
            served = PC.served_distribution(served, float(probe["rate"]), probe_ref=probe_ref)
        logged_pi = {r["ref"]: r["propensity"] for r in candidates
                     if isinstance(r, dict) and r.get("ref") in served and r.get("propensity") is not None}
        if logged_pi:
            checked.append("candidate_probabilities")
            if any(not close(p, served[k]) for k, p in logged_pi.items()):
                issues.append("candidate_probabilities")
        chosen = row.get("chosen_ref")
        if chosen not in served:
            issues.append("support_membership")
        elif row.get("propensity") is None or not close(row["propensity"], served[chosen]):
            issues.append("chosen_probability")
        if row.get("seed") and "u1" in record and "u2" in record:
            checked.append("seed_draw")
            draw = draw_fn(support, parts, weights, epsilon, row["seed"])
            if not close(draw.u1, record["u1"]) or not close(draw.u2, record["u2"]):
                issues.append("seed_uniforms")
            final = draw.chosen
            if stop.get("rate"):
                coin = SC.flip(row["seed"], float(stop["rate"]), support=support, mu=mu,
                               drawn=final, availability=stop.get("availability") or {})
                final = coin.served
                if coin.arm != stop.get("arm") or not close(coin.u, stop.get("u", -1)):
                    issues.append("stop_coin_draw")
            if probe.get("rate"):
                coin = PC.flip(probe["seed"], float(probe["rate"]), probe_ref=probe_ref, mu=mu, drawn=final)
                final = coin.served
                if coin.arm != probe.get("arm") or not close(coin.u, probe.get("u", -1)):
                    issues.append("probe_coin_draw")
            if final != chosen or record.get("drawn_component") != draw.component:
                issues.append("seed_choice")
        return {"status": "discrepant" if issues else "validated", "issues": issues, "checked": checked}
    except (ValueError, TypeError, KeyError, StopIteration, AssertionError, ZeroDivisionError):
        return {"status": "incomplete_or_malformed", "issues": issues, "checked": checked}


def snapshot_reason(receipt, presentation, serve_inputs):
    """Require a captured, versioned target and provenance; never reconstruct a probability."""
    try:
        if receipt.get("scope") != "presentation" or receipt.get("plan_presentation_id") != presentation["id"]:
            return "not_exact_presentation"
        if moment(receipt["created_at"]) > moment(presentation["served_at"]):
            return "issued_after_presentation"
        snapshot = old.decoded(receipt.get("versions_json"), {}).get("snapshot") or {}
        target_block = snapshot.get("target") or {}
        target = PredictionTarget.from_dict(target_block["target"])
        cutoff = snapshot["cutoff"]
        provenance = snapshot["provenance"]
        if not cutoff.get("cutoff") or cutoff.get("absent") or not cutoff.get("source"):
            return "missing_cutoff"
        if cutoff.get("inputs_as_of", {}).get("status") != "exact":
            return "unverified_input_cutoff"
        if moment(receipt["inputs_as_of"]) > moment(receipt["created_at"]):
            return "future_inputs"
        if not provenance.get("fitted_artifact") or not provenance.get("likelihood") or not provenance.get("prior"):
            return "missing_provenance"
        if (target.kind != "item_unassisted_success" or target.resolver_version != AD.SCORE_VERSION
                or target.anchor_id != presentation["id"] or target.anchor_kind != "plan_presentation"
                or target.horizon_kind != "presentation" or target.action_id != presentation["practice_item_id"]
                or not target.event_version.startswith("ad_category:") or target.target_hash() != target_block.get("target_hash")):
            return "target_mismatch"
        hashes = {r["content_hash"] for r in serve_inputs if r.get("plan_presentation_id") == presentation["id"]}
        members = [m for m in target.members if m.kind == "item"]
        if not members or any(m.id != presentation["practice_item_id"] or m.revision not in hashes for m in members):
            return "item_revision_mismatch"
        dist = old.decoded(receipt.get("forecast_json"), {}).get("distribution") or {}
        outcomes = dist["outcomes"]
        if (dist.get("event") != "unassisted_success" or dist.get("event_outcomes") != ["2"]
                or set(outcomes) != {"0", "1", "2"} or any(not 0 <= p <= 1 for p in outcomes.values())
                or not close(sum(outcomes.values()), 1) or not close(outcomes["2"], receipt["p"])):
            return "distribution_mismatch"
    except (KeyError, ValueError, TypeError, AttributeError):
        return "missing_or_malformed_snapshot"
    return None


@ad_entry(read_only=True)
def observation_data(connection, vault, repository, at, salt, checks, grade_times):
    view = material_view(vault, repository)
    events = RP.load_events(connection, vault, repository, view=view)
    snapshot = SimpleNamespace(events=events)
    exposures = ADR._delayed_exposures(connection, snapshot, view=view)
    attempts = {r["id"]: r for r in view.attempts(connection)}
    presentations = view.presentations(connection)
    receipts = {r["id"]: r for r in view.rows(connection, "forecast_receipts", order="created_at, id")}
    inputs = view.rows(connection, "item_serve_inputs", order="served_at, id")
    available = {}
    for aid, attempt in attempts.items():
        available[aid] = max(moment(attempt["created_at"]), moment(attempt.get("received_at") or attempt["created_at"]))
    # Current labels are usable only after their latest recorded grading revision became available.
    for aid, stamp in grade_times.items():
        if aid in available:
            available[aid] = max(available[aid], moment(stamp))
    primary_ids = {r.attempt_id for r in checks if r.status == C.COMPLETED and r.attempt_id}
    labels, cold_ids = [], set()
    for event in events.attempts:
        if not event.eligibility.score.eligible or event.attempt_id not in available:
            continue
        if available[event.attempt_id] > moment(at):
            continue
        cold = DC.classify(DC.Presentation(
            presented_at=event.served_at,
            last_exposure_at=DC.last_before(exposures.get(event.learning_object_id, []), event.served_at),
            correctness=float(event.category == 2)))
        if event.attempt_id in primary_ids or cold.is_outcome:
            cold_ids.add(event.attempt_id)
            labels.append({"attempt": event.attempt_id, "known": available[event.attempt_id], "y": float(event.category == 2)})
    counts, observations, seen = Counter(), [], set()
    candidates = [r for r in AD.score_rows(connection, vault, repository)
                  if r["forecaster"] in ("ad_threshold@subject", "ad_threshold_repeat@subject")]
    for row in sorted(candidates, key=lambda r: (receipts[r["receipt_id"]]["created_at"], r["receipt_id"])):
        receipt = receipts[row["receipt_id"]]
        if not admitted(receipt, at):
            counts["after_cutoff"] += 1
            continue
        aid, pid = row.get("attempt_id"), row.get("plan_presentation_id")
        if row["forecaster"] == "ad_threshold_repeat@subject":
            counts["repeat_receipt_not_in_rule"] += 1
            continue
        if row["status"] != "scored":
            reason = row.get("detail", {}).get("why")
            counts[f"scorer_{row['status']}" + (":" + token(salt, reason) if reason else "")] += 1
            continue
        if aid not in available or available[aid] > moment(at):
            counts["answer_not_available"] += 1
            continue
        if aid not in cold_ids:
            counts["not_independently_cold"] += 1
            continue
        why = snapshot_reason(receipt, presentations.get(pid, {}), inputs)
        if why:
            counts[why] += 1
            continue
        if moment(receipt["created_at"]) >= available[aid]:
            counts["forecast_not_before_answer"] += 1
            continue
        if aid in seen:
            counts["duplicate_attempt"] += 1
            continue
        seen.add(aid)
        subset = "primary" if aid in primary_ids else "secondary"
        counts[subset] += 1
        attempt = attempts[aid]
        observations.append({"attempt": aid, "p": row["p"], "y": row["outcome"], "subset": subset,
                             "issued": moment(receipt["created_at"]), "known": available[aid],
                             "block_time": available[aid], "session": token(salt, attempt.get("session_id") or aid),
                             "version": token(salt, (receipt["algorithm_version"], receipt["forecaster_version"],
                                                       old.decoded(receipt["versions_json"], {}).get("snapshot", {}).get("target", {}).get("target", {}).get("event_version")))})
    # A session never crosses inference blocks even if an answer arrived after midnight.
    session_times = {}
    for row in observations:
        session_times[row["session"]] = min(session_times.get(row["session"], row["known"]), row["known"])
    observations = prequential(observations, labels)
    for row in observations:
        row["block_time"] = session_times[row["session"]]
        row["attempt"] = token(salt, row["attempt"])
    return observations, {"receipts": len(candidates), "disposition": dict(counts), "cold_labels": len(labels),
                          "primary_completed_check_attempts": len(primary_ids),
                          "primary_without_valid_forecast": len(primary_ids - seen),
                          "secondary_cold_attempts": len(cold_ids - primary_ids),
                          "secondary_without_valid_forecast": len(cold_ids - primary_ids - seen),
                          "protected_view_available": view.available,
                          "unscored_attempt_reasons": tally(token(salt, e.reason) for e in events.attempts if not e.eligibility.score.eligible)}, experiment_counts(connection, view, events, available, at)


def half_width(a, b):
    return NormalDist().inv_cdf(.975) * .5 * math.sqrt(1 / a + 1 / b) if a and b else None


def arm_summary(assignments, resolved, left, right):
    a, b = assignments.get(left, 0), assignments.get(right, 0)
    x, y = resolved.get(left, 0), resolved.get(right, 0)
    return {"assignments": dict(assignments), "resolved": dict(resolved),
            "assignment_optimistic_binary_half_width95": half_width(a, b),
            "resolved_optimistic_binary_half_width95": half_width(x, y)}


def experiment_counts(connection, view, events, available, at):
    dose_rows = [r for r in view.dose_rows(connection) if admitted(r, at)]
    # Keep the existing delayed resolver, but give it only outcomes known at the analysis cutoff.
    filtered = replace(events, attempts=[e for e in events.attempts if e.attempt_id in available and available[e.attempt_id] <= moment(at)])
    class CutView:
        def __getattr__(self, name):
            return getattr(view, name)

        def dose_rows(self, _connection):
            return dose_rows
    dose = ADR._offer_outcomes(connection, SimpleNamespace(events=filtered), view=CutView(), delayed_definition=True)
    contrasts = {}
    for variant in ("extra_worked_example", "extra_question"):
        eligible = [r for r in dose.get(variant, []) if r.propensities.get(variant, 0) > 0 and r.propensities.get("none", 0) > 0]
        contrasts[variant] = arm_summary(Counter(r.variant for r in eligible),
                                         Counter(r.variant for r in eligible if r.outcome is not None), variant, "none")
    return {"draws": sum(r["row_kind"] == "draw" for r in dose_rows),
            "assignments": tally(r["chosen_variant"] for r in dose_rows if r["row_kind"] == "draw"),
            "uptake": tally(r["row_kind"] for r in dose_rows if r["row_kind"] != "draw"),
            "contrasts": contrasts,
            "unique_delayed_outcomes": None,
            "probability_validation": probability_summary([validate_dose(r) for r in dose_rows if r["row_kind"] == "draw"])}


def stop_counts(connection, config, traces, at):
    coins = [r for r in A.rows(connection, A.STOP_COIN) if admitted(r, at)]
    responses = SC._decision_stop_responses(connection)
    # The response reader has no cutoff parameter; require its supporting receipt by the cutoff.
    response_ids = {r.get("stop_decision_id") for r in old.rows(connection, "session_receipts") if admitted(r, at)}
    resolved = Counter(r["variant"] for r in coins if r["unit_id"] in responses and r["unit_id"] in response_ids)
    stop = arm_summary(Counter(r["variant"] for r in coins), resolved, SC.OFFER_STOP, SC.PRESENT_NEXT)
    stop["response_endpoint_only"] = True
    stop["pending_response"] = len(coins) - sum(resolved.values())
    sessions = {r["id"]: r for r in old.rows(connection, "sessions")}
    returned = set()
    for sid, session in sessions.items():
        end = session.get("ended_at")
        if end and any(moment(end) < moment(r["started_at"]) <= moment(at) for key, r in sessions.items() if key != sid):
            returned.add(sid)
    ids = {r["unit_id"] for r in coins}
    returns = [r for r in SC.return_rows(connection, gap_minutes=config.router_objective.session_gap_minutes,
                                        lessons=S._lessons_on(config)) if r.session_id in returned and r.decision_id in ids]
    stop["return_endpoint"] = arm_summary(Counter(r["variant"] for r in coins), Counter(r.arm for r in returns),
                                          SC.OFFER_STOP, SC.PRESENT_NEXT)
    stop["return_endpoint"]["unique_sessions"] = len({r.session_id for r in returns})
    stop["return_endpoint"]["pending"] = len(coins) - len(returns)
    windows = S.observed_returns(connection, config, at=at,
                                 rows=[{**r, "trace": old.decoded(r["trace_json"], {})} for r in traces if r["decision_id"] in ids], complete=True)
    stop["closed_windows"] = len(windows)
    stop["complete_window_outcomes"] = tally(r["variant"] for r in coins if r["unit_id"] in windows
                                              and windows[r["unit_id"]].value is not None and not windows[r["unit_id"]].missing)
    stop["window_missing_reasons"] = dict(sum((Counter(r.by_reason) for r in windows.values()), Counter()))
    return stop


def audit(connection, vault, repository, at, salt):
    decisions = [r for r in old.rows(connection, "router_decisions") if admitted(r, at)]
    validations = [validate_decision(r) for r in decisions]
    attempts = [r for r in old.rows(connection, "practice_attempts") if admitted(r, at)]
    traces = [r for r in old.rows(connection, "router_objective_traces") if admitted(r, at)]
    checks = C.resolve(connection, closure=C.Closure.at(at))
    administered = {k: r for k, r in C.administered(connection).items() if moment(r["planned_at"]) <= moment(at)}
    raw_grades = {r["id"]: r for r in old.rows(connection, "raw_grade_events")}
    grade_times = {}
    for grade in old.rows(connection, "grade_interpretations"):
        raw = raw_grades.get(grade["raw_grade_event_id"], {})
        aid = raw.get("attempt_id")
        if aid:
            stamp = max(grade["created_at"], raw["created_at"])
            grade_times[aid] = max(grade_times.get(aid, stamp), stamp)
    observations, obs_counts, dose = observation_data(connection, vault, repository, at, salt, checks, grade_times)
    raw_dose = [r for r in old.rows(connection, "ad_dose_offers") if r["row_kind"] == "draw" and admitted(r, at)]
    dose["raw_draws"] = len(raw_dose)
    dose["withheld_draws"] = len(raw_dose) - dose["draws"]
    experiments = {"dose": dose, "stop_coin": stop_counts(connection, vault.config, traces, at)}
    comparable = [r for r in traces if r.get("llm_status") == S.ANSWERED and r.get("numeric_status") == S.ANSWERED]
    disagreements = sum(any(abs(v) > 1e-6 for v in S._distribution(old.decoded(r["trace_json"], {}))[0].values()) for r in comparable)
    counts = {"decisions": len(decisions),
              "design_version_strata": tally(design_stratum(r, salt) for r in decisions),
              "propensities": tally("unserved" if r.get("propensity_kind") == "not_served" else
                                     "missing" if r.get("propensity") is None or r.get("propensity_kind") not in ("exact", "deterministic")
                                     else r["propensity_kind"] for r in decisions),
              "policy_disagreements": disagreements, "traces": len(traces),
              "policy_comparisons_available": len(comparable),
              "closed_windows": sum(bool(r.get("window_closes_at")) and moment(r["window_closes_at"]) < moment(at) for r in traces),
              "unique_attempts": len({r["id"] for r in attempts}),
              "sessions": len({r["session_id"] for r in attempts if r.get("session_id")}),
              "days": len({moment(r["created_at"]).date() for r in attempts}),
              "unique_check_outcomes": W.unique_assessments((r.assessment_key(), r.assignment_id) for r in checks if r.status == C.COMPLETED),
              "check_assignments": len(checks), "check_administrations": len(administered),
              "check_completions": sum(r.status == C.COMPLETED for r in checks),
              "check_statuses": tally(r.status for r in checks),
              "forecast_eligibility": obs_counts,
              "cached_router_outcomes": len(old.rows(connection, "router_outcomes")),
              "cached_outcomes_used": False,
              "current_grade_forecast_resolution_statuses": tally(resolution["state"] for receipt, resolution in FR.resolved_receipts(vault, include_checks=False) if admitted(receipt, at))}
    raw_receipts = [r for r in old.rows(connection, "forecast_receipts")
                    if r["forecaster"] in ("ad_threshold@subject", "ad_threshold_repeat@subject")]
    counts["forecast_eligibility"]["raw_receipts"] = len(raw_receipts)
    counts["forecast_eligibility"]["withheld_by_material_view"] = len(raw_receipts) - obs_counts["receipts"]
    presentations = [r for r in old.rows(connection, "plan_presentations") if admitted(r, at, "served_at")]
    counts["presentations"] = len(presentations)
    counts["presentations_with_answer"] = len({r["plan_presentation_id"] for r in attempts if r.get("plan_presentation_id")})
    counts["session_receipts"] = len([r for r in old.rows(connection, "session_receipts") if admitted(r, at)])
    counts["sessions_in_ledger"] = len([r for r in old.rows(connection, "sessions") if admitted(r, at, "started_at")])
    exclusions = []
    for row in decisions:
        excluded = old.decoded(row.get("exclusions_json"), [])
        exclusions.extend(token(salt, reason) for reason in exclusion_reasons(excluded))
    counts["candidate_exclusion_reasons"] = tally(exclusions)
    counts["check_completion_rate"] = counts["check_completions"] / len(checks) if checks else None
    probability = {"decisions": len(decisions), "status": tally(v["status"] for v in validations),
                   "discrepancies": tally(issue for v in validations for issue in v["issues"]),
                   "checks_performed": tally(check for v in validations for check in v["checked"]),
                   "assignments": validate_assignments(connection, at)}
    return {"counts": counts, "probability_validation": probability,
            "experiments": experiments}, observations, {token(salt, r["id"]) for r in attempts}


def policy_data(connection, config, at):
    """Only entered after a positive primary validation result, including for a pooled result."""
    decisions = {r["id"]: validate_decision(r)["status"] for r in old.rows(connection, "router_decisions") if admitted(r, at)}
    traces = {r["decision_id"]: r for r in old.rows(connection, "router_objective_traces") if admitted(r, at)}
    scored = S.scores(connection, config, at=at)
    logged = [replace(r, row={**r.row, "trace_json": traces[r.decision_id]["trace_json"],
                              "probability_status": decisions.get(r.decision_id, "missing")})
              for r in TD.logged(connection, config, at=at)]
    return scored, logged


def mixture_precision(scored, logged, block_days, *, stratify=True):
    by_id = {r.decision_id: r for r in logged}
    values, weights_l, weights_q = [], [], []
    supported = total = 0
    reasons = Counter()
    # Shared delayed answers and overlapping windows require blocks at least twice the longest window.
    longest = max(((moment(r.scored.window_closes_at) - moment(r.scored.decided_at)).total_seconds() / 86400 for r in scored), default=0)
    block_days = max(block_days, math.ceil(2 * longest))
    for detail in scored:
        row = by_id.get(detail.scored.decision_id)
        if row is None:
            reasons["no_supported_trace"] += 1
            continue
        if row.row.get("probability_status") != "validated":
            reasons["probability_not_validated"] += 1
            continue
        total += len(row.support)
        supported += sum(row.served_dist.get(ref, 0) > 0 for ref in row.support)
        trace = old.decoded(row.row.get("trace_json"), {})
        d, mu, taken, p = S._distribution(trace)
        # S scores the policy branch conditional on no forced coin override, using the base mixture.
        if p and taken in mu and row.row.get("llm_status") == S.ANSWERED and row.row.get("numeric_status") == S.ANSWERED:
            if row.numeric_choice is not None:
                weights_q.append(float(taken == row.numeric_choice) / p)
            if taken in d:
                weights_l.append((d[taken] + float(taken == row.numeric_choice)) / p)
        if detail.scored.value is not None:
            values.append({"value": detail.scored.value, "block_time": moment(detail.scored.decided_at)})
        elif detail.scored.reason:
            reasons[detail.scored.reason] += 1
    def ess(values):
        return {**stats(values), "ess": sum(values) ** 2 / sum(v * v for v in values) if any(values) else None}
    uncertainty = temporal(values, "value", block_days)
    result = {"closed_windows": len(scored), "resolved_scores": len(values),
            "exclusions": dict(reasons),
            "unique_assessments": W.unique_assessments((aid, r.scored.decision_id) for r in scored for aid in r.assessments),
            "supported_action_fraction": supported / total if total else None,
            "llm_weights": ess(weights_l), "numeric_weights": ess(weights_q),
            "temporal_precision": uncertainty,
            "detectable_effect_80pct": (NormalDist().inv_cdf(.975) + NormalDist().inv_cdf(.8)) * uncertainty["se"] if uncertainty["se"] else None}
    if stratify:
        generators = {r.generator for r in logged if r.decision_id in {s.scored.decision_id for s in scored}}
        result["by_generator"] = {}
        for generator in sorted(generators):
            group = [r for r in logged if r.generator == generator]
            ids = {r.decision_id for r in group}
            result["by_generator"][generator] = mixture_precision([r for r in scored if r.scored.decision_id in ids], group, block_days, stratify=False)
        if len(generators) > 1:
            result["temporal_precision"] = None
            result["detectable_effect_80pct"] = None
    return result


def measure(root, at, salt, scratch, *, policy_only=False):
    from learnloop.db.copies import copy_tree_with_databases
    from learnloop.vault.loader import load_vault
    from learnloop.vault.paths import VaultPaths

    before = shared.database_digests(root)
    try:
        with tempfile.TemporaryDirectory(prefix="offline-readiness-", dir=scratch) as directory:
            copied = Path(directory) / "vault"
            copy_tree_with_databases(root, copied, ignore=lambda _d, names: [n for n in names if
                                     n == ".env" or n.startswith(".env.") or n in ("settings.env", "credentials", ".git")])
            vault = load_vault(copied, load_environment=False)
            repository = Repository.attach(VaultPaths(copied, vault.config).sqlite_path, read_only=True)
            with closing(connect(repository.sqlite_path, read_only=True)) as connection:
                connection.execute("PRAGMA query_only=ON")
                connection.execute("BEGIN")
                return policy_data(connection, vault.config, at) if policy_only else audit(connection, vault, repository, at, salt)
    finally:
        if shared.database_digests(root) != before:
            raise RuntimeError("input databases changed during measurement")


def sum_counts(records):
    """Aggregate count trees only; never average intervals or add probabilities."""
    result = {}
    for record in records:
        for key, value in record.items():
            if isinstance(value, bool):
                result[key] = result.get(key, True) and value
            elif isinstance(value, int):
                result[key] = result.get(key, 0) + value
            elif isinstance(value, dict):
                result[key] = sum_counts([result.get(key, {}), value])
    return result


def pooled_experiments(reports):
    out = sum_counts([r["experiments"] for r in reports])
    out["dose"]["unique_delayed_outcomes"] = None
    for variant, contrast in out["dose"]["contrasts"].items():
        contrast.update(arm_summary(contrast["assignments"], contrast["resolved"], variant, "none"))
    for contrast in (out["stop_coin"], out["stop_coin"]["return_endpoint"]):
        contrast.update(arm_summary(contrast["assignments"], contrast["resolved"], SC.OFFER_STOP, SC.PRESENT_NEXT))
    return out


def run(copies, *, as_of, source_revision, block_days, seed=20261204, scratch_root=None):
    if block_days < 1:
        raise ValueError("block_days must be positive")
    at = moment(as_of).strftime("%Y-%m-%dT%H:%M:%SZ")
    if not source_revision or any(c not in "0123456789abcdef" for c in source_revision) or not 7 <= len(source_revision) <= 40:
        raise ValueError("source_revision must be a git hexadecimal revision")
    roots = [Path(p).resolve() for p in copies]
    if not roots or len(set(roots)) != len(roots):
        raise SystemExit("provide distinct vault copies")
    scratch = Path(scratch_root or tempfile.gettempdir()).resolve()
    for root in roots:
        old.check_copy(root, scratch)
    fingerprints = [hashlib.sha256(json.dumps(sorted(shared.database_digests(r).values())).encode()).hexdigest() for r in roots]
    if len(set(fingerprints)) != len(fingerprints):
        raise SystemExit("duplicate database contents would double-count the pooled sample")
    salt = hashlib.sha256(json.dumps([seed, sorted(fingerprints)]).encode()).digest()
    reports, all_observations, all_scored, all_logged = [], [], [], []
    attempt_keys = set()
    ordered = sorted(zip(roots, fingerprints, strict=True), key=lambda pair: pair[1])
    for root, fingerprint in ordered:
        data, observations, keys = measure(root, at, salt, scratch)
        if attempt_keys & keys:
            raise SystemExit("overlapping attempt histories would double-count the pooled sample")
        attempt_keys.update(keys)
        primary = prediction([r for r in observations if r["subset"] == "primary"], block_days)
        data["prediction"] = {"primary": primary, "secondary": prediction([r for r in observations if r["subset"] == "secondary"], block_days)}
        data["verdict"] = primary["verdict"]
        data["mixture"] = None
        reports.append(data)
        all_observations.extend(observations)
    pooled_primary = prediction([r for r in all_observations if r["subset"] == "primary"], block_days)
    for (root, fingerprint), data in zip(ordered, reports, strict=True):
        if data["verdict"] != "adequate prediction" and pooled_primary["verdict"] != "adequate prediction":
            continue
        scored, logged = measure(root, at, salt, scratch, policy_only=True)
        logged = [replace(r, generator=token(salt, r.generator)) for r in logged]
        if data["verdict"] == "adequate prediction":
            data["mixture"] = mixture_precision(scored, logged, block_days)
        # Namespace every decision so copies cannot collide in the pooled adapters.
        all_scored.extend(replace(r, scored=replace(r.scored, decision_id=token(salt, fingerprint + r.scored.decision_id)),
                                  assessments=tuple(token(salt, fingerprint + a) for a in r.assessments)) for r in scored)
        all_logged.extend(replace(r, decision_id=token(salt, fingerprint + r.decision_id)) for r in logged)
    pooled_counts = sum_counts([r["counts"] for r in reports])
    assigned = pooled_counts["check_assignments"]
    pooled_counts["check_completion_rate"] = pooled_counts["check_completions"] / assigned if assigned else None
    return {"version": VERSION, "seed": seed, "as_of": at, "source_revision": source_revision,
            "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "block_days": block_days, "input_databases_unchanged": True,
            "vaults": reports, "pooled": {"copies": len(reports), "verdict": pooled_primary["verdict"],
                "counts": pooled_counts,
                "probability_validation": sum_counts([r["probability_validation"] for r in reports]),
                "experiments": pooled_experiments(reports),
                "primary": pooled_primary, "secondary": prediction([r for r in all_observations if r["subset"] == "secondary"], block_days),
                "mixture": mixture_precision(all_scored, all_logged, block_days) if pooled_primary["verdict"] == "adequate prediction" else None}}


def summary_lines(report):
    lines = ["# Offline policy readiness v1", "", "| Copy | Decisions | Checks assigned / administered / completed | Primary / secondary n | Verdict |", "|---|---:|---:|---:|---|"]
    for i, row in enumerate(report["vaults"], 1):
        c = row["counts"]
        p = row["prediction"]
        lines.append(f"| {i} | {c['decisions']} | {c['check_assignments']} / {c['check_administrations']} / {c['check_completions']} | {p['primary']['model']['n']} / {p['secondary']['model']['n']} | {row['verdict']} |")
    lines += ["", "| Copy | Primary log-loss gain [95% CI] | Brier gain [95% CI] | Blocks | Probability discrepancies |", "|---|---|---|---:|---:|"]
    for i, row in enumerate(report["vaults"], 1):
        p = row["prediction"]["primary"]
        ll, bs = p["log_loss_difference"], p["brier_difference"]
        lines.append(f"| {i} | {ll['mean']} {ll['ci95']} | {bs['mean']} {bs['ci95']} | {ll['blocks']} | {sum(row['probability_validation']['discrepancies'].values())} |")
    lines += ["", "| Copy / contrast | Arm assignments | Resolved counts | Optimistic binary half-width: assigned / resolved |", "|---|---|---|---|"]
    for name, row in [(str(i), r) for i, r in enumerate(report["vaults"], 1)] + [("pooled", report["pooled"])]:
        contrasts = {**row["experiments"]["dose"]["contrasts"], "stop_return": row["experiments"]["stop_coin"]["return_endpoint"]}
        for kind, contrast in contrasts.items():
            lines.append(f"| {name} / {kind} | {contrast['assignments']} | {contrast['resolved']} | {contrast['assignment_optimistic_binary_half_width95']} / {contrast['resolved_optimistic_binary_half_width95']} |")
    lines += ["", f"Pooled: {report['pooled']['verdict']}; primary n={report['pooled']['primary']['model']['n']}."]
    return lines


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vault_copy", nargs="+", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--as-of", required=True)
    parser.add_argument("--source-revision", required=True)
    parser.add_argument("--block-days", type=int, required=True)
    parser.add_argument("--seed", type=int, default=20261204)
    parser.add_argument("--scratch", type=Path)
    args = parser.parse_args(argv)
    shared.check_private_output(args.out, inputs=args.vault_copy)
    report = run(args.vault_copy, as_of=args.as_of, source_revision=args.source_revision,
                 block_days=args.block_days, seed=args.seed, scratch_root=args.scratch)
    shared.write_private_output(args.out, json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + "\n", inputs=args.vault_copy)
    print("\n".join(summary_lines(report)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
