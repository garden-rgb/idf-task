ATTACH MATERIALIZED VIEW _ UUID 'eb0681a8-5188-4b01-88cc-eec296d16a6d' TO astronautics.people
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
