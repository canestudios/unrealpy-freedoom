"""Touch controls: reads up to five fingers each tick and answers as virtual keys.

Gameplay: the left half is a floating stick (move/strafe), the right half drags to turn, buttons are drawn
on top. Menus: tap a row, swipe up/down/left/right for the arrow keys. Only active on Android or after a
finger was seen; desktop play never touches this module's state.
"""

from __future__ import annotations

import math
import sys
import time
from dataclasses import dataclass, field
from typing import Any

import ue

FINGERS = 5
TURN_DEGREES_PER_SCREEN_HEIGHT = 200.0
MOUSE_TO_YAW = 1.2  # player.py scales the mouse delta by this before adding it to the yaw
STICK_RADIUS = 0.11  # of the screen height
STICK_DEAD_ZONE = 0.3
TAP_DISTANCE = 0.03  # of the screen height
TAP_SECONDS = 0.45
SWIPE_STEP = 0.07  # of the screen height: one arrow key per step dragged in a menu
BACK_KEY = ue.Key(key_name="Android_Back")
BUTTON_COLOUR = (1.0, 1.0, 1.0)


@dataclass
class Button:
    name: str  # virtual key it presses
    label: str
    x: float
    y: float
    w: float
    h: float
    hold: bool = False

    def hit(self, x: float, y: float) -> bool:
        return self.x <= x <= self.x + self.w and self.y <= y <= self.y + self.h


@dataclass
class Finger:
    role: str  # stick, look, button, menu, free
    start: tuple[float, float]
    last: tuple[float, float]
    began: float
    button: str = ""
    carry: tuple[float, float] = (0.0, 0.0)  # drag not yet turned into menu arrows


@dataclass
class TouchState:
    seen: bool = False
    width: int = 0
    height: int = 0
    menu: bool = False
    dead: bool = False
    fingers: dict[int, Finger] = field(default_factory=dict)
    down: set[str] = field(default_factory=set)
    just: set[str] = field(default_factory=set)
    turn: float = 0.0
    stick: tuple[float, float] = (0.0, 0.0)  # pixels from the stick origin
    tap: tuple[float, float] | None = None
    menu_rects: list[tuple[float, float, float, float]] = field(default_factory=list)
    broken: bool = False
    inset: tuple[float, float] = (0.0, 0.0)  # safe-zone offset of the HUD canvas inside the touch space


STATE = TouchState()


def enabled() -> bool:
    return sys.platform == "android" or STATE.seen


def key_name(key: Any) -> str:
    return str(getattr(key, "key_name", ""))


def safe_inset() -> tuple[float, float]:
    """The HUD canvas starts inside the screen by the safe zone (a camera cutout), touches do not."""
    left, top, _, _ = ue.WidgetBlueprintLibrary.get_safe_zone_padding()[0]
    return float(left), float(top)


def read_finger(controller: Any, i: int) -> tuple[float, float, bool] | None:
    try:
        x, y, pressed = controller.get_input_touch_state(i)
    except Exception as error:  # noqa: BLE001 - touch must never break the game loop
        if not STATE.broken:
            STATE.broken = True
            ue.log(f"Doom touch unavailable: {error!r}", "warning")
        return None
    return float(x) - STATE.inset[0], float(y) - STATE.inset[1], bool(pressed)


def buttons() -> list[Button]:
    """The on-screen buttons of the current state, in screen pixels."""
    h, w = float(STATE.height), float(STATE.width)
    if STATE.menu:
        return [Button("Escape", "BACK", 0.03 * h, 0.03 * h, 0.22 * h, 0.12 * h)]
    out = [
        Button("LeftMouseButton", "FIRE", w - 0.27 * h, h - 0.45 * h, 0.23 * h, 0.23 * h, hold=True),
        Button("E", "USE", w - 0.45 * h, h - 0.38 * h, 0.15 * h, 0.15 * h),
        Button("MouseScrollUp", "NEXT", w - 0.23 * h, h - 0.65 * h, 0.15 * h, 0.15 * h),
        Button("Escape", "MENU", 0.03 * h, 0.03 * h, 0.22 * h, 0.12 * h),
        Button("Tab", "MAP", w - 0.25 * h, 0.03 * h, 0.22 * h, 0.12 * h),
    ]
    if STATE.dead:
        out.append(Button("R", "RESTART", w / 2 - 0.2 * h, h / 2 + 0.08 * h, 0.4 * h, 0.16 * h))
    return out


def begin(i: int, x: float, y: float, now: float) -> None:
    s = STATE
    button = next((b for b in buttons() if b.hit(x, y)), None)
    if button:
        finger = Finger("button", (x, y), (x, y), now, button.name)
        s.just.add(button.name)
    elif s.menu:
        finger = Finger("menu", (x, y), (x, y), now)
    else:
        finger = Finger("stick" if x < s.width / 2 else "look", (x, y), (x, y), now)
    s.fingers[i] = finger


def drag(finger: Finger, x: float, y: float) -> None:
    s = STATE
    dx, dy = x - finger.last[0], y - finger.last[1]
    finger.last = (x, y)
    if finger.role == "look":
        s.turn += dx / max(1, s.height) * TURN_DEGREES_PER_SCREEN_HEIGHT / MOUSE_TO_YAW
    elif finger.role == "menu":
        step = SWIPE_STEP * s.height
        cx, cy = finger.carry[0] + dx, finger.carry[1] + dy
        if abs(cy) >= step and abs(cy) >= abs(cx):
            s.just.add("Down" if cy > 0 else "Up")
            cy -= math.copysign(step, cy)
        elif abs(cx) >= step:
            s.just.add("Right" if cx > 0 else "Left")
            cx -= math.copysign(step, cx)
        finger.carry = (cx, cy)


def release(finger: Finger, now: float) -> None:
    s = STATE
    moved = max(abs(finger.last[0] - finger.start[0]), abs(finger.last[1] - finger.start[1]))
    quick = now - finger.began <= TAP_SECONDS and moved <= TAP_DISTANCE * s.height
    if finger.role in ("menu", "stick", "look") and quick:
        s.tap = finger.last
        if not s.menu_rects:
            s.just.add("Enter")


def update(controller: Any, menu: bool, dead: bool) -> None:
    """Poll the fingers once per tick; `down`/`just`/`turn` then answer the input queries."""
    s = STATE
    s.menu, s.dead = menu, dead
    s.just, s.tap, s.turn = set(), None, 0.0
    s.inset = safe_inset() if enabled() else (0.0, 0.0)
    now = time.monotonic()
    for i in range(FINGERS):
        state = read_finger(controller, i)
        if state is None:
            return
        x, y, pressed = state
        finger = s.fingers.get(i)
        if pressed:
            s.seen = True
            if finger is None:
                begin(i, x, y, now)
            else:
                drag(finger, x, y)
        elif finger is not None:
            release(s.fingers.pop(i), now)
    if not s.menu:
        s.menu_rects = []
    s.down = held_keys()


def held_keys() -> set[str]:
    s = STATE
    held: set[str] = set()
    for finger in s.fingers.values():
        if finger.role == "button" and any(b.name == finger.button and b.hold for b in buttons()):
            held.add(finger.button)
        elif finger.role == "stick":
            radius = STICK_RADIUS * s.height
            dx, dy = (finger.last[0] - finger.start[0]) / radius, (finger.last[1] - finger.start[1]) / radius
            for name, value in (("D", dx), ("A", -dx), ("S", dy), ("W", -dy)):
                if value > STICK_DEAD_ZONE:
                    held.add(name)
                    held.add("LeftShift")
    return held


def pressed(name: str) -> bool:
    return name in STATE.just


def is_down(name: str) -> bool:
    return name in STATE.down


def take_row() -> int | None:
    """The menu row tapped this tick, if the drawn rows are known."""
    tap = STATE.tap
    if tap is None:
        return None
    for i, (x, y, w, h) in enumerate(STATE.menu_rects):
        if x <= tap[0] <= x + w and y <= tap[1] <= y + h:
            return i
    return None


def set_menu_rects(rects: list[tuple[float, float, float, float]]) -> None:
    STATE.menu_rects = rects


def look_delta() -> float:
    return STATE.turn


def draw(hud: Any, width: int, height: int) -> None:
    """Draw the buttons and the stick; called from the HUD every frame."""
    s = STATE
    if not enabled():
        return
    s.width, s.height = width, height
    held = {f.button for f in s.fingers.values() if f.role == "button"}
    for b in buttons():
        alpha = 0.55 if b.name in held else 0.25
        hud.draw_rect(ue.LinearColor(*BUTTON_COLOUR, alpha), b.x, b.y, b.w, b.h)
        hud.draw_text(b.label, ue.LinearColor(1, 1, 1, 0.9), b.x + 0.2 * b.w, b.y + 0.3 * b.h, scale=b.h / 60)
    if s.menu:
        return
    for finger in s.fingers.values():
        if finger.role == "stick":
            r = STICK_RADIUS * height
            ox, oy = finger.start
            hud.draw_rect(ue.LinearColor(1, 1, 1, 0.15), ox - r, oy - r, 2 * r, 2 * r)
            tx = max(-r, min(r, finger.last[0] - ox))
            ty = max(-r, min(r, finger.last[1] - oy))
            hud.draw_rect(
                ue.LinearColor(1, 1, 1, 0.5), ox + tx - r / 3, oy + ty - r / 3, 2 * r / 3, 2 * r / 3
            )
