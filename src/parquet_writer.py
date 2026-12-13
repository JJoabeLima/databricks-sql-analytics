"""Escrita tipada em Apache Parquet com PyArrow."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

PARQUET_SCHEMA = pa.schema(
    [
        ("activity_id", pa.int64()),
        ("work_order_id", pa.string()),
        ("customer_account_id", pa.string()),
        ("scheduled_date", pa.date32()),
        ("year_month", pa.string()),
        ("status", pa.string()),
        ("region", pa.string()),
        ("unit_name", pa.string()),
        ("service_code", pa.string()),
        ("service_category", pa.string()),
        ("team_code", pa.string()),
        ("duration_minutes", pa.int64()),
        ("travel_minutes", pa.int64()),
        ("sla_target_minutes", pa.int64()),
        ("total_cycle_minutes", pa.int64()),
        ("sla_met", pa.bool_()),
        ("latitude", pa.float64()),
        ("longitude", pa.float64()),
        ("updated_at", pa.string()),
    ]
)


def write_parquet(df: pd.DataFrame, output_path: Path, compression: str = "snappy") -> dict[str, object]:
    """Grava o DataFrame em Parquet respeitando o schema explicito."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    ordered_cols = [field.name for field in PARQUET_SCHEMA]
    table = pa.Table.from_pandas(df[ordered_cols], schema=PARQUET_SCHEMA, preserve_index=False)
    pq.write_table(table, output_path, compression=compression)
    return {
        "output_path": str(output_path),
        "rows": table.num_rows,
        "columns": table.num_columns,
    }
