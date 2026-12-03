"""Exercise the shipped overlay in an isolated Chrome session on a local fixture.

Chrome messaging and media attribution are fixture stubs; DOM hit testing,
events, layout, fullscreen and the compiled overlay are real browser behavior.
"""
import base64
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent.parent
SESSION = "morrow-overlay-qa"
CLI = shutil.which("agent-browser")
assert CLI, "agent-browser is required"


def command(*args):
    result = subprocess.run([CLI, "--session", SESSION, *args], cwd=ROOT,
                            capture_output=True, text=True, encoding="utf-8", timeout=30)
    if result.returncode:
        raise RuntimeError(result.stderr)
    return result.stdout.strip()


def evaluate(code):
    encoded = base64.b64encode(code.encode()).decode()
    return json.loads(command("eval", "-b", encoded))


try:
    (ROOT / "verification").mkdir(exist_ok=True)
    command("open", (ROOT / "tests/fixtures/overlay-review.html").as_uri())
    result = evaluate((ROOT / "tests/fixtures/overlay-review-actions.js").read_text())
    assert result["hoverPausedWhileOtherPlaying"] == "1", result
    assert result["dispatchedAfterSwitch"] == "https://example.test/a.mp4", result
    assert result["performance"]["rectReads"] < 100, result
    assert result["switchingRectReads"] < 100, result
    command("click", "#fullscreen")
    result["containerFullscreen"] = evaluate("""(async()=>{
      await new Promise(requestAnimationFrame);
      const h=document.querySelector('gd-media-button'), a=document.querySelector('#a'), r=a.getBoundingClientRect();
      document.dispatchEvent(new MouseEvent('mousemove',{clientX:r.left+100,clientY:r.top+100,bubbles:true}));
      for(let i=0;i<4;i++)await new Promise(requestAnimationFrame);
      return {inside:document.fullscreenElement.contains(h),visible:h.style.opacity==='1'};
    })()""")
    assert all(result["containerFullscreen"].values()), result
    evaluate("document.exitFullscreen().then(()=>true)")
    command("click", "#native-fullscreen")
    result["nativeFullscreen"] = evaluate("""(async()=>{
      await new Promise(requestAnimationFrame);
      const h=document.querySelector('gd-media-button'), a=document.querySelector('#a'), r=a.getBoundingClientRect();
      document.dispatchEvent(new MouseEvent('mousemove',{clientX:r.left+100,clientY:r.top+100,bubbles:true}));
      for(let i=0;i<4;i++)await new Promise(requestAnimationFrame);
      return {fullscreen:document.fullscreenElement===a,topLayer:h.matches(':popover-open'),visible:h.style.opacity==='1'};
    })()""")
    assert all(result["nativeFullscreen"].values()), result
    evaluate("document.exitFullscreen().then(()=>true)")
    result["hiddenTab"] = evaluate("""(async()=>{
      Object.defineProperty(document,'hidden',{configurable:true,value:true});
      document.dispatchEvent(new Event('visibilitychange'));
      rectReads=0;
      for(let i=0;i<30;i++)document.dispatchEvent(new MouseEvent('mousemove',{clientX:100,clientY:100,bubbles:true}));
      await new Promise(resolve=>setTimeout(resolve,1100));
      const result={rectReads,hidden:document.querySelector('gd-media-button').style.opacity==='0'};
      delete document.hidden;document.dispatchEvent(new Event('visibilitychange'));
      return result;
    })()""")
    assert result["hiddenTab"] == {"rectReads": 0, "hidden": True}, result
    result["removedTarget"] = evaluate("""(async()=>{
      const a=document.querySelector('#a'),r=a.getBoundingClientRect(),h=document.querySelector('gd-media-button');
      document.dispatchEvent(new MouseEvent('mousemove',{clientX:r.left+100,clientY:r.top+100,bubbles:true}));
      for(let i=0;i<4;i++)await new Promise(requestAnimationFrame);
      const before=sent.length;a.remove();h.shadowRoot.querySelector('.main').click();
      for(let i=0;i<4;i++)await new Promise(requestAnimationFrame);
      return {noWrongDownload:sent.length===before};
    })()""")
    assert result["removedTarget"]["noWrongDownload"], result
    result["passed"] = True
    (ROOT / "verification/overlay-optimized-result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
finally:
    command("close")
