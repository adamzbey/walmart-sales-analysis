#!/usr/bin/env bash
# Run the whole pipeline on your laptop with DuckDB in place of Snowflake (no cloud needed).
# Loads the CSVs, builds dbt, applies the change drop, rebuilds, and renders the reports.
set -euo pipefail
cd "$(dirname "$0")"
REPO_DIR="$(cd .. && pwd)"
python3 -m pip install --quiet dbt-duckdb duckdb pandas matplotlib
export DBT_TARGET=local DBT_PROFILES_DIR="$REPO_DIR/dbt" LOCAL_DB="$REPO_DIR/data/local.duckdb"
[ -f "$REPO_DIR/data/department.csv" ] || { echo "Put department.csv, stores.csv, fact.csv in data/ first"; exit 1; }
rm -f "$LOCAL_DB"
echo "== load 1"; python3 local_bronze.py "$REPO_DIR/data" "$LOCAL_DB"
(cd "$REPO_DIR/dbt" && dbt build --quiet) && echo "   dbt build OK"
echo "== load 2 (corrections)"; python3 make_changes.py "$REPO_DIR/data" "$REPO_DIR/data/changes"
python3 local_bronze.py "$REPO_DIR/data/changes" "$LOCAL_DB"
(cd "$REPO_DIR/dbt" && dbt build --quiet) && echo "   dbt build OK"
python3 "$REPO_DIR/reports/walmart_reports.py" --local
