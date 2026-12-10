select
    cast(store as integer)  as store_id,
    cast(type as varchar)   as store_type,
    cast(size as integer)   as store_size
from {{ source('bronze', 'raw_stores') }}
