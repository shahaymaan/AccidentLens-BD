import os
import sqlite3

from pathlib import Path


# Database location
PROJECT_ROOT = Path(__file__).resolve().parents[1]

DB_PATH = Path(
    os.getenv(
        "ACCIDENTLENS_DB_PATH",
        str(
            PROJECT_ROOT
            / "data"
            / "raw"
            / "app_database"
            / "accidentlens.db"
        )
    )
)


# Establish a database connection
def get_connection():

    DB_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    connection = sqlite3.connect(
        DB_PATH,
        timeout=10
    )

    connection.row_factory = sqlite3.Row

    # Enable foreign-key enforcement
    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    return connection


# Extend existing tables without removing records
def migrate_database(connection):

    for table_name in [
        "accident_mentions",
        "accident_events"
    ]:

        existing_columns = {
            column["name"]
            for column in connection.execute(
                f"PRAGMA table_info({table_name})"
            ).fetchall()
        }

        for column_name in [
            "fatality_qualifier",
            "injury_qualifier"
        ]:

            if column_name not in existing_columns:

                connection.execute(f"""
                    ALTER TABLE {table_name}
                    ADD COLUMN {column_name} TEXT
                    CHECK (
                        {column_name} IN (
                            'reported',
                            'minimum'
                        )
                    )
                """)


# Initialize database tables
def initialize_database():

    connection = get_connection()

    try:

        connection.executescript("""

            CREATE TABLE IF NOT EXISTS source_reports (

                report_id TEXT PRIMARY KEY NOT NULL,

                source TEXT NOT NULL,

                language TEXT NOT NULL
                    CHECK (language IN ('bn', 'en')),

                source_url TEXT NOT NULL UNIQUE,

                publication_date TEXT,

                retrieved_at TEXT
            );


            CREATE TABLE IF NOT EXISTS accident_events (

                event_id TEXT PRIMARY KEY NOT NULL,

                accident_date TEXT,

                accident_time TEXT,

                division TEXT,

                district TEXT,

                upazila TEXT,

                location TEXT,

                accident_category TEXT CHECK (
                    accident_category IN (
                        'Road',
                        'Railway',
                        'Level Crossing'
                    )
                ),

                accident_type TEXT,

                vehicle_types TEXT,

                fatalities INTEGER CHECK (
                    fatalities IS NULL OR (
                        typeof(fatalities) = 'integer'
                        AND fatalities >= 0
                    )
                ),

                injuries INTEGER CHECK (
                    injuries IS NULL OR (
                        typeof(injuries) = 'integer'
                        AND injuries >= 0
                    )
                ),

                verification_status TEXT NOT NULL
                    DEFAULT 'pending'
                    CHECK (
                        verification_status IN (
                            'pending',
                            'reviewed',
                            'uncertain'
                        )
                    ),

                conflict_notes TEXT
            );


            CREATE TABLE IF NOT EXISTS accident_mentions (

                mention_id TEXT PRIMARY KEY NOT NULL,

                report_id TEXT NOT NULL,

                event_id TEXT,

                accident_date TEXT,

                accident_time TEXT,

                division TEXT,

                district TEXT,

                upazila TEXT,

                location TEXT,

                accident_category TEXT CHECK (
                    accident_category IN (
                        'Road',
                        'Railway',
                        'Level Crossing'
                    )
                ),

                accident_type TEXT,

                vehicle_types TEXT,

                fatalities INTEGER CHECK (
                    fatalities IS NULL OR (
                        typeof(fatalities) = 'integer'
                        AND fatalities >= 0
                    )
                ),

                injuries INTEGER CHECK (
                    injuries IS NULL OR (
                        typeof(injuries) = 'integer'
                        AND injuries >= 0
                    )
                ),

                reported_factors TEXT,

                evidence_notes TEXT,

                annotation_status TEXT NOT NULL
                    DEFAULT 'pending'
                    CHECK (
                        annotation_status IN (
                            'pending',
                            'reviewed',
                            'uncertain'
                        )
                    ),

                FOREIGN KEY (report_id)
                    REFERENCES source_reports(report_id),

                FOREIGN KEY (event_id)
                    REFERENCES accident_events(event_id)
            );


            CREATE INDEX IF NOT EXISTS idx_mentions_report
                ON accident_mentions(report_id);


            CREATE INDEX IF NOT EXISTS idx_mentions_event
                ON accident_mentions(event_id);


            CREATE INDEX IF NOT EXISTS idx_mentions_date
                ON accident_mentions(accident_date);


            CREATE INDEX IF NOT EXISTS idx_mentions_district
                ON accident_mentions(district);


            CREATE INDEX IF NOT EXISTS idx_events_date
                ON accident_events(accident_date);
            CREATE TABLE IF NOT EXISTS hfacs_reviews (

                review_id TEXT PRIMARY KEY NOT NULL,

                event_id TEXT NOT NULL,

                evaluator_id TEXT NOT NULL
                    CHECK (length(trim(evaluator_id)) > 0),

                assessment_mode TEXT NOT NULL CHECK (
                    assessment_mode IN (
                        'individual',
                        'independent_expert'
                    )
                ),

                collection_method TEXT NOT NULL
                    DEFAULT 'manual'
                    CHECK (
                        collection_method IN (
                            'manual',
                            'google_forms'
                        )
                    ),

                taxonomy_version TEXT NOT NULL,

                professional_role TEXT,

                expertise TEXT,

                years_experience INTEGER CHECK (
                    years_experience IS NULL OR (
                        typeof(years_experience) = 'integer'
                        AND years_experience >= 0
                    )
                ),

                transport_modes TEXT,

                hfacs_experience TEXT,

                consent INTEGER NOT NULL CHECK (
                    consent IN (0, 1)
                ),

                additional_observations TEXT,

                created_at TEXT NOT NULL DEFAULT (
                    strftime('%Y-%m-%dT%H:%M:%SZ', 'now')
                ),

                CHECK (
                    assessment_mode != 'independent_expert'
                    OR consent = 1
                ),

                UNIQUE (
                    event_id,
                    evaluator_id,
                    assessment_mode
                ),

                FOREIGN KEY (event_id)
                    REFERENCES accident_events(event_id)
            );


            CREATE TABLE IF NOT EXISTS hfacs_assessments (

                review_id TEXT NOT NULL,

                factor_id TEXT NOT NULL,

                evidence_status TEXT NOT NULL CHECK (
                    evidence_status IN (
                        'supported',
                        'hypothesis',
                        'reported_unverified',
                        'contradicted',
                        'assessed_absent',
                        'insufficient_information',
                        'not_applicable'
                    )
                ),

                confidence TEXT NOT NULL CHECK (
                    confidence IN (
                        'low',
                        'medium',
                        'high'
                    )
                ),

                reasoning TEXT NOT NULL
                    CHECK (length(trim(reasoning)) > 0),

                evidence_reference TEXT,

                PRIMARY KEY (
                    review_id,
                    factor_id
                ),

                FOREIGN KEY (review_id)
                    REFERENCES hfacs_reviews(review_id)
            );


            CREATE TABLE IF NOT EXISTS hfacs_relationships (

                review_id TEXT NOT NULL,

                source_factor_id TEXT NOT NULL,

                target_factor_id TEXT NOT NULL,

                confidence TEXT NOT NULL CHECK (
                    confidence IN (
                        'low',
                        'medium',
                        'high'
                    )
                ),

                reasoning TEXT NOT NULL
                    CHECK (length(trim(reasoning)) > 0),

                CHECK (
                    source_factor_id != target_factor_id
                ),

                PRIMARY KEY (
                    review_id,
                    source_factor_id,
                    target_factor_id
                ),

                FOREIGN KEY (
                    review_id,
                    source_factor_id
                )
                    REFERENCES hfacs_assessments(
                        review_id,
                        factor_id
                    ),

                FOREIGN KEY (
                    review_id,
                    target_factor_id
                )
                    REFERENCES hfacs_assessments(
                        review_id,
                        factor_id
                    )
            );


            CREATE INDEX IF NOT EXISTS idx_hfacs_reviews_event
                ON hfacs_reviews(event_id);


            CREATE INDEX IF NOT EXISTS idx_hfacs_reviews_evaluator
                ON hfacs_reviews(evaluator_id);


            CREATE INDEX IF NOT EXISTS idx_hfacs_assessments_factor
                ON hfacs_assessments(factor_id);


            CREATE INDEX IF NOT EXISTS idx_hfacs_assessments_status
                ON hfacs_assessments(evidence_status);
     
        """)

        # Apply database schema updates
        migrate_database(connection)

        connection.commit()

    finally:

        connection.close()



# Verify database initialization
def main():

    initialize_database()

    connection = get_connection()

    try:

        print("AccidentLens BD - Database Initialization")
        print("=" * 60)

        print(f"Database path: {DB_PATH}")

        tables = connection.execute("""

            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            ORDER BY name

        """).fetchall()

        print("\nDatabase tables")
        print("-" * 60)

        for table in tables:

            print(table["name"])

        foreign_keys = connection.execute(
            "PRAGMA foreign_keys"
        ).fetchone()[0]

        print("\nForeign-key enforcement:", foreign_keys)

        print("\nDatabase record counts")
        print("-" * 60)

        for table_name in [
            "source_reports",
            "accident_mentions",
            "accident_events"
        ]:

            count = connection.execute(
                f"SELECT COUNT(*) FROM {table_name}"
            ).fetchone()[0]

            print(f"{table_name}: {count}")

        integrity = connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        print(f"\nDatabase integrity: {integrity}")

        violations = connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        print(f"Foreign-key violations: {len(violations)}")

        assert foreign_keys == 1

        # Verify casualty qualifier columns
        print("\nCasualty qualifier columns")
        print("-" * 60)

        for table_name in [
            "accident_mentions",
            "accident_events"
        ]:

            columns = {
                column["name"]
                for column in connection.execute(
                    f"PRAGMA table_info({table_name})"
                ).fetchall()
            }

            assert "fatality_qualifier" in columns
            assert "injury_qualifier" in columns

            print(f"{table_name}: PASSED")

        print("Database migration: PASSED")


        assert integrity == "ok"
        assert len(violations) == 0

        print("\nDatabase initialization completed.")

    finally:

        connection.close()


if __name__ == "__main__":
    main()