"""
setup_wizard.py
===============
First-run setup wizard shown when no users exist in the database.
Prompts the administrator to create the initial Manager account.
This dialog must be completed before the main application starts.
"""

import re
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QFormLayout, QMessageBox, QFrame
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont

from core import database as db
from core import auth
from ui.styles import CINN_DARK as BLUE_DARK, CINN_MID as BLUE_MID, WHITE, ROSE as DANGER


class SetupWizard(QDialog):
    """
    Modal dialog for creating the first Manager account.
    The dialog cannot be dismissed without completing the form.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("SSMAT — First Time Setup")
        self.setFixedSize(520, 500)
        self.setWindowFlags(Qt.Window | Qt.WindowTitleHint |
                            Qt.CustomizeWindowHint)   # no close button
        self._build_ui()

    # ── UI construction ────────────────────────────────────────────────

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setSpacing(0)
        root.setContentsMargins(0, 0, 0, 0)

        # ── Header banner ──────────────────────────────────────────────
        banner = QFrame()
        banner.setFixedHeight(100)
        banner.setStyleSheet(f"background-color: {BLUE_DARK};")
        banner_layout = QVBoxLayout(banner)

        title = QLabel("Welcome to SSMAT")
        title.setFont(QFont("Segoe UI", 18, QFont.Bold))
        title.setStyleSheet(f"color: {WHITE};")
        title.setAlignment(Qt.AlignCenter)

        subtitle = QLabel("Create your Manager account to get started")
        subtitle.setStyleSheet("color: #a8c8e8; font-size: 12px;")
        subtitle.setAlignment(Qt.AlignCenter)

        banner_layout.addWidget(title)
        banner_layout.addWidget(subtitle)
        root.addWidget(banner)

        # ── Form ───────────────────────────────────────────────────────
        form_frame = QFrame()
        form_frame.setStyleSheet("background: #f4f8fd;")
        form_layout = QVBoxLayout(form_frame)
        form_layout.setContentsMargins(40, 30, 40, 20)
        form_layout.setSpacing(16)

        fields_form = QFormLayout()
        fields_form.setSpacing(10)
        fields_form.setLabelAlignment(Qt.AlignRight)

        def make_field(placeholder="", echo=False) -> QLineEdit:
            le = QLineEdit()
            le.setPlaceholderText(placeholder)
            le.setMinimumHeight(34)
            if echo:
                le.setEchoMode(QLineEdit.Password)
            return le

        self.full_name_edit  = make_field("e.g. Alice Smith")
        self.username_edit   = make_field("lowercase, no spaces")
        self.email_edit      = make_field("manager@company.com")
        self.password_edit   = make_field("Min. 8 characters", echo=True)
        self.confirm_edit    = make_field("Repeat password", echo=True)

        fields_form.addRow("Full Name *",        self.full_name_edit)
        fields_form.addRow("Username *",         self.username_edit)
        fields_form.addRow("Email",              self.email_edit)
        fields_form.addRow("Password *",         self.password_edit)
        fields_form.addRow("Confirm Password *", self.confirm_edit)

        form_layout.addLayout(fields_form)

        # Password hint
        hint = QLabel(
            "Password must be at least 8 characters and contain a "
            "number or special character."
        )
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #6a8ca8; font-size: 11px;")
        form_layout.addWidget(hint)

        # Error label
        self.error_label = QLabel("")
        self.error_label.setStyleSheet(f"color: {DANGER}; font-weight: bold;")
        self.error_label.setWordWrap(True)
        form_layout.addWidget(self.error_label)

        # ── Submit button ──────────────────────────────────────────────
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.btn_create = QPushButton("Create Manager Account")
        self.btn_create.setFixedHeight(38)
        self.btn_create.setStyleSheet(
            f"background-color: {BLUE_MID}; color: white; "
            f"border-radius: 5px; font-weight: bold; padding: 0 20px;"
        )
        self.btn_create.clicked.connect(self._on_submit)
        btn_row.addWidget(self.btn_create)
        form_layout.addLayout(btn_row)

        root.addWidget(form_frame)

        # Allow Enter key to submit
        self.confirm_edit.returnPressed.connect(self._on_submit)

    # ── Validation & submission ────────────────────────────────────────

    def _on_submit(self):
        self.error_label.setText("")

        full_name = self.full_name_edit.text().strip()
        username  = self.username_edit.text().strip().lower()
        email     = self.email_edit.text().strip()
        password  = self.password_edit.text()
        confirm   = self.confirm_edit.text()

        # ── Field validation ───────────────────────────────────────────
        if not full_name:
            self.error_label.setText("Full name is required.")
            return

        if not username or len(username) < 3:
            self.error_label.setText(
                "Username must be at least 3 characters."
            )
            return

        if not re.match(r'^[a-z0-9_]+$', username):
            self.error_label.setText(
                "Username may only contain lowercase letters, "
                "numbers and underscores."
            )
            return

        if email and not re.match(r'^[^@]+@[^@]+\.[^@]+$', email):
            self.error_label.setText("Please enter a valid email address.")
            return

        if len(password) < 8:
            self.error_label.setText(
                "Password must be at least 8 characters long."
            )
            return

        if not re.search(r'[0-9!@#$%^&*()_+\-=\[\]{}|;:,.<>?]', password):
            self.error_label.setText(
                "Password must contain at least one number or "
                "special character."
            )
            return

        if password != confirm:
            self.error_label.setText("Passwords do not match.")
            self.confirm_edit.clear()
            self.confirm_edit.setFocus()
            return

        # ── Create the manager account ─────────────────────────────────
        try:
            manager_role = db.get_role_by_name("Manager")
            if not manager_role:
                self.error_label.setText(
                    "Database error: Manager role not found."
                )
                return

            hashed = auth.hash_password(password)
            db.create_user(
                username=username,
                password_hash=hashed,
                full_name=full_name,
                role_id=manager_role["id"],
                email=email,
            )
            db.add_log(
                "SETUP",
                f"Initial Manager account created: {username}"
            )

            QMessageBox.information(
                self,
                "Account Created",
                f"Manager account '{username}' created successfully!\n\n"
                "You can now log in with your credentials."
            )
            self.accept()   # Close wizard and continue to login

        except Exception as exc:
            self.error_label.setText(
                f"Failed to create account: {exc}"
            )
