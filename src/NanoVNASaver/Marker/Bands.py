#  NanoVNASaver
#
#  Configurable marker bands, channel overlays (e.g. DJI O4 dual-band,
#  Analog FPV Raceband R1-R8), and per-band antenna matching statistics.
#  SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import copy
import json
import logging
import math
from dataclasses import asdict, dataclass, field
from typing import Any

from PySide6 import QtCore
from PySide6.QtCore import Signal

from ..RFTools import Datapoint
from .Catalog import RFSet, get_rf_set

logger = logging.getLogger(__name__)


@dataclass
class ChannelMarker:
    label: str
    freq_hz: int
    color: str = "#38bdf8"
    enabled: bool = True


@dataclass
class MarkerBand:
    name: str
    start_hz: int
    stop_hz: int
    color: str = "#3b82f6"
    enabled: bool = True
    channels: list[ChannelMarker] = field(default_factory=list)
    source_id: str = ""


@dataclass
class ChannelReading:
    label: str
    target_freq_hz: int
    measured_freq_hz: int
    swr: float
    rl_db: float
    r_ohm: float
    x_ohm: float
    in_range: bool


@dataclass
class BandStats:
    band: MarkerBand
    points_count: int
    min_swr: float = 0.0
    min_swr_freq: int = 0
    max_swr: float = 0.0
    max_swr_freq: int = 0
    avg_swr: float = 0.0
    best_rl_db: float = 0.0
    worst_rl_db: float = 0.0
    worst_mismatch_loss_db: float = 0.0
    worst_reflected_pct: float = 0.0
    pct_under_15: float = 0.0
    pct_under_20: float = 0.0
    grade: str = "NO DATA"
    channels: list[ChannelReading] = field(default_factory=list)


DJI_O4_51G_CHANNELS: tuple[tuple[str, int], ...] = (
    ("Ch36", 5_180_000_000),
    ("Ch40", 5_200_000_000),
    ("Ch44", 5_220_000_000),
    ("Ch48", 5_240_000_000),
)

DJI_O4_58G_CHANNELS: tuple[tuple[str, int], ...] = (
    ("Ch1", 5_768_500_000),
    ("Ch2", 5_789_500_000),
    ("40/60", 5_794_500_000),
    ("Ch3", 5_814_500_000),
)

RACEBAND_CHANNELS: tuple[tuple[str, int], ...] = (
    ("R1", 5_658_000_000),
    ("R2", 5_695_000_000),
    ("R3", 5_732_000_000),
    ("R4", 5_769_000_000),
    ("R5", 5_806_000_000),
    ("R6", 5_843_000_000),
    ("R7", 5_880_000_000),
    ("R8", 5_917_000_000),
)

FATSHARK_CHANNELS: tuple[tuple[str, int], ...] = (
    ("F1", 5_740_000_000),
    ("F2", 5_760_000_000),
    ("F3", 5_780_000_000),
    ("F4", 5_800_000_000),
    ("F5", 5_820_000_000),
    ("F6", 5_840_000_000),
    ("F7", 5_860_000_000),
    ("F8", 5_880_000_000),
)

WIFI_UNII1_CHANNELS: tuple[tuple[str, int], ...] = (
    ("Ch36", 5_180_000_000),
    ("Ch40", 5_200_000_000),
    ("Ch44", 5_220_000_000),
    ("Ch48", 5_240_000_000),
)

WIFI_UNII2_CHANNELS: tuple[tuple[str, int], ...] = (
    ("Ch52", 5_260_000_000),
    ("Ch64", 5_320_000_000),
    ("Ch100", 5_500_000_000),
    ("Ch140", 5_700_000_000),
)

WIFI_UNII3_CHANNELS: tuple[tuple[str, int], ...] = (
    ("Ch149", 5_745_000_000),
    ("Ch157", 5_785_000_000),
    ("Ch165", 5_825_000_000),
)

WIFI_24G_CHANNELS: tuple[tuple[str, int], ...] = (
    ("Ch1", 2_412_000_000),
    ("Ch6", 2_437_000_000),
    ("Ch11", 2_462_000_000),
    ("Ch13", 2_472_000_000),
)

DEFAULT_BAND_COLORS: tuple[str, ...] = (
    "#38bdf8",  # cyan/sky
    "#f59e0b",  # amber
    "#22c55e",  # emerald
    "#a78bfa",  # violet
    "#fb7185",  # rose
    "#14b8a6",  # teal
)


def _channels(
    specs: tuple[tuple[str, int], ...], color: str
) -> list[ChannelMarker]:
    return [
        ChannelMarker(label=lbl, freq_hz=f, color=color, enabled=True)
        for lbl, f in specs
    ]


def band_from_rf_set(rf_set: RFSet) -> MarkerBand:
    return MarkerBand(
        name=rf_set.name,
        start_hz=rf_set.start_hz,
        stop_hz=rf_set.stop_hz,
        color=rf_set.color,
        enabled=True,
        channels=_channels(rf_set.channels, rf_set.color),
        source_id=rf_set.id,
    )


def _bands_for_ids(*set_ids: str) -> list[MarkerBand]:
    out: list[MarkerBand] = []
    for sid in set_ids:
        rf_set = get_rf_set(sid)
        if rf_set is not None:
            out.append(band_from_rf_set(rf_set))
    return out


def make_builtin_profiles() -> dict[str, list[MarkerBand]]:
    return {
        "Off": [],
        "DJI O4 (5.1 + 5.8 GHz)": _bands_for_ids("o4_51g", "o4_58g"),
        "FPV 5.8G Raceband (R1-R8)": _bands_for_ids("fpv_raceband"),
        "FPV 5.8G FatShark (F1-F8)": _bands_for_ids("fpv_fatshark"),
        "Wi-Fi 5 GHz (U-NII 1/2/3)": _bands_for_ids(
            "wifi_5g_unii1", "wifi_5g_unii2", "wifi_5g_unii3"
        ),
        "Dual-Band 2.4 + 5.8 GHz": _bands_for_ids("wifi_24g", "wifi_5g_unii3"),
    }


def _safe_swr(dp: Datapoint) -> float:
    mag = abs(dp.z)
    if mag >= 0.9999:
        return 99.9
    return min(99.9, (1.0 + mag) / (1.0 - mag))


def _safe_rl_db(dp: Datapoint) -> float:
    mag = abs(dp.z)
    return 20.0 * math.log10(max(mag, 1e-6))


def _grade_for_swr(max_swr: float) -> str:
    if max_swr <= 1.5:
        return "EXCELLENT"
    if max_swr <= 2.0:
        return "GOOD"
    if max_swr <= 2.5:
        return "FAIR"
    return "POOR"


def compute_band_stats(
    bands: list[MarkerBand], s11: list[Datapoint]
) -> list[BandStats]:
    results: list[BandStats] = []
    f_lo = s11[0].freq if s11 else 0
    f_hi = s11[-1].freq if s11 else 0

    for band in bands:
        if not band.enabled:
            continue

        in_band = [dp for dp in s11 if band.start_hz <= dp.freq <= band.stop_hz]

        # Channel readings (nearest sweep point if channel lies inside sweep)
        ch_readings: list[ChannelReading] = []
        for ch in band.channels:
            if not ch.enabled:
                continue
            if s11 and f_lo <= ch.freq_hz <= f_hi:
                nearest = min(s11, key=lambda d: abs(d.freq - ch.freq_hz))
                imp = nearest.impedance()
                ch_readings.append(
                    ChannelReading(
                        label=ch.label,
                        target_freq_hz=ch.freq_hz,
                        measured_freq_hz=nearest.freq,
                        swr=_safe_swr(nearest),
                        rl_db=_safe_rl_db(nearest),
                        r_ohm=imp.real,
                        x_ohm=imp.imag,
                        in_range=True,
                    )
                )
            else:
                ch_readings.append(
                    ChannelReading(
                        label=ch.label,
                        target_freq_hz=ch.freq_hz,
                        measured_freq_hz=0,
                        swr=0.0,
                        rl_db=0.0,
                        r_ohm=0.0,
                        x_ohm=0.0,
                        in_range=False,
                    )
                )

        if not in_band:
            results.append(
                BandStats(
                    band=band,
                    points_count=0,
                    grade="OUT OF SWEEP",
                    channels=ch_readings,
                )
            )
            continue

        swrs = [(_safe_swr(dp), dp) for dp in in_band]
        min_swr, min_dp = min(swrs, key=lambda item: item[0])
        max_swr, max_dp = max(swrs, key=lambda item: item[0])
        avg_swr = sum(s for s, _ in swrs) / len(swrs)

        best_rl = _safe_rl_db(min_dp)
        worst_rl = _safe_rl_db(max_dp)
        worst_gamma = min(0.9999, abs(max_dp.z))
        worst_refl_pct = (worst_gamma * worst_gamma) * 100.0
        worst_ml_db = -10.0 * math.log10(
            max(1e-6, 1.0 - worst_gamma * worst_gamma)
        )

        n = len(swrs)
        pct_15 = 100.0 * sum(1 for s, _ in swrs if s <= 1.5) / n
        pct_20 = 100.0 * sum(1 for s, _ in swrs if s <= 2.0) / n

        results.append(
            BandStats(
                band=band,
                points_count=n,
                min_swr=min_swr,
                min_swr_freq=min_dp.freq,
                max_swr=max_swr,
                max_swr_freq=max_dp.freq,
                avg_swr=avg_swr,
                best_rl_db=best_rl,
                worst_rl_db=worst_rl,
                worst_mismatch_loss_db=worst_ml_db,
                worst_reflected_pct=worst_refl_pct,
                pct_under_15=pct_15,
                pct_under_20=pct_20,
                grade=_grade_for_swr(max_swr),
                channels=ch_readings,
            )
        )
    return results


class MarkerBandManager(QtCore.QObject):
    """Holds active marker bands & profiles, persists to QSettings, notifies charts/UI."""

    changed = Signal()

    SETTINGS_KEY = "MarkerBandConfigV3"
    LEGACY_KEYS = ("MarkerBandConfigV2", "MarkerBandConfigV1")

    def __init__(self, settings: Any = None):
        super().__init__()
        self._settings = settings
        self.region: str = "EU"
        self.show_on_charts: bool = True
        self.show_channel_lines: bool = True
        self.active_profile: str = "DJI O4 (5.1 + 5.8 GHz)"
        self.custom_profiles: dict[str, list[MarkerBand]] = {}
        self.bands: list[MarkerBand] = []
        self._load()

    def active_summary(self) -> str:
        enabled = [b for b in self.bands if b.enabled]
        if not enabled:
            return "Off"
        if len(enabled) == 1:
            return enabled[0].name
        if len(enabled) == 2:
            n0 = enabled[0].name
            n1 = enabled[1].name
            combined = f"{n0} + {n1}"
            if len(combined) <= 34:
                return combined
        return f"{len(enabled)} bands active"

    def active_short_summary(self) -> str:
        enabled = [b for b in self.bands if b.enabled]
        if not enabled:
            return "Off"
        if len(enabled) == 1:
            name = enabled[0].name
            return name if len(name) <= 18 else f"{name[:17]}…"
        words0 = enabled[0].name.split()
        prefix = " ".join(words0[:2])
        if prefix and all(b.name.startswith(prefix) for b in enabled):
            return f"{prefix} ({len(enabled)})"
        return f"{len(enabled)} bands"

    def active_tooltip(self) -> str:
        enabled = [b for b in self.bands if b.enabled]
        if not enabled:
            return "No active bands (click to configure)"
        return "\n".join(
            f"• {b.name} ({len(b.channels)} ch)" for b in enabled
        )

    def set_region(self, region: str) -> None:
        if region in {"EU", "US", "ALL"} and region != self.region:
            self.region = region
            self.save()

    def delete_custom_profile(self, name: str) -> bool:
        if name not in self.custom_profiles:
            return False
        del self.custom_profiles[name]
        if self.active_profile == name:
            self.active_profile = "Custom"
        self.save()
        self.changed.emit()
        return True

    def profile_names(self) -> list[str]:
        builtins = list(make_builtin_profiles().keys())
        extras = [k for k in self.custom_profiles if k not in builtins]
        return builtins + extras

    def active_bands(self) -> list[MarkerBand]:
        if not self.show_on_charts:
            return []
        return [b for b in self.bands if b.enabled]

    def active_channels(self) -> list[tuple[MarkerBand, ChannelMarker]]:
        if not (self.show_on_charts and self.show_channel_lines):
            return []
        out: list[tuple[MarkerBand, ChannelMarker]] = []
        for b in self.bands:
            if not b.enabled:
                continue
            for ch in b.channels:
                if ch.enabled:
                    out.append((b, ch))
        return out

    def load_profile(self, name: str) -> None:
        builtins = make_builtin_profiles()
        if name in self.custom_profiles:
            self.bands = copy.deepcopy(self.custom_profiles[name])
            self.active_profile = name
        elif name in builtins:
            self.bands = copy.deepcopy(builtins[name])
            self.active_profile = name
        else:
            return
        self.save()
        self.changed.emit()

    def save_as_profile(self, name: str) -> None:
        clean = name.strip()
        if not clean or clean == "Off":
            return
        self.custom_profiles[clean] = copy.deepcopy(self.bands)
        self.active_profile = clean
        self.save()
        self.changed.emit()

    def set_bands(
        self, bands: list[MarkerBand], profile_name: str | None = None
    ) -> None:
        self.bands = copy.deepcopy(bands)
        if profile_name is not None:
            self.active_profile = profile_name
        else:
            self.active_profile = "Custom"
        self.save()
        self.changed.emit()

    def set_visibility(self, show_bands: bool, show_channels: bool) -> None:
        self.show_on_charts = bool(show_bands)
        self.show_channel_lines = bool(show_channels)
        self.save()
        self.changed.emit()

    def combined_span(self, pad_percent: int = 15) -> tuple[int, int] | None:
        enabled = [
            b for b in self.bands if b.enabled and b.stop_hz > b.start_hz
        ]
        if not enabled:
            return None
        lo = min(b.start_hz for b in enabled)
        hi = max(b.stop_hz for b in enabled)
        span = hi - lo
        pad = round(span * pad_percent / 100)
        return max(50_000, lo - pad), min(6_300_000_000, hi + pad)

    def compute_stats(self, s11: list[Datapoint]) -> list[BandStats]:
        return compute_band_stats(self.bands, s11)

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------
    @staticmethod
    def _band_from_dict(d: dict[str, Any]) -> MarkerBand:
        chs = [
            ChannelMarker(
                label=str(c.get("label", "")),
                freq_hz=int(c.get("freq_hz", 0)),
                color=str(c.get("color", d.get("color", "#38bdf8"))),
                enabled=bool(c.get("enabled", True)),
            )
            for c in d.get("channels", [])
        ]
        return MarkerBand(
            name=str(d.get("name", "Band")),
            start_hz=int(d.get("start_hz", 0)),
            stop_hz=int(d.get("stop_hz", 0)),
            color=str(d.get("color", "#38bdf8")),
            enabled=bool(d.get("enabled", True)),
            channels=chs,
            source_id=str(d.get("source_id", "")),
        )

    def save(self) -> None:
        if self._settings is None:
            return
        payload = {
            "region": self.region,
            "active_profile": self.active_profile,
            "show_on_charts": self.show_on_charts,
            "show_channel_lines": self.show_channel_lines,
            "bands": [asdict(b) for b in self.bands],
            "custom_profiles": {
                k: [asdict(b) for b in v]
                for k, v in self.custom_profiles.items()
            },
        }
        try:
            self._settings.setValue(self.SETTINGS_KEY, json.dumps(payload))
        except Exception as exc:
            logger.warning("Failed to save marker bands: %s", exc)

    def _load(self) -> None:
        builtins = make_builtin_profiles()
        raw = None
        migrated = False
        if self._settings is not None:
            try:
                raw = self._settings.value(self.SETTINGS_KEY, "")
                if not raw:
                    for key in self.LEGACY_KEYS:
                        raw = self._settings.value(key, "")
                        if raw:
                            migrated = True
                            break
            except Exception:
                raw = None
        if raw:
            try:
                data = json.loads(str(raw))
                self.region = str(data.get("region", "EU"))
                if self.region not in {"EU", "US", "ALL"}:
                    self.region = "EU"
                self.active_profile = str(
                    data.get("active_profile", "DJI O4 (5.1 + 5.8 GHz)")
                )
                self.show_on_charts = bool(data.get("show_on_charts", True))
                self.show_channel_lines = bool(
                    data.get("show_channel_lines", True)
                )
                self.custom_profiles = {
                    k: [self._band_from_dict(b) for b in v]
                    for k, v in data.get("custom_profiles", {}).items()
                }
                # Normalize en-dash legacy profile names to hyphen
                norm_prof = self.active_profile.replace("\u2013", "-")
                if (
                    migrated
                    and norm_prof in builtins
                    and norm_prof not in self.custom_profiles
                ):
                    self.active_profile = norm_prof
                    self.bands = copy.deepcopy(builtins[norm_prof])
                    self.save()
                else:
                    self.bands = [
                        self._band_from_dict(b) for b in data.get("bands", [])
                    ]
                    if migrated:
                        self.save()
                return
            except Exception as exc:
                logger.warning(
                    "Failed to load marker bands, using defaults: %s", exc
                )
        self.active_profile = "DJI O4 (5.1 + 5.8 GHz)"
        self.bands = copy.deepcopy(builtins[self.active_profile])
