"""Create a new private GitHub repository with a clean allowlist. Requires gh and Git."""
import subprocess as sp, tempfile,shutil
from pathlib import Path
root=Path(__file__).resolve().parent
def run(*args):sp.run(args,cwd=dst,check=True)
with tempfile.TemporaryDirectory() as tmp:
    dst=Path(tmp)
    for name in '.gitignore README.md TESTS.md app.js attach.py bridge.js index.html install-bazzite.sh run.cmd run.sh server.py style.css test_reader.py test_repair.py names.py test_names.py installer.py smoke.py portable.py smoke_offline.py test_offline.py publish.py'.split():
        shutil.copy2(root/name,dst/name)
    run('gh','auth','status')
    run('git','init','-b','main')
    run('git','add','.')
    run('git','update-index','--chmod=+x','run.sh','install-bazzite.sh')
    run('git','-c','user.name=Archive Reader','-c','user.email=archive@localhost','commit','-m','Initial standalone FGO offline shelf')
    run('gh','repo','create','fgo-handheld-reader','--private','--source=.','--push')
