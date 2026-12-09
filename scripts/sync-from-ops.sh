#!/usr/bin/env bash
# 把运行时真身（_ops/）同步成本仓快照（scripts/）
# 方向永远单向：_ops → 仓；不要反向，仓内是发布快照。
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SRC="$ROOT/_ops"
DST="$ROOT/dsh-ops-suite/scripts"

[ -d "$SRC" ] || { echo "missing $SRC" >&2; exit 1; }
[ -d "$DST" ] || { echo "missing $DST" >&2; exit 1; }

for f in mnemon_hotnote.py hippocampus_tags.py opsm.py README.md; do
  if [ -f "$SRC/$f" ]; then
    cp "$SRC/$f" "$DST/$f"
    echo "synced $f"
  else
    echo "skip   $f (not in _ops)"
  fi
done

# config/memory-layers.json 不同步：仓内是默认值，_ops/ 里那份是本地覆盖，混不得。
echo "done — 注意 config/memory-layers.json 仓内为默认值，本地覆盖在 _ops/ 不同步"
