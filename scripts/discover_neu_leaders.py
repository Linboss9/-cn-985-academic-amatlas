"""Parse NEU leadership groups from a saved official HTML page, candidates only."""
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import urljoin,urlsplit
BASE='https://www.neu.edu.cn/xygk/zljg/xrld.htm'
ROLES={'党委书记','党委副书记','党委常委','校长','副校长','校长助理'}
NAME=re.compile(r'[\u4e00-\u9fff]{2,5}\Z')
class Parser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.depth=0;self.role='';self.heading=False;self.anchor=None;self.rows={}
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='div':
            if self.depth:self.depth+=1
            elif 'ld_show' in a.get('class','').split():
                self.depth=1;self.role=''
        if not self.depth:return
        if tag=='h3':self.heading=True;self.role=''
        if tag=='a' and self.role in ROLES:
            u=urlsplit(urljoin(BASE,a.get('href','')))
            if u.scheme=='https' and u.netloc=='www.neu.edu.cn' and re.fullmatch(r'/info/\d+/\d+\.htm',u.path) and not u.query and not u.fragment:
                self.anchor=(u.geturl(),[])
    def handle_data(self,d):
        if self.heading:self.role+=d
        if self.anchor:self.anchor[1].append(d)
    def handle_endtag(self,tag):
        if tag=='h3':self.heading=False;self.role=''.join(self.role.split())
        if tag=='a' and self.anchor:
            url,parts=self.anchor;self.anchor=None
            name=''.join(''.join(parts).split())
            if NAME.fullmatch(name):
                info=self.rows.setdefault(name,{'name':name,'school_id':'neu','status':'candidate_only','roster_source':BASE,'entries':[]})
                e={'role':self.role,'profile_url':url}
                if e not in info['entries']:info['entries'].append(e)
        if tag=='div' and self.depth:
            self.depth-=1
            if self.depth==0:self.role='';self.heading=False;self.anchor=None
def parse(h):
    p=Parser();p.feed(h)
    if not p.rows:raise ValueError('No roster candidates; verify source')
    return list(p.rows.values())
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--html',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();r=parse(a.html.read_text(encoding='utf-8-sig'));a.output.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(len(r))
if __name__=='__main__':main()
