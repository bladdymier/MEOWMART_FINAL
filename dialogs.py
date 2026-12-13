"""Modal dialogs. FormDialog is the base class; each subclass saves its own data in commit()."""
from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFileDialog, QFormLayout,
                             QHBoxLayout, QLineEdit, QListWidget, QListWidgetItem, QSpinBox, QVBoxLayout, QWidget,
                             QAbstractItemView)

from models import CATEGORIES, Product, StoreError
from repositories import MAX_IMAGES
from ui import motion
from ui.base import button, label, peso, warn


class FormDialog(QDialog):
    def __init__(self, parent, title):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(440)
        self.root = QVBoxLayout(self)
        self.form = QFormLayout()
        self.root.addLayout(self.form)

    def showEvent(self, e):
        super().showEvent(e)
        if not getattr(self, "_opened", False):
            self._opened = True
            motion.fade_window(self, motion.FAST)

    def finish(self):
        box = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        box.accepted.connect(self.try_accept)
        box.rejected.connect(self.reject)
        self.root.addWidget(box)

    def try_accept(self):
        try:
            self.commit()
        except StoreError as e:
            warn(self, str(e))
            return
        self.accept()

    def commit(self):
        raise NotImplementedError


def password_field(placeholder=""):
    f = QLineEdit()
    f.setEchoMode(QLineEdit.EchoMode.Password)
    f.setPlaceholderText(placeholder)
    return f


class SignupDialog(FormDialog):
    def __init__(self, parent, store):
        super().__init__(parent, "Sign up")
        self.store, self.created = store, None
        self.name, self.email, self.phone, self.username = QLineEdit(), QLineEdit(), QLineEdit(), QLineEdit()
        self.password = password_field()
        for text, w in (("Name (optional)", self.name), ("Email (optional)", self.email),
                        ("Phone (optional)", self.phone), ("Username", self.username), ("Password", self.password)):
            self.form.addRow(text, w)
        self.finish()

    def commit(self):
        self.created = self.store.users.add("customer", self.name.text(), self.username.text(),
                                            self.password.text(), self.email.text(), self.phone.text())


class CustomerDialog(FormDialog):
    def __init__(self, parent, store, customer=None):
        super().__init__(parent, "Edit customer" if customer else "Add customer")
        self.store, self.customer = store, customer
        self.name = QLineEdit(customer.name if customer else "")
        self.username = QLineEdit(customer.username if customer else "")
        self.email = QLineEdit(customer.email if customer else "")
        self.phone = QLineEdit(customer.phone if customer else "")
        self.password = password_field("New password (optional)" if customer else "Password")
        for text, w in (("Name", self.name), ("Username", self.username), ("Email", self.email),
                        ("Phone", self.phone), ("Password", self.password)):
            self.form.addRow(text, w)
        self.finish()

    def commit(self):
        if self.customer:
            self.store.users.update(self.customer.id, self.name.text(), self.email.text(), self.phone.text(),
                                    self.password.text(), self.username.text())
        else:
            self.store.users.add("customer", self.name.text(), self.username.text(), self.password.text(),
                                 self.email.text(), self.phone.text())


class ProductDialog(FormDialog):
    def __init__(self, parent, store, product=None):
        super().__init__(parent, "Edit product" if product else "Add product")
        self.store = store
        self.product = product or Product()
        p = self.product
        self.name, self.brand, self.emoji = QLineEdit(p.name), QLineEdit(p.brand), QLineEdit(p.emoji)
        self.unit, self.description = QLineEdit(p.unit), QLineEdit(p.description)
        self.category = QComboBox()
        self.category.addItems(CATEGORIES)
        self.category.setCurrentText(p.category)
        self.price = QDoubleSpinBox()
        self.price.setRange(0, 10_000_000)
        self.price.setDecimals(2)
        self.price.setPrefix("₱")
        self.price.setValue(p.price)
        self.stock, self.low_at = QSpinBox(), QSpinBox()
        for spin, value in ((self.stock, p.stock), (self.low_at, p.low_at)):
            spin.setRange(0, 1_000_000)
            spin.setValue(value)
        for text, w in (("Name", self.name), ("Category", self.category), ("Brand", self.brand), ("Emoji", self.emoji),
                        ("Price", self.price), ("Stock", self.stock), ("Low stock at", self.low_at),
                        ("Unit", self.unit), ("Description", self.description)):
            self.form.addRow(text, w)

        self.images = QListWidget()
        self.images.setViewMode(QListWidget.ViewMode.IconMode)
        self.images.setIconSize(QSize(64, 64))
        self.images.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.images.setMovement(QListWidget.Movement.Static)
        self.images.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.images.setFixedHeight(104)
        for name in p.images:
            self.add_thumb(store.images.path(name), name, is_new=False)
        row = QHBoxLayout()
        row.addWidget(button("Add images", "ghost", self.pick_images))
        row.addWidget(button("Remove selected", "ghost", self.remove_selected))
        row.addWidget(label("Up to %d" % MAX_IMAGES, "mute"))
        row.addStretch()
        holder = QWidget()
        col = QVBoxLayout(holder)
        col.setContentsMargins(0, 0, 0, 0)
        col.addWidget(self.images)
        col.addLayout(row)
        self.form.addRow("Images", holder)
        self.finish()

    def add_thumb(self, path, name, is_new):
        item = QListWidgetItem(QIcon(QPixmap(path)), "")
        item.setData(Qt.ItemDataRole.UserRole, (path, name, is_new))
        self.images.addItem(item)

    def pick_images(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Choose images", "", "Images (*.png *.jpg *.jpeg *.gif *.webp)")
        for path in paths:
            if self.images.count() >= MAX_IMAGES:
                warn(self, "A product holds up to %d images." % MAX_IMAGES)
                break
            try:
                self.store.images.validate(path)
            except StoreError as e:
                warn(self, str(e))
                continue
            self.add_thumb(path, "", is_new=True)

    def remove_selected(self):
        for item in self.images.selectedItems():
            self.images.takeItem(self.images.row(item))

    def commit(self):
        p = self.product
        p.name, p.brand, p.emoji = self.name.text(), self.brand.text(), self.emoji.text() or "🐾"
        p.unit, p.description, p.category = self.unit.text(), self.description.text(), self.category.currentText()
        p.price, p.stock, p.low_at = self.price.value(), self.stock.value(), self.low_at.value()
        entries = [self.images.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.images.count())]
        kept = {name for _, name, is_new in entries if not is_new}
        removed = [name for name in p.images if name not in kept]
        new_paths = [path for path, _, is_new in entries if is_new]
        self.store.products.save(p, new_paths, removed)


class ProductViewDialog(QDialog):
    """Image gallery with an add to cart button."""
    addRequested = pyqtSignal(int)

    def __init__(self, parent, product, images):
        super().__init__(parent)
        self.product, self.paths, self.idx = product, [images.path(n) for n in product.images], 0
        self.setWindowTitle(product.name)
        self.setMinimumWidth(520)
        lay = QVBoxLayout(self)
        self.view = label("")
        self.view.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.view.setFixedHeight(340)
        if not self.paths:
            self.view.setText(product.emoji)
            self.view.setStyleSheet("font-size:110px")
        lay.addWidget(self.view)
        nav = QHBoxLayout()
        self.prev, self.next = button("‹", "ghost", lambda: self.go(-1)), button("›", "ghost", lambda: self.go(1))
        self.count = label("", "mute")
        self.count.setAlignment(Qt.AlignmentFlag.AlignCenter)
        nav.addWidget(self.prev)
        nav.addWidget(self.count, 1)
        nav.addWidget(self.next)
        lay.addLayout(nav)
        for w in (self.prev, self.next, self.count):
            w.setVisible(len(self.paths) > 1)
        head = QHBoxLayout()
        head.addWidget(label("<b style='font-size:18px'>%s</b>" % product.name), 1)
        head.addWidget(label(peso(product.price), "price"))
        lay.addLayout(head)
        desc = label(product.description)
        desc.setWordWrap(True)
        lay.addWidget(desc)
        add = button("Out of stock" if product.stock <= 0 else "Add to cart", "", self.add)
        add.setEnabled(product.stock > 0)
        lay.addWidget(add)
        self.show_image()

    def showEvent(self, e):
        super().showEvent(e)
        if not getattr(self, "_opened", False):
            self._opened = True
            motion.fade_window(self, motion.FAST)

    def go(self, step):
        self.idx = (self.idx + step) % len(self.paths)
        self.show_image()
        motion.fade_in(self.view, motion.FAST)

    def show_image(self):
        if self.paths:
            pix = QPixmap(self.paths[self.idx]).scaled(480, 330, Qt.AspectRatioMode.KeepAspectRatio,
                                                      Qt.TransformationMode.SmoothTransformation)
            self.view.setPixmap(pix)
            self.count.setText("%d / %d" % (self.idx + 1, len(self.paths)))

    def add(self):
        self.addRequested.emit(self.product.id)
        self.accept()

    def keyPressEvent(self, e):
        if self.paths and len(self.paths) > 1 and e.key() in (Qt.Key.Key_Left, Qt.Key.Key_Right):
            self.go(-1 if e.key() == Qt.Key.Key_Left else 1)
        else:
            super().keyPressEvent(e)
