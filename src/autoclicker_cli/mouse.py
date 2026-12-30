"""The real mouse, driven by the optional pynput package."""

from __future__ import annotations

import importlib
from typing import Any, Callable

from autoclicker_cli.core import Point

INSTALL_HINT = (
    'pynput is required to click. Install it with: pip install "autoclicker-cli[click]" '
    "(or, if you use pipx: pipx inject autoclicker-cli pynput)"
)


class BackendUnavailable(Exception):
    """The mouse cannot be controlled on this system."""


class PynputBackend:
    def __init__(self, import_module: Callable[[str], Any] = importlib.import_module) -> None:
        try:
            import_module("pynput")
        except ModuleNotFoundError as exc:
            if exc.name == "pynput":
                raise BackendUnavailable(INSTALL_HINT) from exc
            raise BackendUnavailable(f"pynput could not be loaded: {exc}") from exc
        except Exception as exc:
            # pynput connects to the display on import and can fail in many ways.
            raise BackendUnavailable(f"pynput cannot reach the display: {exc}") from exc
        try:
            mouse = import_module("pynput.mouse")
            self._controller = mouse.Controller()
        except Exception as exc:
            raise BackendUnavailable(f"pynput cannot control the mouse: {exc}") from exc
        self._buttons = mouse.Button

    def position(self) -> Point:
        x, y = self._controller.position
        return int(x), int(y)

    def move(self, point: Point) -> None:
        self._controller.position = point

    def click(self, button: str) -> None:
        self._controller.click(getattr(self._buttons, button))
