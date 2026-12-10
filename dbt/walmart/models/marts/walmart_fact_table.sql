-- SCD2 fact: every version of every store/dept/week row, read from the snapshot.
-- vrsn_end_date = 9999-12-31 marks the current version. Query current figures with
-- `where is_current` (the Python reports do).
{{ config(materialized='table') }}

select
    store_id,
    dept_id,
    date_id,
    store_size,
    store_weekly_sales,
    fuel_price,
    store_temperature,
    unemployment,
    cpi,
    markdown1, markdown2, markdown3, markdown4, markdown5,
    min(dbt_valid_from) over (partition by fact_key)        as insert_date,
    dbt_updated_at                                          as update_date,
    dbt_valid_from                                          as vrsn_start_date,
    coalesce(dbt_valid_to, cast('9999-12-31' as timestamp)) as vrsn_end_date,
    dbt_valid_to is null                                    as is_current
from {{ ref('walmart_fact_snapshot') }}
