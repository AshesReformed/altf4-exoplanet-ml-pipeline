import pytest
from pydantic import ValidationError

from src.config import PROJECT_ROOT, Settings, get_settings


def test_defaults(monkeypatch):
    for name in ("EXO_RADIUS_THRESHOLD", "EXO_OUTPUT_DIR", "EXO_TRAINING_METHOD"):
        monkeypatch.delenv(name, raising=False)
    settings = Settings(_env_file=None)
    assert settings.radius_threshold == 2.0
    assert settings.training_method == "Transit"
    assert settings.database_path == PROJECT_ROOT / "outputs" / "exoplanets.db"


def test_environment_variables_override_defaults(monkeypatch):
    monkeypatch.setenv("EXO_RADIUS_THRESHOLD", "1.75")
    monkeypatch.setenv("EXO_REQUEST_TIMEOUT", "15")
    settings = Settings(_env_file=None)
    assert settings.radius_threshold == 1.75
    assert settings.request_timeout == 15


def test_relative_output_dir_is_resolved_to_the_project_root(monkeypatch):
    monkeypatch.setenv("EXO_OUTPUT_DIR", "results")
    assert Settings(_env_file=None).csv_path == PROJECT_ROOT / "results" / "exoplanets.csv"


@pytest.mark.parametrize("name,value", [
    ("EXO_RADIUS_THRESHOLD", "0"),
    ("EXO_RADIUS_THRESHOLD", "-2"),
    ("EXO_REQUEST_TIMEOUT", "0"),
    ("EXO_NASA_TAP_URL", "not-a-url"),
    ("EXO_TABLE_NAME", "bad name; DROP TABLE x"),
])
def test_invalid_settings_are_rejected(monkeypatch, name, value):
    monkeypatch.setenv(name, value)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_settings_are_frozen():
    settings = Settings(_env_file=None)
    with pytest.raises(ValidationError):
        settings.radius_threshold = 5.0


def test_get_settings_is_cached():
    assert get_settings() is get_settings()
