ATTACH TABLE _ UUID 'ff369c3c-d80d-40ec-9e5d-67fbc75066d2'
(
    `name` String,
    `craft` String,
    `_inserted_at` DateTime
)
ENGINE = ReplacingMergeTree(_inserted_at)
PARTITION BY toYYYYMM(_inserted_at)
ORDER BY (name, craft)
SETTINGS index_granularity = 8192
