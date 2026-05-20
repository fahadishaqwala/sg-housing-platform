with combos as (
    select distinct
        flat_type,
        flat_model,
        storey_range
    from {{ ref('stg_hdb_resale') }}
),

final as (
    select
        {{ dbt_utils.generate_surrogate_key(['flat_type', 'flat_model', 'storey_range']) }}  as flat_sk,
        flat_type,
        flat_model,
        storey_range,
        -- classify by lower bound of storey_range (e.g. "10 TO 12" → lower = 10)
        case
            when cast(regexp_extract(storey_range, '^(\\d+)', 1) as int) <= 9  then 'Low: 01-09'
            when cast(regexp_extract(storey_range, '^(\\d+)', 1) as int) <= 20 then 'Mid: 10-20'
            else                                                                     'High: 21+'
        end                                                                      as storey_band

    from combos
)

select * from final
