#!/usr/bin/env python3
"""analyze_firmware_log.py

嵌入式串口/固件日志解析器：确定性提取异常事件、复位原因与统计，不做因果结论。

用法:
    python analyze_firmware_log.py <log_file> [--profile generic|esp32|stm32|jieli|bk]
                                   [--out <dir>] [--max-events N]

输出:
    <out>/summary.md   结论摘要（含证据清单，需人工复核）
    <out>/events.csv   事件清单
    <out>/stats.json   统计
"""
import argparse
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

# ---------------------------------------------------------------------------
# 确定性规则表（关键词/正则触发，命中需人工复核）
# ---------------------------------------------------------------------------
RULES = [
    # (规则ID, 级别, 类别, 描述, 正则)
    ("R001", "CRITICAL", "fault", "硬故障", r"HardFault|hardfault|Hard fault|HARDFAULT"),
    ("R002", "CRITICAL", "watchdog", "看门狗复位", r"(?i)watchdog|WDT|WDOG"),
    ("R003", "CRITICAL", "reset", "复位原因/上电复位", r"(?i)rst cause|reset reason|reset cause|poweron|brownout"),
    ("R004", "CRITICAL", "assert", "断言失败", r"Assert(ion)?( failed)?|ASSERT|assert"),
    ("R005", "CRITICAL", "stack", "栈溢出", r"Stack overflow|stack canary|stack smashing|stack error"),
    ("R006", "ERROR", "error", "错误日志", r"^.*\b(ERROR|ERR|FAIL|FAILED)\b.*$"),
    ("R007", "WARN", "warn", "告警日志", r"^.*\b(WARN|WARNING)\b.*$"),
    ("R008", "ERROR", "oom", "内存不足", r"(?i)out of memory|OOM|malloc fail|heap full"),
    ("R009", "ERROR", "uart", "串口/UART 异常", r"(?i)uart.*(error|timeout)|rx overflow|framing error|parity error"),
    ("R010", "WARN", "garbled", "疑似乱码", r"[\ufffd]{1,}|[\x80-\xff]{4,}(?![a-zA-Z0-9])?|.*(?:锟斤拷|烫烫烫).*"),
    ("R011", "ERROR", "crc", "校验错误", r"(?i)crc error|crc mismatch|checksum error|data corrupt"),
    ("R012", "ERROR", "power", "供电/欠压", r"(?i)under.?voltage|uvlo|vdd.*drop|battery low|低电"),
]

# 平台专属复位原因编码（示例级，需回到对应芯片手册核对）
PROFILES = {
    "generic": {},
    "esp32": {
        r"rst cause\s*[:=]?\s*(\d)": {
            "1": "上电复位(power-on)",
            "2": "外部复位(external reset)",
            "3": "软件复位(software reset)",
            "4": "看门狗复位(watchdog)",
            "5": "深睡眠唤醒(deep sleep wake)",
            "6": "掉电/欠压(brownout)",
            "7": "电源异常/其它",
        },
    },
    "stm32": {
        r"(?:RCC|reset)\s*.*?(?:IWDG|WWDG|POR|BOR|PIN|SFT)": {
            "IWDG": "独立看门狗复位",
            "WWDG": "窗口看门狗复位",
            "POR": "上电复位",
            "BOR": "欠压复位",
            "PIN": "引脚复位",
            "SFT": "软件复位",
        },
    },
    "jieli": {},
    "bk": {},
}


def pick_rule(line: str):
    for rid, level, cat, desc, pat in RULES:
        if re.search(pat, line):
            return rid, level, cat, desc
    return None


def analyze(log_path: Path, profile: str, max_events: int):
    raw = log_path.read_bytes()
    if raw[:3] == b"\xef\xbb\xbf":  # UTF-8 BOM
        raw = raw[3:]
    text = raw.decode("utf-8", errors="replace")
    lines = text.splitlines()

    events = []
    for idx, line in enumerate(lines, start=1):
        hit = pick_rule(line)
        if hit:
            rid, level, cat, desc = hit
            events.append({"line_no": idx, "level": level, "category": cat,
                           "rule_id": rid, "description": desc,
                           "raw": line.strip()[:400]})

    # 平台专属复位原因匹配
    reset_hits = []
    for pattern, mapping in PROFILES.get(profile, {}).items():
        for idx, line in enumerate(lines, start=1):
            m = re.search(pattern, line, re.IGNORECASE)
            if not m:
                continue
            code = m.group(1) if m.groups() else m.group(0)
            reset_hits.append({
                "line_no": idx,
                "matched": code,
                "meaning": mapping.get(code, mapping.get(code.upper(), "未识别")),
                "raw": line.strip()[:400],
            })

    # 统计
    level_counts = Counter(e["level"] for e in events)
    cat_counts = Counter(e["category"] for e in events)

    first_critical = next((e for e in events if e["level"] == "CRITICAL"), None)
    first_error = next((e for e in events if e["level"] in ("CRITICAL", "ERROR")), None)

    return {
        "file": str(log_path),
        "profile": profile,
        "line_count": len(lines),
        "events": events[:max_events],
        "events_total": len(events),
        "reset_hits": reset_hits,
        "level_counts": dict(level_counts),
        "category_counts": dict(cat_counts),
        "first_critical": first_critical,
        "first_error": first_error,
    }


def write_outputs(result, out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)

    with open(out_dir / "events.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["line_no", "level", "category", "rule_id", "description", "raw"])
        for e in result["events"]:
            w.writerow([e["line_no"], e["level"], e["category"],
                        e["rule_id"], e["description"], e["raw"]])

    with open(out_dir / "stats.json", "w", encoding="utf-8") as f:
        json.dump({k: v for k, v in result.items() if k != "events"}, f,
                  ensure_ascii=False, indent=2)

    lines = []
    lines.append("# 串口日志分析摘要\n")
    lines.append(f"- 文件：`{result['file']}`")
    lines.append(f"- 平台 profile：`{result['profile']}`")
    lines.append(f"- 总行数：{result['line_count']}")
    lines.append(f"- 命中事件：{result['events_total']}（已列 {len(result['events'])}）\n")

    lines.append("## 级别统计\n")
    for lv, n in result["level_counts"].items():
        lines.append(f"- {lv}: {n}")
    lines.append("")

    lines.append("## 首个异常\n")
    fe = result["first_error"]
    if fe:
        lines.append(f"- 行号 {fe['line_no']} | {fe['level']}/{fe['category']} | {fe['description']}")
        lines.append(f"- 原文：`{fe['raw']}`")
    else:
        lines.append("- 未命中规则（需人工复核日志是否完整）")
    lines.append("")

    if result["reset_hits"]:
        lines.append("## 复位原因匹配\n")
        for h in result["reset_hits"]:
            lines.append(f"- 行号 {h['line_no']} | 匹配 `{h['matched']}` -> {h['meaning']}")
            lines.append(f"  - 原文：`{h['raw']}`")
        lines.append("")
    else:
        lines.append("## 复位原因匹配\n\n- 未匹配到复位原因（可能日志未包含该段，或平台编码未收录）\n")

    lines.append("## 事件清单（前 N 条）\n")
    lines.append("| 行号 | 级别 | 类别 | 规则 | 原文 |")
    lines.append("|---|---|---|---|---|")
    for e in result["events"]:
        raw = e["raw"].replace("|", "\\|")
        lines.append(f"| {e['line_no']} | {e['level']} | {e['category']} | {e['rule_id']} | `{raw}` |")
    lines.append("")
    lines.append("> 以上均为确定性关键词匹配，需人工复核；不构成因果结论。")

    (out_dir / "summary.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="嵌入式串口日志解析器")
    ap.add_argument("log_file")
    ap.add_argument("--profile", default="generic",
                    choices=list(PROFILES.keys()))
    ap.add_argument("--out", default="log_analysis_out")
    ap.add_argument("--max-events", type=int, default=200)
    args = ap.parse_args()

    p = Path(args.log_file)
    if not p.exists():
        print(f"[ERROR] 文件不存在: {p}", file=sys.stderr)
        sys.exit(2)
    if p.suffix.lower() not in (".log", ".txt", ".csv", ""):
        print(f"[WARN] 非预期扩展名: {p.suffix}，仍按文本处理", file=sys.stderr)

    result = analyze(p, args.profile, args.max_events)
    out_dir = Path(args.out)
    write_outputs(result, out_dir)
    print(f"OK 输出目录: {out_dir.resolve()}")
    print(f"  事件总数: {result['events_total']}  首个异常行: "
          f"{result['first_error']['line_no'] if result['first_error'] else '-'}")


if __name__ == "__main__":
    main()
