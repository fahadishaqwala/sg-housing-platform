with stg as (
    select * from {{ ref('stg_hdb_resale') }}
),

dim_date as (
    select date_sk, full_date
    from {{ ref('dim_date') }}
),

dim_location as (
    select location_sk, town
    from {{ ref('dim_location') }}
),

dim_flat as (
    select flat_sk, flat_type, flat_model, storey_range
    from {{ ref('dim_flat') }}
),

final as (
    select
        -- surrogate keys
        dd.date_sk,
        dl.location_sk,
        df.flat_sk,

        -- degenerate dimensions (natural keys kept for future joins)
        stg.block,
        stg.street_name,

        -- measures
        stg.resale_price,
        stg.floor_area_sqm,
        stg.price_per_sqm,
        stg.remaining_lease_years

    from stg
    inner join dim_date     dd  on dd.full_date     = stg.month
    inner join dim_location dl  on dl.town           = stg.town
    inner join dim_flat     df  on df.flat_type      = stg.flat_type
                                and df.flat_model    = stg.flat_model
                                and df.storey_range  = stg.storey_range
)

select * from final
