#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
认证样机数量统计器 / certification sample counter

输入：带「类别, 数量」列的表格（TSV/CSV 文本，或 Excel .xlsx/.xls/.csv）。
输出：认证项目核对清单 + 样机数量统计（整机 / PCBA）+ 自动合计，Markdown 表格。
规则：定频板、定频等一律归 PCBA；板按「块」计；合计自动求和（整机台 + PCBA 块 = 总件）。

用法：
    python sum_samples.py samples.tsv            # 读表格
    python sum_samples.py samples.tsv -o out.md  # 写文件
    python sum_samples.py --self-test            # 自检（不依赖外部文件）
    python sum_samples.py book.xlsx --sheet Sheet1

输入表头可用中文或英文（大小写不敏感）：
    型号/model, 认证项目/cert, 数量/qty, 类别/category(可选), 备注/remark(可选)
类别取值：整机 / PCBA / auto（缺省 auto，按关键词表判定）。
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from collections import OrderedDict
from pathlib import Path

CATEGORY_SHORT = {"整机": "整机", "PCBA": "PCBA"}

# ---- 关键词表（与 references/category-rules.md 保持一致） ----
PCBA_KEYWORDS = [
    "定频板", "定频样机", "定频样品", "固定频点板", "定频",
    "主板", "PCBA", "pcba", "板卡", "板子", "裸板", "半成品", "散件",
    "模组", "电路板", "测试板", "单板",
]
WHOLE_KEYWORDS = ["整机", "成品机", "成品", "成品样", "带壳样机", "整机样机", "整机样品"]
AMBIGUOUS_KEYWORDS = ["样机", "样品", "测试样", "台", "套"]


def classify(name: str, given: str = "") -> str:
    """返回 (类别, 是否需确认)。given 显式给了就按 given。"""
    if given in ("整机", "PCBA"):
        return given, False
    text = name or ""
    for kw in PCBA_KEYWORDS:
        if kw in text:
            return "PCBA", False
    for kw in WHOLE_KEYWORDS:
        if kw in text:
            return "整机", False
    if any(kw in text for kw in AMBIGUOUS_KEYWORDS):
        return "整机", True
    return "整机", True  # 说不清，先归整机并标需确认


def parse_qty(raw: str):
    """把 '3'、'3台'、'2块'、'约4' 之类转成 (数值, 是否需确认)。"""
    if raw is None:
        return 0, True
    s = str(raw).strip().replace("，", ",").replace("＋", "+")
    if s in ("", "-", "—", "待定", "待确认", "TBD", "TBD"):
        return 0, True
    caution = False
    if "约" in s or "大概" in s or "左右" in s:
        caution = True
        s = s.replace("约", "").replace("大概", "").replace("左右", "")
    m = re.search(r"\d+(?:\.\d+)?", s)
    if not m:
        return 0, True
    v = float(m.group())
    v = int(v) if v == int(v) else v
    return v, caution


def _read_rows_tsv(text: str):
    sniffer = csv.Sniffer()
    sample = "\n".join(text.splitlines()[:5])
    try:
        delim = "\t" if "\t" in text else sniffer.sniff(sample).delimiter
    except Exception:
        delim = ","
    return list(csv.reader(text.splitlines(), delimiter=delim))


def load_table(path: str, sheet: str | None = None):
    """读入表格 -> (header, rows)。支持 .xlsx/.xls/.csv/.tsv/.txt(制表符或逗号)。"""
    p = Path(path)
    if p.suffix.lower() in (".xlsx", ".xls", ".xlsm"):
        try:
            from openpyxl import load_workbook  # type: ignore
        except ImportError:
            sys.exit("需要 openpyxl：pip install openpyxl（或先把表格另存为 CSV 再跑）")
        wb = load_workbook(p, data_only=True, read_only=True)
        ws = wb[sheet] if sheet and sheet in wb.sheetnames else wb.active
        data = [[("" if c is None else str(c).strip()) for c in row] for row in ws.iter_rows(values_only=True)]
        wb.close()
        if not data:
            return [], []
        return data[0], data[1:]
    text = p.read_text(encoding="utf-8-sig")
    data = _read_rows_tsv(text)
    if not data:
        return [], []
    return data[0], data[1:]


def _find_col(header, names, default=None):
    for i, h in enumerate(header):
        hl = str(h).strip().lower()
        for n in names:
            if n.lower() == hl:
                return i
    return default


def analyze(rows):
    """rows: list of dict(model, cert, qty, category, remark) -> (items, stats)."""
    items = []
    for r in rows:
        cat, caution = classify(r.get("remark", "") + " " + r.get("cert", ""), r.get("category", ""))
        qty, q_caution = parse_qty(r.get("qty", ""))
        items.append(
            dict(
                model=r.get("model", "") or "—",
                cert=r.get("cert", "") or "—",
                qty=qty,
                unit="台" if cat == "整机" else "块",
                category=cat,
                remark=(r.get("remark", "") or "").strip(),
                need_confirm=caution or q_caution,
            )
        )
    # 按 (认证项目, 型号) 汇总
    stats = OrderedDict()
    for it in items:
        k = (it["cert"], it["model"])
        s = stats.setdefault(k, {"cert": it["cert"], "model": it["model"], "whole": 0, "pcba": 0, "need_confirm": False})
        s["whole" if it["category"] == "整机" else "pcba"] += it["qty"]
        if it["need_confirm"]:
            s["need_confirm"] = True
    return items, stats


def render(items, stats) -> str:
    total_whole = sum(s["whole"] for s in stats.values())
    total_pcba = sum(s["pcba"] for s in stats.values())
    total_n = sum(it["qty"] for it in items)
    total_pieces = total_whole + total_pcba
    lines = []
    lines.append(f"合计：整机 {total_whole} 台 ＋ PCBA {total_pcba} 块 ＝ 共 {total_pieces} 件（认证项目 {len({it['cert'] for it in items})} 项，明细 {len(items)} 行）")
    lines.append("")
    lines.append("| 序号 | 型号 | 认证项目 | 数量 | 单位 | 类别 | 备注 |")
    lines.append("|---|---|---|---|---|---|---|")
    for i, it in enumerate(items, 1):
        rm = it["remark"].replace("|", "/")
        if it["need_confirm"]:
            rm = (rm + "；" if rm else "") + "【需确认】"
        lines.append(f"| {i} | {it['model']} | {it['cert']} | {it['qty']} | {it['unit']} | {it['category']} | {rm or '—'} |")
    lines.append("")
    lines.append("| 认证项目 | 型号 | 整机（台） | PCBA（块） | 小计（件） | 备注 |")
    lines.append("|---|---|---|---|---|---|")
    for s in stats.values():
        sub = s["whole"] + s["pcba"]
        note = "含需确认项" if s["need_confirm"] else "—"
        lines.append(f"| {s['cert']} | {s['model']} | {s['whole']} | {s['pcba']} | {sub} | {note} |")
    lines.append(f"| **合计** | | **{total_whole}** | **{total_pcba}** | **{total_pieces}** | |")
    if total_pieces != total_n:
        lines.append("")
        lines.append(f"⚠ 勾稽异常：合计 {total_pieces} 与明细相加 {total_n} 不一致，请核对输入。")
    return "\n".join(lines)


def run_file(path, sheet=None):
    header, raw_rows = load_table(path, sheet)
    if not header:
        sys.exit("表格为空或读不到表头")
    ci = {
        "model": _find_col(header, ["型号", "机型", "model"]),
        "cert": _find_col(header, ["认证项目", "认证", "cert", "certification"]),
        "qty": _find_col(header, ["数量", "qty", "quantity"]),
        "category": _find_col(header, ["类别", "category"]),
        "remark": _find_col(header, ["备注", "名称", "remark", "name"]),
    }
    if ci["qty"] is None or ci["cert"] is None:
        sys.exit("缺少必需列：至少要有「认证项目」和「数量」两列")
    rows = []
    for r in raw_rows:
        if not any(str(x).strip() for x in r):
            continue
        r = list(r) + [""] * (len(header) - len(r))
        g = lambda k: str(r[ci[k]]).strip() if ci[k] is not None else ""
        # 合计 / 小计行不当作明细
        joined = " ".join(str(x) for x in r)
        if "合计" in joined or "小计" in joined or "总计" in joined:
            continue
        rows.append(dict(model=g("model"), cert=g("cert"), qty=g("qty"), category=g("category"), remark=g("remark")))
    if not rows:
        sys.exit("没有可统计的明细行")
    items, stats = analyze(rows)
    return render(items, stats)


def self_test() -> int:
    headers = ["型号", "认证项目", "数量", "类别", "备注"]
    raw = [
        ["TL615", "CE", "2块", "PCBA", "带蓝牙"],
        ["TL615", "CE", "2台", "整机", "整机样机"],
        ["TL615", "FCC", "2", "auto", "定频样机"],
        ["TL615", "RoHS", "3台", "auto", ""],
        ["TL615", "UKCA", "待定", "auto", ""],
        ["合计", "", "9", "", ""],
    ]
    rows = []
    for r in raw:
        # 合计 / 小计 / 总计行不当作明细（与 run_file 一致）
        if any(k in str(x) for x in r for k in ("合计", "小计", "总计")):
            continue
        d = dict(zip(["model", "cert", "qty", "category", "remark"], r))
        rows.append(d)
    items, stats = analyze(rows)
    out = render(items, stats)
    assert "PCBA" in out and "整机" in out
    assert "整机 5 台 ＋ PCBA 4 块 ＝ 共 9 件" in out, out.splitlines()[0]
    assert "需确认" in out
    print(out)
    print("\nSELF-TEST OK")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="认证样机数量统计：整机 / PCBA，自动合计")
    ap.add_argument("input", nargs="?", help="输入表格文件（.tsv/.csv/.txt/.xlsx/.xls）")
    ap.add_argument("-o", "--out", help="输出 Markdown 文件路径")
    ap.add_argument("--sheet", default=None, help="Excel 工作表名（缺省用活动表）")
    ap.add_argument("--self-test", action="store_true", help="运行自检")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if not a.input:
        ap.error("需要输入文件，或用 --self-test")
    md = run_file(a.input, a.sheet)
    if a.out:
        Path(a.out).write_text(md + "\n", encoding="utf-8")
        print(f"已写入 {a.out}")
    else:
        print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
