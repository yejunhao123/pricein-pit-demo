"""Anti-lookahead audit guards for financial backtests (100% offline, stdlib only)."""

from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from pricein_pit_demo.pit_store import MacroVintage, MarketBar, PITStore, parse_utc_iso


@dataclass(frozen=True)
class AuditResult:
    check_id: str
    name: str
    passed: bool
    summary: str
    violations: Tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class ExecutionEvent:
    session: str
    max_input_utc: str
    signal_utc: str
    execution_utc: str
    target_weight: float


@dataclass(frozen=True)
class WalkForwardFold:
    fold_id: int
    train_start: int
    train_end: int  # inclusive index
    test_start: int
    test_end: int  # inclusive index


def check_signal_execution_order(events: Sequence[ExecutionEvent]) -> AuditResult:
    """Enforce causal timestamp ordering: `max_input_utc <= signal_utc < execution_utc`."""
    violations: List[str] = []
    for ev in events:
        inp_dt = parse_utc_iso(ev.max_input_utc)
        sig_dt = parse_utc_iso(ev.signal_utc)
        exe_dt = parse_utc_iso(ev.execution_utc)
        if inp_dt > sig_dt:
            violations.append(
                f"{ev.session}: input timestamp {ev.max_input_utc} is after signal {ev.signal_utc}"
            )
        if sig_dt >= exe_dt:
            violations.append(
                f"{ev.session}: signal {ev.signal_utc} is not strictly before execution {ev.execution_utc}"
            )
    passed = len(violations) == 0
    summary = (
        f"Audited {len(events)} execution events; all satisfy input <= signal < execution."
        if passed
        else f"Found {len(violations)} causal ordering violation(s) across {len(events)} events."
    )
    return AuditResult(
        check_id="GUARD-02",
        name="signal_execution_separation",
        passed=passed,
        summary=summary,
        violations=tuple(violations),
    )


def build_purged_walk_forward_splits(
    n_sessions: int,
    *,
    train_min: int = 60,
    test_window: int = 20,
    label_horizon: int = 10,
    embargo: int = 5,
) -> List[WalkForwardFold]:
    """Build walk-forward folds with mandatory purge + embargo gap between train and test."""
    if label_horizon < 1 or embargo < 0:
        raise ValueError("label_horizon must be >= 1 and embargo must be >= 0")
    gap = label_horizon + embargo
    folds: List[WalkForwardFold] = []
    fold_id = 0
    train_end = train_min - 1
    while True:
        test_start = train_end + gap + 1
        if test_start >= n_sessions:
            break
        test_end = min(n_sessions - 1, test_start + test_window - 1)
        folds.append(
            WalkForwardFold(
                fold_id=fold_id,
                train_start=0,
                train_end=train_end,
                test_start=test_start,
                test_end=test_end,
            )
        )
        fold_id += 1
        train_end += test_window
    return folds


def audit_split_isolation(
    folds: Sequence[WalkForwardFold],
    *,
    label_horizon: int,
    embargo: int,
) -> AuditResult:
    """Verify every fold keeps train labels (`train_end + label_horizon`) + embargo before `test_start`."""
    required_min_distance = label_horizon + embargo + 1
    violations: List[str] = []
    for f in folds:
        actual_distance = f.test_start - f.train_end
        if actual_distance < required_min_distance:
            violations.append(
                f"fold={f.fold_id}: train_end={f.train_end}, test_start={f.test_start}, "
                f"distance={actual_distance} < required {required_min_distance} "
                f"(horizon={label_horizon} + embargo={embargo} + 1)"
            )
    passed = len(violations) == 0 and len(folds) > 0
    if not folds:
        violations.append("No walk-forward folds provided.")
    summary = (
        f"Verified {len(folds)} purged walk-forward folds (purge={label_horizon}d, embargo={embargo}d)."
        if passed
        else f"Split isolation failed with {len(violations)} violation(s)."
    )
    return AuditResult(
        check_id="GUARD-03",
        name="purged_embargoed_walk_forward",
        passed=passed,
        summary=summary,
        violations=tuple(violations),
    )


def causal_demo_signal(bars: Sequence[MarketBar], store: PITStore) -> List[float]:
    """Pedagogical causal signal using ONLY past bars (`0..t`) and PIT macro releases (`<= signal_utc`)."""
    signals: List[float] = []
    returns_so_far: List[float] = []
    for bar in bars:
        returns_so_far.append(bar.daily_return)
        n = len(returns_so_far)
        if n < 10:
            signals.append(0.0)
            continue
        mean_r = sum(returns_so_far) / n
        var_r = sum((r - mean_r) ** 2 for r in returns_so_far) / (n - 1)
        std_r = math.sqrt(var_r) if var_r > 1e-18 else 1.0
        trailing_5d = sum(returns_so_far[-5:]) / 5.0
        z_score = (trailing_5d - mean_r) / std_r

        # Strictly point-in-time macro read at this bar's signal timestamp.
        macro = store.query_macro_as_of("SYN_CPI_YOY", bar.signal_utc)
        macro_penalty = 0.0
        if macro is not None and macro.value > 0.030:
            macro_penalty = -0.25

        raw_score = max(-1.0, min(1.0, 0.5 * z_score + macro_penalty))
        signals.append(round(raw_score, 12))
    return signals


def leaky_demo_signal(bars: Sequence[MarketBar], store: PITStore) -> List[float]:
    """INTENTIONALLY BROKEN signal with two classic lookahead bugs:

    1. Standardizes returns using the full-sample mean and std (peeks into future bars).
    2. Reads final revised macro vintages regardless of `released_utc` (revision leakage).
    """
    if not bars:
        return []
    all_rets = [b.daily_return for b in bars]
    full_mean = sum(all_rets) / len(all_rets)
    full_var = sum((r - full_mean) ** 2 for r in all_rets) / max(1, len(all_rets) - 1)
    full_std = math.sqrt(full_var) if full_var > 1e-18 else 1.0

    # Lookahead bug #2: pulls the final revised print across the entire store.
    final_macro = store.query_macro_latest_unfiltered("SYN_CPI_YOY")
    macro_penalty = -0.25 if (final_macro is not None and final_macro.value > 0.030) else 0.0

    signals: List[float] = []
    for idx in range(len(bars)):
        if idx < 9:
            signals.append(0.0)
            continue
        trailing_5d = sum(all_rets[idx - 4 : idx + 1]) / 5.0
        z_score = (trailing_5d - full_mean) / full_std
        raw_score = max(-1.0, min(1.0, 0.5 * z_score + macro_penalty))
        signals.append(round(raw_score, 12))
    return signals


PipelineFn = Callable[[Sequence[MarketBar], PITStore], List[float]]


def check_future_truncation_invariance(
    bars: Sequence[MarketBar],
    vintages: Sequence[MacroVintage],
    pipeline_fn: PipelineFn,
    *,
    cutoff_indices: Sequence[int],
    atol: float = 1e-12,
    label: str = "pipeline",
) -> Tuple[AuditResult, Dict[str, object]]:
    """Run `pipeline_fn` on full history vs truncated prefixes to prove zero future leakage.

    If a pipeline is strictly causal, truncating future bars and future macro vintages
    after `cutoff_bar.signal_utc` MUST NOT alter a single output on `[0 .. cutoff-1]`.
    """
    with PITStore(":memory:") as full_store:
        full_store.insert_bars(bars)
        full_store.insert_vintages(vintages)
        full_out = pipeline_fn(bars, full_store)

    max_diff = 0.0
    first_mismatch: Optional[Dict[str, object]] = None
    violations: List[str] = []

    for cutoff in cutoff_indices:
        if cutoff <= 0 or cutoff > len(bars):
            raise ValueError(f"Invalid cutoff index {cutoff} for {len(bars)} bars")
        prefix_bars = list(bars[:cutoff])
        cutoff_sig_dt = parse_utc_iso(prefix_bars[-1].signal_utc)
        prefix_vintages = [v for v in vintages if parse_utc_iso(v.released_utc) <= cutoff_sig_dt]

        with PITStore(":memory:") as prefix_store:
            prefix_store.insert_bars(prefix_bars)
            prefix_store.insert_vintages(prefix_vintages)
            prefix_out = pipeline_fn(prefix_bars, prefix_store)

        if len(prefix_out) != cutoff:
            violations.append(f"cutoff={cutoff}: expected {cutoff} outputs, got {len(prefix_out)}")
            continue

        for i in range(cutoff):
            diff = abs(full_out[i] - prefix_out[i])
            if diff > max_diff:
                max_diff = diff
            if diff > atol and first_mismatch is None:
                first_mismatch = {
                    "cutoff": cutoff,
                    "index": i,
                    "session": prefix_bars[i].session,
                    "full_value": full_out[i],
                    "prefix_value": prefix_out[i],
                    "abs_diff": diff,
                }
                violations.append(
                    f"cutoff={cutoff} at index={i} ({prefix_bars[i].session}): "
                    f"full={full_out[i]:.8f} != prefix={prefix_out[i]:.8f} (diff={diff:.3e} > {atol:.1e})"
                )
                break

    passed = len(violations) == 0
    summary = (
        f"{label}: bit-for-bit prefix invariant across cutoffs={list(cutoff_indices)} (max_diff={max_diff:.2e})."
        if passed
        else f"{label}: LOOKAHEAD DETECTED across cutoffs={list(cutoff_indices)} (max_diff={max_diff:.3e})."
    )
    return (
        AuditResult(
            check_id="GUARD-04",
            name=f"future_truncation_invariance:{label}",
            passed=passed,
            summary=summary,
            violations=tuple(violations),
        ),
        {
            "label": label,
            "cutoffs": list(cutoff_indices),
            "max_abs_diff": max_diff,
            "first_mismatch": first_mismatch,
        },
    )
