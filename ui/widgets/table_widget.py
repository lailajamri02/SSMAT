"""
table_widget.py
===============
Reusable QTableWidget subclass used throughout SSMAT.
Features:
  - Alternating row colours (from stylesheet)
  - Read-only cells (data display only)
  - Convenience helpers: populate(), get_selected_row()
"""

from PyQt5.QtWidgets import QTableWidget, QTableWidgetItem, QAbstractItemView
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor


class SSMATTable(QTableWidget):
    """
    A pre-configured, read-only table widget for displaying records.

    Usage:
        tbl = SSMATTable(columns=["Name", "Role", "Email"])
        tbl.populate(rows)   # rows: list of dicts or list of lists
    """

    def __init__(self, columns: list[str], parent=None):
        super().__init__(parent)
        self._columns = columns

        self.setColumnCount(len(columns))
        self.setHorizontalHeaderLabels(columns)
        self.setAlternatingRowColors(True)
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setShowGrid(True)
        self.verticalHeader().setDefaultSectionSize(28)
        self.verticalHeader().hide()
        self.horizontalHeader().setStretchLastSection(True)
        self.setSortingEnabled(True)

    def populate(self, rows: list):
        """
        Populate the table from a list of dicts or list of lists.
        Expects rows to align with self._columns if dicts are used
        (key = column header, case-insensitive).

        For dicts the column header string is used as the key directly.
        Pass a 'keys' list to override which dict keys map to which column.
        """
        self.setSortingEnabled(False)
        self.setRowCount(0)

        for row_data in rows:
            row_idx = self.rowCount()
            self.insertRow(row_idx)

            if isinstance(row_data, dict):
                values = [
                    str(row_data.get(col, row_data.get(col.lower(), "")))
                    for col in self._columns
                ]
            else:
                values = [str(v) for v in row_data]

            for col_idx, val in enumerate(values):
                item = QTableWidgetItem(val)
                item.setTextAlignment(Qt.AlignVCenter | Qt.AlignLeft)
                self.setItem(row_idx, col_idx, item)

        self.setSortingEnabled(True)

    def populate_keyed(self, rows: list[dict], keys: list[str]):
        """
        Populate using explicit key list instead of column headers.
        Useful when column display names differ from dict keys.

        keys must be the same length as self._columns.
        """
        self.setSortingEnabled(False)
        self.setRowCount(0)

        for row_data in rows:
            row_idx = self.rowCount()
            self.insertRow(row_idx)
            for col_idx, key in enumerate(keys):
                val = str(row_data.get(key, ""))
                item = QTableWidgetItem(val)
                item.setTextAlignment(Qt.AlignVCenter | Qt.AlignLeft)
                # Store the full row dict as user data on the first column
                if col_idx == 0:
                    item.setData(Qt.UserRole, row_data)
                self.setItem(row_idx, col_idx, item)

        self.setSortingEnabled(True)

    def get_selected_row_data(self) -> dict | None:
        """
        Return the dict stored in UserRole on the first cell of the
        selected row (set by populate_keyed), or None if nothing selected.
        """
        selected = self.selectedItems()
        if not selected:
            return None
        first_item = self.item(self.currentRow(), 0)
        if first_item:
            return first_item.data(Qt.UserRole)
        return None

    def store_row_data(self, row_idx: int, data: dict):
        """Store a dict as UserRole on the first cell of the given row."""
        item = self.item(row_idx, 0)
        if item:
            item.setData(Qt.UserRole, data)
