import unittest
from scripts.discover_tongji_leaders import parse

class TestTongjiLeadership(unittest.TestCase):
    def test_extract_and_deduplicate_links(self):
        html='<a href="../../info/2121/1501.htm">甲　乙</a><a href="/info/2121/1501.htm">甲乙</a><a href="/info/2131/88122.htm">甲乙</a><a href="https://example.org/info/2121/1501.htm">丙丁</a><a href="mailto:example@example.org">邮箱</a>'
        result=parse(html)
        self.assertEqual(len(result),2)
        self.assertEqual({x["name"] for x in result},{"甲乙"})
        self.assertTrue(all(x["status"]=="candidate_only" for x in result))
    def test_restricted_and_empty(self):
        for html in ("请在校园网环境下访问","验证码","<p>nothing</p>"):
            with self.assertRaises(ValueError):parse(html)
    def test_conflict(self):
        with self.assertRaises(ValueError):parse('<a href="/info/2121/1501.htm">甲乙</a><a href="/info/2121/1501.htm">丙丁</a>')
if __name__=="__main__":unittest.main()
