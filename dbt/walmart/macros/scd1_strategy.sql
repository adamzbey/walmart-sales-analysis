{# Snowflake upserts with MERGE; DuckDB (local test target) uses delete+insert.
   Both give SCD1 behaviour because the models only send new or changed rows. #}
{% macro scd1_strategy() -%}
  {{ return('merge' if target.type == 'snowflake' else 'delete+insert') }}
{%- endmacro %}

{% macro now_ts() -%}
  cast(current_timestamp as timestamp)
{%- endmacro %}

{# 2010-02-05 -> 20100205. Readable, sortable, and the same on every run. #}
{% macro date_id(col) -%}
  (extract(year from {{ col }}) * 10000 + extract(month from {{ col }}) * 100 + extract(day from {{ col }}))
{%- endmacro %}
