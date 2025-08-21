ATTACH TABLE _ UUID 'd3fee009-59f7-4f1c-b2e8-7ada1768012c'
(
    `_inserted_at` DateTime DEFAULT now(),
    `source_url` String,
    `raw_json` String
)
ENGINE = ReplacingMergeTree(_inserted_at)
PARTITION BY toYYYYMM(_inserted_at)
ORDER BY cityHash64(concat(source_url, ':', raw_json))
SETTINGS index_granularity = 8192
