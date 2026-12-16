"""Demonstrate how incomplete generators and conditional assertions hide defects."""

import json
from pathlib import Path
import runpy

from harness import (
    Case,
    adversarial_generator,
    evaluate_suite,
    full_contract_assertion,
    positive_only_generator,
    weak_conditional_assertion,
    zero_included_generator,
)
from sparse_row import sparse_row

ROOT = Path(__file__).resolve().parent


def main() -> None:
    buggy = runpy.run_path(str(ROOT / "fixtures" / "buggy_sparse_row.py"))["buggy_sparse_row"]

    stages = [
        ("1. Buggy + G0 (positive only) + A0 (conditional lse)", buggy, positive_only_generator(), weak_conditional_assertion),
        ("2. Buggy + G0 (positive only) + A1 (full assertion)", buggy, positive_only_generator(), full_contract_assertion),
        ("3. Buggy + G_zero (has 0)     + A0 (conditional lse)", buggy, zero_included_generator(), weak_conditional_assertion),
        ("4. Buggy + G1 (adversarial)   + A1 (full assertion)", buggy, adversarial_generator(), full_contract_assertion),
        ("5. Fixed + G1 (adversarial)   + A1 (full assertion)", sparse_row, adversarial_generator(), full_contract_assertion),
    ]
    for label, impl, cases, check in stages:
        failures, hits = evaluate_suite(impl, cases, check)
        print(f"{label}: failures={len(failures):3d} | hits={hits}")

    saved = json.loads((ROOT / "fixtures" / "counterexamples.json").read_text(encoding="utf-8"))
    replay_cases = [Case(tuple(item["scores"]), tuple(item["values"]), item["topk_length"]) for item in saved]
    buggy_replay, _ = evaluate_suite(buggy, replay_cases, full_contract_assertion)
    fixed_replay, _ = evaluate_suite(sparse_row, replay_cases, full_contract_assertion)
    print(f"Saved counterexamples replay: buggy_failures={len(buggy_replay)}/{len(replay_cases)}, fixed_failures={len(fixed_replay)}/{len(replay_cases)}")


if __name__ == "__main__":
    main()
