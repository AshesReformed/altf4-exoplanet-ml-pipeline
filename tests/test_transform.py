import pandas as pd

from src.models import SOURCE_COLUMNS
from src.transform import add_size_category, clean_with_pandas
from tests.conftest import make_row


def test_clean_removes_duplicates_and_blanks_and_fills_columns():
    raw = pd.DataFrame([
        {"pl_name": "A", "pl_rade": "1.5", "pl_orbper": " "},
        {"pl_name": "A", "pl_rade": "9.9", "pl_orbper": "3"},
        {"pl_name": "B", "pl_rade": "oops"},
    ])
    cleaned, duplicates = clean_with_pandas(raw)

    assert duplicates == 1
    assert list(cleaned.columns) == SOURCE_COLUMNS
    assert cleaned.loc[cleaned["pl_name"] == "A", "pl_rade"].item() == 1.5
    assert pd.isna(cleaned.loc[0, "pl_orbper"])
    assert pd.isna(cleaned.loc[1, "pl_rade"])


def test_size_category_uses_the_threshold():
    df = pd.DataFrame([make_row("S", pl_rade=1.99), make_row("E", pl_rade=2.0), make_row("L", pl_rade=8.0)])
    result = add_size_category(df, 2.0)
    assert result["size_class"].tolist() == ["small_size", "larger_size", "larger_size"]
    assert result["is_small_size"].tolist() == [1, 0, 0]
    assert add_size_category(df, 9.0)["is_small_size"].sum() == 3
