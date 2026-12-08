#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""mnemon 热层（Runtime memory）直接写入口。

为什么存在：宿主里 mnemon 的写通道（mnemon_remember）在子代理/工具链上实测失败，
但热层文件本身是纯 JSON，不需要模型参与。这个脚本绕开坏掉的那条路，
直接维护 runtime/memories.json，保证"短期跨会话 + 活人感"这一层始终可写。

用法：
  python _ops/mnemon_hotnote.py list
  python _ops/mnemon_hotnote.py add --target user --content "..." [--importance normal|critical]
  python _ops/mnemon_hotnote.py replace --prefix "旧内容开头" --target memory --content "新内容"
  python _ops/mnemon_hotnote.py remove --prefix "内容开头"
  python _ops/mnemon_hotnote.py check

约定：
- 文件：<repo>/dsh-home/mnemon/runtime/memories.json
- 编码：UTF-8 无 BOM；json.dump(..., ensure_ascii=False)
- 上限：user 4096 字节 / memory 10240 字节（按 target 分别计），超了拒绝写入
- 每次写入前备份到 _ops/backups/memories.json.bak-<ts>
- 同一 target 内 content 完全相同视为重复，不重复写
- 该文件是 mnemon 热层投影源，宿主要重启或等下一轮才会重新投影
"""
import argparse
import datetime as dt
import json
import os
import shutil
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STORE = os.path.join(REPO, "dsh-home", "mnemon", "runtime", "memories.json")
BACKUP_DIR = os.path.join(REPO, "_ops", "backups")
CONFIG_CANDIDATES = [
    os.environ.get("MEMORY_LAYERS_CONFIG"),
    os.path.join(REPO, "_ops", "memory-layers.json"),
    os.path.join(REPO, "dsh-ops-suite", "config", "memory-layers.json"),
]


def load_config():
    conf = {"hot": {"aging_days": 7, "user_bytes": 4096, "memory_bytes": 10240}}
    for path in CONFIG_CANDIDATES:
        if path and os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    user = json.load(f)
            except Exception:
                continue
            hot = user.get("hot")
            if isinstance(hot, dict):
                conf["hot"].update(hot)
            break
    return conf


CONF = load_config()
LIMITS = {"user": int(CONF["hot"]["user_bytes"]), "memory": int(CONF["hot"]["memory_bytes"])}


def now():
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def load():
    if not os.path.exists(STORE):
        return {"version": 1, "entries": []}
    with open(STORE, "r", encoding="utf-8") as f:
        data = json.load(f)
    data.setdefault("version", 1)
    data.setdefault("entries", [])
    return data


def backup():
    os.makedirs(BACKUP_DIR, exist_ok=True)
    ts = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    dst = os.path.join(BACKUP_DIR, "memories.json.bak-%s" % ts)
    if os.path.exists(STORE):
        shutil.copy2(STORE, dst)
        print("backup ->", os.path.relpath(dst, REPO))
    return dst


def save(data):
    tmp = STORE + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, STORE)


def target_bytes(data, target):
    return sum(len(e.get("content", "").encode("utf-8")) for e in data["entries"] if e.get("target") == target)


def cmd_list(args):
    data = load()
    print("store:", os.path.relpath(STORE, REPO))
    for t in ("user", "memory"):
        es = [e for e in data["entries"] if e.get("target") == t]
        used = target_bytes(data, t)
        print("[%s] %d 条 / %d 字节（上限 %d）" % (t, len(es), used, LIMITS[t]))
    print()
    for i, e in enumerate(data["entries"]):
        print("#%d [%s/%s] %s" % (i, e.get("target"), e.get("importance", "normal"),
                                  e.get("content", "")[:110].replace("\n", " ")))
    return 0


def cmd_check(args):
    data = load()
    bad = []
    for i, e in enumerate(data["entries"]):
        if e.get("target") not in LIMITS:
            bad.append("#%d target 非法: %r" % (i, e.get("target")))
        if not e.get("content"):
            bad.append("#%d content 空" % i)
    for t, lim in LIMITS.items():
        used = target_bytes(data, t)
        if used > lim:
            bad.append("[%s] 超限 %d > %d 字节" % (t, used, lim))
    if bad:
        print("FAIL")
        for b in bad:
            print(" -", b)
        return 1
    print("OK: %d 条，user %d/%d B，memory %d/%d B" % (
        len(data["entries"]), target_bytes(data, "user"), LIMITS["user"],
        target_bytes(data, "memory"), LIMITS["memory"]))
    return 0


def cmd_add(args):
    if args.target not in LIMITS:
        print("target 必须是 user 或 memory", file=sys.stderr)
        return 2
    content = args.content.strip()
    if not content:
        print("content 不能为空", file=sys.stderr)
        return 2
    data = load()
    for e in data["entries"]:
        if e.get("target") == args.target and e.get("content", "").strip() == content:
            print("已存在，跳过：", content[:60])
            return 0
    used = target_bytes(data, args.target)
    add = len(content.encode("utf-8"))
    if used + add > LIMITS[args.target]:
        print("拒绝：%s 层将超限 %d + %d > %d 字节" % (args.target, used, add, LIMITS[args.target]), file=sys.stderr)
        return 3
    backup()
    ts = now()
    data["entries"].append({
        "content": content,
        "created_at": ts,
        "updated_at": ts,
        "target": args.target,
        "importance": args.importance,
    })
    save(data)
    print("added [%s/%s] %d 字节：%s" % (args.target, args.importance, add, content[:60]))
    return 0


def cmd_replace(args):
    data = load()
    hit = None
    for e in data["entries"]:
        if e.get("content", "").startswith(args.prefix):
            hit = e
            break
    if hit is None:
        print("没找到以该前缀开头的条目：", args.prefix, file=sys.stderr)
        return 4
    new = args.content.strip()
    if not new:
        print("content 不能为空", file=sys.stderr)
        return 2
    old_len = len(hit.get("content", "").encode("utf-8"))
    used = target_bytes(data, hit["target"]) - old_len
    if used + len(new.encode("utf-8")) > LIMITS[hit["target"]]:
        print("拒绝：%s 层替换后超限" % hit["target"], file=sys.stderr)
        return 3
    backup()
    hit["content"] = new
    hit["updated_at"] = now()
    if args.importance:
        hit["importance"] = args.importance
    save(data)
    print("replaced：%s -> %s" % (args.prefix[:40], new[:60]))
    return 0


def cmd_remove(args):
    data = load()
    keep = [e for e in data["entries"] if not e.get("content", "").startswith(args.prefix)]
    n = len(data["entries"]) - len(keep)
    if n == 0:
        print("没找到以该前缀开头的条目", file=sys.stderr)
        return 4
    backup()
    data["entries"] = keep
    save(data)
    print("removed %d 条" % n)
    return 0
def cmd_aging(args):
    """列热层里超过 N 天没更新的条目——该升格或删。"""
    from datetime import date
    days = args.days if args.days is not None else CONF["hot"]["aging_days"]
    data = load()
    today = date.today()
    rows = []
    for e in data["entries"]:
        ref = str(e.get("updated_at") or e.get("created_at") or "")[:10]
        try:
            d = date.fromisoformat(ref)
        except ValueError:
            continue
        age = (today - d).days
        if age > days:
            rows.append((age, e.get("target") or "-", e.get("importance") or "-", str(e.get("content") or "")[:60]))
    if not rows:
        print("没有超过 %d 天未更新的条目" % days)
        return 0
    print("%d 条超过 %d 天未更新（有结论的升格成档案，没结论的保留或删）：" % (len(rows), days))
    for age, tgt, imp, text in sorted(rows, key=lambda r: -r[0]):
        print("  %4d 天  %-6s %-8s %s" % (age, tgt, imp, text))
    return 0

def main():
    p = argparse.ArgumentParser(description="mnemon 热层直接写入口")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list").set_defaults(func=cmd_list)
    sub.add_parser("check").set_defaults(func=cmd_check)

    a = sub.add_parser("add")
    a.add_argument("--target", required=True, choices=["user", "memory"])
    a.add_argument("--content", required=True)
    a.add_argument("--importance", default="normal", choices=["normal", "critical", "low"])
    a.set_defaults(func=cmd_add)

    r = sub.add_parser("replace")
    r.add_argument("--prefix", required=True)
    r.add_argument("--target", choices=["user", "memory"])
    r.add_argument("--content", required=True)
    r.add_argument("--importance", default=None, choices=["normal", "critical", "low"])
    r.set_defaults(func=cmd_replace)

    d = sub.add_parser("remove")
    d.add_argument("--prefix", required=True)
    d.set_defaults(func=cmd_remove)

    g = sub.add_parser("aging")
    g.add_argument("--days", type=int, default=None)
    g.set_defaults(func=cmd_aging)

    args = p.parse_args()
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
