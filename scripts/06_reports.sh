#!/usr/bin/env bash
# Step 6: build the 10 required reports in Python from the gold tables.
set -euo pipefail
cd "$(dirname "$0")"; source config.sh
python3 "$REPO_DIR/reports/walmart_reports.py"
cd "$REPO_DIR/reports/output"
zip -q -r ../walmart_reports.zip . && echo "== download reports/walmart_reports.zip (Actions > Download file):"
echo "   $REPO_DIR/reports/walmart_reports.zip"
