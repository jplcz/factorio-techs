import sqlite3
import os
import sys
import argparse

def setup_cli_arguments():
    """Sets up flags for input SQL files and the final output database."""
    parser = argparse.ArgumentParser(
        description="Compile raw SQL definition and insertion files into a live SQLite database."
    )
    
    # Optional arguments with robust defaults matching previous scripts
    parser.add_argument(
        "-d", "--db-output",
        default="factorio_se.db",
        help="The filename of the final SQLite database to create (Default: factorio_se.db)"
    )
    parser.add_argument(
        "--tech-sql",
        default="technologies.sql",
        help="Path to the technologies insertion SQL file (Default: technologies.sql)"
    )
    parser.add_argument(
        "--prereq-sql",
        default="prerequisites.sql",
        help="Path to the prerequisites insertion SQL file (Default: prerequisites.sql)"
    )
    
    return parser.parse_args()

def get_schema_sql():
    """Returns the structural database layout for the Factorio tech tree."""
    return """
    -- Main technology table
    CREATE TABLE IF NOT EXISTS technologies (
        id TEXT PRIMARY KEY,
        display_name TEXT NOT NULL,
        icon_path TEXT,
        energy_cost REAL NOT NULL,
        science_packs TEXT NOT NULL
    );

    -- Graph relationship table 
    CREATE TABLE IF NOT EXISTS prerequisites (
        tech_id TEXT,
        prerequisite_id TEXT,
        PRIMARY KEY (tech_id, prerequisite_id),
        FOREIGN KEY (tech_id) REFERENCES technologies(id) ON DELETE CASCADE,
        FOREIGN KEY (prerequisite_id) REFERENCES technologies(id) ON DELETE CASCADE
    );
    """

def verify_file_exists(file_path):
    """Ensures input injection payloads exist before wiping/starting databases."""
    if not os.path.exists(file_path):
        print(f"[!] Error: Required data file missing: '{file_path}'")
        print("    Make sure to run your data extractor script first.")
        sys.exit(1)

def build_database(db_path, tech_sql_path, prereq_sql_path):
    # 1. Verification checks
    verify_file_exists(tech_sql_path)
    verify_file_exists(prereq_sql_path)

    # 2. Clean out old DB state to guarantee fresh structural loads
    if os.path.exists(db_path):
        print(f"[*] Removing existing database file: {db_path}")
        try:
            os.remove(db_path)
        except OSError as e:
            print(f"[!] Error: Could not delete active file {db_path}. Is it locked by a viewer? \n{e}")
            sys.exit(1)

    print(f"[*] Connecting and initializing brand new: {db_path}")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    try:
        # 3. Create structural schema
        print("[*] Generating table structures...")
        cursor.executescript(get_schema_sql())
        conn.commit()

        # 4. Inject technology rows
        print(f"[*] Executing insertions from: {tech_sql_path}")
        with open(tech_sql_path, 'r', encoding='utf-8') as f:
            cursor.executescript(f.read())
            
        # 5. Inject relationship lines
        print(f"[*] Executing insertions from: {prereq_sql_path}")
        with open(prereq_sql_path, 'r', encoding='utf-8') as f:
            cursor.executescript(f.read())

        conn.commit()
        print(f"[✓] Success! Database built successfully.")

        # 6. Quick debug verification output
        cursor.execute("SELECT COUNT(*) FROM technologies;")
        tech_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM prerequisites;")
        edge_count = cursor.fetchone()[0]
        
        print(f"    -> Compiled {tech_count} technologies.")
        print(f"    -> Interlinked {edge_count} prerequisite edges.")

    except sqlite3.Error as e:
        print(f"[!] SQLite Error encountered during build process:\n{e}")
        conn.rollback()
        sys.exit(1)
    finally:
        conn.close()

if __name__ == "__main__":
    args = setup_cli_arguments()
    build_database(args.db_output, args.tech_sql, args.prereq_sql)
