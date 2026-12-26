import unittest
from discover_neu_leaders import parse
class DiscoveryTest(unittest.TestCase):
    def test_group_and_multirole_dedup(self):
        h='<div class="ld_show"><h3>党委书记</h3><ul><a href="../../info/1/2.htm">示　例</a></ul></div><div class="ld_show"><h3>党委常委</h3><a href="../../info/3/4.htm">示例</a></div>'
        r=parse(h)
        self.assertEqual(len(r),1);self.assertEqual(len(r[0]['entries']),2)
    def test_outside_group(self):
        with self.assertRaises(ValueError):parse('<h3>校长</h3><a href="../../info/1/2.htm">示例</a>')
    def test_bad_host(self):
        with self.assertRaises(ValueError):parse('<div class="ld_show"><h3>校长</h3><a href="https://example.com/info/1/2.htm">示例</a></div>')
    def test_empty(self):
        with self.assertRaises(ValueError):parse('访问受限')
