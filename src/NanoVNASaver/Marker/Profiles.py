#  NanoVNASaver
#
#  Standalone marker profiles (built-in + user-saved) with QSettings persistence.
#  SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import copy
import json
import logging
from dataclasses import asdict, dataclass
from typing import Any

from PySide6 import QtCore
from PySide6.QtCore import Signal

logger = logging.getLogger(__name__)


@dataclass
class MarkerSpec:
    name: str
    freq_hz: int
    color: str = "#ef4444"


def make_builtin_marker_profiles() -> dict[str, list[MarkerSpec]]:
    return {
        "DJI O4 (5.18 / 5.24 / 5.80G)": [
            MarkerSpec("O4 5.18G", 5_180_000_000, "#38bdf8"),
            MarkerSpec("O4 5.24G", 5_240_000_000, "#22c55e"),
            MarkerSpec("O4 5.80G", 5_800_000_000, "#f59e0b"),
        ],
        "FPV Raceband (R1 / R4 / R8)": [
            MarkerSpec("R1", 5_658_000_000, "#ef4444"),
            MarkerSpec("R4", 5_769_000_000, "#22c55e"),
            MarkerSpec("R8", 5_917_000_000, "#38bdf8"),
        ],
        "Wi-Fi 5G (Ch36 / 100 / 149)": [
            MarkerSpec("Ch36", 5_180_000_000, "#38bdf8"),
            MarkerSpec("Ch100", 5_500_000_000, "#22c55e"),
            MarkerSpec("Ch149", 5_745_000_000, "#f59e0b"),
        ],
        "Wi-Fi 2.4G (Ch1 / 6 / 13)": [
            MarkerSpec("Ch1", 2_412_000_000, "#ef4444"),
            MarkerSpec("Ch6", 2_437_000_000, "#22c55e"),
            MarkerSpec("Ch13", 2_472_000_000, "#38bdf8"),
        ],
        "VHF / UHF (2m / 70cm / 868)": [
            MarkerSpec("2m", 145_500_000, "#ef4444"),
            MarkerSpec("70cm", 433_920_000, "#22c55e"),
            MarkerSpec("LoRa 868", 868_100_000, "#f59e0b"),
        ],
    }


class MarkerProfileManager(QtCore.QObject):
    """Stores built-in and custom standalone marker profiles in QSettings."""

    changed = Signal()
    SETTINGS_KEY = "StandaloneMarkerProfilesV1"

    def __init__(self, settings: Any = None):
        super().__init__()
        self._settings = settings
        self.active_profile: str = "Custom"
        self.custom_profiles: dict[str, list[MarkerSpec]] = {}
        self._load()

    def builtin_names(self) -> list[str]:
        return list(make_builtin_marker_profiles().keys())

    def profile_names(self) -> list[str]:
        builtins = self.builtin_names()
        extras = [k for k in self.custom_profiles if k not in builtins]
        return builtins + extras

    def is_custom(self, name: str) -> bool:
        return name in self.custom_profiles

    def get_profile(self, name: str) -> list[MarkerSpec] | None:
        if name in self.custom_profiles:
            return copy.deepcopy(self.custom_profiles[name])
        builtins = make_builtin_marker_profiles()
        if name in builtins:
            return copy.deepcopy(builtins[name])
        return None

    def set_active(self, name: str) -> None:
        self.active_profile = name
        self.save()
        self.changed.emit()

    def save_profile(self, name: str, specs: list[MarkerSpec]) -> None:
        clean = name.strip()
        if not clean or clean == "Custom":
            return
        self.custom_profiles[clean] = copy.deepcopy(specs)
        self.active_profile = clean
        self.save()
        self.changed.emit()

    def delete_profile(self, name: str) -> bool:
        if name not in self.custom_profiles:
            return False
        del self.custom_profiles[name]
        if self.active_profile == name:
            self.active_profile = "Custom"
        self.save()
        self.changed.emit()
        return True

    def save(self) -> None:
        if self._settings is None:
            return
        payload = {
            "active_profile": self.active_profile,
            "custom_profiles": {
                k: [asdict(s) for s in v]
                for k, v in self.custom_profiles.items()
            },
        }
        try:
            self._settings.setValue(self.SETTINGS_KEY, json.dumps(payload))
        except Exception as exc:
            logger.warning("Failed to save marker profiles: %s", exc)

    def _load(self) -> None:
        if self._settings is None:
            return
        try:
            raw = self._settings.value(self.SETTINGS_KEY, "")
        except Exception:
            raw = ""
        if not raw:
            return
        try:
            data = json.loads(str(raw))
            self.active_profile = str(data.get("active_profile", "Custom"))
            self.custom_profiles = {
                k: [
                    MarkerSpec(
                        name=str(s.get("name", "Marker")),
                        freq_hz=int(s.get("freq_hz", 0)),
                        color=str(s.get("color", "#ef4444")),
                    )
                    for s in v
                ]
                for k, v in data.get("custom_profiles", {}).items()
            }
        except Exception as exc:
            logger.warning("Failed to load marker profiles: %s", exc)
