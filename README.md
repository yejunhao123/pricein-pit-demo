![PriceIn point-in-time audit: a market path that stops at the as-of line, with the future region blocked off](docs/pricein-hero.svg)

# PriceIn PIT Demo

An offline point-in-time audit for backtests. It checks for look-ahead bias: whether a simulation only used data that was already public at the moment it made each decision.

[Run the offline audit](#quickstart) · [Read the empirical study](docs/research/pricein-pit-empirical-study.md) · [Grok roadmap](#building-with-grok)

[![GitHub Actions CI](https://github.com/yejunhao123/pricein-pit-demo/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/yejunhao123/pricein-pit-demo/actions/workflows/ci.yml) [![Python 3.10 or newer](https://img.shields.io/badge/Python-3.10%2B-3776AB)](pyproject.toml) [![MIT license](https://img.shields.io/badge/License-MIT-238636)](LICENSE)

A backtest can look good for the wrong reason: it quietly uses information that did not exist yet. A macro number that had not been released, a later revision of that number, a price that had not closed when the signal was computed, or a label that leaks from the training window into the test window. PriceIn replays the data the way it was known at the time, and fails the run when it finds that leak.

## What you get

- **One command, nothing to install.** `python -m pricein_pit_demo` runs offline on Python 3.10 or newer with the standard library only. No packages, no data downloads, no API keys.
- **Four checks.** Point-in-time visibility, signal before execution, train/test isolation with purge and embargo, and future-truncation invariance.
- **Three broken cases on purpose.** The audit has to catch them, so you see a concrete failure instead of a green tick.
- **Text and JSON output**, six regression tests, and CI on Python 3.10 and 3.12.

## What the study found

The frozen 2023–2025 blind test of the drawdown overlay, graded against gates that were fixed before the data was opened:

- **G1, drawdown defence:** shallower maximum drawdown than buy-and-hold on **6 of 6** targets.
- **G2, timing against matched exposure:** higher Sharpe than a static matched-exposure benchmark on **0 of 4** core targets.
- **Overall verdict:** `FAIL_OR_PARTIAL`.

The demo in this repository runs on synthetic data. The report summarizes a separate, privately run historical simulation that cannot be rerun from here. Its test window was 752 sessions, mostly rising, with sharp reversals and no prolonged bear market: read G1 as shallower drawdowns in that window, and G2 as no established risk-adjusted timing advantage over matched exposure. The 2026+ forward shadow is in progress and has not passed independent acceptance.

Gates and verdict: [§5.2](docs/research/pricein-pit-empirical-study.md#52-one-shot-frozen-locked-blind-test-20232025-752-nyse-sessions) · shadow status: [§6](docs/research/pricein-pit-empirical-study.md#6-forward-shadow-window-2026-status) · limitations: [§7](docs/research/pricein-pit-empirical-study.md#7-methodological-limitations--evidence-boundary) · reproducibility boundary: [§8](docs/research/pricein-pit-empirical-study.md#8-reproduce-the-public-audit) · [research index](docs/research/)

![14-second PriceIn demo: a synthetic CPI value stays hidden before release, reads 2.50% after the original publication, reads 3.10% after the revision, and deliberately leaky backtests are caught.](docs/pricein-audit.gif)

*The 14-second demo replays synthetic CPI before release, after the original publication, and after a revision. One offline command runs four audit checks and catches three deliberately broken cases.*

## Quickstart

From a local clone, run the demo with Python 3.10 or newer. No package installation, market data, or API keys required. It reproduces the four checks and the three deliberately broken cases listed in [The audit](#the-audit).

```bash
python -m pricein_pit_demo
```

For machine-readable output and the regression suite:

```bash
python -m pricein_pit_demo --json
python -m unittest discover -s tests -v
```

### One observation, three replay times

Query the same synthetic January CPI observation at three replay times. What the backtest can see depends on when it asks:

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
