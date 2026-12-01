"""Real comparison/check services with instruction-ignoring parsed answers."""

from learnloop.db.repositories import Repository
from learnloop.hints.workbench import WorkbenchStep
from learnloop.source_retrieval import compare as SC
from learnloop.source_retrieval.policy import CallerContext
from learnloop.workbench import check as WC
from tests.generated_content_helpers import AnswerSequence
from tests.source_service_fakes import FakeServiceLLM, build_textbook_vault, loaded
from tests.structured_ai import _request_context
from tests.workbench_help_fakes import ITEM, STEP_1, STEP_2, open_problem, sidecar, step_check


class ComparisonSequence(AnswerSequence):
    def complete(self, request):
        if self.answers[0] == "good":
            context = _request_context(request.prompt, request.purpose)
            builder = getattr(FakeServiceLLM(), "_" + request.result_model.__name__)
            self.answers[0] = builder(request, context)
        return super().complete(request)


def comparison_case(root, by_point=False, *, requested_perspectives=()):
    paths, repository, _ = build_textbook_vault(root)
    vault = loaded(paths)
    vault.config.source_service.llm_price_per_million = 1.0
    empty = SC.SourceComparisonV2(points=[]) if by_point else SC.SourceComparison(
        contributions=[], relations=[], missing_perspectives=[])

    def run(client):
        return SC.compare_sources(
            vault, repository, "why does the determinant change sign when two rows are swapped",
            caller=CallerContext(kind="reader"), client=client, verify_client=FakeServiceLLM(),
            by_point=by_point, requested_perspectives=requested_perspectives)

    return vault, repository, empty, run


def check_case(root):
    paths, ctx, _ = sidecar(root, map_=False)
    session, chains = open_problem(ctx)
    repository = Repository(paths.sqlite_path)
    vault = loaded(paths)
    vault.config.workbench.price_per_million = 1.0
    steps = tuple(WorkbenchStep(chain, chain, index, "step", text)
                  for index, (chain, text) in enumerate(zip(chains, (STEP_1, STEP_2), strict=True), 1))
    empty = WC.WorkbenchCheckOutputV1(steps=[], first_questionable_step=0,
                                    error_kind_guess="", error_kind_reason="", error_readings=[], assumptions=[])
    good = empty.model_copy(update={"steps": [WC.StepCheck(**step_check(i, "unchecked")) for i in (1, 2)]})

    def run(client, **kwargs):
        return WC.run_check(vault, repository, workbench_session_id=session, submission_id="submission",
                            item=vault.practice_items[ITEM], steps=steps, client=client, **kwargs)

    return vault, repository, session, steps, empty, good, run
