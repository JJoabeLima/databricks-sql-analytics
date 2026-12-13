"""Transformacoes e padronizacao analitica com pandas."""

from __future__ import annotations

import pandas as pd

STATUS_MAP = {
    "completed": "completed",
    "concluida": "completed",
    "not_executed": "not_executed",
    "nao executada": "not_executed",
    "cancelled": "cancelled",
    "cancelada": "cancelled",
}


def transform_work_orders(df: pd.DataFrame) -> pd.DataFrame:
    """Deduplica por activity_id, normaliza status e calcula metricas derivadas de SLA."""
    if df.empty:
        return df.copy()

    out = df.copy()

    out["updated_at"] = pd.to_datetime(out["updated_at"], errors="coerce")
    out = out.sort_values("updated_at", ascending=True, na_position="first")
    out = out.drop_duplicates(subset=["activity_id"], keep="last").reset_index(drop=True)

    scheduled = pd.to_datetime(out["scheduled_date"], errors="coerce")
    out["scheduled_date"] = scheduled.dt.date
    out["year_month"] = scheduled.dt.strftime("%Y-%m").fillna("unknown")

    raw_status = out["status"].astype(str).str.strip().str.lower()
    out["status"] = raw_status.map(STATUS_MAP).fillna("other")

    out["duration_minutes"] = pd.to_numeric(out["duration_minutes"], errors="coerce").fillna(0).astype("int64")
    out["travel_minutes"] = pd.to_numeric(out["travel_minutes"], errors="coerce").fillna(0).astype("int64")
    out["sla_target_minutes"] = pd.to_numeric(out["sla_target_minutes"], errors="coerce").fillna(0).astype("int64")

    out["total_cycle_minutes"] = out["duration_minutes"] + out["travel_minutes"]
    out["sla_met"] = (out["status"] == "completed") & (
        out["total_cycle_minutes"] <= out["sla_target_minutes"]
    )

    out["updated_at"] = out["updated_at"].dt.strftime("%Y-%m-%d %H:%M:%S").fillna("")
    return out
