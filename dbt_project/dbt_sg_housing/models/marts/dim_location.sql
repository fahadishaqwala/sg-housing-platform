-- Singapore planning regions (URA 5-region framework)
with towns as (
    select distinct town
    from {{ ref('stg_hdb_resale') }}
),

final as (
    select
        {{ dbt_utils.generate_surrogate_key(['town']) }}  as location_sk,
        town,
        case town
            -- Central
            when 'BISHAN'          then 'Central'
            when 'BUKIT MERAH'     then 'Central'
            when 'BUKIT TIMAH'     then 'Central'
            when 'CENTRAL AREA'    then 'Central'
            when 'KALLANG/WHAMPOA' then 'Central'
            when 'MARINE PARADE'   then 'Central'
            when 'QUEENSTOWN'      then 'Central'
            when 'TOA PAYOH'       then 'Central'
            -- East
            when 'BEDOK'           then 'East'
            when 'GEYLANG'         then 'East'
            when 'PASIR RIS'       then 'East'
            when 'TAMPINES'        then 'East'
            -- North
            when 'SEMBAWANG'       then 'North'
            when 'WOODLANDS'       then 'North'
            when 'YISHUN'          then 'North'
            -- North-East
            when 'ANG MO KIO'      then 'North-East'
            when 'HOUGANG'         then 'North-East'
            when 'PUNGGOL'         then 'North-East'
            when 'SENGKANG'        then 'North-East'
            when 'SERANGOON'       then 'North-East'
            -- West
            when 'BUKIT BATOK'     then 'West'
            when 'BUKIT PANJANG'   then 'West'
            when 'CHOA CHU KANG'   then 'West'
            when 'CLEMENTI'        then 'West'
            when 'JURONG EAST'     then 'West'
            when 'JURONG WEST'     then 'West'
            else 'Unknown'
        end                                               as region

    from towns
)

select * from final
