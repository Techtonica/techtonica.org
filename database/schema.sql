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

CREATE TABLE applications (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    applicant_id BIGINT UNSIGNED NOT NULL,
    cohort_id BIGINT UNSIGNED NOT NULL,
    submitted_at DATETIME NULL,
    decision_status VARCHAR(32) NOT NULL DEFAULT 'pending',
    pending_action VARCHAR(32) NULL,
    current_stage VARCHAR(64) NOT NULL DEFAULT 'draft',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),

    CONSTRAINT applications_applicant_id_foreign
        FOREIGN KEY (applicant_id) REFERENCES users (id),

    CONSTRAINT applications_cohort_id_foreign
        FOREIGN KEY (cohort_id) REFERENCES cohorts (id),

    CONSTRAINT applications_decision_status_check
        CHECK (decision_status IN ('pending', 'accepted', 'rejected')),

    CONSTRAINT applications_pending_action_check
        CHECK (pending_action IN ('admin', 'applicant')),

    UNIQUE KEY applications_applicant_cohort_unique
        (applicant_id, cohort_id)

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;