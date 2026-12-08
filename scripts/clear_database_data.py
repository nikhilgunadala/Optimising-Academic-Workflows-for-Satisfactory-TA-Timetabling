import sqlite3
import os

DB_PATH = 'app.db'

def clear_database():
    if not os.path.exists(DB_PATH):
        print(f"Error: Database {DB_PATH} not found.")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:
        # Disable foreign keys temporarily during purge
        cursor.execute("PRAGMA foreign_keys = OFF;")

        tables_to_clear = [
            "timetable_conflicts",
            "timetable_assignments",
            "timetable_versions",
            "student_preferences",
            "student_lab_experience",
            "student_availability",
            "btech_lab_sessions",
            "btech_sections",
            "subjects",
            "faculty_availability",
            "faculty_research_areas",
            "laboratory_availability",
            "students",
            "faculties",
            "laboratories",
            "admin_otp_tokens",
            "audit_logs"
        ]

        print("Clearing operational tables...")
        for table in tables_to_clear:
            cursor.execute(f"DELETE FROM {table};")
            print(f"  - Cleared table: {table}")

        # Delete non-admin users (preserve admin accounts like admin1@univ.edu)
        cursor.execute("DELETE FROM users WHERE role != 'ADMIN';")
        admin_count = cursor.execute("SELECT count(*) FROM users WHERE role = 'ADMIN';").fetchone()[0]
        print(f"  - Cleared student users (Preserved {admin_count} ADMIN accounts)")

        conn.commit()
        cursor.execute("PRAGMA foreign_keys = ON;")
        print("\nAll student, faculty, lab, and operational data successfully wiped!")
        print("Admin accounts, institutional time slots, and base departments preserved.")

    except Exception as e:
        conn.rollback()
        print(f"Error during clearing: {e}")
        raise
    finally:
        conn.close()

if __name__ == '__main__':
    clear_database()
