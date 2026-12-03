from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from qfluentwidgets import BodyLabel, MessageBoxBase, SubtitleLabel

from app.platform.desktop import revealInFolder


class ExtensionInstallDialog(MessageBoxBase):
    def __init__(self, path: Path, parent=None):
        super().__init__(parent)
        self._path = path
        self._initWidget()
        self._initLayout()
        self._bind()

    def _initWidget(self) -> None:
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.widget.setMinimumWidth(580)
        self.titleLabel = SubtitleLabel(self.tr("VidFino browser extension"), self)
        self.pathLabel = BodyLabel(str(self._path), self)
        self.pathLabel.setWordWrap(True)
        self.pathLabel.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.stepsLabel = BodyLabel(
            self.tr("1. Open your browser extension settings.\n\n2. Enable Developer mode.\n\n3. Choose Load unpacked and select the folder above.\n\n4. Open the extension, click Pair app and approve in VidFino."),
            self,
        )
        self.stepsLabel.setWordWrap(True)
        self.yesButton.setText(self.tr("Open extension folder"))
        self.cancelButton.setText(self.tr("Close"))

    def _initLayout(self) -> None:
        self.viewLayout.setSpacing(20)
        self.viewLayout.addWidget(self.titleLabel)
        self.viewLayout.addWidget(self.pathLabel)
        self.viewLayout.addWidget(self.stepsLabel)

    def _bind(self) -> None:
        self.yesButton.clicked.disconnect()
        self.yesButton.clicked.connect(self._onOpenFolder)

    def _onOpenFolder(self) -> None:
        revealInFolder(str(self._path))
