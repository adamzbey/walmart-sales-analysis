{#
  SCD2 engine for the fact table. On every `dbt snapshot`, dbt compares each
  store/dept/week row with its current version:
    - new key            -> inserted, valid from now, open-ended
    - any measure changed -> current version closed (dbt_valid_to = now),
                            new version inserted
    - unchanged          -> left alone
#}
{% snapshot walmart_fact_snapshot %}
{{ config(
    target_schema=('SILVER' if target.type == 'snowflake' else 'silver'),
    unique_key='fact_key',
    strategy='check',
    check_cols=['store_size', 'store_weekly_sales', 'fuel_price', 'store_temperature',
                'unemployment', 'cpi', 'markdown1', 'markdown2', 'markdown3',
                'markdown4', 'markdown5'],
    invalidate_hard_deletes=False
) }}
select * from {{ ref('int_walmart_fact') }}
{% endsnapshot %}
