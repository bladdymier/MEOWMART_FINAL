"""Shared building blocks: table, stat cards, page base class, main window base class."""
from PyQt6.QtCore import QTimer, Qt, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (QAbstractItemView, QApplication, QFrame, QHBoxLayout, QHeaderView, QLabel, QMainWindow,
                             QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QTabWidget,
                             QVBoxLayout, QWidget)

from models import StoreError
from theme import PALETTE
from ui import motion

WATCH_MS = 1000   # how often to look for changes from another window, in milliseconds

STATUS_COLORS = {"In Stock": PALETTE["acc"], "Delivered": PALETTE["acc"],
                 "Low Stock": PALETTE["warn"], "Pending": PALETTE["warn"],
                 "Out of Stock": PALETTE["bad"], "Cancelled": PALETTE["bad"]}


def peso(value):
    return "₱{:,.2f}".format(value)


def confirm(parent, text):
    return QMessageBox.question(parent, "MeowMart", text) == QMessageBox.StandardButton.Yes


def warn(parent, text):
    QMessageBox.warning(parent, "MeowMart", text)


def button(text, kind="", slot=None):
    b = QPushButton(text)
    if kind:
        b.setObjectName(kind)
    if slot:
        b.clicked.connect(lambda *_: slot())
    return b


def label(text, kind=""):
    lab = QLabel(text)
    if kind:
        lab.setObjectName(kind)
    return lab


class StatRow(QWidget):
    def __init__(self, captions):
        super().__init__()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.values = []
        for text in captions:
            card = QFrame()
            card.setObjectName("stat")
            box = QVBoxLayout(card)
            box.addWidget(label(text, "mute"))
            value = label("0", "statValue")
            box.addWidget(value)
            self.values.append(value)
            lay.addWidget(card)

    def set(self, values):
        for lab, v in zip(self.values, values):
            motion.count_up(lab, str(v))


class DataTable(QTableWidget):
    """Read-only table. Each row carries a record id in column 0."""

    def __init__(self, headers):
        super().__init__(0, len(headers))
        self.setHorizontalHeaderLabels(headers)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setAlternatingRowColors(True)
        self.setShowGrid(False)
        self.verticalHeader().setVisible(False)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

    def fill(self, rows):
        """rows is a list of (record_id, [cell, cell, ...])."""
        keep = self.selected_id()
        self.setRowCount(len(rows))
        for r, (rid, cells) in enumerate(rows):
            for c, text in enumerate(cells):
                item = QTableWidgetItem(str(text))
                if c == 0:
                    item.setData(Qt.ItemDataRole.UserRole, rid)
                if str(text) in STATUS_COLORS:
                    item.setForeground(QColor(STATUS_COLORS[str(text)]))
                self.setItem(r, c, item)
        if keep is not None:
            self.select_id(keep)

    def selected_id(self):
        row = self.currentRow()
        item = self.item(row, 0) if row >= 0 else None
        return item.data(Qt.ItemDataRole.UserRole) if item and self.isRowSelected(row) else None

    def isRowSelected(self, row):
        return any(i.row() == row for i in self.selectedItems())

    def select_id(self, rid):
        for r in range(self.rowCount()):
            if self.item(r, 0).data(Qt.ItemDataRole.UserRole) == rid:
                self.selectRow(r)
                return

    def filter(self, text):
        text = text.lower().strip()
        for r in range(self.rowCount()):
            joined = " ".join(self.item(r, c).text() for c in range(self.columnCount())).lower()
            self.setRowHidden(r, text not in joined)


class Page(QWidget):
    """One tab. Subclasses build their widgets in __init__ and reload data in refresh()."""
    message = pyqtSignal(str)
    live = True  # set False on a page where an automatic reload would erase typed text

    def __init__(self, store, user):
        super().__init__()
        self.store, self.user = store, user
        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(24, 12, 24, 16)
        self.root.setSpacing(12)

    def refresh(self):
        pass

    def attempt(self, action, success=""):
        """Run a store action. Show business rule errors in a dialog. Returns True on success."""
        try:
            action()
        except StoreError as e:
            warn(self, str(e))
            return False
        if success:
            self.message.emit(success)
        self.refresh()
        return True

    def need_selection(self, table, what):
        rid = table.selected_id()
        if rid is None:
            warn(self, "Select a %s first." % what)
        return rid

    def toolbar(self, *widgets):
        row = QHBoxLayout()
        for w in widgets:
            row.addWidget(w) if w is not None else row.addStretch()
        self.root.addLayout(row)
        return row


class MainWindow(QMainWindow):
    """Window with tabs. EmployeeWindow and CustomerWindow supply the pages."""
    logout = pyqtSignal()

    def __init__(self, store, user):
        super().__init__()
        self.store, self.user = store, user
        self.setWindowTitle("MeowMart")
        self.resize(1120, 740)
        self.tabs = QTabWidget()
        self.tabs.tabBar().setDrawBase(False)
        self.setCentralWidget(self.tabs)
        self.tabs.setCornerWidget(label("🐱 MeowMart", "brand"), Qt.Corner.TopLeftCorner)
        self.who = label("", "who")
        corner = QWidget()
        lay = QHBoxLayout(corner)
        lay.setContentsMargins(0, 0, 12, 0)
        lay.addWidget(self.who)
        lay.addWidget(button("Sign out", "ghost", self.logout.emit))
        self.tabs.setCornerWidget(corner, Qt.Corner.TopRightCorner)
        self.show_name()
        self.build_pages()
        self.tabs.currentChanged.connect(self.on_tab)
        self.on_tab(0)
        # Live updates: check the database file twice a second for changes made by another window.
        self.seen_version = store.db.data_version()
        self.watcher = QTimer(self)
        self.watcher.setInterval(WATCH_MS)
        self.watcher.timeout.connect(self.check_for_changes)
        self.watcher.start()

    def build_pages(self):
        raise NotImplementedError

    def add_page(self, page, title):
        page.message.connect(self.on_message)
        self.tabs.addTab(page, title)
        return page

    def add_profile(self):
        from ui.profile import ProfilePage
        page = self.add_page(ProfilePage(self.store, self.user), "Profile")
        page.saved.connect(self.show_name)
        page.deleted.connect(self.logout.emit)

    def show_name(self):
        self.who.setText("🐾 " + self.user.name)

    def on_message(self, text):
        self.statusBar().showMessage(text, 5000)
        self.after_change()

    def after_change(self):
        pass

    def check_for_changes(self):
        if QApplication.activeModalWidget():      # a dialog is open, try again on the next tick
            return
        version = self.store.db.data_version()
        if version == self.seen_version:
            return
        self.seen_version = version
        page = self.tabs.currentWidget()
        if page and page.live:
            page.refresh()
            self.statusBar().showMessage("Updated with the latest changes.", 3000)
        self.after_change()

    def on_tab(self, index):
        page = self.tabs.widget(index)
        if page:
            page.refresh()
            motion.fade_in(page, motion.FAST + 40)
        self.after_change()
