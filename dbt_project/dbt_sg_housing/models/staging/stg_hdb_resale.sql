with source as (
    select * from {{ source('hdb', 'hdb_resale_raw') }}
),

cleaned as (
    select
        -- time
        cast(month as date)                                    as month,

        -- dimensions (whitespace trimmed)
        trim(town)                                             as town,
        trim(flat_type)                                        as flat_type,
        block,
        trim(street_name)                                      as street_name,
        storey_range,
        trim(flat_model)                                       as flat_model,

        -- numeric measures
        floor_area_sqm,
        lease_commence_date,
        resale_price,

        -- derived: price density
        resale_price / nullif(floor_area_sqm, 0)              as price_per_sqm,

        -- derived: parse "61 years 04 months" → integer years
        cast(
            regexp_extract(remaining_lease, '(\\d+) years', 1)
        as int)                                                as remaining_lease_years,

        -- preserve raw string for traceability
        remaining_lease                                        as remaining_lease_raw

    from source
)

select * from cleaned
