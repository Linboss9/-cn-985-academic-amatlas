import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from discover_nwpu_rosters import parse
class TestNpuRoster(unittest.TestCase):
 def test_leader_group(self):
  h='<div class="leader-post">校　长</div><a href="../leader_cont.jsp?wbnewsid=1">张 三</a><div class="leader-post">党委常委</div><a href="#">张三</a><a href="https://other.com/leader_cont.jsp">李四</a>'
  r=parse(h,'leaders');self.assertEqual(len(r),1);self.assertEqual(r[0]['name'],'张三');self.assertEqual([e['listed_role'] for e in r[0]['entries']],['校长','党委常委']);self.assertIsNone(r[0]['entries'][1]['profile_url'])
 def test_leader_static_link(self):
  h='<div class="leader-post">副校长</div><a href="../info/7208/120638.htm">岳晓奎</a>'
  self.assertEqual(parse(h,"leaders")[0]["name"],"岳晓奎")
 def test_honors_groups_and_host(self):
  h='<a href="../../info/1504/1.htm">张　 三</a><a href="../../info/1505/2.htm">李四</a><a href="https://other.com/info/1504/2.htm">王五</a>'
  r=parse(h,'honors');self.assertEqual([x['name'] for x in r],['张三','李四']);self.assertEqual(r[1]['entries'][0]['roster_group'],'1505')
 def test_restricted_and_empty(self):
  for h in ('','该资源仅供校园网用户'):self.assertRaises(ValueError,parse,h,'leaders')
