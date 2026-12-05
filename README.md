<h1 align="center">PriceIn PIT Demo</h1>

<p align="center"><strong>A point-in-time backtest audit lab for quantitative research.</strong></p>

<p align="center">
  <a href="https://github.com/yejunhao123/pricein-pit-demo/actions/workflows/ci.yml"><img src="https://github.com/yejunhao123/pricein-pit-demo/actions/workflows/ci.yml/badge.svg?branch=main" alt="GitHub Actions CI"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.10%2B-3776AB" alt="Python 3.10 or newer"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-238636" alt="MIT license"></a>
</p>

<p align="center">
  <a href="#quickstart">Quickstart</a> ·
  <a href="#the-audit">The audit</a> ·
  <a href="docs/research/">Research results</a> ·
  <a href="#building-with-grok">Grok roadmap</a>
</p>

**PriceIn PIT Demo is an offline verification harness for financial backtests.** It reconstructs the data available at a historical decision time, then tests four ways future information can slip into a simulation. Each deliberately broken example gives you something more useful than a green check: a concrete failure you can reproduce.

<p align="center">
  <img src="docs/pricein-audit.gif" width="800" alt="14-second PriceIn demo: an unreleased CPI value stays hidden, later revisions arrive in order, and deliberately leaky backtests are caught.">
</p>

**What the demo shows in 14 seconds:** replay a synthetic CPI release as it was known at the time, catch three intentionally broken backtest cases, and reproduce the verdict from one command.

> **[Read the empirical research report →](docs/research/pricein-pit-empirical-study.md)** The frozen 2023–2025 overlay reduced drawdown against buy-and-hold on 6/6 gate targets but did not beat the matched-exposure static benchmark on Sharpe on any of the four core targets. The public demo below reproduces selected audit checks with synthetic data, not the private backtest.

## Quickstart

From a local clone, run the demo with Python 3.10 or newer. No package installation, market data, or API keys required.

```bash
python -m pricein_pit_demo
```

For machine-readable output and the regression suite:

```bash
python -m pricein_pit_demo --json
python -m unittest discover -s tests -v
```

### One observation, three replay times

A macroeconomic observation has two clocks: **what period it describes** and **when its value became knowable**. This synthetic CPI fixture makes the distinction visible:

| Replay time | What the backtest can see |
| --- | --- |
| Feb 10, before first release | No observation |
| Feb 20, after first release | **2.50%**, the original print |
| Mar 20, after revision | **3.10%**, the revised print |

All values above are synthetic. If a February replay sees 3.10%, the backtest is already using information it could not have had.

## The audit

| Invariant | What it rules out | How the demo tests it |
| --- | --- | --- |
| **Point-in-time data visibility** | Using unreleased or later-revised data | Query the same observation before release, after release, and after revision. |
| **Signal before execution** | Simulating a fill at a close that is already needed to compute the signal | Enforce `latest input ≤ signal < execution`; reject a deliberately invalid same-bar fill. |
| **Train/test boundary isolation** | Letting forward-return labels cross into a test window | Purge overlapping samples and apply an embargo; reject a deliberately unpurged split. |
| **Future-truncation invariance** | Changing historical signals when future rows are added | Compare outputs over the same history before and after truncating the data; catch a deliberately leaky signal. |

```mermaid
flowchart LR
    A["Synthetic observations and revisions"] --> B["SQLite replay as of time t"]
    B --> C["Verify timestamps, folds and historical signals"]
    C --> D["Text and JSON audit reports"]
    E["Deliberately broken cases"] --> C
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

The 14-second demo replays synthetic CPI at three points in time. The value is hidden before publication, reads 2.50% from the original release, and reads 3.10% starting at the revision’s publication time. The one-command offline demo audits four ways future information can enter a backtest. All six regression tests pass on Python 3.10 and 3.12. [CI results](https://github.com/yejunhao123/pricein-pit-demo/actions/runs/47492935028)

The next milestone is to help a researcher go from a failed audit to a reproducible test and a diagnosis they can verify. I plan to build it in two steps.

1. **Grok Build for regression tests.** Use Grok Build to draft tests for a delayed first release, the exact revision timestamp, and execution at the same instant as signal generation. Ship one pair of fixtures for each boundary. In CI, each corrected case must pass and each deliberately leaky negative control must fail the expected check.
2. **Grok API for evidence-backed explanations.** Prototype an optional explainer that reads the structured audit JSON. It will name the failed check, cite the JSON paths and values behind each finding, and flag missing evidence. Validate it on four failure reports, one per audit check, and one incomplete report. The explainer must identify the expected failed check in each complete report, match every citation to its source, and flag the evidence gap in the incomplete report. Running with the explainer enabled, disabled, or unavailable must produce identical deterministic audit JSON and exit codes for the same inputs.

## Scope

This is a reference implementation for auditing a backtest, not a trading strategy or a performance claim. It contains no live market feeds, proprietary trading logic, or credentials. Passing these checks does not prove an arbitrary backtest is free of leakage.

[MIT License](LICENSE)
