"""Minimal offline Point-in-Time (PIT) and anti-lookahead verification demo."""

from pricein_pit_demo.leakage_guards import (
    AuditResult,
    ExecutionEvent,
    WalkForwardFold,
    audit_split_isolation,
    build_purged_walk_forward_splits,
    causal_demo_signal,
    check_future_truncation_invariance,
    check_signal_execution_order,
    leaky_demo_signal,
)
from pricein_pit_demo.pit_store import (
    MacroVintage,
    MarketBar,
    PITStore,
    generate_synthetic_pit_dataset,
)

__all__ = [
    "AuditResult",
    "ExecutionEvent",
    "MacroVintage",
    "MarketBar",
    "PITStore",
    "WalkForwardFold",
    "audit_split_isolation",
    "build_purged_walk_forward_splits",
    "causal_demo_signal",
    "check_future_truncation_invariance",
    "check_signal_execution_order",
    "generate_synthetic_pit_dataset",
    "leaky_demo_signal",
]
