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
    """Return the names of items whose name contains the term.

    The term is untrusted storefront input, so it is never interpolated
    into the SQL text: it travels to SQLite as a bound parameter. Any
    LIKE metacharacters it contains (%, _, and the escape character)
    are escaped so the term can only match as literal text rather than
    as pattern syntax.
    """
    escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    query = "SELECT name FROM items WHERE name LIKE ? ESCAPE '\\' ORDER BY name"
    return [row[0] for row in conn.execute(query, (f"%{escaped}%",))]
