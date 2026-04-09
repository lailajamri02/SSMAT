"""
main_window.py
==============
Primary application window for SSMAT.

Fixes applied vs original:
  1. Inactivity timer now uses an event filter installed on the
     QApplication so that ANY mouse/key event anywhere in the app
     resets the idle clock — not just clicks on the bare QMainWindow.
  2. QMessageBox button-result comparison fixed: exec_() returns the
     index of the clicked button (0 = first added = Stay Logged In),
     not the role constant.
  3. Cinnamon-roll theme colours applied to sidebar.
"""

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QPushButton,
    QLabel, QFrame, QMessageBox, QStackedWidget, QStatusBar, QApplication
)
from PyQt5.QtCore import Qt, QTimer, QObject, QEvent
from PyQt5.QtGui import QFont

from core import auth, database as db
from ui.styles import (
    CINN_DARK, CINN_MID, CINN_LIGHT, WHITE, TEXT_LIGHT, ROSE
)
from ui.manager_panel import ManagerPanel
from ui.staff_panel import StaffPanel

INACTIVITY_CHECK_MS   = 30_000   # check every 30 s
INACTIVITY_TIMEOUT_S  = 300      # 5 minutes idle = warn
LOGOUT_COUNTDOWN_S    = 30       # seconds to act before auto-logout


class _ActivityFilter(QObject):
    """
    Application-level event filter.
    Calls auth.touch_session() on any mouse press or key press
    anywhere in the application, so the inactivity clock is always
    accurate regardless of which widget received the event.
    """
    def eventFilter(self, obj, event):
        if event.type() in (QEvent.MouseButtonPress,
                            QEvent.KeyPress,
                            QEvent.MouseMove):
            auth.touch_session()
        return False   # never consume the event


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self.setWindowTitle("SSMAT — Secure Staff Management")
        self.setMinimumSize(1050, 680)
        self.resize(1200, 760)

        self._countdown_timer: QTimer | None = None
        self._countdown_remaining = LOGOUT_COUNTDOWN_S
        self._warning_box: QMessageBox | None = None

        # Install app-wide activity filter
        self._activity_filter = _ActivityFilter(self)
        QApplication.instance().installEventFilter(self._activity_filter)

        self._build_ui()
        self._start_inactivity_timer()
        self._update_status_bar()

    # ── UI ─────────────────────────────────────────────────────────────

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_sidebar())

        self.stack = QStackedWidget()
        if auth.is_manager():
            self.content_panel = ManagerPanel()
        else:
            self.content_panel = StaffPanel()
        self.stack.addWidget(self.content_panel)
        root.addWidget(self.stack, 1)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)

    def _build_sidebar(self) -> QFrame:
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(210)
        sidebar.setStyleSheet(f"background-color: {CINN_DARK};")

        lay = QVBoxLayout(sidebar)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        # ── Title block ────────────────────────────────────────────────
        title_frame = QFrame()
        title_frame.setFixedHeight(96)
        title_frame.setStyleSheet("background-color: #3D1F0A;")
        tl = QVBoxLayout(title_frame)
        tl.setContentsMargins(16, 12, 16, 12)
        tl.setSpacing(2)

        icon_lbl = QLabel("🥐")
        icon_lbl.setFont(QFont("Segoe UI Emoji", 22))
        icon_lbl.setAlignment(Qt.AlignCenter)
        icon_lbl.setStyleSheet("background: transparent; color: white;")

        app_lbl = QLabel("SSMAT")
        app_lbl.setObjectName("sidebar_title")
        app_lbl.setAlignment(Qt.AlignCenter)

        tl.addWidget(icon_lbl)
        tl.addWidget(app_lbl)
        lay.addWidget(title_frame)

        # ── User info block ────────────────────────────────────────────
        user_frame = QFrame()
        user_frame.setFixedHeight(70)
        user_frame.setStyleSheet(
            f"background: #6B3F22; border: none;"
        )
        ul = QVBoxLayout(user_frame)
        ul.setContentsMargins(14, 8, 14, 8)
        ul.setSpacing(2)

        u = auth.current_user or {}
        name_lbl = QLabel(u.get("full_name", ""))
        name_lbl.setStyleSheet(
            "color: #FDF3E7; font-weight: bold; font-size: 13px; "
            "background: transparent;"
        )
        name_lbl.setWordWrap(True)

        role_lbl = QLabel(f"● {u.get('role_name', 'Staff')}")
        role_lbl.setObjectName("sidebar_user")

        ul.addWidget(name_lbl)
        ul.addWidget(role_lbl)
        lay.addWidget(user_frame)

        # Divider
        div = QFrame()
        div.setFixedHeight(1)
        div.setStyleSheet(f"background: {CINN_MID};")
        lay.addWidget(div)

        # ── Nav buttons ────────────────────────────────────────────────
        lay.addSpacing(10)

        def nav_btn(text, cb):
            btn = QPushButton(text)
            btn.setCheckable(True)
            btn.setFixedHeight(44)
            btn.setStyleSheet(f"""
                QPushButton {{
                    background: transparent;
                    color: #F0D5B8;
                    border: none;
                    text-align: left;
                    padding: 0 18px;
                    font-size: 13px;
                    border-radius: 0px;
                    min-width: 0px;
                }}
                QPushButton:hover {{
                    background-color: {CINN_MID};
                    color: {WHITE};
                }}
                QPushButton:checked {{
                    background-color: {CINN_MID};
                    color: {WHITE};
                    font-weight: bold;
                    border-left: 3px solid {CINN_LIGHT};
                }}
            """)
            btn.clicked.connect(cb)
            return btn

        self.btn_dashboard = nav_btn("🏠  Dashboard", self._on_dashboard)
        self.btn_dashboard.setChecked(True)
        lay.addWidget(self.btn_dashboard)

        if auth.is_manager():
            btn_refresh = nav_btn("🔄  Refresh Data", self._on_refresh)
            lay.addWidget(btn_refresh)

        lay.addStretch()

        # Divider
        div2 = QFrame()
        div2.setFixedHeight(1)
        div2.setStyleSheet(f"background: {CINN_MID};")
        lay.addWidget(div2)

        # Logout
        btn_logout = QPushButton("🚪  Logout")
        btn_logout.setFixedHeight(44)
        btn_logout.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                color: #E8A8A8;
                border: none;
                text-align: left;
                padding: 0 18px;
                font-size: 13px;
                border-radius: 0px;
                min-width: 0px;
            }}
            QPushButton:hover {{
                background-color: {ROSE};
                color: {WHITE};
            }}
        """)
        btn_logout.clicked.connect(self._on_logout)
        lay.addWidget(btn_logout)

        return sidebar

    # ── Inactivity timer ───────────────────────────────────────────────

    def _start_inactivity_timer(self):
        self._inactivity_timer = QTimer(self)
        self._inactivity_timer.timeout.connect(self._check_inactivity)
        self._inactivity_timer.start(INACTIVITY_CHECK_MS)

    def _check_inactivity(self):
        if auth.check_inactivity():
            self._inactivity_timer.stop()
            self._show_inactivity_warning()

    def _show_inactivity_warning(self):
        self._countdown_remaining = LOGOUT_COUNTDOWN_S

        self._warning_box = QMessageBox(self)
        self._warning_box.setWindowTitle("Session Timeout Warning")
        self._warning_box.setIcon(QMessageBox.Warning)

        # Add buttons and note their order (exec_() returns button index)
        self._btn_stay   = self._warning_box.addButton(
            "Stay Logged In", QMessageBox.AcceptRole
        )
        self._btn_logout = self._warning_box.addButton(
            "Logout Now", QMessageBox.RejectRole
        )
        self._update_warning_text()

        # Start 1-second countdown ticks
        self._countdown_timer = QTimer(self)
        self._countdown_timer.timeout.connect(self._tick_countdown)
        self._countdown_timer.start(1000)

        self._warning_box.exec_()   # blocks

        # Stop tick timer whichever button was pressed
        if self._countdown_timer:
            self._countdown_timer.stop()
            self._countdown_timer = None

        # Determine which button was clicked
        clicked = self._warning_box.clickedButton()
        self._warning_box = None

        if clicked is self._btn_stay:
            auth.touch_session()
            self._start_inactivity_timer()
            db.add_log(
                "SESSION_EXTENDED",
                "User dismissed inactivity warning",
                user_id=auth.current_user["id"] if auth.current_user else None
            )
        else:
            self._perform_auto_logout()

    def _update_warning_text(self):
        if self._warning_box:
            self._warning_box.setText(
                f"You have been inactive for 5 minutes.\n\n"
                f"You will be automatically logged out in "
                f"{self._countdown_remaining} second(s).\n\n"
                f"Click 'Stay Logged In' to continue your session."
            )

    def _tick_countdown(self):
        self._countdown_remaining -= 1
        self._update_warning_text()
        if self._countdown_remaining <= 0:
            if self._countdown_timer:
                self._countdown_timer.stop()
            if self._warning_box:
                self._warning_box.reject()

    def _perform_auto_logout(self):
        db.add_log(
            "AUTO_LOGOUT",
            "Session expired due to inactivity",
            user_id=auth.current_user["id"] if auth.current_user else None
        )
        auth.logout()
        self.close()

    # ── Status bar ─────────────────────────────────────────────────────

    def _update_status_bar(self):
        u = auth.current_user
        if u:
            self.status_bar.showMessage(
                f"  Logged in as: {u['username']}  |  "
                f"Role: {u.get('role_name','Staff')}  |  "
                f"Session auto-expires after 5 min inactivity"
            )

    # ── Nav callbacks ──────────────────────────────────────────────────

    def _on_dashboard(self):
        self.btn_dashboard.setChecked(True)
        if hasattr(self.content_panel, 'refresh_all'):
            self.content_panel.refresh_all()

    def _on_refresh(self):
        if hasattr(self.content_panel, 'refresh_all'):
            self.content_panel.refresh_all()

    def _on_logout(self):
        reply = QMessageBox.question(
            self, "Confirm Logout",
            "Are you sure you want to logout?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self._inactivity_timer.stop()
            QApplication.instance().removeEventFilter(self._activity_filter)
            auth.logout()
            self.close()

    # ── Cleanup ────────────────────────────────────────────────────────

    def closeEvent(self, event):
        if hasattr(self, '_inactivity_timer'):
            self._inactivity_timer.stop()
        if self._countdown_timer:
            self._countdown_timer.stop()
        try:
            QApplication.instance().removeEventFilter(self._activity_filter)
        except Exception:
            pass
        super().closeEvent(event)
