import sys

from PyQt5.QtWidgets import QApplication

from pet_window import PetWindow


def main() -> int:
    app = QApplication(sys.argv)

    window = PetWindow()
    window.show()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
