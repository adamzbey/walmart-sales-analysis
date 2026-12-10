#!/usr/bin/env bash
# Remove every AWS resource this project made, then print the Snowflake cleanup SQL.
set -uo pipefail
cd "$(dirname "$0")"; source config.sh
echo "== S3 bucket $BUCKET"
aws s3 rb "s3://$BUCKET" --force >/dev/null 2>&1 && echo "   bucket gone" || echo "   (no bucket)"
echo "== IAM role $ROLE_NAME"
aws iam delete-role-policy --role-name "$ROLE_NAME" --policy-name s3-read 2>/dev/null
aws iam delete-role --role-name "$ROLE_NAME" 2>/dev/null && echo "   role gone" || echo "   (no role)"
echo "== local files"
rm -f "$SF_KEY_PATH" "$REPO_DIR/sql/00_admin_setup.generated.sql"
rm -rf "$REPO_DIR/data" "$REPO_DIR/dbt/target" "$REPO_DIR/dbt/logs"
echo "   key, data and dbt output removed"
echo "== last step: run this in a Snowsight worksheet to drop the Snowflake side"
cat "$REPO_DIR/sql/99_cleanup.sql"
