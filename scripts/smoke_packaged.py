"""Verify the compiled app over actual CLI/IPC and observe socket endpoints.

Starts the existing silent mode to avoid first-run UI automation. UI appearance
is verified separately. No external test service is used.
"""
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import threading
import time
import sys
import socket

import psutil
from websockets.sync.client import connect

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.config.constants import MORROW_VERSION, LATEST_EXTENSION_VERSION
RELEASE = Path(os.environ.get("VIDFINO_SMOKE_RELEASE", str(ROOT / f"releases/VidFino-{MORROW_VERSION}-Windows-x64")))
EVIDENCE = ROOT / "verification"
EVIDENCE.mkdir(exist_ok=True)
payload = bytes(range(256)) * 12288
external = set()
serverRequests = []
stop = threading.Event()
process = None
# getpass uses LOGNAME first. A child-only identity isolates both the test app
# and its CLI from any real user's running instance, without changing the build.
testEnvironment = dict(os.environ, LOGNAME=f"vidfino-smoke-{os.getpid()}")


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        serverRequests.append(self.path)
        self.send_response(200)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Disposition", 'attachment; filename="morrow-packaged-smoke.bin"')
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args):
        pass


def observe():
    while not stop.wait(.1):
        if process is None:
            continue
        try:
            app = psutil.Process(process.pid)
            for proc in [app, *app.children(recursive=True)]:
                for item in proc.net_connections(kind="inet"):
                    if item.raddr and item.raddr.ip not in {"127.0.0.1", "::1"}:
                        external.add((proc.name(), item.raddr.ip, item.raddr.port))
        except psutil.NoSuchProcess:
            pass


def runCli(*args):
    result = subprocess.run([str(RELEASE / "bin/ghd.exe"), *args], cwd=RELEASE,
                            capture_output=True, timeout=45, env=testEnvironment)
    output = result.stdout.decode("utf-8", errors="replace").strip()
    if result.returncode:
        raise RuntimeError(f"CLI {args}: {result.returncode}: {output} {result.stderr[-500:]!r}")
    return output


def main():
    global process
    profileConfig = RELEASE / "MorrowFetch/UserConfig.json"
    assert not profileConfig.exists(), "Use a fresh test release profile"
    with socket.socket() as probeSocket:
        probeSocket.bind(("127.0.0.1", 0))
        profileConfig.write_text(json.dumps({"Browser": {
            "Port": probeSocket.getsockname()[1], "AutoSelectPort": False}}), encoding="utf-8")
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    process = subprocess.Popen([str(RELEASE / "VidFino.exe"), "--silence"], cwd=RELEASE,
                               env=testEnvironment,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               creationflags=subprocess.CREATE_NO_WINDOW)
    threading.Thread(target=observe, daemon=True).start()
    result = {"pid": process.pid, "passed": False}
    (EVIDENCE / "packaged-running.json").write_text(json.dumps(result))
    try:
        time.sleep(8)
        assert process.poll() is None, f"App exited with {process.returncode}"
        appProcess = psutil.Process(process.pid)
        result["idleCpuPercentSingleCore"] = appProcess.cpu_percent(interval=2)
        result["idleResidentMiB"] = round(appProcess.memory_info().rss / 1048576, 1)
        config = json.loads(profileConfig.read_text(encoding="utf-8"))
        result["localReceiverDefaultEnabled"] = config["Browser"]["EnableBrowserExtension"]
        assert result["localReceiverDefaultEnabled"]
        started = time.perf_counter()
        with connect(f'ws://127.0.0.1:{config["Browser"]["Port"]}', proxy=None, open_timeout=5) as ws:
            ws.send(json.dumps({"type": "hello", "protocolVersion": 2,
                "token": config["Browser"]["BrowserExtensionPairToken"],
                "extensionVersion": LATEST_EXTENSION_VERSION, "installType": "development"}))
            hello = json.loads(ws.recv(timeout=5))
            assert hello["type"] == "hello_ack"
            result["desktopProductVersion"] = hello["appVersion"]
            assert hello["appVersion"] == MORROW_VERSION
            result["authenticatedHandshakeMs"] = round((time.perf_counter() - started) * 1000, 2)
        # Observe startup/idle before asking the app to create a task.
        result["externalBeforeDownload"] = sorted(external)
        result["cliVersion"] = runCli("--version")
        folder = EVIDENCE / "packaged-download"
        folder.mkdir(exist_ok=True)
        binary = folder / "morrow-packaged-smoke.bin"
        binary.unlink(missing_ok=True)
        added = json.loads(runCli("add", f"http://127.0.0.1:{server.server_port}/morrow-packaged-smoke.bin",
                                 "--folder", str(folder)))
        result["add"] = added
        taskId = added["result"][0]["taskId"]
        result["wait"] = json.loads(runCli("wait", taskId))
        result["downloadSha256"] = hashlib.sha256(binary.read_bytes()).hexdigest()
        result["expectedSha256"] = hashlib.sha256(payload).hexdigest()
        result["serverRequests"] = serverRequests
        result["externalSocketSamples"] = sorted(external)
        result["passed"] = (result["downloadSha256"] == result["expectedSha256"]
                            and not external and "VidFino" in result["cliVersion"]
                            and config["Personalization"]["Language"] == "en_US")
        runCli("remove", taskId)
    except Exception as error:
        result["error"] = str(error)
    finally:
        stop.set()
        server.shutdown()
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=10)
        (EVIDENCE / "packaged-smoke.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=True, indent=2), flush=True)


if __name__ == "__main__":
    main()
