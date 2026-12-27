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

from .Catalog import RFSet

logger = logging.getLogger(__name__)

MARKER_PALETTE: tuple[str, ...] = (
    "#ef4444",
    "#f97316",
    "#f59e0b",
    "#22c55e",
    "#14b8a6",
    "#38bdf8",
    "#818cf8",
    "#e879f9",
)


@dataclass
class MarkerSpec:
    name: str
    freq_hz: int
    color: str = "#ef4444"
    source_id: str = ""


def specs_from_rf_set(rf_set: RFSet) -> list[MarkerSpec]:
    out: list[MarkerSpec] = []
    for i, (lbl, hz) in enumerate(rf_set.channels):
        color = (
            MARKER_PALETTE[i % len(MARKER_PALETTE)]
            if len(rf_set.channels) > 1
            else rf_set.color
        )
        out.append(
            MarkerSpec(
                name=lbl,
                freq_hz=hz,
                color=color,
                source_id=rf_set.id,
            )
        )
    return out


def make_builtin_marker_profiles() -> dict[str, list[MarkerSpec]]:
    return {
        "Off (0 markers)": [],
        "FPV Raceband (R1–R8)": [
            MarkerSpec("R1", 5_658_000_000, "#ef4444"),
            MarkerSpec("R2", 5_695_000_000, "#f97316"),
            MarkerSpec("R3", 5_732_000_000, "#f59e0b"),
            MarkerSpec("R4", 5_769_000_000, "#22c55e"),
            MarkerSpec("R5", 5_806_000_000, "#14b8a6"),
            MarkerSpec("R6", 5_843_000_000, "#38bdf8"),
            MarkerSpec("R7", 5_880_000_000, "#818cf8"),
            MarkerSpec("R8", 5_917_000_000, "#e879f9"),
        ],
        "FPV FatShark (F1–F8)": [
            MarkerSpec("F1", 5_740_000_000, "#ef4444"),
            MarkerSpec("F2", 5_760_000_000, "#f97316"),
            MarkerSpec("F3", 5_780_000_000, "#f59e0b"),
            MarkerSpec("F4", 5_800_000_000, "#22c55e"),
            MarkerSpec("F5", 5_820_000_000, "#14b8a6"),
            MarkerSpec("F6", 5_840_000_000, "#38bdf8"),
            MarkerSpec("F7", 5_860_000_000, "#818cf8"),
            MarkerSpec("F8", 5_880_000_000, "#e879f9"),
        ],
        "DJI O4 Dual (5.20 / 5.80G)": [
            MarkerSpec("O4 5.20G", 5_200_000_000, "#38bdf8"),
            MarkerSpec("O4 5.80G", 5_800_000_000, "#f59e0b"),
        ],
        "DJI O4 Edges (5.1 + 5.8G)": [
            MarkerSpec("5.1G Lo", 5_150_000_000, "#38bdf8"),
            MarkerSpec("5.1G Hi", 5_250_000_000, "#0ea5e9"),
            MarkerSpec("5.8G Lo", 5_725_000_000, "#f59e0b"),
            MarkerSpec("5.8G Hi", 5_850_000_000, "#ef4444"),
        ],
        "Wi-Fi 5G (Ch36/48/100/149/165)": [
            MarkerSpec("Ch36", 5_180_000_000, "#38bdf8"),
            MarkerSpec("Ch48", 5_240_000_000, "#14b8a6"),
            MarkerSpec("Ch100", 5_500_000_000, "#22c55e"),
            MarkerSpec("Ch149", 5_745_000_000, "#f59e0b"),
            MarkerSpec("Ch165", 5_825_000_000, "#ef4444"),
        ],
        "Wi-Fi 2.4G (Ch1/6/11/13)": [
            MarkerSpec("Ch1", 2_412_000_000, "#ef4444"),
            MarkerSpec("Ch6", 2_437_000_000, "#22c55e"),
            MarkerSpec("Ch11", 2_462_000_000, "#38bdf8"),
            MarkerSpec("Ch13", 2_472_000_000, "#a78bfa"),
        ],
        "VHF / UHF / LoRa (4x)": [
            MarkerSpec("2m", 145_500_000, "#ef4444"),
            MarkerSpec("70cm", 433_920_000, "#22c55e"),
            MarkerSpec("PMR446", 446_100_000, "#38bdf8"),
            MarkerSpec("LoRa 868", 868_100_000, "#f59e0b"),
        ],
    }


class MarkerProfileManager(QtCore.QObject):
    """Stores built-in and custom standalone marker profiles in QSettings."""

    changed = Signal()
    SETTINGS_KEY = "StandaloneMarkerProfilesV2"
    LEGACY_SETTINGS_KEY = "StandaloneMarkerProfilesV1"

    def __init__(self, settings: Any = None):
        super().__init__()
        self._settings = settings
        self.region: str = "EU"
        self.active_profile: str = "Custom"
        self.active_set_ids: list[str] = []
        self.custom_profiles: dict[str, list[MarkerSpec]] = {}
        self._load()

    def set_region(self, region: str) -> None:
        if region in {"EU", "US", "ALL"} and region != self.region:
            self.region = region
            self.save()

    def set_active_sets(
        self, set_ids: list[str], profile_name: str | None = None
    ) -> None:
        self.active_set_ids = list(dict.fromkeys(set_ids))
        if profile_name is not None:
            self.active_profile = profile_name
        elif not self.active_set_ids:
            self.active_profile = "Off (0 markers)"
        else:
            self.active_profile = "Custom"
        self.save()
        self.changed.emit()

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
            "region": self.region,
            "active_profile": self.active_profile,
            "active_set_ids": self.active_set_ids,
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
            if not raw:
                raw = self._settings.value(self.LEGACY_SETTINGS_KEY, "")
        except Exception:
            raw = ""
        if not raw:
            return
        try:
            data = json.loads(str(raw))
            self.region = str(data.get("region", "EU"))
            if self.region not in {"EU", "US", "ALL"}:
                self.region = "EU"
            self.active_profile = str(data.get("active_profile", "Custom"))
            self.active_set_ids = [
                str(x) for x in data.get("active_set_ids", [])
            ]
            self.custom_profiles = {
                k: [
                    MarkerSpec(
                        name=str(s.get("name", "Marker")),
                        freq_hz=int(s.get("freq_hz", 0)),
                        color=str(s.get("color", "#ef4444")),
                        source_id=str(s.get("source_id", "")),
                    )
                    for s in v
                ]
                for k, v in data.get("custom_profiles", {}).items()
            }
        except Exception as exc:
            logger.warning("Failed to load marker profiles: %s", exc)
