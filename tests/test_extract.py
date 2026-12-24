
from unittest.mock import Mock

import pytest

from src.extract import build_query, request_records
from tests.conftest import make_row


def test_query_excludes_planets_with_questioned_confirmation(settings):
    query = build_query(settings)
    assert "pl_controv_flag" in query
    assert "pl_controv_flag = 0" in query
    assert "pl_rade IS NOT NULL" in query


def test_request_records_parses_archive_json(monkeypatch, settings):
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = [make_row()]
    monkeypatch.setattr("src.extract.requests.get", lambda *args, **kwargs: response)

    records = request_records(settings)

    assert len(records) == 1
    assert records[0]["pl_name"] == "Planet A b"


def test_request_records_reports_http_errors(monkeypatch, settings):
    import requests

    response = Mock()
    response.raise_for_status.side_effect = requests.HTTPError("bad request")
    monkeypatch.setattr("src.extract.requests.get", lambda *args, **kwargs: response)

    with pytest.raises(RuntimeError, match="NASA API returned HTTP"):
        request_records(settings)


def test_request_records_reports_timeout(monkeypatch, settings):
    import requests

    def mock_get(*args, **kwargs):
        raise requests.exceptions.Timeout("Request timed out")

    monkeypatch.setattr("src.extract.requests.get", mock_get)

    with pytest.raises(RuntimeError, match="NASA API request timed out"):
        request_records(settings)


def test_request_records_reports_connection_error(monkeypatch, settings):
    import requests

    def mock_get(*args, **kwargs):
        raise requests.exceptions.ConnectionError("Connection refused")

    monkeypatch.setattr("src.extract.requests.get", mock_get)

    with pytest.raises(RuntimeError, match="Could not connect to NASA API"):
        request_records(settings)
