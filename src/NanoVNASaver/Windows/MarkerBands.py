#  NanoVNASaver
#
#  Interactive Marker Bands & Presets dialog + live Band Match Statistics panel.
#  SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import copy
import logging
from functools import partial
from typing import TYPE_CHECKING

from PySide6 import QtCore, QtGui, QtWidgets
from PySide6.QtCore import Qt

from ..Formatting import format_frequency_short, format_frequency_sweep
from ..Marker.Bands import (
    DEFAULT_BAND_COLORS,
    FATSHARK_CHANNELS,
    RACEBAND_CHANNELS,
    BandStats,
    ChannelMarker,
    MarkerBand,
)
from ..RFTools import Datapoint
from .SweepSettings import FrequencySpinWidget
from .ui import get_window_icon

if TYPE_CHECKING:
    from ..NanoVNASaver.NanoVNASaver import NanoVNASaver as vna_app

logger = logging.getLogger(__name__)


def _grade_style(grade: str) -> str:
    if grade == "EXCELLENT":
        return "background: #14532d; color: #86efac; border-radius: 4px; padding: 1px 6px; font-weight: 700;"
    if grade == "GOOD":
        return "background: #1e3a5f; color: #7dd3fc; border-radius: 4px; padding: 1px 6px; font-weight: 700;"
    if grade == "FAIR":
        return "background: #713f12; color: #fde047; border-radius: 4px; padding: 1px 6px; font-weight: 700;"
    if grade == "POOR":
        return "background: #7f1d1d; color: #fca5a5; border-radius: 4px; padding: 1px 6px; font-weight: 700;"
    return "background: #374151; color: #d1d5db; border-radius: 4px; padding: 1px 6px; font-weight: 600;"


def _swr_color(swr: float) -> str:
    if swr <= 1.5:
        return "#4ade80"
    if swr <= 2.0:
        return "#facc15"
    return "#f87171"


class BandStatsWidget(QtWidgets.QGroupBox):
    """Live per-band antenna matching statistics embedded in the marker column."""

    def __init__(self, app: "vna_app"):
        super().__init__("Band match statistics")
        self.app = app
        self._last_s11: list[Datapoint] = []

        outer = QtWidgets.QVBoxLayout(self)
        outer.setContentsMargins(6, 8, 6, 6)
        outer.setSpacing(6)

        self._container = QtWidgets.QWidget()
        self._cards_layout = QtWidgets.QVBoxLayout(self._container)
        self._cards_layout.setContentsMargins(0, 0, 0, 0)
        self._cards_layout.setSpacing(6)

        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        scroll.setWidget(self._container)
        scroll.setMinimumHeight(140)
        outer.addWidget(scroll)

        self.app.marker_bands.changed.connect(self.refresh)
        self.refresh()

    def update_stats(self, s11: list[Datapoint]) -> None:
        self._last_s11 = s11[:]
        self.refresh()

    def _jump_marker1(self, freq_hz: int) -> None:
        if not self.app.markers:
            setup = self.app.windows.get("setup")
            if setup is not None:
                setup.addMarker()
        if self.app.markers:
            m = self.app.markers[0]
            m.setFrequency(str(freq_hz))

    def refresh(self) -> None:
        while self._cards_layout.count():
            item = self._cards_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        mgr = self.app.marker_bands
        enabled_bands = [b for b in mgr.bands if b.enabled]
        if not enabled_bands:
            self.setVisible(False)
            return

        self.setVisible(True)
        self.setTitle(f"Band match — {mgr.active_profile}")
        stats_list = mgr.compute_stats(self._last_s11)

        for st in stats_list:
            self._cards_layout.addWidget(self._build_band_card(st))

        self._cards_layout.addStretch(1)

    def _build_band_card(self, st: BandStats) -> QtWidgets.QFrame:
        card = QtWidgets.QFrame()
        card.setFrameShape(QtWidgets.QFrame.Shape.StyledPanel)
        card.setStyleSheet(
            f"QFrame {{ border: 1px solid {st.band.color}; border-radius: 5px; }}"
        )
        lay = QtWidgets.QVBoxLayout(card)
        lay.setContentsMargins(8, 6, 8, 6)
        lay.setSpacing(4)

        # Header: dot + name + range + grade badge
        hdr = QtWidgets.QHBoxLayout()
        hdr.setSpacing(6)
        title = QtWidgets.QLabel(
            f"<span style='color:{st.band.color}; font-weight:700;'>●</span> "
            f"<b>{st.band.name}</b> "
            f"<span style='opacity:0.75;'>({format_frequency_short(st.band.start_hz)}"
            f"–{format_frequency_short(st.band.stop_hz)})</span>"
        )
        title.setStyleSheet("border: none;")
        badge = QtWidgets.QLabel(st.grade)
        badge.setStyleSheet(_grade_style(st.grade) + " border: none;")
        hdr.addWidget(title, 1)
        hdr.addWidget(badge)
        lay.addLayout(hdr)

        if st.points_count == 0:
            msg = QtWidgets.QLabel("No sweep points in this band (run sweep covering it).")
            msg.setStyleSheet("opacity: 0.7; border: none;")
            msg.setWordWrap(True)
            lay.addWidget(msg)
        else:
            s1 = QtWidgets.QLabel(
                f"SWR  <b>min {st.min_swr:.2f}</b> @ {format_frequency_short(st.min_swr_freq)}  ·  "
                f"avg <b>{st.avg_swr:.2f}</b>  ·  "
                f"<span style='color:{_swr_color(st.max_swr)};'><b>max {st.max_swr:.2f}</b></span> @ {format_frequency_short(st.max_swr_freq)}"
            )
            s1.setStyleSheet("border: none;")
            s1.setWordWrap(True)
            lay.addWidget(s1)

            s2 = QtWidgets.QLabel(
                f"S11  {st.best_rl_db:.1f} / {st.worst_rl_db:.1f} dB  ·  "
                f"Refl ≤ {st.worst_reflected_pct:.1f}% ({st.worst_mismatch_loss_db:.2f} dB loss)  ·  "
                f"≤1.5: <b>{st.pct_under_15:.0f}%</b>  ·  ≤2.0: <b>{st.pct_under_20:.0f}%</b>"
            )
            s2.setStyleSheet("border: none; opacity: 0.9;")
            s2.setWordWrap(True)
            lay.addWidget(s2)

        # Channel table (e.g., Raceband R1-R8)
        if st.channels:
            grid = QtWidgets.QGridLayout()
            grid.setContentsMargins(0, 4, 0, 0)
            grid.setHorizontalSpacing(8)
            grid.setVerticalSpacing(2)

            for r, ch in enumerate(st.channels):
                btn = QtWidgets.QPushButton(ch.label)
                btn.setFixedHeight(20)
                btn.setFixedWidth(36)
                btn.setToolTip(f"Snap Marker 1 to {ch.label} ({format_frequency_short(ch.target_freq_hz)})")
                btn.clicked.connect(partial(self._jump_marker1, ch.target_freq_hz))
                grid.addWidget(btn, r, 0)

                f_lbl = QtWidgets.QLabel(f"{ch.target_freq_hz / 1e6:.0f} MHz")
                f_lbl.setStyleSheet("border: none; opacity: 0.8;")
                grid.addWidget(f_lbl, r, 1)

                if ch.in_range:
                    swr_lbl = QtWidgets.QLabel(
                        f"<span style='color:{_swr_color(ch.swr)};'><b>{ch.swr:.2f}</b></span>"
                    )
                    rl_lbl = QtWidgets.QLabel(f"{ch.rl_db:.1f} dB")
                    x_sign = "+" if ch.x_ohm >= 0 else ""
                    z_lbl = QtWidgets.QLabel(f"{ch.r_ohm:.0f}{x_sign}{ch.x_ohm:.0f}j Ω")
                    for w in (swr_lbl, rl_lbl, z_lbl):
                        w.setStyleSheet("border: none;")
                    grid.addWidget(swr_lbl, r, 2)
                    grid.addWidget(rl_lbl, r, 3)
                    grid.addWidget(z_lbl, r, 4)
                else:
                    na = QtWidgets.QLabel("out of sweep")
                    na.setStyleSheet("border: none; opacity: 0.55;")
                    grid.addWidget(na, r, 2, 1, 3)

            lay.addLayout(grid)

        return card


class MarkerBandsWindow(QtWidgets.QWidget):
    """Unified dialog to configure marker bands, channel presets (DJI O4, Raceband), and overlays."""

    def __init__(self, app: "vna_app"):
        super().__init__()
        self.app = app
        self._draft_bands: list[MarkerBand] = []
        self._draft_profile: str = ""
        self._selected_idx: int = -1
        self._syncing_editor: bool = False

        self.setWindowTitle("Marker bands & channel presets")
        self.setWindowIcon(get_window_icon())
        self.resize(820, 620)

        QtGui.QShortcut(QtCore.Qt.Key.Key_Escape, self, self.hide)

        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)

        # ---- Top: Profiles bar ----
        prof_box = QtWidgets.QGroupBox("Profiles (one-click load)")
        prof_v = QtWidgets.QVBoxLayout(prof_box)
        prof_v.setSpacing(6)

        self._profile_row = QtWidgets.QHBoxLayout()
        self._profile_row.setSpacing(6)
        prof_v.addLayout(self._profile_row)

        opts_row = QtWidgets.QHBoxLayout()
        opts_row.setSpacing(12)
        self._chk_show_bands = QtWidgets.QCheckBox("Draw bands on charts")
        self._chk_show_channels = QtWidgets.QCheckBox("Draw channel markers (e.g. R1–R8)")
        opts_row.addWidget(self._chk_show_bands)
        opts_row.addWidget(self._chk_show_channels)
        opts_row.addStretch(1)

        btn_save_prof = QtWidgets.QPushButton("Save as profile...")
        btn_save_prof.clicked.connect(self._save_profile_dialog)
        opts_row.addWidget(btn_save_prof)

        btn_fit = QtWidgets.QPushButton("Fit Sweep to Bands (+15%)")
        btn_fit.setToolTip("Set sweep Start/Stop to cover all enabled bands with 15% margin")
        btn_fit.clicked.connect(self._fit_sweep_to_bands)
        opts_row.addWidget(btn_fit)

        prof_v.addLayout(opts_row)
        root.addWidget(prof_box)

        # ---- Middle: Split band list + band/channel editor ----
        split = QtWidgets.QHBoxLayout()
        split.setSpacing(10)

        # Left: Band list
        left_box = QtWidgets.QGroupBox("Configured bands")
        left_v = QtWidgets.QVBoxLayout(left_box)
        self._band_list = QtWidgets.QListWidget()
        self._band_list.setMinimumWidth(230)
        self._band_list.currentRowChanged.connect(self._on_band_selected)
        self._band_list.itemChanged.connect(self._on_band_item_toggled)
        left_v.addWidget(self._band_list, 1)

        band_btns = QtWidgets.QHBoxLayout()
        btn_add_band = QtWidgets.QPushButton("+ Add band")
        btn_add_band.clicked.connect(self._add_band)
        btn_del_band = QtWidgets.QPushButton("Remove")
        btn_del_band.clicked.connect(self._remove_band)
        band_btns.addWidget(btn_add_band)
        band_btns.addWidget(btn_del_band)
        left_v.addLayout(band_btns)
        split.addWidget(left_box, 2)

        # Right: Selected band editor + channel markers
        self._editor_box = QtWidgets.QGroupBox("Selected band")
        ed_v = QtWidgets.QVBoxLayout(self._editor_box)
        ed_v.setSpacing(8)

        form = QtWidgets.QFormLayout()
        form.setSpacing(6)

        name_row = QtWidgets.QHBoxLayout()
        self._ed_name = QtWidgets.QLineEdit()
        self._ed_name.textEdited.connect(self._on_editor_changed)
        self._ed_color_btn = QtWidgets.QPushButton("Color")
        self._ed_color_btn.setFixedWidth(74)
        self._ed_color_btn.clicked.connect(self._pick_band_color)
        name_row.addWidget(self._ed_name, 1)
        name_row.addWidget(self._ed_color_btn)
        form.addRow("Name:", name_row)

        self._ed_start = FrequencySpinWidget(5_150_000_000)
        self._ed_start.valueChanged.connect(self._on_editor_changed)
        form.addRow("Start:", self._ed_start)

        self._ed_stop = FrequencySpinWidget(5_250_000_000)
        self._ed_stop.valueChanged.connect(self._on_editor_changed)
        form.addRow("Stop:", self._ed_stop)
        ed_v.addLayout(form)

        # Channel markers inside band
        ch_hdr = QtWidgets.QHBoxLayout()
        ch_hdr.addWidget(QtWidgets.QLabel("<b>Channel markers in this band</b>"))
        ch_hdr.addStretch(1)
        btn_rb = QtWidgets.QPushButton("Load Raceband R1–R8")
        btn_rb.clicked.connect(partial(self._load_channel_set, RACEBAND_CHANNELS))
        btn_fs = QtWidgets.QPushButton("FatShark F1–F8")
        btn_fs.clicked.connect(partial(self._load_channel_set, FATSHARK_CHANNELS))
        ch_hdr.addWidget(btn_rb)
        ch_hdr.addWidget(btn_fs)
        ed_v.addLayout(ch_hdr)

        self._ch_table = QtWidgets.QTableWidget(0, 3)
        self._ch_table.setHorizontalHeaderLabels(["On", "Label", "Frequency (MHz)"])
        self._ch_table.horizontalHeader().setStretchLastSection(True)
        self._ch_table.setColumnWidth(0, 38)
        self._ch_table.setColumnWidth(1, 80)
        self._ch_table.verticalHeader().setVisible(False)
        self._ch_table.itemChanged.connect(self._on_channel_table_changed)
        ed_v.addWidget(self._ch_table, 1)

        ch_add_row = QtWidgets.QHBoxLayout()
        self._ch_new_label = QtWidgets.QLineEdit()
        self._ch_new_label.setPlaceholderText("e.g. Ch1")
        self._ch_new_label.setFixedWidth(78)
        self._ch_new_freq = FrequencySpinWidget(5_800_000_000)
        btn_add_ch = QtWidgets.QPushButton("+ Add")
        btn_add_ch.clicked.connect(self._add_channel)
        btn_del_ch = QtWidgets.QPushButton("Remove")
        btn_del_ch.clicked.connect(self._remove_selected_channel)
        btn_clr_ch = QtWidgets.QPushButton("Clear")
        btn_clr_ch.clicked.connect(self._clear_channels)
        ch_add_row.addWidget(self._ch_new_label)
        ch_add_row.addWidget(self._ch_new_freq, 1)
        ch_add_row.addWidget(btn_add_ch)
        ch_add_row.addWidget(btn_del_ch)
        ch_add_row.addWidget(btn_clr_ch)
        ed_v.addLayout(ch_add_row)

        split.addWidget(self._editor_box, 3)
        root.addLayout(split, 1)

        # ---- Footer ----
        footer = QtWidgets.QHBoxLayout()
        footer.setSpacing(8)
        btn_classic = QtWidgets.QPushButton("Marker display fields ...")
        btn_classic.clicked.connect(self._open_classic_marker_settings)
        footer.addWidget(btn_classic)
        footer.addStretch(1)

        btn_cancel = QtWidgets.QPushButton("Cancel")
        btn_cancel.clicked.connect(self.hide)
        btn_apply = QtWidgets.QPushButton("Apply")
        btn_apply.clicked.connect(lambda: self._apply(close=False))
        btn_ok = QtWidgets.QPushButton("Apply && Close")
        btn_ok.setDefault(True)
        btn_ok.setStyleSheet("QPushButton { font-weight: 600; padding: 5px 14px; }")
        btn_ok.clicked.connect(lambda: self._apply(close=True))
        footer.addWidget(btn_cancel)
        footer.addWidget(btn_apply)
        footer.addWidget(btn_ok)
        root.addLayout(footer)

        self._load_from_manager()

    def _open_classic_marker_settings(self) -> None:
        setup_win = self.app.windows.get("setup")
        if setup_win is not None and hasattr(setup_win, "marker_window"):
            setup_win.marker_window.show()
            setup_win.marker_window.raise_()

    def _rebuild_profile_buttons(self) -> None:
        while self._profile_row.count():
            item = self._profile_row.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for name in self.app.marker_bands.profile_names():
            btn = QtWidgets.QPushButton(name)
            btn.setCheckable(True)
            btn.setChecked(name == self._draft_profile)
            btn.setFixedHeight(26)
            btn.clicked.connect(partial(self._pick_profile, name))
            self._profile_row.addWidget(btn)
        self._profile_row.addStretch(1)

    def _pick_profile(self, name: str) -> None:
        self.app.marker_bands.load_profile(name)
        self._load_from_manager()

    def _save_profile_dialog(self) -> None:
        name, ok = QtWidgets.QInputDialog.getText(
            self, "Save profile", "Profile name:"
        )
        if ok and name.strip():
            self.app.marker_bands.bands = copy.deepcopy(self._draft_bands)
            self.app.marker_bands.save_as_profile(name.strip())
            self._load_from_manager()

    def _fit_sweep_to_bands(self) -> None:
        self._apply(close=False)
        span = self.app.marker_bands.combined_span(pad_percent=15)
        if span is None:
            return
        start, stop = span
        self.app.sweep_control.inputs["Start"].setText(format_frequency_sweep(start))
        self.app.sweep_control.inputs["Stop"].setText(format_frequency_sweep(stop))
        self.app.sweep_control.update_center_span()
        self.app.sweep_control.update_step_size()
        try:
            if self.app.vna.connected():
                self.app.sweep_start()
        except Exception:
            pass

    def _load_from_manager(self) -> None:
        mgr = self.app.marker_bands
        self._draft_bands = copy.deepcopy(mgr.bands)
        self._draft_profile = mgr.active_profile
        self._chk_show_bands.setChecked(mgr.show_on_charts)
        self._chk_show_channels.setChecked(mgr.show_channel_lines)
        self._rebuild_profile_buttons()
        self._refresh_band_list(select_row=0 if self._draft_bands else -1)

    def showEvent(self, event: QtGui.QShowEvent) -> None:
        super().showEvent(event)
        self._load_from_manager()

    def _refresh_band_list(self, select_row: int = -1) -> None:
        self._band_list.blockSignals(True)
        self._band_list.clear()
        for b in self._draft_bands:
            ch_txt = f"  [{len(b.channels)} ch]" if b.channels else ""
            text = f"{b.name}  ({format_frequency_short(b.start_hz)}–{format_frequency_short(b.stop_hz)}){ch_txt}"
            item = QtWidgets.QListWidgetItem(text)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if b.enabled else Qt.CheckState.Unchecked)
            pix = QtGui.QPixmap(12, 12)
            pix.fill(QtGui.QColor(b.color))
            item.setIcon(QtGui.QIcon(pix))
            self._band_list.addItem(item)
        self._band_list.blockSignals(False)

        if 0 <= select_row < len(self._draft_bands):
            self._band_list.setCurrentRow(select_row)
            self._on_band_selected(select_row)
        else:
            self._selected_idx = -1
            self._editor_box.setEnabled(False)
            self._ch_table.setRowCount(0)

    def _on_band_item_toggled(self, item: QtWidgets.QListWidgetItem) -> None:
        row = self._band_list.row(item)
        if 0 <= row < len(self._draft_bands):
            self._draft_bands[row].enabled = (
                item.checkState() == Qt.CheckState.Checked
            )
            self._draft_profile = "Custom"

    def _on_band_selected(self, row: int) -> None:
        self._selected_idx = row
        if not (0 <= row < len(self._draft_bands)):
            self._editor_box.setEnabled(False)
            self._ch_table.setRowCount(0)
            return
        self._editor_box.setEnabled(True)
        b = self._draft_bands[row]
        self._syncing_editor = True
        self._ed_name.setText(b.name)
        self._ed_start.set_hz(b.start_hz)
        self._ed_stop.set_hz(b.stop_hz)
        self._ed_color_btn.setStyleSheet(
            f"background: {b.color}; color: #000; font-weight: 600;"
        )
        self._refresh_channel_table(b)
        self._syncing_editor = False

    def _refresh_channel_table(self, band: MarkerBand) -> None:
        self._ch_table.blockSignals(True)
        self._ch_table.setRowCount(len(band.channels))
        for r, ch in enumerate(band.channels):
            chk = QtWidgets.QTableWidgetItem()
            chk.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            chk.setCheckState(Qt.CheckState.Checked if ch.enabled else Qt.CheckState.Unchecked)
            self._ch_table.setItem(r, 0, chk)
            self._ch_table.setItem(r, 1, QtWidgets.QTableWidgetItem(ch.label))
            self._ch_table.setItem(r, 2, QtWidgets.QTableWidgetItem(f"{ch.freq_hz / 1e6:.3f}"))
        self._ch_table.blockSignals(False)

    def _on_editor_changed(self) -> None:
        if self._syncing_editor or not (0 <= self._selected_idx < len(self._draft_bands)):
            return
        b = self._draft_bands[self._selected_idx]
        b.name = self._ed_name.text().strip() or "Band"
        b.start_hz = self._ed_start.hz()
        b.stop_hz = self._ed_stop.hz()
        self._draft_profile = "Custom"
        item = self._band_list.item(self._selected_idx)
        if item is not None:
            self._band_list.blockSignals(True)
            ch_txt = f"  [{len(b.channels)} ch]" if b.channels else ""
            item.setText(f"{b.name}  ({format_frequency_short(b.start_hz)}–{format_frequency_short(b.stop_hz)}){ch_txt}")
            self._band_list.blockSignals(False)

    def _pick_band_color(self) -> None:
        if not (0 <= self._selected_idx < len(self._draft_bands)):
            return
        b = self._draft_bands[self._selected_idx]
        c = QtWidgets.QColorDialog.getColor(QtGui.QColor(b.color), self, "Band color")
        if c.isValid():
            b.color = c.name()
            for ch in b.channels:
                ch.color = b.color
            self._draft_profile = "Custom"
            self._refresh_band_list(select_row=self._selected_idx)

    def _add_band(self) -> None:
        color = DEFAULT_BAND_COLORS[len(self._draft_bands) % len(DEFAULT_BAND_COLORS)]
        start = self.app.sweep_control.get_start()
        stop = self.app.sweep_control.get_end()
        if start <= 0 or stop <= start:
            start, stop = 5_725_000_000, 5_850_000_000
        self._draft_bands.append(
            MarkerBand(f"Band {len(self._draft_bands) + 1}", start, stop, color, True)
        )
        self._draft_profile = "Custom"
        self._refresh_band_list(select_row=len(self._draft_bands) - 1)

    def _remove_band(self) -> None:
        if 0 <= self._selected_idx < len(self._draft_bands):
            del self._draft_bands[self._selected_idx]
            self._draft_profile = "Custom"
            next_row = min(self._selected_idx, len(self._draft_bands) - 1)
            self._refresh_band_list(select_row=next_row)

    def _on_channel_table_changed(self, item: QtWidgets.QTableWidgetItem) -> None:
        if self._syncing_editor or not (0 <= self._selected_idx < len(self._draft_bands)):
            return
        b = self._draft_bands[self._selected_idx]
        r, col = item.row(), item.column()
        if not (0 <= r < len(b.channels)):
            return
        ch = b.channels[r]
        if col == 0:
            ch.enabled = item.checkState() == Qt.CheckState.Checked
        elif col == 1:
            ch.label = item.text().strip() or f"Ch{r + 1}"
        elif col == 2:
            try:
                mhz = float(item.text().strip().replace(",", "."))
                if mhz > 0:
                    ch.freq_hz = int(round(mhz * 1e6))
            except ValueError:
                pass
        self._draft_profile = "Custom"

    def _load_channel_set(self, ch_set: tuple[tuple[str, int], ...]) -> None:
        if not (0 <= self._selected_idx < len(self._draft_bands)):
            return
        b = self._draft_bands[self._selected_idx]
        b.channels = [
            ChannelMarker(label=lbl, freq_hz=f, color=b.color, enabled=True)
            for lbl, f in ch_set
        ]
        self._draft_profile = "Custom"
        self._refresh_channel_table(b)
        self._on_editor_changed()

    def _add_channel(self) -> None:
        if not (0 <= self._selected_idx < len(self._draft_bands)):
            return
        b = self._draft_bands[self._selected_idx]
        lbl = self._ch_new_label.text().strip() or f"Ch{len(b.channels) + 1}"
        hz = self._ch_new_freq.hz()
        if hz <= 0:
            return
        b.channels.append(ChannelMarker(label=lbl, freq_hz=hz, color=b.color, enabled=True))
        self._ch_new_label.clear()
        self._draft_profile = "Custom"
        self._refresh_channel_table(b)
        self._on_editor_changed()

    def _remove_selected_channel(self) -> None:
        if not (0 <= self._selected_idx < len(self._draft_bands)):
            return
        b = self._draft_bands[self._selected_idx]
        r = self._ch_table.currentRow()
        if 0 <= r < len(b.channels):
            del b.channels[r]
            self._draft_profile = "Custom"
            self._refresh_channel_table(b)
            self._on_editor_changed()

    def _clear_channels(self) -> None:
        if not (0 <= self._selected_idx < len(self._draft_bands)):
            return
        b = self._draft_bands[self._selected_idx]
        b.channels.clear()
        self._draft_profile = "Custom"
        self._refresh_channel_table(b)
        self._on_editor_changed()

    def _apply(self, close: bool = False) -> None:
        mgr = self.app.marker_bands
        mgr.show_on_charts = self._chk_show_bands.isChecked()
        mgr.show_channel_lines = self._chk_show_channels.isChecked()
        mgr.set_bands(self._draft_bands, profile_name=self._draft_profile)
        if close:
            self.hide()
