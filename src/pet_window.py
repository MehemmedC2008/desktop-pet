from pathlib import Path

from PyQt5.QtCore import QPoint, Qt
from PyQt5.QtGui import QMouseEvent, QPixmap
from PyQt5.QtWidgets import QApplication, QLabel, QWidget


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESOURCES_DIR = PROJECT_ROOT / "resources"


class PetWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.drag_offset: QPoint | None = None

        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setCursor(Qt.PointingHandCursor)

        pet = QLabel(self)
        pet.setPixmap(QPixmap(str(RESOURCES_DIR / "pet" / "idle.png")))
        pet.setAttribute(Qt.WA_TranslucentBackground)
        self.resize(pet.sizeHint())

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.LeftButton:
            self.drag_offset = event.globalPos() - self.frameGeometry().topLeft()
            QApplication.setOverrideCursor(Qt.ClosedHandCursor)
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self.drag_offset is not None and event.buttons() & Qt.LeftButton:
            self.move(event.globalPos() - self.drag_offset)
            event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.LeftButton:
            self.drag_offset = None
            QApplication.restoreOverrideCursor()
            event.accept()
