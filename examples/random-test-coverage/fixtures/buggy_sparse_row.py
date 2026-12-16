"""Teaching fixture: defective sparse Top-K row implementation before boundary fixes."""

import math


def buggy_sparse_row(scores, values, topk_length):
    """Two boundary bugs inspired by sparse-kernel padding defects:

    1. Negative padding (e.g. topk_length = -1) is not clamped, so Python slicing
       scores[:-1] silently attends to len(scores) - 1 tokens instead of 0.
    2. All-masked rows (topk_length = 0) happen to produce output = 0.0, but return
       lse = -1e30 instead of the +inf masked-row sentinel.
    """
    if len(scores) != len(values):
        raise ValueError("scores and values must have the same length")
    selected_scores = scores[:topk_length]
    selected_values = values[:topk_length]
    row_max = max(selected_scores) if selected_scores else -1e30
    weights = [math.exp(score - row_max) for score in selected_scores]
    row_sum = sum(weights)
    denorm = 0.0 if row_sum == 0.0 else 1.0 / row_sum
    output = sum(weight * value for weight, value in zip(weights, selected_values)) * denorm
    lse = row_max + (math.log(row_sum) if row_sum > 0.0 else 0.0)
    return output, lse
