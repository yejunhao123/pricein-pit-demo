# Point-in-Time Governance, Anti-Lookahead Auditing, and Empirical Evaluation of Macro and Sector-Rotation Drawdown Overlays (PriceIn Research Report)

> **Executive Summary**  
> This report documents a point-in-time (PIT) empirical study with evaluation criteria frozen internally of U.S. equity sector-rotation and macro-conditioned dynamic allocation across 22 development years (`2001–2022`) and a frozen, one-shot three-year blind test (`2023–2025`, `752` NYSE sessions). Figures are aggregate historical simulations summarized from archived internal evaluations, including null and negative findings. They have not been independently replicated from the public repository:
>
> - **Track A (Multi-Module Macro-CVaR Allocation Prototype, `2003–2022` Dev Only)**: Only **one of seven** specified hypotheses passed after multiple-testing adjustment (six were testable) (**`H1`** macro-conditioned correlation regime shift, `Holm p = 0.0199`). Net allocation returns **failed** to beat the training-calibrated matched-exposure static benchmark (**`H6`**: `-1.44%/yr` annualized net difference, `p = 0.7207`; White's Reality Check `p = 0.7065`; Hansen's SPA `p = 0.7164`). Quantile calibration degraded (`H5` pinball reduction `-0.000242`), staged re-entry lost to immediate re-entry (`H7`, `p = 0.8903`), and `H3` remained untested due to missing PIT valuation data.
> - **Track B (Sign-Based Equity Sector-Rotation Drawdown Overlay, One-Shot Blind Test `2023–2025`)**: Graded against pre-registered gates `G0–G3`, the frozen overlay received an irrevocable verdict of **`FAIL_OR_PARTIAL`**:
>   - **`G0` (Integrity & Lookahead Audit): PASS** (`10/10` leakage guards passed; zero post-freeze code edits).
>   - **`G1` (Drawdown Defense): PASS (`6/6`)** — reduced maximum drawdown relative to Buy & Hold on all evaluated targets and halved 2025 acute shock drawdowns (e.g., `SOXX` `-34.24% → -13.40%`, `50% QQQ + 50% SOXX` `-28.01% → -12.07%`).
>   - **`G3` (Bull Anti-Whipsaw & Turnover Control): PASS** — kept annual turnover near `1.87x–1.88x` with `77.6%–78.5%` average equity participation on `SPY`/`QQQ`.
>   - **`G2` (Risk-Adjusted Timing vs. Matched-Exposure Static): FAIL (`0/4` core targets; `0/7` overall)** — during a predominantly rising market with sharp reversals and no prolonged bear market in the test window, reactive defensive overlays (including the classical `200`-day moving-average benchmark, which also went `0/5`) lagged static matched-exposure Sharpe due to post-2022 entry lag and V-reversal re-entry lag.
> - **Forward Shadow Window (`2026+`)**: **In progress / not yet independently accepted.** Zero `2026` shadow performance figures are included as formal validation evidence, and no parameters were retuned after unblinding `2023–2025`.

---

## Disclaimer, Data Attribution & License Scope

- **Research Only — Not Investment Advice**: This document is provided strictly for academic, educational, and methodological research purposes. Nothing herein constitutes financial, investment, legal, or tax advice, nor an offer, solicitation, or recommendation to buy, sell, or hold any security, ETF, or investment strategy. All reported backtest and out-of-sample figures are hypothetical aggregate research statistics subject to data, execution, and model limitations; past or simulated performance does not guarantee future results.
- **Scope Separation & Omitted Proprietary Details**: The runnable code in this repository (`pricein_pit_demo/`) operates exclusively on deterministically generated synthetic data. This research note summarizes methodology and aggregate empirical findings from a separate private point-in-time (PIT) research environment; proprietary strategy parameters, exact trading rules, internal source code, and raw data snapshots are intentionally omitted.
- **Third-Party Data & Trademark Notice**: Empirical statistics were derived from historical public market and macroeconomic sources (including U.S. Treasury, Federal Reserve Bank of New York, FRED/ALFRED — inclusive of Moody's corporate spread series, Cboe Volatility Index, Yahoo Finance historical ETF data, and independent exchange quote cross-checks). **No third-party raw data, price series, macro series, or vendor snapshots are redistributed or licensed in this repository.** All trademarks and data copyrights remain the property of their respective owners; citation implies no affiliation or endorsement.
- **License**: Original text and documentation in `docs/research/` are made available under this repository's [MIT License](../../LICENSE), subject to the third-party data exclusions above.

---

## 1. Research Design & Pre-Registered Evaluation Protocol

PriceIn investigates how macroeconomic regimes and U.S. equity-internal cross-sector dispersion relate to conditional drawdown risk across growth, semiconductor, defensive, value, and credit ETFs (`QQQ`, `SOXX`, `SMH`, `XLK`, `VUG`, `ARKK`, `SPY`, `RSP`, `VTV`, `XLP`, `XLU`, `XLV`, `USMV`, `HYG`, `LQD`, and U.S. Treasury proxies). Rather than attempting next-day return prediction, the research program tests whether strictly causal point-in-time signals improve multi-horizon risk management and net risk-adjusted allocation relative to transparent static and trend benchmarks.

### 1.1 Temporal Partitioning & Execution Convention

All formal evaluations obey a frozen research protocol (`pricein-v1`) designed to enforce temporal separation prior to inspecting out-of-sample data:

| Dimension | Specification |
|---|---|
| **Development Window** | `2000-01-01` to `2022-12-31` (`5,787` NYSE sessions, `2000-01-03` to `2022-12-30`; physically truncated in the accepted development snapshot). |
| **Locked Blind-Test Window** | `2023-01-01` to `2025-12-31` (`752` NYSE sessions, `2023-01-03` to `2025-12-31`; strictly one-shot, unblinded only after locking the evaluation criteria internally). |
| **Forward Shadow Window** | `2026-01-01+` — **In progress / not yet independently accepted** (excluded from formal validation claims in this study). |
| **Exchange Calendar & Timezone** | Deterministic standard-library NYSE (`XNYS`, `America/New_York`) calendar encoding historical U.S. DST transitions (pre- and post-2007), scheduled `13:00 ET` early closes (day after Thanksgiving, Christmas Eve, and qualifying July 3 sessions), and ten documented unscheduled closures since 2000 (`2001-09-11..14`, `2004-06-11`, `2007-01-02`, `2012-10-29..30`, `2018-12-05`, `2025-01-09`). |
| **Signal & Execution Clock** | All timestamps normalized to canonical ISO-8601 UTC (`YYYY-MM-DDTHH:MM:SSZ`). Signals are evaluated strictly at official close `+ 15 minutes`; target weights execute at the next trading session's close (`t + 1`), earning their first portfolio return on session `t + 2`. |
| **Return & Cost Accounting** | Simple close-to-close total returns (decimal units). Baseline transaction cost is `5 bps` one-way charged on pre-trade drifted risky-asset turnover (`CASH` incurs `0 bps`), with sensitivity sweeps at `0`, `5`, `10`, and `25 bps` plus delayed execution (`t + 3`). |
| **Cash Benchmark** | Earned USD cash return compounded daily from the latest strictly prior-available U.S. Treasury 3-month par yield (never using same-day rates). |
| **Forecast & Split Parameters** | Horizons `5`, `10`, `20` (primary), and `60` trading days; purged walk-forward splits with `504`-session minimum training window, `63`-session test blocks, full label-horizon purge, and `5`-session embargo. |
| **Multiple-Testing Discipline** | Paired circular block bootstrap (`63`-day primary blocks on multi-decade dev, `21`-day blocks on 3-year blind test), Holm–Bonferroni FWER, Benjamini–Hochberg FDR, White's Reality Check (RC), Hansen's Superior Predictive Ability (SPA), Deflated Sharpe Ratio (DSR), and Probability of Backtest Overfitting (PBO-CSCV), paired with a cumulative development trial ledger (`M = 28`). |

---

## 2. Point-in-Time (PIT) Data Methodology & Anti-Lookahead Framework

A simplified, 100% offline synthetic implementation of the core PIT storage and lookahead verification principles below is available in [`pricein_pit_demo/`](../../pricein_pit_demo/).

### 2.1 Immutable Provenance & Forward Total-Return Reconstruction

1. **Content-Addressed Raw Provenance**: Every raw vendor HTTP payload is stored immutably by cryptographic digest alongside response metadata; existing artifacts are never overwritten in place, and any digest mismatch halts the build.
2. **Forward Unadjusted Total-Return Reconstruction**: Vendor chart histories retroactively split-adjust historical closes and cash dividends. To eliminate implicit backward adjustment and verify corporate-action integrity, both closes and ex-date dividends are unadjusted using the suffix product of strictly subsequent split ratios ($s > t$):
   $$P_{\text{raw}}(t) = P_{\text{split-adj}}(t)\prod_{s > t}\frac{\text{num}_s}{\text{den}_s}, \qquad D_{\text{raw}}(t) = D_{\text{rep}}(t)\prod_{s > t}\frac{\text{num}_s}{\text{den}_s}$$
   Close-to-close simple total returns are then reconstructed forward using the split multiplier $S_t$ effective on session $t$:
   $$r_t = \frac{P_{\text{raw}}(t)\cdot S_t + D_{\text{raw}}(t)}{P_{\text{raw}}(t - 1)} - 1$$
3. **Reconciliation & Cross-Source Verification**:
   - Multi-session calendar gaps are never bridged, and pre-inception dates are never zero-filled.
   - Reconstructed daily total returns are reconciled against vendor adjusted-close return ratios under a hard rejection gate of `5.0e-3`. Across all `22` ETFs over `5,787` development sessions (`2000–2022`), maximum absolute deviation ranged from `0.00` to `5.67e-4` (`QQQ`: `7.09e-5`, `SOXX`: `3.27e-4`, `SPY`: `2.52e-4`, `XLP`: `1.99e-4`; `3/3` split-day continuity checks passed). Across all `15` ETFs over `752` locked blind-test sessions (`2023–2025`), maximum deviation ranged from `6.49e-6` (`ARKK`) to `1.99e-4` (`XLP`), with **`0.0` seam discrepancy** across all `15` ETFs at the `2022-12` development/blind boundary.
   - Independent public exchange quote histories were used solely as a close-price cross-check (never to construct returns), achieving median relative close differences of `1.77e-8` to `2.01e-7` across all `22` development ETFs (well below the `5.0e-3` tolerance).
4. **No-Lookahead USD Cash Accrual**: Daily `CASH` returns over `[t - 1, t]` compound the most recent U.S. Treasury 3-month par yield with observation date $\le t - 1$:
   $$r_{\text{CASH},t} = \left(1 + \frac{r_{\text{prev}}}{100}\right)^{\Delta d_t / 365} - 1$$
   In the development snapshot (`5,786` cash return rows), `0` sessions were uncovered and maximum prior-rate staleness was `3` calendar days (`0` stale sessions exceeding the `10`-day warning threshold).

### 2.2 Multi-Vintage Macro Replay & Restricted-Series Quarantine

1. **ALFRED Month-End Vintage Replay**: Eight revised macroeconomic series (`CPIAUCSL`, `CPILFESL`, `PCEPI`, `GDPC1`, `INDPRO`, `PAYEMS`, `UNRATE`, `WALCL`) were replayed offline from `2,063` month-end ALFRED archive vintages (`2000-01-31` through `2022-12-31`), yielding `15,643` deduplicated PIT observations (`2,945` initial releases and `12,698` genuine revisions). Because ALFRED exposes vintage dates without intraday release timestamps, availability is conservatively stamped at `09:00 ET` on the first NYSE session strictly after each vintage date, and observations past `2022-12-31T23:59:59Z` are physically truncated (including the `2022-12-31` vintage itself, whose next session falls on `2023-01-03`). Pre-archive gaps (`145` early monthly vintages for `PCEPI` before `2000-08-31` and `WALCL` before `2011-07-31`) were verified as permanent archive-start boundaries.
2. **Calendar Hygiene**: `96` non-XNYS vendor prints occurring on NYSE closures were removed, while bond-market holiday gaps (`43–46` days across 23 years) were left uninterpolated.
3. **Strict Quarantine of Non-PIT or Incomplete Series**:
   - Daily Kenneth French factors (`Mkt-RF`, `SMB`, `HML`, `RF`) were downgraded to `restricted` and excluded (`0` rows) from verified snapshots because monthly CRSP restatements lack per-observation historical release instants.
   - Legacy current-vintage revised FRED aggregates were excluded from verified snapshots in favor of ALFRED multi-vintage replays.
   - Free-tier ICE BofA OAS spreads were excluded because available unauthenticated history started inside the locked window (zero `2000–2022` coverage); credit stress diagnostics used full-history Moody's seasoned corporate spreads (available from FRED with next-session `09:00 ET` release stamping) alongside `HYG`/`LQD`.
   - 24/7 cryptocurrency bars (`00:00 UTC`) were excluded due to NYSE `16:00 ET` close incompatibility, and missing PIT historical valuation/earnings baskets were left explicitly empty rather than proxied (causing Hypothesis `H3` to remain untested).
4. **Transparent Disclosure of Pre-Unblinding Raw-Staging Erratum**: A separate internal pre-unblinding read-only review confirmed **`0` post-2022 rows** in the accepted development snapshot (`5,787` sessions, `23` symbols, `111,154` return rows, `81` verified / `0` restricted sources) and **`0` post-2022 rows** across raw ETF price pulls, but identified that raw staging initially retained a full-history Cboe volatility series (truncated during snapshot construction and unused by Track B), quarantined Kenneth French archives, and seven legacy v1 macro staging files extending past the cutoff boundary. Unreferenced non-verified raw archives were physically quarantined and a formal erratum was appended prior to unblinding without altering any frozen model code, trial counts, or pre-registered gates.

### 2.3 Ten-Point Anti-Lookahead Guard Framework (`LG-01`–`LG-10`)

Every formal backtest requires passing ten mandatory automated checks; any single failure invalidates evaluation certification:

| Guard | Verification Objective | Pre-Unblinding Audit Finding & Remediation (Transparent Disclosure) |
|---|---|---|
| **LG-01** | Canonical UTC timestamp monotonicity (`obs <= known <= close+15m < next_close`) and `verified`-only return provenance in formal mode. | Passed on the development and locked test inputs. Snapshot approval default hardened to require `verified` return sources strictly. |
| **LG-02** | Feature availability (`max_input_utc <= signal_utc`), scaler fit strictly before evaluation start, and blocklist against centered rolling, backfill, full-sample scaling/PCA, ex-post labels, and random k-fold. | Passed across dev and blind test. Noted caveat: lineage sampling in Track A requires complete end-to-end coverage via `LG-07`. |
| **LG-03** | Contiguous walk-forward fold boundaries with label-horizon purge plus `5`-session embargo (`66`-session total gap for `t+1` delay and `60`-day max horizon). | Passed (`76` dev folds; blind-test overlay is a zero-fit deterministic rule with causal `2020–2022` warmup). |
| **LG-04** | Train-only parameter scope and forward-filtered regime probabilities (forbidding full-sample smoothing or Viterbi decoding). | Passed (`380` fit records in dev; `1` scope record in blind test). |
| **LG-05** | Strict signal-to-execution separation (`signal_idx < execution_idx < first_return_idx`, `signal_utc < execution_utc`). | Passed (`342` expanding / `419` rolling dev events; `272` blind-test events). |
| **LG-06** | Verified macro publication-lag sanity floor (`released_utc >= period + min_lag`). | Passed. *Caveat*: numeric floors relative to period-start dates are lenient; true PIT protection relies on ALFRED multi-vintage replay (`59–120d` realized lags). |
| **LG-07** | **Black-box future-truncation invariance**: outputs on truncated prefix `[:cutoff]` must match full-run outputs within `atol = 1e-12`. | **Remediated before unblinding**: early Track A dev runs used a narrow prefix probe that omitted downstream forecasting and optimization stages. Upgraded to full end-to-end pipeline prefix probing passing both the full Track A checks and the `2023–2025` blind-test probes. |
| **LG-08** | **Block-permutation negative control**: active timing evaluated under `21`-day block-permuted market returns must not generate spurious positive Sharpe. | **Remediated before unblinding**: early Track A dev runs (`3` draws) did not zero-center risky weights, causing secular positive market drift to produce mechanical positive null Sharpes (`+0.4605`, `+0.4266`, `+0.3361`). Remediated via zero-centered active weights and refits on permuted labels. In the blind test (`15` runs), mean null Sharpe was `+0.216`, with a range of `-0.739` to `+0.965`, passing the frozen diagnostic. |
| **LG-09** | Locked test-set access governance preventing development code from reading post-`2022-12-31` sessions without an explicit audit unlock record. | Passed in dev (`touches_post_dev = False`) and locked blind test (`max_session = 2025-12-31`). |
| **LG-10** | End-to-end reproducibility lineage (protocol version, configuration, trial ledger, approved read-only immutable DB checks). | Passed. Cumulative development trial count explicitly corrected from `8` (in early candidate runs) to **`28`** disclosed trials prior to unblinding. |

---

## 3. Abstracted Model Architectures

In accordance with repository IP boundaries, exact parameter thresholds, lookback tuning constants, voting weights, deadbands, and source implementations are intentionally omitted. Both research tracks are summarized at the methodological level:

- **Track A — Multi-Module Macro-Conditioned CVaR Allocation Prototype**: A walk-forward portfolio engine over `{QQQ, SOXX, XLP, SPY, CASH}` that pairs forward-filtered market regime inference, causal historical-analog scenario retrieval, Filtered Historical Simulation volatility scaling (Barone-Adesi et al., 1999), Bayesian shrinkage toward a volatility-proportional risk-premium prior (Black & Litterman, 1992), and empirical CVaR-constrained optimization on a long-only unlevered simplex (Rockafellar & Uryasev, 2000) with turnover/concentration regularization, conditional stress scaling, staged re-entry governance, and automatic cash fallback.
- **Track B — Sign-Based Equity-Internal Sector-Rotation Drawdown Overlay & Causal RRG Observability Layer**: A zero-fitted-decimal-threshold equity-internal overlay combining multi-horizon relative-strength sign votes across growth, semiconductor, and defensive equity sleeves with a long-horizon structural trend anchor (`Own-200MA`), a symmetric defensive-outflow re-entry mechanism, overlapping short-horizon tranche smoothing (to remove rebalance-calendar phase luck), and a turnover-suppressing rebalance deadband—deliberately excluding duration-sensitive Treasury ratios that fail during inflationary rate-hike bear markets. A companion causal, volatility-standardized four-quadrant Relative Rotation Graph (RRG) engine tracks relative-strength ratio and momentum across beta tiers, credit, and defensive sleeves strictly as a post-close observability diagnostic rather than a high-turnover execution rule.

### Disclosed Cumulative Development Trial Ledger (`M = 28`)

| Research Phase | Logged Trials | Outcome / Disposition |
|---|---:|---|
| Track A engine iterations (`v1 → v2 → v3 → v3.1`, expanding/rolling & ablations) | `12` | Retained as secondary dev study; `v1/v2` failed due to severe risk double-penalization; `v3.1` failed `H6`, RC, and SPA on dev. |
| Track A robustness/noise/delay stress tests (no parameter selection) | `0` (`9` logged separately) | Stress diagnostics only. |
| Intermediate multi-tier high-beta diagnostic guard exploration | `8` | Eliminated as primary execution strategy after insignificant semiconductor timing vs. matched exposure (`p = 0.346`) and `2008–2012` whipsaw drag; retained only as post-close RRG observability layer. |
| Cross-decade equity sector-rotation screening (`2001–2012` vs `2013–2022`) and candidate voting architectures | `8` | Selected sign-based overlay (`Track B`) for frozen one-shot `2023–2025` blind test; structural selection bias across `2001–2022` acknowledged. |
| **Total Disclosed Development Trials** | **`28`** | Pre-registered prior to unblinding `2023–2025`. |

---

## 4. Track A Results: Macro-CVaR Allocation Prototype (`2003–2022` Development Window)

All Track A figures originate from the archived candidate-mode development run (`4,771` out-of-sample walk-forward sessions from `2003-10-24` to `2022-10-06`; `76` purged folds). **Track A was not evaluated in the locked `2023–2025` blind test.**

### 4.1 Early Rolling Iteration Failures & Final v3.1 Benchmarks

Early rolling iterations suffered severe over-conservatism and turnover drag before calibration fixes in v3.1:

| Rolling Iteration | CAGR | Sharpe | Sortino | Calmar | MaxDD | Daily CVaR95 | Avg Risky Exp | Ann. Turnover | False De-risks | Brier | Mean Pinball |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Rolling v1 | 2.60% | 0.173 | 0.237 | 0.097 | -26.71% | 2.03% | 41.00% | 13.12x | 34 | 0.2224 | 0.01382 |
| Rolling v2 | 6.19% | 0.438 | 0.620 | 0.233 | -26.51% | 2.06% | 41.60% | 2.67x | 8 | 0.2232 | 0.01524 |
| Rolling v3.1 | 8.81% | 0.610 | 0.850 | 0.309 | -28.49% | 2.04% | 76.94% | 3.85x | 2 | 0.2168 | 0.01295 |

Comparison of Track A v3.1 (Expanding and Rolling windows) against static, trend, volatility-targeting, and ablation baselines (`N = 4,771`):

| Strategy (Window) | CAGR | Sharpe | Sortino | Calmar | MaxDD | Daily CVaR95 | Up / Down Capture | Avg Risky Exp | Ann. Turnover | False De-risks |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `QQQ` Buy & Hold | 12.62% | 0.605 | 0.852 | 0.236 | -53.41% | 3.25% | 1.000 / 1.000 | 100.00% | 0.05x | 0 |
| `SOXX` Buy & Hold | 10.91% | 0.460 | 0.651 | 0.163 | -66.85% | 4.24% | 1.209 / 1.233 | 100.00% | 0.05x | 0 |
| Fixed `60/20/20` | 9.75% | 0.575 | 0.808 | 0.227 | -42.84% | 2.46% | 0.745 / 0.745 | 80.06% | 0.26x | 0 |
| `200`-Day SMA Baseline | 10.48% | 0.575 | 0.797 | 0.335 | -31.27% | 2.78% | 0.771 / 0.765 | 86.24% | 2.80x | 0 |
| `63`-Day Relative Strength | 9.83% | 0.593 | 0.832 | 0.291 | -33.74% | 2.49% | 0.658 / 0.646 | 80.53% | 6.67x | 6 |
| Volatility Target | 9.32% | 0.566 | 0.786 | 0.265 | -35.16% | 2.33% | 0.754 / 0.759 | 75.91% | 1.69x | 2 |
| Matched-Exposure Static (Exp.) | **10.29%** | 0.585 | 0.820 | 0.241 | -42.75% | 2.60% | 0.767 / 0.763 | 80.62% | 0.78x | 0 |
| **Full Prototype v3.1 (Exp.)** | **9.56%** | **0.727** | **1.008** | **0.625** | **-15.30%** | **1.82%** | 0.552 / 0.534 | 77.07% | 3.69x | 1 |
| Immediate Re-Entry Variant (Exp.) | **10.06%** | **0.756** | **1.052** | **0.639** | -15.73% | 1.84% | 0.562 / 0.542 | 78.10% | 3.78x | 1 |
| Correlation-Structure Only (Exp.) | 9.32% | 0.691 | 0.951 | 0.470 | -19.83% | 1.90% | 0.559 / 0.543 | 77.64% | 4.28x | 0 |
| Macro-Only Ablation (Exp.) | 7.89% | 0.617 | 0.854 | 0.450 | -17.55% | 1.79% | 0.508 / 0.499 | 70.99% | 2.96x | 4 |
| No-Defensive Ablation (Exp.) | 6.90% | 0.531 | 0.727 | 0.342 | -20.17% | 1.84% | 0.503 / 0.502 | 71.25% | 3.61x | 4 |
| Matched-Exposure Static (Roll.) | **9.42%** | 0.520 | 0.728 | 0.180 | -52.37% | 2.76% | 0.793 / 0.799 | 84.69% | 0.39x | 0 |
| **Full Prototype v3.1 (Roll.)** | **8.81%** | **0.610** | **0.850** | **0.309** | **-28.49%** | **2.04%** | 0.593 / 0.586 | 76.94% | 3.85x | 2 |
| Immediate Re-Entry Variant (Roll.) | **8.88%** | **0.612** | **0.853** | **0.312** | -28.49% | 2.05% | 0.601 / 0.593 | 77.54% | 3.86x | 3 |

Key structural findings from Track A:
1. **Risk shaping, not net-return alpha**: Expanding v3.1 reduced maximum drawdown from `-42.75%` (Matched-Exposure Static) to `-15.30%`, lifting Sharpe from `0.585` to `0.727`, **yet delivered `-0.73%/yr` lower geometric CAGR (`9.56%` vs `10.29%`) and `-1.44%/yr` lower arithmetic mean daily net return**.
2. **Severe window-choice sensitivity**: Switching from Expanding to Rolling windows nearly doubled maximum drawdown (`-15.30% → -28.49%`) and dropped Sharpe by `-0.117` (`0.727 → 0.610`), barely matching `QQQ` Buy & Hold (`0.605`).
3. **Staged re-entry failed**: Under both Expanding and Rolling windows, removing the staged re-entry governor (`Immediate Re-Entry Variant`) strictly outperformed the full model on CAGR, Sharpe, Sortino, and Calmar.

### 4.2 Pre-Registered Hypothesis Tests (`H1`–`H7`) & Multiplicity Diagnostics

| Hypothesis | Pre-Registered Claim | Observed Statistic & 95% CI | Raw `p` | Holm `p` (FWER) | BH `q` (FDR) | Verdict |
|---|---|---|---:|---:|---:|---|
| **H1** | Macro-conditioned correlation regime shift | Pearson `0.7164` (high stress) vs `0.5365` (low), `abs_diff = +0.1798`; Spearman `0.6322` vs `0.4946` | **0.00332** | **0.01993** | **0.01993** | **PASS** |
| **H2** | Defensive relative-strength lead (Brier) | `brier_reduction = +0.01173`, CI `[+0.00126, +0.02366]` | 0.03491 | 0.17456 | 0.10474 | **FAIL** (fails Holm & BH) |
| **H3** | Risk transmission (valuation → semis → tech) | Missing PIT historical valuation basket | `NaN` | `NaN` | `NaN` | **UNTESTED** |
| **H4** | Systemic stress interaction (credit/liq × defensive RS) | `brier_reduction = +0.00140`, CI `[-0.01033, +0.01115]` | 0.42394 | 1.00000 | 0.84788 | **FAIL** |
| **H5** | Conditional quantile/pinball loss improvement | `pinball_reduction = -0.000242` (**worse than baseline**), CI `[-0.000759, +0.000293]` | 0.83791 | 1.00000 | 0.89027 | **FAIL** |
| **H6** | Net allocation return > Matched-Exposure Static | `daily_net_diff = -5.709e-5` (**`-1.44%/yr` approx**), CI `[-2.034e-4, +1.048e-4]` | **0.72070** | **1.00000** | **0.89027** | **FAIL** |
| **H7** | Combined re-entry rule > immediate re-entry | `daily_net_diff = -1.878e-5` (immediate re-entry wins), CI `[-4.706e-5, +1.154e-5]` | **0.89027** | **1.00000** | **0.89027** | **FAIL** |

- **Data-Snooping Tests**: White's Reality Check (`stat = 0.000945`, **`p = 0.7065`**) and Hansen's SPA (`stat = 0.1480`, **`p = 0.7164`**) both **failed** to reject the null of zero net outperformance.
- **Overconfident DSR/PBO Disclosure**: The archived v3.1 run computed `DSR = 0.9954` (`skew = -0.5297`, `kurtosis = 6.5065`) and `PBO = 0.05` (`20` CSCV splits) using only `N = 8` current-run variants rather than the `28` cumulative disclosed development trials (`3.5x` understatement). Because `H6`, RC, and SPA already failed at `N = 8`, the Track A prototype failed its own pre-registered net-alpha criterion.

### 4.3 Track A Crisis-Window Audit & Counterexamples

| Crisis Window | Sessions | `QQQ` Cum. Ret (MDD) | Expanding v3.1 Cum. Ret (MDD) | Rolling v3.1 Cum. Ret (MDD) | Audit Finding |
|---|---:|---:|---:|---:|---|
| **Dot-Com Burst (`2000–2002`)** | **`0`** | `n/a` | `n/a` | `n/a` | **Untested**: walk-forward burn-in starts late `2003`, excluding the 2000–2002 crash. |
| Global Financial Crisis (`2008–2009`) | 356 | -51.35% (-53.41%) | -10.96% (-12.01%) | -28.03% (-28.49%) | Strong Expanding cushion; Rolling loss was 2.6× larger. |
| U.S. Downgrade / Euro Crisis (`2011`) | 85 | +1.76% (-16.10%) | -3.17% (-8.53%) | -4.71% (-9.30%) | **Counterexample**: shallower drawdown, negative return during quick rebound. |
| Fed QT Selloff (`2018 Q4`) | 63 | -16.73% (-22.69%) | -8.37% (-9.97%) | -16.69% (-20.19%) | Expanding halved loss; Rolling matched `QQQ` loss. |
| COVID Crash (`2020`) | 51 | -6.54% (-28.56%) | -10.67% (-15.30%) | -8.10% (-20.32%) | **Counterexample**: shallower drawdown, worse net return across V-bounce. |
| Inflation Rate-Hike Bear (`2022`) | 192 | -29.34% (-33.14%) | -10.81% (-11.94%) | -0.57% (-5.52%) | Both cushioned prolonged duration-sensitive bear market. |

---

## 5. Track B Results: Sector-Rotation Drawdown Overlay

### 5.1 Development Set (`2001–2022`) Summary & Caveats

Evaluated across five single ETFs and two stylized equal/blended research composites (`50% QQQ + 50% SOXX`, `40% QQQ + 35% SOXX + 25% ARKK`, representing hypothetical research benchmarks rather than personal holdings; `5 bps` one-way cost, `t+1` execution, `63`-day circular block bootstrap with `2,000` resamples):

| Target (Window, `N`) | Strategy | CAGR | Sharpe | Sortino | Calmar | MaxDD | Avg Exp | Ann. Turn | `p` vs Matched (SR / Mean) | `p` vs Own-200MA (SR / Mean) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **SPY** (`2001–2022`, `5,534`) | Buy & Hold | 6.84% | 0.367 | 0.515 | 0.124 | -55.20% | 100.00% | 0.05x | — | — |
| | Matched-Exp Static | 4.98% | 0.367 | 0.515 | 0.143 | -34.96% | 57.84% | 0.00x | — | — |
| | Own-200MA | 7.50% | 0.584 | 0.795 | 0.355 | -21.16% | 71.52% | 1.88x | — | — |
| | **Rotation Overlay** | **7.95%** | **0.719** | **1.008** | **0.495** | **-16.09%** | 57.84% | 2.20x | **0.0030** / **0.0155** | 0.0810 / 0.4350 |
| **QQQ** (`2001–2022`, `5,534`) | Buy & Hold | 7.56% | 0.363 | 0.511 | 0.107 | -70.40% | 100.00% | 0.05x | — | — |
| | Matched-Exp Static | 5.85% | 0.363 | 0.511 | 0.120 | -48.80% | 60.24% | 0.00x | — | — |
| | Own-200MA | 9.03% | 0.561 | 0.768 | 0.337 | -26.81% | 71.43% | 2.13x | — | — |
| | **Rotation Overlay** | **9.27%** | **0.631** | **0.886** | **0.347** | **-26.69%** | 60.24% | 2.25x | **0.0260** / **0.0490** | 0.2300 / 0.5190 |
| **SOXX** (`2002–2022`, `5,274`) | Buy & Hold | 9.34% | 0.401 | 0.575 | 0.135 | -69.02% | 100.00% | 0.05x | — | — |
| | Matched-Exp Static | 7.25% | 0.401 | 0.575 | 0.158 | -45.80% | 58.80% | 0.00x | — | — |
| | Own-200MA | 11.30% | 0.579 | 0.817 | 0.356 | -31.73% | 65.09% | 2.02x | — | — |
| | **Rotation Overlay** | **11.66%** | **0.628** | **0.902** | **0.429** | **-27.16%** | 58.80% | 2.29x | **0.0470** / **0.0415** | 0.2905 / 0.5050 |
| **SMH** (`2001–2022`, `5,534`) | Buy & Hold | 6.74% | 0.322 | 0.466 | 0.089 | -75.38% | 100.00% | 0.05x | — | — |
| | Matched-Exp Static | 5.83% | 0.322 | 0.466 | 0.129 | -45.07% | 57.09% | 0.00x | — | — |
| | Own-200MA | 8.23% | 0.437 | 0.615 | **0.260** | **-31.67%** | 63.08% | 2.36x | — | — |
| | **Rotation Overlay** | **8.53%** | **0.468** | **0.670** | 0.259 | -32.97% | 57.09% | 2.39x | *0.1280* / *0.1490* | 0.3775 / 0.5020 |
| **ARKK** (`2015–2022`, `1,928`) | Buy & Hold | 6.73% | 0.336 | 0.471 | 0.083 | -80.91% | 100.00% | 0.13x | — | — |
| | Matched-Exp Static | 6.38% | 0.336 | 0.471 | 0.104 | -61.37% | 62.12% | 0.00x | — | — |
| | Own-200MA | 11.02% | 0.519 | 0.708 | 0.237 | **-46.44%** | 60.67% | 3.19x | — | — |
| | **Rotation Overlay** | **15.70%** | **0.726** | **1.020** | **0.328** | -47.86% | 62.12% | 2.03x | **0.0435** / **0.0405** | 0.1430 / 0.1800 |
| **50% QQQ + 50% SOXX** (`2002–2022`) | Buy & Hold | 10.02% | 0.450 | 0.641 | 0.173 | -58.01% | 100.00% | 0.05x | — | — |
| | Matched-Exp Static | 7.27% | 0.450 | 0.641 | 0.187 | -38.90% | 59.79% | 0.00x | — | — |
| | **Rotation Overlay** | **10.63%** | **0.670** | **0.950** | **0.436** | **-24.38%** | 59.79% | 2.30x | *0.0545* / **0.0480** | — |
| **40% QQQ + 35% SOXX + 25% ARKK** (`2015–2022`) | Buy & Hold | 14.85% | 0.599 | 0.834 | 0.303 | -49.00% | 100.00% | 0.13x | — | — |
| | Matched-Exp Static | 10.84% | 0.599 | 0.834 | 0.317 | -34.21% | 65.33% | 0.00x | — | — |
| | **Rotation Overlay** | **15.10%** | **0.852** | **1.173** | **0.583** | **-25.89%** | 65.33% | 2.02x | *0.0625* / *0.0825* | — |

**Important In-Sample Caveats**:
1. **No statistically significant advantage over `Own-200MA`**: Even in-sample (`2001–2022`), bootstrap `p_sharpe_gt` vs. `Own-200MA` failed to reach `p < 0.05` on all `5/5` singles (`0.0810–0.3775`), and `Own-200MA` recorded shallower MaxDD on `SMH` (`-31.67%` vs `-32.97%`) and `ARKK` (`-46.44%` vs `-47.86%`).
2. **Secular bull lag already visible in `2013–2019`**: Across four sub-eras (`2001–2007`, `2008–2012`, `2013–2019`, `2020–2022`), the overlay dominated bear/crisis periods (`2008–2012` and `2020–2022`), trailed `Own-200MA` in `2001–2007` on `SPY`/`QQQ`, and **lagged Buy & Hold on both CAGR and Sharpe during the `2013–2019` secular bull** (`SPY` `9.38% / 1.052` vs B&H `14.61% / 1.068`; `QQQ` `12.85% / 1.087` vs B&H `19.69% / 1.150`; `SOXX` `17.28% / 1.066` vs B&H `26.91% / 1.152`), foreshadowing the `2023–2025` blind-test failure mode.
3. **Stress/Perturbation Ranges**: Across seven dev perturbations (including `25 bps` one-way cost, `t+3` execution delay, alternative horizons/smoothing, and pure-rotation ablation without `Own-200MA`), Sharpe remained in `0.671–0.719` (`SPY`), `0.589–0.631` (`QQQ`), `0.537–0.628` (`SOXX`), and `0.625–0.726` (`ARKK`), with `QQQ` MaxDD widening from `-26.69%` to `-34.11%` when removing the trend anchor.

### 5.2 One-Shot Frozen Locked Blind Test (`2023–2025`, `752` NYSE Sessions)

Before inspecting `2023–2025` data, four pass/fail gates (`G0–G3`) were frozen in an immutable manifest. **The one-shot blind test produced an overall verdict of `FAIL_OR_PARTIAL`**, archived verbatim with zero post-unblinding parameter changes:

| Gate | Pre-Registered Requirement | Observed `2023–2025` Blind-Test Outcome | Status |
|---|---|---|---|
| **G0** (Integrity) | `10/10` `LG-01..LG-10` pass on verified PIT snapshot; zero post-freeze code edits. | `VALID_FOR_EVALUATION` (`10/10` passed; `LG-07` matched at both tested cutoffs; `LG-08` passed 15 zero-centered checks as detailed above). | **PASS** |
| **G1** (Drawdown Defense) | Shallower MaxDD vs. Buy & Hold on `>= 4/6` targets; `SPY` MaxDD `>= -18%` and `50% QQQ + 50% SOXX` MaxDD `>= -28%`. | **`6 / 6` PASS** (`7 / 7` incl. `SMH`); `SPY` `-10.68%` (vs B&H `-18.76%`), `50% QQQ + 50% SOXX` `-20.28%` (vs B&H `-30.33%`). | **PASS** |
| **G2** (Timing vs. Matched Exposure) | Sharpe `>` Matched-Exposure Static on `>= 3/4` core targets (`SPY`, `QQQ`, `SOXX`, `50% QQQ + 50% SOXX`). | **`0 / 4` FAIL** (`0 / 7` across all evaluated targets; `Own-200MA` also failed **`0 / 5`** singles; Pure-Rotation Ablation failed **`0 / 5`** singles). | **FAIL** |
| **G3** (Bull Anti-Whipsaw) | `QQQ` & `50% QQQ + 50% SOXX` turnover `<= 4.0x`; `SPY` & `QQQ` avg exposure `>= 55%`. | `QQQ` turnover `1.88x`, `50% QQQ + 50% SOXX` `1.87x`; `SPY` avg exposure `77.55%`, `QQQ` `78.47%`. | **PASS** |
| **OVERALL** | All four gates (`G0–G3`) required for full pass. | Pre-registered composite verdict. | **`FAIL_OR_PARTIAL`** |

The matched-exposure comparator in Track B is a retrospective diagnostic fixed at the overlay’s average test-window exposure, not a baseline that could have been selected before the test. It isolates timing from average risk exposure. It differs from the training-calibrated static comparator used for Track A’s H6 test.

#### Full `2023–2025` Blind-Test Comparative Table (`2023-01-03 .. 2025-12-31`, `N = 752`)

| Target | Strategy | CAGR | Sharpe | Sortino | Calmar | MaxDD | Daily CVaR95 | Avg Exp | Ann. Turn | Avg Rec. Delay (Sess) | 21d Boot `p` vs Matched (SR / Mean) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **SPY** | Buy & Hold | 23.18% | 1.123 | 1.669 | 1.236 | -18.76% | 2.11% | 100.00% | 0.34x | 0.00 | — |
| | Matched-Exp Static | 19.06% | **1.123** | 1.669 | 1.298 | -14.69% | 1.63% | 77.55% | 0.00x | 0.00 | — |
| | Own-200MA | 17.33% | 1.004 | 1.417 | **1.699** | **-10.20%** | 1.73% | 91.49% | 1.67x | 8.00 | *(FAIL G2)* |
| | **Rotation Overlay** | 14.35% | 0.881 | 1.239 | 1.344 | -10.68% | 1.54% | 77.55% | 1.90x | 11.86 | **0.8765** / **0.9540** |
| | Pure-Rotation Ablation | 13.12% | 0.795 | 1.110 | 1.193 | -11.00% | 1.51% | 74.05% | 2.29x | 13.14 | *(FAIL G2)* |
| **QQQ** | Buy & Hold | 33.42% | 1.303 | 1.948 | 1.468 | -22.77% | 2.75% | 100.00% | 0.34x | 0.00 | — |
| | Matched-Exp Static | 27.12% | **1.303** | 1.948 | 1.495 | -18.14% | 2.15% | 78.47% | 0.00x | 0.00 | — |
| | Own-200MA | 23.98% | 1.104 | 1.567 | **1.769** | **-13.56%** | 2.41% | 90.94% | 1.07x | 1.50 | *(FAIL G2)* |
| | **Rotation Overlay** | 21.23% | 1.092 | 1.556 | 1.544 | -13.74% | 2.07% | 78.47% | 1.88x | 8.50 | **0.8155** / **0.8935** |
| | Pure-Rotation Ablation | 18.50% | 0.955 | 1.347 | 1.143 | -16.19% | 2.04% | 74.42% | 2.11x | 8.70 | *(FAIL G2)* |
| **SOXX** | Buy & Hold | 39.18% | 0.991 | 1.471 | 0.947 | -41.36% | 4.82% | 100.00% | 0.34x | 0.00 | — |
| | Matched-Exp Static | 29.88% | **0.991** | 1.471 | **0.995** | -30.03% | 3.43% | 71.23% | 0.00x | 0.00 | — |
| | Own-200MA | 25.38% | 0.797 | 1.144 | 0.950 | -26.73% | 3.99% | 79.33% | 2.57x | 0.75 | *(FAIL G2)* |
| | **Rotation Overlay** | 23.60% | 0.814 | 1.172 | 0.926 | **-25.48%** | 3.49% | 71.23% | 2.22x | 1.67 | **0.7725** / **0.7875** |
| | Pure-Rotation Ablation | 24.62% | 0.855 | 1.235 | 0.941 | -26.18% | 3.44% | 69.91% | 2.55x | 1.40 | *(FAIL G2)* |
| **SMH** | Buy & Hold | 53.96% | 1.306 | 1.954 | 1.510 | -35.75% | 4.72% | 100.00% | 0.34x | 0.00 | — |
| | Matched-Exp Static | 42.07% | **1.306** | 1.954 | 1.544 | -27.25% | 3.60% | 76.38% | 0.00x | 0.00 | — |
| | Own-200MA | 43.77% | 1.224 | 1.786 | **1.764** | **-24.82%** | 4.16% | 90.70% | 1.33x | 0.26 | *(FAIL G2)* |
| | **Rotation Overlay** | 32.78% | 1.078 | 1.556 | 1.109 | -29.55% | 3.66% | 76.38% | 2.37x | 0.79 | **0.8380** / **0.8675** |
| | Pure-Rotation Ablation | 32.55% | 1.094 | 1.592 | 1.077 | -30.24% | 3.51% | 73.96% | 2.44x | 0.93 | *(FAIL G2)* |
| **ARKK** | Buy & Hold | 36.78% | 0.859 | 1.283 | 0.930 | -39.56% | 5.21% | 100.00% | 0.34x | 0.00 | — |
| | Matched-Exp Static | 27.31% | **0.859** | 1.283 | **0.985** | -27.74% | 3.44% | 66.16% | 0.00x | 0.00 | — |
| | Own-200MA | 3.80% | 0.112 | 0.156 | 0.108 | -35.11% | 4.52% | 66.15% | 4.37x | 1.22 | *(FAIL G2)* |
| | **Rotation Overlay** | 8.75% | 0.268 | 0.374 | 0.311 | -28.12% | 4.04% | 66.16% | 2.29x | 0.62 | **0.9980** / **0.9960** |
| | Pure-Rotation Ablation | 10.68% | 0.331 | 0.466 | 0.389 | **-27.44%** | 4.07% | 67.93% | 2.47x | 0.54 | *(FAIL G2)* |
| **50% QQQ + 50% SOXX** | Buy & Hold | 36.36% | 1.118 | 1.657 | 1.199 | -30.33% | 3.75% | 100.00% | 0.34x | 0.00 | — |
| | Matched-Exp Static | 28.15% | **1.118** | 1.657 | **1.272** | -22.13% | 2.76% | 73.70% | 0.00x | 0.00 | — |
| | **Rotation Overlay** | 22.33% | 0.947 | 1.350 | 1.101 | **-20.28%** | 2.61% | 73.70% | 1.87x | 1.30 | **0.7775** / **0.8500** |
| **40% QQQ + 35% SOXX + 25% ARKK** | Buy & Hold | 36.32% | 1.080 | 1.589 | 1.201 | -30.25% | 3.90% | 100.00% | 0.34x | 0.00 | — |
| | Matched-Exp Static | 27.46% | **1.080** | 1.589 | **1.231** | -22.30% | 2.77% | 71.31% | 0.00x | 0.00 | — |
| | **Rotation Overlay** | 19.38% | 0.806 | 1.123 | 1.142 | **-16.97%** | 2.71% | 71.31% | 1.81x | 1.46 | **0.8895** / **0.9340** |

*Matched-Exposure Drawdown Nuance*: While the overlay reduced MaxDD vs. Buy & Hold on all `7/7` targets (and in every individual calendar year), its MaxDD was slightly **deeper** than Matched-Exposure Static on `SMH` (`-29.55%` vs `-27.25%`) and `ARKK` (`-28.12%` vs `-27.74%`).

#### Calendar-Year Breakdown (`2023`, `2024`, `2025` Blind Test)

| Target | Year | Buy & Hold (CumRet / SR / MDD) | Own-200MA (CumRet / SR / MDD) | Rotation Overlay (CumRet / SR / MDD) | Avg Exp |
|---|---|---:|---:|---:|---:|
| **SPY** | 2023 | +26.72% / 1.499 / -9.97% | +16.04% / 0.900 / -9.98% | +16.33% / 1.024 / -9.02% | 80.40% |
| | 2024 | +24.89% / 1.425 / -8.41% | +24.89% / 1.425 / -8.41% | +17.02% / 1.111 / -7.04% | 77.27% |
| | 2025 | +17.72% / 0.727 / **-18.76%** | +11.18% / 0.637 / **-10.20%** | +9.60% / 0.525 / **-10.68%** | 74.99% |
| **QQQ** | 2023 | +55.90% / 2.311 / -10.78% | +36.33% / 1.717 / -10.78% | +39.48% / 2.065 / -9.57% | 82.45% |
| | 2024 | +25.58% / 1.072 / -13.56% | +25.58% / 1.072 / -13.56% | +15.75% / 0.739 / -11.58% | 76.75% |
| | 2025 | +20.77% / 0.747 / **-22.77%** | +10.94% / 0.497 / **-12.98%** | +10.01% / 0.461 / **-12.85%** | 76.20% |
| **SOXX** | 2023 | +68.77% / 1.817 / -17.86% | +39.98% / 1.213 / -17.64% | +32.79% / 1.183 / -15.61% | 78.12% |
| | 2024 | +12.92% / 0.377 / -24.94% | +6.56% / 0.198 / -25.03% | +10.80% / 0.328 / -20.94% | 69.41% |
| | 2025 | +40.73% / 0.959 / **-34.24%** | +31.66% / **1.186** / **-13.40%** | +27.92% / **1.032** / **-13.40%** | 66.17% |
| **SMH** | 2023 | +74.71% / 1.997 / -14.42% | +54.11% / 1.591 / -14.42% | +40.91% / 1.475 / -13.09% | 80.25% |
| | 2024 | +39.08% / 0.974 / -24.82% | +39.08% / 0.974 / -24.82% | +28.59% / 0.839 / -23.37% | 77.69% |
| | 2025 | +49.17% / 1.141 / **-32.65%** | +37.84% / **1.229** / **-17.36%** | +28.60% / 1.034 / **-16.46%** | 71.20% |
| **ARKK** | 2023 | +73.36% / 1.451 / -32.11% | +9.79% / 0.296 / -23.52% | +23.09% / 0.753 / -25.65% | 62.27% |
| | 2024 | +8.40% / 0.262 / -24.63% | **-11.71%** / -0.477 / -26.84% | **-5.94%** / -0.351 / -17.67% | 58.45% |
| | 2025 | +35.49% / 0.816 / **-39.56%** | +15.30% / 0.466 / -31.52% | +10.93% / 0.358 / **-28.12%** | 77.83% |
| **50% QQQ + 50% SOXX** | 2023 | +62.34% / 2.074 / -14.07% | — | +37.00% / 1.631 / -11.81% | 79.01% |
| | 2024 | +19.00% / 0.602 / -19.80% | — | +12.23% / 0.435 / -15.72% | 70.67% |
| | 2025 | +30.61% / 0.891 / **-28.01%** | — | +18.67% / 0.832 / **-12.07%** | 71.43% |
| **40% QQQ + 35% SOXX + 25% ARKK** | 2023 | +64.77% / 1.969 / -18.31% | — | +32.40% / 1.426 / -14.59% | 74.39% |
| | 2024 | +16.52% / 0.524 / -18.69% | — | +9.28% / 0.302 / -13.08% | 67.90% |
| | 2025 | +31.31% / 0.877 / **-30.25%** | — | +17.26% / 0.717 / **-15.48%** | 71.68% |

### 5.3 Failure Modes, Counterexamples, and Confirmed Out-of-Sample Strengths

**Documented Failure Modes & Counterexamples (`2023–2025`)**:
1. **Rising Market with Sharp Reversals**: With zero multi-quarter bear markets and high Buy & Hold Sharpes (`0.86–1.31`), every defensive overlay paid an insurance lag during sharp 4–8 week V-shaped recoveries. Both the Rotation Overlay (`0/4` core) and classical `Own-200MA` (`0/5` singles) failed `G2`.
2. **Post-Bear Entry Lag (January 2023)**: Entering `2023-01-03` straight out of the `2022` bear market trough, the overlay began with reduced equity exposure, missing part of the early-2023 equity rebound.
3. **High-Beta Non-Trending Whipsaw (`ARKK` Counterexample)**: On high-volatility, choppy `ARKK`, both timing filters suffered severe whipsaw (`2024`: `-5.94%` Overlay / `-11.71%` Own-200MA vs. `+8.40%` Buy & Hold; full 3-year CAGR `8.75%` vs. `27.31%` Matched-Exposure Static, `p = 0.9980`).
4. **2024 Opportunity Cost vs. `Own-200MA`**: During `2024`, `Own-200MA` stayed `100%` invested in `SPY`, `QQQ`, and `SMH`, whereas cross-sector defensive rotation trimmed exposure to `~77%` without a sustained bear market materializing.

**Confirmed Out-of-Sample Properties (`2023–2025`)**:
1. **2025 Acute Shock Drawdown Compression**: During the April 2025 selloff, the frozen overlay cut 2025 MaxDD by `43%–61%` across core targets (`SOXX` `-34.24% → -13.40%` while beating Buy & Hold 2025 Sharpe `1.032 vs 0.959`; `50% QQQ + 50% SOXX` `-28.01% → -12.07%`; `QQQ` `-22.77% → -12.85%`; `SPY` `-18.76% → -10.68%`).
2. **Clean Out-of-Sample Causal RRG Bifurcation**: Across 13 ETFs benchmarked to `SPY`, the frozen RRG observability layer exhibited an exact **`7 Leading` vs. `6 Lagging` (`0 Weakening`, `0 Improving`)** bifurcation during both major `2023–2025` shocks (`2024-08-05` carry-trade shock and `2025-04-08` tariff crash)—with all six growth/semiconductor ETFs (`ARKK`, `SOXX`, `SMH`, `QQQ`, `XLK`, `VUG`) already in `Lagging` and all seven defensive/value/credit ETFs (`USMV`, `XLV`, `VTV`, `XLU`, `XLP`, `RSP`, `HYG`) already in `Leading` on an earlier observation in March 2025. By `2025-12-31`, quadrant dispersion returned to mixed (`3 Leading`, `2 Weakening`, `8 Lagging`), confirming the radar does not lock permanently into warning states.

---

## 6. Forward Shadow Window (`2026+`) Status

Work on the `2026+` shadow evaluation is **in progress and has not yet passed an independent acceptance audit**. The shadow window is not live trading or live P&L. In accordance with pre-registered scientific discipline:
- Zero `2026` shadow return or drawdown statistics are cited as formal validation evidence in this report.
- The `2023–2025` blind-test verdict (`FAIL_OR_PARTIAL`) stands permanently as recorded; ongoing `2026+` shadow telemetry cannot retroactively override or rescue the locked test outcome.

---

## 7. Methodological Limitations & Evidence Boundary

### 7.1 Known Technical & Statistical Limitations

1. **Short Single-Regime Blind Window**: Three years (`752` sessions) containing zero prolonged bear markets provides low power to value tail-risk insurance while heavily penalizing defensive lags.
2. **Untested Secondary Track**: Track A (`v3.1` macro-CVaR engine) was not evaluated on the `2023–2025` locked snapshot and missed the `2000–2002` dot-com bear market due to walk-forward warmup burn-in (`dotcom_burst n = 0`).
3. **Multiplicity & Structural Selection Bias**: Track B's voting architecture was chosen across `2001–2022` (`28` disclosed cumulative development trials), and Track A's initial DSR/PBO summary understated trial multiplicity (`8` vs. `28`).
4. **Macro Staleness vs. Lenient Floor**: Month-end ALFRED sampling with next-session `09:00 ET` stamping conservatively delays modeled availability and can introduce additional delay from vintage sampling (`59–120d` realized lags from period start), whereas the numeric `LG-06` lag floor alone is lenient relative to period-start dating.
5. **Minor Auxiliary Data Edge Cases**: Track A's auxiliary feature extractor fills missing pre-inception auxiliary returns with `0.0` (affecting the first 20 sessions immediately after `HYG`/`TLT` inception, whereas Track B / RRG propagates explicit missing values without zero fill), and on ~3 annual NYSE `13:00 ET` early closes, daily Treasury yield macro stamps (`13:15 ET`) precede typical ~`15:30 ET` afternoon publication (unaffecting `CASH`, which strictly uses prior-session rates, and unaffecting Track B, which uses no macro inputs).

### 7.2 Summary Matrix: Conclusions Supported vs. Not Supported

| Classification | Claim | Grounding Evidence |
|---|---|---|
| **SUPPORTED** | In the development sample, cross-sector correlations differed by macro stress regime (`H1`). | Passed after Holm FWER and BH FDR control (`0.7164` high stress vs. `0.5365` low stress; `Holm p = 0.0199`). |
| **SUPPORTED** | The overlay reduced drawdown versus buy-and-hold in the frozen test. The rotation diagnostic also separated sectors in two observed shocks. | `2023–2025` blind test: `G0` (`10/10` leakage guards), `G1` (`6/6` shallower MaxDD vs. B&H; `43%–61%` 2025 MaxDD cut on core tech/semis), `G3` (`1.87x–1.88x` turnover), and exact `7 vs 6` OOS RRG shock bifurcation (`2024-08-05` & `2025-04-08`). |
| **SUPPORTED** | Pre-registered blind gates, matched-exposure benchmarks, and `LG-01..LG-10` audits helped reject unsupported alpha claims in this study. | Caught `H6`/RC/SPA failures in Track A, pre-unblinding `LG-07`/`LG-08` weaknesses, and `G2 FAIL (0/4)` in Track B. |
| **NOT SUPPORTED** | Net risk-adjusted timing alpha over static matched exposure in general or during V-shaped bull markets. | Not established by Track A `H6` (`-1.44%/yr`, `p = 0.7207`), RC (`p = 0.7065`), SPA (`p = 0.7164`), and Track B blind test **`G2 FAIL (0/4` core; `0/7` all)** -> `FAIL_OR_PARTIAL`. |
| **NOT SUPPORTED** | Statistically significant superiority of Track B over a simple `Own-200MA` trend filter. | Dev `p` vs. `Own-200MA` failed `5%` on `5/5` singles (`0.081–0.378`); in `2023–2025`, `Own-200MA` beat the overlay on Sharpe/CAGR on `SPY`, `QQQ`, and `SMH` (while the overlay beat `Own-200MA` on `SOXX` and `ARKK` Sharpe). |
| **NOT SUPPORTED** | Multiplicity-adjusted predictive Brier/pinball gains (`H2, H4, H5`), risk-transmission causality (`H3`), staged re-entry superiority (`H7`), or suitability for non-trending ultra-high-beta assets (`ARKK`). | `H2` failed Holm/BH; `H3` untested; `H4` null; `H5` negative; `H7` beaten by immediate re-entry; `ARKK` blind-test CAGR `8.75%` vs. `27.31%` Matched-Exposure (`p = 0.9980`). |

---

## 8. Reproduce the Public Audit

From the root of this repository, use Python 3.10+ and run:

```bash
python -m pricein_pit_demo
python -m pricein_pit_demo --json
python -m unittest discover -s tests -v
```

The demo uses synthetic fixtures to reproduce selected availability, revision, and execution-order checks. It does **not** rerun the empirical tables above or the complete ten-guard private protocol. An independent rerun of the empirical study would require lawfully sourced vintage data, the original research implementation, and the frozen configuration; these are not distributed with the public demo.

## References

- Bailey, D. H., Borwein, J. M., López de Prado, M., & Zhu, Q. J. (2017). The probability of backtest overfitting. *Journal of Computational Finance*, 20(4), 39–69.
- Bailey, D. H., & López de Prado, M. (2014). The deflated Sharpe ratio: Correcting for selection bias, backtest overfitting, and non-normality. *Journal of Portfolio Management*, 40(5), 94–107.
- Barone-Adesi, G., Giannopoulos, K., & Vosper, L. (1999). VaR without correlations for portfolios of derivative securities. *Journal of Futures Markets*, 19(5), 583–602.
- Benjamini, Y., & Hochberg, Y. (1995). Controlling the false discovery rate: A practical and powerful approach to multiple testing. *Journal of the Royal Statistical Society: Series B*, 57(1), 289–300.
- Black, F., & Litterman, R. (1992). Global portfolio optimization. *Financial Analysts Journal*, 48(5), 28–43.
- Hansen, P. R. (2005). A test for superior predictive ability. *Journal of Business & Economic Statistics*, 23(4), 365–380.
- Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics*, 6(2), 65–70.
- Lo, A. W. (2002). The statistics of Sharpe ratios. *Financial Analysts Journal*, 58(4), 36–52.
- López de Prado, M. (2018). *Advances in Financial Machine Learning*. Wiley.
- Rockafellar, R. T., & Uryasev, S. (2000). Optimization of conditional value-at-risk. *Journal of Risk*, 2(3), 21–41.
- White, H. (2000). A reality check for data snooping. *Econometrica*, 68(5), 1097–1126.
