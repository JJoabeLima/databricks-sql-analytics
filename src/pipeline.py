"""Orquestracao do pipeline em modo demonstracao (--demo) ou Databricks SQL."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.config import PipelineConfig, load_config
from src.databricks_client import fetch_work_orders_in_batches
from src.parquet_writer import write_parquet
from src.synthetic_data import generate_synthetic_work_orders
from src.transform import transform_work_orders


def run_pipeline(
    demo: bool = True,
    start_date: str = "2026-01-01",
    end_date: str = "2026-01-31",
    demo_rows: int = 500,
    seed: int = 42,
    output_filename: str | None = None,
    config: PipelineConfig | None = None,
) -> dict[str, object]:
    """Executa o fluxo completo e retorna metadados do arquivo Parquet gerado."""
    cfg = config or load_config()

    if demo:
        raw_df = generate_synthetic_work_orders(
            num_rows=demo_rows,
            seed=seed,
            start_date=start_date,
            end_date=end_date,
        )
        default_name = "work_orders_demo.parquet"
        mode = "demo"
    else:
        chunks = list(fetch_work_orders_in_batches(cfg, start_date=start_date, end_date=end_date))
        raw_df = pd.concat(chunks, ignore_index=True) if chunks else pd.DataFrame()
        default_name = f"work_orders_{start_date}_{end_date}.parquet"
        mode = "databricks"

    transformed_df = transform_work_orders(raw_df)
    target_path: Path = cfg.output_dir / (output_filename or default_name)
    stats = write_parquet(transformed_df, target_path)
    return {"mode": mode, **stats}
