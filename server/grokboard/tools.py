"""Tool registry exposed to the realtime model via function calling."""
from __future__ import annotations

import datetime as _dt
from typing import Callable

DEVICE_TOOLS = (
    "self.audio_speaker.set_volume",
    "self.screen.set_brightness",
    "self.screen.set_theme",
    "self.screen.set_element",
    "self.screen.snapshot",
    "self.get_device_status",
    "self.reboot",
    "self.upgrade_firmware",
)

_REGISTRY: dict[str, dict] = {}


def tool(name: str, description: str, parameters: dict):
    def deco(fn: Callable):
        _REGISTRY[name] = {"fn": fn, "schema": {"type": "function", "name": name,
                                                  "description": description, "parameters": parameters}}
        return fn
    return deco


@tool("get_time", "Current local time", {"type": "object", "properties": {"tz_offset_h": {"type": "number"}}})
def get_time(tz_offset_h: float = 3.0) -> dict:
    now = _dt.datetime.now(_dt.timezone(_dt.timedelta(hours=tz_offset_h)))
    return {"time": now.strftime("%H:%M"), "date": now.strftime("%Y-%m-%d")}


@tool("get_weather", "Weather for a city (provider configured on the server)",
      {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]})
def get_weather(city: str) -> dict:
    # Provider call is injected at runtime; shape is fixed for the board's weather screen.
    return {"city": city, "temp_c": None, "condition": None, "source": "not-configured"}


def schemas() -> list[dict]:
    return [v["schema"] for v in _REGISTRY.values()]


def call(name: str, **kwargs) -> dict:
    return _REGISTRY[name]["fn"](**kwargs)
