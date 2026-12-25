import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from discover_tju_physics import parse

class DiscoveryTests(unittest.TestCase):
    def test_scope_and_deduplication(self):
        html="""<a href="../info/1129/9999.htm">示例教授</a>
        <a href="../info/1130/9998.htm">示例研究员</a>
        <a href="../info/1129/9999.htm">示例教授</a>
        <a href="https://example.invalid/info/1129/1.htm">外部</a>
        <a href="../info/1134/1.htm">不在范围</a>
        <a href="mailto:fixture@example.invalid">邮件</a>"""
        r=parse(html)
        self.assertEqual(len(r),2);self.assertTrue(all(x['status']=='candidate_only' for x in r))
    def test_blocked_and_empty(self):
        for html in ["请在校园网环境下访问","<p>Empty</p>"]:
            with self.assertRaises(ValueError):parse(html)
    def test_conflicting_names(self):
        with self.assertRaises(ValueError):parse('<a href="../info/1129/9999.htm">甲</a><a href="../info/1129/9999.htm">乙</a>')
