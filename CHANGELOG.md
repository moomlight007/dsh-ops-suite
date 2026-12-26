# Changelog

## 0.1.4 — 2026-12-26

- 成员仓对齐：lean-context v0.1.2（survey 规则组）、dispatch-hub v0.1.4（survey cap）
- README 四层实况数字刷新：档案 15 份 / 38 标签，热层 6 条（756B / 1596B）

## 0.1.3 — 2026-12-17

- 开源准备：三仓统一 description / topics；lean-context 换 MIT 并重写历史去掉旧许可里的真名、补 `install.mjs`、lean 档数字改实测（40 工具 / ≈16,047 token）；dispatch-hub 升 v0.1.3（自定义 cap 默认映射扩到 13 个 + `unknownCaps` + 修租期测试竞态）。

## 0.1.2 — 2026-12-09

- 新增统一入口 `_ops/opsm.py`：`status`（四层现状）、`promote`（升格/合并/提热候选，dry）、`age`（档案 stale）、`check`（两层校验），另转发 `hot` / `arch` 子命令
- `promote` 首次跑出真候选：热层「改 profile 会 dispose」与档案 `hip-2026-12-08-profile-dispose` 重合 35%
- 新增 `docs/paper.md`：《上下文即预算：一个本地 Agent 工作台的三条工程原则》（三条原则 + 实测 + 局限，非投稿稿）
- `sync-from-ops.sh` 纳入 `opsm.py`；README 增「论文」节、快速开始改用统一入口
- 热层 6 条（user 756B / memory 1596B）；档案 13 份 / 34 标签

## 0.1.1 — 2026-12-08

- 四层架构落纸：灵魂 / 热 / 中 / 冷，两升格一衰减（`docs/memory-unified.md`）
- 两中枢等权：记忆与调度互不隶属、权重相同，协调权在人，不设自动仲裁（第五节）
- 中层允许争议卡 `kind: paradox`：须标双方立场与出处，只作思考材料不作派活依据
- 参数全部可配置：`config/memory-layers.json` 四组（hot / archive / promote / recall），运行时可用环境变量或 `_ops/memory-layers.json` 覆盖
- 新增 `hippocampus_tags.py rank`：α 加权打分（recency × importance × relevance，Generative Agents 式），首次支持相关性排序检索
- 热层 5 条（user 466B / memory 658B，预算 4KB / 10KB）；档案 12 份 / 32 标签 / behavior 10 份
- 新增 `scripts/sync-from-ops.sh`：把 `_ops/` 运行时真身同步成仓内快照

## 0.1.0 — 2026-12-08

- 初稿：`docs/architecture.md`、`docs/memory-unified.md`（三选项决策材料）
- 三份契约：tool-whitelist / task-events / memory-layers
