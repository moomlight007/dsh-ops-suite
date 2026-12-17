#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""海马体档案层：md 档案 + 标签索引。

为什么在 dsh-hippocampus 之上再加这一层：
- dsh-hippocampus 存的是「原话」（stream.jsonl，只增不改）和自动抽的判断（thoughts.jsonl），
  它靠 BM25 词法检索，**没有标签维度**，也没有人能整理的长经验档案。
- 月谪要的海马体是「各类 md 的档案或者长经验，依靠标签实现」——需要有人写、能读懂、按标签调度的层。
- 分工：档案只记「结论 + 证据指针」，不复制原话；要原话用 recall/trace 现取。
  这样档案小、可改、可作为调度键，原话仍然是唯一真相。

用法：
  python _ops/hippocampus_tags.py new --domain dsh --kind lesson --stake behavior \
      --title "改 profile 会 dispose 回合" --entities mnemon,profile
  python _ops/hippocampus_tags.py build
  python _ops/hippocampus_tags.py find --domain dsh --kind lesson
  python _ops/hippocampus_tags.py find --text 回滚
  python _ops/hippocampus_tags.py hit --id hip-2026-12-08-001
  python _ops/hippocampus_tags.py check
  python _ops/hippocampus_tags.py stats

约定：
- 目录：<repo>/dsh-home/hippocampus-archive/
- 索引：同目录 _index.json（下划线开头，扫描时跳过）
- frontmatter 必填：id / domain / kind / stake / created
- domain ∈ 投资 dsh 创作 学术 生活；kind ∈ fact lesson judgment method；
  stake ∈ behavior reference
- 一档标签 ≤5（domain/kind/stake 之外，entities 最多 2 个）
- hits / last_hit 只写索引，不改档案正文
"""
import argparse
import datetime as dt
import json
import os
import re
import sys

import yaml

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCHIVE = os.path.join(REPO, "dsh-home", "hippocampus-archive")
INDEX = os.path.join(ARCHIVE, "_index.json")

DOMAINS = ["投资", "dsh", "创作", "学术", "生活"]
KINDS = ["fact", "lesson", "judgment", "method", "paradox"]
STAKES = ["behavior", "reference"]
FM = re.compile(r"^---\r?\n(.*?)\r?\n---\r?\n", re.S)
CONFIG_CANDIDATES = [
    os.environ.get("MEMORY_LAYERS_CONFIG"),
    os.path.join(REPO, "_ops", "memory-layers.json"),
    os.path.join(REPO, "dsh-ops-suite", "config", "memory-layers.json"),
]
DEFAULTS = {
    "hot": {"aging_days": 7, "user_bytes": 4096, "memory_bytes": 10240},
    "archive": {"stale_days": 90, "entities_limit": 2, "tags_per_dim": 5},
    "promote": {"min_hits": 3, "min_days": 2},
    "recall": {"alpha_recency": 1.0, "alpha_importance": 1.0, "alpha_relevance": 1.0, "decay": 0.995},
}


def load_config():
    conf = json.loads(json.dumps(DEFAULTS))
    for path in CONFIG_CANDIDATES:
        if path and os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    user = json.load(f)
            except Exception:
                continue
            for key, val in user.items():
                if key.startswith("_"):
                    continue
                if isinstance(val, dict) and isinstance(conf.get(key), dict):
                    conf[key].update(val)
            break
    return conf


CONF = load_config()
def now():
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def load_index():
    if not os.path.exists(INDEX):
        return {"generated_at": None, "entries": {}}
    with open(INDEX, "r", encoding="utf-8") as f:
        return json.load(f)


def save_index(idx):
    tmp = INDEX + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(idx, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, INDEX)


def parse_file(path):
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    m = FM.match(text)
    if not m:
        return None, "无 frontmatter"
    try:
        meta = yaml.safe_load(m.group(1)) or {}
    except Exception as e:
        return None, "frontmatter 解析失败: %s" % e
    body = text[m.end():].strip()
    return {"meta": meta, "body": body, "path": path}, None


def iter_files():
    if not os.path.isdir(ARCHIVE):
        return
    for name in sorted(os.listdir(ARCHIVE)):
        if name.startswith("_") or not name.endswith(".md"):
            continue
        yield os.path.join(ARCHIVE, name)


def norm_list(v):
    if v is None:
        return []
    if isinstance(v, list):
        return [str(x).strip() for x in v if str(x).strip()]
    return [str(v).strip()]


def cmd_new(args):
    os.makedirs(ARCHIVE, exist_ok=True)
    day = dt.date.today().isoformat()
    base = re.sub(r"[^a-z0-9]+", "-", args.slug.lower()).strip("-") if args.slug else ""
    if not base:
        # 用标题哈希兜底，保证 id 唯一且稳定
        base = "a%04d" % (abs(hash(args.title)) % 10000)
    hid = "hip-%s-%s" % (day, base)
    path = os.path.join(ARCHIVE, hid + ".md")
    if os.path.exists(path):
        print("已存在：", os.path.relpath(path, REPO), file=sys.stderr)
        return 4
    meta = {
        "id": hid,
        "domain": args.domain,
        "kind": args.kind,
        "stake": args.stake,
        "entities": [e.strip() for e in (args.entities or "").split(",") if e.strip()],
        "created": day,
        "evidence": args.evidence or "",
    }
    body = "# %s\n\n%s\n" % (args.title, (args.body or "（待补：结论一句话 / 怎么发现的 / 何时用 / 不适用）"))
    text = "---\n%s---\n\n%s" % (yaml.safe_dump(meta, allow_unicode=True, sort_keys=False), body)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("created:", os.path.relpath(path, REPO))
    return 0


def cmd_build(args):
    idx = load_index()
    old = idx.get("entries", {})
    entries = {}
    errors = []
    for p in iter_files():
        rec, err = parse_file(p)
        if err:
            errors.append("%s: %s" % (os.path.basename(p), err))
            continue
        meta = rec["meta"]
        hid = str(meta.get("id") or "")
        if not hid:
            errors.append("%s: 缺 id" % os.path.basename(p))
            continue
        prev = old.get(hid, {})
        entries[hid] = {
            "path": os.path.relpath(p, REPO).replace("\\", "/"),
            "title": first_heading(rec["body"]),
            "domain": str(meta.get("domain") or ""),
            "kind": str(meta.get("kind") or ""),
            "stake": str(meta.get("stake") or ""),
            "entities": norm_list(meta.get("entities")),
            "created": str(meta.get("created") or ""),
            "evidence": meta.get("evidence") or "",
            "hits": prev.get("hits", 0),
            "last_hit": prev.get("last_hit"),
        }
    tags = {"domain": {}, "kind": {}, "stake": {}, "entities": {}}
    for hid, e in entries.items():
        for key in ("domain", "kind", "stake"):
            v = e.get(key)
            if v:
                tags[key].setdefault(str(v), []).append(hid)
        for ent in e.get("entities") or []:
            tags["entities"].setdefault(ent, []).append(hid)
    idx = {"generated_at": now(), "archive": os.path.relpath(ARCHIVE, REPO).replace("\\", "/"),
           "entries": entries, "tags": tags}
    save_index(idx)
    print("built: %d 份档案, %d 条标签, %s" % (len(entries),
          sum(len(v) for v in tags.values()), os.path.relpath(INDEX, REPO)))
    if errors:
        print("跳过 %d 个文件：" % len(errors))
        for e in errors[:10]:
            print(" -", e)
        return 1
    return 0


def first_heading(body):
    for line in body.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return body.splitlines()[0][:60] if body else ""


def cmd_find(args):
    idx = load_index()
    entries = idx.get("entries", {})
    hits = []
    for hid, e in entries.items():
        if args.domain and e.get("domain") != args.domain:
            continue
        if args.kind and e.get("kind") != args.kind:
            continue
        if args.stake and e.get("stake") != args.stake:
            continue
        if args.entity and args.entity not in (e.get("entities") or []):
            continue
        if args.text:
            blob = " ".join([e.get("title") or "", e.get("evidence") or "",
                             " ".join(e.get("entities") or [])])
            if args.text not in blob:
                continue
        hits.append((hid, e))
    hits.sort(key=lambda kv: (-(kv[1].get("hits") or 0), kv[1].get("created") or ""))
    if not hits:
        print("没有匹配的档案（先 build，或换个标签）")
        return 0
    print("%-26s %-6s %-9s %-10s %-4s %-11s %s" % ("id", "domain", "kind", "stake", "hits", "created", "title"))
    for hid, e in hits:
        print("%-26s %-6s %-9s %-10s %-4s %-11s %s" % (
            hid, e.get("domain") or "-", e.get("kind") or "-", e.get("stake") or "-",
            e.get("hits") or 0, e.get("created") or "-", (e.get("title") or "")[:40]))
    return 0


def cmd_hit(args):
    idx = load_index()
    e = idx.get("entries", {}).get(args.id)
    if not e:
        print("没有这个档案：", args.id, file=sys.stderr)
        return 4
    e["hits"] = (e.get("hits") or 0) + 1
    e["last_hit"] = now()
    save_index(idx)
    print("hit %s -> %d" % (args.id, e["hits"]))
    return 0


def cmd_check(args):
    idx = load_index()
    entries = idx.get("entries", {})
    bad = []
    seen = set()
    for p in iter_files():
        rec, err = parse_file(p)
        name = os.path.basename(p)
        if err:
            bad.append("%s: %s" % (name, err))
            continue
        meta = rec["meta"]
        hid = str(meta.get("id") or "")
        if hid in seen:
            bad.append("%s: id 重复 %s" % (name, hid))
        seen.add(hid)
        for field in ("id", "domain", "kind", "stake", "created"):
            if not meta.get(field):
                bad.append("%s: 缺 %s" % (name, field))
        if meta.get("domain") and meta["domain"] not in DOMAINS:
            bad.append("%s: domain 非法 %r" % (name, meta["domain"]))
        if meta.get("kind") and meta["kind"] not in KINDS:
            bad.append("%s: kind 非法 %r" % (name, meta["kind"]))
        if meta.get("stake") and meta["stake"] not in STAKES:
            bad.append("%s: stake 非法 %r" % (name, meta["stake"]))
        ents = norm_list(meta.get("entities"))
        if len(ents) > 2:
            bad.append("%s: entities 超过 2 个（一档标签 ≤5）" % name)
        if not rec["body"].strip():
            bad.append("%s: 正文空" % name)
    if bad:
        print("FAIL (%d)" % len(bad))
        for b in bad:
            print(" -", b)
        return 1
    print("OK: %d 份档案；索引 %s" % (len(set(seen)), "已建" if os.path.exists(INDEX) else "未建（先 build）"))
    return 0


def cmd_stats(args):
    idx = load_index()
    entries = idx.get("entries", {})
    tags = idx.get("tags", {})
    print("档案 %d 份 · 生成于 %s" % (len(entries), idx.get("generated_at") or "-"))
    for key in ("domain", "kind", "stake"):
        dist = {k: len(v) for k, v in sorted(tags.get(key, {}).items())}
        print(" %-8s %s" % (key, dist or "-"))
    top_ent = sorted(((k, len(v)) for k, v in tags.get("entities", {}).items()), key=lambda kv: -kv[1])[:5]
    print(" entities %s" % (top_ent or "-"))
    hottest = sorted(entries.items(), key=lambda kv: -(kv[1].get("hits") or 0))[:3]
    if hottest:
        print(" 最常被想起：" + "，".join("%s(%d)" % (h, e.get("hits") or 0) for h, e in hottest))
    return 0


def cmd_stale(args):
    """衰减检查：档案太久没被想起就标 stale（降权，不删）。"""
    idx = load_index()
    entries = idx.get("entries", {})
    if not entries:
        print("索引为空，先 build")
        return 0
    today = dt.date.today()
    days = args.days if args.days is not None else CONF["archive"]["stale_days"]
    stale_now = []
    for hid, e in entries.items():
        ref = e.get("last_hit") or e.get("created") or ""
        try:
            d = dt.date.fromisoformat(str(ref)[:10])
        except ValueError:
            continue
        age = (today - d).days
        e["stale"] = age > days
        if e["stale"]:
            stale_now.append((hid, age, e.get("title") or ""))
    save_index(idx)
    if not stale_now:
        print("没有超过 %d 天未被想起的档案" % days)
    else:
        print("%d 份档案超过 %d 天未被想起（已标 stale，查询时降权，不删）：" % (len(stale_now), days))
        for hid, age, title in sorted(stale_now, key=lambda x: -x[1]):
            print("  %-30s %4d 天  %s" % (hid, age, title[:30]))
    print("提示：热层条目的老化用 mnemon_hotnote.py aging 看，超过 %d 天该升格或删。" % CONF["hot"]["aging_days"])
    return 0


def cmd_rank(args):
    """按 recency/importance/relevance 打分（Generative Agents 式），给检索排序。"""
    idx = load_index()
    entries = idx.get("entries", {})
    if not entries:
        print("索引为空，先 build")
        return 0
    rc = CONF["recall"]
    today = dt.date.today()
    words = [w for w in re.split(r"[\s,，、]+", args.text or "") if w]
    rows = []
    for hid, e in entries.items():
        ref = e.get("last_hit") or e.get("created") or ""
        try:
            d = dt.date.fromisoformat(str(ref)[:10])
            age = max(0, (today - d).days)
        except ValueError:
            age = 365
        recency = rc["decay"] ** age
        importance = 1.0 if e.get("stake") == "behavior" else 0.5
        hay = " ".join([str(e.get("title") or ""), str(e.get("domain") or ""), str(e.get("kind") or ""), " ".join(e.get("entities") or []), str(e.get("evidence") or "")])
        hit = sum(1 for w in words if w and w in hay)
        relevance = (hit / len(words)) if words else 0.0
        score = rc["alpha_recency"] * recency + rc["alpha_importance"] * importance + rc["alpha_relevance"] * relevance
        rows.append((score, hid, e, recency, importance, relevance))
    rows.sort(key=lambda r: -r[0])
    print("按 recency/importance/relevance 打分（α 见 config/memory-layers.json）：")
    for score, hid, e, r, i, rel in rows[: args.limit]:
        print("  %.3f  r=%.2f i=%.1f rel=%.2f  %-34s %s" % (score, r, i, rel, hid, e.get("title") or ""))
    return 0


def main():
    p = argparse.ArgumentParser(description="海马体档案层：md + 标签索引")
    sub = p.add_subparsers(dest="cmd", required=True)

    n = sub.add_parser("new")
    n.add_argument("--domain", required=True, choices=DOMAINS)
    n.add_argument("--kind", required=True, choices=KINDS)
    n.add_argument("--stake", required=True, choices=STAKES)
    n.add_argument("--title", required=True)
    n.add_argument("--slug", default="")
    n.add_argument("--entities", default="")
    n.add_argument("--evidence", default="")
    n.add_argument("--body", default="")
    n.set_defaults(func=cmd_new)

    sub.add_parser("build").set_defaults(func=cmd_build)
    sub.add_parser("check").set_defaults(func=cmd_check)
    sub.add_parser("stats").set_defaults(func=cmd_stats)

    st = sub.add_parser("stale")
    st.add_argument("--days", type=int, default=None)
    st.set_defaults(func=cmd_stale)

    rk = sub.add_parser("rank")
    rk.add_argument("--text", default="")
    rk.add_argument("--limit", type=int, default=8)
    rk.set_defaults(func=cmd_rank)

    f = sub.add_parser("find")
    f.add_argument("--domain", choices=DOMAINS)
    f.add_argument("--kind", choices=KINDS)
    f.add_argument("--stake", choices=STAKES)
    f.add_argument("--entity", default="")
    f.add_argument("--text", default="")
    f.set_defaults(func=cmd_find)

    h = sub.add_parser("hit")
    h.add_argument("--id", required=True)
    h.set_defaults(func=cmd_hit)

    args = p.parse_args()
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
