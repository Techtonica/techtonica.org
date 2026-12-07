# Database

The initial MySQL schema for Issue #977 is in [`schema.sql`](schema.sql).
It creates three InnoDB tables using `utf8mb4`:

- `users` stores administrators and applicants. Email addresses are unique;
  roles are limited to `admin` and `applicant`.
- `cohorts` stores cohort names and optional start/end dates. Names are unique,
  and when both dates are set, the end date cannot precede the start date.
- `applications` references one user and one cohort. A user can apply to
  multiple cohorts, but the `(applicant_id, cohort_id)` pair is unique.

Applications default to the `pending` decision status and `draft` current
stage. Decision statuses are `pending`, `accepted`, and `rejected`; pending
actions may be `admin`, `applicant`, or `NULL`. `submitted_at`, cohort dates,
and pending actions may be `NULL`. The current-stage value is not restricted
to a fixed list by the schema. All tables populate `created_at` and update
`updated_at` automatically.

The schema enforces foreign keys and these data constraints. It does not
enforce that an application belongs to a user with the applicant role; that
authorization rule belongs in application logic.

## Initialize a local database

Use MySQL 8.0.16 or later so the `CHECK` constraints are enforced. From the
repository root, create a local development database and apply the schema:

```sh
mysql -e "CREATE DATABASE techtonica_dev CHARACTER SET utf8mb4;"
mysql techtonica_dev < database/schema.sql
```

To insert representative dummy data into a local development database:

```sh
mysql techtonica_dev < database/seed.sql
```

The seed inserts the five example applicants, their submission dates, and a
demo cohort. Application records use the schema's default decision status and
stage. Dashboard eligibility scores, details, notes, filters, and search
settings are not represented in the current schema and are not seeded. The
seed is safe to run repeatedly. Do not load it into a shared or production
database.

## Run the integration tests

Create a separate, isolated local test database and initialize it with the
schema:

```sh
mysql -e "CREATE DATABASE techtonica_schema_test CHARACTER SET utf8mb4;"
mysql techtonica_schema_test < database/schema.sql
```

Set `MYSQL_TEST_URL` to its SQLAlchemy MySQL Connector URL on `localhost`,
`127.0.0.1`, or `::1`, then run from the repository root:

```sh
python -m unittest discover -s tests -p 'test_database_schema.py' -v
```

The tests require MySQL and the existing schema; they do not create or drop
tables. Each test runs in a transaction and rolls back its data. They do not
need seed data and will refuse non-local database URLs.
