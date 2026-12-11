{{ config(materialized='view') }}

SELECT
    CAST(order_id AS BIGINT) AS order_id,
    CAST(customer_id AS BIGINT) AS customer_id,
    UPPER(TRIM(region_code)) AS region_code,
    CAST(total_amount AS DECIMAL(18, 2)) AS total_amount,
    CAST(marketing_consent_flag AS BOOLEAN) AS marketing_consent_flag,
    CAST(order_date AS DATE) AS order_date
FROM {{ ref('raw_orders_seed') }}
WHERE order_id IS NOT NULL
