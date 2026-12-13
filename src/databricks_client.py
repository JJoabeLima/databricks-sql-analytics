"""Cliente de consulta em lotes para Databricks SQL Warehouse."""

from __future__ import annotations

import re
from typing import Iterator

import pandas as pd

from src.config import PipelineConfig, build_date_windows

_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _validate_identifier(value: str, label: str) -> str:
    if not _IDENTIFIER_RE.match(value):
        raise ValueError(f"Identificador SQL invalido para {label}: {value!r}")
    return value


def build_work_orders_query(
    catalog: str,
    schema: str,
    table: str,
    start_ts: str,
    end_ts: str,
) -> str:
    """Monta consulta SQL parametrizada com deduplicacao por activity_id via ROW_NUMBER()."""
    cat = _validate_identifier(catalog, "catalog")
    sch = _validate_identifier(schema, "schema")
    tbl = _validate_identifier(table, "table")

    return f"""
    WITH ranked_activities AS (
      SELECT
        a.activity_id,
        a.work_order_id,
        a.customer_account_id,
        CAST(a.scheduled_date AS DATE)                 AS scheduled_date,
        LOWER(TRIM(a.status))                          AS status,
        TRIM(a.region)                                 AS region,
        TRIM(a.unit_name)                              AS unit_name,
        TRIM(a.service_code)                           AS service_code,
        TRIM(a.service_category)                       AS service_category,
        TRIM(a.team_code)                              AS team_code,
        CAST(a.duration_minutes AS BIGINT)             AS duration_minutes,
        CAST(a.travel_minutes AS BIGINT)               AS travel_minutes,
        CAST(a.sla_target_minutes AS BIGINT)           AS sla_target_minutes,
        CAST(a.latitude AS DOUBLE)                     AS latitude,
        CAST(a.longitude AS DOUBLE)                    AS longitude,
        CAST(a.updated_at AS TIMESTAMP)                AS updated_at,
        ROW_NUMBER() OVER (
          PARTITION BY a.activity_id
          ORDER BY a.updated_at DESC
        ) AS rn
      FROM {cat}.{sch}.{tbl} a
      WHERE a.activity_id IS NOT NULL
        AND a.work_order_id IS NOT NULL
        AND a.scheduled_date >= TIMESTAMP '{start_ts}'
        AND a.scheduled_date <  TIMESTAMP '{end_ts}'
    )
    SELECT
      activity_id,
      work_order_id,
      customer_account_id,
      scheduled_date,
      status,
      region,
      unit_name,
      service_code,
      service_category,
      team_code,
      duration_minutes,
      travel_minutes,
      sla_target_minutes,
      latitude,
      longitude,
      updated_at
    FROM ranked_activities
    WHERE rn = 1
    """.strip()


def fetch_work_orders_in_batches(
    config: PipelineConfig,
    start_date: str,
    end_date: str,
) -> Iterator[pd.DataFrame]:
    """Executa consultas em janelas temporais no Databricks SQL e retorna blocos em DataFrame."""
    if not all([config.server_hostname, config.http_path, config.access_token]):
        raise RuntimeError(
            "Credenciais Databricks ausentes. Defina DATABRICKS_SERVER_HOSTNAME, "
            "DATABRICKS_HTTP_PATH e DATABRICKS_ACCESS_TOKEN ou execute com --demo."
        )

    from databricks import sql

    windows = build_date_windows(start_date, end_date, batch_days=config.batch_days)

    with sql.connect(
        server_hostname=config.server_hostname,
        http_path=config.http_path,
        access_token=config.access_token,
    ) as connection:
        with connection.cursor() as cursor:
            for start_ts, end_ts in windows:
                query = build_work_orders_query(
                    catalog=config.catalog,
                    schema=config.schema,
                    table=config.table,
                    start_ts=start_ts,
                    end_ts=end_ts,
                )
                cursor.execute(query)
                columns = [desc[0] for desc in cursor.description]
                while True:
                    rows = cursor.fetchmany(config.chunk_size)
                    if not rows:
                        break
                    yield pd.DataFrame.from_records(rows, columns=columns)
