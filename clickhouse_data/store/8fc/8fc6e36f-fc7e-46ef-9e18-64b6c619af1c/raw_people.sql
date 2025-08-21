ATTACH TABLE _ UUID '0d14b701-2dc8-49ce-abb7-6e4103b32012'
(
    `_inserted_at` DateTime DEFAULT now(),
    `source_url` String,
    `raw_json` String
)
ENGINE = ReplacingMergeTree(_inserted_at)
PARTITION BY toYYYYMM(_inserted_at)
ORDER BY cityHash64(concat(source_url, ':', raw_json))
SETTINGS index_granularity = 8192
