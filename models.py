"""Domain classes for MeowMart. These hold data and business rules, no SQL and no GUI code."""
from dataclasses import dataclass, field
from typing import ClassVar, Optional

CATEGORIES = ["Food", "Toys", "Accessories", "Hygiene", "Grooming"]
ORDER_STATUSES = ["Pending", "Delivered", "Cancelled"]


class StoreError(Exception):
    """Raised when a business rule fails. The GUI shows the message to the user."""


# ---------- users: one base class, two subclasses ----------
@dataclass
class User:
    ROLE: ClassVar[str] = ""
    id: Optional[int] = None
    name: str = ""
    username: str = ""
    password_hash: str = ""
    email: str = ""
    phone: str = ""

    @property
    def role(self):
        return self.ROLE

    @property
    def is_employee(self):
        return False

    @classmethod
    def from_row(cls, row):
        kind = USER_TYPES[row["role"]]
        return kind(id=row["id"], name=row["name"], username=row["username"],
                    password_hash=row["password"], email=row["email"], phone=row["phone"])


class Customer(User):
    ROLE = "customer"


class Employee(User):
    ROLE = "employee"

    @property
    def is_employee(self):
        return True


USER_TYPES = {Customer.ROLE: Customer, Employee.ROLE: Employee}


# ---------- catalog ----------
@dataclass
class Product:
    id: Optional[int] = None
    name: str = ""
    category: str = "Food"
    brand: str = ""
    emoji: str = "🐾"
    price: float = 0.0
    stock: int = 0
    low_at: int = 5
    unit: str = ""
    description: str = ""
    images: list = field(default_factory=list)

    @property
    def status(self):
        if self.stock <= 0:
            return "Out of Stock"
        return "Low Stock" if self.stock <= self.low_at else "In Stock"

    @property
    def inventory_value(self):
        return self.price * self.stock

    def validate(self):
        if not self.name.strip():
            raise StoreError("Product name is required.")
        if self.price < 0 or self.stock < 0 or self.low_at < 0:
            raise StoreError("Price, stock and alert level cannot be negative.")


# ---------- cart and orders ----------
@dataclass
class CartLine:
    product_id: int
    name: str
    emoji: str
    price: float
    stock: int
    qty: int

    @property
    def subtotal(self):
        return self.qty * self.price


@dataclass
class OrderItem:
    product_id: int
    name: str
    emoji: str
    qty: int
    unit_price: float

    @property
    def subtotal(self):
        return self.qty * self.unit_price


@dataclass
class Order:
    id: int
    customer_id: int
    customer: str
    total: float
    status: str
    order_date: str
    items: list = field(default_factory=list)

    @property
    def ref(self):
        return "#%04d" % self.id

    @property
    def summary(self):
        return " ".join("%s×%d" % (i.emoji, i.qty) for i in self.items)
