# scripts/ — 三核的胶水层

这两个脚本不属于任何一个插件，它们是「让三核各自可写、可查」的最小胶水。

| 脚本 | 对应核 | 解决什么 |
|---|---|---|
| `mnemon_hotnote.py` | 热层 | 宿主内 mnemon 写通道坏（子代理 allow 列表过滤），直接维护 `runtime/memories.json`；写前备份、按 target 拒超限（user 4096B / memory 10240B） |
| `hippocampus_tags.py` | 海马体 | 在 dsh-hippocampus（原话库 + BM25）之上补「人写档案 + 标签索引」；档案只存结论与证据指针，不复制原话 |

用法（在仓库根目录跑）：

```bash
python _ops/mnemon_hotnote.py list|check|add|replace|remove \
  --target user|memory --content "..." [--importance normal|critical]

python _ops/hippocampus_tags.py new --domain dsh --kind lesson --stake behavior \
  --title "..." --entities a,b
python _ops/hippocampus_tags.py build|check|stats
python _ops/hippocampus_tags.py find --domain dsh --kind lesson [--text 关键词]
python _ops/hippocampus_tags.py hit --id hip-2026-12-08-xxx
```

两条铁律（与 `contracts/memory-layers.md` 一致）：档案不自动升格；标签只做调度键，统计值只写索引不改正文。
