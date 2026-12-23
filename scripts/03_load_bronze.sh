#!/usr/bin/env bash
# Step 3: finish the AWS <-> Snowflake handshake, then COPY the S3 files into bronze tables.
set -euo pipefail
cd "$(dirname "$0")"; source config.sh
[ "$SF_ACCOUNT" = "CHANGE_ME" ] && { echo "Set SF_ACCOUNT first: export SF_ACCOUNT=<orgname-accountname>"; exit 1; }

# The load empties each bronze table first, so make sure the new files are really there.
for t in department stores fact; do
  aws s3api head-object --bucket "$BUCKET" --key "raw/$t/load_date=$LOAD_DATE/$t.csv" >/dev/null 2>&1 || {
    echo "No $t.csv in S3 for load_date=$LOAD_DATE. Run 01_setup_s3.sh, or export LOAD_DATE=<YYYYMMDD> of an earlier drop."; exit 1; }
done

echo "== reading the storage integration from Snowflake"
mapfile -t INT < <(python3 sf.py integration)
SF_IAM_USER="${INT[0]}"; SF_EXT_ID="${INT[1]}"
echo "   Snowflake IAM user: $SF_IAM_USER"
echo "   external id:        $SF_EXT_ID"

echo "== trusting only that user + external id on $ROLE_NAME"
cat > /tmp/trust.json <<EOF
{"Version":"2012-10-17","Statement":[{"Effect":"Allow",
 "Principal":{"AWS":"${SF_IAM_USER}"},"Action":"sts:AssumeRole",
 "Condition":{"StringEquals":{"sts:ExternalId":"${SF_EXT_ID}"}}}]}
EOF
aws iam update-assume-role-policy --role-name "$ROLE_NAME" --policy-document file:///tmp/trust.json
sleep 10   # IAM changes take a few seconds to reach Snowflake

echo "== bronze load (load_date=$LOAD_DATE)"
python3 sf.py file ../sql/01_bronze_load.sql
echo "== done"
