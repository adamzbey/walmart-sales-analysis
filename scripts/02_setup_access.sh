#!/usr/bin/env bash
# Step 2: create the IAM role Snowflake will assume to read the bucket, make an RSA
# key pair for the Snowflake service user, and write the admin SQL to paste into Snowsight.
set -euo pipefail
cd "$(dirname "$0")"; source config.sh

echo "== python packages (Snowflake connector, dbt, charts)"
python3 -m pip install --quiet --disable-pip-version-check -r "$REPO_DIR/requirements.txt"
# dbt 1.13 betas pull in dbt-state, which asks for a browser login on every run. Not needed here.
python3 -m pip uninstall --quiet -y dbt-state 2>/dev/null || true
python3 -c 'import snowflake.connector, dbt.version; print("   dbt", dbt.version.__version__, "+ Snowflake connector ready")'

echo "== IAM role $ROLE_NAME"
# Temporary trust policy: our own account. Script 03 swaps in Snowflake's user + external id.
cat > /tmp/trust.json <<EOF
{"Version":"2012-10-17","Statement":[{"Effect":"Allow",
 "Principal":{"AWS":"arn:aws:iam::${ACCOUNT_ID}:root"},"Action":"sts:AssumeRole"}]}
EOF
aws iam get-role --role-name "$ROLE_NAME" >/dev/null 2>&1 || \
  aws iam create-role --role-name "$ROLE_NAME" --assume-role-policy-document file:///tmp/trust.json \
    --description "Snowflake storage integration for the Walmart project" >/dev/null

cat > /tmp/s3read.json <<EOF
{"Version":"2012-10-17","Statement":[
 {"Effect":"Allow","Action":["s3:GetObject","s3:GetObjectVersion"],"Resource":"arn:aws:s3:::${BUCKET}/*"},
 {"Effect":"Allow","Action":["s3:ListBucket","s3:GetBucketLocation"],"Resource":"arn:aws:s3:::${BUCKET}"}]}
EOF
aws iam put-role-policy --role-name "$ROLE_NAME" --policy-name s3-read --policy-document file:///tmp/s3read.json
echo "   $ROLE_ARN"

echo "== RSA key pair for $SF_USER"
mkdir -p "$(dirname "$SF_KEY_PATH")"
if [ ! -f "$SF_KEY_PATH" ]; then
  openssl genrsa 2048 2>/dev/null | openssl pkcs8 -topk8 -inform PEM -out "$SF_KEY_PATH" -nocrypt
  chmod 600 "$SF_KEY_PATH"
fi
PUB=$(openssl rsa -in "$SF_KEY_PATH" -pubout 2>/dev/null | grep -v "PUBLIC KEY" | tr -d '\n')
FP=$(openssl rsa -in "$SF_KEY_PATH" -pubout -outform DER 2>/dev/null | openssl dgst -sha256 -binary | openssl enc -base64)
echo "   private key: $SF_KEY_PATH (never leaves CloudShell)"
echo "   fingerprint: SHA256:$FP  (DESC USER WALMART_SVC should show the same RSA_PUBLIC_KEY_FP)"

OUT="$REPO_DIR/sql/00_admin_setup.generated.sql"
sed -e "s|__ROLE_ARN__|$ROLE_ARN|g" -e "s|__BUCKET__|$BUCKET|g" -e "s|__PUBLIC_KEY__|$PUB|g" \
  "$REPO_DIR/sql/00_admin_setup.sql" > "$OUT"
echo "== paste this into a Snowsight worksheet and click Run All:"
echo "------------------------------------------------------------------"
cat "$OUT"
echo "------------------------------------------------------------------"
