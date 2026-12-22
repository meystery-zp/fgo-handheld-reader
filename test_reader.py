import unittest,tempfile
from unittest.mock import patch
from pathlib import Path
import server as s
class TestReader(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        data=patch.object(s,'DATA',Path(tmp.name));data.start();self.addCleanup(data.stop)
    def test_domains(self):
        for u in ['http://api.atlasacademy.io/x','https://api.atlasacademy.io.other/x','file:///tmp/x','https://127.0.0.1/']:
            with self.assertRaises(ValueError):s.path(u)
    def test_catalog(self):
        q=dict(id=3,name='样章',type='main',phaseScripts=[dict(phase=1,scripts=[dict(scriptId='0100')]*2)])
        self.assertEqual(s.chapters(dict(spots=[dict(quests=[q])])),{'0100':'样章 · 1-1'})
    def test_no_traversal(self):
        with self.assertRaises(ValueError):s.action(dict(op='read',id='../file'))
    def test_assets(self):
        a=set(s.assets('[scene 33][charaSet A 1234 0][bgm test][se bac8][voice 123_0_Ma]'))
        self.assertEqual(len(a),7)
        self.assertIn(s.STATIC+'Audio/Battle/bac8.mp3',a)
    def test_retry_and_offline(self):
        i='0100'
        url=s.STATIC+'test.txt'
        s.save(s.path(s.meta(i)),dict(script=url))
        s.put(s.path(url),b'[scene 1][scene 2]')
        def partial(u):
            if u.endswith('2.png'):raise TimeoutError()
            return b'test'
        with patch.object(s,'remote',partial):self.assertEqual(s.download(i,True)['status'],'资源 1/2')
        with patch.object(s,'remote',return_value=b'test') as m:
            self.assertEqual(s.download(i,True)['status'],'资源 2/2')
            m.assert_called_once()
        with patch.object(s,'remote',side_effect=AssertionError()):
            self.assertTrue(s.action(dict(op='read',id=i))['txt'])
            self.assertEqual(s.library()[0]['id'],i)
    def test_save(self):
        for mode,n in [('stage',12),('text',4)]:s.action(dict(op='save',id='01',mode=mode,step=n))
        p=s.read(s.progress('01'));self.assertEqual((p['text'],p['stage']),(4,12))
    def test_failed_refresh(self):
        s.save(s.path(s.WARS),[1])
        with patch.object(s,'remote',side_effect=TimeoutError()),self.assertRaises(TimeoutError):s.fetch(s.WARS,True)
        self.assertEqual(s.read(s.path(s.WARS)),[1])
if __name__=='__main__':unittest.main()
