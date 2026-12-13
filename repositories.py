"""One repository class per table group. Each class owns its SQL."""
import shutil
import sqlite3
import uuid
from datetime import date
from pathlib import Path

from models import (CartLine, Customer, ORDER_STATUSES, Order, OrderItem, Product,
                    StoreError, USER_TYPES, User)
from security import PasswordHasher

MAX_IMAGES = 8


class Repository:
    def __init__(self, db):
        self.db = db


# ---------- images on disk ----------
class ImageStore:
    OK_EXT = {"png", "jpg", "jpeg", "gif", "webp"}
    MAX_BYTES = 16 * 1024 * 1024

    def __init__(self, folder):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)

    def path(self, name):
        return str(self.folder / name)

    def validate(self, src):
        src = Path(src)
        if src.suffix.lstrip(".").lower() not in self.OK_EXT:
            raise StoreError("Images must be png, jpg, gif, or webp.")
        if src.stat().st_size > self.MAX_BYTES:
            raise StoreError("Image is too large. The limit is 16 MB.")

    def store(self, src):
        self.validate(src)
        name = uuid.uuid4().hex + Path(src).suffix.lower()
        shutil.copy(src, self.folder / name)
        return name

    def delete(self, name):
        try:
            (self.folder / name).unlink()
        except OSError:
            pass


# ---------- users ----------
class UserRepository(Repository):
    def get(self, uid):
        row = self.db.one("SELECT * FROM users WHERE id=?", (uid,))
        return User.from_row(row) if row else None

    def by_username(self, username):
        row = self.db.one("SELECT * FROM users WHERE username=?", (username,))
        return User.from_row(row) if row else None

    def count(self, role=None):
        if role:
            return self.db.one("SELECT COUNT(*) FROM users WHERE role=?", (role,))[0]
        return self.db.one("SELECT COUNT(*) FROM users")[0]

    def authenticate(self, username, password):
        user = self.by_username(username.strip())
        if user and PasswordHasher.verify(user.password_hash, password):
            return user
        raise StoreError("Wrong username or password.")

    def add(self, role, name, username, password, email="", phone=""):
        username = username.strip()
        if not username or not password.strip():
            raise StoreError("Username and password are required.")
        if role not in USER_TYPES:
            raise StoreError("Unknown account type.")
        if role == "employee" and self.count("employee") >= 1:
            raise StoreError("Only one main admin account is allowed.")
        if self.by_username(username):
            raise StoreError("Username is taken.")
        cur = self.db.execute(
            "INSERT INTO users(role,name,username,password,email,phone) VALUES(?,?,?,?,?,?)",
            (role, name.strip() or username, username, PasswordHasher.hash(password), email.strip(), phone.strip()))
        return self.get(cur.lastrowid)

    def update(self, uid, name, email, phone, password="", username=None):
        user = self.get(uid)
        if not user:
            raise StoreError("User not found.")
        username = (username if username is not None else user.username).strip()
        if not username:
            raise StoreError("Username is required.")
        other = self.by_username(username)
        if other and other.id != uid:
            raise StoreError("Username is taken.")
        hashed = PasswordHasher.hash(password) if password else user.password_hash
        self.db.execute("UPDATE users SET name=?, username=?, email=?, phone=?, password=? WHERE id=?",
                        (name.strip() or username, username, email.strip(), phone.strip(), hashed, uid))
        return self.get(uid)

    def delete_account(self, uid, password):
        user = self.get(uid)
        if not user or not PasswordHasher.verify(user.password_hash, password):
            raise StoreError("Wrong password. Account not deleted.")
        if user.is_employee and self.count("employee") <= 1:
            raise StoreError("The main admin account cannot be deleted.")
        self.db.execute("DELETE FROM users WHERE id=?", (uid,))  # orders and cart rows cascade

    def delete_customer(self, uid):
        self.db.execute("DELETE FROM users WHERE id=? AND role='customer'", (uid,))

    def customers(self):
        """Returns (Customer, order count) pairs."""
        rows = self.db.query(
            "SELECT u.*, COUNT(o.id) AS n FROM users u LEFT JOIN orders o ON o.customer_id = u.id "
            "WHERE u.role='customer' GROUP BY u.id ORDER BY u.name")
        return [(Customer.from_row(r), r["n"]) for r in rows]


# ---------- products ----------
class ProductRepository(Repository):
    def __init__(self, db, images):
        super().__init__(db)
        self.images = images

    def _build(self, rows):
        pics = {}
        for r in self.db.query("SELECT product_id, filename FROM product_images ORDER BY id"):
            pics.setdefault(r["product_id"], []).append(r["filename"])
        return [Product(id=r["id"], name=r["name"], category=r["category"], brand=r["brand"],
                        emoji=r["emoji"], price=r["price"], stock=r["stock"], low_at=r["low_at"],
                        unit=r["unit"], description=r["description"], images=pics.get(r["id"], []))
                for r in rows]

    def all(self, category=""):
        if category:
            return self._build(self.db.query("SELECT * FROM products WHERE category=? ORDER BY name", (category,)))
        return self._build(self.db.query("SELECT * FROM products ORDER BY name"))

    def by_stock(self):
        return self._build(self.db.query("SELECT * FROM products ORDER BY stock, category"))

    def get(self, pid):
        found = self._build(self.db.query("SELECT * FROM products WHERE id=?", (pid,)))
        return found[0] if found else None

    def save(self, p, new_paths=(), removed=()):
        p.validate()
        new_paths = list(new_paths)
        for src in new_paths:
            self.images.validate(src)
        vals = (p.name.strip(), p.category, p.brand, p.emoji, p.price, p.stock, p.low_at, p.unit, p.description)
        with self.db.transaction() as c:
            if p.id:
                c.execute("UPDATE products SET name=?, category=?, brand=?, emoji=?, price=?, stock=?, "
                          "low_at=?, unit=?, description=? WHERE id=?", vals + (p.id,))
            else:
                p.id = c.execute("INSERT INTO products(name,category,brand,emoji,price,stock,low_at,unit,description) "
                                 "VALUES(?,?,?,?,?,?,?,?,?)", vals).lastrowid
            for name in removed:
                c.execute("DELETE FROM product_images WHERE product_id=? AND filename=?", (p.id, name))
            count = c.execute("SELECT COUNT(*) FROM product_images WHERE product_id=?", (p.id,)).fetchone()[0]
            for src in new_paths:
                if count >= MAX_IMAGES:
                    break
                c.execute("INSERT INTO product_images(product_id, filename) VALUES(?,?)", (p.id, self.images.store(src)))
                count += 1
        for name in removed:
            self.images.delete(name)
        return p

    def delete(self, pid):
        if self.db.one("SELECT 1 FROM order_items WHERE product_id=?", (pid,)):
            raise StoreError("Product has past orders and stays in the catalog.")
        product = self.get(pid)
        self.db.execute("DELETE FROM products WHERE id=?", (pid,))  # images and cart rows cascade
        for name in (product.images if product else []):
            self.images.delete(name)

    def restock(self, pid, qty):
        if qty <= 0:
            raise StoreError("Restock quantity must be above zero.")
        self.db.execute("UPDATE products SET stock = stock + ? WHERE id=?", (qty, pid))

    def catalog_stats(self):
        r = self.db.one("SELECT COUNT(*) AS total, COALESCE(SUM(stock > low_at), 0) AS ok, "
                        "COALESCE(SUM(stock <= low_at), 0) AS low, COALESCE(SUM(price * stock), 0) AS value FROM products")
        return dict(r)

    def inventory_stats(self):
        r = self.db.one("SELECT COALESCE(SUM(stock > 0 AND stock <= low_at), 0) AS low, "
                        "COALESCE(SUM(stock <= 0), 0) AS out, COALESCE(SUM(stock), 0) AS units FROM products")
        return dict(r)


# ---------- cart ----------
class CartRepository(Repository):
    def __init__(self, db, products):
        super().__init__(db)
        self.products = products

    def lines(self, uid):
        rows = self.db.query(
            "SELECT p.id AS pid, p.name, p.emoji, p.price, p.stock, c.qty FROM cart c "
            "JOIN products p ON p.id = c.product_id WHERE c.user_id=? ORDER BY c.id", (uid,))
        return [CartLine(r["pid"], r["name"], r["emoji"], r["price"], r["stock"], r["qty"]) for r in rows]

    def count(self, uid):
        return self.db.one("SELECT COALESCE(SUM(qty), 0) FROM cart WHERE user_id=?", (uid,))[0]

    def total(self, uid):
        return sum(line.subtotal for line in self.lines(uid))

    def _qty(self, uid, pid):
        row = self.db.one("SELECT qty FROM cart WHERE user_id=? AND product_id=?", (uid, pid))
        return row["qty"] if row else 0

    def add(self, uid, pid):
        product = self.products.get(pid)
        if not product or product.stock <= self._qty(uid, pid):
            raise StoreError("Not enough stock.")
        self.db.execute("INSERT INTO cart(user_id, product_id, qty) VALUES(?,?,1) "
                        "ON CONFLICT(user_id, product_id) DO UPDATE SET qty = qty + 1", (uid, pid))

    def change_qty(self, uid, pid, delta):
        current = self._qty(uid, pid)
        if not current:
            return
        new = current + delta
        if new > self.products.get(pid).stock:
            raise StoreError("Not enough stock.")
        if new <= 0:
            self.remove(uid, pid)
        else:
            self.db.execute("UPDATE cart SET qty=? WHERE user_id=? AND product_id=?", (new, uid, pid))

    def remove(self, uid, pid):
        self.db.execute("DELETE FROM cart WHERE user_id=? AND product_id=?", (uid, pid))


# ---------- orders ----------
class OrderRepository(Repository):
    def __init__(self, db, carts):
        super().__init__(db)
        self.carts = carts

    def place(self, uid):
        lines = self.carts.lines(uid)
        if not lines:
            raise StoreError("Your cart is empty.")
        short = [line.name for line in lines if line.qty > line.stock]
        if short:
            raise StoreError("Not enough stock for " + ", ".join(short) + ".")
        with self.db.transaction() as c:
            oid = c.execute("INSERT INTO orders(customer_id,total,status,order_date) VALUES(?,?,?,?)",
                            (uid, sum(l.subtotal for l in lines), "Pending", date.today().isoformat())).lastrowid
            for l in lines:
                c.execute("INSERT INTO order_items(order_id,product_id,qty,unit_price) VALUES(?,?,?,?)",
                          (oid, l.product_id, l.qty, l.price))
                c.execute("UPDATE products SET stock = stock - ? WHERE id=?", (l.qty, l.product_id))
            c.execute("DELETE FROM cart WHERE user_id=?", (uid,))
        return oid

    def _load(self, where="", params=()):
        rows = self.db.query("SELECT o.*, u.name AS customer FROM orders o JOIN users u ON u.id = o.customer_id "
                             + where + " ORDER BY o.id DESC", params)
        if not rows:
            return []
        ids = [r["id"] for r in rows]
        items = {}
        for r in self.db.query("SELECT oi.*, p.name, p.emoji FROM order_items oi JOIN products p ON p.id = oi.product_id "
                               "WHERE oi.order_id IN (%s) ORDER BY oi.id" % ",".join("?" * len(ids)), ids):
            items.setdefault(r["order_id"], []).append(
                OrderItem(r["product_id"], r["name"], r["emoji"], r["qty"], r["unit_price"]))
        return [Order(r["id"], r["customer_id"], r["customer"], r["total"], r["status"], r["order_date"],
                      items.get(r["id"], [])) for r in rows]

    def all(self):
        return self._load()

    def for_customer(self, uid):
        return self._load("WHERE o.customer_id=?", (uid,))

    def set_status(self, oid, new):
        if new not in ORDER_STATUSES:
            raise StoreError("Unknown status.")
        if not self.db.one("SELECT 1 FROM orders WHERE id=?", (oid,)):
            raise StoreError("Order not found.")
        try:
            self.db.execute("UPDATE orders SET status=? WHERE id=?", (new, oid))  # triggers guard the rules
        except sqlite3.IntegrityError as e:
            raise StoreError(str(e)) from e

    def stats(self):
        r = self.db.one("SELECT COUNT(*) AS count, "
                        "COALESCE(SUM(CASE WHEN status <> 'Cancelled' THEN total END), 0) AS revenue, "
                        "COALESCE(SUM(status = 'Delivered'), 0) AS delivered FROM orders")
        return dict(r)
