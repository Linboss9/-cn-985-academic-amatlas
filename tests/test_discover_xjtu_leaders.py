import unittest
from discover_xjtu_leaders import parse
class Tests(unittest.TestCase):
    def test_nested_dedupe_and_empty_link(self):
        r=parse('<table class="xxld"><a href="../info/2147/1.htm">王　欢</a><table><a href="../info/2147/1.htm">王欢</a><a href="../info/2147/2.htm" textvalue="旧人"></a></table></table>')
        self.assertEqual([p['name'] for p in r],['王欢'])
    def test_external_and_outside(self):
        with self.assertRaises(ValueError):parse('<table class="xxld"><a href="https://example.com/info/2147/1.htm">张三</a></table><a href="../info/2147/1.htm">李四</a>')
    def test_conflict(self):
        with self.assertRaises(ValueError):parse('<table class="xxld"><a href="../info/2147/1.htm">张三</a><a href="../info/2147/2.htm">张三</a></table>')
