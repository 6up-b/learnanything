"""Offline summary requests and their real router admission/receipt boundary."""

from learnloop.daily_plan import router_teach_back as tb
from tests.daily_plan_build_helpers import _wide_items
from tests.generated_content_helpers import AnswerSequence
from tests.router_mixture_helpers import mixture_env
from tests.router_model_fakes import fake_runtime
from tests.router_r2c_teach_back_helpers import _teach_back


def answer(**values):
    return tb.TeachBackSummary(**{
        "explained_correctly": [], "missing_or_wrong": [], "learner_words": [], **values,
    })


GOOD = answer(learner_words=["no vector is redundant"])


def summary_case(tmp_path, *answers, after_send=None, toml=None):
    fake = AnswerSequence(*answers, after_send=after_send)
    runtime = fake_runtime(llm=fake)
    env = mixture_env(tmp_path, runtime, items=_wide_items(), toml=toml)
    attempt = _teach_back(env)
    with env.repository.connection() as connection:
        revision = tb.grading_revision(connection, attempt)
    key = f"{tb.CACHE_PREFIX}{attempt}:{revision}"
    return env, runtime, fake, attempt, key


def receipts(env):
    with env.repository.connection() as connection:
        return [dict(row) for row in connection.execute(
            "SELECT * FROM model_call_receipts ORDER BY started_at, rowid"
        )]
