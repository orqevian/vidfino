"""Exercise a real unpacked extension, including Chrome's actual action popup.

Requires agent-browser and websockets. Uses a fresh isolated test browser and a
loopback fixture, never an existing user profile. Raw CDP is limited to the
action-popup target, which agent-browser does not expose in its tab inventory.
"""
import argparse
import base64
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import subprocess
import threading
import time
from urllib.request import urlopen

from websockets.sync.client import connect

ROOT = Path(__file__).resolve().parent.parent


class Host(BaseHTTPRequestHandler):
    def do_GET(self):
        isVideo = self.path.endswith(".mp4")
        body = b"0000" if isVideo else b'<!doctype html><title>VidFino Reload fixture</title><video id="video" width="640" height="360" controls></video>'
        self.send_response(200)
        self.send_header("Content-Type", "video/mp4" if isVideo else "text/html")
        self.send_header("Set-Cookie", "vidfino_fixture=only_for_test; HttpOnly; SameSite=Lax; Path=/")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_args):
        pass


class CDP:
    def __init__(self, url):
        self.connection = connect(url, proxy=None, open_timeout=5)
        self.socket = self.connection.__enter__()
        self.nextId = 0
        self.exceptions = []

    def call(self, method, params=None):
        self.nextId += 1
        requestId = self.nextId
        self.socket.send(json.dumps({"id": requestId, "method": method, "params": params or {}}))
        while True:
            message = json.loads(self.socket.recv(timeout=15))
            if message.get("method") == "Runtime.exceptionThrown":
                self.exceptions.append(message["params"]["exceptionDetails"])
            if message.get("id") == requestId:
                assert "error" not in message, message
                return message.get("result", {})

    def evaluate(self, expression):
        result = self.call("Runtime.evaluate", {"expression": expression, "returnByValue": True, "awaitPromise": True})
        assert "exceptionDetails" not in result, result.get("exceptionDetails")
        return result.get("result", {}).get("value")

    def close(self):
        self.connection.__exit__(None, None, None)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--extension", type=Path, required=True)
    args = parser.parse_args()
    extension = args.extension.resolve()
    environment = dict(os.environ, AGENT_BROWSER_NO_VERSION_CHECK="1")
    assert (extension / "manifest.json").is_file()
    launcher = Path(shutil.which("agent-browser"))
    cli = launcher.parent / "node_modules/agent-browser/bin/agent-browser-win32-x64.exe"
    if not cli.is_file():
        cli = launcher
    session = subprocess.check_output([str(cli), "session", "id", "--scope", "worktree", "--prefix", "vidfino-native-" + extension.name], cwd=ROOT, text=True, env=environment).strip()

    def command(*values):
        return subprocess.check_output([str(cli), "--session", session, *values], cwd=ROOT, text=True, encoding="utf-8", env=environment).strip()

    def evaluate(expression):
        return json.loads(command("eval", "-b", base64.b64encode(expression.encode()).decode()))

    server = ThreadingHTTPServer(("127.0.0.1", 0), Host)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    connections = []
    evidence = {"extension": str(extension), "passed": False}
    try:
        command("close")
        command("--extension", str(extension), "open", "chrome://extensions")
        command("find", "role", "switch", "click", "--name", "Developer mode")
        extensionId = evaluate("Array.from(document.querySelector('extensions-manager').shadowRoot.querySelector('extensions-item-list').shadowRoot.querySelectorAll('extensions-item')).find(x=>x.shadowRoot.querySelector('#name').textContent.trim()==='VidFino').id")
        popupUrl = f"chrome-extension://{extensionId}/popup.html"
        command("open", popupUrl)
        browserUrl = command("get", "cdp-url")
        httpBase = "http://" + browserUrl.split("//", 1)[1].split("/", 1)[0]

        def targets():
            return json.load(urlopen(httpBase + "/json/list", timeout=5))

        controllerId = json.loads(command("tab", "list", "--json"))["data"]["tabs"][0]["targetId"]
        controller = CDP(next(item["webSocketDebuggerUrl"] for item in targets() if item["id"] == controllerId))
        connections.append(controller)

        def actionPopup():
            controller.evaluate("(async()=>{for(const view of chrome.extension.getViews({type:'popup'})){view.close()}const [win]=await chrome.windows.getAll();await chrome.windows.update(win.id,{focused:true});await chrome.action.openPopup({windowId:win.id});return true})()")
            deadline = time.monotonic() + 8
            while time.monotonic() < deadline:
                popup = next((item for item in targets() if item["url"] == popupUrl and item["id"] != controllerId), None)
                if popup:
                    probe = CDP(popup["webSocketDebuggerUrl"])
                    connections.append(probe)
                    metrics = probe.evaluate("({width:innerWidth,height:innerHeight,surface:document.documentElement.dataset.surface,hasUI:!!document.querySelector('#privacy-title,header'),bodyWidth:document.body.getBoundingClientRect().width})")
                    if metrics["hasUI"]:
                        assert 400 <= metrics["width"] <= 450 and 500 <= metrics["height"] <= 610, metrics
                        assert metrics["surface"] == "popup", metrics
                        return probe, metrics
                time.sleep(.05)
            raise AssertionError("Native action popup did not render")

        popup, first = actionPopup()
        evidence["firstPopup"] = first
        assert popup.evaluate("(()=>{const r=document.querySelector('[data-privacy-accept]').getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight})()")
        popup.evaluate("document.querySelector('[data-privacy-accept]').click();true")
        deadline = time.monotonic() + 8
        while not popup.evaluate("!!document.querySelector('header')"):
            assert time.monotonic() < deadline, "Consent did not activate the real background"
            time.sleep(.05)
        controller.evaluate("chrome.extension.getViews({type:'popup'}).forEach(view=>view.close());true")
        command("tab", "new", f"http://127.0.0.1:{server.server_port}/")
        deadline = time.monotonic() + 8
        while not evaluate("!!document.querySelector('gd-media-button')"):
            assert time.monotonic() < deadline, "Real content scripts did not start"
            time.sleep(.05)
        hostTarget = next(item for item in targets() if item["url"] == f"http://127.0.0.1:{server.server_port}/")
        host = CDP(hostTarget["webSocketDebuggerUrl"])
        connections.append(host)
        host.call("Runtime.enable")
        controller.evaluate("chrome.runtime.reload();true")
        # Browser reload is asynchronous. Probe its new worker/registered scripts
        # by reopening a real extension page, retaining the old content host.
        command("tab", "new", popupUrl)
        deadline = time.monotonic() + 10
        while not evaluate("!!globalThis.chrome?.runtime?.id && !!document.querySelector('header')"):
            if time.monotonic() >= deadline:
                evidence["reloadPage"] = evaluate("({url:location.href,text:document.body.innerText.slice(0,600),hasChrome:!!globalThis.chrome?.runtime?.id})")
                command("open", "chrome://extensions")
                evidence["reloadExtensions"] = command("snapshot")
                raise AssertionError("Extension did not finish Reload")
            time.sleep(.1)
            try:
                command("open", popupUrl)
            except subprocess.CalledProcessError:
                pass  # Navigation can race Chrome's temporary extension unload.
        host.evaluate("(()=>{document.dispatchEvent(new KeyboardEvent('keydown',{key:'Alt',altKey:true,bubbles:true}));document.dispatchEvent(new KeyboardEvent('keyup',{key:'Alt',bubbles:true}));document.querySelector('video').dispatchEvent(new Event('emptied'));window.postMessage({action:'catCatchAddMedia',url:location.origin+'/public.mp4',href:location.href},location.origin);return true})()")
        # The old host is a hidden tab; rAF intentionally stops there. Let queued
        # message/keyboard callbacks finish through a task instead of waiting for paint.
        host.evaluate("new Promise(resolve=>setTimeout(()=>resolve(true),100))")
        assert not host.exceptions, host.exceptions
        evidence["reloadExceptions"] = host.exceptions
        controllerId = next(tab["targetId"] for tab in json.loads(command("tab", "list", "--json"))["data"]["tabs"] if tab["active"])
        controller = CDP(next(item["webSocketDebuggerUrl"] for item in targets() if item["id"] == controllerId))
        connections.append(controller)
        controller.evaluate(f"(async()=>{{const tab=(await chrome.tabs.query({{}})).find(tab=>tab.url==='http://127.0.0.1:{server.server_port}/');await chrome.tabs.update(tab.id,{{active:true}});return true}})()")
        reopenedPopup, reopened = actionPopup()
        host.evaluate("fetch(location.origin+'/public.mp4').then(response=>response.arrayBuffer()).then(()=>true)")
        reopenedPopup.evaluate("document.querySelectorAll('[data-popup-nav] [role=tab]')[1].click();true")
        deadline=time.monotonic()+8
        while not reopenedPopup.evaluate("document.body.innerText.includes('public.mp4')"):
            if time.monotonic() >= deadline:
                evidence["resourceUI"] = reopenedPopup.evaluate("document.body.innerText")
                raise AssertionError("Capture did not recover after Reload")
            time.sleep(.05)
        evidence["captureAfterReload"] = True
        deadline = time.monotonic()+8
        while True:
            reopenedPopup.evaluate("chrome.storage.session.get('bridgeHeaderSnapshots',data=>{window.__fixtureHeaderSeen=(data.bridgeHeaderSnapshots||[]).some(item=>item.url.endsWith('/public.mp4')&&item.headers.cookie?.includes('vidfino_fixture=only_for_test'))});true")
            if reopenedPopup.evaluate("window.__fixtureHeaderSeen===true"):
                break
            assert time.monotonic()<deadline, "Observed HttpOnly session cookie was not captured from request headers"
            time.sleep(.05)
        evidence["observedSessionCookie"] = True
        evidence["afterReloadPopup"] = reopened
        evidence["passed"] = True
    finally:
        for connection in connections:
            connection.close()
        command("close")
        server.shutdown()
        output = ROOT / "verification" / ("native-" + extension.name + ".json")
        output.parent.mkdir(exist_ok=True)
        output.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    print(json.dumps(evidence))


if __name__ == "__main__":
    main()
