#!/usr/bin/env bash
# Step 5: prove SCD1 and SCD2. Drop a corrected set of files in S3 (new load_date),
# reload bronze, rebuild with dbt, and show what changed in gold.
set -euo pipefail
cd "$(dirname "$0")"; source config.sh
export LOAD_DATE="${LOAD_DATE}_v2"

echo "== making the corrected files"
python3 make_changes.py "$REPO_DIR/data" "$REPO_DIR/data/changes"
for t in department stores fact; do
  aws s3 cp "$REPO_DIR/data/changes/$t.csv" "s3://$BUCKET/raw/$t/load_date=$LOAD_DATE/$t.csv" --only-show-errors
done
aws s3 ls "s3://$BUCKET/raw/" --recursive | awk '{print "   " $4}'

echo "== reload bronze from load_date=$LOAD_DATE"
python3 sf.py file ../sql/01_bronze_load.sql | tail -6

echo "== dbt build (second run: incremental merge + snapshot)"
(cd "$REPO_DIR/dbt" && dbt build --quiet) && echo "   build OK, all tests passed"

echo "== what changed"
python3 sf.py file ../sql/03_scd_checks.sql
