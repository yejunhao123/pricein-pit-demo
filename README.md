# PriceIn PIT Demo

**A reproducibility harness for point-in-time financial research.** Replay what a model could actually have known at each historical decision point, and test whether your backtest accidentally uses future information.

This public demo is a standalone, offline slice of PriceIn. It uses deterministic synthetic data, SQLite, and only the Python 3.10+ standard library. No API keys, downloads, or trading accounts are needed.

## Reproduce the audit

From the repository root, run:

```bash
python -m pricein_pit_demo
python -m pricein_pit_demo --json
python -m unittest discover -s tests -v
```

The first command prints a human-readable audit, the second emits structured results, and the third exercises both valid cases and deliberately broken ones.

## What the demo verifies

| Check | Failure it detects | What to look for |
| --- | --- | --- |
| **Point-in-time revision replay** | Treating a later macroeconomic revision as if it were known on the observation date | A synthetic CPI reading is absent before release, then appears as the original print, and changes only after the revision is published. |
| **Signal-to-execution ordering** | Pricing a trade at a close that was already used to compute the signal | The audit requires `latest input ≤ signal < execution` and rejects a deliberately invalid same-bar fill. |
| **Purged and embargoed walk-forward evaluation** | Forward-looking labels overlapping across train and test windows | Valid folds pass; a deliberately unpurged split is rejected. |
| **Future-truncation invariance** | Earlier outputs changing when later observations are removed | The reference signal is unchanged on the tested prefixes; the deliberately leaky signal is not. |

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

## Where to start in the code

- [`pit_store.py`](pricein_pit_demo/pit_store.py): SQLite point-in-time queries that distinguish the observation period from the release timestamp, plus deterministic fixture generation.
- [`leakage_guards.py`](pricein_pit_demo/leakage_guards.py): timestamps, fold isolation, and prefix-invariance checks.
- [`cli.py`](pricein_pit_demo/cli.py): turns these checks into a single offline command with text and JSON output.
- [`test_pit_demo.py`](tests/test_pit_demo.py): regression tests and negative controls. [CI](.github/workflows/ci.yml) is configured to run the demo and tests on Python 3.10 and 3.12.

## What I plan to build with Grok

Use **Grok Build** to extend the test suite with adversarial fixtures for delayed releases, missing revisions, and boundary-time errors. Then prototype a **Grok API** audit-summary tool that reads the demo’s JSON, cites the specific checks and timestamps behind each finding, and explains failures without changing the underlying verdicts. The deterministic checks would stay the source of truth.

These are planned extensions, not features already shipped. The current demo runs fully offline without Grok.

## Scope and license

This is a verification demo, not a trading strategy or a claim of performance on real markets. It contains no live feeds, proprietary trading logic, or credentials. Passing the included checks does not establish that an arbitrary backtest is free of leakage.

[MIT License](LICENSE)
