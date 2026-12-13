from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import QButtonGroup, QFrame, QGridLayout, QHBoxLayout, QScrollArea, QVBoxLayout, QWidget

from models import CATEGORIES
from theme import PALETTE
from ui import motion
from ui.base import DataTable, MainWindow, Page, STATUS_COLORS, button, label, peso
from ui.dialogs import ProductViewDialog


class ProductCard(QFrame):
    """One tile in the shop grid. Click the tile to open the gallery."""
    opened = pyqtSignal(object)
    added = pyqtSignal(int)

    def __init__(self, product, images):
        super().__init__()
        self.product = product
        self.setObjectName("card")
        self.setProperty("clickable", True)
        self.setFixedSize(236, 330)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.lift = motion.HoverLift(self)
        box = QVBoxLayout(self)
        pic = label("")
        pic.setFixedHeight(130)
        pic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if product.images:
            pic.setPixmap(QPixmap(images.path(product.images[0])).scaled(
                208, 130, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        else:
            pic.setText(product.emoji)
            pic.setStyleSheet("font-size:56px")
        box.addWidget(pic)
        name = label("<b>%s</b>" % product.name)
        name.setWordWrap(True)
        box.addWidget(name)
        extra = "  ·  %d photos" % len(product.images) if len(product.images) > 1 else ""
        box.addWidget(label("%s · %s%s" % (product.brand, product.unit, extra), "mute"))
        desc = label(product.description)
        desc.setWordWrap(True)
        desc.setAlignment(Qt.AlignmentFlag.AlignTop)
        box.addWidget(desc, 1)
        row = QHBoxLayout()
        row.addWidget(label(peso(product.price), "price"))
        status = label(product.status)
        status.setStyleSheet("color:%s;font-weight:700" % STATUS_COLORS[product.status])
        row.addWidget(status)
        box.addLayout(row)
        add = button("Out of stock" if product.stock <= 0 else "Add to cart", "", lambda: self.added.emit(product.id))
        add.setEnabled(product.stock > 0)
        box.addWidget(add)

    def enterEvent(self, e):
        super().enterEvent(e)
        self.lift.enter()

    def leaveEvent(self, e):
        super().leaveEvent(e)
        self.lift.leave()

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.opened.emit(self.product)


class ShopPage(Page):
    def __init__(self, store, user):
        super().__init__(store, user)
        self.category, self.cards, self.cols = "", [], 0
        hero = QFrame()
        hero.setObjectName("card")
        h = QHBoxLayout(hero)
        big = label("🐱")
        big.setStyleSheet("font-size:44px")
        h.addWidget(big)
        h.addWidget(label("<b style='font-size:18px'>Everything your cat needs</b><br>"
                          "<span style='color:%s'>Food, toys, grooming and more. Pick your favorites and order in one click.</span>"
                          % PALETTE["mute"]), 1)
        self.root.addWidget(hero)
        self.root.addWidget(label("Cat supplies shop", "h1"))
        chips = QHBoxLayout()
        self.group = QButtonGroup(self)
        for text in ["All"] + CATEGORIES:
            b = button(text, "chip", lambda t=text: self.set_category("" if t == "All" else t))
            b.setCheckable(True)
            b.setChecked(text == "All")
            self.group.addButton(b)
            chips.addWidget(b)
        chips.addStretch()
        self.root.addLayout(chips)
        self.body = QWidget()
        self.grid = QGridLayout(self.body)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.grid.setSpacing(14)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.body)
        self.root.addWidget(scroll, 1)

    def set_category(self, category):
        self.category = category
        self.refresh()
        motion.fade_in(self.body, motion.NORMAL)

    def refresh(self):
        for card in self.cards:
            card.setParent(None)
            card.deleteLater()
        self.cards = [ProductCard(p, self.store.images) for p in self.store.products.all(self.category)]
        for card in self.cards:
            card.opened.connect(self.open_product)
            card.added.connect(self.add)
        self.cols = 0
        self.layout_cards()

    def layout_cards(self):
        cols = max(1, (self.width() - 60) // 250)
        if cols == self.cols:
            return
        self.cols = cols
        while self.grid.count():
            self.grid.takeAt(0)
        for i, card in enumerate(self.cards):
            self.grid.addWidget(card, i // cols, i % cols)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.layout_cards()

    def open_product(self, product):
        dialog = ProductViewDialog(self, product, self.store.images)
        dialog.addRequested.connect(self.add)
        dialog.exec()

    def add(self, pid):
        self.attempt(lambda: self.store.carts.add(self.user.id, pid), "Added to cart.")


class CartPage(Page):
    ordered = pyqtSignal()

    def __init__(self, store, user):
        super().__init__(store, user)
        self.root.addWidget(label("Your cart", "h1"))
        self.table = DataTable(["Product", "Qty", "Price", "Subtotal"])
        self.toolbar(button("−", "ghost", lambda: self.change(-1)), button("+", "ghost", lambda: self.change(1)),
                     button("Remove", "danger", self.remove), None)
        self.root.addWidget(self.table)
        self.total = label("", "price")
        self.empty = label("Your cart is empty. Open the Shop tab to browse.", "mute")
        self.order_btn = button("Place order", "", self.checkout)
        self.toolbar(self.total, None, self.order_btn)
        self.root.addWidget(self.empty)

    def refresh(self):
        lines = self.store.carts.lines(self.user.id)
        self.table.fill([(l.product_id, ["%s %s" % (l.emoji, l.name), l.qty, peso(l.price), peso(l.subtotal)]) for l in lines])
        self.total.setText("Total " + peso(sum(l.subtotal for l in lines)))
        self.order_btn.setEnabled(bool(lines))
        self.empty.setVisible(not lines)

    def change(self, delta):
        pid = self.need_selection(self.table, "cart item")
        if pid is not None:
            self.attempt(lambda: self.store.carts.change_qty(self.user.id, pid, delta))
            self.table.select_id(pid)

    def remove(self):
        pid = self.need_selection(self.table, "cart item")
        if pid is not None:
            self.attempt(lambda: self.store.carts.remove(self.user.id, pid))

    def checkout(self):
        if self.attempt(lambda: self.store.orders.place(self.user.id), "Order placed. An employee will process your order."):
            self.ordered.emit()


class MyOrdersPage(Page):
    def __init__(self, store, user):
        super().__init__(store, user)
        self.root.addWidget(label("My orders", "h1"))
        self.body = QWidget()
        self.col = QVBoxLayout(self.body)
        self.col.setAlignment(Qt.AlignmentFlag.AlignTop)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.body)
        self.root.addWidget(scroll, 1)

    def refresh(self):
        while self.col.count():
            w = self.col.takeAt(0).widget()
            if w:
                w.deleteLater()
        orders = self.store.orders.for_customer(self.user.id)
        if not orders:
            self.col.addWidget(label("No orders yet. Open the Shop tab to start.", "mute"))
        for o in orders:
            card = QFrame()
            card.setObjectName("card")
            box = QVBoxLayout(card)
            head = QHBoxLayout()
            head.addWidget(label("<b>Order %s</b>" % o.ref))
            status = label(o.status)
            status.setStyleSheet("color:%s;font-weight:700" % STATUS_COLORS[o.status])
            head.addWidget(status)
            head.addStretch()
            head.addWidget(label(peso(o.total), "price"))
            box.addLayout(head)
            box.addWidget(label("%s · %d item type(s)" % (o.order_date, len(o.items)), "mute"))
            for i in o.items:
                box.addWidget(label("%s %s × %d" % (i.emoji, i.name, i.qty)))
            self.col.addWidget(card)


class CustomerWindow(MainWindow):
    def build_pages(self):
        self.add_page(ShopPage(self.store, self.user), "Shop")
        self.cart_page = self.add_page(CartPage(self.store, self.user), "Cart")
        self.orders_page = self.add_page(MyOrdersPage(self.store, self.user), "My Orders")
        self.cart_page.ordered.connect(lambda: self.tabs.setCurrentWidget(self.orders_page))
        self.add_profile()

    def after_change(self):
        if hasattr(self, "cart_page"):
            n = self.store.carts.count(self.user.id)
            self.tabs.setTabText(self.tabs.indexOf(self.cart_page), "Cart (%d)" % n if n else "Cart")
