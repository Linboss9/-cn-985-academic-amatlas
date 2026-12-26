import unittest
from scripts.discover_nku_rosters import parse
class TestNku(unittest.TestCase):
    def test_leaders(self):
        rows=parse('<tr><td>党委书记</td><td><a href="http://www.nankai.edu.cn/abc/list.htm">甲&nbsp;乙</a></td></tr><tr><td>教务</td><td><a href="/abc/list.htm">丙丁</a></td></tr>','leaders')
        self.assertEqual(len(rows),1);self.assertEqual(rows[0]["name"],"甲乙")
        self.assertEqual(rows[0]["profile_url"],"https://www.nankai.edu.cn/abc/list.htm")
    def test_honors(self):
        rows=parse('<li><img alt="甲乙"><a href="jq/ab.htm"></a><a href="mailto:x@y.org">mail</a></li>','honors')
        self.assertEqual(len(rows),1);self.assertEqual(rows[0]["status"],"candidate_only")
    def test_reject(self):
        for html in ('访问受限','<tr><td>党委书记</td><td><a href="https://example.org/abc/list.htm">甲乙</a></td></tr>'):
            with self.assertRaises(ValueError):parse(html,'leaders')
if __name__=='__main__':unittest.main()
