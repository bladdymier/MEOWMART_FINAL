"""Store is the single entry point the GUI talks to. It wires the repositories together."""
import json
from pathlib import Path

from database import Database
from models import Product
from repositories import (CartRepository, ImageStore, OrderRepository, ProductRepository, UserRepository)

BASE = Path(__file__).resolve().parent
DB_PATH = BASE / "meowmart.db"
UPLOAD_DIR = BASE / "uploads"

SEED_PRODUCTS = [
    ("Royal Canin Indoor", "Food", "Royal Canin", "🍗", 680, 44, 10, "2kg bag", "Balanced diet for indoor cats"),
    ("Whiskas Wet Food", "Food", "Whiskas", "🥫", 45, 30, 10, "85g pouch", "Tuna in jelly"),
    ("Purina One Adult", "Food", "Purina", "🐟", 520, 2, 5, "1.5kg bag", "Chicken and rice"),
    ("Feather Wand Toy", "Toys", "PetPlay", "🪶", 80, 25, 5, "piece", "Teaser wand with feathers"),
    ("Catnip Ball Set", "Toys", "CatPlay", "🎾", 95, 0, 5, "set", "Catnip filled balls"),
    ("Blast Scratching Post", "Accessories", "ScratchCo", "🗼", 750, 20, 5, "piece", "Sisal scratching post"),
    ("Soft Cleaning Litter Mat", "Hygiene", "LitterPro", "🧹", 1200, 8, 5, "piece", "Litter trapping mat"),
    ("Cat Grooming Brush", "Grooming", "FurSmooth", "🪮", 110, 28, 5, "piece", "Slicker brush"),
    ("Nail Clipper Kit", "Grooming", "ClipIt", "✂️", 150, 35, 5, "kit", "Clipper with file"),
]


class Store:
    def __init__(self, db_path=DB_PATH, upload_dir=UPLOAD_DIR, seed=True):
        self.db = Database(db_path)
        self.images = ImageStore(upload_dir)
        self.users = UserRepository(self.db)
        self.products = ProductRepository(self.db, self.images)
        self.carts = CartRepository(self.db, self.products)
        self.orders = OrderRepository(self.db, self.carts)
        if seed and self.users.count() == 0:
            self.seed_defaults()

    def seed_defaults(self):
        self.users.add("employee", "Admin", "admin", "admin123")
        self.users.add("customer", "Demo Customer", "meow", "meow123")
        for row in SEED_PRODUCTS:
            self.products.save(Product(None, *row))

    def import_json(self, path):
        """Copy users, products, orders and carts from the old Flask data.json. Existing ids are kept."""
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        with self.db.transaction() as c:
            for u in data.get("users", []):
                c.execute("INSERT OR IGNORE INTO users(id,role,name,username,password,email,phone) VALUES(?,?,?,?,?,?,?)",
                          (u["id"], u["role"], u["name"], u["username"], u["password"], u.get("email", ""), u.get("phone", "")))
            for p in data.get("products", []):
                added = c.execute("INSERT OR IGNORE INTO products(id,name,category,brand,emoji,price,stock,low_at,unit,description) "
                          "VALUES(?,?,?,?,?,?,?,?,?,?)",
                          (p["id"], p["name"], p["category"], p.get("brand", ""), p.get("emoji", "🐾"), p["price"],
                           p["stock"], p.get("low_at", 5), p.get("unit", ""), p.get("description", "")))
                pics = p.get("images") or ([p["image"]] if p.get("image") else [])
                for name in (pics if added.rowcount else []):
                    c.execute("INSERT INTO product_images(product_id, filename) VALUES(?,?)", (p["id"], name))
            for o in data.get("orders", []):
                c.execute("INSERT OR IGNORE INTO orders(id,customer_id,total,status,order_date) VALUES(?,?,?,?,?)",
                          (o["id"], o["customer_id"], o["total"], o["status"], o["order_date"]))
            for i in data.get("order_items", []):
                c.execute("INSERT OR IGNORE INTO order_items(id,order_id,product_id,qty,unit_price) VALUES(?,?,?,?,?)",
                          (i["id"], i["order_id"], i["product_id"], i["qty"], i["unit_price"]))
            for k in data.get("cart", []):
                c.execute("INSERT OR IGNORE INTO cart(id,user_id,product_id,qty) VALUES(?,?,?,?)",
                          (k["id"], k["user_id"], k["product_id"], k["qty"]))
