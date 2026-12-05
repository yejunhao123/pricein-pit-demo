![PriceIn 时点审计：市场曲线在 as-of 光标处截止，右侧未来区域被封锁](docs/pricein-hero.svg)

# PriceIn PIT Demo

[English](README.md) · [简体中文](README.zh-CN.md)

一个离线的回测时点审计工具。只要模拟用了当时还没公开的数据，它就判定不通过。

[运行离线审计](#快速开始) · [阅读实证研究](docs/research/pricein-pit-empirical-study.md) · [Grok 路线图](#用-grok-构建)

[![GitHub Actions CI](https://github.com/yejunhao123/pricein-pit-demo/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/yejunhao123/pricein-pit-demo/actions/workflows/ci.yml) [![Python 3.10 or newer](https://img.shields.io/badge/Python-3.10%2B-3776AB)](pyproject.toml) [![MIT license](https://img.shields.io/badge/License-MIT-238636)](LICENSE)

前视偏差很容易引入，却很难发现。宏观数据还没发布就用了、用了后来修订的版本、信号算出时价格还没收盘、标签从训练集泄漏进测试集——任何一条都会让回测看起来比实际更好。PriceIn 按当时可知的样子重放数据，发现泄漏就让运行失败。

## 你会得到什么

- **一条命令，无需安装。** `python -m pricein_pit_demo` 在 Python 3.10 及以上运行，只用标准库，完全离线：不装包、不下载数据、不需要 API key。
- **四项检查。** 时点可见性、信号先于执行、带 purge 与 embargo 的训练/测试隔离、未来截断不变性。
- **三个故意写错的案例。** 审计必须把它们全部抓住，所以“通过”是有分量的。
- **文本与 JSON 输出**，六个回归测试，CI 覆盖 Python 3.10 与 3.12。

## 研究结论

2023–2025 冻结盲测，评分门槛在打开数据之前就已固定：

- **G1，回撤防御：** 最大回撤比买入持有更浅，**6 个目标中 6 个**达成。
- **G2，相对匹配敞口的择时：** 夏普比率高于静态匹配敞口基准，**4 个核心目标中 0 个**达成。
- **总评：** `FAIL_OR_PARTIAL`。

本仓库的演示使用合成数据。报告总结的是另一套私下运行的历史模拟，无法从这里重跑。它的测试窗口是 752 个交易日，以上涨为主，有剧烈反转，没有长期熊市：G1 说明的是该窗口内回撤更浅，G2 说明的是没有确立相对匹配敞口的风险调整后择时优势。2026+ 的前瞻影子测试仍在进行，尚未通过独立验收。

门槛与结论：[§5.2](docs/research/pricein-pit-empirical-study.md#52-one-shot-frozen-locked-blind-test-20232025-752-nyse-sessions) · 影子状态：[§6](docs/research/pricein-pit-empirical-study.md#6-forward-shadow-window-2026-status) · 局限：[§7](docs/research/pricein-pit-empirical-study.md#7-methodological-limitations--evidence-boundary) · 可复现边界：[§8](docs/research/pricein-pit-empirical-study.md#8-reproduce-the-public-audit) · [研究索引](docs/research/)

![14 秒 PriceIn 演示：合成 CPI 在发布前不可见，原始发布后为 2.50%，修订后为 3.10%，故意泄漏的回测被抓住。](docs/pricein-audit.gif)

*这段 14 秒演示重放合成 CPI 的三个时点：发布前、原始发布后、修订后。*

## 快速开始

克隆后，使用 Python 3.10 或更高版本：

```bash
python -m pricein_pit_demo
```

机器可读输出与回归测试：

```bash
python -m pricein_pit_demo --json
python -m unittest discover -s tests -v
```

四项检查及其反例列在[审计内容](#审计内容)。

### 同一条观测，三个重放时点

对同一条合成 1 月 CPI 观测，在三个时点重放查询。回测能看到什么，取决于它什么时候问：

| 重放时点 | 回测能看到 |
| --- | --- |
| 2 月 10 日，首次发布前 | 无观测 |
| 2 月 20 日，首次发布后 | **2.50%**，原始值 |
| 3 月 20 日，修订后 | **3.10%**，修订值 |

以上数值均为合成。如果 2 月的重放看到了 3.10%，说明回测已经用了当时不可能知道的信息。

## 审计内容

| 不变量 | 排除什么 | 演示如何检验 |
| --- | --- | --- |
| **时点数据可见性** | 使用未发布或事后修订的数据 | 在发布前、发布后、修订后查询同一条观测。 |
| **信号先于执行** | 用还没收盘的价格成交，而信号正需要这个价格 | 强制 `latest input ≤ signal < execution`；拒绝一个故意写成同一根 K 线的成交。 |
| **训练/测试边界隔离** | 让前瞻收益标签跨进测试窗口 | 清除重叠样本并施加 embargo；拒绝一个故意未清除的切分。 |
| **未来截断不变性** | 加入未来数据后，历史信号发生变化 | 在截断数据前后比较同一段历史的输出；抓住一个故意泄漏的信号。 |

```mermaid
flowchart LR
    A["合成观测与修订"] --> B["按时间 t 重放的 SQLite 查询"]
    B --> C["校验时间戳、切分与历史信号"]
    C --> D["文本与 JSON 审计报告"]
    E["故意写错的案例"] --> C
```

<details>
<summary>审计输出示例</summary>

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

这是一份用于审计回测的参考实现，不是交易策略，也不是收益声明。它不包含实时行情源、专有交易逻辑或凭据。通过这些检查，并不证明任意回测没有泄漏。

[MIT 许可证](LICENSE)
