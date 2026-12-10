import os
import unittest
from datetime import datetime

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DatabaseError


class DatabaseSchemaIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        database_url = os.getenv("MYSQL_TEST_URL")
        if not database_url:
            raise unittest.SkipTest(
                "Set MYSQL_TEST_URL for local MySQL tests."
            )

        url = make_url(database_url)
        if (
            url.drivername != "mysql+mysqlconnector"
            or url.host not in {"localhost", "127.0.0.1", "::1"}
            or url.database != "techtonica_schema_test"
        ):
            raise RuntimeError(
                "Use MySQL Connector on localhost with the "
                "techtonica_schema_test database."
            )

        cls.engine = create_engine(database_url)
        if cls.engine.dialect.name != "mysql":
            cls.engine.dispose()
            raise RuntimeError("These integration tests require MySQL.")

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls, "engine"):
            cls.engine.dispose()

    def setUp(self):
        self.connection = self.engine.connect()
        self.transaction = self.connection.begin()

    def tearDown(self):
        self.transaction.rollback()
        self.connection.close()

    def create_user(self, role="applicant", email="test@example.test"):
        result = self.connection.execute(
            text(
                "INSERT INTO users (email, first_name, last_name, role) "
                "VALUES (:email, 'Test', 'User', :role)"
            ),
            {"email": email, "role": role},
        )
        return result.lastrowid

    def create_cohort(
        self, name="Test Cohort", start_date=None, end_date=None
    ):
        result = self.connection.execute(
            text(
                "INSERT INTO cohorts (name, start_date, end_date) "
                "VALUES (:name, :start_date, :end_date)"
            ),
            {"name": name, "start_date": start_date, "end_date": end_date},
        )
        return result.lastrowid

    def create_application(self, applicant_id, cohort_id):
        result = self.connection.execute(
            text(
                "INSERT INTO applications (applicant_id, cohort_id) "
                "VALUES (:applicant_id, :cohort_id)"
            ),
            {"applicant_id": applicant_id, "cohort_id": cohort_id},
        )
        return result.lastrowid

    def create_note(
        self, application_id, author_user_id, note_type="admin_note"
    ):
        result = self.connection.execute(
            text(
                "INSERT INTO application_notes "
                "(application_id, author_user_id, note_type, note_text) "
                "VALUES (:application_id, :author_user_id, :note_type, "
                "'Test note')"
            ),
            {
                "application_id": application_id,
                "author_user_id": author_user_id,
                "note_type": note_type,
            },
        )
        return result.lastrowid

    def assert_constraint_error(self, statement, params, errno, name):
        with self.assertRaises(DatabaseError) as context:
            self.connection.execute(text(statement), params)
        error = context.exception.orig
        self.assertEqual(error.errno, errno, str(error))
        self.assertIn(name, str(error))

    def test_users_accept_valid_roles_and_reject_invalid_data(self):
        self.create_user(role="admin")
        self.create_user(role="applicant", email="applicant@example.test")
        self.assert_constraint_error(
            "INSERT INTO users (email, first_name, last_name, role) "
            "VALUES ('test@example.test', 'Other', 'User', 'applicant')",
            {},
            1062,
            "users_email_unique",
        )
        self.assert_constraint_error(
            "INSERT INTO users (email, first_name, last_name, role) "
            "VALUES ('invalid@example.test', 'Test', 'User', 'moderator')",
            {},
            3819,
            "users_role_check",
        )

    def test_users_require_all_fields(self):
        for column in ("email", "first_name", "last_name", "role"):
            with self.subTest(column=column):
                values = {
                    "email": "required@example.test",
                    "first_name": "Test",
                    "last_name": "User",
                    "role": "applicant",
                }
                values[column] = None
                self.assert_constraint_error(
                    "INSERT INTO users (email, first_name, last_name, role) "
                    "VALUES (:email, :first_name, :last_name, :role)",
                    values,
                    1048,
                    column,
                )

    def test_cohorts_enforce_unique_names_and_date_ranges(self):
        self.create_cohort()
        self.assert_constraint_error(
            "INSERT INTO cohorts (name) VALUES ('Test Cohort')",
            {},
            1062,
            "cohorts_name_unique",
        )
        self.create_cohort("Equal Dates", "2026-01-01", "2026-01-01")
        self.assert_constraint_error(
            "INSERT INTO cohorts (name, start_date, end_date) "
            "VALUES ('Reversed', '2026-06-01', '2026-01-01')",
            {},
            3819,
            "cohorts_date_range_check",
        )

    def test_cohorts_allow_nullable_dates(self):
        self.create_cohort("Both Null")
        self.create_cohort("No End", start_date="2026-01-01")
        self.create_cohort("No Start", end_date="2026-06-01")

    def test_applications_enforce_foreign_keys(self):
        user_id, cohort_id = self.create_user(), self.create_cohort()
        self.connection.execute(
            text("DELETE FROM users WHERE id = :id"), {"id": user_id}
        )
        self.assert_constraint_error(
            "INSERT INTO applications (applicant_id, cohort_id) "
            "VALUES (:user_id, :cohort_id)",
            {"user_id": user_id, "cohort_id": cohort_id},
            1452,
            "applications_applicant_id_foreign",
        )

        other_user = self.create_user(email="another@example.test")
        other_cohort = self.create_cohort("Another Cohort")
        self.connection.execute(
            text("DELETE FROM cohorts WHERE id = :id"),
            {"id": other_cohort},
        )
        self.assert_constraint_error(
            "INSERT INTO applications (applicant_id, cohort_id) "
            "VALUES (:user_id, :cohort_id)",
            {"user_id": other_user, "cohort_id": other_cohort},
            1452,
            "applications_cohort_id_foreign",
        )

    def test_applications_allow_distinct_user_cohort_pairs(self):
        users = [
            self.create_user(email="one@example.test"),
            self.create_user(email="two@example.test"),
        ]
        cohorts = [
            self.create_cohort("Cohort One"),
            self.create_cohort("Cohort Two"),
        ]
        self.create_application(users[0], cohorts[0])
        self.create_application(users[0], cohorts[1])
        self.create_application(users[1], cohorts[0])

    def test_applications_reject_duplicate_user_cohort_pair(self):
        user_id, cohort_id = self.create_user(), self.create_cohort()
        self.create_application(user_id, cohort_id)
        self.assert_constraint_error(
            "INSERT INTO applications (applicant_id, cohort_id) "
            "VALUES (:user_id, :cohort_id)",
            {"user_id": user_id, "cohort_id": cohort_id},
            1062,
            "applications_applicant_cohort_unique",
        )

    def test_applications_validate_statuses_stages_and_defaults(self):
        user_id, cohort_id = self.create_user(), self.create_cohort()
        application_id = self.create_application(user_id, cohort_id)
        row = self.connection.execute(
            text(
                "SELECT eligibility_status, application_status, "
                "pending_action, current_stage, submitted_at, "
                "eligibility_score "
                "FROM applications WHERE id = :id"
            ),
            {"id": application_id},
        ).one()
        self.assertEqual(
            (
                row.eligibility_status,
                row.application_status,
                row.pending_action,
                row.current_stage,
                row.submitted_at,
                row.eligibility_score,
            ),
            ("Pending", "Pending", None, None, None, None),
        )

        invalid_values = (
            (
                "application_status",
                "Unknown",
                "applications_status_foreign",
                1452,
            ),
            (
                "eligibility_status",
                "Unknown",
                "applications_eligibility_status_foreign",
                1452,
            ),
            (
                "pending_action",
                "unknown",
                "applications_pending_action_check",
                3819,
            ),
            (
                "current_stage",
                "unknown",
                "applications_current_stage_foreign",
                1452,
            ),
        )
        for index, (column, value, constraint, errno) in enumerate(
            invalid_values
        ):
            test_user = self.create_user(email=f"invalid-{index}@example.test")
            test_cohort = self.create_cohort(f"Invalid Status {index}")
            self.assert_constraint_error(
                f"INSERT INTO applications "
                f"(applicant_id, cohort_id, {column}) "
                "VALUES (:user_id, :cohort_id, :value)",
                {
                    "user_id": test_user,
                    "cohort_id": test_cohort,
                    "value": value,
                },
                errno,
                constraint,
            )

        for index, status in enumerate(
            (
                "Pending",
                "Approved",
                "Prescreen Rejected",
                "Rejected",
            )
        ):
            test_user = self.create_user(email=f"status-{index}@example.test")
            test_cohort = self.create_cohort(f"Status {index}")
            self.connection.execute(
                text(
                    "INSERT INTO applications "
                    "(applicant_id, cohort_id, application_status) "
                    "VALUES (:user_id, :cohort_id, :status)"
                ),
                {
                    "user_id": test_user,
                    "cohort_id": test_cohort,
                    "status": status,
                },
            )

        for index, status in enumerate(
            ("Pending", "Eligible", "Ineligible", "Manual Review Needed")
        ):
            test_user = self.create_user(
                email=f"eligibility-status-{index}@example.test"
            )
            test_cohort = self.create_cohort(f"Eligibility Status {index}")
            self.connection.execute(
                text(
                    "INSERT INTO applications "
                    "(applicant_id, cohort_id, eligibility_status) "
                    "VALUES (:user_id, :cohort_id, :status)"
                ),
                {
                    "user_id": test_user,
                    "cohort_id": test_cohort,
                    "status": status,
                },
            )

        invalid_status_fields = (
            ("application_status", "Eligible"),
            ("eligibility_status", "Approved"),
        )
        for index, (column, status) in enumerate(invalid_status_fields):
            test_user = self.create_user(
                email=f"invalid-status-pair-{index}@example.test"
            )
            test_cohort = self.create_cohort(f"Invalid Status Pair {index}")
            constraint = (
                "applications_status_foreign"
                if column == "application_status"
                else "applications_eligibility_status_foreign"
            )
            self.assert_constraint_error(
                f"INSERT INTO applications "
                f"(applicant_id, cohort_id, {column}) "
                "VALUES (:user_id, :cohort_id, :status)",
                {
                    "user_id": test_user,
                    "cohort_id": test_cohort,
                    "status": status,
                },
                1452,
                constraint,
            )

        self.connection.execute(
            text(
                "UPDATE applications SET eligibility_status = 'Eligible' "
                "WHERE id = :id"
            ),
            {"id": application_id},
        )
        self.assertEqual(
            self.connection.execute(
                text(
                    "SELECT application_status FROM applications "
                    "WHERE id = :id"
                ),
                {"id": application_id},
            ).scalar_one(),
            "Pending",
        )
        self.connection.execute(
            text(
                "UPDATE applications SET application_status = 'Approved' "
                "WHERE id = :id"
            ),
            {"id": application_id},
        )
        self.assertEqual(
            self.connection.execute(
                text(
                    "SELECT eligibility_status FROM applications "
                    "WHERE id = :id"
                ),
                {"id": application_id},
            ).scalar_one(),
            "Eligible",
        )

        seed_status_pairs = (
            ("Eligible", "Pending"),
            ("Ineligible", "Pending"),
            ("Pending", "Pending"),
            ("Manual Review Needed", "Pending"),
        )
        for index, (eligibility_status, application_status) in enumerate(
            seed_status_pairs
        ):
            test_user = self.create_user(
                email=f"seed-status-pair-{index}@example.test"
            )
            test_cohort = self.create_cohort(f"Seed Status Pair {index}")
            result = self.connection.execute(
                text(
                    "INSERT INTO applications "
                    "(applicant_id, cohort_id, eligibility_status, "
                    "application_status) "
                    "VALUES (:user_id, :cohort_id, :eligibility_status, "
                    ":application_status)"
                ),
                {
                    "user_id": test_user,
                    "cohort_id": test_cohort,
                    "eligibility_status": eligibility_status,
                    "application_status": application_status,
                },
            )
            saved_pair = self.connection.execute(
                text(
                    "SELECT eligibility_status, application_status "
                    "FROM applications WHERE id = :id"
                ),
                {"id": result.lastrowid},
            ).one()
            self.assertEqual(
                tuple(saved_pair), (eligibility_status, application_status)
            )

        self.connection.execute(
            text(
                "INSERT INTO eligibility_statuses (name) "
                "VALUES ('Custom Eligibility Review')"
            )
        )
        self.connection.execute(
            text(
                "INSERT INTO application_statuses (name) "
                "VALUES ('Custom Application Outcome')"
            )
        )
        self.connection.execute(
            text(
                "INSERT INTO workflow_stages (name) "
                "VALUES ('Custom Workflow Stage')"
            )
        )
        custom_user = self.create_user(email="custom-stage@example.test")
        custom_cohort = self.create_cohort("Custom Stage Cohort")
        custom_application_id = self.create_application(
            custom_user, custom_cohort
        )
        self.connection.execute(
            text(
                "UPDATE applications SET "
                "eligibility_status = 'Custom Eligibility Review', "
                "application_status = 'Custom Application Outcome', "
                "current_stage = 'Custom Workflow Stage' "
                "WHERE id = :id"
            ),
            {"id": custom_application_id},
        )
        self.connection.execute(
            text(
                "UPDATE workflow_stages "
                "SET name = 'Renamed Workflow Stage' "
                "WHERE name = 'Custom Workflow Stage'"
            )
        )
        self.connection.execute(
            text(
                "UPDATE eligibility_statuses "
                "SET name = 'Renamed Eligibility Review' "
                "WHERE name = 'Custom Eligibility Review'"
            )
        )
        for table, label, constraint in (
            (
                "eligibility_statuses",
                "Renamed Eligibility Review",
                "applications_eligibility_status_foreign",
            ),
            (
                "application_statuses",
                "Custom Application Outcome",
                "applications_status_foreign",
            ),
            (
                "workflow_stages",
                "Renamed Workflow Stage",
                "applications_current_stage_foreign",
            ),
        ):
            self.assert_constraint_error(
                f"DELETE FROM {table} WHERE name = :name",
                {"name": label},
                1451,
                constraint,
            )
        admin_id = self.create_user(
            role="admin", email="custom-status-admin@example.test"
        )
        self.connection.execute(
            text(
                "INSERT INTO application_status_history "
                "(application_id, new_status, changed_by_user_id) "
                "VALUES (:application_id, 'Custom Application Outcome', "
                ":admin_id)"
            ),
            {"application_id": custom_application_id, "admin_id": admin_id},
        )
        self.connection.execute(
            text(
                "UPDATE application_statuses "
                "SET name = 'Renamed Application Outcome' "
                "WHERE name = 'Custom Application Outcome'"
            )
        )
        renamed_values = self.connection.execute(
            text(
                "SELECT eligibility_status, application_status, "
                "current_stage FROM applications WHERE id = :id"
            ),
            {"id": custom_application_id},
        ).one()
        self.assertEqual(
            tuple(renamed_values),
            (
                "Renamed Eligibility Review",
                "Renamed Application Outcome",
                "Renamed Workflow Stage",
            ),
        )
        history_status = self.connection.execute(
            text(
                "SELECT new_status FROM application_status_history "
                "WHERE application_id = :id"
            ),
            {"id": custom_application_id},
        ).scalar_one()
        self.assertEqual(history_status, "Renamed Application Outcome")

        stages = (
            "Application Form Submitted",
            "Initial Screening Passed",
            "Application Workshop",
            "Pair Programming with Staff",
            "Take-Home Code Challenge",
            "Staff Interview",
            "Board Interview",
            "Reference Submitted",
            "Financial Conversation",
        )
        for index, stage in enumerate(stages):
            test_user = self.create_user(email=f"stage-{index}@example.test")
            test_cohort = self.create_cohort(f"Stage {index}")
            stage_application = self.create_application(test_user, test_cohort)
            self.connection.execute(
                text(
                    "UPDATE applications SET current_stage = :stage "
                    "WHERE id = :id"
                ),
                {"stage": stage, "id": stage_application},
            )

    def test_applications_store_nullable_eligibility_fields(self):
        user_id, cohort_id = self.create_user(), self.create_cohort()
        application_id = self.create_application(user_id, cohort_id)
        self.connection.execute(
            text(
                "UPDATE applications SET wpm_score = 55, "
                "eligibility_score = 90, "
                "wpm_accuracy = 85.00, two_references = TRUE, "
                "freecodecamp_complete = TRUE, "
                "gender = 'Self-described gender', "
                "computer_literate = TRUE, recent_bootcamp = FALSE, "
                "stable_housing = TRUE WHERE id = :id"
            ),
            {"id": application_id},
        )
        row = self.connection.execute(
            text(
                "SELECT eligibility_score, wpm_score, wpm_accuracy, "
                "two_references, freecodecamp_complete, "
                "gender, "
                "computer_literate, "
                "recent_bootcamp, stable_housing "
                "FROM applications WHERE id = :id"
            ),
            {"id": application_id},
        ).one()
        self.assertEqual(
            tuple(row),
            (
                90,
                55,
                85.00,
                1,
                1,
                "Self-described gender",
                1,
                0,
                1,
            ),
        )
        self.assert_constraint_error(
            "UPDATE applications SET wpm_accuracy = 101 WHERE id = :id",
            {"id": application_id},
            3819,
            "applications_wpm_accuracy_check",
        )
        self.connection.execute(
            text(
                "UPDATE applications SET two_references = NULL "
                "WHERE id = :id"
            ),
            {"id": application_id},
        )
        self.assertIsNone(
            self.connection.execute(
                text("SELECT two_references FROM applications WHERE id = :id"),
                {"id": application_id},
            ).scalar_one()
        )
        self.assert_constraint_error(
            "UPDATE applications SET two_references = 2 WHERE id = :id",
            {"id": application_id},
            3819,
            "applications_two_references_check",
        )

    def test_application_notes_record_admin_and_timestamp(self):
        admin_id = self.create_user(
            role="admin", email="notes-admin@example.test"
        )
        applicant_id = self.create_user(email="applicant@example.test")
        cohort_id = self.create_cohort()
        application_id = self.create_application(applicant_id, cohort_id)
        note_id = self.create_note(
            application_id, admin_id, "freecodecamp_confirmation"
        )
        row = self.connection.execute(
            text(
                "SELECT application_id, author_user_id, note_type, "
                "note_text, created_at FROM application_notes WHERE id = :id"
            ),
            {"id": note_id},
        ).one()
        self.assertEqual(
            (row.application_id, row.author_user_id, row.note_type),
            (application_id, admin_id, "freecodecamp_confirmation"),
        )
        self.assertEqual(row.note_text, "Test note")
        self.assertIsNotNone(row.created_at)
        self.assert_constraint_error(
            "INSERT INTO application_notes "
            "(application_id, author_user_id, note_type, note_text) "
            "VALUES (:application_id, :author_id, 'unknown', 'Test')",
            {"application_id": application_id, "author_id": admin_id},
            3819,
            "application_notes_type_check",
        )
        self.assert_constraint_error(
            "INSERT INTO application_notes "
            "(application_id, author_user_id, note_type, note_text) "
            "VALUES (999999, :author_id, 'admin_note', 'Test')",
            {"author_id": admin_id},
            1452,
            "application_notes_application_foreign",
        )

    def test_application_status_history_records_actor_and_transition(self):
        admin_id = self.create_user(
            role="admin", email="history-admin@example.test"
        )
        applicant_id = self.create_user(email="applicant@example.test")
        cohort_id = self.create_cohort()
        application_id = self.create_application(applicant_id, cohort_id)
        result = self.connection.execute(
            text(
                "INSERT INTO application_status_history "
                "(application_id, old_status, new_status, changed_by_user_id) "
                "VALUES (:application_id, 'Pending', 'Approved', :admin_id)"
            ),
            {"application_id": application_id, "admin_id": admin_id},
        )
        row = self.connection.execute(
            text(
                "SELECT old_status, new_status, changed_by_user_id, "
                "changed_at FROM application_status_history WHERE id = :id"
            ),
            {"id": result.lastrowid},
        ).one()
        self.assertEqual(
            (row.old_status, row.new_status, row.changed_by_user_id),
            ("Pending", "Approved", admin_id),
        )
        self.assertIsNotNone(row.changed_at)
        self.assert_constraint_error(
            "INSERT INTO application_status_history "
            "(application_id, new_status, changed_by_user_id) "
            "VALUES (:application_id, 'Eligible', :admin_id)",
            {"application_id": application_id, "admin_id": admin_id},
            1452,
            "application_status_history_new_foreign",
        )
        self.assert_constraint_error(
            "INSERT INTO application_status_history "
            "(application_id, old_status, new_status, changed_by_user_id) "
            "VALUES (:application_id, 'Eligible', 'Pending', :admin_id)",
            {"application_id": application_id, "admin_id": admin_id},
            1452,
            "application_status_history_old_foreign",
        )

    def test_timestamps_are_populated_and_updated(self):
        user_id = self.create_user()
        cohort_id = self.create_cohort()
        application_id = self.create_application(user_id, cohort_id)
        old_timestamp = datetime(2000, 1, 1)

        for table, row_id, update in (
            ("users", user_id, "role = 'admin'"),
            ("cohorts", cohort_id, "name = 'Updated Cohort'"),
            (
                "applications",
                application_id,
                "application_status = 'Approved'",
            ),
        ):
            with self.subTest(table=table):
                created_before = self.connection.execute(
                    text(f"SELECT created_at FROM {table} WHERE id = :id"),
                    {"id": row_id},
                ).scalar_one()
                self.assertIsNotNone(created_before)
                self.connection.execute(
                    text(
                        f"UPDATE {table} SET updated_at = :old WHERE id = :id"
                    ),
                    {"id": row_id, "old": old_timestamp},
                )
                self.connection.execute(
                    text(f"UPDATE {table} SET {update} WHERE id = :id"),
                    {"id": row_id},
                )
                created_after, updated_after = self.connection.execute(
                    text(
                        f"SELECT created_at, updated_at FROM {table} "
                        "WHERE id = :id"
                    ),
                    {"id": row_id},
                ).one()
                self.assertEqual(created_after, created_before)
                self.assertGreater(updated_after, old_timestamp)


if __name__ == "__main__":
    unittest.main()
