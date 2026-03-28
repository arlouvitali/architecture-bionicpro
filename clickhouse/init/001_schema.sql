CREATE DATABASE IF NOT EXISTS bionicpro_reports;

CREATE TABLE IF NOT EXISTS bionicpro_reports.user_report_mart
(
    report_date Date,
    user_id String,
    full_name String,
    email String,
    country String,
    prosthesis_id String,
    prosthesis_model String,
    telemetry_event_count UInt32,
    session_count UInt32,
    movement_count UInt32,
    anomaly_count UInt32,
    signal_strength_sum Float64,
    battery_level_sum Float64,
    active_minutes UInt32,
    loaded_at DateTime DEFAULT now()
)
ENGINE = ReplacingMergeTree(loaded_at)
PARTITION BY toYYYYMM(report_date)
ORDER BY (user_id, prosthesis_id, report_date);

CREATE TABLE IF NOT EXISTS bionicpro_reports.etl_metadata
(
    pipeline String,
    processed_through Date,
    loaded_at DateTime DEFAULT now()
)
ENGINE = ReplacingMergeTree(loaded_at)
ORDER BY (pipeline, processed_through);
