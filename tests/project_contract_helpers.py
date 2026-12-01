"""Synthetic captured project and instruction-ignoring, receipted answers."""

import json
from dataclasses import replace

from learnloop.ai.execution import model_call, report_call_usage
from learnloop.ai.spend import SpendCaps
from learnloop.config import LearnLoopConfig
from learnloop.ingest.hashing import asset_hash
from learnloop.ingest.originals import store_original_bytes
from learnloop.projects.ai_contracts import (
    ClosedBookAnswer, ClosedBookAnswers, ProbeCandidate, ProbeCandidates,
    ProbeCitation, ProbeGrade, ProbeGrades,
)
from learnloop.projects.ai_runtime import PaidCalls
from learnloop.projects.capture import BUNDLE_FORMAT
from learnloop.projects.experiment_store import ProjectStore
from learnloop.projects.probes import generate_probes
from tests.generated_content_helpers import AnswerSequence
from tests.project_support import clock_at, fake_resolver


class ProjectSequence(AnswerSequence):
    def complete(self, request):
        with model_call(self, purpose="chat_request", prompt=request.prompt):
            self.requests.append(request)
            answer = self.answers.pop(0)
            report_call_usage({"input_tokens": self.input_tokens, "output_tokens": 20})
            if self.after_send:
                self.after_send()
            if isinstance(answer, BaseException):
                raise answer
            return request.result_model.model_validate_json(answer.model_dump_json())


def candidates():
    return ProbeCandidates(candidates=[ProbeCandidate(
        kind="what_does", question="What does transform return?",
        reference_answer="The input doubled.",
        citations=[ProbeCitation(source="file", path="model.py", line_start=1,
                                 line_end=1, quote="return x * 2")],
    )])


def answers():
    return ClosedBookAnswers(answers=[ClosedBookAnswer(id="q0", answer="I cannot know without the code.")])


def grades():
    return ProbeGrades(grades=[ProbeGrade(id="q0", verdict="incorrect", score=0, feedback="")])


def captured_project(root):
    """No git or external repository: insert an already-captured synthetic diff."""
    config = LearnLoopConfig()
    config.project.candidates_per_diff = 1
    config.project.probes_per_diff = 1
    store = ProjectStore.for_vault(root)
    now = "2026-10-01T12:00:00Z"
    bundle = {"format": BUNDLE_FORMAT, "commit_message": "Double the input", "files": [{
        "path": "model.py", "status": "M", "diff": "@@ -1 +1 @@\n-return x\n+return x * 2",
        "excerpts": [{"start_line": 1, "lines": ["return x * 2"]}],
    }]}
    raw = json.dumps(bundle).encode()
    digest = asset_hash(raw)
    store_original_bytes(root, digest, raw)
    store.enroll_repo({"id": "repo", "path": "synthetic-repo", "name": "Synthetic",
                       "enrolled_at": now, "capture_since": now, "context_scope": "diff",
                       "secret_pattern_version": "test"})
    diff, _ = store.insert_diff({
        "id": "diff", "repo_id": "repo", "snapshot_kind": "commit", "head_sha": "synthetic",
        "bundle_hash": digest, "files_json": "[]", "files_touched": 1, "lines_added": 1,
        "lines_removed": 1, "skipped_files_json": "[]", "agent": "unknown",
        "agent_source": "self_report", "capture_timing": "post_commit", "capture_source": "sweep",
        "capture_trigger": "test", "commit_message": bundle["commit_message"], "captured_at": now,
        "redaction_count": 0, "redactions_json": "[]", "token_estimate": 10, "truncated": 0,
        "selection_seed": 1, "probe_status": "pending", "secret_pattern_version": "test",
    })
    return root, config, store, diff


def paid_routes(store, fake, *, subscription=False, cancelled=None, **caps):
    paid = PaidCalls(store, caps=SpendCaps(**{
        "max_candidates": 1, "max_calls": 10, "max_retries": 3,
        "max_total_tokens": 1_000_000, "max_estimated_usd": 10, **caps,
    }), run_id="contracts", price_per_million=1, cancelled=cancelled)
    resolver = fake_resolver(fake, subscription=subscription)
    routes = {role: replace(resolver(None, None, role), output_tokens=100)
              for role in ("authoring", "closed_book", "grading")}
    return paid, routes


def generate(captured, fake, **caps):
    root, config, store, diff = captured
    paid, routes = paid_routes(store, fake, **caps)
    report = generate_probes(store, root, config, paid, routes, [diff], clock=clock_at(0))
    return report, paid


def roots(store):
    return [row for row in store.receipts() if row["parent_call_id"] is None]
