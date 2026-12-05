from datetime import datetime, timezone

import pandas as pd

from src.config import Settings, get_settings
from src.eda import run_eda
from src.extract import fetch_exoplanets
from src.load import load_table, save_csv, save_sqlite
from src.models import PipelineSummary
from src.transform import add_size_category, clean_with_pandas
from src.validate import validate_records


def process(raw_df: pd.DataFrame, settings: Settings) -> PipelineSummary:
    cleaned_df, duplicates_removed = clean_with_pandas(raw_df)
    report = validate_records(cleaned_df, settings)

    if report.valid_df.empty:
        raise RuntimeError("No valid records remain after Pydantic validation.")

    final_df = add_size_category(report.valid_df.drop(columns="pl_bmassprov"), settings.radius_threshold)

    settings.output_dir.mkdir(parents=True, exist_ok=True)
    save_csv(final_df, settings.csv_path)
    save_csv(report.rejected_df, settings.rejected_csv_path)
    save_sqlite(final_df, settings)
    run_eda(load_table(settings), settings)

    small = int(final_df["is_small_size"].sum())
    summary = PipelineSummary(
        run_utc=datetime.now(timezone.utc).isoformat(),
        raw_records_received=len(raw_df),
        duplicates_removed=duplicates_removed,
        records_rejected=len(report.rejected_df),
        optional_values_set_missing=report.set_missing,
        estimated_masses_removed=report.estimated_masses_removed,
        records_loaded=len(final_df),
        small_size_records=small,
        larger_size_records=len(final_df) - small,
        radius_threshold_earth_radii=settings.radius_threshold,
        database_path=str(settings.database_path),
        csv_path=str(settings.csv_path),
    )
    settings.summary_path.write_text(summary.model_dump_json(indent=2), encoding="utf-8")

    print("\n--- Pipeline summary ---")
    for key, value in summary.model_dump().items():
        print(f"{key}: {value}")
    print("\nPipeline completed successfully.")
    return summary


def run_pipeline(settings: Settings | None = None) -> PipelineSummary:
    settings = settings or get_settings()
    print("=" * 60)
    print("P4AI PROJECT 1: EXOPLANET ETL + EDA PIPELINE")
    print("=" * 60)
    return process(fetch_exoplanets(settings), settings)
