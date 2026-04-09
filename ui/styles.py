"""
styles.py  —  Cinnamon Roll theme for SSMAT
"""

CINN_DARK   = "#5C3317"
CINN_MID    = "#8B5E3C"
CINN_LIGHT  = "#B8835A"
CINN_PALE   = "#FDF3E7"
CINN_ALT    = "#F5E6D0"
BORDER      = "#D4A574"
WHITE       = "#FFFFFF"
OFF_WHITE   = "#FEF9F2"
TEXT_DARK   = "#2C1810"
TEXT_MID    = "#6B3F2A"
TEXT_LIGHT  = "#A07855"
ROSE        = "#C0717A"
ROSE_DARK   = "#9A4E57"
SAGE        = "#6B8C6B"
CARAMEL_HL  = "#E8A87C"

# Aliases so other modules that import BLUE_* still work
BLUE_DARK   = CINN_DARK
BLUE_MID    = CINN_MID
BLUE_LIGHT  = CINN_LIGHT
BLUE_PALE   = CINN_PALE
DANGER      = ROSE
DANGER_DARK = ROSE_DARK
SUCCESS     = SAGE
WARNING     = "#C8934A"

STYLESHEET = f"""
QWidget {{
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 13px;
    color: {TEXT_DARK};
    background-color: {OFF_WHITE};
}}
QMainWindow, QDialog {{
    background-color: {OFF_WHITE};
    border: 2px solid {BORDER};
}}
QLabel {{
    background: transparent;
    color: {TEXT_DARK};
}}
QLabel#section_label {{
    font-size: 15px;
    font-weight: bold;
    color: {CINN_DARK};
    padding-bottom: 4px;
    border-bottom: 2px solid {CINN_LIGHT};
}}
QLabel#error_label   {{ color: {ROSE}; font-weight: bold; }}
QLabel#success_label {{ color: {SAGE}; font-weight: bold; }}

QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox,
QDateEdit, QTimeEdit, QComboBox {{
    background-color: {WHITE};
    border: 1.5px solid {BORDER};
    border-radius: 5px;
    padding: 5px 8px;
    color: {TEXT_DARK};
    selection-background-color: {CINN_MID};
    selection-color: {WHITE};
}}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus,
QSpinBox:focus, QDoubleSpinBox:focus,
QDateEdit:focus, QTimeEdit:focus, QComboBox:focus {{
    border: 1.5px solid {CINN_MID};
    background-color: #FFF8F0;
}}
QLineEdit:disabled, QComboBox:disabled {{
    background-color: {CINN_PALE};
    color: {TEXT_LIGHT};
}}
QComboBox::drop-down {{ border: none; width: 22px; }}
QComboBox QAbstractItemView {{
    border: 1px solid {BORDER};
    selection-background-color: {CINN_PALE};
    selection-color: {TEXT_DARK};
    background: {WHITE};
}}

QPushButton {{
    background-color: {CINN_MID};
    color: {WHITE};
    border: none;
    border-radius: 6px;
    padding: 7px 18px;
    font-weight: bold;
    min-width: 80px;
}}
QPushButton:hover    {{ background-color: {CINN_LIGHT}; }}
QPushButton:pressed  {{ background-color: {CINN_DARK};  }}
QPushButton:disabled {{ background-color: #C4A882; color: #EDD9C0; }}
QPushButton#btn_danger  {{ background-color: {ROSE};      }}
QPushButton#btn_danger:hover  {{ background-color: {ROSE_DARK}; }}
QPushButton#btn_success {{ background-color: {SAGE};      }}
QPushButton#btn_secondary {{ background-color: #9E7555;  }}
QPushButton#btn_secondary:hover {{ background-color: {CINN_MID}; }}

QTableWidget, QTableView {{
    background-color: {WHITE};
    alternate-background-color: {CINN_ALT};
    gridline-color: {BORDER};
    border: 1.5px solid {BORDER};
    border-radius: 4px;
    selection-background-color: {CINN_MID};
    selection-color: {WHITE};
}}
QTableWidget::item, QTableView::item {{ padding: 5px 6px; }}
QHeaderView::section {{
    background-color: {CINN_DARK};
    color: {WHITE};
    font-weight: bold;
    padding: 7px 8px;
    border: none;
    border-right: 1px solid {CINN_MID};
}}

QTabWidget::pane {{
    border: 1.5px solid {BORDER};
    border-radius: 4px;
    background: {WHITE};
    top: -1px;
}}
QTabBar::tab {{
    background: {CINN_ALT};
    border: 1px solid {BORDER};
    border-bottom: none;
    padding: 7px 20px;
    border-top-left-radius: 5px;
    border-top-right-radius: 5px;
    color: {TEXT_MID};
    font-weight: bold;
}}
QTabBar::tab:selected {{
    background: {WHITE};
    color: {CINN_DARK};
    border-bottom: none;
}}
QTabBar::tab:hover:!selected {{ background: #EDD5B8; }}

QGroupBox {{
    border: 1.5px solid {BORDER};
    border-radius: 6px;
    margin-top: 14px;
    padding-top: 10px;
    background: {WHITE};
    font-weight: bold;
    color: {CINN_DARK};
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 4px;
}}

QScrollBar:vertical   {{ background: {CINN_PALE}; width: 10px;  border-radius: 5px; }}
QScrollBar::handle:vertical  {{ background: {CINN_LIGHT}; border-radius: 5px; min-height: 20px; }}
QScrollBar:horizontal {{ background: {CINN_PALE}; height: 10px; border-radius: 5px; }}
QScrollBar::handle:horizontal {{ background: {CINN_LIGHT}; border-radius: 5px; min-width: 20px; }}

QStatusBar {{
    background: {CINN_DARK};
    color: #F5DFC0;
    font-size: 12px;
    border-top: 1px solid {CINN_MID};
}}
QMenuBar {{
    background-color: {CINN_DARK};
    color: {WHITE};
    padding: 2px;
}}
QMenuBar::item:selected {{ background-color: {CINN_MID}; }}
QMenu {{
    background-color: {WHITE};
    border: 1px solid {BORDER};
}}
QMenu::item:selected {{
    background-color: {CINN_PALE};
    color: {TEXT_DARK};
}}
QMessageBox {{
    background-color: {OFF_WHITE};
}}
QMessageBox QLabel {{ color: {TEXT_DARK}; }}

QWidget#sidebar {{ background-color: {CINN_DARK}; }}
QLabel#sidebar_title {{
    color: {WHITE};
    font-size: 16px;
    font-weight: bold;
    padding: 8px 0px;
}}
QLabel#sidebar_user {{ color: #E8C4A0; font-size: 12px; }}
"""
