"""Build a separately acquired, pinned player locally, on explicit request."""
import hashlib,os,platform,shutil,subprocess,sys,tarfile,tempfile,threading,zipfile
from pathlib import Path
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor

REV='c7b7941ffcd35b50d78a63b68a75a8798f439bae'
NPM='https://registry.npmjs.org/'
WIN=os.name=='nt'
OS='win' if WIN else 'linux'
NODE='node-'+OS+'-x64'
FILES={
 'source':('https://codeload.github.com/Errant404/fgo-script-player/zip/'+REV,'2147f29d00b6dd230bfd90e445907fe8fd3baf7bb2834a79cf0dd16709f437c0'),
 'pnpm':(NPM+'pnpm/-/pnpm-11.25.0.tgz','33dd0748f27e7916c4f1c8b6943461983e3453b06bbda6312a6280130b4881e5'),
 NODE:(NPM+NODE+'/-/'+NODE+'-24.14.0.tgz','d250dfde76942e30700e3a374ee8e5e547c4727e5e4f959b2970c6c43f469053' if WIN else 'ac20436abe5707b64394a3617ce3b2ac8cfe6d27a369304fc00745fbe3a2b1fa')}
lock=threading.Lock()
status='准备安装'
def step(t):
    global status
    status=t
    print(t,flush=True)
def acquire(folder,name):
    url,digest=FILES[name]
    p=folder/name
    if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest()!=digest:
        with urlopen(url,timeout=20) as res:
            data=res.read(85*1024**2)
        if hashlib.sha256(data).hexdigest()!=digest:raise ValueError(name+' 校验失败，已停止执行')
        p.write_bytes(data)
    return p
def unpack(archive,dest,only=None):
    with tarfile.open(archive,'r:gz') as tf:
        for item in tf:
            if not item.isfile() or (only and item.name!=only):continue
            dst=(dest/item.name).resolve()
            if dest not in dst.parents:raise ValueError('压缩路径异常')
            dst.parent.mkdir(exist_ok=True,parents=True)
            with tf.extractfile(item) as f,dst.open('wb') as out:shutil.copyfileobj(f,out)
            if only:return
from contextlib import contextmanager
import time

@contextmanager
def workspace(parent):
    location=tempfile.mkdtemp(dir=parent,prefix='.build-')
    try:
        yield location
    finally:
        for delay in (0,0.25,0.75,1.5):
            time.sleep(delay)
            try:
                shutil.rmtree(location)
                break
            except FileNotFoundError:break
            except OSError:continue
        else:
            if sys.stderr:print('临时目录暂未清理',location,file=sys.stderr)

def install(target,data):
    if not lock.acquire(False):raise ValueError('已有安装任务')
    try:
        if (target/'index.html').exists():return True
        if target.exists():raise ValueError('player 已存在，请先移走未完成的目录')
        if platform.machine().lower() not in ('amd64','x86_64') or not (WIN or sys.platform.startswith('linux')):raise ValueError('自动接入仅支持 x64 Linux 和 Windows')
        cache=data/'setup'
        cache.mkdir(parents=True,exist_ok=True)
        step('1/3　正在下载并校验播放器与构建工具')
        with ThreadPoolExecutor(3) as pool:list(pool.map(lambda k:acquire(cache,k),FILES))
        with workspace(target.parent) as d:
            root=Path(d).resolve()
            with zipfile.ZipFile(cache/'source') as z:z.extractall(root)
            src=root/('fgo-script-player-'+REV)
            exe='node.exe' if WIN else 'node'
            unpack(cache/NODE,root,'package/bin/'+exe)
            unpack(cache/'pnpm',root)
            node=root/'package/bin'/exe
            node.chmod(0o755)
            env=dict(os.environ,PATH=str(node.parent)+os.pathsep+os.environ.get('PATH',''),CI='true')
            step('2/3　正在按锁文件安装依赖，请保持联网')
            with (data/'install.log').open('w') as log:
                def run(*args):
                    subprocess.run([str(node),*args],cwd=src,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=900,check=True)
                try:
                    run(str(node.parent/'pnpm.cjs'),'install','--ignore-scripts','--frozen-lockfile')
                    step('3/3　正在构建本地播放器')
                    run('node_modules/vite/bin/vite.js','build')
                except subprocess.SubprocessError as e:raise RuntimeError('构建失败，详情见 library/install.log') from e
            dist=src/'dist'
            if not (dist/'index.html').exists() or not (dist/'assets').is_dir():raise ValueError('未找到构建产物')
            dist.rename(target)
        step('演出已接入')
        return True
    finally:lock.release()

if __name__ == '__main__':
    import argparse
    parser=argparse.ArgumentParser(description='在联网电脑上构建获准使用的播放器')
    parser.add_argument('--online',action='store_true',required=True,
                        help='确认信任并允许运行 GitHub 和 npm 的构建工具')
    parser.parse_args()
    root=Path(__file__).resolve().parent
    install(root/'player',root/'library')
