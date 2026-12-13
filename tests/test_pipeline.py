"""Testes unitarios e de integracao local para o pipeline."""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest

import pandas as pd
import pyarrow.parquet as pq

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import PipelineConfig, build_date_windows
from src.databricks_client import build_work_orders_query
from src.pipeline import run_pipeline
from src.synthetic_data import generate_synthetic_work_orders
from src.transform import transform_work_orders


class TestDatabricksSqlAnalytics(unittest.TestCase):
    def test_build_date_windows(self) -> None:
        windows = build_date_windows("2026-01-01", "2026-01-16", batch_days=7)
        self.assertEqual(len(windows), 3)
        self.assertEqual(windows[0], ("2026-01-01 00:00:00", "2026-01-08 00:00:00"))
        self.assertEqual(windows[-1], ("2026-01-15 00:00:00", "2026-01-16 00:00:00"))

    def test_build_work_orders_query_rejects_invalid_identifier(self) -> None:
        with self.assertRaises(ValueError):
            build_work_orders_query("bad;drop", "field_ops", "work_orders", "2026-01-01", "2026-01-02")

    def test_synthetic_data_is_deterministic(self) -> None:
        df1 = generate_synthetic_work_orders(num_rows=50, seed=123)
        df2 = generate_synthetic_work_orders(num_rows=50, seed=123)
        pd.testing.assert_frame_equal(df1, df2)

    def test_transform_deduplicates_and_computes_sla(self) -> None:
        raw = pd.DataFrame(
            [
                {
                    "activity_id": 1,
                    "work_order_id": "WO-1",
                    "customer_account_id": "ACC-1",
                    "scheduled_date": "2026-01-10",
                    "status": "Concluida",
                    "region": "Regiao Norte",
                    "unit_name": "Unidade Alpha",
                    "service_code": "SRV-101",
                    "service_category": "Inspecao",
                    "team_code": "TEAM-01",
                    "duration_minutes": 40,
                    "travel_minutes": 15,
                    "sla_target_minutes": 60,
                    "latitude": -23.5,
                    "longitude": -46.6,
                    "updated_at": "2026-01-10 09:00:00",
                },
                {
                    "activity_id": 1,
                    "work_order_id": "WO-1",
                    "customer_account_id": "ACC-1",
                    "scheduled_date": "2026-01-10",
                    "status": "completed",
                    "region": "Regiao Norte",
                    "unit_name": "Unidade Alpha",
                    "service_code": "SRV-101",
                    "service_category": "Inspecao",
                    "team_code": "TEAM-01",
                    "duration_minutes": 45,
                    "travel_minutes": 10,
                    "sla_target_minutes": 60,
                    "latitude": -23.5,
                    "longitude": -46.6,
                    "updated_at": "2026-01-10 10:00:00",
                },
            ]
        )
        transformed = transform_work_orders(raw)
        self.assertEqual(len(transformed), 1)
        self.assertEqual(transformed.loc[0, "year_month"], "2026-01")
        self.assertEqual(int(transformed.loc[0, "total_cycle_minutes"]), 55)
        self.assertTrue(bool(transformed.loc[0, "sla_met"]))

    def test_end_to_end_demo_writes_valid_parquet(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg = PipelineConfig(
                server_hostname="",
                http_path="",
                access_token="",
                catalog="analytics_demo",
                schema="field_ops",
                table="work_orders",
                batch_days=7,
                chunk_size=100,
                output_dir=Path(tmpdir),
            )
            result = run_pipeline(demo=True, demo_rows=120, seed=7, config=cfg)
            self.assertEqual(result["mode"], "demo")
            self.assertEqual(result["rows"], 120)
            self.assertEqual(result["columns"], 19)
            out_file = Path(str(result["output_path"]))
            self.assertTrue(out_file.is_file())
            table = pq.read_table(out_file)
            self.assertEqual(table.num_rows, 120)
            self.assertEqual(table.num_columns, 19)


if __name__ == "__main__":
    unittest.main()
