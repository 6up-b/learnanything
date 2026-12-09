"""Facet identity at mint time, and the dedupe command.

Embeddings shortlist and bound concept neighbourhoods; a cheap judge sees each
neighbourhood whole and partitions it into same-skill sets; merges and
absorbs apply live, each recorded with an exact undo. Built in the pattern of
``learnloop.matching`` and sharing its maths: the shortlist's
mean-centred unit rows (``grouping.centred_unit``) and the no-chaining union
the Decider's per-pair answers are partitioned with
(``judge.partition_from_pairs``). The judge is a GROUP judge, so the rest of
``learnloop.matching``'s pairwise judge stays there.
"""
