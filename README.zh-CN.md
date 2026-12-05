![PriceIn 时点审计：市场曲线在 as-of 光标处截止，右侧未来区域被封锁](docs/pricein-hero.svg)

# PriceIn PIT Demo

[English](README.md) · [简体中文](README.zh-CN.md)

一个离线的回测审计工具。PIT 是 point-in-time 的缩写，意思是“当时能看到的那些数据”。只要回测偷看了未来，这个审计就判它不通过。

[运行离线审计](#快速开始) · [阅读实证研究](docs/research/pricein-pit-empirical-study.md) · [Grok 路线图](#用-grok-构建)

[![GitHub Actions CI](https://github.com/yejunhao123/pricein-pit-demo/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/yejunhao123/pricein-pit-demo/actions/workflows/ci.yml) [![Python 3.10 or newer](https://img.shields.io/badge/Python-3.10%2B-3776AB)](pyproject.toml) [![MIT license](https://img.shields.io/badge/License-MIT-238636)](LICENSE)

偷看未来很难被发现，因为它会让结果看起来更好：用了还没公布的宏观数据，用了后来才修正的数字，按还没收盘的价格成交，把训练时的答案带进了测试。PriceIn 把数据还原成当时只能看到的样子，再跑一遍，抓到偷看就让这次运行失败。

## 它能做什么

- **一条命令，不用装任何东西。** `python -m pricein_pit_demo`，Python 3.10 及以上，只用标准库，完全离线：不装包、不下载数据、不用账号密钥。
- **四项检查。** 当时能看到什么、先算信号再成交、训练不串进测试、补上后面的数据也不改写历史。
- **三个故意写错的例子。** 审计必须把它们全部抓出来，所以显示“通过”才可信。
- **文本和 JSON 两种输出**，六个自动测试，GitHub Actions 会在 Python 3.10 与 3.12 上各跑一遍。

## 研究结论

2023–2025 年做过一次盲测：先把通过标准定下来，再打开数据看结果。

- **G1，回撤更浅：** 最大回撤比一直拿着不动（买入持有）更浅，6 个标的中 6 个都做到。
- **G2，赚得更稳：** 衡量收益稳定性的夏普比率，没有超过“仓位相同、一直不动”的对照组合（匹配敞口基准），4 个核心标的中 0 个超过。
- **总评：** `FAIL_OR_PARTIAL`。

这个仓库里的演示用的是合成数据。研究报告总结的是另一套私下跑的历史模拟，没法从这里重跑。那段时间一共 752 个交易日，大部分在涨，有几次急跌又快速反弹，没有出现长期熊市。所以 G1 只能说明“在这段行情里回撤更浅”，G2 说明的是“没有证明它比同样仓位不动的组合更稳”。2026 年之后还在继续观察，结果还没经过独立验收。

门槛与结论：[§5.2](docs/research/pricein-pit-empirical-study.md#52-one-shot-frozen-locked-blind-test-20232025-752-nyse-sessions) · 影子状态：[§6](docs/research/pricein-pit-empirical-study.md#6-forward-shadow-window-2026-status) · 局限：[§7](docs/research/pricein-pit-empirical-study.md#7-methodological-limitations--evidence-boundary) · 可复现边界：[§8](docs/research/pricein-pit-empirical-study.md#8-reproduce-the-public-audit) · [研究索引](docs/research/)

![14 秒 PriceIn 演示：合成 CPI 在公布前查不到，首次公布后是 2.50%，修订后是 3.10%，故意偷看未来的回测被抓住。](docs/pricein-audit.gif)

*这段 14 秒演示把同一条合成 CPI 在三个时间点重放：公布前、首次公布后、修订后。*

## 快速开始

克隆下来，用 Python 3.10 或更高版本：

```bash
python -m pricein_pit_demo
```

要机器可读的输出，或者跑自动测试：

```bash
python -m pricein_pit_demo --json
python -m unittest discover -s tests -v
```

四项检查和它们的错例列在[四项检查](#四项检查)。

### 同一条数据，三个时间点

对同一条合成的 1 月 CPI，在三个时间点去查。回测能查到什么，取决于它什么时候查：

| 查询时间 | 回测能查到 |
| --- | --- |
| 2 月 10 日，首次公布前 | 什么都查不到 |
| 2 月 20 日，首次公布后 | **2.50%**，原始值 |
| 3 月 20 日，修订后 | **3.10%**，修订值 |

这些数字都是合成的。如果 2 月就查到了 3.10%，说明回测用了当时还不存在的信息。

## 四项检查

| 检查 | 防的是什么 | 怎么验 |
| --- | --- | --- |
| **当时能看到什么** | 用了还没公布、或后来才修正的数据 | 同一条数据在公布前、公布后、修订后各查一次 |
| **先算信号再成交** | 按还没收盘的价格成交 | 要求“输入 ≤ 信号 < 成交”；故意做一个同一根 K 线就成交的错例，必须被拒 |
| **训练不串进测试** | 测试里混进了训练时的未来收益 | 把重叠的样本剔掉并留出间隔；故意做一个不剔除的切分，必须被拒 |
| **补上未来不改写历史** | 补上后面的数据，历史信号就变了 | 截断数据前后各跑一次做对比；故意做一个会变的信号，必须被抓住 |

```mermaid
flowchart LR
    A["合成数据与修订"] --> B["按时间 t 重放查询"]
    B --> C["校验时间戳、切分与历史信号"]
    C --> D["文本与 JSON 报告"]
    E["故意写错的例子"] --> C
```

<details>
<summary>输出示例</summary>

```text
=== PriceIn PIT & Anti-Lookahead Minimal Offline Demo ===
Dataset : synthetic (seed=42, sessions=180, range=2025-01-02..2025-09-10)
Network : disabled (100% offline, Python stdlib only)

[1/4] Point-in-Time Macro Revision Read (SYN_CPI_YOY period=2025-01): PASS
      as_of 2025-02-10 -> None (not yet released)
      as_of 2025-02-20 -> value=0.0250 tag=initial (released 2025-02-13T13:30:00Z)
      as_of 2025-03-20 -> value=0.0310 tag=revised_1 (released 2025-03-13T13:30:00Z)

[2/4] Signal-to-Execution Separation (t -> t+1): PASS
      Audited 179 execution events; all satisfy input <= signal < execution.
      Negative control (same-bar execution bug): CAUGHT

[3/4] Purged & Embargoed Walk-Forward Splits: PASS
      Verified 6 purged walk-forward folds (purge=10d, embargo=5d).
      Negative control (unpurged fold overlap): CAUGHT

[4/4] Future-Truncation Invariance Probe (cutoffs=[60, 120]):
      causal_demo_signal : PASS (max_abs_diff=0.00e+00)
      leaky_demo_signal  : CAUGHT (max_abs_diff=0.3111, first mismatch @ 2025-01-15)

OVERALL VERDICT: ALL INVARIANTS VERIFIED
```

</details>

## 仓库结构

| 组件 | 职责 |
| --- | --- |
| [`pit_store.py`](pricein_pit_demo/pit_store.py) | 确定性合成数据与 SQLite 查询，把观测期与发布时间戳分开。 |
| [`leakage_guards.py`](pricein_pit_demo/leakage_guards.py) | 执行顺序、walk-forward 隔离与未来截断检查。 |
| [`cli.py`](pricein_pit_demo/cli.py) | 单命令离线审计运行器，输出文本与 JSON。 |
| [`test_pit_demo.py`](tests/test_pit_demo.py) · [CI 工作流](.github/workflows/ci.yml) | 正例与反例，CI 配置为 Python 3.10 与 3.12。 |

## 用 Grok 构建

单命令演示审计未来信息进入回测的四种方式，六个回归测试在 Python 3.10 与 3.12 上全部通过。[CI 结果](https://github.com/yejunhao123/pricein-pit-demo/actions/runs/47492935028)

下一个里程碑，是帮研究者从一次失败的审计走到可复现的测试和可核对的诊断。我计划分两步做。

1. **用 Grok Build 写回归测试。** 用 Grok Build 起草三类边界的测试：首次发布延迟、精确的修订时间戳、与信号同一时刻执行。每个边界交付一对夹具。在 CI 中，每个修正后的案例必须通过，每个故意泄漏的反例必须在预期的检查上失败。
2. **用 Grok API 做有证据支撑的解释。** 做一个可选的解释器，读取结构化审计 JSON：指出失败的检查、引用每个结论背后的 JSON 路径与数值、标记缺失的证据。用四份失败报告（每项检查一份）和一份不完整报告来验证。解释器必须在每份完整报告中识别出预期的失败检查，把每条引用对应到来源，并在不完整报告中标记证据缺口。解释器开启、关闭或不可用时，同样的输入必须产生完全一致的审计 JSON 与退出码。

## 适用范围

这是一份用于审计回测的参考实现，不是交易策略，也不是收益声明。它不包含实时行情、专有交易逻辑或账号密钥。通过这些检查，并不证明任意回测没有泄漏。

[MIT 许可证](LICENSE)
