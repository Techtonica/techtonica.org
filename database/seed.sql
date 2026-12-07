INSERT INTO users (email, first_name, last_name, role)
VALUES
    ('jane.doe@example.com', 'Jane', 'Doe', 'applicant'),
    ('john.smith@example.com', 'John', 'Smith', 'applicant'),
    ('alice.johnson@example.com', 'Alice', 'Johnson', 'applicant'),
    ('bob.williams@example.com', 'Bob', 'Williams', 'applicant'),
    ('chris.adams@example.com', 'Chris', 'Adams', 'applicant')
ON DUPLICATE KEY UPDATE id = id;

INSERT INTO cohorts (name)
VALUES ('Demo Cohort')
ON DUPLICATE KEY UPDATE id = id;

INSERT INTO applications (applicant_id, cohort_id, submitted_at)
VALUES
    (
        (SELECT id FROM users WHERE email = 'jane.doe@example.com'),
        (SELECT id FROM cohorts WHERE name = 'Demo Cohort'),
        '2025-01-15 00:00:00'
    ),
    (
        (SELECT id FROM users WHERE email = 'john.smith@example.com'),
        (SELECT id FROM cohorts WHERE name = 'Demo Cohort'),
        '2025-01-12 00:00:00'
    ),
    (
        (SELECT id FROM users WHERE email = 'alice.johnson@example.com'),
        (SELECT id FROM cohorts WHERE name = 'Demo Cohort'),
        '2025-01-10 00:00:00'
    ),
    (
        (SELECT id FROM users WHERE email = 'bob.williams@example.com'),
        (SELECT id FROM cohorts WHERE name = 'Demo Cohort'),
        '2025-01-18 00:00:00'
    ),
    (
        (SELECT id FROM users WHERE email = 'chris.adams@example.com'),
        (SELECT id FROM cohorts WHERE name = 'Demo Cohort'),
        '2025-01-20 00:00:00'
    )
ON DUPLICATE KEY UPDATE id = id;
