#  NanoVNASaver
#
#  Standalone Markers configuration window: unit-aware frequency inputs,
#  marker profiles (built-in + custom), Min-SWR snap, and add/remove markers.
#  SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import logging
from functools import partial
from typing import TYPE_CHECKING

from PySide6 import QtCore, QtGui, QtWidgets
from PySide6.QtCore import Qt

from ..Formatting import format_frequency_sweep
from ..Marker.Profiles import MarkerSpec
from .SweepSettings import FrequencySpinWidget
from .ui import get_window_icon

if TYPE_CHECKING:
    from ..NanoVNASaver.NanoVNASaver import NanoVNASaver as vna_app

logger = logging.getLogger(__name__)


class StandaloneMarkersWindow(QtWidgets.QWidget):
    """Fast, intuitive configuration dialog for standalone markers (M1..MN) and marker profiles."""

    def __init__(self, app: "vna_app"):
        super().__init__()
        self.app = app
        self._syncing = False
        self._row_widgets: list[dict] = []

        self.setWindowTitle("Markers & marker profiles")
        self.setWindowIcon(get_window_icon())
        self.resize(780, 580)

        QtGui.QShortcut(QtCore.Qt.Key.Key_Escape, self, self.hide)

        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)

        # ---- Top: Profiles ----
        prof_box = QtWidgets.QGroupBox("Marker profiles (one-click apply)")
        prof_v = QtWidgets.QVBoxLayout(prof_box)
        prof_v.setSpacing(6)

        self._prof_grid = QtWidgets.QGridLayout()
        self._prof_grid.setSpacing(6)
        prof_v.addLayout(self._prof_grid)

        prof_actions = QtWidgets.QHBoxLayout()
        prof_actions.setSpacing(6)

        btn_save = QtWidgets.QPushButton("Save current as profile...")
        btn_save.clicked.connect(self._save_profile)
        self._btn_del_prof = QtWidgets.QPushButton("Delete profile")
        self._btn_del_prof.clicked.connect(self._delete_active_profile)

        btn_min = QtWidgets.QPushButton("M1 → Min SWR")
        btn_min.setToolTip("Snap Marker 1 to the lowest SWR in current sweep")
        btn_min.clicked.connect(partial(self._snap_marker_to_min_swr, 0))

        btn_spread = QtWidgets.QPushButton("Spread across sweep")
        btn_spread.setToolTip("Evenly distribute markers across Start – Stop")
        btn_spread.clicked.connect(self._spread_markers)

        prof_actions.addWidget(btn_save)
        prof_actions.addWidget(self._btn_del_prof)
        prof_actions.addStretch(1)
        prof_actions.addWidget(btn_min)
        prof_actions.addWidget(btn_spread)
        prof_v.addLayout(prof_actions)
        root.addWidget(prof_box)

        # ---- Middle: Standalone Markers list ----
        m_box = QtWidgets.QGroupBox("Standalone markers")
        m_v = QtWidgets.QVBoxLayout(m_box)
        m_v.setSpacing(6)

        self._rows_container = QtWidgets.QWidget()
        self._rows_layout = QtWidgets.QVBoxLayout(self._rows_container)
        self._rows_layout.setContentsMargins(2, 2, 2, 2)
        self._rows_layout.setSpacing(6)

        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        scroll.setWidget(self._rows_container)
        m_v.addWidget(scroll, 1)

        m_btns = QtWidgets.QHBoxLayout()
        btn_add = QtWidgets.QPushButton("+ Add marker")
        btn_add.clicked.connect(self._add_marker)
        self._btn_clear = QtWidgets.QPushButton("Clear all (0)")
        self._btn_clear.clicked.connect(self._clear_all_markers)
        m_btns.addWidget(btn_add)
        m_btns.addWidget(self._btn_clear)
        m_btns.addStretch(1)
        m_v.addLayout(m_btns)
        root.addWidget(m_box, 1)

        # ---- Bottom options ----
        opt_box = QtWidgets.QGroupBox("Options")
        opt_h = QtWidgets.QHBoxLayout(opt_box)
        opt_h.setSpacing(12)

        self._chk_delta = QtWidgets.QCheckBox("Enable Delta Marker")
        self._chk_delta.toggled.connect(self._on_delta_toggled)
        self._chk_ref = QtWidgets.QCheckBox("Delta vs Reference")
        self._chk_ref.toggled.connect(self._on_ref_toggled)
        self._chk_lock = QtWidgets.QCheckBox("Lock mouse drag")
        self._chk_lock.toggled.connect(self._on_lock_toggled)

        btn_fields = QtWidgets.QPushButton("Displayed fields ...")
        btn_fields.clicked.connect(self._open_fields_settings)

        opt_h.addWidget(self._chk_delta)
        opt_h.addWidget(self._chk_ref)
        opt_h.addWidget(self._chk_lock)
        opt_h.addStretch(1)
        opt_h.addWidget(btn_fields)
        root.addWidget(opt_box)

        # ---- Footer ----
        footer = QtWidgets.QHBoxLayout()
        footer.addStretch(1)
        btn_close = QtWidgets.QPushButton("Close")
        btn_close.setDefault(True)
        btn_close.setMinimumWidth(100)
        btn_close.clicked.connect(self.hide)
        footer.addWidget(btn_close)
        root.addLayout(footer)

        self.app.marker_profiles.changed.connect(self._rebuild_profile_buttons)

    # ------------------------------------------------------------------
    # Profiles
    # ------------------------------------------------------------------
    def _rebuild_profile_buttons(self) -> None:
        while self._prof_grid.count():
            item = self._prof_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        mgr = self.app.marker_profiles
        names = mgr.profile_names()
        cols = 3
        for i, name in enumerate(names):
            btn = QtWidgets.QPushButton(name)
            btn.setCheckable(True)
            btn.setChecked(name == mgr.active_profile)
            btn.setFixedHeight(28)
            btn.clicked.connect(partial(self.apply_profile, name))
            self._prof_grid.addWidget(btn, i // cols, i % cols)

        self._btn_del_prof.setEnabled(mgr.is_custom(mgr.active_profile))

    def apply_profile(self, name: str) -> None:
        mgr = self.app.marker_profiles
        specs = mgr.get_profile(name)
        if specs is None:
            return
        setup = self.app.windows.get("setup")
        if setup is not None:
            while len(self.app.markers) < len(specs):
                setup.addMarker()
            while len(self.app.markers) > len(specs):
                setup.removeMarker()

        for i, spec in enumerate(specs):
            if i >= len(self.app.markers):
                break
            m = self.app.markers[i]
            m.name = spec.name
            m.group_box.setTitle(spec.name)
            m.setColor(QtGui.QColor(spec.color))
            m.setFrequency(format_frequency_sweep(spec.freq_hz))

        mgr.set_active(name)
        self._rebuild_rows()
        if hasattr(self.app, "sync_marker_panel_visibility"):
            self.app.sync_marker_panel_visibility()

    def _save_profile(self) -> None:
        name, ok = QtWidgets.QInputDialog.getText(
            self, "Save marker profile", "Profile name:"
        )
        if not (ok and name.strip()):
            return
        specs = [
            MarkerSpec(
                name=m.name,
                freq_hz=max(0, m.freq),
                color=m.color.name(),
            )
            for m in self.app.markers
        ]
        self.app.marker_profiles.save_profile(name.strip(), specs)
        self._rebuild_profile_buttons()

    def _delete_active_profile(self) -> None:
        mgr = self.app.marker_profiles
        if mgr.is_custom(mgr.active_profile):
            mgr.delete_profile(mgr.active_profile)
            self._rebuild_profile_buttons()

    # ------------------------------------------------------------------
    # Marker rows
    # ------------------------------------------------------------------
    def _rebuild_rows(self) -> None:
        while self._rows_layout.count():
            item = self._rows_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._row_widgets.clear()

        self._active_radio_group = QtWidgets.QButtonGroup(self)
        self._active_radio_group.setExclusive(True)

        self._syncing = True
        if not self.app.markers:
            empty = QtWidgets.QLabel(
                "No standalone markers active. Click '+ Add marker' or pick a profile above."
            )
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet("opacity: 0.7; padding: 24px;")
            self._rows_layout.addWidget(empty)

        for i, m in enumerate(self.app.markers):
            row_w = QtWidgets.QFrame()
            row_h = QtWidgets.QHBoxLayout(row_w)
            row_h.setContentsMargins(4, 2, 4, 2)
            row_h.setSpacing(6)

            radio = QtWidgets.QRadioButton(f"M{i + 1}")
            radio.setChecked(m.isMouseControlledRadioButton.isChecked())
            radio.setToolTip("Active marker for mouse click/drag on charts")
            radio.clicked.connect(partial(self._set_mouse_marker, i))
            self._active_radio_group.addButton(radio)

            color_btn = QtWidgets.QPushButton()
            color_btn.setFixedSize(24, 24)
            color_btn.setStyleSheet(
                f"background: {m.color.name()}; border-radius: 4px; border: 1px solid #666;"
            )
            color_btn.setToolTip("Change marker color")
            color_btn.clicked.connect(partial(self._pick_color, i))

            name_ed = QtWidgets.QLineEdit(m.name)
            name_ed.setFixedWidth(105)
            name_ed.setPlaceholderText(f"Marker {i + 1}")
            name_ed.editingFinished.connect(
                partial(self._on_name_edited, i, name_ed)
            )

            cur_hz = (
                m.freq if m.freq > 0 else self.app.sweep_control.get_start()
            )
            if cur_hz <= 0:
                cur_hz = 100_000_000
            freq_spin = FrequencySpinWidget(cur_hz)
            freq_spin.valueChanged.connect(partial(self._on_freq_changed, i))

            btn_min = QtWidgets.QPushButton("↓ Min")
            btn_min.setFixedWidth(52)
            btn_min.setToolTip(
                "Snap this marker to minimum SWR in current sweep"
            )
            btn_min.clicked.connect(partial(self._snap_marker_to_min_swr, i))

            readout = QtWidgets.QLabel(self._format_marker_readout(m))
            readout.setFixedWidth(125)
            readout.setAlignment(
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            )
            readout.setStyleSheet("opacity: 0.85;")

            btn_del = QtWidgets.QPushButton("✕")
            btn_del.setFixedSize(24, 24)
            btn_del.setToolTip(f"Remove {m.name}")
            btn_del.clicked.connect(partial(self._remove_marker_at, i))

            row_h.addWidget(radio)
            row_h.addWidget(color_btn)
            row_h.addWidget(name_ed)
            row_h.addWidget(freq_spin, 1)
            row_h.addWidget(btn_min)
            row_h.addWidget(readout)
            row_h.addWidget(btn_del)

            self._rows_layout.addWidget(row_w)
            self._row_widgets.append(
                {
                    "color_btn": color_btn,
                    "name_ed": name_ed,
                    "freq_spin": freq_spin,
                    "readout": readout,
                }
            )

        self._rows_layout.addStretch(1)
        self._btn_clear.setEnabled(len(self.app.markers) > 0)
        self._chk_delta.setEnabled(len(self.app.markers) >= 2)
        self._syncing = False

    def _format_marker_readout(self, m) -> str:
        s11 = getattr(self.app.data, "s11", None)
        if not s11 or m.location < 0 or m.location >= len(s11):
            return "—"
        dp = s11[m.location]
        return f"SWR {dp.vswr:.2f} · {dp.gain:.1f} dB"

    def _refresh_readouts(self) -> None:
        for i, rw in enumerate(self._row_widgets):
            if i < len(self.app.markers):
                rw["readout"].setText(
                    self._format_marker_readout(self.app.markers[i])
                )

    def _set_mouse_marker(self, idx: int) -> None:
        if 0 <= idx < len(self.app.markers):
            self.app.markers[idx].isMouseControlledRadioButton.setChecked(True)

    def _pick_color(self, idx: int) -> None:
        if not (0 <= idx < len(self.app.markers)):
            return
        m = self.app.markers[idx]
        c = QtWidgets.QColorDialog.getColor(
            m.color, self, f"Color for {m.name}"
        )
        if c.isValid():
            m.setColor(c)
            self.app.markerUpdated(m)
            self.app.marker_profiles.set_active("Custom")
            if idx < len(self._row_widgets):
                self._row_widgets[idx]["color_btn"].setStyleSheet(
                    f"background: {c.name()}; border-radius: 4px; border: 1px solid #666;"
                )

    def _on_name_edited(self, idx: int, edit: QtWidgets.QLineEdit) -> None:
        if self._syncing or not (0 <= idx < len(self.app.markers)):
            return
        m = self.app.markers[idx]
        title = edit.text().strip() or f"Marker {idx + 1}"
        m.name = title
        m.group_box.setTitle(title)
        self.app.marker_profiles.set_active("Custom")

    def _on_freq_changed(self, idx: int, hz: int) -> None:
        if self._syncing or not (0 <= idx < len(self.app.markers)) or hz <= 0:
            return
        m = self.app.markers[idx]
        m.setFrequency(format_frequency_sweep(hz))
        self.app.markerUpdated(m)
        self.app.marker_profiles.set_active("Custom")
        self._refresh_readouts()

    def _snap_marker_to_min_swr(self, idx: int) -> None:
        s11 = getattr(self.app.data, "s11", None)
        if not s11 or not (0 <= idx < len(self.app.markers)):
            return
        best = min(s11, key=lambda d: d.vswr)
        m = self.app.markers[idx]
        m.setFrequency(format_frequency_sweep(best.freq))
        self.app.markerUpdated(m)
        if idx < len(self._row_widgets):
            self._syncing = True
            self._row_widgets[idx]["freq_spin"].set_hz(best.freq)
            self._syncing = False
        self._refresh_readouts()

    def _spread_markers(self) -> None:
        n = len(self.app.markers)
        if n == 0:
            return
        start = self.app.sweep_control.get_start()
        stop = self.app.sweep_control.get_end()
        if start <= 0 or stop <= start:
            return
        for i, m in enumerate(self.app.markers):
            frac = 0.5 if n == 1 else i / (n - 1)
            hz = round(start + frac * (stop - start))
            m.setFrequency(format_frequency_sweep(hz))
            self.app.markerUpdated(m)
        self.app.marker_profiles.set_active("Custom")
        self._rebuild_rows()

    def _add_marker(self) -> None:
        setup = self.app.windows.get("setup")
        if setup is not None:
            setup.addMarker()
            # Initialize newly added marker inside current sweep range
            m = self.app.markers[-1]
            start = self.app.sweep_control.get_start()
            stop = self.app.sweep_control.get_end()
            if start > 0 and stop > start:
                m.setFrequency(format_frequency_sweep((start + stop) // 2))
            self.app.marker_profiles.set_active("Custom")
            self._rebuild_rows()

    def _remove_marker_at(self, idx: int) -> None:
        setup = self.app.windows.get("setup")
        if setup is not None:
            setup.removeMarkerAt(idx)
            self.app.marker_profiles.set_active(
                "Off (0 markers)" if not self.app.markers else "Custom"
            )
            self._rebuild_rows()

    def _clear_all_markers(self) -> None:
        self.apply_profile("Off (0 markers)")

    # ------------------------------------------------------------------
    # Options sync
    # ------------------------------------------------------------------
    def _on_delta_toggled(self, checked: bool) -> None:
        if not self._syncing:
            self.app.marker_control.check_delta.setChecked(checked)

    def _on_ref_toggled(self, checked: bool) -> None:
        if not self._syncing:
            self.app.marker_control.check_delta_reference.setChecked(checked)

    def _on_lock_toggled(self, checked: bool) -> None:
        if not self._syncing and hasattr(
            self.app.marker_control, "lock_radiobutton"
        ):
            self.app.marker_control.lock_radiobutton.setChecked(checked)

    def _open_fields_settings(self) -> None:
        setup = self.app.windows.get("setup")
        if setup is not None and hasattr(setup, "marker_window"):
            setup.marker_window.show()
            setup.marker_window.raise_()

    def showEvent(self, event: QtGui.QShowEvent) -> None:
        super().showEvent(event)
        self._syncing = True
        self._chk_delta.setChecked(
            self.app.marker_control.check_delta.isChecked()
        )
        self._chk_ref.setChecked(
            self.app.marker_control.check_delta_reference.isChecked()
        )
        if hasattr(self.app.marker_control, "lock_radiobutton"):
            self._chk_lock.setChecked(
                self.app.marker_control.lock_radiobutton.isChecked()
            )
        self._syncing = False
        self._rebuild_profile_buttons()
        self._rebuild_rows()
