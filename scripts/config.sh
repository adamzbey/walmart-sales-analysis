# Shared settings for every script. Source it: `source config.sh`
# Change SF_ACCOUNT to your Snowflake account identifier (orgname-accountname).

export PREFIX="wm"                                   # short name used on every AWS resource
export AWS_REGION="${AWS_REGION:-us-east-1}"
export ACCOUNT_ID="$(aws sts get-caller-identity --query Account --output text 2>/dev/null)"
export BUCKET="walmart-sales-${ACCOUNT_ID}-${AWS_REGION}"
export ROLE_NAME="${PREFIX}-snowflake-s3-role"
export ROLE_ARN="arn:aws:iam::${ACCOUNT_ID}:role/${ROLE_NAME}"

# Snowflake
export SF_ACCOUNT="${SF_ACCOUNT:-CHANGE_ME}"          # e.g. ABCDEFG-XY12345
export SF_USER="WALMART_SVC"
export SF_ROLE="WALMART_ROLE"
export SF_WAREHOUSE="WALMART_WH"
export SF_DATABASE="WALMART_DB"
export SF_KEY_PATH="$HOME/.ssh/walmart_svc_rsa_key.p8"

# The three source files live in the DEA Drive folder (shared by link).
# id                                   name
export DRIVE_FILES="13_RBtW9XOv2UeECxNpywmRkohO7lJio- department.csv
1CNZs_Dqtyk36br7fXLx4xjLhqTC0f079 stores.csv
1cwwWDQbywjJFr7K3jF29w9Cy1H2NV3qa fact.csv"

export PYTHONWARNINGS="ignore::FutureWarning"   # quiet a Snowflake connector notice
export REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Script 01 saves the date of its S3 drop, so later scripts find it even on another day.
export LOAD_DATE_FILE="$REPO_DIR/data/load_date.txt"
export LOAD_DATE="${LOAD_DATE:-$(cat "$LOAD_DATE_FILE" 2>/dev/null || date +%Y%m%d)}"
export DBT_PROFILES_DIR="$REPO_DIR/dbt"
