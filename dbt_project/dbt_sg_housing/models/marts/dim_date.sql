with source_months as (
    select distinct month as full_date
    from {{ ref('stg_hdb_resale') }}
),

final as (
    select
        {{ dbt_utils.generate_surrogate_key(['full_date']) }}  as date_sk,
        full_date,
        year(full_date)                                        as year,
        quarter(full_date)                                     as quarter,
        month(full_date)                                       as month,
        date_format(full_date, 'MMMM')                         as month_name,
        concat(year(full_date), '-Q', quarter(full_date))      as year_quarter

    from source_months
)

select * from final
