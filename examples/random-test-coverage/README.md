# Verifying randomized test input coverage: example

English | [中文](README.zh.md)

This example practices [verifying that randomized tests cover critical inputs and branches](../../lessons/random-test-coverage.md). Using a sparse attention row aggregator, it holds a defective implementation fixed to isolate input-generator blind spots from conditional-assertion blind spots, then replays saved minimal counterexamples deterministically. It uses only the Python standard library and does not run real GPU or NPU kernels.

## Run

From the repository root, with Python 3.9 or later:

```sh
python -m unittest discover -s examples/random-test-coverage -p 'test_*.py' -v
python examples/random-test-coverage/demo.py
```

No third-party packages are required. CI runs the same unit-test command.

## File responsibilities

| File | Responsibility |
| --- | --- |
| [sparse_row.py](sparse_row.py) | Repaired sparse row aggregator: clamps out-of-range `topk_length` and returns `(0.0, +inf)` for all-masked rows |
| [fixtures/buggy_sparse_row.py](fixtures/buggy_sparse_row.py) | Defective teaching contrast: leaves negative padding unclamped (`scores[:-1]` silent misread) and returns `lse = -1e30` on all-masked rows |
| [fixtures/counterexamples.json](fixtures/counterexamples.json) | Two saved minimal counterexamples (`topk_length = 0` and `topk_length = -1`) for seed-independent replay |
| [harness.py](harness.py) | Independent reference calculation, three generators, two assertions, and hit-count tracking across five required regimes |
| [demo.py](demo.py) | Prints failure counts, regime hits, and saved counterexample replay results across five controlled stages |
| [test_random_coverage.py](test_random_coverage.py) | Six unit tests verifying isolated generator/assertion effects and pre/post-repair behavior |

## Controlled comparison (200 samples, seed=7)

The five required input regimes are `negative_padding`, `zero_length`, `partial_topk`, `full_topk`, and `over_capacity_padding`.

| Stage | Target | Generator and assertion | Failures and observation |
| --- | --- | --- | --- |
| 1. Baseline false green | Defective | `G0` (positive integers only) + `A0` (checks `lse` only when `topk_length > 0`) | `0` failures; negative, zero, and over-capacity regimes all record `0` hits |
| 2. Strengthen assertion only | Defective | `G0` + `A1` (full output and `lse` contract) | Still `0` failures; enabling `require_regimes=True` rejects `G0` for missing three boundary regimes |
| 3. Add zero-length inputs only | Defective | `G_zero` (hits `0` thirty-one times) + `A0` | Still `0` failures; `output = 0.0` matches by coincidence while conditional `A0` skips the wrong `lse` |
| 4. Strengthen both | Defective | `G1` (adversarial boundary generator) + `A1` + regime-hit check | `41` failures exposing both the masked `lse` defect and negative-padding slicing |
| 5. Repair and replay | Repaired | `G1` + `A1` + regime-hit check + two saved counterexamples | `0` failures; all five regimes record nonzero hits, and saved counterexamples fail `2/2` on defective and `0/2` on repaired |

Fault fixtures are loaded only by tests to illustrate the mechanism; they do not claim DSH or FlashMLA contained an identical Python slicing bug.

## Verification status

Six unit tests and `demo.py` passed locally on Python 3.12. These checks verify that regime-hit accounting and unconditional assertions expose the targeted blind spots; they do not provide automatic counterexample shrinking or prove exhaustive coverage of all floating-point combinations.
