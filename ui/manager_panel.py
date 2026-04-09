"""
manager_panel.py
================
The Manager dashboard — a QWidget with tabs for:
  1. User Management
  2. Schedule Management
  3. Payroll Management
  4. Audit Logs

All tabs are Manager-only.  The parent MainWindow embeds this widget
when the logged-in user has the Manager role.
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QLabel,
    QPushButton, QFrame, QMessageBox, QLineEdit, QSplitter,
    QHeaderView
)
from PyQt5.QtCore import Qt, pyqtSignal

from core import database as db
from core import auth
from core.exporter import export_logs, export_schedules, export_payroll
from ui.widgets.table_widget import SSMATTable
from ui.dialogs.user_dialog import UserDialog
from ui.dialogs.schedule_payroll_dialogs import ScheduleDialog, PayrollDialog
from ui.styles import BLUE_DARK, WHITE, BLUE_PALE


class ManagerPanel(QWidget):
    """Full manager dashboard widget."""

    # Emitted when the panel wants to trigger a logout (shouldn't happen
    # from here, but provided for extensibility)
    logout_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()
        self.refresh_all()

    # ── Build UI ───────────────────────────────────────────────────────

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_users_tab(),    "👤  Users")
        self.tabs.addTab(self._build_schedules_tab(),"📅  Schedules")
        self.tabs.addTab(self._build_payroll_tab(),  "💰  Payroll")
        self.tabs.addTab(self._build_logs_tab(),     "🔍  Audit Logs")

        root.addWidget(self.tabs)

    # ── ── Users tab ───────────────────────────────────────────────────

    def _build_users_tab(self) -> QWidget:
        tab = QWidget()
        lay = QVBoxLayout(tab)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(8)

        # Toolbar
        toolbar = QHBoxLayout()
        lbl = QLabel("Staff Accounts")
        lbl.setObjectName("section_label")
        toolbar.addWidget(lbl)
        toolbar.addStretch()

        self.user_search = QLineEdit()
        self.user_search.setPlaceholderText("🔎  Search by name or username…")
        self.user_search.setFixedWidth(240)
        self.user_search.textChanged.connect(self._filter_users)
        toolbar.addWidget(self.user_search)

        btn_new = QPushButton("＋  New User")
        btn_new.clicked.connect(self._on_new_user)
        toolbar.addWidget(btn_new)

        lay.addLayout(toolbar)

        # Table
        self.user_table = SSMATTable([
            "Full Name", "Username", "Role", "Email",
            "Department", "Status", "Last Login"
        ])
        self.user_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeToContents
        )
        self.user_table.doubleClicked.connect(self._on_edit_user)
        lay.addWidget(self.user_table)

        # Action buttons
        act_row = QHBoxLayout()
        act_row.addStretch()

        btn_edit = QPushButton("✏️  Edit")
        btn_edit.clicked.connect(self._on_edit_user)
        btn_del = QPushButton("🗑  Delete")
        btn_del.setObjectName("btn_danger")
        btn_del.clicked.connect(self._on_delete_user)

        act_row.addWidget(btn_edit)
        act_row.addWidget(btn_del)
        lay.addLayout(act_row)

        return tab

    # ── ── Schedules tab ───────────────────────────────────────────────

    def _build_schedules_tab(self) -> QWidget:
        tab = QWidget()
        lay = QVBoxLayout(tab)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(8)

        toolbar = QHBoxLayout()
        lbl = QLabel("Shift Schedules")
        lbl.setObjectName("section_label")
        toolbar.addWidget(lbl)
        toolbar.addStretch()

        btn_export = QPushButton("📤  Export CSV")
        btn_export.setObjectName("btn_secondary")
        btn_export.clicked.connect(self._export_schedules)
        toolbar.addWidget(btn_export)

        btn_new = QPushButton("＋  New Shift")
        btn_new.clicked.connect(self._on_new_schedule)
        toolbar.addWidget(btn_new)

        lay.addLayout(toolbar)

        self.sched_table = SSMATTable([
            "Staff Member", "Date", "Start", "End", "Notes", "Updated"
        ])
        self.sched_table.doubleClicked.connect(self._on_edit_schedule)
        lay.addWidget(self.sched_table)

        act_row = QHBoxLayout()
        act_row.addStretch()

        btn_edit = QPushButton("✏️  Edit")
        btn_edit.clicked.connect(self._on_edit_schedule)
        btn_del = QPushButton("🗑  Delete")
        btn_del.setObjectName("btn_danger")
        btn_del.clicked.connect(self._on_delete_schedule)

        act_row.addWidget(btn_edit)
        act_row.addWidget(btn_del)
        lay.addLayout(act_row)

        return tab

    # ── ── Payroll tab ─────────────────────────────────────────────────

    def _build_payroll_tab(self) -> QWidget:
        tab = QWidget()
        lay = QVBoxLayout(tab)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(8)

        toolbar = QHBoxLayout()
        lbl = QLabel("Payroll Records")
        lbl.setObjectName("section_label")
        toolbar.addWidget(lbl)
        toolbar.addStretch()

        btn_export = QPushButton("📤  Export CSV")
        btn_export.setObjectName("btn_secondary")
        btn_export.clicked.connect(self._export_payroll)
        toolbar.addWidget(btn_export)

        btn_new = QPushButton("＋  New Record")
        btn_new.clicked.connect(self._on_new_payroll)
        toolbar.addWidget(btn_new)

        lay.addLayout(toolbar)

        self.pay_table = SSMATTable([
            "Staff Member", "Period", "Salary (RM)", "Allowances (RM)",
            "Deductions (RM)", "Net Pay (RM)", "Notes"
        ])
        self.pay_table.doubleClicked.connect(self._on_edit_payroll)
        lay.addWidget(self.pay_table)

        act_row = QHBoxLayout()
        act_row.addStretch()

        btn_edit = QPushButton("✏️  Edit")
        btn_edit.clicked.connect(self._on_edit_payroll)
        btn_del = QPushButton("🗑  Delete")
        btn_del.setObjectName("btn_danger")
        btn_del.clicked.connect(self._on_delete_payroll)

        act_row.addWidget(btn_edit)
        act_row.addWidget(btn_del)
        lay.addLayout(act_row)

        return tab

    # ── ── Logs tab ────────────────────────────────────────────────────

    def _build_logs_tab(self) -> QWidget:
        tab = QWidget()
        lay = QVBoxLayout(tab)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(8)

        toolbar = QHBoxLayout()
        lbl = QLabel("Audit Log (last 500 events)")
        lbl.setObjectName("section_label")
        toolbar.addWidget(lbl)
        toolbar.addStretch()

        btn_refresh = QPushButton("🔄  Refresh")
        btn_refresh.setObjectName("btn_secondary")
        btn_refresh.clicked.connect(self._load_logs)
        toolbar.addWidget(btn_refresh)

        btn_export = QPushButton("📤  Export CSV")
        btn_export.clicked.connect(self._export_logs)
        toolbar.addWidget(btn_export)

        lay.addLayout(toolbar)

        self.log_table = SSMATTable([
            "Timestamp (UTC)", "Event", "Username", "Details"
        ])
        self.log_table.horizontalHeader().setSectionResizeMode(
            3, QHeaderView.Stretch
        )
        lay.addWidget(self.log_table)

        return tab

    # ── Data loading ───────────────────────────────────────────────────

    def refresh_all(self):
        self._load_users()
        self._load_schedules()
        self._load_payroll()
        self._load_logs()

    def _load_users(self):
        self._all_users = db.get_all_users()
        self._render_users(self._all_users)

    def _render_users(self, users: list):
        self.user_table.populate_keyed(users, [
            "full_name", "username", "role_name", "email",
            "department", "is_active", "last_login_at"
        ])
        # Replace 1/0 with readable text
        for row in range(self.user_table.rowCount()):
            status_item = self.user_table.item(row, 5)
            if status_item:
                status_item.setText(
                    "Active" if status_item.text() == "1" else "Disabled"
                )

    def _filter_users(self, text: str):
        if not text:
            self._render_users(self._all_users)
            return
        txt = text.lower()
        filtered = [
            u for u in self._all_users
            if txt in u.get("full_name", "").lower()
            or txt in u.get("username", "").lower()
        ]
        self._render_users(filtered)

    def _load_schedules(self):
        rows = db.get_all_schedules()
        self.sched_table.populate_keyed(rows, [
            "staff_name", "date", "shift_start", "shift_end",
            "notes", "updated_at"
        ])

    def _load_payroll(self):
        rows = db.get_all_payroll()
        self.pay_table.populate_keyed(rows, [
            "staff_name", "period", "salary", "allowances",
            "deductions", "net_pay", "notes"
        ])

    def _load_logs(self):
        rows = db.get_all_logs()
        self.log_table.populate_keyed(rows, [
            "timestamp", "event_type", "username", "details"
        ])

    # ── User actions ───────────────────────────────────────────────────

    def _on_new_user(self):
        dlg = UserDialog(self)
        if dlg.exec_() == UserDialog.Accepted:
            self._load_users()

    def _on_edit_user(self):
        data = self.user_table.get_selected_row_data()
        if not data:
            QMessageBox.information(self, "Select User",
                                    "Please select a user to edit.")
            return
        # Retrieve full user record from DB by id stored in UserRole data
        uid = data.get("id")
        if not uid:
            return
        full_data = db.get_user_by_id(uid)
        if not full_data:
            return
        dlg = UserDialog(self, user_data=full_data)
        if dlg.exec_() == UserDialog.Accepted:
            self._load_users()

    def _on_delete_user(self):
        data = self.user_table.get_selected_row_data()
        if not data:
            QMessageBox.information(self, "Select User",
                                    "Please select a user to delete.")
            return
        uid = data.get("id", 0)
        if uid == auth.current_user["id"]:
            QMessageBox.warning(self, "Cannot Delete",
                                "You cannot delete your own account.")
            return

        username = data.get("username", "")
        reply = QMessageBox.question(
            self,
            "Confirm Delete",
            f"Permanently delete user '{username}'?\n\n"
            "All their schedules and payroll records will also be removed.\n"
            "This action cannot be undone.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            db.hard_delete_user(uid)
            db.add_log(
                "USER_DELETE",
                f"Deleted user '{username}' (id={uid})",
                user_id=auth.current_user["id"]
            )
            self._load_users()
            QMessageBox.information(self, "Deleted",
                                    f"User '{username}' has been deleted.")

    # ── Schedule actions ───────────────────────────────────────────────

    def _on_new_schedule(self):
        dlg = ScheduleDialog(self)
        if dlg.exec_() == ScheduleDialog.Accepted:
            self._load_schedules()

    def _on_edit_schedule(self):
        data = self.sched_table.get_selected_row_data()
        if not data:
            QMessageBox.information(self, "Select Shift",
                                    "Please select a shift to edit.")
            return
        dlg = ScheduleDialog(self, record=data)
        if dlg.exec_() == ScheduleDialog.Accepted:
            self._load_schedules()

    def _on_delete_schedule(self):
        data = self.sched_table.get_selected_row_data()
        if not data:
            QMessageBox.information(self, "Select Shift",
                                    "Please select a shift to delete.")
            return
        reply = QMessageBox.question(
            self, "Confirm Delete",
            f"Delete this shift on {data.get('date', '')}?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            db.delete_schedule(data["id"])
            db.add_log(
                "SCHEDULE_DELETE",
                f"Deleted schedule id={data['id']}",
                user_id=auth.current_user["id"]
            )
            self._load_schedules()

    # ── Payroll actions ────────────────────────────────────────────────

    def _on_new_payroll(self):
        dlg = PayrollDialog(self)
        if dlg.exec_() == PayrollDialog.Accepted:
            self._load_payroll()

    def _on_edit_payroll(self):
        data = self.pay_table.get_selected_row_data()
        if not data:
            QMessageBox.information(self, "Select Record",
                                    "Please select a payroll record to edit.")
            return
        dlg = PayrollDialog(self, record=data)
        if dlg.exec_() == PayrollDialog.Accepted:
            self._load_payroll()

    def _on_delete_payroll(self):
        data = self.pay_table.get_selected_row_data()
        if not data:
            QMessageBox.information(self, "Select Record",
                                    "Please select a payroll record to delete.")
            return
        reply = QMessageBox.question(
            self, "Confirm Delete",
            f"Delete payroll record for {data.get('period', '')}?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            db.delete_payroll(data["id"])
            db.add_log(
                "PAYROLL_DELETE",
                f"Deleted payroll id={data['id']}",
                user_id=auth.current_user["id"]
            )
            self._load_payroll()

    # ── Export actions ─────────────────────────────────────────────────

    def _export_logs(self):
        try:
            path = export_logs()
            QMessageBox.information(
                self, "Export Complete",
                f"Logs exported and opened:\n{path}"
            )
        except Exception as exc:
            QMessageBox.critical(self, "Export Failed", str(exc))

    def _export_schedules(self):
        try:
            path = export_schedules()
            QMessageBox.information(
                self, "Export Complete",
                f"Schedules exported and opened:\n{path}"
            )
        except Exception as exc:
            QMessageBox.critical(self, "Export Failed", str(exc))

    def _export_payroll(self):
        try:
            path = export_payroll()
            QMessageBox.information(
                self, "Export Complete",
                f"Payroll exported and opened:\n{path}"
            )
        except Exception as exc:
            QMessageBox.critical(self, "Export Failed", str(exc))
