select
    cast(store as integer)             as store_id,
    cast(date as date)                 as store_date,
    cast(temperature as decimal(6,2))  as temperature,
    cast(fuel_price as decimal(6,3))   as fuel_price,
    cast(markdown1 as decimal(12,2))   as markdown1,
    cast(markdown2 as decimal(12,2))   as markdown2,
    cast(markdown3 as decimal(12,2))   as markdown3,
    cast(markdown4 as decimal(12,2))   as markdown4,
    cast(markdown5 as decimal(12,2))   as markdown5,
    cast(cpi as decimal(12,7))         as cpi,
    cast(unemployment as decimal(6,3)) as unemployment,
    cast(isholiday as boolean)         as is_holiday
from {{ source('bronze', 'raw_fact') }}
