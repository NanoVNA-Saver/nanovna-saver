#  NanoVNASaver
#
#  Reusable Domain -> Region -> Multi-Select RF Catalog UI components
#  shared by MarkerBandsWindow and StandaloneMarkersWindow.
#  SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

from dataclasses import dataclass
from functools import partial

from PySide6 import QtCore, QtGui, QtWidgets
from PySide6.QtCore import Qt, Signal

from ..Marker.Catalog import (
    DOMAINS,
    REGIONS,
    catalog_sets,
    get_rf_set,
)


@dataclass(frozen=True)
class CustomCatalogEntry:
    id: str  # e.g. "custom:<name>"
    name: str
    subtitle: str
    color: str
    count: int


class RFCatalogController(QtCore.QObject):
    """Builds the shared top filter bar, active chips bar, and left set list."""

    setToggled = Signal(str, bool)  # noqa: N815
    regionChanged = Signal(str)  # noqa: N815
    clearAllRequested = Signal()  # noqa: N815
    saveCustomRequested = Signal()  # noqa: N815
    deleteCustomRequested = Signal(str)  # noqa: N815

    def __init__(
        self,
        unit_suffix: str = "ch",
        region: str = "EU",
        parent: QtCore.QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._unit_suffix = unit_suffix
        self._region = region if region in {"EU", "US", "ALL"} else "EU"
        self._domain = "fpv"
        self._checked_ids: set[str] = set()
        self._custom_entries: list[CustomCatalogEntry] = []
        self._domain_buttons: dict[str, QtWidgets.QPushButton] = {}
        self._syncing = False

        # ---- Top filter bar widget (Domains + Region + Search + Active chips) ----
        self.top_widget = QtWidgets.QWidget()
        top_v = QtWidgets.QVBoxLayout(self.top_widget)
        top_v.setContentsMargins(0, 0, 0, 0)
        top_v.setSpacing(6)

        row1 = QtWidgets.QHBoxLayout()
        row1.setSpacing(6)

        dom_wrap = QtWidgets.QHBoxLayout()
        dom_wrap.setSpacing(4)
        for dom in DOMAINS:
            btn = QtWidgets.QPushButton(dom.label)
            btn.setCheckable(True)
            btn.setFixedHeight(26)
            btn.clicked.connect(partial(self._select_domain, dom.id))
            self._domain_buttons[dom.id] = btn
            dom_wrap.addWidget(btn)
        row1.addLayout(dom_wrap)
        row1.addStretch(1)

        self._region_combo = QtWidgets.QComboBox()
        self._region_combo.setFixedHeight(26)
        for code, label in REGIONS:
            self._region_combo.addItem(label, code)
        self._set_region_combo(self._region)
        self._region_combo.currentIndexChanged.connect(self._on_region_combo)
        row1.addWidget(QtWidgets.QLabel("Region:"))
        row1.addWidget(self._region_combo)

        self._search_edit = QtWidgets.QLineEdit()
        self._search_edit.setFixedHeight(26)
        self._search_edit.setMinimumWidth(160)
        self._search_edit.setMaximumWidth(220)
        self._search_edit.setPlaceholderText("Search (O4, 446, LoRa, 2m)...")
        self._search_edit.setClearButtonEnabled(True)
        self._search_edit.textChanged.connect(self._rebuild_list)
        row1.addWidget(self._search_edit)
        top_v.addLayout(row1)

        # Active chips row
        chips_row = QtWidgets.QHBoxLayout()
        chips_row.setSpacing(6)
        lbl_act = QtWidgets.QLabel("<b>Active:</b>")
        chips_row.addWidget(lbl_act)

        self._chips_host = QtWidgets.QWidget()
        self._chips_layout = QtWidgets.QHBoxLayout(self._chips_host)
        self._chips_layout.setContentsMargins(0, 0, 0, 0)
        self._chips_layout.setSpacing(5)

        chips_scroll = QtWidgets.QScrollArea()
        chips_scroll.setWidgetResizable(True)
        chips_scroll.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        chips_scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        chips_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )
        chips_scroll.setFixedHeight(30)
        chips_scroll.setWidget(self._chips_host)
        chips_row.addWidget(chips_scroll, 1)
        top_v.addLayout(chips_row)

        # ---- Left pane widget (Available sets in selected domain) ----
        self.left_box = QtWidgets.QGroupBox("Available sets")
        left_v = QtWidgets.QVBoxLayout(self.left_box)
        left_v.setContentsMargins(8, 8, 8, 8)
        left_v.setSpacing(6)

        hdr = QtWidgets.QHBoxLayout()
        self._list_heading = QtWidgets.QLabel()
        self._list_count = QtWidgets.QLabel()
        self._list_count.setStyleSheet("opacity: 0.7;")
        hdr.addWidget(self._list_heading, 1)
        hdr.addWidget(self._list_count)
        left_v.addLayout(hdr)

        self._set_list = QtWidgets.QListWidget()
        self._set_list.setMinimumWidth(280)
        self._set_list.itemChanged.connect(self._on_item_changed)
        self._set_list.currentRowChanged.connect(self._update_custom_buttons)
        left_v.addWidget(self._set_list, 1)

        btn_row = QtWidgets.QHBoxLayout()
        btn_row.setSpacing(6)
        btn_clear = QtWidgets.QPushButton("Clear all")
        btn_clear.clicked.connect(self.clearAllRequested.emit)
        btn_save = QtWidgets.QPushButton("+ Save as Custom...")
        btn_save.clicked.connect(self.saveCustomRequested.emit)
        self._btn_del_custom = QtWidgets.QPushButton("Delete")
        self._btn_del_custom.setVisible(False)
        self._btn_del_custom.clicked.connect(self._on_delete_custom)
        btn_row.addWidget(btn_clear)
        btn_row.addWidget(btn_save, 1)
        btn_row.addWidget(self._btn_del_custom)
        left_v.addLayout(btn_row)

        self._refresh_all()

    # ------------------------------------------------------------------
    # Public state sync
    # ------------------------------------------------------------------
    @property
    def region(self) -> str:
        return self._region

    def set_state(
        self,
        checked_ids: set[str],
        custom_entries: list[CustomCatalogEntry],
        region: str | None = None,
        select_domain: str | None = None,
    ) -> None:
        self._checked_ids = set(checked_ids)
        self._custom_entries = list(custom_entries)
        if region is not None and region in {"EU", "US", "ALL"}:
            self._region = region
            self._set_region_combo(region)
        if select_domain is not None and select_domain in self._domain_buttons:
            self._domain = select_domain
        self._refresh_all()

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------
    def _set_region_combo(self, code: str) -> None:
        self._region_combo.blockSignals(True)
        for i in range(self._region_combo.count()):
            if self._region_combo.itemData(i) == code:
                self._region_combo.setCurrentIndex(i)
                break
        self._region_combo.blockSignals(False)

    def _on_region_combo(self, idx: int) -> None:
        code = str(self._region_combo.itemData(idx) or "EU")
        if code != self._region:
            self._region = code
            self._rebuild_list()
            self.regionChanged.emit(code)

    def _select_domain(self, domain_id: str) -> None:
        self._domain = domain_id
        if self._search_edit.text():
            self._search_edit.blockSignals(True)
            self._search_edit.clear()
            self._search_edit.blockSignals(False)
        self._refresh_all()

    def _refresh_all(self) -> None:
        self._refresh_domain_buttons()
        self._refresh_chips()
        self._rebuild_list()

    def _refresh_domain_buttons(self) -> None:
        searching = bool(self._search_edit.text().strip())
        for dom in DOMAINS:
            btn = self._domain_buttons[dom.id]
            if dom.id == "custom":
                cnt = sum(
                    1 for e in self._custom_entries if e.id in self._checked_ids
                )
            else:
                cnt = sum(
                    1
                    for sid in self._checked_ids
                    if (s := get_rf_set(sid)) is not None and s.domain == dom.id
                )
            btn.setText(f"{dom.label} ({cnt})" if cnt > 0 else dom.label)
            btn.setChecked(dom.id == self._domain and not searching)

    def _refresh_chips(self) -> None:
        while self._chips_layout.count():
            item = self._chips_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()

        custom_map = {e.id: e for e in self._custom_entries}
        ordered_chips: list[tuple[str, str, str]] = []
        for sid in self._checked_ids:
            rf = get_rf_set(sid)
            if rf is not None:
                ordered_chips.append((sid, rf.name, rf.color))
            elif sid in custom_map:
                ce = custom_map[sid]
                ordered_chips.append((sid, ce.name, ce.color))

        if not ordered_chips:
            lbl = QtWidgets.QLabel("None (Off)")
            lbl.setStyleSheet("opacity: 0.65; font-style: italic;")
            self._chips_layout.addWidget(lbl)
        else:
            for sid, name, color in sorted(
                ordered_chips, key=lambda t: t[1].lower()
            ):
                chip = QtWidgets.QPushButton(f"● {name}  ×")
                chip.setFixedHeight(22)
                chip.setToolTip(f"Click to remove {name}")
                chip.setStyleSheet(
                    f"QPushButton {{ border: 1px solid {color}; border-radius: 10px; "
                    f"padding: 1px 8px; font-size: 11px; }}"
                )
                chip.clicked.connect(partial(self._emit_toggle, sid, False))
                self._chips_layout.addWidget(chip)
        self._chips_layout.addStretch(1)

    def _emit_toggle(self, set_id: str, checked: bool) -> None:
        self.setToggled.emit(set_id, checked)

    def _make_swatch_icon(self, color: str) -> QtGui.QIcon:
        pix = QtGui.QPixmap(10, 10)
        pix.fill(QtGui.QColor(color))
        return QtGui.QIcon(pix)

    def _rebuild_list(self) -> None:
        query = self._search_edit.text().strip()
        self._refresh_domain_buttons()

        self._syncing = True
        self._set_list.blockSignals(True)
        self._set_list.clear()

        entries: list[tuple[str, str, str, str, int]] = []
        if query:
            for rf in catalog_sets(
                domain=None, region=self._region, query=query
            ):
                entries.append(
                    (
                        rf.id,
                        rf.name,
                        rf.range_label(),
                        rf.color,
                        len(rf.channels),
                    )
                )
            q_lo = query.lower()
            for ce in self._custom_entries:
                if q_lo in ce.name.lower() or q_lo in ce.subtitle.lower():
                    entries.append(
                        (ce.id, ce.name, ce.subtitle, ce.color, ce.count)
                    )
            self._list_heading.setText("<b>Search results (all domains)</b>")
        elif self._domain == "custom":
            for ce in self._custom_entries:
                entries.append(
                    (ce.id, ce.name, ce.subtitle, ce.color, ce.count)
                )
            self._list_heading.setText("<b>Custom saved sets</b>")
        else:
            dom_label = next(
                (d.label for d in DOMAINS if d.id == self._domain), self._domain
            )
            for rf in catalog_sets(domain=self._domain, region=self._region):
                entries.append(
                    (
                        rf.id,
                        rf.name,
                        rf.range_label(),
                        rf.color,
                        len(rf.channels),
                    )
                )
            self._list_heading.setText(
                f"<b>{dom_label}</b> — check one or more"
            )

        self._list_count.setText(f"{len(entries)} available")

        for sid, name, sub, color, count in entries:
            sub_part = f"  ({sub})" if sub else ""
            text = f"{name}{sub_part}  [{count} {self._unit_suffix}]"
            item = QtWidgets.QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, sid)
            item.setIcon(self._make_swatch_icon(color))
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(
                Qt.CheckState.Checked
                if sid in self._checked_ids
                else Qt.CheckState.Unchecked
            )
            self._set_list.addItem(item)

        self._set_list.blockSignals(False)
        self._syncing = False
        self._update_custom_buttons()

    def _on_item_changed(self, item: QtWidgets.QListWidgetItem) -> None:
        if self._syncing:
            return
        sid = str(item.data(Qt.ItemDataRole.UserRole) or "")
        if not sid:
            return
        checked = item.checkState() == Qt.CheckState.Checked
        self.setToggled.emit(sid, checked)

    def _update_custom_buttons(self) -> None:
        is_custom_tab = (
            self._domain == "custom" and not self._search_edit.text().strip()
        )
        cur = self._set_list.currentItem()
        sid = str(cur.data(Qt.ItemDataRole.UserRole) or "") if cur else ""
        self._btn_del_custom.setVisible(is_custom_tab)
        self._btn_del_custom.setEnabled(sid.startswith("custom:"))

    def _on_delete_custom(self) -> None:
        cur = self._set_list.currentItem()
        if cur is None:
            return
        sid = str(cur.data(Qt.ItemDataRole.UserRole) or "")
        if sid.startswith("custom:"):
            self.deleteCustomRequested.emit(sid.removeprefix("custom:"))
