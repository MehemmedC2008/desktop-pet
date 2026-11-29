import html

from PyQt5.QtCore import QPoint, QRect, Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QColor, QPainter, QPolygon
from PyQt5.QtWidgets import QApplication, QLineEdit, QTextBrowser, QWidget


class ChatBox(QWidget):
    chat_closed = pyqtSignal()
    message_sent = pyqtSignal(str)
    size_changed = pyqtSignal()

    WIDTH = 336
    BASE_HEIGHT = 93

    def __init__(self) -> None:
        super().__init__()
        self.setWindowFlags(
            Qt.Tool
            | Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedWidth(self.WIDTH)
        self.setFixedHeight(self.BASE_HEIGHT)
        self.flipped = False
        self.request_pending = False
        self.latest_prompt = ""
        self.latest_response = ""

        self.response_view = QTextBrowser(self)
        self.response_view.setGeometry(22, 8, 292, 20)
        self.response_view.setStyleSheet(
            "QTextBrowser { color: #fff7dc;"
            " background: transparent;"
            " border: none; padding: 4px;"
            " font-family: 'Courier New'; font-size: 12px;"
            " font-weight: bold; }"
        )
        self.response_view.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.response_view.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.response_view.document().setDocumentMargin(0)
        self.response_view.hide()
        self.message_input = QLineEdit(self)
        self.message_input.setGeometry(22, 16, 292, 44)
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
        if self.request_pending or self.message_input.text().strip():
            self.idle_timer.stop()
            return
        self.idle_timer.start()

    def close_if_empty(self) -> None:
        if not self.request_pending and not self.message_input.text().strip():
            self.close()

    def set_request_pending(self, pending: bool) -> None:
        self.request_pending = pending
        self.message_input.setEnabled(not pending)
        if pending:
            self.idle_timer.stop()
        else:
            self.reset_idle_timer()

    def set_response_text(self, text: str) -> None:
        self.latest_response = text
        self.update_conversation_layout()
        self.set_request_pending(False)

    def set_prompt_text(self, text: str) -> None:
        self.latest_prompt = text
        self.latest_response = ""
        self.update_conversation_layout()

    def clear_conversation(self) -> None:
        self.latest_prompt = ""
        self.latest_response = ""
        self.update_conversation_layout()

    def set_status_text(self, text: str) -> None:
        self.latest_response = text
        self.update_conversation_layout()

    def update_conversation_layout(self) -> None:
        old_height = self.height()
        transcript = []
        if self.latest_prompt:
            prompt = html.escape(self.latest_prompt).replace("\n", "<br>")
            transcript.append(f'<p align="right"><b>You:</b> {prompt}</p>')
        if self.latest_response:
            response = html.escape(self.latest_response).replace("\n", "<br>")
            transcript.append(f'<p align="left"><b>Pet:</b> {response}</p>')

        if transcript:
            self.response_view.setHtml("".join(transcript))
            self.response_view.setGeometry(22, 8, 292, 20)
            self.response_view.show()
            self.response_view.document().setTextWidth(
                self.response_view.viewport().width()
            )
            text_height = int(self.response_view.document().size().height()) + 12
            screen = QApplication.primaryScreen()
            if screen is None:
                max_height = self.BASE_HEIGHT * 4
            else:
                max_height = max(
                    self.BASE_HEIGHT,
                    screen.availableGeometry().height() // 2,
                )
            content_height = min(
                max(30, text_height),
                max_height - self.BASE_HEIGHT,
            )
            self.response_view.setGeometry(22, 8, 292, content_height)
            self.message_input.setGeometry(
                22,
                16 + content_height,
                292,
                44,
            )
            self.setFixedHeight(self.BASE_HEIGHT + content_height)
            self.response_view.verticalScrollBar().setValue(
                self.response_view.verticalScrollBar().maximum()
            )
        else:
            self.response_view.clear()
            self.response_view.hide()
            self.message_input.setGeometry(22, 16, 292, 44)
            self.setFixedHeight(self.BASE_HEIGHT)

        self.update()
        if self.height() != old_height:
            self.size_changed.emit()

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

        body_height = max(56, int((self.height() - 7) / 1.2 - 12))
        painter.drawRect(QRect(18, 0, 244, body_height))
        painter.drawRect(QRect(10, 8, 260, body_height - 16))
        if self.flipped:
            painter.drawRect(QRect(238, body_height, 12, 4))
            painter.drawRect(QRect(254, body_height + 4, 8, 4))
            painter.drawRect(QRect(266, body_height + 8, 4, 4))
        else:
            painter.drawRect(QRect(30, body_height, 12, 4))
            painter.drawRect(QRect(18, body_height + 4, 8, 4))
            painter.drawRect(QRect(10, body_height + 8, 4, 4))

        painter.setBrush(fill)
        painter.drawRect(QRect(20, 2, 240, body_height - 4))
        painter.drawRect(QRect(12, 10, 256, body_height - 20))
        if self.latest_prompt or self.latest_response:
            separator_y = int((self.message_input.y() - 2) / 1.2)
            painter.setBrush(outline)
            for x, y_offset in ((13, -2), (16, 0), (13, 2)):
                painter.drawRect(QRect(x, separator_y + y_offset, 3, 2))
            painter.drawRect(QRect(18, separator_y - 1, 246, 3))
            for x, y_offset in ((265, -2), (262, 0), (265, 2)):
                painter.drawRect(QRect(x, separator_y + y_offset, 3, 2))
            painter.setBrush(fill)

        if self.flipped:
            painter.drawRect(QRect(240, body_height - 2, 8, 4))
            painter.drawRect(QRect(256, body_height + 6, 4, 4))
            painter.drawRect(QRect(264, body_height + 10, 4, 4))
        else:
            painter.drawRect(QRect(32, body_height - 2, 8, 4))
            painter.drawRect(QRect(20, body_height + 6, 4, 4))
            painter.drawRect(QRect(12, body_height + 10, 4, 4))

        painter.setBrush(outline)
        if self.flipped:
            painter.drawPolygon(
                QPolygon([
                    QPoint(280, body_height),
                    QPoint(300, body_height + 12),
                    QPoint(272, body_height - 4),
                ])
            )
        else:
            painter.drawPolygon(
                QPolygon([
                    QPoint(0, body_height),
                    QPoint(-20, body_height + 12),
                    QPoint(8, body_height - 4),
                ])
            )

        painter.setBrush(fill)
        if self.flipped:
            painter.drawPolygon(
                QPolygon([
                    QPoint(278, body_height - 2),
                    QPoint(294, body_height + 6),
                    QPoint(270, body_height - 6),
                ])
            )
        else:
            painter.drawPolygon(
                QPolygon([
                    QPoint(2, body_height - 2),
                    QPoint(-14, body_height + 6),
                    QPoint(10, body_height - 6),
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
