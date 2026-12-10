-- Every fact row points at a store + department that exists in the store dimension.
select f.store_id, f.dept_id
from {{ ref('walmart_fact_table') }} f
left join {{ ref('walmart_store_dim') }} s
  on s.store_id = f.store_id and s.dept_id = f.dept_id
where s.store_id is null
