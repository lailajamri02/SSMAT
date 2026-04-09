"""
staff_panel.py
==============
The Staff dashboard — a QWidget with tabs for:
  1. My Profile  (view & edit own details, change password)
  2. My Schedule (read-only view of own shift schedule)
  3. My Payroll  (read-only view of own payroll records)

Staff cannot see other employees' data at all.
"""

import re
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QLabel,
    QPushButton, QFrame, QMessageBox, QFormLayout, QLineEdit,
    QGroupBox, QScrollArea
)
from PyQt5.QtCore import Qt

from core import database as db
from core import auth
from ui.widgets.table_widget import SSMATTable
from ui.styles import BLUE_DARK, WHITE, SUCCESS, DANGER


class StaffPanel(QWidget):
    """Staff-level dashboard widget."""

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
        self.tabs.addTab(self._build_profile_tab(),  "👤  My Profile")
        self.tabs.addTab(self._build_schedule_tab(), "📅  My Schedule")
        self.tabs.addTab(self._build_payroll_tab(),  "💰  My Payroll")

        root.addWidget(self.tabs)

    # ── Profile tab ────────────────────────────────────────────────────

    def _build_profile_tab(self) -> QWidget:
        tab = QWidget()
        outer = QVBoxLayout(tab)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        inner = QWidget()
        lay = QVBoxLayout(inner)
        lay.setContentsMargins(32, 24, 32, 24)
        lay.setSpacing(20)

        # ── Profile info group ─────────────────────────────────────────
        info_box = QGroupBox("Personal Information")
        info_form = QFormLayout(info_box)
        info_form.setSpacing(10)
        info_form.setLabelAlignment(Qt.AlignRight)

        self.pf_name      = QLabel()
        self.pf_username  = QLabel()
        self.pf_email     = QLabel()
        self.pf_phone     = QLabel()
        self.pf_dept      = QLabel()
        self.pf_role      = QLabel()
        self.pf_created   = QLabel()
        self.pf_last_login= QLabel()

        for lbl in [self.pf_name, self.pf_username, self.pf_email,
                    self.pf_phone, self.pf_dept, self.pf_role,
                    self.pf_created, self.pf_last_login]:
            lbl.setStyleSheet("color: #0d1f2d; font-size: 13px;")

        info_form.addRow("Full Name:",   self.pf_name)
        info_form.addRow("Username:",    self.pf_username)
        info_form.addRow("Email:",       self.pf_email)
        info_form.addRow("Phone:",       self.pf_phone)
        info_form.addRow("Department:",  self.pf_dept)
        info_form.addRow("Role:",        self.pf_role)
        info_form.addRow("Account Created:", self.pf_created)
        info_form.addRow("Last Login:",  self.pf_last_login)

        lay.addWidget(info_box)

        # ── Edit own details group ─────────────────────────────────────
        edit_box = QGroupBox("Update My Details")
        edit_form = QFormLayout(edit_box)
        edit_form.setSpacing(10)
        edit_form.setLabelAlignment(Qt.AlignRight)

        def field(placeholder="") -> QLineEdit:
            le = QLineEdit()
            le.setPlaceholderText(placeholder)
            le.setMinimumHeight(32)
            return le

        self.edit_name  = field("Your full name")
        self.edit_email = field("your@email.com")
        self.edit_phone = field("Optional")

        edit_form.addRow("Full Name:", self.edit_name)
        edit_form.addRow("Email:",     self.edit_email)
        edit_form.addRow("Phone:",     self.edit_phone)

        self.profile_msg = QLabel("")
        self.profile_msg.setWordWrap(True)

        btn_save_profile = QPushButton("Save Changes")
        btn_save_profile.setFixedHeight(34)
        btn_save_profile.clicked.connect(self._on_save_profile)

        edit_form.addRow("", self.profile_msg)
        edit_form.addRow("", btn_save_profile)

        lay.addWidget(edit_box)

        # ── Change password group ──────────────────────────────────────
        pw_box = QGroupBox("Change Password")
        pw_form = QFormLayout(pw_box)
        pw_form.setSpacing(10)
        pw_form.setLabelAlignment(Qt.AlignRight)

        def pw_field() -> QLineEdit:
            le = QLineEdit()
            le.setEchoMode(QLineEdit.Password)
            le.setMinimumHeight(32)
            return le

        self.cur_pw   = pw_field()
        self.new_pw   = pw_field()
        self.new_pw2  = pw_field()

        self.pw_msg = QLabel("")
        self.pw_msg.setWordWrap(True)

        btn_change_pw = QPushButton("Change Password")
        btn_change_pw.setFixedHeight(34)
        btn_change_pw.clicked.connect(self._on_change_password)

        pw_form.addRow("Current Password:", self.cur_pw)
        pw_form.addRow("New Password:",     self.new_pw)
        pw_form.addRow("Confirm New:",      self.new_pw2)
        pw_form.addRow("", self.pw_msg)
        pw_form.addRow("", btn_change_pw)

        lay.addWidget(pw_box)
        lay.addStretch()

        scroll.setWidget(inner)
        outer.addWidget(scroll)
        return tab

    # ── Schedule tab ───────────────────────────────────────────────────

    def _build_schedule_tab(self) -> QWidget:
        tab = QWidget()
        lay = QVBoxLayout(tab)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(8)

        lbl = QLabel("My Shift Schedule")
        lbl.setObjectName("section_label")
        lay.addWidget(lbl)

        self.sched_table = SSMATTable([
            "Date", "Shift Start", "Shift End", "Notes"
        ])
        lay.addWidget(self.sched_table)
        return tab

    # ── Payroll tab ────────────────────────────────────────────────────

    def _build_payroll_tab(self) -> QWidget:
        tab = QWidget()
        lay = QVBoxLayout(tab)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(8)

        lbl = QLabel("My Payroll Records")
        lbl.setObjectName("section_label")
        lay.addWidget(lbl)

        self.pay_table = SSMATTable([
            "Period", "Salary (RM)", "Allowances (RM)",
            "Deductions (RM)", "Net Pay (RM)", "Notes"
        ])
        lay.addWidget(self.pay_table)
        return tab

    # ── Data loading ───────────────────────────────────────────────────

    def refresh_all(self):
        self._load_profile()
        self._load_schedule()
        self._load_payroll()

    def _load_profile(self):
        u = auth.current_user
        if not u:
            return
        self.pf_name.setText(u.get("full_name", ""))
        self.pf_username.setText(u.get("username", ""))
        self.pf_email.setText(u.get("email", "") or "—")
        self.pf_phone.setText(u.get("phone", "") or "—")
        self.pf_dept.setText(u.get("department", "") or "—")
        self.pf_role.setText(u.get("role_name", "Staff"))
        self.pf_created.setText(u.get("created_at", "")[:10])
        self.pf_last_login.setText(
            u.get("last_login_at", "")[:16].replace("T", " ") or "Never"
        )

        # Pre-fill editable fields
        self.edit_name.setText(u.get("full_name", ""))
        self.edit_email.setText(u.get("email", ""))
        self.edit_phone.setText(u.get("phone", ""))

    def _load_schedule(self):
        uid = auth.current_user["id"]
        rows = db.get_schedules_for_user(uid)
        self.sched_table.populate_keyed(rows, [
            "date", "shift_start", "shift_end", "notes"
        ])

    def _load_payroll(self):
        uid = auth.current_user["id"]
        rows = db.get_payroll_for_user(uid)
        self.pay_table.populate_keyed(rows, [
            "period", "salary", "allowances", "deductions", "net_pay", "notes"
        ])

    # ── Profile save ───────────────────────────────────────────────────

    def _on_save_profile(self):
        self.profile_msg.setText("")

        full_name = self.edit_name.text().strip()
        email     = self.edit_email.text().strip()
        phone     = self.edit_phone.text().strip()

        if not full_name:
            self.profile_msg.setStyleSheet(f"color: {DANGER};")
            self.profile_msg.setText("Full name cannot be empty.")
            return

        if email and not re.match(r'^[^@]+@[^@]+\.[^@]+$', email):
            self.profile_msg.setStyleSheet(f"color: {DANGER};")
            self.profile_msg.setText("Please enter a valid email address.")
            return

        try:
            u = auth.current_user
            db.update_user(
                u["id"], full_name, email, phone,
                u.get("department", ""), u["role_id"], u["is_active"]
            )
            # Refresh in-memory user (update the module-level dict in place
            # so all references to auth.current_user stay valid)
            refreshed = db.get_user_by_id(u["id"])
            if refreshed:
                refreshed["role_name"] = u["role_name"]
                auth.current_user = refreshed

            db.add_log(
                "PROFILE_EDIT",
                f"Staff '{u['username']}' updated own profile",
                user_id=u["id"]
            )
            self.profile_msg.setStyleSheet(f"color: {SUCCESS};")
            self.profile_msg.setText("Profile updated successfully.")
            self._load_profile()

        except Exception as exc:
            self.profile_msg.setStyleSheet(f"color: {DANGER};")
            self.profile_msg.setText(f"Error: {exc}")

    # ── Password change ────────────────────────────────────────────────

    def _on_change_password(self):
        self.pw_msg.setText("")

        cur_pw = self.cur_pw.text()
        new_pw = self.new_pw.text()
        new_pw2 = self.new_pw2.text()
        u = auth.current_user

        # Verify current password
        full_user = db.get_user_by_id(u["id"])
        if not auth.verify_password(cur_pw, full_user["password_hash"]):
            self.pw_msg.setStyleSheet(f"color: {DANGER};")
            self.pw_msg.setText("Current password is incorrect.")
            self.cur_pw.clear()
            return

        if len(new_pw) < 8:
            self.pw_msg.setStyleSheet(f"color: {DANGER};")
            self.pw_msg.setText("New password must be at least 8 characters.")
            return

        if not re.search(r'[0-9!@#$%^&*()_+\-=\[\]{}|;:,.<>?]', new_pw):
            self.pw_msg.setStyleSheet(f"color: {DANGER};")
            self.pw_msg.setText(
                "New password must contain a number or special character."
            )
            return

        if new_pw != new_pw2:
            self.pw_msg.setStyleSheet(f"color: {DANGER};")
            self.pw_msg.setText("New passwords do not match.")
            self.new_pw2.clear()
            return

        try:
            db.update_user_password(u["id"], auth.hash_password(new_pw))
            db.add_log(
                "PASSWORD_CHANGE",
                f"User '{u['username']}' changed their password",
                user_id=u["id"]
            )
            self.pw_msg.setStyleSheet(f"color: {SUCCESS};")
            self.pw_msg.setText("Password changed successfully.")
            self.cur_pw.clear()
            self.new_pw.clear()
            self.new_pw2.clear()

        except Exception as exc:
            self.pw_msg.setStyleSheet(f"color: {DANGER};")
            self.pw_msg.setText(f"Error: {exc}")
