
import sqlite3
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent

DATABASE_PATH = PROJECT_ROOT / "warehouse" / "crm_warehouse.db"
SQL_PATH = PROJECT_ROOT / "sql" / "analytics.sql"

connection = sqlite3.connect(DATABASE_PATH)

sql_content = SQL_PATH.read_text(encoding="utf-8")

queries = [
    query.strip()
    for query in sql_content.split(";")
    if query.strip()
]

for index, query in enumerate(queries, start=1):

    print("\n" + "=" * 60)
    print(f"QUERY {index} RESULTS")
    print("=" * 60)

    try:
        result = pd.read_sql_query(query, connection)
        print(result.to_string(index=False))

    except Exception as error:
        print("ERROR:", error)

connection.close()
