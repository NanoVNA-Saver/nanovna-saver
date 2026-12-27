#  NanoVNASaver
#
#  Compact Markers & Bands control box for the left sidebar.
#  Standalone markers (0..N) are configured via StandaloneMarkersWindow.
#  SPDX-License-Identifier: GPL-3.0-or-later
import logging
from typing import TYPE_CHECKING

from PySide6 import QtWidgets
from PySide6.QtWidgets import QCheckBox

from ..Defaults import get_app_config
from ..Marker.Widget import Marker
from .Control import Control

if TYPE_CHECKING:
    from ..NanoVNASaver.NanoVNASaver import NanoVNASaver as vna_app

logger = logging.getLogger(__name__)


class MarkerControl(Control):
    def __init__(self, app: "vna_app"):
        super().__init__(app, "Markers && Bands")

        app_config = get_app_config()
        initial_count = max(0, int(app_config.chart.marker_count))
        for i in range(initial_count):
            marker = Marker("", self.app.settings)
            marker.updated.connect(self.app.markerUpdated)
            self.app.markers.append(marker)
            if i == 0:
                marker.isMouseControlledRadioButton.setChecked(True)

        # Hidden state widgets kept for compatibility with existing hooks & options
        self.check_delta = QCheckBox("Enable Delta Marker")
        self.check_delta.toggled.connect(self.toggle_delta)
        self.check_delta.setDisabled(len(self.app.markers) < 2)

        self.check_delta_reference = QCheckBox("Reference")
        self.check_delta_reference.toggled.connect(self.toggle_delta_reference)

        self.lock_radiobutton = QtWidgets.QRadioButton("Locked")

        # Compact buttons with inline live summary (no clipped multi-line labels)
        self.btn_marker_bands = QtWidgets.QPushButton("Bands: Off")
        self.btn_marker_bands.setFixedHeight(26)
        self.btn_marker_bands.clicked.connect(
            lambda: self.app.display_window("marker_bands")
        )
        self.layout.addRow(self.btn_marker_bands)

        self.btn_markers_cfg = QtWidgets.QPushButton("Markers: Off (0)")
        self.btn_markers_cfg.setFixedHeight(26)
        self.btn_markers_cfg.clicked.connect(
            lambda: self.app.display_window("markers")
        )
        self.layout.addRow(self.btn_markers_cfg)

        self.app.marker_profiles.changed.connect(self.sync_marker_profiles)
        self.sync_marker_profiles()
        self.app.marker_bands.changed.connect(self.sync_band_profiles)
        self.sync_band_profiles()

    def sync_marker_profiles(self):
        cnt = len(self.app.markers)
        txt = "Markers: Off (0)" if cnt == 0 else f"Markers: {cnt} active..."
        self.btn_markers_cfg.setText(txt)

    def sync_band_profiles(self):
        mgr = self.app.marker_bands
        self.btn_marker_bands.setText(f"Bands: {mgr.active_short_summary()}...")
        self.btn_marker_bands.setToolTip(mgr.active_tooltip())

    def toggle_frame(self):
        app_config = get_app_config()
        hidden = not self.app.marker_frame.isHidden()
        app_config.gui.markers_hidden = hidden
        self.app.marker_frame.setHidden(hidden)
        if hasattr(self.app, "tb_btn_data"):
            self.app.tb_btn_data.setChecked(not hidden)

    def toggle_delta(self):
        self.app.delta_marker_layout.setVisible(
            self.check_delta.isChecked() and len(self.app.markers) >= 2
        )

    def toggle_delta_reference(self):
        self.app.marker_ref = bool(self.check_delta_reference.isChecked())
        if self.app.marker_ref:
            new_name = "Delta Reference - Marker 1"
        else:
            new_name = "Delta Marker 2 - Marker 1"
        self.app.delta_marker.group_box.setTitle(new_name)
        self.app.delta_marker.resetLabels()
