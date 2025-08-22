{{ config(materialized='view') }}

SELECT
  craft,
  arraySort(groupArrayDistinct(name)) AS astronauts,
  countDistinct(name)                 AS astronauts_count,
  max(_inserted_at)                   AS last_update
FROM {{ source('astronautics', 'people') }}
GROUP BY craft
ORDER BY astronauts_count DESC
