# 错误码与关键词解读指南

## 日志级别约定

| 级别 | 关键词 | 处理方式 |
|---|---|---|
| CRITICAL | HardFault、fault、watchdog、assert、stack overflow、reset cause | 必须定位首个发生的行 |
| ERROR | ERROR、ERR、FAIL、CRC、OOM、under-voltage | 记录并关联前后文 |
| WARN | WARN、WARNING、retry、timeout | 关注是否成片出现 |
| INFO | 常规运行日志 | 仅作时间线背景 |

## 常见断言/错误打印的含义

| 打印 | 含义 | 追查方向 |
|---|---|---|
| `Assertion failed: ...` | 运行时断言 | 断言条件、入参范围 |
| `HardFault` / `Hard fault` | 硬件异常 | 栈、指针、数组越界、外设时钟未开 |
| `Stack overflow` / `stack canary` | 栈溢出 | 任务栈大小、递归、大局部数组 |
| `WDT` / `watchdog` | 看门狗 | 喂狗周期、中断占用、任务饿死 |
| `OOM` / `malloc fail` | 堆不足 | 泄漏、碎片、缓冲区过大 |
| `crc error` / `checksum error` | 校验失败 | 传输干扰、长度错误、Flash 写入 |
| `under-voltage` / `UVLO` / `brownout` | 欠压 | 电源瞬态、电池内阻、负载突变 |

## 分析纪律

1. **先事实后推断**：先列原始行，再写推断。
2. **首个异常优先**：后续 ERROR 往往是首个异常的结果。
3. **证据强度分级**：强 / 中 / 弱；证据不足时写"需补充什么日志/测试"。
4. **不编造**：未出现的错误码、行号、时间戳不得写入结论。
