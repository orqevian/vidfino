from PySide6.QtCore import Qt
from qfluentwidgets import RoundMenu

from app.view.components.option_cards import ClientProfileCard


def test_profile_choice_still_updates_options_when_menu_is_built_on_click(qtbot, monkeypatch):
    card = ClientProfileCard(initial="chrome", initialUserAgent="custom-agent")
    qtbot.addWidget(card)
    card.show()
    assert card.button.menu() is None
    assert card.options() == {"clientProfile": "chrome", "userAgent": "custom-agent"}
    monkeypatch.setattr(RoundMenu, "exec", lambda *args, **kwargs: None)

    qtbot.mouseClick(card.button, Qt.MouseButton.LeftButton)
    menu = card.button.menu()
    assert menu is not None
    menu.actions()[1].trigger()  # Raw request profile; clears the previous custom UA.
    assert card.options() == {"clientProfile": "raw"}
    qtbot.mouseClick(card.button, Qt.MouseButton.LeftButton)
    assert card.button.menu() is menu
