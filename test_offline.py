import os, shutil, subprocess, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
import portable
import server as s


class Offline(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/'FGO 测试'
        self.root.mkdir()
        self.dist=self.root/'dist'
        (self.dist/'assets').mkdir(parents=True)
        (self.dist/'index.html').write_text('<head></head>')

    def test_local_only(self):
        with patch.object(s,'DATA',self.root), patch.object(s,'remote',side_effect=AssertionError), patch.object(s,'PLAYER',self.dist):
            self.assertFalse(s.action({'op':'home'})['player'])
            with self.assertRaises(ValueError):
                s.action({'op':'install'})
            (self.dist/'assets/main.js').write_text('0')
            self.assertTrue(s.action({'op':'home'})['player'])
            with patch.dict(os.environ,SHELF_PLAYER=''):
                self.assertEqual(s.player_path(self.root),self.dist.resolve())

    def test_transfer(self):
        out=self.root/'transfer.zip'
        with self.assertRaises(ValueError):
            portable.pack(self.dist,out)
        (self.dist/'assets/main.js').write_text('0')
        (self.dist/'profile').write_text('private')
        portable.pack(self.dist,out)
        with zipfile.ZipFile(out) as archive:
            self.assertIn('FGO-Handheld/player/assets/main.js',archive.namelist())
            self.assertFalse(any('profile' in n or 'library/' in n for n in archive.namelist()))
            self.assertTrue(archive.getinfo('FGO-Handheld/run.sh').external_attr>>16 & 0o111)
        with self.assertRaises(FileExistsError):
            portable.pack(self.dist,out)

    @unittest.skipUnless(os.name=='posix','Linux launcher')
    def test_steam_entry(self):
        for name in portable.RUNTIME:
            shutil.copy(s.ROOT/name,self.root)
        browser=self.root/'chromium'
        browser.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$HOME/args"\n')
        browser.chmod(0o755)
        env=dict(os.environ,HOME=str(self.root),PATH=str(self.root)+':'+os.environ['PATH'])
        subprocess.run(['bash',self.root/'install-bazzite.sh'],env=env,check=True,capture_output=True)
        desktop=(self.root/'.local/share/applications/fgo-shelf.desktop').read_text()
        self.assertIn(f'Exec="{self.root}/run.sh"',desktop)
        subprocess.run([self.root/'run.sh'],cwd=self.root.parent,env=env,check=True,timeout=6,capture_output=True)
        args=(self.root/'args').read_text().splitlines()
        self.assertIn('--app='+s.BASE+'/shelf',args)
        self.assertIn('--start-fullscreen',args)
