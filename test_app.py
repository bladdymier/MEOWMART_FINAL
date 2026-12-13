"""Test cases for the MeowMart desktop app. Run: python test_app.py"""
import hashlib
import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from models import Product, StoreError
from security import PasswordHasher
from store import Store


_APP = []


def qapp():
    """Keep one QApplication alive for the whole run."""
    from PyQt6.QtWidgets import QApplication
    from theme import STYLESHEET
    from ui import motion
    motion.ENABLED = False
    if not _APP:
        _APP.append(QApplication.instance() or QApplication([]))
        _APP[0].setStyleSheet(STYLESHEET)
    return _APP[0]


def fresh():
    return Store(":memory:", tempfile.mkdtemp())


class StoreCase(unittest.TestCase):
    def setUp(self):
        self.s = fresh()
        self.cust = self.s.users.authenticate("meow", "meow123")

    def stock(self, pid):
        return self.s.products.get(pid).stock

    def buy(self, pid, n=1):
        for _ in range(n):
            self.s.carts.add(self.cust.id, pid)
        return self.s.orders.place(self.cust.id)


class NormalCases(StoreCase):
    def test_T01_employee_signs_in(self):
        self.assertTrue(self.s.users.authenticate("admin", "admin123").is_employee)

    def test_T02_customer_sees_products(self):
        self.assertFalse(self.cust.is_employee)
        self.assertIn("Royal Canin Indoor", [p.name for p in self.s.products.all()])

    def test_T03_same_item_twice(self):
        self.s.carts.add(self.cust.id, 1)
        self.s.carts.add(self.cust.id, 1)
        line = self.s.carts.lines(self.cust.id)[0]
        self.assertEqual((line.qty, self.s.carts.total(self.cust.id)), (2, 1360))

    def test_T04_checkout(self):
        self.buy(1, 2)
        order = self.s.orders.all()[0]
        self.assertEqual((len(self.s.orders.all()), order.status, self.stock(1)), (1, "Pending", 42))
        self.assertEqual(self.s.carts.lines(self.cust.id), [])

    def test_T05_employee_views_order(self):
        self.buy(1, 2)
        order = self.s.orders.all()[0]
        self.assertEqual((order.customer, order.ref), ("Demo Customer", "#0001"))

    def test_T06_set_delivered(self):
        oid = self.buy(1)
        self.s.orders.set_status(oid, "Delivered")
        self.assertEqual(self.s.orders.all()[0].status, "Delivered")

    def test_T07_cancel_restores_stock(self):
        oid = self.buy(1, 2)
        self.s.orders.set_status(oid, "Cancelled")
        self.assertEqual(self.stock(1), 44)

    def test_T08_restock(self):
        self.s.products.restock(3, 10)
        self.assertEqual(self.stock(3), 12)


class BoundaryCases(StoreCase):
    def test_T09_second_unit_of_stock_one(self):
        p = self.s.products.save(Product(name="Edge", price=10, stock=1))
        self.s.carts.add(self.cust.id, p.id)
        with self.assertRaisesRegex(StoreError, "Not enough stock"):
            self.s.carts.add(self.cust.id, p.id)
        self.assertEqual(self.s.carts.lines(self.cust.id)[0].qty, 1)

    def test_T10_status_thresholds(self):
        got = [Product(stock=n, low_at=5).status for n in (0, 5, 6)]
        self.assertEqual(got, ["Out of Stock", "Low Stock", "In Stock"])

    def test_T11_password_lengths(self):
        with self.assertRaisesRegex(StoreError, "are required"):
            self.s.users.add("customer", "N", "u3", "   ")
        self.assertEqual(self.s.users.add("customer", "N", "u4", "a").username, "u4")


class InvalidCases(StoreCase):
    def test_T12_wrong_password(self):
        with self.assertRaisesRegex(StoreError, "Wrong username"):
            self.s.users.authenticate("admin", "wrong")

    def test_T13_empty_checkout(self):
        with self.assertRaisesRegex(StoreError, "cart is empty"):
            self.s.orders.place(self.cust.id)
        self.assertEqual(self.s.orders.all(), [])

    def test_T14_taken_username(self):
        with self.assertRaisesRegex(StoreError, "Username is taken"):
            self.s.users.add("customer", "N", "meow", "1234")

    def test_T15_customer_window_has_no_employee_tabs(self):
        from ui.customer import CustomerWindow
        qapp()
        win = CustomerWindow(self.s, self.cust)
        tabs = [win.tabs.tabText(i) for i in range(win.tabs.count())]
        self.assertNotIn("Products", tabs)
        self.assertEqual(tabs[0], "Shop")

    def test_T16_out_of_stock_product(self):
        with self.assertRaisesRegex(StoreError, "Not enough stock"):
            self.s.carts.add(self.cust.id, 5)
        self.assertEqual(self.s.carts.lines(self.cust.id), [])

    def test_T17_reopen_cancelled_order(self):
        oid = self.buy(1)
        self.s.orders.set_status(oid, "Cancelled")
        with self.assertRaisesRegex(StoreError, "stay cancelled"):
            self.s.orders.set_status(oid, "Pending")
        self.assertEqual(self.s.orders.all()[0].status, "Cancelled")

    def test_T18_delete_product_with_orders(self):
        self.buy(1)
        with self.assertRaisesRegex(StoreError, "past orders"):
            self.s.products.delete(1)
        self.assertIsNotNone(self.s.products.get(1))


class LiveUpdateCase(unittest.TestCase):
    def test_T23_second_window_sees_changes(self):
        path = os.path.join(tempfile.mkdtemp(), "shared.db")
        a, b = Store(path, tempfile.mkdtemp()), Store(path, tempfile.mkdtemp())
        before = a.db.data_version()
        self.assertEqual(a.db.data_version(), before)       # nothing changed yet
        b.products.restock(1, 5)                            # the other window writes
        self.assertNotEqual(a.db.data_version(), before)    # this window notices
        self.assertEqual(a.products.get(1).stock, 49)


class ExtraCases(StoreCase):
    def test_T19_old_flask_hash_still_works(self):
        salt, n = "abc123", 32768
        digest = hashlib.scrypt(b"secret", salt=salt.encode(), n=n, r=8, p=1, maxmem=132 * n * 8).hex()
        stored = "scrypt:%d:8:1$%s$%s" % (n, salt, digest)
        self.assertTrue(PasswordHasher.verify(stored, "secret"))
        self.assertFalse(PasswordHasher.verify(stored, "other"))

    def test_T20_account_delete_removes_orders(self):
        self.buy(1)
        self.s.users.delete_account(self.cust.id, "meow123")
        self.assertEqual(self.s.orders.all(), [])

    def test_T21_main_admin_cannot_be_deleted(self):
        admin = self.s.users.authenticate("admin", "admin123")
        with self.assertRaisesRegex(StoreError, "main admin"):
            self.s.users.delete_account(admin.id, "admin123")

    def test_T24_only_one_admin_exists(self):
        with self.assertRaisesRegex(StoreError, "Only one main admin"):
            self.s.users.add("employee", "Second", "second", "pw123")
        self.assertEqual(self.s.users.count("employee"), 1)

    def test_T25_signup_dialog_creates_customers_only(self):
        from ui.dialogs import SignupDialog
        qapp()
        d = SignupDialog(None, self.s)
        d.username.setText("newbie"); d.password.setText("pw1")
        d.commit()
        self.assertEqual(d.created.role, "customer")
        self.assertFalse(hasattr(d, "role"))

    def test_T22_every_window_loads(self):
        from ui.auth import LoginWindow
        from ui.employee import EmployeeWindow
        from ui.customer import CustomerWindow
        qapp()
        self.buy(1)
        LoginWindow(self.s)
        for win in (EmployeeWindow(self.s, self.s.users.authenticate("admin", "admin123")),
                    CustomerWindow(self.s, self.cust)):
            for i in range(win.tabs.count()):
                win.tabs.setCurrentIndex(i)


if __name__ == "__main__":
    unittest.main(verbosity=2)
