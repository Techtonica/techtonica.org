CREATE TABLE users (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    email VARCHAR(254) NOT NULL,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    role VARCHAR(32) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY users_email_unique (email),
    CONSTRAINT users_role_check
        CHECK (role IN ('admin', 'applicant'))
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;

CREATE TABLE cohorts (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    start_date DATE NULL,
    end_date DATE NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY cohorts_name_unique (name),
    CONSTRAINT cohorts_date_range_check
        CHECK (
            start_date IS NULL
            OR end_date IS NULL
            OR end_date >= start_date
        )
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;

CREATE TABLE eligibility_statuses (
    id INT NOT NULL AUTO_INCREMENT,
    name VARCHAR(50) NOT NULL,

    PRIMARY KEY (id),
    UNIQUE KEY eligibility_statuses_name_unique (name)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;

CREATE TABLE application_statuses (
    id INT NOT NULL AUTO_INCREMENT,
    name VARCHAR(50) NOT NULL,

    PRIMARY KEY (id),
    UNIQUE KEY application_statuses_name_unique (name)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;

CREATE TABLE workflow_stages (
    id INT NOT NULL AUTO_INCREMENT,
    name VARCHAR(64) NOT NULL,

    PRIMARY KEY (id),
    UNIQUE KEY workflow_stages_name_unique (name)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;

CREATE TABLE genders (
    id INT NOT NULL AUTO_INCREMENT,
    name VARCHAR(64) NOT NULL,

    PRIMARY KEY (id),
    UNIQUE KEY genders_name_unique (name)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;

CREATE TABLE applications (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    applicant_id BIGINT UNSIGNED NOT NULL,
    cohort_id BIGINT UNSIGNED NOT NULL,
    submitted_at DATETIME NULL,
    eligibility_status_id INT NOT NULL DEFAULT 1,
    application_status_id INT NOT NULL DEFAULT 1,
    pending_action VARCHAR(32) NULL,
    current_stage_id INT NULL,
    eligibility_score DECIMAL(5, 2) NULL,
    wpm_score SMALLINT UNSIGNED NULL,
    wpm_accuracy DECIMAL(5, 2) NULL,
    two_references BOOLEAN NULL,
    freecodecamp_complete BOOLEAN NULL,
    gender_id INT NULL,
    computer_literate BOOLEAN NULL,
    recent_bootcamp BOOLEAN NULL,
    stable_housing BOOLEAN NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),

    UNIQUE KEY applications_applicant_cohort_unique
        (applicant_id, cohort_id),

    KEY applications_status_stage_idx
        (application_status_id, current_stage_id),

    KEY applications_eligibility_status_idx
        (eligibility_status_id),

    KEY applications_current_stage_idx
        (current_stage_id),

    KEY applications_gender_idx
        (gender_id),

    KEY applications_submitted_at_idx
        (submitted_at),

    CONSTRAINT applications_applicant_id_foreign
        FOREIGN KEY (applicant_id) REFERENCES users (id),

    CONSTRAINT applications_cohort_id_foreign
        FOREIGN KEY (cohort_id) REFERENCES cohorts (id),

    CONSTRAINT applications_status_foreign
        FOREIGN KEY (application_status_id)
        REFERENCES application_statuses (id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,

    CONSTRAINT applications_eligibility_status_foreign
        FOREIGN KEY (eligibility_status_id)
        REFERENCES eligibility_statuses (id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,

    CONSTRAINT applications_current_stage_foreign
        FOREIGN KEY (current_stage_id)
        REFERENCES workflow_stages (id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,

    CONSTRAINT applications_gender_foreign
        FOREIGN KEY (gender_id)
        REFERENCES genders (id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,

    CONSTRAINT applications_pending_action_check
        CHECK (pending_action IN ('admin', 'applicant')),

    CONSTRAINT applications_wpm_accuracy_check
        CHECK (wpm_accuracy IS NULL OR wpm_accuracy BETWEEN 0 AND 100),

    CONSTRAINT applications_two_references_check
        CHECK (two_references IN (0, 1)),

    CONSTRAINT applications_freecodecamp_complete_check
        CHECK (freecodecamp_complete IN (0, 1)),

    CONSTRAINT applications_computer_literate_check
        CHECK (computer_literate IN (0, 1)),

    CONSTRAINT applications_recent_bootcamp_check
        CHECK (recent_bootcamp IN (0, 1)),

    CONSTRAINT applications_stable_housing_check
        CHECK (stable_housing IN (0, 1))

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE application_notes (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    application_id BIGINT UNSIGNED NOT NULL,
    author_user_id BIGINT UNSIGNED NOT NULL,
    note_type VARCHAR(32) NOT NULL,
    note_text TEXT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    KEY application_notes_application_idx (application_id),

    CONSTRAINT application_notes_application_foreign
        FOREIGN KEY (application_id) REFERENCES applications (id),

    CONSTRAINT application_notes_author_foreign
        FOREIGN KEY (author_user_id) REFERENCES users (id),

    CONSTRAINT application_notes_type_check
        CHECK (
            note_type IN (
                'admin_note',
                'application_edit',
                'applicant_message',
                'freecodecamp_confirmation'
            )
        )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE application_status_history (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    application_id BIGINT UNSIGNED NOT NULL,
    old_status_id INT NULL,
    new_status_id INT NOT NULL,
    changed_by_user_id BIGINT UNSIGNED NOT NULL,
    changed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    KEY application_status_history_application_idx (application_id),

    CONSTRAINT application_status_history_application_foreign
        FOREIGN KEY (application_id) REFERENCES applications (id),

    CONSTRAINT application_status_history_actor_foreign
        FOREIGN KEY (changed_by_user_id) REFERENCES users (id),

    CONSTRAINT application_status_history_old_foreign
        FOREIGN KEY (old_status_id)
        REFERENCES application_statuses (id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,

    CONSTRAINT application_status_history_new_foreign
        FOREIGN KEY (new_status_id)
        REFERENCES application_statuses (id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;