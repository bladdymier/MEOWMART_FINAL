from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QComboBox, QLineEdit, QSpinBox

from models import ORDER_STATUSES
from ui.base import DataTable, MainWindow, Page, StatRow, button, confirm, label, peso, warn
from ui.dialogs import CustomerDialog, ProductDialog


class ProductsPage(Page):
    def __init__(self, store, user):
        super().__init__(store, user)
        self.root.addWidget(label("Product catalog", "h1"))
        self.stats = StatRow(["Products", "In stock", "Low or out", "Inventory value"])
        self.root.addWidget(self.stats)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search products")
        self.search.textChanged.connect(lambda t: self.table.filter(t))
        self.table = DataTable(["Product", "Category", "Brand", "Price", "Stock", "Status"])
        self.table.doubleClicked.connect(lambda *_: self.edit())
        self.toolbar(self.search, button("Add product", "", self.add), button("Edit", "ghost", self.edit),
                     button("Delete", "danger", self.delete))
        self.root.addWidget(self.table)

    def refresh(self):
        s = self.store.products.catalog_stats()
        self.stats.set([s["total"], s["ok"], s["low"], "₱{:,.0f}".format(s["value"])])
        self.table.fill([(p.id, [("%s %s" % (p.emoji, p.name)) + (" (%d photos)" % len(p.images) if len(p.images) > 1 else ""),
                                 p.category, p.brand, peso(p.price), p.stock, p.status])
                         for p in self.store.products.all()])
        self.table.filter(self.search.text())

    def add(self):
        if ProductDialog(self, self.store).exec():
            self.message.emit("Product saved.")
            self.refresh()

    def edit(self):
        pid = self.need_selection(self.table, "product")
        if pid is not None and ProductDialog(self, self.store, self.store.products.get(pid)).exec():
            self.message.emit("Product saved.")
            self.refresh()

    def delete(self):
        pid = self.need_selection(self.table, "product")
        if pid is not None and confirm(self, "Delete this product?"):
            self.attempt(lambda: self.store.products.delete(pid), "Product deleted.")


class InventoryPage(Page):
    def __init__(self, store, user):
        super().__init__(store, user)
        self.root.addWidget(label("Inventory", "h1"))
        self.stats = StatRow(["Low stock", "Out of stock", "Total units"])
        self.root.addWidget(self.stats)
        self.table = DataTable(["Product", "Category", "Stock", "Alert at", "Value", "Status"])
        self.qty = QSpinBox()
        self.qty.setRange(1, 100000)
        self.qty.setPrefix("Qty ")
        self.toolbar(label("Restock the selected product:", "mute"), self.qty, button("Restock", "", self.restock), None)
        self.root.addWidget(self.table)

    def refresh(self):
        s = self.store.products.inventory_stats()
        self.stats.set([s["low"], s["out"], s["units"]])
        self.table.fill([(p.id, ["%s %s" % (p.emoji, p.name), p.category, p.stock, p.low_at,
                                 "₱{:,.0f}".format(p.inventory_value), p.status])
                         for p in self.store.products.by_stock()])

    def restock(self):
        pid = self.need_selection(self.table, "product")
        if pid is not None:
            self.attempt(lambda: self.store.products.restock(pid, self.qty.value()), "Restocked.")


class CustomersPage(Page):
    def __init__(self, store, user):
        super().__init__(store, user)
        self.root.addWidget(label("Customers", "h1"))
        self.table = DataTable(["Name", "Username", "Email", "Phone", "Orders"])
        self.table.doubleClicked.connect(lambda *_: self.edit())
        self.toolbar(button("Add customer", "", self.add), button("Edit", "ghost", self.edit),
                     button("Delete", "danger", self.delete), None)
        self.root.addWidget(self.table)

    def refresh(self):
        self.table.fill([(c.id, [c.name, c.username, c.email, c.phone, n]) for c, n in self.store.users.customers()])

    def add(self):
        if CustomerDialog(self, self.store).exec():
            self.message.emit("Customer saved.")
            self.refresh()

    def edit(self):
        uid = self.need_selection(self.table, "customer")
        if uid is not None and CustomerDialog(self, self.store, self.store.users.get(uid)).exec():
            self.message.emit("Customer saved.")
            self.refresh()

    def delete(self):
        uid = self.need_selection(self.table, "customer")
        if uid is not None and confirm(self, "Delete this customer and their orders?"):
            self.attempt(lambda: self.store.users.delete_customer(uid), "Customer deleted.")


class OrdersPage(Page):
    def __init__(self, store, user):
        super().__init__(store, user)
        self.orders = {}
        self.root.addWidget(label("Order records", "h1"))
        self.stats = StatRow(["Orders", "Revenue", "Delivered"])
        self.root.addWidget(self.stats)
        self.table = DataTable(["Order", "Customer", "Items", "Date", "Total", "Status"])
        self.table.itemSelectionChanged.connect(self.show_details)
        self.status = QComboBox()
        self.status.addItems(ORDER_STATUSES)
        self.toolbar(label("Set status of the selected order:", "mute"), self.status, button("Update", "", self.update), None)
        self.root.addWidget(self.table)
        self.details = label("Select an order to see its items.", "mute")
        self.details.setWordWrap(True)
        self.root.addWidget(self.details)

    def refresh(self):
        s = self.store.orders.stats()
        self.stats.set([s["count"], "₱{:,.0f}".format(s["revenue"]), s["delivered"]])
        self.orders = {o.id: o for o in self.store.orders.all()}
        self.table.fill([(o.id, [o.ref, o.customer, o.summary, o.order_date, peso(o.total), o.status])
                         for o in self.orders.values()])
        self.show_details()

    def show_details(self):
        o = self.orders.get(self.table.selected_id())
        if not o:
            self.details.setText("Select an order to see its items.")
            return
        self.status.setCurrentText(o.status)
        self.details.setText("<br>".join("%s %s: %d × %s" % (i.emoji, i.name, i.qty, peso(i.unit_price)) for i in o.items))

    def update(self):
        oid = self.need_selection(self.table, "order")
        if oid is None:
            return
        new = self.status.currentText()
        if new == "Cancelled" and not confirm(self, "Cancel this order and return its stock?"):
            return
        msg = "Order %d cancelled. Stock restored." % oid if new == "Cancelled" else "Order %d is now %s." % (oid, new)
        self.attempt(lambda: self.store.orders.set_status(oid, new), msg)


class EmployeeWindow(MainWindow):
    def build_pages(self):
        self.add_page(ProductsPage(self.store, self.user), "Products")
        self.add_page(InventoryPage(self.store, self.user), "Inventory")
        self.add_page(CustomersPage(self.store, self.user), "Customers")
        self.add_page(OrdersPage(self.store, self.user), "Orders")
        self.add_profile()
