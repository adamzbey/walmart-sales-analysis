#!/usr/bin/env bash
# Step 4: dbt builds silver + gold in one command: staging views -> SCD1 dims ->
# SCD2 snapshot -> fact table, running all 17 tests along the way.
set -euo pipefail
cd "$(dirname "$0")"; source config.sh
cd "$REPO_DIR/dbt"
dbt debug --quiet && echo "== dbt can reach Snowflake"
dbt build
echo "== gold row counts"
cd "$REPO_DIR/scripts"
python3 sf.py file ../sql/02_gold_checks.sql
