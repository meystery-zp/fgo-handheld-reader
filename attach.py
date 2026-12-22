"""Attach a separately authorized local upstream build."""
import argparse,shutil,subprocess,os
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('source',type=Path)
p.add_argument('--build',action='store_true')
a=p.parse_args()
src=a.source.resolve()
target=Path(__file__).resolve().parent/'player'
if target.exists():p.error('player 已存在，请先移走旧版本')
if a.build:
    pnpm=shutil.which('pnpm')
    if not pnpm:p.error('请安装 pnpm')
    subprocess.run([pnpm,'install','--frozen-lockfile','--ignore-scripts'],cwd=src,check=True)
    for name,arg in [('tsc','-b'),('vite','build')]:
        exe=src/'node_modules'/'.bin'/(name+('.cmd' if os.name=='nt' else ''))
        subprocess.run([str(exe),arg],cwd=src,check=True)
    src=src/'dist'
if not (src/'index.html').is_file() or not (src/'assets').is_dir():p.error('需要 dist 目录')
shutil.copytree(src,target)
print('已接入',target)
