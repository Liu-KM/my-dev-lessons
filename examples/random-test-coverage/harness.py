"""Input generators, assertions, and regime-hit accounting for random test evaluation."""

from dataclasses import dataclass
import math
import random
from typing import Callable, Dict, List, Sequence, Tuple


@dataclass(frozen=True)
class Case:
    scores: Tuple[float, ...]
    values: Tuple[float, ...]
    topk_length: int


def reference_sparse_row(scores: Sequence[float], values: Sequence[float], topk_length: int) -> Tuple[float, float]:
    """Independent scalar specification using float sums and explicit clamping."""
    capacity = len(scores)
    if topk_length <= 0 or capacity == 0:
        return 0.0, math.inf
    limit = capacity if topk_length > capacity else topk_length
    shift = max(scores[i] for i in range(limit))
    unnormalized = [math.exp(scores[i] - shift) for i in range(limit)]
    total = math.fsum(unnormalized)
    weighted = math.fsum(unnormalized[i] * values[i] for i in range(limit))
    return weighted / total, shift + math.log(total)


def classify_regime(case: Case) -> str:
    if case.topk_length < 0:
        return "negative_padding"
    if case.topk_length == 0:
        return "zero_length"
    if case.topk_length < len(case.scores):
        return "partial_topk"
    if case.topk_length == len(case.scores):
        return "full_topk"
    return "over_capacity_padding"


def positive_only_generator(seed: int = 7, count: int = 200, capacity: int = 64) -> List[Case]:
    """G0: naive uniform generator over [1, capacity]; omits 0 and out-of-range padding."""
    rng = random.Random(seed)
    cases = []
    for _ in range(count):
        scores = tuple(rng.uniform(-4.0, 4.0) for _ in range(capacity))
        values = tuple(rng.uniform(-2.0, 2.0) for _ in range(capacity))
        cases.append(Case(scores, values, rng.randint(1, capacity)))
    return cases


def zero_included_generator(seed: int = 7, count: int = 200, capacity: int = 16) -> List[Case]:
    """G_zero: includes topk_length == 0, still omits negative/over-capacity padding."""
    rng = random.Random(seed)
    cases = []
    for index in range(count):
        scores = tuple(rng.uniform(-4.0, 4.0) for _ in range(capacity))
        values = tuple(rng.uniform(-2.0, 2.0) for _ in range(capacity))
        length = 0 if index % 10 == 0 else rng.randint(0, capacity)
        cases.append(Case(scores, values, length))
    return cases


def adversarial_generator(seed: int = 7, count: int = 200, capacity: int = 16) -> List[Case]:
    """G1: mixes random interior lengths with explicit degenerate and padding boundaries."""
    rng = random.Random(seed)
    cases = []
    for _ in range(count):
        size = rng.choice((1, 4, capacity))
        scores = tuple(rng.uniform(-4.0, 4.0) for _ in range(size))
        values = tuple(rng.uniform(-2.0, 2.0) for _ in range(size))
        if rng.random() < 0.45:
            boundary_pool = (-4, -1, 0, 1, max(1, size - 1), size, size + 8)
            length = rng.choice(boundary_pool)
        else:
            length = rng.randint(1, size)
        cases.append(Case(scores, values, length))
    return cases


def weak_conditional_assertion(case: Case, actual: Tuple[float, float], expected: Tuple[float, float]) -> None:
    """A0: checks output, but guards lse behind `if case.topk_length > 0` (vacuous on masked rows)."""
    act_out, act_lse = actual
    exp_out, exp_lse = expected
    if not math.isclose(act_out, exp_out, rel_tol=1e-9, abs_tol=1e-9):
        raise AssertionError(f"output mismatch for topk_length={case.topk_length}: {act_out} != {exp_out}")
    if case.topk_length > 0:
        if not math.isclose(act_lse, exp_lse, rel_tol=1e-9, abs_tol=1e-9):
            raise AssertionError(f"lse mismatch for topk_length={case.topk_length}: {act_lse} != {exp_lse}")


def full_contract_assertion(case: Case, actual: Tuple[float, float], expected: Tuple[float, float]) -> None:
    """A1: checks both output and lse across active and all-masked regimes."""
    act_out, act_lse = actual
    exp_out, exp_lse = expected
    if not math.isclose(act_out, exp_out, rel_tol=1e-9, abs_tol=1e-9):
        raise AssertionError(f"output mismatch for topk_length={case.topk_length}: {act_out} != {exp_out}")
    if math.isinf(exp_lse):
        if not (math.isinf(act_lse) and act_lse > 0):
            raise AssertionError(f"masked lse expected +inf for topk_length={case.topk_length}, got {act_lse}")
    elif not math.isclose(act_lse, exp_lse, rel_tol=1e-9, abs_tol=1e-9):
        raise AssertionError(f"lse mismatch for topk_length={case.topk_length}: {act_lse} != {exp_lse}")


REQUIRED_REGIMES = (
    "negative_padding",
    "zero_length",
    "partial_topk",
    "full_topk",
    "over_capacity_padding",
)


def evaluate_suite(
    implementation: Callable[[Sequence[float], Sequence[float], int], Tuple[float, float]],
    cases: Sequence[Case],
    assertion: Callable[[Case, Tuple[float, float], Tuple[float, float]], None],
    require_regimes: bool = False,
) -> Tuple[List[Tuple[Case, str]], Dict[str, int]]:
    """Run cases against implementation, returning (failures, regime_hits)."""
    hits = {name: 0 for name in REQUIRED_REGIMES}
    failures: List[Tuple[Case, str]] = []
    for case in cases:
        hits[classify_regime(case)] += 1
        expected = reference_sparse_row(case.scores, case.values, case.topk_length)
        actual = implementation(case.scores, case.values, case.topk_length)
        try:
            assertion(case, actual, expected)
        except AssertionError as exc:
            failures.append((case, str(exc)))
    if require_regimes:
        missing = [name for name, count in hits.items() if count == 0]
        if missing:
            raise AssertionError(f"generator missed required input regimes: {missing}")
    return failures, hits
