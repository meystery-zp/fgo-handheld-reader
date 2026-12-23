"""Standalone loopback shelf. No upstream sources or game files included."""
import names
import os, sys, json, re, hashlib, threading, mimetypes, shutil, subprocess, tempfile
from pathlib import Path
from urllib import request, parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from concurrent.futures import ThreadPoolExecutor

ROOT=Path(__file__).resolve().parent
DATA=Path(os.getenv("SHELF_DATA", ROOT/"library")).resolve()
def ready(folder):
    return (folder/'index.html').is_file() and any(
        p.is_file() for p in (folder/'assets').glob('*.js'))

def player_path(root):
    if os.getenv("SHELF_PLAYER"):
        return Path(os.environ["SHELF_PLAYER"]).resolve()
    return next((root/name for name in ('player','dist') if ready(root/name)),root/'player').resolve()

PLAYER=player_path(ROOT)
API="https://api.atlasacademy.io"
STATIC="https://static.atlasacademy.io/CN/"
WARS=API+"/export/CN/basic_war.json"
PORT=17864
BASE=f"http://127.0.0.1:{PORT}"
locks=[threading.Lock() for _ in range(61)]
def put(p,b):
    p.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
        f.write(b)
    os.replace(f.name,p)
def save(p,o): put(p,json.dumps(o,ensure_ascii=False).encode())
def read(p,fallback=None): return json.loads(p.read_bytes()) if p.exists() else fallback
def check(url):
    if not re.fullmatch(r'https://(?:static|api)\.atlasacademy\.io/[^\s#\\]+',url): raise ValueError("无效的资源域名")
def path(url):
    check(url)
    return DATA/"objects"/hashlib.sha256(url.encode()).hexdigest()
class Direct(request.HTTPRedirectHandler):
    def redirect_request(self,*args): return None
def remote(url):
    with request.build_opener(Direct).open(url,timeout=25) as r:
        b=r.read(256*1024**2+1)
        if not b or len(b)>256*1024**2 or int(r.headers.get("Content-Length",len(b)))!=len(b) or r.headers.get_content_type()=="text/html": raise ValueError("资源大小或类型异常")
        if url.startswith(API): json.loads(b)
        return b
def fetch(url,refresh=False):
    p=path(url)
    with locks[int(p.name,16)%len(locks)]:
        if refresh or not p.exists(): put(p,remote(url))
    return p
def meta(i): return API+"/nice/CN/script/"+i
def war(i): return API+"/nice/CN/war/"+i
def chapters(w):
    out={}
    def add(i,title):
        if re.fullmatch('[0-9]{3,18}',str(i)):out.setdefault(str(i),title)
    add(w.get('scriptId'),'开场')
    quests=[q for s in w.get('spots',[]) for q in s.get('quests',[])]
    for q in sorted(quests,key=lambda x:(x.get('type')!='main',-x.get('priority',0),x['id'])):
        for f in sorted(q.get('phaseScripts',[]),key=lambda x:x['phase']):
            for n,s in enumerate(f['scripts'],1):add(s['scriptId'],f"{q['name']} · {f['phase']}-{n}")
    return out
def assets(txt):
    for tag in re.findall(r'\[([^\]\n]+)\]',txt):
        a=[parse.quote(t.strip('"'),safe='_-') for t in tag.split()]+['','','']
        c,x,y=a[:3]
        if not x:continue
        if c in ('scene','sceneSet'):
            v=y if c=='sceneSet' else x
            if v.isdigit():yield STATIC+f'Back/back{v}.png'
            elif v.startswith('back'):yield STATIC+f'Back/{v}.png'
        elif c in ('charaSet','communicationChara'):
            if c=='communicationChara':y=x
            if not y.isdigit():continue
            yield API+'/raw/CN/svtScript?charaId='+y
            for suffix in ['_merged','']:yield STATIC+f'CharaFigure/{y}/{y}{suffix}.png'
        elif c=='bgm':yield STATIC+f'Audio/Bgm/{x}/{x}.mp3'
        elif c=='cueSe' and y:yield STATIC+f'Audio/{x}/{y}.mp3'
        elif c in ('se','seLoop'):
            bank='SE_'+x[:2] if re.match(r'\d\d_',x) else 'Battle' if re.match(r'ba[cs]?\d',x) else 'ResidentSE' if re.match(r'(ar|co|su|wo)\d',x) else 'SE'
            yield STATIC+f'Audio/{bank}/{x}.mp3'
        elif c in ('imageSet','pictureFrame'):
            v=y if c=='imageSet' else x
            yield STATIC+f'Image/{v}/{v}.png'
        elif c=='image':yield STATIC+f'Marks/{x}.png'
        elif c=='equipSet':yield STATIC+f'CharaGraph/{y}/{y}a.png'
        elif c=='movie':yield STATIC+f'Movie/{x}.mp4'
        elif c=='voice':
            v=x.split('_')
            if len(v)>2 and v[0]=='NP':yield STATIC+f'Audio/NoblePhantasm_{v[1]}/{x}.mp3'
            elif len(v)>2:
                bank='Servants' if v[2].startswith('B') else 'ChrVoice'
                yield STATIC+f'Audio/{bank}_{v[0]}/'+'_'.join(v[1:])+'.mp3'
def book(i):return DATA/'books'/(i+'.json')
def progress(i):return DATA/'progress'/(i+'.json')
missing={}
guard=threading.Lock()
def valid_png(b):
    import zlib
    if not b.startswith(b'\x89PNG\r\n\x1a\n') or b[12:16]!=b'IHDR':return False
    offset=8
    while offset+12<=len(b):
        end=offset+8+int.from_bytes(b[offset:offset+4],'big')
        if end+4>len(b) or zlib.crc32(b[offset+4:end])!=int.from_bytes(b[end:end+4],'big'):return False
        if b[offset+4:offset+8]==b'IEND':return True
        offset=end+4
    return False

def repair(i):
    b=read(book(i))
    if not b:raise ValueError('请先下载本节文本')
    txt=names.render(path(b['url']).read_text(encoding='utf-8-sig'),DATA,i)
    urls=set(assets(txt))
    with guard:urls.update(missing.get(i,set()))
    urls=sorted(u for u in urls if '/CharaFigure/' in u or '/svtScript?' in u)
    def retry(u):
        for _ in range(2):
            try:
                f=path(u)
                if f.exists() and (not u.endswith('.png') or valid_png(f.read_bytes())):return True
                raw=remote(u)
                if u.endswith('.png') and not valid_png(raw):continue
                put(f,raw)
                return True
            except Exception:continue
        return False
    with ThreadPoolExecutor(4) as pool:result=dict(zip(urls,pool.map(retry,urls)))
    figures={}
    for u,ok in result.items():
        if '/CharaFigure/' in u:
            key=u.split('/')[-2]
            figures[key]=ok or figures.get(key,False)
    failed=[k for k,v in figures.items() if not v]
    save(DATA/'repairs'/(i+'.json'),dict(files=result,missing=failed))
    if 'urls' in b:
        allurls=sorted(set(b['urls'])|set(urls))
        bad=[u for u in allurls if not result.get(u,path(u).is_file())]
        b.update(urls=allurls,failed=bad,status=f'资源 {len(allurls)-len(bad)}/{len(allurls)}')
        save(book(i),b)
    return dict(count=len(figures),missing=failed)

def download(i,full):
    info=read(fetch(meta(i)))
    txt=fetch(info['script']).read_text(encoding='utf-8-sig')
    b=read(book(i)) or dict(id=i,title=(info.get('quests') or [{}])[0].get('name') or i,url=info['script'],status='文本')
    save(book(i),b)
    if full:
        txt=names.render(txt,DATA,i)
        with guard:urls=set(assets(txt))|set(missing.get(i,set()))|set(b.get("urls",[]))
        def attempt(u):
            try:fetch(u)
            except Exception:return u
        b.update(status='下载中',urls=sorted(urls))
        save(book(i),b)
        with ThreadPoolExecutor(4) as pool:
            failed=list(filter(None,pool.map(attempt,b['urls'])))
        b.update(status=f"资源 {len(urls)-len(failed)}/{len(urls)}",failed=failed)
        save(book(i),b)
    return b
def library():
    result=[]
    for p in (DATA/'books').glob('*.json'):
        b=read(p)
        result.append({k:b[k] for k in ['id','title','status']}|{'pos':read(progress(b['id']),{})})
    return sorted(result,key=lambda b:-b['pos'].get('time',0))
def action(d):
    op=d['op']
    i=str(d.get('id',0))
    if not re.fullmatch(r'\d{1,18}',i):raise ValueError('编号错误')
    if op=='home':return dict(books=library(),player=ready(PLAYER),wars=read(path(WARS),[]))
    if op=='manifest':return fetch(API+'/export/CN/asset_storage.json',True).stat().st_size
    if op=='sync':return read(fetch(WARS,True))
    if op=='list':
        p=path(war(i))
        if d.get('online'):fetch(war(i),True)
        if not p.exists():raise ValueError('本章目录未下载，请点「同步本章」')
        return chapters(read(p))
    if op=='repair':return repair(i)
    if op=='download':return download(i,d.get('full'))
    if op=='save':
        pos=read(progress(i),{})
        mode=d['mode']
        if mode not in ('stage','text'):raise ValueError()
        import time
        pos.update(mode=mode,time=time.time())
        pos[mode]=int(d['step'])
        save(progress(i),pos)
        return pos
    if op=='read':
        b=read(book(i))
        return dict(txt=names.render(path(b['url']).read_text(encoding='utf-8-sig'),DATA,i),pos=read(progress(i),{}))
    if op=='quit':
        threading.Thread(target=httpd.shutdown,daemon=True).start()
        return True
    raise ValueError('操作无效')
class Handler(BaseHTTPRequestHandler):
    def reply(self,b,m='application/json',code=200):
        if not isinstance(b,bytes):b=json.dumps(b).encode()
        self.send_response(code)
        self.send_header('Content-Type',m)
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self' blob: data:; script-src 'self' blob: 'unsafe-eval'; style-src 'self' 'unsafe-inline'; frame-ancestors 'self'; object-src 'none'")
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(b)))
        self.end_headers()
        self.wfile.write(b)
    def do_POST(self):
        if self.path!='/api' or self.headers.get('Origin')!=BASE or self.headers.get('Host')!=BASE[7:]:return self.send_error(403)
        try:
            n=int(self.headers['Content-Length'])
            if not 0<n<8192:raise ValueError()
            result=action(json.loads(self.rfile.read(n)))
        except Exception as e:return self.reply({'error':str(e) or '请求失败'},code=400)
        self.reply(result)
    def do_GET(self):
        if self.headers.get('Host')!=BASE[7:]:return self.send_error(403)
        u=parse.urlsplit(self.path)
        q=parse.parse_qs(u.query)
        name=parse.unquote(u.path).lstrip('/')
        try:
            if name=='cache':
                url=q['url'][0]
                p=path(url)
                if not p.is_file():
                    i=q['id'][0]
                    if not url.endswith('/asset_storage.json'):
                        with guard:missing.setdefault(i,set()).add(url)
                    return self.send_error(404)
                name=parse.urlsplit(url).path
                mime='application/json' if url.startswith(API) else mimetypes.guess_type(name)[0] or 'application/octet-stream'
                i=q.get('id',[''])[0]
                if re.fullmatch('[0-9]{1,18}',i) and url==read(book(i),{}).get('url'):
                    return self.reply(names.render(p.read_text(encoding='utf-8-sig'),DATA,i).encode(),'text/plain; charset=utf-8')
                return self.reply(p.read_bytes(),mime)
            if name in ('shelf','app.js','bridge.js','style.css'):
                p=ROOT/('index.html' if name=='shelf' else name)
            else:
                p=(PLAYER/(name or 'index.html')).resolve()
                if PLAYER not in p.parents:return self.send_error(403)
                if p==PLAYER/'index.html':
                    return self.reply(p.read_bytes().replace(b'<head>',b'<head><script src="/bridge.js"></script>',1),'text/html')
            mime={'.js':'text/javascript','.css':'text/css','.html':'text/html'}.get(p.suffix) or mimetypes.guess_type(p.name)[0] or 'application/octet-stream'
            self.reply(p.read_bytes(),mime)
        except (ValueError,OSError,KeyError):self.send_error(404)
def browser():
    for name in ['chromium','chromium-browser','google-chrome','msedge','chrome']:
        if shutil.which(name):return [name]
    if os.name=='nt':
        for var in ['ProgramFiles(x86)','ProgramFiles','LOCALAPPDATA']:
            for app in ['Microsoft/Edge/Application/msedge.exe','Google/Chrome/Application/chrome.exe']:
                p=Path(os.getenv(var,''))/app
                if p.exists():return [str(p)]
    elif shutil.which('flatpak'):
        for app in ['org.chromium.Chromium','com.google.Chrome']:
            if subprocess.run(['flatpak','info',app],capture_output=True).returncode==0:return ['flatpak','run',app]
    return []
if __name__=='__main__':
    httpd=ThreadingHTTPServer(('127.0.0.1',PORT),Handler)
    url=BASE+'/shelf'
    print(url,flush=True)
    cmd=[] if "--serve" in sys.argv else browser()
    if '--serve' not in sys.argv and cmd:
        profile=str(DATA/'profile') if cmd[0]!='flatpak' else str(Path.home()/'.var/app'/cmd[2]/'config/ArchiveReader')
        proc=subprocess.Popen(cmd+['--app='+url,'--user-data-dir='+profile,'--start-fullscreen','--no-first-run','--no-default-browser-check'])
        def watch():
            proc.wait()
            httpd.shutdown()
        threading.Thread(target=watch,daemon=True).start()
    elif '--serve' not in sys.argv:
        import webbrowser
        webbrowser.open(url)
    httpd.serve_forever()
