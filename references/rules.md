# 规则说明（与 `rules-data.json` / `check_packaging_rules.py` 对应）

> 本文件解释脚本的判定逻辑与参数来源；具体数值以 `rules-data.json` 为准。
> 严重等级：`致命`（法律强制项缺失/错误，直接影响准入或海关）、`严重`、`一般`、`建议`。
> 状态：`FAIL`（违反强制要求）、`WARN`（存在风险或未来生效条款临近）、`NEED_CONFIRM`（证据不足，需人工/官方核实）、`PASS`（通过）。

## 通用判定流程（对所有市场）

### 1. 语言检查
- 对每个目标市场查 `language.<market>`。
- 资料中该市场的文案若**不含**该市场要求的语言文本（如 EU 德语必须有德语、CN 必须有中文、JP 必须有日语），记 `FAIL/严重`。
- 欧美等"多语言包装"允许同一文件含多语；只要包含目标语言即通过。

### 2. 原产地标注
- `generic_rules.origin_marking`：在目标市场的包装文本中匹配 `Made in China` / `原产地` 等；若无 → `FAIL/严重`。

### 3. 一致性检查
- `model_consistency`：`claims.model` 在不同位置（`model_on_label` / `model_on_manual` / `model_on_packaging`）若存在 ≥2 个不同值 → `FAIL/严重`。
- `voltage_consistency`：`claims.voltage` 多个值不一致 → `FAIL/严重`。
- `capacity_consistency`：`claims.capacity` 与 `battery.capacity` 不一致 → `FAIL/严重`。
- **型号大小写/空格差异**（如 `PW-900` vs `PW900`）→ `WARN/一般`，提示统一。

### 4. 文字错误（人工录入）
- 脚本不识别拼写。由审核人在 `packaging-data.json` 的 `text_errors` 数组录入：`{text, location, suggested, type}`，脚本转为 `manual` 条目。
- 常见：错拼、重音符号缺失（葡萄牙语/西班牙语）、单位大小写（`mAh`/`MAH`）、商标名拼错。
- 严重等级：影响强制性信息含义（型号、参数、警示、认证编号）→ `FAIL/严重`；纯文案 → `一般`。

## 市场规则

### EU（欧盟）
1. **CE**：`marks.CE` 存在性 → 无则 `FAIL/致命`；`size_mm < 5` → `FAIL/严重`；`format_ok=false` → `FAIL/严重`；若 `on_product=false` 且 `product_mark_feasible=true` → `WARN/严重`（CE 可贴包装但可行时优先产品）。
2. **WEEE**：`marks.WEEE`/`WEEE_BATTERY` 见下；EEE 产品缺 WEEE 符号 → `FAIL/致命`；符号 `has_bar=false`（EEW 版）→ `FAIL/严重`。
3. **电池法 2023/1542**（仅 `battery.has_battery=true`）：
   - 缺电池划线垃圾桶符号 → `FAIL/致命`（2025-08-18 起强制）；
   - 2026-08-18 后：缺一般信息标签（容量/化学成分/生产日期/制造商等）→ `FAIL/严重`；缺容量标注 → `FAIL/严重`；不可充电电池缺"不可充电"→ `FAIL/严重`；
   - 2027-02-18 后：缺 QR 码 → `FAIL/致命`；之前 → `WARN/一般`（提醒提前准备）；
   - 重金属符号：电池 `heavy_metal_exceed` 为 true 但缺 Cd/Pb/Hg → `FAIL/严重`；
   - 容量与 `claims.capacity` 不一致 → `FAIL/严重`。
4. **GPSR**（2024-12-13 起）：
   - 缺 **EU Responsible Person** 名称+地址 → `FAIL/致命`；
   - 缺制造商名称+邮寄地址 → `FAIL/致命`；
   - 缺电子邮箱 → `WARN/严重`；
   - 安全警示非目标语言 → `FAIL/严重`。
5. **语言**：欧盟目标国语言缺失 → `FAIL/严重`（见通用 1）。
6. **ERP**：若 `claims.energy_label_required=true` 且缺能效标签 → `FAIL/严重`。
7. **PPWR 2025/40**：2026-08-12 起适用；如缺统一回收标识 → `WARN/一般`（不判 FAIL，条文/实施法案待定），需在结论中提示。
8. **德国 LUCID**：提示性 `一般`（注册义务而非印刷标识）。

### GB（英国）
1. **CE 或 UKCA 至少其一**：都没有 → `FAIL/致命`；有 CE → 通过（GB 承认 CE）。
2. 若用 UKCA：尺寸 <5mm → `FAIL/严重`；`packaging_label_deadline` 之后 UKCA 仍仅在包装 → `FAIL/严重`。
3. **UKRP（英国责任人）**：非英国制造商若无 UKRP 名称+地址 → `FAIL/严重`。
4. 语言：无强制（英语），不判。

### US（美国）
1. **无线产品（`product.wireless=true`）**：必须 `FCC_ID`；缺失 → `FAIL/致命`；`id` 不匹配 `id_format_regex` 或 `format_ok=false` → `FAIL/严重`；若只有 SDoC 声明而无 FCC ID → `FAIL/致命`（射频不能替代）。
2. **非无线产品**：`FCC_SDOC` 合规声明必须存在；`statement` 不含 "This device complies with Part 15 of the FCC Rules" → `FAIL/严重`；缺 Responsible Party 美国地址 → `WARN/严重`。
3. **UL**（如宣称）：缺文件号 → `WARN/一般`。
4. **原产地**：无 `Made in China` → `FAIL/严重`。
5. **Prop 65**：`claims.prop65_required=true` 且无警告文字 → `FAIL/严重`；未知是否需评估 → `NEED_CONFIRM/一般`，并给去向（测试/供应商声明）。
6. **锂电池运输**：带锂电池且外包装缺 UN 标记/Wh → `WARN/严重`。
7. 语言：英文警示必需 → 无英文 → `FAIL/严重`。

### CA（加拿大）
1. ISED：无线产品缺 `IC: XXXX-YYYY`（或 ICE 声明）→ `FAIL/致命`；数字设备缺 `CAN ICES-3 (B)/NMB-3(B)` → `WARN/严重`。
2. 双语：英法双语强制信息缺失 → `FAIL/严重`。
3. 原产地、安全认证提示同前。

### CN（中国）
1. CCC：目录内（`claims.ccc_required=true`）缺 CCC → `FAIL/致命`；带 `S/F` 后缀 → `FAIL/严重`。
2. SRRC：无线产品缺 `CMIIT ID` → `FAIL/致命`；缺字面前缀 → `FAIL/严重`。
3. 中文信息：缺中文名称/制造商/型号 → `FAIL/严重`。
4. 原产地（"产地"/"中国制造"）→ 缺 `FAIL/严重`。

### KR（韩国）
1. KC 标志缺失 → `FAIL/致命`；缺认证编号 → `FAIL/严重`。
2. 韩文缺失 → `FAIL/严重`。
3. 包装回收标识（`material: 재활용마크/relang`）缺 → `WARN/一般`。

### JP（日本）
1. PSE 缺失 → `FAIL/致命`；菱形/圆形用错（`pse_type` 与 `claims.pse_type` 不符）→ `FAIL/致命`。
2. 技適：无线产品缺 → `FAIL/致命`；缺 R 编号 → `FAIL/严重`。
3. 日语缺失 → `FAIL/严重`。

### AU（澳大利亚/新西兰）
1. RCM 缺失 → `FAIL/致命`；非永久附着（`permanent=false`）→ `FAIL/严重`；缺责任供应商信息 → `WARN/严重`。
2. 英文 → 若有非英文的强制信息但无英文 → `FAIL/严重`。

### TW（中国台湾地区）
1. BSMI 缺失 → `FAIL/致命`；缺检验标识号 → `FAIL/严重`。
2. 无线产品缺 NCC 编号 → `FAIL/致命`。
3. 繁体中文缺失 → `FAIL/严重`。

### BR / MX / ES / EAEU / RU
- BR：INMETRO 缺失 → 致命；葡语缺失 → 严重。
- MX：NOM 缺失 → 致命；西语缺失 → 严重。
- ES：西语缺失 → 严重；材料回收标识缺失 → `WARN/一般`。
- EAEU/RU：EAC 缺失 → 致命；<5mm → 严重；俄语缺失 → 严重。

## 与日期相关的开关

| 规则 | 生效日 | 生效前 | 生效后 |
|---|---|---|---|
| 电池划线垃圾桶 | 2025-08-18 | — | FAIL |
| 电池一般信息标签/容量 | 2026-08-18 | WARN | FAIL |
| 电池 QR 码 | 2027-02-18 | WARN | FAIL |
| GPSR 责任人 | 2024-12-13 | — | FAIL |
| UKCA 仅贴包装截止 | 2027-12-31 | 允许 | FAIL |
| PPWR 适用 | 2026-08-12 | — | WARN |
| CE 承认（GB） | 2023-08-01 | 需 UKCA | CE 可 |

## 人工补录（`manual`）
在 `packaging-data.json` 的 `manual_findings` 数组添加：
```json
{"module": "视觉", "location": "包装背面", "issue": "...", "basis": "...", "severity": "严重", "remediation": "...", "status": "FAIL"}
```
脚本会把它们并入 findings.json。
