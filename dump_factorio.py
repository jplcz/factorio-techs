import os
import json
import subprocess
import sys
import argparse

def setup_cli_arguments():
    """Sets up standard command-line flags and positional arguments."""
    parser = argparse.ArgumentParser(
        description="Launch Factorio to dump game mod data and convert it into raw SQL files."
    )
    
    # Required Arguments
    parser.add_argument(
        "-b", "--binary",
        required=True,
        help="Path to the executable factorio binary (e.g., bin/x64/factorio)"
    )
    
    # Optional Arguments
    parser.add_argument(
        "-o", "--output-dir",
        default=os.path.expandvars(r"%APPDATA%\Factorio\script-output") if sys.platform == "win32" else os.path.expanduser("~/.factorio/script-output"),
        help="Path to your Factorio script-output directory (Defaults to standard system install locations)"
    )
    parser.add_argument(
        "--tech-sql",
        default="technologies.sql",
        help="Output filename for the technologies SQL insertions (Default: technologies.sql)"
    )
    parser.add_argument(
        "--prereq-sql",
        default="prerequisites.sql",
        help="Output filename for the prerequisite edge SQL insertions (Default: prerequisites.sql)"
    )
    
    return parser.parse_args()

def launch_factorio_dump(binary_path):
    """Launches Factorio headless to dump data.raw to a JSON file."""
    print(f"[*] Launching Factorio via: {binary_path}")
    if not os.path.exists(binary_path):
        print(f"[!] Error: Factorio binary not found at path: {binary_path}")
        sys.exit(1)

    try:
        # Running with --dump-data generates data-raw-dump.json
        subprocess.run(
            [binary_path, "--dump-data"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=True
        )
        print("[*] Factorio successfully generated data dump.")
    except subprocess.CalledProcessError as e:
        print(f"[!] Factorio crashed during dump execution:\n{e.stderr}")
        sys.exit(1)

def escape_sql_string(val):
    """Escapes strings safely for raw SQL insertion statements."""
    if val is None:
        return "NULL"
    escaped = str(val).replace("'", "''")
    return f"'{escaped}'"

def parse_json_to_sql_files(output_dir, tech_sql_path, prereq_sql_path):
    """Parses the dumped data-raw-dump.json file into direct SQL files."""
    json_path = os.path.join(output_dir, "data-raw-dump.json")
    
    print(f"[*] Locating dump file at: {json_path}")
    if not os.path.exists(json_path):
        print(f"[!] Error: Could not find 'data-raw-dump.json' in: {output_dir}")
        sys.exit(1)

    print("[*] Reading and parsing massive JSON dump...")
    with open(json_path, 'r', encoding='utf-8') as f:
        data_raw = json.load(f)

    tech_data = data_raw.get("technology", {})
    print(f"[*] Found {len(tech_data)} total technologies. Generating SQL payloads...")

    with open(tech_sql_path, 'w', encoding='utf-8') as f_tech, \
         open(prereq_sql_path, 'w', encoding='utf-8') as f_prereq:

        f_tech.write("BEGIN TRANSACTION;\n")
        f_prereq.write("BEGIN TRANSACTION;\n")

        for tech_id, proto in tech_data.items():
            # 1. Clean Display Name
            display_name = proto.get("localised_name", tech_id)
            if isinstance(display_name, list) and len(display_name) > 0:
                display_name = display_name[0]

            # 2. Extract Science Requirements
            unit = proto.get("unit", {})
            ingredients = unit.get("ingredients", [])
            packs = [item[0] if isinstance(item, list) else item.get("name") for item in ingredients]
            
            energy_cost = unit.get("time", 60)
            
            # 3. Handle Icons pathing
            icon = proto.get("icon") or (proto.get("icons")[0].get("icon") if proto.get("icons") else None)

            # 4. Generate Tech SQL Insert statement
            tech_stmt = (
                f"INSERT OR REPLACE INTO technologies (id, display_name, icon_path, energy_cost, science_packs) "
                f"VALUES ({escape_sql_string(tech_id)}, {escape_sql_string(display_name)}, "
                f"{escape_sql_string(icon)}, {float(energy_cost)}, {escape_sql_string(json.dumps(packs))});\n"
            )
            f_tech.write(tech_stmt)

            # 5. Generate Prerequisites Edges SQL Insert statements
            prereqs = proto.get("prerequisites", [])
            for req in prereqs:
                prereq_stmt = (
                    f"INSERT OR REPLACE INTO prerequisites (tech_id, prerequisite_id) "
                    f"VALUES ({escape_sql_string(tech_id)}, {escape_sql_string(req)});\n"
                )
                f_prereq.write(prereq_stmt)

        f_tech.write("COMMIT;\n")
        f_prereq.write("COMMIT;\n")

    print(f"[✓] Success! Generated raw SQL files:")
    print(f"    -> {tech_sql_path}")
    print(f"    -> {prereq_sql_path}")

if __name__ == "__main__":
    args = setup_cli_arguments()
    
    launch_factorio_dump(args.binary)
    parse_json_to_sql_files(args.output_dir, args.tech_sql, args.prereq_sql)
