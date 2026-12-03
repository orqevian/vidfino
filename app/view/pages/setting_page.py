from __future__ import annotations

from collections.abc import Callable, Sequence
import sys

from PySide6.QtCore import Qt, QCoreApplication, QTimer, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QApplication, QHBoxLayout, QStackedLayout, QVBoxLayout, QWidget
from qfluentwidgets import (
    BodyLabel, ComboBoxSettingCard, FluentIcon, InfoBar,
    InfoBarPosition, MessageBox, PrimaryPushSettingCard, ProgressRing, PushButton, PushSettingCard,
    RangeSettingCard, SettingCard, SwitchSettingCard, ToolButton, ToolTipFilter, TitleLabel,
)

from app.view.components.scroll_area import FastScrollArea, PAGE_MARGIN

from app.config.cfg import NoticeStyle, canShowPopup, cfg
from app.i18n import toLanguageText, toLocalizedError
from app.models.task import toTaskError
from app.services.port_listener import ListenStatus
from app.config.constants import LOCAL_GUIDE_URL, WEBSITE_URL, SOURCE_REPO_URL, LICENSES_URL
from app.view.components.category_settings import CategoryRulesCard
from app.view.components.setting_card_group import (
    CollapsibleSettingCardGroup, SettingGroupNav, groupsIn, restoreGroupOrder,
)
from app.view.components.setting_cards import (
    AssociationCard, ClipboardSettingCard, HeadersPresetSettingCard, IdentitySettingCard,
    LineEditSettingCard, PercentSpinBoxSettingCard, ProxySettingCard, SpinBoxSettingCard,
    addCardWidget,
)
from app.view.components.editors import FolderPicker, addRecentFolder


class LoadingPage(QWidget):

    def __init__(
        self,
        content: QWidget,
        steps: Sequence[Callable[[], None]],
        text: str,
        parent=None,
    ):
        super().__init__(parent)
        self._content = content
        self._steps = list(steps)
        self._pendingSearchText = ""
        self._timer = QTimer(self)

        self._loadingView = QWidget(self)
        self._ring = ProgressRing(self._loadingView, useAni=False)
        self._stack = QStackedLayout(self)

        self._initWidget()
        self._initLayout(text)
        self._bind()

    def _initWidget(self) -> None:
        self._timer.setSingleShot(True)
        self._ring.setFixedSize(56, 56)
        self._ring.setStrokeWidth(4)
        self._ring.setRange(0, max(1, len(self._steps)))
        self._ring.setValue(0)

    def _initLayout(self, text: str) -> None:
        layout = QVBoxLayout(self._loadingView)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(12)
        layout.addWidget(self._ring, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(BodyLabel(text, self._loadingView), 0, Qt.AlignmentFlag.AlignHCenter)

        self._stack.setContentsMargins(0, 0, 0, 0)
        self._stack.addWidget(self._loadingView)
        self._stack.addWidget(self._content)

    def _bind(self) -> None:
        self._timer.timeout.connect(self._runNextStep)

    @property
    def searchPlaceholder(self) -> str:
        return self._content.searchPlaceholder

    def setSearchText(self, text: str) -> None:
        if self._loadingView is not None:
            self._pendingSearchText = text
            return
        self._content.setSearchText(text)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        # 在首次绘制后通过单次定时器分片构建，避免阻塞首帧且不引入 processEvents 重入
        self.startBuilding()

    def startBuilding(self) -> None:
        if self._loadingView is not None and not self._timer.isActive():
            self._timer.start(0)

    def _runNextStep(self) -> None:
        from PySide6.QtCore import QAbstractAnimation
        stack = getattr(self.window(), "stackedWidget", None)
        animation = getattr(getattr(stack, "view", None), "_ani", None)
        if animation is not None and animation.state() == QAbstractAnimation.State.Running:
            self._timer.start(8)
            return
        if not self._steps:
            self._finish()
            return
        self._steps.pop(0)()
        self._ring.setValue(self._ring.value() + 1)
        self._timer.start(8)

    def _finish(self) -> None:
        self._stack.setCurrentWidget(self._content)
        self._stack.removeWidget(self._loadingView)
        self._loadingView.deleteLater()
        self._loadingView = None
        self._ring = None
        if self._pendingSearchText:
            self._content.setSearchText(self._pendingSearchText)
            self._pendingSearchText = ""


class SettingPage(QWidget):

    def __init__(self, featureService, browserService, browserListener, aria2RpcListener, coroutineRunner, categoryService, taskService, updateService, parent=None):
        super().__init__(parent)
        self._featureService = featureService
        self._browserService = browserService
        self._browserListener = browserListener
        self._aria2RpcListener = aria2RpcListener
        self._coroutineRunner = coroutineRunner
        self._categoryService = categoryService
        self._taskService = taskService
        self._updateService = updateService

        self.scrollArea = FastScrollArea(self)
        self.container = QWidget(self.scrollArea)
        self.vBoxLayout = QVBoxLayout(self.container)
        self.vBoxLayout.addStretch(1)
        self.groupNav = SettingGroupNav(self.scrollArea, self)
        self.pageLayout = QVBoxLayout(self)
        self.hBoxLayout = QHBoxLayout()

        from app.view.pages.task_page import EmptyStatusWidget
        self.emptyStatusWidget = EmptyStatusWidget(FluentIcon.SEARCH_MIRROR, self.tr("未找到匹配的设置项"), self)
        self.emptyStatusWidget.hide()

        self._initWidget()
        self._initLayout()

    def buildSteps(self) -> list[Callable[[], None]]:
        steps: list[Callable[[], None]] = [
            self._initGeneralGroup,
            self._initNetworkGroup,
            self._initBrowserGroup,
            self._initAria2Group,
            self._initPersonalGroup,
            self._initSoftwareGroup,
            self._initAboutGroup,
        ]
        for pack in self._featureService.packs:
            if pack.config:
                steps.append(lambda p=pack: self._initPackGroup(p))
        steps.append(self._finishInit)
        return steps

    def addSettingGroup(self, group: CollapsibleSettingCardGroup) -> None:
        self.vBoxLayout.insertWidget(self.vBoxLayout.count() - 1, group)

    def _initWidget(self) -> None:
        self.setObjectName("SettingPage")
        self.scrollArea.setWidget(self.container)
        self.scrollArea.setWidgetResizable(True)
        self.scrollArea.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scrollArea.enableTransparentBackground()
        # 扣掉视口给滚动条让出的宽度，左右留白对称
        rightMargin = max(0, PAGE_MARGIN - self.scrollArea.viewportMargins().right())
        self.vBoxLayout.setContentsMargins(PAGE_MARGIN, PAGE_MARGIN, rightMargin, PAGE_MARGIN)

    def _initGeneralGroup(self) -> None:
        self.generalGroup = CollapsibleSettingCardGroup(self.tr("下载设置"), "general", self.container)
        self.downloadFolderCard = SettingCard(FluentIcon.FOLDER, self.tr("下载路径"), self.tr("文件默认保存位置"))
        self.downloadFolderPicker = FolderPicker(
            lambda: cfg.downloadFolder.defaultValue, self.tr("系统默认"), self.downloadFolderCard
        )
        self.downloadFolderPicker.setPath(cfg.downloadFolder.value)
        addCardWidget(self.downloadFolderCard, self.downloadFolderPicker)

        self.categoryRulesCard = CategoryRulesCard(self._categoryService)

        self.speedLimitationCard = SpinBoxSettingCard(
            FluentIcon.SPEED_OFF, self.tr("下载限速"),
            self.tr("当下载任务界面限速开关开启时，所有任务将根据此值进行限速"),
            suffix=" KB/s", configItem=cfg.speedLimitation,
            singleStep=512, division=1 / 1024,
        )

        self.generalGroup.addSettingCards([
            RangeSettingCard(cfg.maxTaskNum, FluentIcon.TRAIN, self.tr("最大任务数"),
                             self.tr("最多能同时进行的任务数量")),
            RangeSettingCard(cfg.preBlockNum, FluentIcon.CLOUD, self.tr("预分配线程数"),
                             self.tr("线程越多，下载越快。线程数大于 64 时，有触发反爬导致文件损坏的风险")),
            SwitchSettingCard(FluentIcon.SPEED_HIGH, self.tr("自动提速"),
                              self.tr("AI 实时检测各线程效率并自动增加线程数以提高下载速度"),
                              cfg.autoSpeedUp),
            SpinBoxSettingCard(FluentIcon.LIBRARY, self.tr("最小再分配大小"),
                               self.tr("每线程剩余量大于此值时, 有线程完成或自动提速条件满足会触发重新分配"),
                               " KB", cfg.maxReassignSize, singleStep=64),
            self.speedLimitationCard,
            SwitchSettingCard(FluentIcon.HISTORY, self.tr("保留文件修改时间"),
                              self.tr("下载完成后将文件的修改时间设为服务器提供的 Last-Modified 值"),
                              cfg.shouldPreserveLastModified),
            self.downloadFolderCard,
            SwitchSettingCard(FluentIcon.HISTORY, self.tr("记住上次使用的下载路径"),
                              self.tr("新建任务默认使用上次下载的文件夹，无记录时使用默认下载路径"),
                              cfg.shouldUseLastFolder),
            self.categoryRulesCard,
            ComboBoxSettingCard(cfg.nameConflict, FluentIcon.COPY, self.tr("同名文件"),
                                self.tr("下载目录中已有同名文件时的处理方式"),
                                texts=[self.tr("保留两者"), self.tr("覆盖"), self.tr("询问")]),
            SwitchSettingCard(FluentIcon.BROOM, self.tr("自动移除缺失的任务"),
                              self.tr("文件被删除、移走或所在磁盘未连接时，自动从列表中移除已完成的任务"),
                              cfg.shouldRemoveMissingTasks),
        ])
        self.addSettingGroup(self.generalGroup)

    def _initNetworkGroup(self) -> None:
        self.networkGroup = CollapsibleSettingCardGroup(self.tr("网络设置"), "network", self.container)
        self.clientProfileCard = IdentitySettingCard()
        self.networkGroup.addSettingCards([
            ProxySettingCard(cfg.proxyServer, featureService=self._featureService),
            SwitchSettingCard(FluentIcon.CONNECT, self.tr("使用系统 DNS"),
                              self.tr("使用操作系统的 DNS 解析，兼容 TUN、VPN 和代理等网络环境"),
                              cfg.shouldUseSystemDns),
            SwitchSettingCard(FluentIcon.DEVELOPER_TOOLS, self.tr("下载时验证 SSL 证书"),
                              self.tr("文件无法下载时，可尝试关闭该选项"),
                              cfg.shouldVerifySsl),
            self.clientProfileCard,
            HeadersPresetSettingCard(),
        ])
        self.addSettingGroup(self.networkGroup)

    def _initBrowserGroup(self) -> None:
        self.browserGroup = CollapsibleSettingCardGroup(self.tr("浏览器扩展"), "browser", self.container)
        self.browserEnableCard = SwitchSettingCard(
            FluentIcon.CONNECT, self.tr("启用浏览器扩展"),
            self.tr("接收来自浏览器的下载信息，请安装浏览器扩展后使用"),
            cfg.isBrowserExtensionEnabled,
        )

        self.localInstallCard = PrimaryPushSettingCard(
            self.tr("Open folder"), FluentIcon.DOWNLOAD,
            self.tr("Local extension"),
            self.tr("Use the bundled extension with Load unpacked"),
        )
        self.localGuideButton = PushButton(self.tr("Setup guide"), self.localInstallCard)
        addCardWidget(
            self.localInstallCard, self.localGuideButton,
            before=self.localInstallCard.button, spacing=8,
        )

        self.browserPairTokenCard = PrimaryPushSettingCard(
            self.tr("复制令牌"), FluentIcon.COPY, self.tr("配对令牌"),
            cfg.browserExtensionPairToken.value,
        )
        self.regenerateTokenButton = ToolButton(FluentIcon.SYNC, self.browserPairTokenCard)
        self.regenerateTokenButton.setToolTip(self.tr("重新生成令牌"))
        self.regenerateTokenButton.installEventFilter(ToolTipFilter(self.regenerateTokenButton))
        addCardWidget(self.browserPairTokenCard, self.regenerateTokenButton, spacing=8)

        self.browserAutoPortCard = SwitchSettingCard(
            FluentIcon.SYNC, self.tr("自动选择端口"),
            self.tr("端口冲突时自动切换至可用候选端口"),
            cfg.shouldAutoSelectBrowserPort,
        )

        self.browserPortCard = SpinBoxSettingCard(
            FluentIcon.COMMAND_PROMPT, self.tr("服务端口"),
            self.tr("浏览器扩展连接使用的端口"),
            configItem=cfg.browserExtensionPort, singleStep=1, division=1,
        )
        self.browserPortCard.setEnabled(not cfg.shouldAutoSelectBrowserPort.value)

        browserCards = [self.browserEnableCard]
        if sys.platform != "darwin":
            self.urlSchemeCard = SwitchSettingCard(
                FluentIcon.LINK, self.tr("允许浏览器扩展唤醒"),
                self.tr("浏览器扩展可通过 morrowfetch:// 协议启动桌面端"),
                cfg.isUrlSchemeRegistered,
            )
            browserCards.append(self.urlSchemeCard)
        browserCards.extend([
            SwitchSettingCard(FluentIcon.CHAT, self.tr("接管下载时进入草稿模式"),
                              self.tr("自动接管浏览器下载时先进入草稿，方便您调整下载路径和文件名"),
                              cfg.shouldDraftTakenDownload),
            self.localInstallCard,
            self.browserPairTokenCard,
            self.browserAutoPortCard,
            self.browserPortCard,
        ])
        self.browserGroup.addSettingCards(browserCards)
        self.addSettingGroup(self.browserGroup)

    def _initAria2Group(self) -> None:
        self.aria2RpcGroup = CollapsibleSettingCardGroup(self.tr("Aria2 RPC 兼容"), "aria2rpc", self.container)
        self.aria2EnableCard = SwitchSettingCard(
            FluentIcon.LINK, self.tr("启用 Aria2 RPC 兼容"), self.tr("兼容 Aria2 JSON-RPC 协议，可接收外部工具发送的下载链接"), cfg.isAria2RpcEnabled,
        )
        self.aria2RpcGroup.addSettingCards([
            self.aria2EnableCard,
            SpinBoxSettingCard(
                FluentIcon.GLOBE, self.tr("监听端口"),
                self.tr("Aria2 RPC 默认端口为 16800"),
                configItem=cfg.aria2RpcPort, singleStep=1, division=1,
            ),
            LineEditSettingCard(
                FluentIcon.FINGERPRINT, self.tr("令牌"),
                self.tr("若设置，客户端需传入 token 才可创建任务"),
                configItem=cfg.aria2RpcToken,
                placeholder=self.tr("可选"),
                isPassword=True,
            ),
            SwitchSettingCard(
                FluentIcon.VPN, self.tr("模拟浏览器指纹"),
                self.tr("为通过 Aria2 RPC 接收的任务附加浏览器 TLS 指纹与请求头"),
                cfg.aria2RpcEmulateFingerprint,
            ),
        ])
        self.addSettingGroup(self.aria2RpcGroup)

    def _initPersonalGroup(self) -> None:
        self.personalGroup = CollapsibleSettingCardGroup(self.tr("个性化"), "personalization", self.container)
        self.zoomCard = PercentSpinBoxSettingCard(
            FluentIcon.ZOOM, self.tr("界面缩放"),
            self.tr("改变应用程序界面的缩放比例, 0% 为自动"),
            configItem=cfg.dpiScale,
        )

        personalCards = [
            ComboBoxSettingCard(cfg.themeMode, FluentIcon.BRUSH, self.tr("应用主题"),
                                self.tr("更改应用程序的外观"),
                                texts=[self.tr("浅色"), self.tr("深色"), self.tr("跟随系统设置")]),
        ]
        if sys.platform == "win32":
            personalCards.append(
                ComboBoxSettingCard(cfg.backgroundEffect, FluentIcon.TRANSPARENT,
                                    self.tr("窗口背景透明材质"),
                                    self.tr("设置窗口背景透明效果和透明材质"),
                                    texts=["Acrylic", "Mica", "MicaAlt", "Aero", "None"]),
            )
        elif sys.platform == "darwin":
            personalCards.append(
                ComboBoxSettingCard(cfg.backgroundEffect, FluentIcon.TRANSPARENT,
                                    self.tr("窗口背景透明材质"),
                                    self.tr("设置窗口背景透明效果和透明材质"),
                                    texts=["Acrylic", "None"]),
            )
        personalCards.append(self.zoomCard)
        if sys.platform == "darwin":
            self.showDockIconCard = SwitchSettingCard(
                FluentIcon.APPLICATION, self.tr("在 Dock 栏中显示程序"),
                self.tr("关闭后可通过菜单栏图标继续使用程序"),
                cfg.shouldShowDockIcon,
            )
            self.showDockSpeedCard = SwitchSettingCard(
                FluentIcon.SPEED_HIGH, self.tr("在 Dock 图标上显示实时速度"),
                self.tr("下载时在程序坞图标上叠加当前速度"),
                cfg.shouldShowDockSpeed,
            )
            self.showDockSpeedCard.setEnabled(cfg.shouldShowDockIcon.value)
            personalCards.extend([
                self.showDockIconCard,
                self.showDockSpeedCard,
                SwitchSettingCard(FluentIcon.SPEED_HIGH, self.tr("在菜单栏显示实时速度"),
                                  self.tr("下载时在菜单栏图标旁显示当前速度"),
                                  cfg.shouldShowMenuBarSpeed),
            ])
        personalCards.append(
            ComboBoxSettingCard(cfg.language, FluentIcon.LANGUAGE, self.tr("语言"),
                                self.tr("设置界面的首选语言"),
                                texts=[self.tr("使用系统设置"), *map(toLanguageText, cfg.language.options[1:])]),
        )
        self.personalGroup.addSettingCards(personalCards)
        self.addSettingGroup(self.personalGroup)

    def _initSoftwareGroup(self) -> None:
        self.softwareGroup = CollapsibleSettingCardGroup(self.tr("应用"), "software", self.container)
        self.autoRunCard = SwitchSettingCard(
            FluentIcon.VPN, self.tr("开机启动"),
            self.tr("在系统启动时静默运行 VidFino"),
            cfg.shouldRunAtLogin,
        )
        from app.config.paths import APP_DATA_DIR, isPortable
        if isPortable():
            self.migrateCard = PushSettingCard(
                self.tr("切换到用户模式"), FluentIcon.SYNC,
                self.tr("数据存储模式"),
                self.tr("当前为 Portable 模式，数据保存在程序旁: {0}").format(APP_DATA_DIR),
            )
        else:
            self.migrateCard = PushSettingCard(
                self.tr("切换到 Portable 模式"), FluentIcon.SYNC,
                self.tr("数据存储模式"),
                self.tr("当前为用户模式，数据保存在: {0}").format(APP_DATA_DIR),
            )

        self.taskPopupCard = ComboBoxSettingCard(
            cfg.taskPopupPlace, FluentIcon.SPEED_HIGH, self.tr("新建任务的下载进度"),
            self.tr("选择新建任务下载进度的显示方式"),
            texts=[self.tr("不显示"), self.tr("通过弹窗显示"), self.tr("显示于任务栏")],
        )
        self.taskPopupCard.setEnabled(cfg.noticeStyle.value == NoticeStyle.POPUP)

        self.commandLineToolCard = PushSettingCard(
            "", FluentIcon.COMMAND_PROMPT, self.tr("命令行工具"),
            self.tr("安装后可在终端中使用 ghd 命令添加和管理任务"),
        )
        self._refreshCommandLineToolCard()

        softwareCards = [
            self.autoRunCard,
            ComboBoxSettingCard(
                cfg.closeMode, FluentIcon.POWER_BUTTON,
                self.tr("关闭主窗口时"),
                self.tr("设置关闭主窗口后程序继续在后台运行还是退出"),
                texts=[self.tr("关闭时询问"), self.tr("继续在后台运行"), self.tr("退出程序")],
            ),
            ComboBoxSettingCard(
                cfg.noticeStyle, FluentIcon.RINGER, self.tr("通知方式"),
                self.tr("下载完成、磁盘空间不足等提示的显示方式"),
                texts=[{NoticeStyle.POPUP: self.tr("弹窗"), NoticeStyle.SYSTEM: self.tr("系统通知"),
                        NoticeStyle.OFF: self.tr("关闭")}[style] for style in cfg.noticeStyle.options],
            ),
            SwitchSettingCard(FluentIcon.VOLUME, self.tr("通知提示音"),
                              self.tr("下载完成时播放提示音"), cfg.isNoticeSoundEnabled),
            *([self.taskPopupCard] if NoticeStyle.POPUP in cfg.noticeStyle.options else []),
            ClipboardSettingCard(self._featureService.packs),
        ]
        if canShowPopup():
            self.clipboardAskCard = SwitchSettingCard(
                FluentIcon.CHAT, self.tr("复制链接后先询问"),
                self.tr("主窗口关闭或最小化时，开启则先弹出窗口询问是否下载，关闭则直接打开主窗口。"),
                cfg.isClipboardRequestEnabled,
            )
            self.clipboardAskCard.setEnabled(cfg.isClipboardListenerEnabled.value)
            softwareCards.append(self.clipboardAskCard)
        if sys.platform != "darwin":
            self.associationCard = AssociationCard(self._featureService.packs)
            softwareCards.append(self.associationCard)
        softwareCards.extend([
            self.commandLineToolCard,
            self.migrateCard,
        ])
        self.softwareGroup.addSettingCards(softwareCards)
        self.addSettingGroup(self.softwareGroup)

    def _initAboutGroup(self) -> None:
        from app.config.constants import MORROW_VERSION
        self.aboutGroup = CollapsibleSettingCardGroup(self.tr("About"), "about", self.container)
        self.feedbackCard = PrimaryPushSettingCard(
            self.tr("Visit website"), FluentIcon.GLOBE, "vidfino.com",
            self.tr("Video tools, setup guides and downloads from VidFino."),
        )
        self.openLogButton = PushButton(self.tr("Open logs"), self.feedbackCard)
        addCardWidget(self.feedbackCard, self.openLogButton, spacing=8)
        self.packInfoCard = PrimaryPushSettingCard(
            self.tr("View details"), FluentIcon.IOT, self.tr("Feature packs"), self.tr("Installed feature packs"),
        )
        self.aboutCard = PrimaryPushSettingCard(
            self.tr("About"), FluentIcon.INFO, "VidFino " + MORROW_VERSION,
            "vidfino.com",
        )
        self.sourceCard = PrimaryPushSettingCard(
            self.tr("View source"), FluentIcon.CODE, self.tr("Source code"), "github.com/orqevian/vidfino",
        )
        self.licenseCard = PrimaryPushSettingCard(
            self.tr("View licenses"), FluentIcon.INFO, self.tr("Open-source licenses"),
            "© 2023–2026 XiaoYouChR and contributors · GPL-3.0",
        )
        self.aboutGroup.addSettingCards([self.aboutCard, self.sourceCard, self.feedbackCard, self.licenseCard, self.packInfoCard])
        self.addSettingGroup(self.aboutGroup)

    def _initPackGroup(self, pack) -> None:
        for group in pack.config.settingGroups(self.container):
            self.addSettingGroup(group)

    def _initLayout(self) -> None:
        self.pageLayout.setContentsMargins(0, 0, 0, 0)
        self.pageLayout.setSpacing(0)
        header = QWidget(self)
        headerLayout = QVBoxLayout(header)
        headerLayout.setContentsMargins(24, 24, 24, 12)
        headerLayout.setSpacing(4)
        headerLayout.addWidget(TitleLabel(self.tr("Settings"), header))
        hint = BodyLabel(self.tr("Make VidFino work for you."), header)
        hint.setTextColor("#656B73", "#A6ADB5")
        headerLayout.addWidget(hint)
        self.pageLayout.addWidget(header)
        self.pageLayout.addLayout(self.hBoxLayout, 1)
        self.hBoxLayout.setContentsMargins(0, 0, 0, 0)
        self.hBoxLayout.setSpacing(0)
        self.hBoxLayout.addWidget(self.groupNav)
        self.hBoxLayout.addWidget(self.scrollArea, 1)

    def _finishInit(self) -> None:
        self._bind()
        self._refreshBrowserStatus()
        self._refreshAria2Status()
        restoreGroupOrder(self.vBoxLayout, self.aboutGroup.objectName())
        self.groupNav.refresh()

    def _bind(self) -> None:
        cfg.appRestartSig.connect(self._showRestartTooltip)
        cfg.browserExtensionPairToken.valueChanged.connect(self._refreshPairTokenCard)
        cfg.shouldAutoSelectBrowserPort.valueChanged.connect(self._onAutoSelectPortChanged)
        self._browserService.connectionChanged.connect(self._refreshBrowserStatus, owner=self)
        self._browserListener.stateChanged.connect(self._refreshBrowserStatus, owner=self)
        self._aria2RpcListener.stateChanged.connect(self._refreshAria2Status, owner=self)
        if sys.platform == "darwin":
            cfg.shouldShowDockIcon.valueChanged.connect(self.showDockSpeedCard.setEnabled)
        cfg.noticeStyle.valueChanged.connect(self._onNoticeStyleChanged)
        if canShowPopup():
            cfg.isClipboardListenerEnabled.valueChanged.connect(self.clipboardAskCard.setEnabled)

        self.downloadFolderPicker.pathChanged.connect(self._onDownloadFolderChanged)
        cfg.downloadFolder.valueChanged.connect(self.downloadFolderPicker.setPath)

        self.browserPairTokenCard.clicked.connect(self._onCopyTokenClicked)
        self.regenerateTokenButton.clicked.connect(self._onRegenerateTokenClicked)
        self.localInstallCard.clicked.connect(self._onLocalInstallClicked)
        self.localGuideButton.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(LOCAL_GUIDE_URL)))
        if sys.platform != "darwin":
            self.urlSchemeCard.checkedChanged.connect(self._onUrlSchemeChanged)
        self.autoRunCard.checkedChanged.connect(self._onRunAtLoginChanged)
        self.commandLineToolCard.clicked.connect(self._onCommandLineToolClicked)
        self.packInfoCard.clicked.connect(self._onPackInfoClicked)
        self.aboutCard.clicked.connect(self._onAboutCardClicked)
        self.feedbackCard.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(WEBSITE_URL)))
        self.sourceCard.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(SOURCE_REPO_URL)))
        self.licenseCard.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(LICENSES_URL)))
        self.openLogButton.clicked.connect(self._onOpenLogClicked)
        self.migrateCard.clicked.connect(self._onMigrateClicked)

    def _onNoticeStyleChanged(self, _value=None) -> None:
        self.taskPopupCard.setEnabled(cfg.noticeStyle.value == NoticeStyle.POPUP)

    def _onAutoSelectPortChanged(self, isAuto: bool) -> None:
        self.browserPortCard.setEnabled(not isAuto)

    def _onDownloadFolderChanged(self, path: str) -> None:
        cfg.set(cfg.downloadFolder, path)
        addRecentFolder(cfg.downloadFolder.value)

    def _showRestartTooltip(self) -> None:
        InfoBar.success(self.tr("已配置"), self.tr("重启软件后生效"), duration=1500, parent=self)

    def _refreshPairTokenCard(self) -> None:
        self.browserPairTokenCard.setContent(cfg.browserExtensionPairToken.value)

    def _onCopyTokenClicked(self) -> None:
        token = cfg.browserExtensionPairToken.value
        QApplication.clipboard().setText(token)
        InfoBar.success(self.tr("已复制配对令牌"), token,
                        duration=2000, position=InfoBarPosition.BOTTOM_RIGHT, parent=self.window())

    def _onRegenerateTokenClicked(self) -> None:
        token = self._browserService.regenerateToken()
        QApplication.clipboard().setText(token)
        InfoBar.success(self.tr("已重新生成配对令牌"), self.tr("新令牌已复制到剪贴板"),
                        duration=2000, position=InfoBarPosition.BOTTOM_RIGHT, parent=self.window())

    def _onLocalInstallClicked(self) -> None:
        cfg.set(cfg.isBrowserExtensionEnabled, True)
        self._coroutineRunner.submit(
            self._browserService.install(),
            done=self._onExtensionExtractDone,
            failed=self._onExtensionExtractFailed,
        )

    def _onExtensionExtractDone(self, path) -> None:
        from app.view.dialogs.extension_install import ExtensionInstallDialog
        ExtensionInstallDialog(path, self.window()).exec()

    def _onExtensionExtractFailed(self, error) -> None:
        InfoBar.error(self.tr("解包失败"), toLocalizedError(toTaskError(error)),
                      duration=3000, position=InfoBarPosition.BOTTOM_RIGHT, parent=self.window())

    def _refreshBrowserStatus(self, *_) -> None:
        state = self._browserListener.state
        installType, version = self._browserService.connectionSummary
        if state.status == ListenStatus.OFF:
            text = self.tr("接收来自浏览器的下载信息，请安装浏览器扩展后使用")
        elif state.status == ListenStatus.FAILED:
            text = toLocalizedError(state.error)
        elif not installType:
            text = self.tr("未连接")
        else:
            text = self.tr("Extension v{} connected").format(version)
        self.browserEnableCard.setContent(text)

    def _refreshAria2Status(self, *_) -> None:
        state = self._aria2RpcListener.state
        if state.status == ListenStatus.OFF:
            text = self.tr("兼容 Aria2 JSON-RPC 协议，可接收外部工具发送的下载链接")
        elif state.status == ListenStatus.FAILED:
            text = toLocalizedError(state.error)
        else:
            text = self.tr("正在端口 {} 上监听").format(state.port)
        self.aria2EnableCard.setContent(text)

    def _onUrlSchemeChanged(self, enabled: bool) -> None:
        from app.platform.file_association import registerUrlScheme, unregisterUrlScheme
        if enabled:
            registerUrlScheme()
        else:
            unregisterUrlScheme()

    def _onRunAtLoginChanged(self, enabled: bool) -> None:
        from app.platform.run_at_login import setRunAtLogin
        setRunAtLogin(enabled)

    def _refreshCommandLineToolCard(self) -> None:
        from app.platform import cli_install
        self.commandLineToolCard.button.setEnabled(True)
        self.commandLineToolCard.button.setText(
            self.tr("卸载") if cli_install.isInstalled() else self.tr("安装"))

    def _onCommandLineToolClicked(self) -> None:
        from app.platform import cli_install
        work = cli_install.delete() if cli_install.isInstalled() else cli_install.install()
        self.commandLineToolCard.button.setEnabled(False)
        self._coroutineRunner.submit(work, done=self._onCommandLineToolDone, failed=self._onCommandLineToolFailed)

    def _onCommandLineToolDone(self, _) -> None:
        from app.platform import cli_install
        self._refreshCommandLineToolCard()
        if not cli_install.isInstalled():
            InfoBar.success(self.tr("已卸载命令行工具"), "", duration=2000,
                            position=InfoBarPosition.BOTTOM_RIGHT, parent=self.window())
            return
        content = self.tr("新打开的终端即可使用 ghd")
        if sys.platform == "linux":
            content = self.tr("新打开的终端即可使用 ghd；若提示找不到命令，请将 ~/.local/bin 添加到 PATH")
        InfoBar.success(self.tr("已安装命令行工具"), content, duration=5000,
                        position=InfoBarPosition.BOTTOM_RIGHT, parent=self.window())

    def _onCommandLineToolFailed(self, error) -> None:
        from app.platform import cli_install
        self._refreshCommandLineToolCard()
        title = self.tr("卸载命令行工具失败") if cli_install.isInstalled() else self.tr("安装命令行工具失败")
        InfoBar.error(title, toLocalizedError(toTaskError(error)),
                      duration=5000, position=InfoBarPosition.BOTTOM_RIGHT, parent=self.window())

    def _onMigrateClicked(self) -> None:
        from app.config.paths import isPortable, migrate, PORTABLE_DIR, USER_DATA_DIR

        target = USER_DATA_DIR if isPortable() else PORTABLE_DIR
        mode = self.tr("用户模式") if isPortable() else self.tr("Portable 模式")
        dialog = MessageBox(
            self.tr("切换数据存储模式"),
            self.tr("确定要切换到{0}吗？\n\n数据将被复制到新位置，程序随后退出。请手动重新打开。").format(mode),
            self.window(),
        )
        isConfirmed = dialog.exec()
        dialog.deleteLater()
        if not isConfirmed:
            return

        QApplication.instance().aboutToQuit.connect(lambda: migrate(target))
        QApplication.instance().quit()

    def _onPackInfoClicked(self) -> None:
        from app.view.dialogs.pack_info import PackInfoDialog
        dialog = PackInfoDialog(self._featureService.packs, self._updateService, self.window())
        dialog.exec()
        dialog.deleteLater()

    def _onAboutCardClicked(self) -> None:
        from app.config.constants import MORROW_VERSION
        InfoBar.info(
            f"VidFino {MORROW_VERSION}",
            self.tr("No automatic updates. Connections are made for downloads or source sign-in you request.") + "\n" + WEBSITE_URL,
            duration=5000, position=InfoBarPosition.BOTTOM_RIGHT, parent=self.window(),
        )

    def _onOpenLogClicked(self) -> None:
        from app.config.paths import APP_DATA_DIR
        from app.platform.desktop import revealInFolder
        revealInFolder(f"{APP_DATA_DIR}/MorrowFetch.log")

    @property
    def searchPlaceholder(self) -> str:
        return self.tr("搜索设置")

    def setSearchText(self, text: str) -> None:
        hasMatch = False
        for group in groupsIn(self.vBoxLayout):
            group.setSearchText(text)
            hasMatch = hasMatch or not group.isHidden()

        self.emptyStatusWidget.setVisible(not hasMatch)
        if not hasMatch:
            self.emptyStatusWidget.adjustSize()
            self._refreshEmptyWidgetGeometry()
        self.groupNav.refresh()

    def _refreshEmptyWidgetGeometry(self) -> None:
        navWidth = self.groupNav.width()
        self.emptyStatusWidget.move(
            navWidth + (self.width() - navWidth - self.emptyStatusWidget.width()) // 2,
            (self.height() - self.emptyStatusWidget.height()) // 2,
        )

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self.emptyStatusWidget.isVisible():
            self._refreshEmptyWidgetGeometry()

    def showEvent(self, event) -> None:
        restoreGroupOrder(self.vBoxLayout, self.aboutGroup.objectName())
        self.groupNav.refresh()
        super().showEvent(event)


def createSettingPage(
    featureService, browserService, browserListener, aria2RpcListener,
    coroutineRunner, categoryService, taskService, updateService, parent=None,
) -> QWidget:
    page = SettingPage(
        featureService, browserService, browserListener, aria2RpcListener,
        coroutineRunner, categoryService, taskService, updateService,
    )
    return LoadingPage(
        page, page.buildSteps(),
        QCoreApplication.translate("SettingPage", "Loading settings..."), parent=parent,
    )
