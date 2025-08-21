ATTACH MATERIALIZED VIEW _ UUID '2a63f5d8-1f30-40bb-8d4f-d925a08b22dc' TO astronautics.people
(
    `name` String,
    `craft` String,
    `_inserted_at` DateTime
)
AS SELECT
    JSONExtractString(person, 'name') AS name,
    JSONExtractString(person, 'craft') AS craft,
    _inserted_at
FROM astronautics.raw_people
ARRAY JOIN JSONExtractArrayRaw(raw_json, 'people') AS person
