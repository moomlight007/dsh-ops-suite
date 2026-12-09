#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""opsm — 记忆四层统一入口（灵魂筛 / 热层 / 海马体档案 / 冷库原话）。

它不是新的一层，只是把已经在跑的三件事收进一个命令：
  hot*   热层（mnemon runtime memory，跨会话注入）
  arch*  档案层（md + 标签索引）
  promote / age / status  升格候选与老化巡检 —— 只出候选，不动数据

设计约束（与 docs/memory-unified.md 一致）：
- 只读优先：promote / age / status 不写任何文件；写操作只有 hot-add 等显式子命令。
- 参数外置：阈值全部来自 config/memory-layers.json（或 MEMORY_LAYERS_CONFIG 覆盖）。
- 不复制原话：档案只存结论 + 证据指针，原话靠 recall/trace 现取。

用法：
  python _ops/opsm.py status
  python _ops/opsm.py hot list
  python _ops/opsm.py hot add --target memory --importance normal --content "..."
  python _ops/opsm.py arch find --domain dsh
  python _ops/opsm.py promote            # 升格/降级候选（dry，只打印）
  python _ops/opsm.py age                # 热层过期 + 档案 stale
  python _ops/opsm.py check              # 两层一致性校验
"""
import argparse
import datetime as dt
import json
import os
import subprocess
import sys

try:  # 控制台统一 UTF-8，避免 GBK 编不出的字符直接炸掉
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))


def find_workspace(start):
    """向上找含 dsh-home 的工作区根。"""
    cur = start
    for _ in range(6):
        if os.path.isdir(os.path.join(cur, "dsh-home")):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    return os.path.dirname(start)


WS = find_workspace(HERE)
SCRIPTS = HERE
ARCHIVE = os.path.join(WS, "dsh-home", "hippocampus-archive")
INDEX = os.path.join(ARCHIVE, "_index.json")
HOT = os.path.join(WS, "dsh-home", "mnemon", "runtime", "memories.json")

DEFAULTS = {
    "hot": {"aging_days": 7, "user_bytes": 4096, "memory_bytes": 10240},
    "archive": {"stale_days": 90, "entities_limit": 2, "tags_per_dim": 5},
    "promote": {"min_hits": 3, "min_days": 2},
    "recall": {"alpha_recency": 1.0, "alpha_importance": 1.0, "alpha_relevance": 1.0, "decay": 0.995},
}


def load_config():
    cfg = json.loads(json.dumps(DEFAULTS))
    candidates = [
        os.environ.get("MEMORY_LAYERS_CONFIG"),
        os.path.join(WS, "_ops", "memory-layers.json"),
        os.path.join(WS, "dsh-ops-suite", "config", "memory-layers.json"),
    ]
    used = None
    for path in candidates:
        if path and os.path.isfile(path):
            try:
                data = json.load(open(path, encoding="utf-8"))
            except Exception as e:  # 配置坏了就退回默认，但要说出来
                print(f"! 配置读取失败，用默认值：{path} ({e})", file=sys.stderr)
                continue
            for section, values in data.items():
                if isinstance(values, dict) and section in cfg:
                    cfg[section].update(values)
            used = path
            break
    return cfg, used


def load_json(path, default):
    if not os.path.isfile(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def parse_dt(value):
    if not value:
        return None
    try:
        s = str(value).replace("Z", "+00:00")
        return dt.datetime.fromisoformat(s)
    except Exception:
        return None


def now():
    return dt.datetime.now(dt.timezone.utc)


def days_since(ts):
    d = parse_dt(ts)
    if d is None:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return (now() - d).total_seconds() / 86400.0


def forward(script, argv):
    """转发给现有脚本，保持单一实现。"""
    path = os.path.join(SCRIPTS, script)
    return subprocess.call([sys.executable, path] + argv)


# ---------- status ----------
def cmd_status(args):
    cfg, used = load_config()
    hot = load_json(HOT, {"entries": []})
    entries = hot.get("entries", [])
    idx = load_json(INDEX, {"entries": {}, "tags": {}})
    arch = idx.get("entries", {})

    def nbytes(section):
        return len(json.dumps(entries_by(section), ensure_ascii=False).encode("utf-8"))

    def entries_by(section):
        return [e for e in entries if e.get("target") == section or (section == "memory" and e.get("target") is None)]

    user_n = len(entries_by("user"))
    mem_n = len(entries_by("memory"))
    domains = {}
    for e in arch.values():
        domains[e.get("domain", "?")] = domains.get(e.get("domain", "?"), 0) + 1

    print("记忆四层 · 现状")
    print(f"  配置来源      {used or '内置默认'}")
    print(f"  热层          条目 {len(entries)}（user {user_n} / memory {mem_n}）"
          f"  {nbytes('user')}/{cfg['hot']['user_bytes']}B"
          f"  {nbytes('memory')}/{cfg['hot']['memory_bytes']}B")
    tag_count = sum(len(v) for v in idx.get("tags", {}).values() if isinstance(v, dict))
    print(f"  档案层        {len(arch)} 份 / {tag_count} 标签  域分布 {domains or '—'}")
    print(f"  索引时间      {idx.get('generated_at', '未建')}")
    print(f"  冷库          dsh-hippocampus（原话，按需 recall/trace）")
    print(f"  升格门槛      ≥{cfg['promote']['min_hits']} 次 / 跨 ≥{cfg['promote']['min_days']} 天")
    print(f"  老化         热层 {cfg['hot']['aging_days']} 天未更新入候选；档案 {cfg['archive']['stale_days']} 天未命中标 stale")


# ---------- promote ----------
def tokenize(text):
    """粗分词：中文按 2-gram、英文按词。够用来找重复。"""
    text = (text or "").lower()
    out = set()
    words = []
    buf = []
    for ch in text:
        if ch.isascii() and (ch.isalnum() or ch == "_"):
            buf.append(ch)
        else:
            if buf:
                words.append("".join(buf))
                buf = []
    if buf:
        words.append("".join(buf))
    out.update(w for w in words if len(w) >= 3)
    cjk = [c for c in text if "\u4e00" <= c <= "\u9fff"]
    out.update("".join(cjk[i:i + 2]) for i in range(max(0, len(cjk) - 1)))
    return out


def cmd_promote(args):
    cfg, _ = load_config()
    hot = load_json(HOT, {"entries": []}).get("entries", [])
    idx = load_json(INDEX, {"entries": {}}).get("entries", {})
    aging_days = cfg["hot"]["aging_days"]
    min_hits = cfg["promote"]["min_hits"]

    print("升格候选（dry-run，不改任何数据）")

    # 1) 热层久未更新 → 该沉淀成档案或被替换
    stale_hot = []
    for e in hot:
        age = days_since(e.get("updated_at") or e.get("updatedAt") or e.get("created_at") or e.get("createdAt"))
        if age is not None and age >= aging_days:
            stale_hot.append((age, e))
    stale_hot.sort(key=lambda x: -x[0])
    print(f"\n[1] 热层 {aging_days} 天未更新（{len(stale_hot)} 条）→ 考虑转档案或替换")
    for age, e in stale_hot[:8]:
        text = (e.get("content") or e.get("text") or "").strip().replace("\n", " ")
        print(f"    {age:.0f}d  [{e.get('target', 'memory')}] {text[:70]}")

    # 2) 热层与档案语义重合 → 合并
    dup = []
    for e in hot:
        text = (e.get("content") or e.get("text") or "")
        et = tokenize(text)
        if not et:
            continue
        for aid, a in idx.items():
            at = tokenize(a.get("title", "") + " " + a.get("evidence", ""))
            if not at:
                continue
            overlap = len(et & at) / max(1, len(et))
            if overlap >= 0.35:
                dup.append((overlap, text[:50], aid, a.get("title", "")[:40]))
    dup.sort(key=lambda x: -x[0])
    print(f"\n[2] 热层与档案疑似重复（{len(dup)} 处）→ 合并或删热层条目")
    for ov, t, aid, at in dup[:6]:
        print(f"    {ov:.0%}  「{t}」 <=> {aid}「{at}」")

    # 3) 档案高频命中 → 考虑提到热层（热点）
    hot_cand = [(a.get("hits", 0), aid, a) for aid, a in idx.items() if a.get("hits", 0) >= min_hits]
    hot_cand.sort(key=lambda x: -x[0])
    print(f"\n[3] 档案命中 ≥{min_hits}（{len(hot_cand)} 份）→ 可考虑提到热层当热点")
    for hits, aid, a in hot_cand[:6]:
        print(f"    {hits} 次  {aid}「{a.get('title', '')[:40]}」")

    print("\n只出候选，不自动建卡、不自动升格 —— 派活与改动须人工确认。")


# ---------- age ----------
def cmd_age(args):
    cfg, _ = load_config()
    idx_raw = load_json(INDEX, {"entries": {}})
    idx = idx_raw.get("entries", {})
    stale_days = cfg["archive"]["stale_days"]
    stale = []
    for aid, a in idx.items():
        d = days_since(a.get("last_hit"))
        if d is None:
            created = days_since(a.get("created"))
            d = created
        if d is not None and d >= stale_days:
            stale.append((d, aid, a.get("hits", 0)))
    stale.sort(key=lambda x: -x[0])
    print(f"档案 stale（≥{stale_days} 天未命中，{len(stale)} 份）—— 降权不删：")
    for d, aid, hits in stale[:10]:
        print(f"    {d:.0f}d  {aid}  hits={hits}")
    if not stale:
        print("    （无）")


# ---------- check ----------
def cmd_check(args):
    rc = 0
    print("== 热层 ==")
    rc |= forward("mnemon_hotnote.py", ["check"])
    print("\n== 档案 ==")
    rc |= forward("hippocampus_tags.py", ["check"])
    return 0 if rc == 0 else 1


def main(argv=None):
    p = argparse.ArgumentParser(prog="opsm", description="记忆四层统一入口（只出候选，不改数据）")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="四层现状").set_defaults(func=cmd_status)

    hot = sub.add_parser("hot", help="热层操作（转发 mnemon_hotnote.py）")
    hot.add_argument("rest", nargs=argparse.REMAINDER)

    arch = sub.add_parser("arch", help="档案操作（转发 hippocampus_tags.py）")
    arch.add_argument("rest", nargs=argparse.REMAINDER)

    sub.add_parser("promote", help="升格/合并/提热候选（dry）").set_defaults(func=cmd_promote)
    sub.add_parser("age", help="档案 stale 巡检").set_defaults(func=cmd_age)
    sub.add_parser("check", help="两层一致性校验").set_defaults(func=cmd_check)

    args = p.parse_args(argv)
    if args.cmd == "hot":
        return forward("mnemon_hotnote.py", args.rest)
    if args.cmd == "arch":
        return forward("hippocampus_tags.py", args.rest)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
