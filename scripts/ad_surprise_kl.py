"""Offline AD observation-KL measurement on backup-API vault copies; no product writes."""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import math
import tempfile
import tomllib
from collections import Counter, defaultdict
from contextlib import closing
from copy import deepcopy
from dataclasses import replace
from pathlib import Path

import numpy as np

try:
    import owner_copy_io as shared
except ModuleNotFoundError:
    from scripts import owner_copy_io as shared

SCORES = ("stored_surprise", "kl_post_prior", "kl_prior_post", "kl_variance_normalised", "surprisal")
RESAMPLES = 2000
CAVEAT = (
    "Labels exist primarily where the old gate fired: separation is measured on a censored sample, "
    "not all misses. Manual/async diagnosis can also supply labels. LU and unresolved diagnoses are "
    "never negatives. Unlabelled top-k selections have unknown yield; observed confirmed-cause counts "
    "are lower bounds, not counterfactual policy value. Bootstrap intervals resample attempts and "
    "ignore within-learner dependence. Current stored projections may differ from historical gate inputs."
)
DEFINITIONS = {
    "posterior": "Joint (H, eta): subject-view hyperparameter grid H and its Gaussian item-conditioned "
    "latent eta, the projection used by AD's forecast (subject, capability, facets/cells, features, "
    "signals, loadings and fixed attempt warmth). UpdateRecord gives moments after coordinate creation "
    "and drift, immediately before/after the observation, before practice learning. Rank-one updates "
    "make this joint KL equal to the full bank's observation KL. It is NOT marginal-mixture KL.",
    "kl": "KL(P||Q) = sum_h wP log(wP/wQ) + sum_h wP/2 * "
    "[log(vQ/vP) + (vP + (mP-mQ)^2)/vQ - 1]. Both directions, nats.",
    "normalised": "KL(post||prior) / max(Var_prior(eta), 1e-12), including between-grid variance; "
    "an exploratory scale adjustment, not a KL and not invariant to latent units.",
    "surprisal": "-log P(Y=2) for unassisted success, else -log(1-P(Y=2)), using the "
    "subject forecast BEFORE the attempt (the four-way prefix convention, before attempt drift). "
    "Outcome is AD's category when available; otherwise correctness>=0.8 with no hints/priming "
    "on independent_attempt, diagnostic_probe or exam_attempt. Other excluded outcomes are unavailable.",
    "miss": "practice_attempts.correctness < 0.8 and not NULL; includes partial scores and assisted misses.",
    "L1": "A causal_hypotheses version for this attempt has evidence_json.learner_confirmation "
    "naming a later causal_attribution_reports believed_candidate report for this attempt; or the latest "
    "hypothesis_marks row per (attempt, hypothesis_key) is my_gap on a concrete hypothesis; or latest "
    "diagnosis_adjudications is correct, non-abstaining, later than the attempt, with a stored hypothesis. "
    "Learner confirmation is an imperfect sensor; validated alone is not confirmation.",
    "L2": "A remediation episode or consumed cold_retry task links this attempt (direct task source or "
    "diagnosis case_ref -> causal_hypotheses.attempt_id) to a later cold success on the same LO. "
    "Require causal_cold_verifications.success=1 on that cold attempt and either matching source or "
    "hypothesis reference, different surface families, an unprimed/no-hint independent/probe/exam "
    "attempt with correctness>=0.8, after episode/task creation and task not_before. Legacy completed "
    "episodes without a cold-verification receipt remain unresolved, not successful repairs.",
    "L0": "Latest live attempt_diagnoses run completed with a parseable proposal explicitly containing "
    "empty event_diagnoses, repair_suggestions, pattern_claims, prerequisite_gap_hypotheses; no stored "
    "causal hypothesis, repair episode/task or positive label. Abstentions alone may be present. "
    "This means no actionable finding, not proof that no cause existed.",
    "LU": "No live diagnosis execution (completed/failed/validation_rejected), hypothesis or repair "
    "evidence; skipped jobs and shadow runs do not count. Positive labels take precedence. "
    "Other misses are LX (unresolved/failed/nonempty/legacy diagnosis), excluded from discrimination.",
    "gate": "attempt_surprise.gate_diagnostics_json.outcome queued or need_recorded = fired; "
    "suppressed or not_triggered = not fired; absent/unrecognised = unknown. This follow-up gate is "
    "not identical to asynchronous diagnosis execution. No threshold reconstruction is called history.",
    "budget": "Observed recorded firing rate, fired/(fired+not-fired), on this copy. "
    "Top-k uses the common-score, known-gate miss cohort and rounds rate*N half up. "
    "Overlap is versus stored-surprise top-k and the recorded fired set; yield counts observed L1-or-L2. "
    "All ties break by internal salted attempt hash; score metrics handle ties without ordering bias.",
    "privacy": "Only aggregates are exported. Attempt/item identifiers exist only as internal HMAC-SHA256 "
    "tokens. Run salt is SHA256(seed plus sorted input database digests), omitted from output: fixed "
    "copies and seed reproduce results; changing seed changes tokens. This is pseudonymisation, not secrecy.",
}


def gaussian_kl(mp, vp, mq, vq):
    vp, vq = np.maximum(vp, 1e-12), np.maximum(vq, 1e-12)
    return np.maximum(0.0, 0.5 * (np.log(vq / vp) + (vp + (mp - mq) ** 2) / vq - 1))


def joint_kl(wp, mp, vp, wq, mq, vq):
    mask = wp > 0
    if np.any(wq[mask] <= 0):
        raise ValueError("posterior grid support vanished; cannot report finite KL")
    return max(0.0, float(np.sum(wp[mask] * np.log(wp[mask] / wq[mask]))
                          + np.dot(wp, gaussian_kl(mp, vp, mq, vq))))


def ad_scores(events, settings):
    """Replay prefixes with production RP.run; apply each observation with RP.update_attempt."""
    from learnloop.adaptive_difficulty import replay as rp
    from learnloop.adaptive_difficulty.predict import mixture_weights, predict

    stream = events.ordered()
    out = {}
    cached = None
    last_change = 0
    try:
        for index, (kind, event) in enumerate(stream):
            if kind == "attempt":
                values = dict.fromkeys(SCORES[1:])
                values.update(p_success=None, category=event.category, updated=False, prior_variance=None)
                if event.spec is not None:
                    if cached is None or cached[0] != last_change:
                        prefix = stream[:last_change]
                        sub = replace(events, attempts=[e for k, e in prefix if k == "attempt"],
                                      claims=[e for k, e in prefix if k == "claim"],
                                      opportunities=[e for k, e in prefix if k == "opportunity"])
                        cached = (last_change, rp.run(sub, settings, trace=False).subject)
                    view = deepcopy(cached[1])
                    view.bank.structure.now = event.at
                    values["p_success"] = float(predict(view, event.spec, warmth=event.warmth).p_bar)
                    prior_w = mixture_weights(view).copy()
                    record = rp.update_attempt(view, event, settings, trace=False).observation
                    if record is None:
                        values.update(kl_post_prior=0.0, kl_prior_post=0.0, kl_variance_normalised=0.0)
                    elif not record.rank_one:
                        raise ValueError("joint rating/timing updates are unsupported")
                    else:
                        post_w = mixture_weights(view)
                        m0, v0, m1, v1 = (record.prior_mean, record.prior_var,
                                          record.post_mean, record.post_var)
                        forward = joint_kl(post_w, m1, v1, prior_w, m0, v0)
                        reverse = joint_kl(prior_w, m0, v0, post_w, m1, v1)
                        variance = float(np.dot(prior_w, v0 + m0 ** 2) - np.dot(prior_w, m0) ** 2)
                        values.update(kl_post_prior=forward, kl_prior_post=reverse,
                                      kl_variance_normalised=forward / max(variance, 1e-12),
                                      prior_variance=variance, updated=True)
                out[event.attempt_id] = values
            if shared.changes_state(kind, event):
                last_change = index + 1
    finally:
        events.structure.now = math.inf
    return out


def decoded(value, default=None):
    try:
        return json.loads(value) if value else default
    except (ValueError, TypeError):
        return default


def rows(connection, table):
    if not shared.has_table(connection, table):
        return []
    return [dict(row) for row in connection.execute(f'SELECT * FROM "{table}"')]


def later(a, b):
    from learnloop.clock import parse_utc

    left, right = parse_utc(str(a or "")), parse_utc(str(b or ""))
    return left is not None and right is not None and left > right


def latest(records, key):
    result = {}
    for row in sorted(records, key=lambda r: (r.get("created_at", ""), r["id"])):
        result[key(row)] = row
    return result


def cold_success(attempt):
    return (attempt.get("correctness") is not None and attempt["correctness"] >= 0.8
            and not attempt.get("primed") and not attempt.get("hints_used")
            and attempt.get("attempt_type") in ("independent_attempt", "diagnostic_probe", "exam_attempt"))


def outcome_labels(connection):
    """Return private in-memory labels keyed by attempts; never serialize source records."""
    attempts = {r["id"]: r for r in rows(connection, "practice_attempts")}
    hypotheses = rows(connection, "causal_hypotheses")
    by_hypothesis = {r["id"]: r for r in hypotheses}
    by_attempt = defaultdict(list)
    for h in hypotheses:
        by_attempt[h["attempt_id"]].append(h)
    reports = {r["id"]: r for r in rows(connection, "causal_attribution_reports")}
    confirmations = defaultdict(set)
    for h in hypotheses:
        evidence = decoded(h.get("evidence_json"), {})
        confirmation = evidence.get("learner_confirmation", {}) if isinstance(evidence, dict) else {}
        report = reports.get(confirmation.get("report_id"), {})
        a = attempts.get(h["attempt_id"], {})
        if (report.get("response") == "believed_candidate" and report.get("attempt_id") == h["attempt_id"]
                and later(report.get("created_at"), a.get("created_at"))):
            confirmations[h["attempt_id"]].add("learner_report")
    marks = latest(rows(connection, "hypothesis_marks"),
                   lambda r: (r["attempt_id"], r.get("hypothesis_key") or r.get("hypothesis_version_id")))
    for mark in marks.values():
        h = by_hypothesis.get(mark.get("hypothesis_version_id"), {})
        if (mark["mark"] == "my_gap" and h.get("attempt_id") == mark["attempt_id"]
                and later(mark["created_at"], attempts.get(mark["attempt_id"], {}).get("created_at"))):
            confirmations[mark["attempt_id"]].add("learner_mark")
    adjudications = latest(rows(connection, "diagnosis_adjudications"), lambda r: r["attempt_id"])
    for aid, adjudication in adjudications.items():
        if (adjudication["verdict"] == "correct" and not adjudication["system_abstained"] and by_attempt[aid]
                and later(adjudication["created_at"], attempts.get(aid, {}).get("created_at"))):
            confirmations[aid].add("adjudication")

    episodes = {r["id"]: r for r in rows(connection, "remediation_episodes")}
    tasks = rows(connection, "followup_tasks")
    verifications = {r["cold_attempt_id"]: r for r in rows(connection, "causal_cold_verifications")}
    repairs = set()
    repaired = set()
    cold_tasks = [t for t in tasks if t["kind"] == "cold_retry"]
    tasked_episodes = {t.get("remediation_episode_id") for t in cold_tasks}
    # An episode-only shortcut would bypass the task's consumption and not-before checks.
    chains = [(e, None) for e in episodes.values() if e["id"] not in tasked_episodes]
    chains += [(episodes.get(t.get("remediation_episode_id"), {}), t) for t in cold_tasks]
    for episode, task in chains:
        link = task or episode
        origin_ids = set()
        if task and task.get("source_attempt_id"):
            origin_ids.add(task["source_attempt_id"])
        for source in (episode, link):
            if source.get("case_kind") == "diagnosis":
                h = by_hypothesis.get(source.get("case_ref"), {})
                if h.get("attempt_id"):
                    origin_ids.add(h["attempt_id"])
        repairs.update(origin_ids)
        cold_id = (task.get("consumed_attempt_id") if task else episode.get("cold_attempt_id"))
        cold = attempts.get(cold_id, {})
        verification = verifications.get(cold_id, {})
        if not verification.get("success") or not cold_success(cold):
            continue
        if task and task.get("status") != "consumed":
            continue
        if not later(cold.get("created_at"), link.get("created_at")):
            continue
        if task and later(task.get("not_before"), cold.get("created_at")):
            continue
        if verification["source_surface_family"] == verification["cold_surface_family"]:
            continue
        verified_hypotheses = decoded(verification.get("hypothesis_ids_json"), [])
        verified_origins = {by_hypothesis[h]["attempt_id"] for h in verified_hypotheses if h in by_hypothesis}
        verified_origins.add(verification.get("source_attempt_id"))
        for aid in origin_ids & verified_origins:
            original = attempts.get(aid, {})
            if (original.get("learning_object_id") == cold.get("learning_object_id")
                    and later(cold.get("created_at"), original.get("created_at"))):
                repaired.add(aid)

    diagnoses = latest([r for r in rows(connection, "attempt_diagnoses") if r["mode"] == "live"],
                       lambda r: r["attempt_id"])
    executed = {r["attempt_id"] for r in rows(connection, "attempt_diagnoses")
                if r["mode"] == "live" and r["status"] in ("completed", "failed", "validation_rejected")}
    result = {}
    empty_fields = ("event_diagnoses", "repair_suggestions", "pattern_claims", "prerequisite_gap_hypotheses")
    for aid in attempts:
        l1, l2 = bool(confirmations[aid]), aid in repaired
        diagnosis = diagnoses.get(aid, {})
        proposal = decoded(diagnosis.get("proposal_json"))
        ran = aid in executed or bool(by_attempt[aid]) or aid in repairs or l1 or l2
        empty = (diagnosis.get("status") == "completed" and isinstance(proposal, dict)
                 and all(proposal.get(k) == [] for k in empty_fields)
                 and not by_attempt[aid] and aid not in repairs)
        label = "L1+L2" if l1 and l2 else "L1" if l1 else "L2" if l2 else "L0" if empty else "LX" if ran else "LU"
        result[aid] = {"label": label, "positive": l1 or l2, "diagnosis_ran": ran,
                       "confirmation_channels": sorted(confirmations[aid])}
    return result


def gate_fired(surprise):
    gate = decoded(surprise.get("gate_diagnostics_json"), {})
    outcome = gate.get("outcome") if isinstance(gate, dict) else None
    if outcome in ("queued", "need_recorded"):
        return True
    if outcome in ("suppressed", "not_triggered"):
        return False
    return None


def distribution(values):
    array = np.asarray([v for v in values if v is not None], dtype=float)
    if not len(array):
        return {"n": 0}
    return {"n": len(array), "mean": float(array.mean()), "min": float(array.min()),
            "p10": float(np.quantile(array, .1)), "median": float(np.median(array)),
            "p90": float(np.quantile(array, .9)), "max": float(array.max())}


def ranks(values):
    values = np.asarray(values)
    order = np.argsort(values, kind="stable")
    result = np.empty(len(values), dtype=float)
    start = 0
    while start < len(values):
        end = start + 1
        while end < len(values) and values[order[end]] == values[order[start]]:
            end += 1
        result[order[start:end]] = (start + end - 1) / 2 + 1
        start = end
    return result


def metrics(y, scores):
    y, scores = np.asarray(y, dtype=int), np.asarray(scores, dtype=float)
    positive, negative = int(y.sum()), int(len(y) - y.sum())
    if not positive or not negative:
        return {"auroc": None, "average_precision": None}
    auc = (ranks(scores)[y == 1].sum() - positive * (positive + 1) / 2) / (positive * negative)
    order = np.argsort(-scores, kind="stable")
    sorted_y, sorted_s = y[order], scores[order]
    ends = np.r_[np.flatnonzero(np.diff(sorted_s)) + 1, len(y)]
    tp = np.cumsum(sorted_y)[ends - 1]
    ap = np.sum(np.diff(np.r_[0, tp]) / positive * tp / ends)
    return {"auroc": float(auc), "average_precision": float(ap)}


def performance(cohort, seed):
    y = np.array([r["positive"] for r in cohort], dtype=int)
    arrays = {name: np.array([r[name] for r in cohort], dtype=float) for name in SCORES}
    point = {name: metrics(y, array) for name, array in arrays.items()}
    draws = {name: {metric: [] for metric in point[name]} for name in SCORES}
    rng = np.random.default_rng(seed)
    if len(y) and 0 < y.sum() < len(y):
        for _ in range(RESAMPLES):
            sample = rng.integers(0, len(y), len(y))
            if not 0 < y[sample].sum() < len(sample):
                continue
            for name, array in arrays.items():
                for metric, value in metrics(y[sample], array[sample]).items():
                    draws[name][metric].append(value)
    out = {}
    for name in SCORES:
        out[name] = {}
        for metric, estimate in point[name].items():
            samples = draws[name][metric]
            base = draws["stored_surprise"][metric]
            delta = np.asarray(samples) - np.asarray(base)
            out[name][metric] = {"estimate": estimate, "ci95": np.quantile(samples, [.025, .975]).tolist()
                                if samples else None, "valid_resamples": len(samples),
                                "delta_vs_stored": None if estimate is None else estimate - point["stored_surprise"][metric],
                                "delta_ci95": np.quantile(delta, [.025, .975]).tolist() if samples else None}
    return out


def summarize(attempts, seed):
    misses = [r for r in attempts if r["miss"]]
    labelled = [r for r in misses if r["positive"] or r["label"] == "L0"]
    common = [r for r in labelled if all(r.get(s) is not None for s in SCORES)]
    counts = Counter(r["label"] for r in misses)
    gate_counts = {key: sum(r["gate_fired"] is value for r in misses)
                   for key, value in (("sent", True), ("not_sent", False), ("unknown", None))}
    known = gate_counts["sent"] + gate_counts["not_sent"]
    rate = gate_counts["sent"] / known if known else None
    eligible = [r for r in misses if r["gate_fired"] is not None and all(r.get(s) is not None for s in SCORES)]
    k = math.floor(rate * len(eligible) + .5) if rate is not None else 0
    top = {s: sorted(eligible, key=lambda r: (-r[s], r["attempt_hash"]))[:k] for s in SCORES}
    baseline = {r["attempt_hash"] for r in top["stored_surprise"]}
    sent = {r["attempt_hash"] for r in eligible if r["gate_fired"]}
    overlaps = {s: {"selected": len(rs), "overlap_with_stored_top_k": len(baseline & {r["attempt_hash"] for r in rs}),
                    "overlap_with_recorded_sent": len(sent & {r["attempt_hash"] for r in rs}),
                    "confirmed_cause_misses": sum(r["positive"] for r in rs),
                    "negative_L0": sum(r["label"] == "L0" for r in rs),
                    "unlabelled_LU_or_LX": sum(r["label"] in ("LU", "LX") for r in rs)} for s, rs in top.items()}
    correlations = {}
    for i, first in enumerate(SCORES):
        for second in SCORES[i + 1:]:
            paired = [r for r in misses if r.get(first) is not None and r.get(second) is not None]
            a, b = ranks([r[first] for r in paired]), ranks([r[second] for r in paired])
            rho = float(np.corrcoef(a, b)[0, 1]) if len(a) > 1 and np.std(a) > 0 and np.std(b) > 0 else None
            correlations[f"{first}__{second}"] = {"n": len(paired), "spearman": rho}
    return {
        "attempts": len(attempts), "misses": len(misses),
        "labels": {label: counts[label] for label in ("L1", "L2", "L1+L2", "L0", "LU", "LX")},
        "L1_inclusive": counts["L1"] + counts["L1+L2"], "L2_inclusive": counts["L2"] + counts["L1+L2"],
        "confirmation_channels": dict(Counter(c for r in misses for c in r["confirmation_channels"])),
        "labelled": len(labelled), "common_score_labelled": len(common),
        "common_positive": sum(r["positive"] for r in common),
        "missing_scores_on_misses": {s: sum(r.get(s) is None for r in misses) for s in SCORES},
        "ad_observations": sum(r["updated"] for r in attempts),
        "metrics_common_cohort": performance(common, seed), "rank_correlations_all_misses": correlations,
        "gate": {**gate_counts, "recorded_firing_rate": rate,
                 "diagnosis_ran_but_not_recorded_sent": sum(r["diagnosis_ran"] and r["gate_fired"] is not True for r in misses)},
        "top_k": {"budget": k, "eligible_misses": len(eligible), "scores": overlaps},
        "ad_kl_by_old_gate": {key: {s: distribution(r.get(s) for r in misses if r["gate_fired"] is value)
                                   for s in SCORES[1:4]}
                              for key, value in (("sent", True), ("not_sent", False), ("unknown", None))},
    }


def check_copy(root, scratch_root=None):
    shared.refuse_live_vault(root)
    # HOME is deliberately replaced by the wrapper; directory components still identify forbidden roots.
    if {"learnloop-vaults", "learnloop-retired"} & set(root.parts):
        raise SystemExit("refusing a live vault directory; use a backup-API copy")
    if not root.is_dir():
        raise SystemExit("input must be an existing backup-API copy")
    if scratch_root is not None and Path(scratch_root).resolve().is_relative_to(root):
        raise SystemExit("scratch must be outside the input copy")
    if any(p.is_symlink() for p in root.rglob("*")):
        raise SystemExit("input copy must not contain symlinks")
    with (root / "learnloop.toml").open("rb") as handle:
        config = tomllib.load(handle)
    database = Path(config.get("storage", {}).get("sqlite_path", "state.sqlite"))
    if database.is_absolute() or ".." in database.parts or database.suffix != ".sqlite":
        raise SystemExit("copy database must be a relative .sqlite path inside the copy")


def measure_copy(root, salt, scratch_root=None):
    from learnloop.db.connection import connect
    from learnloop.db.copies import copy_tree_with_databases
    from learnloop.db.repositories import Repository
    from learnloop.vault.loader import load_vault
    from learnloop.vault.paths import VaultPaths

    before = shared.database_digests(root)
    try:
        with tempfile.TemporaryDirectory(prefix="ad-surprise-kl-", dir=scratch_root) as scratch:
            copy = Path(scratch) / "vault"
            copy_tree_with_databases(root, copy, ignore=lambda _d, names: [n for n in names
                                     if n == ".env" or n.startswith(".env.") or n == "settings.env"])
            vault = load_vault(copy, load_environment=False)
            repository = Repository.attach(VaultPaths(copy, vault.config).sqlite_path, read_only=True)
            events, settings = shared.load_ad_events(vault, repository)
            scores = ad_scores(events, settings)
            with closing(connect(repository.sqlite_path, read_only=True)) as connection:
                labels = outcome_labels(connection)
                surprise = {r["attempt_id"]: r for r in rows(connection, "attempt_surprise")}
                attempts = sorted(rows(connection, "practice_attempts"), key=lambda r: (r["created_at"], r["id"]))
            result = []
            for attempt in attempts:
                aid = attempt["id"]
                entry = scores.get(aid, {**dict.fromkeys(SCORES[1:]), "updated": False})
                entry = dict(entry)
                p, category = entry.pop("p_success", None), entry.pop("category", None)
                if p is not None:
                    y = (category == 2) if category is not None else (
                        cold_success(attempt) if attempt.get("correctness") is not None
                        and attempt.get("attempt_type") in ("independent_attempt", "diagnostic_probe", "exam_attempt") else None)
                    if y is not None:
                        entry["surprisal"] = -math.log(max(p if y else 1 - p, 1e-12))
                stored = surprise.get(aid, {})
                token = lambda kind, value: hmac.new(salt, f"{kind}:{value}".encode(), hashlib.sha256).hexdigest()
                result.append({**entry, **labels[aid], "attempt_hash": token("attempt", aid),
                               "item_hash": token("item", attempt["practice_item_id"]),
                               "stored_surprise": stored.get("bayesian_surprise"), "gate_fired": gate_fired(stored),
                               "miss": attempt["correctness"] is not None and attempt["correctness"] < .8})
            return result
    finally:
        if shared.database_digests(root) != before:
            raise RuntimeError("input databases changed during measurement")


def run(copies, *, seed=20261204, scratch_root=None):
    roots = [Path(root).resolve() for root in copies]
    if not roots or len(set(roots)) != len(roots):
        raise SystemExit("provide distinct vault copies")
    effective_scratch = Path(scratch_root or tempfile.gettempdir()).resolve()
    for root in roots:
        check_copy(root, effective_scratch)
    fingerprints = [hashlib.sha256(json.dumps(sorted(shared.database_digests(r).values())).encode()).hexdigest()
                    for r in roots]
    if len(set(fingerprints)) != len(fingerprints):
        raise SystemExit("duplicate database contents would double-count the pooled sample")
    salt = hashlib.sha256(json.dumps([seed, sorted(fingerprints)]).encode()).digest()
    cohorts = [measure_copy(r, hmac.new(salt, f.encode(), hashlib.sha256).digest(), effective_scratch)
               for r, f in zip(roots, fingerprints, strict=True)]
    return {"version": "ad_surprise_kl_v1", "seed": seed, "bootstrap_resamples": RESAMPLES,
            "input_databases_unchanged": True, "definitions": DEFINITIONS, "selection_bias_caveat": CAVEAT,
            "vaults": [summarize(c, seed) for c in cohorts],
            "pooled": summarize([r for c in cohorts for r in c], seed)}


def summary_lines(report):
    lines = ["# AD-native surprise: offline measurement", "", report["selection_bias_caveat"], ""]
    for name, data in [(f"Vault {i + 1}", v) for i, v in enumerate(report["vaults"])] + [("Pooled", report["pooled"])]:
        lines += [f"## {name}", "", f"Misses: {data['misses']}; labels: {data['labels']}; "
                  f"common labelled cohort: {data['common_score_labelled']}.",
                  f"Old gate: {data['gate']}. Same-budget k={data['top_k']['budget']}.", "",
                  "| Score | AUROC [95% CI] | AP [95% CI] | Observed causes in top-k |",
                  "|---|---|---|---|"]
        for score, stats in data["metrics_common_cohort"].items():
            auc, ap = stats["auroc"], stats["average_precision"]
            causes = data["top_k"]["scores"][score]["confirmed_cause_misses"]
            lines.append(f"| {score} | {auc['estimate']} {auc['ci95']} | {ap['estimate']} {ap['ci95']} | {causes} |")
        for group, stats in data["ad_kl_by_old_gate"].items():
            lines.append(f"AD KL(post||prior), {group}: {stats['kl_post_prior']}")
        lines.append("")
    lines.append("Input database hashes matched before/after. No learner text or identifiers exported.")
    return lines


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vault_copy", type=Path, nargs="+")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=20261204)
    parser.add_argument("--scratch", type=Path)
    args = parser.parse_args(argv)
    shared.check_private_output(args.out, inputs=args.vault_copy)
    report = run(args.vault_copy, seed=args.seed, scratch_root=args.scratch)
    shared.write_private_output(args.out, json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + "\n",
                              inputs=args.vault_copy)
    print("\n".join(summary_lines(report)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
