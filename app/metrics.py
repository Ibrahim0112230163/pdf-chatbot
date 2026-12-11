"""Persist aggregate request timings and optional provider cost estimates."""
import os
import sqlite3
from contextlib import closing
from decimal import Decimal, InvalidOperation
from pathlib import Path


class MetricsStore:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        input_price = os.getenv("LLM_INPUT_PRICE_PER_MILLION")
        output_price = os.getenv("LLM_OUTPUT_PRICE_PER_MILLION")
        if bool(input_price) != bool(output_price):
            raise ValueError("Configure both LLM token prices or neither")
        try:
            self.input_price = Decimal(input_price) if input_price else None
            self.output_price = Decimal(output_price) if output_price else None
        except InvalidOperation as exc:
            raise ValueError("LLM token prices must be non-negative numbers") from exc
        if any(
            price is not None and (not price.is_finite() or price < 0)
            for price in (self.input_price, self.output_price)
        ):
            raise ValueError("LLM token prices must be non-negative numbers")
        with closing(self._connect()) as connection:
            with connection:
                connection.execute(
                    """CREATE TABLE IF NOT EXISTS request_metrics (
                        id INTEGER PRIMARY KEY,
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        latency_ms REAL NOT NULL,
                        input_tokens INTEGER,
                        output_tokens INTEGER,
                        estimated_cost_usd REAL
                    )"""
                )

    def _connect(self):
        return sqlite3.connect(self.path, timeout=10)

    def record(self, metrics):
        input_tokens = metrics["input_tokens"]
        output_tokens = metrics["output_tokens"]
        estimated_cost = None
        if (self.input_price is not None and self.output_price is not None
                and input_tokens is not None and output_tokens is not None):
            estimated_cost = float(
                (Decimal(input_tokens) * self.input_price
                 + Decimal(output_tokens) * self.output_price) / Decimal(1_000_000)
            )
        with closing(self._connect()) as connection:
            with connection:
                connection.execute(
                    """INSERT INTO request_metrics
                       (latency_ms, input_tokens, output_tokens, estimated_cost_usd)
                       VALUES (?, ?, ?, ?)""",
                    (metrics["latency_ms"], input_tokens, output_tokens, estimated_cost),
                )
        return estimated_cost

    def summary(self):
        with closing(self._connect()) as connection:
            row = connection.execute(
                """SELECT COUNT(*), AVG(latency_ms), SUM(input_tokens), SUM(output_tokens),
                          SUM(estimated_cost_usd), COUNT(estimated_cost_usd)
                   FROM request_metrics"""
            ).fetchone()
        return {
            "requests": row[0],
            "average_latency_ms": round(row[1], 3) if row[1] is not None else None,
            "input_tokens": row[2] or 0,
            "output_tokens": row[3] or 0,
            "estimated_cost_usd": round(row[4], 8) if row[4] is not None else None,
            "priced_requests": row[5],
        }
