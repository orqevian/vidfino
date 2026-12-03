"""Render the built popup on loopback with fixture Chrome APIs, not user data."""
import base64
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import shutil
import subprocess
import threading

ROOT = Path(__file__).resolve().parent.parent
BUILT = ROOT / "browser_extension/chromium"
EVIDENCE = ROOT / "verification"
EVIDENCE.mkdir(exist_ok=True)
SESSION = "morrow-popup-ui"
CLI = shutil.which("agent-browser")
assert CLI
if Path(CLI).suffix.lower() == ".cmd":
    # Invoke the installed CLI binary directly so URL query separators never
    # pass through cmd.exe's command parser.
    native = Path(CLI).parent / "node_modules/agent-browser/bin/agent-browser-win32-x64.exe"
    assert native.is_file()
    CLI = str(native)
messages = {}
for language in ("en", "vi"):
    messages.update(json.loads((BUILT / f"_locales/{language}/messages.json").read_text(encoding="utf-8")))


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(BUILT), **kwargs)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/fixture.js":
            content = "window.fixtureMessages=" + json.dumps(messages) + ";\n"
            content += (ROOT / "tests/fixtures/popup-chrome.js").read_text(encoding="utf-8")
        elif path == "/popup.html":
            content = (BUILT / "popup.html").read_text().replace("<head>", '<head><script src="/fixture.js"></script>')
        else:
            return super().do_GET()
        data = content.encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/javascript" if path.endswith(".js") else "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def command(*args):
    result = subprocess.run([CLI, "--session", SESSION, *args], capture_output=True,
                            text=True, encoding="utf-8", timeout=30)
    if result.returncode:
        raise RuntimeError(result.stderr)
    return result.stdout.strip()


def evaluate(code):
    return json.loads(command("eval", "-b", base64.b64encode(code.encode()).decode()))


server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
results = []
try:
    for width, height, theme, state, empty in [(440, 600, "light", "connected", False), (320, 600, "light", "connected", False),
                                (440, 600, "dark", "connected", False), (320, 600, "dark", "missing_token", False),
                                (360, 900, "light", "connected", False), (440, 600, "light", "connected", True)]:
        command("open", f"http://127.0.0.1:{server.server_port}/popup.html?theme={theme}&state={state}&empty={int(empty)}")
        command("set", "viewport", str(width), str(height))
        command("wait", "--text", "Morrow Fetch")
        result = evaluate("""(()=>{
          const header=document.querySelector('header'), logo=header.querySelector('img'), name=logo.nextElementSibling;
          const r=logo.getBoundingClientRect(),n=name.getBoundingClientRect();
          const clippedTabs=[...header.querySelectorAll('[role=tab]')].filter(tab=>{
            const content=tab.querySelector('.fui-Tab__content');
            if(!content)return true;
            const range=document.createRange();range.selectNodeContents(content);
            const text=range.getBoundingClientRect(),box=tab.getBoundingClientRect();
            return text.left<box.left || text.right>box.right || text.height>20;
          }).map(tab=>tab.textContent);
          return {clippedTabs,overflow:document.documentElement.scrollWidth>innerWidth,logoGap:n.left-r.right,navTabs:header.querySelectorAll('[role=tab]').length,
          shadows:[...document.querySelectorAll('.fui-Card')].some(e=>getComputedStyle(e).boxShadow!=='none')};
        })()""")
        assert not result["overflow"] and not result["clippedTabs"] and result["logoGap"] >= 12 and result["navTabs"] == 4 and not result["shadows"], result
        suffix = "-empty" if empty else ""
        command("screenshot", str(EVIDENCE / f"ui-popup-{width}-{theme}-{state}{suffix}.png"))
        result["toggleDispatch"] = evaluate("""(async()=>{
          document.querySelector('header input[type=checkbox]').click();
          for(let i=0;i<3;i++)await new Promise(requestAnimationFrame);
          return commands.some(c=>c.type==='popup_set_media_button' && c.enabled===false);
        })()""")
        assert result["toggleDispatch"], result
        result["pageOverflow"] = evaluate("""(async()=>{
          const checks=[];
          for(let index=1;index<4;index++){
            document.querySelectorAll('header [role=tab]')[index].click();
            for(let i=0;i<4;i++)await new Promise(requestAnimationFrame);
            checks.push({tab:index,overflow:document.documentElement.scrollWidth>innerWidth});
          }
          return checks;
        })()""")
        assert not any(page["overflow"] for page in result["pageOverflow"]), result
        evaluate("document.querySelector('button[aria-pressed]').click();true")
        command("wait", "--text", messages["connectionConfig"]["message"])
        result["manualCollapsed"] = evaluate("!document.querySelector('details').open")
        assert result["manualCollapsed"]
        result["settingsOverflow"] = evaluate("document.documentElement.scrollWidth>innerWidth")
        assert not result["settingsOverflow"], result
        evaluate("document.querySelector('details').open=true;true")
        result["passwordMasked"] = evaluate("document.querySelector('input[type=password]')!==null")
        assert result["passwordMasked"]
        assert not evaluate("document.documentElement.scrollWidth>innerWidth"), result
        evaluate("document.querySelector('details').open=false;true")
        command("screenshot", str(EVIDENCE / f"ui-popup-settings-{width}-{theme}.png"))
        result.update({"width": width, "height": height, "theme": theme, "state": state, "empty": empty})
        results.append(result)
    (EVIDENCE / "popup-ui-result.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps({"passed": True, "states": results}, indent=2))
finally:
    command("close")
    server.shutdown()
