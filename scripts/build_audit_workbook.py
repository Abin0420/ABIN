#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把 findings.json 生成结构化 Excel 问题清单。
用法: python build_audit_workbook.py findings.json --out <输出目录> --name "<产品>-包装合规审核.xlsx"
依赖: openpyxl
"""
import argparse
import json
import os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

SEV_ORDER = {"致命": 0, "严重": 1, "一般": 2, "建议": 3}
SEV_FILL = {
    "致命": "FFC7CE", "严重": "FFE0B2", "一般": "FFF9C4", "建议": "E8F5E9",
}
HEADER_FILL = "305496"
HEADER_FONT = "FFFFFF"
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def style_header(ws, row=1):
    for c in ws[row]:
        c.font = Font(bold=True, color=HEADER_FONT, size=11)
        c.fill = PatternFill("solid", fgColor=HEADER_FILL)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = BORDER
    ws.row_dimensions[row].height = 30


def auto_width(ws, widths):
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input", help="findings.json")
    ap.add_argument("--out", default=".", help="输出目录")
    ap.add_argument("--name", default=None, help="输出文件名")
    args = ap.parse_args()

    with open(args.input, "r", encoding="utf-8") as f:
        data = json.load(f)

    meta = data.get("meta", {})
    summary = data.get("summary", {})
    findings = data.get("findings", [])
    findings.sort(key=lambda x: (SEV_ORDER.get(x.get("severity"), 9), x.get("module", "")))

    wb = Workbook()

    # ---------- Sheet1 审核汇总 ----------
    ws = wb.active
    ws.title = "审核汇总"
    product = meta.get("product", {})
    ws.append(["项目", "内容"])
    ws.append(["产品型号", product.get("model", "")])
    ws.append(["产品名称", product.get("name", "")])
    ws.append(["产品类别", product.get("category", "")])
    ws.append(["目标市场", ", ".join(meta.get("markets", []))])
    ws.append(["语言版本", ", ".join(meta.get("languages", []))])
    ws.append(["审核日期", meta.get("audit_date", "")])
    ws.append(["规则版本", meta.get("rules_version", "")])
    ws.append(["问题总数", summary.get("total_findings", len(findings))])
    sev = summary.get("by_severity", {})
    ws.append(["致命", sev.get("致命", 0)])
    ws.append(["严重", sev.get("严重", 0)])
    ws.append(["一般", sev.get("一般", 0)])
    ws.append(["建议", sev.get("建议", 0)])
    ws.append(["通过项数", summary.get("passed_checks", len(data.get("passed", [])))])
    st = summary.get("by_status", {})
    ws.append(["FAIL（违反强制要求）", st.get("FAIL", 0)])
    ws.append(["WARN（风险/未生效）", st.get("WARN", 0)])
    ws.append(["NEED_CONFIRM（待人工确认）", st.get("NEED_CONFIRM", 0)])
    ws.append(["审核结论", "存在 %d 项致命问题，须整改后再出货" % sev.get("致命", 0) if sev.get("致命", 0) else "无致命问题，请见问题清单"])
    for r in range(2, ws.max_row + 1):
        ws.cell(r, 1).font = Font(bold=True)
        ws.cell(r, 2).alignment = Alignment(wrap_text=True, vertical="top")
    style_header(ws)
    auto_width(ws, [30, 70])

    # ---------- Sheet2 问题清单 ----------
    ws2 = wb.create_sheet("问题清单")
    headers = ["序号", "严重等级", "状态", "模块", "位置", "问题类别", "问题描述", "法规依据", "整改建议", "证据/备注"]
    ws2.append(headers)
    for idx, f in enumerate(findings, start=1):
        ws2.append([
            idx, f.get("severity", ""), f.get("status", ""), f.get("module", ""),
            f.get("location", ""), f.get("category", ""), f.get("issue", ""),
            f.get("basis", ""), f.get("remediation", ""), f.get("evidence", ""),
        ])
    style_header(ws2)
    for r in range(2, ws2.max_row + 1):
        sev = ws2.cell(r, 2).value
        fill = SEV_FILL.get(sev, "FFFFFF")
        for c in range(1, len(headers) + 1):
            cell = ws2.cell(r, c)
            cell.border = BORDER
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            if c == 2:
                cell.fill = PatternFill("solid", fgColor=fill)
                cell.font = Font(bold=True, color="9C0006" if sev in ("致命", "严重") else "000000")
    ws2.freeze_panes = "A2"
    auto_width(ws2, [6, 9, 12, 16, 12, 12, 42, 34, 42, 20])

    # ---------- Sheet3 已通过的检查项 ----------
    ws3 = wb.create_sheet("已通过的检查项")
    ws3.append(["模块", "检查项", "详情"])
    for p in data.get("passed", []):
        ws3.append([p.get("module", ""), p.get("check", ""), p.get("detail", "")])
    style_header(ws3)
    for r in range(2, ws3.max_row + 1):
        for c in range(1, 4):
            ws3.cell(r, c).border = BORDER
            ws3.cell(r, c).alignment = Alignment(wrap_text=True, vertical="top")
    auto_width(ws3, [18, 24, 60])

    # ---------- Sheet4 识别到的认证清单 ----------
    ws4 = wb.create_sheet("识别到的认证清单")
    ws4.append(["标识/认证", "是否识别到", "位置", "尺寸(mm)", "编号/备注"])
    for m in meta.get("marks", []):
        ws4.append([
            m.get("type") or m.get("id", ""), "是" if m.get("present") else "否",
            m.get("location", ""), m.get("size_mm", ""),
            m.get("fcc_id") or m.get("cert_id") or m.get("cert_code") or m.get("statement", "") or "",
        ])
    style_header(ws4)
    for r in range(2, ws4.max_row + 1):
        for c in range(1, 6):
            ws4.cell(r, c).border = BORDER
            ws4.cell(r, c).alignment = Alignment(wrap_text=True, vertical="top")
    auto_width(ws4, [16, 12, 16, 10, 40])

    # ---------- Sheet5 原始数据 ----------
    ws5 = wb.create_sheet("原始数据")
    ws5.append(["字段", "内容"])
    for k in ("audit_date", "rules_version", "markets", "languages"):
        ws5.append([k, json.dumps(meta.get(k), ensure_ascii=False) if isinstance(meta.get(k), (list, dict)) else str(meta.get(k))])
    for k, v in product.items():
        ws5.append(["product." + k, str(v)])
    style_header(ws5)
    for r in range(2, ws5.max_row + 1):
        ws5.cell(r, 1).border = BORDER
        ws5.cell(r, 1).font = Font(bold=True)
        ws5.cell(r, 2).border = BORDER
        ws5.cell(r, 2).alignment = Alignment(wrap_text=True, vertical="top")
    auto_width(ws5, [24, 90])

    os.makedirs(args.out, exist_ok=True)
    fname = args.name or ("packaging-audit-%s.xlsx" % meta.get("audit_date", "report"))
    out_path = os.path.join(args.out, fname)
    wb.save(out_path)
    print("已生成 Excel: %s" % out_path)
    print("问题清单 %d 条，通过项 %d 条" % (len(findings), len(data.get("passed", []))))


if __name__ == "__main__":
    main()
