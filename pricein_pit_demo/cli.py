"""Single-command CLI runner for the offline PriceIn PIT & anti-lookahead demo."""

from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from typing import Any, Dict, List, Optional, Sequence

from pricein_pit_demo.leakage_guards import (
    ExecutionEvent,
    WalkForwardFold,
    audit_split_isolation,
    build_purged_walk_forward_splits,
    causal_demo_signal,
    check_future_truncation_invariance,
    check_signal_execution_order,
    leaky_demo_signal,
)
from pricein_pit_demo.pit_store import PITStore, generate_synthetic_pit_dataset


def run_demo(*, seed: int = 42, n_sessions: int = 180) -> Dict[str, Any]:
    """Run all four offline PIT and anti-lookahead demonstrations on synthetic data."""
    with PITStore(":memory:") as store:
        bars, vintages = generate_synthetic_pit_dataset(store, seed=seed, n_sessions=n_sessions)

        # 1. Point-in-Time macro revision isolation (2025-01 period: initial Feb 13 vs revised Mar 13)
        as_of_before_initial = "2025-02-10T21:15:00Z"
        as_of_after_initial = "2025-02-20T21:15:00Z"
        as_of_after_revision = "2025-03-20T21:15:00Z"

        v_before = store.query_macro_as_of("SYN_CPI_YOY", as_of_before_initial, period="2025-01")
        v_initial = store.query_macro_as_of("SYN_CPI_YOY", as_of_after_initial, period="2025-01")
        v_revised = store.query_macro_as_of("SYN_CPI_YOY", as_of_after_revision, period="2025-01")

        pit_check_passed = (
            v_before is None
            and v_initial is not None
            and v_initial.revision_tag == "initial"
            and abs(v_initial.value - 0.0250) < 1e-12
            and v_revised is not None
            and v_revised.revision_tag == "revised_1"
            and abs(v_revised.value - 0.0310) < 1e-12
        )

        # 2. Signal-to-execution separation (t close+15m -> t+1 close) + negative control
        causal_scores = causal_demo_signal(bars, store)
        causal_events: List[ExecutionEvent] = []
        for idx in range(len(bars) - 1):
            b_now = bars[idx]
            b_next = bars[idx + 1]
            macro = store.query_macro_as_of("SYN_CPI_YOY", b_now.signal_utc)
            max_inp = b_now.close_utc
            if macro is not None and macro.released_utc > max_inp:
                max_inp = macro.released_utc
            causal_events.append(
                ExecutionEvent(
                    session=b_now.session,
                    max_input_utc=max_inp,
                    signal_utc=b_now.signal_utc,
                    execution_utc=b_next.close_utc,
                    target_weight=round(0.5 + 0.5 * causal_scores[idx], 4),
                )
            )
        exec_pass = check_signal_execution_order(causal_events)

        same_bar_bug_event = ExecutionEvent(
            session=bars[20].session,
            max_input_utc=bars[20].close_utc,
            signal_utc=bars[20].signal_utc,
            execution_utc=bars[20].close_utc,  # Bug: executing at the same bar's close
            target_weight=1.0,
        )
        exec_negative_ctrl = check_signal_execution_order([same_bar_bug_event])

    # 3. Purged & embargoed walk-forward splits + negative control
    folds = build_purged_walk_forward_splits(
        n_sessions=len(bars),
        train_min=60,
        test_window=20,
        label_horizon=10,
        embargo=5,
    )
    split_pass = audit_split_isolation(folds, label_horizon=10, embargo=5)
    leaky_fold = WalkForwardFold(fold_id=0, train_start=0, train_end=59, test_start=60, test_end=79)
    split_negative_ctrl = audit_split_isolation([leaky_fold], label_horizon=10, embargo=5)

    # 4. Future-truncation invariance probe (causal MUST pass; leaky MUST be caught)
    cutoffs = (60, 120)
    trunc_causal, trunc_causal_meta = check_future_truncation_invariance(
        bars,
        vintages,
        causal_demo_signal,
        cutoff_indices=cutoffs,
        label="causal_demo_signal",
    )
    trunc_leaky, trunc_leaky_meta = check_future_truncation_invariance(
        bars,
        vintages,
        leaky_demo_signal,
        cutoff_indices=cutoffs,
        label="leaky_demo_signal",
    )

    all_passed = (
        pit_check_passed
        and exec_pass.passed
        and (not exec_negative_ctrl.passed)
        and split_pass.passed
        and (not split_negative_ctrl.passed)
        and trunc_causal.passed
        and (not trunc_leaky.passed)
    )

    return {
        "offline": True,
        "synthetic_seed": seed,
        "sessions": len(bars),
        "session_range": [bars[0].session, bars[-1].session],
        "all_invariants_verified": all_passed,
        "pit_revision_isolation": {
            "passed": pit_check_passed,
            "series": "SYN_CPI_YOY",
            "period": "2025-01",
            "as_of_2025_02_10": None if v_before is None else asdict(v_before),
            "as_of_2025_02_20": None if v_initial is None else asdict(v_initial),
            "as_of_2025_03_20": None if v_revised is None else asdict(v_revised),
        },
        "signal_execution_separation": {
            "causal_audit": asdict(exec_pass),
            "negative_control_caught": not exec_negative_ctrl.passed,
            "negative_control_violation": exec_negative_ctrl.violations[0] if exec_negative_ctrl.violations else None,
        },
        "purged_walk_forward": {
            "fold_count": len(folds),
            "folds": [asdict(f) for f in folds],
            "causal_audit": asdict(split_pass),
            "negative_control_caught": not split_negative_ctrl.passed,
            "negative_control_violation": split_negative_ctrl.violations[0] if split_negative_ctrl.violations else None,
        },
        "future_truncation_invariance": {
            "causal_pipeline": {
                "audit": asdict(trunc_causal),
                "details": trunc_causal_meta,
            },
            "leaky_negative_control": {
                "caught": not trunc_leaky.passed,
                "audit": asdict(trunc_leaky),
                "details": trunc_leaky_meta,
            },
        },
    }


def _format_human_report(res: Dict[str, Any]) -> str:
    pit = res["pit_revision_isolation"]
    exe = res["signal_execution_separation"]
    wf = res["purged_walk_forward"]
    tr = res["future_truncation_invariance"]

    v_init = pit["as_of_2025_02_20"]
    v_rev = pit["as_of_2025_03_20"]
    c_meta = tr["causal_pipeline"]["details"]
    l_meta = tr["leaky_negative_control"]["details"]
    l_first = l_meta["first_mismatch"]

    lines = [
        "=== PriceIn PIT & Anti-Lookahead Minimal Offline Demo ===",
        f"Dataset : synthetic (seed={res['synthetic_seed']}, sessions={res['sessions']}, range={res['session_range'][0]}..{res['session_range'][1]})",
        "Network : disabled (100% offline, Python stdlib only)",
        "",
        f"[1/4] Point-in-Time Macro Revision Read (SYN_CPI_YOY period=2025-01): {'PASS' if pit['passed'] else 'FAIL'}",
        f"      as_of 2025-02-10 -> {pit['as_of_2025_02_10']} (not yet released)",
        f"      as_of 2025-02-20 -> value={v_init['value']:.4f} tag={v_init['revision_tag']} (released {v_init['released_utc']})",
        f"      as_of 2025-03-20 -> value={v_rev['value']:.4f} tag={v_rev['revision_tag']} (released {v_rev['released_utc']})",
        "",
        f"[2/4] Signal-to-Execution Separation (t -> t+1): {'PASS' if exe['causal_audit']['passed'] else 'FAIL'}",
        f"      {exe['causal_audit']['summary']}",
        f"      Negative control (same-bar execution bug): {'CAUGHT' if exe['negative_control_caught'] else 'MISSED'}",
        "",
        f"[3/4] Purged & Embargoed Walk-Forward Splits: {'PASS' if wf['causal_audit']['passed'] else 'FAIL'}",
        f"      {wf['causal_audit']['summary']}",
        f"      Negative control (unpurged fold overlap): {'CAUGHT' if wf['negative_control_caught'] else 'MISSED'}",
        "",
        f"[4/4] Future-Truncation Invariance Probe (cutoffs={c_meta['cutoffs']}):",
        f"      causal_demo_signal : {'PASS' if tr['causal_pipeline']['audit']['passed'] else 'FAIL'} (max_abs_diff={c_meta['max_abs_diff']:.2e})",
        f"      leaky_demo_signal  : {'CAUGHT' if tr['leaky_negative_control']['caught'] else 'MISSED'} "
        f"(max_abs_diff={l_meta['max_abs_diff']:.4f}, first mismatch @ {l_first['session'] if l_first else 'n/a'})",
        "",
        f"OVERALL VERDICT: {'ALL INVARIANTS VERIFIED' if res['all_invariants_verified'] else 'FAILED'}",
    ]
    return "\n".join(lines)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="pricein-pit-demo",
        description="Minimal offline demo of Point-in-Time reads and anti-lookahead guards.",
    )
    parser.add_argument("--seed", type=int, default=42, help="Deterministic synthetic data seed (default: 42)")
    parser.add_argument("--sessions", type=int, default=180, help="Number of synthetic trading sessions (default: 180)")
    parser.add_argument("--json", action="store_true", help="Emit structured JSON instead of text summary")
    args = parser.parse_args(list(argv) if argv is not None else None)

    result = run_demo(seed=args.seed, n_sessions=args.sessions)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(_format_human_report(result))
    return 0 if result["all_invariants_verified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
