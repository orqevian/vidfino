import asyncio
import json
import os
from pathlib import Path

from app.config.cfg import cfg
from app.services.port_listener import ListenStatus
from tests.helpers import waitUntil


async def runBridge(engine, port, *, reconnect=False):
    env = dict(os.environ, MORROW_TEST_TOKEN=cfg.browserExtensionPairToken.value,
               MORROW_TEST_URL=f"ws://127.0.0.1:{port}",
               MORROW_TEST_RECONNECT="1" if reconnect else "0")
    process = await asyncio.create_subprocess_exec(
        "node", str(Path("scripts/verify_morrow_bridge.mjs").resolve()),
        env=env, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
    )
    output = asyncio.create_task(process.communicate())
    if reconnect:
        await asyncio.sleep(.8)
        cfg.set(cfg.isBrowserExtensionEnabled, True)
    await waitUntil(output.done, timeout=12)
    stdout, stderr = output.result()
    assert process.returncode == 0, stderr.decode(errors="replace")
    return json.loads(stdout)


async def test_notify_connected_without_waiting_for_popup_poll(engine, unused_tcp_port):
    cfg.set(cfg.isBrowserExtensionEnabled, False)
    await waitUntil(lambda: engine.browserListener.state.status == ListenStatus.OFF)
    cfg.set(cfg.shouldAutoSelectBrowserPort, False)
    cfg.set(cfg.browserExtensionPort, unused_tcp_port)
    cfg.set(cfg.isBrowserExtensionEnabled, True)
    await waitUntil(lambda: engine.browserListener.state.status == ListenStatus.LISTENING)
    result = await runBridge(engine, unused_tcp_port)
    assert result["connected"]
    assert result["notifiedBeforeResolution"]
    assert result["events"][-1]["connectionState"] == "connected"


async def test_reconnect_when_desktop_starts_after_extension(engine, unused_tcp_port):
    cfg.set(cfg.isBrowserExtensionEnabled, False)
    await waitUntil(lambda: engine.browserListener.state.status == ListenStatus.OFF)
    cfg.set(cfg.shouldAutoSelectBrowserPort, False)
    cfg.set(cfg.browserExtensionPort, unused_tcp_port)
    result = await runBridge(engine, unused_tcp_port, reconnect=True)
    states = [event["connectionState"] for event in result["events"]]
    assert "disconnected" in states
    assert states[-1] == "connected"
    assert result["elapsedMs"] < 8000
