from pathlib import Path

ICONS=(Path(__file__).resolve().parent/'assets'/'ui').as_posix()

THEMES = [
    ("Теңіз", "#355F72", "#E4EEF0"),
    ("Көк", "#286BA0", "#E3F1FF"),
    ("Күлгін", "#6B55C4", "#EFE9FC"),
    ("Терракота", "#A44E31", "#FBE9DF"),
]


def stylesheet(actor=None):
    actor = actor or {}
    child = actor.get("mode") == "child"
    accent, pale = ("#6B55C4", "#EFE9FC") if child else THEMES[actor.get("theme", 0)][1:]
    size = 24 if child else actor.get("font_size", 18)
    radius = 24 if child else 18
    bg, ink, border = ("#FFF7F0", "#302744", "#E5DBEB") if child else ("#FFF9F2", "#263F43", "#E0E5DA")
    return f"""
    QWidget {{ background: {bg}; color: {ink}; font-family: 'Segoe UI'; font-size: {size}px; }}
    QLabel {{ background: transparent; }}
    QLabel#title {{ font-size: {36 if child else 30}px; font-weight: 700; }}
    QLabel#hero {{ font-size: {64 if child else 48}px; font-weight: 700; }}
    QLabel#brand {{ font-size: 30px; font-weight: 700; color: {accent}; }}
    QLabel#muted {{ color: #606780; }}
    QLabel#eyebrow {{ color: {accent}; font-size: {max(14,size-2)}px; font-weight: 700; }}
    QLabel#sceneTitle {{ font-size: {max(34,size+12)}px; font-weight: 700; }}
    QFrame#journeyCard {{ background: #EBEDFF; border: 1px solid #DBE0FF; border-radius: 28px; }}
    QFrame#dialogueCard {{ background: #FFFFFF; border: 1px solid #E1E4F2; border-radius: 28px; }}
    QFrame#journeyCard QWidget, QFrame#dialogueCard QWidget, QFrame#card QWidget {{ background: transparent; }}
    QFrame#journeyCard QPushButton#primary, QFrame#dialogueCard QPushButton#primary {{ background: {accent}; }}
    QPushButton#primary {{ min-height: 36px; }}
    QPushButton#accountMenu {{ border: 1px solid {border}; background: white; }}
    QMenu {{ background: white; border: 1px solid {border}; padding: 8px; }}
    QMenu::item {{ padding: 10px 20px; border-radius: 8px; }}
    QMenu::item:selected {{ background: {pale}; }}
    QLabel#banner {{ background: {pale}; color: {ink}; border-radius: 12px; padding: 10px 16px; }}
    QFrame#card, QWidget#card {{ background: #FFFFFF; border: 1px solid {border}; border-radius: {radius}px; }}
    QWidget#sidebar {{ background: #EFF1ED; border: 1px solid #E1E5DE; border-radius: 20px; }}
    QPushButton {{ background: white; border: 2px solid {border}; border-radius: {radius}px;
        padding: {12 if child else 8}px 16px; font-weight: 600; min-height: {32 if child else 26}px; }}
    QPushButton:hover {{ border-color: {accent}; background: {pale}; }}
    QPushButton:pressed {{ background: {pale}; }}
    QPushButton:focus {{ border: 2px solid {accent}; }}
    QPushButton:disabled {{ color: #707D8C; background: #EDF1F5; border-color: {border}; }}
    QPushButton#primary {{ background: {accent}; color: white; border-color: {accent}; }}
    QPushButton#primary:hover {{ background: {accent}; border-color: {ink}; }}
    QPushButton#primary:disabled {{ background: #DFE6EB; color: #657487; border-color: #DFE6EB; }}
    QPushButton#nav {{ padding:8px 14px; min-height:24px; text-align: left; border: 2px solid transparent; background: transparent; }}
    QPushButton#nav:hover, QPushButton#nav:checked {{ background: {pale}; color: {accent}; }}
    QPushButton#nav:focus {{ border-color: {accent}; }}
    QLineEdit, QComboBox, QSpinBox, QTextEdit {{ background: white; padding: 9px;
        border: 1px solid #CFD8CF; border-radius: 14px; min-height: 28px; }}
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QTextEdit:focus {{ border-color: {accent}; }}
    QComboBox QAbstractItemView {{ background: white; selection-background-color: {pale}; color: {ink}; }}
    QComboBox::drop-down {{ border: 0; width: 26px; background: transparent; }}
    QComboBox::down-arrow, QSpinBox::down-arrow {{ image: url("{ICONS}/chevron-down.svg"); width: 16px; height: 16px; }}
    QSpinBox::up-arrow {{ image: url("{ICONS}/chevron-up.svg"); width: 16px; height: 16px; }}
    QSpinBox::up-button, QSpinBox::down-button {{ border: 0; width: 24px; background: transparent; }}
    QTableWidget {{ background: white; border: 1px solid {border}; border-radius: 12px;
        gridline-color: {border}; selection-background-color: {pale}; selection-color: {ink}; }}
    QHeaderView::section {{ background: {pale}; padding: 10px; border: 0; color: {ink}; }}
    QScrollArea {{ border: 0; background: transparent; }}
    QScrollBar:vertical {{ background: {bg}; width: 12px; border-radius: 6px; }}
    QScrollBar::handle:vertical {{ background: #BAC8D4; min-height: 36px; border-radius: 6px; }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
    QProgressBar {{ background: {pale}; border: 0; border-radius: 7px; text-align: center; min-height: {22 if child else 12}px; }}
    QProgressBar::chunk {{ background: {accent}; border-radius: 7px; }}

    QFrame#surface, QFrame#softCard, QFrame#emptyCard {{ background: white; border: 1px solid {border}; border-radius: 24px; }}
    QFrame#tintCard {{ background: {pale}; border: 1px solid #DEE5E7; border-radius: 24px; }}
    QFrame#apricotCard {{ background: #FFF0DD; border: 1px solid #F4E4CC; border-radius: 24px; }}
    QFrame#surface QWidget, QFrame#softCard QWidget, QFrame#emptyCard QWidget, QFrame#tintCard QWidget, QFrame#apricotCard QWidget {{ background: transparent; }}
    QFrame#surface QLineEdit, QFrame#surface QComboBox, QFrame#surface QSpinBox, QFrame#surface QTextEdit {{ background: white; }}
    QLabel#sectionTitle {{ font-size: {max(24,size+4)}px; font-weight: 700; color: {ink}; }}
    QLabel#metric {{ font-size: {max(34,size+14)}px; font-weight: 700; color: {accent}; }}
    QLabel#stateNotice {{ background: #EFF3E8; color: {ink}; border: 1px solid #DCE5D3; border-radius: 16px; padding: 12px; }}
    QLabel#stateNotice[state="warning"] {{ background: #FFF0DC; color: #744D29; border-color: #F3DDBD; }}
    QLabel#stateNotice[state="success"] {{ background: #E9F1E4; color: #3C6445; border-color: #D3E5C9; }}
    QTabWidget::pane {{ background: transparent; border: 0; padding-top: 18px; }}
    QTabBar::tab {{ background: #EDF0E6; color: #536958; border: 1px solid transparent; border-radius: 14px; padding: 12px 18px; margin-right: 8px; font-weight: 600; }}
    QTabBar::tab:selected {{ background: {accent}; color: white; }}
    QTabBar::tab:focus {{ border-color: {ink}; }}
    QPushButton#soundChip {{ background: white; color: {accent}; min-height: 38px; font-size: 26px; }}
    QPushButton#soundChip:checked {{ background: {accent}; color: white; border-color: {accent}; }}
    QTableWidget {{ alternate-background-color: #F4F6ED; padding: 8px; }}
    QTableWidget::item {{ padding: 10px 6px; border-bottom: 1px solid #EDEAF3; }}
    QTableWidget::item:selected {{ background: {pale}; color: {ink}; }}
    QCheckBox {{ spacing: 12px; padding: 6px 0; }}
    QCheckBox::indicator {{ width: 22px; height: 22px; border: 2px solid #BCC1D6; border-radius: 7px; background: white; }}
    QCheckBox::indicator:checked {{ background: {accent}; border-color: {accent}; image: url("{ICONS}/check.svg"); }}
    QSlider::groove:horizontal {{ background: #DDE1F4; height: 8px; border-radius: 4px; }}
    QSlider::sub-page:horizontal {{ background: {accent}; border-radius: 4px; }}
    QSlider::handle:horizontal {{ background: white; border: 2px solid {accent}; width: 24px; margin: -9px 0; border-radius: 12px; }}
    QDialog#designedDialog {{ background: {bg}; }}
    QWidget QPushButton#primary {{ background: {accent}; color: white; }}
    QWidget QPushButton#primary:disabled {{ background: #DFE6EB; color: #657487; }}
    """
