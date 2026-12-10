-- Current fact sales must equal the sales in the latest bronze load, to the cent.
with f as (select sum(store_weekly_sales) as s from {{ ref('walmart_fact_table') }} where is_current),
     b as (select sum(weekly_sales) as s from {{ ref('stg_department') }})
select f.s as fact_sales, b.s as bronze_sales
from f cross join b
where abs(f.s - b.s) > 0.005
