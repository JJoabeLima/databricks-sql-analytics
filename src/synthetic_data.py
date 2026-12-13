"""Gerador deterministico de dados sinteticos para o modo demonstracao (--demo)."""

from __future__ import annotations

from datetime import datetime, timedelta
import random

import pandas as pd

REGIONS_AND_UNITS = [
    ("Regiao Norte", "Unidade Alpha"),
    ("Regiao Sul", "Unidade Beta"),
    ("Regiao Leste", "Unidade Gamma"),
    ("Regiao Oeste", "Unidade Delta"),
]

SERVICES = [
    ("SRV-101", "Inspecao Preventiva", 60),
    ("SRV-204", "Manutencao Corretiva", 120),
    ("SRV-309", "Atendimento Emergencial", 90),
    ("SRV-412", "Instalacao de Medidor", 75),
]

STATUSES = ["completed", "completed", "completed", "not_executed", "cancelled"]


def generate_synthetic_work_orders(
    num_rows: int = 500,
    seed: int = 42,
    start_date: str = "2026-01-01",
    end_date: str = "2026-01-31",
) -> pd.DataFrame:
    """Gera DataFrame sintetico e deterministico de ordens de servico de campo."""
    if num_rows <= 0:
        raise ValueError("num_rows deve ser maior que zero.")

    rng = random.Random(seed)
    dt_start = datetime.strptime(start_date, "%Y-%m-%d")
    dt_end = datetime.strptime(end_date, "%Y-%m-%d")
    span_days = max((dt_end - dt_start).days, 1)

    records: list[dict[str, object]] = []
    for idx in range(1, num_rows + 1):
        region, unit_name = rng.choice(REGIONS_AND_UNITS)
        service_code, service_category, sla_target = rng.choice(SERVICES)
        status = rng.choice(STATUSES)

        day_offset = rng.randint(0, span_days - 1)
        scheduled_dt = (dt_start + timedelta(days=day_offset)).date()
        updated_dt = dt_start + timedelta(
            days=day_offset,
            hours=rng.randint(8, 19),
            minutes=rng.randint(0, 59),
        )

        duration = rng.randint(20, 150) if status == "completed" else rng.randint(5, 30)
        travel = rng.randint(8, 45)

        records.append(
            {
                "activity_id": 100_000 + idx,
                "work_order_id": f"WO-2026-{idx:06d}",
                "customer_account_id": f"ACC-{rng.randint(10000, 99999)}",
                "scheduled_date": scheduled_dt,
                "status": status,
                "region": region,
                "unit_name": unit_name,
                "service_code": service_code,
                "service_category": service_category,
                "team_code": f"TEAM-{rng.randint(1, 18):02d}",
                "duration_minutes": duration,
                "travel_minutes": travel,
                "sla_target_minutes": sla_target,
                "latitude": round(-23.60 + rng.uniform(-0.15, 0.15), 6),
                "longitude": round(-46.65 + rng.uniform(-0.15, 0.15), 6),
                "updated_at": updated_dt.strftime("%Y-%m-%d %H:%M:%S"),
            }
        )

    return pd.DataFrame.from_records(records)
