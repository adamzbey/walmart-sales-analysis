-- SCD2 rule: a closed version ends exactly when the next one starts.
with v as (
    select store_id, dept_id, date_id, vrsn_start_date, vrsn_end_date,
           lead(vrsn_start_date) over (partition by store_id, dept_id, date_id
                                       order by vrsn_start_date) as next_start
    from {{ ref('walmart_fact_table') }}
)
select * from v
where next_start is not null and vrsn_end_date <> next_start
