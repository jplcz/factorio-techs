# Generate SQL database of technology tree

```bash
python3 dump_factorio.py \
  --binary "$HOME/.steam/steam/steamapps/common/Factorio/bin/x64/factorio" \
  --output-dir "$HOME/.factorio/script-output" \
  --tech-sql "factorio_se_nodes.sql" \
  --prereq-sql "factorio_se_edges.sql"
```

# Export database file in sqlite format

```bash
python3 build_db.py \
  -d "production_tree.db" \
  --tech-sql "factorio_se_nodes.sql" \
  --prereq-sql "factorio_se_edges.sql"
```
