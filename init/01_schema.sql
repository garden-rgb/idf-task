CREATE DATABASE IF NOT EXISTS astronautics;

CREATE TABLE IF NOT EXISTS astronautics.raw_people
(
    _inserted_at  DateTime DEFAULT now(),
    source_url    String,
    raw_json      String
)
ENGINE = ReplacingMergeTree(_inserted_at)
PARTITION BY toYYYYMM(_inserted_at)
ORDER BY (cityHash64(concat(source_url, ':', raw_json)));

CREATE TABLE IF NOT EXISTS astronautics.people
(
    name String,
    craft String,
    _inserted_at DateTime
)
ENGINE = ReplacingMergeTree(_inserted_at)
PARTITION BY toYYYYMM(_inserted_at)
ORDER BY (name, craft);

CREATE MATERIALIZED VIEW IF NOT EXISTS astronautics.raw_to_people_mv
TO astronautics.people AS
SELECT
    JSONExtractString(person, 'name')  AS name,
    JSONExtractString(person, 'craft') AS craft,
    _inserted_at
FROM astronautics.raw_people
ARRAY JOIN JSONExtractArrayRaw(raw_json, 'people') AS person;
