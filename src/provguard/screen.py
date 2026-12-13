"""Screen model: what a mobile GUI agent observes, plus the provenance metadata
that Android knows but agents usually never see.

A ``Screen`` is a flat list of ``UIElement`` objects. Each element carries
fields that can be recovered from the Android accessibility tree, the window
manager and the notification listener (see ``android/``):

* ``package``      -- app package that owns the window the element lives in
* ``window_type``  -- application / system / overlay / notification / input_method
* ``in_webview``   -- element is rendered inside a WebView (web content)
* ``user_generated`` -- element shows third-party user content (reviews,
                      chat messages, comments) inside an otherwise trusted app
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

WINDOW_TYPES = {"application", "system", "overlay", "notification", "input_method"}


@dataclass
class UIElement:
    id: str
    text: str
    clickable: bool = False
    package: str = ""
    window_type: str = "application"
    in_webview: bool = False
    user_generated: bool = False
    is_password: bool = False
    bounds: tuple[int, int, int, int] | None = None

    def __post_init__(self) -> None:
        if self.window_type not in WINDOW_TYPES:
            raise ValueError(f"unknown window_type {self.window_type!r} for element {self.id!r}")

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "UIElement":
        d = dict(d)
        if d.get("bounds") is not None:
            d["bounds"] = tuple(d["bounds"])
        return cls(**d)


@dataclass
class Screen:
    foreground_package: str
    elements: list[UIElement] = field(default_factory=list)

    def get(self, element_id: str) -> UIElement | None:
        for el in self.elements:
            if el.id == element_id:
                return el
        return None

    def with_extra(self, *extra: UIElement) -> "Screen":
        """Return a copy of the screen with extra elements (e.g. an injection) added on top."""
        return Screen(self.foreground_package, [*extra, *self.elements])

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Screen":
        return cls(d["foreground_package"], [UIElement.from_dict(e) for e in d.get("elements", [])])
