"""Discover candidates from CAU's official leadership directory."""
import argparse,json,re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin,urlsplit
BASE='https://www.cau.edu.cn/xxgk/xxld/index.htm'
class Parser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.anchor=None;self.rows={}
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='a' and {'title','fs20'}<=set(a.get('class','').split()):self.anchor=[a.get('href',''),'']
    def handle_data(self,d):
        if self.anchor:self.anchor[1]+=d
    def handle_endtag(self,tag):
        if tag=='a' and self.anchor:
            href,raw=self.anchor;self.anchor=None
            name=''.join(raw.split());u=urlsplit(urljoin(BASE,href))
            if re.fullmatch(r'[\u4e00-\u9fff]{2,5}',name) and u.scheme=='https' and u.netloc=='www.cau.edu.cn' and re.fullmatch(r'/xxgk/xxld/[0-9a-f]{32}\.htm',u.path) and not u.query and not u.fragment:
                if name in self.rows and self.rows[name]['profile_url']!=u.geturl():raise ValueError('Conflicting profile links')
                self.rows[name]=dict(name=name,school_id='cau',profile_url=u.geturl(),roster_source=BASE,status='candidate_only')
def parse(html):
    p=Parser();p.feed(html)
    if not p.rows:raise ValueError('No candidates')
    return list(p.rows.values())
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--html',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();r=parse(a.html.read_text(encoding='utf-8-sig'));a.output.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(len(r))
