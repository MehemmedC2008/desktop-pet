from PyQt5.QtCore import QPoint, QRect, Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QColor, QPainter, QPolygon
from PyQt5.QtWidgets import QApplication, QLineEdit, QWidget


class ChatBox(QWidget):
    chat_closed = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self.setWindowFlags(
            Qt.Tool
            | Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(280, 74)

        self.message_input = QLineEdit(self)
        self.message_input.setGeometry(18, 10, 244, 36)
        self.message_input.setPlaceholderText("Enter to send")
        self.message_input.setStyleSheet(
            "QLineEdit { color: #202020;"
            " background: transparent;"
            " border: none; padding: 8px; }"
        )
        self.message_input.returnPressed.connect(self.send_message)
        self.message_input.textChanged.connect(self.reset_idle_timer)

        self.idle_timer = QTimer(self)
        self.idle_timer.setInterval(10000)
        self.idle_timer.setSingleShot(True)
        self.idle_timer.timeout.connect(self.close_if_empty)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.reset_idle_timer()

    def reset_idle_timer(self) -> None:
        if self.message_input.text().strip():
            self.idle_timer.stop()
            return
        self.idle_timer.start()

    def close_if_empty(self) -> None:
        if not self.message_input.text().strip():
            self.close()

    def closeEvent(self, event) -> None:
        self.idle_timer.stop()
        self.chat_closed.emit()
        super().closeEvent(event)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, False)

        outline = QColor("#2b2b2b")
        fill = QColor("#fff7dc")

        painter.setPen(Qt.NoPen)
        painter.setBrush(outline)

        painter.drawRect(QRect(18, 0, 244, 56))
        painter.drawRect(QRect(10, 8, 260, 40))
        painter.drawRect(QRect(30, 56, 12, 4))
        painter.drawRect(QRect(18, 60, 8, 4))
        painter.drawRect(QRect(10, 64, 4, 4))

        painter.setBrush(fill)
        painter.drawRect(QRect(20, 2, 240, 52))
        painter.drawRect(QRect(12, 10, 256, 36))
        painter.drawRect(QRect(32, 54, 8, 4))
        painter.drawRect(QRect(20, 62, 4, 4))
        painter.drawRect(QRect(12, 66, 4, 4))

        painter.setBrush(outline)
        painter.drawPolygon(
            QPolygon([
                QPoint(0, 56),
                QPoint(-20, 68),
                QPoint(8, 52),
            ])
        )

        painter.setBrush(fill)
        painter.drawPolygon(
            QPolygon([
                QPoint(2, 54),
                QPoint(-14, 62),
                QPoint(10, 50),
            ])
        )

        painter.end()

    def position_above(self, pet_geometry, top_right_point=None) -> None:
        primary_screen = QApplication.primaryScreen()
        if primary_screen is not None:
            available = primary_screen.availableGeometry()
            if top_right_point is not None:
                x = top_right_point.x()
                y = top_right_point.y() - self.height()
            else:
                tail_base_x = pet_geometry.right()
                x = tail_base_x - 34
                y = pet_geometry.top() + (pet_geometry.height() // 2) - (self.height() // 2)
            x = max(
                available.left(),
                min(x, available.right() - self.width()),
            )
            y = max(available.top(), y)
            self.move(x, y)
        else:
            if top_right_point is not None:
                x = top_right_point.x()
                y = top_right_point.y() - self.height()
            else:
                x = pet_geometry.right() - 34
                y = pet_geometry.top() + (pet_geometry.height() // 2) - (self.height() // 2)
            self.move(
                x,
                y,
            )

    def send_message(self) -> None:
        self.message_input.clear()
