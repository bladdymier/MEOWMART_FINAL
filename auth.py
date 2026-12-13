from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QFrame, QLineEdit, QVBoxLayout, QWidget

from models import StoreError
from theme import PALETTE
from ui import motion
from ui.base import button, label
from ui.decor import CatCard, make_paw_tile, paint_backdrop
from ui.dialogs import SignupDialog


class LoginWindow(QWidget):
    loggedIn = pyqtSignal(object)

    def __init__(self, store):
        super().__init__()
        self.store = store
        self.tile = make_paw_tile()
        self.setWindowTitle("MeowMart")
        self.resize(900, 700)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addStretch(2)
        self.card = CatCard(390)
        box = QVBoxLayout(self.card.inner)
        box.setContentsMargins(26, 24, 26, 24)
        box.setSpacing(6)
        title = label("🐱 MeowMart", "h1")
        title.setStyleSheet("font-size:28px;font-weight:800")
        box.addWidget(title)
        bar = QFrame()                       # the peach line under the title
        bar.setFixedSize(56, 4)
        bar.setStyleSheet("background-color:%s;border-radius:2px" % PALETTE["peach"])
        box.addWidget(bar)
        box.addSpacing(8)
        box.addWidget(label("Cat supplies, one place.", "mute"))
        self.username, self.password = QLineEdit(), QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        for text, field in (("Username", self.username), ("Password", self.password)):
            box.addSpacing(6)
            box.addWidget(label(text, "mute"))
            box.addWidget(field)
            field.returnPressed.connect(self.sign_in)
        self.note = label("", "note")
        self.note.setWordWrap(True)
        box.addWidget(self.note)
        box.addWidget(button("Sign in", "", self.sign_in))
        box.addSpacing(10)
        prompt = label("Don't have an account? <a href='signup' style='color:%s;font-weight:bold;"
                       "text-decoration:none'>Sign up</a>" % PALETTE["acc"], "mute")
        prompt.setAlignment(Qt.AlignmentFlag.AlignCenter)
        prompt.setCursor(Qt.CursorShape.PointingHandCursor)
        prompt.linkActivated.connect(lambda _link: self.sign_up())
        box.addWidget(prompt)
        outer.addWidget(self.card, alignment=Qt.AlignmentFlag.AlignHCenter)
        outer.addStretch(3)

        footer = label("MeowMart · Purr-fect supplies for happy cats 🐾", "mute")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        footer.setStyleSheet("background-color:rgba(11,29,25,204);border-top:1px solid %s;padding:16px" % PALETTE["line"])
        outer.addWidget(footer)

    def paintEvent(self, e):
        paint_backdrop(self, self.tile)

    def showEvent(self, e):
        super().showEvent(e)
        if not getattr(self, "_entered", False):
            self._entered = True
            motion.fade_in(self.card, motion.SLOW)

    def say(self, text, kind="note"):
        self.note.setObjectName(kind)
        self.note.setStyleSheet("")  # re-apply the stylesheet rule for the new object name
        self.note.setText(text)

    def sign_in(self):
        try:
            user = self.store.users.authenticate(self.username.text(), self.password.text())
        except StoreError as e:
            self.say(str(e), "error")
            motion.shake(self.card)
            return
        self.password.clear()
        self.loggedIn.emit(user)

    def sign_up(self):
        dialog = SignupDialog(self, self.store)
        if dialog.exec() and dialog.created:
            self.username.setText(dialog.created.username)
            self.password.clear()
            self.say("Account created. Sign in with your username and password.")
