"""Verify generator blind spots, vacuous assertions, and deterministic counterexample replay."""

import json
from pathlib import Path
import runpy
import unittest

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


class RandomCoverageTests(unittest.TestCase):
    def setUp(self) -> None:
        self.buggy = runpy.run_path(str(ROOT / "fixtures" / "buggy_sparse_row.py"))["buggy_sparse_row"]
        raw = json.loads((ROOT / "fixtures" / "counterexamples.json").read_text(encoding="utf-8"))
        self.saved_cases = [
            (item["name"], Case(tuple(item["scores"]), tuple(item["values"]), item["topk_length"]))
            for item in raw
        ]

    def test_naive_generator_and_conditional_assertion_pass_vacuously(self) -> None:
        failures, hits = evaluate_suite(self.buggy, positive_only_generator(), weak_conditional_assertion)
        self.assertEqual(failures, [])
        self.assertEqual(hits["zero_length"], 0)
        self.assertEqual(hits["negative_padding"], 0)

    def test_strengthening_output_assertion_alone_still_misses_unemitted_inputs(self) -> None:
        # Implementation stays buggy; A1 checks full contract, but G0 never emits <= 0.
        failures, hits = evaluate_suite(self.buggy, positive_only_generator(), full_contract_assertion)
        self.assertEqual(failures, [])
        self.assertEqual(hits["zero_length"], 0)
        self.assertEqual(hits["over_capacity_padding"], 0)
        # Adding an explicit regime-hit check catches that G0 itself is incomplete.
        with self.assertRaisesRegex(AssertionError, "missed required input regimes"):
            evaluate_suite(self.buggy, positive_only_generator(), full_contract_assertion, require_regimes=True)
        # Even if negative and zero lengths are present, omitting over-capacity padding is caught.
        without_over = [c for c in adversarial_generator() if c.topk_length <= len(c.scores)]
        with self.assertRaisesRegex(AssertionError, "over_capacity_padding"):
            evaluate_suite(sparse_row, without_over, full_contract_assertion, require_regimes=True)

    def test_adding_zero_input_alone_still_passes_when_assertion_skips_masked_branch(self) -> None:
        # Implementation stays buggy; G_zero emits topk_length == 0, but A0 skips lse when topk_length <= 0.
        failures, hits = evaluate_suite(self.buggy, zero_included_generator(), weak_conditional_assertion)
        self.assertGreater(hits["zero_length"], 0)
        self.assertEqual(failures, [])
        # On the exact same generated cases, switching A0 -> A1 immediately exposes the masked-lse defect.
        exposed, _ = evaluate_suite(self.buggy, zero_included_generator(), full_contract_assertion)
        self.assertGreater(len(exposed), 0)
        self.assertTrue(any("masked lse expected +inf" in message for _, message in exposed))

    def test_adversarial_generator_and_full_assertion_expose_both_defects(self) -> None:
        failures, hits = evaluate_suite(
            self.buggy, adversarial_generator(), full_contract_assertion, require_regimes=True
        )
        for count in hits.values():
            self.assertGreater(count, 0)
        messages = [message for _, message in failures]
        self.assertTrue(any("masked lse expected +inf" in msg for msg in messages))
        self.assertTrue(any("output mismatch for topk_length=-" in msg for msg in messages))

    def test_saved_counterexamples_fail_on_buggy_and_pass_on_repaired(self) -> None:
        for name, case in self.saved_cases:
            with self.subTest(counterexample=name):
                buggy_failures, _ = evaluate_suite(self.buggy, [case], full_contract_assertion)
                self.assertEqual(len(buggy_failures), 1)
                fixed_failures, _ = evaluate_suite(sparse_row, [case], full_contract_assertion)
                self.assertEqual(fixed_failures, [])

    def test_repaired_implementation_passes_adversarial_suite_with_all_regimes_hit(self) -> None:
        failures, hits = evaluate_suite(
            sparse_row, adversarial_generator(), full_contract_assertion, require_regimes=True
        )
        self.assertEqual(failures, [])
        for count in hits.values():
            self.assertGreater(count, 0)


if __name__ == "__main__":
    unittest.main()
