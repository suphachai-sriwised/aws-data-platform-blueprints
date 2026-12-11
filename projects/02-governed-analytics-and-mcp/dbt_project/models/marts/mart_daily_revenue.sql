{{ config(materialized='table') }}

SELECT
    order_date,
    region_code,
    COUNT(DISTINCT order_id) AS total_orders,
    SUM(total_amount) AS net_amount
FROM {{ ref('stg_orders') }}
GROUP BY 1, 2
