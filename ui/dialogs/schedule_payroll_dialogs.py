"""
schedule_dialog.py / payroll_dialog.py
======================================
Two dialog classes in one file for brevity:
  - ScheduleDialog: create/edit a shift schedule entry.
  - PayrollDialog:  create/edit a payroll record.
Both are Manager-only.
"""

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel,
    QLineEdit, QComboBox, QDoubleSpinBox, QPushButton, QFrame,
    QDateEdit, QTimeEdit, QTextEdit, QMessageBox
)
from PyQt5.QtCore import Qt, QDate, QTime

from core import database as db
from core import auth
from ui.styles import BLUE_DARK, WHITE, DANGER


# ── Schedule Dialog ────────────────────────────────────────────────────────

class ScheduleDialog(QDialog):
    """Create or edit a single shift schedule record."""

    def __init__(self, parent=None, record: dict | None = None):
        super().__init__(parent)
        self._record = record
        self._is_edit = record is not None
        self.setWindowTitle("Edit Schedule" if self._is_edit else "New Schedule")
        self.setFixedSize(440, 440)
        self._build_ui()
        if self._is_edit:
            self._prefill()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setSpacing(0)
        root.setContentsMargins(0, 0, 0, 0)

        hdr = QFrame()
        hdr.setFixedHeight(50)
        hdr.setStyleSheet(f"background: {BLUE_DARK};")
        hdr_l = QHBoxLayout(hdr)
        lbl = QLabel("Edit Shift" if self._is_edit else "New Shift Schedule")
        lbl.setStyleSheet(f"color: {WHITE}; font-size: 14px; font-weight: bold;")
        hdr_l.addWidget(lbl)
        root.addWidget(hdr)

        body = QFrame()
        body.setStyleSheet("background: #f4f8fd;")
        bl = QVBoxLayout(body)
        bl.setContentsMargins(30, 20, 30, 16)
        bl.setSpacing(12)

        form = QFormLayout()
        form.setSpacing(10)
        form.setLabelAlignment(Qt.AlignRight)

        # Staff selector
        self.staff_combo = QComboBox()
        self.staff_combo.setMinimumHeight(32)
        self._users = [u for u in db.get_all_users() if u["is_active"]]
        for u in self._users:
            self.staff_combo.addItem(u["full_name"], u["id"])

        # Date
        self.date_edit = QDateEdit(QDate.currentDate())
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat("yyyy-MM-dd")
        self.date_edit.setMinimumHeight(32)

        # Times
        self.start_edit = QTimeEdit(QTime(9, 0))
        self.start_edit.setDisplayFormat("HH:mm")
        self.start_edit.setMinimumHeight(32)

        self.end_edit = QTimeEdit(QTime(17, 0))
        self.end_edit.setDisplayFormat("HH:mm")
        self.end_edit.setMinimumHeight(32)

        # Notes
        self.notes_edit = QTextEdit()
        self.notes_edit.setPlaceholderText("Optional shift notes…")
        self.notes_edit.setFixedHeight(70)

        form.addRow("Staff Member *", self.staff_combo)
        form.addRow("Date *",         self.date_edit)
        form.addRow("Shift Start *",  self.start_edit)
        form.addRow("Shift End *",    self.end_edit)
        form.addRow("Notes",          self.notes_edit)

        bl.addLayout(form)

        self.error_label = QLabel("")
        self.error_label.setStyleSheet(f"color: {DANGER}; font-weight: bold;")
        bl.addWidget(self.error_label)
        bl.addStretch()

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn_cancel = QPushButton("Cancel")
        btn_cancel.setObjectName("btn_secondary")
        btn_cancel.clicked.connect(self.reject)
        btn_save = QPushButton("Save")
        btn_save.clicked.connect(self._on_save)
        btn_row.addWidget(btn_cancel)
        btn_row.addWidget(btn_save)
        bl.addLayout(btn_row)

        root.addWidget(body)

    def _prefill(self):
        r = self._record
        for i, u in enumerate(self._users):
            if u["id"] == r["user_id"]:
                self.staff_combo.setCurrentIndex(i)
                break
        self.date_edit.setDate(QDate.fromString(r["date"], "yyyy-MM-dd"))
        self.start_edit.setTime(QTime.fromString(r["shift_start"], "HH:mm"))
        self.end_edit.setTime(QTime.fromString(r["shift_end"], "HH:mm"))
        self.notes_edit.setPlainText(r.get("notes", ""))

    def _on_save(self):
        self.error_label.setText("")

        user_id = self.staff_combo.currentData()
        date    = self.date_edit.date().toString("yyyy-MM-dd")
        start   = self.start_edit.time().toString("HH:mm")
        end     = self.end_edit.time().toString("HH:mm")
        notes   = self.notes_edit.toPlainText().strip()

        if not user_id:
            self.error_label.setText("Please select a staff member.")
            return

        if self.end_edit.time() <= self.start_edit.time():
            self.error_label.setText("Shift end must be after shift start.")
            return

        try:
            sid = self._record["id"] if self._is_edit else None
            db.upsert_schedule(
                sid, user_id, date, start, end, notes,
                auth.current_user["id"]
            )
            action = "Updated" if self._is_edit else "Created"
            db.add_log(
                "SCHEDULE_EDIT",
                f"{action} schedule for user_id={user_id} on {date}",
                user_id=auth.current_user["id"]
            )
            self.accept()
        except Exception as exc:
            self.error_label.setText(f"Save failed: {exc}")


# ── Payroll Dialog ─────────────────────────────────────────────────────────

class PayrollDialog(QDialog):
    """Create or edit a payroll record."""

    def __init__(self, parent=None, record: dict | None = None):
        super().__init__(parent)
        self._record = record
        self._is_edit = record is not None
        self.setWindowTitle("Edit Payroll" if self._is_edit else "New Payroll Record")
        self.setFixedSize(440, 500)
        self._build_ui()
        if self._is_edit:
            self._prefill()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setSpacing(0)
        root.setContentsMargins(0, 0, 0, 0)

        hdr = QFrame()
        hdr.setFixedHeight(50)
        hdr.setStyleSheet(f"background: {BLUE_DARK};")
        hdr_l = QHBoxLayout(hdr)
        lbl = QLabel("Edit Payroll" if self._is_edit else "New Payroll Record")
        lbl.setStyleSheet(f"color: {WHITE}; font-size: 14px; font-weight: bold;")
        hdr_l.addWidget(lbl)
        root.addWidget(hdr)

        body = QFrame()
        body.setStyleSheet("background: #f4f8fd;")
        bl = QVBoxLayout(body)
        bl.setContentsMargins(30, 20, 30, 16)
        bl.setSpacing(12)

        form = QFormLayout()
        form.setSpacing(10)
        form.setLabelAlignment(Qt.AlignRight)

        # Staff selector
        self.staff_combo = QComboBox()
        self.staff_combo.setMinimumHeight(32)
        self._users = [u for u in db.get_all_users() if u["is_active"]]
        for u in self._users:
            self.staff_combo.addItem(u["full_name"], u["id"])

        # Period (YYYY-MM)
        self.period_edit = QLineEdit()
        self.period_edit.setPlaceholderText("YYYY-MM  e.g. 2024-06")
        self.period_edit.setMinimumHeight(32)

        def spin(max_val=999999) -> QDoubleSpinBox:
            s = QDoubleSpinBox()
            s.setRange(0, max_val)
            s.setDecimals(2)
            s.setPrefix("RM ")
            s.setMinimumHeight(32)
            return s

        self.salary_spin      = spin()
        self.allowances_spin  = spin()
        self.deductions_spin  = spin()
        self.notes_edit       = QTextEdit()
        self.notes_edit.setPlaceholderText("Optional notes…")
        self.notes_edit.setFixedHeight(60)

        form.addRow("Staff Member *", self.staff_combo)
        form.addRow("Period *",       self.period_edit)
        form.addRow("Basic Salary *", self.salary_spin)
        form.addRow("Allowances",     self.allowances_spin)
        form.addRow("Deductions",     self.deductions_spin)
        form.addRow("Notes",          self.notes_edit)

        bl.addLayout(form)

        self.error_label = QLabel("")
        self.error_label.setStyleSheet(f"color: {DANGER}; font-weight: bold;")
        bl.addWidget(self.error_label)
        bl.addStretch()

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn_cancel = QPushButton("Cancel")
        btn_cancel.setObjectName("btn_secondary")
        btn_cancel.clicked.connect(self.reject)
        btn_save = QPushButton("Save")
        btn_save.clicked.connect(self._on_save)
        btn_row.addWidget(btn_cancel)
        btn_row.addWidget(btn_save)
        bl.addLayout(btn_row)

        root.addWidget(body)

    def _prefill(self):
        r = self._record
        for i, u in enumerate(self._users):
            if u["id"] == r["user_id"]:
                self.staff_combo.setCurrentIndex(i)
                break
        self.period_edit.setText(r.get("period", ""))
        self.salary_spin.setValue(float(r.get("salary", 0)))
        self.allowances_spin.setValue(float(r.get("allowances", 0)))
        self.deductions_spin.setValue(float(r.get("deductions", 0)))
        self.notes_edit.setPlainText(r.get("notes", ""))

    def _on_save(self):
        self.error_label.setText("")

        import re
        user_id    = self.staff_combo.currentData()
        period     = self.period_edit.text().strip()
        salary     = self.salary_spin.value()
        allowances = self.allowances_spin.value()
        deductions = self.deductions_spin.value()
        notes      = self.notes_edit.toPlainText().strip()

        if not user_id:
            self.error_label.setText("Please select a staff member.")
            return

        if not re.match(r'^\d{4}-\d{2}$', period):
            self.error_label.setText("Period must be in YYYY-MM format (e.g. 2024-06).")
            return

        try:
            pid = self._record["id"] if self._is_edit else None
            db.upsert_payroll(
                pid, user_id, period, salary, allowances, deductions,
                notes, auth.current_user["id"]
            )
            action = "Updated" if self._is_edit else "Created"
            db.add_log(
                "PAYROLL_EDIT",
                f"{action} payroll for user_id={user_id} period={period}",
                user_id=auth.current_user["id"]
            )
            self.accept()
        except Exception as exc:
            self.error_label.setText(f"Save failed: {exc}")
