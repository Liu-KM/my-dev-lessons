# 验证随机测试覆盖关键输入：示例

[English](README.md) | 中文

本示例实践[验证随机测试覆盖关键输入与分支](../../lessons/random-test-coverage.zh.md)：用稀疏注意力行聚合模型，在保持缺陷实现不变的前提下拆开检验输入生成器盲区与条件断言盲区，并验证保存的最小反例可确定性重放。示例仅使用 Python 标准库，不运行真实 GPU/NPU 算子。

## 运行

在仓库根目录，使用 Python 3.9 及以上环境：

```sh
python -m unittest discover -s examples/random-test-coverage -p 'test_*.py' -v
python examples/random-test-coverage/demo.py
```

无第三方依赖。CI 运行同一条单元测试命令。

## 文件职责

| 文件 | 职责 |
| --- | --- |
| [sparse_row.py](sparse_row.py) | 修复后的稀疏行聚合实现：截断越界 `topk_length`，对全掩码行返回 `(0.0, +inf)` |
| [fixtures/buggy_sparse_row.py](fixtures/buggy_sparse_row.py) | 教学缺陷对照：未截断负值填充（`scores[:-1]` 静默误读），全掩码行返回错误 `lse = -1e30` |
| [fixtures/counterexamples.json](fixtures/counterexamples.json) | 固化保存的两个最小反例（`topk_length = 0` 与 `topk_length = -1`），用于无随机重放 |
| [harness.py](harness.py) | 独立参考实现、三种生成器、两种断言及五个必测输入区间的命中统计 |
| [demo.py](demo.py) | 按顺序打印五步对照的失败数、区间命中数与固定反例重放结果 |
| [test_random_coverage.py](test_random_coverage.py) | 六项单元测试，逐一锁定控制变量对照及修复前后行为 |

## 控制变量对照（200 次采样，seed=7）

五个必测输入区间分别为 `negative_padding`（负值填充）、`zero_length`（零长度）、`partial_topk`（部分命中）、`full_topk`（恰好满容量）与 `over_capacity_padding`（超容量填充）。

| 阶段 | 被测实现 | 生成器与断言 | 失败数与结论 |
| --- | --- | --- | --- |
| 1. 基线假绿灯 | 缺陷实现 | `G0`（仅正整数）+ `A0`（仅在 `topk_length > 0` 时核对 `lse`） | `0` 失败；负填充、零长度与超容量填充均为 `0` 命中 |
| 2. 仅加强断言 | 缺陷实现 | `G0` + `A1`（完整核对输出与 `lse`） | 仍为 `0` 失败；开启 `require_regimes=True` 后直接报错指出 `G0` 漏测三个边界区间 |
| 3. 仅补零长度输入 | 缺陷实现 | `G_zero`（命中 31 次 `0`）+ `A0` | 仍为 `0` 失败；`output = 0.0` 碰巧一致，错误的 `lse` 被条件断言跳过 |
| 4. 两者同时补齐 | 缺陷实现 | `G1`（对抗边界生成器）+ `A1` + 区间命中检查 | 抓出 `41` 次失败，同时暴露全掩码 `lse` 错误与负填充误切片 |
| 5. 修复并重放 | 修复实现 | `G1` + `A1` + 区间命中检查 + 两个固定反例 | `0` 失败；五个输入区间命中数均大于零，固定反例在缺陷版 `2/2` 失败、修复版 `0/2` 失败 |

错误对照代码仅由测试加载演示机制，不代表 DSH 或 FlashMLA 发生过完全相同的 Python 切片错误。

## 验证状态

本地 Python 3.12 下六项单元测试与 `demo.py` 通过。这些检查验证输入区间命中与契约断言能暴露对应盲区，不提供自动反例缩减（shrinking），也不证明生成器已覆盖所有可能的浮点数值组合。
