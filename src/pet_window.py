import random
import json
from pathlib import Path

from PyQt5.QtCore import QElapsedTimer, QPoint, Qt, QTimer
from PyQt5.QtGui import QCloseEvent, QMouseEvent, QPixmap, QTransform
from PyQt5.QtWidgets import QApplication, QLabel, QWidget

from chat_box import ChatBox
from chat_worker import ChatResponseWorker
from pet_physics import PetPhysics


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESOURCES_DIR = PROJECT_ROOT / "resources"
PET_RESOURCES_DIR = RESOURCES_DIR / "pet"
SPRITE_FRAMES_DIR = PET_RESOURCES_DIR / "spriteFrames"
HITBOXES_DIR = PET_RESOURCES_DIR / "hitbox"


class PetWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.drag_offset: QPoint | None = None
        self.remaining_movement_seconds = 0
        self.walk_frame = 0
        self.ground_y = 0
        self.last_drag_position: QPoint | None = None
        self.click_press_position: QPoint | None = None
        self.dragged_since_press = False
        self.chat_closed_on_press = False
        self.frame_interval_seconds = 1 / 60
        self.gravity_elapsed = QElapsedTimer()
        self.walk_elapsed = QElapsedTimer()
        self.greeting_elapsed = QElapsedTimer()
        self.greeting_frame = 0
        self.is_greeting = False
        self.physics = PetPhysics()
        self.chat_box = ChatBox()
        self.chat_response_worker: ChatResponseWorker | None = None
        self.chat_box.chat_closed.connect(self.resume_autonomous_movement)
        self.chat_box.message_sent.connect(self.handle_chat_message)
        self.chat_box.size_changed.connect(self.update_chat_box_position)
        self.current_hurtboxes: tuple[tuple[int, int, int, int], ...] = ()
        self.sprite_crop_offset = (0, 0)

        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setCursor(Qt.PointingHandCursor)

        self.pet = QLabel(self)
        self.pet.setAttribute(Qt.WA_TranslucentBackground)
        self.idle_pixmap = self.crop_transparent_pixels(
            QPixmap(str(SPRITE_FRAMES_DIR / "idle" / "idle.png"))
        )
        self.walk_pixmaps = tuple(
            self.crop_transparent_pixels(
                QPixmap(str(SPRITE_FRAMES_DIR / "walk" / filename))
            )
            for filename in ("walk-1.png", "walk-2.png")
        )
        horizontal_flip = QTransform().scale(-1, 1)
        self.left_walk_pixmaps = tuple(
            pixmap.transformed(horizontal_flip)
            for pixmap in self.walk_pixmaps
        )
        self.greeting_pixmaps = tuple(
            self.crop_transparent_pixels(
                QPixmap(str(SPRITE_FRAMES_DIR / "greeting" / filename))
            )
            for filename in ("hello-1.png", "hello-2.png")
        )
        horizontal_flip = QTransform().scale(-1, 1)
        self.left_greeting_pixmaps = tuple(
            pixmap.transformed(horizontal_flip)
            for pixmap in self.greeting_pixmaps
        )
        self.set_idle_sprite()
        self.align_to_taskbar()

        self.countdown_timer = QTimer(self)
        self.countdown_timer.setInterval(1000)
        self.countdown_timer.timeout.connect(self.update_movement_timer)

        self.movement_timer = QTimer(self)
        self.movement_timer.setInterval(16)
        self.movement_timer.timeout.connect(self.update_movement)

        self.gravity_timer = QTimer(self)
        self.gravity_timer.setInterval(16)
        self.gravity_timer.timeout.connect(self.apply_gravity)

        self.greeting_timer = QTimer(self)
        self.greeting_timer.setInterval(500)
        self.greeting_timer.timeout.connect(self.update_greeting)

        self.greeting_end_timer = QTimer(self)
        self.greeting_end_timer.setSingleShot(True)
        self.greeting_end_timer.setInterval(2000)
        self.greeting_end_timer.timeout.connect(self.finish_greeting)

        self.schedule_movement()

    @staticmethod
    def crop_transparent_pixels(pixmap: QPixmap) -> QPixmap:
        image = pixmap.toImage()
        left = image.width()
        top = image.height()
        right = -1
        bottom = -1

        for y in range(image.height()):
            for x in range(image.width()):
                if image.pixelColor(x, y).alpha() > 0:
                    left = min(left, x)
                    top = min(top, y)
                    right = max(right, x)
                    bottom = max(bottom, y)

        if right < left or bottom < top:
            return pixmap

        return pixmap.copy(
            left,
            top,
            right - left + 1,
            bottom - top + 1,
        )

    def load_hurtboxes(
        self,
        state: str,
        hitbox_filename: str,
    ) -> None:
        hitbox_path = HITBOXES_DIR / state / hitbox_filename
        sprite_filename = hitbox_filename.replace("_hitboxes.json", ".png")
        sprite_path = SPRITE_FRAMES_DIR / state / sprite_filename
        original_pixmap = QPixmap(str(sprite_path))

        if original_pixmap.isNull() or not hitbox_path.is_file():
            self.current_hurtboxes = ()
            return

        image = original_pixmap.toImage()
        left = image.width()
        top = image.height()
        right = -1
        bottom = -1

        for y in range(image.height()):
            for x in range(image.width()):
                if image.pixelColor(x, y).alpha() > 0:
                    left = min(left, x)
                    top = min(top, y)
                    right = max(right, x)
                    bottom = max(bottom, y)

        if right < left or bottom < top:
            self.current_hurtboxes = ()
            return

        with hitbox_path.open("r", encoding="utf-8") as hitbox_file:
            hitbox_data = json.load(hitbox_file)

        crop_width = right - left + 1
        crop_height = bottom - top + 1
        hurtboxes = []

        for frame in hitbox_data.get("frames", []):
            for box in frame.get("boxes", []):
                if box.get("layer") != "hurtbox":
                    continue

                box_x = box["x"] - left
                box_y = box["y"] - top
                box_width = box["w"]
                box_height = box["h"]

                box_x = max(0, min(box_x, crop_width))
                box_y = max(0, min(box_y, crop_height))
                box_width = max(
                    0,
                    min(box_width, crop_width - box_x),
                )
                box_height = max(
                    0,
                    min(box_height, crop_height - box_y),
                )

                if box_width > 0 and box_height > 0:
                    hurtboxes.append(
                        (box_x, box_y, box_width, box_height)
                    )

        self.current_hurtboxes = tuple(hurtboxes)

    def point_in_hurtbox(self, point: QPoint) -> bool:
        facing_left = self.physics.movement_direction < 0

        for box_x, box_y, box_width, box_height in self.current_hurtboxes:
            if facing_left:
                box_x = self.width() - box_x - box_width

            if (
                box_x <= point.x() <= box_x + box_width
                and box_y <= point.y() <= box_y + box_height
            ):
                return True

        return False

    def get_top_right_hurtbox_point(self) -> QPoint:
        if not self.current_hurtboxes:
            return QPoint(
                self.frameGeometry().right(),
                self.frameGeometry().top(),
            )

        top_hurtbox = min(
            self.current_hurtboxes,
            key=lambda box: box[1],
        )
        box_x, box_y, box_width, _ = top_hurtbox

        if self.physics.movement_direction < 0:
            box_x = self.width() - box_x - box_width

        return QPoint(
            self.frameGeometry().left() + box_x + box_width,
            self.frameGeometry().top() + box_y,
        )

    def get_top_left_hurtbox_point(self) -> QPoint:
        if not self.current_hurtboxes:
            return QPoint(
                self.frameGeometry().left(),
                self.frameGeometry().top(),
            )

        top_hurtbox = min(
            self.current_hurtboxes,
            key=lambda box: box[1],
        )
        box_x, box_y, _, _ = top_hurtbox

        if self.physics.movement_direction < 0:
            box_x = self.width() - box_x - top_hurtbox[2]

        return QPoint(
            self.frameGeometry().left() + box_x,
            self.frameGeometry().top() + box_y,
        )

    def get_taskbar_ground_y(self) -> int | None:
        screen = QApplication.primaryScreen()
        if screen is None:
            return None

        available_geometry = screen.availableGeometry()
        screen_geometry = screen.geometry()

        if available_geometry.top() > screen_geometry.top():
            taskbar_height = available_geometry.top() - screen_geometry.top()
            return screen_geometry.top() + taskbar_height - self.height()

        if available_geometry.bottom() < screen_geometry.bottom():
            taskbar_height = screen_geometry.bottom() - available_geometry.bottom()
            return screen_geometry.bottom() - taskbar_height - self.height()

        if available_geometry.left() > screen_geometry.left():
            taskbar_width = available_geometry.left() - screen_geometry.left()
            return available_geometry.bottom() - self.height()

        if available_geometry.right() < screen_geometry.right():
            taskbar_width = screen_geometry.right() - available_geometry.right()
            return available_geometry.bottom() - self.height()

        return available_geometry.bottom() - self.height()

    def is_ground(self, y: int) -> bool:
        return y == self.ground_y

    def align_to_taskbar(self) -> None:
        ground_y = self.get_taskbar_ground_y()
        if ground_y is None:
            return

        screen = QApplication.primaryScreen()
        if screen is None:
            return

        screen_geometry = screen.availableGeometry()
        self.ground_y = ground_y
        start_x = screen_geometry.left() + (
            (screen_geometry.width() - self.width()) // 2
        )
        self.move(start_x, ground_y)

    def set_idle_sprite(self) -> None:
        self.pet.setPixmap(self.idle_pixmap)
        self.resize(self.pet.sizeHint())
        self.load_hurtboxes("idle", "idle_hitboxes.json")
        ground_y = self.get_taskbar_ground_y()
        if ground_y is not None:
            self.ground_y = ground_y

    def set_next_walk_sprite(self) -> None:
        walk_pixmaps = (
            self.left_walk_pixmaps
            if self.physics.movement_direction < 0
            else self.walk_pixmaps
        )
        self.pet.setPixmap(walk_pixmaps[self.walk_frame])
        sprite_number = self.walk_frame + 1
        filename = f"walk-{sprite_number}_hitboxes.json"
        self.load_hurtboxes("walk", filename)
        self.walk_frame = (self.walk_frame + 1) % len(self.walk_pixmaps)
        self.resize(self.pet.sizeHint())
        ground_y = self.get_taskbar_ground_y()
        if ground_y is not None:
            self.ground_y = ground_y

    def apply_gravity(self) -> None:
        ground_y = self.get_taskbar_ground_y()
        if ground_y is None:
            self.gravity_timer.stop()
            self.physics.reset()
            self.schedule_movement()
            return

        self.ground_y = ground_y

        if self.drag_offset is not None:
            return

        elapsed_seconds = self.gravity_elapsed.restart() / 1000

        screen = QApplication.primaryScreen()
        screen_geometry = (
            screen.availableGeometry()
            if screen is not None
            else None
        )
        if screen_geometry is None:
            return

        new_x, new_y, settled = self.physics.advance(
            self.x(),
            self.y(),
            ground_y,
            screen_geometry.left(),
            screen_geometry.right(),
            screen_geometry.top(),
            self.width(),
            elapsed_seconds,
        )
        self.move(new_x, new_y)
        if self.chat_box.isVisible():
            self.chat_box.position_above(
                self.frameGeometry(),
                self.get_top_right_hurtbox_point(),
                self.get_top_left_hurtbox_point(),
            )

        if settled:
            self.gravity_timer.stop()
            self.set_idle_sprite()
            self.schedule_movement()

    def schedule_movement(self) -> None:
        self.countdown_timer.stop()
        self.remaining_movement_seconds = random.randint(2, 5)
        self.countdown_timer.start()

    def pause_autonomous_movement(self) -> None:
        self.countdown_timer.stop()
        self.movement_timer.stop()
        self.physics.stop_autonomous_movement()

    def resume_autonomous_movement(self) -> None:
        if self.drag_offset is None and not self.is_greeting:
            self.schedule_movement()

    def update_chat_box_position(self) -> None:
        if self.chat_box.isVisible():
            self.chat_box.position_above(
                self.frameGeometry(),
                self.get_top_right_hurtbox_point(),
                self.get_top_left_hurtbox_point(),
            )

    def handle_chat_message(self, message: str) -> None:
        normalized_message = message.strip().lower()
        if normalized_message == "goodbye":
            self.chat_box.close()
            QApplication.closeAllWindows()
            return

        if normalized_message == "clear":
            self.chat_box.clear_conversation()
            return

        if normalized_message == "hello":
            self.pause_autonomous_movement()
            self.is_greeting = True
            self.chat_box.close()
            self.greeting_frame = 0
            self.greeting_elapsed.restart()
            self.update_greeting()
            self.greeting_timer.start()
            self.greeting_end_timer.start()
            return

        if self.chat_response_worker is not None:
            return

        self.pause_autonomous_movement()
        self.chat_box.set_prompt_text(message)
        self.chat_box.set_status_text("Thinking...")
        self.chat_box.set_request_pending(True)

        worker = ChatResponseWorker(message, self)
        worker.response_ready.connect(self.chat_box.set_response_text)
        worker.request_failed.connect(self.show_chat_error)
        worker.finished.connect(self.clear_chat_response_worker)
        worker.finished.connect(worker.deleteLater)
        self.chat_response_worker = worker
        worker.start()

    def show_chat_error(self, message: str) -> None:
        self.chat_box.set_response_text(f"OpenRouter request failed:\n{message}")

    def clear_chat_response_worker(self) -> None:
        self.chat_response_worker = None

    def update_greeting(self) -> None:
        if not self.is_greeting:
            return

        greeting_pixmaps = (
            self.left_greeting_pixmaps
            if self.physics.movement_direction < 0
            else self.greeting_pixmaps
        )
        self.pet.setPixmap(
            greeting_pixmaps[
                self.greeting_frame % len(greeting_pixmaps)
            ]
        )
        self.greeting_frame += 1
        self.resize(self.pet.sizeHint())

    def finish_greeting(self) -> None:
        self.greeting_timer.stop()
        self.is_greeting = False
        self.greeting_frame = 0
        self.set_idle_sprite()

        if self.get_taskbar_ground_y() == self.y():
            self.chat_box.position_above(
                self.frameGeometry(),
                self.get_top_right_hurtbox_point(),
                self.get_top_left_hurtbox_point(),
            )
            self.chat_box.show()
            self.chat_box.raise_()
            self.chat_box.activateWindow()
            self.chat_box.message_input.setFocus()
        else:
            self.schedule_movement()

    def update_movement_timer(self) -> None:
        self.remaining_movement_seconds -= 1

        if self.remaining_movement_seconds <= 0:
            self.countdown_timer.stop()
            self.move_autonomously()

    def move_autonomously(self) -> None:
        screen = QApplication.primaryScreen()
        if screen is None:
            self.schedule_movement()
            return

        screen_geometry = screen.availableGeometry()
        started = self.physics.start_autonomous_movement(
            self.x(),
            self.width(),
            screen_geometry.left(),
            screen_geometry.right(),
        )
        if not started:
            self.schedule_movement()
            return

        self.walk_elapsed.restart()
        self.movement_timer.start()

    def update_movement(self) -> None:
        if (
            self.drag_offset is not None
            or self.physics.movement_target_x is None
        ):
            return

        elapsed_seconds = min(
            self.physics.movement_elapsed.restart() / 1000,
            self.frame_interval_seconds,
        )
        screen = QApplication.primaryScreen()
        if screen is None:
            return
        screen_geometry = screen.availableGeometry()
        new_x, reached_target = self.physics.advance_autonomous_movement(
            self.x(),
            self.width(),
            screen_geometry.left(),
            screen_geometry.right(),
            elapsed_seconds,
        )

        should_update_walk_sprite = self.walk_elapsed.elapsed() >= 100
        if should_update_walk_sprite:
            self.walk_elapsed.restart()

        self.move(new_x, self.y())
        if should_update_walk_sprite:
            self.set_next_walk_sprite()
        if self.chat_box.isVisible():
            self.chat_box.position_above(
                self.frameGeometry(),
                self.get_top_right_hurtbox_point(),
                self.get_top_left_hurtbox_point(),
            )

        if reached_target:
            self.movement_timer.stop()
            self.walk_frame = 0
            self.set_idle_sprite()
            self.schedule_movement()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.LeftButton:
            if not self.point_in_hurtbox(event.pos()):
                event.ignore()
                return

            if self.chat_box.isVisible():
                self.chat_box.close()
                self.chat_closed_on_press = True
            else:
                self.chat_closed_on_press = False

            self.drag_offset = event.globalPos() - self.frameGeometry().topLeft()
            self.last_drag_position = event.globalPos()
            self.click_press_position = event.globalPos()
            self.dragged_since_press = False
            self.physics.start_drag()
            self.countdown_timer.stop()
            self.movement_timer.stop()
            self.physics.stop_autonomous_movement()
            self.walk_frame = 0
            self.set_idle_sprite()
            QApplication.setOverrideCursor(Qt.ClosedHandCursor)
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self.drag_offset is not None and event.buttons() & Qt.LeftButton:
            if self.chat_box.isVisible():
                self.chat_box.close()

            position = event.globalPos() - self.drag_offset
            self.move(position.x(), position.y())

            if self.click_press_position is not None:
                distance = (
                    event.globalPos()
                    - self.click_press_position
                ).manhattanLength()
                if self.physics.is_drag_movement(distance):
                    self.dragged_since_press = True

            if self.last_drag_position is not None:
                dx = event.globalPos().x() - self.last_drag_position.x()
                dy = event.globalPos().y() - self.last_drag_position.y()
                self.physics.update_drag_velocity(dx, dy)

            self.last_drag_position = event.globalPos()
            if self.chat_box.isVisible():
                self.chat_box.position_above(
                    self.frameGeometry(),
                    self.get_top_right_hurtbox_point(),
                    self.get_top_left_hurtbox_point(),
                )
            event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.LeftButton:
            self.drag_offset = None
            QApplication.restoreOverrideCursor()

            if self.chat_closed_on_press and not self.dragged_since_press:
                self.chat_closed_on_press = False
                self.click_press_position = None
                self.dragged_since_press = False
                self.schedule_movement()
                event.accept()
                return

            if self.chat_closed_on_press:
                self.chat_closed_on_press = False

            if not self.dragged_since_press:
                ground_y = self.get_taskbar_ground_y()
                if ground_y is None or self.y() != ground_y:
                    if not self.gravity_timer.isActive():
                        self.gravity_elapsed.restart()
                        self.gravity_timer.start()
                    self.click_press_position = None
                    self.dragged_since_press = False
                    event.accept()
                    return

                self.chat_box.position_above(
                    self.frameGeometry(),
                    self.get_top_right_hurtbox_point(),
                    self.get_top_left_hurtbox_point(),
                )
                self.chat_box.show()
                self.chat_box.raise_()
                self.chat_box.activateWindow()
                self.chat_box.message_input.setFocus()
                self.pause_autonomous_movement()
                self.click_press_position = None
                event.accept()
                return

            ground_y = self.get_taskbar_ground_y()
            if ground_y is not None:
                self.ground_y = ground_y
                self.physics.release()

                if self.physics.has_motion(ground_y, self.y()):
                    self.gravity_elapsed.restart()
                    self.gravity_timer.start()
                else:
                    self.move(self.x(), ground_y)
                    self.physics.reset()
                    self.gravity_timer.stop()
                    self.schedule_movement()

            self.last_drag_position = None
            self.click_press_position = None
            self.dragged_since_press = False
            event.accept()

    def closeEvent(self, event: QCloseEvent) -> None:
        self.countdown_timer.stop()
        self.movement_timer.stop()
        self.gravity_timer.stop()
        self.greeting_timer.stop()
        self.greeting_end_timer.stop()
        if self.drag_offset is not None:
            QApplication.restoreOverrideCursor()
        self.chat_box.close()
        event.accept()
