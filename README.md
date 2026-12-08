# dsh-ops-suite

DSH 上三个长期项目的整合层：**上下文裁剪（lean-context）· 调度中枢（dispatch-hub）· 记忆整合（memory-unified）**。

这个仓不放代码，放的是**它们之间怎么连**——分层判断、三份契约、以及还没拍板的决策材料。

## 为什么有这一层

三个项目常被误认为应该合成一个插件。实测下来不是：一个改「模型每轮看见什么」（注入面，宿主升级就会坏），一个记「谁在做什么」（状态面，不依赖宿主，CLI 已实跑），一个定「跨会话留下什么」（时间面）。

合并会带来生命周期耦合、失败域连坐、升级面翻倍。系统性应该靠**同仓治理 + 契约**拿到，不靠塞进一个包。

详见 [docs/architecture.md](docs/architecture.md)。

## 成员

| 项目 | 仓 | 状态 |
|---|---|---|
| lean-context 上下文裁剪 | https://github.com/moomlight007/lean-context | 已建仓，工具预算实测 234→40 |
| dispatch-hub 调度中枢 | https://github.com/moomlight007/dsh-dispatch-hub | 已建仓 v0.1.1，CLI 已实跑 |
| memory-unified 记忆整合 | 本仓 docs/memory-unified.md | 决策材料，三选项未拍板 |

## 契约

- [contracts/tool-whitelist.md](contracts/tool-whitelist.md) — 任务 → 注入面：这个任务需要哪些工具
- [contracts/task-events.md](contracts/task-events.md) — 注入面 → 状态面：裁剪省了多少
- [contracts/memory-layers.md](contracts/memory-layers.md) — 状态面 → 记忆面：什么值得留下

## 状态

2026-12-08 初稿。两个成员仓独立发布，本仓只跟契约走版本。
