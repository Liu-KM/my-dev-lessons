# my-dev-lessons

从 DeepSeek Harness（DSH）的开发历史中学习工程经验，通过实践整理成可复用的方法和工具。

这些 lessons 供我和 Agent 学习，帮助提升工程能力、减少 AI slop。

项目需求见 [MVP 需求分析草稿](MVP.md)。

术语见[术语约定](TERMINOLOGY.md)。

参与项目请从[贡献指南](CONTRIBUTING.zh.md)（[English](CONTRIBUTING.md)）开始，按任务找到写作、检查和 PR 协作要求。

## 开发经验

- 文档：[文档代码示例类型检查](lessons/docs-example-typecheck.zh.md)（[English](lessons/docs-example-typecheck.md)）
- 协作：[Git 提交与 PR 协作](lessons/commits-and-pr-integration.zh.md)（[English](lessons/commits-and-pr-integration.md)）
- 文档：[中英双语文档一致性维护](lessons/bilingual-consistency-records.zh.md)（[English](lessons/bilingual-consistency-records.md)）
- 文档：[规则集中维护与查找](lessons/rule-ownership-and-discovery.zh.md)（[English](lessons/rule-ownership-and-discovery.md)）
- 文档：[新增经验与规则的取舍](lessons/lesson-and-rule-decisions.zh.md)（[English](lessons/lesson-and-rule-decisions.md)）

- 文档：[检查入口一致性](lessons/documentation-check-entry.zh.md)（[English](lessons/documentation-check-entry.md)）

- 代码：[新增类别时检查遗漏分支](lessons/type-exhaustiveness.zh.md)

- 代码：[模块职责划分](lessons/module-responsibilities.zh.md)

- 测试：[验证随机测试覆盖关键输入](lessons/random-test-coverage.zh.md)

## 文档检查

本地命令、CI 覆盖与检查边界见[文档检查说明](docs/documentation.zh.md#文档检查)；远程结果查看 [GitHub Actions](https://github.com/Liu-KM/my-dev-lessons/actions/workflows/docs.yml)。
