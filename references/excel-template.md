# Excel 双表模板（所需资料清单 / 所需样机数量）

交付物是一份 `.xlsx`，两个工作表，**用建表引擎生成**（不要手搓 openpyxl 替代）。

## 工作表 1：所需资料清单

| 列 | 说明 |
|---|---|
| A 序号 | 自增整数（按部门分组后重编 1..N） |
| B 资料名称（合并后） | 去重后的资料名，一资料一行 |
| C 具体要求 / 说明 | 取各认证要求并集；差异写在括号里；无特有要求写「—」 |
| D 交付部门 | 按 `dept-rules.md`（纯部门名）；**按部门配专属色块** |

- 第 1 行标题（合并 A1:D1，深蓝底白字）；第 2 行表头（`#4472C4` 底白字）；第 3 行起数据；末行「合计」行，B 列用 `=COUNTA(B3:B{末行})` 自动计数。
- 冻结前 2 行；筛选 `A2:D{末行}`；列宽 A 6 / B 24 / C 52 / D 16；C 列 `wrap`。
- 「具体要求」里不要出现重复的跨认证要求；TELEC 不加警告语、BOM 全英文这类差异必须保留。

### 部门分组与色块（2026-12-31 新增，默认必做）

- **同部门必须连续成块**：30 项资料按交付部门重排，一个部门一段，不允许同部门被别的部门隔开；段内保持原有相对顺序；序号随之重编 1..N。
- 部门段顺序：按项数由多到少，默认 **电子 → 认证 → 产品 → 软件 → 供应商 / 电子 → 质量**。
- **每部门一套色块**：整行 A:D 铺该部门浅底色（tint），D 列部门格用深一档同色系底色（accent）加粗，文字用同色系深色（font）：

| 部门 | 整行浅底 tint | 部门格 accent | 文字 font |
|---|---|---|---|
| 电子 | `#EAF1FB` | `#BDD7EE` | `#1F3864` |
| 认证 | `#FDF0E7` | `#F8CBAD` | `#843C0C` |
| 产品 | `#EDF6E9` | `#C6E0B4` | `#375623` |
| 软件 | `#F1EDF8` | `#D9C9EC` | `#3F3151` |
| 供应商 / 电子 | `#E6F6F4` | `#B7E0DA` | `#1B5E57` |
| 质量 | `#FFF8E1` | `#FFE699` | `#7F6000` |

- 新增部门时顺延配色，色相不重复；表头行、合计行仍用原深蓝 / 浅蓝，不参与部门配色。

## 工作表 2：所需样机数量

| 列 | 说明 |
|---|---|
| A 序号 | 自增整数 |
| B 认证项目 | 按原表写法 |
| C 整机数量（台） | 数字，整机按台 |
| D PCBA数量（块） | 数字，定频板等按块 |
| E 备注 | 原表写法 / 折算说明 / 【需确认】 |

- 第 1 行标题（合并 A1:E1）；第 2 行表头；第 3 行起数据；末行合计：
  - `=SUM(C3:C{末})`、`=SUM(D3:D{末})`
  - 备注列 `="共 "&C{合计}+D{合计}&" 件（整机 "&C{合计}&" 台 ＋ PCBA "&D{合计}&" 块）"`
- 数量为 0 的认证保留行，写 0 并标【需确认】，不删行。
- 冻结前 2 行；筛选 `A2:E{末行}`；列宽 A 6 / B 16 / C 14 / D 15 / E 46；E 列 `wrap`。
- 样机表不按部门分组、不加部门色块。

## 生成方式

1. 建工作目录 `.<输出文件名>.ref/`，写 `spec.mjs`（见 `assets/hrm909-spec.mjs` 起手改）。
2. 构建：

```bash
node "${CODEBUDDY_PLUGIN_ROOT}/skills/workbuddy-sheet-generation/scripts/buildxlsx.mjs" \
  "<work_dir>/spec.mjs" "<output_xlsx>"
```

3. 若报 `EBUSY ... .building-xxx.xlsx`（Windows 下 preview 占用），把 `.building-*.xlsx` 手动 `mv` 成目标文件名即可，产物本身是完整的。
4. 构建后读回核对：sheet 名、行数、合计公式缓存值、部门取值只有 6 个纯部门名、全文无「工程师 / 经理 / 研发 / 硬件」、同部门行连续、各部门底色各不相同。
5. 读回若看到的是旧内容（预览面板缓存），以磁盘文件为准：解压 xlsx 查 `xl/styles.xml` 的 fill 色值与 `xl/worksheets/sheet1.xml` 的 D 列取值。

## spec 关键片段

```js
// 部门分组：dept → 配色（tint 整行浅底 / accent 部门格 / font 字色）
const GROUPS = [
  { dept: "电子", tint: "#EAF1FB", accent: "#BDD7EE", font: "#1F3864" },
  { dept: "认证", tint: "#FDF0E7", accent: "#F8CBAD", font: "#843C0C" },
  { dept: "产品", tint: "#EDF6E9", accent: "#C6E0B4", font: "#375623" },
  { dept: "软件", tint: "#F1EDF8", accent: "#D9C9EC", font: "#3F3151" },
  { dept: "供应商 / 电子", tint: "#E6F6F4", accent: "#B7E0DA", font: "#1B5E57" },
  { dept: "质量", tint: "#FFF8E1", accent: "#FFE699", font: "#7F6000" },
];
// 按组生成三套样式：idx_g0 / td_g0 / dept_g0 …
GROUPS.forEach((g, i) => {
  const k = "g" + i;
  styles["idx_" + k] = { align: "center", valign: "center", border: "thin", fill: g.tint, color: g.font };
  styles["td_" + k] = { align: "left", valign: "center", border: "thin", wrap: true, fill: g.tint, color: g.font };
  styles["dept_" + k] = { bold: true, align: "center", valign: "center", border: "thin", wrap: true, fill: g.accent, color: g.font };
});
// DOCS 已按部门排好：每行 [资料名称, 具体要求, 交付部门]
DOCS.forEach((d, i) => {
  const k = "g" + gIdx[d[2]];
  rows.push([{ v: i + 1, style: "idx_" + k }, { v: d[0], style: "td_" + k }, { v: d[1], style: "td_" + k }, { v: d[2], style: "dept_" + k }]);
});
```

合计行、冻结、筛选、合并、列宽、其余 `styles`（title / th / td / tdwrap / dept / idx / num / total / totalnum）照 `assets/hrm909-spec.mjs` 复制即可。
