"""Touch controls turn fingers into the virtual keys the keyboard code already asks for."""

from __future__ import annotations

import pytest

from doom import touch


class Fingers:
    def __init__(self) -> None:
        self.state: dict[int, tuple[float, float, bool]] = {}

    def get_input_touch_state(self, index: int) -> tuple[float, float, bool]:
        return self.state.get(index, (0.0, 0.0, False))


def tick(fingers: Fingers, menu: bool = False) -> None:
    touch.update(fingers, menu, False)


def start(monkeypatch: pytest.MonkeyPatch) -> Fingers:
    monkeypatch.setattr(touch, "safe_inset", lambda: (0.0, 0.0))
    touch.STATE.__init__()  # type: ignore[misc]
    touch.STATE.width, touch.STATE.height = 2400, 1080
    return Fingers()


def test_left_stick_moves_and_right_drag_turns(monkeypatch: pytest.MonkeyPatch) -> None:
    fingers = start(monkeypatch)
    fingers.state[0] = (500, 700, True)
    tick(fingers)
    fingers.state[0] = (500, 500, True)
    tick(fingers)
    assert touch.is_down("W") and not touch.is_down("S")
    fingers.state[1] = (1700, 500, True)
    tick(fingers)
    fingers.state[1] = (1900, 500, True)
    tick(fingers)
    assert touch.look_delta() > 0
    fingers.state.clear()
    tick(fingers)
    assert not touch.is_down("W")


def test_buttons_hold_fire_and_press_use(monkeypatch: pytest.MonkeyPatch) -> None:
    fingers = start(monkeypatch)
    fire, use = (next(b for b in touch.buttons() if b.name == name) for name in ("LeftMouseButton", "E"))
    fingers.state[0] = (fire.x + 5, fire.y + 5, True)
    fingers.state[1] = (use.x + 5, use.y + 5, True)
    tick(fingers)
    assert touch.is_down("LeftMouseButton") and touch.pressed("E")
    tick(fingers)
    assert touch.is_down("LeftMouseButton") and not touch.pressed("E")


def test_menu_tap_selects_row_and_swipe_steps(monkeypatch: pytest.MonkeyPatch) -> None:
    fingers = start(monkeypatch)
    touch.set_menu_rects([(0, 100, 800, 60), (0, 160, 800, 60)])
    fingers.state[0] = (100, 180, True)
    tick(fingers, menu=True)
    fingers.state.clear()
    tick(fingers, menu=True)
    assert touch.take_row() == 1
    fingers.state[0] = (100, 400, True)
    tick(fingers, menu=True)
    fingers.state[0] = (100, 520, True)
    tick(fingers, menu=True)
    assert touch.pressed("Down")


def test_unused_on_desktop_without_fingers(monkeypatch: pytest.MonkeyPatch) -> None:
    fingers = start(monkeypatch)
    tick(fingers)
    assert not touch.STATE.seen and not touch.STATE.down
