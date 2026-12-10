INSERT INTO users (email, first_name, last_name, role)
VALUES
    ('admin@example.test', 'Demo', 'Admin', 'admin'),
    ('jane.doe@example.com', 'Jane', 'Doe', 'applicant'),
    ('john.smith@example.com', 'John', 'Smith', 'applicant'),
    ('alice.johnson@example.com', 'Alice', 'Johnson', 'applicant'),
    ('bob.williams@example.com', 'Bob', 'Williams', 'applicant'),
    ('chris.adams@example.com', 'Chris', 'Adams', 'applicant')
ON DUPLICATE KEY UPDATE id = id;

INSERT INTO cohorts (name)
VALUES ('Demo Cohort')
ON DUPLICATE KEY UPDATE id = id;

INSERT INTO applications (
    applicant_id,
    cohort_id,
    submitted_at,
    application_status,
    pending_action,
    current_stage,
    eligibility_score,
    wpm_score,
    wpm_accuracy,
    two_references,
    freecodecamp_complete,
    gender,
    is_cis_male,
    computer_literate,
    recent_bootcamp,
    stable_housing
)
VALUES
    (
        (SELECT id FROM users WHERE email = 'jane.doe@example.com'),
        (SELECT id FROM cohorts WHERE name = 'Demo Cohort'),
        '2025-01-15 00:00:00',
        'Eligible',
        NULL,
        'Financial Conversation',
        90,
        55,
        85.00,
        TRUE,
        TRUE,
        'Non-binary/Genderqueer',
        FALSE,
        TRUE,
        FALSE,
        TRUE
    ),
    (
        (SELECT id FROM users WHERE email = 'john.smith@example.com'),
        (SELECT id FROM cohorts WHERE name = 'Demo Cohort'),
        '2025-01-12 00:00:00',
        'Eligible',
        NULL,
        'Reference Submitted',
        75,
        52,
        82.00,
        TRUE,
        FALSE,
        'Cis Woman',
        FALSE,
        TRUE,
        FALSE,
        TRUE
    ),
    (
        (SELECT id FROM users WHERE email = 'alice.johnson@example.com'),
        (SELECT id FROM cohorts WHERE name = 'Demo Cohort'),
        '2025-01-10 00:00:00',
        'Ineligible',
        NULL,
        'Application Form Submitted',
        45,
        30,
        70.00,
        FALSE,
        FALSE,
        'Cis Woman',
        FALSE,
        FALSE,
        TRUE,
        FALSE
    ),
    (
        (SELECT id FROM users WHERE email = 'bob.williams@example.com'),
        (SELECT id FROM cohorts WHERE name = 'Demo Cohort'),
        '2025-01-18 00:00:00',
        'Pending',
        NULL,
        'Staff Interview',
        60,
        50,
        80.00,
        FALSE,
        FALSE,
        'Non-binary/Genderqueer',
        FALSE,
        TRUE,
        FALSE,
        TRUE
    ),
    (
        (SELECT id FROM users WHERE email = 'chris.adams@example.com'),
        (SELECT id FROM cohorts WHERE name = 'Demo Cohort'),
        '2025-01-20 00:00:00',
        'Manual Review Needed',
        'admin',
        'Financial Conversation',
        50,
        49,
        78.00,
        FALSE,
        FALSE,
        'Cis Man',
        TRUE,
        TRUE,
        FALSE,
        TRUE
    )
ON DUPLICATE KEY UPDATE
    submitted_at = VALUES(submitted_at),
    application_status = VALUES(application_status),
    pending_action = VALUES(pending_action),
    current_stage = VALUES(current_stage),
    eligibility_score = VALUES(eligibility_score),
    wpm_score = VALUES(wpm_score),
    wpm_accuracy = VALUES(wpm_accuracy),
    two_references = VALUES(two_references),
    freecodecamp_complete = VALUES(freecodecamp_complete),
    gender = VALUES(gender),
    is_cis_male = VALUES(is_cis_male),
    computer_literate = VALUES(computer_literate),
    recent_bootcamp = VALUES(recent_bootcamp),
    stable_housing = VALUES(stable_housing);

INSERT INTO application_notes (
    application_id,
    author_user_id,
    note_type,
    note_text
)
SELECT
    applications.id,
    users.id,
    'admin_note',
    sample_notes.note_text
FROM applications
JOIN users AS applicants
    ON applicants.id = applications.applicant_id
JOIN cohorts
    ON cohorts.id = applications.cohort_id
JOIN users
    ON users.email = 'admin@example.test'
JOIN (
    SELECT 'jane.doe@example.com' AS email,
        'Follow-up required after interview.' AS note_text
    UNION ALL SELECT 'jane.doe@example.com', 'Strong technical background'
    UNION ALL SELECT 'jane.doe@example.com',
        'Needs financial assistance verification'
    UNION ALL SELECT 'john.smith@example.com', 'Pending reference check.'
    UNION ALL SELECT 'john.smith@example.com', 'Good problem-solving skills'
    UNION ALL SELECT 'john.smith@example.com',
        'Completed take-home challenge successfully'
    UNION ALL SELECT 'alice.johnson@example.com',
        'Did not meet eligibility requirements.'
    UNION ALL SELECT 'alice.johnson@example.com', 'Incomplete application'
    UNION ALL SELECT 'alice.johnson@example.com',
        'Short-form ineligible criteria flagged'
    UNION ALL SELECT 'bob.williams@example.com', 'Awaiting staff interview.'
    UNION ALL SELECT 'bob.williams@example.com', 'Great enthusiasm for program'
    UNION ALL SELECT 'bob.williams@example.com',
        'Awaiting final eligibility review'
    UNION ALL SELECT 'chris.adams@example.com',
        'Requires additional financial documents.'
    UNION ALL SELECT 'chris.adams@example.com', 'Income verification pending'
    UNION ALL SELECT 'chris.adams@example.com',
        'Needs further assessment for eligibility'
) AS sample_notes
    ON sample_notes.email = applicants.email
WHERE cohorts.name = 'Demo Cohort'
  AND NOT EXISTS (
    SELECT 1
    FROM application_notes AS notes
    WHERE notes.application_id = applications.id
      AND notes.note_type = 'admin_note'
      AND notes.note_text = sample_notes.note_text
);

INSERT INTO application_notes (
    application_id,
    author_user_id,
    note_type,
    note_text
)
SELECT
    applications.id,
    users.id,
    'freecodecamp_confirmation',
    'FreeCodeCamp completion confirmed for sample data.'
FROM applications
JOIN users AS applicants
    ON applicants.id = applications.applicant_id
JOIN cohorts
    ON cohorts.id = applications.cohort_id
JOIN users
    ON users.email = 'admin@example.test'
WHERE cohorts.name = 'Demo Cohort'
  AND applicants.email = 'jane.doe@example.com'
  AND applications.freecodecamp_complete = TRUE
  AND NOT EXISTS (
      SELECT 1
      FROM application_notes AS notes
      WHERE notes.application_id = applications.id
        AND notes.note_type = 'freecodecamp_confirmation'
  );

INSERT INTO application_status_history (
    application_id,
    old_status,
    new_status,
    changed_by_user_id
)
SELECT
    applications.id,
    NULL,
    applications.application_status,
    users.id
FROM applications
JOIN users AS applicants
    ON applicants.id = applications.applicant_id
JOIN cohorts
    ON cohorts.id = applications.cohort_id
JOIN users
    ON users.email = 'admin@example.test'
WHERE cohorts.name = 'Demo Cohort'
  AND applicants.email IN (
      'jane.doe@example.com',
      'john.smith@example.com',
      'alice.johnson@example.com',
      'bob.williams@example.com',
      'chris.adams@example.com'
  )
  AND NOT EXISTS (
    SELECT 1
    FROM application_status_history AS history
    WHERE history.application_id = applications.id
);
