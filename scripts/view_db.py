import sqlite3
import sys

DB_PATH = 'app.db'

def list_tables():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;")
    tables = cursor.fetchall()
    
    print("=" * 60)
    print(" DATABASE TABLES IN app.db")
    print("=" * 60)
    print(f"{'Table Name':<35} {'Row Count':<15}")
    print("-" * 60)
    
    for (t_name,) in tables:
        try:
            cursor.execute(f"SELECT COUNT(*) FROM {t_name};")
            count = cursor.fetchone()[0]
            print(f"{t_name:<35} {count:<15}")
        except Exception:
            print(f"{t_name:<35} {'Error':<15}")
            
    print("=" * 60)
    print("\nTip: To view rows from a specific table, run:")
    print("  python scripts/view_db.py <table_name> [limit]")
    print("Example: python scripts/view_db.py students 10\n")
    conn.close()

def view_table(table_name: str, limit: int = 10):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        cursor.execute(f"PRAGMA table_info({table_name});")
        columns = [col[1] for col in cursor.fetchall()]
        if not columns:
            print(f"Error: Table '{table_name}' does not exist.")
            conn.close()
            return
            
        cursor.execute(f"SELECT * FROM {table_name} LIMIT {limit};")
        rows = cursor.fetchall()
        
        print("=" * 80)
        print(f" TABLE: {table_name} (Showing first {len(rows)} rows)")
        print("=" * 80)
        print(" | ".join(columns[:7]))  # Display first 7 columns for readability
        print("-" * 80)
        
        for row in rows:
            print(" | ".join(str(val) if val is not None else "NULL" for val in row[:7]))
            
        print("=" * 80)
    except Exception as e:
        print(f"Error reading table '{table_name}': {e}")
    finally:
        conn.close()

if __name__ == '__main__':
    if len(sys.argv) > 1:
        tbl = sys.argv[1]
        lim = int(sys.argv[2]) if len(sys.argv) > 2 else 10
        view_table(tbl, lim)
    else:
        list_tables()
