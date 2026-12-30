// HRM909 认证所需资料清单 —— 声明式建表 spec（v2：去重 + 交付部门 + 样机数量）
// 依据：HRM909-产品认证需求清单.xlsx + 技能 cert-docs.md 标准 + 整机/PCBA 判定规则

const TITLE = "HRM909 产品认证所需资料清单（已去重合并）";

// 资料行： [资料名称, 具体要求, 交付部门]
const DOCS = [
  ["说明书", "首页体现商标、产品名称、型号；需加警告语（TELEC 不需要警告语）；UKCA/FCC/IC 还要求体现 FCC ID 号", "产品经理"],
  ["标签", "标明尺寸及产品上的位置图；体现 FCC ID 号（TELEC 为 TELEC 标志并标明尺寸）；产品大于手掌心时增加 Label 警告语", "产品 / 设计"],
  ["电路原理图", "体现所有芯片型号和晶振信息，与方框图对应", "电子"],
  ["PCB Layout", "PCB 板走线图", "电子"],
  ["BOM", "体现所有芯片型号和晶振信息，整合在一个表格中，必须全英文", "电子"],
  ["申请表", "认证申请表（按各认证项目使用对应申请表）", "认证工程师"],
  ["产品最高工作频率", "—", "电子"],
  ["定频软件", "优先提供，含操作手册", "软件"],
  ["定频资料", "定频资料和 SOP 等", "认证工程师"],
  ["天线报告 / 天线规格书", "完整天线报告：天线类型、天线制造商信息、天线方向图、天线增益", "电子"],
  ["电池 IEC/EN62133 报告", "产品带可充电池需提供", "供应商 / 电子"],
  ["方框图", "体现所有芯片型号和晶振信息，画出天线并标明频率", "电子"],
  ["位号图", "PCB 板上的元器件位置图", "电子"],
  ["操作描述", "方框图中芯片和晶振工作工程描述，体现型号和晶振信息", "电子"],
  ["软硬件版本号", "—", "软件"],
  ["电源的安规报告", "—", "供应商 / 电子"],
  ["ISO9001", "申请商和制造商都必须有，没有则提供 ISO 文件", "体系 / 质量"],
  ["制造商营业执照", "—", "申请商"],
  ["六面图 + 主板正反面", "—", "产品 / 设计"],
  ["铭牌", "—", "产品 / 设计"],
  ["技术手册", "—", "认证工程师"],
  ["关键射频元器件清单", "—", "电子"],
  ["公司介绍", "—", "市场 / 申请商"],
  ["无线电发射设备型号核准申请表（试行）", "—", "认证工程师"],
  ["无线电发射设备型号核准承诺书", "—", "认证工程师"],
  ["委托书及身份证正反面", "—", "认证工程师"],
  ["产品委托加工协议", "双方盖公章 + 法人签字", "采购 / 法务"],
  ["产品序列号", "—", "产品"],
  ["葡语说明书", "—", "产品经理"],
  ["葡语 ISO9001", "—", "体系 / 质量"],
];

// 样机行： [认证项目, 整机台, PCBA块, 备注]
const SAMPLES = [
  ["CE-RED", 2, 2, "辐射定频 1＋传导定频 1（PCBA）、整机 2 台（含配件）"],
  ["ROHS", 1, 0, "整机 1 台"],
  ["UKCA", 2, 2, "原表写「同CE」，按 CE 样机计【需确认】"],
  ["FCC ID", 1, 2, "辐射定频 1＋传导定频 1、整机 1 台（含配件）"],
  ["TELEC", 1, 2, "辐射定频 1＋传导定频 1、整机 1 台（含配件）"],
  ["KC", 2, 2, "辐射定频 1＋传导定频 1、整机 2 台（含配件）"],
  ["IC ID", 1, 2, "原表写「同FCC」，按 FCC 样机计【需确认】"],
  ["SRRC", 1, 4, "4 台定频、整机 1 台（含配件）"],
  ["质检报告", 1, 0, "整机 1 台"],
  ["FAC", 0, 0, "原表写「基于英文说明书+CE」，无样机数量【需确认】"],
  ["EAC", 0, 0, "原表写「基于英文说明书+CE」，无样机数量【需确认】"],
  ["ANATEL", 2, 2, "2 台传导定频、整机 2 台（含配件）"],
  ["REACH-SVHC", 1, 0, "整机 1 台"],
];

// ---------- Sheet 1：所需资料清单 ----------
const H_DOC = ["序号", "资料名称（合并后）", "具体要求 / 说明", "交付部门"];
const docStart = 3, docEnd = docStart + DOCS.length - 1;

const rows1 = [];
rows1.push([{ v: TITLE, style: "title" }, null, null, null]);
rows1.push(H_DOC.map(c => ({ v: c, style: "th" })));
DOCS.forEach((d, i) => {
  rows1.push([
    { v: i + 1, style: "idx" },
    { v: d[0], style: "td" },
    { v: d[1], style: "tdwrap" },
    { v: d[2], style: "dept" },
  ]);
});
rows1.push([
  { v: "合计", style: "total" },
  { f: `="共 "&COUNTA(B${docStart}:B${docEnd})&" 项资料"`, style: "total" },
  { v: "—", style: "total" },
  { v: "—", style: "total" },
]);

// ---------- Sheet 2：所需样机数量 ----------
const H_S = ["序号", "认证项目", "整机数量（台）", "PCBA数量（块）", "备注"];
const sStart = 3, sEnd = sStart + SAMPLES.length - 1, sTotal = sEnd + 1;

const rows2 = [];
rows2.push([{ v: "HRM909 所需样机数量（整机 / PCBA）", style: "title" }, null, null, null, null]);
rows2.push(H_S.map(c => ({ v: c, style: "th" })));
SAMPLES.forEach((s, i) => {
  rows2.push([
    { v: i + 1, style: "idx" },
    { v: s[0], style: "td" },
    { v: s[1], style: "num" },
    { v: s[2], style: "num" },
    { v: s[3], style: "tdwrap" },
  ]);
});
rows2.push([
  { v: "合计", style: "total" },
  { v: "—", style: "total" },
  { f: `=SUM(C${sStart}:C${sEnd})`, style: "totalnum" },
  { f: `=SUM(D${sStart}:D${sEnd})`, style: "totalnum" },
  { f: `="共 "&C${sTotal}+D${sTotal}&" 件（整机 "&C${sTotal}&" 台 ＋ PCBA "&D${sTotal}&" 块）"`, style: "total" },
]);

const styles = {
  title: { bold: true, size: 14, fill: "#2F5597", color: "#FFFFFF", align: "center", valign: "center" },
  th: { bold: true, fill: "#4472C4", color: "#FFFFFF", align: "center", valign: "center", border: "thin", wrap: true },
  td: { align: "left", valign: "center", border: "thin", wrap: true },
  tdwrap: { align: "left", valign: "center", border: "thin", wrap: true },
  dept: { align: "center", valign: "center", border: "thin", wrap: true, fill: "#F2F7FC" },
  idx: { align: "center", valign: "center", border: "thin" },
  num: { align: "center", valign: "center", border: "thin", format: "0" },
  total: { bold: true, fill: "#D9E2F3", color: "#1F3864", align: "left", valign: "center", border: "thin" },
  totalnum: { bold: true, fill: "#D9E2F3", color: "#1F3864", align: "center", valign: "center", border: "thin", format: "0" },
};

export default {
  sheets: [
    {
      name: "所需资料清单",
      rows: rows1,
      styles,
      merges: ["A1:D1"],
      freeze: { rows: 2, cols: 0 },
      filter: `A2:D${docEnd}`,
      columns: { A: 6, B: 24, C: 52, D: 16 },
      rowHeights: { "1": 28, "2": 24 },
    },
    {
      name: "所需样机数量",
      rows: rows2,
      styles,
      merges: ["A1:E1"],
      freeze: { rows: 2, cols: 0 },
      filter: `A2:E${sEnd}`,
      columns: { A: 6, B: 16, C: 14, D: 15, E: 46 },
      rowHeights: { "1": 28, "2": 24 },
    },
  ],
};
