"""Isolated offline UI test. Optional SAMPLE_DIR contains a local 0100081510 sample."""
import base64, os, shutil, tempfile, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
import server as s


def test(root):
    s.DATA=root/'library'
    s.PLAYER=root/'player'
    external=[]
    def deny(url):
        external.append(url)
        raise AssertionError(url)
    s.remote=deny
    sid='0100081510'
    url=s.STATIC+'Script/01/'+sid+'.txt'
    if os.getenv('SAMPLE_DIR'):
        folder=Path(os.environ['SAMPLE_DIR'])
        script=(folder/'script').read_bytes()
        background=(folder/'back36100.png').read_bytes()
        portrait=(folder/'9938800.png').read_bytes()
    else:
        script='[scene 36100]\n[charaSet A 9938800 1]\n[charaFadein A 0.1 1]\n＠测试\n第一页[k]\n第二页[k]\n[charaFadeout A 0.1]\n第三页'.encode()
        background=portrait=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=')
    s.put(s.path(url),script)
    s.put(s.path(s.STATIC+'Back/back36100.png'),background)
    s.put(s.path(s.STATIC+'CharaFigure/9938800/9938800.png'),portrait)
    with s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler) as http, sync_playwright() as pw:
        s.BASE='http://127.0.0.1:'+str(http.server_port)
        threading.Thread(target=http.serve_forever,daemon=True).start()
        browser=pw.chromium.launch(executable_path=os.getenv('CHROME') or shutil.which('chromium'))
        p=browser.new_page(viewport={'width':1280,'height':720})
        p.set_default_timeout(4000)
        p.route('**/*',lambda r:r.continue_() if r.request.url.startswith(s.BASE+'/') else (external.append(r.request.url),r.abort()))
        p.goto(s.BASE+'/shelf')
        p.get_by_text('内置图文已就绪').wait_for()
        assert not (s.DATA/'setup').exists()
        s.save(s.book(sid),dict(id=sid,title='样章',url=url,status='资源 2/3'))
        p.reload()
        p.get_by_text('样章').wait_for()
        p.evaluate('window.pad=Array(16).fill(false);navigator.getGamepads=()=>[{buttons:pad.map(pressed=>({pressed}))}]')
        def key(i):
            for value in ('true','false'):
                p.evaluate(f'pad[{i}]={value}')
                p.wait_for_timeout(110)
        key(0)
        p.get_by_text('图文阅读').wait_for()
        key(0)
        p.wait_for_function("['.portrait','.landscape'].every(c=>document.querySelector(c)?.naturalWidth>0)")
        first=p.locator('#caption').inner_text()
        key(5)
        second=p.locator('#caption').inner_text()
        assert first!=second
        key(4)
        assert p.locator('#caption').inner_text()==first
        p.keyboard.press('Enter')
        if os.getenv('SAMPLE_DIR'):
            p.evaluate("page(lines.findIndex(row=>row[1].includes('毁灭吧')))")
            assert '毁灭吧' in p.locator('#line').inner_text()
            p.wait_for_function("document.querySelector('.portrait')?.naturalWidth===1024")
            second=p.locator('#caption').inner_text()
        else:
            key(0)
            assert p.locator('.portrait').count()==0
            key(4)
        key(1)
        p.get_by_text('图文阅读').wait_for()
        p.keyboard.press('Enter')
        p.wait_for_selector('#line')
        assert p.locator('#caption').inner_text()==second
        p.keyboard.press('Escape')
        p.get_by_text('图文阅读').wait_for()
        assert not external,external
        browser.close()
        http.shutdown()
        print('PASS offline, fallback image, controls, resume',second)


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        test(Path(tmp))
