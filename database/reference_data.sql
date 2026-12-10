INSERT IGNORE INTO eligibility_statuses (name)
VALUES
    ('Pending'),
    ('Eligible'),
    ('Ineligible'),
    ('Manual Review Needed');

INSERT IGNORE INTO application_statuses (name)
VALUES
    ('Pending'),
    ('Approved'),
    ('Prescreen Rejected'),
    ('Rejected');

INSERT IGNORE INTO workflow_stages (name)
VALUES
    ('Application Form Submitted'),
    ('Initial Screening Passed'),
    ('Application Workshop'),
    ('Pair Programming with Staff'),
    ('Take-Home Code Challenge'),
    ('Staff Interview'),
    ('Board Interview'),
    ('Reference Submitted'),
    ('Financial Conversation');
