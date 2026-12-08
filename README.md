# dsh-ops-suite

DSH 上三个长期项目的整合层：**上下文裁剪（lean-context）· 调度中枢（dispatch-hub）· 记忆整合（memory-unified）**。

这个仓不放插件代码，放的是**它们之间怎么连**——分层判断、三份契约、两个可跑的脚本，以及决策材料。

版本 0.1.1 · 2026-12-08

## 为什么有这一层

三个项目常被误认为应该合成一个插件。实测下来不是：一个改「模型每轮看见什么」（注入面，宿主升级就会坏），一个记「谁在做什么」（状态面，不依赖宿主，CLI 已实跑），一个定「跨会话留下什么」（时间面）。

合并会带来生命周期耦合、失败域连坐、升级面翻倍。系统性应该靠**同仓治理 + 契约**拿到，不靠塞进一个包。

详见 [docs/architecture.md](docs/architecture.md)。

## 成员

| 项目 | 仓 | 状态 |
|---|---|---|
| lean-context 上下文裁剪 | https://github.com/moomlight007/lean-context | 已建仓，工具预算实测 234→40 |
| dispatch-hub 调度中枢 | https://github.com/moomlight007/dsh-dispatch-hub | 已建仓 v0.1.1，CLI 实跑，CI 双矩阵通过 |
| memory-unified 记忆整合 | 本仓 docs/memory-unified.md | 四层架构 v0.1.1，参数全部可配 |

## 四层一句话

灵魂（人格四文件，上游）→ 热层（跨会话连续性，每轮注入）→ 中层（标签档案，按需检索）→ 冷库（原话，精确回溯）。

两升格（热→中、中→冷）+ 一衰减（中层淘汰）。热层每轮注入建索引，重内容进档案层按需拉，归档层存关键节点原话，档案层用标签索引而非全量加载。

**记忆与调度等权**，互不隶属；协调权在人，不设自动仲裁。派活只认人工指令与 `behavior` 档案，且必须可追溯——热层猜测和冷库原始细节都不能当派活依据。

## 快速开始

脚本真身在 `_ops/`（`python _ops/...`），本仓 `scripts/` 是发布快照，用 `scripts/sync-from-ops.sh` 同步。

```bash
python _ops/mnemon_hotnote.py check            # 热层字节预算检查
python _ops/hippocampus_tags.py check          # 档案层完整性（12 份 / 32 标签）
python _ops/hippocampus_tags.py rank --text "投资 风控"   # α 加权打分排序
python _ops/mnemon_hotnote.py aging --days 0   # 热层候选（--days 0 强制列全部）
```

参数在 [config/memory-layers.json](config/memory-layers.json)（`hot` / `archive` / `promote` / `recall` 四组），运行时可用环境变量或 `_ops/memory-layers.json` 覆盖，优先级：环境变量 > `_ops/` 覆盖 > 仓内默认。

## 契约

- [contracts/tool-whitelist.md](contracts/tool-whitelist.md) — 任务 → 注入面：这个任务需要哪些工具
- [contracts/task-events.md](contracts/task-events.md) — 注入面 → 状态面：裁剪省了多少
- [contracts/memory-layers.md](contracts/memory-layers.md) — 状态面 → 记忆面：什么值得留下

## 状态

2026-12-08 · v0.1.1：四层架构落纸、两中枢等权、参数可配置、档案检索打分上线。两个成员仓独立发布，本仓只跟契约走版本。
