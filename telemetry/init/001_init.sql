CREATE TABLE IF NOT EXISTS telemetry_events (
    id BIGSERIAL PRIMARY KEY,
    event_time TIMESTAMP NOT NULL,
    user_id TEXT NOT NULL,
    prosthesis_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    movement_type TEXT,
    signal_strength DOUBLE PRECISION NOT NULL,
    battery_level DOUBLE PRECISION NOT NULL,
    active_minutes INTEGER NOT NULL,
    anomaly BOOLEAN NOT NULL DEFAULT FALSE
);

INSERT INTO telemetry_events (
    event_time,
    user_id,
    prosthesis_id,
    session_id,
    movement_type,
    signal_strength,
    battery_level,
    active_minutes,
    anomaly
)
VALUES
    ('2026-03-24 09:00:00', 'prothetic1', 'ARM-001', 'P1-001', 'grip', 0.82, 94.0, 20, FALSE),
    ('2026-03-24 09:15:00', 'prothetic1', 'ARM-001', 'P1-001', 'pinch', 0.79, 91.0, 18, FALSE),
    ('2026-03-25 10:00:00', 'prothetic1', 'ARM-001', 'P1-002', 'lift', 0.88, 89.0, 25, FALSE),
    ('2026-03-25 10:30:00', 'prothetic1', 'ARM-001', 'P1-002', 'grip', 0.77, 86.0, 17, TRUE),
    ('2026-03-24 11:00:00', 'prothetic2', 'ARM-002', 'P2-001', 'grip', 0.71, 83.0, 15, FALSE),
    ('2026-03-24 11:45:00', 'prothetic2', 'ARM-002', 'P2-001', 'rotate', 0.75, 82.0, 16, FALSE),
    ('2026-03-25 12:00:00', 'prothetic2', 'ARM-002B', 'P2-002', 'pinch', 0.81, 79.0, 14, FALSE),
    ('2026-03-26 12:15:00', 'prothetic2', 'ARM-002B', 'P2-003', 'lift', 0.84, 76.0, 21, FALSE),
    ('2026-03-26 12:45:00', 'prothetic2', 'ARM-002B', 'P2-003', 'hold', 0.8, 74.0, 19, TRUE),
    ('2026-03-26 13:15:00', 'prothetic3', 'ARM-003', 'P3-001', 'grip', 0.74, 88.0, 18, FALSE),
    ('2026-03-27 09:20:00', 'prothetic3', 'ARM-003', 'P3-002', 'lift', 0.76, 85.0, 20, FALSE),
    ('2026-03-27 09:50:00', 'prothetic3', 'ARM-003', 'P3-002', 'rotate', 0.72, 82.0, 17, FALSE);
