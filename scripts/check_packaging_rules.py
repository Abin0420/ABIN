#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
外包装合规规则校验脚本
用法: python check_packaging_rules.py packaging-data.json --out <输出目录> [--date YYYY-MM-DD]

输入: packaging-data.json（结构见 assets/packaging-data.schema.json）
输出: findings.json（问题清单 + 通过项 + 统计）
"""
import argparse
import datetime
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RULES_PATH = os.path.join(ROOT, "references", "rules-data.json")


def load_rules():
    with open(RULES_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


class Finding:
    def __init__(self, module, location, category, issue, basis, severity,
                 remediation, status="FAIL", code="", evidence=""):
        self.module = module
        self.location = location
        self.category = category
        self.issue = issue
        self.basis = basis
        self.severity = severity
        self.remediation = remediation
        self.status = status
        self.code = code
        self.evidence = evidence

    def to_dict(self):
        return {
            "module": self.module, "location": self.location,
            "category": self.category, "issue": self.issue,
            "basis": self.basis, "severity": self.severity,
            "remediation": self.remediation, "status": self.status,
            "code": self.code, "evidence": self.evidence,
        }


class Checker:
    def __init__(self, data, rules, audit_date):
        self.data = data
        self.rules = rules
        self.date = audit_date
        self.findings = []
        self.passed = []

    # ---------- helpers ----------
    def add(self, **kw):
        self.findings.append(Finding(**kw))

    def ok(self, module, check, detail):
        self.passed.append({"module": module, "check": check, "detail": detail})

    def marks(self):
        # 标识类型优先用 type（避免与证书编号 id 冲突），兼容旧数据用 id
        return {(m.get("type") or m.get("id")): m for m in self.data.get("marks", [])}

    def has_text(self, needle, locations=None):
        needles = [needle] if isinstance(needle, str) else list(needle)
        for t in self.data.get("texts", []):
            if locations and t.get("location") not in locations:
                continue
            blob = (t.get("text", "") + " " + t.get("translated", "")).lower()
            if any(n.lower() in blob for n in needles):
                return t
        return None

    def market(self, key):
        return key in self.data.get("markets", [])

    # ---------- 通用 ----------
    def check_language(self):
        langs = self.rules.get("language", {})
        texts = self.data.get("texts", [])
        all_text = " ".join((t.get("text", "") + " " + t.get("translated", "")) for t in texts).lower()
        for mk in self.data.get("markets", []):
            if mk not in langs:
                continue
            rule = langs[mk]
            provided = self.data.get("languages", [])
            # 目标语言: 允许 provided 中有该市场对应语言
            need = self._lang_for_market(mk)
            if need is None:
                # EU/GB 为多语言市场，由 texts 中的语言版本进一步判断（此处跳过）
                self.ok("语言/文字", "语言-%s" % mk, "多语言市场，见文字块实际语种")
                continue
            if need and need not in provided:
                sev = rule.get("severity", "严重")
                self.add(module="语言/文字", location="包装整体", category="语言",
                         issue="目标市场 %s 缺少 %s 语言版本" % (mk, need),
                         basis="市场语言要求（%s）" % mk,
                         severity=sev,
                         remediation="补充 %s 版本标签/说明/警示语，多语言包装须覆盖销售国官方语言。" % need,
                         status="FAIL", code="LANG-%s" % mk)
            else:
                self.ok("语言/文字", "语言-%s" % mk, "已提供 %s" % need)

    def _lang_for_market(self, mk):
        return {
            "EU": None, "GB": None, "US": "en", "CA": "fr", "CN": "zh-CN",
            "KR": "ko", "JP": "ja", "AU": "en", "TW": "zh-TW", "BR": "pt",
            "MX": "es", "ES": "es", "EAEU": "ru", "RU": "ru",
        }.get(mk)

    def check_origin(self):
        gr = self.rules.get("generic_rules", {}).get("origin_marking", {})
        markers = gr.get("markers", [])
        found = self.has_text(markers)
        for mk in self.data.get("markets", []):
            if mk in gr.get("required_markets", []):
                if found:
                    self.ok("强制信息", "原产地-%s" % mk, "已标注: %s" % found.get("text", "")[:40])
                else:
                    self.add(module="强制信息", location="包装整体", category="原产地",
                             issue="未找到原产地标注（如 Made in China）",
                             basis="进口国原产地标识要求（如美国 19 USC 1304）",
                             severity=gr.get("severity", "严重"),
                             remediation=gr.get("remediation", "在包装清晰标注原产地。"),
                             status="FAIL", code="ORIGIN")
        # 只报一次即可
        return

    def check_consistency(self):
        claims = self.data.get("claims", {})
        funcs = {
            "model": ("型号", "model_consistency", ["model_on_packaging", "model_on_label", "model_on_manual"]),
            "voltage": ("电压/功率", "voltage_consistency", ["voltage", "voltage_values"]),
            "capacity": ("容量", "capacity_consistency", ["capacity", "capacity_values"]),
        }
        for key, (label, rule_key, paths) in funcs.items():
            vals = claims.get(key)
            if vals is None:
                continue
            if not isinstance(vals, list):
                vals = [vals]
            vset = [str(v).strip() for v in vals if str(v).strip()]
            if len(set(vset)) >= 2:
                rule = self.rules.get("generic_rules", {}).get(rule_key, {})
                self.add(module="一致性", location="包装/说明书", category=label,
                         issue="%s 在不同位置取值不一致: %s" % (label, " | ".join(vset)),
                         basis="包装、说明书与认证文件须一致",
                         severity=rule.get("severity", "严重"),
                         remediation=rule.get("remediation", "统一 %s 写法并核对证书。" % label),
                         status="FAIL", code="CONSIST-%s" % key, evidence="; ".join(vset))
            else:
                self.ok("一致性", label, "一致: %s" % (vset[0] if vset else "未提供"))
        # 型号大小写/空格差异
        mv = claims.get("model")
        if isinstance(mv, list) and len(set(mv)) >= 2:
            norm = set(re.sub(r"[\s\-_]", "", str(x)).lower() for x in mv)
            if len(norm) == 1:
                self.add(module="一致性", location="包装/说明书", category="型号",
                         issue="型号写法不统一（空格/连字符/大小写差异）: %s" % " | ".join(mv),
                         basis="包装与认证文件型号须一致",
                         severity="一般",
                         remediation="统一型号写法，与证书/DoC 完全一致。",
                         status="WARN", code="CONSIST-MODEL-FMT", evidence="; ".join(mv))

    def check_text_errors(self):
        for e in self.data.get("text_errors", []):
            self.add(module="文字校对", location=e.get("location", "包装"),
                     category=e.get("type", "文字错误"),
                     issue=e.get("issue", "文字错误: %s → 建议 %s" % (e.get("text", ""), e.get("suggested", ""))),
                     basis=e.get("basis", "包装文字准确性"),
                     severity=e.get("severity", "一般"),
                     remediation=e.get("remediation", "更正为「%s」。" % e.get("suggested", "")),
                     status="FAIL", code="TEXT", evidence=e.get("text", ""))

    def check_manual(self):
        for m in self.data.get("manual_findings", []):
            self.add(module=m.get("module", "人工复核"), location=m.get("location", ""),
                     category=m.get("category", "人工判定"),
                     issue=m.get("issue", ""), basis=m.get("basis", ""),
                     severity=m.get("severity", "一般"),
                     remediation=m.get("remediation", ""),
                     status=m.get("status", "FAIL"), code="MANUAL",
                     evidence=m.get("evidence", ""))

    # ---------- 市场专项 ----------
    def check_eu(self):
        if not self.market("EU"):
            return
        marks = self.marks()
        # CE
        ce = marks.get("CE")
        if not ce or not ce.get("present"):
            self.add(module="欧盟 CE", location="包装/产品", category="标识缺失",
                     issue="未发现 CE 标志",
                     basis="EC 765/2008 第30条+附件II",
                     severity="致命",
                     remediation=self.rules["marks"]["CE"]["remediation"],
                     status="FAIL", code="EU-CE")
        else:
            self.ok("欧盟 CE", "存在性", "CE 标志存在")
            self._check_size(ce, "CE", "EU-CE-SIZE")
            if ce.get("format_ok") is False:
                self.add(module="欧盟 CE", location=ce.get("location", "包装"), category="格式",
                         issue="CE 标志格式不规范（字母间距/比例异常）",
                         basis="EC 765/2008 附件II",
                         severity="严重",
                         remediation="按 EC 765/2008 附件II 比例重制 CE，间距须正确。",
                         status="FAIL", code="EU-CE-FORMAT")
            if ce.get("on_product") is False and ce.get("product_feasible", True):
                self.add(module="欧盟 CE", location="产品本体", category="位置",
                         issue="CE 仅出现在包装，产品本体未加贴（本体可加贴时应优先产品/铭牌）",
                         basis="EC 765/2008 第30条；各指令加贴要求",
                         severity="严重",
                         remediation="在技术可行时优先将 CE 加贴在产品本体或铭牌上。",
                         status="WARN", code="EU-CE-LOC")

        # WEEE (EEE)
        if self.data.get("product", {}).get("is_eee", True):
            weee = marks.get("WEEE")
            if not weee or not weee.get("present"):
                self.add(module="欧盟 WEEE", location="包装/产品", category="标识缺失",
                         issue="未发现 WEEE 划线垃圾桶符号",
                         basis="WEEE 指令 2012/19/EU 附件IX",
                         severity="致命",
                         remediation=self.rules["marks"]["WEEE"]["remediation"],
                         status="FAIL", code="EU-WEEE")
            else:
                self.ok("欧盟 WEEE", "存在性", "WEEE 符号存在")
                if weee.get("has_bar") is False:
                    self.add(module="欧盟 WEEE", location=weee.get("location", "包装"), category="格式",
                             issue="WEEE 符号缺少下方实心横条（应为 EEW 符号）",
                             basis="EN 50419:2022 / WEEE 2012/19/EU 附件IX",
                             severity="严重",
                             remediation="在划线垃圾桶下方加实心横条，表示 2005-08-13 后投放市场。",
                             status="FAIL", code="EU-WEEE-BAR")

        self._check_eu_battery(marks)
        self._check_gpsr()
        # ErP
        claims = self.data.get("claims", {})
        if claims.get("energy_label_required") and not claims.get("energy_label_present"):
            self.add(module="欧盟 ErP", location="销售包装", category="能效标签",
                     issue="适用能效标签的产品未见能效标签",
                     basis="EU 2019/1782 / 2019/2013 / 2019/2015 等",
                     severity="严重",
                     remediation="在销售包装正面加贴对应能效标签，数据须与备案一致。",
                     status="FAIL", code="EU-ERP")
        # PPWR (WARN)
        if self.date >= datetime.date(2026, 8, 12) and not claims.get("ppwr_marking"):
            self.add(module="欧盟 PPWR", location="包装整体", category="可回收标识",
                     issue="包装未见 PPWR 统一回收标识（2026-08-12 起 PPWR 适用，统一标识实施时间待定）",
                     basis="(EU) 2025/40 包装与包装废弃物法规",
                     severity="一般",
                     remediation="关注实施法案最终版，提前规划包装可回收性与统一标识。",
                     status="WARN", code="EU-PPWR")
        # 德国 LUCID 提示
        if "DE" in self.data.get("markets", []) or self.market("EU"):
            self.ok("欧盟 EPR", "德国 LUCID", "提示：德国 LUCID 为注册义务，渠道可能要求提供注册号")

    def _check_eu_battery(self, marks):
        bat = self.data.get("battery", {})
        if not bat.get("has_battery"):
            return
        # 电池划线垃圾桶符号
        wb = marks.get("WEEE_BATTERY") or marks.get("WEEE")
        sym = marks.get("WEEE_BATTERY") or marks.get("WEEE_BATTERY_SYMBOL")
        if not sym or not sym.get("present"):
            self.add(module="欧盟电池法", location="电池/包装", category="标识缺失",
                     issue="未发现电池划线垃圾桶符号（2025-08-18 起强制）",
                     basis="(EU) 2023/1542 第13条+附件VI",
                     severity="致命",
                     remediation=self.rules["marks"]["WEEE_BATTERY"]["remediation"],
                     status="FAIL", code="EU-BAT-SYMBOL")
        else:
            self.ok("欧盟电池法", "划线垃圾桶", "电池单独收集符号存在")
            if sym.get("has_bar") is True:
                self.add(module="欧盟电池法", location=sym.get("location", "电池"), category="格式",
                         issue="电池划线垃圾桶符号带了横条（电池符号不应带横条，带横条是 WEEE EEE 符号）",
                         basis="(EU) 2023/1542 附件VI",
                         severity="严重",
                         remediation="电池符号应为无横条的划线带轮垃圾桶；WEEE EEE 符号才带横条，两者不可互换。",
                         status="FAIL", code="EU-BAT-BAR")
            ratio = sym.get("ratio_to_cell_area")
            if ratio is not None:
                need = 0.03
                if sym.get("cylindrical"):
                    need = 0.015
                if ratio < need:
                    self.add(module="欧盟电池法", location=sym.get("location", "电池"), category="尺寸",
                             issue="电池符号面积占比 %.2f%% 低于要求 %.1f%%" % (ratio * 100, need * 100),
                             basis="(EU) 2023/1542 第13条及附件VI 尺寸规则",
                             severity="严重",
                             remediation="放大电池划线垃圾桶符号至≥最大侧面积 3%（圆柱≥1.5%）。",
                             status="FAIL", code="EU-BAT-SIZE")
        # 一般信息标签（2026-08-18）
        if self.date >= datetime.date(2026, 8, 18):
            need = ["manufacturer", "battery_type", "production_place", "production_date",
                    "weight", "chemistry"]
            missing = [k for k in need if not bat.get(k)]
            if missing:
                self.add(module="欧盟电池法", location="电池/包装", category="一般信息标签",
                         issue="电池一般信息标签要素缺失: %s" % ", ".join(missing),
                         basis="(EU) 2023/1542 第13条+附件VI A部分（2026-08-18 起）",
                         severity="严重",
                         remediation="补充制造商、类别、生产地点、生产日期（年月）、重量、化学成分等一般信息标签。",
                         status="FAIL", code="EU-BAT-INFO")
            if bat.get("rechargeable") and not bat.get("capacity"):
                self.add(module="欧盟电池法", location="电池/包装", category="容量标注",
                         issue="可充电便携式电池缺容量标注",
                         basis="(EU) 2023/1542 第13条（2026-08-18 起）",
                         severity="严重",
                         remediation="标注容量（如 mAh/Ah/Wh），与规格一致。",
                         status="FAIL", code="EU-BAT-CAP")
            if bat.get("rechargeable") is False and not bat.get("non_rechargeable_marked"):
                self.add(module="欧盟电池法", location="电池/包装", category="不可充电标识",
                         issue="不可充电电池缺少「不可充电」标识与最低平均使用时间",
                         basis="(EU) 2023/1542 第13条（2026-08-18 起）",
                         severity="严重",
                         remediation="标注「不可充电」及特定应用下的最低平均使用时间。",
                         status="FAIL", code="EU-BAT-NONRECH")
        else:
            self.add(module="欧盟电池法", location="电池/包装", category="一般信息标签",
                     issue="2026-08-18 起电池一般信息标签强制，当前尚未生效，请提前准备",
                     basis="(EU) 2023/1542 第13条",
                     severity="一般", remediation="提前准备附件VI A 部分信息标签。",
                     status="WARN", code="EU-BAT-INFO-PRE")

        # 重金属符号
        if bat.get("heavy_metal_exceed") and not bat.get("heavy_metal_symbol_present"):
            self.add(module="欧盟电池法", location="电池/包装", category="重金属符号",
                     issue="电池重金属超阈值但缺少 Cd/Pb/Hg 化学符号",
                     basis="(EU) 2023/1542 附件VI",
                     severity="严重",
                     remediation="在划线垃圾桶符号下方标对应 Cd/Pb/Hg，面积≥符号 1/4。",
                     status="FAIL", code="EU-BAT-HM")

        # QR 码（2027-02-18）
        if self.date >= datetime.date(2027, 2, 18):
            if not bat.get("qr_code"):
                self.add(module="欧盟电池法", location="电池", category="QR 码",
                         issue="电池未附 QR 码（2027-02-18 起强制）",
                         basis="(EU) 2023/1542 第13条第6款",
                         severity="致命",
                         remediation="在所有电池上加 QR 码，链接欧盟符合性声明/尽职调查/废物信息（>2kWh 等链接电池护照）。",
                         status="FAIL", code="EU-BAT-QR")
        else:
            self.add(module="欧盟电池法", location="电池", category="QR 码",
                     issue="2027-02-18 起所有电池须附 QR 码，当前尚未生效，请提前规划",
                     basis="(EU) 2023/1542 第13条第6款",
                     severity="一般", remediation="提前为电池/包装预留 QR 码与落地页。",
                     status="WARN", code="EU-BAT-QR-PRE")

    def _check_gpsr(self):
        claims = self.data.get("claims", {})
        # EU 责任人
        rep = claims.get("eu_responsible_person") or {}
        if not (rep.get("name") and rep.get("address")):
            self.add(module="欧盟 GPSR", location="包装/说明书", category="责任人信息",
                     issue="未发现欧盟责任人（EU Responsible Person）名称与地址",
                     basis="GPSR (EU) 2023/988 第9/11条（2024-12-13 起）",
                     severity="致命",
                     remediation="在包装/随附文件标注 EU 责任人名称、注册商号、邮寄地址、电子邮箱。",
                     status="FAIL", code="EU-GPSR-RP")
        else:
            self.ok("欧盟 GPSR", "EU责任人", "已标注: %s" % rep.get("name", ""))
        if not (rep.get("email")):
            self.add(module="欧盟 GPSR", location="包装/说明书", category="责任人信息",
                     issue="EU 责任人信息缺少电子邮箱",
                     basis="GPSR (EU) 2023/988 第9/11条",
                     severity="严重",
                     remediation="补充 EU 责任人电子邮箱。",
                     status="FAIL", code="EU-GPSR-EMAIL")
        # 制造商
        mfr = claims.get("manufacturer") or {}
        if not (mfr.get("name") and mfr.get("address")):
            self.add(module="欧盟 GPSR", location="包装/铭牌", category="制造商信息",
                     issue="未发现制造商名称与邮寄地址",
                     basis="GPSR (EU) 2023/988 第9条",
                     severity="致命",
                     remediation="在包装/铭牌标注制造商名称与邮寄地址。",
                     status="FAIL", code="EU-GPSR-MFR")
        # 安全警示语言: 若明确标记不符则FAIL；并检查是否存在非目标语言的安全警示
        if claims.get("has_safety_warning") and claims.get("safety_warning_lang_ok") is False:
            self.add(module="欧盟 GPSR", location="包装/说明书", category="安全警示语言",
                     issue="安全警示未以目标成员国官方语言提供",
                     basis="GPSR (EU) 2023/988 第11条",
                     severity="致命",
                     remediation="以销售国官方语言提供警示与安全信息。",
                     status="FAIL", code="EU-GPSR-WARN")

    def check_gb(self):
        if not (self.market("GB") or self.market("UK")):
            return
        marks = self.marks()
        ce = marks.get("CE")
        ukca = marks.get("UKCA")
        has_ce = bool(ce and ce.get("present"))
        has_ukca = bool(ukca and ukca.get("present"))
        if not (has_ce or has_ukca):
            self.add(module="英国 UKCA", location="包装/产品", category="标识缺失",
                     issue="GB 市场既无 CE 也无 UKCA 标志",
                     basis="GOV.UK「Using the UKCA marking」；英国产品安全法规",
                     severity="致命",
                     remediation="GB 市场须有 CE 或 UKCA；建议沿用 CE（GB 无限期承认）或做 UKCA。",
                     status="FAIL", code="GB-MARK")
        else:
            self.ok("英国 UKCA", "准入标志", "已提供 %s" % ("CE" if has_ce else "UKCA"))
        if has_ukca and ukca:
            self._check_size(ukca, "UKCA", "GB-UKCA-SIZE")
            deadline = datetime.datetime(2027, 12, 31, 23, 0, tzinfo=datetime.timezone.utc)
            if ukca.get("location") in ("packaging", "manual", "insert") and \
               datetime.datetime(self.date.year, self.date.month, self.date.day, tzinfo=datetime.timezone.utc) > deadline:
                self.add(module="英国 UKCA", location=ukca.get("location"), category="位置",
                         issue="2027-12-31 后 UKCA 仅贴在包装/随附文件上不符合要求",
                         basis="GOV.UK「Using the UKCA marking」截止 2027-12-31 23:00",
                         severity="严重",
                         remediation="2027-12-31 后 UKCA 须直接印在产品本体或铭牌上。",
                         status="FAIL", code="GB-UKCA-POS")
        claims = self.data.get("claims", {})
        ukrp = claims.get("uk_responsible_person") or {}
        if not (ukrp.get("name") and ukrp.get("address")):
            self.add(module="英国 UKCA", location="包装/说明书", category="UKRP",
                     issue="境外制造商未指定/未标注英国责任人（UKRP）名称与地址",
                     basis="UK 产品安全法规（UKRP 要求）",
                     severity="严重",
                     remediation="指定 UKRP 并在标签/文件标注其名称与地址。",
                     status="FAIL", code="GB-UKRP")
        else:
            self.ok("英国 UKCA", "UKRP", "已标注: %s" % ukrp.get("name", ""))

    def check_us(self):
        if not self.market("US"):
            return
        marks = self.marks()
        claims = self.data.get("claims", {})
        wireless = self.data.get("product", {}).get("wireless", False)
        if wireless:
            fcc = marks.get("FCC_ID")
            if not fcc or not fcc.get("present"):
                self.add(module="美国 FCC", location="包装/产品", category="FCC ID 缺失",
                         issue="无线产品未发现 FCC ID（有意辐射体须 Certification，不能用 SDoC 替代）",
                         basis="47 CFR §2.925 / §15.19；Part 15 认证",
                         severity="致命",
                         remediation=self.rules["marks"]["FCC_ID"]["remediation"],
                         status="FAIL", code="US-FCC-ID")
            else:
                fid = str(fcc.get("fcc_id") or fcc.get("cert_id") or "").strip()
                self.ok("美国 FCC", "FCC ID", "存在: %s" % fid)
                pat = self.rules["marks"]["FCC_ID"]["id_format_regex"]
                if fcc.get("format_ok") is False or not re.match(pat, fid):
                    self.add(module="美国 FCC", location=fcc.get("location", "产品"), category="格式",
                             issue="FCC ID 格式不规范: %s（应为 公司码-产品码）" % fid,
                             basis="47 CFR §2.925",
                             severity="严重",
                             remediation="按 \"FCC ID: XXXXX-XXXXX\" 格式书写，核对证书原文。",
                             status="FAIL", code="US-FCC-FORMAT", evidence=fid)
        else:
            sdoc = marks.get("FCC_SDOC")
            if not sdoc or not sdoc.get("present"):
                self.add(module="美国 FCC", location="包装/说明书", category="SDoC 声明",
                         issue="非无线数字设备未见 FCC SDoC 合规声明",
                         basis="47 CFR §2.1074 / §15.19",
                         severity="严重",
                         remediation="在包装/说明书加入 \"This device complies with Part 15 of the FCC Rules...\" 声明。",
                         status="FAIL", code="US-SDOC")
            else:
                st = sdoc.get("statement", "") or ""
                if "this device complies with part 15" not in st.lower():
                    self.add(module="美国 FCC", location=sdoc.get("location", "包装"), category="SDoC 声明",
                             issue="FCC SDoC 声明文字不完整（缺 \"This device complies with Part 15 of the FCC Rules\"）",
                             basis="47 CFR §15.19",
                             severity="严重",
                             remediation="补全 47 CFR §15.19 标准合规声明文字。",
                             status="FAIL", code="US-SDOC-TEXT")
                else:
                    self.ok("美国 FCC", "SDoC 声明", "声明文字正确")
            rp = claims.get("us_responsible_party") or {}
            if not (rp.get("name") and rp.get("address")):
                self.add(module="美国 FCC", location="包装/说明书", category="Responsible Party",
                         issue="未列出美国境内 Responsible Party 名称与地址",
                         basis="47 CFR §2.1074(a)",
                         severity="严重",
                         remediation="在包装/说明书列出美国境内责任方名称与地址。",
                         status="FAIL", code="US-RP")
        # UL
        ul = marks.get("UL")
        if ul and ul.get("present"):
            if not ul.get("file_number"):
                self.add(module="美国 UL", location=ul.get("location", "包装"), category="UL 文件号",
                         issue="UL 标志缺少文件号（E 号）/型号",
                         basis="UL 969 / UL 标志规范",
                         severity="一般",
                         remediation="在 UL 标志旁标注文件号与型号；仅测试报告不得印列名标志。",
                         status="WARN", code="US-UL-FILE")
            else:
                self.ok("美国 UL", "UL 标志", "存在含文件号")
        # Prop 65
        if claims.get("prop65_required") and not claims.get("prop65_warning_present"):
            self.add(module="美国 Prop65", location="包装/产品", category="警告",
                     issue="加州销售产品未见 Prop 65 警告文字",
                     basis="California Prop 65（Safe Harbor Warning）",
                     severity="严重",
                     remediation="在包装/产品加 Prop 65 警告（含化学物名称与 P65Warnings.ca.gov）。",
                     status="FAIL", code="US-P65")
        elif claims.get("prop65_required") is None:
            self.add(module="美国 Prop65", location="包装/产品", category="警告",
                     issue="是否需 Prop 65 警告未评估",
                     basis="California Prop 65",
                     severity="一般",
                     remediation="对加州销售产品做 Prop 65 评估（测试/供应商声明），按结果决定是否加警告。",
                     status="NEED_CONFIRM", code="US-P65-EVAL")
        # 锂电池运输标记
        if self.data.get("battery", {}).get("has_battery") and not claims.get("un38_3_marking_present"):
            self.add(module="美国电池运输", location="外包装", category="锂电运输标记",
                     issue="锂电池外包装未见 UN 38.3 运输标记/Wh 值",
                     basis="UN 38.3 / IATA DGR 锂电池运输要求",
                     severity="严重",
                     remediation="外包装标注锂电池标记（UN3480/3481）与 Wh 值。",
                     status="WARN", code="US-UN383")

    def check_ca(self):
        if not self.market("CA"):
            return
        marks = self.marks()
        claims = self.data.get("claims", {})
        if self.data.get("product", {}).get("wireless", False):
            ised = marks.get("IC") or marks.get("ISED")
            if not ised or not ised.get("present"):
                self.add(module="加拿大 ISED", location="包装/产品", category="IC ID 缺失",
                         issue="无线产品未发现 IC/ISED ID（IC: XXXX-YYYY）",
                         basis="ISED RSS 标准",
                         severity="致命",
                         remediation="取得 ISED 认证并标注 IC 编号与英法双语合规声明。",
                         status="FAIL", code="CA-ISED")
            else:
                self.ok("加拿大 ISED", "IC ID", "存在")
        # 数字设备声明
        if not claims.get("ices_declaration_present"):
            self.add(module="加拿大 ISED", location="包装/说明书", category="ICES 声明",
                     issue="未见 CAN ICES-3 (B)/NMB-3(B) 声明",
                     basis="ISED ICES-003",
                     severity="严重",
                     remediation="加入英法双语声明：CAN ICES-3 (B)/NMB-3(B)。",
                     status="WARN", code="CA-ICES")
        if not claims.get("bilingual_fr_present"):
            self.add(module="加拿大双语", location="包装", category="双语",
                     issue="包装缺少法语强制信息（加拿大要求英法双语）",
                     basis="加拿大消费包装与标签法（CPL）/ CGSB",
                     severity="严重",
                     remediation="强制信息（产品名称、数量、警示）须英法双语。",
                     status="FAIL", code="CA-BILINGUAL")

    def check_cn(self):
        if not self.market("CN"):
            return
        marks = self.marks()
        claims = self.data.get("claims", {})
        if claims.get("ccc_required"):
            ccc = marks.get("CCC")
            if not ccc or not ccc.get("present"):
                self.add(module="中国 CCC", location="包装/产品", category="CCC 缺失",
                         issue="目录内产品未发现 CCC 标志",
                         basis="强制性产品认证实施规则",
                         severity="致命",
                         remediation=self.rules["marks"]["CCC"]["remediation"],
                         status="FAIL", code="CN-CCC")
            else:
                self.ok("中国 CCC", "CCC", "存在")
                if ccc.get("has_suffix"):
                    self.add(module="中国 CCC", location=ccc.get("location", "产品"), category="旧版标志",
                             issue="CCC 标志带 S/F/EMC 旧版后缀",
                             basis="2018 年后 CCC 统一标志不再带细分后缀",
                             severity="严重",
                             remediation="使用统一 CCC 标志，去除 S/F 后缀。",
                             status="FAIL", code="CN-CCC-OLD")
        if self.data.get("product", {}).get("wireless", False):
            srrc = marks.get("SRRC") or marks.get("CMIIT")
            if not srrc or not srrc.get("present"):
                self.add(module="中国 SRRC", location="包装/产品", category="CMIIT ID 缺失",
                         issue="无线产品未发现 CMIIT ID（SRRC 型号核准）",
                         basis="无线电发射设备型号核准",
                         severity="致命",
                         remediation="取得 SRRC 型号核准并标注 CMIIT ID。",
                         status="FAIL", code="CN-SRRC")
            else:
                self.ok("中国 SRRC", "CMIIT ID", "存在")
        if not claims.get("chinese_label_present"):
            self.add(module="中国标识", location="包装/铭牌", category="中文信息",
                     issue="未见中文产品名称/制造商/型号信息",
                     basis="GB 5296.1 / GB 5296.2",
                     severity="严重",
                     remediation="补充简体中文产品名称、型号、制造商名称地址、执行标准等。",
                     status="FAIL", code="CN-CNINFO")

    def check_kr(self):
        if not self.market("KR"):
            return
        marks = self.marks()
        kc = marks.get("KC")
        if not kc or not kc.get("present"):
            self.add(module="韩国 KC", location="包装/产品", category="KC 缺失",
                     issue="未发现 KC 标志",
                     basis="韩国电气用品及生活用品安全管理法 / 电波法",
                     severity="致命",
                     remediation=self.rules["marks"]["KC"]["remediation"],
                     status="FAIL", code="KR-KC")
        else:
            self.ok("韩国 KC", "KC", "存在")
            if not kc.get("cert_code"):
                self.add(module="韩国 KC", location=kc.get("location", "产品"), category="认证编号",
                         issue="KC 标志缺少认证编号/机构代码",
                         basis="韩国 KC 标识要求",
                         severity="严重",
                         remediation="在 KC 标志旁标注认证编号。",
                         status="FAIL", code="KR-KC-CODE")
        if not self.data.get("claims", {}).get("korean_label_present"):
            self.add(module="韩国 KC", location="包装/铭牌", category="韩文信息",
                     issue="未见韩文产品信息/警示",
                     basis="韩国标签语言要求",
                     severity="严重",
                     remediation="补充韩文产品名称、型号、参数与安全警示。",
                     status="FAIL", code="KR-KRINFO")
        if not self.data.get("claims", {}).get("korea_recycling_mark"):
            self.add(module="韩国包装", location="包装", category="回收标识",
                     issue="未见韩国包装回收标识（재활용마크）",
                     basis="韩国资源循环 / EPR",
                     severity="一般",
                     remediation="按材质加韩国回收标识（材质+回收符号）。",
                     status="WARN", code="KR-RECYC")

    def check_jp(self):
        if not self.market("JP"):
            return
        marks = self.marks()
        claims = self.data.get("claims", {})
        pse = marks.get("PSE_DIAMOND") or marks.get("PSE_CIRCLE") or marks.get("PSE")
        if not pse or not pse.get("present"):
            self.add(module="日本 PSE", location="包装/产品", category="PSE 缺失",
                     issue="未发现 PSE 标志",
                     basis="日本电气用品安全法（DENAN）",
                     severity="致命",
                     remediation="按特定/非特定电气用品类型加贴菱形/圆形 PSE 标志并标注名义名称。",
                     status="FAIL", code="JP-PSE")
        else:
            self.ok("日本 PSE", "PSE", "存在")
            ctype = claims.get("pse_type")
            actual = pse.get("pse_type") or pse.get("type")
            if ctype and actual and ctype != actual:
                self.add(module="日本 PSE", location=pse.get("location", "产品"), category="类型错误",
                         issue="PSE 类型与实际不符（应为 %s，现为 %s）" % (ctype, actual),
                         basis="日本电气用品安全法（特定=菱形/非特定=圆形）",
                         severity="致命",
                         remediation="按下表修正为对应的菱形/圆形 PSE 标志。",
                         status="FAIL", code="JP-PSE-TYPE")
        if self.data.get("product", {}).get("wireless", False):
            gt = marks.get("GITEKI")
            if not gt or not gt.get("present"):
                self.add(module="日本技适", location="包装/产品", category="技適缺失",
                         issue="无线产品未发现技適マーク",
                         basis="日本电波法",
                         severity="致命",
                         remediation="取得技適认证并标技適マーク与 R 编号。",
                         status="FAIL", code="JP-GITEKI")
            else:
                self.ok("日本技适", "技適", "存在")
        if not claims.get("japanese_label_present"):
            self.add(module="日本标识", location="包装/说明书", category="日语",
                     issue="未见日语标签/说明",
                     basis="日本标签语言要求",
                     severity="严重",
                     remediation="补充日语标签与说明书。",
                     status="FAIL", code="JP-JPINFO")

    def check_au(self):
        if not self.market("AU"):
            return
        marks = self.marks()
        rcm = marks.get("RCM")
        if not rcm or not rcm.get("present"):
            self.add(module="澳洲 RCM", location="包装/产品", category="RCM 缺失",
                     issue="未发现 RCM 标志",
                     basis="AS/NZS 4417.1/.2；EESS",
                     severity="致命",
                     remediation=self.rules["marks"]["RCM"]["remediation"],
                     status="FAIL", code="AU-RCM")
        else:
            self.ok("澳洲 RCM", "RCM", "存在")
            self._check_size(rcm, "RCM", "AU-RCM-SIZE")
            if rcm.get("permanent") is False:
                self.add(module="澳洲 RCM", location=rcm.get("location", "包装"), category="附着方式",
                         issue="RCM 非永久附着（可撕贴纸），不符合要求",
                         basis="AS/NZS 4417.1（永久附着）",
                         severity="严重",
                         remediation="RCM 须永久印在产品本体/铭牌，不可用可揭除标签。",
                         status="FAIL", code="AU-RCM-PERM")
        if not self.data.get("claims", {}).get("responsible_supplier"):
            self.add(module="澳洲 RCM", location="包装/铭牌", category="责任供应商",
                     issue="未标注责任供应商（Responsible Supplier）信息/编号",
                     basis="EESS 注册与 AS/NZS 4417.1",
                     severity="严重",
                     remediation="完成 EESS 注册并在标签标注责任供应商信息。",
                     status="WARN", code="AU-SUPPLIER")

    def check_tw(self):
        if not self.market("TW"):
            return
        marks = self.marks()
        claims = self.data.get("claims", {})
        bsmi = marks.get("BSMI")
        if not bsmi or not bsmi.get("present"):
            self.add(module="中国台湾地区 BSMI", location="包装/产品", category="BSMI 缺失",
                     issue="未发现 BSMI 商品检验标识",
                     basis="中国台湾地区《商品检验法》",
                     severity="致命",
                     remediation="加施 BSMI 商品检验标识并标注检验标识号。",
                     status="FAIL", code="TW-BSMI")
        else:
            self.ok("中国台湾地区 BSMI", "BSMI", "存在")
            if not bsmi.get("cert_code"):
                self.add(module="中国台湾地区 BSMI", location=bsmi.get("location", "产品"), category="检验标识号",
                         issue="BSMI 缺检验标识号",
                         basis="商品检验标识规定",
                         severity="严重",
                         remediation="标注 BSMI 检验标识号（R 号）。",
                         status="FAIL", code="TW-BSMI-CODE")
        if self.data.get("product", {}).get("wireless", False):
            ncc = marks.get("NCC")
            if not ncc or not ncc.get("present"):
                self.add(module="中国台湾地区 NCC", location="包装/产品", category="NCC 缺失",
                         issue="无线产品未发现 NCC 认证编号",
                         basis="电信管制射频器材审验",
                         severity="致命",
                         remediation="取得 NCC 审验并标注认证编号。",
                         status="FAIL", code="TW-NCC")
            else:
                self.ok("中国台湾地区 NCC", "NCC", "存在")
        if not claims.get("traditional_chinese_present"):
            self.add(module="中国台湾地区标识", location="包装/铭牌", category="繁体中文",
                     issue="未见繁体中文商品标示",
                     basis="中国台湾地区商品标示规定",
                     severity="严重",
                     remediation="补充繁体中文商品标示（名称、厂商、产地、型号、规格）。",
                     status="FAIL", code="TW-TWINFO")

    def check_br(self):
        if not self.market("BR"):
            return
        marks = self.marks()
        inm = marks.get("INMETRO")
        if not inm or not inm.get("present"):
            self.add(module="巴西 INMETRO", location="包装/产品", category="INMETRO 缺失",
                     issue="未发现 INMETRO 标志",
                     basis="巴西 INMETRO 强制认证",
                     severity="致命",
                     remediation="加贴 INMETRO 标志与认证编号，标签须葡萄牙语。",
                     status="FAIL", code="BR-INMETRO")
        else:
            self.ok("巴西 INMETRO", "INMETRO", "存在")

    def check_mx(self):
        if not self.market("MX"):
            return
        marks = self.marks()
        nom = marks.get("NOM")
        if not nom or not nom.get("present"):
            self.add(module="墨西哥 NOM", location="包装/产品", category="NOM 缺失",
                     issue="未发现 NOM 标志",
                     basis="NOM-024-SCFI-2013",
                     severity="致命",
                     remediation="加贴 NOM 标志并标注标准号，补充西班牙语信息。",
                     status="FAIL", code="MX-NOM")
        else:
            self.ok("墨西哥 NOM", "NOM", "存在")

    def check_eaeu(self):
        if not (self.market("EAEU") or self.market("RU")):
            return
        marks = self.marks()
        eac = marks.get("EAC")
        if not eac or not eac.get("present"):
            self.add(module="欧亚经济联盟 EAC", location="包装/产品", category="EAC 缺失",
                     issue="未发现 EAC 标志",
                     basis="TR CU 技术法规（004/2011 等）",
                     severity="致命",
                     remediation=self.rules["marks"]["EAC"]["remediation"],
                     status="FAIL", code="EAEU-EAC")
        else:
            self.ok("欧亚经济联盟 EAC", "EAC", "存在")
            self._check_size(eac, "EAC", "EAEU-EAC-SIZE")

    def check_es(self):
        if not self.market("ES"):
            return
        if not self.data.get("claims", {}).get("es_packaging_recycling_mark"):
            self.add(module="西班牙包装", location="包装", category="材料回收标识",
                     issue="未见西班牙包装材料回收标识",
                     basis="西班牙 RD 1055/2022 包装与包装废弃物",
                     severity="一般",
                     remediation="按西班牙要求标注包装材料分类/回收标识（黄/蓝/绿/棕桶分类）。",
                     status="WARN", code="ES-RECYC")

    # ---------- 尺寸公共 ----------
    def _check_size(self, mark, mark_id, code):
        rule = self.rules["marks"].get(mark_id, {})
        min_h = rule.get("min_height_mm")
        actual = mark.get("size_mm")
        if actual is None:
            self.add(module="标识尺寸", location=mark.get("location", "包装"), category=mark_id,
                     issue="%s 尺寸未提供，需实测确认是否 ≥%smm" % (mark_id, min_h),
                     basis="%s 标识尺寸要求" % mark_id,
                     severity="一般",
                     remediation="实测标识高度并确保 ≥%smm。" % min_h,
                     status="NEED_CONFIRM", code=code + "-NA")
            return
        if min_h and actual < min_h:
            self.add(module="标识尺寸", location=mark.get("location", "包装"), category=mark_id,
                     issue="%s 高度 %.1fmm 小于要求 %smm" % (mark_id, actual, min_h),
                     basis="%s 标识尺寸要求" % mark_id,
                     severity=rule.get("severity_size", "严重"),
                     remediation="按比例放大 %s 至高度 ≥%smm。" % (mark_id, min_h),
                     status="FAIL", code=code, evidence="%smm" % actual)
        else:
            self.ok("标识尺寸", "%s 尺寸" % mark_id, "%.1fmm ≥ %smm" % (actual, min_h))

    # ---------- 主流程 ----------
    def run(self):
        self.check_language()
        self.check_origin()
        self.check_consistency()
        self.check_text_errors()
        self.check_manual()
        self.check_eu()
        self.check_gb()
        self.check_us()
        self.check_ca()
        self.check_cn()
        self.check_kr()
        self.check_jp()
        self.check_au()
        self.check_tw()
        self.check_br()
        self.check_mx()
        self.check_eaeu()
        self.check_es()
        return self.findings, self.passed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input", help="packaging-data.json")
    ap.add_argument("--out", default=".", help="输出目录")
    ap.add_argument("--date", default=None, help="审核日期 YYYY-MM-DD（默认今天）")
    args = ap.parse_args()

    with open(args.input, "r", encoding="utf-8-sig") as f:
        data = json.load(f)
    rules = load_rules()
    audit_date = datetime.date.fromisoformat(args.date) if args.date else datetime.date.today()

    checker = Checker(data, rules, audit_date)
    findings, passed = checker.run()

    sev_count = {}
    for f in findings:
        sev_count[f.severity] = sev_count.get(f.severity, 0) + 1
    status_count = {}
    for f in findings:
        status_count[f.status] = status_count.get(f.status, 0) + 1

    result = {
        "meta": {
            "audit_date": audit_date.isoformat(),
            "rules_version": rules.get("meta", {}).get("version"),
            "product": data.get("product", {}),
            "markets": data.get("markets", []),
            "languages": data.get("languages", []),
            "marks": data.get("marks", []),
        },
        "summary": {
            "total_findings": len(findings),
            "by_severity": sev_count,
            "by_status": status_count,
            "passed_checks": len(passed),
        },
        "findings": [f.to_dict() for f in findings],
        "passed": passed,
    }

    os.makedirs(args.out, exist_ok=True)
    out_path = os.path.join(args.out, "findings.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print("已生成: %s" % out_path)
    print("问题总数: %d | 等级分布: %s | 状态分布: %s" % (
        len(findings), sev_count, status_count))
    print("通过项: %d" % len(passed))
    for f in findings:
        print("  [%s/%s] %s - %s" % (f.severity, f.status, f.module, f.issue[:60]))


if __name__ == "__main__":
    main()
