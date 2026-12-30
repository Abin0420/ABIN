# 官方来源与联网更新方法

> 法规有时效。每次审核前如超过 3 个月未更新，或遇到条款存疑，用以下入口核实后再下结论。

## 欧盟 / 英国

| 法规 | 官方入口 |
|---|---|
| CE 标志（EC 765/2008） | https://eur-lex.europa.eu/eli/reg/2008/765/oj |
| RED 2014/53/EU | https://eur-lex.europa.eu/eli/dir/2014/53/oj |
| LVD 2014/35/EU | https://eur-lex.europa.eu/eli/dir/2014/35/oj |
| EMC 2014/30/EU | https://eur-lex.europa.eu/eli/dir/2014/30/oj |
| RoHS 2011/65/EU | https://eur-lex.europa.eu/eli/dir/2011/65/oj |
| WEEE 2012/19/EU | https://eur-lex.europa.eu/eli/dir/2012/19/oj |
| 电池法规 (EU) 2023/1542 | https://eur-lex.europa.eu/eli/reg/2023/1542/oj |
| GPSR (EU) 2023/988 | https://eur-lex.europa.eu/eli/reg/2023/988/oj |
| PPWR (EU) 2025/40 | https://eur-lex.europa.eu/eli/reg/2025/40/oj |
| ErP (EU) 2019/1782 等 | https://eur-lex.europa.eu/ |
| 英国 UKCA 使用指南 | https://www.gov.uk/guidance/using-the-ukca-marking |
| 英国 CE 标志认可政策 | https://www.gov.uk/guidance/using-the-ukca-marking |

## 美国 / 加拿大

| 法规 | 官方入口 |
|---|---|
| 47 CFR Part 15 / Part 2 | https://www.ecfr.gov/current/title-47 |
| FCC 标识 KDB | https://www.fcc.gov/oet |
| FCC 设备数据库 | https://apps.fcc.gov/oetcf/eas/reports/GenericSearch.cfm |
| UL 标志与 UL 969 | https://www.ul.com |
| California Prop 65 | https://oehha.ca.gov/proposition-65 |
| 美国 CBP 原产地标识 19 USC 1304 | https://www.law.cornell.edu/uscode/text/19/1304 |
| UN 38.3 / IATA DGR | https://www.iata.org |
| 加拿大 ISED 认证 | https://ised-isde.canada.ca |
| 加拿大 CPL 双语标签 | https://laws-lois.justice.gc.ca |

## 亚太 / 其他

| 法规 | 官方入口 |
|---|---|
| 中国 CCC 认证（CNCA） | https://www.cnca.gov.cn |
| 中国 SRRC 无委会 | https://www.srrc.org.cn |
| GB 5296.1 / GB 5296.2 | https://openstd.samr.gov.cn |
| 韩国 KC / 国家技术标准院 | https://www.kats.go.kr |
| 日本 PSE（经济产业省） | https://www.meti.go.jp |
| 日本 技適（总务省） | https://www.tele.soumu.go.jp |
| 澳洲 EESS / RCM | https://www.eess.gov.au |
| 中国台湾地区 BSMI | https://www.bsmi.gov.tw |
| 中国台湾地区 NCC | https://www.ncc.gov.tw |
| 巴西 INMETRO | https://www.gov.br/inmetro |
| 墨西哥 NOM（SE） | https://www.gob.mx/se |
| 欧亚经济联盟 EAC | https://eec.eaeunion.org |

## 联网更新步骤（审核中不确定时）

1. 先看 `references/` 速查表是否有明确条款。
2. 速查表未覆盖或标注"待确认"时，用上述官方入口或联网搜索（关键词：法规编号 + "labelling" / "marking" / "tag" / "mark"）核实。
3. 核实后用"法规 + 条款/附件"写到依据栏；无法核实的写 `NEED_CONFIRM`，并在整改建议中写明"需向 [官方数据库/认证机构] 确认"。
4. 若发现速查表已过时（如某条款已修订），在 findings 中标注"条款可能已更新，需复核"，并在下次更新 `references/`。

## 已废除/已被替代（仅作历史参考，不得作为现行依据）

- 电池指令 **2006/66/EC** → 被 **(EU) 2023/1542** 取代
- EN 60950-1 → 被 EN 62368-1 取代
- 旧版带 S/F 后缀的 CCC 标志 → 2018 年后统一 CCC 标志
