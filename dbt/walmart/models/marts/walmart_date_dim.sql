-- SCD1 (upsert): one row per week-ending date. If a date's holiday flag ever changes
-- it is overwritten in place; insert_date keeps the first-load time, update_date moves.
{{ config(
    materialized='incremental',
    unique_key='date_id',
    incremental_strategy=scd1_strategy(),
    on_schema_change='fail'
) }}

with dates as (
    select store_date, is_holiday from {{ ref('stg_department') }}
    union
    select store_date, is_holiday from {{ ref('stg_fact') }}
),

src as (
    select
        cast({{ date_id('store_date') }} as integer)                 as date_id,
        store_date,
        case when max(case when is_holiday then 1 else 0 end) = 1
             then 'TRUE' else 'FALSE' end                             as isholiday
    from dates
    group by store_date
)

{% if is_incremental() %}
select
    s.date_id, s.store_date, s.isholiday,
    coalesce(t.insert_date, {{ now_ts() }}) as insert_date,
    {{ now_ts() }}                          as update_date
from src s
left join {{ this }} t on t.date_id = s.date_id
where t.date_id is null                                  -- new date
   or t.isholiday is distinct from s.isholiday           -- changed date
{% else %}
select s.date_id, s.store_date, s.isholiday,
       {{ now_ts() }} as insert_date, {{ now_ts() }} as update_date
from src s
{% endif %}
