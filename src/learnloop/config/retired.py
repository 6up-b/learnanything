"""Config fields that were removed (by arc C, and the kill switches the version floor passed), kept only for the
identities that hashed them.

Arc C (``docs/specs/refactor_strategy_v3.md`` §2.1, §2.5) removed config fields nothing read, under the rule that a
deletion changes nothing at a fixed input. A few places hash a config section into an identity that is compared
later: the synthesis manifest, whose hash is the completed-run cache key (``content.synthesis``), and the
predictors' version hashes (forecast version labels, the valuation state hash that keys a VOI receipt, the eval
harness's arm hashes). Removing a field changed such a hash at a fixed input: a completed run was no longer reused,
so a paid generation started again, and an unchanged predictor read as a new version (Codex review of arc C,
finding 1; ``docs/reviews/arcC-review-fixes.md``). Those sites dump through :func:`identity_dump`, which puts every
retired field back with the value the code before arc C would have dumped: what the model's input set (each model
here remembers it when validated) or the recorded default. A kill switch removed because every vault is past its
tag (ADR-019) comes here the same way: an identity that dumped its section keeps its bytes, and a vault whose
``learnloop.toml`` still sets the key loads as before (the key is read by nothing).

The models do not get the fields back: nothing reads them, an old config's value changes no behaviour, and only an
identity dump shows them. Never list a field here that something should read, except a predecessor tag's rule below
the tag that retired the field (:func:`retired_value`). A stored payload or a provenance-only
hash (a report's ``config_hash``, a plan row, a receipt) dumps the live model and does not come here.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from functools import cache
from typing import Any, Literal, TypeVar

from pydantic import BaseModel, PrivateAttr, TypeAdapter, ValidationError, model_validator


@dataclass(frozen=True)
class RetiredField:
    """A removed field: the model class it lived on, its path there (two names for a leaf of a removed section),
    its type and default there, and the arc C step that removed it."""

    model: str
    path: tuple[str, ...]
    annotation: Any
    default: Any
    removed_by: str
    #: The field was left out of every dump at its default (``exclude_if``): an identity dump puts it back only
    #: when the input set it to something else, as the dump that hashed it did.
    omit_at_default: bool = False
    #: The key is taken out of the model's input after its value is remembered, so a model that keeps unknown keys
    #: (``extra="allow"``) does not carry the retired section on as a raw extra into its plain dump and
    #: ``config effective``. Off for the entries retired before it, whose plain dumps kept such an extra.
    drop_from_input: bool = False


#: Every retired field an identity dump still carries, with its type and default at ``88607cb3fe`` (arc C's base;
#: a kill switch's is its default when it was removed, unchanged since that base).
RETIRED_FIELDS: tuple[RetiredField, ...] = (
    RetiredField("FacetIdentityConfig", ("merge_locked_facets",), bool, True, "C3"),
    RetiredField("PlanConfig", ("pre_questions",), int, 3, "C3"),
    RetiredField("MasteryIRTConfig", ("discrimination_min",), float, 0.2, "C3"),
    RetiredField("MasteryIRTConfig", ("discrimination_max",), float, 3.0, "C3"),
    # The built-in ``arithmetic_slip`` example set it at construction (``remembering``).
    RetiredField("SeverityExampleConfig", ("target_error_type",), str | None, None, "C3"),
    # The built-in ``recall_failure`` and ``scaffold_failure`` impacts set -0.05 at construction.
    RetiredField("ErrorImpact", ("lo_mastery_delta",), float, 0.0, "C3"),
    # ``LocksConfig``, the whole ``[locks]`` section.
    RetiredField("LearnLoopConfig", ("locks", "facet_lock_mass"), float, 2.0, "C3"),
    RetiredField("LearnLoopConfig", ("locks", "facet_surface_groups"), int, 2, "C3"),
    RetiredField("AIConfig", ("agent_harness_opt_in",), bool, False, "C4"),
    # Kill switches the version floor passed (ADR-019). ``[teacher.weight]``, ``[proof_check]``,
    # ``[required_method]``, ``[stuck_prompt]`` and ``[eligibility]``: each section whole.
    RetiredField("LearnLoopConfig", ("replay", "ledger_bounded"), bool, True, "D7"),
    RetiredField("TeacherConfig", ("weight", "learned"), bool, True, "D7"),
    RetiredField("TeacherConfig", ("weight", "source"), Literal["pool", "parametric"], "pool", "D7"),
    RetiredField("LearnLoopConfig", ("proof_check", "enabled"), bool, True, "D7"),
    RetiredField("LearnLoopConfig", ("required_method", "enabled"), bool, True, "D7"),
    RetiredField("PracticeConfig", ("attempt_keeps_content_state",), bool, True, "D7"),
    RetiredField("HintsConfig", ("fold_follows_attach",), bool, True, "D7"),
    RetiredField("PracticeConfig", ("reschedule_cold_after_assist",), bool, True, "D7"),
    RetiredField("AskConfig", ("cold_help_converts",), bool, True, "D7"),
    RetiredField("LearnLoopConfig", ("stuck_prompt", "enabled"), bool, True, "D7"),
    RetiredField("LearnLoopConfig", ("eligibility", "enabled"), bool, True, "D7"),
    RetiredField("DiagnosisConfig", ("split_enabled",), bool, True, "D7"),
    RetiredField("DiagnosisConfig", ("shadow",), bool, False, "D7"),
    RetiredField("AdaptiveDifficultyConfig", ("generation_contract",), bool, True, "D7"),
    RetiredField("RouterConfig", ("probe_tie_admission",), bool, True, "D7"),
    RetiredField("IntentConfig", ("enabled",), bool, True, "D7"),
    RetiredField("IntentConfig", ("recall_targets_enabled",), bool, True, "D7"),
    RetiredField("FollowupsConfig", ("enabled",), bool, True, "D7"),
    RetiredField("ReadingPathsConfig", ("plan_uses_path",), bool, True, "D7"),
    RetiredField("CurriculumConfig", ("plan_uses_path",), bool, True, "D7"),
    RetiredField("TeacherConfig", ("probes",), bool, True, "D7"),
    # The one switch section that refuses unknown keys: its retired keys are taken out before validation.
    RetiredField("RouterLessonSuggestionsConfig", ("enabled",), bool, True, "D7"),
    RetiredField("RouterLessonSuggestionsConfig", ("in_objective",), bool, True, "D7"),
    RetiredField("DataCaptureConfig", ("serving",), bool, True, "D7"),
    # The figure content switches the owner retired (2026-11-14): each only turned one feature off by itself.
    RetiredField("FiguresConfig", ("predictions_enabled",), bool, True, "K10.16"),
    RetiredField("FiguresConfig", ("region_enabled",), bool, True, "K10.16"),
    RetiredField("FiguresConfig", ("revisions_enabled",), bool, True, "K10.16"),
    RetiredField("FiguresConfig", ("advanced_panels_enabled",), bool, True, "K10.16"),
    RetiredField("FiguresConfig", ("offers_enabled",), bool, True, "K10.16"),
    RetiredField("FiguresConfig", ("show_me_enabled",), bool, True, "K10.16"),
    RetiredField("FiguresConfig", ("sketch_enabled",), bool, True, "K10.16"),
    RetiredField("FiguresConfig", ("checked_labels_enabled",), bool, True, "K10.16"),
    # The vision-model route for reading ink, replaced by GLM-OCR (owner decision 2026-11-23); it was left out of a
    # dump while unset.
    RetiredField("AIRoutingConfig", ("ink_transcription",), str | None, None, "ink-glm-ocr", omit_at_default=True),
    # The probe ranking's hand-set family multiplier (owner decision 2026-11-26: rank on expected information
    # over the observed posterior). Read below mvp-0.77 only, through :func:`retired_value`.
    RetiredField("ProbeBlockConfig", ("family_redundancy_penalty",), float, 0.6, "G2-R33"),
    # Read by nothing since the difficulty label's retirement (arc H): AD builds its banks from the prior set its tag
    # names (mvp-0.83), and the success bands were the inputs of the label band generation no longer asks for
    # (mvp-0.84). ``[practice_generation]`` lost its last field, so it goes whole. A default is written as its JSON
    # dump (a tuple dumped as a list).
    RetiredField("AdaptiveDifficultyConfig", ("priors",), Literal["ad_priors_v1"], "ad_priors_v1", "H6",
                 drop_from_input=True),
    RetiredField("LearnLoopConfig", ("practice_generation", "practice_success_band"), tuple[float, float],
                 [0.70, 0.85], "H6", drop_from_input=True),
    RetiredField("LearnLoopConfig", ("practice_generation", "probe_success_band"), tuple[float, float],
                 [0.45, 0.55], "H6", drop_from_input=True),
    RetiredField("LearnLoopConfig", ("practice_generation", "difficulty_floor"), float, 0.15, "H6",
                 drop_from_input=True),
    RetiredField("LearnLoopConfig", ("practice_generation", "min_band_width"), float, 0.10, "H6",
                 drop_from_input=True),
    # The difficulty label's mastery config and the dormant empirical-Bayes difficulty, read by nothing once the version
    # floor passed the label's retirement (mvp-0.71; floor mvp-0.84): the seam has no item term. ``difficulty_from_prior``
    # was also an untagged kill switch (owner, 2026-12-07: "yes since ad superseded this"); ``b_abs_max`` clamped only
    # the label's and EB's ``b``. C1 and C2 dump the whole MasteryConfig, so their bytes hold through these entries.
    *(RetiredField("MasteryIRTConfig", (name,), annotation, default, "F2", drop_from_input=True)
      for name, annotation, default in (
          ("difficulty_default", float, 0.0),
          ("difficulty_from_prior", bool, True),
          ("difficulty_prior_scale", float, 2.5),
          ("b_abs_max", float, 4.0),
          ("eb_difficulty_enabled", bool, False),
          ("b_prior_variance", float, 0.25),
          ("b_learning_rate_scale", float, 0.2),
          ("b_max_step", float, 0.25),
          ("b_var_min", float, 0.01),
      )),
)

_BY_MODEL: dict[str, tuple[RetiredField, ...]] = {}
for _field in RETIRED_FIELDS:
    _BY_MODEL[_field.model] = (*_BY_MODEL.get(_field.model, ()), _field)

_MISSING = object()
_Model = TypeVar("_Model", bound="KeepsRetiredFields")


@cache
def _adapter(annotation: Any) -> TypeAdapter[Any]:
    return TypeAdapter(annotation)


def _coerce(field: RetiredField, raw: Any) -> Any:
    """``raw`` as the removed field read it (lax pydantic validation of its old type), JSON-safe."""

    try:
        adapter = _adapter(field.annotation)
        # The JSON dump of the old value: a tuple field dumped a list.
        return adapter.dump_python(adapter.validate_python(raw), mode="json")
    except ValidationError:
        # The old model refused this value, so no identity was ever recorded with it.
        return field.default


def _given(data: Any, path: tuple[str, ...]) -> Any:
    for key in path:
        if not isinstance(data, Mapping) or key not in data:
            return _MISSING
        data = data[key]
    return data


class KeepsRetiredFields(BaseModel):
    """A config model some of whose fields arc C retired (:data:`RETIRED_FIELDS`).

    Validation remembers what the input gave each retired field, or its default, for :func:`identity_dump` only:
    nothing else reads it and no other dump shows it. An instance validated again keeps its own values.
    """

    _retired_values: dict[tuple[str, ...], Any] = PrivateAttr(default_factory=dict)

    @model_validator(mode="wrap")
    @classmethod
    def _remember_retired_values(cls, data: Any, handler: Any) -> Any:
        model = handler(_without_retired_keys(cls, data))
        if isinstance(model, KeepsRetiredFields) and model is not data:
            model._retired_values = {
                field.path: field.default if (raw := _given(data, field.path)) is _MISSING else _coerce(field, raw)
                for field in _BY_MODEL.get(type(model).__name__, ())
            }
        return model


def _without_retired_keys(cls: type[BaseModel], data: Any) -> Any:
    """``data`` without this model's retired keys where the model refuses unknown keys (there a vault that still sets
    a retired key would no longer load), and without those marked ``drop_from_input``. Every other model ignores or
    keeps the key itself, and its plain dump keeps what it did."""

    if not isinstance(data, Mapping):
        return data
    fields = _BY_MODEL.get(cls.__name__, ())
    forbid = cls.model_config.get("extra") == "forbid"
    retired = {field.path[0] for field in fields if forbid or field.drop_from_input}
    return {key: value for key, value in data.items() if key not in retired} if retired & set(data) else data


def remembering(model: _Model, **values: Any) -> _Model:
    """``model``, remembering ``values`` for its retired fields as if its input had set them: a built-in default
    that set one at construction before arc C (the ``recall_failure`` impact's ``lo_mastery_delta``)."""

    fields = {field.path: field for field in _BY_MODEL.get(type(model).__name__, ())}
    for name, value in values.items():
        field = fields[(name,)]
        model._retired_values[field.path] = _coerce(field, value)
    return model


def carry_retired_values(source: BaseModel, target: BaseModel, *,
                         replaced: tuple[tuple[str, ...], ...] = ()) -> None:
    """Give every model under ``target`` the retired values its counterpart under ``source`` remembers.

    ``target`` is ``source`` validated again from a plain dump (a candidate config with some paths changed). A plain
    dump leaves retired fields out, so without this ``target`` would remember only their defaults, and an identity
    dump of it would name another version than ``source``'s for a config that set one. ``replaced`` are the paths
    the caller assigned: a subtree it replaced keeps what its own validation remembered, since ``source``'s
    counterpart no longer describes it."""

    _carry(source, target, (), replaced)


def _carry(source: Any, target: Any, path: tuple[str, ...], replaced: tuple[tuple[str, ...], ...]) -> None:
    if any(path[:len(changed)] == changed for changed in replaced):
        return
    if isinstance(source, BaseModel) and type(source) is type(target):
        if isinstance(source, KeepsRetiredFields):
            target._retired_values = dict(source._retired_values)
        for name in type(target).model_fields:
            _carry(getattr(source, name), getattr(target, name), (*path, name), replaced)
    elif isinstance(source, Mapping) and isinstance(target, Mapping):
        for key in target:
            if key in source:
                _carry(source[key], target[key], (*path, str(key)), replaced)
    elif isinstance(source, list | tuple) and isinstance(target, list | tuple) and len(source) == len(target):
        for index, (child, target_child) in enumerate(zip(source, target, strict=True)):
            _carry(child, target_child, (*path, str(index)), replaced)


def retired_value(model: BaseModel, name: str) -> Any:
    """A retired field's value as the model's input gave it (else its recorded default), for a predecessor tag's rule
    that still reads it below the tag that retired it: ``probe.block.family_redundancy_penalty`` below mvp-0.77 (the
    only such field). Nothing at or above that tag reads it."""

    fields = {field.path: field for field in _BY_MODEL.get(type(model).__name__, ())}
    field = fields[(name,)]
    remembered = model._retired_values if isinstance(model, KeepsRetiredFields) else {}
    return remembered.get(field.path, field.default)


def identity_dump(model: BaseModel) -> dict[str, Any]:
    """``model.model_dump(mode="json")`` with every retired field under it put back, for a hash that is compared.

    At a fixed input it is the dump the code before arc C wrote: removing a field must not orphan a cache entry or
    an identity (every caller hashes sorted JSON, so where a field goes back in the dict does not matter).
    """

    dump = model.model_dump(mode="json")
    _put_back(model, dump)
    return dump


def identity_view(model: BaseModel, fields: tuple[str, ...]) -> dict[str, Any]:
    """The named ``fields`` of :func:`identity_dump`: an explicit identity view of a flat config section.

    A field added to the model later stays out of the identity until a view names it on purpose. A named field
    that is removed must go into :data:`RETIRED_FIELDS` (``identity_dump`` puts it back); until then this raises,
    so the removal cannot move a compared hash silently. Listing every field a section had when its identity was
    first recorded keeps the bytes: the view equals the whole dump at that point (``tests/test_identity_pins.py``).
    """

    dump = identity_dump(model)
    missing = [name for name in fields if name not in dump]
    if missing:
        raise KeyError(f"{type(model).__name__} no longer has {missing}, which an identity hashes: add them to "
                       "config.retired.RETIRED_FIELDS (keep the bytes) or drop them from the view on purpose")
    return {name: dump[name] for name in fields}


def _put_back(model: BaseModel, dump: dict[str, Any]) -> None:
    for name in type(model).model_fields:
        if name in dump:
            _descend(getattr(model, name), dump[name])
    fields = _BY_MODEL.get(type(model).__name__, ())
    remembered = model._retired_values if isinstance(model, KeepsRetiredFields) else {}
    # A removed section is rebuilt whole: the code before arc C dumped exactly its fields (an old table's
    # unknown keys, kept now as an unread extra, were dropped then).
    for section in {field.path[0] for field in fields if len(field.path) > 1}:
        dump[section] = {}
    for field in fields:
        value = remembered.get(field.path, field.default)
        if field.omit_at_default and value == field.default:
            continue
        node = dump
        for key in field.path[:-1]:
            node = node[key]
        node[field.path[-1]] = value


def _descend(value: Any, node: Any) -> None:
    if isinstance(value, BaseModel) and isinstance(node, dict):
        _put_back(value, node)
    elif isinstance(value, Mapping) and isinstance(node, dict):
        for key, child in value.items():
            if key in node:
                _descend(child, node[key])
    elif isinstance(value, list | tuple) and isinstance(node, list):
        for child, child_node in zip(value, node, strict=False):
            _descend(child, child_node)


__all__ = ["RETIRED_FIELDS", "KeepsRetiredFields", "RetiredField", "carry_retired_values", "identity_dump",
           "identity_view", "remembering", "retired_value"]
