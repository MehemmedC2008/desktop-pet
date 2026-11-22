from PyQt5.QtCore import QElapsedTimer
import random


class PetPhysics:
    def __init__(
        self,
        gravity: float = 1500,
        terminal_velocity: float = 800,
        max_throw_velocity: float = 1800,
        throw_scale: float = 0.5,
        ground_friction: float = 1950,
        side_bounce: float = 0.25,
        ground_bounce: float = 0.25,
        air_retention: float = 0.998,
    ) -> None:
        self.gravity = gravity
        self.terminal_velocity = terminal_velocity
        self.max_throw_velocity = max_throw_velocity
        self.throw_scale = throw_scale
        self.ground_friction = ground_friction
        self.side_bounce = side_bounce
        self.ground_bounce = ground_bounce
        self.air_retention = air_retention

        self.horizontal_velocity = 0.0
        self.vertical_velocity = 0.0
        self.last_horizontal_velocity = 0.0
        self.last_vertical_velocity = 0.0
        self.drag_elapsed = QElapsedTimer()
        self.movement_elapsed = QElapsedTimer()
        self.movement_target_x: int | None = None
        self.movement_direction = 0
        self.walk_speed = 120
        self.drag_threshold = 8

    def start_drag(self) -> None:
        self.horizontal_velocity = 0.0
        self.vertical_velocity = 0.0
        self.last_horizontal_velocity = 0.0
        self.last_vertical_velocity = 0.0
        self.drag_elapsed.restart()

    def update_drag_velocity(self, dx: int, dy: int) -> None:
        elapsed_seconds = self.drag_elapsed.restart() / 1000
        if elapsed_seconds <= 0:
            return

        sample_horizontal_velocity = dx / elapsed_seconds
        sample_vertical_velocity = dy / elapsed_seconds

        self.last_horizontal_velocity = (
            (self.last_horizontal_velocity * 0.35)
            + (sample_horizontal_velocity * 0.65)
        )
        self.last_vertical_velocity = (
            (self.last_vertical_velocity * 0.35)
            + (sample_vertical_velocity * 0.65)
        )

    def release(self) -> None:
        self.horizontal_velocity = max(
            -self.max_throw_velocity,
            min(
                self.max_throw_velocity,
                self.last_horizontal_velocity * self.throw_scale,
            ),
        )
        self.vertical_velocity = max(
            -self.max_throw_velocity,
            min(
                self.max_throw_velocity,
                self.last_vertical_velocity * self.throw_scale,
            ),
        )

    def reset(self) -> None:
        self.horizontal_velocity = 0.0
        self.vertical_velocity = 0.0

    def is_drag_movement(self, manhattan_distance: int) -> bool:
        return manhattan_distance >= self.drag_threshold

    def start_autonomous_movement(
        self,
        current_x: int,
        width: int,
        screen_left: int,
        screen_right: int,
    ) -> bool:
        distance = random.randint(100, 200)
        direction = random.choice((-1, 1))
        target_x = current_x + (distance * direction)
        right_edge = screen_right - width

        if target_x < screen_left:
            direction = 1
            target_x = current_x + distance
        elif target_x > right_edge:
            direction = -1
            target_x = current_x - distance

        target_x = max(
            screen_left,
            min(target_x, right_edge),
        )
        if target_x == current_x:
            return False

        self.movement_target_x = target_x
        self.movement_direction = -1 if target_x < current_x else 1
        self.movement_elapsed.restart()
        return True

    def advance_autonomous_movement(
        self,
        current_x: int,
        width: int,
        screen_left: int,
        screen_right: int,
        elapsed_seconds: float,
    ) -> tuple[int, bool]:
        if self.movement_target_x is None:
            return current_x, True

        elapsed_seconds = min(elapsed_seconds, 1 / 60)
        new_x = int(
            round(
                current_x
                + (self.movement_direction * self.walk_speed * elapsed_seconds)
            )
        )

        if self.movement_direction < 0:
            new_x = max(self.movement_target_x, new_x)
        else:
            new_x = min(self.movement_target_x, new_x)

        right_edge = screen_right - width
        new_x = max(screen_left, min(new_x, right_edge))

        reached_target = new_x == self.movement_target_x
        if reached_target:
            self.movement_target_x = None
            self.movement_direction = 0

        return new_x, reached_target

    def stop_autonomous_movement(self) -> None:
        self.movement_target_x = None
        self.movement_direction = 0

    def has_motion(self, ground_y: int, current_y: int) -> bool:
        return (
            abs(self.horizontal_velocity) > 20
            or abs(self.vertical_velocity) > 20
            or current_y < ground_y
        )

    def advance(
        self,
        x: int,
        y: int,
        ground_y: int,
        screen_left: int,
        screen_right: int,
        screen_top: int,
        width: int,
        elapsed_seconds: float,
    ) -> tuple[int, int, bool]:
        elapsed_seconds = min(elapsed_seconds, 1 / 60)
        self.vertical_velocity = min(
            self.vertical_velocity + (self.gravity * elapsed_seconds),
            self.terminal_velocity,
        )

        new_x = int(round(x + (self.horizontal_velocity * elapsed_seconds)))
        new_y = int(round(y + (self.vertical_velocity * elapsed_seconds)))

        right_edge = screen_right - width
        if new_x < screen_left:
            new_x = screen_left
            self.horizontal_velocity = (
                abs(self.horizontal_velocity) * self.side_bounce
            )
        elif new_x > right_edge:
            new_x = right_edge
            self.horizontal_velocity = (
                -abs(self.horizontal_velocity) * self.side_bounce
            )

        if new_y < screen_top:
            new_y = screen_top
            self.vertical_velocity = (
                abs(self.vertical_velocity) * self.side_bounce
            )

        if new_y >= ground_y and self.vertical_velocity >= 0:
            new_y = ground_y
            if self.vertical_velocity > 180:
                self.vertical_velocity = (
                    -self.vertical_velocity * self.ground_bounce
                )
            else:
                self.vertical_velocity = 0

        if new_y == ground_y:
            if abs(self.horizontal_velocity) > 8:
                friction = self.ground_friction * elapsed_seconds
                if self.horizontal_velocity > 0:
                    self.horizontal_velocity = max(
                        0,
                        self.horizontal_velocity - friction,
                    )
                else:
                    self.horizontal_velocity = min(
                        0,
                        self.horizontal_velocity + friction,
                    )
            else:
                self.horizontal_velocity = 0
        else:
            retention = self.air_retention ** (elapsed_seconds * 60)
            self.horizontal_velocity *= retention

        settled = (
            new_y == ground_y
            and self.vertical_velocity == 0
            and abs(self.horizontal_velocity) < 1
        )
        if settled:
            self.reset()

        return new_x, new_y, settled
