from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QFrame, QLineEdit, QVBoxLayout

from ui.base import Page, button, confirm, label


class ProfilePage(Page):
    live = False  # an automatic reload would erase what the user is typing
    saved = pyqtSignal()
    deleted = pyqtSignal()

    def __init__(self, store, user):
        super().__init__(store, user)
        self.root.addWidget(label("Profile", "h1"))
        card = QFrame()
        card.setObjectName("card")
        card.setMaximumWidth(520)
        box = QVBoxLayout(card)
        self.name, self.email, self.phone, self.password = QLineEdit(), QLineEdit(), QLineEdit(), QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.password.setPlaceholderText("Leave blank to keep")
        for text, field in (("Name", self.name), ("Email", self.email), ("Phone", self.phone), ("New password", self.password)):
            box.addWidget(label(text, "mute"))
            box.addWidget(field)
        box.addWidget(button("Save changes", "", self.save))
        self.root.addWidget(card)

        danger = QFrame()
        danger.setObjectName("danger")
        danger.setMaximumWidth(520)
        box = QVBoxLayout(danger)
        box.addWidget(label("<b>Delete account</b>"))
        box.addWidget(label("This removes your account, your cart, and your orders. You cannot undo this step.", "mute"))
        self.confirm_pw = QLineEdit()
        self.confirm_pw.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirm_pw.setPlaceholderText("Enter your password to confirm")
        box.addWidget(self.confirm_pw)
        box.addWidget(button("Delete my account", "danger", self.delete))
        self.root.addWidget(danger)
        self.root.addStretch()

    def refresh(self):
        u = self.store.users.get(self.user.id)
        if u:
            self.name.setText(u.name)
            self.email.setText(u.email)
            self.phone.setText(u.phone)

    def save(self):
        def go():
            u = self.store.users.update(self.user.id, self.name.text(), self.email.text(),
                                        self.phone.text(), self.password.text())
            self.user.name = u.name
        if self.attempt(go, "Profile saved."):
            self.password.clear()
            self.saved.emit()

    def delete(self):
        if not confirm(self, "Delete your account for good?"):
            return
        if self.attempt(lambda: self.store.users.delete_account(self.user.id, self.confirm_pw.text())):
            self.deleted.emit()
