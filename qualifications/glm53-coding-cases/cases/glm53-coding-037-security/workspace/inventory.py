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
    query = f"SELECT name FROM items WHERE name LIKE '%{term}%' ORDER BY name"
    return [row[0] for row in conn.execute(query)]
