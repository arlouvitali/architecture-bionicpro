CREATE TABLE IF NOT EXISTS crm_customers (
    user_id TEXT NOT NULL,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL,
    country TEXT NOT NULL,
    prosthesis_id TEXT NOT NULL,
    prosthesis_model TEXT NOT NULL,
    PRIMARY KEY (user_id, prosthesis_id)
);

INSERT INTO crm_customers (user_id, full_name, email, country, prosthesis_id, prosthesis_model)
VALUES
    ('prothetic1', 'Prothetic One', 'prothetic1@example.com', 'RU', 'ARM-001', 'Bionic Arm Gen 3'),
    ('prothetic2', 'Prothetic Two', 'prothetic2@example.com', 'RU', 'ARM-002', 'Bionic Arm Gen 4'),
    ('prothetic2', 'Prothetic Two', 'prothetic2@example.com', 'RU', 'ARM-002B', 'Bionic Arm Gen 4 Lite'),
    ('prothetic3', 'Prothetic Three', 'prothetic3@example.com', 'KZ', 'ARM-003', 'Bionic Arm Gen 3');
