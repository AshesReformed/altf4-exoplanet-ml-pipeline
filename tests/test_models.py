import pytest
from pydantic import ValidationError

from src.models import NUMERIC_COLUMNS, SOURCE_COLUMNS, STORED_COLUMNS, Planet, sql_type
from tests.conftest import make_row


def test_valid_planet_is_accepted():
    planet = Planet.model_validate(make_row())
    assert planet.pl_name == "Planet A b"
    assert planet.pl_rade == 1.2


@pytest.mark.parametrize("bad_radius", [0, -1.5, float("inf"), float("nan"), "wide"])
def test_bad_radius_rejects_the_planet(bad_radius):
    with pytest.raises(ValidationError):
        Planet.model_validate(make_row(pl_rade=bad_radius))


def test_empty_name_rejects_the_planet():
    with pytest.raises(ValidationError):
        Planet.model_validate(make_row(name="   "))


@pytest.mark.parametrize("field", ["pl_bmasse", "pl_orbper", "pl_eqt", "st_teff", "st_rad", "st_mass"])
@pytest.mark.parametrize("bad_value", [0, -3.0, float("inf"), "n/a"])
def test_bad_optional_measurement_becomes_missing(field, bad_value):
    planet = Planet.model_validate(make_row(**{field: bad_value}))
    assert getattr(planet, field) is None
    assert planet.pl_rade == 1.2


def test_negative_metallicity_is_valid():
    assert Planet.model_validate(make_row(st_met=-0.4)).st_met == -0.4


def test_impossible_discovery_year_becomes_missing():
    assert Planet.model_validate(make_row(disc_year=1700)).disc_year is None


def test_unknown_fields_are_ignored_and_text_is_stripped():
    planet = Planet.model_validate(make_row(name="  Kepler-1 b  ", surprise="x"))
    assert planet.pl_name == "Kepler-1 b"
    assert not hasattr(planet, "surprise")


def test_column_lists_come_from_the_model():
    assert SOURCE_COLUMNS == list(Planet.model_fields)
    assert "pl_bmassprov" not in STORED_COLUMNS
    assert STORED_COLUMNS[-2:] == ["size_class", "is_small_size"]
    assert "pl_name" not in NUMERIC_COLUMNS
    assert {"pl_rade", "disc_year", "st_met"} <= set(NUMERIC_COLUMNS)


def test_sql_types():
    assert sql_type("pl_name") == "TEXT"
    assert sql_type("disc_year") == "INTEGER"
    assert sql_type("pl_rade") == "REAL"
    assert sql_type("pl_bmasse") == "REAL"
    assert sql_type("size_class") == "TEXT"
