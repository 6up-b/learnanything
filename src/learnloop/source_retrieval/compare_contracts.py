"""Comparison completeness before quote verification and publication."""

from learnloop.ai.structured_contracts import Predicate, contract_of


def comparison_contract(refs, requested_perspectives, *, by_point):
    supplied = frozenset(refs)
    requested = frozenset(requested_perspectives)
    if not by_point:
        return contract_of(
            Predicate(
                "source_contributions",
                lambda answer: supplied <= {row.source_ref for row in answer.contributions
                                            if row.contribution.strip()},
                "Give a nonblank distinct contribution for each supplied source_ref, quoting its passage.",
            ),
            Predicate(
                "requested_perspectives",
                lambda answer: requested <= ({row.perspective for row in answer.contributions
                                              if row.source_ref in supplied and row.contribution.strip()}
                                             | set(answer.missing_perspectives)),
                "Represent every requested perspective in a supplied source's contribution or in missing_perspectives.",
            ),
        )
    return contract_of(
        Predicate(
            "comparison_points",
            lambda answer: bool(answer.points) and all(point.label.strip() for point in answer.points),
            "Return at least one comparison point with a nonblank label; not_addressed cells are valid.",
        ),
        Predicate(
            "point_source_coverage",
            lambda answer: all(supplied <= {cell.source_ref for cell in point.cells
                                           if cell.status == "not_addressed" or cell.line.strip()}
                               for point in answer.points),
            "For every point return a cell for each supplied source_ref: quoted with a nonblank line, "
            "or not_addressed with empty quote and line when that passage does not address it.",
        ),
        Predicate(
            "requested_perspectives",
            lambda answer: requested <= {point.perspective for point in answer.points},
            "Return a point for every requested perspective, spelled exactly as supplied; "
            "all its cells may be not_addressed.",
        ),
    )
