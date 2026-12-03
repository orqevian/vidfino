"""Exercise actual source UI, observe HTTP requests and verify a local download."""
from __future__ import annotations

import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import json
import os
from pathlib import Path
import sys
import threading
import time
import psutil
import socket

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
EVIDENCE = ROOT / "verification"
EVIDENCE.mkdir(exist_ok=True)
import app.config.paths as paths
paths.APP_DATA_DIR = EVIDENCE / f"source-profile-{int(time.time())}"
paths.PORTABLE_DIR = paths.APP_DATA_DIR
paths.APP_DATA_DIR.mkdir(exist_ok=True)
sys.argv = [str(ROOT / "Morrow-Fetch.py")]
spec = importlib.util.spec_from_file_location("morrow_entry", sys.argv[0])
entry = importlib.util.module_from_spec(spec)
spec.loader.exec_module(entry)
entry.setupEnvironment()

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from app.platform.application import Application
from app.platform import instance
from app.config.cfg import cfg
import app.client as client
import app.startup as startup

requests = []
errors = []
connections = set()
toastTexts = []
loadingTexts = []
localExtensionChecks = {}
performanceChecks = {}
phase = "idle"
originalClient = client.Client


class ObservedClient:
    def __init__(self, **kwargs):
        self.inner = originalClient(**kwargs)

    def __getattr__(self, key):
        value = getattr(self.inner, key)
        if key in {"get", "post", "head", "request", "put", "delete", "patch"}:
            def call(*args, **kwargs):
                url = str(kwargs.get("url", args[0] if args else ""))
                requests.append({"phase": phase, "method": key, "url": url})
                return value(*args, **kwargs)
            return call
        return value


client.Client = ObservedClient
engines = []
originalCreate = startup.createEngine


def createEngine(application):
    engine = originalCreate(application)
    engines.append(engine)
    return engine


startup.createEngine = createEngine
application = Application(sys.argv)
cfg.set(cfg.isBrowserExtensionEnabled, False)
with socket.socket() as probeSocket:
    probeSocket.bind(("127.0.0.1", 0))
    cfg.set(cfg.browserExtensionPort, probeSocket.getsockname()[1])
cfg.set(cfg.shouldAutoSelectBrowserPort, False)
instance.INSTANCE_NAME += f"-qa-{os.getpid()}"
primary = instance.open(application, sys.argv, str(ROOT))
assert primary is not None
payload = bytes(range(256)) * 8192


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Disposition", 'attachment; filename="morrow-smoke.bin"')
        self.end_headers()
        try:
            for offset in range(0, len(payload), 262144):
                self.wfile.write(payload[offset:offset + 262144])
                self.wfile.flush()
                time.sleep(.7)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def log_message(self, *args):
        pass


server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
port = server.server_port
output = EVIDENCE / "download"
output.mkdir(exist_ok=True)
binary = output / "morrow-smoke.bin"
binary.unlink(missing_ok=True)


def mainWindow():
    return next(w for w in QApplication.topLevelWidgets() if type(w).__name__ == "MainWindow")


def firstLaunch():
    for widget in QApplication.topLevelWidgets():
        if type(widget).__name__ == "OobeWindow":
            widget.grab().save(str(EVIDENCE / "source-welcome.png"))
            from app.view.windows.oobe_window import ActionCard
            import app.view.windows.oobe_window as oobeModule
            page = widget.browserExtensionPage
            extracted = []
            oobeModule.revealInFolder = lambda path: extracted.append(path)
            localExtensionChecks["oobeActionCount"] = len(page.findChildren(ActionCard))
            localExtensionChecks["oobeAction"] = page.localCard.titleLabel.text()
            widget._currentIndex = widget.stackedWidget.indexOf(page)
            widget.stackedWidget.setCurrentWidget(page)
            widget._refreshNavigation()
            page.localCard.clicked.emit()
            localExtensionChecks["receiverEnabledAfterPrepare"] = cfg.isBrowserExtensionEnabled.value
            def capture():
                localExtensionChecks["localFilesPrepared"] = bool(extracted) and (Path(extracted[0]) / "manifest.json").is_file()
                widget.grab().save(str(EVIDENCE / "source-local-extension.png"))
                widget.skipButton.click()
            QTimer.singleShot(500, capture)


def showMain():
    mainWindow().grab().save(str(EVIDENCE / "source-main.png"))
    mainWindow().showSettings()
    from PySide6.QtWidgets import QLabel
    from app.view.pages.setting_page import LoadingPage
    loader = mainWindow().findChild(LoadingPage)
    localExtensionChecks["settingsPrewarmed"] = loader is not None and loader._loadingView is None
    loadingTexts.extend(label.text() for label in loader.findChildren(QLabel) if "Loading settings" in label.text())
    mainWindow().grab().save(str(EVIDENCE / "source-settings-loading.png"))


def settings():
    window = mainWindow()
    window.grab().save(str(EVIDENCE / "source-settings.png"))
    # Exercise the local About action, including its signal binding.
    from app.view.pages.setting_page import SettingPage
    for page in window.findChildren(SettingPage):
        localExtensionChecks["settingsLocalTitle"] = page.localInstallCard.titleLabel.text()
        localExtensionChecks["storeCardPresent"] = hasattr(page, "storeInstallCard")
        localExtensionChecks["crxButtonPresent"] = hasattr(page, "exportExtensionButton")
        from app.view.dialogs.extension_install import ExtensionInstallDialog
        dialog = ExtensionInstallDialog(paths.APP_DATA_DIR / "browser_extension", window)
        localExtensionChecks["dialogTitle"] = dialog.titleLabel.text()
        dialog.deleteLater()
        import app.view.pages.setting_page as settingModule
        opened = []
        originalOpen = settingModule.QDesktopServices.openUrl
        settingModule.QDesktopServices.openUrl = lambda url: opened.append(url.toString()) or True
        try:
            page.feedbackCard.clicked.emit()
            page.sourceCard.clicked.emit()
            page.licenseCard.clicked.emit()
        finally:
            settingModule.QDesktopServices.openUrl = originalOpen
        localExtensionChecks["websiteUrl"] = opened
        localExtensionChecks["websiteTitle"] = page.feedbackCard.titleLabel.text()
        page.aboutGroup.setCollapsed(False, animate=False)
        QTimer.singleShot(300, lambda group=page.aboutGroup: group.grab().save(str(EVIDENCE / "vidfino-about.png")))
        page.scrollArea.horizontalScrollBar().setValue(0)
        page.scrollArea.verticalScrollBar().setValue(page.scrollArea.verticalScrollBar().maximum())
        page._onAboutCardClicked()
    from PySide6.QtWidgets import QLabel
    toastTexts.extend(label.text() for label in window.findChildren(QLabel)
                     if "No automatic updates." in label.text())
    QTimer.singleShot(600, lambda: window.grab().save(str(EVIDENCE / "source-toast.png")))


def download():
    global phase
    phase = "user-download"
    from app.models.task import TaskOptions
    from app.models.task import TaskError
    engine = engines[0]
    async def parse():
        return await engine.featureService.parse(TaskOptions(url=f"http://127.0.0.1:{port}/morrow-smoke.bin", outputFolder=output))
    engine.coroutineRunner.submit(parse(), done=lambda task: engine.taskService.add(task), failed=lambda error: errors.append(str(error)))
    mainWindow().showTasks()


def finish():
    mainWindow().grab().save(str(EVIDENCE / "source-downloaded.png"))
    idle = [r for r in requests if r["phase"] == "idle"]
    external = [r for r in requests if not r["url"].startswith(f"http://127.0.0.1:{port}/")]
    result = {"idleAndSettingsHttpRequests": idle, "requests": requests, "externalHttpRequests": external,
              "brandColor": cfg.themeColor.value.name(),
              "externalSocketSamples": sorted(connections),
              "toastTexts": toastTexts,
              "loadingTexts": loadingTexts, "localExtension": localExtensionChecks,
              "downloadSha256": hashlib.sha256(binary.read_bytes()).hexdigest() if binary.exists() else None,
              "expectedSha256": hashlib.sha256(payload).hexdigest(), "errors": errors,
              "windowTitle": mainWindow().windowTitle(), "language": cfg.language.value}
    result["performance"] = performanceChecks
    expectedToast = "No automatic updates. Connections are made for downloads or source sign-in you request.\nhttps://vidfino.com"
    result["passed"] = (not idle and not external and not connections and not errors
                        and result["downloadSha256"] == result["expectedSha256"]
                        and result["windowTitle"] == "VidFino"
                        and result["brandColor"] == "#0f766e"
                        and ("Loading settings..." in loadingTexts or localExtensionChecks.get("settingsPrewarmed"))
                        and localExtensionChecks.get("oobeActionCount") == 1
                        and localExtensionChecks.get("receiverEnabledAfterPrepare")
                        and localExtensionChecks.get("localFilesPrepared")
                        and localExtensionChecks.get("settingsLocalTitle") == "Local extension"
                        and localExtensionChecks.get("websiteUrl", [])[:2] == ["https://vidfino.com", "https://github.com/orqevian/vidfino"]
                        and localExtensionChecks.get("websiteUrl", [""])[-1].endswith("/LICENSES.html")
                        and localExtensionChecks.get("websiteTitle") == "vidfino.com"
                        and not localExtensionChecks.get("storeCardPresent", True)
                        and not localExtensionChecks.get("crxButtonPresent", True)
                        and expectedToast in toastTexts)
    result["passed"] = (result["passed"]
                        and performanceChecks.get("hadActiveTask")
                        and performanceChecks.get("hiddenTimerStopped")
                        and performanceChecks.get("hiddenRefreshCalls") == 0
                        and performanceChecks.get("resumedRefreshCalls", 0) > 0)
    (EVIDENCE / "source-smoke.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"passed": result["passed"], "errors": errors}), flush=True)
    application.quit()


def captureUiMatrix(index=0):
    from PySide6.QtCore import QPoint, QRect
    from PySide6.QtWidgets import QStyle, QStyleOptionButton
    from qfluentwidgets import Theme
    states = [(960, 540, Theme.LIGHT), (1200, 720, Theme.LIGHT),
              (960, 540, Theme.DARK), (1200, 720, Theme.DARK)]
    if index >= len(states):
        mainWindow()._setTheme(Theme.LIGHT)
        mainWindow().resize(960, 540)
        return
    width, height, theme = states[index]
    window = mainWindow()
    window.showTasks()
    window.resize(width, height)
    window._setTheme(theme)
    def check():
        bar = window.titleBar
        logo = QRect(bar.iconLabel.mapTo(bar, QPoint()), bar.iconLabel.size())
        title = QRect(bar.titleLabel.mapTo(bar, QPoint()), bar.titleLabel.size())
        nav = window.navigationInterface.widget("TaskPage")
        navTop = nav.mapTo(window, QPoint()).y()
        page = window.stackedWidget.currentWidget()
        if title.left() - logo.right() < 8 or title.intersects(window.searchEdit.geometry()):
            errors.append(f"Brand/title overlap at {width}x{height} {theme.name}")
        if navTop < bar.height() + 8:
            errors.append(f"Navigation/title overlap at {width}x{height} {theme.name}: {navTop}")
        if page.sortButton.mapTo(page, QPoint(page.sortButton.width(), 0)).x() > page.width():
            errors.append(f"Toolbar overflow at {width}x{height}")
        button = page.addTaskButton
        option = QStyleOptionButton()
        button.initStyleOption(option)
        contents = button.style().subElementRect(QStyle.SubElement.SE_PushButtonContents, option, button)
        textLeft = contents.left() + (contents.width() - button.fontMetrics().horizontalAdvance(button.text())) / 2
        iconRight = 12 + max(0, (button.width() - button.minimumSizeHint().width()) // 2) + button.iconSize().width()
        if textLeft < iconRight + 5:
            errors.append(f"Primary button icon/text overlap at {width}x{height}: {textLeft} vs {iconRight}")
        window.grab().save(str(EVIDENCE / f"ui-app-{width}-{height}-{theme.name.lower()}.png"))
        QTimer.singleShot(100, lambda: captureUiMatrix(index + 1))
    QTimer.singleShot(180, check)


QTimer.singleShot(1800, firstLaunch)
QTimer.singleShot(4500, showMain)
QTimer.singleShot(9000, settings)
QTimer.singleShot(12000, download)
def checkHiddenTaskPage():
    from app.view.pages.task_page import TaskPage
    page = mainWindow().findChild(TaskPage)
    performanceChecks["hadActiveTask"] = bool(page._tickingIds)
    calls = []
    for card in page._liveCards.values():
        original = card.refresh
        def refresh(*args, _original=original, **kwargs):
            calls.append(time.monotonic())
            return _original(*args, **kwargs)
        card.refresh = refresh
    page.hide()
    performanceChecks["hiddenTimerStopped"] = not page._cardRefreshTimer.isActive()
    def resume():
        performanceChecks["hiddenRefreshCalls"] = len(calls)
        page.show()
        performanceChecks["resumedRefreshCalls"] = len(calls) - performanceChecks["hiddenRefreshCalls"]
    QTimer.singleShot(1300, resume)
QTimer.singleShot(14000, checkHiddenTaskPage)
QTimer.singleShot(18000, captureUiMatrix)
QTimer.singleShot(22000, finish)
QTimer.singleShot(30000, application.quit)
def sampleSockets():
    for item in psutil.Process().net_connections(kind="inet"):
        if item.raddr and item.raddr.ip not in {"127.0.0.1", "::1"}:
            connections.add(str(item.raddr))

sampler = QTimer(application)
sampler.timeout.connect(sampleSockets)
sampler.start(100)
entry.startApp(application, primary)
application.exec()
primary.close()
server.shutdown()
