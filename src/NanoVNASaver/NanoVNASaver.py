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
import contextlib
import logging
import threading
from time import localtime, strftime

from PySide6 import QtCore, QtGui, QtWidgets
from PySide6.QtCore import QObject
from PySide6.QtWidgets import QWidget

from .About import VERSION
from .Calibration import Calibration
from .Charts import (
    CapacitanceChart,
    CombinedLogMagChart,
    GroupDelayChart,
    InductanceChart,
    LogMagChart,
    MagnitudeChart,
    MagnitudeZChart,
    MagnitudeZSeriesChart,
    MagnitudeZShuntChart,
    PermeabilityChart,
    PhaseChart,
    PolarChart,
    QualityFactorChart,
    RealImaginaryMuChart,
    RealImaginaryZChart,
    RealImaginaryZSeriesChart,
    RealImaginaryZShuntChart,
    SmithChart,
    SParameterChart,
    TDRChart,
    VSWRChart,
)
from .Charts.Chart import Chart
from .Controls.MarkerControl import MarkerControl
from .Controls.SerialControl import SerialControl
from .Controls.SweepControl import SweepControl
from .Defaults import APP_SETTINGS, AppSettings, get_app_config
from .Formatting import (
    format_frequency,
    format_frequency_short,
    format_gain,
    format_vswr,
)
from .Hardware.Hardware import Interface
from .Hardware.VNA import VNA
from .Marker.Bands import MarkerBandManager
from .Marker.Delta import DeltaMarker
from .Marker.Profiles import MarkerProfileManager
from .Marker.Widget import Marker
from .RFTools import corr_att_data
from .Settings.Bands import BandsModel
from .Settings.Sweep import Sweep
from .SweepWorker import SweepWorker
from .Touchstone import Touchstone
from .Windows import (
    AboutWindow,
    AnalysisWindow,
    CalibrationWindow,
    DeviceSettingsWindow,
    DisplaySettingsWindow,
    FilesWindow,
    SweepSettingsWindow,
    TDRWindow,
)
from .Windows.MarkerBands import BandStatsWidget, MarkerBandsWindow
from .Windows.StandaloneMarkers import StandaloneMarkersWindow
from .Windows.ui import get_window_icon

logger = logging.getLogger(__name__)

WORKING_KILL_TIME_MS = 10 * 1000


class Communicate(QObject):
    data_available = QtCore.Signal()


class NanoVNASaver(QWidget):
    version = VERSION
    scale_factor = 1.0

    def __init__(self) -> None:
        super().__init__()
        self.communicate = Communicate()
        self.s21att = 0.0
        self.setWindowIcon(get_window_icon())
        # TODO APP_SETTINGS should be used instead app.setting\
        self.settings: AppSettings = APP_SETTINGS
        app_config = self.settings.restore_config()
        self.threadpool = QtCore.QThreadPool()
        self.sweep = Sweep()
        self.worker = SweepWorker(self)

        self.worker.signals.updated.connect(self.dataUpdated)
        self.worker.signals.finished.connect(self.sweepFinished)
        self.worker.signals.sweep_error.connect(self.showSweepError)

        self.markers: list[Marker] = []
        self.marker_ref = False

        self.marker_column = QtWidgets.QVBoxLayout()
        self.marker_frame = QtWidgets.QFrame()
        self.marker_column.setContentsMargins(0, 0, 0, 0)
        self.marker_frame.setLayout(self.marker_column)

        self.interface = Interface("serial", "None")
        self.vna: VNA = VNA(self.interface)

        self.calibration: Calibration = Calibration()
        self.marker_bands: MarkerBandManager = MarkerBandManager(self.settings)
        self.marker_profiles: MarkerProfileManager = MarkerProfileManager(
            self.settings
        )
        self.sweep_control = SweepControl(self)
        self.marker_control = MarkerControl(self)
        self.serial_control = SerialControl(self)
        self.serial_control.connected.connect(
            self.sweep_control.update_sweep_btn
        )

        self.bands: BandsModel = BandsModel()

        self.dataLock = threading.Lock()
        self.data: Touchstone = Touchstone()
        self.ref_data: Touchstone = Touchstone()

        self.sweepSource = ""
        self.referenceSource = ""

        logger.debug("Building user interface")

        self.baseTitle = f"NanoVNA Saver {NanoVNASaver.version}"
        self.updateTitle()

        outer = QtWidgets.QVBoxLayout()
        outer.setContentsMargins(6, 4, 6, 6)
        outer.setSpacing(6)
        self.setLayout(outer)
        self.resize(
            min(app_config.gui.window_width, 1440),
            min(app_config.gui.window_height, 900),
        )
        self.setMinimumSize(860, 560)
        self.setSizePolicy(
            QtWidgets.QSizePolicy.Policy.MinimumExpanding,
            QtWidgets.QSizePolicy.Policy.MinimumExpanding,
        )

        self.top_toolbar = self._build_top_toolbar()
        outer.addWidget(self.top_toolbar)

        layout = QtWidgets.QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        outer.addLayout(layout, 1)

        self.charts = {
            "s11": {
                "capacitance": CapacitanceChart("S11 Serial C"),
                "group_delay": GroupDelayChart("S11 Group Delay"),
                "inductance": InductanceChart("S11 Serial L"),
                "log_mag": LogMagChart("S11 Return Loss"),
                "magnitude": MagnitudeChart("|S11|"),
                "magnitude_z": MagnitudeZChart("S11 |Z|"),
                "permeability": PermeabilityChart(
                    "S11 R/\N{GREEK SMALL LETTER OMEGA} &"
                    " X/\N{GREEK SMALL LETTER OMEGA}"
                ),
                "phase": PhaseChart("S11 Phase"),
                "q_factor": QualityFactorChart("S11 Quality Factor"),
                "real_imag": RealImaginaryZChart("S11 R+jX"),
                "real_imag_mu": RealImaginaryMuChart(
                    "S11 \N{GREEK SMALL LETTER MU}"
                ),
                "smith": SmithChart("S11 Smith Chart"),
                "s_parameter": SParameterChart("S11 Real/Imaginary"),
                "vswr": VSWRChart("S11 VSWR"),
                "sa_dbm": LogMagChart("Signal Analyser dBm"),
            },
            "s21": {
                "group_delay": GroupDelayChart(
                    "S21 Group Delay", reflective=False
                ),
                "log_mag": LogMagChart("S21 Gain"),
                "magnitude": MagnitudeChart("|S21|"),
                "magnitude_z_shunt": MagnitudeZShuntChart("S21 |Z| shunt"),
                "magnitude_z_series": MagnitudeZSeriesChart("S21 |Z| series"),
                "real_imag_shunt": RealImaginaryZShuntChart("S21 R+jX shunt"),
                "real_imag_series": RealImaginaryZSeriesChart(
                    "S21 R+jX series"
                ),
                "phase": PhaseChart("S21 Phase"),
                "polar": PolarChart("S21 Polar Plot"),
                "s_parameter": SParameterChart("S21 Real/Imaginary"),
            },
            "combined": {
                "log_mag": CombinedLogMagChart("S11 & S21 LogMag"),
            },
        }
        self.tdr_chart: TDRChart = TDRChart("TDR")
        self.tdr_mainwindow_chart = TDRChart("TDR")

        # List of all the S11 charts, for selecting
        self.s11charts = list(self.charts["s11"].values())

        # List of all the S21 charts, for selecting
        self.s21charts = list(self.charts["s21"].values())

        # List of all charts that use both S11 and S21
        self.combinedCharts = list(self.charts["combined"].values())

        # List of all charts that can be selected for display
        self.selectable_charts = (
            self.s11charts
            + self.s21charts
            + self.combinedCharts
            + [
                self.tdr_mainwindow_chart,
            ]
        )

        # List of all charts that subscribe to updates (including duplicates!)
        self.subscribing_charts = []
        self.subscribing_charts.extend(self.selectable_charts)
        self.subscribing_charts.append(self.tdr_chart)

        for c in self.subscribing_charts:
            c.popout_requested.connect(self.popoutChart)

        self.charts_layout = QtWidgets.QGridLayout()
        self.charts_layout.setContentsMargins(0, 0, 0, 0)
        self.charts_layout.setSpacing(6)
        self.chart_slots: dict[tuple[int, int], Chart] = {}

        QtGui.QShortcut(QtGui.QKeySequence("Ctrl+Q"), self, self.close)
        QtGui.QShortcut(
            QtGui.QKeySequence("Ctrl+1"), self, self.toggle_left_panel
        )
        QtGui.QShortcut(
            QtGui.QKeySequence("Ctrl+2"),
            self,
            self.marker_control.toggle_frame,
        )

        ###############################################################
        #  Create main layout
        ###############################################################

        left_widget = QWidget()
        left_column = QtWidgets.QVBoxLayout(left_widget)
        left_column.setContentsMargins(0, 0, 4, 0)
        left_column.setSpacing(6)

        self.left_scroll = QtWidgets.QScrollArea()
        self.left_scroll.setWidgetResizable(True)
        self.left_scroll.setHorizontalScrollBarPolicy(
            QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.left_scroll.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        self.left_scroll.setFixedWidth(266)
        self.left_scroll.setWidget(left_widget)

        show_left = self.settings.value("ShowLeftPanel", False, bool)
        self.left_scroll.setVisible(show_left)
        self.tb_btn_controls.setChecked(show_left)

        right_column = QtWidgets.QVBoxLayout()
        right_column.setContentsMargins(0, 0, 0, 0)
        right_column.addLayout(self.charts_layout)

        self.marker_frame.setMinimumWidth(295)
        self.marker_frame.setHidden(app_config.gui.markers_hidden)
        self.tb_btn_data.setChecked(not app_config.gui.markers_hidden)

        chart_widget = QWidget()
        chart_widget.setLayout(right_column)
        self.splitter = QtWidgets.QSplitter()
        self.splitter.addWidget(self.marker_frame)
        self.splitter.addWidget(chart_widget)
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)

        self.splitter.restoreState(app_config.gui.splitter_sizes)
        if not app_config.gui.markers_hidden:
            sizes = self.splitter.sizes()
            if len(sizes) == 2 and (sizes[0] < 295 or sizes[0] > 380):
                self.splitter.setSizes([315, max(600, sum(sizes) - 315)])

        layout.addWidget(self.left_scroll)
        layout.addWidget(self.splitter, 1)

        ###############################################################
        #  Windows
        ###############################################################

        self.windows: dict[str, QtWidgets.QDialog] = {
            "about": AboutWindow(self),
            "analysis": AnalysisWindow(self),
            "calibration": CalibrationWindow(self),
            "device_settings": DeviceSettingsWindow(self),
            "file": FilesWindow(self),
            "marker_bands": MarkerBandsWindow(self),
            "markers": StandaloneMarkersWindow(self),
            "sweep_settings": SweepSettingsWindow(self),
            "setup": DisplaySettingsWindow(self),
            "tdr": TDRWindow(self),
        }

        ###############################################################
        #  Sweep control
        ###############################################################

        left_column.addWidget(self.sweep_control)

        # ###############################################################
        #  Marker control
        ###############################################################

        left_column.addWidget(self.marker_control)

        for c in self.subscribing_charts:
            c.setMarkers(self.markers)
            c.setBands(self.bands)
            c.setMarkerBands(self.marker_bands)

        self.marker_bands.changed.connect(self._on_marker_bands_changed)

        self.marker_data_layout = QtWidgets.QVBoxLayout()
        self.marker_data_layout.setContentsMargins(0, 0, 0, 0)
        self.marker_data_layout.setSpacing(4)

        for m in self.markers:
            self.marker_data_layout.addWidget(m.get_data_layout())

        self.marker_scroll = QWidget()
        self.marker_scroll.setLayout(self.marker_data_layout)
        self.marker_scroll.setSizePolicy(
            QtWidgets.QSizePolicy.Policy.Expanding,
            QtWidgets.QSizePolicy.Policy.Minimum,
        )
        self.marker_scroll.setVisible(len(self.markers) > 0)

        # init delta marker (but assume only one marker exists)
        self.delta_marker = DeltaMarker("Delta Marker 2 - Marker 1")
        self.delta_marker_layout = self.delta_marker.get_data_layout()
        self.delta_marker_layout.hide()

        self.band_stats_widget = BandStatsWidget(self)

        ###############################################################
        #  Compact Sweep Summary (S11 / S21 / Analysis)
        ###############################################################

        summary_box = QtWidgets.QGroupBox("Sweep summary")
        summary_box.setSizePolicy(
            QtWidgets.QSizePolicy.Policy.Expanding,
            QtWidgets.QSizePolicy.Policy.Minimum,
        )
        summary_layout = QtWidgets.QFormLayout(summary_box)
        summary_layout.setContentsMargins(6, 4, 6, 4)
        summary_layout.setVerticalSpacing(2)
        summary_layout.setHorizontalSpacing(6)

        self.s11_min_swr_label = QtWidgets.QLabel()
        summary_layout.addRow("S11 min SWR:", self.s11_min_swr_label)
        self.s11_min_rl_label = QtWidgets.QLabel()
        summary_layout.addRow("Return loss:", self.s11_min_rl_label)
        self.s21_min_gain_label = QtWidgets.QLabel()
        summary_layout.addRow("S21 min:", self.s21_min_gain_label)
        self.s21_max_gain_label = QtWidgets.QLabel()
        summary_layout.addRow("S21 max:", self.s21_max_gain_label)

        btn_show_analysis = QtWidgets.QPushButton("Analysis ...")
        btn_show_analysis.setFixedHeight(22)
        btn_show_analysis.clicked.connect(
            lambda: self.display_window("analysis")
        )
        summary_layout.addRow(btn_show_analysis)

        # Single unified scrollable Data column — zero nested scrollbars, zero wasted gaps
        self.data_content = QWidget()
        data_v = QtWidgets.QVBoxLayout(self.data_content)
        data_v.setContentsMargins(0, 0, 4, 0)
        data_v.setSpacing(6)
        data_v.setSizeConstraint(QtWidgets.QLayout.SizeConstraint.SetMinimumSize)
        data_v.addWidget(self.band_stats_widget)
        data_v.addWidget(self.marker_scroll)
        data_v.addWidget(self.delta_marker_layout)
        data_v.addWidget(summary_box)
        data_v.addStretch(1)

        self.data_scroll = QtWidgets.QScrollArea()
        self.data_scroll.setWidgetResizable(True)
        self.data_scroll.setHorizontalScrollBarPolicy(
            QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.data_scroll.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        self.data_scroll.setWidget(self.data_content)
        self.marker_column.addWidget(self.data_scroll, 1)

        ###############################################################
        # TDR
        ###############################################################

        self.tdr_chart.tdrWindow = self.windows["tdr"]
        self.tdr_mainwindow_chart.tdrWindow = self.windows["tdr"]
        self.windows["tdr"].updated.connect(self.tdr_chart.update)
        self.windows["tdr"].updated.connect(self.tdr_mainwindow_chart.update)

        tdr_control_box = QtWidgets.QGroupBox()
        tdr_control_box.setTitle("TDR")
        tdr_control_layout = QtWidgets.QFormLayout()
        tdr_control_box.setLayout(tdr_control_layout)

        self.tdr_result_label = QtWidgets.QLabel()
        self.tdr_result_label.setMinimumHeight(20)
        tdr_control_layout.addRow(
            "Estimated cable length:", self.tdr_result_label
        )

        self.tdr_button = QtWidgets.QPushButton("Time Domain Reflectometry ...")
        self.tdr_button.setMinimumHeight(20)
        self.tdr_button.clicked.connect(lambda: self.display_window("tdr"))

        tdr_control_layout.addRow(self.tdr_button)

        left_column.addWidget(tdr_control_box)

        ###############################################################
        #  Spacer
        ###############################################################

        left_column.addSpacerItem(
            QtWidgets.QSpacerItem(
                1,
                1,
                QtWidgets.QSizePolicy.Policy.Fixed,
                QtWidgets.QSizePolicy.Policy.Expanding,
            )
        )

        ###############################################################
        #  Reference control
        ###############################################################

        reference_control_box = QtWidgets.QGroupBox()
        reference_control_box.setTitle("Reference sweep")
        reference_control_layout = QtWidgets.QFormLayout(reference_control_box)

        btn_set_reference = QtWidgets.QPushButton("Set current as reference")
        btn_set_reference.setMinimumHeight(20)
        btn_set_reference.clicked.connect(self.setReference)
        self.btnResetReference = QtWidgets.QPushButton("Reset reference")
        self.btnResetReference.setMinimumHeight(20)
        self.btnResetReference.clicked.connect(self.resetReference)
        self.btnResetReference.setDisabled(True)

        reference_control_layout.addRow(btn_set_reference)
        reference_control_layout.addRow(self.btnResetReference)

        left_column.addWidget(reference_control_box)

        ###############################################################
        #  Serial control
        ###############################################################

        left_column.addWidget(self.serial_control)

        ###############################################################
        #  Calibration
        ###############################################################

        btnOpenCalibrationWindow = QtWidgets.QPushButton("Calibration ...")
        btnOpenCalibrationWindow.setMinimumHeight(20)
        self.calibrationWindow = CalibrationWindow(self)
        btnOpenCalibrationWindow.clicked.connect(
            lambda: self.display_window("calibration")
        )

        ###############################################################
        #  Display setup
        ###############################################################

        btn_display_setup = QtWidgets.QPushButton("Display setup ...")
        btn_display_setup.setMinimumHeight(20)
        btn_display_setup.clicked.connect(lambda: self.display_window("setup"))

        btn_about = QtWidgets.QPushButton("About ...")
        btn_about.setMinimumHeight(20)

        btn_about.clicked.connect(lambda: self.display_window("about"))

        btn_open_file_window = QtWidgets.QPushButton("Files ...")
        btn_open_file_window.setMinimumHeight(20)

        btn_open_file_window.clicked.connect(
            lambda: self.display_window("file")
        )

        button_grid = QtWidgets.QGridLayout()
        button_grid.addWidget(btn_open_file_window, 0, 0)
        button_grid.addWidget(btnOpenCalibrationWindow, 0, 1)
        button_grid.addWidget(btn_display_setup, 1, 0)
        button_grid.addWidget(btn_about, 1, 1)
        left_column.addLayout(button_grid)

        # Sync top toolbar with sweep, connection, and band profile state
        self.serial_control.connected.connect(self._on_vna_connection_changed)
        self.sweep_control.inputs["Start"].textChanged.connect(
            self.update_toolbar_range
        )
        self.sweep_control.inputs["Stop"].textChanged.connect(
            self.update_toolbar_range
        )
        self.sweep_control.input_segments.textChanged.connect(
            self.update_toolbar_range
        )
        self.marker_bands.changed.connect(self._sync_toolbar_bands)
        self._sync_toolbar_bands()
        # Restore active marker profile (names, colors, frequencies) on startup
        if (
            self.marker_profiles.active_profile != "Custom"
            and self.marker_profiles.get_profile(
                self.marker_profiles.active_profile
            )
            is not None
        ):
            self.windows["markers"].apply_profile(
                self.marker_profiles.active_profile
            )
        self.sync_marker_panel_visibility()
        self.update_toolbar_range()
        self._on_vna_connection_changed(False)

        logger.debug("Finished building interface")

    # ------------------------------------------------------------------
    # Top action toolbar & collapsible sidebars
    # ------------------------------------------------------------------
    def _build_top_toolbar(self) -> QtWidgets.QFrame:
        bar = QtWidgets.QFrame()
        bar.setFrameShape(QtWidgets.QFrame.Shape.StyledPanel)
        bar.setFixedHeight(38)
        lay = QtWidgets.QHBoxLayout(bar)
        lay.setContentsMargins(5, 3, 5, 3)
        lay.setSpacing(4)

        self.tb_btn_controls = QtWidgets.QPushButton("☰ Controls")
        self.tb_btn_controls.setCheckable(True)
        self.tb_btn_controls.setToolTip("Show/hide left control panel (Ctrl+1)")
        self.tb_btn_controls.clicked.connect(self.toggle_left_panel)

        self.tb_btn_data = QtWidgets.QPushButton("◧ Data")
        self.tb_btn_data.setCheckable(True)
        self.tb_btn_data.setToolTip("Show/hide markers & band statistics panel (Ctrl+2)")
        self.tb_btn_data.clicked.connect(self.marker_control.toggle_frame)

        sep1 = QtWidgets.QFrame()
        sep1.setFrameShape(QtWidgets.QFrame.Shape.VLine)

        self.tb_btn_range = QtWidgets.QPushButton("Sweep range ...")
        self.tb_btn_range.setToolTip("Open Sweep settings (presets & custom range)")
        self.tb_btn_range.clicked.connect(
            lambda: self.display_window("sweep_settings")
        )

        self.tb_btn_sweep = QtWidgets.QPushButton("▶ Sweep")
        self.tb_btn_sweep.setEnabled(False)
        self.tb_btn_sweep.setStyleSheet(
            "QPushButton:enabled { font-weight: 600; padding: 3px 10px; }"
        )
        self.tb_btn_sweep.clicked.connect(self.sweep_start)

        self.tb_btn_stop = QtWidgets.QPushButton("■ Stop")
        self.tb_btn_stop.setDisabled(True)
        self.tb_btn_stop.clicked.connect(self.worker.quit)

        self.tb_progress = QtWidgets.QProgressBar()
        self.tb_progress.setMaximum(100)
        self.tb_progress.setValue(0)
        self.tb_progress.setFixedWidth(56)
        self.tb_progress.setFixedHeight(14)
        self.tb_progress.setTextVisible(False)

        sep2 = QtWidgets.QFrame()
        sep2.setFrameShape(QtWidgets.QFrame.Shape.VLine)

        self.tb_band_combo = QtWidgets.QComboBox()
        self.tb_band_combo.setMinimumWidth(120)
        self.tb_band_combo.setMaximumWidth(175)
        self.tb_band_combo.setToolTip("Active marker-band preset")
        self.tb_band_combo.currentTextChanged.connect(
            self._on_toolbar_band_changed
        )

        self.tb_btn_bands = QtWidgets.QPushButton("Bands...")
        self.tb_btn_bands.setToolTip("Configure marker bands & channel presets")
        self.tb_btn_bands.clicked.connect(
            lambda: self.display_window("marker_bands")
        )

        self.tb_btn_markers = QtWidgets.QPushButton("Markers...")
        self.tb_btn_markers.setToolTip(
            "Configure standalone markers (M1..MN) & marker profiles"
        )
        self.tb_btn_markers.clicked.connect(
            lambda: self.display_window("markers")
        )

        btn_cal = QtWidgets.QPushButton("Cal")
        btn_cal.setToolTip("Calibration")
        btn_cal.clicked.connect(lambda: self.display_window("calibration"))

        btn_disp = QtWidgets.QPushButton("Display")
        btn_disp.setToolTip("Display & chart layout setup")
        btn_disp.clicked.connect(lambda: self.display_window("setup"))

        btn_files = QtWidgets.QPushButton("Files")
        btn_files.setToolTip("Save / Load Touchstone files")
        btn_files.clicked.connect(lambda: self.display_window("file"))

        self.tb_btn_conn = QtWidgets.QPushButton("○ Connect")
        self.tb_btn_conn.setToolTip("Connect / disconnect VNA")
        self.tb_btn_conn.clicked.connect(self._toggle_vna_connection)

        for w in (
            self.tb_btn_controls,
            self.tb_btn_data,
            sep1,
            self.tb_btn_range,
            self.tb_btn_sweep,
            self.tb_btn_stop,
            self.tb_progress,
            sep2,
            self.tb_band_combo,
            self.tb_btn_bands,
            self.tb_btn_markers,
        ):
            lay.addWidget(w)

        lay.addStretch(1)

        for w in (btn_cal, btn_disp, btn_files, self.tb_btn_conn):
            lay.addWidget(w)

        return bar

    def toggle_left_panel(self) -> None:
        show = not self.left_scroll.isVisible()
        self.left_scroll.setVisible(show)
        self.tb_btn_controls.setChecked(show)
        self.settings.setValue("ShowLeftPanel", show)

    def _sync_toolbar_bands(self) -> None:
        mgr = self.marker_bands
        self.tb_band_combo.blockSignals(True)
        self.tb_band_combo.clear()
        names = mgr.profile_names()
        if mgr.active_profile not in names:
            names.append(mgr.active_profile)
        self.tb_band_combo.addItems(names)
        idx = self.tb_band_combo.findText(mgr.active_profile)
        if idx >= 0:
            self.tb_band_combo.setCurrentIndex(idx)
        self.tb_band_combo.blockSignals(False)

    def _on_toolbar_band_changed(self, name: str) -> None:
        if name and name != self.marker_bands.active_profile:
            self.marker_bands.load_profile(name)

    def update_toolbar_range(self) -> None:
        start = self.sweep_control.get_start()
        stop = self.sweep_control.get_end()
        segs = max(1, self.sweep_control.get_segments())
        pts = int(getattr(self.vna, "datapoints", 101) or 101) * segs
        if start > 0 and stop > start:
            self.tb_btn_range.setText(
                f"{format_frequency_short(start)} – {format_frequency_short(stop)} · {pts} pts"
            )
        else:
            self.tb_btn_range.setText("Sweep range ...")

    def _on_vna_connection_changed(self, connected: bool) -> None:
        self.tb_btn_sweep.setEnabled(connected)
        if connected:
            name = getattr(self.vna, "name", "VNA")
            self.tb_btn_conn.setText(f"● {name}")
            self.tb_btn_conn.setStyleSheet(
                "QPushButton { color: #4ade80; font-weight: 600; padding: 3px 8px; }"
            )
        else:
            self.tb_btn_conn.setText("○ Connect")
            self.tb_btn_conn.setStyleSheet("")
        self.update_toolbar_range()

    def _toggle_vna_connection(self) -> None:
        if self.serial_control.is_vna_connected():
            self.serial_control.disconnect_device()
        else:
            self.serial_control.rescan_serial_port()
            self.serial_control.connect_device()

    # ------------------------------------------------------------------
    # Adaptive chart grid (1 -> full, 2 -> 1x2, 3 -> 2 top + 1 full bottom, 4 -> 2x2)
    # ------------------------------------------------------------------
    def set_chart_slot(self, x: int, y: int, chart: Chart | None) -> None:
        old = self.chart_slots.pop((x, y), None)
        if old is not None and old not in self.chart_slots.values():
            self.charts_layout.removeWidget(old)
            old.hide()
        if chart is not None:
            if chart in self.chart_slots.values():
                logger.debug("%s is already shown, duplicating.", chart.name)
                chart = self.copyChart(chart)
            self.chart_slots[(x, y)] = chart
        self.relayout_charts()

    def relayout_charts(self) -> None:
        while self.charts_layout.count():
            item = self.charts_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()

        for r in range(3):
            self.charts_layout.setRowStretch(r, 0)
        for c in range(6):
            self.charts_layout.setColumnStretch(c, 0)

        order = ((0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2))
        active = [self.chart_slots[k] for k in order if k in self.chart_slots]
        n = len(active)
        if n == 0:
            return

        if n == 1:
            self.charts_layout.addWidget(active[0], 0, 0, 2, 2)
            self.charts_layout.setRowStretch(0, 1)
            self.charts_layout.setRowStretch(1, 1)
            self.charts_layout.setColumnStretch(0, 1)
            self.charts_layout.setColumnStretch(1, 1)
        elif n == 2:
            self.charts_layout.addWidget(active[0], 0, 0, 2, 1)
            self.charts_layout.addWidget(active[1], 0, 1, 2, 1)
            self.charts_layout.setRowStretch(0, 1)
            self.charts_layout.setRowStretch(1, 1)
            self.charts_layout.setColumnStretch(0, 1)
            self.charts_layout.setColumnStretch(1, 1)
        elif n == 3:
            self.charts_layout.addWidget(active[0], 0, 0, 1, 1)
            self.charts_layout.addWidget(active[1], 0, 1, 1, 1)
            self.charts_layout.addWidget(active[2], 1, 0, 1, 2)
            self.charts_layout.setRowStretch(0, 1)
            self.charts_layout.setRowStretch(1, 1)
            self.charts_layout.setColumnStretch(0, 1)
            self.charts_layout.setColumnStretch(1, 1)
        elif n == 4:
            self.charts_layout.addWidget(active[0], 0, 0, 1, 1)
            self.charts_layout.addWidget(active[1], 0, 1, 1, 1)
            self.charts_layout.addWidget(active[2], 1, 0, 1, 1)
            self.charts_layout.addWidget(active[3], 1, 1, 1, 1)
            self.charts_layout.setRowStretch(0, 1)
            self.charts_layout.setRowStretch(1, 1)
            self.charts_layout.setColumnStretch(0, 1)
            self.charts_layout.setColumnStretch(1, 1)
        elif n == 5:
            self.charts_layout.addWidget(active[0], 0, 0, 1, 2)
            self.charts_layout.addWidget(active[1], 0, 2, 1, 2)
            self.charts_layout.addWidget(active[2], 0, 4, 1, 2)
            self.charts_layout.addWidget(active[3], 1, 0, 1, 3)
            self.charts_layout.addWidget(active[4], 1, 3, 1, 3)
            self.charts_layout.setRowStretch(0, 1)
            self.charts_layout.setRowStretch(1, 1)
            for col in range(6):
                self.charts_layout.setColumnStretch(col, 1)
        else:
            for idx, ch in enumerate(active[:6]):
                self.charts_layout.addWidget(ch, idx // 3, idx % 3, 1, 1)
            self.charts_layout.setRowStretch(0, 1)
            self.charts_layout.setRowStretch(1, 1)
            for col in range(3):
                self.charts_layout.setColumnStretch(col, 1)

        for ch in active:
            ch.show()

    def auto_connect(
        self,
    ):  # connect if there is exactly one detected serial device
        if self.serial_control.inp_port.count() == 1:
            self.serial_control.connect_device()

    def _sweep_control(self, start: bool = True) -> None:
        val = 0 if start else 100
        self.sweep_control.progress_bar.setValue(val)
        self.tb_progress.setValue(val)
        self.sweep_control.btn_start.setDisabled(start)
        self.tb_btn_sweep.setDisabled(start)
        self.sweep_control.btn_stop.setDisabled(not start)
        self.tb_btn_stop.setDisabled(not start)
        self.sweep_control.toggle_settings(start)

    def sweep_start(self):
        # Run the device data update
        if not self.vna.connected():
            return
        self._sweep_control(start=True)

        for m in self.markers:
            m.resetLabels()
        self.s11_min_rl_label.setText("")
        self.s11_min_swr_label.setText("")
        self.s21_min_gain_label.setText("")
        self.s21_max_gain_label.setText("")
        self.tdr_result_label.setText("")

        logger.debug("Starting worker thread")
        self.worker.start()
        # TODO: Rewrite to make worker a qrunnable with worker signals
        # https://www.pythonguis.com/tutorials/multithreading-pyqt6-applications-qthreadpool/
        # self.threadpool.start(self.worker)

    def saveData(self, data, data21, source=None):
        with self.dataLock:
            self.data.s11 = data
            self.data.s21 = data21
            if self.s21att > 0:
                self.data.s21 = corr_att_data(self.data.s21, self.s21att)
        if source is not None:
            self.sweepSource = source
        else:
            time = strftime("%Y-%m-%d %H:%M:%S", localtime())
            name = self.sweep.properties.name or "nanovna"
            self.sweepSource = f"{name}_{time}"

    def markerUpdated(self, marker: Marker):
        with self.dataLock:
            marker.findLocation(self.data.s11)
            marker.resetLabels()
            marker.updateLabels(self.data.s11, self.data.s21)
            for c in self.subscribing_charts:
                c.update()
        if not self.delta_marker_layout.isHidden() and self.markers:
            m1 = self.markers[0]
            m2 = None
            if self.marker_ref:
                if self.ref_data:
                    m2 = Marker("Reference")
                    m2.location = self.markers[0].location
                    m2.resetLabels()
                    m2.updateLabels(self.ref_data.s11, self.ref_data.s21)
                else:
                    logger.warning("No reference data for marker")

            elif len(self.markers) >= 2:
                m2 = self.markers[1]

            if m2 is None:
                logger.error("No data for delta, missing marker or reference")
            else:
                self.delta_marker.set_markers(m1, m2)
                self.delta_marker.resetLabels()
                with contextlib.suppress(IndexError):
                    self.delta_marker.updateLabels()

    def sync_marker_panel_visibility(self) -> None:
        if hasattr(self, "marker_scroll"):
            self.marker_scroll.setVisible(len(self.markers) > 0)
            self.marker_scroll.updateGeometry()
        if hasattr(self, "data_content"):
            self.data_content.updateGeometry()
            self.data_content.adjustSize()
        if hasattr(self, "data_scroll") and len(self.markers) == 0:
            self.data_scroll.verticalScrollBar().setValue(0)
        if hasattr(self, "tb_btn_markers"):
            n = len(self.markers)
            self.tb_btn_markers.setText(f"Markers ({n})...")
        for c in self.subscribing_charts:
            c.update()

    def _on_marker_bands_changed(self):
        for c in self.subscribing_charts:
            c.update()

    def dataUpdated(self):
        with self.dataLock:
            s11 = self.data.s11[:]
            s21 = self.data.s21[:]

        for m in self.markers:
            if m.freq > 0:
                m.findLocation(s11)
            m.resetLabels()
            m.updateLabels(s11, s21)

        for c in self.s11charts:
            c.setData(s11)

        for c in self.s21charts:
            c.setData(s21)

        for c in self.combinedCharts:
            c.setCombinedData(s11, s21)

        pct = int(self.worker.percentage)
        self.sweep_control.progress_bar.setValue(pct)
        self.tb_progress.setValue(pct)
        self.windows["tdr"].updateTDR()
        self.band_stats_widget.update_stats(s11)
        if self.windows["markers"].isVisible():
            self.windows["markers"]._refresh_readouts()

        if s11:
            min_vswr = min(s11, key=lambda data: data.vswr)
            self.s11_min_swr_label.setText(
                f"{format_vswr(min_vswr.vswr)} @"
                f" {format_frequency(min_vswr.freq)}"
            )
            self.s11_min_rl_label.setText(format_gain(min_vswr.gain))
        else:
            self.s11_min_swr_label.setText("")
            self.s11_min_rl_label.setText("")

        if s21:
            min_gain = min(s21, key=lambda data: data.gain)
            max_gain = max(s21, key=lambda data: data.gain)
            self.s21_min_gain_label.setText(
                f"{format_gain(min_gain.gain)}"
                f" @ {format_frequency(min_gain.freq)}"
            )
            self.s21_max_gain_label.setText(
                f"{format_gain(max_gain.gain)}"
                f" @ {format_frequency(max_gain.freq)}"
            )
        else:
            self.s21_min_gain_label.setText("")
            self.s21_max_gain_label.setText("")

        self.updateTitle()
        self.communicate.data_available.emit()

    def sweepFinished(self):
        self._sweep_control(start=False)

        for marker in self.markers:
            marker.frequencyInput.textEdited.emit(marker.frequencyInput.text())

    def setReference(self, s11=None, s21=None, source=None):
        if not s11:
            with self.dataLock:
                s11 = self.data.s11[:]
                s21 = self.data.s21[:]

        self.ref_data.s11 = s11
        for c in self.s11charts:
            c.setReference(s11)

        self.ref_data.s21 = s21
        for c in self.s21charts:
            c.setReference(s21)

        for c in self.combinedCharts:
            c.setCombinedReference(s11, s21)

        self.btnResetReference.setDisabled(False)

        self.referenceSource = source or self.sweepSource
        self.updateTitle()

    def updateTitle(self):
        insert = "("
        if self.sweepSource != "":
            insert += (
                f"Sweep: {self.sweepSource} @ {len(self.data.s11)} points"
                f"{', ' if self.referenceSource else ''}"
            )
        if self.referenceSource != "":
            insert += (
                f"Reference: {self.referenceSource} @"
                f" {len(self.ref_data.s11)} points"
            )
        insert += ")"
        title = f"{self.baseTitle} {insert or ''}"
        self.setWindowTitle(title)

    def resetReference(self):
        self.ref_data = Touchstone()
        self.referenceSource = ""
        self.updateTitle()
        for c in self.subscribing_charts:
            c.resetReference()
        self.btnResetReference.setDisabled(True)

    def sizeHint(self) -> QtCore.QSize:
        return QtCore.QSize(1240, 760)

    def display_window(self, name):
        self.windows[name].show()
        QtWidgets.QApplication.setActiveWindow(self.windows[name])

    def showError(self, text):
        QtWidgets.QMessageBox.warning(self, "Error", text)

    def showSweepError(self):
        self.showError(self.worker.error_message)
        with contextlib.suppress(IOError):
            self.vna.flushSerialBuffers()  # Remove any left-over data
            self.vna.reconnect()  # try reconnection
        self.sweepFinished()

    def popoutChart(self, chart: Chart):
        logger.debug("Requested popout for chart: %s", chart.name)
        new_chart = self.copyChart(chart)
        new_chart.isPopout = True
        new_chart.show()
        new_chart.setWindowTitle(new_chart.name)
        new_chart.setWindowIcon(get_window_icon())

    def copyChart(self, chart: Chart):
        new_chart = chart.copy()
        self.subscribing_charts.append(new_chart)
        if chart in self.s11charts:
            self.s11charts.append(new_chart)
        if chart in self.s21charts:
            self.s21charts.append(new_chart)
        if chart in self.combinedCharts:
            self.combinedCharts.append(new_chart)
        new_chart.popout_requested.connect(self.popoutChart)
        return new_chart

    def closeEvent(self, a0: QtGui.QCloseEvent) -> None:
        self.worker.quit()
        self.worker.wait(WORKING_KILL_TIME_MS)
        for marker in self.markers:
            marker.update_settings()
        self.settings.sync()
        self.bands.saveSettings()
        self.threadpool.waitForDone(2500)

        app_config = get_app_config()
        app_config.chart.marker_count = len(self.markers)
        app_config.gui.window_width = self.width()
        app_config.gui.window_height = self.height()
        app_config.gui.splitter_sizes = self.splitter.saveState()

        self.sweep_control.store_settings()

        self.settings.store_config()

        # Dosconnect connected devices and release serial port
        self.serial_control.disconnect_device()

        a0.accept()

    def changeFont(self, font: QtGui.QFont) -> None:
        qf_new = QtGui.QFontMetricsF(font)
        normal_font = QtGui.QFont(font)
        normal_font.setPointSize(8)
        qf_normal = QtGui.QFontMetricsF(normal_font)
        # Characters we would normally display
        standard_string = "0.123456789 0.123456789 MHz \N{OHM SIGN}"
        new_width = qf_new.horizontalAdvance(standard_string)
        old_width = qf_normal.horizontalAdvance(standard_string)
        self.scale_factor = new_width / old_width
        logger.debug(
            "New font width: %f, normal font: %f, factor: %f",
            new_width,
            old_width,
            self.scale_factor,
        )
        # TODO: Update all the fixed widths to account for the scaling
        for m in self.markers:
            m.get_data_layout().setFont(font)
            m.setScale(self.scale_factor)

    def update_sweep_title(self):
        for c in self.subscribing_charts:
            c.setSweepTitle(self.sweep.properties.name)
