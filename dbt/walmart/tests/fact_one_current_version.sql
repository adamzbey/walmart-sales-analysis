-- SCD2 rule: each store/dept/week has exactly one current version.
select store_id, dept_id, date_id, count(*) as current_versions
from {{ ref('walmart_fact_table') }}
where is_current
group by store_id, dept_id, date_id
having count(*) <> 1
