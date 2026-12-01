"""Parsed but unhelpful model answers, independent of prompt instructions."""

from learnloop.ai.execution import model_call, report_call_usage
from learnloop.ai.transport import BOUNDED_STRUCTURED_COMPLETION
from learnloop.diagnosis.text_gaps.contract import PrerequisiteDraft
from tests.structured_ai import StructuredClientFake


def prerequisite_draft(**overrides):
    return PrerequisiteDraft(**{
        "concept_title": "Eigenvectors", "concept_description": "Vectors whose direction a matrix preserves.",
        "learning_object_title": "Define an eigenvector", "learning_object_statement": "Explain Av = lambda v.",
        "edge_rationale": "The decomposition uses eigenvectors.", **overrides,
    })


class AnswerSequence(StructuredClientFake):
    """Use real operation receipts and parsing; never infer obedience from a prompt."""

    provider_type = "openai_compatible"

    def __init__(self, *answers, after_send=None, input_tokens=100):
        self.answers = list(answers)
        self.requests = []
        self.after_send = after_send
        self.input_tokens = input_tokens

    def supports(self, capability):
        return capability == BOUNDED_STRUCTURED_COMPLETION or super().supports(capability)

    def complete(self, request):
        with model_call(self, purpose=request.purpose, prompt=request.prompt):
            self.requests.append(request)
            answer = self.answers.pop(0)
            report_call_usage({"input_tokens": self.input_tokens, "output_tokens": 20})
            if self.after_send:
                self.after_send()
            if isinstance(answer, BaseException):
                raise answer
            return request.result_model.model_validate_json(answer.model_dump_json())
