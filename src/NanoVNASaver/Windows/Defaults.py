#  NanoVNASaver
#
#  A python program to view and export Touchstone data from a NanoVNA
#  Copyright (C) 2019, 2020 Rune B. Broberg
#  Copyright (C) 2020ff NanoVNA-Saver Authors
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

from PySide6 import QtCore, QtWidgets

logger = logging.getLogger(__name__)


class _AutoSizeOnFirstShow(QtCore.QObject):
    """Sizes a make_scrollable window to fit its content cleanly on first show."""

    def __init__(
        self,
        window: QtWidgets.QWidget,
        content: QtWidgets.QWidget,
    ) -> None:
        super().__init__(window)
        self._window = window
        self._content = content
        self._sized = False

    def eventFilter(self, obj: QtCore.QObject, event: QtCore.QEvent) -> bool:
        if (
            not self._sized
            and obj is self._window
            and event.type() == QtCore.QEvent.Type.Show
        ):
            self._sized = True
            if self._content.layout() is not None:
                self._content.layout().activate()
            hint = self._content.sizeHint()
            pad_w, pad_h = 36, 36
            target_w = max(360, hint.width() + pad_w)
            target_h = max(240, hint.height() + pad_h)
            screen = (
                self._window.screen()
                or QtWidgets.QApplication.primaryScreen()
            )
            if screen is not None:
                avail = screen.availableGeometry()
                target_w = min(target_w, int(avail.width() * 0.88))
                target_h = min(target_h, int(avail.height() * 0.85))
            self._window.resize(target_w, target_h)
        return False


def make_scrollable(
    window: QtWidgets.QWidget, layout: QtWidgets.QLayout
) -> None:
    area = QtWidgets.QScrollArea()
    area.setWidgetResizable(True)
    area.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
    outer = QtWidgets.QVBoxLayout()
    outer.setContentsMargins(6, 6, 6, 6)
    outer.addWidget(area)
    widget = QtWidgets.QWidget()
    widget.setLayout(layout)
    area.setWidget(widget)
    window.setLayout(outer)
    sizer = _AutoSizeOnFirstShow(window, widget)
    window.installEventFilter(sizer)
    window._auto_sizer = sizer  # keep reference alive
