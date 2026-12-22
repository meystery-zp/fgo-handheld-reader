import unittest,tempfile,base64
from unittest.mock import patch
from pathlib import Path
import server as s,installer
class RepairTest(unittest.TestCase):
    def test_asset_coverage(self):
        urls=list(s.assets('[communicationChara 98003003 1 5 0 2][seLoop ad14]'))
        self.assertIn(s.STATIC+'CharaFigure/98003003/98003003_merged.png',urls)
        self.assertIn(s.STATIC+'Audio/SE/ad14.mp3',urls)
    def test_fix(self):
        img=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=')
        self.assertTrue(s.valid_png(img))
        with tempfile.TemporaryDirectory() as d,patch.object(s,'DATA',Path(d)):
            i='0100';url=s.STATIC+'test.txt'
            s.save(s.book(i),dict(url=url))
            s.put(s.path(url),b'[charaSet A 9938800 1]')
            f=s.path(s.STATIC+'CharaFigure/9938800/9938800_merged.png')
            s.put(f,img[:-6])
            with patch.object(s,'remote',return_value=img):self.assertEqual(s.repair(i)['missing'],[])
            self.assertEqual(f.read_bytes(),img)
            with patch.object(s,'remote') as r:s.repair(i);r.assert_not_called()
    def test_windows_cleanup(self):
        with tempfile.TemporaryDirectory() as d,patch.object(installer.shutil,'rmtree',side_effect=OSError(145,'busy')),patch.object(installer.time,'sleep'):
            with installer.workspace(d):pass
            with self.assertRaisesRegex(RuntimeError,'original'):
                with installer.workspace(d):raise RuntimeError('original')
