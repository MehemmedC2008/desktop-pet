from PyQt5.QtCore import QPoint, QRect, Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QColor, QPainter, QPolygon
from PyQt5.QtWidgets import QApplication, QLineEdit, QWidget


class ChatBox(QWidget):
    chat_closed = pyqtSignal()
    message_sent = pyqtSignal(str)

    def __init__(self) -> None:
        super().__init__()
        self.setWindowFlags(
            Qt.Tool
            | Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(336, 89)
        self.flipped = False

        self.message_input = QLineEdit(self)
        self.message_input.setGeometry(22, 12, 292, 44)
        self.message_input.setPlaceholderText("Enter to send")
        self.message_input.setStyleSheet(
            "QLineEdit { color: #fff7dc;"
            " background: transparent;"
            " border: none; padding: 8px;"
            " font-family: 'Courier New'; font-size: 14px;"
            " font-weight: bold; }"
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
        painter.scale(1.2, 1.2)

        outline = QColor("#3d281b")
        fill = QColor("#6f4a32")

        painter.setPen(Qt.NoPen)
        painter.setBrush(outline)

        painter.drawRect(QRect(18, 0, 244, 56))
        painter.drawRect(QRect(10, 8, 260, 40))
        if self.flipped:
            painter.drawRect(QRect(238, 56, 12, 4))
            painter.drawRect(QRect(254, 60, 8, 4))
            painter.drawRect(QRect(266, 64, 4, 4))
        else:
            painter.drawRect(QRect(30, 56, 12, 4))
            painter.drawRect(QRect(18, 60, 8, 4))
            painter.drawRect(QRect(10, 64, 4, 4))

        painter.setBrush(fill)
        painter.drawRect(QRect(20, 2, 240, 52))
        painter.drawRect(QRect(12, 10, 256, 36))
        if self.flipped:
            painter.drawRect(QRect(240, 54, 8, 4))
            painter.drawRect(QRect(256, 62, 4, 4))
            painter.drawRect(QRect(264, 66, 4, 4))
        else:
            painter.drawRect(QRect(32, 54, 8, 4))
            painter.drawRect(QRect(20, 62, 4, 4))
            painter.drawRect(QRect(12, 66, 4, 4))

        painter.setBrush(outline)
        if self.flipped:
            painter.drawPolygon(
                QPolygon([
                    QPoint(280, 56),
                    QPoint(300, 68),
                    QPoint(272, 52),
                ])
            )
        else:
            painter.drawPolygon(
                QPolygon([
                    QPoint(0, 56),
                    QPoint(-20, 68),
                    QPoint(8, 52),
                ])
            )

        painter.setBrush(fill)
        if self.flipped:
            painter.drawPolygon(
                QPolygon([
                    QPoint(278, 54),
                    QPoint(294, 62),
                    QPoint(270, 50),
                ])
            )
        else:
            painter.drawPolygon(
                QPolygon([
                    QPoint(2, 54),
                    QPoint(-14, 62),
                    QPoint(10, 50),
                ])
            )

        painter.end()

    def position_above(
        self,
        pet_geometry,
        top_right_point=None,
        top_left_point=None,
    ) -> None:
        primary_screen = QApplication.primaryScreen()
        if primary_screen is not None:
            available = primary_screen.availableGeometry()
            if top_right_point is not None:
                right_x = top_right_point.x()
                right_y = top_right_point.y() - self.height()
                if right_x + self.width() <= available.right():
                    self.flipped = False
                    x = right_x
                    y = right_y
                elif top_left_point is not None:
                    self.flipped = True
                    x = top_left_point.x() - self.width()
                    y = top_left_point.y() - self.height()
                else:
                    self.flipped = False
                    x = right_x
                    y = right_y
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
                right_x = top_right_point.x()
                right_y = top_right_point.y() - self.height()
                if top_left_point is not None:
                    self.flipped = True
                    x = top_left_point.x() - self.width()
                    y = top_left_point.y() - self.height()
                else:
                    self.flipped = False
                    x = right_x
                    y = right_y
            else:
                x = pet_geometry.right() - 34
                y = pet_geometry.top() + (pet_geometry.height() // 2) - (self.height() // 2)
            self.move(
                x,
                y,
            )
        self.update()

    def send_message(self) -> None:
        message = self.message_input.text().strip()
        self.message_input.clear()
        if message:
            self.message_sent.emit(message)
