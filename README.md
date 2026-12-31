# Data Engineering Lab

I use two sources here. One is a CSV of Titanic passengers. The other is a weather report that changes throughout the day. Both jobs save the data in SQLite. You can read the reports here on GitHub.

- [Check the weather job](https://github.com/Bmowville/data-engineering-lab/actions/workflows/weather.yml). Open a run to see the readings for Chicago, Dallas, New York and Seattle. The [dashboard](https://dataops-observability-api.vercel.app/dashboard) shows which checks passed.
- [Read the Titanic report](reports/data_quality_report.md) to see which passenger details are missing.

## Pipelines

| Pipeline | Source | Storage | Output | CI |
| --- | --- | --- | --- | --- |
| Titanic CSV | Public CSV download | `data/titanic.db` | `reports/titanic_summary.csv` | Yes |
| Weather API | Open-Meteo current weather API | `data/weather.db` | `reports/weather_summary.csv` | Every six hours |

## Run the Titanic job
Windows PowerShell:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python pipelines/01_ingest_to_sqlite.py
python scripts/generate_data_quality_report.py
python scripts/validate_outputs.py
```

macOS/Linux:
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python pipelines/01_ingest_to_sqlite.py
python scripts/generate_data_quality_report.py
python scripts/validate_outputs.py
```

The first run creates these files.
- `data/titanic.db`
- `reports/titanic_summary.csv`
- `reports/data_quality_report.md`

## What gets checked

The Titanic check opens the database, runs the SQL files and makes sure the passenger totals in the report agree with the original records. It also checks the columns and the report on missing values. The [file guide](docs/pipeline-contracts.md) lists the inputs and outputs.

## Weather readings

[See the latest runs](https://github.com/Bmowville/data-engineering-lab/actions/workflows/weather.yml) | [DataOps dashboard](https://dataops-observability-api.vercel.app/dashboard)

Every six hours GitHub Actions requests data from [Open-Meteo](https://open-meteo.com/) for Chicago, Dallas, New York and Seattle. The job checks that each city appears once and that the measurements are complete before saving them. Each run has its own SQLite database, CSV and summary. The files are retained for 30 days. Local runs append to the local database.

The checked-in CSV is a historical snapshot from January 1, 2026. Open a scheduled run to see current readings. DataOps records the status, processed count and checks for each reported attempt.

After you install the packages above, run the weather job from the project folder.

```bash
python pipelines/02_weather_api_to_sqlite.py
```

This adds readings to `data/weather.db` and updates `reports/weather_summary.csv`.

## Saved reports

[Passenger totals](reports/titanic_summary.csv) | [January 1 weather readings](reports/weather_summary.csv)
