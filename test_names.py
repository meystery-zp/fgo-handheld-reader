import tempfile,unittest,json
from pathlib import Path
import names
class NameTest(unittest.TestCase):
    def test_names(self):
        with tempfile.TemporaryDirectory() as d:
            data=Path(d)
            src='＠A：祖政\n[charaSet A 11 0 祖政]\n祖政[r][#祖政][label 祖政]\n＠忠贞\n忠贞不渝'
            self.assertEqual(names.render(src,data,'123'),'＠A：秦始皇\n[charaSet A 11 0 秦始皇]\n秦始皇[r][#秦始皇][label 祖政]\n＠秦良玉\n忠贞不渝')
            (data/'original.flag').touch()
            self.assertEqual(names.render(src,data,'123'),src)
    def test_local(self):
        with tempfile.TemporaryDirectory() as d:
            data=Path(d)
            (data/'names.json').write_text(json.dumps({'祖政':'始皇帝'}))
            self.assertEqual(names.render('祖政',data,'123'),'始皇帝')
            (data/'scripts').mkdir()
            (data/'scripts/123.txt').write_text('原稿',encoding='utf-8')
            self.assertEqual(names.render('祖政',data,'123'),'原稿')
