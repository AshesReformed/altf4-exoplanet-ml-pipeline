import sqlite3

import pandas as pd
import pytest

from src.load import create_table_sql, load_table, save_csv, save_sqlite
from src.models import STORED_COLUMNS
from src.transform import add_size_category, clean_with_pandas
from src.validate import validate_records
from tests.conftest import make_row


@pytest.fixture
def final_df(settings):
    raw = pd.DataFrame([make_row("A", disc_year=2010), make_row("B", pl_rade=4.0, disc_year=None, pl_bmasse=None)])
    cleaned, _ = clean_with_pandas(raw)
    valid = validate_records(cleaned, settings).valid_df.drop(columns="pl_bmassprov")
    return add_size_category(valid, settings.radius_threshold)


def test_table_columns_match_the_model(settings, final_df):
    save_sqlite(final_df, settings)
    with sqlite3.connect(settings.database_path) as connection:
        names = [row[1] for row in connection.execute(f"PRAGMA table_info({settings.table_name})")]
    assert names == STORED_COLUMNS


def test_schema_has_primary_key_and_rules():
    sql = create_table_sql("exoplanets")
    assert "pl_name TEXT PRIMARY KEY" in sql
    assert "pl_rade REAL NOT NULL CHECK (pl_rade > 0)" in sql


def test_database_rejects_duplicates_and_bad_radius(settings, final_df):
    save_sqlite(final_df, settings)
    with sqlite3.connect(settings.database_path) as connection:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(f"INSERT INTO {settings.table_name} (pl_name, pl_rade, size_class, is_small_size) VALUES ('A', 1, 'small_size', 1)")
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(f"INSERT INTO {settings.table_name} (pl_name, pl_rade, size_class, is_small_size) VALUES ('Z', -1, 'small_size', 1)")


def test_missing_values_are_stored_as_null(settings, final_df):
    save_sqlite(final_df, settings)
    stored = load_table(settings).set_index("pl_name")
    assert pd.isna(stored.loc["B", "pl_bmasse"])
    assert pd.isna(stored.loc["B", "disc_year"])


def test_saving_twice_replaces_the_table(settings, final_df):
    save_sqlite(final_df, settings)
    save_sqlite(final_df, settings)
    assert len(load_table(settings)) == 2


def test_csv_round_trip_keeps_integers_clean(tmp_path, final_df):
    path = tmp_path / "out" / "planets.csv"
    save_csv(final_df, path)
    text = path.read_text()
    assert text.splitlines()[0].split(",") == STORED_COLUMNS
    assert "2010.0" not in text
    assert len(pd.read_csv(path)) == 2
