# Changelog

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
