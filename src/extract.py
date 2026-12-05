import json

import pandas as pd
import requests

from src.config import Settings
from src.models import SOURCE_COLUMNS


def build_query(settings: Settings) -> str:
    columns = ", ".join(SOURCE_COLUMNS)
    return (
        f"SELECT {columns} FROM {settings.nasa_table} "
        "WHERE pl_rade IS NOT NULL AND pl_controv_flag = 0 "
        "ORDER BY pl_name"
    )


def request_records(settings: Settings) -> list[dict]:
    try:
        response = requests.get(
            str(settings.nasa_tap_url),
            params={"query": build_query(settings), "format": "json"},
            timeout=settings.request_timeout,
            headers={"User-Agent": "P4AI-Exoplanet-ETL/2.0"},
        )
        response.raise_for_status()
    except requests.exceptions.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else "unknown"
        details = exc.response.text[:1000] if exc.response is not None else "No response body."
        raise RuntimeError(f"NASA API returned HTTP {status}. Details: {details}") from exc
    except requests.exceptions.Timeout as exc:
        raise RuntimeError("NASA API request timed out. Try again later.") from exc
    except requests.exceptions.RequestException as exc:
        raise RuntimeError(f"Could not connect to NASA API: {exc}") from exc

    try:
        records = response.json()
    except ValueError as exc:
        raise RuntimeError(f"NASA returned invalid JSON. Response: {response.text[:500]}") from exc

    if not isinstance(records, list) or not records:
        raise RuntimeError("NASA returned no records or an unexpected response format.")
    return records


def fetch_exoplanets(settings: Settings) -> pd.DataFrame:
    print("Connecting to NASA Exoplanet Archive...")
    snapshot = settings.raw_snapshot_path

    try:
        records = request_records(settings)
    except RuntimeError as error:
        if not snapshot.exists():
            raise
        print(f"{error}\nUsing the saved snapshot instead.")
        records = json.loads(snapshot.read_text(encoding="utf-8"))
        if any("pl_controv_flag" not in record for record in records):
            raise RuntimeError(
                "The saved NASA snapshot predates confirmation-status filtering. "
                "Reconnect to NASA and rerun the pipeline to refresh it."
            ) from error
        if any("pl_controv_flag" not in record for record in records):
            raise RuntimeError(
                "The saved NASA snapshot predates confirmation-status filtering. "
                "Reconnect to NASA and rerun the pipeline to refresh it."
            ) from error
    else:
        snapshot.parent.mkdir(parents=True, exist_ok=True)
        snapshot.write_text(json.dumps(records), encoding="utf-8")

    dataframe = pd.DataFrame(records).drop(columns=["pl_controv_flag"], errors="ignore")
    print(f"Extracted {len(dataframe):,} raw records.")
    return dataframe
