import json
import sqlite3

import pandas as pd

from src import pipeline
from src.models import PipelineSummary
from tests.conftest import make_row


def test_pipeline_writes_all_outputs(settings, raw_df):
    summary = pipeline.process(raw_df, settings)

    assert summary.raw_records_received == 31
    assert summary.records_loaded == 31
    assert summary.small_size_records == 10
    for path in (settings.csv_path, settings.database_path, settings.rejected_csv_path,
                 settings.summary_path, settings.findings_path):
        assert path.exists(), path
    assert len(list(settings.plots_dir.glob("*.png"))) == 6

    stored = json.loads(settings.summary_path.read_text())
    assert PipelineSummary.model_validate(stored).records_loaded == 31
    assert len(pd.read_csv(settings.csv_path)) == 31


def test_pipeline_rejects_and_reports_bad_records(settings, raw_df):
    bad = pd.concat([raw_df, pd.DataFrame([make_row("Broken b", pl_rade=-3)])], ignore_index=True)
    summary = pipeline.process(bad, settings)

    assert summary.records_rejected == 1
    assert summary.records_loaded == 31
    assert "Broken b" in settings.rejected_csv_path.read_text()
    with sqlite3.connect(settings.database_path) as connection:
        assert connection.execute("SELECT COUNT(*) FROM exoplanets WHERE pl_name = 'Broken b'").fetchone()[0] == 0


def test_pipeline_uses_the_configured_threshold(tmp_path, raw_df):
    from src.config import Settings

    summary = pipeline.process(raw_df, Settings(output_dir=tmp_path / "o", radius_threshold=5.0))
    assert summary.small_size_records > 10
