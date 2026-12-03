"""Flat, neutral surfaces shared with the browser extension."""
from PySide6.QtGui import QColor
from qfluentwidgets import setCustomStyleSheet


def applyWindowTheme(window) -> None:
    window._lightBackgroundColor = QColor("#F1F3F4")
    window._darkBackgroundColor = QColor("#202124")
    for widget, selector in ((window, "MainWindow"), (window.stackedWidget, "StackedWidget")):
        light = f"{selector} {{ background-color: #F8F9FA; border: none; border-radius: 14px; }}"
        dark = f"{selector} {{ background-color: #202124; border: none; border-radius: 14px; }}"
        if widget is window:
            light = "MainWindow { background-color: #F1F3F4; }"
            dark = "MainWindow { background-color: #202124; }"
        setCustomStyleSheet(widget, light, dark)
    setCustomStyleSheet(window.titleBar.iconLabel,
                        "QLabel { background: transparent; border: none; }",
                        "QLabel { background: #F1F3F4; border-radius: 6px; }")
    window.setBackgroundColor(window._normalBackgroundColor())


def applyPrimaryButton(button) -> None:
    style = """
        PrimaryPushButton { background-color: #0F766E; color: white;
            border: none; border-radius: 10px; padding: 0 16px; }
        PrimaryPushButton[hasIcon=true] { padding-left: 36px; }
        PrimaryPushButton:hover { background-color: #0B5D57; }
        PrimaryPushButton:pressed { background-color: #094A45; }
        PrimaryPushButton:disabled { background-color: #6B7D7A; }
    """
    setCustomStyleSheet(button, style, style)
