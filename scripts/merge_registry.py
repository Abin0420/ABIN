#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把当日 events.json 合并进 registry.json（新增/更新并记录变更历史）。

用法:
  python merge_registry.py --registry registry.json --events events.json --today 2026-12-30
  python merge_registry.py --registry registry.json --events events.json --today 2026-12-30 --dry-run
"""
import argparse
import datetime as dt
import json
import os
import sys

TRACKED = ["mandatory_date", "date_type", "status", "summary", "title", "impact", "action", "type"]
COMPARE_FIELDS = ["mandatory_date", "date_type", "status", "summary", "title", "impact", "action", "type"]


def load(p, default=None):
    if not os.path.exists(p):
        return default
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--registry", required=True)
    ap.add_argument("--events", required=True)
    ap.add_argument("--today", required=True)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    today = args.today[:10]
    reg = load(args.registry, {"version": 1, "updated": today, "events": []}) or {"version": 1, "updated": today, "events": []}
    payload = load(args.events)
    if payload is None:
        sys.exit("events 文件不存在: %s" % args.events)

    incoming = payload.get("events", payload if isinstance(payload, list) else [])
    by_id = {e.get("id"): e for e in reg.get("events", [])}

    added, updated, unchanged, skipped = [], [], [], []
    for ev in incoming:
        eid = ev.get("id")
        if not eid:
            skipped.append("no id: %s" % ev.get("title"))
            continue
        if eid in by_id:
            old = by_id[eid]
            changes = []
            for k in COMPARE_FIELDS:
                if k in ev and ev[k] != old.get(k):
                    changes.append({"date": today, "field": k, "from": old.get(k), "to": ev[k]})
            old.setdefault("history", [])
            old["history"].extend(changes)
            old["last_seen"] = today
            for k in ("mandatory_date", "date_type", "status", "summary", "title", "impact", "action", "type", "confidence"):
                if k in ev:
                    old[k] = ev[k]
            # merge sources
            srcs = list(old.get("sources") or [])
            for s in ev.get("sources") or []:
                if s not in srcs:
                    srcs.append(s)
            old["sources"] = srcs
            (updated if changes else unchanged).append(eid)
        else:
            new = dict(ev)
            new.setdefault("status", "active")
            new.setdefault("confidence", "official")
            new.setdefault("history", [])
            new["first_seen"] = today
            new["last_seen"] = today
            reg["events"].append(new)
            by_id[eid] = new
            added.append(eid)

    reg["updated"] = today
    print("added=%d updated=%d unchanged=%d skipped=%d" % (len(added), len(updated), len(unchanged), len(skipped)))
    for eid in added:
        print("  +", eid)
    for eid in updated:
        print("  ~", eid)
    for s in skipped:
        print("  !", s)

    if not args.dry_run:
        with open(args.registry, "w", encoding="utf-8") as f:
            json.dump(reg, f, ensure_ascii=False, indent=2)
        print("registry updated:", args.registry)


if __name__ == "__main__":
    main()
