from collections.abc import Callable
from qfluentwidgets import DropDownPushButton, RoundMenu


class DeferredMenuButton(DropDownPushButton):
    """Construct optional menus only when the user opens them."""
    def __init__(self, text: str, buildMenu: Callable[[], RoundMenu], parent=None):
        super().__init__(parent=parent)
        self.setText(text)
        self._buildMenu = buildMenu

    def _showMenu(self):
        if self.menu() is None:
            self.setMenu(self._buildMenu())
        super()._showMenu()
