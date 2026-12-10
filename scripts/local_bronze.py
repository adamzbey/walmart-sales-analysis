"""Load data/*.csv into DuckDB bronze tables (the local stand-in for Snowflake COPY INTO).
Usage: python local_bronze.py <data dir> <duckdb file>"""
import sys
import duckdb

data, db = sys.argv[1], sys.argv[2]
con = duckdb.connect(db)
con.execute("create schema if not exists bronze")
opts = "header=true, nullstr='NA'"
con.execute(f"""create or replace table bronze.raw_department as
  select *, '{data}/department.csv' as _source_file, now() as _loaded_at
  from read_csv('{data}/department.csv', {opts},
    columns={{'Store':'INTEGER','Dept':'INTEGER','Date':'DATE','Weekly_Sales':'DECIMAL(12,2)','IsHoliday':'BOOLEAN'}})""")
con.execute(f"""create or replace table bronze.raw_stores as
  select *, '{data}/stores.csv' as _source_file, now() as _loaded_at
  from read_csv('{data}/stores.csv', {opts},
    columns={{'Store':'INTEGER','Type':'VARCHAR','Size':'INTEGER'}})""")
con.execute(f"""create or replace table bronze.raw_fact as
  select *, '{data}/fact.csv' as _source_file, now() as _loaded_at
  from read_csv('{data}/fact.csv', {opts},
    columns={{'Store':'INTEGER','Date':'DATE','Temperature':'DECIMAL(6,2)','Fuel_Price':'DECIMAL(6,3)',
      'MarkDown1':'DECIMAL(12,2)','MarkDown2':'DECIMAL(12,2)','MarkDown3':'DECIMAL(12,2)',
      'MarkDown4':'DECIMAL(12,2)','MarkDown5':'DECIMAL(12,2)','CPI':'DECIMAL(12,7)',
      'Unemployment':'DECIMAL(6,3)','IsHoliday':'BOOLEAN'}})""")
for t in ["raw_department", "raw_stores", "raw_fact"]:
    print(f"   bronze.{t:<15} {con.execute(f'select count(*) from bronze.{t}').fetchone()[0]:>8} rows")
con.close()
