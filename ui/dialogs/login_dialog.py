"""
login_dialog.py
===============
Login screen shown at startup (and after auto-logout).
Enforces bcrypt password verification and displays lockout errors.
"""

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QFrame, QSizePolicy
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QPixmap, QIcon

from core import auth
from ui.styles import BLUE_DARK, BLUE_MID, BLUE_LIGHT, WHITE, DANGER, OFF_WHITE


class LoginDialog(QDialog):
    """
    Blocking login dialog.  Accepted only when auth.login() succeeds.
    The logged-in user is accessible via auth.current_user after accept().
    """

    def __init__(self, parent=None, timeout_message: bool = False):
        super().__init__(parent)
        self.setWindowTitle("SSMAT — Secure Login")
        self.setFixedSize(460, 520)
        self.setWindowFlags(Qt.Window | Qt.WindowTitleHint |
                            Qt.CustomizeWindowHint)
        self._timeout_message = timeout_message
        self._build_ui()

    # ── UI construction ────────────────────────────────────────────────

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setSpacing(0)
        root.setContentsMargins(0, 0, 0, 0)

        # ── Header ─────────────────────────────────────────────────────
        header = QFrame()
        header.setFixedHeight(140)
        header.setStyleSheet(f"background-color: {BLUE_DARK};")
        header_layout = QVBoxLayout(header)
        header_layout.setSpacing(4)

        # Shield / lock icon (unicode fallback)
        icon_label = QLabel("🔒")
        icon_label.setFont(QFont("Segoe UI Emoji", 28))
        icon_label.setAlignment(Qt.AlignCenter)
        icon_label.setStyleSheet("background: transparent; color: white;")

        title = QLabel("SSMAT")
        title.setFont(QFont("Segoe UI", 20, QFont.Bold))
        title.setStyleSheet(f"color: {WHITE}; background: transparent;")
        title.setAlignment(Qt.AlignCenter)

        sub = QLabel("Staff Management & Access Control")
        sub.setStyleSheet("color: #8eb8d8; font-size: 11px; background: transparent;")
        sub.setAlignment(Qt.AlignCenter)

        header_layout.addWidget(icon_label)
        header_layout.addWidget(title)
        header_layout.addWidget(sub)
        root.addWidget(header)

        # ── Body ────────────────────────────────────────────────────────
        body = QFrame()
        body.setStyleSheet(f"background-color: {OFF_WHITE};")
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(50, 30, 50, 30)
        body_layout.setSpacing(14)

        # Timeout warning (shown after auto-logout)
        if self._timeout_message:
            warn = QLabel("⏱ You were logged out due to inactivity.")
            warn.setStyleSheet(
                "background: #fff3cd; color: #7a5c00; border-radius: 4px; "
                "padding: 8px; border: 1px solid #f0c040;"
            )
            warn.setWordWrap(True)
            body_layout.addWidget(warn)

        # Username
        user_lbl = QLabel("Username")
        user_lbl.setStyleSheet("font-weight: bold; color: #34495e;")
        self.username_edit = QLineEdit()
        self.username_edit.setPlaceholderText("Enter your username")
        self.username_edit.setMinimumHeight(36)

        # Password
        pass_lbl = QLabel("Password")
        pass_lbl.setStyleSheet("font-weight: bold; color: #34495e;")
        self.password_edit = QLineEdit()
        self.password_edit.setPlaceholderText("Enter your password")
        self.password_edit.setEchoMode(QLineEdit.Password)
        self.password_edit.setMinimumHeight(36)

        body_layout.addWidget(user_lbl)
        body_layout.addWidget(self.username_edit)
        body_layout.addWidget(pass_lbl)
        body_layout.addWidget(self.password_edit)

        # Error label (hidden by default)
        self.error_label = QLabel("")
        self.error_label.setStyleSheet(
            f"color: {DANGER}; font-weight: bold; font-size: 12px;"
        )
        self.error_label.setWordWrap(True)
        self.error_label.setMinimumHeight(36)
        body_layout.addWidget(self.error_label)

        # Login button
        self.btn_login = QPushButton("Sign In")
        self.btn_login.setFixedHeight(40)
        self.btn_login.setStyleSheet(
            f"""QPushButton {{
                    background-color: {BLUE_MID};
                    color: white;
                    border-radius: 5px;
                    font-size: 14px;
                    font-weight: bold;
                }}
                QPushButton:hover {{ background-color: {BLUE_LIGHT}; }}
                QPushButton:pressed {{ background-color: {BLUE_DARK}; }}"""
        )
        self.btn_login.clicked.connect(self._on_login)
        body_layout.addWidget(self.btn_login)

        body_layout.addStretch()

        # Footer note
        footer = QLabel("Access is monitored and logged.")
        footer.setStyleSheet(
            "color: #8a9baa; font-size: 10px; background: transparent;"
        )
        footer.setAlignment(Qt.AlignCenter)
        body_layout.addWidget(footer)

        root.addWidget(body)

        # Enter key triggers login
        self.password_edit.returnPressed.connect(self._on_login)
        self.username_edit.returnPressed.connect(
            lambda: self.password_edit.setFocus()
        )

    # ── Login logic ────────────────────────────────────────────────────

    def _on_login(self):
        self.error_label.setText("")
        self.btn_login.setEnabled(False)
        self.btn_login.setText("Signing in…")

        username = self.username_edit.text().strip()
        password = self.password_edit.text()

        try:
            auth.login(username, password)
            self.accept()   # success → close dialog, main window opens
        except auth.AuthError as exc:
            self.error_label.setText(str(exc))
            self.password_edit.clear()
            self.password_edit.setFocus()
        finally:
            self.btn_login.setEnabled(True)
            self.btn_login.setText("Sign In")
