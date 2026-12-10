select
    cast(store as integer)            as store_id,
    cast(dept as integer)             as dept_id,
    cast(date as date)                as store_date,
    cast(weekly_sales as decimal(12,2)) as weekly_sales,
    cast(isholiday as boolean)        as is_holiday
from {{ source('bronze', 'raw_department') }}
