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
  <a href="#building-with-grok">Grok roadmap</a>
</p>

**PriceIn PIT Demo is an offline verification harness for financial backtests.** It reconstructs the data available at a historical decision time, then tests four ways future information can slip into a simulation. Each deliberately broken example gives you something more useful than a green check: a concrete failure you can reproduce.

<p align="center">
  <img src="docs/pricein-audit.gif" width="800" alt="14-second PriceIn demo: an unreleased CPI value stays hidden, later revisions arrive in order, and deliberately leaky backtests are caught.">
</p>

**What the demo shows in 14 seconds:** replay a synthetic CPI release as it was known at the time, catch three intentionally broken backtest cases, and reproduce the verdict from one command.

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

**Planned next step: turn audit failures into test cases people can reproduce.**

1. **Grok Build:** expand the regression suite with delayed releases, missing revisions, and events that occur exactly on a time boundary. A useful result is a small, reproducible test that rejects the bad case and accepts the corrected one.
2. **Grok API:** prototype a report assistant that reads the structured audit output, points to the exact failed check and timestamp, and explains the discrepancy. The explanation is generated; the pass/fail verdict stays deterministic.

The current demo does not depend on Grok. These are proposed extensions, not shipped integrations.

## Scope

This is a reference implementation for auditing a backtest, not a trading strategy or a performance claim. It contains no live market feeds, proprietary trading logic, or credentials. Passing these checks does not prove an arbitrary backtest is free of leakage.

[MIT License](LICENSE)
