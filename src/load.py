import sqlite3
from pathlib import Path

import pandas as pd

from src.config import Settings
from src.models import STORED_COLUMNS, sql_type

COLUMN_RULES = {
    "pl_name": " PRIMARY KEY",
    "pl_rade": " NOT NULL CHECK (pl_rade > 0)",
    "size_class": " NOT NULL CHECK (size_class IN ('small_size', 'larger_size'))",
    "is_small_size": " NOT NULL CHECK (is_small_size IN (0, 1))",
}


def create_table_sql(table_name: str) -> str:
    columns = ",\n    ".join(
        f"{column} {sql_type(column)}{COLUMN_RULES.get(column, '')}" for column in STORED_COLUMNS
    )
    return f"CREATE TABLE {table_name} (\n    {columns}\n)"


def save_csv(dataframe: pd.DataFrame, csv_path: Path) -> None:
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    dataframe.to_csv(csv_path, index=False)


def save_sqlite(dataframe: pd.DataFrame, settings: Settings) -> None:
    settings.database_path.parent.mkdir(parents=True, exist_ok=True)
    table = settings.table_name

    with sqlite3.connect(settings.database_path) as connection:
        connection.execute(f"DROP TABLE IF EXISTS {table}")
        connection.execute(create_table_sql(table))
        dataframe[STORED_COLUMNS].to_sql(table, connection, if_exists="append", index=False)
        connection.execute(f"CREATE INDEX idx_{table}_method ON {table} (discoverymethod)")
        connection.execute(f"CREATE INDEX idx_{table}_host ON {table} (hostname)")


def load_table(settings: Settings) -> pd.DataFrame:
    with sqlite3.connect(settings.database_path) as connection:
        return pd.read_sql_query(f"SELECT * FROM {settings.table_name}", connection)
