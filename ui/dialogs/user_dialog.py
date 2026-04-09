"""
user_dialog.py
==============
Dialog for creating and editing user accounts (Manager-only).
Handles both "New User" and "Edit User" modes via the same form.
"""

import re
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel,
    QLineEdit, QComboBox, QCheckBox, QPushButton, QFrame,
    QMessageBox
)
from PyQt5.QtCore import Qt

from core import database as db
from core import auth
from ui.styles import BLUE_DARK, WHITE, DANGER


class UserDialog(QDialog):
    """
    Create or edit a user account.

    Parameters
    ----------
    user_data : dict | None
        If None → create mode.  If dict → edit mode (pre-filled fields).
    """

    def __init__(self, parent=None, user_data: dict | None = None):
        super().__init__(parent)
        self._user = user_data
        self._is_edit = user_data is not None

        title = "Edit User" if self._is_edit else "New User"
        self.setWindowTitle(f"SSMAT — {title}")
        self.setFixedSize(500, 560)
        self._build_ui()
        if self._is_edit:
            self._prefill()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setSpacing(0)
        root.setContentsMargins(0, 0, 0, 0)

        # Header
        hdr = QFrame()
        hdr.setFixedHeight(56)
        hdr.setStyleSheet(f"background: {BLUE_DARK};")
        hdr_layout = QHBoxLayout(hdr)
        hdr_lbl = QLabel("Edit User" if self._is_edit else "New Staff Account")
        hdr_lbl.setStyleSheet(f"color: {WHITE}; font-size: 15px; font-weight: bold;")
        hdr_layout.addWidget(hdr_lbl)
        root.addWidget(hdr)

        # Form area
        body = QFrame()
        body.setStyleSheet("background: #f4f8fd;")
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(36, 24, 36, 16)
        body_layout.setSpacing(12)

        form = QFormLayout()
        form.setSpacing(10)
        form.setLabelAlignment(Qt.AlignRight)

        def field(placeholder="", echo=False) -> QLineEdit:
            le = QLineEdit()
            le.setPlaceholderText(placeholder)
            le.setMinimumHeight(32)
            if echo:
                le.setEchoMode(QLineEdit.Password)
            return le

        self.full_name_edit  = field("Required")
        self.username_edit   = field("lowercase, no spaces")
        self.email_edit      = field("Optional")
        self.phone_edit      = field("Optional")
        # Department dropdown — F&B restaurant positions
        self.department_edit = QComboBox()
        self.department_edit.setMinimumHeight(32)
        self.department_edit.setEditable(True)   # allow typing custom value
        self.department_edit.addItems([
            "",
            "Kitchen",
            "Cashier",
            "Waiter",
            "Bartender",
            "Host / Hostess",
            "Delivery",
            "Cleaner",
            "Supervisor",
            "Manager",
        ])
        self.department_edit.setCurrentIndex(0)

        # Role dropdown populated from DB
        self.role_combo = QComboBox()
        self.role_combo.setMinimumHeight(32)
        self._roles = db.get_all_roles()
        for r in self._roles:
            self.role_combo.addItem(r["name"], r["id"])
        # Default to Staff — safer default when creating new accounts
        for i, r in enumerate(self._roles):
            if r["name"] == "Staff":
                self.role_combo.setCurrentIndex(i)
                break

        # Active checkbox
        self.active_check = QCheckBox("Account is active")
        self.active_check.setChecked(True)

        # Password fields (required for new; optional for edit)
        pw_label = "Password *" if not self._is_edit else "New Password"
        pw_hint  = "(leave blank to keep current)" if self._is_edit else "Min 8 chars including a special char or number"

        self.password_edit = field(pw_hint, echo=True)
        self.confirm_edit  = field("Repeat password", echo=True)

        form.addRow("Full Name *",   self.full_name_edit)
        form.addRow("Username *",    self.username_edit)
        form.addRow("Email",         self.email_edit)
        form.addRow("Phone",         self.phone_edit)
        form.addRow("Department",    self.department_edit)
        form.addRow("Role *",        self.role_combo)
        form.addRow("",              self.active_check)
        form.addRow(pw_label,        self.password_edit)
        form.addRow("Confirm PW",    self.confirm_edit)

        body_layout.addLayout(form)

        self.error_label = QLabel("")
        self.error_label.setStyleSheet(f"color: {DANGER}; font-weight: bold;")
        self.error_label.setWordWrap(True)
        body_layout.addWidget(self.error_label)

        body_layout.addStretch()

        # Buttons
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setObjectName("btn_secondary")
        self.btn_cancel.setFixedHeight(34)
        self.btn_cancel.clicked.connect(self.reject)

        self.btn_save = QPushButton("Save" if self._is_edit else "Create")
        self.btn_save.setFixedHeight(34)
        self.btn_save.clicked.connect(self._on_save)

        btn_row.addWidget(self.btn_cancel)
        btn_row.addWidget(self.btn_save)
        body_layout.addLayout(btn_row)

        root.addWidget(body)

    def _prefill(self):
        """Fill form fields from existing user data."""
        u = self._user
        self.full_name_edit.setText(u.get("full_name", ""))
        self.username_edit.setText(u.get("username", ""))
        self.email_edit.setText(u.get("email", ""))
        self.phone_edit.setText(u.get("phone", ""))
        self.department_edit.setCurrentText(u.get("department", ""))
        self.active_check.setChecked(bool(u.get("is_active", 1)))

        # Select matching role in combo
        for i, r in enumerate(self._roles):
            if r["id"] == u.get("role_id"):
                self.role_combo.setCurrentIndex(i)
                break

        # Username can't change after creation (would break audit trail)
        self.username_edit.setEnabled(False)

    def _on_save(self):
        self.error_label.setText("")

        full_name  = self.full_name_edit.text().strip()
        username   = self.username_edit.text().strip().lower()
        email      = self.email_edit.text().strip()
        phone      = self.phone_edit.text().strip()
        department = self.department_edit.currentText().strip()
        role_id    = self.role_combo.currentData()
        is_active  = 1 if self.active_check.isChecked() else 0
        password   = self.password_edit.text()
        confirm    = self.confirm_edit.text()

        # ── Validation ─────────────────────────────────────────────────
        if not full_name:
            self.error_label.setText("Full name is required.")
            return

        if not self._is_edit:
            if not username or len(username) < 3:
                self.error_label.setText("Username must be at least 3 characters.")
                return
            if not re.match(r'^[a-z0-9_]+$', username):
                self.error_label.setText(
                    "Username: lowercase letters, numbers, underscores only."
                )
                return
            existing = db.get_user_by_username(username)
            if existing:
                self.error_label.setText("That username is already taken.")
                return

        if email and not re.match(r'^[^@]+@[^@]+\.[^@]+$', email):
            self.error_label.setText("Please enter a valid email address.")
            return

        # Password validation
        if not self._is_edit or password:
            if len(password) < 8:
                self.error_label.setText("Password must be at least 8 characters.")
                return
            if not re.search(r'[0-9!@#$%^&*()_+\-=\[\]{}|;:,.<>?]', password):
                self.error_label.setText(
                    "Password must contain a number or special character."
                )
                return
            if password != confirm:
                self.error_label.setText("Passwords do not match.")
                self.confirm_edit.clear()
                return

        # ── Save to DB ─────────────────────────────────────────────────
        try:
            if self._is_edit:
                db.update_user(
                    self._user["id"], full_name, email, phone,
                    department, role_id, is_active
                )
                if password:
                    db.update_user_password(
                        self._user["id"], auth.hash_password(password)
                    )
                db.add_log(
                    "USER_EDIT",
                    f"Updated user '{self._user['username']}'",
                    user_id=auth.current_user["id"]
                )
            else:
                new_id = db.create_user(
                    username, auth.hash_password(password),
                    full_name, role_id, email, phone, department
                )
                db.add_log(
                    "USER_CREATE",
                    f"Created new user '{username}' role_id={role_id}",
                    user_id=auth.current_user["id"]
                )

            self.accept()

        except Exception as exc:
            self.error_label.setText(f"Save failed: {exc}")
