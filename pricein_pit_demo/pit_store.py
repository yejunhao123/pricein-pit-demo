"""Bitemporal Point-in-Time (PIT) SQLite store and deterministic synthetic generator.

All data generated here is purely synthetic and runs 100% offline using only
the Python standard library.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
import math
import random
import sqlite3
from typing import Dict, Iterable, List, Optional, Sequence, Tuple


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS market_bars (
    session      TEXT PRIMARY KEY,
    close_utc    TEXT NOT NULL,
    signal_utc   TEXT NOT NULL,
    close_price  REAL NOT NULL,
    daily_return REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS macro_vintages (
    series       TEXT NOT NULL,
    period       TEXT NOT NULL,
    released_utc TEXT NOT NULL,
    value        REAL NOT NULL,
    revision_tag TEXT NOT NULL,
    PRIMARY KEY (series, period, released_utc)
);

CREATE INDEX IF NOT EXISTS idx_macro_series_release
    ON macro_vintages(series, released_utc, period);
"""


def parse_utc_iso(ts: str) -> datetime:
    """Parse canonical ISO-8601 UTC timestamp (`YYYY-MM-DDTHH:MM:SSZ`)."""
    if not ts.endswith("Z"):
        raise ValueError(f"Expected UTC timestamp ending in 'Z', got: {ts!r}")
    return datetime.fromisoformat(ts[:-1]).replace(tzinfo=timezone.utc)


@dataclass(frozen=True)
class MarketBar:
    session: str
    close_utc: str
    signal_utc: str
    close_price: float
    daily_return: float


@dataclass(frozen=True)
class MacroVintage:
    series: str
    period: str
    released_utc: str
    value: float
    revision_tag: str


class PITStore:
    """Minimal bitemporal SQLite store supporting strict Point-in-Time reads."""

    def __init__(self, db_path: str = ":memory:") -> None:
        self._conn = sqlite3.connect(db_path)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(SCHEMA_SQL)

    def __enter__(self) -> "PITStore":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def close(self) -> None:
        self._conn.close()

    def insert_bars(self, bars: Iterable[MarketBar]) -> None:
        rows = [
            (b.session, b.close_utc, b.signal_utc, float(b.close_price), float(b.daily_return))
            for b in bars
        ]
        with self._conn:
            self._conn.executemany(
                """
                INSERT OR REPLACE INTO market_bars
                    (session, close_utc, signal_utc, close_price, daily_return)
                VALUES (?, ?, ?, ?, ?)
                """,
                rows,
            )

    def insert_vintages(self, vintages: Iterable[MacroVintage]) -> None:
        rows = [
            (v.series, v.period, v.released_utc, float(v.value), v.revision_tag)
            for v in vintages
        ]
        with self._conn:
            self._conn.executemany(
                """
                INSERT OR REPLACE INTO macro_vintages
                    (series, period, released_utc, value, revision_tag)
                VALUES (?, ?, ?, ?, ?)
                """,
                rows,
            )

    def list_bars(self, up_to_session: Optional[str] = None) -> List[MarketBar]:
        if up_to_session is None:
            cur = self._conn.execute(
                "SELECT session, close_utc, signal_utc, close_price, daily_return "
                "FROM market_bars ORDER BY session ASC"
            )
        else:
            cur = self._conn.execute(
                "SELECT session, close_utc, signal_utc, close_price, daily_return "
                "FROM market_bars WHERE session <= ? ORDER BY session ASC",
                (up_to_session,),
            )
        return [
            MarketBar(
                session=str(r["session"]),
                close_utc=str(r["close_utc"]),
                signal_utc=str(r["signal_utc"]),
                close_price=float(r["close_price"]),
                daily_return=float(r["daily_return"]),
            )
            for r in cur.fetchall()
        ]

    def query_macro_as_of(
        self,
        series: str,
        as_of_utc: str,
        period: Optional[str] = None,
    ) -> Optional[MacroVintage]:
        """Return the latest macro vintage visible at `as_of_utc` (`released_utc <= as_of_utc`).

        If `period` is supplied, returns the latest revision for that exact observation
        period known at `as_of_utc`. Otherwise returns the latest revision of the most
        recent observation period known at `as_of_utc`.
        """
        as_of_dt = parse_utc_iso(as_of_utc)
        if period is not None:
            cur = self._conn.execute(
                """
                SELECT series, period, released_utc, value, revision_tag
                FROM macro_vintages
                WHERE series = ? AND period = ?
                ORDER BY released_utc ASC
                """,
                (series, period),
            )
        else:
            cur = self._conn.execute(
                """
                SELECT series, period, released_utc, value, revision_tag
                FROM macro_vintages
                WHERE series = ?
                ORDER BY period ASC, released_utc ASC
                """,
                (series,),
            )

        eligible: List[MacroVintage] = []
        for r in cur.fetchall():
            rel = str(r["released_utc"])
            if parse_utc_iso(rel) <= as_of_dt:
                eligible.append(
                    MacroVintage(
                        series=str(r["series"]),
                        period=str(r["period"]),
                        released_utc=rel,
                        value=float(r["value"]),
                        revision_tag=str(r["revision_tag"]),
                    )
                )
        if not eligible:
            return None

        # Choose the most recent period, and within that period the latest release <= as_of_utc.
        eligible.sort(key=lambda v: (v.period, parse_utc_iso(v.released_utc)))
        return eligible[-1]

    def query_macro_panel_as_of(self, series: str, as_of_utc: str) -> Dict[str, MacroVintage]:
        """Return `{period: latest_known_vintage}` strictly as known at `as_of_utc`."""
        as_of_dt = parse_utc_iso(as_of_utc)
        cur = self._conn.execute(
            """
            SELECT series, period, released_utc, value, revision_tag
            FROM macro_vintages
            WHERE series = ?
            ORDER BY period ASC, released_utc ASC
            """,
            (series,),
        )
        panel: Dict[str, MacroVintage] = {}
        for r in cur.fetchall():
            rel = str(r["released_utc"])
            if parse_utc_iso(rel) <= as_of_dt:
                v = MacroVintage(
                    series=str(r["series"]),
                    period=str(r["period"]),
                    released_utc=rel,
                    value=float(r["value"]),
                    revision_tag=str(r["revision_tag"]),
                )
                prev = panel.get(v.period)
                if prev is None or parse_utc_iso(v.released_utc) >= parse_utc_iso(prev.released_utc):
                    panel[v.period] = v
        return panel

    def query_macro_latest_unfiltered(
        self,
        series: str,
        period: Optional[str] = None,
    ) -> Optional[MacroVintage]:
        """INTENTIONALLY NON-CAUSAL helper used only to demonstrate revision leakage."""
        if period is not None:
            cur = self._conn.execute(
                """
                SELECT series, period, released_utc, value, revision_tag
                FROM macro_vintages
                WHERE series = ? AND period = ?
                ORDER BY released_utc DESC
                LIMIT 1
                """,
                (series, period),
            )
        else:
            cur = self._conn.execute(
                """
                SELECT series, period, released_utc, value, revision_tag
                FROM macro_vintages
                WHERE series = ?
                ORDER BY period DESC, released_utc DESC
                LIMIT 1
                """,
                (series,),
            )
        row = cur.fetchone()
        if row is None:
            return None
        return MacroVintage(
            series=str(row["series"]),
            period=str(row["period"]),
            released_utc=str(row["released_utc"]),
            value=float(row["value"]),
            revision_tag=str(row["revision_tag"]),
        )


def _generate_weekdays(start: date, count: int) -> List[date]:
    days: List[date] = []
    cur = start
    while len(days) < count:
        if cur.weekday() < 5:
            days.append(cur)
        cur += timedelta(days=1)
    return days


def generate_synthetic_pit_dataset(
    store: PITStore,
    *,
    seed: int = 42,
    n_sessions: int = 180,
    start_date: date = date(2025, 1, 2),
) -> Tuple[List[MarketBar], List[MacroVintage]]:
    """Populate `store` with deterministic synthetic market bars and revised macro vintages."""
    rng = random.Random(seed)
    trading_days = _generate_weekdays(start_date, n_sessions)

    bars: List[MarketBar] = []
    price = 100.0
    for idx, d in enumerate(trading_days):
        # Introduce a deterministic synthetic regime shift halfway through the sample
        # so full-sample statistics differ materially from expanding causal statistics.
        drift = 0.0008 if idx < n_sessions // 2 else -0.0014
        vol = 0.009 if idx < n_sessions // 2 else 0.018
        ret = drift + vol * rng.gauss(0.0, 1.0)
        ret = max(-0.08, min(0.08, ret))
        price = price * (1.0 + ret)
        close_utc = f"{d.isoformat()}T21:00:00Z"
        signal_utc = f"{d.isoformat()}T21:15:00Z"
        bars.append(
            MarketBar(
                session=d.isoformat(),
                close_utc=close_utc,
                signal_utc=signal_utc,
                close_price=round(price, 6),
                daily_return=round(ret, 8),
            )
        )

    # Monthly synthetic inflation indicator ("SYN_CPI_YOY") with realistic publication lag
    # (~12 days after month-end) and a material revision released 30 days later.
    vintages: List[MacroVintage] = [
        MacroVintage("SYN_CPI_YOY", "2024-12", "2025-01-14T13:30:00Z", 0.0240, "initial"),
        MacroVintage("SYN_CPI_YOY", "2024-12", "2025-02-13T13:30:00Z", 0.0275, "revised_1"),
        MacroVintage("SYN_CPI_YOY", "2025-01", "2025-02-13T13:30:00Z", 0.0250, "initial"),
        MacroVintage("SYN_CPI_YOY", "2025-01", "2025-03-13T13:30:00Z", 0.0310, "revised_1"),
        MacroVintage("SYN_CPI_YOY", "2025-02", "2025-03-13T13:30:00Z", 0.0290, "initial"),
        MacroVintage("SYN_CPI_YOY", "2025-02", "2025-04-11T13:30:00Z", 0.0335, "revised_1"),
        MacroVintage("SYN_CPI_YOY", "2025-03", "2025-04-11T13:30:00Z", 0.0320, "initial"),
        MacroVintage("SYN_CPI_YOY", "2025-03", "2025-05-13T13:30:00Z", 0.0360, "revised_1"),
        MacroVintage("SYN_CPI_YOY", "2025-04", "2025-05-13T13:30:00Z", 0.0340, "initial"),
        MacroVintage("SYN_CPI_YOY", "2025-04", "2025-06-12T13:30:00Z", 0.0385, "revised_1"),
        MacroVintage("SYN_CPI_YOY", "2025-05", "2025-06-12T13:30:00Z", 0.0370, "initial"),
        MacroVintage("SYN_CPI_YOY", "2025-05", "2025-07-15T13:30:00Z", 0.0345, "revised_1"),
        MacroVintage("SYN_CPI_YOY", "2025-06", "2025-07-15T13:30:00Z", 0.0315, "initial"),
        MacroVintage("SYN_CPI_YOY", "2025-06", "2025-08-14T13:30:00Z", 0.0295, "revised_1"),
    ]

    store.insert_bars(bars)
    store.insert_vintages(vintages)
    return bars, vintages
