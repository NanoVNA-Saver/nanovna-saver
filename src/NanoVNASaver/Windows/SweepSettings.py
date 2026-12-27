#  NanoVNASaver
#
#  A python program to view and export Touchstone data from a NanoVNA
#  Copyright (C) 2019, 2020  Rune B. Broberg
#  Copyright (C) 2020,2021 NanoVNA-Saver Authors
#
#  This program is free software: you can redistribute it and/or modify
#  it under the terms of the GNU General Public License as published by
#  the Free Software Foundation, either version 3 of the License, or
#  (at your option) any later version.
#
#  This program is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#  GNU General Public License for more details.
#
#  You should have received a copy of the GNU General Public License
#  along with this program.  If not, see <https://www.gnu.org/licenses/>.
import logging
from dataclasses import dataclass
from functools import partial
from typing import TYPE_CHECKING

from PySide6 import QtCore, QtGui, QtWidgets
from PySide6.QtCore import Qt, Signal

from ..Formatting import (
    format_frequency_short,
    format_frequency_sweep,
)
from ..Settings.Sweep import SweepMode
from .ui import get_window_icon

if TYPE_CHECKING:
    from ..NanoVNASaver.NanoVNASaver import NanoVNASaver as vna_app

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class BandPreset:
    name: str
    start_hz: int
    stop_hz: int
    category: str
    keywords: str = ""


BUILTIN_PRESETS: tuple[BandPreset, ...] = (
    # ISM / Wi-Fi / FPV / IoT
    BandPreset(
        "Wi-Fi 2.4 GHz",
        2_400_000_000,
        2_495_000_000,
        "ISM / Wi-Fi",
        "wlan bt ble 2.4g",
    ),
    BandPreset(
        "Wi-Fi 5 GHz", 5_150_000_000, 5_850_000_000, "ISM / Wi-Fi", "wlan 5g"
    ),
    BandPreset(
        "FPV 5.8 GHz",
        5_645_000_000,
        5_945_000_000,
        "ISM / Wi-Fi",
        "5.8g drone video",
    ),
    BandPreset(
        "5 – 6 GHz", 5_000_000_000, 6_000_000_000, "ISM / Wi-Fi", "5g 6g wide"
    ),
    BandPreset(
        "LoRa 433 EU",
        433_050_000,
        434_790_000,
        "ISM / Wi-Fi",
        "ism 433 meshtastic",
    ),
    BandPreset(
        "LoRa 868 EU",
        863_000_000,
        870_000_000,
        "ISM / Wi-Fi",
        "ism 868 meshtastic",
    ),
    BandPreset(
        "LoRa 915 US", 902_000_000, 928_000_000, "ISM / Wi-Fi", "ism 915 33cm"
    ),
    BandPreset(
        "PMR446", 446_000_000, 446_200_000, "ISM / Wi-Fi", "pmr uhf walkie"
    ),
    BandPreset(
        "ADS-B 1090",
        1_070_000_000,
        1_110_000_000,
        "ISM / Wi-Fi",
        "adsb 1090 aircraft",
    ),
    BandPreset(
        "GPS L1", 1_555_000_000, 1_595_000_000, "ISM / Wi-Fi", "gnss 1575"
    ),
    BandPreset(
        "FM Radio", 87_500_000, 108_000_000, "ISM / Wi-Fi", "broadcast vhf"
    ),
    BandPreset(
        "Full LiteVNA", 50_000, 6_300_000_000, "ISM / Wi-Fi", "wide all max"
    ),
    # VHF / UHF / SHF HAM
    BandPreset("6 m", 50_000_000, 52_000_000, "VHF / UHF / SHF", "50mhz ham"),
    BandPreset("4 m", 70_000_000, 70_500_000, "VHF / UHF / SHF", "70mhz ham"),
    BandPreset(
        "2 m", 144_000_000, 146_000_000, "VHF / UHF / SHF", "145mhz vhf ham"
    ),
    BandPreset(
        "70 cm", 430_000_000, 440_000_000, "VHF / UHF / SHF", "435mhz uhf ham"
    ),
    BandPreset(
        "23 cm", 1_240_000_000, 1_300_000_000, "VHF / UHF / SHF", "1.2g ham"
    ),
    BandPreset(
        "13 cm", 2_300_000_000, 2_450_000_000, "VHF / UHF / SHF", "2.4g ham"
    ),
    BandPreset(
        "9 cm", 3_400_000_000, 3_475_000_000, "VHF / UHF / SHF", "3.4g ham"
    ),
    BandPreset(
        "6 cm / 5 cm",
        5_650_000_000,
        5_850_000_000,
        "VHF / UHF / SHF",
        "5.7g 5.8g ham",
    ),
    # HF HAM
    BandPreset("160 m", 1_810_000, 2_000_000, "HF", "1.8mhz ham"),
    BandPreset("80 m", 3_500_000, 3_800_000, "HF", "3.5mhz ham"),
    BandPreset("60 m", 5_351_500, 5_366_500, "HF", "5.3mhz ham"),
    BandPreset("40 m", 7_000_000, 7_200_000, "HF", "7mhz ham"),
    BandPreset("30 m", 10_100_000, 10_150_000, "HF", "10mhz ham"),
    BandPreset("20 m", 14_000_000, 14_350_000, "HF", "14mhz ham"),
    BandPreset("17 m", 18_068_000, 18_168_000, "HF", "18mhz ham"),
    BandPreset("15 m", 21_000_000, 21_450_000, "HF", "21mhz ham"),
    BandPreset("12 m", 24_890_000, 24_990_000, "HF", "24mhz ham"),
    BandPreset("10 m", 28_000_000, 29_700_000, "HF", "28mhz cb ham"),
    BandPreset("CB 27 MHz", 26_965_000, 27_405_000, "HF", "11m cb"),
    BandPreset("HF 1–30 MHz", 1_000_000, 30_000_000, "HF", "kv all hf"),
)

CATEGORIES = ("ISM / Wi-Fi", "VHF / UHF / SHF", "HF", "All")

UNITS: tuple[tuple[str, float], ...] = (
    ("Hz", 1.0),
    ("kHz", 1e3),
    ("MHz", 1e6),
    ("GHz", 1e9),
)


class _CommaFriendlySpinBox(QtWidgets.QDoubleSpinBox):
    """QDoubleSpinBox that accepts both '.' and ',' as decimal separator."""

    def keyPressEvent(self, event: QtGui.QKeyEvent) -> None:
        if event.text() == ",":
            dec = self.locale().decimalPoint()
            if dec != ",":
                event = QtGui.QKeyEvent(
                    event.type(),
                    Qt.Key.Key_Period,
                    event.modifiers(),
                    dec,
                )
        super().keyPressEvent(event)


class FrequencySpinWidget(QtWidgets.QWidget):
    """Numeric frequency input paired with an explicit Hz/kHz/MHz/GHz unit picker."""

    valueChanged = Signal(object)  # noqa: N815

    def __init__(self, initial_hz: int = 100_000_000, parent=None):
        super().__init__(parent)
        self._block = False

        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        self.spin = _CommaFriendlySpinBox()
        self.spin.setRange(0.0, 9_999_999_999.0)
        self.spin.setDecimals(4)
        self.spin.setSingleStep(1.0)
        self.spin.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.spin.setMinimumWidth(120)
        self.spin.setKeyboardTracking(False)
        self.spin.valueChanged.connect(self._emit_changed)

        self.unit = QtWidgets.QComboBox()
        for label, mult in UNITS:
            self.unit.addItem(label, mult)
        self.unit.setFixedWidth(68)
        self.unit.currentIndexChanged.connect(self._on_unit_changed)

        layout.addWidget(self.spin, 1)
        layout.addWidget(self.unit)

        self.set_hz(initial_hz)

    def _on_unit_changed(self) -> None:
        # Keep the numeric value as typed (e.g. typing 5.65 then picking GHz -> 5.65 GHz)
        self._update_step_for_unit()
        self._emit_changed()

    def _update_step_for_unit(self) -> None:
        label = self.unit.currentText()
        if label == "GHz":
            self.spin.setDecimals(4)
            self.spin.setSingleStep(0.05)
        elif label == "MHz":
            self.spin.setDecimals(3)
            self.spin.setSingleStep(1.0)
        elif label == "kHz":
            self.spin.setDecimals(2)
            self.spin.setSingleStep(10.0)
        else:
            self.spin.setDecimals(0)
            self.spin.setSingleStep(1000.0)

    def _emit_changed(self) -> None:
        if not self._block:
            self.valueChanged.emit(self.hz())

    def hz(self) -> int:
        mult = float(self.unit.currentData())
        return max(0, round(self.spin.value() * mult))

    def set_hz(self, hz: int) -> None:
        hz = max(0, int(hz))
        if hz >= 1_000_000_000:
            unit_idx = 3
        elif hz >= 1_000_000:
            unit_idx = 2
        elif hz >= 1_000:
            unit_idx = 1
        else:
            unit_idx = 0

        self._block = True
        self.unit.setCurrentIndex(unit_idx)
        self._update_step_for_unit()
        mult = float(self.unit.currentData())
        self.spin.setValue(hz / mult)
        self._block = False


class _PresetButton(QtWidgets.QPushButton):
    doubleClicked = Signal()  # noqa: N815

    def mouseDoubleClickEvent(self, event: QtGui.QMouseEvent) -> None:
        self.doubleClicked.emit()
        super().mouseDoubleClickEvent(event)


class SweepSettingsWindow(QtWidgets.QWidget):
    def __init__(self, app: "vna_app"):
        super().__init__()
        self.app = app
        self.padding = 0
        self._selected_preset: BandPreset | None = None
        self._active_category = CATEGORIES[0]
        self._center_span_mode = False
        self._syncing = False
        self._preset_buttons: list[tuple[BandPreset, _PresetButton]] = []

        self.setWindowTitle("Sweep settings")
        self.setWindowIcon(get_window_icon())
        self.resize(740, 620)

        QtGui.QShortcut(QtCore.Qt.Key.Key_Escape, self, self.hide)

        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)

        root.addWidget(self._build_presets_box(), 1)
        root.addWidget(self._build_frequency_box())
        root.addWidget(self._build_options_box())

        self._power_box = QtWidgets.QGroupBox("TX Power")
        self._power_layout = QtWidgets.QFormLayout(self._power_box)
        self._power_layout.setContentsMargins(10, 8, 10, 8)
        self._power_box.setVisible(False)
        root.addWidget(self._power_box)

        root.addLayout(self._build_footer())

        self._rebuild_preset_grid()
        self._sync_from_app()

    # ------------------------------------------------------------------
    # Presets section
    # ------------------------------------------------------------------
    def _build_presets_box(self) -> QtWidgets.QGroupBox:
        box = QtWidgets.QGroupBox(
            "Band presets  (click = fill, double-click = apply & sweep)"
        )
        layout = QtWidgets.QVBoxLayout(box)
        layout.setSpacing(8)

        top_bar = QtWidgets.QHBoxLayout()
        top_bar.setSpacing(6)

        self._cat_group = QtWidgets.QButtonGroup(self)
        self._cat_group.setExclusive(True)
        for cat in CATEGORIES:
            btn = QtWidgets.QPushButton(cat)
            btn.setCheckable(True)
            btn.setChecked(cat == self._active_category)
            btn.setFixedHeight(26)
            btn.clicked.connect(partial(self._set_category, cat))
            self._cat_group.addButton(btn)
            top_bar.addWidget(btn)

        top_bar.addStretch(1)

        self._search_input = QtWidgets.QLineEdit()
        self._search_input.setPlaceholderText(
            "Filter (e.g. 5.8, wifi, 2m, lora)..."
        )
        self._search_input.setClearButtonEnabled(True)
        self._search_input.setFixedWidth(210)
        self._search_input.setFixedHeight(26)
        self._search_input.textChanged.connect(self._rebuild_preset_grid)
        top_bar.addWidget(self._search_input)
        layout.addLayout(top_bar)

        # Preset grid inside scroll area
        self._grid_container = QtWidgets.QWidget()
        self._grid_layout = QtWidgets.QGridLayout(self._grid_container)
        self._grid_layout.setContentsMargins(2, 2, 2, 2)
        self._grid_layout.setSpacing(6)

        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        scroll.setMinimumHeight(155)
        scroll.setWidget(self._grid_container)
        layout.addWidget(scroll, 1)

        # Band margin (padding) bar
        pad_row = QtWidgets.QHBoxLayout()
        pad_row.setSpacing(6)
        pad_row.addWidget(QtWidgets.QLabel("Band margin:"))
        self._pad_group = QtWidgets.QButtonGroup(self)
        self._pad_group.setExclusive(True)
        for label, val in (
            ("0%", 0),
            ("+10%", 10),
            ("+25%", 25),
            ("+50%", 50),
            ("+100%", 100),
        ):
            btn = QtWidgets.QPushButton(label)
            btn.setCheckable(True)
            btn.setChecked(val == self.padding)
            btn.setFixedHeight(24)
            btn.setMinimumWidth(52)
            btn.clicked.connect(partial(self.update_padding, val))
            self._pad_group.addButton(btn)
            pad_row.addWidget(btn)
        pad_row.addStretch(1)
        layout.addLayout(pad_row)
        return box

    def _all_presets(self) -> list[BandPreset]:
        presets = list(BUILTIN_PRESETS)
        known = {(p.start_hz, p.stop_hz) for p in presets}
        # Include any user-defined bands from self.app.bands not already listed
        model = getattr(self.app, "bands", None)
        if model is not None:
            for row in range(model.rowCount(QtCore.QModelIndex())):
                try:
                    name = str(
                        model.data(
                            model.index(row, 0), Qt.ItemDataRole.DisplayRole
                        )
                        or ""
                    )
                    lo = int(
                        model.data(
                            model.index(row, 1), Qt.ItemDataRole.EditRole
                        )
                    )
                    hi = int(
                        model.data(
                            model.index(row, 2), Qt.ItemDataRole.EditRole
                        )
                    )
                except (TypeError, ValueError):
                    continue
                if name and hi > lo and (lo, hi) not in known:
                    cat = "HF" if hi <= 35_000_000 else "VHF / UHF / SHF"
                    presets.append(BandPreset(name, lo, hi, cat))
                    known.add((lo, hi))
        return presets

    def _set_category(self, category: str) -> None:
        self._active_category = category
        self._rebuild_preset_grid()

    def _rebuild_preset_grid(self) -> None:
        while self._grid_layout.count():
            item = self._grid_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._preset_buttons.clear()

        query = self._search_input.text().strip().lower()
        presets = self._all_presets()
        filtered = []
        for p in presets:
            if query:
                hay = f"{p.name} {p.keywords} {format_frequency_short(p.start_hz)} {format_frequency_short(p.stop_hz)}".lower()
                if query not in hay:
                    continue
            elif self._active_category not in {"All", p.category}:
                continue
            filtered.append(p)

        cols = 4
        for i, preset in enumerate(filtered):
            sub = f"{format_frequency_short(preset.start_hz)} – {format_frequency_short(preset.stop_hz)}"
            btn = _PresetButton(f"{preset.name}\n{sub}")
            btn.setCheckable(True)
            btn.setChecked(self._selected_preset == preset)
            btn.setMinimumHeight(44)
            btn.setStyleSheet(
                "QPushButton { text-align: left; padding: 4px 8px; }"
                "QPushButton:checked { border: 1.5px solid palette(highlight); font-weight: 600; }"
            )
            btn.clicked.connect(partial(self._pick_preset, preset))
            btn.doubleClicked.connect(partial(self._pick_and_sweep, preset))
            self._grid_layout.addWidget(btn, i // cols, i % cols)
            self._preset_buttons.append((preset, btn))

        self._grid_layout.setRowStretch((len(filtered) // cols) + 1, 1)

    def _pick_preset(self, preset: BandPreset) -> None:
        self._selected_preset = preset
        for p, btn in self._preset_buttons:
            btn.setChecked(p == preset)
        self._apply_preset_to_inputs()

    def _pick_and_sweep(self, preset: BandPreset) -> None:
        self._pick_preset(preset)
        self._apply_changes(start_sweep=True)

    def _apply_preset_to_inputs(self) -> None:
        if self._selected_preset is None:
            return
        start = self._selected_preset.start_hz
        stop = self._selected_preset.stop_hz
        if self.padding > 0:
            span = stop - start
            pad = round(span * self.padding / 100)
            min_f = int(
                getattr(self.app.vna, "sweep_min_freq_hz", 50_000) or 50_000
            )
            max_f = int(
                getattr(self.app.vna, "sweep_max_freq_hz", 6_300_000_000)
                or 6_300_000_000
            )
            start = max(min_f, start - pad)
            stop = min(max_f, stop + pad)
        self._set_frequency_range(start, stop)

    # ------------------------------------------------------------------
    # Frequency & Resolution section
    # ------------------------------------------------------------------
    def _build_frequency_box(self) -> QtWidgets.QGroupBox:
        box = QtWidgets.QGroupBox("Frequency & resolution")
        layout = QtWidgets.QVBoxLayout(box)
        layout.setSpacing(8)

        # Mode toggle row
        mode_row = QtWidgets.QHBoxLayout()
        mode_row.setSpacing(6)
        self._mode_start_stop = QtWidgets.QRadioButton("Start / Stop")
        self._mode_center_span = QtWidgets.QRadioButton("Center / Span")
        self._mode_start_stop.setChecked(True)
        self._mode_start_stop.toggled.connect(self._on_input_mode_toggled)
        mode_row.addWidget(self._mode_start_stop)
        mode_row.addWidget(self._mode_center_span)
        mode_row.addStretch(1)

        self._summary_label = QtWidgets.QLabel()
        self._summary_label.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        mode_row.addWidget(self._summary_label)
        layout.addLayout(mode_row)

        # Dual frequency inputs
        freq_row = QtWidgets.QHBoxLayout()
        freq_row.setSpacing(12)

        self._label_a = QtWidgets.QLabel("Start:")
        self._freq_a = FrequencySpinWidget(5_000_000_000)
        self._freq_a.valueChanged.connect(self._on_freq_edited)

        self._label_b = QtWidgets.QLabel("Stop:")
        self._freq_b = FrequencySpinWidget(6_000_000_000)
        self._freq_b.valueChanged.connect(self._on_freq_edited)

        freq_row.addWidget(self._label_a)
        freq_row.addWidget(self._freq_a, 1)
        freq_row.addWidget(self._label_b)
        freq_row.addWidget(self._freq_b, 1)
        layout.addLayout(freq_row)

        # Points & segments row
        res_row = QtWidgets.QHBoxLayout()
        res_row.setSpacing(10)

        res_row.addWidget(QtWidgets.QLabel("Points / segment:"))
        self._points_combo = QtWidgets.QComboBox()
        self._points_combo.setMinimumWidth(90)
        self._points_combo.currentIndexChanged.connect(self._update_summary)
        res_row.addWidget(self._points_combo)

        res_row.addWidget(QtWidgets.QLabel("Segments:"))
        self._segments_spin = QtWidgets.QSpinBox()
        self._segments_spin.setRange(1, 50)
        self._segments_spin.setValue(1)
        self._segments_spin.setFixedWidth(64)
        self._segments_spin.valueChanged.connect(self._update_summary)
        res_row.addWidget(self._segments_spin)

        res_row.addStretch(1)
        self._validation_label = QtWidgets.QLabel("")
        res_row.addWidget(self._validation_label)
        layout.addLayout(res_row)

        return box

    def _on_input_mode_toggled(self) -> None:
        was_center = self._center_span_mode
        new_center = self._mode_center_span.isChecked()
        if was_center == new_center:
            return
        start, stop = self._current_start_stop()
        self._center_span_mode = new_center
        if new_center:
            self._label_a.setText("Center:")
            self._label_b.setText("Span:")
        else:
            self._label_a.setText("Start:")
            self._label_b.setText("Stop:")
        self._set_frequency_range(start, stop)

    def _on_freq_edited(self) -> None:
        if self._syncing:
            return
        self._selected_preset = None
        for _, btn in self._preset_buttons:
            btn.setChecked(False)
        self._update_summary()

    def _current_start_stop(self) -> tuple[int, int]:
        a = self._freq_a.hz()
        b = self._freq_b.hz()
        if self._center_span_mode:
            half = b // 2
            return max(0, a - half), a + half
        return a, b

    def _set_frequency_range(self, start: int, stop: int) -> None:
        self._syncing = True
        if self._center_span_mode:
            span = max(0, stop - start)
            center = start + span // 2
            self._freq_a.set_hz(center)
            self._freq_b.set_hz(span)
        else:
            self._freq_a.set_hz(start)
            self._freq_b.set_hz(stop)
        self._syncing = False
        self._update_summary()

    def _selected_points(self) -> int:
        data = self._points_combo.currentData()
        if data is not None:
            return int(data)
        return int(getattr(self.app.vna, "datapoints", 101) or 101)

    def _update_summary(self) -> None:
        start, stop = self._current_start_stop()
        span = stop - start
        pts_per_seg = self._selected_points()
        segs = self._segments_spin.value()
        total_pts = max(2, pts_per_seg * segs)
        max_f = int(
            getattr(self.app.vna, "sweep_max_freq_hz", 6_300_000_000)
            or 6_300_000_000
        )

        err = ""
        if start <= 0 or stop <= 0:
            err = "Frequency must be > 0"
        elif stop <= start:
            err = "Stop must be > Start"
        elif stop > max_f:
            err = f"Exceeds device max ({format_frequency_short(max_f)})"

        if err:
            self._validation_label.setText(err)
            self._validation_label.setStyleSheet(
                "color: #f87171; font-weight: 600;"
            )
            self._summary_label.setText("")
            self._btn_apply.setEnabled(False)
            self._btn_apply_sweep.setEnabled(False)
        else:
            step = span / (total_pts - 1)
            self._validation_label.setText("")
            self._summary_label.setText(
                f"{format_frequency_short(start)} – {format_frequency_short(stop)}  |  "
                f"{total_pts} pts  |  {format_frequency_short(step)}/step"
            )
            self._btn_apply.setEnabled(True)
            self._btn_apply_sweep.setEnabled(self._is_vna_connected())

    # ------------------------------------------------------------------
    # Sweep Mode & Advanced options (compact)
    # ------------------------------------------------------------------
    def _build_options_box(self) -> QtWidgets.QGroupBox:
        box = QtWidgets.QGroupBox("Sweep options")
        layout = QtWidgets.QVBoxLayout(box)
        layout.setSpacing(8)

        row1 = QtWidgets.QHBoxLayout()
        row1.setSpacing(10)
        row1.addWidget(QtWidgets.QLabel("Name:"))
        self._input_title = QtWidgets.QLineEdit(self.app.sweep.properties.name)
        self._input_title.setMaximumWidth(200)
        row1.addWidget(self._input_title)

        row1.addSpacing(10)
        row1.addWidget(QtWidgets.QLabel("Mode:"))
        self._radio_single = QtWidgets.QRadioButton("Single")
        self._radio_cont = QtWidgets.QRadioButton("Continuous")
        self._radio_avg = QtWidgets.QRadioButton("Averaged")
        self._radio_single.toggled.connect(self._update_avg_enabled)
        self._radio_cont.toggled.connect(self._update_avg_enabled)
        self._radio_avg.toggled.connect(self._update_avg_enabled)
        row1.addWidget(self._radio_single)
        row1.addWidget(self._radio_cont)
        row1.addWidget(self._radio_avg)
        row1.addStretch(1)
        layout.addLayout(row1)

        row2 = QtWidgets.QHBoxLayout()
        row2.setSpacing(10)
        row2.addWidget(QtWidgets.QLabel("Avg:"))
        self._spin_avg = QtWidgets.QSpinBox()
        self._spin_avg.setRange(1, 100)
        self._spin_avg.setFixedWidth(58)
        row2.addWidget(self._spin_avg)

        row2.addWidget(QtWidgets.QLabel("Discard:"))
        self._spin_trunc = QtWidgets.QSpinBox()
        self._spin_trunc.setRange(0, 99)
        self._spin_trunc.setFixedWidth(58)
        row2.addWidget(self._spin_trunc)

        row2.addSpacing(10)
        self._chk_log = QtWidgets.QCheckBox("Logarithmic")
        row2.addWidget(self._chk_log)

        row2.addSpacing(10)
        row2.addWidget(QtWidgets.QLabel("S21 atten (dB):"))
        self._spin_att = QtWidgets.QDoubleSpinBox()
        self._spin_att.setRange(0.0, 100.0)
        self._spin_att.setDecimals(1)
        self._spin_att.setSingleStep(1.0)
        self._spin_att.setFixedWidth(72)
        row2.addWidget(self._spin_att)
        row2.addStretch(1)
        layout.addLayout(row2)

        return box

    def _update_avg_enabled(self) -> None:
        is_avg = self._radio_avg.isChecked()
        self._spin_avg.setEnabled(is_avg)
        self._spin_trunc.setEnabled(is_avg)

    # ------------------------------------------------------------------
    # Footer buttons
    # ------------------------------------------------------------------
    def _build_footer(self) -> QtWidgets.QHBoxLayout:
        row = QtWidgets.QHBoxLayout()
        row.setSpacing(8)
        row.addStretch(1)

        btn_cancel = QtWidgets.QPushButton("Cancel")
        btn_cancel.setMinimumWidth(85)
        btn_cancel.clicked.connect(self.hide)

        self._btn_apply = QtWidgets.QPushButton("Apply")
        self._btn_apply.setMinimumWidth(95)
        self._btn_apply.clicked.connect(
            lambda: self._apply_changes(start_sweep=False)
        )

        self._btn_apply_sweep = QtWidgets.QPushButton("Apply && Sweep")
        self._btn_apply_sweep.setMinimumWidth(130)
        self._btn_apply_sweep.setDefault(True)
        self._btn_apply_sweep.setStyleSheet(
            "QPushButton { font-weight: 600; padding: 5px 14px; }"
        )
        self._btn_apply_sweep.clicked.connect(
            lambda: self._apply_changes(start_sweep=True)
        )

        row.addWidget(btn_cancel)
        row.addWidget(self._btn_apply)
        row.addWidget(self._btn_apply_sweep)
        return row

    # ------------------------------------------------------------------
    # Sync & Apply
    # ------------------------------------------------------------------
    def _is_vna_connected(self) -> bool:
        try:
            return bool(self.app.vna.connected())
        except Exception:
            return False

    def _populate_points(self) -> None:
        self._points_combo.blockSignals(True)
        self._points_combo.clear()
        valid = sorted(set(getattr(self.app.vna, "valid_datapoints", (101,))))
        current = int(getattr(self.app.vna, "datapoints", valid[0]))
        if current not in valid:
            valid.append(current)
            valid.sort()
        for pts in valid:
            self._points_combo.addItem(str(pts), pts)
        idx = self._points_combo.findData(current)
        if idx >= 0:
            self._points_combo.setCurrentIndex(idx)
        self._points_combo.blockSignals(False)

    def _sync_from_app(self) -> None:
        self._populate_points()
        start = self.app.sweep_control.get_start()
        stop = self.app.sweep_control.get_end()
        if start <= 0 or stop <= start:
            start, stop = 50_000_000, 900_000_000
        self._segments_spin.setValue(
            max(1, self.app.sweep_control.get_segments())
        )
        self._input_title.setText(self.app.sweep.properties.name)

        mode = self.app.sweep.properties.mode
        self._radio_single.setChecked(mode == SweepMode.SINGLE)
        self._radio_cont.setChecked(mode == SweepMode.CONTINOUS)
        self._radio_avg.setChecked(mode == SweepMode.AVERAGE)
        self._update_avg_enabled()

        avg_n, trunc_n = self.app.sweep.properties.averages
        self._spin_avg.setValue(max(1, int(avg_n)))
        self._spin_trunc.setValue(max(0, int(trunc_n)))
        self._chk_log.setChecked(bool(self.app.sweep.properties.logarithmic))
        self._spin_att.setValue(float(getattr(self.app, "s21att", 0.0)))

        self._set_frequency_range(start, stop)

    def showEvent(self, event: QtGui.QShowEvent) -> None:
        super().showEvent(event)
        self._sync_from_app()

    def _apply_changes(self, start_sweep: bool = False) -> None:
        start, stop = self._current_start_stop()
        if stop <= start or start <= 0:
            return

        # Apply sweep properties
        self.update_title(self._input_title.text())
        if self._radio_cont.isChecked():
            self.update_mode(SweepMode.CONTINOUS)
        elif self._radio_avg.isChecked():
            self.update_mode(SweepMode.AVERAGE)
        else:
            self.update_mode(SweepMode.SINGLE)

        amount = self._spin_avg.value()
        trunc = min(self._spin_trunc.value(), max(0, amount - 1))
        self.app.sweep.set_averages(amount, trunc)
        self.update_logarithmic(self._chk_log.isChecked())
        self.app.s21att = float(self._spin_att.value())

        # Apply datapoints if changed
        pts = self._selected_points()
        if getattr(self.app.vna, "datapoints", pts) != pts:
            self.app.vna.datapoints = pts

        # Apply segments & frequency range to main SweepControl
        self.app.sweep_control.set_segments(self._segments_spin.value())
        self.app.sweep_control.inputs["Start"].setText(
            format_frequency_sweep(start)
        )
        self.app.sweep_control.inputs["Stop"].setText(
            format_frequency_sweep(stop)
        )
        self.app.sweep_control.update_center_span()
        self.app.sweep_control.update_step_size()
        if hasattr(self.app, "update_toolbar_range"):
            self.app.update_toolbar_range()

        self.hide()
        if start_sweep and self._is_vna_connected():
            self.app.sweep_start()

    # ------------------------------------------------------------------
    # Hooks expected by NanoVNASaver
    # ------------------------------------------------------------------
    def vna_connected(self) -> None:
        while self._power_layout.rowCount():
            self._power_layout.removeRow(0)
        ranges = getattr(self.app.vna, "txPowerRanges", [])
        self._power_box.setVisible(bool(ranges))
        for freq_range, power_descs in ranges:
            power_sel = QtWidgets.QComboBox()
            power_sel.addItems(power_descs)
            power_sel.currentTextChanged.connect(
                partial(self.update_tx_power, freq_range)
            )
            lo_str = format_frequency_short(freq_range[0])
            hi_str = format_frequency_short(freq_range[1])
            self._power_layout.addRow(
                f"TX power ({lo_str} – {hi_str}):", power_sel
            )
        self._populate_points()
        self._update_summary()

    def update_padding(self, padding: int) -> None:
        logger.debug("update_padding(%s)", padding)
        self.padding = padding
        if self._selected_preset is not None:
            self._apply_preset_to_inputs()

    def update_logarithmic(self, logarithmic: bool) -> None:
        logger.debug("update_logarithmic(%s)", logarithmic)
        self.app.sweep.set_logarithmic(logarithmic)

    def update_mode(self, mode: "SweepMode") -> None:
        logger.debug("update_mode(%s)", mode)
        self.app.sweep.set_mode(mode)

    def update_title(self, title: str = "") -> None:
        logger.debug("update_title(%s)", title)
        self.app.sweep.set_name(title)
        self.app.update_sweep_title()

    def update_tx_power(self, freq_range, power_desc) -> None:
        logger.debug("update_tx_power(%r)", power_desc)
        self.app.vna.setTXPower(freq_range, power_desc)
