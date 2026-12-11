INSERT IGNORE INTO eligibility_statuses (id, name)
VALUES
    (1, 'Pending'),
    (2, 'Eligible'),
    (3, 'Ineligible'),
    (4, 'Manual Review Needed');

INSERT IGNORE INTO application_statuses (id, name)
VALUES
    (1, 'Pending'),
    (2, 'Approved'),
    (3, 'Prescreen Rejected'),
    (4, 'Rejected');

INSERT IGNORE INTO workflow_stages (id, name)
VALUES
    (1, 'Application Form Submitted'),
    (2, 'Initial Screening Passed'),
    (3, 'Application Workshop'),
    (4, 'Pair Programming with Staff'),
    (5, 'Take-Home Code Challenge'),
    (6, 'Staff Interview'),
    (7, 'Board Interview'),
    (8, 'Reference Submitted'),
    (9, 'Financial Conversation');

INSERT IGNORE INTO genders (id, name)
VALUES
    (1, 'Agender/Genderless'),
    (2, 'Genderfluid'),
    (3, 'Cis Man'),
    (4, 'Non-binary/Genderqueer'),
    (5, 'Trans Man'),
    (6, 'Trans Woman'),
    (7, 'Cis Woman'),
    (8, 'Other');
