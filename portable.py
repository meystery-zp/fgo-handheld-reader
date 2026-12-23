"""Create a personal transfer archive from a trusted local Vite build."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo
import argparse
import server

ROOT=Path(__file__).resolve().parent
RUNTIME='app.js bridge.js index.html style.css names.py server.py run.sh run.cmd install-bazzite.sh README.md'.split()


def pack(source, output):
    if not server.ready(source):
        raise ValueError('请选择有 index.html 和 assets/*.js 的播放器目录')
    entries={name:ROOT/name for name in RUNTIME}
    for file in [source/'index.html',*(source/'assets').rglob('*'),*source.glob('*.svg')]:
        if file.is_symlink() or source.resolve() not in file.resolve().parents:
            raise ValueError('不支持链接')
        if file.is_file() and file.suffix.lower() in {
                '.js','.css','.html','.svg','.png','.webp','.woff','.woff2','.json','.wasm'}:
            entries['player/'+file.relative_to(source).as_posix()]=file
    with ZipFile(output,'x') as archive:
        for name,file in entries.items():
            info=ZipInfo('FGO-Handheld/'+name)
            info.create_system=3
            info.external_attr=(0o100755 if name.endswith('.sh') else 0o100644)<<16
            archive.writestr(info,file.read_bytes(),compress_type=ZIP_DEFLATED)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description='仅供有权限的个人设备间迁移，请勿公开上传')
    parser.add_argument('source',type=Path,nargs='?',default=server.PLAYER)
    parser.add_argument('--output',type=Path,default=Path('FGO-personal.zip'))
    args=parser.parse_args()
    try:
        pack(args.source,args.output)
    except (OSError,ValueError) as error:
        parser.error(str(error))
    print(args.output.resolve())
