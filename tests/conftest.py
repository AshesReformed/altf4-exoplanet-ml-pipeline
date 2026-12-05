import pandas as pd
import pytest

from src.config import Settings


@pytest.fixture
def settings(tmp_path):
    return Settings(output_dir=tmp_path / "outputs")


def make_row(name="Planet A b", **overrides):
    row = {
        "pl_name": name,
        "hostname": "Star A",
        "discoverymethod": "Transit",
        "disc_year": 2015,
        "pl_rade": 1.2,
        "pl_bmassprov": "Mass",
        "pl_bmasse": 2.0,
        "pl_orbper": 5.0,
        "pl_orbsmax": 0.05,
        "pl_insol": 100.0,
        "pl_eqt": 500.0,
        "st_teff": 5500.0,
        "st_rad": 1.0,
        "st_mass": 1.0,
        "st_met": -0.1,
    }
    row.update(overrides)
    return row


def sample_planets():
    rows = []
    for index in range(30):
        small = index % 3 == 0
        rows.append(make_row(
            f"Planet {index} b",
            hostname=f"Star {index // 2}",
            pl_rade=1.0 + 0.01 * index if small else 3.0 + 0.1 * index,
            pl_bmasse=1.0 + index,
            pl_orbper=2.0 + index,
            pl_orbsmax=0.02 + 0.01 * index,
            pl_insol=50.0 + index,
        ))
    rows.append(make_row("RV Giant b", discoverymethod="Radial Velocity", pl_rade=11.0, pl_bmasse=300.0))
    return pd.DataFrame(rows)


@pytest.fixture
def raw_df():
    return sample_planets()
