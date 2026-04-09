import sys
import os
import logging
from pathlib import Path

# ── Ensure the project root is on sys.path when running directly ───────────
# (PyInstaller bundles handle this automatically via the spec file.)
_here = Path(__file__).resolve().parent
if str(_here) not in sys.path:
    sys.path.insert(0, str(_here))

# ── PyQt5 ──────────────────────────────────────────────────────────────────
from PyQt5.QtWidgets import QApplication, QMessageBox
from PyQt5.QtCore import Qt

# ── Internal modules ───────────────────────────────────────────────────────
from core import database as db
from core import auth
from ui.styles import STYLESHEET
from ui.dialogs.setup_wizard import SetupWizard
from ui.dialogs.login_dialog import LoginDialog
from ui.main_window import MainWindow


# ── Logging setup ──────────────────────────────────────────────────────────

def _configure_logging():
    """
    Write INFO-level logs to both the console and a rotating log file
    inside the APPDATA/SSMAT directory.
    """
    log_dir = db.APP_DIR
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "ssmat_app.log"

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(str(log_path), encoding="utf-8"),
        ]
    )


# ── Application controller ─────────────────────────────────────────────────

def run():
    """
    Top-level application loop.
    After every logout (manual or auto) we return to the login screen
    without restarting the process.
    """
    _configure_logging()
    logger = logging.getLogger(__name__)
    logger.info("SSMAT starting up")

    # High-DPI support
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    app.setApplicationName("SSMAT")
    app.setOrganizationName("SSMAT")
    app.setStyleSheet(STYLESHEET)

    # ── 1. Initialise database ─────────────────────────────────────────
    try:
        db.initialise_schema()
    except Exception as exc:
        QMessageBox.critical(
            None,
            "Database Error",
            f"Failed to initialise the database:\n\n{exc}\n\n"
            f"Database path: {db.DB_PATH}"
        )
        sys.exit(1)

    # ── 2. First-run wizard ────────────────────────────────────────────
    if db.is_first_run():
        wizard = SetupWizard()
        if wizard.exec_() != SetupWizard.Accepted:
            # User closed the wizard without completing setup
            logger.info("Setup wizard cancelled. Exiting.")
            sys.exit(0)

    # ── 3. Login / main-window loop ────────────────────────────────────
    timeout_shown = False   # whether to show the timeout banner on login

    while True:
        # Show login screen
        login_dlg = LoginDialog(timeout_message=timeout_shown)
        if login_dlg.exec_() != LoginDialog.Accepted:
            # User closed the login dialog → exit
            logger.info("Login cancelled. Exiting.")
            break

        timeout_shown = False  # reset

        # Successful login → show main window
        window = MainWindow()

        # We need a local event loop so that when the window closes we
        # return to the top of the while-loop (and re-show the login screen)
        # rather than terminating the whole process.
        from PyQt5.QtCore import QEventLoop
        loop = QEventLoop()

        # quit the local loop whenever the window is destroyed
        window.setAttribute(Qt.WA_DeleteOnClose, True)
        window.destroyed.connect(loop.quit)

        # Also quit if closeEvent fires before destroyed (belt-and-suspenders)
        _orig_close = window.closeEvent

        def _patched_close(event, _orig=_orig_close):
            _orig(event)
            # Schedule loop.quit() so it fires after the event is processed
            from PyQt5.QtCore import QTimer
            QTimer.singleShot(0, loop.quit)

        window.closeEvent = _patched_close

        window.show()
        loop.exec_()   # blocks until loop.quit() is called

        # After the window closes, check whether it was an inactivity
        # auto-logout (auth.is_logged_in() will be False in either case).
        was_auto = not auth.is_logged_in()
        if was_auto:
            timeout_shown = True
            logger.info("Auto-logout detected — returning to login screen")
        else:
            logger.info("User manually logged out — returning to login screen")

    logger.info("SSMAT shutting down")
    sys.exit(0)


# ── Entry point ────────────────────────────────────────────────────────────

if __name__ == "__main__":
    run()
