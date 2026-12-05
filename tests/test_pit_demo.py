"""Minimal offline unit tests for Point-in-Time reads and anti-lookahead guards."""

from __future__ import annotations

import io
import json
import unittest
from contextlib import redirect_stdout

from pricein_pit_demo.cli import main, run_demo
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


class TestPointInTimeStore(unittest.TestCase):
    def test_macro_revision_visibility_respects_release_timestamp(self) -> None:
        with PITStore(":memory:") as store:
            generate_synthetic_pit_dataset(store, seed=42, n_sessions=120)

            # Before 2025-01 initial print (2025-02-13T13:30:00Z): must not exist yet.
            self.assertIsNone(
                store.query_macro_as_of("SYN_CPI_YOY", "2025-02-12T21:15:00Z", period="2025-01")
            )

            # After initial print, before revision (2025-03-13T13:30:00Z): must see initial 2.50%.
            initial = store.query_macro_as_of("SYN_CPI_YOY", "2025-02-20T21:15:00Z", period="2025-01")
            self.assertIsNotNone(initial)
            assert initial is not None
            self.assertEqual(initial.revision_tag, "initial")
            self.assertAlmostEqual(initial.value, 0.0250, places=12)

            # On/after revision release timestamp: must see revised 3.10%.
            revised = store.query_macro_as_of("SYN_CPI_YOY", "2025-03-13T13:30:00Z", period="2025-01")
            self.assertIsNotNone(revised)
            assert revised is not None
            self.assertEqual(revised.revision_tag, "revised_1")
            self.assertAlmostEqual(revised.value, 0.0310, places=12)

    def test_macro_panel_as_of_never_exposes_future_periods_or_revisions(self) -> None:
        with PITStore(":memory:") as store:
            generate_synthetic_pit_dataset(store, seed=42, n_sessions=120)
            panel = store.query_macro_panel_as_of("SYN_CPI_YOY", "2025-02-20T21:15:00Z")
            self.assertEqual(sorted(panel.keys()), ["2024-12", "2025-01"])
            self.assertEqual(panel["2024-12"].revision_tag, "revised_1")
            self.assertEqual(panel["2025-01"].revision_tag, "initial")


class TestAntiLookaheadGuards(unittest.TestCase):
    def test_signal_execution_guard_passes_next_session_and_rejects_same_bar(self) -> None:
        valid = ExecutionEvent(
            session="2025-03-03",
            max_input_utc="2025-03-03T21:00:00Z",
            signal_utc="2025-03-03T21:15:00Z",
            execution_utc="2025-03-04T21:00:00Z",
            target_weight=0.75,
        )
        self.assertTrue(check_signal_execution_order([valid]).passed)

        same_bar = ExecutionEvent(
            session="2025-03-03",
            max_input_utc="2025-03-03T21:00:00Z",
            signal_utc="2025-03-03T21:15:00Z",
            execution_utc="2025-03-03T21:00:00Z",
            target_weight=0.75,
        )
        res_same = check_signal_execution_order([same_bar])
        self.assertFalse(res_same.passed)
        self.assertEqual(len(res_same.violations), 1)

        future_input = ExecutionEvent(
            session="2025-03-03",
            max_input_utc="2025-03-04T13:30:00Z",
            signal_utc="2025-03-03T21:15:00Z",
            execution_utc="2025-03-04T21:00:00Z",
            target_weight=0.75,
        )
        res_inp = check_signal_execution_order([future_input])
        self.assertFalse(res_inp.passed)

    def test_purged_walk_forward_splits_and_overlap_rejection(self) -> None:
        folds = build_purged_walk_forward_splits(
            n_sessions=180,
            train_min=60,
            test_window=20,
            label_horizon=10,
            embargo=5,
        )
        self.assertGreaterEqual(len(folds), 4)
        self.assertTrue(audit_split_isolation(folds, label_horizon=10, embargo=5).passed)

        overlapping = [WalkForwardFold(fold_id=0, train_start=0, train_end=59, test_start=65, test_end=84)]
        self.assertFalse(audit_split_isolation(overlapping, label_horizon=10, embargo=5).passed)

    def test_future_truncation_invariance_distinguishes_causal_from_leaky(self) -> None:
        with PITStore(":memory:") as store:
            bars, vintages = generate_synthetic_pit_dataset(store, seed=42, n_sessions=180)

        causal_res, causal_meta = check_future_truncation_invariance(
            bars,
            vintages,
            causal_demo_signal,
            cutoff_indices=(60, 120),
            label="causal",
        )
        self.assertTrue(causal_res.passed)
        self.assertEqual(causal_meta["max_abs_diff"], 0.0)

        leaky_res, leaky_meta = check_future_truncation_invariance(
            bars,
            vintages,
            leaky_demo_signal,
            cutoff_indices=(60, 120),
            label="leaky",
        )
        self.assertFalse(leaky_res.passed)
        self.assertGreater(float(leaky_meta["max_abs_diff"]), 1e-3)


class TestOfflineCLI(unittest.TestCase):
    def test_cli_runs_deterministically_and_passes_all_invariants(self) -> None:
        r1 = run_demo(seed=42, n_sessions=180)
        r2 = run_demo(seed=42, n_sessions=180)
        self.assertEqual(r1, r2)
        self.assertTrue(r1["all_invariants_verified"])

        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["--json"])
        self.assertEqual(code, 0)
        parsed = json.loads(buf.getvalue())
        self.assertTrue(parsed["all_invariants_verified"])
        self.assertTrue(parsed["offline"])


if __name__ == "__main__":
    unittest.main()
