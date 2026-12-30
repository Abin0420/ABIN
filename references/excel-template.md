# Excel 双表模板（所需资料清单 / 所需样机数量）

交付物是一份 `.xlsx`，两个工作表，**用建表引擎生成**（不要手搓 openpyxl 替代）。

## 工作表 1：所需资料清单

| 列 | 说明 |
|---|---|
| A 序号 | 自增整数 |
| B 资料名称（合并后） | 去重后的资料名，一资料一行 |
| C 具体要求 / 说明 | 取各认证要求并集；差异写在括号里；无特有要求写「—」 |
| D 交付部门 | 按 `dept-rules.md`；浅色底突出 |

- 第 1 行标题（合并 A1:D1，深蓝底白字）；第 2 行表头（`#4472C4` 底白字）；第 3 行起数据；末行「合计」行，B 列用 `=COUNTA(B3:B{末行})` 自动计数。
- 冻结前 2 行；筛选 `A2:D{末行}`；列宽 A 6 / B 24 / C 52 / D 16；C 列 `wrap`。
- 「具体要求」里不要出现重复的跨认证要求；TELEC 不加警告语、BOM 全英文这类差异必须保留。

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

## 生成方式

1. 建工作目录 `.<输出文件名>.ref/`，写 `spec.mjs`（见 `assets/hrm909-spec.mjs` 起手改）。
2. 构建：

```bash
node "${CODEBUDDY_PLUGIN_ROOT}/skills/workbuddy-sheet-generation/scripts/buildxlsx.mjs" \
  "<work_dir>/spec.mjs" "<output_xlsx>"
```

3. 若报 `EBUSY ... .building-xxx.xlsx`（Windows 下 preview 占用），把 `.building-*.xlsx` 手动 `mv` 成目标文件名即可，产物本身是完整的。
4. 构建后读回核对：sheet 名、行数、合计公式缓存值、部门列无「研发 / 硬件」。

## spec 关键片段

```js
rows.push([{ v: TITLE, style: "title" }, null, null, null]);
rows.push(["序号","资料名称（合并后）","具体要求 / 说明","交付部门"].map(c => ({ v: c, style: "th" })));
DOCS.forEach((d, i) => rows.push([{ v: i + 1, style: "idx" }, { v: d[0], style: "td" }, { v: d[1], style: "tdwrap" }, { v: d[2], style: "dept" }]));
```

合计行、冻结、筛选、合并、列宽、`styles`（title / th / td / tdwrap / dept / idx / num / total / totalnum）照 `assets/hrm909-spec.mjs` 复制即可。
