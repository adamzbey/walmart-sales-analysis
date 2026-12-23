# Walmart Sales Analysis — S3 → Snowflake → dbt → Python

End-to-end BI project from Data Engineer Academy. Three CSV files land in **AWS S3**, load into
**Snowflake** with `COPY INTO`, get modelled by **dbt** into two SCD1 dimensions and an SCD2
fact table, and feed **10 Python reports**.

```
Google Drive ──► S3 raw/<table>/load_date=YYYYMMDD/ ──COPY INTO──► BRONZE (exact copies)
                                                                       │ dbt
                                     SILVER: stg_* views, int_walmart_fact, walmart_fact_snapshot (SCD2)
                                                                       │ dbt
              GOLD: walmart_date_dim (SCD1) · walmart_store_dim (SCD1) · walmart_fact_table (SCD2)
                                                                       │
                                               reports/walmart_reports.py ──► 10 PNGs + HTML
```

## Results

Three of the 10 reports, covering 421,570 store-department-weeks from February 2010 to October 2012:

![Average weekly sales by store, holiday and regular weeks](docs/images/01_sales_by_store_and_holiday.png)
![Total sales by store type](docs/images/06_sales_by_store_type.png)
![Top 10 departments by sales](docs/images/10_department_sales.png)

**SCD2 in action.** Script 05 loads a corrected set of files. The old sales figure is closed, not overwritten
(store 1, department 1, week ending 2012-10-26):

| store_weekly_sales | vrsn_start_date | vrsn_end_date | is_current |
|---|---|---|---|
| 27,390.81 | first load | second load | false |
| 28,500.00 | second load | 9999-12-31 | true |

The charts were built after that corrected load, with `scripts/local_test.sh`.

## Source data

Script 01 downloads these from the course's shared Google Drive folder. Each covers 45 stores.

| File | Rows | What it holds |
|---|---|---|
| [department.csv](https://drive.google.com/file/d/13_RBtW9XOv2UeECxNpywmRkohO7lJio-/view) | 421,570 | weekly sales per store and department, with a holiday flag |
| [stores.csv](https://drive.google.com/file/d/1CNZs_Dqtyk36br7fXLx4xjLhqTC0f079/view) | 45 | store type (A/B/C) and size in square feet |
| [fact.csv](https://drive.google.com/file/d/1cwwWDQbywjJFr7K3jF29w9Cy1H2NV3qa/view) | 8,190 | weekly temperature, fuel price, CPI, unemployment and markdowns per store |

## Run it (AWS CloudShell, ~30 minutes)

You need an AWS account and a Snowflake account (a free trial on AWS us-east-1 works).

```bash
git clone https://github.com/adamzbey/walmart-sales-analysis && cd walmart-sales-analysis/scripts
bash 01_setup_s3.sh          # bucket + the 3 CSVs from Drive into s3://…/raw/
bash 02_setup_access.sh      # IAM role + RSA key pair; prints SQL to paste into Snowsight
#   → paste the printed SQL into a Snowsight worksheet as ACCOUNTADMIN, Run All,
#     and copy the SF_ACCOUNT value from the last result
export SF_ACCOUNT=<orgname-accountname>
bash 03_load_bronze.sh       # trust handshake + COPY INTO bronze (421,570 / 45 / 8,190 rows)
bash 04_dbt_build.sh         # dbt build: 4 views, 2 SCD1 dims, SCD2 snapshot, fact, 17 tests
bash 05_scd_demo.sh          # second, corrected drop → proves SCD1 overwrite + SCD2 versions
bash 06_reports.sh           # 10 reports → reports/walmart_reports.zip
bash cleanup.sh              # delete AWS resources; prints SQL to drop the Snowflake side
```

No cloud? `bash scripts/local_test.sh` runs the same dbt models on DuckDB (download the 3 CSVs above into `data/` first).

## The model

| Table | Grain | Type | Key |
|---|---|---|---|
| `GOLD.WALMART_DATE_DIM` | week-ending date (182) | SCD1 upsert | `date_id` = YYYYMMDD |
| `GOLD.WALMART_STORE_DIM` | store × department (3,331) | SCD1 upsert | `store_id`, `dept_id` |
| `GOLD.WALMART_FACT_TABLE` | store × department × week (421,570 current) | SCD2 | `store_id`, `dept_id`, `date_id` + `vrsn_start_date` |

* **SCD1**: incremental models that send only new or changed rows; Snowflake `MERGE` overwrites in place.
  `insert_date` keeps the first-load time, `update_date` moves.
* **SCD2**: `dbt snapshot` (check strategy on every measure) keeps each version; the fact table exposes
  `vrsn_start_date`, `vrsn_end_date` (9999-12-31 = current) and `is_current`.
* **Tests**: keys unique/not null, accepted values, date FK, one current version per key, versions don't
  overlap, current sales reconcile to bronze to the cent.

## Repo map

```
scripts/   numbered setup scripts, sf.py (Snowflake runner), make_changes.py (SCD demo drop)
sql/       00 admin setup (Snowsight), 01 bronze load, 02–03 checks, 99 cleanup
dbt/       dbt project (profiles.yml has snowflake + local duckdb targets)
reports/   walmart_reports.py — the 10 required reports
docs/      chart images used in this README
```
