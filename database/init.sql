CREATE TABLE IF NOT EXISTS banks (
    id SERIAL PRIMARY KEY,
    code VARCHAR(20) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    status VARCHAR(50) DEFAULT 'ACTIVE',
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    bank_id INT REFERENCES banks(id),
    full_name VARCHAR(255),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role VARCHAR(50) NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS reporting_types (
    id SERIAL PRIMARY KEY,
    code VARCHAR(50) UNIQUE NOT NULL,
    label VARCHAR(255) NOT NULL,
    frequency VARCHAR(50) NOT NULL
);

CREATE TABLE IF NOT EXISTS submissions (
    id SERIAL PRIMARY KEY,
    bank_id INT REFERENCES banks(id),
    reporting_type_id INT REFERENCES reporting_types(id),
    period DATE NOT NULL,
    file_name VARCHAR(255),
    status VARCHAR(50) DEFAULT 'SOUMIS',
    score_quality NUMERIC DEFAULT 0,
    submitted_at TIMESTAMP DEFAULT NOW(),
    validated_at TIMESTAMP NULL
);

CREATE TABLE IF NOT EXISTS validation_results (
    id SERIAL PRIMARY KEY,
    submission_id INT REFERENCES submissions(id),
    rule_code VARCHAR(100),
    severity VARCHAR(50),
    message TEXT,
    is_valid BOOLEAN,
    created_at TIMESTAMP DEFAULT NOW()
);

INSERT INTO banks(code, name) VALUES
('BIG', 'Banque Internationale de Guinée'),
('BNG', 'Banque Nationale de Guinée'),
('GFB', 'Guinée Finance Bank'),
('UBG', 'Union Bank Guinée'),
('ATG', 'Atlantic Guinée')
ON CONFLICT (code) DO NOTHING;

INSERT INTO reporting_types(code, label, frequency) VALUES
('LIQUIDITY', 'Reporting Liquidité', 'MONTHLY'),
('SOLVENCY', 'Reporting Solvabilité', 'MONTHLY'),
('BALANCE', 'Bilan réglementaire', 'MONTHLY'),
('RISK', 'Reporting Risques', 'QUARTERLY')
ON CONFLICT (code) DO NOTHING;
