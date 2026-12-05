![PriceIn point-in-time audit: a market path that stops at the as-of line, with the future region blocked off](docs/pricein-hero.svg)

# PriceIn PIT Demo

[English](README.md) · [简体中文](README.zh-CN.md)

An offline audit for backtests. PIT means point-in-time: only the data that existed at each moment. A backtest that peeks at the future fails this audit.

[Run the offline audit](#quickstart) · [Read the empirical study](docs/research/pricein-pit-empirical-study.md) · [Grok roadmap](#building-with-grok)

[![GitHub Actions CI](https://github.com/yejunhao123/pricein-pit-demo/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/yejunhao123/pricein-pit-demo/actions/workflows/ci.yml) [![Python 3.10 or newer](https://img.shields.io/badge/Python-3.10%2B-3776AB)](pyproject.toml) [![MIT license](https://img.shields.io/badge/License-MIT-238636)](LICENSE)

A peek is hard to spot, because it makes the result look better: a macro number that had not been released, a later correction of that number, a trade filled at a price that had not closed, an answer from the training set showing up in the test set. PriceIn rebuilds what was knowable at each moment, reruns the backtest on it, and fails the run when it catches a peek.

## What it does

- **One command, nothing to install.** `python -m pricein_pit_demo` runs offline on Python 3.10 or newer with the standard library only. No packages, no downloads, no API keys.
- **Four checks.** What was knowable at the time, signal before fill, training that does not leak into testing, and adding future data must not rewrite history.
- **Three wrong examples, on purpose.** The audit has to catch all three, so a pass means something.
- **Text and JSON output**, six automated tests, run on Python 3.10 and 3.12 by GitHub Actions.

## What the study found

In the 2023–2025 blind test, the pass marks were fixed before the data was opened:

- **G1, shallower drawdowns:** maximum drawdown was shallower than simply holding the asset (buy-and-hold) on **6 of 6** targets.
- **G2, steadier returns:** the Sharpe ratio did not beat a static portfolio held at the same average exposure (matched-exposure benchmark) on **0 of 4** core targets.
- **Verdict:** `FAIL_OR_PARTIAL`.

The demo in this repository runs on synthetic data. The report summarizes a separate, privately run historical simulation that cannot be rerun from here. Its window was 752 trading sessions, mostly rising, with a few sharp drops that quickly reversed, and no prolonged bear market. So G1 shows shallower drawdowns in that window, and G2 shows no proof of steadier returns than holding the same exposure. Observation continues after 2026, and those results have not passed independent review.

Gates and verdict: [§5.2](docs/research/pricein-pit-empirical-study.md#52-one-shot-frozen-locked-blind-test-20232025-752-nyse-sessions) · shadow status: [§6](docs/research/pricein-pit-empirical-study.md#6-forward-shadow-window-2026-status) · limitations: [§7](docs/research/pricein-pit-empirical-study.md#7-methodological-limitations--evidence-boundary) · reproducibility boundary: [§8](docs/research/pricein-pit-empirical-study.md#8-reproduce-the-public-audit) · [research index](docs/research/)

![14-second PriceIn demo: a synthetic CPI value stays hidden before release, reads 2.50% after the original publication, reads 3.10% after the revision, and deliberately leaky backtests are caught.](docs/pricein-audit.gif)

*The 14-second demo replays the same synthetic CPI number at three moments: before release, after the first release, and after the revision.*

## Quickstart

Clone it, and use Python 3.10 or newer:

```bash
python -m pricein_pit_demo
```

For machine-readable output, or to run the automated tests:

```bash
python -m pricein_pit_demo --json
python -m unittest discover -s tests -v
```

The four checks and their wrong examples are listed in [The audit](#the-audit).

### One number, three moments

Ask for the same synthetic January CPI number at three different moments. What the backtest can see depends on when it asks:

| When it asks | What it can see |
| --- | --- |
| Feb 10, before the first release | Nothing |
| Feb 20, after the first release | **2.50%**, the original number |
| Mar 20, after the correction | **3.10%**, the corrected number |

These numbers are synthetic. If a February query already sees 3.10%, the backtest is using information that did not exist yet.

## The audit

| Check | What it prevents | How the demo tests it |
| --- | --- | --- |
| **What was knowable at the time** | Using a number that was not released yet, or a later correction of it | Ask for the same number before release, after release, and after the correction. |
| **Signal before fill** | Filling a trade at a price that had not closed yet | Require `latest input ≤ signal < execution`; reject a deliberately wrong same-bar fill. |
| **Training does not leak into testing** | Future returns from training showing up in the test window | Drop the overlapping samples and leave a gap; reject a deliberately uncleaned split. |
| **Future data must not rewrite history** | Adding later rows changes earlier signals | Compare the same history before and after truncating the data; catch a deliberately leaky signal. |

```mermaid
flowchart LR
    A["Synthetic numbers and corrections"] --> B["Replay as of time t"]
    B --> C["Check timestamps, splits and past signals"]
    C --> D["Text and JSON reports"]
    E["Deliberately wrong examples"] --> C
```

<details>
<summary>Example audit output</summary>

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

## Repository map

| Component | Responsibility |
| --- | --- |
| [`pit_store.py`](pricein_pit_demo/pit_store.py) | Deterministic fixtures and SQLite queries that separate the observation period from the release timestamp. |
| [`leakage_guards.py`](pricein_pit_demo/leakage_guards.py) | Execution ordering, walk-forward isolation, and future-truncation checks. |
| [`cli.py`](pricein_pit_demo/cli.py) | A single offline audit runner with text and JSON output. |
| [`test_pit_demo.py`](tests/test_pit_demo.py) · [CI workflow](.github/workflows/ci.yml) | Positive cases and negative controls, with CI configured for Python 3.10 and 3.12. |

## Building with Grok

The one-command demo audits four ways future information can enter a backtest, and all six regression tests pass on Python 3.10 and 3.12. [CI results](https://github.com/yejunhao123/pricein-pit-demo/actions/runs/47492935028)

The next milestone is to help a researcher go from a failed audit to a reproducible test and a diagnosis they can verify. I plan to build it in two steps.

1. **Grok Build for regression tests.** Use Grok Build to draft tests for a delayed first release, the exact revision timestamp, and execution at the same instant as signal generation. Ship one pair of fixtures for each boundary. In CI, each corrected case must pass and each deliberately leaky negative control must fail the expected check.
2. **Grok API for evidence-backed explanations.** Prototype an optional explainer that reads the structured audit JSON. It will name the failed check, cite the JSON paths and values behind each finding, and flag missing evidence. Validate it on four failure reports, one per audit check, and one incomplete report. The explainer must identify the expected failed check in each complete report, match every citation to its source, and flag the evidence gap in the incomplete report. Running with the explainer enabled, disabled, or unavailable must produce identical deterministic audit JSON and exit codes for the same inputs.

## Scope

This is a reference implementation for auditing a backtest, not a trading strategy or a performance claim. It contains no live market feeds, proprietary trading logic, or credentials. Passing these checks does not prove an arbitrary backtest is free of leakage.

[MIT License](LICENSE)
