# ALT-F4 | Exoplanet Structural Classification Pipeline

Project 1 of the ALT-F4 exoplanet pipeline. This project extracts confirmed exoplanet data from the [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/), validates and cleans the records, stores them in SQLite and CSV, and performs exploratory data analysis (EDA).

**Live dashboard:** https://altf4-exoplanet-ml-pipeline.vercel.app/  
**Repository:** https://github.com/AshesReformed/altf4-exoplanet-ml-pipeline

This project prepares the dataset for the later classification projects. It does not train a machine-learning model.

## Classification rule

Planets are grouped using planetary radius only:

- `small_size`: radius below 2.0 Earth radii.
- `larger_size`: radius of 2.0 Earth radii or above.

These are size categories; they do not confirm a planet's composition. Records with a questioned confirmation status (`pl_controv_flag != 0`) are excluded during extraction.

## Pipeline

1. **Extract** — query the NASA Exoplanet Archive `pscomppars` table through its TAP API.
2. **Transform** — clean missing values, convert numeric fields and remove duplicate planet names.
3. **Validate** — validate records with Pydantic and save rejected records with their validation errors.
4. **Categorise** — assign the two radius-based size categories.
5. **Load** — save the validated data to CSV and SQLite.
6. **Analyse** — generate summary statistics, six EDA plots and a findings report.

Mass estimates derived from planetary radius are removed to avoid using values that could reveal the size-based target.

## Project structure

```text
api/
  index.py                  Flask dashboard and API
src/
  config.py                 Project settings
  extract.py                NASA data extraction
  transform.py              Data cleaning and size categories
  validate.py               Pydantic record validation
  models.py                 Data models and column definitions
  load.py                   CSV and SQLite output
  eda.py                    Exploratory analysis and plots
  pipeline.py               Pipeline orchestration
tests/                      Automated tests
outputs/
  exoplanets.db             SQLite database used by the dashboard
  exoplanets.csv            Validated records
  rejected_records.csv      Rejected records and reasons
  pipeline_summary.json     Latest pipeline summary
  eda_findings.txt           EDA findings
  plots/                    Generated EDA plots
run_pipeline.py             Pipeline entry point
requirements.txt            Dashboard dependencies
requirements-pipeline.txt   Local pipeline and test dependencies
vercel.json                 Vercel configuration
pytest.ini                  Pytest configuration
README.md
```

## Run locally

Create and activate a virtual environment:

```bash
python -m venv .venv
```

**Windows**
```bash
.venv\Scripts\activate
```

**macOS / Linux**
```bash
source .venv/bin/activate
```

Install the pipeline dependencies and run the ETL and EDA:

```bash
pip install -r requirements-pipeline.txt
python run_pipeline.py
```

Run the automated tests:

```bash
python -m pytest -v
```

Run the dashboard locally:

```bash
python api/index.py
```

## Outputs and deployment

The pipeline writes its database, CSV files, summary, findings and plots to `outputs/`. The Vercel dashboard reads the committed SQLite database; it does not fetch fresh NASA data during a web request.

To refresh the deployed dataset, run `python run_pipeline.py` locally, review the generated outputs, commit the updated `outputs/` files and push to the repository. Vercel can then deploy the updated dashboard and database.

The database currently included in the project is a saved snapshot from before the explicit `pl_controv_flag = 0` filter was added. Run the pipeline with NASA Archive access to generate an updated snapshot before treating it as the final dataset.

## Data source

[NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/) — `pscomppars` table.

This research has made use of the NASA Exoplanet Archive, operated by the California Institute of Technology under contract with NASA's Exoplanet Exploration Program.

---

## Project Contributors

**Team ALT-F4 | Programming for Artificial Intelligence (P4AI)**

| Contributor | GitHub Profile |
|---|---|
| **AshesReformed** | [@AshesReformed](https://github.com/AshesReformed) |
| **velnox-m** | [@velnox-m](https://github.com/velnox-m) |
| **kamranbashir56** | [@kamranbashir56](https://github.com/kamranbashir56) |
| **hanzla269** | [@hanzla269](https://github.com/hanzla269) |
