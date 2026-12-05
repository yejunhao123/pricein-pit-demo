# pricein-pit-demo

Minimal, **100% offline** demonstration of **Point-in-Time (PIT)** historical data reads and **anti-lookahead** backtest verification guards, using deterministic synthetic data and the Python 3.10+ standard library only (zero external packages, zero network calls, zero API keys).

## Why This Exists

Financial backtests frequently fail in live trading due to subtle temporal leakage:

1. **Macro revision leakage** — querying revised economic releases as if they had been known on the original observation date.
2. **Same-bar execution leakage** — generating a signal after market close and executing at the same close price.
3. **Train/test label overlap** — evaluating multi-day forward targets across adjacent splits without purging and embargoing.
4. **Full-sample leakage** — fitting scalers, means, or regimes over future bars before stepping through historical time.

This repository isolates the core verification primitives behind **PriceIn** into a compact, auditable synthetic demo.

## Quickstart (One Command)

Requires Python 3.10+ with no third-party dependencies:

```bash
python -m pricein_pit_demo
```

For machine-readable JSON output:

```bash
python -m pricein_pit_demo --json
```

### Example Output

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

## Run Tests

```bash
python -m unittest discover -s tests -v
```

## Project Layout

```text
pricein-pit-demo/
├── pricein_pit_demo/
│   ├── pit_store.py        # Bitemporal SQLite PIT store + deterministic synthetic generator
│   ├── leakage_guards.py   # Execution-order, purge/embargo, and future-truncation guards
│   ├── cli.py              # Single-command offline verification runner
│   └── __main__.py         # `python -m pricein_pit_demo` entrypoint
├── tests/
│   └── test_pit_demo.py    # Unit tests covering positive invariants & negative controls
├── .github/workflows/ci.yml
├── pyproject.toml
└── LICENSE                 # MIT
```

## Scope & Disclaimer

- Every series in this demo is **deterministically generated synthetic data** (`seed=42`).
- No proprietary trading strategies, live market feeds, external APIs, or account credentials are included.

## License

[MIT](LICENSE)
