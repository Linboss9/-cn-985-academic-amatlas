import unittest
from discover_cau_leaders import parse
def row(name='陈　卫',url='1'*32+'.htm',cls='title fs20'):
    return f'<a href="{url}" class="{cls}">{name}</a>'
class Tests(unittest.TestCase):
    def test_visible_deduplication(self):
        a=parse(row()+row('陈卫'));self.assertEqual(len(a),1);self.assertEqual(a[0]['name'],'陈卫')
    def test_scope_and_host(self):
        with self.assertRaises(ValueError):parse(row(url='https://example.com/xxgk/xxld/'+'1'*32+'.htm')+row(cls='other'))
    def test_conflict(self):
        with self.assertRaises(ValueError):parse(row()+row(url='2'*32+'.htm'))
