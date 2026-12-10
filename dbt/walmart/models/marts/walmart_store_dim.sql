-- SCD1 (upsert): one row per store + department. stores.csv has no department, so the
-- department list comes from department.csv (the join the requirement video calls out).
{{ config(
    materialized='incremental',
    unique_key=['store_id', 'dept_id'],
    incremental_strategy=scd1_strategy(),
    on_schema_change='fail'
) }}

with src as (
    select distinct
        d.store_id,
        d.dept_id,
        s.store_type,
        s.store_size
    from {{ ref('stg_department') }} d
    join {{ ref('stg_stores') }} s on s.store_id = d.store_id
)

{% if is_incremental() %}
select
    s.store_id, s.dept_id, s.store_type, s.store_size,
    coalesce(t.insert_date, {{ now_ts() }}) as insert_date,
    {{ now_ts() }}                          as update_date
from src s
left join {{ this }} t on t.store_id = s.store_id and t.dept_id = s.dept_id
where t.store_id is null
   or t.store_type is distinct from s.store_type
   or t.store_size is distinct from s.store_size
{% else %}
select s.*, {{ now_ts() }} as insert_date, {{ now_ts() }} as update_date
from src s
{% endif %}
