# Database

The MySQL schema for Issue #977 is in [`schema.sql`](schema.sql). It defines
five InnoDB tables using `utf8mb4`:

- `users` stores applicants and admins. Email is unique; roles are `admin` or
  `applicant`.
- `cohorts` stores unique cohort names and optional start/end dates. If both
  dates are set, the end date cannot be earlier than the start date.
- `applications` associates one applicant with one cohort. The
  `(applicant_id, cohort_id)` pair is unique, so an applicant can apply to
  multiple cohorts but only once to each cohort.
- `application_notes` stores multiple admin-authored notes per application,
  including notes about edits, messages, and FreeCodeCamp confirmation.
- `application_status_history` stores status changes only, including the
  previous and new status, the admin who made the change, and its timestamp.
  It does not store workflow-stage history.

## Application data

`applications.eligibility_status` records the eligibility decision:
`Pending`, `Eligible`, `Ineligible`, or `Manual Review Needed`.
`applications.application_status` separately records the application outcome:
`Pending`, `Approved`, `Prescreen Rejected`, or `Rejected`. Seeded examples pair
these fields as follows: Pending/Pending, Eligible/Approved,
Ineligible/Prescreen Rejected, and Manual Review Needed/Rejected.
`application_status_history` records changes to `application_status` only.
Pending action is either `admin`, `applicant`, or `NULL`.

`applications.current_stage` stores the workflow step the applicant is
currently at or awaiting, not the last completed step or a record of all
milestones reached. `NULL` means that no workflow stage has been assigned.
Allowed values are
`Application Form Submitted`, `Initial Screening Passed`,
`Application Workshop`, `Pair Programming with Staff`,
`Take-Home Code Challenge`, `Staff Interview`, `Board Interview`,
`Reference Submitted`, and `Financial Conversation`. The seed's sample stages
are illustrative assignments based on the existing admin notes; the original
dummy JSON does not include stage information. Dashboard stage counts are
derived by grouping applications by this column. A `NULL` `submitted_at`
allows an unsubmitted application.

Applicant name and email come from `users`. Eligibility inputs stored on
`applications` include the supplied `eligibility_score`, plus WPM score and
accuracy, two-reference completion, FreeCodeCamp completion, gender and
whether the applicant is cis-male, computer literacy, recent bootcamp
attendance, and stable housing. `is_cis_male` is `TRUE` for cis men, `FALSE`
for applicants who are not cis men, and `NULL` when unknown. The sample values
match the selected genders. Eligibility scores are stored as provided; the
database does not calculate them. Dashboard totals, status counts, rates,
stage counts, and search/filter results are derived from the stored rows;
they are not separate persisted statistics.

The `gender` column accepts only the options in the application form:
`Agender/Genderless`, `Genderfluid`, `Cis Man`, `Non-binary/Genderqueer`,
`Trans Man`, `Trans Woman`, `Cis Woman`, and `Other`.
The seed maps the original generic `Woman` and `Man` values to `Cis Woman`
and `Cis Man`, respectively, and maps `Non-binary` to
`Non-binary/Genderqueer`.

Foreign keys, unique constraints, and CHECK constraints enforce the
relationships and allowed values. The schema does not enforce that only an
admin can author notes or change status; that permission is enforced by
application logic.

## Initialize a local database

Use MySQL 8.0.16 or later so CHECK constraints are enforced. From the
repository root, create a local development database and apply the schema:

```sh
mysql -e "CREATE DATABASE techtonica_dev CHARACTER SET utf8mb4;"
mysql techtonica_dev < database/schema.sql
mysql techtonica_dev < database/seed.sql
```

The seed contains representative dummy users, applications, current stages,
statuses, eligibility inputs, notes, and initial status-history entries. Do
not load it into a shared or production database.

## Verify sample counts

On a fresh local database after loading the schema and seed, these queries
should return the following results:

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
SELECT eligibility_status, COUNT(*) AS total
FROM applications
GROUP BY eligibility_status
ORDER BY eligibility_status;
```

| eligibility_status   | total |
| -------------------- | ----: |
| Eligible             |     2 |
| Ineligible           |     1 |
| Manual Review Needed |     1 |
| Pending              |     1 |

```sql
SELECT application_status, COUNT(*) AS total
FROM applications
GROUP BY application_status
ORDER BY application_status;
```

| application_status | total |
| ------------------ | ----: |
| Approved           |     2 |
| Pending            |     1 |
| Prescreen Rejected |     1 |
| Rejected           |     1 |

The user count includes the seeded admin. Run these on the freshly seeded
database for these exact totals; additional rows already in the database
will change the results.

To see how many applications are currently at each assigned workflow stage:

```sql
SELECT current_stage, COUNT(*) AS total
FROM applications
GROUP BY current_stage
ORDER BY current_stage;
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
schema:

```sh
mysql -e "CREATE DATABASE techtonica_schema_test CHARACTER SET utf8mb4;"
mysql techtonica_schema_test < database/schema.sql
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

The tests require MySQL and an initialized schema; they do not create or drop
tables. Each test uses a transaction and rolls it back. Seed data is not
required, and the tests reject non-local database URLs.
