# Database

The MySQL schema for Issue #977 is in [`schema.sql`](schema.sql). It defines
nine InnoDB tables using `utf8mb4`:

- `users` stores applicants and admins. Email is unique; roles are `admin` or
  `applicant`.
- `cohorts` stores unique cohort names and optional start/end dates. If both
  dates are set, the end date cannot be earlier than the start date.
- `eligibility_statuses`, `application_statuses`, and `workflow_stages` store
  the initial labels used by applications and status history. Each has an
  auto-incrementing `id` primary key and a unique `name`; referencing ID
  changes cascade, and deleting a referenced lookup row is restricted.
- `genders` stores the gender identity choices from the application form. It
  also uses an auto-incrementing `id` primary key and a unique `name`.
- `applications` associates one applicant with one cohort. The
  `(applicant_id, cohort_id)` pair is unique, so an applicant can apply to
  multiple cohorts but only once to each cohort.
- `application_notes` stores multiple admin-authored notes per application,
  including notes about edits, messages, and FreeCodeCamp confirmation.
- `application_status_history` stores status changes only, including the
  previous and new status, the admin who made the change, and its timestamp.
  It does not store workflow-stage history.

## Application data

`reference_data.sql` supplies the initial values for the lookup tables:
`Pending`, `Eligible`, `Ineligible`, and `Manual Review Needed` for eligibility;
`Pending`, `Approved`, `Prescreen Rejected`, and `Rejected` for application
outcomes; the nine initial workflow stages listed below; and the gender options
used by the application form. These are starting reference values, not
finalized business rules. The script uses `INSERT IGNORE` so rerunning it does
not overwrite existing lookup rows. New lookup values can be added without
changing the schema.

`applications.eligibility_status_id` references the eligibility decision:
`Pending`, `Eligible`, `Ineligible`, or `Manual Review Needed`.
`applications.application_status_id` separately references the outcome:
`Pending`, `Approved`, `Prescreen Rejected`, or `Rejected`. The original sample
data supplies eligibility results but not application outcomes, so all five
sample outcomes remain `Pending`. Eligibility and outcome values can be
changed independently.
Both status columns store lookup IDs, not labels. Their default value is ID `1`,
which `reference_data.sql` assigns to `Pending`; initialize reference data
before inserting applications. `application_status_history.old_status_id` and
`new_status_id` reference `application_statuses` and record application
outcome changes only. Renaming a lookup `name` does not change its ID or the
referencing rows.
Pending action is either `admin`, `applicant`, or `NULL`.

`applications.current_stage_id` stores the ID of the workflow step the
applicant is currently at or awaiting, not the last completed step or a record
of all milestones reached. `NULL` means that no workflow stage has been
assigned.
The initial values in `workflow_stages` are
`Application Form Submitted`, `Initial Screening Passed`,
`Application Workshop`, `Pair Programming with Staff`,
`Take-Home Code Challenge`, `Staff Interview`, `Board Interview`,
`Reference Submitted`, and `Financial Conversation`. The seed's sample stages
are illustrative assignments based on the existing admin notes; the original
dummy JSON does not include stage information. Dashboard stage counts are
derived by grouping applications by this column and joining to
`workflow_stages`. A `NULL` `submitted_at`
allows an unsubmitted application.

Applicant name and email come from `users`. Eligibility inputs stored on
`applications` include the supplied `eligibility_score`, WPM score and
accuracy, two-reference completion, FreeCodeCamp completion, computer literacy,
recent bootcamp attendance, and stable housing. Eligibility scores are stored
as provided; the database does not calculate them. The
`gender_id` column references a choice in `genders`: `Agender/Genderless`,
`Genderfluid`, `Cis Man`, `Non-binary/Genderqueer`, `Trans Man`, `Trans Woman`,
`Cis Woman`, or `Other`.
Dashboard totals, status counts, rates, stage counts, and search/filter results
are derived from the stored rows; they are not separate persisted statistics.

Foreign keys, unique constraints, and CHECK constraints enforce the
relationships and allowed values. The schema does not enforce that only an
admin can author notes or change status; that permission is enforced by
application logic.

## Initialize a local database

Use MySQL 8.0.16 or later so CHECK constraints are enforced. First start the
local MySQL server using the service name and startup method for your
installation. For example:

```sh
# macOS with Homebrew
brew services start mysql
```

Once the server is running, from the repository root create a local development
database and apply the schema, reference data, and then the optional dummy seed
data in this order:

```sh
mysql -e "CREATE DATABASE techtonica_dev CHARACTER SET utf8mb4;"
mysql techtonica_dev < database/schema.sql
mysql techtonica_dev < database/reference_data.sql
mysql techtonica_dev < database/seed.sql
```

These instructions initialize a fresh database; no migration for an existing
schema is included in this work.

`reference_data.sql` supplies required lookup values and is safe to rerun.
It assigns the `Pending` rows ID `1`, which the schema uses as the default for
both application status IDs. Do not change those reserved IDs without also
updating the defaults in `schema.sql`.
`seed.sql` supplies representative dummy users, applications, current stages,
eligibility inputs, notes, and initial status-history entries. Never load the
dummy seed into a shared or production database. Shared databases should
receive only `schema.sql` and `reference_data.sql`, in that order.

## Verify sample counts

After loading the schema, reference data, and seed, connect to the local
development database from a terminal:

```sh
mysql techtonica_dev
```

If your local MySQL setup requires a username and password, use
`mysql -u USER -p techtonica_dev` and enter your password when prompted. Once
connected, the prompt changes to `mysql>`. Enter the SQL queries below there;
type `exit` to leave the MySQL client.

On a fresh local database, these queries should return the following results:

```sql
SELECT COUNT(*) AS total_users FROM users;
```

| total_users |
| ----------: |
|           6 |

```sql
SELECT COUNT(*) AS total_applications FROM applications;
```

| total_applications |
| -----------------: |
|                  5 |

```sql
SELECT statuses.name AS eligibility_status, COUNT(*) AS total
FROM applications
JOIN eligibility_statuses AS statuses
    ON statuses.id = applications.eligibility_status_id
GROUP BY statuses.id, statuses.name
ORDER BY statuses.name;
```

| eligibility_status   | total |
| -------------------- | ----: |
| Eligible             |     2 |
| Ineligible           |     1 |
| Manual Review Needed |     1 |
| Pending              |     1 |

```sql
SELECT statuses.name AS application_status, COUNT(*) AS total
FROM applications
JOIN application_statuses AS statuses
    ON statuses.id = applications.application_status_id
GROUP BY statuses.id, statuses.name
ORDER BY statuses.name;
```

| application_status | total |
| ------------------ | ----: |
| Pending            |     5 |

The user count includes the seeded admin. Run these on the freshly seeded
database for these exact totals; additional rows already in the database
will change the results.

To see how many applications are currently at each assigned workflow stage:

```sql
SELECT stages.name AS current_stage, COUNT(*) AS total
FROM applications
LEFT JOIN workflow_stages AS stages
    ON stages.id = applications.current_stage_id
GROUP BY stages.id, stages.name
ORDER BY stages.name;
```

For the seed data, this returns:

| current_stage              | total |
| -------------------------- | ----: |
| Application Form Submitted |     1 |
| Financial Conversation     |     2 |
| Reference Submitted        |     1 |
| Staff Interview            |     1 |

## Run the integration tests

Create a separate, isolated local test database and initialize it with the
schema and reference data. Do not load the dummy seed into the test database:

```sh
mysql -e "CREATE DATABASE techtonica_schema_test CHARACTER SET utf8mb4;"
mysql techtonica_schema_test < database/schema.sql
mysql techtonica_schema_test < database/reference_data.sql
```

The tests read `MYSQL_TEST_URL` from the process environment; they do not
load it from `.env`. In the same terminal where you will run the tests, export
a URL using your local MySQL username and password:

```sh
export MYSQL_TEST_URL="mysql+mysqlconnector://USER:PASSWORD@127.0.0.1/techtonica_schema_test"
```

Replace `USER` and `PASSWORD` with the credentials you use for the local
MySQL commands above. If your local MySQL user does not require a password, omit :PASSWORD from the URL. If either contains URL-reserved characters, percent
encode those characters in the URL. Keep this local URL out of committed
files.

Then run from the repository root:

```sh
python -m unittest discover -s tests -p 'test_database_schema.py' -v
```

With the URL set and MySQL available, a complete successful run reports
`Ran 12 tests` followed by `OK`. If the output says `Ran 0 tests` and
`OK (skipped=1)`, `MYSQL_TEST_URL` was not available to the test process and
the integration tests did not run.

The tests require MySQL and an initialized schema with reference data; they do
not create or drop tables. Each test uses a transaction and rolls it back.
The tests reject non-local database URLs. Direct negative tests for invalid
application status, eligibility status, and workflow stage foreign-key values
are currently omitted because they failed on the local MySQL setup; lookup
foreign-key enforcement still needs verification against MySQL 8.4.
Application outcome updates and their corresponding
`application_status_history` inserts must eventually be performed in the same
transaction so the recorded history cannot diverge from the current status.
