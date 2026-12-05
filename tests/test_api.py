import csv
import io
import sqlite3

import pytest

import api.index as dashboard_api
from src import pipeline
from src.models import STORED_COLUMNS


@pytest.fixture(scope="module")
def built_settings(tmp_path_factory):
    from src.config import Settings
    from tests.conftest import sample_planets

    settings = Settings(output_dir=tmp_path_factory.mktemp("site") / "outputs")
    pipeline.process(sample_planets(), settings)
    return settings


@pytest.fixture
def client(built_settings, monkeypatch):
    monkeypatch.setattr(dashboard_api, "DATABASE_PATH", built_settings.database_path)
    return dashboard_api.app.test_client()


def test_homepage_renders_dashboard(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"structural classification" in response.data
    assert b"Export CSV" in response.data


def test_homepage_has_no_live_nasa_refresh(client):
    assert b"Refresh from NASA" not in client.get("/").data
    assert client.get("/api/refresh").status_code == 404


def test_api_returns_records_and_filters(client):
    payload = client.get("/api?limit=5").get_json()
    assert payload["count"] == 31 and len(payload["data"]) == 5

    only_rv = client.get("/api?method=Radial%20Velocity").get_json()
    assert only_rv["count"] == 1 and only_rv["data"][0]["pl_name"] == "RV Giant b"


@pytest.mark.parametrize("query", ["limit=900", "limit=0", "limit=abc"])
def test_api_rejects_invalid_limit(client, query):
    assert client.get(f"/api?{query}").status_code == 400


def read_csv(response):
    return list(csv.DictReader(io.StringIO(response.data.decode())))


def test_csv_export_contains_every_stored_column(client):
    response = client.get("/api/export.csv")
    assert response.status_code == 200
    assert response.headers["Content-Type"].startswith("text/csv")
    assert 'filename="exoplanets_all.csv"' in response.headers["Content-Disposition"]

    rows = read_csv(response)
    assert len(rows) == 31
    assert list(rows[0]) == STORED_COLUMNS


def test_csv_export_respects_filters(client):
    response = client.get("/api/export.csv?method=Radial Velocity")
    assert 'filename="exoplanets_radial_velocity.csv"' in response.headers["Content-Disposition"]
    assert [row["pl_name"] for row in read_csv(response)] == ["RV Giant b"]

    searched = read_csv(client.get("/api/export.csv?search=Planet 1"))
    assert searched and all("Planet 1" in row["pl_name"] or "Planet 1" in row["hostname"] for row in searched)


def test_csv_export_is_safe_against_sql_in_filters(client):
    response = client.get("/api/export.csv?method=x'; DROP TABLE exoplanets; --")
    assert response.status_code == 200 and read_csv(response) == []
    assert len(read_csv(client.get("/api/export.csv"))) == 31


def test_missing_database_gives_a_clear_error(tmp_path, monkeypatch):
    monkeypatch.setattr(dashboard_api, "DATABASE_PATH", tmp_path / "missing.db")
    client = dashboard_api.app.test_client()
    assert client.get("/").status_code == 503
    assert client.get("/api/export.csv").status_code == 503
    assert client.get("/health").get_json()["database_available"] is False


def test_database_is_opened_read_only(client):
    with dashboard_api.connect_database() as connection:
        with pytest.raises(sqlite3.OperationalError):
            connection.execute("DELETE FROM exoplanets")
