import pandas as pd

from src.models import NUMERIC_COLUMNS, SOURCE_COLUMNS


def clean_with_pandas(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    dataframe = raw_df.copy().replace(r"^\s*$", pd.NA, regex=True)

    for column in SOURCE_COLUMNS:
        if column not in dataframe.columns:
            dataframe[column] = pd.NA
    for column in NUMERIC_COLUMNS:
        dataframe[column] = pd.to_numeric(dataframe[column], errors="coerce")

    before = len(dataframe)
    dataframe = dataframe.drop_duplicates(subset=["pl_name"], keep="first")
    return dataframe[SOURCE_COLUMNS].reset_index(drop=True), before - len(dataframe)


def add_size_category(dataframe: pd.DataFrame, threshold: float) -> pd.DataFrame:
    result = dataframe.copy()
    is_small = result["pl_rade"] < threshold
    result["size_class"] = is_small.map({True: "small_size", False: "larger_size"})
    result["is_small_size"] = is_small.astype(int)
    return result
