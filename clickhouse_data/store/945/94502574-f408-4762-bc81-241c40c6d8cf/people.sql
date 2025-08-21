ATTACH TABLE _ UUID '73c6b8c1-860c-4e7b-b848-01e7b062dcc2'
(
    `name` String,
    `craft` String,
    `_inserted_at` DateTime
)
ENGINE = ReplacingMergeTree(_inserted_at)
PARTITION BY toYYYYMM(_inserted_at)
ORDER BY (name, craft)
SETTINGS index_granularity = 8192
