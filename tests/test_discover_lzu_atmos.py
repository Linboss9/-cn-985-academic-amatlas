import unittest
from discover_lzu_atmos import parse,ROOT

class TestDiscovery(unittest.TestCase):
    def test_dedup(self):
        h='<a href="123.html"><span>示例甲</span></a><a href="123.html">示例甲</a>'
        rows=parse(h,'jiaoshou')
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['profile_url'],ROOT+'jiaoshou/123.html')
        self.assertEqual(rows[0]['status'],'candidate_only')
    def test_other_host_and_group(self):
        h='<a href="https://example.org/x">示例乙</a><a href="../yuanshi/123.html">示例丙</a>'
        with self.assertRaises(ValueError):parse(h,'jiaoshou')
    def test_no_name_or_invalid_shape(self):
        with self.assertRaises(ValueError):parse('<a href="123.html">a</a>','yuanshi')
    def test_no_links(self):
        with self.assertRaises(ValueError):parse('访问受限','jiaoshou')
