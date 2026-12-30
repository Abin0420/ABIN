---
name: tww-packaging-compliance-auditor
description: 产品外包装合规审核。用于核对外包装设计稿、铭牌、说明书、渲染图/照片中的认证标识与强制标注是否符合目标市场最新法规（CE/UKCA、FCC/UL、CCC/SRRC、KC、EAC、RCM、ISED、PSE、BSMI/NCC、INMETRO、NOM、西班牙语市场等），并检查文字错误、型号参数不一致、标识尺寸/格式规范。当用户提供包装设计资料并希望判断"是否合法、有无纰漏、哪里要改"时使用；产出结构化 Excel 问题清单（含法规依据与整改建议）与审核汇总。
agent_created: true
---

# 外包装合规审核

面向产品认证工程师的包装审核工作流：把一份外包装/铭牌/说明书资料，变成一份可交给设计、工厂和认证机构的整改清单。

## 使用场景

- 提供外包装设计稿（PDF/AI/图片）、铭牌、说明书、渲染图照片，要求审核合规性
- 询问"这个包装能不能出货到 X 市场""标识/文字有没有问题""哪些地方不合法"
- 需要按认证清单（CE / FCC / CCC / WEEE / 电池法等）逐条核对并输出问题清单
- 需要检查包装文字错误、型号/参数前后不一致、语言版本缺失

不适用：需要实测才能下结论的电气安全性能、纯财务或商务条款审核。

## 工作流程

### 第 1 步：确认输入

从资料中先提取以下信息；缺失且影响结论时再问用户，能合理假设就在报告里标注"假设"：

| 项 | 说明 | 默认 |
|---|---|---|
| 目标市场 | 欧盟/英国/美国/加拿大/中国/韩国/俄罗斯/澳洲/日本/中国台湾/巴西/墨西哥/西班牙等，可多个 | 必填，缺失则询问 |
| 认证清单 | CE(RED/LVD/EMC/RoHS)、UKCA、WEEE、电池法 2023/1542、UK RoHS/WEEE、FCC ID/SDoC、UL、CCC、SRRC、KC、EAC(TR CU 004/020/037/038)、RCM、ISED、PSE、技适、BSMI/NCC、INMETRO、NOM 等 | 从资料自动识别，识别不全时向用户补充确认 |
| 产品品类 | 消费电子/无线产品、含电池、带电源适配器、儿童类等 | 按资料推断 |
| 电池类型 | 便携式可充电 / 一次性 / 内置不可拆 / 工业 >2kWh 等（决定电池法标签路径） | 按资料推断 |
| 资料形式 | 设计稿 PDF/AI、图片、说明书文本、渲染图 | 自动识别 |
| 审核日期 | 用于判断过渡期条款是否已生效 | 当天日期 |

### 第 2 步：提取资料内容

1. 有 PDF 时先跑文本提取脚本：
   ```bash
   python scripts/extract_packaging_text.py <文件路径> --out <输出目录>
   ```
   输出 `extracted.md`（按页面/坐标组织的文本清单，便于复核文字错误）与 `images/`（页面渲染图，用来核对标识图形与尺寸）。
2. 有图片/AI/设计稿时：直接逐区域读图，记录"在哪个面、什么位置、什么标识、文字原文、估算尺寸"；标注不清就写"需实测尺寸确认"，不要猜。
3. 完成后把结果整理成 `packaging-data.json`（结构见 `assets/packaging-data.schema.json`，含 `product` / `markets` / `batteries` / `marks` / `claims`）。这一步只做"事实记录"，不要把推断填进去。

### 第 3 步：组装审核输入

`packaging-data.json` 需要包含：产品信息、目标市场、电池信息、**实测/识别的标识记录（含尺寸 mm）**、用于文字比对的参数值（型号、容量、功率、电压、制造商、欧代等）。

注意事项：
- 标识记录用 `type` 字段标识类型（如 `"type": "CE"`），**不要**用 `id`（`fcc_id`/`cert_id` 是证书编号，避免冲突）。
- 图形类标识（CE/WEEE/UKCA/RCM/CCC/EAC）用 `present` 布尔值 + `size_mm` 表示；文字类参数放进 `claims` 便于跨语言/跨位置比对。
- 视觉类问题（遮挡、对比度、可读性）写入 `manual_findings`，文字错误写入 `text_errors`；脚本只做确定性匹配。

### 第 4 步：规则校验

```bash
python scripts/check_packaging_rules.py packaging-data.json --out <输出目录> --date 2026-12-29
```

- 输出 `findings.json`，含每条问题的模块、位置、问题、法规依据、严重等级、整改建议、状态（FAIL / WARN / NEED_CONFIRM）。
- 脚本只做确定性判断（存在性、尺寸下限、格式百分比、重音/符号、参数一致性）；**视觉类判断（标识被遮挡、对比度不足、拼写可疑）必须人工复核**，在 findings.json 里补 `manual` 条目。
- 遇不确定条款或新法规：先按 `references/sources.md` 的官方来源联网核实，再下结论；不确定的写 `NEED_CONFIRM` 并说明去向哪个官方数据库确认。

### 第 5 步：输出审核汇总

```bash
python scripts/build_audit_workbook.py findings.json --out <输出目录> --name "<产品型号>-包装合规审核-<日期>.xlsx"
```

工作簿结构（详见 `assets/excel-layout.md`）：

| Sheet | 内容 |
|---|---|
| 审核汇总 | 统计、严重等级分布、审核范围与结论 |
| 问题清单 | **核心交付**：编号/模块/位置/类别/问题描述/依据/严重等级/整改建议/状态 |
| 已通过的检查项 | 通过项留痕，避免"只列问题" |
| 识别到的认证清单 | 从资料识别 + 用户补充的认证矩阵 |
| 原始数据 | 输入 JSON 的摘要，便于复核与追溯 |

### 第 6 步：交付话术

回复用户时给出：审核范围、致命/严重问题条数、Top3 必须整改项（一句话一条）、Excel 路径。不要逐条复述清单。

## 资源

- `references/rules.md` — 全部规则的判定逻辑与参数（脚本与之对应）
- `references/markets/eu-uk.md` — 欧盟/英国：CE、UKCA、WEEE、RoHS、电池法 2023/1542、PPWR、GPSR、ErP、德语 VerpackG
- `references/markets/americas.md` — 美国：FCC、UL、Prop 65、电池；加拿大：ISED、双语；墨西哥：NOM；巴西：INMETRO
- `references/markets/apac.md` — 中国：CCC、SRRC、GB 5296；韩国：KC；日本：PSE、技适；澳洲：RCM；中国台湾地区：BSMI、NCC
- `references/markets/eaeu-misc.md` — 欧亚经济联盟 EAC；西班牙语市场；其他
- `references/rules-data.json` — 结构化规则表（脚本读取）
- `references/sources.md` — 官方来源与更新方法（联网核实入口）
- `assets/packaging-data.schema.json` — 输入数据 schema
- `assets/excel-layout.md` — Excel 输出布局约定
- `scripts/extract_packaging_text.py` — PDF 文本 + 页面渲染提取
- `scripts/check_packaging_rules.py` — 规则校验
- `scripts/build_audit_workbook.py` — Excel 生成

## 规则与边界

- **不编造**法规编号、条款号或尺寸数字；引用必须来自 `references/` 或联网核实到的官方来源，并写到"法规/指令 + 条款或附件"级别。
- **区分"事实"与"推断"**：资料里能看到的写"资料显示"；靠推断的写"假设/待确认"。
- **法规有时效**：条款标注"截至 2026-12 有效"；过期条款（如已废除的 2006/66/EC）只作历史参考，不得作为现行依据。遇到 2027 年后生效的条款写 `WARN/待确认`，不判 FAIL。
- 视觉判断（符号被遮挡、对比度、字体可读性）由人工在 `findings.json` 补录，脚本不臆测。
- 原始资料只读，所有输出写到新目录，不修改用户文件。
- 只审"外包装/铭牌/说明书"相关合规与文字问题；产品本体性能、测试报告真实性不在审核范围，但可提示"需核对证书/DoC 原件"。
- 严重等级四级：`致命`（法律强制项缺失/错误，直接影响市场准入或海关扣留）、`严重`（强制项不规范，可能被要求整改）、`一般`（建议性/渠道要求/可提升项）、`建议`（优化项）。
