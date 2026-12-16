"""Sparse Top-K attention row aggregation with clamped padding lengths."""

import math
from typing import Sequence, Tuple


def sparse_row(scores: Sequence[float], values: Sequence[float], topk_length: int) -> Tuple[float, float]:
    """Compute (output, lse) over the first clamped topk_length entries.

    Graph padding may supply topk_length <= 0 (all-masked row) or topk_length > len(scores).
    For an all-masked row, output is 0.0 and lse uses +inf as the masked-row sentinel
    without reading any score/value elements.
    """
    if len(scores) != len(values):
        raise ValueError("scores and values must have the same length")
    active = min(max(int(topk_length), 0), len(scores))
    if active == 0:
        return 0.0, math.inf
    selected_scores = scores[:active]
    selected_values = values[:active]
    row_max = max(selected_scores)
    weights = [math.exp(score - row_max) for score in selected_scores]
    row_sum = sum(weights)
    lse = row_max + math.log(row_sum)
    output = sum(weight * value for weight, value in zip(weights, selected_values)) / row_sum
    return output, lse
