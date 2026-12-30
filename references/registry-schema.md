# registry.json 与 events.json 字段（registry-schema.md）

## registry.json

```json
{
  "version": 1,
  "updated": "2026-12-30",
  "events": [
    {
      "id": "eu-red-en18031-20250801",
      "region": "EU",
      "system": "RED",
      "title": "RED 网络安全协调标准 EN 18031 过渡期",
      "summary": "旧证过渡期至 2025-08-01，之后需按 EN 18031 系列评估。",
      "type": "standard_update",
      "mandatory_date": "2025-08-01",
      "date_type": "过渡期截止日",
      "impact": "已获证无线产品需补做网络安全评估",
      "action": "确认在售机型证书状态并排期补测",
      "sources": ["https://eur-lex.europa.eu/..."],
      "confidence": "official",
      "status": "active",
      "first_seen": "2026-12-30",
      "last_seen": "2026-12-30",
      "history": [
        { "date": "2026-12-30", "field": "mandatory_date", "from": null, "to": "2025-08-01" }
      ]
    }
  ]
}
```

字段说明：

| 字段 | 必填 | 说明 |
|---|---|---|
| id | 是 | 去重键：`<region>-<system>-<slug>-<yyyyMMdd>`，slug 用英文/拼音短横 |
| region | 是 | EU / UK / US / CN / KR / JP / TW / AU / CA / MX / BR / EAEU / IN / SA / OTHER |
| system | 是 | CE / RED / EMC / LVD / RoHS / REACH / BAT / ERP / GPSR / PPWR / WEEE / FCC / UL / DOE / PROP65 / CCC / SRRC / GB / KC / PSE / BSMI / NCC / RCM / ISED / INMETRO / NOM / EAC / BIS / OTHER |
| title | 是 | ≤40 字标题 |
| summary | 是 | ≤3 句 |
| type | 是 | `new_regulation` / `amendment` / `standard_update` / `exemption` / `enforcement` / `consultation` / `delay` / `other` |
| mandatory_date | 否 | YYYY-MM-DD，强制/截止日期；无日期留 null |
| date_type | 否 | 批准日 / 发布日 / 生效日 / 强制执行日 / 过渡期截止日 |
| impact | 是 | 受影响产品/认证/是否需补测换证 |
| action | 是 | 动作 + 责任方 + 时间点 |
| sources | 是 | 链接数组 |
| confidence | 是 | `official` / `institution` / `unverified` |
| status | 是 | `active` / `superseded` / `expired` |
| first_seen / last_seen | 是 | 首次/最近出现日期 |
| history | 否 | 字段变更记录（日期/字段/旧值/新值） |

## events.json（当日采集）

```
{
  "date": "2026-12-30",
  "events": [ { ...同 registry 事件字段, 新增事件可省略 history/first_seen } ],
  "unverified": [
    { "claim": "…", "source": "XX公众号", "date": "2026-12-30" }
  ]
}
```

## 去重规则

- 同一法规/标准 = 同一 id 前缀（region+system+slug）；只看 slug 不看日期后缀。
- 合并时若 id 已存在：更新 `last_seen`；若 `mandatory_date`/`status`/`summary` 有变化则写 `history`。
- 不同来源同一事件只保留一条，合并 sources。
- 已生效超过 12 个月的 `active` 事件可标 `expired`，不再进倒计时表。
