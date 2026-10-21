"""Item search over the store database."""
import sqlite3
def connect():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT, qty INTEGER)")
    return conn
def seed(conn, rows):
    conn.executemany("INSERT INTO items (name, qty) VALUES (?, ?)", rows)
    conn.commit()
def find_items(conn, term):
    """Return the names of items whose name contains the term."""
    query = "SELECT name FROM items WHERE name LIKE ? ORDER BY name"
    # The term is data, not SQL: build the LIKE pattern as a value and
    # bind it as a parameter so quotes in the term are matched literally.
    pattern = f"%{term}%"
    return [row[0] for row in conn.execute(query, (pattern,))]
