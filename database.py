"""SQLite connection, schema, constraints, and triggers."""
import sqlite3
from contextlib import contextmanager

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    role     TEXT NOT NULL CHECK(role IN ('customer','employee')),
    name     TEXT NOT NULL,
    username TEXT NOT NULL UNIQUE,
    password TEXT NOT NULL,
    email    TEXT NOT NULL DEFAULT '',
    phone    TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS products(
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    category    TEXT NOT NULL,
    brand       TEXT NOT NULL DEFAULT '',
    emoji       TEXT NOT NULL DEFAULT '🐾',
    price       REAL NOT NULL CHECK(price >= 0),
    stock       INTEGER NOT NULL CHECK(stock >= 0),
    low_at      INTEGER NOT NULL DEFAULT 5 CHECK(low_at >= 0),
    unit        TEXT NOT NULL DEFAULT '',
    description TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS product_images(
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    filename   TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS orders(
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    total       REAL NOT NULL,
    status      TEXT NOT NULL DEFAULT 'Pending' CHECK(status IN ('Pending','Delivered','Cancelled')),
    order_date  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS order_items(
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id   INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE RESTRICT,
    qty        INTEGER NOT NULL CHECK(qty > 0),
    unit_price REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS cart(
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    qty        INTEGER NOT NULL CHECK(qty > 0),
    UNIQUE(user_id, product_id)
);
CREATE INDEX IF NOT EXISTS idx_orders_customer ON orders(customer_id);
CREATE INDEX IF NOT EXISTS idx_items_order ON order_items(order_id);

-- Cancelling an order returns its units to stock.
CREATE TRIGGER IF NOT EXISTS trg_cancel_restock
AFTER UPDATE OF status ON orders
WHEN NEW.status = 'Cancelled' AND OLD.status <> 'Cancelled'
BEGIN
    UPDATE products
       SET stock = stock + (SELECT COALESCE(SUM(qty), 0) FROM order_items
                             WHERE order_id = NEW.id AND product_id = products.id)
     WHERE id IN (SELECT product_id FROM order_items WHERE order_id = NEW.id);
END;

-- A cancelled order never reopens.
CREATE TRIGGER IF NOT EXISTS trg_keep_cancelled
BEFORE UPDATE OF status ON orders
WHEN OLD.status = 'Cancelled' AND NEW.status <> 'Cancelled'
BEGIN
    SELECT RAISE(ABORT, 'Cancelled orders stay cancelled.');
END;
"""


class Database:
    """Thin wrapper around one SQLite connection."""

    def __init__(self, path):
        self._conn = sqlite3.connect(str(path))
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.executescript(SCHEMA)

    def query(self, sql, params=()):
        return self._conn.execute(sql, params).fetchall()

    def one(self, sql, params=()):
        return self._conn.execute(sql, params).fetchone()

    def execute(self, sql, params=()):
        with self._conn:
            return self._conn.execute(sql, params)

    @contextmanager
    def transaction(self):
        """Commit on success, roll back on any error."""
        with self._conn:
            yield self._conn

    def data_version(self):
        """Changes whenever another connection (another app window) commits to this file."""
        return self._conn.execute("PRAGMA data_version").fetchone()[0]

    def close(self):
        self._conn.close()
