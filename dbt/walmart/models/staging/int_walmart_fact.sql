-- One row per store, department and week: the shape of the final fact table.
-- Joins all three sources: sales (department.csv) + store context (fact.csv) + size (stores.csv).
-- This view is what the SCD2 snapshot watches for changes.
select
    d.store_id,
    d.dept_id,
    cast({{ date_id('d.store_date') }} as integer)   as date_id,
    s.store_size,
    d.weekly_sales        as store_weekly_sales,
    f.fuel_price,
    f.temperature         as store_temperature,
    f.unemployment,
    f.cpi,
    f.markdown1, f.markdown2, f.markdown3, f.markdown4, f.markdown5,
    cast(d.store_id as varchar) || '-' || cast(d.dept_id as varchar) || '-'
        || cast(cast({{ date_id('d.store_date') }} as integer) as varchar) as fact_key
from {{ ref('stg_department') }} d
left join {{ ref('stg_fact') }}  f on f.store_id = d.store_id and f.store_date = d.store_date
left join {{ ref('stg_stores') }} s on s.store_id = d.store_id
