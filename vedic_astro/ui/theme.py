"""Строгая чёрная тема: графит, кость и кроваво-красный акцент."""
from __future__ import annotations

from PyQt6.QtGui import QFont, QFontDatabase

from ..engine import resource_path

# ---------- палитра ----------
BG = "#080808"
BG2 = "#0f0f10"
PANEL = "#131314"
PANEL2 = "#1a1a1c"
BORDER = "#2b2b2f"
BONE = "#e9e1cc"
BONE_DIM = "#9b9483"
ASH = "#5c5850"
BLOOD = "#a3121a"
BLOOD_HI = "#e3242e"
BLOOD_DARK = "#4a070b"

PLANET_COLORS = {
    "L": BLOOD_HI,
    0: "#e9a43a",   # Солнце
    1: "#f2ecdc",   # Луна
    2: "#e3242e",   # Марс
    3: "#8fc07c",   # Меркурий
    4: "#e8c65a",   # Юпитер
    5: "#d8a6c8",   # Венера
    6: "#8d9cb8",   # Сатурн
    7: "#a789d6",   # Раху
    8: "#b98a63",   # Кету
}

HEAD_FONT = "Russo One"


def load_fonts() -> None:
    global HEAD_FONT
    fid = QFontDatabase.addApplicationFont(resource_path("assets", "fonts", "RussoOne-Regular.ttf"))
    fams = QFontDatabase.applicationFontFamilies(fid) if fid >= 0 else []
    if fams:
        HEAD_FONT = fams[0]


def head_font(size: float, bold: bool = False) -> QFont:
    f = QFont(HEAD_FONT)
    f.setPointSizeF(size)
    f.setBold(bold)
    return f


def icon(name: str) -> str:
    return resource_path("assets", "icons", name).replace("\\", "/")


def palette():
    from PyQt6.QtGui import QColor, QPalette
    pal = QPalette()
    R = QPalette.ColorRole
    for role, col in ((R.Window, PANEL), (R.WindowText, BONE), (R.Base, BG2), (R.AlternateBase, PANEL),
                      (R.Text, BONE), (R.Button, PANEL2), (R.ButtonText, BONE), (R.Highlight, BLOOD),
                      (R.HighlightedText, "#ffffff"), (R.ToolTipBase, PANEL2), (R.ToolTipText, BONE),
                      (R.PlaceholderText, ASH), (R.Link, BLOOD_HI)):
        pal.setColor(role, QColor(col))
    return pal


def stylesheet() -> str:
    return f"""
    * {{ font-family: "Segoe UI", "Noto Sans", "DejaVu Sans", sans-serif; font-size: 10.5pt; color: {BONE}; }}
    QMainWindow, QWidget#root {{ background: {BG}; }}
    QWidget {{ background: transparent; }}
    QToolTip {{ background: {PANEL2}; color: {BONE}; border: 1px solid {BLOOD}; padding: 6px; }}
    QFrame#panel {{ background: {PANEL}; border: 1px solid {BORDER}; border-radius: 2px; }}
    QLabel#section {{ font-family: "{HEAD_FONT}"; font-size: 11.5pt; color: {BLOOD_HI}; letter-spacing: 2px; padding: 2px 0 4px 0; }}
    QLabel#hint {{ color: {BONE_DIM}; font-size: 9.5pt; }}
    QLabel#vargaTitle {{ font-family: "{HEAD_FONT}"; font-size: 15pt; color: {BONE}; }}
    QLabel#vargaDesc {{ color: {BONE_DIM}; font-size: 10pt; }}
    QLabel#bigInfo {{ font-family: "{HEAD_FONT}"; font-size: 11pt; color: {BONE}; }}

    QLineEdit, QDateEdit, QTimeEdit, QDoubleSpinBox, QSpinBox, QComboBox {{
        background: {BG2}; border: 1px solid {BORDER}; border-radius: 2px; padding: 5px 8px;
        selection-background-color: {BLOOD}; selection-color: {BONE}; min-height: 22px; }}
    QLineEdit:focus, QDateEdit:focus, QTimeEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus {{
        border: 1px solid {BLOOD_HI}; }}
    QLineEdit:disabled, QDoubleSpinBox:disabled {{ color: {ASH}; }}
    QComboBox::drop-down {{ border: none; width: 22px; }}
    QComboBox::down-arrow {{ image: url("{icon('down.svg')}"); width: 10px; height: 6px; margin-right: 8px; }}
    QComboBox QAbstractItemView {{ background: {PANEL2}; border: 1px solid {BLOOD}; selection-background-color: {BLOOD}; outline: none; }}
    QAbstractSpinBox::up-button, QAbstractSpinBox::down-button {{ width: 16px; border: none; background: {PANEL2}; }}
    QAbstractSpinBox::up-arrow {{ image: url("{icon('up.svg')}"); width: 9px; height: 5px; }}
    QAbstractSpinBox::down-arrow {{ image: url("{icon('down_small.svg')}"); width: 9px; height: 5px; }}
    QDateEdit::drop-down {{ border: none; width: 20px; }}
    QDateEdit::down-arrow {{ image: url("{icon('down.svg')}"); width: 10px; height: 6px; }}
    QCalendarWidget QWidget {{ background: {PANEL2}; alternate-background-color: {PANEL}; }}
    QCalendarWidget QToolButton {{ color: {BONE}; background: {PANEL2}; padding: 4px; }}
    QCalendarWidget QAbstractItemView:enabled {{ color: {BONE}; selection-background-color: {BLOOD}; }}

    QPushButton {{ background: {PANEL2}; border: 1px solid {BORDER}; border-radius: 2px; padding: 7px 14px;
        font-family: "{HEAD_FONT}"; font-size: 10pt; letter-spacing: 1px; }}
    QPushButton:hover {{ border-color: {BLOOD_HI}; color: #ffffff; }}
    QPushButton:pressed {{ background: {BLOOD_DARK}; }}
    QPushButton#primary {{ background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 {BLOOD_HI}, stop:1 {BLOOD});
        border: 1px solid #000; color: #fff; font-size: 12pt; padding: 11px; letter-spacing: 3px; }}
    QPushButton#primary:hover {{ background: {BLOOD_HI}; }}

    QCheckBox {{ spacing: 8px; }}
    QCheckBox::indicator {{ width: 15px; height: 15px; border: 1px solid {ASH}; background: {BG2}; }}
    QCheckBox::indicator:checked {{ background: {BLOOD_HI}; border-color: {BLOOD_HI}; }}

    QTabWidget::pane {{ border: 1px solid {BORDER}; border-top: 2px solid {BLOOD}; background: {BG}; top: -1px; }}
    QTabBar::tab {{ background: {PANEL}; color: {BONE_DIM}; border: 1px solid {BORDER}; border-bottom: none;
        padding: 9px 22px; margin-right: 3px; font-family: "{HEAD_FONT}"; font-size: 10.5pt; letter-spacing: 2px; }}
    QTabBar::tab:selected {{ background: {BLOOD}; color: #fff; border-color: {BLOOD}; }}
    QTabBar::tab:hover:!selected {{ color: {BONE}; border-color: {BLOOD}; }}

    QListWidget {{ background: {PANEL}; border: 1px solid {BORDER}; outline: none; }}
    QListWidget::item {{ padding: 6px 8px; border-bottom: 1px solid #1d1d20; }}
    QListWidget::item:selected {{ background: {BLOOD}; color: #fff; }}
    QListWidget::item:hover:!selected {{ background: {PANEL2}; }}

    QTableWidget, QTreeWidget {{ background: {PANEL}; alternate-background-color: #171719; border: 1px solid {BORDER};
        gridline-color: #232326; outline: none; }}
    QTableWidget::item, QTreeWidget::item {{ padding: 4px 6px; }}
    QTableWidget::item:selected, QTreeWidget::item:selected {{ background: {BLOOD_DARK}; color: #fff; }}
    QHeaderView::section {{ background: {BG2}; color: {BLOOD_HI}; border: none; border-right: 1px solid {BORDER};
        border-bottom: 2px solid {BLOOD}; padding: 7px 6px; font-family: "{HEAD_FONT}"; font-size: 9.5pt; letter-spacing: 1px; }}
    QTableCornerButton::section {{ background: {BG2}; border: none; }}

    QScrollBar:vertical {{ background: {BG}; width: 10px; margin: 0; }}
    QScrollBar::handle:vertical {{ background: #3a3a3f; min-height: 30px; }}
    QScrollBar::handle:vertical:hover {{ background: {BLOOD}; }}
    QScrollBar:horizontal {{ background: {BG}; height: 10px; margin: 0; }}
    QScrollBar::handle:horizontal {{ background: #3a3a3f; min-width: 30px; }}
    QScrollBar::handle:horizontal:hover {{ background: {BLOOD}; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
    QScrollBar::add-page, QScrollBar::sub-page {{ background: none; }}

    QStatusBar {{ background: {BG2}; color: {BONE_DIM}; border-top: 1px solid {BORDER}; }}
    QSplitter::handle {{ background: {BG}; }}
    QMessageBox {{ background: {PANEL}; }}
    """
