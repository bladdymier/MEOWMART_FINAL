"""MeowMart desktop app. Run: python main.py   (add --import-json data.json to copy the old Flask data)"""
import argparse
import sys

from PyQt6.QtWidgets import QApplication

from store import Store
from theme import STYLESHEET
from ui.auth import LoginWindow
from ui.customer import CustomerWindow
from ui.employee import EmployeeWindow
from ui import motion


class MeowMartApp:
    """Owns the store and swaps between the login window and the main window."""

    def __init__(self, store):
        self.store, self.window = store, None

    def show_login(self):
        win = LoginWindow(self.store)
        win.loggedIn.connect(self.show_main)
        self._swap(win)

    def show_main(self, user):
        win = (EmployeeWindow if user.is_employee else CustomerWindow)(self.store, user)
        win.logout.connect(self.show_login)
        self._swap(win)

    def _swap(self, new):
        old, self.window = self.window, new
        motion.fade_window(new, motion.NORMAL)
        new.show()
        if old:
            old.close()
            old.deleteLater()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--import-json", help="path to the old Flask data.json")
    args = parser.parse_args()
    store = Store(seed=not args.import_json)
    if args.import_json:
        store.import_json(args.import_json)
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLESHEET)
    controller = MeowMartApp(store)
    controller.show_login()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
