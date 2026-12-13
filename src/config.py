"""Configuracao do pipeline via variaveis de ambiente e janelas temporais."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
import os
from pathlib import Path


@dataclass(frozen=True)
class PipelineConfig:
    """Parametros de execucao do pipeline de extracao e exportacao Parquet."""

    server_hostname: str
    http_path: str
    access_token: str
    catalog: str
    schema: str
    table: str
    batch_days: int
    chunk_size: int
    output_dir: Path


def load_env_file(env_path: Path) -> None:
    """Carrega pares CHAVE=VALOR de um arquivo .env sem sobrescrever variaveis ja definidas."""
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


def load_config(project_root: Path | None = None) -> PipelineConfig:
    """Le configuracoes a partir de .env (se existir) e variaveis de ambiente."""
    root = project_root or Path(__file__).resolve().parent.parent
    load_env_file(root / ".env")

    output_raw = os.getenv("PIPELINE_OUTPUT_DIR", "outputs")
    output_path = Path(output_raw)
    if not output_path.is_absolute():
        output_path = root / output_path

    return PipelineConfig(
        server_hostname=os.getenv("DATABRICKS_SERVER_HOSTNAME", ""),
        http_path=os.getenv("DATABRICKS_HTTP_PATH", ""),
        access_token=os.getenv("DATABRICKS_ACCESS_TOKEN", ""),
        catalog=os.getenv("DATABRICKS_CATALOG", "analytics_demo"),
        schema=os.getenv("DATABRICKS_SCHEMA", "field_ops"),
        table=os.getenv("DATABRICKS_TABLE", "work_orders"),
        batch_days=int(os.getenv("PIPELINE_BATCH_DAYS", "7")),
        chunk_size=int(os.getenv("PIPELINE_CHUNK_SIZE", "50000")),
        output_dir=output_path,
    )


def build_date_windows(start_date: str, end_date: str, batch_days: int = 7) -> list[tuple[str, str]]:
    """Divide um intervalo [start_date, end_date) em lotes diarios para evitar timeout/expiracao."""
    if batch_days <= 0:
        raise ValueError("batch_days deve ser maior que zero.")

    current = datetime.strptime(start_date, "%Y-%m-%d")
    end_dt = datetime.strptime(end_date, "%Y-%m-%d")
    if current >= end_dt:
        raise ValueError("start_date deve ser anterior a end_date.")

    windows: list[tuple[str, str]] = []
    while current < end_dt:
        next_dt = min(current + timedelta(days=batch_days), end_dt)
        windows.append(
            (current.strftime("%Y-%m-%d 00:00:00"), next_dt.strftime("%Y-%m-%d 00:00:00"))
        )
        current = next_dt
    return windows
