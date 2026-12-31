// HRM909 认证所需资料清单 + 样机数量 —— 声明式建表 spec（v2：部门分组 + 色块）
// 部门口径：只用纯部门名（电子 / 认证 / 产品 / 软件 / 质量 / 供应商 / 电子），不含「工程师」「经理」等字眼
// 版式：资料按交付部门分组、同部门连续排列、每个部门一套色块（整行浅底 + 部门格深底）

const TITLE = "HRM909 产品认证所需资料清单";

// 部门分组顺序（按资料数量由多到少）
const GROUPS = [
  { dept: "电子",        tint: "#EAF1FB", accent: "#BDD7EE", font: "#1F3864" },
  { dept: "认证",        tint: "#FDF0E7", accent: "#F8CBAD", font: "#843C0C" },
  { dept: "产品",        tint: "#EDF6E9", accent: "#C6E0B4", font: "#375623" },
  { dept: "软件",        tint: "#F1EDF8", accent: "#D9C9EC", font: "#3F3151" },
  { dept: "供应商 / 电子", tint: "#E6F6F4", accent: "#B7E0DA", font: "#1B5E57" },
  { dept: "质量",        tint: "#FFF8E1", accent: "#FFE699", font: "#7F6000" },
];

// 资料行： [资料名称, 具体要求, 交付部门]（已按部门分组排好）
const DOCS = [
  // —— 电子 ——
  ["电路原理图", "体现所有芯片型号和晶振信息，与方框图对应（CE-RED 写作「电路图」）", "电子"],
  ["PCB Layout", "PCB 板走线图（CE-RED 写作 PCB_Layout）", "电子"],
  ["BOM", "体现所有芯片型号和晶振信息，整合在一个表格中，必须全英文（TELEC 要求体现所有晶振和芯片型号）", "电子"],
  ["产品最高工作频率", "CE-RED 要求，提供产品最高工作频率", "电子"],
  ["天线报告 / 天线规格书", "所有认证项目均需提供天线规格书（通用）；完整天线报告：天线类型、天线制造商信息、天线方向图、天线增益", "电子"],
  ["方框图", "体现所有芯片型号和晶振信息，画出天线并标明频率", "电子"],
  ["位号图", "PCB 板上的元器件位置图", "电子"],
  ["操作描述", "方框图中芯片和晶振工作工程描述，体现型号和晶振信息", "电子"],
  ["关键射频元器件清单", "SRRC 要求（关键射频元器件清单 .doc）", "电子"],
  ["芯片规格书", "所有认证项目均需提供（通用资料），体现所有芯片型号", "电子"],
  // —— 认证 ——
  ["申请表", "按各认证项目使用对应申请表（质检报告、REACH-SVHC 亦需申请表）", "认证"],
  ["定频资料", "定频资料和 SOP 等（KC）；ANATEL 要求定频资料", "认证"],
  ["制造商营业执照", "KC 要求", "认证"],
  ["技术手册", "SRRC 要求（技术手册 .docx）", "认证"],
  ["公司介绍", "SRRC 要求（公司介绍 .docx）", "认证"],
  ["无线电发射设备型号核准申请表（试行）", "SRRC 要求（.docx）", "认证"],
  ["无线电发射设备型号核准承诺书", "SRRC 要求（.docx）", "认证"],
  ["委托书及身份证正反面", "SRRC 要求（.docx）", "认证"],
  ["产品委托加工协议", "SRRC 要求，双方盖公章 + 法人签字（.doc）", "认证"],
  // —— 产品 ——
  ["说明书", "英文说明书；首页体现商标、产品名称、型号；需加警告语（TELEC 不需要警告语）；UKCA/FCC/IC 还要求体现 FCC ID 号；EAC/FAC 可提供英文说明书 / 规格书", "产品"],
  ["标签", "标明尺寸及产品上的位置图；体现 FCC ID 号（TELEC 为 TELEC 标志并标明标志尺寸）；产品大于手掌心时增加 Label 警告语", "产品"],
  ["六面图 + 主板正反面", "SRRC 要求（六面图 + 主板正反面 .docx）", "产品"],
  ["铭牌", "SRRC 要求（铭牌 .docx）", "产品"],
  ["产品序列号", "EAC / FAC 要求", "产品"],
  ["葡语说明书", "ANATEL 要求", "产品"],
  ["产品规格书", "所有认证项目均需提供（通用资料）", "产品"],
  // —— 软件 ——
  ["定频软件", "优先提供（TELEC 明确要求优先提供）", "软件"],
  ["软硬件版本号", "—（EAC/FAC 亦要求提供软硬件版本）", "软件"],
  // —— 供应商 / 电子 ——
  ["电池 IEC/EN62133 报告", "产品带可充电池需提供（UKCA/FCC/IC 为如有电池则提供，没有则不需要）", "供应商 / 电子"],
  ["电源的安规报告", "UKCA / FCC / IC 要求", "供应商 / 电子"],
  // —— 质量 ——
  ["ISO9001", "申请商和制造商都必须有，没有则提供 ISO 文件（TELEC）", "质量"],
  ["葡语 ISO9001", "ANATEL 要求", "质量"],
];

// 样机行： [认证项目, 整机台, PCBA块, 备注]
const SAMPLES = [
  ["CE-RED", 2, 2, "1 台辐射定频＋1 台传导定频（PCBA）、2 台整机（含配件）"],
  ["ROHS", 1, 0, "1 台整机"],
  ["UKCA", 2, 2, "原表写「同CE」，按 CE-RED 样机折算：整机 2 台、PCBA 2 块【需确认】"],
  ["FCC ID", 1, 2, "1 台辐射定频＋1 台传导定频、1 台整机（含配件）"],
  ["TELEC", 1, 2, "1 台辐射定频＋1 台传导定频、1 台整机（含配件）"],
  ["KC", 2, 2, "1 台辐射定频＋1 台传导定频、2 台整机（含配件）"],
  ["IC ID", 1, 2, "原表写「同FCC」，按 FCC ID 样机折算：整机 1 台、PCBA 2 块【需确认】"],
  ["SRRC", 1, 4, "4 台定频（PCBA）、1 台整机（含配件）"],
  ["质检报告", 1, 0, "1 台整机"],
  ["FAC", 0, 0, "原表（FAC/EAC 合并）写「基于英文说明书+CE」，未给样机数量【需确认】"],
  ["EAC", 0, 0, "原表（FAC/EAC 合并）写「基于英文说明书+CE」，未给样机数量【需确认】"],
  ["ANATEL", 2, 2, "2 台传导定频（PCBA）、2 台整机（含配件）"],
  ["REACH-SVHC", 1, 0, "1 台整机（原表「申请表+样品」）"],
];

// ---------- 样式 ----------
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
GROUPS.forEach((g, i) => {
  const k = "g" + i;
  styles["idx_" + k] = { align: "center", valign: "center", border: "thin", fill: g.tint, color: g.font };
  styles["td_" + k] = { align: "left", valign: "center", border: "thin", wrap: true, fill: g.tint, color: g.font };
  styles["dept_" + k] = { bold: true, align: "center", valign: "center", border: "thin", wrap: true, fill: g.accent, color: g.font };
});
const gIdx = {};
GROUPS.forEach((g, i) => { gIdx[g.dept] = i; });

// ---------- Sheet 1：所需资料清单 ----------
const H_DOC = ["序号", "资料名称（合并后）", "具体要求 / 说明", "交付部门"];
const docStart = 3, docEnd = docStart + DOCS.length - 1;

const rows1 = [];
rows1.push([{ v: TITLE, style: "title" }, null, null, null]);
rows1.push(H_DOC.map(c => ({ v: c, style: "th" })));
DOCS.forEach((d, i) => {
  const k = "g" + gIdx[d[2]];
  rows1.push([
    { v: i + 1, style: "idx_" + k },
    { v: d[0], style: "td_" + k },
    { v: d[1], style: "td_" + k },
    { v: d[2], style: "dept_" + k },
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
