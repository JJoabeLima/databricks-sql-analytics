"""Ponto de entrada CLI para executar o pipeline em modo demo ou Databricks."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.pipeline import run_pipeline


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Extrai ordens de servico (Databricks SQL ou dados sinteticos) e exporta Parquet."
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Executa 100%% localmente com dados sinteticos (sem Databricks).",
    )
    parser.add_argument("--start-date", default="2026-01-01", help="Data inicial (YYYY-MM-DD).")
    parser.add_argument("--end-date", default="2026-01-31", help="Data final exclusiva (YYYY-MM-DD).")
    parser.add_argument("--rows", type=int, default=500, help="Quantidade de linhas no modo --demo.")
    parser.add_argument("--seed", type=int, default=42, help="Seed deterministica do modo --demo.")
    parser.add_argument("--output", default=None, help="Nome opcional do arquivo .parquet em outputs/.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result = run_pipeline(
        demo=args.demo,
        start_date=args.start_date,
        end_date=args.end_date,
        demo_rows=args.rows,
        seed=args.seed,
        output_filename=args.output,
    )
    print(
        f"Concluido [{result['mode']}] | Linhas: {result['rows']} | "
        f"Colunas: {result['columns']} | Arquivo: {result['output_path']}"
    )


if __name__ == "__main__":
    main()
