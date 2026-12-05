from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

OPTIONAL_FIELDS = [
    "hostname",
    "discoverymethod",
    "disc_year",
    "pl_bmassprov",
    "pl_bmasse",
    "pl_orbper",
    "pl_orbsmax",
    "pl_insol",
    "pl_eqt",
    "st_teff",
    "st_rad",
    "st_mass",
    "st_met",
]


class Planet(BaseModel):
    """One confirmed planet from NASA. The field order is the column order everywhere."""

    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

    pl_name: str = Field(min_length=1)
    hostname: str | None = None
    discoverymethod: str | None = None
    disc_year: int | None = Field(default=None, ge=1989)
    pl_rade: float = Field(gt=0, allow_inf_nan=False)
    pl_bmassprov: str | None = None
    pl_bmasse: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    pl_orbper: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    pl_orbsmax: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    pl_insol: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    pl_eqt: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    st_teff: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    st_rad: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    st_mass: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    st_met: float | None = Field(default=None, allow_inf_nan=False)

    @field_validator(*OPTIONAL_FIELDS, mode="wrap")
    @classmethod
    def invalid_becomes_missing(cls, value, handler):
        # A bad optional value should not cost us the whole planet.
        try:
            return handler(value)
        except ValidationError:
            return None


class RejectedPlanet(BaseModel):
    pl_name: str | None = None
    validation_errors: str


class PipelineSummary(BaseModel):
    run_utc: str
    raw_records_received: int
    duplicates_removed: int
    records_rejected: int
    optional_values_set_missing: dict[str, int]
    estimated_masses_removed: int
    records_loaded: int
    small_size_records: int
    larger_size_records: int
    radius_threshold_earth_radii: float
    database_path: str
    csv_path: str


FEATURE_COLUMNS = [
    "pl_bmasse",
    "pl_orbper",
    "pl_orbsmax",
    "pl_insol",
    "pl_eqt",
    "st_teff",
    "st_rad",
    "st_mass",
    "st_met",
]
DERIVED_COLUMNS = {"size_class": "TEXT", "is_small_size": "INTEGER"}

SOURCE_COLUMNS = list(Planet.model_fields)
STORED_COLUMNS = [c for c in SOURCE_COLUMNS if c != "pl_bmassprov"] + list(DERIVED_COLUMNS)


def sql_type(column: str) -> str:
    if column in DERIVED_COLUMNS:
        return DERIVED_COLUMNS[column]
    annotation = Planet.model_fields[column].annotation
    base = next((arg for arg in getattr(annotation, "__args__", ()) if arg is not type(None)), annotation)
    return {str: "TEXT", int: "INTEGER", float: "REAL"}[base]


NUMERIC_COLUMNS = [c for c in SOURCE_COLUMNS if sql_type(c) != "TEXT"]
