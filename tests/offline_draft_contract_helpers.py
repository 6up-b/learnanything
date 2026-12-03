"""One offline probe draft through the real scratch database and spend meter."""
from learnloop.ai.spend import SpendCaps
from learnloop.ai.review_spend import ReviewSpend
from learnloop.diagnosis.offline_review import probes as P
from learnloop.diagnosis.offline_review.runner import ReviewClients, ReviewOptions, ReviewRun, REVIEW_RECEIPT_OWNER_KIND
from tests.diagnosis_split_helpers import build_diagnosis_vault, seed_history


def draft_case(root, client, *, retries=1):
    paths = build_diagnosis_vault(root / "vault")
    vault, _repo = seed_history(paths)
    spend = ReviewSpend(SpendCaps(max_calls=3, max_retries=retries, max_total_tokens=10**7, max_estimated_usd=10),
                        price_per_million=1.0)
    spend.register("diagnosis_generator", client)
    run = ReviewRun(vault, root / "run", ReviewOptions(), ReviewClients(generator=client), spend)
    run.open(paths.sqlite_path)
    spend.collector.sink = lambda action, event: run.repository.record_model_event(
        action, event, owner_kind=REVIEW_RECEIPT_OWNER_KIND, owner_id=run.run_id)
    item = next(iter(vault.practice_items.values()))
    run.contract_item = item

    def draft(previous=None):
        with spend.collector.observing():
            return run._draft("valid_alternative", item, previous, P.ValidAlternativeDraft,
                              "diagnosis_valid_alternative", lambda: P.valid_alternative_prompt(vault, item),
                              P.request_valid_alternative, 1.0)
    return run, draft
