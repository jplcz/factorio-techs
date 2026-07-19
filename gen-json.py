import sqlite3
import json

# Connect to your SQLite database
conn = sqlite3.connect('production_tree.db')
cursor = conn.cursor()

query = """
    SELECT 
        t.id, 
        t.display_name, 
        t.energy_cost,
        t.science_packs,
        GROUP_CONCAT(p.prerequisite_id) AS parents
    FROM technologies t
    LEFT JOIN prerequisites p ON t.id = p.tech_id
    GROUP BY t.id;
"""

cursor.execute(query)
rows = cursor.fetchall()

elements = []
for row in rows:
    tech_id, display_name, energy_cost, science_packs, parents = row
    
    # Add Node
    elements.append({
        "data": {
            "id": tech_id,
            "label": display_name,
            "energyCost": energy_cost,
            "packs": json.loads(science_packs)
        }
    })
    
    # Add Edges
    if parents:
        for parent_id in parents.split(','):
            elements.append({
                "data": {
                    "id": f"edge-{parent_id}-{tech_id}",
                    "source": parent_id,
                    "target": tech_id
                }
            })

# Save directly into your frontend's public folder so Vite can access it staticly
with open('data.json', 'w', encoding='utf-8') as f:
    json.dump(elements, f, indent=2)

conn.close()
print("Success! Generated data.json")
