#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""读 registry.json，按指定日期计算倒计时，输出 timeline.json（按剩余天数升序）。

用法:
  python countdown.py --registry registry.json --today 2026-12-30 --out timeline.json
  python countdown.py --registry registry.json --today 2026-12-30   # 默认打印到 stdout
"""
import argparse
import datetime as dt
import json
import sys


def parse_date(s):
    if not s:
        return None
    s = str(s).strip()
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d"):
        try:
            return dt.datetime.strptime(s[:10], fmt).date()
        except ValueError:
            continue
    return None


def bucket(days_left):
    if days_left is None:
        return "无固定日期"
    if days_left < 0:
        return "已生效"
    if days_left <= 30:
        return "紧急"
    if days_left <= 90:
        return "关注"
    if days_left <= 365:
        return "规划"
    return "远期"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--registry", required=True)
    ap.add_argument("--today", required=True, help="YYYY-MM-DD")
    ap.add_argument("--out", default=None)
    ap.add_argument("--window", type=int, default=365, help="只输出 <= N 天的倒计时行(默认365)")
    args = ap.parse_args()

    today = parse_date(args.today)
    if today is None:
        sys.exit("today 日期格式错误: %s" % args.today)

    with open(args.registry, "r", encoding="utf-8") as f:
        reg = json.load(f)

    rows = []
    for ev in reg.get("events", []):
        if ev.get("status") == "expired":
            continue
        d = parse_date(ev.get("mandatory_date"))
        dl = (d - today).days if d else None
        # 已生效超过 365 天且标记 expired 才剔除；未标记的保留在已生效区
        rows.append({
            "id": ev.get("id"),
            "region": ev.get("region"),
            "system": ev.get("system"),
            "title": ev.get("title"),
            "date_type": ev.get("date_type"),
            "mandatory_date": d.isoformat() if d else None,
            "days_left": dl,
            "state": bucket(dl),
            "impact": ev.get("impact"),
            "action": ev.get("action"),
            "confidence": ev.get("confidence"),
        })

    # 排序：有日期按剩余天数升序（负数按绝对值小的在前，即最近的已生效在前），无日期最后
    rows.sort(key=lambda r: (r["days_left"] is None, abs(r["days_left"]) if r["days_left"] is not None else 0))

    out = {
        "today": today.isoformat(),
        "generated": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "counts": {
            "total": len(rows),
            "urgent": sum(1 for r in rows if r["state"] == "紧急"),
            "focus": sum(1 for r in rows if r["state"] == "关注"),
            "plan": sum(1 for r in rows if r["state"] == "规划"),
            "effective": sum(1 for r in rows if r["state"] == "已生效"),
        },
        "rows": rows,
    }

    txt = json.dumps(out, ensure_ascii=False, indent=2)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(txt)
        print("wrote %s (%d rows)" % (args.out, len(rows)))
    else:
        print(txt)


if __name__ == "__main__":
    main()
