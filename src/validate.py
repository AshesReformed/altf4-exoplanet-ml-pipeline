from collections import Counter
from dataclasses import dataclass

import pandas as pd
from pydantic import ValidationError

from src.config import Settings
from src.models import OPTIONAL_FIELDS, Planet, RejectedPlanet


@dataclass
class ValidationReport:
    valid_df: pd.DataFrame
    rejected_df: pd.DataFrame
    set_missing: dict[str, int]
    estimated_masses_removed: int


def describe_errors(error: ValidationError) -> str:
    return "; ".join(
        f"{'.'.join(str(part) for part in problem['loc'])}: {problem['msg']}"
        for problem in error.errors()
    )


def validate_records(dataframe: pd.DataFrame, settings: Settings) -> ValidationReport:
    keyword = settings.estimated_mass_keyword.lower()
    rows = dataframe.astype(object).where(dataframe.notna(), None).to_dict("records")

    accepted, rejected = [], []
    set_missing = Counter()
    estimated_removed = 0

    for row in rows:
        try:
            planet = Planet.model_validate(row)
        except ValidationError as error:
            rejected.append(RejectedPlanet(pl_name=row.get("pl_name"), validation_errors=describe_errors(error)).model_dump())
            continue

        for field in OPTIONAL_FIELDS:
            if row.get(field) is not None and getattr(planet, field) is None:
                set_missing[field] += 1

        # NASA fills many missing masses from the radius, which would leak the target.
        if planet.pl_bmasse is not None and keyword in (planet.pl_bmassprov or "").lower():
            planet.pl_bmasse = None
            estimated_removed += 1

        accepted.append(planet.model_dump())

    valid_df = pd.DataFrame(accepted, columns=list(Planet.model_fields))
    valid_df["disc_year"] = valid_df["disc_year"].astype("Int64")
    rejected_df = pd.DataFrame(rejected, columns=list(RejectedPlanet.model_fields))
    return ValidationReport(valid_df, rejected_df, dict(set_missing), estimated_removed)
