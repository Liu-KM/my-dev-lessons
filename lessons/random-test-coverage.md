# Verify that randomized tests cover critical inputs and branches

English | [中文](random-test-coverage.zh.md)

## Problem

Randomized or property-based tests can pass hundreds of runs without exercising critical behavior. Two common failure modes cause this false green signal: the input generator omits degenerate boundaries or out-of-range padding—or samples uniformly over a wide interval that rarely hits zero lengths or duplicate events—and conditional or partial assertions skip checking the affected outputs when those branches arise.

For example, a sparse attention operator under graph padding can receive `topk_length = 0` or negative padding values. If a random generator emits only positive lengths, or if an assertion checks the log-sum-exp term only when the length is positive, a defective implementation continues to pass. When collaborating with coding agents, judging test quality by sample count and pass rate easily mistakes vacuous passes for verified behavior.

## Lesson

Do not evaluate randomized tests solely by run count or a passing exit code; verify both the input generator and the assertions. Bias generators toward degenerate and adversarial boundaries and assert nonzero hit counts for every required input regime. Check all affected output invariants unconditionally, prove that the suite fails while holding a defective implementation fixed, and save minimal counterexamples for deterministic replay.

This complements [checking for missing branches when categories are added](type-exhaustiveness.md): static exhaustiveness checks catch unhandled variants of a closed union during typechecking, whereas this lesson addresses runtime parameter distributions, event interleavings, and numerical boundaries that static types cannot verify.

## Method

1. **Partition critical input regimes**: from the interface contract and real caller environment, list the input classes that must be exercised, including normal interior values, degenerate zero values, capacity limits, and out-of-range padding or duplicate events from upstream callers.
2. **Bias toward boundaries and assert regime hits**: mix boundary and collision samples into random generation rather than relying on wide uniform sampling alone, and fail the test suite itself if any required input regime records zero hits.
3. **Assert the complete output contract**: compare all affected output fields and invariants against an independent reference, avoiding conditional guards that skip assertions on degenerate paths.
4. **Isolate causes on a defective target and save counterexamples**: hold the defective implementation unchanged to confirm that the suite fails deterministically, distinguishing generator omissions from assertion omissions; save minimal failing inputs as fixed regression fixtures that fail before repair and pass after repair without relying on random luck.

Scope limits: regime-hit assertions and fault confirmation establish coverage only for the listed input partitions and known defect classes. They do not prove that a generator exhausts all possible inputs, nor do they replace end-to-end validation on target hardware or production workloads.

## Case

[DSH commit 2f6d3b8539: introduce property-based tests for protocol-shaped code](https://github.com/deepseek-ai/deepseek-harness/commit/2f6d3b8539c482bb0fc3ce845eaa569479788284) adopted `fast-check` and biased generators toward small index pools and short strings so collisions occur frequently. On its first run, the suite exposed a real defect where a duplicate `block-end` at the same index overwrote an already-flushed block and caused streamed prefixes to diverge from final results, motivating a deterministic regression test.

[DSH commit 7b07b70750: close generator and assertion gaps in property tests](https://github.com/deepseek-ai/deepseek-harness/commit/7b07b70750bbf7bed3410e1e58a9db57c8896166) addressed an immediate code-review finding in the same test suite: the chunk generator never emitted `finish` events, and the property asserted only the default state when none arrived, making the check vacuously green. These two commits are not a single bug's causal chain: the first shows how adversarial generation exposes implementation bugs missed by hand-written examples, while the second shows that generators and assertions themselves can fail silently and require verification.

AI infrastructure repositories exhibit a parallel boundary gap. [FlashMLA commit 98cea9223f: fix sparse prefill for zero and out-of-range padding lengths](https://github.com/deepseek-ai/FlashMLA/commit/98cea9223f942d0dac14e19a7151da860207d169) clamped out-of-range graph-padding `topk_length` values before unsigned block arithmetic and masked all-masked zero-length rows against log-of-zero, division-by-zero, and zero-byte transfers. Our source analysis of the [test generator](https://github.com/deepseek-ai/FlashMLA/blob/98cea9223f942d0dac14e19a7151da860207d169/tests/lib.py) at that revision shows uniform sampling clamped within the non-negative valid range, excluding negative or over-capacity padding and hitting zero rarely when capacity is large and query length is small.

This repository's [reproducible example](../examples/random-test-coverage/README.md) reuses the Python standard library, retaining DSH's boundary-biased generation, seeded runs, and saved deterministic regression counterexamples. To turn generator omissions—caught via code review in DSH—into an automated check, this project adds nonzero hit assertions across five required input regimes. Whereas DSH relies on `fast-check` for automatic counterexample shrinking, this example preserves deterministic replay through saved minimal fixtures; automatic shrinking remains an unimplemented gap. Holding the defective implementation fixed, a positive-only generator with a conditional assertion passes 200 samples with zero failures; strengthening only the output assertion still passes until regime-hit checking rejects the generator; adding zero-length inputs while keeping a conditional guard that skips masked `lse` still passes; enabling both the adversarial generator and the full assertion exposes both defects, and two saved minimal counterexamples fail before repair and pass alongside 200 adversarial samples after repair.

DSH evidence comes from historical commits, decision records, and test-source inspection, while FlashMLA evidence comes from historical commit and source inspection; neither DSH's TypeScript suite nor FlashMLA's Ascend kernels were run locally. This repository's isolated experiment passed six unit tests and the five-stage demonstration locally on the Python 3.12 standard library, validating test-effectiveness checks rather than hardware kernel execution.
