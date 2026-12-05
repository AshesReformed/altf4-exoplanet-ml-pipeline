import pandas as pd

from src.transform import clean_with_pandas
from src.validate import validate_records
from tests.conftest import make_row


def run(rows, settings):
    cleaned, _ = clean_with_pandas(pd.DataFrame(rows))
    return validate_records(cleaned, settings)


def test_rejected_planets_are_reported_with_reasons(settings):
    report = run([make_row("Good"), make_row("Bad", pl_rade=-1), make_row("   ")], settings)
    assert report.valid_df["pl_name"].tolist() == ["Good"]
    assert len(report.rejected_df) == 2
    assert "pl_rade" in report.rejected_df.loc[report.rejected_df["pl_name"] == "Bad", "validation_errors"].item()


def test_bad_optional_values_are_counted_not_rejected(settings):
    report = run([make_row("A", pl_eqt=-5), make_row("B", pl_eqt=-9, st_mass=0), make_row("C")], settings)
    assert len(report.valid_df) == 3
    assert report.rejected_df.empty
    assert report.set_missing == {"pl_eqt": 2, "st_mass": 1}


def test_estimated_masses_are_removed(settings):
    rows = [
        make_row("Measured", pl_bmasse=5.0, pl_bmassprov="Mass"),
        make_row("Estimated", pl_bmasse=6.0, pl_bmassprov="Mass-Radius relationship"),
        make_row("Unknown", pl_bmasse=7.0, pl_bmassprov=None),
    ]
    report = run(rows, settings).valid_df.set_index("pl_name")
    assert report.loc["Measured", "pl_bmasse"] == 5.0
    assert pd.isna(report.loc["Estimated", "pl_bmasse"])
    assert report.loc["Unknown", "pl_bmasse"] == 7.0


def test_estimated_mass_count_is_reported(settings):
    rows = [make_row("E1", pl_bmassprov="Mass-Radius relationship"), make_row("E2", pl_bmassprov="Mass-Radius relationship")]
    assert run(rows, settings).estimated_masses_removed == 2


def test_missing_discovery_year_stays_an_integer_column(settings):
    report = run([make_row("A", disc_year=2010), make_row("B", disc_year=None)], settings)
    assert str(report.valid_df["disc_year"].dtype) == "Int64"
