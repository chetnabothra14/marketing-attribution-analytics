-- 01_schema.sql
-- Creates schemas and the raw.impressions table for the 10% Criteo sample.

CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS mart;

DROP TABLE IF EXISTS raw.impressions;

CREATE TABLE raw.impressions (
    "timestamp"          BIGINT NOT NULL,
    uid                  BIGINT NOT NULL,
    campaign             BIGINT NOT NULL,
    conversion           SMALLINT NOT NULL,
    conversion_timestamp BIGINT NOT NULL,
    conversion_id        BIGINT NOT NULL,
    attribution          SMALLINT NOT NULL,
    click                SMALLINT NOT NULL,
    click_pos            INTEGER NOT NULL,
    click_nb             INTEGER NOT NULL,
    cost                 DOUBLE PRECISION NOT NULL,
    cpo                  DOUBLE PRECISION NOT NULL,
    time_since_last_click BIGINT NOT NULL,
    cat1                 BIGINT NOT NULL,
    cat2                 BIGINT NOT NULL,
    cat3                 BIGINT NOT NULL,
    cat4                 BIGINT NOT NULL,
    cat5                 BIGINT NOT NULL,
    cat6                 BIGINT NOT NULL,
    cat7                 BIGINT NOT NULL,
    cat8                 BIGINT NOT NULL,
    cat9                 BIGINT NOT NULL
);
