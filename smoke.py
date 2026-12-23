"""Optional live-library check. Requires playwright, Chromium and already saved sample."""
import os, shutil, threading
from playwright.sync_api import sync_playwright
import server as s
assert (s.PLAYER/'index.html').exists()
assert s.path(s.WARS).exists() and s.book('0100000011').exists()
def offline(*args):raise AssertionError('unexpected network')
s.remote=offline
http=s.ThreadingHTTPServer(('127.0.0.1',s.PORT),s.Handler)
threading.Thread(target=http.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROME') or shutil.which('chromium'),args=['--enable-unsafe-swiftshader'])
    p=browser.new_page(viewport={'width':1280,'height':720})
    p.route('**/*',lambda r:r.continue_() if r.request.url.startswith(s.BASE+'/') else r.abort())
    p.goto(s.BASE+'/shelf')
    def click(t):p.get_by_text(t,exact=False).first.click()
    click('主线剧情');click('冬木');click('0100000011');click('文字阅读')
    p.wait_for_selector('#line')
    p.evaluate('window.pad=Array(16).fill(false);navigator.getGamepads=()=>[{buttons:pad.map(pressed=>({pressed}))}]')
    def key(i):
        p.evaluate('pad[%d]=true'%i);p.wait_for_timeout(150);p.evaluate('pad[%d]=false'%i);p.wait_for_timeout(130)
    initial=p.locator('#caption').inner_text()
    key(0);current=p.locator('#caption').inner_text()
    assert current!=initial
    key(1);click('文字阅读');p.wait_for_selector('#line')
    assert current==p.locator('#caption').inner_text()
    key(1)
    p.get_by_text('演出阅读',exact=False).first.wait_for()
    click('从头播放' if p.get_by_text('从头播放').count() else '演出阅读')
    p.wait_for_function('window.__FGO_PLAYER__?.getState().step===1')
    p.evaluate('window.pad=Array(16).fill(false);navigator.getGamepads=()=>[{buttons:pad.map(pressed=>({pressed}))}]')
    for _ in range(12):
        if p.locator('.choice-btn').count():break
        key(0)
        p.wait_for_timeout(350)
    p.wait_for_function('window.__FGO_PLAYER__?.getState().step===3 && document.querySelectorAll(".choice-btn").length===2')
    key(13);key(0)
    p.wait_for_function('window.__FGO_PLAYER__?.getState().step===4')
    p.wait_for_timeout(1000)
    p.keyboard.press('Backspace');p.wait_for_selector('#list button')
    assert s.read(s.progress('0100000011'))['stage']==4
    print('PASS: local only, text resume, choice, step 4, return',s.missing)
    browser.close()
http.shutdown()
