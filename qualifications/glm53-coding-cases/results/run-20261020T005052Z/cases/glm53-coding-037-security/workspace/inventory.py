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
    # The term is untrusted storefront input, so it must only ever travel
    # as data: bind it as a query parameter instead of splicing it into
    # the SQL text, and neutralize LIKE metacharacters (the escape
    # character itself, %, and _) so the term can only match its literal
    # self and cannot widen the filter to every row.
    escaped = (
        term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    )
    pattern = "%" + escaped + "%"
    query = "SELECT name FROM items WHERE name LIKE ? ESCAPE '\\' ORDER BY name"
    return [row[0] for row in conn.execute(query, (pattern,))]
