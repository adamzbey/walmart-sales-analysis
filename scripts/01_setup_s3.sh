#!/usr/bin/env bash
# Step 1: create the S3 landing bucket and drop the three source CSVs into it.
# Plays the "other team drops files into S3" role from the project brief.
set -euo pipefail
export LOAD_DATE="${LOAD_DATE:-$(date +%Y%m%d)}"   # a new drop is dated today
cd "$(dirname "$0")"; source config.sh

echo "== bucket: s3://$BUCKET"
if ! aws s3api head-bucket --bucket "$BUCKET" 2>/dev/null; then
  if [ "$AWS_REGION" = "us-east-1" ]; then
    aws s3api create-bucket --bucket "$BUCKET" >/dev/null
  else
    aws s3api create-bucket --bucket "$BUCKET" \
      --create-bucket-configuration LocationConstraint="$AWS_REGION" >/dev/null
  fi
fi
aws s3api put-public-access-block --bucket "$BUCKET" --public-access-block-configuration \
  BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true

echo "== downloading source files from Google Drive"
mkdir -p "$REPO_DIR/data"
while read -r id name; do
  [ -z "$id" ] && continue
  curl -sSL -o "$REPO_DIR/data/$name" \
    "https://drive.usercontent.google.com/download?id=${id}&export=download&confirm=t"
  printf "   %-16s %8s lines\n" "$name" "$(wc -l < "$REPO_DIR/data/$name")"
done <<< "$DRIVE_FILES"

echo "== uploading to s3://$BUCKET/raw/<table>/load_date=$LOAD_DATE/"
for t in department stores fact; do
  aws s3 cp "$REPO_DIR/data/$t.csv" "s3://$BUCKET/raw/$t/load_date=$LOAD_DATE/$t.csv" --only-show-errors
done
echo "$LOAD_DATE" > "$LOAD_DATE_FILE"   # scripts 03 and 05 read this
aws s3 ls "s3://$BUCKET/raw/" --recursive --human-readable
echo "== done"
