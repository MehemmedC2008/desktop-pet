import random
from pathlib import Path

from PyQt5.QtCore import QElapsedTimer, QPoint, Qt, QTimer
from PyQt5.QtGui import QCloseEvent, QMouseEvent, QPixmap, QTransform
from PyQt5.QtWidgets import QApplication, QLabel, QWidget

from pet_physics import PetPhysics


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESOURCES_DIR = PROJECT_ROOT / "resources"


class PetWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.drag_offset: QPoint | None = None
        self.remaining_movement_seconds = 0
        self.movement_target_x: int | None = None
        self.movement_direction = 0
        self.walk_frame = 0
        self.ground_y = 0
        self.last_drag_position: QPoint | None = None
        self.frame_interval_seconds = 1 / 60
        self.movement_elapsed = QElapsedTimer()
        self.gravity_elapsed = QElapsedTimer()
        self.walk_elapsed = QElapsedTimer()
        self.physics = PetPhysics()

        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setCursor(Qt.PointingHandCursor)

        self.pet = QLabel(self)
        self.pet.setAttribute(Qt.WA_TranslucentBackground)
        self.idle_pixmap = self.crop_transparent_pixels(
            QPixmap(str(RESOURCES_DIR / "pet" / "idle.png"))
        )
        self.walk_pixmaps = tuple(
            self.crop_transparent_pixels(
                QPixmap(str(RESOURCES_DIR / "pet" / filename))
            )
            for filename in ("walk-1.png", "walk-2.png")
        )
        horizontal_flip = QTransform().scale(-1, 1)
        self.left_walk_pixmaps = tuple(
            pixmap.transformed(horizontal_flip)
            for pixmap in self.walk_pixmaps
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
        ground_y = self.get_taskbar_ground_y()
        if ground_y is not None:
            self.ground_y = ground_y

    def set_next_walk_sprite(self) -> None:
        walk_pixmaps = (
            self.left_walk_pixmaps
            if self.movement_direction < 0
            else self.walk_pixmaps
        )
        self.pet.setPixmap(walk_pixmaps[self.walk_frame])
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

        if settled:
            self.gravity_timer.stop()
            self.set_idle_sprite()
            self.schedule_movement()

    def schedule_movement(self) -> None:
        self.countdown_timer.stop()
        self.remaining_movement_seconds = random.randint(2, 5)
        self.countdown_timer.start()

    def update_movement_timer(self) -> None:
        self.remaining_movement_seconds -= 1

        if self.remaining_movement_seconds <= 0:
            self.countdown_timer.stop()
            self.move_autonomously()

    def move_autonomously(self) -> None:
        distance = random.randint(100, 200)
        direction = random.choice((-1, 1))

        screen = QApplication.primaryScreen()
        if screen is None:
            self.schedule_movement()
            return

        screen_geometry = screen.availableGeometry()
        current_x = self.x()
        target_x = current_x + (distance * direction)

        if target_x < screen_geometry.left():
            direction = 1
            target_x = current_x + (distance * direction)
        elif target_x > screen_geometry.right() - self.width():
            direction = -1
            target_x = current_x + (distance * direction)

        target_x = max(
            screen_geometry.left(),
            min(target_x, screen_geometry.right() - self.width()),
        )

        if target_x == current_x:
            self.schedule_movement()
            return

        self.movement_target_x = target_x
        self.movement_direction = -1 if target_x < current_x else 1
        self.movement_elapsed.restart()
        self.walk_elapsed.restart()
        self.movement_timer.start()

    def update_movement(self) -> None:
        if (
            self.drag_offset is not None
            or self.movement_target_x is None
        ):
            return

        target_x = self.movement_target_x
        elapsed_seconds = min(
            self.movement_elapsed.restart() / 1000,
            self.frame_interval_seconds,
        )
        new_x = int(
            self.x()
            + (self.movement_direction * 120 * elapsed_seconds)
        )

        if self.movement_direction < 0:
            new_x = max(target_x, new_x)
        else:
            new_x = min(target_x, new_x)

        screen = QApplication.primaryScreen()
        if screen is not None:
            screen_geometry = screen.availableGeometry()
            new_x = max(
                screen_geometry.left(),
                min(new_x, screen_geometry.right() - self.width()),
            )

        should_update_walk_sprite = self.walk_elapsed.elapsed() >= 100
        if should_update_walk_sprite:
            self.walk_elapsed.restart()

        self.move(new_x, self.y())
        if should_update_walk_sprite:
            self.set_next_walk_sprite()

        if new_x == target_x:
            self.movement_timer.stop()
            self.movement_target_x = None
            self.walk_frame = 0
            self.set_idle_sprite()
            self.schedule_movement()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.LeftButton:
            self.drag_offset = event.globalPos() - self.frameGeometry().topLeft()
            self.last_drag_position = event.globalPos()
            self.physics.start_drag()
            self.countdown_timer.stop()
            self.movement_timer.stop()
            self.gravity_timer.stop()
            self.movement_target_x = None
            self.walk_frame = 0
            self.set_idle_sprite()
            QApplication.setOverrideCursor(Qt.ClosedHandCursor)
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self.drag_offset is not None and event.buttons() & Qt.LeftButton:
            position = event.globalPos() - self.drag_offset
            self.move(position.x(), position.y())

            if self.last_drag_position is not None:
                dx = event.globalPos().x() - self.last_drag_position.x()
                dy = event.globalPos().y() - self.last_drag_position.y()
                self.physics.update_drag_velocity(dx, dy)

            self.last_drag_position = event.globalPos()
            event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.LeftButton:
            self.drag_offset = None
            QApplication.restoreOverrideCursor()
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
            event.accept()

    def closeEvent(self, event: QCloseEvent) -> None:
        self.countdown_timer.stop()
        self.movement_timer.stop()
        self.gravity_timer.stop()
        if self.drag_offset is not None:
            QApplication.restoreOverrideCursor()
        event.accept()
